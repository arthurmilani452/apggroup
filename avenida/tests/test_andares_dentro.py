"""As salas dos andares por dentro (art/blender/AndaresDentro.py) contra o contrato (Shared/FloorLayout.luau): o peso e as peças; o vão do elevador, o
caminho e a volta do pedestal livres; o tampo na altura certa; cada peça na parede que o nome dela diz, pela mesma conta do HomeInside; nada do avesso,
nenhum buraco para o vazio, e nada na frente da câmera quando a parede some; o que gira e balança no lugar; e nada estourado de claro."""
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
sys.path.insert(0, BLENDER)

FLOORS = range(2, 9)
TRIS = 6000  # o que vai para o jogo, por sala
PARTS = 30  # as malhas, sem a Pivot: o que é grosso em cada parede tem malha só dela, para a tela poder esconder a parede
OUT = 9.0  # o céu, o nicho e a cúpula: até onde vão para fora da sala (a casca escura fica a Layout.Shell)
FLAT = 0.25  # tapete, laje e lampadinha do chão: pisa em cima
SIDES = {"Esq": "Left", "Dir": "Right", "Fundo": "Back", "Teto": "Top", "Frente": "Front"}
NAME = r"(Casca|Esq|Dir|Fundo|Teto|Frente_Sala|Frente_Luz|(?:Luz|Gira|Girax|Giraz|Balanca|Pisca)_(?:Esq|Dir|Fundo|Teto|Piso|Pedestal)[A-Za-z0-9]*)_([0-9A-F]{6})(_Neon)?"

READ = """
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local process = require("@lune/process")
local serde = require("@lune/serde")
fs.writeFile(process.args[2], serde.encode("json", luau.load(fs.readFile(process.args[1]))()))
"""


