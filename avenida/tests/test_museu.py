"""Museu do Sol (docs/superpowers/plans/2026-12-22-avenida-museu.md): os dois modelos do Blender e o prédio no Deserto."""
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

from test_blender_models import BLENDER, rows  # noqa: E402
from test_em_breve import _config_models  # noqa: E402

MODELS = {"MuseuPredio": 20000, "MuseuReliquia": 4000}  # nome: limite de triângulos


# ---------------------------------------------------------------------------------------------------- os modelos

def test_museum_models():
    """models.json: os dois do Museu.py com a Pivot, até o limite, com ID no Config.Models. As letras do nome não são Neon (de dia o
    nome é lido; de noite a âncora acende) e toda peça da relíquia é Sol_..., para o Spin girar a máscara inteira."""
    for name, limit in MODELS.items():
        row = rows().get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Museu)"
        assert row["script"] == "Museu.py" and row["pivot"] is True and "Pivot" in row["parts"]
        assert row["limit"] == limit and row["triangles"] <= limit, (name, row["triangles"])
        assert int(_config_models().get(name, 0)) > 0, f"{name}: envie o modelo e ponha a ID no Config.Models"
    letters = [p for p in rows()["MuseuPredio"]["parts"] if p.startswith("Letra")]
    assert letters and not [p for p in letters if p.endswith("_Neon")], letters
    relic = [p for p in rows()["MuseuReliquia"]["parts"] if p != "Pivot"]
    assert relic and all(p.startswith("Sol_") for p in relic), relic
    assert abs(rows()["MuseuPredio"]["min"][1]) <= 0.06, "o pé do prédio no chão"


def test_museum_script_builds_both():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Museu
    import build_all

    assert "Museu" in build_all.SCRIPTS
    assert {m.name for m in Museu.build()} == set(MODELS)
