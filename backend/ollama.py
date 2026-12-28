"""Yerel Ollama sunucusuyla konuşan ince istemci."""
import os
import time

import httpx

EMBEDDING_MODEL = "bge-m3"
MAX_OUTPUT = 2048  # normal cevaplar düşünmeyle birlikte 200-1000 token; üstü çoğunlukla düşünme döngüsü
_client = httpx.Client()  # bağlantı açık tutulur


def _post(path: str, body: dict, timeout: float) -> dict:
    # Windows "localhost" için önce IPv6 dener ve her yeni bağlantıda ~2 sn kaybettirir
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").replace("localhost", "127.0.0.1")
    for attempt in range(3):
        try:
            r = _client.post(f"{base_url}{path}", json=body, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except (httpx.TransportError, httpx.HTTPStatusError):
            if attempt == 2:
                raise
            time.sleep(2)
    raise AssertionError("ulaşılmaz")


def embed(texts: list[str]) -> list[list[float]]:
    return _post("/api/embed", {"model": EMBEDDING_MODEL, "input": texts}, 300)["embeddings"]


def chat(messages: list[dict], think: bool = True, context: int = 10240, seed: int = 42) -> dict:
    """-> {"content", "thinking"}; aynı soruya aynı cevap gelsin diye sıcaklık 0'dır."""
    model = os.getenv("LLM_MODEL", "qwen3:8b")
    body = {"model": model, "messages": messages, "stream": False, "think": think,
            "options": {"temperature": 0, "seed": seed, "num_ctx": context, "num_predict": MAX_OUTPUT}}
    data = _post("/api/chat", body, 600)
    return {"content": data["message"]["content"].strip(), "thinking": data["message"].get("thinking", ""),
            "prompt_tokens": data.get("prompt_eval_count"), "output_tokens": data.get("eval_count"), "bitis": data.get("done_reason")}
