"""O aparelho de gambiarra do hacker (a cena do Lendário, Shared/RobItemsHack.luau): uma calculadora enrolada em fita isolante, com a antena
de rádio e um chumaço de palha de aço na ponta. A origem no meio do corpo, a tela e as teclas em -Z (de frente para quem segura) e a antena
em +Y."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from Esteiras import soft  # noqa: E402

CREAM = lp.rgb(238, 222, 184)
LCD = lp.rgb(203, 206, 176)
KEY = lp.rgb(70, 74, 92)
RED = lp.rgb(240, 66, 58)
TAPE = lp.rgb(38, 38, 46)
ROD = lp.rgb(150, 156, 170)
WOOL = lp.rgb(128, 134, 150)


def build():
    m = lp.Model("Geringonca", limit=lp.GEAR_TRIS, view=(0.7, 0.5, -1.6))
    soft(m, "Corpo", CREAM, (1.05, 1.45, 0.24), (0, 0, 0), 0.16, bevel=0.06, segments=1, steps=2)
    m.box("Tela", LCD, (0.8, 0.34, 0.05), pos=(0, 0.42, -0.13))
    for i in range(6):
        m.box("Tecla", RED if i == 5 else KEY, (0.2, 0.2, 0.1), pos=(-0.27 + 0.27 * (i % 3), 0.02 - 0.28 * (i // 3), -0.14))
    m.box("Fita", TAPE, (1.13, 0.2, 0.3), pos=(0, -0.57, 0), rot=(0, 0, 9))
    m.box("Fita", TAPE, (0.3, 0.16, 0.3), pos=(0.38, 0.72, 0.03), rot=(0, 0, -12))
    m.cylinder("Antena", ROD, 1.15, 0.045, pos=(0.42, 1.2, 0.04), rot=(0, 0, -8), segments=5, material="Metal")
    m.blob("Palha", WOOL, 0.24, pos=(0.5, 1.8, 0.04), subdivisions=1, lumps=0.25, seed=4)
    return m


if __name__ == "__main__":
    lp.run(build)
