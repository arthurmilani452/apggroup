"""Montanhas, mesas e morros do horizonte (fase 3, Task 10): os fundos de fora dos muros, vistos de longe. Desenho
animado arredondado: cada montanha é um pico grande, um ombro do lado +X e morrinhos colados, todos lisos, com valetas
que torcem subindo e o topo redondo, em faixas de cor de borda ondulada (pé escuro, meio, alto claro) e pedras saindo
das encostas. Modelos (na escala 1, 100 studs de largura em X, a silhueta que o jogador vê; pé no chão, y = 0; centro do
pé na origem, peça Pivot):
  MontanhaPedra1, 2 e 3: largura/altura 1,6 (pico alto), 2,2 e 3,0 (cumeeira baixa e comprida)
  MontanhaNeve1, 2 e 3: as mesmas, com a ponta de neve grossa (borda ondulada e duas línguas descendo)
  Mesa: largura/altura 2,0; arenito em faixas que recuam em degraus (listas finas tortas, mais escuras), paredão
        canelado em facetas, a laje do topo reto, rampa de cascalho no pé e uma torre de pedra ao lado
  Morro: largura/altura 2,6; verde e redondo, em três verdes, com moitas redondas
Sem Hitbox (ficam fora dos muros). O skyline escala a âncora por w / 100, gira a largura para cruzar a cumeeira em
blocos (o ombro do lado do ombro em blocos) e repinta as faixas pela cor de cada montanha (Color_<Rótulo>, com os
fatores de SHADES); as cores daqui são as da cordilheira azulada (ROCKS do skyline).

Cada massa é uma superfície só, P(ângulo, altura), que a malha, a neve e as pedras usam: as faixas são anéis da malha
(a borda de cada cor é uma linha da malha), a neve é a mesma superfície empurrada para fora e as pedras assentam nela.
Poucos triângulos (~1.000 por montanha): o mapa tem umas 75 delas e a soma das trocas conta no celular."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

WIDTH = 100.0  # largura (X) na escala 1: a âncora escala por w / 100
VIEW = (0.45, 0.32, -1.0)  # de frente, um pouco de lado e de cima

# cores padrão (a cordilheira azulada, ROCKS[0] do skyline); o skyline repinta cada faixa com a cor da montanha vezes o
# fator do rótulo (skyline.MOUNTAIN_SHADES, os mesmos números)
ROCK = lp.rgb(98, 108, 138)
SHADES = {"RockLow": 0.72, "Rock": 1.0, "RockHigh": 1.24, "Stone": 0.84,
          "GrassLow": 0.78, "Grass": 1.0, "GrassHigh": 1.2, "Bush": 1.05}
SNOW = lp.rgb(240, 245, 255)
GRASS = lp.rgb(84, 148, 74)
STONE_GREY = lp.rgb(132, 130, 122)
SAND = {"SandLow": lp.rgb(205, 120, 75), "Sand": lp.rgb(225, 140, 80), "SandHigh": lp.rgb(240, 165, 95)}  # pal3 do skyline
STRIPE = lp.rgb(170, 92, 62)


def shade(color, k):
    return tuple(max(0, min(255, int(round(c * k)))) for c in color)


# ---------------------------------------------------------------------------
# massa: um morro liso de pé (quase) elíptico, valetas que torcem subindo e topo redondo
# ---------------------------------------------------------------------------

class Mass:
    """Massa de pé em (x, z), raios rx (X) e rz (Z), topo `top` (fração da altura do modelo), o topo deslocado `lean`.
    Perfil y = top * (1 - r^a)^b: a > 1 deixa o topo redondo, b > 1 deita a saia no chão. ribs: fundura das valetas."""

    def __init__(self, x, z, rx, rz, top, seed, cols=20, lean=(0.0, 0.0), a=1.6, b=1.6, ribs=1.0):
        self.x, self.z, self.rx, self.rz, self.top = x, z, rx, rz, top
        self.cols, self.lean, self.a, self.b, self.ribs = cols, lean, a, b, ribs
        rng = random.Random(seed)
        self.ph = [rng.uniform(0, 2 * math.pi) for _ in range(4)]
        self.thetas = [2 * math.pi * k / cols + rng.uniform(-0.04, 0.04) for k in range(cols)]

    def radius(self, s):
        """Fração do raio do pé na altura s (0 = pé, 1 = topo)."""
        s = min(max(s, 0.0), 1.0)
        return (1 - s ** (1 / self.b)) ** (1 / self.a)

    def wobble(self, theta, s):
        p = self.ph
        return 1 + 0.06 * math.sin(2 * theta + p[0]) + 0.04 * math.sin(3 * theta + p[1]) \
            + self.ribs * (0.06 + 0.05 * s) * math.sin(5 * theta + p[2] + 2.6 * s)  # valetas que torcem subindo

    def raw(self, theta, y):
        """Ponto da encosta (antes do acerto de tamanho do modelo) no ângulo theta e na altura y (fração do modelo)."""
        s = y / self.top
        k = self.radius(s) * self.wobble(theta, s)
        lx, lz = self.lean
        return (self.x + lx * s * s + self.rx * k * math.cos(theta), y, self.z + lz * s * s - self.rz * k * math.sin(theta))


class Design:
    """As massas de uma montanha e o acerto para 100 de largura (o mesmo fator em X e Z) e a altura do alvo em Y."""

    def __init__(self, masses, height):
        self.masses = masses
        xs, zs = [], []
        for m in masses:
            for t in m.thetas:
                for j in range(13):
                    x, _, z = m.raw(t, m.top * j / 12 * 0.999)
                    xs.append(x)
                    zs.append(z)
        self.k = WIDTH / (max(xs) - min(xs))
        self.cx, self.cz = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2
        self.height = height

    def point(self, mass, theta, y):
        x, yy, z = mass.raw(theta, y)
        return Vector(((x - self.cx) * self.k, yy * self.height, (z - self.cz) * self.k))

    def peak(self, mass, lift=0.0):
        lx, lz = mass.lean
        return Vector(((mass.x + lx - self.cx) * self.k, mass.top * self.height + lift, (mass.z + lz - self.cz) * self.k))

    def normal(self, mass, theta, y):
        """Normal da encosta (para fora), pela diferença de pontos vizinhos."""
        e = 0.004 * mass.top
        dt = self.point(mass, theta + 0.01, y) - self.point(mass, theta - 0.01, y)
        dy = self.point(mass, theta, min(y + e, mass.top * 0.999)) - self.point(mass, theta, max(y - e, 0.0))
        n = dt.cross(dy).normalized()
        c = self.point(mass, theta, y)
        if n.dot(c - Vector((self.peak(mass).x, c.y, self.peak(mass).z))) < 0:
            n = -n
        return n


def shape_rings(bm, rings, pole=None):
    """Anéis fechados (o mesmo número de pontos em cada) ligados em faixa, de baixo para cima; pole fecha o topo."""
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((a[i], a[i2], b[i2], b[i]))
    if pole is not None:
        p = bm.verts.new(pole)
        top = vs[-1]
        for i in range(n):
            bm.faces.new((top[i], top[(i + 1) % n], p))


def shape_fan(bm, ring, center):
    """Tampa: leque do centro até o anel."""
    vs = [bm.verts.new(p) for p in ring]
    c = bm.verts.new(center)
    for i in range(len(vs)):
        bm.faces.new((vs[i], vs[(i + 1) % len(vs)], c))


def add_mass(m, design, mass, bands, snow=None):
    """Põe a malha da massa em faixas de cor. bands: [(rótulo, cor, borda de cima f(theta) ou None = topo, passos)], de
    baixo para cima, em fração da altura do modelo. Numa massa baixa, a faixa cuja borda de baixo passa de 88% do topo
    fica de fora e a de baixo dela vai até o topo. As bordas de cada coluna sempre sobem (a língua de neve não entra na
    faixa de baixo). snow: (cor, espessura) para a faixa "Snow" do topo: a superfície empurrada para fora (mais grossa
    na borda, mais fina no alto), começando pela borda grossa que liga a pedra embaixo à neve."""
    top = mass.top
    keep = [bands[0]]
    for prev, band in zip(bands, bands[1:]):
        if prev[2] is None or max(prev[2](t) for t in mass.thetas) > top * 0.88:
            break
        keep.append(band)
    edges = []
    for t in mass.thetas:
        e = [0.0]
        for _, _, upper, _ in keep[:-1]:
            e.append(min(max(upper(t), e[-1] + 0.03 * top), top * 0.95))
        e.append(top * 0.985)
        edges.append(e)
    for i, (label, color, _, steps) in enumerate(keep):
        cols = [[e[i] + (e[i + 1] - e[i]) * j / steps for j in range(steps + 1)] for e in edges]
        rings = [[design.point(mass, t, cols[c][j]) for c, t in enumerate(mass.thetas)] for j in range(steps + 1)]
        last = i == len(keep) - 1
        if snow is not None and last and label == "Snow":
            scolor, thick = snow
            lift = [[thick * (1 - 0.65 * j / steps) * design.normal(mass, t, cols[c][j]) for c, t in enumerate(mass.thetas)]
                    for j in range(steps + 1)]
            pushed = [[p + d for p, d in zip(ring, dl)] for ring, dl in zip(rings, lift)]
            # a borda grossa (do anel na pedra até a neve empurrada) vai na mesma malha da neve: ligada a ela, o
            # recalc_face_normals do Model.add não vira a borda para dentro
            m.add("Snow", scolor, shape_rings, None, rings=[rings[0], *pushed], pole=design.peak(mass, thick * 0.35))
        else:
            m.add(label, color, shape_rings, None, rings=rings, pole=design.peak(mass) if last else None)


def wave(base, parts):
    """Borda ondulada: base + soma de a·sen(f·theta + fase); com "drip", uma língua para baixo (a·max(0, sen)²)."""
    def f(theta):
        y = base
        for amp, freq, phase, *kind in parts:
            s = math.sin(freq * theta + phase)
            y += -amp * max(0.0, s) ** 2 if kind else amp * s
        return y
    return f


def outcrops(m, design, mass, spots, color, label="Stone", seed=0):
    """Lajes de pedra saindo da encosta: bolotas achatadas deitadas na encosta (o Y delas na normal) e meio enterradas.
    spots [(theta em graus, altura em fração do topo, raio)]."""
    rng = random.Random(seed)
    for k, (deg, s, radius) in enumerate(spots):
        t = math.radians(deg)
        y = s * mass.top
        n = design.normal(mass, t, y)
        flat = 0.45
        c = design.point(mass, t, y) - n * radius * flat * 0.15
        turn = Matrix.Rotation(rng.uniform(0, 2 * math.pi), 4, "Y")
        lay = Vector((0, 1, 0)).rotation_difference(n).to_matrix().to_4x4()
        where = Matrix.Translation(c) @ lay @ turn
        m.add(label, color, lp.shape_blob, None, radius=radius, subdivisions=1, lumps=0.14, seed=seed * 31 + k,
              scale=(rng.uniform(1.3, 1.6), flat, rng.uniform(0.9, 1.1)), where=where, floor=0.0)


# ---------------------------------------------------------------------------
# montanhas de pedra (com ou sem neve)
# ---------------------------------------------------------------------------

# as três silhuetas: massas (x, z, rx, rz, topo, semente, colunas, topo deslocado) e as pedras (massa, graus, altura, raio)
SHAPES = {
    1: dict(ratio=1.6, masses=[(-12, 0, 40, 34, 1.0, 11, 22, (8.0, -3.0)), (26, 4, 29, 26, 0.74, 12, 18, (3.0, 1.0)),
                               (-38, -5, 19, 17, 0.38, 13, 12, (0.0, 0.0)), (-2, 19, 24, 18, 0.5, 14, 12, (0.0, 2.0))],
            rocks=[(0, 250, 0.32, 6.5), (0, 35, 0.26, 5.5), (0, 150, 0.45, 5.0), (1, 290, 0.3, 5.0)]),
    2: dict(ratio=2.2, masses=[(-16, 0, 38, 32, 1.0, 21, 22, (7.0, -2.0)), (21, 2, 33, 29, 0.8, 22, 18, (3.0, 0.0)),
                               (44, -6, 17, 15, 0.42, 23, 12, (0.0, 0.0)), (-2, 18, 24, 17, 0.55, 24, 12, (0.0, 1.0))],
            rocks=[(0, 240, 0.32, 5.5), (0, 40, 0.3, 5.0), (1, 290, 0.32, 5.0), (2, 250, 0.25, 4.0)]),
    3: dict(ratio=3.0, masses=[(-20, 0, 34, 29, 1.0, 31, 20, (6.0, -1.0)), (14, 3, 31, 27, 0.86, 32, 18, (1.0, 0.0)),
                               (41, -3, 21, 19, 0.58, 33, 12, (0.0, 0.0)), (-44, 4, 16, 15, 0.44, 34, 10, (0.0, 0.0))],
            rocks=[(0, 250, 0.35, 5.0), (1, 280, 0.35, 4.5), (2, 70, 0.3, 4.0)]),
}

# faixas, em fração da altura do modelo: pé escuro até ~0,24, meio até ~0,44, alto claro; a neve começa em ~0,6 e desce
# em duas línguas. A de pedra tem os mesmos anéis (a mesma silhueta): no lugar da neve, o alto claro até o topo.
LOW_EDGE = wave(0.24, [(0.03, 3, 0.4), (0.015, 2, 1.9)])
MID_EDGE = wave(0.44, [(0.03, 2, 2.2), (0.02, 3, 0.7)])
SNOW_EDGE = wave(0.6, [(0.035, 3, 1.1), (0.09, 2, 0.3, "drip")])


def montanha(k, snowy):
    spec = SHAPES[k]
    name = f"Montanha{'Neve' if snowy else 'Pedra'}{k}"
    m = lp.Model(name, limit=lp.MOUNTAIN_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    masses = [Mass(x, z, rx, rz, top, seed, cols=cols, lean=lean) for x, z, rx, rz, top, seed, cols, lean in spec["masses"]]
    design = Design(masses, WIDTH / spec["ratio"])
    high = shade(ROCK, SHADES["RockHigh"])
    bands = [("RockLow", shade(ROCK, SHADES["RockLow"]), LOW_EDGE, 2),
             ("Rock", ROCK, MID_EDGE, 2),
             ("RockHigh", high, SNOW_EDGE, 2),
             ("Snow", SNOW, None, 2) if snowy else ("RockHigh", high, None, 2)]
    for mass in masses:
        add_mass(m, design, mass, bands, snow=(SNOW, 1.6) if snowy else None)
    stone = shade(ROCK, SHADES["Stone"])
    for i, (which, deg, s, radius) in enumerate(spec["rocks"]):
        outcrops(m, design, masses[which], [(deg, s, radius)], stone, seed=k * 10 + i)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# morro verde
# ---------------------------------------------------------------------------

def morro():
    m = lp.Model("Morro", limit=lp.MOUNTAIN_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    masses = [Mass(-10, 0, 42, 36, 1.0, 41, 20, lean=(2.0, 0.0), a=2.0, b=1.3, ribs=0.45),
              Mass(28, 3, 27, 24, 0.64, 42, 16, lean=(2.0, 0.0), a=2.0, b=1.3, ribs=0.45),
              Mass(4, 17, 25, 18, 0.55, 43, 12, a=2.0, b=1.3, ribs=0.45)]
    design = Design(masses, WIDTH / 2.6)
    bands = [("GrassLow", shade(GRASS, SHADES["GrassLow"]), wave(0.3, [(0.04, 3, 0.2), (0.02, 2, 1.0)]), 2),
             ("Grass", GRASS, wave(0.64, [(0.04, 2, 1.3), (0.025, 3, 2.0)]), 2),
             ("GrassHigh", shade(GRASS, SHADES["GrassHigh"]), None, 3)]
    for mass in masses:
        add_mass(m, design, mass, bands)
    bush = shade(GRASS, SHADES["Bush"])
    # moitas redondas (bolotas lisas, poucas: com 20 triângulos viravam pedras escuras de longe)
    for i, (which, deg, s, radius) in enumerate([(0, 240, 0.3, 6.5), (0, 300, 0.45, 5.5), (0, 60, 0.3, 6.0),
                                                 (1, 285, 0.32, 5.0)]):
        mass = masses[which]
        t, y = math.radians(deg), s * mass.top
        c = design.point(mass, t, y) + design.normal(mass, t, y) * radius * 0.35
        m.blob("Bush", bush, radius, pos=tuple(c), scale=(1.0, 0.85, 1.0), subdivisions=2, lumps=0.06, seed=50 + i)
    outcrops(m, design, masses[0], [(205, 0.1, 3.5), (330, 0.12, 3.0)], STONE_GREY, seed=7)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# mesa do deserto
# ---------------------------------------------------------------------------

def mesa_outline(cols, half_x, half_z, seed, bumps=1.0, power=3.2):
    """Contorno torto (superelipse de cantos redondos com calombos e baías) e as valetas de erosão (uma coluna sim,
    outra não, mais funda ou mais rasa: o paredão fica canelado): [(ângulo, raio, valeta)]."""
    rng = random.Random(seed)
    ph = [rng.uniform(0, 2 * math.pi) for _ in range(3)]
    out = []
    for k in range(cols):
        t = 2 * math.pi * k / cols + rng.uniform(-0.05, 0.05)
        c, s = math.cos(t), math.sin(t)
        r = 1 / (abs(c / half_x) ** power + abs(s / half_z) ** power) ** (1 / power)
        r *= 1 + bumps * (0.06 * math.sin(2 * t + ph[0]) + 0.05 * math.sin(3 * t + ph[1]) + 0.04 * math.sin(5 * t + ph[2]))
        groove = 1 - (0.09 if k % 2 else 0.0) - rng.uniform(0.0, 0.03)
        out.append((t, r, groove))
    return out


# perfil de uma mesa, de baixo para cima: (rótulo da faixa, anéis [(altura, raio, com valetas)]), em fração da altura e
# do contorno; cada faixa começa no último anel da anterior. Rampa de cascalho, paredão com uma lista escura, degrau,
# paredão do meio com outra lista e a laje do topo (mais larga que o paredão embaixo dela) de topo reto.
MESA_PROFILE = [
    ("SandLow", [(0.0, 1.0, False), (0.07, 0.9, False), (0.16, 0.83, True), (0.24, 0.8, True)]),
    ("SandLow", [(0.42, 0.79, True)]),
    ("Stripe", [(0.45, 0.788, True, 0.015)]),
    ("SandLow", [(0.55, 0.784, True), (0.56, 0.765, True), (0.563, 0.7, True)]),
    ("Sand", [(0.7, 0.695, True)]),
    ("Stripe", [(0.725, 0.693, True, 0.012)]),
    ("Sand", [(0.84, 0.688, True)]),
    ("SandHigh", [(0.842, 0.715, True), (0.97, 0.71, True), (0.995, 0.695, True), (1.0, 0.675, True)]),
]
SPIRE_PROFILE = [
    ("SandLow", [(0.0, 1.0, False), (0.14, 0.78, True)]),
    ("SandLow", [(0.5, 0.74, True)]),
    ("Stripe", [(0.53, 0.735, True, 0.015)]),
    ("Sand", [(0.86, 0.7, True)]),
    ("SandHigh", [(0.865, 0.745, True), (0.98, 0.735, True), (1.0, 0.705, True)]),
]


def butte(m, outline, cx, cz, height, profile, drift=(0.0, 0.0)):
    """Mesa pelo perfil (MESA_PROFILE): anéis do contorno empilhados, o topo reto fechado em leque. Acima do primeiro
    degrau (y > 0,56) os anéis andam `drift` (studs): o degrau fica largo de um lado e estreito do outro. Um anel com o
    4º número sobe e desce essa fração em volta (as listas ficam tortas)."""
    colors = {**SAND, "Stripe": STRIPE}

    def ring(y, k, grooved, wavy=0.0):
        dx, dz = drift if y > 0.56 else (0.0, 0.0)
        return [Vector((cx + dx + r * k * (g if grooved else 1.0) * math.cos(t), (y + wavy * math.sin(2 * t + cx)) * height,
                        cz + dz - r * k * (g if grooved else 1.0) * math.sin(t))) for t, r, g in outline]

    prev = None
    for label, rs in profile:
        rings = ([prev] if prev else []) + [ring(*r) for r in rs]
        m.add(label, colors[label], shape_rings, None, rings=rings)
        prev = rings[-1]
    center = Vector((sum(p.x for p in prev) / len(prev), prev[0].y, sum(p.z for p in prev) / len(prev)))
    m.add(profile[-1][0], colors[profile[-1][0]], shape_fan, None, ring=prev, center=center)


def mesa():
    # arestas vivas a partir de 30 graus: o paredão canelado fica em facetas de pedra (liso, parecia um barril)
    m = lp.Model("Mesa", limit=lp.MOUNTAIN_TRIS, view=VIEW, sharp=math.radians(30))
    height = WIDTH / 2.0
    butte(m, mesa_outline(20, 42, 37, 61), -9.0, 0.0, height, MESA_PROFILE, drift=(2.5, -1.5))
    # a torre de pedra ao lado: mais baixa e fina
    butte(m, mesa_outline(10, 10, 9, 64, bumps=0.5, power=2.4), 39.0, 7.0, height * 0.7, SPIRE_PROFILE)
    rng = random.Random(62)
    for i, (x, z, r) in enumerate(((-46, -8, 5.0), (-24, -30, 4.2), (16, 24, 4.6), (28, -12, 3.6), (2, 31, 3.4), (-40, 18, 4.0))):
        m.blob("SandLow", SAND["SandLow"], r, pos=(x, r * 0.25, z), rot=(0, rng.uniform(0, 360), 0), scale=(1.3, 0.75, 1.0),
               subdivisions=1, lumps=0.12, seed=70 + i, floor=0.0)
    normalize_width(m)
    m.pivot()
    return m


def normalize_width(m):
    """Acerta X e Z (o mesmo fator) para 100 de largura e o centro da planta na origem."""
    xs, zs = [], []
    for g in m.groups.values():
        for v in g["bm"].verts:
            xs.append(v.co.x)
            zs.append(v.co.z)
    k = WIDTH / (max(xs) - min(xs))
    cx, cz = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2
    for g in m.groups.values():
        for v in g["bm"].verts:
            v.co.x = (v.co.x - cx) * k
            v.co.z = (v.co.z - cz) * k


def build():
    return [montanha(1, False), montanha(2, False), montanha(3, False),
            montanha(1, True), montanha(2, True), montanha(3, True), mesa(), morro()]


if __name__ == "__main__":
    lp.run(build)
