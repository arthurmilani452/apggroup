"""
Ícones das telas: as cinco linhas do painel MINHA BASE (casa, cercado, farm, esteira e folego), o passo da esteira (tenis), os botões do canto (celular,
ajustes e opiniao), o Museu do Sol na lista de golpes (museu) e os itens da fuga (fumaca, casca_banana e skate: os próprios
modelos do mapa, do blender/Fuga.py, arredondados só na foto), as cinco lojinhas (a fachada e o marco do mapa, do
blender/Lojinhas.py), os Tesouros da base (tesouro), o Natal (presente e noel: a caixa e a cabeça do Ladrão Noel do blender/Natal.py), o carro-forte (carro_forte) e as missões do
dia (vitrine, colchao, caramelo e coxinha: o pastel gigante e o vira-lata são os do mapa) e os sete desenhinhos em cima da cabeça de quem está na rua
(mood_susto, mood_grito, mood_celular, mood_bravo, mood_suor, mood_algema e mood_pergunta, do módulo Mood). Os outros são modelos 3D próprios, renderizados no Blender (Cycles, CPU) com
fundo transparente e o contorno escuro dos outros ícones do jogo. São só imagem: não viram modelo do mapa. Saída:
avenida/art/icons/<nome>.png, 512 × 512. Os mood_ aparecem com uns 40 pixels: poucas formas e o contorno mais grosso.

  python3 avenida/art/icones_base.py            # todos
  python3 avenida/art/icones_base.py casa farm  # só esses
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "blender"))

import bpy  # noqa: E402
import bmesh  # noqa: E402  (depois do bpy)
import lowpoly as lp  # noqa: E402
import Bichinhos  # noqa: E402  (depois do bpy)
import CarroForte  # noqa: E402
import Fuga  # noqa: E402
import Itens  # noqa: E402
import Lojinhas  # noqa: E402
import Natal  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

OUT = os.path.join(HERE, "icons")
SIZE = 512
EDGE = 9  # contorno, em pixels da imagem final
MARGIN = 14  # folga entre o contorno e a borda da imagem
MOOD_EDGE = 24  # o contorno dos mood_, que aparecem pequenos
MOOD_DARK = lp.rgb(24, 20, 52)  # o escuro de dentro deles, da cor do contorno: três cores no máximo em cada um
INK = (14, 16, 39)

CREAM, WHITE = lp.rgb(255, 238, 205), lp.rgb(246, 248, 255)
RED, RED_DARK = lp.rgb(226, 26, 44), lp.rgb(190, 30, 48)
BLUE, BLUE_DARK = lp.rgb(46, 108, 235), lp.rgb(28, 72, 180)
GOLD = lp.rgb(255, 184, 14)
WOOD, WOOD_LIGHT, WOOD_DARK = lp.rgb(214, 128, 50), lp.rgb(240, 164, 78), lp.rgb(140, 74, 28)
STEEL, STEEL_DARK = lp.rgb(196, 208, 230), lp.rgb(120, 134, 164)
DARK, DARKER = lp.rgb(58, 64, 96), lp.rgb(30, 34, 56)
BILL, BILL_DARK = lp.rgb(70, 205, 96), lp.rgb(30, 150, 66)
GLOW, LIGHT, SCREEN = lp.rgb(255, 226, 110), lp.rgb(120, 255, 150), lp.rgb(70, 226, 255)
GRASS = lp.rgb(92, 204, 70)
ROSA, ROSA_ESCURO = lp.rgb(255, 84, 156), lp.rgb(206, 40, 112)
NEON, METAL = {"material": "Neon"}, {"material": "Metal"}


def casa():
    m = lp.Model("casa", limit=9999, view=(0.75, 0.42, -1.25))
    m.box("Chao", GRASS, (5.4, 0.45, 5.0), (0, 0.1, 0), bevel=0.18, segments=2)
    m.box("Parede", CREAM, (4.0, 2.6, 3.4), (0, 1.5, 0), bevel=0.1)
    # a empena (o triângulo da frente e de trás) e as duas águas grossas do telhado
    m.prism("Parede", CREAM, [(-2.0, 2.75), (2.0, 2.75), (0, 4.55)], 3.3, plane="XY")
    slope = math.degrees(math.atan2(1.95, 2.0))
    for s in (-1, 1):
        m.box("Telhado", BLUE, (3.55, 0.55, 4.4), (s * 1.28, 3.75, 0), rot=(0, 0, -s * slope), bevel=0.14, segments=2)
    m.box("Cume", BLUE_DARK, (0.6, 0.5, 4.5), (0, 5.02, 0), rot=(0, 0, 45), bevel=0.1)
    m.box("Chamine", RED, (0.85, 1.7, 0.85), (1.35, 4.75, 0.7), bevel=0.08)
    m.box("Chamine", RED_DARK, (1.1, 0.35, 1.1), (1.35, 5.6, 0.7), bevel=0.08)
    m.box("Porta", WOOD_DARK, (1.5, 2.0, 0.2), (-0.85, 1.35, -1.72), bevel=0.06)
    m.box("Porta", WOOD, (1.15, 1.8, 0.25), (-0.85, 1.25, -1.78), bevel=0.08)
    m.sphere("Macaneta", GOLD, 0.14, (-0.5, 1.2, -1.95), **METAL)
    m.box("Janela", WHITE, (1.35, 1.3, 0.2), (1.0, 1.6, -1.72), bevel=0.06)
    m.box("Janela", GLOW, (1.0, 0.95, 0.25), (1.0, 1.6, -1.76), **NEON)
    m.box("Janela", WHITE, (0.14, 1.0, 0.3), (1.0, 1.6, -1.77))
    m.box("Janela", WHITE, (1.0, 0.14, 0.3), (1.0, 1.6, -1.77))
    m.cylinder("Oculo", BLUE_DARK, 0.25, 0.5, (0, 3.45, -1.68), axis="Z", segments=12)
    m.cylinder("Oculo", GLOW, 0.3, 0.32, (0, 3.45, -1.7), axis="Z", segments=12, **NEON)
    return m


def cercado():
    m = lp.Model("cercado", limit=9999, view=(0.42, 0.28, -1.3))
    m.box("Chao", GRASS, (6.0, 0.4, 1.8), (0, 0.05, 0), bevel=0.16, segments=2)
    for y in (1.35, 3.1):
        m.box("Travessa", WOOD_DARK, (5.7, 0.55, 0.35), (0, y, 0.25), bevel=0.08)
    for k, x in enumerate((-2.1, -0.7, 0.7, 2.1)):
        m.prism("Tabua", WOOD if k % 2 else WOOD_LIGHT,
                [(x - 0.56, 0.2), (x + 0.56, 0.2), (x + 0.56, 3.75), (x, 4.6), (x - 0.56, 3.75)], 0.45, pos=(0, 0, -0.15),
                plane="XY", bevel=0.09)
    # o cadeado dourado na frente
    arc = [(0.72 * math.cos(math.radians(a)), 2.72 + 0.78 * math.sin(math.radians(a)), -0.85) for a in range(0, 181, 20)]
    m.tube("Arco", STEEL, [(0.72, 1.9, -0.85)] + arc + [(-0.72, 1.9, -0.85)], 0.2, segments=10, **METAL)
    m.box("Cadeado", GOLD, (2.2, 1.75, 0.8), (0, 1.55, -0.85), bevel=0.2, segments=2, **METAL)
    m.cylinder("Fechadura", DARKER, 0.12, 0.27, (0, 1.75, -1.27), axis="Z", segments=12)
    m.box("Fechadura", DARKER, (0.22, 0.62, 0.12), (0, 1.4, -1.27))
    return m


def farm():
    m = lp.Model("farm", limit=9999, view=(0.72, 0.4, -1.2))
    m.box("Base", DARKER, (5.2, 0.6, 3.6), (0, 0.3, 0), bevel=0.14)
    m.box("Corpo", DARK, (4.6, 2.6, 3.0), (0, 1.85, 0), bevel=0.18, segments=2)
    m.box("Friso", GOLD, (4.85, 0.4, 3.25), (0, 3.15, 0), bevel=0.1, **METAL)
    # o capô redondo com a janela de luz verde, como na máquina do jogo
    m.cylinder("Capo", DARK, 4.4, 1.45, (0, 3.3, 0), axis="X", segments=16, bevel=0.12)
    m.box("Janela", GOLD, (3.3, 1.15, 0.3), (0, 4.15, -1.05), rot=(-42, 0, 0), bevel=0.1, **METAL)
    m.box("Janela", LIGHT, (2.8, 0.7, 0.36), (0, 4.15, -1.07), rot=(-42, 0, 0), bevel=0.06, **NEON)
    # a engrenagem dourada do lado
    m.cylinder("Engrenagem", GOLD, 0.35, 0.95, (2.45, 1.95, 0), axis="X", segments=16, **METAL)
    for k in range(8):
        a = math.radians(45 * k)
        m.box("Engrenagem", GOLD, (0.35, 0.5, 0.45), (2.45, 1.95 + 1.08 * math.cos(a), 1.08 * math.sin(a)),
              rot=(math.degrees(a), 0, 0), bevel=0.05, **METAL)
    m.cylinder("Engrenagem", DARKER, 0.4, 0.4, (2.47, 1.95, 0), axis="X", segments=12)
    # a fenda e o maço de notas saindo dela para a bandeja
    m.box("Fenda", DARKER, (3.1, 0.7, 0.3), (-0.3, 2.35, -1.5), bevel=0.06)
    for k in range(3):
        m.box("Nota", BILL if k % 2 == 0 else BILL_DARK, (2.6, 0.24, 2.0), (-0.3 + 0.08 * (k - 1), 0.95 + 0.27 * k, -2.35 + 0.1 * k),
              bevel=0.05)
    m.box("Nota", BILL, (2.6, 0.2, 1.7), (-0.3, 2.0, -2.0), rot=(-22, 0, 0), bevel=0.05)
    m.box("Cinta", CREAM, (0.7, 0.26, 1.74), (-0.3, 2.0, -2.0), rot=(-22, 0, 0), bevel=0.03)
    m.box("Bandeja", GOLD, (3.3, 0.3, 2.5), (-0.3, 0.68, -2.3), bevel=0.08, **METAL)
    m.cylinder("Chamine", STEEL_DARK, 1.0, 0.36, (-1.3, 5.0, 0.4), segments=12, **METAL)
    m.cylinder("Chamine", GOLD, 0.34, 0.52, (-1.3, 5.45, 0.4), segments=12, bevel=0.06, **METAL)
    return m


def esteira():
    m = lp.Model("esteira", limit=9999, view=(-0.95, 0.55, -0.9))
    # a lona ao longo do X, o painel no +X
    m.box("Quadro", STEEL, (6.2, 0.85, 3.3), (-0.4, 0.55, 0), bevel=0.16, segments=2, **METAL)
    m.box("Lona", DARKER, (5.7, 0.25, 2.2), (-0.65, 0.98, 0), bevel=0.05)
    for k in range(4):
        m.box("Lona", DARK, (0.3, 0.06, 2.1), (-2.6 + 1.25 * k, 1.12, 0))
    for s in (-1, 1):
        m.box("Faixa", SCREEN, (5.2, 0.3, 0.12), (-0.5, 0.55, s * 1.66), **NEON)
        m.box("Coluna", STEEL, (0.55, 3.7, 0.5), (2.35, 2.5, s * 1.3), rot=(0, 0, -8), bevel=0.1, **METAL)
        m.capsule("Alca", STEEL, 1.9, 0.19, (1.4, 3.25, s * 1.42), rot=(0, 0, 90))
        m.capsule("Punho", RED, 1.0, 0.29, (0.95, 3.25, s * 1.42), rot=(0, 0, 90))
    m.box("Motor", RED, (1.5, 1.35, 2.9), (2.3, 1.35, 0), bevel=0.25, segments=2)
    m.box("Cabeca", DARK, (0.8, 1.75, 3.5), (2.35, 4.45, 0), rot=(0, 0, -16), bevel=0.2, segments=2)
    m.box("Tela", SCREEN, (0.2, 1.15, 2.7), (1.96, 4.56, 0), rot=(0, 0, -16), bevel=0.05, **NEON)
    return m


def shape_tenis(bm, secoes, passo=0.08, volta=36):
    """O corpo liso de um tênis ao longo do X: `secoes` = (x, base, topo, meia largura, quadrado), com as contas suaves entre elas; cada
    corte é um oval (quadrado 2) ou uma caixa arredondada (quadrado 4)."""
    def suave(k, t):
        a, b, c, d = (secoes[max(0, min(len(secoes) - 1, k + q))] for q in (-1, 0, 1, 2))
        return [0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t ** 3) for i in range(5)]
    cortes = []
    for k in range(len(secoes) - 1):
        n = max(2, int(abs(secoes[k + 1][0] - secoes[k][0]) / passo))
        cortes += [suave(k, q / n) for q in range(n)]
    cortes.append(list(secoes[-1]))
    aneis = []
    for x, base, topo, largura, quadrado in cortes:
        meio, alto = (base + topo) / 2, max(0.01, (topo - base) / 2)
        anel = []
        for q in range(volta):
            a = 2 * math.pi * q / volta
            cs, sn = math.cos(a), math.sin(a)
            anel.append(bm.verts.new((x, meio + alto * math.copysign(abs(sn) ** (2 / quadrado), sn), max(0.01, largura) * math.copysign(abs(cs) ** (2 / quadrado), cs))))
        aneis.append(anel)
    for a, b in zip(aneis, aneis[1:]):
        for q in range(volta):
            bm.faces.new((a[q], a[(q + 1) % volta], b[(q + 1) % volta], b[q]))
    bm.faces.new(aneis[0])
    bm.faces.new(aneis[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def tenis():
    """O passo da esteira: o tênis de corrida com o rastro de velocidade, que pula com o +10 de cada passo."""
    m = lp.Model("tenis", limit=99999, view=(0.35, 0.42, -1.25))
    # a sola gorda, que sobe na ponta; o corpo; a biqueira e o calcanhar brancos
    m.add("Sola", WHITE, lambda bm: shape_tenis(bm, [(-2.85, 0.1, 0.5, 0.35, 3), (-2.7, -0.35, 0.85, 0.95, 3.4), (-1.6, -0.5, 0.85, 1.1, 4), (0.2, -0.5, 0.8, 1.05, 4), (1.7, -0.42, 0.85, 1.2, 4), (2.7, -0.1, 1.05, 0.95, 3.4), (3.05, 0.4, 0.8, 0.35, 3)]))
    m.add("Tenis", ROSA, lambda bm: shape_tenis(bm, [(-2.7, 1.0, 1.9, 0.3, 2.4), (-2.55, 0.5, 3.0, 0.75, 2.6), (-1.9, 0.4, 3.1, 0.9, 2.8), (-1.0, 0.4, 2.9, 0.88, 2.8), (-0.2, 0.4, 2.75, 0.9, 2.6), (0.7, 0.4, 2.1, 1.0, 2.4), (1.7, 0.4, 1.62, 1.08, 2.3), (2.5, 0.4, 1.4, 0.82, 2.2), (2.85, 0.6, 1.0, 0.3, 2)]))
    m.add("Bico", WHITE, lambda bm: shape_tenis(bm, [(1.75, 0.5, 1.5, 1.05, 2.3), (1.95, 0.4, 1.68, 1.1, 2.3), (2.5, 0.4, 1.5, 0.9, 2.2), (2.95, 0.6, 1.0, 0.32, 2)]))
    m.add("Calcanhar", GOLD, lambda bm: shape_tenis(bm, [(-2.86, 1.1, 2.4, 0.3, 2.4), (-2.72, 0.7, 2.95, 0.7, 2.6), (-2.3, 0.6, 3.0, 0.9, 2.8), (-2.1, 0.7, 2.9, 0.86, 2.8)]))
    m.torus("Gola", WHITE, 0.82, 0.27, (-1.5, 3.02, 0), rot=(0, 0, -6), scale=(1.2, 1, 0.92), segments=36, tube_segments=14)
    m.sphere("Dentro", DARKER, 0.8, (-1.5, 2.98, 0), rot=(0, 0, -6), scale=(1.15, 0.2, 0.86), segments=24, rings=10)
    m.capsule("Risco", SCREEN, 4.2, 0.13, (0.1, 0.18, -1.12), rot=(0, 0, 90), segments=16, **NEON)
    # o raio do lado e os cadarços
    m.prism("Raio", GOLD, [(-1.9, 0.98), (-0.45, 1.95), (-0.6, 1.4), (1.15, 1.55), (-0.3, 0.95), (-0.15, 1.42)][::-1], 0.3, pos=(0, 0, -0.92), rot=(-4, 0, 0), plane="XY", bevel=0.05)
    for k in range(3):
        x, y = 0.02 + 0.5 * k, 2.72 - 0.35 * k
        m.tube("Cadarco", WHITE, [(x - 0.12, y - 0.55, -0.84 - 0.06 * k), (x + 0.02, y - 0.06, -0.55), (x + 0.08, y + 0.1, 0), (x + 0.02, y - 0.06, 0.55)], 0.15, segments=12)
    # o rastro
    for x, y, w in ((-4.0, 2.4, 1.5), (-4.5, 1.35, 2.2), (-4.1, 0.3, 1.5)):
        m.capsule("Rastro", SCREEN, w, 0.22, (x, y, 0), rot=(0, 0, 90), segments=16, **NEON)
    return m


def shape_heart(bm, scale, depth, steps=44, rings=7):
    """Coração estufado: o contorno encolhe para o meio enquanto sobe, dos dois lados."""
    outline = []
    for k in range(steps):
        t = 2 * math.pi * k / steps
        outline.append((16 * math.sin(t) ** 3 * scale,
                        (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * scale))
    loops = []
    for r in range(-rings, rings + 1):
        a = math.radians(84) * r / rings
        size = math.cos(a) ** 0.5
        loops.append([bm.verts.new((x * size, y * size, depth * math.sin(a))) for x, y in outline])
    for low, high in zip(loops, loops[1:]):
        for k in range(steps):
            n = (k + 1) % steps
            bm.faces.new((low[k], low[n], high[n], high[k]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])


def folego():
    m = lp.Model("folego", limit=9999, view=(0.32, 0.2, -1.25), sharp=math.radians(70))
    m.add("Coracao", RED, shape_heart, scale=0.175, depth=1.25)
    # o raio inteiro dentro do coração, com a beirada de tinta (de ponta a ponta ele parecia um coração partido)
    bolt = [(0.5, 1.2), (-0.95, -0.15), (-0.12, -0.15), (-0.5, -1.25), (0.95, 0.25), (0.12, 0.25), (0.75, 1.2)]
    edge = [(0.36, 1.45), (-1.4, -0.38), (-0.45, -0.38), (-0.98, -1.85), (1.5, 0.48), (0.5, 0.48), (1.18, 1.45)]
    m.prism("Sombra", DARKER, edge, 0.4, pos=(-0.05, 0.15, -1.25), plane="XY")
    m.prism("Raio", GOLD, bolt, 0.5, pos=(-0.05, 0.15, -1.45), plane="XY", bevel=0.07)
    # o brilho no canto
    m.capsule("Brilho", WHITE, 0.85, 0.17, (-1.75, 1.3, -0.95), rot=(0, 0, -40))
    m.sphere("Brilho", WHITE, 0.17, (-2.15, 0.55, -0.9))
    return m


def celular():
    m = lp.Model("celular", limit=9999, view=(0.5, 0.22, -1.25), sharp=math.radians(45))
    # o aparelho de frente (-Z), um pouco deitado para trás; a tela mostra a avenida e o marco da rota
    m.slab("Corpo", DARKER, lp.rounded_outline([(-1.75, -3.2), (1.75, -3.2), (1.75, 3.2), (-1.75, 3.2)], 0.55, steps=5), 0.75,
           plane="XY", bevel=0.14)
    m.slab("Tela", BLUE, lp.rounded_outline([(-1.45, -2.75), (1.45, -2.75), (1.45, 2.75), (-1.45, 2.75)], 0.32, steps=4), 0.12,
           pos=(0, 0, -0.4), plane="XY")
    m.prism("Mapa", GRASS, [(-1.45, -2.45), (0.05, -2.75), (-0.55, 0.4), (-1.45, 0.9)], 0.05, pos=(0, 0, -0.47), plane="XY")
    m.prism("Mapa", GRASS, [(0.95, -2.7), (1.45, -2.45), (1.45, 2.4), (0.6, 2.7), (0.2, 0.7)], 0.05, pos=(0, 0, -0.47), plane="XY")
    m.prism("Rua", WHITE, [(0.18, -2.7), (0.72, -2.7), (0.02, 0.7), (0.38, 2.7), (-0.1, 2.7), (-0.42, 0.6)], 0.06, pos=(0, 0, -0.5),
            plane="XY")
    m.capsule("Falante", STEEL_DARK, 0.9, 0.1, (0, 2.95, -0.42), rot=(0, 0, 90))
    m.box("Lado", STEEL, (0.18, 1.0, 0.3), (1.8, 1.2, 0), bevel=0.06)
    # o marco vermelho saltando para fora da tela
    m.lathe("Marco", RED, [(0.0, -1.55), (0.28, -0.95), (0.85, -0.1), (1.08, 0.55), (0.95, 1.15), (0.5, 1.6), (0.0, 1.72)],
            pos=(0.15, 0.85, -1.15), segments=32)
    m.sphere("Olho", WHITE, 0.52, (0.5, 1.56, -2.06), scale=(1, 1, 0.6), rot=(0, 22, 0), segments=24, rings=14)
    return m


def ajustes():
    m = lp.Model("ajustes", limit=9999, view=(0.45, 0.3, -1.25), sharp=math.radians(40))
    m.cylinder("Roda", STEEL, 1.15, 1.95, (0, 0, 0), axis="Z", segments=32, bevel=0.14, **METAL)
    for k in range(8):
        a = 45 * k
        t = math.radians(a)
        m.box("Dente", STEEL, (1.15, 1.1, 1.15), (-2.15 * math.sin(t), 2.15 * math.cos(t), 0), rot=(0, 0, a), bevel=0.2, segments=2,
              **METAL)
    m.cylinder("Aro", BLUE, 1.3, 1.3, (0, 0, 0), axis="Z", segments=28, bevel=0.1)
    m.cylinder("Furo", DARKER, 1.36, 0.78, (0, 0, 0), axis="Z", segments=24, bevel=0.06)
    return m


def opiniao():
    m = lp.Model("opiniao", limit=9999, view=(0.35, 0.22, -1.25), sharp=math.radians(40))
    # um balão de conversa com a estrela dourada saltando dele
    m.slab("Balao", WHITE, lp.rounded_outline([(-3.0, -1.7), (3.0, -1.7), (3.0, 2.3), (-3.0, 2.3)], 0.9, steps=6), 1.0, plane="XY", bevel=0.18)
    m.prism("Ponta", WHITE, [(-1.9, -1.5), (-0.3, -1.5), (-2.05, -3.0)], 0.95, plane="XY", bevel=0.1)
    star = []
    for k in range(10):
        r, t = (1.72 if k % 2 == 0 else 0.84), math.radians(36 * k)
        star.append((-r * math.sin(t), 0.25 + r * math.cos(t)))
    m.prism("Estrela", GOLD, star, 0.75, pos=(0, 0, -0.75), plane="XY", bevel=0.13)
    return m


def museu():
    m = lp.Model("museu", limit=9999, view=(0.72, 0.5, -1.25))
    sand, teal, bronze = lp.rgb(240, 214, 170), lp.rgb(18, 150, 140), lp.rgb(226, 138, 34)
    m.box("Chao", lp.rgb(236, 160, 84), (8.4, 0.5, 6.4), (0, -0.05, 0), bevel=0.2, segments=2)
    for k in range(3):
        m.box("Degrau", CREAM, (3.6 - 0.5 * k, 0.24, 1.3), (0, 0.3 + 0.22 * k, -2.75 + 0.3 * k), bevel=0.05)
    m.box("Predio", sand, (7.0, 3.6, 4.2), (0, 2.0, 0.3), bevel=0.1)
    m.box("Vitrine", lp.rgb(255, 196, 84), (6.0, 2.4, 0.2), (0, 1.75, -1.82), **NEON)
    m.box("Porta", DARKER, (1.9, 2.7, 0.35), (0, 1.75, -1.9), bevel=0.05)
    for z in (-0.7, 1.3):
        m.box("Janela", GOLD, (0.2, 2.1, 1.35), (3.5, 2.0, z), bevel=0.05, **METAL)
        m.box("Janela", lp.rgb(255, 196, 84), (0.26, 1.75, 1.0), (3.5, 2.0, z), **NEON)
    # as colunas com pé verde e as duas faixas
    for x in (-3.05, -1.45, 1.45, 3.05):
        m.box("Pe", teal, (0.95, 0.6, 0.95), (x, 0.5, -2.2), bevel=0.06)
        m.cylinder("Coluna", WHITE, 2.4, 0.34, (x, 2.0, -2.2), segments=16)
        m.box("Capitel", GOLD, (0.95, 0.32, 0.95), (x, 3.3, -2.2), bevel=0.06, **METAL)
    m.box("Faixa", DARKER, (7.5, 1.0, 1.4), (0, 3.95, -1.9), bevel=0.06)
    m.box("Friso", GOLD, (7.8, 0.28, 5.4), (0, 4.55, -0.2), bevel=0.06, **METAL)
    m.box("Friso", GOLD, (7.6, 0.2, 1.5), (0, 3.45, -1.92), bevel=0.04, **METAL)
    for x in (-2.6, 2.6):
        m.cylinder("Sol", GOLD, 0.2, 0.34, (x, 3.95, -2.66), axis="Z", segments=14, **METAL)
    m.box("Letreiro", GLOW, (3.7, 0.34, 0.12), (0, 3.95, -2.64), bevel=0.04, **NEON)
    # o meio sol gigante no telhado, com os raios de bronze e turquesa
    m.cylinder("Sol", bronze, 0.8, 1.75, (0, 4.75, -1.5), axis="Z", segments=30, bevel=0.1, **METAL)
    m.cylinder("Sol", teal, 0.9, 1.45, (0, 4.75, -1.52), axis="Z", segments=30, bevel=0.05)
    m.cylinder("Sol", GOLD, 1.0, 1.12, (0, 4.75, -1.54), axis="Z", segments=30, bevel=0.08, **METAL)
    for k in range(-3, 4):
        t = math.radians(28 * k)
        long = 1.75 if k % 2 == 0 else 1.25
        r = 1.95 + long / 2
        at = (-r * math.sin(t), 4.75 + r * math.cos(t), -1.5)
        m.prism("Raio", GOLD if k % 2 == 0 else bronze,
                [(-0.36, -long / 2), (0.36, -long / 2), (0.42, long / 4), (0, long / 2 + 0.2), (-0.42, long / 4)], 0.55, pos=at,
                rot=(0, 0, 28 * k), plane="XY", bevel=0.07)
        if k % 2 == 0:
            m.box("Raio", teal, (0.26, long * 0.62, 0.66), at, rot=(0, 0, 28 * k), bevel=0.05)
    for x in (-3.7, 3.7):
        m.sphere("Mato", GRASS, 0.62, (x, 0.55, -2.55), segments=12, rings=8)
    return m


def item_da_fuga(build, view):
    """O modelo que aparece no mapa, sem a Pivot e com as curvas lisas (subdivisão que respeita as quinas vivas)."""
    def make():
        m = build()
        m.view = view
        for key in [k for k in m.groups if k[0] == lp.PIVOT]:
            del m.groups[key]
        plain = m.realize

        def smooth():
            objects = plain()
            for o in objects:
                crease = o.data.attributes.new("crease_edge", "FLOAT", "EDGE")
                for e in o.data.edges:
                    crease.data[e.index].value = 1.0 if e.use_edge_sharp else 0.0
                mod = o.modifiers.new("Redondo", "SUBSURF")
                mod.levels = mod.render_levels = 2
            return objects
        m.realize = smooth
        return m
    return make


def liso(build, view):
    """O item_da_fuga com as beiradas soltas presas no lugar: uma tábua ou um quadrado do pano não se afasta do vizinho quando arredonda."""
    make = item_da_fuga(build, view)

    def pronto():
        m = make()
        smooth = m.realize

        def realize():
            objects = smooth()
            for o in objects:
                bm = bmesh.new()
                bm.from_mesh(o.data)
                solta = [v.is_boundary for v in bm.verts]
                bm.free()
                pin = o.data.attributes.new("crease_vert", "FLOAT", "POINT")
                for i, livre in enumerate(solta):
                    pin.data[i].value = 1.0 if livre else 0.0
            return objects
        m.realize = realize
        return m
    return pronto


def junta(m, part, base, hands=None):
    """Põe outro modelo (sem a Pivot) dentro deste, na matriz `base`."""
    for key, group in part.groups.items():
        if key[0] == lp.PIVOT:
            continue
        matrix = base
        if hands and group["label"] in hands:  # os ponteiros do relógio, girados em volta do eixo deles
            axis = part.spin_axes[group["label"]]
            at = Vector(axis["point"])
            turn = Matrix.Rotation(math.radians(hands[group["label"]]), 4, Vector(axis["axis"]))
            matrix = base @ Matrix.Translation(at) @ turn @ Matrix.Translation(-at)
        bm = group["bm"].copy()
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
        mesh = bpy.data.meshes.new("parte")
        bm.to_mesh(mesh)
        bm.free()
        k = (part.name + str(key[0]), key[1])
        if k not in m.groups:
            m.groups[k] = {"label": group["label"], "labels": set(), "color": group["color"], "material": group["material"], "bm": bmesh.new()}
        m.groups[k]["bm"].from_mesh(mesh)
        bpy.data.meshes.remove(mesh)


def lojinha(shop, wall, door, roof_scale, hands=None):
    """A lojinha do mapa em miniatura: a fachada mais estreita, uma porta e o marco do telhado maior que no mapa, para se ler pequeno."""
    narrow = 0.66
    def make():
        parts = {m.name: m for m in Lojinhas.build()}
        roof = parts["Telhado" + shop]
        m = lp.Model("loja" + shop, limit=10**9, view=(0.7, 0.46, -1.25), sharp=math.radians(46))
        m.box("Chao", GRASS, (29, 1.8, 23), (0, -0.7, 6.5), bevel=0.7, segments=2)
        m.box("Predio", wall, (35.6 * narrow, 13.2, 13), (0, 6.6, 7.1), bevel=0.4)
        m.box("Beira", CREAM, (35.6 * narrow + 0.8, 1.0, 13.8), (0, 13.3, 7.1), bevel=0.3)
        m.box("Porta", door, (5.2, 8.6, 0.5), (0, 4.3, 0.5), bevel=0.1)
        m.box("Porta", GLOW, (3.4, 5.4, 0.5), (0, 5.1, 0.35), bevel=0.1, **NEON)
        for part, base in ((parts["Fachada" + shop], Matrix.Diagonal((narrow, 1, 1, 1))),
                           (roof, lp.place((0, 13.6, 7)) @ Matrix.Scale(roof_scale, 4))):
            junta(m, part, base, hands)
        return m
    return make


def shape_alca(bm, comprido, meia_altura, largura, grossura, passos=64, volta=20):
    """Uma alça de laço ao longo de +X, com o nó na origem: a fita larga e fina que vai e volta em gota, estreita no nó e larga na ponta."""
    aneis = []
    for i in range(passos):
        g = 2 * math.pi * i / passos

        def linha(g):
            longe = (1 - math.cos(g)) / 2
            return Vector((comprido * longe, meia_altura * math.sin(g) * max(longe, 0) ** 0.7, 0)), longe
        meio, longe = linha(g)
        rumo = (linha(g + 0.02)[0] - linha(g - 0.02)[0]).normalized()
        fora = Vector((rumo.y, -rumo.x, 0))
        lar, gro = largura * (0.42 + 0.58 * longe ** 0.8) / 2, grossura * (0.7 + 0.3 * longe) / 2
        anel = []
        for j in range(volta):  # o corte da fita: um retângulo de cantos redondos
            a = 2 * math.pi * j / volta
            c, d = math.cos(a), math.sin(a)
            anel.append(bm.verts.new(meio + fora * gro * math.copysign(abs(c) ** 0.6, c) + Vector((0, 0, 1)) * lar * math.copysign(abs(d) ** 0.45, d)))
        aneis.append(anel)
    for a, b in zip(aneis, aneis[1:] + aneis[:1]):
        for j in range(volta):
            bm.faces.new((a[j], a[(j + 1) % volta], b[(j + 1) % volta], b[j]))


def presente():
    """A caixa de presente do Natal: a do mapa, com as cores e o laço dela, desenhada aqui com as curvas lisas e o laço maior."""
    m = lp.Model("presente", limit=10**9, view=(0.62, 0.52, -1.2), sharp=math.radians(50))
    m.box("Caixa", Natal.VERMELHO, (2.6, 1.9, 2.6), (0, 0.95, 0), bevel=0.14, segments=4)
    m.box("Tampa", Natal.VERMELHO, (2.95, 0.72, 2.95), (0, 2.1, 0), bevel=0.2, segments=5)
    for x, z in ((0.72, 0.0), (0.0, 0.72)):  # a fita em cruz, da caixa e da tampa
        m.box("Fita", Natal.OURO, (x or 2.7, 1.9, z or 2.7), (0, 0.98, 0), bevel=0.06, segments=2)
        m.box("Fita", Natal.OURO, (x or 3.07, 0.79, z or 3.07), (0, 2.12, 0), bevel=0.2, segments=5)
    # o laço: duas alças de fita em gota, as pontas deitadas na tampa e o nó
    for s in (-1, 1):
        m.add("Laco", Natal.OURO, shape_alca, lp.place((s * 0.08, 2.78, 0), (0, 90 - s * 90, s * 35)), comprido=1.75, meia_altura=0.52, largura=1.05, grossura=0.3)
        m.box("Laco", Natal.OURO, (1.2, 0.12, 0.5), (s * 0.66, 2.6, -0.62), (0, s * 42, -s * 6), bevel=0.05, segments=3)
    m.sphere("Laco", Natal.OURO, 0.42, (0, 2.8, 0), scale=(1.0, 0.92, 1.2), segments=28, rings=16)
    return m


def noel():
    """A cabeça do Ladrão Noel do mapa, com a barra do gorro mais fofa."""
    m = Natal.Enfeite("noel", view=(0.3, 0.12, -1.2))
    q = Natal.Quadro(m)
    Natal.cabeca(q)
    q.quadro((0, 3.82, 0.03), rot=(-8, 0, -4)).torus("Pele", Natal.NEVE, 0.9, 0.2, segments=24, tube_segments=8)
    return m


def shape_fita(bm, pontos, largura, grossura):
    """Uma fita que segue `pontos` (x, y), com a largura ao longo de Z: cantos vivos, pontas retas."""
    fila = []
    for i, (x, y) in enumerate(pontos):
        ax, ay = pontos[max(0, i - 1)]
        bx, by = pontos[min(len(pontos) - 1, i + 1)]
        long = math.hypot(bx - ax, by - ay) or 1
        nx, ny = -(by - ay) / long * grossura / 2, (bx - ax) / long * grossura / 2
        fila.append([bm.verts.new((x + sx * nx, y + sx * ny, sz * largura / 2)) for sx, sz in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    for a, b in zip(fila, fila[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(fila[0])
    bm.faces.new(fila[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def estrela(raio, dentro=0.49, pontas=5):
    out = []
    for k in range(pontas * 2):
        r, t = (raio if k % 2 == 0 else raio * dentro), math.pi / pontas * k
        out.append((-r * math.sin(t), r * math.cos(t)))
    return out


def loja():
    """A LOJA de Robux: a sacola de compras com a estrela."""
    m = lp.Model("loja", limit=9999, view=(0.55, 0.36, -1.25), sharp=math.radians(45))
    m.box("Sacola", ROSA, (4.2, 4.1, 2.1), (0, 2.05, 0), bevel=0.28, segments=4)
    m.box("Boca", ROSA_ESCURO, (4.45, 0.62, 2.35), (0, 4.05, 0), bevel=0.2, segments=4)
    for z in (-0.95, 0.95):  # as duas alças
        arco = [(1.05 * math.cos(t), 4.25 + 1.5 * math.sin(t), z) for t in (math.pi * k / 14 for k in range(15))]
        m.tube("Alca", CREAM, arco, 0.2, segments=12)
    m.prism("Estrela", GOLD, estrela(1.42), 0.62, pos=(0, 1.92, -1.2), plane="XY", bevel=0.14)
    return m


def vip():
    """O VIP: a coroa dourada com as pedras."""
    m = lp.Model("vip", limit=9999, view=(0.25, 0.4, -1.25), sharp=math.radians(45))
    m.torus("Aro", GOLD, 2.35, 0.4, (0, 0.25, 0), segments=48, tube_segments=14, **METAL)
    m.cylinder("Forro", RED_DARK, 1.0, 2.12, (0, 0.55, 0), segments=40)
    for k in range(5):
        t = math.radians(90 + 72 * k)
        x, z = 2.25 * math.cos(t), -2.25 * math.sin(t)
        giro = math.degrees(math.atan2(x, z)) + 180
        alto = 3.5 if k == 0 else 3.0
        m.prism("Ponta", GOLD, [(-1.42, 0.2), (1.42, 0.2), (1.0, 1.35), (0, alto), (-1.0, 1.35)], 0.42, pos=(x, 0, z), rot=(0, giro, 0), plane="XY", bevel=0.12, **METAL)
        m.sphere("Bola", GOLD, 0.42, (x, alto + 0.12, z), segments=24, rings=14, **METAL)
        for lado, cor, raio in ((0, RED if k % 2 == 0 else SCREEN, 0.44),):
            fora = 1.13
            m.sphere("Pedra", cor, raio, (x * fora, 1.42, z * fora), rot=(0, giro, 0), scale=(0.95, 1.2, 0.5), segments=24, rings=14)
    return m


def estilo():
    """O Skate de estilo: a prancha neon do jogo empinada, com o rastro colorido saindo por trás."""
    cores = {"Prancha": (106, 43, 255), "Raio": (43, 255, 224), "Roda": (255, 61, 224), "Lixa": (40, 28, 84), "Miolo": (43, 255, 224)}
    prancha = Fuga.skate()
    # em pé na diagonal, com a lixa e o raio virados para quem olha
    deita = lp.place((0, 0, 0), (0, 0, 40)) @ lp.place((0, 0, 0), (62, 0, 0)) @ lp.place((0, -0.6, 0), scale=(1.25, 1.25, 1.0))
    m = lp.Model("estilo", limit=10**9, view=(0.2, 0.12, -1.25), sharp=math.radians(40))
    for key, group in prancha.groups.items():
        if key[0] == lp.PIVOT:
            continue
        cor = cores.get(group["label"])
        bmesh.ops.transform(group["bm"], matrix=deita, verts=group["bm"].verts)
        m.groups[key] = dict(group, color=lp.rgb(*cor) if cor else group["color"])
    # o rastro: cinco fitas de cor lado a lado, em arco por trás da prancha
    for k, cor in enumerate((RED, GOLD, LIGHT, SCREEN, lp.rgb(138, 75, 255))):
        r = 3.15 - 0.3 * k
        pontos = [(1.9 - r * math.cos(t), -1.55 + r * math.sin(t)) for t in (math.radians(4 + 118 * i / 40) for i in range(41))]
        m.add("Rastro", cor, shape_fita, lp.place((0.2, 0.1, 1.5)), pontos=pontos, largura=0.7, grossura=0.32)
    return m


def festa():
    """A Festa na Avenida: o canhão de confete estourando."""
    m = lp.Model("festa", limit=9999, view=(0.3, 0.3, -1.25), sharp=math.radians(45))
    # o cone deitado para a esquerda, com listras; a boca aponta para cima e para a direita (na foto, +X fica à esquerda)
    eixo = Vector((-0.66, 0.75, 0)).normalized()
    base = Vector((2.3, -2.4, 0))
    giro = (0, 0, math.degrees(math.atan2(-eixo.x, eixo.y)))
    raio = lambda d: 0.12 + 0.36 * d
    cores = (lp.rgb(138, 75, 255), GOLD)
    for k in range(5):
        a, b = 0.72 * k, 0.72 * (k + 1)
        at = base + eixo * ((a + b) / 2)
        m.cylinder("Cone", cores[k % 2], b - a, raio(a), tuple(at), rot=giro, radius2=raio(b), segments=36)
    boca = base + eixo * 3.62
    m.torus("Boca", ROSA, raio(3.6), 0.17, tuple(boca), rot=giro, segments=36, tube_segments=12)
    m.cylinder("Fundo", DARKER, 0.1, raio(3.6) - 0.08, tuple(boca), rot=giro, segments=30)
    lado = Vector((eixo.y, -eixo.x, 0))
    # serpentinas
    for s, cor, comp in ((-0.75, SCREEN, 3.0), (0.72, LIGHT, 2.7)):
        pontos = []
        for i in range(34):
            t = i / 33
            p = boca + eixo * (0.1 + comp * t) + lado * (s * (0.3 + 1.7 * t) + 0.3 * math.sin(t * 15))
            pontos.append((p.x, p.y))
        m.add("Serpentina", cor, shape_fita, lp.place((0, 0, -0.3)), pontos=pontos, largura=0.62, grossura=0.13)
    m.prism("Estrela", GOLD, estrela(1.02), 0.5, pos=tuple(boca + eixo * 2.35 + Vector((0, 0, -0.5))), rot=(0, 0, -14), plane="XY", bevel=0.13)
    for d, l, cor, gira in ((1.1, 0.05, RED, 20), (1.35, -1.75, GOLD, 50), (1.5, 1.7, ROSA, -30), (3.6, -1.35, LIGHT, 15), (3.55, 1.3, SCREEN, 62), (2.5, 2.65, RED, 35), (2.6, -2.75, lp.rgb(138, 75, 255), -20)):
        m.box("Papel", cor, (0.5, 0.36, 0.16), tuple(boca + eixo * d + lado * l + Vector((0, 0, -0.55))), rot=(18, 25, gira), bevel=0.05, segments=2)
    return m


def amigos():
    """O Servidor privado: dois amigos (um de máscara de ladrão) e o cadeado."""
    m = lp.Model("amigos", limit=9999, view=(0.22, 0.2, -1.25), sharp=math.radians(45))
    pele, pele2 = lp.rgb(255, 204, 150), lp.rgb(176, 112, 70)
    for x, z, corpo, cor, cabelo in ((1.45, 0.5, BLUE, pele, WOOD_DARK), (-1.35, 0.5, GRASS, pele2, DARKER)):
        # o busto: ombros redondos que abrem até a base
        m.lathe("Corpo", corpo, [(0.0, -2.3), (1.5, -2.3), (1.62, -2.1), (1.6, -1.2), (1.35, -0.2), (0.9, 0.35), (0.5, 0.6), (0.0, 0.7)], pos=(x, 0.6, z), scale=(1.0, 1, 0.72), segments=48)
        m.sphere("Cabeca", cor, 1.32, (x, 2.3, z), scale=(1, 0.98, 1), segments=40, rings=26)
        m.sphere("Cabelo", cabelo, 1.4, (x, 2.52, z + 0.22), scale=(1, 0.95, 1), segments=40, rings=26)
        for s in (-1, 1):
            m.sphere("Olho", WHITE if x > 0 else DARKER, 0.2, (x + s * 0.44, 2.12, z - 1.26), scale=(0.9, 1.15, 0.5), segments=18, rings=12)
    # a máscara do da esquerda
    m.torus("Mascara", DARKER, 1.2, 0.3, (1.45, 2.12, 0.46), scale=(1, 1.1, 1), segments=48, tube_segments=16)
    for s in (-1, 1):
        m.sphere("OlhoBranco", WHITE, 0.24, (1.45 + s * 0.44, 2.12, -0.98), scale=(0.95, 0.85, 0.5), segments=18, rings=12)
        m.sphere("Pupila", DARKER, 0.11, (1.45 + s * 0.42, 2.12, -1.1), segments=12, rings=8)
    # o cadeado
    m.slab("Cadeado", GOLD, lp.rounded_outline([(-1.3, -2.35), (1.3, -2.35), (1.3, -0.25), (-1.3, -0.25)], 0.4, steps=6), 1.0, pos=(0, 0, -1.55), plane="XY", bevel=0.16)
    arco = [(0.8, -0.3), (0.8, 0.25)] + [(0.8 * math.cos(t), 0.25 + 0.8 * math.sin(t)) for t in (math.pi * k / 12 for k in range(1, 12))] + [(-0.8, 0.25), (-0.8, -0.3)]
    m.tube("Arco", STEEL, [(x, y, -1.55) for x, y in arco], 0.24, segments=14, **METAL)
    m.cylinder("Furo", DARKER, 0.2, 0.32, (0, -1.08, -2.1), axis="Z", segments=24)
    m.box("Furo", DARKER, (0.28, 0.75, 0.2), (0, -1.5, -2.1), bevel=0.06)
    return m


def cofre():
    """O cofre da base: a porta redonda aberta de lado, com as notas e as moedas aparecendo."""
    m = lp.Model("cofre", limit=9999, view=(0.42, 0.3, -1.25), sharp=math.radians(40))
    m.box("Corpo", DARK, (5.0, 4.1, 3.4), (0, 2.6, 0), bevel=0.3, segments=4)
    m.box("Quina", GOLD, (5.2, 0.5, 3.6), (0, 0.55, 0), bevel=0.16, segments=3, **METAL)
    m.box("Quina", GOLD, (5.2, 0.5, 3.6), (0, 4.7, 0), bevel=0.16, segments=3, **METAL)
    m.cylinder("Porta", STEEL, 0.5, 1.72, (0, 2.62, -1.75), axis="Z", segments=44, bevel=0.14, **METAL)
    m.torus("Porta", GOLD, 1.66, 0.17, (0, 2.62, -1.95), rot=(90, 0, 0), segments=48, tube_segments=12, **METAL)
    m.cylinder("Volante", STEEL_DARK, 0.4, 0.62, (0, 2.62, -2.15), axis="Z", segments=30, bevel=0.1, **METAL)
    for k in range(4):
        t = math.radians(45 + 90 * k)
        m.capsule("Volante", GOLD, 0.95, 0.17, (0.66 * math.cos(t), 2.62 + 0.66 * math.sin(t), -2.35), rot=(0, 0, math.degrees(t) - 90), **METAL)
        m.sphere("Volante", GOLD, 0.25, (1.18 * math.cos(t), 2.62 + 1.18 * math.sin(t), -2.35), segments=20, rings=12, **METAL)
    m.sphere("Volante", GOLD, 0.36, (0, 2.62, -2.42), segments=24, rings=14, **METAL)
    # as moedas na frente e o maço em cima
    for x, z, n in ((2.1, -2.5, 3), (1.25, -2.95, 1), (-2.2, -2.55, 2)):
        for k in range(n):
            m.cylinder("Moeda", GOLD, 0.26, 0.62, (x + 0.06 * (k % 2), 0.45 + 0.28 * k, z), segments=26, bevel=0.07, **METAL)
    for k in range(2):
        m.box("Nota", BILL if k else BILL_DARK, (2.5, 0.34, 1.5), (-0.4 + 0.12 * k, 5.12 + 0.36 * k, -0.2), rot=(0, 10 - 16 * k, 0), bevel=0.07, segments=2)
    m.box("Cinta", CREAM, (0.62, 0.38, 1.55), (-0.28, 5.48, -0.2), rot=(0, -6, 0), bevel=0.05)
    return m


def vigia():
    """O vigia do cofre da noite: o vira-lata caramelo (o Cachorro do Bichinhos.py, com as curvas lisas) dormindo em serviço, de quepe torto."""
    pelo, orelha, sonho = lp.rgb(222, 150, 74), lp.rgb(138, 86, 48), lp.rgb(34, 24, 40)
    farda, aba = lp.rgb(52, 74, 158), lp.rgb(28, 34, 78)
    m = lp.Model("vigia", limit=10**9, view=(0.62, 0.5, -1.2), sharp=math.radians(60))
    liso = {"segments": 32, "rings": 20}
    # o corpo esparramado, de barriga no chão, com as quatro patas para a frente
    m.sphere("Pelo", pelo, 1.0, (0, 0.82, 0.7), scale=(1.06, 0.8, 1.5), **liso)
    m.sphere("Pelo", pelo, 0.85, (0, 0.78, 1.75), scale=(1.3, 0.92, 0.95), **liso)
    for s in (-1, 1):
        m.capsule("Pelo", pelo, 1.0, 0.33, (s * 1.12, 0.33, 1.15), rot=(90, 0, s * 8), segments=20, rings=8)
        m.capsule("Pelo", pelo, 1.25, 0.32, (s * 0.62, 0.32, -1.25), rot=(90, 0, s * 6), segments=20, rings=8)
        m.sphere("Focinho", WHITE, 0.36, (s * 0.68, 0.32, -2.05), scale=(1.0, 0.86, 1.05), **liso)
    # a cabeça grande deitada em cima das patas; o focinho branco, a língua de lado
    m.sphere("Pelo", pelo, 1.12, (0, 1.42, -1.25), rot=(0, 0, 7), scale=(1.04, 0.92, 0.94), **liso)
    m.sphere("Focinho", WHITE, 0.62, (0.03, 1.02, -2.1), scale=(1.2, 0.78, 0.95), **liso)
    m.sphere("Nariz", sonho, 0.23, (0.02, 1.4, -2.62), scale=(1.35, 0.95, 0.8), **liso)
    m.sphere("Lingua", lp.rgb(255, 116, 146), 0.26, (0.42, 0.62, -2.5), rot=(24, 0, -14), scale=(0.9, 1.25, 0.4), **liso)
    for s in (-1, 1):
        # o olho fechado, sorrindo; a orelha caída
        arco = []
        for k in range(9):
            a = math.radians(200 + 140 * k / 8)
            x, y = s * 0.5 + 0.25 * math.cos(a) + 0.05, 1.72 + 0.2 * math.sin(a)
            z = -1.25 - 1.05 * math.sqrt(max(0.05, 1 - (x / 1.17) ** 2 - ((y - 1.42) / 1.03) ** 2)) - 0.02
            arco.append((x, y, z))
        m.tube("Nariz", sonho, arco, 0.065, segments=12, cap_rings=3)
        m.sphere("Orelha", orelha, 0.62, (s * 1.13, 1.32 + s * 0.12, -1.12), rot=(8, 0, s * 13 + 5), scale=(0.27, 1.12, 0.72), **liso)
    # o rabo enrolado, a coleira e a plaquinha
    rabo = [(0.2 + 1.62 * math.sin(math.radians(9 * k)), 0.85 - 0.02 * k, 1.45 + 1.15 * math.cos(math.radians(11 * k))) for k in range(17)]
    m.tube("Pelo", pelo, rabo, [0.28 - 0.005 * k for k in range(17)], segments=18, cap_rings=6)
    m.torus("Coleira", RED, 0.86, 0.14, (0, 1.08, -0.5), rot=(-68, 0, 0), segments=40, tube_segments=14)
    # o quepe de vigia, torto, com a estrela
    m.cylinder("Faixa", aba, 0.36, 0.9, (-0.16, 2.44, -1.2), rot=(-8, 0, 16), segments=40, bevel=0.05)
    m.sphere("Quepe", farda, 1.12, (-0.24, 2.78, -1.12), rot=(-8, 0, 16), scale=(1.06, 0.36, 1.04), **liso)
    m.sphere("Aba", aba, 0.86, (-0.12, 2.3, -1.98), rot=(16, 0, 16), scale=(1.0, 0.14, 0.62), **liso)
    m.prism("Estrela", GOLD, estrela(0.34), 0.16, pos=(-0.12, 2.62, -2.2), rot=(-14, 0, 16), plane="XY", bevel=0.04, **METAL)
    return m


def escudo():
    """A segurança da base: o escudo com o cadeado."""
    m = lp.Model("escudo", limit=9999, view=(0.34, 0.2, -1.25), sharp=math.radians(42))

    def contorno(k):
        lado = [(0.0, 2.75), (1.25, 2.3), (2.3, 2.1), (2.35, 0.6), (1.95, -0.75), (1.15, -1.95), (0.0, -2.8)]
        return [(x * k, y * k) for x, y in lado] + [(-x * k, y * k) for x, y in reversed(lado[1:-1])]
    m.slab("Borda", STEEL, lp.rounded_outline(contorno(1.0), 0.3, steps=5), 1.0, plane="XY", bevel=0.2, **METAL)
    m.slab("Meio", BLUE, lp.rounded_outline(contorno(0.8), 0.24, steps=5), 1.0, pos=(0, 0, -0.22), plane="XY", bevel=0.16)
    m.slab("Cadeado", GOLD, lp.rounded_outline([(-1.02, -1.15), (1.02, -1.15), (1.02, 0.45), (-1.02, 0.45)], 0.3, steps=5), 0.75, pos=(0, 0, -0.9), plane="XY", bevel=0.13)
    arco = [(0.62, 0.4), (0.62, 0.85)] + [(0.62 * math.cos(t), 0.85 + 0.62 * math.sin(t)) for t in (math.pi * k / 12 for k in range(1, 12))] + [(-0.62, 0.85), (-0.62, 0.4)]
    m.tube("Arco", WHITE, [(x, y, -0.9) for x, y in arco], 0.19, segments=14, **METAL)
    m.cylinder("Furo", DARKER, 0.2, 0.25, (0, -0.2, -1.32), axis="Z", segments=22)
    m.box("Furo", DARKER, (0.22, 0.58, 0.2), (0, -0.52, -1.32), bevel=0.05)
    return m


def sirene():
    """O perigo: a sirene vermelha acesa."""
    m = lp.Model("sirene", limit=9999, view=(0.2, 0.3, -1.25), sharp=math.radians(45))
    m.cylinder("Base", DARK, 0.95, 2.5, (0, 0.45, 0), segments=48, bevel=0.2)
    m.cylinder("Base", GOLD, 0.34, 2.22, (0, 1.0, 0), segments=48, bevel=0.1, **METAL)
    m.lathe("Vidro", RED, [(1.95, 1.05), (1.92, 2.3), (1.7, 3.1), (1.2, 3.68), (0.6, 3.95), (0.0, 4.02)], segments=56)
    m.capsule("Brilho", WHITE, 1.5, 0.19, (0.92, 2.55, -1.62), rot=(0, 0, -7))
    m.sphere("Brilho", WHITE, 0.2, (0.72, 3.4, -1.18), segments=16, rings=10)
    for a in (-62, -31, 31, 62):  # os riscos de luz em volta
        t = math.radians(a)
        m.capsule("Luz", GLOW, 1.05, 0.22, (3.35 * math.sin(t), 2.05 + 3.1 * math.cos(t), 0), rot=(0, 0, -a), **NEON)
    return m


def caminhao():
    """A reposição das lojas: o caminhãozinho de entrega."""
    m = lp.Model("caminhao", limit=9999, view=(0.75, 0.38, -1.15), sharp=math.radians(42))
    m.box("Chassi", DARKER, (7.0, 0.5, 2.7), (0.1, 0.85, 0), bevel=0.12, segments=2)
    m.box("Bau", WHITE, (4.3, 3.3, 3.0), (-1.2, 2.7, 0), bevel=0.24, segments=4)
    m.box("Faixa", RED, (4.36, 0.75, 3.06), (-1.2, 1.75, 0), bevel=0.2, segments=3)
    m.prism("Estrela", GOLD, estrela(0.95), 0.3, pos=(-1.2, 3.1, -1.55), plane="XY", bevel=0.08)
    m.prism("Cabine", RED, [(1.15, 1.0), (3.6, 1.0), (3.6, 2.25), (2.75, 3.65), (1.15, 3.65)], 2.8, plane="XY", bevel=0.22)
    m.prism("Janela", SCREEN, [(1.6, 2.25), (3.05, 2.25), (2.48, 3.25), (1.6, 3.25)], 2.94, plane="XY", bevel=0.05)
    m.box("Parabrisa", SCREEN, (0.14, 1.25, 2.1), (3.24, 2.98, 0), rot=(0, 0, 31), bevel=0.04)
    m.box("Parachoque", STEEL, (0.4, 0.55, 2.9), (3.62, 1.05, 0), bevel=0.12, segments=2, **METAL)
    for z in (-1.0, 1.0):
        m.sphere("Farol", GLOW, 0.3, (3.62, 1.75, z), scale=(0.5, 1, 1), segments=20, rings=12, **NEON)
        for x in (-2.1, 2.3):
            m.cylinder("Pneu", DARKER, 0.7, 0.92, (x, 0.78, z * 1.35), axis="Z", segments=32, bevel=0.14)
            m.cylinder("Calota", STEEL, 0.8, 0.44, (x, 0.78, z * 1.35), axis="Z", segments=24, bevel=0.06, **METAL)
    return m


def danca():
    """A roda de dancinhas: o ladrão apontando para o alto, um braço na cintura, com a nota de música do lado."""
    m = lp.Model("danca", limit=9999, view=(0.22, 0.14, -1.25), sharp=math.radians(45))
    pele, calca = lp.rgb(255, 204, 158), lp.rgb(52, 70, 170)
    # as pernas abertas, uma dobrada, e os tênis
    for pts, pe, giro in (([(0.5, -0.75), (1.55, -1.55), (1.2, -2.85)], (1.42, -3.12), 0), ([(-0.45, -0.75), (-1.2, -1.75), (-2.05, -2.7)], (-2.3, -2.98), 14)):
        m.tube("Perna", calca, [(x, y, 0.05) for x, y in pts], 0.52, segments=16, cap_rings=4)
        m.sphere("Tenis", WHITE, 0.62, (pe[0], pe[1], -0.22), rot=(0, 0, giro), scale=(1.25, 0.68, 1.15), segments=24, rings=16)
    # a camisa listrada e os braços: um para o alto, o outro na cintura
    m.box("Camisa", ROSA, (2.0, 2.2, 1.15), (0.02, 0.15, 0), rot=(0, 0, 7), bevel=0.42, segments=5)
    m.box("Listra", WHITE, (2.06, 0.42, 1.2), (0.0, 0.2, 0), rot=(0, 0, 7), bevel=0.14, segments=3)
    m.tube("Braco", ROSA, [(-0.8, 0.85, 0), (-1.6, 1.65, 0)], 0.46, segments=16, cap_rings=4)
    m.tube("Braco", pele, [(-1.6, 1.65, 0), (-2.55, 2.75, 0)], 0.4, segments=16, cap_rings=4)
    m.sphere("Mao", pele, 0.56, (-2.75, 2.98, 0), segments=20, rings=14)
    m.tube("Braco", ROSA, [(0.85, 0.8, 0), (1.95, 0.35, 0)], 0.46, segments=16, cap_rings=4)
    m.tube("Braco", pele, [(1.95, 0.35, 0), (1.15, -0.55, -0.35)], 0.4, segments=16, cap_rings=4)
    # a cabeça tombada para o braço que aponta, com o gorro e a máscara
    m.sphere("Cabeca", pele, 1.12, (0.12, 2.1, 0), segments=32, rings=22)
    m.dome("Gorro", DARKER, 1.2, 1.12, (0.16, 2.42, 0.02), rot=(-8, 0, 9), segments=32, rings=9)
    m.torus("Dobra", DARK, 1.08, 0.24, (0.15, 2.45, 0.02), rot=(-8, 0, 9), segments=32, tube_segments=12)
    m.box("Mascara", DARKER, (1.9, 0.56, 0.5), (0.08, 1.98, -0.82), rot=(0, 0, 7), bevel=0.2, segments=4)
    for x in (-0.42, 0.42):
        m.sphere("Olho", WHITE, 0.23, (0.08 + x, 1.98 + x * 0.12, -1.08), segments=16, rings=12)
    # a nota de música
    m.sphere("Nota", GOLD, 0.66, (2.75, 1.45, -0.1), rot=(0, 0, -20), scale=(1.15, 0.85, 0.9), segments=24, rings=16)
    m.tube("Nota", GOLD, [(2.12, 1.55, -0.1), (2.12, 3.35, -0.1)], 0.2, segments=12)
    m.prism("Nota", GOLD, [(2.3, 3.5), (1.95, 3.5), (1.05, 2.75), (1.05, 2.1), (1.95, 2.75), (2.3, 2.75)], 0.42, pos=(0, 0, -0.1), plane="XY", bevel=0.1)
    return m


def carro_forte():
    """O reloginho do carro-forte: só a cara de buldogue dele (blender/CarroForte.py), que é o que se lê pequeno."""
    m = CarroForte.build((0,))
    for key in [k for k, g in m.groups.items() if g["labels"] <= {"Bandeira", "Roxo", "Curativo", "Galo", "Cao", "CaoCabeca", "Santo"}]:
        del m.groups[key]
    plain = m.realize

    def front():
        objects = plain()
        for o in objects:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            behind = []
            for f in bm.faces:
                c = o.matrix_world @ f.calc_center_median()
                y, z = c.z, -c.y  # como no jogo: y para cima, a frente no -Z
                if z > -2.9 or y > 4.95 or (y > 3.8 and z > -4.95):
                    behind.append(f)
            bmesh.ops.delete(bm, geom=behind, context="FACES")
            bm.to_mesh(o.data)
            bm.free()
        return [o for o in objects if o.data.polygons]
    m.realize = front
    return m


def som():
    """Som de fundo: o alto-falante com as ondas."""
    m = lp.Model("som", limit=9999, view=(0.3, 0.2, -1.25), sharp=math.radians(42))
    m.box("Caixa", STEEL, (1.5, 2.2, 1.7), (2.05, 0, 0), bevel=0.28, segments=4)
    m.prism("Cone", WHITE, [(1.55, -0.85), (1.55, 0.85), (-0.35, 2.55), (-0.35, -2.55)], 1.7, plane="XY", bevel=0.24)
    for r, larg in ((1.55, 0.29), (2.75, 0.31)):
        arco = [(-0.35 - r * math.cos(t), r * math.sin(t), -0.1) for t in (math.radians(-52 + 104 * k / 20) for k in range(21))]
        m.tube("Onda", GLOW, arco, larg, segments=14)
    return m


def setas():
    """Setas do caminho: três setas verdes, uma atrás da outra."""
    m = lp.Model("setas", limit=9999, view=(0.0, 0.62, -1.0), sharp=math.radians(42))
    for k, cor in enumerate((lp.rgb(26, 150, 82), lp.rgb(40, 200, 106), LIGHT)):
        z = 2.3 - 2.15 * k
        m.prism("Seta", cor, [(-2.5, z + 1.2), (0, z - 1.0), (2.5, z + 1.2), (2.5, z + 0.05), (0, z - 2.15), (-2.5, z + 0.05)][::-1], 0.75, pos=(0, 0.32 * k, 0), plane="XZ", bevel=0.2)
    return m


def imagem():
    """Gráficos: a tela com o sol e as montanhas."""
    m = lp.Model("imagem", limit=9999, view=(0.32, 0.18, -1.25), sharp=math.radians(42))
    m.slab("Corpo", DARKER, lp.rounded_outline([(-3.1, -2.0), (3.1, -2.0), (3.1, 2.3), (-3.1, 2.3)], 0.5, steps=5), 0.8, plane="XY", bevel=0.16)
    m.slab("Tela", SCREEN, lp.rounded_outline([(-2.7, -1.6), (2.7, -1.6), (2.7, 1.9), (-2.7, 1.9)], 0.25, steps=4), 0.14, pos=(0, 0, -0.42), plane="XY")
    m.sphere("Sol", GOLD, 0.72, (1.45, 0.95, -0.5), scale=(1, 1, 0.55), segments=28, rings=16)
    m.prism("Monte", lp.rgb(40, 150, 90), [(-2.7, -1.6), (0.9, -1.6), (-1.0, 0.95)], 0.3, pos=(0, 0, -0.55), plane="XY", bevel=0.05)
    m.prism("Monte", GRASS, [(-0.7, -1.6), (2.7, -1.6), (2.7, -0.9), (1.35, 0.25)], 0.34, pos=(0, 0, -0.7), plane="XY", bevel=0.05)
    m.box("Pe", STEEL, (0.9, 0.9, 0.6), (0, -2.4, 0.1), bevel=0.12, **METAL)
    m.box("Pe", STEEL, (3.0, 0.45, 1.5), (0, -2.9, -0.1), bevel=0.16, segments=3, **METAL)
    return m


def calma():
    """Menos movimento: a lua dormindo."""
    m = lp.Model("calma", limit=9999, view=(0.25, 0.15, -1.25), sharp=math.radians(50))
    grande, corte, longe, lado = 2.55, 2.1, 1.35, math.radians(38)  # o disco, o disco que morde, a distância e para onde ele fica
    fio = (longe ** 2 + grande ** 2 - corte ** 2) / (2 * longe)
    alto = math.sqrt(grande ** 2 - fio ** 2)
    abre, fecha = math.atan2(alto, fio), math.atan2(alto, fio - longe)

    def arco(centro, raio, de, ate, n):
        return [(centro * math.cos(lado) + raio * math.cos(lado + de + (ate - de) * k / n), centro * math.sin(lado) + raio * math.sin(lado + de + (ate - de) * k / n)) for k in range(n + 1)]
    fora, giro = arco(0, grande, abre, 2 * math.pi - abre, 44), arco(longe, corte, 2 * math.pi - fecha, fecha, 34)[1:-1]
    m.prism("Lua", GOLD, fora + giro, 1.0, plane="XY", bevel=0.18)
    for x, y, t in ((0.75, 0.55, 0.62), (2.1, 1.95, 0.86)):  # o Z Z do sono
        z = [(-t, t), (t, t), (t, t * 0.62), (-t * 0.35, -t * 0.62), (t, -t * 0.62), (t, -t), (-t, -t), (-t, -t * 0.62), (t * 0.35, t * 0.62), (-t, t * 0.62)]
        m.prism("Zz", WHITE, [(-px + x, py + y) for px, py in z][::-1], 0.5, pos=(0, 0, -0.2), rot=(0, 0, 10), plane="XY", bevel=0.05)
    return m


def clima():
    """O clima maluco: a nuvem doida, com um olho maior que o outro, a língua de fora e o raio saindo por baixo."""
    m = lp.Model("clima", limit=9999, view=(0.18, 0.1, -1.25), sharp=math.radians(50))
    nuvem, sombra, boca = lp.rgb(236, 243, 255), lp.rgb(150, 176, 236), lp.rgb(112, 30, 66)
    for x, y, r in ((-2.15, 0.0, 1.35), (-0.95, 1.05, 1.62), (0.95, 1.3, 1.75), (2.35, 0.2, 1.4), (0.1, -0.15, 1.75)):
        m.sphere("Nuvem", nuvem, r, (x, y, 0), scale=(1, 1, 0.82), segments=44, rings=28)
    for x, r in ((-2.0, 1.12), (-0.5, 1.2), (1.05, 1.24), (2.3, 1.1)):  # a barriga, mais escura
        m.sphere("Sombra", sombra, r, (x, -0.62, 0.12), scale=(1, 0.8, 0.86), segments=36, rings=22)
    for x, y, r, dx, dy in ((-0.85, 0.72, 0.98, 0.2, 0.16), (1.2, 0.98, 0.68, -0.14, -0.14)):  # cada olho para um lado
        m.sphere("Aro", DARK, r + 0.13, (x, y, -1.42), scale=(1, 1.06, 0.34), segments=40, rings=22)
        m.sphere("Olho", WHITE, r, (x, y, -1.52), scale=(1, 1.06, 0.46), segments=36, rings=22)
        m.sphere("Pupila", DARKER, r * 0.44, (x + dx, y + dy, -1.52 - r * 0.38), scale=(1, 1.05, 0.5), segments=26, rings=16)
        m.sphere("Brilho", WHITE, r * 0.15, (x + dx - r * 0.16, y + dy + r * 0.18, -1.54 - r * 0.58), segments=14, rings=8)
    # o sorriso torto e a língua
    borda = [(1.05 * math.cos(t), -0.78 * abs(math.sin(t))) for t in (math.pi * k / 20 for k in range(21))]
    m.prism("Boca", boca, borda, 0.5, pos=(0.35, -0.5, -1.4), rot=(0, 0, 9), plane="XY", bevel=0.08)
    m.capsule("Lingua", ROSA, 0.62, 0.42, (0.6, -1.36, -1.62), rot=(-8, 0, 12))
    # o raio
    raio = [(0.35, 0.0), (1.5, 0.0), (0.75, -1.25), (1.6, -1.25), (-0.55, -3.7), (0.02, -1.95), (-0.95, -1.95)]
    m.prism("Raio", lp.rgb(255, 212, 40), [(1.25 * x, 1.05 * y) for x, y in raio][::-1], 0.8, pos=(-1.35, -1.15, -0.35), plane="XY", bevel=0.13)
    # uma nota caindo do outro lado
    m.box("Nota", BILL, (1.75, 0.95, 0.16), (2.15, -2.35, -0.5), rot=(0, -14, -24), bevel=0.06, segments=2)
    m.cylinder("Nota", lp.rgb(214, 255, 214), 0.22, 0.3, (2.15, -2.35, -0.55), rot=(0, -14, -24), axis="Z", segments=20)
    return m


def cara(humor):
    """O ladrãozinho da Opinião, com o gorro e a máscara: 1 triste, 2 sem graça, 3 feliz, 4 apaixonado pelo jogo."""
    def build():
        m = lp.Model("cara", limit=9999, view=(0.16, 0.1, -1.25), sharp=math.radians(50))
        pele, boca = lp.rgb(255, 200, 142), lp.rgb(150, 28, 48)
        m.sphere("Cabeca", pele, 2.4, (0, 0, 0), scale=(1.06, 0.98, 0.95), segments=56, rings=36)
        for s in (-1, 1):
            m.sphere("Orelha", pele, 0.52, (s * 2.5, -0.1, 0.1), scale=(0.6, 1, 0.8), segments=24, rings=14)
        # a máscara: uma faixa em volta da cabeça
        m.lathe("Mascara", DARKER, [(2.42, -0.52), (2.62, -0.3), (2.66, 0.25), (2.62, 0.8), (2.4, 0.98)], pos=(0, 0.02, 0), scale=(1.035, 1, 0.945), segments=64)
        for s in (-1, 1):
            if humor == 4:  # olhos de estrela
                m.prism("Olho", GOLD, estrela(0.86), 0.34, pos=(s * 0.98, 0.3, -2.42), rot=(0, -s * 20, 0), plane="XY", bevel=0.09)
                continue
            m.sphere("Olho", WHITE, 0.66, (s * 0.94, 0.27, -2.1), scale=(0.95, 1.0 if humor > 1 else 0.86, 0.5), segments=30, rings=18)
            dy = {1: -0.16, 2: 0.02, 3: 0.06}[humor]
            m.sphere("Pupila", DARKER, 0.33, (s * 0.88, 0.27 + dy, -2.36), scale=(1, 1.08, 0.4), segments=24, rings=14)
            m.sphere("Brilho", WHITE, 0.11, (s * 0.88 + 0.12, 0.42 + dy, -2.5), segments=14, rings=8)
            inclina = {1: s * 20, 2: 0, 3: -s * 9}[humor]
            m.capsule("Testa", WOOD_DARK, 1.15, 0.15, (s * 0.98, 1.2 + (0.1 if humor == 3 else 0), -2.24), rot=(0, 0, 90 + inclina))
        m.sphere("Nariz", lp.rgb(255, 160, 110), 0.34, (0, -0.5, -2.36), segments=24, rings=14)
        if humor >= 3:  # o sorrisão aberto
            larg, alto = (1.15, 0.95) if humor == 4 else (1.0, 0.7)
            borda = [(larg * math.cos(t), -0.98 - alto * abs(math.sin(t))) for t in (math.pi * k / 20 for k in range(21))]
            m.prism("Boca", boca, borda, 0.5, pos=(0, 0, -2.02), rot=(-9, 0, 0), plane="XY", bevel=0.08)
            m.box("Dentes", WHITE, (larg * 1.55, 0.24, 0.3), (0, -1.12, -2.18), bevel=0.06, segments=2)
        else:
            curva = {1: 0.42, 2: 0.0}[humor]
            pontos = [(0.72 * u, -1.32 + curva * (1 - u * u) - (0.12 if humor == 1 else 0), -2.06 + 0.16 * u * u) for u in (k / 8 for k in range(-8, 9))]
            m.tube("Boca", boca, pontos, 0.13, segments=12)
        if humor == 1:  # uma lágrima
            m.lathe("Lagrima", SCREEN, [(0.0, -0.42), (0.24, -0.3), (0.3, -0.06), (0.17, 0.24), (0.0, 0.55)], pos=(1.42, -0.55, -2.05), segments=24)
        # o gorro de lã
        m.lathe("Gorro", BLUE, [(2.42, 0.0), (2.42, 0.6), (2.16, 1.35), (1.55, 1.95), (0.75, 2.25), (0.0, 2.3)], pos=(0, 1.05, 0.12), rot=(-7, 0, 0), scale=(1.03, 1, 0.98), segments=56)
        m.torus("Barra", BLUE_DARK, 2.36, 0.4, (0, 1.32, 0.12), rot=(-7, 0, 0), scale=(1.03, 1.1, 0.98), segments=56, tube_segments=16)
        m.sphere("Pompom", WHITE, 0.62, (0, 3.55, -0.2), segments=28, rings=18)
        return m
    return build


def vitrine():
    """Missão "Pastel pra viagem": o pastel gigante guardado feito joia, na caixa de vidro das lojas. O vidro é o veludo escuro do fundo, as
    quinas claras e a faísca: um vidro de verdade sumiria no ícone pequeno."""
    m = lp.Model("vitrine", limit=10**9, view=(0.42, 0.3, -1.25), sharp=lp.ORGANIC_ANGLE)
    veludo, lado = lp.rgb(74, 44, 168), lp.rgb(104, 66, 214)
    m.box("Pe", GOLD, (6.2, 0.7, 4.8), (0, 0.35, 0), bevel=0.28, segments=5)
    m.box("Corpo", BLUE, (5.2, 1.0, 3.9), (0, 1.1, 0), bevel=0.2, segments=4)
    m.box("Tampo", GOLD, (6.0, 0.7, 4.6), (0, 1.85, 0), bevel=0.28, segments=5)
    m.box("Fundo", veludo, (5.0, 4.9, 0.16), (0, 4.5, 1.75), bevel=0.05)
    m.box("Lado", lado, (0.16, 4.9, 3.5), (-2.5, 4.5, 0), bevel=0.05)
    m.box("Fundo", veludo, (5.0, 0.2, 3.6), (0, 2.2, 0), bevel=0.05)
    for x in (-2.55, 2.55):
        for z in (-1.8, 1.8):
            m.tube("Quina", WHITE, [(x, 2.0, z), (x, 7.0, z)], 0.24, segments=16)
    m.box("Tampa", GOLD, (6.0, 0.7, 4.6), (0, 7.2, 0), bevel=0.28, segments=5)
    junta(m, Itens.pastel_gigante(), lp.place((0, 2.35 - 1.32 * Itens.F, -0.1)) @ Matrix.Scale(1.32, 4))
    m.prism("Faisca", WHITE, estrela(0.95, dentro=0.3, pontas=4), 0.14, pos=(1.6, 6.0, -1.95), plane="XY", bevel=0.03, **NEON)
    return m


def colchao():
    """Missão "Embaixo do colchão": a cama com o colchão listrado estufado de tanto dinheiro escondido."""
    m = lp.Model("colchao", limit=10**9, view=(0.55, 0.42, -1.25), sharp=lp.ORGANIC_ANGLE)
    for x in (-2.9, 2.9):
        for z in (-1.8, 1.8):
            m.cylinder("Pe", WOOD_DARK, 1.0, 0.34, (x, 0.3, z), segments=20)
    m.box("Cama", WOOD, (7.0, 0.9, 4.7), (0, 0.95, 0), bevel=0.26, segments=5)
    m.box("Cabeceira", WOOD_LIGHT, (0.7, 4.4, 4.9), (-3.4, 2.4, 0), bevel=0.3, segments=6)
    # os maços saindo pela frente e pelo pé da cama
    for x, z, turn, y in ((-1.9, -2.25, 6, 1.62), (-0.1, -2.35, -5, 1.62), (1.75, -2.2, 9, 1.62), (-1.0, -2.3, -9, 2.02), (0.95, -2.3, 7, 2.02), (3.1, -0.6, 82, 1.62), (3.15, 1.0, 97, 1.62)):
        m.box("Maco", BILL, (1.65, 0.4, 1.1), (x, y, z), rot=(0, turn, 0), bevel=0.1, segments=3)
        m.box("Cinta", WHITE, (0.4, 0.44, 1.14), (x, y, z), rot=(0, turn, 0), bevel=0.08, segments=3)
    # o colchão, levantado na frente pelo dinheiro
    tilt = (-9, 0, 0)
    base = lp.place((0.15, 2.75, 0.1), tilt)
    def on(x, y, z):
        return tuple(base @ Vector((x, y, z)))
    m.box("Colchao", WHITE, (6.3, 1.5, 4.4), on(0, 0, 0), rot=tilt, bevel=0.55, segments=8)
    corte = lp.rounded_outline([(-2.27, -0.84), (2.27, -0.84), (2.27, 0.84), (-2.27, 0.84)], 0.58, 8)
    for x in (-0.95, 0.2, 1.35, 2.35):
        m.slab("Listra", BLUE, corte, 0.5, on(x, 0, 0), rot=tilt, plane="ZY")
    m.box("Travesseiro", ROSA, (1.7, 0.95, 3.5), on(-2.15, 1.0, 0), rot=tilt, bevel=0.45, segments=8)
    return m


def coxinha():
    """Missão "Queima a coxinha": a coxinha de faixa na testa e tênis, correndo na esteira da base."""
    m = lp.Model("coxinha", limit=10**9, view=(-0.12, 0.34, -1.25), sharp=lp.ORGANIC_ANGLE)
    junta(m, esteira(), Matrix.Identity(4))
    massa, clara, escura = lp.rgb(230, 146, 48), lp.rgb(255, 212, 128), lp.rgb(190, 98, 26)
    perfil = [(0.0, 0.0), (0.85, 0.06), (1.28, 0.42), (1.4, 0.95), (1.24, 1.6), (0.86, 2.3), (0.44, 2.95), (0.14, 3.35), (0.0, 3.42)]
    at, lean = (-1.05, 2.05, 0), (0, 0, -9)  # inclinada para a frente (o painel, no +X)
    base = lp.place(at, lean)
    def raio(y):
        for (r0, y0), (r1, y1) in zip(perfil, perfil[1:]):
            if y0 <= y <= y1:
                return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
        return 0.0
    def pele(graus, y, fora=0.0):  # um ponto na pele: 0 = o +X (para onde corre), 90 = a câmera
        a, r = math.radians(graus), raio(y) + fora
        return tuple(base @ Vector((r * math.cos(a), y, -r * math.sin(a))))
    m.lathe("Massa", massa, perfil, at, rot=lean, segments=48)
    for k in range(60):  # os farelos da casquinha
        graus, y = k * 137.5 % 360, 0.25 + 1.45 * ((k * 0.7548) % 1)
        if not (50 < graus < 130 and y > 0.5):
            m.sphere("Farelo", clara if k % 3 else escura, 0.1 + 0.03 * (k % 3), pele(graus, y, -0.02), scale=(1, 0.8, 1), segments=10, rings=6)
    for graus in (72, 112):
        m.sphere("Olho", WHITE, 0.36, pele(graus, 1.42, -0.1), scale=(1, 1.2, 1), segments=24, rings=14)
        m.sphere("Pupila", DARKER, 0.2, pele(graus - 3, 1.42, 0.13), scale=(1, 1.2, 1), segments=18, rings=10)
        m.sphere("Brilho", WHITE, 0.07, pele(graus - 1, 1.55, 0.31), segments=10, rings=6, **NEON)
        m.tube("Sobrancelha", WOOD_DARK, [pele(graus - 14, 1.95 if graus > 90 else 1.86, 0.1), pele(graus + 12, 1.86 if graus > 90 else 1.98, 0.1)], 0.09, segments=10)
    m.sphere("Boca", lp.rgb(110, 18, 34), 0.4, pele(92, 0.74, -0.02), scale=(1.15, 0.72, 0.3), segments=24, rings=14)
    m.sphere("Lingua", ROSA, 0.24, pele(92, 0.6, 0.05), scale=(1.15, 0.6, 0.3), segments=20, rings=12)
    m.torus("Faixa", RED, 0.96, 0.17, tuple(base @ Vector((0, 2.3, 0))), rot=lean, segments=40, tube_segments=12)
    for y, z in ((2.7, 0.35), (2.05, -0.15)):  # as pontas da faixa, voando para trás
        m.tube("Faixa", RED, [tuple(base @ Vector(q)) for q in ((-0.92, 2.3, 0), (-1.5, (y + 2.3) / 2 + 0.1, z / 2), (-2.05, y, z))], 0.13, segments=12)
    # braços e pernas de quem corre
    m.tube("Massa", massa, [pele(140, 0.95, -0.1), tuple(base @ Vector((-1.35, 0.35, -1.6))), tuple(base @ Vector((-0.75, 0.05, -2.0)))], 0.2, segments=14)
    for quadril, joelho, pe, giro in (((0.35, 0.3, -0.45), (1.1, -0.1, -0.5), (0.95, -0.72, -0.5), 0), ((-0.35, 0.3, 0.45), (-0.75, -0.25, 0.5), (-1.55, -0.2, 0.5), -58)):
        ponta = Vector(at) + Vector(pe)
        m.tube("Massa", massa, [tuple(Vector(at) + Vector(quadril)), tuple(Vector(at) + Vector(joelho)), tuple(ponta)], 0.2, segments=14)
        frente = lp.place(tuple(ponta), (0, 0, giro))
        m.box("Sola", WHITE, (1.15, 0.24, 0.66), tuple(frente @ Vector((0.18, -0.16, 0))), rot=(0, 0, giro), bevel=0.11, segments=4)
        m.sphere("Tenis", ROSA, 0.42, tuple(frente @ Vector((0.16, 0.06, 0))), rot=(0, 0, giro), scale=(1.25, 0.75, 0.78), segments=24, rings=12)
    for x, y, r in ((-2.5, 5.0, 0.2), (-3.0, 4.2, 0.26), (-2.75, 3.3, 0.18)):  # o suor
        m.lathe("Suor", SCREEN, [(0.0, -r), (r * 0.8, -r * 0.55), (r, 0.0), (r * 0.6, r * 0.8), (0.0, r * 1.9)], (x, y, -0.6), rot=(0, 0, 62), segments=20, **NEON)
    return m


def tesouro():
    """Os Tesouros da base: a coxinha de ouro em cima da almofada de veludo vermelho, com cordão e pingentes de ouro."""
    m = lp.Model("tesouro", limit=10**9, view=(0.3, 0.42, -1.25), sharp=lp.ORGANIC_ANGLE)
    veludo = lp.rgb(196, 14, 40)
    # a almofada: um quadrado de cantos puxados, gordo no meio
    def shape_almofada(bm, lado, alto, n=20):
        linhas = {}
        for s in (1, -1):
            for i in range(n + 1):
                for j in range(n + 1):
                    u, v = 2 * i / n - 1, 2 * j / n - 1
                    puxa = 1 - 0.13 * (1 - abs(v) ** 2.0) * abs(u) ** 3, 1 - 0.13 * (1 - abs(u) ** 2.0) * abs(v) ** 3
                    h = alto * ((1 - u ** 4) * (1 - v ** 4)) ** 0.45 * (1 - 0.2 * math.exp(-(u * u + v * v) * 5))
                    chave = (i, j, s if 0 < i < n and 0 < j < n else 0)
                    if chave not in linhas:
                        linhas[chave] = bm.verts.new((lado * u * puxa[0], s * h, lado * v * puxa[1]))
            for i in range(n):
                for j in range(n):
                    vs = [linhas.get((a, b, s)) or linhas[(a, b, 0)] for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
                    bm.faces.new(vs if s < 0 else vs[::-1])
    y = 1.25
    m.add("Almofada", veludo, shape_almofada, lp.place((0, y, 0)), lado=3.1, alto=1.2)
    beira = []
    for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        for k in range(12):
            u, v = a[0] + (b[0] - a[0]) * k / 12, a[1] + (b[1] - a[1]) * k / 12
            beira.append((3.12 * u * (1 - 0.13 * (1 - abs(v) ** 2) * abs(u) ** 3), y, 3.12 * v * (1 - 0.13 * (1 - abs(u) ** 2) * abs(v) ** 3)))
    m.loop("Cordao", GOLD, beira, 0.17, normal=(0, 1, 0), segments=12, **METAL)
    for sx in (-1, 1):  # os pingentes nas quatro pontas
        for sz in (-1, 1):
            x, z = sx * 3.3, sz * 3.3
            m.sphere("Pingente", GOLD, 0.34, (x, y, z), segments=20, rings=12, **METAL)
            m.lathe("Pingente", GOLD, [(0.0, -1.15), (0.36, -1.12), (0.4, -1.0), (0.2, -0.1), (0.0, 0.0)], (x + sx * 0.12, y - 0.18, z + sz * 0.12), rot=(sz * -10, 0, sx * 10), segments=14, **METAL)
            m.torus("Pingente", RED_DARK, 0.2, 0.08, (x + sx * 0.1, y - 0.42, z + sz * 0.1), segments=20, tube_segments=8)
    # a coxinha de ouro, com os farelos da casquinha
    perfil = [(0.0, 0.0), (1.0, 0.04), (1.62, 0.34), (1.92, 0.86), (1.95, 1.36), (1.76, 1.9), (1.36, 2.42), (0.94, 2.92), (0.6, 3.46), (0.36, 4.0), (0.16, 4.36), (0.0, 4.44)]
    at, lean = (0.0, y + 0.78, 0.0), (0, 0, 5)
    base = lp.place(at, lean)
    m.lathe("Coxinha", GOLD, perfil, at, rot=lean, segments=56, **METAL)
    def raio(h):
        return next(r0 + (r1 - r0) * (h - y0) / (y1 - y0) for (r0, y0), (r1, y1) in zip(perfil, perfil[1:]) if y0 <= h <= y1)
    for k in range(54):
        graus, h = k * 137.5 % 360, 0.3 + 1.9 * ((k * 0.7548) % 1)
        a, r = math.radians(graus), raio(h) - 0.045
        m.sphere("Farelo", GOLD if k % 3 else lp.rgb(240, 150, 14), 0.1 + 0.03 * (k % 3), tuple(base @ Vector((r * math.cos(a), h, r * math.sin(a)))), segments=10, rings=6, **METAL)
    m.prism("Faisca", WHITE, estrela(0.85, dentro=0.28, pontas=4), 0.14, pos=(1.75, 5.0, -1.9), plane="XY", bevel=0.03, **NEON)
    m.prism("Faisca", WHITE, estrela(0.45, dentro=0.28, pontas=4), 0.12, pos=(-1.75, 3.2, -1.9), plane="XY", bevel=0.02, **NEON)
    return m


# os seis desenhinhos em cima da cabeça de quem está na rua (módulo Mood). Têm uns 40 pixels na tela: poucas formas, gordas, e nenhuma letra.

# o perfil da gota de suor (raio, altura), lisa e com a ponta para cima
GOTA = [(0.9 * math.sin(t) * math.sin(t / 2) ** 1.6, 0.21 + 0.99 * math.cos(t)) for t in (math.pi * k / 22 for k in range(22, -1, -1))]


def mood_susto():
    """O susto: a exclamação gorda, com as gotas de suor pulando."""
    m = lp.Model("mood_susto", limit=9999, view=(0.2, 0.12, -1.25), sharp=math.radians(50))
    ouro, torto = lp.rgb(255, 196, 16), (0, 0, 7)
    base = lp.place((0, 0, 0), torto)
    m.lathe("Risco", ouro, [(0.0, -1.1), (0.52, -1.0), (0.76, -0.66), (1.34, 2.3), (1.36, 2.85), (1.08, 3.35), (0.58, 3.62), (0.0, 3.7)], rot=torto, segments=48)
    m.sphere("Ponto", ouro, 0.98, tuple(base @ Vector((0, -2.55, 0))), segments=40, rings=24)
    for s in (-1, 1):
        for graus, longe, k in ((30, 2.95, 1.12), (-16, 2.6, 0.8)):  # a ponta de cada gota aponta para o meio
            t = math.radians(graus)
            m.lathe("Gota", SCREEN, [(r * k, h * k) for r, h in GOTA], pos=(s * longe * math.cos(t), 1.0 + longe * math.sin(t), 0),
                    rot=(0, 0, math.degrees(math.atan2(s * math.cos(t), -math.sin(t)))), segments=28)
    return m


def mood_grito():
    """O grito: a boca escancarada, com os riscos do berro dos dois lados."""
    m = lp.Model("mood_grito", limit=9999, view=(0.14, 0.08, -1.25), sharp=math.radians(50))
    def boca(k):
        return lp.rounded_outline([(-2.3 * k, -3.2 * k), (2.3 * k, -3.2 * k), (2.75 * k, 2.8 * k), (-2.75 * k, 2.8 * k)], 1.95 * k, steps=10)
    vermelho = lp.rgb(240, 38, 60)
    m.slab("Labio", vermelho, boca(1.0), 1.2, plane="XY", bevel=0.32)
    m.slab("Fundo", MOOD_DARK, boca(0.8), 0.3, pos=(0, -0.02, -0.55), plane="XY", bevel=0.05)
    m.sphere("Lingua", vermelho, 1.36, (0, -1.5, -0.62), scale=(1.04, 0.7, 0.42), segments=36, rings=20)
    m.box("Dentes", WHITE, (2.95, 0.98, 0.5), (0, 1.62, -0.72), bevel=0.3, segments=5)
    for s in (-1, 1):
        for y, giro in ((2.5, 38), (0.0, 0), (-2.5, -38)):  # curtos e gordos, colados na boca
            m.capsule("Berro", lp.rgb(255, 196, 16), 0.62, 0.44, (s * (3.72 if giro == 0 else 3.42), y - 0.1, 0), rot=(0, 0, s * (giro - 90)))
    return m


def mood_celular():
    """Quem para tudo para filmar: o celular deitado, com a bola vermelha gravando."""
    m = lp.Model("mood_celular", limit=9999, view=(0.2, 0.14, -1.25), sharp=math.radians(45))
    torto = (0, 0, 9)
    base = lp.place((0, 0, 0), torto)
    def em(x, y, z):
        return tuple(base @ Vector((x, y, z)))
    m.slab("Corpo", lp.rgb(150, 92, 255), lp.rounded_outline([(-3.4, -2.1), (3.4, -2.1), (3.4, 2.1), (-3.4, 2.1)], 0.75, steps=6), 0.9, rot=torto, plane="XY", bevel=0.2)
    m.slab("Tela", MOOD_DARK, lp.rounded_outline([(-2.85, -1.6), (2.85, -1.6), (2.85, 1.6), (-2.85, 1.6)], 0.4, steps=5), 0.16, pos=em(0, 0, -0.45), rot=torto, plane="XY")
    for sx in (-1, 1):
        for sy in (-1, 1):  # os cantos da mira
            m.box("Mira", WHITE, (0.95, 0.3, 0.14), em(sx * 2.05, sy * 1.18, -0.56), rot=torto, bevel=0.06, segments=2)
            m.box("Mira", WHITE, (0.3, 0.8, 0.14), em(sx * 2.38, sy * 0.93, -0.56), rot=torto, bevel=0.06, segments=2)
    m.sphere("Gravando", lp.rgb(255, 36, 58), 1.02, em(0, 0, -0.62), scale=(1, 1, 0.55), segments=44, rings=26)
    m.prism("Faisca", WHITE, estrela(1.5, dentro=0.34, pontas=4), 0.36, pos=em(3.1, 2.1, -0.7), rot=(0, 0, 20), plane="XY", bevel=0.08, **NEON)
    return m


def mood_bravo():
    """A raiva, de gente ou de bicho: a cara vermelha de sobrancelha fechada e dente cerrado, soltando fumaça pelos dois lados."""
    m = lp.Model("mood_bravo", limit=9999, view=(0.16, 0.08, -1.25), sharp=math.radians(55))
    m.sphere("Cabeca", lp.rgb(240, 38, 60), 2.5, (0, 0, 0), scale=(1.08, 1.0, 0.88), segments=56, rings=34)
    for s in (-1, 1):
        for x, y, r in ((1.95, 2.35, 0.86), (2.85, 2.9, 0.66), (2.2, 3.35, 0.6)):  # a fumaça sobe dos dois lados da cabeça
            m.sphere("Fumaca", WHITE, r, (s * x, y, 0.5), segments=30, rings=18)
        m.sphere("Olho", WHITE, 0.92, (s * 1.1, 0.36, -1.86), scale=(1.0, 1.0, 0.45), segments=32, rings=20)
        m.sphere("Pupila", MOOD_DARK, 0.5, (s * 0.84, 0.18, -2.24), scale=(1, 1.1, 0.42), segments=24, rings=14)
        m.capsule("Testa", MOOD_DARK, 1.9, 0.42, (s * 1.16, 1.22, -2.12), rot=(0, 0, 90 + s * 30))  # as duas descem para o meio
    boca = lp.rounded_outline([(-1.72, -0.72), (1.72, -0.72), (1.72, 0.72), (-1.72, 0.72)], 0.5, steps=6)
    m.slab("Boca", MOOD_DARK, boca, 0.5, pos=(0, -1.38, -1.98), rot=(-10, 0, 0), plane="XY", bevel=0.08)
    for x in (-0.92, 0.0, 0.92):  # os dentes cerrados: grandes, que ele aparece pequeno
        for y in (-1.1, -1.7):
            m.box("Dente", WHITE, (0.8, 0.5, 0.24), (x, y, -2.2 - (y + 1.38) * 0.18), rot=(-10, 0, 0), bevel=0.1, segments=3)
    return m


def mood_suor():
    """O cansaço: a gota grande de suor e as duas pequenas, com o brilho."""
    m = lp.Model("mood_suor", limit=9999, view=(0.18, 0.1, -1.25), sharp=math.radians(60))
    agua, brilho = lp.rgb(48, 190, 255), lp.rgb(206, 246, 255)
    for x, y, k, torto in ((0.5, 0.2, 2.7, -10), (-2.35, 1.5, 1.15, 14), (-2.15, -1.55, 1.45, 8)):
        base = lp.place((x, y, 0), (0, 0, torto))
        m.lathe("Gota", agua, [(r * k, h * k) for r, h in GOTA], pos=(x, y, 0), rot=(0, 0, torto), segments=48)
        # a luz na barriga da gota, do lado de quem olha
        m.sphere("Luz", brilho, 0.17 * k, tuple(base @ Vector((0.24 * k, 0.02 * k, -0.52 * k))), rot=(0, 0, torto - 18), scale=(0.75, 1.5, 0.5), segments=22, rings=14)
    return m


def mood_algema():
    """Vai em cana: as duas argolas da algema na diagonal, com a corrente no meio."""
    m = lp.Model("mood_algema", limit=9999, view=(0.22, 0.2, -1.25), sharp=math.radians(50))
    ao = math.degrees(math.atan2(1.75, 2.25))  # a direção da corrente
    for s in (-1, 1):
        x, y = s * 2.45, s * 1.9
        ux, uy = -s * math.cos(math.radians(ao)), -s * math.sin(math.radians(ao))  # da argola para o meio
        m.torus("Argola", STEEL, 1.72, 0.36, (x, y, 0), rot=(90, 0, 0), segments=56, tube_segments=20, **METAL)
        m.box("Trava", STEEL_DARK, (0.95, 1.6, 1.1), (x + 1.72 * ux, y + 1.72 * uy, 0), rot=(0, 0, ao), bevel=0.26, segments=4, **METAL)
    for k, giro in ((-1, 0), (0, 90), (1, 0)):  # os elos: dois de frente e um de lado
        t = math.radians(ao)
        m.torus("Elo", GOLD, 0.44, 0.19, (0.56 * k * math.cos(t), 0.56 * k * math.sin(t), -0.1), rot=(90 + giro, 0, ao), scale=(1.3, 1, 0.95),
                segments=34, tube_segments=14, **METAL)
    return m


def mood_pergunta():
    """Perdeu a pessoa de vista (o labirinto do Bairro Nobre): a interrogação gorda e uma pequena do lado."""
    m = lp.Model("mood_pergunta", limit=9999, view=(0.2, 0.12, -1.25), sharp=math.radians(60))
    for cor, x, y, k, torto in ((ROSA, 0.55, 0.0, 1.0, -7), (lp.rgb(255, 196, 16), -2.75, 1.7, 0.46, 13)):
        base = lp.place((x, y, 0), (0, 0, torto))
        gancho = [(1.42 * math.cos(math.radians(a)), 1.95 + 1.36 * math.sin(math.radians(a))) for a in range(172, -51, -12)] + [(0.3, 0.42), (0.02, -0.18), (0.0, -0.75)]
        # (quem olha está do lado -Z: o x cresce para a esquerda dele, por isso o menos)
        m.tube("Gancho", cor, [tuple(base @ Vector((-px * k, py * k, 0))) for px, py in gancho], 0.82 * k, segments=28, cap_rings=8)
        m.sphere("Ponto", cor, 1.0 * k, tuple(base @ Vector((0, -2.75 * k, 0))), segments=36, rings=22)
    return m


ICONS = {"casa": casa, "cercado": cercado, "farm": farm, "esteira": esteira, "tenis": tenis, "folego": folego, "celular": celular, "ajustes": ajustes,
         "opiniao": opiniao, "museu": museu, "fumaca": item_da_fuga(Fuga.bomba_fumaca, (0.55, 0.35, -1.2)),
         "casca_banana": item_da_fuga(Fuga.casca_banana, (0.5, 0.75, -1.2)), "skate": item_da_fuga(Fuga.skate, (1.25, 0.85, -0.75)),
         "padaria": lojinha("Padaria", lp.rgb(240, 150, 70), WOOD_DARK, 1.75), "sorveteria": lojinha("Sorveteria", lp.rgb(255, 170, 190), lp.rgb(20, 150, 150), 1.55), "brinquedos": lojinha("Brinquedos", lp.rgb(90, 160, 245), RED, 1.6),
         "arcade": lojinha("Arcade", lp.rgb(110, 70, 215), DARKER, 1.7), "relojoaria": lojinha("Relojoaria", lp.rgb(50, 110, 92), DARKER, 1.65, {"Ponteiro": 60, "PonteiroMin": -60}),
         "cofre": cofre, "escudo": escudo, "sirene": sirene, "caminhao": caminhao, "carro_forte": item_da_fuga(carro_forte, (0.2, 0.18, -1.25)), "som": som, "danca": danca, "clima": clima, "setas": setas, "imagem": imagem, "calma": calma,
         "cara_1": cara(1), "cara_2": cara(2), "cara_3": cara(3), "cara_4": cara(4),
         "loja": loja, "vip": vip, "estilo": item_da_fuga(estilo, (0.2, 0.12, -1.25)), "festa": festa, "amigos": amigos,
         "presente": presente, "noel": item_da_fuga(noel, (0.3, 0.12, -1.2)),
         "vitrine": vitrine, "colchao": colchao, "caramelo": item_da_fuga(Bichinhos.cachorro, (0.5, 0.22, -1.25)),
         "coxinha": coxinha, "vigia": vigia, "tesouro": tesouro,
         "mood_susto": mood_susto, "mood_grito": mood_grito, "mood_celular": mood_celular, "mood_bravo": mood_bravo, "mood_suor": mood_suor,
         "mood_algema": mood_algema, "mood_pergunta": mood_pergunta}


def render(model, path, edge=EDGE, rim=1.5):  # rim: a força da luz de trás, que lava as tampas claras vistas de cima
    objects = model.realize()
    lp._enable_cycles()
    scene = bpy.context.scene
    for mat in bpy.data.materials:
        bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
        if bsdf is None:
            continue
        neon = bsdf.inputs["Emission Strength"].default_value > 0 and mat.name.endswith("Neon")
        dark = max(bsdf.inputs["Base Color"].default_value[:3]) < 0.13  # borracha e lona: sem verniz, para não estourar de branco
        bsdf.inputs["Roughness"].default_value = 0.6 if dark else 0.38
        bsdf.inputs["Coat Weight"].default_value = 0.0 if neon or dark else 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.12
        if neon:
            bsdf.inputs["Emission Strength"].default_value = 0.85
        elif bsdf.inputs["Metallic"].default_value > 0:
            bsdf.inputs["Metallic"].default_value = 0.35

    look = (lp.ROBLOX_TO_BLENDER.to_3x3() @ Vector(model.view)).normalized()
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type, cam.data.clip_end = "ORTHO", 200
    cam.rotation_euler = look.to_track_quat("Z", "Y").to_euler()
    turn = cam.rotation_euler.to_matrix()
    right, up = turn @ Vector((1, 0, 0)), turn @ Vector((0, 1, 0))
    points = [o.matrix_world @ v.co for o in objects for v in o.data.vertices]
    xs, ys = [p.dot(right) for p in points], [p.dot(up) for p in points]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    cam.location = right * cx + up * cy + look * 60
    cam.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * SIZE / (SIZE - 2 * (edge + MARGIN))
    scene.collection.objects.link(cam)
    scene.camera = cam

    vertical = Vector((0, 0, 1))
    side = vertical.cross(look).normalized()
    for toward, energy in ((look * 0.7 + 1.2 * vertical - 0.8 * side, 3.4), (look + 1.0 * side, 1.15), (vertical - look, rim)):
        light = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
        light.data.energy, light.data.angle = energy, math.radians(12)
        light.rotation_euler = toward.normalized().to_track_quat("Z", "Y").to_euler()
        scene.collection.objects.link(light)
    scene.world = bpy.data.worlds.new("Ceu")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.62, 0.72, 1.0, 1.0), 0.6

    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 96
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

    # o contorno de tinta: a silhueta alargada, lisa, atrás do desenho
    art = Image.open(path).convert("RGBA")
    big = art.getchannel("A").resize((SIZE * 2, SIZE * 2), Image.LANCZOS).point(lambda a: 255 if a > 100 else 0)
    for _ in range(edge):
        big = big.filter(ImageFilter.MaxFilter(5 if _ % 2 else 3))
    big = big.filter(ImageFilter.GaussianBlur(5)).point(lambda a: max(0, min(255, (a - 96) * 4)))
    out = Image.new("RGBA", art.size, INK + (0,))
    out.paste(Image.new("RGBA", art.size, INK + (255,)), (0, 0), big.resize(art.size, Image.LANCZOS))
    out.alpha_composite(art)
    out.save(path, optimize=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or ICONS:
        render(ICONS[name](), os.path.join(OUT, name + ".png"), MOOD_EDGE if name.startswith("mood_") else EDGE)
        print("ok", name)
