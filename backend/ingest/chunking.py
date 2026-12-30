"""Belgeleri ve dersleri aranabilir parçalara böler. Her parça kaynağını ve güncelliğini taşır."""
import re
import uuid
from urllib.parse import unquote, urlsplit

MAX_CHARS = 1600
OVERLAP = 200
MIN_CHARS = 40
CLAUSE_CHARS = 500  # "clause" yönteminde bir parçadaki kuralların toplam uzunluğu
CLAUSE_CALENDAR_CHARS = 350
# "(2) Öğrenci", "f) Öğrenci" gibi fıkra ve bent başları; PDF'lerde satır ortasında da kalabiliyor
CLAUSE_START = re.compile(r"\n+|(?<=[.;:])\s+(?=(?:\(\d{1,2}\)|\d{1,2}\)|[a-zçğıöşü]\))\s*[A-ZÇĞİÖŞÜ])")
TERMS = {"güz": "Güz Dönemi", "bahar": "Bahar Dönemi", "yaz": "Yaz Öğretimi", "fall": "Fall Semester", "spring": "Spring Semester", "summer": "Summer Term"}
LEVELS = {"yüksek": "Yüksek Lisans", "doktora": "Doktora", "master": "Master's Degree", "doctorate": "Doctorate"}
# Tek hücrede kalmış takvim satırı: "11 Ocak 2027 Tek Ders Sınavı Değerlendirme Sonucu"
SINGLE_CELL_ROW = re.compile(r"(\d{1,2}(?:\s*[-–]\s*\d{1,2})? \w+ 20\d{2}) (\S+ .+)", re.S)
CATALOG_URL = "https://obs.dogus.edu.tr/oibs/bologna/"
MAX_PROGRAMS = 8  # ortak derste adı yazılan program sayısı
CARRIED = ("url", "kategori", "tur", "dil", "guncellik", "gecerlilik_donemi", "belge_tarihi", "yeni_surum")


UNITS = {
    "myo": "Meslek Yüksekokulu", "lisansustu": "Lisansüstü Eğitim Enstitüsü", "iibf": "İktisadi ve İdari Bilimler Fakültesi",
    "muhendislik": "Mühendislik Fakültesi", "sanattasarim": "Sanat ve Tasarım Fakültesi", "fef": "Fen-Edebiyat Fakültesi",
    "hukuk": "Hukuk Fakültesi", "sbyo": "Sağlık Bilimleri Yüksekokulu", "ydb": "Yabancı Diller Bölümü", "tomer": "TÖMER",
    "dousem": "Sürekli Eğitim Merkezi (DOUSEM)",
}
GENERIC_SEGMENTS = {"en", "tr", "programlar", "programmmes", "bolumler", "departments", "docs", "default-source", "detay", "detail",
                    "default-calendar", "aday", "ogrenci", "duyurular", "haberler", "etkinlikler", "news", "events", "announcements"}


def page_context(url: str) -> str | None:
    """'Dersler' gibi genel başlıklı sayfaların hangi birime ait olduğunu adresinden bulur."""
    parts = urlsplit(url)
    if parts.path.startswith("/docs/"):
        return None
    segments = [s for s in unquote(parts.path).lower().split("/")[1:-1] if s and s not in GENERIC_SEGMENTS and not s.isdigit()]
    names = [re.sub(r"\bi-(?=\w)", "i", s).replace("-", " ") for s in segments]
    return " > ".join(filter(None, [UNITS.get((parts.hostname or "").split(".")[0]), *names])) or None


