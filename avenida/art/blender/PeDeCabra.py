"""Pé de cabra (arma 4): barra vermelha sextavada, gancho para a frente (-Z) e pontas prateadas.
Em pé no eixo Y, Handle na origem, 3,2 studs, como o LENGTH do WeaponBuilder."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

RED = lp.rgb(220, 46, 46)
STEEL = lp.rgb(178, 184, 194)
R = 0.15  # raio da barra
TOP = 2.39  # onde a barra começa a curvar
HOOK = 0.38  # raio da curva do gancho


def bar_path():
    pts = [(0, 0.0, 0.0), (0, 0.8, 0.0), (0, 1.6, 0.0), (0, TOP, 0.0)]
    for k in range(1, 10):
        a = math.pi * k / 9
        pts.append((0, TOP + HOOK * math.sin(a), -HOOK + HOOK * math.cos(a)))
    pts.append((0, TOP - 0.16, -2 * HOOK - 0.02))
    return pts


def build():
    m = lp.Model("PeDeCabra", limit=lp.WEAPON_TRIS, view=(1.4, 0.6, -0.9))
    m.sweep("Bar", RED, bar_path(), R, segments=6)
    # ponta de baixo: talhadeira levemente dobrada para trás
    m.sweep("Bar", RED, [(0, 0.02, 0.0), (0, -0.12, 0.05)], R, segments=6)
    m.sweep("Tip", STEEL, [(0, -0.1, 0.045), (0, -0.2, 0.11), (0, -0.3, 0.2)], [R, 0.1, 0.035], segments=6,
            material="Metal")
    # garra do gancho: duas pontas abertas
    end = (0, TOP - 0.16, -2 * HOOK - 0.02)
    for side in (-1, 1):
        m.sweep("Tip", STEEL, [end, (side * 0.05, end[1] - 0.14, end[2] + 0.02), (side * 0.09, end[1] - 0.26, end[2] + 0.08)],
                [0.09, 0.06, 0.025], segments=6, material="Metal")
    return m


if __name__ == "__main__":
    lp.run(build)
