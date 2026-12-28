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
        print("\nBelgede geçen ifadeler:")
    for s in sorted(r["kaynaklar"], key=lambda s: not s["alintilar"]):  # kanıt cümlesi olanlar önce
        pages = f", s. {s['sayfalar'][0]}" if s["sayfalar"] else ""
        print(f"\n[{s['no']}] {s['belge']} - {s['yer'] or ''}{pages} ({s['gecerlilik_donemi'] or s['guncellik']})")
        for text in s["alintilar"]:
            print(f"    “{text}”")
        print(f"    Belgeyi aç ve kontrol et: {s['link']}")
    if r["ilgili_belgeler"]:
        print("\nİlgili olabilecek belgeler" + (" (sorunun cevabını içermeyebilir):" if r["bulunamadi"] else ":"))
        for d in r["ilgili_belgeler"]:
            print(f"- {d['belge']}{' - ' + d['birim'] if d['birim'] else ''}\n    {d['link']}")
    unverified = f"Şu değerler kaynaklarda bulunamadı: {', '.join(r['dogrulanamayan'])}. Alıntıları esas alın." if r["dogrulanamayan"] else None
    for message in (unverified, r["uyari"], "Cevapta kaynak gösterilmedi, doğrulanamaz." if r["kaynaksiz"] else None):
        if message:
            print(f"\nUyarı: {message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
