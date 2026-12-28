"""As lixeiras e os carros parados no tamanho do boneco (builder/carros.py e props.bin_; o dono: "a lixeira e os carros ... estão muito
pequenos"): uma pessoa cabe escondida na lixeira, o teto do carro chega na cabeça, e nada deles entra em muro, poste, calçada ou porta."""
import collections
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import carros  # noqa: E402
import common  # noqa: E402
import decor  # noqa: E402
import estica  # noqa: E402
import hideouts  # noqa: E402
import props  # noqa: E402
import small_shops  # noqa: E402
import world  # noqa: E402
from rbxlx import Inst  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BODY = 5.3  # a altura do boneco (R15), em studs
CARS = ("CarroHatch", "CarroSeda", "CarroPicape")
# os carros do mapa, de antes de crescer: (modelo, x, z) na planta da rua estreita, levados para a da rua larga (builder/estica.py)
PARKED = sorted((name, round(estica.X(x)), round(estica.Z(z))) for name, x, z in [
          ("CarroHatch", 61, 28), ("CarroHatch", 114, -69), ("CarroHatch", 1001, -74), ("CarroPicape", 87, -28), ("CarroPicape", 114, 69),
          ("CarroPicape", 512, 39), ("CarroPicape", 891, 65), ("CarroSeda", 198, -57), ("CarroSeda", 942, -101), ("CarroVelho", 624, -44)])
# o carro velho do Deserto cedeu a vaga à loja de fósseis (28/12): anda para a areia vazia do lado dela (o slide do small_shops), inteiro como era
AWAY = {("CarroVelho", 744): small_shops.SHOPS["Fosseis"]["slide"]["ParkedCar"]}
PARKED = sorted((name, round(x + AWAY.get((name, x), 0)), z) for name, x, z in PARKED)
LEFT = ("CarroPicape", round(estica.X(512)), round(estica.Z(39)))  # e o que não coube no tamanho novo (entre as bombas do posto)
BINS = 15 + 4  # as lixeiras da rua, todas esconderijo: as das zonas 2 a 5 e as 4 do Centro Financeiro


def _walk(inst, path=()):
    yield inst, path
    for c in inst.children:
        yield from _walk(c, path + (inst.name,))


def _pos(p):
    return p.props["CFrame"].p


def _size(p):
    s = p.props["Size"]
    return s.x, s.y, s.z


def _models(inst, *names):
    return [m for m, _ in _walk(inst) if m.cls == "Model" and m.attributes.get("Model3D") in names]


def _child(m, name):
    return next(c for c in m.children if c.name == name)


def _stats():
    with open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _high(row):
    return row["max"][1]


@pytest.fixture(scope="module")
def lugar():
    """O mapa inteiro, a lista do carros.grow e o que ele recebeu."""
    seen, grow = {}, carros.grow
    try:
        carros.grow = lambda roots: seen.setdefault("done", grow(seen.setdefault("roots", roots)))
        common.reset()
        roots = world.build_world({**build.read_asset_ids()})
        seen["anchors"] = list(common.ANCHORS)
    finally:
        carros.grow = grow
    return Inst("Folder", "Tudo", children=roots), seen


# ------------------------------------------------------------------ o tamanho

def test_sizes_match_the_player():
    """A lixeira do esconderijo vai até o peito e cabe uma pessoa agachada; a comum, até a cintura; o teto do carro, na cabeça."""
    rows = _stats()
    hide, usual = rows["LixeiraEsconde"], rows["Lixeira"]
    assert 0.65 * BODY < _high(hide) * props.BIN_HIDE < 0.8 * BODY
    assert (hide["max"][0] - hide["min"][0]) * props.BIN_HIDE > 2.6, "mais larga que os ombros do boneco (2 studs)"
    assert 0.45 * BODY < _high(usual) * props.BIN_SCALE < 0.65 * BODY
    for name in CARS:
        assert 0.85 * BODY < _high(rows[name]) * carros.SCALE < 1.1 * BODY, name
    assert _high(rows["CarroVelho"]) <= max(_high(rows[n]) for n in CARS) <= carros.HEIGHT


# ------------------------------------------------------------------ as lixeiras

