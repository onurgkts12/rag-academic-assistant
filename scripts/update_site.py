"""Siteyi yeniden kontrol eder; yalnızca yeni ve değişen belgeleri işler.

    python scripts/update_site.py                 # haftalık: duyuru, takvim, yönetmelik, ücret, öğrenci işleri
    python scripts/update_site.py --full          # dönem başı: kapsamdaki bütün sayfalar ve ders katalogları
    python scripts/update_site.py --dry-run       # yalnızca hangi sayfalara bakılacağını gösterir
    python scripts/update_site.py --approve ID    # bekleyen yönetmelik değişikliğini yürürlüğe alır (ID veya "all")

Eski sürümler silinmez, "eski" olarak etiketlenir. Yönetmelik değişiklikleri onaylanana kadar kullanılmaz.
"""
import argparse
import csv
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from urllib import robotparser
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import crawl_site as crawler  # noqa: E402
from backend.ingest.corpus import MENU_LINK_RATIO  # noqa: E402
from backend.ingest.currency import TIMELY_URL  # noqa: E402
from backend.ingest.readers import TRIAL_NOTICE, read_html  # noqa: E402
from backend.ingest.versions import PENDING_PATH, SUPERSEDED_PATH, load_json, save_json  # noqa: E402
from crawl_classify import siniflandir  # noqa: E402

UPDATES = ROOT / "data" / "updates"
MISSING_PATH = UPDATES / "missing.json"
DIRTY_PATH = UPDATES / "index_pending"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
WEEKLY = {"yonetmelik_yonerge", "akademik_takvim", "burs_ucret", "ogrenci_isleri"}
NEEDS_APPROVAL = "yonetmelik_yonerge"
LISTING = re.compile(r"/(?:duyurular|haberler|etkinlikler|announcements?|news|events?)(?:/1)?/?$", re.I)
# Kurs sayfalarındaki her açılışta değişen öneri satırı
IGNORED_LINE = re.compile(r"eğitimimize göz atabilirsiniz", re.I)
MAX_NEW = 150            # bir çalıştırmada indirilecek en fazla yeni belge; kalanı sonrakine
HOST_FAILURE_LIMIT = 3   # art arda bu kadar bağlantı hatasında o sunucu bu seferlik bırakılır
MISSING_RUNS, MISSING_DAYS = 3, 14


def latest_rows() -> dict[str, dict]:
    """Her adresin manifest'teki son sürümü."""
    with crawler.MANIFEST_PATH.open(encoding="utf-8-sig", newline="") as f:
        rows = {r["url"]: r for r in csv.DictReader(f)}
    for r in rows.values():
        r["onerilen_kategori"], r["onerilen_karar"], _ = siniflandir(r["url"], r["baslik"])
    return rows


def select(rows: dict[str, dict], full: bool, labels: dict[str, str]) -> list[dict]:
    chosen = []
    for r in rows.values():
        if LISTING.search(r["url"]):
            chosen.append(r)
        elif r["onerilen_karar"] != "dahil":
            continue
        elif TIMELY_URL.search(r["url"]):  # geçmiş duyurular değişmez, yeniden bakılmaz
            if labels.get(r["sha256"][:12]) == "guncel":
                chosen.append(r)
        elif full or r["onerilen_kategori"] in WEEKLY:
            chosen.append(r)
    return sorted(chosen, key=lambda r: not LISTING.search(r["url"]))


def text_fingerprint(path: Path) -> str:
    """Sayfa kodu her istekte değişebilir (oturum anahtarı, menü, rastgele öneri); asıl metin karşılaştırılır."""
    lines = [line for s in read_html(path)["bolumler"] if s["baglanti_orani"] < MENU_LINK_RATIO
             for line in ((s["baslik"] or "") + "\n" + s["metin"]).split("\n") if not IGNORED_LINE.search(line)]
    return hashlib.sha256(re.sub(r"\W+", "", "".join(lines)).casefold().encode()).hexdigest()


def link_priority(item: tuple) -> int:
    """Yeni adreslerde önce kural ve başvuru belgeleri, en son haber ve etkinlikler indirilir."""
    url, _, _, anchor = item
    category, decision, _ = siniflandir(url, anchor, anchor)
    if TIMELY_URL.search(url):
        return 3 if re.search(r"/(?:duyurular|announcements?)/", url, re.I) else 4
    return 0 if category in WEEKLY else 1 if decision == "dahil" else 2 if decision == "kontrol_et" else 5


