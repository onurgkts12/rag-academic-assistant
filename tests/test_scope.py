import pytest

from backend.retrieval import scope
from backend.retrieval.vector import rank


@pytest.fixture(autouse=True)
def programs(monkeypatch):
    monkeypatch.setattr(scope, "program_words", lambda: frozenset({"psikoloji", "bilgisayar", "bütünleşik"}))


def hit(title: str, host: str = "www", score: float = 0.7) -> dict:
    return {"belge_id": title, "belge": title, "url": f"https://{host}.dogus.edu.tr/a", "metin": "ve", "benzerlik": score, "guncellik": "guncel"}


def test_graduate_documents_are_recognized():
    assert scope.is_graduate(hit("DOĞUŞ ÜNİVERSİTESİ LİSANSÜSTÜ YÖNETMELİĞİ")) and scope.is_graduate(hit("Mazeret Formu", "lisansustu"))
    assert not scope.is_graduate(hit("Önlisans ve Lisans Yönetmeliği")) and not scope.is_graduate(hit("Undergraduate Calendar"))


def test_scope_labels():
    assert scope.scope_label(hit("Staj Esasları", "muhendislik")) == "yalnızca Mühendislik Fakültesi"
    assert scope.scope_label(hit("Doktora Takvimi")) == "yalnızca lisansüstü" and scope.scope_label(hit("Yönerge")) == "üniversite geneli"


def test_question_scope():
    assert scope.asks_graduate("Tezli yüksek lisans kaç yıl?") and not scope.asks_graduate("Lisansta kaç yıl?")
    assert scope.names_unit("Psikoloji stajı kaç gün?") and scope.names_unit("COME 218 kaç AKTS?")
    assert scope.names_unit("Bilgisayarda staj kaç gün?") and not scope.names_unit("Bütünleme ne zaman?")
    assert not scope.names_unit("Staj en az kaç iş günü olmalı?")


def test_general_documents_go_first_unless_the_question_names_a_level_or_unit():
    hits = [hit("Lisansüstü Takvimi", score=0.72), hit("Fakülte Staj Esasları", "muhendislik", 0.74), hit("Genel Yönerge", score=0.70)]
    order = lambda q: [h["belge_id"] for h in rank(hits, 3, question=q)]  # noqa: E731
    assert order("Staj kaç gün?")[0] == "Genel Yönerge"
    assert order("Bilgisayar bölümünde staj kaç gün?")[0] == "Fakülte Staj Esasları"
    assert order("Yüksek lisans takvimi, fakülte")[1] == "Lisansüstü Takvimi"


def test_courses_of_other_programs_are_recognised(monkeypatch):
    monkeypatch.setattr(scope, "program_names", lambda: ("bilgisayar mühendisliği", "mühendislik", "hukuk"))
    asked = scope.asked_programs("Bilgisayar Mühendisliğinde bitirme projesi kaç AKTS?")
    assert asked == {"bilgisayar mühendisliği"}
    assert scope.is_other_program({"programlar": ["HUKUK"]}, asked)
    assert not scope.is_other_program({"programlar": ["HUKUK", "BİLGİSAYAR MÜHENDİSLİĞİ (İNGİLİZCE)"]}, asked)
    assert not scope.is_other_program({"belge": "Staj Yönergesi"}, asked) and not scope.is_other_program({"programlar": ["HUKUK"]}, set())


def test_course_level_comes_from_its_programs():
    assert scope.is_graduate({"programlar": ["BİLGİSAYAR MÜHENDİSLİĞİ (YL) (TEZSİZ)", "İŞLETME (DR)"]})
    assert not scope.is_graduate({"programlar": ["HUKUK", "HUKUK (YL)"]})


def test_unit_is_read_from_a_regulation_title():
    title = "DOĞUŞ ÜNİVERSİTESİ SANAT VE TASARIM FAKÜLTESİ GASTRONOMİ BÖLÜMÜ STAJ UYGULAMALARI"
    assert scope.unit_name({"belge": title, "tur": "pdf"}) == "Sanat ve Tasarım Fakültesi"
    assert scope.unit_name({"belge": "DOĞUŞ ÜNİVERSİTESİ YAZ ÖĞRETİMİ YÖNETMELİĞİ", "tur": "pdf"}) is None
    assert scope.unit_name({"belge": "Mühendislik Fakültesi öğrencileri ödül aldı", "tur": "html"}) is None


def test_university_rule_on_a_unit_site_covers_everyone():
    assert scope.scope_label(hit("DOĞUŞ ÜNİVERSİTESİ ÖĞRENCİ BURS, İNDİRİM VE DESTEK YÖNERGESİ", "lisansustu")) == "üniversite geneli"
    assert scope.scope_label(hit("DOĞUŞ ÜNİVERSİTESİ ÖNLİSANS-LİSANS BİTİRME PROJESİ YÖNERGESİ", "sbyo")) == "üniversite geneli"
    assert scope.scope_label(hit("DOĞUŞ ÜNİVERSİTESİ LİSANSÜSTÜ EĞİTİM YÖNETMELİĞİ", "lisansustu")) == "yalnızca lisansüstü"
    assert scope.scope_label(hit("DOĞUŞ ÜNİVERSİTESİ SAĞLIK BİLİMLERİ YÜKSEKOKULU STAJ YÖNERGESİ", "sbyo")) == "yalnızca Sağlık Bilimleri Yüksekokulu"
    assert scope.scope_label(hit("Staj Yönergesi", "muhendislik")) == "yalnızca Mühendislik Fakültesi"


def test_replaced_version_is_hidden_unless_the_question_asks_for_it():
    hits = [{**hit("Takvim (ilk hali)", score=0.9), "guncellik": "eski", "yeni_surum": "Takvim"}, hit("Takvim")]
    order = lambda q, **k: [h["belge_id"] for h in rank(hits, 3, question=q, **k)]  # noqa: E731
    assert order("Yatay geçiş başvurusu ne zaman?") == ["Takvim"]
    assert len(order("Eski takvimde başvuru ne zamandı?")) == 2 and len(order("2024 takvimi", penalize=False)) == 2
