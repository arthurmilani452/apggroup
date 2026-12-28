"""A fera da polícia (PolOnca, Config.BeastLook): a onça-pintada da tropa, no lugar de um dos dois policiais do Bairro Nobre e do Centro Financeiro.

Bicho de quatro patas, do tamanho de um carro pequeno: cabeça e patas enormes, pelo laranja com rosetas, barriga e focinho creme, e por cima a armadura azul-noite e azul
vivo com beirada de ouro: a máscara de sobrancelha brava com a crista, a juba de lâminas, a coleira com as quatro bolhas da sirene, a sela, as ombreiras, as manoplas e as caneleiras.

Cada rótulo começa pelo osso em que a peça vai (Torso, Hip, Head, Jaw, TailA, TailB, ArmR, ForeR, HandR, LegR, ShinR, FootR e os da esquerda: Shared/BeastRig) e cada
par (rótulo, cor) é uma peça. A peça <osso>Pele é o osso; as outras vão soldadas nela. As juntas estão no Config.BeastLook.Rig: o que muda aqui muda lá."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402

TRIS = 4500
UP, SIDE = Vector((0, 1, 0)), Vector((1, 0, 0))

FUR = lp.rgb(244, 142, 40)
CREAM = lp.rgb(255, 238, 206)
SPOT = lp.rgb(54, 28, 30)
NIGHT = lp.rgb(20, 26, 66)
BLUE = lp.rgb(44, 116, 255)
GOLD = lp.rgb(255, 196, 46)
ICE = lp.rgb(92, 214, 255)
EYE = lp.rgb(240, 250, 255)
IRIS = lp.rgb(36, 150, 255)
INK = lp.rgb(16, 16, 30)
RED, SIREN_BLUE = lp.rgb(255, 46, 60), lp.rgb(40, 150, 255)
TONGUE = lp.rgb(255, 118, 132)


def power(v, p):
    return math.copysign(abs(v) ** p, v)


def flow(rows, t):
    """O ponto t (0 a 1) da curva macia que passa pelas linhas de números (Catmull-Rom)."""
    n = len(rows) - 1
    u = min(max(t, 0.0), 1.0) * n
    i = min(n - 1, int(u))
    u -= i
    p = [rows[max(0, i - 1)], rows[i], rows[i + 1], rows[min(n, i + 2)]]
    return [0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for a, b, c, d in zip(*p)]


class Carne:
    """Um pedaço do bicho: anéis pelo caminho do osso. rows = (x, y, z, meia largura, para um lado, para o outro): o primeiro lado é o de cima no tronco (o caminho vai
    para a frente) e o da frente na perna (o caminho desce). floor = a sola é chata nesta altura."""

    def __init__(self, rows, square=2.0, floor=None, toes=None):
        self.rows, self.square, self.floor, self.toes = rows, square, floor, toes
        self.net = None  # a malha da pele: (os graus dos lados, as partes do caminho com anel)

    def at(self, t):
        return flow(self.rows, t)

    def frame(self, t):
        a, b = self.at(max(0, t - 0.02)), self.at(min(1, t + 0.02))
        axis = Vector((0, b[1] - a[1], b[2] - a[2])).normalized()
        return axis, SIDE.cross(axis)

    def raw(self, turn, t, grow=0.0):
        """turn em graus a partir do primeiro lado, para a direita do bicho."""
        x, y, z, w, f, b = self.at(t)
        _, lift = self.frame(t)
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        s, c = power(s, 2 / self.square), power(c, 2 / self.square)
        p = Vector((x, y, z)) + SIDE * ((w + grow) * s) + lift * (((f if c > 0 else b) + grow) * c)
        if self.toes:  # os quatro dedos: a frente da pata em gomos
            start, bump = self.toes
            k = min(1.0, max(0.0, (t - start) / (1 - start)))
            if k > 0 and c > -0.2:
                p += lift * (bump * k * math.cos(math.radians(turn * 9 + 180)) * max(0.0, c + 0.2))
        if self.floor is not None:
            p.y = max(p.y, self.floor)
        return p

    def normal(self, turn, t):
        x, y, z = self.at(t)[:3]
        a = self.raw(turn + 3, t) - self.raw(turn - 3, t)
        b = self.raw(turn, min(1, t + 0.02)) - self.raw(turn, max(0, t - 0.02))
        n = a.cross(b)
        if n.length < 1e-9:
            return (self.raw(turn, t) - Vector((x, y, z))).normalized()
        n.normalize()
        return n if n.dot(self.raw(turn, t) - Vector((x, y, z))) > 0 else -n

    def on(self, turn, t, lift=0.0):
        p = self.raw(turn, t)
        return p + self.normal(turn, t) * lift if lift else p

    def near(self, z=None, y=None):
        """A parte do caminho (0 a 1) em que ele passa por esta altura ou profundidade."""
        k, v = (2, z) if y is None else (1, y)
        return min((abs(self.at(i / 200)[k] - v), i / 200) for i in range(201))[1]

    def around(self, t):
        """Quanto mede a volta do anel, em studs por grau (para as manchas não esticarem)."""
        _, _, _, w, f, b = self.at(t)
        return math.pi * (w + (f + b) / 2) / 360

    def along(self, t):
        a, b = self.at(max(0, t - 0.02)), self.at(min(1, t + 0.02))
        return (Vector(b[:3]) - Vector(a[:3])).length / (min(1, t + 0.02) - max(0, t - 0.02))

    def skin(self, turn, t, lift):
        """O ponto na pele como ela é de verdade, com as facetas (o `on` fica na curva ideal, um pouco acima do meio de cada uma)."""
        turns, levels = self.net
        t, turn = min(max(t, levels[0]), levels[-1]), turn % 360
        j = max(i for i in range(len(levels) - 1) if levels[i] <= t)
        k = max(i for i in range(len(turns)) if turns[i] <= turn)
        a, b = turns[k], turns[k + 1] if k + 1 < len(turns) else 360
        u, v = (turn - a) / (b - a), (t - levels[j]) / (levels[j + 1] - levels[j])
        low, high = (self.raw(a, s).lerp(self.raw(b, s), u) for s in levels[j:j + 2])
        return low.lerp(high, v) + self.normal(turn, t) * lift

    def spot(self, turn, t):
        """Um pedaço da pele virado mapa: on(para o lado, pelo caminho, quanto sai), em studs."""
        k, run = self.around(t), self.along(t)
        return lambda a, b, lift=0.0: self.skin(turn + a / k, t + b / run, lift)


class Fera(lp.Model):
    """O modelo do bicho: cada par (rótulo, cor) é uma peça (o rótulo começa pelo osso)."""

    def __init__(self, name):
        super().__init__(name, limit=TRIS, view=(-1.0, 0.42, -1.25), sharp=lp.ORGANIC_ANGLE)
        self.attach("R15", (0, 0, 0), (2, 2, 1))  # soldado nos ossos: cada um mexe, então nenhuma face escondida sai

    def join(self, label, color, material, mesh):
        key = (lp.hexcolor(color), material, label)
        group = self.groups.get(key)
        if group is None:
            group = {"label": label, "labels": {label}, "color": color, "material": material, "bm": lp.bmesh.new()}
            self.groups[key] = group
        group["bm"].from_mesh(mesh)
        lp.bpy.data.meshes.remove(mesh)

    def open(self, label, color, shape, middle, material=""):
        """Uma forma aberta (placa, mancha), virada para longe de `middle` (um ponto, ou uma função ponto -> ponto)."""
        bm = lp.bmesh.new()
        shape(bm)
        lp.bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        for island in lp._islands(bm):
            out = sum(f.calc_area() * f.normal.dot(f.calc_center_median() - Vector(middle(f.calc_center_median()) if callable(middle) else middle)) for f in island)
            if out < 0:
                lp.bmesh.ops.reverse_faces(bm, faces=island)
        mesh = lp.bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        self.join(label, color, material, mesh)


# ---------------------------------------------------------------------------
# formas
# ---------------------------------------------------------------------------

def flesh(m, label, color, body, turns, levels, tips=(0.0, 0.0), under=()):
    """A pele de um pedaço: turns = quantos lados (ou os ângulos deles); levels = as partes do caminho com anel; tips = o bico de cada ponta (quanto passa dela; None =
    aberta); under = o que a armadura do mesmo osso tapa, e por isso não se desenha: (do anel, ao anel, de que grau, a que grau)."""
    turns = [360 * k / turns for k in range(turns)] if isinstance(turns, int) else turns
    n = len(turns)
    body.net = (list(turns), list(levels))

    def hidden(level, k):
        a, b = turns[k], turns[(k + 1) % n] + (360 if k == n - 1 else 0)
        mid = ((a + b) / 2 + 180) % 360 - 180
        half = (b - a) / 2
        return any(lo <= level < hi and mid - half >= frm - 0.1 and mid + half <= to + 0.1 for lo, hi, frm, to in under)

    def shape(bm):
        rows = [[bm.verts.new(body.raw(turn, t)) for turn in turns] for t in levels]
        for level, (a, b) in enumerate(zip(rows, rows[1:])):
            for k in range(n):
                if not hidden(level, k):
                    bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        for row, t, tip, way in ((rows[0], levels[0], tips[0], -1), (rows[-1], levels[-1], tips[1], 1)):
            if tip is None:
                continue
            top = bm.verts.new(Vector(body.at(t)[:3]) + body.frame(t)[0] * (way * tip))
            for k in range(n):
                bm.faces.new((row[k], row[(k + 1) % n], top))
        lp.bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    m.open(label, color, shape, inner(body))


def lathe(m, label, color, body, n, profile, cap=False):
    """Um aro em volta do osso: profile = (parte do caminho, quanto sai da pele). cap = tampado no começo (a manopla é oca, e o cotovelo dobra)."""
    rows = [[body.on(360 * k / n, t, g) for k in range(n + 1)] for t, g in profile]

    def shape(bm):
        sheet(bm, rows)
        if cap:
            top = bm.verts.new(body.at(profile[0][0])[:3])
            ring = [bm.verts.new(p) for p in rows[0][:-1]]
            for k in range(n):
                bm.faces.new((ring[k], ring[(k + 1) % n], top))
        lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    at, core = Vector(body.at(min(1.0, profile[0][0] + 0.12))[:3]), inner(body)
    m.open(label, color, shape, (lambda p: at) if cap else core)


def sheet(bm, rows):
    made = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(made, made[1:]):
        for k in range(len(a) - 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))


def plate(m, label, color, body, rows, cols, grow, puff=0.0, bare=""):
    """Uma placa da armadura: rows = (parte do caminho, de que grau, a que grau). O meio fica mais alto que a beirada (puff). Devolve a volta dela: [(ponto, para fora)];
    bare = a beirada que fica embaixo de outra placa ("first" ou "last") e não leva friso."""
    return shell(m, label, color, body, [[(t, a + (b - a) * i / cols) for i in range(cols + 1)] for t, a, b in rows], grow, puff, bare)


def shell(m, label, color, body, net, grow, puff=0.0, bare=""):
    grid = []
    for j, row in enumerate(net):
        v = 2 * j / (len(net) - 1) - 1
        line = []
        for i, (t, turn) in enumerate(row):
            u = 2 * i / (len(row) - 1) - 1
            line.append((body.on(turn, t, grow + puff * (1 - u * u) * (1 - v * v)), body.normal(turn, t)))
        grid.append(line)
    m.open(label, color, lambda bm: sheet(bm, [[p for p, _ in line] for line in grid]), inner(body))
    if bare == "first":
        return [line[0] for line in grid] + grid[-1][1:] + [line[-1] for line in grid[:-1]][::-1]
    if bare == "last":
        return [line[0] for line in grid[::-1]] + grid[0][1:] + [line[-1] for line in grid[1:]]
    return grid[0] + [line[-1] for line in grid[1:]] + grid[-1][::-1][1:] + [line[0] for line in grid[1:-1]][::-1]


def inner(body):
    """O ponto do osso mais perto: para longe dele é para fora."""
    path = [Vector(body.at(i / 24)[:3]) for i in range(25)]
    return lambda p: min(path, key=lambda q: (q - p).length)


def trim(m, label, color, edge, half=0.06, high=0.06, low=0.1, closed=True, flat=False):
    """O friso de ouro em cima da beirada: uma telha que desce até o que está embaixo (flat = só a face de cima, a metade do peso). edge = [(ponto, para fora)]."""
    n = len(edge)
    middle = sum((p for p, _ in edge), Vector()) / n

    def shape(bm):
        rows = []
        for i, (p, out) in enumerate(edge):
            a = edge[(i - 1) % n][0] if closed or i > 0 else p
            b = edge[(i + 1) % n][0] if closed or i < n - 1 else p
            along = (b - a).normalized()
            side = along.cross(out).normalized()
            if side.dot(p - middle) < 0:
                side = -side
            if flat:
                rows.append([p + side * half - out * low, p - side * half * 0.4 + out * high * 0.7])
            else:
                rows.append([p + side * half - out * low, p + side * half * 0.3 + out * high, p - side * half - out * low * 0.4])
        for a, b in zip(rows, rows[1:] + (rows[:1] if closed else [])):
            sheet(bm, [a, b])
        lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    m.open(label, color, shape, lambda p: min(((q - p).length, tuple(q - out * 0.4)) for q, out in edge)[1])


def blade(m, label, color, foot, out, bend, long, wide, thick=0.1, hook=0.35, flat=None, sink=0.1):
    """Uma lâmina de ouro lapidado: nasce em `foot`, sai para `out` e entorta para `bend`; o lado largo fica no rumo de `flat` (sem ele, no da curva). Faces soltas, cada uma
    com a quina viva."""
    out, bend = Vector(out).normalized(), Vector(bend)
    bend = (bend - out * bend.dot(out)).normalized()
    flat = Vector(flat or bend)
    flat = (flat - out * flat.dot(out)).normalized()
    side = out.cross(flat)
    foot = Vector(foot) - out * sink

    def cut(u, w):  # o losango na altura u
        mid = foot + out * ((long + sink) * u) + bend * (long * hook * u * u)
        return [mid - flat * w * wide, mid + side * w * 2 * thick, mid + flat * w * wide, mid - side * w * 2 * thick]
    a, b = cut(0, 0.5), cut(0.5, 0.4)
    tip = foot + out * (long + sink) + bend * (long * hook * 1.15)
    tris = []
    for k in range(4):
        j = (k + 1) % 4
        tris += [(a[k], a[j], b[j]), (a[k], b[j], b[k]), (b[k], b[j], tip)]
    facets(m, label, color, tris, foot + out * long * 0.4 + bend * long * hook * 0.2)


def facets(m, label, color, tris, middle):
    mid = Vector(middle)
    bm = lp.bmesh.new()
    for a, b, c in tris:
        if (b - a).cross(c - a).dot((a + b + c) / 3 - mid) < 0:
            b, c = c, b
        bm.faces.new([bm.verts.new(p) for p in (a, b, c)])
    mesh = lp.bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, "", mesh)


def patch(m, label, color, on, outline, center, lift, edge, middle, rings=1):
    """Uma mancha ou um olho: o contorno a `edge` da pele e o meio a `lift`, com `rings` voltas entre os dois."""
    cx, cy = center

    def shape(bm):
        rows = []
        for r in range(rings):
            k = 1 - r / rings
            high = edge + (lift - edge) * math.sqrt(max(0.0, 1 - k * k))
            rows.append([bm.verts.new(on(cx + (x - cx) * k, cy + (y - cy) * k, high)) for x, y in outline])
        top = bm.verts.new(on(cx, cy, lift))
        n = len(outline)
        for a, b in zip(rows, rows[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        for i in range(n):
            bm.faces.new((rows[-1][i], rows[-1][(i + 1) % n], top))
    m.open(label, color, shape, middle)


def oval(cx, cy, w, h, n=10, tilt=0.0):
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return [(cx + w * math.cos(a) * c - h * math.sin(a) * s, cy + w * math.cos(a) * s + h * math.sin(a) * c) for a in (2 * math.pi * k / n for k in range(n))]


def rosette(m, label, body, turn, t, r, spin=0.0):
    """A pinta da onça: dois arcos grossos em volta de um miolo."""
    on, core = body.spot(turn, t), inner(body)
    for start, sweep, steps in ((20, 164, 4), (214, 108, 3)):
        def shape(bm, start=start, sweep=sweep, steps=steps):
            rows = []
            for i in range(steps + 1):
                a, fat = math.radians(spin + start + sweep * i / steps), 0.1 + 0.13 * math.sin(math.pi * i / steps) ** 0.7
                rows.append([on(math.cos(a) * r * (0.78 + s * fat), math.sin(a) * r * (0.78 + s * fat), 0.03) for s in (-1, 1)])
            sheet(bm, rows)
        m.open(label, SPOT, shape, core)
    blot(m, label, body, turn, t, r * 0.25, (math.cos(math.radians(spin + 80)) * r * 0.08, math.sin(math.radians(spin + 80)) * r * 0.08))


def blot(m, label, body, turn, t, r, at=(0, 0), n=6, spin=18):
    on = body.spot(turn, t)
    ring = [(at[0] + x, at[1] + y) for x, y in oval(0, 0, r, r, n, spin)]

    def shape(bm):
        bm.faces.new([bm.verts.new(on(x, y, 0.028)) for x, y in ring])
    m.open(label, SPOT, shape, inner(body))


# ---------------------------------------------------------------------------
# o bicho
# ---------------------------------------------------------------------------

TORSO = Carne([(0, 2.5, 2.35, 0.7, 0.62, 0.62), (0, 2.52, 1.75, 0.95, 0.88, 0.84), (0, 2.56, 1.0, 1.1, 1.04, 1.0), (0, 2.66, 0.3, 1.2, 1.2, 1.16), (0, 2.82, -0.35, 1.18, 1.14, 1.2),
               (0, 3.14, -0.88, 1.0, 0.9, 1.04), (0, 3.6, -1.3, 0.8, 0.7, 0.8)], 2.2)
HIP = Carne([(0, 2.7, 4.42, 0.42, 0.38, 0.38), (0, 2.64, 4.05, 0.86, 0.78, 0.76), (0, 2.6, 3.45, 1.1, 1.05, 0.9), (0, 2.56, 2.8, 1.08, 1.02, 0.86), (0, 2.52, 2.1, 0.94, 0.88, 0.82), (0, 2.5, 1.5, 0.72, 0.64, 0.62)], 2.2)
HEAD = Carne([(0, 4.05, -0.72, 0.6, 0.52, 0.5), (0, 4.18, -1.1, 1.0, 0.84, 0.76), (0, 4.24, -1.6, 1.2, 0.96, 0.92), (0, 4.2, -2.05, 1.24, 0.94, 0.96), (0, 4.14, -2.42, 1.1, 0.84, 0.86), (0, 4.08, -2.7, 0.82, 0.64, 0.64),
              (0, 4.04, -2.85, 0.45, 0.36, 0.36), (0, 4.03, -2.9, 0.15, 0.12, 0.12)], 2.25)
JAW = Carne([(0, 3.62, -1.75, 0.34, 0.1, 0.16), (0, 3.54, -2.1, 0.56, 0.14, 0.32), (0, 3.47, -2.6, 0.56, 0.12, 0.34), (0, 3.49, -2.98, 0.42, 0.12, 0.27), (0, 3.54, -3.16, 0.18, 0.08, 0.13)], 2.4)
TAIL_A = Carne([(0, 2.86, 4.1, 0.32, 0.32, 0.32), (0, 2.74, 4.7, 0.28, 0.28, 0.28), (0, 2.42, 5.3, 0.25, 0.25, 0.25), (0, 2.16, 5.95, 0.22, 0.22, 0.22)])
TAIL_B = Carne([(0, 2.2, 5.8, 0.2, 0.2, 0.2), (0, 2.14, 6.25, 0.26, 0.26, 0.26), (0, 2.38, 6.78, 0.36, 0.36, 0.36), (0, 2.88, 7.06, 0.35, 0.35, 0.35), (0, 3.36, 6.98, 0.16, 0.16, 0.16)])


LEGS = {}


def leg(rows, side, **kw):
    """A perna de um lado: a mesma toda vez que alguém pede (as pintas precisam da pele que já foi feita)."""
    key = (rows[0], side)
    if key not in LEGS:
        LEGS[key] = Carne([(x * side, *rest) for x, *rest in rows], **kw)
    return LEGS[key]


ARM = [(0.86, 3.3, 0.02, 0.3, 0.44, 0.44), (1.0, 2.9, 0.0, 0.52, 0.7, 0.64), (1.08, 2.3, 0.14, 0.5, 0.58, 0.54), (1.08, 1.8, 0.34, 0.46, 0.49, 0.48), (1.08, 1.4, 0.42, 0.3, 0.32, 0.32)]
FORE = [(1.08, 1.9, 0.42, 0.26, 0.28, 0.26), (1.09, 1.52, 0.34, 0.4, 0.42, 0.39), (1.1, 1.05, 0.16, 0.38, 0.39, 0.37), (1.1, 0.7, 0.02, 0.38, 0.39, 0.37), (1.1, 0.46, -0.04, 0.3, 0.3, 0.3)]
PAW = [(1.1, 0.66, 0.14, 0.34, 0.18, 0.34), (1.12, 0.52, 0.0, 0.55, 0.36, 0.46), (1.14, 0.42, -0.38, 0.7, 0.47, 0.42), (1.15, 0.38, -0.82, 0.72, 0.5, 0.38), (1.15, 0.27, -1.2, 0.47, 0.22, 0.27)]
LEG = [(0.74, 3.2, 3.3, 0.32, 0.46, 0.46), (0.9, 2.82, 3.28, 0.56, 0.84, 0.78), (1.0, 2.25, 3.12, 0.57, 0.8, 0.7), (1.06, 1.72, 2.88, 0.47, 0.54, 0.52), (1.07, 1.3, 2.84, 0.3, 0.32, 0.32)]
SHIN = [(1.07, 1.76, 2.7, 0.26, 0.26, 0.28), (1.07, 1.44, 2.92, 0.39, 0.41, 0.39), (1.07, 1.06, 3.26, 0.34, 0.33, 0.33), (1.07, 0.78, 3.54, 0.32, 0.3, 0.31), (1.07, 0.6, 3.68, 0.2, 0.2, 0.2)]
FOOT = [(1.07, 0.94, 3.62, 0.22, 0.22, 0.22), (1.08, 0.64, 3.48, 0.38, 0.4, 0.36), (1.1, 0.42, 3.14, 0.56, 0.46, 0.38), (1.11, 0.36, 2.7, 0.63, 0.45, 0.35), (1.11, 0.25, 2.33, 0.41, 0.21, 0.25)]
TOES = (0, 20, 40, 60, 80, 110, 145, 180, 215, 250, 280, 300, 320, 340)  # dedos em 20 e 60 de cada lado; o vão entre eles em 0, 40 e 80


def where(x, y):
    """O lugar da cara em (x, y) visto de frente: (o giro, a parte do caminho)."""
    lo, hi = HEAD.near(z=-1.9), 1.0
    for _ in range(30):
        t = (lo + hi) / 2
        _, cy, _, w, f, b = HEAD.at(t)
        inside = abs(x / w) ** HEAD.square + abs((y - cy) / (f if y > cy else b)) ** HEAD.square < 1
        lo, hi = (t, hi) if inside else (lo, t)
    t = (lo + hi) / 2
    _, cy, _, w, f, b = HEAD.at(t)
    return math.degrees(math.atan2(power(x / w, HEAD.square / 2), power((y - cy) / (f if y > cy else b), HEAD.square / 2))), t


def face(x, y, lift=0.0):
    turn, t = where(x, y)
    return HEAD.on(turn, t, lift)


def body(m):
    flesh(m, "TorsoPele", FUR, TORSO, 14, (0, 0.17, 0.34, 0.5, 0.64, 0.78, 0.9, 1), tips=(None, None), under=((1, 5, -52, 52),))
    flesh(m, "HipPele", FUR, HIP, 14, (0, 0.16, 0.34, 0.54, 0.76, 1), tips=(0.12, None), under=((1, 3, -52, 52),))
    flesh(m, "TailAPele", FUR, TAIL_A, 8, (0, 0.33, 0.66, 0.9), tips=(None, None))
    flesh(m, "TailBPele", SPOT, TAIL_B, 10, (0, 0.27, 0.5, 0.72, 0.89, 1), tips=(None, 0.09))
    for side, s in (("R", 1), ("L", -1)):
        arm, paw = leg(ARM, s), leg(PAW, s, floor=0.0, square=2.3, toes=(0.45, 0.16))
        thigh, foot = leg(LEG, s), leg(FOOT, s, floor=0.0, square=2.3, toes=(0.45, 0.14))
        out = (45, 135) if s > 0 else (-135, -45)
        flesh(m, "Arm" + side + "Pele", FUR, arm, 10, (0.12, 0.3, 0.5, 0.77, 1), tips=(None, 0.08), under=((0, 2, *out),))
        flesh(m, "Hand" + side + "Pele", FUR, paw, TOES, (0.1, 0.36, 0.62, 0.86, 1), tips=(None, 0.1))
        flesh(m, "Leg" + side + "Pele", FUR, thigh, 10, (0, 0.22, 0.48, 0.77, 1), tips=(None, 0.08))
        flesh(m, "Foot" + side + "Pele", FUR, foot, TOES, (0.12, 0.4, 0.66, 0.88, 1), tips=(None, 0.1))
        for label, limb, long, r in (("Hand", paw, 0.36, 0.15), ("Foot", foot, 0.3, 0.13)):
            for turn in (-60, -20, 20, 60):
                claw(m, label + side + "Ouro", limb, turn, long, r)


def claw(m, label, limb, turn, long, r):
    """Uma garra grossa: sai da ponta do dedo, para a frente e para o chão."""
    foot, out = limb.raw(turn, 0.96), limb.frame(0.96)[0]
    foot = Vector((foot.x, foot.y * 0.66 + 0.02, foot.z)) - out * 0.05
    tip = foot + out * long + SIDE * (0.05 if turn > 0 else -0.05)
    tip.y = 0.015
    ring = [foot + SIDE * (r * x) + UP * (r * 1.25 * y) for x, y in ((0, 1), (1, 0), (0, -0.8), (-1, 0))]
    facets(m, label, GOLD, [(ring[k], ring[(k + 1) % 4], tip) for k in range(4)], foot + out * long * 0.3)


def cream(m):
    """O peito, a barriga e o focinho creme."""
    rows = []
    for t, a in ((0.2, 14), (0.34, 30), (0.5, 38), (0.66, 44), (0.82, 48), (1.0, 52)):
        rows.append([TORSO.on(180 + a * u, t, 0.05) for u in (-1, -0.5, 0, 0.5, 1)])
    m.open("TorsoCreme", CREAM, lambda bm: sheet(bm, rows), inner(TORSO))
    neck, tip = [TORSO.on(360 * k / 14, 1.0) for k in range(14)], Vector(TORSO.at(1.0)[:3]) + TORSO.frame(1.0)[0] * 0.3
    m.open("TorsoCreme", CREAM, lambda bm: [bm.faces.new([bm.verts.new(p) for p in (neck[k], neck[(k + 1) % 14], tip)]) for k in range(14)], TORSO.at(0.9)[:3])  # a garganta
    for s in (-1, 1):
        m.sphere("HeadCreme", CREAM, 1.0, (s * 0.3, 3.8, -2.9), rot=(0, s * -14, 0), scale=(0.46, 0.35, 0.5), segments=8, rings=5)


def head(m):
    flesh(m, "HeadPele", FUR, HEAD, 16, (0.17, 0.29, 0.43, 0.57, 0.71, 0.86, 1), tips=(None, 0.02), under=((0, 3, -45.1, 45.1), (3, 4, -23, 23)))
    bridge = Carne([(0, 4.34, -2.5, 0.22, 0.12, 0.12), (0, 4.28, -2.86, 0.29, 0.18, 0.2), (0, 4.14, -3.14, 0.27, 0.17, 0.18), (0, 4.06, -3.3, 0.17, 0.1, 0.12)], 2.4)
    flesh(m, "HeadPele", FUR, bridge, 8, (0, 0.4, 0.75, 1), tips=(None, None))
    m.sphere("HeadPinta", SPOT, 1.0, (0, 4.06, -3.36), rot=(18, 0, 0), scale=(0.26, 0.17, 0.17), segments=8, rings=5)
    for s in (-1, 1):
        ear(m, Vector((s * 0.9, 5.12, -1.6)), (-10, s * -20, s * -30))
    for s in (-1, 1):  # as presas de ouro e as de baixo
        fang(m, "HeadOuro", GOLD, (s * 0.34, 3.62, -3.14), (s * 0.03, -0.62, 0.1), 0.14)
        fang(m, "JawPele", CREAM, (s * 0.26, 3.53, -3.0), (0, 0.32, -0.04), 0.085)
    m.open("HeadPinta", SPOT, lambda bm: sheet(bm, [[Vector((x, 3.6 - 0.06 * abs(x), z)) for x in (-0.5, 0, 0.5)] for z in (-1.9, -3.05)]), (0, 4.4, -2.4))


def ear(m, at, turn, n=10):
    """A orelha redonda, saindo da máscara: o aro de pelo, o fundo creme e as costas."""
    spin = lp.place((0, 0, 0), turn).to_3x3()

    def ring(k, z):
        return [at + spin @ Vector((0.47 * k * math.cos(q), 0.5 * k * math.sin(q), z)) for q in (2 * math.pi * i / n for i in range(n))]
    edge, lip, back = ring(1, -0.02), ring(0.74, -0.13), ring(0.72, 0.16)
    m.open("HeadPele", FUR, lambda bm: (sheet(bm, [r + r[:1] for r in (lip, edge, back)]), lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)), at)
    m.open("HeadPele", FUR, lambda bm: bm.faces.new([bm.verts.new(p) for p in back]), at)
    m.open("HeadCreme", CREAM, lambda bm: bm.faces.new([bm.verts.new(p) for p in lip]), at)


def fang(m, label, color, at, way, r):
    at, way = Vector(at), Vector(way)
    a = Vector((1, 0, 0))
    b = a.cross(way).normalized()
    ring = [at + a * (r * math.cos(t)) + b * (r * math.sin(t)) for t in (math.radians(45 + 90 * k) for k in range(4))]
    facets(m, label, color, [(ring[k], ring[(k + 1) % 4], at + way) for k in range(4)], at + way * 0.3)


def jaw(m):
    flesh(m, "JawPele", CREAM, JAW, 10, (0, 0.36, 0.76, 1), tips=(None, 0.03))
    rows = [[JAW.on(a, t, 0.02 + 0.05 * (1 - (a / 44) ** 2)) for a in (-44, 0, 44)] for t in (0.2, 0.5, 0.85)]
    m.open("JawLingua", TONGUE, lambda bm: sheet(bm, rows), inner(JAW))


EYE_AT, EYE_SIZE, EYE_TILT = (0.55, 4.36), (0.37, 0.27), 22


def eyes(m):
    """Os olhos rasgados, embaixo da sobrancelha da máscara: a beirada escura, o branco de gelo, a íris e a pupila em pé."""
    middle = (0, 4.2, -1.8)
    c, n = math.cos(math.radians(EYE_TILT)), math.sin(math.radians(EYE_TILT))
    for s in (-1, 1):
        (x, y), (w, h) = EYE_AT, EYE_SIZE
        x *= s

        def dome(px, py, g=0.0, x=x, y=y, s=s):
            a, b = (px - x) * s, py - y
            r = ((a * c + b * n) / w) ** 2 + ((b * c - a * n) / h) ** 2
            return face(px, py, 0.12 * math.sqrt(max(0.0, 1 - min(1.0, r))) + g)
        ring = oval(x, y, w, h, 12, s * EYE_TILT)
        wide = [(x + (px - x) * 1.24, y + (py - y) * 1.3) for px, py in ring]

        def rim(bm, ring=ring, wide=wide):
            rows = [[face(px, py, g) for px, py in line] for line, g in ((wide, 0.012), (ring, 0.05))]
            sheet(bm, [row + row[:1] for row in rows])
        m.open("HeadPinta", SPOT, rim, middle)
        patch(m, "HeadOlho", EYE, dome, ring, (x, y), 0.0, 0.03, middle, rings=2)
        ix, iy = x - s * 0.07, y - 0.035
        patch(m, "HeadIris", IRIS, dome, oval(ix, iy, 0.19, 0.2, 10), (ix, iy), 0.045, 0.03, middle)
        patch(m, "HeadPupila", INK, dome, oval(ix, iy, 0.07, 0.17, 8), (ix, iy), 0.07, 0.06, middle)
        patch(m, "HeadOlho", EYE, dome, oval(ix + 0.075, iy + 0.085, 0.05, 0.055, 5), (ix + 0.075, iy + 0.085), 0.09, 0.08, middle)
        # o risco escuro do olho até o focinho
        line = ((x - s * 0.31, y - 0.18, 0.085), (x - s * 0.33, y - 0.34, 0.05))
        m.open("HeadPinta", SPOT, lambda bm, line=line: sheet(bm, [[face(px + k * r, py, 0.03) for k in (-1, 1)] for px, py, r in line]), middle)
    for s in (-1, 1):  # as pintas da bochecha
        for turn, t, r in ((112, 0.5, 0.12), (130, 0.43, 0.14), (104, 0.36, 0.13), (146, 0.52, 0.1)):
            blot(m, "HeadPinta", HEAD, s * turn, t, r, n=8)


BROW = ((0, 4.44), (0.24, 4.42), (0.52, 4.55), (0.8, 4.75), (1.02, 4.9))
EDGE = -1.36  # onde a máscara encosta no capacete


def mask(m):
    """A máscara: a sobrancelha brava em cima dos olhos, a testa e as têmporas até o capacete, com a joia, os dois riscos de luz e a crista."""
    back = HEAD.near(z=EDGE)
    front = [where(-x, y) for x, y in BROW[:0:-1]] + [where(x, y) for x, y in BROW]
    turns = (-66, -48, -31, -15, 0, 15, 31, 48, 66)
    net = [[(t + (back - t) * k / 4, turn + (to - turn) * (k / 4) ** 0.8) for (turn, t), to in zip(front, turns)] for k in range(5)]
    edge = shell(m, "HeadPlaca", NIGHT, HEAD, net, 0.12, 0.05, bare="last")
    trim(m, "HeadOuro", GOLD, edge, half=0.075, high=0.09, low=0.13, closed=False)
    z = lambda v: HEAD.near(z=v)  # noqa: E731
    c = HEAD.on(0, z(-2.44), 0.29)
    ring = [HEAD.on(a, z(v), 0.2) for a, v in ((0, -2.66), (17, -2.46), (0, -2.12), (-17, -2.46))]
    facets(m, "HeadLuz", ICE, [(ring[k], ring[(k + 1) % 4], c) for k in range(4)], c - UP * 0.4)
    for s in (-1, 1):
        path = ((-2.46, 25, 0.02), (-2.24, 33, 0.055), (-1.96, 38, 0.012))
        rows = [[HEAD.on(s * (turn + k * r * 60), z(v), 0.19) for k in (-1, 1)] for v, turn, r in path]
        m.open("HeadLuz", ICE, lambda bm, rows=rows: sheet(bm, rows), inner(HEAD))
    for v, long, wide in ((-2.0, 0.56, 0.5), (-1.68, 0.94, 0.6), (-1.3, 1.24, 0.66), (-0.94, 1.08, 0.58)):
        t = z(v)
        blade(m, "HeadOuro", GOLD, HEAD.on(0, t, 0.12), HEAD.normal(0, t) + Vector((0, 0.2, 0.4)), (0, -0.1, 1), long, wide, thick=0.17)


def mane(m):
    """O capacete da nuca, com o aro de ouro atrás das bochechas, e a juba: as lâminas em volta da cara, com o lado largo virado para a frente."""
    t0, t1 = HEAD.near(z=EDGE), HEAD.near(z=-1.0)
    net = [[(t, -150 + 25 * i) for i in range(13)] for t in (0.0, t1, t0)]
    shell(m, "HeadPlaca", NIGHT, HEAD, net, 0.14, 0.0)
    top = Vector((0, 4.12, -0.2))
    cap = [HEAD.on(-150 + 25 * i, 0.0, 0.14) for i in range(13)]
    m.open("HeadPlaca", NIGHT, lambda bm: [bm.faces.new([bm.verts.new(p) for p in (cap[i], cap[i + 1], top)]) for i in range(12)], (0, 4.05, -1.3))
    ring = [(HEAD.on(turn, t0, 0.13), HEAD.normal(turn, t0)) for _, turn in net[2]]
    trim(m, "HeadOuro", GOLD, ring, half=0.09, high=0.1, low=0.16, closed=False)
    for s in (-1, 1):
        for turn, long, wide in ((56, 0.92, 0.54), (79, 1.22, 0.66), (102, 1.3, 0.68), (125, 1.1, 0.6), (146, 0.74, 0.46)):
            a, b = HEAD.on(s * (turn + 4), t0), HEAD.on(s * (turn - 4), t0)
            out = HEAD.normal(s * turn, t0)
            blade(m, "HeadOuro", GOLD, HEAD.on(s * turn, t0, 0.05), out + Vector((0, 0.06, 0.42)), (0, 0.25, 0.7), long, wide, thick=0.12, hook=0.22, flat=a - b)


def collar(m):
    """A coleira-sirene: o aro azul-noite com dois frisos, as quatro bolhas (vermelhas na direita dele, azuis na esquerda) e a estrela no peito."""
    t = TORSO.near(z=-0.94)
    lathe(m, "TorsoPlaca", NIGHT, TORSO, 14, ((t - 0.055, 0.228), (t, 0.265), (t + 0.055, 0.228)))
    for k in (-1, 1):
        lathe(m, "TorsoOuro", GOLD, TORSO, 14, ((t + k * 0.09, 0.02), (t + k * 0.055, 0.23)))
    for s, label, color in ((1, "TorsoSirene", RED), (-1, "TorsoGiro", SIREN_BLUE)):
        for turn in (58, 130):
            out = TORSO.normal(s * turn, t)
            foot = TORSO.on(s * turn, t, 0.22)
            dome(m, label, color, foot, out, 0.33, 0.4)
            cup(m, "TorsoOuro", GOLD, foot, out, 0.4, 0.1)
    out = TORSO.normal(180, t)
    foot = TORSO.on(180, t - 0.01, 0.3)
    star(m, "TorsoOuro", GOLD, foot, out, 0.5)


def basis(out):
    out = Vector(out).normalized()
    a = (UP if abs(out.y) < 0.9 else Vector((0, 0, 1)))
    a = (a - out * a.dot(out)).normalized()
    return out, a, out.cross(a)


def dome(m, label, color, foot, out, r, high, n=10):
    out, a, b = basis(out)

    def shape(bm):
        rows = []
        for u in (0.0, 0.55):
            k = math.cos(u * math.pi / 2) ** 0.6
            rows.append([bm.verts.new(Vector(foot) + out * (high * math.sin(u * math.pi / 2)) + (a * math.cos(t) + b * math.sin(t)) * (r * k)) for t in (2 * math.pi * i / n for i in range(n))])
        top = bm.verts.new(Vector(foot) + out * high)
        for i in range(n):
            bm.faces.new((rows[0][i], rows[0][(i + 1) % n], rows[1][(i + 1) % n], rows[1][i]))
            bm.faces.new((rows[1][i], rows[1][(i + 1) % n], top))
    m.open(label, color, shape, Vector(foot) - out * 0.2)


def cup(m, label, color, foot, out, r, high, n=10):
    """O pé de ouro da bolha."""
    out, a, b = basis(out)
    rows = [[Vector(foot) + out * h + (a * math.cos(t) + b * math.sin(t)) * k for t in (2 * math.pi * i / n for i in range(n + 1))] for h, k in ((-0.1, r), (high, r * 0.86))]
    m.open(label, color, lambda bm: (sheet(bm, rows), lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)), Vector(foot))


def star(m, label, color, foot, out, r):
    out, a, b = basis(out)
    ring = [Vector(foot) + (a * math.cos(t) + b * math.sin(t)) * (r if k % 2 == 0 else r * 0.5) for k, t in ((k, math.pi * k / 5) for k in range(10))]
    top = Vector(foot) + out * 0.15
    low = [p - out * 0.14 for p in ring]
    tris = []
    for k in range(10):
        j = (k + 1) % 10
        tris += [(ring[k], ring[j], top), (ring[k], low[k], low[j]), (ring[k], low[j], ring[j])]
    facets(m, label, color, tris, Vector(foot) - out * 0.3)


def saddle(m):
    """A sela: duas placas no lombo e uma na anca, uma por cima da outra, com o friso e as lâminas da espinha."""
    def rows(b, z0, z1, wide, ends):  # de trás para a frente, com a beirada redonda
        return [(b.near(z=z0 + (z1 - z0) * k), -wide * w, wide * w) for k, w in zip((0, 0.18, 0.5, 0.82, 1), (ends[0], (ends[0] + 1.6) / 2.5, 1, (ends[1] + 1.6) / 2.5, ends[1]))]
    trim(m, "TorsoOuro", GOLD, plate(m, "TorsoPlaca", NIGHT, TORSO, rows(TORSO, 1.95, 0.7, 84, (0.55, 0.8))[:4], 8, 0.08, 0.05, bare="last"), half=0.11, high=0.1, low=0.15, closed=False, flat=True)
    trim(m, "TorsoOuro", GOLD, plate(m, "TorsoPlaca", NIGHT, TORSO, rows(TORSO, 1.0, -0.5, 82, (0.62, 0.5)), 8, 0.17, 0.05), half=0.11, high=0.12, low=0.25, flat=True)
    trim(m, "HipOuro", GOLD, plate(m, "HipPlaca", NIGHT, HIP, rows(HIP, 4.05, 2.3, 82, (0.5, 0.55)), 8, 0.09, 0.06), half=0.11, high=0.1, low=0.2, flat=True)
    for b, label, v, long, wide in ((TORSO, "Torso", -0.15, 0.8, 0.56), (TORSO, "Torso", 0.4, 0.95, 0.62), (TORSO, "Torso", 0.98, 0.9, 0.6), (TORSO, "Torso", 1.5, 0.7, 0.52), (HIP, "Hip", 2.62, 0.72, 0.52),
                                    (HIP, "Hip", 3.2, 0.64, 0.48), (HIP, "Hip", 3.72, 0.5, 0.4)):
        t = b.near(z=v)
        blade(m, label + "Ouro", GOLD, b.on(0, t, 0.14), b.normal(0, t) + Vector((0, 0, 0.5)), (0, -0.05, 1), long, wide, thick=0.17)


def limbs(m):
    """A ombreira de cada braço com o espinho, as manoplas e caneleiras (azul-noite, com aro de ouro) e o anel do rabo."""
    for side, s in (("R", 1), ("L", -1)):
        arm, fore, shin = leg(ARM, s), leg(FORE, s), leg(SHIN, s)
        rows = [(0.02, s * 48, s * 132), (0.12, s * 14, s * 166), (0.28, s * -6, s * 186), (0.45, s * 2, s * 178), (0.6, s * 36, s * 144)]
        edge = plate(m, "Arm" + side + "Placa", BLUE, arm, rows, 8, 0.15, 0.2)
        trim(m, "Arm" + side + "Ouro", GOLD, edge, half=0.12, high=0.1, low=0.21, flat=True)
        blade(m, "Arm" + side + "Ouro", GOLD, arm.on(s * 88, 0.24, 0.3), Vector((s * 0.9, 0.85, 0.3)), (0, 0.4, 1), 1.0, 0.62, thick=0.2)
        for limb, label, n in ((fore, "Fore", 10), (shin, "Shin", 9)):
            lathe(m, label + side + "Pele", NIGHT, limb, n, ((0.34, 0.1), (0.72, 0.08), (0.93, -0.02), (1.0, -0.17)) if limb is shin else ((0.34, 0.1), (0.6, 0.08), (0.9, 0.08)), cap=True)
            lathe(m, label + side + "Ouro", GOLD, limb, n, ((0.25, 0.0), (0.29, 0.15), (0.4, 0.13)))
        lathe(m, "Fore" + side + "Ouro", GOLD, fore, 10, ((0.56, 0.07), (0.62, 0.16), (0.71, 0.05)))  # pousado em cima da pata
    lathe(m, "TailAOuro", GOLD, TAIL_A, 8, ((0.82, 0.0), (0.88, 0.12), (1.0, 0.04)))


def coat(m):
    """As rosetas: nos flancos, nas ancas e nas coxas; anéis no rabo."""
    for s, side in ((1, "R"), (-1, "L")):
        for k, (z, turn, r) in enumerate(((1.52, 107, 0.35), (0.76, 110, 0.36), (1.12, 139, 0.28))):
            rosette(m, "TorsoPinta", TORSO, s * turn, TORSO.near(z=z), r, spin=40 * k)
        for k, (z, turn, r) in enumerate(((2.24, 104, 0.29), (3.98, 92, 0.27))):
            rosette(m, "HipPinta", HIP, s * turn, HIP.near(z=z), r, spin=55 * k)
        thigh = leg(LEG, s)
        for k, (turn, t, r) in enumerate(((60, 0.3, 0.33), (114, 0.4, 0.33), (64, 0.58, 0.25))):
            rosette(m, "Leg" + side + "Pinta", thigh, s * turn, t, r, spin=70 * k)
    for t in (0.26, 0.56):
        lathe(m, "TailAPinta", SPOT, TAIL_A, 8, ((t - 0.045, 0.015), (t + 0.045, 0.015)))


def build(only=None):
    if only and "PolOnca" not in only:
        return []
    m = Fera("PolOnca")
    body(m)
    cream(m)
    head(m)
    jaw(m)
    eyes(m)
    coat(m)
    mask(m)
    mane(m)
    collar(m)
    saddle(m)
    limbs(m)
    m.pivot()
    return [m]


if __name__ == "__main__":
    lp.run(build)