def note_missing(missing: dict, url: str, today: date) -> bool:
    """-> True: sayfa yeterince uzun süredir yok, kaldırılmış sayılır."""
    entry = missing.setdefault(url, {"ilk": today.isoformat(), "son": None, "sayi": 0})
    if entry["son"] != today.isoformat():
        entry["sayi"] += 1
        entry["son"] = today.isoformat()
    return entry["sayi"] >= MISSING_RUNS and (today - date.fromisoformat(entry["ilk"])).days >= MISSING_DAYS


def check_page(row: dict, response, body: bytes, state) -> dict | None:
    """İçerik değiştiyse yeni sürümü kaydeder ve manifest'e ekler. -> yeni satır | None"""
    sha = hashlib.sha256(body).hexdigest()
    if sha == row["sha256"] or sha in state.hashes:
        return None
    old = ROOT / row["dosya_yolu"]
    new = old.with_name(f"{old.stem}__{date.today():%Y%m%d}{old.suffix}")
    new.write_bytes(body)
    title, page_date = row["baslik"], row["sayfadaki_tarih"]
    if row["tur"] == "html":
        if old.exists() and text_fingerprint(old) == text_fingerprint(new):
            new.unlink()
            return None
        title, _, page_date, _, _ = crawler.parse_html(body, row["url"])
        if TRIAL_NOTICE.search(title or "") or re.search(r"sayfa bulunamad|page not found|404", title or "", re.I):
            new.unlink()
            return None
    fresh = {**{k: row.get(k, "") for k in crawler.MANIFEST_COLS}, "baslik": title, "sayfadaki_tarih": page_date or "bilinmiyor",
             "dosya_yolu": new.relative_to(ROOT).as_posix(), "sha256": sha, "boyut": len(body),
             "http_last_modified": crawler.lm_iso(response.headers.get("last-modified")),
             "indirme_tarihi": datetime.now().astimezone().isoformat(timespec="seconds")}
    crawler.append_manifest(fresh)
    state.hashes[sha] = fresh["dosya_yolu"]
    return fresh


def approve(which: str) -> int:
    pending, superseded = load_json(PENDING_PATH), load_json(SUPERSEDED_PATH)
    ids = list(pending) if which == "all" else [i for i in pending if i == which]
    if not ids:
        print("Bekleyen kayıt bulunamadı.")
        return 1
    for i in ids:
        item = pending.pop(i)
        if item["eski_id"]:
            superseded[item["eski_id"]] = i
        print("Onaylandı:", item["baslik"])
    save_json(SUPERSEDED_PATH, superseded)
    save_json(PENDING_PATH, pending)
    return rebuild()


def start_database() -> None:
    """Bilgisayar yeniden başladıysa Qdrant kapalı kalmış olabilir. Docker kapalıysa sessizce geçilir."""
    docker = shutil.which("docker")
    if docker:
        subprocess.run([docker, "start", "rag-qdrant"], capture_output=True, timeout=60, creationflags=NO_WINDOW)
        time.sleep(5)


def rebuild() -> int:
    DIRTY_PATH.touch()  # yarım kalırsa sonraki çalıştırma yeniden dener
    start_database()
    for script in ("extract_text.py", "build_index.py"):
        result = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / script)], cwd=ROOT, creationflags=NO_WINDOW,
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(result.stdout, flush=True)
        if result.returncode:
            print(result.stderr[-1500:])
            print(f"{script} tamamlanamadı; Docker ve Ollama açıkken sonraki çalıştırmada yeniden denenecek.")
            return result.returncode
    DIRTY_PATH.unlink()
    return 0


def course_changes(old: dict, new: dict) -> list[str]:
    """İki dönemin ders listesi arasındaki farklar; ayrıntı sayfalarının yalnızca varlığı ve kaynağı karşılaştırılır."""
    a, b = ({c["kod"]: c for c in data["dersler"]} for data in (old, new))
    fields = ("ad", "akts", "tul", "tur", "yariyillar", "ayrintilar", "haftalik_konular", "degerlendirme")
    changes = [f"müfredat: {old['mufredat']} -> {new['mufredat']}"] if old["mufredat"] != new["mufredat"] else []
    changes += [f"yeni ders: {k} {b[k]['ad']}" for k in b.keys() - a.keys()]
    changes += [f"kaldırılan ders: {k} {a[k]['ad']}" for k in a.keys() - b.keys()]
    changes += [f"değişen ders: {k} {b[k]['ad']}" for k in a.keys() & b.keys() if any(a[k].get(f) != b[k].get(f) for f in fields)]
    return sorted(changes)


