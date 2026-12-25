"""O Arcade por dentro: um fliperama de 1989, escuro, aceso só pelas telas, pelo equalizador e por um fio de néon. O quadro está no SalasPincel.py.

  SalaArcade    as paredes de cantos redondos com o vinil canelado, o equalizador de três cores, o teto que é um disco de vinil, o carpete de planetas
                e zigue-zagues, os dois quadros de pontinhos, as quatro máquinas gordas (o volante da capivara, a dança do gato, a nave do pombo e
                a pescaria), a prateleira de pelúcias e o pombo preso dentro da máquina de garra
  MesaoArcade   o balcão: uma fita cassete gigante, com a fita mastigada e o lápis de rebobinar em cima
  VivoArcade    o globo de espelhos, pendurado no meio do disco (o rótulo Globo gira)

Rodar: python3 avenida/art/blender/build_all.py SalaArcade"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
from SalasPincel import (  # noqa: E402
    ALIVE_TRIS, C, COUNTER_TRIS, GLASS, METAL, NEON, ROOM_TRIS, TURN, X, Z0, Z1, frame, grid, level, loft, lump, model, oval, painted, puff, rail, rect,
    ribbon, ring, soft, spread, turned, wall)

# três principais (anil, magenta e ciano) e o amarelo de destaque; cada cor é uma peça a mais para o celular desenhar
NIGHT, INDIGO, INDIGO_L, PLUM = C("2F2C66"), C("4B4796"), C("7A74D2"), C("7A3B92")
MAGENTA, CYAN, YELLOW, ORANGE = C("E0468F"), C("35C2CF"), C("FFC53D"), C("FF7A45")
CREAM, INK, CHROME = C("FFF0DC"), C("231F3D"), C("C9CEDC")
GREY, BROWN, SKY = C("8F9BB8"), C("B9794A"), C("3E63AE")
# o que acende: cores escuras de propósito, para a luz não estourar
SCREEN, G_CYAN, G_YELLOW, G_PINK = C("1C366F"), C("23707F"), C("94692B"), C("862E58")
BALL = (0.0, 10.25, 11.0)  # o meio do globo de espelhos

# ------------------------------------------------------------------------------------------------- as paredes
R = 1.8  # o raio dos dois cantos do fundo: com mais do que isto o boneco entra na parede
SIDE, BEND, BACK = Z1 - R - Z0, TURN / 4 * R, 2 * (X - R)
ROUND = 2 * (SIDE + BEND) + BACK
_HALF = [0.0, SIDE] + [SIDE + BEND * i / 4 for i in range(1, 5)]
STOPS = _HALF + [ROUND - s for s in _HALF[::-1]]


def turn(s, d=0.0):
    """O ponto (x, z) a d da parede, andados s studs por ela: da porta, pela esquerda de quem entra, pelo fundo e de volta pela direita."""
    if s > ROUND / 2:
        x, z = turn(ROUND - s, d)
        return -x, z
    if s <= SIDE:
        return X - d, Z0 + s
    if s < SIDE + BEND:
        a = (s - SIDE) / R
        return X - R + (R - d) * math.cos(a), Z1 - R + (R - d) * math.sin(a)
    return X - R - (s - SIDE - BEND), Z1 - d


def back_of(x):
    """Quantos studs de parede até o ponto x da parede do fundo."""
    return SIDE + BEND + X - R - x


def course(k, label, color, profile, mat="", stops=STOPS):
    """A mesma moldura em volta das três paredes, sem quina nos cantos: profile [(y, distância da parede), ...] de baixo para cima."""
    grid(k, label, color, [[(x, y, z) for x, z in (turn(s, d) for s in stops)] for y, d in profile], mat)


HIDDEN = ((back_of(13.4), back_of(8.6)), (back_of(-9.4), back_of(-12.6)), (16.4, 21.0), (ROUND - 21.6, ROUND - 19.6))  # atrás das máquinas


def shell(k):
    """As três paredes: o vinil canelado com o friso cromado, as almofadas grandes, o fio de néon e a curva para o teto."""
    course(k, "Parede", NIGHT, [(0.4, 0.04), (11.2, 0.04)])
    n = 76
    loops = []
    for i in range(n):
        s0, s1 = ROUND * i / n, ROUND * (i + 1) / n
        if any(a < s0 and s1 < b for a, b in HIDDEN):
            continue
        (ax, az), (bx, bz) = turn(s0, 0.44 if i % 2 else 0.14), turn(s1, 0.14 if i % 2 else 0.44)
        loops.append([(ax, 0.0, az), (bx, 0.0, bz), (bx, 3.2, bz), (ax, 3.2, az)])
    k.faces("Vinil", PLUM, loops)
    course(k, "Rodape", INK, [(0.0, 0.64), (0.34, 0.58), (0.62, 0.45)])  # a borda na frente das pregas do vinil: a linha sai reta
    course(k, "Friso", CHROME, [(3.16, 0.15), (3.2, 0.58), (3.48, 0.58), (3.62, 0.1)], METAL)
    course(k, "Neon", G_PINK, [(10.56, 0.3), (10.64, 0.46), (10.73, 0.3)], NEON)
    course(k, "Sanca", INDIGO, [(10.95, 0.1), (11.05, 0.5), (11.45, 0.95), (11.92, 1.9)])
    for side, spots in (("esquerda", ((3.1, 3.6), (16.4, 4.4), (21.3, 4.6))), ("direita", ((-3.1, 3.6), (-16.4, 4.4), (-21.3, 4.6))),
                        ("fundo", ((-9.4, 9.2), (9.4, 9.2)))):
        for x, w in spots:
            puff(wall(k, side), "Almofada", INDIGO, soft(rect(w, 5.9, x, 7.05), 0.8, 1 if side == "fundo" else 2), 0.05, 0.34, 0.26)


def pixels(p, art, colors, c):
    """Um desenho de pontinhos em relevo, no meio do pincel: art = linhas de letras, colors[letra] = a cor; os pontos vizinhos viram um só."""
    w, h = max(map(len, art)), len(art)
    runs = {}
    for j, row in enumerate(art):
        i = 0
        while i < len(row):
            n = 1
            while i + n < len(row) and row[i + n] == row[i]:
                n += 1
            if row[i] != ".":
                x0, y0 = (i - w / 2) * c, (h / 2 - j - 1) * c
                runs.setdefault(row[i], []).append([(x0, y0, 0), (x0 + n * c, y0, 0), (x0 + n * c, y0 + c, 0), (x0, y0 + c, 0)])
            i += n
    for ch, loops in runs.items():
        p.faces("Pontinhos", colors[ch], loops)


PIGEON = ("...GGG......",
          "..GGGGG.....",
          "..KKKKK.....",
          "YYKWKWK.....",
          "YYGGGGG.....",
          "..CCMMMGG...",
          "..GGGGGGGGG.",
          "..GGGGDDDGGG",
          "...GGGGDDDGG",
          "....GGGGG...",
          ".....O.O....",
          "....OO.OO...")
CAPYBARA = (".........OO...",
            "........OOOO..",
            "........OOOO..",
            ".......BB..B..",
            ".......BBBBBB.",
            ".......BKKKKKK",
            ".BBBBBBBBKWKWB",
            "BBBBBBBBBBBBBB",
            "BBBBBBBBBBBBBK",
            "BBBBBBBBBBBB..",
            "BBBBBBBBBB....",
            ".BB.BB..BB....",
            ".KK.KK..KK....")


def pictures(k):
    """Os dois quadros de pontinhos, um atrás de cada pedestal: o pombo de um lado e a capivara com a mexerica na cabeça do outro."""
    colors = dict(G=GREY, K=INK, W=CREAM, Y=YELLOW, C=CYAN, M=MAGENTA, D=INDIGO, O=ORANGE, B=BROWN)
    for side, x, art, edge in (("esquerda", 9.5, PIGEON, CYAN), ("direita", -9.5, CAPYBARA, MAGENTA)):
        q = wall(k, side).at((x, 7.05, 0))
        q.decal("Quadro", SKY, soft(rect(7.6, 5.9), 0.8, 2), z=0.12)
        frame(q, "Moldura", edge, soft(rect(7.9, 6.2), 0.9, 2), soft(rect(7.2, 5.5), 0.6, 2), 0.05, 0.42, back=0.12)
        pixels(q.at((0, 0, 0.16)), art, colors, 0.4)


BARS = (3, 5, 4, 7, 9, 6, 8, 5, 7, 4, 2)


def equalizer(k):
    """O equalizador do meio da parede do fundo: onze colunas, três cores pela altura; o que está apagado também aparece, escuro."""
    q = wall(k, "fundo").at((0, 7.7, 0))
    q.decal("Painel", INK, soft(rect(8.0, 5.5), 0.6, 1), z=0.2)
    frame(q, "Moldura", INDIGO_L, soft(rect(8.5, 6.0), 0.8, 2), soft(rect(7.8, 5.3), 0.6, 2), 0.04, 0.5, back=0.2)
    px, py = 0.67, 0.53
    for n, color, mat in ((0, G_CYAN, NEON), (4, G_YELLOW, NEON), (7, G_PINK, NEON), (99, NIGHT, "")):
        loops = []
        for i, tall in enumerate(BARS):
            for j in range(9):
                lit = 99 if j >= tall else 7 if j >= 7 else 4 if j >= 4 else 0
                if lit == n:
                    x, y = (i - 5) * px, (j - 4) * py
                    loops.append([(x - 0.25, y - 0.16, 0.24), (x + 0.25, y - 0.16, 0.24), (x + 0.25, y + 0.16, 0.24), (x - 0.25, y + 0.16, 0.24)])
        q.faces("Luz", color, loops, mat)


# ------------------------------------------------------------------------------------------------- o teto e o piso
def ceiling(k):
    """O teto: um disco de vinil gigante, com os sulcos, o selo no meio (é dele que desce o globo) e as ondas do som em volta."""
    k.faces("Teto", INDIGO, [[(-X, 11.95, Z0), (X, 11.95, Z0), (X, 11.95, Z1), (-X, 11.95, Z1)]])
    down = k.at((BALL[0], 11.93, BALL[2]), (90, 0, 0))  # x = x, y = z da sala, +z para baixo
    n = 24
    circle = lambda r: oval(r, r, n)
    edge, lip = circle(7.9), circle(7.6)
    down.faces("Disco", NIGHT, [[(*edge[i], 0.0), (*edge[(i + 1) % n], 0.0), (*lip[(i + 1) % n], 0.26), (*lip[i], 0.26)] for i in range(n)])
    down.decal("Disco", NIGHT, lip, z=0.26)
    for r in (6.8, 5.6, 4.4):
        ring(down, "Sulco", INDIGO, circle(r), circle(r - 0.18), 0.29)
    down.decal("Selo", MAGENTA, oval(2.8, 2.8, 18), z=0.3)
    ring(down, "Selo", YELLOW, oval(2.5, 2.5, 18), oval(2.2, 2.2, 18), 0.33)
    for r in (9.7, 11.7):  # as ondas do som, aparadas na parede da porta
        a = math.asin(min(1.0, (BALL[2] - Z0 - 0.3) / r))
        pts = [-a + (math.pi + 2 * a) * i / 18 for i in range(19)]
        o, n_ = [[(q * math.cos(t), q * math.sin(t), 0.03) for t in pts] for q in (r + 0.14, r - 0.14)]
        down.faces("Onda", NIGHT, [[o[i], o[i + 1], n_[i + 1], n_[i]] for i in range(18)])


def planet(q, r, body, belt, shade):
    """Um planeta pintado no carpete (o pincel deitado: +z para cima): a bola, a sombra e o anel, que só some atrás dela."""
    n, m = (18, 18) if r > 1.3 else (12, 13)  # o da entrada, no pé de quem chega, é mais redondo
    q.decal("Carpete", body, oval(r, r, n), z=0.06)
    side = [math.radians(-75 + 30 * i) for i in range(6)]
    inner = [(r * 0.55 * math.cos(t) + r * 0.12, r * 0.97 * math.sin(t)) for t in side[::-1]]
    q.decal("Carpete", shade, [(r * math.cos(t), r * math.sin(t)) for t in side] + inner, z=0.085)
    a = [math.radians(124 + 292 * i / m) for i in range(m + 1)]
    far, near = [[(u * r * math.cos(t), v * r * math.sin(t), 0.11) for t in a] for u, v in ((1.9, 0.6), (1.5, 0.38))]
    q.faces("Carpete", belt, [[far[i], far[i + 1], near[i + 1], near[i]] for i in range(m)])


PLANETS = ((0.2, 10.4, 1.35, 16), (-6.6, 5.2, 1.0, -24), (6.9, 5.6, 1.05, 28), (-13.4, 4.4, 1.2, 14), (13.4, 4.2, 1.1, -20), (-8.4, 14.2, 1.15, 28),
           (8.6, 14.4, 1.2, -26), (-6.6, 21.0, 1.0, 16), (6.6, 21.2, 1.0, -22))
ZIGS = ((3.4, 3.4, 20), (-4.6, 9.6, -35), (-10.0, 3.0, 60), (10.0, 2.8, -15), (4.9, 9.4, 40), (-3.6, 3.0, 10), (-12.2, 14.4, 80), (12.4, 14.2, 65),
        (-15.0, 9.6, 85), (15.2, 9.2, 95), (3.6, 18.6, 5), (-3.8, 18.4, -20))


def floor(k):
    """O carpete: a noite, com planetas de anel, zigue-zagues e estrelas."""
    k.flat("Carpete", NIGHT, [(-X, Z0), (X, Z0), (X, Z1), (-X, Z1)], y=0.02)
    combos = ((MAGENTA, CYAN, PLUM), (CYAN, YELLOW, INDIGO), (YELLOW, MAGENTA, ORANGE))
    for i, (x, z, r, a) in enumerate(PLANETS):
        planet(k.at((x, 0, z), (-90, a, 0)), r, *combos[i % 3])
    for i, (x, z, a) in enumerate(ZIGS):
        q = k.at((x, 0, z), (-90, a, 0))
        ribbon(q, "Carpete", (CYAN, MAGENTA, YELLOW)[i % 3], [(-1.5 + 0.6 * j, 0.36 if j % 2 else -0.36) for j in range(6)], 0.24, 0.06)

    def free(x, z):
        return (all(math.hypot(x - p[0], z - p[1]) > p[2] * 1.9 + 0.5 for p in PLANETS) and all(math.hypot(x - p[0], z - p[1]) > 2.1 for p in ZIGS)
                and not (abs(x) < 6 and 12.6 < z < 17.2) and all(math.hypot(x - a, z - b) > 2.4 for a, b in ((-10.5, 9.5), (10.5, 9.5), (0, 20.5)))
                and not (abs(x) > 13.8 and 15.5 < z))
    for i, (x, z) in enumerate(spread(22, (-15.6, 15.6, 1.8, 23.2), 2.3, 5, free)):
        r = 0.42 if i % 3 else 0.62
        pts = [((r if j % 2 == 0 else r * 0.3) * math.cos(TURN * j / 8), (r if j % 2 == 0 else r * 0.3) * math.sin(TURN * j / 8)) for j in range(8)]
        k.at((x, 0, z), (-90, 17 * i, 0)).decal("Carpete", (CREAM, YELLOW, CYAN)[i % 3], pts, z=0.06)


# ------------------------------------------------------------------------------------------------- as telas
def screen(q, label, y, z, w, h, edge=INK):
    """A tela de uma máquina: a moldura e o fundo aceso. Devolve o pincel do meio dela, para desenhar em cima."""
    p = q.at((0, y, z))
    p.decal(label, SCREEN, soft(rect(w, h), 0.22, 1), z=0.02, mat=NEON)
    frame(p, label, edge, soft(rect(w + 0.4, h + 0.4), 0.4, 1), soft(rect(w - 0.04, h - 0.04), 0.22, 1), -0.02, 0.2, back=0.02)
    return p


def eyes(p, y, dx, r, z, look=(0.0, 0.0)):
    for s in (-1, 1):
        p.decal("Desenho", CREAM, oval(r, r, 8, s * dx, y), z=z)
        p.decal("Desenho", INK, oval(r * 0.5, r * 0.5, 6, s * dx + look[0], y + look[1]), z=z + 0.02)


def driver(p):
    """A capivara de capacete no volante, com o pôr do sol listrado atrás."""
    p.decal("Desenho", G_YELLOW, oval(0.78, 0.78, 14, 0, 0.12), z=0.03, mat=NEON)
    for y, h in ((-0.12, 0.05), (-0.3, 0.08), (-0.5, 0.1)):
        p.decal("Desenho", SCREEN, rect(1.7, h, 0, y), z=0.04, mat=NEON)
    p.decal("Desenho", PLUM, [(-0.88, -1.02), (0.88, -1.02), (0.88, -0.62), (-0.88, -0.62)], z=0.05)
    head = soft([(-0.4, 0.42), (0.4, 0.42), (0.48, 0.0), (0.5, -0.46), (-0.5, -0.46), (-0.48, 0.0)], 0.16, 1)
    for s in (-1, 1):
        p.decal("Desenho", BROWN, oval(0.13, 0.15, 7, s * 0.44, 0.36), z=0.07)
    p.decal("Desenho", BROWN, head, z=0.08)
    p.decal("Desenho", INK, soft(rect(1.0, 0.26, 0, 0.12), 0.08, 1), z=0.1)
    eyes(p, 0.12, 0.23, 0.12, 0.12, (0.03, 0.0))
    p.decal("Desenho", INK, soft(rect(0.44, 0.16, 0, -0.16), 0.07, 1), z=0.1)
    ribbon(p, "Desenho", INK, [(-0.2, -0.32), (0.0, -0.38), (0.24, -0.28)], 0.05, 0.1)
    cap = [(0.5 * math.cos(math.radians(g)), 0.3 + 0.5 * math.sin(math.radians(g))) for g in range(0, 181, 30)]
    p.decal("Desenho", MAGENTA, cap, z=0.12)
    p.decal("Desenho", CREAM, [(-0.09, 0.32), (0.09, 0.32), (0.08, 0.79), (-0.08, 0.79)], z=0.14)
    wheel = [(0.52 * math.cos(TURN * i / 12), -0.86 + 0.3 * math.sin(TURN * i / 12)) for i in range(7)]
    ribbon(p, "Desenho", CYAN, wheel, 0.12, 0.13)


def singer(p):
    """O gato de fone de ouvido, com as notas e as barrinhas da música."""
    head = [(-0.62, -0.3), (-0.4, -0.62), (0.4, -0.62), (0.62, -0.3), (0.66, 0.1), (0.62, 0.66), (0.26, 0.38), (-0.26, 0.38), (-0.62, 0.66), (-0.66, 0.1)]
    p.decal("Desenho", ORANGE, [(x, y + 0.08) for x, y in head], z=0.06)
    p.decal("Desenho", INK, soft(rect(1.3, 0.3, 0, 0.1), 0.1, 1), z=0.08)
    eyes(p, 0.1, 0.29, 0.14, 0.1, (0.0, 0.03))
    p.decal("Desenho", MAGENTA, [(-0.08, -0.14), (0.08, -0.14), (0, -0.24)], z=0.09)
    ribbon(p, "Desenho", INK, [(-0.2, -0.32), (-0.1, -0.38), (0.0, -0.3), (0.1, -0.38), (0.2, -0.32)], 0.05, 0.09)
    arc = [(0.78 * math.cos(math.radians(g)), 0.12 + 0.78 * math.sin(math.radians(g))) for g in range(180, -1, -30)]
    ribbon(p, "Desenho", CYAN, arc, 0.12, 0.07)
    for s in (-1, 1):
        p.decal("Desenho", MAGENTA, soft(rect(0.26, 0.56, s * 0.76, 0.06), 0.1, 1), z=0.12)
    for i, h in enumerate((0.16, 0.3, 0.22, 0.38, 0.26, 0.14)):
        x = -0.65 + 0.26 * i
        p.decal("Desenho", G_CYAN, [(x - 0.09, -1.02), (x + 0.09, -1.02), (x + 0.09, -1.02 + h), (x - 0.09, -1.02 + h)], z=0.04, mat=NEON)


def astronaut(p):
    """O pombo astronauta, no meio das estrelas."""
    for x, y, r in ((-0.6, 0.36, 0.09), (0.56, 0.5, 0.12), (0.66, -0.34, 0.08), (-0.5, -0.56, 0.1)):
        p.decal("Desenho", G_YELLOW, [(x - r, y), (x, y - r), (x + r, y), (x, y + r)], z=0.03, mat=NEON)
    p.decal("Desenho", GREY, oval(0.42, 0.46, 12, 0, 0.0), z=0.05)
    p.decal("Desenho", INK, soft(rect(0.84, 0.24, 0, 0.12), 0.08, 1), z=0.07)
    eyes(p, 0.12, 0.2, 0.12, 0.09)
    p.decal("Desenho", YELLOW, [(-0.13, -0.04), (0.13, -0.04), (0.0, -0.3)], z=0.1)
    hoop = oval(0.6, 0.6, 14)
    ribbon(p, "Desenho", CREAM, hoop + hoop[:1], 0.1, 0.06)


def lake(p):
    """A tela da pescaria: o peixe de olho no anzol."""
    p.decal("Desenho", INDIGO, [(-0.95, -0.66), (0.95, -0.66), (0.6, -0.95), (-0.6, -0.95)], z=0.03)
    body = [(-0.7, -0.05), (-0.45, -0.3), (0.0, -0.38), (0.36, -0.12), (0.72, -0.4), (0.66, -0.05), (0.72, 0.3), (0.36, 0.02), (0.0, 0.28), (-0.45, 0.2)]
    p.decal("Desenho", YELLOW, [(x + 0.14, y - 0.16) for x, y in body], z=0.05)
    p.decal("Desenho", CREAM, oval(0.13, 0.13, 8, -0.28, -0.12), z=0.07)
    p.decal("Desenho", INK, oval(0.07, 0.07, 6, -0.32, -0.1), z=0.09)
    ribbon(p, "Desenho", CREAM, [(-0.72, 0.95), (-0.72, 0.2), (-0.8, 0.06), (-0.92, 0.1), (-0.94, 0.24)], 0.06, 0.05)
    for x, y, r in ((0.1, 0.42, 0.08), (0.3, 0.62, 0.11), (0.62, 0.52, 0.07)):
        p.decal("Desenho", G_CYAN, oval(r, r, 6, x, y), z=0.03, mat=NEON)


# ------------------------------------------------------------------------------------------------- as quatro máquinas
def racer(k, z):
    """O volante: um carrinho gordo de brinquedo de frente para a tela. O pincel: +z para a porta, +x para dentro da sala."""
    q = wall(k, "esquerda").at((z, 0, 1.3), (0, -90, 0))
    rows = []  # as fatias da carroceria, da traseira (perto da porta) até a torre
    for w, y0, y1, at in ((0.74, 0.75, 2.0, 3.1), (1.06, 0.4, 2.75, 2.7), (1.14, 0.3, 2.9, 1.9), (1.14, 0.3, 2.3, 0.9), (1.14, 0.3, 2.25, -0.7),
                          (1.14, 0.3, 2.7, -2.2)):
        rows.append([(x - 0.12, y, at) for x, y in ((-w, y0), (-w, y1 - 0.6), (-w + 0.46, y1), (w - 0.46, y1), (w, y1 - 0.6), (w, y0))])
    grid(q, "Carro", MAGENTA, [[r[i] for r in rows] for i in range(5, 0, -1)])  # o lado da parede não aparece
    q.faces("Carro", MAGENTA, [rows[0][::-1]])
    pit = q.at((-0.12, 2.3, -0.1), (-90, 0, 0))
    pit.decal("Carro", INK, soft(rect(1.5, 1.8), 0.3, 1), z=0.06)
    frame(pit, "Carro", CREAM, soft(rect(1.9, 2.2), 0.45, 1), soft(rect(1.4, 1.7), 0.3, 1), -0.08, 0.24, back=0.0)
    q.box("Banco", YELLOW, (1.35, 1.6, 0.5), pos=(-0.12, 2.6, 0.85), rot=(7, 0, 0), r=0.22)
    side = q.at((1.02, 0, 0), (0, 90, 0))  # o lado que olha para a sala: x para o fundo dela
    side.decal("Carro", CREAM, [(-2.66, 1.46), (2.2, 1.24), (2.2, 1.6), (-2.66, 1.94)], z=0.02)
    for x in (-1.8, 1.45):
        q.cyl("Pneu", INK, 0.42, 0.84, pos=(1.07, 0.84, -x), axis="X", seg=12)
        side.at((x, 0.84, 0)).decal("Pneu", CREAM, oval(0.5, 0.5, 10), z=0.28)
        star = [((0.42 if i % 2 == 0 else 0.18) * math.sin(TURN * i / 10), (0.42 if i % 2 == 0 else 0.18) * math.cos(TURN * i / 10)) for i in range(10)]
        side.at((x, 0.84, 0)).decal("Pneu", YELLOW, star, z=0.31)
    for s in (-1, 1):  # as lanternas
        q.dome("Lanterna", ORANGE, 0.27, 0.16, pos=(-0.12 + s * 0.44, 1.5, 3.08), rot=(90, 0, 0), seg=8, rings=1)
    lump(q, "Parachoque", CHROME, -1.14, 0.9, 0.45, 0.85, 2.75, 3.25, 0.12, METAL)
    # a torre com a tela, o painel, o volante e a bandeirada na lateral
    q.box("Torre", INDIGO_L, (2.5, 7.5, 1.1), pos=(-0.05, 3.75, -2.6), r=0.32)
    driver(screen(q.at((-0.05, 0, 0)), "Tela", 5.15, -2.05, 1.8, 2.1))
    lump(q.at((-0.08, 3.1, -2.05), (-14, 0, 0)), "Painel", PLUM, -1.1, 1.1, -0.45, 0.45, 0.0, 0.85, 0.2)
    tilt, hub = 48, (-0.1, 2.88, -0.66)
    q.torus("Volante", CREAM, 0.58, 0.12, pos=hub, rot=(tilt, 0, 0), seg=10, tseg=3)
    q.at(hub, (tilt - 90, 0, 0)).decal("Volante", CREAM, rect(1.1, 0.2), z=0.02)
    q.dome("Volante", ORANGE, 0.22, 0.14, pos=hub, rot=(tilt, 0, 0), seg=7, rings=1)
    q.tube("Volante", CREAM, [hub, (-0.1, 2.88 - 0.8 * math.cos(math.radians(tilt)), -0.66 - 0.8 * math.sin(math.radians(tilt)))], 0.1, seg=5)  # a coluna
    top = q.at((-0.05, 7.15, -2.0))
    puff(top, "Letreiro", INK, soft(rect(2.7, 1.1), 0.3, 1), -0.1, 0.3, 0.12)
    checks = lambda p, nx, ny, c, z: p.faces("Letreiro", CREAM, [
        [(x, y, z), (x + c, y, z), (x + c, y + c, z), (x, y + c, z)]
        for i in range(nx) for j in range(ny) if (i + j) % 2 for x, y in [((i - nx / 2) * c, (j - ny / 2) * c)]])
    checks(top, 8, 3, 0.3, 0.32)
    art = q.at((1.2, 4.4, -2.6), (0, 90, 0))
    art.decal("Letreiro", INK, rect(0.6, 4.2), z=0.02)
    checks(art, 2, 14, 0.3, 0.045)


def dance(k, z):
    """A dança: o tablado de quadrados com as setas e a torre com o alto-falante. O pincel: +z para a porta, -x para dentro da sala."""
    q = wall(k, "direita").at((-z, 0, 1.3), (0, 90, 0))
    pad = lambda g, y: [(x - 0.05, h, w + 1.15) for x, h, w in level(soft(rect(2.5 + g, 3.6 + g), 0.4, 1), y)]
    loft(q, "Tablado", INDIGO_L, [pad(0, 0.0), pad(0, 0.4), pad(-0.16, 0.52)], top=True)
    flat = q.at((-0.05, 0.52, 1.15), (-90, 0, 0))  # x = x, y = -z, +z para cima
    for i in range(2):
        for j in range(3):
            color = ((CYAN, MAGENTA), (YELLOW, CYAN), (MAGENTA, YELLOW))[j][i]
            cx, cy = (i - 0.5) * 1.12, (j - 1) * 1.1
            lump(flat, "Tablado", color, cx - 0.5, cx + 0.5, cy - 0.49, cy + 0.49, 0.0, 0.1, 0.08)
            arrow = [(-0.12, -0.32), (0.12, -0.32), (0.12, 0.02), (0.3, 0.02), (0.0, 0.34), (-0.3, 0.02), (-0.12, 0.02)]
            flat.at((cx, cy, 0.12), (0, 0, 90 * ((i + 2 * j) % 4))).decal("Tablado", CREAM, arrow)
    q.box("Torre", PLUM, (2.5, 7.4, 1.9), pos=(0, 3.7, -1.85), r=0.36)
    p = q.at((0, 1.75, -0.9))
    p.decal("Som", INK, oval(0.9, 0.9, 12), z=0.03)
    frame(p, "Som", CHROME, oval(1.02, 1.02, 12), oval(0.82, 0.82, 12), 0.0, 0.18, METAL, back=0.03)
    p.dome("Som", MAGENTA, 0.4, 0.2, pos=(0, 0, 0.03), rot=(90, 0, 0), seg=9, rings=1)
    lump(q.at((0, 3.35, -1.0), (-12, 0, 0)), "Painel", YELLOW, -1.15, 1.15, -0.25, 0.25, 0.0, 0.55, 0.12)
    singer(screen(q, "Tela", 5.2, -0.9, 1.75, 2.15))
    for s in (-1, 1):
        lump(q, "Luz", G_PINK, s * 1.12 - 0.07, s * 1.12 + 0.07, 3.9, 6.5, -0.92, -0.8, 0.05, NEON)
    star = [((1.05 if i % 2 == 0 else 0.5) * math.sin(TURN * i / 10), (1.05 if i % 2 == 0 else 0.5) * math.cos(TURN * i / 10)) for i in range(10)]
    puff(q.at((0, 7.6, -0.95)), "Estrela", YELLOW, star, -0.1, 0.28, 0.16)
    art = q.at((-1.25, 0, -1.85), (0, -90, 0))  # a lateral que olha para a sala: a bola, o triângulo e o raio
    art.decal("Lateral", CYAN, oval(0.62, 0.62, 12, 0.1, 6.0), z=0.02)
    art.decal("Lateral", MAGENTA, [(-0.62, 0.9), (0.62, 0.9), (0.0, 2.0)], z=0.02)
    ribbon(art, "Lateral", YELLOW, [(0.5, 5.6), (-0.42, 4.7), (0.42, 4.0), (-0.42, 3.2), (0.42, 2.5)], 0.3, 0.05)


def rocket(k, x):
    """A nave: um foguete gordo de pé, com a tela na escotilha e o manche na frente."""
    q = wall(k, "fundo").at((-x, 0, 0.95))
    half = dict(a0=math.pi * 0.92, a1=math.pi * 2.08, seg=10)
    turned(q, "Nave", CHROME, [(0.95, 0.0), (0.7, 1.0)], mat=METAL, **half)
    turned(q, "Nave", CREAM, [(0.72, 0.8), (1.12, 1.6), (1.32, 3.6), (1.32, 5.4), (1.14, 7.0)], **half)
    turned(q, "Nave", CYAN, [(1.18, 6.98), (1.1, 7.44)], **half)
    turned(q, "Nave", ORANGE, [(1.06, 7.42), (0.74, 8.4), (0.34, 9.05), (0.0, 9.3)], **half)
    fin = [(0.95, 3.0), (1.55, 2.3), (1.78, 1.2), (1.72, 0.0), (1.3, 0.0), (1.15, 0.7), (0.85, 1.1)]
    for s in (-1, 1):
        puff(q, "Nave", MAGENTA, [(s * u, v) for u, v in fin], -0.2, 0.35, 0.16)
    p = q.at((0, 5.0, 1.24))
    p.decal("Tela", SCREEN, oval(0.98, 0.98, 14), z=0.0, mat=NEON)
    frame(p, "Tela", YELLOW, oval(1.2, 1.2, 13), oval(0.94, 0.94, 13), -0.5, 0.18, back=0.0)
    astronaut(p.at((0, 0, 0), k=1.18))
    lump(q.at((0, 2.95, 0.6), (12, 0, 0)), "Painel", INDIGO_L, -1.0, 1.0, -0.2, 0.2, 0.0, 0.96, 0.1)
    q.cyl("Manche", INK, 0.6, 0.07, pos=(-0.5, 3.24, 1.36), seg=5)
    q.blob("Manche", MAGENTA, 0.2, pos=(-0.5, 3.6, 1.36), sub=1)
    for i, c in enumerate((CYAN, YELLOW)):
        q.dome("Botao", c, 0.14, 0.12, pos=(0.2 + 0.42 * i, 2.98, 1.38), rot=(12, 0, 0), seg=7, rings=1)


def fishing(k, x):
    """A pescaria: um peixe bojudo de máscara, com a tela dentro da boca aberta e a vara na frente."""
    q = wall(k, "fundo").at((-x, 0, 0))
    half = [(1.0, 0.45), (1.6, 1.1), (1.88, 2.6), (1.88, 4.4), (1.62, 6.0), (1.0, 7.0), (0.0, 7.35)]
    body = [(0.0, 0.35)] + half + [(-u, v) for u, v in half[-2::-1]]
    puff(q, "Peixe", CYAN, body, 0.1, 1.85, 1.05, steps=2)
    puff(q, "Peixe", INDIGO_L, soft(rect(3.3, 0.7, 0, 0.35), 0.2, 1), 0.1, 2.2, 0.2)
    crest = [(-1.25, 6.4), (-1.5, 7.7), (-0.85, 7.6), (-0.55, 8.6), (0.0, 8.0), (0.55, 8.6), (0.85, 7.6), (1.5, 7.7), (1.25, 6.4)]
    puff(q, "Peixe", MAGENTA, crest, 0.25, 0.75, 0.2)
    for s in (-1, 1):
        fin = [(s * u, v) for u, v in ((1.7, 3.6), (2.2, 4.1), (2.3, 3.3), (2.15, 2.5), (1.75, 2.7))]
        puff(q, "Peixe", MAGENTA, fin, 0.6, 1.0, 0.16)
        q.dome("Olho", CREAM, 0.66, 0.5, pos=(s * 0.86, 6.35, 1.35), rot=(82, 0, 0), seg=10, rings=2)
        q.at((s * 0.86, 6.35, 1.35), (-8, 0, 0)).decal("Olho", INK, oval(0.27, 0.27, 8, -s * 0.1, -0.06), z=0.56)
    puff(q, "Peixe", INK, soft(rect(3.1, 0.62, 0, 6.35), 0.28, 1), 1.2, 1.5, 0.12)  # a máscara
    p = q.at((0, 4.1, 1.86))
    p.decal("Tela", SCREEN, oval(1.3, 1.12, 14), z=0.0, mat=NEON)
    frame(p, "Boca", ORANGE, oval(1.62, 1.44, 14), oval(1.24, 1.06, 14), -0.3, 0.42, back=0.0)
    lake(p)
    lump(q.at((0, 2.35, 1.6), (12, 0, 0)), "Painel", INDIGO_L, -1.25, 1.25, -0.2, 0.2, 0.0, 0.85, 0.1)
    q.cyl("Molinete", CHROME, 0.3, 0.34, pos=(0.7, 2.82, 2.1), axis="X", seg=9, mat=METAL)
    q.tube("Vara", YELLOW, [(-0.75, 2.4, 2.2), (-1.35, 3.9, 2.35), (-1.7, 5.4, 2.3)], [0.13, 0.09, 0.05], seg=5)


# ------------------------------------------------------------------------------------------------- os bichos
def plush(k, x, kind):
    """Uma pelúcia da prateleira: a barriga, a cabeça grande, a máscara e as orelhas de cada bicho."""
    p = k.at((x, 0, 0), (0, -26, 0))
    fur = dict(capivara=BROWN, gato=ORANGE, tatu=GREY)[kind]
    p.dome("Pelucia", fur, 0.64, 0.66, pos=(0, 0.5, -0.2), rot=(90, 0, 0), scale=(1.05, 1, 0.9), seg=8, rings=2)
    p.dome("Pelucia", fur, 0.68, 0.66, pos=(0, 1.42, -0.2), rot=(90, 0, 0), scale=(1.1, 1, 0.92), seg=10, rings=3)
    band = [[(0.76 * math.sin(a), y, -0.14 + 0.66 * math.cos(a)) for a in (math.radians(-63 + 21 * i) for i in range(7))] for y in (1.4, 1.68)]
    grid(p, "Pelucia", INK, band)
    for s in (-1, 1):
        q = p.at((s * 0.25, 1.54, 0.51), (0, s * 20, 0))
        q.decal("Pelucia", CREAM, oval(0.13, 0.13, 7), z=0.03)
        q.decal("Pelucia", INK, oval(0.06, 0.06, 5), z=0.05)
        ear = p.at((s * (0.46 if kind == "gato" else 0.56), 1.94, -0.18), (0, 0, -s * (14 if kind == "gato" else 24)))
        if kind == "gato":
            puff(ear, "Pelucia", fur, [(-0.27, -0.1), (0.27, -0.1), (0.0, 0.52)], 0.0, 0.22, 0.08)
        else:
            puff(ear, "Pelucia", fur, oval(0.17, 0.2, 7, 0, 0.06) if kind == "capivara" else oval(0.15, 0.4, 7, 0, 0.2), 0.0, 0.2, 0.07)
        lump(p.at((s * 0.4, 0.2, 0.2), (0, s * 14, 0)), "Pelucia", fur, -0.2, 0.2, -0.2, 0.2, 0.0, 0.34, 0.1)
    nose = dict(capivara=(0.4, 0.26, BROWN), gato=(0.24, 0.14, CREAM), tatu=(0.24, 0.42, CREAM))[kind]
    p.dome("Pelucia", nose[2], nose[0], nose[1], pos=(0, 1.2, 0.36), rot=(90, 0, 0), scale=(1, 1, 0.75), seg=8, rings=1)
    p.at((0, 1.24, 0.36 + nose[1])).decal("Pelucia", INK if kind != "gato" else MAGENTA, oval(0.12, 0.08, 6), z=0.02)
    if kind == "capivara":  # a mexerica na cabeça
        p.blob("Pelucia", ORANGE, 0.27, pos=(0, 2.24, -0.02), sub=1)


def shelf(k, z):
    """A prateleira dos prêmios, na parede da esquerda."""
    q = wall(k, "esquerda").at((z, 7.0, 0))
    q.box("Prateleira", CREAM, (5.9, 0.3, 1.7), pos=(0, 0, 0.88), r=0.12)
    for s in (-1, 1):
        q.at((s * 2.2 + 0.12, 0, 0), (0, 90, 0)).slab("Prateleira", YELLOW, [(-0.05, -0.1), (-0.05, -1.1), (-0.4, -0.95), (-1.2, -0.1)], 0.24)
    for x, kind in ((-1.85, "capivara"), (0.0, "tatu"), (1.85, "gato")):
        plush(q.at((0, 0.15, 0.95)), x, kind)


def prisoner(k):
    """A piada: o pombo que foi buscar o prêmio e ficou preso dentro da máquina de garra, com o bilhete encostado no vidro."""
    p = wall(k, "fundo").at((-11.55, 4.9, 3.72), (0, 6, 0))
    p.ball("Preso", GREY, 0.6, scale=(1.05, 1, 0.8), seg=9, rings=5)
    p.ball("Preso", GREY, 0.46, pos=(0, 0.68, 0.06), seg=9, rings=5)
    grid(p, "Preso", MAGENTA, [[(r * math.sin(a), y, 0.05 + r * 0.9 * math.cos(a)) for a in (math.radians(-75 + 25 * i) for i in range(7))]
                               for r, y in ((0.52, 0.26), (0.46, 0.42))])
    face = [math.radians(-66 + 22 * i) for i in range(7)]
    grid(p, "Preso", INK, [[(0.485 * math.sin(a), y, 0.06 + 0.485 * math.cos(a)) for a in face] for y in (0.66, 0.86)])
    for s in (-1, 1):  # os olhos arregalados e as asas espalmadas no vidro
        q = p.at((s * 0.19, 0.78, 0.44), (0, s * 14, 0))
        q.dome("Preso", CREAM, 0.17, 0.08, pos=(0, 0, 0.02), rot=(90, 0, 0), seg=8, rings=1)
        q.decal("Preso", INK, oval(0.06, 0.06, 6, 0, -0.02), z=0.12)
        wing = [(0.42, 0.3), (0.8, 0.72), (0.98, 0.66), (0.94, 0.46), (1.12, 0.4), (1.1, 0.2), (0.94, 0.12), (1.0, -0.06), (0.82, -0.2), (0.42, -0.24)]
        puff(p, "Preso", GREY, [(s * u, v) for u, v in wing], 0.22, 0.44, 0.08)
    p.cyl("Preso", YELLOW, 0.32, 0.13, pos=(0, 0.56, 0.58), axis="Z", r2=0.03, seg=6)
    p.decal("Bilhete", CREAM, [(-0.46, -0.44), (0.44, -0.48), (0.48, 0.08), (-0.42, 0.12)], z=0.58)
    painted(p.at((0.01, -0.18, 0.6), (0, 0, -3)), "Bilhete", MAGENTA, "SOS", 0.3, 0.07)


def front(k):
    """O lado de dentro da parede da porta: as almofadas, o friso, as molduras das vitrines e as vidas do jogo em cima da saída."""
    q = wall(k, "frente")

    def flat(label, color, *boxes):
        q.faces(label, color, [[(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)] for a, b, y0, y1, z in boxes])
    flat("Parede", NIGHT, (-X, X, 9.9, 11.95, 0.05), (-6.6, -5.0, 0, 10, 0.05), (5.0, 6.6, 0, 10, 0.05), (-X, -16.4, 3, 10, 0.05), (16.4, X, 3, 10, 0.05))
    for s in (-1, 1):
        a, b = sorted((s * 5.6, s * X))
        n = 10
        rows = [[(a + (b - a) * i / n, y, 0.12 if i % 2 else 0.4) for i in range(n + 1)] for y in (0.0, 2.7)]
        grid(q, "Vinil", PLUM, rows)
        rail(q, "Friso", CHROME, a, b, [(2.66, 0.08), (2.7, 0.56), (2.98, 0.56), (3.1, 0.0)], mat=METAL)
        rail(q, "Rodape", INK, a, b, [(0.0, 0.58), (0.5, 0.54), (0.62, 0.41)])
        frame(q, "Batente", INDIGO, soft(rect(11.1, 8.0, s * 11.5, 6.5), 0.9, 2), soft(rect(9.9, 6.9, s * 11.5, 6.5), 0.6, 2), 0.05, 0.5, back=0.0)
    heart = (".AA.AA.", "AAAAAAA", "AAAAAAA", ".AAAAA.", "..AAA..", "...A...")
    for i in range(4):
        pixels(q.at((-3.3 + 2.2 * i, 10.95, 0.1)), heart, dict(A=INDIGO if i == 3 else MAGENTA), 0.24)


def room():
    m, k = model("SalaArcade", ROOM_TRIS)
    shell(k)
    pictures(k)
    equalizer(k)
    ceiling(k)
    floor(k)
    racer(k, 19.0)
    shelf(k, 16.6)
    dance(k, 19.2)
    rocket(k, 6.05)
    fishing(k, -6.05)
    prisoner(k)
    front(k)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o balcão
def pack(r, x, h, n=16):
    """O rolo de fita atrás da janelinha: uma volta de raio r, aparada na altura h."""
    return [(x + r * math.cos(TURN * i / n), max(-h, min(h, r * math.sin(TURN * i / n)))) for i in range(n)]


def loose(k, label, color, points, w):
    """A fita solta em cima da mesa: points [(x, y, z), ...] do meio dela, w de largura; onde ela sai da mesa também se vê por baixo."""
    n = len(points)
    sides = []
    for i, p in enumerate(points):
        a, b = points[max(0, i - 1)], points[min(n - 1, i + 1)]
        dx, dz = b[0] - a[0], b[2] - a[2]
        size = math.hypot(dx, dz) or 1.0
        sides.append(((p[0] - dz / size * w / 2, p[1], p[2] + dx / size * w / 2), (p[0] + dz / size * w / 2, p[1], p[2] - dx / size * w / 2)))
    loops = [[a[0], b[0], b[1], a[1]] for a, b in zip(sides, sides[1:])]
    k.faces(label, color, loops)
    k.faces(label, color, [f[::-1] for f, a, b in zip(loops, points, points[1:]) if max(a[1], b[1]) > 0.1])


def counter():
    m, k = model("MesaoArcade", COUNTER_TRIS)
    z0, z1 = 13.2, 16.55
    case = lambda g, y: level(soft(rect(10.9 + g, z1 - z0 + g, 0, (z0 + z1) / 2), 0.55, 2), y)
    loft(k, "Fita", CREAM, [case(-0.4, 0.0), case(0, 0.22), case(0, 2.92), case(-0.3, 3.2)], top=True)
    k.flat("Tampo", INDIGO, soft(rect(10.1, 2.7, 0, (z0 + z1) / 2), 0.4, 1), y=3.225)
    q = k.at((0, 0, z0), (0, 180, 0))  # a frente: x = -x da sala
    puff(q, "Etiqueta", MAGENTA, soft(rect(10.0, 2.2, 0, 1.82), 0.3, 1), 0.0, 0.08, 0.05)
    for y, c in ((1.72, YELLOW), (1.42, ORANGE), (1.12, CYAN)):
        q.decal("Etiqueta", c, rect(9.9, 0.27, 0, y), z=0.1)
    q.decal("Etiqueta", CREAM, soft(rect(9.2, 0.7, 0, 2.42), 0.16, 1), z=0.1)
    q.decal("Etiqueta", INK, soft(rect(0.56, 0.5, -4.2, 2.42), 0.1, 1), z=0.12)
    painted(q.at((-4.2, 2.42, 0.14)), "Etiqueta", CREAM, "A", 0.3, 0.07)
    painted(q.at((-2.5, 2.42, 0.12)), "Etiqueta", INK, "1989", 0.42, 0.08, gap=0.26)
    heart = [(0, -0.24), (0.27, 0.04), (0.24, 0.2), (0.1, 0.22), (0, 0.12), (-0.1, 0.22), (-0.24, 0.2), (-0.27, 0.04)]
    for x in (3.9, 3.2):
        q.at((x, 2.42, 0)).decal("Etiqueta", MAGENTA, heart, z=0.12)
    # a janelinha com os dois rolos
    puff(q, "Janela", INK, soft(rect(4.9, 1.2, 0, 1.42), 0.4, 2), 0.06, 0.16, 0.05)
    p = q.at((0, 1.42, 0))
    for x, r in ((-1.3, 0.95), (1.3, 0.62)):
        p.decal("Janela", BROWN, pack(r, x, 0.52), z=0.18)
        p.decal("Janela", CREAM, oval(0.38, 0.38, 12, x, 0), z=0.2)
        teeth = [(x + (0.25 if i % 2 else 0.15) * math.cos(TURN * i / 12), (0.25 if i % 2 else 0.15) * math.sin(TURN * i / 12)) for i in range(12)]
        p.decal("Janela", INK, teeth, z=0.22)
    puff(q, "Fita", CREAM, [(-3.1, 0.06), (3.1, 0.06), (2.75, 0.6), (-2.75, 0.6)], 0.0, 0.18, 0.08)
    for x in (-1.9, -0.7, 0.7, 1.9):
        q.decal("Fita", INK, oval(0.15, 0.15, 7, x, 0.33), z=0.2)
    for x, y in ((-4.95, 0.42), (4.95, 0.42)):
        q.dome("Parafuso", CHROME, 0.2, 0.1, pos=(x, y, 0.0), rot=(90, 0, 0), seg=8, rings=1, mat=METAL)
        q.at((x, y, 0), (0, 0, 35)).decal("Parafuso", INK, rect(0.28, 0.07), z=0.12)
    # atrás: as gavetas do caixa
    b = k.at((0, 0, z1))
    for x in (-3.4, 0.0, 3.4):
        lump(b, "Gaveta", INDIGO, x - 1.5, x + 1.5, 0.6, 2.6, 0.0, 0.08, 0.12)
        lump(b, "Gaveta", YELLOW, x - 0.5, x + 0.5, 1.85, 2.1, 0.08, 0.18, 0.05)
    # em cima: o pote de fichas, o lápis de rebobinar e a fita mastigada
    bowl = k.at((3.75, 3.23, 14.9))
    side = [(0.4, 0.0), (0.78, 0.3), (0.86, 0.95)]
    turned(bowl, "Vidro", C("CFF3FF"), side, seg=10, mat=GLASS)
    turned(bowl, "Vidro", C("CFF3FF"), [(r - 0.02, y) for r, y in side[::-1]], seg=10, mat=GLASS)
    turned(bowl, "Ficha", YELLOW, [(0.42, 0.04), (0.7, 0.32), (0.55, 0.52), (0, 0.6)], seg=9)
    for pos, rx, rz in (((0.2, 0.68, 0.2), 25, 10), ((-0.25, 0.66, -0.12), -18, 24), ((0.05, 0.72, -0.34), 12, -30), ((1.25, 0.06, 0.5), 0, 0),
                        ((1.05, 0.06, -0.55), 0, 0)):
        bowl.cyl("Ficha", YELLOW, 0.1, 0.27, pos=pos, rot=(rx, 0, rz), seg=9)
    pen = k.at((-3.3, 3.37, 14.35), (0, 16, 90))  # deitado: +y para o +x... a ponta para fora
    pen.cyl("Lapis", YELLOW, 1.9, 0.14, seg=6)
    pen.cyl("Lapis", CREAM, 0.42, 0.14, pos=(0, 1.16, 0), r2=0.05, seg=6)
    pen.cyl("Lapis", INK, 0.14, 0.05, pos=(0, 1.42, 0), r2=0.01, seg=5)
    pen.cyl("Lapis", CHROME, 0.2, 0.15, pos=(0, -1.03, 0), seg=6, mat=METAL)
    pen.cyl("Lapis", MAGENTA, 0.24, 0.14, pos=(0, -1.24, 0), seg=6)
    path = []
    for i in range(33):  # vai e volta na mesa; no meio de cada volta a fita se levanta
        t = i / 32
        path.append((-2.0 - 2.7 * t, 0.03 + 0.34 * max(0.0, math.sin(TURN * 2 * t)) ** 2, 15.5 + 0.62 * math.sin(TURN * 3.5 * t + 0.6)))
    loose(k.at((0, 3.225, 0)), "Solta", BROWN, path, 0.24)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o que se mexe
def mirror_ball():
    """O globo de espelhos: a bola escura e os quadradinhos soltos em volta, de cinco cores; uns poucos acendem e piscam quando ele gira."""
    m, k = model("VivoArcade", ALIVE_TRIS)
    m.spin("Globo", BALL, (0, 1, 0))
    q, r = k.at(BALL), 1.36
    q.ball("Globo", INK, r, seg=16, rings=9)
    tiles = {}
    colors = ((CREAM, ""), (INDIGO_L, ""), (CYAN, ""), (CREAM, ""), (MAGENTA, ""), (INDIGO_L, ""), (C("5D6C96"), NEON))
    for j in range(9):
        lat = math.radians(-80 + 20 * j)
        n = max(5, round(18 * math.cos(lat)))
        for i in range(n):
            a = TURN * (i + 0.5 * (j % 2)) / n
            h, w = math.radians(8.0), TURN / n * 0.4
            pts = [(r * 1.03 * math.cos(la) * math.sin(lo), r * 1.03 * math.sin(la), r * 1.03 * math.cos(la) * math.cos(lo))
                   for la, lo in ((lat - h, a - w), (lat - h, a + w), (lat + h, a + w), (lat + h, a - w))]
            tiles.setdefault(colors[(3 * i + 5 * j) % 7], []).append(pts)
    for (color, mat), loops in tiles.items():
        q.faces("Globo", color, loops, mat)
    q.cyl("Globo", YELLOW, 0.3, 0.2, pos=(0, r + 0.06, 0), seg=8)
    m.pivot()
    return m


def build():
    return [room(), counter(), mirror_ball()]


if __name__ == "__main__":
    lp.run(build)
