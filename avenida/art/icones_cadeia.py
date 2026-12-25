"""
Ícones da Delegacia da Avenida e do túnel da casa: a fuga (prisao_fuga), as quatro colheres (colher_pau, colher_ferro, colher_ouro, colher_diamante) e
o túnel (tunel). São os próprios modelos do blender/Cadeia.py e do blender/Tunel.py, montados e arredondados só na foto, com o fundo transparente e
o contorno escuro dos outros ícones (icones_base.render). Saída: avenida/art/icons/<nome>.png, 256 × 256 (desenhados em 512 e reduzidos).

  python3 avenida/art/icones_cadeia.py                 # todos
  python3 avenida/art/icones_cadeia.py colher_ouro     # só esses
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import Cadeia  # noqa: E402
import Tunel  # noqa: E402
import lowpoly as lp  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Q, roda, shape_figura  # noqa: E402
from PIL import Image  # noqa: E402

SIZE = 256
EDGE = 11  # o contorno, em pixels do desenho de 512: o ícone aparece pequeno


def folha(nome):
    m = lp.Model(nome, 99999, view=(0, 0, -1))
    m.pivot()
    return m


def posta(build, rot):
    """O modelo tombado, para a peça comprida encher o quadro."""
    def make():
        m = folha("Icone")
        base.junta(m, build(), lp.place((0, 0, 0), rot))
        return m
    return make


def fuga():
    """A janela da cela com as barras abertas no muque e o pombo mascarado no meio, chamando: por aqui."""
    m = folha("IconeFuga")
    q = Q(m)
    meio, r1, r2 = 1.95, 1.42, 2.12
    noite = [(-r1 - 0.1, -0.1), (r1 + 0.1, -0.1)] + [((r1 + 0.1) * math.cos(math.radians(t)), meio + (r1 + 0.1) * math.sin(math.radians(t))) for t in range(0, 181, 15)]
    q.aberta("Ceu", C("2B3FA8"), shape_figura, pos=(0, 0, 0.5), pontos=noite, alto=0.0, beira=False)
    q.aberta("Ceu", C("4C64D0"), shape_figura, pos=(-0.42, 2.2, 0.46), pontos=roda(1.12, 28), alto=0.0, beira=False)
    q.aberta("Lua", C("FFF0B8"), shape_figura, pos=(-0.42, 2.2, 0.42), pontos=roda(0.84, 28), alto=0.0, beira=False, material="Neon")
    # as pedras do batente: dois lados, o arco e o peitoril
    claro, medio = C("C3CCF2"), C("9AA6D8")
    g = Q(q, (0, 0, 0.3), (0, 180, 0))
    for s in (-1, 1):
        for i, (y0, y1) in enumerate(((0.0, 1.0), (1.0, 1.95))):
            cantos = [(s * r1, y0 + 0.04), (s * r2, y0 + 0.04), (s * r2, y1 - 0.04), (s * r1, y1 - 0.04)]
            g.aberta("Pedra", (claro, medio)[(i + (s > 0)) % 2], Cadeia.shape_pedra, cantos=cantos, fundo=0.6, r=0.2, passos=3, borda=0.26)
    for i in range(5):
        t0, t1 = math.radians(36 * i + 1.5), math.radians(36 * (i + 1) - 1.5)
        fora = r2 + (0.2 if i == 2 else 0)
        cantos = [(r * math.cos(t), meio + r * math.sin(t)) for r, t in ((r1, t0), (fora, t0), (fora, t1), (r1, t1))]
        g.aberta("Pedra", (claro, medio)[i % 2], Cadeia.shape_pedra, cantos=cantos, fundo=0.62 + 0.1 * (i == 2), r=0.2, passos=3, borda=0.26)
    Cadeia.fofo(q, "Pedra", claro, (4.7, 0.56, 1.1), (0, -0.24, 0.0), k=5, n=4)
    # as duas barras, entortadas para fora
    for s in (-1, 1):
        q.tube("Barra", C("6E7894"), [(s * 0.5, 0.0, 0.1), (s * 0.58, 0.45, 0.06), (s * 1.02, 1.1, -0.1), (s * 1.06, 1.75, -0.12), (s * 0.66, 2.5, 0.06), (s * 0.52, 3.35, 0.12)], 0.17, segments=12, cap_rings=2, material="Metal")
    pombo = folha("Pombo")
    Cadeia.pombo(pombo)
    x, y, z = Cadeia.POMBO
    base.junta(m, pombo, lp.place((0.02, 0.02, -0.1), (0, 14, 0), (1.95, 1.95, 1.95)) @ lp.place((-x, -y, -z)))
    return m


def tunel():
    """A boca da obra (duas toras, a viga e o lampião) e o carrinho saindo dela com o Doutor Tatu dentro, maior que tudo."""
    m = folha("IconeTunel")
    q = Q(m)
    alto, lado = 3.2, 1.78
    boca = [(-lado, -0.2), (lado, -0.2), (lado, alto), (-lado, alto)]
    q.aberta("Boca", C("24130E"), shape_figura, pos=(0, 0, 1.5), pontos=boca, alto=0.0, beira=False)
    # a terra em volta, em montes gordos, com pedra
    for i, (x, y, r) in enumerate(((-2.0, 0.55, 0.8), (-2.12, 1.75, 0.78), (-1.75, 2.95, 0.86), (-0.75, 3.75, 0.9), (0.5, 3.85, 0.95), (1.62, 3.15, 0.88), (2.12, 2.0, 0.8), (2.05, 0.65, 0.84))):
        q.sphere("Terra", C(("A5693C", "B97C49")[i % 2]), r, pos=(x, y, 1.55), rot=(0, 0, 25 * i), scale=(1, 0.92, 0.62), segments=14, rings=9)
    for x, y, r, cor in ((-2.42, 2.45, 0.32, "9AA3BC"), (1.25, 4.2, 0.36, "B8C0D4"), (2.6, 1.3, 0.32, "9AA3BC")):
        q.sphere("Pedra", C(cor), r, pos=(x, y, 1.1), scale=(1.15, 0.9, 0.8), segments=9, rings=6)
    for s in (-1, 1):
        Tunel.tora(q, "Tora", C("B5763E"), (s * lado, -0.2, 0.95), (s * lado, alto + 0.1, 0.95), 0.27, n=14)
    Tunel.tora(q, "Tora", C("C98A4C"), (-2.5, alto + 0.12, 0.8), (2.5, alto + 0.24, 0.8), 0.33, n=14)
    Tunel.lampiao(Q(q, (-1.92, alto - 0.1, 0.35), scale=(1.25, 1.25, 1.25)), "Lampiao")
    w = 1.3
    tatu = Tunel.doutor_tatu()
    for key in [k for k in tatu.groups if tatu.groups[k]["label"] == "Pa"]:
        del tatu.groups[key]
    base.junta(m, tatu, lp.place((0.06, 0.4 * w, -0.72), (0, 0, 0), (1.12 * w, 1.12 * w, 1.12 * w)))
    base.junta(m, Tunel.carrinho_comum(), lp.place((0, -0.3, -1.1), (0, 0, 0), (w, w, w)))
    return m


COLHER = (0.2, 0.3, -1.4)
ICONS = {
    "prisao_fuga": (fuga, (0.22, 0.2, -1.4)),
    "colher_pau": (posta(Cadeia.colher_pau, (0, 0, 40)), COLHER),
    "colher_ferro": (posta(Cadeia.colher_ferro, (0, 0, 40)), COLHER),
    "colher_ouro": (posta(Cadeia.colher_ouro, (0, 0, 40)), COLHER),
    "colher_diamante": (posta(Cadeia.colher_diamante, (0, 0, 40)), COLHER),
    "tunel": (tunel, (-0.42, 0.3, -1.4)),
}
VIVAS = {"colher_diamante": ""}  # as peças (um pedaço do nome) que ficam de quina viva: arredondar abre fresta entre as facetas da pedra lapidada


def desenha(name):
    build, view = ICONS[name]
    path = os.path.join(base.OUT, name + ".png")
    model = base.item_da_fuga(build, view)()
    redondo = model.realize

    def realize():
        objects = redondo()
        for o in objects:
            if name in VIVAS and VIVAS[name] in o.name:
                o.modifiers.remove(o.modifiers["Redondo"])
        return objects
    model.realize = realize
    base.render(model, path, EDGE)
    Image.open(path).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS).save(path, optimize=True)


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        desenha(nome)
        print("ok", nome)
