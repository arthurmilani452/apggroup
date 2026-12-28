"""O corpo liso da tropa (Pol2Corpo, Config.TroopLook) e as peças de farda que os cinco policiais novos dividem (Policia2.py).

  Pol2Corpo  o corpo de todos, com o dobro das voltas do povo da rua: cabeça, tronco, manga gorda, punho largo, luva, calça, bota de cano e solado. Cada peça tem o
             rótulo dela; o jogo pinta com as cores da pessoa e usa a mesma peça nos dois lados (PedRig.Pieces). O friso dourado (Punho, Cano) é peça do corpo também

As juntas são as do Pedestres.py (o esqueleto do R15 do jogo): os clipes servem sem mudar nada. Aqui se desenha no boneco padrão.

As peças de farda se desenham no tamanho FINAL de cada um (Farda), como no Policiais.py. O que um rótulo mostra em cada patente está na ficha (Ranks)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from Ladroes import EYE, UP, Medida, Softer, dome, hem  # noqa: E402
from Pedestres import FOOT_X, HEAD_Y, VIEW, Loft, add_open, around, face, limb_of, lock, oval, patch, shape_skull, shell, skull  # noqa: E402

BODY_TRIS = 2600  # as peças do corpo, uma vez só (cada policial veste umas 1.700)
COP_TRIS = 2200  # o que é só de cada um, em cada patente
FILE_TRIS = 3700  # o arquivo de cada um, com as peças das três patentes

# altura, largura e cabeça de cada um: as de sempre (Config.PoliceLook), porque os clipes são os mesmos
SIZES = {"Novato": (0.9, 0.86, 1.06), "Magrela": (1.22, 0.8, 0.24), "Bigode": (1.02, 0.9, 1.0), "Coxinha": (0.97, 1.25, 0.98), "Lurdinha": (0.8, 1.0, 1.06)}

# a farda: o azul vivo, o azul fundo, o azul-noite, o ouro e o ouro escuro
BLUE = lp.rgb(44, 116, 255)
DEEP = lp.rgb(24, 62, 172)
NIGHT = lp.rgb(20, 26, 66)
GOLD = lp.rgb(255, 196, 46)
AMBER = lp.rgb(226, 138, 20)
RED, SIREN_BLUE = lp.rgb(255, 46, 60), lp.rgb(40, 150, 255)
WHITE = lp.rgb(255, 252, 244)
INK = lp.rgb(16, 16, 30)
ICE = lp.rgb(92, 214, 255)
SILVER = lp.rgb(206, 220, 246)
BLACK = lp.rgb(28, 32, 58)

# ---------------------------------------------------------------------------
# o corpo
# ---------------------------------------------------------------------------

TRONCO = Loft([(2.06, 0.46, 0.36), (2.18, 0.6, 0.46), (2.5, 0.66, 0.5), (2.9, 0.76, 0.5), (3.16, 0.75, 0.46), (3.36, 0.55, 0.37), (3.5, 0.24, 0.23)], 2.35)
MIOLO = Loft([(2.04, 0.42, 0.32), (2.5, 0.5, 0.36), (3.2, 0.5, 0.34), (3.46, 0.26, 0.22)], 2.3)  # de quem traz o peito no modelo dele
QUADRIL = Loft([(1.56, 0.36, 0.28), (1.68, 0.62, 0.45), (1.96, 0.68, 0.5), (2.28, 0.58, 0.43)], 2.45)
QUADRIL_FINO = Loft([(1.6, 0.3, 0.24), (1.7, 0.47, 0.36), (1.96, 0.52, 0.42), (2.28, 0.5, 0.4)], 2.3)  # de quem é só peito
MANGA = Loft([(2.3, 0, 0, 0.945), (2.36, 0.19, 0.195, 0.945), (2.52, 0.25, 0.255, 0.93), (2.86, 0.285, 0.295, 0.88), (3.14, 0.295, 0.3, 0.82), (3.31, 0.2, 0.21, 0.76), (3.38, 0, 0, 0.74)], 2.1)
ANTEBRACO = Loft([(1.84, 0, 0, 0.975), (1.86, 0.2, 0.2, 0.975), (1.98, 0.255, 0.255, 0.97), (2.24, 0.235, 0.24, 0.955), (2.52, 0.245, 0.25, 0.93), (2.67, 0.16, 0.16, 0.92), (2.73, 0, 0, 0.92)], 2.1)
LUVA = Loft([(1.34, 0, 0, 0.99), (1.39, 0.15, 0.17, 0.99), (1.54, 0.235, 0.265, 0.99), (1.7, 0.24, 0.27, 0.985), (1.86, 0.17, 0.18, 0.98), (1.95, 0, 0, 0.975)], 2.1)
COXA = Loft([(0.88, 0, 0, 0.38), (0.92, 0.19, 0.2, 0.38), (1.1, 0.27, 0.285, 0.38), (1.5, 0.315, 0.345, 0.37), (1.8, 0.33, 0.375, 0.35), (1.97, 0.21, 0.25, 0.34), (2.02, 0, 0, 0.34)], 2.2)
COXA_FINA = Loft([(0.9, 0, 0, 0.38), (0.94, 0.15, 0.16, 0.38), (1.1, 0.2, 0.21, 0.38), (1.5, 0.235, 0.26, 0.37), (1.8, 0.27, 0.3, 0.35), (1.97, 0.18, 0.21, 0.34), (2.02, 0, 0, 0.34)], 2.2)
CANELA = Loft([(0.26, 0, 0, 0.39, 0.03), (0.3, 0.19, 0.21, 0.39, 0.03), (0.5, 0.235, 0.25, 0.39, 0.02), (0.78, 0.262, 0.275, 0.385, 0.01), (1.0, 0.3, 0.31, 0.38), (1.14, 0.23, 0.24, 0.38), (1.25, 0, 0, 0.38)], 2.1)
BOTA = Loft([(0.1, 0.31, 0.54, FOOT_X, -0.11), (0.2, 0.34, 0.58, FOOT_X, -0.12), (0.34, 0.32, 0.52, FOOT_X, -0.09), (0.48, 0.26, 0.33, FOOT_X, 0.0), (0.6, 0.22, 0.25, FOOT_X, 0.04), (0.64, 0, 0, FOOT_X, 0.04)], 2.4)
SOLADO = Loft([(0.0, 0.31, 0.54, FOOT_X, -0.11), (0.05, 0.365, 0.62, FOOT_X, -0.12), (0.13, 0.365, 0.62, FOOT_X, -0.12), (0.18, 0.31, 0.55, FOOT_X, -0.11)], 2.5)


def rings(bm, body, segments, levels=None, caps=(True, True), grow=0.0):
    """Um Loft com quantas voltas se quiser. levels = as alturas (nada = as dele); caps = as tampas de baixo e de cima, para quem tem ponta chata."""
    rows = []
    for y in levels or [r[0] for r in body.rings]:
        _, w, _, cx, cz, _ = body.at(y)
        rows.append([bm.verts.new((cx, y, cz))] if w <= 1e-6 else [bm.verts.new(body.point(360 * (k + 0.5) / segments, y, grow)) for k in range(segments)])
    for a, b in zip(rows, rows[1:]):
        for k in range(segments):
            j = (k + 1) % segments
            if len(a) == 1:
                bm.faces.new((a[0], b[k], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[k], a[j], b[0]))
            else:
                bm.faces.new((a[k], a[j], b[j], b[k]))
    for row, on in zip((rows[0], rows[-1]), caps):
        if on and len(row) > 1:
            bm.faces.new(row)


def ring(m, label, color, body, y, half, segments, low=-0.02, high=0.07):
    """O friso: uma tira gorda em volta de um Loft, na altura y (a beirada entra no pano)."""
    path = []
    for k in range(segments):
        turn = 360 * (k + 0.5) / segments
        p = Vector(body.point(turn, y))
        path.append((p, (Vector(body.point(turn, y, 0.1)) - p).normalized(), UP))
    mid = body.at(y)
    hem(m, label, color, path, [(low, -half), (high, 0.0), (low, half)], middle=(mid[3], y, mid[4]))


def corpo():
    """As peças do corpo da tropa, cada rótulo sozinho. As de um lado só são as da direita."""
    m = lp.Model("Pol2Corpo", limit=BODY_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.attach("R15", (0, 0, 0), (2, 5, 1))
    parts = ("Cabeca", "Tronco", "Miolo", "Quadril", "QuadrilFino", "Manga", "Antebraco", "Punho", "Luva", "Coxa", "CoxaFina", "Canela", "Cano", "Bota", "Solado")
    for label in parts:
        m.separate(label)
    skin, cloth = lp.rgb(214, 160, 118), lp.rgb(150, 160, 176)
    m.add("Cabeca", skin, shape_skull, segments=18, rings=8)
    for side in (-1, 1):
        m.sphere("Cabeca", skin, 0.2, (side * 0.72, HEAD_Y - 0.1, 0.05), scale=(0.55, 1, 0.8), segments=7, rings=4)
    m.add("Tronco", cloth, rings, body=TRONCO, segments=18)
    m.add("Miolo", cloth, rings, body=MIOLO, segments=8)
    m.add("Quadril", cloth, rings, body=QUADRIL, segments=14)
    m.add("QuadrilFino", cloth, rings, body=QUADRIL_FINO, segments=12)
    for label, body in (("Manga", MANGA), ("Antebraco", ANTEBRACO), ("Coxa", COXA), ("CoxaFina", COXA_FINA), ("Canela", CANELA)):
        m.add(label, cloth, rings, body=body, segments=10)
    m.add("Luva", cloth, rings, body=LUVA, segments=10)
    m.tube("Luva", cloth, [(0.985, 1.84, -0.12), (0.985, 1.7, -0.29), (0.985, 1.55, -0.32)], [0.1, 0.105, 0.09], segments=5, cap_rings=1)  # o dedão, igual no espelho
    ring(m, "Punho", cloth, ANTEBRACO, 2.0, 0.085, 12)
    ring(m, "Cano", cloth, CANELA, 0.99, 0.085, 12)
    m.add("Bota", cloth, rings, body=BOTA, segments=12)
    m.add("Solado", cloth, rings, body=SOLADO, segments=14, levels=(0.0, 0.05, 0.14), caps=(True, True))
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# quem veste
# ---------------------------------------------------------------------------

class Farda(Medida):
    """O tamanho de cada um (a Medida dos ladrões, com a tabela daqui)."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


