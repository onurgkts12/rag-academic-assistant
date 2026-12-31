"""data/processed içindeki belge ve dersleri parçalayıp Qdrant'a yükler.

    python scripts/build_index.py            # koleksiyon yoksa kurar, eksik parçaları ekler
    python scripts/build_index.py --dry-run  # yalnızca parça sayısını gösterir
    python scripts/build_index.py --sample   # repodaki 10 örnek belgeyi yükler (sample_data/)
    python scripts/build_index.py --clauses  # küçük parçalı deney koleksiyonu; ana koleksiyona dokunmaz
    python scripts/build_index.py --fixed 2140 --overlap 270  # yapıya bakmayan sabit boyutlu deney koleksiyonu
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from qdrant_client.models import Distance, OverwritePayloadOperation, PointStruct, SetPayload, VectorParams

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.ingest.chunking import chunk_courses, chunk_document, chunk_fixed, is_searchable  # noqa: E402
from backend.ollama import embed  # noqa: E402
from backend.retrieval.vector import CLAUSE_COLLECTION, COLLECTION, EMBEDDINGS, client  # noqa: E402

BATCH = 64
PROCESSED = ROOT / "data" / "processed"
SAMPLE = ROOT / "sample_data"


def load_chunks(clauses: bool = False, fixed: int | None = None, overlap: int = 0, processed: Path = PROCESSED) -> list[dict]:
    docs = (json.loads(p.read_text(encoding="utf-8")) for p in sorted((processed / "documents").glob("*.json")))
    chunks = [c for d in docs if is_searchable(d) for c in (chunk_fixed(d, fixed, overlap) if fixed else chunk_document(d, clauses))]
    return chunks + chunk_courses(*(json.loads(p.read_text(encoding="utf-8")) for p in (processed / "courses").glob("program_*.json")))


def is_full_index(stored: dict[str, dict], chunks: list[dict]) -> bool:
    """Koleksiyonda örnek belgelerden başkası varsa örnek yükleme onları silerdi."""
    return bool({p.get("belge_id") for p in stored.values()} - {c["belge_id"] for c in chunks})


def known_vectors(db, collection: str) -> dict[str, list[float]]:
    """Metni aynı olan parçanın vektörü yeniden hesaplanmaz."""
    found, offset = {}, None
    while True:
        points, offset = db.scroll(collection, limit=1000, offset=offset, with_payload=["arama_metni"], with_vectors=True)
        found.update({p.payload["arama_metni"]: p.vector for p in points})
        if offset is None:
            return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--clauses", action="store_true")
    ap.add_argument("--fixed", type=int, help="sabit parça uzunluğu (karakter)")
    ap.add_argument("--overlap", type=int, default=0)
    ap.add_argument("--embedding", choices=EMBEDDINGS, default="bge-m3")
    ap.add_argument("--sample", action="store_true", help="yalnızca sample_data/ belgelerini yükle")
    args = ap.parse_args()
    collection = f"bge-m3_fixed-{args.fixed}-{args.overlap}" if args.fixed else CLAUSE_COLLECTION if args.clauses else COLLECTION
    collection = f"{args.embedding}_{collection.split('_', 1)[1]}"
    chunks = load_chunks(args.clauses, args.fixed, args.overlap, SAMPLE if args.sample else PROCESSED)
    print(f"{len(chunks)} parça, {dict(Counter(c['guncellik'] for c in chunks))}")
    if args.dry_run:
        return 0

    db = client()
    if not db.collection_exists(collection):
        db.create_collection(collection, vectors_config=VectorParams(size=1024, distance=Distance.COSINE))
    # Kimlik belge ve sıradan üretilir; metni değişmeyen parça yeniden vektörlenmez, yalnızca bilgileri yenilenir
    stored, offset = {}, None
    while True:
        points, offset = db.scroll(collection, limit=2000, offset=offset, with_payload=True)
        stored.update({str(p.id): p.payload for p in points})
        if offset is None:
            break
    if args.sample and is_full_index(stored, chunks):
        print(f"{collection} başka belgeler de içeriyor; örnek veri yüklenmedi, hiçbir şey silinmedi.")
        return 1
    todo = sorted((c for c in chunks if stored.get(c["id"], {}).get("arama_metni") != c["arama_metni"]), key=lambda c: len(c["arama_metni"]))
    if collection != COLLECTION and args.embedding == "bge-m3" and todo and db.collection_exists(COLLECTION):
        known = known_vectors(db, COLLECTION)
        ready = [c for c in todo if c["arama_metni"] in known]
        for i in range(0, len(ready), 256):
            db.upsert(collection, [PointStruct(id=c["id"], vector=known[c["arama_metni"]], payload=c) for c in ready[i:i + 256]])
        print(f"{len(ready)} vektör kopyalandı", flush=True)
        stored.update({c["id"]: c for c in ready})
        todo = [c for c in todo if c["arama_metni"] not in known]
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        vectors = embed([c["arama_metni"] for c in batch], EMBEDDINGS[args.embedding][0])
        db.upsert(collection, [PointStruct(id=c["id"], vector=v, payload=c) for c, v in zip(batch, vectors, strict=True)])
        if i // BATCH % 10 == 0:
            print(f"{i + len(batch)}/{len(todo)}", flush=True)
    written = {c["id"] for c in todo}
    relabel = [c for c in chunks if c["id"] not in written and stored[c["id"]] != c]
    for i in range(0, len(relabel), 500):
        db.batch_update_points(collection, [OverwritePayloadOperation(overwrite_payload=SetPayload(payload=c, points=[c["id"]]))
                                            for c in relabel[i:i + 500]])
    stale = list(set(stored) - {c["id"] for c in chunks})
    if stale:
        db.delete(collection, points_selector=stale)
    print(f"{len(todo)} parça yazıldı, {len(relabel)} parçanın etiketi yenilendi, {len(stale)} eski parça silindi, toplam {db.count(collection).count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
