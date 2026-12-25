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
    cx, cz, a, b, half = 21.6, -33.0, 9.55, 8.0, 2.1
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
            count = (11 if side < 0 else 7) if s > 0 else 3  # a da direita fica atrás da máquina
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
        if side > 0:  # a corda de veludo fecha a subida (na da esquerda, quem fecha é o caramelo de ouro)
            m.sweep("Corda", NOITE, [(10.4, 2.9, -32.75), (11.2, 2.2, -32.65), (12.05, 1.95, -32.6), (12.9, 2.2, -32.65), (13.7, 2.9, -32.75)], 0.2, segments=4)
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


def caramelo_rei(m, pos, turn, tam=1.0):
    """A estátua do vira-lata caramelo, toda de ouro, sentada no pedestal: a coroa torta, a corrente e a medalha com a nossa máscara."""
    with m.em(pos, (0, turn, 0), tam):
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
                m.sphere("Estatua", GOLD, 1.35, pos=(s * 0.95, 1.25, -0.55), scale=(0.84, 0.98, 1.15), segments=8, rings=5)
                m.capsule("Estatua", GOLD, 1.7, 0.46, pos=(s * 1.4, 0.42, 0.75), rot=(90, s * 14, 0), segments=7, rings=2)
                m.cylinder("Estatua", GOLD, 2.8, 0.42, radius2=0.52, pos=(s * 0.62, 1.7, 1.0), rot=(-10, 0, 0), segments=8)
                m.sphere("Estatua", GOLD, 0.56, pos=(s * 0.62, 0.36, 1.55), scale=(1, 0.68, 1.3), segments=8, rings=4)
                m.sphere("EstatuaOrelha", GOLD_DARK, 0.86, pos=(s * 1.24, 5.05, 0.35), rot=(6, 0, s * 20), scale=(0.3, 1.1, 0.68), segments=6, rings=4)
                m.sphere("Olho", INK, 0.2, pos=(s * 0.46, 5.32, 1.72), scale=(0.9, 1.25, 0.5), segments=6, rings=4)
                m.sphere("Brilho", WHITE, 0.08, pos=(s * 0.46 + 0.07, 5.42, 1.82), segments=4, rings=2)
            m.capsule("Estatua", GOLD, 4.1, 1.5, radius2=1.05, pos=(0, 2.25, 0.02), rot=(13, 0, 0), segments=9, rings=2)
            m.sphere("EstatuaPeito", GOLD_LIGHT, 0.95, pos=(0, 2.75, 0.82), scale=(0.8, 1.25, 0.6), segments=7, rings=4)
            m.sphere("Estatua", GOLD, 1.32, pos=(0, 5.1, 0.65), scale=(1.0, 0.95, 0.98), segments=11, rings=7)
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
        m.lathe("Bacia", WHITE, [(5.0, 0.0), (5.1, 1.0), (5.5, 1.75), (4.8, 1.75), (4.7, 1.0)], segments=14)
        m.disco("Lago", agua, (0, 1.45, 0), 4.85, 14, **NEON)
        m.lathe("Bacia", WHITE, [(1.4, 1.0), (0.66, 2.4), (0.62, 3.9), (3.2, 5.85), (2.8, 5.85)], segments=11)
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
            for k in range(1, 5):
                m.lathe("Balaustre", WHITE, [(0.2, 0.3), (0.44, 1.0), (0.18, 2.4)], pos=(s * (x0 + (x1 - x0) * k / 5), 0, -53.0), segments=4)
        for x, z, r in ((8.2, -56.0, 1.3), (13.5, -57.5, 1.6), (21.5, -56.4, 1.8)):
            m.sphere("Arbusto", c(46, 138, 88), r, pos=(s * x, -1.0, z), scale=(1.25, 0.95, 1), segments=7, rings=3)
        for x, z, h, seed in ((10.4, -59.5, 17.5, 1), (17.8, -62.0, 19.5, 2), (24.5, -57.0, 16.5, 3)):
            palmeira(m, (s * x, -1.4, z), h, seed + 7 * (s > 0), c(232, 214, 200), c(96, 190, 104), [c(44, 150, 96), c(70, 184, 112)], folhas=7, r=5.6)


def nicho_da_maquina(m):
    """O lugar da máquina de dinheiro (X 10,5 a 26, Z -31 a -16): tudo rente na parede e no chão até 14 de altura; em cima, o brasão da família."""
    uz, a, b, v = -23.5, 6.9, 4.3, 13.4  # o meio, a meia largura e o arco abatido
    arcoz = lambda f: [(uz - a - f, 0)] + [(uz - (a + f) * math.cos(math.pi * k / 14), v + (b + f) * math.sin(math.pi * k / 14)) for k in range(15)] + [(uz + a + f, 0)]  # noqa: E731
    m.cru("Lambri", MARMORE_3, [[(q0, 0, 0.02), (q1, 0, 0.02), (q1, 3.0, 0.02), (q0, 3.0, 0.02)] for q0, q1 in ((-31.05, uz - a), (uz + a, -15.95))], (0, 0, 1), weld=0)
    for color, y, h, d in ((WHITE, 19.1, 0.9, 0.7), (WHITE, 19.75, 0.5, 1.2), (GOLD, 18.5, 0.22, 0.5)):
        m.box("Cornija", color, (15.1, h, d), pos=(uz, y, d / 2 - 0.05))
    m.cru("NichoMaquina", NOITE, [[(u, y, 0.03) for u, y in arcoz(0)]], (0, 0, 1), weld=0)
    m.fita("NichoAro", GOLD, [(u, y, 0.05) for u, y in arcoz(0.0)], [(u, y, 0.05) for u, y in arcoz(0.42)], (0, 0, 1))
    for u, y, t in ((-28.6, 13.3, 0.7), (-18.4, 13.3, 0.7), (-29.2, 9.4, 0.5), (-17.8, 9.4, 0.5), (-27.0, 15.4, 0.45), (-20.0, 15.4, 0.45)):  # as estrelas do papel de parede
        m.cru("NichoAro", GOLD, [[(u + (t if k % 2 == 0 else t * 0.34) * math.cos(math.pi * k / 4), y + 1.25 * (t if k % 2 == 0 else t * 0.34) * math.sin(math.pi * k / 4), 0.05) for k in range(8)]], (0, 0, 1), weld=0)
    with m.em((uz, 16.0, 0.3)):  # o brasão: o chinelo coroado
        m.slab("Brasao", GOLD, [(-1.7, 1.5), (1.7, 1.5), (1.7, -0.1), (1.0, -1.3), (0, -1.9), (-1.0, -1.3), (-1.7, -0.1)], 0.5, plane="XY", bevel=0.14, segments=1)
        m.prism("BrasaoFundo", VELUDO, [(-1.35, 1.2), (1.35, 1.2), (1.35, -0.05), (0.8, -1.05), (0, -1.5), (-0.8, -1.05), (-1.35, -0.05)], 0.2, pos=(0, 0, 0.26), plane="XY")
        with m.em((0, -0.08, 0.42), (0, 0, -24)):
            m.prism("Chinelo", c(44, 122, 232), lp.rounded_outline([(-0.42, -1.05), (0.42, -1.05), (0.5, 1.05), (-0.5, 1.05)], 0.42, 2), 0.2, plane="XY")
            m.sweep("Tira", WHITE, [(-0.4, -0.1, 0.1), (-0.2, 0.34, 0.3), (0, 0.7, 0.16), (0.2, 0.34, 0.3), (0.4, -0.1, 0.1)], 0.09, segments=4)
        m.prism("Coroa", GOLD, [(-1.2, 0), (1.2, 0), (1.45, 1.1), (0.68, 0.6), (0, 1.35), (-0.68, 0.6), (-1.45, 1.1)], 0.5, pos=(0, 1.5, 0.05), plane="XY")


def medalhao(m, x, z):
    """O chão da máquina: o medalhão azul com o aro e a estrela de ouro, tudo rente (até 0,14)."""
    m.disco("Rosacea", NOITE, (x, 0.08, z), 7.2, 24)
    for r0, r1, color in ((7.2, 6.86, GOLD), (6.3, 5.6, MARMORE)):
        m.anel("Rosacea", color, (x, 0, z), r1, r0, 24, y=0.1)
    for k in range(8):
        q, half = 2 * math.pi * k / 8, math.pi / 8
        for s, color in ((-1, GOLD), (1, GOLD_LIGHT)):
            m.cru("Raio", color, [[(x, 0.13, z), (x + 5.0 * math.cos(q), 0.13, z + 5.0 * math.sin(q)), (x + 2.0 * math.cos(q + s * half), 0.13, z + 2.0 * math.sin(q + s * half))]], PISO, weld=0)
    with m.em((12.2, 0, -14.6)):  # o lampião pendurado que ilumina a máquina
        m.cylinder("Lampiao", GOLD, 4.0, 0.09, pos=(0, 18.0, 0), segments=5)
        m.lathe("Lampiao", GOLD, [(0.12, 16.9), (0.5, 16.55), (1.0, 15.9), (0.86, 15.8)], segments=8)
        m.sphere("Luz_Maquina", CHAMA, 0.74, pos=(0, 15.5, 0), segments=8, rings=5, **NEON)
        m.sphere("Cristal", CRISTAL, 0.26, pos=(0, 14.5, 0), scale=(0.8, 1.7, 0.8), segments=4, rings=2)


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
    medalhao(m, 18.2, -23.5)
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
    # ---- o outro lado: o lugar da máquina de dinheiro, o patrão no quadro e a banheira
    m.cru("Parede", MARMORE, [[(X1, 0, 0), (X1, 0, Z0), (X1, H, Z0), (X1, H, 0)]], (-1, 0, 0), weld=0)
    with m.em((X1, 0, 0), (0, -90, 0)):
        rodape(m, -44, -31.05)
        rodape(m, -15.95, 0)
        for u in (-36.6, -32.08, -14.92, -3.6):
            pilastra(m, u)
        nicho_da_maquina(m)
        with m.em((-9.2, 11.4, 0.3)):  # o retrato: o patrão de máscara, coroa e bigode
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
    caramelo_rei(m, (-11.6, 0, -30.4), 16, 0.68)
    banheira(m, (18.7, 0, -9.7), -56, 0.82)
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


# ---------------------------------------------------------------------------
# 3: o SOBRADO DO CHEFE
# ---------------------------------------------------------------------------

ROSA, CIANO, ROXO, LIMA, AMBAR = c(238, 50, 140), c(44, 182, 236), c(124, 66, 236), c(136, 220, 70), c(255, 180, 66)
GRAFITE, CROMO, CREME = c(46, 42, 72), c(204, 212, 232), c(255, 238, 206)
PETROLEO = c(26, 76, 98)
TABUAS = (c(160, 94, 60), c(140, 80, 54), c(178, 108, 70))
TIJOLO, TIJOLO_2, TIJOLO_3 = c(150, 66, 58), c(124, 50, 52), c(178, 88, 70)
CHAPA, CHAPA_2 = c(40, 38, 78), c(56, 50, 102)
PELE, LARANJA, AZUL, AMARELO = c(238, 178, 128), c(255, 132, 48), c(44, 122, 232), c(255, 206, 80)
AREIA, CEREJA, VIOLETA, MADEIRA = c(246, 214, 150), c(206, 44, 84), c(66, 44, 118), c(112, 62, 50)
FOLHA, FOLHA_2, FRITO = c(40, 164, 116), c(64, 196, 126), c(234, 154, 66)
# as cores de neon que se repetem (uma peça só para cada uma): a água, a luz quente e as faixas do céu, que também pintam os morros e as torres
AGUAS = (c(10, 56, 124), c(14, 92, 160), c(30, 138, 196))
BULBO, LUZ_FUNDA = c(255, 214, 130), c(170, 84, 30)
NOITES = (c(15, 16, 59), c(18, 20, 69), c(24, 26, 84), c(30, 31, 99), c(40, 37, 115), c(55, 41, 127))
CIDADE = dict(alto=12.0, pe=-5.0)  # o chão da cidade: sobe pouco
# as letras de tubo de neon: a largura e os traços, numa caixa de altura 1
TUBOS = {
    "L": (0.5, [[(0, 1), (0, 0), (0.5, 0)]]),
    "A": (0.68, [[(0, 0), (0.34, 1), (0.68, 0)], [(0.14, 0.34), (0.54, 0.34)]]),
    "R": (0.6, [[(0, 0), (0, 1), (0.4, 1), (0.58, 0.85), (0.58, 0.65), (0.4, 0.5), (0, 0.5)], [(0.32, 0.5), (0.6, 0)]]),
    "D": (0.62, [[(0, 0), (0, 1), (0.36, 1), (0.62, 0.74), (0.62, 0.26), (0.36, 0), (-0.02, 0)]]),
    "O": (0.66, [[(0.33, 0), (0.12, 0.08), (0, 0.3), (0, 0.7), (0.12, 0.92), (0.33, 1), (0.54, 0.92), (0.66, 0.7), (0.66, 0.3), (0.54, 0.08), (0.31, 0)]]),
    "C": (0.6, [[(0.6, 0.8), (0.42, 1), (0.2, 1), (0, 0.76), (0, 0.24), (0.2, 0), (0.42, 0), (0.6, 0.2)]]),
    "E": (0.52, [[(0.52, 1), (0, 1), (0, 0), (0.52, 0)], [(0, 0.52), (0.42, 0.52)]]),
    "G": (0.64, [[(0.6, 0.82), (0.42, 1), (0.2, 1), (0, 0.76), (0, 0.24), (0.2, 0), (0.44, 0), (0.64, 0.2), (0.64, 0.46), (0.38, 0.46)]]),
    "P": (0.6, [[(0, 0), (0, 1), (0.4, 1), (0.6, 0.84), (0.6, 0.62), (0.4, 0.46), (0, 0.46)]]),
    "S": (0.6, [[(0.58, 0.82), (0.42, 1), (0.18, 1), (0, 0.84), (0, 0.66), (0.14, 0.53), (0.46, 0.47), (0.6, 0.34), (0.6, 0.16), (0.42, 0), (0.18, 0), (0.02, 0.18)]]),
    "U": (0.62, [[(0, 1), (0, 0.24), (0.18, 0), (0.44, 0), (0.62, 0.24), (0.62, 1)]]),
    # as do letreiro em inglês (CasasIngles)
    "H": (0.6, [[(0, 0), (0, 1)], [(0.6, 0), (0.6, 1)], [(0, 0.5), (0.6, 0.5)]]),
    "I": (0.0, [[(0, 0), (0, 1)]]),
    "M": (0.8, [[(0, 0), (0, 1), (0.4, 0.36), (0.8, 1), (0.8, 0)]]),
    "T": (0.62, [[(0, 1), (0.62, 1)], [(0.31, 1), (0.31, 0)]]),
    "W": (0.94, [[(0, 1), (0.22, 0), (0.47, 0.72), (0.72, 0), (0.94, 1)]]),
}


