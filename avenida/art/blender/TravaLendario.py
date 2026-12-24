"""A tranca de gambiarra da vitrine do Lendário (Game/Hacker, StarterPlayerScripts/VaultLock): um pregador de roupa gigante mordendo cada
canto do pedestal, uma lâmpada de pisca-pisca com fita isolante em cada coluna do vidro, o fio dando a volta e, na frente, a tomada com a
luzinha onde o aparelho pluga. A mesma malha nas cinco lojas: a âncora esconde os cantos que a loja não usa (Config.Hacker.Shops.Locks).

A origem no meio do tampo do pedestal (y = 0 é o tampo), a frente em -Z. O tampo tem 5 studs de lado e as colunas do vidro ficam em 2,18.
Cantos: 1 e 2 na frente (esquerda e direita de quem está no meio da vitrine olhando para a porta: -X e +X), 3 atrás em +X, 4 atrás em -X."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from Esteiras import shape_soft  # noqa: E402

WOOD = lp.rgb(236, 178, 104)
STEEL = lp.rgb(176, 184, 202)
TAPE = lp.rgb(40, 40, 50)
WIRE = lp.rgb(48, 122, 70)
CREAM = lp.rgb(246, 238, 214)
HOLE = lp.rgb(58, 54, 70)
WARN = lp.rgb(255, 204, 40)
RED = lp.rgb(255, 62, 56)

CORNERS = ((-1, -1), (1, -1), (1, 1), (-1, 1))
POST = 2.18


def soft(m, label, color, size, matrix, r=0.12, bevel=0.06, material=""):
    """Bloco de cantos redondos, com o contorno no plano ZY (o comprimento em Z), leve."""
    m.add(label, color, shape_soft, matrix, material, w=size[2] / 2, h=size[1] / 2, depth=size[0], r=r, bevel=bevel, plane="ZY", steps=1, segments=1)


def pin(m, i, sx, sz):
    """O pregador: duas metades abertas no rabo e fechadas na boca, com a mola no meio. O rabo aponta para fora do canto e para cima."""
    label = f"Pin{i}"
    m.separate(label)
    base = lp.place((sx * 2.52, 0.62, sz * 2.52), (-26, math.degrees(math.atan2(sx, sz)), 0))
    for up in (1, -1):
        soft(m, label, WOOD, (0.46, 0.2, 1.7), base @ lp.place((0, up * 0.17, 0), (-8 * up, 0, 0)), r=0.09)
    m.add(label, STEEL, lp.shape_cylinder, base @ lp.place((0, 0, -0.1)), "Metal", length=0.62, radius=0.17, segments=6, axis="X")


def build():
    m = lp.Model("TravaLendario", limit=1100, view=(0.7, 0.75, -1.4))
    loop = []
    for i, (sx, sz) in enumerate(CORNERS, 1):
        pin(m, i, sx, sz)
        # a lâmpada de pisca-pisca, virada para fora, presa na coluna com fita isolante
        label = f"Luz{i}"
        m.separate(label)
        x, z = sx * (POST + 0.2), sz * (POST + 0.2)
        turn = math.degrees(math.atan2(sx, sz))
        m.lathe(label, RED, [(0.0, 0.0), (0.23, 0.18), (0.18, 0.48), (0.0, 0.72)], pos=(x, 1.62, z), rot=(34, turn, 0), segments=7, material="Neon")
        m.cylinder("Bocal", WIRE, 0.24, 0.17, pos=(x - sx * 0.02, 1.56, z - sz * 0.02), rot=(34, turn, 0), segments=5)
        m.box("Fita", TAPE, (0.36, 0.34, 0.36), pos=(sx * POST, 1.42, sz * POST))
        # o fio: ao longo do pé do vidro, sobe até a lâmpada e desce
        nx, nz = CORNERS[i % 4]
        near = 2.42
        loop += [(sx * near, 0.1, sz * near), (sx * near, 1.45, sz * near)]
        loop += [((sx * 0.7 + nx * 0.3) * near, 0.28, (sz * 0.7 + nz * 0.3) * near), ((sx * 0.3 + nx * 0.7) * near, 0.08, (sz * 0.3 + nz * 0.7) * near)]
    m.sweep("Fio", WIRE, loop + [loop[0]], 0.055, segments=3, caps=False)
    # a tomada na beirada do tampo, com o aviso de choque, presa com duas tiras de fita
    soft(m, "Tomada", CREAM, (0.2, 1.0, 1.9), lp.place((0, -0.26, -2.62), (0, 90, 0)), r=0.18)
    for x in (-0.16, 0.16):
        m.cylinder("Furo", HOLE, 0.06, 0.09, pos=(x, -0.26, -2.74), axis="Z", segments=6)
    for x in (-0.86, 0.86):
        m.box("Fita", TAPE, (0.24, 1.16, 0.26), pos=(x, -0.26, -2.62), rot=(0, 0, 12 if x < 0 else -9))
    m.prism("Aviso", WARN, [(-0.23, -0.18), (0.23, -0.18), (0.0, 0.24)], 0.05, pos=(-0.49, -0.27, -2.74), plane="XY")
    m.prism("Raio", HOLE, [(0.04, 0.1), (-0.07, -0.02), (0.0, -0.02), (-0.04, -0.13), (0.07, 0.01), (0.0, 0.01)], 0.03, pos=(-0.49, -0.27, -2.775), plane="XY")
    m.separate("Painel")
    m.dome("Painel", RED, 0.17, 0.14, pos=(0.5, -0.26, -2.72), rot=(-90, 0, 0), segments=8, rings=2, material="Neon")
    m.pivot()
    return m


if __name__ == "__main__":
    lp.run(build)
