"""Aramayı ölçer: sorunun dayandığı alıntılar getirilen parçalarda var mı?

Belge kimliğine değil alıntıya bakılır; aynı metin birden çok belgede bulunabilir.

Kullanım:
    python eval/retrieval.py [--limit 6 10] [--keyword-weight 0] [--collection bge-m3_fixed-2140-270]
"""
import argparse
import json
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from check_test_set import TEST_SET, norm  # noqa: E402


def coverage(quotes: list[str], texts: list[str]) -> float:
    """Alıntıların kaçta kaçı parçalarda geçiyor? Boşluk ve noktalama farkı sayılmaz."""
    def key(text: str) -> str:
        return "".join(ch for ch in norm(text).lower() if ch.isalnum())
    found = [key(t) for t in texts]
    return sum(any(key(q) in t for t in found) for q in quotes) / len(quotes)


def first_rank(quotes: list[str], texts: list[str]) -> int | None:
    """Alıntılardan herhangi birini içeren ilk parçanın sırası (1'den başlar)."""
    return next((i for i, text in enumerate(texts, 1) if coverage(quotes, [text]) > 0), None)


def main() -> None:
    from dotenv import load_dotenv

    from backend.ollama import embed
    from backend.retrieval import vector
    from backend.retrieval.vector import COLLECTION, KEYWORD_WEIGHT, search
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, nargs="+", default=[6])
    parser.add_argument("--collection", default=COLLECTION)
    parser.add_argument("--per-document", type=int, default=4)
    parser.add_argument("--brief", action="store_true", help="ayar başına tek satır")
    parser.add_argument("--keyword-weight", type=float, default=KEYWORD_WEIGHT)
    parser.add_argument("--no-rules", action="store_true", help="sıralama cezalarını kapat; cezalar bge-m3 puanlarına göre ayarlandı")
    args = parser.parse_args()
    if args.no_rules:
        for name in [n for n in vars(vector) if n.endswith("_PENALTY")]:
            setattr(vector, name, 0)
    cached = lru_cache(maxsize=None)(lambda text, model: embed([text], model)[0])
    vector.embed = lambda texts, model: [cached(t, model) for t in texts]  # aynı soru her ayarda yeniden vektörlenmez
    questions = [q for q in json.loads(TEST_SET.read_text(encoding="utf-8")) if q["kaynaklar"]]
    for limit in args.limit:
        scores, missed, ranks, length = defaultdict(list), [], [], 0
        for q in questions:
            quotes = [k["alinti"] for k in q["kaynaklar"]]
            texts = [h["metin"] for h in search(q["soru"], limit, args.collection, args.keyword_weight, args.per_document)]
            score = coverage(quotes, texts)
            scores[q["tur"]].append(score)
            ranks.append(first_rank(quotes, texts))
            length += sum(map(len, texts))
            if score < 1:
                missed.append(f"{q['id']} {score:.0%} {q['soru']}")
        values = [v for group in scores.values() for v in group]
        mrr = sum(1 / r for r in ranks if r) / len(ranks)
        print(f"{args.collection} | {limit} parça | ort. {length // len(values)} karakter | bütün alıntılar {sum(v == 1 for v in values)}/{len(values)}"
              f" | en az biri {sum(v > 0 for v in values)} | alıntı recall {sum(values) / len(values):.3f} | MRR {mrr:.3f}", flush=True)
        if args.brief:
            continue
        for name, group in scores.items():
            print(f"  {name}: {len(group)} soru, bütün alıntılar {sum(v == 1 for v in group)}, en az biri {sum(v > 0 for v in group)}")
        print("\nEksik kalanlar:\n" + "\n".join(missed))


if __name__ == "__main__":
    main()
