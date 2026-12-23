"""Saquinho de areia (a troca do item Épico das vitrines, Acts.Swap em src/ReplicatedStorage/Shared/RobItemsBig.luau): pano claro, baixo e
redondo, com um remendo azul costurado e a boca franzida amarrada com cordão vermelho. Nada de "$" nem de notas: não é o Malote. A origem no
meio da base."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

CLOTH = lp.rgb(240, 228, 200)
SHADE = lp.rgb(214, 196, 158)
CORD = lp.rgb(226, 60, 62)
PATCH = lp.rgb(74, 134, 214)
STITCH = lp.rgb(255, 246, 226)


def build():
    m = lp.Model("SacoAreia", limit=lp.GEAR_TRIS, view=(1.0, 0.7, -1.4))
    # a barriga pesada, mais larga embaixo, e a boca franzida que abre em cima do nó
    m.lathe("Fundo", SHADE, [(0.0, 0.0), (0.5, 0.02), (0.66, 0.16)], segments=11)
    m.lathe("Pano", CLOTH, [(0.66, 0.16), (0.72, 0.4), (0.62, 0.7), (0.38, 0.94), (0.2, 1.04)], segments=11)
    m.lathe("Boca", CLOTH, [(0.18, 1.02), (0.3, 1.2), (0.38, 1.38), (0.0, 1.26)], segments=9)
    m.torus("Cordao", CORD, 0.2, 0.075, pos=(0, 1.05, 0), segments=9, tube_segments=4)
    m.sweep("Cordao", CORD, [(0.12, 1.05, -0.2), (0.3, 0.92, -0.42), (0.34, 0.7, -0.6)], 0.05, segments=4)
    m.sweep("Cordao", CORD, [(-0.05, 1.05, -0.22), (-0.16, 0.9, -0.46), (-0.12, 0.74, -0.6)], 0.05, segments=4)
    # o remendo, com dois pontos de costura em cruz, na frente e atrás, encostado na barriga
    for turned in (0, 180):
        a = math.radians(turned + 20)
        x, z = -math.sin(a), -math.cos(a)
        m.box("Remendo", PATCH, (0.44, 0.38, 0.06), pos=(x * 0.655, 0.42, z * 0.655), rot=(0, turned + 20, 0))
        for turn in (45, -45):
            m.box("Ponto", STITCH, (0.3, 0.05, 0.04), pos=(x * 0.695, 0.42, z * 0.695), rot=(0, turned + 20, turn))
    return m


if __name__ == "__main__":
    lp.run(build)
