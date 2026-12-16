"""Vulcão do fim da avenida (fase 3): o fundo da Zona 8, visto de longe. Cone liso e um pouco torto (620 de diâmetro
na base, 330 de altura), com valetas descendo, a borda da cratera irregular, um lago de lava acesa (Neon) lá dentro,
quatro rios de lava que transbordam pelos dentes da borda e descem a encosta (três virados para a avenida, no -X) e
pedras escuras em volta do pé. Centro do pé na origem (peça Pivot), chão em y = 0.

A encosta é uma superfície só, P(ângulo, u), que a malha e os rios usam: o rio deita na encosta sem flutuar."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402

ROCK_LOW = lp.rgb(116, 76, 58)  # pé do cone, quente
ROCK_MID = lp.rgb(88, 60, 52)
ROCK_TOP = lp.rgb(58, 44, 46)  # crosta queimada perto da cratera
STONE = lp.rgb(64, 48, 46)
BASALT = lp.rgb(42, 34, 38)
LAVA = lp.rgb(255, 92, 24)
LAVA_HOT = lp.rgb(255, 200, 64)

N = 84  # colunas em volta
J1, J2, OUT_RINGS = 9, 18, 28  # anéis da encosta: até J1 é o pé, até J2 o meio, até OUT_RINGS o alto
R0 = 300.0  # raio do pé
RT = 82.0  # raio no alto da encosta
YR = 318.0  # alto da encosta (a borda sobe dali)
POOL_TOP = 310.0
POOL_R = 62.0

# rios: (rumo em graus, onde para na encosta: u de 0 = pé a 1 = alto, fase do zigue-zague). Rumo 180 = -X (a avenida)
RIVERS = [(148.0, 0.1, 0.3), (196.0, 0.05, 1.9), (243.0, 0.26, 3.1), (28.0, 0.16, 4.4)]


def _angdiff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def notch(theta):
    """Dente na borda onde cada rio transborda."""
    return sum(9.0 * math.exp(-(_angdiff(theta, math.radians(deg)) / 0.11) ** 2) for deg, _, _ in RIVERS)


def crest_y(theta):
    return 328.0 + 5.0 * math.sin(3 * theta + 0.4) + 3.0 * math.sin(7 * theta + 1.3) + 1.5 * math.sin(13 * theta) \
        - notch(theta)


def slope_y(u):
    return YR * (1 - (1 - u) ** 1.25)  # anéis mais juntos lá em cima, onde a encosta curva


def slope_u(y):
    return 1 - (1 - y / YR) ** 0.8


def surface(theta, u):
    """Ponto da encosta: ângulo (rumo, 0 = +X, 90 = -Z) e u (0 = pé, 1 = alto). Devolve (raio, y)."""
    y = slope_y(u)
    r = RT + (R0 - RT) * (1 - y / YR) ** 1.35  # côncava: saia larga embaixo, pescoço em pé em cima
    low = (1 - u) ** 1.5
    r *= 1 + low * (0.05 * math.sin(2 * theta + 0.5) + 0.035 * math.sin(3 * theta + 1.1)) \
        + 0.02 * math.sin(5 * theta + 2.0 + 3 * u) \
        + (0.018 + 0.02 * (1 - u)) * math.sin(11 * theta + 0.6 - 2.5 * u)  # costelas e valetas que torcem descendo
    y -= notch(theta) * max(0.0, (u - 0.8) / 0.2) ** 2
    return r, y


def point(theta, r, y):
    return Vector((r * math.cos(theta), y, -r * math.sin(theta)))


def surface_point(theta, u):
    r, y = surface(theta, u)
    return point(theta, r, y)


def band_u(theta):
    """Onde cada coluna troca de cor (u da divisa pé/meio e meio/alto): as divisas são linhas onduladas da malha."""
    b1 = 112 + 16 * math.sin(4 * theta + 0.3) + 9 * math.sin(9 * theta + 1.0)
    b2 = 230 + 12 * math.sin(5 * theta + 1.7) + 7 * math.sin(11 * theta + 0.2)
    return slope_u(b1), slope_u(b2)


def ring_u(theta, j):
    u1, u2 = band_u(theta)
    if j <= J1:
        return u1 * j / J1
    if j <= J2:
        return u1 + (u2 - u1) * (j - J1) / (J2 - J1)
    return u2 + (1 - u2) * (j - J2) / (OUT_RINGS - J2)


def rings():
    """Os anéis da malha, de baixo (pé) até o fundo da cratera: cada um é uma lista de N pontos."""
    thetas = [2 * math.pi * k / N for k in range(N)]
    out = [[surface_point(t, ring_u(t, j)) for t in thetas] for j in range(OUT_RINGS + 1)]
    crest = [crest_y(t) for t in thetas]
    out.append([point(t, RT - 6.0, c) for t, c in zip(thetas, crest)])  # crista da borda
    inner1 = [c - 4.0 for c in crest]
    out.append([point(t, RT - 14.0, y) for t, y in zip(thetas, inner1)])
    out.append([point(t, POOL_R - 0.5, min(y - 2.0, POOL_TOP - 1.0)) for t, y in zip(thetas, inner1)])
    out.append([point(t, POOL_R - 6.0, 300.0) for t in thetas])
    return out


def shape_cone(bm, part):
    """A malha do cone (encosta, borda e cratera), só as faces da faixa part ("low", "mid" ou "top")."""
    grid = [[bm.verts.new(p) for p in ring] for ring in rings()]
    for j in range(len(grid) - 1):
        which = "low" if j < J1 else "mid" if j < J2 else "top"  # borda e cratera também são "top"
        if which != part:
            continue
        for k in range(N):
            k2 = (k + 1) % N
            bm.faces.new((grid[j][k], grid[j][k2], grid[j + 1][k2], grid[j + 1][k]))
    if part == "low":
        bm.faces.new(list(reversed(grid[0])))  # o fundo (no chão)
    if part == "top":
        pole = bm.verts.new((0.0, 298.0, 0.0))
        for k in range(N):
            bm.faces.new((grid[-1][k], grid[-1][(k + 1) % N], pole))
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")


def shape_loft(bm, loops):
    """Anéis fechados (mesmo número de pontos) ligados em sequência, com tampa nas duas pontas."""
    vs = [[bm.verts.new(p) for p in loop] for loop in loops]
    n = len(loops[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new((a[i], a[i2], b[i2], b[i]))
    bm.faces.new(list(reversed(vs[0])))
    bm.faces.new(vs[-1])


def river_path(deg, u_end, phase, samples=44):
    """Centro, normal da encosta e meia largura de um rio: sai do lago, passa pelo dente da borda e desce."""
    theta0 = math.radians(deg)
    up = Vector((0, 1, 0))
    path = [(point(theta0, POOL_R - 3.0, POOL_TOP + 0.4), up, 7.0),
            (point(theta0, RT - 6.0, crest_y(theta0) + 0.6), up, 8.5)]
    for i in range(samples + 1):
        t = i / samples
        u = 1.0 - t * (1.0 - u_end)
        theta = theta0 + 0.065 * math.sin(2.6 * math.pi * t + phase) * t  # zigue-zague que cresce descendo
        c = surface_point(theta, u)
        # normal: diferença de pontos vizinhos na encosta
        du = surface_point(theta, min(1.0, u + 0.01)) - surface_point(theta, max(0.0, u - 0.01))
        dt = surface_point(theta + 0.01, u) - surface_point(theta - 0.01, u)
        n = dt.cross(du).normalized()
        if n.dot(c - Vector((0, c.y, 0))) < 0:
            n = -n
        hw = 9.0 + 9.0 * t
        hw *= max(0.12, min(1.0, (1.0 - t) / 0.1)) ** 0.5  # ponta redonda (língua de lava)
        path.append((c, n, hw))
    return path


def river_loops(path, core=False):
    loops = []
    for i, (c, n, hw) in enumerate(path):
        a = path[max(0, i - 1)][0]
        b = path[min(len(path) - 1, i + 1)][0]
        tangent = (b - a).normalized()
        side = tangent.cross(n).normalized()
        n = side.cross(tangent).normalized()  # normal de verdade, de pé na direção do rio
        if core:
            w = 0.3 * hw
            loops.append([c + side * w + n * 2.4, c + n * 3.5, c - side * w + n * 2.4, c - n * 1.0])
        else:
            loops.append([c + side * hw - n * 2.0, c + side * 0.65 * hw + n * 1.6, c + n * 2.6,
                          c - side * 0.65 * hw + n * 1.6, c - side * hw - n * 2.0, c - side * 0.5 * hw - n * 5.0,
                          c + side * 0.5 * hw - n * 5.0])
    return loops


def build():
    m = lp.Model("Vulcao", limit=lp.VOLCANO_TRIS, view=(-1.4, 0.5, -0.55), sharp=lp.ORGANIC_ANGLE)
    m.add("Rock", ROCK_LOW, shape_cone, None, part="low")
    m.add("Rock", ROCK_MID, shape_cone, None, part="mid")
    m.add("Rock", ROCK_TOP, shape_cone, None, part="top")
    # lago de lava na cratera e bolhas mais quentes
    m.lathe("Lava", LAVA, [(0.0, 299.0), (POOL_R - 2.0, 299.0), (POOL_R, POOL_TOP - 1.5), (POOL_R - 0.5, POOL_TOP),
                           (0.0, POOL_TOP + 0.3)], segments=36, material="Neon")
    rng = random.Random(8)
    for k in range(6):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(8, 36)
        m.blob("LavaHot", LAVA_HOT, rng.uniform(3.5, 7.0), pos=(d * math.cos(a), POOL_TOP - 0.5, -d * math.sin(a)),
               scale=(1.0, 0.45, 1.0), seed=k, material="Neon")
    # rios: corpo laranja e um fio amarelo mais quente no meio
    for deg, u_end, phase in RIVERS:
        path = river_path(deg, u_end, phase)
        m.add("Lava", LAVA, shape_loft, None, loops=river_loops(path), material="Neon")
        m.add("LavaHot", LAVA_HOT, shape_loft, None, loops=river_loops(path[2:], core=True), material="Neon")
    # pedras escuras em volta do pé (assentadas no chão): umas grandes, encostadas na saia, e muitas médias
    for k in range(36):
        theta = 2 * math.pi * k / 36 + rng.uniform(-0.06, 0.06)
        big = k % 6 == 0
        radius = rng.uniform(30, 40) if big else rng.uniform(12, 24)
        r = surface(theta, 0.0)[0] * rng.uniform(0.9, 0.98) - (radius * 0.5 if big else 0.0)
        m.blob("Stone", BASALT if k % 3 == 0 else STONE, radius, pos=(r * math.cos(theta), radius * 0.15, -r * math.sin(theta)),
               rot=(0, rng.uniform(0, 360), 0), scale=(rng.uniform(1.0, 1.4), rng.uniform(0.6, 0.85), rng.uniform(0.9, 1.2)),
               subdivisions=3 if big else 2, lumps=0.1, seed=20 + k, floor=0.0)
    m.pivot()
    return m


if __name__ == "__main__":
    lp.run(build)
