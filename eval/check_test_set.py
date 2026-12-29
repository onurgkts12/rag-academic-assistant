"""Test setini denetler: her alıntı kaynak belgede birebir geçmeli, cevapsız soruların kaynağı olmamalı.

Kullanım:
    python eval/check_test_set.py                       geliştirme seti
    python eval/check_test_set.py eval/final_set.json   final seti; öbür setlerle ortak soru ve alıntı da aranır
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.ingest.chunking import chunk_courses  # noqa: E402

DOCS = ROOT / "data" / "processed" / "documents"
COURSES = ROOT / "data" / "processed" / "courses"
TEST_SET = ROOT / "eval" / "test_set.json"
SETS = [TEST_SET, ROOT / "eval" / "final_set.json", ROOT / "eval" / "final_set_2.json"]
TYPES = {"dogrudan", "cok_parcali", "yorum", "cevapsiz", "guncellik"}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def section_text(section: dict) -> str:
    """Takvim satırlarında tarih ayrı alanda durur; ikisi birlikte aranır."""
    return norm(f"{section.get('tarih') or ''} {section.get('metin') or ''}")


def problems(items: list[dict], load) -> list[str]:
    """load(belge_id) -> belge sözlüğü | None"""
    found = [f"tekrarlanan id: {i}" for i, n in Counter(q["id"] for q in items).items() if n > 1]
    found += [f"tekrarlanan soru: {s}" for s, n in Counter(norm(q["soru"]).lower() for q in items).items() if n > 1]
    for q in items:
        if q["tur"] not in TYPES:
            found.append(f"{q['id']}: bilinmeyen tür {q['tur']}")
        if (q["tur"] == "cevapsiz") == bool(q["kaynaklar"]):
            found.append(f"{q['id']}: tür ile kaynaklar uyuşmuyor")
        if q["tur"] == "cok_parcali" and len(q["kaynaklar"]) < 2:
            found.append(f"{q['id']}: çok parçalı soruda en az iki kaynak olmalı")
        for source in q["kaynaklar"]:
            doc = load(source["belge_id"])
            if doc is None:
                found.append(f"{q['id']}: belge yok {source['belge_id']}")
                continue
            sections = [s for s in doc["bolumler"] if source.get("madde") in (None, s.get("madde"))]
            if not any(norm(source["alinti"]) in section_text(s) for s in sections):
                found.append(f"{q['id']}: alıntı bulunamadı (madde {source.get('madde')}): {source['alinti'][:70]}")
    return found


def overlaps(items: list[dict], other: list[dict]) -> list[str]:
    """Bir final setinde, başka bir sette de bulunan soru veya alıntı olmamalı."""
    questions = {norm(q["soru"]).lower() for q in other}
    quotes = {(s["belge_id"], norm(s["alinti"])) for q in other for s in q["kaynaklar"]}
    found = [f"{q['id']}: soru öbür sette de var" for q in items if norm(q["soru"]).lower() in questions]
    return found + [f"{q['id']}: alıntı öbür sette de var: {s['alinti'][:70]}"
                    for q in items for s in q["kaynaklar"]
                    if any(d == s["belge_id"] and (norm(s["alinti"]) in a or a in norm(s["alinti"])) for d, a in quotes)]


def load_course(program_id: str, code: str) -> dict | None:
    """Ders kataloğundaki dersin aramada kullanılan metinleri."""
    path = COURSES / f"program_{program_id}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    data["dersler"] = [c for c in data["dersler"] if c["kod"] == code]
    return {"bolumler": [{"metin": c["metin"]} for c in chunk_courses(data)]} if data["dersler"] else None


def load_document(doc_id: str) -> dict | None:
    """Belge kimliği veya "ders:<program>:<ders kodu>"."""
    if doc_id.startswith("ders:"):
        return load_course(*doc_id.split(":")[1:])
    path = DOCS / f"{doc_id}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def main() -> int:
    path = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else TEST_SET
    items = json.loads(path.read_text(encoding="utf-8"))
    found = problems(items, load_document)
    if path != TEST_SET:
        for other in SETS:
            if other != path and other.exists():
                found += overlaps(items, json.loads(other.read_text(encoding="utf-8")))
    print(f"{len(items)} soru", dict(Counter(q["tur"] for q in items)))
    print("\n".join(found) or "Sorun yok")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
