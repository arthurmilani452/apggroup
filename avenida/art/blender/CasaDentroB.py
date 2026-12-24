"""
CasaDentroB: a casa por dentro (Shared/HomeLayout), os níveis 3 e 4 e as peças que valem para todos:
  PedestalTrofeu   o pedestal dos três troféus que mais valem (HomeLayout.Heroes), com a redoma, a plaquinha e o aro de luz
  PilhaGrana1 a 3  as pilhas de dinheiro em volta do cofre (HomeLayout.Piles), da sacola de mercado à bacia transbordando
  CasaDentro3      o SOBRADO DO CHEFE
  CasaDentro4      a MANSÃO DO PATRÃO
Os salões ficam no frame do HomeLayout: a Pivot no meio do vão da porta, no piso; a sala vai para -Z; Y para cima. O pedestal e as pilhas têm a Pivot
no chão, no meio, e a frente em +Z (a mesma da Estante).

Os nomes que a tela lê (StarterPlayerScripts, a casa por dentro):
  Gira_<nome>     roda em volta do centro da peça, no eixo Y (Girax_ e Giraz_: nos outros eixos)
  Balanca_<nome>  balança pendurada pelo topo da caixa da peça
  Pisca_<nome>    acende e apaga
  Luz_<cor>_<n>   a lâmpada de verdade: Neon com uma PointLight no centro (até 8 por nível)
  Vidro_          transparente
  Frente_<nome>   a parede da porta (z > -1,2): some quando a câmera recua para trás dela, como casinha de boneca
Uma malha só por coisa que se mexe, com o centro (ou o topo) no lugar certo: é a caixa da MeshPart que o jogo usa.

Rodar: python3 avenida/art/blender/build_all.py CasaDentroB
"""
import contextlib
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

PEDESTAL_TRIS = 700
PILHA_TRIS = 500
SALAO_TRIS = 20000  # o salão inteiro com o mundo do lado de fora: só um aparece por vez, e só para quem está dentro

c = lp.rgb
NEON, METAL, GLASS, MARBLE, FABRIC = (dict(material=k) for k in ("Neon", "Metal", "Glass", "Marble", "Fabric"))
MOVES = ("Gira", "Balanca", "Pisca", "Luz_", "Frente")

WHITE, CREAM, INK = c(250, 248, 242), c(255, 240, 210), c(36, 32, 46)
GOLD, GOLD_DARK, GOLD_LIGHT = c(255, 200, 62), c(206, 142, 34), c(255, 236, 150)
BILL, BILL_DEEP, PALE, BAND = c(74, 200, 96), c(34, 142, 70), c(206, 248, 190), c(255, 236, 170)
RED, WINE = c(226, 48, 56), c(146, 22, 48)


class Cena(lp.Model):
    """O Model com um frame dentro do outro (`em`); o que tem nome de coisa que se mexe vira malha só dele."""

    def __init__(self, name, limit, view):
        super().__init__(name, limit=limit, view=view)
        self.base = Matrix.Identity(4)

    def add(self, label, color, builder, matrix=None, material="", **kw):
        if label.startswith(MOVES) and label not in self.own:
            self.separate(label)
        super().add(label, color, builder, self.base if matrix is None else self.base @ matrix, material, **kw)

    @contextlib.contextmanager
    def em(self, pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
        old = self.base
        self.base = old @ lp.place(pos, rot, scale)
        yield self
        self.base = old

    # ---- faces soltas, só de um lado (parede, piso, teto, céu: o Roblox só desenha a frente)

    def cru(self, label, color, polys, toward, weld=1e-3, **mat):
        """Os polígonos de `polys`, cada um virado para `toward`: uma direção (x, y, z) ou uma função do meio dele que devolve a direção."""
        if label.startswith(MOVES) and label not in self.own:
            self.separate(label)
        turn = self.base.to_3x3()
        bm = bmesh.new()
        for poly in polys:
            pts = [Vector(p) for p in poly]
            normal = sum((p.cross(q) for p, q in zip(pts, pts[1:] + pts[:1])), Vector())
            want = Vector(toward(sum(pts, Vector()) / len(pts)) if callable(toward) else toward)
            if normal.dot(want) < 0:
                pts.reverse()
            bm.faces.new([bm.verts.new(self.base @ p) for p in pts])
        if turn.determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        if weld:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
        mesh = bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        self.join(label, color, mat.get("material", ""), mesh)

    def fita(self, label, color, a, b, toward, **mat):
        """A tira entre duas linhas de pontos."""
        self.cru(label, color, [[a[k], a[k + 1], b[k + 1], b[k]] for k in range(len(a) - 1)], toward, **mat)

    def disco(self, label, color, pos, r, n=16, u=(1, 0, 0), v=(0, 0, 1), toward=(0, 1, 0), start=0.0, **mat):
        """O polígono de n lados no plano u, v (padrão: deitado, olhando para cima)."""
        o, u, v = Vector(pos), Vector(u), Vector(v)
        self.cru(label, color, [[tuple(o + r * (math.cos(start + 2 * math.pi * k / n) * u + math.sin(start + 2 * math.pi * k / n) * v)) for k in range(n)]],
                 toward, weld=0, **mat)

    def anel(self, label, color, pos, r0, r1, n=20, a0=0.0, a1=360.0, y=0.0, toward=(0, 1, 0), **mat):
        """A faixa deitada entre dois raios (o desenho do piso)."""
        ang = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
        line = [[(pos[0] + r * math.cos(a), pos[1] + y, pos[2] + r * math.sin(a)) for a in ang] for r in (r0, r1)]
        self.fita(label, color, line[0], line[1], toward, **mat)

    # ---- blocos de canto redondo

    def rb(self, label, color, size, pos=(0, 0, 0), r=0.1, rot=(0, 0, 0), seg=1, **mat):
        """A caixa de quinas arredondadas (44 triângulos com seg 1)."""
        self.box(label, color, size, pos=pos, rot=rot, bevel=min(r, 0.46 * min(size)), segments=seg, **mat)

    def barra(self, label, color, size, pos=(0, 0, 0), r=0.1, rot=(0, 0, 0), axis="Z", **mat):
        """O bloco comprido de seção chanfrada (28 triângulos): o maço, a viga, a prateleira."""
        w, h, d = size
        u, v, depth, plane = {"Z": (w, h, d, "XY"), "X": (d, h, w, "ZY"), "Y": (w, d, h, "XZ")}[axis]
        r = min(r, 0.45 * u, 0.45 * v)
        a, b = u / 2, v / 2
        self.prism(label, color, [(-a + r, -b), (a - r, -b), (a, -b + r), (a, b - r), (a - r, b), (-a + r, b), (-a, b - r), (-a, -b + r)], depth, pos=pos,
                   rot=rot, plane=plane, **mat)

    def mole(self, label, color, size, pos=(0, 0, 0), r=0.3, bevel=0.12, rot=(0, 0, 0), plane="XY", steps=3, seg=2, **mat):
        """O bloco gordinho: contorno redondo no plano pedido e a beirada arredondada (almofada, tampo, moldura)."""
        axes = {"XY": (0, 1, 2), "ZY": (2, 1, 0), "XZ": (0, 2, 1)}[plane]
        a, b, depth = size[axes[0]] / 2, size[axes[1]] / 2, size[axes[2]]
        r = min(r, a * 0.96, b * 0.96)
        self.slab(label, color, lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], r, steps), depth, pos=pos, rot=rot, plane=plane,
                  bevel=min(bevel, depth * 0.45, r * 0.9), segments=seg, **mat)

    # ---- dinheiro

    def maco(self, pos, turn=0.0, w=1.5, d=0.8, h=0.42, tilt=0.0):
        """O maço de notas com a cinta de papel (40 triângulos). pos: o meio do fundo."""
        with self.em((pos[0], pos[1] + h / 2, pos[2]), (tilt, turn, 0)):
            self.barra("Maco", BILL, (w, h, d), r=0.09, axis="X")
            self.box("Cinta", BAND, (w * 0.26, h + 0.05, d + 0.05))

    def lingote(self, pos, turn=0.0, w=1.3, d=0.56, h=0.4, color=GOLD):
        """A barra de ouro, mais larga embaixo (12 triângulos)."""
        a, b = d / 2, d / 2 * 0.68
        with self.em((pos[0], pos[1] + h / 2, pos[2]), (0, turn, 0)):
            self.prism("Barra", color, [(-a, -h / 2), (a, -h / 2), (b, h / 2), (-b, h / 2)], w, plane="ZY")

    def nota(self, pos, rot, w=1.3, d=0.66, color=BILL):
        """A nota solta: a chapinha verde com a moldura clara."""
        with self.em(pos, rot):
            self.box("Nota", color, (w, 0.05, d))
            self.box("Borda", PALE, (w * 0.42, 0.08, d * 0.46))

    def moeda(self, pos, rot=(0, 0, 0), r=0.34, h=0.12, seg=10):
        self.cylinder("Moeda", GOLD, h, r, pos=pos, rot=rot, segments=seg)

    def saco(self, pos, r, color, tie, turn=0.0, seg=10, squash=0.9):
        """O saco gordo amarrado, com a máscara de ladrão na barriga (a nossa, no lugar do cifrão de sempre)."""
        with self.em(pos, (0, turn, 0)):
            self.lathe("Saco", color, [(0.66 * r, 0.0), (0.98 * r, 0.2 * r), (r, 0.72 * r), (0.72 * r, 1.26 * r), (0.26 * r, 1.56 * r), (0.52 * r, 1.98 * r)],
                       scale=(1, 1, squash), segments=seg)
            self.cylinder("Laco", tie, 0.16 * r, 0.34 * r, pos=(0, 1.56 * r, 0), segments=8)
            mask = [(-0.5, 0.12), (-0.24, 0.2), (0.0, 0.1), (0.24, 0.2), (0.5, 0.12), (0.4, -0.16), (0.14, -0.14), (0.0, -0.02), (-0.14, -0.14), (-0.4, -0.16)]
            with self.em((0, 0.78 * r, squash * 0.965 * r), (-8, 0, 0)):
                self.prism("Mascara", INK, [(x * r, y * r) for x, y in mask], 0.14 * r, plane="XY")
                for x in (-0.23, 0.23):
                    self.box("Olho", WHITE, (0.17 * r, 0.1 * r, 0.05 * r), pos=(x * r, 0.03 * r, 0.08 * r))


# ---------------------------------------------------------------------------
# B: o pedestal e as pilhas
# ---------------------------------------------------------------------------

def pedestal():
    """O tampo em y = 3,2 (HomeLayout.Heroes.Top); a redoma vai até 6,5, com 1,3 de raio livre por dentro."""
    m = Cena("PedestalTrofeu", PEDESTAL_TRIS, (0.7, 0.45, 1.3))
    m.lathe("Coluna", WHITE, [(1.58, 0.0), (1.72, 0.14), (1.72, 0.36), (1.16, 0.62), (0.98, 1.3), (1.04, 2.2), (1.5, 2.7), (1.66, 2.84), (1.66, 3.14)], segments=14, **MARBLE)
    for y, r in ((0.5, 1.5), (2.62, 1.52)):
        m.cylinder("Friso", GOLD, 0.16, r, pos=(0, y, 0), segments=14)
    m.cylinder("Neon", c(255, 214, 96), 0.1, 1.72, pos=(0, 3.0, 0), segments=14, **NEON)
    m.cylinder("Almofada", c(124, 40, 170), 0.12, 1.4, pos=(0, 3.14, 0), segments=10, **FABRIC)
    m.lathe("Vidro", c(196, 236, 255), [(1.38, 3.2), (1.38, 5.0), (1.14, 5.8), (0.6, 6.3), (0.0, 6.46)], segments=14, **GLASS)
    m.dome("Friso", GOLD, 0.2, 0.32, pos=(0, 6.4, 0), segments=8, rings=2)
    with m.em((0, 1.62, 1.12), (-12, 0, 0)):  # a plaquinha: a moldura de ouro, a chapa escura, a estrela e o risco do nome
        m.rb("Friso", GOLD, (1.5, 0.92, 0.2), r=0.08)
        m.box("Placa", INK, (1.28, 0.7, 0.24))
        star = [((0.2 if k % 2 == 0 else 0.09) * math.sin(math.pi * k / 5), (0.2 if k % 2 == 0 else 0.09) * math.cos(math.pi * k / 5)) for k in range(10)][::-1]
        m.prism("Friso", GOLD, star, 0.08, pos=(0, 0.1, 0.14), plane="XY")
        m.box("Friso", GOLD, (0.86, 0.08, 0.06), pos=(0, -0.22, 0.12))
    m.pivot()
    return m


