import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
from verify_answers import summarize  # noqa: E402


def test_summary_separates_caught_errors_from_false_alarms():
    hit = [{"silindi": True}, {"silindi": False}]
    rows = [{"id": "a", "bulunan": hit}, {"id": "b", "bulunan": []}, {"id": "c", "bulunan": hit}, {"id": "d", "bulunan": []}]
    result = summarize(rows, {"a": True, "b": True, "c": False, "d": False})
    assert (result["hatali"], result["yakalanan"], result["hatasiz"], result["bosuna_isaretlenen"]) == (2, 1, 2, 1)
    assert result["hatasizdan_silinen_cumle"] == 1
