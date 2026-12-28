"""
EsteirasGuarda: as 15 esteiras tradicionais, cada uma com o seu guardião. O corpo é sempre uma esteira de verdade, igual dos dois lados: a base
baixa com a lona que dá a volta no rolo de trás, dois corrimãos grossos que sobem do chão até o arco, o arco com o fundo escuro e a tela, e em cima
do arco o guardião olhando para quem corre (+X), porque é dali que o jogador vê a esteira. As patas dele são a ponta dos corrimãos e o corpo fica
sentado atrás do arco, virado para a praça. O material e a silhueta mudam em cada nível.
Os nomes são novos (EsteiraGuarda1, EsteiraGuarda2...): as Esteira<n> e as EsteiraNova<n> que já estão no jogo não mudam. O TreadmillLook usa a
guardiã quando ela foi enviada ao grupo, a nova enquanto não foi, e a primeira se faltar a nova.
A lona, a beirada dela (as luzes do nível) e a placa da tela ficam no lugar de sempre. Tudo cabe num círculo de 9,5 studs em volta de x = -2,5, e
abaixo de 6 studs nada passa de 5,5 para os lados (o caminho e o quadro dos minijogos ficam livres).
As cabeças, os braços e os corpos são de argila (clay.py): uma pele só, pintada na linha da cor.
As peças que se mexem têm rótulo próprio, e o ponto e o eixo delas saem no models.json (spin_axes), os mesmos do Config.FX.Treadmill.Guard.
Aqui ficam os níveis 1 a 5 e as formas que todas usam; do 6 ao 10, no EsteirasGuarda2.py; do 11 ao 15, no EsteirasGuarda3.py.

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py EsteirasGuarda"""
import copy
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import lowpoly as lp  # noqa: E402
from Bases import CHROME, METAL, NEON, layout, rbox  # noqa: E402
from Esteiras import soft  # noqa: E402
from EsteirasNovas import Sub, capsule_between, curve, disc  # noqa: E402
from clay import Clay, egg, either, lay, paint, split, spots  # noqa: E402

c = lp.rgb
VIEW = (1.6, 0.75, 0.55)  # a prévia olha de trás de quem corre
DRAWN = 10600  # como desenhada; o que vale para o jogo é o que sobra depois da limpeza (hidden e simplify): até bases.ESTEIRA_TRIS
FAR = 3480  # o que fica de longe, como desenhado: depois da limpeza cabe em bases.LONGE_TRIS
KEEP = {"Olho", "Lona", "Cabeca", "Arco", "Fundo", "Braco", "Vulto"}
IN, OUT, TOP_IN, TOP_OUT = 2.65, 4.15, 7.2, 8.25  # o arco: a metade da largura por dentro e por fora, a altura por dentro e por fora
BACK, FRONT = -6.1, -4.6  # e de onde até onde ele vai na corrida
RAIL = 3.3  # o meio de cada corrimão
SIDES = (-1, 1)


class Guarda:
    """O corpo tradicional que todas dividem. Cada parte recebe as cores do nível."""

    def __init__(self, n, movers=None, keep=(), hides=(), sharp=lp.SHARP_ANGLE, far=FAR):
        T = layout()["look"]["Treadmill"]
        belt = T["Belt"]
        self.x0, self.x1, self.half, self.top = belt["X0"], belt["X1"], belt["Half"], belt["Top"]
        self.y = T["SignPoint"][1]  # o meio da tela
        m = self.m = lp.Model(f"EsteiraGuarda{n}", limit=DRAWN, view=VIEW, sharp=sharp)
        m.far, m.keep = far, set(KEEP) | set(keep)
        for label, (point, axis) in (movers or {}).items():
            m.spin(label, point, axis)
        for label in hides:  # aparece e some sozinha (a pálpebra, a chave que pisca)
            m.separate(label)

    def deck(self, frame, lona, rail, hub, mat=None, rail_mat=None, hub_mat=None):
        """A base: a caixa baixa, a lona que dá a volta no rolo de trás, os dois frisos de pisar e as tampas do rolo."""
        m, mat, rail_mat, hub_mat = self.m, mat or {}, rail_mat or {}, METAL if hub_mat is None else hub_mat
        x0, x1 = self.x0 - 0.5, self.x1
        soft(m, "Corpo", frame, (x1 - x0 + 0.3, 0.7, 2 * self.half + 0.5), ((x0 + x1) / 2 - 0.15, 0.35, 0), 0.3, plane="XZ", bevel=0.12, steps=2, segments=1, **mat)
        rbox(m, "Lona", lona, (x1 - x0 - 0.1, 0.12, 2 * self.half - 0.1), ((x0 + x1) / 2, self.top - 0.05, 0))
        m.cylinder("Lona", lona, 2 * self.half - 0.1, 0.41, pos=(x1 + 0.02, 0.4, 0), axis="Z", segments=14)
        for s in SIDES:
            soft(m, "Trilho", rail, (x1 - x0 + 0.1, 0.24, 0.62), ((x0 + x1) / 2, 0.83, s * 2.62), 0.1, plane="XZ", bevel=0.09, steps=1, segments=2, **rail_mat)
            m.cylinder("Tampa", hub, 0.5, 0.52, pos=(x1 + 0.02, 0.46, s * 2.62), axis="Z", segments=12, bevel=0.1, **hub_mat)

    def arch(self, color, depth=1.5, r=1.7, bevel=0.26, label="Arco", x=None, out=OUT, high=TOP_OUT, inner=IN, low=TOP_IN, r_in=0.7, foot=0.0, segments=None, steps=4, **mat):
        """O arco: dois pilares e a verga numa peça só, de canto bem redondo."""
        line = [(-out, foot), (-inner, foot), (-inner, low), (inner, low), (inner, foot), (out, foot), (out, high), (-out, high)]
        segments = segments or (1 if self.m.sharp >= lp.ORGANIC_ANGLE else 2)  # nas de bicho a luz já corre pela beirada: um chanfro basta
        low_r = bevel + 0.08  # o canto do pé tem de caber a beirada redonda
        self.m.slab(label, color, lp.rounded_outline(line, [low_r, low_r, r_in, r_in, low_r, low_r, r, r], steps), depth, pos=((BACK + FRONT) / 2 if x is None else x, 0, 0), plane="ZY", bevel=bevel, segments=segments, **mat)

    def hollow(self, dark, x=-5.15, high=TOP_IN + 0.3, **mat):
        """O fundo escuro do arco: é contra ele que o corredor aparece."""
        rbox(self.m, "Fundo", dark, (0.5, high - 0.3, 2 * IN + 0.5), (x, (high + 0.3) / 2, 0), **mat)

    def screen(self, dark, trim, w=4.75, h=2.2, r=0.42, lip=0.26, **mat):
        """A chapa escura atrás da placa da tela e a moldura gorda em volta."""
        soft(self.m, "Moldura", trim, (0.42, h + 2 * lip, w + 2 * lip), (-4.98, self.y, 0), r + lip * 0.8, plane="ZY", bevel=0.14, segments=1, steps=3, **mat)
        soft(self.m, "Tela", dark, (0.4, h, w), (-4.9, self.y, 0), r, plane="ZY", bevel=0.05, segments=1)

    def motor(self, color, vent, high=1.62, vent_mat=None, **mat):
        """A tampa do motor, na frente da lona."""
        m = self.m
        line = lp.rounded_outline([(-5.0, 0.6), (-3.95, 0.6), (-4.3, high), (-5.0, high)], [0.05, 0.1, 0.42, 0.05], 4)
        m.prism("Motor", color, line, 2 * IN + 0.1, plane="XY", **mat)  # as pontas ficam dentro dos pilares
        for k in range(3):
            rbox(m, "Grade", vent, (0.12, 0.1, 2.4), (-4.24 + 0.08 * k, high - 0.24 - 0.2 * k, 0), rot=(0, 0, -16), **(vent_mat or {}))

    def done(self):
        self.m.pivot()
        return self.m


def bolt(m, pos, axis="X", r=0.16, color=CHROME, label="Parafuso", **mat):
    """O parafuso de cabeça redonda com o rebaixo."""
    s = Sub(m, pos, {"X": (0, 0, -90), "-X": (0, 0, 90), "Y": (0, 0, 0), "Z": (90, 0, 0), "-Z": (-90, 0, 0)}[axis])
    s.lathe(label, color, [(r, 0.0), (r * 0.92, 0.07), (r * 0.5, 0.11), (0.0, 0.11)], segments=8, **(mat or METAL))


def wheel_plate(m, label, color, r, w, x, y, z, rim=None, out=1, inside=False, hub=True, segments=18):
    """A anilha de borracha: a borda gorda, o prato fundo e o friso claro. `out`: para que lado ela olha. `inside`: o lado de dentro também aparece;
    `hub`: o prato do meio aparece (não tem outra anilha encostada nele)."""
    k = w / 2
    line = [(r, -k * 0.6), (r, k * 0.6), (r * 0.93, k), (r * 0.7, k)] + ([(r * 0.62, k * 0.5), (0.0, k * 0.5)] if hub else [])
    line = [(0.0, -k * 0.5), (r * 0.62, -k * 0.5), (r * 0.7, -k), (r * 0.93, -k)] + line if inside else [(r * 0.8, -k * 0.6)] + line
    q = Sub(m, (x, y, z), (90 * out, 0, 0))
    q.lathe(label, color, line, segments=segments)
    if rim is not None:
        t = -1 if inside else 1
        q.add(label, rim, shape_band, lp.place((0, t * k * 1.02, 0), (0, 0, 0 if t > 0 else 180)), profile=[(r * 0.84, 0.0), (r * 0.75, 0.02)], segments=segments)


def shape_band(bm, profile, segments):
    """Uma argola larga: o perfil [(raio, y), ...] girado no eixo Y, aberto nas pontas (elas ficam enterradas no braço ou no tubo que ela abraça)."""
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / segments), y, -r * math.sin(2 * math.pi * k / segments))) for k in range(segments)] for r, y in profile]
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))


def band(m, label, color, p, way, r, w, thick=0.12, segments=12, kind="round", **mat):
    """A argola em volta de um tubo de raio `r` que passa por `p` na direção `way`: "round" (o friso gordo), "flat" (a faixa lisa, com as beiradas
    debaixo dos frisos) ou "step" (de quina)."""
    k, inner, outer = w / 2, r - 0.06, r + thick
    line = {"round": [(inner, -k), (outer, 0.0), (inner, k)], "flat": [(outer, -k), (outer, k)], "step": [(inner, -k), (outer, -k * 0.7), (outer, k * 0.7), (inner, k)]}[kind]
    s = Sub(m)
    s.at = aim(p, way) @ lp.place(rot=(0, 0, -90))
    s.add(label, color, shape_band, None, mat.get("material", ""), profile=line, segments=segments)