def pilha1():
    """A primeira féria: a sacola de mercado estufada de notas, uns maços e o troco."""
    m = Cena("PilhaGrana1", PILHA_TRIS, (0.7, 0.7, 1.3))
    for x, y, z, turn in ((-0.95, 0, 0.55, 14), (0.45, 0, 0.75, -10), (-0.3, 0.42, 0.62, 4), (1.15, 0, -0.35, 74)):
        m.maco((x, y, z), turn)
    bag, stripe = c(255, 252, 246), c(238, 74, 64)
    with m.em((-0.1, 0, -0.5), (0, -8, 0)):
        prof = [(0.62, 0.0), (0.86, 0.16), (0.92, 0.7), (0.74, 1.18), (0.84, 1.4)]
        m.lathe("Sacola", bag, prof, scale=(1.05, 1, 0.74), segments=10)
        m.cylinder("Listra", stripe, 0.2, 0.93, pos=(0, 0.62, 0), segments=10)
        for x in (-0.62, 0.62):  # as alças
            m.sweep("Sacola", bag, [(x - 0.16, 1.3, 0), (x - 0.13, 1.72, 0), (x + 0.13, 1.72, 0), (x + 0.16, 1.3, 0)], 0.06, segments=4)
        for x, z, tilt, turn in ((-0.34, 0.1, 68, 20), (0.1, -0.12, 80, -24), (0.4, 0.14, 62, 40)):
            m.nota((x, 1.5, z), (tilt, turn, 18 * x))
    m.moeda((0.55, 0.07, 1.5), seg=9)
    m.moeda((0.95, 0.12, 1.34), (24, 0, 16), seg=9)
    m.pivot()
    return m


def pilha2():
    """O serviço rendeu: o saco amarrado, a escadinha de maços e as primeiras barras."""
    m = Cena("PilhaGrana2", PILHA_TRIS, (0.7, 0.7, 1.3))
    m.saco((-0.35, 0, -0.55), 1.16, c(232, 176, 104), RED, turn=10)
    for x, y, z, turn in ((1.05, 0, -0.5, 86), (1.02, 0.42, -0.44, 80), (1.06, 0.84, -0.5, 95), (-1.05, 0, 0.98, 12)):
        m.maco((x, y, z), turn)
    for x, y, z, turn in ((0.2, 0, 1.0, 0), (0.24, 0, 1.6, 4), (0.22, 0.4, 1.3, -6)):
        m.lingote((x, y, z), turn)
    m.moeda((1.3, 0.07, 1.2))
    m.moeda((-0.98, 0.49, 0.98), (4, 0, 6))
    m.pivot()
    return m


def pilha3():
    """Tem de guardar em algum lugar: a bacia de alumínio transbordando, o saco grande atrás e a pirâmide de barras."""
    m = Cena("PilhaGrana3", PILHA_TRIS, (0.7, 0.7, 1.3))
    m.saco((0.15, 0, -0.72), 1.5, c(112, 74, 190), GOLD, turn=16)
    with m.em((-0.74, 0, 0.8)):
        m.lathe("Bacia", c(206, 214, 226), [(0.72, 0.0), (1.02, 0.5), (1.14, 0.54), (1.12, 0.64), (0.96, 0.6)], segments=11, **METAL)
        m.dome("Maco", BILL, 0.98, 0.56, pos=(0, 0.56, 0), segments=8, rings=2)
        for a, q, tilt in ((20, 0.56, 44), (120, 0.5, 40), (255, 0.5, 42)):
            x, z = q * math.sin(math.radians(a)), q * math.cos(math.radians(a))
            m.nota((x, 1.18 - 0.42 * q, z), (tilt * math.cos(math.radians(a)), a * 0.7, -tilt * math.sin(math.radians(a))), w=0.95, d=0.5)
    for x, y, z in ((1.12, 0, 0.55), (1.12, 0, 1.12), (1.12, 0, 1.69), (1.12, 0.4, 0.84), (1.12, 0.4, 1.4), (1.12, 0.8, 1.12)):
        m.lingote((x, y, z))
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# o que os dois salões dividem
# ---------------------------------------------------------------------------

X0, X1, Z0, H = -26.0, 26.0, -44.0, 20.0  # HomeLayout.Room (Z1 = 0)
TETO, PISO = (0, -1, 0), (0, 1, 0)


def mix(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def ramp(stops, x):
    """A cor em x numa lista de (x, cor)."""
    for (xa, a), (xb, b) in zip(stops, stops[1:]):
        if x <= xb:
            return mix(a, b, max(0.0, (x - xa) / (xb - xa)))
    return stops[-1][1]


def arco(u, r, base, spring, n=12):
    """O contorno (u, v) do vão de arco redondo, do pé esquerdo ao pé direito."""
    return [(u - r, base)] + [(u - r * math.cos(math.pi * k / n), spring + r * math.sin(math.pi * k / n)) for k in range(n + 1)] + [(u + r, base)]


def reto(u, r, base, top):
    return [(u - r, base), (u - r, top), (u + r, top), (u + r, base)]


def parede(m, label, color, u0, u1, v0, v1, vaos, to3, toward, thick=1.2, reveal=None, **mat):
    """A parede com vãos (contornos de `arco` ou `reto`, da esquerda para a direita), só a face de dentro, e a espessura de cada vão. to3(u, v, w) põe no
    lugar: w é o quanto entra na parede."""
    polys, left, seams = [], u0, []
    for vao in vaos:
        a, b = vao[0][0], vao[-1][0]
        polys.append([(left, v0), (a, v0), (a, vao[0][1]), (a, vao[1][1]), (a, v1), (left, v1)] + list(reversed(seams)))
        seams = [(b, vao[-1][1]), (b, vao[-2][1])]
        if vao[0][1] > v0:
            polys.append([(a, v0), (b, v0), (b, vao[-1][1]), (a, vao[0][1])])
        top = vao[1:-1]
        polys += [[p, q, (q[0], v1), (p[0], v1)] for p, q in zip(top, top[1:]) if q[0] - p[0] > 1e-6]
        left = b
        if thick:
            ring = vao + ([vao[0]] if vao[0][1] > v0 else [])
            mid = (sum(p[0] for p in vao) / len(vao), sum(p[1] for p in vao) / len(vao))
            for p, q in zip(ring, ring[1:]):
                quad = [to3(*p, 0), to3(*q, 0), to3(*q, thick), to3(*p, thick)]
                half = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                inward = Vector(to3(*mid, 0)) - Vector(to3(*half, 0))
                m.cru(label, reveal or color, [quad], inward, **mat)
    polys.append([(left, v0), (u1, v0), (u1, v1), (left, v1)] + list(reversed(seams)))
    polys = [[p for k, p in enumerate(poly) if p != poly[k - 1]] for poly in polys]
    m.cru(label, color, [[to3(u, v, 0) for u, v in poly] for poly in polys], toward, **mat)


FUNDO = (lambda u, v, w: (u, v, Z0 - w), (0, 0, 1))  # a parede do cofre
ESQUERDA = (lambda u, v, w: (X0 - w, v, -u), (1, 0, 0))  # u = -z
DIREITA = (lambda u, v, w: (X1 + w, v, -u), (-1, 0, 0))
FRENTE = (lambda u, v, w: (u, v, w), (0, 0, -1))  # a parede da porta (as peças dela levam Frente_)


# ---- o mundo lá fora: o centro fica no meio da parede do cofre e o azimute 0 olha para -Z

LA = (0.0, Z0)


def fora(az, r, y=0.0):
    a = math.radians(az)
    return (LA[0] + r * math.sin(a), y, LA[1] - r * math.cos(a))


def ceu(m, stops, cuts, raio=64.0, y=2.0, n=18, lado=93.0):
    """O céu pintado: meia cúpula em faixas de cor, da linha do horizonte ao alto. stops: (graus, cor); cuts: onde cada faixa começa."""
    def p(az, el):
        e = math.radians(el)
        x, _, z = fora(az, raio * math.cos(e))
        return (x, y + raio * math.sin(e), z)
    az = [-lado + 2 * lado * k / n for k in range(n + 1)]
    for e0, e1 in zip(cuts, cuts[1:] + [90.0]):
        m.fita("Ceu", ramp(stops, (e0 + min(e1, e0 + 12)) / 2), [p(a, e0) for a in az], [p(a, e1) for a in az],
               lambda q: Vector((LA[0], y, LA[1])) - q, **NEON)
    return p


def estrelas(m, p, seed, n, label, color, lo=22, hi=74, size=(0.22, 0.5)):
    """Os losangos das estrelas, encostados na cúpula."""
    rng, polys = random.Random(seed), []
    for _ in range(n):
        az, el, s = rng.uniform(-84, 84), lo + (hi - lo) * rng.random() ** 1.5, rng.uniform(*size)
        o = Vector(p(az, el))
        back = (Vector((LA[0], 2, LA[1])) - o).normalized()
        o += back * 0.9
        u = back.cross(Vector((0, 1, 0))).normalized()
        v = u.cross(back)
        polys.append([tuple(o + s * a * u + s * 1.5 * b * v) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))])
    m.cru(label, color, polys, lambda q: Vector((LA[0], 2, LA[1])) - q, weld=0, **NEON)


def lua(m, p, az, el, r, color, halo, spots):
    """A lua cheia com o halo e as manchas."""
    o = Vector(p(az, el))
    back = (Vector((LA[0], 2, LA[1])) - o).normalized()
    u = back.cross(Vector((0, 1, 0))).normalized()
    v = u.cross(back)
    for k, (q, tone) in enumerate(halo):
        m.disco("Lua", tone, o + back * (0.8 + 0.25 * k), r * q, 24, u, v, back, **NEON)
    m.disco("Lua", color, o + back * 1.6, r, 24, u, v, back, **NEON)
    for x, y, q, tone in spots:
        m.disco("Lua", tone, o + back * 1.8 + r * (x * u + y * v), r * q, 10, u, v, back, **NEON)


def relevo(az, r, alto=20.0, pe=-4.0):
    """A altura do morro da cidade: sobe para longe, como um palco inclinado (é o que mostra a avenida inteira de dentro da sala)."""
    t = max(0.0, (r - 24) / 40)
    return pe + alto * t ** 1.1 + 1.1 * t * math.sin(az * 0.09 + 0.6) + 0.7 * t * math.sin(az * 0.21)


def morro(m, tons, alto=20.0, pe=-4.0, r0=24.0, r1=63.6, n=16):
    rings = [r0 + (r1 - r0) * k / len(tons) for k in range(len(tons) + 1)]
    az = [-93 + 186 * k / n for k in range(n + 1)]
    for (ra, rb), tone in zip(zip(rings, rings[1:]), tons):
        m.fita("Morro", tone, [fora(a, ra, relevo(a, ra, alto, pe)) for a in az], [fora(a, rb, relevo(a, rb, alto, pe)) for a in az], PISO, **NEON)


def suave(points, steps=4):
    """A curva que passa pelos pontos (Catmull-Rom)."""
    out = []
    for k in range(len(points) - 1):
        a, b, c1, d = (Vector(points[max(0, min(len(points) - 1, k + j))]) for j in (-1, 0, 1, 2))
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * ((2 * b) + (c1 - a) * t + (2 * a - 5 * b + 4 * c1 - d) * t * t + (3 * b - a - 3 * c1 + d) * t ** 3)))
    return out + [tuple(points[-1])]


