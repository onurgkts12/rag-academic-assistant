"""dogus.edu.tr tarayıcısı (Aşama 2b) — nazik, devam edilebilir, manifest üretir.

Kullanım:
    python scripts/crawl_site.py --max-urls 30            # deneme (state kaydedilir, sonra devam edilir)
    python scripts/crawl_site.py                           # tam tarama (kaldığı yerden devam)
"""
import argparse
import csv
import gzip
import hashlib
import json
import logging
import re
import signal
import sys
import time
from collections import Counter, deque
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib import robotparser
from urllib.parse import parse_qsl, unquote, urldefrag, urljoin, urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crawl_classify import _fold, siniflandir  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW_HTML = DATA / "raw" / "html"
RAW_FILES = DATA / "raw" / "files"
STATE_PATH = DATA / "crawl_state.json"
MANIFEST_PATH = DATA / "manifest.csv"
LOG_PATH = DATA / "crawl.log"
SKIPPED_PATH = DATA / "skipped.csv"

UA = "DOU-RAG-Student-Project/1.0 (akademik proje)"
BASE_HOST = "dogus.edu.tr"
CANON_HOST = "www.dogus.edu.tr"
DELAY = 1.5
MAX_URLS = 13_500  # toplam; kullanıcı onayıyla 10.000 → 12.000 → 13.500 (kuyruk bitsin diye)
MAX_DEPTH = 6
MAX_BYTES = 50 * 1024 * 1024
MAX_RETRY = 3
SITEMAP_INDEX = "https://www.dogus.edu.tr/sitemap/sitemap-index.xml"