def neon_texto(m, label, color, text, pos, h, r=0.14, gap=0.3):
    """O texto de cano de neon (traços de 4 lados). pos: o meio da linha de baixo."""
    x = -(sum(TUBOS[ch][0] if ch != " " else 0.34 for ch in text) + gap * (len(text) - 1)) / 2
    for ch in text:
        wide, lines = TUBOS[ch] if ch != " " else (0.34, [])
        for line in lines:
            m.sweep(label, color, [(pos[0] + (x + u) * h, pos[1] + v * h, pos[2]) for u, v in line], r, segments=4, **NEON)
        x += wide + gap


def casco(n=14, folga=0.0):
    """O corte do teto de galpão (uma superelipse): da parede esquerda, em y = 11, ao alto, em y = 20, e à parede direita."""
    out = []
    for k in range(n + 1):
        x, y = math.cos(math.pi * k / n), math.sin(math.pi * k / n)
        out.append((-(26 - folga) * math.copysign(abs(x) ** (2 / 3), x), 11 + (9 - folga) * abs(y) ** (2 / 3)))
    return out


def costela(m, z, color, n=12, rente=False):
    """A costela do galpão: a viga de aço que sobe pelas paredes, com a fita de neon dos dois lados. De frente, viram um túnel de luz até o cofre.
    rente: do lado direito ela para num apoio acima de 14 (embaixo é o lugar da máquina de dinheiro)."""
    def linha(f, w):
        pts = [(-26 + f, 0.0)] + casco(n, f) + [(26 - f, 0.0)]
        return [(x, y, w) for x, y in (pts[:-2] if rente else pts)]
    if rente:
        m.box("Costela", GRAFITE, (1.5, 0.5, 1.4), pos=(25.0, 14.46, z), rot=(0, 0, 22))
    for s in (-1, 1):
        m.fita("Costela", GRAFITE, linha(0, z + s * 0.5), linha(0.85, z + s * 0.5), (0, 0, s))
        m.fita("Led", color, linha(0.26, z + s * 0.54), linha(0.56, z + s * 0.54), (0, 0, s), **NEON)
    m.fita("Costela", GRAFITE, linha(0.85, z - 0.5), linha(0.85, z + 0.5), lambda q: Vector((0, min(q.y, 11), z)) - q)


def chapa(m, label, color, w, h, r, z, x=0.0, y=0.0, steps=2, d=0.4, **mat):
    """A chapa de cantos redondos em pé, olhando para +Z."""
    m.prism(label, color, lp.rounded_outline([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, steps), d, pos=(x, y, z), plane="XY", **mat)


def contorno(m, label, color, w, h, r, t, z, x=0.0, y=0.0, steps=2, **mat):
    """O filete em volta de uma chapa de cantos redondos (só a frente)."""
    out, ins = (lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], q, steps) for a, b, q in ((w / 2, h / 2, r), (w / 2 - t, h / 2 - t, max(0.1, r - t))))
    line = [[(x + u, y + v, z) for u, v in ring + ring[:1]] for ring in (out, ins)]
    m.fita(label, color, line[0], line[1], (0, 0, 1), **mat)


def peixe(m, label, cor, cor2, size, pos, yaw):
    """O peixinho ladrão: gordo, de máscara, nadando para +X."""
    with m.em(pos, (0, yaw, 0), size):
        m.sphere(label, cor, 0.6, scale=(1.25, 0.95, 0.6), segments=8, rings=5)
        m.prism(label, cor2, [(-0.62, 0), (-1.4, 0.6), (-1.15, 0), (-1.4, -0.6)], 0.14, plane="XY")
        m.prism(label, cor2, [(0.3, 0.45), (-0.5, 0.4), (-0.42, 0.95)], 0.12, plane="XY")
        m.box(label, INK, (0.36, 0.27, 0.74), pos=(0.4, 0.12, 0))
        for s in (-1, 1):
            m.box(label, WHITE, (0.16, 0.16, 0.05), pos=(0.44, 0.13, s * 0.37))


def escafandrista(m, pos, yaw):
    """O escafandrista de brinquedo: capacete de cobre, botas de chumbo e o saquinho do dinheiro que ele achou."""
    traje, cobre = AREIA, c(226, 122, 66)
    with m.em(pos, (0, yaw, 0)):
        for s in (-1, 1):
            m.barra("Bota", GRAFITE, (0.52, 0.4, 0.86), pos=(s * 0.38, 0.2, 0.12), r=0.12)
            m.cylinder("Traje", traje, 1.0, 0.3, radius2=0.34, pos=(s * 0.36, 0.86, 0), segments=7)
            m.tube("Traje", traje, [(s * 0.5, 2.3, 0), (s * 1.02, 1.9, 0.18), (s * 1.12, 1.42, 0.6)], 0.22, segments=6, cap_rings=1)
            m.sphere("Bota", GRAFITE, 0.26, pos=(s * 1.12, 1.34, 0.72), segments=6, rings=4)
            m.cylinder("Cobre", cobre, 1.86, 0.2, pos=(0, 3.2, 0), axis="X", segments=6) if s > 0 else None
        m.capsule("Traje", traje, 1.8, 0.66, radius2=0.56, pos=(0, 1.86, 0), segments=9, rings=2)
        m.cylinder("Bota", GRAFITE, 0.22, 0.68, pos=(0, 1.34, 0), segments=9)
        m.cylinder("Cobre", cobre, 0.3, 0.78, pos=(0, 2.5, 0), segments=10)
        m.sphere("Cobre", cobre, 0.86, pos=(0, 3.2, 0), segments=11, rings=8)
        m.cylinder("AroVisor", CROMO, 0.3, 0.56, pos=(0, 3.22, 0.72), axis="Z", segments=11)
        m.cylinder("Visor", INK, 0.32, 0.44, pos=(0, 3.22, 0.74), axis="Z", segments=9)
        for s in (-1, 1):
            m.sphere("Olho", WHITE, 0.14, pos=(s * 0.17, 3.26, 0.9), scale=(0.9, 1.2, 0.4), segments=6, rings=3)
        m.sweep("Mangueira", cobre, [(0, 3.95, -0.2), (0.5, 4.9, -0.5), (-0.3, 6.3, -0.3), (0.2, 7.7, -0.2), (0, 9.4, 0)], 0.1, segments=4)
        m.sphere("Saquinho", ROXO, 0.44, pos=(1.2, 0.98, 0.8), scale=(1, 1.1, 0.9), segments=7, rings=5)
        m.cylinder("Saquinho", ROXO, 0.26, 0.12, radius2=0.26, pos=(1.2, 1.5, 0.8), segments=6)


def aquario(m, pos, yaw):
    """A coluna de aquário: a água acesa por trás, os corais, o baú, o escafandrista e os peixes em roda."""
    x, y, z = pos
    m.spin("Gira_Peixe", (x, 0, z), (0, 1, 0))
    r = 3.5
    with m.em(pos, (0, yaw, 0)):
        m.lathe("AquaBase", GRAFITE, [(4.1, 0), (4.1, 0.5), (3.7, 0.9), (3.7, 1.75), (3.3, 1.75)], segments=14)
        m.lathe("AquaBase", GRAFITE, [(3.3, 10.3), (3.75, 10.3), (3.75, 11.1), (3.2, 11.9), (1.0, 12.3), (0.9, 18.6)], segments=14)
        for h in (1.6, 10.42):
            m.cylinder("AquaLed", CIANO, 0.2, 3.84, pos=(0, h, 0), segments=14, **NEON)
        back = [math.pi * (1 + k / 10) for k in range(-1, 12)]
        ring = [[(q * math.cos(a), h, q * math.sin(a)) for a in back] for q, h in ((r - 0.1, 1.7), (r - 0.1, 4.4), (r - 0.1, 7.4), (r - 0.1, 10.35))]
        for lo, hi, tone in zip(ring, ring[1:], AGUAS):
            m.fita("Agua", tone, lo, hi, lambda q: Vector((0, q.y, 0)) - q, **NEON)
        full = [2 * math.pi * k / 16 for k in range(17)]
        m.fita("Vidro_Aqua", c(150, 220, 255), *[[(r * math.cos(a), h, r * math.sin(a)) for a in full] for h in (1.7, 10.35)], lambda q: Vector((q.x, 0, q.z)), **GLASS)
        m.dome("Areia", AREIA, r - 0.12, 0.8, pos=(0, 1.72, 0), segments=14, rings=2)
        for a, q, s in ((200, 2.3, 1.0), (262, 2.7, 0.8), (330, 2.4, 0.9)):
            with m.em((q * math.cos(math.radians(a)), 1.9, q * math.sin(math.radians(a))), (0, a, 0), s):
                m.tube("Coral", ROSA, [(0, 0, 0), (0.1, 1.2, 0), (-0.25, 2.3, 0.1)], [0.32, 0.24, 0.2], segments=5, cap_rings=1)
                m.tube("Coral", ROSA, [(0.05, 0.9, 0), (0.6, 1.5, 0.1), (0.7, 2.2, 0)], [0.22, 0.2, 0.17], segments=5, cap_rings=1)
                m.tube("Coral", ROSA, [(-0.05, 1.2, 0), (-0.6, 1.7, -0.1), (-0.8, 2.1, 0)], [0.2, 0.18, 0.15], segments=5, cap_rings=1)
        for a, q, h in ((230, 2.6, 4.4), (246, 2.2, 3.2), (300, 2.7, 4.9), (314, 2.5, 3.6), (170, 2.6, 3.4)):  # as algas
            ox, oz = q * math.cos(math.radians(a)), q * math.sin(math.radians(a))
            spine = [(ox + 0.28 * math.sin(k * 1.4 + a), 2.0 + h * k / 5, oz) for k in range(6)]
            wide = [0.26, 0.34, 0.3, 0.26, 0.18, 0.03]
            m.fita("Alga", FOLHA_2, [(p[0] - w, p[1], p[2]) for p, w in zip(spine, wide)], [(p[0] + w, p[1], p[2]) for p, w in zip(spine, wide)], (0, 0, 1))
        with m.em((-1.5, 2.3, 1.7), (0, 28, 6)):  # o baú aberto
            m.box("Bau", TABUAS[1], (1.4, 0.7, 0.9), pos=(0, 0.3, 0))
            m.box("BauFerro", GRAFITE, (0.2, 0.76, 0.96), pos=(0, 0.3, 0))
            m.dome("BauOuro", AMBAR, 0.62, 0.42, pos=(0, 0.62, 0), segments=8, rings=2)
            m.barra("Bau", TABUAS[1], (1.4, 0.4, 0.92), pos=(0, 1.1, -0.52), r=0.18, rot=(-62, 0, 0), axis="X")
        escafandrista(m, (0.5, 2.4, 0.3), 4)
        for bx, by, bz, q in ((0.7, 7.2, 1.2, 0.2), (0.35, 8.3, 1.0, 0.28), (0.8, 9.3, 0.9, 0.22), (-1.9, 6.0, 0.6, 0.18), (-1.6, 7.0, 0.8, 0.24)):
            m.sphere("Pisca_Bolha", c(206, 246, 255), q, pos=(bx, by, bz), segments=6, rings=3)
        m.sphere("Luz_Aquario", CIANO, 0.7, pos=(0, 10.3, 0), scale=(1, 0.5, 1), segments=8, rings=4, **NEON)
    for cor, cor2, size, h, q, ang in ((LARANJA, WHITE, 1.0, 5.6, 2.5, 74), (ROXO, LARANJA, 1.2, 7.5, 2.2, 122), (LARANJA, WHITE, 0.8, 9.0, 2.3, 100)):
        for k in range(2):
            a = ang + 180 * k
            peixe(m, "Gira_Peixe", cor, cor2, size, (x + q * math.cos(math.radians(a)), h, z + q * math.sin(math.radians(a))), 90 - a)


