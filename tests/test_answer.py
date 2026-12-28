"""Kaynak numarası, güncellik ve sıralama kurallarının testleri (model ve veritabanı gerekmez)."""
from datetime import date

from backend.generation.answer import cited_numbers, currency_warning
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
    assert [h["belge_id"] for h in rank(hits, 6)] == ["a", "a", "a", "b"]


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
    source = {**hit("a", 0.9), "arama_metni": "x", "gecerlilik_donemi": None, "belge_tarihi": None}
    replies = iter([{"content": "", "bitis": "length"}, {"content": "Ortalama 3,00,既存 [1].", "bitis": "stop"},
                    {"content": "Ortalama 3,00 [1].", "bitis": "stop"}])
    used_thinking = []
    monkeypatch.setattr(module, "search", lambda q, n: [source])
    monkeypatch.setattr(module, "chat", lambda messages, think: used_thinking.append(think) or next(replies))
    result = module.answer("Ortalama?")
    assert result["cevap"] == "Ortalama 3,00 [1]." and used_thinking == [True, False, False]
