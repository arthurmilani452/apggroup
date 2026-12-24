"""A nota do caminho de quem está começando (StarterPlayerScripts/StartTrail): gorda, de cantos redondos e ondulada como nota de desenho, com a
moldura clara e a moeda do cifrão no meio, igual dos dois lados. De pé, comprida em X, de frente para Z; a origem no meio dela. A moldura e a
moeda são acesas (Neon): de noite é por elas que se vê a trilha de longe."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from Maquinas import BILL, PALE  # noqa: E402

import bmesh  # noqa: E402  (só existe depois do bpy, que o lowpoly carrega)
from mathutils import Vector  # noqa: E402

GOLD, SIGN = lp.rgb(255, 200, 44), lp.rgb(150, 84, 14)
W, H, DEPTH = 3.3, 1.86, 0.3
AMP, TURNS = 0.24, 0.92  # a onda: a altura e quantas voltas cabem na nota


def wave(x):
    """(quanto a nota sai do plano em `x`, a inclinação dela ali)."""
    k = 2 * math.pi * TURNS / W
    return AMP * math.sin(k * x), AMP * k * math.cos(k * x)


def shape_wavy(bm, w, h, r, depth, bevel, cuts, x=0.0, y=0.0):
    """Uma placa de cantos redondos cortada em fatias, cada uma no lugar dela na onda."""
    box = [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    lp.shape_slab(bm, lp.rounded_outline(box, r, 3), depth, plane="XY", bevel=bevel, segments=1)
    for i in range(1, cuts):
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-4,
                               plane_co=Vector((x - w / 2 + w * i / cuts, 0, 0)), plane_no=Vector((1, 0, 0)))
    for v in bm.verts:
        v.co.z += wave(v.co.x)[0]


def build():
    m = lp.Model("NotaChao", limit=lp.ITEM_TRIS, view=(0.75, 0.35, -1.3))

    def layer(label, color, w, h, r, depth, bevel, cuts, x=0.0, y=0.0):
        m.add(label, color, shape_wavy, w=w, h=h, r=r, depth=depth, bevel=bevel, cuts=cuts, x=x, y=y, material="Neon" if color == PALE else "")

    layer("Nota", BILL, W, H, 0.36, DEPTH, 0.09, 10)
    layer("Moldura", PALE, W - 0.44, H - 0.44, 0.2, DEPTH + 0.07, 0.0, 10)
    layer("Nota", BILL, W - 0.74, H - 0.74, 0.1, DEPTH + 0.14, 0.0, 9)
    for side in (-1, 1):
        layer("Moldura", PALE, 0.34, 0.34, 0.165, DEPTH + 0.21, 0.0, 2, x=1.0 * side)
    # a moeda do meio, inclinada como a onda ali, e o cifrão de cada lado
    turn = -math.degrees(math.atan(wave(0.0)[1]))
    m.cylinder("Moeda", GOLD, DEPTH + 0.36, 0.62, rot=(0, turn, 0), axis="Z", segments=16, bevel=0.09, material="Neon")
    q = 0.86 * 0.2
    arc = [(q * 1.05 * math.cos(math.radians(a)), q + q * math.sin(math.radians(a))) for a in range(30, 271, 48)]
    path = arc + [(-u, -v) for u, v in arc[::-1]][1:]
    for face in (0, 180):
        where = lp.place((0, 0, 0), (0, turn + face, 0)) @ lp.place((0, 0, DEPTH / 2 + 0.18), (0, 0, 0), (1, 1, 0.6))
        m.add("Cifrao", SIGN, lp.shape_tube, where, points=[(u, v, 0) for u, v in path], radius=0.075, segments=5, cap_rings=1)
        for v in (1, -1):
            m.add("Cifrao", SIGN, lp.shape_capsule, where @ lp.place((0, v * 0.38, 0)), length=0.12, radius=0.06, segments=5, rings=1)
    return m


if __name__ == "__main__":
    lp.run(build)
