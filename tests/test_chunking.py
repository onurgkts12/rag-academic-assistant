"""Parçalama testleri."""
from backend.ingest.chunking import MAX_CHARS, chunk_document, chunk_fixed, split_clauses, split_text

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


def test_clauses_separate_similar_rules_and_repeat_the_intro():
    text = ("(1) Başvuru koşulları;\na) " + "Genel açıklama. " * 25 + "f) Öğrenci çift anadala en geç 5. yarıyılda başvurur. "
            "g) " + "Ortalama koşulu aranır. " * 18 + "i) Öğrenci yandala en geç 6. yarıyılda başvurur.\n(2) Karar kurula aittir.")
    chunks = split_clauses(text)
    assert not any("5. yarıyılda" in c and "6. yarıyılda" in c for c in chunks)
    assert next(c for c in chunks if "5. yarıyılda" in c).startswith("(1) Başvuru koşulları;")
    assert set(text.split()) == set(" ".join(chunks).split())


def test_clause_option_only_changes_articles_and_calendars():
    page = {"tip": "sayfa", "baslik": "Bilgi", "metin": "Uzun metin. " * 100}
    doc = {**DOC, "tur": "html", "bolumler": [page]}
    assert chunk_document(doc, clauses=True) == chunk_document(doc)


def test_calendar_rows_keep_their_term_and_level():
    row = lambda day, text: {"tip": "takvim", "tarih": day, "metin": text, "sayfalar": [1, 1]}  # noqa: E731
    head = lambda text: {"tip": "baslik", "metin": text, "sayfalar": [1, 1]}  # noqa: E731
    sections = [row("6 Ocak 2027", "Tek Ders Sınavı Başvuruları İçin Son Tarih"), head("BAHAR DÖNEMİ"), head("DOKTORA"),
                row("25 Mayıs 2027", "Tek Ders Sınavı Başvuruları İçin Son Tarih"), head("1 Haziran 2027 Tek Ders Sınavı Tarihi"),
                head("Resmi Tatiller"), row("28 Ekim 2026", "Cumhuriyet Bayramı nedeniyle resmî tatil")]
    chunks = chunk_document({"id": "t", "baslik": "Takvim 2026-2027", "url": "https://www.dogus.edu.tr/a", "bolumler": sections})
    assert [c["yer"] for c in chunks] == ["Takvim - Güz Dönemi", "Takvim - Bahar Dönemi, Doktora", "Takvim"]
    assert chunks[1]["metin"].endswith("1 Haziran 2027: Tek Ders Sınavı Tarihi")


def test_fixed_chunks_ignore_articles_but_keep_all_text():
    doc = {**DOC, "bolumler": [article("5", "Başvuru yapılır. " * 10), article("6", "Karar verilir. " * 10),
                               {"tip": "takvim", "tarih": "3 Eylül", "metin": "Kayıt haftası"}]}
    whole = chunk_fixed(doc, 2000, 0)
    assert len(whole) == 1 and whole[0]["yer"] is None and whole[0]["madde"] is None
    assert "Madde 6 - Başvuru" in whole[0]["metin"] and "3 Eylül: Kayıt haftası" in whole[0]["metin"]
    assert all(len(c["metin"]) <= 200 for c in chunk_fixed(doc, 200, 50))
