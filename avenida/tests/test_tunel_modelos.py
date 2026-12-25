"""Os modelos do túnel da casa (art/blender/Tunel.py): as medidas que o alçapão, a obra e a viagem usam (as juntas saem das caixas dos rótulos, como no
Shared/TunnelPose), as duas faces de escrever, o trecho que emenda no outro, os tetos de triângulos, nada de verso aparecendo e o ícone."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import box, build, check_icon, check_script, check_solid, check_stats, labels, largest, near, points  # noqa: E402
from test_blender_models import rows  # noqa: E402

# nome: (script, teto de triângulos, máximo de peças sem a Pivot)
MODELS = {"Alcapao": ("Tunel", 3000, 38), "DoutorTatu": ("Tunel", 4000, 58), "Carrinho": ("Tunel", 1500, 20), "CarrinhoOuro": ("Tunel", 1500, 20),
          "TunelTrecho": ("Tunel", 2500, 31), "MapaLinhas": ("Tunel", 800, 7)}
DENTRO = {"TunelTrecho": (((-1.3, 0.6, -5.5), (2.0, 4.0, 5.5)),)}  # o ar livre do pedaço de túnel, que só existe por dentro
CARROS = ("Carrinho", "CarrinhoOuro")


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_script_builds_what_models_json_says():
    check_script("Tunel", MODELS)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    check_solid(name, build(name, MODELS), DENTRO.get(name))


def test_icon():
    check_icon("tunel")


def test_hatch():
    """4,4 x 4,4 no chão; a tampa fechada em cima da boca, que gira em -Z e aberta 90 graus fica na frente da placa; a escada some para baixo."""
    assert labels("Alcapao") == {"Moldura", "Tampa", "Escada", "Lanterna", "Placa"}
    m = build("Alcapao", MODELS)
    logs = [p for p in points(m, "Moldura") if p.y < 0.6 and p.z > -2.24 and p.x > -2.3]  # sem o pé do lampião, que fica atrás
    lo, hi = box(logs)
    assert near((lo[0], lo[2], hi[0], hi[2]), (-2.2, -2.2, 2.2, 2.2), 0.06), (lo, hi)
    # o Doutor Tatu espera em cima dela: a tampa é reta e fica em 0,68 (o LIDTOP do TunnelPose)
    assert abs(max(p.y for p in points(m, "Tampa") if abs(p.x - 1.2) < 0.5 and abs(p.z - 0.35) < 0.7) - 0.69) <= 0.03
    lid = box(points(m, "Tampa"))
    assert 0.4 <= lid[0][1] <= 0.5 and lid[1][1] <= 1.1 and near((lid[0][0], lid[1][0]), (-2, 2), 0.1) and -2.3 <= lid[0][2] and lid[1][2] <= 2.25, lid
    axis = rows()["Alcapao"]["spin_axes"]["Tampa"]
    # a dobradiça que o TunnelPose mede na caixa da tampa cai na do modelo
    assert axis["axis"] == [1, 0, 0] and near(axis["point"], (0, lid[0][1] + 0.1, lid[0][2] + 0.12), 0.08), axis
    x, y, z = axis["point"]
    opened = [(p.x, y + (p.z - z), z - (p.y - y)) for p in points(m, "Tampa")]  # -90 graus em X
    sign = box(points(m, "Placa"))
    assert min(p[2] for p in opened if p[1] > 1) > sign[1][2] - 0.75 and max(p[1] for p in opened) > 3.5
    steps = box(points(m, "Escada"))
    assert steps[0][1] >= -0.15 and 1.4 <= steps[1][1] <= 1.7 and steps[0][0] > 1.05 and steps[1][0] < 1.7 and -0.7 <= steps[0][2] and steps[1][2] <= 0.7, steps
    assert rows()["Alcapao"]["slide_axes"]["Escada"]["direction"] == [0, 1, 0]
    lamp = box(points(m, "Lanterna"))
    assert lamp[1][0] < -2 and lamp[0][1] > 2 and near(rows()["Alcapao"]["spin_axes"]["Lanterna"]["point"], ((lamp[0][0] + lamp[1][0]) / 2, lamp[1][1], (lamp[0][2] + lamp[1][2]) / 2), 0.1), lamp


def test_hatch_boards():
    """As duas faces lisas: a da placa, 3 de altura, virada para +Z, e a de baixo da tampa. Nada fica na frente do que está escrito, e as contas do
    TunnelPose.Boards (feitas com a caixa do rótulo) caem dentro das duas."""
    pytest.importorskip("bpy")
    import Tunel

    m = build("Alcapao", MODELS)
    (px, py, pz), (w, h) = Tunel.PLACA_T
    face = largest(m, "Placa")
    c = face.calc_center_median()
    lo, hi = box(points(m, "Placa"))
    assert 2.9 <= hi[1] <= 3.1 and lo[1] >= -0.05 and hi[2] - pz <= 0.05, (lo, hi)
    tall = (hi[1] - lo[1]) * 0.56
    middle = hi[1] - tall / 2 - 0.12
    assert abs(tall - h) <= 0.1 and abs(middle - py) <= 0.06 and abs((hi[0] - lo[0]) * 0.94 - w) <= 0.1, (tall, middle)
    yellow = [f for g in m.groups.values() if g["label"] == "Placa" for f in g["bm"].faces if f.normal.z > 0.999 and abs(f.calc_center_median().z - pz) < 0.02]
    assert yellow and max(f.calc_area() for f in yellow) >= 0.93 * w * h and abs(c.x - px) < 0.02 and abs(c.y - py) < 0.1, tuple(c)
    (tx, ty, tz), (w, h) = Tunel.TAMPA_B
    under = min((f for g in m.groups.values() if g["label"] == "Tampa" for f in g["bm"].faces if f.normal.y < -0.999), key=lambda f: (round(f.calc_center_median().y, 3), -f.calc_area()))
    assert under.calc_area() >= 0.95 * w * h and near(under.calc_center_median(), (tx, ty - 0.012, tz), 0.03), tuple(under.calc_center_median())


def test_doctor():
    """2,6 de altura, a frente para -Z; as juntas que o TunnelPose mede nas caixas dos rótulos caem no ombro, no pescoço e na raiz do rabo; a pá na direita."""
    pytest.importorskip("bpy")
    import Tunel

    want = {"Corpo", "Cabeca", "Capacete", "Oculos", "BracoE", "BracoD", "Pa", "Rabo"}
    assert labels("DoutorTatu") == want == set(Tunel.JUNTAS_T)
    m, axes = build("DoutorTatu", MODELS), rows()["DoutorTatu"]["spin_axes"]
    boxes = {label: box(points(m, label)) for label in want}
    lo, hi = box(points(m))
    assert 2.5 <= hi[1] <= 2.75 and lo[1] >= -0.02 and lo[2] < -1 and near((lo[0], hi[0]), (-1.05, 1.13), 0.12), (lo, hi)
    body, head = boxes["Corpo"], boxes["Cabeca"]
    assert near(axes["Cabeca"]["point"], (0, head[0][1] + 0.14, (body[0][2] + body[1][2]) / 2 - 0.08), 0.2), head
    for label, side in (("BracoE", -1), ("BracoD", 1)):
        low, high = boxes[label]
        inner = min(abs(low[0]), abs(high[0]))
        assert low[0] * side > 0 and high[0] * side > 0, label
        assert near(axes[label]["point"], (side * (inner + 0.14), high[1] - 0.18, (low[2] + high[2]) / 2 + 0.1), 0.12), (label, low, high)
    tail = boxes["Rabo"]
    assert near(axes["Rabo"]["point"], (0, (tail[0][1] + tail[1][1]) / 2, tail[0][2] + 0.1), 0.35) and tail[1][2] > 1, tail
    spade, hand = boxes["Pa"], boxes["BracoD"]
    assert spade[0][0] < 0.86 < spade[1][0] and spade[0][1] <= 0.02 and spade[1][1] >= 1.9 and hand[0][2] < -0.36 < hand[1][2], spade
    assert boxes["Capacete"][1][1] >= head[1][1] - 0.35 and boxes["Oculos"][0][2] < -0.6, "o capacete em cima e os óculos na frente"


@pytest.mark.parametrize("name", CARROS)
def test_carts(name):
    """3,6 de comprimento, a frente para -Z, as rodas em cima do trilho (a origem) e lugar para quem viaja se sentar."""
    assert labels(name) == {"Caixa", "RodaF", "RodaT"}
    m, axes = build(name, MODELS), rows()[name]["spin_axes"]
    lo, hi = box(points(m))
    assert 3.55 <= hi[2] - lo[2] <= 3.75 and abs(hi[0] + lo[0]) <= 0.02 and hi[0] <= 1.2, (lo, hi)
    for label, z in (("RodaF", -1), ("RodaT", 1)):
        assert axes[label]["axis"] == [1, 0, 0] and near(axes[label]["point"], (0, 0.4, z), 1e-6), label
        wheel = box(points(m, label))
        assert -0.1 <= wheel[0][1] <= 0 and near(((wheel[0][1] + wheel[1][1]) / 2, (wheel[0][2] + wheel[1][2]) / 2), (0.4, z), 0.02), wheel
        tread = [p for p in points(m, label) if abs(abs(p.x) - 1) < 0.1 and p.y < 0.4]
        assert abs(min(p.y for p in tread)) <= 0.02, "a banda de rodagem encosta no trilho"
    seat = [p for p in points(m) if abs(p.x) < 0.7 and -0.9 < p.z < 0.9 and p.y > 1.3]
    assert not seat, seat[:3]


def test_piece_joins_the_next_one():
    """12 em Z, 7 de largura e 6 de altura: as duas pontas são iguais, o vão é livre para o carrinho e o trilho fica debaixo das rodas."""
    pytest.importorskip("bpy")
    import Tunel

    assert labels("TunelTrecho") == {"Terra", "Trilho", "Lampiao"}
    m = build("TunelTrecho", MODELS)
    lo, hi = box(points(m, "Terra"))
    assert abs(lo[2] + 6) < 1e-4 and abs(hi[2] - 6) < 1e-4 and 7 <= hi[0] - lo[0] <= 7.7 and 5.9 <= hi[1] <= 6.4, (lo, hi)
    for label in ("Terra", "Trilho"):
        a, b = ({(round(p.x, 3), round(p.y, 3)) for p in points(m, label) if abs(p.z - z) < 1e-4} for z in (-6, 6))
        assert a == b and a, label
    rail = [p for p in points(m, "Trilho") if abs(abs(p.x) - Tunel.BITOLA) < 0.11]
    assert abs(max(p.y for p in rail) - Tunel.TRILHO) < 1e-4 and {round(p.z) for p in rail if p.y > 0.3} == {-6, 6}
    cart = box(points(build("CarrinhoOuro", MODELS)))
    way = [p for p in points(m, "Terra", "Lampiao") if cart[0][0] - 0.1 < p.x < cart[1][0] + 0.1 and Tunel.TRILHO < p.y < Tunel.TRILHO + 3.6]
    assert not way, way[:3]


def test_map_board():
    """A tábua de 4,6 x 2,6 com a folha lisa virada para +Z, inteira do lado de cá dos parafusos."""
    pytest.importorskip("bpy")
    import Tunel

    assert labels("MapaLinhas") == {"Tabua"}
    m = build("MapaLinhas", MODELS)
    lo, hi = box(points(m))
    assert near((hi[0] - lo[0], hi[1] - lo[1]), (4.6, 2.6), 0.05) and hi[2] <= 0.14, (lo, hi)
    sheet = largest(m, "Tabua")
    c = sheet.calc_center_median()
    assert sheet.normal.z > 0.999 and near(c, (0, 0, 0.094), 0.02) and sheet.calc_area() >= 0.85 * Tunel.MAPA[0] * Tunel.MAPA[1], tuple(c)
