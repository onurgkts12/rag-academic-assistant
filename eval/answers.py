"""Test sorularını sisteme cevaplatır ve cevapları değerlendirme için kaydeder.

Kullanım:
    python eval/answers.py --mode rag             # yarıda kalırsa aynı komutla devam eder
    python eval/answers.py --mode plain           # aynı model, belgeler olmadan
    python eval/answers.py --mode rag --ids s016 s041 --out deneme

Cevaplar data/eval/<ad>.jsonl dosyasına yazılır. Doğruluk beklenen cevapla karşılaştırılarak ayrıca değerlendirilir.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "eval")]
from check_test_set import TEST_SET  # noqa: E402
from retrieval import coverage  # noqa: E402

KEPT = ("cevap", "uyari", "bulunamadi", "dogrulanamayan", "duzeltildi")


def main() -> int:
    from dotenv import load_dotenv

    from backend.generation.answer import answer, plain_answer
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("rag", "plain"), default="rag")
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--out")
    args = parser.parse_args()
    path = ROOT / "data" / "eval" / f"{args.out or args.mode}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(line)["id"] for line in path.read_text(encoding="utf-8").splitlines()} if path.exists() else set()
    questions = [q for q in json.loads(TEST_SET.read_text(encoding="utf-8")) if q["id"] not in done and (not args.ids or q["id"] in args.ids)]
    for i, q in enumerate(questions, 1):
        start = time.time()
        result = (answer if args.mode == "rag" else plain_answer)(q["soru"])
        quotes = [k["alinti"] for k in q["kaynaklar"]]
        row = {"id": q["id"], "tur": q["tur"], "soru": q["soru"], "beklenen": q.get("beklenen_cevap"), "sure": round(time.time() - start, 1),
               **{k: result.get(k) for k in KEPT}, "kaynaklar": [{k: s.get(k) for k in ("no", "belge", "yer", "guncellik", "alintilar")} for s in result["kaynaklar"]],
               "arama": round(coverage(quotes, [c["metin"] for c in result["parcalar"]]), 2) if quotes and result["parcalar"] else None}
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{i}/{len(questions)} {q['id']} {row['sure']} sn", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
