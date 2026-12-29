"""Cevabın dayandığı cümleleri kaynaktan seçer ve belgenin ilgili yerine link verir.

Model alıntı yazmaz, yalnızca cümle numarası seçer; metin doğrudan kaynaktan alındığı için değiştirilemez.
"""
import csv
import json
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote, urldefrag

import pymupdf

from backend.ollama import chat

ROOT = Path(__file__).resolve().parents[2]

MAX_QUOTES = 2  # kaynak başına
MIN_LENGTH = 15  # madde numarası, tek sözcük gibi parçalar tek başına alıntı olmaz
# Kısaltma, tarih ve sıra sayısından sonraki nokta cümle sonu değildir
SENTENCE_END = re.compile(r"(?<=[.!?;])(?<!\b[A-Za-zÇĞİÖŞÜçğıöşü]\.)(?<!\d\.)(?<!\bvb\.)(?<!\bNo\.)(?<!\bDr\.)\s+(?=[(\"“A-ZÇĞİÖŞÜ])|\s+(?=[·•] )|\n+")
INSTRUCTION = """Aşağıda bir soru, verilen cevap ve cevabın dayandığı kaynakların numaralı cümleleri var.
Cevabı kanıtlayan cümlelerin numaralarını seç. Kaynak başına en fazla 2 numara; cevaptaki koşul, sayı ve tarihleri
doğrudan içeren cümleleri tercih et. Bir kaynakta cevabı kanıtlayan cümle yoksa o kaynaktan numara verme."""
SCHEMA = {"type": "object", "properties": {"cumleler": {"type": "array", "items": {"type": "string"}}}, "required": ["cumleler"]}


def sentences(text: str) -> list[str]:
    """Metni birebir cümlelere böler; çok kısa parçalar sonraki cümleye eklenir."""
    result, start = [], 0
    for end in [m.start() for m in SENTENCE_END.finditer(text)] + [len(text)]:
        part = text[start:end].strip()
        if len(part) >= MIN_LENGTH or (part and end == len(text)):
            result.append(part)
            start = end
    return result


@lru_cache(maxsize=1)
def files() -> dict[str, str]:
    """belge kimliği -> indirilen dosyanın yolu"""
    path = ROOT / "data" / "manifest.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {r["sha256"][:12]: r["dosya_yolu"] for r in csv.DictReader(f)}


def exact_page(pdf: Path, quoted: str, pages: list[int]) -> int:
    """Birden fazla sayfaya yayılan maddede alıntının başladığı sayfa."""
    letters = lambda t: re.sub(r"[\W_]+", "", t).lower()  # noqa: E731
    wanted = letters(quoted)[:40]
    with pymupdf.open(pdf) as doc:
        for number in range(pages[0], min(pages[-1], len(doc)) + 1):
            if wanted in letters(doc[number - 1].get_text()):
                return number
    return pages[0]


def source_link(url: str, quoted: str | None, pages: list[int] | None, is_course: bool = False) -> str:
    """PDF'te sayfayı, web sayfasında cümleyi açan link. Desteklemeyen tarayıcı belgeyi baştan açar."""
    base = urldefrag(url).url
    if pages:
        return f"{base}#page={pages[0]}"
    if not quoted or is_course or re.search(r"\.(docx?|xlsx?|pdf)(\?|$)", base, re.I):
        return base  # ders metinleri sayfadaki tablolardan derlendiği için sayfada birebir aranamaz
    words = max(quoted.split(" | "), key=len).split()  # tablo satırında hücreler ayrı aranır
    encode = lambda part: quote(" ".join(part), safe="").replace("-", "%2D")  # noqa: E731
    target = encode(words) if len(words) <= 8 else f"{encode(words[:4])},{encode(words[-4:])}"
    return f"{base}#:~:text={target}"


def choose(question: str, answer: str, numbered: dict[str, str]) -> list[str]:
    listing = "\n".join(f"{key}: {text}" for key, text in numbered.items())
    reply = chat([{"role": "system", "content": INSTRUCTION},
                  {"role": "user", "content": f"SORU: {question}\n\nCEVAP: {answer}\n\nCÜMLELER\n{listing}"}], False, schema=SCHEMA)
    try:
        chosen = json.loads(reply["content"])["cumleler"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return []
    return [key for key in dict.fromkeys(str(c).strip(" []") for c in chosen) if key in numbered]


def add_quotes(question: str, answer: str, sources: list[dict], chunks: list[dict]) -> None:
    """Her kaynağa "alintilar" ve "link" ekler."""
    numbered = {f"{s['no']}.{i}": text for s in sources for i, text in enumerate(sentences(chunks[s["no"] - 1]["metin"]), 1)}
    keys = choose(question, answer, numbered) if numbered else []
    for s in sources:
        own = sorted((k for k in keys if k.split(".")[0] == str(s["no"])), key=lambda k: int(k.split(".")[1]))
        s["alintilar"] = [numbered[k] for k in own][:MAX_QUOTES]
        is_course = str(chunks[s["no"] - 1].get("belge_id", "")).startswith("ders-")
        first, pages = next(iter(s["alintilar"]), None), s["sayfalar"]
        stored = files().get(str(chunks[s["no"] - 1].get("belge_id")))
        if first and pages and pages[0] != pages[-1] and stored and (ROOT / stored).suffix.lower() == ".pdf" and (ROOT / stored).exists():
            pages = [exact_page(ROOT / stored, first, pages)] * 2
            s["sayfalar"] = pages
        s["link"] = source_link(s["url"], first, pages, is_course)
