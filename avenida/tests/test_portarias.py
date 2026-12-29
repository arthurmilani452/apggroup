"""A portaria do prédio (art/blender/Portarias.py), uma por minério da Pedra em diante: o peso, os rótulos por passo, e o que outras coisas do jogo ocupam
nela: o vão e o giro da porta, a parede lisa dos pistões e da luz do gato, o lugar da sirene no telhado; e as lâmpadas dentro do vidro."""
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

LEVELS = range(2, 9)
TRIS, PARTS = 2600, 14
FACE = -0.05
# o que tem de estar vazio: nome -> (x0, x1, y0, y1, z0, z1)
EMPTY = {
    "o vão da porta": (-2.09, 2.09, 0.42, 6.74, -0.62, 3.2),
    "o hall": (-2.4, 2.3, 0.42, 6.74, -5.2, -0.6),
    "a frente, abaixo da marquise": (-7.6, 4.8, 0.0, 8.5, 0.305, 3.2),
    "os pistões, à esquerda da porta": (-6.9, -2.65, 0.76, 6.6, FACE + 0.02, 1.4),
    "os pistões, à direita da porta": (2.65, 4.0, 0.76, 6.6, FACE + 0.02, 1.4),
    "a luz do gato": (-7.45, -4.5, 5.9, 8.5, FACE + 0.02, 1.0),
    "o fio da luz do gato": (-7.6, -7.2, 0.76, 6.0, FACE + 0.02, 1.0),
    "a sirene": (-6.5, -4.7, 10.52, 12.3, -2.5, -0.7),
}


def _steps(n):
    """Quantos níveis tem o minério n (Shared/LevelBook)."""
    with open(os.path.join(SHARED, "LevelBook.luau"), encoding="utf-8") as f:
        starts = [int(v) for v in re.findall(r'Id = "\w+", From = (\d+)', f.read())] + [31]
    return starts[n] - starts[n - 1]


def _rows():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


_BUILT = {}


def _model(n):
    """O modelo como desenhado: rótulo -> triângulos (três pontos cada), no frame da porta."""
    pytest.importorskip("bpy")
    if not _BUILT:
        import Portarias
        from mathutils.geometry import tessellate_polygon

        for m in Portarias.build():
            rows = _BUILT.setdefault(int(m.name[-1]), {})
            for g in m.groups.values():
                for f in g["bm"].faces:
                    f.normal_update()
                    ps = [v.co.copy() for v in f.verts]
                    tris = [(ps[0], ps[k], ps[k + 1]) for k in range(1, len(ps) - 1)]
                    if len(ps) > 4:
                        tris = [tuple(ps[i] for i in t) for t in tessellate_polygon([ps])]
                        tris = [t if (t[1] - t[0]).cross(t[2] - t[0]).dot(f.normal) >= 0 else (t[0], t[2], t[1]) for t in tris]
                    rows.setdefault(g["label"], []).extend(tris)
    return _BUILT[n]


def _tris(n, *labels):
    return [t for label, ts in _model(n).items() if label != "Pivot" and (not labels or label in labels) for t in ts]


def _tree(tris):
    from mathutils.bvhtree import BVHTree

    pts = [p for t in tris for p in t]
    return BVHTree.FromPolygons(pts, [(i, i + 1, i + 2) for i in range(0, len(pts), 3)], epsilon=0.0)


def _box(x0, x1, y0, y1, z0, z1):
    from mathutils.bvhtree import BVHTree

    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    return BVHTree.FromPolygons(v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], epsilon=0.0)


@pytest.mark.parametrize("n", LEVELS)
def test_names_and_budget(n):
    row = _rows()[f"Portaria{n}"]
    assert row["script"] == "Portarias.py" and row["pivot"] is True
    assert row["triangles"] <= TRIS and row["drawn"] <= row["limit"], (row["triangles"], row["drawn"])
    parts = [p for p in row["parts"] if p != "Pivot"]
    assert len(parts) <= PARTS, parts
    assert all(re.fullmatch(r"(P[234]_)?[A-Z][A-Za-z]*_[0-9A-F]{6}(_Metal)?", p) for p in parts), parts
    assert {"Cor_FFFFFF", "Vidro_D6ECFF", "Lampada_FFE08A"} <= set(parts), parts  # o que o jogo pinta, deixa transparente e acende
    assert {int(p[1]) for p in parts if re.match(r"P\d_", p)} == set(range(2, _steps(n) + 1)), "cada passo do minério mostra alguma coisa nova"
    import build_all

    assert "Portarias" in build_all.SCRIPTS


