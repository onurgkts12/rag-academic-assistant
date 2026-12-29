import json

from backend.generation import check


def reply(monkeypatch, rows):
    monkeypatch.setattr(check, "chat", lambda *a, **k: {"content": json.dumps({"hatali": rows})})


def test_sentences_are_split_without_breaking_numbers_and_dates():
    text = "Oran en az %40'tır [1]. Ortalama 2.50 olmalı.\n1. Başvuru 7.12.2026 günü yapılır.\n\n- Ücret alınmaz."
    assert [s for _, s in check.split_sentences(text)] == [
        "Oran en az %40'tır [1].", "Ortalama 2.50 olmalı.", "1. Başvuru 7.12.2026 günü yapılır.", "- Ücret alınmaz."]


def test_unsupported_extra_is_removed_but_the_main_answer_stays(monkeypatch):
    row = lambda no: {"no": no, "neden": "x", "sonuc": "kaynakta_yok"}  # noqa: E731
    reply(monkeypatch, [row(1), row(3), row(9)])
    text, found = check.check_answer("?", "Evet [1]. Süre 20 gün [1].\nÜcret ödersiniz.", "")
    assert text == "Evet [1]. Süre 20 gün [1]."
    assert [(f["cumle"], f["silindi"]) for f in found] == [("Evet [1].", False), ("Ücret ödersiniz.", True)]


def test_unreadable_check_changes_nothing(monkeypatch):
    monkeypatch.setattr(check, "chat", lambda *a, **k: {"content": "bozuk"})
    assert check.check_answer("?", "Evet. Olur.", "") == ("Evet. Olur.", [])