def test_every_bin_grew_and_stays_on_the_sidewalk(lugar):
    """Toda lixeira da rua cresceu (a do esconderijo 2,2, a comum 1,7), com a colisão junto, inteira em cima da calçada, entre o meio-fio e a
    pista dos pedestres, e longe das portas. (A do Banco é móvel da sala dos fundos, dentro do prédio.)"""
    tudo, _ = lugar
    rows, count = _stats(), collections.Counter()
    shops = next(c for c in tudo.children if c.name == "Shops")
    doors = world._door_reaches(shops)
    assert doors
    indoor = [m for root in tudo.children if root.name == "BigHeists" for m in _models(root, "Lixeira", "LixeiraEsconde")]
    assert all(abs(_pos(_child(m, "Anchor"))[2]) > world.WALK1 for m in indoor), "lixeira de dentro de prédio na rua"
    for m in _models(tudo, "Lixeira", "LixeiraEsconde"):
        if any(m is i for i in indoor):
            continue
        name = m.attributes["Model3D"]
        s = m.attributes["Model3DScale"]
        assert s == {"Lixeira": props.BIN_SCALE, "LixeiraEsconde": props.BIN_HIDE}[name]
        x, y, z = _pos(_child(m, "Anchor"))
        hit = _child(m, "Hitbox")
        high, r = _size(hit)[0], _size(hit)[2] / 2  # um cilindro em pé: o eixo dele é o X
        wide = max(rows[name]["max"][0], -rows[name]["min"][0]) * s
        assert y == pytest.approx(decor.SIDEWALK) and abs(wide - r) < 0.15 and high == pytest.approx(1.7 * s)
        assert abs(z) - wide >= world.WALK0 - 1e-6 and abs(z) + wide <= world.WALK1 + 1e-6, "não entra na rua, no gramado nem na parede"
        assert abs(z) + r <= world.LANE_Z - world.WALK["body"] - world.WALK["slack"], "não entra na pista dos pedestres"
        for (dx, dz), reach in doors:
            assert math.hypot(dx - x, dz - z) > reach + r + 2 * world.WALK["body"], (name, x)
        count[name] += 1
    assert count["LixeiraEsconde"] == BINS and sum(count.values()) == BINS, count


def test_the_way_out_of_the_bin_is_clear(lugar):
    """Quem sai do esconderijo aparece a RING studs do meio: o corpo (raio 1) não nasce dentro da lixeira nova. E o E alcança quem está
    na frente dela: a peça do E fica na altura do peito, no meio da lixeira."""
    tudo, _ = lugar
    with open(os.path.join(AVENIDA, "src", "ServerScriptService", "Game", "Escape.luau"), encoding="utf-8") as f:
        ring = float(re.search(r"local RING = ([\d.]+)", f.read()).group(1))
    radius = max(_size(_child(m, "Hitbox"))[2] / 2 for m in _models(tudo, "LixeiraEsconde"))
    assert radius + 1.0 < ring < radius + 1.0 + 2.0
    spots = [_pos(p) for p, path in _walk(tudo) if path and path[-1] == "Hideouts" and p.attributes.get("Kind") == "Lixeira"]
    bins = [(_pos(_child(m, "Anchor")), m) for m in _models(tudo, "LixeiraEsconde")]
    assert len(spots) == len(bins) == BINS
    for x, y, z in spots:
        ((ax, ay, az), _), = [b for b in bins if math.hypot(b[0][0] - x, b[0][2] - z) < 0.01]
        assert ay + 1.0 < y < ay + 2.5
    assert hideouts.REACH >= ring + 2.0, "quem saiu consegue entrar de novo sem andar"


# ------------------------------------------------------------------ os carros

