"""data/processed içindeki belge ve dersleri parçalayıp Qdrant'a yükler.

    python scripts/build_index.py            # koleksiyon yoksa kurar, eksik parçaları ekler
    python scripts/build_index.py --dry-run  # yalnızca parça sayısını gösterir
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from qdrant_client.models import Distance, OverwritePayloadOperation, PointStruct, SetPayload, VectorParams

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.ingest.chunking import chunk_courses, chunk_document, is_searchable  # noqa: E402
from backend.ollama import embed  # noqa: E402
from backend.retrieval.vector import COLLECTION, client  # noqa: E402

BATCH = 64


def load_chunks() -> list[dict]:
    processed = ROOT / "data" / "processed"
    docs = (json.loads(p.read_text(encoding="utf-8")) for p in sorted((processed / "documents").glob("*.json")))
    chunks = [c for d in docs if is_searchable(d) for c in chunk_document(d)]
    for p in sorted((processed / "courses").glob("program_*.json")):
        chunks += chunk_courses(json.loads(p.read_text(encoding="utf-8")))
    return chunks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    chunks = load_chunks()
    print(f"{len(chunks)} parça, {dict(Counter(c['guncellik'] for c in chunks))}")
    if args.dry_run:
        return 0

    db = client()
    if not db.collection_exists(COLLECTION):
        db.create_collection(COLLECTION, vectors_config=VectorParams(size=1024, distance=Distance.COSINE))
    # Kimlik belge ve sıradan üretilir; metni değişmeyen parça yeniden vektörlenmez, yalnızca bilgileri yenilenir
    stored, offset = {}, None
    while True:
        points, offset = db.scroll(COLLECTION, limit=2000, offset=offset, with_payload=True)
        stored.update({str(p.id): p.payload for p in points})
        if offset is None:
            break
    todo = sorted((c for c in chunks if stored.get(c["id"], {}).get("arama_metni") != c["arama_metni"]), key=lambda c: len(c["arama_metni"]))
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        vectors = embed([c["arama_metni"] for c in batch])
        db.upsert(COLLECTION, [PointStruct(id=c["id"], vector=v, payload=c) for c, v in zip(batch, vectors, strict=True)])
        if i // BATCH % 10 == 0:
            print(f"{i + len(batch)}/{len(todo)}", flush=True)
    written = {c["id"] for c in todo}
    relabel = [c for c in chunks if c["id"] not in written and stored[c["id"]] != c]
    for i in range(0, len(relabel), 500):
        db.batch_update_points(COLLECTION, [OverwritePayloadOperation(overwrite_payload=SetPayload(payload=c, points=[c["id"]]))
                                            for c in relabel[i:i + 500]])
    stale = list(set(stored) - {c["id"] for c in chunks})
    if stale:
        db.delete(COLLECTION, points_selector=stale)
    print(f"{len(todo)} parça yazıldı, {len(relabel)} parçanın etiketi yenilendi, {len(stale)} eski parça silindi, toplam {db.count(COLLECTION).count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
