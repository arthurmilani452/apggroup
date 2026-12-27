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
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, METAL, NEON, layout, rbox  # noqa: E402
from Esteiras import soft  # noqa: E402
from EsteirasNovas import FABRIC, Sub, capsule_between, curve, disc  # noqa: E402

import bases  # noqa: E402

c = lp.rgb
VIEW = (1.6, 0.75, 0.55)  # a prévia olha de trás de quem corre
DRAWN = 11000  # como desenhada; o que vale para o jogo é o que sobra depois da limpeza (hidden e simplify): até bases.ESTEIRA_TRIS
KEEP = {"Olho", "Pupila", "Boca", "Dente", "Lona", "Corpo", "Cabeca", "Arco", "Fundo", "Braco"}
IN, OUT, TOP_IN, TOP_OUT = 2.65, 4.15, 7.2, 8.25  # o arco: a metade da largura por dentro e por fora, a altura por dentro e por fora
BACK, FRONT = -6.1, -4.6  # e de onde até onde ele vai na corrida
RAIL = 3.3  # o meio de cada corrimão
SIDES = (-1, 1)


class Guarda:
    """O corpo tradicional que todas dividem. Cada parte recebe as cores do nível."""

    def __init__(self, n, movers=None, keep=(), hides=(), sharp=lp.SHARP_ANGLE):
        T = layout()["look"]["Treadmill"]
        belt = T["Belt"]
        self.x0, self.x1, self.half, self.top = belt["X0"], belt["X1"], belt["Half"], belt["Top"]
        self.y = T["SignPoint"][1]  # o meio da tela
        m = self.m = lp.Model(f"EsteiraGuarda{n}", limit=DRAWN, view=VIEW, sharp=sharp)
        m.far, m.keep = bases.LONGE_TRIS, set(KEEP) | set(keep)
        for label, (point, axis) in (movers or {}).items():
            m.spin(label, point, axis)
        for label in hides:  # aparece e some sozinha (a pálpebra, a chave que pisca)
            m.separate(label)

    def deck(self, frame, lona, rail, hub, mat=None, rail_mat=None, hub_mat=None):
        """A base: a caixa baixa, a lona que dá a volta no rolo de trás, os dois frisos de pisar e as tampas do rolo."""
        m, mat, rail_mat, hub_mat = self.m, mat or {}, rail_mat or {}, METAL if hub_mat is None else hub_mat
        x0, x1 = self.x0 - 0.5, self.x1
        soft(m, "Corpo", frame, (x1 - x0 + 0.3, 0.7, 2 * self.half + 0.5), ((x0 + x1) / 2 - 0.15, 0.35, 0), 0.3, plane="XZ", bevel=0.12, **mat)
        rbox(m, "Lona", lona, (x1 - x0 - 0.1, 0.12, 2 * self.half - 0.1), ((x0 + x1) / 2, self.top - 0.05, 0))
        m.cylinder("Lona", lona, 2 * self.half - 0.1, 0.41, pos=(x1 + 0.02, 0.4, 0), axis="Z", segments=14)
        for s in SIDES:
            soft(m, "Trilho", rail, (x1 - x0 + 0.1, 0.24, 0.62), ((x0 + x1) / 2, 0.83, s * 2.62), 0.1, plane="XZ", bevel=0.09, steps=2, segments=2, **rail_mat)
            m.cylinder("Tampa", hub, 0.5, 0.52, pos=(x1 + 0.02, 0.46, s * 2.62), axis="Z", segments=16, bevel=0.1, **hub_mat)

    def arch(self, color, depth=1.5, r=1.7, bevel=0.26, label="Arco", x=None, out=OUT, high=TOP_OUT, inner=IN, low=TOP_IN, r_in=0.7, foot=0.0, segments=3, steps=5, **mat):
        """O arco: dois pilares e a verga numa peça só, de canto bem redondo."""
        line = [(-out, foot), (-inner, foot), (-inner, low), (inner, low), (inner, foot), (out, foot), (out, high), (-out, high)]
        low_r = bevel + 0.08  # o canto do pé tem de caber a beirada redonda
        self.m.slab(label, color, lp.rounded_outline(line, [low_r, low_r, r_in, r_in, low_r, low_r, r, r], steps), depth, pos=((BACK + FRONT) / 2 if x is None else x, 0, 0), plane="ZY", bevel=bevel, segments=segments, **mat)

    def hollow(self, dark, x=-5.15, high=TOP_IN + 0.3, **mat):
        """O fundo escuro do arco: é contra ele que o corredor aparece."""
        rbox(self.m, "Fundo", dark, (0.5, high - 0.3, 2 * IN + 0.5), (x, (high + 0.3) / 2, 0), **mat)

    def screen(self, dark, trim, w=4.75, h=2.2, r=0.42, lip=0.26, **mat):
        """A chapa escura atrás da placa da tela e a moldura gorda em volta."""
        soft(self.m, "Moldura", trim, (0.42, h + 2 * lip, w + 2 * lip), (-4.98, self.y, 0), r + lip * 0.8, plane="ZY", bevel=0.16, segments=2, steps=4, **mat)
        soft(self.m, "Tela", dark, (0.4, h, w), (-4.9, self.y, 0), r, plane="ZY", bevel=0.05, segments=1)

    def motor(self, color, vent, high=1.62, **mat):
        """A tampa do motor, na frente da lona."""
        m = self.m
        line = lp.rounded_outline([(-5.0, 0.6), (-3.95, 0.6), (-4.3, high), (-5.0, high)], [0.05, 0.1, 0.42, 0.05], 4)
        m.prism("Motor", color, line, 2 * IN + 0.1, plane="XY", **mat)  # as pontas ficam dentro dos pilares
        for k in range(3):
            rbox(m, "Grade", vent, (0.12, 0.1, 2.4), (-4.24 + 0.08 * k, high - 0.24 - 0.2 * k, 0), rot=(0, 0, -16))

    def done(self):
        self.m.pivot()
        return self.m


