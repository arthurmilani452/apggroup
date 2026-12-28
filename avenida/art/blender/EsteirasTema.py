"""
EsteirasTema: as 15 esteiras tradicionais, cada uma com o seu tema (nenhum bicho, nenhum rosto). O corpo é sempre uma esteira de verdade, igual dos dois
lados: a base baixa com a lona que dá a volta no rolo de trás, dois corrimãos que sobem do chão até o arco, o arco com o fundo escuro e a tela. O que muda é
o TEMA: o contorno do arco (a sombra dela tem de ser outra em cada uma), o material, o que coroa o arco, a ponta dos corrimãos, o que se mexe e a luz.
Os nomes são novos (EsteiraTema1 a EsteiraTema15): as Esteira<n> e as EsteiraNova<n> que já estão no jogo não mudam. O TreadmillLook usa a do tema quando
ela foi enviada ao grupo, a nova enquanto não foi, e a primeira se faltar a nova.

O LUGAR (studs, no quadro da esteira: o painel no -X, quem corre olha para o -X e a câmera fica no +X)
  a lona: x de -4,2 a 5, meia largura 2,4, topo 0,8. A placa da tela: (-4,6; 5,8), 4,4 de largura por 1,9 de altura, livre.
  tudo num círculo de 9,5 em volta de x = -2,5; e, na frente (x < -5), até 11,7 da origem. Abaixo de y = 6 nada passa de 5,5 para os lados.
  o corredor livre: x de -1,6 a 5, |z| < 1,9, até y = 6,8. Do alto para cima pode abrir: é ali que mora a silhueta.
  o tênis de ouro paira em cima da mais rápida: o meio do topo (z = 0) fica com um lugar para ele, logo acima do ponto mais alto (Config.ShoeLook.Perch).
O PESO: até bases.ESTEIRA_TRIS triângulos, até bases.LONGE_TRIS de longe (o miúdo vira Perto sozinho) e até 26 peças com a Pivot. Cada cor com cada material
é uma peça, e cada rótulo que se mexe tem as peças dele: poucas cores, bem escolhidas.
DE LONGE nada fica no ar nem com buraco: o que segura uma peça que fica precisa ficar também. Os rótulos do KEEP ficam sempre; o "Vulto" é o miolo.
O QUE SE MEXE: movers={"Volante": ((x, y, z), (1, 0, 0))}: o ponto e o eixo saem no models.json (spin_axes), os mesmos do Config.FX.Treadmill.Theme.

Aqui ficam as formas que todas usam e os níveis 1, 2, 3 e 15; no EsteirasTema2.py, 6, 7, 9, 10 e 13; no EsteirasTema3.py, 4, 5, 8, 11, 12 e 14.
Como usar nos outros dois: from EsteirasTema import *  (e, no fim, ALL = {n: função} e build(), como aqui)

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py EsteirasTema"""
import copy
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from Bases import CHROME, GOLD, GOLD_DARK, INK, METAL, NEON, WHITE, layout, rbox  # noqa: E402,F401
from Esteiras import crystal, gem, soft, star  # noqa: E402,F401
from EsteirasNovas import Sub, capsule_between, checkers, curve, disc, tape, tyre  # noqa: E402,F401
from clay import Clay, paint, root, split  # noqa: E402,F401

c = lp.rgb
VIEW = (1.6, 0.75, 0.55)  # a prévia olha de trás de quem corre
DRAWN = 10600  # como desenhada; o que vale para o jogo é o que sobra depois da limpeza (hidden e simplify): até bases.ESTEIRA_TRIS
FAR = 3480  # o que fica de longe, como desenhado: depois da limpeza cabe em bases.LONGE_TRIS
KEEP = {"Lona", "Corpo", "Arco", "Fundo", "Braco", "Costas", "Coroa", "Vulto"}
IN, OUT, TOP_IN, TOP_OUT = 2.65, 4.15, 7.2, 8.25  # o arco: a metade da largura por dentro e por fora, a altura por dentro e por fora
BACK, FRONT = -6.1, -4.6  # e de onde até onde ele vai na corrida
RAIL = 3.3  # o meio de cada corrimão
SIDES = (-1, 1)
RISE = [(4.35, 0.7), (4.05, 1.55), (3.2, 2.5), (1.6, 3.3), (-0.6, 3.95), (-2.8, 4.62), (-5.0, 5.5)]  # o caminho do corrimão: (x, y) do pé de trás até o arco


class Tema:
    """O corpo tradicional que todas dividem. Cada parte recebe as cores do tema, e cada tema usa só as partes que quiser."""

    def __init__(self, n, movers=None, keep=(), hides=(), sharp=lp.SHARP_ANGLE, far=FAR):
        T = layout()["look"]["Treadmill"]
        belt = T["Belt"]
        self.x0, self.x1, self.half, self.top = belt["X0"], belt["X1"], belt["Half"], belt["Top"]
        self.y = T["SignPoint"][1]  # o meio da tela
        m = self.m = lp.Model(f"EsteiraTema{n}", limit=DRAWN, view=VIEW, sharp=sharp)
        m.far, m.keep = far, set(KEEP) | set(keep)
        for label, (point, axis) in (movers or {}).items():
            m.spin(label, point, axis)
        for label in hides:  # as luzinhas que alternam (PiscaA e PiscaB) e a chama que só aparece com alguém correndo (Fogo): o jogo já conhece esses nomes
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

    def arch(self, color, profile=None, depth=1.5, x=None, bevel=0.26, inner=IN, low=TOP_IN, r_in=0.7, foot=0.0, segments=2, steps=4, label="Arco", **mat):
        """O arco numa peça só, igual dos dois lados. `profile`: o contorno de FORA do lado direito, do pé até o meio do alto, em (z, y) ou (z, y, raio do
        canto); se o último ponto não está em z = 0, o alto é reto. Sem ele, o arco simples de canto redondo. É aqui que a silhueta de cada tema nasce:
        ombro, bico, telhado curvo, degrau, ponta. Fino demais para a beirada redonda (`bevel`) dá ValueError: engrosse ou baixe o bevel."""
        low_r = bevel + 0.08  # o canto do pé tem de caber a beirada redonda
        side = [(p[0], p[1], p[2] if len(p) > 2 else 0.4) for p in (profile or [(OUT, foot, low_r), (OUT, TOP_OUT, 1.7)])]
        left = [(-z, y, r) for z, y, r in side[::-1] if z > 1e-6]
        line = left[-1:] + [(-inner, foot, low_r), (-inner, low, r_in), (inner, low, r_in), (inner, foot, low_r)] + side + left[:-1]
        self.m.slab(label, color, lp.rounded_outline([p[:2] for p in line], [p[2] for p in line], steps), depth, pos=((BACK + FRONT) / 2 if x is None else x, 0, 0),
                    plane="ZY", bevel=bevel, segments=segments, **mat)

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

    def skirt(self, color, stripe=None, stripe_mat=None, **mat):
        """A saia dos lados da base, com a faixa."""
        for s in SIDES:
            soft(self.m, "Saia", color, (9.4, 0.86, 1.3), (-0.3, 0.47, s * 3.4), 0.5, plane="XZ", bevel=0.2, segments=1, steps=2, **mat)
            if stripe is not None:
                rbox(self.m, "Faixa", stripe, (7.0, 0.26, 0.12), (-0.7, 0.5, s * 4.05), bevel=0.05, **(stripe_mat or {}))

    def rails(self, color, line=RISE, r=0.5, segments=10, label="Braco", n=2, **mat):
        """Os dois corrimãos: o tubo gordo que sai do chão, sobe e entra no arco. Devolve (altura em x, direção em x) para pôr argola e punho."""
        for s in SIDES:
            self.m.tube(label, color, curve([(x, y, s * RAIL) for x, y in line], n=n), r, segments=segments, cap_rings=1, **mat)
        return slope(line)

    def shoes(self, color, sole=None, size=(2.0, 1.15, 1.5), x=4.0, **mat):
        """A sapata de cada corrimão, no chão."""
        for s in SIDES:
            soft(self.m, "Sapata", color, size, (x, size[1] / 2 - 0.015, s * RAIL), 0.55, plane="XZ", bevel=0.28, segments=2, steps=2, **mat)
            if sole is not None:
                a, b = size[0] / 2 + 0.05, size[2] / 2 + 0.05
                self.m.prism("Sapata", sole, lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], 0.58, 3), 0.28, pos=(x, 0.42, s * RAIL), plane="XZ")

    def back(self, color, panel=None, high=6.9, wide=6.6, deep=1.2, r=1.3, x=None, panel_mat=None, **mat):
        """As costas, para a praça: a caixa redonda atrás do arco e a chapa em cima dela. Devolve o x da chapa, onde o enfeite das costas encosta."""
        x = BACK - deep / 2 + 0.35 if x is None else x
        soft(self.m, "Costas", color, (deep, high, wide), (x, high / 2 + 0.3, 0), r, plane="ZY", bevel=min(0.36, deep * 0.3), segments=2, steps=4, **mat)
        out = x - deep / 2
        if panel is not None:
            soft(self.m, "Costas", panel, (0.3, high - 0.9, wide - 1.0), (out + 0.07, high / 2 + 0.3, 0), max(0.3, r - 0.35), plane="ZY", bevel=0.1, segments=1, steps=3, **(panel_mat or {}))
            out -= 0.08
        return out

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


