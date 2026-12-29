"""Belgelerin tarihini, dönemini ve güncelliğini belirler. Bulunamayan bilgi tahmin edilmez."""
import re
import unicodedata
from datetime import date

DATE = r"(\d{1,2})\s*[./]\s*(\d{1,2})\s*[./]\s*((?:19|20)\d{2})"
AMENDMENT_RE = re.compile(r"degisiklik yapilmasi|amendment|amending")
PERIODIC = {"akademik_takvim", "burs_ucret"}
# Belirli bir güne ait sayfalar: /duyurular/detay/..., /etkinlikler/detay/2026/04/14/...
TIMELY_URL = re.compile(r"/(duyurular|haberler|etkinlikler|announcements?|news|events?)/(?:detay|detail)s?/", re.I)
EVENT_URL = re.compile(r"/(?:etkinlikler|events?)/", re.I)


MONTHS = {m: i for i, m in enumerate(
    "ocak subat mart nisan mayis haziran temmuz agustos eylul ekim kasim aralik".split(), 1)}


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.replace("İ", "i").replace("I", "i").lower().replace("ı", "i"))
    return "".join(c for c in text if not unicodedata.combining(c))


def _dates(text: str) -> list[date]:
    result = []
    for d, m, y in re.findall(DATE, text):
        try:
            result.append(date(int(y), int(m), int(d)))
        except ValueError:
            pass
    return result


def written_date(text: str) -> date | None:
    """'Tarih: 06 Mart 2026' veya 'Tarih: 06.03.2026'"""
    for d, month, y in re.findall(r"(\d{1,2})\s+([a-z]+)\s+((?:19|20)\d{2})", fold(text or "")):
        if month in MONTHS:
            return next(iter(_dates(f"{d}.{MONTHS[month]}.{y}")), None)
    return next(iter(_dates(text or "")), None)


def url_date(url: str) -> date | None:
    m = re.search(r"/(20\d{2})/(\d{1,2})/(\d{1,2})(?:/|$)", url)
    return next(iter(_dates(f"{m[3]}.{m[2]}.{m[1]}")), None) if m else None


def timely_label(url: str, title: str, when: date | None, today: date) -> tuple[str, str | None]:
    """Duyuru, haber ve etkinlikler için -> (güncellik, akademik yıl). Bilgi yetmezse 'belirsiz'."""
    now = current_academic_year(today)
    if EVENT_URL.search(url) and when:
        return ("eski" if when < today else "guncel"), current_academic_year(when)
    if period := academic_year(title):
        return ("eski" if period < now else "guncel"), period
    if not when:
        return "belirsiz", None
    period = current_academic_year(when)
    if period >= now:
        return "guncel", period
    # Yaz duyuruları çoğu zaman gelecek akademik yılla ilgilidir; son yazınkilere eski denemez
    if when.month in (6, 7, 8) and when.year == int(now[:4]):
        return "belirsiz", None
    return "eski", period


def date_in_text(text: str, today: date) -> date | None:
    """Belgenin kendi onay veya son değişiklik tarihi.

    Dayanak gösterilen kanunların tarihleri karışmasın diye yalnızca değişiklik notlarına,
    Resmî Gazete künyesine ve Senato/Mütevelli kararlarına bakılır.
    """
    found: list[date] = []
    for m in re.finditer(r"RG\s*[-–:]\s*" + DATE, text):
        found += _dates(m[0])
    head = fold(text[:500])
    if "resmi gazete" in head:  # Resmî Gazete çıktısı: "26 Nisan 2020 PAZAR"
        for d, month, y in re.findall(r"(\d{1,2})\s+([a-z]+)\s+((?:19|20)\d{2})", head):
            if month in MONTHS:
                found += _dates(f"{d}.{MONTHS[month]}.{y}")
    tail = re.search(r"(?:Yönetmeliğin|Yönergenin)\s+Yayımlandığı\s+Resm[iî]\s+Gazete.*", text[-3000:], re.S)
    if tail:
        found += _dates(tail[0])
    for part in (text[:1500], text[-2500:]):
        for m in re.finditer(DATE, part):
            around = fold(part[max(0, m.start() - 120):m.end() + 120])
            if re.search(r"senato|mutevelli|senate|board of trustees", around) and \
                    re.search(r"karar|onay|kabul|decision|approv|resolution", around):
                found += _dates(m[0])
    valid = [d for d in found if date(1990, 1, 1) <= d <= today]
    return max(valid, default=None)


