"""Árvores do mapa (fase 3): quatro modelos arredondados de desenho animado, na escala da árvore s = 1 do gerador
(decor.tree, decor.palm e decor.cactus). O pé do tronco fica na origem (peça Pivot), no chão (y = 0); a Task 4 escala
cada árvore pelo s dela. O tronco cabe na Hitbox redonda da Task 4 (1,3 de diâmetro): só ela colide.
  ArvoreRedonda: tronco de 5 meio torto com um galho e copa de nuvem de uns 8 de largura em três verdes (11 de altura)
  Pinheiro: 11 de altura, quatro saias em cone, de borda redonda e ondulada, em três verdes
  Coqueiro: 14 de altura, tronco em gomos curvado e nove folhas largas caindo, com cocos
  Cacto: 6 de altura, gomado, com dois braços redondos e uma flor em cima"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402

BARK = lp.rgb(132, 88, 54)
LEAF = lp.rgb(84, 182, 68)
LEAF_DARK = lp.rgb(50, 142, 58)
LEAF_LIGHT = lp.rgb(118, 202, 78)
PINE_DARK = lp.rgb(30, 118, 76)
PINE = lp.rgb(50, 150, 86)
PINE_LIGHT = lp.rgb(92, 186, 98)
PALM_BARK = lp.rgb(176, 128, 80)
PALM_RING = lp.rgb(122, 84, 52)
FROND = lp.rgb(66, 174, 72)
FROND_DARK = lp.rgb(40, 138, 64)
COCONUT = lp.rgb(112, 74, 42)
CACTUS = lp.rgb(64, 168, 86)
PETAL = lp.rgb(255, 104, 172)
POLLEN = lp.rgb(255, 212, 64)

VIEW = (1.0, 0.55, -1.4)


# ---------------------------------------------------------------------------
# formas próprias das árvores
# ---------------------------------------------------------------------------

def shape_lathe_fx(bm, profile, segments=12, radial=None, offset=None):
    """Torno (lowpoly.shape_lathe) com o raio mexido por radial(ângulo, y, r) e o eixo torto por offset(y) -> (dx, dz)."""
    lp.shape_lathe(bm, profile, segments)
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.z)
        if radial is not None and r > 1e-6:
            a = math.atan2(-v.co.z, v.co.x)
            k = radial(a, v.co.y, r) / r
            v.co.x *= k
            v.co.z *= k
        if offset is not None:
            dx, dz = offset(v.co.y)
            v.co.x += dx
            v.co.z += dz


def _frame(t):
    """Dois vetores perpendiculares à direção t."""
    ref = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
    n = t.cross(ref).normalized()
    return n, t.cross(n).normalized()


def shape_ringed_trunk(bm, curve, radii, part, sides=8, step=0.3):
    """Tronco de coqueiro em gomos ao longo de curve (lista de pontos, um por emenda): cada gomo abre para cima como um
    copo e o próximo nasce mais fino dentro dele. part "body" é o gomo, "ring" é o ombro escuro de cada emenda."""
    pts = [Vector(p) for p in curve]
    rings = []  # (centro, tangente, raio, a faixa até o próximo anel é o ombro?)
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        t = (b - a).normalized()
        # o primeiro anel fica deitado no chão (y = 0), mesmo com o tronco inclinado
        rings.append((a, Vector((0, 1, 0)) if k == 0 else t, radii[k] * 0.8, False))
        rings.append((b - t * step, t, radii[k] * 1.1, True))
    rings.append((pts[-1], (pts[-1] - pts[-2]).normalized(), radii[-1] * 0.8, False))
    n, _ = _frame(rings[0][1])
    loops = []
    for c, t, r, _ in rings:
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        loops.append([bm.verts.new(c + r * (math.cos(2 * math.pi * i / sides) * n + math.sin(2 * math.pi * i / sides) * b))
                      for i in range(sides)])
    for j in range(len(loops) - 1):
        if (part == "ring") != rings[j][3]:
            continue
        lo, hi = loops[j], loops[j + 1]
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((lo[i], lo[i2], hi[i2], hi[i]))
    if part == "body":
        bm.faces.new(list(reversed(loops[0])))
        bm.faces.new(loops[-1])
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")


def shape_frond(bm, base, azimuth, length, rise, droop, width, fold=0.35, thick=0.12, samples=6):
    """Folha de coqueiro: sai de base na direção azimuth (graus, no chão), sobe rise*length e cai droop*length² ao
    longo do comprimento; larga no meio, fina na ponta, dobrada em V (nervura no meio) e com espessura."""
    az = math.radians(azimuth)
    out = Vector((math.cos(az), 0, -math.sin(az)))
    side = Vector((0, 1, 0)).cross(out).normalized()
    base = Vector(base)
    top, bottom, left, right = [], [], [], []
    for i in range(samples + 1):
        t = i / samples
        u = length * t
        h = length * (rise * t - droop * t * t)
        c = base + out * u + Vector((0, h, 0))
        hw = max(0.04, 0.5 * width * math.sin(math.pi * min(1.0, 0.06 + 0.94 * t)) ** 0.8 * (1 - 0.2 * t))
        # a nervura (centro) fica em cima; as bordas caem um pouco
        left.append(bm.verts.new(c + side * hw - Vector((0, fold * hw, 0))))
        right.append(bm.verts.new(c - side * hw - Vector((0, fold * hw, 0))))
        top.append(bm.verts.new(c + Vector((0, thick * 0.5, 0))))
        bottom.append(bm.verts.new(c - Vector((0, thick * 0.5, 0))))
    for i in range(samples):
        bm.faces.new((left[i], left[i + 1], top[i + 1], top[i]))
        bm.faces.new((top[i], top[i + 1], right[i + 1], right[i]))
        bm.faces.new((right[i], right[i + 1], bottom[i + 1], bottom[i]))
        bm.faces.new((bottom[i], bottom[i + 1], left[i + 1], left[i]))
    bm.faces.new((left[0], top[0], right[0], bottom[0]))
    bm.faces.new((left[-1], bottom[-1], right[-1], top[-1]))


# ---------------------------------------------------------------------------
# os modelos
# ---------------------------------------------------------------------------

def arvore_redonda():
    m = lp.Model("ArvoreRedonda", limit=lp.TREE_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    # tronco: pé um pouco mais largo, meio torto, entrando na copa
    profile = [(0.7, 0.0), (0.6, 0.35), (0.54, 2.0), (0.47, 4.2), (0.36, 6.3), (0.0, 6.7)]
    m.add("Trunk", BARK, shape_lathe_fx, None, profile=profile, segments=10,
          radial=lambda a, y, r: r * (1 + 0.06 * math.sin(3 * a + y)),
          offset=lambda y: (0.12 * math.sin(0.55 * y), 0.06 * math.sin(0.8 * y + 1.0)))
    # um galho saindo para o lado da bolota de baixo
    m.sweep("Trunk", BARK, [(0.15, 3.7, 0.05), (0.95, 4.55, 0.4), (1.65, 5.45, 0.65)], [0.27, 0.2, 0.13], segments=10,
            caps=False)
    # copa de nuvem: a bolota grande em cima, no verde claro (o sol bate de cima), e quatro bolotas em volta, embaixo,
    # alternando o verde escuro e o médio: redonda vista de cima
    m.blob("Leaves", LEAF_LIGHT, 3.1, pos=(0.0, 8.25, 0.0), scale=(1.0, 0.9, 1.0), subdivisions=3, lumps=0.03, seed=1)
    for k, (deg, y, r, color) in enumerate(((25, 6.5, 2.15, LEAF_DARK), (115, 6.9, 2.05, LEAF), (205, 6.55, 2.1, LEAF_DARK),
                                            (295, 6.95, 2.0, LEAF))):
        a = math.radians(deg)
        m.blob("Leaves", color, r, pos=(2.05 * math.cos(a), y, -2.05 * math.sin(a)), scale=(1.0, 0.86, 1.0), lumps=0.04,
               seed=2 + k)
    m.pivot()
    return m


def pinheiro():
    m = lp.Model("Pinheiro", limit=lp.TREE_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.add("Trunk", BARK, shape_lathe_fx, None, profile=[(0.62, 0.0), (0.5, 0.5), (0.4, 4.4), (0.0, 4.7)],
          segments=10, radial=lambda a, y, r: r * (1 + 0.05 * math.sin(3 * a)))
    # saias de baixo para cima: (pé, altura, raio, cor, giro, inclinação). Cada saia é um cone que a de cima cobre:
    # barriga côncava embaixo, borda redonda e ondulada (pontas dos galhos) e o cone de cima um pouco estufado
    tiers = [(2.0, 4.6, 3.8, PINE_DARK, 0, (2.5, -1.5)), (4.2, 4.0, 3.1, PINE, 17, (-2.0, 2.0)),
             (6.2, 3.5, 2.4, PINE_DARK, 31, (1.5, 2.5)), (8.0, 3.0, 1.6, PINE_LIGHT, 9, (0.0, 0.0))]
    rim = 0.3
    for i, (y0, h, r, color, spin, (tx, tz)) in enumerate(tiers):
        profile = [(0.0, 0.6), (0.5 * r, 0.24), (r - rim, 0.0), (r - 0.29 * rim, 0.29 * rim), (r, rim),
                   (r - 0.29 * rim, 1.71 * rim), (0.64 * r, 0.42 * h), (0.32 * r, 0.72 * h), (0.0, h)]
        profile = [(pr, y0 + py) for pr, py in profile]
        wave = 5 + i % 2
        m.add("Pine", color, shape_lathe_fx, lp.place((0, 0, 0), (tx, spin, tz)), profile=profile, segments=10,
              radial=lambda a, y, rr, w=wave, p=i: rr * (1 + 0.08 * math.sin(w * a + p)))
    m.pivot()
    return m


def coqueiro():
    m = lp.Model("Coqueiro", limit=lp.TREE_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    # tronco em 6 gomos que afinam: quase reto até a altura da cabeça (cabe na Hitbox do tronco, 1,3 de diâmetro e 5 de
    # altura: quem bate no coqueiro bate no que vê) e curvado para +X lá em cima, com a ponta voltando para cima do pé
    top_y = 12.4
    curve = []
    for k in range(7):
        t = k / 6
        curve.append((1.05 * math.sin(0.85 * math.pi * t * t), top_y * t, 0.15 * math.sin(2 * math.pi * t)))
    radii = [0.66 - 0.04 * k for k in range(7)]
    m.add("Trunk", PALM_BARK, shape_ringed_trunk, None, curve=curve, radii=radii, part="body")
    m.add("Ring", PALM_RING, shape_ringed_trunk, None, curve=curve, radii=radii, part="ring")
    crown = Vector(curve[-1]) + Vector((0, 0.1, 0))
    # folhas: seis compridas em arco caindo (aos pares, em volta) e três de cima, mais curtas e em pé
    for k in range(6):
        m.add("Frond", FROND if k % 2 == 0 else FROND_DARK, shape_frond, None, base=crown, azimuth=15 + k * 60,
              length=7.0 - 0.3 * (k % 2), rise=0.75, droop=1.35, width=2.6)
    for k in range(3):
        m.add("Frond", FROND, shape_frond, None, base=crown + Vector((0, 0.15, 0)), azimuth=45 + k * 120,
              length=5.0, rise=1.05, droop=1.2, width=2.3)
    for k in range(3):
        a = math.radians(40 + k * 120)
        m.blob("Coconut", COCONUT, 0.46, pos=(crown.x + 0.52 * math.cos(a), crown.y - 0.55, crown.z - 0.52 * math.sin(a)),
               subdivisions=1)
    m.pivot()
    return m


def cacto():
    m = lp.Model("Cacto", limit=lp.TREE_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    ribs = 8

    def ribbed(a, y, r):
        return r * (0.94 + 0.06 * math.cos(ribs * a))

    m.add("Cactus", CACTUS, shape_lathe_fx, None, segments=24, radial=ribbed,
          profile=[(0.72, 0.0), (0.8, 0.25), (0.8, 4.35), (0.74, 4.95), (0.58, 5.33), (0.32, 5.56), (0.0, 5.62)])
    # braços: sai de lado, faz a curva e sobe; ponta redonda
    for sx, y0, out, top, dz in ((1, 2.2, 1.85, 4.25, 0.15), (-1, 1.65, 1.7, 3.35, -0.2)):
        pts = [(sx * 0.5, y0, 0), (sx * (out - 0.5), y0 + 0.05, dz * 0.5), (sx * (out - 0.14), y0 + 0.2, dz * 0.85),
               (sx * out, y0 + 0.6, dz), (sx * out, y0 + 1.2, dz), (sx * out, top, dz)]
        m.sweep("Cactus", CACTUS, pts, 0.46, segments=10)
        m.lathe("Cactus", CACTUS, [(0.46, 0.0), (0.41, 0.2), (0.27, 0.38), (0.0, 0.46)], pos=(sx * out, top, dz),
                segments=10)
    # flor no topo: cinco pétalas e o miolo amarelo
    for k in range(5):
        a = math.radians(k * 72 + 10)
        m.blob("Flower", PETAL, 0.3, pos=(0.26 * math.cos(a), 5.68, -0.26 * math.sin(a)), rot=(0, k * 72 + 10, 0),
               scale=(1.3, 0.55, 0.85), subdivisions=1)
    m.blob("Pollen", POLLEN, 0.19, pos=(0, 5.78, 0), scale=(1, 0.7, 1), subdivisions=1)
    m.pivot()
    return m


def build():
    return [arvore_redonda(), pinheiro(), coqueiro(), cacto()]


if __name__ == "__main__":
    lp.run(build)
