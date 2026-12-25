"""
RodaFrutas: a roda-gigante da Praia em que dá para subir, a Roda das Frutas (medidas no builder/fruit_wheel.py):
  RodaFrutas    a roda: o aro branco com a cinta de madeira, os braços, a rodela de laranja no eixo e as lampadinhas (Roda e Lampada giram)
  Cabine<Fruta> meia fruta deitada, como uma poltrona, com o banquinho e o guarda-solzinho; a origem é o pino, e ela fica sempre em pé
  RodaBase      os dois cavaletes redondos, o deck com a escadinha, a corda da fila, a placa e a barraquinha do operador
  SiriRoda      o siri mascarado de quepe, na alavanca (Alavanca vai e volta quando a roda anda)
  GuardaSolVoo  o guarda-sol de quem pula lá de cima; a origem é onde as mãos seguram

Rodar: python3 avenida/art/blender/build_all.py RodaFrutas"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "builder"))

import bmesh  # noqa: E402

import fruit_wheel as fw  # noqa: E402
import lowpoly as lp  # noqa: E402
from Bases import GOLD, INK, WHITE, rbox  # noqa: E402
from Esteiras import soft  # noqa: E402
from EsteirasNovas import Sub, capsule_between, curve  # noqa: E402

c = lp.rgb
CREAM, LIGHT, PLANK, OLD = c(252, 246, 232), c(240, 188, 118), c(206, 140, 80), c(150, 94, 54)
TEAL, TEAL_DARK, CORAL, CORAL_DARK = c(32, 172, 170), c(22, 126, 134), c(246, 98, 66), c(206, 62, 44)
BULB, ORANGE, ORANGE_LIGHT = c(255, 214, 104), c(255, 140, 36), c(255, 182, 70)
WOOD = dict(material="Wood")
W = fw.WHEEL
PI2 = 2 * math.pi


# ------------------------------------------------------------------------------------------------------------------------- formas daqui

def arc(r, angles, squash=1.0):
    """O perfil de uma meia bola de raio r, do fundo (0 grau) à boca (90), para shape_lathe."""
    return [(r * math.sin(math.radians(t)), -r * squash * math.cos(math.radians(t))) for t in angles]


def shape_ridge(bm, spine, widths, r, out=0.07, deep=0.2):
    """Um friso colado numa bola de raio r: a linha do meio em direções (vetores), a largura de cada ponto em studs. Alto no meio e com as beiradas
    enterradas na casca: só os dois lados que aparecem."""
    rows = []
    for i, (d, w) in enumerate(zip(spine, widths)):
        d = lp.Vector(d).normalized()
        t = (lp.Vector(spine[min(i + 1, len(spine) - 1)]) - lp.Vector(spine[max(i - 1, 0)])).normalized()
        s = d.cross(t).normalized()
        rows.append([bm.verts.new((d * r - s * (w / 2)).normalized() * (r - deep)), bm.verts.new(d * (r + out)), bm.verts.new((d * r + s * (w / 2)).normalized() * (r - deep))])
    for a, b in zip(rows, rows[1:]):
        for k in range(2):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))


def shape_bump(bm, d, r, w, h, seg, turn=0.0, tall=1.0):
    """Um calombo de ponta na direção `d` de uma bola de raio r: `w` de raio, `h` de altura, `tall` vezes mais comprido de pé. Só os lados."""
    d = lp.Vector(d).normalized()
    u = d.cross(lp.Vector((0, 1, 0)) if abs(d.y) < 0.97 else lp.Vector((0, 0, 1))).normalized()
    v = u.cross(d)
    top = bm.verts.new(d * (r + h))
    ring = [bm.verts.new(d * r + (u * math.cos(PI2 * (k + turn) / seg) + v * (tall * math.sin(PI2 * (k + turn) / seg))) * w) for k in range(seg)]
    for k in range(seg):
        bm.faces.new((ring[k], ring[(k + 1) % seg], top))


def shape_petal(bm, r, h, a0, a1, under, flap=0.32, bow=0.72, waist=0.56, thick=0.2):
    """Um gomo de guarda-solzinho, do ângulo a0 ao a1: o pano de cima, com a franja de bico, ou (`under`) o forro reto por baixo dele."""
    def at(rad, y, a):
        return bm.verts.new((rad * math.cos(a), y, -rad * math.sin(a)))

    e0, e1, f = at(r, 0, a0), at(r, 0, a1), at(r * 0.98, -flap, (a0 + a1) / 2)
    if under:
        low = bm.verts.new((0, h - thick, 0))
        bm.faces.new((low, e1, f))
        bm.faces.new((low, f, e0))
        return
    top, m0, m1 = bm.verts.new((0, h, 0)), at(r * waist, h * bow, a0), at(r * waist, h * bow, a1)
    for face in ((top, m0, m1), (m0, e0, e1, m1), (e0, f, e1)):
        bm.faces.new(face)


def shape_gores(bm, r, h, n, first, step, thick=0.1, flap=0.3, bow=0.7):
    """Os gomos de uma cor de um guarda-sol (o gomo first, first + step...): a cúpula de borda em y = 0 e ponta em y = h, com a franja de bico."""
    for g in range(first, n, step):
        a0, a1 = PI2 * g / n, PI2 * (g + 1) / n
        mid = (a0 + a1) / 2

        def at(rad, y, a):
            return (rad * math.cos(a), y, -rad * math.sin(a))

        def sheet(dy):
            top = bm.verts.new((0, h - dy, 0))
            m0, m1 = bm.verts.new(at(r * 0.58, h * bow - dy, a0)), bm.verts.new(at(r * 0.58, h * bow - dy, a1))
            e0, e1 = bm.verts.new(at(r, 0 - dy, a0)), bm.verts.new(at(r, 0 - dy, a1))
            f = bm.verts.new(at(r * 1.0, -flap - dy, mid))
            return top, m0, m1, e0, e1, f

        t, u = sheet(0.0), sheet(thick)
        for (p, q), flip in ((t, u), False), ((u, t), True):
            top, m0, m1, e0, e1, f = p
            for face in ((top, m0, m1), (m0, e0, e1, m1), (e0, f, e1)):
                bm.faces.new(face[::-1] if flip else face)
        ring_t, ring_u = (t[0], t[1], t[3], t[5], t[4], t[2]), (u[0], u[1], u[3], u[5], u[4], u[2])
        for k in range(6):
            k2 = (k + 1) % 6
            bm.faces.new((ring_t[k2], ring_t[k], ring_u[k], ring_u[k2]))


def shape_drip(bm, line, seg, first, dip, out):
    """Uma cinta colada por fora de uma casca de torno (`line`: raio e altura, de baixo para cima), do ponto `first` até a boca, com a beirada de
    baixo em ondas, que entra na casca."""
    rows = []
    for i in range(first, len(line)):
        r, y = line[i]
        rows.append([])
        for k in range(seg):
            a = PI2 * k / seg
            t = dip * (0.5 + 0.5 * math.cos(3 * a + 0.6)) if i == first else 0.0
            rows[-1].append((r + (line[i - 1][0] - r) * t, y + (line[i - 1][1] - y) * t, a))
    loops = [[bm.verts.new(((r + q) * math.cos(a), y, -(r + q) * math.sin(a))) for r, y, a in row] for row, q in [(rows[0], -0.14)] + [(row, out) for row in rows]]
    for p, q in zip(loops, loops[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((p[k], p[k2], q[k2], q[k]))


def shape_spot(bm, at, tall, wide, r, out=0.05, n=12):
    """Uma mancha oval colada numa bola de raio r, no meio da direção `at` (tall e wide em graus). A beirada some para dentro da casca."""
    d = lp.Vector(at).normalized()
    u = d.cross(lp.Vector((0, 1, 0))).normalized()
    v = u.cross(d)

    def dot(q, h, k):
        a = PI2 * k / n
        return bm.verts.new((d + u * math.tan(math.radians(wide * q)) * math.cos(a) + v * math.tan(math.radians(tall * q)) * math.sin(a)).normalized() * (r + h))

    top = bm.verts.new(d * (r + out))
    near, far = ([dot(q, h, k) for k in range(n)] for q, h in ((0.6, out), (1.0, -0.16)))
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((top, near[k], near[k2]))
        bm.faces.new((near[k2], near[k], far[k], far[k2]))


def ray(a, t):
    """Direção de uma meia bola de boca para cima: a em volta (graus), t a partir do fundo."""
    a, t = math.radians(a), math.radians(t)
    return (math.sin(t) * math.cos(a), -math.cos(t), math.sin(t) * math.sin(a))


def ring_points(r, n, z, y=0.0):
    return [(r * math.cos(PI2 * k / n), y + r * math.sin(PI2 * k / n), z) for k in range(n)]


def leaf(m, label, color, base, tip, w, bend=0.0, thick=0.1):
    """Folha gorda de duas pontas, dobrada para cima no meio (8 triângulos)."""
    a, b = lp.Vector(base), lp.Vector(tip)
    d = (b - a).normalized()
    up = lp.Vector((0, 1, 0)) if abs(d.y) < 0.9 else lp.Vector((0, 0, 1))
    side = d.cross(up).normalized()
    lift = side.cross(d).normalized()

    def build(bm):
        p = a.lerp(b, 0.48) + lift * bend
        ring = [bm.verts.new(q) for q in (p - side * (w / 2), p + lift * thick, p + side * (w / 2), p - lift * thick)]
        s, e = bm.verts.new(a), bm.verts.new(b)
        for k in range(4):
            k2 = (k + 1) % 4
            bm.faces.new((s, ring[k], ring[k2]))
            bm.faces.new((ring[k2], ring[k], e))

    m.add(label, color, build)


def shape_slat(bm, x, w, t, h):
    """Uma ripa de cantos redondos ao longo do eixo z, sem tampa nas pontas (elas entram nos anéis): w e t = metade da largura e da grossura."""
    ends = [[bm.verts.new((x + u, v, z)) for u, v in ((w, 0), (0.72 * w, t), (-0.72 * w, t), (-w, 0), (-0.72 * w, -t), (0.72 * w, -t))] for z in (-h, h)]
    for k in range(6):
        k2 = (k + 1) % 6
        bm.faces.new((ends[0][k], ends[0][k2], ends[1][k2], ends[1][k]))


# ------------------------------------------------------------------------------------------------------------------------------- a roda

def wheel():
    m = lp.Model("RodaFrutas", limit=5900, view=(0.55, 0.12, -1.4), sharp=lp.ORGANIC_ANGLE)
    hub, r, gap, n = W["hub"], W["r"], W["gap"], W["pods"]
    m.spin("Roda", (0, hub, 0), (0, 0, 1))
    m.spin("Lampada", (0, hub, 0), (0, 0, 1))
    front, back = Sub(m, (0, hub, -gap)), Sub(m, (0, hub, gap))
    # o aro grande, atrás das cabines: o tubo branco e, por dentro, a cinta de madeira
    back.loop("Roda", CREAM, ring_points(r, 44, 0.0), 0.46, 0.34, normal=(0, 0, 1), segments=6)
    back.loop("Roda", PLANK, ring_points(r - 1.5, 36, 0.0), 0.34, 0.26, normal=(0, 0, 1), segments=4, material="Wood")
    # a roda de dentro: os dois anéis e os degraus que os prendem, como a de um moinho: três ripas arredondadas em cada um
    ri, boards = 8.7, 12
    for part in (front, back):
        part.loop("Roda", CREAM, ring_points(ri, 27, 0.0), 0.36, 0.3, normal=(0, 0, 1), segments=5)
    for k in range(boards):
        a = PI2 * (k + 0.5) / boards
        step = lp.place((ri * math.cos(a), hub + ri * math.sin(a), 0), (0, 0, math.degrees(a) + 90))
        for x, color in ((-0.8, PLANK), (0, LIGHT), (0.8, PLANK)):
            m.add("Roda", color, shape_slat, step, "Wood", x=x, w=0.34, t=0.17, h=gap - 0.17)
    for k in range(n):
        a = PI2 * k / n
        ca, sa = math.cos(a), math.sin(a)
        # os braços: o da frente afina para a ponta, que passa na frente das frutas de cima
        for part, tip in ((front, 0.23), (back, 0.3)):
            part.sweep("Roda", CREAM, [(q * ca, q * sa, 0) for q in (1.4, ri, r)], [0.44, 0.34, tip], segments=6, caps=False)
        # a luva de madeira, na parte de dentro
        front.sweep("Roda", PLANK, [(q * ca, q * sa, 0) for q in (5.7, 7.5)], 0.52, segments=7, material="Wood")
        # o pino que segura a cabine e a flor da ponta, com a lâmpada no meio
        m.sweep("Roda", GOLD, [(r * ca, hub + r * sa, -gap), (r * ca, hub + r * sa, gap)], 0.2, segments=5, caps=False, material="Metal")
        front.dome("Roda", CORAL, 0.8, 0.34, pos=(r * ca, r * sa, -0.12), rot=(-90, 0, 0), segments=9, rings=1)
        front.dome("Lampada", BULB, 0.46, 0.4, pos=(r * ca, r * sa, -0.36), rot=(-90, 0, 0), segments=7, rings=2)
        # as lampadinhas: duas em cada braço da frente e uma no aro grande, entre uma cabine e a outra
        for q in (10.6, 13.9):
            front.dome("Lampada", BULB, 0.34, 0.34, pos=(q * ca, q * sa, -0.17), rot=(-90, 0, 0), segments=6, rings=2)
        b = PI2 * (k + 0.5) / n
        back.dome("Lampada", BULB, 0.44, 0.46, pos=(r * math.cos(b), r * math.sin(b), -0.24), rot=(-90, 0, 0), segments=6, rings=2)
    # o eixo: o tambor, com um prato em cada ponta, e o rosto da roda, uma rodela de laranja de cada lado, por fora dos cavaletes
    m.sweep("Roda", CREAM, [(0, hub, -gap), (0, hub, gap)], 1.5, segments=10, caps=False)
    for look in (-1, 1):
        s = Sub(m, (0, hub, look * gap), (0, 0 if look < 0 else 180, 0))
        s.lathe("Roda", ORANGE, [(0.0, -0.36), (2.1, -0.36), (2.3, 0.0), (2.1, 0.42), (0.0, 0.42)], rot=(-90, 0, 0), segments=14)
        orange(Sub(m, (0, hub, look * (AXLE + 0.42)), (0, 0 if look < 0 else 180, 0)), *((4.6, 30, 10) if look < 0 else (4.2, 20, 8)))
    m.pivot()
    return m


AXLE = 5.35  # até onde o mancal dos cavaletes chega: dali para fora, a rodela de laranja


def orange(s, r, seg, wedges):
    """A rodela de laranja que fecha o eixo: a casca gorda, o branquinho e os gomos fofos. O lado de fora é -z."""
    skin = [(0.0, -0.42), (0.8 * r, -0.42), (0.95 * r, -0.26), (r, 0.02), (0.965 * r, 0.3), (0.9 * r, 0.42), (0.86 * r, 0.42)]
    turn = Sub(s, rot=(-90, 0, 0))
    sheet(turn, ORANGE, shape_disc, (0, 0, 0), profile=skin, seg=seg, label="Roda")
    sheet(turn, CREAM, shape_disc, (0, -4, 0), profile=[(0.0, 0.52), (0.8 * r, 0.5), (0.86 * r, 0.42)], seg=seg, label="Roda")
    half, thin = math.pi / wedges, 0.036 * r
    for k in range(wedges):
        a = PI2 * k / wedges
        line = [(0.13 * r, 0.0)] + [(q * r, -(q * r * math.tan(half) - thin)) for q in (0.42, 0.68)] + [(0.765 * r, -0.62 * (0.7 * r * math.tan(half))), (0.785 * r, 0.0)]
        line += [(u, -v) for u, v in line[-2:0:-1]]
        pts = [(u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)) for u, v in line]
        sheet(s, ORANGE_LIGHT, shape_pillow, (0, 0, 9), pts=pts, z0=-0.46, z1=-0.74, label="Roda")


def shape_disc(bm, profile, seg):
    """O perfil girado no eixo Y, aberto: um ponto de raio 0 vira o bico de um leque."""
    rows = [[bm.verts.new((0, y, 0))] if r == 0 else [bm.verts.new((r * math.cos(PI2 * k / seg), y, -r * math.sin(PI2 * k / seg))) for k in range(seg)] for r, y in profile]
    for p, q in zip(rows, rows[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            face = (p[0], q[k2], q[k]) if len(p) == 1 else (q[0], p[k], p[k2]) if len(q) == 1 else (p[k], p[k2], q[k2], q[k])
            bm.faces.new(face)


def shape_pillow(bm, pts, z0, z1, inner=0.74):
    """Uma almofada baixa de contorno `pts` (no plano XY): os lados sobem de z0 até o contorno menor em z1, que fecha num leque."""
    n = len(pts)
    cx, cy = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    low = [bm.verts.new((x, y, z0)) for x, y in pts]
    high = [bm.verts.new((cx + (x - cx) * inner, cy + (y - cy) * inner, z1)) for x, y in pts]
    top = bm.verts.new((cx, cy, z1 + 0.25 * (z1 - z0)))
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((low[k], low[k2], high[k2], high[k]))
        bm.faces.new((high[k], high[k2], top))


# ------------------------------------------------------------------------------------------------------------------------- as cabines

TILT = 36  # a fruta deitada para trás: a beirada da frente baixa, o encosto alto
CUP = (0, -3.42, 0.0)
R, DEEP = 2.55, 2.02  # o raio da fruta e o do oco dela


MIRROR = lp.place(scale=(-1, 1, 1))


def sheet(f, color, builder, eye=(0, 0, 0), facing=False, label="Cabine", **kw):
    """Uma casca de um lado só, sem fundo, de costas para o ponto `eye` (ou, com `facing`, de frente para ele): a fruta é uma pele de várias cores,
    sem nada por dentro para pesar. O Blender escolhe sozinho o lado de uma casca aberta; a que ele vira errado entra desenhada no espelho, e o
    espelho da montagem põe a forma no lugar com o lado trocado."""
    test = bmesh.new()
    builder(test, **kw)
    bmesh.ops.recalc_face_normals(test, faces=test.faces)
    looks = sum(g.normal.dot(lp.Vector(eye) - g.calc_center_median()) for g in test.faces)
    test.free()
    if (looks > 0) == facing:
        f.add(label, color, builder, **kw)
        return

    def mirrored(bm):
        builder(bm, **kw)
        bmesh.ops.transform(bm, matrix=MIRROR, verts=bm.verts)

    f.add(label, color, mirrored, MIRROR)


def canopy(f, colors, r, h, n, label="Cabine", **kw):
    """O pano de um guarda-solzinho, um gomo de cada cor."""
    for g in range(n):
        for under in (False, True):
            sheet(f, colors[g % len(colors)], shape_petal, (0, -9, 0), under, label=label, r=r, h=h, a0=PI2 * g / n, a1=PI2 * (g + 1) / n, under=under, **kw)


def shape_shell(bm, profile, seg):
    """O perfil girado no eixo Y, sem as tampas."""
    lp.shape_lathe(bm, profile, seg)
    bmesh.ops.delete(bm, geom=[g for g in bm.faces if len(g.verts) == seg], context="FACES_ONLY")


def bowl(m, skin, meat, rind=None, scale=(1, 1, 1), seg=16, outside=None):
    """A meia fruta gorda, deitada para trás como uma poltrona: a casca, a polpa por dentro e, entre as duas, a beirada de outra cor (`rind`).
    `outside`: o perfil da casca, no lugar da meia bola. Devolve o pedaço, para o resto da fruta ir no mesmo giro."""
    f = Sub(m, CUP, (-TILT, 0, 0), scale=scale)
    lip, edge = (R - 0.14, 0.12), (R - 0.36, 0.12)
    sheet(f, skin, shape_shell, (0, -0.8, 0), profile=(outside or arc(R, (0, 30, 60, 90))) + [lip], seg=seg)
    if rind:
        sheet(f, rind, shape_shell, (0, 2, 0), True, profile=[lip, edge], seg=seg)
    sheet(f, meat, shape_shell, (0, 0.6, 0), True, profile=[edge if rind else lip, (DEEP, 0.04)] + arc(DEEP - 0.02, (52, 0)), seg=seg)
    return f


def seat(m, cushion):
    """A almofada do banquinho, dentro da fruta."""
    s = Sub(m, (0, -5.16, 0.12), (-8, 0, 0), scale=(1, 1, 0.8))
    sheet(s, cushion, shape_shell, (0, -2, 0), profile=[(1.54, -0.24), (1.62, 0.02), (1.38, 0.25), (0.0, 0.34)], seg=11)


def sunshade(m, a, b, r=2.72, h=0.92, y=-1.12, n=10, ball=True):
    """O guarda-solzinho, preso no pino, e os dois paus que seguram a fruta."""
    canopy(Sub(m, (0, y, 0), scale=(1, 1, 0.92)), (a, b), r, h, n)
    if ball:
        m.dome("Cabine", a, 0.42, 0.62, pos=(0, -0.3, 0), segments=8, rings=2)
    for x in (-1, 1):
        m.sweep("Cabine", CREAM, [(x * 2.3, y + 0.14, 0.05), (x * 2.5, CUP[1] + 0.05, 0.05)], 0.14, segments=5, caps=False)


def coco(m):
    shell, husk, meat = c(140, 84, 46), c(96, 54, 30), c(255, 252, 242)
    f = bowl(m, shell, meat)
    seat(m, c(255, 111, 160))
    # os três olhinhos do coco, que viram uma cara de susto, e os fiapos
    for d, q in (((-0.27, -0.76, -0.58), 0.3), ((0.27, -0.76, -0.58), 0.3), ((0, -0.94, -0.34), 0.36)):
        sheet(Sub(m, CUP), husk, shape_bump, d=d, r=R - 0.12, w=q, h=0.2, seg=9)
    for a, b, w in ((150, 34, 0.6), (30, 46, 0.55), (206, 20, 0.55), (-18, 22, 0.6), (96, 40, 0.6)):
        sheet(Sub(m, CUP), husk, shape_ridge, spine=[sph(a, b + t) for t in (0, 18, 36)], widths=[0.05, w, 0.05], r=R, out=0.1)
    # o canudo dobrado
    m.tube("Cabine", c(255, 111, 160), [(1.35, -2.2, 1.15), (1.85, -0.95, 1.5), (2.45, -0.72, 1.4)], 0.18, segments=5, cap_rings=1)
    sunshade(m, c(255, 111, 160), CREAM)


def melancia(m):
    skin, dark, meat, pale = c(74, 178, 78), c(28, 112, 58), c(244, 72, 84), c(226, 244, 196)
    f = bowl(m, skin, meat, rind=pale, scale=(1.06, 1.0, 0.98))
    for i in range(7):
        a = 360 * i / 7 + 90
        spine = [ray(a, t) for t in (8, 24, 42, 60, 74, 89)]
        sheet(f, dark, shape_ridge, spine=spine, widths=[0.16, 1.05, 0.72, 1.3, 0.8, 1.35], r=R)
    seat(m, c(255, 240, 214))
    # as sementes, no encosto
    for x, y in ((-1.15, 0.25), (-0.62, 1.0), (0.12, 1.3), (0.85, 0.85), (1.2, 0.12)):
        sheet(Sub(m, CUP), c(60, 28, 32), shape_bump, facing=True, d=(x, y + 0.2, 1.75), r=DEEP + 0.04, w=0.15, h=-0.16, seg=5, tall=1.7)
    sunshade(m, c(244, 72, 84), CREAM)


def abacaxi(m):
    skin, spike, meat, green = c(246, 178, 48), c(206, 118, 36), c(255, 232, 122), c(58, 158, 74)
    f = bowl(m, skin, meat, scale=(0.98, 1.04, 0.98))
    # a casca: os gomos em losango, em fila trocada
    for row, (t, n) in enumerate(((78, 11), (54, 9), (30, 6))):
        for i in range(n):
            sheet(f, spike, shape_bump, d=ray(360 * (i + 0.5 * (row % 2)) / n, t), r=R - 0.2, w=0.56, h=0.36, seg=4)
    seat(m, c(255, 111, 90))
    sunshade(m, c(255, 190, 60), c(44, 176, 160), ball=False)
    # a coroa, no alto do guarda-sol: as de fora abertas, as de dentro em pé
    m.dome("Cabine", green, 0.42, 0.5, pos=(0, -0.34, 0), segments=6, rings=1)
    for i in range(6):
        a = PI2 * (i + 0.5) / 6
        leaf(m, "Cabine", green, (0.1 * math.cos(a), -0.2, 0.1 * math.sin(a)), (1.4 * math.cos(a), 0.4, 1.2 * math.sin(a)), 0.66, bend=0.34)
    for i in range(3):
        a = PI2 * (i + 0.25) / 3
        leaf(m, "Cabine", c(92, 190, 86), (0, -0.1, 0), (0.5 * math.cos(a), 0.86, 0.5 * math.sin(a)), 0.62, bend=0.12)


def caju(m):
    ripe, skin, meat, nut = c(236, 58, 40), c(255, 132, 44), c(255, 214, 120), c(120, 86, 66)
    out = [(0.0, -2.06), (1.12, -1.92), (1.94, -1.04), (R, 0.0)]
    f = bowl(m, ripe, meat, outside=out)
    # o ombro mais claro, que escorre em ondas para o lado da castanha
    sheet(f, skin, shape_drip, line=out, seg=16, first=2, dip=0.55, out=0.06)
    seat(m, c(60, 176, 120))
    # a castanha, pendurada embaixo: um rim gordo, de lado para a rua
    pts, rs = curve([(-0.95, -5.0, -0.8), (0.0, -5.58, -0.98), (1.0, -4.9, -0.8)], [0.36, 0.52, 0.4], 2)
    m.tube("Cabine", nut, pts, rs, segments=7, cap_rings=1)
    sunshade(m, c(250, 84, 44), c(255, 206, 80), ball=False)
    twig(m, c(62, 160, 78))


def twig(m, green):
    """O cabinho com duas folhas, no alto do guarda-sol."""
    m.tube("Cabine", c(128, 86, 52), [(0, -0.32, 0), (0.05, 0.24, 0), (0.24, 0.64, 0)], [0.32, 0.2, 0.22], segments=5, cap_rings=1)
    leaf(m, "Cabine", green, (0.05, 0.2, 0), (-1.85, 0.36, -0.2), 0.95, bend=0.34)
    leaf(m, "Cabine", green, (0.05, 0.2, 0), (1.7, 0.2, 0.3), 0.84, bend=0.32)


def manga(m):
    skin, warm, red, meat, green = c(255, 190, 48), c(255, 146, 54), c(240, 96, 78), c(255, 220, 104), c(62, 160, 78)
    f = bowl(m, skin, meat, scale=(1.1, 1.0, 0.96))
    # a bochecha que pegou sol: laranja, e vermelha no meio
    sheet(f, warm, shape_spot, at=ray(-112, 60), tall=40, wide=50, r=R, out=0.04, n=14)
    sheet(f, red, shape_spot, at=ray(-116, 58), tall=24, wide=32, r=R, out=0.09, n=12)
    sheet(f, warm, shape_spot, at=ray(-24, 70), tall=17, wide=15, r=R, out=0.05, n=9)
    seat(m, c(120, 90, 220))
    sunshade(m, c(255, 150, 40), CREAM, ball=False)
    twig(m, green)


def limao(m):
    skin, pale, meat = c(126, 200, 52), c(244, 252, 210), c(190, 228, 92)
    f = bowl(m, skin, pale, scale=(1.04, 1.0, 0.98))
    # os gomos, no encosto e dos lados
    for a in range(-20, 201, 40):
        sheet(f, meat, shape_ridge, facing=True, spine=[ray(a, t) for t in (88, 56, 24)], widths=[1.34, 1.15, 0.3], r=DEEP, out=-0.12, deep=-0.06)
    for x in (-1, 1):
        f.lathe("Cabine", skin, [(0.74, -0.24), (0.42, 0.26), (0.0, 0.46)], pos=(x * (R - 0.12), -0.5, 0), rot=(0, 0, -x * 102), segments=7)
    seat(m, c(255, 214, 70))
    sunshade(m, c(126, 200, 52), c(255, 240, 120))


def sph(a, b):
    """Direção de uma bola: a em volta (graus, -90 é a frente), b abaixo da linha do meio."""
    a, b = math.radians(a), math.radians(b)
    return (math.cos(b) * math.cos(a), -math.sin(b), math.cos(b) * math.sin(a))


def aim(d):
    """O giro (graus) que leva +Y para a direção d."""
    d = lp.Vector(d).normalized()
    e = lp.Vector((0, 1, 0)).rotation_difference(d).to_euler("XYZ")
    return tuple(math.degrees(v) for v in e)


FRUIT = {"Coco": coco, "Melancia": melancia, "Abacaxi": abacaxi, "Caju": caju, "Manga": manga, "Limao": limao}


def cabin(name):
    m = lp.Model(f"Cabine{name}", limit=640, view=(0.7, -0.05, -1.4), sharp=lp.ORGANIC_ANGLE)
    m.spin("Cabine", (0, 0, 0), (0, 1, 0))
    FRUIT[name](Sub(m, scale=W["size"]))
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------------------------------------- a base

def flipflop(m, x, z, turn, sole, strap):
    """O pé do cavalete calça chinelo, que ninguém pisa na areia quente descalço."""
    s = Sub(m, (x, 0, z), (0, turn, 0))
    line = [(-0.8, 1.66), (0.8, 1.66), (1.04, 0.5), (1.24, -1.3), (0.72, -2.3), (-0.72, -2.3), (-1.24, -1.3), (-1.04, 0.5)]
    s.prism("Chinelo", sole, line, 0.6, pos=(0, 0.24, 0), plane="XZ", bevel=0.16)
    s.dome("Perna", TEAL, 1.02, 0.96, pos=(0, 0.4, -0.3), scale=(1.0, 1, 1.5), segments=8, rings=2)
    # a tira em Y: dos lados por cima do pé até o pino do dedão
    for q in (-1, 1):
        s.sweep("Chinelo", strap, [(q * 1.12, 0.42, 0.3), (q * 0.78, 1.2, -0.62), (0.0, 1.06, -1.5)], [0.24, 0.27, 0.22], segments=4, caps=False)
    s.sweep("Chinelo", strap, [(0, 1.16, -1.52), (0, 0.4, -1.74)], 0.2, segments=4, caps=False)


def ball(m, label, color, r, pos, seg=7):
    """A bolinha em cima de um pau (sem o fundo, que o pau tapa)."""
    sheet(Sub(m, pos), color, shape_shell, label=label, profile=[(0.72 * r, -0.66 * r), (r, 0.08 * r), (0.62 * r, 0.78 * r), (0.0, r)], seg=seg)


def shape_quad(bm, *corners):
    bm.faces.new([bm.verts.new(p) for p in corners])


def base():
    m = lp.Model("RodaBase", limit=3000, view=(0.7, 0.45, -1.4), sharp=lp.ORGANIC_ANGLE)
    m.separate("Lampada")
    hub = W["hub"]
    D, S = fw.DECK, fw.STEPS
    colors = iter(((CORAL, CREAM), (GOLD, CORAL), (c(255, 111, 160), CREAM), (c(96, 190, 82), GOLD)))
    # os cavaletes: pernas gordas e curvas, com uma luva clara, de chinelo no pé
    for fx, fz in fw.FEET:
        look = -1 if fz < 0 else 1
        for s in (-1, 1):
            top, foot = (s * 0.9, hub, look * 4.75), (s * fx, 0.9, fz)
            mid = (s * (fx * 0.56 + 0.9), hub * 0.43, look * 5.1)
            line, radii = curve([top, mid, foot], [0.6, 0.76, 0.96], 2)
            line, radii = [line[0]] + line[2:], [radii[0]] + radii[2:]
            m.sweep("Perna", TEAL, line, radii, segments=8, caps=False)
            a, b = lp.Vector(line[1]), lp.Vector(line[0])
            p, d = a.lerp(b, 0.1), (b - a).normalized()
            m.sweep("Luva", CREAM, [tuple(p - d * 0.55), tuple(p + d * 0.55)], 0.92, segments=8)
            flipflop(m, s * fx, fz, -s * 14 if look < 0 else -s * 10, *next(colors))
        # o mancal do eixo
        m.lathe("Mancal", TEAL_DARK, [(0.0, -0.5), (1.4, -0.5), (1.4, 0.34), (1.12, 0.6), (0.0, 0.6)], pos=(0, hub, look * 4.8), rot=(look * 90, 0, 0), segments=10)
        # o arco que junta as pernas
        arch = [(q * 5.8, 13.4 + 1.6 * (1 - q * q), look * 5.05) for q in (-1, -0.5, 0, 0.5, 1)]
        m.sweep("Arco", CREAM, arch, 0.33, segments=5, caps=False)
    # o deck: as tábuas, a saia de madeira e os degraus
    n, x, z0, z1, top = 6, D["x"], D["z0"], D["z1"], D["top"]
    step = (z1 - z0) / n
    for k in range(n):
        w = step / 2 - 0.035
        cut = [(-w, -0.42), (w, -0.42), (w, -0.13), (w - 0.13, 0.0), (0.13 - w, 0.0), (-w, -0.13)]
        m.prism("Tabua", (PLANK, LIGHT)[k % 2], cut, 2 * x - 0.4, pos=(0, top, z0 + step * (k + 0.5)), plane="ZY", material="Wood")
    # as toras da beirada, que arredondam o deck, e a saia por baixo
    rail = [(-x + 0.1, z1 - 0.1), (-x + 0.1, z0 + 0.1), (x - 0.1, z0 + 0.1), (x - 0.1, z1 - 0.1)]
    for a, b in zip(rail, rail[1:]):
        m.sweep("Tabua", OLD, [(a[0], top - 0.24, a[1]), (b[0], top - 0.24, b[1])], 0.27, segments=6, material="Wood")
    u, w0, w1, y = x - 0.24, z0 + 0.26, z1 - 0.12, top - 0.3
    for a, b in (((-u, w0), (u, w0)), ((u, w0), (u, w1)), ((u, w1), (-u, w1)), ((-u, w1), (-u, w0))):
        sheet(m, TEAL, lambda bm: shape_quad(bm, (a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], y, b[1]), (a[0], y, a[1])), (0, 0.5, (z0 + z1) / 2), label="Saia")
    for z, y, color in zip(S["z"], S["top"], (LIGHT, PLANK)):
        rbox(m, "Degrau", color, (2 * S["x"], 0.42, 1.15), (0, y - 0.21, z + 0.42), bevel=0.15, material="Wood")
        e = S["x"] - 0.35
        sheet(m, TEAL, lambda bm: shape_quad(bm, (-e, 0, z + 0.3), (e, 0, z + 0.3), (e, y - 0.2, z + 0.3), (-e, y - 0.2, z + 0.3)), (0, 0.3, z + 3), label="Saia")
    # os moirões e a corda da fila
    posts = [(-8.5, z0 + 0.35), (-5.7, z0 + 0.35), (5.7, z0 + 0.35), (8.5, z0 + 0.35), (-8.5, z1 - 0.5), (8.5, z1 - 0.5)]
    for px, pz in posts:
        m.sweep("Moirao", OLD, [(px, 0, pz), (px, 3.5, pz)], 0.28, segments=5, caps=False, material="Wood")
        ball(m, "Moirao", CORAL, 0.46, (px, 3.7, pz))
    pillars = [(-3.3, z0 + 0.35), (3.3, z0 + 0.35)]
    for a, b in ((posts[0], posts[1]), (posts[1], pillars[0]), (pillars[1], posts[2]), (posts[2], posts[3]), (posts[0], posts[4]), (posts[3], posts[5])):
        pts = [(a[0] + (b[0] - a[0]) * t, 3.3 - 0.6 * (1 - (2 * t - 1) ** 2), a[1] + (b[1] - a[1]) * t) for t in (0, 0.27, 0.73, 1)]
        m.sweep("Corda", c(236, 208, 150), pts, 0.17, segments=4, caps=False)
    # o portal com a placa: a tábua, o papel claro onde vai o nome, e meia melancia e um limão em cima
    for px, pz in pillars:
        m.sweep("Moirao", OLD, [(px, 0, pz), (px, 9.4, pz)], 0.33, segments=7, caps=False, material="Wood")
        ball(m, "Lampada", BULB, 0.52, (px, 9.75, pz))
    zs = z0 + 0.1
    board = lp.rounded_outline([(-4.15, -1.15), (4.15, -1.15), (4.15, 1.15), (-4.15, 1.15)], 0.7, 2)
    m.prism("Placa", PLANK, board, 0.46, pos=(0, 8.35, zs), plane="XY", bevel=0.15, material="Wood")
    m.prism("Placa", CREAM, lp.rounded_outline([(-3.78, -0.82), (3.78, -0.82), (3.78, 0.82), (-3.78, 0.82)], 0.5, 2), 0.2, pos=(0, 8.35, zs - 0.2), plane="XY")
    for q, color, inner in ((-2.5, c(74, 178, 78), c(244, 72, 84)), (2.5, c(126, 200, 52), c(220, 244, 150))):
        s = Sub(m, (q, 9.4, zs), (0, 0, -q * 5))
        half = [(1.12 * math.cos(math.pi * k / 6), 1.12 * math.sin(math.pi * k / 6)) for k in range(7)]
        s.prism("Enfeite", color, half, 0.5, plane="XY", bevel=0.1)
        s.prism("Enfeite", inner, [(u * 0.8, v * 0.8 + 0.02) for u, v in half], 0.62, plane="XY")
    booth(m)
    ruler(m)
    m.pivot()
    return m


def booth(m):
    """O posto do operador: o tambor listrado em que o siri sobe, na areia, e o guarda-sol de praia atrás dele."""
    s, h = Sub(m, (fw.BOOTH[0], 0, fw.BOOTH[1])), fw.BOOTH_TOP
    s.lathe("Tablado", CREAM, [(0.0, 0.0), (1.52, 0.0), (1.66, 0.5 * h), (1.46, h - 0.2), (0.0, h - 0.2)], segments=14)
    for k in range(7):
        a, w = PI2 * (2 * k + 0.5) / 14, PI2 / 28  # (cada listra em cima de uma das 14 faces do tambor)
        for y0, r0, y1, r1 in ((0.0, 1.54, 0.5 * h, 1.68), (0.5 * h, 1.68, h - 0.2, 1.48)):
            low, high = [(r0 * math.cos(q), y0, -r0 * math.sin(q)) for q in (a - w, a + w)], [(r1 * math.cos(q), y1, -r1 * math.sin(q)) for q in (a - w, a + w)]
            sheet(s, CORAL, lambda bm: shape_quad(bm, *low, *high[::-1]), (0, 0.5 * h, 0), label="Tablado")
    s.lathe("Tablado", LIGHT, [(0.0, h - 0.3), (1.54, h - 0.3), (1.7, h - 0.15), (1.54, h), (0.0, h)], segments=14, material="Wood")
    s.sweep("Pau", OLD, [(1.5, 0, 1.6), (1.3, 7.7, 1.2)], 0.19, segments=6, caps=False, material="Wood")
    t = Sub(s, (1.3, 7.5, 1.2), (10, 0, 10))
    canopy(t, (CORAL, CREAM), 3.3, 1.25, 12, label="Sombra", flap=0.36)
    t.dome("Sombra", GOLD, 0.3, 0.42, pos=(0, 1.16, 0), segments=6, rings=2)


def ruler(m):
    """A placa da altura: só anda quem for maior que o siri (a marca fica no joelho de todo mundo)."""
    s = Sub(m, (fw.RULER[0], 0, fw.RULER[1]), (0, fw.RULER[2], 0))
    s.sweep("Moirao", OLD, [(0, 0, 0.2), (0, 2.2, 0.2)], 0.26, segments=6, caps=False, material="Wood")
    s.prism("Placa", PLANK, lp.rounded_outline([(-1.75, -1.75), (1.75, -1.75), (1.75, 1.75), (-1.75, 1.75)], 0.6, 1), 0.36, pos=(0, 3.1, 0), plane="XY", bevel=0.12, material="Wood")
    s.prism("Placa", CREAM, lp.rounded_outline([(-1.46, -1.46), (1.46, -1.46), (1.46, 1.46), (-1.46, 1.46)], 0.4, 1), 0.2, pos=(0, 3.1, -0.17), plane="XY")
    # os risquinhos da régua e a marca, com o siri embaixo dela
    for k in range(5):
        w = 0.5 if k % 2 else 0.8
        s.box("Regua", INK, (w, 0.13, 0.12), pos=(-1.38 + w / 2, 1.9 + 0.58 * k, -0.26))
    s.box("Regua", CORAL, (2.0, 0.17, 0.14), pos=(0.3, 2.62, -0.26))
    s.dome("Regua", CORAL, 0.44, 0.16, pos=(0.42, 2.08, -0.24), rot=(-90, 0, 0), scale=(1.25, 1, 0.74), segments=9, rings=2)
    for q in (-1, 1):
        s.dome("Regua", CORAL, 0.22, 0.12, pos=(0.42 + q * 0.62, 2.36, -0.24), rot=(-90, 0, 0), segments=6, rings=1)


# ------------------------------------------------------------------------------------------------------------------------------- o siri

def crab():
    """O operador. A origem é o chão do tablado, no meio dele, e ele olha para -z."""
    m = lp.Model("SiriRoda", limit=2400, view=(-0.55, 0.3, -1.4), sharp=lp.ORGANIC_ANGLE)
    lever = (-1.5, -1.05, -0.5)
    m.spin("Alavanca", lever, (1, 0, 0))
    shell, light, leg = c(240, 84, 54), c(255, 122, 78), c(206, 62, 44)
    # o casco: largo, de barriga clara
    prof = [(0, 0.62), (0.62, 0.64), (1.02, 0.78), (1.2, 1.04), (1.12, 1.34), (0.86, 1.62), (0.48, 1.78), (0, 1.82)]
    m.lathe("Casco", shell, prof, scale=(1.18, 1, 0.92), segments=16)
    m.sphere("Barriga", c(255, 190, 140), 0.86, pos=(0, 0.98, -0.24), scale=(1.06, 0.62, 1.0), segments=10, rings=5)
    for x, z, q in ((-0.62, 0.35, 0.2), (0.5, 0.5, 0.24), (0.02, 0.62, 0.15)):
        m.dome("Casco", light, q, 0.07, pos=(x, 1.62 - 0.12 * abs(x), z), rot=(24, 0, -20 * x), segments=7, rings=1)
    # os olhos no talo, a máscara de ladrão por cima e as pontas do nó voando atrás
    for s in (-1, 1):
        m.capsule("Talo", shell, 0.5, 0.15, pos=(s * 0.36, 1.86, -0.42), rot=(0, 0, s * -6), segments=7, rings=1)
        eye = (s * 0.4, 2.42, -0.46)
        m.sphere("Olho", WHITE, 0.37, pos=eye, segments=11, rings=6)
        look = lp.Vector((-0.3, -0.05, -1)).normalized()
        m.dome("Pupila", INK, 0.2, 0.1, pos=tuple(lp.Vector(eye) + look * 0.33), rot=aim(look), segments=10, rings=2)
        m.sphere("Brilho", WHITE, 0.07, pos=tuple(lp.Vector(eye) + lp.Vector((-0.1 + 0.06 * s, 0.12, -0.42))), segments=6, rings=3)
        ringed = [(eye[0] + 0.45 * math.cos(a), eye[1] + 0.36 * math.sin(a), eye[2] - 0.05) for a in [PI2 * k / 10 for k in range(10)]]
        m.loop("Mascara", INK, ringed, 0.15, 0.2, normal=(0, 0, 1), segments=5)
        capsule_between(m, "Mascara", INK, (s * 0.5, 2.44, -0.02), (s * 0.62, 2.62 + 0.1 * s, 0.86), 0.1, segments=5)
        # as sobrancelhas de quem está aprontando
        capsule_between(m, "Sobrancelha", INK, (s * 0.18, 2.84, -0.66), (s * 0.66, 2.98, -0.6), 0.075, segments=5)
        # as patinhas
        for z, dz in ((-0.3, -0.42), (0.12, 0.0), (0.5, 0.42)):
            m.tube("Pata", leg, [(s * 0.95, 0.95, z), (s * 1.42, 1.02, z + dz * 0.6), (s * 1.62, 0.5, z + dz), (s * 1.6, 0.06, z + dz * 1.1)], [0.18, 0.17, 0.14, 0.08], segments=5, cap_rings=1)
    # o sorriso torto, com um dente de ouro
    m.tube("Boca", c(92, 20, 32), [(-0.5, 1.32, -1.02), (-0.2, 1.16, -1.14), (0.16, 1.17, -1.14), (0.5, 1.42, -1.0)], [0.06, 0.09, 0.09, 0.06], segments=6, cap_rings=1)
    m.box("Dente", GOLD, (0.2, 0.22, 0.12), (0.14, 1.2, -1.2), material="Metal")
    # o quepe de comandante, meio de lado
    h = Sub(m, (0.1, 2.84, 0.02), (13, 0, -11))
    h.lathe("Quepe", c(28, 62, 118), [(0.0, 0.0), (0.6, 0.0), (0.64, 0.3), (0.0, 0.3)], segments=12)
    h.lathe("Quepe", CREAM, [(0.0, 0.26), (0.62, 0.26), (0.9, 0.46), (0.84, 0.64), (0.48, 0.76), (0.0, 0.76)], segments=12)
    h.prism("Quepe", INK, [(-0.58, -0.3), (0.58, -0.3), (0.5, -0.72), (0.24, -0.9), (-0.24, -0.9), (-0.5, -0.72)], 0.1, pos=(0, 0.06, 0), rot=(-14, 0, 0), bevel=0.03)
    h.dome("Quepe", GOLD, 0.17, 0.1, pos=(0, 0.42, -0.74), rot=(-66, 0, 0), segments=7, rings=1, material="Metal")
    # a garra da esquerda de quem olha, com um coco gelado
    claw(m, "Garra", light, (1.1, 1.2, -0.3), (1.75, 1.05, -0.75), (1.95, 1.5, -1.0), up=(0.05, 1, -0.2), size=0.92)
    k = Sub(m, (2.02, 2.42, -1.12), (-8, 0, -8))
    k.sphere("Coco", c(96, 170, 74), 0.5, scale=(1, 0.95, 1), segments=9, rings=5)
    k.cylinder("Coco", CREAM, 0.08, 0.3, pos=(0, 0.46, 0), segments=9)
    k.tube("Canudo", c(255, 111, 160), [(0.05, 0.4, 0), (0.12, 0.9, 0), (0.4, 1.08, 0)], 0.06, segments=5, cap_rings=1)
    # a alavanca, e a garra que a segura: vão e voltam juntas
    x, y, z = lever
    m.box("Caixa", TEAL_DARK, (0.9, 0.7, 1.3), pos=(x, y - 0.1, z), bevel=0.16)
    m.sweep("Caixa", OLD, [(x, -fw.BOOTH_TOP, z), (x, y - 0.3, z)], 0.26, segments=7, caps=False, material="Wood")
    m.tube("Alavanca", c(208, 214, 226), [(x, y, z), (x, y + 1.7, z - 0.25), (x, y + 2.5, z - 0.4)], 0.13, segments=6, cap_rings=1, material="Metal")
    m.sphere("Alavanca", c(230, 48, 48), 0.36, pos=(x, y + 2.75, z - 0.44), segments=9, rings=5)
    claw(m, "Alavanca", light, (-0.9, 1.15, -0.3), (-1.4, 1.05, -0.5), (x, y + 1.95, z - 0.02), up=(0.0, 0.25, -1), size=0.86)
    m.pivot()
    return m


def claw(m, label, color, shoulder, elbow, palm, up, size):
    """Um braço com a garra: a palma gorda e os dois dedos em V, abertos para `up`."""
    m.tube(label, color, [shoulder, elbow, palm], [0.24, 0.22, 0.26], segments=7, cap_rings=1)
    p, u = lp.Vector(palm), lp.Vector(up).normalized()
    side = u.cross(lp.Vector((0, 0, 1)) if abs(u.z) < 0.8 else lp.Vector((0, 1, 0))).normalized()
    m.sphere(label, color, 0.46 * size, pos=tuple(p + u * 0.24 * size), scale=(1, 1.05, 0.86), segments=8, rings=5)
    for s, long in ((-1, 1.0), (1, 0.82)):
        pts = [p + u * 0.4 * size + side * (0.2 * s * size), p + u * (0.86 * long * size) + side * (0.46 * s * size), p + u * (1.28 * long * size) + side * (0.2 * s * size)]
        m.tube(label, color, [tuple(q) for q in pts], [0.25 * size, 0.19 * size, 0.06], segments=6, cap_rings=1)


# ------------------------------------------------------------------------------------------------------------- o guarda-sol de quem pula

def parasol():
    m = lp.Model("GuardaSolVoo", limit=600, view=(0.8, -0.1, -1.4), sharp=lp.ORGANIC_ANGLE)
    for first, color in ((0, CORAL), (1, CREAM)):
        m.add("Pano", color, shape_gores, lp.place((0, 3.0, 0)), r=3.3, h=1.35, n=12, first=first, step=2, flap=0.36, thick=0.12)
    m.sphere("Ponta", GOLD, 0.26, pos=(0, 4.5, 0), segments=8, rings=5)
    m.tube("Cabo", PLANK, [(0, 4.3, 0), (0, 1.5, 0), (0, -0.7, 0), (0.12, -1.02, 0), (0.44, -1.1, 0), (0.62, -0.84, 0)], [0.13, 0.13, 0.14, 0.15, 0.15, 0.13], segments=7, cap_rings=1, material="Wood")
    for k in range(6):
        a = PI2 * (k + 0.5) / 6
        m.sweep("Vareta", PLANK, [(0.1 * math.cos(a), 2.0, 0.1 * math.sin(a)), (1.75 * math.cos(a), 3.42, 1.75 * math.sin(a))], 0.05, segments=3, caps=False, material="Wood")
    m.cylinder("Vareta", GOLD, 0.24, 0.24, pos=(0, 2.0, 0), segments=8)
    m.pivot()
    return m


def build():
    return [wheel(), base(), crab(), parasol()] + [cabin(f) for f in fw.FRUITS]


if __name__ == "__main__":
    lp.run(build)