def bolt(m, pos, axis="X", r=0.16, color=CHROME, label="Parafuso", **mat):
    """O parafuso de cabeça redonda com o rebaixo."""
    s = Sub(m, pos, {"X": (0, 0, -90), "-X": (0, 0, 90), "Y": (0, 0, 0), "Z": (90, 0, 0), "-Z": (-90, 0, 0)}[axis])
    s.lathe(label, color, [(r, 0.0), (r * 0.92, 0.07), (r * 0.5, 0.11), (0.0, 0.11)], segments=8, **(mat or METAL))


def wheel_plate(m, label, color, r, w, x, y, z, rim=None, hub=CHROME, segments=22):
    """A anilha de borracha: a borda gorda, o prato fundo, o aro claro e o miolo de metal. `z`: o meio dela."""
    s = 1 if z >= 0 else -1
    k = w / 2
    line = [(0.0, -k * 0.55), (r * 0.62, -k * 0.55), (r * 0.7, -k), (r * 0.93, -k), (r, -k * 0.55), (r, k * 0.55), (r * 0.93, k), (r * 0.7, k), (r * 0.62, k * 0.55), (0.0, k * 0.55)]
    q = Sub(m, (x, y, z), (90, 0, 0), label=None)
    q.lathe(label, color, line, segments=segments)
    if rim is not None:
        for t in (-1, 1):
            q.torus(label, rim, r * 0.66, r * 0.035 + 0.02, pos=(0, t * k * 0.72, 0), segments=segments, tube_segments=4)
    q.cylinder(label, hub, w * 0.86, r * 0.24, segments=12, bevel=0.03, **METAL)
    return s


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


