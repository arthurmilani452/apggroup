"""Os três ladrões rivais (Config.RivalLook.People), que moram nas casas vagas da praça, e o saco de cada um.

  LadMaoLeve   Mão Leve: comprido e fininho, touca de pompom, olho esbugalhado e as luvas brancas enormes
  LadFumaca    Dona Fumaça: baixinha, o cabelão de nuvem maior que ela, a máscara de gatinho e o cinto de bombinhas
  LadPantufa   Beto Pantufa: o barrigão no roupão aberto, a samba-canção de coração e as pantufas de coelho
  Saco<Id>     o saco dele: a origem é o nó, onde a mão segura; pende para -Y e cai para +Z (nas costas)

O corpo é o do povo da rua (PedCorpo, com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só de cada um; o rótulo diz o membro.
Cada um tem a altura e a largura dele (Scale) e o jogo estica as peças junto: aqui se desenha no tamanho FINAL (Medida), e no fim a conta volta para o
boneco padrão. Assim a luva fica redonda no comprido e a pantufa não achata no largo. O que vai na cabeça usa o crânio padrão, que cresce por igual.

Rodar: python3 avenida/art/blender/build_all.py Ladroes      (as fotos com as poses: avenida/tools/preview/ladroes.py)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from Pedestres import FORE, HEAD_Y, N1, SHIN, SHORTS, SKULL, SLEEVE, TORSO, Loft, Person, add_open, around, face, limb_of, lock, loft, model, oval, patch, shape_shell, shell, skull, smile, sunk  # noqa: E402

THIEF_TRIS = 1600  # o que é só de cada um: são três, e aparecem de perto
SACK_TRIS = 700
VIEW = (0.75, 0.3, -1.4)

# altura, largura e cabeça de cada um: as do Config.RivalLook (o test_ladroes.py confere)
SIZES = {"MaoLeve": (1.2, 0.8, 0.98), "Fumaca": (0.76, 1.08, 1.0), "Pantufa": (0.97, 1.2, 1.02)}

INK = lp.rgb(30, 26, 34)
WHITE = lp.rgb(255, 255, 252)
EYE = lp.rgb(252, 250, 244)
PUPIL = lp.rgb(22, 18, 26)
GOLD = lp.rgb(255, 200, 66)
MOUTH = lp.rgb(104, 28, 44)
TEETH = lp.rgb(250, 246, 232)
BILL, BILL_PALE = lp.rgb(74, 200, 96), lp.rgb(206, 248, 190)


class Medida:
    """O tamanho de cada um: do boneco padrão para o final e, no fim, de volta."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]

    def loft(self, body, side=1):
        """A forma do corpo no tamanho final (side -1 = o lado esquerdo)."""
        return Loft([(y * self.tall, w * self.wide, d * self.wide, side * cx * self.wide, cz * self.wide, n) for y, w, d, cx, cz, n in body.rings])

    def at(self, x, y, z):
        return Vector((x * self.wide, y * self.tall, z * self.wide))

    def settle(self, m):
        """Fecha o modelo: o que não é da cabeça volta para o boneco padrão, que é como o jogo recebe."""
        for g in m.groups.values():
            if limb_of(g["label"]) != "Head":
                for v in g["bm"].verts:
                    v.co = Vector((v.co.x / self.wide, v.co.y / self.tall, v.co.z / self.wide))
        m.pivot()
        return m


# ---------------------------------------------------------------------------
# a cabeça
# ---------------------------------------------------------------------------

def on_head(turn, y, grow=0.0):
    """O ponto do crânio na altura y (0 = o meio dele); turn em graus a partir da frente."""
    u = min(1.0, max(-1.0, y / SKULL[1]))
    return skull(turn, math.degrees(math.acos(math.copysign(abs(u) ** (N1 / 2), u))), grow)


def curve(points, x):
    """O valor de [(x, y)] em x, macio entre um ponto e outro."""
    if x <= points[0][0]:
        return points[0][1]
    for (a, p), (b, q) in zip(points, points[1:]):
        if x <= b:
            t = (x - a) / (b - a)
            return p + (q - p) * t * t * (3 - 2 * t)
    return points[-1][1]


def mask(m, label, color, top, low, lift=0.07, cols=16, tilt=0.0, sides=(0, 360), edge=-0.03):
    """A faixa da máscara em volta da cabeça: top e low = [(ângulo, altura)] (de 0 a 180, igual dos dois lados); tilt = torta, em altura por lado."""
    whole = sides[1] - sides[0] >= 360
    n = cols if whole else cols + 1

    def shape(bm):
        rows = []
        for v, g in ((0, edge), (0.16, lift), (0.84, lift), (1, edge)):
            row = []
            for i in range(n):
                turn = sides[0] + (sides[1] - sides[0]) * i / cols
                a = abs((turn + 180) % 360 - 180)
                lean = tilt * math.sin(math.radians(turn))
                hi, lo = curve(top, a) + lean, curve(low, a) + lean
                row.append(bm.verts.new(on_head(turn, lo + (hi - lo) * v, g)))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for k in range(cols):
                bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    add_open(m, label, color, shape, middle=(0, HEAD_Y, 0))


def dome(x0, y0, w, h, lift, where=face):
    """A superfície de um olho boleado: um ponto (x, y) em cima dele."""
    def on(x, y, g=0.0):
        r = ((x - x0) / w) ** 2 + ((y - y0) / h) ** 2
        return where(x, y, lift * math.sqrt(max(0.0, 1 - r)) + g)
    return on


def eye(m, x, y, w, h, lift, pupil, spark=0.36, n=12):
    """O olho saltado: o branco, a pupila (x, y, w, h) e o brilho dela."""
    patch(m, "HeadOlho", EYE, oval(x, y, w, h, n), lift, rings=2, edge=0.02)
    on = dome(x, y, w, h, lift)
    px, py, pw, ph = pupil
    middle = tuple(on(x, y, -0.3))
    patch(m, "HeadPupila", PUPIL, oval(px, py, pw, ph, 9), 0.02, where=on, rings=1, edge=0.006, middle=middle)
    patch(m, "HeadOlho", EYE, oval(px - pw * spark, py + ph * spark, pw * 0.34, ph * 0.34, 5), 0.034, where=on, rings=1, edge=0.024, middle=middle)
    return on


def lid(m, label, color, x, y, w, h, on, cut, slant=0.0, lift=0.05, n=8, grow=1.08):
    """A pálpebra: a parte de cima do olho, até a linha `cut` (-1 = embaixo, 1 = em cima), caída `slant` para fora."""
    side = 1 if x > 0 else -1
    a0 = math.asin(max(-0.98, min(0.98, cut)))
    rim = [(x + w * grow * math.cos(a0 + (math.pi - 2 * a0) * i / (n - 1)), y + h * grow * math.sin(a0 + (math.pi - 2 * a0) * i / (n - 1))) for i in range(n)]
    rim[0] = (rim[0][0], rim[0][1] - slant * side)
    rim[-1] = (rim[-1][0], rim[-1][1] + slant * side)
    patch(m, label, color, rim, lift, where=on, rings=2, edge=0.008, middle=tuple(on(x, y, -0.3)))


