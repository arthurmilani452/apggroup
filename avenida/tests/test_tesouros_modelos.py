"""As vitrines dos tesouros (art/blender/Tesouros.py): a medida do terreno, o tampo de cada lugar do art/tesouros.json, a tábua lisa da placa, o peso e o ícone. E
os três estandartes de colocação (Estandartes.py), que ficam do lado delas."""
import importlib
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_cadeia_modelos import BLENDER, box, build, check_script, check_solid, parts, points, rows  # noqa: E402

JSON = os.path.join(HERE, "..", "art", "tesouros.json")
LUGARES = {1: 3, 2: 4, 3: 5, 4: 6}  # quantos itens cabem em cada nível
VITRINES = {f"VitrineTesouro{n}": ("Tesouros", 6000, 18) for n in LUGARES}
ESTANDARTES = {f"EstandarteTesouro{n}": ("Estandartes", 2500, 10) for n in (1, 2, 3)}
MODELS = VITRINES | ESTANDARTES


def dados():
    with open(JSON, encoding="utf-8") as f:
        return json.load(f)


def arvore(m, *rotulos):
    from mathutils.bvhtree import BVHTree

    pts, faces = [], []
    for g in m.groups.values():
        if g["label"] != "Pivot" and (not rotulos or g["label"] in rotulos):
            for f in g["bm"].faces:
                faces.append(list(range(len(pts), len(pts) + len(f.verts))))
                pts += [v.co.copy() for v in f.verts]
    return BVHTree.FromPolygons(pts, faces)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_stats(name):
    """O models.json: o script, a Pivot, o peso e as poucas malhas. (A linha no Config.Models é de quem liga a peça no jogo.)"""
    script, limit, most = MODELS[name]
    row = rows()[name]
    assert row["script"] == script + ".py" and row["pivot"] is True and row["part_centers"]["Pivot"] == [0, 0, 0]
    assert row["limit"] == limit and row["triangles"] <= row["drawn"] <= limit and len(parts(name)) <= most, (row["drawn"], len(parts(name)))
    assert not [p for p in parts(name) if p.endswith("_Neon")]


def test_script_builds_what_models_json_says():
    check_script("Tesouros", VITRINES)
    check_script("Estandartes", ESTANDARTES)


@pytest.mark.parametrize("name", sorted(MODELS))
def test_solid(name):
    check_solid(name, build(name, MODELS))


@pytest.mark.parametrize("name", sorted(VITRINES))
def test_fits_in_front_of_the_wall(name):
    lo, hi = box(points(build(name, MODELS)))
    assert -7.5 <= lo[0] and hi[0] <= 7.5 and -4.5 <= lo[2] and hi[2] <= 4.5 and -0.03 <= lo[1] <= 0.03 and hi[1] <= 4.2, (lo, hi)


def test_json_is_the_one_of_the_script():
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    T = importlib.import_module("Tesouros")
    got = dados()
    assert {k: [tuple(p) for p in v] for k, v in got.items() if k != "Placa"} == T.LUGARES
    assert {k: (tuple(v["Meio"]), v["Inclina"]) for k, v in got["Placa"].items()} == T.PLACA


@pytest.mark.parametrize("n", sorted(LUGARES))
def test_every_spot_has_a_flat_top(n):
    """De cima para baixo, em volta do meio de cada lugar, o primeiro que se acha é o tampo, na altura do json; e nenhum item encosta no do lado."""
    from mathutils import Vector

    name = f"VitrineTesouro{n}"
    spots = dados()[name]
    assert len(spots) == LUGARES[n]
    tree = arvore(build(name, MODELS))
    for i, (x, y, z) in enumerate(spots):
        atras = i < 3
        assert abs(z - (-1.8 if atras else 1.9)) < 0.3 and (2.2 <= y <= 2.8 if atras else 0.9 <= y <= 1.4), (i, x, y, z)
        for r in (0.0, 0.45, 0.85):
            for k in range(8):
                a = math.pi * k / 4
                hit, nor, _, _ = tree.ray_cast(Vector((x + r * math.cos(a), 9, z + r * math.sin(a))), Vector((0, -1, 0)))
                assert hit is not None and abs(hit.y - y) <= 0.02 and nor.y > 0.99, (name, i, r, k, hit)
    assert spots[0][0] == 0 and spots[0][1] == max(p[1] for p in spots) and [p[0] for p in spots[:3]] == [0, -4.4, 4.4]
    assert all(math.dist(a[::2], b[::2]) >= 2.6 for i, a in enumerate(spots) for b in spots[:i])


