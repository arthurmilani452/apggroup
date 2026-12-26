"""A casa por dentro, níveis 1 e 2 (CasaDentro1 e CasaDentro2): por fora é casinha, por dentro é o esconderijo do ladrão, um mundo só dele.
As medidas são as do Shared/HomeLayout.luau (o salão, o vão da porta, o palco do cofre e as faixas livres); a Pivot fica no meio do vão da
porta de entrada, no piso, e a sala vai para -Z. O cofre, a estante, os três pedestais e as pilhas de dinheiro vêm de fora.

  CasaDentro1, BARRACO MALANDRO: metade coberta de zinco, metade laje aberta para o pôr do sol, com o morro de casinhas coloridas dos dois
    lados. Cantos: a sala da gambiarra (colchão no palete, tevê com palha de aço), o mapa do golpe com barbante, o churrasco com piscininha
    e o caramelo dormindo no pneu, o posto do olheiro com a caixa d'água e o camarim dos disfarces.
  CasaDentro2, CASINHA DA VÓ: papel florido, piso de caquinho e o janelão azul para o quintal da mangueira carregada.

Regras do modelo:
  - as paredes, o teto e o céu têm só a face de dentro: a câmera do jogo passa por trás da parede e continua vendo o salão;
  - o que é cheio na parede da porta (batente, quadro, z maior que -1,2) tem Frente_ no nome: a tela esconde quando a câmera está atrás;
  - nada tem colisão (o piso e as paredes de verdade são do servidor);
  - o que se mexe é peça separada: Gira_<nome>, Balanca_<nome> e Pisca_<nome>, com o ponto e o eixo no spin_axes do models.json e no
    HomeLayout.Moves; o que acende é Neon_, o vidro é Vidro_, o céu pintado é Ceu_.

Rodar: python3 avenida/art/blender/build_all.py CasaDentroA"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon  # noqa: E402

LIMIT = 20000  # por cenário no jogo, com o lado de fora (só um aparece por vez, e só para quem está dentro)
DRAWN = 23000  # como desenhado, antes de o lighten tirar as faces que ninguém vê
X0, X1, Z0, Z1, H = -26.0, 26.0, -44.0, 0.0, 20.0  # HomeLayout.Room
DOOR_W, DOOR_H = 6.0, 8.5  # HomeLayout.Door
STAGE = (-9.0, 9.0, -43.5, -32.5, 0.8)  # HomeLayout.Stage

NEON, METAL, FABRIC, GLASS = "Neon", "Metal", "Fabric", "Glass"
rgb = lp.rgb
WHITE, CREAM, INK, DARK = rgb(250, 250, 246), rgb(250, 232, 196), rgb(34, 32, 42), rgb(62, 60, 72)
STEEL, GREY = rgb(196, 202, 212), rgb(142, 146, 156)
RED, YELLOW, GREEN = rgb(226, 56, 50), rgb(255, 204, 58), rgb(86, 184, 78)
TEAL, BLUE, PINK, ORANGE = rgb(44, 178, 172), rgb(44, 112, 206), rgb(255, 112, 150), rgb(255, 142, 50)
LWOOD, WOOD, DWOOD = rgb(224, 180, 120), rgb(172, 114, 66), rgb(112, 70, 46)
WARM = rgb(255, 206, 120)  # lâmpada acesa
NAVY, MINT, SKYBLUE, LEAF, CARD = rgb(52, 54, 116), rgb(136, 214, 200), rgb(160, 214, 236), rgb(48, 138, 78), rgb(206, 156, 100)


def dark(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def crisp(build):
    """A forma com as quinas acima de SHARP_ANGLE vivas. O modelo alisa até ORGANIC_ANGLE, para a bola e o torno de poucos lados
    parecerem redondos: sem isto as caixas chanfradas ficavam com a sombra manchada."""
    def made(bm, **kw):
        build(bm, **kw)
        bm.normal_update()
        for e in bm.edges:
            if e.calc_face_angle(math.pi) > lp.SHARP_ANGLE:
                e.smooth = False
    return made


def drum(bm, axis="Y", **kw):
    """O cilindro com o lado liso e as duas tampas planas."""
    lp.shape_cylinder(bm, axis=axis, **kw)
    bm.normal_update()
    way = "XYZ".index(axis)
    for f in bm.faces:
        if abs(f.normal[way]) > 0.99:
            for e in f.edges:
                e.smooth = False


class Kit:
    """Um pincel no frame de um móvel: as formas do lowpoly já no lugar dele."""

    def __init__(self, m, M=None):
        self.m, self.M = m, M if M is not None else Matrix.Identity(4)

    def at(self, pos=(0, 0, 0), rot=(0, 0, 0), k=None):
        return Kit(self.m, self.M @ lp.place(pos, rot, k))

    def spot(self, *p):
        return self.M @ Vector(p)

    def add(self, label, color, builder, local, mat, **kw):
        self.m.add(label, color, builder, self.M @ local, mat, **kw)

    def box(self, label, color, size, pos=(0, 0, 0), rot=(0, 0, 0), r=0.0, seg=1, mat=""):
        self.add(label, color, crisp(lp.shape_box), lp.place(pos, rot), mat, size=size, bevel=min(r, 0.45 * min(size)), segments=seg)

    def cyl(self, label, color, length, radius, pos=(0, 0, 0), rot=(0, 0, 0), axis="Y", r2=None, seg=10, bevel=0.0, mat=""):
        self.add(label, color, drum, lp.place(pos, rot), mat, length=length, radius=radius, radius2=r2, segments=seg,
                 axis=axis, bevel=bevel)

    def ball(self, label, color, radius, pos=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), seg=8, rings=5, mat=""):
        self.add(label, color, lp.shape_sphere, lp.place(pos, rot), mat, radius=radius, segments=seg, rings=rings, scale=scale)

    def blob(self, label, color, radius, pos=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), sub=2, lumps=0.0, seed=0, mat=""):
        self.add(label, color, lp.shape_blob, lp.place(pos, rot), mat, radius=radius, subdivisions=sub, scale=scale, lumps=lumps, seed=seed)

    def lathe(self, label, color, profile, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=12, mat=""):
        self.add(label, color, lp.shape_lathe, lp.place(pos, rot, scale), mat, profile=profile, segments=seg)

    def dome(self, label, color, radius, height=None, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=10, rings=2, mat=""):
        self.add(label, color, lp.shape_dome, lp.place(pos, rot, scale), mat, radius=radius, height=height, segments=seg, rings=rings)

    def torus(self, label, color, radius, tube, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, seg=16, tseg=6, mat=""):
        self.add(label, color, lp.shape_torus, lp.place(pos, rot, scale), mat, radius=radius, tube=tube, segments=seg, tube_segments=tseg)

    def tube(self, label, color, points, radius, seg=6, caps=1, mat=""):
        self.add(label, color, lp.shape_tube, Matrix.Identity(4), mat, points=points, radius=radius, segments=seg, cap_rings=caps)

    def wire(self, label, color, points, radius, seg=4, mat=""):
        self.add(label, color, lp.shape_sweep, Matrix.Identity(4), mat, points=points, radius=radius, segments=seg, caps=False)

    def prism(self, label, color, outline, depth, pos=(0, 0, 0), rot=(0, 0, 0), plane="XY", mat=""):
        self.add(label, color, crisp(lp.shape_prism), lp.place(pos, rot), mat, outline=outline, depth=depth, plane=plane)

    def slab(self, label, color, outline, depth, pos=(0, 0, 0), rot=(0, 0, 0), plane="XY", r=0.0, seg=1, mat=""):
        self.add(label, color, crisp(lp.shape_slab), lp.place(pos, rot), mat, outline=outline, depth=depth, plane=plane, bevel=r, segments=seg)

    def text(self, label, color, text, size, depth, pos=(0, 0, 0), rot=(0, 0, 0), mat=""):
        self.add(label, color, lp.shape_text, lp.place(pos, rot), mat, text=text, size=size, depth=depth)

    def faces(self, label, color, loops, mat=""):
        """Faces soltas, sem avesso: cada laço de pontos anti-horário para quem olha (a frente é a que o Roblox desenha)."""
        bm = bmesh.new()
        seen = {}

        def vert(p):
            q = self.M @ Vector(p)
            key = (round(q.x, 4), round(q.y, 4), round(q.z, 4))
            if key not in seen:
                seen[key] = bm.verts.new(q)
            return seen[key]

        for loop in loops:
            vs = [vert(p) for p in loop]
            if len(set(vs)) == len(vs):
                try:
                    bm.faces.new(vs)
                except ValueError:
                    pass  # a mesma face duas vezes
        bm.normal_update()
        mesh = bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        self.m.join(label, color, mat, mesh)

    def quad(self, label, color, w, h, pos=(0, 0, 0), rot=(0, 0, 0), mat=""):
        """Um retângulo de pé (w x h, centro em pos) que olha para +Z do móvel."""
        k = self.at(pos, rot)
        k.faces(label, color, [[(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]], mat)

    def flat(self, label, color, outline, y=0.0, mat=""):
        """Um desenho deitado no chão (pontos x, z), que olha para cima."""
        self.faces(label, color, [[(x, y, z) for x, z in ccw(outline)[::-1]]], mat)

    def decal(self, label, color, outline, z=0.0, mat=""):
        """Um desenho de pé (pontos x, y), que olha para +Z."""
        self.faces(label, color, [[(x, y, z) for x, y in ccw(outline)]], mat)


def ccw(points):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    return list(points) if area > 0 else list(points)[::-1]


def rect(w, h, cx=0.0, cy=0.0):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def soft(points, r, steps=3):
    return lp.rounded_outline(points, r, steps)


def oval(rx, ry, n=16, cx=0.0, cy=0.0, a0=0.0):
    return [(cx + rx * math.cos(a0 + 2 * math.pi * k / n), cy + ry * math.sin(a0 + 2 * math.pi * k / n)) for k in range(n)]


def sag(a, b, drop, n=8):
    """A curva de um fio pendurado entre dois pontos."""
    return [tuple(a[k] + (b[k] - a[k]) * i / n - (drop * 4 * (i / n) * (1 - i / n) if k == 1 else 0) for k in range(3)) for i in range(n + 1)]


def along(points, step, start=0.0):
    """Pontos a cada `step` ao longo de uma linha: [(ponto, direção)]."""
    out, left = [], start
    for a, b in zip(points, points[1:]):
        va, vb = Vector(a), Vector(b)
        size = (vb - va).length
        while left <= size:
            out.append((tuple(va.lerp(vb, left / size)), (vb - va).normalized()))
            left += step
        left -= size
    return out


# ---------------------------------------------------------------------------
# peças que os dois cenários usam
# ---------------------------------------------------------------------------

def sky(k, center, radius, sun_dir, bands, seg=28, tall=0.86, wobble=1.6, flat=False):
    """O céu pintado: uma bola em volta do salão, vista por dentro, com as cores em anéis em volta do sol (ou deitadas, com flat e sun_dir para baixo). bands = [(graus até onde vai, cor)]."""
    S = Vector(sun_dir).normalized()
    side = S.cross(Vector((0, 1, 0))).normalized()
    up = side.cross(S).normalized()
    C = Vector(center)

    def point(a, t, i):
        spread = 1 if flat else 1 + 0.6 * math.cos(t) ** 2 * max(0.0, 1 - a / 130.0)  # os anéis de perto do sol são deitados
        deg = a if a >= 180 else min(178.0, a * spread + (wobble * math.sin(3 * t + 1.7 * i) if 5 < a < 150 else 0))
        r = math.radians(deg)
        d = S * math.cos(r) + (side * math.cos(t) + up * math.sin(t)) * math.sin(r)
        return tuple(C + Vector((d.x * radius, d.y * radius * tall, d.z * radius)))

    before = None
    for i, (a, color) in enumerate(bands):
        ring = [point(a, 2 * math.pi * j / seg, i) for j in range(seg)]
        if before is None:
            loops = [[ring[j], ring[(j + 1) % seg], point(0, 0, 0)] for j in range(seg)]
        elif a >= 180:
            tip = point(180, 0, 0)
            loops = [[tip, before[(j + 1) % seg], before[j]] for j in range(seg)]
        else:
            loops = [[ring[j], ring[(j + 1) % seg], before[(j + 1) % seg], before[j]] for j in range(seg)]
        k.faces("Ceu", color, loops, NEON)
        before = ring


def cloud(k, color, center, at, w, h, seed, mat=NEON):
    """Nuvem de desenho: quatro bolas de tamanhos diferentes que se encostam, com a base quase reta; olha para o meio do salão."""
    rng = random.Random(seed)
    flip = 1 if seed % 2 else -1
    balls = sorted((flip * c * w, r * w * rng.uniform(0.92, 1.08)) for c, r in ((-0.36, 0.14), (-0.13, 0.225), (0.16, 0.18), (0.38, 0.12)))
    tall = h / max(r for _, r in balls)
    cuts = [180.0]  # os ângulos em que cada bola começa e acaba, no encontro com a vizinha
    for (a, ra), (b, rb) in zip(balls, balls[1:]):
        x = ((b * b - rb * rb) - (a * a - ra * ra)) / (2 * (b - a))
        cuts += [math.degrees(math.acos((x - a) / ra)), math.degrees(math.acos((x - b) / rb))]
    cuts.append(0.0)
    pts = []
    for i, (c, r) in enumerate(balls):
        a0, a1 = cuts[2 * i], cuts[2 * i + 1]
        n = max(2, round((a0 - a1) / 27))
        for j in range(1 if i else 0, n + 1):
            t = math.radians(a0 + (a1 - a0) * j / n)
            pts.append((c + r * math.cos(t), r * math.sin(t) * tall))
    pts += [(pts[-1][0] - w * 0.09, -h * 0.13), (pts[0][0] + w * 0.09, -h * 0.13)]
    A, C = Vector(at), Vector(center)
    k.at(at, (0, math.degrees(math.atan2(C.x - A.x, C.z - A.z)), 0)).decal("Ceu", color, pts, mat=mat)


def bulbs(k, points, step, start=0.6, wire=INK, glow=(WARM,), r=0.24, thick=0.045, label="Neon"):
    """Varal de lâmpadas: o fio e uma lâmpada redonda acesa a cada step."""
    k.wire("Fio", wire, points, thick, seg=3)
    for i, (p, _) in enumerate(along(points, step, start)):
        k.lathe(label, glow[i % len(glow)], [(0.0, -0.78), (r, -0.46), (0.0, -0.02)], pos=p, seg=4, mat=NEON)


def flags(k, points, step, colors, w=0.95, h=1.25):
    """Bandeirinhas de festa junina, com o rabinho cortado, dos dois lados."""
    k.wire("Fio", CREAM, points, 0.035, seg=3)
    for i, (p, d) in enumerate(along(points, step, step * 0.6)):
        yaw = math.degrees(math.atan2(-d.z, d.x))
        q = k.at(p, (0, yaw, 0))
        shape = [(-w / 2, 0), (-w / 2, -h), (0, -h * 0.68), (w / 2, -h), (w / 2, 0)]
        a = [[(*shape[0], 0), (*shape[1], 0), (*shape[2], 0)], [(*shape[0], 0), (*shape[2], 0), (*shape[4], 0)], [(*shape[4], 0), (*shape[2], 0), (*shape[3], 0)]]
        q.faces("Bandeirinha", colors[i % len(colors)], a + [t[::-1] for t in a])


def wavy(k, label, color, w, l, waves=6, amp=0.2, mat=METAL, valley=None):
    """Folha de telha (zinco): w de largura (x), l de comprimento (z), a frente para baixo (-Y). Crista e vale chatos: a rampa no meio guarda o
    sombreado das ondas quando o simplify.py junta o que é reto. valley: a cor da crista, para a folha acesa, que não tem sombra."""
    n = waves * 4
    xs = [(-w / 2 + w * i / n, amp * (1 if i % 4 in (1, 2) else -1)) for i in range(n + 1)]
    loops = [[(a[0], a[1], l / 2), (a[0], a[1], -l / 2), (b[0], b[1], -l / 2), (b[0], b[1], l / 2)] for a, b in zip(xs, xs[1:])]
    k.faces(label, color, [q for i, q in enumerate(loops) if valley is None or i % 4 != 1], mat)
    if valley is not None:
        k.faces(label, valley, loops[1::4], mat)


WALLS = {"right": ((X1, 0, 0), (0, -90, 0)), "left": ((X0, 0, 0), (0, 90, 0)), "front": ((0, 0, Z1), (0, 180, 0)), "back": ((0, 0, Z0), (0, 0, 0))}


def wall(k, side):
    """O frame de uma parede: x ao longo dela, y para cima, +z para dentro do salão. A direita: x = z do salão; a esquerda: x = -z; a da
    porta: x = -x; a do fundo: x = x."""
    return k.at(*WALLS[side])


# ---------------------------------------------------------------------------
# CENÁRIO 1: BARRACO MALANDRO
# ---------------------------------------------------------------------------
BRICK, BRICK_D, BRICK_L, MORTAR = rgb(208, 104, 64), rgb(178, 82, 54), rgb(232, 136, 88), rgb(202, 184, 162)
ZINC, ZINC_BLUE, RUST = rgb(170, 180, 192), rgb(74, 132, 184), rgb(188, 106, 64)
FLOOR, FLOOR_LINE = rgb(92, 168, 160), rgb(66, 134, 132)
SLAB, SLAB_L, SLAB_D = rgb(182, 176, 168), rgb(206, 200, 190), rgb(146, 142, 140)
PAINT, PAINT_D = rgb(58, 186, 176), rgb(40, 150, 146)
ROOF_Z = -26.5  # onde acaba o zinco e começa a laje aberta
WALL_LOW = 5.0  # a mureta da laje
SUN = (2.0, 7.0, -128.0)  # o sol se pondo atrás do cofre: a claridade é a coroa dele e a placa fica no céu mais escuro

SUNSET = [(3.0, rgb(255, 222, 140)), (4.4, rgb(214, 146, 58)), (7.2, rgb(178, 104, 38)), (11, rgb(162, 80, 36)), (16, rgb(148, 62, 42)),
          (23, rgb(134, 50, 52)), (32, rgb(116, 40, 62)), (43, rgb(96, 34, 72)), (56, rgb(76, 30, 78)), (73, rgb(56, 28, 78)), (180, rgb(38, 26, 70))]
GLOW = [c for _, c in SUNSET]


def bricks(k, u0, u1, y0, y1, ends=None, skip=None, step=2.7, pitch=1.25, seed=1, tones=10, out=0.16):
    """Tijolo aparente: a massa atrás e, na frente dela, uma fiada por vez com as beiras chanfradas; ends(j) dá onde a fiada j acaba
    (o dente da parede sem terminar) e skip(u, y) diz onde o reboco cobre."""
    rng = random.Random(seed)
    rows = int(round((y1 - y0) / pitch))
    b, gap = 0.11, 0.1
    strips, joints, sides, back = [], [], [], []
    free = []
    for j in range(rows):
        a, c = (u0, u1) if ends is None else ends(j)
        ya, yb = y0 + j * pitch + gap / 2, y0 + (j + 1) * pitch - gap / 2
        ym = (ya + yb) / 2
        # os pedaços da fiada que aparecem
        n = max(1, int((c - a) / 0.9))
        runs, start = [], None
        for i in range(n):
            u = a + (c - a) * (i + 0.5) / n
            hide = skip is not None and skip(u, ym) and skip(u, ya) and skip(u, yb)
            if not hide and start is None:
                start = a + (c - a) * i / n
            if hide and start is not None:
                runs.append((start, a + (c - a) * i / n))
                start = None
        if start is not None:
            runs.append((start, c))
        back.append([(a, ya - gap / 2, 0), (c, ya - gap / 2, 0), (c, yb + gap / 2, 0), (a, yb + gap / 2, 0)])
        for p, q in runs:
            strips += [[(p, ya, 0), (q, ya, 0), (q, ya + b, out), (p, ya + b, out)], [(p, ya + b, out), (q, ya + b, out), (q, yb - b, out), (p, yb - b, out)],
                       [(p, yb - b, out), (q, yb - b, out), (q, yb, 0), (p, yb, 0)]]
            for u, s in ((p, -1), (q, 1)):  # a cabeça da fiada
                f = [(u, ya, -0.3), (u, ya, 0), (u, ya + b, out), (u, yb - b, out), (u, yb, 0), (u, yb, -0.3)]
                sides.append(f[::-1] if s < 0 else f)
            u = u0 + (step / 2 if j % 2 else 0) + step
            while u < u1:
                if p + 0.3 < u < q - 0.3:
                    joints.append([(u - 0.06, ya + b * 0.6, out + 0.012), (u + 0.06, ya + b * 0.6, out + 0.012), (u + 0.06, yb - b * 0.6, out + 0.012), (u - 0.06, yb - b * 0.6, out + 0.012)])
                    if p < u + step < q:
                        free.append((u, ya, yb))
                u += step
    k.faces("Massa", MORTAR, back)
    k.faces("Tijolo", BRICK, strips + [f if True else f for f in sides])
    k.faces("Massa", MORTAR, joints)
    rng.shuffle(free)
    for i, (u, ya, yb) in enumerate(free[:tones]):  # um ou outro tijolo de outra fornada, um pouco para fora
        lump(k, "Tijolo", BRICK_L if i % 2 else BRICK_D, u + 0.06, u + step - 0.06, ya, yb, 0.0, out + 0.1, b)


def lump(k, label, color, xa, xb, ya, yb, z0, z1, b, mat=""):
    """Almofada: a frente e as quatro beiras chanfradas, sem o fundo (10 triângulos)."""
    o = [(xa, ya, z0), (xb, ya, z0), (xb, yb, z0), (xa, yb, z0)]
    f = [(xa + b, ya + b, z1), (xb - b, ya + b, z1), (xb - b, yb - b, z1), (xa + b, yb - b, z1)]
    k.faces(label, color, [f] + [[o[i], o[(i + 1) % 4], f[(i + 1) % 4], f[i]] for i in range(4)], mat)


def patch(k, color, points, w=0.3, depth=0.16, r=0.8, label="Reboco", inset=None, steps=2):
    """Pedaço de reboco ou de tinta em cima do tijolo, de borda redonda."""
    if color == CREAM:  # a massa que aparece na beira: sem chanfro
        k.prism(label, color, soft(points, r, 1), depth, pos=(0, 0, w))
    else:
        k.slab(label, color, soft(points, r, steps), depth, pos=(0, 0, w), r=0.05)


def inside(points):
    n = len(points)

    def test(x, y):
        hit = False
        for i in range(n):
            (xa, ya), (xb, yb) = points[i], points[i - 1]
            if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
                hit = not hit
        return hit
    return test


def log(k, a, b, r, seed=0, color=WOOD, label="Tora", seg=7):
    """Tora de eucalipto, um pouco torta, com as pontas claras."""
    rng = random.Random(seed)
    va, vb = Vector(a), Vector(b)
    pts = [tuple(va.lerp(vb, t) + (Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * r * 0.35 if 0 < t < 1 else Vector((0, 0, 0)))) for t in (0, 0.3, 0.65, 1)]
    k.add(label, color, lp.shape_sweep, Matrix.Identity(4), "", points=pts, radius=[r, r * 1.05, r * 0.95, r * 0.9], segments=seg, caps=True)
    return pts


def favela(k):
    """Lá fora: o céu do fim de tarde, o mar entre os morros e as casinhas empilhadas dos dois lados."""
    center = (0.0, 5.0, -30.0)
    S = Vector(SUN) - Vector(center)
    sky(k, center, 104.0, S, SUNSET)
    for at_, w, h, c, s in (((-46, 40, -112), 34, 6.5, GLOW[3], 1), ((44, 47, -110), 30, 5.5, GLOW[4], 2), ((-20, 54, -112), 24, 4.2, GLOW[5], 3),
                            ((26, 33, -122), 22, 3.4, GLOW[2], 4), ((-78, 50, -80), 28, 6, GLOW[6], 5), ((80, 44, -78), 26, 5.5, GLOW[6], 6)):
        cloud(k, c, center, at_, w, h, s)
    # as montanhas de longe (a do pão de açúcar) e o mar com o rastro do sol
    far = [(-100, -24), (100, -24), (100, 12), (82, 17), (66, 9), (52, 12), (40, 5), (30, 7.5), (24, 3.5), (-4, 1.5), (-9, 5), (-12, 13), (-15.5, 17.5), (-19, 17), (-22, 9), (-26, 4),
           (-36, 6), (-48, 13), (-62, 10), (-78, 18), (-100, 14)]
    k.at((0, 0, -124)).decal("Ceu", GLOW[8], soft(far, 3.0, 2), mat=NEON)
    near = [(-90, -26), (90, -26), (90, 6), (64, 3), (46, -3), (30, -7), (-26, -8), (-44, -2), (-62, 4), (-90, 8)]
    k.at((0, 0, -118)).decal("Ceu", GLOW[9], soft(near, 4.0, 2), mat=NEON)
    k.flat("Ceu", GLOW[5], [(-70, -118), (70, -118), (70, -60), (-70, -60)], y=-15.5, mat=NEON)
    for i, (w, z) in enumerate(((15, -116), (11, -110), (13, -104), (8, -98), (9, -92), (5, -86))):
        k.flat("Ceu", GLOW[1], soft(rect(w, 2.0, 4 + (i % 2) * 1.6, z), 0.9, 2), y=-15.35, mat=NEON)

    # o chão dos morros: sobe para os lados e para o fundo
    def ground(x, z):
        return -13.5 + 0.86 * max(0.0, abs(x) - 9) ** 1.03 + 0.10 * max(0.0, -z - 50)
    earth = rgb(112, 78, 74)
    us, vs = (6, 14, 27.5, 38, 52, 70, 92), (8, -10, -28, -44.6, -56, -70, -86, -104)
    for s in (-1, 1):
        loops = []
        for a, b in zip(us, us[1:]):
            for c, d in zip(vs, vs[1:]):
                if a >= 27.5 or c <= -44.6:  # do lado do salão o morro começa depois da parede
                    q = [(s * a, ground(a, c), c), (s * b, ground(b, c), c), (s * b, ground(b, d), d), (s * a, ground(a, d), d)]
                    loops.append(q if s > 0 else q[::-1])
        k.faces("Morro", earth, loops)

    walls = [YELLOW, RED, TEAL, GREEN, ORANGE, PINK, CREAM, BRICK, BLUE, PAINT]
    rng = random.Random(29)
    lit = rgb(236, 172, 70)

    def house(x, z, w, h, d, c, near_=False):
        s = 1 if x > 0 else -1
        y = ground(x, z)
        yaw = -s * (rng.uniform(40, 54) if near_ else rng.uniform(2, 16))
        q = k.at((x, y, z), (0, yaw, 0))
        deep = 5.0  # a casa entra no barranco
        q.faces("Casinha", c, [[(-w / 2, -deep, d / 2), (w / 2, -deep, d / 2), (w / 2, h, d / 2), (-w / 2, h, d / 2)],
                               [(-w / 2, -deep, -d / 2), (-w / 2, -deep, d / 2), (-w / 2, h, d / 2), (-w / 2, h, -d / 2)] if s > 0 else
                               [(w / 2, -deep, d / 2), (w / 2, -deep, -d / 2), (w / 2, h, -d / 2), (w / 2, h, d / 2)]])
        roof = [SLAB, SLAB_L, RUST, SLAB_L][rng.randrange(4)]
        q.box("Laje", roof, (w + 0.7, 0.45, d + 0.7), pos=(0, h + 0.2, 0))
        floors = 2 if h > 6 else 1
        for f in range(floors):
            yy = h * (f + 0.55) / floors
            for u in ((-w * 0.25, w * 0.25) if w > 4.6 else (0,)):
                on = rng.random() < 0.6
                q.quad("Moldura", WHITE, 1.55, 1.75, pos=(u, yy, d / 2 + 0.05))
                q.quad("Neon" if on else "Janela", lit if on else NAVY, 1.15, 1.35, pos=(u, yy, d / 2 + 0.1), mat=NEON if on else "")
        return q, h

    spots = []
    for z, xs, size in ((-54, (15, 22, 29.5, 37.5, 46), 5.6), (-64, (14, 21.5, 29, 37, 45, 54), 5.8), (-75, (17, 25, 33, 41.5, 50, 60), 6.2), (-87, (20, 29, 38, 48, 58, 69), 6.8)):
        for s in (-1, 1):
            for x in xs:
                w, h = size * rng.uniform(0.85, 1.2), size * rng.choice((0.8, 0.95, 1.35))
                q, hh = house(s * (x + rng.uniform(-1, 1)), z + rng.uniform(-1.5, 1.5), w, h, size, walls[rng.randrange(len(walls))])
                spots.append((q, hh, w, z))
    for z, x in ((-45.5, 31.5), (-37, 33), (-38, 42), (-28, 43), (-17, 41), (-33, 54), (-20, 56)):  # as do lado da laje
        for s in (-1, 1):
            house(s * x, z, 6.5, 6.4, 7, walls[rng.randrange(len(walls))], near_=True)  # estas olham para a laje
    for i, (q, hh, w, z) in enumerate(spots):
        if i % 4 == 1:
            q.lathe("Caixa", BLUE, [(0.95, 0), (1.3, 1.4), (0.0, 1.95)], pos=(w * 0.18, hh + 0.4, 0), seg=8)
        elif i % 5 == 3:
            x, y = -w * 0.2, hh + 0.4
            q.wire("Antena", INK, [(x, y, 0), (x, y + 2.7, 0)], 0.1, seg=3)
            for t in (0.0, 0.5, 1.0):
                q.wire("Antena", INK, [(x - 0.95 + t * 0.35, y + 1.5 + t, 0), (x + 0.95 - t * 0.35, y + 1.5 + t, 0)], 0.08, seg=3)
    for x, z, r, seed in ((-27, -50, 2.6, 1), (33, -59, 3.0, 2), (-44, -70, 3.4, 3), (19, -70, 2.6, 4), (43, -48, 2.8, 5), (-17, -60, 2.2, 6)):
        k.blob("Mato", GREEN, r, pos=(x, ground(x, z) + r * 1.5, z), scale=(1.15, 0.95, 1), sub=2, lumps=0.1, seed=seed)
        k.cyl("Tora", WOOD, r * 2.2, 0.35, pos=(x, ground(x, z) + r * 0.3, z), seg=5)
    for i in range(13):  # a escadaria que desce o morro
        x = -13.5 - 1.5 * i
        k.box("Degrau", SLAB_L, (2.0, 0.5, 2.6), pos=(x, ground(x, 0) + 1.0, -49.5 - 0.35 * i))
    # a pipa, com a rabiola, e a linha até a laje de quem solta
    m = k.m
    m.spin("Balanca_Pipa", (-7.5, 22.0, -58), (0, 0, 1))
    q = k.at((-7.5, 22.0, -58), (0, 0, 24), 1.3)
    for c, tri in ((RED, [(0, 1.9), (-1.35, 0.35), (0, 0.35)]), (YELLOW, [(0, 1.9), (0, 0.35), (1.35, 0.35)]), (BLUE, [(-1.35, 0.35), (0, -1.9), (0, 0.35)]), (RED, [(0, 0.35), (0, -1.9), (1.35, 0.35)])):
        q.decal("Balanca_Pipa", c, tri)
    tail = [(0, -1.9, 0), (0.5, -3.0, 0), (-0.2, -4.2, 0), (0.6, -5.4, 0), (0.0, -6.6, 0)]
    q.wire("Balanca_Pipa", YELLOW, tail, 0.05, seg=3)
    for i, (px, py, _) in enumerate(tail[1:]):
        q.decal("Balanca_Pipa", (YELLOW, RED, BLUE, RED)[i], [(px - 0.6, py + 0.35), (px, py), (px - 0.6, py - 0.35)])
        q.decal("Balanca_Pipa", (YELLOW, RED, BLUE, RED)[i], [(px + 0.6, py + 0.35), (px, py), (px + 0.6, py - 0.35)])
    # o bondinho: o cabo de um morro ao outro, na frente do sol
    cable = sag((-52, 35, -68), (52, 35, -68), 9.0, 14)
    k.wire("Fio", INK, cable, 0.16, seg=3)
    for n_, (x, c) in enumerate(((-21.0, RED), (13.5, YELLOW))):
        y = next(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in zip(cable, cable[1:]) if a[0] <= x <= b[0])
        label = "Balanca_Bondinho%d" % (n_ + 1)
        m.spin(label, (x, y, -68), (0, 0, 1))
        q = k.at((x, y - 4.9, -68), (0, 8, 0), 1.35)
        q.box(label, INK, (0.3, 2.6, 0.3), pos=(0, 2.7, 0))
        q.box(label, c, (4.6, 3.0, 3.2), r=0.7, seg=2)
        for wx in (-1.35, 0, 1.35):
            q.quad(label, WARM, 1.05, 1.2, pos=(wx, 0.35, 1.62), mat=NEON)
    return spots, ground


FONT = os.path.join(HERE, "..", "capa", "Bangers-Regular.ttf")


def slim(points, tol):
    """Um contorno fechado com menos pontos (Douglas-Peucker): fica quem se afasta da reta mais que tol."""
    def cut(run):
        (xa, ya), (xb, yb) = run[0], run[-1]
        size = math.hypot(xb - xa, yb - ya) or 1e-9
        far_, at_ = 0.0, 0
        for i, (x, y) in enumerate(run[1:-1], 1):
            d = abs((xb - xa) * (y - ya) - (yb - ya) * (x - xa)) / size if size > 1e-6 else math.hypot(x - xa, y - ya)
            if d > far_:
                far_, at_ = d, i
        return cut(run[:at_ + 1])[:-1] + cut(run[at_:]) if far_ > tol else [run[0], run[-1]]

    n = len(points)
    if n < 5:
        return points
    # os dois pontos mais distantes um do outro abrem o contorno em duas metades
    i = max(range(n), key=lambda t: math.dist(points[t], points[0]))
    out = cut(points[:i + 1])[:-1] + cut(points[i:] + points[:1])[:-1]
    return out if len(out) > 2 else points


def letters(k, label, color, text, size, pos=(0, 0, 0), rot=(0, 0, 0), mat="", tol=0.011, bold=0.0):
    """Letras pintadas: só a face da frente (olha para +Z), sem espessura; bold engorda a letra (o contorno de uma placa)."""
    curve = bpy.data.curves.new("letras", "FONT")
    curve.font = bpy.data.fonts.load(FONT, check_existing=True)
    curve.body, curve.size, curve.resolution_u, curve.offset = text, size, 2, bold
    curve.align_x, curve.align_y = "CENTER", "CENTER"
    obj = bpy.data.objects.new("letras", curve)
    bpy.context.scene.collection.objects.link(obj)
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    # o contorno da fonte tem pontos demais para uma letra pintada: refaz as faces com o contorno simplificado
    uses, near = {}, {}
    for p in mesh.polygons:
        for e in p.edge_keys:
            uses[e] = uses.get(e, 0) + 1
    for (i, j), n in uses.items():
        if n == 1:
            near.setdefault(i, []).append(j)
            near.setdefault(j, []).append(i)
    owner = list(range(len(mesh.vertices)))

    def root(i):
        while owner[i] != i:
            i = owner[i]
        return i
    for p in mesh.polygons:
        for i in p.vertices[1:]:
            owner[root(i)] = root(p.vertices[0])
    glyphs, seen = {}, set()  # a letra (o pedaço ligado) -> os contornos dela, o de fora e os buracos
    for start in near:
        if start in seen:
            continue
        ring, last, now = [], None, start
        while now not in seen:
            seen.add(now)
            ring.append(tuple(mesh.vertices[now].co[:2]))
            last, now = now, next((t for t in near[now] if t != last and t not in seen), now)
        if len(ring) > 2:
            glyphs.setdefault(root(start), []).append([Vector((x, y, 0)) for x, y in slim(ring, tol * size)])
    loops = []
    for rings in glyphs.values():
        points = [v for ring in rings for v in ring]
        for tri in tessellate_polygon(rings):
            p, q, r = (points[t] for t in tri)
            area = (q - p).cross(r - p).z
            if abs(area) > 1e-7:
                loops.append([tuple(v) for v in ((p, q, r) if area > 0 else (p, r, q))])
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(mesh)
    k.at(pos, rot).faces(label, color, loops, mat)


def shell(k):
    """O salão: vermelhão no chão da parte coberta, cimento na laje, tijolo aparente com reboco pintado, o zinco e as toras."""
    seam = ROOF_Z - 0.6
    k.flat("Cimento", FLOOR, [(X0, seam), (X1, seam), (X1, Z1), (X0, Z1)])
    k.flat("Laje", SLAB, [(X0, Z0 - 1), (X1, Z0 - 1), (X1, seam), (X0, seam)])
    k.box("Soleira", SLAB_L, (52, 0.16, 1.0), pos=(0, 0.02, seam), r=0.07)
    for i in range(12):
        k.flat("Junta", FLOOR_LINE, rect(0.09, -seam, -22 + 4 * i, seam / 2), y=0.02)
    for i in range(6):
        k.flat("Junta", FLOOR_LINE, rect(52, 0.09, 0, -3.4 - 4 * i), y=0.02)
    for x in (-17.4, 17.4):
        k.flat("JuntaLaje", GREY, rect(0.1, 17, x, -35.5), y=0.02)
    k.flat("JuntaLaje", GREY, rect(52, 0.1, 0, -31.2), y=0.02)

    # a amarelinha: o caminho de giz que começa à direita de quem entra (no meio, o boneco tapava) e acaba no cofre, que é o CÉU
    chalk = rgb(255, 236, 214)
    g = k.at((0.6, 0, -28.6), (0, 16, 0))
    def square(x, z, w, d, c=chalk):
        for cx, cz, a, b in ((x, z - d / 2, w, 0.17), (x, z + d / 2, w, 0.17), (x - w / 2, z, 0.17, d), (x + w / 2, z, 0.17, d)):
            g.flat("Giz", c, rect(a + 0.1, b, cx, cz), y=0.035)
    z, n = 20.0, 1
    for pair in (0, 1, 0, 1, 0, 1, 0):
        for x in ((-1.35, 1.35) if pair else (0,)):
            square(x, z, 2.5, 2.4)
            letters(g, "Giz", chalk, str(n), 1.9, pos=(x, 0.04, z), rot=(-90, 0, 0))
            n += 1
        z -= 2.55
    ceu = [(3.6 * math.cos(math.radians(a)), 2.2 + 4.2 * math.sin(math.radians(a))) for a in range(180, 361, 20)]
    ring = ceu + [(3.6, 3.0), (-3.6, 3.0)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        va, vb = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
        d = (vb - va).normalized()
        o = Vector((d.z, 0, -d.x)) * 0.1
        g.faces("GizOuro", YELLOW, [[tuple(p + Vector((0, 0.1, 0))) for p in q] for q in ([va + o, vb + o, vb - o, va - o], [va - o, vb - o, vb + o, va + o])])
    letters(g, "GizOuro", YELLOW, "CÉU", 2.7, pos=(0, 0.1, 0.5), rot=(-90, 0, 0))

    # paredes: a da direita e a da esquerda acabam em dente de tijolo; a mureta dá a volta na laje
    def ends(sign):
        def f(j):
            tail = 44.0 if j < 4 else 27.0 + max(0, 13 - j) * 0.62 + (0.75 if j % 2 else 0)
            return (-tail, 0.0) if sign > 0 else (0.0, tail)
        return f
    left = [(1.5, -1), (26.0, -1), (25.4, 6.5), (26.6, 10.5), (24.6, 14.2), (17, 14.8), (12, 16.4), (5, 15.6), (1.6, 16.8)]
    lt = inside([(3, -2), (24.4, -2), (24.4, 13), (13, 14), (3, 14.6)])
    w = wall(k, "left")
    bricks(w, 0, 44, 0, 20, ends=ends(-1), skip=lt, seed=3)
    patch(w, CREAM, [(x + (0.7 if x > 13 else -0.6), y + 0.8) for x, y in left], w=0.2, depth=0.14, r=1.4)
    patch(w, PAINT, left, w=0.27, depth=0.16, r=1.4)
    w.slab("Barrado", PAINT_D, soft([(1.4, -1), (26.1, -1), (25.8, 3.0), (1.5, 3.3)], 0.5, 2), 0.1, pos=(0, 0, 0.36), r=0.03)
    right = [(-12.6, -1), (-0.9, -1), (-1.3, 6), (-0.6, 10.6), (-1.5, 15.2), (-6.4, 14.7), (-11.4, 15.7), (-13.0, 9.6), (-12.0, 4.6)]
    rt = inside([(-11.7, -2), (0.4, -2), (0.4, 14), (-6.4, 13.5), (-10.8, 14.5), (-11.9, 9.6), (-11.0, 4.6)])
    w = wall(k, "right")
    bricks(w, -44, 0, 0, 20, ends=ends(1), skip=rt, seed=7)
    patch(w, CREAM, [(x + (0.4 if x > -6 else -0.6), y + 0.7) for x, y in right], w=0.2, depth=0.14, r=1.2)
    patch(w, YELLOW, right, w=0.27, depth=0.16, r=1.2)
    bricks(k.at((0, 0, Z0)), -26, 26, 0, 5, seed=11, skip=lambda x, y: abs(x) < 7.6)
    # a parede da porta: barrado de duas cores, como em casa de bairro
    f = wall(k, "front")
    for a, b in ((-26, -3.7), (3.7, 26)):
        f.faces("Parede", PAINT, [[(a, 3.4, 0), (b, 3.4, 0), (b, 20, 0), (a, 20, 0)]])
        f.faces("Barrado", PAINT_D, [[(a, 0, 0.02), (b, 0, 0.02), (b, 3.4, 0.02), (a, 3.4, 0.02)]])
        f.faces("Faixa", CREAM, [[(a, 3.3, 0.04), (b, 3.3, 0.04), (b, 3.6, 0.04), (a, 3.6, 0.04)]])
    f.faces("Parede", PAINT, [[(-3.7, 9.2, 0), (3.7, 9.2, 0), (3.7, 20, 0), (-3.7, 20, 0)]])
    letters(f, "Giz", WHITE, "SÓ VOLTE RICO", 2.5, pos=(0, 12.0, 0.05), rot=(0, 0, 2), tol=0.016)
    for x, y, r_, c in ((-8.2, 7.2, 5, PINK), (-13.2, 6.9, -4, YELLOW), (8.6, 7.1, -5, ORANGE)):  # os procurados
        q = f.at((x, y, 0.05), (0, 0, r_))
        q.decal("Papel", CREAM, rect(3.4, 4.6))
        q.decal("Papel", c, rect(2.7, 2.6, 0, 0.1), 0.02)
        q.decal("Papel", INK, oval(0.72, 0.8, 10, 0, 0.45), 0.04)
        q.decal("Papel", INK, [(-1.15, -1.2), (1.15, -1.2), (0.85, -0.35), (-0.85, -0.35)], 0.04)
        q.decal("Papel", WHITE, rect(1.1, 0.26, 0, 0.55), 0.06)
        q.decal("Papel", RED, rect(2.7, 0.5, 0, 1.85), 0.02)
        q.decal("Papel", INK, rect(2.2, 0.26, 0, -1.75), 0.02)
    frame = [(-3.35, 0), (-3.35, 8.85), (3.35, 8.85), (3.35, 0)]
    for a, b in zip(frame, frame[1:]):
        k.m.separate("Frente_Batente") if "Frente_Batente" not in k.m.own else None
        f.box("Frente_Batente", DWOOD, (abs(b[0] - a[0]) + 0.7, abs(b[1] - a[1]) + 0.7 if a[1] != b[1] else 0.7, 0.5), pos=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.1), r=0.16)

    # o zinco: folhas de cores diferentes, uma delas transparente, por onde entra a luz
    tones = [ZINC, RUST, ZINC, ZINC_BLUE, ZINC, ZINC_BLUE, ZINC, "luz", RUST, ZINC]
    for row, (za, zb) in enumerate(((0.4, -14.0), (-13.4, ROOF_Z - 0.9))):
        for i in range(5):
            c = tones[row * 5 + i]
            zz = zb - (0.9 * ((i * 7) % 3) if row else 0)
            mid, size = (za + zz) / 2, za - zz
            y = 18.75 + 1.25 * (-mid / 27.0) - row * 0.05 + 0.1 * (i % 2)
            q = k.at((-20.8 + 10.4 * i, y, mid), (2.7, 0, 0))
            if c == "luz":
                wavy(q, "Neon", GLOW[4], 10.6, size, waves=6, amp=0.17, mat=NEON, valley=rgb(214, 84, 30))
            else:
                wavy(q, "Zinco", c, 10.6, size, waves=6, amp=0.17)
    for i, z in enumerate((-2.2, -10.2, -18.2, -26.2)):
        log(k, (-26.2, 18.0 - z * 0.044, z), (26.2, 18.1 - z * 0.044, z), 0.42, seed=i)
    for i, x in enumerate((-13, 13)):
        log(k, (x, 17.6, 0), (x, 18.9, ROOF_Z - 1.4), 0.3, seed=9 + i, color=DWOOD)
    for i, x in enumerate((-25.75, 25.75)):
        log(k, (x, 0, -26.4), (x * 0.99, 18.9, -26.3), 0.5, seed=20 + i)


def laje(k):
    """A mureta da laje: a capa de cimento, as colunas esperando o segundo andar, com vergalhão e garrafa na ponta, e as plantas em lata."""
    k.box("Capa", SLAB_L, (53.4, 0.5, 1.3), pos=(0, 5.2, Z0 - 0.35), r=0.14)
    for s in (-1, 1):
        k.box("Capa", SLAB_L, (1.3, 0.5, 11.6), pos=(s * 26.35, 5.2, -38.6), r=0.14)
    pet = [MINT, SKYBLUE]
    for i, (x, h) in enumerate(((-26.2, 8.6), (-11.2, 9.6), (11.2, 9.6), (26.2, 8.6))):
        k.box("Coluna", SLAB, (1.5, h, 1.5), pos=(x, h / 2, Z0 - 0.2), r=0.12)
        for j, (dx, dz) in enumerate(((-0.42, -0.42), (0.42, -0.42), (0.42, 0.42), (-0.42, 0.42))):
            top = h + (2.0, 1.4, 2.3, 1.2)[(j + i) % 4]
            k.wire("Vergalhao", RUST, [(x + dx, h - 0.2, Z0 - 0.2 + dz), (x + dx, top, Z0 - 0.2 + dz)], 0.1, seg=3)
            if j % 2 == i % 2:
                k.lathe("Garrafa", pet[(i + j // 2) % 2], [(0.13, -0.42), (0.31, 0.05), (0.31, 0.72), (0.0, 0.84)], pos=(x + dx, top - 0.35, Z0 - 0.2 + dz), seg=6)
    for x, z, c, seed in ((-18.6, Z0 - 0.35, RED, 1), (-14.6, Z0 - 0.35, YELLOW, 2), (16.2, Z0 - 0.35, BLUE, 3), (26.35, -34.6, PINK, 4), (-26.35, -36.2, WHITE, 5)):
        can_plant(k.at((x, 5.45, z)), c, seed)


def can_plant(k, color, seed):
    """Espada-de-são-jorge na lata de tinta."""
    rng = random.Random(seed)
    k.lathe("Lata", color, [(0.62, 0), (0.62, 1.25), (0.0, 1.12)], seg=9)
    for i in range(5):
        a = i * 72 + rng.uniform(-15, 15)
        h = rng.uniform(1.7, 2.7)
        q = k.at((0.24 * math.cos(math.radians(a)), 1.0, 0.24 * math.sin(math.radians(a))), (rng.uniform(-9, 9), a, rng.uniform(4, 14)))
        blade = [(-0.17, 0, 0), (0.17, 0, 0), (0.24, h * 0.55, 0.08), (0, h, 0), (-0.24, h * 0.55, 0.08)]
        q.faces("Folha", GREEN if i % 2 else LEAF, [blade, blade[::-1]])


def stage(k):
    """O palco do cofre: caixa de madeira azul, tapete vermelho de beira dourada e as lâmpadas de camarim na borda."""
    x0, x1, z0, z1, top = STAGE
    out = soft([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 1.1, 3)
    k.slab("Palco", NAVY, out, top, pos=(0, top / 2 - 0.0, 0), plane="XZ", r=0.12)
    k.slab("Friso", YELLOW, soft([(x0 - 0.08, z0), (x1 + 0.08, z0), (x1 + 0.08, z1 + 0.08), (x0 - 0.08, z1 + 0.08)], 1.15, 3), 0.16, pos=(0, 0.08, 0), plane="XZ")
    k.slab("Ouro", YELLOW, soft(rect(14.6, 9.2, 0, -38.4), 1.6, 3), 0.06, pos=(0, top, 0), plane="XZ")
    k.slab("Tapete", RED, soft(rect(13.6, 8.2, 0, -38.4), 1.3, 3), 0.08, pos=(0, top + 0.02, 0), plane="XZ")
    for i in range(12):
        x = -7.7 + 15.4 * i / 11
        k.dome("Neon", WARM, 0.22, 0.24, pos=(x, 0.46, z1 + 0.02), rot=(90, 0, 0), seg=6, rings=2, mat=NEON)


def leg_box(k, color, size, pos, rot=(0, 0, 0), label="Madeira"):
    k.box(label, color, size, pos=pos, rot=rot)


def tv(k):
    """A tevê de tubo, com palha de aço na antena, passando o jogo em cima da caixa onde está escrito NÃO É ROUBADO."""
    m = k.m
    q = k.at((23.5, 0, -5.9), (0, -90, 0))
    q.box("Papelao", CARD, (6.9, 3.3, 3.8), pos=(0, 1.65, 0), r=0.1)
    q.box("Fita", CREAM, (6.94, 0.36, 3.84), pos=(0, 2.98, 0))
    letters(q, "Giz", INK, "NÃO É", 1.5, pos=(-1.95, 1.75, 1.93), rot=(0, 0, 2), tol=0.016)
    letters(q, "Giz", RED, "ROUBADO", 1.65, pos=(1.15, 1.75, 1.93), rot=(0, 0, 2), tol=0.016)
    t = q.at((0, 3.32, 0.0))
    t.box("Tv", DWOOD, (6.8, 5.0, 3.0), pos=(0, 2.5, -0.25), r=0.45, seg=2)
    t.slab("Tv", INK, soft(rect(6.3, 4.5, 0, 2.5), 0.45, 2), 0.2, pos=(0, 0, 1.3), r=0.06)
    t.slab("Painel", CREAM, soft(rect(1.25, 3.9, 2.35, 2.5), 0.25, 2), 0.16, pos=(0, 0, 1.46), r=0.05)
    m.separate("Pisca_Tela")
    t.slab("Pisca_Tela", rgb(26, 108, 52), soft(rect(4.5, 3.7, -0.65, 2.5), 0.6, 3), 0.24, pos=(0, 0, 1.46), r=0.08, mat=NEON)
    z = 1.6
    for c, pts in ((WHITE, rect(0.09, 3.3, -0.65, 2.5)), (WHITE, rect(0.75, 0.09, -2.4, 3.3)), (WHITE, rect(0.75, 0.09, -2.4, 1.7)), (WHITE, rect(0.09, 1.7, -2.02, 2.5)),
                   (WHITE, rect(0.75, 0.09, 1.1, 3.3)), (WHITE, rect(0.75, 0.09, 1.1, 1.7)), (WHITE, rect(0.09, 1.7, 0.72, 2.5))):
        t.decal("Campo", c, pts, z)
    ring = oval(0.72, 0.72, 12, -0.65, 2.5)
    rin2 = oval(0.6, 0.6, 12, -0.65, 2.5)
    t.faces("Campo", WHITE, [[(*ring[i], z), (*ring[(i + 1) % 12], z), (*rin2[(i + 1) % 12], z), (*rin2[i], z)] for i in range(12)])
    for c, x, y in ((RED, -1.5, 3.3), (RED, -0.2, 1.7), (RED, 0.3, 3.4), (BLUE, -1.3, 1.6), (BLUE, 0.1, 2.6), (WHITE, -0.35, 2.15)):
        t.decal("Jogador", c, oval(0.17, 0.17, 6, x, y), z + 0.02)
    for y in (3.75, 2.95):
        t.cyl("Botao", INK, 0.24, 0.36, pos=(2.35, y, 1.62), axis="Z", seg=8)
    for i in range(4):
        t.box("Botao", INK, (0.85, 0.1, 0.06), pos=(2.35, 2.1 - 0.28 * i, 1.57))
    t.dome("Antena", INK, 0.5, 0.34, pos=(0.2, 4.98, -0.2), seg=8, rings=1)
    for x, y in ((-1.9, 3.1), (1.7, 3.5)):
        t.wire("Antena", STEEL, [(0.2, 5.2, -0.2), (0.2 + x, 5.0 + y, -0.2)], 0.055, seg=4, mat=METAL)
        t.blob("Palha", STEEL, 0.5, pos=(0.2 + x, 5.0 + y, -0.2), sub=1, lumps=0.4, seed=int(y * 10), mat=METAL)


def fridge(k):
    """A geladeira velha, com ímãs, conta atrasada e o pinguim de máscara em cima."""
    q = k.at((23.7, 0, -11.7), (0, -82, 0))
    mint = MINT
    q.box("Geladeira", mint, (4.0, 7.4, 3.3), pos=(0, 4.0, 0), r=0.75, seg=2)
    for x in (-1.4, 1.4):
        q.box("Pe", INK, (0.5, 0.5, 2.6), pos=(x, 0.25, 0))
    q.box("Fresta", TEAL, (3.96, 0.12, 0.2), pos=(0, 5.5, 1.62))
    for y, h in ((6.3, 0.9), (4.3, 1.7)):
        q.box("Puxador", STEEL, (0.24, h, 0.42), pos=(-1.45, y, 1.75), r=0.1, mat=METAL)
    z = 1.68
    q.decal("Papel", WHITE, rect(1.2, 1.5, 0.45, 3.9), z)
    q.decal("Papel", RED, rect(0.9, 0.2, 0.45, 4.35), z + 0.02)
    for y in (3.95, 3.7, 3.45):
        q.decal("Papel", GREY, rect(0.85, 0.08, 0.45, y), z + 0.02)
    for c, x, y in ((YELLOW, 0.45, 4.68), (PINK, -0.55, 3.0), (BLUE, 1.2, 2.6), (ORANGE, 0.2, 2.2), (GREEN, 0.9, 6.5), (RED, 0.1, 6.2)):
        q.cyl("Ima", c, 0.14, 0.23, pos=(x, y, z + 0.04), axis="Z", seg=6)
    p = q.at((0.2, 7.68, 0.1), (0, -6, 0), 1.25)  # o pinguim de geladeira
    p.lathe("Pinguim", INK, [(0.62, 0), (0.72, 0.5), (0.6, 1.2), (0.44, 1.6), (0.48, 1.9), (0.34, 2.25), (0, 2.36)], seg=10)
    p.ball("Barriga", WHITE, 0.5, pos=(0, 0.72, 0.3), scale=(1, 1.35, 0.75), seg=8, rings=5)
    p.box("Mascara", RED, (0.98, 0.3, 0.98), pos=(0, 1.86, 0.02), r=0.12)
    for s_ in (-1, 1):
        p.decal("Olho", WHITE, oval(0.13, 0.12, 6, s_ * 0.2, 1.87), 0.53)
        p.box("Pinguim", INK, (0.16, 0.95, 0.5), pos=(s_ * 0.7, 0.95, 0.05), rot=(0, 0, s_ * 20), r=0.07)
    p.cyl("Bico", ORANGE, 0.42, 0.15, r2=0.02, pos=(0, 1.62, 0.6), axis="Z", seg=5)


def plugs(k):
    """A torre de benjamim: tudo ligado na mesma tomada, soltando faísca."""
    q = k.at((24.3, 0, -14.75))
    q.box("Regua", CREAM, (2.6, 0.45, 1.1), pos=(0, 0.23, 0), r=0.1)
    tones = [WHITE, YELLOW, WHITE, RED, WHITE]
    y = 0.45
    for i, c in enumerate(tones):
        q.box("Benjamim", c, (1.25 - 0.05 * i, 0.72, 0.95), pos=(0.12 * ((i % 3) - 1), y + 0.36, 0), rot=(0, (-14, 10, -6, 18, -10)[i], (3, -4, 5, -5, 4)[i]), r=0.13)
        y += 0.72
    cabos = [(INK, [(0.4, 3.6, 0.1), (0.95, 4.8, 0), (1.15, 9, -0.2), (1.0, 18.2, -0.4)]), (RED, [(0.5, 2.9, 0.1), (1.2, 3.6, 0.3), (1.3, 10, 0.3), (0.9, 18.3, 0.9), (-2.0, 18.6, 8.0)]),
             (ORANGE, [(-0.6, 2.4, 0), (-1.5, 1.3, -0.5), (-1.9, 0.22, -1.2), (-3.2, 0.2, -2.8), (-2.4, 0.2, -4.6)]), (BLUE, [(0.1, 1.8, 0.4), (0.2, 1.4, 1.0), (0.0, 3.4, 1.6)])]
    for c, pts in cabos:
        q.wire("Cabo", c, pts, 0.08, seg=4)
    k.m.separate("Pisca_Faisca")
    for x, yy, r, a in ((0.95, 3.0, 0.75, 10), (-0.95, 3.8, 0.5, 40)):
        star = []
        for i in range(12):
            rr = r if i % 2 == 0 else r * 0.38
            star.append((rr * math.cos(math.radians(a + 30 * i)), rr * math.sin(math.radians(a + 30 * i)), 0))
        c = q.at((x, yy, 0.75))
        c.faces("Pisca_Faisca", WARM, [[(0, 0, 0), star[i], star[(i + 1) % 12]] for i in range(12)], NEON)


def cushion(k, label, color, w, d, h):
    """Almofada fofa deitada (a barriga para +y): os cantos puxados para fora e a costura no meio (90 triângulos)."""
    us = (-1, -0.72, -0.26, 0.26, 0.72, 1)

    def at(u, v, y=None):
        full = max(0.0, (1 - abs(u) ** 3) * (1 - abs(v) ** 3)) ** 0.5
        return (w / 2 * u * (1 - 0.1 * (1 - v * v)), h * full if y is None else y, d / 2 * v * (1 - 0.1 * (1 - u * u)))

    k.faces(label, color, [[at(u0, v0), at(u0, v1), at(u1, v1), at(u1, v0)] for u0, u1 in zip(us, us[1:]) for v0, v1 in zip(us, us[1:])])
    rim = [(u, -1) for u in us] + [(1, v) for v in us[1:]] + [(u, 1) for u in us[-2::-1]] + [(-1, v) for v in us[-2:0:-1]]
    n = len(rim)
    under = lambda p, q: (at(*p)[0] * q, -0.32 * h, at(*p)[2] * q)
    k.faces(label, color, [[at(*rim[i]), at(*rim[(i + 1) % n]), under(rim[(i + 1) % n], 0.76), under(rim[i], 0.76)] for i in range(n)])


def bed(k):
    """O colchão no palete, virado para a tevê, com a colcha de retalhos e as almofadas."""
    q = k.at((14.6, -0.85, -6.3), (0, 177, 0))  # um palete só: baixinha, para não tapar a máquina de quem entra
    for y in (0.93,):
        for x in (-3.9, 0, 3.9):
            q.box("Palete", WOOD, (0.4, 0.5, 5.0), pos=(x, y + 0.25, 0))
        for i in range(5):
            q.box("Palete", LWOOD, (8.4, 0.18, 0.72), pos=(0, y + 0.6, -2.1 + 1.05 * i))
    q.box("Colchao", WHITE, (8.0, 1.15, 4.7), pos=(0, 2.35, 0), r=0.32, seg=2)
    for i in range(7):
        x = -3.4 + 1.13 * i
        q.faces("Listra", BLUE, [[(x - 0.17, 2.94, -2.0), (x - 0.17, 2.94, 2.0), (x + 0.17, 2.94, 2.0), (x + 0.17, 2.94, -2.0)]])
        for s_ in (-1, 1):
            z = s_ * 2.36
            f = [(x - 0.17, 2.1, z), (x + 0.17, 2.1, z), (x + 0.17, 2.6, z), (x - 0.17, 2.6, z)]
            q.faces("Listra", BLUE, [f if s_ > 0 else f[::-1]])
    # a colcha de retalhos, caindo pelos dois lados
    tones = [RED, YELLOW, TEAL, PINK, BLUE, ORANGE, GREEN, CREAM]
    prof = [(2.62, 0.95), (2.6, 2.1), (2.5, 2.9), (1.55, 3.12), (0, 3.14), (-1.55, 3.12), (-2.5, 2.9), (-2.6, 2.1), (-2.62, 1.3)]
    xs = [-4.15, -3.05, -1.95, -0.85]
    for i, (a_, b_) in enumerate(zip(xs, xs[1:])):
        for j, ((z0, y0), (z1, y1)) in enumerate(zip(prof, prof[1:])):
            q.faces("Retalho", tones[(i * 3 + j * 5) % 8], [[(a_, y0, z0), (b_, y0, z0), (b_, y1, z1), (a_, y1, z1)]])
    for x, z, c, r_ in ((2.7, -1.12, YELLOW, 9), (2.85, 1.15, RED, -12)):
        cushion(q.at((x, 3.12, z), (0, r_, 7)), "Almofada", c, 1.95, 2.3, 0.72)


def rug(k, x, z, r, tones, seg=20):
    """Tapete redondo de trapo, em anéis."""
    for i, c in enumerate(tones):
        rr = r * (1 - i / len(tones))
        k.flat("Trapo", c, oval(rr, rr, seg, x, z), y=0.045 + 0.022 * i)


def fan(k):
    """O ventilador de teto remendado: uma pá de cada tipo."""
    P = (17.4, 14.4, -4.5)
    k.cyl("Tora", INK, 4.4, 0.12, pos=(P[0], P[1] + 2.4, P[2]), seg=6)
    k.m.spin("Gira_Ventilador", P, (0, 1, 0))
    q = k.at(P)
    q.lathe("Gira_Ventilador", YELLOW, [(0.0, -0.55), (0.6, -0.42), (0.85, 0.0), (0.6, 0.4), (0, 0.5)], seg=10)
    for i, c in enumerate((RED, WHITE, RED, WHITE)):
        b = q.at((0, 0, 0), (0, 90 * i + 14, 0))
        b.box("Gira_Ventilador", YELLOW, (1.3, 0.12, 0.3), pos=(1.2, 0, 0))
        b.slab("Gira_Ventilador", c, soft([(1.5, -0.5), (3.8, -0.72), (3.8, 0.72), (1.5, 0.5)], 0.35, 2), 0.13, rot=(12, 0, 0), plane="XZ")


def lamp(k, label, P, drop, color, r=1.35):
    """Luminária de escorredor de macarrão, balançando no fio."""
    k.m.spin(label, P, (0, 0, 1))
    q = k.at((P[0], P[1] - drop, P[2]))
    q.cyl(label, color, drop - 0.9, 0.06, pos=(0, drop / 2 + 0.4, 0), seg=4, mat=METAL)
    q.lathe(label, color, [(r, 0), (r * 1.08, 0.12), (r * 0.96, 0.2), (r * 0.72, 0.8), (0.3, 1.1), (0, 1.12)], seg=12, mat=METAL)
    q.lathe(label, color, [(0.2, 0.95), (r * 0.7, 0.72), (r * 0.98, 0.0)], seg=12, mat=METAL)
    for s_ in (-1, 1):
        q.box(label, color, (0.42, 0.12, 0.7), pos=(s_ * (r + 0.24), 0.1, 0), mat=METAL)
    q.ball(label, WARM, 0.5, pos=(0, 0.28, 0), seg=8, rings=5, mat=NEON)


def plan(k):
    """O mapa do golpe: a planta azul da avenida no papelão, com as lojas, as fotos e o barbante vermelho até o X."""
    w = wall(k, "right").at((-6.0, 11.4, 0.42), (0, 0, 1.6), 0.82)
    w.slab("Papelao", CARD, soft(rect(11.6, 6.6), 0.3, 2), 0.18, r=0.04)
    w.slab("Planta", BLUE, rect(10.9, 5.9), 0.08, pos=(0, 0, 0.12))
    z = 0.17
    for x in (-4, -2, 0, 2, 4):
        w.decal("Linha", rgb(96, 146, 214), rect(0.05, 5.9, x, 0), z)
    for y in (-2, 2):
        w.decal("Linha", rgb(96, 146, 214), rect(10.9, 0.05, 0, y), z)
    w.decal("Rua", INK, rect(10.9, 1.1, 0, -0.55), z + 0.01)
    for i in range(7):
        w.decal("Rua", YELLOW, rect(0.8, 0.12, -4.8 + 1.6 * i, -0.55), z + 0.02)
    shops = [(-4.4, 0.75, 1.3, 1.1, RED), (-2.7, 0.65, 1.1, 0.9, YELLOW), (-1.0, 0.85, 1.4, 1.3, TEAL), (1.0, 0.7, 1.2, 1.0, ORANGE), (3.0, 1.05, 1.7, 1.7, PINK),
             (-3.7, -1.85, 1.4, 1.0, GREEN), (-1.7, -1.85, 1.2, 1.0, WHITE), (0.6, -1.9, 1.5, 1.1, BLUE), (4.3, -1.85, 1.3, 1.0, RED)]
    for x, y, a_, b_, c in shops:
        lump(w, "Lojinha", c, x - a_ / 2, x + a_ / 2, y - b_ / 2, y + b_ / 2, z, z + 0.26, 0.07)
    # as fotos presas com fita
    for x, y, a_, c, r_ in ((-4.6, 2.35, 1.5, TEAL, 5), (4.55, 2.45, 1.5, YELLOW, -6), (2.45, -2.3, 1.4, PINK, 8)):
        f = w.at((x, y, z + 0.2), (0, 0, r_))
        f.box("Foto", WHITE, (a_, a_ * 1.12, 0.05))
        f.decal("Foto", c, rect(a_ * 0.8, a_ * 0.72, 0, a_ * 0.1), 0.04)
        f.decal("Foto", INK, oval(a_ * 0.17, a_ * 0.17, 8, 0, a_ * 0.16), 0.05)
        f.decal("Foto", INK, [(-a_ * 0.28, -a_ * 0.24), (a_ * 0.28, -a_ * 0.24), (a_ * 0.18, 0), (-a_ * 0.18, 0)], 0.05)
    pins = [(-4.5, 1.7), (-4.4, 0.75), (-2.7, 0.9), (-3.4, -1.6), (-1.0, 1.1), (0.6, -1.7), (1.0, 0.9), (2.4, -1.6), (4.3, -1.7), (4.4, 1.7), (3.0, 1.2)]
    w.wire("Barbante", RED, [(x, y, 0.58) for x, y in pins], 0.075, seg=4)
    for x, y in pins:
        w.cyl("Alfinete", CREAM, 0.4, 0.13, r2=0.05, pos=(x, y, 0.52), axis="Z", seg=5)
    for r_ in (42, -42):
        w.box("Barbante", RED, (2.0, 0.3, 0.08), pos=(3.0, 1.1, 0.5), rot=(0, 0, r_))
    letters(w, "Giz", WHITE, "O PLANO", 1.35, pos=(-0.6, 2.35, z + 0.02))
    for x, y, r_ in ((-5.6, 3.1, 45), (5.6, 3.1, -45), (-5.6, -3.1, -45), (5.6, -3.1, 45)):
        w.box("Fita", CREAM, (1.4, 0.45, 0.06), pos=(x, y, 0.14), rot=(0, 0, r_))


def shirt(k, label, color, w=2.0, h=2.2, d=0.16):
    pts = [(-w * 0.28, 0), (-w * 0.62, -h * 0.2), (-w * 0.46, -h * 0.42), (-w * 0.31, -h * 0.31), (-w * 0.33, -h), (w * 0.33, -h), (w * 0.31, -h * 0.31), (w * 0.46, -h * 0.42), (w * 0.62, -h * 0.2), (w * 0.28, 0), (0, -h * 0.1)]
    k.prism(label, color, pts, d)


def laundry(k):
    """O varal na beira do zinco: a camisa listrada, a 10 do time, a cueca de coração e a meia furada."""
    a_, b_ = (9.2, 18.5, -26.8), (25.2, 17.9, -28.4)  # acima de 14: embaixo fica a máquina de dinheiro
    line = sag(a_, b_, 0.6, 8)
    k.wire("Fio", CREAM, line, 0.05, seg=3)
    spots = along(line, 2.75, 1.7)
    m = k.m
    way = (b_[0] - a_[0], b_[1] - a_[1], b_[2] - a_[2])
    m.spin("Balanca_Roupa1", spots[2][0], way)
    m.spin("Balanca_Roupa2", spots[2][0], way)
    for i in range(5):
        p, d = spots[i]
        label = "Balanca_Roupa%d" % (i % 2 + 1)
        q = k.at(p, (0, math.degrees(math.atan2(-d.z, d.x)), 0), 1.25)
        if i == 0:
            shirt(q, label, WHITE)
            for y in (-0.75, -1.2, -1.65):
                q.box(label, INK, (1.33, 0.2, 0.2), pos=(0, y, 0))
        elif i == 1:
            shirt(q, label, YELLOW)
            letters(q, label, GREEN, "10", 1.25, pos=(0, -1.25, 0.1))
        elif i == 2:
            q.prism(label, PINK, [(-0.85, 0), (-0.95, -1.35), (-0.15, -1.35), (0, -0.75), (0.15, -1.35), (0.95, -1.35), (0.85, 0)], 0.16)
            for x, y in ((-0.5, -0.45), (0.45, -0.5), (-0.55, -1.0), (0.55, -1.05)):
                q.decal(label, RED, [(x, y - 0.17), (x + 0.18, y + 0.05), (x + 0.09, y + 0.15), (x, y + 0.07), (x - 0.09, y + 0.15), (x - 0.18, y + 0.05)], 0.1)
        elif i == 3:
            q.prism(label, GREEN, [(-1.0, 0), (-1.0, -2.3), (1.0, -2.3), (1.0, 0)], 0.12)
            for y in (-0.4, -1.95):
                q.box(label, YELLOW, (2.02, 0.2, 0.16), pos=(0, y, 0))
        else:
            for x, c in ((-0.45, RED), (0.5, WHITE)):
                q.prism(label, c, [(x - 0.26, 0), (x - 0.26, -1.1), (x + 0.5, -1.35), (x + 0.6, -0.95), (x + 0.26, -0.75), (x + 0.26, 0)], 0.18)


def dog(k, label):
    """O caramelo deitado de lado, dormindo."""
    fur, ear, snout = rgb(226, 160, 88), DWOOD, CREAM
    k.ball(label, fur, 1.0, pos=(0.3, 0.62, 0), scale=(1.55, 0.72, 0.82), seg=10, rings=6)
    k.ball(label, fur, 0.72, pos=(1.35, 0.55, 0), scale=(1.0, 0.95, 1.0), seg=8, rings=5)
    h = k.at((-1.55, 0.86, 0.15), (0, 8, 10))
    h.ball(label, fur, 0.66, scale=(1.0, 0.92, 0.95), seg=9, rings=6)
    h.ball(label, snout, 0.36, pos=(-0.55, -0.16, 0.1), scale=(1.15, 0.8, 0.95), seg=7, rings=5)
    h.ball(label, INK, 0.14, pos=(-0.94, -0.02, 0.1), seg=5, rings=3)
    for z in (-0.5, 0.56):
        h.ball(label, ear, 0.34, pos=(0.05, 0.18, z), scale=(0.72, 1.35, 0.4), rot=(0, 0, 24), seg=6, rings=4)
    h.wire(label, INK, [(-0.42, 0.12, 0.56), (-0.32, 0.05, 0.6), (-0.2, 0.12, 0.6)], 0.045, seg=3)
    for x, z, r_ in ((-0.75, 0.62, 20), (-0.5, 0.9, 4), (1.5, 0.72, -12), (1.2, 0.95, 8)):
        k.box(label, fur, (1.0, 0.34, 0.36), pos=(x - 0.3, 0.32, z), rot=(0, r_, 0), r=0.14)
    k.box(label, RED, (0.24, 1.1, 1.18), pos=(-0.92, 0.72, 0.08), rot=(0, 0, 14), r=0.1)
    k.ball(label, YELLOW, 0.17, pos=(-1.05, 0.2, 0.5), seg=5, rings=3)


def lookout(k):
    """O posto do olheiro: o jirau de tora com a caixa d'água, o guarda-sol e a luneta; embaixo, o caramelo dormindo na rede."""
    xa, xb, za, zb, y = -24.6, -13.6, -42.4, -34.8, 8.2
    for i, (x, z, top) in enumerate(((xa, za, 11.0), (xb, za, 11.0), (xa, zb, 11.0), (xb, zb, 11.0))):
        log(k, (x, 0, z), (x + 0.2, top, z), 0.44, seed=40 + i, seg=6)
    for z in (za, zb):
        log(k, (xa - 0.7, y - 0.5, z), (xb + 0.7, y - 0.4, z), 0.32, seed=50 + int(-z), seg=6)
    for i in range(6):
        k.box("Ripa", (LWOOD, WOOD)[i % 2], (12.4 + 0.5 * ((i * 5) % 3 - 1), 0.32, 1.42), pos=((xa + xb) / 2, y, za - 0.1 + 1.55 * i), rot=(0, (0.6, -0.8, 0.3)[i % 3], 0))
    for yy in (9.7, 10.8):
        for a_, b_ in (((xa, yy, zb), (-18.2, yy, zb)), ((xa, yy, za), (xa, yy, zb)), ((xb, yy, za), (xb, yy, zb))):
            k.wire("Corda", CREAM, sag(a_, b_, 0.22, 4), 0.1, seg=4)
    # a escada
    e = k.at((-15.9, 0, zb + 1.5), (-10, 0, 0))
    for x in (-0.95, 0.95):
        e.box("Escada", LWOOD, (0.26, 10.2, 0.3), pos=(x, 4.9, 0))
    for i in range(7):
        e.box("Escada", WOOD, (1.9, 0.22, 0.26), pos=(0, 1.0 + 1.25 * i, 0))
    # a caixa d'água
    t = k.at((-21.6, y + 0.16, -40.0))
    t.lathe("Caixa", BLUE, [(2.05, 0), (2.5, 2.9), (2.62, 3.0), (2.62, 3.3), (1.3, 3.85), (0, 3.95)], seg=14)
    for yy, r_ in ((0.9, 2.24), (1.9, 2.38)):
        t.torus("Caixa", BLUE, r_, 0.08, pos=(0, yy, 0), seg=14, tseg=3)
    t.wire("Cano", WHITE, [(2.3, 0.5, 0.9), (3.2, 0.5, 0.9), (3.2, -7.2, 0.9)], 0.16, seg=5)
    # o guarda-sol e a cadeira de praia do olheiro
    g = k.at((-16.2, y + 0.16, -38.9), (0, 0, -7))
    g.cyl("Guardassol", WHITE, 7.0, 0.13, pos=(0, 3.5, 0), seg=6)
    n = 10
    for i in range(n):
        a_, b_ = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        r1, r2, h0, h1, h2 = 2.1, 3.7, 7.35, 6.7, 5.55
        c_ = RED if i % 2 else WHITE
        A1, B1 = (r1 * math.cos(a_), h1, r1 * math.sin(a_)), (r1 * math.cos(b_), h1, r1 * math.sin(b_))
        A2, B2 = (r2 * math.cos(a_), h2, r2 * math.sin(a_)), (r2 * math.cos(b_), h2, r2 * math.sin(b_))
        T = (0, h0, 0)
        fs = [[T, B1, A1], [A1, B1, B2, A2]]
        g.faces("Guardassol", c_, fs + [f[::-1] for f in fs])
    c = k.at((-18.4, y + 0.16, -36.9), (0, 200, 0))
    for i, tone in enumerate((YELLOW, WHITE, YELLOW, WHITE, YELLOW)):
        c.box("Cadeira", tone, (0.42, 0.12, 2.0), pos=(-0.84 + 0.42 * i, 0.95, 0.2), rot=(8, 0, 0))
        c.box("Cadeira", tone, (0.42, 2.3, 0.12), pos=(-0.84 + 0.42 * i, 1.95, -1.15), rot=(-24, 0, 0))
    for x in (-1.15, 1.15):
        c.wire("Cadeira", STEEL, [(x, 0, 1.0), (x, 1.5, 0.9), (x, 1.5, -0.9), (x, 0, -1.2)], 0.09, seg=4, mat=METAL)
    # a luneta de cano, de olho na avenida
    u = k.at((-20.6, y + 0.16, -35.6))
    for a_ in (30, 150, 270):
        u.wire("Cano", WHITE, [(0, 1.9, 0), (0.75 * math.cos(math.radians(a_)), 0, 0.75 * math.sin(math.radians(a_)))], 0.07, seg=4)
    v = u.at((0, 2.05, 0), (12, 24, 0))
    v.cyl("Luneta", TEAL, 1.6, 0.26, pos=(0, 0, 0.35), axis="Z", seg=8)
    v.cyl("Luneta", YELLOW, 0.9, 0.36, pos=(0, 0, 1.4), axis="Z", seg=8)
    # a rede com o caramelo
    A, B = Vector((xa + 0.3, 6.3, zb)), Vector((xb - 0.1, 6.3, zb))
    k.m.spin("Balanca_Rede", tuple((A + B) / 2), (1, 0, 0))
    n, cols = 12, 6
    tones = [RED, YELLOW, CREAM, RED, YELLOW, CREAM]
    def cloth(i, j):
        t_ = i / n
        x = A.x + 1.6 + (B.x - A.x - 3.2) * t_
        wide = 1.7 * math.sin(math.pi * min(1, max(0.0, 0.12 + 0.76 * t_))) ** 0.6
        v_ = 2 * j / cols - 1
        yy = 6.3 - 1.0 - 2.9 * math.sin(math.pi * (0.08 + 0.84 * t_)) + 0.85 * v_ * v_ * wide / 1.7
        return (x, yy, zb + v_ * wide)
    for j in range(cols):
        fs = [[cloth(i, j), cloth(i, j + 1), cloth(i + 1, j + 1), cloth(i + 1, j)] for i in range(n)]
        k.faces("Balanca_Rede", tones[j], fs + [f[::-1] for f in fs])
    for P, i in ((A, 0), (B, n)):
        for j in (0, 3, 6):
            k.wire("Balanca_Rede", CREAM, [tuple(P), cloth(i, j)], 0.05, seg=3)
    dog(k.at((-19.1, 2.42, zb + 0.1), (0, 0, 0), 1.12), "Balanca_Rede")
    k.m.separate("Pisca_Zzz")
    for i, (x, yy, size) in enumerate(((-21.6, 5.1, 1.0), (-22.4, 6.0, 1.4), (-23.3, 7.1, 1.8))):
        letters(k, "Pisca_Zzz", WHITE, "Z", size, pos=(x, yy, zb + 1.3), rot=(0, 0, -8 + 8 * i), mat=NEON)


