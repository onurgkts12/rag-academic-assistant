"""Parçalama testleri."""
from backend.ingest.chunking import MAX_CHARS, chunk_document, split_text

DOC = {"id": "abc", "baslik": "Örnek Yönerge", "url": "https://x", "kategori": "yonetmelik_yonerge", "guncellik": "eski",
       "durum": "tamam", "kopya_asil": None}


def article(no: str, text: str) -> dict:
    return {"tip": "madde", "madde": no, "baslik": "Başvuru", "sayfalar": [2, 3], "metin": text}


def test_no_text_is_lost_and_limit_is_respected():
    text = "\n".join(f"{i}. satır " + "kelime " * (i % 60) for i in range(300)) + "\n" + "uzun " * 2000
    chunks = split_text(text)
    assert max(map(len, chunks)) <= MAX_CHARS
    assert set(text.split()) == set(" ".join(chunks).split())
    assert sum(c.count("uzun") for c in chunks) >= 2000


def test_each_article_is_its_own_chunk_with_source_fields():
    chunks = chunk_document({**DOC, "bolumler": [article("5", "Kısa."), article("6", "Başvurular dönem başında yapılır.")]})
    assert [c["yer"] for c in chunks] == ["Madde 5 - Başvuru", "Madde 6 - Başvuru"]
    assert chunks[0]["guncellik"] == "eski" and chunks[0]["sayfalar"] == [2, 3]
    assert chunks[1]["arama_metni"].startswith("Örnek Yönerge > Madde 6 - Başvuru\n")


def test_calendar_rows_are_grouped_and_keep_their_dates():
    rows = [{"tip": "takvim", "tarih": f"{i} Eylül", "metin": "Kayıt haftası", "sayfalar": [1, 1]} for i in range(1, 6)]
    chunks = chunk_document({**DOC, "bolumler": rows})
    assert len(chunks) == 1 and "3 Eylül: Kayıt haftası" in chunks[0]["metin"]


def test_ids_are_stable():
    doc = {**DOC, "bolumler": [article("1", "Amaç metni burada.")]}
    assert chunk_document(doc)[0]["id"] == chunk_document(doc)[0]["id"]
