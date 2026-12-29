"""O muro e o portão de cada minério (art/blender/Muralhas.py): o peso, os rótulos por passo (P2_, P3_, P4_) e o Fundo_ que o servidor tira, a altura
do LevelBook, o terreno e o vão do portão livres, a frente vazada, as caixas de colisão dos lados escondidas dentro do muro, e as folhas do portão
na dobradiça que a tela gira (GateFX), abrindo sem entrar no pilar."""
import json
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
sys.path.insert(0, BLENDER)

LEVELS = range(1, 9)
WALL_TRIS, GATE_TRIS, PARTS = 3000, 900, 12
OUT_X, OUT_Z = 30.05, 35.05  # a beirada da Cerca3: a caixa do muro mais 0,05
GATE_Z, OPEN = 34.0, 4.0
EPS = 1e-3


def _read(name):
    with open(os.path.join(SHARED, name), encoding="utf-8") as f:
        return f.read()


def _ores():
    """[(Id, nível em que começa, altura do muro, quantos passos)] do LevelBook."""
    rows = re.findall(r'Id = "(\w+)", From = (\d+),.*?High = ([\d.]+)', _read("LevelBook.luau"))
    starts = [int(r[1]) for r in rows] + [31]
    return [(r[0], starts[k], float(r[2]), starts[k + 1] - starts[k]) for k, r in enumerate(rows)]


def _config():
    text = _read("Config.luau")
    m = re.search(r"GateLeaf = \{ Hinge = ([\d.]+), Stop = \{ ([\d., ]+) \} \}", text)
    stops = [float(v) for v in m.group(2).split(",")]
    return {"hinge": float(m.group(1)), "width": float(re.search(r"GateWidth = ([\d.]+)", text).group(1)), "stop": lambda n: stops[min(n, len(stops)) - 1]}


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


_BUILT = {}


def _model(name):
    """O modelo como desenhado: rótulo -> triângulos (três pontos cada), no frame dele."""
    pytest.importorskip("bpy")
    if not _BUILT:
        import Muralhas

        for m in Muralhas.build():
            rows = _BUILT.setdefault(m.name, {})
            for g in m.groups.values():
                bm = g["bm"]
                for f in bm.faces:
                    f.normal_update()
                    ps = [v.co.copy() for v in f.verts]
                    if len(ps) > 4:
                        from mathutils.geometry import tessellate_polygon

                        tris = [tuple(ps[i] for i in t) for t in tessellate_polygon([ps])]
                        tris = [t if (t[1] - t[0]).cross(t[2] - t[0]).dot(f.normal) >= 0 else (t[0], t[2], t[1]) for t in tris]
                    else:
                        tris = [(ps[0], ps[k], ps[k + 1]) for k in range(1, len(ps) - 1)]
                    rows.setdefault(g["label"], []).extend(tris)
    return _BUILT[name]


def _tris(name, labels=None, skip=()):
    return [t for label, ts in _model(name).items() if label != "Pivot" and label not in skip and (labels is None or label in labels) for t in ts]


def _base(name):
    """O que está lá no primeiro passo."""
    return _tris(name, skip={label for label in _model(name) if re.match(r"P\d_", label)})


def _points(tris):
    return [p for t in tris for p in t]


def _tree(tris):
    from mathutils.bvhtree import BVHTree

    pts = _points(tris)
    return BVHTree.FromPolygons(pts, [(i, i + 1, i + 2) for i in range(0, len(pts), 3)], epsilon=0.0)


def test_names_and_budget():
    ores, rows = _ores(), _rows()
    assert len(ores) == 8
    for n in LEVELS:
        wall, gate = rows[f"Muralha{n}"], rows[f"PortaoMinerio{n}"]
        for row, limit in ((wall, WALL_TRIS), (gate, GATE_TRIS)):
            assert row["script"] == "Muralhas.py" and row["pivot"] is True and "Pivot" in row["parts"]
            assert row["triangles"] <= limit, (row["name"], row["triangles"])
            assert len(row["parts"]) - 1 <= PARTS, (row["name"], len(row["parts"]))  # (a Pivot sai na hora de montar)
            assert not any("Neon" in p for p in row["parts"]), row["name"]
            assert all(p == "Pivot" or re.fullmatch(r"(P[234]_)?[A-Za-z]+_[0-9A-F]{6}(_Metal)?", p) for p in row["parts"]), row["parts"]
        steps = ores[n - 1][3]
        seen = {int(p[1]) for p in wall["parts"] if re.match(r"P\d_", p)}
        assert seen == set(range(2, steps + 1)), (n, seen, "cada passo do minério mostra alguma coisa nova")
        assert any(p.startswith("Fundo_") for p in wall["parts"]) and any(p.startswith("P2_Vidro_") for p in wall["parts"]) and any(p.startswith("P2_Lampada_") for p in wall["parts"])
    import build_all

    assert "Muralhas" in build_all.SCRIPTS