def shape_drape(bm, rows, thick):
    """O pano dobrado: a grade de pontos e a mesma grade um tico para dentro (cada ponto traz a direção de fora), com a beirada fechada."""
    a = [[bm.verts.new(p) for p, _ in row] for row in rows]
    b = [[bm.verts.new([u - thick * v for u, v in zip(p, n)]) for p, n in row] for row in rows]
    h, w = len(rows), len(rows[0])
    for i in range(h - 1):
        for k in range(w - 1):
            bm.faces.new((a[i][k], a[i][k + 1], a[i + 1][k + 1], a[i + 1][k]))
            bm.faces.new((b[i][k], b[i + 1][k], b[i + 1][k + 1], b[i][k + 1]))
    edge = [(0, k) for k in range(w)] + [(i, w - 1) for i in range(1, h)] + [(h - 1, k) for k in range(w - 2, -1, -1)] + [(i, 0) for i in range(h - 2, 0, -1)]
    for (i, k), (j, q) in zip(edge, edge[1:] + edge[:1]):
        bm.faces.new((a[i][k], b[i][k], b[j][q], a[j][q]))


def towel(m, color, stripe, path, x0, x1, side, r=0.62, inner=1.1, outer=1.7, cols=5, label="Toalha"):
    """A toalha dobrada em cima do corrimão. `path`: a altura do meio do corrimão em cada x. As listras são tiras do mesmo pano, um tico para fora."""
    def grid(u0, u1, out):
        rows = []
        steps = [("in", inner), ("in", inner * 0.5)] + [("top", a) for a in (180, 135, 90, 45, 0)] + [("out", outer * 0.35), ("out", outer * 0.7), ("out", outer)]
        for kind, v in steps:
            row = []
            for k in range(cols):
                t = k / (cols - 1)
                x = x0 + (x1 - x0) * (u0 + (u1 - u0) * t)
                y = path(x)
                wave = 0.07 * math.sin(9 * x + (v if kind != "top" else 0)) * (v / 1.7 if kind != "top" else 0)
                if kind == "top":
                    a = math.radians(v)
                    p, n = (x, y + (r + out) * math.sin(a), side * (RAIL + (r + out) * math.cos(a))), (0, math.sin(a), side * math.cos(a))
                elif kind == "in":
                    p, n = (x, y - v, side * (RAIL - r - out + wave)), (0, 0, -side)
                else:
                    p, n = (x, y - v, side * (RAIL + r + out + wave + 0.05 * v)), (0, 0, side)
                row.append((p, n))
            rows.append(row)
        return rows if side > 0 else [row[::-1] for row in rows]
    m.add(label, color, shape_drape, None, "Fabric", rows=grid(0, 1, 0), thick=0.12)
    for u in (0.16, 0.72):
        m.add(label, stripe, shape_drape, None, "Fabric", rows=[row[::max(1, len(row) - 1)] for row in grid(u, u + 0.12, 0.03)], thick=0.05)



# --------------------------------------------------------------------------------------------------------------------------- as formas dos guardiões


def aim(p, n, up=(0, 1, 0)):
    """O quadro de uma peça assentada em `p`: o X dela aponta para `n` (para fora), o Y fica o mais perto possível de `up`."""
    x = lp.Vector(n).normalized()
    z = x.cross(lp.Vector(up)).normalized()
    y = z.cross(x)
    m = lp.Matrix((x, y, z)).transposed().to_4x4()
    m.translation = lp.Vector(p)
    return m


def seated(m, p, n, label=None, up=(0, 1, 0)):
    """Um pedaço desenhado no quadro do `aim`."""
    s = Sub(m, label=label)
    s.at = aim(p, n, up)
    return s


def eye(m, clay, p, way, r, iris, liner, lid, wide=1.15, tilt=0.0, look=0.55, white=None, slit=0.34, pupil=None, glint=True, out=0.0, segments=12, lid_mat=None, glow=True, half=False, big=0.7):
    """Um olho de cada lado: o contorno escuro, o olho aceso, a pupila em pé, o brilho e a pálpebra (escondida: só aparece na piscada).
    `p` e `way`: de onde sai o raio que acha a pele. `look`: quanto o olho olha para a frente em vez de seguir a cara. `tilt`: graus, o canto de fora
    mais alto. `white`: a cor do branco do olho, quando a íris não o enche inteiro. `big`: o tamanho dela, então. `glow`: a íris acende. `half`: a pálpebra de sono, sempre pela
    metade (a peça dela não pisca: vai junto com a pele)."""
    at = clay.hit(p, way)
    n = clay.normal(at[None])[0]
    n = (n[0] * (1 - look) + look, n[1] * (1 - look), n[2] * (1 - look))
    for side in SIDES:
        q = (at[0], at[1], at[2] * side)
        d = (n[0], n[1], n[2] * side)
        s = Sub(m)
        s.at = aim(q, d) @ lp.place((out, 0, 0), (tilt * side, 0, 0))

        def bowl(label, color, size, x=0.0, y=0.0, z=0.0, deep=0.42, wide=1.0, seg=segments, rings=3, **mat):
            """A meia bola virada para fora: a parte de trás nunca aparece."""
            s.dome(label, color, size, size * deep, pos=(x, y, z), rot=(0, 0, -90), scale=(1, 1, wide), segments=seg, rings=rings, **mat)
        light = NEON if glow else {}
        bowl("Olho", liner, r * 1.16, x=-0.06, deep=0.3, wide=wide * 0.98, rings=2)
        if white is not None:
            bowl("Olho", white, r, deep=0.46, wide=wide)
            bowl("Olho", iris, r * big, x=0.17 * r, z=-0.05 * side, deep=0.52, **light)
            tip, tall = (0.17 + 0.52 * big) * r, 0.74 * big
        else:
            bowl("Olho", iris, r, deep=0.46, wide=wide, **light)
            tip, tall = 0.46 * r, 0.78
        bowl("Pupila", pupil or liner, r * tall, x=tip + (0.05 - 0.4 * tall) * r, z=-0.04 * side, deep=0.4, wide=slit / 0.78, seg=10, rings=2)
        if glint:
            bowl("Pupila", c(255, 255, 255), r * (0.27 if half else 0.22), x=tip - 0.02 * r, y=r * (-0.08 if half else 0.36), z=r * 0.3, deep=0.6, seg=7, rings=2)
        if half:
            s.dome("Cabeca", lid, r * 1.18, r * 1.12, pos=(-0.06, r * 0.2, 0), rot=(0, 0, -6), scale=(0.56, 1, wide), segments=12, rings=3, **(lid_mat or {}))
        else:
            bowl("Palpebra", lid, r * 1.12, x=0.02, deep=0.62, wide=wide, seg=10, rings=2, **(lid_mat or {}))


def shade(m, clay, triangles, base, regions=(), inset=0.2, cell=0.34):
    """O vulto do corpo: a mesma argila com poucos triângulos e um dedo para dentro, escondida debaixo da pele de perto. De longe a pele some (Perto) e
    fica ele: as costas cheias, o quadril largo, o rabo e a cabeça com onde se apoiar. `base`: (cor, material); cada região: (cor, material, conta)."""
    inner = copy.copy(clay)
    inner.field = lambda q: clay.field(q) + inset
    paint(m, inner, triangles, ("Vulto", *base), [("Vulto", *row) for row in regions], cell=cell)


def head(m, y=7.62, k=1.2, x=-5.2, turn=0.0):
    """O pedaço da cabeça: desenhada com o queixo em (-5.3, 7.4) e posta em cima do arco do tamanho que precisar (`turn`: graus para o lado)."""
    s = Sub(m)
    s.at = lp.place((x, y, 0), (0, turn, 0), scale=k) @ lp.place((5.3, -7.4, 0))
    return s


def limbs(m, clay, triangles, color, material="", regions=(), cell=0.14, label="Braco"):
    """O braço desenhado no +Z e o reflexo dele. Cada região (cor, material, conta) é pintada na linha dela."""
    points, faces = clay.skin(triangles, cell, mirror=False)
    for paint_, mat, line in regions:
        points, inside, faces = split(clay, points, faces, line)
        for side in (False, True):
            lay(m, label, paint_, points, inside, mat, mirror=side)
    for side in (False, True):
        lay(m, label, color, points, faces, material, mirror=side)


def claw(m, color, p, length, r, way=(1, -0.55, 0), hook=0.35, label="Garra", segments=6, **mat):
    """Uma garra curva: sai de `p` na direção `way` e a ponta cai."""
    d = lp.Vector(way).normalized()
    a = lp.Vector(p)
    pts = [a, a + d * length * 0.4, a + d * length * 0.75 + lp.Vector((0, -hook * length * 0.3, 0)), a + d * length + lp.Vector((0, -hook * length * 0.75, 0))]
    m.tube(label, color, [tuple(q) for q in pts], [r, r * 0.86, r * 0.5, r * 0.08], segments=segments, cap_rings=1, **mat)


def shape_feather(bm, points, width, thick, stations, up):
    """Uma pena gorda: o corte é um losango, mais largo no meio, com o friso do cabo em cima e embaixo. `stations`: [(t, largura de 0 a 1), ...] no
    caminho de `points`; a largura 0 fecha a ponta."""
    pts = [lp.Vector(q) for q in points]
    rings = []
    for t, w in stations:
        f = min(t * (len(pts) - 1), len(pts) - 1.001)
        k = int(f)
        at, way = pts[k].lerp(pts[k + 1], f - k), (pts[k + 1] - pts[k]).normalized()
        side = way.cross(lp.Vector(up)).normalized()
        high = side.cross(way)
        if w <= 0:
            rings.append([bm.verts.new(at)] * 4)
        else:
            rings.append([bm.verts.new(at + v) for v in (side * width * w, high * thick * (0.4 + 0.6 * w), -side * width * w, -high * thick * (0.4 + 0.6 * w))])
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            corners = [a[i], a[j], b[j], b[i]]
            bm.faces.new([v for k, v in enumerate(corners) if v not in corners[:k]])


def feather(m, label, color, points, width, thick=0.16, up=(1, 0, 0), tip=None, cut=0.66, shape=((0.0, 0.45), (0.3, 0.86), (0.66, 1.0), (0.88, 0.7), (1.0, 0.0)), **mat):
    """A pena do começo ao fim de `points` (2 ou 3 pontos). `up`: para onde o lado chato olha. `tip`: a cor da ponta, que começa em `cut`. `shape`: a
    largura em cada altura (a da pena é gorda perto da ponta; a da labareda, perto do pé)."""
    path = curve(points, n=4) if len(points) > 2 else [points[0], points[1]]
    if tip is None:
        m.add(label, color, shape_feather, None, mat.get("material", ""), points=path, width=width, thick=thick, stations=shape, up=up)
        return
    def wide(t):
        for (a, u), (b, v) in zip(shape, shape[1:]):
            if a <= t <= b:
                return u + (v - u) * (t - a) / (b - a)
    m.add(label, color, shape_feather, None, "", points=path, width=width, thick=thick, stations=[q for q in shape if q[0] < cut] + [(cut, wide(cut))], up=up)
    m.add(label, tip, shape_feather, None, mat.get("material", ""), points=path, width=width * 1.03, thick=thick * 1.1, stations=[(cut, wide(cut))] + [q for q in shape if q[0] > cut], up=up)


