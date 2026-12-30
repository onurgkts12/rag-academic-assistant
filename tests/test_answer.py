"""Kaynak numarası, güncellik ve sıralama kurallarının testleri (model ve veritabanı gerekmez)."""
from datetime import date

import pytest

from backend.generation.answer import cited_numbers, currency_warning, drop_old_versions, related_documents
from backend.ingest.chunking import chunk_courses, page_context
from backend.retrieval.vector import asks_about_past, rank


def hit(doc: str, score: float, label: str = "guncel") -> dict:
    return {"belge_id": doc, "benzerlik": score, "guncellik": label}


def test_citations_outside_the_source_list_are_reported():
    assert cited_numbers("Ortalama 3,00 olmalı [1][3]. Süre [2, 9].", 4) == ([1, 2, 3], [9])


def test_current_document_goes_before_a_slightly_closer_outdated_one():
    assert [h["belge_id"] for h in rank([hit("eski", 0.72, "eski"), hit("yeni", 0.70)], 2)] == ["yeni", "eski"]


def test_one_document_cannot_fill_all_results():
    hits = [hit("a", 0.9 - i / 100) for i in range(6)] + [hit("b", 0.5)]
    assert [h["belge_id"] for h in rank(hits, 6, per_document=3)] == ["a", "a", "a", "b"]


def test_related_documents_are_close_current_and_not_repeated():
    def doc(name: str, score: float, label: str = "guncel") -> dict:
        return {"belge": name, "url": f"https://x.edu.tr/{name}", "puan": score, "guncellik": label}
    hits = [doc("Kaynak PDF | (106 KB)", 0.70), doc("Yakın", 0.68), doc("Yakın", 0.67), doc("Eski", 0.67, "eski"), doc("Uzak", 0.60)]
    assert [d["belge"] for d in related_documents(hits, [hits[0]])] == ["Yakın"]
    assert [d["belge"] for d in related_documents(hits, [])] == ["Kaynak", "Yakın"]
    assert related_documents([doc("İlgisiz", 0.50)], []) == [] and related_documents([], []) == []


def test_old_version_is_dropped_when_the_current_one_is_cited():
    def source(no: int, title: str, label: str) -> dict:
        return {"no": no, "belge": title, "guncellik": label}
    calendar = [source(1, "Takvim PDF | (106 KB)", "guncel"), source(3, "Takvim PDF | (99 KB)", "eski"), source(4, "Başka", "eski")]
    text, left = drop_old_versions("Finaller 7 Aralık [1][3]. Kayıt ocakta [3]. Diğer [3, 4].", calendar)
    assert text == "Finaller 7 Aralık [1]. Kayıt ocakta [1]. Diğer [1][4]." and [s["no"] for s in left] == [1, 4]
    assert drop_old_versions("Tek [4].", calendar[2:]) == ("Tek [4].", calendar[2:])


def test_warning_depends_on_source_currency():
    assert "eski" in currency_warning([hit("a", 1, "eski"), hit("b", 1)])
    assert "doğrulanamadı" in currency_warning([hit("a", 1, "belirsiz")])
    assert currency_warning([hit("a", 1), hit("b", 1, "belirsiz")]) is None


def test_generic_page_gets_its_department_from_the_url():
    assert page_context("https://myo.dogus.edu.tr/programlar/dis-ticaret/dersler") == "Meslek Yüksekokulu > dis ticaret"
    assert page_context("https://www.dogus.edu.tr/docs/default-source/x/y.pdf") is None


def test_course_without_details_says_so():
    course = {"ders_id": "1", "kod": "COME 1", "ad": "Ders", "tul": "3+0+0", "tur": "Zorunlu", "akts": "5", "yariyillar": [2], "ayrintilar": {}}
    chunks = chunk_courses({"program_id": 4, "program": "BM", "mufredat": "2026", "dersler": [course]})
    assert "yayımlanmamış" in chunks[0]["metin"] and chunks[1]["yer"] == "2. yarıyıl dersleri"


def test_older_documents_fall_further_behind():
    today = date(2026, 12, 28)
    old, recent = {**hit("2018", 0.75, "eski"), "gecerlilik_donemi": "2017-2018"}, {**hit("2026", 0.70, "eski"), "gecerlilik_donemi": "2025-2026"}
    assert [h["belge_id"] for h in rank([old, recent], 2, today=today)] == ["2026", "2018"]
    assert [h["belge_id"] for h in rank([old, recent], 2, today=today, penalize=False)] == ["2018", "2026"]


