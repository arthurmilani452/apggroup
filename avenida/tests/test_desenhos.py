"""Os desenhos da senha do dia, do cartão do ladrão e da quadrilha (art/blender/Toucinho.py e Desenhos.py, art/desenhos_*.py): as medidas e os
rótulos que as telas procuram, os tetos de triângulos, nada de verso aparecendo, e as imagens (tamanho, fundo, nome no AssetIds)."""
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

# nome: (script, teto de triângulos do arquivo, máximo de peças sem a Pivot)
MODELS = {"BaraoToucinho": ("Toucinho", 4500, 44), "Porquinho": ("Toucinho", 600, 6)}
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
    return [v.co.copy() for g in m.groups.values() if g["label"] != "Pivot" and (not labels or g["label"] in labels) for v in g["bm"].verts]


def _box(points):
    return [min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    script, limit, parts = MODELS[name]
    row = rows().get(name)
    assert row is not None, f"{name} não está no models.json (rode o build_all.py {script})"
    assert row["script"] == script + ".py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["triangles"] <= limit and row["triangles"] <= row["drawn"] <= row["limit"], (row["triangles"], row["drawn"], row["limit"])
    assert len(_parts(name)) <= parts and all(len(p.split("_")) in (2, 3) for p in _parts(name)), (len(_parts(name)), _parts(name))
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        ids = f.read().split("Config.Models = {")[1].split("\n}")[0]
    assert re.search(rf"^\t{name} = \d+,", ids, re.M), f"{name} sem linha no Config.Models"


@pytest.mark.parametrize("script", sorted({s for s, _, _ in MODELS.values()}))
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


def test_pig_measures():
    """O contrato da senha: 5 de largura, 6,5 de altura, em cima do chão, olhando para -Z."""
    lo, hi = _box(_points(_build("BaraoToucinho")))
    assert 4.95 <= hi[0] - lo[0] <= 5.1 and 6.4 <= hi[1] <= 6.5 and -0.01 <= lo[1] <= 0.02, (lo, hi)
    assert hi[2] - lo[2] <= 5.3 and abs(hi[0] + lo[0]) < 0.05 and max(-lo[2], hi[2]) <= 2.7, (lo, hi)


def test_pig_windows():
    """As quatro janelas são lisas, de 0,95, de frente, no mesmo plano, na altura 3, na ordem de quem olha (a 1 é a da esquerda, +X), e nada do
    porco passa na frente delas para quem olha da altura da câmera do jogo."""
    m = _build("BaraoToucinho")
    xs = []
    for i in range(1, 5):
        lo, hi = _box(_points(m, f"Janela{i}"))
        assert abs(hi[0] - lo[0] - 0.95) < 1e-3 and abs(hi[1] - lo[1] - 0.95) < 1e-3 and hi[2] - lo[2] < 1e-3, (i, lo, hi)
        assert abs((lo[1] + hi[1]) / 2 - 3) < 1e-3 and abs(lo[2] + 1.94) < 1e-3, (i, lo, hi)
        xs.append((lo[0] + hi[0]) / 2)
        (g,) = [g for g in m.groups.values() if g["label"] == f"Janela{i}"]
        assert all(f.normal.z < -0.99 for f in g["bm"].faces) or g["bm"].normal_update() is None and all(f.normal.z < -0.99 for f in g["bm"].faces)
    assert xs == sorted(xs, reverse=True) and all(abs(a - b - 1.025) < 1e-3 for a, b in zip(xs, xs[1:])), xs
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    trees = [BVHTree.FromBMesh(g["bm"]) for g in m.groups.values() if not g["label"].startswith(("Janela", "Pivot"))]
    for x in xs:
        for dx in (-0.4, 0, 0.4):
            for dy in (-0.4, 0, 0.4):
                p = Vector((x + dx, 3 + dy, -1.95))
                for olho in ((0, 4.5, -9), (3, 6, -8), (-3, 6, -8)):
                    d = Vector(olho) - p
                    assert not any(t.ray_cast(p, d.normalized(), d.length)[0] for t in trees), (x, dx, dy, olho)


def test_pig_labels_and_joints():
    """O que a tela procura: a barriga que balança, as orelhas, as pálpebras, o focinho, a cartola que voa, o monóculo, o rabo e a chapinha."""
    want = {"Corpo", "Barriga", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Monoculo", "Rabo", "Placa"} | {f"Janela{i}" for i in range(1, 5)}
    assert _labels("BaraoToucinho") == want
    axes = rows()["BaraoToucinho"]["spin_axes"]
    assert set(axes) == {"Barriga", "OrelhaE", "OrelhaD", "OlhoE", "OlhoD", "Focinho", "Cartola", "Monoculo", "Rabo"}
    assert axes["OlhoE"]["axis"] == axes["OlhoD"]["axis"] == [1, 0, 0] and axes["OrelhaE"]["axis"] == [0, 0, 1]
    m = _build("BaraoToucinho")
    for label, a in axes.items():  # o ponto do giro fica na peça (ou encostado nela)
        lo, hi = _box(_points(m, label))
        assert all(lo[k] - 0.3 <= a["point"][k] <= hi[k] + 0.3 for k in range(3)), (label, a["point"], lo, hi)
    assert _box(_points(m, "OrelhaE"))[1][0] < 0 < _box(_points(m, "OrelhaD"))[0][0], "E é o lado -X"
    # a chapinha: lisa, de frente, na beirada do pedestal, com lugar para o nome
    lo, hi = _box([v.co for g in m.groups.values() if g["label"] == "Placa" and not g["material"] for v in g["bm"].verts])
    assert hi[0] - lo[0] >= 2.3 and hi[1] - lo[1] >= 0.58 and hi[2] - lo[2] < 1e-3 and lo[1] >= 0.05, (lo, hi)


def test_miniature():
    """A miniatura troca de metal pelo Color_Corpo (o maior pedaço dela) e tem tamanho de estante."""
    lo, hi = _box(_points(_build("Porquinho")))
    assert 1.7 <= hi[1] - lo[1] <= 1.8 and hi[0] - lo[0] <= 1.25 and hi[2] - lo[2] <= 1.25 and -0.01 <= lo[1] <= 0.01, (lo, hi)
    assert _labels("Porquinho") == {"Base", "Corpo", "Fita", "Brilho"} and "Corpo_FFC634_Metal" in _parts("Porquinho")


def _ball(rng):
    z = rng.uniform(-1, 1)
    a = rng.uniform(0, 2 * math.pi)
    return (math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_solid_from_where_people_look(name):
    """O verso de uma face é um buraco no Roblox: de fora, na altura de gente, quase nenhum raio pode bater nele."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    m = _build(name)
    points, faces = [], []
    for g in m.groups.values():
        if g["label"] == "Pivot":
            continue
        g["bm"].verts.index_update()
        n = len(points)
        points += [v.co.copy() for v in g["bm"].verts]
        faces += [[n + v.index for v in f.verts] for f in g["bm"].faces]
    tree = BVHTree.FromPolygons(points, faces, epsilon=0.0)
    lo, hi = _box(points)
    mid, r = Vector([(a + b) / 2 for a, b in zip(lo, hi)]), max(hi[k] - lo[k] for k in range(3))
    rng, back, hits = random.Random(7), 0, 0
    for _ in range(6000):
        d = Vector(_ball(rng))
        d.y = abs(d.y) * 0.9 - 0.05  # de quem está em pé perto dele, um pouco de baixo até o alto
        eye = mid + d.normalized() * r * 2
        aim = Vector([rng.uniform(a, b) for a, b in zip(lo, hi)])
        p, n, _, _ = tree.ray_cast(eye, (aim - eye).normalized())
        if p is not None:
            hits += 1
            back += n.dot(aim - eye) > 0
    assert hits > 2500 and back <= hits * 0.006, (hits, back)


# ------------------------------------------------------------------------------------------------------------------------------ as imagens

ICONS = os.path.join(HERE, "..", "art", "icons")
SENHA = ("SenhaCoxinha", "SenhaPastel", "SenhaPombo", "SenhaDiamante", "SenhaChave", "SenhaColher", "SenhaMascara", "SenhaNota")
TRANSPARENT = {n: (256, 256) for n in SENHA}  # nome: tamanho (fundo transparente, o desenho no meio)


def _image(name):
    from PIL import Image

    return Image.open(os.path.join(ICONS, name + ".png"))


def _in_asset_ids(name):
    with open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8") as f:
        return re.search(rf'^\t{name} = "(rbxassetid://\d+)?",', f.read(), re.M) is not None


@pytest.mark.parametrize("name", sorted(TRANSPARENT))
def test_drawing(name):
    im = _image(name)
    w, h = TRANSPARENT[name]
    assert im.size == (w, h) and im.mode == "RGBA", (im.size, im.mode)
    alpha = im.getchannel("A")
    assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))), "os cantos são transparentes"
    x0, y0, x1, y1 = alpha.point(lambda a: 255 if a > 127 else 0).getbbox()
    assert max((x1 - x0) / w, (y1 - y0) / h) >= 0.8 and min(x0, y0, w - x1, h - y1) >= 2, "o desenho enche o quadro sem encostar na beirada"
    assert _in_asset_ids(name), f"{name} sem linha no AssetIds"


def test_code_signs_differ_without_colour():
    """Tem criança que não distingue cores: em preto e branco e com 40 pixels, cada desenho da senha é outro desenho, na forma e nos tons."""
    import itertools

    from PIL import Image, ImageChops, ImageStat

    small = {}
    for name in SENHA:
        im = _image(name).convert("RGBA")
        tile = Image.new("RGBA", im.size, (255, 248, 230, 255))
        tile.alpha_composite(im)
        small[name] = (tile.convert("L").resize((40, 40), Image.LANCZOS), im.getchannel("A").resize((40, 40), Image.LANCZOS).point(lambda a: 255 if a > 127 else 0))
    for a, b in itertools.combinations(SENHA, 2):
        (tone_a, shape_a), (tone_b, shape_b) = small[a], small[b]
        difference = ImageStat.Stat(ImageChops.difference(tone_a, tone_b)).mean[0]
        same = ImageStat.Stat(ImageChops.darker(shape_a, shape_b)).sum[0] / ImageStat.Stat(ImageChops.lighter(shape_a, shape_b)).sum[0]
        assert difference >= 32 and same <= 0.78, (a, b, round(difference, 1), round(same, 2))
