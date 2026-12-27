"""Metade do povo da rua (Config.PedestrianLook.People), refeita: seis pessoas que passeiam na calçada e o que é só de cada uma.

  PovSurfista     Kauã: o cabelo de mechas queimadas de sol, o creme azul no nariz, a bermuda de flor, a mão que só sabe fazer "boa onda" e a prancha

O corpo é o de todo mundo (PedCorpo, pintado com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só de cada uma; o rótulo diz o
membro. As contas de cabeça, olho e pano são as dos ladrões rivais (Ladroes.py) e das lojas (SegurancasLoja.py), do mesmo jeito: aqui se desenha no tamanho
FINAL (Medida) e no fim a conta volta para o boneco padrão, que é o que o jogo recebe e estica. O que vai na cabeça usa o crânio padrão, que cresce por igual.
O rosto: HeadOlho e HeadPupila (o piscar aperta os dois), HeadPisca e HeadPiscaRisco (o olho fechado, escondido) e HeadBoca, a que abre no susto.
O que vai na mão começa por Hand: some quando a pessoa aparece de braço para cima atrás de um balcão (Crowd).

Rodar: python3 avenida/art/blender/build_all.py PovoA      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=ruaa)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import Ladroes  # noqa: E402
import lowpoly as lp  # noqa: E402
from Ladroes import MOUTH, TEETH, UP, eye, hem, stripe, wink  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from Pedestres import ARM, HEAD_Y, HIPS, SHORTS, SKULL, TORSO, add_open, face, oval, patch, shell, smile  # noqa: E402
from SegurancasLoja import Gente  # noqa: E402

RUA_TRIS = 1450  # o que é só de cada um: são 12 de uma vez na tela

# altura, largura e cabeça de cada um: as do Config.PedestrianLook (o test_povo_a.py confere)
SIZES = {"Surfista": (1.05, 1.0, 0.97), "Vendedor": (0.98, 1.0, 0.98), "Executivo": (1.09, 0.92, 0.94), "DJ": (0.97, 0.92, 1.02), "Jardineiro": (0.97, 1.06, 1.0), "Madame": (1.02, 0.92, 0.96)}


class Medida(Ladroes.Medida):
    """O tamanho de cada um desta turma."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


# ---------------------------------------------------------------------------
# ajudantes
# ---------------------------------------------------------------------------

def seat(pos, rot):
    """Um lugar e um giro como o CFrame do Roblox (graus: x, depois y, depois z)."""
    x, y, z = (Matrix.Rotation(math.radians(a), 4, axis) for a, axis in zip(rot, "XYZ"))
    return Matrix.Translation(Vector(pos)) @ x @ y @ z


def strand(m, label, color, path, widths, thick=0.5, middle=None, n=6):
    """Uma mecha achatada e lisa: path = os pontos da raiz à ponta (que fecha num bico) e widths = a meia largura em cada um, menos no último. middle = de onde
    ela fica para fora (o meio do crânio; embaixo dele, o eixo do pescoço)."""
    pts = [Vector(p) for p in path]

    def shape(bm):
        rows = []
        for i, w in enumerate(widths):
            p, way = pts[i], (pts[i + 1] - pts[max(i - 1, 0)]).normalized()
            out = p - (Vector(middle) if middle else Vector((0, min(HEAD_Y, p.y), 0)))
            out = (out - way * out.dot(way)).normalized()
            side = way.cross(out)
            rows.append([bm.verts.new(p + side * (w * math.cos(2 * math.pi * k / n)) + out * (w * thick * math.sin(2 * math.pi * k / n))) for k in range(n)])
        for a, b in zip(rows, rows[1:]):
            for k in range(n):
                bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
        tip = bm.verts.new(pts[-1])
        for k in range(n):
            bm.faces.new((rows[-1][k], rows[-1][(k + 1) % n], tip))
        bm.faces.new(rows[0])
    m.add(label, color, shape)


def ball(turn, down, grow):
    """Como o skull, mas numa bola achatada de verdade: o cabelo cheio não copia a testa quadrada do crânio."""
    a, d = math.radians(turn), math.radians(down)
    return Vector(((SKULL[0] + grow) * math.sin(d) * math.sin(a), HEAD_Y + (SKULL[1] + grow) * math.cos(d), -(SKULL[2] + grow) * math.sin(d) * math.cos(a)))