def jukebox(m, pos, yaw):
    """A jukebox: a caixa de arco com os canos de neon e o disco girando na frente (yaw 0 ou 180: o disco roda em Z)."""
    x, y, z = pos
    m.spin("Giraz_Disco", (x, y + 4.55, z), (0, 0, 1))
    with m.em(pos, (0, yaw, 0)):
        m.barra("JukeBase", GRAFITE, (5.2, 0.6, 2.9), pos=(0, 0.3, 0), r=0.2)
        out = arco(0, 2.4, 0.5, 4.4, 10)
        m.prism("Juke", CEREJA, out, 2.3, plane="XY")
        with m.em((0, 0, 1.15)):
            guarnicao(m, "Pisca_JukeA", ROSA, 0, 2.4, 0.5, 4.4, -0.42, -0.08, 0.3, n=10, **NEON)
            guarnicao(m, "Pisca_Pastel", AMBAR, 0, 2.4, 0.5, 4.4, -0.88, -0.56, 0.22, n=10, **NEON)
            m.cru("JukeFundo", INK, [[(u, v, 0.05) for u, v in arco(0, 1.5, 2.7, 4.4, 10)]], (0, 0, 1), weld=0)
            m.barra("JukePainel", CROMO, (3.0, 0.5, 0.5), pos=(0, 2.5, 0.2), r=0.12, axis="X")
            for k, tone in enumerate((LIMA, AMBAR, CIANO, ROSA, LIMA)):
                m.box("JukeBotao", tone, (0.36, 0.24, 0.2), pos=(-1.0 + 0.5 * k, 2.55, 0.5), **NEON)
            m.box("JukeGrade", INK, (3.0, 1.5, 0.1), pos=(0, 1.42, 0.05))
            for k in range(5):
                m.box("JukePainel", CROMO, (0.18, 1.4, 0.2), pos=(-1.16 + 0.58 * k, 1.42, 0.12))
        with m.em((0, 4.55, 1.32)):  # o disco
            m.cylinder("Giraz_Disco", INK, 0.12, 1.36, axis="Z", segments=18)
            m.cylinder("Giraz_Disco", ROSA, 0.16, 0.5, axis="Z", segments=10)
            for s in (0, 180):  # o brilho do vinil: é o que mostra que ele roda
                with m.em(rot=(0, 0, s)):
                    m.cru("Giraz_Disco", ROSA, [[(0.56 * math.cos(a), 0.56 * math.sin(a), 0.07), (1.26 * math.cos(a), 1.26 * math.sin(a), 0.07),
                                                            (1.26 * math.cos(a + 0.5), 1.26 * math.sin(a + 0.5), 0.07), (0.56 * math.cos(a + 0.5), 0.56 * math.sin(a + 0.5), 0.07)]
                                                           for a in (0.3,)], (0, 0, 1), weld=0)
        for s, h, q in ((-1, 8.0, 0), (1, 8.9, 14)):  # as notas musicais
            with m.em((s * 1.5 + 0.3, h, 0.4), (0, 0, q)):
                m.sphere("Pisca_Nota", CIANO, 0.36, pos=(-0.22, 0, 0), scale=(1.2, 0.85, 0.7), segments=6, rings=3, **NEON)
                m.box("Pisca_Nota", CIANO, (0.12, 1.3, 0.14), pos=(0.1, 0.66, 0), **NEON)
                m.box("Pisca_Nota", CIANO, (0.55, 0.2, 0.14), pos=(0.34, 1.2, 0), rot=(0, 0, -28), **NEON)


def sinuca(m, pos, yaw, tam=1.0):
    """A mesa de sinuca, com a luminária de três cúpulas em cima e um chinelo esquecido no pano."""
    x, y, z = pos
    a, b = 2.9, 5.1
    pano, madeira = FOLHA, TIJOLO
    m.spin("Balanca_Sinuca", (x, 19.4 * tam, z), (0, 0, 1))
    with m.em(pos, (0, yaw, 0), tam):
        def borda(q, h, r):
            pts = lp.rounded_outline([(-a + q, -b + q), (a - q, -b + q), (a - q, b - q), (-a + q, b - q)], r, 3)
            return [(u, h, v) for u, v in pts + pts[:1]]
        sai = lambda q: Vector((q.x / a, 0, q.z / b))  # noqa: E731
        m.fita("Mesa", madeira, borda(0.0, 2.3, 0.9), borda(0.0, 3.3, 0.9), sai)
        m.fita("Mesa", madeira, borda(0.5, 1.8, 0.8), borda(0.0, 2.3, 0.9), sai)
        m.cru("Mesa", madeira, [borda(0.5, 1.8, 0.8)[:-1]], TETO, weld=0)
        m.fita("Mesa", madeira, borda(0.0, 3.3, 0.9), borda(0.56, 3.36, 0.7), PISO)
        m.fita("Pano", pano, borda(0.56, 3.36, 0.7), borda(0.86, 3.06, 0.6), PISO)
        m.cru("Pano", pano, [borda(0.86, 3.06, 0.6)[:-1]], PISO, weld=0)
        for u in (-a + 0.62, a - 0.62):
            for v in (-b + 0.62, 0, b - 0.62):
                m.disco("Cacapa", CROMO, (u, 3.39, v), 0.52, 10)
                m.disco("Cacapa", INK, (u, 3.41, v), 0.38, 8)
        for u in (-1.9, 1.9):
            for v in (-3.9, 3.9):
                m.lathe("Mesa", madeira, [(0.5, 0), (0.3, 0.7), (0.58, 1.3), (0.58, 2.0)], pos=(u, 0, v), segments=7)
        tons = [RED, AMBAR, CIANO, ROSA, INK, LIMA, ROXO, LARANJA, WHITE, RED]
        spots = [(q * 0.27 - k * 0.27 + 0.0, 1.2 + 0.47 * k) for k in range(4) for q in range(0, 2 * k + 1, 2)]
        for (u, v), tone in zip(spots, tons):
            m.sphere("Bola", tone, 0.27, pos=(u, 3.32, v), segments=6, rings=4)
        for u, v, tone in ((-0.3, -2.9, WHITE), (1.3, -1.0, LIMA), (-1.4, 0.2, ROSA)):
            m.sphere("Bola", tone, 0.27, pos=(u, 3.32, v), segments=6, rings=4)
        m.cylinder("Taco", CREME, 6.4, 0.06, radius2=0.12, pos=(0.6, 3.62, 3.2), rot=(-86, 14, 0), segments=5)
        with m.em((1.0, 3.16, -3.0), (0, 40, 0)):
            m.prism("Chinelo", AZUL, lp.rounded_outline([(-0.4, -1.0), (0.4, -1.0), (0.48, 1.0), (-0.48, 1.0)], 0.4, 2), 0.2, plane="XZ")
            m.sweep("ChineloTira", WHITE, [(-0.4, 0.1, -0.1), (-0.2, 0.36, 0.4), (0, 0.12, 0.75), (0.2, 0.36, 0.4), (0.4, 0.1, -0.1)], 0.08, segments=4)
        # a luminária
        m.barra("Balanca_Sinuca", GRAFITE, (0.4, 0.4, 7.2), pos=(0, 9.7, 0), r=0.12)
        for v in (-3.2, 3.2):
            m.box("Balanca_Sinuca", GRAFITE, (0.1, 9.7, 0.1), pos=(0, 14.65, v))
        for v in (-2.5, 0, 2.5):
            m.lathe("Balanca_Sinuca", ROSA, [(0.2, 9.6), (0.42, 9.3), (1.15, 8.45), (1.2, 8.2)], pos=(0, 0, v), segments=10)
            m.cru("Balanca_Sinuca", BULBO, [[(1.12 * math.cos(-math.pi * k / 5), 8.26, v + 1.12 * math.sin(-math.pi * k / 5)) for k in range(10)]], TETO, weld=0, **NEON)
        m.sphere("Luz_Sinuca", BULBO, 0.34, pos=(0, 8.1, 0), segments=7, rings=4, **NEON)


def bonequinho(m, pos, yaw, roupa, pele=PELE, tam=1.0, policia=False):
    """O bonequinho do golpe na maquete: o corpo de pino, a cabeça e a máscara (ou o quepe)."""
    with m.em(pos, (0, yaw, 0), tam):
        m.lathe("Boneco", roupa, [(0.3, 0), (0.3, 0.1), (0.2, 0.2), (0.26, 0.62), (0.12, 0.86)], segments=7)
        m.sphere("BonecoRosto", pele, 0.25, pos=(0, 1.02, 0), segments=8, rings=4)
        if policia:
            m.cylinder("BonecoQuepe", AZUL, 0.14, 0.24, radius2=0.33, pos=(0, 1.22, 0), segments=7)
        else:
            m.cylinder("BonecoMascara", INK, 0.13, 0.262, pos=(0, 1.06, 0), segments=8)
            for s in (-1, 1):
                m.box("BonecoOlho", WHITE, (0.09, 0.08, 0.04), pos=(s * 0.1, 1.06, 0.25))


