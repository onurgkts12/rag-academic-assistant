import json

import pytest

from backend.generation import answer as module

FIRST = "Staj en az kaç gün?"


@pytest.mark.parametrize(("question", "reply", "expected"), [
    ("Yurt dışında olur mu?", "Staj yurt dışında olur mu?", "Staj yurt dışında olur mu?"),
    ("Kim onaylıyor?", FIRST, f"{FIRST} Kim onaylıyor?"),  # model önceki soruyu tekrarladı
    ("Kaç dersten kalırsam okuldan atılırım?", FIRST, "Kaç dersten kalırsam okuldan atılırım?"),
    ("Kim onaylıyor?", "", "Kim onaylıyor?"),
])
def test_follow_up_never_loses_the_question(monkeypatch, question, reply, expected):
    monkeypatch.setattr(module, "chat", lambda *_, **__: {"content": json.dumps({"tam_soru": reply})})
    assert module.standalone_question(question, FIRST) == expected


def test_first_question_does_not_call_the_model(monkeypatch):
    monkeypatch.setattr(module, "chat", lambda *_, **__: pytest.fail("model çağrılmamalı"))
    assert module.standalone_question(FIRST, None) == FIRST


def test_plain_answer_gets_the_completed_question_too(monkeypatch):
    sent = []

    def chat(messages, *_, schema=None, **__):
        sent.append(messages[-1]["content"])
        return {"content": json.dumps({"tam_soru": "Stajı kim onaylıyor?"}) if schema else "Bilmiyorum.", "bitis": "stop"}
    monkeypatch.setattr(module, "chat", chat)
    result = module.plain_answer("Kim onaylıyor?", previous=FIRST)
    assert (result["soru"], result["anlasilan_soru"]) == ("Kim onaylıyor?", "Stajı kim onaylıyor?")
    assert "Stajı kim onaylıyor?" in sent[-1]
