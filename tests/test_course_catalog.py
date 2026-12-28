"""Ders kataloğu ayrıştırıcısının testleri (ağ bağlantısı gerektirmez)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from crawl_course_catalog import (  # noqa: E402
    form_fields, parse_course, parse_curriculum, previous_curriculum, with_source,
)


def course_row(course_id: int, code: str, name: str) -> str:
    return (f'<tr><td></td><td><a id="x_btnDersKod_1" onclick="return prolizOpenCourseDetails({course_id});">'
            f"{code}</a></td><td>{name}</td><td>3+0+2</td><td>Zorunlu</td><td>5</td><td></td><td>Yüz Yüze</td></tr>")


CURRICULUM = f"""
<div>MÜHENDİSLİK FAKÜLTESİ / ÖRNEK PROGRAM - Dersler</div>
<select name="cmbYillar"><option value="1">2025</option><option value="2" selected>2026</option></select>
<table id="grdBolognaDersler">
<tr><td></td><td></td><td>1.Yarıyıl Ders Planı</td></tr>
<tr><td></td><td>Ders Kodu</td><td>Ders Adı</td><td>T+U+L</td><td>Tür</td><td>AKTS</td></tr>
{course_row(10, "COME 107", "Programming I")}
<tr><td></td><td></td><td></td><td></td><td>Toplam AKTS</td><td>30</td></tr>
<tr><td></td><td></td><td>2.Yarıyıl Ders Planı</td></tr>
{course_row(11, "COME 108", "Programming II")}
{course_row(10, "COME 107", "Programming I")}
</table>"""

COURSE = """
<table id="grdDers"><tr><th>Kodu</th><th>AKTS</th></tr><tr><td>COME 107</td><td>5</td></tr></table>
<table><tr><td><span id="dlDers_DERS_ONKOSULLabelh_0">Ön Koşulları</span></td><td> Yok </td></tr>
<tr><td><span id="dlDers_YONTEMTEKNIKLabelh_0">Yöntem</span></td><td></td></tr></table>
<table id="grd_degerlendirme"><tr><th>Çalışma</th><th>Katkı</th></tr>
<tr><td>Ara Sınav</td><td>%\n 40</td></tr></table>"""


def test_curriculum_reads_program_and_selected_year():
    data = parse_curriculum(CURRICULUM)
    assert data["program"] == "MÜHENDİSLİK FAKÜLTESİ / ÖRNEK PROGRAM"
    assert data["mufredat"] == "2026"


def test_curriculum_merges_course_repeated_in_two_semesters():
    courses = parse_curriculum(CURRICULUM)["dersler"]
    assert [(c["ders_id"], c["kod"], c["yariyillar"]) for c in courses] == [
        ("10", "COME 107", [1, 2]), ("11", "COME 108", [2])]


def test_course_reads_details_and_tables():
    course = parse_course(COURSE)
    assert course["ozet"] == {"Kodu": "COME 107", "AKTS": "5"}
    assert course["ayrintilar"] == {"Ön Koşulları": "Yok"}  # boş alan yazılmaz
    assert course["degerlendirme"] == [{"Çalışma": "Ara Sınav", "Katkı": "% 40"}]
    assert course["haftalik_konular"] == []


def test_course_without_record_is_marked_not_failed():
    course = parse_course('<table id="grdDers"><tr><td>Kayıt Yok...</td></tr></table>')
    assert course["ayrinti_var"] is False
    assert course["ozet"] == {} and course["ayrintilar"] == {}


def options(*names: str) -> str:
    items = "".join(f'<option value="{i}">{n}</option>' for i, n in enumerate(names))
    return f'<input type="hidden" name="__VIEWSTATE" value="abc"><select name="cmbYillar">{items}</select>'


def test_previous_curriculum_skips_special_programs():
    page = options("2026 (2026 MÜFREDATI)", "2025 (2025 YANDAL MÜFREDATI)", "2025 (2025 ÇAP MÜFREDATI)",
                   "2025 (2025 YÖS MÜFREDATI)", "2025 (2025 MÜFREDATI)", "2024 (2024 MÜFREDATI)")
    assert previous_curriculum(page) == ("4", "2025 (2025 MÜFREDATI)")


def test_previous_curriculum_does_not_jump_over_a_missing_year():
    assert previous_curriculum(options("2026 (2026 MÜFREDATI)", "2024 (2024 MÜFREDATI)")) is None


def test_form_fields_select_requested_curriculum():
    fields = form_fields(options("2026", "2025"), "1")
    assert fields["__VIEWSTATE"] == "abc"
    assert fields["__EVENTTARGET"] == "cmbYillar" and fields["cmbYillar"] == "1"


def test_source_marks_older_details_and_is_empty_without_details():
    course = {"kod": "COME 305", "akts": "5"}
    old = with_source(course, {"ayrinti_var": True}, "7", "2025", "eski")
    assert old["akts"] == "5" and old["ayrinti_kaynagi"]["guncellik"] == "eski"
    assert old["ayrinti_kaynagi"]["url"].endswith("curCourse=7&lang=tr")
    assert with_source(course, {"ayrinti_var": False}, "7", "2025", "eski")["ayrinti_kaynagi"] is None


def test_source_records_conflicts_with_current_plan():
    course = {"kod": "COME 302", "ad": "Advanced Data Analysis", "akts": "5"}
    detail = {"ayrinti_var": True, "ozet": {"Adı": "Information and Data Analysis", "AKTS": "5"}}
    source = with_source(course, detail, "7", "2025", "eski")["ayrinti_kaynagi"]
    assert source["planla_farklar"] == {"ad": "Information and Data Analysis"}


@pytest.mark.parametrize("parse", [parse_course, parse_curriculum])
def test_unexpected_page_raises(parse):
    with pytest.raises(ValueError):
        parse("<html><body>Giriş</body></html>")


def test_programs_listed_under_two_faculties_are_taken_once():
    from crawl_course_catalog import select_programs

    def row(program_id: str, name: str, curriculum: str, count: str = "100", level: str = "lisans") -> dict:
        return {"program_id": program_id, "ad": name, "mufredat": curriculum, "ders_sayisi": count, "duzey": level,
                "durum": "tamam" if curriculum else "hata"}
    rows = [row("4", "BİLGİSAYAR", "2026 (x)"), row("4191", "BİLGİSAYAR", "2026 (x)"),
            row("73", "SOSYOLOJİ", "2025 (x)"), row("4213", "SOSYOLOJİ", "", ""),
            row("26", "MATEMATİK", "2018 (x)"), row("9", "BİLGİSAYAR", "2026 (x)", level="doktora")]
    assert [r["program_id"] for r in select_programs(rows, 2026)] == ["4191", "73", "9"]


def test_programs_with_missing_courses_are_retried(tmp_path):
    from crawl_course_catalog import is_complete
    path = tmp_path / "program_1.json"
    assert not is_complete(path)
    path.write_text('{"eksik_dersler": ["A 1"], "dersler": []}', encoding="utf-8")
    assert not is_complete(path)
    path.write_text('{"eksik_dersler": [], "dersler": []}', encoding="utf-8")
    assert is_complete(path)
