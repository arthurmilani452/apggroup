"""A Relojoaria por dentro: a sala é o lado de dentro de um relógio. O quadro está no SalasPincel.py.

  SalaRelojoaria    o piso inteiro é um mostrador (o balcão fica no pino dos ponteiros), o lambri de nogueira com friso dourado, a cremalheira
                    no alto das paredes, os relógios da parede do fundo (cada um numa hora, um de cabeça para baixo), as janelinhas com
                    engrenagens, a poltrona de veludo com o retrato da capivara fundadora e o cuco dormindo com a plaquinha VOLTO JÁ
  MesaoRelojoaria   o balcão curvo de nogueira, com a lupa de braço, a luminária verde e um relógio aberto no conserto
  VivoRelojoaria    a engrenagem grande do teto (o rótulo Engrenagem gira)
  VivoRelojoaria2   a pequena, que encaixa nela e gira ao contrário. Dentes 15 e 10: para nunca bater dente, as voltas têm de ser 2 para -3

Rodar: python3 avenida/art/blender/build_all.py SalaRelojoaria"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402
from SalasPincel import (  # noqa: E402
    ALIVE_TRIS, C, COUNTER_TRIS, GLASS, MITRE, NEON, ROOM_TRIS, SPAN, TURN, X, Z0, Z1, around, boat, cog, even, frame, grid, inset, level, loft, lump,
    model, oval, painted, pivot_of, puff, rail, rect, ribbon, soft, turned, wall)

# cada cor da sala é uma peça a mais para o celular desenhar: são 20, contando a Pivot e a plaquinha nas duas línguas
WALNUT, WALNUT_L, WALNUT_D = C("B06E3E"), C("DB9455"), C("744629")
PETROL, PETROL_L, PETROL_D = C("4A8088"), C("649CA0"), C("2C5260")
GOLD, GOLD_L, COPPER = C("FFAE52"), C("FFDD9E"), C("D87A44")  # na sombra azulada da sala, o dourado amarelo vira oliva
CREAM, INK = C("FFEFD2"), C("35283C")
VELVET, VELVET_D, RUBY = C("CF3F55"), C("9A2A42"), C("E8405E")
GREEN, YELLOW, CORAL = C("3A9E6C"), C("FFCB45"), C("FF7B54")
WARM = C("AD7840")  # o que acende
DIAL = (0.0, 13.8)  # o meio do mostrador do piso
NICHE = 9.5  # as janelinhas de engrenagens, atrás dos pedestais


# ------------------------------------------------------------------------------------------------- a sala
def clock_point(r, hour):
    """Um ponto do piso a r do pino, na direção da hora (XII no fundo; quem entra vê o III do lado direito)."""
    a = TURN * hour / 12
    return DIAL[0] - r * math.sin(a), DIAL[1] + r * math.cos(a)


def sector(r0, r1, h0, h1, n=1):
    """Um pedaço de anel do mostrador, da hora h0 à h1."""
    hours = [h0 + (h1 - h0) * i / n for i in range(n + 1)]
    return [clock_point(r1, h) for h in hours] + [clock_point(r0, h) for h in hours[::-1]]


ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X", 11: "XI", 12: "XII"}


def beyond(tile, ux, uz, limit):
    """O pedaço do ladrilho que fica além da linha p . u = limit (o que sobra fora do mostrador)."""
    out = []
    for p, q in zip(tile, tile[1:] + tile[:1]):
        a, b = p[0] * ux + p[1] * uz - limit, q[0] * ux + q[1] * uz - limit
        if a >= 0:
            out.append(p)
        if a * b < 0:
            t = a / (a - b)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def floor(k):
    """O piso: um mostrador enorme em mosaico, com o balcão no pino, e os cantos em tacos."""
    k.flat("Rejunte", WALNUT_D, [(-X, Z0), (X, Z0), (X, Z1), (-X, Z1)], y=0.02)
    # os cantos: tacos em dois tons, aparados na volta do mostrador
    n, m = 15, 12
    w, d = 2 * X / n, (Z1 - Z0) / m
    for i in range(n):
        for j in range(m):
            x, z = -X + w * (i + 0.5), Z0 + d * (j + 0.5)
            dx, dz = x - DIAL[0], z - DIAL[1]
            r = math.hypot(dx, dz)
            if r < 12.0 or z > 24.3 and (7.6 < x < 14.4 or -12.2 < x < -9.8):
                continue
            tile = beyond([(px - DIAL[0], pz - DIAL[1]) for px, pz in rect(w - 0.1, d - 0.1, x, z)], dx / r, dz / r, 12.85)
            if len(tile) > 2 and max(math.hypot(px, pz) for px, pz in tile) > 13.1:
                k.flat("Taco", WALNUT if (i + j) % 2 else WALNUT_L, [(px + DIAL[0], pz + DIAL[1]) for px, pz in tile], y=0.06)
    # os minutos, as horas e o raiado do meio
    for i in range(60):
        k.flat("Mosaico", GOLD if i % 5 == 0 else PETROL, sector(11.35, 12.7, (i - 0.42) / 5, (i + 0.42) / 5), y=0.06)
    for i in range(12):
        k.flat("Mosaico", CREAM, sector(8.35, 11.15, i - 0.485, i + 0.485, 3), y=0.06)
    for i in range(24):
        k.flat("Mosaico", GOLD, sector(8.0, 8.25, i / 2, (i + 1) / 2), y=0.07)
    for i in range(24):
        for j, (r0, r1) in enumerate(((2.4, 5.1), (5.2, 7.85))):
            k.flat("Mosaico", PETROL_L if (i + j) % 2 else PETROL_D, sector(r0, r1, (i - 0.48) / 2, (i + 0.48) / 2), y=0.06)
    # os números romanos: o pé para o pino
    for h, text in ROMAN.items():
        wide = {"I": 0.62, "V": 1.0, "X": 1.05}
        total = sum(wide[c] for c in text)
        at = -total / 2
        a = TURN * h / 12
        up, right = (-math.sin(a), math.cos(a)), (-math.cos(a), -math.sin(a))
        spot = lambda u, v: (DIAL[0] + right[0] * u + up[0] * (9.75 + v), DIAL[1] + right[1] * u + up[1] * (9.75 + v))
        for c in text:
            u = at + wide[c] / 2
            at += wide[c]
            for u0, u1 in {"I": ((0, 0),), "V": ((0, -0.34), (0, 0.34)), "X": ((-0.34, 0.34), (0.34, -0.34))}[c]:
                g = 0.17
                k.flat("Hora", INK, [spot(u + u0 - g, -0.98), spot(u + u0 + g, -0.98), spot(u + u1 + g, 0.98), spot(u + u1 - g, 0.98)], y=0.1)
    # os ponteiros saem de baixo do balcão: vinte para as quatro, a hora do cafezinho
    for h, reach, w in ((3.667, 7.4, 0.5), (8.0, 10.7, 0.36)):
        a = TURN * h / 12
        up, right = (-math.sin(a), math.cos(a)), (-math.cos(a), -math.sin(a))
        spot = lambda u, v: (DIAL[0] + right[0] * u + up[0] * v, DIAL[1] + right[1] * u + up[1] * v)
        k.flat("Ponteiro", VELVET, [spot(-w * 0.7, 1.0), spot(w * 0.7, 1.0), spot(w * 0.7, reach - 2.2), spot(w * 1.7, reach - 1.9), spot(0, reach),
                                    spot(-w * 1.7, reach - 1.9), spot(-w * 0.7, reach - 2.2)], y=0.14)


HIDDEN = {"fundo": ((-13, -7),), "esquerda": (), "direita": ()}  # atrás da bancada do relojoeiro não se vê a parede


def paneling(k):
    """O lambri: as almofadas de nogueira, o rodapé e o friso dourado; em cima, o papel listrado; no alto, a cremalheira."""
    for side, count, stripes in (("fundo", 8, 22), ("esquerda", 4, 17), ("direita", 4, 17)):
        q = wall(k, side)
        a, b = SPAN[side]
        rail(q, "Lambri", WALNUT_D, a, b, [(0.6, 0.2), (3.8, 0.2)], MITRE[side])
        w = (b - a) / count
        for i in range(count):
            cx = a + w * (i + 0.5)
            if not any(p < cx < r for p, r in HIDDEN[side]):
                if side == "fundo":
                    lump(q, "Lambri", WALNUT, cx - w / 2 + 0.3, cx + w / 2 - 0.3, 0.99, 3.49, 0.2, 0.44, 0.22)
                else:
                    puff(q, "Lambri", WALNUT, soft(rect(w - 0.6, 2.5, cx, 2.24), 0.32, 1), 0.2, 0.44, 0.22)
        p = (b - a) / stripes
        rows = [[(a + p * i, y, 0.05) for i in range(stripes + 1)] for y in (4.0, 10.9)]
        grid(q, "Papel", PETROL, rows, colors=(PETROL, PETROL_L))
        far = [e - 0.9 * t * sign for e, t, sign in ((a, MITRE[side][0], -1), (b, MITRE[side][1], 1))]  # longe do canto, onde as duas se encontram
        teeth = {"fundo": 10, "esquerda": 8, "direita": 8}[side]
        p = (far[1] - far[0]) / teeth
        loops = []
        for i in range(teeth):
            c = far[0] + p * (i + 0.5)
            g, h, y0, y1, z0, z1 = 0.5, 0.8, 10.1, 10.85, 0.05, 0.64
            low = [(c - g, y0, z0), (c + g, y0, z0), (c + g, y0, z1), (c - g, y0, z1)]
            high = [(c - h, y1, z0), (c + h, y1, z0), (c + h, y1, z1), (c - h, y1, z1)]
            loops += [low, [low[3], low[2], high[2], high[3]], [low[0], low[3], high[3], high[0]], [low[2], low[1], high[1], high[2]]]
        q.faces("Cremalheira", GOLD, loops)
    around(k, "Rodape", WALNUT_D, [(0.0, 0.62), (0.5, 0.58), (0.68, 0.42), (0.72, 0.1)])
    around(k, "Friso", GOLD, [(3.62, 0.24), (3.76, 0.6), (3.98, 0.66), (4.14, 0.5), (4.18, 0.05)])
    around(k, "Cremalheira", GOLD, [(10.8, 0.1), (10.82, 0.72), (11.1, 0.8), (11.26, 0.62)])
    around(k, "Lambri", WALNUT, [(11.24, 0.62), (11.5, 0.98), (11.93, 1.5)])


def columns(k):
    """As meias colunas que emolduram cada pedestal, com a base e o capitel dourados."""
    for side, spots in (("esquerda", (6.3, 12.7)), ("direita", (-12.7, -6.3))):
        for x in spots:
            q = wall(k, side)
            half = dict(pos=(x, 0, 0.0), a0=math.pi, a1=TURN, seg=5)
            turned(q, "Coluna", WALNUT, [(0.62, 4.75), (0.56, 9.55)], **half)
            turned(q, "Coluna", GOLD, [(0.93, 4.1), (0.93, 4.45), (0.62, 4.8)], **half)
            turned(q, "Coluna", GOLD, [(0.58, 9.4), (0.93, 9.85), (0.93, 10.3)], **half)


def porthole(k, side, x, y=7.3):
    """A janelinha redonda na parede: lá dentro, duas engrenagens paradas do relógio grande."""
    q = wall(k, side).at((x, y, 0))
    q.decal("Vao", INK, oval(1.95, 1.95, 12), z=0.07)
    s = 1 if side == "esquerda" else -1
    for color, teeth, r, cx, cy, z in ((COPPER, 8, 1.05, s * 0.6, 0.42, 0.3), (GOLD_L, 6, 0.7, -s * 0.8, -0.62, 0.34)):
        wheel = [(cx + u, cy + v) for u, v in cog(teeth, r, 0.2, 0.17, 0.2)]
        n = len(wheel)
        q.faces("Peca", color, [[(*wheel[i], 0.08), (*wheel[(i + 1) % n], 0.08), (*wheel[(i + 1) % n], z), (*wheel[i], z)] for i in range(n)]
                + [[(*p, z) for p in wheel]])
        q.at((cx, cy, 0)).decal("Vao", INK, oval(r * 0.4, r * 0.4, 7), z=z + 0.03)
    frame(q, "Moldura", GOLD, oval(2.35, 2.35, 13), oval(1.82, 1.82, 13), 0.06, 0.5, back=0.1)


# ---- os relógios
def face(p, r, z, hour, minute, rim=GOLD, marks=4, n=10):
    """O mostrador (de raio r, na frente z): a beira, o creme, as marcas e os dois ponteiros."""
    p.decal("Mostrador", rim, oval(r * 1.16, r * 1.16, n), z=z + 0.02)
    p.decal("Mostrador", CREAM, oval(r, r, n), z=z + 0.05)
    for i in range(marks if r > 0.5 else 0):
        a = TURN * i / marks
        ribbon(p, "Marca", INK, [(r * t * math.sin(a), r * t * math.cos(a)) for t in (0.7, 0.92)], r * (0.13 if i % 3 == 0 or marks < 5 else 0.08), z + 0.08)
    for turn, reach, w in (((hour % 12 + minute / 60) / 12, 0.5, 0.17), (minute / 60, 0.8, 0.11)):
        a = TURN * turn
        ribbon(p, "Marca", INK, [(r * t * math.sin(a), r * t * math.cos(a)) for t in (-0.14, reach)], r * w, z + 0.1)


def clock(k, x, y, shape, r, body, hour, minute, roll=0, depth=0.42, dy=0.0, rim=GOLD):
    """Um relógio da parede do fundo: o corpo no desenho `shape` e o mostrador de raio r (dy acima do meio). Devolve o pincel dele."""
    p = wall(k, "fundo").at((x, y, 0.05), (0, 0, roll))
    puff(p, "Relogio", body, shape, 0.0, depth, 0.16)
    face(p.at((0, dy, 0)), r, depth, hour, minute, rim)
    return p


def star(points, r0, r1, a0=math.pi / 2):
    n = points * 2
    return [((r1 if i % 2 else r0) * math.cos(a0 + TURN * i / n), (r1 if i % 2 else r0) * math.sin(a0 + TURN * i / n)) for i in range(n)]


def petals(count, r, height, per=3):
    n = count * per
    reach = [r * (1 + height * math.cos(count * TURN * i / n)) for i in range(n)]
    return [(q * math.cos(TURN * i / n), q * math.sin(TURN * i / n)) for i, q in enumerate(reach)]


def clocks(k):
    """A parede dos relógios. No meio, o grande, com a roda dentada; em volta, cada um de um jeito e numa hora."""
    p = wall(k, "fundo").at((0, 7.75, 0.05))
    puff(p, "Relogio", GOLD, cog(14, 2.25, 0.3, 0.24, 0.1), 0.0, 0.5, 0.12)
    face(p, 1.72, 0.5, 10, 9, WALNUT_D, 12, 18)
    # do lado esquerdo de quem olha (embaixo dele fica a bancada do relojoeiro)
    clock(k, -3.75, 9.0, oval(1.15, 1.15, 8, a0=math.pi / 8), 0.78, WALNUT_L, 7, 20)
    cat = clock(k, -3.45, 6.0, [(0.95, -0.55), (1.1, 0.1), (1.05, 0.62), (0.98, 1.4), (0.42, 0.98), (-0.42, 0.98), (-0.98, 1.4), (-1.05, 0.62), (-1.1, 0.1),
                                (-0.95, -0.55), (-0.45, -0.98), (0.45, -0.98)], 0.72, COPPER, 4, 5)
    for s in (-1, 1):  # os bigodes
        for y, t in ((-0.1, 0.05), (-0.35, -0.12)):
            ribbon(cat, "Marca", INK, [(s * 0.86, y), (s * 1.42, y + t)] if s > 0 else [(s * 1.42, y + t), (s * 0.86, y)], 0.06, 0.46)
    clock(k, -6.5, 7.75, star(12, 1.65, 1.12), 0.74, GOLD, 12, 40, rim=WALNUT_D)
    clock(k, -5.75, 5.1, oval(0.66, 0.66, 10), 0.46, VELVET, 2, 35)
    clock(k, -9.0, 9.2, soft(rect(1.9, 1.9), 0.4, 1), 0.68, GREEN, 9, 15)
    watch = clock(k, -9.15, 6.55, oval(0.98, 0.98, 12), 0.7, GOLD, 6, 50, rim=WALNUT_D)  # o de bolso, com a coroa e a argola
    lump(watch, "Relogio", GOLD, -0.2, 0.2, 0.92, 1.3, 0.0, 0.36, 0.08)
    ribbon(watch, "Relogio", GOLD, [(0.34 * math.cos(TURN * i / 7), 1.56 + 0.32 * math.sin(TURN * i / 7)) for i in range(7)] + [(0.34, 1.56)], 0.13, 0.2)
    clock(k, -11.6, 8.55, petals(6, 1.05, 0.13, 4), 0.62, CORAL, 1, 25)
    clock(k, -12.05, 6.2, soft([(0, -1.2), (1.05, 0), (0, 1.2), (-1.05, 0)], 0.3, 1), 0.56, PETROL_D, 11, 10)
    clock(k, -14.6, 7.3, oval(0.98, 1.4, 12), 0.66, WALNUT, 5, 45)
    # do lado direito (o relógio de pêndulo sobe até y = 9 em x = 11)
    fruit = clock(k, 3.8, 8.55, oval(0.95, 1.15, 12), 0.62, YELLOW, 3, 30, dy=-0.05)  # o abacaxi
    crown = [(-0.42, 0.95), (0.42, 0.95), (0.95, 1.55), (0.4, 1.45), (0.36, 2.0), (0, 1.55), (-0.36, 2.0), (-0.4, 1.45), (-0.95, 1.55)]
    puff(fruit, "Relogio", GREEN, crown, 0.0, 0.34, 0.1)
    alarm = clock(k, 3.3, 5.75, oval(0.92, 0.92, 12), 0.66, VELVET, 6, 0)  # o despertador
    for s in (-1, 1):
        alarm.dome("Relogio", GOLD, 0.42, 0.32, pos=(s * 0.62, 0.86, 0.45), rot=(0, 0, -s * 36), seg=7, rings=1)
        lump(alarm.at((s * 0.6, -0.95, 0), (0, 0, s * 30)), "Relogio", GOLD, -0.12, 0.12, -0.22, 0.2, 0.0, 0.3, 0.06)
    # o de cabeça para baixo: os pezinhos para o teto
    arch = [(-1.1, -0.95), (1.1, -0.95), (1.1, 0.25), (0.85, 0.85), (0.35, 1.2), (-0.35, 1.2), (-0.85, 0.85), (-1.1, 0.25)]
    flip = clock(k, 6.55, 8.2, arch, 0.72, WALNUT_L, 8, 55, roll=180)
    puff(flip, "Relogio", WALNUT_D, soft(rect(2.8, 0.42, 0, -1.1), 0.14, 1), 0.0, 0.6, 0.12)
    for s in (-1, 1):
        lump(flip, "Relogio", GOLD, s * 0.95 - 0.2, s * 0.95 + 0.2, -1.6, -1.28, 0.05, 0.45, 0.08)
    slice_ = clock(k, 6.2, 5.25, [(-0.2, -1.15), (0.2, -1.15), (1.25, 0.62), (-1.25, 0.62)], 0.46, YELLOW, 10, 22, dy=0.02, rim=VELVET)  # a fatia de pizza
    puff(slice_, "Relogio", COPPER, soft(rect(2.8, 0.46, 0, 0.78), 0.2, 1), 0.0, 0.56, 0.14)
    clock(k, 8.55, 6.35, oval(0.62, 0.62, 6), 0.44, PETROL_D, 7, 50)
    clock(k, 8.6, 9.5, oval(0.6, 0.6, 10), 0.42, CORAL, 12, 5)
    clock(k, 14.45, 8.4, oval(1.2, 1.2, 12), 0.88, WALNUT_D, 9, 40)
    half = [(0.36, 0.8), (0.86, 0.12), (1.0, -0.42), (0.74, -0.9), (0.3, -1.1)]
    drop = [(0, 1.5)] + half + [(-u, v) for u, v in half[::-1]]
    clock(k, 15.3, 5.55, drop, 0.52, COPPER, 5, 12, dy=-0.25)  # a coxinha


def cuckoo(k):
    """O cuco da parede da esquerda, dormindo na tábua dele, com a plaquinha pendurada."""
    q = wall(k, "esquerda").at((17.6, 0.2, 0))
    puff(q, "Casinha", WALNUT_L, [(-1.75, 5.3), (1.75, 5.3), (1.75, 7.9), (0, 9.7), (-1.75, 7.9)], 0.0, 0.92, 0.14)
    q.box("Casinha", WALNUT_D, (4.1, 0.36, 0.9), pos=(0, 5.25, 0.48), r=0.12)
    for s in (-1, 1):
        q.at((s * 1.42, 8.82, 0.99), (0, 0, -s * 44)).box("Telhado", GREEN, (3.9, 0.36, 1.9), r=0.13)
        lump(q.at((s * 1.42, 8.82, 1.94), (0, 0, -s * 44)), "Telhado", GOLD, -1.75, 1.75, -0.34, -0.12, -0.1, 0.1, 0.06)
        q.at((s * 0.66, 8.35, 1.04), (0, s * 62, 0)).box("Portinha", VELVET, (0.62, 1.25, 0.1), pos=(s * 0.31, 0, 0))
    face(q.at((0, 6.5, 0)), 0.86, 0.92, 1, 50, n=12)
    q.decal("Vao", INK, [(-0.62, 7.7), (0.62, 7.7), (0.62, 8.5), (0.4, 8.88), (0, 9.02), (-0.4, 8.88), (-0.62, 8.5)], z=0.95)
    # a cama: a tábua, o travesseiro, o cobertor e só a cabeça do cuco de fora
    q.box("Casinha", WALNUT, (1.5, 0.18, 1.8), pos=(0, 7.72, 1.8))
    q.ball("Travesseiro", CREAM, 0.62, pos=(0, 7.98, 2.3), scale=(1.12, 0.42, 0.62), seg=7, rings=3)
    q.at((0, 7.8, 1.45), (0, 0, 0)).dome("Cobertor", VELVET, 0.72, 0.72, scale=(1, 1, 1.15), seg=9, rings=2)
    q.box("Cobertor", CREAM, (1.36, 0.14, 0.24), pos=(0, 8.32, 1.98), rot=(38, 0, 0))
    head = q.at((0, 8.46, 2.36), (8, 0, 17))
    head.ball("Cuco", YELLOW, 0.56, seg=8, rings=5)
    head.cyl("Bico", CORAL, 0.44, 0.2, pos=(0, -0.1, 0.62), axis="Z", r2=0.03, seg=5)
    for s in (-1, 1):
        head.wire("Olho", INK, [(s * 0.4, 0.14, 0.4), (s * 0.27, 0.03, 0.5), (s * 0.13, 0.12, 0.55)], 0.04, seg=3)
    head.cyl("Cuco", CORAL, 0.4, 0.12, pos=(0, 0.62, -0.06), rot=(-24, 0, 0), r2=0.02, seg=4)
    # a plaquinha
    for s in (-1, 1):
        q.wire("Cordao", WALNUT_D, [(s * 1.3, 5.2, 0.9), (s * 1.3, 4.75, 0.86)], 0.05, seg=3)
    puff(q, "Plaquinha", CREAM, soft(rect(4.2, 1.2, 0, 4.24), 0.3, 1), 0.7, 0.88, 0.12)
    for tongue, text in (("Pt", "VOLTO JÁ"), ("En", "BACK SOON")):
        k.m.separate("Aviso" + tongue)
        painted(q.at((0, 4.18, 0.91)), "Aviso" + tongue, VELVET_D, text, 0.52 if tongue == "Pt" else 0.45, 0.12, gap=0.3, space=0.36)


def armchair(k):
    """A poltrona de veludo, com a mesinha do cafezinho."""
    q = wall(k, "direita").at((-18.2, 0, 1.3), (0, 8, 0))
    for x in (-1.2, 1.2):
        turned(q, "Pe", GOLD, [(0.1, 0), (0.2, 0.62)], pos=(x, 0, 0.75), seg=6)
    q.box("Poltrona", VELVET_D, (3.1, 0.85, 2.1), pos=(0, 1.0, 0), r=0.2)
    puff(q.at((0, 1.4, 0.1), (-90, 0, 0)), "Poltrona", VELVET, soft(rect(2.15, 1.95), 0.4, 1), 0.0, 0.5, 0.3, steps=2)
    back = [(-1.45, 1.3), (1.45, 1.3), (1.6, 3.9), (1.25, 4.8), (0.5, 5.15), (-0.5, 5.15), (-1.25, 4.8), (-1.6, 3.9)]
    puff(q, "Poltrona", VELVET, back, -1.04, -0.4, 0.34, steps=2)
    for x, y in ((-0.6, 4.1), (0.6, 4.1), (0, 3.3)):  # os botões
        q.dome("Botao", GOLD, 0.12, 0.08, pos=(x, y, -0.42), rot=(90, 0, 0), seg=6, rings=1)
    for s in (-1, 1):
        q.box("Poltrona", VELVET_D, (0.52, 1.3, 1.9), pos=(s * 1.38, 1.9, 0.02))
        q.cyl("Poltrona", VELVET, 2.06, 0.4, pos=(s * 1.38, 2.6, 0.04), axis="Z", seg=8)
    t = wall(k, "direita").at((-14.6, 0, 1.2))
    turned(t, "Mesinha", WALNUT_D, [(0.62, 0.0), (0.16, 0.3), (0.14, 1.9)], seg=8)
    turned(t, "Mesinha", WALNUT_L, [(0.8, 1.86), (0.92, 1.98), (0.86, 2.1), (0, 2.1)], seg=10)
    turned(t, "Xicara", CREAM, [(0.24, 2.12), (0.36, 2.55)], pos=(0.1, 0, 0.1), seg=7)
    t.flat("Cafe", WALNUT_D, oval(0.33, 0.33, 7, 0.1, 0.1), y=2.5)


def portrait(k):
    """O retrato da fundadora: a capivara de cartola e monóculo."""
    q = wall(k, "direita").at((-18.2, 7.55, 0.05))
    q.decal("Retrato", PETROL_D, oval(1.55, 1.95, 14), z=0.06)
    coat = [(-1.3, -1.0), (-0.75, -0.55), (0.55, -0.55), (1.15, -0.95), (0.95, -1.45), (0.5, -1.8), (-0.5, -1.8), (-1.0, -1.45)]
    puff(q, "Retrato", VELVET_D, coat, 0.08, 0.26, 0.1)
    head = [(-0.72, -0.85), (0.42, -0.72), (0.98, -0.42), (1.12, 0.02), (1.04, 0.4), (0.5, 0.58), (0.0, 0.92), (-0.5, 0.92), (-0.82, 0.5), (-0.86, -0.2)]
    puff(q, "Retrato", WALNUT_L, head, 0.12, 0.42, 0.18, steps=2)
    puff(q, "Retrato", WALNUT, soft([(-0.78, 0.7), (-0.42, 0.7), (-0.42, 1.14), (-0.78, 1.14)], 0.14, 1), 0.2, 0.4, 0.08)
    q.decal("Retrato", WALNUT, [(0.78, 0.0), (1.06, -0.06), (1.02, 0.3), (0.8, 0.32)], z=0.45)
    ribbon(q, "Retrato", INK, [(0.62, -0.36), (0.86, -0.22), (1.06, -0.24)], 0.06, 0.45)
    ring = [(0.12 + 0.25 * math.cos(TURN * i / 8), 0.3 + 0.25 * math.sin(TURN * i / 8)) for i in range(8)]
    q.decal("Retrato", CREAM, ring, z=0.45)
    ribbon(q, "Retrato", GOLD, ring + ring[:1], 0.09, 0.48)
    ribbon(q, "Retrato", GOLD, [(0.12, 0.05), (-0.05, -0.4), (0.1, -0.8)], 0.05, 0.47)
    q.decal("Retrato", INK, oval(0.09, 0.09, 6, 0.16, 0.28), z=0.49)
    puff(q, "Retrato", INK, [(-0.95, 0.84), (0.62, 0.84), (0.62, 1.0), (0.3, 1.02), (0.36, 1.72), (-0.72, 1.72), (-0.64, 1.02), (-0.95, 1.0)], 0.3, 0.52, 0.06)
    q.decal("Retrato", VELVET, [(-0.62, 1.04), (0.28, 1.04), (0.3, 1.22), (-0.64, 1.22)], z=0.55)
    frame(q, "Moldura", GOLD, oval(1.95, 2.35, 16), oval(1.45, 1.85, 16), 0.04, 0.42, back=0.1)


def ceiling(k):
    """O teto: a tampa do relógio. Raios de nogueira em dois tons, o aro dourado, as doze horas acesas e a barra que segura as engrenagens."""
    down = k.at((0, 11.93, GEARS_Z), (90, 0, 0))  # x = x, y = z da sala, +z para baixo
    z0, z1, n = Z0 - GEARS_Z, Z1 - GEARS_Z, 28
    for i in range(n):
        a, b = TURN * (i - 0.5) / n, TURN * (i + 0.5) / n
        ray = [(r * math.cos(t), r * math.sin(t)) for r, t in ((9.4, a), (40, a), (40, b), (9.4, b))]
        for u, v, limit in ((-1, 0, -X), (1, 0, -X), (0, -1, -z1), (0, 1, z0)):
            ray = beyond(ray, u, v, limit)
        down.decal("Teto", WALNUT_L if i % 2 else WALNUT, ray)
    outer, crest, inner = (oval(r, r, 28) for r in (10.1, 9.75, 9.2))
    down.faces("Aro", WALNUT_D, [[(*a[i], z), (*a[(i + 1) % 28], z), (*b[(i + 1) % 28], y), (*b[i], y)]
                                 for a, z, b, y in ((outer, 0.0, crest, 0.5), (crest, 0.5, inner, 0.3)) for i in range(28)])
    down.decal("Teto", PETROL_D, oval(9.6, 9.6, 28), z=0.06)
    for i in range(12):
        q = down.at((0, 0, 0), (0, 0, 30 * i))
        long, w = (0.62, 0.24) if i % 3 == 0 else (0.42, 0.15)
        lump(q, "Luz", WARM, -w, w, 8.35 - long, 8.35 + long, 0.05, 0.22, 0.07, mat=NEON)
    k.box("Eixo", WALNUT_D, (18.6, 0.34, 1.0), pos=(0, 11.75, GEARS_Z))
    for x in (BIG_X, BIG_X - BIG[1] - SMALL[1]):
        k.cyl("Eixo", COPPER, 1.0, 0.34, pos=(x, 11.2, GEARS_Z), seg=6)


def lamps(k):
    """As lâmpadas: dois relógios de bolso acesos, pendurados pela argola no alto dos cantos do fundo, com o mostrador dos dois lados."""
    for x, hour, minute in ((-9.7, 2, 50), (9.7, 10, 10)):
        q = k.at((x, 9.95, 17.2), k=0.8)
        q.wire("Corrente", GOLD, [(0.42 * math.cos(TURN * i / 7), 1.94 + 0.42 * math.sin(TURN * i / 7), 0) for i in range(8)], 0.1, seg=3)
        q.box("Corrente", GOLD, (0.36, 0.4, 0.36), pos=(0, 1.38, 0))
        turned(q, "Lampada", GOLD, [(1.02, -0.26), (1.27, 0.0), (1.02, 0.26)], rot=(90, 0, 0), seg=14)
        for turn in (0, 180):
            p = q.at((0, 0, 0), (0, turn, 0))
            p.decal("Luz", WARM, oval(1.06, 1.06, 14), z=0.2, mat=NEON)
            for i in range(4):
                a = TURN * i / 4
                ribbon(p, "Marca", WALNUT_D, [(t * math.sin(a), t * math.cos(a)) for t in (0.7, 0.92)], 0.13, 0.24)
            for t, reach, w in (((hour + minute / 60) / 12, 0.5, 0.17), (minute / 60, 0.76, 0.12)):
                a = TURN * t
                ribbon(p, "Marca", WALNUT_D, [(-0.12 * math.sin(a), -0.12 * math.cos(a)), (reach * math.sin(a), reach * math.cos(a))], w, 0.27)


def front(k):
    """O lado de dentro da parede da porta: o papel, o lambri embaixo das vitrines, as molduras e o friso."""
    q = wall(k, "frente")

    def flat(label, color, *boxes):
        q.faces(label, color, [[(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)] for a, b, y0, y1, z in boxes])
    flat("Papel", PETROL, (-X, X, 9.9, 11.4, 0.05), (-6.6, -5.0, 0, 10, 0.05), (5.0, 6.6, 0, 10, 0.05), (-X, -16.4, 3, 10, 0.05), (16.4, X, 3, 10, 0.05))
    flat("Lambri", WALNUT_D, (-X, -5.6, 0.5, 3.1, 0.1), (5.6, X, 0.5, 3.1, 0.1))
    for s in (-1, 1):
        a, b = sorted((s * 5.6, s * X))
        rail(q, "Friso", GOLD, a, b, [(2.62, 0.1), (2.7, 0.6), (2.95, 0.72), (3.1, 0.56), (3.12, 0.0)])
        rail(q, "Rodape", WALNUT_D, a, b, [(0.0, 0.46), (0.5, 0.42), (0.68, 0.1)])
        for i in range(2):
            puff(q, "Lambri", WALNUT, soft(rect(4.9, 1.6, s * (8.5 + 5.5 * i), 1.64), 0.32, 1), 0.1, 0.32, 0.2)
        frame(q, "Batente", WALNUT_L, soft(rect(11.1, 8.0, s * 11.5, 6.5), 0.7, 1), soft(rect(9.9, 6.9, s * 11.5, 6.5), 0.5, 1), 0.05, 0.5, back=0.0)
    rail(q, "Cremalheira", GOLD, -X, X, [(10.6, 0.05), (10.7, 0.5), (11.1, 0.56), (11.26, 0.42)])
    rail(q, "Lambri", WALNUT, -X, X, [(11.24, 0.42), (11.5, 0.6), (11.93, 0.9)])


def room():
    m, k = model("SalaRelojoaria", ROOM_TRIS)
    paneling(k)
    columns(k)
    porthole(k, "esquerda", NICHE)
    porthole(k, "direita", -NICHE)
    clocks(k)
    cuckoo(k)
    armchair(k)
    portrait(k)
    ceiling(k)
    lamps(k)
    floor(k)
    front(k)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o balcão
def counter():
    m, k = model("MesaoRelojoaria", COUNTER_TRIS)
    curve = lambda a, b, n=28: boat(a, b, n, 3.4, 14.87)  # de z = 13 a 16,75
    shape = lambda a, b, y, n=28: level(curve(a, b, n), y)
    loft(k, "Rodape", WALNUT_D, [shape(4.95, 1.62, 0.0), shape(4.95, 1.62, 0.42), shape(4.8, 1.5, 0.52)])
    reeds = lambda a, b, y: level(even(curve(a, b, 72), 60, 0.12), y)
    loft(k, "Balcao", WALNUT, [reeds(4.8, 1.48, 0.5), reeds(5.05, 1.62, 1.6), reeds(4.95, 1.58, 2.72)], colors=(WALNUT, WALNUT, WALNUT_L, WALNUT_L))
    loft(k, "Friso", GOLD, [shape(4.98, 1.62, 2.6), shape(5.12, 1.73, 2.72), shape(5.1, 1.71, 2.9)])
    loft(k, "Tampo", WALNUT_L, [shape(5.2, 1.73, 2.86), shape(5.46, 1.87, 3.0), shape(5.42, 1.84, 3.14), shape(5.24, 1.71, 3.21)])
    k.flat("Tampo", WALNUT_L, curve(5.26, 1.72), y=3.205)
    for s in (-1, 1):  # o couro verde dos dois lados do caixa
        for color, g, y in ((GOLD, 0.0, 3.215), (GREEN, 0.1, 3.23)):
            k.flat("Couro", color, soft(rect(3.0 - g * 2, 2.5 - g * 2, s * 3.25, 14.87), 0.4 - g, 1), y=y)
    # na frente: a roda dentada com o mostrador e os dois losangos
    q = k.at((0, 1.62, 13.28), (0, 180, 0))
    puff(q, "Friso", GOLD, cog(12, 1.02, 0.16, 0.12), 0.0, 0.2, 0.07)
    face(q, 0.76, 0.18, 9, 25, WALNUT_D, 4, 12)
    for s in (-1, 1):
        puff(k.at((s * 2.85, 1.62, 13.36), (0, 180 - s * 4, 0)), "Friso", GOLD, [(0, -0.62), (0.4, 0), (0, 0.62), (-0.4, 0)], 0.0, 0.18, 0.14)
    # a luminária verde (à esquerda de quem chega)
    lamp = k.at((3.75, 3.22, 15.2), (0, 14, 0))
    turned(lamp, "Luminaria", GOLD, [(0.68, 0.0), (0.66, 0.14), (0.38, 0.26), (0.12, 0.34)], pos=(0, 0, 0.32), seg=10)
    lamp.tube("Luminaria", GOLD, [(0, 0.2, 0.32), (0, 1.62, 0.32), (0, 2.1, 0.02), (0, 2.08, -0.4)], 0.09, seg=5)
    arch = [(math.cos(math.radians(g)), math.sin(math.radians(g))) for g in range(200, -21, -44)]
    ends = ((-1.3, 0.3), (-1.12, 0.78), (-0.7, 1), (0.7, 1), (1.12, 0.78), (1.3, 0.3))  # (x, tamanho da volta): as pontas arredondadas
    grid(lamp, "Luminaria", GREEN, [[(x, 1.42 + 0.62 * t * y, -0.5 + 0.7 * t * z) for z, y in arch] for x, t in ends])
    lamp.faces("Luz", WARM, [[(-1.1, 1.24, 0.06), (-1.1, 1.24, -1.06), (1.1, 1.24, -1.06), (1.1, 1.24, 0.06)]], NEON)
    # a lupa de braço, em cima do relógio aberto (à direita)
    arm = k.at((-4.3, 3.22, 15.6))
    turned(arm, "Lupa", GOLD, [(0.5, 0.0), (0.46, 0.14), (0.12, 0.22)], seg=9)
    path = [(0, 0.15, 0), (0.05, 1.55, 0.15), (0.75, 2.05, -0.5), (1.25, 1.5, -1.15)]
    for a, b in zip(path, path[1:]):
        arm.tube("Lupa", GOLD, [a, b], 0.075, seg=5)
    for p in path[1:3]:
        arm.blob("Lupa", COPPER, 0.16, pos=p, sub=1)
    lens = arm.at((1.45, 1.22, -1.4), (52, 0, 0))
    lens.torus("Lupa", GOLD, 0.62, 0.11, rot=(0, 0, 0), seg=12, tseg=4)
    for turn in (0, 180):
        lens.at((0, 0, 0), (90 + turn, 0, 0)).decal("Vidro", C("CFF3FF"), oval(0.6, 0.6, 12), z=0.01, mat=GLASS)
    # o relógio aberto, as pecinhas e a chave de fenda
    up = k.at((-2.75, 3.24, 14.15), (-90, 0, 0))  # x = x, y = -z da sala, +z para cima
    puff(up, "Relogio", GOLD, oval(0.62, 0.62, 12), 0.0, 0.2, 0.08)
    face(up.at((0, 0, 0), (0, 0, 200)), 0.46, 0.2, 7, 5, WALNUT_D)
    for x, y, teeth, r, c in ((-1.0, 0.1, 7, 0.3, COPPER), (-1.55, -0.35, 6, 0.22, GOLD_L)):
        puff(up, "Relogio", c, [(x + u, y + v) for u, v in cog(teeth, r, 0.06, 0.06)], 0.0, 0.1, 0.01)
    tool = k.at((-3.35, 3.32, 14.95), (0, 24, 90))
    tool.cyl("Chave", VELVET, 0.7, 0.1, pos=(0, 0.4, 0), seg=6)
    tool.cyl("Chave", GOLD_L, 0.6, 0.045, pos=(0, -0.24, 0), seg=4)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o que se mexe
GEARS_Z, GEARS_TILT = 12.4, 99  # as duas ficam inclinadas 9 graus para a porta: assim se vê a roda inteira de quem entra
BIG, SMALL = (15, 4.8), (10, 3.2)  # (dentes, raio): a volta de uma tem de encaixar na da outra
BIG_X = 3.1


def gear(name, x, teeth, r, phase, spokes):
    m, k = model(name, ALIVE_TRIS // 2)
    g = k.at((x, 10.7, GEARS_Z), (GEARS_TILT, 0, 0))  # +z para baixo
    m.spin("Engrenagem", *pivot_of(g))
    n = teeth * 4
    outer = cog(teeth, r, 0.52, 0.42, phase)
    small = inset(outer, 0.13)
    inner = [((r - 1.5) * math.cos(phase + TURN * (i + 0.5) / teeth), (r - 1.5) * math.sin(phase + TURN * (i + 0.5) / teeth)) for i in range(teeth)]
    side = lambda a, za, b, zb: [[(*a[i], za), (*a[(i + 1) % n], za), (*b[(i + 1) % n], zb), (*b[i], zb)] for i in range(n)]
    g.faces("Engrenagem", GOLD, side(outer, -0.3, outer, 0.17) + side(outer, 0.17, small, 0.3))
    g.faces("Engrenagem", GOLD, [[(*small[(4 * i + j) % n], 0.3) for j in range(5)] + [(*inner[i], 0.3), (*inner[i - 1], 0.3)] for i in range(teeth)]
            + [[(*inner[(i + 1) % teeth], -0.2), (*inner[i], -0.2), (*inner[i], 0.3), (*inner[(i + 1) % teeth], 0.3)] for i in range(teeth)])
    for i in range(spokes):
        q = g.at((0, 0, 0), (0, 0, math.degrees(phase) + 360 * i / spokes))
        a, b, far = 0.52, 0.3, r - 1.4
        top, back = [(0.6, -a), (far, -b), (far, b), (0.6, a)], -0.15
        q.faces("Engrenagem", COPPER, [[(*p, 0.2) for p in top]] + [[(*p, back), (*c, back), (*c, 0.2), (*p, 0.2)] for p, c in (top[:2], top[2:])])
    turned(g, "Engrenagem", GOLD, [(1.05, 0.0), (0.95, 0.4), (0, 0.42)], rot=(90, 0, 0), seg=9)
    lump(g, "Engrenagem", COPPER, -0.36, 0.36, -0.36, 0.36, 0.4, 0.66, 0.05)  # o quadrado de dar corda
    for i in range(spokes):  # os rubis, um na ponta de cada raio
        a = phase + TURN * i / spokes
        g.decal("Engrenagem", RUBY, oval(0.26, 0.26, 5, (r - 1.05) * math.cos(a), (r - 1.05) * math.sin(a)), z=0.33)
    m.pivot()
    return m


def gears():
    """As duas do teto, com os dentes encaixados: o dente de uma cai no vão da outra."""
    away = math.pi  # a pequena fica para o -x da grande
    big = gear("VivoRelojoaria", BIG_X, *BIG, away, 5)
    small = gear("VivoRelojoaria2", BIG_X - BIG[1] - SMALL[1], *SMALL, TURN / SMALL[0] / 2, 5)
    return [big, small]


def build():
    return [room(), counter(), *gears()]


if __name__ == "__main__":
    lp.run(build)