def avenida(m, rota, asfalto, faixas, larg=(1.9, 0.5), alto=20.0, pe=-4.0, steps=3):
    """A avenida acesa subindo o morro: o asfalto e as linhas de luz (o farol de um lado, a lanterna do outro). faixas: (rótulo, cor, de, até) em meia largura."""
    line = suave([(a, r, 0) for a, r in rota], steps)
    mid = [Vector(fora(a, r, relevo(a, r, alto, pe) + 0.25)) for a, r, _ in line]
    side = []
    for k in range(len(mid)):
        t = mid[min(k + 1, len(mid) - 1)] - mid[max(k - 1, 0)]
        side.append(Vector((t.z, 0, -t.x)).normalized())
    w = [larg[0] + (larg[1] - larg[0]) * (r - 24) / 40 for _, r, _ in line]
    m.fita("Avenida", asfalto, [p - s * q for p, s, q in zip(mid, side, w)], [p + s * q for p, s, q in zip(mid, side, w)], PISO)
    up = Vector((0, 0.12, 0))
    for label, color, a, b in faixas:
        m.fita(label, color, [p + up + s * q * a for p, s, q in zip(mid, side, w)], [p + up + s * q * b for p, s, q in zip(mid, side, w)], PISO, **NEON)
    return [(a, r) for a, r, _ in line]


def predinhos(m, seed, n, rota, paredes, janelas, alto=20.0, pe=-4.0, r=(27, 62), livre=2.4, altura=(1.6, 4.6), fora_de=()):
    """As casinhas e os prédios do morro, com as janelas acesas, fora da avenida."""
    rng = random.Random(seed)
    walls, lit, done = {}, {}, []
    tries = 0
    while len(done) < n and tries < n * 40:
        tries += 1
        az, q = rng.triangular(-80, 80, 0), rng.uniform(*r)
        s = 1.45 - 0.85 * (q - 24) / 40
        here = Vector(fora(az, q))
        if any((here - Vector(fora(a, b))).length < livre * s + 1.2 for a, b in rota) or any((here - o).length < 1.9 * s for o in done):
            continue
        if any((here - Vector(fora(a, b))).length < w for a, b, w in fora_de):
            continue
        done.append(here)
        w, h, d = rng.uniform(0.75, 1.15) * s, rng.uniform(*altura) * s, 0.8 * s
        with m.em(fora(az, q, relevo(az, q, alto, pe) - 0.5), (0, -az, 0)):
            f = [(-w, 0, d), (w, 0, d), (w, h, d), (-w, h, d)]
            b = [(x, y, -d) for x, y, _ in f]
            walls.setdefault(rng.choice(paredes), []).extend(
                [[tuple(m.base @ Vector(p)) for p in quad] for quad in (f, [f[1], b[1], b[2], f[2]], [b[0], f[0], f[3], b[3]], [f[3], f[2], b[2], b[3]])])
            cols, rows = 2 if w < 1.0 * s else 3, max(1, int((h - 0.5) / (0.95 * s)))
            for i in range(cols):
                for j in range(min(rows, 4)):
                    if rng.random() < 0.3:
                        continue
                    x, y, a = (i - (cols - 1) / 2) * 1.5 * w / cols, 0.9 + (j + 0.4) * 0.92 * s, 0.17 * s
                    lit.setdefault(rng.choice(janelas), []).append([tuple(m.base @ Vector(p)) for p in ((x - a, y - a * 1.2, d + 0.04), (x + a, y - a * 1.2, d + 0.04),
                                                                                                         (x + a, y + a * 1.2, d + 0.04), (x - a, y + a * 1.2, d + 0.04))])
    for color, polys in walls.items():
        m.cru("Predio", color, polys, lambda q: q - _dentro(polys, q), weld=0, **NEON)
    for color, polys in lit.items():
        m.cru("Janela", color, polys, lambda q: Vector((LA[0], q.y, LA[1])) - q, weld=0, **NEON)


def _dentro(polys, q):
    """O meio do prédio (os quatro quadros seguidos: frente, dois lados e telhado) a que o quadro de meio q pertence."""
    for k in range(0, len(polys), 4):
        block = [Vector(p) for quad in polys[k:k + 4] for p in quad]
        if any((sum((Vector(p) for p in quad), Vector()) / 4 - q).length < 1e-4 for quad in polys[k:k + 4]):
            return sum(block, Vector()) / len(block)
    return Vector((0, 0, 0))


def palmeira(m, pos, h, seed, trunk, shaft, leaf, folhas=9, r=5.0):
    """A palmeira imperial: o tronco claro com a barriga, o palmito verde e a coroa de folhas dobradas (vistas dos dois lados)."""
    rng = random.Random(seed)
    with m.em(pos, (0, rng.uniform(0, 360), 0)):
        m.lathe("Tronco", trunk, [(0.95, 0.0), (0.66, 0.6), (0.72, h * 0.34), (0.42, h * 0.84)], segments=7)
        m.lathe("Palmito", shaft, [(0.54, h * 0.83), (0.24, h)], segments=7)
        for k in range(folhas):
            a = 2 * math.pi * k / folhas + rng.uniform(-0.2, 0.2)
            up, reach = rng.uniform(0.7, 1.9), r * rng.uniform(0.88, 1.08)
            dx, dz = math.cos(a), math.sin(a)
            rib = [Vector((dx * reach * q, h - 0.1 + up * math.sin(math.pi * min(1, q * 1.15)) * 1.1 - 2.6 * q * q, dz * reach * q)) for q in (0.03, 0.35, 0.7, 1.0)]
            across = Vector((-dz, 0, dx))
            for s in (-1, 1):
                edge = [rib[0], rib[1] + across * s * 0.85 + Vector((0, -0.5, 0)), rib[2] + across * s * 0.75 + Vector((0, -0.55, 0)), rib[3]]
                for up_side in (1, -1):  # cima e baixo
                    m.fita("Folha", leaf[k % len(leaf)], rib, edge, (0, up_side, 0))


# ---------------------------------------------------------------------------
# 4: a MANSÃO DO PATRÃO
# ---------------------------------------------------------------------------

MARMORE, MARMORE_2, MARMORE_3 = c(255, 250, 242), c(236, 222, 202), c(214, 194, 168)
NOITE, VELUDO, VELUDO_2 = c(40, 46, 122), c(204, 28, 50), c(142, 14, 44)
CHAMA, CRISTAL = c(255, 214, 128), c(232, 242, 255)
MOR = dict(alto=14.5, pe=-3.5)  # o morro da cidade


def guarnicao(m, label, color, u, r, base, spring, a, b, depth, n=12, sides="io", **mat):
    """A moldura em volta do arco (no frame da parede, +Z para a sala): de r + a até r + b, saindo `depth`. sides: as beiradas (i dentro, o fora)."""
    ins, out = arco(u, r + a, base, spring, n), arco(u, r + b, base, spring, n)
    at = lambda line, w: [(x, y, w) for x, y in line]  # noqa: E731
    m.fita(label, color, at(ins, depth), at(out, depth), (0, 0, 1), **mat)
    if "o" in sides:
        m.fita(label, color, at(out, depth), at(out, 0), lambda q: q - Vector((u, spring * 0.6, q.z)), **mat)
    if "i" in sides:
        m.fita(label, color, at(ins, 0), at(ins, depth), lambda q: Vector((u, min(q.y, spring), q.z)) - q, **mat)


def janelao(m, u, r, base, spring, cols):
    """O janelão de arco com a esquadria dourada em leque."""
    with m.em((u, 0, Z0)):
        guarnicao(m, "Moldura", WHITE, 0, r, base, spring, 0.18, 0.95, 0.42, sides="o")
        guarnicao(m, "Friso", GOLD, 0, r, base, spring, -0.06, 0.22, 0.55, sides="i")
        z = -0.55
        for k in range(1, cols):
            m.box("Caixilho", GOLD, (0.17, spring - base, 0.2), pos=(-r + 2 * r * k / cols, (base + spring) / 2, z))
        for q, t in ((0.5, 0.16), (1.0, 0.3)):
            m.box("Caixilho", GOLD, (2 * r, t, 0.24), pos=(0, base + (spring - base) * q, z))
        for a in (30, 60, 90, 120, 150):
            x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
            m.box("Caixilho", GOLD, (0.62 * r, 0.15, 0.2), pos=(0.69 * r * x, spring + 0.69 * r * y, z), rot=(0, 0, a))
        m.fita("Caixilho", GOLD, [(0.42 * r * math.cos(math.pi * k / 8), spring + 0.42 * r * math.sin(math.pi * k / 8), z + 0.1) for k in range(9)],
               [(0.35 * r * math.cos(math.pi * k / 8), spring + 0.35 * r * math.sin(math.pi * k / 8), z + 0.1) for k in range(9)], (0, 0, 1))
        for x, w in ((-0.62, 0.5), (-0.36, 0.22)):  # o brilho do vidro
            m.cru("Vidro_Brilho", WHITE, [[(x * r, base + 0.3, z + 0.02), ((x + w * 0.4) * r, base + 0.3, z + 0.02),
                                           ((x + w * 0.4 + 0.5) * r, spring - 0.3, z + 0.02), ((x + 0.5) * r, spring - 0.3, z + 0.02)]], (0, 0, 1), weld=0, **GLASS)


def coluna(m, pos, h, r=0.95, seg=10):
    """A coluna de mármore com a base e o capitel dourado."""
    m.lathe("Coluna", WHITE, [(1.45 * r, 0), (1.45 * r, 0.4), (1.02 * r, 0.9), (1.02 * r, h * 0.4), (0.84 * r, h - 1.5)], pos=pos, segments=seg)
    m.lathe("Capitel", GOLD, [(0.98 * r, h - 1.6), (0.86 * r, h - 1.3), (1.2 * r, h - 0.75), (1.62 * r, h - 0.3), (1.62 * r, h)], pos=pos, segments=seg)


def cortina(m, pos, w, h, side, folds=5, waist=0.42):
    """A cortina de veludo presa de lado: larga em cima, apertada no cordão dourado, solta embaixo. side: para que lado ela se recolhe."""
    rows = []
    for q, a, b in ((1.0, 0.0, 1.0), (0.7, 0.0, 0.82), (waist, 0.0, 0.34), (waist - 0.12, 0.0, 0.44), (0.0, 0.0, 0.55)):
        row = []
        for k in range(2 * folds + 1):
            t = a + (b - a) * k / (2 * folds)
            row.append((side * (0.5 - t) * w, q * h, (0.42 if k % 2 else 0.0) * (0.55 + 0.45 * b)))
        rows.append(row)
    with m.em(pos):
        for lower, upper in zip(rows[1:], rows):
            m.fita("Cortina", VELUDO, lower, upper, (0, 0, 1))
        x = side * (0.5 - 0.17) * w
        m.box("Cordao", GOLD, (0.38 * w, 0.34, 0.8), pos=(x, waist * h, 0.2), rot=(0, 0, side * -10))
        m.lathe("Cordao", GOLD, [(0.34, -1.7), (0.2, -0.5), (0.3, -0.1)], pos=(x + side * 0.12 * w, waist * h, 0.5), segments=5)


def bando(m, pos, w, h, gomos=5):
    """O bandô de veludo: uma fila de meias-luas com a franja dourada."""
    with m.em(pos):
        s = w / gomos
        for k in range(gomos):
            x = -w / 2 + s * (k + 0.5)
            top = [(x - s / 2 + s * i / 8, 0.0, 0.25) for i in range(9)]
            low = [(x - s / 2 + s * i / 8, -h * (0.3 + 0.7 * math.sin(math.pi * i / 8)), 0.25 + 0.35 * math.sin(math.pi * i / 8)) for i in range(9)]
            m.fita("Cortina", VELUDO, low, top, (0, 0, 1))
            m.fita("Cordao", GOLD, [(a, b - 0.32, d + 0.02) for a, b, d in low], [(a, b + 0.03, d + 0.03) for a, b, d in low], (0, 0, 1))


