"""O muro e o portão de cada minério da base (Shared/LevelBook): Muralha1 a 8 e PortaoMinerio1 a 8, um desenho para cada.

O nível da base sobe o muro junto. O frame do muro é o da Cerca3 (Bases.py): o centro do terreno, no chão, +Z = a praça; a linha, a grossura e o
vão do portão (8) são os de sempre, e as caixas de colisão do PlotBuilder ficam onde estão. A altura é a High do minério; os pilares e os
enfeites sobem até 3 a mais. O frame do portão é o do Portao3 (Portoes.py): no chão, no meio do vão.
  1 Madeira    a cerca de tábua torta, com vão e remendo; ganha tábua nova, bola nos mourões e lampião no gancho, e no fim floreira e bolota
  2 Pedra      o claustro: a mureta de pedra bruta, os arcos com uma barra em cada; ganha lanterna de pedra, e no fim ameias e as pedras empilhadas
  3 Ferro      a caldeira: pilares redondos com flange, as barras e a engrenagem grande; ganha tampa de cobre e lampião, lanças, e a roda dentada
  4 Aco        o cofre: setas de aço apontando para o portão, e as grandes são os pilares; ganha a lâmpada no pescoço do pilar, as porcas, e o disco do segredo
  5 Ouro       a pilha de barras de ouro: mureta e pilares de lingote, o arco com o sol de raios e a moeda no meio; ganha lampião, as pontas, e a coroa
  6 Esmeralda  a lapidação em degraus: pilares de cristal de seis lados e a grade de molduras de canto cortado; no fim a pedra em cada uma
  7 Rubi       o palácio: pilares torcidos, arcos de ponta e corações na grade; no fim o rubi grande na garra
  8 Diamante   o gelo: pilares facetados e a grade que desenha um brilhante em cada vão; no fim os brilhantes mascarados
A FRENTE É GRADE (da Pedra em diante): uma mureta e a grade aberta, para quem está na praça ver a casa e o prédio. Os lados e o fundo são fechados.
Rótulos: sem prefixo = chega com o minério; P2_, P3_ e P4_ = a partir desse passo dele (o servidor tira o que ainda não chegou). Fundo_ = o meio do
muro de trás (|x| < 15,5), que sai quando o prédio está ali. P2_Vidro = o vidro dos lampiões (a transparência é do jogo), P2_Lampada = a lâmpada
dentro (LAMPS diz onde). O portão segue os rótulos do GateFX: FolhaE, FolhaD, PertoCadeado, PertoArgola e PertoGonzo.

Rodar: python3 avenida/art/blender/build_all.py Muralhas"""
import math
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

SHARED = os.path.join(HERE, "..", "..", "src", "ReplicatedStorage", "Shared")
WALL_TRIS, GATE_TRIS = 3000, 900  # o que vai para o jogo
WALL_DRAWN, GATE_DRAWN = 3300, 1000  # como desenhado: o lowpoly tira as faces enterradas (hidden.py) na hora de exportar
SIDE, BACK, FRONT = 29.5, -34.5, 34.0  # as linhas do cercado (PlotBuilder.buildFence): o meio da grossura, que é 1
GAP = 4.0  # meio vão do portão
CUT = 15.5  # até onde vai a peça Fundo_
HINGE = 3.8  # Config.PlotLook.GateLeaf.Hinge
VIEW = (0.42, 0.2, 1.0)
METAL = dict(material="Metal")
GLASS, WARM = lp.rgb(214, 236, 255), lp.rgb(255, 224, 138)  # os dos postes de vidro (PostesVidro.py)
INK, WHITE, PADLOCK, STEEL = lp.rgb(34, 36, 44), lp.rgb(250, 250, 248), lp.rgb(255, 200, 61), lp.rgb(206, 212, 224)
MIRROR = Matrix.Scale(-1, 4, (1, 0, 0))
LAMPS = {}  # nível -> (x, y, z) da lâmpada do pilar da direita, no frame do terreno (a outra é o espelho)


def ores():
    """(Id, High, corpo, claro, escuro) de cada minério, do LevelBook do jogo."""
    with open(os.path.join(SHARED, "LevelBook.luau"), encoding="utf-8") as f:
        text = f.read()
    tone = r"\{ (\d+), (\d+), (\d+) \}"
    rows = re.findall(r'Id = "(\w+)".*?High = ([\d.]+), Tone = \{ ' + ", ".join([tone] * 3), text)
    return [(r[0], float(r[1]), *(lp.rgb(*map(int, r[k:k + 3])) for k in (2, 5, 8))) for r in rows]


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# o modelo: desenha um lado e espelha o outro
# ---------------------------------------------------------------------------

class Obra(lp.Model):
    """O Model de sempre, com o espelho (both) e com formas abertas que já vêm com a face para fora (raw)."""
    flip = False

    def add(self, label, color, builder, matrix=None, material="", raw=False, **kw):
        tmp = bmesh.new()
        builder(tmp, **kw)
        if not raw:
            bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
            lp.face_out(tmp)
        m = matrix if matrix is not None else Matrix.Identity(4)
        if self.flip:
            m = MIRROR @ m
        bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
        if m.determinant() < 0:
            bmesh.ops.reverse_faces(tmp, faces=tmp.faces)
        mesh = bpy.data.meshes.new("tmp")
        tmp.to_mesh(mesh)
        if self.far is not None:
            size = max(max(v.co[k] for v in tmp.verts) - min(v.co[k] for v in tmp.verts) for k in range(3))
            self.loose.append((size, sum(len(f.verts) - 2 for f in tmp.faces), label, color, material, mesh))
        else:
            self.join(label, color, material, mesh)
        tmp.free()

    def both(self, draw):
        """draw(s) uma vez para cada lado: desenha sempre o da direita (x > 0) e o da esquerda sai espelhado."""
        for s in (1, -1):
            self.flip = s < 0
            draw(s)
        self.flip = False


def wall(level, sharp=61.0, heavy=True):
    m = Obra(f"Muralha{level}", limit=WALL_DRAWN, view=VIEW, sharp=math.radians(sharp))
    m.heavy = heavy
    for label in ("Fundo", "P2_Capa", "P2_Vidro", "P2_Lampada", "P3_Friso", "P4_Emblema"):
        m.separate(label)
    return m


# onde: uma matriz com a origem num ponto da linha, X ao longo do muro e Z para fora da face
def front(t, y=0.0, out=0.0, rot=(0, 0, 0)):
    return lp.place((t, y, FRONT + out), rot)


def side(t, y=0.0, out=0.0, rot=(0, 0, 0)):
    return lp.place((SIDE + out, y, t), (0, 90, 0)) @ lp.place(rot=rot)


def back(t, y=0.0, out=0.0, rot=(0, 0, 0)):
    return lp.place((t, y, BACK - out), (0, 180, 0)) @ lp.place(rot=rot)


def inside(line, t, y=0.0, out=0.0, rot=(0, 0, 0)):
    """A face de dentro da linha (olha para o quintal)."""
    return line(t, y) @ lp.place((0, 0, -out), (0, 180, 0)) @ lp.place(rot=rot)


# ---------------------------------------------------------------------------
# formas enxutas: sem o fundo que fica no chão e sem as pontas enterradas
# ---------------------------------------------------------------------------

def shape_run(bm, prof, length, ends=(False, False)):
    """O perfil prof [(para fora, y), ...] (do pé de fora, por cima, até o pé de dentro) corrido em X. ends: fecha as pontas."""
    rows = [[bm.verts.new((x, y, o)) for o, y in prof] for x in (-length / 2, length / 2)]
    for k in range(len(prof) - 1):
        (o0, y0), (o1, y1) = prof[k], prof[k + 1]
        f = bm.faces.new((rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]))
        f.normal_update()
        if f.normal.dot(Vector((0, o0 - o1, y1 - y0))) < 0:
            f.normal_flip()
    for x, row, on in ((-1, rows[0], ends[0]), (1, rows[1], ends[1])):
        if on:
            f = bm.faces.new(row)
            f.normal_update()
            if f.normal.x * x < 0:
                f.normal_flip()


def shape_rings(bm, rings, top=True, bottom=False):
    """Anéis de pontos (de baixo para cima, no sentido anti-horário visto de cima) ligados; um anel de um ponto só é a ponta. Sem o fundo, a não
    ser com bottom."""
    rows = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a, b in zip(rows, rows[1:]):
        n = max(len(a), len(b))
        for k in range(n):
            j = (k + 1) % n
            if len(b) == 1:
                bm.faces.new((a[k], a[j], b[0]))
            elif len(a) == 1:
                bm.faces.new((a[0], b[j], b[k]))
            else:
                bm.faces.new((a[k], a[j], b[j], b[k]))
    if top and len(rows[-1]) > 2:
        bm.faces.new(rows[-1])
    if bottom:
        bm.faces.new(list(reversed(rows[0])))


def circle(r, y, seg, turn=0.0, sx=1.0, sz=1.0, x=0.0, z=0.0):
    """Um anel redondo na altura y (r = 0: um ponto)."""
    if r <= 1e-6:
        return [(x, y, z)]
    return [(x + sx * r * math.cos(turn + 2 * math.pi * k / seg), y, z - sz * r * math.sin(turn + 2 * math.pi * k / seg)) for k in range(seg)]


def shape_turn(bm, prof, seg=8, turn=0.0, sx=1.0, sz=1.0, top=True, bottom=False):
    """Torno sem o fundo: prof [(raio, y), ...] de baixo para cima."""
    shape_rings(bm, [circle(r, y, seg, turn, sx, sz) for r, y in prof], top, bottom)


def shape_block(bm, w, d, prof, ch=0.0, top=True, bottom=False):
    """Pilar de planta w x d com os cantos cortados em ch: prof [(quanto cada lado passa da planta, y), ...] de baixo para cima."""
    rings = []
    for grow, y in prof:
        a, b = w / 2 + grow, d / 2 + grow
        if min(a, b) <= 1e-6:
            rings.append([(0, y, 0)])
            continue
        c = min(ch, 0.8 * min(a, b))
        if c > 0:
            pts = [(a, b - c), (a - c, b), (c - a, b), (-a, b - c), (-a, c - b), (c - a, -b), (a - c, -b), (a, c - b)]
        else:
            pts = [(a, b), (-a, b), (-a, -b), (a, -b)]
        rings.append([(x, y, z) for x, z in reversed(pts)])
    shape_rings(bm, rings, top, bottom)


def shape_stone(bm, w, h, d, bev, wobble=0.0, seed=0, walls=False):
    """Uma pedra almofadada presa na face (sem as costas), olhando +Z: a beirada em z = 0 e a face, menor, em z = d."""
    rng = random.Random(seed)
    j = lambda: rng.uniform(-wobble, wobble)  # noqa: E731
    base = [(-w / 2 + j(), -h / 2 + j()), (w / 2 + j(), -h / 2 + j()), (w / 2 + j(), h / 2 + j()), (-w / 2 + j(), h / 2 + j())]
    rows = [[bm.verts.new((x, y, 0)) for x, y in base]]
    if walls:
        rows.append([bm.verts.new((x, y, d * 0.55)) for x, y in base])
    rows.append([bm.verts.new((x - math.copysign(bev, x), y - math.copysign(bev, y), d)) for x, y in base])
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rows[-1])


def shape_tubes(bm, length, r, seg=6, r2=None, turn=0.0):
    """Barra redonda em pé, do pé (y = 0) até length, sem as pontas."""
    shape_rings(bm, [circle(r, 0, seg, turn), circle(r if r2 is None else r2, length, seg, turn)], top=False)


def shape_hoop(bm, R, r, depth, seg=16, turn=0.0, arc=None):
    """Aro chato no plano XY (o furo olha +Z): de r a R de raio e depth de fundo, com as quatro faces."""
    n = seg
    ring = lambda q, z: [bm.verts.new((q * math.cos(turn + 2 * math.pi * k / n), q * math.sin(turn + 2 * math.pi * k / n), z)) for k in range(n)]  # noqa: E731
    a, b, e, f = ring(R, depth / 2), ring(r, depth / 2), ring(r, -depth / 2), ring(R, -depth / 2)
    for p, q in ((a, b), (b, e), (e, f), (f, a)):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((p[k], p[j], q[j], q[k]))


def shape_disc(bm, prof, seg=12, turn=0.0, sx=1.0, sy=1.0):
    """Disco no plano XY olhando +Z: prof [(raio, z), ...] da beirada de trás até o meio da frente. Sem as costas."""
    rows = []
    for r, z in prof:
        rows.append([bm.verts.new((sx * r * math.cos(turn + 2 * math.pi * k / seg), sy * r * math.sin(turn + 2 * math.pi * k / seg), z)) for k in range(seg)]
                    if r > 1e-6 else [bm.verts.new((0, 0, z))])
    for a, b in zip(rows, rows[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], a[j], b[0]) if len(b) == 1 else (a[k], a[j], b[j], b[k]))
    if len(rows[-1]) > 1:
        bm.faces.new(rows[-1])


def shape_plank(bm, w, h, d, tip=0.25, lean=0.0, cut=None):
    """Tábua em pé (sem o fundo), de cabeça redonda; lean = quanto a cabeça sai do prumo; cut = os y da ponta quebrada, da esquerda para a direita."""
    a = w / 2
    if cut:
        n = len(cut)
        tops = [(a - 2 * a * k / (n - 1) + lean, h + cut[n - 1 - k]) for k in range(n)]
    else:
        tops = [(a + lean, h - tip), (a * 0.55 + lean, h), (-a * 0.55 + lean, h), (-a + lean, h - tip)]
    pts = [(a, 0.0)] + tops + [(-a, 0.0)]
    rows = [[bm.verts.new((x, y, z)) for x, y in pts] for z in (d / 2, -d / 2)]
    for k in range(len(pts) - 1):
        bm.faces.new((rows[1][k], rows[1][k + 1], rows[0][k + 1], rows[0][k]))
    bm.faces.new(rows[0])
    bm.faces.new(list(reversed(rows[1])))


def aim(a, b, up=(0, 0, 1)):
    """A matriz que leva o eixo Y (do pé em 0 ao comprimento) de a até b, com o Z o mais perto possível de `up`, e o comprimento."""
    a, b = Vector(a), Vector(b)
    y = b - a
    size = y.length
    y.normalize()
    ref = Vector(up)
    if abs(ref.dot(y)) > 0.95:
        ref = Vector((1, 0, 0))
    x = y.cross(ref).normalized()
    z = x.cross(y)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = a
    return m, size