def test_heights_follow_the_level_book():
    for n in LEVELS:
        _, _, high, _ = _ores()[n - 1]
        base = _points(_base(f"Muralha{n}"))
        sides = max(p.y for p in base if abs(p.x) > 28 and p.z < 33.5)
        assert high - 0.4 <= sides <= high + 1.2, (n, sides)
        assert max(p.y for p in _points(_tris(f"Muralha{n}"))) <= high + 3 + EPS, n
        assert min(p.y for p in base) >= -0.35, n
        assert high * 0.6 <= max(p.y for p in _points(_tris(f"PortaoMinerio{n}"))) <= high + 1.5, n


def test_stays_on_the_plot_and_off_the_gateway():
    cfg = _config()
    assert cfg["width"] / 2 == OPEN
    for n in LEVELS:
        for p in _points(_tris(f"Muralha{n}")):
            assert abs(p.x) <= OUT_X + EPS and abs(p.z) <= OUT_Z + EPS, (n, tuple(p))
            assert abs(p.x) >= 27.9 or p.z >= 32.6 or p.z <= -32.9, (n, tuple(p), "no meio do quintal")
            assert p.z < 0 or abs(p.x) >= OPEN - EPS, (n, tuple(p), "no vão do portão")


def test_the_middle_of_the_back_is_its_own_piece():
    """O prédio tem 30 de largura e fica em cima do muro de trás: só o Fundo_ está ali, e ele não passa do que sai."""
    for n in LEVELS:
        name = f"Muralha{n}"
        back = _points(_tris(name, {"Fundo"}))
        assert max(abs(p.x) for p in back) <= 15.6 and max(p.z for p in back) < -32.9, n
        rest = [abs(p.x) for p in _points(_tris(name, skip={"Fundo"})) if p.z < -30]
        assert min(rest) >= 15.5 - EPS, (n, min(rest))
        wide = max(p.x for p in back) - min(p.x for p in back)
        assert wide >= 30, (n, wide)


def test_the_collision_boxes_hide_inside_the_wall():
    """Da Pedra em diante as caixas dos lados e do fundo são opacas (a câmera precisa delas): o muro tapa a de fora, a de dentro e a de cima."""
    from mathutils import Vector

    for n in LEVELS:
        if n == 1:
            continue  # na madeira a caixa é invisível
        high, tree = _ores()[n - 1][2], _tree(_base(f"Muralha{n}"))
        for k in range(60):
            for y in (0.4, 1.4, high * 0.5, high - 0.5, high - 0.08):
                z, x = -34.9 + 69.8 * k / 59, -29.9 + 59.8 * k / 59
                looks = [((30, y, z), (1, 0, 0)), ((-30, y, z), (-1, 0, 0)), ((x, y, -35), (0, 0, -1))]
                looks += [((29, y, z), (-1, 0, 0)), ((-29, y, z), (1, 0, 0))] if abs(z) < 33 else []
                looks += [((x, y, -34), (0, 0, 1))] if abs(x) < 28 else []
                for at, way in looks:
                    hit = tree.ray_cast(Vector(at) - Vector(way) * 0.01, Vector(way), 2.0)
                    assert hit[0] is not None, (n, at, way)
            for at in ((29.5, high, z), (-29.5, high, z), (x, high, -34.5)):
                assert tree.ray_cast(Vector(at) - Vector((0, 0.01, 0)), Vector((0, 1, 0)), 3.0)[0] is not None, (n, at)


def test_the_front_shows_the_house():
    """Da Pedra em diante, quem olha da praça vê através da frente: a mureta é baixa e mais da metade do que está acima dela é vão."""
    from mathutils import Vector

    for n in LEVELS:
        if n == 1:
            continue
        high = _ores()[n - 1][2]
        front = [t for t in _tris(f"Muralha{n}") if min(p.z for p in t) > 30]
        tree = _tree(front)
        free = total = 0
        for k in range(120):
            x = 6.6 + (28.2 - 6.6) * k / 119
            for j in range(24):
                y = 3.0 + (high - 1.5 - 3.0) * j / 23
                total += 1
                free += tree.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)), 40)[0] is None
        assert free / total >= 0.5, (n, round(free / total, 2))


