from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import StaticPool

from backend.api import database, main

RESULT = {"soru": "Kaç ders?", "anlasilan_soru": "Kaç ders?", "cevap": "En çok 3 ders [1].", "bulunamadi": False, "uyari": None, "dogrulanamayan": [],
          "kaynaklar": [{"no": 1, "belge": "Yönetmelik PDF | (106 KB)", "yer": "Madde 9", "sayfalar": [2], "guncellik": "guncel",
                         "gecerlilik_donemi": None, "alintilar": ["en çok 3 ders alabilir"], "link": "https://x.edu.tr/a.pdf#page=2"}],
          "ilgili_belgeler": [{"belge": "Yaz Okulu", "birim": None, "link": "https://x.edu.tr/b"}]}


@pytest.fixture
def api(monkeypatch):
    memory = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    monkeypatch.setattr(database, "engine", lambda: memory)
    monkeypatch.setattr(main, "warm_up", lambda: None)
    monkeypatch.setattr(main, "answer", lambda question, previous: RESULT | {"soru": question, "anlasilan_soru": "Yazın kaç ders?" if previous else question})
    with TestClient(main.app) as client:
        yield client


def test_answer_is_returned_saved_and_rated(api):
    body = api.post("/ask", json={"question": "  Kaç ders?  "}).json()
    assert body["question"] == "Kaç ders?" and body["found"] and body["sources"][0]["title"] == "Yönetmelik"
    assert body["sources"][0]["status"] == "current" and body["sources"][0]["quotes"] == ["en çok 3 ders alabilir"]
    assert api.get(f"/answers/{body['id']}").json() == body
    for helpful in (True, False):  # fikrini değiştirebilir
        assert api.post(f"/answers/{body['id']}/feedback", json={"helpful": helpful}).status_code == 204


def test_follow_up_shows_how_it_was_understood(api):
    assert api.post("/ask", json={"question": "Peki kaç ders?", "previous_question": "Yaz okulu ne zaman?"}).json()["understood_question"] == "Yazın kaç ders?"
    assert api.post("/ask", json={"question": "Kaç ders?"}).json()["understood_question"] is None


def test_invalid_input_and_unknown_answers_are_rejected(api):
    assert api.post("/ask", json={"question": "  a "}).status_code == 422
    assert api.post("/ask", json={"question": "a" * 501}).status_code == 422
    assert api.get(f"/answers/{uuid4()}").status_code == 404
    assert api.post(f"/answers/{uuid4()}/feedback", json={"helpful": True}).status_code == 404


def test_answer_survives_a_database_failure(api, monkeypatch):
    def broken(*_):
        raise OperationalError("insert", {}, Exception("kapalı"))
    monkeypatch.setattr(database, "save_answer", broken)
    response = api.post("/ask", json={"question": "Kaç ders?"})
    assert response.status_code == 200 and response.json()["id"] is None


def test_model_failure_gives_503_and_frees_the_queue(api, monkeypatch):
    def broken(*_, **__):
        raise httpx.ConnectError("kapalı")
    monkeypatch.setattr(main, "answer", broken)
    assert api.post("/ask", json={"question": "Kaç ders?"}).status_code == 503
    assert not main._model.locked()