def rod(m, label, color, a, b, r, seg=6, r2=None, material="Metal", turn=0.0):
    """Barra redonda de a até b, sem as pontas."""
    at, size = aim(a, b)
    m.add(label, color, shape_tubes, at, material, raw=True, length=size, r=r, seg=seg, r2=r2, turn=turn)


def flat(m, label, color, a, b, w, d, material="Metal"):
    """Barra chata de a até b (w no plano do muro, d de fundo), sem as pontas."""
    at, size = aim(a, b)
    m.add(label, color, shape_block, at, material, raw=True, w=w, d=d, prof=[(0, 0), (0, size)], top=False)


def beam(m, label, color, a, b, w, d, material=""):
    """Tábua fechada de a até b."""
    at, size = aim(a, b)
    m.add(label, color, lp.shape_box, at @ lp.place((0, size / 2, 0)), material, size=(w, size, d))


def run(m, label, color, line, a, b, prof, ends=(False, False), material=""):
    """O perfil corrido na linha, de a até b."""
    m.add(label, color, shape_run, line((a + b) / 2), material, raw=True, prof=prof, length=abs(b - a), ends=ends)


def turn(m, label, color, at, prof, seg=8, material="", **kw):
    m.add(label, color, shape_turn, lp.place(at) if isinstance(at, tuple) else at, material, raw=True, prof=prof, seg=seg, **kw)


def block(m, label, color, at, w, d, prof, ch=0.0, material="", **kw):
    m.add(label, color, shape_block, lp.place(at) if isinstance(at, tuple) else at, material, raw=True, w=w, d=d, prof=prof, ch=ch, **kw)


def curve(m, label, color, points, r, seg=4, material="Metal", **kw):
    m.sweep(label, color, points, r, segments=seg, caps=False, material=material, **kw)


def bulb(m, level, x, y, z, k=1.0, down=False):
    """A lâmpada de rosca no meio do vidro; (x, y, z) = o meio dela, que vai para LAMPS."""
    s = -k if down else k
    rows = [circle(r * k, h * s, 5) for r, h in ((0.11, -0.34), (0.25, 0.04), (0.19, 0.27), (0.0, 0.34))]
    m.add("P2_Lampada", WARM, shape_rings, lp.place((x, y, z)), rings=rows[::-1] if down else rows, bottom=not down, top=down, raw=True)
    LAMPS[level] = (round(x, 2), round(y, 2), round(z, 2))


def spots(n, a, b):
    """n pontos de a até b, com as pontas."""
    return [a + (b - a) * k / (n - 1) for k in range(n)]


# ---------------------------------------------------------------------------
# 1 madeira: a cerca que o dono pregou sozinho
# ---------------------------------------------------------------------------

def log(m, label, color, at, r, h, lean=(0, 0), cut=0.12, seg=6, tip=None):
    """Mourão redondo, cortado torto em cima (ou com a cabeça lascada, com tip)."""
    low, high = circle(r * 1.08, -0.25, seg), [(x + lean[0], y + cut * x / r, z + lean[1]) for x, y, z in circle(r * 0.94, h, seg)]
    rings = [low, high]
    if tip:
        rings.append([(lean[0], h + tip, lean[1])])
    m.add(label, color, shape_rings, at, raw=True, rings=rings)


def lantern_frame(m, label, color, x, y, z, r, h, seg=6, k=1.0, material="Metal"):
    """O lampião de mão: a tampa em sino, o prato e o anel de cima, em volta do vidro (o meio em y)."""
    turn(m, label, color, (x, y - h / 2 - 0.16 * k, z), [(r * 0.8, 0), (r * 1.15, 0.05 * k), (r * 1.15, 0.16 * k)], seg, material)
    turn(m, label, color, (x, y + h / 2 - 0.03, z), [(r * 1.2, 0), (r * 1.2, 0.07 * k), (r * 0.5, 0.3 * k), (r * 0.36, 0.46 * k)], seg, material)


def glass(m, x, y, z, r, h, seg=6, belly=1.12):
    m.add("P2_Vidro", GLASS, shape_turn, lp.place((x, y - h / 2, z)), raw=True, prof=[(r * 0.86, 0), (r * belly, h * 0.42), (r * 0.86, h)], seg=seg, top=False)


def muralha1():
    _, H, body, light, dark = ores()[0]
    m = wall(1)
    posts = (10.7, 16.9, 23.1, 29.3)
    rng = random.Random(11)

    def draw(s):
        r = random.Random(40 + s)
        # os mourões: os do portão são mais altos (o lampião pendura neles)
        log(m, "Mourao", dark, lp.place((4.72, 0, FRONT)), 0.44, 5.7 if s > 0 else 5.6, (0.06 * s, 0), 0.08, seg=7)
        for k, x in enumerate(posts):
            log(m, "Mourao", dark, lp.place((x, 0, FRONT)), 0.36, H + 0.2 + r.uniform(-0.12, 0.3), (r.uniform(-0.16, 0.16), 0), 0.12)
        # as duas ripas de cada vão, cada uma pregada de um jeito
        xs = (4.7,) + posts
        for a, b in zip(xs, xs[1:]):
            for y in (1.05, 2.75):
                beam(m, "Mourao", dark, (a - 0.1, y + r.uniform(-0.2, 0.2), FRONT - 0.12), (b + 0.1, y + r.uniform(-0.2, 0.2), FRONT - 0.12), 0.34, 0.2)
        # as tábuas: larguras e alturas diferentes, um buraco aqui e ali, uma quebrada e uma pendurada num prego só
        x, k = 5.75, 0
        holes = (3, 9, 14) if s > 0 else (5, 11, 15)
        while x < 28.7:
            w = r.uniform(0.86, 1.12)
            if min(abs(x - p) for p in posts) > 0.2:
                h = H - 0.15 + r.uniform(-0.55, 0.35)
                tilt = r.uniform(-3.5, 3.5)
                at = lp.place((x, 0.06, FRONT + 0.1 + 0.03 * (k % 2)), (0, 0, tilt))
                if k in holes:
                    # o passo 2 tapa o buraco com tábua nova, reta e clara
                    m.add("P2_Capa", light, shape_plank, lp.place((x, 0.06, FRONT + 0.12)), raw=True, w=1.0, h=H + 0.15, d=0.24, tip=0.34)
                    if k == holes[1]:  # a quebrada, que ficou só o toco
                        m.add("Tabua", body, shape_plank, lp.place((x, 0.06, FRONT + 0.08), (0, 0, 2)), raw=True, w=0.8, h=1.7, d=0.16, cut=(0.0, 0.45, 0.1, 0.6, 0.2))
                elif k == holes[2] - 2:  # a que soltou: pendurada, atravessada na frente das outras
                    beam(m, "Tabua", body, (x - 1.5, 0.35, FRONT + 0.36), (x + 0.75, 3.2, FRONT + 0.3), 0.9, 0.2)
                else:
                    m.add("Tabua", body, shape_plank, at, raw=True, w=w, h=h, d=0.22, tip=r.uniform(0.18, 0.4), lean=r.uniform(-0.1, 0.1))
            x += w + r.uniform(0.2, 0.36)
            k += 1
        # os lados e o fundo: tábua deitada, comprida, de mourão em mourão
        zs = spots(6, 33.6, -34.2)
        for z in zs[1:]:
            log(m, "Mourao", dark, lp.place((SIDE, 0, z)), 0.34, H - 0.1 + r.uniform(-0.2, 0.25), (0, r.uniform(-0.15, 0.15)), 0.12, seg=5)
        for a, b in zip(zs, zs[1:]):
            for y, w in ((0.72, 0.95), (1.98, 1.05), (3.2, 0.85)):
                beam(m, "Tabua", body, (SIDE - 0.3 + r.uniform(-0.05, 0.05), y + r.uniform(-0.14, 0.14), a + 0.2),
                     (SIDE - 0.3 + r.uniform(-0.05, 0.05), y + r.uniform(-0.14, 0.14), b - 0.2), w, 0.18)
        log(m, "Mourao", dark, lp.place((16.0, 0, BACK)), 0.34, H, (0.1, 0), 0.12, seg=5)
        for y, w in ((0.72, 0.95), (1.98, 1.05), (3.2, 0.85)):
            beam(m, "Tabua", body, (29.4, y + r.uniform(-0.14, 0.14), BACK + 0.3), (15.6, y + r.uniform(-0.14, 0.14), BACK + 0.3), w, 0.18)
            beam(m, "Fundo", body, (15.4, y + r.uniform(-0.14, 0.14), BACK + 0.3), (0.0, y + r.uniform(-0.14, 0.14), BACK + 0.3), w, 0.18)
        # passo 2: a bola de madeira em cada mourão da frente e o lampião pendurado no gancho do mourão do portão
        for x in posts:
            turn(m, "P2_Capa", light, (x, H + 0.02, FRONT), [(0.5, 0), (0.5, 0.22), (0.32, 0.36), (0.46, 0.66), (0.28, 1.0)], 7)
        turn(m, "P2_Capa", light, (4.75, 5.6, FRONT), [(0.6, 0), (0.6, 0.28), (0.42, 0.4)], 7)
        hx, hy, hz = 6.5, 4.35, FRONT + 0.42
        curve(m, "P2_Capa", mix(INK, dark, 0.25), [(4.9, 4.5, hz - 0.2), (5.6, 5.4, hz), (6.15, 5.68, hz), (6.5, 5.5, hz), (hx, 5.1, hz)], 0.09, 5)
        lantern_frame(m, "P2_Capa", mix(INK, dark, 0.25), hx, hy, hz, 0.4, 0.72)
        glass(m, hx, hy, hz, 0.4, 0.74)
        bulb(m, 1, hx, hy, hz, 0.75)
        # passo 3: a ripa de cima, redonda, as floreiras e a bolota de cada lado do portão
        for a, b in zip((5.2,) + posts, posts):
            run(m, "P3_Friso", light, front, a + 0.3, b - 0.3, [(0.42, 3.3), (0.42, 3.52), (0.3, 3.62), (0.2, 3.62)])
        for x in (13.8,):
            box = lp.rounded_outline([(-1.55, 0), (1.55, 0), (1.8, 0.8), (-1.8, 0.8)], 0.12, steps=1)
            m.prism("P3_Friso", dark, box, 0.6, pos=(x, 1.55, FRONT + 0.55), plane="XY")
            for q, (dx, k) in enumerate(((-1.15, 0.5), (0.0, 0.62), (1.15, 0.5))):
                m.blob("P3_Friso", (86, 146, 66), k, pos=(x + dx, 2.45, FRONT + 0.54), scale=(1.15, 0.8, 0.62), subdivisions=1)
                turn(m, "P3_Friso", (236, 96, 86), lp.place((x + dx + 0.12, 2.6 + 0.12 * q, FRONT + 0.86), (90, 0, 0)), [(0.24, 0), (0.2, 0.12), (0, 0.16)], 5)
        # a bolota: o copinho escuro e a noz de ponta para cima
        turn(m, "P3_Friso", dark, (4.76, 5.96, FRONT), [(0.3, 0), (0.55, 0.12), (0.6, 0.34), (0.5, 0.42)], 7)
        turn(m, "P3_Friso", light, (4.76, 6.36, FRONT), [(0.47, 0), (0.46, 0.22), (0.3, 0.44), (0.08, 0.54), (0, 0.64)], 7)
    m.both(draw)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# 2 pedra: o claustro
# ---------------------------------------------------------------------------

def shape_arcade(bm, spans, spring, top, depth, steps=5, point=0.0):
    """A parede de arcos: spans = [(x0, x1), ...] os vãos, na ordem; spring = onde o arco nasce; point = quanto o alto do arco sobe a mais (ogiva)."""
    first, last = spans[0][0], spans[-1][1]
    pts = [(first - 0.3, top), (first - 0.3, spring)]
    for x0, x1 in spans:
        r, c = (x1 - x0) / 2, (x0 + x1) / 2
        for k in range(steps + 1):
            a = math.pi * (1 - k / steps)
            pts.append((c + r * math.cos(a), spring + r * math.sin(a) + point * (1 - abs(1 - 2 * k / steps)) ** 2))
    pts += [(last + 0.3, spring), (last + 0.3, top)]
    lp.shape_prism(bm, pts, depth, "XY")


def stones(m, colors, at, a, b, y0, y1, count, seed, d=0.2, wobble=0.08, bev=0.16, label="Pedra"):
    """Uma fiada de pedras de larguras diferentes, de a até b, encostada na face que at(t, y) dá."""
    rng = random.Random(seed)
    cuts = [rng.uniform(0.7, 1.35) for _ in range(count)]
    k, x = (b - a) / sum(cuts), a
    for n, w in enumerate(cuts):
        w *= k
        m.add(label, colors[(n * 2 + seed) % len(colors)], shape_stone, at(x + w / 2, (y0 + y1) / 2), raw=True, w=w - 0.1, h=y1 - y0 - 0.08, d=d * rng.uniform(0.75, 1.2), bev=bev,
              wobble=wobble, seed=seed * 31 + n)
        x += w


def pillar_courses(heights, inset=0.13, groove=0.1):
    """O perfil de um pilar de blocos empilhados: heights = a altura de cada bloco."""
    prof, y = [], 0.0
    for k, h in enumerate(heights):
        g = -0.07 if k % 2 else 0.0
        prof += [(g - (inset if k else 0), y), (g, y + groove), (g, y + h - groove), (g - inset, y + h)]
        y += h
    return prof


