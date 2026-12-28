"""Geliştirme ortamını doğrular: Ollama, Qdrant, PostgreSQL ve embedding modeli."""
import os

import httpx
from dotenv import load_dotenv
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
from sqlalchemy import create_engine, text


def check_ollama() -> str:
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("LLM_MODEL", "qwen3:8b")
    r = httpx.get(f"{base_url}/api/tags", timeout=10)
    r.raise_for_status()
    names = [m["name"] for m in r.json()["models"]]
    if model not in names:
        raise RuntimeError(f"{model} bulunamadı. Çalıştırın: ollama pull {model}")
    return f"{model} hazır"


def check_qdrant() -> str:
    client = QdrantClient(host="localhost", port=6333, timeout=5)
    return f"{len(client.get_collections().collections)} koleksiyon"


def check_postgres() -> str:
    engine = create_engine(os.environ["DATABASE_URL"], connect_args={"connect_timeout": 5})
    with engine.connect() as conn:
        return conn.execute(text("SHOW server_version")).scalar()


def check_embedding() -> str:
    model = SentenceTransformer("BAAI/bge-m3")  # ilk çalıştırmada ~2 GB indirir
    vector = model.encode("Çift anadal başvuru koşulları nelerdir?")
    return f"{len(vector)} boyutlu vektör"


CHECKS = {
    "Ollama": check_ollama,
    "Qdrant": check_qdrant,
    "PostgreSQL": check_postgres,
    "Embedding": check_embedding,
}


def main() -> int:
    load_dotenv()
    failed = 0
    for name, check in CHECKS.items():
        try:
            print(f"[OK]   {name}: {check()}")
        except Exception as e:  # biri çalışmasa da diğerleri denensin
            failed += 1
            print(f"[HATA] {name}: {type(e).__name__}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