@pytest.mark.parametrize("n", LEVELS)
def test_stays_in_its_place(n):
    pts = [p for t in _tris(n) for p in t]
    assert max(abs(p.x) for p in pts) <= 10.2 and min(p.y for p in pts) >= -0.1 and 13 <= max(p.y for p in pts) <= 16.4, n
    assert -5.95 <= min(p.z for p in pts) <= -5.65 and max(p.z for p in pts) <= 3.0, n
    # (a varanda do Predio2 começa em x = 11,1 e o peitoril da janela dele sai até z = -4,5)
    assert all(p.z > -4.4 for p in pts if abs(p.x) > 7.6), (n, "encosta na janela do prédio")
    assert all(max(abs(p.x) for p in t) <= 4.75 for t in _tris(n) if min(p.y for p in t) > 10.55 and max(p.z for p in t) < -2.0), (n, "o emblema fica no meio")


@pytest.mark.parametrize("n", LEVELS)
def test_what_the_game_needs_empty_is_empty(n):
    tree = _tree(_tris(n))
    pts = [p for t in _tris(n) for p in t]
    for name, box in EMPTY.items():
        x0, x1, y0, y1, z0, z1 = box
        assert not tree.overlap(_box(*box)), (n, name)
        assert not [p for p in pts if x0 < p.x < x1 and y0 < p.y < y1 and z0 < p.z < z1], (n, name)


@pytest.mark.parametrize("n", LEVELS)
def test_the_wall_and_the_roof_are_flat_where_things_lean(n):
    """Atrás dos pistões e da luz do gato há parede, em z = -0,05; debaixo da sirene há telhado, em y = 10,5."""
    from mathutils import Vector

    tree = _tree(_tris(n))
    spots = [(x, y) for x in (-6.8, -5.5, -4.2, -2.8, 2.8, 3.9) for y in (0.9, 2.5, 4.2, 6.3)] + [(x, y) for x in (-7.3, -6.0, -4.6) for y in (6.0, 7.2, 8.4)]
    for x, y in spots:
        hit = tree.ray_cast(Vector((x, y, 0.25)), Vector((0, 0, -1)))
        assert hit[0] is not None and abs(hit[0].z - FACE) < 1e-3 and hit[1].z > 0.99, (n, x, y, hit[0])
    for x in (-6.3, -5.6, -4.9):
        for z in (-2.3, -1.6, -0.9):
            hit = tree.ray_cast(Vector((x, 12.0, z)), Vector((0, -1, 0)))
            assert hit[0] is not None and abs(hit[0].y - 10.5) < 1e-3, (n, x, z, hit[0])


_DOOR = []


def _door():
    """A folha de verdade (o modelo Porta), em pontos, no frame dela (o meio da folha)."""
    if not _DOOR:
        import bpy
        from mathutils import Matrix, Vector

        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(BLENDER, "out", "Porta.fbx"))
        turn = Matrix.Rotation(math.pi, 4, "Z")  # (o FBX sai girado: ROBLOX_IMPORT_TURN)
        for o in bpy.data.objects:
            if o.type == "MESH" and not o.name.startswith("Pivot"):
                pts = [turn @ (o.matrix_world @ v.co) * 100 for v in o.data.vertices]
                _DOOR.append(([Vector((p.x, p.z, -p.y)) for p in pts], [tuple(p.vertices) for p in o.data.polygons]))
    return _DOOR


@pytest.mark.parametrize("n", LEVELS)
def test_the_door_swings_free(n):
    """A folha gira para dentro na dobradiça da esquerda, de fechada a escancarada, sem encostar em nada."""
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    tree = _tree(_tris(n))
    size = [max(p[k] for ps, _ in _door() for p in ps) - min(p[k] for ps, _ in _door() for p in ps) for k in range(3)]
    assert size[0] == pytest.approx(4.02, abs=0.05) and size[1] == pytest.approx(5.96, abs=0.05), size
    middle, hinge = Vector((0, 0.35 + 0.05 + 3.0, FACE - 0.35)), Vector((-2.0, 0, FACE - 0.35))
    for a in range(0, 96, 12):
        pose = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(a), 4, "Y") @ Matrix.Translation(middle - hinge)
        if a:
            assert (pose @ Vector((2.0, 0, 0))).z < middle.z - 0.3, "gira para dentro"
        for ps, faces in _door():
            assert not tree.overlap(BVHTree.FromPolygons([pose @ p for p in ps], faces, epsilon=0.0)), (n, a)


@pytest.mark.parametrize("n", LEVELS)
def test_the_lamp_is_inside_the_glass(n):
    import Portarias

    _model(n)
    x, y, z = Portarias.LAMPS[n]
    assert 5.7 <= x <= 6.8 and 8.8 <= y <= 10.0 and 0.3 < z < 3, (n, (x, y, z))
    glass = [p for t in _tris(n, "Vidro") for p in t if p.x > 0]
    bulb = [p for t in _tris(n, "Lampada") for p in t if p.x > 4]
    assert min(p.y for p in glass) >= 8.5 and max(p.y for p in glass) <= 10.2, n
    for ps in (glass, bulb):
        for k, v in enumerate((x, y, z)):
            assert min(p[k] for p in ps) < v < max(p[k] for p in ps), n
    for k in range(3):
        assert min(p[k] for p in glass) < min(p[k] for p in bulb) and max(p[k] for p in bulb) < max(p[k] for p in glass), (n, "a lâmpada fura o vidro")
    assert not [p for t in _tris(n, "Vidro") for p in t if abs(p.x) < 4]


