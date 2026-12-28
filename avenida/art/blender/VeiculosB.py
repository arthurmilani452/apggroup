"""OS VEÍCULOS DA CORRIDA, a outra metade (a primeira, a classe e o pincel são do Veiculos.py; o jeito de andar destes é do Shared/RideMovesB):

  VeicRolima      o carrinho de rolimã da ladeira: três tábuas pregadas, as rodas são rolamentos de verdade (as bolinhas correm no trilho), a corda vira o eixo da
                  frente e a pessoa vai sentada no chão, com os pés no eixo. Freio de chinelo, almofada de chita, cata-vento, bandeirinha e, na proa, o
                  porquinho-cofre mascarado
  VeicCarrinho    o carrinho de supermercado a jato: a cesta de arame cheia de compras, um extintor preso com fita embaixo (o jato), o estribo em que a pessoa pula,
                  dois faróis, uma rodinha bamba (a direita da frente) e, na proa, a melancia mascarada com uma panela na cabeça
  VeicCapivara    o prêmio dos sonhos: a capivara gigante de sempre (caixote macio, focinho quadrado, dentuça, máscara, pálpebra de quem não se abala), agora de sela
                  roxa com friso de ouro, estribo, rédea, cachecol de aviador, óculos de piloto (descem para os olhos quando ela corre) e uma tangerina na cabeça

Quadro, juntas e pontos: os do Veiculos.py (a origem no chão, a frente para -Z, a direita para +X, no tamanho do boneco R15 padrão). As juntas e os pontos daqui vão
para o Shared/RideShapesB.luau.

Rodar: python3 avenida/art/blender/build_all.py VeiculosB"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

import Corrida  # noqa: E402
import Veiculos as V  # noqa: E402
from Caes import deitada, em_pe, pele  # noqa: E402
from LojinhasKit import C, shape_almofada, shape_leque  # noqa: E402
from Malas import Q, shape_aneis  # noqa: E402
from Veiculos import BRANCO, CREME, OURO, TINTA, VERMELHO, Veiculo, cano, fita, macio, ovo, pneu, shape_anel  # noqa: E402

SHAPES = os.path.join(os.path.dirname(V.SHAPES), "RideShapesB.luau")


# ------------------------------------------------------------------------------------------------------------------------------- o pincel


def tabua(q, label, cor, contorno, y0, y1, borda=0.05, passos=1, pos=(0, 0, 0), rot=(0, 0, 0)):
    """Uma tábua de beirada redonda, deitada: contorno [(x, z)], do lado de baixo y0 ao de cima y1."""
    q.aberta(label, cor, shape_almofada, pos, (rot[0] + 90, rot[1], rot[2]), contorno=contorno, w0=-y1, w1=-y0, borda=borda, passos=passos)


def placa(q, label, cor, contorno, grossa, borda, pos, rot=(0, 0, 0), passos=1, costas=True):
    """Uma chapa fofa em pé: contorno [(x, y)] visto de trás (de quem persegue: +X é a direita dele), com a face boa para +Z."""
    q.aberta(label, cor, shape_almofada, pos, rot, contorno=contorno, w0=-grossa / 2, w1=grossa / 2, borda=borda, passos=passos, costas=costas)


def rolamento(q, label, onde, raio, lado, aco, escuro, seg=18, bolas=7, larg=0.32, aba=0.09, chato=True):
    """A roda de rolamento: o anel de aço por fora, o trilho escuro, as bolinhas nele e o miolo. lado: 1 = olha para +X; aba: a grossura do anel."""
    w = larg / 2
    perfil = ((-w, raio - 0.045), (-w * 0.6, raio), (w * 0.6, raio), (w, raio - 0.045)) if chato else ((-w, raio - 0.05), (0, raio), (w, raio - 0.05))
    q.aberta(label, aco, shape_anel, onde, perfil=[(lado * x, r) for x, r in perfil + ((w - 0.06, raio - aba - 0.03),)], dentro=(0, raio - 0.09), seg=seg, fecha=False)
    q.dome(label, aco, raio - 0.045, 0.02, pos=(onde[0] - lado * w, onde[1], onde[2]), rot=(0, 0, 90 * lado), segments=seg, rings=1)
    q.aberta(label, escuro, shape_anel, onde, perfil=[(lado * (w - 0.06), raio - aba), (lado * (w - 0.06), 0.10)], dentro=(0, raio * 0.6), seg=seg, fecha=False)
    fora, miolo = raio - aba - 0.01, raio * 0.30
    meio, gordo = (fora + miolo) / 2, min((fora - miolo) / 2, math.pi * (fora + miolo) / 2 / bolas * 0.94)
    for i in range(bolas):
        a = 2 * math.pi * i / bolas
        q.dome(label, aco, gordo, gordo * 0.75, pos=(onde[0] + lado * (w - 0.07), onde[1] + meio * math.cos(a), onde[2] + meio * math.sin(a)), rot=(0, 0, -90 * lado), segments=8, rings=1)
    q.dome(label, aco, miolo, 0.09, pos=(onde[0] + lado * (w - 0.07), onde[1], onde[2]), rot=(0, 0, -90 * lado), segments=12, rings=1)


def mascara(larg, alto):
    """O contorno da máscara de ladrão, vista de frente: dois gomos e o vão do nariz."""
    a, h = larg / 2, alto / 2
    return [(0, h * 0.62), (a * 0.34, h * 0.96), (a * 0.72, h), (a * 0.98, h * 0.5), (a, -h * 0.15), (a * 0.80, -h * 0.80), (a * 0.48, -h), (a * 0.18, -h * 0.55), (0, -h * 0.30),
            (-a * 0.18, -h * 0.55), (-a * 0.48, -h), (-a * 0.80, -h * 0.80), (-a, -h * 0.15), (-a * 0.98, h * 0.5), (-a * 0.72, h), (-a * 0.34, h * 0.96)]


def shape_leque_furado(bm, contorno, alto=0.02):
    """Um contorno qualquer (até com reentrância) numa face só, que olha para +Z, com uma beirada fina que entra no que está atrás."""
    v = [bm.verts.new((x, y, 0)) for x, y in contorno]
    w = [bm.verts.new((x * 1.01, y * 1.01, -alto)) for x, y in contorno]
    f = bm.faces.new(v)
    f.normal_update()
    vira = f.normal.z < 0
    if vira:
        f.normal_flip()
    n = len(v)
    for i in range(n):
        j = (i + 1) % n
        lado = (v[i], w[i], w[j], v[j])
        bm.faces.new(lado[::-1] if vira else lado)


# --------------------------------------------------------------------------------------------------------------------------- 1. o carrinho de rolimã

ACO, MADEIRA, CHITA = C("C3CEE2"), C("EDB061"), C("FF4F8B")
CORDA, ANIL = C("FFD23E"), C("2C9BF0")
PORCO = C("FF9DB0")

ROLIMA = dict(eixo=(0, 0.40, -1.80), tras=(0, 0.52, 1.20), raio_f=0.40, raio_t=0.52, bitola_f=1.42, bitola_t=1.40, topo=0.78, pe=(0.62, 1.24, -1.64), gancho=(1.20, 0.56, -1.80),
              mao=(1.40, 2.08, -0.02), assento=(0, 1.16, 0.10), freio=(1.13, 0.72, 0.28))


def flor(q, label, cor, pos, rot, raio, n=5):
    """A flor da chita: cinco pétalas chatas, um pouco para fora do pano (olha para +Z do lugar dela)."""
    pts = []
    for i in range(n * 3):
        a = 2 * math.pi * i / (n * 3)
        pts.append((math.cos(a) * raio * (1.0 if i % 3 != 2 else 0.52), math.sin(a) * raio * (1.0 if i % 3 != 2 else 0.52), 0))
    q.aberta(label, cor, shape_leque, pos, rot, pontos=pts, para=(0, 0, 1))


def porquinho(m, onde):
    """O porquinho-cofre da proa: gordo, mascarado, com a moeda meio enfiada no lombo."""
    q = Q(m, onde, (0, 0, 0), 1.0, label="Porco")
    n = 10
    aneis = [em_pe(0.30, z, a, c1, b1, 0, n=n) for z, a, c1, b1 in ((0.34, 0.20, 0.19, 0.18), (0.10, 0.32, 0.30, 0.27), (-0.13, 0.315, 0.295, 0.265), (-0.255, 0.265, 0.25, 0.23), (-0.36, 0.17, 0.155, 0.165))]
    pele(q, "Porco", aneis, lambda i, k: TINTA if i == 2 else PORCO, pontas=((0, 0.31, 0.43), (0, 0.29, -0.40)))
    q.aberta("Porco", PORCO, shape_aneis, aneis=[em_pe(0.27, z, r * 1.12, r, r, 0, n=8) for z, r in ((-0.33, 0.12), (-0.48, 0.115))], tampa1=True)
    for s in (-1, 1):
        q.dome("Porco", TINTA, 0.026, 0.012, pos=(s * 0.045, 0.275, -0.478), rot=(-90, 0, 0), scale=(1, 1, 1.5), segments=5, rings=1)
        olho = Q(q, (s * 0.142, 0.43, -0.215), (34, s * -30, 0))
        olho.dome("Porco", BRANCO, 0.092, 0.055, rot=(-90, 0, 0), scale=(1, 1, 1.12), segments=8, rings=2)
        olho.dome("Porco", TINTA, 0.05, 0.03, pos=(s * -0.012, 0.012, -0.043), rot=(-90, 0, 0), segments=6, rings=1)
        Q(q, (s * 0.17, 0.545, -0.06), (16, s * -20, s * -24)).dome("Porco", PORCO, 0.115, 0.19, scale=(1, 1, 0.5), segments=6, rings=1)
        for z in (-0.17, 0.17):
            q.dome("Porco", PORCO, 0.085, 0.11, pos=(s * 0.16, 0.11, z), rot=(180, 0, 0), segments=5, rings=1)
    rabo = [(0.04 * math.cos(t * 7), 0.36 + 0.04 * math.sin(t * 7), 0.40 + 0.13 * t) for t in (0, 0.33, 0.66, 1.0)]
    cano(q, "Porco", PORCO, rabo, [0.03, 0.03, 0.03, 0.014], 3)
    q.add("Porco", OURO, lp.shape_cylinder, lp.place((0, 0.64, 0.05), (0, 0, 0)), length=0.055, radius=0.16, segments=10, axis="X")
    for fim, meio in (((0.31, 0.50, 0.28), (0.21, 0.56, 0.15)), ((0.15, 0.60, 0.34), (0.12, 0.60, 0.19))):
        fita(q, "Porco", TINTA, [(0.09, 0.52, 0.0), meio, fim], 0.11, (0.3, 1, 0), 1.0)


def rolima():
    m = Veiculo("VeicRolima", view=(-1.15, 0.55, -1.2))
    b = ROLIMA
    ex, tr, topo = b["eixo"], b["tras"], b["topo"]
    haste = (-0.74, 0.70, 1.36)
    alto = (haste[0], 4.95, 1.80)
    m.junta("Eixo", ex, None, (0, 1, 0))
    m.junta("RodaF", ex, "Eixo")
    m.junta("RodaT", tr)
    for s, l in ((1, "D"), (-1, "E")):
        m.junta("Corda" + l, (s * b["gancho"][0], *b["gancho"][1:]), "Eixo")
    m.junta("Freio", b["freio"])
    m.junta("Haste", haste)
    m.junta("Bandeira", (haste[0], 4.0, 1.71), "Haste", (0, 1, 0))
    m.junta("BandeiraP", (haste[0], 4.0, 2.42), "Bandeira", (0, 1, 0))
    m.junta("CataVento", (alto[0], alto[1], alto[2] - 0.16), "Haste", (0, 0, 1))
    m.junta("Porco", (0, topo, -2.42))
    for s, l in ((1, "D"), (-1, "E")):
        m.ponto("Pe" + l, (s * b["pe"][0], *b["pe"][1:]), "Eixo")
        m.ponto("Mao" + l, (s * b["mao"][0], *b["mao"][1:]), "Corda" + l)
    m.ponto("Alavanca", (b["freio"][0] + 0.12, b["freio"][1] + 0.96, b["freio"][2] - 0.44), "Freio")
    m.ponto("Assento", b["assento"])
    q = Q(m)

    # as rodas de rolamento
    for s in (-1, 1):
        rolamento(q, "RodaF", (s * b["bitola_f"], *ex[1:]), b["raio_f"], s, ACO, TINTA, seg=20, bolas=6, larg=0.30, aba=0.08, chato=False)
        rolamento(q, "RodaT", (s * b["bitola_t"], *tr[1:]), b["raio_t"], s, ACO, TINTA, seg=20, bolas=7, larg=0.36, aba=0.10)

    # o eixo da frente, que a pessoa vira com os pés: o caibro, os dois apoios de pé e as cunhas que os seguram
    tabua(q, "Eixo", MADEIRA, [(-1.32, -0.16), (1.32, -0.16), (1.32, 0.16), (-1.32, 0.16)], 0.28, 0.54, 0.06, pos=(0, 0, ex[2]))
    for s in (-1, 1):
        x, y, z = s * b["pe"][0], b["pe"][1], b["pe"][2]
        apoio = lp.rounded_outline([(-0.40, -0.36), (0.40, -0.36), (0.36, 0.36), (-0.36, 0.36)], 0.28, 2)
        voltas = [[(u * k, v * k, w) for u, v in apoio] for k, w in ((0.87, -0.07), (1, -0.02), (1, 0.07))]  # a beirada fofa é na frente; atrás, o pé tampa
        q.aberta("Eixo", MADEIRA, shape_aneis, (x, y - 0.024, z - 0.066), (-20, 0, 0), aneis=voltas, tampa0=True, tampa1=True)
        q.add("Eixo", MADEIRA, lp.shape_prism, lp.place((x, 0, z - 0.12)), outline=[(-0.28, 0.45), (0.06, 0.45), (0.0, 1.0), (-0.16, 1.40), (-0.30, 1.30)], depth=0.24, plane="ZY")

    # as três tábuas: a do meio, pintada, vira a proa; as duas do banco, na madeira
    proa = [(-0.29, 1.62), (0.29, 1.62), (0.29, -2.42), (0.24, -2.70), (0.10, -2.86), (-0.10, -2.86), (-0.24, -2.70), (-0.29, -2.42)]
    tabua(q, "Corpo", VERMELHO, proa, topo - 0.17, topo, 0.05)
    q.aberta("Corpo", CREME, shape_leque, pontos=[(-0.075, topo + 0.008, 1.60), (0.075, topo + 0.008, 1.60), (0.075, topo + 0.008, -2.80), (-0.075, topo + 0.008, -2.80)], para=(0, 1, 0))
    for s in (-1, 1):
        lado = lp.rounded_outline([(s * 0.32, -0.42), (s * 0.98, -0.42), (s * 0.98, 1.60), (s * 0.32, 1.60)], [0, 0.3, 0.2, 0], 2)
        tabua(q, "Corpo", MADEIRA, lado, topo - 0.17, topo, 0.05)
    tabua(q, "Corpo", MADEIRA, [(-1.30, -0.17), (1.30, -0.17), (1.30, 0.17), (-1.30, 0.17)], tr[1] - 0.13, tr[1] + 0.12, 0.06, pos=(0, 0, tr[2]))

    # a almofada de chita e o encosto: atrás, a cara de quem vigia quem vem atrás
    Corrida.fofo(m, "Corpo", CHITA, (2.06, 0.46, 1.16), pos=(0, topo + 0.18, 0.14), k=4.5, n=3)
    for s in (-1, 1):
        for x, y, z, r, giro in ((1.036, 0.965, -0.13, 0.155, 10), (1.036, 0.945, 0.36, 0.13, 40)):
            flor(q, "Corpo", CREME, (s * x, y, z), (giro, s * 90, 0), r)
        flor(q, "Corpo", CREME, (s * 0.72, 0.96, -0.445), (0, 180, 20), 0.14)
    costas = Q(q, (0, topo - 0.04, 0.84), (28, 0, 0))
    tampo = lp.rounded_outline([(-0.86, 0.0), (0.86, 0.0), (0.80, 1.46), (-0.80, 1.46)], [0, 0, 0.5, 0.5], 3)
    placa(costas, "Corpo", VERMELHO, tampo, 0.18, 0.06, (0, 0, 0))
    q2 = Q(costas, (0, 0.90, 0.098))
    q2.aberta("Corpo", TINTA, shape_leque_furado, contorno=mascara(1.36, 0.62))
    for s in (-1, 1):
        olho = Q(costas, (s * 0.33, 0.915, 0.10), (0, 0, s * -6))
        olho.dome("Corpo", CREME, 0.205, 0.085, rot=(90, 0, 0), scale=(1.12, 1, 0.92), segments=10, rings=2)
        olho.dome("Corpo", TINTA, 0.10, 0.045, pos=(0.05, -0.02, 0.065), rot=(90, 0, 0), segments=8, rings=1)

    # a corda: do gancho do eixo até a mão, com o pegador
    for s, l in ((1, "D"), (-1, "E")):
        a, c = Vector((s * b["gancho"][0], *b["gancho"][1:])), Vector((s * b["mao"][0], *b["mao"][1:]))
        frouxa = Vector((s * 0.03, -0.09, 0.06))  # a barriga da corda
        cano(q, "Corda" + l, CORDA, [tuple(a.lerp(c, t) + frouxa * k) for t, k in ((0, 0), (0.33, 0.85), (0.66, 0.85), (0.97, 0))], 0.055, 4)
        cano(q, "Corda" + l, CORDA, [tuple(c + Vector((x, 0, 0))) for x in (-0.60, -0.52, 0.52, 0.60)], [0.06, 0.105, 0.105, 0.06], 6, (True, True))
        ovo(q, "Corda" + l, CORDA, tuple(a), (0.12, 0.12, 0.12), seg=5, aneis=3)

    # o freio: a alavanca do lado do banco e, na ponta de baixo, o chinelo que raspa no chão
    f = Q(q, b["freio"])
    mao = (0.12, 0.96, -0.44)
    cano(f, "Freio", ACO, [(0, -0.06, 0.03), (0.02, 0.30, -0.12), mao], [0.075, 0.07, 0.06], 5)
    ovo(f, "Freio", ANIL, mao, (0.15, 0.15, 0.15), seg=7, aneis=4)
    cano(f, "Freio", ACO, [(-0.36, 0, 0), (0.09, 0, 0)], 0.09, 5, (False, True))
    chin = Q(f, (0, 0, 0), (-65, 0, 0))  # em repouso, o braço de baixo fica 65 graus para trás; freando, desce até ficar em pé
    cano(chin, "Freio", ACO, [(0, 0.04, 0), (0, -0.52, 0)], 0.07, 5)
    sola = [(-0.15, 0.36), (0, 0.42), (0.15, 0.36), (0.18, 0.05), (0.21, -0.22), (0.12, -0.42), (-0.04, -0.46), (-0.17, -0.36), (-0.21, -0.12), (-0.17, 0.10)]
    chin.add("Freio", ANIL, lp.shape_prism, lp.place((0, -0.62, 0)), outline=sola, depth=0.11, plane="XZ")
    for s in (-1, 1):
        cano(chin, "Freio", ANIL, [(0, -0.55, -0.28), (s * 0.10, -0.43, -0.10), (s * 0.17, -0.56, 0.10)], 0.038, 4)

    # a haste com a bandeirinha de festa e o cata-vento
    cano(q, "Haste", CREME, [haste, (haste[0], 2.8, 1.55), alto], [0.06, 0.05, 0.04], 5, (False, True))
    bandeirinha(q, haste[0])
    cata_vento(q, (alto[0], alto[1], alto[2] - 0.16), 0.62)
    porquinho(m, (0, topo - 0.02, -2.40))

    m.reserva("RodaT", ACO, tr, (3.1, 1.04, 1.04))
    m.reserva("RodaF", ACO, ex, (3.1, 0.80, 0.80))
    m.reserva("Corpo", VERMELHO, (0, 0.70, -0.6), (0.6, 0.3, 4.4))
    m.reserva("Corpo", MADEIRA, (0, 0.70, 0.6), (2.0, 0.3, 2.1))
    m.reserva("Corpo", CHITA, (0, 1.0, 0.14), (2.0, 0.5, 1.2))
    m.reserva("Corpo", VERMELHO, (0, 1.42, 1.18), (1.7, 1.4, 0.7))
    m.reserva("Eixo", MADEIRA, (0, 0.6, -1.80), (2.6, 0.8, 0.4))
    m.reserva("Porco", PORCO, (0, 1.06, -2.42), (0.6, 0.6, 0.8))
    m.reserva("CordaD", CORDA, (1.28, 1.2, -1.1), (0.14, 0.14, 1.9))
    m.reserva("CordaE", CORDA, (-1.28, 1.2, -1.1), (0.14, 0.14, 1.9))
    m.reserva("Haste", CREME, (haste[0], 2.8, 1.55), (0.12, 4.2, 0.12))
    m.reserva("Bandeira", CORDA, (haste[0], 4.0, 2.3), (0.1, 0.7, 1.3))
    return m


def bandeirinha(q, x):
    """A bandeirinha de festa junina na haste, com o rabo cortado: o pano é de dois pedaços, e cada um bate no seu tempo."""
    y, z, h = 4.0, 1.71, 0.42
    for label, cor, z0, z1, corte in (("Bandeira", C("35C36B"), 0.02, 0.71, 0.0), ("BandeiraP", C("FFD23E"), 0.71, 1.42, 0.40)):
        for s in (-1, 1):
            bm = bmesh.new()
            pts = [(z0, h), (z0, -h), (z1, -h), (z1 - corte, 0), (z1, h)] if corte else [(z0, h), (z0, -h), (z1, -h), (z1, h)]
            vs = [bm.verts.new((x + s * 0.018, y + v, z + u)) for u, v in pts]
            if corte:
                bm.faces.new((vs[0], vs[3], vs[4]))
                bm.faces.new((vs[0], vs[1], vs[3]))
                bm.faces.new((vs[1], vs[2], vs[3]))
            else:
                bm.faces.new(vs)
            bm.normal_update()
            for f in list(bm.faces):
                if f.normal.x * s < 0:
                    f.normal_flip()
            Corrida.cola(q.m, label, cor, "", bm)


def cata_vento(q, onde, raio):
    """O cata-vento de papel, com as pontas dobradas para o miolo: três pás de cada cor."""
    c = Q(q, onde)
    n = 6
    for i in range(n):
        cor = CHITA if i % 2 else CORDA
        a = 360 * i / n
        p = Q(c, (0, 0, 0), (0, 0, a))
        t = math.radians(360 / n)
        canto = (raio, 0.0, 0.05)
        lado = (raio * 0.62 * math.cos(t * 0.92), raio * 0.62 * math.sin(t * 0.92), 0.05)
        dobra = (raio * 0.66 * math.cos(t * 0.46), raio * 0.66 * math.sin(t * 0.46), -0.17)
        for s in (-1, 1):
            bm = bmesh.new()
            v = [bm.verts.new((x, y, z + s * 0.012)) for x, y, z in ((0, 0, 0.04), canto, dobra, lado)]
            for f in ((v[0], v[1], v[2]), (v[0], v[2], v[3])):
                bm.faces.new(f)
            bm.normal_update()
            for f in list(bm.faces):
                if f.normal.z * s < 0:
                    f.normal_flip()
            bmesh.ops.transform(bm, matrix=p.at, verts=bm.verts)
            Corrida.cola(p.m, "CataVento", cor, "", bm)
    for s in (-1, 1):
        c.dome("CataVento", CORDA, 0.10, 0.09, pos=(0, 0, s * 0.03), rot=(s * 90, 0, 0), segments=6, rings=1)


# --------------------------------------------------------------------------------------------------------------------------------- o arquivo do jogo

# --------------------------------------------------------------------------------------------------------------------- 2. o carrinho de supermercado a jato

VERDE, VERDE2, FOLHA, LARANJA, PAO = C("8ADB55"), C("3A9A45"), C("35C36B"), C("FF8A2A"), C("E9A54C")

CARRO = dict(tras=(0, 0.36, 0.02), raio_t=0.36, bitola_t=1.16, pino=(0.80, 0.86, -2.46), frente=(0.80, 0.30, -2.30), raio_f=0.30, estribo=(0, 0.86, 0.62), punho=(0.68, 3.30, 0.28),
             extintor=(0, 0.42, -0.45), jato=(0, 0.42, 1.36), melancia=(0, 1.90, -1.98), panela=(0, 3.40, -1.98), compras=(0, 1.62, -0.85))
# a cesta, atrás e na frente: (z, y, meia largura) no fundo e na boca
CESTA = (((-0.42, 1.42, 0.98), (-0.06, 3.02, 1.18)), ((-2.86, 1.58, 0.78), (-3.16, 2.76, 0.94)))


def na_cesta(t, s):
    """Um lugar da parede de arame: t = 0 no fundo a 1 na boca; s = 0 atrás a 1 na frente. Devolve (z, y, meia largura)."""
    mix = lambda a, b, k: a + (b - a) * k
    return [mix(mix(CESTA[0][0][i], CESTA[0][1][i], t), mix(CESTA[1][0][i], CESTA[1][1][i], t), s) for i in range(3)]


def aro_da_cesta(q, cor, t, raio, lados, canto=0.30, passos=2, fora=0.0):
    (z0, y0, w0), (z1, y1, w1) = na_cesta(t, 0), na_cesta(t, 1)
    volta = lp.rounded_outline([(-w0 - fora, z0 + fora), (w0 + fora, z0 + fora), (w1 + fora, z1 - fora), (-w1 - fora, z1 - fora)], canto, passos)
    q.aberta("Corpo", cor, shape_laco, pontos=[(x, y0 + (y1 - y0) * (z - z0) / (z1 - z0), z) for x, z in volta], raio=raio, lados=lados)


def shape_laco(bm, pontos, raio, lados):
    """Um arame fechado numa volta deitada, com as faces para fora."""
    lp.shape_loop(bm, pontos, raio, normal=(0, 1, 0), segments=lados)
    bm.normal_update()
    meio = sum((Vector(p) for p in pontos), Vector()) / len(pontos)
    longe = max(bm.faces, key=lambda f: (f.calc_center_median() - meio).length)
    if longe.normal.dot(longe.calc_center_median() - meio) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def roda(q, label, onde, raio, larg, cor, cubo, seg=20):
    """A rodinha de borracha, gorda e bem redonda, com o cubo estufado dos lados (um bico só, bem aberto: a sombra macia faz a curva)."""
    pneu(q, label, cor, onde, raio, larg * 0.54, seg=seg)
    rente = larg * 0.3275 + raio * 0.096 + 0.006  # a parede do pneu no lugar em que o cubo encosta, e um fio para fora
    for s in (-1, 1):
        fora = s * onde[0] > 0  # do lado de dentro, onde quase ninguém olha, o cubo é um disco
        q.dome(label, cubo, raio * 0.56, 0.07 if fora else 0.03, pos=(onde[0] + s * rente, onde[1], onde[2]), rot=(0, 0, -90 * s), segments=16 if fora else 8, rings=1)


def melancia(m, onde, panela):
    """A passageira: a melancia mascarada, comprida, em pé na proa, com a panela de capacete (a panela voa sozinha nos pulos)."""
    q = Q(m, (onde[0], 0, onde[2]), label="Melancia")
    n = 12
    y0 = onde[1]
    alturas = ((0.10, 0.36), (0.36, 0.57), (0.68, 0.67), (0.98, 0.675), (1.30, 0.60), (1.56, 0.42))
    aneis = [deitada(y0 + y, r, r * 0.96, r * 0.96, n=n) for y, r in alturas]
    pele(q, "Melancia", aneis, lambda i, k: TINTA if i == 3 else VERDE2 if k % 3 == 1 else VERDE, pontas=((0, y0 + 0.02, 0), (0, y0 + 1.70, 0)))
    for s in (-1, 1):
        olho = Q(q, (s * 0.235, y0 + 1.15, -0.565), (6, s * -20, 0))
        olho.dome("Melancia", BRANCO, 0.185, 0.10, rot=(-90, 0, 0), scale=(1, 1, 1.12), segments=11, rings=2)
        olho.dome("Melancia", TINTA, 0.10, 0.035, pos=(s * -0.03, 0.0, -0.094), rot=(-90, 0, 0), segments=10, rings=1)
    boca = [(-0.17, 0.0), (-0.09, -0.055), (0.0, -0.075), (0.09, -0.055), (0.17, 0.0)]
    fita(q, "Melancia", TINTA, [(x, y0 + 0.80 + y, -0.668 + 0.35 * x * x) for x, y in boca], 0.055, (0, 0, -1), 1.0, costas=False)
    for fim, meio in (((0.42, y0 + 0.92, 1.02), (0.20, y0 + 1.12, 0.82)), ((0.10, y0 + 0.86, 1.06), (0.08, y0 + 1.06, 0.84))):
        fita(q, "Melancia", TINTA, [(0.06, y0 + 1.14, 0.60), meio, fim], 0.17, (0.4, 0.5, 1), 1.0)
    # a panela, de boca para baixo
    p = Q(m, panela, (-7, 0, 5), label="Panela")
    p.lathe("Panela", ACO, [(0.0, 0.46), (0.36, 0.43), (0.50, 0.31), (0.56, -0.01), (0.67, -0.05), (0.56, -0.09), (0.0, 0.02)], segments=12)
    cano(p, "Panela", ACO, [(0.46, 0.06, 0.20), (0.80, 0.10, 0.36), (1.12, 0.07, 0.52)], [0.06, 0.055, 0.09], 4, (False, True))


def carrinho():
    m = Veiculo("VeicCarrinho", view=(-1.15, 0.5, -1.2))
    b = CARRO
    m.junta("RodaT", b["tras"])
    for s, l in ((1, "D"), (-1, "E")):
        m.junta("Garfo" + l, (s * b["pino"][0], *b["pino"][1:]), None, (0, 1, 0))
        m.junta("Roda" + l, (s * b["frente"][0], *b["frente"][1:]), "Garfo" + l)
    m.junta("Extintor", b["extintor"])
    m.junta("Melancia", b["melancia"])
    m.junta("Panela", b["panela"], "Melancia")
    m.junta("Compras", b["compras"])
    for s, l in ((1, "D"), (-1, "E")):
        m.ponto("Pe" + l, (s * 0.56, b["estribo"][1], 0.66))
        m.ponto("Mao" + l, (s * b["punho"][0], *b["punho"][1:]))
    m.ponto("Jato", b["jato"], "Extintor")
    q = Q(m)

    # a cesta: a boca de plástico, gorda, e o arame
    aro_da_cesta(q, OURO, 1.0, 0.088, 5)
    aro_da_cesta(q, ACO, 0.0, 0.055, 4, passos=1)
    for t in (0.36, 0.70):
        aro_da_cesta(q, ACO, t, 0.032, 3, passos=1)
    pontas = []
    for s in (0.13, 0.315, 0.50, 0.685, 0.87):
        pontas += [(k, s) for k in (-1, 1)]
    for k, s in pontas:
        (z0, y0, w0), (z1, y1, w1) = na_cesta(0, s), na_cesta(1, s)
        cano(q, "Corpo", ACO, [(k * w0, y0, z0), (k * w1, y1, z1)], 0.036, 3)
    for s in (0, 1):
        (z0, y0, w0), (z1, y1, w1) = na_cesta(0, s), na_cesta(1, s)
        for k in (-0.5, 0, 0.5):
            cano(q, "Corpo", ACO, [(k * w0, y0, z0), (k * w1, y1, z1)], 0.036, 3)
    for k in (-0.6, -0.2, 0.2, 0.6):
        (z0, y0, w0), (z1, y1, w1) = na_cesta(0, 0), na_cesta(0, 1)
        cano(q, "Corpo", ACO, [(k * w0, y0, z0), (k * w1, y1, z1)], 0.036, 3)

    # a armação: do punho desce até a roda de trás, corre por baixo e sobe na proa
    for s in (-1, 1):
        cano(q, "Corpo", ACO, [(s * x, y, z) for x, y, z in ((1.14, 3.30, 0.28), (1.22, 3.10, -0.06), (1.12, 1.60, -0.26), (1.06, 0.98, -0.22), (1.02, 0.80, -0.34), (0.98, 0.76, -0.60),
                                                             (0.84, 0.78, -2.20), (0.80, 0.86, -2.52), (0.80, 1.60, -2.68))], 0.078, 4)
        cano(q, "Corpo", ACO, [(s * 1.05, 0.95, -0.22), (s * 0.99, 0.36, 0.02), (s * 1.12, 0.36, 0.02)], 0.078, 4)
        cano(q, "Corpo", ACO, [(s * 0.92, 0.78, -0.40), (s * 0.92, 0.79, 0.50)], 0.07, 4)
    for z in (-1.20, 0.10):  # a travessa e a fita que prendem o extintor
        cano(q, "Corpo", ACO, [(-0.95, 0.77, z), (0.95, 0.77, z)], 0.06, 4)
        q.aberta("Corpo", ACO, shape_anel, (0, b["extintor"][1], z), (0, 90, 0), perfil=[(-0.10, 0.325), (0.10, 0.325)], dentro=(0, 0), seg=10, fecha=False)

    # o que é de plástico amarelo: o punho, o estribo e o para-choque
    cano(q, "Corpo", OURO, [(x, b["punho"][1], b["punho"][2]) for x in (-1.24, -1.12, 1.12, 1.24)], [0.08, 0.135, 0.135, 0.08], 6, (True, True))
    degrau = lp.rounded_outline([(-1.10, 0.38), (1.10, 0.38), (1.10, 0.86), (-1.10, 0.86)], 0.23, 2)
    tabua(q, "Corpo", OURO, degrau, b["estribo"][1] - 0.13, b["estribo"][1], 0.05)
    cano(q, "Corpo", OURO, [(-0.90, 1.08, -2.70), (-0.80, 1.08, -2.88), (-0.52, 1.08, -2.98), (0.52, 1.08, -2.98), (0.80, 1.08, -2.88), (0.90, 1.08, -2.70)], [0.09, 0.14, 0.14, 0.14, 0.14, 0.09], 6, (True, True))
    for s in (-1, 1):  # os faróis, em cima do para-choque
        f = Q(q, (s * 0.50, 1.36, -2.92), (6, s * -6, 0))
        f.dome("Corpo", OURO, 0.20, 0.20, rot=(90, 0, 0), segments=12, rings=1)
        f.dome("Corpo", CREME, 0.18, 0.09, rot=(-90, 0, 0), segments=12, rings=2)

    # as rodas: as de trás fixas; as da frente no garfo que gira (a direita é a bamba)
    for s, l in ((1, "D"), (-1, "E")):
        roda(q, "RodaT", (s * b["bitola_t"], *b["tras"][1:]), b["raio_t"], 0.28, TINTA, OURO, seg=22)
        x, y, z = s * b["frente"][0], *b["frente"][1:]
        roda(q, "Roda" + l, (x, y, z), b["raio_f"], 0.22, TINTA, OURO)
        g = "Garfo" + l
        q.dome(g, ACO, 0.15, 0.12, pos=(x, 0.66, b["pino"][2]), segments=7, rings=1)
        for k in (-1, 1):
            cano(q, g, ACO, [(x + k * 0.10, 0.70, b["pino"][2] + 0.02), (x + k * 0.165, 0.60, b["pino"][2] + 0.05), (x + k * 0.165, y - 0.03, z)], [0.05, 0.065, 0.05], 4, (False, True))

    # o extintor: o jato
    e = Q(q, (0, b["extintor"][1], 0))
    tanque = ((-1.66, 0.09), (-1.60, 0.20), (-1.42, 0.30), (0.22, 0.30), (0.40, 0.22), (0.50, 0.12))
    e.aberta("Extintor", VERMELHO, shape_aneis, aneis=[Corrida.volta((0, z, 0), 10, r, r) for z, r in tanque], rot=(90, 0, 0), tampa0=True)
    e.aberta("Extintor", CREME, shape_anel, (0, 0, -0.55), (0, 90, 0), perfil=[(-0.26, 0.315), (0.26, 0.315)], dentro=(0, 0), seg=10, fecha=False)
    e.aberta("Extintor", TINTA, shape_aneis, aneis=[Corrida.volta((0, z, 0), 10, r, r) for z, r in ((0.46, 0.11), (0.80, 0.11), (1.36, 0.30), (1.0, 0.004))], rot=(90, 0, 0))
    fita(e, "Extintor", TINTA, [(0, 0.08, 0.56), (0, 0.24, 0.62), (0, 0.27, 0.98)], 0.13, (0, 1, -0.4), 1.0)
    cano(e, "Extintor", TINTA, [(0.08, 0.02, 0.62), (0.30, 0.05, 0.62), (0.42, 0.0, 0.40), (0.34, -0.06, -0.05)], 0.05, 3)

    # as compras: a baguete e o alho-poró espetados, as laranjas no fundo
    baguete = Q(q, (-0.58, 2.92, -0.74), (-80, -14, 0))
    pontas = ((-1.24, 0.09), (-1.16, 0.20), (-0.96, 0.265), (0.96, 0.265), (1.16, 0.20), (1.24, 0.09))
    baguete.aberta("Compras", PAO, shape_aneis, aneis=[Corrida.volta((0, z, 0), 8, r, r) for z, r in pontas], rot=(90, 0, 0), tampa0=True, tampa1=True)
    for lado in (0, 180):  # os talhos: uma fileira para a frente, outra para quem vem atrás
        for i in range(3):
            corte = Q(baguete, (0, 0, (i - 1) * 0.60 + lado * 0.0012), (0, 0, lado))
            Q(corte, (0, 0.235, 0), (0, 50, 0), (0.075, 0.05, 0.24)).dome("Compras", CREME, 1.0, 1.0, segments=6, rings=1)
    cano(q, "Compras", CREME, [(0.50, 1.62, -0.80), (0.60, 3.00, -0.66)], [0.17, 0.15], 6)
    for giro, comp, cai, torce in ((20, 0.95, 0.42, 0.9), (150, 0.86, 0.40, -0.9), (262, 1.15, 0.26, 1.0)):  # as folhas do alho-poró, largas e meio torcidas (de lado nenhuma vira um risco)
        g = math.radians(giro)
        d, ao_lado = Vector((math.cos(g), 0, math.sin(g))), Vector((-math.sin(g), 0, math.cos(g)))
        base = Vector((0.60, 2.94, -0.66))
        linha = [tuple(base + d * fora_ + Vector((0, sobe, 0))) for fora_, sobe in ((0.02, 0.0), (0.10, comp * 0.52), (cai * 0.66, comp * 0.92), (cai + 0.22, comp * 0.98))]
        fita(q, "Compras", FOLHA, linha, 0.40, tuple(Vector((0, 0.7, 0)) - d + ao_lado * torce), 0.30)
    for x, y, z in ((-0.40, 1.84, -1.22), (0.40, 1.84, -1.24)):
        ovo(q, "Compras", LARANJA, (x, y, z), (0.28, 0.27, 0.28), seg=7, aneis=4)

    melancia(m, b["melancia"], b["panela"])

    m.reserva("Corpo", ACO, (0, 2.2, -1.6), (2.0, 1.4, 3.0))
    m.reserva("Corpo", OURO, (0, 3.30, 0.28), (2.4, 0.26, 0.26))
    m.reserva("Corpo", OURO, (0, 0.80, 0.62), (2.2, 0.16, 0.5))
    m.reserva("Corpo", ACO, (1.0, 0.78, -1.3), (0.16, 0.2, 2.6))
    m.reserva("Corpo", ACO, (-1.0, 0.78, -1.3), (0.16, 0.2, 2.6))
    m.reserva("Extintor", VERMELHO, (0, 0.42, -0.55), (0.6, 0.6, 2.2))
    m.reserva("Extintor", TINTA, (0, 0.42, 1.0), (0.5, 0.5, 0.8))
    m.reserva("RodaT", TINTA, b["tras"], (2.6, 0.72, 0.72))
    for s, l in ((1, "D"), (-1, "E")):
        m.reserva("Roda" + l, TINTA, (s * b["frente"][0], *b["frente"][1:]), (0.24, 0.6, 0.6))
    m.reserva("Melancia", VERDE, (0, 2.75, -1.98), (1.35, 1.7, 1.3))
    m.reserva("Panela", ACO, (0, 3.55, -1.98), (1.1, 0.5, 1.1))
    m.reserva("Compras", PAO, (-0.56, 2.9, -0.72), (0.5, 2.4, 0.5))
    return m


# ------------------------------------------------------------------------------------------------------------------------------ 3. a capivara montada

PELO, PELO2, NARIZ = C("D0884E"), C("8A5636"), C("5A382F")
ROXO, VIDRO = C("7B45E8"), C("BFE9FF")

# o lombo a 2,9 do chão, a cabeça na frente de tudo; a pessoa senta em z = 0,3
CABECA, K = (0, 3.76, -2.02), 0.9  # o meio da cabeça e o tamanho dela (1 = o da juíza da corrida)


def na_cabeca(x, y, z):
    return (CABECA[0] + x * K, CABECA[1] + y * K, CABECA[2] + z * K)


CAPI = dict(pescoco=(0, 2.66, -1.30), orelhas=na_cabeca(0, 0.80, 0.35), oculos=na_cabeca(0, 0.237, -0.438), tangerina=na_cabeca(0, 0.98, 0.10), fita=(0, 2.60, 2.34),
            freio=(0, 3.12, -3.02), rede=(0.32, 4.08, -0.46), perna_f=(0.76, 1.70, -1.02), pe_f=(0.80, 0.80, -1.00), perna_t=(0.84, 1.86, 1.40), pe_t=(0.90, 0.82, 1.64),
            estribo=(1.55, 2.28, -0.14), assento=(0, 3.10, 0.30))
TESTA = 58  # graus que os óculos sobem dos olhos para a testa (a junta está onde a volta encosta nos dois lugares)
# o corpo, do peito à garupa: (z, y do meio, meia largura, para cima, para baixo)
TRONCO = ((-1.62, 2.10, 0.66, 0.62, 0.62), (-1.38, 2.05, 0.92, 0.82, 0.86), (-0.90, 2.00, 1.07, 0.90, 1.00), (-0.20, 2.00, 1.12, 0.90, 1.06), (0.55, 2.00, 1.16, 0.93, 1.08),
          (1.25, 2.02, 1.20, 1.02, 1.04), (1.80, 2.05, 1.10, 1.00, 0.90), (2.14, 2.10, 0.84, 0.80, 0.64), (2.34, 2.14, 0.48, 0.46, 0.36))


def no_tronco(z, graus, fora=0.0, e=2.25):
    """Um lugar da pele do corpo: em que z, e a quantos graus da barriga (180 = o meio das costas), `fora` para fora dela."""
    for a, b in zip(TRONCO, TRONCO[1:]):
        if z <= b[0] or b is TRONCO[-1]:
            k = (z - a[0]) / (b[0] - a[0])
            _, y, larg, cima, baixo = [u + (v - u) * k for u, v in zip(a, b)]
            break
    t = math.radians(graus)
    s, c = math.sin(t), -math.cos(t)

    def pot(v):
        return math.copysign(abs(v) ** (2 / e), v)

    return ((larg + fora) * pot(s), y + ((cima if c > 0 else baixo) + fora) * pot(c), z)


def shape_manta(bm, linhas, parte=None, qual=None):
    """Um pano que passa pelas linhas de pontos, com a face para fora do corpo; só os quadradinhos em que qual(i, k) == parte."""
    vs = [[bm.verts.new(p) for p in l] for l in linhas]
    for i in range(len(vs) - 1):
        for k in range(len(vs[0]) - 1):
            if qual is None or qual(i, k) == parte:
                bm.faces.new((vs[i][k], vs[i][k + 1], vs[i + 1][k + 1], vs[i + 1][k]))
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    bm.normal_update()
    meio = Vector((0, 2.0, sum(p[2] for l in linhas for p in l) / sum(len(l) for l in linhas)))
    if sum((f.normal * f.calc_area()).dot(f.calc_center_median() - meio) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


def shape_aro(bm, centros, eixo, perfil, fecha=False):
    """Uma cinta que dá a volta pelos `centros` (uma volta fechada em volta do `eixo`): perfil [(para fora, ao longo do eixo)]. fecha: a cinta é maciça."""
    ps, ax = [Vector(p) for p in centros], Vector(eixo).normalized()
    n, meio = len(ps), sum((Vector(p) for p in centros), Vector()) / len(centros)
    aneis, dentro = [], []
    for i, p in enumerate(ps):
        anda = (ps[(i + 1) % n] - ps[i - 1]).normalized()
        fora = anda.cross(ax).normalized()
        if fora.dot(p - meio) < 0:
            fora = -fora
        aneis.append([bm.verts.new(p + fora * f + ax * a) for f, a in perfil])
        dentro.append(p + fora * (sum(f for f, _ in perfil) / len(perfil) - (0 if fecha else 0.05)))
    for i in range(n):
        j = (i + 1) % n
        for k in range(len(perfil) if fecha else len(perfil) - 1):
            l = (k + 1) % len(perfil)
            f = bm.faces.new((aneis[i][k], aneis[i][l], aneis[j][l], aneis[j][k]))
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - (dentro[i] + dentro[j]) / 2) < 0:
                f.normal_flip()


def estrela(q, label, cor, z, graus, raio, fora):
    """Uma estrela de cinco pontas deitada na pele do corpo."""
    c = Vector(no_tronco(z, graus, fora))
    sobe = (Vector(no_tronco(z, graus + 6, fora)) - Vector(no_tronco(z, graus - 6, fora))).normalized()
    if sobe.y < 0:
        sobe = -sobe
    atras = (Vector(no_tronco(z + 0.1, graus, fora)) - Vector(no_tronco(z - 0.1, graus, fora))).normalized()
    pts = []
    for i in range(10):
        r = raio * (1 if i % 2 == 0 else 0.50)
        pts.append(tuple(c + atras * math.sin(math.pi * i / 5) * r + sobe * math.cos(math.pi * i / 5) * r))
    q.aberta(label, cor, shape_leque, pontos=pts, para=(c.x, 0.5, 0))


def pernas(q, l, s, b):
    """As quatro patas são duas peças cada: a perna do pelo e a bota escura de três dedos, que dobra no joelho."""
    def pele_da(label, cor, aneis, pontas, n):
        pele(q, label, [Corrida.volta((x, y, z), n, rx, rz, k=2.15) for x, y, z, rx, rz in aneis], cor, pontas=pontas, centros=[(x, y, z) for x, y, z, _, _ in aneis])

    x, _, z = b["pe_f"]
    x *= s
    pele_da("PernaF" + l, PELO, [(x - s * 0.08, 2.06, z, 0.34, 0.42), (x - s * 0.04, 1.62, z, 0.43, 0.50), (x, 1.10, z, 0.38, 0.40), (x, 0.80, z, 0.33, 0.34), (x, 0.60, z, 0.22, 0.22)],
            (None, (x, 0.52, z)), 9)
    x2, _, z2 = b["pe_t"]
    x2 *= s
    pele_da("PernaT" + l, PELO, [(x2 - s * 0.14, 2.46, z2 - 0.34, 0.26, 0.40), (x2 - s * 0.07, 2.10, z2 - 0.28, 0.42, 0.66), (x2 - s * 0.02, 1.62, z2 - 0.20, 0.45, 0.68), (x2, 1.20, z2 - 0.08, 0.40, 0.48),
                                 (x2, 0.84, z2, 0.33, 0.35), (x2, 0.60, z2, 0.22, 0.22)], (None, (x2, 0.52, z2)), 9)
    for label, cx, cz, longo in (("PataF" + l, x, z, 0.0), ("PataT" + l, x2, z2, 0.10)):
        pele_da(label, PELO2, [(cx, 1.02, cz, 0.20, 0.20), (cx, 0.90, cz, 0.355, 0.36), (cx, 0.68, cz, 0.355, 0.36), (cx, 0.44, cz - 0.02, 0.32, 0.34), (cx, 0.20, cz - 0.14 - longo, 0.42, 0.52 + longo),
                               (cx, 0.03, cz - 0.14 - longo, 0.40, 0.50 + longo)], ((cx, 1.05, cz), (cx, 0.0, cz - 0.14 - longo)), 9)
        for d in (-1, 0, 1):
            q.dome(label, PELO2, 0.165, 0.38, pos=(cx + d * 0.25, 0.155, cz - 0.38 - longo * 2 + 0.07 * abs(d)), rot=(-90, -d * 10, 0), segments=6, rings=2)


def capivara():
    m = Veiculo("VeicCapivara", 4000, view=(-1.05, 0.42, -1.25))
    b = CAPI
    m.junta("Cabeca", b["pescoco"])
    m.junta("Orelhas", b["orelhas"], "Cabeca")
    m.junta("Oculos", b["oculos"], "Cabeca")
    m.junta("Tangerina", b["tangerina"], "Cabeca")
    m.junta("Redeas", b["freio"], "Cabeca")
    m.junta("Fita", b["fita"])
    for s, l in ((1, "D"), (-1, "E")):
        for n in "ft":
            m.junta("Perna" + n.upper() + l, (s * b["perna_" + n][0], *b["perna_" + n][1:]))
            m.junta("Pata" + n.upper() + l, (s * b["pe_" + n][0], *b["pe_" + n][1:]), "Perna" + n.upper() + l)
        m.ponto("Pe" + l, (s * b["estribo"][0], *b["estribo"][1:]))
        m.ponto("Mao" + l, (s * b["rede"][0], *b["rede"][1:]), "Redeas")
    m.ponto("Assento", b["assento"])
    q = Q(m)

    # o corpo de barril e o pescoço grosso (o cotoco do rabo fica debaixo do laço)
    pele(q, "Corpo", [em_pe(y, z, a, c1, b1, 0, n=16, e=2.25) for z, y, a, c1, b1 in TRONCO], PELO, pontas=((0, 2.10, -1.76), (0, 2.16, 2.42)))
    cano(q, "Corpo", PELO, [(0, 2.32, -1.15), (0, 2.77, -1.50), (0, 3.30, -1.85)], [0.88, 0.84, 0.77], 12)

    # a manta roxa de friso de ouro e estrela, a barrigueira e a sela vermelha de encosto alto
    zs = (-0.66, -0.52, -0.10, 0.36, 0.84, 1.20, 1.34)
    graus = (74, 81, 101, 123, 144, 162, 180, 198, 216, 237, 259, 279, 286)
    linhas = [[no_tronco(z, g, 0.055) for g in graus] for z in zs]

    def borda(i, k):
        return i in (0, len(zs) - 2) or k in (0, len(graus) - 2)

    for cor, parte in ((OURO, True), (ROXO, False)):
        q.aberta("Corpo", cor, shape_manta, linhas=linhas, parte=parte, qual=borda)
    for g in (112, 248):
        estrela(q, "Corpo", OURO, 0.92, g, 0.29, 0.12)
    q.aberta("Corpo", OURO, shape_manta, linhas=[[no_tronco(z, g, 0.05) for g in (-78, -50, -25, 0, 25, 50, 78)] for z in (-0.06, 0.16)])
    sela = [(-0.52, 0.30, 0.32, 0.20, 2.98), (-0.38, 0.46, 0.32, 0.26, 2.98), (-0.12, 0.58, 0.16, 0.26, 2.98), (0.24, 0.68, 0.14, 0.26, 2.98), (0.58, 0.74, 0.22, 0.26, 3.00),
            (0.82, 0.70, 0.48, 0.28, 3.02), (0.96, 0.56, 0.54, 0.24, 3.04)]
    pele(q, "Corpo", [em_pe(y, z, a, c1, b1, 0, n=12, e=2.5) for z, a, c1, b1, y in sela], VERMELHO, pontas=((0, 3.08, -0.60), (0, 3.18, 1.05)))
    arco = [(0.66 * math.cos(math.radians(a)), 3.06 + 0.58 * math.sin(math.radians(a)), 0.97) for a in range(4, 177, 22)]
    cano(q, "Corpo", OURO, arco, 0.07, 3, (True, True))  # o friso do encosto
    cano(q, "Corpo", OURO, [(0, 3.20, -0.44), (0, 3.52, -0.60)], [0.11, 0.08], 6)
    ovo(q, "Corpo", OURO, (0, 3.58, -0.62), (0.17, 0.12, 0.17), (18, 0, 0), seg=7, aneis=4)
    for s in (-1, 1):  # o loro e o estribo, redondo em cima e chato embaixo, em que cabe o pé inteiro
        x, y, z = s * b["estribo"][0], b["estribo"][1], b["estribo"][2]
        volta = [(x + s * dx, y + dy, z) for dx, dy in ((0.0, 0.60), (0.30, 0.52), (0.54, 0.26), (0.58, 0.04), (0.40, -0.07), (-0.40, -0.07), (-0.58, 0.04), (-0.54, 0.26), (-0.30, 0.52))]
        q.aberta("Corpo", OURO, shape_aro, centros=volta, eixo=(0, 0, 1), perfil=[(-0.06, 0.0), (0.05, -0.11), (0.05, 0.11)], fecha=True)
        fita(q, "Corpo", VERMELHO, [no_tronco(0.10, 180 - s * 26, 0.12), no_tronco(-0.02, 180 - s * 44, 0.20), (x + s * 0.02, y + 0.62, z)], 0.27, (s * 0.4, 1, 0), 0.85)

    # o cachecol de aviador: a volta gorda no pescoço, o nó do lado e as duas pontas curtas no peito
    gola = Q(q, (0, 2.74, -1.50), (-40, 0, 0))
    perfil = [(0.80, -0.25), (0.98, -0.17), (1.05, 0.0), (0.98, 0.17), (0.80, 0.25)]
    gola.aberta("Corpo", VERMELHO, shape_aneis, aneis=[Corrida.volta((0, y, 0), 16, r * 1.04, r * 0.98) for r, y in perfil])
    ovo(q, "Corpo", VERMELHO, (-0.60, 2.36, -2.06), (0.25, 0.23, 0.22), (0, 20, 0), seg=8, aneis=4)
    for dx, comp in ((-0.24, 0.66), (0.06, 0.84)):
        fita(q, "Corpo", VERMELHO, [(-0.60, 2.32, -2.12), (-0.60 + dx * 0.6, 2.32 - comp * 0.5, -2.08), (-0.60 + dx, 2.32 - comp, -1.96)], 0.24, (-0.25, 0, -1), 1.35)

    # o laço de fita no rabo: é o que quem anda atrás vê; as duas pontas (Fita) voam no galope e pendem quando ela para
    r = Q(q, b["fita"])
    ovo(r, "Corpo", VERMELHO, (0, 0, 0.08), (0.20, 0.18, 0.15), seg=7, aneis=4)
    for s in (-1, 1):
        asa = [(0.06, 0.07), (0.36, 0.33), (0.66, 0.34), (0.80, 0.12), (0.72, -0.12), (0.40, -0.13), (0.06, -0.06)]
        placa(r, "Corpo", VERMELHO, [(s * x, y) for x, y in asa[::s]], 0.15, 0.06, (0, 0, 0.07), (0, s * 14, 0))
        pts = [(s * (0.05 + 0.34 * t), 0.12 * math.sin(5.4 * t + (1.2 if s > 0 else 0)) - 0.03, 0.06 + (1.75 if s > 0 else 1.45) * t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        fita(r, "Fita", VERMELHO, pts, 0.30, (0, 1, 0), 1.25)

    for s, l in ((1, "D"), (-1, "E")):
        pernas(q, l, s, b)
    cabeca_da_capivara(m, b)

    m.reserva("Corpo", PELO, (0, 2.0, 0.3), (2.3, 1.9, 4.2))
    m.reserva("Corpo", ROXO, (0, 2.62, 0.34), (2.0, 0.9, 1.9))
    m.reserva("Corpo", VERMELHO, (0, 3.25, 0.85), (1.3, 0.8, 0.4))
    m.reserva("Corpo", VERMELHO, (0, 2.74, -1.50), (1.9, 0.6, 1.3))
    m.reserva("Cabeca", PELO, na_cabeca(0, 0, 0), (2.2, 1.8, 1.8))
    m.reserva("Cabeca", PELO, na_cabeca(0, -0.46, -1.10), (1.75, 1.3, 1.7))
    m.reserva("Cabeca", TINTA, na_cabeca(0, 0.46, -0.05), (2.3, 0.6, 1.95))
    m.reserva("Cabeca", NARIZ, na_cabeca(0, 0, -1.90), (1.15, 0.55, 0.5))
    m.reserva("Oculos", OURO, na_cabeca(0, 1.10, -0.70), (1.9, 0.3, 0.7))
    for s in (1, -1):
        m.reserva("Orelhas", PELO2, na_cabeca(s * 1.05, 1.0, 0.35), (0.45, 0.55, 0.3))
    m.reserva("Tangerina", LARANJA, na_cabeca(0, 1.25, 0.10), (0.6, 0.52, 0.6))
    for s, l in ((1, "D"), (-1, "E")):
        m.reserva("PernaF" + l, PELO, (s * 0.78, 1.25, -1.0), (0.6, 1.2, 0.6))
        m.reserva("PernaT" + l, PELO, (s * 0.86, 1.45, 1.5), (0.7, 1.4, 0.9))
        m.reserva("PataF" + l, PELO2, (s * 0.80, 0.4, -1.1), (0.7, 0.8, 0.9))
        m.reserva("PataT" + l, PELO2, (s * 0.90, 0.4, 1.5), (0.7, 0.8, 0.9))
    return m


def tira_enterradas(m, label, cor, dentro):
    """Tira as faces que ficam inteiras dentro de outra parte da mesma pele: dentro(p) diz se o ponto está enterrado."""
    for g in m.groups.values():
        if g["label"] == label and tuple(g["color"]) == tuple(cor):
            fora = [f for f in g["bm"].faces if all(dentro(v.co) for v in f.verts)]
            bmesh.ops.delete(g["bm"], geom=fora, context="FACES")


def cabeca_da_capivara(m, b):
    """A mesma cara da juíza da corrida (os números são os dela, medidos do meio da cabeça): dois caixotes macios, a ponta do focinho escura, a dentuça, a
    máscara com o nó atrás e a pálpebra pesada."""
    q = Q(m, CABECA, scale=(K, K, K), label="Cabeca")
    Corrida.fofo(q, "Cabeca", PELO, (2.46, 2.04, 2.0), k=3.0, n=4, molda=lambda x, y, z: (x * (1.0 - 0.08 * y), y, z))
    Corrida.fofo(q, "Cabeca", PELO, (1.98, 1.46, 1.86), (0, -0.46, -1.15), k=4.2, n=4, molda=lambda x, y, z: (x * (1 - 0.06 * y), y, z))

    def enterrado(p):
        x, y, z = [(a - c) / K for a, c in zip(p, CABECA)]
        cranio = abs(x / 1.20) ** 3 + abs(y / 0.99) ** 3 + abs(z / 0.97) ** 3
        focinho = abs(x / 0.96) ** 4.2 + abs((y + 0.46) / 0.70) ** 4.2 + abs((z + 1.15) / 0.90) ** 4.2
        return min(cranio, focinho) < 1

    tira_enterradas(m, "Cabeca", PELO, enterrado)
    Corrida.fofo(q, "Cabeca", NARIZ, (1.34, 0.62, 0.56), (0, 0, -1.89), (10, 0, 0), k=3.2, n=3)
    for s in (-1, 1):
        q.dome("Cabeca", TINTA, 0.13, 0.06, pos=(s * 0.38, 0.03, -2.145), rot=(-80, 0, s * 20), scale=(0.85, 1, 1.45), segments=8, rings=1)
        Corrida.fofo(q, "Cabeca", BRANCO, (0.29, 0.46, 0.16), (s * 0.155, -0.92, -2.05), (4, 0, 0), k=4.0, n=2)
    boca = macio([(-0.72, -0.52, -2.03), (-0.40, -0.68, -2.08), (0.0, -0.73, -2.09), (0.40, -0.68, -2.08), (0.72, -0.52, -2.03)], 2)
    cano(q, "Cabeca", TINTA, boca, 0.055, 3, (True, True))
    cano(q, "Cabeca", TINTA, [(0, -0.24, -2.10), (0, -0.73, -2.095)], 0.048, 4)
    # a máscara: a faixa dá a volta na cabeça toda; o nó e as duas pontas atrás
    faixa = [(0.12, 2.46, 2.00), (0.18, 2.60, 2.14), (0.76, 2.54, 2.13), (0.85, 2.32, 1.94), (0.86, 1.56, 1.32)]  # a última fecha a beirada de cima na testa
    pele(q, "Cabeca", [Corrida.volta((0, y, 0), 18, w / 2, d / 2, k=2.9) for y, w, d in faixa], TINTA, centros=[(0, 0.46, 0)] * 5)
    ovo(q, "Cabeca", TINTA, (0, 0.44, 1.12), (0.22, 0.18, 0.16), seg=7, aneis=4)
    for s in (-1, 1):
        fita(q, "Cabeca", TINTA, [(s * 0.05, 0.42, 1.18), (s * 0.24, 0.24, 1.36), (s * 0.40, -0.14, 1.44)], 0.30, (s * 0.2, 0.5, 0.8), 1.25)
    # os olhos enormes, com a pálpebra pesada de quem já viu de tudo
    r = 0.40
    for s in (-1, 1):
        o = Q(q, (s * 0.53, 0.50, -1.03), (0, s * -10, 0))
        o.dome("Cabeca", BRANCO, r, r * 0.52, rot=(-90, 0, 0), scale=(1, 1, 1.12), segments=14, rings=3)
        o.dome("Cabeca", TINTA, r * 0.58, r * 0.24, pos=(-s * 0.05, -0.05, -r * 0.36), rot=(-90, 0, 0), scale=(1, 1, 1.12), segments=11, rings=2)
        o.dome("Cabeca", BRANCO, r * 0.18, r * 0.1, pos=(-s * 0.05 + 0.07, 0.05, -r * 0.555), rot=(-90, 0, 0), segments=7, rings=1)
        o.dome("Cabeca", PELO, r * 1.10, r * 0.76, pos=(0, r * 0.40, 0.02), rot=(0, 0, s * -6), scale=(1, 1, 0.60), segments=12, rings=2)

    # as orelhas redondas
    for s in (-1, 1):
        ovo(Q(q, label="Orelhas"), "Orelhas", PELO2, (s * 1.06, 1.12, 0.42), (0.37, 0.48, 0.19), (-8, 0, -s * 27), seg=10, aneis=5)

    # os óculos de piloto, levantados na testa: dois aros gordos, a ponte, a tira e o vidro. No galope eles descem para os olhos
    g = Q(Q(m, b["oculos"], (TESTA, 0, 0), (K, K, K)), (0, -0.237, 0.438), label="Oculos")  # daqui para dentro, a medida da cabeça, com os óculos nos olhos
    for s in (-1, 1):
        a = Q(g, (s * 0.52, 0.50, -1.16), (0, s * -10, 0))
        a.aberta("Oculos", OURO, shape_aneis, rot=(-90, 0, 0), aneis=[Corrida.volta((0, y, 0), 13, r, r * 1.04) for y, r in ((-0.06, 0.49), (0.08, 0.535), (0.18, 0.49), (0.14, 0.40))])
        a.dome("Oculos", VIDRO, 0.42, 0.08, pos=(0, 0, -0.10), rot=(-90, 0, 0), scale=(1, 1, 1.04), segments=13, rings=1, material="Glass")
    meia = [(1.01, -1.10)] + [(x, z) for x, _, z in Corrida.volta((0, 0, 0), 18, 1.375, 1.13, k=4.2)[2:10]]  # a tira sai da beirada de um aro e volta no outro
    tira = meia + [(-x, z) for x, z in meia[-2::-1]]
    pele(g, "Oculos", [[(x, y, z) for x, z in tira] for y in (0.39, 0.61)], OURO, fecha=False, centros=[(0, 0.5, 0)] * 2)
    cano(g, "Oculos", OURO, [(-0.10, 0.54, -1.27), (0, 0.57, -1.29), (0.10, 0.54, -1.27)], 0.06, 4)

    # a tangerina, com a folhinha
    t = Q(m, b["tangerina"], (0, 0, 5), label="Tangerina")
    t.lathe("Tangerina", LARANJA, [(0.0, -0.03), (0.20, 0.0), (0.33, 0.14), (0.33, 0.30), (0.22, 0.44), (0.07, 0.49), (0.0, 0.46)], segments=11)
    fita(t, "Tangerina", FOLHA, [(0.0, 0.45, 0), (0.16, 0.62, 0.02), (0.40, 0.60, 0.05)], 0.26, (-0.4, 1, 0.3), 0.3)

    # a rédea: um laço só, dos cantos da boca até as mãos
    lado = [(0.66, 3.27, -3.84), (0.90, 3.22, -3.56), (1.03, 3.17, -2.90), (1.21, 3.24, -2.05), (1.12, 3.58, -1.24), (0.70, 3.94, -0.74), (0.32, 4.08, -0.46), (0.0, 4.09, -0.42)]
    linha = lado[:1] + macio(lado[1:] + [(-x, y, z) for x, y, z in lado[-2:0:-1]], 2) + [(-lado[0][0], *lado[0][1:])]
    cano(Q(m), "Redeas", PELO2, linha, 0.065, 3)


MODELOS = [("Rolima", rolima), ("Carrinho", carrinho), ("Capivara", capivara)]


def texto():
    return V.texto(MODELOS, SHAPES, "VeiculosB")


def build():
    modelos = [faz() for _, faz in MODELOS]
    V.escreve(MODELOS, SHAPES, "VeiculosB")
    return modelos


if __name__ == "__main__":
    lp.run(build)
