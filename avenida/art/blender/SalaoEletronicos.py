"""A loja de Eletrônicos por dentro, "loja do futuro": o balcão, o piso e o que veste as paredes e o teto.

  BalcaoEletronicos: o balcão é um controle de videogame gigante e mascarado, com os olhos (os dois manches) de olho no caixa. Atrás, a
    tampa das pilhas não fecha mais e está presa com fita, como em toda casa.
  PisoEletronicos: placas hexagonais escuras; um corredor mais claro, com um fio de luz de cada lado, leva da porta ao controle.
  SalaoEletronicos: painéis de cantos redondos, trilhas de circuito, colunas e costelas que atravessam o teto, e os anéis de luz do caixa.

O frame é o da âncora Interior<Loja> (builder/interiors.py): a origem no chão, no meio da frente da loja; z cresce para o fundo e x = s·u.
O balcão que colide (Counter do shops.py) fica todo por dentro do modelo; a frente passa dele no máximo 0,6 (ali fica o boneco no roubo).
O caixa registrador continua em cima dele. As ajudas daqui (loft, plate, trail...) servem também às outras lojas (SalaoJoalheria e SalaoQuiosque).

Rodar: python3 avenida/art/blender/build_all.py SalaoEletronicos"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lowpoly as lp  # noqa: E402  (o bpy antes do mathutils)
from CasaDentroA import Kit, ccw, dark, oval, rect, soft  # noqa: E402  (o pincel da casa por dentro)
from mathutils import Matrix, Vector  # noqa: E402

NEON = "Neon"
rgb = lp.rgb
VIEW = (0.55, 0.5, -1.0)
COUNTER_TRIS, FLOOR_TRIS, ROOM_TRIS = 3200, 1200, 3500  # a cota de cada modelo no jogo
SPARE = 700  # o desenho pode passar da cota nisto: é o que o lighten tira do que ninguém vê

SHELL, SHELL_D = rgb(236, 232, 250), rgb(206, 198, 234)  # o corpo do controle
VIOLET, INK, INK_L = rgb(122, 86, 220), rgb(40, 35, 64), rgb(66, 58, 104)
CORAL, YELLOW, AQUA, LIME, WHITE = rgb(255, 98, 130), rgb(255, 202, 64), rgb(66, 206, 220), rgb(146, 222, 96), rgb(250, 250, 252)
GLOW, GLOW_S = rgb(56, 178, 196), rgb(36, 122, 142)  # a luz fina: um ciano manso, que não estoura (GLOW_S: a do chão e a das paredes)


# ---------------------------------------------------------------------------
# as ajudas das três lojas
# ---------------------------------------------------------------------------

def model(name, limit, view=VIEW):
    m = lp.Model(name, limit=limit + SPARE, view=view, sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    return m


def rounded(corners, turn=28):
    """Contorno de cantos redondos: corners [(x, y, raio)]; o canto ganha um ponto a cada `turn` graus que ele vira (raio 0: canto vivo)."""
    out, n = [], len(corners)
    for i in range(n):
        a, p, b = (Vector(corners[j % n][:2]) for j in (i - 1, i, i + 1))
        if corners[i][2] <= 0:
            out.append(tuple(p))
        else:
            steps = max(1, round(math.degrees((p - a).angle(b - p)) / turn))
            out += lp.rounded_outline([a, p, b], [0, corners[i][2], 0], steps)[1:-1]
    return out


def mirror(right):
    """O contorno inteiro de uma forma simétrica, da metade direita (de baixo para cima, anti-horária)."""
    return right + [(-p[0], *p[1:]) for p in reversed(right) if p[0] > 0]


def inset(outline, d):
    """O contorno anti-horário encolhido para dentro: d é um número ou um por ponto."""
    n, out = len(outline), []
    for i in range(n):
        p, a, b = Vector(outline[i]), Vector(outline[i - 1]), Vector(outline[(i + 1) % n])
        u, v = (p - a).normalized(), (b - p).normalized()
        w = Vector((-u.y - v.y, u.x + v.x))
        out.append(tuple(p + w * ((d[i] if isinstance(d, (list, tuple)) else d) / max(0.4, 1 + u.dot(v)))))
    return out


def arc_steps(steps):
    """[(quanto para dentro, quanto para baixo)] de uma borda redonda, da lateral até a face (0 a 1)."""
    return [(1 - math.cos(math.pi / 2 * j / steps), 1 - math.sin(math.pi / 2 * j / steps)) for j in range(steps + 1)]


def skin(rings):
    """As faces entre anéis fechados de pontos (x, y, z), anti-horários para quem olha do lado do último anel."""
    n = len(rings[0])
    return [[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]] for a, b in zip(rings, rings[1:]) for i in range(n)]


def plate(k, label, color, outline, z0, z1, r=0.06, steps=0, mat=""):
    """Placa de pé com a beirada redonda, sem o fundo (a frente olha para +Z): steps 0 é só o chanfro."""
    o = ccw(outline)
    if steps:
        rings = [[(x, y, z0) for x, y in o]] + [[(x, y, z1 - r * down) for x, y in inset(o, r * into)] for into, down in arc_steps(steps)]
    else:
        rings = [[(x, y, z0) for x, y in o], [(x, y, z1) for x, y in inset(o, r)]]
    k.faces(label, color, skin(rings), mat)
    k.faces(label, color, [rings[-1]], mat)


def cut(loops, point, normal):
    """As faces cortadas por um plano: (as do lado da normal, as do outro)."""
    point, normal = Vector(point), Vector(normal)
    sides = [], []
    for loop in loops:
        pts = [Vector(p) for p in loop]
        dist = [(p - point).dot(normal) for p in pts]
        for out, s in zip(sides, (1, -1)):
            new = []
            for i, p in enumerate(pts):
                a, b = dist[i - 1] * s, dist[i] * s
                if a * b < 0:
                    new.append(pts[i - 1].lerp(p, a / (a - b)))
                if b >= 0:
                    new.append(p)
            if len(new) > 2 and any(d * s > 1e-6 for d in dist):
                out.append([tuple(p) for p in new])
    return sides


def trail(k, label, color, points, w, z0=0.0, z1=None, mat=""):
    """Fita ao longo de uma linha (pontos x, y), de frente para +Z; com z1, em relevo e de beiradas chanfradas."""
    pts = [Vector(p) for p in points]
    side = []
    for i, p in enumerate(pts):
        u = (p - pts[i - 1]).normalized() if i else (pts[1] - p).normalized()
        v = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else u
        side.append(Vector((-u.y - v.y, u.x + v.x)) / max(0.5, 1 + u.dot(v)))
    h = w / 2

    def line(o, z):
        return [(*(p + s * o), z) for p, s in zip(pts, side)]
    if z1 is None:
        rows = [line(-h, z0), line(h, z0)]
    else:
        t = h - min(0.45 * h, z1 - z0)
        rows = [line(-h, z0), line(-t, z1), line(t, z1), line(h, z0)]
    k.faces(label, color, [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(rows, rows[1:]) for i in range(len(pts) - 1)], mat)


def bend(points, r, steps=2):
    """Uma linha aberta com as dobras redondas."""
    out = [points[0]]
    for a, p, b in zip(points, points[1:], points[2:]):
        a, p, b = Vector(a), Vector(p), Vector(b)
        t = min(r, 0.45 * (a - p).length, 0.45 * (b - p).length)
        p1, p2 = p + (a - p).normalized() * t, p + (b - p).normalized() * t
        for j in range(steps + 1):
            q = j / steps
            out.append(tuple(p1 * (1 - q) ** 2 + p * 2 * q * (1 - q) + p2 * q * q))
    out.append(points[-1])
    return out


def shape_rings(bm, rings, caps=True):
    """Sólido de anéis fechados (todos com o mesmo tanto de pontos) e, com caps, as duas pontas."""
    rows = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if caps:
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])


def solid(k, label, color, rings, mat="", caps=True):
    k.add(label, color, shape_rings, Matrix.Identity(4), mat, rings=rings, caps=caps)


def disc(k, label, color, r, x, y, z, n=12, mat="", sy=1.0, a0=0.0):
    k.decal(label, color, oval(r, r * sy, n, x, y, a0), z, mat)


def ease(a, b, t):
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t * t * (3 - 2 * t)


def clip(poly, box):
    """O polígono (x, z) cortado pelo retângulo (x0, x1, z0, z1)."""
    x0, x1, z0, z1 = box
    for axis, limit, keep in ((0, x0, 1), (0, x1, -1), (1, z0, 1), (1, z1, -1)):
        out = []
        for a, b in zip(poly[-1:] + poly[:-1], poly):
            ina, inb = (a[axis] - limit) * keep >= 0, (b[axis] - limit) * keep >= 0
            if ina != inb:
                t = (limit - a[axis]) / (b[axis] - a[axis])
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            if inb:
                out.append(b)
        poly = out
        if len(poly) < 3:
            return []
    return poly


def frames(k, hall):
    """O frame de cada parede de hall (x0, x1, z0, z1): x ao longo dela, y para cima, z para dentro.
    right (x1): x = z; left (x0): x = -z; back (z1): x = -x; front (z0): x = x."""
    x0, x1, z0, z1 = hall
    return {"right": k.at((x1, 0, 0), (0, -90, 0)), "left": k.at((x0, 0, 0), (0, 90, 0)), "back": k.at((0, 0, z1), (0, 180, 0)), "front": k.at((0, 0, z0))}


def cove(w, label, color, a, b, y0, y1, r, steps=4):
    """A sanca: um quarto de círculo entre a parede (y0) e o teto (y1), de a até b."""
    pts = [(r * (1 - math.cos(math.pi / 2 * j / steps)), y0 + (y1 - y0) * math.sin(math.pi / 2 * j / steps)) for j in range(steps + 1)]
    w.faces(label, color, [[(a, ya, za), (b, ya, za), (b, yb, zb), (a, yb, zb)] for (za, ya), (zb, yb) in zip(pts, pts[1:])])


def panel(w, color, x0, x1, y0, y1, r=0.9, h=0.12, label="Painel", steps=2):
    """Painel de parede de cantos redondos, em relevo."""
    plate(w, label, color, soft(rect(x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2), r, steps), 0.0, h, r=min(0.1, h))


def rib(k, label, color, z, half, y0, y1, r, wide, deep, steps=3):
    """Costela: sai de uma parede em y0, faz a curva (raio r), atravessa o teto (y1) e desce na outra."""
    arc = [math.pi / 2 * j / steps for j in range(steps + 1)]
    path = [(-half, y0, 1, 0)] + [(-half + r * (1 - math.cos(a)), y1 - r * (1 - math.sin(a)), math.cos(a), -math.sin(a)) for a in arc]
    path += [(-x, y, -nx, ny) for x, y, nx, ny in reversed(path)]
    rows = [[(x + nx * d, y + ny * d, z + o) for x, y, nx, ny in path] for o, d in ((wide, 0), (wide * 0.55, deep), (-wide * 0.55, deep), (-wide, 0))]
    k.faces(label, color, [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(rows, rows[1:]) for i in range(len(path) - 1)])


def half_column(w, label, color, x, r, y1, n=6, bands=(), light=None):
    """Meia coluna redonda encostada na parede, com pé e capitel; bands: as alturas dos aros de luz."""
    prof = [(r * 1.4, 0), (r * 1.4, 0.6), (r * 1.04, 1.1), (r, y1 - 1.9), (r * 1.12, y1 - 1.3), (r * 1.55, y1)]

    def row(q, y):
        return [(x - q * math.cos(math.pi * i / n), y, q * math.sin(math.pi * i / n)) for i in range(n + 1)]
    def wrap(rows):
        return [[a[i], a[i + 1], b[i + 1], b[i]] for a, b in zip(rows, rows[1:]) for i in range(n)]
    w.faces(label, color, wrap([row(q, y) for q, y in prof]))
    for y in bands:
        w.faces("Neon", light, wrap([row(r + 0.07, y - 0.2), row(r + 0.07, y + 0.2)]), NEON)


def ring(k, x, z, y, r, w, h, label, color, light, n=28):
    """Anel de luz pendurado do teto: a cinta e, embaixo, a faixa acesa."""
    def loop(q, yy):
        return [(x + q * math.cos(2 * math.pi * i / n), yy, z + q * math.sin(2 * math.pi * i / n)) for i in range(n)]
    out = [loop(r + w / 2, y + h), loop(r + w / 2, y), loop(r + w * 0.2, y - 0.08)]
    into = [loop(r - w * 0.2, y - 0.08), loop(r - w / 2, y), loop(r - w / 2, y + h)]
    k.faces(label, color, skin(out) + skin(into))
    k.faces("Neon", light, skin([out[-1], into[0]]), NEON)


# ---------------------------------------------------------------------------
# o balcão: o controle mascarado
# ---------------------------------------------------------------------------
FRONT = 25.0  # a frente do Counter (z)
FACE = 0.24  # a frente do controle, para fora dela; o que tem relevo vai até 0,58
SEAM, BACK = -3.7, -7.3  # a emenda das duas metades do controle e as costas


def body_outline():
    """A silhueta do controle: o vale do caixa no meio, os dois ombros e as alças que descem até o chão."""
    return rounded(mirror([(8.4, 1.3, 0.9), (10.3, 0.0, 0.7), (15.2, 0.0, 1.3), (16.75, 3.6, 4.0), (15.7, 7.5, 3.0), (11.2, 8.55, 4.0),
                           (6.9, 7.9, 1.3), (5.5, 6.3, 0.9)]), 17)


def body_radii(outline):
    """O tamanho da borda redonda em cada ponto: pequena no vale do caixa e no arco de baixo (o Counter encosta ali), grande nos ombros e nas alças."""
    out = []
    for x, y in outline:
        x = abs(x)
        big = ease(1.15, 2.0, (x - 13.0) / 2.5)
        r = ease(0.2, big, (x - 5.6) / 2.4) if y > 4 else ease(0.2, big, (x - 9.8) / 3.5) * ease(0.35, 1.0, y / 1.8)
        out.append(max(0.18, r))
    return out


def counter():
    m = model("BalcaoEletronicos", COUNTER_TRIS)
    k = Kit(m)
    f = k.at((0, 0, FRONT), (0, 180, 0))  # de frente para quem entra: x para a direita dele, z para fora
    o = body_outline()
    r = body_radii(o)

    # o corpo: a metade da frente clara, com as pontas das alças mergulhadas na borracha; a de trás roxa; a emenda escura entre as duas
    front = [[(x, y, SEAM + 0.12) for x, y in o]] + [
        [(x, y, FACE - q * down) for (x, y), q in zip(inset(o, [q * into for q in r]), r)] for into, down in arc_steps(3)]
    body, face = skin(front), [front[-1]]
    for s in (1, -1):
        at, way = (12.6 * s, 1.95, 0), (0.42 * s, -1, 0)
        (tip, body), (toe, face) = cut(body, at, way), cut(face, at, way)
        f.faces("Costas", VIOLET, tip)
        f.faces("Costas", VIOLET, toe)
        for i in range(3):  # os frisos onde a mão agarra
            q = f.at((12.75 * s, 1.42 - 0.42 * i, FACE + 0.01), (0, 0, 23 * s))
            trail(q, "Emenda", INK, [(-0.8 - 0.1 * i, 0), (0.95 - 0.12 * i, 0)], 0.15, 0.0)
    f.faces("Corpo", SHELL, body)
    f.faces("Corpo", SHELL, face)
    rb = [min(q, 1.3) for q in r]
    back = [[(x, y, BACK + q * down) for (x, y), q in zip(inset(o, [q * into for q in rb]), rb)] for into, down in reversed(arc_steps(2))]
    back.append([(x, y, SEAM - 0.12) for x, y in o])
    f.faces("Costas", VIOLET, skin(back))
    f.faces("Costas", VIOLET, [back[0][::-1]])
    thin = inset(o, 0.14)
    f.faces("Emenda", INK, skin([[(x, y, SEAM - 0.14) for x, y in thin], [(x, y, SEAM + 0.14) for x, y in thin]]))
    # o rodapé recuado, com um fio de luz: o controle parece apoiado só nas alças
    f.box("Emenda", INK, (28.3, 1.5, 6.1), pos=(0, 0.75, -3.0))
    f.box("Neon", GLOW_S, (17.4, 0.16, 0.12), pos=(0, 0.34, 0.08), mat=NEON)
    # o berço do caixa registrador: a borracha que abraça a quina do balcão
    f.box("Borracha", INK_L, (9.8, 0.3, 6.6), pos=(0, 6.17, -2.9), r=0.12)

    # a máscara, os olhos (os manches) olhando para o caixa e a boca de luz, de canto
    mask = rounded(mirror([(0, 3.1, 0.6), (1.5, 2.6, 0.5), (3.2, 2.05, 1.2), (5.6, 2.2, 1.2), (6.7, 3.5, 1.2), (7.6, 5.6, 0.35), (5.2, 5.5, 1.0),
                           (2.6, 5.35, 1.0), (0, 4.9, 0.6)]), 22)
    plate(f, "Mascara", INK, mask, FACE, FACE + 0.12, r=0.08)
    z = FACE + 0.12
    for s in (-1, 1):
        x = 3.45 * s
        f.lathe("Olho", WHITE, [(1.5, 0), (1.42, 0.1), (0.8, 0.12)], pos=(x, 3.75, z), rot=(90, 0, 0), seg=26)
        px, py = x - 0.18 * s, 3.95  # a pupila é o manche: puxada para cima, de olho no caixa
        f.lathe("Manche", INK_L, [(0.98, 0.08), (0.96, 0.17), (0.82, 0.22), (0.5, 0.15), (0.0, 0.13)], pos=(px, py, z), rot=(90, 0, 0), seg=22)
        disc(f, "Olho", WHITE, 0.21, px - 0.36, py + 0.38, z + 0.23, 10)
        # as sobrancelhas são o start e o select
        q = f.at((3.72 * s, 5.5, 0), (0, 0, 12 * s))
        plate(q, "Destaque", CORAL, soft(rect(3.0, 0.62), 0.31, 2), FACE + 0.08, FACE + 0.33, r=0.12)
    smile = [(-1.75, 1.95), (-1.2, 1.72), (-0.4, 1.62), (0.5, 1.68), (1.3, 1.92), (1.95, 2.35)]
    f.tube("Neon", GLOW, [(x, y, FACE + 0.06) for x, y in smile], 0.14, seg=6, mat=NEON)

    # o direcional, no prato dele
    for x in (-10.7, 10.7):
        f.lathe("Prato", SHELL_D, [(2.62, 0.0), (2.44, 0.13), (2.2, 0.02), (0, 0.02)], pos=(x, 4.5, FACE), rot=(90, 0, 0), seg=24)
    q = f.at((-10.7, 4.5, 0))
    a, b = 0.62, 1.78
    cross = rounded([(x, y, c) for i in range(4) for x, y, c in [turned(p, i) for p in ((a, -a, 0), (b, -a, 0.26), (b, a, 0.26))]], 50)
    plate(q, "Mascara", INK, cross, FACE, FACE + 0.32, r=0.1)
    for i in range(4):
        q.at((0, 0, 0), (0, 0, 90 * i)).decal("Destaque", CORAL, [(1.55, 0), (1.12, 0.3), (1.12, -0.3)], FACE + 0.325)

    # os quatro botões, cada um com um desenho nosso: a máscara, o chinelo, o raio e o saco de dinheiro
    q = f.at((10.7, 4.5, 0))
    for i, (c, draw) in enumerate(((YELLOW, sign_mask), (AQUA, sign_flip), (CORAL, sign_bolt), (LIME, sign_bag))):
        t = math.radians(90 + 90 * i)
        x, y = 1.42 * math.cos(t), 1.42 * math.sin(t)
        q.lathe("Botao", c, [(0.86, 0.02), (0.86, 0.19), (0.73, 0.28), (0.0, 0.3)], pos=(x, y, FACE), rot=(90, 0, 0), seg=16)
        draw(q.at((x, y, FACE + 0.305)), INK, c)

    # em cima dos ombros: o botão de ombro na frente e o gatilho atrás
    top = sorted((p for p in o if p[1] > 6.4 and p[0] > 0), key=lambda p: p[0])
    way = along(top, 7.4, 14.9, 7)
    for s in (-1, 1):
        for label, c, za, zb, tall in (("Destaque", CORAL, -0.75, -3.0, 0.42), ("Costas", VIOLET, -4.2, -7.0, 0.9)):
            shoulder(f, label, c, [((s * x, y), (s * nx, ny)) for (x, y), (nx, ny) in way], za, zb, tall)

    battery(k.at((0, 0, FRONT - BACK)))
    return m


def turned(p, i):
    """O ponto (x, y, raio) girado i quartos de volta."""
    x, y, r = p
    for _ in range(i):
        x, y = -y, x
    return x, y, r


def along(path, x0, x1, n):
    """n pontos do contorno de cima entre x0 e x1, com a direção para fora: [((x, y), (nx, ny))]."""
    def at(x):
        for (xa, ya), (xb, yb) in zip(path, path[1:]):
            if xa <= x <= xb and xb > xa:
                return ya + (yb - ya) * (x - xa) / (xb - xa), (yb - ya) / (xb - xa)
        return path[-1][1], 0.0
    out = []
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1)
        y, d = at(x)
        size = math.hypot(1, d)
        out.append(((x, y), (-d / size, 1 / size)))
    return out


def shoulder(k, label, color, way, za, zb, tall):
    """Botão curvo que acompanha o ombro: afina nas duas pontas."""
    rings = []
    n = len(way)
    for i, ((x, y), (nx, ny)) in enumerate(way):
        t = i / (n - 1)
        grow = tall * (0.25 + 0.75 * math.sin(math.pi * t) ** 0.55) if 0 < t < 1 else tall * 0.12
        b = min(0.22, grow * 0.5)
        sect = [(-0.35, za), (grow - b, za), (grow, za - b), (grow, zb + b), (grow - b, zb), (-0.35, zb)]
        rings.append([(x + nx * o, y + ny * o, z) for o, z in sect])
    solid(k, label, color, rings)


def sign_mask(k, ink, back):
    k.decal("Mascara", ink, mirror([(0, -0.12), (0.2, -0.26), (0.48, -0.2), (0.6, 0.22), (0.3, 0.24), (0, 0.14)]))
    for s in (-1, 1):
        disc(k, "Botao", back, 0.13, 0.27 * s, 0.0, 0.004, 8)


def sign_bag(k, ink, back):
    k.decal("Mascara", ink, soft([(-0.44, -0.46), (0.44, -0.46), (0.52, -0.1), (0.16, 0.24), (-0.16, 0.24), (-0.52, -0.1)], 0.18, 2))
    k.decal("Mascara", ink, [(-0.1, 0.26), (0.1, 0.26), (0.26, 0.52), (0.0, 0.42), (-0.26, 0.52)])
    disc(k, "Botao", back, 0.19, 0, -0.14, 0.004, 8)


def sign_bolt(k, ink, back):
    k.decal("Mascara", ink, [(0.12, 0.56), (-0.34, -0.06), (-0.03, -0.06), (-0.14, -0.56), (0.36, 0.1), (0.05, 0.1)])


def sign_flip(k, ink, back):
    q = k.at((0, 0, 0), (0, 0, -18))
    q.decal("Mascara", ink, soft([(-0.2, -0.56), (0.18, -0.56), (0.24, 0.0), (0.34, 0.4), (0.1, 0.6), (-0.24, 0.52), (-0.32, 0.2)], 0.16, 2))
    trail(q, "Botao", back, [(-0.2, -0.12), (0.03, 0.34), (0.2, -0.08)], 0.09, 0.004)


def battery(k):
    """As costas: a tampa das pilhas não fecha mais e está presa com fita; por cima dela aparecem as pilhas."""
    plate(k, "Emenda", INK, soft(rect(9.6, 4.1, 0, 3.5), 0.5, 2), 0.0, 0.05, r=0.05)
    for y, s in ((4.72, 1), (3.35, -1)):
        q = k.at((0, y, 0.08))
        q.cyl("Pilha", AQUA, 5.7, 0.62, pos=(0.9 * s, 0, 0), axis="X", seg=10)
        q.cyl("Emenda", INK_L, 1.9, 0.62, pos=(-2.9 * s, 0, 0), axis="X", seg=10)
        q.cyl("Tampa", SHELL_D, 0.34, 0.27, pos=(3.92 * s, 0, 0), axis="X", seg=8)
    q = k.at((0.25, 2.75, 0.62), (-4, 0, -6))
    plate(q, "Tampa", rgb(150, 116, 240), soft(rect(8.7, 2.7), 0.45, 2), -0.4, 0.12, r=0.12)
    for i in range(4):  # o friso do polegar
        trail(q, "Emenda", INK, [(-0.75 + i * 0.5, -0.75), (-0.75 + i * 0.5, 0.35 - 0.25 * abs(i - 1.5))], 0.17, 0.13)
    for line in ([(-6.9, 1.75, 0.02), (-4.45, 2.55, 0.03), (-3.95, 2.72, 0.8), (-1.9, 3.35, 0.72)],
                 [(6.9, 2.95, 0.02), (4.75, 2.3, 0.03), (4.2, 2.14, 0.82), (2.2, 1.55, 0.86)]):
        tape(k, line, 0.86)
    for x in (-13.2, 13.2):
        for y in (1.6, 5.6):
            k.lathe("Tampa", dark(VIOLET, 0.6), [(0.34, 0), (0.3, 0.06), (0, 0.06)], pos=(x, y, 0), rot=(90, 0, 0), seg=6)


def tape(k, points, w):
    """Fita colada: passa pelos pontos (x, y, z), com a largura deitada no plano de quem olha."""
    a, b = Vector(points[0][:2]), Vector(points[-1][:2])
    d = (b - a).normalized()
    nx, ny = -d.y * w / 2, d.x * w / 2
    low, top = [(x - nx, y - ny, z) for x, y, z in points], [(x + nx, y + ny, z) for x, y, z in points]
    k.faces("Fita", YELLOW, [[low[i], low[i + 1], top[i + 1], top[i]] for i in range(len(points) - 1)])


# ---------------------------------------------------------------------------
# o piso: placas hexagonais e os fios de luz até o balcão
# ---------------------------------------------------------------------------
HALL = (-41.9, 41.9, 2.1, 51.4)  # o salão e a exposição, por dentro (x0, x1, z0, z1)
SLAB, AISLE, SEAMS = (rgb(62, 54, 106), rgb(54, 47, 93)), rgb(88, 76, 148), rgb(36, 31, 60)
BASE_Y, TILE_Y, LINE_Y = 0.07, 0.11, 0.14  # acima do piso de blocos e do desenho da fachada (0,04), sem cintilar


def floor():
    m = model("PisoEletronicos", FLOOR_TRIS)
    k = Kit(m)
    x0, x1, z0, z1 = HALL
    k.flat("Junta", SEAMS, [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], BASE_Y)
    size, gap = 2.5, 0.12
    wide = math.sqrt(3) * size
    hidden = [(-13.6, 13.6, 25.4, 32.0), (17.0, 35.0, 2.0, 5.6), (-35.0, -17.0, 2.0, 5.6), (38.8, 42, 10.6, 25.4), (-42, -38.8, 10.6, 25.4)]
    tiles = {}
    for j in range(int((z1 - z0) / (1.5 * size)) + 2):
        cz = z0 + 1.5 * size * j
        for i in range(-11, 12):
            cx = wide * (i + (0.5 if j % 2 else 0))
            if any(a < cx - wide / 2 and cx + wide / 2 < b and c < cz - size and cz + size < d for a, b, c, d in hidden):
                continue
            q = size - gap
            hexa = clip([(cx + q * math.sin(math.pi / 3 * t), cz + q * math.cos(math.pi / 3 * t)) for t in range(6)], HALL)
            if hexa:
                aisle = abs(cx) < wide * 1.2 and cz < 24
                tiles.setdefault(AISLE if aisle else SLAB[(i * 5 + j * 3 + (i * j) % 7) % 2], []).append(hexa)
    for c, shapes in tiles.items():
        k.faces("Placa", c, [[(x, TILE_Y, z) for x, z in ccw(o)[::-1]] for o in shapes])
    # os fios de luz: a beirada das placas claras, da porta até o controle
    up = k.at((0, LINE_Y, 0), (-90, 0, 0))  # x fica x e y vira -z
    for s in (-1, 1):
        line = []
        for j in range(7):
            cz, x = z0 + 1.5 * size * j, wide * (1 if j % 2 else 1.5)
            line += [(x, max(z0 + 0.2, cz - size / 2)), (x, min(24.7, cz + size / 2))]
        trail(up, "Neon", GLOW_S, [(s * x, -z) for x, z in line], 0.15, mat=NEON)
    return m


# ---------------------------------------------------------------------------
# as paredes e o teto
# ---------------------------------------------------------------------------
WALL, COVE, RIB, CASE = rgb(118, 102, 188), rgb(98, 84, 164), rgb(158, 138, 236), rgb(86, 75, 140)
DEEP, TEAL, ROSE = rgb(74, 60, 150), rgb(34, 112, 132), rgb(168, 56, 92)  # os hexágonos acesos da parede
CEIL = 17.8


def hexes(w, cells, size, cx, cy, tones):
    """Os painéis hexagonais da parede: cells = [(coluna, fileira, tom)]; tones = [(cor, aceso)]."""
    wide = math.sqrt(3) * size
    for i, j, t in cells:
        x, y = cx + wide * (i + (0.5 if j % 2 else 0)), cy + 1.5 * size * j
        color, lit = tones[t]
        shape = [(x + (size - 0.12) * math.sin(math.pi / 3 * a), y + (size - 0.12) * math.cos(math.pi / 3 * a)) for a in range(6)]
        plate(w, "Neon" if lit else "Painel", color, shape, 0.0, 0.4, r=0.2, mat=NEON if lit else "")


def circuit(w, points, lit):
    """Uma trilha do circuito, com a bolinha na ponta."""
    trail(w, "Neon" if lit else "Trilha", GLOW_S if lit else RIB, bend(points, 0.8), 0.2 if lit else 0.34, 0.03, None if lit else 0.13, NEON if lit else "")
    x, y = points[-1]
    plate(w, "Trilha", RIB, oval(0.5, 0.5, 8, x, y), 0.0, 0.2, r=0.1)
    disc(w, "Neon", GLOW_S, 0.22, x, y, 0.21, 6, NEON)


def room():
    m = model("SalaoEletronicos", ROOM_TRIS)
    k = Kit(m)
    x0, x1, z0, z1 = HALL
    w = frames(k, HALL)
    # a sanca curva em volta de tudo
    for side, a, b in (("right", z0, z1), ("left", -z1, -z0), ("back", x0, x1), ("front", x0, x1)):
        cove(w[side], "Sanca", COVE, a, b, 16.05, CEIL, 1.7)
        trail(w[side], "Trilha", RIB, [(a, 15.98), (b, 15.98)], 0.42, 0.0, 0.2)
    # as costelas: duas descem em meias colunas, as outras ficam só no teto; entre elas, o forro em placas
    for z, low in ((8.0, True), (15.9, False), (35.3, True), (47.2, False)):
        rib(k, "Trilha", RIB, z, 41.9, 15.6 if low else 16.2, CEIL, 2.2, 0.8, 0.8)
        for side, sg in (("right", 1), ("left", -1)):
            if low:
                half_column(w[side], "Trilha", RIB, z * sg, 1.0, 16.4, bands=(3.2, 11.6), light=GLOW_S)
    for a, b in ((3.9, 7.0), (9.0, 14.9), (16.9, 34.3), (36.3, 46.2)):
        for c, d in ((-39.8, -13.2), (-12.8, 12.8), (13.2, 39.8)):
            k.faces("Forro", CASE, [[(x, CEIL - 0.03, z) for x, z in soft(rect(d - c, b - a, (c + d) / 2, (a + b) / 2), 1.2, 2)]])
    # os anéis de luz em volta da luminária do caixa
    ring(k, 0, 28, 16.75, 9.0, 1.0, 0.5, "Trilha", RIB, GLOW, n=28)
    ring(k, 0, 28, 17.1, 6.0, 0.7, 0.4, "Trilha", RIB, ROSE, n=24)
    # os painéis das paredes
    for side, sg in (("right", 1), ("left", -1)):
        for a, b, top in ((2.5, 6.4, 13.0), (26.3, 33.7, 13.0), (36.9, 43.8, 14.2), (44.1, 51.0, 14.2)):
            panel(w[side], WALL, *sorted((a * sg, b * sg)), 1.25, top)
    for a, b, lo, hi in ((-41.5, -35.6, 1.25, 15.6), (-35.3, -29.5, 1.25, 15.6), (-29.2, -23.4, 1.25, 15.6), (-12.6, -6.6, 1.25, 15.6), (-6.3, -0.3, 1.25, 15.6),
                         (0.3, 15.6, 12.4, 15.6), (16.0, 22.2, 1.25, 15.6), (22.5, 28.7, 1.25, 15.6), (29.0, 35.2, 1.25, 15.6), (35.5, 41.5, 1.25, 15.6)):
        panel(w["back"], WALL, a, b, lo, hi)
    for s in (-1, 1):
        for a, b, lo, hi in ((9.0, 15.4, 1.25, 12.6), (9.0, 24.6, 13.0, 15.7), (25.0, 41.0, 13.0, 15.7)):
            panel(w["front"], WALL, *sorted((a * s, b * s)), lo, hi)
        # ao lado da porta, duas trilhas
        for pts, lit in (([(10.6, 1.5), (10.6, 4.6), (12.6, 6.6), (12.6, 10.6)], False), ([(12.4, 1.5), (12.4, 3.2), (14.0, 4.8), (14.0, 8.4)], True)):
            circuit(w["front"].at((0, 0, 0.12)), [(x * s, y) for x, y in pts], lit)
    # no fundo dos lados, os hexágonos acesos e as trilhas que saem deles
    tones = [(COVE, False), (VIOLET, False), (DEEP, True), (TEAL, True), (ROSE, True)]
    cells = [(0, 0, 0), (1, 0, 3), (-1, 1, 1), (0, 1, 2), (1, 1, 0), (0, 2, 4), (1, 2, 1), (2, 2, 3), (0, 3, 0), (1, 3, 2)]
    for side, sg in (("right", 1), ("left", -1)):
        q = w[side].at((0, 0, 0.12))
        hexes(q, [(i if sg > 0 else -i - (1 if j % 2 else 0), j, t) for i, j, t in cells], 1.75, 42.2 * sg, 4.3, tones)
        for pts, lit in (([(39.0, 8.6), (39.0, 11.2), (40.2, 12.4), (40.2, 13.4)], True), ([(48.4, 8.4), (49.6, 9.6), (49.6, 13.2)], False)):
            circuit(q, [(x * sg, y) for x, y in pts], lit)
    # a divisória: o circuito que sobe de trás do balcão e se abre para os lados
    q = w["back"].at((0, 0, 0.12))
    lines = [[(-2.0, 1.5), (-2.0, 12.6), (-4.4, 15.0)], [(-4.0, 1.5), (-4.0, 6.4), (-6.4, 8.8), (-6.4, 13.4)],
             [(-6.0, 1.5), (-6.0, 4.4), (-9.2, 7.6), (-9.2, 11.4)], [(-8.0, 1.5), (-8.0, 2.4), (-11.2, 5.6), (-11.2, 14.4)],
             [(17.6, 1.5), (17.6, 12.0), (20.2, 14.6), (24.4, 14.6)], [(19.6, 1.5), (19.6, 10.4), (22.2, 13.0), (33.0, 13.0), (34.6, 14.6)],
             [(21.6, 1.5), (21.6, 9.0), (23.6, 11.0)], [(38.2, 1.5), (38.2, 8.2), (39.8, 9.8), (39.8, 14.4)],
             [(-25.2, 1.5), (-25.2, 5.0), (-27.0, 6.8), (-38.2, 6.8), (-39.8, 8.4), (-39.8, 13.6)], [(-27.4, 1.5), (-27.4, 4.6), (-35.0, 4.6)],
             [(-25.6, 9.4), (-25.6, 12.6), (-27.4, 14.4), (-36.0, 14.4)]]
    for i, pts in enumerate(lines):
        circuit(q, pts, i % 3 == 1)
    return m


PARTS = {"BalcaoEletronicos": counter, "PisoEletronicos": floor, "SalaoEletronicos": room}


def build():
    return [make() for make in PARTS.values()]


if __name__ == "__main__":
    lp.run(build)