def test_every_car_grew_or_left(lugar):
    """Os dez carros de antes: nove no tamanho novo, no mesmo lugar (até 6 studs; os das mansões, atravessados na frente da porta), com o
    mesmo modelo e a mesma cor; o do posto não cabe entre as bombas e saiu."""
    tudo, seen = lugar
    done = seen["done"]
    assert sorted((name, round(x), round(z)) for name, (x, z, _), _ in done) == PARKED
    assert [(name, round(x), round(z)) for name, (x, z, _), now in done if now is None] == [LEFT]
    cars = [m for m in _models(tudo, *CARS, "CarroVelho") if m.name == "ParkedCar"]
    assert len(cars) == 9
    for name, (x, z, ry), now in done:
        if now:
            assert math.hypot(now[0] - x, now[1] - z) <= 6 and round(now[2] - ry) % 180 in (0, 90)
            (car,) = [m for m in cars if _pos(_child(m, "Anchor"))[::2] == pytest.approx(now[:2])]
            assert car.attributes["Model3D"] == name and car.attributes["Model3DScale"] == carros.SCALE
            assert ("Color_Body" in car.attributes) == (name != "CarroVelho")
            hit = _size(_child(car, "Hitbox"))
            assert hit == pytest.approx((4.4 * carros.SCALE, 1.6 * carros.SCALE, 8.6 * carros.SCALE))
    # o registro das âncoras acompanha (a conta das vistas e os testes do mapa leem dele)
    listed = sorted((n, round(p[0], 3), round(p[2], 3), s) for n, p, _, s in seen["anchors"] if n in (*CARS, "CarroVelho"))
    assert listed == sorted((n, round(now[0], 3), round(now[1], 3), carros.SCALE) for n, _, now in done if now)


def test_no_car_touches_anything(lugar):
    """Nenhum carro encosta em muro, poste, bomba, árvore, calçada, pista ou ruazinha, nem em outro carro (CLEAR de folga)."""
    _, seen = lugar
    roots = seen["roots"]
    cars = [car for root in roots for _, car in carros._parked(root)]
    assert len(cars) == 9
    for car in cars:
        spec = car.spec
        assert carros.free(carros._shapes(roots, car), spec["x"], spec["z"], spec["ry"], spec["y0"]), (spec["model"], spec["x"], spec["z"])
        w, d = (c * carros.SCALE / 2 for c in props.CAR_DRAWN)
        turn = math.radians(spec["ry"])
        assert abs(spec["z"]) - w * abs(math.sin(turn)) - d * abs(math.cos(turn)) > world.WALK1, "fora da calçada"


def test_growing_moves_nothing_else(monkeypatch, lugar):
    """Os carros crescem depois de tudo pronto: o resto do mapa fica igual, e o sorteio também."""
    def dump(roots):
        return collections.Counter((path + (p.name,), tuple(round(v, 4) for v in _pos(p)), _size(p)) for root in roots for p, path in _walk(root)
                                   if "CFrame" in p.props and "Size" in p.props and "ParkedCar" not in path)

    monkeypatch.setattr(carros, "grow", lambda roots: [])
    common.reset()
    before = dump(world.build_world({**build.read_asset_ids()}))
    after = dump(lugar[0].children)
    assert before == after


def test_free_sees_walls_and_tree_tops():
    """A conta do lugar: a parede encostada não deixa, a de longe deixa; a copa redonda no alto deixa, a baixa não; e a calçada nunca."""
    w, d = (c * carros.SCALE / 2 for c in props.CAR_DRAWN)
    wall = lambda gap: [("Wall", ("box", (w + gap + 0.5, 0.0), ((1.0, 0.0), (0.0, 1.0)), (0.5, 4.0), 0.0, 8.0), 4.1)]  # noqa: E731
    assert not carros.free(wall(0.0), 0, 0, 0, 0) and carros.free(wall(carros.CLEAR + 0.05), 0, 0, 0, 0)
    assert not carros.free(wall(carros.CLEAR + 0.05), 0, 0, 90, 0), "atravessado, bate"
    ball = lambda y: [("Leaves", ("circle", (0.0, 0.0), 3.0, y - 3.0, y + 3.0), 3.0)]  # noqa: E731
    top = carros.HEIGHT * carros.SCALE
    assert carros.free(ball(top + 3.2), 0, 0, 0, 0) and not carros.free(ball(top), 0, 0, 0, 0)
    floor = [("Sidewalk", ("box", (0.0, d + 1.0), ((1.0, 0.0), (0.0, 1.0)), (9.0, 1.5), -0.15, 0.3), 9.2)]
    assert not carros.free(floor, 0, 0, 0, 0)
