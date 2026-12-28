"""Ders kataloğu ayrıştırıcısının testleri (ağ bağlantısı gerektirmez)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from crawl_course_catalog import parse_course, parse_curriculum  # noqa: E402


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


@pytest.mark.parametrize("parse", [parse_course, parse_curriculum])
def test_unexpected_page_raises(parse):
    with pytest.raises(ValueError):
        parse("<html><body>Giriş</body></html>")
