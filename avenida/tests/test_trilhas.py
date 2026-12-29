"""As trilhas dos ladrões rivais (builder/trilhas.py, Map.Trilhas): nenhuma atravessa parede, balcão, poste nem carro parado; o pé acompanha o chão; a loja
termina do lado do caixa; o quintal, por onde ele pula, está livre; e os números do palco e do portão são os do mapa. A conta de colisão daqui é outra (ponto a
ponto, em volta do corpo), de propósito: a do gerador é a que se confere."""
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(AVENIDA, "builder"))

import bases  # noqa: E402
import build  # noqa: E402
import common  # noqa: E402
import small_shops  # noqa: E402
import trilhas  # noqa: E402
import world  # noqa: E402

CONFIG = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau")
PLOTS = len(world.MAP["PlotAngles"])
BODY = 0.95  # o corpo dele, com a folga da conta do gerador


@pytest.fixture(scope="module")
def roots():
    return world.build_world(build.read_asset_ids())


@pytest.fixture(scope="module")
def lines(roots):
    text = next(c for c in roots[0].children if c.name == "Trilhas").props["Value"]
    out = {}
    for line in text.split("\n"):
        name, body = line.split("=")
        assert name not in out
        out[name] = [tuple(float(v) for v in p.split(",")) for p in body.split(";")]
    return out


