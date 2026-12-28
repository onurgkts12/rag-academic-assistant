"""Metin çıkarma, madde ayırma ve güncellik etiketlerinin testleri."""
from datetime import date

import pytest

from backend.ingest.currency import (
    academic_year, current_academic_year, date_in_text, find_date, label_documents,
)
from backend.ingest.readers import read_html
from backend.ingest.structure import drop_repeated_edges, split_articles, split_paragraphs
from extract_text import document_title

TODAY = date(2026, 12, 28)


def lines(text: str, page: int = 1) -> list[tuple[int, str]]:
    return [(page, x) for x in text.strip().split("\n")]


def test_articles_keep_title_chapter_and_pages():
    first = lines("DOĞUŞ ÜNİVERSİTESİ\nBİRİNCİ BÖLÜM\nAmaç ve Kapsam\nAmaç\nMADDE 1 – (1) Amaç metni.")
    second = lines("devamı burada.\nKapsam\nMADDE 2 – (1) Kapsam metni.", page=2)
    articles = [s for s in split_articles(first + second) if s["tip"] == "madde"]
    assert [(a["madde"], a["baslik"], a["sayfalar"]) for a in articles] == [
        ("1", "Amaç", [1, 2]), ("2", "Kapsam", [2, 2])]
    assert articles[1]["bolum"] == "BİRİNCİ BÖLÜM - Amaç ve Kapsam"
    assert articles[0]["metin"] == "(1) Amaç metni. devamı burada."


@pytest.mark.parametrize("line", ["MADDE 2- (1) x", "Madde 2 (1) x", "Madde-2 1) x", "ARTICLE 2 - (1) x",
                                  "Dağıtım esasları: MADDE 2 - (1) x", "Başlık\nMADDE \n2- (1) x",
                                  "Guest Student ARTICLE\n2 - (1) x"])
def test_article_spelling_variants(line):
    found = [s["madde"] for s in split_articles(lines(f"MADDE 1 – (1) ilk.\n{line}")) if s["tip"] == "madde"]
    assert found == ["1", "2"]


def test_article_reference_in_sentence_is_not_a_new_article():
    sections = split_articles(lines("MADDE 1 – (1) Yönetmeliğin ilgili\nmadde 7\nhükmü uygulanır."))
    assert len(sections) == 1


def test_provisional_article_is_labelled():
    sections = split_articles(lines("MADDE 1 – (1) x.\nGEÇİCİ MADDE 1 – (1) y."))
    assert [s["madde"] for s in sections] == ["1", "Geçici 1"]


def test_paragraphs_ignore_footnote_markers():
    parts = split_paragraphs("(1) AGNO (Değişik ibare:RG-24/8/2021-31578)(1) 2.50 olmalı. (2)- a) İkinci.")
    assert [(p["no"], p["metin"]) for p in parts] == [
        (1, "AGNO (Değişik ibare:RG-24/8/2021-31578)(1) 2.50 olmalı."), (2, "a) İkinci.")]


def test_repeated_edges_are_removed_but_article_lines_stay():
    pages = [["DOĞUŞ ÜNİVERSİTESİ", f"MADDE {i} -", f"metin {i}", "a", f"b {i}", f"c {i}", f"Sayfa {i} / 4"] for i in range(1, 5)]
    assert drop_repeated_edges(pages)[2] == ["MADDE 3 -", "metin 3", "a", "b 3", "c 3"]


def test_date_uses_latest_amendment_not_the_cited_law():
    text = "MADDE 3 – 4/11/1981 tarihli ve 2547 sayılı Kanun. (Değişik:RG-24/8/2021-31578) (Ek:RG-7/3/2018-30353)"
    assert date_in_text(text, TODAY) == date(2021, 8, 24)
    assert date_in_text("4/11/1981 tarihli ve 2547 sayılı Kanun", TODAY) is None


def test_date_from_senate_decision_and_official_gazette():
    assert date_in_text("(06.06.2022 tarih, 2022/13 sayılı Senato Kararı ile onaylanmıştır.)", TODAY) == date(2022, 6, 6)
    assert date_in_text("26 Nisan 2020 PAZAR\nResmî Gazete\nSayı : 31110", TODAY) == date(2020, 4, 26)


def test_missing_date_is_not_guessed():
    assert find_date("Yönerge", "https://x/yonerge.pdf", "metin", "bilinmiyor", TODAY) == (None, "yok")


def test_academic_year():
    assert academic_year("2026-2027 Akademik Takvimi") == "2026-2027"
    assert academic_year("2020-2026 arası") is None
    assert current_academic_year(date(2026, 8, 31)) == "2025-2026"


def doc(id_: str, title: str, when: str | None = None, **extra) -> dict:
    return {"id": id_, "baslik": title, "kategori": "yonetmelik_yonerge", "tur": "pdf", "dil": "tr",
            "belge_tarihi": when, "gecerlilik_donemi": None, **extra}


def test_only_superseded_versions_are_outdated():
    docs = [doc("a", "ÇİFT ANADAL YÖNERGESİ", "2021-08-02"), doc("b", "Doğuş Üniversitesi Çift Anadal Yönergesi", "2022-06-06"),
            doc("c", "BURS YÖNERGESİ", "2015-01-01"), doc("d", "ETİK YÖNERGESİ")]
    label_documents(docs, TODAY)
    assert [d["guncellik"] for d in docs] == ["eski", "guncel", "guncel", "belirsiz"]
    assert docs[0]["yeni_surum"] == "b"