def muralha2():
    _, H, body, light, dark = ores()[1]
    m = wall(2)
    iron = mix(dark, INK, 0.45)
    gate, mid, end = 5.45, 17.4, 29.2
    bays = ((6.6, 16.55), (18.25, 28.35))

    def draw(s):
        # a mureta: o miolo, o peitoril claro e as pedras brutas na frente
        for n, (a, b) in enumerate(bays):
            run(m, "Muro", body, front, a - 0.2, b + 0.2, [(0.42, 0), (0.42, 2.1), (-0.5, 2.1), (-0.5, 0)])
            run(m, "Claro", light, front, a - 0.25, b + 0.25, [(0.42, 2.0), (0.74, 2.1), (0.74, 2.36), (0.6, 2.5), (-0.6, 2.5), (-0.74, 2.36), (-0.74, 2.1), (-0.5, 2.0)])
            stones(m, (dark, body), lambda t, y: front(t, y, 0.42), a, b, 0.0, 1.12, 3, 3 + n + 5 * s, d=0.3)
            stones(m, (body, dark, body), lambda t, y: front(t, y, 0.42), a, b, 1.12, 2.04, 3, 9 + n + 5 * s, d=0.26)
            # os três arcos, com a coluna entre eles e uma barra de ferro em cada
            w = (b - a) / 3
            spans = [(a + w * k + (0.3 if k else 0.0), a + w * (k + 1) - (0.3 if k < 2 else 0.0)) for k in range(3)]
            m.add("Muro", body, shape_arcade, front((0), 0), spans=spans, spring=6.0, top=H - 0.75, depth=0.76, steps=6)
            for k in (1, 2):
                turn(m, "Claro", light, (a + w * k, 2.45, FRONT), [(0.46, 0), (0.27, 0.36), (0.24, 3.05), (0.46, 3.58)], 6)
            for x0, x1 in spans:
                x = (x0 + x1) / 2
                for dx in (-0.5, 0.5):
                    rod(m, "Escuro", iron, (x + dx, 2.4, FRONT), (x + dx, 7.5, FRONT), 0.11, 4)
            run(m, "Claro", light, front, a - 0.25, b + 0.25, [(0.38, H - 0.95), (0.62, H - 0.7), (0.72, H - 0.45), (0.72, H - 0.12), (0.56, H), (-0.56, H), (-0.72, H - 0.12), (-0.72, H - 0.45),
                                                            (-0.38, H - 0.95)])
        rod(m, "Escuro", iron, (gate, 5.2, FRONT), (end, 5.2, FRONT), 0.1, 4)
        # os pilares: blocos empilhados
        block(m, "Muro", body, (gate, 0, 34.0), 2.24, 1.98, pillar_courses((3.4, 2.7, 3.2)), 0.34)
        block(m, "Muro", body, (mid, 0, 34.0), 1.7, 1.8, pillar_courses((2.7, 3.4, 3.2)))
        for y0, y1, tone in ((0, 2.5, dark), (2.5, 7.0, body), (7.0, 9.3, dark)):  # (o canto embrulha a caixa do muro do lado: sem sulco)
            block(m, "Escuro", tone, (end, 0, 34.2), 1.7, 1.7, [(0, y0), (0, y1)], top=y1 > 9)
        # os lados e o fundo: a parede lisa com o rodapé, o capeado redondo e os pilares
        solid_wall(m, H, ("Muro", body, ""), ("Claro", light, ""), ("Escuro", dark, ""), ("Escuro", dark, ""),
                   [(OUT, H - 0.35), (OUT, H + 0.16), (0.32, H + 0.4), (-0.42, H + 0.4), (-0.74, H + 0.16), (-0.74, H - 0.2), (-0.52, H - 0.35)],
                   top=[(0, H - 0.35), (-0.08, H + 0.5)], spans=4)
        # passo 2: a tampa dos pilares e a lanterna de pedra em cima dos do portão, com o telhadinho de beiral virado
        slab = [(-0.16, 0), (0.18, 0.12), (0.12, 0.4)]
        block(m, "P2_Capa", light, (mid, 9.28, 34.0), 1.7, 1.7, slab)
        block(m, "P2_Capa", light, (29.06, 9.28, 34.18), 1.6, 1.34, slab)
        block(m, "P2_Capa", light, (gate, 9.28, 33.98), 2.24, 1.76, slab, 0.3)
        for u in (-1, 1):
            for v in (-1, 1):
                block(m, "P2_Capa", light, (gate + 0.62 * u, 9.66, 33.98 + 0.52 * v), 0.26, 0.26, [(0, 0), (0, 1.15)], top=False)
        block(m, "P2_Capa", light, (gate, 10.72, 33.98), 1.9, 1.72, [(-0.2, 0), (0.2, 0.0), (0.16, 0.16), (-0.42, 0.62), (-0.66, 0.98)], 0.0, bottom=True)
        turn(m, "P2_Capa", light, (gate, 11.62, 33.98), [(0.2, 0), (0.34, 0.2), (0, 0.38)], 6)
        m.add("P2_Vidro", GLASS, shape_block, lp.place((gate, 9.68, 33.98)), raw=True, w=1.12, d=0.92, prof=[(0, 0), (0, 1.06)], top=False)
        bulb(m, 2, gate, 10.18, 33.98)
        # passo 3: as ameias e as pedras empilhadas (o dono jura que é arte) nos pilares sem lanterna
        for a, b in bays:
            for x in spots(3, a + 1.6, b - 1.6):
                block(m, "P3_Friso", body, (x, H - 0.03, FRONT), 1.3, 1.0, [(0, 0), (0, 0.7), (-0.16, 0.86)])
        y = 9.66
        for r, h, dx, tone in ((0.84, 0.86, 0.0, dark), (0.6, 0.72, 0.13, light), (0.4, 0.56, -0.1, body)):
            m.add("P3_Friso", tone, shape_turn, lp.place((mid + dx * s, y, 34.0), (4 * s, 70 * h, 5)), raw=True, prof=[(r * 0.62, 0), (r, h * 0.42), (r * 0.7, h * 0.88), (0, h)], seg=6)
            y += h * 0.93
    m.both(draw)
    m.pivot()
    return m


OUT = 0.55  # a face de fora dos lados e do fundo: 0,05 além da caixa do PlotBuilder, na beira do terreno. Nada passa dela, e nada fica no mesmo lugar


def solid_wall(m, H, wall, cap, foot, post, cap_prof, foot_y=1.0, spans=5, width=1.5, inner=0.52, foot_in=0.68, post_in=1.1, top=None, ch=0.0, panel=None, one=False):
    """Os lados e o fundo fechados. wall, cap, foot e post = (rótulo, cor, material). Em cada vão: o rodapé e a parede (por fora no mesmo plano, sem
    se sobrepor); por cima, o capeado cap_prof de ponta a ponta (começa em (OUT, y) e acaba em (-inner, y)); os pilares, e top = o perfil do que
    passa do capeado neles. one: o Fundo_ numa cor só. panel(line, a, b) desenha o relevo de dentro. O meio do fundo vai nas peças Fundo_."""
    hem = cap_prof[0][1]
    half = width / 2
    zs = spots(spans + 1, 34.2, -34.2)
    lines = [(side, zs[k + 1] + (0.85 if k == spans - 1 else half), zs[k] - (0.85 if k == 0 else half)) for k in range(spans)] + [(back, CUT + 0.05 + width, SIDE - post_in)]

    def faces(line, a, b, tag=None):
        for (label, color, mat), prof in ((foot, [(OUT, 0), (OUT, foot_y)]), (wall, [(OUT, foot_y), (OUT, hem)]), (wall, [(-inner, hem), (-inner, foot_y)]),
                                          (foot, [(-inner, foot_y + 0.12), (-foot_in, foot_y), (-foot_in, 0)])):
            if tag:
                color, mat = wall[1:]
            run(m, tag or label, color, line, a, b, prof, material=mat)

    for line, a, b in lines:
        faces(line, a, b)
        if panel:
            panel(line, a, b)
    run(m, cap[0], cap[1], side, -34.5 - OUT, 33.36, cap_prof, (False, True), material=cap[2])
    run(m, cap[0], cap[1], back, CUT, 28.9, cap_prof, (False, True), material=cap[2])
    d = OUT + post_in
    for at, w, turned in [((SIDE + OUT - d / 2, 0, z), 1.7 if z < -34 else width, False) for z in zs[1:]] + [((CUT + 0.05 + half, 0, BACK - OUT + d / 2), width, True)]:
        x, _, z = at
        a, b = (w, d) if turned else (d, w)
        block(m, *post[:2], at, a, b, [(0, 0), (0, hem + (0.02 if top else cap_prof[-2][1] - hem - 0.02))], 0.0, post[2], top=not top)
        if top:  # (um tico para dentro: o capeado passa na frente dele)
            block(m, *post[:2], (x - (0 if turned else 0.02), 0, z + (0.02 if turned or z < -34 else 0)), a - (0 if turned else 0.04), b - (0.04 if turned or z < -34 else 0), top, ch, post[2])
    # (o Fundo_ é a metade de cada lado: o espelho completa)
    faces(back, 0, CUT + 0.05, "Fundo")
    run(m, "Fundo", (wall if one else cap)[1], back, 0, CUT, cap_prof, material=(wall if one else cap)[2])


def corner(m, post, foot, top, foot_y=1.0):
    """O pilar do canto da frente: embrulha a ponta da caixa do lado (por isso é reto), com o pé da cor do rodapé."""
    at = (29.2, 0, 34.2)
    block(m, *foot[:2], at, 1.7, 1.7, [(0, 0), (0, foot_y)], 0.0, foot[2], top=False)
    block(m, *post[:2], at, 1.7, 1.7, [(0, foot_y)] + top, 0.0, post[2])


# ---------------------------------------------------------------------------
# 3 ferro: a caldeira
# ---------------------------------------------------------------------------

def shape_gear(bm, R, r, teeth, depth, tooth=0.42, chamfer=0.0):
    """Roda dentada no plano XY: o aro de r a R e os dentes, que afinam para a ponta."""
    n = teeth * 2
    step = 2 * math.pi / n
    pts = []
    for k in range(teeth):
        a = 2 * k * step
        pts += [(R, a - 0.62 * step), (R + tooth, a - 0.36 * step), (R + tooth, a + 0.36 * step), (R, a + 0.62 * step)]
    outer = [[bm.verts.new((q * math.cos(a), q * math.sin(a), z)) for q, a in pts] for z in (depth / 2, -depth / 2)]
    if r <= 0:
        for k in range(len(pts)):
            j = (k + 1) % len(pts)
            bm.faces.new((outer[1][k], outer[1][j], outer[0][j], outer[0][k]))
        bm.faces.new(outer[0])
        bm.faces.new(list(reversed(outer[1])))
        return
    hole = [[bm.verts.new((r * math.cos(2 * k * step), r * math.sin(2 * k * step), z)) for k in range(teeth)] for z in (depth / 2, -depth / 2)]
    N = len(pts)
    for k in range(N):
        bm.faces.new((outer[1][k], outer[1][(k + 1) % N], outer[0][(k + 1) % N], outer[0][k]))
    for k in range(teeth):
        j = (k + 1) % teeth
        bm.faces.new((hole[0][k], hole[0][j], hole[1][j], hole[1][k]))
        i, w = 4 * k, 4 * j
        bm.faces.new((hole[0][k], outer[0][i], outer[0][i + 1], outer[0][i + 2], outer[0][i + 3]))
        bm.faces.new((hole[0][k], outer[0][i + 3], outer[0][w], hole[0][j]))
        bm.faces.new((hole[1][k], outer[1][i + 3], outer[1][i + 2], outer[1][i + 1], outer[1][i]))
        bm.faces.new((hole[1][k], hole[1][j], outer[1][w], outer[1][i + 3]))


def gear(m, label, color, at, R, r, teeth, depth, spokes=0, hub=0.0, tooth=0.42, hub_color=None, material="Metal", hub_label=None):
    m.add(label, color, shape_gear, at, material, raw=True, R=R, r=r, teeth=teeth, depth=depth, tooth=tooth)
    for k in range(spokes):  # os raios, um tico mais grossos perto do cubo
        m.add(label, color, shape_block, at @ lp.place(rot=(0, 0, 360 * k / spokes + 22.5)), material, raw=True, w=0.36, d=depth * 0.6, prof=[(0.06, 0), (-0.02, r + 0.05)], top=False)
    if hub:
        for back_side in (0, 180):
            m.add(hub_label or label, hub_color or color, shape_disc, at @ lp.place(rot=(0, back_side, 0)), material, raw=True,
                  prof=[(hub, 0), (hub, depth * 0.5), (0, depth * 0.95)], seg=8)


def boiler(m, label, color, at, r, H, rings, seg=8, material="Metal"):
    """Pilar redondo de caldeira: o tubo, com uma flange em cada altura de rings."""
    prof = [(r + 0.2, 0), (r + 0.17, 0.5), (r, 0.75)] if r > 0.8 else [(r + 0.2, 0), (r, 0.7)]
    for y in rings:
        prof += [(r, y - 0.2), (r + 0.17, y), (r, y + 0.2)]
    turn(m, label, color, at, prof + [(r, H)], seg, material)