def maquete(m, pos, yaw):
    """A mesa do plano: a avenida em miniatura, os bonequinhos do golpe, a viatura e a seta da fuga."""
    with m.em(pos, (0, yaw, 0)):
        m.lathe("MesaPlano", MADEIRA, [(1.9, 0), (1.9, 0.3), (0.6, 0.7), (0.5, 1.7), (3.0, 2.5), (3.12, 2.66), (3.1, 2.88), (2.95, 2.95)], segments=16)
        y = 2.96
        m.disco("Maquete", FOLHA_2, (0, y, 0), 2.95, 18)
        corte = [(2.95 * math.cos(q), y + 0.02, 2.95 * math.sin(q)) for q in [math.radians(-38 + 76 * k / 6) for k in range(7)]]
        m.cru("MaqueteMar", CIANO, [corte], PISO, weld=0)
        m.cru("MaqueteAreia", AREIA, [[(2.02, y + 0.03, -1.85), (2.32, y + 0.03, -1.8), (2.32, y + 0.03, 1.8), (2.02, y + 0.03, 1.85)]], PISO, weld=0)
        m.cru("MaqueteRua", GRAFITE, [[(-2.86, y + 0.03, -0.55), (2.02, y + 0.03, -0.55), (2.02, y + 0.03, 0.55), (-2.86, y + 0.03, 0.55)]], PISO, weld=0)
        m.cru("MaqueteFaixa", AMARELO, [[(u, y + 0.05, -0.05), (u + 0.4, y + 0.05, -0.05), (u + 0.4, y + 0.05, 0.05), (u, y + 0.05, 0.05)] for u in (-2.6, -1.8, -1.0, -0.2, 0.6, 1.4)], PISO, weld=0)
        m.cylinder("MaqueteVulcao", TIJOLO, 1.0, 0.8, radius2=0.3, pos=(-1.95, y + 0.5, -1.35), segments=8)
        m.disco("MaqueteLava", AMBAR, (-1.95, y + 1.02, -1.35), 0.29, 7, **NEON)
        for u, v, w, h, tone, toldo in ((-0.95, -1.25, 0.8, 0.75, AMARELO, RED), (0.1, -1.3, 0.9, 1.05, ROSA, WHITE), (1.25, -1.2, 0.8, 0.7, CIANO, ROXO),
                                        (-1.6, 1.25, 0.8, 0.42, ROXO, LIMA), (-0.5, 1.35, 0.9, 0.5, LARANJA, WHITE), (0.75, 1.3, 0.85, 0.4, LIMA, ROSA)):
            s = 1 if v < 0 else -1
            m.box("Lojinha", tone, (w, h, 0.7), pos=(u, y + h / 2, v))
            m.prism("LojinhaToldo", toldo, [(0, 0.24), (0.42, 0), (0, 0)], w + 0.08, pos=(u, y + h * 0.52, v + s * 0.35), rot=(0, 0 if s > 0 else 180, 0), plane="ZY")
            m.cru("LojinhaPorta", INK, [[(u - 0.14, y + 0.02, v + s * 0.36), (u + 0.14, y + 0.02, v + s * 0.36), (u + 0.14, y + h * 0.46, v + s * 0.36), (u - 0.14, y + h * 0.46, v + s * 0.36)]], (0, 0, s), weld=0)
        with m.em((1.1, y + 0.05, -0.27), (0, 0, 0)):  # a viatura
            m.barra("MiniViatura", WHITE, (0.95, 0.26, 0.42), pos=(0, 0.2, 0), r=0.08, axis="X")
            m.box("MiniViatura2", AZUL, (0.44, 0.2, 0.36), pos=(-0.04, 0.42, 0))
            m.box("Pisca_Sirene", RED, (0.12, 0.1, 0.3), pos=(-0.04, 0.57, 0), **NEON)
        with m.em((-2.05, y + 0.05, 0.27), (0, 0, 0)):  # a kombi da fuga
            m.barra("MiniKombi", AMARELO, (0.95, 0.5, 0.44), pos=(0, 0.33, 0), r=0.12, axis="X")
            m.box("MiniVidro", INK, (0.7, 0.16, 0.46), pos=(0.05, 0.44, 0))
        seta = [(0.25, 0.0), (-0.35, 0.28), (-1.2, 0.18)]
        m.fita("Seta", RED, [(u, y + 0.08, v - 0.07) for u, v in seta], [(u, y + 0.08, v + 0.07) for u, v in seta], PISO)
        m.cru("Seta", RED, [[(-1.15, y + 0.08, -0.06), (-1.55, y + 0.08, 0.2), (-1.15, y + 0.08, 0.42)]], PISO, weld=0)
        for u, v, q, tone, tam in ((0.3, -0.7, 20, GRAFITE, 1.15), (0.72, -0.35, -40, LARANJA, 1.0), (-0.12, -0.32, 70, ROXO, 1.05)):
            bonequinho(m, (u, y + 0.04, v), q, tone, tam=tam)
        bonequinho(m, (1.75, y + 0.04, 0.3), -90, AZUL, tam=1.0, policia=True)


def papagaio(m, pos):
    """O papagaio de tapa-olho no balanço."""
    x, y, z = pos
    m.spin("Balanca_Papagaio", (x, y + 3.4, z), (0, 0, 1))
    lab, verde = "Balanca_Papagaio", c(70, 208, 92)
    with m.em(pos):
        m.sweep(lab, c(255, 222, 70), [(0, 3.4, 0), (0, 2.4, 0)], 0.05, segments=4)
        m.torus(lab, c(255, 222, 70), 1.25, 0.08, pos=(0, 1.15, 0), rot=(90, 0, 0), segments=16, tube_segments=4)
        with m.em((0, -0.05, 0), (0, 24, 0)):
            m.capsule(lab, verde, 1.45, 0.42, radius2=0.36, pos=(0, 0.75, 0), rot=(-10, 0, 0), segments=9, rings=2)
            m.sphere(lab, verde, 0.42, pos=(0, 1.5, 0.12), segments=9, rings=6)
            m.sphere(lab, c(255, 222, 70), 0.3, pos=(0, 1.42, 0.3), scale=(1.1, 0.95, 0.8), segments=7, rings=4)
            m.cylinder(lab, INK, 0.42, 0.18, radius2=0.03, pos=(0, 1.36, 0.6), rot=(125, 0, 0), segments=6)
            m.sphere(lab, WHITE, 0.12, pos=(0.17, 1.6, 0.45), scale=(1, 1.1, 0.5), segments=6, rings=3)
            m.cylinder(lab, INK, 0.08, 0.15, pos=(-0.19, 1.6, 0.44), rot=(90, 0, 0), segments=7)
            m.box(lab, INK, (0.9, 0.06, 0.9), pos=(0, 1.68, 0.1), rot=(0, 0, -12))
            for s, tone in ((-1, RED), (1, RED)):
                m.sphere(lab, tone, 0.44, pos=(s * 0.38, 0.72, -0.1), rot=(-12, 0, s * 6), scale=(0.28, 1.2, 0.72), segments=6, rings=4)
            for u, tone in ((-0.12, RED), (0.12, c(255, 222, 70))):
                m.box(lab, tone, (0.2, 1.3, 0.1), pos=(u, -0.35, -0.32), rot=(14, 0, 0))


def bar(m):
    """O balcão do suco, embaixo do mezanino: as banquetas redondas, a prateleira acesa, a estufa do salgado e o papagaio."""
    x, za, zb = 20.6, -42.6, -33.2
    zm, comp = (za + zb) / 2, zb - za
    def pista(q, h):
        pts = lp.rounded_outline([(-1.2 - q, -comp / 2 - q), (1.2 + q, -comp / 2 - q), (1.2 + q, comp / 2 + q), (-1.2 - q, comp / 2 + q)], 1.15 + q, 4)
        return [(x + u, h, zm + v) for u, v in pts + pts[:1]]
    sai = lambda q: Vector(((q.x - x), 0, (q.z - zm) * 0.12))  # noqa: E731
    m.fita("Balcao", CEREJA, pista(0, 0.4), pista(0, 3.4), sai)
    m.fita("Balcao2", GRAFITE, pista(-0.16, 0), pista(-0.16, 0.4), sai)
    m.fita("Tampo", CREME, pista(0.24, 3.4), pista(0.3, 3.62), sai)
    m.fita("Tampo", CREME, pista(0.3, 3.62), pista(0.16, 3.8), lambda q: sai(q) + Vector((0, 1, 0)))
    m.cru("Tampo", CREME, [pista(0.16, 3.8)[:-1]], PISO, weld=0)
    m.fita("Led", CIANO, pista(0.04, 3.02), pista(0.04, 3.3), sai, **NEON)
    m.fita("Led", CIANO, pista(0.04, 0.44), pista(0.04, 0.62), sai, **NEON)
    for k in range(6):  # os gomos do balcão
        m.cru("Balcao3", CREME, [[(x - 1.24, 0.9, zm - 3.5 + 1.4 * k - 0.32), (x - 1.24, 0.9, zm - 3.5 + 1.4 * k + 0.32), (x - 1.24, 2.75, zm - 3.5 + 1.4 * k + 0.32), (x - 1.24, 2.75, zm - 3.5 + 1.4 * k - 0.32)]], (-1, 0, 0), weld=0)
    for k in range(3):
        p = (17.6, 0, -40.7 + 2.9 * k)
        m.lathe("Banqueta", CROMO, [(1.0, 0), (0.22, 0.34), (0.18, 2.3), (0.98, 2.62), (0.98, 2.8)], pos=p, segments=9)
        m.lathe("BanquetaAssento", ROSA if k % 2 else AMARELO, [(0.94, 2.78), (1.02, 3.0), (0.72, 3.22)], pos=p, segments=9)
    # a prateleira acesa
    with m.em((X1, 0, 0), (0, -90, 0)):
        m.cru("PrateleiraLuz", LUZ_FUNDA, [[(-42.2, 3.9, 0.12), (-33.4, 3.9, 0.12), (-33.4, 9.3, 0.12), (-42.2, 9.3, 0.12)]], (0, 0, 1), weld=0, **NEON)
        contorno(m, "Prateleira", GRAFITE, 9.8, 6.4, 0.5, 0.55, 0.2, -37.8, 6.6)
        for h in (3.9, 6.5):
            m.barra("Prateleira", MADEIRA, (9.0, 0.3, 1.3), pos=(-37.8, h, 0.7), r=0.08, axis="X")
        rng = random.Random(8)
        tons = [RED, LIMA, AMBAR, ROXO, CIANO, ROSA]
        for h in (4.05, 6.65):
            for k in range(5):
                u, q, t = -41.6 + 1.9 * k + rng.uniform(-0.15, 0.15), rng.uniform(0.3, 0.42), rng.uniform(0.9, 1.35)
                m.lathe("Suco", tons[(k + int(h)) % 6], [(q, 0), (q, t), (0.14, t + 0.36), (0.14, t + 0.66)], pos=(u, h, 0.75), segments=6)
    # a estufa do salgado: as coxinhas douradas na luz quente
    with m.em((x, 3.8, -35.0)):
        m.barra("Estufa", CROMO, (1.9, 0.3, 2.7), pos=(0, 0.15, 0), r=0.1)
        m.barra("Estufa", CROMO, (1.9, 0.24, 2.7), pos=(0, 1.9, 0), r=0.1)
        m.box("Vidro_Estufa", c(150, 220, 255), (1.7, 1.5, 2.5), pos=(0, 1.05, 0), **GLASS)
        m.box("EstufaLuz", BULBO, (1.2, 0.08, 2.0), pos=(0, 1.74, 0), **NEON)
        for u, v in ((-0.42, -0.7), (-0.42, 0.1), (-0.42, 0.85), (0.35, -0.3)):
            m.lathe("Coxinha", FRITO, [(0.3, 0), (0.36, 0.25), (0.05, 0.78)], pos=(u, 0.3, v), segments=7)
    with m.em((x, 3.8, -38.8)):  # a suqueira
        m.barra("Estufa", CROMO, (1.5, 0.7, 2.4), pos=(0, 0.35, 0), r=0.14)
        for v, tone in ((-0.6, LARANJA), (0.6, ROXO)):
            m.cylinder("Suqueira", tone, 1.2, 0.5, pos=(0, 1.3, v), segments=9)
            m.dome("Estufa", CROMO, 0.54, 0.3, pos=(0, 1.9, v), segments=9, rings=2)
    for k, z in enumerate((-40.6, -37.6, -34.6)):
        m.box("Fio", GRAFITE, (0.08, 1.6, 0.08), pos=(19.6, 9.2, z))
        m.lathe("Pendente", (ROSA, AMBAR, ROSA)[k], [(0.16, 8.5), (0.3, 8.3), (0.85, 7.5)], pos=(19.6, 0, z), segments=9)
        m.sphere("Luz_Bar" if k == 1 else "Bulbo", BULBO, 0.34, pos=(19.6, 7.5, z), segments=7, rings=4, **NEON)
    papagaio(m, (19.0, 6.6, -32.6))


def fliper(m, pos, yaw, cor, tela, topo):
    """O fliperama: o gabinete de perfil recortado, a tela acesa e o letreiro."""
    with m.em(pos, (0, yaw, 0)):
        perfil = [(-1.1, 0), (1.0, 0), (1.0, 2.0), (1.35, 2.3), (1.3, 2.6), (0.55, 2.9), (0.25, 4.4), (0.75, 4.7), (0.75, 5.4), (-1.1, 5.4)]
        m.prism("Fliper", cor, perfil, 2.3, plane="ZY")
        m.cru("FliperTela", tela, [[(-0.95, 2.98, 0.57), (0.95, 2.98, 0.57), (0.95, 4.3, 0.31), (-0.95, 4.3, 0.31)]], (0, 0.2, 1), weld=0, **NEON)
        m.box("FliperTopo", topo, (2.1, 0.56, 0.1), pos=(0, 5.05, 0.78), **NEON)
        m.box("FliperPainel", INK, (2.2, 0.1, 0.8), pos=(0, 2.52, 0.95), rot=(20, 0, 0))
        m.cylinder("FliperPainel", INK, 0.4, 0.06, pos=(-0.6, 2.75, 1.0), segments=5)
        m.sphere("FliperBola", RED, 0.16, pos=(-0.6, 3.0, 1.0), segments=6, rings=4)
        for u in (0.2, 0.55, 0.9):
            m.cylinder("FliperBola", RED, 0.12, 0.13, pos=(u - 0.05, 2.62, 0.95), rot=(20, 0, 0), segments=6)
        for k, (u, v) in enumerate(((-0.45, 3.8), (0.0, 3.95), (0.45, 3.8), (0.0, 3.3))):  # o joguinho na tela: três viaturas e o ladrão
            m.cru("FliperJogo", CIANO if k == 3 else topo, [[(u - 0.14, v - 0.12, 0.64 - (v - 3) * 0.17), (u + 0.14, v - 0.12, 0.64 - (v - 3) * 0.17), (u + 0.14, v + 0.12, 0.6 - (v - 3) * 0.17), (u - 0.14, v + 0.12, 0.6 - (v - 3) * 0.17)]], (0, 0.2, 1), weld=0, **NEON)


