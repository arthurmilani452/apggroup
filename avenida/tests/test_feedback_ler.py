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


EVIL = "oi\x1b[2J\x1b]0;dono\x07 tchau\x9b31m\u202eevil\x00\x7f\tfim\nlinha 2 é 🎉"


def _raw_controls(text):
    """Os caracteres de controle e de formatação crus no texto (a quebra de linha do JSON e do print não conta)."""
    import unicodedata
    return [hex(ord(ch)) for ch in text if ch != "\n" and unicodedata.category(ch) in ("Cc", "Cf")]


def test_summary_strips_terminal_escapes():
    """Revisão final (M2): o texto é do jogador; nada dele chega cru ao terminal (ESC, BEL, NUL, DEL, CSI de 8 bits, marca de
    direção do texto), numa linha só, com os acentos e o emoji."""
    lines = ler.summary([{"stars": 4, "text": EVIL, "userId": "1\x1b[31m", "at": 5, "placeVersion": 9}])
    assert len(lines) == 2
    assert _raw_controls(lines[1]) == []
    assert "oi[2J]0;dono tchau31mevil fim linha 2 é 🎉" in lines[1]
    assert "usuário 1[31m" in lines[1]


def test_json_escapes_controls_but_keeps_the_data(monkeypatch, capsys):
    entries = [{"stars": 4, "text": EVIL, "userId": 1, "at": 5, "key": "5_1"}]
    monkeypatch.setattr(ler, "read_all", lambda: entries)
    monkeypatch.setattr(sys, "argv", ["ler.py", "--json"])
    assert ler.main() == 0
    out = capsys.readouterr().out
    assert _raw_controls(out) == []
    import json
    assert json.loads(out) == entries  # o JSON continua o mesmo
    assert "é 🎉" in out and "\\u001b" in out and "\\u202e" in out


def test_safe_json_outside_basic_plane():
    out = ler.safe_json([{"text": "a\U000e0001b"}])  # TAG (Cf) fora do plano básico: par de substitutos
    import json
    assert _raw_controls(out) == [] and json.loads(out) == [{"text": "a\U000e0001b"}]