def muralha3():
    _, H, body, copper, dark = ores()[2]
    m = wall(3)
    GZ = FRONT - 0.14  # (o pilar redondo do portão, mais para dentro: a base dele não passa do terreno)
    gate, mids, end = 5.22, (13.0, 20.9), 29.2
    bays = ((6.3, 12.3), (13.7, 20.2), (21.6, 28.35))

    def draw(s):
        # a mureta de chapa com a aba em cima, e as travessas, de ponta a ponta
        run(m, "Chapa", body, front, gate, end, [(0.45, 0), (0.45, 2.0), (0.62, 2.1), (0.62, 2.35), (-0.62, 2.35), (-0.62, 2.1), (-0.45, 2.0), (-0.45, 0)], material="Metal")
        for y, r, seg in ((2.75, 0.15, 4), (H - 1.5, 0.15, 4), (H - 0.2, 0.24, 6)):
            rod(m, "Escuro", dark, (gate, y, FRONT), (end, y, FRONT), r, seg)
        for n, (a, b) in enumerate(bays):
            c = (a + b) / 2
            m.add("Escuro", dark, shape_stone, front(c, 1.05, 0.45), "Metal", raw=True, w=b - a - 0.7, h=1.3, d=0.14, bev=0.16)
            if n == 1:  # a engrenagem grande e a pequena, que encaixa nela
                gear(m, "Escuro", dark, front(c - 0.55, 5.32), 2.05, 1.45, 8, 0.42, 4, 0.6, hub_color=copper, hub_label="Cobre")
                gear(m, "Cobre", copper, front(c + 2.16, 6.9, 0.0, (0, 0, 8)), 0.72, 0.0, 6, 0.36, tooth=0.38)
                for x, y0, y1 in ((c - 2.78, 2.7, H - 1.5), (c - 0.55, 7.7, H - 1.5), (c + 2.16, 2.7, 6.1), (c + 2.16, 7.9, H - 1.5)):
                    rod(m, "Escuro", dark, (x, y0, FRONT), (x, y1, FRONT), 0.14, 4)
            else:
                for x in spots(6, a, b)[1:-1]:
                    rod(m, "Escuro", dark, (x, 2.3, FRONT), (x, H - 0.2, FRONT), 0.14, 4)
            for y0, y1, d in ((H - 1.42, H - 0.3, 0.16), (H - 0.3, H - 1.42, 0.22)):  # o X da faixa de cima
                flat(m, "Chapa", body, (a - 0.2, y0, FRONT), (b + 0.2, y1, FRONT), 0.2, d)
        boiler(m, "Chapa", body, (gate, 0, GZ), 0.96, H + 0.45, (8.0,))
        for x in mids:
            boiler(m, "Chapa", body, (x, 0, FRONT), 0.62, H + 0.45, (), 6)
        corner(m, ("Chapa", body, "Metal"), ("Escuro", dark, "Metal"), [(0, H + 0.42)])
        solid_wall(m, H, ("Chapa", body, "Metal"), ("Escuro", dark, "Metal"), ("Escuro", dark, "Metal"), ("Escuro", dark, "Metal"),
                   [(OUT, H - 0.4), (OUT, H + 0.12), (0.3, H + 0.36), (-0.3, H + 0.36), (-0.7, H + 0.12), (-0.52, H - 0.4)], spans=4)
        # passo 2: a tampa de cobre, de panela de pressão, e a luminária de fábrica no braço
        for x, z, r, seg in ((gate, GZ, 0.96, 8), (mids[0], FRONT, 0.64, 6), (mids[1], FRONT, 0.64, 6), (end - 0.02, 34.17, 0.66, 6)):
            y = H + 0.42
            turn(m, "P2_Capa", copper, (x, y, z), [(r + 0.2, 0), (r + 0.2, 0.22), (r * 0.7, 0.62), (0, 0.8)], seg, "Metal", bottom=True)
        lx, ly, lz = 7.75, H - 2.85, FRONT + 0.46
        curve(m, "P2_Capa", INK, [(6.0, ly + 1.05, lz - 0.2), (6.9, ly + 1.5, lz), (7.5, ly + 1.45, lz), (lx, ly + 1.0, lz)], 0.1, 4)
        turn(m, "P2_Capa", copper, (lx, ly + 0.28, lz), [(0.56, 0), (0.5, 0.18), (0.2, 0.52), (0.16, 0.76)], 8, "Metal", bottom=True)
        m.add("P2_Vidro", GLASS, shape_turn, lp.place((lx, ly - 0.5, lz)), raw=True, prof=[(0.2, 0), (0.43, 0.32), (0.36, 0.8)], seg=6, top=False, bottom=True)
        bulb(m, 3, lx, ly - 0.06, lz, 0.85, down=True)
        # passo 3: a lança de cobre em cima de cada barra e as cintas dos pilares do portão
        for a, b in bays:
            for x in spots(6, a, b)[1:-1]:
                turn(m, "P3_Friso", copper, (x, H, FRONT), [(0.12, 0), (0.28, 0.34), (0, 1.1)], 4, "Metal")
        for y in (2.7, 5.4):
            turn(m, "P3_Friso", copper, (gate, y, GZ), [(0.94, -0.36), (1.17, 0), (0.94, 0.36)], 8, "Metal", top=False)
        # passo 4: a roda dentada de pé na tampa dos pilares do portão
        at = lp.place((gate, H + 1.86, GZ))
        gear(m, "P4_Emblema", body, at, 0.72, 0.0, 6, 0.36, tooth=0.3)
        for y in (0, 180):
            m.add("P4_Emblema", copper, shape_disc, at @ lp.place(rot=(0, y, 0)), "Metal", raw=True, prof=[(0.46, 0.17), (0.4, 0.3), (0, 0.36)], seg=8)
    m.both(draw)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# 4 aço: o cofre
# ---------------------------------------------------------------------------

def shape_arrow(bm, w, d, points, ch, slope=0.0):
    """Pilar dobrado: a planta w x d de cantos cortados que passa por points [(x, y), ...]; o alto sai em rampa (slope)."""
    a, b = w / 2, d / 2
    plan = [(a, b - ch), (a - ch, b), (ch - a, b), (-a, b - ch), (-a, ch - b), (ch - a, -b), (a - ch, -b), (a, ch - b)]
    shape_rings(bm, [[(x + dx, y + (slope * x / a if k == len(points) - 1 else 0.0), z) for x, z in reversed(plan)] for k, (dx, y) in enumerate(points)])


def dial(m, label, at, R, ring, face, mark, back=True):
    """O disco do segredo do cofre: o aro, a cara com a rampa, os riscos e o botão."""
    m.add(label, ring, shape_disc, at, "Metal", raw=True, prof=[(R, -0.17), (R, 0.17), (R * 0.8, 0.2), (R * 0.76, 0.1)], seg=12)
    if back:
        m.add(label, ring, shape_disc, at @ lp.place((0, 0, -0.16), (0, 180, 0)), "Metal", raw=True, prof=[(R, 0)], seg=12)
    m.add(label, face, shape_disc, at, "", raw=True, prof=[(R * 0.36, 0.08), (R * 0.32, 0.36)], seg=8)
    for k in range(8):
        a = math.pi / 4 * k + 0.2
        m.add(label, mark or face, shape_block, at @ lp.place((R * 0.6 * math.cos(a), R * 0.6 * math.sin(a), 0.1), (0, 0, math.degrees(a) - 90)) @ lp.place((0, 0, 0), (90, 0, 0)), "", raw=True,
              w=0.09, d=R * 0.2, prof=[(0, 0), (0, 0.05)])


def muralha4():
    _, H, body, light, dark = ores()[3]
    m = wall(4)
    gate, end = 5.16, 29.2
    knee, push = 6.5, 1.75  # a dobra das setas: a que altura fica e quanto ela avança para o portão
    big, low, top = (13.6, 21.6), 2.2, H - 0.3

    arrows = [x for x in [8.3 + 1.63 * k for k in range(14)] if min(abs(x - q) for q in big) > 0.75]

    def draw(s):
        # a mureta de beirada redonda, com o friso fundo no meio
        run(m, "Aco", body, front, gate, end, [(0.6, 0), (0.6, 0.75), (0.46, 0.86), (0.46, 1.2), (0.6, 1.31), (0.6, 1.95), (0.36, 2.3), (-0.36, 2.3), (-0.6, 1.95), (-0.6, 0)], material="Metal")
        run(m, "Escuro", dark, front, gate, end, [(0.475, 0.8), (0.475, 1.26)], material="Metal")
        # as setas, uma atrás da outra, apontando para o portão; as duas travessas; e as setas grandes, que são os pilares
        for y, r in ((knee, 0.13), (top, 0.22)):
            rod(m, "Escuro", dark, (gate, y, FRONT), (end, y, FRONT), r, 6)
        for x in arrows:
            for y in (low, top):
                k = max(0.0, (x - 28.5) / push)  # (as últimas batem no canto)
                flat(m, "Escuro", dark, (x - push, knee - (0.09 if y == low else -0.09), FRONT), (x - push * k, y + (knee - y) * k, FRONT), 0.24, 0.42)
        for x in big:
            m.add("Aco", body, shape_arrow, front(x), "Metal", raw=True, w=1.3, d=1.5, points=[(0.1, 0), (0, low), (-push, knee), (0, H + 0.3)], ch=0.36, slope=-0.3)
        m.add("Aco", body, shape_block, lp.place((gate, 0, FRONT)), "Metal", raw=True, w=2.1, d=1.96, prof=[(0, 0), (0, 1.2), (-0.12, 1.4), (-0.12, H - 0.45), (-0.3, H - 0.2)], ch=0.5)
        corner(m, ("Aco", body, "Metal"), ("Escuro", dark, "Metal"), [(0, H + 0.45)])
        solid_wall(m, H, ("Aco", body, "Metal"), ("Claro", light, ""), ("Escuro", dark, "Metal"), ("Escuro", dark, "Metal"),
                   [(OUT, H - 0.3), (OUT, H + 0.1), (0.28, H + 0.42), (-0.28, H + 0.42), (-0.62, H + 0.1), (-0.52, H - 0.3)], spans=5, width=1.0, post_in=0.95)
        # passo 2: o pescoço de vidro dos pilares do portão, com a tampa em cima, e a ponta clara de cada lâmina
        m.add("P2_Vidro", GLASS, shape_turn, lp.place((gate, H - 0.24, FRONT)), raw=True, prof=[(0.66, 0), (0.66, 1.2)], seg=9, top=False)
        bulb(m, 4, gate, H + 0.36, FRONT, 1.15)
        turn(m, "P2_Capa", light, (gate, H - 0.22, FRONT), [(0.8, 0), (0.8, 0.18), (0.6, 0.26)], 9, bottom=True)
        m.add("P2_Capa", light, shape_block, lp.place((gate, H + 0.9, FRONT)), raw=True, w=2.1, d=1.96, prof=[(-0.2, 0), (0, 0.12), (0, 0.4), (-0.34, 0.62)], ch=0.5, bottom=True)
        for x in big:
            m.add("P2_Capa", light, shape_arrow, front(x), raw=True, w=1.5, d=1.7, points=[(-0.36, H - 0.62), (0.06, H + 0.62)], ch=0.4, slope=-0.36)
        block(m, "P2_Capa", light, (29.06, H + 0.44, 34.14), 1.6, 1.45, [(0.14, 0), (0.14, 0.24), (-0.1, 0.46)], bottom=True)
        # passo 3: a porca sextavada na dobra de cada seta e a cinta dos pilares
        for x in arrows:
            m.add("P3_Friso", light, shape_turn, front(x - push + 0.02, knee, -0.36, (90, 0, 0)), raw=True, prof=[(0.42, 0), (0.42, 0.72)], seg=6, bottom=True)
        for y in (3.4, 7.2):
            block(m, "P3_Friso", light, (gate, y, FRONT), 2.1, 1.96, [(-0.14, 0), (-0.02, 0.1), (-0.02, 0.5), (-0.14, 0.6)], 0.5, top=False)
        # passo 4: o disco do segredo do cofre, de pé na tampa dos pilares do portão
        dial(m, "P4_Emblema", lp.place((gate, H + 2.18, FRONT)), 0.8, dark, light, INK)
    m.both(draw)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# 5 ouro: a pilha de barras
# ---------------------------------------------------------------------------

def ingot(m, label, color, x, y, z, w, d, h, slant=0.14, material=""):
    block(m, label, color, (x, y, z), w, d, [(0, 0), (-slant, h)], material=material, bottom=y > 0)


def shape_star(bm, R, r, h, points=5):
    """Estrela facetada olhando +Z: o meio saltado em h e as pontas na face."""
    pts = [bm.verts.new((q * math.sin(math.pi * k / points), q * math.cos(math.pi * k / points), 0)) for k, q in enumerate([R, r] * points)]
    top = bm.verts.new((0, 0, h))
    for k in range(len(pts)):
        bm.faces.new((pts[(k + 1) % len(pts)], pts[k], top))


def crown(m, label, color, at, r, h, points=5, ball=None):
    """Coroa de pontas viradas para fora, com a bolinha em cada uma."""
    n = points * 2
    low, mid = circle(r, 0, n), circle(r * 1.06, h * 0.34, n)
    top = [(x * (1.32 if k % 2 == 0 else 1.1) / 1.06, h if k % 2 == 0 else h * 0.5, z * (1.32 if k % 2 == 0 else 1.1) / 1.06) for k, (x, _, z) in enumerate(mid)]
    def inner(ring):
        return [(x * 0.86, y, z * 0.86) for x, y, z in ring]
    m.add(label, color, shape_rings, at, "Metal", raw=True, rings=[low, top, inner(mid)], top=True, bottom=True)
    for k in range(points):
        x, y, z = top[2 * k]
        m.add(label, ball or color, shape_turn, at @ lp.place((x, y - 0.06, z)), "", raw=True, prof=[(0, -0.04), (0.17, 0.12), (0, 0.3)], seg=4)


