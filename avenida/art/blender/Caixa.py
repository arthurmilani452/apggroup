"""Caixa registradora das lojas: corpo amarelo com teclado inclinado, gaveta do dinheiro com notas aparecendo
e tela verde em cima. A frente (teclado e tela) olha para -Z. Centro na origem, 4 x 2,2 x 2,5 studs como o
Register do builder, com a tela por cima (o jogo alinha pela base). Nome no jogo: Caixa."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

BODY = lp.rgb(255, 200, 61)
DARK = lp.rgb(60, 62, 72)
DRAWER = lp.rgb(255, 226, 140)
KEY = lp.rgb(245, 245, 250)
KEY_RED = lp.rgb(235, 64, 64)
KEY_GREEN = lp.rgb(70, 210, 90)
SCREEN = lp.rgb(46, 230, 160)
BILL = lp.rgb(92, 196, 86)

# lado (z, y): fundo alto atrás, teclado inclinado na frente (-Z)
SIDE = [(1.25, -1.1), (1.25, 0.62), (0.45, 0.86), (-0.75, 0.2), (-1.25, 0.2), (-1.25, -1.1)]


def build():
    m = lp.Model("Caixa", view=(1.0, 0.8, -1.4))
    m.prism("Body", BODY, SIDE, 4.0, plane="ZY", bevel=0.08)
    # gaveta com puxador e notas
    m.box("Drawer", DRAWER, (3.4, 0.62, 0.12), pos=(0, -0.62, -1.28), bevel=0.04)
    m.box("Base", DARK, (3.0, 0.1, 0.1), pos=(0, -0.5, -1.36), bevel=0.02)
    for x in (-0.9, 0.0, 0.9):
        m.box("Bill", BILL, (0.5, 0.05, 0.22), pos=(x, -0.27, -1.26), rot=(-12, 0, 0))
    # teclas no plano inclinado
    slope = math.degrees(math.atan2(0.86 - 0.2, 0.45 + 0.75))
    for row in range(3):
        for col in range(5):
            t = (row + 0.7) / 3.6
            z = 0.45 + (-0.75 - 0.45) * t
            y = 0.86 + (0.2 - 0.86) * t + 0.06
            color = KEY_RED if (row, col) == (2, 4) else KEY_GREEN if (row, col) == (1, 4) else KEY
            label = "KeyRed" if color is KEY_RED else "KeyGreen" if color is KEY_GREEN else "Key"
            m.box(label, color, (0.42, 0.12, 0.26), pos=(-1.2 + col * 0.6, y, z), rot=(-slope, 0, 0), bevel=0.03)
    # tela: haste e painel virado para a frente
    m.cylinder("Base", DARK, 0.5, 0.12, pos=(0, 1.0, 0.85), segments=8)
    m.box("Base", DARK, (2.3, 1.05, 0.3), pos=(0, 1.62, 0.85), bevel=0.06)
    m.box("Screen", SCREEN, (2.0, 0.78, 0.06), pos=(0, 1.62, 0.68), material="Neon")
    return m


if __name__ == "__main__":
    lp.run(build)
