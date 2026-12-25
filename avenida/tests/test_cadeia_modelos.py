"""Os modelos da Delegacia da Avenida (art/blender/Cadeia.py): as medidas que as cenas usam (o ladrilho solto, as barras da janela, a porta que sobe, o
relógio, as duas faces de escrever), as juntas do Sargento Bigode, as ferramentas seguras pela origem, os tetos de triângulos, nada de verso
aparecendo de onde a câmera olha, e os ícones."""
import importlib
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402

sys.path.insert(0, BLENDER)
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")

COLHERES = ("ColherPau", "ColherFerro", "ColherOuro", "ColherDiamante")
# nome: (script, teto de triângulos, máximo de peças sem a Pivot)
MODELS = {"Cela": ("Cadeia", 9000, 118), "SargentoBigode": ("Cadeia", 4500, 30), "Serrote": ("Cadeia", 500, 8), "VaraAnzol": ("Cadeia", 500, 8),
          "ChaveDelegacia": ("Cadeia", 500, 2), "TampaFlor": ("Cadeia", 400, 12)}
MODELS |= {n: ("Cadeia", 500, 8) for n in COLHERES}
# de onde a câmera olha, no modelo que só existe por dentro: os pedaços de ar livre, de canto a canto (a cela, ao lado do beliche; o corredor, embaixo da luminária)
DENTRO = {"Cela": (((-2.4, 0.4, -5.6), (5.2, 8.0, 5.0)), ((-3.9, 0.7, -11.0), (3.6, 5.8, -7.0)))}
ICONES = ("prisao_fuga", "colher_pau", "colher_ferro", "colher_ouro", "colher_diamante")
_built = {}


def build(name, models=MODELS):
    """O modelo recém-desenhado (cada teste ganha o seu: o realize() gira a malha)."""
    pytest.importorskip("bpy")
    if not _built.get(name):
        for m in importlib.import_module(models[name][0]).build():
            _built.setdefault(m.name, []).append(m)
    return _built[name].pop()


def parts(name):
    return [p for p in rows()[name]["parts"] if p != "Pivot"]


def labels(name):
    return {p.split("_")[0] for p in parts(name)}


def points(m, *labels_):
    """Os vértices (studs, copiados: o modelo pode sumir antes) dos grupos com um destes rótulos (nenhum: todos), menos a Pivot."""
    return [v.co.copy() for g in m.groups.values() if g["label"] != "Pivot" and (not labels_ or g["label"] in labels_) for v in g["bm"].verts]


def box(pts):
    return [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]


def near(got, want, tol):
    return all(abs(a - b) <= tol for a, b in zip(got, want))


def largest(m, label):
    """A maior face de um rótulo: a que a tela escreve."""
    return max((f for g in m.groups.values() if g["label"] == label for f in g["bm"].faces), key=lambda f: f.calc_area())


def check_stats(name, models):
    script, limit, most = models[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py {script})"
    assert row["script"] == script + ".py" and row["pivot"] is True and "Pivot" in row["parts"]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (row["limit"], row["drawn"], row["triangles"])
    assert len(parts(name)) <= most and all(len(p.split("_")) in (2, 3) for p in parts(name)), (len(parts(name)), parts(name))
    assert row["part_centers"]["Pivot"] == [0, 0, 0]
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        assert re.search(rf"^\t{name} = \d+,", f.read().split("Config.Models = {")[1].split("\n}")[0], re.M), f"{name} falta no Config.Models"


