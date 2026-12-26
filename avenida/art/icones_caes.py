"""
Figurinhas dos guardas da casa: o rosto de cada cachorro com a cara que é dele (cao_1 a cao_5), o osso (cao_osso), a patinha (cao_pata), o carinho
(cao_coracao), o sono (cao_zzz) e a bronca de quem rosnou (cao_bronca). Os rostos são os próprios modelos do blender/Caes.py, em pose e arredondados
só na foto; os outros são desenhados aqui. Fundo transparente e o contorno escuro dos outros ícones (icones_base.render). Saída:
avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_caes.py                # todas
  python3 avenida/art/icones_caes.py cao_1 cao_zzz  # só essas
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import Caes  # noqa: E402
import lowpoly as lp  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Q, shape_figura  # noqa: E402

EDGE = 11  # o contorno, em pixels: a figurinha aparece pequena
CARA = ("Cabeca", "Boca", "OlhoE", "OlhoD", "OrelhaE", "OrelhaD", "CabecaE", "BocaE", "OlhosE", "CabecaD", "BocaD", "OlhosD")
ABRE = Caes.OLHO_ABRE


def folha(nome):
    m = lp.Model(nome, 99999, view=(0, 0, -1))
    m.pivot()
    return m


def rosto(desenha, giros, some=(), muda=None):
    """Só a cabeça (ou as três), na pose dada. some: os rótulos que ficam de fora (a pálpebra toda aberta só atrapalha a sobrancelha na foto).
    muda: rótulo da cabeça -> matriz que a tira do lugar, com o que vai junto dela."""
    def make():
        cao = desenha()
        gira = Caes.pose(cao.name, {"OlhosD": ("X", ABRE), **giros})
        m = folha("Rosto")
        for rotulo in CARA:
            grupos = {k: g for k, g in cao.groups.items() if g["label"] == rotulo and rotulo not in some}
            if grupos:
                parte = lp.Model(cao.name + rotulo, 99999, view=(0, 0, -1))
                parte.groups = grupos
                dona = rotulo if rotulo.startswith("Cabeca") else Caes.pai(cao.name, rotulo)
                base.junta(m, parte, (muda or {}).get(dona, lp.place()) @ gira[rotulo])
        return m
    return make


def osso():
    """O osso de desenho animado, gordinho, um tiquinho torto."""
    m = folha("Osso")
    q = Q(m, (0, 0, 0), (0, 0, 33))
    creme = C("FFF3DF")
    linha, raios = curve([(-1.25, 0.0, 0), (-0.6, 0.05, 0), (0, 0.07, 0), (0.6, 0.05, 0), (1.25, 0.0, 0)], [0.42, 0.33, 0.31, 0.33, 0.42], 4)
    q.tube("Osso", creme, [tuple(p) for p in linha], list(raios), segments=24, cap_rings=4)
    for s in (-1, 1):
        for t, r in ((-1, 0.5), (1, 0.54)):
            q.sphere("Osso", creme, r, pos=(s * 1.42, t * 0.42, 0), rot=(0, 0, s * t * 30), scale=(1.06, 0.94, 0.86), segments=26, rings=16)
    return m


def almofada(q, cor, x, y, z, a, b, giro=0.0, alto=0.3):
    q.sphere("Pata", cor, 1.0, pos=(x, y, z), rot=(0, 0, giro), scale=(a, b, alto), segments=20, rings=12)


def pata():
    """A patinha de dar oi: fofa, creme, com as almofadinhas cor-de-rosa."""
    m = folha("Patinha")
    q = Q(m)
    pelo, rosa = C("FFF1DC"), C("FF8FA6")
    almofada(q, pelo, 0, -0.12, 0.1, 1.0, 0.92, alto=0.42)
    for s in (-1, 1):
        almofada(q, pelo, s * 0.86, 0.62, 0.06, 0.38, 0.48, giro=-s * 28, alto=0.36)
        almofada(q, pelo, s * 0.32, 0.98, 0.02, 0.4, 0.52, giro=-s * 8, alto=0.38)
        almofada(q, rosa, s * 0.88, 0.68, -0.26, 0.2, 0.27, giro=-s * 28, alto=0.12)
        almofada(q, rosa, s * 0.33, 1.05, -0.3, 0.21, 0.29, giro=-s * 8, alto=0.12)
        almofada(q, rosa, s * 0.26, -0.3, -0.24, 0.36, 0.3, giro=s * 24, alto=0.16)
    almofada(q, rosa, 0, -0.04, -0.27, 0.42, 0.34, alto=0.16)
    # o tufo de pelo do pulso
    for x, g in ((-0.5, 24), (0.0, 0), (0.5, -24)):
        almofada(q, C("F3D9B4"), x, -0.92, 0.12, 0.36, 0.34, giro=g, alto=0.3)
    return m


def coracao():
    """O carinho: um coração gordo com uma patinha carimbada."""
    m = folha("Coracao")
    q = Q(m)
    q.add("Coracao", C("F23D5E"), base.shape_heart, lp.place((0, 0, 0)), scale=1.0, depth=0.62)
    creme = C("FFE9D2")
    lo = min(v.co.z for g in m.groups.values() if g["label"] == "Coracao" for v in g["bm"].verts)
    ys = [v.co.y for g in m.groups.values() if g["label"] == "Coracao" for v in g["bm"].verts]
    alto = max(ys) - min(ys)
    k, y = alto / 3.6, (max(ys) + min(ys)) / 2 + alto * 0.02
    almofada(q, creme, 0, y - 0.18 * k, lo + 0.05, 0.42 * k, 0.33 * k, alto=0.1 * k)
    for s in (-1, 1):
        almofada(q, creme, s * 0.5 * k, y + 0.2 * k, lo + 0.05, 0.16 * k, 0.21 * k, giro=-s * 24, alto=0.09 * k)
        almofada(q, creme, s * 0.19 * k, y + 0.42 * k, lo + 0.05, 0.17 * k, 0.23 * k, giro=-s * 6, alto=0.09 * k)
    # o brilho de bala, no ombro do coração
    topo = max(ys)
    for dx, dy, a, b, g in ((1.02, 0.5, 0.13, 0.36, 42), (1.4, 1.02, 0.1, 0.13, 16)):
        almofada(q, C("FFC2CC"), dx * k, topo - dy * k, lo + 0.07, a * k, b * k, giro=g, alto=0.06 * k)
    return m


def zzz():
    """O sono: três Z gordinhos subindo, cada um de um jeito, como massinha enrolada à mão."""
    m = folha("Sono")
    q = Q(m)
    for x, y, t, giro, cor in ((1.55, -1.45, 0.56, 14, "8FD3FF"), (0.62, -0.35, 0.86, -8, "A9B8FF"), (-0.95, 1.2, 1.3, 10, "C9A6FF")):
        f = Q(q, (x, y, -0.25 * t), (0, 0, giro), (t, t, t))
        # um traço só: a barra de cima arqueada, a volta, a perna e a barra de baixo com o rabinho para cima
        linha, raios = curve([(0.62, 0.52, 0), (0.1, 0.66, 0), (-0.5, 0.58, 0), (-0.62, 0.46, 0), (-0.3, 0.1, 0), (0.28, -0.32, 0), (0.58, -0.6, 0), (0.4, -0.7, 0), (-0.1, -0.62, 0), (-0.62, -0.72, 0), (-0.76, -0.56, 0)],
                             [0.16, 0.2, 0.2, 0.19, 0.17, 0.17, 0.19, 0.2, 0.2, 0.19, 0.13], 3)
        f.tube("Z", C(cor), [tuple(p) for p in linha], list(raios), segments=14, cap_rings=4)
    return m


def bronca():
    """A bronca: um "!" que rosna, de sobrancelha franzida e dente de fora."""
    m = folha("Bronca")
    q = Q(m)
    vermelho, escuro, branco = C("F0382F"), C("2A2233"), C("FFF8EC")
    f = Q(q, (0, 0, 0), (0, 0, -9))
    f.lathe("Grito", vermelho, [(0.0, -1.0), (0.3, -0.96), (0.44, -0.78), (0.66, 0.2), (0.88, 1.1), (0.9, 1.45), (0.74, 1.8), (0.42, 1.98), (0.0, 2.02)], segments=30, scale=(1, 1, 0.66))
    f.sphere("Grito", vermelho, 0.47, pos=(0, -1.66, 0), scale=(1, 0.94, 0.8), segments=24, rings=14)
    for s in (-1, 1):
        f.sphere("Olho", branco, 1.0, pos=(s * 0.34, 1.2, -0.5), rot=(0, 0, s * 12), scale=(0.28, 0.28, 0.12), segments=20, rings=12)
        f.sphere("Olho", escuro, 1.0, pos=(s * 0.27, 1.15, -0.61), scale=(0.13, 0.15, 0.05), segments=16, rings=8)
        f.tube("Olho", escuro, [(s * 0.06, 1.27, -0.66), (s * 0.36, 1.42, -0.64), (s * 0.68, 1.68, -0.48)], [0.12, 0.12, 0.08], segments=12, cap_rings=3)
    # a boca aberta de lado a lado, com os dentes de cima e de baixo
    boca = [(-0.5, 0.62), (-0.25, 0.7), (0.0, 0.64), (0.25, 0.7), (0.5, 0.62), (0.44, 0.34), (0.22, 0.2), (0.0, 0.18), (-0.22, 0.2), (-0.44, 0.34)]
    f.aberta("Boca", escuro, shape_figura, pos=(0, 0, -0.5), pontos=boca, alto=0.12, beira=True)
    for x, y, t in ((-0.34, 0.68, -0.26), (-0.12, 0.69, -0.17), (0.12, 0.69, -0.17), (0.34, 0.68, -0.26), (-0.22, 0.2, 0.18), (0.0, 0.17, 0.15), (0.22, 0.2, 0.18)):
        f.lathe("Dente", branco, [(0.0, 0.02), (0.105, 0.0), (0.075, t * 0.5), (0.0, t)] if t > 0 else [(0.0, t), (0.075, t * 0.5), (0.105, 0.0), (0.0, 0.02)], segments=12, pos=(x, y, -0.62), scale=(1, 1, 0.6))
    return m


FRENTE = (-0.5, 0.12, -1.4)
FALTA = ("OlhoE", "OlhoD")
LADO = {"CabecaE": lp.place((0.12, 0.36, 0.3)), "CabecaD": lp.place((-0.08, 0.36, 0.3))}
ICONS = {
    # o caramelo late de alegria; a salsicha levanta voo; o marombeiro encara; o agente olha por cima dos óculos; e as três não concordam em nada
    "cao_1": (rosto(Caes.caramelo, {"Boca": ("X", -30), "Cabeca": ("Z", 7), "OrelhaE": ("Z", -10), "OlhoE": ("X", ABRE), "OlhoD": ("X", ABRE)}), FRENTE),
    "cao_2": (rosto(Caes.salsicha, {"Boca": ("X", -16), "Cabeca": ("Z", -6), "OrelhaE": ("Z", -8), "OrelhaD": ("Z", 24)}, FALTA), FRENTE),
    "cao_3": (rosto(Caes.marombeiro, {"OlhoE": ("X", 44), "OlhoD": ("X", 52), "Cabeca": ("Z", 4), "Boca": ("X", -7)}), FRENTE),
    "cao_4": (rosto(Caes.agente, {"Cabeca": ("X", -7)}, FALTA), FRENTE),
    "cao_5": (rosto(Caes.tres_cabecas, {"Boca": ("X", -24), "BocaD": ("X", -18), "CabecaE": ("Z", 6), "CabecaD": ("Z", 6)}, FALTA + ("OlhosD",), LADO), (-0.28, 0.14, -1.4)),
    "cao_osso": (osso, (-0.25, 0.3, -1.4)),
    "cao_pata": (pata, (-0.2, 0.18, -1.4)),
    "cao_coracao": (coracao, (-0.3, 0.2, -1.4)),
    "cao_zzz": (zzz, (-0.25, 0.15, -1.4)),
    "cao_bronca": (bronca, (-0.3, 0.12, -1.4)),
}


def desenha(nome):
    build, view = ICONS[nome]
    base.render(base.item_da_fuga(build, view)(), os.path.join(base.OUT, nome + ".png"), EDGE)


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        desenha(nome)
        print("ok", nome)
