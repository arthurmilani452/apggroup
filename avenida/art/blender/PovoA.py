"""Metade do povo da rua (Config.PedestrianLook.People), refeita: seis pessoas que passeiam na calçada e o que é só de cada uma.

  PovVendedor     Seu Tião, do picolé: a barba branca em cachos com a boca no meio, o boné de gomo com o pano na nuca, o isopor com os picolés espetados na tampa
  PovExecutivo    Norberto, atrasado: a mecha por cima da careca, a olheira, a gravata comprida e torta, o copo de café e a maleta cuspindo papel
  PovDJ           DJ Nati: as tranças que saem do alto como uma fonte, de conta acesa na ponta, o óculos de aro aceso, a jaqueta fofa e a caixa de som de tubo no ombro
  PovJardineiro   Seu Chico: o chapéu de palha furado jogado para trás, o bigodão, o capim na boca, o macacão com a ferramenta no bolso, o regador e a espada-de-são-jorge
  PovMadame       Dona Vivi: o lenço de bolinha, os óculos enormes escorregados na ponta do nariz, a gola de pelo, as pérolas e o vira-lata caramelo, bravo, na bolsa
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
from mathutils.bvhtree import BVHTree  # noqa: E402
from Pedestres import ARM, BELLY, FORE, HEAD_Y, HIPS, LEG, SHORTS, SKULL, TORSO, Loft, add_open, around, band, brim, face, fringe, loft, oval, patch, power, shape_shell, shell, skull, smile, wrap  # noqa: E402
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


def braid(m, label, color, path, r, rows, thin=0.6, n=3):
    """Uma trança: nós gordos e apertos, um girado do outro, que nem corda, e a ponta em bico."""
    pts = bend(path, rows + 1)

    def shape(bm):
        rings, side = [], Vector((1, 0, 0.3))
        for i in range(rows):
            way = (pts[i + 1] - pts[max(i - 1, 0)]).normalized()
            side = (side - way * side.dot(way)).normalized()  # o mesmo lado de um anel para o outro: não torce na curva
            up, k = side.cross(way), r * (1 if i % 2 else thin) * (1 - 0.18 * i / rows)
            rings.append([bm.verts.new(pts[i] + (side * math.cos(a) + up * math.sin(a)) * k) for a in (2 * math.pi * (j + 0.5 * (i % 2)) / n for j in range(n))])
        for i, (a, b) in enumerate(zip(rings, rings[1:])):
            for j in range(n):
                q = (j + 1) % n
                if i % 2:  # o anel de cima está meio passo à frente
                    bm.faces.new((a[j], a[q], b[q]))
                    bm.faces.new((a[j], b[q], b[j]))
                else:
                    bm.faces.new((a[j], a[q], b[j]))
                    bm.faces.new((a[q], b[q], b[j]))
        tip = bm.verts.new(pts[-1])
        for j in range(n):
            bm.faces.new((rings[-1][j], rings[-1][(j + 1) % n], tip))
        bm.faces.new(rings[0])
    m.add(label, color, shape)
    return pts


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


def leaves(m, label, color, faces, material=""):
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
    m.join(label, color, material, mesh)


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


def painted(m, rows, tips, paint, middle, material=""):
    """Uma casca só, com cada face da cor dela (a prancha, o boné de gomo, o picolé de dois sabores): rows = voltas de pontos, tips = os pontos que fecham o começo e
    o fim (None = aberta), paint(volta, coluna) -> (rótulo, cor) ou (rótulo, cor, material), com a volta de -1 (o começo) até a última, e middle = o meio dela, de onde as faces olham para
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
    for (label, color, *glow), mine in groups.items():
        leaves(m, label, color, mine, *(glow or [material]))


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


def blot(m, label, color, at, out, turn, up, r, size, n=5):
    """Uma pinta de bicho no puff que está em `at` virado para `out`: turn e up (graus) dizem para que lado dele ela vai. Uma face só, torta, deitada na pele."""
    out = Vector(out).normalized()
    x = Vector((0, 1, 0)).cross(out).normalized()
    way = out.copy()
    way.rotate(Matrix.Rotation(math.radians(up), 3, x))
    way.rotate(Matrix.Rotation(math.radians(turn), 3, "Y"))
    u = Vector((0, 1, 0)).cross(way).normalized()
    v = way.cross(u)
    leaves(m, label, color, [[Vector(at) + way * r * 0.94 + (u * math.cos(a) * 1.25 + v * math.sin(a)) * size * (0.75 if k % 2 else 1.1) for k, a in ((k, 2 * math.pi * k / n + turn) for k in range(n))]])


def printed(m, label, color, cloth, where, r, lift=0.03, n=7):
    """A estampa de bolinha: cada uma é uma face só, deitada na face do pano em que cai, e por isso sai inteira (a dobra não corta). cloth = a forma do pano na
    cabeça e where = [(volta, graus a partir do topo)]."""
    bm, heart = lp.bmesh.new(), Vector((0, HEAD_Y, 0))
    cloth(bm)
    bm.normal_update()
    tree, faces = BVHTree.FromBMesh(bm), []
    for turn, down in where:
        way = (skull(turn, down) - heart).normalized()
        hit, out, _, _ = tree.ray_cast(heart, way)
        out = out if out.dot(way) > 0 else -out
        x = Vector((0, 1, 0)).cross(out).normalized()
        y = out.cross(x)
        faces.append([hit + out * lift + (x * math.cos(a) + y * math.sin(a)) * r for a in (2 * math.pi * k / n for k in range(n))])
    bm.free()
    leaves(m, label, color, faces)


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
# DJ Nati
# ---------------------------------------------------------------------------

