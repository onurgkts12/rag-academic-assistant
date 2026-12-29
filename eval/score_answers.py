"""Elle verilen cevap puanlarını özetler.

Kullanım:
    python eval/score_answers.py                                              geliştirme seti
    python eval/score_answers.py eval/final_set.json eval/final_grades.json   final seti

Puanlar eval/answer_grades.json dosyasındadır:
    dogru     sorulan her şey doğru cevaplandı (cevapsız soruda: bilginin olmadığı söylendi)
    kismen    ana bilgi doğru, ama sorulanın bir parçası eksik veya yanlış
    yanlis    ana cevap yanlış (cevapsız soruda: bilginin olmadığı söylenmedi)
    bilmiyor  cevabı olan soruda bilgi verilmedi
    yanlis_bilgi: puandan bağımsız olarak, soruyla ilgili en az bir yanlış bilgi var mı
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GRADES = ("dogru", "kismen", "yanlis", "bilmiyor")


def problems(grades: dict[str, dict], ids: list[str]) -> list[str]:
    found = []
    for mode, rows in grades.items():
        found += [f"{mode}: puanı yok {i}" for i in ids if i not in rows]
        found += [f"{mode}: test setinde yok {i}" for i in rows if i not in ids]
        found += [f"{mode}: geçersiz puan {i}" for i, r in rows.items() if r["puan"] not in GRADES]
    return found


def summary(rows: dict[str, dict], ids: list[str]) -> dict:
    chosen = [rows[i] for i in ids]
    counts = Counter(r["puan"] for r in chosen)
    return {"soru": len(chosen), **{g: counts[g] for g in GRADES}, "yanlis_bilgi": sum(r["yanlis_bilgi"] for r in chosen)}


def main() -> int:
    set_path, grades_path = map(Path, sys.argv[1:3]) if len(sys.argv) == 3 else (ROOT / "test_set.json", ROOT / "answer_grades.json")
    questions = json.loads(set_path.read_text(encoding="utf-8"))
    grades = json.loads(grades_path.read_text(encoding="utf-8"))["puanlar"]
    found = problems(grades, [q["id"] for q in questions])
    if found:
        print("\n".join(found))
        return 1
    groups = {"cevabı olan": [q["id"] for q in questions if q["tur"] != "cevapsiz"]}
    for q in questions:
        groups.setdefault(q["tur"], []).append(q["id"])
    for mode, rows in grades.items():
        for name, ids in groups.items():
            print(mode, name, summary(rows, ids))
    return 0


if __name__ == "__main__":
    sys.exit(main())
