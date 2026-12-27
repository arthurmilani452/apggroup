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

import numpy as np  # noqa: E402

import lowpoly as lp  # noqa: E402
from Bases import CHROME, METAL, NEON, layout, rbox  # noqa: E402
from Esteiras import soft  # noqa: E402
from EsteirasNovas import FABRIC, Sub, capsule_between, curve, disc  # noqa: E402
from clay import Clay, egg, either, lay, paint, split, spots  # noqa: E402

import bases  # noqa: E402

c = lp.rgb
VIEW = (1.6, 0.75, 0.55)  # a prévia olha de trás de quem corre
DRAWN = 10600  # como desenhada; o que vale para o jogo é o que sobra depois da limpeza (hidden e simplify): até bases.ESTEIRA_TRIS
FAR = 3800  # o que fica de longe, como desenhado: depois da limpeza cabe em bases.LONGE_TRIS
KEEP = {"Olho", "Lona", "Cabeca", "Arco", "Fundo", "Braco"}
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
        else:
            bowl("Olho", iris, r, deep=0.46, wide=wide, **light)
        bowl("Pupila", pupil or liner, r * 0.78, x=0.2 * r, z=-0.04 * side, deep=0.4, wide=slit / 0.78, seg=10, rings=2)
        if glint:
            bowl("Pupila", c(255, 255, 255), r * 0.22, x=0.42 * r, y=r * 0.36, z=r * 0.3, deep=0.6, seg=7, rings=2)
        if half:
            s.sphere("Cabeca", lid, r * 1.12, pos=(0.0, 0.0, 0), rot=(0, 0, 58), scale=(1, 0.62, wide), segments=12, rings=6, **(lid_mat or {}))
        else:
            bowl("Palpebra", lid, r * 1.12, x=0.02, deep=0.62, wide=wide, seg=10, rings=2, **(lid_mat or {}))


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
    m.cylinder("Barra", CHROME, 7.2, 0.24, pos=bar, axis="Z", segments=9, **METAL)
    for s in SIDES:
        m.cylinder("Barra", CHROME, 0.34, 0.56, pos=(x, y, s * 3.74), axis="Z", segments=10, bevel=0.08, **METAL)
        wheel_plate(m, "Barra", blue, 2.1, 0.8, x, y, s * 4.34, rim=white, out=s, inside=True, hub=False, segments=20)
        wheel_plate(m, "Barra", red, 1.66, 0.62, x, y, s * 5.03, rim=white, out=s, hub=False, segments=18)
        wheel_plate(m, "Barra", yellow, 1.2, 0.5, x, y, s * 5.58, rim=white, out=s, segments=14)
        m.lathe("Barra", navy, [(0.46, -0.16), (0.46, 0.14), (0.3, 0.14)], pos=(x, y, s * 5.94), rot=(90 * s, 0, 0), segments=8)
        m.lathe("Barra", CHROME, [(0.3, 0.0), (0.3, 0.42), (0.22, 0.5), (0.0, 0.5)], pos=(x, y, s * 6.0), rot=(90 * s, 0, 0), segments=9, **METAL)

    # as costas, para a praça: a caixa azul do motor com a chapa preta, a ventoinha de cromo, as frestas e as rodinhas de carregar
    soft(m, "Costas", blue, (1.2, 6.9, 6.6), (-6.35, 3.75, 0), 1.3, plane="ZY", bevel=0.36, segments=2, steps=4)
    soft(m, "Costas", navy, (0.3, 6.0, 5.6), (-6.88, 3.75, 0), 0.95, plane="ZY", bevel=0.1, segments=1, steps=3)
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
    fur, deep, cream, nose = c(226, 148, 62), c(166, 92, 34), c(255, 238, 206), c(48, 32, 34)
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
    h.bone((-3.2, 8.24, 0), (-2.0, 8.26, 0), 0.5, 0.62, k=0.1, cut=True, flat=(1, 0.5, 1.75))
    h.slice((-5.3, 7.3, 0), (-0.1, -1, 0), k=0.1)
    mouth = egg((-2.6, 8.25, 0), (1.42, 0.4, 1.12))
    paint(top, h, 960, ("Cabeca", fur, ""), [("Boca", nose, "", mouth), ("Cabeca", cream, "", egg((-2.3, 8.5, 0), (1.75, 1.35, 1.7)))], cell=0.16)
    eye(top, h, (1.0, 10.02, 1.2), (-1, 0, 0), 0.74, c(126, 66, 22), nose, fur, wide=0.98, tilt=-8, look=0.8, slit=0.66, white=c(255, 255, 255), out=0.06, glow=False, big=0.84)
    spots(top, h, "Boca", cream, [((-3.3, 11.05, 1.1), 0.3, dict(angle=15))], wide=1.5, sides=7, dome=1.2)
    n = Clay(0.15)
    n.ball((-1.95, 9.5, 0), (0.5, 0.42, 0.66))
    n.ball((-1.85, 9.25, 0), (0.36, 0.3, 0.36))
    lay(top, "Boca", nose, *n.skin(80, 0.09))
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
    ring.torus("Coleira", red, 2.62, 0.42, segments=22, tube_segments=5, scale=(0.94, 1.0, 1.0))
    for deg in (180, 150, 210, 118, 242):
        q = math.radians(deg)
        ring.dome("Coleira", gold, 0.2, 0.14, pos=(2.98 * 0.94 * math.cos(q), 0.02, 2.98 * math.sin(q)), rot=(0, -deg, -90), segments=7, rings=2, **METAL)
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
    paint(m, b, 540, ("Corpo", fur, ""), [("Corpo", cream, "", socks), ("Corpo", deep, "", saddle)], cell=0.2)
    # o rabo em gancho, de ponta branca
    pts, rad = curve([(-8.4, 1.6, 0), (-9.7, 2.2, 0), (-10.7, 3.5, 0), (-10.8, 5.0, 0), (-9.9, 5.9, 0), (-9.1, 5.4, 0)], [0.55, 0.66, 0.72, 0.68, 0.52, 0.2], n=2)
    m.tube("Rabo", fur, pts[:-3], rad[:-3], segments=9, cap_rings=0)
    m.tube("Rabo", cream, pts[-5:], [r + 0.12 for r in rad[-5:]], segments=9, cap_rings=1)
    return e.done()


ALL = {2: academia, 3: caramelo}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
