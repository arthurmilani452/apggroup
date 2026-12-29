"""Os quatro painéis de líderes, grandes, nos dois gramados da boca da avenida (builder/ranking.py). O mesmo tamanho e a mesma tela nos quatro; a
moldura, o alto e o pé de cada um contam do que ele é:
  PainelRicos      o cofre: moldura de ouro com os rebites, a dobradiça, o volante e as pilhas de moeda. Em cima fica livre: é o lugar do boneco do
                   primeiro lugar (Game/RankingStatue)
  PainelLadroes    a camisa listrada na moldura, o ladrão de máscara espiando por cima, o malote e o pé de cabra
  PainelTempo      o despertador em cima, a ampulheta de um lado e as engrenagens do outro
  PainelQuadrilha  o bando (a capivara, o pombo e o gato, de máscara) entre as duas bandeiras, e o radinho no pé
Todos de pé no chão (y = 0), virados para -Z (+X é a esquerda de quem olha), com a peça Pivot na origem e até TRIS triângulos. O mapa põe a tela e o
letreiro por cima, em dois lugares livres de moldura:
  SCREEN  a tela: 18,6 x 14,4, o meio em y = 10; a peça Screen fica de z = -0,6 a -0,4, na frente do fundo escuro (BACK)
  HEADER  o letreiro: 14 x 2,7, o meio em y = 19,1; a peça Header fica de z = -1,4 a -1,3, na frente da placa dele

Rodar: python3 avenida/art/blender/build_all.py Lideres"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

from Fuga import shape_loft, shape_sleeve  # noqa: E402

TRIS = 3500  # o que vai para o Roblox; o desenho, antes de sair o que ninguém vê, pode passar disto (DRAWN)
DRAWN = 4600
SCREEN, SCREEN_Y, BACK = (18.6, 14.4), 10.0, -0.35
HEADER, HEADER_Y, HEADER_Z = (14.0, 2.7), 19.1, -1.28
LINE = (10.2, 8.1)  # a linha do meio da moldura, a partir do meio da tela
FAT, DEEP, CORNER = 0.86, 0.95, 2.3  # a gordura da moldura (de frente e de fundo) e o raio do canto


def C(text):
    return lp.rgb(*(int(text[i:i + 2], 16) for i in (0, 2, 4)))


OURO, OURO2, OURO3 = C("FFC83D"), C("E99A22"), C("FFDF7E")
VERDE, VERDE2 = C("1C7A50"), C("14583C")
ACO, ACO2 = C("A9B7CC"), C("6D7C98")
TINTA, CREME = C("272A3E"), C("EADFC6")
VERMELHO, VERMELHO2, VINHO2 = C("E2463C"), C("A82A32"), C("6A2447")
PELE, PELE2, BRANCO = C("F2B98B"), C("E0956A"), C("F3EEE2")
JUTA, JUTA2, CORDA = C("D9A35C"), C("B87F3E"), C("8A5A2C")
TURQ, TURQ2, NOITE = C("27B7B4"), C("16807F"), C("1E3A6E")
LARANJA, LARANJA2 = C("FF8A2B"), C("D9641C")
MADEIRA, AREIA, VIDRO = C("A9673A"), C("FFD166"), C("BFE6F2")
ROXO, ROXO2 = C("7B4DDB"), C("4E2C9E")
AMARELO, AZUL, ROSA = C("FFCB2E"), C("2FA8E8"), C("FF7FA0")
PELO, PELO2, CINZA, CINZA2 = C("B27A48"), C("8A5930"), C("8E9BB5"), C("66728E")


def model(name):
    m = lp.Model(name, limit=DRAWN, view=(0.4, 0.12, -1.4), sharp=lp.ORGANIC_ANGLE)
    m.heavy = True
    m.pivot()
    return m


def box(hx, hy, radius, steps, cx=0.0, cy=0.0):
    return lp.rounded_outline([(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)], radius, steps=steps)


def border(steps=4):
    return box(*LINE, CORNER, steps, cy=SCREEN_Y)


def frame(m, color, back):
    """O fundo da tela, que também é as costas do painel, e a moldura gorda, numa cor só."""
    m.prism("Tela", back, border(3), 0.95, pos=(0, 0, BACK + 0.475), plane="XY")
    if color:
        m.loop("Moldura", color, [(x, y, 0.1) for x, y in border()], FAT, DEEP, normal=(0, 0, 1), segments=8)


def header(m, plate, rim, round_=0.98):
    """A placa do letreiro: gorda, com o friso em volta. round_ = quanto os cantos são redondos (1: as pontas viram meia bola)."""
    hx, hy = HEADER[0] / 2 + 0.75, HEADER[1] / 2 + 0.36
    out = box(hx, hy, hy * round_, 5, cy=HEADER_Y)
    m.slab("Placa", plate, out, 1.6, pos=(0, 0, HEADER_Z + 0.8), plane="XY", bevel=0.2, segments=1)
    m.loop("Friso", rim, [(x, y, HEADER_Z + 0.12) for x, y in out], 0.26, 0.3, normal=(0, 0, 1), segments=6)


def base(m, color, dark, feet=True):
    """O pé: uma laje redonda no chão e dois pés gordos que somem dentro da moldura."""
    out = box(9.4, 1.75, 1.6, 4)
    rings = [[(x * k, y, z * j) for x, z in out] for k, j, y in ((1.0, 1.0, 0.0), (1.0, 1.0, 0.42), (0.975, 0.86, 0.66))]
    m.add("Laje", color, shape_loft, rings=rings, end=(0, 0.66, 0))
    if feet:
        for s in (-1, 1):
            m.add("Pe", dark, shape_sleeve, lp.place((s * 5.4, 0, 0.1)), profile=[(1.25, 0.6), (0.95, 0.95), (0.8, 1.5)], segments=12)


def eyes(m, x, y, z, r, gap, look=0.0, white=BRANCO, tall=1.15):
    """Dois olhos redondos, de frente (-Z), olhando de lado."""
    for s in (-1, 1):
        m.dome("Olho", white, r, r * 0.55, pos=(x + s * gap, y, z), rot=(-90, 0, 0), scale=(1, 1, tall), segments=10, rings=2)
        m.dome("Pupila", TINTA, r * 0.52, r * 0.3, pos=(x + s * gap + look, y - r * 0.05, z - r * 0.4), rot=(-90, 0, 0), scale=(1, 1, tall), segments=8, rings=2)


def behind(m, label, color, outline, y=SCREEN_Y, x=0.0, z=0.0, fat=0.24):
    """Um recorte nas costas do painel, para quem vem da avenida: outline = [(para a direita de quem olha de trás, para cima)]."""
    m.prism(label, color, outline, fat, pos=(x, y, BACK + 0.95 + fat / 2 + z), plane="XY")


def disc(r, n, x=0.0, y=0.0):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ---------------------------------------------------------------------------- os mais ricos: o cofre

def coins(m, x, z, count, radius=1.05):
    """Uma pilha de moedas gordas, uma clara e uma escura, cada uma um fio fora do lugar da de baixo."""
    tall = 0.42
    for k in range(count):
        dx, dz = 0.06 * math.sin(2.4 * k + x), 0.06 * math.cos(1.7 * k + z)
        prof = [(radius * 0.97, 0.0), (radius, tall * 0.5), (radius * 0.97, tall)]
        if k == count - 1:
            prof += [(radius * 0.74, tall), (radius * 0.7, tall - 0.07), (0, tall - 0.07)]
        m.add("Moeda" if k % 2 == 0 else "Moeda2", OURO if k % 2 == 0 else OURO2, shape_sleeve, lp.place((x + dx, k * tall, z + dz)), profile=prof, segments=12)


def medal(m, x, y, z, r):
    """A moeda grande, de frente, com o cifrão."""
    prof = [(0, 0.1), (r, 0.1), (r, 0.42), (r * 0.93, 0.54), (r * 0.8, 0.54), (r * 0.77, 0.44), (0, 0.44)]
    m.add("Medalhao", OURO, shape_sleeve, lp.place((x, y, z), (-90, 0, 0)), profile=prof, segments=16)
    m.text("Cifrao", OURO2, "$", r * 1.75, 0.2, pos=(x, y, z - 0.5))


def ricos():
    m = model("PainelRicos")
    frame(m, OURO, VERDE2)
    header(m, VERDE, OURO3)
    base(m, VERDE, OURO2)
    for s in (-1, 1):  # os rebites do cofre, na moldura
        for y in (4.4, 10.0, 15.6):
            m.dome("Rebite", OURO2, 0.36, 0.24, pos=(s * LINE[0], y, -0.8), rot=(-90, 0, 0), segments=8, rings=2)
        medal(m, s * 9.1, HEADER_Y + 0.1, HEADER_Z + 0.35, 1.75)
    for y in (6.2, 13.8):  # a dobradiça, do lado esquerdo de quem olha
        m.capsule("Dobradica", ACO2, 2.2, 0.5, pos=(11.05, y, 0.1), segments=10, rings=2)
        m.slab("Dobradica", ACO, box(0.75, 0.7, 0.3, 2, cx=10.45, cy=y), 0.5, pos=(0, 0, -0.85), plane="XY", bevel=0.12, segments=1)
    behind(m, "Costas", OURO, disc(4.2, 18))
    behind(m, "Costas", OURO2, disc(3.5, 14), z=0.24, fat=0.06)
    m.text("CifraoCostas", OURO3, "$", 6.2, 0.24, pos=(0, SCREEN_Y, BACK + 1.36), rot=(0, 180, 0))
    # o volante, no meio de baixo: abre o cofre
    y, z = 1.6, -2.05  # todo abaixo da tela, na frente da laje
    m.cylinder("Volante", ACO2, 1.5, 0.42, pos=(0, y, z + 0.7), axis="Z", segments=12)
    m.torus("Volante", ACO, 1.0, 0.19, pos=(0, y, z), rot=(90, 0, 0), segments=16, tube_segments=5)
    m.dome("Volante", OURO, 0.44, 0.36, pos=(0, y, z), rot=(-90, 0, 0), segments=12, rings=3)
    for k in range(3):
        a = math.radians(30 + 120 * k)
        far = (1.38 * math.cos(a), y + 1.38 * math.sin(a), z)
        m.sweep("Volante", ACO, [(0, y, z), far], 0.15, segments=6, caps=False)
        m.sphere("Pomo", OURO, 0.26, pos=far, segments=8, rings=6)
    # as pilhas, em volta dos pés; nenhuma chega na tela
    for x, zz, n in ((8.9, -2.1, 5), (10.9, -1.6, 3), (7.0, -2.7, 2), (-8.7, -2.2, 2), (-10.7, -1.7, 3)):
        coins(m, x, zz, n)
    for x, zz, turn, roll in ((-6.5, -2.9, -20, 64),):  # uma escorada
        m.cylinder("Moeda", OURO, 0.4, 1.05, pos=(x, 0.95, zz), rot=(roll, turn, 0), axis="Y", segments=12, bevel=0.09)
    return m


# ---------------------------------------------------------------------------- os ladrões da semana: a camisa listrada

def stripes(m, colors, count):
    """A moldura em anéis de duas cores (a camisa de presidiário): count anéis, contando os dois tons."""
    line = border(5)
    size, total = [], 0.0
    for a, b in zip(line, line[1:] + line[:1]):
        size.append(math.dist(a, b))
        total += size[-1]

    def at(d):
        d %= total
        for k, s in enumerate(size):
            if d <= s:
                a, b = line[k], line[(k + 1) % len(line)]
                t = d / s
                return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.1)
            d -= s
        return (*line[0], 0.1)

    marks = [0.0]
    for s in size:
        marks.append(marks[-1] + s)
    step = total / count
    for k in range(count):
        d0, d1 = k * step, (k + 1) * step
        inside = [d for d in marks if d0 + 0.12 < d < d1 - 0.12]
        rings = []
        fat = 1.0 if k % 2 == 0 else 0.94
        for d in [d0, *inside, d1]:
            p, q = at(d - 0.05), at(d + 0.05)
            t = math.atan2(q[1] - p[1], q[0] - p[0])
            c = at(d)
            out = []
            for j in range(8):
                a = 2 * math.pi * j / 8
                u, w = FAT * fat * math.cos(a), DEEP * fat * math.sin(a)
                out.append((c[0] + u * math.sin(t), c[1] - u * math.cos(t), c[2] + w))
            rings.append(out)
        m.add("Moldura" if k % 2 == 0 else "Listra", colors[k % 2], shape_loft, rings=rings)


def sack(m, x, z, r=1.75):
    """O malote: gordo embaixo, amarrado em cima, com o cifrão."""
    prof = [(r * 0.72, 0.0), (r * 0.98, 0.35), (r * 1.04, 1.0), (r * 0.9, 1.75), (r * 0.5, 2.35), (r * 0.3, 2.6), (r * 0.44, 2.95), (r * 0.62, 3.2), (r * 0.4, 3.12), (0, 2.9)]
    m.add("Malote", JUTA, shape_sleeve, lp.place((x, 0, z)), profile=prof, segments=14)
    m.torus("Corda", CORDA, r * 0.36, 0.16, pos=(x, 2.6, z), segments=12, tube_segments=5)
    m.text("Cifrao", VERDE2, "$", 1.7, 0.2, pos=(x, 1.12, z - r * 1.0), rot=(-3, 0, 0))


def ladroes():
    m = model("PainelLadroes")
    frame(m, None, VINHO2)
    stripes(m, (TINTA, CREME), 36)
    header(m, VERMELHO, VERMELHO2)
    base(m, TINTA, VERMELHO2)
    wide = [(-5.2, 0.9), (-4.4, 1.7), (-2.6, 1.9), (0, 1.35), (2.6, 1.9), (4.4, 1.7), (5.2, 0.9), (4.6, -0.7), (3.0, -1.7), (1.2, -1.3), (0, -0.5), (-1.2, -1.3), (-3.0, -1.7), (-4.6, -0.7)]
    behind(m, "Costas", TINTA, [(1.35 * a, 1.5 * b) for a, b in wide])
    for s in (-1, 1):
        behind(m, "OlhoCostas", CREME, [(s * 3.3 + 1.42 * a, 0.3 + 1.08 * b) for a, b in disc(1, 12)], z=0.24, fat=0.08)
    # o ladrão, debruçado por cima do letreiro
    y, z = 22.5, 0.35
    m.sphere("Rosto", PELE, 2.25, pos=(0, y, z), scale=(1.06, 0.95, 0.95), segments=16, rings=10)
    m.add("Mascara", TINTA, shape_sleeve, lp.place((0, y, z), scale=(1.075, 0.965, 0.965)), segments=16,
          profile=[(2.2, -0.46), (2.27, -0.3), (2.27, 0.35), (2.2, 0.55)])
    eyes(m, 0.0, y + 0.12, z - 2.1, 0.62, 0.88, look=0.16)
    m.sphere("Nariz", PELE2, 0.5, pos=(0, y - 0.62, z - 2.15), scale=(1.15, 0.85, 0.8), segments=10, rings=6)
    m.dome("Gorro", VERMELHO, 2.42, 2.1, pos=(0, y + 0.72, z), scale=(1.03, 1, 0.97), segments=16, rings=4)
    m.torus("Barra", VERMELHO2, 2.32, 0.42, pos=(0, y + 0.78, z), scale=(1.03, 1, 0.97), segments=16, tube_segments=6)
    m.sphere("Pompom", CREME, 0.62, pos=(0, y + 2.95, z), segments=10, rings=7)
    for s in (-1, 1):  # as luvas, agarradas no letreiro
        for k in range(4):
            x = s * (4.15 + 0.62 * (k - 1.5))
            m.tube("Luva", TINTA, [(x, HEADER_Y + 1.95, 0.4), (x, HEADER_Y + 2.02, -0.75), (x, HEADER_Y + 1.35, -1.5)], [0.36, 0.36, 0.31], segments=6, cap_rings=1)
    sack(m, -10.3, -1.9)
    # o pé de cabra, encostado do outro lado
    m.tube("Ferro", VERMELHO, [(10.2, 0.3, -2.4), (10.55, 2.2, -2.05), (10.95, 5.6, -1.45), (11.0, 6.3, -1.35), (10.75, 6.85, -1.35), (10.2, 6.95, -1.4), (9.75, 6.6, -1.45)],
           [0.2, 0.26, 0.26, 0.26, 0.26, 0.25, 0.14], segments=8, cap_rings=2)
    return m


# ---------------------------------------------------------------------------- o tempo de jogo: o despertador

def gear(m, color, x, y, z, r, teeth, depth):
    out = []
    for k in range(teeth):
        for d, rr in ((-0.32, 0.8), (-0.2, 1.0), (0.2, 1.0), (0.32, 0.8)):
            a = 2 * math.pi * (k + d) / teeth
            out.append((r * rr * math.cos(a), r * rr * math.sin(a)))
    m.prism("Engrenagem", color, out, depth, pos=(x, y, z), plane="XY")
    m.dome("Eixo", OURO, r * 0.36, r * 0.24, pos=(x, y, z - depth / 2), rot=(-90, 0, 0), segments=10, rings=2)


def tempo():
    m = model("PainelTempo")
    frame(m, TURQ, NOITE)
    header(m, NOITE, LARANJA, 0.45)
    base(m, NOITE, TURQ2)
    behind(m, "Costas", CREME, disc(4.4, 24))
    for k in range(4):
        a = math.pi / 2 * k
        behind(m, "HoraCostas", NOITE, disc(0.42, 8, 3.5 * math.cos(a), 3.5 * math.sin(a)), z=0.24, fat=0.08)
    for a, long, fat in ((2.1, 2.1, 0.3), (0.9, 3.1, 0.22)):
        c, s = math.cos(a), math.sin(a)
        behind(m, "HoraCostas", NOITE, [(-fat * s, fat * c), (fat * s, -fat * c), (long * c + fat * 0.5 * s, long * s - fat * 0.5 * c), (long * c - fat * 0.5 * s, long * s + fat * 0.5 * c)], z=0.24, fat=0.1)
    behind(m, "PinoCostas", LARANJA, disc(0.5, 10), z=0.34, fat=0.1)
    # o despertador, atrás do letreiro
    for x, y, turn in [(s * LINE[0], y, 90) for s in (-1, 1) for y in (5.8, 8.6, 11.4, 14.2)] + [(x, SCREEN_Y - LINE[1], 0) for x in (-5.6, -2.8, 0, 2.8, 5.6)]:
        m.slab("Risco", CREME, box(0.18, 0.45, 0.18, 2), 0.3, pos=(x, y, -0.9), rot=(0, 0, turn), plane="XY")  # os minutos, na moldura
    y, z = 22.75, 0.35
    m.cylinder("Relogio", TURQ, 1.9, 2.5, pos=(0, y, z), axis="Z", segments=20, bevel=0.3)
    m.torus("Aro", OURO, 2.22, 0.27, pos=(0, y, z - 0.95), rot=(90, 0, 0), segments=20, tube_segments=6)
    m.cylinder("Mostrador", CREME, 0.12, 2.1, pos=(0, y, z - 0.95), axis="Z", segments=20)
    for k in range(12):
        a = math.radians(30 * k)
        big = k % 3 == 0
        m.dome("Hora", NOITE if big else TURQ2, 0.17 if big else 0.1, 0.08, pos=(1.68 * math.sin(a), y + 1.68 * math.cos(a), z - 1.0), rot=(-90, 0, 0), segments=6, rings=1)
    for a, long, fat in ((-58, 1.0, 0.17), (38, 1.45, 0.13)):
        r = math.radians(a)
        m.sweep("Ponteiro", NOITE, [(0, y, z - 1.08), (long * -math.sin(r), y + long * math.cos(r), z - 1.08)], [fat, fat * 0.6], segments=6)
    m.dome("Ponteiro", LARANJA, 0.27, 0.2, pos=(0, y, z - 1.05), rot=(-90, 0, 0), segments=10, rings=2)
    for s in (-1, 1):  # os dois sinos, o martelinho e a alça
        m.dome("Sino", OURO, 1.12, 0.95, pos=(s * 1.65, y + 2.12, z), rot=(0, 0, -s * 34), segments=14, rings=3)
        m.sphere("Sino", OURO2, 0.24, pos=(s * 2.2, y + 2.98, z), segments=8, rings=5)
    m.sweep("Martelo", ACO2, [(0, y + 2.3, z), (0, y + 3.2, z)], 0.13, segments=6)
    m.sphere("Martelo", ACO, 0.36, pos=(0, y + 3.3, z), segments=8, rings=6)
    # a ampulheta, do lado esquerdo de quem olha
    x, zz = 11.0, -1.7
    for yy in (0.0, 4.35):
        m.cylinder("Madeira", MADEIRA, 0.45, 1.22, pos=(x, yy + 0.225, zz), segments=14, bevel=0.12)
    m.add("Vidro", VIDRO, shape_sleeve, lp.place((x, 0.42, zz)), segments=14, profile=[(0.82, 0.0), (0.92, 0.5), (0.72, 1.15), (0.2, 1.85), (0.2, 2.1), (0.72, 2.8), (0.92, 3.45), (0.82, 3.95)])
    m.add("Areia", AREIA, shape_sleeve, lp.place((x, 0.42, zz)), segments=14, profile=[(0.86, 0.02), (0.97, 0.45), (0.86, 0.95), (0.5, 1.2), (0, 1.3)])
    for k in range(3):
        a = math.radians(90 + 120 * k)
        px, pz = x + 1.0 * math.cos(a), zz + 1.0 * math.sin(a)
        m.sweep("Madeira", MADEIRA, [(px, 0.4, pz), (px, 4.4, pz)], 0.13, segments=6, caps=False)
    # as engrenagens, do outro
    gear(m, LARANJA, -11.0, 1.8, -1.3, 1.65, 10, 0.7)
    gear(m, OURO2, -11.15, 4.35, -1.15, 1.15, 8, 0.6)
    return m


# ---------------------------------------------------------------------------- as quadrilhas: o bando e as bandeiras

def flag(m, s, cloth, band):
    """Uma bandeira inclinada para fora, com o pano ondulado; s = o lado."""
    foot, top = (s * 4.7, 18.6, 0.75), (s * 7.3, 25.0, 0.75)
    m.tube("Mastro", MADEIRA, [foot, top], 0.2, segments=8, cap_rings=1)
    m.sphere("Ponta", OURO, 0.4, pos=(top[0] + s * 0.1, top[1] + 0.3, top[2]), segments=10, rings=6)
    ax, ay = (top[0] - foot[0]), (top[1] - foot[1])
    n = math.hypot(ax, ay)
    ax, ay = ax / n, ay / n  # o rumo do mastro
    cols, rows_ = 6, 4
    for name, color, r0, r1 in (("Pano", cloth, 0, 2), ("Faixa", band, 2, 3), ("Pano", cloth, 3, rows_)):
        front, back = [], []
        for r in (r0, r1):
            down = 0.25 + 3.5 * r / rows_
            for c in range(cols):
                t = c / (cols - 1)
                bx, by = top[0] - ax * down, top[1] - ay * down
                wave = 0.34 * math.sin(t * 5.2 + r * 0.35) * min(1, t * 2)
                x = bx + s * 4.6 * t
                y = by - 0.75 * t * t + 0.16 * math.sin(t * 5.2)
                front.append((x, y, top[2] + wave - 0.09))
                back.append((x, y, top[2] + wave + 0.09))
        m.add(name, color, shape_cloth, front=front, back=back, cols=cols)


def shape_cloth(bm, front, back, cols):
    """Duas fileiras de pontos (de cima e de baixo) da frente e do verso de um pano, fechadas nas quatro beiradas."""
    f = [bm.verts.new(p) for p in front]
    b = [bm.verts.new(p) for p in back]
    for k in range(cols - 1):
        bm.faces.new((f[k], f[k + 1], f[cols + k + 1], f[cols + k]))
        bm.faces.new((b[k + 1], b[k], b[cols + k], b[cols + k + 1]))
        bm.faces.new((f[k + 1], f[k], b[k], b[k + 1]))
        bm.faces.new((f[cols + k], f[cols + k + 1], b[cols + k + 1], b[cols + k]))
    bm.faces.new((f[0], f[cols], b[cols], b[0]))
    bm.faces.new((f[2 * cols - 1], f[cols - 1], b[cols - 1], b[2 * cols - 1]))


def mask(m, x, y, z, r, scale=(1, 1, 1), low=-0.2, high=0.3):
    m.add("Mascara", TINTA, shape_sleeve, lp.place((x, y, z), scale=tuple(v * 1.03 for v in scale)), segments=14,
          profile=[(r * math.sqrt(1 - low * low), r * low), (r, r * (low + high) / 2), (r * math.sqrt(1 - high * high), r * high)])


def quadrilha():
    m = model("PainelQuadrilha")
    frame(m, ROXO, ROXO2)
    header(m, LARANJA, ROXO2, 0.3)
    for s in (-1, 1):  # as pontas da faixa, dobradas para trás do letreiro
        x0, x1, y0, y1 = 6.6, 10.6, HEADER_Y - 1.85, HEADER_Y + 1.15
        m.slab("Dobra", LARANJA2, [(s * a, b) for a, b in ((x0, y0), (x1, y0), (x1 - 1.0, (y0 + y1) / 2), (x1, y1), (x0, y1))][::s], 0.5, pos=(0, 0, -0.75), plane="XY", bevel=0.12, segments=1)
    base(m, ROXO2, LARANJA2)
    for s, cloth, band in ((1, AMARELO, VERMELHO), (-1, AZUL, AMARELO)):
        flag(m, s, cloth, band)
    behind(m, "Costas", AMARELO, [(-3.8, -2.0), (3.8, -2.0), (4.6, 2.4), (2.0, 0.4), (0, 3.3), (-2.0, 0.4), (-4.6, 2.4)][::1])
    for x, y in ((-4.6, 2.6), (0, 3.5), (4.6, 2.6)):
        behind(m, "Costas", AMARELO, disc(0.62, 10, x, y))
    # a capivara, no meio: a chefe
    x, y, z = 0.0, 22.35, 0.2
    m.sphere("Pelo", PELO, 2.0, pos=(x, y, z), scale=(1.0, 0.98, 0.92), segments=14, rings=9)
    m.capsule("Focinho", PELO2, 0.75, 0.86, pos=(x, y - 0.72, z - 1.55), rot=(0, 0, 90), scale=(0.86, 1, 0.8), segments=10, rings=2)
    for s in (-1, 1):
        m.sphere("Orelha", PELO2, 0.48, pos=(x + s * 1.35, y + 1.6, z + 0.1), scale=(0.9, 1, 0.6), segments=8, rings=5)
        m.sphere("Narina", TINTA, 0.13, pos=(x + s * 0.32, y - 0.42, z - 2.22), segments=6, rings=4)
    mask(m, x, y, z, 2.0, (1.0, 0.98, 0.92), low=0.02, high=0.46)
    eyes(m, x, y + 0.5, z - 1.78, 0.46, 0.72, look=-0.1)
    # o gato, à direita de quem olha
    x, y, z = -3.75, 21.95, 0.15
    m.sphere("Gato", LARANJA, 1.6, pos=(x, y, z), scale=(1.1, 0.95, 0.9), segments=12, rings=8)
    for s in (-1, 1):
        m.lathe("Gato", LARANJA, [(0.62, 0), (0.42, 0.55), (0.12, 1.05), (0, 1.12)], pos=(x + s * 0.98, y + 1.0, z), rot=(0, 0, -s * 22), scale=(1, 1, 0.55), segments=6)
        m.sphere("Bochecha", CREME, 0.42, pos=(x + s * 0.3, y - 0.55, z - 1.28), scale=(1, 0.75, 0.7), segments=8, rings=4)
    m.sphere("Narina", ROSA, 0.17, pos=(x, y - 0.32, z - 1.52), segments=6, rings=3)
    mask(m, x, y, z, 1.6, (1.1, 0.95, 0.9), low=-0.06, high=0.44)
    eyes(m, x, y + 0.3, z - 1.42, 0.4, 0.62, look=0.09)
    # o pombo, à esquerda
    x, y, z = 3.75, 21.95, 0.15
    m.sphere("Pombo", CINZA, 1.5, pos=(x, y + 0.1, z), scale=(1.0, 1.05, 0.95), segments=12, rings=8)
    m.torus("Pescoco", TURQ2, 1.25, 0.34, pos=(x, y - 1.05, z), segments=12, tube_segments=5)
    m.lathe("Bico", OURO2, [(0.36, 0), (0.28, 0.45), (0.1, 0.9), (0, 0.95)], pos=(x, y - 0.25, z - 1.3), rot=(-100, 0, 0), scale=(1, 1, 0.8), segments=8)
    m.tube("Pombo", CINZA2, [(x, y + 1.5, z), (x + 0.1, y + 2.0, z + 0.15), (x + 0.42, y + 2.25, z + 0.3)], [0.28, 0.2, 0.08], segments=6, cap_rings=1)
    mask(m, x, y + 0.1, z, 1.5, (1.0, 1.05, 0.95), low=0.0, high=0.5)
    eyes(m, x, y + 0.5, z - 1.36, 0.4, 0.58, look=-0.09)
    # o radinho, no pé, do lado direito de quem olha
    x, z = -10.0, -1.9
    m.slab("Radio", VERMELHO, box(1.95, 1.1, 0.4, 3, cx=x, cy=1.2), 1.3, pos=(0, 0, z), plane="XY", bevel=0.16, segments=1)
    for s in (-1, 1):
        m.add("Caixa", TINTA, shape_sleeve, lp.place((x + s * 1.05, 1.05, z - 0.62), (-90, 0, 0)), segments=12, profile=[(0.76, 0.0), (0.72, 0.16), (0.46, 0.16), (0, 0.06)])
        m.dome("Cone", AMARELO, 0.24, 0.16, pos=(x + s * 1.05, 1.05, z - 0.67), rot=(-90, 0, 0), segments=8, rings=2)
    m.slab("Fita", CREME, box(0.55, 0.24, 0.12, 2, cx=x, cy=1.95), 0.14, pos=(0, 0, z - 0.68), plane="XY")
    m.sweep("Alca", TINTA, [(x - 1.4, 2.2, z), (x - 1.15, 2.85, z), (x + 1.15, 2.85, z), (x + 1.4, 2.2, z)], 0.15, segments=6, caps=False)
    # e a lata de tinta, do outro
    x, z = 10.4, -1.9
    m.add("Lata", TURQ, shape_sleeve, lp.place((x, 0, z)), segments=12, profile=[(0.8, 0.0), (0.86, 0.12), (0.86, 2.2), (0.62, 2.5), (0.3, 2.62), (0, 2.62)])
    m.add("Rotulo", AMARELO, shape_sleeve, lp.place((x, 0, z)), segments=12, profile=[(0.875, 0.7), (0.885, 0.75), (0.885, 1.5), (0.875, 1.55)])
    m.cylinder("Bico2", CREME, 0.5, 0.28, pos=(x, 2.8, z), segments=10, bevel=0.06)
    return m


def build():
    return [ricos(), ladroes(), tempo(), quadrilha()]


if __name__ == "__main__":
    lp.run(build)
