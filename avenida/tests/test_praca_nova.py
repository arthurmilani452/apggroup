"""A praça nova (25/12, pedido do dono: "tirar uns arbusto e aquelas flores que ficam poluindo ali" e "a praça faz bem mais feita também"):
os três modelos do art/blender/PracaNova.py (o piso, o banco em arco e o caminho de pedra), as medidas deles no builder/plaza.py, o lugar de
cada um no mapa e o gramado limpo em volta (builder/world.py CLEAN). A vaga do Ferro-Velho, do lado de fora da praça, e os painéis do ranking livres
("o ferro velho tinha que ir mais pra tras, ta tampando os rankings"). O que colide na praça fica no test_praca.py."""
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
import ranking  # noqa: E402
import swap  # noqa: E402
import world  # noqa: E402
from acabamento import SPAWN_AT  # noqa: E402
from test_blender_models import rows  # noqa: E402
from test_builder import _attrs, _box, _flag, _kids, _name, _parts, _pos, _prop, _segment_hits_obb, _size, _walk, _workspace  # noqa: E402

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
    assert floor["max"][0] == pytest.approx(r, abs=0.1) and floor["max"][2] == pytest.approx(r, abs=0.1) and floor["min"][0] == pytest.approx(-r, abs=0.1)
    assert floor["min"][2] == pytest.approx(plaza.VAGA["back"], abs=0.05), "só a vaga do Ferro-Velho passa do círculo"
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


def test_the_bus_is_parked_on_its_own_bay(ws):
    """A vaga cabe o ônibus inteiro, começa onde o meio-fio da praça abre, tem o chão na altura da beira da praça e não deixa buraco de grama entre as
    duas. Quem compra no balcão pisa nela ou na praça, e nos dois lugares o jogo diz que a pessoa está na praça (Config.Map.ShopBay)."""
    V, P = plaza.VAGA, plaza.PISO
    r, (x0, x1), (a0, a1), wall = P["curb"][1], V["x"], V["opens"], V["curb"]
    assert a0 % P["stone"] == a1 % P["stone"] == 0, "a abertura é de pedras inteiras"
    assert all(not a0 - half < a < a1 + half for a, half in P["exits"].items() if a) and a1 <= 360 - P["exits"][0], "e não encosta em outra saída"
    assert V["curb_top"] - V["top"] <= 0.2
    left, front = (MAP["PlazaRadius"] * f(math.radians(a)) for f, a in ((math.cos, a0), (math.sin, a1)))
    bus, (jx, jz) = rows()["OnibusSucata"], plaza.JUNK["at"]
    assert x0 + wall < jx + bus["min"][0] and jx + bus["max"][0] < x1 - wall / 2 and V["back"] + wall < jz + bus["min"][2]
    assert math.hypot(jx + bus["min"][0], jz + bus["max"][2]) > r, "nenhum pedaço dele em cima do meio-fio"
    # o lado direito vai do canto da dobra até a ponta da abertura por fora do painel do ranking, sem encostar no pé dele
    board, (bx, bz) = rows()["PainelRanking"], ranking.BOARDS[0][-2:]
    x_at = r * math.cos(math.radians(a1)) + (V["x"][1] - r * math.cos(math.radians(a1))) * (r * math.sin(math.radians(a1)) - (bz - 7.0 * ranking.SCALE)) / (r * math.sin(math.radians(a1)) - V["bend"])
    assert x_at + 0.5 < bx + board["min"][2] * ranking.SCALE, x_at
    slab, = [p for p in _parts(_kids(ws)["Map"]) if _name(p) == "PlazaBay"]
    (cx, cy, cz), (sx, sy, sz) = _pos(slab), _size(slab)
    assert _flag(slab, "CanCollide") and cy + sy / 2 == pytest.approx(P["levels"][0])
    assert (cx - sx / 2, cx + sx / 2, cz - sz / 2, cz + sz / 2) == pytest.approx((left, x1, V["back"], front), abs=0.01)
    bay = [float(v) for v in re.search(r"\bShopBay = \{ ([^}]*) \}", MODEL_RULES).group(1).split(",")]
    assert bay == pytest.approx([left, x1, V["back"], front], abs=0.05), "o Config.Map.ShopBay é a laje da vaga"
    for x in range(-9, 10):
        for z in range(0, 14):
            px, pz = jx + x, jz + 3.0 + z  # onde se fica para comprar no balcão ou entrar pela porta
            floor = math.hypot(px, pz) <= MAP["PlazaRadius"] or (left <= px <= x1 and V["back"] <= pz <= front)
            safe = math.hypot(px, pz) <= MAP["PlazaRadius"] or (bay[0] <= px <= bay[1] and bay[2] <= pz <= bay[3])
            assert floor and safe, (px, pz)


