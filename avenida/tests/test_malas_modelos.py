"""Os modelos da mala trancada (art/blender/Malas.py e MalasAchados.py): as medidas que o jogo usa (os lugares do tampo, os ganchos do painel, a
mala que cabe no lugar dela), os rótulos que a tela mexe, a dobradiça e as juntas do Zé Gazua, os tetos de triângulos, nada de face que
ninguém vê nem de verso aparecendo, e os ícones."""
import importlib
import itertools
import math
import os
import random
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_blender_models import BLENDER, rows  # noqa: E402

sys.path.insert(0, BLENDER)

MALAS = {"MalaComum": 1, "MalaRara": 2, "MalaEpica": 3, "MalaLendaria": 3}  # quantos cadeados
ACHADOS = ("MeiaDaSorte", "CanecaDoChefe", "DentaduraDeOuro", "PatoReal", "PerucaDoPrefeito", "ChuleEngarrafado", "OvoFritoDeCristal", "CoxinhaDeDiamante")
FERRAMENTAS = ("GazuaFerro", "GazuaMartelo", "GazuaEstetoscopio")
# nome: (script, teto de triângulos, máximo de peças sem a Pivot)
MODELS = {"MalaBancada": ("Malas", 5000, 36), "ZeGazua": ("Malas", 5000, 50)}
MODELS |= {n: ("Malas", 1800, 34) for n in MALAS}
MODELS |= {"Achado" + n: ("MalasAchados", 1200, 14) for n in ACHADOS}
MODELS |= {n: ("MalasAchados", 500, 6) for n in FERRAMENTAS}
LUGARES = ((-2.7, 2.9, 0.9), (0.0, 2.9, 0.9), (2.7, 2.9, 0.9))  # as malas no tampo
ZE = (2.7, 2.1)  # ele anda de -2,7 a 2,7 em x, em z = 2,1
OLHO = (9.3, -16.7)  # (y, z) da câmera do jogo de quem está na frente da bancada
_built = {}


def _build(name):
    """O modelo recém-desenhado (cada teste ganha o seu: o realize() gira a malha)."""
    pytest.importorskip("bpy")
    if not _built.get(name):
        for m in importlib.import_module(MODELS[name][0]).build():
            _built.setdefault(m.name, []).append(m)
    return _built[name].pop()


def _parts(name):
    return [p for p in rows()[name]["parts"] if p != "Pivot"]


def _labels(name):
    return {p.split("_")[0] for p in _parts(name)}


def _points(m, *labels):
    """Os vértices (studs, copiados: o modelo pode sumir antes) dos grupos com um destes rótulos (nenhum: todos), menos a Pivot."""
    return [v.co.copy() for g in m.groups.values() if g["label"] != "Pivot" and (not labels or g["label"] in labels) for v in g["bm"].verts]


def _box(points):
    return [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    script, limit, parts = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py {script})"
    assert row["script"] == script + ".py" and row["pivot"] is True and "Pivot" in row["parts"]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit, (row["limit"], row["drawn"], row["triangles"])
    assert len(_parts(name)) <= parts and all(len(p.split("_")) in (2, 3) for p in _parts(name)), (len(_parts(name)), _parts(name))
    assert row["part_centers"]["Pivot"] == [0, 0, 0]


@pytest.mark.parametrize("script", ["Malas", "MalasAchados"])
def test_script_builds_what_models_json_says(script):
    pytest.importorskip("bpy")
    import build_all

    assert script in build_all.SCRIPTS
    built = importlib.import_module(script).build()
    assert {m.name for m in built} == {n for n, (s, _, _) in MODELS.items() if s == script}
    for m in built:
        now, row = m.stats(), rows()[m.name]
        assert now["triangles"] == row["drawn"], m.name
        for key in ("parts", "part_centers", "min", "max", "spin_axes", "slide_axes"):
            assert now.get(key) == row.get(key), (m.name, key)
        assert os.path.getsize(os.path.join(BLENDER, "out", m.name + ".fbx")) > 1000