FILE_EXT = {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx"}
SKIP_EXT = {
    "jpg", "jpeg", "png", "gif", "svg", "webp", "ico", "bmp", "tif", "tiff", "mp4", "avi", "mov", "wmv",
    "mkv", "webm", "mp3", "wav", "ogg", "woff", "woff2", "ttf", "eot", "otf", "css", "js", "map", "zip",
    "rar", "7z", "gz", "exe", "msi", "dmg", "apk", "json", "xml", "rss", "atom", "txt", "csv",
}
CT_TO_EXT = {
    "application/pdf": "pdf", "application/msword": "doc",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.ms-excel": "xls",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "application/vnd.ms-powerpoint": "ppt",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
}
# Giriş gerektiren / ilgisiz sistemler (alt alan adı ilk etiketi)
BLOCKED_SUBDOMAINS = {
    "obs", "ois", "lms", "uzem", "uzaktan", "mail", "webmail", "eposta", "posta", "sso", "login", "auth",
    "ebys", "personel", "pdb", "portal", "ogrenci-portal", "moodle", "kayit", "basvuru", "mobil", "vpn",
    "sinav", "ders", "bilgi", "intranet", "oys", "abs", "pys", "yoksis",
}
BLOCKED_PATH = re.compile(
    r"login|logout|giris|signin|sign-in|oturum|sifre|password|/arama|arama-sonuc|search|/sitefinity|"
    r"/odeme/|e-hizmetler|iletisim-formu|/api/|wp-admin|/feed|/rss",
    re.I,
)
# akademik-kadro/<birim>/<kisi> → bireysel akademisyen profili (kişisel veri) — atla
PERSON_PROFILE = re.compile(r"^/(?:en/)?(?:akademik-kadro|academic-staff)/[^/]+/[^/]+/?$", re.I)
CV_PATTERN = re.compile(r"(?:^|[^a-z])(cv|ozgecmis|özgeçmiş|resume|curriculum|vitae)(?:[^a-z]|$)", re.I)
TRACKING = re.compile(r"^(sfvrsn|utm_|fbclid|gclid|yclid|mc_|_ga|ref$|source$)", re.I)
LANG_PARAMS = {"sf_culture"}

MANIFEST_COLS = [
    "url", "kaynak_sayfa", "baslik", "tur", "dil", "dosya_yolu", "sha256", "boyut",
    "http_last_modified", "sayfadaki_tarih", "indirme_tarihi", "onerilen_kategori",
    "onerilen_karar", "gerekce",
]

# ---------------------------------------------------------------- Tarih filtresi
CUTOFF = date(2023, 1, 1)
# Yönetmelik/yönerge: tarihi ne olursa olsun alınır
DATE_EXEMPT = re.compile(
    r"yonetmelik|yonerge|usul[\s_-]*(?:ve[\s_-]*)?esas|kilavuz|dilekce|mufredat|ders[\s_-]*icerik|"
    r"(?<![a-z])form(?:u|lar|lari)?(?![a-z])|regulation|directive|mevzuat|guideline|curriculum|syllabus"
)
TIME_KINDS = [
    ("duyuru", r"duyuru|announcement"), ("haber", r"haber|news|gundemdekiler"),
    ("etkinlik", r"etkinlik|event"), ("akademik_takvim", r"takvim|calendar"),
    ("sinav_programi", r"sinav|exam"), ("ucret", r"ucret|tuition|\bfees?\b"),
    ("burs", r"burs|scholarship"),
]
YEAR_RE = re.compile(r"(?<!\d)(19[89]\d|20[0-3]\d)(?!\d)")
SKIPPED_COLS = ["url", "sebep", "tespit_yontemi"]


def time_kind(url: str, extra: str = "") -> str | None:
    """Zamana bağlı içerik türü (URL yolundan); URL/ek metinde (bağlantı metni, başlık) muaf ifade → None."""
    p = _fold(unquote(urlsplit(url).path))
    if extra and DATE_EXEMPT.search(_fold(extra)):
        return None
    if DATE_EXEMPT.search(p):
        return None
    for kind, pat in TIME_KINDS:
        if re.search(pat, p):
            return kind
    return None


def max_year(text: str) -> int | None:
    ys = [int(y) for y in YEAR_RE.findall(text or "")]
    return max(ys) if ys else None  # "2021-2022" -> 2022 (2023'e uzanan akademik yıl alınır)


def to_date(text: str) -> date | None:
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", text or "")
    try:
        if m:
            return date(int(m[1]), int(m[2]), int(m[3]))
        m = re.search(r"(\d{1,2})[./](\d{1,2})[./]((?:19|20)\d{2})", text or "")
        if m:
            return date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        pass
    return None


def date_filter_url(url: str, anchor: str = "", title: str = ""):
    """URL (ve dosyaysa bağlantı metni) yılına göre. -> (sebep, yontem) | None
    Bağlantı metni/başlıkta muaf ifade (kılavuz, form...) varsa filtre uygulanmaz."""
    kind = time_kind(url, f"{anchor} {title}")
    if not kind:
        return None
    path = unquote(urlsplit(url).path)
    y = max_year(path)
    if y is not None:
        return (f"{kind}, {y}", "url_yili") if y < CUTOFF.year else None
    if path.rsplit(".", 1)[-1].lower() in FILE_EXT:
        y = max_year(anchor)
        if y is not None and y < CUTOFF.year:
            return f"{kind}, {y}", "baglanti_metni_yili"
    return None


log = logging.getLogger("crawl")
STOP = False


# ---------------------------------------------------------------- URL yardımcıları
def host_in_scope(host: str) -> bool:
    host = host.lower()
    return host == BASE_HOST or host.endswith("." + BASE_HOST)


def normalize(url: str, base: str | None = None) -> str | None:
    if base:
        url = urljoin(base, url)
    url, _ = urldefrag(url.strip())
    sp = urlsplit(url)
    if sp.scheme not in ("http", "https") or not sp.hostname:
        return None
    host = sp.hostname.lower()
    if ".." in host or host.startswith(".") or host.endswith("."):
        return None  # bozuk host (boş etiket): idna hatasına yol açar
    if host == BASE_HOST:
        host = CANON_HOST
    path = re.sub(r"/{2,}", "/", sp.path or "/")
    ext = path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
    if not ext and len(path) > 1:
        path = path.rstrip("/").lower()  # Sitefinity yolları büyük/küçük harf duyarsız
    q = [(k, v) for k, v in parse_qsl(sp.query, keep_blank_values=True) if not TRACKING.match(k)]
    if ext in FILE_EXT:
        q = []
    q.sort()
    query = "&".join(f"{k}={v}" for k, v in q)
    return urlunsplit(("https", host, path, query, ""))


def skip_reason(url: str) -> str | None:
    """None → taranabilir. Aksi halde atlama nedeni (kısa kod)."""
    sp = urlsplit(url)
    host = sp.hostname or ""
    if not host_in_scope(host):
        return "kapsam_disi_alan"
    sub = host[: -len(BASE_HOST) - 1] if host != BASE_HOST else ""
    if sub and sub.split(".")[0] in BLOCKED_SUBDOMAINS:
        return "giris_gerektiren_sistem"
    if BLOCKED_PATH.search(unquote(sp.path)):
        return "giris_arama_form_yolu"
    # Akademisyen profil sayfaları (PERSON_PROFILE) kullanıcı kararıyla artık indirilir
    # (öğrenciler "bu dersin hocası kim" diye soracak). Kişisel CV dosyaları aşağıda hâlâ atlanır.
    if sp.query:
        keys = {k for k, _ in parse_qsl(sp.query)}
        if not keys <= LANG_PARAMS:
            return "sorgu_parametreli_url"
    segs = [s for s in sp.path.split("/") if s]
    if len(segs) > 8 or any(segs.count(s) > 2 for s in segs):
        return "olasi_dongu"
    ext = segs[-1].rsplit(".", 1)[-1].lower() if segs and "." in segs[-1] else ""
    if ext in SKIP_EXT:
        return f"uzanti_{ext}"
    if ext in FILE_EXT and CV_PATTERN.search(unquote(sp.path)):
        return "kisisel_cv"
    return None


def guess_lang(url: str, html_lang: str | None) -> str:
    sp = urlsplit(url)
    if re.match(r"^/en(/|$)", sp.path) or sp.hostname.startswith("en.") or "sf_culture=en" in sp.query:
        return "en"
    if html_lang:
        return "en" if html_lang.lower().startswith("en") else "tr"
    return "tr"


def safe_name(url: str, ext: str) -> str:
    sp = urlsplit(url)
    stem = unquote(sp.path.strip("/")) or "index"
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem.replace("/", "__"))[:90].strip("._") or "index"
    stem = re.sub(rf"\.{ext}$", "", stem, flags=re.I)
    host = sp.hostname.replace(f".{BASE_HOST}", "").replace(BASE_HOST, "www")
    h = hashlib.sha1(url.encode()).hexdigest()[:8]
    return f"{host}__{stem}__{h}.{ext}"


