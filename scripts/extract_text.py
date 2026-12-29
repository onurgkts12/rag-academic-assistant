"""İndirilen belgelerin metnini çıkarır ve güncellik bilgisiyle etiketler.

Çıktı: data/processed/documents/<id>.json ve data/processed/extraction_report.csv

Kullanım:
    python scripts/extract_text.py                       # bütün "dahil" kayıtlar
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
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.ingest.corpus import mark_duplicates, remove_boilerplate  # noqa: E402
from backend.ingest.currency import (year_from_dates,   # noqa: E402
    PERIODIC, TIMELY_URL, academic_year, find_date, label_documents, url_date, written_date)
from backend.ingest.privacy import contains_person_list, redact  # noqa: E402
from backend.ingest.readers import TRIAL_NOTICE, compose, read_html, read_paged  # noqa: E402
from backend.ingest.structure import ARTICLE_RE, CHAPTER_RE, clean  # noqa: E402
from backend.ingest.versions import (  # noqa: E402
    PENDING_PATH, SUPERSEDED_PATH, active_rows, apply_versions, load_json)
from scripts.crawl_classify import siniflandir  # noqa: E402

MANIFEST = ROOT / "data" / "manifest.csv"
OUT_DIR = ROOT / "data" / "processed" / "documents"
REPORT = ROOT / "data" / "processed" / "extraction_report.csv"
EXCLUDED = ROOT / "data" / "processed" / "excluded.csv"
REPORT_COLS = ["id", "baslik", "kategori", "tur", "dil", "durum", "madde_sayisi", "karakter", "gecerlilik_donemi",
               "belge_tarihi", "tarih_kaynagi", "guncellik", "yeni_surum", "ayni_belge", "ana_belge",
               "kopya_asil", "url"]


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
        content = compose(read_html(path))
    elif kind in ("pdf", "docx", "xlsx"):
        content = compose(read_paged(path, calendar))
    else:
        content = {"durum": "desteklenmiyor", "metin": "", "bolumler": [], "tablolar": []}

    text = content.pop("metin")
    link_title = compose(clean(row["baslik"]))
    title = link_title if kind == "html" or calendar else document_title(text, link_title)
    when, source = find_date(link_title, row["url"], text if kind != "html" else "", row["sayfadaki_tarih"], today)
    if kind == "html" and TRIAL_NOTICE.search(title):  # site yazılımının uyarısı başlık olarak gelmiş
        headings = [s["baslik"] for s in content["bolumler"] if s["baslik"]]
        slug = unquote(urlsplit(row["url"]).path.rstrip("/").rsplit("/", 1)[-1]).replace("-", " ")
        title = link_title = headings[0] if headings else slug
    page_date = content.pop("sayfa_tarihi", "")
    if TIMELY_URL.search(row["url"]):  # sayfanın kendi yayım/etkinlik tarihi, içinde geçen tarihlerden önce gelir
        for value, origin in ((url_date(row["url"]), "url"), (written_date(page_date), "sayfa")):
            if value:
                when, source = value.isoformat(), origin
                break
    period = None
    if row["onerilen_kategori"] in PERIODIC:
        period = academic_year(link_title) or academic_year(row["url"]) or academic_year(text[:1500])
    if not period and re.search(r"takvi|önemli tarihler", link_title, re.I):
        period = year_from_dates(text)
    if contains_person_list(text):
        content = {"durum": "kapsam_disi", "kapsam_disi_nedeni": "kişi listesi (kişisel veri)"}
    elif kind != "html":  # bağlantı metni "tıklayınız" olabilir; belgenin kendi başlığına da bakılır
        _, decision, reason = siniflandir(row["url"], title)
        if decision == "hariç" and row["onerilen_kategori"] != "yonetmelik_yonerge":
            content = {"durum": "kapsam_disi", "kapsam_disi_nedeni": reason}
    for s in content.get("bolumler", []):
        s["metin"] = redact(s["metin"])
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
    ap.add_argument("--category", nargs="+", help="verilmezse bütün 'dahil' kayıtlar")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    with MANIFEST.open(encoding="utf-8-sig", newline="") as f:
        manifest = list(csv.DictReader(f))
    for r in manifest:  # sınıflandırma kuralları indirmeden sonra düzeltilmiş olabilir
        r["onerilen_kategori"], r["onerilen_karar"], _ = siniflandir(r["url"], r["baslik"])
    superseded = load_json(SUPERSEDED_PATH)
    manifest = active_rows(manifest, load_json(PENDING_PATH), superseded)
    rows = [r for r in manifest
            if r["onerilen_karar"] == "dahil" and (not args.category or r["onerilen_kategori"] in args.category)]
    today = date.today()
    with ProcessPoolExecutor(args.workers) as pool:
        results = list(pool.map(safe_extract, [(r, today) for r in rows], chunksize=4))
    docs = [r for r in results if isinstance(r, dict)]
    failed = [r for r in results if not isinstance(r, dict)]
    excluded = [d for d in docs if d["durum"] == "kapsam_disi"]
    docs = [d for d in docs if d["durum"] != "kapsam_disi"]
    removed = remove_boilerplate(docs)
    label_documents(docs, today)
    apply_versions(docs, superseded)
    copies = mark_duplicates(docs)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if not args.category:  # tam çalıştırma: kapsamdan çıkan belgelerin eski çıktısı kalmasın
        for old in OUT_DIR.glob("*.json"):
            old.unlink()
    for d in docs:
        (OUT_DIR / f"{d['id']}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    with REPORT.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, REPORT_COLS, extrasaction="ignore")
        w.writeheader()
        for d in docs:
            w.writerow({**d, "madde_sayisi": sum(b["tip"] == "madde" for b in d["bolumler"]),
                        "ayni_belge": " ".join(d["ayni_belge"])})

    print(f"{len(docs)} belge işlendi, {len(failed)} hata, {removed} tekrarlı bölüm silindi, {copies} kopya")
    # Kişisel veri çıktıya yazılmaz; yalnızca hangi belgenin neden dışarıda kaldığı kaydedilir
    with EXCLUDED.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "url", "neden"])
        w.writerows([d["id"], d["url"], d["kapsam_disi_nedeni"]] for d in excluded)
    print("kapsam dışı:", dict(Counter(d["kapsam_disi_nedeni"] for d in excluded)))
    print("durum:", dict(Counter(d["durum"] for d in docs)))
    print("güncellik:", dict(Counter(d["guncellik"] for d in docs)))
    for path, error in failed:
        print(f"[HATA] {path}: {error}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