def barbecue(k):
    """O churrasco no meio tambor e a piscininha com o pato, na laje."""
    q = k.at((22.4, 0, -40.2), (0, -28, 0))
    half = [(1.35 * math.cos(math.radians(a_)), 1.35 * math.sin(math.radians(a_))) for a_ in range(180, 361, 22)] + [(1.35, 0)]
    q.prism("Tambor", RUST, half, 4.6, pos=(0, 3.5, 0), rot=(0, 90, 0))
    q.box("Neon", GLOW[2], (4.2, 0.1, 2.2), pos=(0, 3.32, 0), mat=NEON)
    for i in range(8):
        q.box("Grelha", STEEL, (0.09, 0.09, 2.9), pos=(-2.0 + 0.57 * i, 3.62, 0), mat=METAL)
    for x in (-1.8, 1.8):
        for z in (-1, 1):
            q.box("Pe", INK, (0.2, 2.9, 0.2), pos=(x, 1.35, z * 0.95), rot=(z * 8, 0, 0))
    for i in range(3):
        s_ = q.at((-1.3 + 1.25 * i, 3.85, 0.1), (0, 8 - 8 * i, 0))
        s_.box("Grelha", STEEL, (0.09, 0.09, 4.0), pos=(0, 0, 0.5), mat=METAL)
        for j, c in enumerate((BRICK_D, RED, BRICK_D, GREEN)):
            s_.box("Carne", c, (0.66, 0.52, 0.52), pos=(0, 0, -0.85 + 0.62 * j), rot=(0, 0, 12))
    k.m.spin("Balanca_Fumaca", tuple(q.spot(0, 3.8, 0)), (0, 0, 1))
    for i, (x, yy, r_) in enumerate(((0.2, 5.4, 0.55), (-0.35, 6.9, 0.8), (0.4, 8.8, 1.1))):
        q.ball("Balanca_Fumaca", WHITE, r_, pos=(x, yy, 0), scale=(1.1, 0.9, 1), seg=7, rings=5, mat=GLASS)
    p = k.at((15.2, 0, -39.6))
    for yy, c in ((0.55, BLUE), (1.45, YELLOW)):
        p.torus("Piscina", c, 3.0, 0.56, pos=(0, yy, 0), seg=14, tseg=6)
    p.flat("Neon", rgb(36, 132, 170), oval(2.85, 2.85, 16), y=1.35, mat=NEON)
    k.m.spin("Balanca_Pato", tuple(p.spot(0.9, 1.4, 0.7)), (0, 0, 1))
    d = p.at((0.9, 1.4, 0.7), (0, 60, 0), 1.25)
    d.ball("Balanca_Pato", YELLOW, 0.6, pos=(0, 0.25, 0), scale=(0.95, 0.75, 1.25), seg=8, rings=5)
    d.ball("Balanca_Pato", YELLOW, 0.4, pos=(0, 0.92, 0.42), seg=8, rings=5)
    d.box("Balanca_Pato", ORANGE, (0.34, 0.14, 0.36), pos=(0, 0.86, 0.86), r=0.05)


