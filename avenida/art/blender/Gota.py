"""Gota de suor de desenho animado (a cena da corda do item Lendário das vitrines, Acts.Rope em src/ReplicatedStorage/Shared/RobItemsBig.luau):
azul vivo, gorda embaixo e com a ponta torta em cima, com o brilho branco dos dois lados. A origem no meio da base."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

WATER = lp.rgb(70, 178, 255)
DEEP = lp.rgb(36, 128, 236)
SHINE = lp.rgb(244, 252, 255)


def build():
    m = lp.Model("Gota", limit=lp.GEAR_TRIS, view=(1.0, 0.5, -1.4))
    m.lathe("Fundo", DEEP, [(0.0, 0.0), (0.15, 0.025), (0.245, 0.12)], segments=12)
    m.lathe("Agua", WATER, [(0.245, 0.12), (0.275, 0.25), (0.235, 0.4), (0.14, 0.56), (0.06, 0.7), (0.0, 0.82)], segments=12)
    # o brilho: uma risca e um pingo, na frente e atrás, para aparecer dos dois lados
    for side in (-1, 1):
        m.sphere("Brilho", SHINE, 0.07, pos=(-0.115 * side, 0.34, 0.2 * side), scale=(0.75, 1.5, 0.5), rot=(0, 0, 14 * side), segments=8, rings=5)
        m.sphere("Brilho", SHINE, 0.035, pos=(-0.14 * side, 0.17, 0.205 * side), scale=(1, 1, 0.6), segments=6, rings=4)
    return m


if __name__ == "__main__":
    lp.run(build)
