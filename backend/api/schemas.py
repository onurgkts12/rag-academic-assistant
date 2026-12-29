"""API'nin dışarıya açtığı veri biçimleri."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Status = Literal["current", "outdated", "unknown"]
STATUS: dict[str, Status] = {"guncel": "current", "eski": "outdated"}


class AskRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=3, max_length=500)
    mode: Literal["rag", "plain"] = "rag"  # plain: belgeler olmadan, karşılaştırma için
    session_id: UUID | None = None
    previous_question: str | None = Field(default=None, max_length=1100)  # devam sorusunu anlamak için


class Source(BaseModel):
    number: int
    title: str
    section: str | None
    pages: list[int]
    status: Status
    period: str | None
    quotes: list[str]
    link: str


class RelatedDocument(BaseModel):
    title: str
    unit: str | None
    link: str


class AskResponse(BaseModel):
    id: UUID | None  # veritabanı kapalıysa cevap kaydedilemez ve None döner
    question: str
    understood_question: str | None = None  # devam sorusu yeniden yazıldıysa
    mode: Literal["rag", "plain"]
    answer: str
    found: bool
    sources: list[Source]
    related: list[RelatedDocument]
    warning: str | None
    unverified: list[str]
    duration_ms: int


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    helpful: bool
    comment: str | None = Field(default=None, max_length=1000)


class Health(BaseModel):
    ollama: bool
    qdrant: bool
    postgres: bool