def academic_year(text: str) -> str | None:
    """Metindeki ilk akademik yıl: '2026-2027'."""
    for a, b in re.findall(r"(?<!\d)(20\d{2})\s*[-–/]\s*(20\d{2})(?!\d)", text):
        if int(b) == int(a) + 1:
            return f"{a}-{b}"
    return None


MONTH_NAMES = ("ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık")
# Takvim sayfaları ayı kısaltabiliyor: "28 Oca 2026", "25 May (Mayıs) 2026"
DATED = re.compile(rf"\d\s+({'|'.join([*MONTH_NAMES, *(m[:3] for m in MONTH_NAMES)])})(?:\s*\(\w+\))?\s+(20\d{{2}})")


def year_from_dates(text: str, minimum: int = 5) -> str | None:
    """Akademik yılı yazmayan takvimin yılı: tarihlerin çoğunun düştüğü akademik yıl.

    Yaz öğretimi eylüle, güz hazırlıkları temmuza taştığı için hepsinin aynı yılda olması beklenmez.
    """
    found = DATED.findall(text.replace("İ", "i").replace("I", "ı").lower())
    if len(found) < minimum:
        return None
    years = [current_academic_year(date(int(y), [n[:3] for n in MONTH_NAMES].index(m[:3]) + 1, 1)) for m, y in found]
    common = max(set(years), key=years.count)
    return common if years.count(common) >= 0.6 * len(years) else None


def asked_academic_year(question: str) -> str | None:
    """"2026-2027 yaz okulu" ve "2027 bahar" -> "2026-2027"; "2026 güz" -> "2026-2027"."""
    if period := academic_year(question):
        return period
    q = question.replace("İ", "i").replace("I", "ı").lower()
    year = re.search(r"(?<!\d)20\d{2}(?!\d)", q)
    if not year:
        return None
    if "güz" in q:
        return f"{year[0]}-{int(year[0]) + 1}"
    return f"{int(year[0]) - 1}-{year[0]}" if re.search(r"bahar|\byaz (?:okul|öğret|dönem)", q) else None


def current_academic_year(today: date) -> str:
    start = today.year if today.month >= 9 else today.year - 1
    return f"{start}-{start + 1}"


def find_date(title: str, url: str, text: str, page_date: str, today: date) -> tuple[str | None, str]:
    """-> (ISO tarih | None, kaynak). Sıra: metin, başlık, URL, sayfa tarihi."""
    d = date_in_text(text, today)
    if d:
        return d.isoformat(), "metin"
    for value, source in ((title, "baslik"), (url, "url"), (page_date, "sayfa")):
        iso = re.search(r"(20\d{2})-(\d{2})-(\d{2})", value or "")
        found = _dates(value or "")
        if iso:
            found += _dates(f"{iso[3]}.{iso[2]}.{iso[1]}")
        found = [x for x in found if x <= today]
        if found:
            return max(found).isoformat(), source
    return None, "yok"


def version_key(title: str) -> str:
    """Aynı belgenin sürümlerini eşleştiren sadeleştirilmiş başlık."""
    t = fold(title)
    t = re.sub(r"\(.*?\)|\bpdf\b|\|.*$|t\.?\s*c\.?\s|dogus universitesi|dogus university|icin tiklayiniz", " ", t)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


