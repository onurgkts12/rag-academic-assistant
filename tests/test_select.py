from backend.generation import select


def test_parse_selection_drops_invalid_and_repeated_numbers():
    assert select.parse_selection('{"aranan": [], "secilen": [3, 1, 3, 0, 9]}', 5) == [2, 0]
    assert select.parse_selection("bozuk", 5) == []


def test_empty_selection_keeps_search_order(monkeypatch):
    hits = [{"no": i} for i in range(20)]
    monkeypatch.setattr(select, "chat", lambda *a, **k: {"content": '{"aranan": ["x"], "secilen": []}'})
    assert select.select_chunks("?", hits, "", 6) == hits[:6]
    monkeypatch.setattr(select, "chat", lambda *a, **k: {"content": '{"aranan": ["x"], "secilen": [15, 2]}'})
    assert select.select_chunks("?", hits, "", 6) == [hits[14], hits[1]]