@pytest.mark.parametrize("n", LEVELS)
def test_each_step_shows_from_the_plaza(n):
    from mathutils import Vector

    owner = [(label, t) for label in _model(n) if label != "Pivot" for t in _tris(n, label)]
    tree, seen = _tree([t for _, t in owner]), {}
    for eye in ((0, 16, 110), (45, 20, 100)):
        for i in range(130):
            for j in range(90):
                at = Vector((-10.5 + 21 * i / 129, 0.2 + 16.2 * j / 89, 0))
                hit = tree.ray_cast(Vector(eye), (at - Vector(eye)).normalized())
                if hit[2] is not None:
                    label = owner[hit[2]][0]
                    seen[label[:2] if re.match(r"P\d_", label) else label] = seen.get(label[:2] if re.match(r"P\d_", label) else label, 0) + 1
    total = sum(seen.values())
    for step in range(2, _steps(n) + 1):
        assert seen.get(f"P{step}", 0) >= 0.008 * total, (n, step, seen)
    assert seen.get("Cor", 0) >= 0.012 * total, (n, "a cor do terreno aparece de longe", seen)


@pytest.mark.parametrize("n", LEVELS)
def test_no_face_is_inside_out(n):
    """O Roblox só desenha a frente da face. Da rua e de dentro do hall, o que se vê primeiro é sempre a frente, em qualquer passo."""
    from mathutils import Vector

    for step in range(1, _steps(n) + 1):
        tris = _tris(n, *[label for label in _model(n) if not (re.match(r"P\d_", label) and int(label[1]) > step)])
        normals = [(b - a).cross(c - a) for a, b, c in tris]
        rng, tree, wrong, seen = random.Random(n), _tree(tris), [], 0
        for k in range(2600):
            a, b, c = tris[rng.randrange(len(tris))]
            u, v = sorted((rng.random(), rng.random()))
            aim = a * u + b * (v - u) + c * (1 - v)
            eye = Vector((rng.uniform(-2, 2), rng.uniform(1, 6), rng.uniform(-5, -0.8))) if k % 6 == 0 else Vector((rng.uniform(-40, 40), rng.uniform(2, 30), rng.uniform(6, 80)))
            way = (aim - eye).normalized()
            hit = tree.ray_cast(eye, way)
            if hit[2] is not None and not (hit[0].z < -5.4 or abs(eye.x) < 3 and eye.z < 0 and hit[0].z > 0):
                seen += 1
                if normals[hit[2]].dot(way) > 1e-9:
                    wrong.append(tuple(round(q, 1) for q in hit[0]))
        assert len(wrong) <= 0.004 * seen, (n, step, len(wrong), seen, wrong[:6])


def test_the_game_uses_the_numbers_of_the_models():
    """O Shared/LevelBook.Porch: as lâmpadas e a luz do hall no lugar certo, e a caixa que segura o corpo dentro da coluna do modelo."""
    import Portarias

    with open(os.path.join(SHARED, "LevelBook.luau"), encoding="utf-8") as f:
        porch = re.search(r"\n\tPorch = \{(.+?)\n\t\},\n", f.read(), re.S).group(1)

    def rows(name):
        block = re.search(rf"\b{name} = \{{(.+?)\}},? ?\}}", porch, re.S).group(1)
        return {int(n): [float(v) for v in body.split(",")] for n, body in re.findall(r"\[(\d)\] = \{ ([^}]+?) ?(?:\}|$)", block)}

    lamps, sides = rows("Lamps"), rows("Sides")
    assert [float(v) for v in re.search(r"Hall = \{ ([^}]+) \}", porch).group(1).split(",")] == list(Portarias.HALL)
    reach = [float(v) for v in re.search(r"Side = \{ ([^}]+) \}", porch).group(1).split(",")]
    for n in LEVELS:
        _model(n)
        assert lamps[n] == pytest.approx(Portarias.LAMPS[n]), n
        x, z, half, top = sides[n]
        points = [p for label in _model(n) if not label.startswith("P") or not label[1].isdigit() for t in _tris(n, label) for p in t]
        column = [p for p in points if p.x > 7.6 and 0.5 < p.y < top]
        assert column and min(p.x for p in column) - 0.15 <= x - half and x + half <= max(p.x for p in column) + 0.15, n
        assert min(p.z for p in column) - 0.3 <= z - half and z + half <= max(p.z for p in column) + 0.3, n
        assert max(p.y for p in points if abs(p.x - x) < 1.4) >= top - 0.3, n
        wide = [p for label in _model(n) for t in _tris(n, label) for p in t]
        assert max(abs(p.x) for p in wide) <= reach[0] + 0.05, n
