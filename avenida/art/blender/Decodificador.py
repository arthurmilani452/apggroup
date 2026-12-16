"""Decodificadores Comum, Raro e Épico: aparelho de mão com tela de fechadura, botões, antena e cabos com
garras. A tela olha para a frente (-Z). Centro na origem, cerca de 1,4 stud de altura.
Gera DecodComum, DecodRaro e DecodEpico."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

SCREEN = lp.rgb(60, 220, 255)
KEYHOLE = lp.rgb(20, 40, 70)
RED = lp.rgb(235, 64, 64)
GREEN = lp.rgb(70, 210, 90)
CABLE_A = lp.rgb(230, 60, 60)
CABLE_B = lp.rgb(61, 139, 255)
CLIP = lp.rgb(190, 196, 206)

VARIANTS = {
    # nome: (corpo, moldura, ponta da antena, antenas)
    "DecodComum": (lp.rgb(150, 156, 168), lp.rgb(86, 90, 102), lp.rgb(60, 220, 255), 1),
    "DecodRaro": (lp.rgb(40, 116, 235), lp.rgb(24, 64, 150), lp.rgb(60, 220, 255), 1),
    "DecodEpico": (lp.rgb(150, 62, 214), lp.rgb(240, 190, 60), lp.rgb(255, 100, 220), 2),
}


def build_one(name):
    body, frame, tip, antennas = VARIANTS[name]
    m = lp.Model(name, view=(1.0, 0.6, -1.4))
    m.box("Body", body, (0.9, 1.15, 0.36), pos=(0, 0, 0), bevel=0.08)
    m.box("Frame", frame, (0.72, 0.56, 0.06), pos=(0, 0.2, -0.17), bevel=0.03)
    m.box("Screen", SCREEN, (0.6, 0.44, 0.04), pos=(0, 0.2, -0.2), material="Neon")
    m.cylinder("Keyhole", KEYHOLE, 0.03, 0.07, pos=(0, 0.25, -0.225), axis="Z", segments=10)
    m.prism("Keyhole", KEYHOLE, [(-0.03, 0.22), (0.03, 0.22), (0.05, 0.1), (-0.05, 0.1)], 0.03, pos=(0, 0, -0.225),
            plane="XY")
    m.cylinder("ButtonRed", RED, 0.06, 0.07, pos=(-0.18, -0.3, -0.19), axis="Z", segments=10)
    m.cylinder("ButtonGreen", GREEN, 0.06, 0.07, pos=(0.0, -0.3, -0.19), axis="Z", segments=10)
    m.box("Frame", frame, (0.14, 0.1, 0.05), pos=(0.2, -0.3, -0.19), bevel=0.02)
    for k in range(antennas):
        x = 0.28 if antennas == 1 else (-0.24 + 0.48 * k)
        m.cylinder("Frame", frame, 0.18, 0.07, pos=(x, 0.62, 0), segments=8)
        m.cylinder("Antenna", frame, 0.36, 0.03, pos=(x, 0.86, 0), segments=6)
        m.sphere("Tip", tip, 0.07, pos=(x, 1.07, 0), segments=8, rings=6, material="Neon")
    # dois cabos saindo do lado, com garras
    for k, color in enumerate((CABLE_A, CABLE_B)):
        y = -0.05 - 0.16 * k
        m.sweep("Cable" + str(k), color, [(0.42, y, 0.0), (0.58, y - 0.04, 0.0), (0.68, y - 0.22, -0.04),
                                          (0.66, y - 0.42, -0.06)], 0.035, segments=6)
        m.box("Clip", CLIP, (0.09, 0.16, 0.07), pos=(0.66, y - 0.5, -0.06), rot=(0, 0, 8 - 10 * k), bevel=0.015,
              material="Metal")
    return m


def build():
    return [build_one(name) for name in VARIANTS]


if __name__ == "__main__":
    lp.run(build)
