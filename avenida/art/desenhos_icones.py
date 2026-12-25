"""
Os sete ícones das abas e dos avisos da senha do dia, do cartão do ladrão e da quadrilha, no jeito dos ícones do jogo (icones_base.py): Quadrilha,
BauQuadrilha, BauQuadrilhaAberto, MeuCartao, SenhaDoDia, Vinganca e DonoDaRua. Saída: avenida/art/icons/<Nome>.png, 256 x 256, fundo transparente.

  python3 avenida/art/desenhos_icones.py                 # todos
  python3 avenida/art/desenhos_icones.py Vinganca        # só esses
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import desenhos_base as d  # noqa: E402
import desenhos_coisas as coisas  # noqa: E402
import desenhos_turma as turma  # noqa: E402
from desenhos_base import BRANCO, C, CREME, NEON, NOITE, OURO, OURO_CLARO, OURO_ESCURO, TINTA, arredonda, caixa, curva, estrela, risco_de_luz, roda  # noqa: E402


def quadrilha():
    """O bando: o gato na frente, a capivara e o porco cobrindo as costas dele, todos de máscara (só a do gato mostra a ponta)."""
    m = d.Figura("Quadrilha", (0, 0.06, 1))
    for faz, meio, pos, rot, tam in ((turma.capivara, 2.9, (-1.5, 1.0, -2.6), (0, -12, 8), 1.02), (turma.porco, 2.7, (1.52, 0.98, -2.8), (0, 10, -8), 0.94)):
        with m.em(pos, rot, tam):
            with m.em((0, -meio, 0)):
                faz(m, corpo=False, ponta=False)
    with m.em((-0.1, -0.86, 1.4), (0, -5, 0), 1.16):
        with m.em((0, -2.75, 0)):
            turma.gato(m, corpo=False)
    return m


# ------------------------------------------------------------------------------------------------------------------------------- o baú

def shape_tampa(bm, w, fundo, alto, a0=0.0, a1=180.0, fora=0.0, canto=0.22, seg=36):
    """A tampa abaulada (ou uma tira dela, de a0 a a1 graus): meio cilindro deitado no X, com as duas pontas redondas. fora: por cima da de baixo."""
    voltas = []
    estacoes = [(-w / 2 + canto * (1 - math.cos(math.radians(t))), 1 - canto * (1 - math.sin(math.radians(t))) / fundo) for t in (0, 30, 60, 90)]
    estacoes += [(-x, k) for x, k in reversed(estacoes)]
    for x, k in estacoes:
        volta = []
        for i in range(seg + 1):
            a = math.radians(a0 + (a1 - a0) * i / seg)
            volta.append(bm.verts.new((x, (alto * k + fora) * math.sin(a), (fundo * k + fora) * math.cos(a))))
        for i in range(seg, -1, -1) if fora or a0 > 0 else ():  # a tira tem a volta de dentro
            a = math.radians(a0 + (a1 - a0) * i / seg)
            volta.append(bm.verts.new((x, (alto * k - 0.12) * math.sin(a), (fundo * k - 0.12) * math.cos(a))))
        voltas.append(volta)
    n = len(voltas[0])
    for a, b in zip(voltas, voltas[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(voltas[0][::-1])
    bm.faces.new(voltas[-1])


def bau(m, aberto=False, madeira=C(196, 112, 52), escura=C(142, 74, 34)):
    """O baú da quadrilha usa máscara: os olhos ficam na tampa, e quando ela abre é uma gargalhada cheia de moeda."""
    w, h, fundo, alto = 4.3, 1.75, 1.35, 1.18
    # a caixa, com as tábuas, as cintas e os cantos de ouro
    m.box("Caixa", madeira, (w, h, 2 * fundo), (0, 0, 0), bevel=0.2, segments=5)
    for y in (-0.42, 0.12):
        m.box("Fresta", escura, (w + 0.02, 0.07, 2 * fundo + 0.02), (0, y, 0), bevel=0.02, segments=2)
    for x in (-1.42, 1.42):
        m.box("Cinta", OURO, (0.52, h + 0.06, 2 * fundo + 0.18), (x, 0, 0), bevel=0.1, segments=4)
        for y in (-0.55, 0.3):
            m.sphere("Rebite", OURO_CLARO, 0.12, (x, y, fundo + 0.1), scale=(1, 1, 0.6), segments=18, rings=10)
    m.box("Boca", OURO, (w + 0.26, 0.36, 2 * fundo + 0.26), (0, h / 2 - 0.1, 0), bevel=0.14, segments=5)
    # a fechadura, que é o nariz dele
    m.fofo("Fechadura", OURO_CLARO, arredonda([(-0.5, 0.42), (0.5, 0.42), (0.42, -0.42), (0, -0.66), (-0.42, -0.42)], 0.2), r=0.16, alto=0.2, pos=(0, h / 2 - 0.32, fundo + 0.14), passo=0.08)
    m.sphere("Buraco", TINTA, 0.17, (0, h / 2 - 0.22, fundo + 0.33), scale=(1, 1, 0.4), segments=22, rings=12)
    m.fofo("Buraco", TINTA, [(-0.08, 0), (0.08, 0), (0.15, -0.36), (-0.15, -0.36)], r=0.04, alto=0.05, pos=(0, h / 2 - 0.26, fundo + 0.33), passo=0.05)
    olhar = 27 if aberto else 40  # aberta, a tampa olha para o céu: a máscara desce para a gente ver os olhos
    with m.em((0, h / 2 + 0.06, -fundo), (-37 if aberto else 0, 0, 0)):
        with m.em((0, 0, fundo)):
            m.add("Tampa", madeira, shape_tampa, w=w, fundo=fundo, alto=alto)
            for a in (72, 118):
                m.add("Fresta", escura, shape_tampa, w=w + 0.02, fundo=fundo, alto=alto, a0=a - 1.6, a1=a + 1.6, fora=0.02, canto=0.2, seg=2)
            for x in (-1.42, 1.42):
                with m.em((x, 0, 0)):
                    m.add("Cinta", OURO, shape_tampa, w=0.52, fundo=fundo, alto=alto, fora=0.1, canto=0.08)
            m.box("Boca", OURO, (w + 0.22, 0.3, 2 * fundo + 0.22), (0, 0.06, 0), bevel=0.13, segments=5)
            m.box("Ceu", C(132, 34, 52), (w - 0.34, 0.12, 2 * fundo - 0.34), (0, -0.08, 0), bevel=0.05, segments=3)
            # a máscara dá a volta na frente da tampa
            m.add("Mascara", NOITE, shape_tampa, w=w + 0.16, fundo=fundo, alto=alto, a0=olhar - 24, a1=olhar + 28, fora=0.16, canto=0.16, seg=16)
            for s in (-1, 1):
                a = math.radians(olhar)
                with m.em((s * 0.78, (alto + 0.14) * math.sin(a), (fundo + 0.14) * math.cos(a)), (6 - olhar, 0, 0)):
                    m.dome("Olho", BRANCO, 0.54, 0.26, (0, 0, 0), rot=(90, 0, 0), segments=36, rings=10)
                    x, y = (-0.06, -0.12) if aberto else (0.13, -0.08)
                    m.dome("Pupila", TINTA, 0.32, 0.1, (x, y, 0.2), rot=(90, 0, 0), segments=30, rings=6)
                    m.dome("Brilho", BRANCO, 0.11, 0.05, (x - 0.1, y + 0.13, 0.28), rot=(90, 0, 0), segments=16, rings=4, **NEON)
    if not aberto:
        return
    # o tesouro: um monte de moedas que já está escapando pela beirada, um diamante e as faíscas
    m.sphere("Monte", OURO_ESCURO, 1.0, (0, 0.7, 0.12), scale=(1.95, 0.8, 1.2), segments=40, rings=20)

    def moeda(pos, rot, cor=OURO, dentro=OURO_ESCURO):
        with m.em(pos, rot):
            m.cylinder("Moeda", cor, 0.15, 0.4, (0, 0, 0), bevel=0.05, segments=34)
            m.cylinder("Miolo", dentro, 0.17, 0.26, (0, 0, 0), bevel=0.02, segments=28)
    for k in range(26):
        a, r = math.radians(k * 137.5), math.sqrt((k + 0.5) / 26)
        moeda((1.78 * r * math.cos(a), 0.74 + 0.8 * math.sqrt(max(0, 1 - r * r * 0.96)), 0.14 + 1.1 * r * math.sin(a)), (62 + 24 * math.sin(k * 2.1), 0, 36 * math.cos(k * 1.7)), *((OURO, OURO_ESCURO) if k % 3 else (OURO_CLARO, OURO)))
    for pos, rot in (((-1.62, 1.02, 1.42), (40, 0, 16)), ((0.98, 1.06, 1.44), (46, 0, -10)), ((1.86, 0.42, 1.68), (82, 0, 20))):
        moeda(pos, rot, OURO_CLARO, OURO)
    with m.em((-0.72, 1.5, 0.98), (12, 0, 18), 0.4):
        coisas.diamante(m)
    for x, y, t in ((-2.3, 2.2, 0.6), (2.3, 1.5, 0.74)):
        m.fofo("Faisca", C(255, 250, 214), estrela(t, 0.3, 4, 0.05), r=0.08, alto=0.1, pos=(x, y, 1.6), passo=0.06, **NEON)


def bau_fechado():
    m = d.Figura("BauQuadrilha", (-0.3, 0.42, 1))
    bau(m)
    return m


def bau_aberto():
    m = d.Figura("BauQuadrilhaAberto", (-0.26, 0.5, 1))
    bau(m, aberto=True)
    return m


# ------------------------------------------------------------------------------------------------------------------------------ os outros

def meu_cartao():
    """O cartão do ladrão: o de cima com a máscara e a assinatura, e outro atrás, de outra cor."""
    m = d.Figura("MeuCartao", (0.12, 0.1, 1))

    def cartinha(beira, cor):
        m.fofo("Cartao", beira, caixa(4.6, 3.2, 0.42), r=0.1, alto=0.14, passo=0.14)
        m.fofo("Miolo", cor, caixa(4.02, 2.62, 0.28), r=0.07, alto=0.1, pos=(0, 0, 0.15), passo=0.14)
    with m.em((0.42, 0.62, -0.8), (0, 0, 17)):
        cartinha(BRANCO, C(60, 160, 255))
        m.fofo("Estrela", BRANCO, estrela(0.52, 0.5, 5, 0.12), r=0.12, alto=0.12, pos=(1.35, 0.72, 0.26), passo=0.08)
    with m.em((-0.12, -0.3, 0), (0, 0, -7)):
        cartinha(CREME, C(238, 52, 62))
        for k in range(8):  # os raios atrás da máscara
            a = math.pi * (k + 0.5) / 4
            m.fofo("Raio", C(255, 118, 86), arredonda([(0, 0.32)] + [(1.8 * math.cos(a + q), 0.32 + 0.92 * math.sin(a + q)) for q in (-0.2, 0.2)], 0.05), r=0.03, alto=0.04, pos=(0, 0, 0.25), passo=0.1)
        with m.em((-0.12, 0.34, 0.5), (0, 0, 0), 0.63):
            coisas.mascara(m)
        m.fofo("Nome", BRANCO, caixa(3.3, 0.66, 0.26), r=0.08, alto=0.1, pos=(0, -0.9, 0.26), passo=0.1)
        rabisco = []  # laçadas, como letra de mão
        for k in range(61):
            t, g = k / 60, 2 * math.pi * 4 * k / 60
            rabisco.append((-1.12 + 1.75 * t + 0.17 * math.sin(g), -0.9 - (0.2 - 0.09 * t) * math.cos(g), 0.4))
        m.tube("Assinatura", TINTA, rabisco + [(1.0, -1.02, 0.4), (1.36, -0.88, 0.4)], [0.062] * 62 + [0.035], segments=10)
    return m


def senha_do_dia():
    """O Barão Toucinho de verdade, o da praça: a cartola, o monóculo e a senha certa nas quatro janelas."""
    import Toucinho
    m = d.Figura("SenhaDoDia", (-0.11, 0.11, 1))
    m.groups.update(Toucinho.barao().groups)
    for x, faz, giro, tam in ((-1.5375, lambda q: coisas.coxinha(q, mordida=False, farelos=0), -6, 0.185), (-0.5125, coisas.diamante, 0, 0.175), (0.5125, coisas.chave, -43, 0.165), (1.5375, coisas.nota, 8, 0.17)):
        with m.em((x, 3.0, 2.02), (0, 0, giro), (tam, tam, tam * 0.4)):
            faz(m)
    return m


def vinganca():
    """A volta: a seta vermelha que dá meia-volta e a máscara de quem não esqueceu."""
    m = d.Figura("Vinganca", (0, 0.05, 1))
    vermelho, r, meia, a0, a1 = C(238, 40, 52), 2.4, 0.5, -146, 134
    fora = [((r + meia) * math.cos(math.radians(a)), (r + meia) * math.sin(math.radians(a))) for a in range(a0, a1 + 1, 5)]
    dentro = [((r - meia) * math.cos(math.radians(a)), (r - meia) * math.sin(math.radians(a))) for a in range(a1, a0 - 1, -5)]
    m.fofo("Seta", vermelho, arredonda(fora + dentro, 0.12, 3), r=0.34, alto=0.36, passo=0.12)
    a = math.radians(a1 - 2)
    nx, ny, ux, uy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)  # para fora da roda e para onde a seta anda

    def p(lado, frente):
        return (r * nx + lado * nx + frente * ux, r * ny + lado * ny + frente * uy)
    # a ponta tem farpa (as duas quinas vão para trás): assim não há dúvida de para onde ela aponta
    m.fofo("Seta", vermelho, arredonda([p(1.5, -0.55), p(0, 2.05), p(-1.4, -0.55), p(-0.45, 0.05), p(0.45, 0.05)], [0.2, 0.14, 0.2, 0.1, 0.1]), r=0.32, alto=0.42, passo=0.1)
    risco_de_luz(m, [((r + 0.14) * math.cos(math.radians(g)), (r + 0.14) * math.sin(math.radians(g)), 0.36) for g in range(20, 78, 8)], [0.05, 0.1, 0.05])
    with m.em((0.14, -0.34, 0.6), (0, 0, 0), 0.76):
        coisas.mascara(m, pupila=True)
        for s in (-1, 1):  # as sobrancelhas de quem vai cobrar
            m.tube("Sobrancelha", C(255, 206, 60), [(s * 0.3, 0.2, 0.62), (s * 0.95, 0.66, 0.56), (s * 1.62, 1.02, 0.3)], [0.14, 0.19, 0.11], segments=16)
    return m


def dono_da_rua():
    """A placa azul da esquina com a máscara no lugar do nome da rua, e a coroa em cima: já se sabe de quem é."""
    m = d.Figura("DonoDaRua", (-0.16, 0.14, 1))
    azul, poste = C(30, 92, 226), C(150, 160, 186)
    m.tube("Poste", poste, [(0, -3.1, -0.45), (0, 0.6, -0.45)], [0.27, 0.27], segments=26)
    m.cylinder("Pe", C(112, 120, 148), 0.42, 1.05, (0, -3.1, -0.45), bevel=0.14, segments=40)
    for y in (0.5, -1.75):  # as braçadeiras
        m.cylinder("Bracadeira", C(112, 120, 148), 0.3, 0.42, (0, y, -0.45), bevel=0.06, segments=28)
    m.fofo("Placa", azul, caixa(5.9, 2.75, 0.5), r=0.12, alto=0.18, passo=0.14)
    m.fofo("Friso", BRANCO, caixa(5.42, 2.27, 0.36), r=0.05, alto=0.07, pos=(0, 0, 0.16), passo=0.14)
    m.fofo("Fundo", azul, caixa(5.08, 1.93, 0.26), r=0.05, alto=0.07, pos=(0, 0, 0.21), passo=0.14)
    with m.em((-0.22, -0.12, 0.46), (0, 0, 0), (0.7, 0.7, 0.5)):
        coisas.mascara_de_brasao(m)
    with m.em((0.1, 2.24, -0.2), (0, 0, -7), 0.82):
        coisas.coroa(m, rosto=False)
    return m


ICONS = {"Quadrilha": quadrilha, "BauQuadrilha": bau_fechado, "BauQuadrilhaAberto": bau_aberto, "MeuCartao": meu_cartao, "SenhaDoDia": senha_do_dia, "Vinganca": vinganca, "DonoDaRua": dono_da_rua}


if __name__ == "__main__":
    for nome in sys.argv[1:] or ICONS:
        saida = os.path.join(d.base.OUT, nome + ".png")
        d.fotografa(ICONS[nome](), saida, 256, 11)
        print("ok", nome, os.path.getsize(saida) // 1024, "KB")