def dressing(k):
    """O camarim dos disfarces, no canto da porta: o espelho de lâmpadas, a arara de fantasias e os bigodes."""
    w = wall(k, "left").at((4.6, 0, 0))
    w.box("Penteadeira", PINK, (6.4, 0.35, 2.2), pos=(0, 3.2, 1.45), r=0.12)
    for x in (-2.8, 2.8):
        w.box("Penteadeira", PINK, (0.4, 3.1, 1.9), pos=(x, 1.55, 1.4), r=0.08)
    mir = soft(rect(4.6, 5.4, 0, 6.6), 1.3, 3)
    w.slab("Penteadeira", PINK, soft(rect(5.7, 6.5, 0, 6.6), 1.7, 3), 0.3, pos=(0, 0, 0.55), r=0.08)
    w.prism("Espelho", SKYBLUE, mir, 0.1, pos=(0, 0, 0.74))
    for x, d_ in ((-1.0, 0.45), (-0.2, 0.2)):
        w.decal("Papel", WHITE, [(x - d_, 5.0), (x, 5.0), (x + 1.4, 8.0), (x + 1.4 - d_, 8.0)], 0.82)
    ring = soft(rect(5.15, 5.95, 0, 6.6), 1.5, 2)
    for p_, _ in along([(x, y, 0.72) for x, y in ring] + [(*ring[0], 0.72)], 1.98, 0.3)[:10]:
        w.dome("Neon", WARM, 0.27, 0.3, pos=p_, rot=(90, 0, 0), seg=6, rings=1, mat=NEON)
    for x, c, hat in ((-1.8, PINK, "peruca"), (0.0, CREAM, "bigode"), (1.8, CREAM, "quepe")):  # cabeças de isopor
        h = w.at((x, 3.38, 1.5))
        h.lathe("Isopor", WHITE, [(0.34, 0), (0.26, 0.45), (0.5, 0.85), (0.52, 1.25), (0.3, 1.6), (0, 1.68)], seg=8)
        if hat == "peruca":
            h.blob("Peruca", YELLOW, 0.66, pos=(0, 1.5, -0.1), scale=(1, 0.85, 1), sub=1, lumps=0.2, seed=4)
        elif hat == "bigode":
            for s_ in (-1, 1):
                h.ball("Bigode", INK, 0.24, pos=(s_ * 0.2, 0.95, 0.5), scale=(1.2, 0.5, 0.5), rot=(0, 0, -s_ * 14), seg=6, rings=4)
            h.lathe("Chapeu", LWOOD, [(0.95, 1.38), (0.5, 1.46), (0.42, 1.95), (0, 2.0)], seg=10)
        else:
            h.lathe("Quepe", NAVY, [(0.5, 1.35), (0.5, 1.6), (0.74, 1.85), (0.6, 2.05), (0, 2.1)], seg=10)
            h.box("Quepe", YELLOW, (0.3, 0.3, 0.1), pos=(0, 1.62, 0.52), mat=METAL)
    # a arara com as fantasias
    a_ = k.at((-19.0, 0, -2.4), (0, 180, 0))
    for x in (-3.4, 3.4):
        a_.wire("Arara", STEEL, [(x, 0.1, -0.9), (x, 0.3, 0), (x, 6.6, 0)], 0.12, seg=5, mat=METAL)
        a_.wire("Arara", STEEL, [(x, 0.1, 0.9), (x, 0.3, 0)], 0.12, seg=5, mat=METAL)
    a_.cyl("Arara", STEEL, 7.2, 0.12, pos=(0, 6.5, 0), axis="X", seg=6, mat=METAL)
    navy = NAVY
    for x, c, kind in ((-2.5, navy, "pm"), (-0.85, RED, "entrega"), (0.85, PINK, "vestido"), (2.5, WHITE, "listra")):
        f = a_.at((x, 6.2, 0), (0, 24, 0))
        f.wire("Arara", STEEL, [(0, 0.3, 0), (0, 0, 0)], 0.05, seg=3, mat=METAL)
        if kind == "vestido":
            f.prism("Fantasia", c, [(-0.45, 0), (-0.4, -1.3), (-1.2, -3.9), (1.2, -3.9), (0.4, -1.3), (0.45, 0)], 0.5)
            for i in range(7):
                f.decal("Fantasia", WHITE, oval(0.16, 0.16, 5, -0.7 + 0.5 * (i % 4) - 0.1 * (i // 4), -2.0 - 0.95 * (i // 4) - 0.2 * (i % 2)), 0.27)
        else:
            shirt(f, "Fantasia", c, 2.1, 2.3, 0.5)
            f.box("Fantasia", (INK, INK, None, INK)[("pm", "entrega", "vestido", "listra").index(kind)], (1.3, 2.0, 0.42), pos=(0, -3.2, 0), r=0.08)
            if kind == "pm":
                f.box("Quepe", YELLOW, (0.34, 0.34, 0.12), pos=(-0.32, -0.8, 0.3), mat=METAL)
            if kind == "listra":
                for y in (-0.8, -1.25, -1.7):
                    f.box("Fantasia", INK, (1.36, 0.22, 0.56), pos=(0, y, 0))
            if kind == "entrega":
                f.decal("Fantasia", YELLOW, rect(1.0, 0.5, 0, -1.3), 0.27)


def clippings(k):
    """MEU CURRÍCULO: os recortes de jornal dos golpes, colados na parede verde entre o espelho e a estante."""
    w = wall(k, "left").at((11.6, 9.6, 0.4), (0, 0, -1.2))
    letters(w, "Giz", WHITE, "MEU CURRÍCULO", 1.9, pos=(0, 3.4, 0.02), tol=0.016)
    for x, y, r_, c, pic in ((-3.0, 0.7, 5, YELLOW, 0), (0.15, 0.95, -4, RED, 1), (3.3, 0.6, 6, TEAL, 2), (-1.5, -3.1, -5, PINK, 1), (1.9, -3.2, 3, ORANGE, 0)):
        q = w.at((x, y, 0.02 + 0.03 * pic), (0, 0, r_))
        q.decal("Papel", CREAM, rect(2.75, 3.5))
        q.decal("Papel", INK, rect(2.3, 0.5, 0, 1.3), 0.02)
        q.decal("Papel", c, rect(2.3, 1.25, 0, 0.25), 0.02)
        if pic == 0:  # a sombra do ladrão com o saco
            q.decal("Papel", INK, oval(0.26, 0.26, 7, -0.3, 0.55), 0.04)
            q.decal("Papel", INK, [(-0.7, -0.35), (0.1, -0.35), (-0.05, 0.35), (-0.55, 0.35)], 0.04)
            q.decal("Papel", WHITE, oval(0.38, 0.36, 7, 0.55, 0.0), 0.04)
        elif pic == 1:  # o cofre aberto
            q.decal("Papel", INK, rect(1.0, 0.9, 0, 0.25), 0.04)
            q.decal("Papel", YELLOW, oval(0.24, 0.24, 6, 0, 0.25), 0.06)
        else:  # a viatura
            q.decal("Papel", WHITE, rect(1.4, 0.36, 0, 0.1), 0.04)
            q.decal("Papel", INK, rect(0.8, 0.34, 0, 0.42), 0.04)
        for i in range(3):
            q.decal("Papel", GREY, rect(2.2 - 0.5 * (i == 2), 0.13, -0.25 * (i == 2), -0.7 - 0.3 * i), 0.02)


def deck(k):
    """O estrado da máquina de dinheiro: tábuas de caixote de feira, tortas, com o FRÁGIL do carimbo. Baixinho: é só enfeite."""
    tones = [LWOOD, WOOD, LWOOD, CARD, LWOOD, WOOD, CARD, LWOOD]
    for i, c in enumerate(tones):
        z = -17.45 - 1.72 * i
        k.box("Estrado", c, (13.8 - 0.5 * (i % 3 == 1), 0.14, 1.56), pos=(18.2 + (0.0, 0.15, -0.1)[i % 3], 0.12, z), rot=(0, (0.5, -0.7, 0.2, -0.3)[i % 4], 0), r=0.06)
    for x in (12.2, 24.2):
        k.box("Estrado", DWOOD, (0.7, 0.1, 13.6), pos=(x, 0.05, -23.5))
    letters(k, "Giz", RED, "FRÁGIL", 1.6, pos=(14.2, 0.2, -17.4), rot=(-90, 0.5, 0), tol=0.02)


def sign(k):
    """O letreiro em cima do cofre, pendurado nos bambus."""
    q = k.at((0, 10.1, Z0 + 0.5), (0, 0, -1.6))
    q.slab("Letreiro", rgb(74, 30, 104), soft(rect(15.6, 3.0), 0.7, 3), 0.4, r=0.1)
    q.slab("Letreiro", INK, soft(rect(16.4, 3.8), 0.95, 3), 0.3, pos=(0, 0, -0.1), r=0.06)
    letters(q, "Letreiro", INK, "BANCO DO MALANDRO", 3.2, pos=(0.0, -0.14, 0.22), tol=0.02, bold=0.13)
    letters(q, "Letreiro", rgb(255, 246, 224), "BANCO DO MALANDRO", 3.2, pos=(0, -0.12, 0.26))
    for s_ in (-1, 1):
        k.wire("Fio", INK, [(s_ * 7.2, 10.6 - s_ * 0.2, Z0 + 0.5), (s_ * 11.3, 12.6, Z0 - 0.2)], 0.09, seg=3)


def party(k):
    """Os bambus das colunas do meio, as lâmpadas que levam o olho até o cofre e as bandeirinhas."""
    top = 16.0
    for x in (-11.2, 11.2):
        log(k, (x, 9.0, Z0 - 0.2), (x * 1.02, top + 0.5, Z0 - 0.2), 0.2, seed=int(x) + 70, color=LWOOD, seg=5)
    tones = [RED, YELLOW, BLUE, GREEN, PINK, WHITE]
    flags(k, sag((-11.3, top, Z0 - 0.2), (11.3, top, Z0 - 0.2), 2.4, 10), 1.35, tones, w=1.0, h=1.3)
    for s_ in (-1, 1):
        bulbs(k, sag((s_ * 11.3, top, Z0 - 0.2), (s_ * 12.6, 18.2, -26.8), 2.0, 7), 2.1)
        bulbs(k, sag((s_ * 11.3, top, Z0 - 0.2), (s_ * 25.4, 13.2, -31.4), 1.8, 7), 2.1)
    flags(k, sag((-25.5, 17.6, -11.4), (25.5, 17.6, -11.4), 1.5, 12), 1.45, tones, w=0.95, h=1.2)


def barraco():
    m = lp.Model("CasaDentro1", limit=DRAWN, sharp=lp.ORGANIC_ANGLE, view=(0.1, 0.5, 1.0))
    k = Kit(m)
    m.separate("Frente_Porta")
    shell(k)
    favela(k)
    laje(k)
    stage(k)
    tv(k)
    fridge(k)
    plugs(k)
    bed(k)
    rug(k, 20.3, -6.1, 3.4, [RED, CREAM, TEAL, YELLOW, BLUE], seg=16)
    deck(k)
    fan(k)
    plan(k)
    lamp(k, "Balanca_Lustre", (22.2, 18.6, -6.6), 3.3, STEEL)
    laundry(k)
    lookout(k)
    barbecue(k)
    dressing(k)
    party(k)
    sign(k)
    clippings(k)
    porta(k, RED, ORANGE, YELLOW)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# CENÁRIO 2: CASINHA DA VÓ
# De manhã, no sítio: a sala florida acaba num arco azul de teatro e, do outro lado dele, o cofre fica no quintal, embaixo da mangueira
# com a casa na árvore. O forro é em gamela (desce para os lados) e o fundo não tem parede.
# ---------------------------------------------------------------------------
TERRA, TERRA_D, PAPER_A, PAPER_B, FUR, G_LIGHT = rgb(214, 88, 62), rgb(188, 66, 50), rgb(250, 200, 98), rgb(252, 222, 150), rgb(226, 160, 88), rgb(116, 200, 84)
EAVE, BEND = 15.4, 16.0  # o forro: a altura no pé da parede e até onde vai o pano reto do meio
PORTAL, BACK = -31.2, -32.2  # a parede do arco: a face da sala e a face do quintal
ARCH_W, SPRING, RISE = 16.4, 8.2, 8.0  # o arco: meia largura, onde começa a curva e quanto ela sobe
WAIN = 4.4  # a altura do lambri
# o céu da manhã em faixas deitadas: graus a partir do chão (90 = o horizonte)
MORNING = [(80, rgb(60, 104, 64)), (90.5, rgb(150, 122, 80)), (93.5, rgb(118, 134, 124)), (97, rgb(80, 130, 158)), (103, rgb(52, 114, 168)), (112, rgb(38, 100, 164)),
           (126, rgb(28, 86, 156)), (180, rgb(20, 66, 138))]


def arch_top(x):
    return SPRING + RISE * math.sqrt(max(0.0, 1 - (x / ARCH_W) ** 2))


def roofline(x):
    return H if abs(x) <= BEND else H - (abs(x) - BEND) * (H - EAVE) / (X1 - BEND)


def flower(k, x, y, r, c, core, z=0.03, leaves=True):
    """Flor do papel de parede: cinco pétalas num recorte só, o miolo e duas folhas."""
    if leaves:
        for s_ in (-1, 1):
            k.decal("Folha", LEAF, [(x + s_ * r * 0.5, y - r * 0.6), (x + s_ * r * 1.75, y - r * 0.75), (x + s_ * r * 1.15, y - r * 1.35)], z)
    pts = [(m * r * math.cos(math.radians(90 + 72 * i + a)), m * r * math.sin(math.radians(90 + 72 * i + a))) for i in range(5) for a, m in ((-20, 1.0), (20, 1.0), (36, 0.52))]
    k.decal("Flor", c, [(x + px, y + py) for px, py in pts], z + 0.01)
    k.decal("Miolo", core, oval(r * 0.3, r * 0.3, 5, x, y), z + 0.03)


def paper(w, u0, u1, base, top, seed, flat=False, out=0.14, skip=None):
    """Um trecho de parede: o papel listrado e florido em cima, o lambri azul embaixo. base(u) e top(u): onde o papel começa e acaba."""
    n = max(1, round((u1 - u0) / 2.25))
    step = (u1 - u0) / n
    for i in range(n):
        a, b = u0 + i * step, u0 + (i + 1) * step
        w.faces("Papel", (PAPER_A, PAPER_B)[(i + seed) % 2], [[(a, base(a), 0), (b, base(b), 0), (b, top(b) + 0.4, 0), (a, top(a) + 0.4, 0)]])
        if (i + seed) % 2 == 0:
            for j, y in enumerate((6.9, 11.7, 16.5) if (i + seed) % 4 == 0 else (9.3, 14.1, 18.3)):
                if y - 1.5 > max(base(a), base(b)) and y + 1.1 < min(top(a), top(b)) and not (skip and skip((a + b) / 2, y)):
                    flower(w, (a + b) / 2, y, 0.85, PINK if j % 2 else RED, CREAM)
    mid = base((u0 + u1) / 2)
    if mid <= WAIN:  # o lambri
        w.faces("Lambri", BLUE, [[(u0, 0, 0.03), (u1, 0, 0.03), (u1, mid, 0.03), (u0, mid, 0.03)]])
        m_ = max(1, round((u1 - u0) / 1.9))
        for i in range(1, m_):
            u = u0 + (u1 - u0) * i / m_
            w.decal("Fresta", NAVY, rect(0.13, mid - 0.9, u, mid / 2 + 0.1), 0.05)
        if flat:
            w.decal("Friso", WHITE, rect(u1 - u0, 0.36, (u0 + u1) / 2, mid), 0.06)
            w.decal("Friso", WHITE, rect(u1 - u0, 0.6, (u0 + u1) / 2, 0.3), 0.06)
        else:
            w.box("Friso", WHITE, (u1 - u0, 0.42, 0.42), pos=((u0 + u1) / 2, mid, out))
            w.box("Friso", WHITE, (u1 - u0, 0.7, 0.3), pos=((u0 + u1) / 2, 0.35, out - 0.04))


def shell2(k):
    """A sala: o piso de caquinho, o papel florido, o lambri azul e o forro de madeira em gamela."""
    k.flat("Rejunte", CREAM, [(X0, BACK), (X1, BACK), (X1, Z1), (X0, Z1)])
    rng = random.Random(17)
    side, deep = 1.6, PORTAL  # o lado do caco (favo de mel com os cantos tortos)
    corner = {}

    def at_(i, j):  # o canto (i, j) da malha de triângulos, sorteado uma vez só: os cacos vizinhos dividem o canto
        if (i, j) not in corner:
            x, z = X0 - 1 + (i + 0.5 * (j % 2)) * side, 0.6 - j * side * 0.866
            corner[(i, j)] = (min(X1, max(X0, x + rng.uniform(-0.45, 0.45))), min(-0.02, max(deep, z + rng.uniform(-0.4, 0.4))))
        return corner[(i, j)]
    for j in range(0, 25):
        for i in range(0, 35):
            if (i - (j - j % 2) // 2 - j) % 3:
                continue  # só um em cada três pontos da malha é meio de caco
            odd = j % 2
            ring = [at_(i + 1, j), at_(i + odd, j - 1), at_(i - 1 + odd, j - 1), at_(i - 1, j), at_(i - 1 + odd, j + 1), at_(i + odd, j + 1)]
            gx, gz = sum(p[0] for p in ring) / 6, sum(p[1] for p in ring) / 6
            if abs(gx) < 1.2 and gz < -4.5 or gz > -0.2 or gz < deep + 0.2 or abs(gx) > 25.8 or math.hypot(gx - 16.0, gz + 9.9) < 3.2 or math.hypot(gx - 18.25, gz + 23.5) < 5.2 or gx > 22.4 and -14 < gz < -6:
                continue  # embaixo da passadeira, do tapete e do sofá, ou fora da sala
            r = rng.random()
            c = TERRA if r < 0.44 else TERRA_D if r < 0.8 else YELLOW if r < 0.92 else INK
            k.flat("Caquinho", c, [(gx + (x - gx) * 0.925, gz + (z - gz) * 0.925) for x, z in ring], y=0.03)
    # a passadeira de crochê, da porta ao arco
    k.flat("Passadeira", PINK, [(-2.9, -30.4), (2.9, -30.4), (2.9, -2.4), (-2.9, -2.4)], y=0.05)
    k.flat("Passadeira", CREAM, [(-2.4, -29.9), (2.4, -29.9), (2.4, -2.9), (-2.4, -2.9)], y=0.065)
    for i in range(9):
        z = -4.8 - 2.95 * i
        for r_, c in ((1.45, (TEAL, YELLOW, BLUE)[i % 3]), (0.85, WHITE), (0.4, RED)):
            k.flat("Passadeira", c, [(0, z - r_), (r_ * 1.35, z), (0, z + r_), (-r_ * 1.35, z)], y=0.08 + 0.015 * (r_ < 1) + 0.015 * (r_ < 0.5))
    for i in range(8):
        for z, s_ in ((-30.4, -1), (-2.4, 1)):
            x = -2.55 + 0.73 * i
            k.flat("Passadeira", WHITE, [(x - 0.3, z), (x + 0.3, z), (x, z + s_ * 0.75)], y=0.055)

    side = lambda u: EAVE
    low = lambda u: WAIN
    paper(wall(k, "left"), 0, -PORTAL, low, side, 0)
    paper(wall(k, "right"), PORTAL, 0, low, side, 1, skip=lambda u, y: -15.6 < u < -3.8 and 5 < y < 14.5)
    b = k.at((0, 0, PORTAL))
    paper(b, X0, -ARCH_W, low, roofline, 1, out=-0.03)  # o friso raso: a faixa livre da estante acaba 0,2 antes desta parede
    paper(b, -ARCH_W, ARCH_W, arch_top, roofline, 1)
    paper(b, ARCH_W, X1, low, roofline, 1, out=-0.03)
    f = wall(k, "front")
    cloth = lambda u, y: abs(u) < 9.6 and 10 < y < 15.2  # nenhuma flor atrás da faixa
    paper(f, X0, -3.7, low, roofline, 0, flat=True, skip=cloth)
    paper(f, -3.7, 3.7, lambda u: 9.2, roofline, 1, flat=True, skip=cloth)
    paper(f, 3.7, X1, low, roofline, 1, flat=True, skip=cloth)
    k.m.separate("Frente_Batente")
    frame = [(-3.35, 0), (-3.35, 8.85), (3.35, 8.85), (3.35, 0)]
    for a, c in zip(frame, frame[1:]):
        f.box("Frente_Batente", WHITE, (abs(c[0] - a[0]) + 0.7, abs(c[1] - a[1]) + 0.7 if a[1] != c[1] else 0.7, 0.5), pos=((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, 0.1), r=0.16)
    f.decal("Bordado", WHITE, soft(rect(20.5, 4.2, 0, 12.7), 0.8, 2), 0.06)
    letters(f, "Bordado", RED, "LEVA O CASAQUINHO!", 3.0, pos=(0, 12.6, 0.09), rot=(0, 0, -1.5), tol=0.017)
    # o forro em gamela: o pano reto no meio, os dois inclinados e as vigas acompanhando
    k.faces("Forro", SKYBLUE, [[(-BEND, H, PORTAL), (BEND, H, PORTAL), (BEND, H, Z1), (-BEND, H, Z1)],
                             [(BEND, H, PORTAL), (X1, EAVE, PORTAL), (X1, EAVE, Z1), (BEND, H, Z1)], [(X0, EAVE, PORTAL), (-BEND, H, PORTAL), (-BEND, H, Z1), (X0, EAVE, Z1)]])
    for i in range(1, 8):
        x = -BEND + 4 * i
        k.faces("Friso", WHITE, [[(x - 0.09, H - 0.03, PORTAL), (x + 0.09, H - 0.03, PORTAL), (x + 0.09, H - 0.03, Z1), (x - 0.09, H - 0.03, Z1)]])
    slope = math.degrees(math.atan2(H - EAVE, X1 - BEND))
    long_ = math.hypot(H - EAVE, X1 - BEND)
    for z in (-6.5, -14.5, -22.5):
        k.box("Viga", WOOD, (2 * BEND + 0.6, 1.0, 1.1), pos=(0, H - 0.5, z), r=0.16)
        for s_ in (-1, 1):
            k.box("Viga", WOOD, (long_, 1.0, 1.1), pos=(s_ * (BEND + X1) / 2, (H + EAVE) / 2 - 0.5, z), rot=(0, 0, -s_ * slope))
    for s_ in (-1, 1):
        k.box("Viga", WOOD, (1.0, 0.9, 31), pos=(s_ * BEND, H - 0.35, -15.6), rot=(0, 0, -s_ * slope / 2), r=0.14)
        k.box("Friso", WHITE, (0.6, 0.6, 31), pos=(s_ * (X1 - 0.2), EAVE - 0.1, -15.6), r=0.1)


def band(k, label, color, inner, outer, z0, z1):
    """Moldura que acompanha um vão: a frente, o lado de dentro e o de fora (os pontos sobem pela esquerda e descem pela direita)."""
    fs = []
    for i in range(len(inner) - 1):
        a, b, c, d = inner[i], inner[i + 1], outer[i + 1], outer[i]
        fs += [[(*a, z1), (*b, z1), (*c, z1), (*d, z1)], [(*a, z1), (*a, z0), (*b, z0), (*b, z1)], [(*d, z0), (*d, z1), (*c, z1), (*c, z0)]]
    k.faces(label, color, fs)


def arch_path(o, step=12):
    return [(-ARCH_W - o, 0.0), (-ARCH_W - o, SPRING)] + [((ARCH_W + o) * math.cos(math.radians(a)), SPRING + (RISE + o) * math.sin(math.radians(a))) for a in range(180 - step, 0, -step)] + [(ARCH_W + o, SPRING), (ARCH_W + o, 0.0)]


def portal(k):
    """O arco azul de teatro, com a renda na beira, a cortina de crochê aberta e, do lado do quintal, a fachada branca de telha."""
    w = k.at((0, 0, PORTAL))
    band(w, "Janelao", BLUE, arch_path(0), arch_path(1.1), BACK - PORTAL, 0.5)
    band(w, "Friso", WHITE, arch_path(1.1), arch_path(1.5), 0.0, 0.2)
    k.box("Soleira", SLAB_L, (2 * ARCH_W + 0.4, 0.16, 1.5), pos=(0, 0.02, (PORTAL + BACK) / 2), r=0.07)
    # a renda: biquinhos pendurados na beira de dentro do arco
    pts = [(ARCH_W * math.cos(math.radians(a)), SPRING + RISE * math.sin(math.radians(a))) for a in range(172, 7, -6)]
    for i, ((xa, ya), (xb, yb)) in enumerate(zip(pts, pts[1:])):
        xm, ym = (xa + xb) / 2, (ya + yb) / 2
        w.decal("Cortina", WHITE, [(xa, ya + 0.1), (xa, ya - 0.7), (xm, ym - 1.75), (xb, yb - 0.7), (xb, yb + 0.1)], 0.3)
        w.decal("Bordado", PINK, [(xm - 0.26, ym - 0.75), (xm, ym - 1.15), (xm + 0.26, ym - 0.75), (xm, ym - 0.35)], 0.33)
    # a cortina, presa com laço
    zc = PORTAL - 0.42  # dentro da grossura do arco: a faixa da máquina de dinheiro começa ali na frente
    for s_ in (-1, 1):
        label = "Balanca_Cortina%d" % (1 if s_ < 0 else 2)
        k.m.spin(label, (s_ * 13.2, 13.0, zc), (1, 0, 0))
        cols = 10
        def cp(t, c_):
            u = c_ / cols
            xt = 16.7 - 7.4 * u
            top_ = arch_top(min(xt, ARCH_W - 0.05)) + 0.3
            tie, foot = 16.7 - 1.9 * u, 16.9 - 3.5 * u
            if t <= 1:
                x, y = tie + (xt - tie) * (1 - t) ** 1.5, top_ + (5.4 - top_) * t
            else:
                x, y = tie + (foot - tie) * (t - 1) ** 0.7, 5.4 + (0.35 - 5.4) * (t - 1)
            wave = (0.32 if c_ % 2 else -0.3) * (0.45 if abs(t - 1) < 0.05 else 1.0)
            return (s_ * x, y + (0.45 * (c_ % 2) if t >= 2 else 0), zc + wave)
        ts = (0.0, 0.22, 0.48, 0.76, 1.0, 1.3, 2.0)
        fs = [[cp(tb, c_), cp(tb, c_ + 1), cp(ta, c_ + 1), cp(ta, c_)] for ta, tb in zip(ts, ts[1:]) for c_ in range(cols)]
        k.faces(label, WHITE, fs if s_ < 0 else [q[::-1] for q in fs])
        k.torus(label, PINK, 1.05, 0.2, pos=(s_ * 15.8, 5.4, zc), rot=(90, 0, 0), scale=(1, 1, 0.55), seg=11, tseg=3)
        for r_ in (28, -28):
            k.box(label, PINK, (1.2, 0.75, 0.24), pos=(s_ * 15.8 + (0.6 if r_ > 0 else -0.6), 5.4, zc + 0.45), rot=(0, 0, r_))
        k.ball(label, PINK, 0.34, pos=(s_ * 15.8, 5.4, zc + 0.52), seg=6, rings=3)
        for i in range(cols // 2):  # as flores bordadas na barra
            x = s_ * (16.6 - 3.1 * (i + 0.5) / (cols // 2))
            k.at((0, 0, zc + 0.36)).decal(label, PINK if i % 2 else BLUE, [(x, 1.1), (x + 0.27, 1.55), (x, 2.0), (x - 0.27, 1.55)])
    # o bordado do cofre, pendurado no alto do arco, no bastidor de madeira
    q = k.at((0, 17.7, PORTAL + 1.0), (3, 0, 1.2))
    q.slab("Moldura", WOOD, soft(rect(17.0, 3.9), 0.9, 3), 0.5, r=0.12)
    q.prism("Bordado", WHITE, soft(rect(15.9, 2.9), 0.6, 2), 0.12, pos=(0, 0, 0.26))
    letters(q, "Bordado", RED, "COFRINHO DA VÓ", 3.0, pos=(0, -0.08, 0.35), tol=0.014)
    for s_ in (-1, 1):
        q.decal("Bordado", PINK, [(s_ * 7.05, -0.8), (s_ * 7.05 + 0.6, 0.02), (s_ * 7.05 + 0.3, 0.45), (s_ * 7.05, 0.18), (s_ * 7.05 - 0.3, 0.45), (s_ * 7.05 - 0.6, 0.02)], 0.35)
    # do lado do quintal: a fachada branca de barrado azul e a beira do telhado
    g = k.at((0, 0, BACK), (0, 180, 0))
    n = 10
    for a, b in ((X0 - 0.6, -ARCH_W), (ARCH_W, X1 + 0.6)):
        g.faces("Fachada", WHITE, [[(a, 0, 0), (b, 0, 0), (b, roofline(b) + 0.4, 0), (a, roofline(a) + 0.4, 0)]])
        g.faces("Lambri", BLUE, [[(a, 0, 0.03), (b, 0, 0.03), (b, 3.2, 0.03), (a, 3.2, 0.03)]])
    for i in range(n):
        a, b = -ARCH_W + 2 * ARCH_W * i / n, -ARCH_W + 2 * ARCH_W * (i + 1) / n
        g.faces("Fachada", WHITE, [[(a, arch_top(a), 0), (b, arch_top(b), 0), (b, roofline(b) + 0.4, 0), (a, roofline(a) + 0.4, 0)]])
    band(g, "Janelao", BLUE, arch_path(0, 18), arch_path(0.9, 18), 0.0, 0.3)
    eave = [(X0 - 1.4, EAVE - 0.7), (-BEND, H + 0.1), (BEND, H + 0.1), (X1 + 1.4, EAVE - 0.7)]
    ridge = [(X0 - 1.4, EAVE + 0.5), (-BEND, H + 1.4), (BEND, H + 1.4), (X1 + 1.4, EAVE + 0.5)]
    band(g, "Telha", TERRA, eave, ridge, -0.2, 1.5)
    for (xa, ya), (xb, yb) in zip(eave, eave[1:]):
        m_ = max(2, round(math.hypot(xb - xa, yb - ya) / 2.6))
        for i in range(m_):
            t = (i + 0.5) / m_
            g.decal("Telha", TERRA_D, oval(1.12, 0.95, 9, xa + (xb - xa) * t, ya + (yb - ya) * t + 0.35), 1.53)


def hen(k, label, body, comb, beak, wing=None):
    """A galinha: bico para +X."""
    k.blob(label, body, 1.0, pos=(0, 1.15, 0), scale=(1.25, 0.95, 0.9), sub=2)
    k.lathe(label, body, [(0.62, 0), (0.42, 0.8), (0.4, 1.25), (0.0, 1.62)], pos=(0.82, 1.45, 0), rot=(0, 0, -14), seg=7)
    for x, y in ((1.0, 3.12), (1.24, 3.2), (1.46, 3.08)):
        k.ball(label, comb, 0.2, pos=(x, y, 0), scale=(0.9, 1.3, 0.6), seg=5, rings=3)
    k.ball(label, comb, 0.17, pos=(1.62, 2.42, 0), scale=(0.8, 1.5, 0.7), seg=5, rings=3)
    k.cyl(label, beak, 0.42, 0.17, r2=0.02, pos=(1.76, 2.72, 0), rot=(0, 0, -8), axis="X", seg=5)
    for i, (r_, h) in enumerate(((36, 1.7), (56, 1.9), (76, 1.6))):  # o rabo em leque
        k.ball(label, wing or body, 0.75, pos=(-1.35 - 0.1 * i, 1.55 + 0.4 * i, 0), scale=(1.05, 0.44, 0.24), rot=(0, 0, -r_), seg=6, rings=4)
    for s_ in (-1, 1):
        k.ball(label, wing or body, 0.62, pos=(-0.1, 1.2, s_ * 0.78), scale=(1.25, 0.72, 0.35), rot=(0, 0, -14), seg=6, rings=4)
        k.ball(label, INK, 0.1, pos=(1.36, 2.84, s_ * 0.33), seg=4, rings=2)
        k.wire(label, beak, [(0.05, 0.5, s_ * 0.3), (0.1, 0, s_ * 0.3), (0.45, 0, s_ * 0.3)], 0.08, seg=3)


def ground2(x, z):
    d = max(0.0, -z - 47)
    side = max(0.0, abs(x) - 33)
    return 0.1 * d + 0.0024 * d * d + 0.14 * side


def yard(k):
    """Lá fora: a serra, as nuvens, o pasto com a vaquinha, a casinha de longe e o cata-vento."""
    center = (0.0, 6.0, -30.0)
    sky(k, center, 104.0, (0.0, -1.0, 0.02), MORNING, flat=True)
    W1, W2 = rgb(150, 160, 166), rgb(108, 138, 158)
    for at_, w, h, c, s_ in (((-34, 24, -112), 34, 8.5, W1, 1), ((-6, 38, -112), 26, 6, W2, 2), ((27, 30, -110), 30, 8, W1, 3), ((62, 22, -98), 26, 6, W2, 4), ((-74, 26, -84), 34, 9, W1, 5), ((92, 30, -34), 34, 9, W1, 6), ((-94, 34, -30), 32, 8, W1, 7)):
        cloud(k, c, center, at_, w, h, s_)
    k.at((-8.0, 21.0, -113), (0, 4, 0)).decal("Ceu", rgb(240, 180, 70), oval(4.4, 4.4, 16), mat=NEON)  # o sol da manhã, no alto do cofre
    far = [(-110, -10), (110, -10), (110, 16), (84, 24), (66, 14), (50, 20), (34, 12), (18, 15), (2, 9), (-14, 14), (-30, 25), (-46, 17), (-64, 26), (-84, 16), (-110, 20)]
    near = [(-110, -10), (110, -10), (110, 10), (88, 15), (64, 9), (42, 13), (20, 7), (-2, 10), (-24, 6), (-48, 12), (-74, 8), (-110, 14)]
    for M in (((0, 0, -120), (0, 0, 0)), ((101, 0, -20), (0, -90, 0)), ((-101, 0, -20), (0, 90, 0))):
        steps = 2 if M[0][0] else 3
        k.at(*M).decal("Ceu", rgb(50, 96, 140), soft(far, 6.0, steps), mat=NEON)
        k.at(*M).decal("Ceu", rgb(38, 102, 82), soft(near, 6.0, steps), z=2.5, mat=NEON)
    # o pasto sobe até a serra, com faixas de dois verdes
    us, vs = (-104, -62, -44, -32, -22, -10, 4, 18, 32, 44, 66, 104), (10, -14, -30, -44.6, -54, -64, -76, -92, -112)
    for j, (c, d) in enumerate(zip(vs, vs[1:])):
        loops = [[(a, ground2(a, c), c), (b, ground2(b, c), c), (b, ground2(b, d), d), (a, ground2(a, d), d)] for a, b in zip(us, us[1:]) if c <= -44.6 or a >= 32 or b <= -32]
        k.faces("Grama", (GREEN, G_LIGHT)[j % 2], loops)
    for s_ in (-1, 1):
        k.flat("Grama", GREEN, [(s_ * 27.2, 10), (s_ * 32, 10), (s_ * 32, -44.6), (s_ * 27.2, -44.6)])
    trail = [(1.5, -45, 1.5), (3.0, -52, 1.4), (0.5, -60, 1.35), (4.5, -70, 1.2), (12, -82, 1.0), (15, -96, 0.8)]
    for (xa, za, wa), (xb, zb, wb) in zip(trail, trail[1:]):
        k.faces("Trilha", rgb(236, 196, 130), [[(xa - wa, ground2(xa, za) + 0.12, za), (xa + wa, ground2(xa, za) + 0.12, za), (xb + wb, ground2(xb, zb) + 0.12, zb), (xb - wb, ground2(xb, zb) + 0.12, zb)]])
    # o cata-vento de puxar água
    cx, cz = 15.5, -80.0
    cy = ground2(cx, cz)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.wire("Catavento", GREY, [(cx + sx * 1.6, cy, cz + sz * 1.6), (cx + sx * 0.2, cy + 12, cz + sz * 0.2)], 0.17, seg=3)
    for h_, r_ in ((4.0, 1.15), (8.0, 0.68)):
        k.box("Catavento", GREY, (2 * r_, 0.2, 2 * r_), pos=(cx, cy + h_, cz))
    k.m.spin("Gira_Catavento", (cx, cy + 12.4, cz + 0.9), (0, 0, 1))
    q = k.at((cx, cy + 12.4, cz + 0.9), (0, 0, 0), 1.2)
    for i in range(10):
        a = q.at((0, 0, 0), (0, 0, 36 * i))
        a.faces("Gira_Catavento", (RED, WHITE)[i % 2], [[(-0.22, 0.7, 0), (0.22, 0.7, 0.1), (0.85, 3.6, 0.35), (-0.55, 3.6, -0.1)]])
    q.ball("Gira_Catavento", RED, 0.6, seg=7, rings=4)
    # a casinha de longe, as árvores redondas e as vaquinhas
    for x, z, yaw, size in ((-15, -86, 14, 1.0), (44, -92, -20, 1.15)):
        q = k.at((x, ground2(x, z), z), (0, yaw, 0), size)
        q.box("Cerca", WHITE, (8, 5, 6), pos=(0, 2.4, 0))
        q.prism("Telha", TERRA, [(-5, 0), (5, 0), (0, 3.4)], 7.2, pos=(0, 4.8, 0))
        q.box("Janelao", BLUE, (1.5, 3.0, 0.2), pos=(1.6, 1.6, 3.05))
        q.box("Janelao", BLUE, (1.6, 1.6, 0.2), pos=(-1.9, 2.8, 3.05))
    for x, z, yaw in ((8.5, -63, 200), (-6.5, -68, 20)):
        v = k.at((x, ground2(x, z) + 0.1, z), (0, yaw, 0), 1.15)
        v.ball("Cerca", WHITE, 1.45, pos=(0, 2.4, 0), scale=(1.35, 0.8, 0.72), seg=8, rings=4)
        v.ball("Cerca", WHITE, 0.78, pos=(2.15, 3.15, 0), scale=(1.05, 0.95, 0.8), seg=7, rings=4)
        v.ball("Focinho", PINK, 0.5, pos=(2.85, 2.85, 0), scale=(0.8, 0.85, 1.1), seg=6, rings=3)
        for s_ in (-1, 1):
            v.faces("Fresta", INK, [[(2.0, 3.6, s_ * 0.45), (2.1, 3.95, s_ * 1.25), (2.3, 3.35, s_ * 0.6)][::d] for d in (1, -1)])
        for a in (-1.15, 1.15):
            for b in (-0.5, 0.5):
                v.cyl("Fresta", INK, 1.7, 0.24, pos=(a, 0.85, b), seg=3)
        v.ball("Fresta", INK, 0.8, pos=(-0.55, 2.7, 0), scale=(1.0, 0.85, 1.36), seg=6, rings=4)
    for x, z, r, sub_ in ((-30, -58, 4.2, 2), (26, -56, 3.4, 2), (-41, -72, 5.0, 1), (38, -70, 4.6, 1), (21, -72, 3.0, 2), (-24, -76, 3.6, 2), (36, -38, 4.2, 1), (-36, -40, 4.4, 1)):
        y = ground2(x, z)
        k.cyl("Tronco", DWOOD, r * 1.1, r * 0.17, pos=(x, y + r * 0.5, z), seg=6)
        k.blob("Copa", LEAF, r, pos=(x, y + r * 1.55, z), scale=(1.1, 0.95, 1), sub=sub_, lumps=0.08, seed=int(x))


def garden(k):
    """O fundo da sala: a grama, as pedras até o cofre, a cerca branca, os girassóis e o galinheiro dos ovos de ouro."""
    k.flat("Gramado", GREEN, [(X0 - 1.2, -44.6), (X1 + 1.2, -44.6), (X1 + 1.2, BACK), (X0 - 1.2, BACK)])
    rng = random.Random(8)
    for x, z, r in ((-11.4, -33.6, 1.0), (-13.0, -35.3, 0.8), (11.6, -33.8, 1.05), (13.6, -35.0, 0.85), (15.6, -34.2, 0.95), (12.0, -37.2, 0.8), (-11.6, -38.6, 0.85), (17.6, -35.4, 0.8)):  # as pedras do caminho
        pts = [(x + r * rng.uniform(0.85, 1.15) * math.cos(math.radians(a)), z + r * rng.uniform(0.7, 0.95) * math.sin(math.radians(a))) for a in range(0, 360, 45)]
        k.flat("Pedra", SLAB_L, pts, y=0.1)
    for i in range(46):  # tufos e margaridas
        x, z = rng.uniform(-25, 25), rng.uniform(-43.4, -32.8)
        if abs(x) < 9.6 or (abs(x) < 17 and z > -36):
            continue
        for a in (-0.22, 0.0, 0.22):
            k.faces("Tufo", G_LIGHT, [[(x + a - 0.12, 0, z), (x + a + 0.12, 0, z), (x + a * 1.9, rng.uniform(0.5, 0.85), z)]])
        if i % 3 == 0:
            k.flat("Margarida", WHITE, oval(0.36, 0.36, 6, x + 0.5, z + 0.3), y=0.12)
            k.flat("Margarida", YELLOW, oval(0.15, 0.15, 5, x + 0.5, z + 0.3), y=0.15)
    # a cerca branca de pontinha
    def pickets(q, n, step):
        for i in range(n):
            x = step * i
            o = [(x - 0.42, 0.2), (x + 0.42, 0.2), (x + 0.42, 2.7), (x, 3.3), (x - 0.42, 2.7)]
            q.faces("Cerca", WHITE, [[(a, b, 0.14) for a, b in o]] + [[(*o[j], -0.1), (*o[(j + 1) % 5], -0.1), (*o[(j + 1) % 5], 0.14), (*o[j], 0.14)] for j in range(1, 5)])
        for y in (0.9, 2.1):
            q.box("Cerca", WHITE, (step * n, 0.36, 0.2), pos=(step * (n - 1) / 2, y, -0.12))
    pickets(k.at((-25.6, 0, -44.2)), 35, 1.5)
    pickets(k.at((26.2, 0, -43.6), (0, -90, 0)), 8, 1.5)
    pickets(k.at((-26.2, 0, -33.1), (0, 90, 0)), 8, 1.5)
    # os girassóis, na cerca, dos dois lados do cofre
    for i, (x, h, r_) in enumerate(((-10.6, 5.4, 10), (-12.6, 6.4, -6), (-14.4, 5.0, 8), (10.3, 6.0, -8), (12.2, 5.0, 6), (22.6, 5.8, 10), (24.6, 4.8, -6))):
        k.wire("Tufo", G_LIGHT, [(x, 0, -43.5), (x + 0.15, h * 0.5, -43.5), (x, h, -43.45)], 0.14, seg=3)
        for s_ in (-1, 1):
            k.faces("Tufo", G_LIGHT, [[(x, h * (0.38 + 0.1 * s_), -43.35), (x + s_ * 0.9, h * (0.38 + 0.1 * s_) + 0.15, -43.2), (x + s_ * 1.35, h * (0.38 + 0.1 * s_) + 0.75, -43.2), (x + s_ * 0.35, h * (0.38 + 0.1 * s_) + 0.65, -43.3)][::1 if s_ > 0 else -1]])
        q = k.at((x, h, -43.3), (-10, 0, r_))
        pts = [((1.35 if j % 2 == 0 else 0.85) * math.cos(math.radians(15 * j)), (1.35 if j % 2 == 0 else 0.85) * math.sin(math.radians(15 * j))) for j in range(24)]
        q.faces("Girassol", YELLOW, [[(0, 0, 0.05), (*pts[j], 0), (*pts[(j + 1) % 24], 0)] for j in range(24)])
        q.dome("Miolo", DWOOD, 0.62, 0.26, pos=(0, 0, 0.05), rot=(90, 0, 0), seg=8, rings=1)
    # o galinheiro: a galinha chocando ovo de ouro
    c = k.at((21.4, 0, -36.2), (0, -52, 0))  # a boca olha para o cofre
    c.box("Galinheiro", RED, (6.0, 0.5, 4.6), pos=(0, 2.1, 0), r=0.1)
    for x in (-2.6, 2.6):
        for z in (-1.9, 1.9):
            c.box("Poleiro", WOOD, (0.45, 2.0, 0.45), pos=(x, 1.0, z))
    for x in (-2.8, 2.8):
        c.box("Galinheiro", RED, (0.4, 4.2, 4.4), pos=(x, 4.4, 0))
    c.box("Galinheiro", RED, (6.0, 4.2, 0.4), pos=(0, 4.4, -2.0))
    c.box("Galinheiro", RED, (6.0, 1.0, 0.4), pos=(0, 6.0, 2.0))
    for s_ in (-1, 1):
        c.box("Telha", TERRA, (4.4, 0.45, 5.8), pos=(s_ * 1.75, 7.35, 0), rot=(0, 0, -s_ * 33), r=0.1)
    c.prism("Galinheiro", RED, [(-3.0, 6.4), (3.0, 6.4), (0, 8.3)], 4.2)
    c.box("Poleiro", WOOD, (1.7, 0.2, 4.4), pos=(-1.4, 1.05, 3.9), rot=(29, 0, 0))
    for i in range(4):
        c.box("Poleiro", LWOOD, (1.7, 0.16, 0.2), pos=(-1.4, 0.45 + 0.46 * i, 5.0 - 0.86 * i), rot=(29, 0, 0))
    c.torus("Palha", CARD, 1.45, 0.5, pos=(0.5, 2.75, 0.5), scale=(1.1, 0.8, 1), seg=12, tseg=5)
    for x, z, y in ((0.2, 1.0, 3.0), (0.95, 1.05, 2.95), (0.6, 1.55, 2.85), (-0.35, 0.9, 2.85), (1.5, 0.6, 2.85)):
        c.ball("Ouro", YELLOW, 0.42, pos=(x, y, z), scale=(0.9, 1.2, 0.9), seg=6, rings=4, mat=METAL)
    k.m.spin("Balanca_Galinha", tuple(c.spot(0.5, 3.1, 0.0)), (0, 0, 1))
    hen(c.at((0.4, 2.75, -0.1), (0, -62, 0), 1.05), "Balanca_Galinha", WHITE, RED, ORANGE)
    q = c.at((0, 6.05, 2.26))
    letters(q, "Cerca", WHITE, "NÃO CONTE À VÓ", 0.98, pos=(0, 0, 0), tol=0.02)
    for x, z, yaw in ((12.9, -39.6, 30), (14.6, -40.6, 110), (13.4, -41.6, -40)):  # os pintinhos
        p = k.at((x, 0, z), (0, yaw, 0), 1.15)
        p.ball("Pintinho", YELLOW, 0.5, pos=(0, 0.45, 0), scale=(1.15, 0.9, 1), seg=7, rings=4)
        p.ball("Pintinho", YELLOW, 0.33, pos=(0.42, 1.02, 0), seg=6, rings=4)
        p.box("Bico", ORANGE, (0.22, 0.14, 0.16), pos=(0.78, 0.98, 0))


def clothesline(k):
    """O varal da vó: o lençol de florzinha, a colcha de retalho, a calçola e a camisa listrada do neto."""
    A, B = (10.4, 9.4, -43.0), (25.0, 9.2, -39.6)
    for p in (A, B):
        k.cyl("Tronco", DWOOD, 9.6, 0.24, pos=(p[0], 4.7, p[2]), seg=6)
        k.box("Tronco", DWOOD, (0.25, 0.25, 2.0), pos=(p[0], p[1], p[2]))
    line = sag(A, B, 0.6, 8)
    k.wire("Fio", CREAM, line, 0.05, seg=3)
    way = (B[0] - A[0], 0, B[2] - A[2])
    yaw = math.degrees(math.atan2(-way[2], way[0]))
    k.m.spin("Balanca_Lencol1", along(line, 100, 2.6)[0][0], way)
    k.m.spin("Balanca_Lencol2", along(line, 100, 6.9)[0][0], way)
    for dist, kind, label in ((2.6, "lencol", "Balanca_Lencol1"), (6.9, "colcha", "Balanca_Lencol2"), (10.6, "calcola", "Balanca_Lencol1"), (13.2, "camisa", "Balanca_Lencol2")):
        q = k.at(along(line, 100, dist)[0][0], (0, yaw, 0))
        if kind in ("lencol", "colcha"):
            wide, tall, n, m_ = (1.95, 5.6, 6, 4) if kind == "lencol" else (1.8, 4.8, 4, 4)
            def cloth(i, j):
                u, v = i / n, j / m_
                return (-wide + 2 * wide * u, -tall * v, 0.34 * v * math.sin(2 * math.pi * 1.5 * u + 0.8) + 0.05)
            for i in range(n):
                for j in range(m_):
                    f = [cloth(i, j + 1), cloth(i + 1, j + 1), cloth(i + 1, j), cloth(i, j)]
                    q.faces(label, WHITE if kind == "lencol" else (RED, YELLOW, TEAL, PINK)[(i + 2 * j) % 4], [f])
                    q.faces(label, WHITE, [[(x, y, z - 0.04) for x, y, z in f[::-1]]])
            if kind == "lencol":
                for i in range(6):
                    x, y = (-1.2, 0.1, 1.3)[i % 3], -1.3 - 1.0 * i * 0.72
                    q.decal(label, PINK, oval(0.3, 0.3, 6, x, y), 0.46)
        elif kind == "calcola":
            q.prism(label, PINK, [(-1.0, 0), (-1.25, -2.1), (-0.25, -2.1), (0, -1.1), (0.25, -2.1), (1.25, -2.1), (1.0, 0)], 0.2)
        else:
            shirt(q.at((0, 0, 0), (0, 0, 0), 1.15), label, WHITE)
            for y in (-0.85, -1.4, -1.95):
                q.box(label, INK, (1.55, 0.24, 0.24), pos=(0, y, 0))


def treehouse(k):
    """A mangueira carregada que cresce dentro de casa e, nela, a casa na árvore do neto: o CLUBE DO ASSALTO."""
    tx, tz = -17.8, -39.4
    k.add("Tronco", DWOOD, lp.shape_sweep, Matrix.Identity(4), "", points=[(tx, -0.6, tz), (tx, 1.2, tz), (tx + 0.35, 5.0, tz - 0.2), (tx - 0.2, 10.0, tz), (tx, 14.5, tz)], radius=[2.7, 1.75, 1.35, 1.3, 1.6], segments=10, caps=False)
    for a in (20, 95, 170, 250, 320):  # as raízes
        t = math.radians(a)
        k.wire("Tronco", DWOOD, [(tx + 1.1 * math.cos(t), 1.1, tz + 1.1 * math.sin(t)), (tx + 2.6 * math.cos(t), 0.25, tz + 2.6 * math.sin(t)), (tx + 3.5 * math.cos(t), -0.2, tz + 3.5 * math.sin(t))], 0.44, seg=4)
    for a, b, r_ in (((tx, 11.5, tz), (tx + 7.6, 15.6, tz + 1.8), 0.62), ((tx, 12.2, tz), (tx - 6.0, 16.5, tz + 1.6), 0.6), ((tx, 12.5, tz), (tx + 1.0, 18.5, tz - 2.0), 0.7)):
        k.wire("Tronco", DWOOD, [a, tuple((p + q) / 2 + (0.5 if i == 1 else 0) for i, (p, q) in enumerate(zip(a, b))), b], r_, seg=6)
    # a copa, em bolotas
    for x, y, z, r, c, sub_, seed in ((0.5, 20.0, -1.4, 7.4, GREEN, 2, 3), (7.2, 18.0, 0.0, 4.9, LEAF, 2, 4), (-6.6, 18.4, 1.0, 4.8, LEAF, 2, 5), (-1.6, 18.0, 3.0, 4.0, GREEN, 2, 6), (3.2, 24.6, -2.4, 5.2, LEAF, 1, 7), (11.0, 20.2, -2.4, 3.8, GREEN, 2, 8)):
        k.blob("Copa", c, r, pos=(tx + x, y, tz + z), scale=(1.12, 0.84, 1.0), sub=sub_, lumps=0.09, seed=seed)
    for i, (x, y, z) in enumerate(((9.4, 14.4, 2.8), (7.6, 13.6, 3.4), (5.6, 14.6, 4.2), (3.2, 14.3, 5.6), (1.0, 13.9, 6.0), (-1.4, 14.0, 6.1), (-3.8, 14.6, 5.4), (-6.2, 14.5, 4.6), (-8.8, 15.2, 3.4))):
        k.wire("Tronco", DWOOD, [(tx + x, y + 2.2, tz + z - 0.5), (tx + x, y + 0.7, tz + z)], 0.06, seg=3)
        k.ball("Manga", ORANGE if i % 3 else YELLOW, 0.86, pos=(tx + x, y, tz + z), scale=(0.9, 1.2, 0.9), seg=6, rings=4)
    # o tablado
    y = 9.4
    xa, xb, za, zb = -25.4, -11.4, -43.6, -35.4
    n = 9
    for i in range(n):
        x = xa + (xb - xa) * (i + 0.5) / n
        k.box("Tabuado", LWOOD if i % 2 else WOOD, ((xb - xa) / n - 0.12, 0.36, zb - za + (0.5 if i % 3 else 0)), pos=(x, y, (za + zb) / 2), rot=(0, (i % 3 - 1) * 0.8, 0))
    for z in (za + 1.2, zb - 1.0):
        k.box("Tronco", DWOOD, (xb - xa + 0.6, 0.55, 0.6), pos=((xa + xb) / 2, y - 0.45, z))
    for x in (xa + 0.6, xb - 0.6):
        k.wire("Tronco", DWOOD, [(x, y - 0.6, zb - 1.0), (tx + (1.0 if x > tx else -1.0), 4.4, tz + 0.6)], 0.32, seg=5)
    for x, z in ((xa + 0.3, zb + 0.1), ((xa + xb) / 2 - 2.2, zb + 0.1), (xb - 0.3, zb + 0.1), (xb - 0.3, za + 0.5)):  # o parapeito de corda
        k.lathe("Tronco", DWOOD, [(0.27, 0), (0.25, 3.1), (0, 3.6)], pos=(x, y, z), seg=6)
    for h_ in (1.5, 2.8):
        for a, b in (((xa + 0.3, y + h_, zb + 0.1), ((xa + xb) / 2 - 2.2, y + h_, zb + 0.1)), ((xb - 0.3, y + h_, zb + 0.1), (xb - 0.3, y + h_, za + 0.5))):
            k.wire("Corda", CREAM, sag(a, b, 0.3, 3), 0.11, seg=3)
    # a cabaninha, de ripa colorida e telhado de zinco... de caixote
    h = k.at((-22.6, y + 0.2, -40.4), (0, 24, 0))
    for i in range(5):
        c = (TEAL, YELLOW, PINK, BLUE, ORANGE)[i]
        if i != 2:
            h.box("Cabana", c, (1.0, 4.6, 0.26), pos=(-2.1 + 1.05 * i, 2.3, 1.9), rot=(0, 0, (i % 3 - 1) * 1.6))
    h.box("Cabana", PINK, (1.0, 1.3, 0.26), pos=(0, 4.0, 1.9))
    h.quad("Fresta", INK, 1.6, 3.4, pos=(0, 1.7, 1.72))
    for s_, c in ((-1, TEAL), (1, ORANGE)):
        h.box("Cabana", c, (0.26, 4.4, 3.8), pos=(s_ * 2.55, 2.2, 0))
        h.box("Telha", TERRA, (3.6, 0.32, 5.0), pos=(s_ * 1.5, 5.45, 0.1), rot=(0, 0, -s_ * 27))
    p = k.at(((xa + xb) / 2 + 2.6, y + 1.55, zb + 0.32), (0, 0, -3))  # a placa do clube, no parapeito
    p.slab("Placa", WOOD, soft(rect(8.2, 2.7), 0.35, 2), 0.3, r=0.08)
    letters(p, "Placa", WHITE, "CLUBE DO ASSALTO", 1.32, pos=(0, 0.42, 0.18), tol=0.018)
    letters(p, "Placa", YELLOW, "POLÍCIA NÃO ENTRA", 0.94, pos=(0, -0.72, 0.18), tol=0.02)
    # os degraus pregados no tronco
    for i in range(6):
        t = i / 5
        k.box("Tabuado", LWOOD, (2.5 - 0.1 * (i % 2), 0.34, 0.5), pos=(tx + 0.25 * math.sin(3 * t), 1.6 + 1.25 * i, tz + 1.95 - 0.55 * min(1.0, 2.2 * t)), rot=(0, 0, (i % 3 - 1) * 5))
    # a bandeira de ladrão
    fx, fz = xb - 0.3, za + 0.5
    k.wire("Tronco", DWOOD, [(fx, y + 2.4, fz), (fx, y + 5.4, fz)], 0.13, seg=4)
    k.m.spin("Balanca_Bandeira", (fx, y + 5.2, fz), (0, 1, 0))
    q = k.at((fx, y + 4.35, fz + 0.05))
    for z, r_ in ((0.0, 1), (-0.04, -1)):
        q.faces("Balanca_Bandeira", INK, [[(0, -0.95, z), (1.5, -0.8, z + 0.25), (1.5, 0.95, z + 0.25), (0, 0.95, z)][::r_], [(1.5, -0.8, z + 0.25), (3.1, -0.95, z - 0.1), (3.1, 0.8, z - 0.1), (1.5, 0.95, z + 0.25)][::r_]])
    for x in (1.1, 2.0):
        q.decal("Balanca_Bandeira", WHITE, oval(0.32, 0.25, 7, x, 0.2), 0.32)
    q.decal("Balanca_Bandeira", RED, [(0.9, -0.55), (2.2, -0.55), (2.0, -0.28), (1.1, -0.28)], 0.32)
    # o balanço de pneu
    k.m.spin("Balanca_Pneu", (-11.6, 14.6, -36.4), (0, 0, 1))
    k.wire("Balanca_Pneu", CREAM, [(-11.6, 14.6, -36.4), (-11.6, 4.1, -36.4)], 0.11, seg=4)
    k.torus("Balanca_Pneu", INK, 1.2, 0.46, pos=(-11.6, 2.6, -36.4), rot=(90, 0, 35), seg=12, tseg=5)
    # o balde que sobe o dinheiro
    k.m.spin("Balanca_Balde", (-12.6, 13.6, -34.6), (1, 0, 0))
    k.wire("Balanca_Balde", CREAM, [(-12.6, 13.6, -34.6), (-12.6, 7.0, -34.6)], 0.07, seg=3)
    b = k.at((-12.6, 5.2, -34.6))
    b.lathe("Balanca_Balde", BLUE, [(0.6, 0), (0.86, 1.3), (0.7, 1.2), (0, 1.1)], seg=10)
    b.wire("Balanca_Balde", STEEL, [(-0.82, 1.2, 0), (-0.5, 1.75, 0), (0, 1.95, 0), (0.5, 1.75, 0), (0.82, 1.2, 0)], 0.06, seg=3)
    b.ball("Balanca_Balde", YELLOW, 0.62, pos=(0, 1.2, 0), scale=(1, 0.65, 1), seg=8, rings=4, mat=METAL)
    # o gato na beira do tablado, com o rabo pendurado
    g = k.at((-13.0, y + 0.2, zb + 0.25))
    g.ball("Gato", GREY, 0.95, pos=(0, 0.62, 0), scale=(1.75, 0.8, 0.85), seg=9, rings=5)
    h = g.at((1.5, 1.0, 0.18), (0, -20, -8))
    h.ball("Gato", GREY, 0.74, scale=(1.05, 0.9, 0.95), seg=8, rings=5)
    for s_ in (-1, 1):
        h.prism("Gato", GREY, [(-0.28, 0), (0.28, 0), (0, 0.6)], 0.2, pos=(0.05, 0.5, s_ * 0.38), rot=(0, 90, 0))
        h.wire("Fresta", INK, [(0.5, 0.12, s_ * 0.5), (0.66, 0.02, s_ * 0.4), (0.72, 0.12, s_ * 0.26)], 0.05, seg=3)
    h.ball("Focinho", PINK, 0.13, pos=(0.8, -0.04, 0), seg=5, rings=3)
    for x in (-0.6, 0.7):
        g.ball("Gato", GREY, 0.3, pos=(x + 0.05, -0.12, 0.8), scale=(0.95, 2.7, 0.95), rot=(-10, 0, 0), seg=6, rings=5)
    k.m.spin("Balanca_Rabo", tuple(g.spot(-1.45, 0.55, 0.3)), (0, 0, 1))
    g.tube("Balanca_Rabo", GREY, [(-1.4, 0.55, 0.3), (-1.95, 0.25, 0.75), (-2.0, -1.0, 0.8), (-1.7, -2.0, 0.8), (-2.05, -2.7, 0.8)], 0.2, seg=6)


def stage2(k):
    """O palco: tablado de madeira com a toalhinha de crochê gigante caindo na frente."""
    x0, x1, z0, z1, top = STAGE
    k.slab("Palco", WOOD, soft([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 1.8, 4), top, pos=(0, top / 2, 0), plane="XZ", r=0.14)
    cz = (z0 + z1) / 2
    n = 40
    ring = []
    for i in range(n):
        a = 2 * math.pi * i / n
        f = 1.0 if i % 2 == 0 else 0.93
        ring.append((8.2 * f * math.cos(a), cz + 5.0 * f * math.sin(a)))
    k.faces("Crochet", WHITE, [[(0, top + 0.05, cz), (ring[(i + 1) % n][0], top + 0.05, ring[(i + 1) % n][1]), (ring[i][0], top + 0.05, ring[i][1])] for i in range(n)])
    for rr, m_, c in ((0.8, 20, PINK), (0.56, 14, SKYBLUE), (0.34, 8, PINK)):
        for i in range(m_):
            a = 2 * math.pi * (i + 0.5) / m_
            x, z, s_ = 8.2 * rr * math.cos(a), cz + 5.0 * rr * math.sin(a), 0.42
            k.flat("Crochet", c, [(x - s_, z), (x, z - s_), (x + s_, z), (x, z + s_)], y=top + 0.08)
    f = k.at((0, 0, z1 + 0.04))
    for i in range(9):  # os biquinhos que caem na frente
        x = -6.0 + 1.5 * i
        f.decal("Crochet", WHITE, [(x - 0.75, top + 0.04), (x - 0.62, top - 0.3), (x, top - 0.68), (x + 0.62, top - 0.3), (x + 0.75, top + 0.04)], 0.03)
        f.decal("Crochet", PINK, [(x - 0.2, top - 0.2), (x, top - 0.42), (x + 0.2, top - 0.2), (x, top + 0.0)], 0.05)
    for x, z, tone in ((-12.6, -33.2, PINK),):  # o vaso de gerânio, fora da rampinha do palco
        if True:
            q = k.at((x, 0, z))
            q.lathe("Vaso", TERRA, [(0.7, 0), (1.05, 1.5), (1.2, 1.55), (1.2, 1.9), (0, 1.75)], seg=10)
            q.blob("Copa", LEAF, 1.15, pos=(0, 2.4, 0), scale=(1.1, 0.75, 1.1), sub=1, seed=3)
            for i in range(6):
                a = math.radians(72 * i)
                far_ = 0.0 if i == 5 else 0.95
                q.ball("Geranio", tone, 0.45, pos=(far_ * math.cos(a), 2.95 + 0.25 * (i % 2) + (0.25 if i == 5 else 0), far_ * math.sin(a)), seg=6, rings=3)


def granny(k, xs, prof, seed=0):
    """Colcha de quadradinhos de crochê sobre um perfil (z, y): cada quadrado com três cores."""
    tones = [RED, TEAL, YELLOW, BLUE, ORANGE, GREEN]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, ((z0, y0), (z1, y1)) in enumerate(zip(prof, prof[1:])):
            P = [Vector((a, y0, z0)), Vector((b, y0, z0)), Vector((b, y1, z1)), Vector((a, y1, z1))]
            mid = sum(P, Vector()) / 4
            nn = (P[1] - P[0]).cross(P[2] - P[1]).normalized()
            for f, c, lift in ((1.0, WHITE, 0.0), (0.82, tones[(i * 2 + j * 3 + seed) % 6], 0.03), (0.42, tones[(i + j * 5 + seed + 2) % 6], 0.06)):
                k.faces("Quadradinho", c, [[tuple(mid + (p - mid) * f + nn * lift) for p in P]])


def living2(k):
    """A sala: o sofá com a colcha de crochê, o abajur, a mesinha do café com o serrote no bolo e a vitrola."""
    q = k.at((23.3, 0, -10.0), (0, -90, 0), 0.88)  # x ao longo da parede, +z para a sala
    q.box("Sofa", PINK, (10.4, 1.7, 4.4), pos=(0, 1.35, 0), r=0.3)
    q.box("Sofa", PINK, (10.0, 4.4, 1.5), pos=(0, 4.0, -1.6), rot=(-7, 0, 0), r=0.65, seg=2)
    for s_ in (-1, 1):
        q.cyl("Sofa", PINK, 4.3, 0.95, pos=(s_ * 5.0, 3.35, 0.1), axis="Z", seg=12, bevel=0.16)
        q.box("Sofa", PINK, (1.6, 2.6, 4.2), pos=(s_ * 5.0, 1.9, 0.05), r=0.16)
        q.box("Almofada", RED, (4.2, 1.05, 3.5), pos=(s_ * 2.12, 2.6, 0.45), r=0.4, seg=2)
        for z in (-1.6, 1.7):
            q.box("Pe", DWOOD, (0.5, 0.6, 0.5), pos=(s_ * 4.6, 0.3, z))
        q.at((s_ * 5.0, 4.33, 0.6)).flat("Crochet", WHITE, oval(0.85, 1.2, 10), y=0.02)
    granny(q, [-3.6, -2.4, -1.2, 0.0, 1.2], [(1.0, 3.25), (-0.35, 3.3), (-0.62, 4.5), (-0.85, 5.7), (-1.15, 6.5), (-2.3, 6.55), (-2.75, 5.6)])
    cushion(q.at((3.3, 4.2, -0.35), (-16, 0, 12)).at((0, 0, 0), (90, 0, 0)), "Almofada", YELLOW, 2.3, 2.2, 0.75)
    # o abajur
    a = k.at((23.9, 0, -2.9), (0, 0, 0), 0.92)
    a.lathe("Abajur", YELLOW, [(1.1, 0), (0.9, 0.3), (0.2, 0.45), (0.16, 6.6), (0, 6.7)], seg=9)
    a.lathe("Abajur", PINK, [(1.9, 6.3), (1.05, 8.6), (0, 8.65)], seg=12)
    a.lathe("Neon", WARM, [(0, 6.5), (1.78, 6.42), (1.78, 6.3), (0, 6.3)], seg=10, mat=NEON)
    a.torus("Abajur", YELLOW, 1.88, 0.12, pos=(0, 6.3, 0), rot=(0, 0, 0), seg=12, tseg=3)
    # o tapete e a mesinha
    rug(k, 16.0, -9.9, 4.7, [TEAL, CREAM, TEAL, YELLOW, CREAM], seg=20)
    t = k.at((16.2, 0, -9.9))
    t.lathe("Mesinha", WOOD, [(1.2, 0), (0.95, 0.25), (0.3, 0.5), (0.3, 2.5), (2.5, 2.72), (2.6, 2.86), (2.5, 3.0), (0, 3.0)], seg=14)
    n = 24
    pts = [((2.2 if i % 2 else 1.95) * math.cos(2 * math.pi * i / n), (2.2 if i % 2 else 1.95) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    t.faces("Crochet", WHITE, [[(0, 3.03, 0), (*(lambda p: (p[0], 3.03, p[1]))(pts[(i + 1) % n]),), (pts[i][0], 3.03, pts[i][1])] for i in range(n)])
    b = t.at((-0.75, 3.05, 0.3))  # o bolo com o serrote dentro
    b.lathe("Bolo", CARD, [(1.05, 0), (1.1, 0.12), (1.0, 0.8), (0, 0.82)], seg=12)
    b.lathe("Cobertura", WHITE, [(1.06, 0.62), (1.04, 0.9), (0, 0.98)], seg=12)
    for i in range(5):
        r_ = 2 * math.pi * i / 5
        b.ball("Cereja", RED, 0.16, pos=(0.68 * math.cos(r_), 1.02, 0.68 * math.sin(r_)), seg=5, rings=3)
    s_ = b.at((0.1, 0.7, 0), (0, 25, -32))
    s_.prism("Serrote", STEEL, [(-0.3, 0), (0.3, 0), (0.5, 0.3), (0.36, 0.5), (0.56, 0.8), (0.42, 1.0), (0.62, 1.3), (0.5, 1.5), (0.7, 1.8), (-0.3, 1.8)], 0.08, mat=METAL)
    s_.box("Cereja", RED, (1.2, 0.75, 0.24), pos=(0.2, 2.1, 0), r=0.1)
    c = t.at((1.1, 3.05, -0.5))  # o bule e a xícara
    c.lathe("Bule", BLUE, [(0.62, 0), (0.66, 0.5), (0.4, 1.15), (0.44, 1.25), (0.12, 1.5), (0.16, 1.68), (0, 1.74)], seg=9)
    c.wire("Bule", BLUE, [(-0.5, 0.45, 0), (-1.0, 0.85, 0), (-1.12, 1.25, 0)], 0.12, seg=4)
    c.wire("Bule", BLUE, [(0.5, 1.05, 0), (1.0, 0.85, 0), (0.6, 0.3, 0)], 0.08, seg=4)
    c.lathe("Xicara", WHITE, [(0.42, 0), (0.44, 0.05), (0.2, 0.08), (0.36, 0.5), (0, 0.42)], pos=(0.1, 0, 1.4), seg=8)
    k.m.spin("Balanca_Vapor", tuple(c.spot(0.1, 0.5, 1.4)), (0, 0, 1))
    for i, (x, y, r_) in enumerate(((0.0, 1.0, 0.16), (0.14, 1.5, 0.22), (-0.08, 2.1, 0.28))):
        c.ball("Balanca_Vapor", WHITE, r_, pos=(0.1 + x, y, 1.4), scale=(1, 1.3, 1), seg=5, rings=4, mat=GLASS)
    # a vitrola
    v = k.at((18.0, 0, -3.8), (0, 194, 0))
    v.box("Vitrola", WOOD, (4.0, 3.4, 3.2), pos=(0, 1.75, 0), r=0.16)
    for x in (-0.95, 0.95):
        lump(v, "Vitrola", LWOOD, x - 0.8, x + 0.8, 0.7, 2.9, 1.6, 1.74, 0.16)
    v.box("Vitrola", LWOOD, (4.3, 0.3, 3.5), pos=(0, 3.55, 0), r=0.08)
    k.m.spin("Gira_Disco", tuple(v.spot(-0.35, 3.8, 0.2)), (0, 1, 0))
    d = v.at((-0.35, 3.72, 0.2))
    d.cyl("Gira_Disco", INK, 0.14, 1.35, pos=(0, 0.07, 0), seg=16)
    d.at((0, 0.15, 0)).flat("Gira_Disco", RED, oval(0.5, 0.5, 8))
    d.at((0, 0.16, 0)).flat("Gira_Disco", WHITE, rect(0.3, 0.12, 0.28, 0))
    v.wire("Corneta", YELLOW, [(1.5, 3.7, -1.0), (1.6, 5.0, -1.1), (1.0, 5.9, -0.7)], 0.16, seg=5, mat=METAL)
    h = v.at((0.95, 5.95, -0.65), (52, -14, 0))
    prof = [(0.16, 0), (0.42, 0.9), (0.95, 1.8), (1.9, 2.5), (2.15, 2.6)]
    h.lathe("Corneta", YELLOW, prof + [(1.85, 2.42), (0.88, 1.7), (0.3, 0.8), (0, 0.6)], seg=11, mat=METAL)


def portrait(k):
    """O quadro torto do caramelo e, atrás dele, o plano do golpe."""
    w = wall(k, "right").at((-9.45, 10.5, 0), (0, 0, 0), 0.88)
    hole = [(-6.6, -3.2), (-5.0, -4.3), (1.0, -4.0), (5.6, -4.4), (6.9, -2.0), (6.4, 1.6), (6.8, 3.6), (3.0, 4.5), (-2.4, 4.1), (-6.0, 4.4), (-6.9, 1.0)]
    w.decal("Rasgo", CREAM, [(x * 1.06, y * 1.08) for x, y in hole], 0.06)
    w.faces("Rasgo", INK, [[(0, 0, 0.08), (*hole[i], 0.08), (*hole[(i + 1) % len(hole)], 0.08)] for i in range(len(hole))])
    p = w.at((1.6, 0, 0.12), (0, 0, -2))
    p.decal("Planta", BLUE, rect(9.4, 7.2))
    for x in (-3, -1, 1, 3):
        p.decal("Linha", SKYBLUE, rect(0.06, 7.2, x, 0), 0.01)
    for y in (-2, 0, 2):
        p.decal("Linha", SKYBLUE, rect(9.4, 0.06, 0, y), 0.01)
    p.decal("Rua", INK, rect(9.4, 1.0, 0, -0.9), 0.02)
    for i in range(6):
        p.decal("Rua", YELLOW, rect(0.7, 0.12, -3.9 + 1.6 * i, -0.9), 0.03)
    for x, y, c in ((0.4, 0.5, ORANGE), (2.2, 0.55, GREEN), (3.7, 0.6, PINK), (1.2, -2.3, YELLOW), (3.2, -2.2, WHITE)):
        lump(p, "Lojinha", c, x - 0.6, x + 0.6, y - 0.5, y + 0.6, 0.02, 0.26, 0.06)
    pins = [(-1.0, 1.9), (0.4, 0.6), (1.2, -2.2), (2.2, 0.6), (3.2, -2.1), (3.7, 0.7), (2.6, 2.4)]
    p.wire("Barbante", RED, [(x, y, 0.42) for x, y in pins], 0.08, seg=4)
    for r_ in (42, -42):
        p.box("Barbante", RED, (1.8, 0.28, 0.08), pos=(3.7, 0.65, 0.4), rot=(0, 0, r_))
    letters(p, "Giz", WHITE, "GOLPE", 1.5, pos=(1.9, 2.75, 0.04), rot=(0, 0, 3))
    # o quadro, pendurado num prego só
    nail = (-2.9, 5.2)
    k.m.spin("Balanca_Quadro", tuple(w.spot(nail[0], nail[1], 0.6)), (1, 0, 0))
    L = "Balanca_Quadro"
    w.ball(L, YELLOW, 0.28, pos=(nail[0], nail[1], 0.62), seg=6, rings=4)
    f = w.at((-3.5, 0.0, 0.62), (0, 0, 15))
    for s_ in (-1, 1):
        f.wire(L, CREAM, [(s_ * 2.9, 4.0, 0), (1.9, 4.95, 0)], 0.08, seg=3)
    f.slab(L, YELLOW, soft(rect(7.6, 8.6), 0.6, 2), 0.5, r=0.14)
    f.slab(L, WOOD, soft(rect(6.7, 7.7), 0.4, 2), 0.2, pos=(0, 0, 0.26), r=0.05)
    f.decal(L, TEAL, rect(5.9, 6.9), 0.38)
    # o retrato: o caramelo de camisa listrada e gravatinha
    f.decal(L, WHITE, [(-2.6, -3.45), (2.6, -3.45), (2.2, -1.6), (1.1, -1.0), (-1.1, -1.0), (-2.2, -1.6)], 0.4)
    for y in (-2.95, -2.2, -1.5):
        f.decal(L, INK, rect(4.7 if y < -2 else 3.4, 0.34, 0, y), 0.42)
    f.ball(L, FUR, 1.75, pos=(0, 0.75, 0.42), scale=(1.0, 0.95, 0.42), seg=12, rings=7)
    for s_ in (-1, 1):
        f.ball(L, DWOOD, 0.72, pos=(s_ * 1.72, 0.95, 0.5), scale=(0.62, 1.55, 0.4), rot=(0, 0, s_ * 16), seg=8, rings=5)
        f.ball(L, INK, 0.2, pos=(s_ * 0.62, 1.05, 1.08), seg=6, rings=4)
    f.ball(L, WHITE, 0.8, pos=(0, 0.1, 0.86), scale=(1.15, 0.8, 0.6), seg=9, rings=5)
    f.ball(L, INK, 0.27, pos=(0, 0.4, 1.34), scale=(1.25, 0.85, 0.7), seg=7, rings=4)
    f.wire(L, INK, [(-0.45, -0.12, 1.28), (0, -0.28, 1.34), (0.45, -0.12, 1.28)], 0.06, seg=3)
    for s_ in (-1, 1):
        f.decal(L, RED, ccw([(0, -1.15), (s_ * 0.95, -0.7), (s_ * 0.95, -1.6)]), 0.62)


def rocking(k):
    """A cadeira de balanço da vó, com o tricô: uma touca de ladrão ainda na agulha."""
    P, yaw = (13.7, 0.2, -36.3), -28  # no quintal, olhando para o cofre e para quem entra
    k.m.spin("Balanca_Cadeira", P, (math.cos(math.radians(yaw)), 0, -math.sin(math.radians(yaw))))
    L = "Balanca_Cadeira"
    q = k.at((P[0], 0, P[2]), (0, yaw, 0), 1.0)
    for s_ in (-1, 1):
        q.wire(L, WOOD, [(s_ * 1.5, 0.75, 2.5), (s_ * 1.5, 0.3, 1.5), (s_ * 1.5, 0.16, 0), (s_ * 1.5, 0.3, -1.5), (s_ * 1.5, 0.95, -2.8)], 0.17, seg=4)
        for z, h in ((1.3, 2.9), (-1.2, 3.0)):
            q.box(L, WOOD, (0.28, h, 0.28), pos=(s_ * 1.5, 0.2 + h / 2, z))
        q.box(L, LWOOD, (0.55, 0.24, 3.2), pos=(s_ * 1.5, 4.0, 0.1))
        q.box(L, WOOD, (0.24, 1.5, 0.24), pos=(s_ * 1.5, 3.3, 1.4))
        q.box(L, WOOD, (0.32, 5.4, 0.32), pos=(s_ * 1.45, 4.9, -1.75), rot=(-12, 0, 0))
    q.box(L, LWOOD, (3.3, 0.35, 3.1), pos=(0, 2.4, 0.05))
    q.box(L, RED, (2.7, 0.55, 2.6), pos=(0, 2.8, 0.1), r=0.24, seg=2)
    b = q.at((0, 5.2, -1.85), (-12, 0, 0))
    for i in range(4):
        b.box(L, LWOOD, (0.34, 4.0, 0.16), pos=(-0.9 + 0.6 * i, -0.3, 0))
    b.slab(L, WOOD, soft([(-1.8, 1.6), (1.8, 1.6), (1.5, 2.6), (0, 3.0), (-1.5, 2.6)], 0.4, 2), 0.32, r=0.08)
    t = q.at((0.1, 3.12, 0.3), (0, 20, 0))  # a touca de tricô
    t.lathe(L, INK, [(0.85, 0), (0.95, 0.35), (0.85, 1.0), (0.45, 1.42), (0, 1.52)], seg=9)
    t.lathe(L, RED, [(0.98, 0), (1.0, 0.24), (0.9, 0.3)], seg=9)
    t.ball(L, RED, 0.28, pos=(0, 1.62, 0), seg=6, rings=4)
    for s_ in (-1, 1):
        t.ball(L, WHITE, 0.2, pos=(s_ * 0.34, 0.78, 0.82), scale=(1.2, 0.8, 0.5), seg=6, rings=4)
        t.wire(L, YELLOW, [(s_ * 0.3, 0.9, -0.4), (s_ * 1.3, 2.3, -0.7)], 0.07, seg=4)
    # a cesta de novelos, no pé da cadeira
    c = k.at((12.55, 0, -33.3), (0, 40, 0))
    c.lathe("Cesta", CARD, [(0.95, 0), (1.35, 1.3), (1.42, 1.3), (1.2, 1.0), (0, 0.9)], seg=10)
    for x, y, z, tone in ((-0.55, 1.4, 0.2, PINK), (0.5, 1.45, 0.35, TEAL), (0.05, 1.5, -0.6, YELLOW), (0.05, 2.0, 0.1, RED)):
        c.ball("Novelo", tone, 0.62, pos=(x, y, z), seg=6, rings=4)
    c.ball("Novelo", BLUE, 0.6, pos=(1.7, 0.6, 0.9), seg=7, rings=4)


def filtro(k):
    """O filtro de barro no banquinho azul, com a toalhinha, e os pratos na parede."""
    f = k.at((-24.3, 0, -27.2), (0, 90, 0))
    f.cyl("Banquinho", BLUE, 0.35, 1.55, pos=(0, 2.4, 0), seg=12)
    for a in (45, 135, 225, 315):
        t = math.radians(a)
        f.wire("Banquinho", BLUE, [(0.9 * math.cos(t), 2.3, 0.9 * math.sin(t)), (1.35 * math.cos(t), 0, 1.35 * math.sin(t))], 0.19, seg=4)
    n = 20
    pts = [((1.7 if i % 2 else 1.45) * math.cos(2 * math.pi * i / n), (1.7 if i % 2 else 1.45) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    f.faces("Crochet", WHITE, [[(0, 2.62, 0), (pts[(i + 1) % n][0], 2.62, pts[(i + 1) % n][1]), (pts[i][0], 2.62, pts[i][1])] for i in range(n)])
    clay = rgb(216, 112, 66)
    f.lathe("Filtro", clay, [(1.12, 2.62), (1.2, 3.0), (1.2, 4.5), (1.32, 4.7), (1.2, 4.9), (1.2, 6.4), (1.34, 6.58), (0.5, 7.0), (0.3, 7.3), (0, 7.42)], seg=11)
    for y in (3.75, 5.65):
        f.torus("Filtro", CREAM, 1.2, 0.06, pos=(0, y, 0), seg=11, tseg=3)
    f.box("Torneira", BLUE, (0.3, 0.3, 0.7), pos=(0, 3.05, 1.4), r=0.08)
    f.box("Torneira", BLUE, (0.6, 0.16, 0.2), pos=(0, 3.32, 1.55))
    f.box("Torneira", BLUE, (0.2, 0.4, 0.2), pos=(0, 2.85, 1.66))
    w = k.at((0, 0, PORTAL + 0.05))
    for x, y, r, c in ((-23.9, 14.0, 1.25, BLUE), (-20.6, 15.2, 1.45, PINK), (-19.4, 11.9, 1.05, BLUE)):  # os pratos na parede do arco
        w.cyl("Louca", WHITE, 0.26, r, pos=(x, y, 0.12), axis="Z", seg=14)
        w.decal("Louca", c, oval(r * 0.74, r * 0.74, 12, x, y), 0.27)
        w.decal("Louca", WHITE, oval(r * 0.52, r * 0.52, 10, x, y), 0.29)
        flower(w, x, y, r * 0.38, c, YELLOW, z=0.3, leaves=False)


def plate_shelf(k):
    """A prateleira da vó, no alto da parede do arco, em cima da máquina de dinheiro: a galinha de porcelana entre dois pratos."""
    q = k.at((20.2, 14.55, PORTAL + 0.02))
    q.box("Viga", WOOD, (7.4, 0.3, 1.4), pos=(0, 0, 0.7), r=0.08)
    for i in range(7):  # a rendinha da beira
        x = -3.15 + 1.05 * i
        q.decal("Crochet", WHITE, [(x - 0.52, 0.16), (x - 0.42, -0.14), (x, -0.48), (x + 0.42, -0.14), (x + 0.52, 0.16)], 1.42)
    for x, c in ((-2.55, PINK), (2.5, BLUE)):
        p = q.at((x, 1.12, 0.5), (-10, 0, 0))
        p.cyl("Louca", WHITE, 0.2, 0.98, axis="Z", seg=12)
        p.decal("Louca", c, oval(0.72, 0.72, 10), 0.11)
        p.decal("Louca", WHITE, oval(0.5, 0.5, 8), 0.13)
        flower(p, 0, 0, 0.36, c, YELLOW, z=0.14, leaves=False)
    hen(q.at((0, 0.15, 0.75), (0, -38, 0), 0.8), "Porcelana", WHITE, RED, YELLOW, wing=BLUE)


def doily(k):
    """O tapete de crochê da máquina de dinheiro: renda branca de bicos, com anel rosa e losangos azuis. Só enfeite, rente ao piso."""
    cx, cz, n = 18.25, -23.5, 18
    edge = [((6.55 + 0.5 * math.sin(math.pi * (j % 4) / 4)) * math.cos(2 * math.pi * j / (4 * n)), (6.55 + 0.5 * math.sin(math.pi * (j % 4) / 4)) * math.sin(2 * math.pi * j / (4 * n))) for j in range(4 * n)]
    k.flat("Crochet", WHITE, [(cx + x, cz + z) for x, z in edge], y=0.05)
    for i, (r, c) in enumerate(((6.15, PINK), (5.75, WHITE), (4.35, SKYBLUE), (4.0, WHITE))):
        k.flat("Crochet", c, oval(r, r, 24, cx, cz), y=0.068 + 0.018 * i)
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        x, z = cx + 5.05 * math.cos(a), cz + 5.05 * math.sin(a)
        ux, uz = math.cos(a), math.sin(a)
        k.flat("Crochet", BLUE if i % 2 else PINK, [(x - 0.5 * ux, z - 0.5 * uz), (x - 0.36 * uz, z + 0.36 * ux), (x + 0.5 * ux, z + 0.5 * uz), (x + 0.36 * uz, z - 0.36 * ux)], y=0.115)


def hall2(k):
    """O relógio de pêndulo ao lado do arco e o cabideiro com o casaquinho ao lado da porta."""
    c = k.at((-24.25, 0, PORTAL + 1.25), (0, 0, 0), 0.95)
    c.box("Relogio", DWOOD, (3.6, 2.0, 2.4), pos=(0, 1.0, 0), r=0.16)
    c.box("Relogio", WOOD, (2.9, 6.4, 1.9), pos=(0, 5.1, 0), r=0.12)
    c.box("Relogio", DWOOD, (3.6, 3.7, 2.4), pos=(0, 10.0, 0), r=0.16)
    c.slab("Relogio", DWOOD, soft([(-2.0, 0), (2.0, 0), (1.7, 0.7), (0, 1.8), (-1.7, 0.7)], 0.3, 2), 2.5, pos=(0, 11.8, 0), r=0.1)
    c.cyl("Relogio", CREAM, 0.16, 1.45, pos=(0, 10.0, 1.24), axis="Z", seg=16)
    for i in range(12):
        t = math.radians(30 * i)
        c.decal("Fresta", INK, oval(0.11, 0.11, 4, 1.2 * math.cos(t), 10.0 + 1.2 * math.sin(t)), 1.34)
    c.box("Fresta", INK, (0.16, 1.0, 0.05), pos=(0.22, 10.35, 1.36), rot=(0, 0, -32))
    c.box("Fresta", INK, (0.16, 0.75, 0.05), pos=(-0.3, 10.1, 1.38), rot=(0, 0, 70))
    c.quad("Fresta", INK, 2.1, 5.2, pos=(0, 5.2, 0.97))
    k.m.spin("Balanca_Pendulo", tuple(c.spot(0, 7.6, 1.15)), tuple(Vector(c.spot(0, 0, 1)) - Vector(c.spot(0, 0, 0))))
    c.box("Balanca_Pendulo", YELLOW, (0.14, 3.6, 0.1), pos=(0, 5.8, 1.15), mat=METAL)
    c.cyl("Balanca_Pendulo", YELLOW, 0.24, 0.72, pos=(0, 3.8, 1.15), axis="Z", seg=12, mat=METAL)
    h = k.at((-21.6, 0, -3.2), (0, 160, 0))
    h.lathe("Cabideiro", WOOD, [(1.3, 0), (1.1, 0.3), (0.24, 0.5), (0.2, 7.6), (0.34, 7.8), (0, 8.1)], seg=8)
    for a in (0, 90, 180, 270):
        t = math.radians(a + 20)
        h.wire("Cabideiro", WOOD, [(0, 6.9, 0), (0.95 * math.cos(t), 7.0, 0.95 * math.sin(t)), (1.15 * math.cos(t), 7.6, 1.15 * math.sin(t))], 0.12, seg=4)
    s_ = h.at((0.1, 6.9, 0.75))
    shirt(s_, "Casaquinho", TEAL, 2.9, 3.6, 0.7)
    for y in (-0.9, -1.7, -2.5, -3.2):
        s_.ball("Casaquinho", YELLOW, 0.15, pos=(0, y, 0.38), seg=5, rings=3)
    s_.box("Casaquinho", WHITE, (1.98, 0.35, 0.76), pos=(0, -3.45, 0))
    h.lathe("Chapeu", CARD, [(1.05, 0), (0.55, 0.1), (0.5, 0.75), (0, 0.8)], pos=(0, 7.7, 0), rot=(0, 0, 10), seg=10)


def cups(k):
    """O lustre de xícaras, com o bule no meio."""
    P = (0, 19.4, -13.5)
    k.m.spin("Balanca_Lustre", P, (0, 0, 1))
    L = "Balanca_Lustre"
    q = k.at((P[0], 17.4, P[2]))
    q.torus(L, YELLOW, 3.4, 0.16, seg=18, tseg=3, mat=METAL)
    for a in (30, 150, 270):
        t = math.radians(a)
        q.wire(L, YELLOW, [(3.4 * math.cos(t), 0, 3.4 * math.sin(t)), (0, 2.0, 0)], 0.08, seg=3, mat=METAL)
    for i in range(6):
        t = math.radians(60 * i)
        c = q.at((3.4 * math.cos(t), 0, 3.4 * math.sin(t)))
        c.lathe(L, (PINK, SKYBLUE)[i % 2], [(0.0, -0.55), (0.98, -1.25), (0.94, -0.75), (0.5, -0.3), (0, -0.18)], seg=8)
        c.lathe(L, WARM, [(0, -1.75), (0.45, -1.4), (0.3, -0.75)], seg=6, mat=NEON)
        c.wire(L, (PINK, SKYBLUE)[i % 2], [(0.85 * math.cos(t), -0.5, 0.85 * math.sin(t)), (1.45 * math.cos(t), -0.55, 1.45 * math.sin(t)), (1.0 * math.cos(t), -1.05, 1.0 * math.sin(t))], 0.09, seg=4)
    b = q.at((0, -0.4, 0))
    b.lathe(L, WHITE, [(0.6, 0), (1.15, 0.45), (1.2, 1.0), (0.7, 1.5), (0.76, 1.6), (0.2, 1.85), (0.26, 2.05), (0, 2.15)], seg=9)
    b.wire(L, WHITE, [(0.95, 0.7, 0), (1.6, 1.0, 0), (1.85, 1.6, 0)], 0.17, seg=5)
    b.wire(L, WHITE, [(-0.9, 1.3, 0), (-1.75, 1.2, 0), (-1.6, 0.6, 0), (-1.0, 0.45, 0)], 0.12, seg=4)
    flower(b.at((0, 0.8, 1.16), (0, 0, 0)), 0, 0, 0.5, PINK, YELLOW, leaves=False)


def porta(k, color, panel, knob):
    """A porta da rua por dentro, sempre fechada (some com o resto da frente quando a câmera está atrás da parede)."""
    f = wall(k, "front")
    f.box("Frente_Porta", color, (6.1, 8.6, 0.3), pos=(0, 4.3, -0.17), r=0.05)
    for y0_, y1_ in ((0.7, 3.7), (4.5, 7.9)):
        for x in (-1.45, 1.45):
            lump(f, "Frente_Porta", panel, x - 1.2, x + 1.2, y0_, y1_, 0.09, 0.26, 0.22)
    f.ball("Frente_Porta", knob, 0.3, pos=(2.55, 4.1, 0.35), seg=8, rings=5, mat=METAL)


def vovo():
    m = lp.Model("CasaDentro2", limit=DRAWN, sharp=lp.ORGANIC_ANGLE, view=(0.1, 0.5, 1.0))
    k = Kit(m)
    m.separate("Frente_Porta")
    shell2(k)
    porta(k, BLUE, SKYBLUE, YELLOW)
    yard(k)
    portal(k)
    garden(k)
    clothesline(k)
    treehouse(k)
    stage2(k)
    living2(k)
    portrait(k)
    rocking(k)
    filtro(k)
    plate_shelf(k)
    doily(k)
    hall2(k)
    cups(k)
    m.pivot()
    return m


LIGHTS = {1: [
    (0, 7, -28.5, 20, 1.35, 255, 232, 204),  # na cara do cofre
    (6.5, 10.5, -15.5, 24, 0.8, 255, 228, 190),  # a máquina de dinheiro, pelo lado de quem entra
    (17, 9.5, -7, 20, 0.6, 255, 222, 176),  # o canto da tevê
    (-17, 12, -18, 26, 0.7, 255, 232, 204),  # os troféus
    (0, 14, -8, 32, 0.65, 255, 232, 206),  # a entrada
    (-18, 6, -32, 17, 0.55, 255, 214, 158),  # a rede
], 2: [
    (0, 8, -28, 22, 1.05, 255, 240, 216),  # na cara do cofre
    (6.5, 10.5, -15.5, 24, 0.7, 255, 240, 216),  # a máquina de dinheiro, pelo lado de quem entra
    (17, 10, -8, 20, 0.55, 255, 230, 194),  # a sala da vó
    (-17, 12, -20, 26, 0.65, 255, 240, 218),  # os troféus
    (0, 14, -9, 32, 0.6, 255, 240, 218),  # a entrada
    (-15, 8, -34, 18, 0.5, 255, 234, 202),  # embaixo da mangueira
]}


# Os móveis grandes que seguram o corpo (HomeLayout.Solids): { x0, x1, y0, y1, z0, z1 }, medidos no desenho, até 14 por nível e nada nas faixas Clear. O que
# encosta na parede vai até ela, para ninguém ficar preso na fresta. Piso, paredes, palco, rampas, cofre, estante e pedestais são do servidor.
SOLIDS = {
    1: [
        ("a tevê em cima da caixa NÃO É ROUBADO", 21.5, 26, 0, 8.3, -9.4, -2.4),
        ("a cama de palete (dá para subir)", 10.3, 18.9, 0, 2.1, -9.1, -3.5),
        ("a geladeira", 21.8, 26, 0, 7.8, -14, -9.4),
        ("o mirante: poste da frente, esquerda", -25.1, -23.8, 0, 9, -35.4, -34.2),
        ("o mirante: poste da frente, direita", -14.1, -12.9, 0, 9, -35.4, -34.2),
        ("o mirante: poste de trás, esquerda", -25.1, -24, 0, 9, -43, -41.9),
        ("o mirante: poste de trás, direita", -14.1, -12.9, 0, 9, -43, -41.9),
        ("a rede com o caramelo", -23, -14.5, 2.8, 6, -36.2, -33.6),
        ("a churrasqueira", 19.9, 26, 0, 4, -42.3, -38),
        ("a piscininha (o pé entra na água)", 11.9, 18.5, 0, 1, -42.8, -36.4),
        ("a penteadeira dos disfarces", -26, -23.4, 0, 3.4, -7.8, -1.4),
        ("a arara de fantasias", -22.7, -15.3, 0, 6.5, -3.1, -1.7),
    ],
    2: [
        ("a parede do arco, esquerda", -26, -16.5, 0, 20, -32.2, -31.2),
        ("a parede do arco, direita", 16.5, 26, 0, 20, -32.2, -31.2),
        ("o sofá: o assento (dá para subir)", 21.3, 26, 0, 2.8, -15.3, -4.7),
        ("o sofá: o encosto", 23.9, 26, 2.8, 5.6, -14.9, -5.1),
        ("a mesinha do café", 14, 18.4, 0, 3, -12.1, -7.7),
        ("a vitrola", 15.6, 20.4, 0, 3.8, -5.9, -2),
        ("a cadeira de balanço, no quintal", 12, 15.4, 0, 6.5, -38, -34.4),
        ("o filtro de barro no banquinho", -26, -22.7, 0, 7.4, -28.7, -25.7),
        ("o relógio de pêndulo", -26, -22.7, 0, 12.8, -31.1, -28.8),
        ("o tronco da mangueira", -19.5, -16.1, 0, 14, -41.1, -37.6),
        ("o galinheiro", 18.3, 26, 0, 8.2, -39.4, -33),
    ],
}


def build():
    return [barraco(), vovo()]