RANKS = ("Rua", "Tropa", "Elite")
SHOWN = {"Rua": ("Rua",), "Tropa": ("Tropa",), "Elite": ("Elite",), "Gala": ("Rua", "Elite"), "Farda": ("Rua", "Tropa")}  # o fim do rótulo -> as patentes em que ele aparece


def rank_of(label):
    """O fim do rótulo que diz em que patente a peça aparece (nada = em todas)."""
    return next((r for r in SHOWN if label.endswith(r)), "")


class Policial(Softer):
    """A pessoa com a sombra macia dos ladrões, no peso da tropa. A mesma cor no mesmo membro junta, mas nunca de uma patente para a outra."""

    def __init__(self, name):
        super().__init__(name)
        self.limit = FILE_TRIS

    def join(self, label, color, material, mesh):
        key = (lp.hexcolor(color), material, limb_of(label), rank_of(label))
        group = self.groups.setdefault(key, {"label": label, "labels": set(), "color": color, "material": material, "bm": lp.bmesh.new()})
        group["labels"].add(label)
        group["bm"].from_mesh(mesh)
        lp.bpy.data.meshes.remove(mesh)

    def worn(self, rank):
        """(triângulos, peças) do que se vê dele numa patente: sem o olho fechado e a sobrancelha de bravo, que só aparecem no lugar das outras."""
        on = [g for g in self.groups.values() if not g.get("exact") and rank in SHOWN.get(rank_of(g["label"]), RANKS) and g["label"] not in ("HeadPisca", "HeadPiscaRisco", "HeadBrava")]
        return sum(len(f.verts) - 2 for g in on for f in g["bm"].faces), len(on)