def wink(m, skin, x, y, w, h, on):
    """O olho fechado da pancada, por cima do outro: a pálpebra inteira (HeadPisca) e o risco dela (HeadPiscaRisco). O jogo deixa invisível e só mostra na hora;
    as cores são um tiquinho diferentes das vizinhas para as duas serem peças soltas."""
    patch(m, "HeadPisca", skin, oval(x, y, w * 1.13, h * 1.15, 8), 0.08, where=on, rings=2, edge=0.03, middle=tuple(on(x, y, -0.3)))
    m.sweep("HeadPiscaRisco", lp.rgb(34, 28, 38), [on(x + w * u, y + h * v, 0.075) for u, v in ((-0.8, 0.14), (0.0, -0.3), (0.8, 0.14))], 0.034, segments=3)


# ---------------------------------------------------------------------------
# o corpo
# ---------------------------------------------------------------------------

def stripe(m, label, color, body, y, half, cols=12, grow=0.045, phase=0.5):
    """Uma listra estufada em volta do membro. cols e phase são os da peça do corpo (12 no tronco, 8 no braço e na perna), para ela colar no pano."""
    def shape(bm):
        rows = [[bm.verts.new(body.point(360 * (i + phase) / cols, h, g)) for i in range(cols)] for h, g in ((y - half, 0.004), (y, grow), (y + half, 0.004))]
        for a, b in zip(rows, rows[1:]):
            for i in range(cols):
                j = (i + 1) % cols
                bm.faces.new((a[i], a[j], b[j], b[i]))
    mid = body.at(y)
    add_open(m, label, color, shape, middle=(mid[3], y, mid[4]))


def hem(m, label, color, path, profile, closed=True, middle=None):
    """Uma tira gorda de pano por cima de um caminho (barra da touca, gola, punho): path = [(ponto, para fora, para cima)], profile = [(fora, cima)] de baixo
    para cima. Só a face de fora: as beiradas entram no que está embaixo."""
    def shape(bm):
        rows = [[bm.verts.new(p + out * o + up * u) for o, u in profile] for p, out, up in path]
        for a, b in zip(rows, rows[1:] + (rows[:1] if closed else [])):
            for i in range(len(profile) - 1):
                bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    mid = sum((Vector(p) for p, _, _ in path), Vector()) / len(path)
    add_open(m, label, color, shape, middle=middle or mid)


UP = Vector((0, 1, 0))


def cone(m, label, color, foot, tip):
    """Uma ponta (orelhinha): a volta do pé e o bico."""
    def shape(bm):
        ring, top = [bm.verts.new(p) for p in foot], bm.verts.new(tip)
        for i in range(len(ring)):
            bm.faces.new((ring[i], ring[(i + 1) % len(ring)], top))
        bm.faces.new(ring[::-1])
    m.add(label, color, shape)


def around_loft(body, y, cols, phase=0.5, grow=0.0):
    """O caminho em volta de um membro, para o hem."""
    out = []
    for i in range(cols):
        turn = 360 * (i + phase) / cols
        p = Vector(body.point(turn, y, grow))
        out.append((p, (Vector(body.point(turn, y, grow + 0.1)) - p).normalized(), UP))
    return out


def striped(m, label, colors, rows, thick=0.0, middle=(0, 0)):
    """Um pano de listras em pé: rows = linhas de pontos do lado de fora (de baixo para cima) e colors = a cor de cada coluna. Com `thick` ele tem avesso e
    beirada (a saia do roupão, que é solta); sem, é só a face de fora."""
    n = len(rows[0]) - 1
    inner = [[p - Vector((p.x - middle[0], 0, p.z - middle[1])).normalized() * thick for p in row] for row in rows]

    def sheet(bm, columns, points, flip):
        made = {}

        def v(j, i):
            if (j, i) not in made:
                made[j, i] = bm.verts.new(points[j][i])
            return made[j, i]
        for i in columns:
            for j in range(len(points) - 1):
                f = (v(j, i + 1), v(j, i), v(j + 1, i), v(j + 1, i + 1))
                bm.faces.new(f[::-1] if flip else f)

    def rest(bm):
        """O avesso e as beiradas de baixo e dos lados (a de cima a faixa tapa)."""
        few = sorted({round(n * k / 6) for k in range(7)})
        coarse = [[r[i] for i in few] for r in inner]
        for j in range(len(coarse) - 1):
            for i in range(len(few) - 1):
                bm.faces.new([bm.verts.new(q) for q in (coarse[j][i], coarse[j][i + 1], coarse[j + 1][i + 1], coarse[j + 1][i])])
        for u, w in ((rows[0], inner[0]), ([r[0] for r in inner], [r[0] for r in rows]), ([r[-1] for r in rows], [r[-1] for r in inner])):
            for i in range(len(u) - 1):
                bm.faces.new([bm.verts.new(q) for q in (u[i], u[i + 1], w[i + 1], w[i])])
        lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for color in dict.fromkeys(colors):
        m.add(label, color, sheet, columns=[i for i in range(n) if colors[i] == color], points=rows, flip=False)
    if thick:
        m.add(label, colors[0], rest)


# ---------------------------------------------------------------------------
# Mão Leve
# ---------------------------------------------------------------------------

def rounder(bm, limit=math.radians(80)):
    """A sombra de um tubo de cinco lados: ponto -> a normal do meio das faces dele, sem as quinas de 72 graus (os dedos da luva pareciam papel amassado).
    None = ali tem quina de verdade (a barra do punho)."""
    def key(v):
        return tuple(round(c, 4) for c in v)
    bm.normal_update()
    own = {key(v.co): v.normal.copy() for v in bm.verts if all(e.is_manifold and e.calc_face_angle(math.pi) < limit for e in v.link_edges)}
    return lambda v: own.get(key(v))


