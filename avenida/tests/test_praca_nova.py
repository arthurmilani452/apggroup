"""A praça nova (25/12, pedido do dono: "tirar uns arbusto e aquelas flores que ficam poluindo ali" e "a praça faz bem mais feita também"):
os três modelos do art/blender/PracaNova.py (o piso, o banco em arco e o caminho de pedra), as medidas deles no builder/plaza.py, o lugar de
cada um no mapa e o gramado limpo em volta (builder/world.py CLEAN). O que colide na praça fica no test_praca.py."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import common  # noqa: E402
import decor  # noqa: E402
import plaza  # noqa: E402
import swap  # noqa: E402
import world  # noqa: E402
from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _flag, _kids, _name, _parts, _pos, _prop, _size, _walk, _workspace  # noqa: E402

MAP = common.MAP
BASES = (90, 120, 150, 180, 210, 240, 270)
TABLES = {"PisoPraca": plaza.PISO, "BancoPraca": plaza.BANCO, "CaminhoPraca": plaza.CAMINHO}
MODEL_RULES = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()


@pytest.fixture(scope="module")
def ws(tmp_path_factory):
    return _workspace(tmp_path_factory.mktemp("praca_nova"))


def _models(ws, name):
    return [m for m in _walk(ws) if m.get("class") == "Model" and _attrs(m).get("Model3D") == name]


def _turn(item, x, z):
    """O ponto (x, z) do modelo, no mundo, pela âncora dele (um giro só, em Y)."""
    cf = _prop(item, "CFrame")
    px, _, pz = _pos(item)
    r = {k: float(cf.find(k).text) for k in ("R00", "R02", "R20", "R22")}
    return px + r["R00"] * x + r["R02"] * z, pz + r["R20"] * x + r["R22"] * z


def test_the_three_models_are_light_and_in_the_tables_size():
    """Leves (o piso inteiro da praça pesa menos que os canteiros e as plantas que saíram) e do tamanho das tabelas, com o pivô no pé."""
    stats = rows()
    for name, table in TABLES.items():
        row = stats[name]
        assert row["pivot"] is True and row["limit"] == table["tris"], name
        assert row["triangles"] <= table["tris"], f"{name}: {row['triangles']}"
        assert re.search(rf"\b{name} = \d+", MODEL_RULES), f"{name}: falta a linha em Config.Models"
    floor, bench, path = (stats[n] for n in TABLES)
    r = plaza.PISO["curb"][1]
    assert floor["max"][0] == pytest.approx(r, abs=0.1) and floor["min"][2] == pytest.approx(-r, abs=0.1)
    assert r == pytest.approx(MAP["PlazaRadius"], abs=0.15), "o piso acaba onde a praça acaba"
    assert bench["max"][1] == pytest.approx(plaza.BANCO["back"], abs=0.5) and bench["min"][1] > -0.15
    assert bench["size"][0] <= plaza.BANCO["box"][0] + 1.0, "a caixa que segura a pessoa tem a largura do banco (meio stud de cada lado)"
    assert path["size"][2] == pytest.approx(plaza.CAMINHO["length"], abs=0.05)
    assert path["max"][0] == pytest.approx(plaza.CAMINHO["curb"][1], abs=0.02) and path["max"][1] == pytest.approx(plaza.CAMINHO["curb_top"], abs=0.02)


def test_nothing_on_the_floor_floats_or_trips():
    """O desenho fica colado no que se pisa: nada do piso passa de um dedo (0,06) do cilindro de baixo dele, e o meio-fio é um degrau que se sobe andando."""
    P = plaza.PISO
    top = rows()["PisoPraca"]["max"][1]
    assert top <= P["levels"][-1] + 0.06
    assert list(P["levels"]) == sorted(P["levels"]) and P["curb_top"] - P["levels"][0] <= 0.2
    assert plaza.CAMINHO["curb_top"] - plaza.CAMINHO["top"] <= 0.2
    # a ordem de fora para dentro: meio-fio, linha de barro, calçadão, rosa dos ventos e o anel do chafariz, sem um em cima do outro
    assert P["curb"][1] > P["curb"][0] > P["walk"][1] > P["walk"][0] > P["star"][1] >= P["long"] > P["short"] > P["valley"] > P["star"][0]


def test_the_curb_opens_for_every_way_out():
    """Na boca da avenida e na de cada base o meio-fio é rente: a abertura é mais larga que o caminho."""
    P = plaza.PISO
    assert set(P["exits"]) == {0, *BASES} == {0, *(a % 360 for a in MAP["PlotAngles"])}
    for a, half in P["exits"].items():
        stones = [k * P["stone"] + P["stone"] / 2 for k in range(round(360 / P["stone"]))]
        open_ = [s for s in stones if abs((s - a + 180) % 360 - 180) < half]
        wide = len(open_) * P["stone"] / 2
        need = plaza.CAMINHO["curb"][1] if a else 20.0
        assert P["curb"][0] * math.sin(math.radians(wide)) >= need, a


def test_the_floor_the_benches_and_the_paths_are_on_the_map(ws):
    floor = _models(ws, "PisoPraca")
    assert len(floor) == 1 and _pos(_kids(floor[0])["Anchor"]) == (0, 0, 0)
    paths = _models(ws, "CaminhoPraca")
    at = []
    for m in paths:
        anchor = _kids(m)["Anchor"]
        x, y, z = _pos(anchor)
        assert y == 0
        near, far = _turn(anchor, 0, plaza.CAMINHO["length"] / 2), _turn(anchor, 0, -plaza.CAMINHO["length"] / 2)
        assert math.hypot(*near) == pytest.approx(MAP["PlazaRadius"], abs=0.01), "o +Z do modelo é a ponta da praça"
        assert math.hypot(*far) == pytest.approx(MAP["PlotRadius"] - MAP["PlotDepth"] / 2, abs=0.01), "e a outra é o portão da base"
        at.append(round(math.degrees(math.atan2(z, x))) % 360)
        # o que segura a pessoa é o de sempre: a pedra (8 de largura) e as duas bordas
        solid = [p for p in _parts(m) if _flag(p, "CanCollide")]
        assert [_name(p) for p in solid] == ["Hitbox"] * 3
        assert sorted(tuple(round(c, 2) for c in _size(p)) for p in solid) == [(0.6, 0.38, 79.8), (0.6, 0.38, 79.8), (8, 0.3, 80)]
        assert max(_pos(p)[1] + _size(p)[1] / 2 for p in solid) == pytest.approx(plaza.CAMINHO["curb_top"], abs=0.01)
    assert sorted(at) == list(BASES)
    # nenhum banco na boca de um caminho, nem encostado num poste
    for m in _models(ws, "BancoPraca"):
        x, _, z = _pos(_kids(m)["Anchor"])
        a = math.degrees(math.atan2(z, x)) % 360
        gap = min(abs((a - b + 180) % 360 - 180) for b in (0, *BASES))
        assert plaza.BANCO["radius"] * math.sin(math.radians(gap)) >= plaza.CAMINHO["curb"][1] + plaza.BANCO["box"][0] / 2, a


def test_the_lawn_around_the_plaza_is_clean(ws):
    """Nem flor, nem tufo, nem arbusto, nem toco, nem pedra solta da praça até atrás das bases; as árvores e os postes ficam, e os jardins das casas
    da avenida (a zona 1, de X 45 em diante) são os de sempre."""
    deco = _kids(_kids(ws)["Map"])["PlazaDecor"]
    assert world.CLEAN["radius"] == MAP["PlotRadius"] + MAP["PlotDepth"] / 2 + 10
    near = []
    for m in deco.findall("Item"):
        if m.get("class") != "Model" or "Anchor" not in _kids(m):
            continue
        x, _, z = _pos(_kids(m)["Anchor"])
        if math.hypot(x, z) < world.CLEAN["radius"]:
            near.append(_name(m))
    assert not set(near) & set(world.CLEAN["names"]), sorted(set(near) & set(world.CLEAN["names"]))
    assert near.count("GardenLamp") >= 9, "os postes ficam"
    whole = [m for m in _walk(_kids(ws)["Map"]) if m.get("class") == "Model" and "Anchor" in _kids(m)]
    around = [_name(m) for m in whole if math.hypot(*_pos(_kids(m)["Anchor"])[::2]) < world.CLEAN["radius"] + 60]
    assert around.count("Tree") >= 5, "as árvores ficam"
    # e para lá do raio o campo continua plantado
    assert sum(_name(m) in world.CLEAN["names"] for m in whole) >= 100


def test_the_little_lights_of_the_floor_turn_on_at_night():
    assert swap.NIGHT_BOARDS["PisoPraca"] == "Lampada"
    assert any(p.startswith("Lampada") for p in rows()["PisoPraca"]["parts"])


def test_forget_takes_the_piece_out_of_the_counts():
    """O que sai do mapa depois do sorteio sai também das contas do build (caixas, âncoras e pedaços do gramado)."""
    boxes, anchors, pieces = list(common.BOXES), list(common.ANCHORS), list(world.lawn.PIECES)
    try:
        del common.BOXES[:], common.ANCHORS[:], world.lawn.PIECES[:]
        folder = common.Inst("Folder", "F")
        decor.D(folder, "A", 0, 0, 0, 1, 1, 1, (1, 2, 3))
        decor.D(folder, "B", 5, 0, 0, 1, 1, 1, (1, 2, 3))
        decor.D(folder, "C", 9, 0, 0, 1, 1, 1, (1, 2, 3))
        world.lawn.PIECES[:] = [(0, 2), (2, 3)]
        world.forget(folder.children[1])
        assert [b[0] for b in common.BOXES] == ["A", "C"] and world.lawn.PIECES == [(0, 1), (1, 2)]
    finally:
        common.BOXES[:], common.ANCHORS[:], world.lawn.PIECES[:] = boxes, anchors, pieces