def near(color, d=2):
    """A mesma cor por um tiquinho: outra peça para o jogo, a mesma para quem olha."""
    return lp.rgb(*(min(255, max(0, c + (d if c < 250 else -d))) for c in color))


def curve(points, steps):
    """Uma curva macia que passa pelos pontos (Catmull-Rom): listas de números do mesmo tamanho; `steps` = quantos pedaços no total."""
    n = len(points) - 1
    out = []
    for k in range(steps + 1):
        u = n * k / steps
        i = min(n - 1, int(u))
        t = u - i
        p = [points[max(0, i - 1)], points[i], points[i + 1], points[min(n, i + 2)]]
        out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(*p)))
    return out


def sheet(bm, rows, wrap=False):
    """Uma folha de pontos: rows = linhas do mesmo tamanho; wrap = a volta fecha."""
    made = [[bm.verts.new(p) for p in row] for row in rows]
    n = len(made[0])
    for a, b in zip(made, made[1:]):
        for k in range(n if wrap else n - 1):
            j = (k + 1) % n
            bm.faces.new((a[k], a[j], b[j], b[k]))
    return made


def star(cx, cy, r, tilt=0, inner=0.5):
    """O contorno da estrela, o brasão desta polícia."""
    return [(cx + k * math.sin(a), cy + k * math.cos(a)) for i in range(10) for k, a in ((r if i % 2 == 0 else r * inner, math.radians(36 * i + tilt)),)]


def facets(m, label, color, tris, middle, material=""):
    """Triângulos soltos, cada um com a quina viva (ouro lapidado), virados para longe de `middle`."""
    mid = Vector(middle)

    def shape(bm):
        for t in tris:
            a, b, c = (Vector(p) for p in t)
            if (b - a).cross(c - a).dot((a + b + c) / 3 - mid) < 0:
                b, c = c, b
            bm.faces.new([bm.verts.new(p) for p in (a, b, c)])
    tmp = lp.bmesh.new()
    shape(tmp)
    mesh = lp.bpy.data.meshes.new("tmp")
    tmp.to_mesh(mesh)
    tmp.free()
    m.join(label, color, material, mesh)


def gem(m, label, color, where, outline, center, high, low=0.03, deep=-0.05, middle=None, material=""):
    """Um brasão lapidado: o contorno a `low` do pano, o meio a `high`, e a beirada que entra nele. where(x, y, quanto sai)."""
    rim, foot, top = [where(x, y, low) for x, y in outline], [where(x, y, deep) for x, y in outline], where(*center, high)
    n, tris = len(rim), []
    for i in range(n):
        j = (i + 1) % n
        tris += [(top, rim[i], rim[j]), (rim[i], foot[i], foot[j]), (rim[i], foot[j], rim[j])]
    facets(m, label, color, tris, middle or where(*center, -0.6), material)


def plate(body, x, y, side=1):
    """A chapa de um brasão: o plano encostado num Loft em (x, y), na frente: (x, y, quanto sai) a partir do meio dela."""
    mid = body.face(x, y)
    up = (body.face(x, y + 0.08) - body.face(x, y - 0.08)).normalized()
    across = (body.face(x + 0.08, y) - body.face(x - 0.08, y)).normalized()
    out = across.cross(up)
    out = out if out.z < 0 else -out
    up = out.cross(across)
    up = up if up.y > 0 else -up
    return lambda u, v, g=0.0: mid + across * u + up * v + out * g


