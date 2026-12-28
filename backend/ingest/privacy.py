"""Kişi listesi içeren belgeleri içeriğinden tanır. Bu belgeler bilgi tabanına alınmaz."""
import re

STUDENT_NO = re.compile(r"(?<!\d)20\d{9,10}(?!\d)")
ELEVEN_DIGITS = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
MASKED = re.compile(r"(?<!\w)(?:\d{1,5}\*{2,}\d*|[A-ZÇĞİÖŞÜ][A-Za-zçğıöşüÇĞİÖŞÜ]{0,3}\*{2,})")
LIST_HEADER = re.compile(
    r"öğrenci\s*(?:no|numarası)|t\.?\s*c\.?\s*kimlik|student\s*(?:no|number|id)|ön değerlendirme tablosu|ilan no\s*:", re.I)
LIMIT = 3


def is_national_id(number: str) -> bool:
    """T.C. kimlik numarası sağlama kuralı; rastgele 11 haneli sayıları ayıklar."""
    d = [int(x) for x in number]
    return (sum(d[0:9:2]) * 7 - sum(d[1:8:2])) % 10 == d[9] and sum(d[:10]) % 10 == d[10]


def contains_person_list(text: str) -> bool:
    ids = len(STUDENT_NO.findall(text)) + sum(map(is_national_id, ELEVEN_DIGITS.findall(text)))
    if ids >= LIMIT:
        return True
    masked = len(MASKED.findall(text))
    return masked >= LIMIT and bool(LIST_HEADER.search(text))


def redact(text: str) -> str:
    """Bilgi tabanında kalan belgelerdeki tek tük öğrenci ve kimlik numaralarını siler."""
    text = STUDENT_NO.sub("[numara gizlendi]", text)
    return ELEVEN_DIGITS.sub(lambda m: "[numara gizlendi]" if is_national_id(m[0]) else m[0], text)
