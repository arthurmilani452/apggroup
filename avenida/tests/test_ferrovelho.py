"""O gambá que vende no Ferro-Velho (art/blender/FerroVelho.py; as juntas e o lugar em builder/plaza.py): o GambaSucata do mapa, numa âncora dentro
da âncora do ônibus (Map.JunkShop.Vendor), e o GambaSucataPerto, o mesmo boneco com mais lados para a cena da loja e o canto do painel. O ônibus,
o balcão e a praça ficam no test_praca.py. Sem os modelos enviados (ID 0) o mapa mostra os blocos."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import plaza  # noqa: E402
import world  # noqa: E402
from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _flag, _kids, _name, _parts, _pos, _size, _workspace  # noqa: E402
from test_cadeia_modelos import check_script, check_solid, check_stats, parts  # noqa: E402

TOP = world.TOP
JX, JZ = plaza.JUNK["at"]
# modelo: (script, triângulos desenhados, peças)
MODELS = {"OnibusSucata": ("FerroVelho", plaza.MODELS["OnibusSucata"]["drawn"], 60), "GambaSucata": ("FerroVelho", 3300, 32),
          "GambaSucataPerto": ("FerroVelho", 7600, 32)}
WEIGHT = {"GambaSucata": 2800, "GambaSucataPerto": 6500}  # o que vai para o Roblox: o do mapa entra na conta da praça, o de perto só existe na cena
LABELS = {"Corpo", "Cabeca", "Oculos", "BracoE", "BracoD", "Rabo"}  # as peças que a cena mexe (Shared/JunkSceneRules)


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    ws = _workspace(tmp_path_factory.mktemp("ferrovelho"))
    return _kids(_kids(ws)["Map"])["JunkShop"], list(common.ANCHORS)


def test_vendor_stands_behind_the_counter(mapa):
    """O vendedor é o Map.JunkShop.Vendor, em cima de um caixote atrás do balcão, de cara para a praça (o modelo olha para -Z, daí o giro de 180); os
    blocos dele não colidem, cabem na janela da loja e não mudam os sorteios do mapa (cor exata)."""
    shop, anchors = mapa
    vendor = _kids(shop)["Vendor"]
    assert _attrs(vendor)["Model3D"] == "GambaSucata" and not [k for k in _attrs(vendor) if k.startswith("Pivot_")]
    assert [a[1:] for a in anchors if a[0] == "GambaSucata"] == [((JX + 3.2, TOP + 1.2, JZ - 1.4), 180.0, 1.0)]
    for p in _parts(vendor):
        assert not _flag(p, "CanCollide"), _name(p)
    (x0, x1), top = plaza.SHOP_WINDOW["x"], TOP + 6.2
    counter = next(p for p in _parts(shop) if _name(p) == "Counter")
    for p in _parts(vendor):
        (x, y, z), s = _pos(p), _size(p)
        assert JX + x0 < x < JX + x1 and y < top and z < JZ + 0.6, (_name(p), x, y, z)
    head = next(p for p in _parts(vendor) if _name(p) == "VendorHead")
    assert _pos(head)[1] > _pos(counter)[1] + _size(counter)[1] / 2 + 0.5  # a cabeça inteira aparece por cima do balcão


@pytest.mark.parametrize("name", sorted(MODELS))
def test_models(name):
    """models.json e Config: o script, os limites, as peças <Rótulo>_<RRGGBB>[_<Material>] e a linha do ID."""
    check_stats(name, MODELS)
    if name in WEIGHT:
        assert rows()[name]["triangles"] <= WEIGHT[name], rows()[name]["triangles"]


def test_script_matches_the_files():
    check_script("FerroVelho", MODELS)


@pytest.mark.parametrize("name", ["GambaSucata", "GambaSucataPerto"])
def test_vendor_pieces_and_joints(name):
    """Os dois gambás têm os mesmos rótulos, um para cada peça que se mexe, girando nos pontos da plaza.GAMBA; os pés no chão e, no do mapa, o maior
    lado de coisa miúda (Config.Details.Size), que some de longe."""
    row = rows()[name]
    assert {p.split("_")[0] for p in parts(name)} == LABELS
    axes = row["spin_axes"]
    assert set(axes) == LABELS
    for label, key in (("Cabeca", "Neck"), ("Oculos", "Temple"), ("Rabo", "Rabo"), ("BracoE", "BracoE"), ("BracoD", "BracoD")):
        assert axes[label]["point"] == pytest.approx(list(plaza.GAMBA[key]), abs=1e-3), label
    assert plaza.GAMBA["BracoE"][0] > 0 > plaza.GAMBA["BracoD"][0]
    assert -0.1 <= row["min"][1] <= 0.01 and 4.5 <= row["max"][1] <= 5.0 and row["longest"] <= 5.0


def test_close_up_vendor_is_the_same_character():
    """O de perto troca com o do mapa sem pular: a mesma caixa, as mesmas cores em cada rótulo e as mesmas juntas, só com mais lados."""
    far, near = rows()["GambaSucata"], rows()["GambaSucataPerto"]
    for key in ("min", "max"):
        assert near[key] == pytest.approx(far[key], abs=0.03), key
    assert near["parts"] == far["parts"] and near["spin_axes"] == far["spin_axes"]
    assert near["triangles"] > 2 * far["triangles"]


@pytest.mark.parametrize("name", ["GambaSucata", "GambaSucataPerto"])
def test_vendor_shows_no_back_faces(name):
    pytest.importorskip("bpy")
    import FerroVelho

    check_solid(name, next(m for m in FerroVelho.build() if m.name == name))