GRID = [k / 3 - 1 for k in range(7)]


def test_nothing_hides_the_two_ranking_boards(ws):
    """O pedido do dono: o Ferro-Velho não fica na frente dos painéis do ranking. De onde se nasce e no caminho de cada base até a avenida, com a câmera do
    jogo atrás do boneco (11,9 studs, 8,6 de altura), nenhum pedaço dele cobre nenhum ponto dos dois painéis (a base de 270 graus chega por trás dele: a
    conta começa quando a pessoa pisa na praça). Nem parado em qualquer ponto da praça, olhando para o painel. Os postes também saíram da frente: de onde
    se nasce, nenhum."""
    mp = _kids(ws)["Map"]
    shop = [_box(p) for p in _parts(mp["JunkShop"] if isinstance(mp, dict) else _kids(mp)["JunkShop"])]
    lamps = [_box(p) for m in _walk(_kids(mp)["PlazaDecor"]) if m.get("class") == "Model" and _name(m) == "GardenLamp" for p in _parts(m)]
    assert len(shop) > 20 and len(lamps) >= 9 * 4
    boards = {}
    for board in _kids(_kids(mp)["Ranking"]).values():
        screen = _kids(board)["Screen"] if "Screen" in _kids(board) else next(p for p in _walk(board) if _name(p) == "Screen")
        at, axes, size = _box(screen)
        boards[_name(board)] = [tuple(at[k] + u * axes[0][k] * size[0] + v * axes[1][k] * size[1] - 0.05 * (k == 0) for k in range(3)) for u in GRID for v in GRID]
    assert set(boards) == {"Board_Now", "Board_Week"}

    def covered(eye, points, things):
        return sum(any(_segment_hits_obb(eye, p, *b) for b in things) for p in points) / len(points)
    born = (SPAWN_AT[0], 8.6, SPAWN_AT[1] + 11.9)
    for name, points in boards.items():
        assert covered(born, points, shop + lamps) == 0, name
    for base in BASES:
        a = math.radians(base)
        side = 1 if base <= 180 else -1
        way = [(r * math.cos(a), r * math.sin(a)) for r in (75, 45)] + ([(-9, 14 * side), (6, 14.5 * side)] if 120 < base < 240 else []) + [(32, 5 * side)]
        for leg, ((x1, z1), (x2, z2)) in enumerate(zip(way, way[1:])):
            far = math.hypot(x2 - x1, z2 - z1)
            dx, dz = (x2 - x1) / far, (z2 - z1) / far
            for k in range(0, int(far), 3):
                x, z = x1 + dx * k, z1 + dz * k
                if base == 270 and math.hypot(x, z) > 45:
                    continue
                eye = (x - dx * 11.9, 8.6, z - dz * 11.9)
                for name, points in boards.items():
                    assert covered(eye, points, shop) == 0, (name, base, leg, (round(x), round(z)))
    for x in range(-42, 31, 8):
        for z in range(-42, 43, 7):
            if 11 < math.hypot(x, z) < 44:
                for name, points in boards.items():
                    tx, tz = points[24][0] - x, points[24][2] - z
                    far = math.hypot(tx, tz)
                    assert covered((x - tx / far * 11.9, 8.6, z - tz / far * 11.9), points, shop) == 0, (name, x, z)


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
    bases = [_name(m) for m in _kids(_kids(ws)["Map"])["BasesDecor"].findall("Item")]
    assert "GardenLamp" not in bases, "os postes do caminho das bases saíram (dono, 29/12)"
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