# ---------------------------------------------------------------- Durum
class State:
    def __init__(self):
        self.queue: deque = deque()  # (url, depth, kaynak, anchor)
        self.queued: set = set()
        self.visited: set = set()
        self.hashes: dict = {}  # sha256 -> dosya_yolu
        self.skipped: dict = {}  # neden -> [sayı, örnek url'ler]
        self.errors: dict = {}  # url -> neden
        self.fetched = 0
        self.saved = Counter()
        self.sitemap_done = False
        self.date_skipped: set = set()
        self.recheck: set = set()  # başlık muafiyeti için yeniden çekilecek URL'ler

    def date_skip(self, url: str, sebep: str, yontem: str):
        if url in self.date_skipped:
            return
        self.date_skipped.add(url)
        new = not SKIPPED_PATH.exists()
        with SKIPPED_PATH.open("a", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if new:
                w.writerow(SKIPPED_COLS)
            w.writerow([url, sebep, yontem])
        log.info("%s\t-\ttarih_filtresi %s (%s)", url, sebep, yontem)

    def skip(self, reason: str, url: str):
        rec = self.skipped.setdefault(reason, [0, []])
        rec[0] += 1
        if len(rec[1]) < 8:
            rec[1].append(url)

    def add(self, url: str, depth: int, src: str, anchor: str = ""):
        if url in self.visited or url in self.queued:
            return
        r = skip_reason(url)
        if r:
            self.skip(r, url)
            return
        df = date_filter_url(url, anchor)
        if df:
            self.date_skip(url, *df)
            return
        self.queued.add(url)
        self.queue.append((url, depth, src, anchor))

    def save(self):
        tmp = STATE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps({
            "queue": list(self.queue), "visited": sorted(self.visited), "hashes": self.hashes,
            "skipped": self.skipped, "errors": self.errors, "fetched": self.fetched,
            "saved": dict(self.saved), "sitemap_done": self.sitemap_done,
            "date_skipped": sorted(self.date_skipped), "recheck": sorted(self.recheck),
        }, ensure_ascii=False), encoding="utf-8")
        tmp.replace(STATE_PATH)

    @classmethod
    def load(cls):
        st = cls()
        d = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        st.queue = deque(tuple(x) for x in d["queue"])
        st.queued = {x[0] for x in st.queue}
        st.visited = set(d["visited"])
        st.hashes, st.skipped, st.errors = d["hashes"], d["skipped"], d["errors"]
        st.fetched, st.saved, st.sitemap_done = d["fetched"], Counter(d["saved"]), d["sitemap_done"]
        st.date_skipped = set(d.get("date_skipped", []))
        st.recheck = set(d.get("recheck", []))
        return st


