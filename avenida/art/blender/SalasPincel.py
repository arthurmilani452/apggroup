"""O pincel das salas por dentro da Sorveteria, da Relojoaria e do Arcade (SalaSorveteria.py, SalaRelojoaria.py e SalaArcade.py). Não gera
modelo nenhum sozinho.

O quadro de uma sala (o mesmo do Interior das lojas grandes): a origem fica no piso, no meio da parede da frente; z vai para o FUNDO, y para
cima e x é a largura. Quem ENTRA pela porta vê o x positivo do lado ESQUERDO. Por dentro: x de -17 a 17, z de 0,6 a 27, y de 0 a 12.
Já está lá e fica: o balcão de 8 x 2,9 x 3 em (0, 15) com o tampo em y = 3,2, os pedestais em (-10,5, 9,5), (10,5, 9,5) e (0, 20,5), os dois
móveis no fundo em x = -11 e x = 11, a porta (|x| até 5) e as vitrines (|x| de 6,5 a 16,5, y de 3 a 10).

wall(k, lado) devolve o pincel de uma parede: x para a DIREITA de quem olha para ela, y para cima e +z para dentro da sala:
  fundo: x = -x da sala; esquerda (x = 17): x = z da sala; direita (x = -17): x = -z da sala; frente (a da porta): x = x da sala."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from CasaDentroA import Kit, along, ccw, cushion, dark, letters, lump, oval, rect, soft  # noqa: E402,F401
from mathutils import Vector  # noqa: E402

NEON, METAL, GLASS = "Neon", "Metal", "Glass"
X, Z0, Z1, H = 17.0, 0.6, 27.0, 12.0  # a sala por dentro
DOOR, WINDOW = (5.0, 10.0), (6.5, 16.5, 3.0, 10.0)  # a porta (meia largura, altura) e a vitrine (|x| de, até, y de, até)
COUNTER = (0.0, 3.2, 15.0)  # o meio do tampo do balcão
ROOM_TRIS, COUNTER_TRIS, ALIVE_TRIS = 5500, 1500, 900  # a cota de cada modelo no Roblox
SLACK = 1.06  # dá para desenhar um pouco acima da cota: o lighten ainda tira as faces que ninguém vê
VIEW = (-0.35, 0.55, -1)  # de onde a folha de prévia olha: por cima da porta
WALLS = {"fundo": ((0, 0, Z1), (0, 180, 0)), "esquerda": ((X, 0, 0), (0, -90, 0)), "direita": ((-X, 0, 0), (0, 90, 0)),
         "frente": ((0, 0, Z0), (0, 0, 0))}
SPAN = {"fundo": (-X, X), "esquerda": (Z0, Z1), "direita": (-Z1, -Z0), "frente": (-X, X)}
MITRE = {"fundo": (1, 1), "esquerda": (0, 1), "direita": (1, 0), "frente": (0, 0)}  # a moldura encontra a da parede do fundo e morre na da porta
TURN = 2 * math.pi


def C(h):
    """A cor "RRGGBB"."""
    return lp.rgb(*(int(h[i:i + 2], 16) for i in (0, 2, 4)))


class Room(lp.Model):
    """O modelo de uma sala: a cota (quota) vale para o que vai ao Roblox, depois do lighten."""

    def __init__(self, name, quota):
        super().__init__(name, limit=int(quota * SLACK), view=VIEW, sharp=lp.ORGANIC_ANGLE)
        self.quota = quota

    def build_files(self, out_dir=lp.OUT, render=True):
        stats = super().build_files(out_dir, render)
        if stats["triangles"] > self.quota:
            raise SystemExit(f"{self.name}: {stats['triangles']} triângulos (cota {self.quota})")
        stats["limit"] = self.quota
        return stats


def model(name, quota):
    """(o modelo, o pincel dele)."""
    m = Room(name, quota)
    return m, Kit(m)


def wall(k, side):
    return k.at(*WALLS[side])


def mix(a, b, t):
    """A cor entre a e b."""
    return tuple(int(round(p + (q - p) * t)) for p, q in zip(a, b))


def grid(k, label, color, rows, mat="", closed=False, colors=None):
    """Superfície por linhas de pontos, de baixo para cima e da esquerda para a direita de quem olha. closed: a linha dá a volta (anti-horário
    visto de cima, para a frente ficar do lado de fora). colors: outra cor para cada coluna, em roda."""
    n = len(rows[0])
    loops = {}
    for a, b in zip(rows, rows[1:]):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            quad = [a[i], a[j], b[j], b[i]]
            quad = [p for q, p in enumerate(quad) if p != quad[q - 1]]
            loops.setdefault(i % len(colors) if colors else 0, []).append(quad)
    for i, group in loops.items():
        k.faces(label, colors[i] if colors else color, group, mat)


def rail(k, label, color, x0, x1, profile, mitre=(0, 0), mat="", ends=(False, False)):
    """Moldura deitada ao longo da parede: profile [(y, z), ...] de baixo para cima. mitre: quanto cada ponta recua por stud de fundo (1 no
    canto da sala, para encontrar a moldura da outra parede). ends: fecha a ponta."""
    rows = [[(x0 + mitre[0] * z, y, z), (x1 - mitre[1] * z, y, z)] for y, z in profile]
    grid(k, label, color, rows, mat)
    for end, x, s in ((ends[0], x0, 1), (ends[1], x1, -1)):
        if end:
            loop = [(x, y, z) for y, z in profile] + [(x, profile[-1][0], 0), (x, profile[0][0], 0)]
            k.faces(label, color, [loop[::s]], mat)


def around(k, label, color, profile, sides=("fundo", "esquerda", "direita"), mat=""):
    """A mesma moldura em várias paredes, com os cantos em esquadria."""
    for side in sides:
        a, b = SPAN[side]
        rail(wall(k, side), label, color, a, b, profile, MITRE[side], mat)


def inset(points, d):
    """O contorno (anti-horário) d para dentro, com o mesmo número de pontos."""
    ps = [Vector(p) for p in points]
    n = len(ps)
    out = []
    for i in range(n):
        a, b = (ps[i] - ps[i - 1]).normalized(), (ps[(i + 1) % n] - ps[i]).normalized()
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        s = na + nb
        out.append(tuple(ps[i] + s / max(s.dot(na), 0.6) * d))
    return out


def puff(k, label, color, outline, z0, z1, b=None, steps=1, mat="", top=True, skip=None):
    """Um desenho gordinho encostado na parede: o contorno (x, y) sai de z0 e arredonda até a frente, em z1, b para dentro. Sem as costas.
    skip(p, q): os lados do contorno que não aparecem (a emenda com o teto)."""
    b = (z1 - z0) if b is None else b
    outline = ccw(outline)
    rings = []
    for s in range(steps + 1):
        a = math.pi / 2 * s / steps
        d, z = b * (1 - math.cos(a)), z0 + (z1 - z0) * math.sin(a)
        rings.append([(x, y, z) for x, y in (inset(outline, d) if d > 1e-6 else outline)])
    n = len(outline)
    loops = []
    for low, high in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            if skip and skip(outline[i], outline[j]):
                continue
            loops.append([low[i], low[j], high[j], high[i]])
    if top:
        loops.append(rings[-1])
    k.faces(label, color, loops, mat)


def drip_edge(drips, a, b, crest):
    """A beira de baixo de uma calda, da esquerda para a direita: arcos entre as gotas e a barriga redonda na ponta de cada uma.
    drips = [(meio, meia largura, y da ponta)]. Devolve os pontos e os índices do alto de cada arco."""
    pts, cuts, prev = [(a, crest)], [0], None
    for cx, w, tip in drips:
        left = cx - w
        if prev is None:
            half = min(0.9, left - a - 0.05)
            pts += [(left - half, crest), (left - half * 0.3, crest - half * 0.3), (left, crest - half)]
        else:
            half, mid = (left - prev) / 2, (left + prev) / 2
            hh = min(1.1, 0.35 + half * 0.7)
            pts += [(mid + half * math.cos(math.radians(g)), crest - hh + hh * math.sin(math.radians(g))) for g in (180, 135, 90, 45, 0)]
            cuts.append(len(pts) - 3)
        r = w * 1.24
        cy = tip + r
        pts += [(cx + r * math.cos(math.radians(g)), cy + r * math.sin(math.radians(g))) for g in (165, 213, 247, 293, 327, 375)]
        prev = cx + w
    half = min(0.9, b - prev - 0.05)
    pts += [(prev, crest - half), (prev + half * 0.3, crest - half * 0.3), (prev + half, crest), (b, crest)]
    cuts.append(len(pts) - 1)
    return pts, cuts


def drape(k, label, color, drips, a, b, crest, top, z0, z1, soften=0.42, mat="", bend=None):
    """A calda que desce de `top` numa parede, de a até b: a beira redonda de z0 a z1 e a frente cortada em um pedaço por gota (um polígono
    só, comprido, enche de riscos a sombra lisa). bend(x, y, z): leva cada ponto para uma parede curva (a barriga do balcão)."""
    edge, cuts = drip_edge(drips, a, b, crest)
    n = len(edge)
    inner = []
    for i, p in enumerate(edge):
        if i in (0, n - 1):
            inner.append((p[0], p[1] + soften))
            continue
        d1 = (Vector(p) - Vector(edge[i - 1])).normalized()
        d2 = (Vector(edge[i + 1]) - Vector(p)).normalized()
        n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x))
        s = n1 + n2
        inner.append(tuple(Vector(p) + s / max(s.dot(n1), 0.7) * soften))
    loops = [[(*edge[i], z0), (*edge[i + 1], z0), (*inner[i + 1], z1), (*inner[i], z1)] for i in range(n - 1)]
    loops += [[(*p, z1) for p in inner[c:d + 1]] + [(inner[d][0], top, z1), (inner[c][0], top, z1)] for c, d in zip(cuts, cuts[1:])]
    k.faces(label, color, [[bend(*p) for p in loop] for loop in loops] if bend else loops, mat)


def ring(k, label, color, outer, inner, z, mat=""):
    """A faixa chata entre dois contornos (anti-horários) com o mesmo número de pontos."""
    n = len(outer)
    k.faces(label, color, [[(*outer[i], z), (*outer[(i + 1) % n], z), (*inner[(i + 1) % n], z), (*inner[i], z)] for i in range(n)], mat)


def frame(k, label, color, outer, inner, z0, z1, mat="", back=0.0):
    """Moldura gordinha entre dois contornos com o mesmo número de pontos: sobe de z0 na beira de fora, tem a crista em z1 e desce por
    dentro até `back`."""
    outer, inner = ccw(outer), ccw(inner)
    n = len(outer)
    lerp = lambda t: [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(outer, inner)]
    rings = [(outer, z0), (lerp(0.28), z1), (lerp(0.72), z1), (inner, back)]
    loops = []
    for (a, za), (b, zb) in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            loops.append([(*a[i], za), (*a[j], za), (*b[j], zb), (*b[i], zb)])
    k.faces(label, color, loops, mat)


def loft(k, label, color, rings, mat="", bottom=False, top=False, colors=None):
    """Superfície por anéis de pontos [(x, y, z), ...] de baixo para cima (cada anel anti-horário visto de cima)."""
    grid(k, label, color, rings, mat, closed=True, colors=colors)
    if bottom:
        k.faces(label, color, [rings[0][::-1]], mat)
    if top:
        k.faces(label, color, [rings[-1]], mat)


def level(outline, y):
    """O contorno (x, z) deitado na altura y, no sentido que o loft quer (anti-horário visto de cima, a frente para fora)."""
    return [(x, y, z) for x, z in ccw(outline)[::-1]]


def turned(k, label, color, profile, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=12, mat="", wave=None, a0=0.0, a1=TURN, colors=None):
    """Torno sem tampa (o fundo que encosta não gasta triângulo): profile [(raio, y), ...] de baixo para cima. wave(i, j): quanto o raio do
    ponto i da linha j muda (1 = nada). a0, a1: só um pedaço da volta."""
    q = k.at(pos, rot, scale)
    whole = abs(a1 - a0 - TURN) < 1e-6
    rows = []
    for j, (r, y) in enumerate(profile):
        row = []
        for i in range(seg if whole else seg + 1):
            a = a0 + (a1 - a0) * i / seg
            rr = r * (wave(i, j) if wave else 1)
            row.append((rr * math.cos(a), y, -rr * math.sin(a)) if r > 1e-6 else (0.0, y, 0.0))
        rows.append(row)
    grid(q, label, color, rows, mat, closed=whole, colors=colors)


def boat(length, depth, n=32, power=2.6, z=COUNTER[2]):
    """O contorno de um balcão visto de cima (x, z): comprido, com as pontas redondas (power 2: elipse; quanto mais, mais quadrado)."""
    out = []
    for i in range(n):
        c, s = math.cos(TURN * i / n), math.sin(TURN * i / n)
        out.append((length * math.copysign(abs(c) ** (2 / power), c), z + depth * math.copysign(abs(s) ** (2 / power), s)))
    return out


def even(points, n, d=0.0):
    """O contorno fechado em n pontos igualmente espaçados; d: cada segundo ponto entra d (os meios canudos em pé de um balcão)."""
    ps = [Vector(p) for p in ccw(points)]
    ends = ps[1:] + ps[:1]
    sizes = [(b - a).length for a, b in zip(ps, ends)]
    out, i, gone = [], 0, 0.0
    for j in range(n):
        at = sum(sizes) * j / n
        while gone + sizes[i] < at:
            gone += sizes[i]
            i += 1
        out.append(tuple(ps[i].lerp(ends[i], (at - gone) / sizes[i])))
    if not d:
        return out
    low = inset(out, d)
    return [low[j] if j % 2 else out[j] for j in range(n)]


def ribbon(k, label, color, points, w, z=0.0, mat=""):
    """Um traço pintado de largura w (x, y), com as quinas em esquadria; se o último ponto repete o primeiro, o traço fecha."""
    ps = [Vector(p) for p in points]
    loop = len(ps) > 2 and (ps[0] - ps[-1]).length < 1e-6
    if loop:
        ps = ps[:-1]
    n = len(ps)
    sides = []
    for i, p in enumerate(ps):
        before = (p - ps[i - 1]).normalized() if i or loop else None
        after = (ps[(i + 1) % n] - p).normalized() if i < n - 1 or loop else None
        a, b = before or after, after or before
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        s = na + nb
        off = s / max(s.dot(na), 0.5) * w / 2
        sides.append((tuple(p - off), tuple(p + off)))
    pairs = [(i, (i + 1) % n) for i in range(n if loop else n - 1)]
    k.faces(label, color, [[(*sides[i][0], z), (*sides[j][0], z), (*sides[j][1], z), (*sides[i][1], z)] for i, j in pairs], mat)


# letra de traço: (largura, traços) num quadro de 0 a 1
STROKES = {
    "A": (0.8, [[(0, 0), (0.5, 1), (1, 0)], [(0.22, 0.34), (0.78, 0.34)]]),
    "Á": (0.8, [[(0, 0), (0.5, 1), (1, 0)], [(0.22, 0.34), (0.78, 0.34)], [(0.4, 1.16), (0.72, 1.42)]]),
    "B": (0.66, [[(0.55, 0.52), (0, 0.52), (0, 1), (0.6, 1), (0.88, 0.88), (0.88, 0.64), (0.6, 0.52), (1, 0.38), (1, 0.12), (0.64, 0), (0, 0), (0, 0.52)]]),
    "C": (0.72, [[(1, 0.84), (0.72, 1), (0.3, 1), (0, 0.72), (0, 0.28), (0.3, 0), (0.72, 0), (1, 0.16)]]),
    "J": (0.56, [[(0.9, 1), (0.9, 0.24), (0.66, 0), (0.24, 0), (0, 0.24)]]),
    "K": (0.7, [[(0, 0), (0, 1)], [(1, 1), (0.1, 0.46)], [(0.36, 0.6), (1, 0)]]),
    "L": (0.5, [[(0, 1), (0, 0), (1, 0)]]),
    "N": (0.74, [[(0, 0), (0, 1), (1, 0), (1, 1)]]),
    "O": (0.8, [[(0.3, 0), (0.7, 0), (1, 0.28), (1, 0.72), (0.7, 1), (0.3, 1), (0, 0.72), (0, 0.28), (0.3, 0)]]),
    "S": (0.66, [[(0.98, 0.86), (0.72, 1), (0.28, 1), (0, 0.82), (0.04, 0.6), (0.96, 0.4), (1, 0.18), (0.72, 0), (0.28, 0), (0.02, 0.14)]]),
    "T": (0.68, [[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]]),
    "V": (0.8, [[(0, 1), (0.5, 0), (1, 1)]]),
    "1": (0.36, [[(0, 0.74), (0.7, 1), (0.7, 0)]]),
    "8": (0.66, [[(0.5, 0.54), (0.1, 0.7), (0.1, 0.87), (0.34, 1), (0.66, 1), (0.9, 0.87), (0.9, 0.7), (0.5, 0.54)],
                 [(0.5, 0.54), (0, 0.36), (0, 0.16), (0.3, 0), (0.7, 0), (1, 0.16), (1, 0.36), (0.5, 0.54)]]),
    "9": (0.66, [[(0.98, 0.62), (0.7, 0.44), (0.3, 0.44), (0, 0.6), (0, 0.84), (0.3, 1), (0.7, 1), (0.98, 0.84), (0.98, 0.3), (0.7, 0), (0.18, 0)]]),
}


KERN = {"LT": 0.24}  # o vão que duas letras vizinhas perdem, em alturas de letra: sem isto "VOLTO" vira "VOL TO"


def painted(k, label, color, text, height, w, z=0.0, gap=0.34, space=0.5):
    """Uma palavra pintada numa placa, em letra de traço, centrada na origem do pincel. Devolve a largura."""
    x, strokes = 0.0, []
    for i, ch in enumerate(text):
        if ch == " ":
            x += height * space
            continue
        wide, lines = STROKES[ch]
        strokes += [[(x + u * wide * height, (v - 0.5) * height) for u, v in line] for line in lines]
        x += (wide + gap - KERN.get(text[i:i + 2], 0.0)) * height
    x -= gap * height
    for line in strokes:
        ribbon(k, label, color, [(u - x / 2, v) for u, v in line], w, z)
    return x


def cog(teeth, r, deep=0.42, tall=0.36, phase=0.0):
    """O contorno de uma engrenagem de dentes gordos: r é o raio onde as duas se encontram; deep para dentro, tall para fora. O dente 0
    fica no ângulo `phase`."""
    step = TURN / teeth
    out = []
    for i in range(teeth):
        a = phase + i * step
        out += [(q * math.cos(a + d * step), q * math.sin(a + d * step)) for q, d in ((r - deep, -0.31), (r + tall, -0.17), (r + tall, 0.17), (r - deep, 0.31))]
    return out


def grains(k, label, colors, spots, size=(0.62, 0.2), height=0.16, seed=1):
    """Granulado de sorvete em relevo: spots [(x, y, z), ...] na frente de uma parede ou, com o pincel virado, do teto."""
    rng = random.Random(seed)
    for i, p in enumerate(spots):
        q = k.at(p, (0, 0, rng.uniform(0, 180)))
        w, h = size
        lump(q, label, colors[i % len(colors)], -w / 2, w / 2, -h / 2, h / 2, -0.04, height, h * 0.34)


def spread(count, box, gap, seed, ok=None):
    """`count` pontos espalhados no retângulo box = (x0, x1, y0, y1), a pelo menos gap um do outro e onde ok(x, y) deixa."""
    rng = random.Random(seed)
    out = []
    for _ in range(count * 60):
        x, y = rng.uniform(box[0], box[1]), rng.uniform(box[2], box[3])
        if all(math.hypot(x - a, y - b) > gap for a, b in out) and (ok is None or ok(x, y)):
            out.append((x, y))
            if len(out) == count:
                break
    return out


def pivot_of(k):
    """(ponto, eixo) do pincel k no quadro da sala, para o Model.spin: a origem dele e o +z."""
    a, b = Vector(k.spot(0, 0, 0)), Vector(k.spot(0, 0, 1))
    return tuple(a), tuple(b - a)


def helix(center, radius, y0, y1, turns, seg, start=0.0):
    """Pontos de uma espiral de pé; radius(t) com t de 0 (embaixo) a 1 (em cima)."""
    n = int(round(turns * seg))
    out = []
    for i in range(n + 1):
        t = i / n
        a = start + TURN * turns * t
        r = radius(t)
        out.append((center[0] + r * math.cos(a), y0 + (y1 - y0) * t, center[1] - r * math.sin(a)))
    return out
