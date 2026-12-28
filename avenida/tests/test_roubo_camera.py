"""
A câmera do roubo do caixa nas seis lojas novas, com os modelos do Blender no lugar: em cada parte da cena, o que mora em cima do balcão (o cachorro da
Pata Suja, a gaivota da Onda Braba) e o resto da loja não tapam a cabeça do ladrão. As contas da pose estão no roubo_spec.luau; os quadros, no
tools/preview/roubo.py.
"""
import importlib
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for folder in (("..", "..", "tools"), ("..", "builder"), ("..", "tools", "preview"), ("..", "art", "blender")):
    sys.path.insert(0, os.path.join(HERE, *folder))

import abertura  # noqa: E402
import small_shops  # noqa: E402

LOJAS = ("PetShop", "Surf", "Fosseis", "Tenis", "Antiquario", "Cambio")
CLEAR = ("Pivot", "Vidro", "Globo", "NomeEn", "ContornoEn")  # o que se vê através, ou que a tela não desenha em português
SIDE = 0.45  # do meio da cabeça até perto da borda: o meio, os dois lados, em cima e embaixo


def _anchors(node, model=None):
    """(modelo, CFrame da âncora) de tudo o que a loja troca pelo desenho."""
    if node.name == "Anchor" and model:
        yield model, [*node.props["CFrame"].p, *node.props["CFrame"].r]
    for child in node.children:
        yield from _anchors(child, (node.attributes or {}).get("Model3D"))


def _tree(shop, sid):
    """A loja desenhada, menos o que é de vidro, no lugar de cada âncora."""
    from mathutils.bvhtree import BVHTree

    drawn = {m.name: m for m in importlib.import_module("Loja" + sid).build()}
    points, faces, used = [], [], set()
    for name, at in _anchors(shop):
        for group in drawn[name].groups.values() if name in drawn else ():
            used.add(name)
            for f in group["bm"].faces if group["label"] not in CLEAR else ():
                faces.append(range(len(points), len(points) + len(f.verts)))
                points += [abertura.mul(at, [*v.co, 1, 0, 0, 0, 1, 0, 0, 0, 1])[:3] for v in f.verts]
    assert {"Mesao" + sid, "Vivo" + sid, "Sala" + sid} <= used, used
    return BVHTree.FromPolygons(points, [list(f) for f in faces])


def seen(sid, tmp):
    """{ parte da cena: (quanto da cabeça aparece, quanto do peito), em média do começo ao fim }."""
    pytest.importorskip("bpy")
    from mathutils import Vector

    shop = small_shops.build_shop(sid)
    register = shop.find("Register")
    pos, size = register.props["CFrame"].p, [getattr(register.props["Size"], k) for k in "xyz"]
    tree = _tree(shop, sid)
    place = abertura.place(pos[0], pos[1] - size[1] / 2, pos[2], 0, 0 if pos[2] > 0 else 180)
    k = max(size[0], size[2]) / 4
    home = [4.5 * k / 2, 0.2 - place[1], -3.2 * k - 0.6, 150]  # a mesma chegada do tools/preview/roubo.py
    data = abertura.lune("roubo", dict(shop=sid, hold=None, aspect=16 / 9, home=home, times=[0], high=size[1], check=True, tune=False, flip=False), str(tmp))
    phases = {}
    for row in data["report"]["view"]:
        eye, *body = (Vector(abertura.mul(place, [*row[key], 1, 0, 0, 0, 1, 0, 0, 0, 1])[:3]) for key in ("cam", "head", "chest"))
        clear = []
        for spot in body:
            side = (spot - eye).cross(Vector((0, 1, 0))).normalized() * SIDE
            spots = [spot, spot + side, spot - side, spot + Vector((0, SIDE, 0)), spot - Vector((0, SIDE, 0))]
            clear.append(sum(tree.ray_cast(eye, (p - eye).normalized(), (p - eye).length - 0.3)[0] is None for p in spots) / len(spots))
        phases.setdefault(row["phase"], []).append(clear)
    return {phase: tuple(sum(v) / len(v) for v in zip(*rows)) for phase, rows in phases.items()}


@pytest.mark.parametrize("sid", LOJAS)
def test_the_robber_is_in_sight(sid, tmp_path):
    """Com a câmera de antes, a gaivota da Onda Braba escondia a cabeça na saída inteira e em 4 de cada 10 quadros do meio."""
    got = seen(sid, tmp_path)
    assert set(got) == {"Enter", "Work", "WorkB", "Last", "Grab", "Leave"}, got
    assert all(head >= 0.95 for head, _ in got.values()), got
    if sid == "PetShop":  # o cachorro com a máscara cobria metade do corpo na chegada (0,55)
        assert got["Enter"][1] >= 0.85, got
