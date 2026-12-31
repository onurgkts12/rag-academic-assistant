"""Repodaki örnek veri ve onu yükleyen seçenek."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_index import SAMPLE, is_full_index, load_chunks  # noqa: E402

from backend.ingest.privacy import contains_person_list, redact  # noqa: E402


def test_sample_documents_are_searchable_and_have_no_personal_numbers():
    files = list((SAMPLE / "documents").glob("*.json"))
    chunks = load_chunks(processed=SAMPLE)
    assert {c["belge_id"] for c in chunks} == {f.stem for f in files} and len(files) == 10
    for text in (f.read_text(encoding="utf-8") for f in files):
        assert redact(text) == text and not contains_person_list(text)
        assert json.loads(text)["url"].startswith("https://")


def test_sample_never_replaces_a_full_index():
    chunks = [{"belge_id": "a"}]
    assert not is_full_index({}, chunks)
    assert not is_full_index({"1": {"belge_id": "a"}}, chunks)
    assert is_full_index({"1": {"belge_id": "a"}, "2": {"belge_id": "b"}}, chunks)
