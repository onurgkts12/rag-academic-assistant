"""Menü/form temizliği, kopya işaretleme ve sınıflandırma kurallarının testleri."""
import pytest

from backend.ingest.corpus import mark_duplicates, remove_boilerplate
from crawl_classify import siniflandir

MENU = {"tip": "metin", "baslik": "Bilgisayar Mühendisliği", "metin": "Dersler\nStaj\nAkademik Kadro", "baglanti_orani": 1.0}


def page(i: int, *sections: dict, **extra) -> dict:
    return {"id": str(i), "url": f"https://fef.dogus.edu.tr/sayfa-{i}", "tur": "html", "durum": "tamam",
            "guncellik": "belirsiz", "karakter": 1000, "bolumler": [dict(s) for s in sections], **extra}


def content(i: int) -> dict:
    return {"tip": "metin", "baslik": "İçerik", "metin": f"{i} numaralı sayfanın kendine özgü açıklaması. " * 8}


def test_repeated_menu_is_removed_but_content_stays():
    docs = [page(i, MENU, content(i)) for i in range(3)]
    assert remove_boilerplate(docs) == 3
    assert [s["baslik"] for s in docs[0]["bolumler"]] == ["İçerik"]


def test_long_text_shared_by_a_few_pages_is_kept():
    shared = {"tip": "metin", "baslik": "Çift Anadal", "metin": "Başarılı öğrenciler çift anadal programına başvurabilir. " * 5}
    docs = [page(i, content(i), shared) for i in range(5)]
    remove_boilerplate(docs)
    assert all(len(d["bolumler"]) == 2 for d in docs)


def test_duplicates_point_to_the_original():
    docs = [page(1, content(1)), page(2, content(1), url="https://fef.dogus.edu.tr/s"), page(3, content(3))]
    assert mark_duplicates(docs) == 1
    assert docs[0]["kopya_asil"] == "2" and docs[1]["kopya_urller"] == [docs[0]["url"]]
    assert docs[2]["kopya_asil"] is None


@pytest.mark.parametrize("path, title, decision", [
    ("/docs/default-source/form-kutuphanesi/yaz-ogretimi-yonergesi.pdf", "PDF", "dahil"),
    ("/docs/default-source/default-document-library/ek.pdf", "tıklayınız", "kontrol_et"),
    ("/docs/default-source/%C4%B0hale-%C4%B0lanlar%C4%B1/danismanlik/teminat.pdf", "tıklayınız", "hariç"),
    ("/hazirlik/pop-1-%C3%B6grenci-listesi", "Öğrenci listesi", "hariç"),
    ("/kutuphane/uyelik", "Kütüphane", "dahil"),
])
def test_classification(path, title, decision):
    assert siniflandir(f"https://www.dogus.edu.tr{path}", title)[1] == decision


def test_person_lists_are_detected_by_content():
    from backend.ingest.privacy import contains_person_list
    students = "Sayı Öğrenci Numarası İsim\n" + "\n".join(f"{i} 2023012345{i:02d} Ad Soyad" for i in range(5))
    masked = "Ön Değerlendirme Tablosu\n" + "\n".join(f"Ay*** De*** {i}" for i in range(4))
    assert contains_person_list(students) and contains_person_list(masked)


def test_regulations_and_contact_details_are_not_person_lists():
    from backend.ingest.privacy import contains_person_list
    text = "2547 sayılı Kanun, RG-24/8/2021-31578. Tel: 0216 444 79 97, 12345678901, 98765432101, 11111111111"
    assert not contains_person_list(text + " Öğrenci numarası ile başvurulur. 2026-2027")


def test_short_list_shared_by_many_pages_is_kept_when_it_is_not_a_menu():
    documents = {"tip": "metin", "baslik": "Gerekli Belgeler", "metin": "Diploma\nTranskript\nALES belgesi", "baglanti_orani": 0.0}
    docs = [page(i, documents, content(i)) for i in range(30)]
    remove_boilerplate(docs)
    assert all(d["bolumler"][0]["baslik"] == "Gerekli Belgeler" for d in docs)


def test_html_reader_keeps_all_text_and_drops_only_form_fields(tmp_path):
    from backend.ingest.readers import read_html
    f = tmp_path / "a.html"
    f.write_text("""<body><h1>Önemli Tarihler</h1><div>Son gün <span>28 Ocak</span> <b>Cuma</b><p>Ba&amp;#351;vuru</p>devamı</div>
        <table><tr><td>A</td><td><p>B</p></td></tr></table>
        <label>Ad Soyad</label><p>E-posta</p><p>Cep Telefonu</p></body>""", encoding="utf-8")
    sections = read_html(f)["bolumler"]
    assert [s["metin"] for s in sections] == ["Son gün 28 Ocak Cuma\nBaşvuru\ndevamı\nA | B"]


def test_single_student_number_is_redacted():
    from backend.ingest.privacy import redact
    assert redact("Temsilci 202301234567, Tel 02164447997") == "Temsilci [numara gizlendi], Tel 02164447997"


def test_content_after_the_contact_form_keeps_the_previous_heading(tmp_path):
    from backend.ingest.readers import read_html
    f = tmp_path / "a.html"
    f.write_text("<h2>Kabul Şartları</h2><p>Diploma gerekir.</p><h3>Bize Ulaşın</h3><p>Ad Soyad</p><p>E-posta</p>"
                 "<p>Mesajınız</p><p>ALES en az 55 olmalıdır.</p>", encoding="utf-8")
    assert [(s["baslik"], s["metin"]) for s in read_html(f)["bolumler"]] == [
        ("Kabul Şartları", "Diploma gerekir."), ("Kabul Şartları", "ALES en az 55 olmalıdır.")]
