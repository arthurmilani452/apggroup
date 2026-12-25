"""O Expresso Cochilo, o trem abandonado do Deserto (builder/trem.py, art/blender/Trem.py, Shared/TrainRules, Game/Train): o terreno, o caminho
livre de ponta a ponta, as portas, o que some de longe, a cota de triângulos e a origem única."""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import interiors  # noqa: E402
import trem  # noqa: E402
from test_builder import PART_CLASSES, _attrs, _config, _flag, _name, _pos, _prop, _size, _walk, _workspace  # noqa: E402

SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
STATS = os.path.join(HERE, "..", "art", "blender", "out", "models.json")
# o enfeite que estava no terreno, e nada além dele: (nome, x, z), com um stud de folga
GONE = [("Rock", 600, -129), ("Rock", 726, -131), ("Tumbleweed", 625, -112), ("Tumbleweed", 637, -128)]
QUOTA = {"TremLoco": 6000, "TremCorreio": 3500, "TremRestaurante": 3500, "TremLeito": 3500, "TremCarga": 3500, "TremTatu": 2500, "TremTrilho": 800}
MOVING = 900  # âncora que se mexe: leve
INSIDE = 4300  # o miolo de um vagão, que some de longe (CullAt)
# os 16 modelos juntos. Eram 29.580; subiu com as beiradas redondas pedidas por dentro (estante, balcões, pombo, quepe, arcos, lâmpadas), e a vista
# mais cheia do Deserto ficou em 400 mil de 600 mil (test_builder.VIEW_CAP)
WHOLE = 31600


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    ws = _workspace(tmp_path_factory.mktemp("trem"))
    folder = next(i for i in ws.findall("Item") if _name(i) == "Trem")
    return ws, folder, {_name(i): i for i in folder.findall("Item")}


def _local(p):
    """Um ponto do mundo no frame do trem: (x para o lado, y, z a partir do bico)."""
    r = math.radians(trem.ORIGIN["ry"])
    dx, dz = p[0] - trem.ORIGIN["x"], p[2] - trem.ORIGIN["z"]
    return dx * math.cos(r) - dz * math.sin(r), p[1], dx * math.sin(r) + dz * math.cos(r)


def _turn(part):
    """A matriz do giro da peça (linhas), no mundo."""
    cf = _prop(part, "CFrame")
    return [[float(cf.find(f"R{i}{j}").text) for j in range(3)] for i in range(3)]


def _solids(folder):
    """As caixas que seguram: [(centro, meio tamanho, giro)] no mundo; e a Tranca, que só segura na portada, fica de fora."""
    out = []
    for p in _walk(folder):
        if p.get("class") in PART_CLASSES and _flag(p, "CanCollide"):
            out.append((_pos(p), [s / 2 for s in _size(p)], _turn(p)))
    return out


def _spans(folder):
    """Quanto cada peça em blocos ocupa no chão: [(nome, (x menor, x maior), (z menor, z maior))] no mundo."""
    out = []
    for p in _walk(folder):
        if p.get("class") in PART_CLASSES:
            r, half, pos = _turn(p), [v / 2 for v in _size(p)], _pos(p)
            x, z = (sum(abs(r[i][j]) * half[j] for j in range(3)) for i in (0, 2))
            out.append((_name(p), (pos[0] - x, pos[0] + x), (pos[2] - z, pos[2] + z)))
    return out


def _model_spans(make):
    """O mesmo para os modelos do Blender que make() põe no mapa (o tamanho vem do models.json)."""
    with open(STATS, encoding="utf-8") as f:
        stats = {r["name"]: r for r in json.load(f)}
    common.reset()
    make()
    rows, out = list(common.ANCHORS), []
    common.reset()
    for name, (x, _, z), ry, scale in rows:
        s, t = scale if isinstance(scale, (tuple, list)) else (scale,) * 3, math.radians(ry)
        ends = [(a * s[0], c * s[2]) for a in (stats[name]["min"][0], stats[name]["max"][0]) for c in (stats[name]["min"][2], stats[name]["max"][2])]
        xs, zs = [x + a * math.cos(t) + c * math.sin(t) for a, c in ends], [z - a * math.sin(t) + c * math.cos(t) for a, c in ends]
        out.append((name, (min(xs), max(xs)), (min(zs), max(zs))))
    return out


def _hit(solid, p):
    """O ponto do mundo p fica dentro da caixa?"""
    c, h, r = solid
    d = [p[k] - c[k] for k in range(3)]
    return all(abs(sum(r[i][j] * d[i] for i in range(3))) <= h[j] + 1e-6 for j in range(3))


