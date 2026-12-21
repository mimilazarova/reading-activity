import json
from types import SimpleNamespace

import ai
from lookup import parse


def reply(data, stop_reason="end_turn"):
    block = SimpleNamespace(type="text", text=json.dumps(data))
    return SimpleNamespace(stop_reason=stop_reason, content=[block])


def test_open_library():
    docs = [{"title": "The Hobbit", "author_name": ["J.R.R. Tolkien"], "number_of_pages_median": 310, "cover_i": 7}, {}]
    first, empty = parse({"docs": docs})
    assert first == {"title": "The Hobbit", "author": "J.R.R. Tolkien", "pages": 310, "cover_id": 7}
    assert empty == {"title": "", "author": "", "pages": None, "cover_id": None}
    assert parse({"docs": []}) == []


def test_haiku_reply():
    book = {"found": True, "title": "Dune", "author": "Frank Herbert", "pages_guess": 600}
    assert ai.parse(reply(book)) == book
    assert ai.parse(reply({"found": False, "title": None, "author": None, "pages_guess": None})) is None
    assert ai.parse(reply(book, "refusal")) is None


def test_ai_off_never_calls(monkeypatch):
    def boom():
        raise AssertionError("Anthropic client created with AI off")

    monkeypatch.setattr(ai.anthropic, "Anthropic", boom)
    assert ai.book_from_title("Dune", False) is None