def medal(m, body, x, y, r=0.2, ribbon=RED, labels=("TorsoFita", "TorsoDebrum")):
    """A medalha: a fita curta e a estrela pendurada nela."""
    on = plate(body, x, y)
    w, tris = r * 0.55, []
    top, low, deep = 0.09, 0.09, -0.12
    a, b, c, d = on(-w, r * 0.5, low), on(w, r * 0.5, low), on(w, r * 0.5 + 0.2, top), on(-w, r * 0.5 + 0.2, top)
    e, f, g = on(w, r * 0.5, deep), on(w, r * 0.5 + 0.2, deep), on(-w, r * 0.5 + 0.2, deep)
    h = on(-w, r * 0.5, deep)
    tris += [(a, b, c), (a, c, d), (b, e, f), (b, f, c), (d, c, f), (d, f, g), (a, d, g), (a, g, h)]
    facets(m, labels[0], ribbon, tris, on(0, r * 0.5 + 0.1, -0.05))
    gem(m, labels[1], GOLD, on, star(0, 0, r, inner=0.55), (0, 0), 0.17, low=0.07, deep=-0.12)


def buckle(m, label, color, at, w, h, deep=0.09):
    """A fivela: uma almofada retangular lapidada, na frente do cinto."""
    x, y, z = at
    outer = [(x + sx * w, y + sy * h) for sx, sy in ((-1, -0.62), (-1, 0.62), (-0.74, 1), (0.74, 1), (1, 0.62), (1, -0.62), (0.74, -1), (-0.74, -1))]
    inner = [(x + (px - x) * 0.72, y + (py - y) * 0.66) for px, py in outer]
    tris = []
    for i in range(8):
        j = (i + 1) % 8
        a, b, c, d = (*outer[i], z), (*outer[j], z), (*inner[i], z - deep), (*inner[j], z - deep)
        e, f = (*outer[i], z + 0.14), (*outer[j], z + 0.14)
        tris += [(a, b, c), (b, d, c), (a, e, f), (a, f, b), ((x, y, z - deep), c, d)]
    facets(m, label, color, tris, (x, y, z + 0.4))


# ---------------------------------------------------------------------------
# a farda
# ---------------------------------------------------------------------------

def panel(m, label, color, body, rows, cols=4, grow=0.035, middle=None, material=""):
    """Um pano colado na frente do corpo: rows = [(y, x de um lado, x do outro)] de baixo para cima."""
    grid = [[body.face(x0 + (x1 - x0) * i / cols, y, grow) for i in range(cols + 1)] for y, x0, x1 in rows]
    add_open(m, label, color, lambda bm: sheet(bm, grid) and None, material, middle=middle or (0, (rows[0][0] + rows[-1][0]) / 2, 0))