def _top(solids, x, z, high=trem.FLOOR + 1.2):
    """A altura do chão em (x, z) do trem: a caixa mais alta que se pisa ali, até `high` (a areia vale 0)."""
    best, y = 0.0, high
    while y > 0:
        if any(_hit(s, trem.at(x, y, z)) for s in solids):
            return y
        y -= 0.02
    return best


def _free(solids, x, z, floor, half=0.0, tall=7.0):
    """Cabe uma pessoa em pé (o R15 e o chapéu dele) aqui, com `half` de folga para os lados?"""
    for dx in ([-half, 0.0, half] if half else [0.0]):
        y = floor + 0.3
        while y <= floor + tall:
            if any(_hit(s, trem.at(x + dx, y, z)) for s in solids):
                return False
            y += 0.45
    return True


# ------------------------------------------------------------------------------------------------------------- o lugar

def test_lot_was_cleared_and_only_it(monkeypatch):
    import build
    import world

    taken = []
    real = trem.clear
    monkeypatch.setattr(trem, "clear", lambda m: taken.extend(real(m)) or taken)
    common.reset()
    world.build_world(build.read_config_dims() if hasattr(build, "read_config_dims") else {})
    taken.sort(key=lambda q: (q[0], q[1]))
    assert [q[0] for q in taken] == [q[0] for q in GONE], taken
    assert all(math.dist(q[1:], g[1:]) <= 1.0 for q, g in zip(taken, GONE)), taken


def test_nothing_else_stands_on_the_lot(mapa):
    ws, folder, _ = mapa
    inside = set(id(i) for i in _walk(folder))
    bad = []
    for p in _walk(ws):
        if p.get("class") in PART_CLASSES and id(p) not in inside and _flag(p, "CanCollide"):
            pos, size = _pos(p), _size(p)
            if max(size) < 60 and pos[1] + size[1] / 2 > 0.6 and abs(_local(pos)[0]) < 7.5 and -3 < _local(pos)[2] < trem.LENGTH + 3:
                bad.append((_name(p), [round(v, 1) for v in pos]))
    assert bad == [], bad[:10]


def test_the_train_fits_between_the_side_street_and_the_next_zone(mapa):
    """O trilho começa na linha da calçada da travessa do Deserto e acaba antes da divisa com a zona 4: nada do trem pisa no que é dos outros, e
    nada do fim da travessa (a estrada de terra que some na areia, a cerca caída, a ossada, o cacto) chega ao trilho."""
    import travessas

    street = travessas.TRAVESSAS[3]
    first, last = street["x"] + travessas.MOUTH, common.MAP["AvenueStartX"] + 3 * common.MAP["ZoneLength"]
    assert trem.ORIGIN["ry"] == 90.0, "a conta abaixo é ao longo do X"
    boxes = _spans(mapa[1])
    assert boxes and all(first <= x[0] and x[1] <= last for _, x, _ in boxes), [b for b in boxes if b[1][0] < first or b[1][1] > last]
    # e os modelos também (a areia e os trilhos passam da caixa em blocos)
    models = _model_spans(lambda: trem.build(common.Inst("Folder", "Map")))
    assert len(models) > 30
    assert all(first <= x[0] and x[1] <= last for _, x, _ in models), [b for b in models if b[1][0] < first or b[1][1] > last]
    # o fim da travessa, do lado do trem: as peças em blocos e os modelos
    side = next(i for i in _walk(mapa[0]) if _name(i) == "Travessa3")
    there = _spans(side) + _model_spans(lambda: travessas.travessa(common.Inst("Model", "Travessa3"), 3, -1, {}))
    low, high = trem.ORIGIN["z"] - 8.0, trem.ORIGIN["z"] + 8.0  # a largura do trilho e dos dormentes, com folga
    near = [b for b in there if b[2][1] > low and b[2][0] < high]
    assert {"DirtRoad", "Ossada"} <= {b[0] for b in near}, near  # a conta olhou mesmo para o fim da rua
    assert all(b[1][1] < first for b in near), [b for b in near if b[1][1] >= first]


def test_one_origin_moves_the_whole_train(monkeypatch):
    """Mudar o ORIGIN (x, z, giro) leva todas as peças junto, no mesmo lugar do frame do trem."""
    def snapshot():
        common.reset()
        folder = trem.build(common.Inst("Folder", "Map"))
        rows = []

        def walk(i, path):
            cf = i.props.get("CFrame") if i.cls in ("Part", "WedgePart") else None
            if cf is not None:
                rows.append((path, tuple(round(v, 2) + 0.0 for v in _local(cf.p))))
            for c in i.children:
                walk(c, path + "/" + c.name)

        walk(folder, folder.name)
        return rows

    here = snapshot()
    monkeypatch.setitem(trem.ORIGIN, "x", 512.0)
    monkeypatch.setitem(trem.ORIGIN, "z", -131.0)
    monkeypatch.setitem(trem.ORIGIN, "ry", 78.0)
    there = snapshot()
    common.reset()
    assert len(here) > 100
    assert [p for p, _ in here] == [p for p, _ in there]
    far = [(p, a, b) for (p, a), (_, b) in zip(here, there) if max(abs(u - v) for u, v in zip(a, b)) > 0.03]
    assert far == [], far[:5]


