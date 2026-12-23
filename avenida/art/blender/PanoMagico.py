"""Pano mágico (a cena do roubo do item Raro das lojinhas): um lenço roxo jogado por cima do item, como um fantasminha, aberto embaixo, com a
barra e as estrelas de ouro. Cobre qualquer item das lojinhas (até 3 de largura e 2,8 de altura). A origem no meio da base, +Y para cima; as
quatro pontas do lenço são as mais baixas."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix, Vector  # noqa: E402

import lowpoly as lp  # noqa: E402

PURPLE = lp.rgb(128, 58, 214)
GOLD = lp.rgb(255, 200, 61)

N = 16  # os lados: uma dobra a cada dois (o par é a crista), e as quatro pontas do lenço nas cristas 2, 6, 10 e 14
# altura, raio, o quanto a dobra entra e sai, o quanto a ponta do lenço abre, o quanto o meio do lado sobe
RINGS = [(0.0, 1.62, 0.15, 0.2, 0.26), (0.85, 1.54, 0.12, 0.08, 0.1), (1.75, 1.45, 0.07, 0.02, 0), (2.5, 1.24, 0.03, 0, 0), (2.92, 0.72, 0, 0, 0)]
TOP = 3.08


def point(ring, k, out=0.0, up=0.0):
    y, r, fold, corner, rise = RINGS[ring]
    k %= N
    near = max(0.0, 1 - abs((k + 2) % 4 - 0) / 2) if k % 4 == 2 else 0.5 if k % 2 else 0.0  # 1 na ponta, 0 no meio do lado
    r += (fold if k % 2 == 0 else -fold) + corner * near + out
    a = 2 * math.pi * k / N
    return Vector((r * math.cos(a), y + rise * (1 - near) + up, -r * math.sin(a)))


def cloth(bm):
    """A casca fechada: por fora e, um pouco menor, por dentro; as duas se encontram na barra."""
    out = [[bm.verts.new(point(i, k)) for k in range(N)] for i in range(len(RINGS))]
    inn = [out[0]] + [[bm.verts.new(point(i, k, -0.09, -0.05)) for k in range(N)] for i in (2, 3)]
    top, under = bm.verts.new((0, TOP, 0)), bm.verts.new((0, TOP - 0.32, 0))
    for rings, pole, turn in ((out, top, False), (inn, under, True)):
        for a, b in zip(rings, rings[1:]):
            for k in range(N):
                f = (a[k], a[(k + 1) % N], b[(k + 1) % N], b[k])
                bm.faces.new(f[::-1] if turn else f)
        for k in range(N):
            f = (rings[-1][k], rings[-1][(k + 1) % N], pole)
            bm.faces.new(f[::-1] if turn else f)


def hem(bm):
    """A barra de ouro em volta da boca: um cordão de três lados."""
    rings = [[bm.verts.new(point(0, k, out, up)) for k in range(N)] for out, up in ((-0.07, -0.04), (0.09, -0.04), (0.035, 0.24))]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(N):
            bm.faces.new((a[k], a[(k + 1) % N], b[(k + 1) % N], b[k]))


def star(bm, size):
    """Brilho de quatro pontas, com o meio alto (na frente, +Z) e as costas chatas."""
    ring = [bm.verts.new((r * math.sin(math.pi * k / 4), r * math.cos(math.pi * k / 4), 0)) for k, r in ((k, size if k % 2 == 0 else size * 0.34) for k in range(8))]
    mid = bm.verts.new((0, 0, size * 0.26))
    for k in range(8):
        bm.faces.new((ring[(k + 1) % 8], ring[k], mid))
    bm.faces.new(ring)


def on_side(ring, k, up=0.5):
    """O lugar e o giro de uma estrela no meio da face entre os lados k e k + 1 e os anéis ring e ring + 1."""
    a, b, c, d = point(ring, k), point(ring, k + 1), point(ring + 1, k + 1), point(ring + 1, k)
    mid = (a + b) / 2 * (1 - up) + (c + d) / 2 * up
    y = ((c + d) / 2 - (a + b) / 2).normalized()
    z = (b - a).cross(y).normalized()
    if z.dot(Vector((mid.x, 0, mid.z))) < 0:
        z = -z
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = mid + z * 0.015
    return m


def build():
    m = lp.Model("PanoMagico", limit=lp.GEAR_TRIS, view=(0.9, 0.35, -1.4))
    m.add("Pano", PURPLE, cloth)
    m.add("Barra", GOLD, hem)
    for ring, k, up, size in ((1, 3, 0.55, 0.34), (0, 6, 0.72, 0.28), (1, 9, 0.35, 0.34), (0, 12, 0.7, 0.28), (1, 14, 0.6, 0.34)):
        m.add("Estrela", GOLD, star, on_side(ring, k, up), size=size)
    return m


if __name__ == "__main__":
    lp.run(build)