def stroke(m, clay, label, color, points, r, segments=5, n=3, lift=0.0, **mat):
    """Um traço em cima da pele (a boca, a risca): o tubo fino que segue a curva."""
    pts = clay.onto([list(p) for p in curve(points, n=n)], 4)
    pts = pts + clay.normal(pts) * lift
    m.sweep(label, color, [tuple(p) for p in pts], r, segments=segments, **mat)


# ------------------------------------------------------------------------------------------------------------------------------------------- 2


def slope(line):
    """A altura e a inclinação de um corrimão desenhado por pontos (x, y), do pé de trás até o arco."""
    def high(x):
        for (xa, ya), (xb, yb) in zip(line, line[1:]):
            if xb <= x <= xa:
                return ya + (yb - ya) * (xa - x) / (xa - xb)
        return line[-1][1] if x < line[-1][0] else line[0][1]
    return high, lambda x: (1, (high(x + 0.15) - high(x - 0.15)) / 0.3, 0)


def academia():
    """A esteira nova de academia: branca, azul e cromada, com a barra de anilhas apoiada em cima do arco, os halteres dos lados, a toalha no
    corrimão e a garrafinha. Do lado da praça, a ventoinha do motor."""
    white, blue, navy, red, yellow = c(246, 248, 253), c(26, 112, 240), c(24, 32, 66), c(240, 54, 50), c(255, 202, 40)
    fan, bar = (-7.1, 3.35, 0), (-5.35, 9.3, 0)
    e = Guarda(2, movers={"Helice": (fan, (1, 0, 0)), "Barra": (bar, (1, 0, 0))}, hides=("PiscaA", "PiscaB"))
    m = e.m
    e.deck(navy, navy, white, CHROME)
    e.arch(white)
    e.arch(blue, depth=1.06, x=-5.12, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.5, high=TOP_OUT - 0.4, r=1.3, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso")
    e.hollow(navy)
    e.screen(navy, CHROME, **METAL)
    e.motor(white, navy)

    # a saia dos lados, com a faixa azul
    for s in SIDES:
        soft(m, "Saia", white, (9.4, 0.86, 1.3), (-0.3, 0.47, s * 3.4), 0.5, plane="XZ", bevel=0.2, segments=1, steps=2)
        rbox(m, "Faixa", blue, (7.0, 0.26, 0.12), (-0.7, 0.5, s * 4.05), bevel=0.05)

    # os corrimãos: o tubo branco gordo que sai da sapata, sobe e entra no arco; o punho azul e as argolas
    line = [(4.35, 0.7), (4.05, 1.55), (3.2, 2.5), (1.6, 3.3), (-0.6, 3.95), (-2.8, 4.62), (-5.0, 5.5)]
    high, way = slope(line)
    for s in SIDES:
        m.tube("Braco", white, curve([(x, y, s * RAIL) for x, y in line], n=2), 0.5, segments=10, cap_rings=1)
        soft(m, "Sapata", white, (2.0, 1.15, 1.5), (4.0, 0.56, s * RAIL), 0.55, plane="XZ", bevel=0.28, segments=2, steps=2)
        m.prism("Sapata", blue, lp.rounded_outline([(-1.05, -0.8), (1.05, -0.8), (1.05, 0.8), (-1.05, 0.8)], 0.58, 3), 0.28, pos=(4.0, 0.42, s * RAIL), plane="XZ")
        m.tube("Punho", blue, [(x, high(x), s * RAIL) for x in (-0.4, -1.2, -2.0, -2.8)], 0.6, segments=10, cap_rings=1)
        for x in (-1.15, -2.0):
            band(m, "Argola", navy, (x, high(x), s * RAIL), way(x), 0.6, 0.34, thick=0.1, segments=10, kind="step")
        for x in (-0.36, -2.86, 3.72):
            band(m, "Argola", CHROME, (x, high(x), s * RAIL), way(x), 0.5, 0.32, thick=0.19, segments=10, kind="step", **METAL)
        # a perna cromada que segura o corrimão no meio
        capsule_between(m, "Perna", CHROME, (-1.25, 0.8, s * RAIL), (-1.6, high(-1.6), s * RAIL), 0.24, segments=8, rings=1, **METAL)
        m.lathe("Perna", navy, [(0.56, 0.0), (0.5, 0.2), (0.3, 0.3)], pos=(-1.25, 0.86, s * RAIL), segments=10)

    # as saídas de ar e as luzinhas do painel, nos pilares
    for s in SIDES:
        disc(m, "Ar", navy, 0.46, (FRONT + 0.05, 7.0, s * 3.42), "X", segments=12)
        m.torus("Ar", CHROME, 0.47, 0.1, pos=(FRONT + 0.03, 7.0, s * 3.42), rot=(0, 0, -90), segments=12, tube_segments=4, **METAL)
        for k in (-0.2, 0.0, 0.2):
            m.box("Ar", blue, (0.08, 0.1, 0.8 - 1.1 * abs(k)), (FRONT + 0.09, 7.0 + k, s * 3.42))
        for k, label in enumerate(("PiscaA", "PiscaB", "PiscaA")):
            m.dome(label, c(90, 255, 160) if k != 1 else c(255, 206, 70), 0.14, 0.1, pos=(FRONT - 0.01, 6.1 - 0.42 * k, s * 3.42), rot=(0, 0, -90), segments=6, rings=2, **NEON)

    # o painel de mão, debaixo da tela: o botão vermelho com o cordão e as teclas
    soft(m, "Painel", white, (0.75, 0.75, 3.5), (-4.6, 3.95, 0), 0.24, rot=(0, 0, 24), plane="XY", bevel=0.16, segments=1, steps=2)
    s = Sub(m, (-4.6, 3.95, 0), (0, 0, 24))
    rbox(s, "Painel", navy, (0.1, 0.5, 3.0), (0.36, 0.02, 0), bevel=0.04)
    s.lathe("Tecla", red, [(0.26, 0.0), (0.26, 0.12), (0.15, 0.2), (0.0, 0.22)], pos=(0.4, 0.02, 0), rot=(0, 0, -90), segments=10)
    for k, color in ((-1.15, blue), (-0.7, white), (0.7, white), (1.15, yellow)):
        s.box("Tecla", color, (0.1, 0.26, 0.32), (0.43, 0.02, k))
    m.sweep("Cordao", red, curve([(-4.12, 3.95, 0.05), (-3.95, 3.2, 0.5), (-4.0, 2.4, 0.95), (-4.1, 2.9, 1.5), (-4.25, 3.6, 1.62)], n=2), 0.06, segments=4)

    # a toalha e a garrafinha
    towel(m, yellow, white, high, 0.55, 2.05, 1, r=0.56, cols=4)
    bx, bz = -3.2, -4.38
    for y in (4.45, 3.75):
        m.torus("Porta", CHROME, 0.5, 0.09, pos=(bx, y, bz), segments=10, tube_segments=4, **METAL)
    capsule_between(m, "Porta", CHROME, (bx, 4.45, bz + 0.5), (bx, 4.72, -RAIL - 0.3), 0.1, segments=6, rings=1, **METAL)
    m.lathe("Garrafa", c(64, 190, 255), [(0.0, 3.5), (0.4, 3.5), (0.45, 3.62), (0.45, 4.5), (0.37, 4.7), (0.45, 4.9), (0.45, 5.5), (0.28, 5.78)], pos=(bx, 0, bz), segments=10)
    m.add("Garrafa", white, shape_band, lp.place((bx, 5.18, bz)), profile=[(0.44, -0.27), (0.47, -0.25), (0.47, 0.25), (0.44, 0.27)], segments=10)
    m.lathe("Garrafa", red, [(0.36, 5.7), (0.36, 6.0), (0.2, 6.08), (0.17, 6.36), (0.0, 6.36)], pos=(bx, 0, bz), segments=8)

    # os halteres de cada lado, no berço
    for s in SIDES:
        soft(m, "Berco", navy, (4.3, 0.34, 1.6), (-1.5, 0.17, s * 4.68), 0.4, plane="XZ", bevel=0.12, segments=1, steps=2)
        for x, r, color in ((-2.55, 0.72, blue), (-0.65, 0.6, red)):
            m.cylinder("Haltere", CHROME, 0.9, 0.16, pos=(x, 0.3 + r, s * 4.68), axis="Z", segments=8, **METAL)
            for t in SIDES:
                q = Sub(m, (x, 0.3 + r, s * 4.68 + t * 0.52), (90 * t, 0, 0))
                q.lathe("Haltere", color, [(0.0, -0.26), (r * 0.8, -0.26), (r, -0.1), (r, 0.1), (r * 0.8, 0.26), (0.0, 0.26)], segments=10)
                disc(q, "Haltere", white, r * 0.5, (0, 0.275, 0), segments=8)

    # a barra de anilhas deitada nos ombros do arco, em dois berços gordos
    x, y, _ = bar
    for s in SIDES:
        cup = lp.rounded_outline([(-0.75, 0.0), (0.75, 0.0), (0.75, 1.5), (0.38, 1.5), (0.38, 0.86), (-0.38, 0.86), (-0.38, 1.5), (-0.75, 1.5)], [0.02, 0.02, 0.16, 0.16, 0.3, 0.3, 0.16, 0.16], 2)
        m.prism("Gancho", blue, cup, 0.6, pos=(x, TOP_OUT - 0.1, s * 1.9), plane="XY")
        m.box("Vulto", blue, (1.3, 1.0, 0.5), (x, TOP_OUT + 0.35, s * 1.9))  # de longe, o miolo do berço: a barra não fica no ar
    m.cylinder("Barra", CHROME, 7.2, 0.24, pos=bar, axis="Z", segments=9, **METAL)
    for s in SIDES:
        m.cylinder("Barra", CHROME, 0.34, 0.56, pos=(x, y, s * 3.74), axis="Z", segments=10, bevel=0.08, **METAL)
        wheel_plate(m, "Barra", blue, 2.1, 0.8, x, y, s * 4.34, rim=white, out=s, inside=True, hub=False, segments=20)
        wheel_plate(m, "Barra", red, 1.66, 0.62, x, y, s * 5.03, rim=white, out=s, hub=False, segments=18)
        wheel_plate(m, "Barra", yellow, 1.2, 0.5, x, y, s * 5.58, rim=white, out=s, segments=14)
        m.lathe("Barra", navy, [(0.46, -0.16), (0.46, 0.14), (0.3, 0.14)], pos=(x, y, s * 5.94), rot=(90 * s, 0, 0), segments=8)
        m.lathe("Barra", CHROME, [(0.3, 0.0), (0.3, 0.42), (0.22, 0.5), (0.0, 0.5)], pos=(x, y, s * 6.0), rot=(90 * s, 0, 0), segments=9, **METAL)

    # as costas, para a praça: a caixa azul do motor com a chapa preta, a ventoinha de cromo, as frestas e as rodinhas de carregar
    soft(m, "Vulto", blue, (1.2, 6.9, 6.6), (-6.35, 3.75, 0), 1.3, plane="ZY", bevel=0.36, segments=2, steps=4)
    soft(m, "Vulto", navy, (0.3, 6.0, 5.6), (-6.88, 3.75, 0), 0.95, plane="ZY", bevel=0.1, segments=1, steps=3)
    for k in range(3):
        m.box("Costas", CHROME, (0.12, 0.17, 3.7 - 0.5 * k), (-7.06, 6.2 - 0.34 * k, 0), **METAL)
    for s in SIDES:  # os raios brancos dos cantos de baixo
        for k in (0, 1):
            m.box("Costas", white if k == 0 else blue, (0.08, 2.2 - 0.9 * k, 0.34), (-7.05, 1.7 - 0.32 * k, s * (1.95 + 0.42 * k)), (42 * s, 0, 0))
    m.torus("Ventoinha", CHROME, 1.62, 0.24, pos=(-7.05, fan[1], 0), rot=(0, 0, 90), segments=18, tube_segments=5, **METAL)
    disc(m, "Ventoinha", blue, 1.55, (-7.06, fan[1], 0), "-X", segments=18)
    for k in range(5):
        a = math.radians(72 * k)
        m.capsule("Helice", white, 0.72, 0.17, pos=(-7.18, fan[1] + 0.8 * math.cos(a), 0.8 * math.sin(a)), rot=(72 * k, 0, 0), radius2=0.44, scale=(0.35, 1, 1), segments=6, rings=1)
    m.dome("Helice", red, 0.4, 0.3, pos=(-7.18, fan[1], 0), rot=(0, 0, 90), segments=10, rings=2)
    m.torus("Ventoinha", CHROME, 0.98, 0.06, pos=(-7.44, fan[1], 0), rot=(0, 0, 90), segments=16, tube_segments=3, **METAL)
    for a in (30, 90, 150):
        m.cylinder("Ventoinha", CHROME, 3.3, 0.06, pos=(-7.44, fan[1], 0), rot=(a, 0, 0), segments=4, **METAL)
    for s in SIDES:
        m.lathe("Rodinha", navy, [(0.44, -0.2), (0.54, -0.1), (0.54, 0.1), (0.44, 0.2), (0.0, 0.2)], pos=(-6.9, 0.54, s * 2.9), rot=(90 * s, 0, 0), segments=12)
        m.cylinder("Rodinha", CHROME, 0.46, 0.22, pos=(-6.9, 0.54, s * 2.9), axis="Z", segments=8, **METAL)
        m.dome("Parafuso", CHROME, 0.17, 0.1, pos=(-6.94, 6.85, s * 2.75), rot=(0, 0, 90), segments=6, rings=2, **METAL)
    return e.done()



# ------------------------------------------------------------------------------------------------------------------------------------------- 3


def caramelo():
    """O vira-lata caramelo: a língua de fora, as orelhas que dobram, as patas de meia branca nos corrimãos e o rabo abanando para a praça."""
    fur, deep, back, cream, nose = c(226, 148, 62), c(166, 92, 34), c(198, 120, 46), c(255, 238, 206), c(48, 32, 34)
    blue, navy, red, gold, tongue = c(22, 122, 176), c(18, 42, 74), c(234, 50, 44), c(255, 200, 50), c(255, 126, 150)
    ear, tail = (-5.4, 12.6, 2.3), (-9.0, 1.7, 0)
    e = Guarda(3, movers={"OrelhaE": (ear, (1, 0, 0)), "OrelhaD": ((ear[0], ear[1], -ear[2]), (1, 0, 0)), "Rabo": (tail, (1, 0, 0))}, hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE)
    m = e.m
    e.deck(navy, c(30, 34, 46), cream, blue, hub_mat={})
    e.arch(blue)
    e.arch(cream, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.62, high=TOP_OUT - 0.5, r=1.2, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso")
    e.hollow(navy)
    e.screen(navy, red)
    e.motor(blue, cream)
    for s in SIDES:
        soft(m, "Saia", blue, (8.6, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)
        for x in (-2.6, -0.4, 1.8):  # as patinhas carimbadas
            for dx, dy, r in ((0, -0.06, 0.2), (-0.22, 0.16, 0.09), (0, 0.24, 0.1), (0.22, 0.16, 0.09)):
                disc(m, "Patinha", cream, r, (x + dx, 0.46 + dy, s * 4.315), "Z" if s > 0 else "-Z", segments=7)

    # a cabeça
    top = head(m, y=8.0, k=1.2)
    h = Clay(0.45)
    h.ball((-5.4, 10.15, 0), (2.25, 2.05, 2.55))
    h.ball((-4.75, 9.25, 1.45), (1.45, 1.35, 1.35), pair=True)
    h.bone((-4.5, 9.65, 0), (-2.75, 9.15, 0), 1.2, 0.85, k=0.5)
    h.ball((-2.85, 8.8, 0.58), (1.0, 0.84, 0.84), k=0.28, pair=True)
    h.ball((-3.4, 7.92, 0), (1.25, 0.56, 0.95), k=0.18)
    h.ball((-3.35, 10.0, 1.2), (0.7, 0.78, 0.8), k=0.3, cut=True, pair=True)
    h.bone((-6.3, 9.8, 0), (-6.7, 7.0, 0), 1.6, 1.6, k=0.6, flat=(1, 1, 1.25))
    grin = [(-3.25, 8.78, -1.55), (-2.5, 8.36, -1.05), (-1.95, 8.12, -0.45), (-1.9, 8.1, 0), (-1.95, 8.12, 0.45), (-2.5, 8.36, 1.05), (-3.25, 8.78, 1.55)]
    wide = [0.1, 0.24, 0.32, 0.34, 0.32, 0.24, 0.1]
    h.line(grin, wide, k=0.08, cut=True)
    h.slice((-5.3, 7.3, 0), (-0.1, -1, 0), k=0.1)
    smile = Clay(0.1)
    smile.line(grin, [r + 0.07 for r in wide])
    mouth = smile.field
    paint(top, h, 920, ("Cabeca", fur, ""), [("Cabeca", nose, "", mouth), ("Cabeca", cream, "", egg((-2.3, 8.5, 0), (1.75, 1.35, 1.7)))], cell=0.16)
    eye(top, h, (1.0, 10.02, 1.2), (-1, 0, 0), 0.74, c(126, 66, 22), nose, fur, wide=0.98, tilt=-8, look=0.8, slit=0.66, white=c(255, 255, 255), out=0.06, glow=False, big=0.84, segments=10)
    spots(top, h, "Boca", cream, [((-3.3, 11.05, 1.1), 0.3, dict(angle=15))], wide=1.5, sides=7, dome=1.2)
    n = Clay(0.15)
    n.ball((-1.95, 9.5, 0), (0.5, 0.42, 0.66))
    n.ball((-1.85, 9.25, 0), (0.36, 0.3, 0.36))
    lay(top, "Cabeca", nose, *n.skin(70, 0.09))
    top.dome("Boca", c(255, 255, 255), 0.13, 0.06, pos=(-1.51, 9.7, 0.24), rot=(0, 0, -60), segments=6, rings=1)
    stroke(top, h, "Boca", nose, [(-1.9, 8.95, 0), (-1.95, 8.6, 0)], 0.07, n=2)
    # a língua, de lado
    t = Clay(0.1)
    t.line([(-3.0, 8.05, 0.3), (-2.05, 8.1, 0.4), (-1.68, 7.88, 0.46), (-1.62, 7.5, 0.48)], [0.36, 0.42, 0.42, 0.34], flat=(0.5, 0.6, 1.15))
    lay(top, "Boca", tongue, *t.skin(100, 0.09, mirror=False))
    spots(top, h, "Boca", nose, [((-2.1, 8.8, 1.1), 0.075), ((-2.3, 8.57, 1.3), 0.075), ((-2.5, 8.9, 1.35), 0.075)], out=0.03, sides=5, dome=1)

    # as orelhas: sobem e dobram para o lado
    for side, label in ((1, "OrelhaE"), (-1, "OrelhaD")):
        o = Clay(0.25)
        o.line([(-5.6, 11.3, 1.5), (-5.6, 12.25, 2.1), (-5.45, 12.35, 2.9), (-5.2, 11.6, 3.45), (-5.0, 10.6, 3.6)], [0.95, 0.9, 0.86, 0.84, 0.5], flat=(0.42, 1.0, 1.0))
        o.ball((-5.1, 12.1, 2.4), (0.4, 0.5, 0.5), k=0.2, cut=True)
        pts, tris = o.skin(180, 0.13, mirror=False)
        lay(top, label, deep, pts, tris, mirror=side < 0)

    # as patas da frente: os corrimãos, com a meia branca
    a = Clay(0.35)
    a.line([(-5.2, 6.4, 3.7), (-3.4, 5.25, 3.6), (-1.6, 3.9, 3.56), (0.4, 2.55, 3.6), (1.9, 1.7, 3.7)], [1.0, 0.98, 0.74, 0.78, 0.7])
    a.ball((-4.7, 6.2, 3.75), (1.6, 1.5, 1.15), rot=(0, 0, -32))
    a.bone((-1.5, 3.6, 3.7), (-2.4, 2.8, 4.1), 0.55, 0.14, k=0.35)
    a.ball((2.7, 0.98, 3.76), (1.4, 0.98, 1.2))
    toes = [(3.62 + (0.16 if k in (1, 2) else 0), 3.78 + z) for k, z in enumerate((-0.93, -0.31, 0.31, 0.93))]
    for x, z in toes:
        a.ball((x, 0.56, z), (0.74, 0.58, 0.4), k=0.08)
    a.slice((0, 0.03, 0), (0, -1, 0))
    limbs(m, a, 440, fur, regions=[(cream, "", lambda q: 0.35 - q[..., 0] - 0.35 * np.sin(4.2 * np.arctan2(q[..., 1] - 2.3, q[..., 2] - 3.6)) + 0.4 * (q[..., 1] - 2.2))])
    for s in SIDES:
        for x, z in toes:
            m.sphere("Garra", nose, 0.2, pos=(x + 0.62, 0.4, s * z), scale=(1.2, 0.8, 0.8), segments=6, rings=4)
    # a coleira vermelha, com as tachas e a medalha
    ring = Sub(m, (-6.55, 8.35, 0), (0, 0, -8))
    ring.torus("Coleira", red, 2.62, 0.42, segments=22, tube_segments=6, scale=(0.94, 1.0, 1.0))
    for deg in (180, 150, 210, 118, 242):
        q = math.radians(deg)
        ring.dome("Coleira", gold, 0.22, 0.16, pos=(3.03 * 0.94 * math.cos(q), 0.0, 3.03 * math.sin(q)), rot=(0, -deg, -90), segments=7, rings=2, **METAL)
    m.cylinder("Coleira", gold, 0.16, 0.42, pos=(-3.7, 7.72, 0), rot=(0, 0, -80), segments=12, bevel=0.05, **METAL)

    # o corpo sentado atrás do arco, com a mancha escura do lombo e a barriga clara
    b = Clay(0.5)
    b.ball((-6.9, 4.8, 0), (1.95, 3.6, 2.55))
    b.ball((-6.8, 7.3, 0), (1.85, 2.1, 2.7))
    b.ball((-7.0, 2.2, 0), (2.3, 2.3, 2.9))
    b.ball((-7.8, 6.2, 1.35), (1.05, 1.6, 1.1), rot=(14, 0, 0), k=0.28, pair=True)
    b.ball((-7.15, 1.85, 2.45), (1.95, 2.0, 1.5), k=0.2, pair=True)
    b.bone((-8.0, 0.48, 2.6), (-6.2, 0.48, 3.7), 0.5, 0.6, k=0.14, pair=True)
    b.line([(-8.85, 8.0, 0), (-9.1, 6.0, 0), (-9.1, 4.2, 0)], [0.28, 0.4, 0.3], k=0.35, cut=True)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 0.03, 0), (0, -1, 0), k=0.02)
    saddle = either(egg((-9.0, 6.1, 0), (2.2, 2.3, 1.9)), egg((-9.0, 3.9, 0), (2.0, 2.0, 1.1)))
    socks = egg((-6.4, 0.3, 3.75), (1.3, 0.62, 0.95), pair=True)
    paint(m, b, 540, ("Corpo", fur, ""), [("Corpo", cream, "", socks), ("Corpo", back, "", saddle)], cell=0.2)
    shade(m, b, 120, (fur, ""), [(cream, "", socks)], inset=0.3)
    # o rabo em gancho, de ponta branca
    pts, rad = curve([(-8.4, 1.6, 0), (-9.7, 2.2, 0), (-10.7, 3.5, 0), (-10.8, 5.0, 0), (-9.9, 5.9, 0), (-9.1, 5.4, 0)], [0.55, 0.66, 0.72, 0.68, 0.52, 0.2], n=2)
    m.tube("Rabo", fur, pts[:-3], rad[:-3], segments=9, cap_rings=0)
    m.tube("Rabo", cream, pts[-5:], [r + 0.12 for r in rad[-5:]], segments=9, cap_rings=1)
    return e.done()



# ------------------------------------------------------------------------------------------------------------------------------------------- 4


def shape_staves(bm, profile, segments, odd, wide=(1, 1)):
    """As aduelas do ofurô: o perfil [(raio, y), ...] girado no eixo Y, só os pedaços pares ou os ímpares (cada tom de madeira é uma peça)."""
    def at(r, y, k):
        a = 2 * math.pi * k / segments
        return bm.verts.new((r * math.cos(a) * wide[0], y, -r * math.sin(a) * wide[1]))
    for k in range(odd, segments, 2):
        a, b = [at(r, y, k) for r, y in profile], [at(r, y, k + 1) for r, y in profile]
        for i in range(len(profile) - 1):
            bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))


