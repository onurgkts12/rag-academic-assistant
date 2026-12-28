"""Bütün belgelere birlikte bakarak yapılan temizlik: tekrarlanan menü/form metinleri ve kopyalar."""
import hashlib
import re
from collections import Counter, defaultdict
from urllib.parse import urlsplit

MENU_REPEAT = 3         # bir menü en az bu kadar farklı sayfada görülür
MENU_LINK_RATIO = 0.8
SHORT_LINE = 80


def _host(doc: dict) -> str:
    return urlsplit(doc["url"]).hostname or ""


def _text(section: dict) -> str:
    return section["metin"].strip()


def remove_boilerplate(docs: list[dict]) -> int:
    """Web sayfalarından menüleri siler: aynı sitede tekrarlanan ve bağlantılardan oluşan bölümler.

    Yalnızca tekrara bakılmaz; başvuru koşulları gibi asıl içerik de birçok program sayfasında aynıdır.
    """
    pages = [d for d in docs if d["tur"] == "html"]
    # Kopya sayfalar tekrarı şişirmesin diye sayfalar içeriğe göre tekil sayılır
    seen: dict[tuple[str, str], set[str]] = defaultdict(set)
    lines_seen: dict[tuple[str, str], set[str]] = defaultdict(set)
    for d in pages:
        fingerprint = content_hash(d)
        for i, s in enumerate(d["bolumler"]):
            seen[_host(d), _text(s)].add(fingerprint)
            for line in _text(s).split("\n") + [s["baslik"] or ""]:
                lines_seen[_host(d), line].add(fingerprint)

    removed = 0
    for d in pages:
        kept = []
        for i, s in enumerate(d["bolumler"]):
            lines = _text(s).split("\n")
            link_ratio = s.pop("baglanti_orani", 0)
            is_menu = link_ratio >= MENU_LINK_RATIO and len(seen[_host(d), _text(s)]) >= MENU_REPEAT
            # Sayfa yolu: başlıksız ilk bölümde, başka sayfalarda da geçen veya sayfa başlığını yineleyen kısa satırlar
            is_breadcrumb = i == 0 and not s["baslik"] and all(
                len(x) < SHORT_LINE and (x == d["baslik"] or len(lines_seen[_host(d), x]) >= MENU_REPEAT) for x in lines)
            if is_menu or is_breadcrumb:
                removed += 1
            else:
                kept.append(s)
        d["bolumler"] = kept
        d["karakter"] = sum(len(_text(s)) + len(s["baslik"] or "") for s in kept)
        if d["durum"] == "tamam" and d["karakter"] < 200:
            d["durum"] = "kisa"
    return removed


def content_hash(doc: dict) -> str:
    text = " ".join(f"{s.get('tarih') or ''} {s['metin']}" for s in doc["bolumler"])
    return hashlib.sha256(re.sub(r"\W+", "", text).casefold().encode()).hexdigest()


def mark_duplicates(docs: list[dict]) -> int:
    """Birebir aynı içerikte ilk belgeyi asıl sayar, diğerlerine kopya_asil yazar. -> kopya sayısı"""
    groups: dict[str, list[dict]] = defaultdict(list)
    for d in docs:
        d.update(kopya_asil=None, kopya_urller=[])
        if d["karakter"] >= 150 and d["bolumler"]:
            groups[content_hash(d)].append(d)
    for group in groups.values():
        original, *copies = sorted(group, key=lambda d: (d["guncellik"] != "guncel", len(d["url"]), d["url"]))
        original["kopya_urller"] = [c["url"] for c in copies]
        for c in copies:
            c["kopya_asil"] = original["id"]
    return Counter(d["kopya_asil"] is not None for d in docs)[True]
