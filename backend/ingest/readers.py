"""PDF, Word ve HTML dosyalarından yapısı korunmuş metin okur."""
import html
import re
import unicodedata
from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup, NavigableString, Tag

from backend.ingest.structure import BROKEN_GLYPHS, clean, drop_repeated_edges, split_articles

BLOCKS = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "tr", "td", "div", "dt", "dd"]
TRIAL_NOTICE = re.compile(r"sitefinity trial version|trial version of sitefinity", re.I)
NOISE = re.compile(r"^(?:sitefinity trial version|you are running a trial version.*|to proceed with your evaluation.*|share to .*|global site tag.*|sitemizi kullanarak çerezlere.*|üniversitenizle paylaştığım kişisel veri.*|success! thanks for.*|mesajınız bize ulaşmıştır.*|i have read and accept.*|paylaş|yazdır|print|tıklayınız|ana ?sayfa|home)$", re.I)


FORM_FIELDS = {"ad soyad", "e-posta", "cep telefonu", "onaylıyorum", "konu başlığı", "ilgilendiğiniz bölüm", "adınız",
               "soyadınız", "mesajınız", "message", "url", "select a choice", "kvk açıklaması", "bize ulaşın", "contact us",
               "the department you are interested in", "first and last name", "email", "mobile phone", "title", "i have read and accept"}
# Kurs sayfalarındaki ön başvuru formu ve ona bağlı rıza metinleri
FORM_HEADING = re.compile(r"^(?:eğitim ön başvuru formu|açık rıza beyanı|kvk mevzuatı uyarınca ön başvuru.*)$", re.I)
LITERAL_TAG = re.compile(r"</?[a-z][a-z0-9]*(?:\s[^<>]*)?/?>", re.I)


def compose(value):
    """Bazı dosyalar "ö" harfini "o" + ayrı nokta olarak saklar; aramada eşleşmesi için tek karaktere çevirir."""
    if isinstance(value, str):
        return unicodedata.normalize("NFC", value)
    if isinstance(value, list):
        return [compose(v) for v in value]
    if isinstance(value, dict):
        return {k: compose(v) for k, v in value.items()}
    return value


def _is_form(lines: list[str]) -> bool:
    return sum(x.casefold().strip(" :*") in FORM_FIELDS for x in lines) >= 3


def _table_rows(page: pymupdf.Page) -> list[list[str]]:
    rows = []
    for table in page.find_tables().tables:
        for row in table.extract():
            values = [clean(c or "") for c in row]
            if any(values):
                rows.append(values)
    return rows


def read_paged(path: Path, calendar: bool = False) -> dict:
    """PDF, DOCX ve XLSX. Office dosyalarında sayfa numarası gerçek olmadığı için yazılmaz."""
    with pymupdf.open(path) as doc:
        raw = [[x for x in page.get_text().translate(BROKEN_GLYPHS).split("\n") if x.strip()] for page in doc]
        tables = [{"sayfa": i, "satirlar": rows} for i, page in enumerate(doc, 1)
                  if (rows := _table_rows(page))] if doc.is_pdf else []
        numbered = doc.is_pdf
    text = "\n".join("\n".join(x) for x in raw)
    if len(text.strip()) < 50 * len(raw):
        return {"durum": "ocr_gerekli", "metin": text, "bolumler": [], "tablolar": tables}

    if calendar and tables:
        sections = [{"tip": "takvim", "tarih": r[0], "metin": " ".join(filter(None, r[1:])),
                     "sayfalar": [t["sayfa"], t["sayfa"]]} if len(r) > 1 and r[0] and any(r[1:]) else
                    {"tip": "baslik", "metin": " ".join(filter(None, r)), "sayfalar": [t["sayfa"], t["sayfa"]]}
                    for t in tables for r in t["satirlar"]]
        return {"durum": "tamam", "metin": text, "bolumler": sections, "tablolar": []}

    pages = drop_repeated_edges(raw)
    lines = [(i if numbered else None, x) for i, p in enumerate(pages, 1) for x in p]
    return {"durum": "tamam", "metin": text, "bolumler": split_articles(lines), "tablolar": tables}