def shape_hoop(bm, profile, segments, wide=(1, 1)):
    """O aro de um barril oval."""
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / segments) * wide[0], y, -r * math.sin(2 * math.pi * k / segments) * wide[1])) for k in range(segments)] for r, y in profile]
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))


def capivara():
    """A capivara zen: o arco é de madeira de ofurô, com os aros; ela toma banho na tina do lado da praça, de toalhinha dobrada e laranja na cabeça,
    e deixa os dois braços nos corrimãos."""
    fur, dark, pale, black = c(170, 114, 66), c(104, 66, 42), c(206, 156, 104), c(44, 30, 28)
    wood, wood2, line, brass = c(236, 184, 116), c(214, 156, 90), c(150, 98, 52), c(226, 172, 62)
    orange, leaf, white, blue, water, duck = c(255, 146, 24), c(74, 168, 60), c(255, 255, 255), c(60, 150, 235), c(84, 206, 222), c(255, 214, 44)
    fruit, boat = (-5.55, 13.0, 0), (-10.1, 3.05, 1.5)
    e = Guarda(4, movers={"Laranja": (fruit, (1, 0, 0)), "Orelha": ((-6.4, 11.9, 0), (0, 0, 1)), "Patinho": (boat, (0, 1, 0))}, keep=("Tina", "Agua"), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3420)
    m = e.m
    e.deck(line, black, wood, wood2, hub_mat={})
    e.arch(wood, r=1.5)
    e.hollow(black)
    e.screen(c(28, 26, 34), brass, **METAL)
    e.motor(wood2, line)
    # as tábuas do arco: as emendas na frente e atrás, e os aros de latão
    for x, y0, y1, zs in ((FRONT + 0.0, 0.3, 7.9, (3.15, 3.65)), (BACK, 0.3, 7.9, (3.15, 3.65))):
        for s in SIDES:
            for z in zs:
                m.box("Emenda", line, (0.06, y1 - y0 - (0.5 if z > 3.4 else 0), 0.07), (x, (y0 + y1) / 2 - (0.25 if z > 3.4 else 0), s * z))
    for z in (-1.8, -0.6, 0.6, 1.8):
        m.box("Emenda", line, (0.06, 0.82, 0.07), (FRONT, 7.72, z))
    for s in SIDES:
        for y in (1.5, 4.6):
            soft(m, "Aro", brass, (1.64, 0.34, 1.64), ((BACK + FRONT) / 2, y, s * 3.4), 0.34, plane="XZ", bevel=0.06, segments=1, steps=2, **METAL)
        soft(m, "Saia", wood2, (8.6, 0.8, 1.6), (-0.9, 0.42, s * 3.5), 0.4, plane="XZ", bevel=0.16, segments=1, steps=2)
        for y in (0.3, 0.55):
            m.box("Emenda", line, (7.4, 0.06, 0.06), (-0.9, y, s * 4.3))

    # a cabeça: um bloco comprido e calmo
    top = head(m, y=7.75, k=1.13)
    h = Clay(0.5)
    h.ball((-5.6, 10.3, 0), (2.2, 1.95, 2.4))
    h.brick((-3.9, 9.35, 0), (3.7, 2.7, 3.1), r=1.1)
    h.ball((-2.75, 9.85, 0), (1.0, 1.0, 1.4), k=0.4)
    h.ball((-4.9, 8.85, 1.45), (1.5, 1.25, 1.15), pair=True)
    h.ball((-3.3, 7.95, 0), (1.35, 0.6, 1.1), k=0.25)
    h.ball((-4.7, 11.0, 1.45), (0.8, 0.62, 0.75), k=0.35, pair=True)
    h.bone((-6.6, 9.8, 0), (-7.0, 6.6, 0), 1.75, 1.75, k=0.6, flat=(1, 1, 1.3))
    h.ball((-5.6, 12.2, 0), (0.8, 0.36, 0.7), k=0.15)  # dentro da toalhinha: de longe é nele que a laranja senta
    h.slice((-5.3, 7.2, 0), (0.0, -1, 0), k=0.1)
    snout = either(egg((-1.7, 9.9, 0), (0.95, 0.85, 1.35)), egg((-1.75, 9.0, 0), (0.75, 0.75, 0.55)))
    paint(top, h, 750, ("Cabeca", fur, ""), [("Cabeca", dark, "", snout), ("Cabeca", pale, "", egg((-2.2, 7.9, 0), (2.0, 0.92, 1.9)))], cell=0.17)
    eye(top, h, (1.0, 10.95, 1.62), (-1, 0, 0), 0.66, dark, black, fur, wide=1.12, look=0.62, slit=0.62, out=0.1, glow=False, half=True)
    spots(top, h, "Boca", black, [((-1.9, 10.05, 0.58), 0.27, dict(angle=60))], wide=1.4, out=0.03, sides=7, dome=1)
    stroke(top, h, "Boca", black, [(-1.9, 9.3, 0), (-1.95, 8.72, 0)], 0.07, n=2)
    for s in SIDES:
        stroke(top, h, "Boca", black, [(-1.95, 8.7, 0), (-2.0, 8.5, 0.55 * s), (-2.4, 8.62, 1.15 * s), (-2.9, 8.9, 1.5 * s)], 0.08, n=2)
    rbox(top, "Dente", white, (0.2, 0.42, 0.52), (-2.0, 8.36, 0), bevel=0.06)
    # as orelhinhas
    o = Clay(0.1)
    o.ball((-6.4, 12.0, 1.75), (0.42, 0.68, 0.6), rot=(24, 0, 0))
    dish = egg((-6.02, 12.08, 1.8), (0.34, 0.46, 0.4), rot=(24, 0, 0))
    o.ball((-6.02, 12.08, 1.8), (0.34, 0.46, 0.4), rot=(24, 0, 0), cut=True)
    pts, tris = o.skin(84, 0.09, mirror=False)
    pts, inner, outer = split(o, pts, tris, lambda q: dish(q) - 0.04)
    for side in (False, True):
        lay(top, "Orelha", dark, pts, inner, mirror=side)
        lay(top, "Orelha", fur, pts, outer, mirror=side)
    # a toalhinha dobrada e a laranja
    soft(top, "Toalha", white, (2.2, 0.3, 1.9), (-5.55, 12.28, 0), 0.3, plane="XZ", bevel=0.12, segments=1, steps=2)
    soft(top, "Toalha", white, (2.0, 0.3, 1.8), (-5.6, 12.56, 0), 0.3, plane="XZ", bevel=0.12, segments=1, steps=2)
    for z in (-0.55, 0.55):
        top.box("Toalha", blue, (2.02, 0.03, 0.2), (-5.6, 12.725, z))
    top.box("Vulto", white, (1.6, 0.6, 1.3), (-5.58, 12.4, 0))  # de longe, o miolo da toalhinha: a laranja senta nele
    top.sphere("Laranja", orange, 0.92, pos=(-5.6, 13.5, 0), scale=(1, 0.93, 1), segments=12, rings=7)
    top.cylinder("Laranja", leaf, 0.22, 0.09, pos=(-5.6, 14.42, 0), segments=6)
    for turn in (20, 150):
        top.sphere("Laranja", leaf, 0.42, pos=(-5.6 + 0.4 * math.cos(math.radians(turn)), 14.46, -0.4 * math.sin(math.radians(turn))), rot=(0, turn, 14), scale=(1.1, 0.16, 0.55), segments=8, rings=4)

    # os braços: os corrimãos, com a mão de dedos curtos
    a = Clay(0.45)
    a.line([(-5.2, 6.3, 3.7), (-3.4, 5.2, 3.6), (-1.6, 3.9, 3.56), (0.4, 2.55, 3.6), (1.9, 1.7, 3.68)], [1.1, 1.12, 0.98, 0.96, 0.84])
    a.ball((-4.6, 6.1, 3.75), (1.7, 1.6, 1.25), rot=(0, 0, -32))
    a.ball((2.6, 0.98, 3.72), (1.45, 0.98, 1.24))
    toes = [(3.6 + (0.2 if k in (1, 2) else 0), 3.74 + z) for k, z in enumerate((-0.93, -0.31, 0.31, 0.93))]
    for x, z in toes:
        a.bone((x - 0.5, 0.6, z * 0.96 + 0.15), (x + 0.45, 0.36, z), 0.42, 0.3, k=0.09)
    a.slice((0, 0.03, 0), (0, -1, 0))
    limbs(m, a, 370, fur, regions=[(dark, "", lambda q: 1.9 - q[..., 0] + 0.2 * np.sin(5 * q[..., 2]))])
    for s in SIDES:
        for x, z in toes:
            m.sphere("Garra", black, 0.19, pos=(x + 0.72, 0.36, s * z), scale=(1.2, 0.7, 0.85), segments=6, rings=4)
    # a toalha enrolada no pescoço
    ring = Sub(m, (-6.75, 8.0, 0), (0, 0, -7))
    ring.torus("Toalha", white, 2.5, 0.6, segments=20, tube_segments=7, scale=(0.94, 0.9, 1.0))
    ring.torus("Toalha", blue, 2.98, 0.17, segments=20, tube_segments=4, scale=(0.95, 1.0, 1.0))

    # a tina, com as aduelas em dois tons, os aros e a água
    tub = Sub(m, (-8.3, 0, 0))
    wide = (0.8, 1.0)
    wall = [(3.1, 0.0), (3.42, 3.3), (3.3, 3.46), (3.06, 3.4), (2.95, 2.8)]
    for odd, color in enumerate((wood, wood2)):
        tub.add("Tina", color, shape_staves, None, profile=wall, segments=20, odd=odd, wide=wide)
    for y, r in ((0.72, 3.18), (2.4, 3.34)):
        tub.add("Aro", brass, shape_hoop, None, "Metal", profile=[(r - 0.02, y - 0.2), (r + 0.12, y - 0.13), (r + 0.12, y + 0.13), (r - 0.02, y + 0.2)], segments=20, wide=wide)
    tub.lathe("Agua", water, [(3.05, 3.0), (0.0, 3.04)], segments=16, scale=(wide[0], 1, wide[1]))
    tub.add("Espuma", white, shape_hoop, lp.place((0.15, 3.05, 0)), profile=[(2.35, 0.0), (2.6, 0.1), (2.82, 0.0)], segments=16, wide=(0.9, 1.0))
    # a toalhinha pendurada na beirada, para a praça
    def cloth(a0, a1, out, cols):
        rows = []
        for r, y in ((2.86, 2.95), (2.98, 3.45), (3.24, 3.64), (3.54, 3.42), (3.58, 2.7), (3.56, 2.0), (3.54, 1.35)):
            row = []
            for k in range(cols):
                a = math.radians(a0 + (a1 - a0) * k / (cols - 1))
                far = r + out + (0.05 * math.sin(5 * k + y) if y < 3 else 0)
                n = (math.cos(a), 0.0, -math.sin(a)) if abs(y - 3.62) > 0.1 else (0.0, 1.0, 0.0)
                row.append(((far * math.cos(a) * wide[0], y + (out if n[1] else 0), -far * math.sin(a) * wide[1]), n if r > 3.1 else (-n[0], n[1], -n[2])))
            rows.append(row)
        return rows
    tub.add("Toalha", white, shape_drape, None, rows=cloth(196, 226, 0, 5), thick=0.1)
    for a in (200, 217):
        tub.add("Toalha", blue, shape_drape, None, rows=cloth(a, a + 5, 0.03, 2)[2:], thick=0.05)
    for x, z, r in ((-1.6, -1.7, 0.42), (-2.05, -1.0, 0.3), (-1.2, -2.3, 0.3), (-1.0, 2.5, 0.36)):
        tub.dome("Espuma", white, r, r * 0.8, pos=(x, 2.96, z), segments=8, rings=2)
    # o patinho de borracha
    q = Sub(m, boat, (0, 150, 0))
    q.sphere("Patinho", duck, 0.52, pos=(0, 0.2, 0), scale=(1.15, 0.8, 0.95), segments=8, rings=5)
    q.sphere("Patinho", duck, 0.33, pos=(0.32, 0.82, 0), segments=7, rings=5)
    q.sphere("Patinho", orange, 0.17, pos=(0.66, 0.78, 0), scale=(1.2, 0.5, 1.1), segments=6, rings=4)
    # as costas dentro da água
    b = Clay(0.6)
    b.ball((-7.9, 5.0, 0), (1.95, 3.3, 2.6))
    b.ball((-7.1, 7.4, 0), (2.0, 2.0, 2.75))
    b.ball((-8.5, 6.2, 1.25), (1.1, 1.5, 1.1), k=0.35, pair=True)
    b.line([(-9.5, 7.6, 0), (-9.95, 5.8, 0), (-9.95, 3.6, 0)], [0.25, 0.38, 0.32], k=0.35, cut=True)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 2.8, 0), (0, -1, 0), k=0.02)
    paint(m, b, 360, ("Corpo", fur, ""), cell=0.21)
    shade(m, b, 90, (fur, ""))
    return e.done()