@pytest.mark.parametrize("name", sorted(VITRINES))
def test_plate_is_smooth_and_in_the_open(name):
    """A tábua do texto: 3,2 x 0,8 lisos no lugar do json, com a inclinação do json, e nada na frente dela."""
    from mathutils import Vector

    plate = dados()["Placa"][name]
    a = math.radians(plate["Inclina"])
    out, up = Vector((0, math.sin(a), math.cos(a))), Vector((0, math.cos(a), -math.sin(a)))
    tree = arvore(build(name, MODELS))
    for u in (-1.6, -0.8, 0.0, 0.8, 1.6):
        for v in (-0.4, 0.0, 0.4):
            p = Vector(plate["Meio"]) + Vector((u, 0, 0)) + up * v
            hit, nor, _, _ = tree.ray_cast(p + out * 3, -out)
            assert hit is not None and (hit - p).length <= 0.01 and nor.dot(out) > 0.999, (u, v, hit)


def test_banners_stand_beside_the_showcase():
    """Do mais alto (ouro) ao mais baixo (bronze), no pé deles, sem encostar na vitrine nem passar da beira do terreno (x = -14 no quadro da vitrine)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    x, _, z = importlib.import_module("Estandartes").LUGAR
    altos = []
    for name in sorted(ESTANDARTES):
        lo, hi = box(points(build(name, MODELS)))
        assert -1.5 <= lo[0] and hi[0] <= 1.5 and -1 <= lo[2] and hi[2] <= 1 and -0.03 <= lo[1] <= 0.03, (name, lo, hi)
        assert x + lo[0] > -14 and x + hi[0] < min(rows()[v]["min"][0] for v in VITRINES) and z == -1
        altos.append(hi[1])
    assert all(abs(got - want) <= 0.2 for got, want in zip(altos, (8.5, 7.0, 6.0))), altos


@pytest.mark.parametrize("name", sorted(ESTANDARTES))
def test_number_reads_from_both_sides(name):
    """O número fica na frente da medalha, dos dois lados, e o de trás é o da frente visto por quem está atrás (não o espelho dele)."""
    from mathutils import Vector

    E = importlib.import_module("Estandartes")
    m = build(name, MODELS)
    tree, n = arvore(m), int(name[-1])
    y = {1: 5.86, 2: 5.22, 3: 2.98}[n]
    k = 0.94 if n == 2 else 1.0
    for traco in E.NUMEROS[n]:
        for u, v in traco:
            for lado in (1, -1):
                hit = tree.ray_cast(Vector((lado * u * k, y + v * k, lado * 5)), Vector((0, 0, -lado)))[0]
                assert hit is not None and lado * hit.z > 0.3, (name, u, v, lado, hit)


def test_icon():
    """512 x 512, fundo transparente e o desenho grande e inteiro no quadro."""
    from PIL import Image

    with Image.open(os.path.join(HERE, "..", "art", "icons", "tesouro.png")) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alpha = im.getchannel("A")
        assert all(alpha.getpixel(p) == 0 for p in ((0, 0), (511, 0), (0, 511), (511, 511)))
        x0, y0, x1, y1 = alpha.getbbox()
        assert x0 >= 2 and y0 >= 2 and x1 <= 510 and y1 <= 510 and max(x1 - x0, y1 - y0) >= 440
