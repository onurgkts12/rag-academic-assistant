"""Test seti denetleyicisi hatalı kayıtları yakalamalı."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
from check_test_set import overlaps, problems

DOC = {"bolumler": [{"madde": "3", "metin": "En çok  3 ders\nalınabilir."}, {"tarih": "5 Ocak", "metin": "Final"}]}


def question(quote: str, article: str | None, kind: str = "dogrudan", id_: str = "s1") -> dict:
    return {"id": id_, "soru": id_, "tur": kind, "kaynaklar": [{"belge_id": "d", "madde": article, "alinti": quote}]}


def check(*items: dict) -> list[str]:
    return problems(list(items), {"d": DOC}.get)


def test_exact_quotes_pass():
    assert check(question("3 ders alınabilir.", "3"), question("5 Ocak Final", None, id_="s2")) == []


def test_wrong_quote_article_and_type_are_reported():
    assert len(check(question("4 ders alınabilir.", "3"))) == 1
    assert len(check(question("3 ders alınabilir.", "4"))) == 1
    assert len(check(question("3 ders alınabilir.", "3", "cevapsiz"))) == 1
    assert len(check(question("3 ders alınabilir.", "3", "cok_parcali"))) == 1


def test_retrieval_coverage_ignores_spacing_and_punctuation():
    from eval.retrieval import coverage
    assert coverage(["en çok 3 ders", "yok"], ["Öğrenci en  çok 3 ders, alabilir."]) == 0.5
    assert coverage(["Final % 60"], ["Final %60"]) == 1


def test_answer_grades_are_checked_and_summarised():
    from eval.score_answers import problems as grade_problems
    from eval.score_answers import summary
    rows = {"s1": {"puan": "dogru", "yanlis_bilgi": False}, "s2": {"puan": "kismen", "yanlis_bilgi": True}}
    assert grade_problems({"rag": rows}, ["s1", "s2"]) == []
    assert len(grade_problems({"rag": rows}, ["s1", "s3"])) == 2
    assert summary(rows, ["s1", "s2"]) == {"soru": 2, "dogru": 1, "kismen": 1, "yanlis": 0, "bilmiyor": 0, "yanlis_bilgi": 1}


def test_overlaps_finds_shared_question_and_quote():
    dev = [{"id": "s1", "soru": "Yurt var mı?", "kaynaklar": [{"belge_id": "a", "alinti": "yurt yoktur"}]}]
    final = [
        {"id": "f1", "soru": "yurt  var mı?", "kaynaklar": []},
        {"id": "f2", "soru": "Nerede kalırım?", "kaynaklar": [{"belge_id": "a", "alinti": "Kampüste yurt yoktur."}]},
        {"id": "f3", "soru": "Başka soru", "kaynaklar": [{"belge_id": "b", "alinti": "yurt yoktur"}]},
    ]
    assert [p.split(":")[0] for p in overlaps(final, dev)] == ["f1", "f2"]
