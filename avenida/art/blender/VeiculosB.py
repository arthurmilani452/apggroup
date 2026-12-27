"""OS VEÍCULOS DA CORRIDA, a outra metade (a primeira, a classe e o pincel são do Veiculos.py; o jeito de andar destes é do Shared/RideMovesB):

  VeicRolima      o carrinho de rolimã da ladeira: três tábuas pregadas, as rodas são rolamentos de verdade (as bolinhas correm no trilho), a corda vira o eixo da
                  frente e a pessoa vai sentada no chão, com os pés no eixo. Freio de chinelo, almofada de chita, cata-vento, bandeirinha e, na proa, o
                  porquinho-cofre mascarado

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
from Caes import em_pe, pele  # noqa: E402
from LojinhasKit import C, shape_almofada, shape_leque  # noqa: E402
from Malas import Q, shape_aneis  # noqa: E402
from Veiculos import BRANCO, CREME, OURO, TINTA, VERMELHO, Veiculo, cano, fita, macio, ovo, shape_anel  # noqa: E402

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
        q.dome(label, aco, gordo, gordo * 0.75, pos=(onde[0] + lado * (w - 0.07), onde[1] + meio * math.cos(a), onde[2] + meio * math.sin(a)), rot=(0, 0, -90 * lado), segments=6, rings=1)
    q.dome(label, aco, miolo, 0.12, pos=(onde[0] + lado * (w - 0.07), onde[1], onde[2]), rot=(0, 0, -90 * lado), segments=8, rings=2)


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
        rolamento(q, "RodaF", (s * b["bitola_f"], *ex[1:]), b["raio_f"], s, ACO, TINTA, seg=16, bolas=6, larg=0.30, aba=0.08, chato=False)
        rolamento(q, "RodaT", (s * b["bitola_t"], *tr[1:]), b["raio_t"], s, ACO, TINTA, seg=18, bolas=7, larg=0.36, aba=0.10)

    # o eixo da frente, que a pessoa vira com os pés: o caibro, os dois apoios de pé e as cunhas que os seguram
    tabua(q, "Eixo", MADEIRA, [(-1.32, -0.16), (1.32, -0.16), (1.32, 0.16), (-1.32, 0.16)], 0.28, 0.54, 0.06, pos=(0, 0, ex[2]))
    for s in (-1, 1):
        x, y, z = s * b["pe"][0], b["pe"][1], b["pe"][2]
        apoio = lp.rounded_outline([(-0.40, -0.36), (0.40, -0.36), (0.36, 0.36), (-0.36, 0.36)], 0.18, 1)
        placa(q, "Eixo", MADEIRA, apoio, 0.14, 0.05, (x, y - 0.024, z - 0.066), (-20, 0, 0))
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
        d = (c - a).normalized()
        cano(q, "Corda" + l, CORDA, macio([tuple(a), tuple(a.lerp(c, 0.5) + Vector((s * 0.03, -0.09, 0.06))), tuple(c - d * 0.05)], 2), 0.055, 4)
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

MODELOS = [("Rolima", rolima)]


def texto():
    return V.texto(MODELOS, SHAPES, "VeiculosB")


def build():
    modelos = [faz() for _, faz in MODELOS]
    V.escreve(MODELOS, SHAPES, "VeiculosB")
    return modelos


if __name__ == "__main__":
    lp.run(build)