@pytest.fixture(scope="module")
def layout(tmp_path_factory):
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    tmp = tmp_path_factory.mktemp("andares")
    script, out = tmp / "ler.luau", tmp / "layout.json"
    script.write_text(READ, encoding="utf-8")
    subprocess.run([lune, "run", str(script), os.path.join(SHARED, "FloorLayout.luau"), str(out)], check=True, capture_output=True)
    return json.loads(out.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


@pytest.fixture(scope="module")
def rooms():
    """{andar: [(nome da peça, [triângulos], [normais])]} de cada sala, como desenhada."""
    pytest.importorskip("bpy")
    import AndaresDentro
    from mathutils.geometry import tessellate_polygon

    out = {}
    for m in AndaresDentro.build():
        parts = []
        for g in m.groups.values():
            if g["label"] == "Pivot":
                continue
            tris, normals = [], []
            for f in g["bm"].faces:
                f.normal_update()
                ps = [v.co.copy() for v in f.verts]
                for t in [(0, k, k + 1) for k in range(1, len(ps) - 1)] if len(ps) < 5 else tessellate_polygon([ps]):
                    a, b, c = (ps[i] for i in t)
                    if (b - a).cross(c - a).dot(f.normal) < 0:
                        b, c = c, b
                    if (b - a).cross(c - a).length > 1e-9:
                        tris.append((a, b, c))
                        normals.append(f.normal.copy())
            parts.append((m.part_name(g), tris, normals))
        out[int(m.name[-1])] = parts
    assert list(out) == list(FLOORS)
    return out


def _box(tris):
    return [(min(p[k] for t in tris for p in t), max(p[k] for t in tris for p in t)) for k in range(3)]


def _side(name, box, layout):
    """De que parede é a peça: a conta do sideOf (HomeInside)."""
    room, near = layout["Room"], layout["Deep"]
    (x0, x1), (y0, _), (_, z1) = box
    if name.startswith("Frente"):
        return "Front"
    if name.startswith("Ceu_"):
        return None
    if y0 >= room["H"] - near:
        return "Top"
    if x1 <= room["X0"] + near:
        return "Left"
    if x0 >= room["X1"] - near:
        return "Right"
    if z1 <= room["Z0"] + near:
        return "Back"
    return None


def _tree(parts, skip=()):
    from mathutils.bvhtree import BVHTree

    points, faces, normals, names = [], [], [], []
    for name, tris, ns in parts:
        if name in skip:
            continue
        for t, n in zip(tris, ns):
            faces.append((len(points), len(points) + 1, len(points) + 2))
            points += t
            normals.append(n)
            names.append(name)
    return BVHTree.FromPolygons(points, faces, epsilon=0.0), normals, names


def _front(tree, normals, eye, way):
    """A primeira face de frente nessa direção, que é a que o Roblox desenha: (ponto, índice), ou nada."""
    at = eye.copy()
    for _ in range(80):
        hit, _, index, _ = tree.ray_cast(at, way)
        if hit is None:
            return None
        if normals[index].dot(way) < 0:
            return hit, index
        at = hit + way * 1e-3
    return None


@pytest.mark.parametrize("n", FLOORS)
def test_weight_and_names(rows, n):
    row = rows[f"AndarDentro{n}"]
    assert row["script"] == "AndaresDentro.py" and row["pivot"] is True
    assert row["triangles"] <= TRIS and row["drawn"] <= row["limit"], (row["triangles"], row["drawn"])
    parts = [p for p in row["parts"] if p != "Pivot"]
    assert len(parts) <= PARTS, len(parts)
    assert [p for p in parts if not re.fullmatch(NAME, p)] == []
    import build_all

    assert "AndaresDentro" in build_all.SCRIPTS


def test_the_game_has_a_place_for_the_ids():
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        block = f.read().split("Config.Models = {")[1].split("\n}")[0]
    for n in FLOORS:
        assert re.search(rf"^\tAndarDentro{n} = \d+,", block, re.M), n


@pytest.mark.parametrize("n", FLOORS)
def test_nothing_is_too_bright(rows, rooms, n):
    """Neon só em lâmpada pequena, e nenhuma cor perto do branco puro."""
    for part in rows[f"AndarDentro{n}"]["parts"]:
        if part == "Pivot":
            continue
        label, color, neon = re.fullmatch(NAME, part).groups()
        r, g, b = (int(color[k:k + 2], 16) for k in (0, 2, 4))
        if neon:
            assert label.startswith(("Luz_", "Frente_Luz", "Pisca_", "Balanca_")), part
        else:
            assert 0.299 * r + 0.587 * g + 0.114 * b <= 242, part
    lit = [t for name, tris, _ in rooms[n] if name.endswith("_Neon") for t in tris]
    assert max(max(p[k] for p in t) - min(p[k] for p in t) for t in lit for k in range(3)) <= 1.3
    assert sum((b - a).cross(c - a).length / 2 for a, b, c in lit) <= 60, "neon demais"


@pytest.mark.parametrize("n", FLOORS)
def test_each_part_belongs_to_the_wall_in_its_name(rooms, layout, n):
    groups = {}
    for name, tris, _ in rooms[n]:
        groups.setdefault(name, []).extend(tris)
    for name, tris in groups.items():
        want = next((side for tag, side in SIDES.items() if tag in name), None)
        if want:  # (a Casca_ pode cair onde for)
            assert _side(name, _box(tris), layout) == want, (name, _box(tris))


@pytest.mark.parametrize("n", FLOORS)
def test_stays_in_the_room(rooms, layout, n):
    """Dentro da sala, fora o céu, o nicho e a cúpula, que ficam a menos de OUT; e, abaixo do teto, o que é grosso não sai mais de Deep da parede."""
    room, deep, pedestal = layout["Room"], layout["Deep"], layout["Pedestal"]
    bad = []
    for name, tris, _ in rooms[n]:
        for p in {tuple(p) for t in tris for p in t}:
            x, y, z = p
            assert abs(x) <= room["X1"] + 0.7 and room["Z0"] - OUT <= z <= room["Z1"] + 0.61 and -1 <= y <= room["H"] + OUT, (name, p)
            wall = min(x - room["X0"], room["X1"] - x, z - room["Z0"], room["Z1"] - z)
            if FLAT < y < room["H"] - deep and wall > deep + 0.01 and math.hypot(x - pedestal["X"], z - pedestal["Z"]) > pedestal["R"] + 0.12:
                bad.append((name, tuple(round(v, 2) for v in p)))
    assert bad == [], bad[:6]
    assert OUT < layout["Shell"] - 5


@pytest.mark.parametrize("n", FLOORS)
def test_the_lift_and_the_way_are_free(rooms, layout, n):
    """O buraco do elevador, o caminho até o pedestal e a volta dele: nenhum triângulo encosta."""
    from mathutils.bvhtree import BVHTree

    lift, pedestal, top = layout["Lift"], layout["Pedestal"], layout["Room"]["H"] - layout["Deep"]
    w, h, e = lift["W"] / 2, lift["H"], 0.02
    ring = [(layout["Around"] * math.cos(math.pi * k / 12), layout["Around"] * math.sin(math.pi * k / 12)) for k in range(24)]
    around = [(pedestal["X"] + x, y, pedestal["Z"] + z) for y in (pedestal["Top"] + 0.05, top - e) for x, z in ring]
    low = [(pedestal["X"] + x * k, y, pedestal["Z"] + z * k) for y in (FLAT + 0.06, pedestal["Top"] + 0.05) for k in (0.66, 1.0) for x, z in ring]

    def box(x0, x1, y0, y1, z0, z1):
        v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    drum = [tuple(range(24)), tuple(range(24, 48))] + [(k, (k + 1) % 24, 24 + (k + 1) % 24, 24 + k) for k in range(24)]
    tube = [f for k in range(24) for f in ((k, (k + 1) % 24, 48 + (k + 1) % 24, 48 + k), (24 + k, 24 + (k + 1) % 24, 72 + (k + 1) % 24, 72 + k), (k, (k + 1) % 24, 24 + (k + 1) % 24, 24 + k),
                                           (48 + k, 48 + (k + 1) % 24, 72 + (k + 1) % 24, 72 + k))]
    zones = {"o buraco do elevador": box(-w + e, w - e, FLAT, h - e, -0.6, 0.6), "o caminho": box(-w + e, w - e, FLAT, h - e, pedestal["Z"] + layout["Around"], -0.55),
             "o alto do caminho": box(-w, w, h, top - e, pedestal["Z"] + layout["Around"], -layout["Deep"]),
             "a volta do pedestal": (low, tube), "em cima do pedestal": (around, drum)}
    parts = rooms[n]
    tree, _, names = _tree(parts)
    points = [(name, p) for name, tris, _ in parts for t in tris for p in t]
    for zone, (v, faces) in zones.items():
        hit = tree.overlap(BVHTree.FromPolygons(v, faces, epsilon=0.0))
        assert not hit, (n, zone, sorted({names[a] for a, _ in hit}))
    for name, p in points:  # e nada solto inteiro lá dentro
        far = math.hypot(p.x - pedestal["X"], p.z - pedestal["Z"])
        assert not (far < layout["Around"] and pedestal["Top"] + 0.05 < p.y < top - e), (name, p)
        assert not (pedestal["R"] + 0.12 < far < layout["Around"] and FLAT + 0.05 < p.y < top), (name, p)
        assert not (abs(p.x) < w - e and FLAT < p.y < h - e and pedestal["Z"] + layout["Around"] < p.z < 0.6), (name, p)


@pytest.mark.parametrize("n", FLOORS)
def test_the_top_of_the_pedestal(rooms, layout, n):
    """O tampo liso em Top, onde a tela põe o monte, e o pé redondo, dentro do raio R."""
    from mathutils import Vector

    pedestal = layout["Pedestal"]
    tree, normals, _ = _tree(rooms[n])
    for k in range(60):
        r, a = 2.75 * math.sqrt((k + 0.5) / 60), k * 2.4
        hit = tree.ray_cast(Vector((pedestal["X"] + r * math.cos(a), pedestal["Top"] + 3, pedestal["Z"] + r * math.sin(a))), Vector((0, -1, 0)))
        assert hit[0] is not None and abs(hit[0].y - pedestal["Top"]) <= 0.02 and normals[hit[2]].y > 0.99, (n, r, hit[0])
    foot = [math.hypot(p.x - pedestal["X"], p.z - pedestal["Z"]) for _, tris, _ in rooms[n] for t in tris for p in t if FLAT < p.y < pedestal["Top"] + 0.05 and abs(p.z - pedestal["Z"]) < 6 and abs(p.x) < 6]
    assert 3.0 <= max(foot) <= pedestal["R"] + 0.12


EYES = [(0, 6, -3), (0, 8, -25), (-14, 6, -4), (14, 6, -4), (-14, 6, -24), (14, 6, -24), (0, 11, -15), (-8, 3, -15), (8, 9, -12)]


@pytest.mark.parametrize("n", FLOORS)
def test_no_face_is_inside_out(rooms, n):
    """De dentro da sala, o que se vê primeiro é sempre a frente da face (o Roblox não desenha as costas)."""
    from mathutils import Vector

    tris = [(name, t) for name, ts, _ in rooms[n] for t in ts]
    tree, normals, names = _tree(rooms[n])
    rng, wrong, seen = random.Random(n), [], 0
    for _ in range(9000):
        _, (a, b, c) = tris[rng.randrange(len(tris))]
        u, v = sorted((rng.random(), rng.random()))
        eye = Vector((rng.uniform(-14.5, 14.5), rng.uniform(2, 11), rng.uniform(-24.5, -3.5)))
        way = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        hit = tree.ray_cast(eye, way)
        if hit[2] is None or hit[0].z > 0.01:
            continue
        seen += 1
        # (a folha tem as duas faces no mesmo lugar: basta uma olhar para cá)
        if normals[hit[2]].dot(way) > 1e-6 and not any(normals[i].dot(way) < 0 for _, _, i, _ in tree.find_nearest_range(hit[0], 2e-3)):
            wrong.append((names[hit[2]], tuple(round(q, 1) for q in hit[0])))
    assert seen > 6000 and len(wrong) <= 0.004 * seen, (n, len(wrong), seen, wrong[:8])


@pytest.mark.parametrize("n", FLOORS)
def test_no_hole_to_the_void(rooms, layout, n):
    """De qualquer canto, todo olhar acaba numa face de frente, fora pelo vão do elevador (que a tela tapa)."""
    from mathutils import Vector

    tree, normals, _ = _tree(rooms[n])
    golden, bad, w, h = math.pi * (3 - math.sqrt(5)), [], layout["Lift"]["W"] / 2, layout["Lift"]["H"]
    for eye in EYES:
        for k in range(1200):
            y = 1 - 2 * (k + 0.5) / 1200
            r = math.sqrt(1 - y * y)
            way = Vector((r * math.cos(golden * k), y, r * math.sin(golden * k)))
            if way.z > 1e-6:
                t = -eye[2] / way.z
                if abs(eye[0] + way.x * t) <= w + 0.05 and eye[1] + way.y * t <= h + 0.05:
                    continue
            if _front(tree, normals, Vector(eye), way) is None:
                bad.append((eye, tuple(round(v, 2) for v in way)))
    assert len(bad) <= 0.001 * 1200 * len(EYES), (len(bad), bad[:8])


@pytest.mark.parametrize("n", FLOORS)
def test_a_hidden_wall_leaves_nothing_in_front_of_the_camera(rooms, layout, n):
    """A câmera passou para trás de uma parede: as peças dela somem, e o que sobra (a Casca_) não pode aparecer entre a câmera e a sala."""
    from mathutils import Vector

    room, deep, rng = layout["Room"], layout["Deep"], random.Random(5)
    for tag in ("Frente", "Esq", "Dir", "Fundo"):
        tree, normals, names = _tree(rooms[n], {name for name, _, _ in rooms[n] if tag in name})
        seen, rays = [], 1500
        for _ in range(rays):
            back, y = rng.uniform(1, 13), rng.uniform(4.5, 12.5)
            eye = {"Frente": (rng.uniform(-12, 12), y, back), "Esq": (room["X0"] - back, y, rng.uniform(-24, -4)), "Dir": (room["X1"] + back, y, rng.uniform(-24, -4)),
                   "Fundo": (rng.uniform(-14, 14), y, room["Z0"] - back)}[tag]
            goal = Vector((rng.uniform(-14, 14), rng.uniform(1, 9), rng.uniform(-24, -4)))
            hit = _front(tree, normals, Vector(eye), (goal - Vector(eye)).normalized())
            if hit and 0.05 < hit[0].y < room["H"] - 0.1:
                p = hit[0]
                if {"Frente": p.z > -deep, "Esq": p.x < room["X0"] + deep, "Dir": p.x > room["X1"] - deep, "Fundo": p.z < room["Z0"] + deep}[tag]:
                    seen.append((names[hit[1]], tuple(round(v, 1) for v in p)))
        assert len(seen) <= 0.05 * rays, (n, tag, len(seen), seen[:6])


@pytest.mark.parametrize("n", FLOORS)
def test_what_moves(rows, rooms, layout, n):
    """O ponto e o eixo de cada coisa são os que o HomeInside acha pela caixa dela; e, mexendo, ela não sai da parede nem desce do teto."""
    from mathutils import Matrix, Vector

    groups = {}
    for name, tris, _ in rooms[n]:
        if name.startswith(("Gira", "Balanca")):
            groups.setdefault("_".join(name.split("_")[:2]), []).extend(p for t in tris for p in t)
    spins = rows[f"AndarDentro{n}"].get("spin_axes") or {}
    assert groups and set(spins) == set(groups)
    room, deep = layout["Room"], layout["Deep"]
    for name, points in groups.items():
        low, high = [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]
        point, size = [(a + b) / 2 for a, b in zip(low, high)], [b - a for a, b in zip(low, high)]
        kind = name.split("_")[0]
        axis = {"Gira": (0, 1, 0), "Girax": (1, 0, 0), "Giraz": (0, 0, 1)}.get(kind) or ((1, 0, 0) if size[0] >= size[2] else (0, 0, 1))
        if kind == "Balanca":
            point[1] = high[1]
        assert spins[name]["point"] == pytest.approx(point, abs=0.02) and spins[name]["axis"] == pytest.approx(axis), name
        for deg in (-6, 6) if kind == "Balanca" else range(15, 360, 15):
            turn = Matrix.Translation(Vector(point)) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis)) @ Matrix.Translation(-Vector(point))
            for p in points[::3]:
                q = turn @ p
                wall = min(q.x - room["X0"], room["X1"] - q.x, q.z - room["Z0"], room["Z1"] - q.z)
                assert q.y >= room["H"] - deep - 0.25 or wall <= deep + 0.1, (name, deg, tuple(round(v, 1) for v in q))


@pytest.mark.parametrize("n", FLOORS)
def test_a_lamp_by_each_side_light(rooms, layout, n):
    """As quatro luzes dos lados (Lights) têm uma lâmpada desenhada na parede, na mesma linha."""
    bulbs = {tag: [(a + b + c) / 3 for name, tris, _ in rooms[n] if name.startswith("Luz_" + tag) for a, b, c in tris] for tag in ("Esq", "Dir")}
    for x, _, z, *_ in layout["Lights"]:
        if abs(x) > 10:
            assert min(abs(p.z - z) for p in bulbs["Esq" if x < 0 else "Dir"]) <= 4, (n, x, z)


def test_the_rooms_are_not_the_same_room(rooms):
    """Cada andar é um lugar: nenhuma sala divide mais que um terço das cores com outra."""
    colors = {n: {name.split("_")[-2] if name.endswith("_Neon") else name.split("_")[-1] for name, _, _ in parts} for n, parts in rooms.items()}
    for a in FLOORS:
        for b in FLOORS:
            if a < b:
                assert len(colors[a] & colors[b]) <= len(colors[a]) / 3, (a, b, colors[a] & colors[b])
