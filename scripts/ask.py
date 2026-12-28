"""Komut satırından soru sorar:  python scripts/ask.py "Çift anadal için ortalama kaç olmalı?" """
import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.generation.answer import answer  # noqa: E402


def main() -> int:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("soru")
    ap.add_argument("--no-think", action="store_true", help="daha hızlı, daha az isabetli")
    args = ap.parse_args()
    r = answer(args.soru, think=not args.no_think)
    print(r["cevap"])
    if r["kaynaklar"]:
        print("\nKaynaklar:")
    for s in r["kaynaklar"]:
        pages = f", s. {s['sayfalar'][0]}" if s["sayfalar"] else ""
        print(f"[{s['no']}] {s['belge']} - {s['yer'] or ''}{pages} ({s['gecerlilik_donemi'] or s['guncellik']})\n    {s['url']}")
    for message in (r["uyari"], "Cevapta kaynak gösterilmedi, doğrulanamaz." if r["kaynaksiz"] else None):
        if message:
            print(f"\nUyarı: {message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