# ---------------------------------------------------------------- HTTP
class Fetcher:
    def __init__(self):
        self.client = httpx.Client(headers={"User-Agent": UA, "Accept-Language": "tr,en;q=0.8"},
                                   follow_redirects=True, timeout=httpx.Timeout(30.0))
        self.last = 0.0

    def _wait(self):
        dt = time.monotonic() - self.last
        if dt < DELAY:
            time.sleep(DELAY - dt)
        self.last = time.monotonic()

    def get(self, url: str, any_type: bool = False):
        """-> (response|None, body_bytes|None, neden). Tek istek, bekleme ve yeniden deneme içerir."""
        for attempt in range(1, MAX_RETRY + 1):
            self._wait()
            try:
                with self.client.stream("GET", url) as r:
                    code = r.status_code
                    if code == 429 or code >= 500:
                        wait = int(r.headers.get("Retry-After", 0) or 0) if r.headers.get("Retry-After", "").isdigit() else 0
                        log.info("%s\t%s\t%s", url, code, f"yeniden_dene {attempt}/{MAX_RETRY}")
                        time.sleep(min(max(wait, 5 * attempt), 60))
                        continue
                    ct = r.headers.get("content-type", "").split(";")[0].strip().lower()
                    cl = int(r.headers.get("content-length", 0) or 0)
                    if code >= 400:
                        return r, None, f"http_{code}"
                    if cl > MAX_BYTES:
                        return r, None, "50MB_ustu"
                    is_html = ct in ("text/html", "application/xhtml+xml")
                    if not is_html and ct not in CT_TO_EXT and not any_type:
                        ext = urlsplit(str(r.url)).path.rsplit(".", 1)[-1].lower()
                        if not (ct in ("application/octet-stream", "binary/octet-stream") and ext in FILE_EXT):
                            return r, None, f"icerik_turu_{ct or 'bilinmiyor'}"
                    buf = bytearray()
                    for chunk in r.iter_bytes():
                        buf += chunk
                        if len(buf) > MAX_BYTES:
                            return r, None, "50MB_ustu"
                    return r, bytes(buf), "ok"
            except (UnicodeError, httpx.InvalidURL):
                return None, None, "gecersiz_url"
            except (httpx.TransportError, httpx.TimeoutException) as e:
                log.info("%s\t-\t%s", url, f"hata {type(e).__name__} {attempt}/{MAX_RETRY}")
                time.sleep(5 * attempt)
        return None, None, "ulasilamadi"


# ---------------------------------------------------------------- Ayrıştırma
DATE_RE = re.compile(r"\b(\d{1,2}[./]\d{1,2}[./](?:19|20)\d{2}|(?:19|20)\d{2}-\d{2}-\d{2})\b")


def parse_html(content: bytes, url: str):
    soup = BeautifulSoup(content, "lxml")
    title = (soup.title.get_text(" ", strip=True) if soup.title else "") or \
            (soup.h1.get_text(" ", strip=True) if soup.h1 else "")
    html_lang = (soup.html.get("lang") if soup.html else None)
    date_s, src = "", ""
    for sel in ({"property": "article:published_time"}, {"name": "date"}, {"itemprop": "datePublished"}):
        m = soup.find("meta", attrs=sel)
        if m and m.get("content"):
            date_s, src = m["content"][:10], "meta"
            break
    if not date_s:
        t = soup.find("time")
        if t:
            date_s, src = (t.get("datetime") or t.get_text(strip=True))[:10], "time"
    if not date_s:
        main = soup.find("main") or soup.body
        m = DATE_RE.search(main.get_text(" ", strip=True)[:3000]) if main else None
        date_s, src = (m.group(1), "metin") if m else ("", "")
    links = []
    for a in soup.find_all("a", href=True):
        h = a["href"].strip()
        if h.lower().startswith(("mailto:", "tel:", "javascript:", "#", "data:")):
            continue
        links.append((h, a.get_text(" ", strip=True)[:120]))
    return re.sub(r"\s+", " ", title).strip(), html_lang, date_s, links, src