def split_text(text: str, limit: int = MAX_CHARS, overlap: int = OVERLAP) -> list[str]:
    """Metni önce satır, gerekirse cümle, en son kelime sınırından böler."""
    units: list[str] = []
    for line in text.split("\n"):
        if len(line) <= limit:
            units.append(line)
            continue
        for sentence in re.split(r"(?<=[.!?;])\s+", line):
            while len(sentence) > limit:
                cut = sentence.rfind(" ", 0, limit)
                cut = cut if cut > 0 else limit
                units.append(sentence[:cut])
                sentence = sentence[cut:].strip()
            units.append(sentence)

    chunks, current = [], []
    for unit in filter(None, (u.strip() for u in units)):
        if current and sum(map(len, current)) + len(current) + len(unit) > limit:
            chunks.append("\n".join(current))
            # Son birimler sonraki parçanın başında yinelenir; bölünen cümlenin bağlamı kopmaz
            tail: list[str] = []
            while current and sum(map(len, tail)) + len(current[-1]) <= overlap:
                tail.insert(0, current.pop())
            current = tail if sum(map(len, tail)) + len(unit) < limit else []
        current.append(unit)
    if current:
        chunks.append("\n".join(current))
    return chunks


def split_clauses(text: str, limit: int = CLAUSE_CHARS) -> list[str]:
    """Maddeyi fıkra ve bent sınırından böler; benzer kurallar aynı parçada karışmasın.

    "Başvuru koşulları;" gibi bir giriş cümlesi, altındaki bentlerin her parçasında yinelenir.
    """
    if len(text) <= limit:
        return [text]
    chunks, current, intro = [], [], ""
    for clause in filter(None, (c.strip() for c in CLAUSE_START.split(text))):
        if re.match(r"\(\d{1,2}\)", clause):
            intro = ""
        if current and sum(map(len, current)) + len(current) + len(clause) > limit:
            chunks.append("\n".join(current))
            current = [intro] if intro else []
        if clause.endswith((":", ";")) and re.match(r"\(\d{1,2}\)", clause) and len(clause) <= 200:
            intro = clause
        current.append(clause)
    chunks.append("\n".join(current))
    return [part for chunk in chunks for part in split_text(chunk)]


def _chunk(doc: dict, order: int, place: str | None, text: str, pages=None, article=None) -> dict:
    context = page_context(doc["url"]) if doc.get("tur") == "html" else None
    heading = " > ".join(filter(None, (context, doc["baslik"], place)))
    return {
        "id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"{doc['id']}/{order}")),
        "belge_id": doc["id"], "belge": doc["baslik"], "birim": context, "yer": place, "madde": article, "sayfalar": pages,
        "metin": text, "arama_metni": f"{heading}\n{text}", **{k: doc.get(k) for k in CARRIED},
    }


def calendar_rows(sections: list[dict]) -> list[tuple[str | None, dict]]:
    """Takvimin her satırına üstündeki "BAHAR DÖNEMİ", "DOKTORA" gibi başlıkları ekler. -> (başlık, satır)

    İlk dönem başlığı baharsa öncesindeki satırlar güz dönemidir; bazı takvimlerde ilk başlık tabloda yok.
    """
    rows, term, level, first = [], None, None, None
    for s in sections:
        if s["tip"] == "baslik" and (row := SINGLE_CELL_ROW.fullmatch(s["metin"].strip())):
            s = {**s, "tip": "takvim", "tarih": row[1], "metin": row[2]}
        elif s["tip"] == "baslik":
            words = re.findall(r"[^\W\d_]+", s["metin"].replace("İ", "i").lower().replace("i̇", "i"))
            words += re.findall(r"[^\W\d_]+", s["metin"].replace("İ", "i").replace("I", "ı").lower())
            if len(words) <= 8:
                if found := next((TERMS[w] for w in words if w in TERMS), None):
                    first, term, level = first or (found, len(rows)), found, None
                level = next((LEVELS[w] for w in words if w in LEVELS), level)
                if {"tatiller", "holidays"} & set(words):
                    term = level = None
        rows.append((", ".join(filter(None, (term, level))) or None, s))
    before = {"Bahar Dönemi": "Güz Dönemi", "Spring Semester": "Fall Semester"}.get(first[0]) if first else None
    return [(before if before and i < first[1] else t, s) for i, (t, s) in enumerate(rows)]


