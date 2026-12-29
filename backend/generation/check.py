"""Source verification: cevabı cümlelere böler, her cümleyi atıf yapılan kaynaklarla karşılaştırır.

Kaynağın desteklemediği ek cümleler çıkarılır. İlk cümle ana cevaptır, silinmez; desteklenmiyorsa yalnızca bildirilir.
Ön denemede güvenilir çıkmadı, cevap akışına bağlı değil (docs/PROJECT_LOG.md).
"""
import json
import re

from backend.ollama import chat

SENTENCE = re.compile(r"(?<=[^\d\s][.!?])\s+(?=[A-ZÇĞİÖŞÜ*\"])|(?<=\][.!?])\s+")
LABELS = ("celiskili", "baska_grup", "kaynakta_yok")
CHECK = """Sana kaynaklar, bir öğrenci sorusu ve bu soruya verilmiş bir cevabın numaralı cümleleri verilecek. Cümleleri tek tek kaynaklarla karşılaştır ve yalnızca hatalı olanları listele.

Hata türleri:
- celiskili: Kaynak farklı bir sayı, tarih, koşul veya sonuç söylüyor.
- baska_grup: Bilgi kaynakta var ama başka bir işleme, bölüme, düzeye (lisansüstü, hazırlık) veya döneme ait; cümle bunu belirtmeden bu soru için geçerliymiş gibi yazıyor.
- kaynakta_yok: Kaynak bu bilgiyi vermiyor; cümle tahmin veya yorum.

Kaynağı doğru aktaran, başlık veya giriş olan cümleleri listeleme. Hatalı cümle yoksa liste boş kalsın. "neden" en çok 12 kelime olsun."""
SCHEMA = {"type": "object", "required": ["hatali"], "properties": {"hatali": {"type": "array", "items": {
    "type": "object", "required": ["no", "neden", "sonuc"],
    "properties": {"no": {"type": "integer"}, "neden": {"type": "string", "maxLength": 120}, "sonuc": {"enum": list(LABELS)}}}}}}


def split_sentences(text: str) -> list[tuple[int, str]]:
    """-> (satır numarası, cümle); silinen cümleden sonra liste biçimi korunabilsin diye satır tutulur."""
    return [(n, s) for n, line in enumerate(text.splitlines()) for s in SENTENCE.split(line) if re.search(r"\w", s)]


def parse_check(content: str, count: int) -> dict[int, tuple[str, str]]:
    """-> {sıra (0'dan): (sonuç, neden)}; okunamayan çıktı hata sayılmaz."""
    try:
        rows = json.loads(content)["hatali"]
        return {r["no"] - 1: (r["sonuc"], r["neden"]) for r in rows if 1 <= r["no"] <= count and r["sonuc"] in LABELS}
    except (ValueError, KeyError, TypeError):
        return {}


def check_answer(question: str, text: str, sources_text: str, think: bool = False) -> tuple[str, list[dict]]:
    """-> (desteklenmeyen ekleri çıkarılmış cevap, desteklenmeyen cümleler)"""
    sentences = split_sentences(text)
    listed = "\n".join(f"{i}. {s.strip()}" for i, (_, s) in enumerate(sentences, 1))
    result = chat([{"role": "system", "content": CHECK},
                   {"role": "user", "content": f"KAYNAKLAR\n\n{sources_text}\n\nSORU: {question}\n\nCEVABIN CÜMLELERİ\n{listed}"}], think, schema=SCHEMA)
    verdicts = parse_check(result["content"], len(sentences))
    bad = set(verdicts)
    lines: dict[int, list[str]] = {}
    for i, (line, sentence) in enumerate(sentences):
        if i == 0 or i not in bad:
            lines.setdefault(line, []).append(sentence)
    found = [{"cumle": sentences[i][1], "sonuc": verdicts[i][0], "neden": verdicts[i][1], "silindi": i > 0} for i in sorted(bad)]
    return "\n".join(" ".join(parts) for _, parts in sorted(lines.items())), found
