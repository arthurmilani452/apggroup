"""Chinelo (arma 2): sola verde em duas camadas e tira amarela em V. Mesmo lugar das peças do WeaponBuilder:
sola deitada, bico para a frente (-Z), Handle na origem, 1,7 stud de comprimento."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

SOLE = lp.rgb(46, 170, 70)
INSOLE = lp.rgb(120, 222, 80)
STRAP = lp.rgb(255, 206, 54)

# meia largura da sola ao longo do pé (z: bico -0,85 -> calcanhar 0,85)
HALF_WIDTH = [(-0.85, 0.0), (-0.82, 0.2), (-0.74, 0.32), (-0.6, 0.4), (-0.42, 0.425), (-0.2, 0.4), (0.0, 0.33),
              (0.18, 0.3), (0.38, 0.32), (0.58, 0.33), (0.72, 0.28), (0.81, 0.18), (0.85, 0.0)]


def outline(scale=1.0):
    right = [(w * scale, z * scale) for z, w in HALF_WIDTH[1:-1]]
    left = [(-w * scale, z * scale) for z, w in reversed(HALF_WIDTH[1:-1])]
    return [(0.0, -0.85 * scale)] + right + [(0.0, 0.85 * scale)] + left


def build():
    m = lp.Model("Chinelo", limit=lp.WEAPON_TRIS, view=(0.9, 1.3, -1.0))
    m.prism("Sole", SOLE, outline(), 0.13, pos=(0, -0.035, 0), plane="XZ", bevel=0.03)
    m.prism("Insole", INSOLE, outline(0.9), 0.07, pos=(0, 0.06, 0.0), plane="XZ", bevel=0.02)
    # pino entre os dedos e as duas tiras do V
    m.cylinder("Strap", STRAP, 0.16, 0.045, pos=(0, 0.17, -0.44), segments=8)
    m.sphere("Strap", STRAP, 0.075, pos=(0, 0.26, -0.44), segments=8, rings=6)
    for side in (-1, 1):
        m.sweep("Strap", STRAP, [(0, 0.25, -0.43), (side * 0.12, 0.31, -0.32), (side * 0.24, 0.31, -0.14),
                                 (side * 0.32, 0.24, 0.0), (side * 0.34, 0.1, 0.06)], 0.06, segments=6)
    return m


if __name__ == "__main__":
    lp.run(build)
