"""Yönetmelik metnini madde ve fıkralara ayırır; sayfa bilgisini korur."""
import re

ARTICLE_RE = re.compile(
    r"^\s*(?P<kind>GEÇİCİ|EK|PROVISIONAL|ADDITIONAL)?\s*(?:MADDE|ARTICLE)\s*[-–—]?\s*(?P<no>\d+)\s*"
    r"(?P<sep>[-–—.:]+\s*|(?=\(|\d+\)|$))(?P<rest>.*)$", re.I)
KIND_LABELS = {"GEÇİCİ": "Geçici", "GEÇICI": "Geçici", "EK": "Ek", "PROVISIONAL": "Provisional", "ADDITIONAL": "Additional"}
# Başlıkla aynı satıra yazılmış madde: "Dağıtım esasları: MADDE 12 - (1) ..."
INLINE_ARTICLE_RE = re.compile(
    r"^(?P<title>.{3,100}?)\s+(?P<article>(?:MADDE|ARTICLE|Madde|Article)\s+(?P<no>\d+)\s*(?:[-–—]|\().*)$")
CHAPTER_RE = re.compile(r"^\s*(?:\S+\s+){1,2}BÖLÜM\s*$|^\s*(?:CHAPTER|SECTION|PART)\s+\S+\s*$", re.I)
PARAGRAPH_RE = re.compile(r"(?:^|(?<=\s))\((\d{1,2})\)(?:\s*[-–]\s*|\s+)(?=\S)")
LIST_ITEM_RE = re.compile(r"^\s*(?:[a-zçğıöşü]{1,2}|\d{1,2})\)\s", re.I)
PAGE_NUMBER_RE = re.compile(r"^\s*(?:sayfa|page)?\s*\d{1,3}\s*(?:/\s*\d{1,3})?\s*$", re.I)

Line = tuple[int | None, str]  # (sayfa, satır)


# Bazı PDF'lerin yazı tipi eşlemesi bozuk: "i" harfi başka alfabelerin karakterleriyle geliyor
BROKEN_GLYPHS = str.maketrans({"\u0d74": "i", "\u0d88": "i", "\u00ad": None})


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text.translate(BROKEN_GLYPHS)).strip()


def drop_repeated_edges(pages: list[list[str]]) -> list[list[str]]:
    """Sayfaların çoğunda tekrarlanan üst/alt bilgileri ve sayfa numaralarını atar."""
    def key(line: str) -> str:
        # Rakamlar yalnızca sayfa/form bilgisinde yok sayılır; "MADDE 4 -" gibi satırlar farklı kalmalı
        line = clean(line).casefold()
        return re.sub(r"\d+", "#", line) if re.search(r"sayfa|page|form no", line) else line

    counts: dict[str, int] = {}
    for lines in pages:
        for k in {key(x) for x in lines[:3] + lines[-3:]}:
            counts[k] = counts.get(k, 0) + 1
    limit = max(3, 0.6 * len(pages))
    result = []
    for lines in pages:
        last = len(lines) - 3
        result.append([x for i, x in enumerate(lines) if not (
            (i < 3 or i >= last) and not ARTICLE_RE.match(x) and (counts[key(x)] >= limit or PAGE_NUMBER_RE.match(x)))])
    return result


def join_lines(lines: list[str]) -> str:
    """Satır sonu kırılmalarını birleştirir, liste maddelerini ayrı satırda tutar."""
    parts: list[str] = []
    for line in map(clean, lines):
        if not line:
            continue
        if parts and not LIST_ITEM_RE.match(line):
            parts[-1] += " " + line
        else:
            parts.append(line)
    return "\n".join(parts)


def split_paragraphs(text: str) -> list[dict]:
    """Metni (1), (2)... fıkralarına böler. Dipnot işaretleri sıraya uymadığı için ayrılmaz."""
    marks, expected = [], 1
    for m in PARAGRAPH_RE.finditer(text):
        if int(m[1]) == expected:
            marks.append(m)
            expected += 1
    ends = [m.start() for m in marks[1:]] + [len(text)]
    return [{"no": int(m[1]), "metin": text[m.end():end].strip()} for m, end in zip(marks, ends)]


def _is_heading(line: str) -> bool:
    return len(line) <= 110 and line[:1].isupper() and not re.search(r"[.;:,]$", line)


def _take_headings(lines: list[Line]) -> tuple[str | None, str | None]:
    """Maddeden hemen önceki bölüm adını ve madde başlığını önceki metinden ayırır."""
    chapter_at = next((i for i in range(len(lines) - 1, max(-1, len(lines) - 6), -1)
                       if CHAPTER_RE.match(lines[i][1])), None)
    if chapter_at is not None:
        tail = [clean(x) for _, x in lines[chapter_at:]]
        del lines[chapter_at:]
        if len(tail) >= 3:
            return f"{tail[0]} - {' '.join(tail[1:-1])}", tail[-1]
        return " - ".join(tail), None
    if lines and _is_heading(clean(lines[-1][1])) and \
            (len(lines) == 1 or re.search(r"[.;:)]\s*$", lines[-2][1])):
        return None, clean(lines.pop()[1])
    return None, None


def _rejoin_split_labels(lines: list[Line]) -> list[Line]:
    """"MADDE" ve "8-" ayrı satırlara düşmüşse birleştirir."""
    result: list[Line] = []
    for page, line in lines:
        if result and re.search(r"(?:^|\s)(?:MADDE|ARTICLE)\s*$", result[-1][1]) and re.match(r"\s*\d+\s*[-–—(]", line):
            result[-1] = (result[-1][0], f"{result[-1][1].rstrip()} {line.strip()}")
        else:
            result.append((page, line))
    return result


def split_articles(lines: list[Line]) -> list[dict]:
    """Satırları maddelere böler. Madde yoksa tek bir metin bölümü döner."""
    sections: list[dict] = []
    current: dict = {"tip": "metin", "madde": None, "bolum": None, "baslik": None, "_lines": []}
    chapter = None
    expected = 1
    for page, line in _rejoin_split_labels(lines):
        inline = INLINE_ARTICLE_RE.match(line)
        if inline and int(inline["no"]) == expected:
            current["_lines"].append((page, inline["title"].rstrip(" :")))
            line = inline["article"]
        m = ARTICLE_RE.match(line)
        # Ayraçsız "Madde 5" bir cümlenin parçası olabilir; yalnızca sıradaki numaraysa madde sayılır
        if m and not m["sep"] and not m["kind"] and int(m["no"]) != expected:
            m = None
        if not m:
            current["_lines"].append((page, line))
            continue
        new_chapter, title = _take_headings(current["_lines"])
        chapter = new_chapter or chapter
        sections.append(current)
        if not m["kind"]:
            expected = int(m["no"]) + 1
        kind = KIND_LABELS[m["kind"].upper()] + " " if m["kind"] else ""
        current = {"tip": "madde", "madde": f"{kind}{m['no']}", "bolum": chapter, "baslik": title,
                   "_lines": [(page, m["rest"])]}
    sections.append(current)

    result = []
    for s in sections:
        body = s.pop("_lines")
        text = join_lines([x for _, x in body])
        if not text:
            continue
        pages = [p for p, x in body if p and x.strip()]
        result.append({**s, "sayfalar": [min(pages), max(pages)] if pages else None,
                       "metin": text, "fikralar": split_paragraphs(text) if s["tip"] == "madde" else []})
    return result
