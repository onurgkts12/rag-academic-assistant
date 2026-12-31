"""Güncelleme aracının kuralları (ağ gerekmez)."""
from datetime import date

from backend.ingest.versions import MANUAL_LABELS, active_rows, apply_versions
from update_site import MISSING_RUNS, course_changes, link_priority, note_missing, select, text_fingerprint


def row(url: str, sha: str = "a" * 64, kind: str = "html", category: str = "yonetmelik_yonerge", decision: str = "dahil") -> dict:
    return {"url": url, "sha256": sha, "tur": kind, "onerilen_kategori": category, "onerilen_karar": decision}


def test_weekly_run_skips_old_announcements_and_unrelated_pages():
    urls = {
        "liste": row("https://x/duyurular", category="duyuru", decision="kontrol_et"),
        "eski": row("https://x/duyurular/detay/a", "b" * 64, category="ogrenci_isleri"),
        "yeni": row("https://x/duyurular/detay/b", "c" * 64, category="ogrenci_isleri"),
        "yonerge": row("https://x/yonerge"), "bolum": row("https://x/bolum", category="bolum_ders_icerigi"),
    }
    labels = {"b" * 12: "eski", "c" * 12: "guncel"}
    names = lambda full: {k for k, r in urls.items() if r in select(urls, full, labels)}  # noqa: E731
    assert names(False) == {"liste", "yeni", "yonerge"}
    assert names(True) == {"liste", "yeni", "yonerge", "bolum"}


def test_page_code_changes_are_not_content_changes(tmp_path):
    pages = []
    for i, body in enumerate(("<p>Son gün 5 Ekim</p>", "<p>Son gün 5 Ekim</p>", "<p>Son gün 9 Ekim</p>")):
        pages.append(tmp_path / f"{i}.html")
        pages[-1].write_text(f"<html><body><script>token={i}</script>{body}</body></html>", encoding="utf-8")
    a, b, c = map(text_fingerprint, pages)
    assert a == b != c


def test_page_is_removed_only_after_being_missing_for_weeks():
    missing: dict = {}
    assert not note_missing(missing, "u", date(2027, 1, 4))
    assert not note_missing(missing, "u", date(2027, 1, 4)) and missing["u"]["sayi"] == 1
    assert not note_missing(missing, "u", date(2027, 1, 11))
    assert note_missing(missing, "u", date(2027, 1, 18)) and missing["u"]["sayi"] == MISSING_RUNS


def test_pending_and_replaced_versions():
    rows = [row("p", "1" * 64, "pdf"), row("p", "2" * 64, "pdf"), row("h", "3" * 64), row("h", "4" * 64)]
    superseded = {"1" * 12: "2" * 12, "3" * 12: "4" * 12}
    assert [r["sha256"][0] for r in active_rows(rows, {"2" * 12: {}}, {})] == ["1", "3", "4"]
    assert [r["sha256"][0] for r in active_rows(rows, {}, superseded)] == ["1", "2", "4"]
    docs = [{"id": "1" * 12, "guncellik": "guncel"}]
    apply_versions(docs, superseded)
    assert docs[0] == {"id": "1" * 12, "guncellik": "eski", "yeni_surum": "2" * 12}


def test_menu_and_random_suggestion_changes_are_ignored(tmp_path):
    prints = []
    for i, (menu, course) in enumerate((("Ücretler", "İcra"), ("Akademik Kadro", "Kooperatif"))):
        f = tmp_path / f"{i}.html"
        f.write_text(f"<h2>Bölüm</h2><ul><li><a>{menu}</a></li><li><a>Dersler</a></li></ul><h2>Şartlar</h2><p>ALES en az 55.</p>"
                     f"<p>{course} eğitimimize göz atabilirsiniz.</p>", encoding="utf-8")
        prints.append(text_fingerprint(f))
    assert prints[0] == prints[1]


def test_new_directives_are_downloaded_before_events():
    base = "https://www.dogus.edu.tr"
    items = [(f"{base}/etkinlikler/detay/2026/12/01/default-calendar/x", 1, "", "Söyleşi"),
             (f"{base}/docs/default-source/yonergeler/burs-yonergesi.pdf", 1, "", "Burs Yönergesi")]
    assert sorted(items, key=link_priority)[0][3] == "Burs Yönergesi"


def test_course_changes_are_reported():
    def course(code: str, ects: str = "5") -> dict:
        return {"kod": code, "ad": "Ders", "akts": ects, "tul": "3+0+0", "tur": "Zorunlu", "yariyillar": [1]}
    old = {"mufredat": "2026", "dersler": [course("A 1"), course("A 2"), course("A 3")]}
    new = {"mufredat": "2027", "dersler": [course("A 1"), course("A 2", "6"), course("A 4")]}
    assert course_changes(old, old) == []
    assert course_changes(old, new) == ["değişen ders: A 2 Ders", "kaldırılan ders: A 3 Ders", "müfredat: 2026 -> 2027", "yeni ders: A 4 Ders"]


def test_previous_catalogue_is_archived_not_deleted(tmp_path):
    from crawl_course_catalog import archive
    raw, out = tmp_path / "catalog" / "4", tmp_path / "program_4.json"
    raw.mkdir(parents=True)
    (raw / "ders.html").write_text("eski", encoding="utf-8")
    out.write_text("{}", encoding="utf-8")
    archive(raw, out)
    saved = next((tmp_path / "catalog" / "archive").iterdir())
    assert not raw.exists() and out.exists() and {f.name for f in saved.iterdir()} == {"ders.html", "program_4.json"}


def test_manual_labels_do_not_hide_the_document_or_override_updates():
    docs = [{"id": i, "guncellik": "guncel", "yeni_surum": None} for i in (*MANUAL_LABELS, "9" * 12)]
    apply_versions(docs, {})
    assert [d["guncellik"] for d in docs] == [*MANUAL_LABELS.values(), "guncel"]
    assert all(d["yeni_surum"] is None for d in docs)
    first = next(iter(MANUAL_LABELS))
    apply_versions(docs, {first: "8" * 12})
    assert docs[0]["yeni_surum"] == "8" * 12