def hoop(m, label, color, points, r, n=3, material="Neon"):
    """Um aro fino e fechado por cima de um contorno: points = [(ponto, para fora)]. O aro do óculos."""
    def shape(bm):
        rings, k = [], len(points)
        for i, (p, out) in enumerate(points):
            way = (points[(i + 1) % k][0] - points[i - 1][0]).normalized()
            side = way.cross(out).normalized()
            rings.append([bm.verts.new(p + (side * math.cos(a) + out * math.sin(a)) * r) for a in (math.pi / 2 + 2 * math.pi * j / n for j in range(n))])
        for i in range(k):
            a, b = rings[i], rings[(i + 1) % k]
            for j in range(n):
                bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    m.add(label, color, shape, material=material)


def dj():
    m, who = Gente("PovDJ", RUA_TRIS), Medida("DJ")
    skin, hair, jacket, dark, gray = lp.rgb(94, 58, 43), lp.rgb(52, 32, 62), lp.rgb(104, 50, 186), lp.rgb(34, 32, 48), lp.rgb(112, 108, 136)
    pink, cyan, lip, cup = lp.rgb(255, 60, 172), lp.rgb(50, 240, 255), lp.rgb(196, 74, 214), lp.rgb(248, 248, 252)
    y, t = HEAD_Y, who.tall
    # o cabelo puxado para o alto e as tranças que caem em volta como uma fonte; a conta acesa quase na ponta
    shell(m, "HeadCabelo", hair, (44, 54, 80, 108, 114), 0.06, segments=12, rows=2, top=0.03)
    knot = Vector((0.0, y + 0.82, 0.16))
    m.torus("HeadPonta", cyan, 0.24, 0.075, tuple(knot + Vector((0, 0.05, 0))), (10, 0, 0), segments=6, tube_segments=3, material="Neon")
    for k, path in enumerate((((-0.52, 1.36, -0.12), (-1.06, 0.66, -0.4), (-1.2, -0.2, -0.46), (-1.12, -0.98, -0.42)), ((-0.56, 1.42, 0.42), (-1.06, 0.5, 0.72), (-1.16, -0.5, 0.84), (-1.0, -1.42, 0.8)),
                              ((-0.08, 1.4, 0.68), (-0.16, 0.4, 1.12), (-0.2, -0.7, 1.16), (-0.14, -1.72, 1.02)), ((0.44, 1.4, 0.5), (0.78, 0.5, 0.92), (0.84, -0.3, 1.02), (0.78, -1.1, 0.98)),
                              ((0.42, 1.36, 0.0), (0.94, 1.14, -0.16), (1.36, 0.62, -0.26)))):
        pts = braid(m, "HeadCabelo", hair, [knot, *(Vector((a, y + b, c)) for a, b, c in path)], 0.21, 9 if k < 4 else 7)
        way = (pts[-1] - pts[-2]).normalized()
        at = Matrix.Translation(pts[-2] + way * 0.04) @ Vector((0, 1, 0)).rotation_difference(way).to_matrix().to_4x4()
        rows = [[at @ Vector((r * math.cos(2 * math.pi * j / 5), h, r * math.sin(2 * math.pi * j / 5))) for j in range(5)] for h, r in ((-0.15, 0.1), (0.0, 0.205), (0.15, 0.08))]
        painted(m, rows, (None, None), lambda a, b, k=k: ("HeadPonta", cyan) if k % 2 else ("HeadOculos", pink), tuple(at @ Vector((0, 0, 0))), "Neon")
    # os olhos de quem manda na festa, com a sombra roxa, atrás do óculos de aro aceso; um sorriso de lado
    for s in (-1, 1):
        w, h = 0.185, 0.21
        on = eye(m, s * 0.245, 0.12, w, h, 0.15, (s * 0.215, 0.1, 0.078, 0.096), n=9)
        if s > 0:
            wink(m, skin, s * 0.245, 0.12, w, h, on)
        lid(m, "HeadSombra", lip, s * 0.245, 0.12, w, h, on, 0.34 if s < 0 else 0.5, slant=-0.03, n=6)
        rim = [face(s * 0.265 + 0.26 * power(math.cos(a), 0.7), 0.115 + 0.255 * power(math.sin(a), 0.7), 0.13) for a in (2 * math.pi * (i + 0.5) / 8 for i in range(8))]
        hoop(m, "HeadOculos", pink, [(p, (p - Vector((0, y, 0))).normalized()) for p in rim], 0.036)
        strand(m, "HeadCabelo", hair, [face(s * a, b + (0.06 if s > 0 else 0), 0.045) for a, b in ((0.08, 0.45), (0.24, 0.51), (0.4, 0.47), (0.54, 0.35))], [0.04, 0.05, 0.045], 0.8, (0, y, 0), 4)
    patch(m, "HeadSombra", lip, [(-0.24, -0.36), (-0.1, -0.325), (0, -0.35), (0.1, -0.315), (0.3, -0.27), (0.26, -0.44), (0.1, -0.56), (-0.08, -0.54), (-0.2, -0.46)], 0.05, rings=1, edge=-0.01)
    patch(m, "HeadBoca", MOUTH, [(-0.18, -0.375), (0, -0.385), (0.12, -0.36), (0.25, -0.315), (0.2, -0.43), (0.08, -0.51), (-0.06, -0.49), (-0.14, -0.44)], 0.075, rings=1, edge=0.03)
    patch(m, "HeadDente", TEETH, [(-0.14, -0.385), (0, -0.395), (0.12, -0.37), (0.22, -0.335), (0.19, -0.4), (0.08, -0.45), (-0.05, -0.445), (-0.12, -0.42)], 0.095, rings=1, edge=0.06)
    # o fone branco: a concha com o anel aceso e o arco
    for s in (-1, 1):
        rows = [[Vector((s * x, y - 0.04 + r * math.cos(2 * math.pi * j / 8), 0.04 + r * math.sin(2 * math.pi * j / 8))) for j in range(8)] for x, r in ((0.7, 0.27), (0.94, 0.29), (1.0, 0.2), (1.02, 0.11))]
        painted(m, rows, (None, Vector((s * 1.0, y - 0.04, 0.04))), lambda a, b: ("HeadPonta", cyan, "Neon") if a == 1 else ("HeadFone", cup), (s * 0.7, y - 0.04, 0.04))
    strand(m, "HeadFone", cup, [skull(a, b, g) for a, b, g in ((-90, 80, 0.14), (-90, 50, 0.17), (-90, 20, 0.12), (90, 20, 0.12), (90, 50, 0.17), (90, 84, 0.14))], [0.11] * 5, 0.5, None, 4)
    # a jaqueta curta e fofa, aberta: a beirada da frente é o zíper aceso; a manga arregaçada
    puffs = ((2.24, 0.6, 0.48), (2.34, 0.79, 0.62), (2.68, 0.84, 0.66), (2.8, 0.74, 0.56), (2.92, 0.84, 0.66), (3.2, 0.83, 0.61), (3.42, 0.58, 0.44), (3.62, 0.62, 0.5))
    coat, cols, gap = Loft([(a * t, w * who.wide, d * who.wide, 0, 0, 2.3) for a, w, d in puffs]), 9, 24

    def side(i):
        return gap + (360 - 2 * gap) * i / cols

    def shape(bm):
        rows = [[bm.verts.new(coat.point(side(i), a * t)) for i in range(cols + 1)] for a, _, _ in puffs]
        for a, b in zip(rows, rows[1:]):
            for i in range(cols):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        low = [bm.verts.new(coat.point(side(i), puffs[0][0] * t + 0.03, -0.14)) for i in range(cols + 1)]
        for i in range(cols):
            bm.faces.new((rows[0][i], rows[0][i + 1], low[i + 1], low[i]))
        for i in (0, cols):  # a beirada da frente entra até o corpo
            deep = [bm.verts.new(coat.point(side(i), a * t, -0.24)) for a, _, _ in puffs]
            for k in range(len(rows) - 1):
                bm.faces.new((rows[k][i], rows[k + 1][i], deep[k + 1], deep[k]))
    add_open(m, "TorsoJaqueta", jacket, shape, middle=(0, 2.9 * t, 0))
    for s in (-1, 1):
        def zipper(bm, s=s):
            rows = [[bm.verts.new(coat.point(s * a, h * t, g)) for a, g in ((gap + 1.5, 0.012), (gap - 2, 0.0))] for h, _, _ in puffs]
            for a, b in zip(rows, rows[1:]):
                bm.faces.new((a[0], a[1], b[1], b[0]))
        add_open(m, "TorsoZiper", cyan, zipper, middle=(0, 2.9 * t, 0), material="Neon")
        arm = who.loft(ARM, s)

        def sleeve(bm, arm=arm):
            rows = [[bm.verts.new(arm.point(360 * i / 8, a * t, g)) for i in range(8)] for a, g in ((3.34, 0.02), (3.18, 0.19), (2.68, 0.21), (2.46, 0.04))]
            for a, b in zip(rows, rows[1:]):
                for i in range(8):
                    bm.faces.new((a[i], a[(i + 1) % 8], b[(i + 1) % 8], b[i]))
        add_open(m, "Arm%sJaqueta" % ("L" if s < 0 else "R"), jacket, sleeve, middle=tuple(arm.point(0, 2.9 * t, -0.24)))
    # a caixa de som de tubo no ombro direito, com o alto-falante virado para a frente
    c = who.at(1.36, 0, 0.0)
    c.y = 3.9 * t
    line = ((-0.6, 0.13), (-0.74, 0.33), (-0.76, 0.41), (-0.66, 0.45), (-0.5, 0.45), (-0.4, 0.45), (0.4, 0.45), (0.5, 0.45), (0.7, 0.42))
    rows = [[c + Vector((r * math.cos(2 * math.pi * j / 9), r * math.sin(2 * math.pi * j / 9), z)) for j in range(9)] for z, r in line]

    def tube(j, k):
        return ("TorsoCone", gray) if j == 0 else ("TorsoAlto", pink, "Neon") if j == 1 else ("TorsoZiper", cyan, "Neon") if j in (4, 6) else ("TorsoSom", dark)
    painted(m, rows, (c + Vector((0, 0, -0.68)), c + Vector((0, 0, 0.74))), tube, tuple(c))
    m.sweep("TorsoSom", dark, [c + Vector((0, a, b)) for a, b in ((0.4, -0.38), (0.64, -0.28), (0.64, 0.28), (0.4, 0.38))], 0.055, segments=4)
    stripe(m, "ForeLPulseira", cyan, who.loft(FORE, -1), 2.02 * t, 0.05, 8, 0.05)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Seu Chico
