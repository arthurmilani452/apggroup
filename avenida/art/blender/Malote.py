"""Malote: saco de pano amarrado com corda, notas verdes saindo da boca e "$" verde dos dois lados.
Centro do saco na origem, 1,4 x 1,7 x 0,9 studs (Config.Carry.BagSize)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

CLOTH = lp.rgb(214, 168, 106)
ROPE = lp.rgb(170, 116, 52)
BILL = lp.rgb(92, 196, 86)
BILL_DARK = lp.rgb(46, 140, 60)
SIGN = lp.rgb(30, 160, 70)

DEPTH = 0.9 / 1.4  # o saco é achatado: 1,4 de largura e 0,9 de espessura


def build():
    m = lp.Model("Malote", view=(1.0, 0.8, -1.5))
    # saco: barriga larga embaixo, pescoço amarrado e boca franzida
    profile = [(0.0, -0.85), (0.42, -0.83), (0.62, -0.7), (0.7, -0.45), (0.68, -0.15), (0.56, 0.12), (0.36, 0.33),
               (0.2, 0.44), (0.19, 0.5), (0.27, 0.58), (0.33, 0.68), (0.28, 0.74), (0.0, 0.7)]
    m.lathe("Bag", CLOTH, profile, scale=(1.0, 1.0, DEPTH), segments=16)
    # corda no pescoço e as duas pontas caindo
    m.torus("Rope", ROPE, 0.205, 0.055, pos=(0, 0.47, 0), scale=(1.0, 1.0, DEPTH + 0.1), segments=14, tube_segments=6)
    m.sweep("Rope", ROPE, [(0.18, 0.46, -0.1), (0.3, 0.36, -0.2), (0.36, 0.18, -0.22), (0.38, 0.04, -0.2)], 0.045,
            segments=6)
    m.sweep("Rope", ROPE, [(0.12, 0.46, -0.12), (0.18, 0.3, -0.24), (0.2, 0.14, -0.27)], 0.04, segments=6)
    # notas saindo da boca
    for x, y, rz, rx in ((-0.12, 0.8, 14, -10), (0.1, 0.83, -12, 8), (0.0, 0.78, 3, 18)):
        m.box("Bill", BILL, (0.4, 0.26, 0.03), pos=(x, y, 0.0), rot=(rx, 0, rz), bevel=0.01)
        m.box("BillBand", BILL_DARK, (0.08, 0.265, 0.035), pos=(x, y, 0.0), rot=(rx, 0, rz))
    # "$" na frente (-Z) e atrás (+Z): nas costas do jogador ele aparece para quem vem atrás
    front = -0.7 * DEPTH - 0.01
    m.text("Sign", SIGN, "$", 0.68, 0.12, pos=(0, -0.4, front), rot=(-8, 0, 0))
    m.text("Sign", SIGN, "$", 0.68, 0.12, pos=(0, -0.4, -front), rot=(8, 180, 0))
    return m


if __name__ == "__main__":
    lp.run(build)