def test_calendars_follow_academic_year():
    docs = [doc(p, "Takvim", kategori="akademik_takvim", gecerlilik_donemi=p) for p in ("2025-2026", "2026-2027")]
    label_documents(docs, TODAY)
    assert [d["guncellik"] for d in docs] == ["eski", "guncel"]


def test_amendment_is_linked_to_its_base():
    docs = [doc("a", "YAZ ÖĞRETİMİ YÖNETMELİĞİ", "2015-08-28"),
            doc("b", "Yaz Öğretimi Yönetmeliğinde Değişiklik Yapılmasına Dair Yönetmelik", "2022-08-22")]
    label_documents(docs, TODAY)
    assert docs[1]["ana_belge"] == "a" and docs[0]["guncellik"] == "guncel"


def test_title_comes_from_document_when_link_text_is_generic():
    text = "Sayfa 1 / 4\nDOĞUŞ ÜNİVERSİTESİ\nBURS YÖNERGESİ\n(06.06.2022 tarihli)\nMADDE 1 - x"
    assert document_title(text, "tıklayınız") == "DOĞUŞ ÜNİVERSİTESİ BURS YÖNERGESİ"


def test_html_drops_menu_and_splits_by_heading(tmp_path):
    page = tmp_path / "x.html"
    page.write_text("<body><nav>Menü</nav><main><h1>Staj</h1><p>" + "Staj süresi 30 iş günüdür. " * 10 +
                    "</p><table><tr><td>Dönem</td><td>Güz</td></tr></table></main></body>", encoding="utf-8")
    result = read_html(page)
    assert result["durum"] == "tamam" and "Menü" not in result["metin"]
    assert result["bolumler"][0]["baslik"] == "Staj" and "Dönem | Güz" in result["bolumler"][0]["metin"]


ANNOUNCEMENT = "https://www.dogus.edu.tr/duyurular/detay/x"
EVENT = "https://www.dogus.edu.tr/etkinlikler/detay/2026/04/14/default-calendar/x"


@pytest.mark.parametrize("url, title, when, expected", [
    (ANNOUNCEMENT, "Erasmus Dil Sınavı", date(2018, 1, 3), ("eski", "2017-2018")),
    (ANNOUNCEMENT, "Mazeret sınavı", date(2026, 11, 2), ("guncel", "2026-2027")),
    (ANNOUNCEMENT, "2026-2027 Yatay Geçiş", date(2026, 7, 1), ("guncel", "2026-2027")),
    (ANNOUNCEMENT, "Kayıt işlemleri", date(2026, 8, 11), ("belirsiz", None)),
    (ANNOUNCEMENT, "Kayıt işlemleri", date(2025, 8, 11), ("eski", "2024-2025")),
    (ANNOUNCEMENT, "Tarihsiz duyuru", None, ("belirsiz", None)),
    (EVENT, "Söyleşi", date(2026, 4, 14), ("eski", "2025-2026")),
    (EVENT, "Söyleşi", date(2027, 3, 1), ("guncel", "2026-2027")),
])
def test_announcements_and_events_are_labelled_by_date(url, title, when, expected):
    from backend.ingest.currency import timely_label
    assert timely_label(url, title, when, date(2026, 12, 28)) == expected


def test_page_and_url_dates_are_read():
    from backend.ingest.currency import url_date, written_date
    assert written_date("Tarih: 03 Ağustos 2018") == date(2018, 8, 3)
    assert url_date(EVENT) == date(2026, 4, 14) and url_date(ANNOUNCEMENT) is None


def test_split_letters_are_composed():
    from backend.ingest.readers import compose
    assert compose({"metin": ["o\u0308g\u0306renci", 3, None]}) == {"metin": ["öğrenci", 3, None]}


def test_directive_repealed_by_name_and_date_is_outdated():
    from datetime import date

    from backend.ingest.currency import label_documents

    def directive(id_: str, title: str, when: str, text: str = "") -> dict:
        return {"id": id_, "baslik": title, "url": "https://x.edu.tr/a.pdf", "kategori": "yonetmelik_yonerge", "tur": "pdf", "dil": "tr",
                "belge_tarihi": when, "gecerlilik_donemi": None, "bolumler": [{"metin": text}]}
    repeal = "30.12.2011 tarih, 2011/16 sayılı toplantıda onaylanan YANDAL Yönergesi yürürlükten kaldırılmıştır."
    minor = directive("a", "YANDAL PROGRAMI YÖNERGESİ", "2011-12-30")
    same_day = directive("b", "DİKEY GEÇİŞ YÖNERGESİ", "2011-12-30")
    other_date = directive("c", "YANDAL YÖNERGESİ", "2013-01-01")
    first = directive("d", "ÇİFT ANADAL VE YANDAL YÖNERGESİ", "2021-08-02", repeal)
    latest = directive("e", "ÇİFT ANADAL VE YANDAL YÖNERGESİ", "2022-06-06", repeal)
    label_documents([minor, same_day, other_date, first, latest], date(2026, 12, 28))
    assert (minor["guncellik"], minor["yeni_surum"]) == ("eski", "e")
    assert same_day["guncellik"] == other_date["guncellik"] == latest["guncellik"] == "guncel"
