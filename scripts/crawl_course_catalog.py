"""Herkese açık AKTS bilgi paketinden bir programın ders içeriklerini toplar.

Yalnızca /oibs/bologna/ altındaki, giriş istemeyen sayfaları okur. İndirilen dersler
data/raw/catalog/ altında saklanır; script yeniden çalışınca yalnızca eksikleri indirir.

Güncel müfredatta ayrıntısı yayımlanmamış dersler, bir önceki yılın müfredatındaki aynı
kodlu dersten tamamlanır ve kaynağı "eski" olarak etiketlenir.

Kullanım:
    python scripts/crawl_course_catalog.py --program-id 4 --limit 3   # deneme
    python scripts/crawl_course_catalog.py --program-id 4             # tüm program
    python scripts/crawl_course_catalog.py --program-id 4 --refresh   # önceki kopyayı arşivleyip baştan indirir
"""
import argparse
import json
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib import robotparser

import httpx
from bs4 import BeautifulSoup, Tag

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw" / "catalog"
OUT_DIR = ROOT / "data" / "processed" / "courses"

HOST = "https://obs.dogus.edu.tr"
BASE_URL = f"{HOST}/oibs/bologna/"
UA = "DOU-RAG-Student-Project/1.0 (akademik proje)"
DELAY = 1.5
MAX_RETRY = 3

# Sayfadaki tablo id'si -> JSON alanı
TABLES = {
    "grd_degerlendirme": "degerlendirme",
    "grd_akts": "is_yuku",
    "grdOgrenmeCiktilari": "ogrenme_ciktilari",
    "grdDersKonu": "haftalik_konular",
}


def clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def cells(row: Tag) -> list[str]:
    return [clean(c.get_text(" ")) for c in row.find_all(["td", "th"], recursive=False)]


def own_rows(table: Tag) -> list[Tag]:
    """İç içe tabloların satırlarını karıştırmadan tablonun kendi satırları."""
    return [r for r in table.find_all("tr") if r.find_parent("table") is table]


def parse_curriculum(html: bytes | str) -> dict:
    """Ders planı sayfası -> program adı, müfredat ve ders listesi (ders id'sine göre tekil)."""
    soup = BeautifulSoup(html, "lxml")
    table = soup.find(id="grdBolognaDersler")
    if table is None:
        raise ValueError("Ders planı tablosu bulunamadı")
    option = soup.select_one("select[name=cmbYillar] option[selected]") or \
        soup.select_one("select[name=cmbYillar] option")
    m = re.search(r"([^\n]+?)\s+-\s+Dersler", soup.get_text("\n"))

    courses: dict[str, dict] = {}
    semester = None
    for row in own_rows(table):
        values = cells(row)
        header = re.search(r"(\d+)\.\s*Yarıyıl", " ".join(values))
        if header:
            semester = int(header[1])
            continue
        link = row.find("a", id=re.compile("btnDersKod"))
        course_id = re.search(r"\((\d+)\)", link.get("onclick", "")) if link else None
        if not course_id or len(values) < 6:
            continue
        course = courses.setdefault(course_id[1], {
            "ders_id": course_id[1], "kod": values[1], "ad": values[2], "tul": values[3],
            "tur": values[4], "akts": values[5], "yariyillar": [],
        })
        if semester and semester not in course["yariyillar"]:
            course["yariyillar"].append(semester)
    return {
        "program": clean(m[1]) if m else "",
        "mufredat": clean(option.get_text()) if option else "",
        "dersler": list(courses.values()),
    }


def previous_curriculum(html: bytes | str) -> tuple[str, str] | None:
    """Seçili müfredattan bir önceki yılın ana müfredatı -> (değer, ad) | None.

    ÇAP, yandal ve YÖS müfredatları farklı ders planları olduğu için dikkate alınmaz.
    """
    options = [(o.get("value", ""), clean(o.get_text()), o.has_attr("selected"))
               for o in BeautifulSoup(html, "lxml").select("select[name=cmbYillar] option")]
    if not options:
        return None
    current = next((name for _, name, selected in options if selected), options[0][1])
    year = re.match(r"\d{4}", current)
    if not year:
        return None
    for value, name, _ in options:
        if name.startswith(str(int(year[0]) - 1)) and not re.search(r"ÇAP|YANDAL|YÖS", name, re.I):
            return value, name
    return None