REPEALED = re.compile(r"[^;\n]*?yürürlükten\s+kald[ıi]r[ıi]l", re.I)
# Yönerge başlıklarının ortak sözcükleri; belgeyi tek başına ayırt etmez
COMMON_WORDS = {"yonergesi", "yonetmeligi", "yonerge", "yonetmelik", "programi", "ve", "ile", "iliskin", "esaslari", "usul"}


def mark_repealed(docs: list[dict]) -> None:
    """Başka bir belgenin adını ve onay tarihini vererek yürürlükten kaldırdığı belgeyi "eski" yapar."""
    rules = [d for d in docs if d["kategori"] == "yonetmelik_yonerge" and d["belge_tarihi"]]
    for newer in rules:
        for section in newer.get("bolumler", []):
            for clause in REPEALED.findall(section["metin"]):
                named, days = set(fold(re.sub(r"[^\w\s]", " ", clause)).split()), {x.isoformat() for x in _dates(clause)}
                for old in rules:
                    own = set(version_key(old["baslik"]).split()) - COMMON_WORDS
                    if old["belge_tarihi"] in days and old["belge_tarihi"] < newer["belge_tarihi"] and own and own <= named:
                        old["guncellik"], old["yeni_surum"] = "eski", newer.get("yeni_surum") or newer["id"]


def label_documents(docs: list[dict], today: date) -> None:
    """Belgelere guncellik, yeni_surum, ayni_belge ve ana_belge alanlarını ekler (yerinde)."""
    now = current_academic_year(today)
    groups: dict[tuple, list[dict]] = {}
    for d in docs:
        d.update(guncellik="belirsiz", yeni_surum=None, ayni_belge=[], ana_belge=None)
        d["degisiklik_belgesi"] = bool(
            AMENDMENT_RE.search(fold(f"{d['baslik']} {d.get('baglanti_metni', '')}")))
        if d["kategori"] in PERIODIC:
            if d["gecerlilik_donemi"]:
                d["guncellik"] = "eski" if d["gecerlilik_donemi"] < now else "guncel"
        elif d["tur"] != "html":
            # Web sayfaları sürüm taşımaz; belge tarihi olmadan güncel denemez
            groups.setdefault((d["dil"], version_key(d["baslik"])), []).append(d)

    for d in docs:
        if d["guncellik"] != "belirsiz" or d["kategori"] == "yonetmelik_yonerge":
            continue  # eski tarihli yönetmelik yürürlükte olabilir
        title = f"{d['baslik']} {d.get('baglanti_metni') or ''}"
        if TIMELY_URL.search(d["url"]):
            when = date.fromisoformat(d["belge_tarihi"]) if d["belge_tarihi"] else None
            d["guncellik"], period = timely_label(d["url"], title, when, today)
        elif period := academic_year(title) or d["gecerlilik_donemi"]:
            d["guncellik"] = "eski" if period < now else "guncel"
        d["gecerlilik_donemi"] = d["gecerlilik_donemi"] or period

    for (_, key), group in groups.items():
        dated = [d for d in group if d["belge_tarihi"]]
        if not dated or not key:
            continue
        newest = max(dated, key=lambda d: d["belge_tarihi"])
        for d in dated:
            if d["belge_tarihi"] == newest["belge_tarihi"]:
                d["guncellik"] = "guncel"
                d["ayni_belge"] = [x["id"] for x in dated
                                   if x is not d and x["belge_tarihi"] == d["belge_tarihi"]]
            else:
                d["guncellik"], d["yeni_surum"] = "eski", newest["id"]
    mark_repealed(docs)

    for d in docs:
        if d["degisiklik_belgesi"]:
            base = re.sub(r"(?:nde|nda)?\s*degisiklik yapilmasi.*$", "", version_key(d["baslik"])).strip()
            match = next((x for x in docs if x is not d and not x["degisiklik_belgesi"] and x["dil"] == d["dil"]
                          and base and version_key(x["baslik"]).startswith(base)), None)
            d["ana_belge"] = match["id"] if match else None
