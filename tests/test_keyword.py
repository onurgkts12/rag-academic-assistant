from types import SimpleNamespace

from backend.retrieval.keyword import keyword_scores, tokens


class FakeQdrant:
    texts = {1: "COME 218 dersinin ön koşulu", 2: "Erasmus başvuruları", 3: "Yaz öğretimi", 4: "Kütüphane saatleri"}

    def scroll(self, *_, **__):
        return [SimpleNamespace(id=i, payload={"arama_metni": t}) for i, t in self.texts.items()], None


def test_tokens_join_course_codes_and_drop_suffixes():
    assert tokens("COME 218 İçin başvurusu") == ["come218", "için", "başvu"] == tokens("COME 218 için BAŞVURULAR")


def test_best_match_gets_one_and_unknown_words_get_nothing():
    fake = FakeQdrant()
    scores = keyword_scores("COME 218 ön koşul", fake, "x")
    assert scores == {1: 1.0} and keyword_scores("erasmus başvurusu", fake, "x")[2] == 1
    assert keyword_scores("zzz", fake, "x") == {}