def form_fields(html: bytes | str, curriculum: str) -> dict[str, str]:
    """Müfredat seçimini değiştiren form isteğinin alanları."""
    soup = BeautifulSoup(html, "lxml")
    fields = {h["name"]: h.get("value", "") for h in soup.select("input[type=hidden][name]")}
    return {**fields, "__EVENTTARGET": "cmbYillar", "__EVENTARGUMENT": "", "cmbYillar": curriculum}


def parse_course(html: bytes | str) -> dict:
    """Ders ayrıntı sayfası -> başlık bilgileri, ayrıntı alanları ve tablolar.

    Üniversite dersin ayrıntısını girmemişse ("Kayıt Yok") ayrinti_var False döner.
    """
    soup = BeautifulSoup(html, "lxml")
    head = soup.find(id="grdDers")
    if head is None:
        raise ValueError("Ders ayrıntı tablosu bulunamadı")
    rows = own_rows(head)
    has_detail = len(rows) >= 2
    result: dict = {
        "ayrinti_var": has_detail,
        "ozet": dict(zip(cells(rows[0]), cells(rows[1]))) if has_detail else {},
        "ayrintilar": {},
    }

    for label in soup.find_all("span", id=re.compile(r"^dlDers_.*Labelh_\d+$")):
        cell = label.find_parent("td")
        value = cell.find_next_sibling("td") if cell else None
        text = clean(value.get_text(" ")) if value else ""
        if text:
            result["ayrintilar"][clean(label.get_text())] = text

    for table_id, field in TABLES.items():
        table = soup.find(id=table_id)
        rows = [cells(r) for r in own_rows(table)] if table else []
        header = rows[0] if rows else []
        result[field] = [dict(zip(header, r)) for r in rows[1:] if len(r) == len(header) and any(r)]
    return result