def arandela(m, luz, h=0.0):
    """A arandela dourada com duas chamas e o globo aceso no meio (no frame da parede)."""
    m.lathe("Arandela", GOLD, [(0.1, -1.4), (0.42, -0.6), (0.22, 0.0), (0.5, 0.5)], pos=(0, h, 0.3), segments=5)
    m.sweep("Arandela", GOLD, [(-1.0, h + 0.2, 1.0), (-0.6, h - 0.6, 0.8), (0.6, h - 0.6, 0.8), (1.0, h + 0.2, 1.0)], 0.13, segments=4)
    for s in (-1, 1):
        m.cylinder("Arandela", GOLD, 0.34, 0.14, radius2=0.38, pos=(s * 1.0, h + 0.2, 1.0), segments=5)
        m.lathe("Chama", CHAMA, [(0.1, 0.35), (0.25, 0.6), (0.02, 1.25)], pos=(s * 1.0, h, 1.0), segments=4, **NEON)
    m.sphere(luz, CHAMA, 0.46, pos=(0, h + 0.85, 0.5), segments=7, rings=4, **NEON)


def pilastra(m, u, top=18.7, w=1.5):
    """A coluna chata encostada na parede (no frame da parede)."""
    a, b, e, d = w / 2, w / 2 - 0.2, 0.34, 0.52
    line = [(-a, 0), (-a, e), (-b, d), (b, d), (a, e), (a, 0)]
    m.fita("Pilastra", WHITE, [(u + x, 1.5, z) for x, z in line], [(u + x, top - 1.2, z) for x, z in line], lambda q: q - Vector((u, q.y, 0)))
    m.box("Pilastra", WHITE, (w + 0.5, 1.6, 1.0), pos=(u, 0.8, 0.3))
    m.box("Capitel", GOLD, (w + 0.3, 0.26, 0.8), pos=(u, top - 1.85, 0.25))
    m.prism("Capitel", GOLD, [(-w / 2, 0), (w / 2, 0), (w / 2 + 0.36, 0.8), (-w / 2 - 0.36, 0.8)], 1.0, pos=(u, top - 1.05, 0.3), plane="XY")


