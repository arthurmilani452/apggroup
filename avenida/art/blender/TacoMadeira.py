"""Taco de madeira (arma 3): madeira clara, cabo com fita vermelha e pomo escuro. Em pé no eixo Y,
Handle (pega) na origem, 3,6 studs de comprimento, como o LENGTH do WeaponBuilder."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

WOOD = lp.rgb(222, 160, 88)
WOOD_DARK = lp.rgb(150, 92, 46)
TAPE = lp.rgb(214, 48, 48)
TAPE_DARK = lp.rgb(120, 24, 30)


def build():
    m = lp.Model("TacoMadeira", limit=lp.WEAPON_TRIS)
    # corpo: cabo fino que engrossa até a ponta arredondada
    m.lathe("Bat", WOOD, [(0.0, -0.58), (0.15, -0.58), (0.15, 0.62), (0.17, 0.9), (0.22, 1.4), (0.28, 1.9),
                          (0.32, 2.3), (0.325, 2.48), (0.3, 2.64), (0.22, 2.75), (0.0, 2.8)], segments=14)
    # pomo
    m.lathe("Knob", WOOD_DARK, [(0.0, -0.8), (0.2, -0.79), (0.25, -0.72), (0.23, -0.62), (0.16, -0.55),
                                (0.0, -0.55)], segments=14)
    # fita da pega com três voltas escuras
    m.cylinder("Tape", TAPE, 1.05, 0.168, pos=(0, 0.0, 0), segments=14)
    for y in (-0.38, 0.0, 0.38):
        m.cylinder("TapeLine", TAPE_DARK, 0.07, 0.172, pos=(0, y, 0), rot=(0, 0, 8), segments=14)
    return m


if __name__ == "__main__":
    lp.run(build)