# ---------------------------------------------------------------------------

def jardineiro():
    m, who = Gente("PovJardineiro", RUA_TRIS), Medida("Jardineiro")
    skin, gray, straw, ribbon, blush = lp.rgb(194, 139, 97), lp.rgb(214, 210, 208), lp.rgb(240, 200, 104), lp.rgb(122, 54, 40), lp.rgb(222, 112, 84)
    denim, pocket, brass, steel, coral = lp.rgb(54, 100, 176), lp.rgb(38, 74, 138), lp.rgb(255, 206, 70), lp.rgb(176, 186, 196), lp.rgb(248, 126, 90)
    clay, leaf, edge, can, red, petal, grass = lp.rgb(204, 96, 56), lp.rgb(46, 148, 78), lp.rgb(236, 226, 112), lp.rgb(255, 190, 40), lp.rgb(236, 90, 60), lp.rgb(255, 128, 176), lp.rgb(150, 200, 72)
    y, t = HEAD_Y, who.tall
    # o chapéu de palha jogado para trás: a copa amassada, a aba desfiada, a fita, a flor e o furo de onde sai o cabelo
    hat = Matrix.Translation(Vector((0, y + 0.38, 0.18))) @ Matrix.Rotation(math.radians(27), 4, "X")
    crown = [(-0.06, 0.79), (0.26, 0.77), (0.5, 0.58)]

    def on_hat(turn, h, g=0.0):
        r = Ladroes.curve(crown, h) + g
        return hat @ Vector((r * math.sin(math.radians(turn)), h, -0.95 * r * math.cos(math.radians(turn))))
    painted(m, [[on_hat(30 * k, h) for k in range(12)] for h, _ in crown], (None, hat @ Vector((0, 0.56, 0))), lambda j, k: ("HeadChapeu", straw), tuple(hat @ Vector((0, 0.2, 0))))

    def rim(k, r, h):
        a = 2 * math.pi * k / 12
        return hat @ Vector((r * math.sin(a), h + 0.05 * math.sin(3 * a + 0.6), -0.95 * r * math.cos(a)))
    painted(m, [[rim(k, *spot(k)) for k in range(12)] for spot in (lambda k: (0.76, 0.04), lambda k: ((1.2, 1.17, 1.22, 1.03, 1.19, 1.22, 1.18, 1.21, 1.05, 1.2, 1.17, 1.22)[k], 0.0), lambda k: (0.76, -0.06))], (None, None), lambda j, k: ("HeadChapeu", straw), tuple(hat @ Vector((0, 0, 0))))
    painted(m, [[on_hat(30 * k, h, 0.03) for k in range(12)] for h in (0.03, 0.2)], (None, None), lambda j, k: ("HeadFita", ribbon), tuple(hat @ Vector((0, 0.1, 0))))

    def near(turn, up):
        return lambda a, b, g=0.0: on_hat(turn + 80 * a, up + b, g)
    mid = tuple(hat @ Vector((0, 0.2, 0)))
    patch(m, "HeadFita", ribbon, [(-0.22, 0.0), (-0.11, 0.05), (-0.07, 0.15), (0.05, 0.09), (0.21, 0.11), (0.14, -0.01), (0.18, -0.1), (0.02, -0.07), (-0.12, -0.13)], 0.02, where=near(38, 0.4), rings=1, edge=0.005, middle=mid)
    for a, lean, up, ahead in ((-9, -0.16, 0.22, 0.02), (0, 0.06, 0.3, -0.08), (9, 0.26, 0.15, -0.12)):
        root = on_hat(38 + a, 0.4, -0.06)
        strand(m, "HeadCabelo", gray, [root, root + Vector((0.08 + lean * 0.35, up * 0.85, ahead * 0.3)), root + Vector((0.1 + lean, up, ahead))], [0.065, 0.075], 0.7, mid, 4)
    flower(m, "HeadFlor", petal, near(-46, 0.13), 0.2, mid, lift=0.1)
    puff(m, "HeadChapeu", straw, on_hat(-46, 0.13, 0.09), 0.075, on_hat(-46, 0.13, 1) - on_hat(-46, 0.13), n=5)
    # o cabelo que sobra dos lados e na testa, a sobrancelha de moita e o bigodão de ponta virada
    fringe(m, "HeadCabelo", gray, (90, 90, 92, 110, 114), 60, 8, sides=(66, 294), grow=(0.03, 0.1, -0.02))
    for a, b in ((-18, -30), (14, 4)):
        strand(m, "HeadCabelo", gray, [skull(a, 30, 0.02), skull((a + b) / 2, 43, 0.09), skull(b, 55, 0.05)], [0.13, 0.1], 0.6, None, 5)
    for s in (-1, 1):
        w, h = 0.185, 0.21
        on = eye(m, s * 0.225, 0.13, w, h, 0.16, (s * 0.2 - 0.03, 0.115, 0.08, 0.098), n=9)
        if s > 0:
            wink(m, skin, s * 0.225, 0.13, w, h, on)
        strand(m, "HeadCabelo", gray, [face(s * a, b, 0.055) for a, b in ((0.07, 0.47), (0.23, 0.51), (0.41, 0.44), (0.56, 0.26))], [0.065, 0.095, 0.08], 0.8, (0, y, 0), 5)
        patch(m, "HeadNariz", blush, oval(s * 0.5, -0.12, 0.12, 0.1, 7), 0.02, rings=1, edge=-0.01)
        strand(m, "HeadCabelo", gray, [face(s * 0.01, -0.25, 0.1), face(s * 0.2, -0.27, 0.17), face(s * 0.42, -0.38, 0.14), Vector((s * 0.68, y - 0.4, -0.54)), Vector((s * 0.86, y - 0.27, -0.5)), Vector((s * 0.88, y - 0.08, -0.5))], [0.1, 0.15, 0.14, 0.11, 0.07], 0.85, (0, y, 0), 6)
    nose = face(0, -0.08)
    m.sphere("HeadNariz", blush, 0.2, (0, nose.y, nose.z - 0.09), scale=(1.1, 0.95, 0.9), segments=7, rings=5)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.52, 0.22, 0.03, 0.15, 8), 0.06, rings=1, edge=-0.005)
    patch(m, "HeadDente", TEETH, [(-0.16, -0.5), (0, -0.52), (0.16, -0.5), (0.12, -0.57), (0, -0.59), (-0.12, -0.57)], 0.08, rings=1, edge=0.045)
    stalk = [face(-0.12, -0.55, 0.06), Vector((-0.34, y - 0.6, -0.98)), Vector((-0.58, y - 0.5, -1.16))]
    m.sweep("HeadCapim", grass, stalk, 0.024, segments=3)
    strand(m, "HeadCapim", grass, [stalk[2], stalk[2] + Vector((-0.09, 0.05, -0.05)), stalk[2] + Vector((-0.24, 0.17, -0.1))], [0.03, 0.065], 0.8, (0, y - 0.5, -0.4), 4)
    # o macacão: o peito, a cintura, a alça com o botão de latão e o bolso cheio de ferramenta
    belly = who.loft(BELLY)
    wrap(m, "TorsoMacacao", denim, belly, (-42, 42), [a * t for a in (2.05, 2.26, 2.58, 2.95, 3.06)], 0.06, cols=5)
    band(m, "TorsoMacacao", denim, belly, (2.05 * t, 2.5 * t), 0.045, 9, (36, 324), 2, middle=(0, 2.3 * t, 0))

    def bib(a, b, g=0.0):
        return belly.point(a, b * t, g + 0.06)
    for s in (-1, 1):
        m.sweep("TorsoMacacao", denim, [bib(s * 33, 2.96, 0.0), bib(s * 36, 3.24, 0.01), who.at(s * 0.46, 3.48, 0.02), belly.point(180 - s * 32, 3.2 * t, 0.04), belly.point(180 - s * 22, 2.44 * t, 0.03)], 0.085, segments=4)
        puff(m, "TorsoBotao", brass, bib(s * 33, 2.93, 0.02), 0.1, bib(s * 33, 2.93, 1) - bib(s * 33, 2.93), (1, 1, 0.8), n=5)
    middle = (0, 2.6 * t, 0.4)
    m.sweep("TorsoFerro", steel, [bib(-9, 2.6, 0.02), bib(-9, 2.98, 0.08)], 0.035, segments=3)  # o ancinho de mão
    for k in (-1, 0, 1):
        strand(m, "TorsoFerro", steel, [bib(-9, 2.94, 0.08), bib(-9 + 10 * k, 3.08, 0.1), bib(-9 + 10 * k, 3.2, 0.22)], [0.035, 0.045], 0.8, middle, 3)
    m.sweep("TorsoVaso", clay, [bib(9, 2.6, 0.01), bib(10, 2.92, 0.07)], 0.05, segments=4)  # o cabo da pazinha
    puff(m, "TorsoVaso", clay, bib(10, 2.93, 0.07), 0.095, (0.1, 1, 0), n=6)
    wrap(m, "TorsoBolso", pocket, belly, lambda v: (-17 - 3 * v, 17 + 3 * v), (2.42 * t, 2.8 * t), 0.15, cols=4, rows=1)
    leg = who.loft(LEG)
    patch(m, "LegRRemendo", coral, [(-26, 1.62), (24, 1.66), (30, 1.36), (-20, 1.32)], 0.04, where=lambda a, b, g=0.0: leg.point(a, b * t, g), rings=1, edge=0.005, middle=tuple(who.at(0.37, 1.5, 0)))
    # o vaso na mão esquerda, encostado na barriga, com a espada-de-são-jorge de beirada amarela
    cx, cz = -1.02, -0.72
    rows = [[who.at(cx + r * math.sin(2 * math.pi * k / 9), h, cz - r * math.cos(2 * math.pi * k / 9)) for k in range(9)] for h, r in ((2.36, 0.27), (2.82, 0.4), (2.84, 0.47), (3.02, 0.47), (3.02, 0.39))]
    painted(m, rows, (who.at(cx, 2.35, cz), who.at(cx, 2.96, cz)), lambda j, k: ("TorsoFolha", leaf) if j == 4 else ("TorsoVaso", clay), tuple(who.at(cx, 2.7, cz)))
    for k, (dx, dz, tall, out, back) in enumerate(((0.0, 0.02, 1.32, 3, 0), (-0.17, 0.1, 1.08, 13, 6), (0.13, -0.1, 0.98, -5, -8), (-0.07, -0.2, 0.86, 8, -15), (0.06, 0.2, 0.9, -3, 15))):
        at = seat(who.at(cx + dx, 2.94, cz + dz), (back, 0, out)) @ Matrix.Rotation(math.radians(40 * k + 10), 4, "Y")
        rows = [[at @ (Matrix.Rotation(math.radians(38 * v), 4, "Y") @ Vector((a * 0.165 * w, tall * v, b * 0.05))) for a, b in ((-1, 0), (-0.5, 1), (0.5, 1), (1, 0), (0.5, -1), (-0.5, -1))] for v, w in ((0, 0.72), (0.55, 1.0), (0.82, 0.62))]
        painted(m, rows, (None, at @ Vector((0, tall, 0))), lambda j, k: ("TorsoFolha", leaf) if k in (1, 4) else ("TorsoBeirada", edge), tuple(at @ Vector((0, tall / 2, 0))))
    # o regador na mão direita, com o bico para a frente
    cx = 1.14
    rows = [[who.at(cx + r * math.sin(2 * math.pi * k / 9), h, 0.06 - r * math.cos(2 * math.pi * k / 9)) for k in range(9)] for h, r in ((0.5, 0.33), (0.58, 0.38), (1.04, 0.31), (1.08, 0.34), (1.18, 0.33))]
    painted(m, rows, (who.at(cx, 0.49, 0.06), who.at(cx, 1.14, 0.06)), lambda j, k: ("HandRRegador", can), tuple(who.at(cx, 0.8, 0.06)))
    m.tube("HandRRegador", can, [who.at(cx, 0.72, -0.24), who.at(cx, 0.98, -0.62), who.at(cx, 1.24, -0.88)], [0.1, 0.075, 0.06], segments=5, cap_rings=1)
    m.cylinder("HandRBico", red, 0.13, 0.19, tuple(who.at(cx, 1.29, -0.94)), (-52, 0, 0), segments=7, radius2=0.12)
    m.sweep("HandRRegador", can, [who.at(a, b, c) for a, b, c in ((cx, 1.14, -0.2), (1.06, 1.54, -0.14), (1.04, 1.6, 0.1), (cx, 1.22, 0.42), (cx, 0.78, 0.4))], 0.06, segments=4)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Dona Vivi