def mane(m, label, color, under, arc, drops, line=3, fat=0.22, bump=0.07, flick=0.12, tuck=0.12):
    """O cabelo comprido, em gomos: arc = (de, até) em graus a partir da frente, passando pela nuca; drops = quanto a ponta de cada gomo desce do meio da cabeça.
    Sai de baixo da touca em bicos (line, em graus do topo) e, nas duas beiradas do rosto, encosta na cabeça. under = (rótulo, cor) da camada de baixo, a que
    aparece no vão das pontas e por dentro, no pescoço."""
    n = 2 * len(drops)

    def drop(k, short=0.26):
        if k % 2:
            return drops[k // 2]
        near = [drops[j] for j in (k // 2 - 1, k // 2) if 0 <= j < len(drops)]
        return sum(near) / len(near) - short

    def spot(k, far, out):
        edge = ball(arc[0] + (arc[1] - arc[0]) * k / n, 90, 0)
        return Vector((edge.x, HEAD_Y - far, edge.z)) + Vector((edge.x, 0, edge.z)).normalized() * out

    def sheet(bm, rows):
        grid = [[bm.verts.new(p) for p in row] for row in rows]
        for p, q in zip(grid, grid[1:]):
            for r in range(len(p) - 1):
                bm.faces.new((p[r], q[r], q[r + 1], p[r + 1]))
    top, low, back = [], [], []
    for k in range(n + 1):
        a, far, out = arc[0] + (arc[1] - arc[0]) * k / n, drop(k), fat + (bump if k % 2 else -bump * 0.6)
        if k in (0, n):
            out = 0.03
        top.append([ball(a, line if k % 2 else line + 11, 0.12), ball(a, 46, min(out, fat) + 0.02), ball(a, 84, out), spot(k, far * 0.55, out), spot(k, far, out - 0.04 + (flick if k % 2 else 0))])
        end = drop(k, 0.0) - (0.2 if k % 2 else 0.06)  # os bicos de baixo caem no vão dos de cima
        low.append([spot(k, far * 0.5, min(out, fat - 0.1)), spot(k, end, min(out, fat - 0.1))])
        back.append([low[-1][1], spot(k, far * 0.5, -tuck), ball(a, 100, -0.02)])
    add_open(m, label, color, lambda bm: sheet(bm, top), middle=(0, HEAD_Y - 0.2, 0))
    add_open(m, *under, lambda bm: sheet(bm, low), middle=(0, HEAD_Y - 0.6, 0))
    add_open(m, *under, lambda bm: sheet(bm, back), middle=(0, HEAD_Y - 0.6, 3.0))


def painted(m, rows, tips, paint):
    """Uma casca fechada só, com cada face da cor dela (a prancha): rows = voltas de pontos, tips = os dois pontos que fecham as pontas e paint(volta, coluna)
    -> (rótulo, cor), com a volta de -1 (a primeira ponta) até a última. Nada fica por cima de nada, então nada pisca."""
    n, last = len(rows[0]), len(rows) - 1

    def at(j, k):
        return tips[0] if j < 0 else tips[1] if j > last else rows[j][k % n]
    faces = [((j, k), [at(j, k), at(j, k + 1), at(j + 1, k + 1), at(j + 1, k)]) for j in range(-1, last + 1) for k in range(n)]
    faces = [(spot, f[1:] if spot[0] < 0 else f[:3] if spot[0] == last else f) for spot, f in faces]
    size = sum(f[0].dot(f[i].cross(f[i + 1])) for _, f in faces for i in range(1, len(f) - 1))  # o lado de fora é o mesmo para todas: o do volume
    groups = {}
    for spot, f in faces:
        groups.setdefault(paint(*spot), []).append(f if size > 0 else f[::-1])
    for (label, color), mine in groups.items():
        bm, made = lp.bmesh.new(), {}
        for f in mine:
            for p in f:
                if tuple(p) not in made:
                    made[tuple(p)] = bm.verts.new(p)
            bm.faces.new([made[tuple(p)] for p in f])
        mesh = lp.bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        m.join(label, color, "", mesh)


def flower(m, label, color, where, r, middle, lift=0.03, turn=0.0, petal=((0, 0.5), (17, 0.96), (55, 0.96))):
    """Uma flor de cinco pétalas, chata, na superfície where(x, y, para fora)."""
    rim = []
    for k in range(5):
        for a, far in petal:
            a = math.radians(72 * k + a + turn)
            rim.append((r * far * math.cos(a), r * far * math.sin(a)))
    patch(m, label, color, rim, lift, where=where, rings=1, edge=lift * 0.5, middle=middle)


# ---------------------------------------------------------------------------
# Kauã
# ---------------------------------------------------------------------------

BOARD = (0.645, 2.18, -0.01), (-8.8, -1.8, 14.8)  # a prancha na mão direita, em pé: com o braço do andar (PedClips) ela fica deitada, com a beirada no sovaco


def board(m, at, half, wide, cream, coral, teal):
    """A prancha, no quadro `at`: a ponta para -Z, o lado de pisar para -X e as três quilhas para +X."""
    #        ao longo, largura, grossura
    rows = [(-0.985, 0.36, 0.4), (-0.9, 0.6, 0.7), (-0.62, 0.86, 1.0), (-0.2, 1.0, 1.05), (0.2, 0.98, 1.05), (0.36, 0.92, 1.0), (0.5, 0.83, 0.95), (0.62, 0.72, 0.85), (0.84, 0.42, 0.6), (0.955, 0.18, 0.4)]

    def bend(u):
        return -0.32 * max(0.0, u) ** 2.4 - 0.1 * max(0.0, -u) ** 2.4

    def spot(u, across, up, t=1.0, bow=0.07):
        """across = -1 a 1 de lado a lado; up = -1 (o lado de pisar) a 1 (o das quilhas). As faixas saem arqueadas, com o meio na frente."""
        k = u + bow * (1 - across * across) * max(0.0, 1 - abs(u) ** 6)
        return at @ Vector((bend(u) + 0.1 * t * up, wide * across * width(u), -half * k))

    def width(u):
        for (a, p, _), (b, q, _) in zip(rows, rows[1:]):
            if u <= b:
                return p + (q - p) * max(0.0, u - a) / (b - a)
        return rows[-1][1]
    ring = [(1.0, 0.0), (0.56, -0.9), (0.0, -1.08), (-0.56, -0.9), (-1.0, 0.0), (-0.56, 0.9), (0.0, 1.08), (0.56, 0.9)]
    skin = [[spot(u, a, b, t) for a, b in ring] for u, _, t in rows]
    deck = [teal, teal, cream, cream, cream, coral, cream, teal, coral, coral, coral]  # do rabo à ponta
    keel = [cream, teal, teal, teal, teal, cream, coral, cream, teal, teal, teal]
    painted(m, skin, (at @ Vector((bend(-1), 0, half)), at @ Vector((bend(1), 0, -half))), lambda j, k: ("HandRPrancha", (deck if k < 4 else keel)[j + 1]))
    # a flor grande e a parafina, onde o pé pisa
    flower(m, "HandRPrancha", coral, lambda x, y, g=0.0: spot(-0.02 - x / half, y / (wide * 0.98), -1.06, bow=0) + (at.to_3x3() @ Vector((-g, 0, 0))), 0.36, tuple(at @ Vector((1, 0, 0))), 0.035, 90, ((0, 0.42), (13, 0.88), (36, 1.04), (59, 0.88)))
    for x, y, r in ((-0.36, 0.14, 0.13), (-0.46, -0.16, 0.17), (-0.6, 0.1, 0.12)):
        patch(m, "HandRParafina", lp.rgb(255, 255, 255), oval(0, 0, r * 1.25, r, 7), 0.05, where=lambda a, b, g=0.0, x=x, y=y: spot(x + a / half, (y + b) / (wide * width(x)), -0.98, bow=0) + (at.to_3x3() @ Vector((-g, 0, 0))),
              rings=1, edge=0.0, middle=tuple(at @ Vector((1, 0, -half * x))))
    for u, y, tall in ((-0.84, 0.0, 0.36), (-0.7, 0.3, 0.27), (-0.7, -0.3, 0.27)):  # as quilhas, inclinadas para trás
        def fin(bm, u=u, y=y, tall=tall):
            z, x0 = -half * u, bend(u) + 0.06
            foot = [(x0, z - 0.2), (x0, z + 0.16), (x0 + tall, z + 0.34), (x0 + tall * 0.9, z + 0.16)]
            sides = [[bm.verts.new((x, y + s * (0.035 if k < 2 else 0.012), c)) for k, (x, c) in enumerate(foot)] for s in (-1, 1)]
            bm.faces.new(sides[0])
            bm.faces.new(sides[1])
            for k in range(4):
                bm.faces.new((sides[0][k], sides[0][(k + 1) % 4], sides[1][(k + 1) % 4], sides[1][k]))
        m.add("HandRPrancha", coral, fin, at)


def surfista():
    m, who = Gente("PovSurfista", RUA_TRIS), Medida("Surfista")
    skin, root, sun = lp.rgb(200, 130, 80), lp.rgb(124, 74, 38), lp.rgb(255, 204, 92)
    cream, coral, teal, zinc = lp.rgb(255, 240, 206), lp.rgb(255, 98, 84), lp.rgb(24, 186, 196), lp.rgb(150, 240, 232)
    y = HEAD_Y
    # o cabelo: a raiz escura, a juba queimada de sol em gomos até o ombro e, na frente, as mechas grossas que caem do risco para os dois lados
    shell(m, "HeadCabelo", root, (40, 50, 62, 22, 14), (0.1, 0.1, 0.06, 0.04, 0.04), segments=12, rows=2, top=0.06)
    mane(m, "HeadMecha", sun, ("HeadCabelo", root), (64, 296), [0.74, 0.9, 1.12, 1.24, 1.08, 0.94, 0.76])
    strand(m, "HeadMecha", sun, [ball(-30, 16, 0.06), ball(4, 24, 0.24), ball(30, 40, 0.29), ball(46, 58, 0.29), ball(56, 78, 0.26), ball(62, 100, 0.2), Vector((0.98, y - 0.56, -0.5))], [0.12, 0.23, 0.28, 0.27, 0.23, 0.14])
    strand(m, "HeadMecha", sun, [ball(-30, 16, 0.06), ball(-46, 30, 0.23), ball(-58, 48, 0.28), ball(-66, 68, 0.28), ball(-70, 90, 0.22), Vector((-1.02, y - 0.44, -0.34))], [0.12, 0.22, 0.25, 0.23, 0.14])
    # os olhos, o creme azul no nariz e na bochecha, o cavanhaque e o sorrisão
    for s, big in ((-1, 1.0), (1, 1.05)):
        w, h = 0.2 * big, 0.235 * big
        on = eye(m, s * 0.235, 0.12, w, h, 0.17, (s * 0.2, 0.12, 0.082, 0.1), n=10)
        if s > 0:
            wink(m, skin, s * 0.235, 0.12, w, h, on)
        strand(m, "HeadCabelo", root, [face(s * a, b, 0.05) for a, b in ((0.1, 0.52), (0.24, 0.58), (0.38, 0.55), (0.5, 0.45))], [0.05, 0.065, 0.055], 0.7, (0, y, 0), 5)
    nose = face(0, -0.14)
    m.sphere("HeadCreme", zinc, 0.18, (0, nose.y + 0.01, nose.z - 0.06), scale=(1.15, 0.72, 0.95), segments=7, rings=4)
    for s in (-1, 1):
        patch(m, "HeadCreme", zinc, oval(s * 0.41, -0.17, 0.17, 0.06, 7, s * 8), 0.035, rings=1, edge=0.0)
    patch(m, "HeadBoca", MOUTH, smile(0.02, -0.36, 0.3, 0.07, 0.2, 8), 0.04, rings=1, edge=-0.01)
    patch(m, "HeadDente", TEETH, [(-0.24, -0.31), (-0.1, -0.345), (0.02, -0.355), (0.14, -0.345), (0.28, -0.31), (0.22, -0.4), (0.02, -0.435), (-0.18, -0.4)], 0.065, rings=1, edge=0.035)
    patch(m, "HeadCabelo", root, oval(0.01, -0.69, 0.09, 0.085, 6), 0.05, rings=1, edge=0.0)
    # o colar de concha com o dente de tubarão, o umbigo e a tatuagem no braço
    body = who.loft(TORSO)
    t = who.tall
    m.sweep("TorsoColar", cream, [body.point(a, (3.4 - 0.2 * math.cos(math.radians(a * 0.8))) * t, 0.03) for a in (-105, -70, -40, -14, 14, 40, 70, 105)], 0.04, segments=4)
    hook = body.face(0, 3.18 * t, 0.05)
    m.add("TorsoColar", cream, lp.shape_lathe, lp.place(tuple(hook + Vector((0, -0.13, -0.03))), (180, 0, 0), (0.75, 1, 0.45)), profile=[(0, -0.15), (0.14, -0.1), (0.08, 0.06), (0, 0.22)], segments=5)
    patch(m, "TorsoUmbigo", lp.rgb(150, 90, 54), oval(0, 2.5 * t, 0.045, 0.055, 5), 0.012, where=body.face, rings=1, edge=0.0, middle=(0, 2.5 * t, 0.5))
    arm = who.loft(ARM, -1)
    ink = [arm.point(18 * k, (2.94 + (0.07 if k % 2 else -0.05)) * t, 0.02) for k in range(20)]
    low = [arm.point(18 * k, (2.8 + (0.07 if k % 2 else -0.05)) * t, 0.02) for k in range(20)]

    def tribal(bm):
        a, b = [bm.verts.new(p) for p in ink], [bm.verts.new(p) for p in low]
        for k in range(20):
            bm.faces.new((a[k], a[(k + 1) % 20], b[(k + 1) % 20], b[k]))
    add_open(m, "ArmLTatuagem", lp.rgb(28, 84, 100), tribal, middle=tuple(arm.point(0, 2.87 * t, -0.2) * 0.5 + arm.point(180, 2.87 * t, -0.2) * 0.5))
    # a bermuda: o cós com o cordão, a barra e as flores
    hips = who.loft(HIPS)
    stripe(m, "HipCos", cream, hips, 2.16 * t, 0.09, 10, 0.05)
    knot = hips.face(0, 2.15 * t, 0.07)
    for s in (-1, 1):
        m.sweep("HipCos", cream, [knot, knot + Vector((s * 0.17, 0.09, -0.05)), knot + Vector((s * 0.24, -0.02, -0.04)), knot + Vector((s * 0.02, -0.02, -0.01))], 0.036, segments=3)
        m.sweep("HipCos", cream, [knot, knot + Vector((s * 0.07, -0.16, -0.04)), knot + Vector((s * 0.12, -0.34, -0.02))], 0.036, segments=3)
        leg, side = who.loft(SHORTS, s), "LegR" if s > 0 else "LegL"
        stripe(m, side + "Barra", teal, leg, 1.27 * t, 0.085, 9, 0.05)
        for turn, up, r, spin in ((-22, 1.66, 0.17, 10), (58, 1.5, 0.19, 40), (150, 1.62, 0.18, 0)):
            def spot(a, b, g=0.0, turn=s * turn, up=up * t, leg=leg):
                return leg.point(turn + math.degrees(a / 0.36), up + b, g)
            mid = (leg.at(up * t)[3], up * t, 0)
            flower(m, side + "Flor", cream, spot, r, mid, 0.03, spin)
            patch(m, side + "Barra", teal, oval(0, 0, 0.05, 0.05, 5), 0.05, where=spot, rings=1, edge=0.03, middle=mid)
    # a mão esquerda: o dedão e o mindinho esticados
    for tip in ([(0, 1.66, -0.1), (0.02, 1.6, -0.3), (0.05, 1.63, -0.46)], [(0, 1.6, 0.08), (0, 1.48, 0.28), (0, 1.36, 0.4)]):
        m.tube("HandLDedo", lp.rgb(204, 134, 83), [who.at(-0.99 + a, b, c) for a, b, c in tip], [0.12, 0.1, 0.075], segments=5, cap_rings=1)
    board(m, seat(*BOARD), 2.45, 0.58, cream, coral, teal)
    return who.settle(m)


# ---------------------------------------------------------------------------

MAKERS = {"PovSurfista": surfista}


def build(only=None):
    return [make() for name, make in MAKERS.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