def eye(m, clay, p, way, r, iris, liner, lid, wide=1.15, tilt=0.0, look=0.55, white=None, slit=0.34, pupil=None, glint=True, out=0.0, segments=12, lid_mat=None):
    """Um olho de cada lado: o contorno escuro, o olho aceso, a pupila em pé, o brilho e a pálpebra (escondida: só aparece na piscada).
    `p` e `way`: de onde sai o raio que acha a pele. `look`: quanto o olho olha para a frente em vez de seguir a cara. `tilt`: graus, o canto de fora
    mais alto. `white`: a cor do branco do olho, quando a íris não o enche inteiro."""
    at = clay.hit(p, way)
    n = clay.normal(at[None])[0]
    n = (n[0] * (1 - look) + look, n[1] * (1 - look), n[2] * (1 - look))
    for side in SIDES:
        q = (at[0], at[1], at[2] * side)
        d = (n[0], n[1], n[2] * side)
        s = Sub(m)
        s.at = aim(q, d) @ lp.place((out, 0, 0), (tilt * side, 0, 0))

        def half(label, color, size, x=0.0, y=0.0, z=0.0, deep=0.42, wide=1.0, seg=segments, rings=3, **mat):
            """A meia bola virada para fora: a parte de trás nunca aparece."""
            s.dome(label, color, size, size * deep, pos=(x, y, z), rot=(0, 0, -90), scale=(1, 1, wide), segments=seg, rings=rings, **mat)
        half("Olho", liner, r * 1.16, x=-0.06, deep=0.3, wide=wide * 0.98, rings=2)
        if white is not None:
            half("Olho", white, r, deep=0.46, wide=wide)
            half("Olho", iris, r * 0.68, x=0.16 * r, z=-0.05 * side, deep=0.52, **NEON)
        else:
            half("Olho", iris, r, deep=0.46, wide=wide, **NEON)
        half("Pupila", pupil or liner, r * 0.78, x=0.2 * r, z=-0.04 * side, deep=0.4, wide=slit / 0.78, seg=10, rings=2)
        if glint:
            half("Pupila", c(255, 255, 255), r * 0.2, x=0.42 * r, y=r * 0.36, z=r * 0.3, deep=0.6, seg=7, rings=2)
        half("Palpebra", lid, r * 1.12, x=0.02, deep=0.62, wide=wide, seg=12, rings=3, **(lid_mat or {}))

def claw(m, color, p, length, r, way=(1, -0.55, 0), hook=0.35, label="Garra", segments=8, **mat):
    """Uma garra curva: sai de `p` na direção `way` e a ponta cai."""
    d = lp.Vector(way).normalized()
    a = lp.Vector(p)
    pts = [a, a + d * length * 0.4, a + d * length * 0.75 + lp.Vector((0, -hook * length * 0.3, 0)), a + d * length + lp.Vector((0, -hook * length * 0.75, 0))]
    m.tube(label, color, [tuple(q) for q in pts], [r, r * 0.86, r * 0.5, r * 0.08], segments=segments, cap_rings=2, **mat)


def stroke(m, clay, label, color, points, r, segments=5, n=3, lift=0.0, **mat):
    """Um traço em cima da pele (a boca, a risca): o tubo fino que segue a curva."""
    pts = clay.onto([list(p) for p in curve(points, n=n)], 4)
    pts = pts + clay.normal(pts) * lift
    m.sweep(label, color, [tuple(p) for p in pts], r, segments=segments, **mat)


def cuff(m, label, color, p, way, r, w, segments=16, thick=0.12, **mat):
    """O bracelete: a argola larga em volta do braço."""
    s = Sub(m)
    s.at = aim(p, way) @ lp.place(rot=(0, 0, -90))
    k = w / 2
    s.lathe(label, color, [(r - 0.1, -k), (r + thick * 0.6, -k), (r + thick, -k * 0.6), (r + thick, k * 0.6), (r + thick * 0.6, k), (r - 0.1, k)], segments=segments, **mat)
    return s


# ------------------------------------------------------------------------------------------------------------------------------------------- 2


