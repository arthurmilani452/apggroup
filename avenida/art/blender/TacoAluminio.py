"""Taco de alumínio (arma 6): prata azulada, pega preta, faixas amarela e vermelha de brinquedo.
Em pé no eixo Y, Handle na origem, 4,2 studs, como o LENGTH do WeaponBuilder."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

SILVER = lp.rgb(196, 210, 228)
GRIP = lp.rgb(40, 42, 50)
YELLOW = lp.rgb(255, 206, 54)
RED = lp.rgb(235, 64, 64)
KNOB = lp.rgb(150, 162, 180)


def build():
    m = lp.Model("TacoAluminio", limit=lp.WEAPON_TRIS)
    m.lathe("Bat", SILVER, [(0.0, -0.7), (0.16, -0.7), (0.16, 0.8), (0.19, 1.1), (0.26, 1.7), (0.34, 2.3),
                            (0.37, 2.8), (0.37, 3.05), (0.35, 3.2), (0.3, 3.28), (0.0, 3.3)], segments=14,
            material="Metal")
    m.lathe("Knob", KNOB, [(0.0, -0.9), (0.22, -0.89), (0.26, -0.82), (0.24, -0.72), (0.17, -0.66),
                           (0.0, -0.66)], segments=14, material="Metal")
    m.cylinder("Grip", GRIP, 1.35, 0.178, pos=(0, 0.02, 0), segments=14)
    m.cylinder("Grip", GRIP, 0.08, 0.2, pos=(0, 0.72, 0), segments=14)
    m.cylinder("StripeA", YELLOW, 0.16, 0.24, pos=(0, 1.3, 0), radius2=0.255, segments=14)
    m.cylinder("StripeB", RED, 0.16, 0.285, pos=(0, 1.62, 0), radius2=0.3, segments=14)
    return m


if __name__ == "__main__":
    lp.run(build)
