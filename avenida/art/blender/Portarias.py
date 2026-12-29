"""A portaria do prédio da base, uma para cada minério da Pedra em diante (Shared/LevelBook): Portaria2 a 8. Aparece uma por vez, a do minério mais
alto da pessoa, encostada no térreo do prédio (Predio2, a parede lisa de pedra).

A origem é no chão, no meio da porta, e +Z é a praça (a âncora Door). A fachada fica em z = -0,05 e o fundo entra na parede do prédio, em z = -5,65.
O que não pode mudar, porque outras coisas do jogo moram ali:
  o vão da porta      x de -2,1 a 2,1 e y até 6,75, livre (a folha é o modelo Porta, que gira para dentro pela esquerda)
  o hall              x de -2,4 a 2,3 até z = -5,2, livre: é por onde a folha passa
  os pistões          na frente da fachada, de x = -6,9 a 4: a parede ali é lisa, e abaixo de 8,5 nada sai mais de 0,3 entre x = -7,6 e 4,8
  a luz do gato       a caixinha na parede, x de -7,3 a -4,5 e y de 5,9 a 8,5, com o fio que desce em x = -7,4: a parede ali também é lisa
  a sirene            pousa no telhado em (-5,6, 10,5, -1,6): o telhado é liso em volta, e o emblema fica no meio
Rótulos: sem prefixo = chega com o minério; P2_, P3_ e P4_ = daquele passo em diante. Cor = o que o jogo pinta com a cor do terreno (o tapete e o pano da
frente). Vidro e Lampada = as lanternas (LAMPS diz onde fica a lâmpada; a do hall está em HALL).
  2 Pedra      o castelo com cara: a porta é a boca, duas janelas acesas são os olhos, as torrinhas; ganha telhado nas torres e as pedras empilhadas de máscara
  3 Ferro      a oficina: as caldeiras, o toldo de chapa curvada e o manômetro na engrenagem; ganha as chaminés, as engrenagens, e o martelo com a chave
  4 Aco        o cinema: as colunas de vidro acesas, a marquise de três lajes e o totem; ganha as asas, a crista de setas e a porta do cofre
  5 Ouro       o palácio das moedas: as colunas gordas, a marquise barriguda, o meio sol de vidro aceso; ganha os vasos, os raios e a coroa

Rodar: python3 avenida/art/blender/build_all.py Portarias"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Vector  # noqa: E402

from Muralhas import (GLASS, INK, WARM, WHITE, Obra, beam, block, circle, crown, ores, rod, shape_block, shape_disc, shape_facets, shape_gear, shape_rings,  # noqa: E402
                      shape_run, shape_star, shape_stone, shape_turn, turn)
from Predios import CREME, FOLHA, LUZ, C, arco, shape_aro  # noqa: E402

TRIS, DESENHO = 2600, 3100  # o que vai para o jogo, e como desenhado
FACE, BACK = -0.05, -5.9  # a fachada, e até onde o corpo entra na parede do prédio
WIDE, ROOF = 7.5, 10.5  # meia largura do corpo e a altura do telhado
DOOR, TOP = 2.1, 6.75  # meio vão da porta e a altura dele
LIP = -0.18  # a grossura da parede no vão: a folha gira logo atrás dela, com a dobradiça para fora do vão
FLOOR = 0.35  # Config.PlotLook.FloorTop
VIEW = (0.4, 0.28, 1.0)
PAINT = (255, 255, 255)  # o rótulo Cor
LAMPS = {}  # minério -> (x, y, z) da lâmpada da lanterna da direita (a outra é o espelho)
HALL = (0.6, 6.6, -2.9)  # a luz do hall, debaixo do teto
METAL = "Metal"
P = lp.place


def nova(n, *passos, sharp=61.0, heavy=True):
    m = Obra(f"Portaria{n}", limit=DESENHO, view=VIEW, sharp=math.radians(sharp))
    m.heavy = heavy
    for label in ("Cor", "Vidro") + passos:
        m.separate(label)
    return m


# ---------------------------------------------------------------------------
# o que é igual nas sete
# ---------------------------------------------------------------------------

def shape_quads(bm, rows):
    """Faces soltas viradas para onde se pede: rows = [(pontos, normal)]."""
    for pts, way in rows:
        f = bm.faces.new([bm.verts.new(p) for p in pts])
        f.normal_update()
        if f.normal.dot(Vector(way)) < 0:
            f.normal_flip()


def quads(m, paint, rows):
    m.add(paint[0], paint[1], shape_quads, None, paint[2], raw=True, rows=rows)


def body_of(m, paint, reveal, roof):
    """O corpo: a fachada lisa com o vão da porta, os lados, o telhado liso e o miolo do vão (a tinta de reveal), com a soleira."""
    a, h, d = WIDE, ROOF, DOOR
    quads(m, paint, [([(-a, 0, FACE), (-d, 0, FACE), (-d, TOP, FACE), (d, TOP, FACE), (d, 0, FACE), (a, 0, FACE), (a, h, FACE), (-a, h, FACE)], (0, 0, 1))]
          + [([(s * a, 0, FACE), (s * a, 0, BACK), (s * a, h, BACK), (s * a, h, FACE)], (s, 0, 0)) for s in (1, -1)])
    quads(m, roof, [([(-a, h, FACE), (a, h, FACE), (a, h, BACK), (-a, h, BACK)], (0, 1, 0))])
    quads(m, reveal, [([(s * d, 0, FACE), (s * d, 0, LIP), (s * d, TOP, LIP), (s * d, TOP, FACE)], (-s, 0, 0)) for s in (1, -1)]
          + [([(-d, TOP, FACE), (d, TOP, FACE), (d, TOP, LIP), (-d, TOP, LIP)], (0, -1, 0)), ([(-d, FLOOR, 0.28), (d, FLOOR, 0.28), (d, FLOOR, LIP), (-d, FLOOR, LIP)], (0, 1, 0)),
             ([(-d, 0, 0.28), (d, 0, 0.28), (d, FLOOR, 0.28), (-d, FLOOR, 0.28)], (0, 0, 1))])


def hall(m, glow, floor, frame, leaves, pot):
    """O hallzinho aceso: as paredes da cor da luz, o tapete, o elevador (as duas folhas e o relógio de andar em cima) e o vaso no canto."""
    x0, x1, y1, z0, z1 = -2.8, 3.9, 7.3, LIP, -5.36
    quads(m, glow, [([(x0, FLOOR, z1), (x1, FLOOR, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)), ([(x0, FLOOR, z0), (x0, FLOOR, z1), (x0, y1, z1), (x0, y1, z0)], (1, 0, 0)),
                    ([(x1, FLOOR, z0), (x1, FLOOR, z1), (x1, y1, z1), (x1, y1, z0)], (-1, 0, 0)), ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, -1, 0)),
                    ([(x0, FLOOR, z0), (-DOOR, FLOOR, z0), (-DOOR, TOP, z0), (DOOR, TOP, z0), (DOOR, FLOOR, z0), (x1, FLOOR, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1))])
    quads(m, floor, [([(x0, FLOOR, z0), (x1, FLOOR, z0), (x1, FLOOR, z1), (x0, FLOOR, z1)], (0, 1, 0))])
    up = FLOOR + 0.05
    quads(m, ("Cor", PAINT, ""), [([(-1.35, up, 0.22), (1.35, up, 0.22), (1.35, up, -5.2), (-1.35, up, -5.2)], (0, 1, 0)),
                                  ([(-1.35, FLOOR, 0.22), (1.35, FLOOR, 0.22), (1.35, up, 0.22), (-1.35, up, 0.22)], (0, 0, 1))])
    for s in (-1, 1):
        m.add(*leaves[:2], shape_stone, P((s * 0.8, 2.86, z1 + 0.02)), leaves[2], raw=True, w=1.56, h=5.0, d=0.09, bev=0.1)
        m.add(*frame[:2], shape_block, P((s * 1.76, FLOOR, z1 + 0.05)), frame[2], raw=True, w=0.34, d=0.2, prof=[(0, 0), (0, 5.4)])
    m.add(*frame[:2], shape_stone, P((0, 5.62, z1)), frame[2], raw=True, w=3.86, h=0.4, d=0.15, bev=0.05)
    dial, hand = [(0.8 * math.cos(math.pi * k / 6), 0.8 * math.sin(math.pi * k / 6)) for k in range(7)], [(-0.09, 0), (0.09, 0), (0, 0.62)]
    m.add(*leaves[:2], shape_facets, P((0, 5.84, z1)), leaves[2], raw=True, rings=[(dial, 0.0), (dial, 0.12)], back=False)
    m.add(*frame[:2], shape_facets, P((0, 5.9, z1 + 0.12), (0, 0, -38)), frame[2], raw=True, rings=[(hand, 0.0), (hand, 0.03)], back=False)
    turn(m, pot[0], pot[1], (3.15, FLOOR, -4.5), [(0.34, 0), (0.5, 0.85), (0.42, 0.95)], 6, pot[2])
    for dx, dy, r in ((0, 1.75, 0.66), (0.18, 2.5, 0.44)):
        m.blob("Folha", FOLHA, r, (3.15 + dx, FLOOR + dy, -4.5), (10, 30 * dy, 0), subdivisions=1)
    m.add("Lampada", WARM, shape_disc, P((HALL[0], y1, HALL[2]), (90, 0, 0)), raw=True, prof=[(0.7, 0), (0.55, 0.22)], seg=8)


def bulb(m, n, x, y, z, k=1.0):
    """A lâmpada da lanterna, com o meio em (x, y, z)."""
    m.add("Lampada", WARM, shape_rings, P((x, y, z)), raw=True, rings=[circle(r * k, h * k, 6) for r, h in ((0.1, -0.28), (0.22, 0.02), (0.15, 0.2), (0.0, 0.28))], bottom=True)
    LAMPS[n] = (round(x, 2), round(y, 2), round(z, 2))


def face(x, y, out=0.0, rot=(0, 0, 0)):
    """Na fachada, olhando para a praça, `out` à frente dela."""
    return P((x, y, FACE + out), rot)


def ledge(m, paint, prof, a, b):
    """Uma beirada de ponta a ponta na fachada: prof = [(para fora, y), ...] do pé de fora, por cima, até o pé de dentro."""
    m.add(paint[0], paint[1], shape_run, P(((a + b) / 2, 0, FACE)), paint[2], raw=True, prof=prof, length=b - a, ends=(True, True))


def bush(m, label, x, y, z, k=1.0, folha=FOLHA):
    """Três bolotas de folha."""
    for i, (dx, dy, dz, r) in enumerate(((0, 0.75, 0, 0.95), (0.6, 0.35, 0.2, 0.72), (LIP, 0.3, 0.05, 0.7))):
        m.blob(label, folha, r * k, (x + dx * k, y + dy * k, z + dz * k), (15, 40 * i, 0), subdivisions=1, lumps=0.05, seed=i)


# ---------------------------------------------------------------------------
# 2 pedra: o castelo com cara
# ---------------------------------------------------------------------------

def pedra():
    _, _, body, light, dark = ores()[1]
    TELHA = C("BC4040")  # o carmim das bandeiras do Predio2
    m = nova(2, "P2_Telha", "P2_Claro", "P3_Pedra", "P3_Mascara")
    body_of(m, ("Claro", light, ""), ("Escuro", dark, ""), ("Pedra", body, ""))
    hall(m, ("Janela", LUZ, ""), ("Escuro", dark, ""), ("Escuro", dark, ""), ("Pedra", body, ""), ("Escuro", dark, ""))

    def draw(s):
        # o pé da parede, o batente e as torrinhas
        ledge(m, ("Escuro", dark, ""), [(0.2, 0), (0.2, 0.55), (0.0, 0.72)], 2.6, 7.5)
        block(m, "Escuro", dark, (DOOR + 0.27, 0, FACE + 0.05), 0.5, 0.5, [(0, 0), (0, TOP + 0.05)], 0.08)
        tx, tz = 8.66, -0.6
        turn(m, "Pedra", body, (tx, 0, tz), [(1.0, 0), (1.0, 0.7), (0.9, 0.95), (0.9, 8.4), (1.45, 9.6), (1.45, 11.3)], 10)
        for k in range(5):
            a = math.radians(72 * k + 90)
            m.add("Pedra", body, shape_block, P((tx + 1.17 * math.cos(a), 11.26, tz + 1.17 * math.sin(a)), (0, 90 - math.degrees(a), 0)), raw=True, w=0.9, d=0.5, prof=[(0, 0), (0, 0.6), (-0.12, 0.78)])
        # a flâmula da cor do terreno, pendurada em cada torre
        flag = [(-0.74, 0), (-0.74, -3.2), (0, -4.2), (0.74, -3.2), (0.74, 0)]
        m.add("Cor", PAINT, lp.shape_prism, P((tx, 7.9, tz + 1.06)), outline=flag, depth=0.12, plane="XY")
        rod(m, "Escuro", dark, (tx - 0.95, 7.95, tz + 1.04), (tx + 0.95, 7.95, tz + 1.04), 0.12, 5, material="")
        # os olhos: a janela de arco acesa, a pupila de lado e a sobrancelha de pedra
        ex, ey = 2.5, 8.78
        eye = arco(2.2, 1.95, 6)
        m.add("Pedra", body, shape_aro, face(ex, ey), fora=eye(0.36), dentro=eye(0.0), fundo=-0.1, frente=0.33, chanfro=0.1)
        m.add("Janela", LUZ, lp.shape_prism, face(ex, ey, -0.02), outline=eye(0.02), depth=0.16, plane="XY")
        m.add("Escuro", dark, shape_disc, face(ex - 0.3 * s - 0.1, ey - 0.15, 0.05), raw=True, prof=[(0.58, 0), (0.52, 0.12)], seg=10, sy=1.15)
        m.add("Escuro", dark, lp.shape_box, face(ex + 0.12, 10.12, 0.4, (14, 0, 12)), size=(3.2, 0.66, 1.2), bevel=0.14)
        # as lanternas
        lx, ly, lz = 6.2, 9.3, 0.62
        turn(m, "Escuro", dark, (lx, ly - 0.58, lz), [(0.24, 0), (0.42, 0.1), (0.42, 0.2)], 6)
        turn(m, "Escuro", dark, (lx, ly + 0.36, lz), [(0.52, 0), (0.52, 0.08), (0, 0.5)], 6, bottom=True)
        beam(m, "Escuro", dark, (lx, ly - 0.48, FACE), (lx, ly - 0.48, lz), 0.22, 0.18)
        m.add("Vidro", GLASS, shape_turn, P((lx, ly - 0.38, lz)), raw=True, prof=[(0.36, 0), (0.44, 0.38), (0.36, 0.76)], seg=6, top=False)
        bulb(m, 2, lx, ly, lz)
        # passo 2: o telhado de bico das torres, com a bola
        turn(m, "P2_Telha", TELHA, (tx, 11.0, tz), [(0.95, 0), (0.95, 1.5), (1.5, 1.5), (0.84, 3.0), (0, 4.5)], 9)
        turn(m, "P2_Claro", light, (tx, 15.2, tz), [(0.16, 0), (0.34, 0.3), (0, 0.62)], 6)
    m.both(draw)
    # o nariz e o bigode de pedra, que é a verga da porta
    nose = [(-0.74, 0), (0.74, 0), (0.66, 0.5), (0.32, 2.1), (-0.32, 2.1), (-0.66, 0.5)]
    m.add("Pedra", body, shape_facets, face(0, TOP + 0.42), raw=True, rings=[(nose, 0.0), ([(u * 0.6, v * 0.86 + 0.14) for u, v in nose], 0.34)], back=False)
    for s in (1, -1):
        lip = [(0.0, 0.0), (1.4, 0.12), (2.7, -0.02), (3.35, 0.42), (2.9, 0.72), (1.6, 0.86), (0.5, 0.72), (0.0, 0.42)]
        lip = lip if s > 0 else [(-u, v) for u, v in reversed(lip)]
        c = [(u * 0.86 + 0.2 * s, v * 0.62 + 0.15) for u, v in lip]
        m.add("Escuro", dark, shape_facets, face(0, TOP), raw=True, rings=[(lip, 0.0), (lip, 0.14), (c, 0.32)], back=False)
    # do lado de lá da porta (a parede dos pistões é lisa): as pedronas da quina e a seteira acesa
    for y, w, tone in ((1.6, 1.9, body), (3.2, 1.2, dark), (4.8, 1.9, body), (6.4, 1.2, dark), (8.0, 1.9, body)):
        m.add("Pedra" if tone == body else "Escuro", tone, shape_stone, face(7.52 - w / 2, y), raw=True, w=w, h=1.45, d=0.26, bev=0.16)
    slit = arco(0.9, 3.0, 5)
    m.add("Escuro", dark, shape_aro, face(4.86, 4.5), fora=slit(0.3), dentro=slit(0.0), fundo=-0.1, frente=0.26, chanfro=0.08)
    m.add("Janela", LUZ, lp.shape_prism, face(4.86, 4.5, -0.02), outline=slit(0.02), depth=0.12, plane="XY")
    # a beirada e, no meio, o topete de forte com as duas ameias (dos lados o telhado fica liso)
    ledge(m, ("Pedra", body, ""), [(0.0, 9.95), (0.36, 10.1), (0.36, 10.5), (0.0, 10.5)], -7.55, 7.55)
    m.add("Claro", light, shape_block, P((0, 10.4, -1.8)), raw=True, w=7.6, d=5.4, prof=[(-0.1, 0), (0.1, 0.14), (0.1, 1.15), (0, 1.25)], bottom=True)
    for x in (-3.0, 0.0, 3.0):
        block(m, "Pedra", body, (x, 9.9, 0.45), 0.7, 0.9, [(-0.2, 0), (0, 0.6)], top=False, bottom=True)
    for x in (-3.05, 3.05):
        block(m, "Claro", light, (x, 11.6, 0.42), 1.4, 0.95, [(0, 0), (0, 0.7), (-0.2, 0.95)])
    # o vaso do lado da porta
    turn(m, "Escuro", dark, (6.1, 0, 1.4), [(0.6, 0), (0.85, 0.9), (1.0, 0.95), (0.96, 1.25)], 8)
    bush(m, "Folha", 6.1, 1.5, 1.4, 1.1)
    # passo 3: as pedras empilhadas, e a do meio anda mascarada
    y = 11.6
    for r, h, dx, tone, seg in ((2.3, 1.55, 0.0, dark, 9), (1.75, 1.5, 0.12, body, 9), (1.1, 1.05, -0.14, light, 8)):
        m.add("P3_Pedra", tone, shape_turn, P((dx, y, -1.6), (3, 40 * r, 4 * dx / 0.12)), raw=True, prof=[(r * 0.62, 0), (r * 0.96, h * 0.25), (r, h * 0.5), (r * 0.78, h * 0.85), (r * 0.3, h)], seg=seg)
        if tone == body:
            band = [circle(1.76 * k, yy, 12, x=dx, z=-1.6) for k, yy in ((0.98, y + 0.42), (1.05, y + 0.46), (1.05, y + 0.98), (0.96, y + 1.02))]
            m.add("P3_Mascara", INK, shape_rings, None, raw=True, rings=band, top=False)
            for v in (-1, 1):
                m.add("P3_Pedra", light, shape_disc, P((dx + 0.62 * v, y + 0.73, 0.1), (0, 20 * v, 0)), raw=True, prof=[(0.33, 0), (0.26, 0.1)], seg=8)
                m.add("P3_Mascara", INK, shape_disc, P((dx + 0.62 * v - 0.06, y + 0.7, 0.2), (0, 20 * v, 0)), raw=True, prof=[(0.15, 0), (0, 0.06)], seg=6)
        y += h * 0.9
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# 3 ferro: a oficina
# ---------------------------------------------------------------------------

def ferro():
    _, _, body, copper, dark = ores()[2]
    STEEL = C("8C919E")
    m = nova(3, "P2_Cobre", "P3_Aco", "P3_Cobre", "P4_Aco", "P4_Cabo")
    body_of(m, ("Chapa", body, ""), ("Escuro", dark, ""), ("Escuro", dark, ""))
    hall(m, ("Janela", LUZ, ""), ("Escuro", dark, ""), ("Escuro", dark, ""), ("Aco", STEEL, ""), ("Cobre", copper, METAL))

    def draw(s):
        ledge(m, ("Escuro", dark, ""), [(0.24, 0), (0.24, 0.55), (0.0, 0.72)], 2.62, 7.5)
        block(m, "Aco", STEEL, (DOOR + 0.27, 0, FACE + 0.05), 0.5, 0.5, [(0, 0), (0, TOP + 0.05)], 0.08)
        # a caldeira de cada lado, com as cintas de cobre e a tampa
        cx, cz = 8.55, 0.0
        turn(m, "Chapa", body, (cx, 0, cz), [(0.86, 0), (0.86, 0.5), (0.72, 0.75), (0.72, 8.6), (1.0, 9.0), (1.0, 11.0), (0.8, 11.3)], 9)
        for y, r in ((2.6, 0.72), (6.2, 0.72)):
            turn(m, "Cobre", copper, (cx, y, cz), [(r - 0.02, -0.34), (r + 0.16, -0.12), (r + 0.16, 0.12), (r - 0.02, 0.34)], 9, METAL, top=False)
        turn(m, "Cobre", copper, (cx, 10.6, cz), [(0.98, -0.3), (1.14, 0), (0.98, 0.3)], 9, METAL, top=False)
        # a luminária de fábrica: o braço, o chapéu de cobre e o vidro embaixo
        lx, ly, lz = 6.2, 9.2, 0.78
        m.sweep("Escuro", dark, [(lx, 9.35, FACE), (lx, 10.0, 0.2), (lx, 10.08, 0.6), (lx, 9.85, lz)], 0.1, segments=5, caps=False)
        turn(m, "Cobre", copper, (lx, 9.42, lz), [(0.56, 0), (0.5, 0.16), (0.2, 0.42), (0.16, 0.52)], 8, METAL, bottom=True)
        m.add("Vidro", GLASS, shape_turn, P((lx, ly - 0.36, lz)), raw=True, prof=[(0.2, 0), (0.42, 0.24), (0.38, 0.62)], seg=7, top=False, bottom=True)
        bulb(m, 3, lx, ly, lz, 0.9)
        # passo 2: a chaminé de cobre em cima da caldeira
        turn(m, "P2_Cobre", copper, (cx, 11.15, cz), [(1.1, 0), (1.1, 0.24), (0.62, 0.75), (0.5, 1.0), (0.46, 3.0), (0.78, 3.4), (0.78, 3.9), (0.5, 4.0)], 9, METAL, bottom=True)
        # passo 3: a engrenagem menor de cada lado, que encaixa na grande
        m.add("P3_Cobre", copper, shape_gear, P((3.42, 11.05, 0.1), (0, 0, 12 * s)), METAL, raw=True, R=1.0, r=0.0, teeth=7, depth=0.6, tooth=0.4)
        m.add("P3_Aco", STEEL, shape_disc, P((3.42, 11.05, 0.36)), raw=True, prof=[(0.5, 0), (0.5, 0.14), (0, 0.3)], seg=7)
    m.both(draw)
    # a viga da verga, rebitada
    ledge(m, ("Cobre", copper, METAL), [(0.0, 6.95), (0.3, 6.98), (0.3, 7.2), (0.12, 7.3), (0.12, 7.75), (0.3, 7.85), (0.3, 8.07), (0.0, 8.1)], -4.2, 4.3)
    for x in (-3.4, -1.7, 0.0, 1.7, 3.4):
        m.add("Escuro", dark, shape_disc, face(x, 7.52, 0.1), raw=True, prof=[(0.22, 0), (0.15, 0.14)], seg=6)
    # a janela de oficina do lado de lá, com a grade miúda, e a planta na lata
    w, h = 2.3, 4.0
    frame = lambda o=0.0: [(-w / 2 - o, -h / 2 - o), (w / 2 + o, -h / 2 - o), (w / 2 + o, h / 2 + o), (-w / 2 - o, h / 2 + o)]  # noqa: E731
    m.add("Aco", STEEL, shape_aro, face(6.1, 5.0), fora=frame(0.3), dentro=frame(), fundo=-0.1, frente=0.34, chanfro=0.1)
    m.add("Janela", LUZ, lp.shape_prism, face(6.1, 5.0, -0.02), outline=frame(0.02), depth=0.12, plane="XY")
    for gx, gy, gw, gh in ((-0.4, 0, 0.16, h), (0.4, 0, 0.16, h), (0, -0.7, w, 0.16), (0, 0.7, w, 0.16)):
        m.add("Aco", STEEL, shape_stone, face(6.1 + gx, 5.0 + gy, 0.03), raw=True, w=gw, h=gh, d=0.12, bev=0.01)
    turn(m, "Cobre", copper, (6.1, 0, 1.3), [(0.82, 0), (0.92, 0.12), (0.82, 0.3), (0.82, 1.1), (0.92, 1.28), (0.86, 1.4)], 9, METAL)
    bush(m, "Folha", 6.1, 1.55, 1.3, 1.05)
    # o toldo de chapa curvada, em gomos: três de cobre e dois da cor do terreno
    bend = [(0.0, 10.25), (1.15, 10.0), (2.2, 9.42), (2.85, 8.62), (2.62, 8.56), (2.0, 9.12), (1.05, 9.62), (0.0, 9.85)]
    for k in range(5):
        color = k % 2
        m.add(*(("Cor", PAINT) if color else ("Cobre", copper)), lp.shape_prism, P((2.06 * (k - 2), 0.07 * color, FACE)), "" if color else METAL, outline=bend, depth=2.02, plane="ZY")
    # o manômetro: a engrenagem grande com o mostrador aceso e o ponteiro no vermelho
    cy = 12.55
    m.add("Aco", STEEL, shape_gear, P((0, cy, -0.35)), raw=True, R=2.55, r=0.0, teeth=11, depth=0.9, tooth=0.46)
    m.add("Cobre", copper, shape_disc, P((0, cy, 0.1)), METAL, raw=True, prof=[(2.15, 0), (2.15, 0.35), (1.95, 0.46), (1.74, 0.3)], seg=14)
    m.add("Janela", LUZ, shape_disc, P((0, cy, 0.38)), raw=True, prof=[(1.78, 0.02), (0, 0.05)], seg=14)
    for a in (210, 170, 130, 90, 50, 10, -30):
        t = math.radians(a)
        m.add("Escuro", dark, shape_stone, P((1.42 * math.cos(t), cy + 1.42 * math.sin(t), 0.41), (0, 0, a)), raw=True, w=0.42, h=0.15, d=0.06, bev=0.01)
    m.add("Escuro", dark, shape_facets, P((0, cy, 0.46), (0, 0, -52)), raw=True, rings=[([(-0.17, -0.3), (0.17, -0.3), (0, 1.3)], 0.0), ([(-0.12, -0.24), (0.12, -0.24), (0, 1.2)], 0.08)], back=False)
    m.add("Cobre", copper, shape_disc, P((0, cy, 0.42)), METAL, raw=True, prof=[(0.34, 0), (0.3, 0.2), (0, 0.28)], seg=8)
    block(m, "Escuro", dark, (0, 10.4, -1.5), 4.4, 1.5, [(0, 0), (0, 0.7)])
    # passo 4: o martelo e a chave cruzados atrás do manômetro
    for s, kind in ((1, "martelo"), (-1, "chave")):
        at = P((0, cy, -1.05 - 0.2 * s), (0, 0, -42 * s))
        m.add("P4_Cabo", copper, shape_block, at, METAL, raw=True, w=0.56, d=0.4, prof=[(0, 1.6), (-0.04, 3.7)], ch=0.12, top=False)
        if s > 0:
            m.add("P4_Aco", STEEL, lp.shape_box, at @ P((0.1, 3.75, 0)), size=(2.5, 0.98, 0.95), bevel=0.2)
        else:
            jaw = [(0.62 * math.cos(math.radians(a)) * 1.5, 0.62 * math.sin(math.radians(a)) * 1.5) for a in range(130, 411, 40)] + [(0.34, 0.1), (-0.34, 0.1)]
            m.add("P4_Aco", STEEL, lp.shape_prism, at @ P((0, 3.75, 0)), outline=jaw, depth=0.66, plane="XY")
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# 4 aço: a marquise de cinema com o cofre
# ---------------------------------------------------------------------------

def aco():
    _, _, body, light, dark = ores()[3]
    GOLD = C("E8B23E")  # o volante do Predio4
    m = nova(4, "P2_Claro", "P3_Claro", "P4_Aro", "P4_Porta", "P4_Volante")
    body_of(m, ("Aco", body, ""), ("Claro", light, ""), ("Aco", body, ""))
    hall(m, ("Janela", LUZ, ""), ("Escuro", dark, ""), ("Escuro", dark, ""), ("Claro", light, ""), ("Claro", light, ""))

    def draw(s):
        ledge(m, ("Escuro", dark, ""), [(0.2, 0), (0.2, 0.5), (0.0, 0.72)], 2.62, 7.5)
        block(m, "Claro", light, (DOOR + 0.27, 0, FACE + 0.05), 0.5, 0.5, [(0, 0), (0, TOP + 0.05)], 0.14)
        # a coluna de vidro acesa, com os anéis claros e a cabeça redonda
        cx, cz = 8.5, 0.1
        turn(m, "Janela", LUZ, (cx, 0.8, cz), [(0.62, 0), (0.62, 9.6)], 10, top=False)
        turn(m, "Claro", light, (cx, 0, cz), [(0.84, 0), (0.84, 0.75), (0.7, 1.0)], 10)
        for y in (2.9, 4.8, 6.7, 8.6):
            turn(m, "Claro", light, (cx, y, cz), [(0.6, -0.16), (0.78, -0.1), (0.78, 0.1), (0.6, 0.16)], 10, top=False)
        turn(m, "Claro", light, (cx, 10.2, cz), [(0.7, 0), (1.05, 0.14), (1.05, 0.5), (0.8, 0.95), (0.35, 1.2)], 10, bottom=True)
        # a lanterna: um tubo de vidro entre dois discos
        lx, ly, lz = 6.25, 9.4, 0.66
        for y in (ly - 0.6, ly + 0.4):
            turn(m, "Escuro", dark, (lx, y, lz), [(0.36, 0), (0.48, 0.06), (0.48, 0.16), (0.3, 0.24)], 8, bottom=True)
        beam(m, "Escuro", dark, (lx, ly - 0.5, FACE), (lx, ly - 0.5, lz), 0.24, 0.16)
        m.add("Vidro", GLASS, shape_turn, P((lx, ly - 0.4, lz)), raw=True, prof=[(0.38, 0), (0.38, 0.84)], seg=8, top=False)
        bulb(m, 4, lx, ly, lz)
        # passo 2: as três asas de cada lado da marquise, uma em cima da outra
        for k in range(3):
            w = 2.5 - 0.62 * k
            wing = [(0.0, -0.17), (w - 0.18, -0.17), (w, 0.0), (w - 0.18, 0.17), (0.0, 0.17)]
            m.add("P2_Claro", light, lp.shape_prism, P((1.7, 11.0 + 0.78 * k, 0.25)), outline=wing, depth=1.3, plane="XY")
    m.both(draw)
    # as três vigias do lado de lá da porta
    for y in (2.6, 4.75, 6.9):
        m.add("Claro", light, shape_disc, face(6.1, y), raw=True, prof=[(0.98, 0), (0.98, 0.2), (0.86, 0.32), (0.7, 0.3), (0.68, 0.1)], seg=12)
        m.add("Janela", LUZ, shape_disc, face(6.1, y, 0.1), raw=True, prof=[(0.7, 0.01), (0, 0.12)], seg=12)
    # o friso de linhas corridas em cima da porta
    for y in (7.15, 7.6, 8.05):
        m.add("Claro", light, shape_stone, face(0, y), raw=True, w=6.6 - (y - 7.15) * 1.6, h=0.24, d=0.22, bev=0.07)
    # a marquise de cinema: três lajes de beirada redonda, a do meio da cor do terreno
    for half, front, y0, y1, paint in ((4.75, 2.45, 8.56, 9.0, ("Claro", light)), (5.0, 2.7, 9.0, 9.62, ("Cor", PAINT)), (5.25, 2.94, 9.62, 10.1, ("Claro", light))):
        plan = shell(half, front, 0.9, 10)
        r = 0.12 if paint[0] == "Claro" else 0.0
        prof = [(-r, y0), (0, y0 + r), (0, y1 - r), (-r, y1)] if r else [(0, y0), (0, y1)]
        m.add(*paint, shape_rings, None, raw=True, rings=rise(plan, prof), bottom=bool(r), top=bool(r))
    # o totem em degraus
    for w, top in ((3.4, 12.6), (2.2, 13.9), (1.0, 15.0)):
        m.add("Escuro" if w == 2.2 else "Aco", dark if w == 2.2 else body, shape_block, P((0, 10.0, -0.3)), raw=True, w=w, d=2.2 - 0.3 * w, prof=[(0, 0), (0, top - 10.2), (-0.2, top - 10.0)], ch=0.3)
    # passo 3: a crista de setas que sobe pelo totem
    for k in range(4):
        y, w = 10.6 + 1.08 * k, 1.15 - 0.12 * k
        tip = [(-w, 0), (0, 0.62), (w, 0), (w, 0.36), (0, 0.98), (-w, 0.36)]
        m.add("P3_Claro", light, lp.shape_prism, P((0, y, 0.72)), outline=tip, depth=0.5, plane="XY")
    # passo 4: a porta redonda do cofre, com o volante de ouro
    at = P((0, 13.35, 0.9))
    m.add("P4_Aro", light, shape_disc, at, METAL, raw=True, prof=[(2.35, -0.7), (2.6, -0.5), (2.6, 0.2), (2.4, 0.42), (2.0, 0.42), (1.92, 0.2)], seg=16)
    m.add("P4_Aro", light, shape_disc, at @ P((0, 0, -0.69), (0, 180, 0)), METAL, raw=True, prof=[(2.35, 0)], seg=16)
    m.add("P4_Porta", dark, shape_disc, at @ P((0, 0, 0.18)), raw=True, prof=[(1.95, 0), (1.8, 0.22), (1.2, 0.22), (1.1, 0.42), (0, 0.5)], seg=16)
    for k in range(6):
        a = math.radians(60 * k + 30)
        m.add("P4_Aro", light, shape_disc, at @ P((1.5 * math.cos(a), 1.5 * math.sin(a), 0.4)), METAL, raw=True, prof=[(0.2, 0), (0.12, 0.16)], seg=6)
    wheel = [(1.0 * math.cos(math.pi * k / 6), 1.0 * math.sin(math.pi * k / 6), 0.0) for k in range(12)]
    m.add("P4_Volante", GOLD, lp.shape_loop, at @ P((0, 0, 0.95)), points=wheel, radius=0.16, normal=(0, 0, 1), segments=5)
    for k in range(3):
        a = math.radians(60 * k + 30)
        rod(m, "P4_Volante", GOLD, tuple(at @ Vector((-1.35 * math.cos(a), -1.35 * math.sin(a), 0.95))), tuple(at @ Vector((1.35 * math.cos(a), 1.35 * math.sin(a), 0.95))), 0.12, 5, material="")
    m.add("P4_Volante", GOLD, shape_disc, at @ P((0, 0, 0.6)), raw=True, prof=[(0.3, 0), (0.42, 0.4), (0, 0.6)], seg=8)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# 5 ouro: o palácio das moedas
# ---------------------------------------------------------------------------

def shell(half, front, deep, n=10):
    """A planta da marquise: encostada na fachada atrás e barriguda na frente (deep nas pontas, front no meio). shell(o) = o contorno (x, z), o a mais."""
    def plan(o=0.0):
        pts = [((half + o) * math.cos(math.pi * k / n), deep + (front - deep + o) * math.sin(math.pi * k / n) ** 0.7) for k in range(n + 1)]
        return pts + [(-half - o, -0.6), (half + o, -0.6)]
    return plan


def rise(plan, prof):
    """Os anéis de uma planta (x, z), para o shape_rings: prof = [(folga, y), ...] de baixo para cima."""
    return [[(x, y, z) for x, z in plan(o)][::-1] for o, y in prof]


def valance(m, paint, edge, y, drop, depth=0.16):
    """O pano em gomos pendurado na beirada: edge = os pontos (x, z) dela, um gomo em cada lado."""
    for (ax, az), (bx, bz) in zip(edge, edge[1:]):
        w, g = math.hypot(bx - ax, bz - az), math.degrees(math.atan2(az - bz, bx - ax)) + 180
        lobe = [(w / 2, 0.0), (-w / 2, 0.0), (-w / 2, -drop * 0.55), (-w * 0.27, -drop), (w * 0.27, -drop), (w / 2, -drop * 0.55)]
        m.add(*paint[:2], lp.shape_prism, P(((ax + bx) / 2, y, (az + bz) / 2), (0, g, 0)), paint[2], outline=lobe, depth=depth, plane="XY")


def ouro():
    _, _, body, light, dark = ores()[4]
    m = nova(5, "P2_Creme", "P2_Folha", "P3_Raio", "P4_Coroa", "P4_Rubi")
    body_of(m, ("Ouro", body, ""), ("Creme", CREME, ""), ("Ouro", body, ""))
    hall(m, ("Janela", LUZ, ""), ("Escuro", dark, ""), ("Escuro", dark, ""), ("Claro", light, ""), ("Creme", CREME, ""))

    def draw(s):
        ledge(m, ("Escuro", dark, ""), [(0.2, 0), (0.2, 0.55), (0.0, 0.72)], 2.6, 7.5)
        block(m, "Creme", CREME, (DOOR + 0.27, 0, FACE + 0.05), 0.5, 0.5, [(0, 0), (0, TOP + 0.05)], 0.08)
        # a coluna gorda, com a moeda no lugar do capitel
        cx, cz = 8.44, 0.35
        turn(m, "Claro", light, (cx, 0, cz), [(0.78, 0), (0.78, 0.5), (0.58, 0.75), (0.56, 1.6), (0.76, 3.6), (0.54, 7.4), (0.72, 7.6), (0.72, 7.95)], 9)
        m.add("Claro", light, shape_disc, P((cx, 8.84, cz)), raw=True, prof=[(0.92, -0.6), (0.92, 0.55), (0.74, 0.64), (0.68, 0.5)], seg=11)
        m.add("Escuro", dark, shape_star, P((cx, 8.84, cz + 0.48)), raw=True, R=0.58, r=0.26, h=0.22)
        # a lanterna: um bule de vidro
        lx, ly, lz = 6.2, 9.24, 0.66
        turn(m, "Creme", CREME, (lx, ly - 0.58, lz), [(0.1, 0), (0.42, 0.14), (0.42, 0.22)], 6)
        turn(m, "Creme", CREME, (lx, ly + 0.36, lz), [(0.5, 0), (0.34, 0.24), (0, 0.44)], 6, bottom=True)
        beam(m, "Creme", CREME, (lx, ly - 0.46, FACE), (lx, ly - 0.46, lz), 0.22, 0.18)
        m.add("Vidro", GLASS, shape_turn, P((lx, ly - 0.36, lz)), raw=True, prof=[(0.34, 0), (0.48, 0.38), (0.34, 0.74)], seg=6, top=False)
        bulb(m, 5, lx, ly, lz)
        # passo 2: o vaso com a bola de folha em cima de cada coluna
        turn(m, "P2_Creme", CREME, (cx, 10.75, 0.0), [(0.5, 0), (0.42, 0.25), (0.86, 1.0), (1.0, 1.1), (0.94, 1.4)], 8)
        m.blob("P2_Folha", FOLHA, 1.2, (cx, 12.85, 0.0), (0, 20, 0), subdivisions=2, lumps=0.03, seed=2)
    m.both(draw)
    # a verga com a moeda no meio, e a cornija que corre por cima das colunas
    m.add("Creme", CREME, shape_stone, face(0, TOP + 0.33, -0.05), raw=True, w=5.3, h=0.66, d=0.36, bev=0.1)
    ledge(m, ("Claro", light, ""), [(0.0, 9.85), (0.5, 10.05), (0.5, 10.2), (0.8, 10.32), (0.8, 10.5), (0.0, 10.5)], -7.5, 7.5)
    for s in (1, -1):
        m.add("Claro", light, shape_block, P((s * 8.44, 9.7, 0.0)), raw=True, w=1.9, d=2.2, prof=[(-0.2, 0), (0, 0.3), (0, 0.75), (0.16, 0.85), (0.16, 1.05)], bottom=True)
    # as três moedas da verga, e a janela de arco do lado de lá da porta, com a jardineira
    for x in (-1.75, 0, 1.75):
        m.add("Claro", light, shape_disc, face(x, 7.86, -0.02), raw=True, prof=[(0.62, 0), (0.62, 0.24), (0.44, 0.3), (0.4, 0.2)], seg=8)
    win = arco(2.0, 4.5, 6)
    m.add("Creme", CREME, shape_aro, face(6.05, 4.6), fora=win(0.36), dentro=win(0.0), fundo=-0.1, frente=0.34, chanfro=0.14)
    m.add("Janela", LUZ, lp.shape_prism, face(6.05, 4.6, -0.02), outline=win(0.02), depth=0.14, plane="XY")
    for size, y in (((0.18, 4.4, 0.24), 4.5), ((2.0, 0.18, 0.24), 5.0)):
        m.add("Creme", CREME, lp.shape_box, face(6.05, y, 0.1), size=size)
    m.add("Creme", CREME, lp.shape_box, face(6.1, 1.75, 0.45), size=(2.5, 0.9, 1.0), bevel=0.16)
    for x, r in ((5.35, 0.5), (6.1, 0.62), (6.88, 0.5)):
        m.blob("Folha", FOLHA, r, (x, 2.35, 0.45), (10, 50 * x, 0), subdivisions=1, lumps=0.05, seed=3)
    # a marquise barriguda, com o pano da cor do terreno em gomos
    plan = shell(5.2, 2.78, 0.9, 10)
    m.add("Ouro", body, shape_rings, None, raw=True, rings=rise(plan, [(-0.5, 8.56), (-0.06, 8.72), (-0.06, 9.3), (0.14, 9.4), (0.14, 9.95), (-0.3, 10.2)]), bottom=True)
    valance(m, ("Cor", PAINT, ""), plan(0.02)[:11], 9.3, 0.74)
    # o frontão: meio sol de vidro aceso, com os raios, a borda e a moeda no meio
    cy, R = 10.5, 3.5
    fan = [(R * math.cos(math.pi * k / 10), R * math.sin(math.pi * k / 10)) for k in range(11)]
    m.add("Ouro", body, lp.shape_prism, P((0, cy, -1.2)), outline=[(x * 1.17, y * 1.17) for x, y in fan], depth=2.6, plane="XY")
    m.add("Janela", LUZ, shape_facets, P((0, cy, 0.1)), raw=True, rings=[([(x * 0.94, y * 0.94) for x, y in fan], 0.0), ([(x * 0.94, y * 0.94) for x, y in fan], 0.06)], back=False)
    m.add("Creme", CREME, shape_aro, P((0, cy, 0.1)), fora=[(x * 1.07, y * 1.07) for x, y in fan], dentro=[(x * 0.88, y * 0.88) for x, y in fan], fundo=-0.05, frente=0.45, chanfro=0.14)
    for k in range(1, 6):
        a = math.pi * k / 6
        rod(m, "Creme", CREME, (1.0 * math.cos(a), cy + 1.0 * math.sin(a), 0.24), (3.15 * math.cos(a), cy + 3.15 * math.sin(a), 0.24), 0.14, 4, material="")
    m.add("Claro", light, shape_disc, P((0, cy + 0.35, 0.2)), raw=True, prof=[(1.15, 0), (1.15, 0.4), (0.92, 0.48), (0.86, 0.34)], seg=12)
    m.add("Escuro", dark, shape_star, P((0, cy + 0.35, 0.5)), raw=True, R=0.72, r=0.32, h=0.24)
    # passo 3: os raios de ouro em volta do sol, um comprido e um curto
    for k in range(7):
        a = math.radians(30 + 20 * k)
        if k != 3:  # (o lugar da coroa)
            r, h = R * 1.17 - 0.1, 1.7 if k % 2 else 1.15
            turn(m, "P3_Raio", light, P((r * math.cos(a), cy + r * math.sin(a), -0.35), (0, 0, math.degrees(a) - 90)), [(0.26, 0), (0.46, 0.45), (0, h)], 5)
    turn(m, "P3_Raio", light, (0, cy + R * 1.17 - 0.1, -0.35), [(0.3, 0), (0.56, 0.45), (0, 1.1)], 6)
    # passo 4: a coroa no alto do frontão
    crown(m, "P4_Coroa", light, P((0, cy + R * 1.17 - 0.12, -0.7)), 1.3, 1.6, 5, (196, 44, 62))
    m.pivot()
    return m


FAZ = [pedra, ouro]


def build():
    return [f() for f in FAZ]


if __name__ == "__main__":
    lp.run(build)
