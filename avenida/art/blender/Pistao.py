"""Pistões Ferro, Aço e Blindado (os que aparecem ao lado da porta da casa): cilindro hidráulico em pé,
corpo na cor do Config.PlotLook.Piston.Colors, colar de faixas de perigo, haste prateada e olhal.
Centro na origem, 0,8 x 3,2 x 0,9 studs (Config.PlotLook.Piston.Size). Gera PistaoFerro, PistaoAco e PistaoBlindado."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

HAZARD = lp.rgb(255, 206, 54)
BLACK = lp.rgb(36, 38, 44)
ROD = lp.rgb(214, 222, 232)

VARIANTS = {
    # nome: (corpo, detalhe, parafusos)
    "PistaoFerro": (lp.rgb(140, 140, 146), lp.rgb(70, 72, 80), lp.rgb(200, 200, 206)),
    "PistaoAco": (lp.rgb(104, 138, 184), lp.rgb(190, 204, 222), lp.rgb(230, 236, 244)),
    "PistaoBlindado": (lp.rgb(150, 112, 28), lp.rgb(36, 38, 44), lp.rgb(255, 206, 54)),
}


def build_one(name):
    body, trim, bolt = VARIANTS[name]
    m = lp.Model(name, view=(1.0, 0.5, -1.4))
    # pé (0,8 x 0,9) e corpo
    m.box("Foot", trim, (0.8, 0.16, 0.9), pos=(0, -1.52, 0), bevel=0.04)
    m.cylinder("Body", body, 1.7, 0.36, pos=(0, -0.6, 0), segments=14, bevel=0.03, material="Metal")
    m.cylinder("Collar", trim, 0.14, 0.4, pos=(0, -1.38, 0), segments=14)
    # colar de perigo no topo do corpo: faixas amarelas e pretas
    for k in range(4):
        m.cylinder("Hazard" if k % 2 == 0 else "HazardDark", HAZARD if k % 2 == 0 else BLACK, 0.09, 0.4,
                   pos=(0, 0.02 + 0.09 * k, 0), rot=(0, 0, 0), segments=14)
    m.cylinder("Collar", trim, 0.1, 0.33, pos=(0, 0.42, 0), segments=14)
    # haste e olhal
    m.cylinder("Rod", ROD, 0.76, 0.12, pos=(0, 0.84, 0), segments=10, material="Metal")
    m.cylinder("Collar", trim, 0.16, 0.18, pos=(0, 1.24, 0), segments=10)
    m.torus("Eye", trim, 0.13, 0.055, pos=(0, 1.415, 0), rot=(90, 0, 0), segments=12, tube_segments=6)
    # parafusos do colar de baixo
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.cylinder("Bolt", bolt, 0.08, 0.05, pos=(0.4 * math.cos(a), -1.38, 0.4 * math.sin(a)),
                   rot=(0, -k * 90 - 45, 0), axis="X", segments=8)
    return m


def build():
    return [build_one(name) for name in VARIANTS]


if __name__ == "__main__":
    lp.run(build)
