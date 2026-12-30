"""Qdrant üzerinde hibrit arama: anlam (vektör) + kelime (BM25)."""
import os
import re
from datetime import date
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, HasIdCondition

from backend.ingest.currency import asked_academic_year, year_from_dates
from backend.ollama import embed
from backend.retrieval.keyword import keyword_scores
from backend.retrieval.scope import asked_programs, asks_graduate, is_graduate, is_other_program, is_unit_specific, names_unit

# Ad kuralı: <embedding>_<chunking>
COLLECTION = "bge-m3_structure-1600"
CLAUSE_COLLECTION = "bge-m3_clause-500"  # deney: maddeler fıkra ve bentlere bölünür
# Koleksiyon adındaki embedding -> (Ollama modeli, sorunun başına eklenen metin)
EMBEDDINGS = {
    "bge-m3": ("bge-m3", ""),
    "arctic2": ("snowflake-arctic-embed2", "query: "),
    "qwen3-0.6b": ("qwen3-embedding:0.6b", "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"),
}
KEYWORD_WEIGHT = 0.15  # ölçüm: eval/RESULTS.md
OUTDATED_PENALTY = 0.05  # aynı konuda güncel belge varsa eskisinin önüne geçsin
YEARLY_PENALTY = 0.02    # eskidikçe daha geriye düşer
MAX_PENALTY = 0.15
YEAR_PENALTY = 0.10  # soruda akademik yıl varsa başka yılın belgesi geriye alınır
GRADUATE_PENALTY = 0.05  # soru lisansüstünden söz etmiyorsa
PROGRAM_PENALTY = 0.10  # soruda bölüm adı varsa başka bölümün dersi
UNIT_PENALTY = 0.08  # soru bölüm veya fakülte söylemiyorsa
LANGUAGE_PENALTY = 0.05  # aynı belgenin Türkçesi ve İngilizcesi varsa sorunun dilindeki öne geçsin
OLD_VERSION = re.compile(r"\b(?:eski|önceki|yürürlükten|old|previous)\b", re.I)
ENGLISH = re.compile(r"\b(?:the|of|and|for|to|in|is|are|what|when|how|which|semester|exam)\b", re.I)
TURKISH = re.compile(r"[çğışöüÇĞİŞÖÜ]|\b(?:ve|ile|bir|bu|ne|kaç|için|mi|var)\b")  # re.I kullanılmaz: "İ" İngilizce "i" ile eşleşir


def language(text: str) -> str:
    return "en" if len(ENGLISH.findall(text)) > len(TURKISH.findall(text)) else "tr"


def outdated_penalty(hit: dict, today: date) -> float:
    if hit["guncellik"] != "eski":
        return 0
    year = re.search(r"20\d{2}", hit.get("gecerlilik_donemi") or hit.get("belge_tarihi") or "")
    age = max(0, today.year - int(year[0]) - 1) if year else 0
    return min(MAX_PENALTY, OUTDATED_PENALTY + YEARLY_PENALTY * age)


def asks_about_past(question: str, today: date) -> bool:
    """Soruda geçmiş bir yıl varsa eski belgeler geriye alınmaz."""
    years = [int(y) for y in re.findall(r"(?<!\d)20\d{2}(?!\d)", question)]
    return bool(years) and max(years) < today.year


def is_replaced(hit: dict, question: str | None) -> bool:
    """Yerine yenisi gelen belge, soru eski sürümü sormuyorsa hiç gösterilmez: model iki sürümün tarihlerini karıştırıyor."""
    return bool(hit.get("yeni_surum")) and not OLD_VERSION.search(question or "")


@lru_cache(maxsize=1)
def client() -> QdrantClient:
    return QdrantClient(url=os.getenv("QDRANT_URL", "http://127.0.0.1:6333"), timeout=60)


def rank(hits: list[dict], limit: int, per_document: int = 4, today: date | None = None, penalize: bool = True,
         question_language: str | None = None, year: str | None = None, question: str | None = None) -> list[dict]:
    """Eski belgeleri geriye alır ve tek belgenin sonuçları doldurmasını önler."""
    general_level = question is not None and not asks_graduate(question)
    general_unit = question is not None and not names_unit(question)
    programs = asked_programs(question) if question else set()
    if penalize:
        hits = [h for h in hits if not is_replaced(h, question)]
    for h in hits:
        h["puan"] = h["benzerlik"] + h.get("kelime", 0) - (outdated_penalty(h, today or date.today()) if penalize else 0)
        if question_language and language(h["metin"]) != question_language:
            h["puan"] -= LANGUAGE_PENALTY
        if general_level and is_graduate(h):
            h["puan"] -= GRADUATE_PENALTY
        if general_unit and is_unit_specific(h):
            h["puan"] -= UNIT_PENALTY
        if is_other_program(h, programs):
            h["puan"] -= PROGRAM_PENALTY
        period = (h.get("gecerlilik_donemi") or year_from_dates(h["metin"], 3)) if year else None
        if period and period != year:
            h["puan"] -= YEAR_PENALTY
    result, used = [], {}
    for h in sorted(hits, key=lambda h: -h["puan"]):
        if used.get(h["belge_id"], 0) < per_document:
            used[h["belge_id"]] = used.get(h["belge_id"], 0) + 1
            result.append(h)
    return result[:limit]


def search(question: str, limit: int = 6, collection: str = COLLECTION, keyword_weight: float = KEYWORD_WEIGHT,
           per_document: int = 4) -> list[dict]:
    """Anlam ve kelime aramasını birleştirir. keyword_weight=0 yalnızca vektör araması yapar."""
    model, prefix = EMBEDDINGS[collection.split("_")[0]]
    qdrant, vector = client(), embed([prefix + question], model)[0]
    points = qdrant.query_points(collection, query=vector, limit=limit * 10, with_payload=True).points
    words = keyword_scores(question, qdrant, collection) if keyword_weight else {}
    # Yalnızca kelimeyle bulunan parçaların da anlam puanı gerekir
    extra = set(sorted(words, key=words.get, reverse=True)[:limit * 10]) - {p.id for p in points}
    if extra:
        points += qdrant.query_points(collection, query=vector, limit=len(extra), with_payload=True,
                                      query_filter=Filter(must=[HasIdCondition(has_id=list(extra))])).points
    return rank([{**p.payload, "benzerlik": p.score, "kelime": keyword_weight * words.get(p.id, 0)} for p in points], limit, per_document,
                penalize=not asks_about_past(question, date.today()), question_language=language(question),
                year=asked_academic_year(question), question=question)