# ---------------------------------------------------------------- Manifest
def append_manifest(row: dict):
    new = not MANIFEST_PATH.exists()
    with MANIFEST_PATH.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_COLS)
        if new:
            w.writeheader()
        w.writerow(row)


def lm_iso(h: str | None) -> str:
    try:
        return parsedate_to_datetime(h).isoformat() if h else ""
    except Exception:
        return h or ""


# ---------------------------------------------------------------- Sitemap
def load_sitemap(fetcher: Fetcher, st: State):
    urls = []
    r, body, why = fetcher.get(SITEMAP_INDEX, any_type=True)
    log.info("%s\t%s\t%s", SITEMAP_INDEX, r.status_code if r else "-", why)
    todo = re.findall(r"<loc>(.*?)</loc>", body.decode("utf-8-sig", "ignore")) if body else []
    for sm in todo:
        r, body, why = fetcher.get(sm, any_type=True)
        log.info("%s\t%s\t%s", sm, r.status_code if r else "-", why)
        if not body:
            continue
        try:
            body = gzip.decompress(body)
        except OSError:
            pass
        urls += re.findall(r"<loc>(.*?)</loc>", body.decode("utf-8-sig", "ignore"))
    for u in urls:
        n = normalize(u)
        if n:
            st.add(n, 0, "sitemap")
    st.sitemap_done = True
    log.info("sitemap: %d URL okundu, kuyruk=%d", len(urls), len(st.queue))


# ---------------------------------------------------------------- Ana döngü
def process(url, depth, src, anchor, fetcher, st, robots):
    if not robots.can_fetch(UA, url):
        st.skip("robots_txt", url)
        log.info("%s\t-\trobots_engeli", url)
        return
    r, body, why = fetcher.get(url)
    code = r.status_code if r else "-"
    st.fetched += 1
    st.visited.add(url)
    if body is None:
        log.info("%s\t%s\t%s", url, code, why)
        if why.startswith(("http_", "ulasilamadi")):
            st.errors[url] = why
        else:
            st.skip(why, url)
        return

    final = normalize(str(r.url))
    if final and final != url:
        st.visited.add(final)
        reason = skip_reason(final)
        if reason:
            st.skip("yonlendirme_" + reason, url)
            log.info("%s\t%s\tyonlendirme_atlandi %s -> %s", url, code, reason, final)
            return
        url_eff = final
    else:
        url_eff = url

    ct = r.headers.get("content-type", "").split(";")[0].strip().lower()
    is_html = ct in ("text/html", "application/xhtml+xml")
    ext_u = urlsplit(url_eff).path.rsplit(".", 1)[-1].lower()
    ext = "html" if is_html else CT_TO_EXT.get(ct, ext_u if ext_u in FILE_EXT else "bin")
    sha = hashlib.sha256(body).hexdigest()

    title, html_lang, page_date, links, date_src = (
        parse_html(body, url_eff) if is_html else (None, None, "", [], ""))

    # Tarih filtresi (yönlendirme sonrası URL, sayfa tarihi, başlık yılı, Last-Modified — bu sırayla)
    df = date_filter_url(url_eff, anchor, title or "")
    kind = time_kind(url_eff, f"{anchor} {title or ''}")
    if not df and kind:
        d = to_date(page_date)
        if d:
            if (date_src in ("meta", "time") or re.search(r"detay|detail", url_eff)) and d < CUTOFF:
                df = (f"{kind}, {d.year}", "sayfa_tarihi")
        else:
            ty = max_year(title) if is_html else None
            if ty is not None:
                if ty < CUTOFF.year:
                    df = (f"{kind}, {ty}", "baslik_yili")
            else:
                lm = to_date(lm_iso(r.headers.get("last-modified")))
                if lm and lm < CUTOFF:
                    df = (f"{kind}, {lm.year}", "last_modified")
    if df:
        st.date_skip(url_eff, *df)
        return

    if is_html:
        for h, text in links:
            n = normalize(h, url_eff)
            if n and depth + 1 <= MAX_DEPTH:
                st.add(n, depth + 1, url_eff, text)
        # sayfa sitemap/akış dışı kişisel profil mi? (yol kuralı zaten süzdü)
    if is_html and re.search(r"sayfa bulunamad|page not found|404", title or "", re.I):
        log.info("%s	%s	soft_404", url, code)
        st.errors[url] = "soft_404"
        return
    if sha in st.hashes:
        log.info("%s\t%s\tmukerrer_icerik (%s)", url, code, st.hashes[sha])
        st.skip("mukerrer_icerik", url)
        return

    folder = RAW_HTML if is_html else RAW_FILES
    path = folder / safe_name(url_eff, ext)
    path.write_bytes(body)
    rel = path.relative_to(ROOT).as_posix()
    st.hashes[sha] = rel
    st.saved[ext] += 1
    baslik = title if is_html else (anchor or unquote(Path(urlsplit(url_eff).path).name))
    kat, karar, gerekce = siniflandir(url_eff, baslik, anchor)
    append_manifest({
        "url": url_eff, "kaynak_sayfa": src, "baslik": baslik, "tur": ext,
        "dil": guess_lang(url_eff, html_lang), "dosya_yolu": rel, "sha256": sha, "boyut": len(body),
        "http_last_modified": lm_iso(r.headers.get("last-modified")), "sayfadaki_tarih": page_date or "bilinmiyor",
        "indirme_tarihi": datetime.now().astimezone().isoformat(timespec="seconds"),
        "onerilen_kategori": kat, "onerilen_karar": karar, "gerekce": gerekce,
    })
    log.info("%s\t%s\tkaydedildi %s %dB", url_eff, code, ext, len(body))