def test_questions_about_a_past_year_are_recognised():
    today = date(2026, 12, 28)
    assert asks_about_past("2023-2024 ücretleri neydi?", today)
    assert not asks_about_past("2026-2027 takvimi", today) and not asks_about_past("Final ne zaman?", today)


def test_runaway_thinking_and_foreign_script_are_handled(monkeypatch):
    from backend.generation import answer as module
    source = {**hit("a", 0.9), "arama_metni": "Ortalama 3,00", "gecerlilik_donemi": None, "belge_tarihi": None}
    replies = iter([{"content": "", "bitis": "length"}, {"content": "Ortalama 3,00,既存 [1].", "bitis": "stop"},
                    {"content": "Ortalama 3,00 [1].", "bitis": "stop"}])
    used_thinking = []
    source |= {"puan": 0.9, "belge": "A", "url": "https://x.edu.tr/a"}
    monkeypatch.setattr(module, "search", lambda q, n, collection: [source])
    monkeypatch.setattr(module, "chat", lambda messages, think: used_thinking.append(think) or next(replies))
    monkeypatch.setattr(module, "add_quotes", lambda *a: None)
    result = module.answer("Ortalama?")
    assert result["cevap"] == "Ortalama 3,00 [1]." and used_thinking == [True, False, False]


@pytest.mark.parametrize(("reply", "warned"), [("Taban puan 304,24.", True), ("Taban puan 304,24 [7].", True),
                                               ("Taban puan 304,24 [1].", False), ("Bu bilgi elimdeki belgelerde yok.", False)])
def test_answer_without_a_valid_source_carries_a_warning(monkeypatch, reply, warned):
    from backend.generation import answer as module
    source = {**hit("a", 0.9), "arama_metni": "Taban puan 304,24", "puan": 0.9, "belge": "A", "url": "https://x.edu.tr/a"}
    monkeypatch.setattr(module, "search", lambda q, n, collection: [source])
    monkeypatch.setattr(module, "chat", lambda messages, think: {"content": reply, "bitis": "stop"})
    monkeypatch.setattr(module, "add_quotes", lambda *a: None)
    result = module.answer("Taban puan kaç?")
    assert result["kaynaksiz"] is warned and result["uyari"] == (module.NO_SOURCE if warned else None)


def test_recommended_sampling_is_used_only_when_a_seed_is_given(monkeypatch):
    from backend.generation import answer as module
    source = {**hit("a", 0.9), "arama_metni": "Ortalama 3,00", "puan": 0.9, "belge": "A", "url": "https://x.edu.tr/a"}
    calls = []
    monkeypatch.setattr(module, "search", lambda q, n, collection: [source])
    monkeypatch.setattr(module, "chat", lambda messages, think, **options: calls.append(options) or {"content": "Ortalama 3,00 [1].", "bitis": "stop"})
    monkeypatch.setattr(module, "add_quotes", lambda *a: None)
    module.answer("Ortalama?")
    module.answer("Ortalama?", seed=7)
    assert calls == [{}, {"seed": 7, "sampling": module.SAMPLING}]


def test_identical_course_in_several_programs_is_written_once():
    def catalog(program_id: int, name: str, ects: str) -> dict:
        course = {"ders_id": str(program_id), "kod": "TÜR 101", "ad": "Türk Dili", "tul": "2+0+0", "akts": ects, "tur": "Zorunlu", "yariyillar": [1]}
        return {"program_id": program_id, "program": f"X FAKÜLTESİ / {name}", "mufredat": f"2026 (2026 {name})", "dersler": [course]}
    chunks = chunk_courses(catalog(7, "HUKUK", "2"), catalog(3, "GRAFİK", "2"), catalog(9, "MİMARLIK", "3"))
    courses = [c for c in chunks if c["belge_id"].startswith("ders-")]
    assert [c["belge_id"] for c in courses] == ["ders-3-3", "ders-9-9"]
    assert "2 programda ortak: GRAFİK; HUKUK" in courses[0]["metin"] and courses[0]["gecerlilik_donemi"] == "2026"
    assert "Program: X FAKÜLTESİ / MİMARLIK" in courses[1]["metin"]
    assert sum(c["belge_id"].startswith("plan-") for c in chunks) == 3
