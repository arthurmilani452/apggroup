"""ler.py: resumo das opiniões e o aviso de falta de permissão (sem rede: requests é trocado por um falso)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "feedback"))

import ler  # noqa: E402


class FakeResponse:
    def __init__(self, status, body=None):
        self.status_code, self._body, self.text = status, body, ""

    def json(self):
        return self._body


def test_summary_counts_and_orders():
    entries = [{"stars": 5, "text": "ótimo", "userId": 1, "at": 20, "placeVersion": 3},
               {"stars": 2, "text": "", "userId": 2, "at": 10, "placeVersion": 3}]
    lines = ler.summary(entries)
    assert lines[0] == "2 opiniões, média 3.50 estrelas"
    assert "ótimo" in lines[1] and "(sem texto)" in lines[2]


def test_summary_empty():
    assert ler.summary([])[0].startswith("0 opiniões")


def test_read_all_sorted_newest_first(monkeypatch):
    values = {"10_1": {"stars": 1, "at": 10}, "20_2": {"stars": 5, "at": 20}}

    def fake_get(url, params=None, timeout=None):
        if url.endswith("/entry"):
            return FakeResponse(200, values[params["entryKey"]])
        return FakeResponse(200, {"keys": [{"key": k} for k in values]})

    monkeypatch.setattr(ler.requests, "get", fake_get)
    assert [e["at"] for e in ler.read_all()] == [20, 10]


def test_no_permission_prints_one_line(monkeypatch, capsys):
    monkeypatch.setattr(ler.requests, "get", lambda *a, **k: FakeResponse(403, {}))
    monkeypatch.setattr(sys, "argv", ["ler.py"])
    assert ler.main() == 2
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 1 and "sem permissão" in out[0]


def test_empty_when_store_missing(monkeypatch):
    monkeypatch.setattr(ler.requests, "get", lambda *a, **k: FakeResponse(404, {}))
    assert ler.read_all() == []
