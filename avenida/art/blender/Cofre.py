"""Cofre da base: caixa de aço escura com pezinhos, porta com dobradiças, roda de abrir prateada e
mostrador amarelo. A porta fica no +Z, do lado da porta da casa (igual ao VaultDial do PlotBuilder).
Centro na origem, 3,2 x 3 x 2,4 studs (Config.PlotLook.Vault.Size)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

STEEL = lp.rgb(60, 62, 72)
DOOR = lp.rgb(84, 88, 102)
TRIM = lp.rgb(36, 38, 44)
DIAL = lp.rgb(255, 200, 61)
SILVER = lp.rgb(205, 212, 222)
BOLT = lp.rgb(255, 200, 61)


def build():
    m = lp.Model("Cofre", view=(1.0, 0.75, 1.4))
    m.box("Body", STEEL, (3.2, 2.7, 2.2), pos=(0, 0.15, -0.1), bevel=0.14, segments=2, material="Metal")
    for x in (-1.3, 1.3):
        for z in (-0.95, 0.75):
            m.box("Feet", TRIM, (0.36, 0.3, 0.36), pos=(x, -1.35, z), bevel=0.05)
    # porta (+Z) com moldura, dobradiças e parafusos
    m.box("Door", DOOR, (2.6, 2.2, 0.12), pos=(0, 0.15, 1.04), bevel=0.05, material="Metal")
    for y in (-0.5, 0.8):
        m.cylinder("Feet", TRIM, 0.42, 0.09, pos=(-1.38, y, 1.04), segments=8)
    for x in (-1.1, 1.1):
        for y in (-0.78, 1.08):
            m.sphere("Bolt", BOLT, 0.07, pos=(x, y, 1.1), segments=8, rings=6)
    # mostrador
    m.cylinder("Dial", DIAL, 0.12, 0.45, pos=(-0.35, 0.35, 1.14), axis="Z", segments=16, bevel=0.03)
    m.cylinder("Feet", TRIM, 0.08, 0.16, pos=(-0.35, 0.35, 1.22), axis="Z", segments=10)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.box("Feet", TRIM, (0.04, 0.1, 0.03), pos=(-0.35 + 0.36 * math.cos(a), 0.35 + 0.36 * math.sin(a), 1.205),
              rot=(0, 0, math.degrees(a) + 90))
    # roda de abrir
    m.torus("Wheel", SILVER, 0.34, 0.05, pos=(0.65, 0.05, 1.2), rot=(90, 0, 0), segments=14, tube_segments=6,
            material="Metal")
    for k in range(3):
        m.box("Wheel", SILVER, (0.68, 0.06, 0.06), pos=(0.65, 0.05, 1.2), rot=(0, 0, 60 * k), material="Metal")
    m.cylinder("Wheel", SILVER, 0.12, 0.09, pos=(0.65, 0.05, 1.24), axis="Z", segments=10, material="Metal")
    return m


if __name__ == "__main__":
    lp.run(build)
