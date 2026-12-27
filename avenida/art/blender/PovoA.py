"""Metade do povo da rua (Config.PedestrianLook.People), refeita: seis pessoas que passeiam na calçada e o que é só de cada uma.

  PovVendedor     Seu Tião, do picolé: a barba branca em cachos com a boca no meio, o boné de gomo com o pano na nuca, o isopor com os picolés espetados na tampa
  PovExecutivo    Norberto, atrasado: a mecha por cima da careca, a olheira, a gravata comprida e torta, o copo de café e a maleta cuspindo papel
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
from Ladroes import GOLD, MOUTH, TEETH, eye, lid, stripe, wink  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from Pedestres import ARM, FORE, HEAD_Y, HIPS, SHORTS, SKULL, TORSO, Loft, add_open, around, brim, face, fringe, oval, patch, power, shell, skull, smile, wrap  # noqa: E402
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


def bend(points, n):
    """Uma curva macia que passa pelos pontos, com n lugares: a mecha que levanta, a trança."""
    p = [Vector(a) for a in points]
    p = [p[0] * 2 - p[1], *p, p[-1] * 2 - p[-2]]
    out = []
    for i in range(n):
        u = (len(p) - 3) * i / (n - 1)
        k = min(int(u), len(p) - 4)
        a, b, c, d, t = *p[k:k + 4], u - k
        out.append(0.5 * (b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3))
    return out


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


def leaves(m, label, color, faces):
    """Faces soltas, cada uma do lado em que foi escrita (sem o Blender decidir): folhas de papel, a casca pintada."""
    bm, made = lp.bmesh.new(), {}
    for f in faces:
        for p in f:
            if tuple(p) not in made:
                made[tuple(p)] = bm.verts.new(p)
        bm.faces.new([made[tuple(p)] for p in f])
    mesh = lp.bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, "", mesh)


def paper(m, label, color, line, wide, thin=0.012):
    """Uma folha dobrada: line = os pontos do meio dela, de uma ponta à outra, e wide = o vetor de meia largura. Aparece dos dois lados."""
    line, wide = [Vector(p) for p in line], Vector(wide)
    faces = []
    for a, b in zip(line, line[1:]):
        up = (b - a).cross(wide).normalized() * thin
        faces.append([a - wide + up, a + wide + up, b + wide + up, b - wide + up])
        faces.append([b - wide - up, b + wide - up, a + wide - up, a - wide - up])
    if faces and (faces[0][1] - faces[0][0]).cross(faces[0][2] - faces[0][0]).dot((line[1] - line[0]).cross(wide)) < 0:
        faces = [f[::-1] for f in faces]
    leaves(m, label, color, faces)


def painted(m, rows, tips, paint, middle):
    """Uma casca só, com cada face da cor dela (a prancha, o boné de gomo, o picolé de dois sabores): rows = voltas de pontos, tips = os pontos que fecham o começo e
    o fim (None = aberta), paint(volta, coluna) -> (rótulo, cor), com a volta de -1 (o começo) até a última, e middle = o meio dela, de onde as faces olham para
    fora. Nada fica por cima de nada, então nada pisca."""
    n, last, groups = len(rows[0]), len(rows) - 1, {}
    ends = [Vector(t) if t else None for t in tips]
    faces = []
    for j in range(-1, last + 1):
        for k in range(n):
            a, b = (None, None) if j < 0 else (rows[j][k], rows[j][(k + 1) % n]), (None, None) if j == last else (rows[j + 1][(k + 1) % n], rows[j + 1][k])
            f = [ends[0], *b] if j < 0 else [*a, ends[1]] if j == last else [*a, *b]
            if f[0] is not None and f[-1] is not None:
                faces.append((paint(j, k), [Vector(p) for p in f]))
    side = sum((f[1] - f[0]).cross(f[2] - f[0]).dot(sum(f, Vector()) / len(f) - Vector(middle)) for _, f in faces)  # o lado de fora é o mesmo para todas
    for what, f in faces:
        groups.setdefault(what, []).append(f if side > 0 else f[::-1])
    for (label, color), mine in groups.items():
        leaves(m, label, color, mine)


def puff(m, label, color, pos, r, out, scale=(1, 1, 1), n=7, turn=0.0):
    """Meia bola, com o alto virado para `out` e a beirada enfiada no vizinho: um cacho de barba, um tufo de pelo. scale = (largura, altura, para fora)."""
    z = Vector(out).normalized()
    x = Vector((0, 1, 0)).cross(z).normalized() if abs(z.y) < 0.95 else Vector((1, 0, 0))
    y = z.cross(x)

    def shape(bm):
        rows = [[bm.verts.new(Vector(pos) + (x * (math.cos(a) * scale[0]) + y * (math.sin(a) * scale[1])) * r * math.cos(b) + z * (r * scale[2] * math.sin(b)))
                 for a in (2 * math.pi * k / n + turn for k in range(n))] for b in (-0.25, 0.75)]
        top = bm.verts.new(Vector(pos) + z * r * scale[2])
        for k in range(n):
            q = (k + 1) % n
            bm.faces.new((rows[0][k], rows[0][q], rows[1][q], rows[1][k]))
            bm.faces.new((rows[1][k], rows[1][q], top))
    add_open(m, label, color, shape, middle=tuple(Vector(pos) - z * r))


def tub(cx, cz, w, d, n=12, square=5.0):
    """O contorno de uma caixa de canto redondo, visto de cima: y -> os pontos (meia largura w, meio fundo d); k estica."""
    def ring(y, k=1.0):
        return [Vector((cx + w * k * power(math.sin(2 * math.pi * i / n), 2 / square), y, cz - d * k * power(math.cos(2 * math.pi * i / n), 2 / square))) for i in range(n)]
    return ring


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
    painted(m, skin, (at @ Vector((bend(-1), 0, half)), at @ Vector((bend(1), 0, -half))), lambda j, k: ("HandRPrancha", (deck if k < 4 else keel)[j + 1]), tuple(at @ Vector((0, 0, 0))))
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
# Seu Tião
# ---------------------------------------------------------------------------

def picole(m, at, colors, stick, tall=0.62, w=0.2, d=0.115, n=6):
    """Um picolé gordo em pé no quadro `at` (o pé do palito): colors = (embaixo, em cima), (rótulo, cor) de cada metade."""
    rows = [[at @ Vector((w * k * math.cos(2 * math.pi * i / n), 0.16 + tall * h, d * k * math.sin(2 * math.pi * i / n))) for i in range(n)] for h, k in ((0.0, 0.9), (0.5, 1.0), (0.82, 0.88), (0.96, 0.52))]
    painted(m, rows, (at @ Vector((0, 0.15, 0)), at @ Vector((0, 0.16 + tall, 0))), lambda j, k: colors[0 if j < 1 else 1], tuple(at @ Vector((0, 0.16 + tall / 2, 0))))
    m.sweep(*stick, [at @ Vector((0, -0.06, 0)), at @ Vector((0, 0.24, 0))], 0.05, segments=4)


def vendedor():
    m, who = Gente("PovVendedor", RUA_TRIS), Medida("Vendedor")
    skin, white, orange, foam = lp.rgb(98, 62, 44), lp.rgb(246, 244, 240), lp.rgb(255, 122, 28), lp.rgb(250, 252, 255)
    pink, lime, sun, choco, wood = lp.rgb(255, 84, 134), lp.rgb(120, 210, 70), lp.rgb(255, 206, 56), lp.rgb(98, 54, 34), lp.rgb(232, 190, 130)
    aqua, navy, green = lp.rgb(86, 204, 228), lp.rgb(58, 68, 140), lp.rgb(40, 150, 90)
    y, t = HEAD_Y, who.tall
    # o boné: gomos branco e laranja, o botão, a aba levantada (o olho fica livre) e o pano que cobre a nuca
    line = (50, 58, 76, 80, 80)
    rows = [[skull(30 * k - 30, around(line, 30 * k - 30) * u, g) for k in range(12)] for u, g in ((1.0, 0.03), (0.94, 0.11), (0.6, 0.14), (0.28, 0.13))]
    painted(m, rows, (None, (0, y + 0.95, 0)), lambda j, k: (("HeadBone", foam) if k // 2 % 2 else ("HeadAba", orange)), (0, y, 0))
    m.sphere("HeadAba", orange, 0.09, (0, y + 0.96, 0), scale=(1, 0.7, 1), segments=6, rings=3)
    brim(m, "HeadAba", orange, 49, 0.46, grow=0.12, span=68, drop=-0.1, cols=6)

    for turn in (90, 150, 210):  # o pano da nuca segue os gomos: uma prega em cada um
        def flap(bm, turn=turn):
            rows = []
            for i in range(3):
                a = turn + 30 * i
                rows.append([bm.verts.new(p) for p in (skull(a, 62, 0.13), skull(a, 88, 0.16 + 0.05 * (i % 2)), skull(a, 90, 0.34 if i % 2 else 0.18) + Vector((0, -0.5 - 0.06 * (i % 2), 0.02)), skull(a, 100, 0.02))])
            for a, b in zip(rows, rows[1:]):
                for r in range(3):
                    bm.faces.new((a[r], b[r], b[r + 1], a[r + 1]))
            for a in ([rows[0]] if turn == 90 else [rows[-1]] if turn == 210 else []):
                bm.faces.new(a[1:])
        add_open(m, *(("HeadBone", foam) if turn == 150 else ("HeadAba", orange)), flap, middle=(0, y, 0))
    # os olhos, o narigão e a sobrancelha de vovô
    for s, big in ((-1, 1.04), (1, 1.0)):
        w, h = 0.19 * big, 0.215 * big
        on = eye(m, s * 0.225, 0.14, w, h, 0.17, (s * 0.19, 0.13, 0.08, 0.098), n=10)
        if s > 0:
            wink(m, skin, s * 0.225, 0.14, w, h, on)
        strand(m, "HeadBarba", white, [face(s * a, b, 0.07) for a, b in ((0.08, 0.5), (0.24, 0.53), (0.42, 0.43), (0.57, 0.24))], [0.06, 0.09, 0.075], 0.8, (0, y, 0), 5)
    nose = face(0, -0.08)
    m.sphere("HeadNariz", lp.rgb(134, 82, 58), 0.2, (0, nose.y, nose.z - 0.08), scale=(1.12, 0.86, 0.9), segments=7, rings=5)
    # a barba: cacho por cacho, de orelha a orelha; o bigode por cima e, no meio, o sorriso com o dente de ouro
    for s in (-1, 1):
        for turn, down, grow, r in ((87, 80, 0.0, 0.17), (80, 103, 0.03, 0.27), (56, 122, 0.05, 0.33)):
            p = skull(s * turn, down, grow - 0.06)
            puff(m, "HeadBarba", white, p, r, p - Vector((0, y + 0.1, 0.1)), n=8, turn=turn)
        puff(m, "HeadBarba", white, (s * 0.27, y - 0.72, -0.42), 0.31, (s * 0.5, -0.3, -1), n=8, turn=0.3)
        strand(m, "HeadBarba", white, [face(s * a, b, g) for a, b, g in ((0.02, -0.2, 0.08), (0.2, -0.2, 0.14), (0.4, -0.3, 0.13), (0.56, -0.24, 0.1), (0.66, -0.1, 0.06))], [0.09, 0.13, 0.12, 0.08], 0.8, (0, y, 0), 6)
    puff(m, "HeadBarba", white, (0, y - 0.94, -0.44), 0.33, (0, -0.5, -1), n=8)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.42, 0.25, 0.05, 0.19, 8), 0.17, rings=1, edge=0.05)
    patch(m, "HeadDente", TEETH, [(-0.2, -0.36), (0, -0.4), (0.2, -0.365), (0.17, -0.46), (0, -0.49), (-0.17, -0.46)], 0.195, rings=1, edge=0.16)
    patch(m, "HeadOuro", GOLD, [(0.05, -0.395), (0.14, -0.38), (0.125, -0.49), (0.055, -0.495)], 0.21, rings=1, edge=0.18)
    # o isopor: a caixa de canto redondo, a tampa laranja um pouco torta e os picolés espetados nela
    cx, cz, y0, y1 = 0.0, -1.1, 1.6, 2.5
    ring = tub(cx, cz, 0.92, 0.54)
    painted(m, [ring(y0, 0.9), ring(y0 + 0.1), ring(y1 - 0.02, 1.0)], ((cx, y0 - 0.02, cz), None), lambda j, k: ("TorsoIsopor", foam), (cx, 2.1, cz))
    skew = lp.place((cx, 0, cz), (0, 4, 1.0))
    top = tub(0, 0, 0.92, 0.54)
    painted(m, [[skew @ p for p in top(yy, k)] for yy, k in ((y1 - 0.09, 0.98), (y1 - 0.07, 1.12), (y1 + 0.1, 1.13), (y1 + 0.18, 1.03))], (None, skew @ Vector((0, y1 + 0.2, 0))), lambda j, k: ("TorsoTampa", orange), (cx, y1, cz))
    stick = ("TorsoPalito", wood)
    P, L, S, C = ("TorsoPicole1", pink), ("TorsoPicole2", lime), ("TorsoPicole3", sun), ("TorsoPicole4", choco)
    for x, z, tilt, yaw, tall, colors in ((-0.62, -0.12, 9, 12, 0.5, (P, P)), (-0.2, -0.24, -5, -8, 0.6, (S, C)), (0.24, -0.1, 5, 10, 0.52, (L, L)), (0.63, -0.22, -10, -14, 0.56, (P, S))):
        picole(m, seat((cx + x, y1 + 0.17, cz + z), (0, yaw, tilt)), colors, stick, tall)

    def front(a, b, g=0.0):
        return Vector((cx + a, 2.04 + b, cz - 0.545 * (1 - 0.1 * (a / 0.8) ** 2) - g))
    patch(m, "TorsoAdesivo", aqua, oval(0, 0, 0.42, 0.36, 14), 0.03, where=front, rings=1, edge=0.01, middle=(cx, 2.1, cz))
    patch(m, "TorsoPicole1", pink, [(-0.13, -0.08), (0.13, -0.08), (0.13, 0.14), (0.08, 0.24), (0, 0.27), (-0.08, 0.24), (-0.13, 0.14)], 0.05, where=front, rings=1, edge=0.035, middle=(cx, 2.1, cz))
    patch(m, "TorsoPalito", wood, [(-0.035, -0.26), (0.035, -0.26), (0.035, -0.07), (-0.035, -0.07)], 0.045, where=front, rings=1, edge=0.035, middle=(cx, 2.1, cz))
    # a correia no pescoço, a toalha no ombro e a pochete
    for s in (-1, 1):
        m.sweep("TorsoCorreia", green, [Vector((s * 0.9, y1 - 0.1, cz + 0.2)), Vector((s * 0.66, 3.02 * t, -0.62)), Vector((s * 0.42, 3.44 * t, -0.2)), Vector((s * 0.16, 3.56 * t, 0.3))], 0.055, segments=4)
    body = who.loft(TORSO)
    spots = [(x, up * t, side, k) for x, up, side, k in ((-0.42, 2.66, -1, 1.1), (-0.44, 3.0, -1, 1.0), (-0.45, 3.26, -1, 1.0), (-0.45, 3.26, 1, 1.0), (-0.42, 2.94, 1, 1.05), (-0.36, 2.5, 1, 1.3))]

    def towel(bm):
        rows = [[bm.verts.new(body.face(x + a * k, up + a * (k - 1), g * k * k, side)) for a, g in ((-0.17, 0.0), (-0.15, 0.09), (0.15, 0.09), (0.17, 0.0))] for x, up, side, k in spots]
        for a, b in zip(rows, rows[1:]):
            for r in range(3):
                bm.faces.new((a[r], a[r + 1], b[r + 1], b[r]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
    add_open(m, "TorsoToalha", aqua, towel, middle=(-0.44, 2.9, 0))
    hips = who.loft(HIPS)
    stripe(m, "HipPochete", navy, hips, 2.06 * t, 0.07, 10, 0.05)
    m.sphere("HipPochete", navy, 0.3, (0.44, 1.98 * t, 0.44), rot=(0, 32, 0), scale=(1.3, 0.78, 0.62), segments=8, rings=5)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Norberto
# ---------------------------------------------------------------------------

def executivo():
    m, who = Gente("PovExecutivo", RUA_TRIS), Medida("Executivo")
    skin, tired, hair = lp.rgb(240, 194, 160), lp.rgb(214, 152, 138), lp.rgb(74, 46, 34)
    suit, dark, white, red = lp.rgb(52, 62, 104), lp.rgb(34, 40, 74), lp.rgb(250, 250, 248), lp.rgb(228, 40, 52)
    case, flap, gold, coffee, cream = lp.rgb(150, 88, 48), lp.rgb(108, 58, 32), GOLD, lp.rgb(96, 56, 34), lp.rgb(255, 246, 226)
    y, t = HEAD_Y, who.tall
    # o cabelo só dos lados e as mechas compridas que tentam tapar a careca (uma delas já desistiu)
    fringe(m, "HeadCabelo", hair, (100, 100, 100, 116, 120), 58, 10, sides=(64, 296), grow=(-0.01, 0.12, 0.1, -0.02))
    for k, d in enumerate((14, 28, 42)):  # d = a distância do alto para a testa: a pele aparece no meio delas
        strand(m, "HeadCabelo", hair, [skull(-84, 64, 0.06), skull(-60, 38 + 5 * k, 0.035), skull(-18, d + 2, 0.035), skull(36, d + 5, 0.03), skull(70, 46 + 4 * k, 0.035), skull(82, 62 + 4 * k, 0.06)], [0.055, 0.06, 0.06, 0.06, 0.045], 0.7, None, 5)
    strand(m, "HeadCabelo", hair, bend([skull(-80, 54, 0.02), (-0.6, y + 0.86, 0.02), (-0.3, y + 1.26, 0.02), (0.14, y + 1.36, 0.0), (0.42, y + 1.12, -0.03), (0.38, y + 0.94, -0.05)], 9), [0.09, 0.1, 0.105, 0.105, 0.1, 0.09, 0.075, 0.055], 0.42, (-0.1, y + 0.6, 0), 5)
    # os olhos de quem não dormiu, a sobrancelha aflita, o nariz comprido e a boca torta
    for s, big in ((-1, 1.08), (1, 0.98)):
        w, h = 0.195 * big, 0.225 * big
        on = eye(m, s * 0.225, 0.12, w, h, 0.17, (s * 0.2, 0.09, 0.074, 0.092), n=10)
        if s > 0:
            wink(m, skin, s * 0.225, 0.12, w, h, on)
        lid(m, "HeadOlheira", tired, s * 0.225, 0.12, w, h, on, 0.42, slant=0.02, n=7)
        patch(m, "HeadOlheira", tired, [(s * 0.225 + w * u, 0.12 + h * v) for u, v in ((-0.95, -0.5), (-0.55, -0.9), (0, -1.05), (0.55, -0.9), (0.95, -0.5), (0.8, -1.05), (0, -1.5), (-0.8, -1.05))], 0.05, rings=1, edge=0.03)
        strand(m, "HeadCabelo", hair, [face(s * a, b, 0.05) for a, b in ((0.08, 0.53), (0.22, 0.5), (0.36, 0.42), (0.48, 0.3))], [0.045, 0.06, 0.05], 0.7, (0, y, 0), 5)
    nose = face(0, -0.1)
    m.lathe("HeadNariz", lp.rgb(248, 176, 150), [(0, -0.2), (0.12, -0.15), (0.155, -0.04), (0.11, 0.12), (0.05, 0.28), (0, 0.32)], (0, nose.y - 0.03, nose.z - 0.1), (16, 0, 0), segments=7)
    patch(m, "HeadBoca", MOUTH, [(-0.22, -0.6), (-0.19, -0.5), (-0.09, -0.44), (0.05, -0.43), (0.17, -0.48), (0.23, -0.57), (0.12, -0.61), (-0.02, -0.59), (-0.12, -0.63)], 0.05, rings=1, edge=-0.005)
    patch(m, "HeadDente", TEETH, [(-0.17, -0.505), (-0.08, -0.455), (0.05, -0.445), (0.15, -0.49), (0.14, -0.535), (0.04, -0.51), (-0.08, -0.52), (-0.15, -0.555)], 0.07, rings=1, edge=0.035)
    # o paletó aberto com a lapela, o colarinho aberto, o cinto e o punho da camisa
    body = who.loft(TORSO)
    coat = Loft([(a * t, w * who.wide, d * who.wide, 0, 0, 2.5) for a, w, d in ((1.6, 0.74, 0.54), (2.1, 0.68, 0.48), (2.6, 0.66, 0.48), (2.98, 0.74, 0.48), (3.22, 0.72, 0.44), (3.42, 0.52, 0.35), (3.52, 0.3, 0.27))])

    def cloth(a, b, g=0.0):
        return coat.point(a, b * t, g)
    wrap(m, "TorsoPaleto", suit, coat, lambda v: (27 - 5 * v, 333 + 5 * v), [a * t for a in (1.6, 2.1, 2.98, 3.23, 3.42, 3.5)], 0.05, cols=11)
    for s in (-1, 1):
        patch(m, "TorsoLapela", dark, [(s * a, b) for a, b in ((23, 2.42), (24, 2.8), (24, 3.2), (34, 3.46), (56, 3.44), (54, 3.3), (43, 3.22), (56, 3.14), (45, 2.78))], 0.1, where=cloth, rings=1, edge=0.07, middle=(0, 2.9 * t, 0.4))
        patch(m, "TorsoCamisa", white, [(s * a, b * t) for a, b in ((0.03, 3.33), (0.17, 3.47), (0.32, 3.42), (0.25, 3.14))], 0.1, where=body.face, rings=1, edge=0.06, middle=(0, 3.2 * t, 0.4))
        stripe(m, "Fore%sPunho" % ("L" if s < 0 else "R"), white, who.loft(FORE, s), 1.9 * t, 0.06, 8, 0.04)
    patch(m, "TorsoLapela", dark, [(-31, 2.05), (-31, 2.2), (0, 2.2), (31, 2.2), (31, 2.05), (0, 2.05)], -0.01, where=cloth, rings=1, edge=-0.075, middle=(0, 2.05 * t, 0.4))
    # a gravata frouxa: o nó torto e a tira comprida, que entorta e levanta a ponta
    knot = body.face(0.02, 3.2 * t, 0.06)
    puff(m, "TorsoGravata", red, knot, 0.12, (0, 0, -1), (1.0, 1.0, 0.9), n=6)
    tie = [body.face(0.02, 3.18 * t, 0.09), body.face(0.05, 2.98 * t, 0.13), body.face(-0.01, 2.66 * t, 0.15), body.face(-0.1, 2.36 * t, 0.17), Vector((-0.22, 2.06 * t, -0.64)), Vector((-0.35, 1.82 * t, -0.82)), Vector((-0.4, 1.72 * t, -0.96))]
    strand(m, "TorsoGravata", red, tie, [0.06, 0.1, 0.125, 0.15, 0.175, 0.17], 0.22, (0, 2.5 * t, 3), 6)
    # o café, deitado no boneco em pé: com o antebraço para a frente ele fica em pé
    cup = who.at(0.8, 1.68, 0)
    rows = [[cup + Vector((r * math.cos(math.pi * k / 4), r * math.sin(math.pi * k / 4), z)) for k in range(8)] for z, r in ((0.14, 0.13), (-0.1, 0.15), (-0.34, 0.175), (-0.42, 0.18), (-0.43, 0.205), (-0.5, 0.19))]
    painted(m, rows, (cup + Vector((0, 0, 0.15)), cup + Vector((0, 0, -0.52))), lambda j, k: ("HandRTampa", coffee) if j in (1, 3, 4, 5) else ("HandRCopo", cream), tuple(cup + Vector((0, 0, -0.2))))
    # a maleta de canto redondo cuspindo papel, com a alça na mão, e o relógio
    hold = who.at(-1.06, 0.94, 0)
    rows = [[hold + Vector((x, 0.5 * k * power(math.cos(2 * math.pi * i / 12), 0.42), 0.72 * k * power(math.sin(2 * math.pi * i / 12), 0.42))) for i in range(12)] for x, k in ((-0.2, 0.88), (-0.15, 1.0), (0.15, 1.0), (0.2, 0.88))]
    painted(m, rows, (hold + Vector((-0.21, 0, 0)), hold + Vector((0.21, 0, 0))), lambda j, k: ("HandLMaleta", flap if k in (0, 1, 2, 9, 10, 11) else case), tuple(hold))
    m.sweep("HandLMaleta", flap, [hold + Vector((0, a, b)) for a, b in ((0.44, -0.25), (0.68, -0.18), (0.68, 0.18), (0.44, 0.25))], 0.06, segments=5)
    for z in (-0.42, 0.42):
        for s in (-1, 1):
            puff(m, "HandLFecho", gold, hold + Vector((s * 0.17, 0.0, z)), 0.1, (s, 0, 0), (1.0, 1.0, 0.7), n=5)
    for z, tilt, up in ((0.52, 0.18, 0.3), (0.36, -0.12, 0.2), (-0.5, -0.24, 0.26)):
        paper(m, "HandLPapel", white, [hold + Vector((0.02 * a, 0.36 + up * b, z + tilt * c)) for a, b, c in ((0, 0, 0), (1, 0.6, 0.4), (5, 1.15, 1.2))], (0.03, 0.05 * tilt / abs(tilt), -0.17))
    fore = who.loft(FORE, -1)
    stripe(m, "ForeLRelogio", gold, fore, 2.06 * t, 0.045, 8, 0.05)
    puff(m, "ForeLRelogio", gold, fore.point(0, 2.06 * t, 0.02), 0.14, (0, 0, -1), (1, 1, 0.6), n=7)
    return who.settle(m)


# ---------------------------------------------------------------------------

MAKERS = {"PovSurfista": surfista, "PovVendedor": vendedor, "PovExecutivo": executivo}


def build(only=None):
    return [make() for name, make in MAKERS.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