def mezanino(m):
    """O mezanino em cima do bar: os fliperamas, o pufe e a luneta apontada para a avenida; a escada de marinheiro acesa para subir e o cano de bombeiro para fugir."""
    xa, za, zb, h = 18.4, -43.4, -31.2, 10.7
    m.cru("Deck", TABUAS[0], [[(xa, h, za), (X1, h, za), (X1, h, zb), (xa, h, zb)]], PISO, weld=0)
    m.cru("DeckBaixo", MADEIRA, [[(xa, h - 0.7, za), (X1, h - 0.7, za), (X1, h - 0.7, zb), (xa, h - 0.7, zb)]], TETO, weld=0)
    for color, y0, y1, d, mat in ((GRAFITE, h - 0.7, h, 0.0, {}), (ROSA, h - 0.5, h - 0.22, 0.03, NEON)):
        m.cru("DeckTesta", color, [[(xa - d, y0, za), (xa - d, y0, zb), (xa - d, y1, zb), (xa - d, y1, za)]], (-1, 0, 0), weld=0, **mat)
        m.cru("DeckTesta", color, [[(xa, y0, zb + d), (X1, y0, zb + d), (X1, y1, zb + d), (xa, y1, zb + d)]], (0, 0, 1), weld=0, **mat)
    for z in (-34.2, -37.6, -41.0):
        viga(m, "DeckViga", GRAFITE, (X1 - xa, 0.4, 0.4), ((X1 + xa) / 2, h - 0.86, z))
    m.cylinder("Pilar", GRAFITE, h - 0.7, 0.26, pos=(xa + 0.35, (h - 0.7) / 2, zb - 0.45), segments=8)
    # a guarda: aberta na escada (perto da vidraça) e no cano (na quina da frente)
    z0, z1 = -41.2, -33.8
    for z in (z0, (z0 + z1) / 2, z1):
        m.box("Guarda", GRAFITE, (0.16, 2.9, 0.16), pos=(xa + 0.15, h + 1.45, z))
    for x in (20.2, 23.0, 25.6):
        m.box("Guarda", GRAFITE, (0.16, 2.9, 0.16), pos=(x, h + 1.45, zb - 0.2))
    m.barra("Corrimao", CROMO, (0.26, 0.22, z1 - z0), pos=(xa + 0.15, h + 2.95, (z0 + z1) / 2), r=0.07)
    m.barra("Corrimao", CROMO, (5.6, 0.22, 0.26), pos=(22.9, h + 2.95, zb - 0.2), r=0.07, axis="X")
    for y in (0.95, 1.9):
        m.box("Guarda", CROMO, (0.07, 0.07, z1 - z0), pos=(xa + 0.15, h + y, (z0 + z1) / 2))
        m.box("Guarda", CROMO, (5.4, 0.07, 0.07), pos=(22.9, h + y, zb - 0.2))
    for z in (-43.2, -41.7):  # a escada de marinheiro
        m.box("Escada", CROMO, (0.18, 13.4, 0.18), pos=(xa - 0.35, 6.7, z))
    for k in range(9):
        m.box("Degrau", CIANO, (0.16, 0.16, 1.5), pos=(xa - 0.35, 1.2 + 1.18 * k, -42.45), **NEON)
    m.cylinder("Cano", CROMO, 17.4, 0.19, pos=(17.0, 8.7, -32.3), segments=7)  # o cano de bombeiro
    m.torus("Cano2", AMBAR, 1.05, 0.13, pos=(17.0, 0.16, -32.3), segments=12, tube_segments=3, **NEON)
    fliper(m, (23.0, h, -34.2), -66, ROXO, AGUAS[0], AMBAR)
    fliper(m, (23.0, h, -37.4), -80, CEREJA, AGUAS[0], LIMA)
    m.sphere("Pufe", LIMA, 1.35, pos=(21.4, h + 0.75, -40.6), scale=(1.1, 0.72, 1.0), segments=10, rings=6)
    with m.em((19.9, h, -42.2), (0, 190, 0)):  # a luneta
        for q in (30, 150, 270):
            m.sweep("Luneta", GRAFITE, [(0, 2.9, 0), (0.95 * math.cos(math.radians(q)), 0, 0.95 * math.sin(math.radians(q)))], 0.08, segments=4)
        m.cylinder("Luneta2", CROMO, 2.6, 0.24, radius2=0.34, pos=(0, 3.25, 0.2), rot=(78, 0, 0), segments=9)


def rede(m, pos, yaw):
    """O canto do cochilo: a rede listrada com o vira-lata caramelo roncando."""
    x, y, z = pos
    lab = "Balanca_Rede"
    m.spin(lab, (x, y + 6.2, z), (1, 0, 0))
    pelo, pelo2 = c(232, 160, 84), CREME
    with m.em(pos, (0, yaw, 0)):
        m.cylinder("Mastro", MADEIRA, 7.0, 0.3, radius2=0.22, pos=(6.0, 3.5, 0), segments=8)
        m.lathe("Mastro", MADEIRA, [(1.2, 0), (1.1, 0.3), (0.3, 0.5)], pos=(6.0, 0, 0), segments=10)
        m.cylinder("Mastro", MADEIRA, 0.5, 0.5, pos=(-6.0, 6.2, 0), axis="X", segments=8)
        for s in (-1, 1):
            for v in (-0.9, 0, 0.9):
                m.sweep(lab, CREME, [(s * 5.9, 6.2, 0), (s * 4.1, 4.65 + 0.25 * abs(v), v)], 0.06, segments=3)
        n, cols = 10, [ROSA, CREME, ROSA, CREME, ROSA]
        def p(i, j):
            t, w = -1 + 2 * i / n, -1 + 2 * j / len(cols)
            return (4.1 * t, 2.0 + 2.7 * t * t + (0.85 - 0.6 * t * t) * w * w, 1.5 * w * (0.62 + 0.38 * (1 - t * t)))
        for j, tone in enumerate(cols):
            for way in (1, -1):
                m.fita(lab, tone, [p(i, j) for i in range(n + 1)], [p(i, j + 1) for i in range(n + 1)], (0, way, 0))
        with m.em((-0.2, 2.75, 0.05), (0, 90, 0)):  # o caramelo dormindo de lado
            m.sphere(lab, pelo, 1.0, pos=(0, 0.2, -0.2), scale=(0.9, 0.78, 1.65), segments=10, rings=6)
            m.sphere(lab, pelo, 0.74, pos=(0.05, 0.62, 1.75), segments=10, rings=6)
            m.sphere(lab, pelo2, 0.42, pos=(0.05, 0.46, 2.36), scale=(1, 0.8, 1), segments=8, rings=5)
            m.sphere(lab, INK, 0.15, pos=(0.05, 0.68, 2.74), segments=6, rings=3)
            for s in (-1, 1):
                m.sphere(lab, c(176, 106, 52), 0.46, pos=(0.05 + s * 0.66, 0.66, 1.62), rot=(0, 0, s * 24), scale=(0.3, 1.1, 0.72), segments=7, rings=4)
                m.box(lab, INK, (0.26, 0.06, 0.06), pos=(0.05 + s * 0.28, 0.86, 2.36), rot=(24, 0, s * 8))
                m.capsule(lab, pelo, 1.3, 0.22, pos=(s * 0.4, 0.1, 1.25), rot=(80, s * 10, 0), segments=6, rings=1)
            m.tube(lab, pelo, [(0, 0.3, -1.7), (0.5, 0.7, -2.1), (0.9, 0.5, -1.9)], [0.2, 0.17, 0.12], segments=6, cap_rings=1)
        for k, (u, h, q) in enumerate(((2.6, 5.3, 0.5), (3.2, 6.3, 0.7), (4.0, 7.6, 0.95))):  # o ronco
            m.sweep("Pisca_Nota", CIANO, [(u, h + q, 0), (u + q * 0.8, h + q, 0), (u, h, 0), (u + q * 0.8, h, 0)], 0.08, segments=4, **NEON)


def arranha_ceus(m, seed):
    """A cidade neon: a silhueta de longe, os prédios de perto com as janelas em faixa e o contorno aceso, o pastel e o chinelo gigantes nos telhados."""
    rng = random.Random(seed)
    meio = lambda q: Vector((LA[0], q.y, LA[1])) - q  # noqa: E731
    far, dots, az = [], [], -86.0
    while az < 86:
        w, h = rng.uniform(3.0, 5.4), rng.uniform(9, 19) * (0.72 if abs(az) < 7 else 1)
        a, b = fora(az, 61.5), fora(az + w, 61.5)
        far.append([(a[0], -4, a[2]), (b[0], -4, b[2]), (b[0], h, b[2]), (a[0], h, a[2])])
        for _ in range(2):
            t, v = rng.uniform(0.15, 0.7), rng.uniform(5.5, h - 1.5)
            p, q = (Vector(fora(az + w * u, 61.2)) for u in (t, t + 0.16))
            dots.append([(p.x, v, p.z), (q.x, v, q.z), (q.x, v + 0.55, q.z), (p.x, v + 0.55, p.z)])
        az += w + rng.uniform(-0.5, 0.7)
    m.cru("Longe", NOITES[4], far, meio, weld=0, **NEON)
    m.cru("Janela", c(222, 164, 84), dots, meio, weld=0, **NEON)
    walls, lit, edge = {}, {}, {}
    # (azimute, distância, meia largura, altura, parede, janela, contorno)
    azul, roxo, vinho, petroleo = NOITES[2], NOITES[5], NOITES[4], AGUAS[0]
    quente, fria = c(222, 164, 84), c(74, 158, 206)
    torres = [(-62, 50, 2.6, 19, roxo, fria, ROSA), (-52, 53, 2.2, 25, azul, quente, None), (-44, 47, 2.4, 17, petroleo, quente, CIANO), (-36, 54, 2.3, 27, vinho, quente, None),
              (-28, 50, 2.3, 15, azul, fria, ROXO), (-21, 55, 2.0, 18, roxo, quente, None), (-15.5, 50, 1.8, 14, petroleo, fria, CIANO), (-9.5, 56, 1.7, 11, azul, quente, None),
              (9, 56, 1.7, 12, vinho, quente, None), (15, 51, 1.9, 13, roxo, quente, ROSA), (22.5, 56, 2.2, 12, azul, fria, None), (30, 49, 2.2, 16, petroleo, quente, AMBAR),
              (36, 54, 2.4, 20, vinho, fria, None), (43, 48, 2.3, 28, azul, quente, ROXO), (52, 53, 2.5, 17, roxo, fria, None), (62, 49, 2.6, 23, petroleo, quente, ROSA)]
    for az, r, w, h, wall, win, line in torres:
        with m.em(fora(az, r, relevo(az, r, **CIDADE) - 1), (0, -az, 0)):
            put = lambda pts: [tuple(m.base @ Vector(p)) for p in pts]  # noqa: E731
            f = [(-w, 0, w), (w, 0, w), (w, h, w), (-w, h, w)]
            b = [(u, v, -w) for u, v, _ in f]
            walls.setdefault(wall, []).extend(put(q) for q in (f, [f[1], b[1], b[2], f[2]], [b[0], f[0], f[3], b[3]], [f[3], f[2], b[2], b[3]]))
            rows = int((h - 5) / 2.1)
            for j in range(rows):
                v = 5.2 + 2.1 * j
                u = -w + 0.35
                while u < w - 0.8:
                    q = min(rng.choice((0.7, 1.1, 1.9)), w - 0.3 - u)
                    if rng.random() < 0.72:
                        lit.setdefault(win, []).append(put([(u, v, w + 0.05), (u + q, v, w + 0.05), (u + q, v + 0.85, w + 0.05), (u, v + 0.85, w + 0.05)]))
                    u += q + 0.35
            if line:
                for u in (-w, w - 0.24):
                    edge.setdefault(line, []).append(put([(u, 3, w + 0.08), (u + 0.24, 3, w + 0.08), (u + 0.24, h + 0.3, w + 0.08), (u, h + 0.3, w + 0.08)]))
                edge.setdefault(line, []).append(put([(-w, h, w + 0.08), (w, h, w + 0.08), (w, h + 0.34, w + 0.08), (-w, h + 0.34, w + 0.08)]))
    for tone, polys in walls.items():
        m.cru("Torre", tone, polys, lambda q: q - _dentro(polys, q), weld=0, **NEON)
    for tone, polys in list(lit.items()) + list(edge.items()):
        m.cru("Janela", tone, polys, meio, weld=0, **NEON)
    # o pastel gigante, que pisca, e o chinelo gigante, que roda
    with m.em(fora(-28, 50, relevo(-28, 50, **CIDADE) + 14.7), (0, 28, 0)):
        aro = [(3.3 * math.cos(math.pi * k / 10), 0.4 + 3.1 * math.sin(math.pi * k / 10), 0.4) for k in range(11)]
        m.cru("PastelFundo", LUZ_FUNDA, [aro], (0, 0, 1), weld=0, **NEON)
        m.sweep("Pisca_Pastel", AMBAR, aro + aro[:1], 0.2, segments=4, **NEON)
        for k in range(1, 10, 2):
            q = math.pi * k / 10
            m.sweep("Pisca_Pastel", AMBAR, [(3.7 * math.cos(q), 0.4 + 3.5 * math.sin(q), 0.4), (4.2 * math.cos(q), 0.4 + 4.0 * math.sin(q), 0.4)], 0.17, segments=3, **NEON)
    x, y, z = fora(30, 49, relevo(30, 49, **CIDADE) + 18.6)
    m.spin("Gira_Chinelo", (x, 0, z), (0, 1, 0))
    with m.em((x, y + 1.0, z), (0, -30, 0), 1.35):
        m.prism("Gira_Chinelo", c(150, 144, 132), lp.rounded_outline([(-1.1, -2.9), (1.1, -2.9), (1.4, 2.9), (-1.4, 2.9)], 1.1, 3), 0.7, plane="XY", **NEON)
        for w in (0.42, -0.42):
            m.sweep("Gira_Chinelo", c(20, 92, 220), [(-1.15, -0.4, w), (0, 1.8, w * 2.2), (1.15, -0.4, w)], 0.3, segments=4, **NEON)
        m.box("ChineloHaste", GRAFITE, (0.4, 1.4, 0.4), pos=(0, -3.4, 0))


