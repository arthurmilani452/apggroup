"""
A turma dos desenhos (veja desenhos_base.py): os bichos do jogo, mascarados. Cada função desenha o bicho em pé, com os pés em y = 0 e olhando para +Z
(para quem olha), com uns 4 de altura; quem chama gira.
"""
import math

from desenhos_base import *  # noqa: F401,F403
from desenhos_base import BRANCO, C, NOITE, OURO, TINTA, aim, macio, no_da_mascara, olho, on_ball, shape_faixa, shape_torto
from mathutils import Vector


def pombo(m, mascara=True):
    corpo, asa, escura = C(150, 164, 206), C(186, 198, 232), C(84, 94, 142)
    verde, roxo, pe = C(46, 188, 156), C(148, 96, 206), C(255, 112, 138)
    # o corpo de pera, inclinado, e o rabo em leque
    m.sphere("Corpo", corpo, 1.0, (0, 1.42, -0.1), rot=(-14, 0, 0), scale=(1.02, 0.98, 1.36), segments=44, rings=28)
    for k, a in enumerate((-22, 0, 22)):
        with m.em((0, 1.35, -1.25), (16, a, 0)):
            m.sphere("Rabo", escura if k != 1 else C(104, 114, 164), 0.42, (0, 0, -0.72), scale=(0.72, 0.26, 1.7), segments=28, rings=16)
    # o pescoço de óleo: roxo embaixo, verde em cima
    m.sphere("Peito", roxo, 0.8, (0, 1.86, 0.5), scale=(1.0, 0.86, 0.92), segments=36, rings=22)
    m.sphere("Pescoco", verde, 0.72, (0, 2.3, 0.56), scale=(1.0, 0.8, 0.96), segments=36, rings=22)
    cab, h = (0, 3.0, 0.62), (0.84, 0.8, 0.84)
    m.sphere("Cabeca", C(118, 132, 184), 1.0, cab, scale=h, segments=44, rings=28)
    if mascara:
        m.add("Mascara", NOITE, shape_faixa, c=cab, h=h, y0=-0.2, y1=0.42, fora=0.05)
        no_da_mascara(m, (0, cab[1] + 0.08, cab[2] - 0.9), lado=-1)
    for s in (-1, 1):
        olho(m, cab, tuple(v + 0.05 for v in h), (s * 0.56, 0.12, 0.84), 0.38, olha=(-0.25, 0.05), branco=C(255, 236, 190) if not mascara else BRANCO)
    # o bico, com a carninha branca em cima
    with m.em((0, 2.78, 1.38), (96, 0, 0)):
        m.lathe("Bico", C(255, 190, 40), macio([(0.0, -0.25), (0.27, -0.2), (0.24, 0.1), (0.13, 0.42), (0.0, 0.56)]), segments=30)
    m.sphere("Cera", BRANCO, 0.2, (0, 2.97, 1.44), scale=(1.15, 0.7, 0.9), segments=22, rings=14)
    # as asas, com as duas listras de pombo de praça
    for s in (-1, 1):
        with m.em((s * 0.94, 1.5, -0.12), (-14, s * 8, s * 6)):
            m.sphere("Asa", asa, 1.0, (0, 0, -0.2), scale=(0.26, 0.66, 1.22), segments=36, rings=22)
            for z in (-0.42, -0.86):
                m.tube("Listra", escura, [(s * 0.25, 0.42, z + 0.1), (s * 0.31, 0.0, z), (s * 0.22, -0.42, z - 0.16)], 0.1, segments=12)
    for s in (-1, 1):
        m.tube("Pe", pe, [(s * 0.36, 0.7, 0.05), (s * 0.38, 0.14, 0.12)], 0.12, segments=14)
        for a in (-34, 0, 34):
            x = math.radians(a)
            m.tube("Pe", pe, [(s * 0.38, 0.12, 0.1), (s * 0.38 + 0.46 * math.sin(x), 0.09, 0.1 + 0.46 * math.cos(x))], 0.1, segments=12)
