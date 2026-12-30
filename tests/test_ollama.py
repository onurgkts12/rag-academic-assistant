"""Ollama istemcisi testleri (sunucu gerekmez)."""
from backend import ollama


def test_batches_ask_for_the_gpu_and_single_questions_for_the_cpu(monkeypatch):
    bodies = []
    monkeypatch.setattr(ollama, "_post", lambda path, body, timeout: bodies.append(body) or {"embeddings": []})
    ollama.embed(["soru"])
    ollama.embed(["parça 1", "parça 2"])
    assert [b["options"]["num_gpu"] for b in bodies] == [0, ollama.ALL_LAYERS]
