"""Cevaptaki değerlerin kaynakla karşılaştırılması ve dil önceliği testleri."""
from backend.generation import answer as module
from backend.generation.facts import add_turkish_months, dates, unsupported
from backend.ingest.currency import asked_academic_year, year_from_dates
from backend.retrieval.vector import language, rank


def test_month_changed_in_translation_is_caught():
    source = "25 January 2027: Start of Spring Semester Classes"
    assert unsupported("Dersler 25 Nisan 2027'de başlıyor [3].", source) == ["25 Nisan"]
    assert unsupported("Dersler 25 Ocak 2027'de başlıyor [3].", source) == []


def test_english_months_get_their_turkish_name():
    assert add_turkish_months("25 January 2027: Start") == "25 January (Ocak) 2027: Start"
    assert add_turkish_months("Students may 2 apply") == "Students may 2 apply"


def test_date_formats_match_each_other():
    assert dates("7 Aralık 2026- 19 Aralık 2026") == dates("7-19 Aralık 2026") == dates("December 7-19, 2026")
    assert dates("26 Ekim-08 Kasım 2026") == {(26, 10), (8, 11)} and dates("30.04.2026") == {(30, 4)}
    assert dates("20 ARALIK") == {(20, 12)} and dates("APRIL 5") == {(5, 4)}


def test_grades_and_percentages_are_checked():
    source = "ortalamasının en az 3,00 olması ve en üst %20’de bulunması gerekir"
    assert unsupported("En az 3.00 ve ilk %20 [1].", source) == []
    assert unsupported("En az 2,72 ve ilk %25 [1].", source) == ["2,72", "25"]


def test_source_in_the_language_of_the_question_comes_first():
    hits = [{"belge_id": "en", "benzerlik": 0.66, "guncellik": "guncel", "metin": "Start of the spring semester and exams"},
            {"belge_id": "tr", "benzerlik": 0.64, "guncellik": "guncel", "metin": "Bahar dönemi derslerinin başlaması"}]
    assert language("Tek ders sınavı ne zaman?") == "tr" and language("When is the final exam?") == "en"
    assert language("5 January 2027: Registration period, 7 April 2027: Midterm Exams of Spring Semester") == "en"
    assert [h["belge_id"] for h in rank(hits, 2, question_language="tr")] == ["tr", "en"]
    assert [h["belge_id"] for h in rank(hits, 2, question_language="en")] == ["en", "tr"]


def test_wrong_value_is_replaced_by_the_source(monkeypatch):
    chunks = [{"arama_metni": "25 Ocak 2027: Derslerin Başlaması"}]
    sources = [{"no": 1, "alintilar": ["25 Ocak 2027: Derslerin Başlaması"]}]

    def verify(reply: str) -> tuple:
        monkeypatch.setattr(module, "chat", lambda *a: {"content": reply})
        return module.verify("Dersler ne zaman?", "25 Şubat 2027 [1].", sources, chunks)
    assert verify("25 Ocak 2027 [1].") == ("25 Ocak 2027 [1].", [])
    text, missing = verify("25 Mart 2027 [1].")
    assert "25 Ocak 2027" in text and "Mart" not in text and missing == []
    assert module.verify("s", "25 Şubat [1].", [{"no": 1, "alintilar": []}], chunks) == ("25 Şubat [1].", ["25 Şubat"])


def test_year_of_an_undated_calendar_is_found_from_its_dates():
    summer = "13 Temmuz 2026 | Başlangıç\n31 Ağustos- 05 Eylül 2026 | Final\n8 Temmuz 2026 | Kayıt\n22 Ağustos 2026 | Son gün"
    assert year_from_dates("13 Temmuz 2026, 14 Temmuz 2026, 20 AĞUSTOS 2026", 3) == "2025-2026"
    assert year_from_dates("13 Temmuz 2026, 25 Ocak 2027", 2) is None and year_from_dates("13 Temmuz 2026") is None
    assert year_from_dates(summer, 4) == "2025-2026"  # final sınavı eylüle taşsa da
    assert year_from_dates("28 Oca 2026\n16 Şub 2026\n25 May (Mayıs) 2026", 3) == "2025-2026"  # kısaltılmış aylar


def test_academic_year_in_the_question():
    assert asked_academic_year("2026-2027 yaz okulu ne zaman?") == asked_academic_year("2027 bahar finalleri") == "2026-2027"
    assert asked_academic_year("Güz 2026 kayıtları") == "2026-2027" and asked_academic_year("2027 yaz okulu") == "2026-2027"
    assert asked_academic_year("Finaller ne zaman?") is None and asked_academic_year("2026 ücretleri") is None


def test_document_of_another_year_goes_back():
    hits = [{"belge_id": "a", "benzerlik": 0.68, "guncellik": "belirsiz", "gecerlilik_donemi": "2025-2026", "metin": "Takvim"},
            {"belge_id": "b", "benzerlik": 0.65, "guncellik": "guncel", "gecerlilik_donemi": "2026-2027", "metin": "Takvim"}]
    assert [h["belge_id"] for h in rank(hits, 2, year="2026-2027")] == ["b", "a"]
    assert [h["belge_id"] for h in rank(hits, 2)] == ["a", "b"]


def test_past_calendar_page_without_a_year_is_outdated():
    from datetime import date

    from backend.ingest.currency import label_documents
    page = {"id": "1", "baslik": "Akademik Takvim", "url": "https://x.edu.tr/ogrenci/yaz-okulu/takvim", "kategori": "ogrenci_isleri",
            "tur": "html", "dil": "tr", "belge_tarihi": None, "gecerlilik_donemi": "2025-2026"}
    label_documents([page], date(2026, 12, 28))
    assert page["guncellik"] == "eski" and page["gecerlilik_donemi"] == "2025-2026"