def capivara(m, pos):
    """A capivara de óculos escuros, boiando na piscina com a mexerica na cabeça."""
    x, y, z = pos
    lab = "Gira_Boia"
    m.spin(lab, (x, 0, z), (0, 1, 0))
    pelo, pelo2 = c(232, 160, 100), c(190, 122, 78)
    with m.em(pos, (0, -14, 0), 1.9):
        for k in range(8):
            a = [2 * math.pi * (k + t) / 8 for t in (0, 0.5, 1)]
            m.sweep(lab, ROSA if k % 2 else WHITE, [(1.75 * math.cos(q), 0.2, 1.75 * math.sin(q)) for q in a], 0.62, segments=6, caps=False)
        m.sphere(lab, pelo, 1.25, pos=(0, 0.75, -0.25), scale=(0.95, 0.85, 1.25), segments=10, rings=6)
        with m.em((0, 1.95, 0.75), (-6, 0, 0)):
            m.rb(lab, pelo, (1.15, 1.1, 1.75), r=0.34, seg=2)
            m.rb(lab, pelo2, (0.96, 0.78, 0.5), pos=(0, -0.08, 0.82), r=0.2)
            for s in (-1, 1):
                m.sphere(lab, pelo2, 0.24, pos=(s * 0.46, 0.6, -0.6), segments=6, rings=4)
                m.barra(lab, INK, (0.5, 0.36, 0.14), pos=(s * 0.34, 0.26, 0.92), r=0.1)
                m.box(lab, INK, (0.08, 0.1, 1.1), pos=(s * 0.61, 0.3, 0.4))
                m.sphere(lab, pelo2, 0.36, pos=(s * 0.8, -0.95, 0.95), scale=(0.8, 0.7, 1.2), segments=7, rings=4)
            m.box(lab, INK, (0.3, 0.1, 0.1), pos=(0, 0.3, 0.94))
            m.sphere(lab, LARANJA, 0.36, pos=(0, 0.9, -0.05), scale=(1, 0.86, 1), segments=9, rings=6)
            m.box(lab, INK, (0.09, 0.2, 0.09), pos=(0, 1.26, -0.05))


def terraco(m):
    """O mundo do sobrado: o terraço com a piscina de borda de vidro acesa e a cidade neon na noite azul."""
    p = ceu(m, [(0, c(150, 52, 140)), (7, c(92, 44, 140)), (16, c(46, 40, 124)), (30, c(28, 30, 96)), (50, c(18, 20, 70)), (90, c(12, 12, 48))], [-5, 3, 7, 11.5, 17, 24, 33, 46, 64])
    estrelas(m, p, 12, 30, "Estrela", c(160, 170, 214), lo=20)
    estrelas(m, p, 3, 14, "Pisca_Estrela", c(255, 255, 255), lo=20, size=(0.35, 0.6))
    o = Vector(p(20.5, 18.5))  # a lua minguante, do lado do letreiro
    back = (Vector((LA[0], 2, LA[1])) - o).normalized()
    u = back.cross(Vector((0, 1, 0))).normalized()
    v = u.cross(back)
    lune = [(3.6 * math.cos(a), 3.6 * math.sin(a)) for a in (math.radians(62 + 236 * k / 12) for k in range(13))]
    lune += [(1.7 + 3.2 * math.cos(a) - 0.02, 3.18 * math.sin(a)) for a in (math.radians(276 - 192 * k / 8) for k in range(1, 8))]
    outer, inner = lune[:13], [lune[0]] + lune[13:][::-1] + [lune[12]]
    at = lambda q: tuple(o + back * 1.4 + u * q[0] + v * q[1])  # noqa: E731
    pick = [inner[min(len(inner) - 1, round(k * (len(inner) - 1) / 12))] for k in range(13)]
    m.fita("Lua", c(160, 170, 214), [at(q) for q in outer], [at(q) for q in pick], back, weld=1e-3, **NEON)
    morro(m, list(NOITES[:4]), n=12, **CIDADE)
    rota = [(-22, 26), (-12, 33), (6, 40), (3, 46), (-5, 51), (-1, 56), (3, 60), (1, 63)]
    avenida(m, rota, CHAPA, [("Farol", BULBO, -0.66, -0.26), ("Pisca_Farol", c(255, 60, 100), 0.26, 0.66)], larg=(3.2, 1.5), **CIDADE)
    arranha_ceus(m, 4)
    # o deque, a piscina e a mureta acesa
    m.cru("Deque", TABUAS[1], [[(-30, 0.3, -44.9), (30, 0.3, -44.9), (30, 0.3, -60), (-30, 0.3, -60)]], PISO, weld=0)
    x0, x1, za, zb, top = -19.5, 19.5, -47.6, -57.4, 3.2
    for y0, y1, tone in ((0.5, 1.4, AGUAS[0]), (1.4, 2.2, AGUAS[1]), (2.2, 3.1, AGUAS[2])):
        m.cru("Agua", tone, [[(x0, y0, za), (x1, y0, za), (x1, y1, za), (x0, y1, za)]], (0, 0, 1), weld=0, **NEON)
        for q in (x0, x1):
            m.cru("Agua", tone, [[(q, y0, za), (q, y0, zb), (q, y1, zb), (q, y1, za)]], (q, 0, 0), weld=0, **NEON)
    m.cru("Agua", AGUAS[1], [[(x0, 3.05, za), (x1, 3.05, za), (x1, 3.05, zb), (x0, 3.05, zb)]], PISO, weld=0, **NEON)
    rng = random.Random(6)
    ondas = []
    for _ in range(16):  # o brilho da água, na borda de vidro e em cima
        u, h, w = rng.uniform(x0 + 1, x1 - 3), rng.uniform(1.0, 2.7), rng.uniform(1.2, 2.6)
        ondas.append([(u, h, za + 0.04), (u + w * 0.5, h - 0.12, za + 0.04), (u + w, h + 0.06, za + 0.04), (u + w * 0.5, h + 0.1, za + 0.04)])
    m.cru("Onda", CIANO, ondas, (0, 0, 1), weld=0, **NEON)
    ondas = []
    for _ in range(12):
        u, d, w = rng.uniform(x0 + 1, x1 - 4), rng.uniform(zb + 1, za - 1), rng.uniform(1.4, 3.2)
        ondas.append([(u, 3.08, d), (u + w * 0.5, 3.08, d - 0.16), (u + w, 3.08, d + 0.08), (u + w * 0.5, 3.08, d + 0.16)])
    m.cru("Onda", CIANO, ondas, PISO, weld=0, **NEON)
    borda = WHITE
    m.barra("Borda", borda, (x1 - x0 + 1.5, 0.34, 0.8), pos=(0, top, za - 0.1), r=0.1, axis="X")
    m.barra("Borda", borda, (x1 - x0 + 1.5, 0.34, 0.8), pos=(0, top, zb), r=0.1, axis="X")
    for q in (x0, x1):
        m.barra("Borda", borda, (0.8, 0.34, za - zb + 0.8), pos=(q, top, (za + zb) / 2), r=0.1)
        m.box("Borda", borda, (0.7, 3.0, 0.7), pos=(q, 1.6, za))
    m.box("Borda", borda, (x1 - x0 + 1.2, 0.5, 0.6), pos=(0, 0.45, za + 0.05))
    capivara(m, (13.6, 3.1, -51.9))
    m.barra("Guarda", GRAFITE, (60, 0.3, 0.4), pos=(0, 4.0, -59.4), r=0.1, axis="X")
    m.cru("Led", ROSA, [[(-30, 3.6, -59.1), (30, 3.6, -59.1), (30, 3.82, -59.1), (-30, 3.82, -59.1)]], (0, 0, 1), weld=0, **NEON)
    for s, seed in ((-1, 3), (1, 5)):
        m.lathe("Vaso", ROSA if s < 0 else CIANO, [(0.9, 0.3), (1.25, 1.5), (1.4, 1.7), (1.2, 1.7)], pos=(s * 22.3, 0, -48.2), segments=8)
        palmeira(m, (s * 22.3, 1.5, -48.2), 9.4, seed, TABUAS[2], FOLHA_2, [FOLHA, FOLHA_2], folhas=8, r=4.6)
    # a boia de rosquinha do outro lado e o guarda-sol
    with m.em((-14.2, 3.5, -52.4), (16, 0, -10), 1.5):
        m.torus("Rosca", FRITO, 1.6, 0.62, segments=13, tube_segments=5)
        m.torus("RoscaCreme", ROSA, 1.6, 0.5, pos=(0, 0.22, 0), segments=13, tube_segments=4)
    # o helicóptero procurando o ladrão no lugar errado
    x, y, z = fora(-42, 35, 15.0)
    with m.em((x, y, z), (0, 62, -6)):
        m.sphere("Heli", AZUL, 1.15, scale=(1, 0.95, 1.4), segments=9, rings=6)
        m.sphere("HeliVidro", CIANO, 0.95, pos=(0, 0.12, 0.72), scale=(0.9, 0.85, 1.0), segments=8, rings=5)
        m.tube("Heli", AZUL, [(0, 0.2, -1.2), (0, 0.4, -2.6), (0, 0.7, -3.8)], [0.42, 0.24, 0.16], segments=6, cap_rings=1)
        m.box("Heli", AZUL, (0.12, 1.1, 0.6), pos=(0, 1.0, -3.8))
        m.box("HeliRotor", GRAFITE, (0.14, 0.5, 0.14), pos=(0, 1.25, 0))
        m.sphere("Pisca_Sirene", RED, 0.24, pos=(0, -1.1, 0.2), segments=6, rings=4, **NEON)
        for s in (-1, 1):
            m.box("HeliRotor", GRAFITE, (0.12, 0.12, 2.4), pos=(s * 0.75, -1.3, 0.1))
    m.spin("Gira_Rotor", (x, 0, z), (0, 1, 0))
    with m.em((x, y + 1.6, z), (0, 20, 0)):
        for q in (0, 90):
            m.box("Gira_Rotor", CROMO, (6.6, 0.1, 0.42), rot=(0, q, 0))
    foco = [Vector((x + 0.2, y - 1.1, z)), Vector((x + 1.5, 2.0, z - 2)), Vector((x + 6.5, 2.0, z - 2))]
    m.cru("Vidro_Facho", c(255, 246, 200), [[tuple(q) for q in foco]], (0, 0, 1), weld=0, **GLASS)


def cartaz(m, w, h, fundo, pre=""):
    """O cartaz de PROCURADO: o papel velho, a cara mascarada e o risco do prêmio (no frame da parede)."""
    chapa(m, pre + "Cartaz", GRAFITE, w + 0.7, h + 0.7, 0.3, 0.1, steps=1)
    chapa(m, pre + "Cartaz2", fundo, w, h, 0.2, 0.18, steps=1)
    m.box(pre + "Cartaz3", INK, (w * 0.72, h * 0.09, 0.1), pos=(0, h * 0.36, 0.4))
    m.cylinder(pre + "CartazRosto", PELE, 0.2, w * 0.25, pos=(0, h * 0.04, 0.42), axis="Z", segments=12)
    m.box(pre + "Cartaz3", INK, (w * 0.54, h * 0.1, 0.12), pos=(0, h * 0.075, 0.5))
    for s in (-1, 1):
        m.cylinder(pre + "CartazOlho", WHITE, 0.1, w * 0.055, pos=(s * w * 0.1, h * 0.075, 0.56), axis="Z", segments=7)
    m.cylinder(pre + "CartazGorro", RED, 0.24, w * 0.26, pos=(0, h * 0.16, 0.44), axis="Z", segments=12)
    m.box(pre + "CartazRosto", PELE, (w * 0.5, h * 0.12, 0.1), pos=(0, h * 0.08, 0.38))
    m.box(pre + "Cartaz4", RED, (w * 0.6, h * 0.08, 0.1), pos=(0, -h * 0.32, 0.4))


