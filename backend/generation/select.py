"""Cevaptan önce soruyla ilgili parçaları seçtirir.

Küçük model, benzer ama ilgisiz parçaların arasında yanlış kuralı seçebiliyor (ölçüm: eval/RESULTS.md).
Bu adım çok sayıda adayı bir kez okutur, cevap yalnızca seçilenlerden yazılır.
"""
import json

from backend.ollama import chat

CANDIDATES = 15
MAX_SELECTED = 4
SELECT = f"""Sana bir öğrenci sorusu ve numaralı metin parçaları verilecek. Soruyu cevaplama; cevap için gereken parçaları seç.

1. "aranan": Sorunun cevaplanması için gereken bilgileri kısa maddeler halinde yaz. Soru birkaç şey soruyorsa her birini ayrı yaz.
2. "secilen": Bu bilgileri açıkça içeren parçaların numaraları, en gerekli olan başta, en fazla {MAX_SELECTED} tane.

Kurallar:
- Aynı konudan söz etmesi yetmez; parça aranan bilgiyi kendisi vermeli.
- Aranan her bilgi için en az bir parça seçmeye çalış.
- Aynı bilgi birden çok parçada varsa kapsamı "üniversite geneli" olan yönetmelik veya yönergeyi seç.
- Yalnızca başka bir bölüme, düzeye (lisansüstü, hazırlık) veya işleme ait parçayı, soru onu sormuyorsa seçme.
- Hiçbir parça aranan bilgiyi vermiyorsa "secilen" boş kalsın."""
SCHEMA = {"type": "object", "required": ["aranan", "secilen"], "properties": {
    "aranan": {"type": "array", "items": {"type": "string"}, "maxItems": 5},
    "secilen": {"type": "array", "items": {"type": "integer"}, "maxItems": MAX_SELECTED}}}


def parse_selection(content: str, count: int) -> list[int]:
    """-> 0'dan başlayan sıra numaraları; geçersiz ve yinelenen numaralar atılır."""
    try:
        numbers = json.loads(content)["secilen"]
    except (ValueError, KeyError, TypeError):
        return []
    return [n - 1 for n in dict.fromkeys(numbers) if isinstance(n, int) and 1 <= n <= count][:MAX_SELECTED]


def select_chunks(question: str, hits: list[dict], sources_text: str, fallback: int) -> list[dict]:
    """Seçim boşsa arama sırası korunur; "belgelerde yok" kararını cevap adımı verir."""
    candidates = hits[:CANDIDATES]
    result = chat([{"role": "system", "content": SELECT}, {"role": "user", "content": f"PARÇALAR\n\n{sources_text}\n\nSORU: {question}"}],
                  False, schema=SCHEMA)
    return [candidates[i] for i in parse_selection(result["content"], len(candidates))] or hits[:fallback]