def piping(m, label, color, points, middle, half=0.045, high=0.05, low=-0.02, closed=False, taper=False):
    """O debrum: uma tira gorda e arredondada por cima de um caminho; o lado de fora é o que foge de `middle`. taper = as pontas afinam até sumir."""
    pts, mid = [Vector(p) for p in points], Vector(middle)
    path, n = [], len(pts)
    for i, p in enumerate(pts):
        go = (pts[(i + 1) % n] - pts[i - 1] if closed else pts[min(n - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        out = p - mid
        out = (out - go * out.dot(go)).normalized()
        k = 0.15 if taper and i in (0, n - 1) else 1.0
        path.append((p, out * k, go.cross(out) * k))
    hem(m, label, color, path, [(low, -half), (high, 0.0), (low, half)], closed=closed, middle=middle)


def button(m, label, color, body, x, y, r=0.105, high=0.1, n=6):
    """O botão de ouro: uma cúpula de poucos lados."""
    rim = [body.face(px, py, 0.02) for px, py in oval(x, y, r, r, n)]

    def shape(bm):
        low, top = [bm.verts.new(p) for p in rim], [bm.verts.new(body.face(x + (px - x) * 0.62, y + (py - y) * 0.62, high)) for px, py in oval(x, y, r, r, n)]
        for i in range(n):
            bm.faces.new((low[i], low[(i + 1) % n], top[(i + 1) % n], top[i]))
        bm.faces.new(top)
    add_open(m, label, color, shape, middle=tuple(body.face(x, y, -0.5)))


def collar(m, who, color, trim, y=3.38, rx=0.4, rz=0.36, high=0.24, open_=20, n=14, cz=0.0, lean=0.05):
    """A gola alta de gala: aberta na frente, com o debrum na beirada de cima e nas duas pontas."""
    t, w = who.tall, who.wide

    def at(turn, up, g=0.0):
        a = math.radians(turn)
        r = 1 + lean * up / high
        return Vector(((rx * r + g) * w * math.sin(a), (y + up) * t, cz - (rz * r + g) * w * math.cos(a)))
    turns = [open_ + (360 - 2 * open_) * k / n for k in range(n + 1)]
    mid = (0, (y + high / 2) * t, cz)
    add_open(m, "TorsoGola", color, lambda bm: sheet(bm, [[at(q, u, g) for q in turns] for u, g in ((-0.06, 0.03), (high * 0.5, 0.02), (high, 0.0), (high * 0.9, -0.07))]) and None, middle=mid)
    piping(m, "TorsoOuro", trim, [at(open_, -0.04, 0.02), *[at(q, high, 0.0) for q in turns], at(360 - open_, -0.04, 0.02)], mid, 0.04, 0.045)


def fist(m, who, color, side=1, y=1.66, r=0.29):
    """A mão fechada em volta do cabo, que atravessa a luva da frente para trás: uma bola macia, do lado do dedão do corpo."""
    m.sphere(("HandR" if side > 0 else "HandL") + "Dedos", color, r, tuple(who.at(0.99 * side, y, 0)), scale=(1.0, 0.98, 0.92), segments=8, rings=5)


def beacon(m, limb, at, r=0.3, high=0.42, rot=(0, 0, 0), n=6, foot=None, rank=""):
    """O giroflex: uma cúpula de duas metades, a vermelha (Sirene, à direita dele) e a azul (Giro). foot = (rótulo, cor) do aro de baixo; rank = o fim do rótulo."""
    where = lp.place(at, rot)
    prof, middle = [(r, 0.0), (r * 1.03, high * 0.5), (r * 0.7, high * 0.87)], tuple(where @ Vector((0, high * 0.35, 0)))
    for s, label, color in ((1, "Sirene", RED), (-1, "Giro", SIREN_BLUE)):
        def half(bm, s=s):
            made = sheet(bm, [[where @ Vector((s * q * math.sin(math.pi * k / n), y, q * math.cos(math.pi * k / n))) for k in range(n + 1)] for q, y in prof])
            tip = bm.verts.new(where @ Vector((0, high, 0)))
            for k in range(n):
                bm.faces.new((made[-1][k], made[-1][k + 1], tip))
        add_open(m, limb + label + rank, color, half, middle=middle)
    if foot:
        path = [(where @ Vector((r * math.sin(q), 0.02, r * math.cos(q))), (where.to_3x3() @ Vector((math.sin(q), 0, math.cos(q)))).normalized(), (where.to_3x3() @ UP).normalized()) for q in (math.pi * k / n for k in range(2 * n))]
        hem(m, foot[0], foot[1], path, [(0.0, -0.1), (r * 0.3, -0.03), (0.0, 0.09)], middle=tuple(where @ Vector((0, 0, 0))))


def tunic(m, t, chest, front, buttons, belt=(2.2, 0.15, 0.11), clasp=(0.25, 0.19), segments=14, grow=0.04, trim=0.055):
    """A farda por cima do peito: o plastrão azul-noite com o debrum, as duas fileiras de botões, o cinto e a fivela. front = [(altura, meia largura)] de baixo para
    cima; buttons = [(altura, x)]; belt = (altura, meia altura, quanto sai). As alturas são do boneco padrão."""
    rows = [(y * t, x) for y, x in front]
    mid = (0, sum(y for y, _ in rows) / len(rows), chest.at(rows[0][0])[4] + 0.05)
    panel(m, "TorsoGola", NIGHT, chest, [(y, -x, x) for y, x in rows], cols=4, grow=grow)
    for s in (-1, 1):
        piping(m, "TorsoDebrum", GOLD, [chest.face(s * x, y, grow - 0.02) for y, x in rows], mid, trim, 0.08)
        for y, x in buttons:
            button(m, "TorsoDebrum", GOLD, chest, s * x, y * t)
    if belt:
        ring(m, "TorsoGola", NIGHT, chest, belt[0] * t, belt[1], segments, high=belt[2])
        buckle(m, "TorsoDebrum", GOLD, (0, belt[0] * t, chest.face(0, belt[0] * t, belt[2] - 0.01).z), *clasp)


# ---------------------------------------------------------------------------
# o quepe
# ---------------------------------------------------------------------------

class Quepe:
    """O quepe de gala, no quadro dele: a origem é o meio da boca, -Z a frente. at = onde ela fica (y a partir do meio do crânio); mouth e top = as meias medidas
    (x, z) da boca e do alto; band e crown = as alturas da faixa e do pano; peak = quanto a frente sobe a mais; lean = tombado (para trás, para a direita dele)."""

    def __init__(self, at, mouth, top, band, crown, peak=0.12, lean=(0, 0), size=1.0):
        (rx, rz), (tx, tz) = mouth, top
        self.band, self.tall, self.peak = band, band + crown, peak

        def step(k, u):
            return (band + crown * u, rx + (tx - rx) * k, rz + (tz - rz) * k)
        self.rows = [(0.0, rx, rz), (band, rx, rz), step(0.62, 0.34), step(1.0, 0.76), (band + crown * 0.95, tx * 0.88, tz * 0.88), (band + crown, tx * 0.55, tz * 0.55)]
        self.where = lp.place((at[0], HEAD_Y + at[1], at[2]), (lean[0], 0, lean[1]), size)

    def local(self, turn, y, grow=0.0):
        rows = self.rows
        a, b = next(((p, q) for p, q in zip(rows, rows[1:]) if y <= q[0]), (rows[-2], rows[-1]))
        t = min(1.0, max(0.0, (y - a[0]) / max(1e-6, b[0] - a[0])))
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        up = self.peak * ((1 + c) / 2) ** 1.3 * max(0.0, y - self.band) / (self.tall - self.band)
        return Vector(((a[1] + (b[1] - a[1]) * t + grow) * s, y + up, -(a[2] + (b[2] - a[2]) * t + grow) * c))

    def point(self, turn, y, grow=0.0):
        return self.where @ self.local(turn, y, grow)

    def front(self, x, y, g=0.0):
        """O ponto da frente do quepe, x para o lado e y para cima da boca: para o brasão."""
        wide = abs(self.local(90, y).x)
        return self.point(math.degrees(math.asin(max(-0.98, min(0.98, x / wide)))), y, g)

    def plate(self, high):
        """A chapa do brasão: um plano encostado na frente do quepe, na altura `high`: (x, y, quanto sai) a partir do meio dele."""
        mid = self.front(0, high)
        up = (self.front(0, high + 0.12) - self.front(0, high - 0.12)).normalized()
        side = (self.where.to_3x3() @ Vector((1, 0, 0))).normalized()
        out = side.cross(up)
        out = out if out.z < 0 else -out
        return lambda x, y, g=0.0: mid + side * x + up * y + out * g

    def middle(self, y=None):
        return tuple(self.where @ Vector((0, self.band if y is None else y, 0)))

    def draw(self, m, colors=(BLUE, NIGHT, GOLD), labels=("HeadQuepe", "HeadAba", "HeadBrasao"), segments=18, visor=(0.36, 62, 0.12), badge=0.24, low=0.5):
        """O pano com o debrum de ouro na quina, a faixa, a aba de beirada dourada e a estrela. low = a altura da estrela no pano."""
        cloth, dark, gold = colors
        hat, brim, crest = labels
        middle, turns = self.middle(), [360 * (i + 0.5) / segments for i in range(segments)]
        rows = self.rows

        def crown(bm):
            made = sheet(bm, [[self.point(t, y) for t in turns] for y in [r[0] for r in rows[1:]]], True)
            tip = bm.verts.new(self.where @ Vector((0, self.tall + self.peak / 2 + 0.03, 0)))
            for i in range(segments):
                bm.faces.new((made[-1][i], made[-1][(i + 1) % segments], tip))
        add_open(m, hat, cloth, crown, middle=middle)

        def base(bm):
            made = sheet(bm, [[self.point(t, y, g) for t in turns] for y, g in ((0.0, 0.04), (self.band, 0.05), (self.band + 0.03, 0.0))], True)
            bm.faces.new(made[0])
        add_open(m, brim, dark, base, middle=middle)
        long, span, drop = visor
        cols = 8

        def edge(u, reach, dy):
            foot = self.local(span * u, 0.05, 0.03)
            return self.where @ (foot + Vector((foot.x * 0.12 * reach, -drop * (0.35 + 1.1 * u * u) * reach + dy, -long * max(0.0, 1 - abs(u) ** 2.6) * reach)))

        def shade(bm):
            us = [2 * i / cols - 1 for i in range(cols + 1)]
            made = sheet(bm, [[edge(u, r, dy) for u in us] for r, dy in ((0.0, 0.07), (0.62, 0.06), (1.0, 0.0), (0.0, -0.05))])
            for i in (0, cols):
                bm.faces.new([row[i] for row in made])
        m.add(brim, dark, shade)
        piping(m, crest, gold, [edge(2 * i / cols - 1, 1.0, -0.01) for i in range(cols + 1)], self.where @ Vector((0, -0.1, 0.1)), 0.05, 0.05, taper=True)
        piping(m, crest, gold, [self.point(t, rows[3][0]) for t in turns], middle, 0.055, 0.06, closed=True)
        high = self.band + (self.tall - self.band) * low
        if badge:
            gem(m, crest, gold, self.plate(high), star(0, 0, badge), (0, 0), 0.21, low=0.07, deep=-0.2, middle=self.where @ Vector((0, high, 0)))


# ---------------------------------------------------------------------------
# a tropa: o capacete e o colete
# ---------------------------------------------------------------------------

def helmet(m, line=(44, 56, 102, 118, 122), grow=0.22, glass=(64, 39, 9), segments=20, hinge=0.18, top=0.08, rows=3):
    """O capacete liso, com a beirada de aço, e a viseira levantada na testa, que acende (HeadViseiraTropa), presa em duas dobradiças. line = até onde ele desce (frente,
    têmpora, lado, atrás da orelha, nuca, em graus do alto da cabeça); glass = (até onde a viseira abre para cada lado, a beirada de baixo, a de cima, em graus do alto)."""
    shell(m, "HeadCapaceteTropa", BLACK, line, grow, segments=segments, rows=rows, tuck=-0.05, top=top, soft=False)
    m.soft["HeadCapaceteTropa"] = lambda p: Vector((p.x / (0.72 + grow) ** 2, (p.y - HEAD_Y) / (0.8 + grow) ** 2, p.z / (0.68 + grow) ** 2)).normalized()
    piping(m, "HeadAcoTropa", SILVER, [skull(360 * k / segments, around(line, 360 * k / segments), grow) for k in range(segments)], (0, HEAD_Y, 0), 0.085, 0.09, closed=True)
    span, low, high = glass
    cols = 7

    def at(u, v, g):
        return skull(span * u * (1 + 0.1 * v), low + (high - low) * v * (1 - 0.35 * u * u), grow + top * max(0.0, 1 - low / 90) + g)

    def pane(bm):
        sheet(bm, [[at(2 * k / cols - 1, v, g * (1 - 0.35 * abs(2 * k / cols - 1) ** 3)) for k in range(cols + 1)] for v, g in ((0.0, 0.0), (0.03, 0.17), (0.55, 0.2), (1.0, 0.02))])
    add_open(m, "HeadViseiraTropa", ICE, pane, middle=(0, HEAD_Y, 0.1))
    for s in (-1, 1):
        p = at(s * 1.02, 0.45, 0.0)
        out = (p - Vector((0, HEAD_Y + 0.3, 0.1))).normalized()
        a = out.cross(UP).normalized()
        b = out.cross(a)

        def disc(bm, p=p, out=out, a=a, b=b):
            made = sheet(bm, [[p + out * h + (a * math.cos(q) + b * math.sin(q)) * hinge * k for q in (2 * math.pi * j / 7 for j in range(7))] for k, h in ((1.0, 0.0), (0.86, 0.2))], True)
            bm.faces.new(made[-1])
        add_open(m, "HeadAcoTropa", SILVER, disc, middle=tuple(p - out * 0.4))


def vest(m, body, y, w, h, badge=0.2, lift=0.2, straps=3.3, light=True, back=True, pouches=True, square=4.2, sink=0.0):
    """O colete acolchoado por cima da farda: a placa da frente e a das costas com o vivo de aço, as alças, a faixa de luz, a estrela e os bolsos. y = o meio dele, w e h = as
    meias medidas; straps = a altura do ombro (tudo no tamanho final); sink = quanto a estrela entra no colete (na barriga redonda ela ficava no ar)."""
    def behind(px, py, g=0.0):
        return body.face(px, py, g, side=1)
    mid = (0, y, body.at(y)[4])
    for where, k in ((body.face, 1.0), (behind, 1.1))[:2 if back else 1]:
        edge = oval(0, y, w * k, h, 10, square=square)

        def pad(bm, where=where, edge=edge):
            made = sheet(bm, [[where(x * q, y + (py - y) * q, g) for x, py in edge] for q, g in ((1.0, 0.0), (0.98, lift * 0.8), (0.8, lift), (0.36, lift * 1.04))], True)
            bm.faces.new(made[-1])
        add_open(m, "TorsoColeteTropa", BLACK, pad, middle=mid)
        if where is body.face:
            piping(m, "TorsoAcoTropa", SILVER, [where(x * 0.94, y + (py - y) * 0.94, lift * 0.86) for x, py in edge], mid, 0.05, 0.05, closed=True)
    if straps:
        for s in (-1, 1):
            ends = [body.face(s * w * 0.66, y + h * 0.7, lift * 0.6), body.point(s * 54, straps - 0.02, 0.08), body.point(s * 126, straps - 0.02, 0.08), behind(s * w * 0.66, y + h * 0.7, lift * 0.6)]
            piping(m, "TorsoColeteTropa", BLACK, ends, (0, straps - 0.7, 0), 0.13, 0.11, low=-0.05)
    if light:
        bar = [(-w * 0.62, 0.055), (w * 0.62, 0.055), (w * 0.62, -0.055), (-w * 0.62, -0.055)]
        # a faixa que brilha no escuro: acesa sempre (é a única peça assim), para a tropa não sumir de noite na Cidade Neon
        gem(m, "TorsoLuzTropa", ICE, lambda px, py, g=0.0: body.face(px, y - h * 0.5 + py, lift + g), bar, (0, 0), 0.06, low=0.05, deep=-0.06, material="Neon")
    if badge:
        gem(m, "TorsoAcoTropa", SILVER, plate(body, 0, y + h * 0.2), star(0, 0, badge), (0, 0), lift + 0.17 - sink, low=lift + 0.06 - sink, deep=lift - 0.08 - sink)
    if pouches:
        for x in (-0.5, 0.5):
            m.box("TorsoColeteTropa", BLACK, (w * 0.62, 0.28, 0.24), tuple(body.face(x * w, y - h * 1.04, lift * 0.7)), (0, -14 * (1 if x > 0 else -1), 0), bevel=0.0)


# ---------------------------------------------------------------------------
# a elite: as ombreiras de duas camadas, cada uma com a lâmina de ouro
# ---------------------------------------------------------------------------

BLADE = [(-0.22, -0.02), (0.12, 0.3), (0.32, 0.66), (0.36, 1.12), (0.68, 0.74), (0.74, 0.3), (0.52, -0.08)]  # a lâmina de frente: do pé de dentro à ponta e de volta


def blade(m, label, color, where, side, scale=1.0, thick=0.12, outline=BLADE):
    """Uma lâmina lapidada, com a nervura no meio dos dois lados. where = o lugar do pé dela; side = 1 aponta para a direita dele."""
    rim = [where @ Vector((side * x * scale, y * scale, 0)) for x, y in outline]
    cx, cy = sum(x for x, _ in outline) / len(outline), sum(y for _, y in outline) / len(outline)
    tris = []
    for z in (-1, 1):
        top = where @ Vector((side * cx * scale, cy * scale, z * thick))
        tris += [(top, rim[i], rim[(i + 1) % len(rim)]) for i in range(len(rim))]
    facets(m, label, color, tris, where @ Vector((side * cx * scale, cy * scale, 0)))


def pauldron(m, at, side, r=0.6, tilt=14, tall=1.0, upper=True, lower=True, second=0.72, segments=10):
    """A ombreira da elite: a concha de ouro por cima de outra, mais escura, a lâmina grande e a menor atrás. upper e lower = com a concha de cima e com a de baixo (quem já tem
    a dragona não precisa da de cima); second = o tamanho da lâmina de trás (0 = sem ela). Devolve o lugar dela, para o giroflex ir em cima."""
    where = lp.place(at, (0, 0, -side * tilt))

    def shell_of(label, color, place, prof, tip=None):
        def shape(bm):
            made = sheet(bm, [[place @ Vector((q * r * math.sin(a), y * r, q * r * math.cos(a))) for a in (2 * math.pi * k / segments for k in range(segments))] for q, y in prof], True)
            if tip is not None:
                top = bm.verts.new(place @ Vector((0, tip * r, 0)))
                for k in range(segments):
                    bm.faces.new((made[-1][k], made[-1][(k + 1) % segments], top))
        add_open(m, label, color, shape, middle=tuple(place @ Vector((0, -0.3 * r, 0))))
    if lower:
        shell_of("TorsoOmbroElite", AMBER, where @ lp.place((side * r * 0.24, -r * 0.34, 0), (0, 0, -side * 14)), [(1.0, -0.4), (1.1, -0.14), (0.8, 0.2)])
    if upper:
        shell_of("TorsoOmbreiraElite", GOLD, where, [(0.98, -0.26), (1.08, -0.04), (0.8, 0.32)], 0.45)
    blade(m, "TorsoOmbreiraElite", GOLD, where @ lp.place((side * r * 0.42, r * 0.12, -0.05), (0, side * 12, 0)), side, tall)
    if second:
        blade(m, "TorsoOmbreiraElite", GOLD, where @ lp.place((side * r * 0.3, r * 0.05, 0.3), (0, side * -26, side * 14)), side, tall * second)
    return where


# ---------------------------------------------------------------------------
# o rosto
# ---------------------------------------------------------------------------

IRIS = lp.rgb(36, 150, 255)


def eyes(m, skin, x, y, w, h, lift, look, iris=IRIS, n=18, where=face):
    """Os dois olhos saltados: o branco, a íris de cor, a pupila e os dois brilhos; e o olho fechado da pancada, no direito. look = (quanto olha para dentro, para
    baixo, meia largura e meia altura da íris)."""
    out = {}
    for s in (-1, 1):
        on = out[s] = dome(s * x, y, w, h, lift, where)
        cx, cy, iw, ih = s * (x - look[0]), y - look[1], look[2], look[3]
        middle = tuple(on(s * x, y, -0.3))
        patch(m, "HeadOlho", EYE, oval(s * x, y, w, h, n), lift, where=where, rings=2, edge=0.0, middle=middle)
        patch(m, "HeadIris", iris, oval(cx, cy, iw, ih, 14), 0.03, where=on, rings=1, edge=0.012, middle=middle)
        patch(m, "HeadPupila", INK, oval(cx, cy - ih * 0.04, iw * 0.62, ih * 0.64, 12), 0.044, where=on, rings=1, edge=0.03, middle=middle)
        patch(m, "HeadOlho", EYE, oval(cx - iw * 0.34, cy + ih * 0.4, iw * 0.36, ih * 0.33, 8), 0.062, where=on, rings=1, edge=0.05, middle=middle)
    wink(m, near(skin), x, y, w, h, out[1])
    return out


def wink(m, skin, x, y, w, h, on):
    """O olho fechado da pancada, por cima do outro (o jogo só mostra na hora)."""
    patch(m, "HeadPisca", skin, oval(x, y, w * 1.12, h * 1.12, 10), 0.1, where=on, rings=2, edge=0.035, middle=tuple(on(x, y, -0.3)))
    m.sweep("HeadPiscaRisco", lp.rgb(34, 28, 38), [on(x + w * u, y + h * v, 0.09) for u, v in ((-0.84, 0.16), (-0.36, -0.2), (0.36, -0.2), (0.84, 0.16))], 0.04, segments=4)


def brows(m, color, x, y, w, thick, calm, angry, lift=0.1, where=face):
    """As sobrancelhas de sempre (HeadSobra) e as de bravo (HeadBrava), cada par numa peça. calm e angry = (a ponta de dentro, a de fora, o arco), a partir de y."""
    for label, tint, (inner, outer, arch) in (("HeadSobra", near(color, 2), calm), ("HeadBrava", near(color, 4), angry)):
        for s in (-1, 1):
            lock(m, label, tint, [where(s * (x - w), y + inner, lift), where(s * x, y + (inner + outer) / 2 + arch, lift), where(s * (x + w), y + outer, lift * 0.7)], [thick * 0.95, thick, thick * 0.42], 4)
