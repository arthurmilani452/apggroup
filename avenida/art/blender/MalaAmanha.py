"""A mala do AMANHÃ (Config.Tomorrow): a que só abre no dia seguinte. É a noite numa mala: azul de meia-noite, estrelas de quatro pontas, uma nuvem e, na
tranca, uma lua gorda dormindo de touca listrada. A caixa, a dobradiça e a alça são as das outras malas (Malas.py). Frente para -Z, Pivot na origem.

  MalaAmanha    em pé, a origem no meio do fundo. A dobradiça da Tampa, o meio da Alca e a argola são os números do Shared/MalaPose (Hinge, Grip e
                Locks.Amanha). Janela = o vidro redondo aceso da tampa: o vulto do achado que ela guarda, quem põe na frente dele é o MalaBench
                (MalaPose.Window). Cadeado1 = a lua; Sono e Acordada = as duas caras dela, uma de cada vez, e vão com ela.
  LuaAmanha, LuaAcordada
                a lua sozinha, maior e com mais faces, para as telas: dormindo (o bilhete do amanhã) e acordada (a volta).
  MalaEtiqueta  a plaquinha com o nome do achado, na beirada do tampo: a origem é o meio da face (MalaPose.Tag).

Rodar: python3 avenida/art/blender/build_all.py MalaAmanha"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import LojinhasKit as k  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import BRANCO, CREME, METAL, NEON, OURO, OURO2, TINTA, Mala, Peca, Q, estrela, gomos, ret, roda, shape_figura  # noqa: E402

LUA, CRATERA, TOUCA, BOCHECHA = C("FFE27A"), C("F2C552"), C("F0503C"), C("FF9D8A")
MEIO = -0.58  # o meio da grossura da lua, em z
CHATA = 0.8  # e quanto ela é achatada
ARGOLA = (0.0, 0.58, -0.478)  # MalaPose.Locks.Amanha


def arco(u):
    """O meio (x, y) e o raio da lua: u de 0 (a ponta de cima) a 1 (a de baixo). A barriga e a cara ficam para -X."""
    a = math.radians(50 + 260 * u)
    return 0.1 + 0.2 * math.cos(a), 0.29 + 0.2 * math.sin(a), 0.022 + 0.148 * math.sin(math.pi * u) ** 0.9


def pele(x, y, fora=0.0):
    """Onde fica a face da lua em (x, y), em z."""
    d, r = min((math.hypot(x - cx, y - cy), r) for cx, cy, r in (arco(i / 60) for i in range(61)))
    return MEIO - CHATA * math.sqrt(max(r * r - d * d, 0.0)) - fora


def lua(q, corpo, sono=None, acordada=None, fino=1.0):
    """A lua gorda de touca. corpo, sono e acordada = os rótulos (sem um deles: sem essa cara); fino = com quantas faces."""
    n, lados = round(10 * fino), round(9 * fino)
    pts = [arco(i / n) for i in range(n + 1)]
    g = Q(q, (0, 0, MEIO), scale=(1, 1, CHATA), label=corpo)
    g.tube(corpo, LUA, [(x, y, 0) for x, y, _ in pts], [r for _, _, r in pts], segments=lados, cap_rings=2)
    for x, y, r in ((-0.02, 0.105, 0.034), (-0.105, 0.135, 0.018), (0.075, 0.075, 0.022))[:3 if fino > 1 else 2]:  # as crateras da barriga
        q.dome(corpo, CRATERA, r, 0.008, pos=(x, y, pele(x, y, -0.003)), rot=(-90, 0, 0), segments=round(7 * fino), rings=1)
    # a touca listrada caindo para o lado, com a barra gorda e o pompom
    linha, raios = curve([(-0.05, 0.49, 0), (0.0, 0.6, 0), (0.1, 0.645, 0), (0.22, 0.61, 0), (0.33, 0.5, 0)], [0.15, 0.128, 0.1, 0.075, 0.048], 2)
    gomos(Q(q, (0, 0, MEIO), scale=(1, 1, 0.86), label=corpo), corpo, (TOUCA, BRANCO), linha, raios, lados=lados, gordo=1.03, magro=0.99)
    q.torus(corpo, BRANCO, 0.142, 0.048, pos=(-0.062, 0.452, MEIO), rot=(0, 0, 14), scale=(1.06, 1.1, 0.86), segments=round(11 * fino), tube_segments=round(5 * fino))
    q.sphere(corpo, BRANCO, 0.068, pos=(0.36, 0.445, MEIO), segments=round(8 * fino), rings=round(5 * fino))
    for s in (-1, 1):
        x = -0.09 + s * 0.098
        q.dome(corpo, BOCHECHA, 0.036, 0.012, pos=(x, 0.232, pele(x, 0.232, -0.004)), rot=(-90, 0, 0), scale=(1.15, 1, 0.85), segments=round(7 * fino), rings=1)

    def risco(label, cor, meio, pontos, r):
        """Um traço roliço em cima da pele."""
        linha = [(meio[0] + u, meio[1] + v) for u, v in pontos]
        q.tube(label, cor, [(x, y, pele(x, y, r * 0.3)) for x, y in linha], r, segments=4, cap_rings=1)
    if sono:
        for s in (-1, 1):  # os olhos fechados, com o cílio de fora
            x = -0.09 + s * 0.076
            risco(sono, TINTA, (x, 0.302), [(-0.045, 0.012), (-0.024, -0.012), (0.0, -0.02), (0.024, -0.012), (0.045, 0.012)], 0.012)
            risco(sono, TINTA, (x, 0.302), [(s * 0.036, 0.0), (s * 0.06, -0.018)], 0.009)
        q.dome(sono, C("7A2438"), 0.026, 0.016, pos=(-0.088, 0.19, pele(-0.088, 0.19, -0.004)), rot=(-90, 0, 0), scale=(1, 1, 1.15), segments=8, rings=1)
    if acordada:
        for s in (-1, 1):
            x = -0.09 + s * 0.07
            q.dome(acordada, BRANCO, 0.06, 0.03, pos=(x, 0.312, pele(x, 0.312, -0.01)), rot=(-90, 0, 0), scale=(1, 1, 1.2), segments=round(9 * fino), rings=2)
            q.dome(acordada, TINTA, 0.032, 0.014, pos=(x - s * 0.006, 0.31, pele(x, 0.312, 0.017)), rot=(-90, 0, 0), scale=(1, 1, 1.2), segments=8, rings=1)
            q.dome(acordada, BRANCO, 0.011, 0.006, pos=(x - s * 0.006 + 0.01, 0.327, pele(x, 0.312, 0.029)), rot=(-90, 0, 0), segments=6, rings=1)
        # o sorriso aberto, com a língua
        z = pele(-0.09, 0.19)
        boca = [(0.062 * math.cos(math.radians(a)), 0.055 * math.sin(math.radians(a))) for a in range(180, 361, 30)]
        q.aberta(acordada, C("7A2438"), shape_figura, pos=(-0.09, 0.212, z), pontos=boca, alto=0.012)
        q.aberta(acordada, C("FF7F8E"), shape_figura, pos=(-0.09, 0.182, z - 0.012), pontos=[(0.032 * math.cos(math.radians(a)), 0.02 * math.sin(math.radians(a))) for a in range(0, 360, 60)], alto=0.004)


def mala_amanha():
    """A mala da noite, com a janela redonda acesa e a lua dormindo na tranca."""
    noite, breu, nuvem = C("35459F"), C("1E2766"), C("6B80EC")
    a = Mala("MalaAmanha", [(0.07, 1.8, 0.68), (0.15, 1.97, 0.78), (0.34, 2.06, 0.83), (0.52, 2.0, 0.78)], [(0.57, 2.01, 0.79), (1.16, 2.05, 0.82), (1.31, 1.9, 0.68), (1.37, 1.64, 0.46)],
             0.22, noite, C("7A5BE0"), C("FFF0B0"))
    m, q = a.m, a.q
    for label in ("Janela", "Sono", "Acordada"):
        m.separate(label)
    a.friso("Corpo", OURO, 0.42, 0.515, 0.045, "Metal")
    a.friso("Tampa", OURO, 0.575, 0.67, 0.045, "Metal")
    a.quina("Corpo", breu, 0.08, 0.36, 0.2, 0.02)
    a.quina("Tampa", breu, 1.0, 1.335, 0.02, 0.17)
    # a janela: o aro de escotilha com os parafusos, e o vidro aceso
    z = a.frente(0.95)
    q.aberta("Tampa", OURO, k.shape_torno, pos=(0, 0.95, z + 0.03), rot=(-90, 0, 0), perfil=[(0.37, 0.0), (0.365, 0.075), (0.335, 0.1), (0.29, 0.08)], seg=16, topo=False, **METAL)
    for i in range(4):
        g = math.radians(45 + 90 * i)
        q.dome("Tampa", OURO2, 0.022, 0.014, pos=(0.332 * math.cos(g), 0.95 + 0.332 * math.sin(g), z - 0.066), rot=(-90, 0, 0), segments=5, rings=1, **METAL)
    q.aberta("Janela", C("FFC94F"), shape_figura, pos=(0, 0.95, z - 0.03), pontos=roda(0.3, 16), alto=0.0, beira=False, **NEON)
    # o céu: as estrelas de quatro pontas e a nuvem onde a lua dorme
    for label, cor, x, y, r, giro in (("Corpo", OURO, -0.63, 0.29, 0.095, 8), ("Corpo", CREME, 0.62, 0.29, 0.085, -8),
                                      ("Tampa", CREME, -0.66, 1.08, 0.115, 6), ("Tampa", OURO, -0.76, 0.79, 0.065, -8), ("Tampa", OURO, 0.68, 0.99, 0.125, -6)):
        a.adesivo(label, cor, estrela(r, 0.34, 4), x, y, giro, 0.028)
    for x, y, r in ((-0.33, 0.18, 0.12), (0.12, 0.22, 0.16), (0.33, 0.17, 0.11)):
        q.dome("Corpo", nuvem, r, 0.045, pos=(x, y, a.frente(y) + 0.004), rot=(-90, 0, 0), scale=(1.2, 1, 0.8), segments=9, rings=1)
    a.dobradicas(OURO2)
    a.alca(breu, OURO, 0.8, 1.64, 0.075)
    # a chapinha com a argola e, pendurada nela, a lua
    x, y, zz = ARGOLA
    q.aberta("Tampa", OURO, shape_figura, pos=(0, 0.64, a.frente(0.62) - 0.03), pontos=ret(0.3, 0.2, 0.05, 1), alto=0.045, **METAL)
    m.spin("Cadeado1", ARGOLA, (0, 0, 1))
    q.sweep("Cadeado1", OURO2, [(-0.07, y - 0.08, zz), (-0.06, y, zz - 0.01), (0, y + 0.035, zz - 0.02), (0.06, y, zz - 0.01), (0.07, y - 0.08, zz)], 0.022, segments=4, caps=False, **METAL)
    lua(Q(q, (0.01, 0.045, -0.07), scale=(0.88,) * 3), "Cadeado1", "Sono", "Acordada", fino=0.8)  # inteira em cima do tampo, sem tapar o vulto da janela
    return m


def sozinha(nome, sono, acordada):
    m = Peca(nome, 1500, view=(0.28, 0.24, -1.4))
    lua(Q(m), "Corpo", "Corpo" if sono else None, "Corpo" if acordada else None, fino=1.5)
    return m


def etiqueta():
    """A plaquinha de ouro com a face de papel creme: o texto é do jogo (o nome muda com o idioma)."""
    m = Peca("MalaEtiqueta", 300)
    q = Q(m)
    q.slab("Corpo", OURO, ret(2.36, 0.58, 0.2, 3), 0.07, pos=(0, 0, 0.025), plane="XY", bevel=0.02, segments=1, **METAL)
    q.aberta("Corpo", CREME, shape_figura, pos=(0, 0, 0), pontos=ret(2.24, 0.46, 0.15, 3), alto=0.03)
    for s in (-1, 1):  # os ganchinhos que a seguram no tampo
        q.sweep("Corpo", OURO2, [(s * 0.96, 0.2, 0.04), (s * 0.96, 0.36, 0.02), (s * 0.96, 0.4, 0.1)], 0.032, segments=5, **METAL)
        q.dome("Corpo", OURO2, 0.05, 0.03, pos=(s * 0.96, 0.225, -0.01), rot=(-90, 0, 0), segments=7, rings=1, **METAL)
    return m


def build():
    return [mala_amanha(), sozinha("LuaAmanha", True, False), sozinha("LuaAcordada", False, True), etiqueta()]


if __name__ == "__main__":
    lp.run(build)
