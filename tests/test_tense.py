from datetime import date

import pytest

from backend.generation import answer as module
from backend.generation.tense import PAST_NOTE, wrong_tense

TODAY = date(2026, 12, 28)


@pytest.mark.parametrize(("text", "expected"), [
    ("Finaller 7 Aralık 2026 - 19 Aralık 2026 arasında yapılacaktır [1].", "gecmis"),
    ("Finaller 7-19 Aralık 2026 tarihlerinde gerçekleşmektedir.", "gecmis"),
    ("Finaller 7-19 Aralık 2026 tarihlerinde yapıldı [1].", None),
    ("Yaz okulu 5 Temmuz 2027 tarihinde başlamıştır.", "gelecek"),
    ("Yaz okulu 5 Temmuz 2027 tarihinde başlayacaktır.", None),
    ("Tarih 5 Temmuz 2027 olarak belirlenmiştir.", None),
    ("Kayıtlar 20 Aralık 2026 - 5 Ocak 2027 arasında yapılacaktır.", None),
    ("Başvuru 1 Aralık 2026 günü bitti.\nSınav 5 Ocak 2027 günü yapılacaktır.", None),
    ("Belge istenecektir.", None),
])
def test_wrong_tense(text, expected):
    assert wrong_tense(text, TODAY) == expected


def test_tense_is_fixed_only_if_facts_stay_the_same(monkeypatch):
    text = "Finaller 7-19 Aralık 2026 arasında yapılacaktır [1]."
    good = "Finaller 7-19 Aralık 2026 arasında yapıldı [1]."
    monkeypatch.setattr(module, "chat", lambda *_: {"content": good})
    assert module.fix_tense(text, TODAY) == good
    monkeypatch.setattr(module, "chat", lambda *_: {"content": "Finaller 8-19 Aralık 2026 arasında yapıldı [1]."})
    assert module.fix_tense(text, TODAY) == f"{text}\n\n{PAST_NOTE}"