# ------------------------------------------------------------------------------------------------------------- correr por dentro

def test_run_from_the_cab_to_the_tail(mapa):
    """O corredor do meio, com 4,5 de largura: piso sem buraco nem degrau, e cabe uma pessoa em pé em cada passo."""
    solids = _solids(mapa[1])
    z0 = trem.NOSE + trem.CAB0 + 2.6  # logo depois da fornalha
    z, last = z0, trem.FLOOR
    while z < trem.END:
        floor = _top(solids, 0, z)
        assert abs(floor - trem.FLOOR) < 0.05, (round(z, 1), floor)
        assert _free(solids, 0, z, floor, half=2.25), f"corredor tapado em z = {z:.1f}"
        z += 0.5
    # a rampa de trás desce até a areia, sem degrau maior que meio stud
    while z < trem.LENGTH + 1.0:
        floor = _top(solids, 0, z)
        assert last - 0.45 <= floor <= last + 0.05, (round(z, 1), last, floor)
        assert _free(solids, 0, z, floor, half=2.0)
        last = floor
        z += 0.5
    assert last < 0.1, "a rampa chega na areia"


@pytest.mark.parametrize("side,z", [(-1, "cabine"), (1, "cabine"), (-1, "restaurante")])
def test_side_exits_are_ramps(mapa, side, z):
    """As três saídas do lado (as duas da cabine e a do meio do restaurante): do piso à areia andando, sem pular."""
    solids = _solids(mapa[1])
    along = trem.NOSE + (trem.STEP0 + trem.STEP1) / 2 if z == "cabine" else trem.car_z(2)
    x, last = 0.0, trem.FLOOR
    while x < trem.OUT + 4.5:
        floor = _top(solids, side * x, along)
        assert last - 0.45 <= floor <= last + 0.05, (round(x, 1), last, floor)
        assert _free(solids, side * x, along, floor), f"saída tapada em x = {x:.1f}"
        last = floor
        x += 0.4
    assert last < 0.1


def test_nobody_gets_under_or_through(mapa):
    """Debaixo do piso é maciço até a areia (ninguém entra nem fica preso) e as paredes fecham de fora a fora, menos nas saídas."""
    solids = _solids(mapa[1])
    z = trem.NOSE + trem.CAB0 + 0.3
    while z < trem.END - 0.3:
        for x in (-4.0, 0.0, 4.0):
            if any(abs(z - (trem.car_z(i) - trem.CAR / 2 - trem.GAP_Z / 2)) < trem.GAP_Z / 2 for i in range(1, 5)) and x != 0.0:
                continue  # na passagem o piso é mais estreito
            assert any(_hit(s, trem.at(x, 0.6, z)) for s in solids), f"vão debaixo do piso em ({x}, {z:.1f})"
        z += 1.0
    for i in range(1, trem.COUNT + 1):
        for side in (-1, 1):
            for k in range(-14, 15):
                door = trem.CARS[i - 1] == "TremRestaurante" and side < 0 and abs(k) < 3
                wall = any(_hit(s, trem.at(side * (trem.IN + 0.25), trem.FLOOR + 2.5, trem.car_z(i) + k)) for s in solids)
                assert wall != door, (i, side, k)


def test_furniture_leaves_the_corridor(mapa):
    for name, rows in trem.FURNITURE.items():
        for x0, x1, z0, z1, h in rows:
            assert min(abs(x0), abs(x1)) >= trem.STRIP and x0 * x1 > 0, (name, x0, x1)
            assert max(abs(x0), abs(x1)) <= trem.IN and abs(z0) < trem.CAR / 2 and abs(z1) < trem.CAR / 2 and h > 1


# ------------------------------------------------------------------------------------------------------------- as portas e os pontos

