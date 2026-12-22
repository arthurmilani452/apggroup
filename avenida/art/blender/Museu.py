"""Museu do Sol: o golpe grande do Deserto (builder/museum.py). Só visual: a colisão fica nas caixas do builder/museum.py.
Desenhado no frame do prédio: a origem no chão da calçada, +Z para a rua.
  MuseuPredio   fachada, meio-sol, emblema da quina, marquise, pilares, salão. Uma malha por cor e material. As letras do nome
                (Letra) não são Neon: de dia o nome é lido; de noite a âncora (NightGlow = "Letra") acende
  MuseuReliquia a máscara do sol, igual dos dois lados, com a Pivot no centro para poder girar

Rodar: python3 avenida/art/blender/build_all.py Museu"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402

C = lambda h: lp.rgb(*(int(h[i:i + 2], 16) for i in (0, 2, 4)))  # noqa: E731
PEDRA, PEDRA2, AZUL, TURQ = C("F2E3C6"), C("DCC79F"), C("0F5B66"), C("19C9B8")
OURO, OURO2, ESCURO, LUZ = C("FFC23A"), C("DE9420"), C("12233A"), C("FFD58A")
LETRA, MADEIRA, GOIABA = C("FFF3D6"), C("A8713F"), C("E8674F")
PILARES = (-21.2, -13.6, -6.6, 6.6, 13.6, 21.2)


def arco(cu, cv, r, a0, a1, n):
    return [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cv + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + (abs(a1 - a0) < 360))]


def raio(cu, cv, ang, r0, r1, w0, w1):
    """Raio de sol: começa largo w0, abre até w1 e fecha numa ponta redonda."""
    t = math.radians(ang)
    d, p = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
    q = lambda r, w: (cu + d[0] * r + p[0] * w, cv + d[1] * r + p[1] * w)  # noqa: E731
    return [q(r0, -w0), q(r1 - w1 * 1.5, -w1), q(r1 - w1 * .45, -w1 * .62), q(r1, 0), q(r1 - w1 * .45, w1 * .62),
            q(r1 - w1 * 1.5, w1), q(r0, w0)]


def letreiro(bm, texto, tam, fundo, passos):
    """Como o shape_text da biblioteca (frente para -Z), com as curvas mais redondas: `passos` por trecho de curva."""
    c = bpy.data.curves.new("letreiro", "FONT")
    c.body, c.size, c.extrude, c.resolution_u, c.align_x, c.align_y = texto, tam, fundo / 2, passos, "CENTER", "CENTER"
    o = bpy.data.objects.new("letreiro", c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm.from_mesh(me)
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi, 4, "Y"), verts=bm.verts)


def caixa(m, nome, cor, x0, x1, y0, y1, z0, z1, bevel=0.0, seg=1, mat=""):
    m.box(nome, cor, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), bevel=bevel, segments=seg, material=mat)


def disco(m, nome, cor, r, x, y, z0, z1, n=36, bevel=.12, mat=""):
    m.slab(nome, cor, arco(0, 0, r, 0, 360, n), z1 - z0, (x, y, (z0 + z1) / 2), plane="XY", bevel=bevel, segments=2, material=mat)


# ------------------------------------------------------------------------------------------------- prédio
def fachada(m):
    # embasamento e juntas das paredes laterais (as paredes de hoje ficam: X ±22, Z -22,5 a 0,5)
    for s in (-1, 1):
        a, b = sorted((s * 21.35, s * 22.75))
        caixa(m, "Base", AZUL, a, b, .1, 2.7, -23.6, -1.1, .14)
        a, b = sorted((s * 22.4, s * 22.72))
        caixa(m, "Friso", OURO, a, b, 12.7, 13.05, -23.5, -1.0, .06, mat="Metal")
        for z in (-19.5, -14.2, -8.9, -3.6):  # contrafortes rasos: dão ritmo à lateral sem textura
            a, b = sorted((s * 22.4, s * 23.0))
            caixa(m, "Pedra", PEDRA, a, b, 2.4, 15.3, z - .8, z + .8, .14)
    # pilares: base, fuste de quinas redondas com três caneluras, capitel em dois degraus
    for x in PILARES:
        caixa(m, "Base", AZUL, x - 1.6, x + 1.6, .1, 2.8, -1.25, 1.95, .16)
        caixa(m, "Base", AZUL, x - 1.4, x + 1.4, 2.7, 3.15, -1.05, 1.75, .12)
        m.slab("Pedra", PEDRA, lp.rounded_outline([(-1.22, -1.0), (1.22, -1.0), (1.22, 1.62), (-1.22, 1.62)], .34, 3), 8.7,
               (x, 7.35, 0), plane="XZ")
        for k in (-.66, 0, .66):
            m.capsule("Friso2", PEDRA2, 7.4, .15, (x + k, 7.3, 1.6), segments=8, rings=2)
        caixa(m, "Friso", OURO, x - 1.42, x + 1.42, 11.05, 11.5, -1.12, 1.82, .12, mat="Metal")
        caixa(m, "Friso", OURO, x - 1.66, x + 1.66, 11.45, 12.1, -1.3, 2.0, .14, mat="Metal")
    # vão do vidro: soleira, verga, montantes e o batente que fecha o vão até o pilar da porta
    for s in (-1, 1):
        a, b = sorted((s * 6.9, s * 21.6))
        caixa(m, "Base", AZUL, a, b, .2, 2.5, -2.95, -1.95, .1)
        caixa(m, "Friso", OURO, a, b, 2.45, 2.7, -3.0, -1.9, .06, mat="Metal")
        caixa(m, "Escuro", ESCURO, a, b, 11.2, 12.2, -2.8, -2.0)
        for x in (7.15, 10.2, 13.6, 17.0, 21.3):
            caixa(m, "Escuro", ESCURO, s * x - .2, s * x + .2, 2.6, 11.4, -2.75, -2.05, .06)
        a, b = sorted((s * 6.75, s * 7.45))
        caixa(m, "Escuro", ESCURO, a, b, .2, 12.2, -2.9, -1.1, .08)
    # entablamento: faixa do nome, dentículos, cornija que esconde a borda do forro
    caixa(m, "Escuro", ESCURO, -22.9, 22.9, 12.05, 15.5, -1.4, 2.3, .14)
    caixa(m, "Friso", OURO, -23.1, 23.1, 11.95, 12.4, -1.5, 2.55, .12, mat="Metal")
    for i in range(37):
        x = -21.6 + i * 1.2
        caixa(m, "Pedra", PEDRA, x - .33, x + .33, 15.2, 15.72, 2.2, 2.75)
    caixa(m, "Pedra", PEDRA, -23.35, 23.35, 15.6, 16.15, -1.6, 3.14, .12)
    caixa(m, "Friso", OURO, -23.65, 23.65, 16.1, 16.75, -1.8, 3.42, .16, mat="Metal")
    m.add("Letra", LETRA, letreiro, lp.place((-.1, 13.7, 2.42), (0, 180, 0)), texto="MUSEU DO SOL", tam=3.4, fundo=.36, passos=5)
    for s in (-1, 1):  # sol pequeno de cada lado do nome
        disco(m, "Friso", OURO, .72, s * 18.6, 13.85, 2.25, 2.6, 20, .08, "Metal")
        for i in range(8):
            m.prism("Friso", OURO, raio(0, 0, i * 45, .85, 1.45, .17, .2), .24, (s * 18.6, 13.85, 2.38), plane="XY", material="Metal")
    # platibanda baixa em volta do telhado: fecha a volta do prédio para quem vê de cima (avião, telhados)
    for s in (-1, 1):
        a, b = sorted((s * 21.9, s * 23.3))
        caixa(m, "Pedra", PEDRA, a, b, 16.5, 17.5, -23.6, -1.6, .14)
    caixa(m, "Pedra", PEDRA, -23.3, 23.3, 16.5, 17.5, -24.0, -22.7, .14)


def frontao(m):
    y0, z = 17.35, -2.6
    for i, (w, h) in enumerate(((34, 1.0), (27, 1.3), (20, 1.3))):  # degraus de pedra que sobem até o sol
        y = 16.65 + (0, .95, 2.2)[i]
        caixa(m, "Pedra", PEDRA, -w / 2, w / 2, y, y + h, z - 2.75 + i * .16, z + 2.9 - i * .3, .2, 2)
    # meio-sol em três degraus, com aro turquesa e doze pinos no aro
    for r, a, b, cor, bv in ((8.7, -2.2, .4, OURO, .34), (6.7, -1.6, .95, OURO2, .24), (4.6, -1.5, 1.45, OURO, .3)):
        m.slab("Sol", cor, arco(0, 0, r, 0, 180, 30), b - a, (0, y0 + 1.6, z + (a + b) / 2), plane="XY", bevel=bv, segments=2, material="Metal")
    anel = arco(0, 0, 7.95, 4, 176, 28) + list(reversed(arco(0, 0, 7.35, 4, 176, 28)))
    m.prism("Esmalte", TURQ, anel, .5, (0, y0 + 1.6, z + .3), plane="XY")
    for i in range(9):
        an = math.radians(10 + 160 * i / 8)
        m.dome("Sol", OURO, .46, .34, (5.65 * math.cos(an), y0 + 1.6 + 5.65 * math.sin(an), z + .9), rot=(90, 0, 0), segments=10, rings=2, material="Metal")
    for i in range(9):  # nove raios: longos e curtos
        lg = i % 2 == 0
        p = raio(0, 0, 9 + 162 * i / 8, 9.35, 17.6 if lg else 13.9, 1.3, 1.75 if lg else 1.35)
        m.slab("Raio", OURO if lg else OURO2, p, 1.9, (0, y0 + 1.6, z - .85), plane="XY", bevel=.24, segments=2, material="Metal")
        if lg:
            m.prism("Esmalte", TURQ, raio(0, 0, 9 + 162 * i / 8, 10.4, 15.4, .3, .42), .22, (0, y0 + 1.6, z + .16), plane="XY")
    # costas do sol: escoras de pedra, para não parecer cenário visto do avião
    for x in (-5.2, 0, 5.2):
        m.slab("Pedra", PEDRA, [(-6.8, 16.7), (-2.4, 16.7), (-2.4, 23.0 if x else 25.4), (-3.4, 23.0 if x else 25.4)], .9, (x, 0, -2.3), plane="ZY", bevel=.1, segments=1)


def quina(m):
    """Emblema em lâmina, perpendicular à fachada, na quina de quem chega da praça. Igual dos dois lados."""
    x, y, z = -21.2, 19.6, 6.1
    caixa(m, "Base", AZUL, x - .75, x + .75, 5.7, 20.9, 1.7, 4.2, .22, 2)
    caixa(m, "Friso", OURO, x - .95, x + .95, 5.3, 6.0, 1.7, 4.45, .14, mat="Metal")
    caixa(m, "Friso", OURO, x - .95, x + .95, 12.95, 13.45, 1.7, 5.9, .14, mat="Metal")
    m.slab("Friso2", PEDRA2, [(3.9, 12.95), (5.7, 12.95), (3.9, 10.2)], .7, (x, 0, 0), plane="ZY", bevel=.08, segments=1)
    for r, e, cor, nome, mt, bv in ((3.55, 1.0, OURO, "Sol", "Metal", .24), (2.65, 1.28, TURQ, "Esmalte", "", .1), (1.8, 1.62, OURO, "Sol", "Metal", .24)):
        m.slab(nome, cor, arco(z, y, r, 0, 360, 32), 2 * e, (x, 0, 0), plane="ZY", bevel=bv, segments=2, material=mt)
    for i in range(12):
        lg = i % 2 == 0
        m.slab("Raio", OURO if lg else OURO2, raio(z, y, i * 30, 3.8, 6.7 if lg else 5.5, .62, .74 if lg else .56), 1.2, (x, 0, 0), plane="ZY", bevel=.14, segments=1, material="Metal")


def marquise(m):
    m.slab("Pedra", PEDRA, lp.rounded_outline([(-8.5, 0), (8.5, 0), (8.5, 7.9), (-8.5, 7.9)], [0, 0, 1.5, 1.5], 5), 1.15, (0, 11.2, 0), plane="XZ", bevel=.2, segments=2)
    m.slab("Friso", OURO, lp.rounded_outline([(-8.75, 0), (8.75, 0), (8.75, 8.15), (-8.75, 8.15)], [0, 0, 1.7, 1.7], 5), .4, (0, 11.42, 0), plane="XZ", bevel=.1, segments=1, material="Metal")
    m.prism("Escuro", ESCURO, lp.rounded_outline([(-7.7, 1.9), (7.7, 1.9), (7.7, 7.2), (-7.7, 7.2)], .9, 4), .2, (0, 10.6, 0), plane="XZ")
    for x in (-5.6, -2.8, 0, 2.8, 5.6):
        m.lathe("Friso", OURO, [(.56, 10.3), (.56, 10.56)], (x, 0, 5.0), segments=14, material="Metal")
        m.lathe("Luz", LUZ, [(0, 10.12), (.3, 10.18), (.42, 10.32)], (x, 0, 5.0), segments=14, material="Neon")
    for x in (-4.6, 4.6):  # mãos-francesas embaixo, encostadas nos pilares da porta: não cruzam o nome
        m.slab("Friso", OURO, [(1.7, 10.75), (4.0, 10.75), (3.2, 10.3), (1.7, 9.1)], .4, (x * 1.18, 0, 0), plane="ZY", bevel=.07, segments=1, material="Metal")


# ------------------------------------------------------------------------------------------------- salão
def salao(m):
    # parede de exposição com o aro do sol e luz indireta dos dois lados
    caixa(m, "Escuro", ESCURO, -8.2, 8.2, .25, 14.9, -22.45, -21.7, .14)
    m.torus("Friso2b", OURO2, 5.5, .3, (0, 7.6, -21.6), rot=(90, 0, 0), segments=36, tube_segments=8, material="Metal")
    m.torus("Luz", LUZ, 4.85, .1, (0, 7.6, -21.62), rot=(90, 0, 0), segments=36, tube_segments=6, material="Neon")
    for i in range(16):
        m.prism("Friso2b", OURO2, raio(0, 0, i * 22.5, 5.95, 7.3 if i % 2 == 0 else 6.7, .2, .26), .2, (0, 7.6, -21.62), plane="XY", material="Metal")
    for s in (-1, 1):
        a, b = sorted((s * 8.55, s * 9.0))
        caixa(m, "Luz", LUZ, a, b, 1.2, 14.4, -22.4, -22.1, .05, mat="Neon")
        for x in (12.6, 17.4):  # painéis das paredes do fundo
            caixa(m, "Friso2", PEDRA2, s * x - 1.9, s * x + 1.9, 3.4, 12.6, -22.45, -22.2, .1)
        caixa(m, "Base", AZUL, min(s * 9.3, s * 21.4), max(s * 9.3, s * 21.4), .25, 1.7, -22.45, -22.05, .08)
    # quatro quadros nas paredes laterais: moldura, fundo e um sol em relevo
    for s in (-1, 1):
        caixa(m, "Base", AZUL, min(s * 21.1, s * 21.5), max(s * 21.1, s * 21.5), .25, 1.7, -22.4, -3.0, .06)
        for k, z in enumerate((-15.6, -8.6)):
            caixa(m, "Friso", OURO, min(s * 21.15, s * 21.55), max(s * 21.15, s * 21.55), 4.6, 11.0, z - 2.6, z + 2.6, .12, mat="Metal")
            cor, fundo = (("Goiaba", GOIABA), ("Esmalte", TURQ))[(k + (s > 0)) % 2]
            caixa(m, cor, fundo, min(s * 21.05, s * 21.4), max(s * 21.05, s * 21.4), 5.05, 10.55, z - 2.15, z + 2.15)
            m.prism("Letra2", LETRA, arco(z, 7.0, .95, 0, 180, 14), .2, (s * 21.02, 0, 0), plane="ZY")
            for i in range(5):
                m.prism("Letra2", LETRA, raio(z, 7.0, 18 + 144 * i / 4, 1.15, 2.0, .16, .2), .2, (s * 21.02, 0, 0), plane="ZY")
    # sanca de luz no teto: ilumina o salão sem lâmpada à mostra
    for s in (-1, 1):
        caixa(m, "Escuro", ESCURO, s * 12.5 - .9, s * 12.5 + .9, 15.0, 15.47, -20.5, -4.0, .1)
        caixa(m, "Luz", LUZ, s * 12.5 - .45, s * 12.5 + .45, 14.86, 15.04, -20.0, -4.5, .04, mat="Neon")
    caixa(m, "Escuro", ESCURO, -3.4, 3.4, 14.9, 15.47, -12.4, -5.6, .2)
    m.lathe("Luz", LUZ, [(0, 14.72), (2.0, 14.76), (2.3, 14.93)], (0, 0, -9.0), segments=24, material="Neon")
    m.torus("Friso", OURO, 2.45, .16, (0, 14.9, -9.0), segments=24, tube_segments=6, material="Metal")
    # pedestal: envolve o Ponto (3,6 x 5,3 x 3,6 em Y 0,35 a 5,65), que fica invisível e dono da colisão
    m.lathe("Escuro", ESCURO, [(3.05, .25), (3.05, .75), (2.9, .85), (2.75, 1.45), (2.45, 1.75), (2.3, 2.2), (2.3, 4.3), (2.45, 4.7), (2.7, 4.95), (2.7, 5.3)], (0, 0, -9), segments=28)
    m.lathe("Friso", OURO, [(3.18, .5), (3.18, .78)], (0, 0, -9), segments=28, material="Metal")
    m.lathe("Friso", OURO, [(2.85, 5.25), (2.92, 5.35), (2.92, 5.6), (2.8, 5.72), (0, 5.72)], (0, 0, -9), segments=28, material="Metal")
    m.torus("Luz", LUZ, 2.34, .09, (0, 4.45, -9), segments=28, tube_segments=6, material="Neon")
    for i in range(10):
        an = 2 * math.pi * (i + .5) / 10
        m.capsule("Friso2b", OURO2, 1.9, .14, (2.3 * math.cos(an), 3.2, -9 + 2.3 * math.sin(an)), segments=6, rings=2, material="Metal")
    m.lathe("Friso", OURO, [(.5, 5.7), (.3, 6.0), (.2, 6.15)], (0, 0, -9), segments=14, material="Metal")  # pino que segura a relíquia
    # nove raios no piso levam ao pedestal e apontam para a porta
    for i in range(9):
        lg = i % 2 == 0
        an = 90 + (-60 + 120 * i / 8)
        m.prism("Raio" if lg else "Base", OURO2 if lg else AZUL, raio(0, 0, an, 3.6, 11.4 if abs(i - 4) < 3 else 12.6, .34, .6), .07,
                (0, .335, -9), plane="XZ", material="Metal" if lg else "")
    # história 1: a caixa de transporte aberta, com o molde vazio da relíquia
    x, z = -14.6, -17.6
    caixa(m, "Madeira", MADEIRA, x - 2.8, x + 2.8, .28, 3.1, z - 1.9, z + 1.9, .1)
    for k in (-2.3, 0, 2.3):
        caixa(m, "Madeira2", C("8A5930"), x + k - .32, x + k + .32, .2, 3.2, z - 2.02, z + 2.02, .05)
    caixa(m, "Goiaba", GOIABA, x - 2.5, x + 2.5, 3.0, 3.3, z - 1.6, z + 1.6, .1)
    m.prism("Escuro", ESCURO, arco(0, 0, .95, 0, 360, 20), .06, (x, 3.31, z), plane="XZ")
    for i in range(12):
        m.prism("Escuro", ESCURO, raio(0, 0, i * 30, .9, 1.42, .16, .16), .06, (x, 3.31, z), plane="XZ")
    m.box("Madeira", MADEIRA, (5.6, 3.8, .35), (x, 4.6, z - 2.55), rot=(-14, 0, 0), bevel=.08)
    # história 2: a placa da exposição temporária, fora do corredor de 10 studs
    x, z = 11.4, -6.4
    m.lathe("Escuro", ESCURO, [(1.0, .25), (1.0, .42), (.2, .6), (.2, 3.4)], (x, 0, z), segments=14)
    m.slab("Friso", OURO, lp.rounded_outline([(-1.9, -1.35), (1.9, -1.35), (1.9, 1.35), (-1.9, 1.35)], .3, 3), .22, (x, 4.7, z), rot=(-12, 0, 0), plane="XY", bevel=.06, segments=1, material="Metal")
    m.slab("Esmalte", TURQ, lp.rounded_outline([(-1.7, -1.15), (1.7, -1.15), (1.7, 1.15), (-1.7, 1.15)], .22, 3), .3, (x, 4.7, z + .02), rot=(-12, 0, 0), plane="XY")
    for i in range(7):
        m.prism("Letra2", LETRA, raio(0, -.45, 12 + 156 * i / 6, .62, 1.12, .1, .12), .4, (x, 4.7, z + .02), rot=(-12, 0, 0), plane="XY")
    m.prism("Letra2", LETRA, arco(0, -.45, .5, 0, 180, 14), .4, (x, 4.7, z + .02), rot=(-12, 0, 0), plane="XY")


# ------------------------------------------------------------------------------------------------- relíquia
def reliquia():
    # tudo com o mesmo rótulo (Sol): o Spin da âncora gira a máscara inteira
    m = lp.Model("MuseuReliquia", limit=4000, view=(.5, .25, 1), sharp=lp.ORGANIC_ANGLE)
    for i in range(13):
        an, lg = -30 + 240 * i / 12, i % 2 == 0
        m.slab("Sol", OURO, raio(0, 0, an, 1.05, 2.2 if lg else 1.74, .21, .25 if lg else .2), .34, (0, 0, 0), plane="XY", bevel=.05, segments=1, material="Metal")
        if lg:
            m.prism("Sol", TURQ, raio(0, 0, an, 1.42, 1.92, .07, .09), .42, (0, 0, 0), plane="XY")
    m.slab("Sol", OURO2, arco(0, 0, 1.3, 0, 360, 26), .52, plane="XY", bevel=.07, segments=1, material="Metal")
    m.prism("Sol", TURQ, arco(0, 0, 1.14, 0, 360, 26), .62, plane="XY")
    for s in (-1, 1):  # igual dos dois lados: ela gira
        k = lambda x, y, z: (x, y, s * z)  # noqa: E731
        m.sphere("Sol", OURO, 1, k(0, 0, .26), scale=(.8, .93, .42), segments=18, rings=10, material="Metal")
        m.sphere("Sol", OURO, 1, k(0, .5, .46), scale=(.6, .13, .23), segments=10, rings=4, material="Metal")
        m.sphere("Sol", OURO, 1, k(0, -.1, .64), scale=(.15, .31, .2), segments=8, rings=6, material="Metal")
        m.sphere("Sol", TURQ, 1, k(0, .68, .54), scale=(.13, .15, .1), segments=8, rings=4)
        for e in (-1, 1):
            m.sphere("Sol", ESCURO, 1, k(e * .34, .15, .6), scale=(.22, .1, .07), segments=10, rings=4)
            m.sphere("Sol", OURO, 1, k(e * .34, .25, .6), scale=(.25, .085, .12), segments=10, rings=4, material="Metal")
            m.sphere("Sol", OURO, 1, k(e * .45, -.2, .5), scale=(.2, .17, .14), segments=8, rings=5, material="Metal")
        m.sphere("Sol", OURO, 1, k(0, -.45, .57), scale=(.28, .08, .1), segments=10, rings=4, material="Metal")
        m.sphere("Sol", OURO, 1, k(0, -.58, .53), scale=(.22, .075, .1), segments=10, rings=4, material="Metal")
        m.sphere("Sol", ESCURO, 1, k(0, -.515, .6), scale=(.24, .026, .085), segments=10, rings=4)
    for e in (-1, 1):  # brincos
        m.slab("Sol", OURO, arco(0, 0, .28, 0, 360, 14), 1.0, (e * 1.02, -.36, 0), plane="XY", bevel=.05, segments=1, material="Metal")
        m.prism("Sol", TURQ, arco(0, 0, .15, 0, 360, 12), 1.08, (e * 1.02, -.36, 0), plane="XY")
    m.pivot()
    return m


def predio():
    m = lp.Model("MuseuPredio", limit=20000, view=(-.75, .45, 1), sharp=lp.SHARP_ANGLE)
    fachada(m), frontao(m), quina(m), marquise(m), salao(m)
    m.pivot()
    return m


def build():
    return [predio(), reliquia()]


if __name__ == "__main__":
    lp.run(build)
