"""
A figurinha do CHAMAR AMIGO (FriendSeat e FriendPanel): amigo_mais, dois ladrõezinhos de gorro encostados um no outro, com o "+" verde na frente. São as
caras da Opinião (icones_base.cara), a do amigo com outra pele, outro gorro e o cabelo aparecendo. Fundo transparente e o contorno escuro dos outros
ícones (icones_base.render). Saída: avenida/art/icons/amigo_mais.png, 512 × 512.

  python3 avenida/art/icones_amigos.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import lowpoly as lp  # noqa: E402

PELE, PELE_AMIGO = lp.rgb(255, 200, 142), lp.rgb(170, 108, 68)
NARIZ, NARIZ_AMIGO = lp.rgb(255, 160, 110), lp.rgb(138, 80, 50)
LARANJA, LARANJA_ESCURO = lp.rgb(255, 146, 30), lp.rgb(222, 104, 12)
CABELO = lp.rgb(52, 34, 30)
VERDE, VERDE_ESCURO = lp.rgb(64, 206, 84), lp.rgb(24, 132, 58)
TROCA = {PELE: PELE_AMIGO, NARIZ: NARIZ_AMIGO, base.BLUE: LARANJA, base.BLUE_DARK: LARANJA_ESCURO}


def amigo():
    m = base.cara(3)()
    m.name = "amigo"  # as peças dele não se juntam às do outro
    for g in m.groups.values():
        g["color"] = TROCA.get(g["color"], g["color"])
    # o cabelo cacheado que escapa do gorro, dos dois lados
    for s in (-1, 1):
        for x, y, r in ((2.42, 0.72, 0.62), (2.74, 0.02, 0.66), (2.6, -0.72, 0.6), (2.2, -1.32, 0.5)):
            m.sphere("Cabelo", CABELO, r, (s * x, y, 0.62), segments=24, rings=14)
    return m


def dupla():
    m = lp.Model("amigo_mais", limit=10**9, view=(0.1, 0.1, -1.25), sharp=math.radians(50))
    base.junta(m, amigo(), lp.place((-1.95, 0.75, 2.6), (0, -10, -7)))
    base.junta(m, base.cara(3)(), lp.place((1.45, 0, 0), (0, 12, 5)))
    # o "+", gordo, numa bola verde: na frente dos dois, no pé
    x, y = -2.35, -1.75
    m.cylinder("Bola", VERDE_ESCURO, 0.7, 1.78, (x, y, -2.6), axis="Z", segments=56, bevel=0.24)
    m.cylinder("Bola", VERDE, 0.5, 1.5, (x, y, -2.9), axis="Z", segments=56, bevel=0.2)
    m.box("Mais", base.WHITE, (1.96, 0.62, 0.42), (x, y, -3.24), bevel=0.2, segments=5)
    m.box("Mais", base.WHITE, (0.62, 1.96, 0.42), (x, y, -3.27), bevel=0.2, segments=5)  # um tico na frente: as duas faces não brigam
    return m


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    base.render(dupla(), os.path.join(base.OUT, "amigo_mais.png"))
    print("ok amigo_mais", flush=True)
