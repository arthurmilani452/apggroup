"""A PATA SUJA (em inglês, MUDDY PAW), o pet shop da zona 1: o banho e tosa que perdeu a guerra contra a lama e a espuma.

  TelhadoPetShop   o cachorro-salsicha gigante, deitado na marquise com as patas sujas penduradas: a espuma na cabeça e o pato em cima (Rabo balança)
  FachadaPetShop   parede respingada de lama, colunas de osso, o nome numa coleira vermelha e, na portinha do cachorro, um pug entalado: o traseiro fica do
                   lado de fora e a cara do lado de dentro (é o mesmo cachorro)
  SalaPetShop      a faixa de patinhos na parede (um está fugindo), os aquários com o peixe-bravo e o buraco de quem fugiu, o guaxinim pego no flagra em cima
                   dos sacos de ração, os canos do hamster ligados na lâmpada e, grudado no teto, o gato que não quer tomar banho
  MesaoPetShop     o balcão é uma tigela de ração gigante com um osso de tampo, e o cão de guarda dorme em cima
  VivoPetShop      a roda do hamster (Roda)
  BanheiraPet      a capivara de molho; CasinhasPet, o predinho de casinhas
  Coleira, AquarioBravo, OssoOuro

Rodar: python3 avenida/art/blender/build_all.py LojaPetShop"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
import LojasNovasKit as nk  # noqa: E402
from LojasNovasKit import (BALCAO_D, GLASS, METAL, OLHO, TINTA, VIDRO, H, X, Z0, Z1, Casca, bolhas, faixa, fk, globo, malha, osso, oval, parede, passo, pata,  # noqa: E402
                           pata_gorda, pingos, rect, roda, rua, soft, volta)

LOJA = "PetShop"
rgb = lp.rgb
AGUA, AGUA2, CLARO = rgb(118, 200, 206), rgb(58, 146, 168), rgb(164, 226, 220)
BRANCO, ESPUMA = OLHO, rgb(232, 246, 255)
AMARELO, LARANJA, VERMELHO, VERMELHO2 = rgb(255, 204, 58), rgb(255, 142, 48), rgb(226, 56, 58), rgb(170, 34, 46)
LAMA, LAMA2 = rgb(112, 72, 48), rgb(150, 102, 66)
PELO, PELO2, CREME = rgb(214, 132, 62), rgb(164, 88, 42), rgb(250, 224, 178)
OURO, ROSA = rgb(255, 190, 56), rgb(250, 124, 146)


# ------------------------------------------------------------------------------------------------- os bichos da casa
def folha(k, label, cor, o):
    """Uma folha que se vê dos dois lados (nadadeira, fita). Uma face por chamada: na mesma, a segunda seria "a mesma face" e não entrava."""
    for t in (1, -1):
        k.faces(label, cor, [o[::t]])


def pato(k, s=1.0, seg=9, mascara=True, bico=True, asas=True):
    """O pato de borracha, com a base em y = 0 e de frente para +z (uns 2,4 s de altura)."""
    q = k.at((0, 0, 0), (0, 0, 0), s)
    q.ball("Pato", AMARELO, 1.0, pos=(0, .72, -.1), scale=(.98, .76, 1.22), seg=seg, rings=5)
    q.lathe("Pato", AMARELO, [(.42, 0), (.3, .35), (0, .62)], pos=(0, 1.0, -1.1), rot=(-52, 0, 0), seg=6)
    for l in (-1, 1) if asas else ():
        q.ball("Pato", AMARELO, 1.0, pos=(l * .92, .86, -.2), rot=(18, 0, l * -14), scale=(.2, .42, .66), seg=6, rings=3)
    c = Casca(q, .7, .68, .68, pos=(0, 1.74, .5))
    c.bola("Pato", AMARELO, seg, 5)
    if mascara:
        c.mascara(a=14, h=17, ate=96, n=6, no=False)
        c.olhos(g=24, a=14, r=.17, n=7, brilho=False)
    else:
        for l in (-1, 1):
            c.disco("Mascara", TINTA, l * 26, 16, .1, .13, 1.03, 6)
    if bico:
        q.ball("Bico", LARANJA, 1.0, pos=(0, 1.62, 1.2), rot=(8, 0, 0), scale=(.36, .12, .36), seg=7, rings=3)


# ------------------------------------------------------------------------------------------------- o telhado
COMP = (-7.2, 10.4)  # de onde a onde vai o corpo do salsicha
GORDO = 2.6


def lombo(u, a, folga=0.0):
    """A pele do salsicha: u ao longo dele, a em graus (0 olha a rua, 90 para cima)."""
    t = (2 * u - COMP[0] - COMP[1]) / (COMP[1] - COMP[0])
    r = GORDO * max(0.0, 1 - abs(t) ** 3.4) ** .5 + folga
    a = math.radians(a)
    return (u, max(0.0, GORDO + .1 + r * math.sin(a)), .4 + r * .96 * math.cos(a))


def telhado():
    m = nk.telhado(LOJA)
    m.spin("Rabo", (-9.5, 3.7, -.2), (0, 0, 1))
    F = rua(m)
    a0, a1 = COMP
    us = [a0 + (a1 - a0) * t for t in (.001, .04, .15, .33, .6, .82, .95, .999)]
    malha(F, "Pelo", PELO, lombo, us, passo(-50, 230, 7))
    # a lama que ele trouxe na barriga, em lombadas redondas
    alto = lambda u: -16 + 23 * abs(math.sin((u + 4.4) * math.pi / 3.4)) ** .7  # noqa: E731
    malha(F, "Lama", LAMA, lambda u, v: lombo(u, -52 + (alto(u) + 52) * v, .2), passo(-4.4, 5.8, 12), (0, .6, 1))
    for u, a, w in ((-1.6, 38, .5), (3.6, 50, .62)):
        F.faces("Lama", LAMA, [[lombo(u + w * math.cos(t), a + w * 21 * math.sin(t), .08) for t in (2 * math.pi * i / 7 for i in range(7))]])
    # as patas da frente, penduradas na beirada, e a coxa com o pé de trás
    for u, g in ((-9.2, -7), (-5.3, 5)):
        q = F.at((u, 0, 0), (0, g, 0))
        q.tube("Pelo", PELO, [(0, 1.8, 2.0), (0, 1.35, 5.2)], [1.0, .86], seg=6, caps=0)
        q.tube("Lama", LAMA, [(0, 1.4, 4.6), (0, 1.2, 7.7)], [.96, .92], seg=6, caps=0)
        for d in (-1, 0, 1):
            q.ball("Lama", LAMA, .58, pos=(d * .66, 1.05 - abs(d) * .08, 8.15 - abs(d) * .2), scale=(.92, 1.05, 1.2), seg=6, rings=3)
    F.ball("Pelo", PELO, 1.0, pos=(7.9, 2.1, 1.9), scale=(2.1, 2.0, 1.5), seg=7, rings=4)
    F.tube("Lama", LAMA, [(8.4, .72, 2.9), (5.7, .74, 3.8)], [.72, .7], seg=6, caps=1)
    # o rabo
    F.tube("Rabo", PELO, [(9.4, 3.6, -.2), (10.6, 4.9, -.2), (10.95, 6.8, -.1), (10.3, 8.7, .1)], [.72, .56, .4, .2], seg=5, caps=1)
    # o pescoço, a coleira com o osso de ouro e a cabeça, virada para quem chega da praça
    F.tube("Pelo", PELO, [(-6.2, 2.8, .8), (-7.0, 5.2, 1.5), (-7.4, 7.6, 1.9)], [2.05, 1.72, 1.55], seg=8, caps=0)
    F.torus("Coleira", VERMELHO, 1.86, .38, pos=(-6.95, 4.85, 1.42), rot=(14, 0, 12), seg=9, tseg=4)
    F.at((-7.0, 3.95, 3.5), (-16, -18, 0)).slab("Ouro", OURO, osso(2.0, .3, .43, 2), .24, mat=METAL)
    h = F.at((-7.5, 8.9, 2.1), (15, -20, -4))
    c = Casca(h, 2.3, 2.15, 2.15)
    c.bola("Pelo", PELO, 10, 6)
    h.tube("Pelo", PELO, [(0, -.75, .9), (0, -.85, 2.6), (0, -.9, 4.2)], [1.34, 1.14, .92], seg=8, caps=1)
    h.ball("Mascara", TINTA, .64, pos=(0, -.32, 5.0), scale=(1.15, .82, .8), seg=6, rings=3)
    h.tube("Pelo", PELO2, [(0, -1.75, 1.0), (0, -2.15, 2.9)], [.82, .66], seg=6, caps=1)  # o queixo caído
    h.ball("Lingua", ROSA, 1.0, pos=(.35, -2.55, 3.85), rot=(-24, 0, 10), scale=(.56, 1.25, .17), seg=6, rings=3)
    c.mascara(a=24, h=20, ate=104, n=8)
    c.olhos(g=25, a=24, r=.68, olha=(-.2, -.35), pupila=.55, n=10)
    for l in (-1, 1):  # as orelhonas
        h.ball("Orelha", PELO2, 1.0, pos=(l * 2.35, -.55, -.1), rot=(0, l * 14, l * 13), scale=(.42, 2.35, 1.12), seg=6, rings=4)
    # a espuma na cabeça e o pato
    bolhas(h, "Espuma", ESPUMA, [(0, 2.3, -.35, 1.3), (1.3, 1.95, -.1, .98), (-1.3, 1.95, -.1, 1.02), (.66, 2.15, .85, .84), (-.66, 2.1, .95, .88)], 6, 3)
    pato(h.at((0, 3.15, -.1), (-14, 8, 6)), 1.12, 6, asas=False)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a fachada
def entalado_fora(m, F, u, v):
    """O traseiro do pug entalado na portinha: as duas bochechas, o rabo de rosquinha e as solas sujas das patas esperneando para a rua."""
    q = F.at((u, v, fk.FUNDO + .16))
    q.decal("Mascara", TINTA, soft([(-1.3, -1.05), (1.3, -1.05), (1.3, 1.3), (-1.3, 1.3)], [.1, .1, 1.1, 1.1], 3), z=.13)
    fk.placa(m, "Coleira", VERMELHO, soft([(-1.62, -1.05), (1.62, -1.05), (1.62, 1.62), (-1.62, 1.62)], [.1, .1, 1.3, 1.3], 3), fk.FUNDO + .1, fk.FUNDO + .28, pos=(u, v))
    for l in (-1, 1):
        q.ball("Pug", CREME, 1.0, pos=(l * .5, .02, .3), rot=(0, 0, l * -8), scale=(.68, .92, .74), seg=8, rings=4)
        # a perna aberta, com a sola virada para quem passa: a almofada e os dedos sujos
        q.tube("Pug", CREME, [(l * .8, -.5, .4), (l * 1.3, -.42 + l * .16, .78)], [.36, .32], seg=6, caps=0)
        s = q.at((l * 1.34, -.4 + l * .18, .82), (0, l * 14, l * -16))
        s.ball("Pug", CREME, 1.0, scale=(.42, .54, .3), seg=7, rings=3)
        pata(s.at((0, -.06, 0)), "Lama", LAMA, .4, z=.32)
    pts = [(.36 * math.cos(math.radians(a)) * (1 - i * .09), .62 + .36 * math.sin(math.radians(a)) * (1 - i * .09), .82 + i * .035) for i, a in enumerate(range(-90, 330, 60))]
    q.tube("Pug", CREME, pts, [.2, .2, .19, .18, .16, .13, .09], seg=4, caps=1)


def fachada():
    m = nk.fachada(LOJA)
    F = rua(m)
    fk.parede(m, AGUA, rodape=CREME)
    w = fk.FUNDO + .16
    for s in (-1, 1):
        lado = lambda a, b, s=s: tuple(sorted((s * a, s * b)))  # noqa: E731
        # o rejunte do azulejo e a lama que respingou da rua
        for i in range(5):
            u = s * (7.2 + 2.2 * i)
            F.decal("Rejunte", AGUA2, rect(.09, 1.16, u, .62), z=w)
            F.decal("Rejunte", AGUA2, rect(.09, 1.1, u - s * 1.1, 1.8), z=w)
        a, b = lado(6.0, 17.9)
        F.decal("Rejunte", AGUA2, [(a, 1.16), (b, 1.16), (b, 1.25), (a, 1.25)], z=w)
        fk.placa(m, "Lama", LAMA, nk.lombadas(*lado(6.0, 16.3), 4, 1.5, seed=5 + s, passos=5, vale=.3), w - .02, w + .16)
        for u, v, r in ((8.6, 1.95, .2), (14.7, 2.05, .24)):
            F.decal("Lama", LAMA, oval(r, r, 6, s * u, v), z=w + .01)
        # as colunas são ossos em pé
        fk.placa(m, "Osso", CREME, [(-y, x) for x, y in osso(10.3, .42, .43, 2)], .4, 1.35, borda=.3, pos=(s * 17.15, 5.15))
    fk.vitrine(m, AMARELO, canto=1.7, passos=2, peitoril=CREME)
    fk.portal(m, CREME, base=VERMELHO)
    fk.cornija(m, CREME)
    # as patas que encostaram no vidro
    for u, v, g, r in ((8.0, 3.95, 12, .5), (9.5, 4.25, -8, .5), (-14.9, 3.9, 6, .5), (-13.6, 4.2, -12, .46)):
        pata(F.at((u, v, 0), (0, 0, g)), "Lama", LAMA, r, z=.1)
    entalado_fora(m, F, 11.6, 1.05)
    fk.toldo(m, [AMARELO, BRANCO], 11, perfil=fk.quarto(3), franja=lambda i, meia: fk.meia_lua(meia, .68, 6), nomes=("Moldura", "Rodape"))
    # o nome numa coleira: a fivela de um lado, os rebites do outro e as patinhas de ouro
    w1 = fk.PLACA_W
    fk.placa(m, "Coleira", VERMELHO, fk.contorno_placa(1.28, 3), w1 - .42, w1, borda=.1, pos=(0, fk.PLACA_V))
    P = F.at((0, fk.PLACA_V, w1))
    for v in (-1.02, 1.02):  # o pesponto
        P.faces("Osso", CREME, [[(u, v - .045, .015), (u + 1.1, v - .045, .015), (u + 1.1, v + .045, .015), (u, v + .045, .015)] for u in passo(-10.6, 10.0, 7)])
    fora, vao = soft(rect(1.7, 2.58), .4, 2), soft(rect(1.0, 1.9), .25, 2)
    fk.junta(m, "Ouro", OURO, fk.shape_moldura, fk.em((10.45, fk.PLACA_V, 0)), METAL, fora=fora, dentro=vao, w0=w1 - .06, w1=w1 + .3, borda=.2)
    P.tube("Ouro", OURO, [(9.75, 0, .2), (11.0, 0, .26)], .11, seg=5, mat=METAL)
    for u in (-11.05, -10.15):
        P.dome("Ouro", OURO, .38, .26, pos=(u, 0, -.02), rot=(90, 0, 0), seg=7, rings=1, mat=METAL)
    pata_gorda(P.at((8.65, -.05, 0), (0, 0, -14)), "Ouro2", OURO, .76, .22, 5)
    nk.nome(m, "PATA SUJA", "MUDDY PAW", "Sniglet-ExtraBold", 1.66, BRANCO, VERMELHO2, largura=16.4, pos=(-.75, 0), fundo=.3, recuo=.12, grossura=0, tol=.033, tol_borda=.09)
    # a lama que pinga das patas do salsicha, em cima do letreiro
    for u0, u1, n, seed in ((-10.5, -7.9, 2, 5), (-6.8, -4.2, 3, 8)):
        fk.placa(m, "Lama", LAMA, pingos(u0, u1, n, .66, seed=seed, y=1.3, base=.12, passos=3), w1 - .02, w1 + .14, pos=(0, fk.PLACA_V))
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a sala
CINZA, AZUL, ROXO = rgb(126, 140, 164), rgb(46, 134, 204), rgb(146, 104, 196)
RACAO = LAMA2  # a da tigela do balcão
RACAO_SALA = LAMA  # a que caiu pela sala é da cor da lama: uma cor a menos para o celular desenhar


def rodape_de_azulejo(k):
    """O azulejo creme até a altura do ombro, a faixa dos patinhos em cima dele (faixa_de_patos) e a parede de listras largas até o teto."""
    for lado, a, b in (("dir", -Z1, -Z0), ("esq", Z0, Z1), ("fundo", -X, X)):
        w = parede(k, lado)
        w.faces("Azulejo", CREME, [[(a, 0, .1), (b, 0, .1), (b, 4.5, .1), (a, 4.5, .1)]])
        w.faces("Parede", AGUA, [[(a, 5.6, .04), (b, 5.6, .04), (b, H, .04), (a, H, .04)]])
        listra = (b - a) / (2 * round((b - a) / 3.6) + 1)
        w.faces("Listra", CLARO, [[(u, 5.8, .05), (u + listra, 5.8, .05), (u + listra, H, .05), (u, H, .05)] for u in passo(a + listra, b - 2 * listra, round((b - a) / 3.6) - 1)])
        faixa(w, "Moldura", AMARELO, a, b, [(4.5, .1), (4.56, .3), (4.8, .3), (4.86, .12)])
        w.faces("Rejunte", AGUA2, [[(a, 4.86, .12), (b, 4.86, .12), (b, 5.6, .12), (a, 5.6, .12)]])
        faixa(w, "Moldura", AMARELO, a, b, [(5.6, .12), (5.62, .26), (5.8, .26), (5.86, .04)])
        n = round((b - a) / 2.15)
        du = (b - a) / n
        w.faces("Rejunte", AGUA2, [[(a, y, .115), (b, y, .115), (b, y + .08, .115), (a, y + .08, .115)] for y in (1.5, 3.0)])
        w.faces("Rejunte", AGUA2, [[(u - .04, y0, .115), (u + .04, y0, .115), (u + .04, y1, .115), (u - .04, y1, .115)]
                                   for i in range(1, n) for y0, y1 in ((.4, 1.5), (3.08, 4.5)) for u in (a + i * du,) if (i + int(y0)) % 2 == 0])


def patinho(w, u, y, s=1.0, foge=False):
    """O pato da faixa de azulejo, de lado (pintado)."""
    q = w.at((u, y, .13), (0, 0, 0), s)
    gira = (lambda o: [(-x, yy) for x, yy in o][::-1]) if foge else (lambda o: o)
    q.decal("Moldura", AMARELO, gira([(-.42, .12), (-.2, 0), (.2, 0), (.36, .14), (.32, .3), (.42, .42), (.34, .6), (.14, .6), (.06, .42), (-.1, .32), (-.46, .36)]), z=0)
    q.decal("Bico", LARANJA, gira([(.38, .4), (.58, .42), (.4, .5)]), z=.008)
    if foge:
        q.decal("Mascara", TINTA, gira([(.06, .46), (.42, .44), (.41, .53), (.06, .54)]), z=.012)
    else:
        q.decal("Mascara", TINTA, gira([(.2, .47), (.26, .47), (.26, .54), (.2, .54)]), z=.012)


def faixa_de_patos(k):
    for lado, a, n, foge, du in (("dir", -13.2, 4, 0, 3.5), ("esq", 2.6, 3, None, 3.6), ("fundo", -4.4, 3, None, 4.4)):
        w = parede(k, lado)
        for i in range(n):
            patinho(w, a + i * du + (.9 if i == foge else 0), 4.93, 1.0, foge=i == foge)


def peixe(q, cor, s=1.0, barriga=None, humor="", mascara=False, dentes=False, olha=(0, 0), g=32, r=.25, cauda=True, seg=7, aneis=4):
    """Um peixe gordo, de frente para +z: o rabo aparece de um lado."""
    c = Casca(q, .66 * s, .6 * s, .74 * s)
    c.bola("Peixe", cor, seg, aneis)
    if mascara:
        c.mascara(a=14, h=20, ate=72, n=4, no=False)
    c.olhos(g=g, a=16, r=r * s, n=8, humor=humor, palpebra=cor, olha=olha, brilho=False)
    if cauda:
        d = [(-.5 * s, 0, -.3 * s), (-1.25 * s, .55 * s, -.42 * s), (-1.08 * s, 0, -.4 * s), (-1.25 * s, -.5 * s, -.42 * s)]
        q.faces("Peixe", barriga or cor, [[d[0], d[1], d[2]], [d[0], d[2], d[3]]])
    if dentes:
        c.disco("Mascara", TINTA, 0, -24, .3 * s, .13 * s, 1.03, 6)
        for t in (-.17, 0, .17):
            x, y, z = c.p(math.degrees(t / .66), -19, 1.05)
            q.faces("Olho", OLHO, [[(x - .08 * s, y, z), (x, y - .15 * s, z + .01), (x + .08 * s, y, z)]])
    else:
        c.disco("Mascara", TINTA, 0, -26, .1 * s, .08 * s, 1.04, 5)
    return c


def aquarios(k):
    """A estante de aquários de cantos redondos. Em cima, o peixe-bravo de máscara e os dois vizinhos apavorados; embaixo, o baiacu que encheu o
    aquário inteiro e o buraco de quem fugiu."""
    p = parede(k, "esq").at((17.8, 0, 0))
    lw, lh, d = 3.75, 3.5, 2.3
    a, b = lw / 2, lh / 2
    for i in range(2):
        for j in range(2):
            q = p.at(((i - .5) * lw, .1 + lh * (j + .5), d))
            fora = [(-a, -b + .6), (-a, -b), (-a + .6, -b), (a - .6, -b), (a, -b), (a, -b + .6), (a, b - .6), (a, b), (a - .6, b), (-a + .6, b), (-a, b), (-a, b - .6)]
            vao = soft(rect(lw - .5, lh - .66, 0, .05), .85, 2)
            k0 = min(range(12), key=lambda t: math.dist(vao[t], (-a + .25, -b + 1.1)))
            vao = vao[k0:] + vao[:k0]
            q.faces("Movel", VERMELHO, [[(*fora[t], 0), (*fora[(t + 1) % 12], 0), (*vao[(t + 1) % 12], .16), (*vao[t], .16)] for t in range(12)])
            q.faces("Moldura", AMARELO, [[(*vao[t], .16), (*vao[(t + 1) % 12], .16), (vao[(t + 1) % 12][0] * .92, vao[(t + 1) % 12][1] * .92, -.16),
                                          (vao[t][0] * .92, vao[t][1] * .92, -.16)] for t in range(12)])
            q.faces("Vidro", VIDRO, [[(x * .97, y * .97, .04) for x, y in vao]], GLASS)
            q.faces("Agua", AZUL, [[(-a, -b, -1.9), (a, -b, -1.9), (a, b, -1.9), (-a, b, -1.9)]])
            q.faces("Osso", CREME, [[(-a, -b + .42, -.14), (0, -b + .56, -.14), (0, -b + .9, -1.3), (-a, -b + .7, -1.3)], [(0, -b + .56, -.14), (a, -b + .4, -.14), (a, -b + .75, -1.3), (0, -b + .9, -1.3)]])
    A = lh * 2 + .1
    p.faces("Movel", VERMELHO, [[(-lw, 0, 0), (-lw, 0, d), (-lw, A, d), (-lw, A, 0)], [(lw, 0, d), (lw, 0, 0), (lw, A, 0), (lw, A, d)]])
    tampo = soft([(-lw - .12, 0), (lw + .12, 0), (lw + .12, d + .16), (-lw - .12, d + .16)], [0, 0, .4, .4], 2)
    volta(p, "Moldura", AMARELO, tampo, [(0, A - .02), (-.06, A + .14), (0, A + .28)], abre=lambda x, z: z < .01)
    p.flat("Moldura", AMARELO, tampo, y=A + .28)
    em_ = lambda i, j, dx=0.0, dy=0.0, dz=-.75, g=0: p.at(((i - .5) * lw + dx, .1 + lh * (j + .5) + dy, d + dz), (0, g, 0))  # noqa: E731
    peixe(em_(1, 1, .15, .1, -.95, -8), ROXO, 1.55, ROSA, "bravo", True, True, seg=9, aneis=5)
    peixe(em_(0, 1, -.72, .28, -.85, 24), ROSA, .92, LARANJA, olha=(.9, .2), r=.33, cauda=False)
    peixe(em_(0, 1, -.2, -.52, -.75, 14), LARANJA, .84, AMARELO, olha=(.9, .3), r=.33, cauda=False)
    c = peixe(em_(0, 0, 0, .05, -.95), AMARELO, 2.05, None, g=30, r=.24, cauda=False, seg=9, aneis=5)
    for g, e in ((0, 60), (-50, 38), (50, 38), (-68, -8), (68, -8), (0, -62)):  # os espinhos do baiacu
        eixo = Vector(c.p(g, e, 1.0)).normalized()
        meio, t1 = Vector(c.p(g, e, .95)), eixo.cross(Vector((0, 0, 1))).normalized() * .17
        t2 = eixo.cross(t1)
        an = [meio + t1, meio + t2, meio - t1, meio - t2]
        c.k.faces("Olho", OLHO, [[tuple(an[t]), tuple(an[(t + 1) % 4]), tuple(meio + eixo * .42)] for t in range(4)])
    q = em_(1, 0, 0, .1, .02)
    rng = random.Random(3)
    q.decal("Olho", OLHO, [((.95 + .3 * rng.random() if t % 2 else .72 + .1 * rng.random()) * 1.1 * math.cos(math.pi * t / 8), (.95 + .3 * rng.random() if t % 2 else .72) * .85 * math.sin(math.pi * t / 8)) for t in range(16)], z=.04)
    q.decal("Mascara", TINTA, [(-.95, .42), (-.62, .02), (-.95, -.38), (-.5, -.2), (-.05, -.42), (.48, -.32), (.76, 0), (.48, .32), (.02, .55), (-.48, .22)], z=.06)
    # a água que vazou pelo buraco
    k.flat("Agua2", CLARO, [(14.6 - .9 * math.cos(t) * (1 + .2 * math.sin(3 * t)), 19.8 + 1.4 * math.sin(t)) for t in (2 * math.pi * i / 9 for i in range(9))], y=.1)


def guaxinim(k):
    """O ladrão da ração, pego no flagra: sentado nos sacos, de bochecha cheia (a máscara é dele mesmo)."""
    c = Casca(k, .88, .86, .78, pos=(0, .72, 0))
    c.bola("Cinza", CINZA, 8, 5)
    c.disco("Pug", CREME, 0, -6, .58, .6, 1.03, 8)
    h = k.at((0, 1.92, .1), (4, 0, 7))
    c = Casca(h, .84, .66, .68)
    c.bola("Cinza", CINZA, 10, 5)
    for l in (-1, 1):  # as bochechas cheias e as orelhas
        h.ball("Pug", CREME, .38, pos=(l * .5, -.26, .4), seg=6, rings=3)
        h.ball("Cinza", CINZA, 1.0, pos=(l * .56, .62, -.05), scale=(.27, .34, .14), seg=6, rings=2)
    c.mascara(a=10, h=22, ate=70, n=6, no=False)
    c.olhos(g=25, a=10, r=.2, n=8, olha=(.6, .1), brilho=False)
    c.disco("Mascara", TINTA, 0, -8, .12, .09, 1.12, 5)
    # os braços agarrados na ração, os pés e o rabo listrado
    for l in (-1, 1):
        k.tube("Cinza", CINZA, [(l * .72, 1.1, .2), (l * .8, .72, .72), (l * .3, .82, .98)], [.22, .2, .17], seg=4, caps=0)
        k.ball("Mascara", TINTA, 1.0, pos=(l * .5, .14, .82), rot=(-30, l * 14, 0), scale=(.24, .32, .16), seg=5, rings=2)
    k.ball("Racao", RACAO_SALA, .27, pos=(0, .88, 1.08), seg=5, rings=3)
    pts = [(.55, .3, -.2), (1.05, .2, .45), (1.2, -.2, 1.0), (1.05, -.72, 1.3)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        k.tube("Mascara" if i % 2 else "Cinza", TINTA if i % 2 else CINZA, [a, b], [.32 - .02 * i, .3 - .02 * i], seg=5, caps=1 if i == 2 else 0)


def sacos(k):
    """A pilha de ração: os sacos gordos com o osso, um rasgado, e o guaxinim em cima."""
    p = parede(k, "dir").at((-17.8, 0, 0))

    def saco(u, y, z, cor, larg=2.5, alto=1.25, fundo=2.3, g=0.0):
        q = p.at((u, y, z), (0, g, 0))
        q.ball("Saco", cor, 1.0, pos=(0, alto / 2, 0), scale=(larg / 2 * 1.02, alto / 2 * 1.04, fundo / 2), seg=9, rings=4)
        for s in (-1, 1):  # as pontas costuradas
            folha(q, "Saco", cor, [(s * larg * .47, alto * .3, .6), (s * larg * .56, alto * .16, .62), (s * larg * .56, alto * .84, -.62), (s * larg * .47, alto * .7, -.6)])
        c = Casca(q, larg / 2 * 1.02, alto / 2 * 1.08, fundo / 2, pos=(0, alto / 2, 0))
        o = osso(1.5, .13, .22, 2)
        c.k.faces("Osso", CREME, [[c.p(x / larg * 116, 8 + (yy - 0) / alto * 100, 1.05) for x, yy in o]])

    saco(-2.5, 0, 1.25, VERMELHO, g=5)
    saco(.05, 0, 1.3, AMARELO, g=-4)
    saco(2.55, 0, 1.2, ROXO, g=3)
    saco(-2.0, 1.1, 1.1, LARANJA, g=-6)
    # o saco rasgado, de boca aberta, e a ração que escorreu
    q = p.at((.45, 1.12, 1.1), (0, -6, 0))
    q.ball("Saco", AZUL, 1.0, pos=(0, .6, 0), scale=(1.25, .66, 1.12), seg=9, rings=4)
    q.decal("Mascara", TINTA, [(-.62, .62), (-.3, .36), (0, .48), (.3, .3), (.7, .56), (.42, .82), (.1, .74), (-.24, .9)], z=1.1)
    rng = random.Random(8)
    for i in range(8):
        if i < 3:
            pos = (.45 + rng.uniform(-.35, .4), 1.62 + rng.uniform(-.12, .1), 2.24)
        elif i < 5:
            pos = (.6 + rng.uniform(-.4, .4), 1.1 + rng.uniform(-.1, .1), 2.42)
        else:
            pos = (1.0 + rng.uniform(-1.3, 1.6), .14, 2.75 + rng.uniform(-.1, .22))
        p.lathe("Racao", RACAO_SALA, [(0, -.13), (.19, 0), (0, .13)], pos=pos, rot=(rng.uniform(-40, 40), 0, rng.uniform(-40, 40)), seg=5)
    guaxinim(p.at((2.6, 1.02, 1.12), (0, -10, 0)))


def prateleira(k):
    """Os xampus de bicho em cima dos sacos de ração, e a roupa de cachorro no varal (a calça tem quatro pernas)."""
    p = parede(k, "dir")
    p.at((-17.8, 7.15, .44), (90, 0, 0)).slab("Moldura", AMARELO, soft(rect(7.6, .86), .3, 1), .22, r=.06)
    for u in (-20.3, -15.3):
        p.prism("Moldura", AMARELO, [(0, 0), (.7, 0), (0, -.8)], .2, pos=(u, 7.06, .05), rot=(0, -90, 0))
    for u, cor, r, h, tampa, bico in ((-20.6, AGUA2, .44, 1.35, LARANJA, True), (-19.2, ROSA, .52, 1.0, BRANCO, False), (-17.6, ROXO, .46, 1.45, AMARELO, True), (-15.6, AMARELO, .56, 1.1, VERMELHO, False)):
        q = p.at((u, 7.26, .46))
        roda(q, "Saco", cor, [(r, 0), (r, h * .68), (r * .4, h * .84)], 6, a0=-20, a1=200)
        roda(q, "Saco", tampa, [(r * .44, h * .8), (r * .44, h), (0, h * 1.02)], 5, a0=-20, a1=200)
        roda(q, "Olho", OLHO, [(r * 1.04, h * .18), (r * 1.04, h * .5)], 6, a0=-20, a1=200)
        if bico:
            q.wire("Saco", tampa, [(0, h * .95, 0), (0, h * 1.16, .06), (0, h * 1.14, r * 1.1)], .07, seg=3)
    # o varal
    pts = [(-12.6, 9.6), (-10.2, 9.05), (-7.6, 8.85), (-5.0, 9.05), (-2.6, 9.6)]
    p.wire("Fio", TINTA, [(x, y, .42) for x, y in pts], .05, seg=3)
    roupa = lambda u, y, cor, o, g=0.0: p.at((u, y, .42), (0, 0, g)).prism("Saco", cor, o, .1)  # noqa: E731
    roupa(-11.4, 9.26, VERMELHO, [(-.55, 0), (.55, 0), (.86, -1.7), (.3, -1.5), (0, -1.75), (-.3, -1.5), (-.86, -1.7)], 8)  # a capa de herói
    calca = [(-1.05, 0), (1.05, 0), (1.1, -1.75), (.62, -1.75), (.5, -.75), (.4, -1.75), (.06, -1.75), (0, -.8), (-.06, -1.75), (-.4, -1.75), (-.5, -.75), (-.62, -1.75), (-1.1, -1.75)]
    roupa(-8.75, 8.92, AZUL, calca)
    for i, u in enumerate((-6.7, -5.95, -5.2, -4.45)):  # as quatro meias
        p.at((u, 8.96 + .05 * i, .46), (0, 0, 4)).decal("Saco", AMARELO if i % 2 else ROXO, [(-.2, 0), (-.2, -1.15), (.5, -1.2), (.55, -.95), (.2, -.75), (.2, 0)], z=0)


def hamster(q, cor=PELO, s=1.0, mascara=True, corre=True, tonto=False):
    """Um hamster de lado: o corpo ao longo de +x (para onde ele corre)."""
    q = q.at((0, 0, 0), (0, 0, 0), s)
    q.ball("Hamster", cor, 1.0, pos=(0, .52, 0), rot=(0, 0, 8), scale=(.82, .56, .56), seg=8, rings=4)
    h = q.at((.78, .82, 0), (0, 62, 0))
    c = Casca(h, .47, .45, .46)
    c.bola("Hamster", cor, 8, 5)
    c.disco("Pug", CREME, 0, -28, .3, .2, 1.03, 7)
    if mascara:
        c.mascara(a=12, h=18, ate=76, n=4, no=False)
    c.olhos(g=28, a=12, r=.15, n=7, brilho=False, olha=(0, 0) if not tonto else (.4, .5))
    c.disco("Bico", ROSA, 0, -8, .07, .05, 1.06, 5)
    for l in (-1, 1):
        h.ball("Hamster", cor, 1.0, pos=(l * .34, .42, -.05), scale=(.17, .2, .09), seg=5, rings=2)
    for x, dx in ((.42, .34), (-.42, -.3)):
        for l in (-1, 1):
            v = dx * (1 if l > 0 else -.8) if corre else dx * .3
            q.tube("Bico", ROSA, [(x, .3, l * .3), (x + v, .05, l * .32)], [.14, .12], seg=4, caps=0)


RODA = (0.0, 8.4, 25.6)
RAIO = 2.75


def gerador(k):
    """O hamster é a usina da loja: o suporte da roda, a caixa de força embaixo e o fio que leva a luz para o teto."""
    p = parede(k, "fundo")
    for s in (-1, 1):  # os dois braços que seguram o eixo
        p.tube("Moldura", AMARELO, [(s * 1.9, 5.3, .3), (0, 8.4, .55)], [.22, .22], seg=5, caps=0)
    p.cyl("Moldura", AMARELO, .6, .34, pos=(0, 8.4, .5), axis="Z", seg=8)
    hamster(p.at((-.12, 8.4 - RAIO + .16, 1.4)), PELO, 1.25)
    q = p.at((0, 2.95, .1))
    q.slab("Saco", VERMELHO, soft(rect(2.6, 2.2), .4, 1), .5, pos=(0, 0, .25), r=.12)
    q.decal("Moldura", AMARELO, [(.12, .86), (-.52, -.12), (-.06, -.12), (-.2, -.86), (.5, .2), (.04, .2), (.36, .86)], z=.51)
    q.tube("Fio", TINTA, [(-1.0, .9, .3), (-1.7, 3.6, .2), (-3.3, 7.4, .2), (-3.4, 9.0, .3)], .1, seg=3, caps=0)
    # os canos de vidro dos outros: um hamster gordo entalou
    y, n = 10.55, 7
    for s in (-1, 1):
        a, b = sorted((s * 3.7, s * 15.9))
        o = [(y + .72 * math.sin(2 * math.pi * i / n), .84 + .72 * math.cos(2 * math.pi * i / n)) for i in range(n)]
        p.faces("Vidro", VIDRO, [[(a, *o[i]), (b, *o[i]), (b, *o[(i + 1) % n]), (a, *o[(i + 1) % n])] for i in range(n)], GLASS)
        for x in (3.8, 15.8):
            roda(p.at((s * x, y, .84), (0, 0, 90)), "Moldura", AMARELO, [(.8, -.2), (.8, .2)], n)
    q = p.at((8.0, y, .84), (0, -58, 0))
    q.ball("Cinza", CINZA, 1.0, pos=(.37, 0, -.59), rot=(0, 58, 0), scale=(1.35, .66, .66), seg=8, rings=5)
    c = Casca(q, .62, .62, .66)
    c.olhos(g=26, a=12, r=.17, n=7, olha=(0, .6), brilho=False)
    c.disco("Bico", ROSA, 0, -10, .09, .06, 1.05, 5)
    for l in (-1, 1):
        c.disco("Osso", CREME, l * 12, -26, .16, .13, 1.03, 6)


def gato(k):
    """O gato laranja que não toma banho nem amarrado: grudado no teto pelas unhas, de olho arregalado para a porta. O pincel: y para longe do teto."""
    k.ball("Bico", LARANJA, 1.0, pos=(0, 1.12, -.1), scale=(.84, .72, 1.4), seg=8, rings=5)
    for z in (-.85, -.3, .25):  # as listras das costas
        k.faces("Lama", LAMA, [[(.87 * math.sin(t), 1.12 + .75 * math.cos(t), z + d) for t, d in ((a, -w), (b, -w), (b, w), (a, w))]
                                   for a, b, w in ((-.95, -.32, .07), (-.32, .32, .12), (.32, .95, .07))])
    for l in (-1, 1):
        for z, dz in ((.8, .8), (-1.0, -.72)):
            k.tube("Bico", LARANJA, [(l * .55, .95, z), (l * 1.2, .72, z + dz * .55), (l * 1.44, .16, z + dz)], [.3, .25, .36], seg=4, caps=1)
            for d in (-1, 0, 1):
                x, zz = l * 1.44 + d * .2, z + dz * 1.05 + math.copysign(.3, dz)
                k.faces("Olho", OLHO, [[(x - .06, .16, zz), (x + .06, .16, zz), (x, .02, zz + math.copysign(.3, dz))][::1 if dz > 0 else -1]])
    k.tube("Bico", LARANJA, [(0, 1.3, -1.3), (.1, 2.0, -2.0), (.05, 2.75, -2.1), (.5, 2.95, -1.75)], [.24, .34, .3, .12], seg=4, caps=1)
    h = k.at((0, 1.95, 1.3), (-40, 0, 6))
    c = Casca(h, 1.02, .86, .84)
    c.bola("Bico", LARANJA, 9, 5)
    c.olhos(g=27, a=12, r=.38, pupila=.26, n=10, brilho=False)
    for l in (-1, 1):
        h.lathe("Bico", LARANJA, [(.36, 0), (0, .72)], pos=(l * .58, .56, 0), rot=(0, 0, -l * 30), seg=4)
        h.ball("Osso", CREME, .26, pos=(l * .2, -.26, .7), scale=(1, .8, .7), seg=6, rings=3)
        for v in (-.06, .16):  # os bigodes
            o = [(l * .36, -.24, .78), (l * 1.35, -.22 + v * 2, .62), (l * 1.33, -.3 + v * 2, .62)]
            h.faces("Mascara", TINTA, [o, o[::-1]])
    c.disco("Bico", ROSA, 0, -6, .11, .08, 1.1, 5)
    c.disco("Mascara", TINTA, 0, -42, .24, .2, 1.05, 7)
    for g in (-13, 0, 13):  # o M da testa
        c.disco("Lama", LAMA, g, 60, .06, .2, 1.03, 4)


def teto(k):
    nk.forro(k, CLARO)
    for z in (6.4, 18.6):
        k.faces("Azulejo", CREME, [[(X, ya, z + za), (X, yb, z + zb), (-X, yb, z + zb), (-X, ya, z + za)] for (ya, za), (yb, zb) in
                                    zip([(H, -.6), (H - .4, -.55), (H - .55, -.4), (H - .55, .4), (H - .4, .55)], [(H - .4, -.55), (H - .55, -.4), (H - .55, .4), (H - .4, .55), (H, .6)])])
        for x in (-8.6, 8.6):  # a luminária é uma tigela de cachorro de cabeça para baixo
            globo(k, (x, H - .52, z), .68, .3, tampa=[(0, 0), (.68, -.06), (1.02, -.78), (.6, -.74)], cor_tampa=VERMELHO, seg=7)
        k.wire("Fio", TINTA, [(-8.6, H - .6, z), (8.6, H - .6, z)], .06, seg=3)
    k.wire("Fio", TINTA, [(3.4, H - .1, 26.6), (3.4, H - .1, 7.0)], .07, seg=3)
    gato(k.at((-6.2, H - .04, 11.4), (0, 150, 180)))


def rastro(k):
    """As pegadas: entram pela porta, sobem a parede da direita, andam no teto e acabam no gato."""
    def trilha(pinta, pontos, r=.44):
        for i, ((a, b), (c, d)) in enumerate(zip(pontos, pontos[1:])):
            g = math.degrees(math.atan2(c - a, d - b))
            lado = .34 if i % 2 else -.34
            n = math.hypot(c - a, d - b)
            nk.pegada(pinta.at((a + (d - b) / n * lado, 0, b - (c - a) / n * lado), (0, g, 0)), "Lama", LAMA, r)

    chao = [(.6, 1.6), (.2, 3.3), (-1.0, 4.6), (-2.7, 5.1), (-4.5, 5.1), (-6.3, 4.8), (-8.1, 4.6), (-9.9, 4.7), (-11.7, 4.7), (-13.5, 4.7), (-15.3, 4.7), (-17.0, 4.7)]
    trilha(k.at((0, .1, 0)), chao)
    w = parede(k, "dir").at((0, 0, .16), (90, 0, 0))  # a parede: x ao longo dela, z para baixo
    trilha(w, [(-4.7, -.9), (-4.7, -2.6), (-4.6, -4.3), (-4.6, -6.3), (-4.8, -8.2), (-5.1, -10.1), (-5.3, -12.0)])
    t = k.at((0, H - .07, 0), (0, 0, 180))
    trilha(t, [(16.2, 5.3), (14.4, 6.3), (12.7, 7.4), (11.0, 8.6), (9.4, 9.7), (8.0, 10.7)])


def espuma_e_poca(k):
    e, f = parede(k, "esq"), parede(k, "fundo")
    nk.espuma_de_parede(e, "Espuma", ESPUMA, [(25.75, 1.2, 1.7, .9), (24.3, 1.0, 1.25, .85), (22.9, .75, .8, .7)])
    nk.espuma_de_parede(f, "Espuma", ESPUMA, [(-5.7, .95, 1.0, .85)], 6)
    # as bolhas de sabão que ainda flutuam perto da parede
    for u, y, r in ((12.6, 9.0, .5), (4.6, 8.6, .42)):
        e.ball("Vidro", VIDRO, r, pos=(u, y, .7), seg=7, rings=3, mat=GLASS)
        e.at((u - r * .4, y + r * .4, .7 + r * .82)).decal("Olho", OLHO, oval(r * .2, r * .13, 5), z=0)


def entalado_dentro(k):
    """A outra metade do pug da fachada: a cara de máscara, as patas esticadas e a tigela que ele não alcança."""
    f = parede(k, "frente").at((-11.6, 0, 0))
    f.decal("Saco", VERMELHO, soft([(-1.6, 0), (1.6, 0), (1.6, 2.6), (-1.6, 2.6)], [.1, .1, 1.3, 1.3], 3), z=.16)
    f.decal("Mascara", TINTA, soft([(-1.25, 0), (1.25, 0), (1.25, 2.28), (-1.25, 2.28)], [.1, .1, 1.05, 1.05], 3), z=.18)
    h = f.at((0, 1.18, .2))
    c = Casca(h, 1.0, .92, .62)
    c.bola("Pug", CREME, 10, 5)
    c.mascara(a=14, h=22, ate=80, n=6, no=False)
    c.olhos(g=26, a=15, r=.29, n=8, olha=(0, -.7), folga=1.06, brilho=False)
    c.disco("Mascara", TINTA, 0, -18, .42, .3, 1.05, 8, meio=.12)
    for l in (-1, 1):
        h.ball("Mascara", TINTA, 1.0, pos=(l * .84, .66, .16), rot=(0, 0, l * -28), scale=(.26, .4, .12), seg=5, rings=3)
        f.tube("Pug", CREME, [(l * .62, .4, .2), (l * .7, .22, .68)], [.26, .24], seg=5, caps=1)
    h.ball("Bico", ROSA, 1.0, pos=(.1, -.5, .56), rot=(-20, 0, 6), scale=(.2, .38, .08), seg=5, rings=2)
    q = f.at((.2, 0, 1.9))
    roda(q, "Moldura", AMARELO, [(.95, .0), (.7, .33), (.58, .2)], 8)
    q.flat("Racao", RACAO_SALA, oval(.62, .62, 8), y=.22)


def sala():
    m = nk.dentro("Sala", LOJA)
    k = nk.Kit(m)
    nk.chao(k, AGUA2, "Rejunte")
    nk.xadrez(k, "Ladrilho", CREME, 3.4, (-X, X, Z0, Z1), y=.055, blocos=((-17.2, -14.4, 14, 21.6), (14.4, 17.2, 14, 21.6), (7, 15, 23, 27.2), (-15, -7, 23.5, 27.2)))
    rodape_de_azulejo(k)
    faixa_de_patos(k)
    nk.frente_dentro(k, AGUA, AMARELO, nomes=("Parede", "Moldura"))
    teto(k)
    aquarios(k)
    sacos(k)
    prateleira(k)
    gerador(k)
    rastro(k)
    espuma_e_poca(k)
    entalado_dentro(k)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o balcão
def pug_dormindo(k):
    """O cão de guarda, que comeu o estoque: esparramado feito massa de pão, de máscara, olho fechado e língua no balcão. Base em y = 0, de frente para +z."""
    k.ball("Pug", CREME, 1.0, pos=(0, .62, -.5), scale=(1.22, .78, .98), seg=8, rings=4)
    pts = [(.05 + i * .02, 1.42 + .27 * math.sin(math.radians(a)), -.95 + .27 * math.cos(math.radians(a))) for i, a in enumerate(range(200, -150, -70))]
    k.tube("Pug", CREME, pts, [.17, .17, .16, .14, .08], seg=4, caps=1)
    for l in (-1, 1):  # as patas da frente, abertas
        k.tube("Pug", CREME, [(l * .9, .24, .1), (l * 1.3, .2, .98)], [.3, .24], seg=5, caps=1)
    h = k.at((0, .8, .52), (4, 0, 4))
    c = Casca(h, .98, .76, .7)
    c.bola("Pug", CREME, 9, 5)
    c.mascara(a=18, h=21, ate=86, n=6, folga=1.07)
    for l in (-1, 1):  # as pálpebras fechadas, o risco dos cílios e as orelhas
        c.disco("Pug", CREME, l * 27, 19, .25, .2, 1.09, 8)
        c.fita("Mascara", TINTA, [l * 27 + d for d in (-15, -5, 5, 15)], lambda g, l=l: 11 + abs(g - l * 27) * .5, lambda g, l=l: 16 + abs(g - l * 27) * .5, 1.12)
        h.ball("Mascara", TINTA, 1.0, pos=(l * .86, .5, -.05), rot=(0, 0, l * -34), scale=(.24, .42, .15), seg=5, rings=2)
    h.ball("Mascara", TINTA, 1.0, pos=(0, -.3, .5), scale=(.56, .36, .34), seg=6, rings=4)
    k.ball("Lingua", ROSA, 1.0, pos=(.16, .1, 1.3), rot=(0, 12, 0), scale=(.2, .07, .42), seg=5, rings=2)


def mesao():
    m = nk.dentro("Mesao", LOJA)
    B = nk.Kit(m).at((0, 0, BALCAO_D), (0, 180, 0))  # x para a direita de quem compra, z para a rua
    n = 20
    borda = [(5.38 * math.copysign(abs(math.cos(t)) ** .72, math.cos(t)), 1.7 * math.copysign(abs(math.sin(t)) ** .72, math.sin(t))) for t in (2 * math.pi * i / n for i in range(n))]
    volta(B, "Tigela", VERMELHO, borda, [(.04, .3), (.26, 2.3), (.12, 2.46), (.06, 2.7), (.2, 2.84), (.42, 2.62)])
    volta(B, "Pe", AMARELO, borda, [(0, 0), (-.02, .2), (.05, .4)])
    B.flat("Racao", RACAO, [(x * .95, z * .84) for x, z in borda], y=2.68)
    rng = random.Random(6)
    for i in range(10):
        t = 2 * math.pi * (i + .3) / 10
        x, z = 4.78 * math.copysign(abs(math.cos(t)) ** .7, math.cos(t)), 1.29 * math.copysign(abs(math.sin(t)) ** .7, math.sin(t))
        B.lathe("Racao", RACAO, [(0, -.17), (.3, 0), (0, .17)], pos=(x, 2.8 + rng.uniform(-.03, .1), z), rot=(rng.uniform(-35, 35), 0, rng.uniform(-35, 35)), seg=5)
    B.at((0, 3.05, 0), (90, 0, 0)).slab("Osso", CREME, osso(10.7, 1.04, .94, 3), .3, r=.08)
    pata_gorda(B.at((0, 1.25, 1.55), (-7, 0, 0)), "Osso", CREME, 1.0, .3, 5)
    pug_dormindo(B.at((-3.55, 3.2, .1), (0, 14, 0)))
    # o pote de biscoito e a campainha
    q = B.at((4.15, 3.2, .1))
    roda(q, "Vidro", VIDRO, [(.5, 0), (.56, .5), (.42, .92)], 8, mat=GLASS)
    roda(q, "Pe", AMARELO, [(.5, .9), (.5, 1.1), (.16, 1.18), (.16, 1.34), (0, 1.38)], 8)
    for y, g in ((.16, 20), (.4, -40), (.62, 70)):
        q.at((0, y, .02), (68, g, 0)).decal("Osso", CREME, osso(.72, .1, .14, 1), z=0)
    q = B.at((2.55, 3.2, .75))
    roda(q, "Pe", AMARELO, [(.46, 0), (.46, .1), (.4, .12), (.36, .36), (0, .5)], 8)
    roda(q, "Tigela", VERMELHO, [(.12, .46), (0, .64)], 5)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a roda do hamster
def vivo():
    """A roda, na parede do fundo, com o eixo deitado em z: um hamster corre lá dentro (o da sala) e o outro, tonto, gira pregado no meio dela."""
    m = nk.dentro("Vivo", LOJA)
    m.spin("Roda", RODA, (0, 0, 1))
    k = nk.Kit(m).at(RODA, (0, 180, 0))  # +z para a porta
    n, R = 16, RAIO
    an = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    for z in (.66, -.66):  # os dois aros: a roda fica encostada na parede, então os dois olham para a porta
        for (ra, za), (rb, zb) in (((R + .2, -.12), (R + .12, .12)), ((R + .12, .12), (R - .1, .12)), ((R - .1, .12), (R - .16, -.12))):
            k.faces("Roda", AMARELO, [[(ra * an[i][0], ra * an[i][1], z + za), (ra * an[(i + 1) % n][0], ra * an[(i + 1) % n][1], z + za),
                                       (rb * an[(i + 1) % n][0], rb * an[(i + 1) % n][1], z + zb), (rb * an[i][0], rb * an[i][1], z + zb)] for i in range(n)])
    for i in range(n):  # as tabuinhas
        c, t = an[i]
        q = k.at((R * c, R * t, 0), (0, 0, math.degrees(math.atan2(t, c))))
        q.faces("Roda", LARANJA if i % 2 else AMARELO, [[(-.1, .2, .6), (-.1, -.2, .6), (-.1, -.2, -.6), (-.1, .2, -.6)][::-1], [(.1, -.2, .6), (.1, .2, .6), (.1, .2, -.6), (.1, -.2, -.6)][::-1]])
    for g in (45, 135):
        k.at((0, 0, .6), (0, 0, g)).box("Roda", AMARELO, (2 * R, .2, .14))
    k.cyl("Roda", LARANJA, 1.5, .3, axis="Z", seg=7)
    # o tonto: de braços abertos, língua de fora e um olho para cada lado
    q = k.at((0, 0, .84), k=.92)
    c = Casca(q, .92, .84, .46, pos=(0, -.12, 0))
    c.bola("Roda", PELO, 9, 5)
    c.disco("Roda", CREME, 0, -14, .55, .46, 1.03, 8)
    h = q.at((0, .52, .3))
    c = Casca(h, .56, .48, .4)
    c.bola("Roda", PELO, 9, 5)
    for l in (-1, 1):
        c.disco("Roda", OLHO, l * 24, 10, .2, .22, 1.05, 8)
        c.disco("Roda", TINTA, l * 24 + 7 * l, 10 + 12 * l, .07, .08, 1.08, 5)
        h.ball("Roda", PELO, 1.0, pos=(l * .42, .42, -.05), scale=(.18, .2, .09), seg=5, rings=2)
        for v in (.38, -.62):
            q.tube("Roda", PELO, [(l * .6, v * .6, 0), (l * 1.22, v * 1.3 + .1, 0)], [.2, .15], seg=4, caps=1)
    c.disco("Roda", TINTA, 0, -24, .14, .1, 1.05, 6)
    h.ball("Roda", ROSA, 1.0, pos=(.06, -.3, .38), rot=(0, 0, 12), scale=(.09, .2, .05), seg=5, rings=2)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os móveis
def capivara_no_banho(k):
    """A capivara de molho: a cabeça comprida e quadrada na ponta, de máscara, de olho quase fechado e com a laranja em cima. De frente para +z."""
    c = Casca(k, .84, .78, .95)
    c.bola("Capivara", PELO, 8, 4)
    k.at((0, -.2, .95), (0, 0, 22.5)).ball("Capivara", PELO, 1.0, scale=(.74, .7, .78), seg=8, rings=3)
    k.ball("Mascara", TINTA, 1.0, pos=(0, .06, 1.62), scale=(.46, .3, .16), seg=5, rings=2)
    c.mascara(a=26, h=20, ate=80, n=6)
    c.olhos(g=36, a=28, r=.24, n=8, humor="sono", palpebra=PELO2, brilho=False)
    for l in (-1, 1):
        k.ball("Capivara", PELO2, 1.0, pos=(l * .5, .74, -.25), scale=(.17, .2, .1), seg=4, rings=2)
    k.ball("Laranja", LARANJA, .46, pos=(.05, 1.12, -.05), seg=6, rings=4)
    k.faces("Folha", nk.rgb(74, 160, 84), [[(.05, 1.54, 0), (.5, 1.72, .1), (.3, 1.92, 0)], [(.05, 1.54, 0), (.3, 1.92, 0), (.5, 1.72, .1)]])


def banheira():
    m = nk.movel("BanheiraPet", LOJA)
    F = rua(m)
    roda(F, "Banheira", ROSA, [(.78, .82), (1.0, 2.5)], 8, a0=-30, a1=210, sx=3.66, sz=1.78)  # o lado da parede não aparece
    roda(F, "Ouro", OURO, [(.98, 2.5), (1.07, 2.66), (1.07, 2.9), (.95, 3.04)], 8, a0=-30, a1=210, sx=3.66, sz=1.78)  # a beirada enrolada, de banheira de madame
    roda(F, "Ouro", OURO, [(1.06, 2.84), (.95, 3.04)], 4, a0=210, a1=330, sx=3.66, sz=1.78)
    for x in (-2.35, 2.35):
        F.tube("Ouro", OURO, [(x * .9, 1.2, .76), (x * 1.08, .34, 1.14)], [.26, .38], seg=4, caps=1)  # os pés de bicho
    F.flat("Agua", CLARO, oval(3.5, 1.7, 12), y=2.97)
    for x, z, r in ((-2.5, .1, 1.02), (-1.5, .95, .62), (2.4, .1, 1.05), (1.55, 1.05, .6), (2.95, 1.0, .45)):  # a espuma: meias bolas que transbordam
        F.dome("Espuma", ESPUMA, r, r * .98, pos=(x, 2.9, z), rot=(0, 40 * x, 0), seg=8 if r > .9 else 6, rings=2)
    capivara_no_banho(F.at((-.1, 3.8, -.3), (4, 8, 0)))
    for l in (-1, 1):  # as patas na beirada
        F.tube("Capivara", PELO, [(l * 1.0 - .1, 3.16, 1.3), (l * .9 - .1, 2.68, 1.82)], [.3, .22], seg=4, caps=0)
    # o chuveiro
    F.tube("Ouro", OURO, [(3.3, 1.2, -1.78), (3.3, 6.2, -1.78), (2.75, 6.78, -1.5), (1.9, 6.6, -.9)], .17, seg=3, caps=0)
    F.at((1.72, 6.42, -.78), (-38, 0, 24)).cyl("Ouro", OURO, .5, .64, r2=.2, seg=7)
    for x, y, z in ((1.6, 5.5, -.5), (1.3, 4.8, -.5)):
        F.lathe("Agua", CLARO, [(0, -.22), (.16, -.06), (0, .32)], pos=(x, y, z), seg=3)
    return nk.pronto(m)


def pombo(k, cor=CINZA):
    """O pombo mascarado da avenida, sentado, de frente para +z."""
    k.ball("Pombo", cor, 1.0, pos=(0, .5, 0), rot=(-14, 0, 0), scale=(.52, .52, .72), seg=7, rings=3)
    c = Casca(k.at((0, 1.16, .3)), .38, .4, .38)
    c.bola("Pombo", cor, 7, 3)
    c.mascara(a=10, h=22, ate=72, n=4, no=False)
    c.olhos(g=34, a=11, r=.15, n=7, brilho=False)
    k.lathe("Bico", LARANJA, [(.12, 0), (0, .32)], pos=(0, 1.1, .64), rot=(96, 0, 0), seg=4)


def casinhas():
    """O predinho das casinhas: o emburrado, o dos olhos no escuro, o que só mostra o rabo e o pombo que invadiu; no telhado, a parabólica."""
    m = nk.movel("CasinhasPet", LOJA)
    F = rua(m)
    w, h, z1, y0 = 1.86, 2.5, .92, .3
    cores = {(0, 0): AMARELO, (1, 0): AGUA2, (0, 1): ROXO, (1, 1): LARANJA}
    for (i, j), cor in cores.items():
        x, y = (i * 2 - 1) * w, y0 + j * (h + .22)
        q = F.at((x, y, z1))
        s = 1 if i else -1
        q.faces("Parede", cor, [[(-w, 0, 0), (w, 0, 0), (w, h, 0), (-w, h, 0)], [(s * w, 0, 0), (s * w, 0, -2.6), (s * w, h, -2.6), (s * w, h, 0)][::s]])
        arco = soft([(-.95, .12), (.95, .12), (.95, 2.1), (-.95, 2.1)], [0, 0, .92, .92], 2)
        fora = soft([(-1.22, 0), (1.22, 0), (1.22, 2.36), (-1.22, 2.36)], [0, 0, 1.15, 1.15], 2)
        n = len(arco)
        q.faces("Moldura", CREME, [[(*fora[t], .05), (*fora[(t + 1) % n], .05), (*arco[(t + 1) % n], .2), (*arco[t], .2)] for t in range(n)])
        q.decal("Mascara", TINTA, arco, z=.03)
    for y, a in ((0.0, .3), (y0 + h, .22), (y0 + 2 * h + .22, .22)):  # os pisos
        o = soft(rect(4 * w + .24, 2.84, 0, -.28), [0, 0, .3, .3], 1)  # só o beiral: a frente, os lados e os lábios
        n = len(o)
        q = F.at((0, y, 0))
        for t in range(n):
            (xa, za), (xb, zb) = o[t], o[(t + 1) % n]
            if min(za, zb) < z1 - .1 and max(za, zb) < z1:
                continue
            q.faces("Moldura", CREME, [[(xa, 0, za), (xb, 0, zb), (xb, a, zb), (xa, a, za)][::-1]])
        q.faces("Moldura", CREME, [[(x, a, z) for x, z in o][::-1]])
        q.faces("Moldura", CREME, [[(x, 0, z) for x, z in o]])
    y = y0 + 2 * h + .44  # o telhado
    for s in (-1, 1):
        F.prism("Telha", VERMELHO, [(0, 1.56), (0, 1.16), (s * 3.96, -.14), (s * 3.96, .22)], 3.0, pos=(0, y, -.24))
    F.faces("Parede", CREME, [[(-3.6, y, z1 - .1), (3.6, y, z1 - .1), (0, y + 1.22, z1 - .1)]])
    pata(F.at((0, y + .42, z1 - .08)), "Telha", VERMELHO, .5, z=.02)
    q = F.at((-w, y0 + .98, z1 + .02), (4, 6, 0))
    c = Casca(q, .84, .76, .58)
    c.bola("Pug", CREME, 8, 4)
    c.olhos(g=27, a=14, r=.25, n=8, humor="bravo", palpebra=PELO, olha=(0, -.2), brilho=False)
    c.disco("Mascara", TINTA, 0, -20, .36, .24, 1.05, 7, meio=.12)
    for l in (-1, 1):
        q.ball("Mascara", TINTA, 1.0, pos=(l * .72, .52, .1), rot=(0, 0, l * -30), scale=(.2, .34, .1), seg=5, rings=2)
    q = F.at((w, y0 + 1.15, z1 + .05))
    for l in (-1, 1):
        q.decal("Aceso", rgb(255, 224, 90), oval(.24, .3, 8, l * .42, 0), z=.02)
        q.decal("Mascara", TINTA, oval(.06, .26, 5, l * .42 + .02, 0), z=.04)
    q = F.at((-w, y0 + h + .22, z1))
    q.ball("Pelo", PELO, 1.0, pos=(0, .72, .02), scale=(.78, .66, .42), seg=8, rings=3)
    q.tube("Pelo", PELO, [(0, 1.1, .3), (.12, 1.55, .5), (.42, 1.9, .5)], [.19, .14, .07], seg=4, caps=1)
    pombo(F.at((w - .1, y0 + h + .22, z1 + .02), (0, -16, 0)))
    # a parabólica
    F.tube("Moldura", CREME, [(2.3, y + .5, -.5), (2.3, y + 1.2, -.5)], .1, seg=4, caps=0)
    roda(F.at((2.3, y + 1.38, -.4), (58, 24, 0)), "Moldura", CREME, [(.74, .28), (.46, .02), (0, -.12)], 8)
    F.ball("Telha", VERMELHO, .13, pos=(2.42, y + 1.48, -.02), seg=4, rings=2)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os itens
def coleira():
    """Comum: a coleira grossa de espinho, em pé, com o osso de plaquinha pendurado no meio."""
    m = nk.item("Coleira", LOJA)
    F = rua(m).at((0, -.045, 0))
    q = F.at((0, 1.14, 0), (90, 0, 0))
    R = .94
    roda(q, "Item", VERMELHO, [(R - .04, -.4), (R + .14, -.34), (R + .14, .34), (R - .04, .4), (R - .1, 0), (R - .04, -.4)], 14)
    for i in range(8):  # os espinhos (embaixo não tem: ela fica em pé)
        t = math.radians(-37 + 254 * i / 7)
        q.at((math.cos(t) * (R + .1), 0, -math.sin(t) * (R + .1)), (0, math.degrees(t), 0)).lathe("Item", rgb(206, 214, 226), [(.21, 0), (0, .46)], rot=(0, 0, -90), seg=4, mat=METAL)
    F.torus("Item", OURO, .2, .06, pos=(0, 1.78, .3), rot=(90, 0, 0), seg=7, tseg=3, mat=METAL)
    F.at((0, 1.22, .32), (-4, 0, -12)).slab("Item", CREME, osso(1.42, .2, .28, 3), .24)
    F.at((-.62, .42, .42), (0, 0, -42)).box("Item", OURO, (.56, .5, .16), mat=METAL)
    return nk.pronto(m)


def aquario_bravo():
    """Raro: o peixe-bravo não cabe no aquário e quer sair no braço."""
    m = nk.item("AquarioBravo", LOJA)
    F = rua(m)
    roda(F, "Item", AZUL, [(0, 0), (.62, 0), (1.08, .5), (1.12, .95), (.9, 1.42)], 10)
    roda(F, "Item", CLARO, [(.88, 1.38), (1.02, 1.46), (1.0, 1.6), (.84, 1.6), (.8, 1.45)], 10)
    F.flat("Item", CLARO, oval(.86, .86, 9), y=1.47)
    F.at((-.62, .98, .84), (0, -36, 0)).decal("Item", CLARO, oval(.13, .26, 6), z=.12)
    q = F.at((0, 1.72, .12), (-8, 0, 0))
    c = Casca(q, .74, .64, .66)
    c.bola("Item", LARANJA, 10, 6)
    for l in (-1, 1):
        c.disco("Item", OLHO, l * 27, 20, .24, .26, 1.05, 8)
        c.disco("Item", TINTA, l * 24, 18, .11, .13, 1.08, 6)
        q.at(c.p(l * 27, 46, 1.06), (-30, l * 14, l * 24)).box("Item", TINTA, (.54, .16, .14))  # a sobrancelha
        folha(q, "Item", AMARELO, [(l * .66, -.1, .1), (l * 1.18, .22, .3), (l * 1.22, -.22, .34), (l * .9, -.42, .3)])
    c.disco("Item", TINTA, 0, -20, .34, .15, 1.04, 8)
    for x in (-.2, 0, .2):
        px, py, pz = c.p(math.degrees(x / .72), -14, 1.07)
        q.faces("Item", OLHO, [[(px - .09, py, pz), (px, py - .17, pz), (px + .09, py, pz)]])
    folha(q, "Item", AMARELO, [(0, .55, .2), (0, .5, -.5), (0, 1.02, -.42), (0, .92, -.05)])
    for x, y, z in ((1.0, 2.0, .4), (-1.1, 1.95, .1)):
        F.lathe("Item", CLARO, [(0, -.12), (.1, 0), (0, .18)], pos=(x, y, z), seg=4)
    return nk.pronto(m)


def osso_de_ouro():
    """Épico: o osso gordo de ouro, com o laço vermelho e as faíscas."""
    m = nk.item("OssoOuro", LOJA)
    F = rua(m)
    q = F.at((0, 1.4, 0), (0, 0, -36), .95)
    nk.osso3d(q, "Item", OURO, (0, -1.02, 0), (0, 1.02, 0), .37, .47, seg=6, rings=4, mat=METAL)
    for s in (-1, 1):  # o laço
        q.at((s * .4, .02, .44), (0, s * -14, s * 16)).ball("Item", VERMELHO, 1.0, scale=(.38, .26, .15), seg=6, rings=3)
        folha(q, "Item", VERMELHO2, [(0, 0, .46), (s * .16, -.6, .5), (s * .32, -.48, .52), (s * .46, -.6, .48)])
    roda(q, "Item", VERMELHO, [(.42, -.14), (.46, 0), (.42, .14)], 7)
    q.ball("Item", VERMELHO2, .17, pos=(0, .02, .54), seg=5, rings=3)
    nk.faisca(F, "Item", rgb(255, 244, 190), (.98, 1.1, .3), .3)
    nk.faisca(F, "Item", rgb(255, 244, 190), (-.95, 1.9, .3), .24)
    return nk.pronto(m)


def moveis():
    return [banheira(), casinhas()]


def itens():
    return [coleira(), aquario_bravo(), osso_de_ouro()]


def build():
    return [telhado(), fachada(), sala(), mesao(), vivo(), *moveis(), *itens()]


if __name__ == "__main__":
    lp.run(build)
