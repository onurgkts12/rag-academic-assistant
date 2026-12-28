"""İndirilen belgelerin metnini çıkarır ve güncellik bilgisiyle etiketler.

Çıktı: data/processed/documents/<id>.json ve data/processed/extraction_report.csv

Kullanım:
    python scripts/extract_text.py --category yonetmelik_yonerge akademik_takvim
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.ingest.currency import academic_year, find_date, label_documents  # noqa: E402
from backend.ingest.readers import read_html, read_paged  # noqa: E402
from backend.ingest.structure import ARTICLE_RE, CHAPTER_RE, clean  # noqa: E402

MANIFEST = ROOT / "data" / "manifest.csv"
OUT_DIR = ROOT / "data" / "processed" / "documents"
REPORT = ROOT / "data" / "processed" / "extraction_report.csv"
REPORT_COLS = ["id", "baslik", "kategori", "tur", "dil", "durum", "madde_sayisi", "karakter", "gecerlilik_donemi",
               "belge_tarihi", "tarih_kaynagi", "guncellik", "yeni_surum", "ayni_belge", "ana_belge", "url"]


SKIP_IN_TITLE = re.compile(
    r"^(?:(?:sayfa|page)\s*\d.*|\d{1,2}[./]\d{1,2}[./]\d{4}|https?://\S+|\d+(?:/\d+)?|resm[iî] gazete|sayı\s*:.*|"
    r"\d{1,2} \w+ \d{4} \w+|yönetmelik|.*üniversitesinden:|form no.*)$", re.I)
GENERIC_LINK = re.compile(r"^(?:here|buraya|.*t[ıi]klay[ıi]n[ıi]z\.?|yönetmelik|.*metni'ne)$", re.I)


def document_title(text: str, link_title: str) -> str:
    """Belgenin kendi başlığı; bağlantı metni çoğu zaman 'buraya' gibi anlamsızdır."""
    lines = []
    for line in map(clean, text.split("\n")[:14]):
        if not line or SKIP_IN_TITLE.match(line):
            continue
        if line.startswith("(") or ARTICLE_RE.match(line) or CHAPTER_RE.match(line) or \
                re.match(r"(?:amaç|kapsam|purpose|objective)\b", line, re.I) or re.search(r"\d{1,2}[./]\d", line):
            break
        lines.append(line)
        if len(lines) == 4:
            break
    title = " ".join(lines)
    if re.search(r"yönetmeli|yönerge|esaslar|usul|regulation|directive|principles", title, re.I) and len(title) < 250:
        return title
    link = re.sub(r"\s*(?:PDF|DOCX?)\s*\|.*$", "", clean(link_title))
    return title[:150] if title and (not link or GENERIC_LINK.match(link)) else link


def extract(row: dict, today: date) -> dict:
    path = ROOT / row["dosya_yolu"]
    kind = row["tur"]
    calendar = row["onerilen_kategori"] == "akademik_takvim"
    if kind == "html":
        content = read_html(path)
    elif kind in ("pdf", "docx"):
        content = read_paged(path, calendar)
    else:
        content = {"durum": "desteklenmiyor", "metin": "", "bolumler": [], "tablolar": []}

    text = content.pop("metin")
    link_title = clean(row["baslik"])
    title = link_title if kind == "html" or calendar else document_title(text, link_title)
    when, source = find_date(link_title, row["url"], text if kind != "html" else "", row["sayfadaki_tarih"], today)
    period = None
    if calendar:
        period = academic_year(link_title) or academic_year(row["url"]) or academic_year(text[:1500])
    return {
        "id": row["sha256"][:12], "baslik": title, "baglanti_metni": link_title, "url": row["url"],
        "kategori": row["onerilen_kategori"], "tur": kind, "dil": row["dil"],
        "gecerlilik_donemi": period, "belge_tarihi": when, "tarih_kaynagi": source,
        "indirme_tarihi": row["indirme_tarihi"], "karakter": len(text), **content,
    }


def safe_extract(args: tuple[dict, date]) -> dict | tuple[str, str]:
    try:
        return extract(*args)
    except Exception as e:  # tek bir bozuk dosya bütün işi durdurmasın
        return args[0]["dosya_yolu"], f"{type(e).__name__}: {e}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--category", nargs="+", required=True)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    with MANIFEST.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f)
                if r["onerilen_karar"] == "dahil" and r["onerilen_kategori"] in args.category]
    today = date.today()
    with ProcessPoolExecutor(args.workers) as pool:
        results = list(pool.map(safe_extract, [(r, today) for r in rows], chunksize=4))
    docs = [r for r in results if isinstance(r, dict)]
    failed = [r for r in results if not isinstance(r, dict)]
    label_documents(docs, today)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for d in docs:
        (OUT_DIR / f"{d['id']}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    with REPORT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, REPORT_COLS, extrasaction="ignore")
        w.writeheader()
        for d in docs:
            w.writerow({**d, "madde_sayisi": sum(b["tip"] == "madde" for b in d["bolumler"]),
                        "ayni_belge": " ".join(d["ayni_belge"])})

    print(f"{len(docs)} belge işlendi, {len(failed)} hata")
    print("durum:", dict(Counter(d["durum"] for d in docs)))
    print("güncellik:", dict(Counter(d["guncellik"] for d in docs)))
    for path, error in failed:
        print(f"[HATA] {path}: {error}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