def check_script(script, models):
    pytest.importorskip("bpy")
    import build_all

    assert script in build_all.SCRIPTS
    built = importlib.import_module(script).build()
    assert {m.name for m in built} == set(models)
    for m in built:
        now, row = m.stats(), rows()[m.name]
        assert now["triangles"] == row["drawn"], m.name
        for key in ("parts", "part_centers", "min", "max", "spin_axes", "slide_axes"):
            assert now.get(key) == row.get(key), (m.name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", m.name + ".fbx")) > 1000


def check_solid(name, m, inside=None):
    """O modelo exportado é o que o models.json diz e quase nenhum raio dá no verso de uma face (o Roblox não desenha o verso: ali apareceria um
    buraco). Os olhos ficam em volta dele ou, no que só existe por dentro, nas caixas de ar de `inside`."""
    import hidden
    from mathutils import Vector

    objects = m.realize()
    m.lighten(objects)
    count = sum(len(o.data.polygons) for o in objects)
    assert abs(count - rows()[name]["triangles"]) <= max(3, 0.005 * count), (count, rows()[name]["triangles"])
    triangles = [tuple(o.data.vertices[i].co.copy() for i in p.vertices) for o in objects if o.name != "Pivot" for p in o.data.polygons]
    soup = hidden.Soup(triangles)
    lo = Vector([min(p[k] for p in soup.points) for k in range(3)])
    hi = Vector([max(p[k] for p in soup.points) for k in range(3)])
    rng, back, total = random.Random(7), [], 0
    for _ in range(6000):
        if inside:
            x, y, z = (rng.uniform(a, b) for a, b in zip(*rng.choice(inside)))
            eye = Vector((x, -z, y))  # do quadro do Roblox para o do Blender
        else:
            way = Vector([rng.gauss(0, 1) for _ in range(3)]).normalized()
            if hidden.on_floor(name):
                way.z = abs(way.z)
            eye = (lo + hi) / 2 + way * (hi - lo).length * rng.uniform(0.7, 1.6)
        a, b, c = triangles[rng.randrange(len(triangles))]
        u, v = sorted((rng.random(), rng.random()))
        look = (a * u + b * (v - u) + c * (1 - v) - eye).normalized()
        where, _, index, _ = soup.tree.ray_cast(eye, look)
        if where is None:
            continue
        total += 1
        if look.dot(soup.normals[index]) > 0.02:
            back.append((round(where.x, 2), round(where.z, 2), round(-where.y, 2)))
    assert total > 5000 and len(back) <= 0.006 * total, f"{len(back)} de {total} raios no verso: {back[:12]}"


def check_icon(name):
    """256 x 256, fundo transparente, o desenho inteiro dentro do quadro, e o nome esperando a ID no AssetIds."""
    from PIL import Image

    with Image.open(os.path.join(HERE, "..", "art", "icons", name + ".png")) as im:
        assert im.size == (256, 256) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (255, 0), (0, 255), (255, 255)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 1 and y0 >= 1 and x1 <= 255 and y1 <= 255 and max(x1 - x0, y1 - y0) >= 200
    with open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8") as f:
        assert re.search(rf'^\t{name} = "', f.read(), re.M), f"{name} falta no AssetIds"


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    check_stats(name, MODELS)


def test_script_builds_what_models_json_says():
    check_script("Cadeia", MODELS)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    check_solid(name, build(name), DENTRO.get(name))


@pytest.mark.parametrize("name", ICONES)
def test_icons(name):
    check_icon(name)


# ---------------------------------------------------------------------------------------------------------------------------------- a cela


def test_cell_labels_and_moving_parts():
    """Os rótulos do contrato: a porta sobe, cada barra da janela sai sozinha, o ponteiro corre no meio do relógio."""
    assert {"Parede", "Piso", "Grade", "Barra1", "Barra2", "Barra3", "Ladrilho", "Beliche", "Poster", "Relogio", "Ponteiro", "Corredor", "Luminaria"} <= labels("Cela")
    row = rows()["Cela"]
    axes, slides = row["spin_axes"], row["slide_axes"]
    assert axes["Ponteiro"] == {"point": [5.8, 6.2, 0], "axis": [1, 0, 0]} or (near(axes["Ponteiro"]["point"], (5.8, 6.2, 0), 1e-6) and axes["Ponteiro"]["axis"] == [1, 0, 0])
    xs = []
    for i in range(3):
        x, y, z = axes[f"Barra{i + 1}"]["point"]
        assert (y, z) == (6, 5.9) and axes[f"Barra{i + 1}"]["axis"] == [0, 0, 1], i
        xs.append(x)
    assert xs == sorted(xs) and abs(sum(xs)) < 1e-6 and 0.7 <= xs[1] - xs[0] <= 1.1, "a do meio em (0, 6, 5,9), as outras dos lados"
    assert slides["Grade"]["direction"] == [0, 1, 0] and 7.5 <= slides["Grade"]["distance"] <= 9


def test_cell_room():
    """Por dentro 12 x 12 x 9, livre no meio; a porta fica do lado -Z e a parede do fundo do corredor em -12, com o lugar do Sargento vazio."""
    m = build("Cela")
    wall = [p for p in points(m, "Parede", "Teto") if p.z > -5.8]
    assert not [p for p in wall if abs(p.x) < 5.7 and p.z < 5.2 and 0.4 < p.y < 8.3], "a parede entra na cela"
    lo, hi = box(points(m, "Parede", "Piso", "Teto"))
    assert near((lo[0], hi[0]), (-6.2, 6.2), 0.25) and 9 <= hi[1] <= 9.7, (lo, hi)
    door = box(points(m, "Grade"))
    assert door[0][2] >= -7 and door[1][2] <= -5.9 and door[0][1] >= -0.05 and door[1][1] <= 8.2, door
    end = {round(f.calc_center_median().z, 2) for g in m.groups.values() if g["label"] == "Corredor" for f in g["bm"].faces if f.normal.z > 0.99 and f.calc_area() > 20}
    assert end == {-12.0} and box(points(m, "Corredor"))[1][2] <= -6, end
    assert not [p for p in points(m, "Corredor") if abs(p.x - 0.15) < 1.6 and -11.4 < p.z < -6.7 and 0.05 < p.y < 5], "o Sargento dorme ali"


def test_no_void_behind_the_hall():
    """A parede do fundo só tem o lado de dentro: a câmera que chega e que foge olha através dela, de longe. Nem numa tela de celular comprida nem
    numa de tablet aparece o vazio em volta do corredor."""
    pytest.importorskip("bpy")
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    m = build("Cela")
    pts, polys, normals = [], [], []
    for g in m.groups.values():
        for f in g["bm"].faces if g["label"] not in ("Pivot", "Grade", "Luminaria", "Lampada") else ():
            polys.append(list(range(len(pts), len(pts) + len(f.verts))))
            pts += [v.co.copy() for v in f.verts]
            normals.append(f.normal.copy())
    tree = BVHTree.FromPolygons(pts, polys)

    def seen(eye, way):
        for _ in range(12):
            hit, _, i, _ = tree.ray_cast(eye, way)
            if hit is None or way.dot(normals[i]) < 0:
                return hit is not None
            eye = hit + way * 0.002  # o verso não é desenhado: o olhar segue
        return False
    for eye, target, fov in (((1.6, 5.5, -21.6), (0.2, 3.9, -6), 38), ((-1.41, 3.81, -18.4), (0.3, 3.4, -6), 41), ((1.5, 5.2, -20.6), (0.4, 4.2, -6), 38)):
        front = (Vector(target) - Vector(eye)).normalized()
        right = front.cross(Vector((0, 1, 0))).normalized()
        up = right.cross(front)
        for aspect in (4 / 3, 16 / 9, 19.5 / 9):
            tall = math.tan(math.radians(fov if aspect > 1.5 else fov * 1.3) / 2)
            rays = [(front + right * (u / 20 * tall * aspect) + up * (v / 20 * tall)).normalized() for u in range(-19, 20, 2) for v in range(-19, 20, 2)]
            void = sum(not seen(Vector(eye), way) for way in rays)
            assert void <= 0.005 * len(rays), (eye, aspect, void, len(rays))


def test_loose_tile():
    """O ladrilho: 2,2 x 2,2 em (3, 0, 1), rente ao chão e um tico torto (é o solto), com o buraco de terra embaixo e nada em cima."""
    m = build("Cela")
    import bmesh
    from mathutils import Vector

    lo, hi = box(points(m, "Ladrilho"))
    assert near(lo[0:1] + lo[2:], (1.9, -0.1), 0.06) and near(hi[0:1] + hi[2:], (4.1, 2.1), 0.06) and abs(hi[1] - 0.06) <= 0.05, (lo, hi)
    hole = box(points(m, "Buraco"))
    assert hole[0][1] <= -1.5 and hole[1][1] <= -0.15 and hole[0][0] >= 1.2 and hole[1][0] <= 4.8, hole  # a beirada passa por baixo das lajes em volta
    rim = [f for g in m.groups.values() if g["label"] == "Buraco" for f in g["bm"].faces]
    for sx in (-1, 1):
        for sz in (-1, 1):  # nos quatro cantos do vão (o buraco é redondo, o ladrilho é quadrado) há terra, e não o vazio
            x, z = 3 + sx * 1.18, 1 + sz * 1.18
            assert any(bmesh.geometry.intersect_face_point(f, Vector((x, f.calc_center_median().y, z))) for f in rim if f.normal.y > 0.5), (x, z)
    over = [p for p in points(m) if 1.9 < p.x < 4.1 and -0.1 < p.z < 2.1 and 0.15 < p.y < 7]
    assert not over, over[:3]
    flower = box(points(build("TampaFlor")))
    assert near((flower[0][0], flower[0][2], flower[1][0], flower[1][2]), (-1.1, -1.1, 1.1, 1.1), 0.03) and 1.2 <= flower[1][1] <= 2.2, flower


def test_cell_clock_and_boards():
    """O relógio de 1,6 de raio com o ponteiro na frente do mostrador; e as faces lisas de escrever: a pedra dos risquinhos (-Z) e a lousa (-X)."""
    pytest.importorskip("bpy")
    import Cadeia

    m = build("Cela")
    dial = [p for p in points(m, "Relogio") if abs(p.z) <= 1.7 and p.y < 7.4]
    assert abs(max(math.hypot(p.y - 6.2, p.z) for p in dial if p.y > 5.6) - 1.62) <= 0.12
    hand = points(m, "Ponteiro")
    assert max(p.x for p in hand) <= 5.76 and min(p.x for p in hand) >= 5.2 and max(math.hypot(p.y - 6.2, p.z) for p in hand) <= 1.3
    assert max(hand, key=lambda p: math.hypot(p.y - 6.2, p.z)).y > 7, "parado nas doze"
    (rx, ry, rz), (w, h) = Cadeia.RISCOS
    stone = largest(m, "Riscos")
    c = stone.calc_center_median()
    assert stone.normal.z < -0.999 and near(c, (rx, ry, rz), 0.06) and stone.calc_area() >= 0.95 * w * h, (tuple(c), stone.calc_area())
    (px, py, pz), (w, h) = Cadeia.PLACA
    board = largest(m, "Lousa")
    c = board.calc_center_median()
    assert board.normal.x < -0.999 and near(c, (px, py, pz), 0.06) and board.calc_area() >= 0.95 * w * h, (tuple(c), board.calc_area())


# ------------------------------------------------------------------------------------------------------------------------------- o Sargento


def test_sergeant():
    """Deitado, o focinho para +Z, com as juntas do contrato dentro (ou na beirada) da peça que cada uma gira."""
    pytest.importorskip("bpy")
    import Cadeia

    want = {"Corpo", "Cabeca", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Rabo", "Quepe", "Chave"}
    assert labels("SargentoBigode") == want == set(Cadeia.JUNTAS)
    axes, m = rows()["SargentoBigode"]["spin_axes"], build("SargentoBigode")
    for label, (p, axis) in Cadeia.JUNTAS.items():
        assert near(axes[label]["point"], p, 1e-3) and axes[label]["axis"] == list(axis), label
        lo, hi = box(points(m, label))
        assert all(lo[k] - 0.12 <= p[k] <= hi[k] + 0.12 for k in range(3)), (label, p, lo, hi)
    for label in ("Olho", "Orelha"):  # E é a esquerda dele, que olha para +Z: +X
        assert axes[label + "E"]["point"][0] > axes[label + "D"]["point"][0]
    lo, hi = box(points(m))
    assert 4.1 <= hi[2] - lo[2] <= 4.5 and 2.3 <= hi[0] - lo[0] <= 2.7 and -0.06 <= lo[1] <= 0.05 and hi[1] <= 2.8, (lo, hi)
    assert max(points(m), key=lambda p: p.z).z > 2 and box(points(m, "Rabo"))[0][2] < -1.9


def test_sergeant_opens_the_eyes():
    """Com a pálpebra girada OLHO_ABRE graus, a pupila (que é da cabeça) fica descoberta; dormindo, fica inteira debaixo dela."""
    pytest.importorskip("bpy")
    import Cadeia
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    m = build("SargentoBigode")
    for label in ("OlhoE", "OlhoD"):
        at = Vector(Cadeia.JUNTAS[label][0])
        faces = [[v.co.copy() for v in f.verts] for g in m.groups.values() if g["label"] == label for f in g["bm"].faces]
        ink = [v.co.copy() for g in m.groups.values() if g["label"] == "Cabeca" and tuple(g["color"]) == tuple(Cadeia.TINTA) for v in g["bm"].verts
               if abs(v.co.x - at.x) < 0.22 and abs(v.co.y - at.y) < 0.2 and v.co.z > at.z + 0.1]
        assert len(ink) > 4, label
        for turn, covered in ((0, True), (Cadeia.OLHO_ABRE, False)):
            spin = Matrix.Rotation(math.radians(turn), 4, "X")
            pts, polys = [], []
            for f in faces:
                polys.append(list(range(len(pts), len(pts) + len(f))))
                pts += [at + spin @ (p - at) for p in f]
            tree = BVHTree.FromPolygons(pts, polys)
            far = Vector((0, 0.3, 4))  # quem olha está na frente dele, um pouco acima
            hit = sum(tree.ray_cast(p + far, -far.normalized(), far.length - 0.004)[0] is not None for p in ink)
            assert (hit == len(ink)) if covered else (hit <= 0.35 * len(ink)), (label, turn, hit, len(ink))


# ---------------------------------------------------------------------------------------------------------------------------- as ferramentas


@pytest.mark.parametrize("name", COLHERES)
def test_spoons(name):
    """1,9 de comprimento, o cabo para +Y passando pela mão (a origem) e a concha embaixo, com o fundo para +Z."""
    m = build(name)
    lo, hi = box(points(m))
    assert 1.85 <= hi[1] - lo[1] <= 2.05 and lo[1] < -1.2 and hi[1] > 0.6 and abs(hi[0] + lo[0]) <= 0.1, (lo, hi)
    grip = [p for p in points(m) if abs(p.y) <= 0.16]
    assert grip and max(math.hypot(p.x, p.z) for p in grip) <= 0.3, "a mão fecha em volta da origem"
    bowl = box([p for p in points(m) if p.y < -0.7])
    assert 0.55 <= bowl[1][0] - bowl[0][0] <= 0.75 and bowl[1][2] >= 0.14, bowl


def test_other_tools():
    """Serrote e vara: a mão na origem, a ponta para -Z; o anzol pega a argola em ANZOL. A chave pende da argola."""
    pytest.importorskip("bpy")
    import Cadeia

    saw = box(points(build("Serrote")))
    assert -2.5 <= saw[0][2] <= -2.2 and 0.05 <= saw[1][2] <= 0.3, saw
    m = build("VaraAnzol")
    rod = box(points(m))
    assert 0.5 <= rod[1][2] <= 0.8 and -5.05 <= rod[0][2] <= -4.75, rod
    assert Cadeia.ANZOL == (0.0, -0.32, -4.7) and min((p - m_).length for m_ in [type(points(m)[0])(Cadeia.ANZOL)] for p in points(m)) <= 0.12
    key = box(points(build("ChaveDelegacia")))
    assert -1.5 <= key[0][1] <= -1.35 and abs(key[1][1]) <= 0.08 and key[1][0] > 0.3, key
