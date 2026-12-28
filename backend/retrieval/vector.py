"""Qdrant üzerinde vektör araması."""
import os
import re
from datetime import date

from qdrant_client import QdrantClient

from backend.ollama import embed

# Ad kuralı: <embedding>_<chunking>
COLLECTION = "bge-m3_structure-1600"
OUTDATED_PENALTY = 0.05  # aynı konuda güncel belge varsa eskisinin önüne geçsin
YEARLY_PENALTY = 0.02    # eskidikçe daha geriye düşer
MAX_PENALTY = 0.15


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


def client() -> QdrantClient:
    return QdrantClient(url=os.getenv("QDRANT_URL", "http://127.0.0.1:6333"), timeout=60)


def rank(hits: list[dict], limit: int, per_document: int = 3, today: date | None = None, penalize: bool = True) -> list[dict]:
    """Eski belgeleri geriye alır ve tek belgenin sonuçları doldurmasını önler."""
    for h in hits:
        h["puan"] = h["benzerlik"] - (outdated_penalty(h, today or date.today()) if penalize else 0)
    result, used = [], {}
    for h in sorted(hits, key=lambda h: -h["puan"]):
        if used.get(h["belge_id"], 0) < per_document:
            used[h["belge_id"]] = used.get(h["belge_id"], 0) + 1
            result.append(h)
    return result[:limit]


def search(question: str, limit: int = 6, collection: str = COLLECTION) -> list[dict]:
    points = client().query_points(collection, query=embed([question])[0], limit=limit * 5, with_payload=True).points
    return rank([{**p.payload, "benzerlik": p.score} for p in points], limit, penalize=not asks_about_past(question, date.today()))