class Softer(Person):
    """A pessoa com a sombra macia onde poucos triângulos deixavam quina: soft = {rótulo: ponto -> normal} (a nuvem) e rounded = os rótulos de tubo fininho
    (a luva). As normais vão no arquivo do modelo; a silhueta e os triângulos são os mesmos."""

    def __init__(self, name):
        super().__init__(name, limit=THIEF_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
        self.attach("R15", (0, 0, 0), (2, 5, 1))  # soldado no corpo, como o model() do Pedestres faz
        self.soft, self.rounded = {}, ()

    def shade(self, group):
        """A função ponto -> normal desse grupo, ou None (a sombra de sempre)."""
        return self.soft.get(group["label"]) or (rounder(group["bm"]) if group["label"] in self.rounded else None)

    def realize(self):
        shades = [self.shade(self.groups[key]) for key in sorted(self.groups)]  # antes: o realize vira as malhas para os eixos do Blender
        objects = super().realize()
        for own, obj in zip(shades, objects):
            if own:
                shade_mesh(obj.data, own)
        return objects


def shade_mesh(mesh, own):
    """Põe na malha (nos eixos do Blender) as normais de own(ponto do Roblox); onde ela diz None fica a que estava."""
    turn, back = lp.ROBLOX_TO_BLENDER.to_3x3(), lp.ROBLOX_TO_BLENDER.inverted()
    new = [own(back @ v.co) for v in mesh.vertices]
    was = [tuple(n.vector) for n in mesh.corner_normals]
    mesh.normals_split_custom_set([tuple(turn @ new[loop.vertex_index]) if new[loop.vertex_index] else was[k] for k, loop in enumerate(mesh.loops)])


def glove(m, who, side):
    """A luva de desenho animado: a palma gorda, três dedos curvados para dentro, o dedão e o punho enrolado."""
    hand = "HandR" if side > 0 else "HandL"
    wrist = who.at(0.97, 1.92, 0)
    x, y = side * (wrist.x + 0.05), wrist.y - 0.5
    m.sphere(hand + "Luva", WHITE, 0.46, (x, y, 0), scale=(0.8, 0.98, 1.0), segments=8, rings=5)
    for z, long in ((-0.29, 0.32), (0.0, 0.38), (0.29, 0.32)):
        m.tube(hand + "Luva", WHITE, [(x + side * 0.02, y - 0.22, z * 0.86), (x - side * 0.02, y - 0.33 - long * 0.55, z * 1.05), (x - side * 0.22, y - 0.38 - long * 0.8, z)], [0.18, 0.18, 0.15], segments=5, cap_rings=1)
    m.tube(hand + "Luva", WHITE, [(x - side * 0.02, y + 0.12, -0.33), (x - side * 0.08, y - 0.07, -0.58), (x - side * 0.15, y - 0.28, -0.63)], [0.16, 0.165, 0.135], segments=5, cap_rings=1)
    cuff = [(Vector((side * wrist.x + 0.22 * math.sin(a), wrist.y - 0.05, 0.22 * math.cos(a))), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (2 * math.pi * k / 8 for k in range(8))]
    hem(m, hand + "Luva", WHITE, cuff, [(-0.04, -0.15), (0.13, 0.0), (-0.07, 0.14)])
    for z in (-0.19, 0.0, 0.19):  # os três riscos das costas da mão, na curva dela
        def on(up, z=z):
            return (x + side * 0.357 * math.sqrt(max(0.0, 1 - (up / 0.45) ** 2 - (z / 0.46) ** 2)), y + up, z)
        m.sweep(hand + "Risco", INK, [on(0.24), on(-0.06)], 0.032, segments=3)


def mao_leve():
    m, who = Softer("LadMaoLeve"), Medida("MaoLeve")
    m.rounded = ("HandRLuva", "HandLLuva")
    green, deep, cream, skin = lp.rgb(34, 168, 96), lp.rgb(18, 116, 68), lp.rgb(250, 242, 220), lp.rgb(238, 186, 146)
    # a touca de tricô: alta, caída para trás, com a barra dobrada de sanfona e o pompom na ponta
    line = (47, 52, 64, 80, 84)

    def slouch(bm):
        shape_shell(bm, line, (0.1, 0.1, 0.1, 0.1, 0.1), segments=12, rows=4, tuck=-0.02, top=0.62, soft=False)
        for v in bm.verts:
            up = max(0.0, v.co.y - (HEAD_Y + 0.62))
            v.co.z += 0.34 * up ** 1.4
            v.co.x += 0.2 * up ** 1.4
    add_open(m, "HeadTouca", green, slouch, middle=(0, HEAD_Y, 0))
    cuff = []
    for k in range(16):
        turn = 360 * k / 16
        p = skull(turn, around(line, turn) - 2, 0.1)
        cuff.append((p + Vector((p.x, 0, p.z)).normalized() * (0.035 if k % 2 else -0.02), Vector((p.x, 0, p.z)).normalized(), UP))
    hem(m, "HeadBarra", deep, cuff, [(-0.1, -0.15), (0.08, -0.13), (0.08, 0.15), (-0.12, 0.19)])
    m.sphere("HeadPompom", cream, 0.34, (0.27, HEAD_Y + 1.74, 0.43), segments=7, rings=5)
    # a máscara, amarrada atrás, com as duas pontas do nó voando
    mask(m, "HeadMascara", INK, [(0, 0.4), (40, 0.42), (90, 0.26), (180, 0.2)], [(0, -0.12), (30, -0.2), (90, -0.04), (180, -0.06)], 0.06, 12)
    back = on_head(180, 0.06, 0.1)
    for s in (-1, 1):
        lock(m, "HeadMascara", INK, [back, back + Vector((s * 0.2, -0.06, 0.2)), back + Vector((s * 0.36, -0.34, 0.34))], [0.07, 0.1, 0.05], 3)
    # os olhos esbugalhados, quase encostados, um maior que o outro, e o nariz de batata
    eye(m, -0.215, 0.13, 0.22, 0.29, 0.2, (-0.15, 0.07, 0.075, 0.095))
    on = eye(m, 0.225, 0.16, 0.235, 0.325, 0.22, (0.15, 0.09, 0.07, 0.09))
    wink(m, skin, 0.225, 0.16, 0.235, 0.325, on)
    nose = face(0, -0.2)
    m.sphere("HeadNariz", lp.rgb(236, 138, 112), 0.25, (0, nose.y, nose.z - 0.12), scale=(1.0, 0.92, 1.05), segments=7, rings=5)
    # o queixo comprido e o sorriso amarelo de quem foi pego
    m.sphere("HeadQueixo", lp.rgb(216, 166, 136), 0.4, (0, HEAD_Y - 0.68, -0.33), scale=(1.12, 0.86, 0.95), segments=7, rings=5)

    def jaw(x, y, g=0.0):
        u = 1 - (x / 0.448) ** 2 - ((y + 0.68) / 0.344) ** 2
        return Vector((x, HEAD_Y + y, -0.33 - 0.38 * math.sqrt(max(0.02, u)) - g))
    patch(m, "HeadBoca", MOUTH, smile(0, -0.62, 0.26, 0.05, 0.13, 6), 0.02, where=jaw, rings=1, edge=-0.01, middle=(0, HEAD_Y - 0.68, 0))
    patch(m, "HeadDente", TEETH, [(-0.21, -0.585), (-0.07, -0.61), (0.07, -0.61), (0.21, -0.585), (0.16, -0.67), (0, -0.69), (-0.16, -0.67)], 0.035, where=jaw, rings=1, edge=0.02, middle=(0, HEAD_Y - 0.68, 0))
    # a camisa: a gola enrolada e as listras
    body = who.loft(TORSO)
    collar = [(Vector((0.36 * math.sin(a), 3.44 * who.tall, 0.33 * math.cos(a))), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (2 * math.pi * k / 10 for k in range(10))]
    hem(m, "TorsoGola", green, collar, [(0.1, -0.22), (0.15, -0.05), (0.03, 0.1)])
    for y in (2.74, 3.18, 3.62):
        stripe(m, "TorsoListra", green, body, y, 0.105)
    for s in (-1, 1):
        arm = who.loft(SLEEVE, s)
        for y in (3.18, 3.56):
            stripe(m, "ArmRListra" if s > 0 else "ArmLListra", green, arm, y, 0.09, 8, 0.035)
        stripe(m, "ShinRListra" if s > 0 else "ShinLListra", green, who.loft(SHIN, s), 0.92, 0.07, 8, 0.03)
        glove(m, who, s)
    # os relógios dos outros, no braço esquerdo
    for k, (color, dial) in enumerate(((GOLD, WHITE), (lp.rgb(120, 196, 255), WHITE), (lp.rgb(255, 92, 104), WHITE))):
        p = who.at(-0.955, 2.03 + 0.15 * k, 0)
        m.cylinder("ForeLRelogio", color, 0.09, 0.185, tuple(p), segments=7)
        patch(m, "ForeLMostrador", dial, oval(p.z - 0.04, p.y, 0.09, 0.08, 6), 0.05, where=lambda z, y, g=0.0, p=p: Vector((p.x - 0.16 - g, y, z)), rings=1, edge=0.0, middle=tuple(p))
    return who.settle(m)


# ---------------------------------------------------------------------------
# Dona Fumaça
# ---------------------------------------------------------------------------

def shape_cloud(bm, puffs, heart, keep=None, inner=0.55, mouth=None, tuck=None, neck=None, plug=None):
    """A nuvem: a casca de um monte de bolas [(centro, raio)], vista de `heart`, sem nada por dentro. Cada bola vira um gomo que sobe do vinco até o alto
    dela, então o vinco cai certinho entre uma e outra. keep(k) = False deixa o gomo k de fora. mouth = o gomo aberto do rosto: tuck(ponto) leva a
    beirada dele até a pele; neck = o do pescoço, tampado no ponto plug."""
    middle = Vector(heart)
    rows = [(Vector(c) - middle, r) for c, r in puffs]
    ways = [c.normalized() for c, _ in rows]

    def reach(d):
        best = 0.05
        for c, r in rows:
            along = d.dot(c)
            gap = r * r - (c.length_squared - along * along)
            if gap > 0:
                best = max(best, along + math.sqrt(gap))
        return best
    # quem é vizinho de quem: os triângulos de Delaunay na esfera (o casco das direções)
    hull = lp.bmesh.new()
    marks = [hull.verts.new(w) for w in ways]
    lp.bmesh.ops.convex_hull(hull, input=marks)
    lp.bmesh.ops.triangulate(hull, faces=hull.faces)
    hull.verts.index_update()
    index = {v: k for k, v in enumerate(marks)}
    cache = {}

    def split(ids):
        """A direção em que as bolas `ids` se encontram (o vinco)."""
        key = tuple(sorted(ids))
        if key not in cache:
            d = sum((ways[i] for i in key), Vector()).normalized()
            for _ in range(40):  # anda até as bolas ficarem na mesma altura
                heights = []
                for i in key:
                    c, r = rows[i]
                    along = d.dot(c)
                    heights.append(along + math.sqrt(max(1e-4, r * r - (c.length_squared - along * along))) if r * r > c.length_squared - along * along else along * 0.7)
                low = heights.index(min(heights))
                d = (d + ways[key[low]] * 0.05 * (max(heights) - min(heights))).normalized()
            cache[key] = bm.verts.new(middle + d * reach(d))
        return cache[key]
    holes = {}
    for k, mark in enumerate(marks):
        if keep and not keep(k) and k not in (mouth, neck):
            continue
        loops = []
        faces = [f for f in mark.link_faces]
        if not faces:
            continue
        # as faces em volta, em ordem
        ordered, now = [], faces[0]
        while now is not None:
            ordered.append(now)
            nxt = None
            for f in faces:
                if f in ordered:
                    continue
                if len(set(f.verts) & set(now.verts)) == 2 and mark in (set(f.verts) & set(now.verts)):
                    nxt = f
                    break
            now = nxt
        n = len(ordered)
        for i, f in enumerate(ordered):
            g = ordered[(i + 1) % n]
            loops.append(split([index[v] for v in f.verts]))
            both = set(f.verts) & set(g.verts)
            if len(both) == 2:
                loops.append(split([index[v] for v in both]))
        if k in (mouth, neck):
            holes[k] = loops
            continue
        # loops = canto, meio, canto, meio...: por dentro, uma volta só com os meios
        top = bm.verts.new(middle + ways[k] * reach(ways[k]))
        ring = []
        for v in loops[1::2]:
            d = (ways[k] * (1 - inner) + (v.co - middle).normalized() * inner).normalized()
            ring.append(bm.verts.new(middle + d * reach(d)))
        n = len(ring)
        for i in range(n):
            j = (i + 1) % n
            corner = loops[(2 * i + 2) % len(loops)]
            bm.faces.new((top, ring[i], ring[j]))
            bm.faces.new((ring[i], loops[2 * i + 1], corner))
            bm.faces.new((ring[i], corner, ring[j]))
            bm.faces.new((ring[j], corner, loops[(2 * j + 1) % len(loops)]))
    hull.free()
    if mouth in holes:
        rim = holes[mouth]
        skin = [bm.verts.new(tuck(v.co)) for v in rim]
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            bm.faces.new((rim[i], rim[j], skin[j], skin[i]))
    if neck in holes:
        rim, middle = holes[neck], bm.verts.new(plug)
        for i in range(len(rim)):
            bm.faces.new((rim[i], rim[(i + 1) % len(rim)], middle))


def puffy(puffs, heart, mix=0.5, near=0.16):
    """A sombra da nuvem: ponto -> normal, tirada das bolas dela (metade a bola mais perto, metade a nuvem inteira). None = o ponto não é da nuvem."""
    rows, middle = [(Vector(c), r) for c, r in puffs], Vector(heart)

    def at(v):
        gaps = [(v - c).length - r for c, r in rows]
        if min(abs(g) for g in gaps) > 0.03:
            return None
        n = sum(((v - c).normalized() * math.exp(-(max(g, 0) / near) ** 2) for (c, _), g in zip(rows, gaps)), Vector()).normalized()
        return (n * mix + (v - middle).normalized() * (1 - mix)).normalized()
    return at


def to_skull(gap=-0.04):
    """Leva um ponto de fora até a pele da cabeça (a beirada do cabelo)."""

    def go(p):
        end = Vector((0, HEAD_Y + 0.05, 0.05))
        lo, hi = 0.0, 1.0
        for _ in range(16):
            t = (lo + hi) / 2
            lo, hi = (t, hi) if sunk(p.lerp(end, t), gap) <= 0 else (lo, t)
        return p.lerp(end, hi)
    return go


def fumaca():
    m, who = Softer("LadFumaca"), Medida("Fumaca")
    hair, light, dark = lp.rgb(124, 58, 226), lp.rgb(178, 116, 255), lp.rgb(40, 26, 58)
    pink, lips, lilac = lp.rgb(255, 92, 190), lp.rgb(255, 80, 178), lp.rgb(124, 58, 226)  # a boca é uma cor só dela: assim é uma peça solta, que a tela abre
    # o cabelão: uma nuvem de fumaça em volta da cabeça, mais clara em cima, onde ela se desfaz, com a ponta enrolada
    heart = (0, HEAD_Y + 0.2, 0.4)
    puffs = [((0, 5.32, -0.16), 0.56), ((0, 5.86, 0.45), 0.74), ((0, 5.2, 1.3), 0.76), ((0, 4.42, 1.72), 0.62), ((0, 3.62, 1.25), 0.68)]
    for s in (-1, 1):
        puffs += [((s * 0.7, 5.1, -0.1), 0.5), ((s * 1.14, 4.66, 0.02), 0.5), ((s * 1.16, 3.98, 0.2), 0.46), ((s * 0.86, 5.56, 0.5), 0.68), ((s * 1.46, 4.9, 0.7), 0.68), ((s * 1.42, 4.12, 0.85), 0.62),
                  ((s * 0.8, 3.5, 0.75), 0.52), ((s * 0.98, 4.5, 1.36), 0.68)]
    hidden = {len(puffs), len(puffs) + 1}
    puffs += [((0, HEAD_Y - 0.06, -0.04), 0.76), ((0, 3.2, 0.1), 0.5)]  # o rosto e o pescoço: aqui a nuvem é aberta
    # a metade de cima pega luz, como nuvem (só o topo claro, com a ponta, parecia uma berinjela com o cabinho)
    high = {k for k, (c, _) in enumerate(puffs) if c[1] > 4.85}
    add_open(m, "HeadCabelo", hair, shape_cloud, middle=heart, puffs=puffs, heart=heart, keep=lambda k: k not in hidden and k not in high, mouth=min(hidden), neck=max(hidden), tuck=to_skull(), plug=(0, 3.5, 0.3))
    add_open(m, "HeadCabeloAlto", light, shape_cloud, middle=heart, puffs=puffs, heart=heart, keep=lambda k: k in high)
    m.soft = dict.fromkeys(("HeadCabelo", "HeadCabeloAlto"), puffy(puffs, heart))
    lock(m, "HeadCabeloAlto", light, [(0.0, 6.4, 0.45), (0.12, 6.78, 0.45), (-0.04, 7.1, 0.44), (-0.36, 7.08, 0.42), (-0.32, 6.8, 0.4)], [0.34, 0.24, 0.18, 0.13, 0.07], 5)
    # a máscara de gatinho: pontuda em cima, com as orelhinhas e o fio dourado
    top, low = [(0, 0.2), (18, 0.27), (44, 0.46), (62, 0.3), (78, 0.16)], [(0, -0.04), (16, -0.06), (38, -0.2), (58, -0.12), (78, 0.06)]
    mask(m, "HeadMascara", INK, top, low, 0.06, 10, sides=(-78, 78))
    m.sweep("HeadFio", GOLD, [on_head(t, curve(top, abs(t)) - 0.02, 0.05) for t in (-68, -44, 0, 44, 68)], 0.034, segments=3)
    for s in (-1, 1):
        # a orelhinha: chata, larga embaixo, com o miolo rosa
        foot, out = on_head(s * 38, 0.46, 0.1), on_head(s * 38, 0.0, 1.0) - on_head(s * 38, 0.0)
        wide, tip = Vector((-out.z, 0, out.x)).normalized() * 0.2, foot + Vector((s * 0.13, 0.42, 0)) + out * 0.08
        cone(m, "HeadMascara", INK, [foot + wide - UP * 0.1, foot + out * 0.09 - UP * 0.04, foot - wide - UP * 0.1, foot - out * 0.1], tip)
        cone(m, "HeadMiolo", pink, [foot + wide * 0.55 + out * 0.055 + UP * 0.02, foot + out * 0.11 + UP * 0.02, foot - wide * 0.55 + out * 0.055 + UP * 0.02], foot.lerp(tip, 0.78) + out * 0.03)
        on = eye(m, s * 0.27, 0.1, 0.19, 0.19, 0.14, (s * 0.24, 0.03, 0.085, 0.1), n=11)
        lid(m, "HeadPalpebra", light, s * 0.27, 0.1, 0.19, 0.19, on, 0.16, slant=-0.035)
        if s > 0:
            wink(m, lp.rgb(180, 118, 254), 0.27, 0.1, 0.19, 0.19, on)
    # os brincões de argola, a boca pintada e a pinta
        m.torus("HeadBrinco", GOLD, 0.27, 0.052, (s * 0.86, HEAD_Y - 0.5, -0.06), (90, 0, 0), segments=7, tube_segments=3)
    patch(m, "HeadBoca", lips, [(-0.2, -0.36), (-0.09, -0.29), (0.0, -0.32), (0.09, -0.29), (0.24, -0.31), (0.14, -0.4), (0.0, -0.42), (-0.12, -0.4)], 0.07, rings=1, edge=0.0)
    patch(m, "HeadBoca", lips, [(-0.18, -0.38), (0.0, -0.415), (0.2, -0.36), (0.12, -0.48), (0.0, -0.51), (-0.12, -0.48)], 0.08, rings=1, edge=0.0)
    # a blusa listrada
    body = who.loft(TORSO)
    for y in (1.86, 2.16, 2.46):
        stripe(m, "TorsoListra", lilac, body, y, 0.085)
    for s in (-1, 1):
        side = "R" if s > 0 else "L"
        arm = who.loft(SLEEVE, s)
        for y in (2.02, 2.3):
            stripe(m, "Arm" + side + "Listra", lilac, arm, y, 0.075, 8, 0.035)
        # o cano da bota, com a barra virada
        shin = who.loft(SHIN, s)
        stripe(m, "Shin" + side + "Barra", pink, shin, 0.8, 0.12, 8, 0.12)
        if s < 0:
            hem(m, "ForeLPulseira", GOLD, around_loft(who.loft(FORE, s), 1.6, 8), [(-0.01, -0.07), (0.07, 0.0), (-0.01, 0.07)])
    # o quadril largo e o cinto com as bombinhas de fumaça
    hips = Loft([(1.12, 0.66, 0.46), (1.38, 0.92, 0.64), (1.66, 0.7, 0.5), (1.74, 0.6, 0.42)], 2.4)
    add_open(m, "HipCalca", lp.rgb(62, 34, 98), lambda bm: sheet(bm, [[hips.point(360 * (i + 0.5) / 10, y) for i in range(11)] for y, *_ in hips.rings]), middle=(0, 1.4, 0))
    stripe(m, "HipCinto", INK, hips, 1.63, 0.1, 10, 0.07)
    patch(m, "HipFivela", GOLD, oval(0, 1.63, 0.2, 0.15, 8, square=3), 0.13, where=hips.face, rings=1, edge=0.05)
    for turn in (-108, -48, 48, 108):
        p = hips.point(turn, 1.44, 0.13)
        m.sphere("HipBomba", lp.rgb(70, 76, 128), 0.21, tuple(p), segments=6, rings=4)
        if abs(turn) < 90:  # as da frente, com o pavio aceso
            out = Vector((p.x, 0, p.z)).normalized()
            m.sweep("HipPavio", lp.rgb(236, 214, 170), [p + Vector((0, 0.17, 0)) + out * 0.02, p + Vector((0, 0.32, 0)) + out * 0.12], 0.04, segments=3)
            m.sphere("HipFaisca", lp.rgb(255, 206, 60), 0.08, tuple(p + Vector((0, 0.35, 0)) + out * 0.14), segments=4, rings=2, material="Neon")
    return who.settle(m)


# ---------------------------------------------------------------------------
# Beto Pantufa
# ---------------------------------------------------------------------------

def heart_outline(x, y, k):
    return [(x + k * a, y + k * b) for a, b in ((0, -1), (0.62, -0.36), (0.98, 0.26), (0.72, 0.78), (0.3, 0.76), (0, 0.42), (-0.3, 0.76), (-0.72, 0.78), (-0.98, 0.26), (-0.62, -0.36))]


def bunny(m, who, side):
    """A pantufa de coelho: o pé gordo com a cara na ponta, uma orelha em pé e a outra dobrada."""
    foot = "FootR" if side > 0 else "FootL"
    pink, inner = lp.rgb(255, 170, 200), lp.rgb(255, 250, 252)
    x = side * who.at(0.39, 0, 0).x
    m.sphere(foot + "Coelho", pink, 1, (x, 0.3, -0.12), scale=(0.41, 0.285, 0.62), segments=7, rings=4)
    m.sphere(foot + "Coelho", pink, 1, (x, 0.43, -0.6), scale=(0.44, 0.36, 0.38), segments=8, rings=5)
    lock(m, foot + "Coelho", pink, [(x - 0.17, 0.7, -0.5), (x - 0.21, 1.0, -0.42), (x - 0.27, 1.28, -0.3)], [0.1, 0.15, 0.06], 4)
    lock(m, foot + "Coelho", pink, [(x + 0.17, 0.7, -0.5), (x + 0.25, 1.0, -0.46), (x + 0.47, 1.02, -0.5), (x + 0.56, 0.82, -0.56)], [0.1, 0.14, 0.14, 0.06], 4)

    def on(u, v, g=0.0):
        d = 1 - (u / 0.44) ** 2 - (v / 0.36) ** 2
        return Vector((x + u, 0.43 + v, -0.6 - 0.38 * math.sqrt(max(0.02, d)) - g))
    middle = (x, 0.43, -0.4)
    for s in (-1, 1):
        patch(m, foot + "Olho", INK, oval(s * 0.16, 0.09, 0.06, 0.085, 6), 0.035, where=on, rings=1, edge=-0.03, middle=middle)
    patch(m, foot + "Nariz", lp.rgb(240, 84, 120), oval(0, -0.02, 0.085, 0.06, 5), 0.06, where=on, rings=1, edge=0.0, middle=middle)
    patch(m, foot + "Dente", inner, [(-0.085, -0.09), (-0.08, -0.23), (0.08, -0.23), (0.085, -0.09)], 0.04, where=on, rings=1, edge=0.012, middle=middle)


def pantufa():
    m, who = model("LadPantufa", THIEF_TRIS, VIEW), Medida("Pantufa")
    robe, light, cream, skin, white = lp.rgb(255, 122, 28), lp.rgb(255, 200, 96), lp.rgb(255, 242, 220), lp.rgb(246, 188, 158), lp.rgb(250, 250, 246)
    hair, red = lp.rgb(96, 56, 36), lp.rgb(240, 66, 80)
    # o barrigão: a regata curta demais e a barriga de fora, com o umbigo
    belly = Loft([(1.86, 0.4, 0.42, 0, -0.24), (1.98, 0.8, 0.8, 0, -0.32), (2.34, 1.0, 1.04, 0, -0.38), (2.7, 0.97, 0.93, 0, -0.31), (3.0, 0.88, 0.66, 0, -0.16), (3.22, 0.74, 0.46, 0, -0.04), (3.32, 0.5, 0.34, 0, 0)], 2.2)
    cols = [-54, -36, -18, 0, 18, 36, 54]
    add_open(m, "TorsoPele", skin, lambda bm: sheet(bm, [[belly.point(t, y) for t in cols] for y in (1.86, 1.99, 2.28)]), middle=(0, 2.2, 0))
    add_open(m, "TorsoPele", skin, lambda bm: sheet(bm, [[belly.point(t, y, g) for t in cols] for y, g in ((2.76, -0.09), (3.0, 0.0), (3.22, 0.0), (3.38, 0.0))]), middle=(0, 3, 0))

    def neck(t):
        """O decote da regata: cavado no meio e subindo nas alças."""
        return 2.86 + 0.42 * min(1.0, abs(t) / 40) ** 1.6

    def tank(v, t):
        low = 2.2 + 0.05 * math.cos(math.radians(t * 2))
        return low + (neck(t) - low) * v
    add_open(m, "TorsoRegata", white, lambda bm: sheet(bm, [[belly.point(t, tank(v, t), g if abs(t) < 50 else g * 0.3) for t in cols] for v, g in ((0, 0.0), (0.06, 0.06), (0.48, 0.05), (0.94, 0.045), (1, 0.0))]), middle=(0, 2.7, 0))
    patch(m, "TorsoUmbigo", lp.rgb(186, 108, 86), oval(0.0, 2.1, 0.09, 0.06, 5), 0.012, where=belly.face, rings=1, edge=0.006)
    patch(m, "TorsoPelo", hair, [(0, 2.84), (0.09, 2.96), (0.21, 3.0), (0.12, 3.13), (0, 3.07), (-0.12, 3.13), (-0.21, 3.0), (-0.09, 2.96)], 0.06, where=belly.face, rings=1, edge=0.01)
    # o roupão aberto de listras em pé: em cima ele abraça a barriga; embaixo é uma saia solta, com avesso
    coat = Loft([(1.96, 1.05, 1.02, 0, -0.18), (2.36, 1.08, 1.14, 0, -0.357), (2.7, 1.05, 1.045, 0, -0.27), (3.0, 0.96, 0.79, 0, -0.11), (3.22, 0.82, 0.57, 0, -0.01), (3.34, 0.58, 0.43, 0, 0)], 2.2)
    skirt = Loft([(1.3, 1.17, 1.06, 0, 0.0), (1.68, 1.11, 1.04, 0, -0.08), (2.1, 1.06, 1.04, 0, -0.18)], 2.2)
    wide, thin = 0.118, 0.052
    steps, colors = [0.0], []
    for k in range(11):
        colors.append(light if k % 2 else robe)
        steps.append(steps[-1] + (thin if k % 2 else wide))
    steps = [v / steps[-1] for v in steps]

    def edge(y):
        """Até onde o roupão abre na altura y (graus a partir da frente)."""
        return curve([(1.3, 66), (1.68, 56), (2.1, 47), (2.8, 46), (3.32, 26)], y)

    def row(body, y):
        a = edge(y)
        return [body.point(a + (360 - 2 * a) * v, y) for v in steps]
    striped(m, "TorsoRoupao", colors, [row(coat, y) for y in (2.0, 2.36, 2.7, 3.0, 3.22, 3.34)])
    striped(m, "HipRoupao", colors, [row(skirt, y) for y in (1.3, 1.68, 2.1)], 0.06, (0, -0.1))
    # a gola de pelúcia, de uma ponta à outra por trás do pescoço, e a faixa desamarrada
    lapel = []
    for turn, y in ((47, 2.1), (47, 2.45), (45, 2.8), (39, 3.08), (32, 3.28), (52, 3.44), (110, 3.5), (180, 3.52), (250, 3.5), (308, 3.44), (328, 3.28), (321, 3.08), (315, 2.8), (313, 2.45), (313, 2.1)):
        t = turn if turn <= 180 else turn - 360
        if y > 3.35:
            p, out = Vector((0.44 * math.sin(math.radians(turn)), y, -0.4 * math.cos(math.radians(turn)))), Vector((math.sin(math.radians(turn)), 0.35, -math.cos(math.radians(turn)))).normalized()
            up = Vector((-out.x * 0.35, 1, -out.z * 0.35)).normalized()
        else:
            p = Vector(coat.point(turn, y))
            out = (Vector(coat.point(turn, y, 0.1)) - p).normalized()
            up = Vector((-1 if t > 0 else 1, 0, 0)) - out * out.dot(Vector((-1 if t > 0 else 1, 0, 0)))
            up = up.normalized()
        lapel.append((p, out, up))
    hem(m, "TorsoGola", light, lapel, [(-0.04, -0.17), (0.09, -0.1), (0.09, 0.08), (-0.06, 0.15)], closed=False, middle=(0, 2.9, -0.1))
    sash = [(Vector(skirt.point(a, 2.08)), (Vector(skirt.point(a, 2.08, 0.1)) - Vector(skirt.point(a, 2.08))).normalized(), UP) for a in (48 + 264 * i / 10 for i in range(11))]
    hem(m, "HipFaixa", red, sash, [(-0.02, -0.11), (0.08, 0.0), (-0.02, 0.11)], closed=False, middle=(0, 2.08, -0.1))
    for s, down in ((1, 0.62), (-1, 0.86)):
        p = Vector(skirt.point(s * 48, 2.06, 0.05))
        lock(m, "HipFaixa", red, [p, p + Vector((s * 0.05, -0.2, -0.13)), p + Vector((s * 0.02, -down, -0.1))], [0.09, 0.07, 0.1], 3)
    # a samba-canção de coração, os punhos e as pantufas
    for s in (-1, 1):
        side = "R" if s > 0 else "L"
        leg, fore = who.loft(SHORTS, s), who.loft(FORE, s)
        patch(m, "Leg" + side + "Coracao", red, heart_outline(0.47 * s, 1.42, 0.19), 0.06, where=leg.face, rings=1, edge=0.03, middle=(s * 0.46, 1.42, 0))
        hem(m, "Fore" + side + "Punho", cream, around_loft(fore, 2.05, 8), [(-0.02, -0.14), (0.12, 0.0), (-0.02, 0.14)])
        bunny(m, who, s)
    # o gorro de dormir listrado: a ponta mole cai no ombro, com a borla
    line = (46, 52, 66, 84, 90)
    shell(m, "HeadGorro", robe, line, 0.09, segments=12, rows=2, tuck=-0.02, top=0.14, soft=False)
    spine, fat = [(0.1, 0.7, 0.06), (0.5, 1.12, 0.1), (0.96, 1.08, 0.1), (1.24, 0.62, 0.07), (1.34, 0.1, 0.02)], [0.6, 0.43, 0.31, 0.21, 0.12]
    spine = [Vector((x, HEAD_Y + y, z)) for x, y, z in spine]
    lock(m, "HeadGorro", robe, spine, fat, 6)
    for k, half in ((0.8, 0.11), (2.2, 0.1)):  # as listras do gorro, em volta da ponta
        i, t = int(k), k - int(k)
        go = (spine[min(i + 1, 4)] - spine[i]).normalized()
        a = Vector((go.y, -go.x, 0)).normalized()
        ring = [(spine[i].lerp(spine[i + 1], t) + (a * math.cos(u) + Vector((0, 0, 1)) * math.sin(u)) * (fat[i] + (fat[i + 1] - fat[i]) * t), a * math.cos(u) + Vector((0, 0, 1)) * math.sin(u), go)
                for u in (2 * math.pi * j / 6 for j in range(6))]
        hem(m, "HeadGorroListra", light, ring, [(0.0, -half), (0.05, 0.0), (0.0, half)])
    m.blob("HeadBorla", cream, 0.25, (1.35, HEAD_Y - 0.1, 0.0), subdivisions=1, lumps=0.1, seed=2)
    cuff = []
    for k in range(12):
        turn = 360 * k / 12
        p = skull(turn, around(line, turn) - 1, 0.08)
        cuff.append((p, Vector((p.x, 0, p.z)).normalized(), UP))
    hem(m, "HeadGorroListra", light, cuff, [(-0.08, -0.15), (0.07, -0.1), (0.07, 0.12), (-0.08, 0.18)])
    # a máscara torta, os olhos de sono, a batata vermelha e o bigodão
    mask(m, "HeadMascara", INK, [(0, 0.33), (40, 0.36), (90, 0.24), (180, 0.18)], [(0, -0.12), (30, -0.2), (90, -0.06), (180, -0.06)], 0.06, 12, tilt=0.11)
    for s, y in ((-1, 0.07), (1, 0.16)):
        on = eye(m, s * 0.255, y, 0.21, 0.21, 0.15, (s * 0.22, y - 0.06, 0.08, 0.09), n=10)
        lid(m, "HeadPalpebra", lp.rgb(226, 156, 128), s * 0.255, y, 0.21, 0.21, on, 0.12 if s > 0 else -0.05, slant=0.03)
        if s > 0:
            wink(m, lp.rgb(228, 158, 130), 0.255, y, 0.21, 0.21, on)
    nose = face(0, -0.16)
    m.sphere("HeadNariz", lp.rgb(240, 120, 104), 0.2, (0, nose.y, nose.z - 0.1), scale=(1.2, 0.95, 1.0), segments=7, rings=5)
    for s in (-1, 1):
        lock(m, "HeadBigode", hair, [face(s * 0.04, -0.33, 0.1), face(s * 0.26, -0.35, 0.13), face(s * 0.5, -0.4, 0.1), face(s * 0.62, -0.26, 0.12)], [0.13, 0.15, 0.1, 0.03], 5)
    patch(m, "HeadBoca", MOUTH, oval(0.02, -0.5, 0.13, 0.05, 6), 0.03, rings=1, edge=0.01)
    return who.settle(m)


def sheet(bm, rows):
    """Uma folha de pontos (linhas de baixo para cima)."""
    made = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(made, made[1:]):
        for i in range(len(a) - 1):
            bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))


# ---------------------------------------------------------------------------
# os sacos (a origem é o nó; pendem para -Y e caem para +Z, nas costas)
# ---------------------------------------------------------------------------

def cifrao(m, label, ink, on, cy, k, middle):
    """O cifrão pintado no saco, da altura k para cima e para baixo de cy: uma fita baixa colada no pano (de perfil ele não vira dente). on(x, y, sobe) = o
    ponto do pano."""
    arc = [(k * 0.62 * math.cos(math.radians(a)), k * 0.5 + k * 0.5 * math.sin(math.radians(a))) for a in (14, 58, 102, 146, 190, 230, 266)]

    def ribbon(path, half, thick):
        flat = [Vector((u, v)) for u, v in path]
        track = []
        for i, p in enumerate(flat):
            go = (flat[min(i + 1, len(flat) - 1)] - flat[max(i - 1, 0)]).normalized()
            here = on(p.x, p.y)
            out = (on(p.x, p.y, 0.1) - here).normalized()
            up = on(p.x - go.y * 0.1, p.y + go.x * 0.1) - here
            track.append((here, out, (up - out * out.dot(up)).normalized()))
        hem(m, label, ink, track, [(-0.05, -half), (thick, -half * 0.72), (thick, half * 0.72), (-0.05, half)], closed=False, middle=middle)
    ribbon([(u, cy + v) for u, v in arc + [(-u, -v) for u, v in arc[::-1]]], k * 0.21, 0.045)
    for v in (1, -1):
        ribbon([(0, cy + v * k * 0.9), (0, cy + v * k * 1.36)], k * 0.17, 0.04)


def sack(name, tint, wide, tall, deep, fall, ink, patches=1, slump=0.0, seed=1, segments=12):
    """O saco de pano: a barriga gorda e torta, o pescoço apertado, a boca franzida, o cifrão, o remendo e a nota saindo. Pende das costas: a barriga
    fica `fall` studs atrás do nó, que está na mão, por cima do ombro."""
    m = lp.Model(name, limit=SACK_TRIS, view=(1.1, 0.35, 1.3))
    # de baixo para cima: (altura, meia largura, meia fundura, quanto cai para trás), do tamanho do saco
    rows = [(-1.0, 0.34, 0.34, 0.86), (-0.93, 0.74, 0.74, 0.9), (-0.74, 0.97, 0.97, 0.98), (-0.5, 1.0, 1.0, 1.0), (-0.3, 0.8, 0.8, 0.8), (-0.13, 0.42, 0.42, 0.4), (0.0, 0.15 / wide, 0.15 / deep, 0.0)]
    rows = [(y * tall, w * wide, d * deep, slump * math.sin(3.1 * -y), z * fall, 2.3) for y, w, d, z in rows]
    body = Loft(rows)

    def lumpy(turn, y):
        k = -y / tall
        return 0.05 * wide * math.sin(math.radians(turn * 3 + seed * 70) + k * 4) * math.sin(math.pi * min(1.0, k * 1.02))

    def cloth_of(bm):
        base = bm.verts.new((rows[0][3], rows[0][0] - 0.02, rows[0][4]))
        ring = [[bm.verts.new(body.point(360 * (i + 0.5) / segments, y, lumpy(360 * (i + 0.5) / segments, y))) for i in range(segments)] for y, *_ in rows]
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((ring[0][j], ring[0][i], base))
            for a, b in zip(ring, ring[1:]):
                bm.faces.new((a[i], a[j], b[j], b[i]))
    add_open(m, "Saco", tint, cloth_of, middle=(rows[3][3], rows[3][0], rows[3][4]))
    # a boca franzida, aberta em cima da mão, e a corda no nó
    def mouth(bm):
        low = [bm.verts.new((0.14 * math.cos(a), 0.02, 0.14 * math.sin(a))) for a in (2 * math.pi * i / 10 for i in range(10))]
        top = [bm.verts.new(((0.36 if i % 2 else 0.27) * math.cos(a), 0.36 + (0.05 if i % 2 else -0.03), (0.36 if i % 2 else 0.27) * math.sin(a))) for i, a in ((i, 2 * math.pi * i / 10) for i in range(10))]
        deepest = bm.verts.new((0, 0.16, 0))
        for i in range(10):
            j = (i + 1) % 10
            bm.faces.new((low[i], top[i], top[j], low[j]))
            bm.faces.new((top[j], top[i], deepest))
    m.add("Saco", tint, mouth)
    m.torus("Corda", lp.rgb(200, 150, 84), 0.165, 0.055, (0, 0.0, 0), segments=8, tube_segments=4)
    # a nota saindo da boca e, no saco grande, mais uma
    for k in range(1 if wide < 1 else 2):
        turn = 24 - 60 * k
        where = lp.place((0.06 - 0.2 * k, 0.44, 0.02 + 0.1 * k), (8, turn, -14 + 30 * k))
        m.add("Nota", BILL, shape_bill, where, wide=0.5, tall=0.44, depth=0.05)
        m.add("NotaFaixa", BILL_PALE, shape_bill, where, wide=0.2, tall=0.2, depth=0.075, up=0.09)

    # o cifrão gordo nas costas (+Z, para quem vem atrás) e o remendo costurado: x anda em volta da barriga
    def back(x, y, g=0.0):
        turn = 180 - math.degrees(x / (0.5 * (wide + deep)))
        return Vector(body.point(turn, y, g + lumpy(turn, y)))
    cifrao(m, "Cifrao", ink, back, -0.58 * tall, 0.42 * min(wide, tall * 0.8), (0, -0.58 * tall, rows[3][4]))
    spots = [(wide * 0.86, -0.44 * tall, 12), (-wide * 0.8, -0.78 * tall, -18)][:patches]
    for (x, y, tilt), color in zip(spots, (lp.rgb(255, 196, 66), lp.rgb(94, 170, 235))):
        out = oval(x, y, 0.2 * min(1.2, wide), 0.18 * min(1.2, wide), 8, tilt, square=4)
        patch(m, "Remendo", color, out, 0.05, where=back, rings=1, edge=0.03, middle=(0, y, rows[3][4]))
    m.pivot()
    return m


def shape_bill(bm, wide, tall, depth, up=0.0):
    """Uma nota gordinha, de pé, ondulada."""
    cols = 3
    sides = []
    for z in (-depth / 2, depth / 2):
        sides.append([[bm.verts.new((wide * (i / cols - 0.5), up + tall * (j - 0.5), z + 0.05 * math.sin(2.4 * math.pi * (i / cols)))) for i in range(cols + 1)] for j in (0, 1)])
    a, b = sides
    for i in range(cols):
        bm.faces.new((a[0][i], a[1][i], a[1][i + 1], a[0][i + 1]))
        bm.faces.new((b[0][i + 1], b[1][i + 1], b[1][i], b[0][i]))
        bm.faces.new((a[1][i], b[1][i], b[1][i + 1], a[1][i + 1]))
        bm.faces.new((a[0][i + 1], b[0][i + 1], b[0][i], a[0][i]))
    bm.faces.new((a[0][0], b[0][0], b[1][0], a[1][0]))
    bm.faces.new((a[0][cols], a[1][cols], b[1][cols], b[0][cols]))


def saco_mao_leve():
    return sack("SacoMaoLeve", lp.rgb(196, 226, 178), 0.72, 1.85, 0.62, 0.78, lp.rgb(24, 122, 70), 1, 0.08, 1)


def saco_fumaca():
    return sack("SacoFumaca", lp.rgb(228, 196, 255), 0.84, 1.55, 0.7, 0.62, lp.rgb(112, 46, 204), 1, -0.06, 2)


def saco_pantufa():
    return sack("SacoPantufa", lp.rgb(240, 200, 140), 1.32, 2.5, 1.12, 1.3, lp.rgb(196, 84, 24), 2, 0.1, 3, segments=14)


PEOPLE = [mao_leve, fumaca, pantufa]
SACKS = [saco_mao_leve, saco_fumaca, saco_pantufa]


def build():
    return [f() for f in PEOPLE + SACKS]


if __name__ == "__main__":
    lp.run(build)