def sobrado():
    m = Cena("CasaDentro3", SALAO_TRIS, (0.15, 0.5, 1))
    zp = -20.4  # o meio da pista de luz e do globo
    # ---- o piso de tábua, o tapete e a pista de luz embaixo do globo
    polys = {}
    larg = 52 / 22
    for i in range(22):
        cuts = [Z0, Z0 + 9 + 4.7 * (i * 3 % 5), Z0 + 27 + 3.1 * (i * 2 % 5), 0.0]
        for j, (a, b) in enumerate(zip(cuts, cuts[1:])):
            polys.setdefault(TABUAS[(i + 2 * j) % 3], []).append([(X0 + larg * i, 0, a), (X0 + larg * (i + 1), 0, a), (X0 + larg * (i + 1), 0, b), (X0 + larg * i, 0, b)])
    for tone, quads in polys.items():
        m.cru("Piso", tone, quads, PISO, weld=0)
    m.cru("Piso", MADEIRA, [[(X0 + larg * i - 0.05, 0.02, Z0), (X0 + larg * i + 0.05, 0.02, Z0), (X0 + larg * i + 0.05, 0.02, 0), (X0 + larg * i - 0.05, 0.02, 0)] for i in range(1, 22)], PISO, weld=0)
    m.cru("Entrada", GRAFITE, [[(X0, -0.02, 0), (X1, -0.02, 0), (X1, -0.02, 14), (X0, -0.02, 14)]], PISO, weld=0)
    m.cru("Passadeira", VIOLETA, [[(-3.5, 0.04, -0.6), (3.5, 0.04, -0.6), (3.5, 0.04, -31.8), (-3.5, 0.04, -31.8)]], PISO, weld=0)
    m.cru("Seta2", c(168, 40, 126), [[(s * 3.3 - 0.09, 0.07, -0.6), (s * 3.3 + 0.09, 0.07, -0.6), (s * 3.3 + 0.09, 0.07, -31.8), (s * 3.3 - 0.09, 0.07, -31.8)] for s in (-1, 1)], PISO, weld=0, **NEON)
    setas = []
    for z in (-3.6, -6.2, -8.8, -11.4, -29.0, -30.9):  # as setas que levam ao cofre
        for s in (-1, 1):
            setas.append([(0, 0.07, z - 1.0), (s * 1.7, 0.07, z + 0.35), (s * 1.7, 0.07, z + 0.95), (0, 0.07, z - 0.4)])
    m.cru("Seta2", c(168, 40, 126), setas, PISO, weld=0, **NEON)
    m.disco("TapeteRedondo", VIOLETA, (0, 0.08, zp), 9.3, 28)
    m.anel("TapeteRedondo", ROSA, (0, 0, zp), 8.6, 9.0, 28, y=0.11)
    m.prism("PistaBase", INK, lp.rounded_outline([(-6.25, -6.25), (6.25, -6.25), (6.25, 6.25), (-6.25, 6.25)], 0.8, 2), 0.2, pos=(0, 0.02, zp), plane="XZ")
    tiles = {}
    for i in range(4):
        for j in range(4):
            lab = "Pisca_PistaA" if (i + j) % 2 else "Pisca_PistaB"
            tone = ((c(150, 22, 92), c(74, 34, 156)) if (i + j) % 2 else (c(14, 96, 146),) * 2)[(i // 2 + j // 2) % 2]
            u, v = -4.65 + 3.1 * i, zp - 4.65 + 3.1 * j
            tiles.setdefault((lab, tone), []).append([(u - 1.42, 0.16, v - 1.42), (u + 1.42, 0.16, v - 1.42), (u + 1.42, 0.16, v + 1.42), (u - 1.42, 0.16, v + 1.42)])
    for (lab, tone), quads in tiles.items():
        m.cru(lab, tone, quads, PISO, weld=0, **NEON)
    # ---- o palco do cofre, com o aro de luz atrás e o letreiro em cima
    for w, d, y, q, tone in ((19.4, 12.4, 0.2, 1.6, GRAFITE), (18.0, 11.4, 0.6, 1.4, VIOLETA)):
        m.mole("Palco", tone, (w, 0.4, d), pos=(0, y, -38.2 + 0.3 * (w > 19)), r=q, bevel=0.1, plane="XZ", steps=3, seg=1)
    m.prism("Led", CIANO, lp.rounded_outline([(-9.75, -6.25), (9.75, -6.25), (9.75, 6.25), (-9.75, 6.25)], 1.7, 3), 0.12, pos=(0, 0.3, -37.9), plane="XZ", **NEON)
    m.prism("Led", ROSA, lp.rounded_outline([(-9.05, -5.75), (9.05, -5.75), (9.05, 5.75), (-9.05, 5.75)], 1.45, 3), 0.12, pos=(0, 0.66, -38.2), plane="XZ", **NEON)
    m.torus("Aro", ROSA, 4.5, 0.2, pos=(0, 4.7, -42.9), rot=(90, 0, 0), segments=24, tube_segments=4, **NEON)
    m.fita("Aro", CIANO, *[[(q * math.cos(math.pi * k / 14), 4.7 + q * math.sin(math.pi * k / 14), -43.1) for k in range(29)] for q in (5.0, 5.24)], (0, 0, 1), **NEON)
    for s in (-1, 1):  # os refletores de teatro, que acendem a frente do cofre
        with m.em((s * 10.4, 0, -32.2), (0, -s * 125, 0)):
            m.box("Refletor", INK, (0.9, 0.14, 0.9), pos=(0, 0.07, 0))
            m.box("Refletor", INK, (0.16, 0.9, 0.16), pos=(0, 0.5, 0))
            m.cylinder("Refletor", INK, 1.0, 0.36, radius2=0.52, pos=(0, 1.1, 0), rot=(72, 0, 0), segments=9)
            m.sphere(f"Luz_Palco{1 if s < 0 else 2}", c(255, 236, 200), 0.42, pos=(0, 1.26, 0.5), segments=8, rings=4, **NEON)
    with m.em((0, 14.1, -41.6)):
        m.mole("Painel", INK, (15.4, 7.5, 0.5), r=1.7, bevel=0.14, steps=3, seg=1)
        contorno(m, "Led", ROXO, 14.8, 6.9, 1.5, 0.2, 0.28, steps=3, **NEON)
        neon_texto(m, "Letreiro", CIANO, "LAR DOCE", (0, 0.95, 0.52), 1.8, 0.13)
        neon_texto(m, "Pisca_Golpe", c(236, 34, 112), "GOLPE", (0, -2.75, 0.55), 2.9, 0.21)
        for s in (-1, 1):
            m.box("Fio", GRAFITE, (0.12, 3.0, 0.12), pos=(s * 5.6, 5.0, 0))
    # ---- a vidraça de galpão, de parede a parede
    vao = [(-24.6, 0.8)] + casco(14, 1.4) + [(24.6, 0.8)]
    parede(m, "Parede", GRAFITE, X0, X1, 0, H, [vao], *FUNDO, thick=0.9, reveal=CHAPA_2)
    beira = lambda f: [(x, y, Z0 + 0.14) for x, y in [(-26 + f, 0.6)] + casco(14, f) + [(26 - f, 0.6)]]  # noqa: E731
    m.fita("Led", CIANO, beira(1.36), beira(0.98), (0, 0, 1), **NEON)
    for x in (-18.4, -12.3, -6.2, 6.2, 12.3, 18.4):
        top = 11 + 7.6 * (1 - abs(x / 24.6) ** 3) ** (1 / 3)
        m.box("Caixilho", GRAFITE, (0.26, top - 0.8, 0.26), pos=(x, (top + 0.8) / 2, Z0 - 0.4))
    for y in (5.0, 12.6):
        m.box("Caixilho", GRAFITE, (49, 0.24, 0.24), pos=(0, y, Z0 - 0.4))
    # ---- o teto de galpão e as costelas de neon
    for (za, zb), tone in zip(((0, -3.2), (-3.2, -14.4), (-14.4, -25.6), (-25.6, -36.8), (-36.8, Z0)), (CHAPA_2, CHAPA, CHAPA_2, CHAPA, CHAPA_2)):
        m.fita("Teto", tone, [(x, y, za) for x, y in casco()], [(x, y, zb) for x, y in casco()], lambda q: Vector((0, 10, q.z)) - q)
    for z, tone in ((-3.2, ROSA), (-14.4, ROXO), (-25.6, c(70, 100, 240)), (-36.8, CIANO)):
        costela(m, z, tone, rente=z == -25.6)
    for z in (-8.8, -20.0, -31.2):  # as terças
        m.fita("Terca", GRAFITE, [(x, y, z - 0.2) for x, y in casco(14, 0.35)], [(x, y, z + 0.2) for x, y in casco(14, 0.35)], lambda q: Vector((0, 10, q.z)) - q)
    # o globo de espelhos
    m.spin("Gira_Globo", (0, 16.2, -23.4), (0, 1, 0))
    m.box("Fio", GRAFITE, (0.12, 3.0, 0.12), pos=(0, 18.6, -23.4))
    m.sphere("Gira_Globo", CROMO, 1.6, pos=(0, 16.2, -23.4), segments=14, rings=10)
    for tone, k0 in ((ROSA, 0), (CIANO, 1)):
        quads = []
        for k in range(12):
            if k % 2 != k0:
                continue
            a0, e0 = 2 * math.pi * k / 12 + 0.1, math.radians((-36, 0, 36)[(k * 7 // 3) % 3])
            quads.append([(1.62 * math.cos(e) * math.cos(a), 16.2 + 1.62 * math.sin(e), -23.4 + 1.62 * math.cos(e) * math.sin(a)) for a, e in
                          ((a0, e0 - 0.14), (a0 + 0.36, e0 - 0.14), (a0 + 0.36, e0 + 0.16), (a0, e0 + 0.16))])
        m.cru("Gira_Globo", tone, quads, lambda q: q - Vector((0, 16.2, -23.4)), weld=0, **NEON)
    # ---- a parede de tijolo dos troféus, com a máscara de neon em cima da estante
    m.cru("Parede2", TIJOLO, [[(X0, 0, 0), (X0, 0, Z0), (X0, 11, Z0), (X0, 11, 0)]], (1, 0, 0), weld=0)
    rng = random.Random(17)
    with m.em((X0, 0, 0), (0, 90, 0)):
        for tone in (TIJOLO_2, TIJOLO_3):
            bricks = []
            for _ in range(32):
                row = rng.randrange(1, 11)
                u, v = 1.0 + 2.2 * rng.randrange(0, 19) + 1.1 * (row % 2), row * 0.98
                bricks.append([(u, v, 0.05), (u + 2.05, v, 0.05), (u + 2.05, v + 0.86, 0.05), (u, v + 0.86, 0.05)])
            m.cru("Tijolo", tone, bricks, (0, 0, 1), weld=0)
        m.cru("Rodape", GRAFITE, [[(0, 0, 0.1), (44, 0, 0.1), (44, 0.8, 0.1), (0, 0.8, 0.1)]], (0, 0, 1), weld=0)
        m.cru("Led", ROXO, [[(0, 0.86, 0.12), (44, 0.86, 0.12), (44, 1.02, 0.12), (0, 1.02, 0.12)]], (0, 0, 1), weld=0, **NEON)
        chapa(m, "Nicho", VIOLETA, 11.0, 13.0, 1.6, 0.0, 20, 6.4, steps=3)
        contorno(m, "Led", ROSA, 11.0, 13.0, 1.6, 0.26, 0.24, 20, 6.4, steps=3, **NEON)
        with m.em((20, 14.6, 1.3), (12, 0, 0)):  # a máscara de neon
            pts = [(q[0] * 7.4, q[1] * 7.4, 0) for q in MASCARA]
            m.sweep("Pisca_Mascara", CIANO, pts + pts[:2], 0.17, segments=4, **NEON)
            for s in (-1, 1):
                m.disco("Pisca_Mascara", CIANO, (s * 1.75, 0.35, 0), 0.62, 10, v=(0, 1, 0), toward=(0, 0, 1), **NEON)
        for u, tone, q in ((6.8, CREME, 4), (33.6, CREME, -5)):
            with m.em((u, 7.0, 0.1), (0, 0, q)):
                cartaz(m, 4.0, 5.4, tone)
        with m.em((29.6, 9.2, 0.5)):
            m.barra("Fio", GRAFITE, (0.5, 0.5, 0.9), pos=(0, 0.6, 0), r=0.12)
            m.sphere("Luz_Tijolo", c(255, 190, 120), 0.5, pos=(0, 0, 0.4), segments=8, rings=5, **NEON)
    # ---- a parede da direita
    m.cru("Parede3", PETROLEO, [[(X1, 0, 0), (X1, 0, Z0), (X1, 11, Z0), (X1, 11, 0)]], (-1, 0, 0), weld=0)
    with m.em((X1, 0, 0), (0, -90, 0)):
        # atrás da máquina, tudo pintado na parede: o sol listrado e a moldura de neon
        quadro = lambda f, q: [(-23.5 + u, 5.75 + v, 0.09) for u, v in lp.rounded_outline([(-7.5 + f, -4.6 + f), (7.5 - f, -4.6 + f), (7.5 - f, 4.9 - f), (-7.5 + f, 4.9 - f)], q, 4)]  # noqa: E731
        m.cru("Mural", VIOLETA, [[(u, v, 0.03) for u, v, _ in quadro(0.1, 1.5)]], (0, 0, 1), weld=0)
        for k, tone in enumerate((ROSA, LARANJA, AMARELO)):
            q0, q1 = 6.9 - 1.5 * k, 6.0 - 1.5 * k
            arco_ = lambda q: [(-23.5 + q * math.cos(math.pi * i / 14), 1.5 + q * 1.16 * math.sin(math.pi * i / 14), 0.05) for i in range(15)]  # noqa: E731
            m.fita("Mural", tone, arco_(q0), arco_(q1), (0, 0, 1))
        m.fita("Led", AMBAR, *[quadro(f, 1.6 - f) + quadro(f, 1.6 - f)[:1] for f in (0.0, 0.26)], (0, 0, 1), **NEON)
        m.cru("Rodape", GRAFITE, [[(-44, 0, 0.1), (0, 0, 0.1), (0, 0.8, 0.1), (-44, 0.8, 0.1)]], (0, 0, 1), weld=0)
        m.cru("Led", ROXO, [[(-44, 0.86, 0.12), (0, 0.86, 0.12), (0, 1.02, 0.12), (-44, 1.02, 0.12)]], (0, 0, 1), weld=0, **NEON)
        with m.em((-9.7, 8.0, 0.0)):  # o alvo, com o chinelo na mosca
            m.cylinder("Alvo", INK, 0.4, 2.6, pos=(0, 0, 0.2), axis="Z", segments=16)
            for q, w, tone in ((2.2, 0.42, CREME), (1.45, 0.44, RED), (0.75, 0.46, CREME)):
                m.disco("Alvo", tone, (0, 0, w), q, 14, v=(0, 1, 0), toward=(0, 0, 1))
            with m.em((0.25, 0.1, 1.35), (0, 62, 24)):
                m.prism("AlvoChinelo", c(44, 122, 232), lp.rounded_outline([(-0.42, -1.0), (0.42, -1.0), (0.5, 1.0), (-0.5, 1.0)], 0.4, 2), 0.2, plane="XZ")
                m.sweep("AlvoTira", WHITE, [(-0.42, 0.1, -0.1), (0, 0.34, 0.6), (0.42, 0.1, -0.1)], 0.09, segments=4)
        with m.em((-9.7, 14.0, 1.5), (16, 0, 0)):  # o saco de dinheiro de neon, par da máscara
            saco_ = [(-0.7, 1.5), (-1.9, 0.2), (-2.3, -1.2), (-1.6, -2.4), (0, -2.7), (1.6, -2.4), (2.3, -1.2), (1.9, 0.2), (0.7, 1.5)]
            m.sweep("Pisca_Saco", LIMA, [(u, v, 0) for u, v in saco_], 0.17, segments=4, **NEON)
            m.sweep("Pisca_Saco", LIMA, [(-0.7, 1.5, 0), (-1.2, 2.7, 0), (0, 2.3, 0), (1.2, 2.7, 0), (0.7, 1.5, 0), (-0.7, 1.5, 0)], 0.17, segments=4, **NEON)
            m.sweep("Pisca_Saco", LIMA, [(0.7, 0.1, 0), (-0.3, 0.35, 0), (-0.75, -0.2, 0), (0.7, -0.95, 0), (0.3, -1.6, 0), (-0.7, -1.4, 0)], 0.15, segments=4, **NEON)
            m.box("Pisca_Saco", LIMA, (0.24, 2.7, 0.24), pos=(0, -0.62, 0), **NEON)
    aquario(m, (-18.4, 0, -37.4), 39)
    bar(m)
    mezanino(m)
    # ---- o lugar da máquina de dinheiro (X 10,5 a 26, Z -31 a -16): a chapa de oficina com a faixa de cuidado e o holofote
    mx, mz = 18.2, -23.5
    placa = lp.rounded_outline([(-7.4, -7.1), (7.4, -7.1), (7.4, 7.1), (-7.4, 7.1)], 1.2, 3)
    aro = lp.rounded_outline([(-6.9, -6.6), (6.9, -6.6), (6.9, 6.6), (-6.9, 6.6)], 0.9, 3)
    aro2 = lp.rounded_outline([(-6.62, -6.32), (6.62, -6.32), (6.62, 6.32), (-6.62, 6.32)], 0.7, 3)
    m.cru("Oficina", GRAFITE, [[(mx + u, 0.05, mz + v) for u, v in placa]], PISO, weld=0)
    m.fita("Oficina2", AMBAR, *[[(mx + u, 0.09, mz + v) for u, v in q + q[:1]] for q in (aro, aro2)], PISO, **NEON)
    faixa = [[(mx + 0.86 * k - 6.0 + u, 0.09, mz + 6.15 - v) for u, v in ((0, 0), (0.43, 0), (0.93, 1.0), (0.5, 1.0))] for k in range(13)]
    faixa += [[(mx - 6.45 + v, 0.09, mz + 0.86 * k - 5.6 + u) for u, v in ((0, 0), (0.43, 0), (0.93, 1.0), (0.5, 1.0))] for k in range(12)]
    m.cru("Oficina3", AMARELO, faixa, PISO, weld=0)
    with m.em((11.8, 18.7, -13.4), (0, 148, 0)):
        m.box("Refletor", INK, (0.2, 1.2, 0.2), pos=(0, 0.6, 0))
        m.cylinder("Refletor", INK, 1.7, 0.5, radius2=0.78, pos=(0, -0.2, 0.2), rot=(128, 0, 0), segments=10)
        m.sphere("Luz_Maquina", c(255, 236, 200), 0.62, pos=(0, -0.72, 0.86), segments=8, rings=4, **NEON)
    jukebox(m, (23.0, 0, -2.1), 180)
    sinuca(m, (21.2, 0, -9.7), 0, 0.92)
    maquete(m, (13.9, 0, -7.2), -24)
    rede(m, (-20.2, 0, -4.3), -22)
    terraco(m)
    # ---- a parede da porta (some quando a câmera recua)
    parede(m, "Frente_Parede", PETROLEO, X0, X1, 0, H, [reto(0, 3.0, 0, 8.5)], *FRENTE, thick=1.0, reveal=GRAFITE)
    with m.em((0, 0, 0), (0, 180, 0)):
        for a, b in ((-26, -3.6), (3.6, 26)):
            m.cru("Frente_Parede", GRAFITE, [[(a, 0, 0.1), (b, 0, 0.1), (b, 0.8, 0.1), (a, 0.8, 0.1)]], (0, 0, 1), weld=0)
            m.cru("Frente_Parede", ROXO, [[(a, 0.86, 0.12), (b, 0.86, 0.12), (b, 1.02, 0.12), (a, 1.02, 0.12)]], (0, 0, 1), weld=0, **NEON)
        for x, y, w, h in ((-3.5, 4.6, 0.8, 9.2), (3.5, 4.6, 0.8, 9.2), (0, 9.0, 7.8, 0.8)):
            m.barra("Frente_Parede", GRAFITE, (w, h, 0.8), pos=(x, y, 0.3), r=0.14, axis="X" if w > h else "Y")
        contorno(m, "Frente_Parede", LIMA, 7.0, 9.6, 0.3, 0.16, 0.74, 0, 4.4, steps=1, **NEON)
        m.box("Frente_Porta", c(70, 176, 116), (6.0, 8.5, 0.4), pos=(0, 4.25, -0.75))
        for y in (1.6, 4.3, 7.0):
            m.barra("Frente_Parede", c(52, 140, 96), (5.4, 1.9, 0.2), pos=(0, y, -0.5), r=0.08, axis="X")
        m.cylinder("Frente_Parede", WHITE, 0.2, 0.75, pos=(1.7, 4.3, -0.3), axis="Z", segments=12)
        m.cylinder("Frente_Parede", c(52, 140, 96), 0.24, 0.5, pos=(1.7, 4.3, -0.3), axis="Z", segments=10)
        # o mural do plano: as fotos, o barbante vermelho e a seta
        with m.em((-14.6, 9.6, 0.1)):
            chapa(m, "Frente_Parede", GRAFITE, 12.6, 8.6, 0.7, 0.0)
            chapa(m, "Frente_Parede", FRITO, 11.6, 7.6, 0.4, 0.12)
            fotos = [(-4.2, 1.9, -6, LARANJA), (0.2, 2.2, 4, c(52, 140, 96)), (4.1, 1.7, 8, PETROLEO), (-3.6, -1.8, 5, RED), (0.8, -1.4, -5, LARANJA), (4.2, -2.0, -3, c(52, 140, 96))]
            for u, v, q, tone in fotos:
                with m.em((u, v, 0.4), (0, 0, q)):
                    m.box("Frente_Parede", WHITE, (2.3, 2.5, 0.1))
                    m.box("Frente_Parede", tone, (1.9, 1.7, 0.06), pos=(0, 0.2, 0.06))
                    m.box("Frente_Parede", INK, (0.9, 0.8, 0.06), pos=(0, 0.05, 0.1))
            nos = [(-4.2, 1.9), (0.2, 2.2), (0.8, -1.4), (-3.6, -1.8), (4.2, -2.0), (4.1, 1.7)]
            for (a, b), (d, e) in zip(nos, nos[1:]):
                m.box("Frente_Parede", RED, (math.hypot(d - a, e - b), 0.1, 0.08), pos=((a + d) / 2, (b + e) / 2 + 0.9, 0.56), rot=(0, 0, math.degrees(math.atan2(e - b, d - a))))
        # a placa PARE que alguém trouxe da rua, o cone e o semáforo
        with m.em((13.4, 9.4, 0.2)):
            oct_ = lambda r: [(r * math.cos(math.pi * (k + 0.5) / 4), r * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)]  # noqa: E731
            m.prism("Frente_Parede", WHITE, oct_(3.7), 0.3, plane="XY")
            m.prism("Frente_Parede", RED, oct_(3.35), 0.3, pos=(0, 0, 0.1), plane="XY")
            x = -2.55
            for ch in "PARE":
                w, lines = TUBOS[ch]
                for line in lines:
                    for (a, b), (d, e) in zip(line, line[1:]):
                        u, v = 0.16 * (d - a) / math.hypot(d - a, e - b), 0.16 * (e - b) / math.hypot(d - a, e - b)
                        a0, b0, a1, b1 = x + 1.72 * a - u * 0.8, 1.72 * b - 0.86 - v * 0.8, x + 1.72 * d + u * 0.8, 1.72 * e - 0.86 + v * 0.8
                        m.cru("Frente_Parede", WHITE, [[(a0 - v, b0 + u, 0.27), (a1 - v, b1 + u, 0.27), (a1 + v, b1 - u, 0.27), (a0 + v, b0 - u, 0.27)]], (0, 0, 1), weld=0)
                x += 1.72 * (w + 0.18)
        with m.em((-6.2, 8.6, 0.5)):
            m.barra("Frente_Parede", GRAFITE, (1.9, 5.0, 1.0), r=0.3)
            for v, tone in ((1.5, RED), (0, LARANJA), (-1.5, LIMA)):
                m.cylinder("Frente_Parede", tone, 0.2, 0.62, pos=(0, v, 0.5), axis="Z", segments=9, **NEON)
    m.pivot()
    return m


def build():
    return [pedestal(), pilha1(), pilha2(), pilha3(), sobrado(), mansao()]


if __name__ == "__main__":
    lp.run(build)