def muralha5():
    _, H, body, light, dark = ores()[4]
    m = wall(5)
    gate, mid, end = 5.2, 17.35, 29.2
    bays = ((6.3, 16.5), (18.2, 28.35))

    def draw(s):
        for n, (a, b) in enumerate(bays):
            c, w = (a + b) / 2, b - a
            # a mureta: duas fiadas de barra de ouro, com a junta desencontrada
            run(m, "Escuro", dark, front, a - 0.3, b + 0.3, [(0.4, 0), (0.4, 2.3), (-0.55, 2.3), (-0.55, 0)])
            for row, count in ((0, 3), (1, 4)):
                step = w / 3
                for k in range(count):
                    x0, x1 = max(a - 0.1, a + step * (k - 0.5 * row)), min(b + 0.1, a + step * (k + 1 - 0.5 * row))
                    m.add("Barra", (body, light)[(k + row + n) % 2], shape_stone, front((x0 + x1) / 2, 0.6 + 1.14 * row, 0.4), raw=True, w=x1 - x0 - 0.07, h=1.08, d=0.34, bev=0.2)
            run(m, "Barra", body, front, a - 0.3, b + 0.3, [(0.4, 2.26), (0.7, 2.34), (0.7, 2.56), (-0.7, 2.56), (-0.7, 2.34), (-0.55, 2.26)])
            # o arco
            def arch(x):
                return 8.6 + 2.6 * math.sqrt(max(0.0, 1 - ((x - c) / (w / 2 + 0.25)) ** 2))
            curve(m, "Barra", body, [(x, arch(x), FRONT) for x in (a - 0.1, a + 0.5, a + 1.7, a + 3.5, b - 3.5, b - 1.7, b - 0.5, b + 0.1)], 0.25, 4, material="")
            # o sol: a moeda grande no meio e um raio para cada lado, até o arco, os pilares e a mureta
            cy = 6.5
            for k in range(14):
                t = math.pi * (k + 0.5) / 7
                far = 1.6
                while far < 7 and abs(far * math.cos(t)) < w / 2 + 0.1 and 2.5 < cy + far * math.sin(t) < arch(c + min(max(far * math.cos(t), -w / 2), w / 2)):
                    far += 0.05
                rod(m, "Barra", body, (c + 1.4 * math.cos(t), cy + 1.4 * math.sin(t), FRONT), (c + far * math.cos(t), cy + far * math.sin(t), FRONT), 0.19, 4, r2=0.11, material="")
            at = front(c, cy)
            m.add("Barra", light, shape_disc, at, raw=True, prof=[(1.66, -0.2), (1.66, 0.2), (1.36, 0.2), (1.3, 0.08)], seg=10)
            m.add("Barra", light, shape_disc, at @ lp.place((0, 0, -0.19), (0, 180, 0)), raw=True, prof=[(1.66, 0)], seg=10)
            m.add("Escuro", dark, shape_star, at @ lp.place((0, 0, 0.07)), raw=True, R=1.1, r=0.5, h=0.32)
        # os pilares: barras empilhadas, uma camada para cada lado
        layers, h = 7, (H + 0.1) / 7
        block(m, "Escuro", dark, (gate, 0, FRONT), 1.7, 1.5, [(0, 0), (0, H)], top=False)
        for k in range(layers):
            tone = (body, light, body, dark)[k % 4]
            if k % 2 == 0:
                for v in (-1, 1):
                    ingot(m, "Barra", tone, gate, k * h, FRONT + 0.5 * v, 2.24, 1.0, h)
            else:
                for v in (-1, 1):
                    ingot(m, "Barra", tone, gate + 0.54 * v, k * h, FRONT, 1.06, 2.02, h)
            ingot(m, "Barra", tone, mid, k * h, FRONT, 1.9 if k % 2 == 0 else 1.5, 1.5 if k % 2 == 0 else 1.95, h)
        for k in range(3):
            block(m, "Barra", (body, dark)[k % 2], (end, 0, 34.2), 1.7, 1.7, [(0, k * 4.06), (0, (k + 1) * 4.06)], top=k == 2)
        solid_wall(m, H, ("Barra", body, ""), ("Claro", light, ""), ("Escuro", dark, ""), ("Escuro", dark, ""),
                   [(OUT, H - 0.5), (OUT, H + 0.06), (0.36, H + 0.36), (-0.5, H + 0.36), (-0.74, H + 0.06), (-0.74, H - 0.3), (-0.52, H - 0.5)], spans=4)
        # passo 2: a tampa dos pilares e o lampião de vidro
        y = H + 0.1
        for x, z, w, d in ((gate + 0.05, FRONT, 2.18, 1.76), (mid, FRONT, 1.7, 1.7), (29.02, 34.12, 1.7, 1.5)):
            block(m, "P2_Capa", light, (x, y, z), w, d, [(-0.1, 0), (0.16, 0.16), (0.02, 0.5)], bottom=True)
        turn(m, "P2_Capa", body, (gate, y + 0.5, FRONT), [(0.7, 0), (0.5, 0.2)], 6)
        glass(m, gate, y + 1.2, FRONT, 0.56, 1.0, 6)
        bulb(m, 5, gate, y + 1.16, FRONT)
        turn(m, "P2_Capa", body, (gate, y + 1.68, FRONT), [(0.74, 0), (0.7, 0.12), (0.34, 0.42), (0, 0.5)], 6, bottom=True)
        # passo 3: a flor-de-lis em cima do arco e as pontas ao longo dele
        for a, b in bays:
            c, w = (a + b) / 2, b - a
            for u, k in ((-0.36, 0.85), (-0.19, 1.05), (0, 1.5), (0.19, 1.05), (0.36, 0.85)):
                yy = 8.6 + 2.6 * math.sqrt(max(0.0, 1 - (u * w / (w / 2 + 0.25)) ** 2)) + 0.12
                turn(m, "P3_Friso", light, (c + u * w, yy, FRONT), [(0.14, 0), (0.27 * k, 0.32 * k), (0, 1.05 * k)], 4)
        # passo 4: a coroa em volta do lampião
        crown(m, "P4_Emblema", light, lp.place((gate, y + 1.8, FRONT)), 0.62, 0.84, 5, (196, 44, 62))
    m.both(draw)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# as pedras: cristal de seis lados, gema lapidada
# ---------------------------------------------------------------------------

def crystal(m, label, color, at, r, h, tip=0.3, seg=6, low=0.8, bottom=False, off=0.12):
    """Cristal em pé: o corpo que engrossa um tico e a ponta fora do meio (nenhum cristal nasce certinho)."""
    neck = h * (1 - tip)
    rings = [circle(r * low, 0, seg), circle(r, neck, seg), [(r * off, h, r * off * 0.6)]]
    if bottom:
        rings.insert(0, [(0, -r * 0.9, 0)])
    m.add(label, color, shape_rings, at, raw=True, rings=rings)


def shape_facets(bm, rings, back=True):
    """Pedra lapidada vista de frente (+Z): rings = os contornos [(x, y), ...] com a altura z de cada, da beirada para a mesa; back espelha atrás."""
    for sign in (1, -1) if back else (1,):
        rows = [[bm.verts.new((x, y, z * sign)) for x, y in pts] for pts, z in rings]
        for a, b in zip(rows, rows[1:]):
            n = len(a)
            for k in range(n):
                j = (k + 1) % n
                f = (a[k], a[j], b[0]) if len(b) == 1 else (a[k], a[j], b[j], b[k])
                bm.faces.new(f if sign > 0 else f[::-1])
        if len(rows[-1]) > 2:
            bm.faces.new(rows[-1] if sign > 0 else rows[-1][::-1])


def step_cut(w, h, c):
    """O contorno da lapidação esmeralda: um retângulo de cantos cortados, no sentido anti-horário."""
    a, b = w / 2, h / 2
    return [(a, c - b), (a, b - c), (a - c, b), (c - a, b), (-a, b - c), (-a, c - b), (c - a, -b), (a - c, -b)]


def emerald(m, label, colors, at, w, h, d, back=True):
    """A esmeralda: os dois degraus e a mesa (a mesa da outra cor, se houver duas)."""
    c = min(w, h) * 0.27
    m.add(label, colors[0], shape_facets, at, raw=True, rings=[(step_cut(w, h, c), 0.0), (step_cut(w * 0.8, h * 0.76, c * 0.8), d * 0.6), (step_cut(w * 0.56, h * 0.5, c * 0.55), d)], back=back)
    if len(colors) > 1:
        for y in (0, 180) if back else (0,):
            m.add(label, colors[1], shape_facets, at @ lp.place(rot=(0, y, 0)), raw=True, rings=[(step_cut(w * 0.5, h * 0.42, c * 0.5), d * 0.98), (step_cut(w * 0.4, h * 0.3, c * 0.4), d * 1.1)], back=False)


# ---------------------------------------------------------------------------
# 6 esmeralda: a lapidação em degraus
# ---------------------------------------------------------------------------

def muralha6():
    _, H, body, light, dark = ores()[5]
    m = wall(6, sharp=30, heavy=False)
    gate, mid, end = 5.2, 17.35, 29.2
    bays = ((6.2, 16.45), (18.25, 28.35))

    def draw(s):
        # a mureta em degraus
        run(m, "Escuro", dark, front, gate, end, [(0.62, 0), (0.62, 0.8), (0.42, 1.0), (0.42, 1.7), (-0.42, 1.7), (-0.42, 1.0), (-0.62, 0.8), (-0.62, 0)])
        run(m, "Verde", body, front, gate, end, [(0.42, 1.68), (0.6, 1.8), (0.6, 2.15), (0.4, 2.35), (-0.4, 2.35), (-0.6, 2.15), (-0.6, 1.8), (-0.42, 1.68)])
        rod(m, "Escuro", dark, (gate, H - 0.3, FRONT), (end, H - 0.3, FRONT), 0.3, 6, material="")
        for n, (a, b) in enumerate(bays):
            c, w = (a + b) / 2, b - a
            y0, y1 = 2.3, H - 0.4
            cy = (y0 + y1) / 2
            # as molduras de canto cortado, uma dentro da outra, ligadas pelos cantos
            shapes = [step_cut(w - 0.5, y1 - y0 - 0.5, 1.5), step_cut(w * 0.7, (y1 - y0) * 0.62, 1.05), step_cut(w * 0.42, (y1 - y0) * 0.27, 0.6)]
            for k, pts in enumerate(shapes):
                m.loop("Escuro", dark, [(c + x, cy + y, FRONT) for x, y in pts], 0.17 - 0.02 * k, 0.24 - 0.04 * k, (0, 0, 1), 4)
            for k in range(8):
                (x0, u0), (x1, u1), (x2, u2) = (pts[k] for pts in shapes)
                rod(m, "Escuro", dark, (c + x0, cy + u0, FRONT), (c + x1, cy + u1, FRONT), 0.12, 4, material="")
            # os toquinhos que prendem a moldura de fora nos pilares, e os cristais que brotam da mureta
            for x0, x1 in ((a - 0.2, a + 0.3), (b - 0.3, b + 0.2)):
                rod(m, "Escuro", dark, (x0, cy, FRONT), (x1, cy, FRONT), 0.18, 4, material="")
            for x, r, h, lean in ((a + 0.75, 0.36, 1.7, 14), (a + 1.35, 0.26, 1.05, 24), (b - 0.7, 0.32, 1.45, -12)):
                crystal(m, "Verde", body, front(x, 2.1, 0.1, (6, 0, -lean)), r, h, 0.35, 5)
        # os pilares: um feixe de cristais, o grande no meio e os menores encostados
        for x, z, r in ((gate, FRONT - 0.1, 1.1), (mid, FRONT, 0.8)):
            turn(m, "Verde", body, (x, 0, z), [(r, 0), (r, H - 0.1), (r * 0.72, H + 0.3)], 6)
        for x, z, r, h, lean, tone in ((gate + 0.72, FRONT + 0.46, 0.5, 8.6, 1.5, dark), (gate - 0.4, FRONT + 0.58, 0.44, 6.2, 0.5, light), (gate + 0.85, FRONT - 0.5, 0.42, 7.2, 2, light),
                                       (mid - 0.62, FRONT + 0.42, 0.42, 7.4, -2, light), (mid + 0.58, FRONT + 0.4, 0.46, 9.4, 1.5, dark)):
            crystal(m, {dark: "Escuro", light: "Claro"}[tone], tone, lp.place((x, 0, z), (0, 0, -lean)), r, h, 0.16)
        corner(m, ("Verde", body, ""), ("Escuro", dark, ""), [(0, H + 0.1), (-0.3, H + 0.4)])
        solid_wall(m, H, ("Verde", body, ""), ("Claro", light, ""), ("Escuro", dark, ""), ("Escuro", dark, ""),
                   [(OUT, H - 0.35), (OUT, H + 0.05), (0.34, H + 0.3), (-0.34, H + 0.3), (-0.7, H + 0.05), (-0.52, H - 0.35)], spans=4, one=True)
        # passo 2: a ponta de cristal dos outros pilares e o lampião de seis lados
        for x, z, r in ((mid, FRONT, 0.6), (end - 0.05, 34.15, 0.6)):
            crystal(m, "P2_Capa", light, lp.place((x, H + 0.26, z)), r, 1.9, 0.45)
        y = H + 0.28
        gz = FRONT - 0.1
        turn(m, "P2_Capa", dark, (gate, y, gz), [(0.96, 0), (0.96, 0.16), (0.7, 0.26)], 6, bottom=True)
        glass(m, gate, y + 0.78, gz, 0.62, 1.06, 6)
        bulb(m, 6, gate, y + 0.76, gz, 1.05)
        turn(m, "P2_Capa", dark, (gate, y + 1.29, gz), [(0.86, 0), (0.86, 0.14), (0.4, 0.46), (0, 1.1)], 6, bottom=True)
        # passo 3: a esmeralda lapidada no meio de cada grade
        for a, b in bays:
            emerald(m, "P3_Friso", (body, light), front((a + b) / 2, (2.3 + H - 0.4) / 2), 3.6, 2.15, 0.42)
        # passo 4: os cristais que explodem em volta do lampião
        for k, (ang, r, h, lean) in enumerate(((15, 0.34, 2.35, 25), (75, 0.24, 1.5, 14), (125, 0.26, 1.8, 17), (170, 0.34, 2.6, 14), (235, 0.27, 1.9, 24), (305, 0.3, 2.1, 25))):
            crystal(m, "P4_Emblema", light if k % 2 else body, lp.place((gate + 0.12 + 0.6 * math.cos(math.radians(ang)), y - 0.1, gz + 0.42 * math.sin(math.radians(ang))), (0, -ang, 0)) @
                    lp.place(rot=(0, 0, -lean)), r, h, 0.4)
    m.both(draw)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# 7 rubi: o palácio dos corações
# ---------------------------------------------------------------------------

def shape_twist(bm, w, y0, y1, steps, angle, ch=0.22):
    """Pilar quadrado torcido: a planta w x w, de cantos cortados, que gira `angle` graus de y0 a y1."""
    a = w / 2
    c = a * ch
    plan = [(a, c - a), (a, a - c), (a - c, a), (c - a, a), (-a, a - c), (-a, c - a), (c - a, -a), (a - c, -a)] if ch else [(a, -a), (a, a), (-a, a), (-a, -a)]
    rings = []
    for k in range(steps + 1):
        t = math.radians(angle) * k / steps
        rings.append([(x * math.cos(t) - z * math.sin(t), y0 + (y1 - y0) * k / steps, -(x * math.sin(t) + z * math.cos(t))) for x, z in plan])
    shape_rings(bm, rings, top=False)


HEART = [(0.0, -1.0), (0.84, -0.08), (1.0, 0.42), (0.76, 0.82), (0.36, 0.84), (0.0, 0.5)]  # a metade da direita, de baixo para cima


def heart(k=1.0, x=0.0, y=0.0):
    """O contorno do coração, no sentido anti-horário."""
    return [(x + k * u, y + k * v) for u, v in HEART] + [(x - k * u, y + k * v) for u, v in HEART[-2:0:-1]]


def drop(m, label, color, at, r, h, seg=6):
    """Gota de rubi facetada, de ponta para cima."""
    m.add(label, color, shape_rings, at, raw=True, rings=[[(0, -r * 0.55, 0)], circle(r, r * 0.35, seg), [(0, h, 0)]])