def main():
    global STOP
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-urls", type=int, default=MAX_URLS)
    args = ap.parse_args()

    DATA.mkdir(exist_ok=True)
    RAW_HTML.mkdir(parents=True, exist_ok=True)
    RAW_FILES.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(level=logging.INFO, handlers=[
        logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
        format="%(asctime)s\t%(message)s", datefmt="%Y-%m-%d %H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    signal.signal(signal.SIGINT, lambda *_: globals().__setitem__("STOP", True))

    fetcher = Fetcher()
    robots = robotparser.RobotFileParser()
    r, body, _ = fetcher.get(f"https://{CANON_HOST}/robots.txt")
    robots.parse(body.decode("utf-8", "ignore").splitlines() if body else [])

    if STATE_PATH.exists():
        st = State.load()
        log.info("devam: ziyaret=%d kuyruk=%d", len(st.visited), len(st.queue))
    else:
        st = State()
        st.add(f"https://{CANON_HOST}/", 0, "seed")
        st.add(f"https://{CANON_HOST}/en", 0, "seed")
    if not st.sitemap_done:
        load_sitemap(fetcher, st)

    try:
        while st.queue and not STOP and st.fetched < args.max_urls:  # toplam (state'ten devam dahil)
            url, depth, src, anchor = st.queue.popleft()
            st.queued.discard(url)
            if url in st.visited:
                continue
            df = None if url in st.recheck else date_filter_url(url, anchor)
            if df:
                st.date_skip(url, *df)
                continue
            try:
                process(url, depth, src, anchor, fetcher, st, robots)
            except Exception as e:  # tek bir URL tüm taramayı düşürmesin
                log.info("%s\t-\tbeklenmeyen_hata %s: %s", url, type(e).__name__, str(e)[:120])
                st.errors[url] = f"beklenmeyen_hata {type(e).__name__}"
                st.visited.add(url)
            if st.fetched % 25 == 0:
                st.save()
            if st.fetched % 200 == 0:
                log.info("İLERLEME fetched=%d kuyruk=%d kaydedilen=%s hata=%d", st.fetched, len(st.queue),
                         dict(st.saved), len(st.errors))
    finally:
        st.save()
        log.info("DURDU fetched=%d kuyruk=%d kaydedilen=%s hata=%d", st.fetched, len(st.queue),
                 dict(st.saved), len(st.errors))


if __name__ == "__main__":
    main()
