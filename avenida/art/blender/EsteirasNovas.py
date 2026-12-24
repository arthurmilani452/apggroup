"""
EsteirasNovas: as esteiras refeitas com muito mais acabamento (mesmas ideias do Esteiras.py, uma de cada jeito). Os nomes são novos
(EsteiraNova1, EsteiraNova2...): as Esteira<n> que já estão no jogo não mudam; o TreadmillLook usa a nova quando ela foi enviada ao grupo e a
antiga enquanto não foi.
A esteira fica num palco virado para a praça: a frente enfeitada é o lado -X (a cara de cada uma), os dois lados também aparecem, e quem corre
(olhando para -X) vê o painel, a lona e a parte de cima. A lona, a beirada dela (as luzes do nível) e a placa da tela ficam no lugar de sempre.
Tudo cabe num círculo de 9,5 studs em volta de x = -2,5.
Aqui ficam os níveis 1 a 5 e as formas que todas usam; do 6 para cima, no EsteirasNovas2.py.
As peças que se mexem têm rótulo próprio, e o ponto e o eixo delas saem no models.json (spin_axes), os mesmos de Config.FX.Treadmill.Movers.

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py EsteirasNovas"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, GOLD, GOLD_DARK, INK, METAL, NEON, RED, WHITE, rbox  # noqa: E402
from Esteiras import FACE, GLASS, Esteira, crystal, gem, soft, star  # noqa: E402,F401

import bases  # noqa: E402

c = lp.rgb
WOOD, FABRIC, SLATE = dict(material="Wood"), dict(material="Fabric"), dict(material="Slate")
VIEW = (-1.25, 0.7, 0.95)
DRAWN = 9400  # como desenhada; o que vale para o jogo é o que sobra depois da limpeza (hidden e simplify): até bases.ESTEIRA_TRIS
KEEP = {"Olho", "Pupila", "Boca", "Dente", "Lona", "Corpo", "Cabeca"}


class Sub(lp.Model):
    """Um pedaço do modelo desenhado em volta da própria origem e posto no lugar de uma vez (e, com `label`, todo com o rótulo da peça que se
    mexe). Tem os mesmos atalhos do Model."""

    def __init__(self, m, pos=(0, 0, 0), rot=(0, 0, 0), label=None, scale=None):
        self.m, self.at, self.label = m, lp.place(pos, rot, scale), label

    def add(self, label, color, builder, matrix=None, material="", **kw):
        self.m.add(self.label or label, color, builder, self.at if matrix is None else self.at @ matrix, material, **kw)


class Nova(Esteira):
    def __init__(self, n, frame, lona, rolo, movers=None, keep=(), **kw):
        super().__init__(n, frame, lona, rolo, **kw)
        m = self.m
        m.name, m.view, m.limit = f"EsteiraNova{n}", VIEW, DRAWN
        m.keep = set(KEEP) | set(keep)
        for label, (point, axis) in (movers or {}).items():
            m.spin(label, point, axis)


def capsule_between(m, label, color, a, b, r, r2=None, segments=6, rings=2, **mat):
    """Cápsula de um ponto ao outro (braço, dedo, cano reto)."""
    m.tube(label, color, [a, b], r, segments=segments, cap_rings=rings, **mat) if r2 is None else _taper(m, label, color, a, b, r, r2, segments, rings, mat)


def _taper(m, label, color, a, b, r, r2, segments, rings, mat):
    d = [q - p for p, q in zip(a, b)]
    n = math.sqrt(sum(v * v for v in d)) or 1.0
    yaw, pitch = math.degrees(math.atan2(d[0], d[2])), math.degrees(math.acos(max(-1, min(1, d[1] / n))))
    m.capsule(label, color, n, r, pos=tuple((p + q) / 2 for p, q in zip(a, b)), rot=(pitch, yaw, 0), radius2=r2, segments=segments, rings=rings, **mat)


def curve(points, radii=None, n=3):
    """A mesma linha, macia: a curva que passa por todos os pontos, com `n` pedaços entre um e outro (e os raios juntos)."""
    out, rs = [], []
    for i in range(len(points) - 1):
        a, b, p, q = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * w + (x - v) * t + (2 * v - 5 * w + 4 * x - y) * t * t + (3 * w - v - 3 * x + y) * t ** 3) for v, w, x, y in zip(a, b, p, q)))
            if radii:
                rs.append(radii[i] + (radii[i + 1] - radii[i]) * t)
    return (out + [tuple(points[-1])], rs + [radii[-1]]) if radii else out + [tuple(points[-1])]


def shape_nail(bm, r, out):
    """A cabeça do prego: um tronco baixinho de 5 lados, sem o fundo (13 triângulos), virado para +Y."""
    low = [bm.verts.new((r * math.cos(a), 0.0, r * math.sin(a))) for a in [2 * math.pi * k / 5 for k in range(5)]]
    top = [bm.verts.new((v.co.x * 0.62, out, v.co.z * 0.62)) for v in low]
    for k in range(5):
        bm.faces.new((low[k], top[k], top[(k + 1) % 5], low[(k + 1) % 5]))
    bm.faces.new(top[::-1])


def nail(m, pos, axis="Y", r=0.15, color=c(66, 70, 88)):
    m.add("Prego", color, shape_nail, lp.place(pos, {"Y": (0, 0, 0), "X": (0, 0, -90), "-X": (0, 0, 90), "Z": (90, 0, 0), "-Z": (-90, 0, 0)}[axis]), "Metal", r=r, out=0.09)


def board(m, color, size, pos, rot=(0, 0, 0), grain=c(120, 74, 42), nails=True, face="x", lines=1, bevel=0.07, seed=0):
    """Uma tábua com veio e prego. `face` é o eixo para onde fica o lado bonito (o sinal em `nails` quando é o lado de menos); o comprimento é o
    maior dos outros dois lados."""
    s = Sub(m, pos, rot)
    rbox(s, "Tabua", color, size, (0, 0, 0), bevel=bevel, material="Wood")
    sign = -1 if face.startswith("-") else 1
    k = "xyz".index(face[-1])
    long, short = sorted((q for q in range(3) if q != k), key=lambda q: -size[q])
    rnd = lp.random.Random(seed * 31 + 7)

    def at(u, v, out=0.0):
        p = [0.0, 0.0, 0.0]
        p[k], p[long], p[short] = sign * (size[k] / 2 + out), u, v
        return tuple(p)

    for q in range(lines):
        n = size[long] * rnd.uniform(0.22, 0.42)
        dims = [0.0, 0.0, 0.0]
        dims[k], dims[long], dims[short] = 0.04, n, 0.08
        rbox(s, "Veio", grain, dims, at(rnd.uniform(-0.24, 0.24) * size[long], size[short] * (0.5 * (q + 0.5) / lines * 2 - 0.5) * 0.72, 0.005), material="Wood")
    if nails:
        for u in (-1, 1):
            nail(s, at(u * (size[long] / 2 - 0.24), 0.0, -0.01), axis=("-" if sign < 0 else "") + "XYZ"[k])


def tape(m, size, pos, turn=0.0, axis="X", color=c(206, 212, 226), label="Fita"):
    """Um pedaço de fita isolante prateada, de ponta rasgada, deitado numa parede que olha para o eixo pedido."""
    w, h = size[0] / 2, size[1] / 2
    line = [(-w, -h), (-w * 0.94, -h * 0.34), (-w * 1.05, h * 0.2), (-w * 0.95, h), (w * 0.95, h), (w * 1.05, h * 0.3), (w * 0.93, -h * 0.2), (w, -h)][::-1]
    m.prism(label, color, line, size[2], pos=pos, rot={"X": (turn, 0, 0), "Y": (0, turn, 0), "Z": (0, 0, turn)}[axis], plane={"X": "ZY", "Y": "XZ", "Z": "XY"}[axis])


def tyre(m, pos, r, tube, rot=(0, 0, 0), color=INK, knobs=8, segments=13):
    """Pneu com os gomos da borracha."""
    s = Sub(m, pos, rot)
    s.torus("Pneu", color, r, tube, scale=(1, 1.15, 1), segments=segments, tube_segments=6)
    for k in range(knobs):
        a = 2 * math.pi * k / knobs
        rbox(s, "Gomo", color, (0.2, tube * 1.5, 0.3), ((r + tube) * math.cos(a), 0, (r + tube) * math.sin(a)), rot=(0, -math.degrees(a), 22 if k % 2 else -22))


def wool(m, label, color, r, pos, seed=1):
    """Um chumaço de bombril: a bola fofa com os gomos em volta."""
    s = Sub(m, pos, (20 * seed, 35 * seed, 0))
    s.blob(label, color, r * 0.86, subdivisions=2, lumps=0.06, seed=seed)
    for k in range(4):
        a = 2 * math.pi * k / 4
        s.sphere(label, color, r * 0.56, pos=(0.6 * r * math.cos(a), r * (0.42 if k % 2 else -0.36), 0.6 * r * math.sin(a)), segments=6, rings=3)


# ------------------------------------------------------------------------------------------------------------------------------------------- 1


def velha():
    """A gambiarra: o monstrinho de TV de tubo em cima do caixote e do engradado, dando tchau com a luva de borracha, com o ventilador remendado no
    outro braço e a roda de bicicleta puxando a lona."""
    wood, light, old, dark = c(196, 126, 68), c(240, 182, 108), c(150, 94, 54), c(74, 46, 34)
    teal, cream, glassy, silver = c(38, 178, 172), c(255, 232, 190), c(28, 62, 84), c(208, 214, 226)
    red, yellow, blue, green, gray = c(238, 62, 50), c(255, 206, 52), c(48, 132, 230), c(64, 186, 92), c(188, 194, 210)
    y = 5.8
    wheel, fan, hand = (-1.7, 1.85, -3.7), (-5.0, 5.75, 4.75), (-6.9, 5.4, -3.6)
    e = Nova(1, dark, c(74, 70, 78), old, mat=c(176, 84, 66), keep=("TV", "Frente", "Vidro"), movers={
        "Helice": (fan, (1, 0, 0)), "Roda": (wheel, (0, 0, 1)), "Luva": (hand, (1, 0, 0)), "Antena": ((-6.7, 8.2, -0.2), (1, 0, 0)), "Chuvisco": ((-9.0, y, -0.75), (1, 0, 0))})
    m = e.m

    # o tapete de retalho, de listras
    for x, color in ((5.85, cream), (-4.35, yellow), (-3.75, teal)):
        rbox(m, "Listra", color, (0.42, 0.05, 2 * e.half + 3.3), (x, 0.03, 0), material="Fabric")

    # o caixote de ripas (embaixo da TV)
    rbox(m, "Dentro", dark, (3.0, 2.2, 3.7), (-6.95, 1.2, -1.45))
    for k in range(4):
        h = 0.34 + 0.61 * k
        board(m, (wood, light, wood, old)[k], (0.24, 0.5, 4.1), (-8.55, h, -1.45), rot=(3, 0, 0) if k == 2 else (0, 0, 0), face="-x", seed=k)
        board(m, (light, wood, old, wood)[k], (3.3, 0.5, 0.24), (-6.95, h, -3.5), rot=(0, 0, -3) if k == 1 else (0, 0, 0), face="-z", nails=k % 2 == 0, seed=k + 9)
    for k in (1, 2, 3):
        rbox(m, "Tabua", (light, wood, light)[k - 1], (0.2, 0.48, 3.9), (-5.38, 0.34 + 0.61 * k, -1.45), material="Wood")
    for x, z in ((-8.45, -3.42), (-5.4, -3.42), (-8.45, 0.5)):
        rbox(m, "Quina", old, (0.44, 2.5, 0.44), (x, 1.25, z), material="Wood")

    # o engradado de garrafa, vermelho, com as garrafas aparecendo
    for h in (0.32, 2.2):
        soft(m, "Engradado", red, (3.1, 0.5, 2.7), (-7.05, h, 2.15), 0.3, plane="XZ", bevel=0.1, segments=1, steps=2)
    for x, z in ((-8.45, 0.95), (-8.45, 2.15), (-8.45, 3.35), (-7.05, 3.35), (-5.65, 3.35)):
        rbox(m, "Engradado", red, (0.34, 1.7, 0.34), (x, 1.25, z))
    for x, z, color in ((-7.95, 1.52, green), (-7.95, 2.75, c(196, 120, 40))):
        m.lathe("Garrafa", color, [(0.42, 0.5), (0.42, 1.35), (0.16, 1.85), (0.16, 2.0)], pos=(x, 0, z), segments=8)
        m.cylinder("Rotulo", cream, 0.42, 0.45, pos=(x, 1.02, z), segments=8)

    # a tábua, os livros e o tijolo que nivelam a TV
    board(m, light, (3.9, 0.3, 8.2), (-6.95, 2.62, 0), face="-x", nails=False, seed=21)
    for x, z in ((-8.5, -3.7), (-8.5, 0.6), (-8.5, 3.7)):
        nail(m, (x, 2.76, z), r=0.19)
    for k, (color, w, turn) in enumerate(((blue, 1.7, 6), (yellow, 1.5, -5))):
        rbox(m, "Livro", color, (2.5, 0.25, w), (-7.3, 2.9 + 0.25 * k, 2.3), rot=(0, turn, 0))
        rbox(m, "Folha", cream, (2.52, 0.14, w - 0.16), (-7.36, 2.9 + 0.25 * k, 2.36), rot=(0, turn, 0))
    rbox(m, "Tijolo", c(222, 104, 62), (1.5, 0.5, 1.6), (-7.75, 3.03, -2.4), rot=(0, 8, 0), bevel=0.06)
    for q in (-0.42, 0.0, 0.42):
        m.cylinder("Furo", dark, 0.05, 0.14, pos=(-8.53, 3.03, -2.5 + q), axis="X", segments=6)

    # a TV de tubo: o móvel de madeira, a frente de plástico, o vidro barrigudo
    soft(m, "TV", wood, (3.5, 5.0, 7.3), (-6.85, y, 0), 1.0, plane="ZY", bevel=0.45, material="Wood")
    soft(m, "Frente", teal, (0.7, 4.7, 7.0), (-8.55, y, 0), 0.95, plane="ZY", bevel=0.3)
    soft(m, "Aro", cream, (0.5, 4.2, 5.2), (-8.78, y, -0.72), 1.3, plane="ZY", bevel=0.24)
    gx, gz, gh, gw = -8.72, -0.72, 1.9, 2.4
    m.sphere("Vidro", glassy, 1.0, pos=(gx, y, gz), scale=(0.72, gh, gw), segments=16, rings=8)

    def onto(v, u, out=0.0):  # um ponto em cima do vidro: v = altura, u = para o lado, medidos do meio da tela
        q = max(0.0, 1 - (v / gh) ** 2 - (u / gw) ** 2)
        return (gx - 0.72 * math.sqrt(q) - out, y + v, gz + u)

    # a cara: olhos, sobrancelhas, bochechas, sorriso banguela
    for u, size in ((-0.9, 0.74), (0.86, 0.68)):
        m.sphere("Olho", WHITE, size, pos=onto(0.42, u, -0.03), scale=(0.34, 1.08, 1), segments=12, rings=7)
        m.sphere("Pupila", INK, size * 0.56, pos=onto(0.36, u + (0.13 if u < 0 else -0.11), 0.19), scale=(0.3, 1.1, 1), segments=10, rings=6)
        m.sphere("Brilho", WHITE, size * 0.2, pos=onto(0.62, u - 0.02, 0.35), scale=(0.5, 1, 1), segments=6, rings=4)
        m.sphere("Bochecha", c(255, 120, 130), 0.3, pos=onto(-0.52, u * 1.72, -0.04), scale=(0.3, 0.62, 1), segments=8, rings=4)
    capsule_between(m, "Sobrancelha", INK, onto(1.3, -1.5, 0.16), onto(1.46, -0.42, 0.14), 0.14)
    capsule_between(m, "Sobrancelha", INK, onto(1.66, 0.42, 0.14), onto(1.24, 1.42, 0.2), 0.14)
    smile = [(1.3 * math.cos(math.pi * (1 + q / 8)), 0.95 * math.sin(math.pi * (1 + q / 8))) for q in range(9)]
    m.prism("Boca", c(92, 20, 40), smile, 0.2, pos=(-9.28, y - 0.46, gz - 0.02), rot=(0, 90, 0), plane="XY", bevel=0.03)
    m.sphere("Lingua", c(255, 96, 110), 0.46, pos=(-9.36, y - 1.14, gz + 0.1), scale=(0.24, 0.5, 1.1), segments=8, rings=5)
    for u, w in ((-0.72, 0.46), (-0.2, 0.44), (0.82, 0.4)):
        rbox(m, "Dente", cream, (0.14, 0.36, w), (-9.39, y - 0.62, gz + u))
    # o chuvisco: risquinhos que tremem no vidro
    rnd = lp.random.Random(5)
    spots = []
    while len(spots) < 10:
        v, u = rnd.uniform(-1.6, 1.7), rnd.uniform(-2.1, 2.1)
        inside = (v / gh) ** 2 + (u / gw) ** 2 < 0.7
        busy = (abs(v - 0.55) < 0.95 and 0.2 < abs(u) < 1.62) or (-1.45 < v < -0.36 and abs(u) < 1.35)
        if inside and not busy and all(abs(v - a) + abs(u - b) > 0.4 for a, b in spots):
            spots.append((v, u))
    for v, u in spots:
        rbox(m, "Chuvisco", c(150, 226, 240), (0.06, 0.09, rnd.uniform(0.2, 0.42)), onto(v, u, 0.02), material="Neon")
    # os botões, a caixa de som e a luzinha
    soft(m, "Painel", dark, (0.3, 3.9, 1.36), (-8.86, y, 2.66), 0.4, plane="ZY", bevel=0.1, segments=1, steps=2)
    for v, r, color, turn in ((1.1, 0.52, yellow, 35), (-0.08, 0.42, red, -50)):
        m.cylinder("Botao", silver, 0.2, r + 0.1, pos=(-9.04, y + v, 2.66), axis="X", segments=12, **METAL)
        m.cylinder("Botao", color, 0.42, r, pos=(-9.22, y + v, 2.66), axis="X", segments=10, bevel=0.07)
        rbox(m, "Risco", INK, (0.08, r * 1.3, 0.14), (-9.45, y + v, 2.66), rot=(turn, 0, 0))
    for k in range(4):
        rbox(m, "Grade", silver, (0.12, 0.14, 0.94), (-9.05, y - 0.86 - 0.27 * k, 2.66), material="Metal")
    m.sphere("PiscaA", c(255, 60, 50), 0.16, pos=(-9.02, y + 1.72, 2.95), segments=6, rings=4, **NEON)
    # o remendo: fita no canto de baixo, curativo na testa
    for turn in (38, -40):
        tape(m, (1.5, 0.44, 0.08), (-9.05, y - 1.52, -2.62), turn=turn)
        m.prism("Curativo", c(255, 190, 140), lp.rounded_outline([(-0.66, -0.21), (0.66, -0.21), (0.66, 0.21), (-0.66, 0.21)], 0.2, 2), 0.14, pos=(-9.0, y + 1.86, 1.62), rot=(turn - 6, 0, 0), plane="ZY")

    # a antena torta com bombril na ponta
    m.dome("Copo", c(60, 62, 78), 0.72, 0.6, pos=(-6.7, 8.15, -0.2), segments=10)
    for k, pts in enumerate(([(-6.7, 8.5, -0.35), (-6.8, 9.5, -1.2), (-6.9, 10.5, -2.0)], [(-6.7, 8.5, -0.05), (-6.6, 9.35, 0.75), (-6.5, 9.7, 1.6), (-6.5, 10.45, 1.95)])):
        m.tube("Antena", silver, pts, 0.1, segments=5, cap_rings=1, **METAL)
        m.sphere("Antena", INK, 0.19, pos=pts[1], segments=6, rings=4)
        wool(m, "Antena", c(150, 160, 184), 0.52, pts[-1], seed=k + 1)
    # o braço do tchau: o cabo de vassoura e a luva de borracha amarela
    g = Sub(m, hand, (24, 0, 0), label="Luva")
    capsule_between(g, "Luva", light, (0, 0, 0), (0, 0.25, -1.9), 0.2, segments=6, rings=1, **WOOD)
    g.cylinder("Luva", yellow, 0.7, 0.46, pos=(0, 0.42, -2.05), rot=(-52, 0, 0), radius2=0.34, segments=10)
    soft(g, "Luva", yellow, (0.62, 1.2, 1.22), (0, 1.2, -2.5), 0.42, rot=(12, 0, 0), plane="ZY", bevel=0.24, steps=2)
    for a, b in (((0, 1.5, -2.28), (0, 2.45, -2.0)), ((0, 1.5, -2.58), (0, 2.62, -2.52)), ((0, 1.5, -2.86), (0, 2.42, -3.02)), ((0, 1.2, -2.1), (0, 1.6, -1.45))):
        capsule_between(g, "Luva", yellow, a, b, 0.2, segments=6)

    # o ventilador remendado, no outro lado, soprando em quem corre
    f = Sub(m, fan)
    for x in (-0.42, 0.42):
        f.torus("Grade", silver, 1.62, 0.1, pos=(x, 0, 0), rot=(0, 0, 90), segments=14, tube_segments=3, **METAL)
        for k in range(3):
            a = math.pi * (k + 0.5) / 3
            f.tube("Grade", silver, [(x * 1.1, 1.6 * math.sin(a), 1.6 * math.cos(a)), (x * 1.1, -1.6 * math.sin(a), -1.6 * math.cos(a))], 0.05, segments=3, cap_rings=1, **METAL)
    for k in range(3):
        a = math.pi * (0.5 + 2 * k / 3)
        rbox(f, "Grade", silver, (0.84, 0.16, 0.16), (0, 1.62 * math.sin(a), 1.62 * math.cos(a)), material="Metal")
    f.cylinder("Miolo", red, 0.3, 0.42, pos=(-0.55, 0, 0), axis="X", segments=10)
    f.cylinder("Miolo", red, 0.16, 0.34, pos=(0.52, 0, 0), axis="X", segments=10)
    f.capsule("Motor", teal, 0.55, 0.46, pos=(-0.95, 0, 0), rot=(0, 0, 90), segments=9, rings=2)
    blade = [(0.2, 0.16), (0.52, 0.62), (0.56, 1.1), (0.34, 1.42), (-0.06, 1.44), (-0.3, 1.1), (-0.24, 0.5), (-0.12, 0.16)]
    for k, color in enumerate((blue, blue, c(222, 168, 104))):
        b = Sub(f, (0, 0, 0), (120 * k, 0, 0), label="Helice")
        b.prism("Helice", color, blade, 0.12, rot=(0, 24, 0), plane="ZY")
        if k == 2:
            rbox(b, "Helice", c(236, 240, 248), (0.2, 0.24, 0.9), (0.04, 0.72, 0.14), rot=(0, 24, 0))
    f.sphere("Helice", INK, 0.32, scale=(1.3, 1, 1), segments=8, rings=5)
    capsule_between(m, "Haste", silver, (-5.9, 5.6, 4.75), (-5.75, 2.2, 4.75), 0.17, segments=6, rings=1, **METAL)
    for h in (4.2, 4.6):
        m.cylinder("Fita", gray, 0.3, 0.28, pos=(-5.85, h, 4.75), rot=(8, 0, 6), segments=7)
    # os pneus com o ventilador em cima
    for k, (x, z, r) in enumerate(((-5.75, 4.75, 1.02), (-5.6, 4.85, 0.98))):
        tyre(m, (x, 0.5 + 0.98 * k, z), r, 0.48, color=(INK, c(58, 60, 74))[k])
    m.cylinder("Tampa", yellow, 0.3, 0.95, pos=(-5.75, 2.05, 4.75), segments=12, bevel=0.08)

    # a roda de bicicleta que puxa a lona
    w = Sub(m, wheel, label="Roda")
    w.torus("Roda", INK, 1.42, 0.21, rot=(90, 0, 0), segments=20, tube_segments=5)
    w.torus("Roda", silver, 1.2, 0.1, rot=(90, 0, 0), segments=20, tube_segments=3, **METAL)
    for k in range(4):
        a = math.pi * k / 4
        w.tube("Roda", silver, [(1.2 * math.cos(a), 1.2 * math.sin(a), 0), (-1.2 * math.cos(a), -1.2 * math.sin(a), 0)], 0.05, segments=3, cap_rings=1, **METAL)
    w.cylinder("Roda", red, 0.5, 0.26, axis="Z", segments=8)
    rbox(w, "Roda", yellow, (0.5, 0.36, 0.1), (0.72, 0.3, 0), rot=(0, 0, 23))  # a figurinha presa no raio
    for s in (-0.34, 0.34):
        m.tube("Garfo", blue, [(wheel[0], wheel[1], wheel[2] + s), (wheel[0] - 1.9, 0.75, wheel[2] + s * 0.7)], 0.13, segments=5, cap_rings=1)
        m.tube("Garfo", blue, [(wheel[0], wheel[1], wheel[2] + s), (wheel[0] + 1.5, 2.9, wheel[2] + s * 0.4)], 0.13, segments=5, cap_rings=1)
    m.capsule("Selim", c(110, 62, 44), 0.8, 0.3, pos=(wheel[0] + 1.55, 3.12, wheel[2]), rot=(0, 0, 82), radius2=0.42, scale=(1, 1, 0.8), segments=9, rings=2)
    # o motor de máquina de lavar que faz ela girar, num toco de madeira
    rbox(m, "Toco", old, (1.7, 0.6, 1.3), (1.3, 0.34, -3.75), bevel=0.1, material="Wood")
    m.cylinder("Motor", cream, 1.5, 0.62, pos=(1.3, 1.2, -3.8), axis="Z", segments=11, bevel=0.12)
    for z in (-4.15, -3.45):
        m.cylinder("Aleta", c(196, 180, 150), 0.2, 0.7, pos=(1.3, 1.2, z), axis="Z", segments=12)
    m.cylinder("Polia", INK, 0.2, 0.3, pos=(1.3, 1.2, -4.66), axis="Z", segments=8)
    for a, b in (((1.3, 1.5, -4.62), (wheel[0], 2.12, -4.05)), ((1.3, 0.9, -4.62), (wheel[0], 1.58, -4.05))):
        m.tube("Correia", c(70, 72, 88), [a, b], 0.07, segments=4, cap_rings=1)

    # as beiradas da lona: tábuas de tamanhos diferentes, uma remendada com fita
    for s in (-1, 1):
        face = "z" if s > 0 else "-z"
        board(m, light, (4.7, 0.74, 0.42), (-2.1, 0.5, s * 2.86), rot=(0, 0, 1.2 * s), face=face, seed=30 + s)
        board(m, wood, (4.9, 0.62, 0.5), (2.55, 0.46, s * 2.9), rot=(0, 0, -1.6 * s), face=face, seed=40 + s)
        tape(m, (0.62, 0.92, 0.1), (0.22, 0.5, s * 3.14), turn=6 * s, axis="Z")
        # o corrimão de cabo de vassoura, com a espuma enrolada
        capsule_between(m, "Cabo", light, (-5.3, 4.15, s * 2.95), (1.6, 2.95, s * 3.0), 0.18, segments=6, rings=1, **WOOD)
        capsule_between(m, "Cabo", light, (1.35, 3.0, s * 3.0), (1.7, 0.5, s * 2.98), 0.18, segments=6, rings=1, **WOOD)
        capsule_between(m, "Espuma", red if s < 0 else blue, (-2.6, 3.68, s * 2.97), (-0.5, 3.32, s * 2.99), 0.3, segments=8)
        for x in (-2.9, -0.2):
            m.cylinder("Fita", gray, 0.34, 0.27, pos=(x, 3.73 - 0.174 * (x + 2.9), s * 2.97), rot=(0, 0, 80), segments=7)
        m.cylinder("Fita", gray, 0.5, 0.26, pos=(1.5, 2.72, s * 3.0), rot=(0, 0, 8), segments=7)
        # a gambiarra de luzinhas pendurada no corrimão
        pts = [(-5.0 + 1.04 * k, 4.05 - 0.18 * k - 0.34 * math.sin(math.pi * k / 2) ** 2, s * 3.22) for k in range(7)]
        m.tube("Fio", c(44, 110, 70), pts, 0.05, segments=3, cap_rings=1)
        for k, p in enumerate(pts[:-1]):
            m.sphere("PiscaA" if k % 2 else "PiscaB", (c(255, 214, 60), c(255, 84, 60))[k % 2], 0.19, pos=(p[0], p[1] - 0.22, p[2]), scale=(0.9, 1.3, 0.9), segments=6, rings=3, **NEON)

    # a régua de tomada com a extensão enrolada, o balde com o rodo e o chinelo pregado
    soft(m, "Regua", cream, (2.5, 0.36, 0.86), (0.7, 0.24, 4.35), 0.2, plane="XZ", bevel=0.08, segments=1, steps=2)
    for k, color in enumerate((INK, red, INK)):
        rbox(m, "Tomada", color, (0.46, 0.42, 0.46), (-0.05 + 0.72 * k, 0.6, 4.35))
    m.sphere("PiscaB", c(255, 120, 40), 0.13, pos=(1.72, 0.46, 4.35), segments=6, rings=3, **NEON)
    for k in range(2):
        m.torus("Extensao", c(255, 132, 34), 0.74 - 0.08 * k, 0.13, pos=(-1.9 + 0.05 * k, 0.16 + 0.22 * k, 4.5), segments=10, tube_segments=3)
    m.tube("Extensao", c(255, 132, 34), [(-1.2, 0.3, 4.4), (-0.75, 0.14, 4.1), (-0.5, 0.24, 4.35)], 0.11, segments=4, cap_rings=1)
    m.tube("Extensao", c(255, 132, 34), [(-2.4, 0.5, 4.2), (-3.0, 0.2, 4.0), (-4.2, 1.2, 3.7), (-5.2, 2.6, 3.72)], 0.11, segments=4, cap_rings=1)
    m.lathe("Balde", blue, [(0.66, 0.05), (0.92, 1.3), (1.04, 1.38), (0.82, 1.42), (0.74, 0.9)], pos=(3.7, 0, 4.2), segments=14)
    m.cylinder("Agua", c(150, 220, 255), 0.06, 0.78, pos=(3.7, 1.04, 4.2), segments=10)
    m.tube("Alca", silver, [(3.7 + 0.98 * math.cos(a), 1.36 + 0.95 * math.sin(a), 4.2 + 0.4 * math.sin(a)) for a in [math.pi * k / 6 for k in range(7)]], 0.06, segments=3, cap_rings=1, **METAL)
    capsule_between(m, "Rodo", light, (3.5, 0.9, 4.1), (4.05, 3.5, 4.75), 0.13, segments=5, rings=1, **WOOD)
    rbox(m, "Rodo", red, (1.7, 0.36, 0.5), (4.08, 3.62, 4.78), rot=(14, 0, -12), bevel=0.08)
    rbox(m, "Rodo", INK, (1.6, 0.34, 0.16), (4.14, 3.92, 4.85), rot=(14, 0, -12))
    k = Sub(m, (3.4, 0.86, -3.24), (90, 0, 16))
    foot = [(math.cos(a) * (1.0 + 0.24 * math.sin(a)), math.sin(a)) for a in [2 * math.pi * q / 12 for q in range(12)]]
    k.prism("Chinelo", c(255, 246, 236), [(0.36 * u, 0.84 * v) for u, v in foot], 0.2, plane="XZ")
    k.prism("Sola", c(40, 160, 220), [(0.4 * u, 0.88 * v) for u, v in foot], 0.12, pos=(0, -0.13, 0), plane="XZ")
    for s in (-1, 1):
        k.tube("Tira", c(40, 160, 220), [(s * 0.32, 0.08, 0.1), (s * 0.22, 0.3, -0.12), (0, 0.16, -0.46)], 0.08, segments=4, cap_rings=1)
    nail(k, (0, 0.1, 0.5), r=0.14)

    # as costas da TV, de quem corre: a tampa com as frestas, a moldura de quadro e a tela
    soft(m, "Tampa", c(60, 56, 74), (0.5, 4.3, 6.5), (-5.2, y, 0), 0.7, plane="ZY", bevel=0.2, segments=1, steps=2)
    soft(m, "Moldura", yellow, (0.42, 2.92, 5.42), (FACE - 0.31, y, 0), 0.6, plane="ZY", bevel=0.16, segments=1)
    soft(m, "Tela", c(26, 30, 40), (0.4, 2.4, 4.9), (FACE - 0.2, y, 0), 0.4, plane="ZY", bevel=0.06, segments=1, steps=2)
    for k in range(3):
        rbox(m, "Fresta", INK, (0.1, 0.16, 1.5), (-4.93, y - 1.8, -1.8 + 1.8 * k))
    for s in (-1, 1):
        tape(m, (1.2, 0.42, 0.08), (-4.78, y + 1.36, s * 2.62), turn=42 * s)
    rbox(m, "Recado", c(140, 230, 255), (0.06, 0.8, 0.8), (-4.92, y + 1.78, 1.0), rot=(-8, 0, 0))
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 2


def shoe(m, pos, body, sole=WHITE, trim=RED, turn=0.0, k=1.0):
    """Um tênis fofo, com o bico para -X."""
    s = Sub(m, pos, (0, turn, 0), scale=(k, k, k))
    soft(s, "Sola", sole, (2.1, 0.34, 1.06), (-0.3, 0.17, 0), 0.5, plane="XZ", bevel=0.1, segments=1, steps=3)
    soft(s, "Tenis", body, (1.9, 0.72, 0.94), (-0.26, 0.6, 0), 0.42, plane="XZ", bevel=0.3, segments=2, steps=2)
    s.sphere("Tenis", sole, 0.44, pos=(-1.0, 0.5, 0), scale=(0.8, 0.72, 1.02), segments=8, rings=5)
    s.cylinder("Tenis", body, 0.6, 0.42, pos=(0.3, 0.98, 0), segments=9)
    for k2 in range(2):
        rbox(s, "Cadarco", sole, (0.12, 0.12, 0.74), (-0.42 + 0.3 * k2, 0.93 + 0.05 * k2, 0), rot=(0, 0, 14))
    for z in (-0.49, 0.49):
        rbox(s, "Risca", trim, (0.62, 0.16, 0.06), (-0.12, 0.6, z), rot=(0, 0, 24))


def shape_disc(bm, r, segments):
    """Um disco sem espessura, olhando para +Y (só a face da frente)."""
    bm.faces.new([bm.verts.new((r * math.cos(a), 0.0, r * math.sin(a))) for a in [2 * math.pi * k / segments for k in range(segments)]][::-1])


def shape_tile(bm, w, h):
    """Um espelhinho do globo: o quadradinho virado para +X."""
    bm.faces.new([bm.verts.new((0.0, v, u)) for u, v in ((-w / 2, -h / 2), (-w / 2, h / 2), (w / 2, h / 2), (w / 2, -h / 2))])


TOWARD = {"Y": (0, 0, 0), "X": (0, 0, -90), "-X": (0, 0, 90), "Z": (90, 0, 0), "-Z": (-90, 0, 0)}


def disc(m, label, color, r, pos, axis="Y", segments=12, material=""):
    """Um friso ou uma tampa pintada: o disco olhando para o eixo pedido."""
    m.add(label, color, shape_disc, lp.place(pos, TOWARD[axis]), material, r=r, segments=segments)


def plate(m, label, color, r, w, z, x, y, ring=WHITE, segments=16, last=False, bevel=0.0):
    """Uma anilha com a borda grossa e o friso branco (last: a de fora, com o miolo à mostra)."""
    m.cylinder(label, color, w, r, pos=(x, y, z), axis="Z", segments=segments, bevel=bevel)
    s = 1 if z > 0 else -1
    disc(m, label, ring, r * 0.86, (x, y, z + s * (w / 2 + 0.015)), "Z" if s > 0 else "-Z", segments)
    if last:
        disc(m, label, color, r * 0.7, (x, y, z + s * (w / 2 + 0.03)), "Z" if s > 0 else "-Z", segments)


def academia():
    """O bombado: a bola de ferro de faixa na testa e tênis, levantando a barra com as anilhas em cima da cabeça."""
    red, deep, ink, steel, gray = c(240, 48, 56), c(170, 24, 44), c(40, 44, 60), c(222, 230, 240), c(92, 100, 126)
    skin, blue, yellow, green = c(255, 184, 96), c(44, 128, 255), c(255, 204, 46), c(60, 204, 110)
    y = 5.8
    bx, by, r = -7.7, 4.45, 2.75
    e = Nova(2, c(64, 70, 90), c(40, 44, 60), red, mat=c(48, 54, 74), movers={
        "Faixa": ((-6.6, 6.17, 2.15), (0, 1, 0)), "PulaA": ((0, 1.25, -4.35), (0, 1, 0)), "PulaB": ((0, 1.25, -4.35), (0, 1, 0))})
    m = e.m

    # o piso de borracha com a beirada amarela
    m.prism("Piso", yellow, lp.rounded_outline([(-3.0, -3.8), (3.0, -3.8), (3.0, 3.8), (-3.0, 3.8)], 0.9, 3), 0.26, pos=(-7.75, 0.13, 0), plane="XZ")
    m.prism("Piso", c(48, 54, 74), lp.rounded_outline([(-2.7, -3.5), (2.7, -3.5), (2.7, 3.5), (-2.7, 3.5)], 0.8, 3), 0.3, pos=(-7.75, 0.19, 0), plane="XZ")

    # as pernas curtas de tênis
    for s in (-1, 1):
        shoe(m, (bx - 0.35, 0.34, s * 1.35), blue, trim=yellow, turn=s * -10, k=1.12)
        m.cylinder("Meia", WHITE, 0.5, 0.42, pos=(bx + 0.05, 1.72, s * 1.32), segments=10)
        m.cylinder("Calcao", ink, 0.8, 0.78, pos=(bx + 0.05, 2.1, s * 1.28), rot=(s * -8, 0, 0), radius2=0.98, segments=12, bevel=0.12)

    # a bola, o cinto de levantar peso e a alça de aço
    m.sphere("Bola", red, r, pos=(bx, by, 0), segments=18, rings=11)
    q = math.sqrt(r * r - 1.45 ** 2) + 0.12
    m.lathe("Cinto", c(120, 66, 40), [(q - 0.3, -0.52), (q - 0.02, -0.5), (q + 0.22, 0.42), (q - 0.1, 0.5)], pos=(bx, by - 1.42, 0), segments=20)
    soft(m, "Fivela", GOLD, (0.24, 1.2, 1.7), (bx - q - 0.12, by - 1.45, 0), 0.34, rot=(0, 0, -14), plane="ZY", bevel=0.1, segments=1, **METAL)
    m.prism("Estrela", red, star(0.5), 0.14, pos=(bx - q - 0.26, by - 1.42, 0), rot=(0, 90, 0), plane="XY")
    m.tube("Alca", steel, [(bx, by + 2.3, -1.45), (bx, by + 3.05, -1.5), (bx, by + 3.6, -0.95), (bx, by + 3.6, 0.95), (bx, by + 3.05, 1.5), (bx, by + 2.3, 1.45)], 0.4, segments=9, cap_rings=1, **METAL)

    def onto(v, u, out=0.0):
        k = (r + out) / math.sqrt(r * r) if out else 1.0
        x = math.sqrt(max(0.0, r * r - v * v - u * u))
        return (bx - x * k, by + v * k, u * k)

    # a cara brava de quem está fazendo força
    for u in (-0.82, 0.82):
        m.sphere("Olho", WHITE, 0.68, pos=onto(0.42, u, -0.12), scale=(0.44, 1.05, 1), segments=12, rings=7)
        m.sphere("Pupila", INK, 0.36, pos=onto(0.34, u * 0.84, 0.19), scale=(0.3, 1.1, 1), segments=10, rings=6)
        m.sphere("Brilho", WHITE, 0.13, pos=onto(0.55, u * 0.8, 0.31), scale=(0.5, 1, 1), segments=6, rings=4)
        capsule_between(m, "Sobrancelha", INK, onto(1.28, u * 1.95, 0.12), onto(0.86, u * 0.32, 0.26), 0.22, segments=7)
        m.sphere("Bochecha", c(255, 120, 110), 0.36, pos=onto(-0.42, u * 2.0, -0.03), scale=(0.3, 0.62, 1), segments=8, rings=4)
    soft(m, "Boca", c(70, 14, 30), (0.3, 0.86, 1.9), onto(-0.55, 0, -0.02), 0.34, rot=(0, 0, 10), plane="ZY", bevel=0.08, segments=1, steps=2)
    for row, v in enumerate((-0.36, -0.75)):
        for k in range(4):
            rbox(m, "Dente", WHITE, (0.12, 0.32, 0.36), onto(v, -0.6 + 0.4 * k, 0.14), rot=(0, 0, 10))
    # a faixa na testa, com as pontas do nó voando atrás
    h = 1.72
    q = math.sqrt(r * r - h * h)
    m.lathe("Bandana", WHITE, [(q + 0.16, -0.34), (q + 0.3, -0.24), (q + 0.02, 0.36), (q - 0.16, 0.3)], pos=(bx, by + h, 0), rot=(0, 0, 0), segments=20)
    m.lathe("Bandana", blue, [(q + 0.26, -0.13), (q + 0.3, -0.12), (q + 0.17, 0.12), (q + 0.12, 0.13)], pos=(bx, by + h, 0), segments=20)
    m.sphere("Bandana", WHITE, 0.3, pos=(bx + 0.9, by + h, 2.0), segments=8, rings=5)
    for turn, w in ((-24, 0.42), (14, 0.36)):
        f = Sub(m, (bx + 1.1, by + h, 2.15), (0, -52, turn), label="Faixa")
        f.prism("Faixa", WHITE, [(0, -w * 0.4), (1.5, -w * 0.8), (1.25, 0), (1.55, w * 0.7), (0, w * 0.4)][::-1], 0.1, plane="XY")

    # os braços: o ombro e o muque ficam, o antebraço sobe com a barra
    top = 9.5
    for s in (-1, 1):
        m.sphere("Braco", skin, 1.02, pos=(bx, by + 0.75, s * 2.7), segments=11, rings=7)
        _taper(m, "Braco", skin, (bx, by + 0.7, s * 2.9), (bx, by + 1.35, s * 4.7), 0.86, 0.74, 10, 2, {})
        m.sphere("Braco", skin, 1.02, pos=(bx - 0.05, by + 1.75, s * 3.85), rot=(s * -16, 0, 0), scale=(0.95, 0.84, 1.14), segments=11, rings=7)
        _taper(m, "Sobe", skin, (bx, by + 1.3, s * 4.85), (bx, top - 0.75, s * 4.25), 0.8, 0.52, 10, 2, {})
        m.cylinder("Sobe", blue, 0.6, 0.66, pos=(bx, top - 1.12, s * 4.36), rot=(s * -9, 0, 0), segments=10, bevel=0.1)
        soft(m, "Sobe", skin, (1.24, 1.15, 1.45), (bx + 0.12, top, s * 4.2), 0.46, plane="ZY", bevel=0.4, steps=2)
        for k in range(4):
            m.capsule("Sobe", c(255, 202, 128), 0.5, 0.2, pos=(bx - 0.52, top + 0.02, s * 4.2 - 0.51 + 0.34 * k), segments=6, rings=2)
        capsule_between(m, "Sobe", c(255, 202, 128), (bx - 0.5, top - 0.42, s * 3.65), (bx - 0.72, top - 0.36, s * 4.3), 0.2, segments=6, rings=2)
        # as anilhas, da maior para a menor
        for z, rr, w, color in ((5.7, 2.0, 0.62, red), (6.32, 1.62, 0.5, blue), (6.82, 1.2, 0.4, yellow)):
            plate(m, "Sobe", color, rr, w, s * z, bx, top, last=rr < 1.5, bevel=0.15 if rr > 1.8 else 0.0)
        m.cylinder("Sobe", steel, 0.34, 0.44, pos=(bx, top, s * 7.14), axis="Z", segments=10, **METAL)
    m.cylinder("Sobe", steel, 14.8, 0.2, pos=(bx, top, 0), axis="Z", segments=8, **METAL)

    # o painel de quem corre: os dois postes, a tela, os botões e as garrafinhas
    for s in (-1, 1):
        capsule_between(m, "Poste", steel, (-4.95, 0.6, s * 2.1), (-4.95, 5.0, s * 1.9), 0.24, segments=8, rings=1, **METAL)
    soft(m, "Painel", red, (0.6, 3.7, 6.3), (-5.05, y - 0.35, 0), 0.7, plane="ZY", bevel=0.22, segments=1)
    e.tela(ink, steel, w=4.9, h=2.4, **METAL)
    for k, color in enumerate((green, yellow, red, yellow, blue)):
        m.cylinder("PiscaA" if k % 2 else "PiscaB", color, 0.16, 0.2, pos=(-4.72, y - 1.72, -1.4 + 0.7 * k), axis="X", segments=8, **NEON)
    for s, color in ((-1, blue), (1, green)):
        soft(m, "Porta", ink, (1.0, 0.5, 1.0), (-4.75, 4.1, s * 3.35), 0.4, plane="XZ", bevel=0.1, segments=1, steps=2)
        m.lathe("Garrafa", color, [(0.0, 0.0), (0.34, 0.0), (0.36, 1.0), (0.2, 1.24), (0.2, 1.42), (0.0, 1.42)], pos=(-4.75, 4.25, s * 3.35), segments=9)
        m.cylinder("Bico", WHITE, 0.26, 0.13, pos=(-4.75, 5.75, s * 3.35), segments=6)
        # os corrimões de aço com a espuma preta
        m.tube("Corrimao", steel, [(-4.9, 4.5, s * 2.95), (-1.6, 3.75, s * 3.05), (0.7, 3.4, s * 3.05), (1.25, 2.9, s * 3.05), (1.45, 0.6, s * 3.0)], 0.2, segments=7, cap_rings=1, **METAL)
        capsule_between(m, "Espuma", ink, (-2.9, 4.05, s * 3.02), (-0.4, 3.57, s * 3.05), 0.32, segments=8)
        soft(m, "Beirada", ink, (9.9, 0.8, 0.8), (0.2, 0.42, s * 2.98), 0.34, bevel=0.16, segments=1, steps=2)
        rbox(m, "Friso", yellow, (9.2, 0.16, 0.06), (0.2, 0.52, s * 3.39))

    # de um lado, a estante de halteres (que pulam com a corrida)
    z = -4.35
    for x in (-3.3, 3.6):
        soft(m, "Estante", gray, (0.34, 1.3, 1.5), (x, 0.66, z), 0.2, plane="ZY", bevel=0.06, segments=1, steps=2)
    soft(m, "Estante", ink, (7.5, 0.26, 1.2), (0.15, 1.12, z), 0.12, bevel=0.06, segments=1, steps=1)
    for k, (x, rr, color) in enumerate(((-2.45, 0.68, red), (-0.65, 0.6, blue), (0.95, 0.53, yellow), (2.4, 0.46, green))):
        label = "PulaA" if k % 2 else "PulaB"
        m.cylinder(label, steel, 1.2, 0.15, pos=(x, 1.25 + rr * 0.87, z), axis="Z", segments=5, **METAL)
        for s in (-1, 1):
            m.cylinder(label, ink, 0.56, rr, pos=(x, 1.25 + rr * 0.87, z + s * 0.6), rot=(0, 0, 30), axis="Z", segments=6)
            disc(m, label, color, rr * 0.66, (x, 1.25 + rr * 0.87, z + s * 0.9), "Z" if s > 0 else "-Z", 8)
    # do outro, o banco com a toalha, a bolsa e a bolinha de ferro
    z = 4.55
    for x in (-1.9, 1.2):
        rbox(m, "Pe", steel, (0.24, 1.1, 0.24), (x, 0.6, z), material="Metal")
        rbox(m, "Pe", steel, (0.3, 0.22, 1.5), (x, 0.13, z), bevel=0.05, material="Metal")
    soft(m, "Banco", red, (4.6, 0.5, 1.3), (-0.35, 1.4, z), 0.22, bevel=0.2, segments=2, steps=2)
    soft(m, "Toalha", WHITE, (1.1, 0.12, 1.46), (-1.3, 1.7, z), 0.05, bevel=0.03, segments=1, steps=1, material="Fabric")
    soft(m, "Toalha", WHITE, (1.1, 1.0, 0.12), (-1.3, 1.22, z + 0.72), 0.05, bevel=0.03, segments=1, steps=1, material="Fabric")
    rbox(m, "Toalha", blue, (1.12, 0.16, 0.14), (-1.3, 0.92, z + 0.72), material="Fabric")
    m.sphere("Peso", blue, 0.62, pos=(3.5, 0.62, 4.4), segments=10, rings=7)
    m.torus("Peso", steel, 0.36, 0.13, pos=(3.5, 1.34, 4.4), rot=(90, 0, 0), segments=10, tube_segments=5, **METAL)
    m.sphere("Peso", yellow, 0.3, pos=(3.5, 0.66, 4.82), scale=(1, 1, 0.5), segments=8, rings=4)
    m.capsule("Bolsa", yellow, 1.0, 0.44, pos=(0.7, 2.04, z), rot=(0, 0, 90), segments=9, rings=2)
    m.tube("AlcaBolsa", ink, [(0.4, 2.3, z + 0.3), (0.45, 2.85, z + 0.1), (0.95, 2.85, z + 0.1), (1.0, 2.3, z + 0.3)], 0.07, segments=4, cap_rings=1)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 3


def wheel(m, label, x, y, z, r, w, rim=c(255, 210, 50), spokes=5):
    """Roda de corrida: o pneu gordo, a faixa colorida, os raios e a porca. Toda do mesmo rótulo: gira em volta do eixo."""
    s = 1 if z > 0 else -1
    m.cylinder(label, INK, w, r, pos=(x, y, z), axis="Z", segments=16, bevel=0.26)
    out = z + s * (w / 2 + 0.015)
    disc(m, label, rim, r * 0.8, (x, y, out), "Z" if s > 0 else "-Z", 16)
    disc(m, label, c(34, 38, 60), r * 0.66, (x, y, out + s * 0.015), "Z" if s > 0 else "-Z", 14)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        rbox(m, label, CHROME, (r * 0.56, 0.2, 0.14), (x + 0.34 * r * math.cos(a), y + 0.34 * r * math.sin(a), out + s * 0.05), rot=(0, 0, math.degrees(a)), material="Metal")
    m.cylinder(label, RED, 0.3, 0.22, pos=(x, y, out + s * 0.14), axis="Z", segments=6)


def checkers(m, label, origin, right, up, cols, rows, cell, thick, black=INK, white=WHITE):
    """Um xadrez de quadradinhos de verdade (a faixa da largada, a bandeira)."""
    for i in range(cols):
        for j in range(rows):
            p = tuple(o + a * cell * (i + 0.5) + b * cell * (j + 0.5) for o, a, b in zip(origin, right, up))
            size = tuple(max(abs(a), abs(b)) * cell if max(abs(a), abs(b)) > 0.5 else thick for a, b in zip(right, up))
            rbox(m, label, black if (i + j) % 2 else white, size, p)


def turbo():
    """O carro de corrida: o piloto guaxinim de capacete, as rodas que giram, as zebras da pista dos lados da lona e o semáforo da largada."""
    blue, deep, orange, navy, yellow = c(30, 112, 255), c(14, 66, 190), c(255, 98, 30), c(22, 30, 78), c(255, 212, 48)
    fur, mask, pale = c(150, 160, 184), c(48, 52, 72), c(240, 244, 252)
    y, fy, ty = 5.8, 1.42, 1.5
    e = Nova(3, navy, c(36, 40, 58), orange, mat=c(74, 80, 100), keep=("Piloto", "Mascara"), movers={
        "Roda": ((-8.5, fy, 0), (0, 0, 1)), "RodaT": ((3.5, ty, 0), (0, 0, 1)), "Cachecol": ((-5.9, 6.05, -0.7), (1, 0, 0)),
        "Bandeira": ((-3.4, 6.2, 4.75), (0, 1, 0))})
    m = e.m

    # a largada xadrez no chão e as zebras dos lados da lona
    checkers(m, "Largada", (5.35, 0.04, -3.9), (0, 0, 1), (1, 0, 0), 10, 1, 0.78, 0.05)
    for s in (-1, 1):
        soft(m, "Zebra", WHITE, (9.9, 0.7, 0.74), (0.25, 0.42, s * 2.94), 0.2, plane="ZY", bevel=0.06, segments=1, steps=2)
        for k in range(5):
            m.prism("Zebra", RED, [(-0.4, -0.37), (0.4, -0.37), (0.4, 0.18), (0.22, 0.37), (-0.22, 0.37), (-0.4, 0.18)], 1.02, pos=(-3.72 + 2.0 * k, 0.42, s * 2.94), plane="ZY")

    # o bico comprido com a listra e o número
    prof = [(0.0, 0.0), (1.42, 0.0), (1.5, 1.2), (1.16, 3.2), (0.8, 5.0), (0.52, 6.0), (0.0, 6.35)]
    m.lathe("Bico", blue, prof[1:], pos=(-5.2, 1.75, 0), rot=(0, 0, 90), scale=(0.95, 1, 1.5), segments=16)
    m.lathe("Listra", WHITE, [(rr + 0.05, t) for rr, t in prof[2:-1]], pos=(-5.2, 1.77, 0), rot=(0, 0, 90), scale=(0.95, 1, 0.42), segments=10)
    soft(m, "Ponta", orange, (0.7, 0.9, 1.3), (-11.2, 1.72, 0), 0.4, plane="ZY", bevel=0.26, steps=2)
    # a asa da frente, de três lâminas
    for x, h, w, color, turn in ((-10.5, 0.62, 7.2, orange, 0), (-10.0, 0.95, 7.0, yellow, 12), (-9.55, 1.3, 6.8, orange, 20)):
        soft(m, "AsaFrente", color, (1.3 if turn == 0 else 0.8, 0.22, w), (x, h, 0), 0.3, rot=(0, 0, turn), plane="XZ", bevel=0.08, segments=1, steps=2)
    for s in (-1, 1):
        soft(m, "Placa", blue, (1.7, 1.4, 0.24), (-10.15, 1.05, s * 3.72), 0.4, bevel=0.08, segments=1, steps=2)
        m.prism("Estrela", yellow, star(0.42), 0.08, pos=(-10.15, 1.1, s * 3.87), plane="XY")
        # a suspensão, com a mola vermelha
        for dx, h in ((-0.75, 1.15), (0.75, 1.15), (0.1, 2.0)):
            m.tube("Braco", CHROME, [(-8.5 + dx * 0.4, fy + (0.35 if h > 1.5 else -0.1), s * 3.0), (-8.3 + dx, h + 0.35, s * 1.2)], 0.12, segments=5, cap_rings=1, **METAL)
        for k in (0, 2):
            m.torus("Mola", RED, 0.27, 0.1, pos=(-8.2, 1.95 + 0.14 * k, s * (2.35 - 0.24 * k)), rot=(s * -55, 0, 0), segments=7, tube_segments=3)
        wheel(m, "Roda", -8.5, fy, s * 3.62, 1.48, 1.3, rim=yellow)
        wheel(m, "RodaT", 3.5, ty, s * 4.2, 1.56, 1.3, rim=orange)
        m.cylinder("Eixo", CHROME, 0.9, 0.2, pos=(3.5, ty, s * 3.4), axis="Z", segments=7, **METAL)
        # a lateral com a entrada de ar e as aletas, o escapamento e o fogo
        soft(m, "Lateral", blue, (5.6, 1.9, 1.3), (-1.5, 1.35, s * 4.05), 0.8, bevel=0.36, segments=1)
        soft(m, "Entrada", INK, (0.24, 1.15, 0.8), (-4.22, 1.4, s * 4.05), 0.3, plane="ZY", bevel=0.05, segments=1, steps=2)
        for k in range(3):
            rbox(m, "Aleta", yellow, (0.12, 0.96, 0.1), (-4.32, 1.4, s * (3.82 + 0.24 * k)))
        rbox(m, "Faixa", WHITE, (3.8, 0.4, 0.1), (-1.5, 1.5, s * 4.68))
        for k in range(3):
            rbox(m, "Faixa", orange, (0.34, 0.8, 0.1), (-0.1 + 0.5 * k, 1.42, s * 4.7), rot=(0, 0, -20))
        m.tube("Cano", CHROME, [(-1.4, 2.35, s * 3.7), (0.8, 2.75, s * 3.55), (3.9, 2.95, s * 3.35)], 0.33, segments=9, cap_rings=1, **METAL)
        m.torus("Cano", c(255, 190, 90), 0.36, 0.09, pos=(4.02, 2.96, s * 3.34), rot=(0, 0, 90), segments=9, tube_segments=3, **METAL)
        disc(m, "Boca", INK, 0.32, (4.06, 2.96, s * 3.34), "X", 9)
        m.lathe("Fogo", c(255, 140, 30), [(0.0, 0.0), (0.42, 0.05), (0.5, 0.6), (0.28, 1.4), (0.0, 2.1)], pos=(4.1, 2.96, s * 3.34), rot=(0, 0, -90), segments=8, **NEON)

    # a cabine: a banheira azul, a boca escura, o encosto e o arco de proteção
    soft(m, "Cabine", blue, (3.7, 2.7, 4.6), (-6.95, 2.95, 0), 1.1, plane="ZY", bevel=0.7)
    soft(m, "Borda", navy, (2.9, 0.34, 2.9), (-7.0, 4.25, 0), 0.9, plane="XZ", bevel=0.12, segments=1)
    m.tube("Arco", navy, [(-6.0, 4.6, -1.75), (-7.5, 5.25, -1.55), (-8.75, 5.35, 0), (-7.5, 5.25, 1.55), (-6.0, 4.6, 1.75)], 0.19, segments=7, cap_rings=1)
    m.tube("Arco", navy, [(-8.7, 5.3, 0), (-9.2, 4.3, 0)], 0.17, segments=6, cap_rings=1)
    soft(m, "Encosto", blue, (0.9, 5.2, 6.0), (-5.3, 4.95, 0), 1.2, plane="ZY", bevel=0.3)
    soft(m, "Encosto", orange, (0.5, 4.4, 5.1), (-5.62, 4.95, 0), 1.0, plane="ZY", bevel=0.14, segments=1)

    # o piloto guaxinim: o macacão, os braços no volante, a cara com a máscara, o capacete com os óculos e o cachecol
    px, py = -6.75, 7.15
    soft(m, "Macacao", RED, (1.5, 1.9, 2.5), (-6.2, 5.1, 0), 0.7, plane="ZY", bevel=0.4, steps=2)
    m.torus("Volante", INK, 0.62, 0.13, pos=(-8.1, 5.05, 0), rot=(0, 0, 62), segments=12, tube_segments=5)
    for s in (-1, 1):
        capsule_between(m, "Macacao", RED, (-6.5, 5.6, s * 1.15), (-7.7, 5.0, s * 0.95), 0.34, segments=7)
        m.sphere("Luva", yellow, 0.38, pos=(-8.05, 5.12, s * 0.62), segments=8, rings=5)
    m.sphere("Piloto", fur, 1.42, pos=(px, py, 0), scale=(1, 0.94, 1.14), segments=14, rings=9)
    m.sphere("Piloto", pale, 0.72, pos=(px - 1.18, py - 0.42, 0), scale=(1, 0.7, 1.15), segments=10, rings=6)
    m.sphere("Nariz", INK, 0.26, pos=(px - 1.86, py - 0.24, 0), scale=(0.8, 0.8, 1.2), segments=8, rings=5)
    m.tube("Sorriso", INK, [(px - 1.72, py - 0.62, -0.42), (px - 1.86, py - 0.78, -0.12), (px - 1.86, py - 0.78, 0.12), (px - 1.72, py - 0.62, 0.42)], 0.06, segments=4, cap_rings=1)
    for s in (-1, 1):
        m.sphere("Mascara", mask, 0.72, pos=(px - 0.86, py + 0.18, s * 0.64), rot=(s * 18, 0, 0), scale=(0.72, 0.78, 1.14), segments=10, rings=6)
        m.sphere("Olho", WHITE, 0.4, pos=(px - 1.24, py + 0.24, s * 0.52), scale=(0.5, 1.08, 1), segments=10, rings=6)
        m.sphere("Pupila", INK, 0.23, pos=(px - 1.42, py + 0.22, s * 0.46), scale=(0.4, 1.1, 1), segments=8, rings=5)
        m.sphere("Brilho", WHITE, 0.08, pos=(px - 1.51, py + 0.34, s * 0.42), segments=6, rings=3)
        m.capsule("Orelha", fur, 0.3, 0.4, pos=(px + 0.1, py + 1.55, s * 1.22), rot=(s * 26, 0, 0), radius2=0.2, scale=(0.6, 1, 1), segments=8, rings=2)
        m.sphere("Orelha", c(255, 160, 170), 0.22, pos=(px - 0.16, py + 1.58, s * 1.22), scale=(0.3, 1.1, 0.9), segments=6, rings=4)
        # os óculos levantados na testa
        m.cylinder("Oculos", CHROME, 0.34, 0.5, pos=(px - 1.18, py + 1.08, s * 0.54), rot=(0, 0, -34), axis="X", segments=11, **METAL)
        m.cylinder("Lente", c(110, 226, 255), 0.4, 0.36, pos=(px - 1.2, py + 1.09, s * 0.54), rot=(0, 0, -34), axis="X", segments=10)
    m.dome("Capacete", orange, 1.56, 1.42, pos=(px + 0.12, py + 0.42, 0), rot=(0, 0, -10), scale=(1, 1, 1.14), segments=16, rings=4)
    m.lathe("Capacete", WHITE, [(1.6, 0.0), (1.62, 0.14), (1.5, 0.26), (1.44, 0.2)], pos=(px + 0.12, py + 0.36, 0), rot=(0, 0, -10), scale=(1, 1, 1.14), segments=16)
    m.torus("Capacete", WHITE, 1.46, 0.16, pos=(px + 0.14, py + 0.46, 0), rot=(90, 0, 0), scale=(1.02, 1, 0.98), segments=16, tube_segments=4)
    m.torus("Cachecol", yellow, 0.98, 0.3, pos=(-6.3, 6.02, 0), segments=12, tube_segments=5)
    for turn, w, n in ((16, 0.44, 2.6), (36, 0.38, 2.0)):
        k = Sub(m, (-5.95, 6.05, -0.7), (turn, 0, 0), label="Cachecol")
        k.prism("Cachecol", yellow, [(0.0, -w * 0.7), (-n * 0.5, -w * 0.4), (-n, -w * 1.15), (-n * 1.05, w * 0.4), (-n * 0.5, w * 1.1), (0.0, w * 0.7)], 0.14, plane="ZY")

    # o aerofólio alto, em cima do encosto
    for s in (-1, 1):
        soft(m, "Pilar", navy, (0.9, 2.6, 0.32), (-5.2, 8.2, s * 2.3), 0.2, rot=(0, 0, -8), bevel=0.1, segments=1, steps=2)
        soft(m, "Leme", blue, (3.0, 2.2, 0.32), (-5.1, 9.75, s * 4.0), 0.6, bevel=0.12, segments=1, steps=2)
        m.prism("Estrela", yellow, star(0.72), 0.1, pos=(-5.1, 9.75, s * 4.2), plane="XY")
    soft(m, "Aerofolio", orange, (2.2, 0.46, 7.8), (-5.0, 9.45, 0), 0.22, rot=(0, 0, -12), bevel=0.12, segments=1)
    soft(m, "Aerofolio", yellow, (0.9, 0.3, 7.7), (-5.95, 10.2, 0), 0.14, rot=(0, 0, -26), bevel=0.08, segments=1, steps=2)
    # o painel de quem corre: a tela e as luzinhas da troca de marcha
    e.tela(navy, WHITE, w=4.9, h=2.4)
    for k, color in enumerate((c(70, 236, 100), c(70, 236, 100), yellow, yellow, RED, RED)):
        m.sphere("PiscaA" if k % 2 else "PiscaB", color, 0.2, pos=(-4.72, y + 1.62, -1.5 + 0.6 * k), scale=(0.6, 1, 1), segments=7, rings=3, **NEON)
    for s in (-1, 1):
        m.tube("Corrimao", CHROME, [(-4.95, 4.3, s * 2.9), (-2.2, 3.7, s * 3.02), (0.2, 3.45, s * 3.02), (0.75, 2.9, s * 3.02), (0.85, 0.7, s * 2.98)], 0.18, segments=6, cap_rings=1, **METAL)
        capsule_between(m, "Punho", orange, (-2.3, 3.72, s * 3.02), (-0.2, 3.49, s * 3.02), 0.28, segments=7)

    # o semáforo da largada, de um lado; a bandeira xadrez, do outro
    x, z = -3.3, -4.75
    m.cylinder("Poste", navy, 5.0, 0.18, pos=(x, 2.6, z), segments=7)
    m.cylinder("Poste", yellow, 0.3, 0.72, pos=(x, 0.18, z), segments=12, bevel=0.08)
    soft(m, "Semaforo", INK, (0.7, 2.9, 1.2), (x, 5.9, z), 0.4, plane="ZY", bevel=0.14, segments=1)
    for k, (color, label) in enumerate(((c(255, 54, 48), "PiscaA"), (yellow, "PiscaB"), (c(70, 236, 100), "PiscaA"))):
        for d in (-1, 1):
            m.sphere(label, color, 0.35, pos=(x + d * 0.34, 6.75 - 0.86 * k, z), scale=(0.5, 1, 1), segments=8, rings=3, **NEON)
    m.cylinder("Haste", CHROME, 7.4, 0.13, pos=(-3.4, 3.7, 4.75), segments=6, **METAL)
    m.sphere("Haste", yellow, 0.26, pos=(-3.4, 7.5, 4.75), segments=8, rings=5)
    checkers(m, "Bandeira", (-3.3, 5.35, 4.75), (1, 0, 0), (0, 1, 0), 5, 3, 0.62, 0.1)
    m.cylinder("Poste", yellow, 0.3, 0.6, pos=(-3.4, 0.18, 4.75), segments=10, bevel=0.08)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 4


def tubarao():
    """O tubarão que pulou para fora da água: a cabeça de boca aberta virada para a praça, e quem corre vai em cima das costas dele."""
    skin, deep, belly, gum, throat = c(54, 150, 238), c(24, 92, 184), c(238, 248, 255), c(255, 104, 132), c(112, 18, 50)
    water, foam, yellow, orange = c(44, 190, 232), c(236, 252, 255), c(255, 210, 54), c(255, 132, 44)
    y = 5.8
    hinge = (-5.6, 2.9, 0)
    tail = (1.7, 1.6, -3.55)
    e = Nova(4, deep, c(226, 74, 108), c(255, 120, 146), mat=water, keep=("Cabeca", "Olho", "Nadadeira"), movers={
        "Queixo": (hinge, (0, 0, 1)), "Cauda": (tail, (0, 1, 0)), "NadaE": ((-2.6, 1.9, -3.9), (1, 0, 0)), "NadaD": ((-2.6, 1.9, 3.9), (1, 0, 0)), "Boia": ((1.6, 0.4, 5.2), (0, 1, 0))})
    m = e.m

    # a poça de água, com as ondas e a espuma em volta
    rnd = lp.random.Random(4)
    pool = [(-3.0 + (7.95 + 0.5 * math.sin(5 * a)) * math.cos(a), (6.6 + 0.5 * math.sin(4 * a + 1)) * math.sin(a)) for a in [2 * math.pi * k / 26 for k in range(26)]]
    m.prism("Espuma", foam, [(-3.0 + (u + 3.0) * 1.04, v * 1.055) for u, v in pool], 0.08, pos=(0, 0.04, 0), plane="XZ")
    m.prism("Poca", water, pool, 0.14, pos=(0, 0.07, 0), plane="XZ")
    for k in range(9):
        a = 2 * math.pi * (k + 0.3) / 9
        if abs(a - 2 * math.pi) < 0.6 or a < 0.5:
            continue
        rr = rnd.uniform(0.55, 0.85)
        for q, k2 in ((0.0, 1.0), (0.75, 0.66)):
            m.dome("Espuma", foam, rr * k2, rr * k2 * 0.8, pos=(-3.0 + 7.75 * math.cos(a + 0.13 * q), 0.05, 6.5 * math.sin(a + 0.13 * q)), segments=9, rings=2)

    # a cabeça de cima: o focinho redondo, a gengiva, os dentes, os olhos
    h = Sub(m, (-7.95, 4.1, 0), (0, 0, -7))
    fat = (0.79, 1, 1.0)
    h.dome("Cabeca", skin, 4.0, 3.2, scale=fat, segments=22, rings=6)
    h.lathe("Cabeca", skin, [(4.0, 0.0), (4.1, -0.34), (3.9, -0.62), (3.5, -0.66)], scale=fat, segments=22)
    h.lathe("Gengiva", gum, [(3.75, -0.5), (3.62, -0.8), (3.3, -0.82), (3.2, -0.5)], scale=fat, segments=20)
    for k in range(11):
        a = math.radians(105 + 15 * k)
        size = 0.98 if k in (3, 7) else 0.74
        h.lathe("Dente", WHITE, [(0.0, -size), (0.4, 0.06), (0.0, 0.14)], pos=(2.77 * math.cos(a), -0.72, 3.5 * math.sin(a)), segments=6)

    def dome_x(v, u):  # onde fica a pele do focinho na altura v, a u do meio
        return -4.0 * fat[0] * math.sqrt(max(0.0, 1 - (v / 3.2) ** 2 - (u / 4.0) ** 2))

    for s in (-1, 1):
        ex = dome_x(2.3, 1.75) - 0.25
        h.sphere("Olho", WHITE, 1.06, pos=(ex, 2.4, s * 1.75), segments=14, rings=9)
        h.sphere("Pupila", INK, 0.6, pos=(ex - 0.74, 2.42, s * 1.6), scale=(0.62, 1.12, 1), segments=10, rings=7)
        h.sphere("Brilho", WHITE, 0.2, pos=(ex - 1.07, 2.78, s * 1.42), segments=6, rings=4)
        h.dome("Palpebra", deep, 1.2, 1.2, pos=(ex + 0.01, 2.41, s * 1.76), rot=(s * -20, 0, -34), segments=14, rings=4)
        h.sphere("Narina", deep, 0.2, pos=(dome_x(1.3, 0.6) - 0.02, 1.3, s * 0.6), scale=(0.5, 0.7, 1.2), segments=7, rings=4)
        for a, b in ((0.75, 1.75), (1.15, 2.3), (0.55, 2.55)):  # as sardas
            h.sphere("Sarda", deep, 0.16, pos=(dome_x(a, b), a, s * b), segments=6, rings=3)
    m.prism("Goela", throat, [(2.7 * math.cos(a), 3.4 * math.sin(a)) for a in [2 * math.pi * k / 18 for k in range(18)]], 1.9, pos=(-7.75, 2.85, 0), plane="XZ")
    # a mandíbula, que abre e fecha
    j = Sub(m, (-7.75, 2.3, 0), (0, 0, 7), label="Queixo")
    low = (0.8, 1, 1.0)
    j.dome("Queixo", belly, 3.55, 2.05, rot=(180, 0, 0), scale=low, segments=20, rings=4)
    j.lathe("Queixo", skin, [(3.5, -0.62), (3.72, -0.42), (3.72, -0.02), (3.4, 0.08)], scale=low, segments=20)
    j.lathe("Queixo", gum, [(3.42, 0.0), (3.4, 0.3), (3.05, 0.34), (2.9, 0.02)], scale=low, segments=18)
    for k in range(9):
        a = math.radians(112 + 17 * k)
        j.lathe("Queixo", WHITE, [(0.38, 0.0), (0.26, 0.4), (0.0, 0.86 if k % 2 else 0.7)], pos=(2.58 * math.cos(a), 0.22, 3.2 * math.sin(a)), segments=6)
    j.sphere("Queixo", c(255, 128, 150), 1.7, pos=(-1.0, 0.14, 0), scale=(0.95, 0.34, 1.05), segments=12, rings=6)

    # o tronco: os lados fofos, a barriga branca, as guelras
    soft(m, "Costas", skin, (1.7, 5.2, 7.4), (-5.8, 4.9, 0), 2.0, plane="ZY", bevel=0.6, steps=4)
    for s in (-1, 1):
        soft(m, "Lado", skin, (10.4, 1.7, 1.7), (0.0, 0.98, s * 3.35), 0.8, bevel=0.5)
        soft(m, "Barriga", belly, (9.6, 0.8, 1.6), (0.0, 0.5, s * 3.55), 0.36, bevel=0.3, segments=1, steps=2)
        soft(m, "Lado", skin, (3.0, 2.5, 1.6), (-3.9, 1.9, s * 3.4), 1.0, rot=(0, 0, 14), bevel=0.5)
        for k in range(3):
            capsule_between(m, "Guelra", deep, (-4.15 + 0.6 * k, 2.75 - 0.14 * k, s * 4.1), (-4.0 + 0.6 * k, 1.5 + 0.06 * k, s * 4.16), 0.15, segments=6, rings=1)
        # a nadadeira do lado, que bate
        n = Sub(m, (-2.6, 1.9, s * 3.9), (s * 14, 0, 0), label="NadaE" if s < 0 else "NadaD")
        n.slab("Nada", deep, lp.rounded_outline([(-1.5, 0.0), (1.2, 0.0), (2.3, 3.0), (0.6, 2.7)][::1] if s > 0 else [(-1.5, 0.0), (0.6, -2.7), (2.3, -3.0), (1.2, 0.0)], 0.35, 3), 0.5, plane="XZ", bevel=0.18, segments=1)
        for q in range(3):
            m.sphere("Mancha", deep, 0.3 - 0.05 * q, pos=(0.4 + 1.1 * q, 1.72 - 0.05 * q, s * 3.75), scale=(1.3, 0.5, 0.8), segments=7, rings=4)
    # o rabo, dobrado para o lado, que abana
    t = Sub(m, tail, (0, 0, 0), label="Cauda")
    _taper(t, "Cauda", skin, (-0.3, -0.35, 0.2), (1.0, 1.0, -1.5), 1.02, 0.55, 12, 2, {})
    t.slab("Cauda", deep, lp.rounded_outline([(-0.3, -0.5), (0.5, -0.5), (1.6, -2.0), (1.9, -1.7), (1.35, 0.3), (2.0, 3.4), (1.5, 3.6), (0.2, 1.0)], 0.22, 2), 0.46, pos=(0.7, 1.1, -1.55), rot=(0, 38, 0), plane="XY", bevel=0.16, segments=1)
    # a barbatana das costas, com a mordida, atrás da tela
    m.slab("Barbatana", deep, lp.rounded_outline([(-9.2, 6.3), (-4.95, 6.3), (-4.85, 9.0), (-4.1, 11.3), (-6.3, 10.6), (-7.9, 8.9)], 0.35, 3), 0.8, plane="XY", bevel=0.26)
    for q in range(2):
        m.sphere("Mancha", skin, 0.5 - 0.14 * q, pos=(-6.4 + 0.7 * q, 8.2 + 1.1 * q, -0.36), scale=(1, 1, 0.3), segments=8, rings=4)
        m.sphere("Mancha", skin, 0.5 - 0.14 * q, pos=(-6.4 + 0.7 * q, 8.2 + 1.1 * q, 0.36), scale=(1, 1, 0.3), segments=8, rings=4)

    # o painel de quem corre: a tela numa moldura de concha
    soft(m, "Painel", foam, (0.4, 3.5, 5.9), (-5.05, y - 0.1, 0), 0.9, plane="ZY", bevel=0.12, segments=1)
    e.tela(c(16, 40, 84), yellow, w=4.9, h=2.4)
    for k in range(5):
        m.sphere("PiscaA" if k % 2 else "PiscaB", (c(120, 246, 255), c(255, 140, 190))[k % 2], 0.24, pos=(-4.72, y - 1.82, -1.6 + 0.8 * k), scale=(0.6, 1, 1), segments=8, rings=4, **NEON)
    for s in (-1, 1):
        m.tube("Corrimao", foam, [(-4.9, 4.4, s * 2.9), (-2.2, 3.8, s * 3.02), (0.4, 3.5, s * 3.02), (1.0, 2.9, s * 3.05), (1.1, 1.2, s * 3.1)], 0.2, segments=7, cap_rings=1)
        for k in range(3):
            p = -2.9 + 1.3 * k
            capsule_between(m, "Listra", RED, (p, 3.96 - 0.2 * k, s * 3.0), (p + 0.45, 3.88 - 0.2 * k, s * 3.0), 0.24, segments=7, rings=1)

    # a prancha mordida, fincada, e o patinho de borracha na água
    b = Sub(m, (-1.2, 0.0, 5.3), (0, -18, -7))
    board_line = [(1.05 * math.sin(math.pi * k / 7) ** 0.8, 6.0 * k / 7) for k in range(8)]
    bite = [(0.98, 4.6), (0.42, 4.3), (0.62, 3.85), (0.16, 3.45), (0.56, 3.05), (1.05, 2.85)]
    line = [(-u, v) for u, v in board_line] + [p for p in reversed(board_line[1:-1]) if not 2.9 < p[1] < 4.6][:1] + bite + [p for p in reversed(board_line[1:-1]) if p[1] < 2.85]
    b.prism("Prancha", yellow, line, 0.3, plane="XY", bevel=0.05)
    for u in (-0.5, 0.05):
        rbox(b, "ListraPrancha", c(255, 92, 140) if u < 0 else WHITE, (0.26, 5.0, 0.34), (u, 2.7 if u < 0 else 1.75, 0)) if u < 0 else rbox(b, "ListraPrancha", WHITE, (0.2, 2.4, 0.34), (u, 1.5, 0))
    d = Sub(m, (2.4, 0.1, 5.1), (0, 60, 0), label="Boia")
    d.sphere("Boia", yellow, 0.95, pos=(0, 0.6, 0), scale=(1.2, 0.72, 1), segments=12, rings=7)
    d.capsule("Boia", yellow, 0.1, 0.36, pos=(1.05, 1.05, 0), rot=(0, 0, -40), radius2=0.12, segments=7, rings=2)
    d.sphere("Boia", yellow, 0.66, pos=(-0.62, 1.55, 0), segments=11, rings=7)
    d.sphere("Boia", orange, 0.34, pos=(-1.3, 1.45, 0), scale=(1.1, 0.42, 1), segments=8, rings=4)
    for s in (-1, 1):
        d.sphere("Boia", INK, 0.13, pos=(-1.05, 1.78, s * 0.36), segments=6, rings=4)
    m.torus("Bote", WHITE, 1.05, 0.36, pos=(-0.9, 0.42, -5.3), rot=(-22, 0, 0), segments=16, tube_segments=6)
    for k in range(4):
        a = math.pi / 2 * k + 0.4
        capsule_between(m, "FaixaBote", RED, (-0.9 + 1.05 * math.cos(a - 0.2), 0.42 + 0.4 * math.sin(a - 0.2), -5.3 + 0.98 * math.sin(a - 0.2)), (-0.9 + 1.05 * math.cos(a + 0.2), 0.42 + 0.4 * math.sin(a + 0.2), -5.3 + 0.98 * math.sin(a + 0.2)), 0.41, segments=7, rings=1)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 5


def neon():
    """A caixa de som que canta: os alto-falantes são os olhos, as teclas de piano são os dentes, a fita gira no meio, de fone de ouvido e com o globo
    de discoteca girando em cima."""
    purple, deep, pink, cyan, ink = c(124, 52, 240), c(76, 28, 170), c(255, 52, 178), c(40, 232, 255), c(34, 24, 72)
    sun, lime, lilac, silver = c(255, 222, 60), c(136, 250, 80), c(214, 200, 255), c(222, 226, 244)
    y, bx = 5.8, -7.0
    reel = [(-9.0, 4.97, -0.72), (-9.0, 4.97, 0.72)]
    e = Nova(5, ink, c(44, 26, 92), pink, mat=c(48, 32, 96), keep=("Caixa", "Boca"), movers={
        "Gira": ((bx, 11.6, 0), (0, 1, 0)), "FitaA": (reel[0], (1, 0, 0)), "FitaB": (reel[1], (1, 0, 0)), "OlhoE": ((-9.0, 6.1, -3.0), (1, 0, 0)), "OlhoD": ((-9.0, 6.1, 3.0), (1, 0, 0)),
        "BarraA": ((0, 0.8, 0), (0, 1, 0)), "BarraB": ((0, 0.8, 0), (0, 1, 0)), "BarraC": ((0, 0.8, 0), (0, 1, 0))})
    m = e.m

    # a caixa: o corpo roxo, a frente escura, a borda acesa, os pés
    soft(m, "Caixa", purple, (3.6, 7.4, 11.4), (bx, 4.55, 0), 1.3, plane="ZY", bevel=0.55)
    soft(m, "Frente", ink, (0.4, 6.5, 10.5), (bx - 1.78, 4.55, 0), 1.0, plane="ZY", bevel=0.12, segments=1)
    m.loop("Neon", cyan, [(bx - 1.98, 4.55 + v, u) for u, v in lp.rounded_outline([(-5.1, -3.12), (5.1, -3.12), (5.1, 3.12), (-5.1, 3.12)], 0.95, 3)], 0.11, segments=4, **NEON)
    for z in (-3.8, 3.8):
        m.cylinder("Pe", ink, 0.9, 0.72, pos=(bx, 0.45, z), radius2=0.9, segments=12, bevel=0.1)
    for z in (-5.3, 5.3):  # os parafusos das quinas
        for h in (1.75, 7.35):
            m.cylinder("Parafuso", silver, 0.2, 0.26, pos=(bx - 1.72, h, z * 0.985), axis="X", segments=6, **METAL)

    # os olhos: os alto-falantes, com o aro aceso, o cone e a pupila, que pulam com a batida
    for s, color, label in ((-1, pink, "OlhoE"), (1, cyan, "OlhoD")):
        p = (-9.0, 6.1, s * 3.0)
        m.cylinder("AroOlho", silver, 0.36, 1.98, pos=p, axis="X", segments=20, bevel=0.1, **METAL)
        m.torus("PiscaA" if s < 0 else "PiscaB", color, 1.72, 0.16, pos=(-9.22, 6.1, s * 3.0), rot=(0, 0, 90), segments=20, tube_segments=3, **NEON)
        d = Sub(m, p, label=label)
        d.sphere(label, WHITE, 1.5, pos=(-0.12, 0, 0), scale=(0.42, 1, 1), segments=15, rings=7)
        d.sphere(label, INK, 0.86, pos=(-0.56, 0.02, s * -0.34), scale=(0.34, 1.08, 1), segments=11, rings=5)
        d.sphere(label, WHITE, 0.28, pos=(-0.84, 0.36, s * -0.34 - 0.24), scale=(0.4, 1, 1), segments=7, rings=3)
        capsule_between(m, "Sobrancelha", color, (-9.35, 8.12 if s < 0 else 8.4, s * 4.1), (-9.35, 8.5 if s < 0 else 8.1, s * 2.0), 0.2, segments=7, **NEON)
    # a fita no meio (o nariz), com os dois carretéis
    soft(m, "Fita", lilac, (0.3, 1.7, 2.9), (-8.96, 5.05, 0), 0.3, plane="ZY", bevel=0.08, segments=1, steps=2)
    soft(m, "Fita", pink, (0.3, 0.42, 2.3), (-9.0, 5.62, 0), 0.12, plane="ZY", bevel=0.03, segments=1, steps=1)
    for k, (x, h, z) in enumerate(reel):
        label = "FitaA" if k == 0 else "FitaB"
        m.cylinder("Janela", ink, 0.34, 0.48, pos=(x, h, z), axis="X", segments=12)
        w = Sub(m, (x - 0.2, h, z), label=label)
        for q in range(3):
            rbox(w, label, WHITE, (0.1, 0.74, 0.16), rot=(60 * q, 0, 0), pos=(0, 0, 0))
    # a boca: o teclado de piano, sorrindo
    soft(m, "Boca", c(120, 16, 74), (0.4, 1.7, 7.4), (-8.94, 2.75, 0), 0.8, plane="ZY", bevel=0.1, segments=1)
    n = 10
    for k in range(n):
        u = -3.0 + 6.0 * k / (n - 1)
        dip = 0.42 * (abs(u) / 3.0) ** 2
        rbox(m, "Tecla", WHITE, (0.24, 1.06 - 0.1 * (k in (0, n - 1)), 0.6), (-9.16, 2.62 + dip, u), rot=(-u * 4.0, 0, 0), bevel=0.06)
        if k % 7 not in (2, 6) and k < n - 1:
            rbox(m, "TeclaPreta", INK, (0.2, 0.56, 0.3), (-9.3, 2.92 + dip, u + 0.33), rot=(-u * 4.0, 0, 0))

    # o fone de ouvido gordo, abraçando a caixa
    m.tube("Fone", pink, [(bx, 6.4, -5.95), (bx, 7.9, -5.85), (bx, 9.1, -4.6), (bx, 9.7, -2.4), (bx, 9.85, 0), (bx, 9.7, 2.4), (bx, 9.1, 4.6), (bx, 7.9, 5.85), (bx, 6.4, 5.95)], 0.42, segments=8, cap_rings=1)
    m.tube("Fone", lilac, [(bx, 9.05, -3.3), (bx, 9.36, -1.6), (bx, 9.45, 0), (bx, 9.36, 1.6), (bx, 9.05, 3.3)], 0.5, segments=8, cap_rings=2)
    for s in (-1, 1):
        m.cylinder("Fone", ink, 0.7, 1.6, pos=(bx, 5.3, s * 5.98), axis="Z", segments=18, bevel=0.24)
        m.cylinder("Fone", pink, 0.8, 1.3, pos=(bx, 5.3, s * 6.5), axis="Z", segments=18, bevel=0.22)
        m.torus("PiscaB" if s < 0 else "PiscaA", cyan if s < 0 else sun, 0.86, 0.13, pos=(bx, 5.3, s * 6.9), rot=(90, 0, 0), segments=13, tube_segments=3, **NEON)
        m.prism("Estrela", WHITE, star(0.6), 0.12, pos=(bx, 5.3, s * 6.94), plane="XY")
    # o globo de discoteca
    m.capsule("Haste", silver, 0.7, 0.16, pos=(bx, 10.35, 0), segments=7, rings=1, **METAL)
    g = Sub(m, (bx, 11.7, 0), label="Gira")
    g.sphere("Gira", c(196, 206, 236), 1.16, segments=12, rings=8, **METAL)
    rnd = lp.random.Random(8)
    for i in range(1, 7):
        t = math.pi * (i + 0.5) / 8
        for j in range(12):
            if rnd.random() < 0.34:
                a = 2 * math.pi * (j + 0.5) / 12
                v = (math.sin(t) * math.cos(a), math.cos(t), math.sin(t) * math.sin(a))
                g.add("Gira", (pink, cyan, sun, lime)[rnd.randrange(4)], shape_tile, lp.place(tuple(1.13 * q for q in v), (0, -math.degrees(a), 90 - math.degrees(t))), "Neon", w=0.46 * math.sin(t) + 0.06, h=0.36)

    # o painel de quem corre: a tela, os botões de tocar e o volume
    soft(m, "Costas", deep, (0.5, 6.6, 10.6), (-5.15, 4.5, 0), 1.0, plane="ZY", bevel=0.2, segments=1)
    e.tela(ink, pink, w=4.9, h=2.4, **NEON)
    for k, color in enumerate((lime, sun, pink, cyan, lime)):
        m.cylinder("PiscaA" if k % 2 else "PiscaB", color, 0.3, 0.3, pos=(-4.8, y - 1.9, -1.8 + 0.9 * k), axis="X", segments=9, **NEON)
    for s in (-1, 1):
        for h, r in ((2.5, 1.2), (5.6, 0.92)):
            m.cylinder("Som", ink, 0.3, r, pos=(-4.84, h, s * 4.05), axis="X", segments=16)
            m.torus("SomAro", cyan if s > 0 else pink, r * 0.8, 0.11, pos=(-4.68, h, s * 4.05), rot=(0, 0, 90), segments=14, tube_segments=3, **NEON)
            m.dome("Som", silver, r * 0.4, r * 0.3, pos=(-4.7, h, s * 4.05), rot=(0, 0, -90), segments=9, rings=2)

    rbox(m, "Trilho", purple, (1.7, 0.5, 6.4), (-4.9, 0.3, 0), bevel=0.1)
    # os lados: o equalizador, em três turmas que sobem e descem cada uma no seu tempo
    for s in (-1, 1):
        soft(m, "Trilho", purple, (9.7, 1.0, 1.5), (0.35, 0.5, s * 3.3), 0.4, bevel=0.2, segments=1, steps=2)
        rbox(m, "Trilho", ink, (9.0, 0.1, 0.9), (0.35, 1.02, s * 3.3))
        rbox(m, "FioNeon", pink if s < 0 else cyan, (9.0, 0.14, 0.08), (0.35, 0.56, s * 4.06), **NEON)
        for k, (steps, color) in enumerate(((4, pink), (3, cyan), (4, sun), (2, lime), (3, pink), (1, cyan), (2, sun))):
            label = "Barra" + "ABC"[k % 3]
            for q in range(steps + 1):
                rbox(m, label, color, (0.96, 0.44, 0.8), (-3.6 + 1.3 * k, 0.66 + 0.6 * q, s * 3.3), **NEON)
    # o chão de dança: as lajotas que acendem em volta
    tiles = [(-1.2 + 1.75 * k, s * 5.15) for s in (-1, 1) for k in range(4)]
    for k, (x, z) in enumerate(tiles):
        rbox(m, "Lajota", ink, (1.7, 0.2, 1.7), (x, 0.1, z), bevel=0.05)
        rbox(m, "PiscaA" if (k + k // 4) % 2 else "PiscaB", (pink, cyan, sun, lime)[k % 4], (1.36, 0.08, 1.36), (x, 0.22, z), **NEON)
    # a nota musical de cada lado
    for s, x, color in ((-1, -2.6, sun), (1, -2.9, lime)):
        z = s * 5.3
        k = Sub(m, (x, 1.1, z), (0, s * 24, 0))
        for u in (-0.55, 0.65):
            k.sphere("Sobe", color, 0.46, pos=(u - 0.2, 0.1 + 0.1 * u, 0), rot=(0, 0, 24), scale=(1.2, 0.84, 0.8), segments=8, rings=5)
            k.cylinder("Sobe", color, 2.3, 0.12, pos=(u + 0.26, 1.25 + 0.1 * u, 0), segments=5)
        k.prism("Sobe", color, [(-0.42, 2.0), (1.04, 2.26), (1.04, 2.74), (-0.42, 2.48)], 0.3, plane="XY")
    return e.done()


ALL = {1: velha, 2: academia, 3: turbo, 4: tubarao, 5: neon}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
