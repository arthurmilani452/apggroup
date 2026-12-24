"""As fantasias da loja de Robux (art/blender/Fantasias.py e Shared/Costume.luau): o teto de triângulos, a Pivot no centro do membro, a
reserva em formas para cada peça, e as costas livres para o malote."""
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import rows  # noqa: E402

SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
COSTUME = open(os.path.join(SHARED, "Costume.luau"), encoding="utf-8").read()
CONFIG = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
# peça: (membro, máximo de peças soltas)
PIECES = {"VovoCabelo": "Head", "VovoXale": "UpperTorso", "VovoSaia": "LowerTorso", "VovoPantufa": "Foot",
          "NinjaCamiseta": "Head", "NinjaCinto": "LowerTorso", "NinjaChinelo": "Foot",
          "CarameloCapuz": "Head", "CarameloColeira": "UpperTorso", "CarameloRabo": "LowerTorso", "CarameloPata": "Foot"}


@pytest.mark.parametrize("name", sorted(PIECES))
def test_modelo(name):
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py Fantasias)"
    assert row["script"] == "Fantasias.py" and row["pivot"] is True
    assert row["limit"] == 1600 and row["triangles"] <= row["drawn"] <= 1600
    assert row["part_centers"]["Pivot"] == [0, 0, 0]
    # vestida, a pessoa inteira fica leve: no máximo 12 peças de material por membro
    assert len(row["parts"]) <= 12, row["parts"]


@pytest.mark.parametrize("name", sorted(PIECES))
def test_reserva(name):
    """Sem o modelo no Roblox a peça é feita de formas: toda peça usada tem a dela."""
    assert re.search(rf"\n\t{name} = \{{", COSTUME), f"{name} sem reserva no Costume.SHAPES"
    assert f'"{name}"' in COSTUME


def test_toda_fantasia_a_venda_existe():
    order = re.search(r"Outfits = \{ (.*?) \}", CONFIG).group(1)
    for key in re.findall(r'"(\w+)"', order):
        assert re.search(rf"\n\t{key} = \{{", COSTUME), f"{key} está na loja e não no Costume.Pieces"


def test_costas_livres():
    """O malote fica nas costas (UpperTorso, z > 0,5): nenhuma peça do tronco pode morar ali."""
    for name in ("VovoXale", "CarameloColeira"):
        size, center = rows()[name]["size"], rows()[name]["center"]
        assert center[2] + size[2] / 2 <= 0.95, (name, center, size)
