"""Pistola (arma 7): pistola de BRINQUEDO, gorducha e arredondada, azul com ponta laranja grande
e gatilho laranja (nada de arma realista). Aponta para -Z, Handle (cabo) na origem, 2,2 studs."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

BODY = lp.rgb(61, 139, 255)
TOP = lp.rgb(140, 196, 255)
GRIP = lp.rgb(36, 52, 110)
ORANGE = lp.rgb(255, 128, 28)
TEAL = lp.rgb(46, 230, 214)

# contornos de lado (z, y): -z é a frente
BODY_SIDE = [(0.44, 0.42), (0.44, 0.98), (0.36, 1.08), (-1.4, 1.08), (-1.5, 0.98), (-1.5, 0.48), (-1.42, 0.42)]
TOP_SIDE = [(0.4, 1.06), (0.32, 1.2), (-1.28, 1.2), (-1.36, 1.06)]
GRIP_SIDE = [(-0.3, 0.46), (0.34, 0.46), (0.42, -0.46), (0.34, -0.6), (-0.06, -0.6), (-0.16, -0.48)]


def build():
    m = lp.Model("Pistola", limit=lp.WEAPON_TRIS, view=(1.5, 0.5, -0.4))
    m.prism("Body", BODY, BODY_SIDE, 0.56, plane="ZY", bevel=0.07)
    m.prism("Top", TOP, TOP_SIDE, 0.4, plane="ZY", bevel=0.04)
    m.prism("Grip", GRIP, GRIP_SIDE, 0.5, plane="ZY", bevel=0.06)
    # boca larga laranja (marca de brinquedo)
    m.cylinder("Tip", ORANGE, 0.26, 0.27, pos=(0, 0.74, -1.6), axis="Z", segments=12, bevel=0.03)
    m.cylinder("Hole", GRIP, 0.04, 0.13, pos=(0, 0.74, -1.72), axis="Z", segments=10)
    # guarda e gatilho
    m.sweep("Body", BODY, [(0, 0.44, -0.3), (0, 0.18, -0.36), (0, 0.06, -0.62), (0, 0.24, -0.86), (0, 0.44, -0.86)],
            0.05, segments=6)
    m.sweep("Trigger", ORANGE, [(0, 0.44, -0.52), (0, 0.32, -0.56), (0, 0.2, -0.5)], [0.065, 0.06, 0.05], segments=6)
    # luzinhas de brinquedo e mira
    for z in (-0.2, -0.55, -0.9):
        m.sphere("Light", TEAL, 0.07, pos=(0.285, 0.76, z), segments=8, rings=6, material="Neon")
        m.sphere("Light", TEAL, 0.07, pos=(-0.285, 0.76, z), segments=8, rings=6, material="Neon")
    m.box("Sight", ORANGE, (0.12, 0.12, 0.16), pos=(0, 1.26, -1.18), bevel=0.03)
    return m


if __name__ == "__main__":
    lp.run(build)
