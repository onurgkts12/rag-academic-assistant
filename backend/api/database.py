"""Sorular, cevaplar ve geri bildirimler. IP adresi veya kullanıcı kimliği tutulmaz."""
import os
from datetime import datetime
from functools import lru_cache
from uuid import UUID, uuid4

from sqlalchemy import JSON, DateTime, Engine, ForeignKey, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class Answer(Base):
    __tablename__ = "answers"
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    session_id: Mapped[UUID | None] = mapped_column(index=True)
    question: Mapped[str]
    mode: Mapped[str]
    response: Mapped[dict] = mapped_column(JSON)
    model: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Feedback(Base):
    __tablename__ = "feedback"
    answer_id: Mapped[UUID] = mapped_column(ForeignKey("answers.id", ondelete="CASCADE"), primary_key=True)
    helpful: Mapped[bool]
    comment: Mapped[str | None]
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


@lru_cache(maxsize=1)
def engine() -> Engine:
    url = os.environ["DATABASE_URL"].replace("@localhost", "@127.0.0.1")  # Windows önce IPv6 deneyip zaman kaybeder
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 5})


def create_tables() -> None:
    Base.metadata.create_all(engine())


def save_answer(session_id: UUID | None, question: str, mode: str, response: dict, model: str) -> UUID:
    with Session(engine()) as db:
        row = Answer(session_id=session_id, question=question, mode=mode, response=response, model=model)
        db.add(row)
        db.commit()
        return row.id


def load_answer(answer_id: UUID) -> dict | None:
    with Session(engine()) as db:
        row = db.get(Answer, answer_id)
        return {**row.response, "id": row.id} if row else None


def save_feedback(answer_id: UUID, helpful: bool, comment: str | None) -> bool:
    """Aynı cevaba ikinci geri bildirim öncekinin yerine geçer. -> cevap var mı?"""
    with Session(engine()) as db:
        if db.get(Answer, answer_id) is None:
            return False
        db.merge(Feedback(answer_id=answer_id, helpful=helpful, comment=comment))
        db.commit()
        return True
