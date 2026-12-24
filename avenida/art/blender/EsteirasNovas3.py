"""
EsteirasNovas3: as seis últimas esteiras refeitas: 7 pirata, 8 robô, 10 disco voador, 11 ouro, 12 diamante e 14 foguete (as regras, a cópia do lugar
e as formas são do EsteirasNovas.py).

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py EsteirasNovas3"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, GOLD, INK, METAL, NEON, RED, WHITE, rbox  # noqa: E402
from Esteiras import gem, soft, star  # noqa: E402
from EsteirasNovas import Nova, Sub, WOOD, _taper, capsule_between, curve, disc, nail  # noqa: E402

c = lp.rgb


def shape_loft(bm, rings):
    """Um corpo que passa por várias voltas de pontos (todas com a mesma quantidade), fechado nas duas pontas."""
    rows = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])


def shape_cloth(bm, front, thick):
    """Um pano (a vela, a aba do chapéu): a grade de pontos da frente (linhas de pontos) e a mesma grade `thick` para +X, com a beirada fechada."""
    a = [[bm.verts.new(p) for p in row] for row in front]
    b = [[bm.verts.new((x + thick, y, z)) for x, y, z in row] for row in front]
    h, w = len(front), len(front[0])
    for i in range(h - 1):
        for k in range(w - 1):
            bm.faces.new((a[i][k], a[i][k + 1], a[i + 1][k + 1], a[i + 1][k]))
            bm.faces.new((b[i][k], b[i + 1][k], b[i + 1][k + 1], b[i][k + 1]))
    edge = [(0, k) for k in range(w)] + [(i, w - 1) for i in range(1, h)] + [(h - 1, k) for k in range(w - 2, -1, -1)] + [(i, 0) for i in range(h - 2, 0, -1)]
    for (i, k), (j, q) in zip(edge, edge[1:] + edge[:1]):
        bm.faces.new((a[i][k], b[i][k], b[j][q], a[j][q]))


def gear(m, label, color, r, w, pos, plane="ZY", teeth=8, turn=0.0, deep=0.24, **mat):
    """A engrenagem de dentes gordos."""
    line = []
    for k in range(teeth):
        for q, rr in ((-0.32, r * (1 - deep)), (-0.2, r), (0.2, r), (0.32, r * (1 - deep))):
            a = 2 * math.pi * (k + q) / teeth + turn
            line.append((rr * math.cos(a), rr * math.sin(a)))
    m.prism(label, color, line, w, pos=pos, plane=plane, **mat)


# ------------------------------------------------------------------------------------------------------------------------------------------- 7


def pirata():
    """O navio que é o próprio capitão: a proa é a cara, com o tapa-olho, o nariz vermelho, o bigodão, o dente de ouro e a barba de espuma; o chapéu de
    caveira fica em cima do convés e a vela sai do chapéu. A arara mora na aba, o polvo gigante rouba a espada e o baú está transbordando."""
    wood, wood2, plank, dark = c(182, 108, 54), c(156, 88, 44), c(222, 158, 88), c(86, 48, 34)
    hat, red, sail, skin = c(40, 38, 62), c(224, 42, 50), c(255, 246, 226), c(244, 122, 84)
    sea, light, foam = c(26, 126, 214), c(70, 184, 246), c(240, 250, 255)
    y = 5.8
    e = Nova(7, dark, c(120, 78, 46), GOLD, mat=sea, keep=("Casco", "Chapeu", "Tapa", "Caveira"), movers={
        "Bigode": ((-10.6, 2.1, 0), (1, 0, 0)), "Vela": ((-7.6, 8.8, 0), (0, 1, 0)), "Bandeira": ((-7.6, 13.0, 0), (0, 1, 0)), "Arara": ((-8.3, 6.75, 3.75), (1, 0, 0)),
        "Pluma": ((-8.7, 6.3, -3.0), (1, 0, 0)), "Leme": ((-4.4, 3.2, 0), (1, 0, 0)), "Tentaculo": ((-1.6, 0.2, -5.6), (1, 0, 0)), "Tampa": ((-0.7, 1.45, 5.15), (0.5, 0, 0.866)),
        "CanhaoE": ((0, 1.3, -3.9), (0, 0, 1)), "CanhaoD": ((0, 1.3, 3.9), (0, 0, 1)), "OndaA": ((0, 0.4, 0), (1, 0, 0)), "OndaB": ((0, 0.4, 0), (1, 0, 0))})
    m = e.m

    def size(h):
        q = (max(h, 0.0) / 4.65) ** 0.8
        return 2.8 + 0.95 * q, 4.45 + 1.25 * q

    def side(h, t, out=0.0):
        """O ponto do casco na altura h, a `t` graus da frente (-X)."""
        w, f = size(h)
        a = math.radians(t)
        u, v = math.sin(a), math.cos(a)
        return (-4.7 - (f + out) * abs(v) ** 0.8, h, math.copysign(abs(u) ** 0.8, u) * (w + out))

    # o mar, com a espuma em volta
    pool = [(-2.9 + (8.0 + 0.4 * math.sin(6 * a)) * math.cos(a), (6.9 + 0.4 * math.sin(5 * a + 1)) * math.sin(a)) for a in [2 * math.pi * k / 26 for k in range(26)]]
    m.prism("Espuma", foam, [(-2.9 + (u + 2.9) * 1.035, v * 1.045) for u, v in pool], 0.08, pos=(0, 0.04, 0), plane="XZ")
    m.prism("Mar", sea, pool, 0.14, pos=(0, 0.07, 0), plane="XZ")

    # o casco de tábuas, uma por cima da outra
    steps = 6
    for k in range(steps):
        h0, h1 = 0.1 + 0.76 * k, 0.1 + 0.76 * (k + 1)
        rings = [[side(h, t, o) for t in (-90, -78, -64, -50, -36, -22, -8, 8, 22, 36, 50, 64, 78, 90)] for h, o in ((h0, 0.16), (h1, 0.06))]
        m.add("Casco", (wood, wood2, wood, wood2, red, wood)[k], shape_loft, None, "Wood", rings=rings)
        for t in ((-34, 34) if k % 2 else (-12, 12)) if k in (1, 4, 5) else ():
            nail(m, side((h0 + h1) / 2, t, 0.1), "-X", 0.15, GOLD)
    m.tube("Borda", plank, [side(4.75, t, 0.1) for t in range(-90, 91, 18)], 0.27, segments=5, cap_rings=1, **WOOD)
    rnd = lp.random.Random(7)
    for h, t in ((0.55, 48), (1.3, -50), (2.1, 56), (2.8, -62), (4.3, 60), (4.3, -58), (0.5, -30), (2.1, -74)):
        p, q = side(h, t, 0.14), side(h, t + 12, 0.14)
        capsule_between(m, "Veio", dark, p, (q[0], q[1] + rnd.uniform(-0.05, 0.05), q[2]), 0.045, segments=4, rings=1)

    # a cara: o olho arregalado, o tapa-olho com a tira, a sobrancelha, o nariz vermelho e o bigodão
    m.sphere("Olho", WHITE, 1.08, pos=(-9.95, 3.5, -1.42), scale=(0.62, 1, 1), segments=12, rings=7)
    m.sphere("Pupila", INK, 0.55, pos=(-10.51, 3.43, -1.22), scale=(0.4, 1.08, 1), segments=9, rings=5)
    m.sphere("Brilho", WHITE, 0.18, pos=(-10.71, 3.65, -1.4), scale=(0.5, 1, 1), segments=6, rings=4)
    m.sphere("Tapa", INK, 1.14, pos=(-9.89, 3.46, 1.42), scale=(0.62, 0.98, 1.04), segments=12, rings=6)
    m.torus("AroTapa", c(92, 60, 50), 1.12, 0.1, pos=(-9.99, 3.46, 1.42), rot=(0, 0, 90), segments=12, tube_segments=3)
    m.tube("Tira", INK, curve([(-10.4, 4.1, 0.72), (-10.55, 4.5, -0.15), (-10.3, 4.82, -1.0)], None, 2), 0.12, segments=4, cap_rings=1)
    m.tube("Tira", INK, [side(h, t, 0.2) for h, t in ((3.1, 38), (2.95, 50), (2.8, 64), (2.65, 80), (2.6, 90))], 0.12, segments=4, cap_rings=1)
    _taper(m, "Sobrancelha", dark, (-10.72, 4.3, -0.42), (-10.1, 4.86, -2.25), 0.36, 0.2, 7, 2, {})
    m.sphere("Nariz", skin, 0.84, pos=(-10.62, 2.52, 0), scale=(0.96, 0.9, 1.06), segments=12, rings=7)
    m.sphere("Brilho", c(255, 196, 160), 0.2, pos=(-11.2, 2.82, -0.28), scale=(0.5, 0.8, 1), segments=6, rings=4)
    for s in (-1, 1):
        line, wide = curve([(-10.98, 1.9, s * 0.15), (-10.85, 1.76, s * 1.1), (-10.4, 1.62, s * 2.1), (-9.95, 2.3, s * 2.8), (-10.05, 2.95, s * 2.4)], [0.38, 0.46, 0.36, 0.22, 0.08], 2)
        m.tube("Bigode", dark, line, wide, segments=6, cap_rings=1)
    m.prism("Boca", c(70, 22, 34), lp.rounded_outline([(-1.55, 0.35), (1.55, 0.35), (1.55, 1.5), (-1.55, 1.5)], 0.45, 2), 1.0, pos=(-9.8, 0, 0), plane="ZY")
    for k in range(5):
        rbox(m, "Dente", GOLD if k == 3 else WHITE, (0.26, 0.62 - 0.1 * (k in (0, 4)), 0.46), (-10.32, 1.06 + 0.05 * (k in (0, 4)), -1.02 + 0.51 * k), material="Metal" if k == 3 else "")
    # a barba de espuma, na linha da água
    for k in range(7):
        t = -78 + 26 * k
        p = side(0.2, t, 0.25)
        r = (0.72, 0.9, 0.9, 0.7)[min(k, 6 - k)]
        m.sphere("Espuma", foam, r, pos=(p[0], 0.24 + 0.05 * (k % 2), p[2]), scale=(1, 0.74, 1), segments=8, rings=4)
    m.torus("Brinco", GOLD, 0.46, 0.13, pos=(-6.9, 2.9, 3.95), rot=(90, 0, 0), segments=10, tube_segments=3, **METAL)

    # o chapéu de capitão: a copa, as duas abas viradas para cima com o debrum de ouro e a caveira
    def brim(x, bend, k, lean):
        """A aba: { linha de baixo, meio, em cima }, com as pontas para trás."""
        us = (-4.55, -3.9, -3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 3.9, 4.55)
        top = (1.0, 1.42, 1.72, 2.36, 3.15, 3.5, 3.15, 2.36, 1.72, 1.42, 1.0)
        low = (0.72, 0.2, -0.12, -0.3, -0.38, -0.4, -0.38, -0.3, -0.12, 0.2, 0.72)
        rows = []
        for q, puff in ((0.0, 0.0), (0.45, 0.32), (1.0, 0.0)):
            rows.append([(x + bend * (u * k) ** 2 + lean * (a + (b - a) * q) * k - math.copysign(puff, bend), 5.05 + (a + (b - a) * q) * k, u * k) for u, a, b in zip(us, low, top)])
        return rows

    m.dome("Chapeu", hat, 2.0, 2.5, pos=(-7.85, 5.0, 0), scale=(1, 1, 1.42), segments=14, rings=4)
    m.lathe("FitaChapeu", red, [(2.04, 0.0), (1.97, 0.62)], pos=(-7.85, 5.05, 0), scale=(1, 1, 1.42), segments=14)
    for x, bend, k, lean in ((-10.0, 0.085, 1.0, 0.2), (-6.0, -0.075, 0.86, -0.12)):
        rows = brim(x, bend, k, lean)
        m.add("Chapeu" if bend > 0 else "AbaTras", hat, shape_cloth, None, "", front=rows, thick=0.3 if bend > 0 else -0.3)
        m.tube("Debrum", GOLD, [(px + (0.14 if bend > 0 else -0.14), py, pz) for px, py, pz in rows[-1]], 0.17, segments=5, cap_rings=1, **METAL)
    k = Sub(m, (-10.02, 6.95, 0), (0, 0, -11))
    for s in (-1, 1):
        k.capsule("Osso", WHITE, 2.9, 0.16, pos=(0.02, -0.55, 0), rot=(s * 66, 0, 0), segments=6, rings=1)
        for u in (-1, 1):
            for d in (-0.13, 0.13):
                k.sphere("Osso", WHITE, 0.2, pos=(0.0, -0.55 + u * 0.54 + d * 0.9, s * u * 1.27 - d * 0.5 * s * u), segments=5, rings=2)
    k.sphere("Caveira", WHITE, 0.86, pos=(-0.12, 0.2, 0), scale=(0.5, 0.92, 1.06), segments=12, rings=6)
    rbox(k, "Caveira", WHITE, (0.5, 0.56, 0.96), (-0.16, -0.62, 0), bevel=0.12)
    for s in (-1, 1):
        k.sphere("OlhoCaveira", INK, 0.26, pos=(-0.5, 0.18, s * 0.36), scale=(0.4, 1.12, 1), segments=8, rings=5)
        rbox(k, "OlhoCaveira", INK, (0.06, 0.34, 0.07), (-0.42, -0.68, s * 0.17))
    k.prism("OlhoCaveira", INK, [(-0.1, -0.1), (0.1, -0.1), (0.0, 0.12)], 0.1, pos=(-0.53, -0.16, 0), plane="ZY")
    # a pluma na aba
    f = Sub(m, (-8.7, 6.3, -3.0), (0, 0, 0), label="Pluma")
    line, wide = curve([(0, 0, 0), (0.1, 1.2, -0.5), (0.5, 2.3, -1.3), (1.0, 2.9, -2.4), (1.3, 2.6, -3.3)], [0.14, 0.34, 0.44, 0.36, 0.08], 2)
    f.tube("Pluma", red, line, wide, segments=5, cap_rings=1)
    f.tube("Pluma", c(255, 150, 60), [(p[0] - 0.3 * w, p[1] + 0.5 * w, p[2] + 0.2 * w) for p, w in zip(line[1:-1:2], wide[1:-1:2])], 0.12, segments=3, cap_rings=1)

    # o mastro, a vela cheia de vento e a bandeira
    m.cylinder("Mastro", dark, 6.6, 0.3, pos=(-7.6, 10.3, 0), radius2=0.2, segments=8, **WOOD)
    for h, w in ((12.05, 8.2), (8.75, 7.0)):
        capsule_between(m, "Verga", dark, (-7.6, h, -w / 2), (-7.6, h, w / 2), 0.19, segments=5, rings=1)
        for s in (-1, 1):
            m.sphere("Verga", GOLD, 0.27, pos=(-7.6, h, s * w / 2), segments=6, rings=4)
    cols, n = [-3.7, -2.64, -1.58, -0.53, 0.53, 1.58, 2.64, 3.7], 5
    for k, (u0, u1) in enumerate(zip(cols, cols[1:])):
        rows = []
        for i in range(n):
            v = i / (n - 1)
            narrow = 0.84 + 0.16 * v
            rows.append([(-7.95 - 1.5 * math.sin(math.pi * (0.12 + 0.76 * v)) * (1 - (u / 4.7) ** 2) + 0.1, 8.95 + 2.95 * v + 0.16 * (1 - v) * math.cos(u * 0.8), u * narrow) for u in (u0, u1)])
        m.add("Vela", sail if k % 2 else red, shape_cloth, None, "Fabric", front=rows, thick=0.14)
    m.sphere("Mastro", GOLD, 0.34, pos=(-7.6, 13.72, 0), segments=9, rings=6, **METAL)
    rows = [[(-7.6 + 0.26 * math.sin(2.6 * q), h + 0.12 * math.sin(2.2 * q), 0.2 + 1.15 * q) for q in (0.0, 0.7, 1.4, 2.1)] for h in (12.45, 13.5)]
    m.add("Bandeira", hat, shape_cloth, None, "", front=rows, thick=0.1)
    m.sphere("Bandeira", WHITE, 0.36, pos=(-7.42, 13.05, 1.1), scale=(0.75, 1, 1), segments=7, rings=4)
    for d in (-0.14, 0.14):
        m.sphere("Bandeira", INK, 0.1, pos=(-7.68, 13.08, 1.1 + d), segments=4, rings=2)

    # a arara na aba do chapéu
    p = Sub(m, (-8.3, 6.75, 3.75), (0, 18, 0), label="Arara")
    blue, yellow = c(32, 122, 246), c(255, 208, 52)
    p.capsule("Arara", blue, 1.75, 0.55, pos=(0.05, 0.85, 0), rot=(0, 0, -14), radius2=0.46, segments=8, rings=2)
    p.sphere("Arara", yellow, 0.42, pos=(-0.25, 0.72, 0), rot=(0, 0, -14), scale=(1, 1.45, 1), segments=8, rings=4)
    p.sphere("Arara", blue, 0.56, pos=(-0.18, 1.66, 0), segments=8, rings=5)
    p.tube("Arara", INK, [(-0.62, 1.72, 0), (-0.98, 1.64, 0), (-1.02, 1.36, 0)], [0.25, 0.2, 0.04], segments=5, cap_rings=1)
    p.tube("Arara", blue, [(0.35, 0.3, 0), (0.75, -0.6, 0), (0.95, -1.5, 0)], [0.24, 0.2, 0.07], segments=4, cap_rings=1)
    for s in (-1, 1):
        p.sphere("Arara", WHITE, 0.24, pos=(-0.5, 1.76, s * 0.3), scale=(0.8, 1, 0.7), segments=6, rings=3)
        p.sphere("Arara", INK, 0.11, pos=(-0.66, 1.78, s * 0.38), segments=4, rings=3)
        p.sphere("Arara", c(18, 78, 190), 0.56, pos=(0.2, 0.85, s * 0.44), rot=(s * 8, 0, -16), scale=(0.62, 1.2, 0.36), segments=6, rings=3)

    # o painel de quem corre: a tela na parede da cabine, o leme e os lampiões
    soft(m, "Cabine", plank, (0.7, 5.9, 6.0), (-5.15, 4.0, 0), 0.5, plane="ZY", bevel=0.18, segments=1, material="Wood")
    for u in (-2.0, 0.0, 2.0):
        rbox(m, "Veio", dark, (0.06, 3.0, 0.07), (-4.78, 2.6, u))
    e.tela(c(40, 24, 20), GOLD, w=4.9, h=2.4)
    w = Sub(m, (-4.4, 3.2, 0), label="Leme")
    w.torus("Leme", dark, 0.86, 0.16, rot=(0, 0, 90), segments=12, tube_segments=3)
    for k in range(4):
        a = math.pi * k / 4 + 0.2
        capsule_between(w, "Leme", plank, (0, -1.24 * math.sin(a), -1.24 * math.cos(a)), (0, 1.24 * math.sin(a), 1.24 * math.cos(a)), 0.1, segments=4, rings=1)
    w.cylinder("Leme", GOLD, 0.34, 0.3, pos=(0, 0, 0), axis="X", segments=8, **METAL)
    for s in (-1, 1):
        m.capsule("PiscaA" if s < 0 else "PiscaB", c(255, 206, 84), 0.8, 0.32, pos=(-4.55, 7.6, s * 2.8), segments=7, rings=1, **NEON)
        for h in (7.12, 8.08):
            m.cylinder("Lampiao", INK, 0.16, 0.36, pos=(-4.55, h, s * 2.8), segments=7)
        for a in (45, 135, 225, 315):
            m.cylinder("Lampiao", INK, 0.9, 0.05, pos=(-4.55 + 0.34 * math.cos(math.radians(a)), 7.6, s * 2.8 + 0.34 * math.sin(math.radians(a))), segments=3)

    # os costados de tábua, os canhões que recuam, a corda do corrimão, os lampiões da popa e a boia
    for s in (-1, 1):
        for k in range(3):
            soft(m, "Costado", (wood, wood2, red)[k], (10.1, 0.74, 0.9), (0.4, 0.42 + 0.7 * k, s * (3.1 + 0.1 * k)), 0.2, rot=(s * -4, 0, 0), bevel=0.1, segments=1, steps=1, material="Wood")
        soft(m, "Borda", plank, (10.4, 0.34, 1.2), (0.4, 2.3, s * 3.3), 0.3, plane="XZ", bevel=0.12, segments=1, steps=2, material="Wood")
        for x in (-1.9, 2.4):
            rbox(m, "Portinha", dark, (1.3, 1.02, 0.12), (x, 1.14, s * 3.72))
            rbox(m, "Portinha", red, (1.3, 0.9, 0.14), (x, 1.98, s * 4.0), rot=(s * 62, 0, 0), bevel=0.03, material="Wood")
            t = "CanhaoE" if s < 0 else "CanhaoD"
            m.cylinder(t, INK, 1.5, 0.42, pos=(x, 1.14, s * 4.05), axis="Z", segments=9)
            m.cylinder(t, GOLD, 0.24, 0.52, pos=(x, 1.14, s * 4.66), axis="Z", segments=9, **METAL)
            disc(m, "BocaCanhao", c(18, 18, 30), 0.3, (x, 1.14, s * 4.81), "Z" if s > 0 else "-Z", 8)
        for x, h in ((-3.0, 4.2), (-0.4, 3.75), (1.6, 3.35)):
            m.cylinder("Pilar", dark, h - 2.3, 0.15, pos=(x, (h + 2.3) / 2, s * 3.05), segments=6, **WOOD)
            m.sphere("Pilar", GOLD, 0.25, pos=(x, h + 0.08, s * 3.05), segments=6, rings=4, **METAL)
        m.tube("Corda", c(236, 200, 132), curve([(-4.9, 4.5, s * 2.95), (-3.0, 4.1, s * 3.05), (-1.7, 3.62, s * 3.05), (-0.4, 3.66, s * 3.05), (0.6, 3.2, s * 3.05), (1.6, 3.28, s * 3.05)], None, 2), 0.14, segments=5, cap_rings=1, material="Fabric")
        m.capsule("PiscaB" if s < 0 else "PiscaA", c(255, 206, 84), 0.86, 0.34, pos=(5.0, 3.05, s * 3.3), segments=7, rings=1, **NEON)
        for h in (2.55, 3.56):
            m.cylinder("Lampiao", INK, 0.16, 0.4, pos=(5.0, h, s * 3.3), segments=7)
    # as marolas, que vão e voltam na água
    for lab, x, z, k, turn in (("OndaA", -8.9, -5.0, 1.0, 50), ("OndaB", -8.8, 5.1, 1.0, -48), ("OndaA", -4.9, 6.0, 1.05, -6), ("OndaB", 2.6, -5.4, 0.95, -10)):
        o = Sub(m, (x, 0.12, z), (0, turn, 0), label=lab, scale=(k, k, k))
        hump = [(-1.15, 0.0), (-0.75, 0.26), (-0.3, 0.52), (0.2, 0.6), (0.62, 0.42), (0.7, 0.2), (1.15, 0.0)]
        o.prism(lab, light, hump, 0.34, plane="XY")
        o.tube(lab, foam, [(u, v + 0.05, 0) for u, v in hump[1:5]], 0.15, segments=3, cap_rings=1)
    m.torus("Boia", WHITE, 0.6, 0.22, pos=(0.25, 1.35, 3.82), rot=(90, 0, 0), segments=12, tube_segments=5)
    for k in range(4):
        a = math.pi / 2 * k + 0.4
        m.tube("Boia", RED, [(0.25 + 0.6 * math.cos(a + d), 1.35 + 0.6 * math.sin(a + d), 3.82) for d in (-0.2, 0.2)], 0.25, segments=5, cap_rings=1)

    # o baú transbordando, com a tampa que bate
    b = Sub(m, (-1.4, 0.1, 5.75), (0, -30, 0))
    soft(b, "Bau", wood, (2.7, 1.3, 1.7), (0, 0.68, 0), 0.16, plane="XY", bevel=0.08, segments=1, steps=1, material="Wood")
    for u in (-1.05, 1.05):
        rbox(b, "Ferragem", GOLD, (0.3, 1.36, 1.8), (u, 0.68, 0), bevel=0.05, material="Metal")
    b.sphere("Ouro", GOLD, 1.16, pos=(0, 1.2, 0.02), scale=(1.02, 0.52, 0.62), segments=11, rings=5, **METAL)
    for k, (u, h, v, t, z2) in enumerate(((-0.6, 1.72, 0.3, 50, 20), (0.4, 1.8, 0.34, -30, 60), (0.0, 1.78, -0.3, 20, -40), (0.9, 1.5, 0.6, 70, 10), (-0.9, 0.12, 1.5, 6, 0), (1.3, 0.12, 1.3, 0, 4))):
        b.cylinder("Moeda", c(255, 226, 96), 0.12, 0.34, pos=(u, h, v), rot=(t, 0, z2), segments=8, **METAL)
    gem(b, "Rubi", c(255, 50, 90), 0.36, (-0.15, 1.92, 0.24), sides=7, rot=(24, 0, 12))
    gem(b, "Safira", c(60, 200, 255), 0.3, (0.75, 1.76, 0.1), sides=7, rot=(-10, 0, -20))
    t = Sub(b, (0, 1.36, -0.82), (-62, 0, 0), label="Tampa")
    soft(t, "Tampa", wood2, (2.7, 0.8, 1.7), (0, 0.42, 0.84), 0.6, plane="ZY", bevel=0.08, segments=1, steps=2, material="Wood")
    for u in (-1.05, 1.05):
        t.prism("Tampa", GOLD, lp.rounded_outline([(-0.91, -0.46), (0.91, -0.46), (0.91, 0.46), (-0.91, 0.46)], 0.62, 2), 0.3, pos=(u, 0.42, 0.84), plane="ZY", **METAL)
    rbox(t, "Tampa", GOLD, (0.6, 0.6, 0.16), (0, 0.16, 1.76), material="Metal")

    # o tentáculo do polvo gigante, com a espada roubada
    purple, pink = c(148, 72, 214), c(255, 150, 200)
    q = Sub(m, (-1.6, 0, -5.6), label="Tentaculo")
    line, wide = curve([(0, 0.95, 0), (0.35, 1.8, -0.45), (0.0, 3.0, -0.5), (-0.9, 4.3, -0.1), (-2.0, 4.7, 0.25), (-2.7, 4.1, 0.3), (-2.4, 3.4, 0.2)], [1.0, 0.86, 0.7, 0.54, 0.42, 0.3, 0.16], 2)
    q.tube("Tentaculo", purple, line, wide, segments=7, cap_rings=1)
    for k in range(1, len(line) - 4):
        a, b2, w2 = line[k], line[k + 1], wide[k]
        d = (b2[0] - a[0], b2[1] - a[1])
        n = math.hypot(*d) or 1.0
        q.sphere("Tentaculo", pink, 0.36 * w2 + 0.06, pos=(a[0] - w2 * 0.86 * d[1] / n, a[1] + w2 * 0.86 * d[0] / n, a[2]), rot=(0, 0, math.degrees(math.atan2(d[1], d[0])) + 90), scale=(1, 0.5, 1), segments=6, rings=2)
    k = Sub(q, (-2.75, 4.0, 0.3), (0, 0, 24), label="Tentaculo")
    k.prism("Tentaculo", c(226, 234, 246), [(-0.16, 0.5), (0.2, 0.5), (0.26, 1.6), (0.1, 2.6), (-0.42, 3.3), (-0.2, 2.5), (-0.14, 1.5)], 0.12, plane="XY", material="Metal")
    rbox(k, "Tentaculo", GOLD, (1.0, 0.2, 0.5), (0, 0.42, 0), material="Metal")
    k.capsule("Tentaculo", dark, 1.0, 0.13, pos=(0, -0.05, 0), segments=5, rings=1)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.4
        m.sphere("Espuma", foam, 0.46 + 0.1 * (k % 2), pos=(-1.6 + 1.1 * math.cos(a), 0.2, -5.6 + 1.05 * math.sin(a)), scale=(1, 0.6, 1), segments=7, rings=3)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 8


def robo():
    """O robô de corda, de lata: a cara com um olho maior que o outro e a boca de luzinhas que fala, o peito com as engrenagens à mostra e o relógio da força,
    um braço que dá tchau e outro com a chave de boca. Quem corre dá corda nele (a borboleta em cima da tela). Do lado, a torradeira viva e a pilha."""
    teal, deep, cream, orange, ink = c(30, 204, 186), c(14, 132, 130), c(252, 246, 228), c(255, 130, 34), c(38, 46, 68)
    yellow, green, blue, steel = c(255, 222, 66), c(110, 236, 110), c(80, 200, 255), c(176, 188, 210)
    y, bx = 5.8, -7.55
    e = Nova(8, ink, c(40, 60, 78), orange, mat=c(74, 88, 108), keep=("Lata", "Rosto", "Lente"), movers={
        "BracoE": ((-7.4, 5.75, -3.9), (1, 0, 0)), "BracoD": ((-7.4, 5.75, 3.9), (0, 0, 1)), "Chave": ((-5.2, 8.95, 0), (1, 0, 0)), "EngrenaA": ((-10.15, 4.95, -1.5), (1, 0, 0)),
        "EngrenaB": ((-10.15, 3.93, -0.72), (1, 0, 0)), "Ponteiro": ((-10.25, 4.95, 1.3), (1, 0, 0)), "Raio": ((-7.55, 12.05, 0), (0, 1, 0)), "Orelha": ((-7.55, 9.4, 0), (0, 0, 1)),
        "Olhar": ((-9.5, 9.7, 0), (0, 0, 1)), "Queixo": ((-9.2, 7.9, 0), (0, 1, 0)), "Roda": ((-2.7, 0.98, 0), (0, 0, 1)), "RodaT": ((3.3, 0.98, 0), (0, 0, 1)),
        "Torrada": ((-1.8, 2.4, 5.6), (0, 1, 0))})
    m = e.m

    # os pés, as pernas de sanfona e a cintura
    for s in (-1, 1):
        soft(m, "Pe", ink, (3.7, 1.05, 2.4), (-8.6, 0.55, s * 1.75), 0.5, plane="XZ", bevel=0.3, segments=1, steps=2)
        soft(m, "Biqueira", orange, (1.3, 0.72, 2.5), (-9.95, 0.5, s * 1.75), 0.5, plane="XZ", bevel=0.26, segments=1, steps=2)
        m.lathe("Sanfona", steel, [(0.52, 1.0), (0.8, 1.2), (0.52, 1.42), (0.8, 1.64), (0.52, 1.86), (0.8, 2.08), (0.52, 2.3)], pos=(-7.9, 0, s * 1.75), segments=10)
    # a lata do corpo, com as cintas e os rebites
    fat = (0.76, 1, 1.1)
    m.lathe("Lata", teal, [(0.0, 2.25), (2.5, 2.25), (3.0, 2.6), (3.16, 3.3), (3.16, 5.7), (2.86, 6.5), (2.1, 6.95), (0.0, 7.0)], pos=(bx, 0, 0), scale=fat, segments=18)
    for h in (3.05, 6.0):
        m.lathe("Cinta", cream, [(3.02, h - 0.22), (3.27, h - 0.1), (3.27, h + 0.1), (3.02, h + 0.22)], pos=(bx, 0, 0), scale=fat, segments=18)
        for a in (122, 238, 98, 262):
            t = math.radians(a)
            m.sphere("Rebite", GOLD, 0.14, pos=(bx + 3.27 * fat[0] * math.cos(t), h, 3.27 * fat[2] * math.sin(t)), segments=5, rings=2, **METAL)

    # o peito: a chapa, a janela das engrenagens, o relógio da força e os botões
    soft(m, "Chapa", cream, (0.7, 3.0, 5.0), (-9.75, 4.52, 0), 0.6, plane="ZY", bevel=0.16, segments=1)
    m.cylinder("Janela", ink, 0.14, 1.16, pos=(-10.08, 4.52, -1.2), axis="X", segments=16)
    m.torus("AroJanela", orange, 1.18, 0.15, pos=(-10.14, 4.52, -1.2), rot=(0, 0, 90), segments=16, tube_segments=3)
    gear(m, "EngrenaA", yellow, 0.72, 0.18, (-10.2, 4.95, -1.5), teeth=7, **METAL)
    m.cylinder("EngrenaA", RED, 0.3, 0.2, pos=(-10.2, 4.95, -1.5), axis="X", segments=6)
    gear(m, "EngrenaB", blue, 0.54, 0.18, (-10.2, 3.93, -0.72), teeth=6, **METAL)
    m.cylinder("EngrenaB", RED, 0.3, 0.16, pos=(-10.2, 3.93, -0.72), axis="X", segments=6)
    m.cylinder("Relogio", WHITE, 0.16, 0.86, pos=(-10.12, 4.95, 1.3), axis="X", segments=16)
    m.torus("AroJanela", orange, 0.88, 0.13, pos=(-10.16, 4.95, 1.3), rot=(0, 0, 90), segments=14, tube_segments=3)
    for k, color in enumerate((green, yellow, orange, RED)):
        a0, a1 = math.radians(200 - 55 * k), math.radians(200 - 55 * (k + 1))
        m.prism("Marca", color, [(0.5 * math.cos(a0), 0.5 * math.sin(a0)), (0.76 * math.cos(a0), 0.76 * math.sin(a0)), (0.76 * math.cos((a0 + a1) / 2), 0.76 * math.sin((a0 + a1) / 2)), (0.76 * math.cos(a1), 0.76 * math.sin(a1)), (0.5 * math.cos(a1), 0.5 * math.sin(a1))],
                0.06, pos=(-10.22, 4.95, 1.3), plane="ZY")
    n = Sub(m, (-10.28, 4.95, 1.3), (20, 0, 0), label="Ponteiro")
    n.prism("Ponteiro", ink, [(-0.09, -0.14), (0.09, -0.14), (0.02, 0.66), (-0.02, 0.66)], 0.07, plane="ZY")
    n.cylinder("Ponteiro", RED, 0.14, 0.13, axis="X", segments=8)
    for k, (color, lab) in enumerate(((RED, "PiscaA"), (yellow, "PiscaB"), (green, "PiscaA"))):
        m.dome(lab, color, 0.25, 0.2, pos=(-10.1, 3.55, 0.65 + 0.65 * k), rot=(0, 0, 90), segments=8, rings=1, **NEON)

    # os ombros e os braços de sanfona, com as garras
    def claw(b, lab, pos, rot):
        """A garra de lata: o punho e os dois dedos gordos."""
        g = Sub(b, pos, rot, label=lab)
        g.cylinder(lab, cream, 0.7, 0.62, pos=(0, 0.1, 0), radius2=0.74, segments=9)
        g.sphere(lab, orange, 0.62, pos=(0, 0.52, 0), scale=(1, 0.7, 1), segments=8, rings=4)
        for d in (-1, 1):
            g.tube(lab, orange, [(0, 0.6, d * 0.3), (0, 1.05, d * 0.76), (0, 1.62, d * 0.72), (0, 1.98, d * 0.3)], [0.3, 0.31, 0.27, 0.14], segments=5, cap_rings=1)

    for s, lab, path in ((-1, "BracoE", [(-7.4, 5.75, -3.9), (-7.7, 5.6, -5.0), (-7.9, 6.5, -5.8), (-7.9, 7.6, -5.75)]), (1, "BracoD", [(-7.4, 5.75, 3.9), (-7.1, 4.6, 4.9), (-7.5, 3.6, 5.1), (-8.1, 3.45, 4.95)])):
        m.sphere("Ombro", orange, 0.98, pos=(-7.4, 5.75, s * 3.65), scale=(1, 1, 0.9), segments=11, rings=6)
        line = curve(path, None, 2)
        m.tube(lab, ink, line, 0.36, segments=5, cap_rings=1)
        for k in range(1, len(line) - 1):
            p, q = line[k - 1], line[k + 1]
            d = [b - a for a, b in zip(p, q)]
            nn = math.sqrt(sum(v * v for v in d))
            yaw, pitch = math.degrees(math.atan2(d[0], d[2])), math.degrees(math.acos(max(-1, min(1, d[1] / nn))))
            m.cylinder(lab, deep if k % 2 else teal, 0.36, 0.56, pos=line[k], rot=(pitch, yaw, 0), segments=8)
        if s < 0:
            claw(m, lab, (-7.9, 7.7, -5.75), (0, 0, 0))
        else:
            claw(m, lab, (-8.15, 3.45, 4.95), (0, 0, 78))
            w = Sub(m, (-9.55, 3.95, 4.9), (0, 0, 6), label=lab)
            w.prism(lab, steel, [(-0.24, -1.5), (0.24, -1.5), (0.24, 1.4), (-0.24, 1.4)], 0.28, plane="XY", **METAL)
            for h, up in ((1.7, 1), (-1.75, -1)):
                w.prism(lab, steel, [(u, h + up * v) for u, v in ((-0.36, -0.46), (0.36, -0.46), (0.62, 0.0), (0.54, 0.66), (0.22, 0.62), (0.2, 0.06), (-0.2, 0.06), (-0.22, 0.62), (-0.54, 0.66), (-0.62, 0.0))], 0.34, plane="XY", **METAL)

    # o pescoço de mola e a cabeça de lata
    m.lathe("Mola", steel, [(0.8, 6.9), (1.1, 7.08), (0.8, 7.28), (1.1, 7.48), (0.8, 7.7), (1.1, 7.9)], pos=(bx, 0, 0), segments=12)
    soft(m, "Cabeca", cream, (3.4, 3.3, 5.1), (bx, 9.45, 0), 1.05, plane="ZY", bevel=0.75)
    soft(m, "Rosto", ink, (0.5, 1.95, 4.4), (-9.12, 9.75, 0), 0.8, plane="ZY", bevel=0.14, segments=1)
    for s, rr in ((-1, 1.02), (1, 0.78)):
        z = s * 1.02 - 0.12
        m.cylinder("AroOlho", CHROME, 0.5, rr, pos=(-9.35, 9.78, z), axis="X", segments=14, **METAL)
        m.dome("Lente", yellow if s < 0 else c(255, 236, 130), rr * 0.8, 0.3, pos=(-9.56, 9.78, z), rot=(0, 0, 90), segments=12, rings=2, **NEON)
        m.sphere("Olhar", ink, rr * 0.4, pos=(-9.84, 9.74, z + s * -0.1), scale=(0.45, 1.1, 1), segments=8, rings=4)
        m.sphere("Olhar", WHITE, rr * 0.14, pos=(-10.0, 9.74 + rr * 0.2, z + s * -0.1 - rr * 0.14), scale=(0.5, 1, 1), segments=5, rings=3)
        m.dome("Palpebra", teal, rr * 1.1, rr * 1.05, pos=(-9.4, 9.86, z), rot=(6 if s < 0 else -16, 0, -24 if s < 0 else -8), scale=(0.72, 1, 1), segments=12, rings=3)
        # a sobrancelha de barra de ferro
        rbox(m, "Sobrancelha", orange, (0.34, 0.34, 1.7), (-9.55, 11.2 if s < 0 else 10.92, s * 1.2), rot=(9 if s < 0 else -12, 0, 0), bevel=0.1)
        # as orelhas de engrenagem, com a tampa
        gear(m, "Orelha", orange, 1.05, 0.5, (bx, 9.4, s * 2.8), plane="XY", teeth=8, **METAL)
        m.cylinder("Orelha", deep, 0.8, 0.56, pos=(bx, 9.4, s * 2.85), axis="Z", segments=8)
        m.sphere("Orelha", yellow, 0.36, pos=(bx, 9.4, s * 3.25), segments=7, rings=3)
        # os dois pinos da faísca
        m.cylinder("Pino", steel, 1.0, 0.13, pos=(bx, 11.4, s * 1.15), segments=6, **METAL)
        m.sphere("Pino", RED, 0.38, pos=(bx, 12.05, s * 1.15), segments=8, rings=5)
        m.cylinder("Pino", ink, 0.24, 0.42, pos=(bx, 11.05, s * 1.15), segments=8)
    zig = [(-0.85, 0.0), (-0.45, 0.4), (-0.2, -0.24), (0.15, 0.36), (0.4, -0.3), (0.85, 0.0)]
    m.tube("Raio", c(190, 244, 255), [(bx, 12.05 + v, u) for u, v in zig], 0.12, segments=3, cap_rings=1, **NEON)
    # a boca de luzinhas e o queixo
    soft(m, "Boca", ink, (0.4, 0.95, 3.2), (-9.18, 8.42, 0), 0.36, plane="ZY", bevel=0.1, segments=1, steps=2)
    for k, h in enumerate((0.34, 0.6, 0.46, 0.7, 0.4, 0.56, 0.3)):
        rbox(m, "PiscaA" if k % 2 else "PiscaB", (green, yellow, orange)[(k * 2) % 3], (0.14, h, 0.28), (-9.42, 8.42, -1.2 + 0.4 * k), **NEON)
    rbox(m, "Queixo", teal, (1.5, 0.62, 3.0), (-8.85, 7.72, 0), bevel=0.2)

    # a borboleta da corda, em cima da tela: quem corre dá corda
    m.cylinder("Chave", steel, 1.4, 0.26, pos=(-5.2, 8.95, 0), axis="X", segments=7, **METAL)
    b = Sub(m, (-4.6, 8.95, 0), (38, 0, 0), label="Chave")
    for s in (-1, 1):
        b.torus("Chave", GOLD, 0.62, 0.3, pos=(0, 0, s * 0.95), rot=(0, 0, 90), scale=(1.12, 1, 1), segments=11, tube_segments=4, **METAL)
    b.prism("Chave", GOLD, [(-0.62, -0.42), (0.62, -0.42), (0.62, 0.42), (-0.62, 0.42)], 0.46, plane="ZY", **METAL)

    # o painel de quem corre: a tela, as luzes e a tomada
    soft(m, "Painel", deep, (0.8, 6.2, 5.9), (-5.3, 4.0, 0), 0.9, plane="ZY", bevel=0.2, segments=1)
    e.tela(c(16, 32, 44), cream, w=4.9, h=2.4)
    for k in range(4):
        m.sphere("PiscaA" if k % 2 else "PiscaB", (orange, yellow, green, blue)[k], 0.24, pos=(-4.86, 3.85, -1.2 + 0.8 * k), scale=(0.6, 1, 1), segments=7, rings=3, **NEON)
    soft(m, "Grade", ink, (0.16, 1.3, 3.2), (-4.88, 2.45, 0), 0.3, plane="ZY", bevel=0.05, segments=1, steps=2)
    for k in range(3):
        rbox(m, "Grade", steel, (0.12, 0.16, 2.7), (-4.76, 2.08 + 0.37 * k, 0), material="Metal")

    # os lados: a esteira de tanque, com as rodas que giram, o para-lama e o corrimão
    for s in (-1, 1):
        z = s * 3.35
        soft(m, "Trilho", ink, (9.6, 1.95, 1.1), (0.3, 0.98, z), 0.96, bevel=0.08, segments=1)
        for k in range(7):
            rbox(m, "Elo", steel, (0.62, 0.2, 1.3), (-3.3 + 1.2 * k, 1.98, z), material="Metal")
        for x, sx in ((5.1, 1),):
            for a in (0, 42):
                t = math.radians(a)
                rbox(m, "Elo", steel, (0.2, 0.5, 1.3), (x + sx * (0.95 * math.cos(t) - 0.95), 0.98 + 0.97 * math.sin(t), z), rot=(0, 0, sx * a), material="Metal")
        for x, lab in ((-2.7, "Roda"), (0.3, "RodaMeio"), (3.3, "RodaT")):
            m.cylinder(lab, orange if lab != "RodaMeio" else teal, 0.24, 0.74, pos=(x, 0.98, s * 3.95), axis="Z", segments=11)
            if lab != "RodaMeio":
                for k in range(3):
                    a = 2 * math.pi / 3 * k + 0.4
                    m.cylinder(lab, ink, 0.1, 0.19, pos=(x + 0.44 * math.cos(a), 0.98 + 0.44 * math.sin(a), s * 4.06), axis="Z", segments=4)
            m.cylinder(lab, CHROME, 0.2, 0.2, pos=(x, 0.98, s * 4.1), axis="Z", segments=6)
        soft(m, "Paralama", teal, (9.3, 0.34, 1.6), (0.2, 2.35, z), 0.4, plane="XZ", bevel=0.12, segments=1, steps=2)
        rbox(m, "Faixa", orange, (8.4, 0.12, 0.3), (0.2, 2.53, z))
        m.tube("Corrimao", CHROME, [(-4.95, 4.3, s * 2.95), (-2.4, 3.95, s * 3.1), (0.4, 3.8, s * 3.1), (1.2, 3.3, s * 3.1), (1.3, 2.4, s * 3.1)], 0.18, segments=6, cap_rings=1, **METAL)
        capsule_between(m, "Punho", orange, (-2.3, 3.96, s * 3.1), (0.1, 3.82, s * 3.1), 0.29, segments=6)
        rbox(m, "PiscaB" if s < 0 else "PiscaA", RED, (0.2, 0.4, 0.9), (4.88, 2.35, z), **NEON)

    # a torradeira viva, com a torrada que pula
    t = Sub(m, (-1.8, 0, 5.6), (0, -24, 0))
    soft(t, "Torradeira", c(222, 230, 244), (2.7, 1.8, 1.5), (0, 1.45, 0), 0.6, bevel=0.26, segments=1, steps=3, material="Metal")
    soft(t, "BaseTorra", RED, (2.8, 0.34, 1.6), (0, 0.6, 0), 0.4, plane="XZ", bevel=0.1, segments=1, steps=2)
    for u in (-0.9, 0.9):
        for v in (-0.45, 0.45):
            t.cylinder("PeTorra", ink, 0.5, 0.15, pos=(u, 0.25, v), segments=5)
    for s in (-1, 1):
        t.sphere("OlhoTorra", WHITE, 0.4, pos=(-0.05 + s * 0.46, 1.62, 0.72), scale=(1, 1.1, 0.5), segments=9, rings=5)
        t.sphere("PupilaTorra", INK, 0.2, pos=(-0.08 + s * 0.42, 1.6, 0.9), scale=(1, 1.1, 0.5), segments=6, rings=4)
    t.tube("Sorriso", INK, [(-0.45, 1.14, 0.77), (-0.05, 0.98, 0.79), (0.35, 1.14, 0.77)], 0.07, segments=4, cap_rings=1)
    rbox(t, "Alavanca", RED, (0.3, 0.24, 0.5), (1.42, 1.7, 0), bevel=0.06)
    for v, up in ((-0.3, 0.0), (0.3, 0.34)):
        bread = lp.rounded_outline([(-0.62, 0.0), (0.62, 0.0), (0.72, 1.1), (-0.72, 1.1)], 0.3, 1)
        t.prism("Torrada", c(196, 122, 58), bread, 0.28, pos=(0, 1.9 + up, v), plane="XY")
        t.prism("Torrada", c(255, 214, 140), [(u * 0.76, 0.14 + w * 0.76) for u, w in bread], 0.32, pos=(0, 1.9 + up, v), plane="XY")
    m.tube("Fio", ink, curve([(-0.5, 0.5, 5.0), (0.5, 0.12, 4.9), (1.6, 0.12, 5.4), (2.5, 0.12, 5.0)], None, 2), 0.1, segments=5, cap_rings=1)

    # a pilha gigante, a almotolia e os parafusos no chão
    m.cylinder("Pilha", ink, 1.5, 0.82, pos=(-1.2, 0.76, -5.6), segments=12)
    m.cylinder("Pilha", yellow, 0.95, 0.83, pos=(-1.2, 1.95, -5.6), segments=12)
    m.cylinder("Pilha", steel, 0.2, 0.7, pos=(-1.2, 2.5, -5.6), segments=10, **METAL)
    m.cylinder("Pilha", steel, 0.34, 0.3, pos=(-1.2, 2.72, -5.6), segments=7, **METAL)
    m.prism("PiscaA", green, [(0.12, 0.62), (-0.34, -0.06), (-0.04, -0.06), (-0.16, -0.62), (0.34, 0.1), (0.04, 0.1), (0.3, 0.62)], 0.1, pos=(-1.2, 0.8, -6.42), plane="XY", **NEON)
    m.lathe("Almotolia", RED, [(0.62, 0.0), (0.66, 0.62), (0.2, 1.1), (0.0, 1.14)], pos=(-3.4, 0.02, -5.6), segments=12)
    m.tube("Almotolia", CHROME, [(-3.4, 1.0, -5.6), (-3.55, 1.6, -5.62), (-4.2, 2.1, -5.7)], [0.13, 0.1, 0.05], segments=5, cap_rings=1, **METAL)
    m.sphere("Oleo", c(50, 44, 60), 0.18, pos=(-4.35, 1.75, -5.72), scale=(0.8, 1.3, 0.8), segments=6, rings=4)
    for k, (x, z, a) in enumerate(((1.5, -5.2, 20), (2.6, -5.7, 70), (-4.4, 5.6, 40))):
        q = Sub(m, (x, 0.24, z), (90, a, 0))
        q.cylinder("Parafuso", steel, 0.3, 0.4, pos=(0, 0.45, 0), segments=6, **METAL)
        q.cylinder("Parafuso", c(140, 152, 178), 0.9, 0.18, pos=(0, -0.1, 0), segments=6, **METAL)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 10


def tuft(m, x, z, k=1.0, turn=0.0, color=c(74, 172, 62)):
    """Uma moitinha de capim: três folhas gordas."""
    for a, h in ((-26, 0.62), (4, 0.92), (30, 0.7)):
        s = Sub(m, (x, 0.05, z), (0, turn, a))
        s.lathe("Capim", color, [(0.17 * k, 0.0), (0.2 * k, 0.3 * h * k), (0.0, h * k)], segments=4)


def ovni():
    """O disco voador levando a vaca: o ET de três calombos acena da cabine aberta, a vaca sobe pelo raio verde com a cara de susto virada para a praça, e a
    galinha astronauta espera a vez em cima do caixote. As luzes da beirada correm em volta do disco."""
    hull, shade, deep, violet, green = c(206, 212, 240), c(150, 156, 204), c(62, 46, 118), c(126, 86, 220), c(132, 255, 112)
    skin, skin2, pink, yellow, cyan = c(124, 220, 86), c(84, 178, 62), c(255, 92, 190), c(255, 222, 80), c(126, 232, 255)
    y, cx, cy, tilt = 5.8, -7.0, 8.7, 11
    e = Nova(10, deep, c(56, 44, 98), green, mat=c(66, 52, 116), keep=("Disco", "Cupula"), movers={
        "Aro": ((cx, cy, 0), (-0.19, 0.98, 0)), "Et": ((-7.6, 10.4, 0), (1, 0, 0)), "Tchau": ((-7.3, 10.1, -1.0), (1, 0, 0)), "Vaca": ((-8.5, 3.4, 0), (0, 1, 0)),
        "AnelA": ((-8.2, 1.9, 0), (0, 1, 0)), "AnelB": ((-8.2, 5.4, 0), (0, 1, 0)), "Alavanca": ((-4.5, 3.6, 1.4), (0, 0, 1))})
    m = e.m

    # o disco, inclinado para a praça: o casco, a barriga, a beirada com as luzes que correm e o olho do raio
    d = Sub(m, (cx, cy, 0), (0, 0, tilt))
    d.lathe("Disco", hull, [(4.42, -0.16), (4.52, 0.1), (4.3, 0.34), (3.0, 0.92), (2.35, 1.08), (2.2, 0.7), (0.0, 0.66)], segments=24, **METAL)
    d.lathe("Barriga", violet, [(0.0, -1.5), (1.7, -1.42), (3.0, -0.86), (4.36, -0.2)], segments=24)
    d.torus("Friso", yellow, 4.5, 0.17, pos=(0, 0.02, 0), segments=24, tube_segments=4)
    d.torus("BordaCabine", deep, 2.3, 0.24, pos=(0, 1.08, 0), segments=18, tube_segments=5)
    for k in range(9):
        a = 2 * math.pi * (k + 0.5) / 9
        d.cylinder("Aro", (yellow, pink, cyan)[k % 3], 0.3, 0.42, pos=(3.55 * math.cos(a), 0.78, 3.55 * math.sin(a)), radius2=0.27, segments=8, **NEON)
    for k in range(6):  # os gomos da barriga
        a = 2 * math.pi * (k + 0.5) / 6
        d.dome("Gomo", shade, 0.55, 0.4, pos=(2.7 * math.cos(a), -0.86, 2.7 * math.sin(a)), rot=(180, 0, 0), segments=8, rings=1)
    d.cylinder("Canhao", deep, 0.5, 1.35, pos=(0, -1.6, 0), radius2=1.6, segments=16)
    d.dome("OlhoRaio", green, 1.1, 0.42, pos=(0, -1.82, 0), rot=(180, 0, 0), segments=14, rings=2, **NEON)

    # a cúpula aberta para trás, com o forro de botões
    lid = Sub(d, (0.95, 1.35, 0), (0, 0, -58))
    lid.dome("Cupula", cyan, 2.32, 2.0, segments=18, rings=5)
    lid.torus("BordaCabine", deep, 2.32, 0.2, segments=18, tube_segments=4)
    lid.cylinder("Forro", deep, 0.12, 2.24, pos=(0, -0.04, 0), segments=18)

    # o ET: o macacão, a cabeça de três calombos, os olhões e o sorriso
    t = Sub(d, (-0.35, 0, 0), label="Et")
    t.sphere("Et", violet, 1.12, pos=(0.0, 1.35, 0), scale=(0.85, 1, 1.12), segments=9, rings=5)
    t.torus("Et", yellow, 0.62, 0.2, pos=(-0.1, 2.12, 0), segments=9, tube_segments=3)
    t.sphere("Et", skin, 1.72, pos=(-0.3, 3.42, 0), scale=(0.94, 0.92, 1.22), segments=14, rings=8)
    for v, w, r in ((-1.05, 4.66, 0.5), (0.0, 4.98, 0.58), (1.05, 4.66, 0.5)):
        t.dome("Et", skin2, r, r * 1.05, pos=(-0.32, w - 0.05, v), rot=(v * 24, 0, 0), segments=10, rings=2)
    for s in (-1, 1):
        t.sphere("Et", INK, 0.74, pos=(-1.68, 3.52, s * 0.88), rot=(s * 24, 0, 10), scale=(0.42, 1.12, 0.86), segments=10, rings=6)
        t.sphere("Et", WHITE, 0.24, pos=(-1.98, 3.94, s * 0.88 - 0.2), scale=(0.5, 1, 1), segments=6, rings=3)
        t.sphere("Et", WHITE, 0.12, pos=(-1.99, 3.22, s * 0.88 + 0.16), scale=(0.5, 1, 1), segments=4, rings=2)
        t.sphere("Et", c(255, 140, 150), 0.24, pos=(-1.55, 2.76, s * 1.32), scale=(0.4, 0.7, 1), segments=6, rings=2)
    t.tube("Et", c(40, 92, 40), [(-1.74, 2.8, -0.5), (-1.88, 2.52, -0.24), (-1.88, 2.52, 0.24), (-1.74, 2.8, 0.5)], 0.1, segments=3, cap_rings=1)
    # a mão que dá tchau e a mão no painel
    h = Sub(d, (-0.7, 1.7, -1.0), label="Tchau")
    h.tube("Tchau", violet, curve([(0, 0, 0), (-0.35, 0.1, -1.0), (-0.45, 0.9, -1.75)], None, 2), 0.32, segments=5, cap_rings=1)
    h.sphere("Tchau", skin, 0.42, pos=(-0.45, 1.32, -1.95), segments=7, rings=4)
    for q in (-1, 0, 1):
        h.tube("Tchau", skin, [(-0.45, 1.45, -1.95 + 0.16 * q), (-0.48, 2.06 - 0.1 * abs(q), -1.95 + 0.52 * q)], [0.15, 0.13], segments=4, cap_rings=1)
        h.sphere("Tchau", skin2, 0.26, pos=(-0.48, 2.18 - 0.1 * abs(q), -1.95 + 0.6 * q), segments=6, rings=4)
    d.tube("Braco", violet, curve([(-0.9, 1.7, 1.0), (-1.5, 1.6, 1.7), (-2.1, 1.35, 1.5)], None, 2), 0.32, segments=6, cap_rings=1)
    for q in (-1, 0, 1):
        d.tube("MaoEt", skin, [(-2.1, 1.42, 1.5 + 0.3 * q), (-2.6, 1.14, 1.5 + 0.42 * q)], [0.2, 0.15], segments=4, cap_rings=1)
        d.sphere("MaoEt", skin2, 0.25, pos=(-2.7, 1.1, 1.5 + 0.44 * q), segments=6, rings=4)
    for s in (-1, 1):  # as antenas do disco
        d.tube("Haste", shade, [(2.5, 0.9, s * 2.2), (3.0, 2.3, s * 2.5)], 0.1, segments=5, cap_rings=1, **METAL)
        d.sphere("PiscaA" if s < 0 else "PiscaB", pink, 0.36, pos=(3.05, 2.5, s * 2.52), segments=7, rings=4, **NEON)

    # o raio: os anéis de luz, a marca na plantação e o capim
    m.cylinder("Pasto", c(104, 196, 78), 0.16, 3.0, pos=(-8.2, 0.08, 0), segments=20)
    m.torus("Marca", green, 2.35, 0.12, pos=(-8.2, 0.18, 0), scale=(1, 0.7, 1), segments=20, tube_segments=3, **NEON)
    m.cylinder("Marca", c(214, 255, 190), 0.1, 1.5, pos=(-8.2, 0.16, 0), segments=16, **NEON)
    for lab, h2, r in (("AnelA", 1.55, 2.1), ("AnelB", 5.7, 1.62)):
        m.torus(lab, green, r, 0.14, pos=(-8.2, h2, 0), segments=16, tube_segments=3, **NEON)
    for x, z, k, a in ((-10.4, 1.7, 1.0, 10), (-10.1, -2.1, 1.1, 70), (-7.9, 2.9, 0.9, 40), (-8.7, -2.9, 0.8, 120)):
        tuft(m, x, z, k, a)

    # a vaca, com a cara de susto
    v = Sub(m, (-8.35, 3.35, 0), (0, 0, -10), label="Vaca")
    v.sphere("Vaca", WHITE, 1.2, pos=(0.35, 0, 0), scale=(1.3, 0.96, 1.02), segments=11, rings=6)
    for u, w, q, r in ((0.7, 0.82, 0.5, 0.62), (0.3, 0.2, -1.06, 0.6), (1.2, -0.1, 0.95, 0.5)):
        v.sphere("Vaca", INK, r, pos=(u, w, q), scale=(1, 0.8 if w > 0.5 else 1, 0.42 if abs(q) > 0.6 else 1), segments=7, rings=3)
    v.sphere("Vaca", WHITE, 0.86, pos=(-1.35, 0.85, 0), scale=(0.9, 1, 0.98), segments=10, rings=5)
    v.sphere("Vaca", INK, 0.46, pos=(-1.62, 1.22, 0.5), scale=(0.7, 1.1, 0.8), segments=6, rings=3)
    v.sphere("Vaca", c(255, 160, 178), 0.66, pos=(-2.02, 0.5, 0), scale=(0.72, 0.72, 1.14), segments=8, rings=4)
    v.sphere("Vaca", c(120, 30, 48), 0.26, pos=(-2.42, 0.22, 0), scale=(0.5, 0.9, 1.1), segments=6, rings=3)
    for s in (-1, 1):
        v.sphere("Vaca", c(176, 74, 98), 0.11, pos=(-2.44, 0.66, s * 0.28), segments=4, rings=2)
        v.sphere("Vaca", WHITE, 0.36, pos=(-1.98, 1.36, s * 0.38), scale=(0.7, 1.15, 1), segments=8, rings=4)
        v.sphere("Vaca", INK, 0.15, pos=(-2.21, 1.38, s * 0.36), segments=5, rings=2)
        v.sphere("Vaca", c(255, 160, 178), 0.4, pos=(-1.1, 1.2, s * 1.05), rot=(s * 20, 0, 0), scale=(0.4, 0.55, 1.1), segments=5, rings=2)
        v.tube("Vaca", c(250, 226, 160), [(-1.2, 1.55, s * 0.4), (-1.25, 2.0, s * 0.68), (-1.3, 2.32, s * 0.56)], [0.18, 0.14, 0.05], segments=4, cap_rings=1)
        for x0, x1 in ((-0.4, -1.15), (1.2, 2.0)):
            v.tube("Vaca", WHITE, [(x0, -0.6, s * 0.62), (x1, -1.35, s * 1.2)], [0.36, 0.28], segments=6, cap_rings=1)
            v.sphere("Vaca", INK, 0.34, pos=(x1 + (x1 - x0) * 0.2, -1.52, s * 1.32), segments=6, rings=3)
    v.sphere("Vaca", c(255, 160, 178), 0.46, pos=(0.95, -1.02, 0), scale=(1.1, 0.7, 1), segments=6, rings=3)
    v.tube("Vaca", WHITE, [(1.8, 0.35, 0), (2.35, 0.9, 0.2), (2.3, 1.6, 0.4)], 0.1, segments=4, cap_rings=1)
    v.sphere("Vaca", INK, 0.24, pos=(2.3, 1.8, 0.45), segments=5, rings=3)
    v.sphere("Vaca", GOLD, 0.26, pos=(-1.2, -0.12, 0), segments=5, rings=3, **METAL)

    # o painel de quem corre: a tela, as estrelas, o planeta e a alavanca do raio
    soft(m, "Painel", violet, (0.9, 6.5, 5.9), (-5.35, 4.1, 0), 1.0, plane="ZY", bevel=0.22, segments=1)
    soft(m, "Janela", c(30, 24, 64), (0.14, 4.9, 4.4), (-5.84, 3.9, 0), 0.8, plane="ZY", bevel=0.04, segments=1, steps=2)
    for h2, z, r in ((5.4, -1.5, 0.34), (3.2, -1.7, 0.26), (4.9, 1.6, 0.4), (2.4, 1.5, 0.28)):
        m.prism("Estrela", yellow, star(r, 0.45, 4), 0.12, pos=(-5.94, h2, z), plane="ZY")
    for s in (-1, 1):
        m.tube("Cano", shade, curve([(-5.3, 6.6, s * 2.3), (-5.5, 7.4, s * 2.7), (-5.9, 8.0, s * 2.2)], None, 2), 0.34, segments=7, cap_rings=1, **METAL)
    e.tela(c(22, 18, 46), green, w=4.9, h=2.4)
    soft(m, "Mesa", deep, (0.5, 1.3, 4.4), (-4.85, 3.4, 0), 0.4, plane="ZY", bevel=0.12, segments=1, steps=2)
    for k in range(4):
        m.cylinder("PiscaA" if k % 2 else "PiscaB", (green, pink, yellow, cyan)[k], 0.16, 0.27, pos=(-4.54, 3.4, -1.55 + 0.66 * k), rot=(0, 0, -90), radius2=0.18, segments=8, **NEON)
    a = Sub(m, (-4.6, 3.3, 1.4), (0, 0, -24), label="Alavanca")
    a.cylinder("Alavanca", CHROME, 1.0, 0.1, pos=(0, 0.5, 0), segments=6, **METAL)
    a.sphere("Alavanca", RED, 0.3, pos=(0, 1.08, 0), segments=7, rings=4)
    m.sphere("Planeta", c(255, 150, 70), 0.62, pos=(-4.86, 1.9, -1.5), scale=(0.4, 1, 1), segments=11, rings=6)
    m.torus("Planeta", yellow, 0.9, 0.1, pos=(-4.8, 1.9, -1.5), rot=(24, 0, 90), scale=(1, 1, 0.42), segments=14, tube_segments=3)
    for h2, z, r in ((2.3, 0.2, 0.3), (1.5, 0.9, 0.2), (2.1, 1.9, 0.24)):
        m.prism("Estrela", yellow, star(r, 0.45, 4), 0.14, pos=(-4.86, h2, z), plane="ZY")

    # os lados: as cápsulas roxas com as luzes em fila, o corrimão e o jato azul atrás
    for s in (-1, 1):
        z = s * 3.3
        soft(m, "Trilho", violet, (9.6, 1.7, 1.4), (0.2, 0.9, z), 0.8, bevel=0.24, segments=1)
        soft(m, "Tampo", hull, (8.6, 0.3, 1.1), (0.2, 1.8, z), 0.4, plane="XZ", bevel=0.1, segments=1, steps=2, material="Metal")
        for k in range(5):
            disc(m, "AroLuz", deep, 0.44, (-3.4 + 1.8 * k, 0.95, s * 4.02), "Z" if s > 0 else "-Z", 10)
            m.cylinder("PiscaA" if k % 2 else "PiscaB", (green, cyan)[k % 2], 0.16, 0.32, pos=(-3.4 + 1.8 * k, 0.95, s * 4.08), rot=(s * 90, 0, 0), radius2=0.2, segments=8, **NEON)
        m.tube("Corrimao", shade, curve([(-4.9, 4.7, s * 2.9), (-2.8, 4.5, s * 3.1), (-0.6, 3.9, s * 3.15), (0.5, 1.9, s * 3.2)], None, 2), 0.2, segments=6, cap_rings=1, **METAL)
        m.sphere("Punho", green, 0.42, pos=(-0.55, 3.88, s * 3.15), segments=8, rings=5)
        m.lathe("Bocal", shade, [(0.72, 0.0), (0.86, 0.3), (0.62, 0.34), (0.5, 0.16)], pos=(5.0, 0.9, z), rot=(0, 0, -90), segments=11, **METAL)
        m.cylinder("Jato", cyan, 0.1, 0.56, pos=(5.16, 0.9, z), axis="X", segments=11, **NEON)

    # a roça: a cerca, o fardo de feno com o garfo e o latão de leite
    straw, wood = c(246, 200, 88), c(182, 116, 62)
    for x, z, a2 in ((-4.9, 6.35, -12), (-2.4, 6.9, -12)):
        rbox(m, "Mourao", wood, (0.4, 1.7, 0.4), (x, 0.8, z), rot=(4, a2, 3), bevel=0.06, material="Wood")
    for h2 in (0.65, 1.2):
        rbox(m, "Ripa", c(206, 142, 84), (3.3, 0.28, 0.16), (-3.6, h2, 6.86), rot=(0, -12.4, 5 if h2 > 1 else -3), bevel=0.04, material="Wood")
    f = Sub(m, (0.1, 1.12, 5.6), (0, 24, 0))
    f.cylinder("Feno", straw, 1.8, 1.12, axis="Z", segments=14, bevel=0.12, material="Fabric")
    for q in (-0.45, 0.45):
        f.torus("Barbante", c(196, 88, 60), 1.13, 0.06, pos=(0, 0, q), rot=(90, 0, 0), segments=14, tube_segments=3)
    f.torus("Rolo2", c(222, 170, 62), 0.62, 0.09, pos=(0, 0, 0.9), rot=(90, 0, 0), segments=11, tube_segments=3)
    f.torus("Rolo2", c(222, 170, 62), 0.28, 0.08, pos=(0, 0, 0.9), rot=(90, 0, 0), segments=8, tube_segments=3)
    f.tube("Garfo", wood, [(0.3, 0.9, 0.1), (0.9, 2.9, 0.5)], 0.09, segments=5, cap_rings=1, material="Wood")
    m.lathe("Latao", hull, [(0.6, 0.0), (0.64, 0.95), (0.34, 1.3), (0.34, 1.55), (0.46, 1.62), (0.4, 1.8), (0.0, 1.86)], pos=(2.5, 0.02, 5.4), segments=12, **METAL)
    m.torus("Latao", shade, 0.66, 0.06, pos=(2.5, 0.8, 5.4), segments=12, tube_segments=3, **METAL)

    # a galinha astronauta no caixote
    rbox(m, "Caixote", wood, (1.9, 1.05, 1.9), (-1.4, 0.54, -5.5), rot=(0, 14, 0), bevel=0.06, material="Wood")
    for h2 in (0.28, 0.8):
        rbox(m, "Caixote", c(222, 158, 92), (2.0, 0.3, 2.0), (-1.4, h2, -5.5), rot=(0, 14, 0), bevel=0.04, material="Wood")
    g = Sub(m, (-1.4, 1.1, -5.5), (0, 28, 0), label="Galinha")
    g.sphere("Galinha", WHITE, 0.86, pos=(0.1, 0.95, 0), scale=(1.12, 0.92, 0.95), segments=10, rings=5)
    g.sphere("Galinha", WHITE, 0.5, pos=(-0.55, 1.85, 0), scale=(0.95, 1.1, 0.95), segments=8, rings=4)
    g.torus("Galinha", hull, 0.62, 0.16, pos=(-0.5, 1.42, 0), rot=(0, 0, 14), segments=11, tube_segments=3, **METAL)
    g.torus("Galinha", c(214, 246, 255), 0.84, 0.05, pos=(-0.48, 2.05, 0), rot=(90, 0, 0), segments=14, tube_segments=3)
    g.sphere("Galinha", RED, 0.2, pos=(-0.6, 2.42, 0), scale=(1.3, 0.8, 0.5), segments=6, rings=3)
    g.lathe("Galinha", c(255, 150, 40), [(0.18, 0.0), (0.0, 0.36)], pos=(-0.98, 1.84, 0), rot=(0, 0, 90), segments=5)
    for s in (-1, 1):
        g.sphere("Galinha", INK, 0.1, pos=(-0.94, 2.04, s * 0.22), segments=5, rings=3)
        g.sphere("Galinha", c(236, 236, 248), 0.5, pos=(0.25, 1.0, s * 0.74), rot=(0, 0, 16), scale=(1.1, 0.72, 0.36), segments=7, rings=4)
        g.cylinder("Galinha", c(255, 150, 40), 0.34, 0.08, pos=(0.05, 0.12, s * 0.28), segments=4)
        g.cylinder("Galinha", RED, 0.8, 0.2, pos=(0.95, 1.35, s * 0.22), segments=6)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 11


def coin(m, label, color, r, pos, rot=(0, 0, 0), w=0.26, segments=10, faces=(-1, 1)):
    """A moeda grossa com a estrela em relevo."""
    s = Sub(m, pos, rot, label=label)
    s.cylinder(label, color, w, r, axis="X", segments=segments, **METAL)
    for k in faces:
        s.prism(label, c(255, 232, 140), star(r * 0.62, 0.5), 0.08, pos=(k * (w / 2 + 0.02), 0, 0), plane="ZY")


def ouro():
    """O rei sapo: gordo, de ouro maciço, com a coroa torta, a capa de veludo e a moeda na boca, sentado no trono. Quem corre vai no tapete vermelho, entre
    os postes de corda; do lado, a gansa dos ovos de ouro na almofada e a pilha de barras."""
    gold, pale, deep = c(255, 194, 38), c(255, 226, 122), c(208, 132, 22)
    velvet, wine, royal, ivory = c(208, 30, 60), c(140, 18, 48), c(98, 46, 168), c(255, 248, 234)
    ruby, emerald, sapphire = c(255, 58, 96), c(54, 224, 130), c(80, 170, 255)
    y, bx = 5.8, -7.55
    e = Nova(11, deep, c(186, 28, 56), gold, mat=c(128, 22, 54), keep=("Sapo", "Coroa"), movers={
        "Coroa": ((-7.3, 8.3, 0), (0, 1, 0)), "Olhar": ((-9.4, 8.1, 0), (0, 0, 1)), "Papo": ((-9.0, 4.9, 0), (1, 0, 0)), "Moeda": ((-10.6, 5.5, 0), (1, 0, 0)),
        "Cetro": ((-9.8, 0.4, -4.5), (1, 0, 0)), "Ovo": ((0.7, 0.75, -5.5), (0, 1, 0))})
    m = e.m

    # os degraus e a almofada do trono
    soft(m, "Degrau", ivory, (6.4, 0.6, 9.4), (-7.6, 0.3, 0), 1.6, plane="XZ", bevel=0.12, segments=1)
    soft(m, "Friso", gold, (5.9, 0.36, 8.7), (-7.5, 0.72, 0), 1.5, plane="XZ", bevel=0.1, segments=1, steps=2, **METAL)
    soft(m, "Almofada", velvet, (5.3, 0.95, 8.0), (-7.4, 1.25, 0), 1.4, plane="XZ", bevel=0.34, segments=1, material="Fabric")
    for s in (-1, 1):
        m.sphere("Borla", gold, 0.3, pos=(-9.8, 1.25, s * 3.5), segments=7, rings=4, **METAL)
        m.lathe("Borla", pale, [(0.1, 0.0), (0.3, -0.75), (0.0, -0.75)], pos=(-9.86, 1.1, s * 3.55), segments=6)

    # o sapo: a barriga, o papo, a cabeça larga, o sorriso e as verrugas
    m.sphere("Sapo", gold, 1.0, pos=(-7.2, 3.85, 0), scale=(2.55, 2.5, 3.5), segments=16, rings=9, **METAL)
    m.sphere("Barriga", pale, 1.0, pos=(-8.6, 3.35, 0), scale=(1.5, 1.85, 2.55), segments=12, rings=6)
    m.sphere("Papo", pale, 1.0, pos=(-9.0, 4.95, 0), scale=(1.45, 0.95, 2.3), segments=11, rings=5)
    m.sphere("Sapo", gold, 1.0, pos=(-8.05, 6.35, 0), scale=(2.45, 1.6, 3.4), segments=17, rings=9, **METAL)
    line = []
    for k in range(9):
        a = math.radians(-76 + 19 * k)
        line.append((-8.05 - 2.44 * math.cos(a), 5.95 + 0.62 * (abs(a) / 1.33) ** 2, 3.36 * math.sin(a)))
    m.tube("Labio", deep, line, 0.15, segments=5, cap_rings=1)
    for s in (-1, 1):
        m.sphere("Labio", deep, 0.26, pos=line[0] if s < 0 else line[-1], segments=6, rings=4)
        m.sphere("Narina", c(120, 70, 14), 0.13, pos=(-10.24, 7.02, s * 0.4), scale=(0.6, 1, 1), segments=5, rings=3)
        # os olhos saltados, com a pálpebra de quem é rico
        m.sphere("Sapo", gold, 1.22, pos=(-8.15, 7.75, s * 2.0), scale=(1, 1, 0.95), segments=12, rings=7, **METAL)
        m.sphere("Olho", WHITE, 1.02, pos=(-8.62, 7.92, s * 2.06), scale=(0.86, 1, 0.95), segments=12, rings=7)
        m.sphere("Olhar", INK, 0.5, pos=(-9.34, 7.84, s * 1.98), scale=(0.4, 1.1, 1), segments=9, rings=5)
        m.sphere("Olhar", WHITE, 0.17, pos=(-9.52, 8.1, s * 1.98 - 0.18), scale=(0.5, 1, 1), segments=5, rings=3)
        m.dome("Palpebra", c(238, 166, 28), 1.14, 1.02, pos=(-8.62, 8.0, s * 2.06), rot=(s * 9, 0, -10), scale=(0.94, 1, 1), segments=12, rings=3, **METAL)
    for x, h, z, r in ((-6.6, 7.5, 1.0, 0.32), (-6.9, 7.62, -0.9, 0.26), (-9.5, 7.42, 1.1, 0.2), (-9.35, 7.5, -0.95, 0.24), (-7.6, 6.9, 3.15, 0.3), (-7.4, 6.7, -3.2, 0.26), (-8.6, 6.95, 2.95, 0.2)):
        m.sphere("Verruga", pale, r, pos=(x, h, z), segments=6, rings=3)

    # as pernas: as da frente seguram a almofada, as de trás dobradas dos lados
    for s in (-1, 1):
        arm = [(-8.4, 4.4, s * 2.9), (-8.7, 3.0, s * 4.0), (-9.6, 2.0, s * 3.3)] if s > 0 else [(-8.4, 4.4, -2.9), (-8.55, 3.1, -4.05), (-9.35, 3.0, -4.3)]
        m.tube("Braco", gold, curve(arm, None, 3), 0.56, segments=8, cap_rings=2, **METAL)
        for q in (-1, 0, 1):
            tip = (-10.35 + 0.16 * abs(q), 1.72, 3.2 + 0.62 * q) if s > 0 else (-9.95, 3.0 + 0.5 * q, -4.65)
            m.tube("Dedo", gold, [arm[-1], tip], [0.36, 0.24], segments=6, cap_rings=1, **METAL)
            m.sphere("Dedo", pale, 0.34, pos=tip, segments=6, rings=3)
        m.sphere("Coxa", gold, 1.0, pos=(-6.7, 2.7, s * 3.55), rot=(s * 14, 0, 12), scale=(1.9, 1.5, 1.05), segments=11, rings=6, **METAL)
        for q in (-1, 0, 1):
            m.tube("Dedo", gold, [(-7.4, 1.85, s * 4.0), (-8.5 + 0.2 * abs(q), 1.75, s * (4.35 + 0.5 * q))], [0.42, 0.28], segments=6, cap_rings=1, **METAL)

    # a coroa torta, com o veludo por dentro e as pedras
    k = Sub(m, (-7.3, 8.1, 0), (0, 0, 9), label="Coroa")
    k.lathe("Coroa", gold, [(1.22, 0.0), (1.34, 0.12), (1.34, 0.6), (1.16, 0.62), (1.12, 0.1)], segments=14, **METAL)
    k.dome("Coroa", velvet, 1.14, 0.86, pos=(0, 0.5, 0), segments=11, rings=2, material="Fabric")
    for q in range(6):
        a = 2 * math.pi * (q + 0.5) / 6
        x, z = 1.26 * math.cos(a), 1.26 * math.sin(a)
        k.lathe("Coroa", gold, [(0.46, 0.0), (0.0, 1.25)], pos=(x, 0.5, z), rot=(math.degrees(0.16 * math.sin(a)), 0, -math.degrees(0.16 * math.cos(a))), scale=(1, 1, 1), segments=5, **METAL)
        k.lathe("Coroa", (ruby, emerald, sapphire)[q % 3], [(0.0, -0.26), (0.26, 0.02), (0.0, 0.3)], pos=(1.2 * x, 1.86, 1.2 * z), segments=6)
    k.sphere("Coroa", ruby, 0.34, pos=(-1.36, 0.38, 0), scale=(0.5, 1, 1), segments=7, rings=4)

    # a moeda na boca e o cetro com a pedra
    coin(m, "Moeda", gold, 1.05, (-10.62, 5.42, 0), (0, 0, 8), segments=16)
    t = Sub(m, (-9.8, 0.35, -4.5), (0, 0, 0), label="Cetro")
    t.cylinder("Cetro", gold, 6.6, 0.17, pos=(0, 3.3, 0), segments=7, **METAL)
    t.sphere("Cetro", deep, 0.3, pos=(0, 0.05, 0), segments=7, rings=4, **METAL)
    t.lathe("Cetro", gold, [(0.2, 6.3), (0.55, 6.7), (0.5, 6.95), (0.0, 6.9)], segments=8, **METAL)
    t.lathe("Cetro", ruby, [(0.0, 6.75), (0.72, 7.5), (0.5, 8.05), (0.0, 8.15)], segments=7)
    for q in range(3):
        a = 2 * math.pi * q / 3 + 0.5
        t.tube("Cetro", pale, [(0.5 * math.cos(a), 6.8, 0.5 * math.sin(a)), (0.86 * math.cos(a), 7.5, 0.86 * math.sin(a)), (0.3 * math.cos(a), 8.3, 0.3 * math.sin(a))], 0.09, segments=4, cap_rings=1, **METAL)

    # a capa de veludo com a gola de arminho, que cai dos dois lados do trono
    rows = []
    for h, r in ((5.35, 0.0), (4.0, 0.3), (2.6, 0.55), (1.15, 0.7)):
        row = []
        for q in range(-5, 6):
            z = q / 5 * (3.75 + r)
            row.append((-5.62 - 0.55 * r - 1.35 * (abs(q) / 5) ** 2.2 + 0.16 * (-1) ** q * (0.4 + r), h, z))
        rows.append(row)
    m.add("Capa", royal, shape_cloth, None, "Fabric", front=rows, thick=0.3)
    collar = curve([(-9.1, 5.0, 3.15), (-7.7, 5.35, 3.9), (-6.2, 5.6, 3.1), (-5.6, 5.7, 0), (-6.2, 5.6, -3.1), (-7.7, 5.35, -3.9), (-9.1, 5.0, -3.15)], None, 2)
    m.tube("Arminho", ivory, collar, 0.52, segments=7, cap_rings=1, material="Fabric")
    for k2 in range(1, len(collar) - 1, 2):
        x, h, z = collar[k2]
        n = math.hypot(x + 7.4, z) or 1
        m.sphere("Pinta", INK, 0.13, pos=(x + 0.46 * (x + 7.4) / n, h + 0.2, z + 0.46 * z / n), scale=(1, 1.5, 1), segments=4, rings=3)

    # o trono visto por quem corre: o encosto com capitonê, a tela, as pedras e os pináculos
    soft(m, "Trono", gold, (0.8, 7.2, 6.4), (-5.25, 4.1, 0), 1.3, plane="ZY", bevel=0.2, segments=1, **METAL)
    soft(m, "Encosto", velvet, (0.3, 2.9, 5.0), (-4.86, 2.55, 0), 0.6, plane="ZY", bevel=0.1, segments=1, steps=2, material="Fabric")
    for h in (1.9, 3.1):
        for q in range(4):
            m.dome("Botao", gold, 0.18, 0.12, pos=(-4.71, h, -1.65 + 1.1 * q + (0.25 if h > 2 else -0.25)), rot=(0, 0, -90), segments=5, rings=1, **METAL)
    e.tela(wine, pale, w=4.9, h=2.4)
    for s in (-1, 1):
        m.lathe("Pinaculo", gold, [(0.5, 0.0), (0.56, 0.3), (0.26, 0.55), (0.46, 0.95), (0.3, 1.35), (0.0, 1.75)], pos=(-5.25, 7.1, s * 2.75), segments=8, **METAL)
        for q, col in enumerate((emerald, sapphire)):
            m.sphere("PiscaA" if (q + s) % 2 else "PiscaB", col, 0.3, pos=(-4.72, 4.32 - 1.05 * q, s * 2.82), scale=(0.6, 1, 1), segments=8, rings=4, **NEON)
    m.sphere("PiscaA", ruby, 0.42, pos=(-4.66, 7.42, 0), scale=(0.6, 1, 1), segments=8, rings=4, **NEON)

    # os lados: o rodapé de mármore, os postes e a corda de veludo
    for s in (-1, 1):
        z = s * 3.2
        soft(m, "Marmore", ivory, (9.8, 0.95, 1.4), (0.35, 0.5, z), 0.3, plane="XZ", bevel=0.14, segments=1, steps=2)
        rbox(m, "Filete", gold, (9.9, 0.18, 1.46), (0.35, 0.62, z), bevel=0.04, **METAL)
        posts = (-2.9, 0.75, 4.4)
        for x in posts:
            m.lathe("Poste", gold, [(0.5, 0.95), (0.16, 1.25), (0.15, 3.1), (0.34, 3.25), (0.3, 3.42)], pos=(x, 0, z), segments=7, **METAL)
            m.sphere("Poste", pale, 0.42, pos=(x, 3.7, z), segments=8, rings=5, **METAL)
        for a, b in (((-4.9, 4.3), (-2.9, 3.3)), ((-2.9, 3.3), (0.75, 3.3)), ((0.75, 3.3), (4.4, 3.3))):
            mid = ((a[0] + b[0]) / 2, min(a[1], b[1]) - (0.75 if a[1] == b[1] else 0.2), z)
            m.tube("Cordao", velvet, curve([(a[0], a[1], z), mid, (b[0], b[1], z)], None, 3), 0.21, segments=5, cap_rings=1, material="Fabric")
        for q in range(4):
            gem(m, "Joia", (ruby, emerald, sapphire)[q % 3], 0.3, (-3.4 + 2.5 * q, 0.62, s * 4.0), 6, rot=(s * 90, 0, 0), **NEON)

    # a gansa dos ovos de ouro, na almofada roxa
    soft(m, "Almofada2", royal, (4.2, 0.8, 2.5), (-0.8, 0.45, -5.6), 0.7, plane="XZ", bevel=0.3, segments=1, material="Fabric")
    for x in (-2.8, 1.2):
        for z in (-6.7, -4.5):
            m.sphere("Borla", gold, 0.22, pos=(x, 0.42, z), segments=6, rings=3, **METAL)
    g = Sub(m, (-1.6, 0.8, -5.6), (0, 24, 0))
    g.sphere("Gansa", WHITE, 1.0, pos=(0.1, 0.72, 0), scale=(1.25, 0.82, 0.92), segments=10, rings=6)
    g.tube("Gansa", WHITE, curve([(-0.75, 0.95, 0), (-1.15, 1.6, 0), (-0.95, 2.35, 0), (-1.1, 2.75, 0)], None, 2), [0.44, 0.38, 0.31, 0.29, 0.28, 0.3, 0.36], segments=6, cap_rings=1)
    g.sphere("Gansa", WHITE, 0.44, pos=(-1.2, 2.85, 0), scale=(1.1, 0.95, 0.95), segments=9, rings=5)
    g.lathe("Gansa", c(255, 146, 40), [(0.24, 0.0), (0.2, 0.3), (0.0, 0.62)], pos=(-1.55, 2.78, 0), rot=(0, 0, 96), scale=(0.75, 1, 1), segments=6)
    g.lathe("Gansa", gold, [(0.26, 0.0), (0.32, 0.3), (0.14, 0.2), (0.0, 0.2)], pos=(-1.12, 3.2, 0), rot=(0, 0, -8), segments=6, **METAL)
    g.lathe("Gansa", c(236, 238, 250), [(0.42, 0.0), (0.3, 0.6), (0.0, 0.95)], pos=(1.05, 0.95, 0), rot=(0, 0, -58), scale=(0.6, 1, 1), segments=6)
    for s in (-1, 1):
        g.sphere("Gansa", INK, 0.09, pos=(-1.5, 3.0, s * 0.3), segments=5, rings=3)
        g.sphere("Gansa", c(236, 238, 250), 0.66, pos=(0.3, 0.9, s * 0.8), rot=(0, 0, -12), scale=(1.2, 0.68, 0.34), segments=8, rings=4)
    m.sphere("Ovo", gold, 0.56, pos=(0.7, 1.38, -5.4), scale=(0.84, 1.12, 0.84), segments=9, rings=6, **METAL)
    m.sphere("OvoPar", gold, 0.5, pos=(0.35, 1.15, -6.3), rot=(70, 20, 0), scale=(0.84, 1.12, 0.84), segments=9, rings=5, **METAL)

    # a pilha de barras com as moedas e as pedras espalhadas, do outro lado
    for row, count in ((0, 3), (1, 2), (2, 1)):
        for q in range(count):
            u = Sub(m, (-1.2 + 0.5 * row + 1.02 * q - 1.0, 0.03 + 0.62 * row, 5.75), (0, 90 + 5 * (-1) ** (q + row), 0))
            u.prism("Barra", (gold, c(255, 176, 34))[(q + row) % 2], [(-1.0, 0.0), (1.0, 0.0), (0.8, 0.6), (-0.8, 0.6)], 0.92, plane="XY", bevel=0.05, **METAL)
    for x, z, a, w in ((1.75, 5.35, 90, 0.14), (2.35, 6.0, 90, 0.14), (1.95, 5.75, 74, 0.38), (-3.6, 6.2, 90, 0.14), (3.0, 5.2, 90, 0.14)):
        coin(m, "MoedaChao", gold, 0.62, (x, w, z), (0, 30 * x, a), w=0.22, segments=9, faces=(-1,))
    for x, z, col, a in ((0.8, 5.0, ruby, 20), (2.6, 6.7, emerald, -14), (-4.3, 5.6, sapphire, 8)):
        gem(m, "Pedra", col, 0.42, (x, 0.42, z), 6, rot=(12, 0, a))
    return e.done()


ALL = {7: pirata, 8: robo, 10: ovni, 11: ouro}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