@pytest.mark.parametrize("name", sorted(MALAS))
def test_suitcase_fits_its_place(name):
    """Até 2,3 de largura, 1,1 de fundo e 1,7 de altura, em pé no tampo, com a alça para cima."""
    lo, hi = _box(_points(_build(name)))
    assert hi[0] - lo[0] <= 2.3 and hi[2] - lo[2] <= 1.1 and 1.2 <= hi[1] <= 1.7, (lo, hi)
    assert -0.02 <= lo[1] <= 0.1 and abs(hi[0] + lo[0]) <= 0.2, (lo, hi)
    alca = _box(_points(_build(name), "Alca"))
    assert alca[1][1] >= hi[1] - 0.06 and abs(alca[0][0] + alca[1][0]) < 0.02, "a alça em cima, no meio"


@pytest.mark.parametrize("name", sorted(MALAS))
def test_suitcase_labels_and_hinges(name):
    """A tela abre a Tampa na dobradiça (atrás, em cima), solta os cadeados um a um e acende o Brilho."""
    want = {"Corpo", "Tampa", "Alca", "Brilho"} | {f"Cadeado{i + 1}" for i in range(MALAS[name])} | ({"Corrente"} if name == "MalaEpica" else set())
    assert _labels(name) == want
    assert {p.split("_")[2:][0] for p in _parts(name) if p.startswith("Brilho_")} == {"Neon"}
    axes = rows()[name]["spin_axes"]
    assert set(axes) == {"Tampa", "Alca"} | {k for k in want if k.startswith("Cadeado")}
    m = _build(name)
    x, y, z = axes["Tampa"]["point"]
    lid, body = _points(m, "Tampa"), _points(m, "Corpo")
    assert axes["Tampa"]["axis"] == [1, 0, 0] and x == 0 and z >= 0.36
    assert abs(min(p.y for p in lid if p.z > z - 0.1) - y) <= 0.06 and max(p.y for p in body if p.z > z - 0.1) <= y + 0.08
    # aberta 105 graus para trás, a tampa não entra na caixa nem no tampo da bancada
    a = math.radians(105)
    turned = [(p.y - y, p.z - z) for p in lid]
    turned = [(u * math.cos(a) - v * math.sin(a) + y, u * math.sin(a) + v * math.cos(a) + z) for u, v in turned]
    inside = [(u, v) for u, v in turned if v < z - 0.1 and u < y - 0.03]
    assert not inside and min(u for u, _ in turned) > 0, inside[:5]
    # cada cadeado pendura na argola dele, na frente
    for i in range(MALAS[name]):
        px, py, pz = axes[f"Cadeado{i + 1}"]["point"]
        lock = _points(m, f"Cadeado{i + 1}")
        assert pz < -0.36 and abs(max(p.y for p in lock) - py) <= 0.08 and abs(sum(p.x for p in lock) / len(lock) - px) <= 0.05, i


def test_locks_from_the_viewers_left():
    """Cadeado1 é o da esquerda de quem olha (+X)."""
    for name, n in MALAS.items():
        xs = [rows()[name]["spin_axes"][f"Cadeado{i + 1}"]["point"][0] for i in range(n)]
        assert xs == sorted(xs, reverse=True), name


def test_bench_measures():
    """Largura 8, fundo 3,2, o tampo liso em y = 2,9 nos três lugares e o caminho do Zé livre, do chão até a cabeça."""
    m = _build("MalaBancada")
    lo, hi = _box(_points(m))
    assert -4.1 <= lo[0] <= -3.9 and 3.9 <= hi[0] <= 4.1 and -0.3 <= lo[2] <= 0 and 3.1 <= hi[2] <= 3.25 and 11 <= hi[1] <= 12, (lo, hi)
    assert {"Placa", "Letreiro", "Painel", "Gaveta"} <= _labels("MalaBancada")
    for x, y, z in LUGARES:
        top = [p.y for p in _points(m) if abs(p.x - x) <= 1.2 and abs(p.z - z) <= 0.6 and p.y < 5]
        assert abs(max(top) - y) <= 0.02, (x, max(top))
    ze = _box(_points(_build("ZeGazua")))
    way = [p for p in _points(m) if abs(p.x) <= ZE[0] + 1 and 1.75 <= p.z <= ze[1][2] + ZE[1] - 0.1 and 0.1 < p.y < ze[1][1]]
    assert not way, way[:3]


