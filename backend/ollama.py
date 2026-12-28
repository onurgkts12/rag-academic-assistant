"""Yerel Ollama sunucusuyla konuşan ince istemci."""
import os
import time

import httpx

EMBEDDING_MODEL = "bge-m3"
MODEL_DEFAULT = "qwen3:8b"
KEEP_ALIVE = "15m"  # sorular arasında modeller bellekte kalsın
MAX_OUTPUT = 2048  # normal cevaplar düşünmeyle birlikte 200-1000 token; üstü çoğunlukla düşünme döngüsü
_client = httpx.Client()  # bağlantı açık tutulur


def _base_url() -> str:
    # Windows "localhost" için önce IPv6 dener ve her yeni bağlantıda ~2 sn kaybettirir
    return os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").replace("localhost", "127.0.0.1")


def is_running() -> None:
    """Sunucu yanıt vermiyorsa hata fırlatır."""
    _client.get(f"{_base_url()}/api/version", timeout=3).raise_for_status()


def _post(path: str, body: dict, timeout: float) -> dict:
    for attempt in range(3):
        try:
            r = _client.post(f"{_base_url()}{path}", json=body, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except (httpx.TransportError, httpx.HTTPStatusError):
            if attempt == 2:
                raise
            time.sleep(2)
    raise AssertionError("ulaşılmaz")


def embed(texts: list[str]) -> list[list[float]]:
    """Toplu iş ekran kartında, tek soru işlemcide çalışır.

    İki model 8 GB ekran kartına birlikte sığmıyor; soru da kartta işlenirse dil modeli bellekten atılıp
    yeniden yükleniyor ve her cevap yaklaşık 8 saniye uzuyor. Vektörler iki durumda da aynıdır.
    """
    body = {"model": EMBEDDING_MODEL, "input": texts, "keep_alive": KEEP_ALIVE if len(texts) == 1 else "1m"}
    if len(texts) == 1:
        body["options"] = {"num_gpu": 0}
    return _post("/api/embed", body, 300)["embeddings"]


def chat(messages: list[dict], think: bool = True, context: int = 10240, seed: int = 42,
         schema: dict | None = None) -> dict:
    """-> {"content", "thinking"}; aynı soruya aynı cevap gelsin diye sıcaklık 0'dır."""
    model = os.getenv("LLM_MODEL", MODEL_DEFAULT)
    body = {"model": model, "messages": messages, "stream": False, "think": think, "keep_alive": KEEP_ALIVE,
            "options": {"temperature": 0, "seed": seed, "num_ctx": context, "num_predict": MAX_OUTPUT}}
    if schema:
        body["format"] = schema
    data = _post("/api/chat", body, 600)
    return {"content": data["message"]["content"].strip(), "thinking": data["message"].get("thinking", ""),
            "prompt_tokens": data.get("prompt_eval_count"), "output_tokens": data.get("eval_count"), "bitis": data.get("done_reason")}