def shade(m, clay, triangles, base, regions=(), inset=0.2, cell=0.34):
    """O vulto de uma forma de argila (pedra, gelo, metal fundido): a mesma argila com poucos triângulos e um dedo para dentro, escondida debaixo da pele
    de perto. De longe a pele some (Perto) e fica ele. `base`: (cor, material); cada região: (cor, material, conta)."""
    inner = copy.copy(clay)
    inner.field = lambda q: clay.field(q) + inset
    paint(m, inner, triangles, ("Vulto", *base), [("Vulto", *row) for row in regions], cell=cell)


def shape_feather(bm, points, width, thick, stations, up):
    """Uma folha gorda: o corte é um losango, mais largo no meio, com um friso em cima e embaixo. `stations`: [(t, largura de 0 a 1), ...] no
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


def flame(m, label, color, points, width, thick=0.3, up=(1, 0, 0), shape=((0.0, 0.7), (0.22, 1.0), (0.55, 0.72), (0.82, 0.34), (1.0, 0.0)), n=4, **mat):
    """Uma labareda, um raio, uma lâmina, uma pétala: a folha gorda que segue `points` e fecha em ponta. `up`: para onde o lado chato olha. `shape`: a largura
    (0 a 1) em cada altura; a última 0 fecha a ponta."""
    m.add(label, color, shape_feather, None, mat.get("material", ""), points=curve(points, n=n) if len(points) > 2 else list(points), width=width, thick=thick, stations=shape, up=up)


def slope(line):
    """A altura e a inclinação de um corrimão desenhado por pontos (x, y), do pé de trás até o arco."""
    def high(x):
        for (xa, ya), (xb, yb) in zip(line, line[1:]):
            if xb <= x <= xa:
                return ya + (yb - ya) * (xa - x) / (xa - xb)
        return line[-1][1] if x < line[-1][0] else line[0][1]
    return high, lambda x: (1, (high(x + 0.15) - high(x - 0.15)) / 0.3, 0)


def shape_fender(bm, r, w, thick, a0, a1, n=8, crown=0.16, paint_only=False):
    """O para-lama: a faixa em arco em volta do eixo Z, de a0 a a1 graus, com o dorso abaulado. `paint_only`: só a tinta por cima dele (a listra)."""
    k = w / 2
    if paint_only:
        rings = [[bm.verts.new(((r + thick) * math.cos(a), (r + thick) * math.sin(a), z)) for z in (-k, k)] for a in [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]]
        for a, b in zip(rings, rings[1:]):
            bm.faces.new((a[0], a[1], b[1], b[0]))
        return
    cut = [(-k, 0.0), (-k, thick * 0.6), (-k * 0.7, thick + crown * 0.6), (0.0, thick + crown), (k * 0.7, thick + crown * 0.6), (k, thick * 0.6), (k, 0.0)]
    rings = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        rings.append([bm.verts.new(((r + q) * math.cos(a), (r + q) * math.sin(a), z)) for z, q in cut])
    for a, b in zip(rings, rings[1:]):
        for i in range(len(cut)):
            j = (i + 1) % len(cut)
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])


def shape_tiles(bm, cells):
    for cell in cells:
        bm.faces.new([bm.verts.new(q) for q in cell])


def tiles(m, label, color, cells, way, **mat):
    """O quadriculado pintado (xadrez, faixa, pixel, listra): cada pedaço é uma face só de 3 pontos ou mais, sem espessura, um tico para fora da chapa. Quase
    não pesa. `way`: para onde a face olha, no quadro da esteira (o Roblox só desenha a frente, e a conta do Blender vira as faces soltas ao acaso)."""
    m.add(label, color, shape_tiles, None, mat.get("material", ""), cells=cells)
    mesh, way = root(m)[0].loose[-1][-1], lp.Vector(way)
    bm = lp.bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    lp.bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.dot(way) < 0])
    bm.to_mesh(mesh)
    bm.free()


def slick(m, x, y, z, r, w, out, rubber, rim, stripe, spokes=5, label="Pneu", hub=CHROME, segments=14):
    """A roda de corrida: o pneu liso e gordo com a faixa de cor no lado, o aro fundo com os raios e a porca do meio. `out`: para que lado do Z ela olha.
    De longe fica só o miolo dela (o Vulto)."""
    k = w / 2
    q = Sub(m, (x, y, z), (90 * out, 0, 0))
    q.lathe(label, rubber, [(0.0, -k), (r * 0.9, -k), (r, -k * 0.6), (r, k * 0.6), (r * 0.9, k), (r * 0.7, k), (r * 0.6, k * 0.55), (0.0, k * 0.55)], segments=segments)
    q.cylinder("Vulto", rubber, w * 0.84, r * 0.93, segments=11)
    q.add(label, stripe, shape_band, None, profile=[(r * 0.88, k * 1.005), (r * 0.8, k * 1.03), (r * 0.73, k * 1.005)], segments=segments)
    q.torus("Aro", rim, r * 0.6, r * 0.075, pos=(0, k * 0.84, 0), segments=segments, tube_segments=3)
    for i in range(spokes):
        s = Sub(q, (0, k * 0.78, 0), (0, 360 * i / spokes, 0))
        s.prism("Aro", rim, [(r * 0.1, -r * 0.1), (r * 0.58, -r * 0.16), (r * 0.58, r * 0.16), (r * 0.1, r * 0.1)], 0.16, plane="XZ")
    q.lathe("Aro", hub, [(r * 0.17, k * 0.6), (r * 0.17, k * 1.12), (r * 0.1, k * 1.24), (0.0, k * 1.24)], segments=6, **METAL)


# ------------------------------------------------------------------------------------------------------------------------------------------- 1


def splat(m, label, color, at, r, face, seed, way, stretch=1.0):
    """A mancha de ferrugem pintada na chapa: um borrão de nove pontas, um tico para fora. `face(u, v)` dá o ponto da chapa."""
    ring = []
    for k in range(9):
        a, q = 2 * math.pi * k / 9, r * (0.72 + 0.28 * math.sin(seed * 7.3 + k * 2.4))
        ring.append(face(at[0] + q * math.cos(a), at[1] + q * stretch * math.sin(a)))
    tiles(m, label, color, [ring], way)


def patch(m, color, x, y, z, w, h, turn, out=1, screws=((1, 1), (1, -1), (-1, 1), (-1, -1)), **mat):
    """O remendo: a chapinha torta com os parafusos nos cantos. `out`: 1 olha para quem corre, -1 para a praça."""
    s = Sub(m, (x, y, z), (turn, 0, 0))
    soft(s, "Remendo", color, (0.14, h, w), (out * 0.02, 0, 0), 0.12, plane="ZY", bevel=0.04, segments=1, steps=1, **mat)
    for a, b in screws:
        s.dome("Parafuso", c(214, 220, 230), 0.13, 0.08, pos=(out * 0.09, a * (h / 2 - 0.2), b * (w / 2 - 0.2)), rot=(0, 0, -90 * out), segments=6, rings=1, **METAL)


def zinc(length, wave=0.65, high=0.12, thick=0.1, n=3):
    """O corte da telha de zinco: a onda comprida, com espessura."""
    k = round(length / wave) * n
    top = [(-length / 2 + length * i / k, high * math.cos(2 * math.pi * i / n)) for i in range(k + 1)]
    return top + [(x, z - thick) for x, z in top[::-1]]


def ferro_velho():
    """A gambiarra que funciona: o arco é encanamento enferrujado com flange e cotovelo, a chapa é uma geladeira velha cheia de remendo, os corrimãos nascem
    de duas latas de tinta e se apoiam em molas de carro, e a luz é uma luminária torta que balança. Para a praça, a roda de bicicleta que toca a lona,
    a telha de zinco e a placa de trânsito que virou remendo."""
    mint, rust, brown, dark = c(108, 172, 160), c(190, 98, 50), c(112, 62, 44), c(46, 42, 52)
    steel, tape, red, cream = c(182, 188, 200), c(255, 206, 58), c(212, 66, 48), c(250, 240, 214)
    wheel, lamp = (-7.55, 3.3, 0), (-5.35, 11.55, 0.15)
    e = Tema(1, movers={"Roda": (wheel, (1, 0, 0)), "Lampada": (lamp, (1, 0, 0))}, keep=("Cano", "Poste", "Lampada", "Roda", "Garfo"))
    m = e.m
    e.deck(brown, dark, steel, rust, rail_mat=METAL, hub_mat={})
    e.arch(mint, [(3.9, 0.0, 0.34), (3.9, 8.2, 1.3)], segments=1, steps=3, bevel=0.2)
    e.hollow(dark)
    e.screen(dark, rust)
    e.motor(rust, dark)
    front = FRONT + 0.03

    # o remendo da lona: duas fitas cruzadas, pintadas nela
    top = e.top + 0.035
    for x, z, w, d, turn, color in ((3.6, -1.1, 1.5, 0.34, 32, tape), (3.6, -1.1, 1.5, 0.34, -38, tape)):
        a, y = math.radians(turn), top + (0.012 if turn < 0 else 0)
        tiles(m, "Fita", color, [[(x + u * w / 2 * math.cos(a) - v * d / 2 * math.sin(a), y, z + u * w / 2 * math.sin(a) + v * d / 2 * math.cos(a)) for u, v in ((-1, -1), (-1, 1), (1, 1), (1, -1))]], (0, 1, 0))

    # o encanamento do arco: um cano só, do chão ao chão, com os flanges de quatro parafusos nas emendas
    r, px = 0.54, -5.3
    bend = [(4.02 - 1.35 * (1 - math.cos(math.radians(a))), 7.1 + 1.35 * math.sin(math.radians(a))) for a in (0, 30, 60, 90)]
    half = [(4.02, 0.12), (4.02, 3.6)] + bend
    m.tube("Cano", rust, [(px, y, z) for z, y in half] + [(px, y, -z) for z, y in half[::-1]], r, segments=10, cap_rings=1)
    for s in SIDES:
        for p, w in (((px, 0.3, s * 4.02), (0, 1, 0)), ((px, 3.6, s * 4.02), (0, 1, 0)), ((px, 6.95, s * 4.02), (0, 1, 0)), ((px, 8.45, s * 2.5), (0, 0, 1))):
            band(m, "Flange", brown, p, w, r, 0.42, thick=0.25, segments=10, kind="step")
            q = Sub(m)
            q.at = aim(p, w)
            for k in range(4 if p[1] > 1 else 0):
                a = math.radians(45 + 90 * k)
                q.cylinder("Parafuso", steel, 0.62, 0.1, pos=(0, 0.68 * math.cos(a), 0.68 * math.sin(a)), axis="X", segments=4, **METAL)
        # a fita que segura o cano rachado
        for k, y in enumerate((4.75, 5.15, 5.5)):
            band(m, "Fita", tape if s > 0 else steel, (px, y, s * 4.02), (0, 1, 0.12 * (-1) ** k), r, 0.36, thick=0.05 + 0.02 * k, segments=10, kind="flat")

    # a chapa da geladeira: as manchas de ferrugem e os remendos, cada pilar com os seus
    def face(u, v):
        return (front + 0.015, v, u)
    for k, (z, y, q, long) in enumerate(((3.25, 0.75, 0.42, 1.0), (-3.3, 4.75, 0.36, 1.3), (3.1, 7.45, 0.4, 0.7), (-2.0, 7.75, 0.34, 0.6), (-3.2, 0.7, 0.4, 0.9), (0.9, 7.6, 0.24, 0.7))):
        splat(m, "Ferrugem", rust, (z, y), q, face, k + 1, (1, 0, 0), long)
    patch(m, steel, front, 2.75, -3.18, 0.98, 1.5, 6, **METAL)
    patch(m, rust, front, 6.6, -3.16, 0.95, 1.15, -7)
    patch(m, red, front, 4.35, 3.18, 0.95, 1.25, -5)
    for turn, k in ((38, 0.05), (-34, 0.09)):
        rbox(m, "Fita", tape, (0.05, 0.3, 1.35), (front + k, 2.35, 3.2), rot=(turn, 0, 0), bevel=0.02)

    # o registro vermelho num pilar e o relógio de pressão no outro
    q = Sub(m, (front, 6.05, 3.2), (0, 0, -90))
    q.cylinder("Registro", brown, 0.5, 0.17, pos=(0, 0.2, 0), segments=7)
    q.torus("Registro", red, 0.46, 0.11, pos=(0, 0.44, 0), segments=12, tube_segments=5)
    for k in range(3):
        q.box("Registro", red, (0.9, 0.12, 0.13), (0, 0.43, 0), rot=(0, 60 * k + 12, 0))
    q.dome("Registro", steel, 0.16, 0.1, pos=(0, 0.48, 0), segments=6, rings=1, **METAL)
    q = Sub(m, (front, 1.4, -3.2), (0, 0, -90))
    q.lathe("Relogio", brown, [(0.46, 0.0), (0.46, 0.24), (0.36, 0.28), (0.34, 0.17)], segments=12)
    disc(q, "Relogio", cream, 0.36, (0, 0.17, 0), segments=12)
    m.box("Relogio", red, (0.05, 0.36, 0.08), (front + 0.22, 1.47, -3.27), rot=(34, 0, 0))

    # os corrimãos: o cano que sai da lata de tinta, com as emendas, a mola de carro que segura e o punho de fita
    line = [(4.05, 1.0), (3.85, 1.75), (3.1, 2.55), (1.6, 3.3), (-0.6, 3.95), (-2.8, 4.62), (-5.0, 5.5)]
    high, way = e.rails(rust, line, r=0.44, segments=9)
    for s in SIDES:
        paint_ = tape if s > 0 else red
        m.lathe("Lata", steel, [(0.98, 0.0), (0.98, 0.12), (0.9, 0.18), (0.9, 1.36), (0.98, 1.42), (0.98, 1.56), (0.86, 1.56), (0.84, 1.34), (0.0, 1.34)], pos=(4.0, 0, s * RAIL), segments=14, **METAL)
        m.add("Tinta", paint_, shape_band, lp.place((4.0, 0.72, s * RAIL)), profile=[(0.9, -0.36), (0.935, -0.34), (0.935, 0.34), (0.9, 0.36)], segments=14)
        disc(m, "Tinta", paint_, 0.85, (4.0, 1.37, s * RAIL), "Y", segments=12)
        for a, drop in ((20, 0.34), (74, 0.2), (150, 0.42), (215, 0.24), (300, 0.3)):  # a tinta que escorreu da boca
            a = math.radians(a)
            m.capsule("Tinta", paint_, drop, 0.11, pos=(4.0 + 0.95 * math.cos(a), 1.5 - drop / 2, s * RAIL + 0.95 * math.sin(a)), segments=5, rings=1)
        for x in (3.0, 0.9, -3.4):
            band(m, "Flange", brown, (x, high(x), s * RAIL), way(x), 0.44, 0.36, thick=0.22, segments=9, kind="step")
        m.tube("Punho", dark, [(x, high(x), s * RAIL) for x in (-0.2, -1.1, -2.0, -2.8)], 0.52, segments=9, cap_rings=1)
        for k, x in enumerate((-0.45, -0.85, -1.6, -2.35, -2.6)):
            t = way(x)
            band(m, "Fita", (tape, steel, tape, steel, tape)[k], (x, high(x), s * RAIL), (t[0], t[1] + 0.22 * (-1) ** k, 0), 0.52, 0.32, thick=0.05, segments=9, kind="flat")
        # a mola
        low, up, bx = 0.95, high(-1.5) - 0.5, -1.5
        coil = [(bx + 0.42 * math.cos(2 * math.pi * k / 7), low + (up - low) * k / 28, s * RAIL + 0.42 * math.sin(2 * math.pi * k / 7)) for k in range(29)]
        m.sweep("Mola", steel, coil, 0.12, segments=3, caps=False, **METAL)
        m.cylinder("Perna", dark, up - low + 0.5, 0.17, pos=(bx, (up + low) / 2, s * RAIL), segments=7)
        for y in (low - 0.08, up + 0.06):
            m.cylinder("Perna", brown, 0.18, 0.58, pos=(bx, y, s * RAIL), segments=10, bevel=0.05)
        # a saia de telha de zinco, com um pedaço trocado
        for x0, x1, color, tall in ((-4.85, 0.35, steel, 0.9), (0.25, 3.1, rust, 0.78)):
            sheet = [((x0 + x1) / 2 + a, s * (3.95 + (0.05 if color == rust else 0) + b)) for a, b in zinc(x1 - x0)]
            m.prism("Saia", color, sheet if s > 0 else sheet[::-1], tall, pos=(0, tall / 2 + 0.04, 0), plane="XZ", **(METAL if color == steel else {}))
        rbox(m, "Saia", brown, (8.3, 0.2, 1.4), (-0.8, 0.92, s * 3.4), bevel=0.06)

    # de um lado a caixa de ferramenta com a chave de boca; do outro a bateria com os dois cabos
    soft(m, "Caixa", red, (1.9, 0.75, 1.0), (0.4, 0.38, 4.92), 0.12, plane="XY", bevel=0.08, segments=1, steps=1)
    m.prism("Caixa", red, [(-0.95, 0.0), (0.95, 0.0), (0.62, 0.42), (-0.62, 0.42)], 0.96, pos=(0.4, 0.78, 4.92), plane="XY")
    m.box("Caixa", steel, (0.3, 0.3, 0.08), (0.4, 0.74, 5.44), **METAL)
    m.sweep("Caixa", dark, [(-0.1, 1.15, 4.92), (0.0, 1.5, 4.92), (0.8, 1.5, 4.92), (0.9, 1.15, 4.92)], 0.09, segments=5)
    soft(m, "Bateria", dark, (1.7, 0.95, 0.95), (0.4, 0.48, -4.92), 0.1, plane="XY", bevel=0.07, segments=1, steps=1)
    rbox(m, "Bateria", tape, (1.74, 0.22, 0.99), (0.4, 0.62, -4.92), bevel=0.03)
    for k, color in ((-0.45, red), (0.45, steel)):
        m.cylinder("Bateria", color, 0.26, 0.15, pos=(0.4 + k, 1.05, -4.92), segments=7)
        m.sweep("Cabo", red if k < 0 else dark, curve([(0.4 + k, 1.2, -4.92), (0.1 + k, 1.75, -4.8), (-0.9 + k, 1.5, -4.6), (-2.2 + k, 1.9, -4.3), (-3.9, 1.5 + k * 0.5, -4.1), (-4.9, 1.7 + k * 0.5, -4.0)], n=2), 0.085, segments=4)

    # os fios soltos do motor, por cima da tampa
    for k, color in enumerate((red, tape, mint)):
        m.sweep("Cabo", color, curve([(-4.05, 1.1, -1.9 + 0.2 * k), (-3.7, 1.75 + 0.12 * k, -1.7 + 0.25 * k), (-3.95, 2.35, -1.2 + 0.3 * k), (-4.65, 2.5 + 0.2 * k, -0.9 + 0.3 * k), (-5.0, 3.1, -0.7 + 0.3 * k)], n=2), 0.075, segments=4)

    # o painel de mão: a tábua com dois interruptores de parede
    soft(m, "Painel", brown, (0.5, 0.8, 3.0), (-4.6, 3.85, 0), 0.12, rot=(0, 0, 22), plane="ZY", bevel=0.07, segments=1, steps=1)
    q = Sub(m, (-4.6, 3.85, 0), (0, 0, 22))
    for z in (-0.8, 0.8):
        soft(q, "Painel", cream, (0.1, 0.6, 0.72), (0.27, 0, z), 0.1, plane="ZY", bevel=0.03, segments=1, steps=1)
        q.box("Painel", red if z > 0 else steel, (0.16, 0.3, 0.26), (0.33, 0.03, z), rot=(0, 0, 14 if z > 0 else -14))

    # a chaminé de lata, torta, com o chapéu
    q = Sub(m, (px, 8.75, -2.55), (-7, 0, 0))
    q.lathe("Chamine", steel, [(0.4, -0.2), (0.4, 0.75), (0.48, 0.82), (0.42, 0.9), (0.42, 1.55), (0.5, 1.62), (0.34, 1.62), (0.32, 1.3), (0.0, 1.3)], segments=10, **METAL)
    band(q, "Fita", tape, (0, 0.45, 0), (0, 1, 0), 0.4, 0.34, thick=0.05, segments=10, kind="flat")
    for k in range(3):
        a = math.radians(120 * k + 20)
        q.box("Chamine", dark, (0.07, 0.5, 0.07), (0.36 * math.cos(a), 1.8, 0.36 * math.sin(a)))
    q.lathe("Chamine", rust, [(0.72, 1.98), (0.76, 2.06), (0.4, 2.3), (0.0, 2.42)], segments=10)
    q.lathe("Chamine", dark, [(0.0, 2.1), (0.72, 1.98)], segments=10)

    # a luminária torta: o pé de cano com o joelho, a haste que entorta, a cúpula amassada e a lâmpada acesa
    m.lathe("Poste", brown, [(0.8, 0.0), (0.8, 0.2), (0.45, 0.34), (0.3, 0.5)], pos=(px, 8.86, 2.05), segments=10)
    m.tube("Poste", dark, curve([(px, 8.9, 2.05), (px, 10.1, 2.3), (px, 11.3, 2.0), (px, 12.05, 1.15), (px, 11.95, 0.4), lamp], n=2), 0.2, segments=7, cap_rings=1)
    for p, w in (((px, 9.9, 2.27), (0, 1, 0.16)), ((px, 11.78, 1.5), (0, 1, -0.9))):
        band(m, "Fita", tape, p, w, 0.2, 0.42, thick=0.07, segments=8, kind="flat")
    q = Sub(m, lamp, (11, 0, -9), label="Lampada")
    q.lathe("Lampada", brown, [(0.0, 0.16), (0.24, 0.1), (0.3, -0.12), (0.3, -0.36)], segments=9)
    q.lathe("Lampada", red, [(0.28, -0.3), (0.5, -0.42), (0.8, -0.72), (1.22, -1.0), (1.36, -1.22), (1.28, -1.24)], segments=16)
    q.lathe("Lampada", cream, [(1.3, -1.23), (0.98, -0.94), (0.5, -0.6), (0.0, -0.52)], segments=16)
    q.sphere("Lampada", c(255, 226, 140), 0.46, pos=(0, -1.14, 0), segments=9, rings=6, **NEON)

    # as costas, para a praça: a telha de zinco, a placa de trânsito que virou remendo e a roda de bicicleta com a corrente
    out = e.back(mint, high=6.9, wide=6.3, deep=1.1, r=0.7)
    m.prism("Costas", rust, [(out - 0.1 - b, a) for a, b in zinc(5.1)], 5.2, pos=(0, 3.15, 0), plane="XZ")
    k = [-2.55 + 0.65 * (i + 1 / 3) for i in range(8)]  # a sombra dos vales da telha
    tiles(m, "Costas", brown, [[(out - 0.06, y, z) for y, z in ((0.6, a), (0.6, a + 0.217), (5.7, a + 0.217), (5.7, a))] for a in k if a < 2.4], (-1, 0, 0))
    for z in (-2.45, 2.45):
        for y in (0.85, 3.2, 5.45):
            m.dome("Parafuso", steel, 0.17, 0.1, pos=(out - 0.22, y, z), rot=(0, 0, 90), segments=6, rings=1, **METAL)
    q = Sub(m, (out - 0.32, 6.05, 1.2), (51, 0, 0))
    soft(q, "Placa", tape, (0.14, 1.75, 1.75), (0, 0, 0), 0.2, plane="ZY", bevel=0.04, segments=1, steps=2)
    ring = [(-0.72, -0.72), (0.72, -0.72), (0.72, 0.72), (-0.72, 0.72)]
    tiles(q, "Placa", dark, [[(-0.085, b * k, a * k) for (a, b), k in ((ring[i], 1), (ring[(i + 1) % 4], 1), (ring[(i + 1) % 4], 0.87), (ring[i], 0.87))] for i in range(4)], (-1, 0, 0))
    q = Sub(m, (out - 0.32, 6.05, 1.2), (6, 0, 0))
    tiles(q, "Placa", dark, [[(-0.09, y, z) for z, y in cell] for cell in ([(-0.4, -0.58), (-0.12, -0.58), (-0.12, -0.12), (-0.4, 0.02)], [(-0.4, 0.02), (-0.12, -0.12), (0.12, 0.1), (-0.08, 0.32)], [(0.27, -0.08), (0.42, 0.6), (-0.26, 0.45)])], (-1, 0, 0))
    patch(m, steel, out - 0.05, 6.2, -1.6, 1.7, 1.2, -8, out=-1, **METAL)
    x, y, _ = wheel
    q = Sub(m, wheel, (0, 0, -90), label="Roda")
    q.torus("Roda", dark, 1.72, 0.17, segments=20, tube_segments=5)
    q.torus("Roda", steel, 1.54, 0.08, segments=20, tube_segments=4, **METAL)
    q.cylinder("Roda", steel, 0.5, 0.2, segments=8, **METAL)
    for k in range(9):
        a = math.radians(40 * k)
        q.box("Roda", steel, (1.4, 0.055, 0.055), (0.85 * math.cos(a), 0, 0.85 * math.sin(a)), rot=(0, -40 * k, 0), **METAL)
    for k, color in ((20, tape), (140, red), (260, tape)):
        a = math.radians(k)
        q.box("Roda", color, (0.34, 0.12, 0.3), (1.12 * math.cos(a), 0, 1.12 * math.sin(a)), rot=(0, -k, 0))
    for s in SIDES:  # o garfo, em pé, um de cada lado da roda
        m.tube("Garfo", mint, [(x + 0.34 * s, y - 0.05, 0), (x + 0.36 * s, y + 0.9, 0), (x + 0.36 * s, y + 1.95, 0), (out + 0.1, y + 2.2, 0)], 0.13, segments=6, cap_rings=1)
    m.cylinder("Garfo", brown, 1.0, 0.13, pos=(x, y, 0), axis="X", segments=6)
    # a corrente, até a polia do motor
    disc_at = (x + 0.0, 1.0, -2.1)
    m.lathe("Corrente", brown, [(0.0, -0.12), (0.5, -0.12), (0.5, 0.12), (0.0, 0.12)], pos=(x + 0.46, 1.0, -2.1), rot=(0, 0, 90), segments=10)
    m.cylinder("Corrente", brown, 0.9, 0.16, pos=(x + 0.7, 1.0, -2.1), axis="X", segments=6)
    m.lathe("Corrente", brown, [(0.0, -0.1), (0.52, -0.1), (0.52, 0.1), (0.0, 0.1)], pos=(x + 0.46, y, 0), rot=(0, 0, 90), segments=10)
    a = math.atan2(disc_at[1] - y, disc_at[2])
    nz, ny = -math.sin(a), math.cos(a)
    path = [(x + 0.46, y + ny * 0.56, nz * 0.56), (x + 0.46, disc_at[1] + ny * 0.56, disc_at[2] + nz * 0.56), (x + 0.46, disc_at[1] + math.sin(a) * 0.56, disc_at[2] + math.cos(a) * 0.56),
            (x + 0.46, disc_at[1] - ny * 0.56, disc_at[2] - nz * 0.56), (x + 0.46, y - ny * 0.56, -nz * 0.56), (x + 0.46, y - math.sin(a) * 0.56, -math.cos(a) * 0.56)]
    m.loop("Corrente", dark, path, 0.09, normal=(1, 0, 0), segments=4)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 2


def academia():
    """A esteira nova de academia: branca, azul e cromada, com a barra de anilhas apoiada em cima do arco, os halteres dos lados, a toalha no
    corrimão e a garrafinha. Do lado da praça, a ventoinha do motor."""
    white, blue, navy, red, yellow = c(246, 248, 253), c(26, 112, 240), c(24, 32, 66), c(240, 54, 50), c(255, 202, 40)
    fan, bar = (-7.1, 3.35, 0), (-5.35, 9.3, 0)
    e = Tema(2, movers={"Helice": (fan, (1, 0, 0)), "Barra": (bar, (1, 0, 0))}, hides=("PiscaA", "PiscaB"))
    m = e.m
    e.deck(navy, navy, white, CHROME)
    e.arch(white)
    e.arch(blue, [(OUT - 0.5, 0.4, 0.18), (OUT - 0.5, TOP_OUT - 0.4, 1.3)], depth=1.06, x=-5.12, inner=IN - 0.16, low=TOP_IN - 0.16, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso")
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


def turbo():
    """O carro de corrida, sem piloto: o arco é o santantônio vermelho com a gaiola amarela e o xadrez da largada, as cornetas do motor aparecem por cima e o
    aerofólio fecha o alto. Os corrimãos nascem em cima de dois pneus lisos. Para a praça, a traseira: a turbina que gira, os pneus largos, a barra da luz de
    freio (uma só, de ponta a ponta) e o difusor. Dos lados, os quatro canos que viram um e a chama azul."""
    red, white, navy, yellow = c(236, 38, 40), c(250, 250, 252), c(26, 30, 52), c(255, 206, 40)
    rubber, blue = c(34, 36, 46), c(60, 170, 255)
    hub, fire = (-8.55, 3.15, 0), (0.75, 1.95, 0)
    e = Tema(3, movers={"Turbina": (hub, (1, 0, 0))}, hides=("PiscaA", "PiscaB", "Fogo"), keep=("Asa",), far=3900)
    m = e.m
    e.deck(navy, rubber, red, CHROME)
    e.arch(red, [(4.15, 0.0, 0.34), (4.2, 4.7, 0.8), (4.95, 6.3, 0.7), (4.6, 8.15, 0.9), (2.5, 8.75, 0.8)], r_in=0.9, segments=1, steps=3)
    e.hollow(navy)
    e.screen(navy, yellow)
    e.motor(red, navy)
    e.skirt(red, white)

    # a gaiola: o cano amarelo que contorna o arco, com os joelhos de cromo
    cage = [(3.98, 0.5), (4.05, 3.2), (4.72, 6.1), (4.32, 7.85), (2.4, 8.42), (0.0, 8.5)]
    m.tube("Arco", yellow, curve([(FRONT + 0.06, y, z) for z, y in cage] + [(FRONT + 0.06, y, -z) for z, y in cage[-2::-1]], n=2), 0.24, segments=7, cap_rings=1)
    # as duas listras do capô, por cima do arco e na testa dele
    for s in SIDES:
        m.box("Listra", white, (1.6, 0.1, 0.62), (-5.35, 8.74, s * 0.5))
        m.box("Listra", white, (0.1, 0.86, 0.62), (FRONT + 0.03, 7.94, s * 0.5))
    for s in SIDES:
        # o xadrez da largada nos dois pilares
        soft(m, "Xadrez", white, (0.12, 4.3, 0.98), (FRONT + 0.03, 2.75, s * 3.4), 0.14, plane="ZY", bevel=0.05, segments=1, steps=1)
        cells = []
        for i in range(2):
            for j in range(9):
                if (i + j) % 2 == 0:
                    z, y, k = s * 3.4 + (i - 0.5) * 0.44, 0.92 + 0.46 * j, 0.22
                    cells.append([(FRONT + 0.1, y + v, z + u) for u, v in ((-k, -0.23), (-k, 0.23), (k, 0.23), (k, -0.23))])
        tiles(m, "Xadrez", navy, cells, (1, 0, 0))
        # as entradas de ar do ombro
        soft(m, "Ar", navy, (0.14, 1.15, 0.86), (FRONT + 0.02, 6.55, s * 3.72), 0.3, plane="ZY", bevel=0.05, segments=1, steps=1)
        for k in (-0.3, 0.0, 0.3):
            m.box("Ar", red, (0.14, 0.13, 0.8), (FRONT + 0.1, 6.55 + k, s * 3.72), rot=(0, 0, -20))

    # as luzes da troca de marcha, em cima da tela
    green, amber, stop = c(80, 240, 120), c(255, 206, 60), c(255, 60, 60)
    for k, color in enumerate((green, green, amber, amber, stop, stop)):
        m.dome("PiscaA" if k % 2 else "PiscaB", color, 0.18, 0.12, pos=(-4.78, 7.32, -1.5 + 0.6 * k), rot=(0, 0, -90), segments=7, rings=1, **NEON)

    # o corrimão: sai do para-lama de cada pneu e sobe até o arco
    line = [(4.1, 2.2), (3.2, 2.95), (1.6, 3.5), (-0.6, 4.05), (-2.8, 4.7), (-5.0, 5.5)]
    high, way = e.rails(red, line, segments=9)
    wx, wr = 3.95, 1.36
    for s in SIDES:
        slick(m, wx, wr, s * 3.86, wr, 1.5, s, rubber, white, yellow)
        m.add("Paralama", red, shape_fender, lp.place((wx, wr, s * 3.78)), r=wr + 0.12, w=1.34, thick=0.16, a0=66, a1=172, n=7)
        m.add("Paralama", white, shape_fender, lp.place((wx, wr, s * 3.78)), r=wr + 0.12, w=0.42, thick=0.335, a0=67, a1=170, n=7, paint_only=True)
        m.tube("Punho", navy, [(x, high(x), s * RAIL) for x in (0.2, -0.8, -1.8, -2.8)], 0.6, segments=10, cap_rings=1)
        for x in (-0.4, -1.3, -2.2):
            band(m, "Argola", red, (x, high(x), s * RAIL), way(x), 0.6, 0.26, thick=0.035, segments=10, kind="flat")
        for x in (0.26, -2.88):
            band(m, "Argola", yellow, (x, high(x), s * RAIL), way(x), 0.5, 0.3, thick=0.2, segments=10, kind="step")
        band(m, "Argola", white, (1.7, high(1.7), s * RAIL), way(1.7), 0.5, 0.6, thick=0.03, segments=10, kind="flat")

        # os quatro canos que viram um, com a boca queimada e a chama azul
        for k in range(4):
            x = -3.9 + 0.78 * k
            m.tube("Cano", CHROME, [(x, 1.1, s * 3.9), (x + 0.12, 1.55, s * 4.52), (x + 0.75, 1.92, s * 4.84), (x + 1.5, 1.95, s * 4.9)], 0.27, segments=5, cap_rings=1, **METAL)
        m.lathe("Cano", CHROME, [(0.2, -0.1), (0.46, 0.05), (0.46, 1.25), (0.56, 1.45), (0.56, 1.72), (0.42, 1.72), (0.36, 1.3), (0.0, 1.3)], pos=(-1.0, 1.95, s * 4.9), rot=(0, 0, -90), segments=10, **METAL)
        q = Sub(m, (fire[0] - 0.35, fire[1], s * 4.9), (0, 0, -90))
        q.lathe("Fogo", blue, [(0.3, 0.0), (0.43, 0.35), (0.34, 0.85), (0.14, 1.4), (0.0, 1.7)], segments=8, **NEON)

    # o painel de mão: o volante de corrida
    q = Sub(m, (-4.25, 3.75, 0), (0, 0, 28))
    grip = lp.rounded_outline([(-0.95, -0.5), (0.95, -0.5), (0.95, 0.5), (-0.95, 0.5)], 0.42, 2)
    q.loop("Volante", navy, [(0.0, y, z) for z, y in grip], 0.17, segments=4)
    soft(q, "Volante", red, (0.26, 0.62, 1.3), (0, 0, 0), 0.2, plane="ZY", bevel=0.08, segments=1, steps=2)
    for z, y, color in ((-0.38, 0.12, white), (0.38, 0.12, yellow), (0.0, -0.12, navy)):
        q.dome("Volante", color, 0.13, 0.1, pos=(0.13, y, z), rot=(0, 0, -90), segments=6, rings=1)
    capsule_between(m, "Volante", CHROME, (-4.3, 3.7, 0), (-5.0, 3.35, 0), 0.2, segments=6, rings=1, **METAL)

    # o motor, atrás do arco: o bloco, as duas tampas vermelhas em V e as oito cornetas de cromo
    soft(m, "Vulto", navy, (1.9, 2.4, 4.2), (-7.0, 7.0, 0), 0.5, plane="ZY", bevel=0.26, segments=1, steps=2)
    for s in SIDES:
        q = Sub(m, (-7.0, 7.95, s * 2.05), (s * 36, 0, 0))
        soft(q, "Tampa", red, (2.1, 0.75, 1.35), (0, 0, 0), 0.3, plane="ZY", bevel=0.16, segments=1, steps=2)
        for k in (-0.6, 0.0, 0.6):
            q.box("Tampa", CHROME, (0.22, 0.2, 0.95), (k, 0.4, 0), **METAL)
        for z in (0.42, 1.24):
            for x in (-6.45, -7.55):
                q = Sub(m, (x, 8.0, s * z), (s * 9 * (z + 0.3), 0, 0))
                q.lathe("Corneta", CHROME, [(0.24, 0.0), (0.25, 1.15), (0.5, 1.75), (0.22, 1.35)], segments=7, **METAL)

    # as costas, para a praça: a traseira, a turbina, a barra da luz de freio, o difusor e os pneus largos
    out = e.back(red, navy, high=6.1, wide=6.4, deep=2.0, r=1.4)
    q = Sub(m, (out, hub[1], 0), (0, 0, 90))
    q.lathe("Turbo", CHROME, [(2.06, -0.1), (2.06, 0.3), (1.88, 0.56), (1.62, 0.5), (1.52, 0.05)], segments=18, **METAL)
    disc(q, "Turbo", navy, 1.56, (0, 0.1, 0), segments=20)
    for k in range(10):  # as pás de aço, uma em cima da outra, como numa turbina
        b = Sub(m, (hub[0], hub[1], 0), (36 * k, 0, 0), label="Turbina")
        b.prism("Turbina", CHROME, [(-0.2, 0.34), (-0.34, 1.46), (0.3, 1.4), (0.24, 0.34)], 0.1, rot=(0, 52, 0), plane="XY", **METAL)
    m.cylinder("Vulto", navy, 1.1, 0.32, pos=(hub[0] + 0.45, hub[1], 0), axis="X", segments=8)  # o eixo dela
    m.lathe("Turbina", red, [(0.56, -0.1), (0.54, 0.24), (0.3, 0.62), (0.0, 0.76)], pos=hub, rot=(0, 0, 90), segments=10)
    soft(m, "Freio", c(255, 58, 58), (0.24, 0.34, 4.7), (out + 0.0, 5.66, 0), 0.15, plane="ZY", bevel=0.06, segments=1, steps=1, **NEON)
    for s in SIDES:
        slick(m, -7.75, 1.72, s * 4.2, 1.72, 1.8, s, rubber, white, yellow)
        m.add("Paralama", red, shape_fender, lp.place((-7.75, 1.72, s * 4.05)), r=1.86, w=1.7, thick=0.2, a0=12, a1=152, n=8)
        # os tubos da gaiola, do arco até a roda
        m.tube("Gaiola", yellow, curve([(-5.9, 7.9, s * 3.75), (-7.3, 6.7, s * 3.8), (-8.0, 3.7, s * 3.75)], n=3), 0.24, segments=6, cap_rings=1)
    soft(m, "Difusor", navy, (1.5, 1.0, 6.0), (-7.75, 0.6, 0), 0.3, plane="ZY", bevel=0.14, segments=1, steps=2)
    for k in range(5):
        m.prism("Difusor", red, lp.rounded_outline([(-9.1, 0.1), (-7.6, 0.1), (-7.6, 1.05), (-8.6, 1.05)], [0.1, 0.02, 0.02, 0.3], 2), 0.18, pos=(0, 0, -2.1 + 1.05 * k), plane="XY")

    # o aerofólio: as duas hastes, a lâmina de baixo, a de cima com o xadrez e as placas das pontas
    for s in SIDES:
        blade = lp.rounded_outline([(-6.3, 7.9), (-4.95, 7.9), (-5.0, 11.4), (-6.0, 11.4), (-6.15, 9.6)], [0.15, 0.15, 0.3, 0.3, 1.0], 2)
        m.slab("Asa", navy, blade, 0.36, pos=(0, 0, s * 1.95), plane="XY", bevel=0.09, segments=1)
        plate = lp.rounded_outline([(-7.5, 10.4), (-4.5, 10.0), (-3.9, 11.5), (-5.6, 14.05), (-7.7, 14.05)], [0.6, 0.6, 0.6, 0.7, 0.5], 2)
        m.slab("Asa", red, plate, 0.4, pos=(0, 0, s * 5.72), plane="XY", bevel=0.12, segments=1)
        for k, color in ((0.0, yellow), (0.62, white)):
            m.prism("Listra", color, [(-7.4, 11.45 + k), (-4.35, 11.2 + k), (-4.6, 11.55 + k), (-7.4, 11.82 + k)], 0.08, pos=(0, 0, s * 5.95), plane="XY")

    def bow(t, n=8, half=5.6):
        """A lâmina vista de frente: uma fita de altura `t` que sobe nas pontas."""
        zs = [half * (2 * k / n - 1) for k in range(n + 1)]
        return [(z, rise(z) - t / 2) for z in zs] + [(z, rise(z) + t / 2) for z in zs[::-1]]

    def rise(z):
        return 0.014 * z * z
    m.slab("Asa", red, bow(0.5), 2.5, pos=(-5.6, 11.1, 0), rot=(0, 0, 10), plane="ZY", bevel=0.16, segments=1)
    q = Sub(m, (-6.3, 12.6, 0), (0, 0, 24))
    q.slab("Asa", white, bow(1.5), 0.42, plane="ZY", bevel=0.12, segments=1)
    for d in SIDES:
        cells, k = [], 0.6
        for i in range(18):
            for j in range(2):
                if (i + j) % 2 == 0:
                    a, b = -5.4 + k * i, -k + k * j
                    cells.append([(d * 0.225, v + rise(z), z) for z, v in ((a, b), (a, b + k), (a + k, b + k), (a + k, b))])
        tiles(q, "Asa", navy, cells, (d, 0, 0))
    q.tube("Asa", yellow, [(0, 0.82 + rise(z), z) for z in (-5.5, -3.3, -1.1, 1.1, 3.3, 5.5)], 0.2, segments=5, cap_rings=1)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 15


def shape_hoop(bm, profile, segments):
    """Um anel maciço: o corte fechado [(raio, y), ...] girado no eixo Y."""
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / segments), y, -r * math.sin(2 * math.pi * k / segments))) for k in range(segments)] for r, y in profile]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))


def shape_crown(bm, r0, r1, low, high, tines, thick):
    """A coroa: a parede redonda que abre para cima e termina em pontas, com o lado de dentro."""
    n = 4 * tines
    def wall(d):
        rows = [[], [], []]
        for k in range(n):
            a = 2 * math.pi * k / n
            up = (high, (high + low) * 0.36, low, (high + low) * 0.36)[k % 4]
            for row, (r, y) in zip(rows, ((r0 - d, 0.0), (r0 + (r1 - r0) * 0.3 - d, low * 0.6), (r0 + (r1 - r0) * up / high - d, up))):
                row.append(bm.verts.new((r * math.cos(a), y, -r * math.sin(a))))
        return rows
    out, ins = wall(0.0), wall(thick)
    for k in range(n):
        j = (k + 1) % n
        for a, b in zip(out, out[1:]):
            bm.faces.new((a[k], a[j], b[j], b[k]))
        for a, b in zip(ins, ins[1:]):
            bm.faces.new((a[j], a[k], b[k], b[j]))
        bm.faces.new((out[2][k], out[2][j], ins[2][j], ins[2][k]))
        bm.faces.new((out[0][j], out[0][k], ins[0][k], ins[0][j]))


ZIGZAG = [(0.4, 0.0), (0.2, 0.38), (0.58, 0.36), (0.0, 1.0), (0.08, 0.52), (-0.34, 0.54), (-0.4, 0.0)]


def thunder(m, label, color, core, length, w, depth, pos=(0, 0, 0), rot=(0, 0, 0), flip=1):
    """O raio parado no ar: a forma de raio gorda, de beirada chanfrada, do pé (y = 0) até a ponta, e o miolo claro pintado nos dois lados. Ele fica no
    plano YZ e olha para o X. `flip`: -1 é o mesmo raio no espelho."""
    q = Sub(m, pos, rot)
    q.slab(label, color, [(flip * z * w, length * t) for z, t in ZIGZAG][::flip], depth, plane="ZY", bevel=min(0.15, w * 0.09), segments=1)
    if core is not None:
        a, b, h, d, f, g, i = [(flip * w * z, length * t) for z, t in ((0.2, 0.09), (0.03, 0.44), (0.36, 0.43), (0.09, 0.8), (0.17, 0.46), (-0.18, 0.47), (-0.22, 0.09))]
        for t in SIDES:
            tiles(q, label, core, [[(t * (depth / 2 + 0.02), y, z) for z, y in cell] for cell in ((a, b, g, i), (b, f, g), (b, h, f), (h, d, f))], (t, 0, 0), **NEON)


def vein(m, label, color, points, way, w=0.13, **mat):
    """O veio de ouro do mármore: a linha quebrada pintada na pedra, mais fina na ponta. `way`: para onde a face olha."""
    n, cells, row = lp.Vector(way), [], []
    pts = [lp.Vector(q) for q in points]
    for k, q in enumerate(pts):
        a, b = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
        side = (b - a).cross(n).normalized() * (w / 2 * (1.0 if k in (0, 1) else 0.75) if k < len(pts) - 1 else 0.02)
        row.append((tuple(q + side), tuple(q - side)))
    for (a, b), (d, e) in zip(row, row[1:]):
        cells.append((a, b, e, d))
    tiles(m, label, color, cells, way, **mat)


def trovao():
    """O portal final, a maior das quinze: as duas colunas de mármore negro com veio de ouro e, afundado no pedestal, o anel duplo gigante, o de ouro e o de cristal,
    que giram ao contrário um do outro. Dentro deles o redemoinho roxo de vidro, com a coroa saindo do meio; em volta, os raios de ouro e roxo abertos em leque. Os corrimãos são duas bobinas: o mármore com o fio de ouro
    enrolado, que nasce de uma pedra roxa. Para a praça, o raio de ouro no medalhão. É a mais alta de todas."""
    black, night, gold, violet = c(44, 36, 66), c(22, 18, 38), c(255, 196, 44), c(150, 62, 255)
    pale, light = c(222, 190, 255), c(255, 240, 170)
    ring, crown = (-6.95, 12.2, 0), (-6.95, 11.2, 0)
    e = Tema(15, movers={"AnelFora": (ring, (1, 0, 0)), "AnelDentro": (ring, (-1, 0, 0)), "Portal": (ring, (1, 0, 0)), "Coroa": (crown, (0, 1, 0))}, hides=("Fogo",),
             keep=("Raio", "AnelFora", "AnelDentro", "Portal", "Coluna", "Medalha"), far=3440)
    m = e.m
    e.deck(black, night, gold, gold, rail_mat=METAL)
    e.arch(black, [(4.3, 0.0, 0.34), (4.3, 6.35, 0.25), (5.0, 6.8, 0.3), (5.0, 8.15, 0.45), (3.3, 8.4, 1.0)], steps=2, bevel=0.2, segments=1)
    e.hollow(night)
    e.screen(night, gold, **METAL)
    e.motor(black, gold, vent_mat=METAL)
    e.skirt(black)

    # a cornija: o fio de ouro que dá a volta no alto, o brilhante no meio e, nos cantos, a bobina de ouro com a bola roxa
    rim = lp.rounded_outline([(BACK - 0.02, -5.02), (FRONT + 0.02, -5.02), (FRONT + 0.02, 5.02), (BACK - 0.02, 5.02)], 0.2, 2)
    m.loop("Fio", gold, [(x, 8.02, z) for x, z in rim], 0.13, normal=(0, 1, 0), segments=5, **METAL)
    q = Sub(m, (FRONT + 0.05, 7.66, 0), (0, 0, -90))
    q.lathe("Fio", gold, [(0.66, 0.0), (0.6, 0.2), (0.44, 0.26)], segments=8, **METAL)
    q.lathe("Pedra", violet, [(0.48, 0.2), (0.32, 0.46), (0.0, 0.5)], segments=8)
    for s in SIDES:
        m.lathe("Fio", gold, [(0.72, 0.0), (0.72, 0.22), (0.4, 0.34), (0.62, 0.5), (0.36, 0.66), (0.54, 0.82), (0.32, 0.96), (0.46, 1.12), (0.3, 1.2)], pos=(-5.35, 8.2, s * 4.12), segments=10, **METAL)
        m.sphere("Bola", violet, 0.66, pos=(-5.35, 9.85, s * 4.12), segments=8, rings=5)

    # as quatro colunas, duas na frente e duas para a praça: a base e o capitel de ouro, o fuste com as caneluras
    flute = [((0.68 if k % 2 else 0.52) * math.cos(math.pi * k / 6), (0.68 if k % 2 else 0.52) * math.sin(math.pi * k / 6)) for k in range(12)]
    for s in SIDES:
        for x, z in ((FRONT + 0.2, s * 3.45), (-7.15, s * 4.0)):
            m.prism("Coluna", black, flute, 5.2, pos=(x, 3.7, z), plane="XZ")
            m.lathe("Fio", gold, [(0.9, 0.0), (0.9, 0.62), (0.74, 0.8), (0.82, 0.95), (0.74, 1.12), (0.5, 1.14)], pos=(x, 0.1, z), segments=12, **METAL)
            m.lathe("Fio", gold, [(0.5, 0.0), (0.7, 0.04), (0.74, 0.18), (0.66, 0.3), (0.72, 0.52), (0.98, 0.86), (0.98, 1.06), (0.5, 1.06)], pos=(x, 5.85, z), segments=12, **METAL)
        # os veios de ouro no lado
        vein(m, "Veio", gold, [(-4.8, 5.9, s * 4.32), (-5.5, 5.0, s * 4.32), (-5.15, 4.1, s * 4.32), (-5.75, 3.0, s * 4.32), (-5.4, 2.0, s * 4.32)], (0, 0, s), **METAL)
        vein(m, "Veio", gold, [(-5.5, 5.0, s * 4.32), (-5.85, 4.5, s * 4.32), (-5.8, 4.0, s * 4.32)], (0, 0, s), w=0.1, **METAL)
        # o raio que corre na saia
        run = [(4.0 - 0.82 * k, 0.5 + (0.17 if k % 2 else -0.15), s * 4.07) for k in range(11)]
        vein(m, "Veio", gold, run, (0, 0, s), w=0.2, **METAL)

    # os corrimãos: a bobina, que nasce da pedra roxa presa nas quatro garras de ouro
    line = [(3.7, 2.3), (3.0, 2.8), (1.6, 3.42), (-0.6, 4.02), (-2.8, 4.7), (-5.0, 5.5)]
    high, way = e.rails(black, line, r=0.46, segments=8, n=1)
    for s in SIDES:
        coil = []
        for k in range(49):
            x = 2.3 - 5.8 * k / 48
            t, a = lp.Vector(way(x)).normalized(), 2 * math.pi * 6 * k / 48
            up = lp.Vector((-t.y, t.x, 0))
            coil.append(tuple(lp.Vector((x, high(x), s * RAIL)) + up * (0.5 * math.cos(a)) + lp.Vector((0, 0, s * 0.5 * math.sin(a)))))
        m.sweep("Fio", gold, coil, 0.13, segments=3, caps=False, **METAL)
        for x in (2.45, -3.62):
            band(m, "Fio", gold, (x, high(x), s * RAIL), way(x), 0.46, 0.4, thick=0.2, segments=10, kind="step", **METAL)
        soft(m, "Sapata", black, (2.1, 0.8, 1.7), (4.0, 0.39, s * RAIL), 0.4, plane="XZ", bevel=0.16, segments=1, steps=2)
        m.lathe("Fio", gold, [(0.86, 0.0), (0.86, 0.16), (0.6, 0.3), (0.42, 0.55), (0.56, 0.85), (0.8, 1.08), (0.7, 1.12)], pos=(4.0, 0.76, s * RAIL), segments=10, **METAL)
        m.sphere("Pedra", violet, 0.86, pos=(4.0, 2.42, s * RAIL), segments=8, rings=5)
        m.sphere("Vulto", violet, 0.84, pos=(4.0, 2.42, s * RAIL), segments=6, rings=3)  # de longe fica o miolo dela
        for k in range(4):
            a = math.radians(45 + 90 * k)
            p = [(4.0 + r * math.cos(a), y, s * RAIL + r * math.sin(a)) for r, y in ((0.6, 1.62), (0.93, 2.1), (0.86, 2.72), (0.6, 3.1))]
            flame(m, "Fio", gold, p, 0.17, thick=0.12, up=(math.cos(a), 0.3, math.sin(a)), shape=((0.0, 1.0), (0.5, 0.9), (1.0, 0.0)), n=2, **METAL)

    # o anel de ouro com as pedras e o anel de cristal com os cravos. O de fora entra no pedestal por duas bocas de ouro, como a roda de um portal
    q = Sub(m, ring, (0, 0, -90), label="AnelFora")
    q.add("AnelFora", gold, shape_hoop, None, "Metal", profile=[(4.08, 0.0), (4.24, -0.46), (4.74, -0.46), (4.92, 0.0), (4.74, 0.46), (4.24, 0.46)], segments=24)
    for k in range(12):
        a = 2 * math.pi * k / 12
        q.lathe("AnelFora", violet, [(0.0, -0.84), (0.42, 0.0), (0.0, 0.84)], pos=(4.49 * math.cos(a), 0, 4.49 * math.sin(a)), segments=5)
    q = Sub(m, ring, (0, 0, -90), label="AnelDentro")
    q.add("AnelDentro", violet, shape_hoop, None, profile=[(3.0, 0.0), (3.3, -0.38), (3.66, 0.0), (3.3, 0.38)], segments=20)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        q.box("AnelDentro", gold, (0.8, 0.88, 0.36), (3.33 * math.cos(a), 0, 3.33 * math.sin(a)), rot=(0, -math.degrees(a), 0), **METAL)
    block = lp.rounded_outline([(-4.5, 6.9), (4.5, 6.9), (3.7, 8.4), (-3.7, 8.4)], [0.2, 0.2, 0.3, 0.3], 1)
    m.slab("Costas", black, block, 2.2, pos=(ring[0], 0, 0), plane="ZY", bevel=0.14, segments=1)
    for s in SIDES:
        soft(m, "Fio", gold, (2.0, 0.5, 2.3), (ring[0], 8.36, s * 2.35), 0.24, plane="XZ", bevel=0.12, segments=1, steps=1, **METAL)

    # o redemoinho: o disco de vidro roxo e os quatro braços claros, dos dois lados
    q = Sub(m, ring, (0, 0, -90), label="Portal")
    q.cylinder("Portal", c(96, 34, 200), 0.1, 3.12, segments=20, material="Glass")
    q = Sub(m, ring, label="Portal")
    for d in SIDES:
        cells = []
        for arm in range(4):
            row = []
            for k in range(6):
                f = k / 5
                a, w = math.pi / 2 * arm + 2.3 * f, 0.3 * (1 - f) + 0.04
                row.append([(d * 0.075, (0.7 + 2.25 * f) * math.cos(a + g * w), (0.7 + 2.25 * f) * math.sin(a + g * w)) for g in SIDES])
            cells += [(a, b, e_, c_) for (a, b), (c_, e_) in zip(row, row[1:])]
        tiles(q, "Portal", pale, cells, (d, 0, 0))

    # a coroa que sai do meio do redemoinho
    q = Sub(m, crown, label="Coroa")
    q.add("Coroa", gold, shape_crown, None, "Metal", r0=1.5, r1=2.05, low=0.95, high=2.3, tines=6, thick=0.24)
    q.torus("Coroa", gold, 1.56, 0.22, pos=(0, 0.03, 0), segments=12, tube_segments=4, **METAL)
    q.lathe("Coroa", violet, [(1.4, 0.15), (1.36, 0.85), (0.76, 1.5), (0.0, 1.6)], segments=8)
    for k in range(6):
        a = math.radians(60 * k)
        q.sphere("Coroa", pale, 0.31, pos=(2.08 * math.cos(a), 2.48, -2.08 * math.sin(a)), segments=4, rings=3)
        a += math.radians(30)
        q.lathe("Coroa", violet, [(0.27, 0.0), (0.0, 0.22)], pos=(1.6 * math.cos(a), 0.55, -1.6 * math.sin(a)), rot=(0, math.degrees(a), -90), segments=4)

    # os raios em leque, em volta do anel: o do meio é o ponto mais alto das quinze
    for t, color, length, w in ((0, gold, 3.2, 2.5), (27, violet, 3.1, 2.0), (52, gold, 3.9, 2.4), (77, violet, 3.4, 2.1), (101, gold, 3.4, 2.1)):
        for s in SIDES if t else (1,):
            a = math.radians(s * t)
            thunder(m, "Raio", color, pale if color == violet else light, length, w, 0.7, (ring[0], ring[1] + 4.2 * math.cos(a), 4.2 * math.sin(a)), (s * t, 0, 0), s)
    # as faíscas que saltam das bolas roxas para o anel quando alguém corre
    for s in SIDES:
        m.sweep("Fogo", pale, [(-5.6, 10.3, s * 4.1), (-5.85, 10.75, s * 4.65), (-6.15, 10.8, s * 4.2), (-6.4, 11.3, s * 4.9), (-6.7, 11.4, s * 4.7)], 0.1, segments=4, **NEON)

    # as costas, para a praça: o medalhão com o raio
    out = e.back(black, high=6.5, wide=7.0, deep=1.5, r=0.6)
    soft(m, "Costas", black, (2.4, 0.9, 10.0), (-6.95, 7.3, 0), 0.4, plane="XZ", bevel=0.14, segments=1, steps=2)
    q = Sub(m, (out, 3.75, 0), (0, 0, 90))
    q.lathe("Fio", gold, [(2.62, -0.1), (2.62, 0.2), (2.44, 0.42), (2.2, 0.38), (2.1, 0.06)], segments=22, **METAL)
    disc(q, "Medalha", violet, 2.15, (0, 0.1, 0), segments=22)
    for k in range(8):
        a = math.radians(45 * k + 22.5)
        q.lathe("Fio", gold, [(0.17, 0.3), (0.12, 0.52), (0.0, 0.56)], pos=(2.4 * math.cos(a), 0, 2.4 * math.sin(a)), segments=6, **METAL)
    thunder(m, "Medalha", gold, light, 4.0, 2.3, 0.5, (out - 0.28, 5.75, 0), (180, 0, 0))
    for s in SIDES:
        vein(m, "Veio", gold, [(out - 0.02, 6.6, s * 2.3), (out - 0.02, 6.1, s * 2.75), (out - 0.02, 5.6, s * 2.6), (out - 0.02, 5.0, s * 3.0)], (-1, 0, 0), **METAL)
        vein(m, "Veio", gold, [(out - 0.02, 0.8, s * 2.4), (out - 0.02, 1.4, s * 2.85), (out - 0.02, 2.0, s * 2.7), (out - 0.02, 2.6, s * 3.05)], (-1, 0, 0), **METAL)
    return e.done()


ALL = {1: ferro_velho, 2: academia, 3: turbo, 15: trovao}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