def muralha7():
    _, H, body, light, dark = ores()[6]
    m = wall(7, sharp=38, heavy=False)
    gate, mids, end = 5.2, (13.1, 20.9), 29.2
    bays = ((6.2, 12.4), (13.8, 20.2), (21.6, 28.35))
    foot, spring = 2.3, 7.4

    def draw(s):
        run(m, "Rubi", body, front, gate, end, [(0.62, 0), (0.62, 0.5), (0.46, 0.7), (0.46, 1.75), (0.66, 1.98), (0.66, 2.2), (0.46, foot), (-0.46, foot), (-0.66, 2.2), (-0.66, 1.98), (-0.46, 1.75), (-0.46, 0)])
        rod(m, "Escuro", dark, (gate, 3.0, FRONT), (end, 3.0, FRONT), 0.13, 4, material="")
        for n, (a, b) in enumerate(bays):
            c, w = (a + b) / 2, b - a
            # o arco de ponta (sobe barrigudo e termina fino, virado para o céu)
            for v in (-1, 1):
                pts = [(w / 2 + 0.1, spring - 0.2), (w / 2 - 0.15, spring + 1.0), (w * 0.31, spring + 2.35), (w * 0.09, spring + 3.45), (0, H - 0.05)]
                curve(m, "Escuro", dark, [(c + v * x, y, FRONT) for x, y in pts], [0.2, 0.2, 0.2, 0.17, 0.12], 4, "")
            # o coração no alto do arco, e as barras: três seguram a ponta dele, as de fora vão até o arco
            m.loop("Escuro", dark, [(x, y, FRONT) for x, y in heart(1.62, c, 7.35)], 0.17, 0.22, (0, 0, 1), 3)
            for u, y in ((-0.36, spring + 1.9), (-0.18, 6.45), (0, 5.75), (0.18, 6.45), (0.36, spring + 1.9)):
                rod(m, "Escuro", dark, (c + u * w, 2.2, FRONT), (c + u * w, y, FRONT), 0.13, 4, material="")
            # o painel da mureta: um losango almofadado
            m.add("Escuro", dark, shape_facets, front(c, 1.22, 0.45), raw=True, rings=[([(w * 0.4, 0), (0, 0.48), (-w * 0.4, 0), (0, -0.48)], 0.0), ([(0, 0)], 0.16)], back=False)
        # os pilares torcidos, com a base e o capitel quadrados
        for x, z, w, d, k in ((gate, FRONT - 0.05, 2.16, 1.96, 1), (mids[0], FRONT, 1.5, 1.6, 0), (mids[1], FRONT, 1.5, 1.6, 0)):
            block(m, "Rubi", body, (x, 0, z), w, d, [(0, 0), (0, 2.3), (-0.22, 2.6)], 0.0, top=True)
            m.add("Rubi", body, shape_twist, lp.place((x, 0, z)), raw=True, w=(1.62 if k else 1.12), y0=2.5, y1=H - 1.0, steps=6, angle=-200, ch=0.22 if k else 0)
            block(m, "Rubi", body, (x, H - 1.1, z), w, d, [(-0.2, 0), (0, 0.35), (0, 1.3)], 0.0, bottom=True)
        corner(m, ("Rubi", body, ""), ("Escuro", dark, ""), [(0, H + 0.12), (-0.2, H + 0.3)])
        solid_wall(m, H, ("Rubi", body, ""), ("Escuro", dark, ""), ("Escuro", dark, ""), ("Escuro", dark, ""),
                   [(OUT, H - 0.4), (OUT, H), (0.3, H + 0.34), (-0.3, H + 0.34), (-0.7, H), (-0.52, H - 0.4)], spans=4, width=1.3, one=True)
        # passo 2: a gola clara dos pilares e o lampião de bico
        for x, z, w, d in ((gate, FRONT - 0.05, 2.16, 1.9), (mids[0], FRONT, 1.5, 1.6), (mids[1], FRONT, 1.5, 1.6), (29.05, 34.13, 1.6, 1.45)):
            block(m, "P2_Capa", light, (x, H + 0.18, z), w, d, [(-0.14, 0), (0.12, 0.2), (-0.3, 0.56)], bottom=True)
        y, gz = H + 0.7, FRONT - 0.05
        glass(m, gate, y + 0.42, gz, 0.54, 0.86, 6, 1.25)
        bulb(m, 7, gate, y + 0.42, gz, 0.95)
        turn(m, "P2_Capa", dark, (gate, y + 0.8, gz), [(0.68, 0), (0.6, 0.12), (0.24, 0.26)], 6, bottom=True)
        for x, z in ((mids[0], FRONT), (mids[1], FRONT), (29.05, 34.13)):
            drop(m, "P2_Capa", body, lp.place((x, H + 0.98, z)), 0.5, 1.35, 5)
        # passo 3: a gota de rubi na ponta de cada arco e o rubi em cada coração
        for a, b in bays:
            c = (a + b) / 2
            drop(m, "P3_Friso", light, lp.place((c, H + 0.1, FRONT)), 0.34, 1.15, 5)
            m.add("P3_Friso", body, shape_facets, front(c, 7.3), raw=True, rings=[(heart(1.28), 0.0), (heart(0.86, 0, 0.03), 0.3)])
        # passo 4: o rubi grande, na garra clara
        for ang in (90, 210, 330):
            q = math.radians(ang)
            curve(m, "P4_Emblema", light, [(gate + r * math.cos(q), y + h, gz - r * math.sin(q)) for r, h in ((0.12, 1.0), (0.6, 1.3), (0.86, 1.86))], [0.13, 0.12, 0.07], 4, "")
        m.add("P4_Emblema", body, shape_rings, lp.place((gate, y + 1.02, gz)), raw=True,
              rings=[[(0, 0, 0)], circle(0.84, 0.66, 8), circle(0.8, 0.78, 8), circle(0.5, 1.2, 8, math.pi / 8)])
    m.both(draw)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# 8 diamante: o gelo
# ---------------------------------------------------------------------------