# ------------------------------------------------------------------------------------------------------------------------------------------- 5


def tucano():
    """O tucano neon: a noite, com o bicão aceso virado de lado para aparecer inteiro, as pernas azuis nos corrimãos e os canos finos de luz rosa e
    ciano no arco, no bico e nas asas dobradas."""
    night, deep, violet = c(46, 42, 92), c(20, 18, 42), c(98, 60, 196)
    pink, cyan = c(255, 64, 190), c(64, 232, 255)
    orange, yellow, white, blue = c(255, 128, 24), c(255, 212, 54), c(255, 255, 255), c(38, 128, 255)
    jaw, tail = (-4.2, 10.27, -0.67), (-8.2, 2.6, 0)  # a dobradiça do bico vira junto com a cabeça
    e = Guarda(5, movers={"Bico": (jaw, (round(math.sin(math.radians(34)), 6), 0, round(math.cos(math.radians(34)), 6))), "Rabo": (tail, (0, 0, 1))}, keep=("Bicao", "Cano"), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3420)
    m = e.m
    e.deck(night, deep, violet, violet, hub_mat={})
    e.arch(violet)
    e.hollow(deep)
    e.screen(deep, night)
    e.motor(violet, cyan, vent_mat=NEON)

    def light(points, color, r=0.1, n=3, label="Neon"):
        m.sweep(label, color, curve(points, n=n) if n else points, r, segments=5, **NEON)
    # os canos de luz: o rosa contorna o arco por fora, o ciano por dentro; nas costas, a mesma coisa
    for x, zs, tops in ((FRONT + 0.03, (3.72, 3.05), (7.86, 7.44)), (BACK - 0.03, (3.72, 3.05), (7.86, 7.44))):
        for z, top, color in zip(zs, tops, (pink, cyan)):
            k = 0.5 if color == cyan else 0.62
            arc = [(x, top - k + k * math.sin(a), z - k + k * math.cos(a)) for a in (0, math.pi / 4, math.pi / 2)]
            line = [(x, 0.9, z)] + arc
            light(line + [(px, py, -pz) for px, py, pz in line[::-1]], color, n=0, label="Cano")
    for s in SIDES:
        soft(m, "Saia", night, (8.6, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)
        light([(-4.4, 0.62, s * 4.33), (2.6, 0.62, s * 4.33)], pink, n=0)
        light([(-4.4, 0.34, s * 4.33), (2.6, 0.34, s * 4.33)], cyan, n=0)

    # a cabeça, virada de lado para o bico aparecer
    top = head(m, y=7.75, k=1.2, turn=34)
    h = Clay(0.45)
    h.ball((-5.5, 10.2, 0), (2.15, 2.1, 2.1))
    h.ball((-4.7, 9.0, 0), (1.55, 1.7, 1.8))
    h.bone((-5.9, 9.8, 0), (-6.4, 7.0, 0), 1.9, 1.95, k=0.6, flat=(1, 1, 1.2))
    h.slice((-5.3, 7.2, 0), (0, -1, 0), k=0.1)
    patch = egg((-4.0, 10.66, 1.55), (0.95, 0.86, 0.72), pair=True)
    bib = egg((-3.6, 8.2, 0), (2.1, 1.7, 2.1))
    paint(top, h, 540, ("Cabeca", night, ""), [("Cabeca", blue, "", patch), ("Cabeca", white, "", bib)], cell=0.17)
    eye(top, h, (1.0, 10.62, 1.62), (-1, 0, 0), 0.52, cyan, deep, blue, wide=1.0, look=0.35, slit=0.6, out=0.05)
    # o bico: a parte de cima com a faixa amarela e a ponta preta
    lip = (-1.5, 9.32, 0)
    u = Clay(0.2)
    u.line([(-4.5, 10.05, 0), (-2.7, 10.5, 0), (-0.7, 10.4, 0), (1.1, 9.75, 0), (2.15, 8.6, 0)], [1.5, 1.42, 1.24, 0.9, 0.3], flat=(1, 1, 0.76))
    u.slice(lip, (-0.2, -1, 0), k=0.08)
    ridge = Clay(0.2)
    ridge.line([(-4.7, 11.7, 0), (-2.7, 12.05, 0), (-0.6, 11.7, 0), (1.3, 10.65, 0)], [1.0, 0.98, 0.86, 0.6])
    paint(top, u, 340, ("Bicao", orange, ""), [("Bicao", deep, "", lambda q: 0.75 - q[..., 0] + 0.3 * np.cos(2.4 * (q[..., 1] - 9.6))), ("Bicao", deep, "", lambda q: q[..., 0] + 3.42 - 0.12 * q[..., 1] + 1.2), ("Bicao", yellow, "", ridge.field)], cell=0.15)
    v = Clay(0.15)
    v.line([(-4.4, 9.25, 0), (-2.6, 9.2, 0), (-0.6, 8.9, 0), (1.35, 8.5, 0)], [1.05, 0.92, 0.7, 0.28], flat=(1, 1, 0.76))
    v.slice((lip[0], lip[1] - 0.05, 0), (0.2, 1, 0), k=0.06)
    pts, tris = v.skin(150, 0.13)
    lay(top, "Bico", orange, pts, tris)
    for s in SIDES:  # os riscos de luz do bico
        stroke(top, u, "Neon", pink, [(-3.1, 9.95, 1.1 * s), (-1.4, 9.62, 1.0 * s), (0.4, 9.24, 0.7 * s), (1.5, 8.9, 0.4 * s)], 0.07, n=2, **NEON)
        stroke(top, u, "Neon", cyan, [(-3.05, 11.05, 1.0 * s), (-1.4, 11.0, 0.95 * s), (0.3, 10.5, 0.7 * s), (1.3, 9.95, 0.45 * s)], 0.07, n=2, **NEON)
    # o topete
    for k, (dx, dz, tall) in enumerate(((0.0, 0.0, 1.5), (0.35, 0.42, 1.1), (0.35, -0.42, 1.1))):
        feather(top, "Topete", night, [(-5.9 + dx, 12.0, dz), (-6.3 + dx, 12.0 + tall * 0.6, dz * 1.6), (-7.1 + dx, 12.0 + tall, dz * 2.2)], 0.36, 0.2, up=(1, 0.3, 0), tip=pink if k == 0 else cyan, cut=0.62, **NEON)

    # as pernas: a coxa de pena, a canela azul e os dedos que agarram a ponta
    a = Clay(0.35)
    a.line([(-5.2, 6.3, 3.7), (-3.5, 5.3, 3.62), (-2.0, 4.2, 3.58)], [1.15, 1.2, 0.78])
    a.ball((-4.6, 6.1, 3.75), (1.7, 1.6, 1.25), rot=(0, 0, -32))
    a.line([(-2.2, 4.3, 3.58), (0.4, 2.55, 3.6), (2.1, 1.4, 3.7)], [0.62, 0.56, 0.62], k=0.12)
    a.ball((2.5, 0.95, 3.75), (1.05, 0.82, 0.95))
    toes = (((4.6, 0.46, 2.98), 0.0), ((5.0, 0.46, 3.85), 0.1), ((4.5, 0.46, 4.68), 0.0))
    for (x, y, z), _ in toes:
        a.bone((2.6, 0.85, 3.75), (x - 0.35, y, z), 0.56, 0.4, k=0.12)
    a.bone((2.2, 0.7, 3.8), (0.9, 0.42, 4.35), 0.46, 0.34, k=0.12)
    a.slice((0, 0.03, 0), (0, -1, 0))
    # o colar de luz, na emenda do pescoço
    ring = Sub(m, (-6.6, 7.72, 0), (0, 0, -3))
    ring.torus("Colar", deep, 2.42, 0.34, segments=20, tube_segments=6, scale=(0.95, 1.0, 1.0))
    ring.torus("Neon", pink, 2.72, 0.12, segments=20, tube_segments=4, scale=(0.95, 1.0, 1.0), **NEON)
    limbs(m, a, 390, blue, regions=[(night, "", lambda q: q[..., 0] + 1.75 + 0.25 * np.sin(4 * np.arctan2(q[..., 1] - 4.1, q[..., 2] - 3.58)))])
    for s in SIDES:
        for (x, y, z), _ in toes:
            claw(m, deep, (x - 0.2, y + 0.12, s * z), 0.95, 0.26, way=(1, -0.12, (z - 3.75) * 0.25 * s), hook=0.7)
        for k, (x, y) in enumerate(((-1.45, 3.79), (-0.2, 2.96), (1.05, 2.12))):
            band(m, "Neon", (pink, cyan, pink)[k], (x, y, s * 3.6), (1, -0.67, 0), 0.6, 0.26, thick=0.16, segments=10, **NEON)

    # o corpo, com as asas dobradas; o uropígio branco e as penas do rabo
    b = Clay(0.45)
    b.ball((-6.9, 4.9, 0), (1.9, 3.7, 2.4))
    b.ball((-6.8, 7.3, 0), (1.9, 2.0, 2.5))
    b.ball((-7.0, 1.7, 0), (1.9, 1.8, 2.2))
    b.ball((-7.8, 5.0, 1.75), (1.35, 3.6, 1.35), rot=(-7, 0, 0), k=0.14, pair=True)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 0.03, 0), (0, -1, 0), k=0.02)
    wings, rump = egg((-7.8, 5.0, 1.75), (1.5, 3.72, 1.45), rot=(-7, 0, 0), pair=True), egg((-8.6, 2.6, 0), (1.2, 1.15, 1.6))
    paint(m, b, 450, ("Corpo", night, ""), [("Corpo", violet, "", wings), ("Corpo", white, "", rump)], cell=0.2)
    for s in SIDES:
        for k, (color, line) in enumerate((
                (cyan, [(-8.4, 7.4, 1.2), (-9.2, 6.0, 2.3), (-9.2, 4.6, 2.9), (-8.6, 3.0, 2.7)]),
                (pink, [(-8.8, 6.6, 1.0), (-9.2, 5.0, 1.9), (-9.1, 3.6, 2.3), (-8.4, 2.2, 2.1)]),
                (cyan, [(-9.0, 5.6, 0.85), (-9.2, 4.2, 1.5), (-8.9, 2.9, 1.75), (-8.4, 1.7, 1.55)]))):
            stroke(m, b, "Neon", color, [(x, y, z * s) for x, y, z in line], 0.1, n=2, **NEON)
    shade(m, b, 100, (night, ""), [(violet, "", wings), (white, "", rump)], inset=0.3)
    for dz, reach, low in ((0.0, -11.2, 0.75), (0.62, -10.7, 0.62), (-0.62, -10.7, 0.62)):
        feather(m, "Rabo", night, [(-8.1, 2.5, dz * 0.7), (-9.5, 1.5, dz * 1.2), (reach, low, dz * 2.3)], 0.62, 0.2, up=(0.5, 1, 0), tip=cyan if dz == 0 else pink, cut=0.72, **NEON)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 1