# ---------------------------------------------------------------------------

def madame():
    m, who = Gente("PovMadame", RUA_TRIS), Medida("Madame")
    skin, hair, scarf, white, dark = lp.rgb(228, 176, 142), lp.rgb(176, 74, 40), lp.rgb(255, 84, 134), lp.rgb(255, 252, 246), lp.rgb(34, 28, 44)
    blue, lips, fur, spot, dress, bag, dog, nosy = lp.rgb(92, 150, 236), lp.rgb(222, 28, 62), lp.rgb(244, 206, 142), lp.rgb(96, 54, 34), lp.rgb(18, 140, 110), lp.rgb(232, 50, 62), lp.rgb(226, 152, 78), lp.rgb(238, 172, 140)
    y, t = HEAD_Y, who.tall
    # os cachos da permanente, o lenço de bolinha que desce pelo rosto, o laço embaixo do queixo e a ponta de trás
    for turn, down, r in ((-47, 52, 0.15), (-25, 39, 0.19), (0, 34, 0.21), (25, 39, 0.19), (47, 52, 0.15)):
        at = skull(turn, down, 0.09)
        puff(m, "HeadCabelo", hair, at, r, at - Vector((0, y, 0.25)), (1, 1, 0.95), n=6, turn=turn)
    cloth = {"line": (35, 57, 130, 139, 136), "grow": (0.12, 0.14, 0.18, 0.15, 0.17), "segments": 12, "rows": 3, "top": 0.07}
    shell(m, "HeadLenco", scarf, **cloth)
    chin = Vector((0, 3.4, -0.5))
    for s in (-1, 1):
        strand(m, "HeadLenco", scarf, [skull(s * 78, 104, 0.06), skull(s * 60, 128, 0.045), skull(s * 34, 146, 0.05), chin], [0.2, 0.18, 0.12], 0.32, (0, y, 0), 4)
        strand(m, "HeadLenco", scarf, [chin, chin + Vector((s * 0.2, -0.06, -0.16)), chin + Vector((s * 0.4, -0.2, -0.2)), chin + Vector((s * 0.46, -0.32, -0.18))], [0.07, 0.14, 0.13], 0.4, (0, 3.4, 0.2), 4)
    puff(m, "HeadLenco", scarf, chin + Vector((0, 0, -0.06)), 0.12, (0, 0, -1), n=6)

    def tail(bm):
        a, b, c, d = (bm.verts.new(p) for p in (skull(150, 126, 0.13), skull(-150, 126, 0.13), skull(180, 122, 0.17), Vector((0, 3.08, 1.0))))
        for f in ((a, b, c), (a, c, d), (c, b, d), (b, a, d)):
            bm.faces.new(f)
    m.add("HeadLenco", scarf, tail)
    printed(m, "HeadBolinha", white, lambda bm: shape_shell(bm, **cloth), [(105, 36), (-105, 36), (165, 28), (-155, 58), (75, 62), (-75, 62), (105, 88), (-105, 88), (135, 62), (178, 76), (142, 104), (-142, 104), (20, 14)], 0.1)
    # o olho de quem não gostou, com sombra azul e cílio, por cima dos óculos; a pinta e o bico vermelho
    for s in (-1, 1):
        x, z, w, h = s * 0.215, 0.215, 0.185, 0.2
        on = eye(m, x, z, w, h, 0.14, (s * 0.2, 0.16, 0.08, 0.095), n=9)
        if s > 0:
            wink(m, skin, x, z, w, h, on)
        lid(m, "HeadSombra", blue, x, z, w, h, on, 0.3, slant=0.0, n=6)
        for a, b, c, d in ((0.98, 0.36, 1.5, 0.62), (0.72, 0.72, 1.16, 1.12)):  # os cílios do canto de fora
            strand(m, "HeadOculos", dark, [on(x + s * w * a, z + h * b, 0.03), on(x + s * w * c, z + h * d, 0.1)], [0.034], 0.7, (0, y, 0), 3)
        strand(m, "HeadCabelo", hair, [face(s * a, b, 0.04) for a, b in ((0.1, 0.49), (0.28, 0.56), (0.5, 0.45))], [0.03, 0.045], 0.9, (0, y, 0), 3)
    tip = face(0, -0.12)
    m.sphere("HeadNariz", nosy, 0.15, (0, tip.y - 0.01, tip.z - 0.12), (24, 0, 0), scale=(0.88, 0.84, 1.5), segments=7, rings=4)
    front = tip.z - 0.2

    def lens(a, b, g=0.0):  # os óculos ficam retos, na frente do rosto, apoiados na ponta do nariz
        return Vector((a, y + b, front + 0.5 * a * a - g - 0.12 * (b + 0.2)))
    for s in (-1, 1):
        rim = [(0.05, -0.15), (0.13, -0.03), (0.34, -0.01), (0.63, 0.1), (0.55, -0.16), (0.36, -0.36), (0.12, -0.31)]
        c = (sum(a for a, _ in rim) / 7, sum(b for _, b in rim) / 7)
        rows = [[lens(s * (c[0] + (a - c[0]) * k), c[1] + (b - c[1]) * k, g) for a, b in rim] for k, g in ((0.86, 0.035), (1.0, 0.045), (1.0, -0.03))]  # o aro gordo com a lente escura dentro
        painted(m, rows, (lens(s * c[0], c[1], 0.035), lens(s * c[0], c[1], -0.03)), lambda j, k: ("HeadOculos", dark) if j == -1 else ("HeadLenco", scarf), tuple(lens(s * c[0], c[1])))
        leaves(m, "HeadBolinha", white, [[lens(s * a, b, 0.05) for a, b in ((0.2, -0.1), (0.27, -0.09), (0.21, -0.25), (0.16, -0.22))][::s]])  # o brilho da lente
        m.sweep("HeadLenco", scarf, [lens(s * 0.58, 0.05), Vector((s * 0.78, y + 0.02, -0.12))], 0.032, segments=3)
    patch(m, "HeadBatom", lips, [(-0.17, -0.52), (-0.08, -0.44), (0, -0.47), (0.08, -0.44), (0.17, -0.52), (0.1, -0.62), (0, -0.65), (-0.1, -0.62)], 0.09, rings=1, edge=-0.01)
    patch(m, "HeadBoca", MOUTH, [(-0.09, -0.53), (0, -0.5), (0.09, -0.53), (0.045, -0.585), (-0.045, -0.585)], 0.11, rings=1, edge=0.07)
    patch(m, "HeadOculos", dark, oval(0.29, -0.47, 0.034, 0.034, 5), 0.03, rings=1, edge=0.0)
    # a gola de oncinha, o colar de pérola e o vestido de sino, com a mesma pele na barra
    body = who.loft(TORSO)
    for k in range(7):
        a = math.radians(48 + 44 * k)
        out = Vector((math.sin(a), 0.35 + 0.1 * (k % 2), -math.cos(a))).normalized()
        at = who.at(0.5 * math.sin(a), 3.33 + 0.05 * (k % 2) + 0.05 * math.cos(a), -0.4 * math.cos(a))
        puff(m, "TorsoPele", fur, at, 0.33, out, (1.12, 0.95, 0.9), n=6, turn=k)
        for b, c in ((-30, 24), (34, -8)) if k % 2 else ((-6, 34), (28, 2), (-38, -10)):  # as pintas, uma em cada face da pele
            blot(m, "TorsoPinta", spot, at, out, b, c, 0.33, 0.066)
    for a, b in ((-0.32, 3.08), (-0.17, 2.95), (0.0, 2.9), (0.17, 2.95), (0.32, 3.08)):
        puff(m, "TorsoColar", white, body.face(a, b * t, 0.02), 0.1, (a * 0.4, 0.1, -1), n=5)
    skirt = Loft([(h * t, w * who.wide, d * who.wide, 0, 0, 2.3) for h, w, d in ((0.98, 0, 0), (1.0, 0.72, 0.6), (1.08, 0.78, 0.66), (2.0, 0.7, 0.51), (2.24, 0.63, 0.46), (2.25, 0, 0))])
    m.add("HipVestido", dress, skirt.shape, segments=10)

    def trim(bm):
        rows = []
        for h, at, g in ((0.94, 1.06, -0.04), (1.08, 1.08, 0.07), (1.26, 1.26, 0.0)):
            ring = [skirt.point(36 * i + 18, at * t, g) for i in range(10)]
            rows.append([bm.verts.new((p.x, h * t, p.z)) for p in ring])
        for a, b in zip(rows, rows[1:]):
            for i in range(10):
                bm.faces.new((a[i], a[(i + 1) % 10], b[(i + 1) % 10], b[i]))
    add_open(m, "HipBarra", fur, trim, middle=(0, 1.1 * t, 0))
    # a bolsa na mão esquerda, com o caramelo de cara feia na boca dela, as patas para fora
    x, z = -1.08, -0.05
    loft(m, "HandLBolsa", bag, Loft([(h * t, w * who.wide, d * who.wide, x * who.wide, z * who.wide, 2.8) for h, w, d in ((0.3, 0.27, 0.46), (0.42, 0.35, 0.57), (0.8, 0.33, 0.54), (1.02, 0.24, 0.44))]), 8)
    m.sweep("HandLBolsa", bag, [who.at(x, a, b) for a, b in ((0.94, 0.0), (1.52, 0.02), (1.52, 0.16), (0.94, 0.34))], 0.06, segments=3)
    puff(m, "HandLFecho", GOLD, who.at(x - 0.32, 0.76, z), 0.12, (-1, 0, 0), (1, 1, 0.7), n=6)
    c = who.at(x, 1.24, z - 0.28)
    m.sphere("HandLCaramelo", dog, 0.34, tuple(c), scale=(1.0, 0.94, 0.95), segments=8, rings=5)
    m.sphere("HandLCaramelo", dog, 0.18, tuple(c + Vector((0, -0.1, -0.27))), scale=(1.1, 0.74, 0.9), segments=6, rings=3)
    for s in (-1, 1):
        strand(m, "HandLCaramelo", dog, [c + Vector((s * 0.18, 0.2, 0.02)), c + Vector((s * 0.32, 0.4, 0.02)), c + (Vector((s * 0.48, 0.3, -0.04)) if s < 0 else Vector((s * 0.36, 0.6, 0.02)))], [0.12, 0.11], 0.45, tuple(c + Vector((0, 0.2, 0.5))), 5)
        puff(m, "HandLCaramelo", dog, who.at(x, 1.0, z - 0.42) + Vector((s * 0.17, 0, -0.03)), 0.1, (0, 0.3, -1), n=4)
        puff(m, "HandLDente", white, c + Vector((s * 0.125, 0.06, -0.26)), 0.115, (s * 0.2, 0.1, -1), (1, 1.05, 0.7), n=6)
        puff(m, "HandLFocinho", dark, c + Vector((s * 0.11, 0.045, -0.33)), 0.052, (s * 0.1, 0, -1), n=5)
        strand(m, "HandLFocinho", dark, [c + Vector((s * 0.03, 0.1, -0.35)), c + Vector((s * 0.12, 0.17, -0.34)), c + Vector((s * 0.25, 0.22, -0.26))], [0.035, 0.035], 0.7, tuple(c), 3)
        strand(m, "HandLDente", white, [c + Vector((s * 0.085, -0.17, -0.38)), c + Vector((s * 0.09, -0.06, -0.42))], [0.038], 1.0, tuple(c), 3)
    puff(m, "HandLFocinho", dark, c + Vector((0, -0.05, -0.41)), 0.07, (0, 0.2, -1), (1.2, 0.85, 1), n=6)
    return who.settle(m)


# ---------------------------------------------------------------------------

MAKERS = {"PovSurfista": surfista, "PovVendedor": vendedor, "PovExecutivo": executivo, "PovDJ": dj, "PovJardineiro": jardineiro, "PovMadame": madame}


def build(only=None):
    return [make() for name, make in MAKERS.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