def shape_cut(bm, rs, ys, seg=5, tip=None):
    """Pilar facetado: anéis que giram meio passo de um para o outro, ligados por triângulos, como pedra lapidada."""
    rows = [[bm.verts.new(p) for p in circle(r, y, seg, math.pi / seg * k)] for k, (r, y) in enumerate(zip(rs, ys))]
    for a, b in zip(rows, rows[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((a[k], a[j], b[k]))
            bm.faces.new((a[j], b[j], b[k]))
    if tip:
        apex = bm.verts.new((0, tip, 0))
        for k in range(seg):
            bm.faces.new((rows[-1][k], rows[-1][(k + 1) % seg], apex))
    else:
        bm.faces.new(rows[-1])


def shape_ice(bm, w, h, d, cols, seed):
    """Face de gelo lascado olhando +Z: uma tira de facetas em duas fiadas, com a linha do meio saltada."""
    rng = random.Random(seed)
    rows = []
    for r, y in enumerate((0.0, h * 0.5, h)):
        row = []
        for k in range(cols + 1):
            inner = 0 < k < cols
            x = -w / 2 + w * (k + (0.5 if r == 1 and inner else 0.0) * 0.6) / cols + (rng.uniform(-0.12, 0.12) if inner else 0)
            row.append(bm.verts.new((x, y + (rng.uniform(-0.2, 0.2) if r == 1 else 0), d * (rng.uniform(0.55, 1.0) if r == 1 and inner else 0.3 if r == 0 else 0.12))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for k in range(cols):
            bm.faces.new((a[k], a[k + 1], b[k]))
            bm.faces.new((a[k + 1], b[k + 1], b[k]))


CUT_OUT = [(1.32, 1.12), (2.2, 0.2), (0.0, -2.1), (-2.2, 0.2), (-1.32, 1.12)]  # o brilhante de lado: a mesa, a cintura e a ponta


def brilliant(m, label, body, light, dark, at, k, d):
    """O brilhante facetado: a coroa clara em cima, o pavilhão embaixo, com a cintura saltada."""
    def tri(color, pts):
        def draw(bm):
            for sign in (1, -1):
                for t in pts:
                    vs = [bm.verts.new((x * k, y * k, z * d * sign)) for x, y, z in t]
                    bm.faces.new(vs if sign > 0 else vs[::-1])
        m.add(label, color, draw, at, raw=True)
    tl, tr, l, r, tip = (-1.32, 1.12, 0.35), (1.32, 1.12, 0.35), (-2.2, 0.2, 0.0), (2.2, 0.2, 0.0), (0, -2.1, 0.0)
    a, b, c = (-0.9, 0.2, 0.92), (0.9, 0.2, 0.92), (0, 1.12, 0.35)
    m.add(label, light, lambda bm: bm.faces.new([bm.verts.new((x * k, tl[1] * k, z * d)) for x, z in ((tl[0], tl[2]), (tr[0], tl[2]), (tr[0], -tl[2]), (tl[0], -tl[2]))]), at, raw=True)
    tri(light, [(l, a, tl), (r, tr, b), (c, a, b)])
    def back_of(p):
        return (p[0], p[1], -p[2])
    m.add(label, body, lambda bm: [bm.faces.new([bm.verts.new((x * k, y * k, z * d)) for x, y, z in t]) for t in ((tr, r, back_of(tr)), (l, tl, back_of(tl)))], at, raw=True)
    tri(body, [(tl, a, c), (tr, c, b), (a, tip, b)])
    tri(dark, [(l, tip, a), (b, tip, r)])
    return tri


def muralha8():
    _, H, body, light, dark = ores()[7]
    m = wall(8, sharp=20, heavy=False)
    gate, mid, end = 5.2, 17.35, 29.2
    bays = ((6.1, 16.55), (18.15, 28.35))

    def draw(s):
        run(m, "Gelo", body, front, gate, end, [(0.3, 2.1), (0.62, 2.2), (0.3, 2.5), (-0.3, 2.5), (-0.55, 2.2), (-0.55, 0)])
        rod(m, "Escuro", dark, (gate, H - 0.35, FRONT), (end, H - 0.35, FRONT), 0.28, 4, material="")
        for n, (a, b) in enumerate(bays):
            c, w = (a + b) / 2, b - a
            m.add("Gelo", body, shape_ice, front(c, 0.0, 0.2), raw=True, w=w + 0.4, h=2.15, d=0.8, cols=7, seed=5 + n + 3 * s)
            # o brilhante desenhado a barra: a mesa, a coroa, a cintura e o pavilhão, com as facetas
            top, waist, low = H - 0.4, 8.6, 2.4
            half, table = w / 2 - 0.1, w * 0.3
            P = {"tl": (-table, top), "tr": (table, top), "l": (-half, waist), "r": (half, waist), "t": (0, low), "a": (-w * 0.17, waist), "b": (w * 0.17, waist), "c": (0, top)}
            for i, j, r in (("tl", "l", 0.27), ("tr", "r", 0.27), ("l", "r", 0.22), ("l", "t", 0.27), ("r", "t", 0.27), ("a", "t", 0.17), ("b", "t", 0.17), ("tl", "a", 0.17), ("tr", "b", 0.17), ("c", "a", 0.17),
                            ("c", "b", 0.17)):
                rod(m, "Escuro", dark, (c + P[i][0], P[i][1], FRONT), (c + P[j][0], P[j][1], FRONT), r, 4, material="")
            # passo 3: três facetas da coroa se enchem de gelo claro
            for i, j, q in (("tl", "l", "a"), ("tr", "b", "r"), ("c", "a", "b")):
                g = [(sum(P[z][0] for z in (i, j, q)) / 3, sum(P[z][1] for z in (i, j, q)) / 3)] * 3
                pts = [(P[z][0] * 0.9 + g[0][0] * 0.1, P[z][1] * 0.9 + g[0][1] * 0.1) for z in (i, j, q)]
                m.add("P3_Friso", light, shape_facets, front(c), raw=True, rings=[(pts, 0.0), (g[:1], 0.26)])
            for v in (-1, 1):  # (o que sobra dos lados da ponta: uma barra em pé e o cristal que sobe dela)
                rod(m, "Escuro", dark, (c + v * w * 0.36, 2.2, FRONT), (c + v * w * 0.36, waist - (waist - low) * (1 - 0.36 * w / half), FRONT), 0.13, 4, material="")
                crystal(m, "Claro", light, front(c + v * w * 0.43, 2.0, 0.05, (5, 0, 9 * v)), 0.34, 2.6, 0.4, 5)
                crystal(m, "Gelo", body, front(c + v * w * 0.27, 2.1, 0.1, (8, 0, -13 * v)), 0.26, 1.6, 0.42, 5)
        # os pilares lapidados e os cristais no pé deles
        ys = [0, 2.2, 4.6, 7.0, 9.2, H + 0.1]
        m.add("Gelo", body, shape_cut, lp.place((gate, 0, FRONT - 0.05)), raw=True, rs=[1.1, 0.98, 1.06, 0.92, 1.06, 0.86], ys=ys, seg=6)
        m.add("Gelo", body, shape_cut, lp.place((mid, 0, FRONT)), raw=True, rs=[0.95, 0.76, 0.86, 0.7, 0.84, 0.66], ys=ys, seg=5)
        corner(m, ("Gelo", body, ""), ("Escuro", dark, ""), [(0, H + 0.1), (-0.3, H + 0.4)])
        for x, z, r, h, lean in ((gate + 0.95, FRONT + 0.55, 0.36, 3.0, 9), (mid - 0.85, FRONT + 0.5, 0.34, 2.7, -10), (mid + 0.85, FRONT + 0.5, 0.28, 1.9, 14), (end - 1.05, FRONT + 0.45, 0.4, 4.2, -7),
                                 (end - 1.75, FRONT + 0.5, 0.28, 2.3, -13)):
            crystal(m, "Claro", light, lp.place((x, 0, z), (4, 0, -lean)), r, h, 0.36, 5)
        def facets(line, a, b):  # a face de dentro lascada: uma estrela de quatro facetas por vão
            pts = [((b - a) / 2 - 0.4, 0.0), (0.0, H / 2 - 1.4), (0.4 - (b - a) / 2, 0.0), (0.0, 1.4 - H / 2)]
            m.add("Escuro", dark, shape_facets, inside(line, (a + b) / 2, H / 2 + 0.3, -0.52), raw=True, rings=[(pts, 0.0), ([(0.6, 0.5)], 0.34)], back=False)
        solid_wall(m, H, ("Gelo", body, ""), ("Claro", light, ""), ("Escuro", dark, ""), ("Escuro", dark, ""),
                   [(OUT, H - 0.5), (OUT, H), (0.1, H + 0.42), (-0.7, H), (-0.52, H - 0.5)], spans=4, one=True, panel=facets)
        # passo 2: a ponta de neve nos pilares e a lanterna lapidada
        y, gz = H + 0.1, FRONT - 0.05
        m.add("P2_Capa", light, shape_cut, lp.place((mid, y - 0.04, FRONT)), raw=True, rs=[0.96, 0.6], ys=[0, 0.7], seg=5, tip=2.1)
        m.add("P2_Capa", light, shape_cut, lp.place((29.1, y + 0.26, 34.1)), raw=True, rs=[0.92, 0.55], ys=[0, 0.6], seg=5, tip=1.7)
        turn(m, "P2_Capa", light, (gate, y, gz), [(1.02, 0), (0.9, 0.2), (0.5, 0.3)], 6, bottom=True)
        m.add("P2_Vidro", GLASS, shape_turn, lp.place((gate, y + 0.24, gz)), raw=True, prof=[(0.34, 0), (0.72, 0.5), (0.5, 0.96)], seg=6, top=False)
        bulb(m, 8, gate, y + 0.72, gz)
        turn(m, "P2_Capa", light, (gate, y + 1.16, gz), [(0.62, 0), (0.5, 0.14), (0.2, 0.24)], 6, bottom=True)
        for z in spots(5, 34.2, -34.2)[1:]:  # (uma ponta de gelo em cada pilar dos lados)
            m.add("P2_Capa", light, shape_cut, lp.place((SIDE - 0.15, H - 0.1, z + (0.2 if z < -34 else 0))), raw=True, rs=[0.62, 0.5], ys=[0, 0.8], seg=5, tip=2.0)
        # passo 3: a neve na mureta e os pingentes de gelo pendurados na travessa
        for n, (a, b) in enumerate(bays):
            c, w = (a + b) / 2, b - a
            for k, u in enumerate((-0.44, -0.37, -0.15, -0.07, 0.08, 0.16, 0.38, 0.45)):
                h = (0.9, 1.5, 1.2, 0.7, 1.4, 0.8, 1.1, 1.6)[(k + 3 * n) % 8]
                m.add("P3_Friso", light, shape_rings, lp.place((c + u * w, H - 0.42 - h, FRONT)), raw=True, rings=[[(0, 0, 0)], circle(0.2, h, 4)], top=False)
            run(m, "P3_Friso", light, front, a - 0.3, b + 0.3, [(0.32, H - 0.26), (0.36, H - 0.04), (0.0, H + 0.2), (-0.36, H - 0.04), (-0.32, H - 0.26), (0.32, H - 0.26)])
        # passo 4: o brilhante mascarado, de olho em quem passa
        at = lp.place((gate + 0.12, y + 2.22, gz))
        tri = brilliant(m, "P4_Emblema", body, light, dark, at, 0.57, 0.66)
        m.add("P4_Emblema", INK, lp.shape_prism, at @ lp.place((0, 0.1, 0)), outline=[(-1.32, -0.12), (0, -0.26), (1.32, -0.12), (1.28, 0.22), (-1.28, 0.22)], depth=1.34, plane="XY")
        for v in (-1, 1):
            m.add("P4_Emblema", light, shape_disc, at @ lp.place((0.38 * v, 0.1, 0.66)), raw=True, prof=[(0.19, 0), (0.14, 0.05)], seg=7)
            m.add("P4_Emblema", INK, shape_disc, at @ lp.place((0.38 * v - 0.03, 0.08, 0.7)), raw=True, prof=[(0.075, 0), (0, 0.04)], seg=5)
    m.both(draw)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# os portões
# ---------------------------------------------------------------------------

def gate(level, sharp=61.0):
    m = Obra(f"PortaoMinerio{level}", limit=GATE_DRAWN, view=(0.35, 0.12, 1.3), sharp=math.radians(sharp))
    m.heavy = True
    m.spin("FolhaE", (-HINGE, 0, 0), (0, 1, 0))
    m.spin("FolhaD", (HINGE, 0, 0), (0, 1, 0))
    for label in ("PertoCadeado", "PertoArgola", "PertoGonzo"):
        m.separate(label)
    m.far = m.limit  # (o miúdo já vem escolhido pelo rótulo: isto só grava no models.json quanto ele pesa)
    return m


def leaf(s):
    """O rótulo da folha do lado s."""
    return "FolhaD" if s > 0 else "FolhaE"


def hinges(m, label, color, heights, r=0.2, h=0.56, seg=5, material="Metal"):
    for y in heights:
        m.add(label, color, shape_turn, lp.place((HINGE, y - h / 2, 0)), material, raw=True, prof=[(r, 0), (r, h)], seg=seg, bottom=True)


def gudgeons(m, color, heights, post, h=0.56):
    """O pino chumbado no poste, debaixo de cada tubo da dobradiça: fica parado enquanto a folha gira."""
    for y in heights:
        m.add("PertoGonzo", color, shape_block, lp.place((post + 0.08, y - h / 2 - 0.1, 0), (0, 0, 90)), "Metal", raw=True, w=0.18, d=0.22, prof=[(0, 0), (0, post + 0.2 - HINGE)])


def padlock(m, y, k, z, body=PADLOCK):
    """O cadeado mascarado das bases, enxuto: (0, y, z) = o meio do corpo; k = a largura. A argola atravessa o que ele tranca."""
    def at(u, v, w=0.0, rot=(0, 0, 0)):
        return lp.place((u * k, y + v * k, z + w * k), rot)
    m.add("PertoCadeado", body, lp.shape_box, at(0, 0), "Metal", size=(k, 0.88 * k, 0.44 * k), bevel=0.15 * k)
    m.add("PertoCadeado", INK, lp.shape_prism, at(0, 0.14), outline=[(-0.5 * k, -0.17 * k), (0.5 * k, -0.17 * k), (0.56 * k, 0.02 * k), (0.5 * k, 0.2 * k), (-0.5 * k, 0.2 * k), (-0.56 * k, 0.02 * k)],
          depth=0.5 * k, plane="XY")
    m.add("PertoCadeado", INK, lp.shape_prism, at(0.54, 0.16, 0, (0, 0, 24)), outline=[(0, -0.05 * k), (0.32 * k, -0.13 * k), (0.32 * k, 0.1 * k), (0, 0.06 * k)], depth=0.08 * k, plane="XY")
    for s in (-1, 1):
        m.add("PertoCadeado", WHITE, shape_disc, at(0.21 * s, 0.15, 0.245), raw=True, prof=[(0.15 * k, 0), (0.11 * k, 0.045 * k)], seg=7)
        m.add("PertoCadeado", INK, shape_disc, at(0.21 * s + 0.04, 0.13, 0.285), raw=True, prof=[(0.065 * k, 0), (0, 0.03 * k)], seg=5)
    m.add("PertoCadeado", INK, shape_disc, at(0, -0.2, 0.2), raw=True, prof=[(0.1 * k, 0), (0.1 * k, 0.05 * k)], seg=7, sy=1.2)  # a boca de susto (o buraco da chave)
    arc = [(-0.29, 0.34)] + [(0.29 * math.cos(math.radians(a)), 0.62 + 0.29 * math.sin(math.radians(a))) for a in (180, 120, 60, 0)] + [(0.29, 0.34)]
    m.sweep("PertoArgola", STEEL, [(u * k, y + v * k, z) for u, v in arc], 0.085 * k, segments=5, caps=False, **METAL)


def portao1():
    """Madeira: a porta de casinha, de tábua, com a lua recortada; a dobradiça é tira de couro."""
    _, H, body, light, dark = ores()[0]
    m = gate(1)

    def draw(s):
        label = leaf(s)
        r = random.Random(5 + s)
        for k in range(5):
            x = 0.42 + 0.74 * k
            h = 2.62 + 0.75 * (k / 4) ** 2 + r.uniform(-0.06, 0.06)
            m.add(label, body, shape_plank, lp.place((x, 0.16, 0)), raw=True, w=0.7, h=h - 0.16, d=0.2, tip=0.16, lean=r.uniform(-0.03, 0.03))
        for y, tilt in ((0.72, 0.05), (2.08, -0.04)):
            beam(m, label, dark, (0.1, y - tilt * s, 0.17), (3.72, y + tilt * s, 0.17), 0.36, 0.16)
        beam(m, label, dark, (0.45, 1.9, 0.165), (3.35, 0.9, 0.165), 0.32, 0.13)
        moon = [(0.3 * math.cos(math.radians(a)), 0.3 * math.sin(math.radians(a))) for a in (60, 105, 150, 195, 240, 285)]
        moon += [(0.12 + 0.2 * math.cos(math.radians(a)), 0.03 + 0.22 * math.sin(math.radians(a))) for a in (270, 200, 130, 80)]
        m.add(label, dark, lp.shape_prism, lp.place((2.62, 2.56, 0.1), (0, 0, 12 * s)), outline=moon, depth=0.06, plane="XY")
        hinges(m, label, dark, (0.72, 2.08), 0.17, 0.46, material="")
        gudgeons(m, INK, (0.72, 2.08), 4.24, 0.46)
        beam(m, label, dark, (0.12, 1.45, 0.22), (0.12, 2.35, 0.22), 0.2, 0.2)
    m.both(draw)
    padlock(m, 1.55, 0.62, 0.42)
    m.pivot()
    return m


def round_top(u, low, high, half=3.7):
    """A altura do alto da folha a u do meio: um arco de volta inteira achatado, de low (na dobradiça) a high (no meio)."""
    return low + (high - low) * math.sqrt(max(0.0, 1 - (u / half) ** 2))


def portao2():
    """Pedra: a grade de castelo, e no meio dela a cara de pedra que diz quem mente. O cadeado fica na boca dela."""
    _, H, body, light, dark = ores()[1]
    iron = mix(dark, INK, 0.45)
    m = gate(2)

    def top(u):
        return round_top(u, 5.9, 8.7, 3.72)

    def draw(s):
        label = leaf(s)
        us = (0.24, 1.36, 2.48, 3.6)
        for u in us:
            block(m, label, iron, (u, 0.2, 0), 0.3, 0.24, [(-0.09, 0), (0, 0.3), (0, top(u) - 0.2)], 0.0, "Metal", bottom=True, top=False)
        for y in (0.95, 2.9, 6.3):
            m.add(label, iron, shape_block, lp.place((0.1, y, 0), (0, 0, -90)), "Metal", raw=True, w=0.26, d=0.3, prof=[(0, 0), (0, 3.6 if y < 6.2 else 3.52)], bottom=True)
        m.sweep(label, iron, [(u, top(u), 0) for u in (3.66, 3.2, 2.3, 1.2, 0.08)], 0.22, segments=4, material="Metal")
        for y in (0.95, 2.9, 6.3):
            for u in us[1:] if y < 1 else us[2:3] if y > 6 else us[2:]:
                m.add(label, light, shape_disc, lp.place((u, y, 0.14)), raw=True, prof=[(0.25, 0), (0, 0.2)], seg=5)
        # a cara: a meia moeda de pedra, a borda clara, o olho fundo, a sobrancelha, meio nariz e meia boca
        cy = 4.72
        def half(q, n=7, cut=0.05):
            return [(cut, -q)] + [(q * math.cos(a), q * math.sin(a)) for a in [math.pi * (-0.5 + (k + 1) / (n + 1)) for k in range(n)]] + [(cut, q)]
        m.add(label, light, lp.shape_prism, lp.place((0, cy, 0)), outline=half(1.78, 6), depth=0.5, plane="XY")
        m.add(label, body, lp.shape_prism, lp.place((0, cy, 0.0)), outline=half(1.5, 5, 0.09), depth=0.62, plane="XY", bevel=0.0)
        m.add(label, iron, shape_disc, lp.place((0.62, cy + 0.38, 0.3), (0, 0, 8)), "Metal", raw=True, prof=[(0.27, 0), (0.24, 0.05)], seg=8, sx=1.25)
        m.add(label, light, shape_stone, lp.place((0.62, cy + 0.82, 0.3), (0, 0, 10)), raw=True, w=0.95, h=0.32, d=0.2, bev=0.09)
        m.add(label, light, lp.shape_prism, lp.place((0, cy, 0.4)), outline=[(0.05, -0.32), (0.34, -0.3), (0.3, -0.1), (0.13, 0.62), (0.05, 0.66)], depth=0.32, plane="XY")
        m.add(label, light, shape_stone, lp.place((0.98, cy - 0.32, 0.3), (0, 0, 35)), raw=True, w=0.5, h=0.5, d=0.16, bev=0.16)
        m.add(label, iron, lp.shape_prism, lp.place((0, cy - 0.86, 0.3)), "Metal", outline=[(0.05, -0.36), (0.38, -0.3), (0.6, -0.02), (0.5, 0.2), (0.05, 0.28)], depth=0.12, plane="XY")
        hinges(m, label, iron, (1.4, 5.4), 0.2, 0.6)
        gudgeons(m, INK, (1.4, 5.4), 4.27, 0.6)
    m.both(draw)
    padlock(m, 3.52, 0.95, 0.56)
    m.pivot()
    return m


def portao3():
    """Ferro: a porta da fornalha. Uma engrenagem em cada folha: fechado, o dente de uma entra no vão da outra."""
    _, H, body, copper, dark = ores()[2]
    m = gate(3)

    def draw(s):
        label = leaf(s)
        for u, w in ((0.2, 0.26), (3.62, 0.34)):
            block(m, label, dark, (u, 0.2, 0), w, 0.34, [(0, 0), (0, 9.2)], 0.0, "Metal", bottom=True)
        for y, h in ((0.36, 0.32), (3.1, 0.28), (7.05, 0.28), (9.1, 0.34)):
            m.add(label, dark, shape_block, lp.place((0.2, y, 0), (0, 0, -90)), "Metal", raw=True, w=h, d=0.3, prof=[(0, 0), (0, 3.4)], top=False)
        # a chapa de baixo, almofadada dos dois lados
        for y in (0, 180):
            m.add(label, body, shape_stone, lp.place((1.91, 1.73, 0), (0, y, 0)), "Metal", raw=True, w=3.3, h=2.5, d=0.2, bev=0.3)
        gear(m, label, copper if s > 0 else body, lp.place((1.92, 5.08, 0), (0, 0, 0 if s > 0 else 180 / 7)), 1.46, 0.95, 7, 0.4, 0, 0.0, tooth=0.4)
        m.add(label, body if s > 0 else copper, shape_disc, lp.place((1.92, 5.08, 0)), "Metal", raw=True, prof=[(0.62, 0), (0.62, 0.2), (0, 0.4)], seg=8)
        m.add(label, body if s > 0 else copper, shape_disc, lp.place((1.92, 5.08, 0), (0, 180, 0)), "Metal", raw=True, prof=[(0.62, 0), (0, 0.3)], seg=8)
        flat(m, label, dark, (0.2, 5.08, 0), (3.6, 5.08, 0), 0.24, 0.2)
        for u in (1.34, 2.48):
            rod(m, label, dark, (u, 7.0, 0), (u, 9.1, 0), 0.14, 4)
        for u in (0.77, 1.91, 3.05):
            turn(m, label, copper, (u, 9.2, 0), [(0.12, 0), (0.28, 0.34), (0, 1.1)], 4, "Metal")
        hinges(m, label, dark, (0.5, 8.0), 0.24, 0.6)  # (encostam no pé e na flange do pilar)
    m.both(draw)
    padlock(m, 2.4, 1.05, 0.5)
    m.pivot()
    return m


def frame(m, label, color, h_in, h_out, rails, w=0.28, d=0.32, material=""):
    """Os dois montantes da folha (o do meio com h_in de altura, o da dobradiça com h_out) e as travessas nas alturas de rails."""
    for u, h in ((0.2, h_in), (3.63, h_out)):
        block(m, label, color, (u, 0.2, 0), w, d, [(0, 0), (0, h - 0.2)], 0.0, material, bottom=True)
    for y in rails:
        m.add(label, color, shape_block, lp.place((0.2, y, 0), (0, 0, -90)), material, raw=True, w=0.28, d=d * 0.86, prof=[(0, 0), (0, 3.43)], top=False)


def shape_arc(bm, R, r, depth, a0, a1, n):
    """Pedaço de aro no plano XY, de a0 a a1 graus, com as pontas fechadas."""
    rows = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        rows.append([bm.verts.new((q * math.cos(a), q * math.sin(a), z)) for q, z in ((R, depth / 2), (r, depth / 2), (r, -depth / 2), (R, -depth / 2))])
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            j = (k + 1) % 4
            bm.faces.new((a[k], b[k], b[j], a[j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])


def portao4():
    """Aço: a porta do cofre-forte partida no meio, com o volante."""
    _, H, body, light, dark = ores()[3]
    m = gate(4)

    def draw(s):
        label = leaf(s)
        frame(m, label, dark, 9.6, 9.6, (0.36, 9.38), material="Metal")
        cy = 4.95
        edge = math.degrees(math.asin(0.07 / 3.3))
        m.add(label, body, shape_arc, lp.place((0, cy, 0)), "Metal", raw=True, R=3.42, r=2.62, depth=0.5, a0=-90 + edge, a1=90 - edge, n=8)
        m.add(label, light, shape_arc, lp.place((0, cy, 0)), "", raw=True, R=1.25, r=0.86, depth=0.6, a0=-86.6, a1=86.6, n=6)
        for t in (-58, 0, 58):  # os raios do volante passam do aro, com a bola na ponta
            q = math.radians(t)
            rod(m, label, light, (0.86 * math.cos(q), cy + 0.86 * math.sin(q), 0.0), (2.7 * math.cos(q), cy + 2.7 * math.sin(q), 0.0), 0.17, 5, material="")
            m.add(label, dark, shape_disc, lp.place((3.02 * math.cos(q), cy + 3.02 * math.sin(q), 0.24)), "Metal", raw=True, prof=[(0.29, 0), (0.2, 0.17)], seg=6)
        for t in (-30, 30):
            q = math.radians(t)
            m.add(label, dark, shape_disc, lp.place((3.02 * math.cos(q), cy + 3.02 * math.sin(q), 0.24)), "Metal", raw=True, prof=[(0.16, 0), (0, 0.14)], seg=5)
        # os ferrolhos, que saem do aro para o montante, e as setas de cima
        for y in (cy - 1.15, cy + 1.15):
            m.add(label, light, shape_turn, lp.place((3.0, y, 0), (0, 0, -90)), raw=True, prof=[(0.2, 0), (0.2, 0.95)], seg=6)
        for u in (0.95, 1.75, 2.55, 3.3):
            flat(m, label, dark, (u, cy + math.sqrt(max(0.0, 3.2 ** 2 - u * u)), 0), (u - 0.33, 9.35, 0), 0.2, 0.24)
        hinges(m, label, dark, (1.0, 8.4), 0.24, 0.6)
    m.both(draw)
    padlock(m, 3.05, 1.05, 0.62)
    m.pivot()
    return m


def portao5():
    """Ouro: a fechadura gigante, que é de mentira. Quem tranca é o cadeadinho."""
    _, H, body, light, dark = ores()[4]
    m = gate(5)

    def top(u):
        return round_top(u, 9.2, 11.2, 3.8)

    def draw(s):
        label = leaf(s)
        frame(m, label, body, 11.1, 9.5, (0.38, 2.75))
        m.sweep(label, body, [(u, top(u), 0) for u in (3.7, 3.2, 2.2, 1.1, 0.08)], 0.24, segments=4)
        for y, turned in ((0, 0), (0, 180)):  # os lingotes de baixo, dos dois lados
            for row in (0, 1):
                m.add(label, light if row else body, shape_stone, lp.place((1.92, 1.0 + 1.1 * row, 0), (0, turned, 0)), raw=True, w=3.2 - 0.3 * row, h=1.04, d=0.22, bev=0.18)
        for u in (1.05, 1.92, 2.78):
            rod(m, label, body, (u, 2.8, 0), (u, top(u), 0), 0.13, 4, material="")
            turn(m, label, light, (u, top(u) + 0.12, 0), [(0.13, 0), (0.26, 0.3), (0, 1.0)], 4)
        cy = 6.4
        plate = [(0.05, -2.3), (0.75, -2.1), (1.25, -1.5), (1.05, -0.6), (1.5, 0.35), (1.35, 1.35), (0.75, 1.95), (0.05, 2.15)]
        m.add(label, light, lp.shape_prism, lp.place((0, cy, 0)), outline=plate, depth=0.5, plane="XY")
        hole = [(0.07, -1.45), (0.62, -1.4), (0.36, -0.1), (0.68, 0.3), (0.66, 0.8), (0.38, 1.12), (0.07, 1.2)]
        m.add(label, dark, lp.shape_prism, lp.place((0, cy, 0)), outline=hole, depth=0.6, plane="XY")
        hinges(m, label, dark, (1.4, 8.6), 0.27, 0.7, material="")
    m.both(draw)
    padlock(m, 3.55, 1.0, 0.52, STEEL)
    m.pivot()
    return m


def portao6():
    """Esmeralda: os cristais em pé, presos numa cinta, com a gema lapidada partida no meio."""
    _, H, body, light, dark = ores()[5]
    m = gate(6, sharp=30)
    m.heavy = False

    def draw(s):
        label = leaf(s)
        for y in (1.7, 8.3):
            m.add(label, dark, shape_block, lp.place((0.1, y, 0), (0, 0, -90)), raw=True, w=0.36, d=0.34, prof=[(0, 0), (0, 3.75)], bottom=True)
        for k, (u, r, h) in enumerate(((0.42, 0.29, 10.9), (1.28, 0.27, 10.0), (2.14, 0.29, 10.5), (2.98, 0.26, 9.5), (3.62, 0.22, 10.0))):
            crystal(m, label, (body, light, body, body, body)[k], lp.place((u, 0.62, 0)), r, h - 0.6, 0.12, 6 if k < 4 else 5, 0.9, True)
        cy = 5.1
        for (w, h, c, z), tone in (((2.75, 2.5, 1.05, 0.62), dark), ((2.3, 2.05, 0.85, 0.86), body), ((1.35, 1.1, 0.5, 1.02), light)):
            m.add(label, tone, lp.shape_prism, lp.place((0, cy, 0)), outline=[(0.06, -h), (w - c, -h), (w, c - h), (w, h - c), (w - c, h), (0.06, h)], depth=z, plane="XY")
        hinges(m, label, dark, (1.7, 8.3), 0.27, 0.6, material="")
    m.both(draw)
    padlock(m, 2.15, 1.0, 0.56)
    m.pivot()
    return m


def portao7():
    """Rubi: um coração que se parte quando o portão abre."""
    _, H, body, light, dark = ores()[6]
    m = gate(7, sharp=38)
    m.heavy = False

    def draw(s):
        label = leaf(s)
        frame(m, label, dark, 11.6, 8.8, (0.38, 2.2))
        pts = [(3.66, 8.6), (3.35, 9.5), (2.35, 10.5), (0.8, 11.2), (0.2, 11.9)]
        m.sweep(label, dark, [(x, y, 0) for x, y in pts], [0.22, 0.22, 0.22, 0.2, 0.14], segments=4)
        drop(m, label, light, lp.place((0.34, 11.75, 0)), 0.27, 1.05, 5)
        # o coração: a moldura escura e o rubi facetado
        cy, k = 6.0, 3.05
        half = [(max(0.06, k * u), k * v) for u, v in HEART]
        m.add(label, dark, lp.shape_prism, lp.place((0, cy, 0)), outline=half, depth=0.44, plane="XY")
        inner = [(max(0.09, 0.84 * x), 0.84 * y + 0.03) for x, y in half]
        table = [(max(0.09, 0.5 * x), 0.5 * y + 0.1) for x, y in half]
        m.add(label, body, shape_facets, lp.place((0, cy, 0)), raw=True, rings=[(inner, 0.2), (table, 0.56)])
        cut = [(0.09, inner[0][1], 0.2), (0.09, table[0][1], 0.56), (0.09, table[-1][1], 0.56), (0.09, inner[-1][1], 0.2), (0.09, inner[-1][1], -0.2), (0.09, table[-1][1], -0.56), (0.09, table[0][1], -0.56),
               (0.09, inner[0][1], -0.2)]
        for u, y0, y1 in ((1.05, 2.3, 4.1), (1.92, 2.3, 4.9), (2.8, 2.3, 5.7), (1.05, 8.5, 11.0), (2.1, 8.5, 10.6), (3.0, 7.6, 9.8)):
            rod(m, label, dark, (u, y0, 0), (u, y1, 0), 0.13, 4, material="")
        for y in (0, 180):
            m.add(label, body, shape_facets, lp.place((1.92, 1.3, 0), (0, y, 0)), raw=True, rings=[([(1.55, -0.78), (1.55, 0.78), (-1.55, 0.78), (-1.55, -0.78)], 0.04), ([(0, 0)], 0.3)], back=False)
        hinges(m, label, dark, (1.2, 7.9), 0.24, 0.7, material="")
    m.both(draw)
    padlock(m, 4.7, 1.05, 0.68)
    m.pivot()
    return m


def portao8():
    """Diamante: o brilhante mascarado, partido no meio."""
    _, H, body, light, dark = ores()[7]
    m = gate(8, sharp=20)
    m.heavy = False

    def draw(s):
        label = leaf(s)
        for u, h, r in ((0.27, 10.9, 0.24), (3.6, 9.6, 0.26)):
            crystal(m, label, dark, lp.place((u, 0.7, 0)), r, h - 0.7, 0.12, 5, 1.0, True)
        for y in (1.2, 9.0):
            rod(m, label, dark, (0.2, y, 0), (3.6, y, 0), 0.2, 4, material="")
        for u, h in ((1.1, 10.4), (1.93, 9.9), (2.76, 10.1)):
            crystal(m, label, light, lp.place((u, 9.0, 0)), 0.22, h - 9.0 + 0.3, 0.6, 4)
        # o brilhante: a mesa, a coroa, a cintura e o pavilhão até a ponta
        cy, d = 5.6, 0.62
        T, C, R, P, A, B = (0.06, 2.5, 0.3), (2.0, 2.5, 0.3), (3.3, 1.0, 0.0), (0.06, -3.4, 0.1), (0.06, 1.0, d), (1.7, 1.0, d)
        def faces(color, rows):
            def draw_rows(bm):
                for sign in (1, -1):
                    for row in rows:
                        vs = [bm.verts.new((x, y, z * sign)) for x, y, z in row]
                        bm.faces.new(vs if sign > 0 else vs[::-1])
            m.add(label, color, draw_rows, lp.place((0, cy, 0)), raw=True)
        faces(light, [(T, A, B), (C, B, R)])
        faces(body, [(T, B, C), (A, P, B)])
        faces(dark, [(B, P, R)])
        m.add(label, body, lambda bm: [bm.faces.new([bm.verts.new((x, y + cy, z)) for x, y, z in row]) for row in (
            [(0.06, 2.5, 0.3), (2.0, 2.5, 0.3), (2.0, 2.5, -0.3), (0.06, 2.5, -0.3)], [(0.06, 2.5, 0.3), (0.06, 2.5, -0.3), (0.06, 1.0, -d), (0.06, -3.4, -0.1), (0.06, -3.4, 0.1), (0.06, 1.0, d)],
            [(2.0, 2.5, 0.3), (3.3, 1.0, 0.0), (2.0, 2.5, -0.3)], [(0.06, -3.4, 0.1), (0.06, -3.4, -0.1), (3.3, 1.0, 0.0)])], raw=True)
        # a máscara e o olho (um arregalado, o outro desconfiado)
        m.add(label, INK, lp.shape_prism, lp.place((0, cy + 0.72, 0)), outline=[(0.07, -0.42), (1.2, -0.62), (2.75, -0.3), (2.6, 0.5), (0.07, 0.42)], depth=2 * d + 0.16, plane="XY")
        m.add(label, light, shape_disc, lp.place((1.25, cy + 0.72, d + 0.07)), raw=True, prof=[(0.38, 0), (0.3, 0.08)], seg=8, sy=1.0 if s > 0 else 0.62)
        m.add(label, INK, shape_disc, lp.place((1.13, cy + 0.68, d + 0.14)), raw=True, prof=[(0.17, 0), (0, 0.06)], seg=6)
        hinges(m, label, dark, (0.6, 9.2), 0.26, 0.6, material="")
    m.both(draw)
    padlock(m, 4.3, 1.0, 0.7)
    m.pivot()
    return m


WALLS = [muralha1, muralha2, muralha3, muralha4, muralha5, muralha6, muralha7, muralha8]
GATES = [portao1, portao2, portao3, portao4, portao5, portao6, portao7, portao8]


def build():
    return [draw() for draw in WALLS + GATES]


if __name__ == "__main__":
    lp.run(build)