def _place(section: dict) -> str | None:
    if section["tip"] == "madde":
        label = section["madde"] if not section["madde"][0].isdigit() else f"Madde {section['madde']}"
        return " - ".join(filter(None, (label, section.get("baslik"))))
    return section.get("baslik")


def chunk_document(doc: dict, clauses: bool = False) -> list[dict]:
    """clauses=True: maddeler fıkra ve bentlere, takvimler birkaç satırlık parçalara bölünür."""
    pieces: list[tuple] = []  # (yer, metin, sayfalar, madde)
    calendar: list[dict] = []
    term: str | None = None
    loose: list[dict] = []    # aynı başlık altında birleştirilecek kısa bölümler

    def flush() -> None:
        if calendar:
            text = "\n".join(f"{s['tarih']}: {s['metin']}" for s in calendar)
            pages = [calendar[0]["sayfalar"][0], calendar[-1]["sayfalar"][1]] if calendar[0].get("sayfalar") else None
            place = f"Takvim - {term}" if term else "Takvim"
            pieces.extend((place, part, pages, None) for part in split_text(text, CLAUSE_CALENDAR_CHARS if clauses else 1000, 0))
            calendar.clear()
        if loose:
            place = _place(loose[0])
            text = "\n".join(f"{s['baslik']}\n{s['metin']}" if s.get("baslik") and s is not loose[0] else s["metin"] for s in loose)
            pages = [loose[0]["sayfalar"][0], loose[-1]["sayfalar"][1]] if loose[0].get("sayfalar") else None
            pieces.extend((place, part, pages, None) for part in split_text(text))
            loose.clear()

    sections = doc["bolumler"]
    rows = calendar_rows(sections) if any(s["tip"] == "takvim" for s in sections) else [(None, s) for s in sections]
    for row_term, s in rows:
        if calendar and row_term != term:  # dönemler aynı parçada karışmasın
            flush()
        term = row_term
        if s["tip"] == "baslik" or not s.get("metin", "").strip():
            continue
        if s["tip"] == "takvim":
            if loose:
                flush()
            calendar.append(s)
        elif s["tip"] == "madde":
            flush()
            pieces.extend((_place(s), part, s.get("sayfalar"), s["madde"]) for part in (split_clauses if clauses else split_text)(s["metin"]))
        else:
            if calendar or sum(len(x["metin"]) for x in loose) + len(s["metin"]) > MAX_CHARS:
                flush()
            loose.append(s)
    flush()
    return [_chunk(doc, i, *p) for i, p in enumerate(pieces) if len(p[1]) >= MIN_CHARS or p[3]]


def chunk_fixed(doc: dict, limit: int, overlap: int) -> list[dict]:
    """Deney: madde ve bölüm yapısına bakmadan metni sabit uzunlukta böler. Başlıklar metnin içinde kalır."""
    lines = []
    for s in doc["bolumler"]:
        text = (s.get("metin") or "").strip()
        if s["tip"] == "takvim":
            text = f"{s['tarih']}: {text}"
        elif s["tip"] != "baslik" and (place := _place(s)):
            text = f"{place}\n{text}"
        lines.append(text)
    parts = split_text("\n".join(filter(None, lines)), limit, overlap)
    return [_chunk(doc, i, None, part) for i, part in enumerate(parts) if len(part) >= MIN_CHARS]


def is_searchable(doc: dict) -> bool:
    return not doc["kopya_asil"] and doc["durum"] in ("tamam", "kisa", "baglanti_listesi")


