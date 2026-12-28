"""Soru-cevap API'si.

Çalıştırma:
    uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
"""
import logging
import os
import threading
import time
from collections.abc import Callable
from contextlib import asynccontextmanager
from uuid import UUID

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from qdrant_client.http.exceptions import ApiException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.api import database
from backend.api.schemas import STATUS, AskRequest, AskResponse, FeedbackRequest, Health, RelatedDocument, Source
from backend.generation.answer import answer, display_title, plain_answer
from backend.ollama import MODEL_DEFAULT, chat, embed, is_running
from backend.retrieval.keyword import load
from backend.retrieval.vector import COLLECTION, client

load_dotenv()
log = logging.getLogger("uvicorn.error")
QUEUE_SECONDS = 120
_model = threading.Lock()  # ekran kartı aynı anda tek cevap üretebilir


def warm_up() -> None:
    try:
        load(client(), COLLECTION)
        with _model:
            embed(["ısınma"])
            chat([{"role": "user", "content": "Merhaba"}], False)
    except Exception:
        log.warning("Ön hazırlık tamamlanamadı; ilk soruda yeniden denenecek", exc_info=True)


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        database.create_tables()
    except (SQLAlchemyError, KeyError):
        log.warning("Veritabanına bağlanılamadı; cevaplar kaydedilmeyecek")
    threading.Thread(target=warm_up, daemon=True).start()
    yield


app = FastAPI(title="Akademik Bilgi Asistanı", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


def to_response(result: dict, mode: str, duration_ms: int) -> AskResponse:
    understood = result["anlasilan_soru"]
    return AskResponse(
        id=None, question=result["soru"], understood_question=understood if understood != result["soru"] else None, mode=mode, answer=result["cevap"], found=not result["bulunamadi"],
        sources=[Source(number=s["no"], title=display_title(s["belge"]), section=s["yer"], pages=s["sayfalar"] or [],
                        status=STATUS.get(s["guncellik"], "unknown"), period=s["gecerlilik_donemi"],
                        quotes=s["alintilar"], link=s["link"]) for s in result["kaynaklar"]],
        related=[RelatedDocument(title=d["belge"], unit=d["birim"], link=d["link"]) for d in result["ilgili_belgeler"]],
        warning=result["uyari"], unverified=result["dogrulanamayan"], duration_ms=duration_ms)


@app.post("/ask")
def ask(body: AskRequest) -> AskResponse:
    if not _model.acquire(timeout=QUEUE_SECONDS):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Sistem şu anda yoğun, lütfen biraz sonra tekrar deneyin.")
    try:
        start = time.perf_counter()
        result = (answer(body.question, previous=body.previous_question) if body.mode == "rag"
                  else plain_answer(body.question, previous=body.previous_question))
        response = to_response(result, body.mode, round((time.perf_counter() - start) * 1000))
    except (httpx.HTTPError, ApiException) as error:
        log.exception("Cevap üretilemedi")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Yapay zekâ servisine ulaşılamıyor.") from error
    finally:
        _model.release()
    try:
        response.id = database.save_answer(body.session_id, body.question, body.mode, response.model_dump(mode="json"),
                                           os.getenv("LLM_MODEL", MODEL_DEFAULT))
    except (SQLAlchemyError, KeyError):
        log.warning("Cevap veritabanına kaydedilemedi")
    return response


@app.get("/answers/{answer_id}")
def get_answer(answer_id: UUID) -> AskResponse:
    if (saved := database.load_answer(answer_id)) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cevap bulunamadı.")
    return AskResponse(**saved)


@app.post("/answers/{answer_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
def give_feedback(answer_id: UUID, body: FeedbackRequest) -> None:
    if not database.save_feedback(answer_id, body.helpful, body.comment):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Cevap bulunamadı.")


def works(check: Callable[[], object]) -> bool:
    try:
        check()
        return True
    except Exception:
        return False


def ping_database() -> None:
    with database.engine().connect() as connection:
        connection.execute(text("SELECT 1"))


@app.get("/health")
def health() -> Health:
    return Health(ollama=works(is_running), qdrant=works(lambda: client().get_collection(COLLECTION)), postgres=works(ping_database))
