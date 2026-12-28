"""Test seti denetleyicisi hatalı kayıtları yakalamalı."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
from check_test_set import problems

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
