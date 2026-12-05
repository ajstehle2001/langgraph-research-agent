import os

from agent import extract_text, load_env


class _Msg:
    def __init__(self, content):
        self.content = content


def test_extract_text_from_string():
    assert extract_text(_Msg("hello")) == "hello"


def test_extract_text_filters_thinking_blocks():
    content = [
        {"type": "thinking", "thinking": "...", "signature": "x"},
        {"type": "text", "text": "the answer"},
    ]
    assert extract_text(_Msg(content)) == "the answer"


def test_extract_text_joins_text_blocks():
    content = [{"type": "text", "text": "a"}, {"type": "text", "text": "b"}]
    assert extract_text(_Msg(content)) == "a\nb"


def test_load_env(tmp_path, monkeypatch):
    p = tmp_path / ".env"
    p.write_text("FOO=bar\n# comment\nBAZ=qux\n")
    monkeypatch.delenv("FOO", raising=False)
    monkeypatch.delenv("BAZ", raising=False)
    load_env(str(p))
    assert os.environ.get("FOO") == "bar"
    assert os.environ.get("BAZ") == "qux"