def _course_lines(course: dict) -> list[str]:
    lines = [f"Yarıyıl: {', '.join(map(str, course['yariyillar']))} | T+U+L: {course['tul']} | AKTS: {course['akts']} | Türü: {course['tur']}"]
    details = course.get("ayrintilar") or {}
    if not details:
        lines.append("Bu dersin içerik ayrıntıları üniversitenin bilgi paketinde yayımlanmamış.")
    lines += [f"{k}: {v}" for k, v in details.items() if v and k not in ("Bölümü / Programı", "Dersin Düzeyi", "Öğrenim Türü")]
    lines += [f"Hafta {w['Hafta']}: {w['Konu']}" for w in course.get("haftalik_konular") or [] if w.get("Konu")]
    lines += [f"Öğrenme çıktısı: {o['Açıklama']}" for o in course.get("ogrenme_ciktilari") or [] if o.get("Açıklama")]
    lines += [f"Değerlendirme: {x['Yarıyıl Çalışmaları']} {x['Katkı']}" for x in course.get("degerlendirme") or []
              if x.get("Katkı") and "Toplam" not in x["Yarıyıl Çalışmaları"]]
    return lines


def _program_line(programs: list[str]) -> str:
    if len(programs) == 1:
        return f"Program: {programs[0]}"
    names = [p.split(" / ")[-1] for p in programs]
    more = f" ve {len(names) - MAX_PROGRAMS} program daha" if len(names) > MAX_PROGRAMS else ""
    return f"{len(names)} programda ortak: {'; '.join(names[:MAX_PROGRAMS])}{more}"


def chunk_courses(*catalogs: dict) -> list[dict]:
    """Her ders için bilgi parçaları ve her yarıyıl için bir ders listesi üretir.

    Birden çok programda bilgileri birebir aynı olan ders tek kez yazılır; yoksa aynı metin bütün sonuçları doldurur.
    """
    base = {"kategori": "ders_katalogu", "tur": "ders", "dil": "tr", "belge_tarihi": None, "yeni_surum": None}
    catalogs = sorted(catalogs, key=lambda c: int(c["program_id"]))
    same: dict[tuple, list[tuple[dict, dict]]] = {}
    for catalog in catalogs:
        for course in catalog["dersler"]:
            source = course.get("ayrinti_kaynagi") or {}
            year = source.get("mufredat") or catalog["mufredat"]
            key = (course["kod"], course["ad"], year[:4], source.get("guncellik"), *_course_lines(course))
            same.setdefault(key, []).append((catalog, course))

    chunks: list[dict] = []
    for group in same.values():
        catalog, course = group[0]
        programs = list(dict.fromkeys(c["program"] for c, _ in group))
        source = course.get("ayrinti_kaynagi") or {}
        year = source.get("mufredat") or catalog["mufredat"]
        year = year if len(programs) == 1 else year[:4]  # müfredat adı tek bir programı gösterir
        lines = [f"Ders: {course['kod']} {course['ad']}", _program_line(programs), *_course_lines(course)]
        doc = {**base, "id": f"ders-{catalog['program_id']}-{course['ders_id']}", "baslik": f"{course['kod']} {course['ad']}",
               "url": source.get("url") or CATALOG_URL, "guncellik": source.get("guncellik") or "guncel", "gecerlilik_donemi": year}
        names = [p.split(" / ")[-1] for p in programs]
        chunks += [_chunk(doc, i, f"Ders bilgisi ({year})", part) | {"programlar": names} for i, part in enumerate(split_text("\n".join(lines)))]

    for catalog in catalogs:
        for term in sorted({t for c in catalog["dersler"] for t in c["yariyillar"]}):
            rows = [f"{c['kod']} {c['ad']} | {c['tur']} | AKTS {c['akts']} | T+U+L {c['tul']}" for c in catalog["dersler"] if term in c["yariyillar"]]
            doc = {**base, "id": f"plan-{catalog['program_id']}-{term}", "baslik": f"{catalog['program']} ders planı", "url": CATALOG_URL,
                   "guncellik": "guncel", "gecerlilik_donemi": catalog["mufredat"]}
            names = [catalog["program"].split(" / ")[-1]]
            chunks += [_chunk(doc, i, f"{term}. yarıyıl dersleri", part) | {"programlar": names} for i, part in enumerate(split_text("\n".join(rows)))]
    return chunks
