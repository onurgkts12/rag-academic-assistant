"""Cevaptaki tarihlerin zamanını denetler: geçmiş sınav için "yapılacaktır" denmemeli."""
import re
from datetime import date

from backend.generation.facts import DAY, MONTH, MONTHS, lower

FULL_DATE = re.compile(rf"{DAY}(?:\s*[-–—]\s*(\d{{1,2}}))?\s+({MONTH})\s+(20\d{{2}})")
NOT_PAST = re.compile(r"\w+(?:acak|ecek)(?:t[ıi]r|lar|ler)?\b|\w+m[ae]ktad[ıi]r\b|\w+mektedir\b|\w+[ıiuü]yor\b|planlanmıştır")
PAST = re.compile(r"(?!planlan|belirlen|belirtil)\b\w+(?:mıştır|miştir|muştur|müştür|mıştı|mişti|ladı|ledi|ıldı|ildi|itti)\b")
PAST_NOTE = "Not: Belirtilen tarih geçti."


def full_dates(text: str) -> list[date]:
    found = []
    for first, second, month, year in FULL_DATE.findall(lower(text)):
        for day in filter(None, (first, second)):
            try:
                found.append(date(int(year), MONTHS[month], int(day)))
            except ValueError:
                continue
    return found


def wrong_tense(answer: str, today: date) -> str | None:
    """-> "gecmis": geçmiş tarih bitmemiş gibi, "gelecek": gelecek tarih olmuş gibi anlatılmış"""
    for line in re.split(r"\n+|(?<=[a-zçğıöşü\])*]\.)\s+", answer):
        days, line = full_dates(line), lower(line)
        if days and max(days) < today and NOT_PAST.search(line):
            return "gecmis"
        if days and min(days) > today and PAST.search(line):
            return "gelecek"
    return None
