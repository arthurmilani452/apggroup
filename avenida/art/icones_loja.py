"""
Os desenhos do DINHEIRO na LOJA (StorePanel, página DINHEIRO): dinheiro_maco, o maço gordo com a cinta e o selo do ladrãozinho; dinheiro_mala, a mala aberta cheia de
maços; e dinheiro_caminhao, o caminhãozinho das entregas com a caçamba transbordando. O cofre é o de sempre (icons/cofre.png). São só imagem: não viram modelo do
mapa. No estilo do cofre e do malote (icones_base), com fundo transparente e o contorno escuro. Sem letras. Saída: avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_loja.py                           # os três
  python3 avenida/art/icones_loja.py dinheiro_mala             # só esse
  python3 avenida/art/icones_loja.py --em=/pasta dinheiro_mala # noutra pasta, para olhar antes
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import lowpoly as lp  # noqa: E402

NOTA, NOTA_ESCURA, NOTA_CLARA = lp.rgb(64, 196, 90), lp.rgb(28, 138, 62), lp.rgb(104, 214, 116)
CINTA = lp.rgb(255, 240, 210)
COURO, COURO_ESCURO, FORRO = lp.rgb(214, 52, 74), lp.rgb(150, 26, 52), lp.rgb(92, 24, 58)


def no(lugar, giro=0):
    """Um ponto e um giro no chão (graus): o que está em volta da origem vai para lá."""
    a = math.radians(giro)
    return lambda x, y, z: (lugar[0] + x * math.cos(a) + z * math.sin(a), lugar[1] + y, lugar[2] - x * math.sin(a) + z * math.cos(a))


def maco(m, lugar, giro=0, tamanho=1.0, tomba=0, fino=False):
    """Um maço de notas deitado, com a cinta no meio: o corpo claro e as folhas escuras aparecendo do lado."""
    p, t = no(lugar, giro), tamanho
    m.box("Nota", NOTA_ESCURA, (2.5 * t, 0.56 * t, 1.36 * t), p(0, 0, 0), rot=(tomba, giro, 0), bevel=0.05 * t, segments=2)
    for y in (-0.2, 0.0, 0.2):
        m.box("Nota", NOTA, (2.56 * t, 0.12 * t, 1.42 * t), p(0, y * t, 0), rot=(tomba, giro, 0), bevel=0.04 * t, segments=2)
    if not fino:  # o desenho da nota de cima
        m.box("Nota", NOTA_CLARA, (2.2 * t, 0.06, 1.06 * t), p(0, 0.27 * t, 0), rot=(tomba, giro, 0), bevel=0.02)
        m.box("Nota", NOTA, (2.0 * t, 0.07, 0.86 * t), p(0, 0.28 * t, 0), rot=(tomba, giro, 0), bevel=0.02)
    m.box("Cinta", CINTA, (0.62 * t, 0.66 * t, 1.5 * t), p(0, 0.01, 0), rot=(tomba, giro, 0), bevel=0.05 * t, segments=2)


def moedas(m, lugares):
    for x, y, z, n in lugares:
        for k in range(n):
            m.cylinder("Moeda", base.GOLD, 0.28, 0.66, (x + 0.07 * (k % 2), y + 0.3 * k, z), segments=36, bevel=0.08, **base.METAL)


def dinheiro_maco():
    """O maço gordo, de três andares, com o selo do ladrãozinho na cinta, e as moedas do lado."""
    m = lp.Model("dinheiro_maco", limit=10**9, view=(0.42, 0.62, -1.2), sharp=math.radians(42))
    maco(m, (0.2, 0.3, 0.2), 6, 1.7, fino=True)
    maco(m, (-0.1, 1.26, 0), -7, 1.7, fino=True)
    maco(m, (0.05, 2.22, 0), 3, 1.7)
    # o selo, deitado em cima da cinta
    m.cylinder("Selo", base.GOLD, 0.16, 0.86, (0.05, 2.84, 0), axis="Y", segments=48, bevel=0.06, **base.METAL)
    m.cylinder("Selo", CINTA, 0.2, 0.7, (0.05, 2.87, 0), axis="Y", segments=48, bevel=0.06)
    m.box("Mascara", base.DARKER, (1.24, 0.14, 0.5), (0.05, 2.98, 0.02), rot=(0, 3, 0), bevel=0.06, segments=3)
    for s in (-1, 1):
        m.cylinder("Olho", base.WHITE, 0.1, 0.17, (0.05 + s * 0.28, 3.05, 0.02 - s * 0.015), axis="Y", segments=24, bevel=0.03)
        m.cylinder("Pupila", base.DARKER, 0.1, 0.08, (0.05 + s * 0.26, 3.08, -0.02), axis="Y", segments=16)
    moedas(m, ((2.35, -0.02, -1.55, 3), (1.35, -0.02, -2.05, 1)))
    return m


def dinheiro_mala():
    """A mala aberta, de frente, cheia de maços, com as quinas de metal."""
    m = lp.Model("dinheiro_mala", limit=10**9, view=(0.34, 0.60, -1.25), sharp=math.radians(42))
    w, d = 5.2, 3.3
    m.box("Mala", COURO, (w, 1.3, d), (0, 0.65, 0), bevel=0.24, segments=4)
    m.box("Forro", FORRO, (w - 0.5, 0.3, d - 0.5), (0, 1.25, 0), bevel=0.08, segments=2)
    # a tampa, em pé e um pouco para trás
    tomba = -20
    a = math.radians(tomba)

    def tampa(x, y, z):  # y = para cima na tampa; z = para trás
        return (x, 1.3 + y * math.cos(a) + z * math.sin(a), d / 2 - y * math.sin(a) + z * math.cos(a))
    m.box("Mala", COURO, (w, d, 0.8), tampa(0, d / 2, 0.1), rot=(-tomba, 0, 0), bevel=0.22, segments=4)
    m.box("Forro", FORRO, (w - 0.6, d - 0.6, 0.3), tampa(0, d / 2, -0.24), rot=(-tomba, 0, 0), bevel=0.08, segments=2)
    for x in (-1.25, 1.25):  # duas notas presas na tampa
        m.box("Nota", NOTA, (1.9, 1.05, 0.12), tampa(x, d / 2 + 0.1, -0.43), rot=(-tomba, 0, 5 if x > 0 else -7), bevel=0.05, segments=2)
        m.box("Nota", NOTA_CLARA, (1.5, 0.7, 0.12), tampa(x, d / 2 + 0.1, -0.47), rot=(-tomba, 0, 5 if x > 0 else -7), bevel=0.04, segments=2)
    # os maços, lado a lado, em dois andares, e mais dois por cima
    for i, x in enumerate((-1.55, 0.0, 1.55)):
        maco(m, (x, 1.42, -0.05), 90, 1.02, fino=True)
        maco(m, (x, 1.98 + 0.05 * (i % 2), -0.05), 90 + (-4, 3, 5)[i], 1.02)
    maco(m, (-0.75, 2.62, -0.1), 14, 1.0)
    maco(m, (1.2, 2.62, 0.3), 62, 0.95)
    # as quinas, os fechos e a alça
    for x in (-1, 1):
        m.box("Quina", base.GOLD, (0.72, 0.72, 0.72), (x * (w / 2 - 0.28), 0.36, -d / 2 + 0.28), bevel=0.2, segments=3, **base.METAL)
        m.box("Fecho", base.GOLD, (0.6, 0.62, 0.24), (x * 1.45, 1.05, -d / 2 - 0.04), bevel=0.08, segments=3, **base.METAL)
    m.tube("Alca", COURO_ESCURO, [(-0.8, 0.7, -d / 2 - 0.05), (-0.72, 0.62, -d / 2 - 0.55), (0.72, 0.62, -d / 2 - 0.55), (0.8, 0.7, -d / 2 - 0.05)], 0.19, segments=16, cap_rings=4)
    return m


def dinheiro_caminhao():
    """O caminhãozinho das entregas (icones_base.caminhao) sem o teto do baú: a caçamba transbordando de maços."""
    m = lp.Model("dinheiro_caminhao", limit=10**9, view=(0.75, 0.46, -1.15), sharp=math.radians(42))
    m.box("Chassi", base.DARKER, (7.0, 0.5, 2.7), (0.1, 0.85, 0), bevel=0.12, segments=2)
    m.box("Bau", base.WHITE, (4.4, 2.1, 3.0), (-1.25, 2.1, 0), bevel=0.24, segments=4)
    m.box("Faixa", base.GOLD, (4.46, 0.5, 3.06), (-1.25, 1.42, 0), bevel=0.18, segments=3, **base.METAL)
    m.prism("Estrela", base.GOLD, base.estrela(0.68), 0.3, pos=(-1.25, 2.4, -1.55), plane="XY", bevel=0.07)
    for i, (x, y, z, giro) in enumerate((
        (-2.6, 3.25, -0.75, 12), (-1.2, 3.3, -0.85, -8), (0.1, 3.25, -0.7, 14), (-2.5, 3.3, 0.7, -14), (-1.1, 3.35, 0.75, 9), (0.15, 3.3, 0.7, -10),
        (-2.0, 3.85, -0.35, -16), (-0.55, 3.9, -0.4, 10), (-1.9, 3.9, 0.6, 8), (-0.5, 3.95, 0.55, -12), (-1.25, 4.45, 0.0, -6),
    )):
        maco(m, (x, y, z), giro, 0.78, tomba=(4, -5, 0)[i % 3])
    m.prism("Cabine", base.RED, [(1.15, 1.0), (3.6, 1.0), (3.6, 2.25), (2.75, 3.65), (1.15, 3.65)], 2.8, plane="XY", bevel=0.22)
    m.prism("Janela", base.SCREEN, [(1.6, 2.25), (3.05, 2.25), (2.48, 3.25), (1.6, 3.25)], 2.94, plane="XY", bevel=0.05)
    m.box("Parabrisa", base.SCREEN, (0.14, 1.25, 2.1), (3.24, 2.98, 0), rot=(0, 0, 31), bevel=0.04)
    m.box("Parachoque", base.STEEL, (0.4, 0.55, 2.9), (3.62, 1.05, 0), bevel=0.12, segments=2, **base.METAL)
    for z in (-1.0, 1.0):
        m.sphere("Farol", base.GLOW, 0.3, (3.62, 1.75, z), scale=(0.5, 1, 1), segments=20, rings=12, **base.NEON)
        for x in (-2.1, 2.3):
            m.cylinder("Pneu", base.DARKER, 0.7, 0.92, (x, 0.78, z * 1.35), axis="Z", segments=32, bevel=0.14)
            m.cylinder("Calota", base.STEEL, 0.8, 0.44, (x, 0.78, z * 1.35), axis="Z", segments=24, bevel=0.06, **base.METAL)
    return m


ICONS = {"dinheiro_maco": dinheiro_maco, "dinheiro_mala": dinheiro_mala, "dinheiro_caminhao": dinheiro_caminhao}


if __name__ == "__main__":
    pasta, nomes = base.OUT, []
    for arg in sys.argv[1:]:
        if arg.startswith("--em="):
            pasta = arg[5:]
        else:
            nomes.append(arg)
    os.makedirs(pasta, exist_ok=True)
    for nome in nomes or ICONS:
        base.render(ICONS[nome](), os.path.join(pasta, nome + ".png"), rim=0.6)  # (menos luz de trás: a nota de cima não estoura)
        print("ok", nome, flush=True)
