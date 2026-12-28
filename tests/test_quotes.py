"""Alıntı seçimi ve belge linki testleri (model gerekmez)."""
import json

from backend.generation import quotes
from backend.generation.quotes import sentences, source_link

ARTICLE = ("(1) Bütünleme sınavı yapılır. (2) Süre 27.02.2025 tarihinde ve 3. yarıyılda başlar. "
           "Bütünleme sınavları için mazeret sınavı yapılmaz.\nDevam şartı aranır.")


def test_sentences_are_exact_parts_of_the_source():
    parts = sentences(ARTICLE)
    assert all(p in ARTICLE for p in parts) and len(parts) == 4
    assert parts[1] == "(2) Süre 27.02.2025 tarihinde ve 3. yarıyılda başlar."


def test_links_open_the_right_place():
    pdf, page = "https://x.edu.tr/a.pdf?sfvrsn=1", "https://x.edu.tr/sayfa#ust"
    assert source_link(pdf, "Bir cümle.", [7, 8]) == f"{pdf}#page=7"
    assert source_link(page, "Yaz-kış açık, ücretsiz.", None) == \
        "https://x.edu.tr/sayfa#:~:text=Yaz%2Dk%C4%B1%C5%9F%20a%C3%A7%C4%B1k%2C%20%C3%BCcretsiz."
    assert source_link(page, "bir iki üç dört beş altı yedi sekiz dokuz", None).endswith("d%C3%B6rt,alt%C4%B1%20yedi%20sekiz%20dokuz")
    assert source_link("https://x.edu.tr/a.docx", "Bir cümle.", None) == "https://x.edu.tr/a.docx"
    assert source_link(page, "AKTS: 5", None, is_course=True) == "https://x.edu.tr/sayfa"


def test_only_existing_sentence_numbers_are_used(monkeypatch):
    reply = {"content": json.dumps({"cumleler": ["1.3", "[1.3]", "1.99", "2.1", "uydurma"]})}
    monkeypatch.setattr(quotes, "chat", lambda *a, **k: reply)
    source = {"no": 1, "url": "https://x.edu.tr/a.pdf", "sayfalar": [2, 2]}
    quotes.add_quotes("s", "c", [source], [{"metin": ARTICLE, "belge_id": "a"}])
    assert source["alintilar"] == ["Bütünleme sınavları için mazeret sınavı yapılmaz."] and source["link"].endswith("#page=2")


def test_broken_reply_leaves_the_source_without_a_quote(monkeypatch):
    monkeypatch.setattr(quotes, "chat", lambda *a, **k: {"content": "bozuk"})
    source = {"no": 1, "url": "https://x.edu.tr/a.pdf", "sayfalar": None}
    quotes.add_quotes("s", "c", [source], [{"metin": ARTICLE, "belge_id": "a"}])
    assert source["alintilar"] == [] and source["link"] == "https://x.edu.tr/a.pdf"


def test_bullets_are_separate_sentences():
    text = "Kayıtlı öğrenciler dersten çekilemez. · En fazla 3 (üç) ders alınabilir. · Yeni ders eklenebilir."
    assert [s.strip("· ") for s in sentences(text)][1] == "En fazla 3 (üç) ders alınabilir."
