"""Kelime araması (BM25). Ders kodu, "Erasmus", "staj" gibi belirgin sözcüklerde vektör aramasını tamamlar."""
import re
from functools import lru_cache

import numpy as np
from qdrant_client import QdrantClient
from rank_bm25 import BM25Okapi

STEM = 5  # Türkçe ekleri atmak için sözcüğün ilk harfleri: "başvurusu" ve "başvurular" -> "başvu"
COURSE_CODE = re.compile(r"\b([A-ZÇĞİÖŞÜ]{2,4}) (\d{3,4})\b")


def tokens(text: str) -> list[str]:
    text = COURSE_CODE.sub(r"\1\2", text).replace("İ", "i").replace("I", "ı").lower()
    return [w if any(ch.isdigit() for ch in w) else w[:STEM] for w in re.findall(r"\w+", text) if len(w) > 1]


@lru_cache(maxsize=2)
def load(qdrant: QdrantClient, collection: str) -> tuple[list, BM25Okapi]:
    """Dizin bellekte kurulur (birkaç saniye) ve program açık kaldığı sürece kullanılır."""
    ids, texts, offset = [], [], None
    while True:
        points, offset = qdrant.scroll(collection, limit=2000, offset=offset, with_payload=["arama_metni"])
        ids += [p.id for p in points]
        texts += [tokens(p.payload["arama_metni"]) for p in points]
        if offset is None:
            return ids, BM25Okapi(texts)


def keyword_scores(question: str, qdrant: QdrantClient, collection: str) -> dict:
    """-> {parça kimliği: 0-1 arası puan}; en iyi eşleşen parça 1 alır."""
    ids, index = load(qdrant, collection)
    scores = index.get_scores(tokens(question))
    best = scores.max()
    return {ids[i]: float(scores[i] / best) for i in np.flatnonzero(scores > 0)} if best > 0 else {}