def refresh_courses() -> list[str]:
    """Kayıtlı her programın ders kataloğunu yeniden indirir. -> rapor satırları"""
    lines = []
    for path in sorted((ROOT / "data" / "processed" / "courses").glob("program_*.json")):
        old = json.loads(path.read_text(encoding="utf-8"))
        run = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / "crawl_course_catalog.py"),
                              "--program-id", str(old["program_id"]), "--refresh"], cwd=ROOT, creationflags=NO_WINDOW, capture_output=True)
        if run.returncode:
            lines.append(f"{old['program']}: yenilenemedi, önceki ders listesi kullanılıyor")
            continue
        changes = course_changes(old, json.loads(path.read_text(encoding="utf-8")))
        lines += [f"{old['program']}: {c}" for c in changes]
    return lines


def single_run():
    """Haftalık ve dönemlik çalıştırma çakışırsa aynı dosyalara iki süreç yazmasın. Süreç kapanınca kilit kalkar."""
    handle = (UPDATES / "running.lock").open("w")
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        handle.close()
        return None
    return handle


def write_report(result: dict, checked: int, seconds: float, pending: dict) -> Path:
    sections = [("Yeni belgeler", result["yeni"]), ("Değişen belgeler", result["degisen"]), ("Kaldırılan sayfalar", result["kaldirilan"]),
                ("Ders katalogları", result["dersler"]),
                ("Onay bekleyen yönetmelikler", [f"{v['baslik']} (`{k}`) - {v['url']}" for k, v in pending.items()])]
    lines = [f"# Güncelleme raporu - {date.today():%d.%m.%Y}", "",
             f"{checked} sayfa kontrol edildi, {seconds / 60:.0f} dakika sürdü. Ulaşılamayan: {len(result['ulasilamayan'])}."]
    for name, items in sections:
        lines += ["", f"## {name} ({len(items)})", *(f"- {x}" for x in items)]
    if result["kalan"]:
        lines += ["", f"{result['kalan']} yeni adres sonraki çalıştırmaya kaldı."]
    path = UPDATES / f"{datetime.now():%Y-%m-%d_%H%M}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--queue-only", action="store_true", help="sayfaları yeniden kontrol etmeden bekleyen yeni adresleri indirir")
    ap.add_argument("--approve", metavar="ID")
    ap.add_argument("--log", action="store_true", help="çıktıyı data/updates/last_run.log dosyasına yazar")
    ap.add_argument("--no-index", action="store_true", help="yalnızca indir ve raporla")
    args = ap.parse_args()
    UPDATES.mkdir(parents=True, exist_ok=True)
    lock = None if args.dry_run else single_run()
    if not lock and not args.dry_run:
        return 0  # başka bir güncelleme sürüyor
    if args.log:  # zamanlanmış görevde konsol yoktur
        sys.stdout = sys.stderr = (UPDATES / "last_run.log").open("w", encoding="utf-8", buffering=1)
    if args.approve:
        return approve(args.approve)

    report = ROOT / "data" / "processed" / "extraction_report.csv"
    with report.open(encoding="utf-8-sig", newline="") as f:
        labels = {r["id"]: r["guncellik"] for r in csv.DictReader(f)}
    known = latest_rows()
    targets = [] if args.queue_only else select(known, args.full, labels)
    print(f"{len(targets)} sayfa kontrol edilecek", dict(Counter(r["onerilen_kategori"] for r in targets)), flush=True)
    if args.dry_run:
        return 0

    for path in (crawler.MANIFEST_PATH, crawler.STATE_PATH):
        shutil.copy2(path, UPDATES / f"onceki_{path.name}")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s\t%(message)s", datefmt="%Y-%m-%d %H:%M:%S",
                        handlers=[logging.FileHandler(crawler.LOG_PATH, encoding="utf-8")])
    logging.getLogger("httpx").setLevel(logging.WARNING)
    crawler.MAX_RETRY = 1
    fetcher, state = crawler.Fetcher(), crawler.State.load()
    fetcher.client.timeout = 15
    robots = robotparser.RobotFileParser()
    _, body, _ = fetcher.get(f"https://{crawler.CANON_HOST}/robots.txt", any_type=True)
    robots.parse(body.decode("utf-8", "ignore").splitlines() if body else [])

    start, today = time.monotonic(), date.today()
    pending, superseded, missing = load_json(PENDING_PATH), load_json(SUPERSEDED_PATH), load_json(MISSING_PATH)
    result = {"yeni": [], "degisen": [], "kaldirilan": [], "ulasilamayan": [], "dersler": [], "kalan": 0}
    failures, reached, unreachable = Counter(), set(), []

    for n, row in enumerate(targets, 1):
        url, host = row["url"], urlsplit(row["url"]).hostname
        if failures[host] >= HOST_FAILURE_LIMIT or not robots.can_fetch(crawler.UA, url):
            result["ulasilamayan"].append(url)
            continue
        response, body, why = fetcher.get(url)
        if body is None:
            if why in ("http_404", "http_410"):
                unreachable.append(url)
            else:
                failures[host] += 1
                result["ulasilamayan"].append(url)
            continue
        failures[host] = 0
        reached.add(host)
        missing.pop(url, None)
        if row["tur"] == "html":
            for link, text in crawler.parse_html(body, url)[3]:
                if target := crawler.normalize(link, url):
                    state.add(target, 1, url, text)
        fresh = check_page(row, response, body, state)
        if fresh and row["onerilen_karar"] == "dahil":
            old_id, new_id = row["sha256"][:12], fresh["sha256"][:12]
            if row["onerilen_kategori"] == NEEDS_APPROVAL and row["tur"] != "html":
                pending[new_id] = {"eski_id": old_id, "baslik": fresh["baslik"], "url": url, "tarih": today.isoformat()}
            else:
                superseded[old_id] = new_id
                result["degisen"].append(f"{fresh['baslik']} - {url}")
        if n % 50 == 0:
            print(f"{n}/{len(targets)}, {time.monotonic() - start:.0f} sn", flush=True)

    for url in unreachable:
        if note_missing(missing, url, today):
            superseded[known[url]["sha256"][:12]] = None
            result["kaldirilan"].append(url)

    # Kontrol edilen sayfalarda görülen yeni adresler
    processed = 0
    fresh_links = sorted((x for x in state.queue if link_priority(x) < 5), key=link_priority)  # 5: kapsam dışı (ihale vb.)
    state.queue.clear()
    state.queue.extend(fresh_links)
    while state.queue and processed < MAX_NEW:
        url, _, source, anchor = state.queue.popleft()
        state.queued.discard(url)
        if url in state.visited or url in known or failures[urlsplit(url).hostname] >= HOST_FAILURE_LIMIT:
            continue
        # Derinlik sınırda verilir: yeni sayfanın kendi bağlantıları bu çalıştırmayı uzatmaz
        crawler.process(url, crawler.MAX_DEPTH, source, anchor, fetcher, state, robots)
        processed += 1
    result["kalan"] = len(state.queue)
    for url, row in latest_rows().items():
        if url not in known and row["onerilen_karar"] == "dahil":
            if row["onerilen_kategori"] == NEEDS_APPROVAL and row["tur"] != "html":
                pending[row["sha256"][:12]] = {"eski_id": None, "baslik": row["baslik"], "url": url, "tarih": today.isoformat()}
            else:
                result["yeni"].append(f"{row['baslik']} - {url}")

    state.save()
    save_json(PENDING_PATH, pending)
    save_json(SUPERSEDED_PATH, superseded)
    save_json(MISSING_PATH, missing)
    if args.full:
        result["dersler"] = refresh_courses()
    path = write_report(result, len(targets), time.monotonic() - start, pending)
    print(path.read_text(encoding="utf-8"), flush=True)
    changed = result["yeni"] or result["degisen"] or result["kaldirilan"] or result["dersler"] or DIRTY_PATH.exists()
    return rebuild() if changed and not args.no_index else 0


if __name__ == "__main__":
    raise SystemExit(main())