class Client:
    def __init__(self):
        self.http = httpx.Client(headers={"User-Agent": UA}, timeout=30)
        self.last = 0.0
        self.robots = robotparser.RobotFileParser()
        r = self._request(f"{HOST}/robots.txt")
        # robots.txt yoksa (404) kısıt da yoktur
        self.robots.parse(r.text.splitlines() if r.status_code == 200 else [])

    def _request(self, url: str, data: dict | None = None) -> httpx.Response:
        for attempt in range(1, MAX_RETRY + 1):
            time.sleep(max(0.0, DELAY - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            try:
                r = self.http.post(url, data=data) if data else self.http.get(url)
                if r.status_code != 429 and r.status_code < 500:
                    return r
            except httpx.TransportError:
                if attempt == MAX_RETRY:
                    raise
            time.sleep(5 * attempt)
        raise RuntimeError(f"Sunucu yanıt vermedi: {url}")

    def get(self, path: str, data: dict | None = None) -> bytes:
        url = BASE_URL + path
        if not self.robots.can_fetch(UA, url):
            raise PermissionError(f"robots.txt izin vermiyor: {url}")
        r = self._request(url, data)
        # Yönlendirme izlenmez: giriş sayfasına düşmek yerine hata verilir
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}: {url}")
        return r.content


def detail_path(course_id: str) -> str:
    return f"progCourseDetails.aspx?curCourse={course_id}&lang=tr"


def load_course(client: Client, raw: Path, course_id: str) -> dict:
    """Dersi diskten, yoksa siteden okur. Yalnızca ayrıştırılabilen sayfalar saklanır."""
    file = raw / f"{course_id}.html"
    html = file.read_bytes() if file.exists() else client.get(detail_path(course_id))
    detail = parse_course(html)
    file.write_bytes(html)
    return detail


def with_source(course: dict, detail: dict, course_id: str, curriculum: str, status: str) -> dict:
    """Ders planı bilgisi + ayrıntı + kaynağı. Plan ile ayrıntı çelişiyorsa fark kaynağa yazılır."""
    summary = detail.get("ozet", {})
    differences = {field: summary[label] for field, label in (("ad", "Adı"), ("akts", "AKTS"))
                   if label in summary and summary[label].casefold() != course[field].casefold()}
    source = {"mufredat": curriculum, "guncellik": status, "url": BASE_URL + detail_path(course_id),
              "planla_farklar": differences}
    return {**course, **detail, "ayrinti_kaynagi": source if detail["ayrinti_var"] else None}


def archive(raw: Path, out: Path) -> None:
    """Önceki dönemin sayfalarını ve ders listesini saklar, silmez."""
    if not raw.exists():
        return
    target = raw.parent / "archive" / f"{raw.name}_{datetime.now():%Y%m%d_%H%M%S}"
    target.parent.mkdir(parents=True, exist_ok=True)
    raw.rename(target)
    if out.exists():
        shutil.copy2(out, target / out.name)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--program-id", type=int, required=True, help="bilgi paketindeki curSunit değeri")
    ap.add_argument("--limit", type=int, help="en fazla kaç ders işlensin")
    ap.add_argument("--refresh", action="store_true", help="kayıtlı sayfaları arşivleyip hepsini yeniden indirir")
    args = ap.parse_args()

    raw = RAW_DIR / str(args.program_id)
    out = OUT_DIR / f"program_{args.program_id}.json"
    if args.refresh:
        archive(raw, out)
    raw.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    client = Client()
    plan_path = f"progCourses.aspx?curSunit={args.program_id}&lang=tr"
    page = client.get(plan_path)
    (raw / "curriculum.html").write_bytes(page)
    data = parse_curriculum(page)
    todo = data["dersler"][: args.limit]
    print(f"{data['program']} | {data['mufredat']} | {len(data['dersler'])} ders", flush=True)

    previous = previous_curriculum(page)
    older: dict[str, dict] = {}
    if previous:
        old_page = client.get(plan_path, form_fields(page, previous[0]))
        old_data = parse_curriculum(old_page)
        if old_data["mufredat"] != previous[1]:
            raise RuntimeError(f"Beklenen müfredat gelmedi: {old_data['mufredat']}")
        (raw / "curriculum_previous.html").write_bytes(old_page)
        older = {c["kod"]: c for c in old_data["dersler"]}
        print(f"Önceki müfredat: {previous[1]} | {len(older)} ders", flush=True)

    done, failed = [], []
    for i, course in enumerate(todo, 1):
        try:
            detail = load_course(client, raw, course["ders_id"])
            result = with_source(course, detail, course["ders_id"], data["mufredat"], "guncel")
            old = older.get(course["kod"])
            if not detail["ayrinti_var"] and old:
                old_detail = load_course(client, raw, old["ders_id"])
                result = with_source(course, old_detail, old["ders_id"], previous[1], "eski")
            done.append(result)
        except (ValueError, RuntimeError, httpx.HTTPError) as e:
            failed.append(course["kod"])
            print(f"[HATA] {course['kod']}: {e}", flush=True)
        if i % 25 == 0:
            print(f"{i}/{len(todo)}", flush=True)

    if args.refresh and failed and out.exists():
        print(f"{len(failed)} ders indirilemedi; önceki ders listesi korunuyor. --refresh olmadan yeniden çalıştırın.")
        return 1
    out.write_text(json.dumps({
        "program_id": args.program_id, "program": data["program"], "mufredat": data["mufredat"],
        "indirme_tarihi": datetime.now().astimezone().isoformat(timespec="seconds"),
        "dersler": done,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    empty = sum(not c["ayrinti_var"] for c in done)
    filled = sum((c["ayrinti_kaynagi"] or {}).get("guncellik") == "eski" for c in done)
    print(f"Bitti: {len(done)} ders, {filled} tanesi önceki müfredattan tamamlandı, "
          f"{empty} tanesinin ayrıntısı yok, {len(failed)} hata -> {out.relative_to(ROOT).as_posix()}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