def almofada(m, u0, u1, v0, v1, fill, label="Painel", gold="Friso"):
    """O painel da parede com o filete dourado (no frame da parede)."""
    t = 0.2
    if fill:
        m.cru(label, fill, [[(u0, v0, 0.03), (u1, v0, 0.03), (u1, v1, 0.03), (u0, v1, 0.03)]], (0, 0, 1), weld=0)
    out, ins = [(u0 - t, v0 - t), (u1 + t, v0 - t), (u1 + t, v1 + t), (u0 - t, v1 + t)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    mid = Vector(((u0 + u1) / 2, (v0 + v1) / 2, 0))
    for k in range(4):
        a, b, d, e = out[k], out[(k + 1) % 4], ins[(k + 1) % 4], ins[k]
        m.cru(gold, GOLD, [[(*a, 0.22), (*b, 0.22), (*d, 0.22), (*e, 0.22)]], (0, 0, 1), weld=0)
        m.cru(gold, GOLD, [[(*a, 0), (*b, 0), (*b, 0.22), (*a, 0.22)]], lambda q: q - mid, weld=0)
        m.cru(gold, GOLD, [[(*e, 0), (*d, 0), (*d, 0.22), (*e, 0.22)]], lambda q: mid - q, weld=0)


def viga(m, label, color, size, pos):
    """A viga do teto: as três faces que se veem (o comprimento é o maior dos lados deitados)."""
    (w, h, d), (x, y, z) = size, pos
    a, b, low, top = w / 2, d / 2, y - h / 2, y + h / 2
    line = [(-1, top), (-1, low), (1, low), (1, top)]
    ends = [[(x + s * a, q, z + e * b) for s, q in line] for e in (-1, 1)] if d > w else [[(x + e * a, q, z + s * b) for s, q in line] for e in (-1, 1)]
    m.fita(label, color, ends[0], ends[1], lambda q: q - Vector((q.x if w > d else x, top + 0.1, q.z if d > w else z)), weld=0)


def rodape(m, u0, u1, pre=""):
    """O lambri embaixo e a cornija em cima, na parede inteira (no frame da parede)."""
    u, w = (u0 + u1) / 2, u1 - u0
    m.cru(pre + "Lambri", MARMORE_3, [[(u0, 0, 0.22), (u1, 0, 0.22), (u1, 3.0, 0.22), (u0, 3.0, 0.22)]], (0, 0, 1), weld=0)
    m.box(pre + "Friso", GOLD, (w, 0.3, 0.42), pos=(u, 3.05, 0.2))
    m.box(pre + "Cornija", WHITE, (w, 0.9, 0.7), pos=(u, 19.1, 0.3))
    m.box(pre + "Cornija", WHITE, (w, 0.5, 1.2), pos=(u, 19.75, 0.55))
    m.box(pre + "Friso", GOLD, (w, 0.22, 0.5), pos=(u, 18.5, 0.24))


def escadaria(m, side, luz):
    """Metade da escada dupla: sai do lado do palco, faz a curva para fora e chega ao patamar com a porta dourada."""
    n = 12
    rise = 10.5 / n
    cx, cz, a, b, half = 21.6, -33.0, 10.0, 8.0, 2.1
    fine = [(cx - a * math.cos(q), cz - b * math.sin(q)) for q in (math.pi / 2 * k / 160 for k in range(161))]
    run = [0.0]
    for p, q in zip(fine, fine[1:]):
        run.append(run[-1] + math.dist(p, q))

    def at(t, off):
        """O ponto (x, z) na fração t do caminho, `off` para dentro da curva (o lado da sala)."""
        d = t * run[-1]
        k = min(range(161), key=lambda i: abs(run[i] - d))
        q = math.pi / 2 * k / 160
        tx, tz = a * math.sin(q), -b * math.cos(q)
        w = math.hypot(tx, tz)
        return fine[k][0] - tz / w * off, fine[k][1] + tx / w * off

    with m.em(scale=(side, 1, 1)):
        for k in range(n):  # o degrau: o espelho, o piso e o fundo (as pontas ficam atrás da banda)
            y = rise * (k + 1)
            f0, f1, g0, g1 = at(k / n, -half), at(k / n, half), at((k + 1) / n, -half), at((k + 1) / n, half)
            back = Vector((f0[0] + f1[0] - g0[0] - g1[0], 0, f0[1] + f1[1] - g0[1] - g1[1]))
            p3 = lambda q, h: (q[0], h, q[1])  # noqa: E731
            m.cru("Espelho", MARMORE_2, [[p3(f0, y - rise), p3(f1, y - rise), p3(f1, y), p3(f0, y)]], back, weld=0)
            m.cru("Espelho", MARMORE_2, [[p3(f0, y - rise - 0.5), p3(f1, y - rise - 0.5), p3(g1, y - 0.5), p3(g0, y - 0.5)]], TETO, weld=0)
            m.cru("Degrau", WHITE, [[p3(f0, y), p3(f1, y), p3(g1, y), p3(g0, y)]], PISO, weld=0)
        for w0, w1, label, color, lift in ((-1.5, 1.5, "Friso", GOLD, 0.03), (-1.24, 1.24, "Tapete", RED, 0.06)):
            line = [[], []]
            for k in range(n):
                for t, y in ((k, rise * k), (k, rise * (k + 1)), (k + 1, rise * (k + 1))):
                    for row, w in zip(line, (w0, w1)):
                        x, z = at(t / n, w)
                        x2, z2 = at(max(0, t / n - 0.02), w)
                        g = math.hypot(x2 - x, z2 - z) or 1
                        row.append((x + (x2 - x) / g * lift, y + lift, z + (z2 - z) / g * lift + (lift if t == 0 else 0)))
            m.fita(label, color, line[0], line[1], (0, 1, 0.35))
        m2 = 8  # os gomos da banda e do corrimão
        for s in (-1, 1):  # a banda lisa por fora dos degraus
            edge = [at(k / m2, s * half) for k in range(m2 + 1)]
            out = [at(k / m2, s * (half + 0.26)) for k in range(m2 + 1)]
            top = [10.5 * k / m2 + 1.05 for k in range(m2 + 1)]
            outward = lambda q, s=s: s * (Vector((cx, q.y, cz)) - q)  # noqa: E731
            m.fita("Banda", WHITE, [(x, y - 2.1, z) for (x, z), y in zip(out, top)], [(x, y, z) for (x, z), y in zip(out, top)], outward)
            m.fita("Banda", WHITE, [(x, y, z) for (x, z), y in zip(edge, top)], [(x, y, z) for (x, z), y in zip(out, top)], PISO)
            m.fita("Banda", WHITE, [(x, y - 2.1, z) for (x, z), y in zip(edge, top)], [(x, y, z) for (x, z), y in zip(edge, top)], lambda q, o=outward: -1 * o(q))
            line = [at(k / m2, s * (half + 0.3)) for k in range(m2 + 1)]
            m.fita("Friso", GOLD, [(x, y - 0.5, z) for (x, z), y in zip(line, top)], [(x, y - 0.24, z) for (x, z), y in zip(line, top)], outward)
            rail = [at(k / m2, s * (half + 0.08)) for k in range(m2 + 1)]
            m.sweep("Corrimao", GOLD, [(x, y + 2.05, z) for (x, z), y in zip(rail, top)], 0.23, segments=4)
            count = 11 if s > 0 else 3
            for k in range(1, count + 1):
                q = k / (count + 1)
                x, z = at(q, s * (half + 0.08))
                y = 10.5 * q + 1.0
                if s > 0:
                    m.lathe("Balaustre", WHITE, [(0.14, 0.0), (0.27, 0.6), (0.12, 2.0)], pos=(x, y, z), segments=4)
                else:
                    m.box("Balaustre", WHITE, (0.22, 2.0, 0.22), pos=(x, y + 1.0, z))
            x, z = at(0, s * (half + 0.08))  # o pilar do pé, com o globo aceso
            m.lathe("Pilar", WHITE, [(0.78, 0), (0.78, 0.5), (0.52, 0.8), (0.52, 3.0), (0.8, 3.4)], pos=(x, 0, z + 0.25), segments=7)
            m.cylinder("Capitel", GOLD, 0.26, 0.86, pos=(x, 3.45, z + 0.25), segments=7)
            m.sphere(luz if s < 0 else "Globo", CHAMA, 0.66, pos=(x, 4.15, z + 0.25), segments=8, rings=5, **NEON)
        # o patamar, a coluna de baixo e a porta dourada do quarto do patrão
        m.box("Patamar", WHITE, (4.8, 0.95, 5.0), pos=(23.8, 10.03, -41.1))
        m.box("Friso", GOLD, (4.9, 0.2, 5.1), pos=(23.8, 9.8, -41.1))
        m.box("Tapete", RED, (4.4, 0.08, 2.5), pos=(23.7, 10.54, -41.0))
        m.lathe("Coluna", WHITE, [(0.62, 0), (0.62, 0.3), (0.42, 0.6), (0.4, 8.6), (0.72, 9.55)], pos=(22.0, 0, -39.2), segments=7)
        with m.em((X1, 10.5, -41.0), (0, -90, 0)):
            for label, color, r, d in (("Porta", GOLD, 1.7, 0.5), ("PortaMiolo", VELUDO_2, 1.3, 0.62)):
                m.prism(label, color, arco(0, r, 0, 4.9, 8), d, pos=(0, 0, 0.1), plane="XY")
            m.sphere("Porta", GOLD_LIGHT, 0.2, pos=(0.8, 2.9, 0.55), segments=6, rings=4)
        for x in (22.6, 24.2):
            m.lathe("Balaustre", WHITE, [(0.14, 0.0), (0.27, 0.7), (0.12, 2.5)], pos=(x, 10.5, -38.7), segments=4)
        m.sweep("Corrimao", GOLD, [(21.7, 13.55, -38.7), (26.0, 13.55, -38.7)], 0.22, segments=5)


def lustre(m, pos, y0, luz):
    """O lustre enorme: três aros, velas acesas e os fios de cristal. y0: o gancho no alto da cúpula."""
    name = "Balanca_Lustre"
    x0, z0 = pos
    m.spin(name, (x0, y0, z0), (0, 0, 1))
    with m.em((x0, 0, z0)):
        m.cylinder(name, GOLD, y0 - 18.2, 0.16, pos=(0, (y0 + 18.2) / 2, 0), segments=5)
        for y, r in ((y0 - 0.2, 0.75), (20.6, 0.5)):
            m.sphere(name, GOLD, r, pos=(0, y, 0), segments=8, rings=4)
        m.lathe(name, GOLD, [(0.2, 18.7), (0.8, 18.1), (0.34, 17.3), (1.15, 16.2), (0.45, 15.1), (1.4, 13.6), (0.5, 12.6), (0.1, 12.2)], segments=8)
        m.sphere(luz, CHAMA, 0.95, pos=(0, 15.0, 0), scale=(1, 0.7, 1), segments=10, rings=6, **NEON)
        aros = ((5.6, 13.7, 9, 0.21, 18), (3.6, 16.1, 5, 0.18, 12), (1.9, 18.2, 0, 0.15, 8))
        for r, y, n, t, seg in aros:
            m.torus(name, GOLD, r, t, pos=(0, y, 0), segments=seg, tube_segments=4)
            for k in range(n):
                q = 2 * math.pi * (k + 0.5) / n
                with m.em((r * math.cos(q), y, r * math.sin(q)), (0, -math.degrees(q), 0)):
                    m.cylinder(name, GOLD, 0.4, 0.14, radius2=0.44, pos=(0, 0.3, 0), segments=5)
                    m.cylinder(name, WHITE, 0.8, 0.18, pos=(0, 0.85, 0), segments=4)
                    m.lathe(name, CHAMA, [(0.06, 1.2), (0.26, 1.5), (0.02, 2.25)], segments=4, **NEON)
        for k in range(6):
            q = 2 * math.pi * k / 6
            for (r1, y1), (r2, y2) in (((0.9, 13.2), (5.6, 13.7)),) if k % 2 else (((0.7, 16.0), (3.6, 16.1)),):
                pts = [(r1 + (r2 - r1) * t, y1 + (y2 - y1) * t - 0.9 * math.sin(math.pi * t)) for t in (0, 0.35, 0.7, 1.0)]
                m.sweep(name, GOLD, [(math.cos(q) * r, y, math.sin(q) * r) for r, y in pts], 0.14, segments=4)
        gota = lambda p, s: m.sphere(name, CRISTAL, s, pos=p, scale=(0.75, 1.5, 0.75), segments=4, rings=2)  # noqa: E731
        for (ra, ya), (rb, yb), n in (((5.6, 13.7), (3.6, 16.1), 12),):  # os fios de um aro ao outro
            for k in range(n):
                q = 2 * math.pi * k / n
                for t in (0.33, 0.67):
                    r, y = ra + (rb - ra) * t, ya + (yb - ya) * t - 0.55 * math.sin(math.pi * t)
                    gota((r * math.cos(q), y, r * math.sin(q)), 0.21)
        for r, y, n, s in ((5.6, 13.05, 16, 0.32), (3.6, 15.45, 8, 0.3)):
            for k in range(n):
                q = 2 * math.pi * k / n
                gota((r * math.cos(q), y, r * math.sin(q)), s)
        m.sphere(name, CRISTAL, 0.62, pos=(0, 11.6, 0), segments=7, rings=4)


MASCARA = ((-0.5, 0.12), (-0.24, 0.2), (0.0, 0.1), (0.24, 0.2), (0.5, 0.12), (0.4, -0.16), (0.14, -0.14), (0.0, -0.02), (-0.14, -0.14), (-0.4, -0.16))


def caramelo_rei(m, pos, turn):
    """A estátua do vira-lata caramelo, toda de ouro, sentada no pedestal: a coroa torta, a corrente e a medalha com a nossa máscara."""
    with m.em(pos, (0, turn, 0)):
        m.lathe("Pedestal", WHITE, [(3.1, 0), (3.1, 0.5), (2.5, 0.95), (2.45, 2.2), (2.8, 2.5), (2.8, 2.9)], segments=14)
        for y, r in ((0.6, 3.02), (2.34, 2.66)):
            m.anel("Friso", GOLD, (0, 0, 0), r - 0.4, r, 16, y=y + 0.13)
            m.fita("Friso", GOLD, *[[(r * math.cos(math.pi * k / 8), h, r * math.sin(math.pi * k / 8)) for k in range(17)] for h in (y - 0.13, y + 0.13)], lambda q: Vector((q.x, 0, q.z)))
        m.rb("PlacaEstatua", VELUDO_2, (2.7, 0.95, 0.3), pos=(0, 1.56, 2.42), r=0.14)
        with m.em((0, 1.56, 2.6)):  # o osso na placa
            m.box("Osso", GOLD, (1.1, 0.24, 0.1))
            for x in (-0.6, 0.6):
                for y in (-0.16, 0.16):
                    m.cylinder("Osso", GOLD, 0.12, 0.21, pos=(x, y, 0), axis="Z", segments=6)
        with m.em((0, 2.9, -0.2)):
            for s in (-1, 1):
                m.sphere("Estatua", GOLD, 1.35, pos=(s * 0.95, 1.25, -0.55), scale=(0.84, 0.98, 1.15), segments=9, rings=6)
                m.capsule("Estatua", GOLD, 1.7, 0.46, pos=(s * 1.4, 0.42, 0.75), rot=(90, s * 14, 0), segments=7, rings=2)
                m.cylinder("Estatua", GOLD, 2.8, 0.42, radius2=0.52, pos=(s * 0.62, 1.7, 1.0), rot=(-10, 0, 0), segments=8)
                m.sphere("Estatua", GOLD, 0.56, pos=(s * 0.62, 0.36, 1.55), scale=(1, 0.68, 1.3), segments=8, rings=4)
                m.sphere("EstatuaOrelha", GOLD_DARK, 0.86, pos=(s * 1.24, 5.05, 0.35), rot=(6, 0, s * 20), scale=(0.3, 1.1, 0.68), segments=7, rings=5)
                m.sphere("Olho", INK, 0.2, pos=(s * 0.46, 5.32, 1.72), scale=(0.9, 1.25, 0.5), segments=6, rings=4)
                m.sphere("Brilho", WHITE, 0.08, pos=(s * 0.46 + 0.07, 5.42, 1.82), segments=4, rings=2)
            m.capsule("Estatua", GOLD, 4.1, 1.5, radius2=1.05, pos=(0, 2.25, 0.02), rot=(13, 0, 0), segments=11, rings=2)
            m.sphere("EstatuaPeito", GOLD_LIGHT, 0.95, pos=(0, 2.75, 0.82), scale=(0.8, 1.25, 0.6), segments=8, rings=5)
            m.sphere("Estatua", GOLD, 1.32, pos=(0, 5.1, 0.65), scale=(1.0, 0.95, 0.98), segments=13, rings=8)
            m.sphere("EstatuaPeito", GOLD_LIGHT, 0.68, pos=(0, 4.72, 1.75), scale=(1.12, 0.8, 1.05), segments=9, rings=5)
            m.sphere("Olho", INK, 0.25, pos=(0, 5.05, 2.36), scale=(1.3, 0.85, 0.8), segments=6, rings=4)
            m.sphere("Lingua", RED, 0.3, pos=(0.16, 4.2, 2.15), rot=(24, 0, 0), scale=(0.85, 1.3, 0.4), segments=6, rings=4)
            m.tube("Estatua", GOLD, [(0, 0.9, -1.7), (0.3, 1.9, -2.35), (0.5, 3.0, -2.2), (0.35, 3.6, -1.7)], [0.42, 0.4, 0.34, 0.26], segments=6, cap_rings=1)
            m.torus("Corrente", GOLD_LIGHT, 1.12, 0.19, pos=(0, 3.62, 0.62), rot=(24, 0, 0), segments=13, tube_segments=4)
            m.cylinder("Corrente", GOLD_LIGHT, 0.2, 0.66, pos=(0, 2.72, 1.55), rot=(80, 0, 0), segments=12)
            m.prism("Olho", INK, [(x, y) for x, y in MASCARA], 0.08, pos=(0, 2.72, 1.68), rot=(-10, 0, 0), plane="XY")
            with m.em((0.28, 6.2, 0.45), (-8, 0, -14)):  # a coroa
                m.lathe("Coroa", GOLD_LIGHT, [(0.86, 0.0), (0.92, 0.45)], segments=10)
                for k in range(5):
                    q = 2 * math.pi * k / 5 + math.pi / 2
                    m.cylinder("Coroa", GOLD_LIGHT, 0.85, 0.32, radius2=0.05, pos=(0.76 * math.cos(q), 0.74, 0.76 * math.sin(q)), segments=5)
                    m.sphere("Rubi", RED, 0.17, pos=(0.76 * math.cos(q), 1.2, 0.76 * math.sin(q)), segments=4, rings=2)


def banheira(m, pos, turn, tam=1.0):
    """A banheira de pé de leão cheia de dinheiro, com o patinho de máscara e o chinelo do lado."""
    with m.em(pos, (0, turn, 0), tam):
        m.prism("TapeteBanho", CRISTAL, lp.rounded_outline([(-5.3, -3.3), (5.3, -3.3), (5.3, 3.3), (-5.3, 3.3)], 2.6, 3), 0.18, pos=(0, 0.1, 0.5), plane="XZ")
        with m.em(scale=(1.72, 1, 1)):
            m.lathe("Banheira", WHITE, [(0.7, 0.75), (1.6, 1.0), (2.15, 1.9), (2.34, 3.2), (2.66, 3.45), (2.6, 3.64), (2.2, 3.6)], segments=15)
            m.torus("Friso", GOLD, 2.62, 0.15, pos=(0, 3.5, 0), segments=15, tube_segments=3)
            m.dome("Montinho", BILL_DEEP, 2.14, 2.1, pos=(0, 3.1, 0), segments=10, rings=2)
        for x in (-2.35, 2.35):
            for z in (-1.15, 1.15):
                m.tube("Pata", GOLD, [(x, 1.35, z), (x * 1.16, 0.75, z * 1.22), (x * 1.24, 0.3, z * 1.5)], [0.5, 0.32, 0.46], segments=6, cap_rings=1)
        alto = lambda x, z: 3.0 + 2.1 * math.sqrt(max(0.0, 1 - (x / 3.7) ** 2 - (z / 2.14) ** 2))  # noqa: E731
        for x, z, turn_, tilt in ((-2.9, 0.5, 20, 8), (-1.9, 1.35, 65, 22), (0.5, 1.4, 10, 26), (0.9, -0.5, 80, 0), (2.0, 0.6, -24, 10), (2.9, -0.5, 40, -8)):
            m.maco((x, alto(x, z) - 0.1, z), turn_, tilt=tilt)
        for p, r in (((-3.6, 3.85, -0.6), (16, 30, 8)), ((-4.4, 2.7, 1.5), (62, -20, 10)), ((5.3, 0.26, 2.2), (0, 30, 0)), ((-5.4, 0.26, 1.7), (0, -50, 0))):
            m.nota(p, r)
        m.moeda((0.6, alto(0.6, 0.6) + 0.12, 0.6), (18, 0, -8), r=0.42, seg=9)
        # a torneira dourada
        m.sweep("Torneira", GOLD, [(4.75, 0.1, -1.6), (4.75, 4.4, -1.6), (4.5, 5.0, -1.4), (3.9, 5.0, -0.95), (3.7, 4.5, -0.8)], 0.22, segments=6)
        m.cylinder("Torneira", GOLD, 0.18, 0.44, pos=(4.75, 3.9, -1.25), axis="Z", segments=8)
        # o patinho com a máscara de ladrão
        with m.em((-1.1, 4.95, 0.2), (0, 16, 0), 1.1):
            yellow, beak = c(255, 214, 40), c(255, 122, 36)
            m.sphere("Patinho", yellow, 0.95, pos=(0, 0.55, 0), scale=(0.95, 0.75, 1.2), segments=11, rings=6)
            m.sphere("Patinho", yellow, 0.66, pos=(0, 1.55, 0.45), segments=11, rings=7)
            m.cylinder("Patinho", yellow, 0.8, 0.34, radius2=0.06, pos=(0, 0.98, -1.15), rot=(-48, 0, 0), segments=6)
            m.sphere("Bico", beak, 0.3, pos=(0, 1.42, 1.1), scale=(1.15, 0.42, 1.0), segments=7, rings=4)
            m.cylinder("Mascara", INK, 0.3, 0.7, pos=(0, 1.69, 0.46), segments=11)
            for s in (-1, 1):
                m.sphere("Olho", WHITE, 0.16, pos=(s * 0.27, 1.7, 1.07), scale=(1, 1.1, 0.5), segments=6, rings=3)
                m.box("Pupila", INK, (0.1, 0.14, 0.06), pos=(s * 0.25, 1.7, 1.15))
        # o par de chinelos
        for x, z, a in ((-4.1, 3.5, 24), (-2.9, 3.9, 6)):
            with m.em((x, 0.32, z), (0, a, 0)):
                m.prism("Chinelo", c(44, 122, 232), lp.rounded_outline([(-0.42, -1.05), (0.42, -1.05), (0.5, 1.05), (-0.5, 1.05)], 0.42, 2), 0.26, plane="XZ")
                m.sweep("Tira", WHITE, [(-0.42, 0.1, -0.1), (-0.2, 0.4, 0.4), (0, 0.14, 0.75), (0.2, 0.4, 0.4), (0.42, 0.1, -0.1)], 0.08, segments=4)


def orelhao(m, pos, turn):
    """O orelhão de ouro: a peça de museu do patrão, com a corda de veludo em volta."""
    with m.em(pos, (0, turn, 0)):
        m.prism("Plataforma", WHITE, lp.rounded_outline([(-3, -2.7), (3, -2.7), (3, 2.7), (-3, 2.7)], 2.4, 3), 0.4, pos=(0, 0.2, 0), plane="XZ")
        m.sweep("Orelhao", GOLD, [(0, 0.3, -1.1), (0, 4.4, -1.1), (0, 5.2, -0.9)], 0.26, segments=7)
        with m.em((0, 6.1, 0.15), (108, 0, 0)):  # a concha, aberta para a frente e um pouco para baixo
            m.lathe("Orelhao", GOLD, [(0.05, -1.85), (1.15, -1.6), (1.78, -0.8), (1.95, 0.4), (1.8, 1.45), (1.6, 1.4), (1.72, 0.4), (1.5, -0.7), (0.05, -1.6)], segments=11)
        with m.em((0, 5.3, -0.45)):
            m.rb("Telefone", c(40, 74, 190), (1.3, 1.8, 0.6), r=0.14)
            m.box("Teclas", WHITE, (0.7, 0.62, 0.1), pos=(0.14, -0.3, 0.32))
            m.box("Visor", c(120, 240, 170), (0.7, 0.3, 0.1), pos=(0.14, 0.42, 0.32), **NEON)
            m.box("Fone", INK, (0.28, 1.3, 0.34), pos=(-0.72, 0.1, 0.3))
        for x in (-2.5, 2.5):
            m.lathe("Poste", GOLD, [(0.52, 0.38), (0.14, 0.66), (0.12, 3.0), (0.34, 3.2), (0.05, 3.6)], pos=(x, 0, 1.9), segments=6)
        m.sweep("Corda", VELUDO, [(-2.5, 3.0, 1.9), (-1.3, 2.3, 2.1), (0, 2.05, 2.15), (1.3, 2.3, 2.1), (2.5, 3.0, 1.9)], 0.18, segments=5)


def banquete(m, pos, turn):
    """A mesa do banquete: o pastel embaixo do cloche de prata e o caldo de cana na taça."""
    silver = c(214, 220, 232)
    with m.em(pos, (0, turn, 0)):
        m.lathe("Toalha", WHITE, [(2.75, 0.4), (2.45, 1.6), (2.4, 3.24)], segments=12)
        m.cylinder("Friso", GOLD, 0.26, 2.8, pos=(0, 0.5, 0), segments=12)
        m.disco("Toalha2", VELUDO, (0, 3.27, 0), 1.85, 12)
        m.cylinder("Prato", GOLD, 0.16, 1.05, radius2=1.35, pos=(0, 3.4, 0.2), segments=10)
        out = [(0.95 * math.cos(math.pi * k / 7), 0.95 * math.sin(math.pi * k / 7)) for k in range(8)]
        m.slab("Pastel", c(240, 168, 62), out, 0.5, pos=(0, 3.72, 0.85), rot=(-78, 0, 0), plane="XY", bevel=0.18, segments=1)
        with m.em((0, 3.55, -0.55), (-38, 0, 0)):  # o cloche levantado
            m.lathe("Cloche", silver, [(1.42, 0.0), (1.3, 0.25), (1.1, 0.95), (0.6, 1.42), (0.1, 1.55)], segments=12)
            m.sphere("Cloche", GOLD, 0.24, pos=(0, 1.74, 0), segments=6, rings=4)
        with m.em((1.55, 3.34, 0.9)):
            m.lathe("Taca", c(196, 226, 96), [(0.36, 0.0), (0.09, 0.2), (0.09, 0.7), (0.46, 1.1), (0.46, 1.7)], segments=7)
            m.box("Canudo", RED, (0.1, 1.3, 0.1), pos=(0.14, 1.75, 0), rot=(0, 0, -16))


def chafariz(m, pos):
    """O chafariz de três andares do jardim; os fios de água giram devagar."""
    agua = c(92, 206, 246)
    x, y, z = pos
    m.spin("Gira_Agua", (x, 0, z), (0, 1, 0))
    with m.em(pos):
        m.lathe("Bacia", WHITE, [(5.0, 0.0), (5.1, 1.0), (5.5, 1.35), (5.5, 1.75), (4.8, 1.75), (4.7, 1.0)], segments=16)
        m.disco("Lago", agua, (0, 1.45, 0), 4.85, 16, **NEON)
        m.lathe("Bacia", WHITE, [(1.4, 1.0), (0.66, 2.4), (0.62, 3.9), (3.1, 5.4), (3.2, 5.85), (2.8, 5.85)], segments=11)
        m.disco("Lago", agua, (0, 5.88, 0), 2.85, 11, **NEON)
        m.lathe("Bacia", WHITE, [(0.6, 5.6), (0.44, 7.0), (1.7, 8.2), (1.75, 8.55), (0.5, 8.5), (0.3, 9.3)], segments=9)
        m.sphere("Bacia", GOLD, 0.62, pos=(0, 9.7, 0), segments=7, rings=5)
        for n, r0, y0, r1, y1, w in ((8, 1.7, 8.5, 2.6, 5.7, 0.24), (10, 3.15, 5.85, 4.5, 1.45, 0.3), (5, 0.1, 10.1, 1.35, 8.5, 0.18)):
            for k in range(n):
                q = 2 * math.pi * k / n
                d, s = Vector((math.cos(q), 0, math.sin(q))), Vector((-math.sin(q), 0, math.cos(q))) * w
                lift = 2.2 if n == 5 else 0.45
                pts = [d * (r0 + (r1 - r0) * t) + Vector((0, y0 + (y1 - y0) * t * t + lift * math.sin(math.pi * t) * (1 - t), 0)) for t in (0, 0.35, 0.7, 1.0)]
                for way in (1, -1):
                    m.fita("Gira_Agua", agua, [p - s for p in pts], [p + s for p in pts], d * way + Vector((0, 0.4 * way, 0)), **NEON)


def jardim(m):
    """O mundo da mansão: o terraço, o jardim com o chafariz e as palmeiras imperiais, e a avenida inteira acesa lá embaixo, na noite roxa."""
    ceu_cores = [(0, c(196, 96, 74)), (6, c(170, 62, 86)), (14, c(122, 40, 98)), (25, c(82, 32, 102)), (40, c(52, 30, 96)), (60, c(32, 24, 74)), (90, c(20, 18, 54))]
    p = ceu(m, ceu_cores, [-4, 2, 5, 8.5, 12.5, 17.5, 24, 33, 46, 64])
    lua(m, p, -1.5, 17.5, 7.4, c(206, 160, 112), [(1.5, c(112, 42, 100)), (1.22, c(136, 58, 98))], [(-0.3, 0.3, 0.2, c(176, 128, 92)), (0.35, -0.1, 0.27, c(176, 128, 92)), (-0.15, -0.45, 0.15, c(176, 128, 92)), (0.2, 0.52, 0.12, c(176, 128, 92))])
    estrelas(m, p, 5, 34, "Estrela", c(255, 240, 214))
    estrelas(m, p, 9, 16, "Pisca_Estrela", c(255, 255, 255), size=(0.35, 0.6))
    morro(m, [c(22, 40, 48), c(30, 32, 62), c(42, 32, 74), c(58, 34, 82), c(80, 36, 86), c(108, 44, 88)], **MOR)
    rota = [(-44, 25), (-30, 29), (-10, 32), (10, 35.5), (22, 40), (14, 45), (-2, 48.5), (-13, 52), (-6, 56), (4, 59.5), (5, 63)]
    line = avenida(m, rota, c(40, 34, 60), [("Farol", c(255, 238, 180), -0.62, -0.3), ("Pisca_Farol", c(255, 70, 96), 0.3, 0.62), ("Meio", c(255, 180, 60), -0.9, -0.8), ("Meio", c(255, 180, 60), 0.8, 0.9)], larg=(3.0, 1.15), **MOR)
    predinhos(m, 21, 46, line, [c(92, 48, 112), c(56, 46, 116), c(128, 50, 88), c(44, 62, 116), c(142, 66, 70)], [c(255, 222, 130), c(255, 186, 84), c(150, 236, 255)],
              fora_de=((-26, 45, 5.0), (30, 52, 4.0), (4, 62, 6.0)), **MOR)
    # o vulcão no fim da avenida, aceso
    x, y, z = fora(6, 60.5, relevo(6, 61, **MOR) - 1)
    m.lathe("Vulcao", c(70, 36, 82), [(6.6, 0), (3.6, 3.2), (1.7, 6.2)], pos=(x, y, z), segments=9)
    m.lathe("Lava", c(255, 120, 40), [(1.75, 5.9), (1.5, 6.7)], pos=(x, y, z), segments=9, **NEON)
    # as torres de néon
    for az, r, h, w, color in ((27, 55, 12.5, 1.5, c(70, 220, 255)), (33, 52, 9.0, 1.7, c(255, 80, 190)), (39, 56, 14, 1.4, c(160, 110, 255)), (-42, 57, 11, 1.6, c(255, 80, 190)), (-49, 54, 8, 1.8, c(70, 220, 255)), (52, 50, 7, 1.7, c(255, 200, 70))):
        with m.em(fora(az, r, relevo(az, r, **MOR) - 1), (0, -az, 0)):
            m.box("Torre", c(48, 40, 96), (2 * w, h, 2 * w), pos=(0, h / 2, 0))
            for k in range(1, 5):
                m.cru("Faixa", color, [[(-w, h * k / 5, w + 0.05), (w, h * k / 5, w + 0.05), (w, h * k / 5 + 0.45, w + 0.05), (-w, h * k / 5 + 0.45, w + 0.05)]], (0, 0, 1), weld=0, **NEON)
            m.box("Faixa", color, (2 * w + 0.2, 0.4, 2 * w + 0.2), pos=(0, h, 0), **NEON)
    # a roda-gigante
    x, y, z = fora(-26, 45, relevo(-26, 45, **MOR) + 5.2)
    m.spin("Giraz_Roda", (x, y, z), (0, 0, 1))
    with m.em((x, y, z)):
        m.torus("Giraz_Roda", c(255, 90, 170), 4.3, 0.2, rot=(90, 0, 0), segments=14, tube_segments=3, **NEON)
        for k in range(5):
            m.box("Giraz_Roda", c(120, 230, 255), (8.6, 0.16, 0.16), rot=(0, 0, 36 * k), **NEON)
        for k in range(10):
            q = math.radians(36 * k)
            m.box("Giraz_Roda", c(255, 214, 90), (0.9, 0.9, 0.9), pos=(4.3 * math.cos(q), 4.3 * math.sin(q), 0.1), **NEON)
        for s in (-1, 1):
            m.box("PeRoda", c(70, 50, 120), (0.34, 6.2, 0.34), pos=(s * 1.4, -2.9, -0.4), rot=(0, 0, s * 26))
    # o terraço, os degraus e o gramado
    m.cru("Terraco", MARMORE_2, [[(-34, 0.3, -45.2), (34, 0.3, -45.2), (34, 0.3, -53.6), (-34, 0.3, -53.6)]], PISO, weld=0)
    m.cru("Terraco", MARMORE_3, [[(-34, 0.3, -53.6), (34, 0.3, -53.6), (34, -1.4, -53.6), (-34, -1.4, -53.6)]], (0, 0, -1), weld=0)
    m.cru("Gramado", c(38, 104, 74), [[(-46, -1.4, -53.6), (46, -1.4, -53.6), (40, -1.4, -72), (-40, -1.4, -72)]], PISO, weld=0)
    m.anel("Caminho", MARMORE_2, (0, -1.4, -62.5), 5.4, 7.6, 18, y=0.06)
    m.cru("Caminho", MARMORE_2, [[(-2.4, -1.33, -53.6), (2.4, -1.33, -53.6), (2.4, -1.33, -57), (-2.4, -1.33, -57)]], PISO, weld=0)
    chafariz(m, (0, -1.4, -62.5))
    for s in (-1, 1):
        for x0, x1 in ((3.2, 14.5), (14.5, 25.8)):
            for x in ((x0, x1) if x0 < 10 else (x1,)):
                m.box("Pilarete", WHITE, (0.95, 2.6, 0.95), pos=(s * x, 1.6, -53.0))
                m.sphere("Globo", CHAMA, 0.55, pos=(s * x, 3.35, -53.0), segments=6, rings=3, **NEON)
            m.box("Mureta", WHITE, (x1 - x0, 0.36, 0.75), pos=(s * (x0 + x1) / 2, 2.55, -53.0))
            for k in range(1, 6):
                m.lathe("Balaustre", WHITE, [(0.2, 0.3), (0.44, 1.0), (0.18, 2.4)], pos=(s * (x0 + (x1 - x0) * k / 6), 0, -53.0), segments=4)
        for x, z, r in ((8.2, -56.0, 1.3), (13.5, -57.5, 1.6), (21.5, -56.4, 1.8)):
            m.sphere("Arbusto", c(46, 138, 88), r, pos=(s * x, -1.0, z), scale=(1.25, 0.95, 1), segments=7, rings=3)
        for x, z, h, seed in ((10.4, -59.5, 17.5, 1), (17.8, -62.0, 19.5, 2), (24.5, -57.0, 16.5, 3)):
            palmeira(m, (s * x, -1.4, z), h, seed + 7 * (s > 0), c(232, 214, 200), c(96, 190, 104), [c(44, 150, 96), c(70, 184, 112)], folhas=7, r=5.6)


def mansao():
    m = Cena("CasaDentro4", SALAO_TRIS, (0.15, 0.5, 1))
    # ---- o piso de mármore, a rosácea embaixo do lustre e o tapete vermelho até o cofre
    zl = -19.0  # o meio da rosácea, do lustre e da cúpula
    m.cru("Piso", MARMORE, [[(X0, 0, Z0), (X1, 0, Z0), (X1, 0, 0), (X0, 0, 0)]], PISO, weld=0)
    m.cru("Entrada", MARMORE_3, [[(X0, -0.02, 0), (X1, -0.02, 0), (X1, -0.02, 14), (X0, -0.02, 14)]], PISO, weld=0)
    dx, dz = 6.5, 5.5
    m.cru("Losango", MARMORE_2, [[(x - dx / 2, 0.03, z), (x, 0.03, z - dz / 2), (x + dx / 2, 0.03, z), (x, 0.03, z + dz / 2)]
                                 for x in (X0 + dx * (i + 0.5) for i in range(8)) for z in (Z0 + dz * (j + 0.5) for j in range(8))], PISO, weld=0)
    for a, b, color, y in ((0.0, 1.1, NOITE, 0.06), (1.1, 1.4, GOLD, 0.07)):
        o, i = [(X0 + a, Z0 + a), (X1 - a, Z0 + a), (X1 - a, -a), (X0 + a, -a)], [(X0 + b, Z0 + b), (X1 - b, Z0 + b), (X1 - b, -b), (X0 + b, -b)]
        m.cru("Barrado", color, [[(px, y, pz) for px, pz in (o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k])] for k in range(4)], PISO, weld=0)
    m.disco("Rosacea", NOITE, (0, 0.08, zl), 9.4, 24)
    for r0, r1, color in ((9.4, 9.0, GOLD), (8.2, 6.9, MARMORE), (6.9, 6.6, GOLD)):
        m.anel("Rosacea", color, (0, 0, zl), r1, r0, 24, y=0.1)
    for k in range(16):
        q, half = 2 * math.pi * k / 16, math.pi / 16
        for s, color in ((-1, GOLD), (1, GOLD_LIGHT)):
            tip, r = (8.0 if k % 2 == 0 else 6.4), 3.0
            m.cru("Raio", color, [[(0, 0.13, zl), (tip * math.cos(q), 0.13, zl + tip * math.sin(q)), (r * math.cos(q + s * half), 0.13, zl + r * math.sin(q + s * half))]], PISO, weld=0)
    path = [(-0.7, 0.18), (-31.65, 0.18), (-31.65, 0.56), (-32.45, 0.56), (-32.45, 0.94), (-35.7, 0.94)]
    for w0, w1, color, lift in ((-3.3, 3.3, VELUDO_2, 0), (-3.05, 3.05, GOLD, 0.02), (-2.7, 2.7, RED, 0.04)):
        m.fita("Tapete", color, [(w0, y + lift, z + lift) for z, y in path], [(w1, y + lift, z + lift) for z, y in path], (0, 1, 0.4))
    for k in range(8):
        z = -3.6 - 3.9 * k
        for r, color, y in ((1.0, GOLD, 0.24), (0.66, VELUDO_2, 0.26)):
            m.cru("TapeteFlor", color, [[(-r, y, z), (0, y, z - 1.25 * r), (r, y, z), (0, y, z + 1.25 * r)]], PISO, weld=0)
    # ---- o palco do cofre
    m.mole("Palco", WHITE, (19.4, 0.4, 12.4), pos=(0, 0.2, -37.9), r=1.4, bevel=0.1, plane="XZ", steps=2, seg=1)
    m.mole("Palco", WHITE, (18.0, 0.42, 11.4), pos=(0, 0.59, -38.2), r=1.2, bevel=0.1, plane="XZ", steps=2, seg=1)
    m.prism("Friso", GOLD, lp.rounded_outline([(-9.1, -5.8), (9.1, -5.8), (9.1, 5.8), (-9.1, 5.8)], 1.25, 2), 0.14, pos=(0, 0.5, -38.2), plane="XZ")
    m.anel("Raio", GOLD, (0, 0, -38.6), 5.0, 5.35, 24, y=0.83)
    m.anel("PalcoAro", CHAMA, (0, 0, -38.6), 4.55, 4.75, 24, y=0.83, **NEON)
    # ---- a parede do cofre: os três janelões, as colunas e o veludo
    vaos = [(-16.4, 4.7, 1.6, 12.2, 2), (0, 7.2, 0.9, 10.6, 4), (16.4, 4.7, 1.6, 12.2, 2)]
    parede(m, "Parede", MARMORE, X0, X1, 0, H, [arco(u, r, b, s) for u, r, b, s, _ in vaos], *FUNDO, thick=1.0, reveal=GOLD_LIGHT)
    for u, r, b, s, n in vaos:
        janelao(m, u, r, b, s, n)
    with m.em((0, 0, Z0)):
        rodape_top = [(-26, -8.4), (8.4, 26)]
        for a, b in rodape_top:
            m.box("Cornija", WHITE, (b - a, 0.9, 0.7), pos=((a + b) / 2, 19.1, 0.3))
        m.box("Cornija", WHITE, (52, 0.5, 1.2), pos=(0, 19.75, 0.55))
        m.box("Friso", GOLD, (52, 0.22, 0.5), pos=(0, 18.55, 0.24))
        for s in (-1, 1):
            coluna(m, (s * 9.6, 0.0, 1.5), 18.4, 0.95)
            cortina(m, (s * 7.3, 0.8, 0.75), 3.9, 17.0, s)
        bando(m, (0, 18.4, 1.0), 17.4, 2.0, 5)
    for s, luz in ((-1, "Luz_Escada1"), (1, "Luz_Escada2")):
        escadaria(m, s, luz)
    # ---- a parede dos troféus: o arco de veludo atrás da estante, a coroa e as arandelas
    m.cru("Parede", MARMORE, [[(X0, 0, 0), (X0, 0, Z0), (X0, H, Z0), (X0, H, 0)]], (1, 0, 0), weld=0)
    with m.em((X0, 0, 0), (0, 90, 0)):
        rodape(m, 0, 44)
        m.cru("Nicho", VELUDO_2, [[(u, v, 0.24) for u, v in arco(20, 5.9, 0, 10.6)]], (0, 0, 1), weld=0)
        guarnicao(m, "Friso", GOLD, 20, 5.9, 0, 10.6, 0.0, 0.45, 0.7, sides="i")
        guarnicao(m, "Moldura", WHITE, 20, 5.9, 0, 10.6, 0.45, 1.25, 0.5, sides="o")
        with m.em((20, 12.7, 0.75)):  # a coroa do patrão em cima da estante
            m.prism("Coroa", GOLD, [(-1.9, 0), (1.9, 0), (2.3, 2.2), (1.15, 1.2), (0, 2.8), (-1.15, 1.2), (-2.3, 2.2)], 0.6, plane="XY")
            m.box("Coroa", GOLD_LIGHT, (4.0, 0.5, 0.8), pos=(0, 0.1, 0), bevel=0.12)
            for x, y in ((-2.3, 2.35), (0, 2.95), (2.3, 2.35)):
                m.sphere("Rubi", RED, 0.36, pos=(x, y, 0), segments=6, rings=3)
        for u in (2.0, 10.6, 29.4, 36.6):
            pilastra(m, u)
        for u0, u1 in ((3.6, 9.0), (31.0, 35.0)):
            almofada(m, u0, u1, 4.4, 16.6, None)
        for u, luz in ((6.3, "Luz_Arandela1"), (33.0, "Luz_Arandela2")):
            with m.em((u, 9.0, 0)):
                arandela(m, luz)
    # ---- o outro lado: o patrão no quadro, a estátua e a banheira
    m.cru("Parede", MARMORE, [[(X1, 0, 0), (X1, 0, Z0), (X1, H, Z0), (X1, H, 0)]], (-1, 0, 0), weld=0)
    with m.em((X1, 0, 0), (0, -90, 0)):
        rodape(m, -44, 0)
        for u in (-36.6, -29.4, -19.0, -6.4, -2.0):
            pilastra(m, u)
        with m.em((-24.2, 9.0, 0)):
            arandela(m, "Luz_Arandela3")
        almofada(m, -27.6, -20.8, 4.4, 16.6, None)
        almofada(m, -35.0, -31.0, 4.4, 16.6, None)
        with m.em((-12.7, 11.4, 0.3)):  # o retrato: o patrão de máscara, coroa e bigode
            def chapa(label, color, w, h, r, z, y=0.0, steps=2):
                m.prism(label, color, lp.rounded_outline([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, steps), 0.5, pos=(0, y, z), plane="XY")
            m.mole("Moldura4", GOLD, (8.6, 10.4, 0.7), r=1.0, bevel=0.2, steps=1, seg=1)
            chapa("Tela", NOITE, 7.2, 9.0, 0.6, 0.24)
            chapa("Terno", VELUDO, 6.0, 3.4, 1.5, 0.4, -2.75, 3)
            m.prism("Camisa", WHITE, [(-1.0, -1.05), (1.0, -1.05), (0, -3.4)], 0.5, pos=(0, 0, 0.46), plane="XY")
            m.cylinder("Rosto", c(240, 180, 130), 0.5, 1.95, pos=(0, 0.55, 0.52), axis="Z", segments=14)
            m.prism("Mascara", INK, [(x * 3.7, y * 3.7) for x, y in MASCARA], 0.2, pos=(0, 1.0, 0.8), plane="XY")
            for x in (-0.82, 0.82):
                m.cylinder("Olho", WHITE, 0.1, 0.38, pos=(x, 1.05, 0.9), axis="Z", segments=8)
                m.box("Pupila", INK, (0.26, 0.34, 0.1), pos=(x + 0.1, 1.02, 0.95))
                m.prism("Bigode", c(74, 44, 34), [(0, 0.2), (0, -0.3), (x * 1.0, -0.42), (x * 1.75, 0.2), (x * 0.9, 0.12)], 0.2, pos=(0, -0.35, 0.85), plane="XY")
            m.prism("Coroa", GOLD, [(-1.5, 0), (1.5, 0), (1.8, 1.5), (0.85, 0.85), (0, 1.9), (-0.85, 0.85), (-1.8, 1.5)], 0.5, pos=(0.1, 2.3, 0.6), rot=(0, 0, -6), plane="XY")
    caramelo_rei(m, (14.6, 0, -24.4), -24)
    banheira(m, (19.4, 0, -16.4), -34, 0.82)
    orelhao(m, (-18.4, 0, -36.0), 24)
    banquete(m, (18.2, 0, -35.4), -22)
    # ---- o teto: a cúpula pintada e os caixotões azuis com as vigas douradas
    n, rc = 24, 8.6
    ring = [(rc * math.cos(2 * math.pi * k / n), zl + rc * math.sin(2 * math.pi * k / n)) for k in range(n)]

    def borda(x, z):
        """A saída do raio que parte do meio da cúpula, na beirada do teto."""
        ux, uz = x, z - zl
        t = min([26 / abs(ux)] if abs(ux) > 1e-9 else [1e9]) if abs(ux) > 1e-9 else 1e9
        t = min(t, ((0 - zl) / uz) if uz > 1e-9 else 1e9, ((Z0 - zl) / uz) if uz < -1e-9 else 1e9)
        return ux * t, zl + uz * t
    out = [borda(*q) for q in ring]
    polys = []
    for k in range(n):
        a, b, d, e = ring[k], ring[(k + 1) % n], out[(k + 1) % n], out[k]
        poly = [a, b, d]
        for cx, cz in ((X0, Z0), (X1, Z0), (X1, 0.0), (X0, 0.0)):  # o canto da sala entre os dois raios
            if (abs(e[0]) > 25.99) != (abs(d[0]) > 25.99) and abs(cx - (e[0] if abs(e[0]) > 25.99 else d[0])) < 0.02 and abs(cz - (d[1] if abs(e[0]) > 25.99 else e[1])) < 0.02:
                poly.append((cx, cz))
        poly.append(e)
        polys.append([(x, H, z) for x, z in poly])
    m.cru("Teto", NOITE, polys, TETO)
    steps_ = [(rc, H), (rc, H + 0.9), (rc - 0.7, H + 1.3), (rc - 1.6, H + 3.0), (rc - 4.4, H + 4.6), (0.01, H + 5.1)]
    tons = [GOLD_LIGHT, WHITE, c(255, 170, 140), c(206, 92, 160), c(88, 58, 156)]
    for (r0, y0), (r1, y1), tone in zip(steps_, steps_[1:], tons):
        a = [(r0 * math.cos(2 * math.pi * k / n), y0, zl + r0 * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
        b = [(r1 * math.cos(2 * math.pi * k / n), y1, zl + r1 * math.sin(2 * math.pi * k / n)) for k in range(n + 1)]
        m.fita("Cupula", tone, a, b, lambda q: Vector((0, 12, zl)) - q)
    m.torus("Friso", GOLD, rc + 0.1, 0.32, pos=(0, H - 0.05, zl), segments=n, tube_segments=4)
    for x in (-17.6, -9.6, 9.6, 17.6):
        viga(m, "Viga", WHITE, (1.0, 0.7, 44), (x, H - 0.3, -22))
        viga(m, "Friso", GOLD, (0.36, 0.2, 44), (x, H - 0.72, -22))
    for z in (-36.6, -28.6, -9.4):
        viga(m, "Viga", WHITE, (52, 0.62, 1.0), (0, H - 0.27, z))
        viga(m, "Friso", GOLD, (52, 0.2, 0.36), (0, H - 0.68, z))
    for x in (-21.8, -13.6, -4.8, 4.8, 13.6, 21.8):  # as estrelas douradas dos caixotões
        for z in (-40.4, -32.6, -4.8):
            pts = [((1.6 if k % 2 == 0 else 0.6) * math.cos(math.pi * k / 4), (1.6 if k % 2 == 0 else 0.6) * math.sin(math.pi * k / 4)) for k in range(8)]
            m.cru("EstrelaTeto", GOLD, [[(x + a, H - 0.05, z + b) for a, b in pts]], TETO, weld=0)
    lustre(m, (0, zl), H + 5.0, "Luz_Lustre")
    jardim(m)
    # ---- a parede da porta (some quando a câmera recua)
    parede(m, "Frente_Parede", MARMORE, X0, X1, 0, H, [reto(0, 3.0, 0, 8.5)], *FRENTE, thick=1.0, reveal=GOLD_LIGHT)
    with m.em((0, 0, 0), (0, 180, 0)):
        for a, b in ((-26, -3.6), (3.6, 26)):
            m.cru("Frente_Lambri", MARMORE_3, [[(a, 0, 0.22), (b, 0, 0.22), (b, 3, 0.22), (a, 3, 0.22)]], (0, 0, 1), weld=0)
            m.box("Frente_Friso", GOLD, (b - a, 0.3, 0.42), pos=((a + b) / 2, 3.05, 0.2))
        m.box("Frente_Cornija", WHITE, (52, 0.9, 0.7), pos=(0, 19.1, 0.3))
        for x, y, w, h in ((-3.45, 4.55, 0.9, 9.1), (3.45, 4.55, 0.9, 9.1), (0, 9.05, 7.8, 0.9)):
            m.box("Frente_Batente", GOLD, (w, h, 0.8), pos=(x, y, 0.3))
        m.prism("Frente_Batente", GOLD, [(-4.4, 0), (4.4, 0), (2.6, 1.5), (0, 2.6), (-2.6, 1.5)], 0.7, pos=(0, 9.6, 0.3), plane="XY")
        for s in (-1, 1):
            m.box("Frente_Porta", VELUDO_2, (2.95, 8.4, 0.4), pos=(s * 1.5, 4.2, -0.75))
            m.box("Frente_Friso", GOLD, (2.0, 3.0, 0.1), pos=(s * 1.5, 5.8, -0.52))
            m.box("Frente_Porta", VELUDO_2, (1.6, 2.6, 0.14), pos=(s * 1.5, 5.8, -0.5))
            m.sphere("Frente_Friso", GOLD, 0.24, pos=(s * 0.35, 4.0, -0.4), segments=8, rings=5)
        def chapa(label, color, w, h, r, z, x=0.0, y=0.0, steps=2, d=0.4):
            m.prism(label, color, lp.rounded_outline([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, steps), d, pos=(x, y, z), plane="XY")
        with m.em((-15.1, 10.8, 0.2)):  # o pastel, retratado como rei
            chapa("Frente_Friso", GOLD, 11.4, 9.4, 1.2, 0.1)
            chapa("Frente_Tela", c(34, 122, 128), 9.8, 7.8, 0.8, 0.26)
            for k in range(8):
                q = math.pi * (k + 0.5) / 8
                m.cru("Frente_Raio", c(70, 168, 160), [[(0, -1.4, 0.5), (4.6 * math.cos(q - 0.1), -1.4 + 4.6 * math.sin(q - 0.1), 0.5), (4.6 * math.cos(q + 0.1), -1.4 + 4.6 * math.sin(q + 0.1), 0.5)]], (0, 0, 1), weld=0)
            chapa("Frente_Almofada", VELUDO, 6.6, 1.5, 0.7, 0.44, 0, -2.4)
            m.prism("Frente_Pastel", c(255, 206, 110), [((3.0 if k % 2 else 2.62) * math.cos(math.pi * k / 16), (2.85 if k % 2 else 2.45) * math.sin(math.pi * k / 16)) for k in range(17)], 0.4, pos=(0, -1.7, 0.55), plane="XY")
            m.prism("Frente_Recheio", c(236, 154, 48), [(2.1 * math.cos(math.pi * k / 7), 1.95 * math.sin(math.pi * k / 7)) for k in range(8)], 0.4, pos=(0, -1.45, 0.8), plane="XY")
            m.prism("Frente_Friso", GOLD, [(-1.0, 0), (1.0, 0), (1.25, 1.1), (0.6, 0.6), (0, 1.35), (-0.6, 0.6), (-1.25, 1.1)], 0.4, pos=(0.2, 1.0, 0.6), rot=(0, 0, -7), plane="XY")
        with m.em((15.1, 10.8, 0.2)):  # a vó, brava, com o chinelo na mão
            pele, cinza = c(238, 178, 132), c(206, 206, 220)
            chapa("Frente_Friso", GOLD, 11.4, 9.4, 1.2, 0.1)
            chapa("Frente_Tela", c(142, 84, 178), 9.8, 7.8, 0.8, 0.26)
            chapa("Frente_Vestido", c(250, 126, 160), 5.4, 3.0, 1.4, 0.44, -0.8, -2.2)
            m.cylinder("Frente_Cabelo", cinza, 0.4, 1.95, pos=(-0.8, 1.0, 0.4), axis="Z", segments=12)
            m.cylinder("Frente_Cabelo", cinza, 0.4, 0.8, pos=(-0.8, 3.0, 0.4), axis="Z", segments=9)
            m.cylinder("Frente_Rosto", pele, 0.4, 1.6, pos=(-0.8, 0.6, 0.55), axis="Z", segments=12)
            for x in (-1.45, -0.15):
                m.cylinder("Frente_Oculos", INK, 0.2, 0.6, pos=(x, 0.75, 0.78), axis="Z", segments=9)
                m.cylinder("Frente_Lente", WHITE, 0.2, 0.44, pos=(x, 0.75, 0.84), axis="Z", segments=8)
                m.disco("Frente_Oculos", INK, (x + 0.12, 0.7, 0.97), 0.18, 6, v=(0, 1, 0), toward=(0, 0, 1))
                m.box("Frente_Oculos", INK, (0.9, 0.2, 0.2), pos=(x, 1.5, 0.84), rot=(0, 0, -20 if x < -1 else 20))
            m.box("Frente_Rosto", pele, (0.9, 3.0, 0.4), pos=(2.4, -0.7, 0.5), rot=(0, 0, -24))
            with m.em((3.3, 1.7, 0.7), (0, 0, -30)):
                chapa("Frente_Chinelo", c(44, 122, 232), 1.3, 2.9, 0.6, 0)
                m.sweep("Frente_Tira", WHITE, [(-0.5, -0.1, 0.2), (0, 0.9, 0.42), (0.5, -0.1, 0.2)], 0.12, segments=4)
    m.pivot()
    return m


def build():
    return [pedestal(), pilha1(), pilha2(), pilha3(), mansao()]


if __name__ == "__main__":
    lp.run(build)
