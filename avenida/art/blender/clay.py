"""
clay: argila. As formas moles dos guardiões das esteiras (a cabeça, o braço, a pata, o corpo) numa pele só, em vez de bolas coladas umas nas outras.

Cada forma é um campo: a distância de um ponto até ela, negativa do lado de dentro. Juntar duas com a emenda macia (`k` studs), tirar uma da outra e
cortar reto são contas com esses números. A pele é a superfície onde a conta dá zero: uma grade acha os pontos, o Blender junta os triângulos até a
quantidade pedida e cada ponto volta para cima da superfície. O mesmo campo serve para pintar (a pele se parte bem na linha da cor, sem uma cor
flutuar em cima da outra) e para assentar manchas, pedras e olhos que seguem a curva do corpo.

Tudo em studs, no espaço do Roblox. `pair=True` faz a forma e o reflexo dela no outro lado (z trocado de sinal): quase tudo aqui tem dois lados iguais.
"""
import math

import bpy  # antes do mathutils
import numpy as np
from mathutils import Euler

import lowpoly as lp

EPS = 1e-9


def turn(rot):
    """O giro (graus, a mesma ordem do lowpoly.place) numa matriz 3 x 3."""
    return np.array(Euler([math.radians(a) for a in rot], "XYZ").to_matrix())


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), EPS)