def velha():
    """A esteira velha: tinta desbotada, ferrugem, fita prateada, espuma rasgada, remendo na lona e um calço de madeira num pé. Em cima do painel mora
    um pombo gordo de touca, que dorme no ninho; do lado da praça, a tampa que caiu deixa ver a engrenagem."""
    mint, rust, silver, straw = c(150, 190, 170), c(178, 92, 46), c(176, 184, 198), c(238, 192, 96)
    wood, dark, old = c(196, 138, 78), c(40, 38, 48), c(232, 220, 188)
    grey, slate, neck, pinkish = c(146, 160, 190), c(84, 94, 126), c(62, 158, 134), c(255, 150, 120)
    red, blue, white = c(232, 64, 56), c(74, 124, 210), c(255, 255, 255)
    gear, cap = (-7.0, 3.4, 0.75), (-4.3, 12.9, 0)
    e = Guarda(1, movers={"Pombo": ((-5.3, 8.6, 0), (0, 1, 0)), "Engrenagem": (gear, (1, 0, 0)), "Touca": (cap, (1, 0, 0))}, sharp=lp.ORGANIC_ANGLE)
    m = e.m
    e.deck(rust, dark, old, rust, hub_mat={})
    e.arch(mint)
    e.hollow(dark)
    e.screen(dark, old)
    e.motor(mint, dark)

    def blot(label, color, pos, r, plane, seed=0, sides=9, deep=0.05, squash=1.0):
        """A mancha de ferrugem: um contorno torto, rente à chapa."""
        line = [(r * (1 + 0.24 * math.sin(2.3 * k + seed) + 0.14 * math.sin(4.1 * k + 2 * seed)) * math.cos(2 * math.pi * k / sides),
                 r * squash * (1 + 0.24 * math.sin(2.3 * k + seed) + 0.14 * math.sin(4.1 * k + 2 * seed)) * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
        m.prism(label, color, line, deep, pos=pos, plane=plane)

    def creep(u0, u1, low, high, seed, n=9):
        """A ferrugem que sobe do chão: reta embaixo, mordida em cima."""
        return [(u0, low), (u1, low)] + [(u1 + (u0 - u1) * k / n, low + (high - low) * (0.62 + 0.38 * math.sin(2.6 * k + seed) * (0.6 + 0.4 * math.sin(5.3 * k + seed)))) for k in range(n + 1)]

    def tape(pos, size, angle):
        """Um pedaço de fita prateada colado de frente, com a ponta mordida."""
        w, h, a = size[0] / 2, size[1] / 2, math.radians(angle)
        line = [(-w, -h), (w, -h), (w + 0.1, -h * 0.4), (w - 0.08, 0.1 * h), (w + 0.06, 0.6 * h), (w, h), (-w, h), (-w - 0.1, h * 0.3), (-w + 0.08, -h * 0.3)]
        m.prism("Fita", silver, [(u * math.cos(a) - t * math.sin(a), u * math.sin(a) + t * math.cos(a)) for u, t in line], 0.06, pos=pos, plane="ZY", **METAL)
    front, rear = FRONT + 0.02, BACK - 0.02
    # a ferrugem do arco e as chapas rebitadas
    for x in (front, rear):
        for y, z, r, seed in ((4.35, -3.45, 0.32, 3), (5.0, -3.6, 0.17, 1), (7.62, 2.75, 0.24, 4.4), (5.6, 3.5, 0.3, 5), (6.1, 3.3, 0.14, 2)):
            blot("Ferrugem", rust, (x, y, z), r, "ZY", seed)
    for s in SIDES:  # e a que sobe pelo pé dos pilares
        line = [(s * u, t) for u, t in creep(2.62, 4.18, 0.02, 1.75 + 0.15 * s, 2.1 + 0.8 * s)]
        m.prism("Ferrugem", rust, line if s > 0 else line[::-1], FRONT - BACK + 0.05, pos=((BACK + FRONT) / 2, 0, 0), plane="ZY", bevel=0.03)
    for x, side in ((front, 1), (rear, -1)):
        soft(m, "Chapa", old, (0.12, 1.5, 1.2), (x, 3.4, 3.42 * side), 0.2, rot=(4, 0, 0), plane="ZY", bevel=0.04, segments=1, steps=2)
        for dy in (-0.58, 0.58):
            for dz in (-0.42, 0.42):
                bolt(m, (x + 0.05 * side, 3.4 + dy, 3.42 * side + dz), "X" if side > 0 else "-X", r=0.11, color=rust, material="")
    # a fita em cruz no canto do arco e na moldura da tela
    for a in (38, -42):
        tape((front + 0.02 + 0.0004 * a, 6.9, -3.3), (1.5, 0.4), a)
    tape((-4.74, 6.9, 2.3), (1.3, 0.4), -42)
    tape((-4.74, 4.7, -2.3), (1.2, 0.4), -36)

    # a saia amassada, com a ferrugem subindo
    for s in SIDES:
        soft(m, "Saia", mint, (9.0, 0.86, 1.3), (-0.4, 0.47, s * 3.4), 0.5, plane="XZ", bevel=0.2, segments=1, steps=2)
        m.prism("Ferrugem", rust, creep(-4.4, 3.3, 0.05, 0.62, 2 + s, n=15), 0.05, pos=(0, 0, s * 4.05), plane="XY")
    # os corrimãos: o cano descascado, a espuma rasgada e a fita enrolada
    line = [(4.35, 0.7), (4.05, 1.55), (3.2, 2.5), (1.6, 3.3), (-0.6, 3.95), (-2.8, 4.62), (-5.0, 5.5)]
    high, way = slope(line)
    for s in SIDES:
        pts = curve([(x, y, s * RAIL) for x, y in line], n=2)
        m.tube("Braco", mint, pts[4:], 0.48, segments=10, cap_rings=1)
        m.tube("Braco", rust, pts[:6], [0.52, 0.52, 0.52, 0.52, 0.51, 0.47], segments=10, cap_rings=1)
        soft(m, "Sapata", rust, (2.0, 1.0, 1.5), (4.0, 0.5, s * RAIL), 0.55, plane="XZ", bevel=0.26, segments=2, steps=2)
        grips = ((-2.9, -1.75), (-1.15, 0.35)) if s > 0 else ((-2.9, -2.1), (-1.6, 0.35))
        for x0, x1 in grips:  # a espuma, mordida no meio: aparece o miolo amarelo
            n = 4
            m.tube("Espuma", dark, [(x0 + (x1 - x0) * k / n, high(x0 + (x1 - x0) * k / n), s * RAIL) for k in range(n + 1)], [0.6 + 0.1 * math.sin(3 * k + s) for k in range(n + 1)], segments=9, cap_rings=1)
        gap = (grips[0][1] + grips[1][0]) / 2
        band(m, "Espuma", straw, (gap, high(gap), s * RAIL), way(gap), 0.5, grips[1][0] - grips[0][1] + 0.3, thick=0.1, segments=9, kind="flat")
        for x, w, skew in ((0.25, 0.62, 0.35), (0.75, 0.5, -0.3), (2.35, 0.6, 0.2)) if s > 0 else ((0.3, 0.6, -0.3), (-3.0, 0.6, 0.3)):
            d = way(x)
            band(m, "Fita", silver, (x, high(x), s * RAIL), (d[0], d[1], skew), 0.56, w, thick=0.07, segments=10, kind="step", **METAL)
    # o calço: três tocos de madeira debaixo do pé e a perna de pau no meio do corrimão
    m.box("Calco", wood, (2.3, 0.34, 1.5), (4.1, 0.17, -4.0), (0, 8, 0), bevel=0.05)
    m.box("Calco", wood, (1.7, 0.3, 1.2), (4.2, 0.48, -4.15), (0, -10, 5), bevel=0.05)
    for s in SIDES:
        rbox(m, "Calco", wood, (0.62, 2.9, 0.5), (-1.45, 2.1, s * RAIL), rot=(0, 0, 7), bevel=0.07)
        for y in (3.0, 3.32):
            band(m, "Corda", straw, (-1.3 - 0.12 * (3.3 - y), y, s * RAIL), (0.12, 1, 0), 0.4, 0.24, thick=0.12, segments=8)
    # os remendos da lona, com os pontos da costura
    for x, z, size, a, color in ((-1.2, 0.85, (1.5, 1.2), 12, red), (2.6, -0.95, (1.3, 1.4), -16, blue)):
        q = Sub(m, (x, 0.8, z), (0, a, 0))
        soft(q, "Remendo", color, (size[0], 0.07, size[1]), (0, 0, 0), 0.16, plane="XZ", bevel=0.02, segments=1, steps=2)
        for k in (-0.32, 0.0, 0.32):
            for t in SIDES:
                q.box("Remendo", white, (0.08, 0.03, 0.26), (k * size[0], 0.045, t * size[1] / 2))
                q.box("Remendo", white, (0.26, 0.03, 0.08), (t * size[0] / 2, 0.045, k * size[1]))

    # o painel de mão, torto, pendurado num fio
    q = Sub(m, (-4.5, 3.75, 0.1), (9, 0, 24))
    soft(q, "Painel", old, (0.7, 0.8, 3.3), (0, 0, 0), 0.24, plane="XY", bevel=0.14, segments=1, steps=2)
    q.lathe("Tecla", red, [(0.28, 0.0), (0.28, 0.14), (0.16, 0.22), (0.0, 0.24)], pos=(0.34, 0.02, 0.1), rot=(0, 0, -90), segments=10)
    for k, color in ((-1.05, mint), (-0.6, dark), (1.0, dark)):
        q.box("Tecla", color, (0.12, 0.28, 0.32), (0.38, 0.02, k), (0, 0, 0 if k < 0 else 12))
    m.sweep("Fio", red, curve([(-4.4, 3.5, -1.5), (-3.95, 2.7, -1.75), (-4.1, 1.9, -1.4), (-4.3, 1.4, -1.7)], n=2), 0.07, segments=4)

    # o ninho e o pombo, dormindo de touca
    m.torus("Ninho", straw, 2.15, 0.52, pos=(-5.35, 8.55, 0), segments=16, tube_segments=6, scale=(0.94, 0.8, 1.12))
    m.torus("Ninho", straw, 2.4, 0.26, pos=(-5.35, 8.32, 0), rot=(4, 0, -4), segments=14, tube_segments=4, scale=(0.94, 0.9, 1.12))
    for k in range(13):
        a = 2.4 * k
        r0, up = 2.35 + 0.2 * math.sin(3.7 * k), 0.35 * math.sin(2.1 * k)
        x, z = -5.35 + r0 * 0.94 * math.cos(a), r0 * 1.12 * math.sin(a)
        dx, dz = -math.sin(a) + 0.35 * math.cos(a), math.cos(a) + 0.35 * math.sin(a)
        capsule_between(m, "Palha", straw if k % 3 else wood, (x - dx * 0.7, 8.5 - up, z - dz * 0.7), (x + dx * 0.75, 8.75 + up, z + dz * 0.75), 0.09, segments=4, rings=1)
    p = Clay(0.5)
    p.ball((-5.5, 10.1, 0), (2.5, 1.95, 2.1))
    p.ball((-4.2, 10.7, 0), (1.55, 1.6, 1.6))
    p.ball((-3.75, 12.0, 0), (1.2, 1.15, 1.18), k=0.4)
    p.ball((-5.9, 10.3, 1.55), (2.0, 1.3, 0.85), rot=(0, 0, 8), k=0.1, pair=True)
    p.bone((-7.4, 10.0, 0), (-9.3, 9.7, 0), 0.95, 0.75, k=0.4, flat=(1, 0.42, 1.35))
    p.slice((0, 8.5, 0), (0, -1, 0), k=0.05)
    collar = egg((-3.9, 11.0, 0), (1.75, 0.62, 1.75), rot=(0, 0, -16))
    paint(m, p, 580, ("Pombo", grey, ""), [("Pombo", slate, "", lambda q: q[..., 0] + 8.7), ("Pombo", neck, "", collar), ("Pombo", slate, "", egg((-3.7, 12.2, 0), (1.4, 1.35, 1.4)))], cell=0.17)
    for s in SIDES:  # as duas listras de cada asa, os olhos fechados e as bochechas
        for x in (-6.35, -7.25):
            stroke(m, p, "Pombo", slate, [(x - 0.1, 11.5, 1.1 * s), (x + 0.1, 10.6, 2.2 * s), (x + 0.4, 9.6, 2.3 * s)], 0.2, segments=4, n=2)
        stroke(m, p, "Pombo", dark, [(-2.75, 12.15, 0.28 * s), (-2.68, 11.92, 0.56 * s), (-2.95, 12.12, 0.92 * s)], 0.07, n=3)
        spots(m, p, "Pombo", pinkish, [((-2.7, 11.6, 0.82 * s), 0.17)], pair=False, sides=7, dome=1.2, out=0.03)
    m.lathe("Pombo", pinkish, [(0.3, 0.0), (0.24, 0.3), (0.0, 0.62)], pos=(-2.62, 11.72, 0), rot=(0, 0, -118), segments=7)
    m.sphere("Pombo", white, 0.2, pos=(-2.62, 11.88, 0), scale=(0.9, 0.7, 1.3), segments=7, rings=4)
    # a touca de dormir, com o pompom caído
    m.torus("Touca", white, 1.0, 0.3, pos=(-4.05, 12.85, 0), rot=(0, 0, 22), segments=14, tube_segments=6)
    pts, rad = curve([(-4.05, 12.8, 0), (-4.35, 13.7, 0.1), (-4.8, 14.25, 0.7), (-5.1, 14.05, 1.6), (-5.05, 13.35, 2.15)], n=2), [1.0, 0.96, 0.88, 0.76, 0.62, 0.47, 0.34, 0.24, 0.16]
    m.tube("Touca", blue, pts, rad, segments=10, cap_rings=1)
    for k in (2, 4, 6):  # as listras
        d = [b - a for a, b in zip(pts[k - 1], pts[k + 1])]
        band(m, "Touca", white, pts[k], d, rad[k], 0.2, thick=0.04, segments=10, kind="flat")
    m.sphere("Touca", white, 0.42, pos=(-5.05, 13.05, 2.2), segments=9, rings=6)

    # as costas: a caixa amassada, o buraco da tampa que caiu com as engrenagens, a tábua pregada, os fios e o tijolo no lugar da rodinha
    soft(m, "Costas", mint, (1.2, 7.3, 6.6), (-6.35, 3.95, 0), 1.2, plane="ZY", bevel=0.34, segments=2, steps=4)
    soft(m, "Costas", dark, (0.12, 4.0, 4.6), (-6.95, 3.6, 0), 0.7, plane="ZY", bevel=0.03, segments=1, steps=3)
    # de longe, o miolo delas: a engrenagem fica encostada no buraco escuro, e o pombo no ninho
    m.prism("Vulto", mint, lp.rounded_outline([(-3.2, 0.4), (3.2, 0.4), (3.2, 7.5), (-3.2, 7.5)], 1.1, 2), 0.9, pos=(-6.35, 0, 0), plane="ZY")
    m.prism("Vulto", dark, lp.rounded_outline([(-2.2, 1.7), (2.2, 1.7), (2.2, 5.5), (-2.2, 5.5)], 0.6, 1), 0.12, pos=(-6.84, 0, 0), plane="ZY")
    m.cylinder("Vulto", straw, 0.5, 1.8, pos=(-5.35, 8.4, 0), segments=10)
    m.loop("Costas", rust, [(-6.95, 3.6 + y, z) for z, y in lp.rounded_outline([(-2.3, -2.0), (2.3, -2.0), (2.3, 2.0), (-2.3, 2.0)], 0.7, 3)], 0.16, segments=5)
    def cog(label, color, r, pos, teeth):
        q = Sub(m, pos, (0, 0, 90))
        line = []
        for k in range(teeth):
            for t, f in ((-0.3, 0.8), (-0.18, 1.0), (0.18, 1.0), (0.3, 0.8)):
                a = 2 * math.pi * (k + t) / teeth
                line.append((r * f * math.cos(a), r * f * math.sin(a)))
        q.prism(label, color, line, 0.34, plane="XZ")
        bolt(m, (pos[0] - 0.16, pos[1], pos[2]), "-X", r=r * 0.3, color=silver, label="Eixo")
    cog("Engrenagem", straw, 1.3, (-7.12, gear[1], gear[2]), 9)
    cog("Roda", silver, 0.86, (-7.12, 4.35, -1.02), 7)
    rbox(m, "Tabua", wood, (0.26, 0.86, 6.4), (-7.4, 5.3, 0.1), rot=(13, 0, 0), bevel=0.07)
    for z, y in ((-2.7, 5.92), (2.85, 4.62)):
        for dz in (-0.2, 0.2):
            bolt(m, (-7.52, y, z + dz), "-X", r=0.13, color=silver)
    for k, (z, color) in enumerate(((-1.7, red), (-1.35, straw))):
        m.sweep("Fio", color, curve([(-6.95, 2.4, z), (-7.6, 1.9, z - 0.1), (-7.5, 1.0, z + 0.25 * k), (-7.9, 0.6 + 0.2 * k, z + 0.2)], n=2), 0.08, segments=4)
    tape((-6.98, 6.55, -1.9), (1.7, 0.44), 30)
    tape((-6.98, 1.2, 2.3), (1.5, 0.44), 40)
    m.lathe("Rodinha", dark, [(0.44, -0.2), (0.54, -0.1), (0.54, 0.1), (0.44, 0.2), (0.0, 0.2)], pos=(-6.9, 0.54, -2.9), rot=(-90, 0, 0), segments=12)
    m.cylinder("Rodinha", silver, 0.46, 0.2, pos=(-6.9, 0.54, -2.9), axis="Z", segments=8, **METAL)
    rbox(m, "Tijolo", rust, (0.9, 0.55, 1.5), (-6.85, 0.28, 2.8), rot=(0, 14, 0), bevel=0.05)
    for s in (-0.36, 0.36):
        m.cylinder("Tijolo", dark, 0.03, 0.17, pos=(-7.31 + 0.24 * s, 0.3, 2.8 + 0.1 + s), rot=(0, 14, 90), segments=8)
    return e.done()


ALL = {1: velha, 2: academia, 3: caramelo, 4: capivara, 5: tucano}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
