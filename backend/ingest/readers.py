"""PDF, Word ve HTML dosyalarından yapısı korunmuş metin okur."""
import re
from pathlib import Path

import pymupdf
from bs4 import BeautifulSoup, Tag

from backend.ingest.structure import BROKEN_GLYPHS, clean, drop_repeated_edges, split_articles

BLOCKS = ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "tr", "td", "div", "dt", "dd"]
NOISE = re.compile(r"^(?:share to .*|paylaş|yazdır|print|tıklayınız|ana ?sayfa|home)$", re.I)


def _table_rows(page: pymupdf.Page) -> list[list[str]]:
    rows = []
    for table in page.find_tables().tables:
        for row in table.extract():
            values = [clean(c or "") for c in row]
            if any(values):
                rows.append(values)
    return rows


def read_paged(path: Path, calendar: bool = False) -> dict:
    """PDF ve DOCX. Word dosyasında sayfa numarası gerçek olmadığı için yazılmaz."""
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


def read_html(path: Path) -> dict:
    """Menü ve alt bilgi dışındaki içeriği başlıklara göre bölümler."""
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "button", "select", "svg", "title"]):
        tag.decompose()
    root = soup.find("main") or soup.body or soup
    total = len(clean(root.get_text(" "))) or 1
    linked = sum(len(clean(a.get_text(" "))) for a in root.find_all("a"))

    sections: list[dict] = [{"tip": "metin", "baslik": None, "_lines": []}]
    for el in root.find_all(BLOCKS):
        # Yalnızca en içteki bloklar; tablo satırı hücrelerine bölünmez
        if el.find_parent("tr") or (el.name != "tr" and el.find(BLOCKS)):
            own = " ".join(x for x in el.find_all(string=True, recursive=False)) if not el.find_parent("tr") else ""
            text = clean(own)
        else:
            text = " | ".join(filter(None, (clean(c.get_text(" ")) for c in el.find_all(["td", "th"])))) \
                if el.name == "tr" else clean(el.get_text(" "))
        if not text or NOISE.match(text):
            continue
        if isinstance(el, Tag) and re.fullmatch(r"h[1-6]", el.name):
            sections.append({"tip": "metin", "baslik": text, "_lines": []})
        elif text not in sections[-1]["_lines"][-3:]:
            sections[-1]["_lines"].append(text)
    result = [{"tip": s["tip"], "baslik": s["baslik"], "sayfalar": None, "metin": "\n".join(s["_lines"])}
              for s in sections if s["_lines"]]
    text = "\n".join(filter(None, (x for s in result for x in (s["baslik"], s["metin"]))))
    status = "kisa" if len(text) < 200 else "baglanti_listesi" if linked / total > 0.7 else "tamam"
    return {"durum": status, "metin": text, "bolumler": result, "tablolar": []}