def _join(a, b, k):
    """O menor dos dois, com a emenda macia."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def egg(p, r, rot=(0, 0, 0), pair=False):
    """O campo de um ovo de três raios (ou de uma bola): negativo do lado de dentro. Serve de forma e de linha de pintura. `pair`: ele e o reflexo."""
    p, r = np.array(p, float), np.array(r if isinstance(r, (tuple, list)) else (r, r, r), float)
    m = turn(rot)

    def field(q):
        if pair:
            q = np.concatenate([q[..., :2], np.abs(q[..., 2:])], axis=-1)
        v = (q - p) @ m
        far = np.linalg.norm(v / r, axis=-1)
        return far * (far - 1) / np.maximum(np.linalg.norm(v / (r * r), axis=-1), EPS)
    return field


def either(*fields):
    """A linha de pintura que junta várias: dentro de qualquer uma."""
    return lambda q: np.min([f(q) for f in fields], axis=0)


class Clay:
    def __init__(self, k=0.3):
        self.k = k  # a emenda de costume
        self.items = []  # (campo, k, jeito: 1 junta, -1 tira)
        self.lo, self.hi = np.full(3, np.inf), np.full(3, -np.inf)

    # ---------------------------------------------------------------- formas

    def _put(self, field, middle, reach, k, cut):
        self.items.append((field, self.k if k is None else k, -1 if cut else 1))
        if not cut:
            self.lo = np.minimum(self.lo, np.asarray(middle, float) - reach)
            self.hi = np.maximum(self.hi, np.asarray(middle, float) + reach)

    def _both(self, make, pair):
        for side in ((1, -1) if pair else (1,)):
            make(np.array((1.0, 1.0, side)))

    def ball(self, p, r, rot=(0, 0, 0), k=None, cut=False, pair=False):
        """Bola, ou ovo com três raios."""
        one = egg(p, r, rot)
        self._both(lambda side: self._put(lambda q: one(q * side), np.array(p) * side, float(np.max(r)), k, cut), pair)

    def bone(self, a, b, ra, rb=None, k=None, cut=False, pair=False, flat=(1, 1, 1)):
        """Osso: de um ponto ao outro, de um raio ao outro. `flat` achata a forma inteira em volta de `a`."""
        rb = ra if rb is None else rb
        a, b, flat = np.array(a, float), np.array(b, float), np.array(flat, float)

        def make(side):
            ba = (b - a) / flat
            span = max(float(ba @ ba), EPS)

            def field(q):
                pa = (q * side - a) / flat
                h = np.clip(pa @ ba / span, 0, 1)
                return (np.linalg.norm(pa - h[..., None] * ba, axis=-1) - (ra + (rb - ra) * h)) * float(flat.min())
            top = max(ra, rb) * float(flat.max())
            self._put(field, a * side, top, k, cut)
            if not cut:
                self.lo, self.hi = np.minimum(self.lo, b * side - top), np.maximum(self.hi, b * side + top)
        self._both(make, pair)

    def line(self, points, radii, k=None, cut=False, pair=False, flat=(1, 1, 1)):
        """Vários ossos seguidos, uma forma só (sem engordar nas juntas)."""
        radii = list(radii) if isinstance(radii, (list, tuple)) else [radii] * len(points)
        pts, flat = [np.array(p, float) for p in points], np.array(flat, float)

        def make(side):
            def field(q):
                q, best = q * side, None
                for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:]):
                    ba, pa = (b - a) / flat, (q - a) / flat
                    h = np.clip(pa @ ba / max(float(ba @ ba), EPS), 0, 1)
                    d = np.linalg.norm(pa - h[..., None] * ba, axis=-1) - (ra + (rb - ra) * h)
                    best = d if best is None else np.minimum(best, d)
                return best * float(flat.min())
            for p, r in zip(pts, radii):
                self.lo, self.hi = (self.lo, self.hi) if cut else (np.minimum(self.lo, p * side - r), np.maximum(self.hi, p * side + r))
            self.items.append((field, self.k if k is None else k, -1 if cut else 1))
        self._both(make, pair)

    def brick(self, p, size, r=0.2, rot=(0, 0, 0), k=None, cut=False, pair=False):
        """Bloco de canto redondo."""
        half, m = np.array(size, float) / 2 - r, turn(rot)

        def make(side):
            def field(q):
                v = np.abs((q * side - p) @ m) - half
                return np.linalg.norm(np.maximum(v, 0), axis=-1) + np.minimum(v.max(axis=-1), 0) - r
            self._put(field, np.array(p) * side, float(np.linalg.norm(half) + r), k, cut)
        self._both(make, pair)

    def ring(self, p, radius, tube, rot=(0, 0, 0), k=None, cut=False, pair=False):
        """Argola deitada (o furo no eixo Y dela)."""
        m = turn(rot)

        def make(side):
            def field(q):
                v = (q * side - p) @ m
                return np.hypot(np.hypot(v[..., 0], v[..., 2]) - radius, v[..., 1]) - tube
            self._put(field, np.array(p) * side, radius + tube, k, cut)
        self._both(make, pair)

    def slice(self, p, normal, k=0.05):
        """Corta reto: some tudo o que fica do lado para onde `normal` aponta."""
        n = _unit(np.array(normal, float))
        self.items.append((lambda q: (np.array(p, float) - q) @ n, k, -1))
        for axis in range(3):  # o corte alinhado com um eixo encolhe a caixa
            if abs(n[axis]) > 0.999:
                (self.hi if n[axis] > 0 else self.lo)[axis] = p[axis]

    # ---------------------------------------------------------------- conta

    def field(self, q):
        out = None
        for field, k, way in self.items:
            d = field(q)
            out = d if out is None else _join(out, d, k) if way > 0 else -_join(-out, d, k)
        return out

    def normal(self, q, step=0.02):
        """Para onde a pele olha em cada ponto."""
        g = np.stack([self.field(q + step * e) - self.field(q - step * e) for e in np.eye(3)], axis=-1)
        return _unit(g)

    def onto(self, q, steps=4, most=0.5):
        """Leva os pontos para cima da pele, pelo caminho mais curto."""
        q = np.array(q, float)
        for _ in range(steps):
            g = np.stack([self.field(q + 0.01 * e) - self.field(q - 0.01 * e) for e in np.eye(3)], axis=-1) / 0.02
            q = q - np.clip(self.field(q)[..., None] * g / np.maximum((g * g).sum(-1, keepdims=True), 0.05), -most, most)
        return q

    def hit(self, p, way, far=12.0):
        """Onde o raio que sai de `p` na direção `way` toca a pele (None: não toca)."""
        way = _unit(np.array(way, float))
        ts = np.linspace(0, far, 600)
        d = self.field(np.array(p, float) + ts[:, None] * way)
        k = np.nonzero((d[1:] < 0) & (d[:-1] >= 0))[0]
        if len(k) == 0:
            return None
        a, b = ts[k[0]], ts[k[0] + 1]
        for _ in range(20):
            c = (a + b) / 2
            a, b = (a, c) if self.field((np.array(p, float) + c * way)[None])[0] < 0 else (c, b)
        return np.array(p, float) + b * way

    # ---------------------------------------------------------------- pele

    def skin(self, triangles, cell=0.17, mirror=True):
        """A pele com perto de `triangles` triângulos: (pontos, triângulos)."""
        lo, hi = self.lo - 2.5 * cell, self.hi + 2.5 * cell
        if mirror:
            side = max(abs(lo[2]), abs(hi[2]))  # a grade também é igual dos dois lados
            lo[2], hi[2] = -side, side
        n = np.maximum(np.round((hi - lo) / cell).astype(int), 4) + 1
        axes = [np.linspace(lo[k], hi[k], n[k]) for k in range(3)]
        grid = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1)
        points, faces = _nets(self.field(grid.reshape(-1, 3)).reshape(n), lo, np.array([a[1] - a[0] for a in axes]))
        points = self.onto(points, 2, cell)
        points, faces = _fewer(points, faces, triangles, mirror)
        return self.onto(points, 3, cell * 0.6), faces


def _nets(f, lo, cell):
    """As faces da superfície zero de uma grade: um ponto em cada cubinho cortado, um quadrado em cada aresta cortada."""
    inside = f < 0
    count = sum(inside[a:f.shape[0] - 1 + a, b:f.shape[1] - 1 + b, c:f.shape[2] - 1 + c].astype(int) for a in (0, 1) for b in (0, 1) for c in (0, 1))
    live = (count > 0) & (count < 8)
    index = np.full(live.shape, -1)
    index[live] = np.arange(int(live.sum()))
    at = np.stack(np.nonzero(live), axis=-1)
    total, hits = np.zeros(at.shape), np.zeros(len(at))
    for axis in range(3):
        one, two = (axis + 1) % 3, (axis + 2) % 3
        for u in (0, 1):
            for v in (0, 1):
                a = at.copy()
                a[:, one] += u
                a[:, two] += v
                b = a.copy()
                b[:, axis] += 1
                fa, fb = f[tuple(a.T)], f[tuple(b.T)]
                cut = (fa < 0) != (fb < 0)
                p = a[cut].astype(float)
                p[:, axis] += fa[cut] / (fa[cut] - fb[cut])
                total[cut] += p
                hits[cut] += 1
    faces = []
    for axis in range(3):
        one, two = (axis + 1) % 3, (axis + 2) % 3
        first, last = [slice(None)] * 3, [slice(None)] * 3
        first[axis], last[axis] = slice(None, -1), slice(1, None)
        e = np.argwhere(inside[tuple(first)] != inside[tuple(last)])
        e = e[(e[:, one] > 0) & (e[:, two] > 0) & (e[:, one] < f.shape[one] - 1) & (e[:, two] < f.shape[two] - 1)]
        around = []
        for u, v in ((1, 1), (0, 1), (0, 0), (1, 0)):
            q = e.copy()
            q[:, one] -= u
            q[:, two] -= v
            around.append(index[tuple(q.T)])
        quad = np.stack(around, axis=-1)
        back = ~inside[tuple(e.T)]
        quad[back] = quad[back][:, ::-1]
        faces.append(quad)
    return lo + total / hits[:, None] * cell, np.concatenate(faces)


def _fewer(points, faces, triangles, mirror):
    """Junta triângulos (o Decimate do Blender, igual dos dois lados) até sobrar perto de `triangles`."""
    mesh = bpy.data.meshes.new("clay")
    mesh.from_pydata(points.tolist(), [], faces.tolist())
    obj = bpy.data.objects.new("clay", mesh)
    bpy.context.scene.collection.objects.link(obj)
    mod = obj.modifiers.new("less", "DECIMATE")
    mod.ratio = min(1.0, triangles / (2 * len(faces)))
    mod.use_collapse_triangulate = True
    mod.use_symmetry, mod.symmetry_axis = mirror, "Z"
    done = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = np.array([tuple(v.co) for v in done.vertices]), np.array([t for p in done.polygons for t in _fan(p.vertices)])
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(mesh)
    bpy.data.meshes.remove(done)
    return out


def _fan(corners):
    return [(corners[0], corners[k], corners[k + 1]) for k in range(1, len(corners) - 1)]


def _slope(line, q):
    return np.stack([line(q + 0.01 * e) - line(q - 0.01 * e) for e in np.eye(3)], axis=-1) / 0.02


def split(clay, points, faces, line, snap=0.3):
    """Parte a pele na linha onde `line` (uma conta que recebe pontos) troca de sinal: (pontos, faces do lado de dentro, faces do lado de fora). Os
    pontos que já estão pertinho da linha andam até ela, para não sobrar triângulo fininho."""
    points, faces = np.array(points, float), np.asarray(faces)
    d = line(points)
    edges = np.unique(np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1), axis=0)
    a, b = edges.T
    over = d[a] * d[b] < 0  # só a aresta que cruza a linha manda
    part = np.abs(d[a]) / np.maximum(np.abs(d[a]) + np.abs(d[b]), EPS)
    reach = np.full(len(points), np.inf)
    np.minimum.at(reach, a[over], part[over])
    np.minimum.at(reach, b[over], 1 - part[over])
    near = np.nonzero(reach < snap)[0]
    if len(near):
        q = points[near]
        for _ in range(4):
            g, n = _slope(line, q), clay.normal(q)
            g = g - n * (g * n).sum(-1, keepdims=True)
            q = clay.onto(q - np.clip(line(q)[:, None] * g / np.maximum((g * g).sum(-1, keepdims=True), 1e-4), -0.3, 0.3), 2, 0.2)
        good = np.abs(line(q)) < 0.03
        points[near[good]] = q[good]
        d[near[good]] = 0.0
    over = d[a] * d[b] < 0
    a, b = a[over], b[over]
    lo, hi, low = np.zeros(len(a)), np.ones(len(a)), d[a] < 0
    for _ in range(16):
        mid = (lo + hi) / 2
        same = (line(points[a] + (points[b] - points[a]) * mid[:, None]) < 0) == low
        lo, hi = np.where(same, mid, lo), np.where(same, hi, mid)
    made = {(int(i), int(j)): len(points) + k for k, (i, j) in enumerate(zip(a, b))}
    if len(a):
        points = np.concatenate([points, clay.onto(points[a] + (points[b] - points[a]) * lo[:, None], 2, 0.2)])
    inside, outside = [], []

    def cross(i, j):
        return made[(min(i, j), max(i, j))]

    for t in faces.tolist():
        s = [0 if d[i] == 0 else 1 if d[i] > 0 else -1 for i in t]
        if min(s) >= 0:
            outside.append(tuple(t))
        elif max(s) <= 0:
            inside.append(tuple(t))
        elif 0 in s:
            k = s.index(0)
            a, b, e = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            m = cross(b, e)
            (inside if s[(k + 1) % 3] < 0 else outside).append((a, b, m))
            (inside if s[(k + 2) % 3] < 0 else outside).append((a, m, e))
        else:
            k = next(k for k in range(3) if s[k] != s[(k + 1) % 3] and s[k] != s[(k + 2) % 3])
            a, b, e = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
            m, n = cross(a, b), cross(a, e)
            (inside if s[k] < 0 else outside).append((a, m, n))
            (outside if s[k] < 0 else inside).extend([(m, b, e), (m, e, n)])
    return points, np.array(inside, int).reshape(-1, 3), np.array(outside, int).reshape(-1, 3)


def root(m):
    """O modelo de verdade e a matriz de um pedaço (Sub) dele, ou de um pedaço de pedaço."""
    at = lp.Matrix.Identity(4)
    while hasattr(m, "at"):
        m, at = m.m, m.at @ at
    return m, np.array(at)


def lay(m, label, color, points, faces, material="", mirror=False):
    """Põe a malha no modelo (ou no pedaço dele) como ela é: também a aberta, que o Model.add viraria do avesso. `mirror`: a do outro lado (z trocado de
    sinal)."""
    if len(faces) == 0:
        return
    m, at = root(m)
    used = np.unique(np.asarray(faces))
    index = {int(i): k for k, i in enumerate(used)}
    pts = np.asarray(points, float)[used]
    tris = [tuple(index[int(i)] for i in t) for t in faces]
    if mirror:
        pts, tris = pts * (1, 1, -1), [t[::-1] for t in tris]
    pts = pts @ at[:3, :3].T + at[:3, 3]
    mesh = bpy.data.meshes.new("tmp")
    mesh.from_pydata(pts.tolist(), [], tris)
    size = float((pts.max(0) - pts.min(0)).max())
    if m.far is not None:
        m.loose.append((size, len(tris), label, color, material, mesh))
    else:
        m.join(label, color, material, mesh)


def paint(m, clay, triangles, base, regions=(), cell=0.17, mirror=True):
    """A pele inteira no modelo: `base` = (rótulo, cor, material) e, por cima, cada região (rótulo, cor, material, conta): dentro da linha dela a
    cor é outra. As primeiras mandam nas de depois."""
    points, faces = clay.skin(triangles, cell, mirror)
    for label, color, material, line in regions:
        points, inside, faces = split(clay, points, faces, line)
        lay(m, label, color, points, inside, material)
    lay(m, base[0], base[1], points, faces, base[2])
    return points, faces


def spot(clay, p, r, way=None, out=0.06, sides=8, angle=0.0, wide=1.0, wave=0.0, seed=0, sink=0.12, edge=0.76, base=0.0, dome=2.0, skirt=True):
    """Uma pedra lisa assentada na pele, seguindo a curva: (pontos, triângulos). O tampo vai até `edge` do raio e a beirada desce para dentro da pele,
    por isso o contorno sai limpo. `p`: perto da pele, ou de onde o raio `way` sai. `wide` estica para um lado, `angle` gira, `wave` deixa o contorno
    torto (o sorteio é o `seed`), `base` levanta a pedra inteira (uma em cima da outra), `dome`: quanto o meio é mais alto que o tampo. Sem `skirt`, só o tampo (em cima de outra pedra)."""
    at = clay.hit(p, way) if way is not None else clay.onto(np.array([p], float))[0]
    if at is None:
        raise ValueError(f"a mancha de {p} não acha a pele")
    n = clay.normal(at[None])[0]
    ref = np.array((0.0, 1.0, 0.0)) if abs(n[1]) < 0.9 else np.array((1.0, 0.0, 0.0))
    u = _unit(np.cross(ref, n))
    v = np.cross(n, u)
    a0 = math.radians(angle)
    q, high = [at], [base + out * dome]
    for part, up in ((edge, base + out), (1.0, base - sink)):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            far = r * part * (1 + wave * (0.6 * math.sin(2 * a + seed * 1.7) + 0.4 * math.sin(3 * a + seed * 2.9)))
            x, y = far * math.cos(a) * wide, far * math.sin(a)
            q.append(at + u * (x * math.cos(a0) - y * math.sin(a0)) + v * (x * math.sin(a0) + y * math.cos(a0)))
            high.append(up)
    q = clay.onto(q, 3, 0.6)
    rows = q + clay.normal(q) * np.array(high)[:, None]
    tris = [(0, 1 + i, 1 + (i + 1) % sides) for i in range(sides)]
    for i in range(sides if skirt else 0):
        k, b = (i + 1) % sides, 1 + sides
        tris += [(1 + i, b + i, b + k), (1 + i, b + k, 1 + k)]
    return rows, np.array(tris)


def rosettes(m, clay, label, dark, middle, rows, pair=True, sides=9, gems=(), gem=None, **kw):
    """As rosetas da onça: a mancha escura de contorno torto e, dentro dela, o miolo de um tom mais fechado que o pelo. `gems`: as que levam uma pedra
    da cor `gem` no lugar do miolo."""
    for k, row in enumerate(rows):
        more = {"wave": 0.2, "wide": 1.15, **kw, "seed": k, **(row[2] if len(row) > 2 else {})}
        big = spot(clay, row[0], row[1], sides=sides, dome=1.0, **more)
        if k in gems:
            small, color = spot(clay, row[0], row[1] * 0.52, sides=7, **{**more, "base": 0.06, "out": 0.12, "sink": 0.03, "edge": 0.62, "wave": 0.0, "wide": 1.0}), gem
        else:
            small, color = spot(clay, row[0], row[1] * 0.56, sides=7, skirt=False, dome=1.0, **{**more, "base": 0.025, "edge": 1.0}), middle
        for side in (False, True) if pair and abs(row[0][2]) > 0.02 else (False,):
            lay(m, label, dark, *big, mirror=side)
            lay(m, label, color, *small, mirror=side)


def spots(m, clay, label, color, rows, material="", pair=True, **kw):
    """Várias manchas: cada linha é (ponto, raio) ou (ponto, raio, {o que muda})."""
    for k, row in enumerate(rows):
        more = {**kw, "seed": k, **(row[2] if len(row) > 2 else {})}
        points, faces = spot(clay, row[0], row[1], **more)
        lay(m, label, color, points, faces, material)
        if pair and abs(row[0][2]) > 0.02:
            lay(m, label, color, points, faces, material, mirror=True)