@pytest.fixture(scope="module")
def solids(roots):
    """(nome, x, z, eixo, meia largura, meio fundo ou raio) do que segura um corpo, em caixas de 16 studs."""
    table = {}

    def visit(inst, door):
        for c in inst.children:
            inside = door or c.name == "FrontDoor"
            if c.cls in ("Part", "WedgePart", "CornerWedgePart", "Seat", "TrussPart") and not inside:
                shape = world._walk_shape(c)
                if (c.props.get("CanCollide", True) or c.props.get("Transparency", 0.0) < 1) and shape[-1] > 0.6 and shape[-2] < 5.4:
                    x, z = shape[1]
                    reach = shape[2] if shape[0] == "circle" else math.hypot(*shape[3])
                    for i in range(int((x - reach - 2) // 16), int((x + reach + 2) // 16) + 1):
                        for j in range(int((z - reach - 2) // 16), int((z + reach + 2) // 16) + 1):
                            table.setdefault((i, j), []).append((c.name, shape))
            visit(c, inside)

    for root in roots:
        visit(root, False)
    return table


def _gap(shape, x, z):
    """Quanto falta do ponto até a peça, no chão (0 = dentro)."""
    cx, cz = shape[1]
    if shape[0] == "circle":
        return max(0.0, math.hypot(x - cx, z - cz) - shape[2])
    (ux, uz), (vx, vz) = shape[2]
    du = max(0.0, abs((x - cx) * ux + (z - cz) * uz) - shape[3][0])
    dv = max(0.0, abs((x - cx) * vx + (z - cz) * vz) - shape[3][1])
    return math.hypot(du, dv)


def _steps(points, step=0.5):
    for a, b in zip(points, points[1:]):
        n = max(1, math.ceil(math.dist(a, b) / step))
        for k in range(n):
            yield tuple(p + (q - p) * k / n for p, q in zip(a, b))
    yield points[-1]


def _hits(solids, points, body=BODY):
    out = {}
    for x, _, z in _steps(points):
        for name, shape in solids.get((int(x // 16), int(z // 16)), ()):
            if _gap(shape, x, z) < body:
                out.setdefault(name, (round(x, 1), round(z, 1)))
    return out


def test_every_path_is_there(lines):
    homes = {f"Casa{k}" for k in range(1, PLOTS + 1)} | {f"Casa{j}_{k}" for j in range(1, PLOTS + 1) for k in range(1, PLOTS + 1) if k != j}
    shops = {f"Loja_{sid}" for sid in (*common.SHOPS, *small_shops.SHOPS)}  # toda loja do mapa, as novas também
    assert len(shops) == 16
    assert set(lines) == homes | shops | {"Bueiro"}
    assert len(trilhas.text(lines)) < 8000, "um texto pequeno: vai para a tela de todo mundo"


def test_nobody_walks_through_anything(lines, solids):
    bad = {name: hit for name, points in lines.items() if (hit := _hits(solids, points))}
    assert not bad


def test_the_wide_stretches_have_room_for_the_sway(lines, solids):
    """O vaivém de quem corre (Config.Rivals.Way.Sway) só existe nos trechos de mais de 60 studs, longe das pontas."""
    sway = float(re.search(r"Way = \{.*?Sway = ([\d.]+)", open(CONFIG, encoding="utf-8").read()).group(1))
    assert trilhas.BODY + sway <= trilhas.WIDE + 0.001
    for name, points in lines.items():
        for a, b in zip(points, points[1:]):
            run = math.dist(a, b)
            if run > 60:
                inner = [tuple(p + (q - p) * t for p, q in zip(a, b)) for t in (14 / run, 1 - 14 / run)]
                assert not _hits(solids, inner, BODY + sway), name


def test_the_feet_follow_the_floor(lines, roots):
    """O pé acompanha o chão; uma tampa de bueiro ou uma faixa mais alta no meio do caminho (até 0,5 stud) ele só atropela, e é pouca coisa."""
    ground = trilhas.Ground(roots)
    for name, points in lines.items():
        off = [y - ground.height(x, z) for x, y, z in _steps(points, 1.0)]
        assert -0.5 <= min(off) and max(off) <= 0.45, name
        assert sum(abs(v) > 0.3 for v in off) <= 0.04 * len(off) + 2, name


def test_no_detours(lines):
    for name, points in lines.items():
        length = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
        straight = math.dist(points[0], points[-1])
        assert length <= straight * 1.35 + 12, (name, length, straight)
        assert len(points) <= 14, name


def test_they_rob_beside_the_till(lines, roots):
    """Do lado do caixa (o meio fica para a pessoa), encostado no balcão, sem ninguém atrás dele."""
    for sid, (x, z) in trilhas.tills(roots).items():
        end = lines[f"Loja_{sid}"][-1]
        assert 3.5 <= abs(end[0] - x) <= 6.5, (sid, "do lado, não em cima")
        assert math.dist((end[0], end[2]), (x, z)) <= 9, sid
        before = lines[f"Loja_{sid}"][-2]
        assert before[0] == end[0] and (before[2] - end[2]) * (z - end[2]) < 0, (sid, "chega de frente para o balcão")


def test_every_shop_path_goes_in_by_the_door(lines, roots):
    """Cada caminho de loja cruza a parede da frente dela pelo vão da porta de verdade (a FrontDoor do mapa), com o corpo inteiro no vão."""
    checked = 0
    for folder in roots:
        if folder.name not in ("Shops", "SmallShops"):
            continue
        for shop in folder.children:
            door = next((c for c in shop.children if c.name == "FrontDoor"), None)
            if not door:
                continue
            middle = next(c for c in door.children if c.name == "Center")
            (x, _, z), points = middle.props["CFrame"].p, lines[f"Loja_{shop.name}"]
            cross = [a[0] + (b[0] - a[0]) * (z - a[2]) / (b[2] - a[2]) for a, b in zip(points, points[1:]) if (a[2] - z) * (b[2] - z) < 0]
            assert len(cross) == 1 and abs(cross[0] - x) < 1.5, (shop.name, x, cross)
            checked += 1
    assert checked == 16


def test_they_come_out_of_the_first_manhole(lines, roots):
    """A trilha acaba na beirada do bueiro da primeira quadra, de frente para ele: o buraco fica Way.Hole studs adiante, e o caminho nunca passa por cima."""
    hole = float(re.search(r"Way = \{.*?Hole = ([\d.]+)", open(CONFIG, encoding="utf-8").read()).group(1))
    assert hole == trilhas.HOLE and hole > 1.4 + 0.5, "o aro tem 1,4 de raio: ele pisa fora"
    (x, z), points = trilhas.manhole(roots), lines["Bueiro"]
    end, before = points[-1], points[-2]
    assert abs(math.dist((end[0], end[2]), (x, z)) - hole) < 0.1
    run = math.dist((end[0], end[2]), (before[0], before[2]))
    assert run >= 3 and abs(end[0] + (end[0] - before[0]) / run * hole - x) < 0.15 and abs(end[2] + (end[2] - before[2]) / run * hole - z) < 0.15
    assert 60 < x - trilhas.HUB[0] < 130 and all(math.dist((px, pz), (x, z)) > 1.9 for px, _, pz in _steps(points))


def test_the_numbers_of_the_plot():
    text = open(CONFIG, encoding="utf-8").read()
    block = text[text.index("Config.Rivals = {"):]
    stage = re.search(r"Stage = \{ At = \{ ([\d.]+), ([\d.]+) \}, Up = ([\d.]+), Yaw = ([\d.]+), Radius = ([\d.]+) \}", block)
    at_x, at_z, up, yaw, radius = map(float, stage.groups())
    assert (at_x, at_z) == bases.STAGE["at"] and up == bases.STAGE["top"] and yaw == bases.STAGE["yaw"] and radius == bases.STAGE["radius"]
    assert float(re.search(r"Way = \{ Front = ([\d.]+)", block).group(1)) == trilhas.GATE
    high = [float(v) for v in re.search(r"High = \{ ([^}]+) \}", block).group(1).split(",")]
    walls = [float(re.search(rf"\[{k}\] = \{{ Name = \"[^\"]+\", Gate = \d+, Height = (\d+)", text).group(1)) for k in range(9)]  # (o muro de cada minério)
    assert len(high) == 4 and all(high[min(k, 3)] >= w + 2 for k, w in enumerate(walls)), "o salto passa por cima do portão"  # (o último vale daí em diante: RivalRules)


def test_the_way_into_a_yard_is_clear(solids):
    """Da frente do portão até a porta da casa, pela linha do meio: nada do mapa no caminho (a casa, o cercado e o canil são do PlotBuilder, fora dela)."""
    for k in range(1, PLOTS + 1):
        th = math.radians(world.MAP["PlotAngles"][k - 1])
        r = world.MAP["PlotRadius"]
        line = [((r - w) * math.cos(th), 0, (r - w) * math.sin(th)) for w in (trilhas.GATE, 1.2)]
        assert not _hits(solids, line), k
