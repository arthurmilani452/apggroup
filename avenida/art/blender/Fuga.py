"""Peças da fuga: o que o jogador usa para escapar da polícia. Cinco modelos redondos, de desenho animado, cada um com até
lp.ESCAPE_TRIS (600) triângulos, a frente para -Z, o pé no chão (y = 0) e a peça Pivot na origem, embaixo do meio:
  BombaFumaca     1,2 de diâmetro: a bomba redonda azul-escura, com a nuvenzinha branca dos dois lados (é de fumaça), o gargalo
                  dourado, o pavio e a faísca acesa (Neon). O meio da bola fica em (0, 0,6, 0) (BOMB_CENTER)
  CascaBanana     2,4 de ponta a ponta: a casca amarela com o cabinho para cima, aberta em quatro gomos caídos no chão, com o lado
                  de dentro creme e as pontinhas marrons
  Skate           4,6 de comprimento no eixo Z (anda para -Z): a prancha de pontas redondas e viradas para cima, a lixa escura com o
                  raio amarelo, os eixos e as quatro rodinhas turquesa. O pé do boneco fica em y = SKATE_TOP
  LixeiraEsconde  no lugar da Lixeira (Rua.py), do mesmo tamanho, com a mesma Pivot e a mesma frente: a tampa entreaberta e dois
                  olhinhos no escuro da fresta. O corpo é o rótulo Bin, que a âncora de hoje repinta (Color_Bin)
  ArbustoEsconde  no lugar do Arbusto2 (Natureza.py), do mesmo tamanho e com a mesma Pivot: mais cheio e com um vão escuro no meio,
                  virado para -Z. As folhas são os rótulos Folha, FolhaEscura e FolhaClara, que a âncora de hoje repinta

Rodar: python3 avenida/art/blender/build_all.py Fuga"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "builder"))
import nature  # noqa: E402

VIEW = (0.8, 0.75, -1.3)  # a prévia: da frente, de lado e um pouco de cima

INK = lp.rgb(28, 28, 36)
WHITE = lp.rgb(252, 250, 244)
YELLOW = lp.rgb(255, 206, 60)
GOLD = lp.rgb(255, 196, 58)
ORANGE = lp.rgb(255, 128, 48)
TEAL = lp.rgb(46, 214, 200)
RED = lp.rgb(240, 78, 72)
STEEL = lp.rgb(196, 204, 220)
LEAF = nature.tones((84, 176, 66), "Folha")  # o verde do Natureza.py (a âncora repinta com a cor sorteada)

BOMB_CENTER = (0.0, 0.6, 0.0)
SKATE_TOP = 0.74  # a altura da lixa no meio da prancha
SKATE_LENGTH = 4.6
LID_TILT = 15  # quanto a tampa da lixeira levanta na frente (graus)
RING12 = [2 * math.pi * k / 12 for k in range(12)]


def model(name, view=VIEW):
    m = lp.Model(name, limit=lp.ESCAPE_TRIS, view=view, sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# formas só daqui
# ---------------------------------------------------------------------------

def shape_loft(bm, rings, start=None, end=None):
    """Casca que passa por contornos fechados (`rings`, todos com o mesmo número de pontos), na ordem. start e end: o ponto em que
    cada ponta fecha; None deixa a ponta aberta (só quando ela fica enterrada em outra peça)."""
    loops = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    for tip, loop in ((start, loops[0]), (end, loops[-1])):
        if tip is not None:
            v = bm.verts.new(tip)
            for k in range(n):
                bm.faces.new((loop[k], loop[(k + 1) % n], v))


def shape_sleeve(bm, profile, segments=12):
    """Torno sem as tampas (perfil [(raio, y), ...] de baixo para cima; raio 0 vira um polo): a peça que entra em outra, sem os
    triângulos que ficariam enterrados."""
    points = [(r, y) for r, y in profile if r > 1e-6]
    ring = [(math.cos(2 * math.pi * k / segments), -math.sin(2 * math.pi * k / segments)) for k in range(segments)]
    shape_loft(bm, [[(r * c, y, r * s) for c, s in ring] for r, y in points],
               start=(0, profile[0][1], 0) if profile[0][0] <= 1e-6 else None,
               end=(0, profile[-1][1], 0) if profile[-1][0] <= 1e-6 else None)


def shape_star_ball(bm, core, tip, base="ico"):
    """Faísca: uma bolinha facetada (raio core) com um espinho (raio tip) em cada face. base "ico": 20 espinhos, 60 triângulos;
    "octa": 8 espinhos, 24 triângulos."""
    if base == "ico":
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=core)
    else:
        axes = [bm.verts.new(p) for p in ((core, 0, 0), (0, core, 0), (-core, 0, 0), (0, -core, 0), (0, 0, core), (0, 0, -core))]
        for k in range(4):
            bm.faces.new((axes[k], axes[(k + 1) % 4], axes[4]))
            bm.faces.new((axes[(k + 1) % 4], axes[k], axes[5]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    made = bmesh.ops.poke(bm, faces=list(bm.faces))
    for v in made["verts"]:
        v.co = v.co.normalized() * tip


def shape_sticker(bm, center, radius, direction, outline, lift, inner=0.55):
    """Adesivo na casca de uma bola: o contorno 2D (u para a direita de quem olha, v para cima) curvado por cima dela, `lift` para
    fora, com a borda descendo até a casca. inner: o anel do meio, que faz o adesivo acompanhar a curva."""
    d = Vector(direction).normalized()
    right = Vector((0, 1, 0)).cross(d).normalized()  # quem olha de frente vê isto à direita
    up = d.cross(right)

    def on(u, v, out):
        q = (d * radius + right * u + up * v).normalized()
        return tuple(Vector(center) + q * (radius + out))

    rings = [[on(u, v, -0.01) for u, v in outline], [on(u, v, lift) for u, v in outline],
             [on(u * inner, v * inner, lift) for u, v in outline]]
    shape_loft(bm, rings, end=on(0, 0, lift))


def bezier(a, b, c, d, t):
    k = 1 - t
    return tuple(k ** 3 * a[i] + 3 * k * k * t * b[i] + 3 * k * t * t * c[i] + t ** 3 * d[i] for i in range(len(a)))


# ---------------------------------------------------------------------------
# bomba de fumaça
# ---------------------------------------------------------------------------

def cloud_outline(size):
    """O contorno de uma nuvenzinha de desenho: a base reta de cantos redondos e três gomos em cima, o do meio maior."""
    pts = []
    for cx, cy, r, a0, a1, steps in ((-0.62, -0.1, 0.34, 262, 82, 6), (0.0, 0.14, 0.5, 158, 22, 6), (0.62, -0.1, 0.34, 98, -82, 6)):
        for k in range(steps):
            a = math.radians(a0 + (a1 - a0) * k / (steps - 1))
            pts.append((size * (cx + r * math.cos(a)), size * (cy + r * math.sin(a))))
    return pts


def bomba_fumaca():
    m = model("BombaFumaca")
    r = 0.6
    m.sphere("Bola", lp.rgb(54, 58, 92), r, pos=BOMB_CENTER, segments=14, rings=8)
    for z in (-1, 1):
        m.add("Nuvem", WHITE, shape_sticker, center=BOMB_CENTER, radius=r, direction=(0, 0.06, z), outline=cloud_outline(0.4), lift=0.03)
    # o gargalo, torto para o lado, com o pavio e a faísca
    tilt = -16
    m.add("Gargalo", GOLD, shape_sleeve, lp.place(BOMB_CENTER, (0, 0, tilt)),
          profile=[(0.24, 0.5), (0.26, 0.66), (0.2, 0.73), (0, 0.74)], segments=12)
    fuse = [(0.2, 1.28, 0), (0.27, 1.48, 0.0), (0.42, 1.6, 0.02), (0.58, 1.58, 0.02)]
    m.tube("Pavio", lp.rgb(236, 214, 170), fuse, 0.055, segments=5, cap_rings=1)
    m.add("Faisca", YELLOW, shape_star_ball, lp.place((0.68, 1.58, 0.02), (20, 10, 0)), "Neon", core=0.1, tip=0.3)
    m.add("Brasa", ORANGE, shape_star_ball, lp.place((0.68, 1.58, 0.02), (0, 0, 24)), "Neon", core=0.13, tip=0.3, base="octa")
    return m


# ---------------------------------------------------------------------------
# casca de banana
# ---------------------------------------------------------------------------

def casca_banana():
    m = model("CascaBanana", view=(0.7, 0.8, -1.3))
    peel, cream, brown = lp.rgb(255, 214, 48), lp.rgb(255, 244, 190), lp.rgb(118, 74, 40)
    top = 0.98
    # o cabinho: grosso embaixo, onde os gomos se juntam, torto e com a ponta marrom
    m.tube("Casca", peel, [(0, top - 0.24, 0), (0, top - 0.02, 0), (0.05, top + 0.2, 0), (0.14, top + 0.38, 0)], [0.24, 0.17, 0.11, 0.1], segments=8, cap_rings=1)
    m.sphere("Ponta", brown, 0.135, pos=(0.165, top + 0.42, 0), rot=(0, 0, -20), scale=(1, 0.8, 1), segments=7, rings=4)
    for angle, reach, lift in ((38, 1.4, 0.22), (130, 1.32, 0.14), (220, 1.4, 0.18), (316, 1.34, 0.12)):
        a = math.radians(angle)
        out = Vector((math.cos(a), 0, math.sin(a)))
        side = Vector((-math.sin(a), 0, math.cos(a)))
        # a linha do gomo: sai do cabinho, faz a barriga e cai no chão, com a pontinha virada para cima
        line = [(0.08, top - 0.04), (0.34, top - 0.1), (0.62, 0.62), (0.85, 0.27), (1.1, 0.09), (reach, lift)]
        half = [0.16, 0.3, 0.38, 0.37, 0.27, 0.1]
        outer, inner = [], []
        for i, ((u, y), w) in enumerate(zip(line, half)):
            before, after = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
            t = Vector((after[0] - before[0], after[1] - before[1])).normalized()
            n = out * -t.y + Vector((0, t.x, 0))  # para fora da casca (para cima)
            p = out * u + Vector((0, y, 0))
            outer.append([p - side * w - n * 0.1 * w / 0.3, p - side * w * 0.55 + n * 0.05, p + side * w * 0.55 + n * 0.05,
                          p + side * w - n * 0.1 * w / 0.3, p - n * 0.03])
            inner.append([p - side * (w + 0.045) - n * (0.1 * w / 0.3 + 0.02), p + side * (w + 0.045) - n * (0.1 * w / 0.3 + 0.02), p - n * 0.09])
        tip = out * (reach + 0.06) + Vector((0, lift + 0.03, 0))
        m.add("Casca", peel, shape_loft, rings=outer, start=out * 0.02 + Vector((0, top - 0.04, 0)), end=tip)
        m.add("Dentro", cream, shape_loft, rings=inner[1:-1], start=out * 0.2 + Vector((0, top - 0.12, 0)), end=out * reach + Vector((0, lift - 0.03, 0)))
        m.sphere("Ponta", brown, 0.115, pos=tuple(out * (reach + 0.02) + Vector((0, lift + 0.01, 0))), segments=6, rings=4)
    return m


# ---------------------------------------------------------------------------
# skate
# ---------------------------------------------------------------------------

def skate():
    m = model("Skate", view=(1.2, 0.8, -1.0))
    half, wide, thick = SKATE_LENGTH / 2, 0.66, 0.1

    def lift(z):
        """A curvinha das pontas: a prancha é reta no meio e sobe nas duas pontas."""
        return 0.42 * max(0.0, (abs(z) - 1.45) / (half - 1.45)) ** 1.6

    def width(z):
        """Meia largura: reta no meio e redonda (um arco) nas pontas."""
        k = max(0.0, (abs(z) - 1.62) / (half - 1.62))
        return wide * math.sqrt(max(0.0, 1 - k * k))

    zs = [-2.25, -2.12, -1.9, -1.62, -1.3, 1.3, 1.62, 1.9, 2.12, 2.25]
    deck = []
    for z in zs:
        w, y = width(z), SKATE_TOP + lift(z)
        deck.append([(-w, y - thick / 2, z), (-w * 0.9, y - 0.01, z), (w * 0.9, y - 0.01, z), (w, y - thick / 2, z), (w * 0.86, y - thick * 1.15, z),
                     (-w * 0.86, y - thick * 1.15, z)])
    ends = [(0, SKATE_TOP + lift(half) - thick / 2, s * half) for s in (-1, 1)]
    m.add("Prancha", RED, shape_loft, rings=deck, start=ends[0], end=ends[1])
    grip = []
    for z in (0.955 * z for z in zs):
        w, y = width(z) - 0.08, SKATE_TOP + lift(z)
        grip.append([(-w, y + 0.006, z), (0, y + 0.012, z), (w, y + 0.006, z), (0, y - 0.05, z)])
    m.add("Lixa", lp.rgb(52, 54, 74), shape_loft, rings=grip, start=(0, SKATE_TOP + lift(2.21), -2.21), end=(0, SKATE_TOP + lift(2.21), 2.21))
    bolt = [(0.16, -0.62), (-0.3, 0.08), (-0.04, 0.08), (-0.16, 0.62), (0.3, -0.1), (0.04, -0.1)]
    m.prism("Raio", YELLOW, bolt, 0.05, pos=(0, SKATE_TOP + 0.005, 0), plane="XZ")
    for z in (-1.32, 1.32):
        m.add("Eixo", STEEL, shape_sleeve, lp.place((0, 0.3, z), (0, 0, 90)), profile=[(0.09, -0.4), (0.09, 0.4)], segments=6)
        m.add("Eixo", STEEL, shape_sleeve, lp.place((0, 0, z), scale=(1.3, 1, 1)), profile=[(0.12, 0.26), (0.24, SKATE_TOP - 0.1)], segments=6)
        for x in (-1, 1):
            place = lp.place((x * 0.5, 0.29, z), (0, 0, -90 * x))
            m.add("Roda", TEAL, shape_sleeve, place, profile=[(0, -0.14), (0.2, -0.14), (0.29, -0.06), (0.29, 0.07), (0.17, 0.14)], segments=10)
            m.add("Miolo", WHITE, shape_sleeve, place, profile=[(0.17, 0.14), (0.0, 0.17)], segments=10)
    return m


# ---------------------------------------------------------------------------
# esconderijos
# ---------------------------------------------------------------------------

def lixeira_esconde():
    m = model("LixeiraEsconde", view=(0.7, 0.5, -1.4))
    green, steel = lp.rgb(52, 168, 92), lp.rgb(78, 86, 106)
    top = 1.12
    m.add("Bin", green, shape_sleeve, profile=[(0, 0), (0.46, 0.0), (0.54, 0.07), (0.6, 1.0), (0.65, 1.05), (0.635, top), (0.54, top)], segments=14)
    for y in (0.36, 0.78):
        r = 0.545 + 0.063 * (y - 0.07)
        m.add("Band", lp.rgb(250, 250, 250), shape_sleeve, profile=[(r - 0.015, y - 0.085), (r + 0.035, y), (r, y + 0.085)], segments=14)
    # a tampa entreaberta: presa atrás, levantada na frente, com o puxador redondo
    hinge, tilt = lp.place((0, top + 0.03, 0.6), (LID_TILT, 0, 0)), lp.place((0, 0, -0.62))
    lid = hinge @ tilt
    m.add("Lid", steel, shape_sleeve, lid, profile=[(0, 0.0), (0.58, 0.0), (0.66, 0.05), (0.64, 0.14), (0.42, 0.24), (0, 0.29)], segments=14)
    m.add("Lid", steel, lp.shape_sphere, lid @ lp.place((0, 0.31, 0)), radius=0.12, segments=8, rings=4)
    # o escuro da fresta e os dois olhinhos de quem está escondido, espiando para a frente
    m.add("Slot", lp.rgb(14, 15, 22), shape_loft, rings=[[(0.57 * math.cos(a), top - 0.01, -0.57 * math.sin(a)) for a in RING12],
                                                         [tuple(lid @ Vector((0.57 * math.cos(a), 0.01, -0.57 * math.sin(a)))) for a in RING12]])
    for s in (-1, 1):
        m.dome("Olho", WHITE, 0.125, 0.09, pos=(s * 0.16, 1.28, -0.52), rot=(-90, 0, 0), scale=(1, 1, 1.12), segments=12, rings=2)
        m.dome("Pupila", INK, 0.07, 0.05, pos=(s * 0.145, 1.275, -0.592), rot=(-90, 0, 0), scale=(1, 1, 1.15), segments=10, rings=1)
    return m


def arbusto_esconde():
    m = model("ArbustoEsconde", view=(0.35, 0.5, -1.4))
    for label in LEAF:  # cada tom é uma MeshPart só dele, que a âncora repinta
        m.separate(label)

    def puff(label, r, pos, scale=(1, 1, 1), seed=0):
        m.blob(label, LEAF[label], r, pos=pos, scale=scale, subdivisions=2, lumps=0.05, seed=seed, floor=0.0)

    def small(label, r, pos, scale=(1, 1, 1)):
        m.sphere(label, LEAF[label], r, pos=pos, scale=scale, segments=7, rings=4)

    cx = 0.42  # o meio do Arbusto2, que tem a bola menor no +X: o vão fica no meio da largura toda
    m.sphere("FolhaEscura", LEAF["FolhaEscura"], 0.9, pos=(cx + 0.02, 0.9, 0.56), segments=8, rings=5)
    puff("Folha", 0.82, (cx - 0.9, 0.76, 0.12), seed=5)
    puff("Folha", 0.79, (cx + 0.92, 0.74, 0.12), seed=7)
    puff("FolhaClara", 0.8, (cx - 0.05, 1.5, 0.2), scale=(1.25, 0.96, 1.05), seed=9)
    # a moldura do vão: um arco de bolotas pequenas na frente
    small("Folha", 0.44, (cx - 0.02, 1.4, -0.56), scale=(1.15, 0.9, 1))
    small("FolhaClara", 0.42, (cx - 0.66, 1.04, -0.62))
    small("FolhaClara", 0.4, (cx + 0.66, 1.06, -0.6))
    small("FolhaEscura", 0.42, (cx - 0.86, 0.4, -0.72))
    small("FolhaEscura", 0.4, (cx + 0.86, 0.38, -0.72))
    # o vão escuro, onde o boneco se enfia
    m.dome("Vao", lp.rgb(14, 32, 24), 0.64, 0.36, pos=(cx, 0.62, -0.3), rot=(-90, 0, 0), segments=8, rings=2)
    for pos in ((cx - 0.72, 1.62, -0.42), (cx + 0.4, 1.96, -0.44)):  # florzinhas, como as do Arbusto3
        m.sphere("Florzinha", lp.rgb(255, 150, 200), 0.15, pos=pos, segments=5, rings=3)
    return m


def build():
    return [bomba_fumaca(), casca_banana(), skate(), lixeira_esconde(), arbusto_esconde()]


if __name__ == "__main__":
    lp.run(build)