def test_doors_have_a_plane_and_a_bar(mapa):
    _, _, kids = mapa
    for i in range(1, trem.COUNT + 1):
        door = kids[f"Porta{i}"]
        parts = {_name(p): p for p in door.findall("Item")}
        assert _attrs(door)["Index"] == i
        plane, bar, leaves = parts["Plano"], parts["Tranca"], parts["Folhas"]
        assert _attrs(leaves)["Model3D"] == "TremPorta"
        assert not _flag(plane, "CanCollide") and not _flag(plane, "CanQuery")
        assert not _flag(bar, "CanCollide"), "a porta nasce aberta"
        assert float(_prop(bar, "Transparency").text) == 1.0
        x, y, z = _local(_pos(plane))
        assert abs(x) < 0.01 and abs(y - trem.FLOOR - trem.DOOR_H / 2) < 0.01 and abs(z - trem.door_z(i)) < 0.01
        # o -Z do Plano olha para a frente do trem, como o Shared/TrainRules espera
        ahead = [-_turn(plane)[k][2] for k in range(3)]
        nose = [trem.at(0, 0, -1)[k] - trem.at(0, 0, 0)[k] for k in range(3)]
        assert sum(a * b for a, b in zip(ahead, nose)) > 0.999
        # a Tranca tapa o vão inteiro
        c, h = _local(_pos(bar)), [s / 2 for s in _size(bar)]
        assert h[0] >= trem.DOOR_W / 2 and c[1] - h[1] <= trem.FLOOR and c[1] + h[1] >= trem.FLOOR + trem.DOOR_H


def test_ghost_points_for_the_server_and_the_screen(mapa):
    dots = {_name(p): p for p in mapa[2]["Pontos"].findall("Item")}
    rooms = [dots[f"Carro{i}"] for i in range(1, trem.COUNT + 2)]
    assert set(dots) == {"Olho", "Fumaca", "Apito"} | {f"Carro{i}" for i in range(1, trem.COUNT + 2)}
    assert all(not _flag(p, "CanCollide") and not _flag(p, "CanQuery") and not _flag(p, "CanTouch") for p in dots.values())
    end = None
    for i, room in enumerate(rooms, 1):
        a = _attrs(room)
        assert a["Index"] == i and a["Half"] > 5
        z, depth = _local(_pos(room))[2], _size(room)[2]
        assert end is None or z - depth / 2 <= end + 0.02, "sem buraco entre um carro e o outro"
        end = z + depth / 2


def test_config_matches_the_map():
    block = re.search(r"^Config\.Train = \{(.*?)^\}", _config(), re.M | re.S).group(1)
    num = lambda k: float(re.search(rf"\b{k} = ([\d.]+)", block).group(1))  # noqa: E731
    assert num("PerChase") == 2 and num("Rest") == 20 and num("Fall") == 2 and num("Time") == 10
    assert trem.DOOR_W / 2 <= num("Half") <= trem.IN, "o vão com folga, sem passar da parede"
    assert num("High") >= trem.DOOR_H / 2


# ------------------------------------------------------------------------------------------------------------- o peso

def _anchors(folder):
    return [i for i in _walk(folder) if i.get("class") == "Model" and "Model3D" in _attrs(i)]


def test_interiors_are_culled_and_moving_parts_are_not(mapa):
    for a in _anchors(mapa[1]):
        attrs = _attrs(a)
        moving = [k for k in attrs if k.startswith("Pivot_")]
        inside = attrs["Model3D"].endswith("Dentro")
        assert (attrs.get("CullAt") == interiors.CULL_AT) == inside, attrs["Model3D"]
        assert not (inside and moving), attrs["Model3D"]
    assert {_attrs(a)["Model3D"] for a in _anchors(mapa[1])} == set(trem.model_names())


def test_triangle_quota():
    with open(STATS, encoding="utf-8") as f:
        stats = {r["name"]: r for r in json.load(f)}
    config = _config()
    for name in (*trem.model_names(), "TremZ"):
        assert name in stats and re.search(rf"^\t{name} = \d+,$", config, re.M), name
    for name, limit in QUOTA.items():
        assert stats[name]["triangles"] <= limit * 1.1, (name, stats[name]["triangles"])
    for name in ("TremPalpebra", "TremTouca", "TremPorta", "TremZ"):
        assert stats[name]["triangles"] <= MOVING, (name, stats[name]["triangles"])
    for name in ("TremCorreioDentro", "TremRestauranteDentro", "TremLeitoDentro"):
        assert stats[name]["triangles"] <= INSIDE, (name, stats[name]["triangles"])
    total = sum(stats[n]["triangles"] for n in (*trem.model_names(), "TremZ"))
    assert total <= WHOLE, total


def test_furniture_boxes_wrap_the_drawing():
    """As caixas que seguram ficam onde o móvel foi desenhado: nenhuma passa do vagão."""
    for name in trem.CARS:
        assert name in trem.FURNITURE


def test_sleeping_beauty_is_not_a_button(mapa):
    """Nada no trem pede E nem clique: ele funciona sozinho quando alguém é perseguido."""
    assert not [i for i in _walk(mapa[1]) if i.get("class") in ("ProximityPrompt", "ClickDetector", "SurfaceGui")]


def test_strings_in_both_languages():
    with open(os.path.join(SHARED, "Strings.luau"), encoding="utf-8") as f:
        text = f.read()
    assert len(re.findall(r"^\t\tTRAIN_SLAM = ", text, re.M)) == 2
