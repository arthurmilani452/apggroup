"""Estilingue (arma 5): forquilha de madeira em Y, elástico laranja e pedra cinza na bolsinha.
Em pé no eixo Y, Handle na origem, 2,2 studs, como o LENGTH do WeaponBuilder."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

WOOD = lp.rgb(186, 116, 60)
WRAP = lp.rgb(118, 70, 36)
BAND = lp.rgb(255, 140, 40)
POUCH = lp.rgb(200, 92, 30)
STONE = lp.rgb(150, 152, 162)


def build():
    m = lp.Model("Estilingue", limit=lp.WEAPON_TRIS, view=(0.8, 0.5, -1.5))
    m.sweep("Wood", WOOD, [(0, -0.5, 0), (0, -0.2, 0), (0, 0.2, 0), (0, 0.42, 0)], [0.13, 0.15, 0.16, 0.17], segments=8)
    m.sphere("Wood", WOOD, 0.14, pos=(0, -0.5, 0), segments=8, rings=6)
    for side in (-1, 1):
        m.sweep("Wood", WOOD, [(0, 0.38, 0), (side * 0.16, 0.62, 0), (side * 0.36, 0.95, 0), (side * 0.47, 1.25, 0),
                               (side * 0.5, 1.45, 0)], [0.16, 0.14, 0.125, 0.115, 0.11], segments=8)
        m.sphere("Wood", WOOD, 0.11, pos=(side * 0.5, 1.45, 0), segments=8, rings=6)
        # elástico amarrado na ponta e puxado para a bolsinha
        m.cylinder("Band", BAND, 0.16, 0.135, pos=(side * 0.485, 1.3, 0), rot=(0, 0, side * 8), segments=8)
        m.sweep("Band", BAND, [(side * 0.48, 1.3, 0.1), (side * 0.3, 1.24, 0.24), (side * 0.14, 1.2, 0.34)], 0.04,
                segments=6)
    m.cylinder("Wrap", WRAP, 0.6, 0.175, pos=(0, -0.15, 0), segments=8)
    m.sphere("Pouch", POUCH, 0.17, pos=(0, 1.2, 0.36), scale=(1.3, 0.8, 0.7), segments=8, rings=6)
    m.sphere("Stone", STONE, 0.12, pos=(0, 1.24, 0.31), segments=8, rings=6)
    return m


if __name__ == "__main__":
    lp.run(build)