def _html_lines(root: Tag):
    """Sayfadaki her metni sırayla, bir kez verir. -> (etiket adı, metin, bağlantı metni uzunluğu)"""
    block, parts, linked = None, [], 0

    def flush():
        nonlocal parts, linked
        text = clean(" ".join(parts))
        result = (block.name, text, linked) if text else None
        parts, linked = [], 0
        return result

    for node in root.descendants:
        if isinstance(node, Tag):
            if node.name == "tr" and not node.find(["table", "h1", "h2", "h3", "h4", "h5", "h6"]):
                if line := flush():
                    yield line
                cells = (clean(c.get_text(" ")) for c in node.find_all(["td", "th"]))
                yield "tr", " | ".join(filter(None, cells)), sum(len(clean(a.get_text(" "))) for a in node.find_all("a"))
            continue
        if type(node) is not NavigableString or not node.strip():
            continue
        row = node.find_parent("tr")
        if row and not row.find(["table", "h1", "h2", "h3", "h4", "h5", "h6"]):
            continue  # satır olarak zaten verildi
        parent = node.find_parent(BLOCKS) or root
        if parent is not block:
            if block is not None and (line := flush()):
                yield line
            block = parent
        parts.append(node)
        if node.find_parent("a"):
            linked += len(clean(node))
    if block is not None and (line := flush()):
        yield line


def read_html(path: Path) -> dict:
    """Menü ve alt bilgi dışındaki içeriği başlıklara göre bölümler."""
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "button", "select", "svg", "title"]):
        tag.decompose()
    root = soup.find("main") or soup.body or soup
    stamp = root.select_one("span.date")
    page_date = clean(stamp.get_text(" ")) if stamp else ""

    sections: list[dict] = [{"baslik": None, "lines": []}]
    for name, text, linked in _html_lines(root):
        # Bazı sayfalarda HTML kodları (&#252;, <h3>) metin olarak yazılmış
        text = clean(LITERAL_TAG.sub(" ", html.unescape(text)))
        if not text or NOISE.match(text):
            continue
        if re.fullmatch(r"h[1-6]", name):
            sections.append({"baslik": text, "lines": []})
        elif text not in [x for x, _ in sections[-1]["lines"][-3:]]:
            sections[-1]["lines"].append((text, linked))

    result, total, total_linked = [], 0, 0
    for s in sections:
        # İletişim formu içerikle aynı bölüme düşebilir: bölüm değil, yalnızca alan adları silinir
        lines = s["lines"]
        if _is_form([x for x, _ in lines]):
            lines = [(x, n) for x, n in lines if x.casefold().strip(" :*") not in FORM_FIELDS]
            # Formdan sonra gelen içerik "Bize Ulaşın" başlığına ait değildir, önceki başlığın devamıdır
            if (s["baslik"] or "").casefold().strip(" :*") in FORM_FIELDS:
                s["baslik"] = result[-1]["baslik"] if result else None
        if not lines or FORM_HEADING.match(s["baslik"] or ""):
            continue
        size, linked = sum(len(x) for x, _ in lines), sum(n for _, n in lines)
        total, total_linked = total + size, total_linked + linked
        result.append({"tip": "metin", "baslik": s["baslik"], "sayfalar": None, "metin": "\n".join(x for x, _ in lines),
                       "baglanti_orani": round(min(1, linked / size), 2)})
    text = "\n".join(filter(None, (x for s in result for x in (s["baslik"], s["metin"]))))
    status = "kisa" if len(text) < 200 else "baglanti_listesi" if total_linked / (total or 1) > 0.7 else "tamam"
    return {"durum": status, "metin": text, "bolumler": result, "tablolar": [], "sayfa_tarihi": page_date}