def academia():
    """A esteira nova de academia: branca, azul e cromada, com a barra de anilhas apoiada em cima do arco, os halteres dos lados, a toalha no
    corrimão e a garrafinha. Do lado da praça, a ventoinha do motor."""
    white, blue, deep, navy, red, yellow = c(246, 248, 253), c(30, 116, 240), c(20, 74, 178), c(24, 32, 66), c(240, 54, 50), c(255, 202, 40)
    fan, bar = (-7.0, 3.5, 0), (-5.35, 9.55, 0)
    e = Guarda(2, movers={"Helice": (fan, (1, 0, 0)), "Barra": (bar, (1, 0, 0))}, hides=("PiscaA", "PiscaB"), keep=("Anilha",))
    m = e.m
    e.deck(navy, c(34, 38, 52), white, CHROME)
    e.arch(white)
    e.arch(blue, depth=1.0, x=-5.2, inner=IN - 0.14, low=TOP_IN - 0.14, out=OUT - 0.5, high=TOP_OUT - 0.4, r=1.3, r_in=0.6, bevel=0.1, segments=1, foot=0.4)
    e.hollow(navy)
    e.screen(c(12, 18, 40), CHROME, **METAL)
    e.motor(white, navy)

    # a saia dos lados, com a faixa azul, e os pezinhos
    for s in SIDES:
        soft(m, "Saia", white, (9.7, 0.86, 1.3), (-0.35, 0.47, s * 3.4), 0.5, plane="XZ", bevel=0.2, segments=2, steps=4)
        soft(m, "Faixa", blue, (7.4, 0.26, 0.12), (-0.7, 0.5, s * 4.05), 0.1, plane="XY", bevel=0.05, steps=2, segments=1)
        for x in (-4.2, 3.4):
            m.cylinder("Pezinho", navy, 0.16, 0.34, pos=(x, 0.06, s * 3.4), segments=10)

    # os corrimãos: o tubo branco gordo que sai da sapata, sobe e entra no arco; o punho azul e as argolas cromadas
    line = [(4.35, 0.7), (4.05, 1.55), (3.2, 2.5), (1.6, 3.3), (-0.6, 3.95), (-2.8, 4.62), (-5.0, 5.5)]

    def high(x):
        for (xa, ya), (xb, yb) in zip(line, line[1:]):
            if xb <= x <= xa:
                return ya + (yb - ya) * (xa - x) / (xa - xb)
        return line[-1][1]

    for s in SIDES:
        pts = curve([(x, y, s * RAIL) for x, y in line], n=3)
        m.tube("Braco", white, pts, 0.5, segments=12, cap_rings=3)
        soft(m, "Sapata", white, (2.0, 1.15, 1.5), (4.0, 0.56, s * RAIL), 0.55, plane="XZ", bevel=0.3, segments=3, steps=4)
        soft(m, "Sapata", blue, (2.08, 0.3, 1.58), (4.0, 0.42, s * RAIL), 0.58, plane="XZ", bevel=0.08, segments=1, steps=4)
        grip = curve([(x, high(x), s * RAIL) for x in (1.5, 0.4, -0.8, -2.0)], n=2)
        m.tube("Punho", blue, grip, 0.6, segments=12, cap_rings=3)
        for x in (1.72, 1.2, 0.68, 0.16, -0.36, -0.88, -1.4, -1.92, -2.24):
            edge = x in (1.72, -2.24)
            a = math.atan2(high(x - 0.1) - high(x + 0.1), 0.2)
            m.torus("Argola", CHROME if edge else deep, 0.56 if edge else 0.585, 0.12 if edge else 0.05, pos=(x, high(x), s * RAIL), rot=(0, 0, 90 - math.degrees(a)), segments=14, tube_segments=6 if edge else 4,
                    **(METAL if edge else {}))
        # a perna cromada que segura o corrimão no meio
        capsule_between(m, "Perna", CHROME, (-1.1, 0.8, s * RAIL), (-1.5, high(-1.5), s * RAIL), 0.24, segments=12, **METAL)
        m.lathe("Perna", navy, [(0.56, 0.0), (0.5, 0.2), (0.32, 0.32)], pos=(-1.1, 0.86, s * RAIL), segments=14)

    # as saídas de ar e as luzinhas do painel, nos pilares
    for s in SIDES:
        q = Sub(m, (FRONT + 0.03, 7.0, s * 3.42), (0, 0, -90))
        q.lathe("Ar", navy, [(0.0, 0.0), (0.44, 0.0), (0.44, 0.06), (0.0, 0.06)], segments=16)
        q.torus("Ar", CHROME, 0.47, 0.09, segments=18, tube_segments=6, **METAL)
        for k in (-0.2, 0.0, 0.2):
            rbox(m, "Ar", blue, (0.1, 0.08, 0.76 - abs(k)), (FRONT + 0.12, 7.0 + k, s * 3.42), rot=(0, 0, 25))
        for k, label in enumerate(("PiscaA", "PiscaB", "PiscaA")):
            m.sphere(label, c(90, 255, 160) if k != 1 else c(255, 206, 70), 0.13, pos=(FRONT + 0.04, 6.05 - 0.42 * k, s * 3.42), scale=(0.6, 1, 1), segments=8, rings=5, **NEON)

    # o painel de mão, debaixo da tela: a chave vermelha com o cordão e as teclas
    soft(m, "Painel", white, (0.75, 0.75, 3.5), (-4.6, 3.95, 0), 0.24, rot=(0, 0, 24), plane="XY", bevel=0.16, segments=2)
    s = Sub(m, (-4.6, 3.95, 0), (0, 0, 24))
    soft(s, "Painel", navy, (0.1, 0.5, 3.0), (0.36, 0.02, 0), 0.14, plane="ZY", bevel=0.04, segments=1)
    s.lathe("Tecla", red, [(0.24, 0.0), (0.24, 0.12), (0.14, 0.2), (0.0, 0.22)], pos=(0.4, 0.02, 0), rot=(0, 0, -90), segments=14)
    for k, color in ((-1.15, blue), (-0.7, white), (0.7, white), (1.15, yellow)):
        soft(s, "Tecla", color, (0.1, 0.26, 0.32), (0.43, 0.02, k), 0.08, plane="ZY", bevel=0.04, segments=1)
    m.sweep("Cordao", red, curve([(-4.12, 3.95, 0.05), (-3.95, 3.3, 0.5), (-4.0, 2.5, 0.95), (-4.1, 2.9, 1.5), (-4.25, 3.6, 1.62)], n=3), 0.05, segments=5)

    # a toalha e a garrafinha
    towel(m, yellow, white, high, -0.55, 0.95, 1, r=0.66)
    bx, bz = -3.1, -4.35
    m.torus("Porta", CHROME, 0.52, 0.09, pos=(bx, 4.35, bz), segments=16, tube_segments=6, **METAL)
    m.torus("Porta", CHROME, 0.46, 0.07, pos=(bx, 3.72, bz), segments=16, tube_segments=5, **METAL)
    capsule_between(m, "Porta", CHROME, (bx, 4.35, bz + 0.5), (bx, 4.62, -RAIL - 0.3), 0.09, segments=8, **METAL)
    m.lathe("Garrafa", c(70, 196, 255), [(0.0, 3.5), (0.36, 3.5), (0.43, 3.62), (0.43, 4.5), (0.36, 4.68), (0.43, 4.86), (0.43, 5.4), (0.3, 5.68), (0.0, 5.68)], pos=(bx, 0, bz), segments=16)
    m.cylinder("Garrafa", white, 0.5, 0.445, pos=(bx, 5.12, bz), segments=16)
    m.lathe("Garrafa", red, [(0.34, 5.62), (0.34, 5.9), (0.2, 5.98), (0.16, 6.2), (0.0, 6.24)], pos=(bx, 0, bz), segments=14)

    # os halteres de cada lado, no berço
    for s in SIDES:
        soft(m, "Berco", navy, (4.9, 0.34, 1.5), (-1.2, 0.17, s * 4.7), 0.4, plane="XZ", bevel=0.12, segments=2)
        for x, r, color in ((-2.75, 0.62, blue), (-1.1, 0.54, red), (0.4, 0.46, yellow)):
            m.cylinder("Haltere", CHROME, 1.0, 0.15, pos=(x, 0.3 + r, s * 4.7), axis="Z", segments=10, **METAL)
            for t in SIDES:
                q = Sub(m, (x, 0.3 + r, s * 4.7 + t * 0.5), (90, 0, 0))
                q.lathe("Haltere", color, [(0.0, -0.24), (r * 0.82, -0.24), (r, -0.12), (r, 0.12), (r * 0.82, 0.24), (0.0, 0.24)], segments=14)
                q.cylinder("Haltere", navy, 0.54, r * 0.5, segments=10)

    # a barra de anilhas em cima do arco, nos dois ganchos
    x, y, _ = bar
    for s in SIDES:
        m.lathe("Gancho", CHROME, [(0.42, 0.0), (0.36, 0.14), (0.2, 0.22), (0.2, 0.95), (0.0, 0.95)], pos=(x, TOP_OUT - 0.05, s * 2.0), segments=14, **METAL)
        m.sweep("Gancho", CHROME, curve([(x + 0.42, y + 0.3, s * 2.0), (x + 0.36, y - 0.16, s * 2.0), (x, y - 0.4, s * 2.0), (x - 0.36, y - 0.16, s * 2.0), (x - 0.42, y + 0.3, s * 2.0)], n=2), 0.14, segments=8, **METAL)
    m.cylinder("Barra", CHROME, 9.9, 0.15, pos=bar, axis="Z", segments=10, **METAL)
    for s in SIDES:
        m.cylinder("Barra", CHROME, 2.1, 0.24, pos=(x, y, s * 4.1), axis="Z", segments=12, bevel=0.05, **METAL)
        m.cylinder("Barra", CHROME, 0.2, 0.38, pos=(x, y, s * 2.98), axis="Z", segments=12, bevel=0.05, **METAL)
        wheel_plate(m, "Barra", blue, 1.75, 0.52, x, y, s * 3.38, rim=white)
        wheel_plate(m, "Barra", red, 1.4, 0.44, x, y, s * 3.88, rim=white)
        wheel_plate(m, "Barra", yellow, 1.02, 0.36, x, y, s * 4.3, rim=white)
        m.cylinder("Barra", navy, 0.26, 0.36, pos=(x, y, s * 4.66), axis="Z", segments=10, bevel=0.05)

    # as costas, para a praça: a caixa do motor com a ventoinha, as frestas e as rodinhas de carregar
    soft(m, "Costas", white, (1.2, 6.9, 6.6), (-6.35, 3.75, 0), 1.3, plane="ZY", bevel=0.36, segments=3, steps=5)
    soft(m, "Costas", blue, (0.3, 1.0, 5.0), (-6.93, 6.2, 0), 0.4, plane="ZY", bevel=0.12, segments=2, steps=3)
    for k in range(3):
        soft(m, "Costas", navy, (0.12, 0.17, 3.6), (-7.08, 5.9 + 0.29 * k, 0), 0.08, plane="ZY", bevel=0.04, segments=1, steps=2)
    q = Sub(m, (-6.9, fan[1], 0), (0, 0, 90))
    q.torus("Ventoinha", CHROME, 1.62, 0.2, segments=26, tube_segments=8, **METAL)
    disc(m, "Ventoinha", navy, 1.55, (-6.98, fan[1], 0), "-X", segments=22)
    for k in range(5):
        a = 72 * k
        m.capsule("Helice", blue, 0.72, 0.17, pos=(-7.1, fan[1] + 0.78 * math.cos(math.radians(a)), 0.78 * math.sin(math.radians(a))), rot=(a, 0, 0), radius2=0.42, scale=(0.35, 1, 1), segments=8, rings=2)
    m.sphere("Helice", CHROME, 0.36, pos=(-7.14, fan[1], 0), scale=(0.7, 1, 1), segments=12, rings=6, **METAL)
    for r in (0.62, 1.1):
        q.torus("Ventoinha", CHROME, r, 0.05, pos=(0, 0.42, 0), segments=20, tube_segments=4, **METAL)
    for a in (30, 90, 150):
        m.cylinder("Ventoinha", CHROME, 3.1, 0.05, pos=(-7.32, fan[1], 0), rot=(a, 0, 0), segments=5, **METAL)
    for s in SIDES:
        q = Sub(m, (-6.9, 0.55, s * 2.7), (90, 0, 0))
        q.lathe("Rodinha", navy, [(0.0, -0.22), (0.4, -0.22), (0.54, -0.1), (0.54, 0.1), (0.4, 0.22), (0.0, 0.22)], segments=14)
        q.cylinder("Rodinha", CHROME, 0.5, 0.2, segments=10, **METAL)
        bolt(m, (-6.98, 6.9 - 0.05, s * 2.75), "-X")
        bolt(m, (-6.98, 0.95 + 0.35, s * 2.75), "-X")
    return e.done()


ALL = {2: academia}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