def test_ze_shows_from_the_waist_up():
    """Do olho de quem joga, parado bem atrás de qualquer mala ele aparece da cintura para cima (a mala e a alça não tapam nem 6% dele), e a cabeça
    não tapa os achados da fileira de baixo."""
    pytest.importorskip("bpy")
    import Malas
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    eye = Vector((0, *OLHO))
    ze = [p + Vector((0, 0, ZE[1])) for p in _points(_build("ZeGazua"))]
    bust = [p for p in ze if p.y >= 2.35 + Malas.CAIXOTE]
    for name in sorted(MALAS):
        m = _build(name)
        faces = [[v.co + Vector(LUGARES[1]) for v in f.verts] for g in m.groups.values() if g["label"] != "Pivot" for f in g["bm"].faces]
        ends = list(itertools.accumulate((len(f) for f in faces), initial=0))
        tree = BVHTree.FromPolygons([p for f in faces for p in f], [range(a, b) for a, b in zip(ends, ends[1:])])
        behind = [p for p in bust if tree.ray_cast(eye, (p - eye).normalized(), (p - eye).length - 0.01)[0] is not None]
        assert len(behind) <= 0.06 * len(bust), (name, len(behind), len(bust))
    shade = max(p.y + (p.y - eye.y) / (p.z - eye.z) * (2.6 - p.z) for p in ze)
    assert shade <= min(y for _, y, _ in Malas.GANCHOS) - 0.6, shade


def test_bench_hooks_and_sign():
    """Os oito ganchos (a fileira de cima primeiro) e as duas faces lisas e retas, de frente para -Z: a Placa da contagem e o Letreiro do nome."""
    pytest.importorskip("bpy")
    import Malas

    assert Malas.GANCHOS == [(x, y, 3.0) for y in (9.0, 7.4) for x in (-3, -1, 1, 3)]
    m = _build("MalaBancada")
    points = _points(m)
    for x, y, z in Malas.GANCHOS:
        near = [p for p in points if abs(p.x - x) < 0.1 and abs(p.y - y) < 0.2 and p.z < z - 0.05]
        assert near and min(p.z for p in near) >= z - 0.35, (x, y)
    for label, ((px, py, pz), (w, h)) in (("Placa", Malas.PLACA), ("Letreiro", Malas.LETREIRO)):
        assert [p.split("_")[2:] for p in _parts("MalaBancada") if p.startswith(label + "_")] == [[]], "uma cor só, sem metal nem brilho"
        sign = [f for g in m.groups.values() if g["label"] == label for f in g["bm"].faces]
        face = max(sign, key=lambda f: f.calc_area())
        assert face.normal.z < -0.999 and all(abs(v.co.z - pz) < 1e-3 for v in face.verts), label
        c = face.calc_center_median()
        assert abs(c.x - px) < 0.02 and abs(c.y - py) < 0.02 and face.calc_area() >= 0.95 * w * h, label
        # nada na frente do texto
        over = [p for g in m.groups.values() if g["label"] != label for p in (v.co for v in g["bm"].verts) if abs(p.x - px) < w / 2 and abs(p.y - py) < h / 2 and p.z < pz + 0.01]
        assert not over, (label, over[:3])
    drawer = rows()["MalaBancada"]["slide_axes"]["Gaveta"]
    assert drawer["direction"] == [0, 0, -1] and 0.6 <= drawer["distance"] <= 1


