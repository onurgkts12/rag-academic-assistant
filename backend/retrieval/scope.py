"""Belge kimin için? Soru düzey veya birim söylemiyorsa genel ve lisans/ön lisans belgeleri öne geçer."""
import csv
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

PROGRAMS = Path(__file__).resolve().parents[2] / "data" / "programs.csv"
GRADUATE = re.compile(r"lisansüstü|yüksek lisans|doktora|\btez(?:li|siz|im|imi)?\b|\bmaster|\bph\.?d\b|\b(?:post)?graduate\b")
UNDERGRADUATE = re.compile(r"(?<!yüksek )\blisans\b|ön ?lisans|undergraduate")
UNIT_HOSTS = {"muhendislik": "Mühendislik Fakültesi", "myo": "Meslek Yüksekokulu", "iibf": "İktisadi ve İdari Bilimler Fakültesi",
              "sanattasarim": "Sanat ve Tasarım Fakültesi", "fef": "Fen-Edebiyat Fakültesi", "sbyo": "Sağlık Bilimleri Yüksekokulu",
              "hukuk": "Hukuk Fakültesi"}
UNIT = re.compile(r"fakülte|yüksekokul|\bmyo\b|bölüm|program|faculty|department|\b[a-zçğıöşü]{2,4} ?\d{3,4}\b")
GRADUATE_PROGRAM = re.compile(r"\b(?:yl|dr)\b|doktora|yüksek lisans")
UNIT_TITLE = re.compile(r"((?:[^\W\d_]+,? ){1,4}?(?:fakültesi|yüksekokulu))\b")
UNIVERSITY_RULE = re.compile(r"^(?:t\.? ?c\.? )?doğuş üniversitesi\b.*(?:yönerge|yönetmeli)")
GENERIC = {"ve", "ile", "ingilizce", "türkçe", "tezli", "tezsiz", "yüksek", "lisans", "doktora", "uzaktan", "ikinci", "öğretim",
           "program", "programı", "bilgi", "eğitim", "yönetimi", "hizmetleri", "uygulamaları"}


def lower(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


@lru_cache(maxsize=1)
def program_words() -> frozenset[str]:
    """Bölüm adlarındaki sözcükler: soruda geçerse kullanıcı bölümünü söylemiş demektir."""
    if not PROGRAMS.exists():
        return frozenset()
    with PROGRAMS.open(encoding="utf-8-sig") as f:
        names = " ".join(row["ad"] for row in csv.DictReader(f))
    return frozenset(w for w in re.findall(r"\w{4,}", lower(names)) if w not in GENERIC)


@lru_cache(maxsize=1)
def program_names() -> tuple[str, ...]:
    """Bölüm adları, düzey ve dil ekleri olmadan: "bilgisayar mühendisliği"."""
    if not PROGRAMS.exists():
        return ()
    with PROGRAMS.open(encoding="utf-8-sig") as f:
        return tuple({name for row in csv.DictReader(f) if (name := plain_name(row["ad"]))})


def plain_name(program: str) -> str:
    name = re.sub(r"\(.*?\)|\b(?:yl|dr|tezli|tezsiz|ing|tr)\b.*$", " ", lower(program))
    return " ".join(re.findall(r"\w+", name))


def asked_programs(question: str) -> set[str]:
    """Soruda adı geçen bölümler; ek almış hali de tanınır: "Bilgisayar Mühendisliğinde"."""
    q = " ".join(re.findall(r"\w+", lower(question)))
    found = {name for name in program_names() if re.search(rf"\b{re.escape(name)}", q)}
    return {n for n in found if not any(n != other and n in other for other in found)}


def is_other_program(hit: dict, asked: set[str]) -> bool:
    """Ders, soruda adı geçen bölümlerin hiçbirinde yoksa True."""
    programs = hit.get("programlar")
    return bool(asked and programs) and not any(plain_name(p) in asked for p in programs)


def is_university_rule(hit: dict) -> bool:
    """Başlığında birim adı geçmeyen üniversite yönergesi; dosyası bir birimin sitesinde dursa da herkesi kapsar."""
    title = lower(hit.get("belge") or "")
    return hit.get("tur") != "html" and bool(UNIVERSITY_RULE.search(title)) and not re.search(r"fakülte|yüksekokul|enstitü|bölümü", title)


def is_graduate(hit: dict) -> bool:
    if programs := hit.get("programlar"):
        return all(GRADUATE_PROGRAM.search(lower(p)) for p in programs)
    title = lower(hit.get("belge") or "")
    host = urlparse(hit.get("url") or "").netloc
    return host.startswith("lisansustu.") and not is_university_rule(hit) or bool(GRADUATE.search(title)) and not UNDERGRADUATE.search(title)


def unit_name(hit: dict) -> str | None:
    if is_university_rule(hit):
        return None
    if unit := UNIT_HOSTS.get(urlparse(hit.get("url") or "").netloc.split(".")[0]):
        return unit
    if hit.get("tur") in ("html", "ders"):  # haber ve ders başlığında geçen fakülte adı belgenin kapsamını göstermez
        return None
    title = re.sub(r"^.*?doğuş üniversitesi\s+", "", lower(hit.get("belge") or ""))
    match = UNIT_TITLE.match(title)
    return " ".join(w if w in ("ve", "ile") else {"i": "İ", "ı": "I"}.get(w[0], w[0].upper()) + w[1:] for w in match[1].split()) if match else None


def is_unit_specific(hit: dict) -> bool:
    return unit_name(hit) is not None


def scope_label(hit: dict) -> str:
    """Modele kaynağın kimi kapsadığını söyler."""
    if is_graduate(hit):
        return "yalnızca lisansüstü"
    if unit := unit_name(hit):
        return f"yalnızca {unit}"
    return "tek ders" if hit.get("kategori") == "ders_katalogu" else "üniversite geneli"


def asks_graduate(question: str) -> bool:
    return bool(GRADUATE.search(lower(question)))


def names_unit(question: str) -> bool:
    q = lower(question)
    return bool(UNIT.search(q)) or any(w.startswith(tuple(program_words())) for w in re.findall(r"\w{4,}", q))
