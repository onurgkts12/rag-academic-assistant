"""Cevaptaki tarih, ondalık sayı ve yüzdelerin kaynaklarda geçip geçmediğini denetler."""
import re

MONTHS = {name: i for i, names in enumerate(
    ("ocak january", "şubat february", "mart march", "nisan april", "mayıs may", "haziran june", "temmuz july",
     "ağustos august", "eylül september", "ekim october", "kasım november", "aralık december"), 1) for name in names.split()}
MONTH = "|".join(MONTHS)
DAY = r"(?<![\d.,])(\d{1,2})"
DAY_MONTH = re.compile(rf"{DAY}(?:\s*(?:[-–—,]|ve|ile|and|to|ilâ|ila)\s*(\d{{1,2}}))?\s+({MONTH})\b")
MONTH_DAY = re.compile(rf"\b({MONTH})\s+(\d{{1,2}})(?!\d)(?:\s*[-–—]\s*(\d{{1,2}})(?!\d))?")
NUMERIC = re.compile(r"(?<!\d)(\d{1,2})[./](\d{1,2})[./]20\d{2}")
PERCENT = re.compile(r"(?:%|yüzde)\s*(\d+(?:[.,]\d+)?)|(\d+(?:[.,]\d+)?)\s*%")
DECIMAL = re.compile(r"(?<![\d.,/])(\d{1,2}[.,]\d{1,2})(?![\d/]|[.,]\d)")


TURKISH_MONTHS = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
ENGLISH_MONTH = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\b(?=\s+20\d{2}|\s+\d)")


def lower(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


def dates(text: str) -> set[tuple[int, int]]:
    """-> {(gün, ay)}; Türkçe ve İngilizce ay adları aynı aya çevrilir."""
    # "I" harfi Türkçede "ı", İngilizcede "i" olur
    found = set()
    for t in {lower(text), text.lower()}:
        for first, second, month in DAY_MONTH.findall(t):
            found |= {(int(d), MONTHS[month]) for d in (first, second) if d}
        for month, first, second in MONTH_DAY.findall(t):
            found |= {(int(d), MONTHS[month]) for d in (first, second) if d}
        found |= {(int(d), int(m)) for d, m in NUMERIC.findall(t)}
    return found


def numbers(text: str) -> set[float]:
    text = lower(text)
    return {float(n.replace(",", ".")) for n in [a or b for a, b in PERCENT.findall(text)] + DECIMAL.findall(text)}


def add_turkish_months(text: str) -> str:
    """"25 January 2027" -> "25 January (Ocak) 2027"; model ay adını çevirirken yanılabiliyor."""
    return ENGLISH_MONTH.sub(lambda m: f"{m[0]} ({TURKISH_MONTHS[MONTHS[m[0].lower()] - 1]})", text)


def all_numbers(text: str) -> set[float]:
    return {float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", text)}


def unsupported(answer: str, allowed: str) -> list[str]:
    """Cevapta olup izin verilen metinde (kaynaklar, soru, bugünün tarihi) geçmeyen değerler."""
    missing = [f"{d} {TURKISH_MONTHS[m - 1]}" if 1 <= m <= 12 else f"{d}.{m}" for d, m in sorted(dates(answer) - dates(allowed), key=lambda x: x[::-1])]
    return missing + [f"{n:g}".replace(".", ",") for n in sorted(numbers(answer) - all_numbers(allowed))]
