"""Ventosa de vidraceiro (a cena do item Raro das vitrines, Acts.Cut em src/ReplicatedStorage/Shared/RobItemsBig.luau): o copo de borracha
preta, o corpo amarelo e a alça com punho. A origem no meio da base, a borracha embaixo (y = 0 encosta no vidro) e a alça em +Y: a mão
segura no punho, em y = 1."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

RUBBER = lp.rgb(44, 46, 60)
EDGE = lp.rgb(76, 80, 100)
BODY = lp.rgb(255, 196, 46)
DEEP = lp.rgb(226, 140, 26)
RED = lp.rgb(232, 50, 60)

GRIP = 1.0  # a altura do punho


def build():
    m = lp.Model("Ventosa", limit=lp.GEAR_TRIS, view=(1.0, 0.8, -1.3))
    # o copo de borracha: a aba larga que gruda e o cone até o corpo
    m.lathe("Aba", EDGE, [(0.0, 0.0), (0.66, 0.0), (0.68, 0.05), (0.62, 0.11)], segments=14)
    m.lathe("Copo", RUBBER, [(0.62, 0.11), (0.45, 0.22), (0.33, 0.36), (0.0, 0.37)], segments=14)
    # o corpo, com o botão vermelho de soltar o ar
    m.cylinder("Corpo", BODY, 0.2, 0.36, pos=(0, 0.42, 0), segments=10)
    m.cylinder("Botao", RED, 0.12, 0.14, pos=(0, 0.57, 0), segments=8)
    # a alça em arco e o punho de borracha
    m.sweep("Alca", BODY, [(-0.3, 0.44, 0), (-0.52, 0.62, 0), (-0.5, 0.9, 0), (-0.36, GRIP, 0), (0.36, GRIP, 0), (0.5, 0.9, 0), (0.52, 0.62, 0), (0.3, 0.44, 0)], 0.1, segments=5)
    m.cylinder("Punho", RUBBER, 0.62, 0.15, pos=(0, GRIP, 0), axis="X", segments=8)
    for x in (-0.34, 0.34):
        m.cylinder("Anel", DEEP, 0.08, 0.18, pos=(x, GRIP, 0), axis="X", segments=8)
    return m


if __name__ == "__main__":
    lp.run(build)
