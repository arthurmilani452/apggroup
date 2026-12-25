"""O gambá que vende no Ferro-Velho (art/blender/FerroVelho.py; as juntas e o lugar em builder/plaza.py): o GambaSucata do mapa, numa âncora dentro
da âncora do ônibus (Map.JunkShop.Vendor), o GambaSucataPerto, o mesmo boneco com mais lados para a cena da loja e o canto do painel, e o
LojaSucata, o ônibus por dentro, que só existe durante a cena (StarterPlayerScripts/JunkScene). O ônibus, o balcão e a praça ficam no
test_praca.py. Sem os modelos enviados (ID 0) o mapa mostra os blocos e a loja abre direto."""
import math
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
          "GambaSucataPerto": ("FerroVelho", 7600, 32), "LojaSucata": ("FerroVelho", 12000, 52)}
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


@pytest.mark.parametrize("name", ["GambaSucata", "GambaSucataPerto", "LojaSucata"])
def test_no_back_faces(name):
    """Nenhum buraco (o Roblox não desenha o verso): no gambá, de lugar nenhum em volta; na loja, de onde a câmera da cena passa."""
    pytest.importorskip("bpy")
    import FerroVelho

    check_solid(name, next(m for m in FerroVelho.build() if m.name == name), FerroVelho.AR_LOJA if name == "LojaSucata" else None)


# ---------------------------------------------------------------------------- a loja por dentro
# a câmera da cena (JunkSceneRules, EYES): o começo recuado, o lugar dela e o fim: (olho, para onde olha), com 50 graus de altura
EYES = (((-2.9, 5.5, 13.2), (-1.2, 3.3, -1)), ((-1.5, 5.2, 11), (1.4, 3.4, -2)), ((0.2, 4.9, 8.6), (1.9, 3.9, -2.6)))


def _screen(eye, at, p):
    """Onde o ponto cai na tela: (x, y) em alturas de meia tela; None = atrás da câmera."""
    f = [b - a for a, b in zip(eye, at)]
    n = math.sqrt(sum(v * v for v in f))
    f = [v / n for v in f]
    h = math.hypot(f[0], f[2])
    right = (-f[2] / h, 0.0, f[0] / h)
    up = (right[1] * f[2] - right[2] * f[1], right[2] * f[0] - right[0] * f[2], right[0] * f[1] - right[1] * f[0])
    d = [b - a for a, b in zip(eye, p)]
    x, y, z = (sum(a * b for a, b in zip(axis, d)) for axis in (right, up, f))
    k = math.tan(math.radians(25))
    return (x / z / k, y / z / k) if z > 0.1 else None


@pytest.fixture(scope="module")
def loja():
    """{rótulo: [cantos]} da loja recém-desenhada, no quadro dela."""
    pytest.importorskip("bpy")
    import FerroVelho

    out = {}
    for g in next(m for m in FerroVelho.build() if m.name == "LojaSucata").groups.values():
        out.setdefault(g["label"], []).extend(tuple(v.co) for v in g["bm"].verts)
        assert g["labels"] == {g["label"]} or not g["labels"] & {"Catraca", "PegaMao", "Lampadas", *("Arma%d" % i for i in range(1, 7))}, g["labels"]
    return out


def _span(points):
    return [(min(p[k] for p in points), max(p[k] for p in points)) for k in range(3)]


def test_room_labels_are_where_the_scene_looks(loja):
    """As peças que a cena mexe: a catraca em volta do eixo dela (três braços iguais), a alça pendurada, as seis armas da esquerda para a direita na
    parede (a ordem do Config.Weapons) e as lâmpadas acesas; a sala tem o tamanho combinado, com a entrada à esquerda e o balcão na frente do gambá."""
    x, y, z = _span(loja["Catraca"])
    assert (x[0] + x[1]) / 2 == pytest.approx(-4.4, abs=0.6) and (z[0] + z[1]) / 2 == pytest.approx(1.5, abs=0.6) and y[0] > 1
    reach = [max(math.hypot(px + 4.4, pz - 1.5) for px, _, pz in loja["Catraca"] if math.degrees(math.atan2(pz - 1.5, px + 4.4)) % 360 // 120 == k) for k in range(3)]
    assert max(reach) - min(reach) < 0.05, reach
    centers = [sum(v) / 2 for v in (_span(loja["Arma%d" % i])[0] for i in range(1, 7))]
    assert centers == sorted(centers) and -1.7 < centers[0] and centers[-1] < 7.6, centers
    for i in range(1, 7):
        (_, _), (low, high), (back, front) = _span(loja["Arma%d" % i])
        assert low > 3.6 and high < 8 and -5 < back and front < -3.6 and high - low > 1.6, (i, low, high, back, front)
    strap = _span(loja["PegaMao"])
    assert strap[0][1] - strap[0][0] < 1 and strap[1][1] < 8
    assert [p for p in parts("LojaSucata") if p.startswith("Lampadas_")] == ["Lampadas_FFE8A0_Neon"]
    top = _span(loja["Tampo"])
    assert top[1][1] == pytest.approx(3.2, abs=0.02) and top[0][0] < 0 and top[0][1] > 6.5 and top[2][0] > -2.0
    row = rows()["LojaSucata"]
    assert row["min"][0] >= -8.5 and row["max"][0] <= 8.5 and -5.2 <= row["min"][2] and row["max"][1] <= 8.6
    assert not [p for p in parts("LojaSucata") if p.split("_")[0].endswith(("Pt", "En"))]  # nada escrito: só desenho


def test_nothing_hangs_in_front_of_the_weapons(loja):
    """O brilho corre pelas armas e o gambá ri no meio delas: do lugar da câmera até o fim, nenhuma alça nem lâmpada passa na frente de uma arma ou do
    rosto dele."""
    face = [(2.6 + dx, 1.2 + dy, -2.6 + dz) for dx in (-1.3, 1.3) for dy in (2.4, 4.8) for dz in (-0.5, 1.7)]
    for eye, at in EYES[1:]:
        for name, points in [("Arma%d" % i, loja["Arma%d" % i]) for i in range(1, 7)] + [("rosto", face)]:
            seen = [_screen(eye, at, p) for p in points]
            (x0, x1), (y0, y1) = ((min(p[k] for p in seen) - 0.01, max(p[k] for p in seen) + 0.01) for k in range(2))
            for label in ("Alca", "PegaMao", "Lampadas"):
                over = [s for s in (_screen(eye, at, p) for p in loja[label]) if s and x0 < s[0] < x1 and y0 < s[1] < y1]
                assert over == [], (name, label, eye, over[:3])
