"""Source verification adımını kayıtlı cevaplarda ölçer: hatalı cevapları yakalıyor mu, doğruları boşuna işaretliyor mu?

Kullanım:
    python eval/verify_answers.py            # yarıda kalırsa aynı komutla devam eder
    python eval/verify_answers.py --summary  # yalnızca özet
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
ANSWERS = ROOT / "data" / "eval" / "rag_10_son.jsonl"
OUT = ROOT / "data" / "eval" / "verify.jsonl"
GRADES = "rag_10_kor"


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def summarize(rows: list[dict], wrong: dict[str, bool]) -> dict:
    """wrong: cevapta yanlış bilgi var mı? (elle verilen puan)"""
    faulty, clean = [r for r in rows if wrong[r["id"]]], [r for r in rows if not wrong[r["id"]]]
    return {"cevap": len(rows), "hatali": len(faulty), "yakalanan": sum(bool(r["bulunan"]) for r in faulty),
            "hatasiz": len(clean), "bosuna_isaretlenen": sum(bool(r["bulunan"]) for r in clean),
            "hatasizdan_silinen_cumle": sum(f["silindi"] for r in clean for f in r["bulunan"])}


def main() -> int:
    from dotenv import load_dotenv

    from backend.generation import check
    from backend.generation.answer import format_sources
    from backend.retrieval.vector import language, search
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--count", type=int, help="bu çalıştırmada en çok kaç cevap; Ollama'nın önbelleği büyüdükçe modeli boşaltmak için")
    args = parser.parse_args()
    todo = [r for r in read(ANSWERS) if r["kaynaklar"] and not r["bulunamadi"]]
    done = {r["id"] for r in read(OUT)}
    ends: list[str] = []
    chat = check.chat

    def recorded(*a, **k):
        result = chat(*a, **k)
        ends.append(result["bitis"])
        return result
    check.chat = recorded
    for r in [] if args.summary else [r for r in todo if r["id"] not in done][:args.count]:
        chunks = search(r["soru"], 20)[:10]  # cevap üretilirken kullanılan aramanın aynısı
        cited = [(s["no"], chunks[s["no"] - 1]) for s in r["kaynaklar"]]
        if any((c["belge"], c["yer"]) != (s["belge"], s["yer"]) for s, (_, c) in zip(r["kaynaklar"], cited, strict=True)):
            print(f"{r['id']}: kaynak artık eşleşmiyor, atlandı", flush=True)
            continue
        turkish = language(r["soru"]) == "tr"
        sources = "\n\n".join(format_sources([c], turkish).replace("[1]", f"[{no}]", 1) for no, c in cited)
        start = time.time()
        text, found = check.check_answer(r["soru"], r["cevap"], sources, think=True)
        row = {"id": r["id"], "sure": round(time.time() - start, 1), "bitis": ends[-1], "bulunan": found, "yeni_cevap": text}
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{r['id']} {row['sure']} sn, {len(found)} cümle", flush=True)
    rows = read(OUT)
    grades = json.loads((ROOT / "eval" / "answer_grades.json").read_text(encoding="utf-8"))["puanlar"][GRADES]
    print(f"{len(rows)}/{len(todo)}", summarize(rows, {i: g["yanlis_bilgi"] for i, g in grades.items()}))
    if rows:
        print("ortanca süre", statistics.median(r["sure"] for r in rows), "sn, yarıda kesilen", sum(r["bitis"] == "length" for r in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
