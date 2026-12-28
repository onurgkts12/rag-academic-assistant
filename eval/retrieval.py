"""Aramayı ölçer: sorunun dayandığı alıntılar getirilen parçalarda var mı?

Belge kimliğine değil alıntıya bakılır; aynı metin birden çok belgede bulunabilir.

Kullanım:
    python eval/retrieval.py [--limit 6] [--keyword-weight 0]
"""
import argparse
import json
import sys
from collections import defaultdict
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


def main() -> None:
    from dotenv import load_dotenv

    from backend.retrieval.vector import KEYWORD_WEIGHT, search
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=6)
    parser.add_argument("--keyword-weight", type=float, default=KEYWORD_WEIGHT)
    args = parser.parse_args()
    limit = args.limit
    scores, missed = defaultdict(list), []
    for q in json.loads(TEST_SET.read_text(encoding="utf-8")):
        if not q["kaynaklar"]:
            continue
        score = coverage([k["alinti"] for k in q["kaynaklar"]], [h["metin"] for h in search(q["soru"], limit, keyword_weight=args.keyword_weight)])
        scores[q["tur"]].append(score)
        if score < 1:
            missed.append(f"{q['id']} {score:.0%} {q['soru']}")
    for name, values in [*scores.items(), ("toplam", [v for group in scores.values() for v in group])]:
        full, any_ = sum(v == 1 for v in values), sum(v > 0 for v in values)
        print(f"{name}: {len(values)} soru, bütün alıntılar {full} ({full / len(values):.0%}), en az biri {any_} ({any_ / len(values):.0%})")
    print("\nEksik kalanlar:\n" + "\n".join(missed))


if __name__ == "__main__":
    main()