def test_ze_joints():
    """As juntas do contrato, cada uma dentro (ou na beirada) da peça que ela gira; ele em pé no chão, sem passar da mala."""
    pytest.importorskip("bpy")
    import Malas

    want = {"Corpo", "Cabeca", "OlhoE", "OlhoD", "OrelhaE", "OrelhaD", "BracoE", "BracoD", "Rabo", "Lanterna"}
    assert set(Malas.JUNTAS) == want and _labels("ZeGazua") == want | {"Banquinho"}
    axes = rows()["ZeGazua"]["spin_axes"]
    m = _build("ZeGazua")
    for label, ((x, y, z), axis) in Malas.JUNTAS.items():
        assert axes[label]["point"] == [x, round(y + Malas.CAIXOTE, 4), z] and axes[label]["axis"] == list(axis), label
        lo, hi = _box(_points(m, label))
        assert all(lo[k] - 0.1 <= axes[label]["point"][k] <= hi[k] + 0.1 for k in range(3)), (label, lo, hi)
    # E é a esquerda dele (-X)
    for label in ("Olho", "Orelha", "Braco"):
        assert axes[label + "E"]["point"][0] < 0 < axes[label + "D"]["point"][0]
    lo, hi = _box(_points(m))
    assert -0.02 <= lo[1] <= 0.1 and lo[2] >= -0.85 and hi[2] <= 0.9, (lo, hi)
    head = max(p.y for p in _points(m, "Cabeca"))
    assert 6.4 <= head <= 6.8 and hi[1] <= 6.9, (head, hi[1])


@pytest.mark.parametrize("name", ["Achado" + n for n in ACHADOS])
def test_finds_hang_on_the_hook(name):
    """Até 1,3 de lado, no meio do prato, com as costas em z = 0 (a face do prato)."""
    lo, hi = _box(_points(_build(name)))
    assert hi[0] - lo[0] <= 1.3 and hi[1] - lo[1] <= 1.3 and max(-lo[0], hi[0], -lo[1], hi[1]) <= 0.68, (lo, hi)
    assert -0.9 <= lo[2] <= -0.3 and -0.03 <= hi[2] <= 0.02, (lo, hi)


@pytest.mark.parametrize("name", FERRAMENTAS)
def test_tools_are_held_by_the_origin(name):
    """O cabo passa pela origem (em pé; no estetoscópio, deitado em Z): a pata fecha em volta dele."""
    m = _build(name)
    lo, hi = _box(_points(m))
    assert lo[1] < 0 < hi[1] and hi[1] - lo[1] <= 1.7, (lo, hi)
    along, side = ("z", "y") if name == "GazuaEstetoscopio" else ("y", "z")
    grip = [p for p in _points(m) if abs(getattr(p, along)) <= 0.12]
    assert grip and max(math.hypot(p.x, getattr(p, side)) for p in grip) <= 0.16


@pytest.mark.parametrize("name", sorted(MODELS))
def test_light_and_solid(name):
    """O modelo exportado não tem face que ninguém vê e, de fora, quase nenhum raio dá no verso de uma face (o Roblox não desenha o verso:
    ali apareceria um buraco)."""
    m = _build(name)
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
            back.append(tuple(round(k, 2) for k in where))
    assert total > 5000 and len(back) <= 0.006 * total, f"{len(back)} de {total} raios no verso: {back[:12]}"


@pytest.mark.parametrize("name", [n for n in ("mala_comum", "mala_rara", "mala_epica", "mala_lendaria", "achado_meia_da_sorte", "achado_caneca_do_chefe",
                                              "achado_dentadura_de_ouro", "achado_pato_real", "achado_peruca_do_prefeito", "achado_chule_engarrafado",
                                              "achado_ovo_frito_de_cristal", "achado_coxinha_de_diamante")])
def test_icons(name):
    """256 x 256, fundo transparente, o desenho inteiro dentro do quadro."""
    from PIL import Image

    with Image.open(os.path.join(HERE, "..", "art", "icons", name + ".png")) as im:
        assert im.size == (256, 256) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (255, 0), (0, 255), (255, 255)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 1 and y0 >= 1 and x1 <= 255 and y1 <= 255 and max(x1 - x0, y1 - y0) >= 200
