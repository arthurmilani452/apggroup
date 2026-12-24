"""O povo da rua (Config.PedestrianLook.People): o corpo redondo que todos dividem e a roupa, o cabelo e a tralha de cada um.

  PedCorpo  as peças do corpo (cabeça, olhos, bocas, tronco, braço, mão, perna, tênis, chinelo...), cada uma com o rótulo dela: o jogo pinta com
            as cores da pessoa e usa a mesma peça nos dois lados (todas são iguais no espelho)
  Ped<Nome> o que é só daquela pessoa. O rótulo diz o membro em que a peça vai soldada: HeadCabelo na cabeça, TorsoXale no tronco, HandRSacola
            na mão direita... (LIMBS)

Tudo é desenhado no boneco em pé, braços caídos, o chão em y = 0 e a frente para -Z; a direita do boneco é o +X. O esqueleto é o do R15 (os mesmos nomes de
peça e de junta), com a cabeça maior e os ombros mais estreitos: JOINTS é o Config.PedestrianLook.Rig, e o teste confere que são iguais.
As formas são tornos de contorno macio (Loft) e o crânio é uma conta só (skull): cabelo, boné, capacete e lenço são cascas dele, e o rosto são manchas
boleadas em cima da pele. Sem quina viva.

Rodar: python3 avenida/art/blender/build_all.py Pedestres      (as fotos com as poses: avenida/tools/preview/pedestres.py)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

BODY_TRIS = 1730  # as peças do corpo, uma vez só para todo mundo
PERSON_TRIS = 950  # o que cada pessoa tem de dela
ALL_TRIS = 12000  # tudo somado
VIEW = (0.75, 0.3, -1.4)

# o começo do rótulo -> o membro do R15 em que a peça vai soldada
LIMBS = {"Root": "HumanoidRootPart", "Head": "Head", "Torso": "UpperTorso", "Hip": "LowerTorso", "ArmR": "RightUpperArm", "ArmL": "LeftUpperArm", "ForeR": "RightLowerArm",
         "ForeL": "LeftLowerArm", "HandR": "RightHand", "HandL": "LeftHand", "LegR": "RightUpperLeg", "LegL": "LeftUpperLeg", "ShinR": "RightLowerLeg",
         "ShinL": "LeftLowerLeg", "FootR": "RightFoot", "FootL": "LeftFoot"}

# as juntas do boneco em pé: junta -> (peça de cima, peça de baixo, onde fica); as do lado esquerdo são o espelho em x
ROOT_Y = 3.0  # o meio da HumanoidRootPart
JOINTS = {
    "Root": ("HumanoidRootPart", "LowerTorso", (0, 1.95, 0)),
    "Waist": ("LowerTorso", "UpperTorso", (0, 2.2, 0)),
    "Neck": ("UpperTorso", "Head", (0, 3.4, 0)),
    "RightShoulder": ("UpperTorso", "RightUpperArm", (0.8, 3.12, 0)),
    "RightElbow": ("RightUpperArm", "RightLowerArm", (0.93, 2.52, 0)),
    "RightWrist": ("RightLowerArm", "RightHand", (0.97, 1.92, 0)),
    "RightHip": ("LowerTorso", "RightUpperLeg", (0.36, 1.85, 0)),
    "RightKnee": ("RightUpperLeg", "RightLowerLeg", (0.38, 1.1, 0)),
    "RightAnkle": ("RightLowerLeg", "RightFoot", (0.39, 0.4, 0.03)),
}
HEAD_Y = 4.2  # o meio do crânio

INK = lp.rgb(30, 26, 34)
WHITE = lp.rgb(252, 250, 246)
MOUTH = lp.rgb(96, 26, 40)
SKIN = lp.rgb(214, 160, 118)
CLOTH = lp.rgb(150, 160, 176)


# ---------------------------------------------------------------------------
# contas das formas
# ---------------------------------------------------------------------------

def power(v, p):
    return math.copysign(abs(v) ** p, v)


def smooth(a, b, t):
    t = min(1.0, max(0.0, t))
    return a + (b - a) * (t * t * (3 - 2 * t))


class Loft:
    """Torno de contorno macio: anéis [(y, meia largura, meia fundura, cx, cz, quadrado)] de baixo para cima. quadrado 2 = elipse; maior = mais
    caixa de canto redondo. Um anel de largura 0 fecha num polo; sem ele, a ponta fecha chata."""

    def __init__(self, rings, square=2.4):
        self.rings = [tuple(r) + (0, 0, square)[len(r) - 3:] if len(r) < 6 else tuple(r) for r in rings]

    def at(self, y):
        rows = self.rings
        if y <= rows[0][0]:
            return rows[0]
        for a, b in zip(rows, rows[1:]):
            if y <= b[0]:
                t = (y - a[0]) / max(1e-6, b[0] - a[0])
                return tuple(p + (q - p) * t for p, q in zip(a, b))
        return rows[-1]

    def point(self, turn, y, grow=0.0):
        """O ponto da superfície na altura y; turn em graus a partir da frente (90 = a direita do boneco)."""
        _, w, d, cx, cz, n = self.at(y)
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        return Vector((cx + (w + grow) * power(s, 2 / n), y, cz - (d + grow) * power(c, 2 / n)))

    def face(self, x, y, grow=0.0, side=-1):
        """O ponto da frente (side -1) ou das costas (1) em (x, y)."""
        _, w, d, cx, cz, n = self.at(y)
        u = min(0.999, abs((x - cx) / max(1e-6, w)))
        return Vector((x, y, cz + side * ((d * (1 - u ** n) ** (1 / n)) + grow)))

    def shape(self, bm, segments=12):
        rows = []
        for y, w, d, cx, cz, n in self.rings:
            if w <= 1e-6:
                rows.append([bm.verts.new((cx, y, cz))])
            else:
                rows.append([bm.verts.new((cx + w * power(math.sin(2 * math.pi * (k + 0.5) / segments), 2 / n), y,
                                           cz - d * power(math.cos(2 * math.pi * (k + 0.5) / segments), 2 / n))) for k in range(segments)])
        for a, b in zip(rows, rows[1:]):
            for k in range(segments):
                j = (k + 1) % segments
                if len(a) == 1:
                    bm.faces.new((a[0], b[k], b[j]))
                elif len(b) == 1:
                    bm.faces.new((a[k], a[j], b[0]))
                else:
                    bm.faces.new((a[k], a[j], b[j], b[k]))
        for row in (rows[0], rows[-1]):
            if len(row) > 1:
                bm.faces.new(row)


SKULL = (0.72, 0.8, 0.68)  # meia largura, meia altura, meia fundura
N1, N2 = 2.5, 2.35  # o quadrado do crânio, de lado e de cima


def skull(turn, down, grow=0.0):
    """O ponto do crânio (no quadro do boneco): turn em graus a partir da frente e down em graus a partir do topo (90 = o meio)."""
    s, c = math.sin(math.radians(down)), math.cos(math.radians(down))
    y = (SKULL[1] + grow) * power(c, 2 / N1)
    jaw = 1 + 0.1 * min(0.0, y / SKULL[1])
    r = power(s, 2 / N1)
    a = math.radians(turn)
    return Vector(((SKULL[0] * jaw + grow) * r * power(math.sin(a), 2 / N2), HEAD_Y + y, -(SKULL[2] * jaw + grow) * r * power(math.cos(a), 2 / N2)))


def face(x, y, grow=0.0):
    """O ponto da frente do rosto em (x, y do rosto: 0 = o meio do crânio)."""
    jaw = 1 + 0.1 * min(0.0, y / SKULL[1])
    flat = max(0.0, 1 - min(1.0, abs(y / SKULL[1])) ** N1) ** (N2 / N1)
    z = max(0.0, flat - min(1.0, abs(x / (SKULL[0] * jaw))) ** N2) ** (1 / N2)
    return Vector((x, HEAD_Y + y, -(SKULL[2] * jaw * z + grow)))


def sunk(p, gap):
    """Quanto falta para o ponto p ficar `gap` para fora do crânio, na linha que sai do meio dele (0 ou menos = já está)."""
    d = p - Vector((0, HEAD_Y, 0))
    n = d.normalized()
    lo, hi = 0.3, 1.4
    for _ in range(18):
        t = (lo + hi) / 2
        x, y, z = n * t
        jaw = 1 + 0.1 * min(0.0, y / SKULL[1])
        flat = (abs(x / (SKULL[0] * jaw)) ** N2 + abs(z / (SKULL[2] * jaw)) ** N2) ** (N1 / N2)
        lo, hi = (t, hi) if flat + abs(y / SKULL[1]) ** N1 < 1 else (lo, t)
    return lo + gap - d.length


def clear(faces, gap=0.012, turns=30):
    """Com poucos triângulos a face corta por dentro do crânio e a pele aparece no cabelo: empurra para fora os cantos das que cortam."""
    middle = Vector((0, HEAD_Y, 0))
    for _ in range(turns):
        push = {}
        for f in faces:
            pts = [v.co for v in f.verts]
            n = len(pts)
            tests = [((i, j), pts[i].lerp(pts[j], t)) for i in range(n) for j in range(i + 1, n) for t in (0.25, 0.5, 0.75)] + [(tuple(range(n)), sum(pts, Vector()) / n)]
            for who, p in tests:
                need = sunk(p, gap)
                if need > 0:
                    for i in who:
                        push[f.verts[i]] = max(push.get(f.verts[i], 0), need)
        if not push:
            break
        for v, need in push.items():
            v.co += (v.co - middle).normalized() * (need * 0.6 + 0.001)


def shape_skull(bm, segments=14, rings=8, grow=0.0):
    rows = []
    for i in range(rings + 1):
        down = 180 * i / rings
        if i in (0, rings):
            rows.append([bm.verts.new(skull(0, down, grow))])
        else:
            rows.append([bm.verts.new(skull(360 * (k + 0.5) / segments, down, grow)) for k in range(segments)])
    for a, b in zip(rows, rows[1:]):
        for k in range(segments):
            j = (k + 1) % segments
            if len(a) == 1:
                bm.faces.new((a[0], b[k], b[j]))
            elif len(b) == 1:
                bm.faces.new((a[k], a[j], b[0]))
            else:
                bm.faces.new((a[k], a[j], b[j], b[k]))


def around(line, turn):
    """O valor de `line` (frente, têmpora, lado, atrás da orelha, nuca) no ângulo dado, com curva macia entre um e outro."""
    t = abs((turn + 180) % 360 - 180) / 45
    i = min(3, int(t))
    return smooth(line[i], line[i + 1], t - i)


def shape_shell(bm, line, grow, segments=16, rows=4, tuck=-0.05, top=0.0, wave=None, soft=True):
    """A casca do crânio, do topo até a linha `line` (graus a partir do topo, os cinco valores do around): cabelo, boné, capacete, lenço. grow = a
    grossura (um número ou cinco); top = quanto o alto da cabeça cresce a mais; wave(turn, v) soma na grossura (mechas e cachos). soft = a beirada morre
    na pele, arredondada (cabelo e pano); sem ele, ela tem a grossura à mostra (boné e capacete)."""
    thick = grow if isinstance(grow, (tuple, list)) else (grow,) * 5
    pole = bm.verts.new(skull(0, 0, sum(thick) / 5 + top))
    rings = []
    for i in range(1, rows + 1):
        v = i / rows * (0.88 if soft else 1)
        ring = []
        for k in range(segments):
            turn = 360 * k / segments
            g = around(thick, turn) + top * (1 - v) ** 1.5 + (wave(turn, v) if wave else 0)
            ring.append(bm.verts.new(skull(turn, around(line, turn) * v, g)))
        rings.append(ring)
    out = [bm.faces.new((pole, rings[0][k], rings[0][(k + 1) % segments])) for k in range(segments)]
    for a, b in zip(rings, rings[1:]):
        out += [bm.faces.new((a[k], b[k], b[(k + 1) % segments], a[(k + 1) % segments])) for k in range(segments)]
    clear(out)
    # a beirada, virada para dentro
    rings.append([bm.verts.new(skull(360 * k / segments, around(line, 360 * k / segments) + 3, tuck)) for k in range(segments)])
    for k in range(segments):
        j = (k + 1) % segments
        bm.faces.new((rings[-2][k], rings[-1][k], rings[-1][j], rings[-2][j]))


def shape_patch(bm, outline, where, lift, rings=2, edge=-0.02):
    """Mancha boleada em cima de uma superfície: o contorno [(x, y)] encosta nela (edge, um pouco para dentro) e o miolo sobe `lift`. where(x, y, grow)."""
    cx, cy = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)
    mid = bm.verts.new(where(cx, cy, lift))
    rows = []
    for i in range(1, rings + 1):
        r = i / rings
        up = edge + (lift - edge) * math.sqrt(max(0.0, 1 - r * r))
        rows.append([bm.verts.new(where(cx + (x - cx) * r, cy + (y - cy) * r, up)) for x, y in outline])
    n = len(outline)
    for k in range(n):
        bm.faces.new((mid, rows[0][k], rows[0][(k + 1) % n]))
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((a[k], b[k], b[j], a[j]))


def shape_wrap(bm, loft, sides, heights, grow, cols=10, rows=4, tuck=-0.03, wave=None):
    """Pano em volta de um Loft, com beirada virada para dentro: sides(v) -> (de, até) em graus a partir da frente e heights = (embaixo, em cima), ou todas
    as alturas das linhas (as do corpo de baixo, para ele não furar o pano no ombro); v de 0 (embaixo) a 1. Para camisa aberta, colete, xale e avental."""
    steps = [i / rows for i in range(rows + 1)] if len(heights) == 2 else [(y - heights[0]) / (heights[-1] - heights[0]) for y in heights]
    y0, y1, rows = heights[0], heights[-1], len(steps) - 1
    grid = []
    for v in steps:
        a, b = sides(v)
        g = grow(v) if callable(grow) else grow
        grid.append([loft.point(a + (b - a) * i / cols, y0 + (y1 - y0) * v, g + (wave(i / cols, v) if wave else 0)) for i in range(cols + 1)])
    verts = [[bm.verts.new(p) for p in row] for row in grid]
    for j in range(rows):
        for i in range(cols):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    loop = [(j, i) for j, i in [(0, i) for i in range(cols)] + [(j, cols) for j in range(rows)] + [(rows, i) for i in range(cols, 0, -1)] + [(j, 0) for j in range(rows, 0, -1)]]
    inner = []
    for j, i in loop:
        v = steps[j]
        a, b = sides(v)
        inner.append(bm.verts.new(loft.point(a + (b - a) * i / cols, y0 + (y1 - y0) * v, tuck)))
    n = len(loop)
    for k in range(n):
        m = (k + 1) % n
        bm.faces.new((verts[loop[k][0]][loop[k][1]], inner[k], inner[m], verts[loop[m][0]][loop[m][1]]))


def oval(cx, cy, w, h, n=10, tilt=0.0, square=2.0):
    """Contorno de elipse (meia largura w, meia altura h), inclinado `tilt` graus."""
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = w * power(math.cos(a), 2 / square), h * power(math.sin(a), 2 / square)
        out.append((cx + x * c - y * s, cy + x * s + y * c))
    return out


def smile(cx, cy, w, up, down, n=6):
    """Boca aberta sorrindo: a linha de cima quase reta e a de baixo redonda."""
    top = [(cx + w * (2 * i / n - 1), cy + up * (2 * i / n - 1) ** 2) for i in range(n + 1)]
    low = [(cx + w * math.cos(math.pi * i / n), cy + up - (down + up) * math.sin(math.pi * i / n)) for i in range(1, n)]
    return list(reversed(top)) + [(2 * cx - x, y) for x, y in low]


def turned(x, y, z, rx=0, ry=0, rz=0):
    return lp.place((x, y, z), (rx, ry, rz))


# ---------------------------------------------------------------------------
# o corpo (cada membro é um Loft no quadro do boneco em pé)
# ---------------------------------------------------------------------------

TORSO = Loft([(2.1, 0.5, 0.37), (2.26, 0.6, 0.44), (2.6, 0.64, 0.46), (2.98, 0.72, 0.46), (3.22, 0.7, 0.42), (3.4, 0.5, 0.33), (3.52, 0.2, 0.2)], 2.5)
BELLY = Loft([(2.05, 0.46, 0.38, 0, -0.04), (2.26, 0.74, 0.62, 0, -0.08), (2.58, 0.8, 0.7, 0, -0.1), (2.95, 0.76, 0.58, 0, -0.05), (3.22, 0.7, 0.45), (3.4, 0.5, 0.34),
              (3.52, 0.2, 0.2)], 2.4)
HIPS = Loft([(1.6, 0.4, 0.3), (1.74, 0.63, 0.44), (2.0, 0.66, 0.46), (2.26, 0.56, 0.4)], 2.6)
ARM = Loft([(2.36, 0, 0, 0.94), (2.4, 0.15, 0.15, 0.94), (2.52, 0.205, 0.21, 0.93), (2.85, 0.23, 0.24, 0.88), (3.12, 0.24, 0.25, 0.83), (3.28, 0.15, 0.17, 0.78), (3.33, 0, 0, 0.76)], 2.2)
SLEEVE = Loft([(2.5, 0, 0, 0.94), (2.51, 0.27, 0.28, 0.94), (2.6, 0.29, 0.3, 0.93), (2.9, 0.27, 0.29, 0.88), (3.14, 0.27, 0.29, 0.82), (3.31, 0.17, 0.19, 0.76), (3.36, 0, 0, 0.74)], 2.2)
FORE = Loft([(1.84, 0, 0, 0.98), (1.86, 0.14, 0.14, 0.98), (2.0, 0.165, 0.165, 0.97), (2.4, 0.205, 0.21, 0.94), (2.56, 0.18, 0.18, 0.93), (2.66, 0, 0, 0.93)], 2.2)
HAND = Loft([(1.42, 0, 0, 0.99), (1.46, 0.12, 0.13, 0.99), (1.6, 0.185, 0.215, 0.99), (1.78, 0.18, 0.2, 0.98), (1.92, 0.13, 0.14, 0.97), (1.96, 0, 0, 0.97)], 2.2)
LEG = Loft([(0.96, 0, 0, 0.38), (0.98, 0.17, 0.18, 0.38), (1.12, 0.245, 0.26, 0.38), (1.5, 0.3, 0.33, 0.37), (1.82, 0.31, 0.36, 0.35), (1.96, 0.22, 0.25, 0.34), (2.0, 0, 0, 0.34)], 2.2)
SHORTS = Loft([(1.18, 0, 0, 0.4), (1.19, 0.34, 0.37, 0.4), (1.28, 0.355, 0.385, 0.39), (1.6, 0.33, 0.38, 0.37), (1.86, 0.32, 0.38, 0.35), (1.98, 0.22, 0.26, 0.34), (2.02, 0, 0, 0.34)], 2.4)
SHIN = Loft([(0.3, 0, 0, 0.39, 0.03), (0.32, 0.17, 0.18, 0.39, 0.03), (0.5, 0.2, 0.215, 0.39, 0.02), (0.86, 0.24, 0.25, 0.38), (1.08, 0.235, 0.245, 0.38), (1.2, 0.15, 0.16, 0.38), (1.23, 0, 0, 0.38)], 2.2)
FOOT_X = 0.39


def foot_loft(rows, square=2.6):
    return Loft(rows, square)


SHOE = foot_loft([(0.1, 0.27, 0.5, FOOT_X, -0.11), (0.2, 0.29, 0.52, FOOT_X, -0.11), (0.33, 0.26, 0.44, FOOT_X, -0.05), (0.46, 0.21, 0.27, FOOT_X, 0.05), (0.54, 0.2, 0.22, FOOT_X, 0.05), (0.55, 0, 0, FOOT_X, 0.05)])
SOLE = foot_loft([(0, 0.27, 0.5, FOOT_X, -0.11), (0.05, 0.3, 0.55, FOOT_X, -0.12), (0.12, 0.3, 0.55, FOOT_X, -0.12), (0.17, 0.27, 0.5, FOOT_X, -0.11)])
BARE = foot_loft([(0.07, 0.2, 0.42, FOOT_X, -0.1), (0.14, 0.235, 0.46, FOOT_X, -0.12), (0.24, 0.21, 0.36, FOOT_X, -0.06), (0.36, 0.17, 0.2, FOOT_X, 0.04), (0.46, 0, 0, FOOT_X, 0.04)])
SLAB = foot_loft([(0, 0.25, 0.5, FOOT_X, -0.12), (0.04, 0.27, 0.53, FOOT_X, -0.12), (0.09, 0.25, 0.5, FOOT_X, -0.12)])


def limb_of(label):
    """O membro do R15 em que a peça vai soldada, pelo começo do rótulo."""
    for n in (5, 4, 3):
        if label[:n] in LIMBS:
            return LIMBS[label[:n]]
    raise ValueError("rótulo sem membro: " + label)


class Person(lp.Model):
    """O modelo de uma pessoa: a mesma cor só junta dentro do mesmo membro (cada membro mexe sozinho)."""

    def join(self, label, color, material, mesh):
        key = (lp.hexcolor(color), material, limb_of(label))
        group = self.groups.get(key)
        if group is None:
            group = {"label": label, "labels": set(), "color": color, "material": material, "bm": lp.bmesh.new()}
            self.groups[key] = group
        group["labels"].add(label)
        group["bm"].from_mesh(mesh)
        lp.bpy.data.meshes.remove(mesh)


def model(name, limit, view=VIEW):
    m = (lp.Model if limit == BODY_TRIS else Person)(name, limit=limit, view=view, sharp=lp.ORGANIC_ANGLE)
    # soldado no corpo: cada membro mexe, então nenhuma face escondida sai (o que o braço tapa em pé aparece quando ele levanta)
    m.attach("R15", (0, 0, 0), (2, 5, 1))
    return m


def add_open(m, label, color, builder, material="", middle=None, **kw):
    """Como o Model.add, para a forma aberta (mancha, casca, pano): o Roblox só desenha a frente da face, então ela sai virada para longe do eixo do corpo (ou
    do ponto `middle`)."""
    tmp = lp.bmesh.new()
    builder(tmp, **kw)
    lp.bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    tmp.normal_update()
    out = 0.0
    for f in tmp.faces:
        c = f.calc_center_median()
        out += f.calc_area() * f.normal.dot(c - (Vector(middle) if middle else Vector((0, c.y, 0))))
    if out < 0:
        lp.bmesh.ops.reverse_faces(tmp, faces=tmp.faces)
    mesh = lp.bpy.data.meshes.new("tmp")
    tmp.to_mesh(mesh)
    tmp.free()
    m.join(label, color, material, mesh)


def loft(m, label, color, shape, segments=12, material="", matrix=None):
    m.add(label, color, shape.shape, matrix, material, segments=segments)


def fringe(m, label, color, line, top, cols, sides=(62, 298), grow=(-0.01, 0.07, -0.02)):
    """O cabelo só em volta da cabeça (o que sobra embaixo do chapéu): de `top` graus até a linha `line`, morrendo na pele nas duas pontas."""
    def shape(bm):
        rows = []
        for j, g in enumerate(grow):
            turns = [sides[0] + (sides[1] - sides[0]) * i / cols for i in range(cols + 1)]
            rows.append([bm.verts.new(skull(t, top + (around(line, t) - top) * j / (len(grow) - 1), g if 0 < i < cols else -0.02)) for i, t in enumerate(turns)])
        for j, (a, b) in enumerate(zip(rows, rows[1:])):
            faces = [bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])) for i in range(cols)]
            if j < len(rows) - 2:
                clear(faces[1:-1])
    add_open(m, label, color, shape, middle=(0, HEAD_Y, 0))


def patch(m, label, color, outline, lift, where=face, rings=2, edge=-0.02, material="", middle=None):
    add_open(m, label, color, shape_patch, material, middle or ((0, HEAD_Y, 0) if where is face else None), outline=outline, where=where, lift=lift, rings=rings, edge=edge)


def shell(m, label, color, line, grow, material="", **kw):
    add_open(m, label, color, shape_shell, material, (0, HEAD_Y, 0), line=line, grow=grow, **kw)


def wrap(m, label, color, body, sides, heights, grow, material="", **kw):
    add_open(m, label, color, shape_wrap, material, loft=body, sides=sides if callable(sides) else (lambda v: sides), heights=heights, grow=grow, **kw)


def brim(m, label, color, line, length, grow=0.1, turn=0, span=66, drop=0.1, cols=8, thick=0.055):
    """A aba do boné: sai do crânio na linha `line` (graus do topo) e avança `length`, caindo nos lados."""
    def shape(bm):
        a0 = math.radians(turn)
        ahead = Vector((math.sin(a0), 0, -math.cos(a0)))
        rows = [[], [], [], []]
        for i in range(cols + 1):
            u = 2 * i / cols - 1
            base = skull(turn + span * u, line, grow - 0.03)
            tip = base + ahead * (length * max(0.0, 1 - abs(u) ** 2.4) + 0.02) + Vector((0, -drop * (0.35 + u * u), 0))
            down = Vector((0, thick, 0))
            for row, p in zip(rows, (base, tip, tip - down, base - down)):
                row.append(bm.verts.new(p))
        for a, b in zip(rows, rows[1:] + rows[:1]):
            for i in range(cols):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        for i in (0, cols):
            bm.faces.new([row[i] for row in rows])
    m.add(label, color, shape)


def band(m, label, color, body, heights, grow=0.02, cols=12, sides=(0, 360), rows=1, middle=None):
    """Uma faixa lisa em volta do Loft (uma listra, a fita do chapéu): só a face de fora. heights como no shape_wrap."""
    levels = heights if len(heights) > 2 else [heights[0] + (heights[1] - heights[0]) * j / rows for j in range(rows + 1)]

    def shape(bm):
        grid = [[bm.verts.new(body.point(sides[0] + (sides[1] - sides[0]) * i / cols, y, grow)) for i in range(cols + 1)] for y in levels]
        for a, b in zip(grid, grid[1:]):
            for i in range(cols):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    mid = body.at((heights[0] + heights[-1]) / 2)
    add_open(m, label, color, shape, middle=middle or (mid[3], (heights[0] + heights[-1]) / 2, mid[4]))


def bun(m, label, color, length, radius, pos, rot=(0, 0, 0), segments=7, material="", soft=0.82):
    """Rolinho de ponta redonda, deitado no eixo X (bobe, concha do fone, tampa)."""
    h = length / 2
    m.lathe(label, color, [(0, -h), (radius * soft, -h * 0.96), (radius, 0), (radius * soft, h * 0.96), (0, h)] if soft else [(0, -h), (radius, -h * 0.78), (radius, h * 0.78), (0, h)], pos, (rot[0], rot[1], rot[2] + 90),
            segments=segments, material=material)


def hat_brim(m, label, color, y, inner, outer, rise=0.0, wave=0.0, thick=0.05, segments=16, z=0.0, waves=3):
    """A aba redonda de um chapéu: do raio inner ao outer, com a beirada subindo `rise` e ondulando `wave`."""
    def shape(bm):
        rows = [[], [], [], []]
        for k in range(segments):
            a = 2 * math.pi * k / segments
            c, s = math.cos(a), math.sin(a)
            top = y + rise + wave * math.sin(waves * a)
            for row, (r, h) in zip(rows, ((inner, y), (outer, top), (outer, top - thick), (inner, y - thick))):
                row.append(bm.verts.new((r * c, h, z + r * s * 0.96)))
        for a, b in zip(rows, rows[1:] + rows[:1]):
            for k in range(segments):
                j = (k + 1) % segments
                bm.faces.new((a[k], a[j], b[j], b[k]))
    m.add(label, color, shape)


def headphones(m, cup, arch, material="", ring=None):
    """Fone grande: o arco por cima e as duas conchas."""
    m.sweep("HeadArco", arch, [skull(t, d, 0.17) for t, d in ((88, 86), (88, 58), (88, 26), (-88, 26), (-88, 58), (-88, 86))], 0.07, segments=4)
    for side in (-1, 1):
        bun(m, "HeadFone", cup, 0.26, 0.29, (side * 0.86, HEAD_Y - 0.06, 0.03), segments=9, material=material)
        if ring:
            m.torus("HeadAnel", ring, 0.17, 0.045, (side * 0.99, HEAD_Y - 0.06, 0.03), (0, 0, 90), segments=8, tube_segments=3, material="Neon")


def lock(m, label, color, points, radii, segments=6):
    m.tube(label, color, points, radii, segments=segments, cap_rings=1)


def box(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.08, segments=1, material=""):
    m.box(label, color, size, pos, rot, bevel=bevel, segments=segments, material=material)


def corpo():
    """As peças do corpo, cada rótulo sozinho (o jogo escolhe e pinta). As de um lado só são as da direita."""
    m = model("PedCorpo", BODY_TRIS)
    for label in ("Cabeca", "Olho", "Pupila", "BocaRiso", "Dentes", "BocaMeia", "Susto", "Tronco", "Barriga", "Quadril", "Braco", "Manga", "Antebraco", "Mao", "Coxa", "Bermuda",
                  "Canela", "Tenis", "Sola", "Pe", "Chinelo"):
        m.separate(label)
    # a cabeça: o crânio, as orelhas e o nariz
    m.add("Cabeca", SKIN, shape_skull, segments=14, rings=8)
    for side in (-1, 1):
        m.sphere("Cabeca", SKIN, 0.18, (side * 0.71, HEAD_Y - 0.1, 0.06), scale=(0.55, 1, 0.8), segments=6, rings=3)
    nose = face(0, -0.12)
    m.sphere("Cabeca", SKIN, 0.135, (0, nose.y, nose.z - 0.02), scale=(1, 0.8, 0.9), segments=7, rings=3)
    # os olhos: o branco boleado e a pupila com o brilho
    for side in (-1, 1):
        patch(m, "Olho", WHITE, oval(side * 0.25, 0.08, 0.155, 0.2, 10), 0.05)
        patch(m, "Pupila", INK, oval(side * 0.225, 0.07, 0.085, 0.115, 8), 0.075, rings=1, edge=0.035)
        patch(m, "Olho", WHITE, oval(side * 0.225 - 0.03, 0.12, 0.03, 0.036, 6), 0.09, rings=1, edge=0.07)
    # as bocas: rindo de boca aberta, meio sorriso e a do susto
    patch(m, "BocaRiso", MOUTH, smile(0, -0.33, 0.25, 0.045, 0.2, 8), 0.035, rings=1, edge=-0.01)
    patch(m, "Dentes", WHITE, [(-0.2, -0.292), (-0.1, -0.318), (0, -0.327), (0.1, -0.318), (0.2, -0.292), (0.16, -0.372), (0, -0.396), (-0.16, -0.372)], 0.06, rings=1, edge=0.03)
    m.sweep("BocaMeia", INK, [face(x, y, 0.015) for x, y in ((-0.2, -0.35), (-0.1, -0.41), (0.03, -0.42), (0.16, -0.38), (0.23, -0.3))], 0.034, segments=3)
    patch(m, "Susto", MOUTH, oval(0, -0.41, 0.15, 0.2, 10), 0.05, rings=1, edge=-0.01)
    # tronco, quadril, braços e pernas
    loft(m, "Tronco", CLOTH, TORSO, 12)
    loft(m, "Barriga", CLOTH, BELLY, 12)
    loft(m, "Quadril", CLOTH, HIPS, 10)
    loft(m, "Braco", CLOTH, ARM, 8)
    loft(m, "Manga", CLOTH, SLEEVE, 8)
    loft(m, "Antebraco", CLOTH, FORE, 8)
    loft(m, "Mao", SKIN, HAND, 8)
    m.capsule("Mao", SKIN, 0.13, 0.08, (0.93, 1.73, -0.2), (35, 0, 0), segments=5, rings=1)
    loft(m, "Coxa", CLOTH, LEG, 8)
    loft(m, "Bermuda", CLOTH, SHORTS, 9)
    loft(m, "Canela", CLOTH, SHIN, 8)
    loft(m, "Tenis", CLOTH, SHOE, 10)
    loft(m, "Sola", WHITE, SOLE, 10)
    loft(m, "Pe", SKIN, BARE, 10)
    loft(m, "Chinelo", CLOTH, SLAB, 9)
    m.tube("Chinelo", CLOTH, [(FOOT_X - 0.2, 0.12, -0.08), (FOOT_X - 0.12, 0.29, -0.2), (FOOT_X, 0.24, -0.42), (FOOT_X + 0.12, 0.29, -0.2), (FOOT_X + 0.2, 0.12, -0.08)], 0.05, segments=3, cap_rings=1)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# a turma
# ---------------------------------------------------------------------------

def brows(m, color, tilt=0.0, y=0.36, w=0.13, thick=0.042, x=0.25):
    """As sobrancelhas (da cor do cabelo, na mesma malha): tilt > 0 = brava, < 0 = preocupada."""
    for side in (-1, 1):
        pts = [(x - w, y - tilt), (x, y + 0.035), (x + w, y + tilt - 0.02)]
        m.sweep("HeadCabelo", color, [face(side * a, b, 0.03) for a, b in pts], thick * 1.08, segments=4)


def vo():
    """Vó Cida: bobes no cabelo, óculos, vestido florido, xale de crochê e a sacola da feira."""
    m = model("PedVo", PERSON_TRIS)
    gray, pink, dress, shawl = lp.rgb(200, 198, 210), lp.rgb(255, 112, 168), lp.rgb(112, 84, 190), lp.rgb(255, 196, 92)
    shell(m, "HeadCabelo", gray, (50, 62, 92, 112, 118), 0.09, segments=14, rows=2, top=0.04)
    brows(m, gray, -0.03, thick=0.038)
    # os bobes: uma fila no meio (o da franja, o do alto e o de trás) e dois de cada lado
    for turn, down, wide in ((0, 42, 0.62), (0, 6, 0.7), (180, 42, 0.62)):
        p = skull(turn, down, 0.18)
        bun(m, "HeadBobes", pink, wide, 0.19, (p.x, p.y, p.z), segments=8, soft=0)
    for side in (-1, 1):
        p = skull(side * 84, 54, 0.14)
        bun(m, "HeadBobes", pink, 0.46, 0.175, (p.x, p.y, p.z), (0, 0, side * -54), segments=7, soft=0)
    frame = lp.rgb(120, 62, 40)
    for side in (-1, 1):
        ring = [face(side * 0.25 + 0.215 * math.cos(a), 0.06 + 0.225 * math.sin(a), 0.085) for a in [2 * math.pi * k / 8 for k in range(8)]]
        m.loop("HeadOculos", frame, ring, 0.032, normal=(0, 0, 1), segments=3)
    m.sweep("HeadOculos", frame, [face(-0.05, 0.1, 0.1), face(0.05, 0.1, 0.1)], 0.028, segments=4)
    # o vestido: a saia redonda até a canela (o tronco e as mangas são do corpo, da mesma cor)
    skirt = Loft([(0.72, 0, 0), (0.73, 0.84, 0.74), (0.8, 0.88, 0.78), (1.5, 0.77, 0.66), (2.16, 0.7, 0.58), (2.3, 0, 0)], 2.2)
    loft(m, "HipVestido", dress, skirt, 12)
    for turn, y in ((6, 1.02), (50, 1.5), (-38, 1.52), (-82, 1.06), (94, 1.04), (172, 1.3)):
        def spot(x, yy, g, turn=turn, y=y):
            return skirt.point(turn + math.degrees(x / 0.8), y + yy, g)
        patch(m, "HipFlores", lp.rgb(255, 224, 120), oval(0, 0, 0.125, 0.125, 6), 0.02, where=spot, rings=1, edge=0.004)
    # o xale: a beirada de crochê em gomos, fechado na frente com um nó
    wrap(m, "TorsoXale", shawl, BELLY, lambda v: (30 - 22 * v, 330 + 22 * v), (2.6, 3.46), lambda v: 0.17 - 0.08 * v, cols=12, rows=2,
         wave=lambda u, v: 0.05 * (1 if round(u * 12) % 2 else -0.4) * (1 - v))
    m.sphere("TorsoXale", shawl, 0.14, tuple(BELLY.face(0, 3.14, 0.12)), segments=6, rings=3)
    # a sacola da feira: a alface, a baguete e o abacaxi para fora
    bag, stripe, x = lp.rgb(240, 84, 66), lp.rgb(255, 238, 214), 1.16
    BAG = Loft([(0.16, 0.24, 0.5, x), (0.2, 0.3, 0.58, x), (0.7, 0.37, 0.7, x), (1.02, 0.38, 0.72, x), (1.05, 0.3, 0.62, x)], 3)
    loft(m, "HandRSacola", bag, BAG, 10)
    band(m, "HandRListra", stripe, BAG, (0.42, 0.62), 0.016, 10)
    band(m, "HandRListra", stripe, BAG, (0.76, 0.88), 0.016, 10)
    m.sweep("HandRSacola", bag, [(x - 0.06, 1.0, -0.42), (x - 0.12, 1.46, -0.2), (x - 0.14, 1.56, 0), (x - 0.12, 1.46, 0.2), (x - 0.06, 1.0, 0.42)], 0.05, segments=4)
    m.sphere("HandRVerde", lp.rgb(104, 190, 74), 0.32, (x + 0.04, 1.12, -0.32), scale=(0.95, 0.85, 1), segments=7, rings=4)
    m.capsule("HandRPao", lp.rgb(230, 164, 86), 0.8, 0.105, (x + 0.14, 1.3, 0.34), (30, 0, -10), segments=6, rings=1)
    m.pivot()
    return m


def entregador():
    """Jeferson, o entregador: capacete aberto, jaqueta, a caixa térmica maior que ele nas costas e o celular na mão."""
    m = model("PedEntregador", PERSON_TRIS)
    red, dark, orange, lid, glow, shine = lp.rgb(232, 60, 52), lp.rgb(40, 42, 54), lp.rgb(255, 122, 28), lp.rgb(38, 44, 66), lp.rgb(120, 226, 255), lp.rgb(232, 244, 170)
    shell(m, "HeadCapacete", orange, (46, 58, 114, 124, 124), (0.13, 0.14, 0.14, 0.15, 0.17), segments=16, rows=4, top=0.03, tuck=-0.02, soft=False)
    m.sweep("HeadFaixa", WHITE, [skull(0, 42, 0.12), skull(0, 26, 0.14), skull(0, 8, 0.15), skull(180, 14, 0.15), skull(180, 38, 0.16), skull(180, 66, 0.165), skull(180, 98, 0.17)], 0.08, segments=5)
    brim(m, "HeadViseira", dark, 47, 0.34, grow=0.17, span=78, drop=0.02, thick=0.09, cols=6)
    brows(m, dark, 0.02, thick=0.05)
    patch(m, "HeadCabelo", dark, oval(0, -0.61, 0.13, 0.09, 8), 0.05, rings=1)
    for side in (-1, 1):
        m.sweep("HeadCabelo", dark, [skull(side * 72, 108, 0.05), skull(side * 56, 134, 0.03), skull(side * 24, 160, 0.03)], 0.032, segments=4)
    # a caixa térmica, com a tampa, a faixa que brilha no farol e o raio
    y, z = 3.02, 1.24
    box(m, "TorsoCaixa", orange, (2.1, 1.8, 1.4), (0, y, z), bevel=0.14, segments=2)
    box(m, "TorsoTampa", lid, (2.2, 0.26, 1.5), (0, y + 0.92, z), bevel=0.1)
    box(m, "TorsoFaixa", shine, (2.14, 0.2, 1.44), (0, y - 0.5, z), bevel=0.04)
    bolt = [(0.1, 0.42), (-0.26, -0.06), (-0.02, -0.06), (-0.1, -0.42), (0.26, 0.08), (0.02, 0.08)]
    m.prism("TorsoRaio", WHITE, bolt, 0.05, (0, y + 0.18, z + 0.71), plane="XY")
    for side in (-1, 1):
        m.prism("TorsoRaio", WHITE, [(a * side, b) for a, b in bolt], 0.05, (side * 1.06, y + 0.18, z), (0, 90, 0), plane="XY")
        m.sweep("TorsoAlca", lid, [TORSO.point(side * 40, 2.36, 0.02), TORSO.point(side * 33, 2.8, 0.05), TORSO.point(side * 35, 3.14, 0.05), Vector((side * 0.5, 3.44, -0.04)), Vector((side * 0.52, 3.4, 0.4))],
                0.08, segments=4)
    band(m, "TorsoFaixa", shine, TORSO, (2.48, 2.64), 0.02, 12)
    # o celular na mão direita, a tela acesa para o rosto dele
    box(m, "HandRCelular", lid, (0.09, 0.56, 0.34), (0.86, 1.52, -0.22), bevel=0.03)
    box(m, "HandRTela", glow, (0.03, 0.47, 0.27), (0.805, 1.52, -0.22), bevel=0.008, material="Neon")
    m.pivot()
    return m


def estudante():
    """Bia, a estudante: dois pompons de cabelo, o fone enorme e a mochila maior que ela."""
    m = model("PedEstudante", PERSON_TRIS)
    hair, bag, pocket, star, cup = lp.rgb(44, 30, 30), lp.rgb(36, 196, 178), lp.rgb(255, 206, 70), lp.rgb(255, 98, 140), lp.rgb(255, 98, 140)
    shell(m, "HeadCabelo", hair, (44, 54, 80, 112, 120), 0.07, segments=13, rows=2)
    brows(m, hair, -0.02, y=0.38, thick=0.04)
    for side in (-1, 1):  # os pompons, com o elástico
        p = skull(side * 118, 40, 0.42)
        m.blob("HeadCabelo", hair, 0.46, tuple(p), subdivisions=2, lumps=0.09, seed=3 + side)
        q = skull(side * 118, 42, 0.1)
        m.torus("HeadElastico", pocket, 0.17, 0.07, tuple(q), (0, side * 28, side * -44), segments=6, tube_segments=3)
    headphones(m, cup, lp.rgb(250, 250, 246))
    # a mochila: o corpo, o bolso com o zíper, a alça de cima, o chaveiro de estrela e as alças da frente
    loft(m, "TorsoMochila", bag, Loft([(1.72, 0.6, 0.36, 0, 0.9), (1.8, 0.78, 0.5, 0, 0.92), (2.4, 0.84, 0.56, 0, 0.94), (3.2, 0.78, 0.5, 0, 0.9), (3.66, 0.5, 0.34, 0, 0.84), (3.76, 0, 0, 0, 0.82)], 3), 11)
    loft(m, "TorsoBolso", pocket, Loft([(1.88, 0.4, 0.1, 0, 1.42), (1.95, 0.56, 0.2, 0, 1.44), (2.5, 0.56, 0.2, 0, 1.46), (2.62, 0.4, 0.1, 0, 1.44)], 3.2), 10)
    m.sweep("TorsoBolso", pocket, [(-0.16, 3.68, 0.84), (-0.14, 3.92, 0.84), (0.14, 3.92, 0.84), (0.16, 3.68, 0.84)], 0.055, segments=4)
    points = [((0.2 if k % 2 == 0 else 0.09) * math.sin(math.pi * k / 5), (0.2 if k % 2 == 0 else 0.09) * math.cos(math.pi * k / 5)) for k in range(10)]
    m.prism("TorsoEstrela", star, points, 0.09, (0.68, 2.2, 1.44), (0, 20, 12), plane="XY")
    for side in (-1, 1):
        m.sweep("TorsoMochila", bag, [TORSO.point(side * 52, 2.3, 0.02), TORSO.point(side * 38, 2.7, 0.06), TORSO.point(side * 36, 3.1, 0.06), Vector((side * 0.46, 3.46, -0.04)), Vector((side * 0.46, 3.4, 0.5))],
                0.09, segments=4)
    # a camiseta da escola: a gola e a faixa
    band(m, "TorsoFaixa", lp.rgb(38, 84, 196), TORSO, (2.62, 2.8), 0.02, 10)
    # a saia do uniforme
    loft(m, "HipSaia", lp.rgb(38, 84, 196), Loft([(1.34, 0, 0), (1.35, 0.78, 0.66), (1.42, 0.8, 0.68), (1.9, 0.7, 0.53), (2.2, 0.62, 0.46), (2.32, 0, 0)], 2.2), 12)
    m.pivot()
    return m


def executivo():
    """Norberto, atrasado: o paletó, a gravata voando, a maleta, o café e o cabelo penteado por cima da careca."""
    m = model("PedExecutivo", PERSON_TRIS)
    hair, suit, tie, case, gold = lp.rgb(74, 50, 38), lp.rgb(52, 62, 104), lp.rgb(236, 56, 64), lp.rgb(150, 88, 48), lp.rgb(255, 206, 84)
    # o cabelo só dos lados e atrás, e as três mechas por cima
    def ring(bm):
        cols = 12
        rows = []
        for v, g in ((0, -0.01), (0.22, 0.06), (0.62, 0.11), (1, -0.03)):
            rows.append([bm.verts.new(skull(62 + 236 * i / cols, 52 + (62 if 2 < i < 10 else 46) * v, g if 0 < i < cols else -0.02)) for i in range(cols + 1)])
        for a, b in zip(rows, rows[1:]):
            for i in range(cols):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    add_open(m, "HeadCabelo", hair, ring, middle=(0, HEAD_Y, 0))
    for k in range(3):
        d = 20 + 13 * k
        lock(m, "HeadCabelo", hair, [skull(78, 58 - 4 * k, 0.05), skull(50, d + 8, 0.05), skull(0, d - 4, 0.06), skull(-50, d + 6, 0.05), skull(-74, 48 - 2 * k, 0.05)], [0.05, 0.055, 0.055, 0.045, 0.02], 5)
    brows(m, hair, -0.05, thick=0.055)
    patch(m, "HeadCabelo", hair, [(-0.26, -0.29), (-0.16, -0.22), (0, -0.245), (0.16, -0.22), (0.26, -0.29), (0.12, -0.33), (0, -0.3), (-0.12, -0.33)], 0.07, rings=1)
    # o paletó aberto: as duas abas compridas e as lapelas
    coat = Loft([(1.62, 0.72, 0.52), (2.1, 0.68, 0.48), (2.6, 0.66, 0.48), (2.98, 0.74, 0.48), (3.22, 0.72, 0.44), (3.42, 0.52, 0.35), (3.52, 0.3, 0.27)], 2.5)
    wrap(m, "TorsoPaleto", suit, coat, lambda v: (30 - 8 * v, 330 + 8 * v), (1.62, 2.1, 2.98, 3.23, 3.42, 3.5), 0.05, cols=11)
    for side in (-1, 1):
        m.sweep("TorsoLapela", lp.rgb(38, 46, 82), [coat.point(side * 24, 2.44, 0.08), coat.point(side * 30, 2.9, 0.1), coat.point(side * 32, 3.24, 0.09), coat.point(side * 60, 3.47, 0.05)], [0.03, 0.09, 0.1, 0.06], segments=4)
    # a gravata: o nó, e a tira que voa por cima do ombro
    m.sphere("TorsoGravata", tie, 0.1, tuple(TORSO.face(0, 3.3, 0.05)), segments=6, rings=4)
    pts = [TORSO.face(0, 3.24, 0.07), TORSO.face(-0.06, 3.02, 0.14), Vector((-0.3, 3.1, -0.68)), Vector((-0.62, 3.42, -0.52)), Vector((-0.82, 3.66, -0.1)), Vector((-0.9, 3.6, 0.42)), Vector((-1.02, 3.72, 0.8))]
    def ribbon(bm):
        rows = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = t.cross(Vector((0.35, 1, -0.2)) if i > 1 else Vector((0, 0, -1))).normalized()
            up = side.cross(t).normalized()
            w = (0.07, 0.11, 0.14, 0.16, 0.18, 0.2, 0.04)[i]
            rows.append([bm.verts.new(p + side * a * w + up * b * 0.03) for a, b in ((-1, 0), (0, 1), (1, 0), (0, -1))])
        for a, b in zip(rows, rows[1:]):
            for k in range(4):
                bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
        bm.faces.new(rows[0])
        bm.faces.new(rows[-1])
    m.add("TorsoGravata", tie, ribbon)
    # a maleta na mão esquerda e o relógio de ouro; o café na direita
    x = -1.08
    box(m, "HandLMaleta", case, (0.36, 0.98, 1.44), (x, 0.92, 0), bevel=0.1)
    m.sweep("HandLMaleta", case, [(x, 1.38, -0.26), (x, 1.56, -0.2), (x, 1.56, 0.2), (x, 1.38, 0.26)], 0.055, segments=5)
    for z in (-0.42, 0.42):
        box(m, "HandLFecho", gold, (0.4, 0.2, 0.13), (x, 1.22, z), bevel=0.0)
    m.cylinder("ForeLRelogio", gold, 0.12, 0.215, (-0.975, 2.02, 0), segments=8)
    m.lathe("HandRCopo", WHITE, [(0, 1.4), (0.13, 1.4), (0.18, 1.86), (0, 1.86)], (0.86, 0, -0.26), segments=8)
    m.lathe("HandRTampa", case, [(0, 1.84), (0.21, 1.84), (0.19, 1.93), (0, 1.95)], (0.86, 0, -0.26), segments=8)
    m.pivot()
    return m


def craque():
    """Juninho, o craque: cabelo descolorido, a camisa 10 do time da rua, meião e a bola."""
    m = model("PedCraque", PERSON_TRIS)
    blond, white, blue, ink = lp.rgb(255, 224, 130), lp.rgb(250, 250, 246), lp.rgb(24, 96, 214), lp.rgb(32, 30, 40)
    # o cabelo descolorido: a lateral no degradê escuro e os gomos altos em cima
    shell(m, "HeadCabelo", ink, (48, 58, 88, 100, 104), 0.035, segments=12, rows=2)
    shell(m, "HeadLoiro", blond, (43, 50, 60, 66, 70), (0.13, 0.12, 0.11, 0.11, 0.11), segments=14, rows=3, tuck=0.0, top=0.1,
          wave=lambda turn, v: 0.05 * math.cos(math.radians(turn * 7)) * math.sin(math.pi * v))
    brows(m, ink, 0.02, thick=0.045)
    # as listras da camisa na frente, o painel azul das costas com o 10
    for turn in (-60, 0, 60):
        band(m, "TorsoListra", blue, TORSO, (2.12, 2.26, 2.6, 2.98, 3.22, 3.36), 0.03, 2, (turn - 15, turn + 15), middle=(0, 2.8, 0))
    band(m, "TorsoListra", blue, TORSO, (2.12, 2.26, 2.6, 2.98, 3.22, 3.36), 0.035, 5, (105, 255), middle=(0, 2.8, 0))

    def at(x, y):
        return TORSO.face(x, 2.8 + y, 0.06, 1)
    m.sweep("TorsoNumero", white, [at(-0.36, 0.18), at(-0.2, 0.34), at(-0.2, 0.0), at(-0.2, -0.36)], 0.075, segments=4)
    m.sweep("TorsoNumero", white, [at(0.18 + 0.17 * math.sin(a), 0.34 * math.cos(a)) for a in [2 * math.pi * i / 9 for i in range(10)]], 0.07, segments=4)
    m.cylinder("ArmLFaixa", lp.rgb(255, 206, 70), 0.17, 0.325, (-0.92, 2.7, 0), (0, 0, -4), segments=8)
    # a bola: fica no pé dele, e o jogo a faz quicar (RootBola)
    r, c = 0.42, (0.36, 0.42, -1.0)
    m.sphere("RootBola", white, r, c, segments=12, rings=8)
    for d in ((0, 1, 0), (0, -1, 0), (0.85, 0.35, 0), (-0.85, 0.35, 0), (0, 0.35, 0.85), (0, 0.35, -0.85), (0.6, -0.45, -0.6), (-0.6, -0.45, 0.6), (0.6, -0.45, 0.6), (-0.6, -0.45, -0.6)):
        n = Vector(d).normalized()
        a = n.orthogonal().normalized()
        b = n.cross(a)

        def spot(x, y, g, n=n, a=a, b=b):
            return Vector(c) + (n * math.sqrt(max(0, r * r - x * x - y * y)) + a * x + b * y) + n * g
        patch(m, "RootGomos", ink, oval(0, 0, 0.14, 0.14, 5), 0.012, where=spot, rings=1, edge=0.004, middle=c)
    m.pivot()
    return m


def surfista():
    """Kauã, o surfista: cabelo comprido queimado de sol, colar de concha, bermuda florida e a prancha debaixo do braço."""
    m = model("PedSurfista", PERSON_TRIS)
    hair, board, stripe, coral = lp.rgb(232, 184, 96), lp.rgb(255, 246, 224), lp.rgb(24, 186, 196), lp.rgb(255, 98, 84)
    shell(m, "HeadCabelo", hair, (44, 56, 86, 116, 124), (0.1, 0.11, 0.13, 0.14, 0.14), segments=14, rows=3, top=0.05)
    brows(m, lp.rgb(150, 104, 52), -0.02, thick=0.045)
    # as mechas compridas até o ombro e a franja jogada para o lado
    for side in (-1, 1):
        for turn, low, r in ((76, 3.05, 0.17), (108, 2.86, 0.2), (142, 2.78, 0.2)):
            a, b = skull(side * turn, 84, 0.08), skull(side * turn, 122, 0.12)
            lock(m, "HeadCabelo", hair, [a, b, Vector((b.x * 1.12, 3.4, b.z + 0.06)), Vector((b.x * 1.0, low, b.z + 0.12))], [r * 0.8, r, r * 0.95, r * 0.35], 5)
    lock(m, "HeadCabelo", hair, [skull(180, 80, 0.06), skull(180, 124, 0.1), Vector((0, 3.3, 0.66)), Vector((0, 2.72, 0.6))], [0.2, 0.24, 0.22, 0.08], 6)
    lock(m, "HeadCabelo", hair, [skull(20, 26, 0.08), skull(-8, 46, 0.12), skull(-38, 62, 0.1), skull(-62, 88, 0.06)], [0.1, 0.13, 0.11, 0.03], 5)
    # o colar e a bermuda florida
    m.sweep("TorsoColar", board, [TORSO.point(t, 3.3 - 0.16 * math.cos(math.radians(t)), 0.03) for t in range(-90, 91, 30)], 0.035, segments=4)
    m.dome("TorsoColar", board, 0.1, 0.06, tuple(TORSO.face(0, 3.1, 0.0)), (-90, 0, 0), segments=6, rings=2)
    for side in (-1, 1):
        for turn, y in ((side * 18, 1.62), (side * 70, 1.4), (side * 150, 1.58)):
            def spot(x, yy, g, turn=turn, y=y, side=side):
                p = SHORTS.point(turn * side + math.degrees(x / 0.36), y + yy, g)
                return Vector((p.x * side, p.y, p.z))
            patch(m, "LegRFlor" if side > 0 else "LegLFlor", board, oval(0, 0, 0.12, 0.12, 5), 0.025, where=spot, rings=1, edge=0.004, middle=(side * 0.38, y, 0))
    # a prancha entre o corpo e o braço direito, a ponta para cima e para a frente
    out = []
    for k in range(16):
        a = 2 * math.pi * k / 16
        u = math.cos(a)
        out.append((2.45 * u, 0.56 * power(math.sin(a), 0.86) * (1 - 0.12 * u)))
    m.slab("TorsoPrancha", board, out, 0.2, (1.0, 2.24, -0.12), (-9, 0, 0), plane="ZY", bevel=0.07, segments=1)
    for dy, w, col in ((0.0, 0.13, coral), (0.25, 0.07, stripe), (-0.25, 0.07, stripe)):
        m.box("TorsoFaixa" if col == coral else "TorsoFaixa2", col, (0.215, w * 2, 3.6 if dy == 0 else 2.7), (1.0, 2.24 + dy, -0.12), (-9, 0, 0), bevel=0.02)
    m.pivot()
    return m


def vendedor():
    """Seu Tião, do picolé: o boné com aba na nuca, a camisa de sol e o isopor pendurado no pescoço, cheio de picolé."""
    m = model("PedVendedor", PERSON_TRIS)
    gray, orange, foam, ink = lp.rgb(236, 234, 232), lp.rgb(255, 128, 30), lp.rgb(248, 250, 252), lp.rgb(48, 44, 54)
    # o boné: a copa, a aba da frente e o pano que cobre a nuca
    shell(m, "HeadBone", foam, (50, 56, 74, 82, 82), 0.11, segments=16, rows=3, top=0.05, soft=False)
    brim(m, "HeadAba", orange, 52, 0.5, grow=0.12, span=70, drop=0.1)

    def flap(bm):
        rows = [[bm.verts.new(skull(80 + 200 * i / 8, 76 + (66 if v else 0), 0.09 + 0.16 * v + (0.05 * math.cos(i * math.pi) * v))) for i in range(9)] for v in (0, 0.5, 1)]
        rows.append([bm.verts.new(skull(80 + 200 * i / 8, 140, 0.03)) for i in range(9)])
        out = [bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])) for a, b in zip(rows, rows[1:]) for i in range(8)]
        clear(out[:16])
    add_open(m, "HeadAba", orange, flap, middle=(0, HEAD_Y, 0))
    # a barba branca bem aparada, o bigode e as sobrancelhas
    brows(m, gray, -0.03, thick=0.055)
    beard = [(-0.6, -0.16), (-0.5, -0.24), (-0.36, -0.22), (-0.2, -0.24), (0, -0.21), (0.2, -0.24), (0.36, -0.22), (0.5, -0.24), (0.6, -0.16), (0.54, -0.46), (0.34, -0.66), (0, -0.73), (-0.34, -0.66), (-0.54, -0.46)]

    patch(m, "HeadCabelo", gray, beard, 0.1, rings=3, edge=0.016)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.36, 0.2, 0.04, 0.16, 6), 0.125, rings=1, edge=0.06)
    # o isopor: a caixa, a tampa laranja aberta para trás, os picolés e a correia no pescoço
    y, z = 2.18, -1.06
    box(m, "TorsoIsopor", foam, (1.86, 1.08, 1.06), (0, y, z), bevel=0.12, segments=2)
    box(m, "TorsoTampa", orange, (1.94, 0.2, 1.12), (0, y + 0.46, z), bevel=0.07)
    box(m, "TorsoLetra", lp.rgb(20, 150, 220), (1.4, 0.42, 0.06), (0, y - 0.12, z - 0.52), bevel=0.025)
    for x, zz, tilt, col in ((-0.62, -0.1, 10, (255, 92, 130)), (-0.2, 0.14, -6, (120, 214, 96)), (0.24, -0.12, 5, (255, 206, 62)), (0.64, 0.12, -11, (128, 86, 220))):
        m.capsule("TorsoPicole%d" % (1 + (x > -0.4) + (x > 0) + (x > 0.4)), lp.rgb(*col), 0.24, 0.16, (x, y + 0.82, z + zz), (0, 0, tilt), scale=(1, 1, 0.6), segments=6, rings=2)
    for side in (-1, 1):
        m.sweep("TorsoCorreia", ink, [Vector((side * 0.86, y + 0.4, z)), Vector((side * 0.62, 3.12, -0.62)), Vector((side * 0.4, 3.5, -0.2)), Vector((side * 0.2, 3.6, 0.28))], 0.06, segments=5)
    m.pivot()
    return m


def turista():
    """Walter, o turista: chapéu de palha, camisa de flor aberta na barriga, câmera no peito, protetor no nariz e meia com sandália."""
    m = model("PedTurista", PERSON_TRIS)
    straw, ribbon, shirt, flower, dark, silver = lp.rgb(246, 210, 128), lp.rgb(236, 74, 82), lp.rgb(20, 168, 176), lp.rgb(255, 214, 82), lp.rgb(44, 46, 58), lp.rgb(196, 204, 216)
    hair = lp.rgb(214, 132, 66)
    # o cabelo que sobra embaixo do chapéu, o chapéu com a fita e a aba ondulada
    shell(m, "HeadCabelo", hair, (60, 66, 90, 112, 114), 0.05, segments=12, rows=2)
    brows(m, hair, -0.05, thick=0.05)
    crown = Loft([(4.66, 0.74, 0.7), (4.9, 0.72, 0.68), (5.14, 0.62, 0.58), (5.26, 0, 0)], 2.2)
    loft(m, "HeadPalha", straw, crown, 14)
    hat_brim(m, "HeadPalha", straw, 4.72, 0.68, 1.3, rise=-0.04, wave=0.09, waves=2, segments=14)
    band(m, "HeadFita", ribbon, crown, (4.72, 4.9), 0.03, 14)
    # o nariz branco de protetor
    n = face(0, -0.12)
    m.sphere("HeadProtetor", WHITE, 0.142, (0, n.y + 0.02, n.z - 0.03), scale=(1.02, 0.6, 0.9), segments=8, rings=4)
    # a camisa aberta por cima da barriga, com as flores
    wrap(m, "TorsoCamisa", shirt, BELLY, lambda v: (34 - 14 * v, 326 + 14 * v), (1.98, 3.46), lambda v: 0.07 - 0.02 * v, cols=12, rows=4)
    for turn, y in ((58, 2.35), (92, 2.95), (128, 2.3), (180, 2.86), (-140, 2.32), (-96, 2.92), (-56, 2.4), (-40, 3.1), (44, 3.06)):
        def spot(x, yy, g, turn=turn, y=y):
            return BELLY.point(turn + math.degrees(x / 0.76), y + yy, g + 0.065)
        patch(m, "TorsoFlor", flower, oval(0, 0, 0.14, 0.14, 5), 0.025, where=spot, rings=1, edge=0.002)
    for side in (-1, 1):
        m.sweep("TorsoCamisa", shirt, [BELLY.point(side * 24, 3.16, 0.08), BELLY.point(side * 34, 3.4, 0.08), BELLY.point(side * 90, 3.5, 0.08)], [0.04, 0.12, 0.09], segments=4)
    # a câmera pendurada no pescoço
    c = BELLY.face(0, 2.78, 0.22)
    box(m, "TorsoCamera", dark, (0.78, 0.5, 0.3), tuple(c), bevel=0.07)
    m.cylinder("TorsoCamera", dark, 0.3, 0.2, (0.04, c.y - 0.01, c.z - 0.26), axis="Z", segments=10, bevel=0.03)
    m.torus("TorsoAro", silver, 0.18, 0.04, (0.04, c.y - 0.01, c.z - 0.41), (90, 0, 0), segments=9, tube_segments=3)
    box(m, "TorsoAro", silver, (0.24, 0.12, 0.2), (0, c.y + 0.29, c.z), bevel=0.0)
    for side in (-1, 1):
        m.sweep("TorsoCorreia", ribbon, [Vector((side * 0.38, c.y + 0.1, c.z)), BELLY.point(side * 30, 3.18, 0.1), Vector((side * 0.36, 3.5, -0.12)), Vector((side * 0.18, 3.56, 0.24))], 0.045, segments=4)
    m.pivot()
    return m


def roqueiro():
    """Zeca, o roqueiro: moicano, colete de couro com tachas, jeans rasgado, coturno e a guitarra nas costas."""
    m = model("PedRoqueiro", PERSON_TRIS)
    green, ink, leather, metal, red, wood = lp.rgb(60, 226, 98), lp.rgb(40, 34, 44), lp.rgb(46, 42, 54), lp.rgb(214, 220, 230), lp.rgb(226, 44, 60), lp.rgb(190, 130, 80)
    # o moicano: a lateral raspada e as pontas altas do meio da testa até a nuca
    shell(m, "HeadCabelo", ink, (48, 58, 84, 100, 104), 0.045, segments=14, rows=2, tuck=-0.03)
    brows(m, ink, 0.05, thick=0.05)
    for turn, down, high in ((0, 48, 0.5), (0, 30, 0.78), (0, 10, 0.92), (180, 12, 0.94), (180, 34, 0.84), (180, 57, 0.68), (180, 82, 0.5)):
        a, b = skull(turn, down, -0.05), skull(turn, max(0, down - (6 if turn == 0 else -6)), high)

        def spike(bm, a=a, b=b):
            up = (b - a).normalized()
            side = Vector((1, 0, 0))
            back = up.cross(side).normalized()
            low = [bm.verts.new(a + side * 0.2 * math.cos(t) + back * 0.3 * math.sin(t)) for t in [2 * math.pi * k / 6 for k in range(6)]]
            mid = [bm.verts.new(a + (b - a) * 0.52 + side * 0.15 * math.cos(t) + back * 0.25 * math.sin(t)) for t in [2 * math.pi * k / 6 for k in range(6)]]
            tip = bm.verts.new(b)
            for k in range(6):
                j = (k + 1) % 6
                bm.faces.new((low[k], low[j], mid[j], mid[k]))
                bm.faces.new((mid[k], mid[j], tip))
            bm.faces.new(low)
        m.add("HeadMoicano", green, spike)
    # o brinco, o colete com tachas nos ombros e o raio na camiseta
    m.torus("HeadBrinco", metal, 0.09, 0.03, (-0.84, 3.9, 0.04), (0, 0, 90), segments=7, tube_segments=3, material="Metal")
    wrap(m, "TorsoColete", leather, TORSO, lambda v: (38 - 10 * v, 322 + 10 * v), (2.12, 3.44), 0.055, cols=14, rows=4)
    for side in (-1, 1):
        for turn, y in ((62, 3.3), (90, 3.34), (118, 3.3), (34, 2.9), (34, 2.6), (34, 2.3)):
            p, q = TORSO.point(side * turn, y, 0.04), TORSO.point(side * turn, y, 0.2)

            def stud(bm, p=p, q=q):
                n = (q - p).normalized()
                a = n.orthogonal().normalized()
                b = n.cross(a)
                low = [bm.verts.new(p + (a * math.cos(t) + b * math.sin(t)) * 0.065) for t in [2 * math.pi * k / 5 for k in range(5)]]
                tip = bm.verts.new(q)
                for k in range(5):
                    bm.faces.new((low[k], low[(k + 1) % 5], tip))
            add_open(m, "TorsoTacha", metal, stud, "Metal", middle=tuple(p - (q - p)))
    bolt = [(0.12, 0.34), (-0.2, -0.04), (0.0, -0.04), (-0.1, -0.34), (0.2, 0.06), (0.0, 0.06)]
    def flash(bm):
        front = [bm.verts.new(TORSO.face(x, 2.76 + y, 0.03)) for x, y in bolt]
        for tri in ((0, 1, 2), (0, 2, 5), (5, 2, 3), (5, 3, 4)):
            bm.faces.new([front[i] for i in tri])
    add_open(m, "TorsoRaio", red, flash)
    # a guitarra atravessada nas costas: o corpo de dois chifres, o braço e a mão com as tarraxas
    turn = Matrix.Translation((0.1, 2.5, 0.74)) @ Matrix.Rotation(math.radians(38), 4, "Z")
    outline = [(0.0, 0.62), (0.34, 0.86), (0.5, 0.72), (0.36, 0.36), (0.46, 0.02), (0.62, -0.36), (0.44, -0.72), (0, -0.84), (-0.44, -0.72), (-0.62, -0.36), (-0.46, 0.02), (-0.36, 0.36), (-0.5, 0.78), (-0.32, 0.9)]
    m.add("TorsoGuitarra", red, lp.shape_prism, turn, outline=outline, depth=0.26, plane="XY", bevel=0.05)
    m.add("TorsoBraco", wood, lp.shape_box, turn @ Matrix.Translation((0, 1.55, 0.05)), size=(0.17, 2.2, 0.12), bevel=0.03)
    m.add("TorsoGuitarra", red, lp.shape_box, turn @ Matrix.Translation((0, 2.78, 0.05)) @ Matrix.Rotation(math.radians(-8), 4, "Z"), size=(0.32, 0.46, 0.13), bevel=0.05)
    for yy in (0.18, -0.22):
        m.add("TorsoCaptador", metal, lp.shape_box, turn @ Matrix.Translation((0, yy, 0.14)), "Metal", size=(0.42, 0.13, 0.08))
    m.sweep("TorsoCorreia", ink, [TORSO.point(-120, 2.3, 0.06), TORSO.point(-60, 2.55, 0.08), TORSO.point(0, 2.98, 0.07), TORSO.point(42, 3.3, 0.08), Vector((0.5, 3.48, 0.2)), Vector((0.62, 3.2, 0.62))], 0.055, segments=4)
    m.pivot()
    return m


def dj():
    """DJ Nati: tranças compridas de ponta acesa, óculos e fone de neon e a caixa de som no ombro."""
    m = model("PedDJ", PERSON_TRIS)
    hair, jacket, pink, cyan, dark = lp.rgb(48, 34, 52), lp.rgb(92, 44, 168), lp.rgb(255, 60, 172), lp.rgb(50, 240, 255), lp.rgb(36, 34, 48)
    shell(m, "HeadCabelo", hair, (46, 56, 84, 112, 118), 0.08, segments=14, rows=2, top=0.04)
    brows(m, hair, 0.0, y=0.4, thick=0.04)
    # as tranças, com a ponta acesa
    for side in (-1, 1):
        for turn, low, out in ((80, 2.45, 1.12), (140, 2.0, 1.1)):
            a, b = skull(side * turn, 80, 0.08), skull(side * turn, 124, 0.12)
            mid = Vector((b.x * out, 3.3, b.z * 1.0 + 0.14))
            tip = Vector((b.x * out * 1.02, low + 0.42, b.z + 0.24))
            m.sweep("HeadCabelo", hair, [a, b, mid, tip], [0.12, 0.145, 0.14, 0.12], segments=4)
            m.lathe("HeadPonta", cyan if turn == 80 else pink, [(0, -0.32), (0.16, -0.18), (0.135, 0.06)], tuple(tip), segments=6, material="Neon")
    headphones(m, cyan, cyan, "Neon")
    # os óculos: uma lente só, acesa
    patch(m, "HeadOculos", pink, [(-0.62, 0.12), (-0.56, 0.24), (-0.3, 0.29), (0, 0.28), (0.3, 0.29), (0.56, 0.24), (0.62, 0.12), (0.54, -0.06), (0.32, -0.12), (0.1, -0.05), (-0.1, -0.05), (-0.32, -0.12), (-0.54, -0.06)],
          0.13, rings=2, edge=0.03, material="Neon")
    # a jaqueta larga e curta, com a gola alta e o zíper aceso
    puff = Loft([(2.2, 0.72, 0.56), (2.32, 0.84, 0.66), (2.7, 0.84, 0.64), (3.06, 0.86, 0.6), (3.3, 0.74, 0.5), (3.5, 0.5, 0.42), (3.62, 0.46, 0.42)], 2.5)
    wrap(m, "TorsoJaqueta", jacket, puff, (13, 347), (2.2, 3.6), lambda v: 0.05 + 0.05 * abs(math.sin(v * math.pi * 2)), cols=12, rows=4)
    for side in (-1, 1):
        m.sweep("TorsoZiper", cyan, [puff.point(side * 13, y, 0.07) for y in (2.24, 2.7, 3.2, 3.56)], 0.034, segments=3, material="Neon")
    # a caixa de som no ombro direito, com os dois alto-falantes acesos
    c = Vector((1.05, 3.86, 0.0))
    box(m, "TorsoSom", dark, (0.62, 0.92, 1.9), tuple(c), (0, 0, 0), bevel=0.12)
    for z in (-0.5, 0.5):
        m.torus("TorsoAlto", pink, 0.3, 0.055, (c.x + 0.32, c.y, z), (0, 0, 90), segments=9, tube_segments=3, material="Neon")
        m.dome("TorsoCone", lp.rgb(120, 116, 140), 0.19, 0.08, (c.x + 0.3, c.y, z), (0, 0, -90), segments=7, rings=1)
    m.sweep("TorsoAlca", cyan, [c + Vector((0, 0.44, -0.6)), c + Vector((0, 0.68, -0.5)), c + Vector((0, 0.68, 0.5)), c + Vector((0, 0.44, 0.6))], 0.05, segments=5, material="Neon")
    m.pivot()
    return m


def madame():
    """Dona Vivi, a madame: lenço na cabeça, óculos escuros enormes, gola de pelúcia e o vira-lata caramelo dentro da bolsa."""
    m = model("PedMadame", PERSON_TRIS)
    scarf, dark, fur, dress, gold, bag, dog = lp.rgb(255, 84, 118), lp.rgb(28, 26, 36), lp.rgb(252, 246, 238), lp.rgb(18, 140, 110), lp.rgb(255, 206, 84), lp.rgb(240, 66, 74), lp.rgb(222, 150, 78)
    # o topete que aparece, o lenço amarrado no queixo e as pontas do nó
    lock(m, "HeadCabelo", lp.rgb(120, 58, 36), [skull(-52, 62, 0.04), skull(-24, 48, 0.12), skull(8, 44, 0.13), skull(44, 58, 0.05)], [0.05, 0.13, 0.14, 0.04], 6)
    shell(m, "HeadLenco", scarf, (42, 60, 124, 138, 134), (0.12, 0.13, 0.17, 0.15, 0.17), segments=14, rows=3, top=0.05)
    for side in (-1, 1):
        m.sweep("HeadLenco", scarf, [skull(side * 78, 116, 0.06), skull(side * 58, 142, 0.05), Vector((side * 0.06, 3.38, -0.52))], [0.13, 0.11, 0.08], segments=4)
        lock(m, "HeadLenco", scarf, [Vector((0, 3.38, -0.52)), Vector((side * 0.18, 3.24, -0.68)), Vector((side * 0.27, 3.02, -0.68))], [0.07, 0.11, 0.03], 4)
    for turn, down in ((-60, 38), (-20, 18), (60, 40), (110, 62), (-110, 60), (180, 40), (150, 92), (-150, 90)):
        def dot(x, y, g, turn=turn, down=down):
            return skull(turn + math.degrees(x / 0.8) / max(0.3, math.sin(math.radians(down))), down - math.degrees(y / 0.8), g + 0.14)
        patch(m, "HeadBolinha", WHITE, oval(0, 0, 0.09, 0.09, 5), 0.035, where=dot, rings=1, edge=0.0, middle=(0, HEAD_Y, 0))
    # os óculos de gatinho, enormes, e o batom
    for side in (-1, 1):
        patch(m, "HeadOculos", dark, [(side * x, y) for x, y in ((0.05, 0.12), (0.12, 0.26), (0.34, 0.33), (0.6, 0.38), (0.54, 0.1), (0.42, -0.12), (0.24, -0.16), (0.09, -0.06))], 0.16, rings=2, edge=0.1)
    m.sweep("HeadOculos", dark, [face(-0.08, 0.14, 0.13), face(0.08, 0.14, 0.13)], 0.035, segments=4)
    patch(m, "HeadBatom", lp.rgb(214, 30, 60), [(-0.15, -0.4), (-0.06, -0.33), (0, -0.355), (0.06, -0.33), (0.15, -0.4), (0.07, -0.48), (-0.07, -0.48)], 0.06, rings=1)
    # a gola de pelúcia, o vestido justo com barra e o colar
    m.torus("TorsoPele", fur, 0.52, 0.2, (0, 3.34, 0), (0, 0, 0), scale=(1.1, 1, 0.92), segments=10, tube_segments=5)
    for k in range(5):
        a = math.radians(-60 + 30 * k)
        m.sphere("TorsoColar", gold, 0.078, (0.42 * math.sin(a), 3.08 - 0.1 * math.cos(a), -0.44 - 0.07 * math.cos(a)), segments=5, rings=2)
    loft(m, "HipVestido", dress, Loft([(0.98, 0, 0), (0.99, 0.67, 0.54), (1.06, 0.71, 0.58), (1.5, 0.73, 0.55), (1.85, 0.72, 0.53), (2.1, 0.64, 0.46), (2.3, 0, 0)], 2.4), 11)
    for side, foot in ((1, "FootRSalto"), (-1, "FootLSalto")):
        m.cylinder(foot, bag, 0.2, 0.06, (side * FOOT_X, 0.1, 0.2), segments=6, radius2=0.1)
    # a bolsa pendurada na mão esquerda, com o caramelo olhando para fora
    x, d = -1.12, -0.6  # d: a bolsa desce do antebraço para a mão
    loft(m, "HandLBolsa", bag, Loft([(y + d, w, k, x) for y, w, k in ((1.02, 0.24, 0.42), (1.08, 0.31, 0.52), (1.5, 0.33, 0.55), (1.72, 0.28, 0.48), (1.76, 0.2, 0.4))], 2.8), 10)
    m.sweep("HandLBolsa", bag, [(x, 1.68 + d, -0.36), (x + 0.08, 2.06 + d, -0.24), (x + 0.1, 2.18 + d, 0), (x + 0.08, 2.06 + d, 0.24), (x, 1.68 + d, 0.36)], 0.05, segments=4)
    m.cylinder("HandLFecho", gold, 0.08, 0.1, (x - 0.33, 1.4 + d, 0), axis="X", segments=8)
    m.sphere("HandLCaramelo", dog, 0.27, (x - 0.04, 1.93 + d, -0.2), scale=(0.95, 0.95, 1), segments=8, rings=4)
    m.sphere("HandLCaramelo", dog, 0.13, (x - 0.06, 1.86 + d, -0.44), scale=(0.9, 0.75, 1), segments=6, rings=3)
    for side in (-1, 1):
        m.add("HandLCaramelo", dog, lp.shape_cylinder, turned(x - 0.04 + side * 0.17, 2.16 + d, -0.16, 0, 0, side * -24), length=0.28, radius=0.1, radius2=0.02, segments=5)
        m.sphere("HandLFocinho", dark, 0.048, (x - 0.05 + side * 0.1, 1.98 + d, -0.43), segments=5, rings=2)
    m.sphere("HandLFocinho", dark, 0.06, (x - 0.06, 1.91 + d, -0.57), segments=5, rings=2)
    m.pivot()
    return m


def jardineiro():
    """Seu Zé, o jardineiro: chapéu de pano, bigodão, macacão, galocha e a espada-de-são-jorge no braço; na outra mão, o regador."""
    m = model("PedJardineiro", PERSON_TRIS)
    gray, hat, denim, pot, leaf, edge, can = lp.rgb(150, 142, 140), lp.rgb(196, 214, 104), lp.rgb(54, 100, 176), lp.rgb(204, 96, 56), lp.rgb(46, 148, 78), lp.rgb(232, 222, 110), lp.rgb(255, 190, 40)
    fringe(m, "HeadCabelo", gray, (90, 90, 96, 112, 114), 66, 7, grow=(0.05, 0.09, -0.02))
    brows(m, gray, -0.02, thick=0.06)
    # o bigodão
    for side in (-1, 1):
        lock(m, "HeadCabelo", gray, [face(0, -0.27, 0.05), face(side * 0.16, -0.27, 0.09), face(side * 0.32, -0.36, 0.06), face(side * 0.42, -0.31, 0.03)], [0.08, 0.11, 0.075, 0.025], 5)
    # o chapéu de pano
    loft(m, "HeadChapeu", hat, Loft([(4.6, 0.8, 0.76), (4.86, 0.77, 0.73), (5.1, 0.66, 0.62), (5.2, 0, 0)], 2.4), 11)
    hat_brim(m, "HeadChapeu", hat, 4.68, 0.72, 1.12, rise=-0.2, segments=11)
    # o macacão: o peito com o bolso, as alças e os botões
    wrap(m, "TorsoMacacao", denim, BELLY, (-40, 40), (2.05, 2.26, 2.58, 2.95, 3.04), 0.06, cols=5)
    band(m, "TorsoMacacao", denim, BELLY, (2.05, 2.5), 0.045, 9, (36, 324), 2, middle=(0, 2.3, 0))
    wrap(m, "TorsoBolso", lp.rgb(40, 78, 144), BELLY, (-19, 19), (2.42, 2.8), 0.095, cols=4, rows=1)
    for side in (-1, 1):
        m.sweep("TorsoMacacao", denim, [BELLY.point(side * 32, 2.96, 0.05), BELLY.point(side * 34, 3.24, 0.06), Vector((side * 0.46, 3.47, 0.0)), Vector((side * 0.4, 3.24, 0.44)), Vector((side * 0.3, 2.44, 0.7))], 0.075, segments=4)
        m.sphere("TorsoBotao", can, 0.075, tuple(BELLY.point(side * 32, 2.94, 0.07)), segments=6, rings=3)
    # o vaso debaixo do braço esquerdo com a espada-de-são-jorge
    x, z = -1.16, -0.34
    m.lathe("TorsoVaso", pot, [(0, 1.86), (0.3, 1.86), (0.42, 2.42), (0.48, 2.44), (0.48, 2.6), (0.38, 2.6), (0, 2.56)], (x, 0, z), segments=9)
    for k, (dx, dz, tall, lean) in enumerate(((0, 0, 2.3, 0), (-0.18, 0.08, 1.85, 9), (0.16, -0.06, 1.95, -8), (0.02, -0.2, 1.5, 3))):
        for width, thick, col, label in ((0.165, 0.045, edge, "TorsoBeirada"), (0.1, 0.075, leaf, "TorsoFolha")):
            def blade(bm, width=width, thick=thick, tall=tall, k=k):
                rows = []
                for v, w in ((0, 0.8), (0.6, 1)):
                    tw = math.radians(k * 50 + 40 * v)
                    rows.append([bm.verts.new((a * width * w * math.cos(tw) - b * thick * math.sin(tw), tall * v, a * width * w * math.sin(tw) + b * thick * math.cos(tw))) for a, b in ((-1, 0), (0, 1), (1, 0), (0, -1))])
                tip = bm.verts.new((0, tall * (1.0 if width > 0.12 else 0.96), 0))
                for a, b in zip(rows, rows[1:]):
                    for i in range(4):
                        bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
                for i in range(4):
                    bm.faces.new((rows[-1][i], rows[-1][(i + 1) % 4], tip))
                bm.faces.new(rows[0])
            m.add(label, col, blade, turned(x + dx, 2.5, z + dz, 0, 0, lean))
    # o regador na mão direita
    x = 1.12
    m.lathe("HandRRegador", can, [(0, 0.5), (0.34, 0.5), (0.36, 0.56), (0.3, 1.14), (0.25, 1.18), (0, 1.18)], (x, 0, 0.06), segments=9)
    m.tube("HandRRegador", can, [(x, 0.72, -0.26), (x, 0.96, -0.62), (x, 1.24, -0.86)], [0.09, 0.07, 0.06], segments=5, cap_rings=1)
    m.cylinder("HandRBico", lp.rgb(236, 90, 60), 0.1, 0.17, (x, 1.29, -0.92), (-52, 0, 0), segments=8, radius2=0.13)
    m.sweep("HandRRegador", can, [(x, 1.16, -0.16), (x - 0.06, 1.52, -0.12), (x - 0.08, 1.58, 0.08), (x, 1.2, 0.36), (x, 0.8, 0.42)], 0.05, segments=5)
    m.pivot()
    return m


PEOPLE = [vo, entregador, estudante, executivo, craque, surfista, vendedor, turista, roqueiro, dj, madame, jardineiro]


def build(only=None):
    return [corpo()] + [person() for person in PEOPLE if not only or person.__name__ in only]


if __name__ == "__main__":
    lp.run(build)