def test_each_step_shows_from_the_plaza():
    """De quem está na praça, cada passo muda o que se vê: os raios que batem primeiro numa peça dele."""
    from mathutils import Vector

    for n in LEVELS:
        name, steps = f"Muralha{n}", _ores()[n - 1][3]
        owner = [(label, t) for label in _model(name) if label != "Pivot" for t in _tris(name, {label})]
        tree = _tree([t for _, t in owner])
        seen = {}
        for eye in ((0, 8, 95), (34, 12, 90)):
            for i in range(150):
                for j in range(60):
                    at = Vector((-32 + 64 * i / 149, 0.2 + 15 * j / 59, 34))
                    hit = tree.ray_cast(Vector(eye), (at - Vector(eye)).normalized())
                    if hit[2] is not None:
                        label = owner[hit[2]][0]
                        seen[label[:2]] = seen.get(label[:2], 0) + 1
        for step in range(2, steps + 1):
            assert seen.get(f"P{step}", 0) >= 12, (n, step, seen)


def test_no_face_is_inside_out():
    """O Roblox só desenha a frente da face. De fora, o que se vê primeiro é sempre a frente (fora a ponta aberta de um cano atrás de outro)."""
    from mathutils import Vector

    rng = random.Random(3)
    for kind, spot in (("Muralha", 1), ("PortaoMinerio", 0)):
        for n in LEVELS:
            tris = _tris(f"{kind}{n}")
            normals = [(b - a).cross(c - a) for a, b, c in tris]
            tree, wrong, seen = _tree(tris), 0, 0
            for _ in range(2500):
                a, b, c = tris[rng.randrange(len(tris))]
                u, v = sorted((rng.random(), rng.random()))
                aim = a * u + b * (v - u) + c * (1 - v)
                eye = Vector((rng.uniform(-60, 60), rng.uniform(4, 30), rng.choice((rng.uniform(45, 100), rng.uniform(-20, 25))))) if spot else \
                    Vector((rng.uniform(-9, 9), rng.uniform(2, 14), rng.choice((-1, 1)) * rng.uniform(6, 20)))
                if spot and 27.5 < abs(eye.x) < 30.5:
                    continue  # (dentro do muro não tem câmera)
                way = (aim - eye).normalized()
                hit = tree.ray_cast(eye, way)
                if hit[2] is not None:
                    seen += 1
                    wrong += normals[hit[2]].dot(way) > 1e-9
            assert wrong <= 0.004 * seen, (kind, n, wrong, seen)


def test_the_lamp_is_inside_the_glass():
    import Muralhas

    for n in LEVELS:
        name = f"Muralha{n}"
        x, y, z = Muralhas.LAMPS[n]
        assert x > OPEN and y > 3 and 33 < z < 35, (n, (x, y, z))
        for label in ("P2_Vidro", "P2_Lampada"):
            mine = [p for p in _points(_tris(name, {label})) if p.x > 0]
            lo, hi = [min(p[k] for p in mine) for k in range(3)], [max(p[k] for p in mine) for k in range(3)]
            assert all(lo[k] < v < hi[k] for k, v in enumerate((x, y, z))), (n, label, lo, hi)
        glass, bulb = ([p for p in _points(_tris(name, {label})) if p.x > 0] for label in ("P2_Vidro", "P2_Lampada"))
        for k in (0, 2):
            assert min(p[k] for p in glass) < min(p[k] for p in bulb) and max(p[k] for p in bulb) < max(p[k] for p in glass), (n, "a lâmpada fura o vidro")


# ---------------------------------------------------------------- os portões

LEAVES = (("FolhaE", -1), ("FolhaD", 1))


def test_gate_pieces_are_the_ones_the_screen_moves():
    cfg, rows = _config(), _rows()
    for n in LEVELS:
        row = rows[f"PortaoMinerio{n}"]
        labels = {p.split("_")[0] for p in row["parts"]}
        assert labels - {"PertoGonzo"} == {"FolhaE", "FolhaD", "PertoCadeado", "PertoArgola", "Pivot"}, (n, labels)
        for label, side in LEAVES:
            axis = row["spin_axes"][label]
            assert axis["point"] == pytest.approx([side * cfg["hinge"], 0, 0], abs=1e-3) and axis["axis"] == pytest.approx([0, 1, 0], abs=1e-4)


def test_closed_leaves_fill_the_gateway():
    cfg = _config()
    for n in LEVELS:
        name = f"PortaoMinerio{n}"
        for label, side in LEAVES:
            xs = [side * p.x for p in _points(_tris(name, {label}))]
            assert -0.02 <= min(xs) <= 0.3 and 3.7 <= max(xs) <= cfg["width"] / 2 + 0.1, (n, label, min(xs), max(xs))
        lock = _points(_tris(name, {"PertoCadeado"}))
        assert min(p.z for p in lock) > 0 and max(p.z for p in lock) < 1.05 and all(abs(p.x) < 1.1 for p in lock), n
        assert 1 < sum(p.y for p in lock) / len(lock) < 6, n
        ring = _points(_tris(name, {"PertoArgola"}))
        assert max(p.y for p in ring) > max(p.y for p in lock), (n, "o cadeado pendura na argola")


def _pillars(n):
    """O que ladeia o portão no muro (o pilar inteiro, com todos os passos), no frame do portão."""
    tris = [t for t in _tris(f"Muralha{n}") if all(3.5 < abs(p.x) < 7.2 and p.z > 32.5 for p in t)]
    return [tuple(p - p.__class__((0, 0, GATE_Z)) for p in t) for t in tris]


def test_open_leaves_miss_the_pillars():
    """Girando de 0 ao batente do Config, para o quintal e para a rua, nenhum ponto da folha entra no pilar."""
    from mathutils import Vector

    cfg = _config()
    for n in LEVELS:
        around = _pillars(n)
        normals, tree = [(b - a).cross(c - a).normalized() for a, b, c in around], _tree(around)
        for label, side in LEAVES:
            pts = {tuple(round(c, 3) for c in p) for p in _points(_tris(f"PortaoMinerio{n}", {label})) if math.hypot(cfg["hinge"] - side * p.x, p.z) > 0.32}
            for way in (1, -1):
                for step in range(0, 9):
                    a = math.radians(cfg["stop"](n) * step / 8)
                    for x, y, z in pts:
                        d = cfg["hinge"] - side * x
                        at = Vector((side * (cfg["hinge"] - (d * math.cos(a) + way * z * math.sin(a))), y, -way * d * math.sin(a) + z * math.cos(a)))
                        if abs(at.x) < OPEN:
                            continue
                        where, _, index, far = tree.find_nearest(at, 0.6)
                        assert index is None or far < 0.05 or (at - where).dot(normals[index]) > 0, (n, label, way, step, tuple(round(c, 2) for c in at))


def test_the_hinges_touch_the_pillar():
    """Ninguém vê dobradiça no ar: o tubo encosta no pilar, ou um gonzo sai dele e segura o tubo."""
    cfg = _config()
    for n in LEVELS:
        name = f"PortaoMinerio{n}"
        tree = _tree(_pillars(n))
        for label, side in LEAVES:
            pins = [p for p in _points(_tris(name, {"PertoGonzo"})) if side * p.x > 0]
            reach = pins or [p for p in _points(_tris(name, {label})) if side * p.x > cfg["hinge"] + 0.1]
            near = min(tree.find_nearest(p)[3] for p in reach)
            assert near < 0.09, (n, label, round(near, 3))
            if pins:
                assert min(side * p.x for p in pins) < cfg["hinge"], n


def test_the_lamps_of_the_game_are_the_ones_of_the_art():
    """A luz do jogo (Shared/LevelBook.Ores[n].Lamp) mora dentro da lâmpada do modelo, e o vidro dela é transparente."""
    book = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "LevelBook.luau"), encoding="utf-8").read()
    import Muralhas

    ores = book[book.index("\tOres = {"):book.index("\tTower = {")]  # (a portaria tem as lanternas dela)
    lamps = [tuple(float(v) for v in row.split(",")) for row in re.findall(r"Lamp = \{ ([^}]*) \}", ores)]
    Muralhas.build()
    assert lamps == [Muralhas.LAMPS[n] for n in range(1, 9)]
    assert re.search(r"\tGlass = 0\.5,", book)
