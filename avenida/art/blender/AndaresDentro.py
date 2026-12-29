"""
AndaresDentro: as salas dos ANDARES POR DENTRO do prédio da base (Shared/FloorLayout, que é o contrato), uma por minério da Pedra em diante. A pessoa sobe
de elevador, a porta abre e o monte de barras ou de pedras está bem na frente, no pedestal do meio. Cada sala é um lugar diferente:
  AndarDentro2  Pedra      a gruta do ladrão das cavernas: o crânio de mamute mascarado e o primeiro assalto do mundo pintado na parede
  AndarDentro3  Ferro      a casa das máquinas: as três engrenagens que giram, o ventilador e a Dona Caldeira, que tem cara de ladra
  AndarDentro4  Aco        a cápsula espacial: a janela redonda com o Planeta Ladrão e o astronauta que fugiu com o saco
  AndarDentro5  Ouro       o palácio: as colunas de moeda, os retratos da família e o busto do Rei Ladrão debaixo da cúpula
  AndarDentro6  Esmeralda  a estufa: o telhado de vidro, a folhagem, os cristais e a planta carnívora de máscara
  AndarDentro7  Rubi       o teatro: o palco de coração, a cortina e os camarotes cheios de gente mascarada de olho no tesouro
  AndarDentro8  Diamante   a caverna de gelo: o céu estrelado pela boca do teto e o diamante mascarado gigante

O frame é o do FloorLayout: a Pivot no meio do vão do elevador, no piso; a sala vai para -Z. O pedestal vem sem o monte e sem a placa.

Os nomes das peças. A tela esconde a parede que fica entre a câmera e a pessoa, e descobre de qual parede é cada peça pelo LUGAR dela (tudo a menos de
2,4 da parede). Por isso o que é grosso em cada parede tem malhas só dela: Esq_, Dir_, Fundo_, Teto_ e Frente_Sala_ (a do elevador). Fora delas:
  Casca_    o que é chapado e olha para dentro (as paredes, o teto, o piso, a pintura), e o pedestal: por trás não se desenha, então uma malha por cor
            serve para a sala inteira
  Luz_      a lâmpada (apaga na invasão);  Gira_, Girax_, Giraz_  roda no meio da caixa da peça, no eixo Y, X e Z;  Balanca_  balança pelo alto da caixa
  Ceu_      o que se vê lá fora pela janela ou pelo teto (fora da sala, até FORA studs)

Rodar: python3 avenida/art/blender/build_all.py AndaresDentro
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
from mathutils import Vector  # noqa: E402

from CasaDentroB import Cena, arco  # noqa: E402
from Muralhas import INK, circle, mix, ores, shape_disc, shape_facets, shape_gear, shape_rings, shape_run, shape_stone, shape_turn, step_cut  # noqa: E402

TRIS, DESENHO = 6000, 6900  # por sala, o que vai para o jogo e como desenhado: só uma aparece por vez, e só para quem está nela
X0, X1, Z0, H = -18.0, 18.0, -28.0, 14.0  # FloorLayout.Room (Z1 = 0)
FUNDURA = 2.4  # FloorLayout.Deep: até onde o enfeite sai da parede
VAO, ALTO = 3.0, 10.6  # meio vão do elevador e a altura dele (FloorLayout.Lift)
MEIO = -15.0  # FloorLayout.Pedestal.Z
RAIO, TAMPO = 3.4, 1.5  # FloorLayout.Pedestal.R e .Top
FORA = 9.0  # o céu, o nicho e a cúpula vão até aqui para fora da sala (a casca escura fica a 26)
SOBRA = 0.6  # o piso, o teto e as paredes passam um tico do canto
NEON = dict(material="Neon")
MEXE = ("Gira", "Balanca", "Pisca", "Luz_", "Frente", "Ceu_", "Casca")
VISTA = (0.0, 0.5, 1.0)
WHITE, OSSO = (236, 232, 222), (232, 218, 188)

c = lp.rgb
P = lp.place


# ---------------------------------------------------------------------------
# contas de contorno (pontos x, y)
# ---------------------------------------------------------------------------

def area(pts):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


def anti(pts):
    """O contorno no sentido anti-horário."""
    pts = [tuple(p) for p in pts]
    return pts if area(pts) > 0 else pts[::-1]


def normais(pts, fecha=True):
    """Para a esquerda de quem anda na linha, em cada ponto (já com o alongamento da quina)."""
    n, out = len(pts), []
    for i in range(n):
        a = pts[i - 1] if i or fecha else None
        b = pts[(i + 1) % n] if i < n - 1 or fecha else None
        sides = []
        for p, q in ((a, pts[i]), (pts[i], b)):
            if p is None or q is None:
                continue
            d = math.hypot(q[0] - p[0], q[1] - p[1]) or 1.0
            sides.append((-(q[1] - p[1]) / d, (q[0] - p[0]) / d))
        x, y = sum(s[0] for s in sides), sum(s[1] for s in sides)
        size = math.hypot(x, y) or 1.0
        x, y = x / size, y / size
        k = 1 / max(0.45, x * sides[0][0] + y * sides[0][1])
        out.append((x * k, y * k))
    return out


def encolhe(pts, d):
    """O contorno anti-horário, d para dentro."""
    return [(p[0] + n[0] * d, p[1] + n[1] * d) for p, n in zip(pts, normais(pts))]


def oval(x, y, rx, ry=None, n=16, a0=0.0, a1=360.0):
    ry = rx if ry is None else ry
    full = abs(a1 - a0) >= 359.9
    return [(x + rx * math.cos(math.radians(a0 + (a1 - a0) * k / (n if full else n - 1))), y + ry * math.sin(math.radians(a0 + (a1 - a0) * k / (n if full else n - 1)))) for k in range(n)]


def redondo(x0, x1, y0, y1, r=0.4, passos=3):
    return lp.rounded_outline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r, passos)


def torto(pts, k, seed):
    """O contorno com cada ponto fora do lugar: pedra lascada à mão."""
    rng = random.Random(seed)
    return [(x + rng.uniform(-k, k), y + rng.uniform(-k, k)) for x, y in pts]


def seixo(x, y, rx, ry, seed, n=7, k=0.14):
    """O contorno de uma pedra de chão."""
    rng = random.Random(seed)
    turn = rng.uniform(0, 360)
    return anti([(x + rx * rng.uniform(1 - k, 1 + k) * math.cos(math.radians(turn + 360 * i / n)), y + ry * rng.uniform(1 - k, 1 + k) * math.sin(math.radians(turn + 360 * i / n))) for i in range(n)])


def recorta(poly, x0, x1, y0, y1):
    """O pedaço do polígono dentro do retângulo."""
    for axis, edge, sign in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            da, db = sign * (a[axis] - edge), sign * (b[axis] - edge)
            if da >= 0:
                out.append(a)
            if da > 0 > db or da < 0 < db:
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
        if len(poly) < 3:
            return []
    return [p for k, p in enumerate(poly) if math.dist(p, poly[k - 1]) > 1e-6]


def risco(pts, w, pontas=3):
    """O contorno de um traço de pincel de ponta redonda; w = a meia largura (uma, ou uma por ponto)."""
    ws = w if isinstance(w, (list, tuple)) else [w] * len(pts)
    ns = normais(pts, fecha=False)
    left = [(p[0] + n[0] * q, p[1] + n[1] * q) for p, n, q in zip(pts, ns, ws)]
    right = [(p[0] - n[0] * q, p[1] - n[1] * q) for p, n, q in zip(pts, ns, ws)]

    def cap(p, n, q):
        a = math.atan2(n[1], n[0])
        return [(p[0] + q * math.cos(a - math.pi * k / (pontas + 1)), p[1] + q * math.sin(a - math.pi * k / (pontas + 1))) for k in range(1, pontas + 1)]
    return anti(left + cap(pts[-1], ns[-1], ws[-1]) + right[::-1] + cap(pts[0], (-ns[0][0], -ns[0][1]), ws[0]))


def curva(points, steps=4):
    """A linha macia que passa pelos pontos (2 ou 3 números cada)."""
    out, n = [], len(points)
    for k in range(n - 1):
        a, b, q, d = (points[max(0, min(n - 1, k + j))] for j in (-1, 0, 1, 2))
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * v + (w - u) * t + (2 * u - 5 * v + 4 * w - z) * t * t + (3 * v - u - 3 * w + z) * t ** 3) for u, v, w, z in zip(a, b, q, d)))
    return out + [tuple(points[-1])]


# ---------------------------------------------------------------------------
# formas: todas abertas atrás, para o que fica encostado
# ---------------------------------------------------------------------------

def shape_friso(bm, pts, prof, fecha=False):
    """A moldura: o perfil prof [(para a esquerda da linha, para fora), ...] corrido na linha pts. O perfil vai da direita para a esquerda."""
    ns = normais(pts, fecha)
    rows = [[bm.verts.new((p[0] + n[0] * o, p[1] + n[1] * o, z)) for o, z in prof] for p, n in zip(pts, ns)]
    count = len(pts)
    for i in range(count if fecha else count - 1):
        a, b = rows[i], rows[(i + 1) % count]
        for k in range(len(prof) - 1):
            bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))


def shape_meia(bm, prof, seg=6, a0=0.0, a1=180.0, sx=1.0, sz=1.0):
    """Meio torno em pé, com a barriga para +Z: prof [(raio, y), ...] de baixo para cima."""
    rows = []
    for r, y in prof:
        if r <= 1e-6:
            rows.append([bm.verts.new((0, y, 0))])
        else:
            rows.append([bm.verts.new((sx * r * math.cos(math.radians(a0 + (a1 - a0) * k / seg)), y, sz * r * math.sin(math.radians(a0 + (a1 - a0) * k / seg)))) for k in range(seg + 1)])
    for a, b in zip(rows, rows[1:]):
        for k in range(seg):
            if len(a) == 1:
                bm.faces.new((a[0], b[k], b[k + 1]))
            elif len(b) == 1:
                bm.faces.new((a[k], b[0], a[k + 1]))
            else:
                bm.faces.new((a[k], b[k], b[k + 1], a[k + 1]))


def shape_pano(bm, xs, ys, z):
    """O relevo de uma parede: z(x, y) nos cruzamentos de xs e ys, olhando para +Z. z devolve None no que é vão."""
    grid = [[z(x, y) for x in xs] for y in ys]
    rows = [[bm.verts.new((x, y, q)) if q is not None else None for x, q in zip(xs, row)] for y, row in zip(ys, grid)]
    for a, b in zip(rows, rows[1:]):
        for k in range(len(xs) - 1):
            quad = (a[k], a[k + 1], b[k + 1], b[k])
            if None in quad:
                continue
            # a diagonal pelo lado em que as pontas estão mais perto: o relevo não ganha dente
            if abs(quad[0].co.z - quad[2].co.z) <= abs(quad[1].co.z - quad[3].co.z):
                bm.faces.new((quad[0], quad[1], quad[2]))
                bm.faces.new((quad[0], quad[2], quad[3]))
            else:
                bm.faces.new((quad[0], quad[1], quad[3]))
                bm.faces.new((quad[1], quad[2], quad[3]))


def shape_folha(bm, linha, largo, funda=0.25, costas=True):
    """Uma folha: a nervura passa pelos pontos de linha [(x, y, z), ...]; largo = a meia largura em cada um; funda = o quanto ela fecha em V."""
    pts = [Vector(p) for p in linha]
    rows = []
    for i, (p, w) in enumerate(zip(pts, largo)):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        face = Vector((0, 0, 1)) - t * t.z
        face = face.normalized() if face.length > 0.05 else Vector((0, 1, 0))
        side = t.cross(face)
        rows.append([p - side * w + face * (w * funda), p, p + side * w + face * (w * funda)] if w > 1e-4 else [p])
    for sign in (1, -1) if costas else (1,):
        vs = [[bm.verts.new(p) for p in row] for row in rows]
        for a, b in zip(vs, vs[1:]):
            for k in range(2):
                if len(a) == 1 and len(b) == 1:
                    continue
                fs = [(a[0], b[k + 1], b[k])] if len(a) == 1 else [(a[k], a[k + 1], b[0])] if len(b) == 1 else [(a[k], a[k + 1], b[k + 1]), (a[k], b[k + 1], b[k])]
                for f in fs:  # (em triângulos: as duas faces dobram no mesmo lugar)
                    bm.faces.new(f if sign > 0 else f[::-1])


# ---------------------------------------------------------------------------
# a sala
# ---------------------------------------------------------------------------

class Sala(Cena):
    """O Model com o frame de cada parede (lado): x corre na parede, y sobe e z sai dela para dentro da sala. Nas laterais x = 0 é ao lado do pedestal e x
    cresce para o fundo, dos dois lados (a da direita é o espelho)."""

    def __init__(self, n, sharp=48.0, heavy=True):
        super().__init__(f"AndarDentro{n}", DESENHO, VISTA)
        self.sharp, self.heavy, self.tag = math.radians(sharp), heavy, "Casca"
        self.n = n

    def nome(self, label):
        name = label if label.startswith(MEXE) else self.tag
        self.own.add(name)
        return name

    def add(self, label, color, builder, matrix=None, material="", raw=False, **kw):
        label = self.nome(label)
        tmp = bmesh.new()
        builder(tmp, **kw)
        if not raw:
            bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
            lp.face_out(tmp)
        m = self.base if matrix is None else self.base @ matrix
        bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
        if m.determinant() < 0:
            bmesh.ops.reverse_faces(tmp, faces=tmp.faces)
        mesh = bpy.data.meshes.new("tmp")
        tmp.to_mesh(mesh)
        tmp.free()
        self.join(label, tuple(int(v) for v in color), material, mesh)

    def cru(self, label, color, polys, toward, weld=1e-3, **mat):
        super().cru(self.nome(label), tuple(int(v) for v in color), polys, toward, weld, **mat)

    @contextlib.contextmanager
    def lado(self, tag):
        old, before = self.base, self.tag
        self.tag = {"Frente": "Frente_Sala", "Piso": "Casca"}.get(tag, tag)
        self.base = {
            "Fundo": P((0, 0, Z0)), "Esq": P((X0, 0, MEIO), (0, 90, 0)), "Dir": P((X1, 0, MEIO), (0, -90, 0)) @ P(scale=(-1, 1, 1)), "Frente": P((0, 0, 0), (0, 180, 0)),
            "Teto": P((0, H, MEIO), (90, 0, 0)), "Piso": P((0, 0, MEIO), (-90, 0, 0)),
        }[tag]
        yield self
        self.base, self.tag = old, before

    def lados(self):
        """As duas laterais, uma de cada vez: (rótulo, -1 ou 1)."""
        for tag, s in (("Esq", -1), ("Dir", 1)):
            with self.lado(tag):
                yield tag, s

    # ---- no plano da parede (ou do chão): x, y e o quanto sai

    def chapa(self, label, color, pts, z=0.0, **mat):
        """Um desenho chapado, a z da parede."""
        self.cru(label, color, [[(x, y, z) for x, y in pts]], (0, 0, 1), weld=0, **mat)

    def relevo(self, label, color, pts, d, bev=0.12, z=0.0, passos=1, **mat):
        """O contorno saltado em d, com a beirada redonda de bev (em passos), sem as costas."""
        pts = anti(pts)
        rings = [(pts, z), (pts, z + d - bev)]
        for k in range(1, passos + 1):
            a = math.pi / 2 * k / passos
            rings.append((encolhe(pts, bev * (1 - math.cos(a))), z + d - bev + bev * math.sin(a)))
        if d <= bev + 1e-6:
            rings = rings[1:]
        self.add(label, color, shape_facets, None, mat.get("material", ""), raw=True, rings=rings, back=False)

    def friso(self, label, color, pts, prof, fecha=False, **mat):
        self.add(label, color, shape_friso, None, mat.get("material", ""), raw=True, pts=pts, prof=prof, fecha=fecha)

    def tira(self, label, color, a, b, prof, **mat):
        """O perfil [(para fora, y), ...], de baixo para cima, corrido de x = a até b."""
        self.add(label, color, shape_run, P(((a + b) / 2, 0, 0)), mat.get("material", ""), raw=True, prof=prof, length=b - a)

    def botao(self, label, color, x, y, prof, seg=10, sx=1.0, sy=1.0, z=0.0, turn=0.0, **mat):
        """O disco de frente: prof [(raio, para fora), ...] da beirada ao meio."""
        self.add(label, color, shape_disc, P((x, y, z)), mat.get("material", ""), raw=True, prof=prof, seg=seg, sx=sx, sy=sy, turn=turn)

    def meia(self, label, color, x, y, z, prof, seg=6, **kw):
        mat = kw.pop("material", "")
        self.add(label, color, shape_meia, P((x, y, z)), mat, raw=True, prof=prof, seg=seg, **kw)

    def torno(self, label, color, pos, prof, seg=10, rot=(0, 0, 0), **kw):
        mat = kw.pop("material", "")
        self.add(label, color, shape_turn, P(pos, rot), mat, raw=True, prof=prof, seg=seg, **kw)

    def rod(self, label, color, a, b, r, seg=5):
        """O pauzinho de a até b, sem as pontas."""
        self.sweep(label, color, [a, b], r, segments=seg, caps=False)

    def olhos(self, x, y, z, vao, r, olhar=(0, 0), cor=WHITE, preto=INK, sy=1.15, n=8):
        """Os olhos arregalados da máscara; olhar = para onde as pupilas olham (partes do raio)."""
        for s in (-1, 1):
            self.botao("Casca", cor, x + s * vao, y, [(r, r * 0.08), (0, r * 0.34)], n, sy=sy, z=z)
            self.botao("Casca", preto, x + s * vao + olhar[0] * r, y + olhar[1] * r, [(r * 0.5, r * 0.34), (0, r * 0.42)], 7, sy=sy, z=z)

    # ---- o chão, o teto e o que é igual nas sete

    def vaza(self, label, color, x0, x1, y0, y1, cx, cy, ry, n=24, rx=None, z=0.0):
        """O retângulo com um furo redondo (a boca da cúpula, a janela)."""
        rx, polys = ry if rx is None else rx, []
        ring = oval(cx, cy, rx, ry, n)

        def beira(p):
            dx, dy = p[0] - cx, p[1] - cy
            k = min([(e - cx) / dx for e in (x0, x1) if (e - cx) * dx > 1e-9] + [(e - cy) / dy for e in (y0, y1) if (e - cy) * dy > 1e-9])
            return (cx + dx * k, cy + dy * k)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            p, q = beira(a), beira(b)
            corner = []
            if abs(p[0] - q[0]) > 1e-6 and abs(p[1] - q[1]) > 1e-6:  # entre os dois há um canto do retângulo
                corner = [min(((x, y) for x in (x0, x1) for y in (y0, y1)), key=lambda v: math.dist(v, p) + math.dist(v, q))]
            polys.append([(x, y, z) for x, y in [a, p] + corner + [q, b]])
        self.cru(label, color, polys, (0, 0, 1))

    def pedestal(self, corpo, prof, tampo, r=3.05, seg=20, sobe=0.12):
        """O pé redondo (prof [(raio, y), ...]) e o tampo de outra cor, em y = TAMPO."""
        self.torno("Pe", corpo, (0, 0, MEIO), prof, seg)
        self.torno("Tampo", tampo, (0, 0, MEIO), [(r, TAMPO - sobe), (r - 0.06, TAMPO - 0.03), (r - 0.16, TAMPO)], seg)

    def fecha(self):
        """A Pivot e o ponto de cada coisa que se mexe, pela conta do HomeInside: gira no meio da caixa e balança pelo alto dela."""
        boxes = {}
        for g in self.groups.values():
            if g["label"].startswith(("Gira", "Balanca")):
                low, high = boxes.setdefault(g["label"], ([1e9] * 3, [-1e9] * 3))
                for v in g["bm"].verts:
                    for k in range(3):
                        low[k], high[k] = min(low[k], v.co[k]), max(high[k], v.co[k])
        for label, (low, high) in boxes.items():
            point, axis = [(a + b) / 2 for a, b in zip(low, high)], (0, 1, 0)
            if label.startswith("Balanca"):
                point[1] = high[1]
                axis = (1, 0, 0) if high[0] - low[0] >= high[2] - low[2] else (0, 0, 1)
            elif label.startswith("Girax"):
                axis = (1, 0, 0)
            elif label.startswith("Giraz"):
                axis = (0, 0, 1)
            self.spin_axes[label] = {"point": [round(v, 4) + 0.0 for v in point], "axis": list(axis)}
        self.pivot()
        return self


def tinta(n):
    """(corpo, claro, escuro) do minério n (Shared/LevelBook)."""
    return ores()[n - 1][2:]


ABAS = ((X0, -VAO), (VAO, X1))  # os dois pedaços da parede do elevador


def parede_lisa(m, color, y0=0.0, y1=H, lados=("Fundo", "Esq", "Dir"), z=0.0):
    """As três paredes lisas, de canto a canto."""
    for tag in lados:
        a, b = (X0, X1) if tag == "Fundo" else (MEIO, MEIO - Z0)
        with m.lado(tag):
            m.chapa("Casca", color, [(a - SOBRA, y0), (b + SOBRA, y0), (b + SOBRA, y1), (a - SOBRA, y1)], z)


def frente_lisa(m, color, vao=None, y0=0.0, y1=H, grosso=0.6):
    """A parede do elevador, com o vão e a grossura dele (de outra cor, com vao)."""
    vao = vao or color
    with m.lado("Frente"):
        for a, b in ABAS:
            m.chapa("Casca", color, [(a - SOBRA * (a < 0), y0), (b + SOBRA * (b > 0), y0), (b + SOBRA * (b > 0), y1), (a - SOBRA * (a < 0), y1)])
        m.chapa("Casca", color, [(-VAO, ALTO), (VAO, ALTO), (VAO, y1), (-VAO, y1)])
        for s in (-1, 1):
            m.cru("Frente_Sala", vao, [[(s * VAO, 0, 0), (s * VAO, ALTO, 0), (s * VAO, ALTO, -grosso), (s * VAO, 0, -grosso)]], (-s, 0, 0))
        m.cru("Frente_Sala", vao, [[(-VAO, ALTO, 0), (VAO, ALTO, 0), (VAO, ALTO, -grosso), (-VAO, ALTO, -grosso)]], (0, -1, 0))


# ---------------------------------------------------------------------------
# 2 pedra: a gruta do ladrão das cavernas
# ---------------------------------------------------------------------------

def macio(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def onda(seed, alto):
    """Uma linha torta de pedra: x -> o quanto ela sobe ou desce."""
    rng = random.Random(seed)
    fs = [(rng.uniform(0.18, 0.62), rng.uniform(0, 6.3), rng.uniform(0.35, 1.0)) for _ in range(3)]
    size = sum(f[2] for f in fs)
    return lambda x: alto * sum(k * math.sin(w * x + q) for w, q, k in fs) / size


def camadas(m, faixas, a, b, seed, passo=2.9, vao=False):
    """A parede de pedra em camadas, como num barranco: faixas = [(cor, y de cima, quanto sai, quanto a linha de cima entorta), ...], de baixo para cima.
    Cada uma é um degrau gordinho, que engorda mais nos cantos. vao: abre o buraco do elevador, com a beirada dele junto da parede."""
    xs = malha(a - 0.3, b + 0.3, passo, (-VAO, VAO) if vao else ())
    baixo, y0, antes = (lambda x: 0.0), 0.0, {}
    for k, (color, y1, sai, torto) in enumerate(faixas):
        cima, gordo = onda(seed * 10 + k, torto) if y1 < H else (lambda x: 0.0), onda(seed * 10 + k + 5, 0.16)

        def coluna(x, porta):
            """Os pontos da faixa em x, do degrau de baixo ao de cima; porta: em cima do vão ela começa no alto dele."""
            low, high = y0 + baixo(x), y1 + cima(x)
            if porta:
                low = max(low, ALTO)
            pts = []
            for t, q in ((0.0, 0.45), (0.24, 1.0), (0.76, 1.0), (1.0, 0.55)) if sai > 0.5 else ((0.0, 1.0), (1.0, 1.0)):
                y, canto = low + (high - low) * t, macio(1 - min(x - a, b - x) / 3.0)
                out = sai * q + (gordo(x) + 0.55 * canto if sai > 0.5 else 0.25 * canto)
                if vao:
                    out = 0.1 + (out - 0.1) * macio(max(abs(x) - VAO, y - ALTO if abs(x) <= VAO else 0, 0.0) / 1.6)
                pts.append((x, y, min(max(out, 0.06), FUNDURA - 0.05)))
            return pts, high <= ALTO
        polys, junta = [], []
        for i, (p, q) in enumerate(zip(xs, xs[1:])):
            porta = vao and -VAO - 1e-6 < p and q < VAO + 1e-6
            (c0, fora0), (c1, fora1) = coluna(p, porta), coluna(q, porta)
            if porta and (fora0 or fora1):
                continue
            if i in antes:  # o degrau encosta no de baixo, sem fresta (a emenda é da faixa grossa: a lisa não pode aparecer por trás)
                (junta if sai <= 0.5 else polys).append([antes[i][0], antes[i][1], c1[0], c0[0]])
            polys += [[c0[n], c1[n], c1[n + 1], c0[n + 1]] for n in range(len(c0) - 1)]
            antes[i] = (c0[-1], c1[-1])
        m.cru("Casca" if sai <= 0.5 else "Camada", color, polys, (0, 0, 1))
        if junta:
            m.cru("Camada", faixas[k - 1][0], junta, (0, 0, 1))
        baixo, y0 = cima, y1


def degraus(m, faixas, n=20, seed=1):
    """O teto em degraus de pedra, da beirada para o meio: faixas = [(cor, até que raio, quanto desce), ...]; o raio vai de 1 (a parede) a 0."""
    rng = random.Random(seed)
    sway = [[rng.uniform(-0.045, 0.045) for _ in range(n)] for _ in faixas]

    def ring(k, r):
        return [(16.6 * (r + sway[k][i]) * math.cos(2 * math.pi * i / n), 0.8 + 12.8 * (r + sway[k][i]) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    before = None
    for k, (color, r, z) in enumerate(faixas):
        polys = []
        if before is None:
            edge = [max(-X1 - SOBRA, min(X1 + SOBRA, 40 * math.cos(2 * math.pi * i / n))) for i in range(n)], [max(-13 - SOBRA, min(15 + SOBRA, 40 * math.sin(2 * math.pi * i / n))) for i in range(n)]
            outer = [(x, y, z) for x, y in zip(*edge)]
        else:
            inner, down = before
            outer = [(x * 0.985, y * 0.985 + 0.01, z) for x, y, _ in inner]
            polys += [[inner[i], inner[(i + 1) % n], outer[(i + 1) % n], outer[i]] for i in range(n)]
        if r > 0:
            line = [(x, y, z) for x, y in ring(k, r)]
            low = [(x * 0.97, y * 0.97 + 0.02, z - 0.28) for x, y, _ in line]  # a quina redonda do degrau
            polys += [[outer[i], outer[(i + 1) % n], line[(i + 1) % n], line[i]] for i in range(n)] + [[line[i], line[(i + 1) % n], low[(i + 1) % n], low[i]] for i in range(n)]
            before = (low, z)
        else:
            polys.append(outer)
        m.cru("Casca", color, polys, (0, 0, 1))


def coluna_de_gruta(m, color, x, k=1.0):
    """A estalactite que encontrou a estalagmite: larga no pé e no alto, fina no meio."""
    m.torno("Coluna", color, (x, 0, 1.12 * k), [(1.24 * k, 0), (0.86 * k, 1.3), (0.5 * k, 4.8), (0.5 * k, 8.4), (0.8 * k, 11.4), (1.24 * k, 13.2)], 8, top=False)


def pedrona(m, color, x, y, rx, ry, sai, turn=0.0, z=0.0):
    """Um matacão redondo meio enterrado na parede."""
    m.botao("Pedra", color, x, y, [(1.0, 0), (0.94, sai * 0.55), (0.62, sai * 0.92), (0, sai)], 8, sx=rx, sy=ry, turn=turn, z=z)


def malha(a, b, passo, fixos=()):
    """De a até b em passos parecidos, passando pelos fixos."""
    marks, out = sorted({a, b, *fixos}), []
    for p, q in zip(marks, marks[1:]):
        n = max(1, round((q - p) / passo))
        out += [p + (q - p) * k / n for k in range(n)]
    return out + [b]


def pintura(m, color, z, *linhas):
    """Os traços do dedo sujo de tinta: linhas = [(pontos, meia largura), ...]."""
    for pts, w in linhas:
        m.chapa("Casca", color, risco(pts, w), z)


def homem(m, x, y, k, z, corpo, preto, claro, guarda=False):
    """O boneco pintado na pedra, correndo para a direita: o ladrão, de máscara e com o saco nas costas, ou o guarda, de quepe e porrete."""
    def at(*pts):
        return [(x + k * a, y + k * b) for a, b in pts]
    w = 0.17 * k
    pintura(m, corpo, z, (at((0.02, 1.3), (0.4, 2.3)), w * 1.5), (at((0.05, 1.3), (0.7, 1.0), (0.72, 0.2), (1.05, 0.12)), w), (at((0.0, 1.3), (-0.5, 0.75), (-1.15, 0.95)), w))
    m.chapa("Casca", corpo, oval(x + 0.62 * k, y + 2.85 * k, 0.46 * k, 0.5 * k, 10), z)
    if guarda:
        pintura(m, corpo, z, (at((0.38, 2.2), (0.9, 2.35), (1.1, 3.0)), w * 0.9), (at((0.3, 2.1), (-0.3, 1.75), (-0.6, 2.1)), w * 0.9))
        pintura(m, claro, z + 0.03, (at((1.05, 2.9), (1.5, 4.0)), (0.12 * k, 0.27 * k)))
        m.chapa("Casca", claro, [(x + k * a, y + k * b) for a, b in ((0.1, 3.05), (1.35, 3.05), (1.2, 3.2), (1.02, 3.25), (0.92, 3.62), (0.28, 3.66), (0.18, 3.25))], z + 0.03)
    else:
        pintura(m, corpo, z, (at((0.38, 2.2), (0.95, 1.85), (1.4, 2.15)), w * 0.9), (at((0.3, 2.2), (-0.15, 2.45), (-0.42, 2.3)), w * 0.9))
        m.chapa("Casca", preto, risco(at((0.12, 2.92), (1.12, 2.92)), 0.17 * k), z + 0.03)
        pintura(m, preto, z + 0.03, (at((0.12, 2.92), (-0.25, 3.12)), 0.07 * k), (at((0.12, 2.92), (-0.28, 2.82)), 0.07 * k))
        m.chapa("Casca", claro, oval(x + 0.82 * k, y + 2.92 * k, 0.12 * k, n=6), z + 0.06)
        m.chapa("Casca", preto, [(x + k * a, y + k * b) for a, b in ((-0.35, 2.2), (-0.62, 2.45), (-0.62, 2.75), (-0.42, 3.0), (-0.75, 3.35), (-1.25, 3.4), (-1.7, 3.0), (-1.75, 2.45), (-1.4, 2.02), (-0.8, 1.95))][::-1], z + 0.02)


def cranio(m, x, y, osso, preto, claro):
    """O crânio de mamute, de máscara, com as presas que abraçam a parede."""
    m.botao("Osso", osso, x, y, [(2.35, 0.3), (2.3, 0.95), (1.85, 1.6), (1.1, 1.95), (0, 2.05)], 12, sy=0.98)
    for s in (-1, 1):  # a testa de dois morros, a bochecha e a presa
        m.sphere("Osso", osso, 1.0, (x + s * 1.0, y + 1.72, 0.9), segments=9, rings=5, scale=(1.15, 0.9, 0.9))
        m.sphere("Osso", osso, 0.8, (x + s * 1.75, y - 1.2, 0.8), segments=8, rings=5, scale=(1, 1.0, 0.9))
        m.tube("Osso", osso, curva([(x + s * 1.1, y - 1.9, 1.15), (x + s * 1.9, y - 3.3, 1.75), (x + s * 3.7, y - 4.0, 1.95), (x + s * 5.4, y - 3.2, 1.85), (x + s * 6.1, y - 1.6, 1.6)], 2),
               [0.54 - 0.46 * k / 8 for k in range(9)], segments=7, cap_rings=1)
    # o focinho desce entre as presas
    m.torno("Osso", osso, (x, y - 1.4, 0.75), [(1.35, 0), (1.15, 1.15), (0.85, 1.9), (0.5, 2.05), (0, 2.1)], 10, (180, 0, 0), sz=0.8)
    for s in (-1, 1):
        m.botao("Buraco", preto, x + s * 0.42, y - 2.55, [(0.26, 0), (0, 0.06)], 7, sy=1.7, z=1.42)
    # a máscara, colada na testa
    perfil = [(0.0, 2.05), (1.1, 1.95), (1.85, 1.6), (2.3, 0.95), (2.45, 0.4)]

    def testa(a, b):
        d = math.hypot(a, b)
        return next((z0 + (z1 - z0) * (d - r0) / (r1 - r0) for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]) if d <= r1), 0.4) + 0.1
    faixa = [(-2.36, -0.34, 0.44), (-1.9, -0.52, 0.62), (-1.4, -0.62, 0.72), (-0.8, -0.56, 0.7), (-0.35, -0.3, 0.5), (0, -0.2, 0.42), (0.35, -0.3, 0.5), (0.8, -0.56, 0.7), (1.4, -0.62, 0.72), (1.9, -0.52, 0.62), (2.36, -0.34, 0.44)]
    lines = [[(x + a, y + b + (d - b) * t, testa(a, b + (d - b) * t)) for a, b, d in faixa] for t in (0, 0.5, 1)]
    for p, q in zip(lines, lines[1:]):
        m.fita("Mascara", preto, p, q, (0, 0, 1))
    m.olhos(x, y + 0.04, 1.98, 0.98, 0.52, olhar=(0, -0.28), cor=claro, preto=preto)
    # a ponta do nó, de um lado só
    m.chapa("Mascara", preto, [(x + 2.3, y + 0.3), (x + 2.35, y - 0.15), (x + 3.5, y - 0.75), (x + 3.15, y - 0.05)], 0.62)
    m.chapa("Mascara", preto, [(x + 2.3, y + 0.35), (x + 2.35, y - 0.05), (x + 3.6, y + 0.35), (x + 3.2, y + 0.75)], 0.6)


def tocha(m, x, y, luz, pau, chama):
    """A tocha espetada na parede: o pau, a cinta e a chama em gota."""
    a, b = (x, y - 2.1, 0.5), (x, y - 0.2, 1.55)
    m.tube("Pau", pau, [a, b], [0.16, 0.26], segments=7, cap_rings=1)
    m.torno("Pau", pau, (x, y - 0.35, 1.5), [(0.28, 0), (0.46, 0.34), (0.3, 0.52)], 8)
    m.torno(luz, chama, (x, y + 0.1, 1.5), [(0, -0.06), (0.42, 0.34), (0.26, 0.82), (0, 1.3)], 7, **NEON)


def pedra():
    corpo, claro, escuro = tinta(2)
    FUNDA, MEIA, CLARA = mix(corpo, (120, 106, 104), 0.7), mix(corpo, (190, 164, 138), 0.7), mix(claro, (226, 206, 176), 0.75)
    TERRA, OCRE, CARVAO, COURO, CHAMA = (196, 168, 132), (184, 92, 54), (58, 48, 50), (214, 142, 74), (255, 178, 92)
    m = Sala(2, sharp=58, heavy=False)
    # as camadas da pedra: a escura embaixo, a do meio, a clara e lisa (onde se pinta) e o alto que fecha a gruta
    def barranco(k):
        return [(FUNDA, 2.0, 1.25, 0.5), (MEIA, 3.7, 0.85, 0.3), (CLARA, 10.5, 0.3, 0.45), (MEIA, 12.3, 0.95, 0.4), (FUNDA, H, 1.4, 0)]
    with m.lado("Piso"):
        m.chapa("Terra", TERRA, [(X0 - SOBRA, -15 - SOBRA), (X1 + SOBRA, -15 - SOBRA), (X1 + SOBRA, 13 + SOBRA), (X0 - SOBRA, 13 + SOBRA)])
        # o caminho de lajes e a roda delas em volta do pedestal
        rng = random.Random(3)
        for k in range(5):
            y = -14.0 + 2.05 * k
            for s in (-1, 1):
                m.relevo("Laje", CLARA, seixo(s * 1.28 + rng.uniform(-0.1, 0.1), y + 0.5 * s, 1.2, 0.92, 10 * k + s, 7), 0.12, 0.12)
        for k in range(11):
            a0, a1 = 360 * k / 11 + 2.0, 360 * (k + 1) / 11 - 2.0
            r0, r1 = 4.0 + rng.uniform(-0.1, 0.1), 5.75 + rng.uniform(-0.25, 0.3)
            m.relevo("Laje", CLARA, lp.rounded_outline([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, a in ((r0, a0), (r1, a0), (r1 * 1.03, (a0 + a1) / 2), (r1, a1), (r0, a1))], 0.3, 1), 0.12, 0.12)
        for x, y, rx, ry, q in ((-9.5, -9, 1.5, 1.1, 1), (10.5, -4, 1.2, 1.0, 2), (-11, 4, 1.1, 1.3, 3), (9.5, 8, 1.5, 1.0, 4)):
            m.relevo("Laje", CLARA, seixo(x, y, rx, ry, q, 7), 0.1, 0.1)
        # as pegadas de quem veio na ponta dos pés até o tesouro
        for k in range(5):
            x, y, turn = -14.5 + 1.35 * k, -8.6 + 0.92 * k + 0.5 * (-1) ** k, math.radians(-55)
            co, se = math.cos(turn), math.sin(turn)
            for px, py, rx, ry in ((0, 0, 0.3, 0.52), (-0.24, 0.72, 0.13, 0.14), (0.0, 0.8, 0.11, 0.13), (0.22, 0.74, 0.1, 0.11)):
                m.chapa("Pegada", FUNDA, [(x + px * co - py * se + q * co - w * se, y + px * se + py * co + q * se + w * co) for q, w in oval(0, 0, rx, ry, 7)], 0.05)
    # o pedestal: uma pedra em cima da outra, com o couro do tigre
    m.pedestal(FUNDA, [(3.1, 0), (3.36, 0.34), (2.6, 0.74), (2.66, 0.92), (3.36, 1.16), (3.16, 1.42), (2.8, 1.42)], COURO, 2.95, 15, 0.1)
    z = 0.42
    # o fundo: a pedra clara com o assalto e o crânio no meio
    with m.lado("Fundo"):
        camadas(m, barranco(0), X0, X1, 1)
        for x, y, rx, ry, q, t in ((-15.2, 1.5, 2.3, 2.1, 1.9, 0.39), (-12.1, 0.8, 1.5, 1.3, 1.7, 0.5), (15.0, 1.4, 2.4, 1.9, 1.9, 0.1), (11.6, 0.7, 1.4, 1.2, 1.7, 0.7)):
            pedrona(m, FUNDA, x, y, rx, ry, q, t)
        for s in (-1, 1):
            coluna_de_gruta(m, FUNDA, s * 16.4, 1.0)
        for x, y, k in ((6.6, 4.6, 1.0), (9.6, 5.1, 1.18), (12.9, 4.7, 0.94)):
            homem(m, x, y, k, z, OCRE, CARVAO, CLARA)
        for x, k in ((-13.0, 1.04), (-9.2, 1.16)):
            homem(m, x, 4.75, k, z, CARVAO, CARVAO, OCRE, guarda=True)
        # o sol, as marcas de quem contou o roubo e o chão da cena
        m.chapa("Casca", OCRE, oval(-6.2, 9.0, 0.66, n=10), z)
        for k in range(9):
            a = math.radians(40 * k)
            pintura(m, OCRE, z, ([(-6.2 + q * math.cos(a), 9.0 + q * math.sin(a)) for q in (0.92, 1.26)], 0.1))
        for a, b in ((-14.6, -6.0), (5.4, 14.6)):
            pintura(m, OCRE, z, (curva([(a, 4.42), ((a * 2 + b) / 3, 4.27), ((a + 2 * b) / 3, 4.44), (b, 4.3)], 2), 0.12))
        cranio(m, 0, 10.0, OSSO, CARVAO, CLARA)
    # os lados: o mamute de um e a mão de cada um do outro
    for tag, s in m.lados():
        camadas(m, barranco(s), MEIO, 13, 4 + s)
        for x, y, rx, ry, q, t in ((-12.2, 1.4, 2.4, 1.9, 1.9, 0.39), (10.4, 1.0, 2.1, 1.6, 1.8, 0.1)):
            pedrona(m, FUNDA, x, y, rx, ry, q, t)
        coluna_de_gruta(m, FUNDA, -13.6, 0.95)
        for x in (-7, 7):
            tocha(m, x, 8.2, "Luz_" + tag, FUNDA, CHAMA)
        if s < 0:  # o mamute
            m.chapa("Casca", OCRE, anti([(-3.0, 6.2), (-2.9, 7.6), (-2.2, 8.7), (-1.2, 9.0), (-0.4, 8.5), (0.8, 8.4), (2.2, 8.0), (2.9, 7.0), (3.0, 5.0), (2.2, 5.0), (2.0, 6.0), (-0.6, 6.0), (-0.8, 4.9), (-1.6, 4.9), (-1.8, 6.1)]), z)
            pintura(m, OCRE, z, (curva([(-2.7, 7.0), (-3.5, 6.0), (-3.4, 5.0), (-4.0, 4.7)], 3), 0.24))
            pintura(m, CARVAO, z + 0.03, (curva([(-2.3, 6.5), (-3.0, 5.6), (-4.0, 5.9)], 3), 0.13), ([(-2.6, 7.7), (-1.5, 7.7)], 0.24))
            m.chapa("Casca", CLARA, oval(-2.1, 7.72, 0.16, n=7), z + 0.06)
        else:  # as mãos: a do chefe e as dos sobrinhos
            for x, y, k, color, turn in ((-2.3, 6.6, 1.15, OCRE, 12), (1.0, 7.7, 1.0, CARVAO, -8), (3.0, 5.8, 0.75, OCRE, 20)):
                m.chapa("Casca", color, oval(x, y, 0.62 * k, 0.7 * k, 9), z)
                for q, a in enumerate((150, 118, 92, 68, 40)):
                    r, t = (1.15, 1.5, 1.62, 1.48, 1.2)[q] * k, math.radians(a + turn)
                    pintura(m, color, z, ([(x + 0.4 * k * math.cos(t), y + 0.4 * k * math.sin(t)), (x + r * math.cos(t), y + r * math.sin(t))], 0.17 * k))
    with m.lado("Frente"):
        camadas(m, barranco(0), X0, X1, 8, vao=True)
        for s in (-1, 1):  # a grossura do vão, e as pedras que fazem o arco dele
            m.cru("Pedra", FUNDA, [[(s * VAO, 0, 0.12), (s * VAO, ALTO, 0.12), (s * VAO, ALTO, -0.6), (s * VAO, 0, -0.6)]], (-s, 0, 0))
            for x, y, rx, ry, q, t in ((4.5, 1.3, 1.4, 1.75, 1.6, 0.39), (4.2, 4.7, 1.1, 1.8, 1.1, 0.39), (4.3, 8.3, 1.2, 1.95, 1.2, 0.39), (2.7, 11.85, 2.3, 1.15, 1.5, 0.39)):
                pedrona(m, FUNDA, s * x, y, rx, ry, q, t)
            pedrona(m, FUNDA, s * 14.2, 1.3, 2.2, 1.9, 1.9, 0.6)
        m.cru("Pedra", FUNDA, [[(-VAO, ALTO, 0.12), (VAO, ALTO, 0.12), (VAO, ALTO, -0.6), (-VAO, ALTO, -0.6)]], (0, -1, 0))
        # a roda, a grande invenção: a primeira saiu quadrada
        m.chapa("Casca", OCRE, redondo(8.7, 12.1, 5.3, 8.6, 0.3, 1), z)
        m.chapa("Casca", OCRE, oval(-10.4, 6.9, 1.85, n=16), z)
        for x in (-10.4, 10.4):
            m.chapa("Casca", CLARA, oval(x, 6.92, 0.5, n=9), z + 0.03)
    # o teto em degraus, com as estalactites nas quinas e o lustre de osso
    with m.lado("Teto"):
        degraus(m, [(FUNDA, 0.8, 1.3), (MEIA, 0.46, 0.75), (CLARA, 0, 0.1)], seed=4)
        rng = random.Random(6)
        for a, r, n, sobe in ((14, 0.88, 1, 1.3), (62, 0.9, 1, 1.3), (118, 0.9, 1, 1.3), (166, 0.88, 1, 1.3), (200, 0.88, 1, 1.3), (243, 0.9, 2, 1.3), (297, 0.9, 1, 1.3), (340, 0.88, 1, 1.3),
                              (38, 0.62, 1, 0.75), (142, 0.62, 2, 0.75), (222, 0.6, 1, 0.75), (318, 0.62, 2, 0.75), (270, 0.62, 1, 0.75)):
            for k in range(n):
                x = 16.6 * r * math.cos(math.radians(a)) + (rng.uniform(0.9, 1.4) * math.cos(2.4 * k + a) if k else 0)
                y = 0.8 + 12.8 * r * math.sin(math.radians(a)) + (rng.uniform(0.9, 1.4) * math.sin(2.4 * k + a) if k else 0)
                fim, grosso = (FUNDURA - 0.03 if k == 0 else FUNDURA - rng.uniform(0.2, 0.45)), 0.72 if k == 0 else rng.uniform(0.4, 0.55)
                alto = fim - sobe + 0.1
                m.torno("Estalactite", FUNDA, (x, y, sobe - 0.1), [(grosso * 1.6, 0), (grosso * 0.7, alto * 0.34), (0, alto)], 6, (90, 0, 0))
    # o lustre: a roda de osso pendurada, com o fogo em cima
    y = 12.1
    lustre = "Balanca_TetoLustre"
    m.torus(lustre, OSSO, 2.9, 0.2, (0, y, MEIO), segments=16, tube_segments=4)
    for k in range(6):
        a = math.radians(60 * k + 30)
        x, q = 2.9 * math.cos(a), MEIO + 2.9 * math.sin(a)
        m.torno(lustre, OSSO, (x, y - 0.1, q), [(0.0, -0.3), (0.42, 0.0), (0.46, 0.34), (0.0, 0.36)], 6)
        m.torno(lustre, CHAMA, (x, y + 0.24, q), [(0, -0.04), (0.28, 0.26), (0, 0.82)], 6, **NEON)
        if k % 2 == 0:
            m.tube(lustre, OSSO, [(x, y, q), (0, H - 0.1, MEIO)], 0.07, segments=5, cap_rings=1)
    return m.fecha()


# ---------------------------------------------------------------------------
# 3 ferro: a casa das máquinas
# ---------------------------------------------------------------------------

def chapas(m, color, rebite, a, b, linhas, largo, vao=None):
    """As chapas de ferro parafusadas na parede: linhas = [(y0, y1), ...]; vao = (x0, x1, y1): onde não vai chapa."""
    n = max(1, round((b - a) / largo))
    for y0, y1 in linhas:
        for k in range(n):
            x0, x1 = a + (b - a) * k / n + 0.12, a + (b - a) * (k + 1) / n - 0.12
            if vao and x0 < vao[1] and x1 > vao[0] and y0 < vao[2]:
                continue
            m.chapa("Casca", color, redondo(x0, x1, y0, y1, 0.4, 1), 0.05)
            for x in (x0 + 0.42, x1 - 0.42):
                for y in (y0 + 0.42, y1 - 0.42):
                    m.chapa("Casca", rebite, oval(x, y, 0.19, n=5), 0.09)


def cano(m, color, pts, r=0.4, seg=8, cintas=(), label="Cano"):
    """O cano, com a cinta (a flange) em cada ponto de cintas = [(ponto, eixo), ...]."""
    m.sweep(label, color, pts, r, segments=seg, caps=False)
    for (x, y, z), eixo in cintas:
        turn = {"x": (0, 0, 90), "y": (0, 0, 0)}[eixo]
        with m.em((x, y, z), turn):
            m.torno(label, color, (0, -0.26, 0), [(r, 0), (r + 0.24, 0.26), (r, 0.52)], seg, top=False)


def mostrador(m, aro, cara, preto, x, y, r, z=0.0, ponteiro=40, olho=False):
    """O relógio de pressão: o aro, a cara clara, os riscos e o ponteiro."""
    m.botao("Aro", aro, x, y, [(r * 1.2, 0), (r * 1.12, 0.42), (r * 0.98, 0.3)], 14, z=z)
    m.chapa("Casca", cara, oval(x, y, r, n=14), z + 0.32)
    for k in range(7):
        a = math.radians(210 - 40 * k)
        co, se = math.cos(a), math.sin(a)
        m.chapa("Casca", preto, risco([(x + r * 0.72 * co, y + r * 0.72 * se), (x + r * 0.88 * co, y + r * 0.88 * se)], r * 0.045, 1), z + 0.35)
    a = math.radians(ponteiro)
    if olho:
        m.chapa("Casca", preto, oval(x, y - r * 0.12, r * 0.42, r * 0.46, 10), z + 0.36)
    else:
        m.chapa("Casca", preto, risco([(x - r * 0.2 * math.cos(a), y - r * 0.2 * math.sin(a)), (x + r * 0.62 * math.cos(a), y + r * 0.62 * math.sin(a))], [r * 0.12, r * 0.05], 2), z + 0.36)


def dentada(m, label, color, x, y, R, r, dentes, d, z, raios=6, cubo=None):
    """A engrenagem vista de frente: o aro com os dentes, os raios e o cubo."""
    def draw(bm):
        n, step = dentes * 2, math.pi / dentes
        fora = []
        for k in range(dentes):
            a = 2 * k * step
            fora += [(R, a - 0.62 * step), (R + 0.62, a - 0.34 * step), (R + 0.62, a + 0.34 * step), (R, a + 0.62 * step)]
        frente, tras = ([bm.verts.new((q * math.cos(a), q * math.sin(a), h)) for q, a in fora] for h in (d, 0))
        dentro, fundo = ([bm.verts.new((r * math.cos(2 * k * step), r * math.sin(2 * k * step), h)) for k in range(dentes)] for h in (d, 0))
        for k in range(len(fora)):
            j = (k + 1) % len(fora)
            bm.faces.new((tras[k], tras[j], frente[j], frente[k]))
        for k in range(dentes):
            j = (k + 1) % dentes
            bm.faces.new((dentro[k], dentro[j], fundo[j], fundo[k]))
            bm.faces.new((dentro[k], *frente[4 * k:4 * k + 4]))
            bm.faces.new((dentro[k], frente[4 * k + 3], frente[4 * j], dentro[j]))
        assert n
    m.add(label, color, draw, P((x, y, z)), raw=True)
    for k in range(raios):
        m.add(label, color, shape_run, P((x, y, z), (0, 0, 360 * k / raios)) @ P(((r + 0.15) / 2, 0, 0)), raw=True, prof=[(0, -0.42), (d * 0.7, -0.26), (d * 0.7, 0.26), (0, 0.42)], length=r + 0.15)
    m.botao(label, cubo or color, x, y, [(R * 0.34, 0), (R * 0.34, d), (R * 0.24, d + 0.22), (0, d + 0.22)], 10, z=z)


def volante(m, label, color, x, y, r, z):
    """O registro: o aro de pegar com quatro raios."""
    m.torus(label, color, r, r * 0.15, (x, y, z), (90, 0, 0), segments=11, tube_segments=4)
    for k in range(2):
        with m.em((x, y, z), (0, 0, 90 * k + 45)):
            m.box(label, color, (r * 2, r * 0.2, r * 0.16))
    m.botao(label, color, x, y, [(r * 0.26, -0.1), (r * 0.26, 0.16), (0, 0.24)], 8, z=z)


def ferro():
    corpo, claro, escuro = tinta(3)
    FERRO, CHUMBO, COBRE = mix(corpo, (196, 202, 218), 0.72), mix(escuro, (126, 132, 154), 0.62), mix(claro, (232, 166, 116), 0.6)
    CREME, VERM, BRASA, LUZ = (236, 222, 194), (200, 78, 66), (240, 142, 72), (255, 206, 138)
    m = Sala(3, sharp=46)
    with m.lado("Piso"):
        m.chapa("Chao", CHUMBO, [(X0 - SOBRA, -15 - SOBRA), (X1 + SOBRA, -15 - SOBRA), (X1 + SOBRA, 13 + SOBRA), (X0 - SOBRA, 13 + SOBRA)])
        for i in range(8):
            for j in range(6):
                x, y = -15.75 + 4.5 * i, -12.7 + 4.68 * j
                if abs(x) > 3 or y > 0:
                    m.chapa("Chao", FERRO, redondo(x - 2.1, x + 2.1, y - 2.2, y + 2.2, 0.45, 1), 0.03)
        # a passarela de grade, com a beirada de cobre, até a engrenagem deitada em volta do pedestal
        m.chapa("Chao", COBRE, [(-2.6, -15.0), (2.6, -15.0), (2.6, -4.5), (-2.6, -4.5)], 0.06)
        m.chapa("Chao", CHUMBO, [(-2.25, -15.0), (2.25, -15.0), (2.25, -4.5), (-2.25, -4.5)], 0.09)
        for k in range(9):
            m.chapa("Chao", FERRO, redondo(-1.95, 1.95, -14.7 + 1.06 * k, -14.05 + 1.06 * k, 0.2, 1), 0.12)
        dentes = []
        for k in range(18):
            a, w = 2 * math.pi * k / 18, math.pi / 18
            dentes += [(q * math.cos(a + t * w), q * math.sin(a + t * w)) for q, t in ((5.4, -0.62), (6.2, -0.36), (6.2, 0.36), (5.4, 0.62))]
        m.chapa("Chao", COBRE, dentes, 0.14)
        roda(m, CHUMBO, 3.0, 4.9, 0.18)
    m.pedestal(CHUMBO, [(3.36, 0), (3.36, 0.36), (2.8, 0.5), (2.8, 1.02), (3.3, 1.16), (3.3, 1.44), (2.9, 1.44)], CREME, 3.0, 18, 0.08)
    for k in range(10):  # os parafusos em volta do pé
        a = math.radians(36 * k + 18)
        m.torno("Pe", COBRE, (3.08 * math.cos(a), 0.36, MEIO + 3.08 * math.sin(a)), [(0.22, 0), (0.12, 0.15)], 6)
    parede_lisa(m, CHUMBO)
    frente_lisa(m, CHUMBO, COBRE)
    linhas = ((0.5, 6.7), (7.1, 13.5))
    for tag, s in m.lados():
        chapas(m, FERRO, COBRE, MEIO, 13, linhas, 4.7)
        # o cano grosso, os dois que sobem dele e o registro, que gira
        cano(m, COBRE, [(MEIO - 0.4, 3.2, 0.85), (13.4, 3.2, 0.85)], 0.5, 8, [((x, 3.2, 0.85), "x") for x in (-11, -4.3, 4.3)])
        for x in (-4.3, 4.3):
            cano(m, COBRE, [(x, 3.2, 0.8), (x, H, 0.8)], 0.34, 7, [((x, 10.6, 0.8), "y")])
        volante(m, "Girax_%sRegistro" % tag, VERM, -4.3, 6.4, 1.0, 1.5)
        for x in (-7.5, 7.4):  # a luminária
            m.botao("Luminaria", COBRE, x, 8.7, [(0.85, 0), (0.75, 0.32), (0.5, 0.42)], 10)
            m.botao("Luz_" + tag, LUZ, x, 8.7, [(0.52, 0.4), (0.42, 0.85), (0, 1.02)], 9, **NEON)
        if s < 0:  # os relógios de pressão
            mostrador(m, COBRE, CREME, INK, 0, 8.6, 1.9, 0.1, 62)
            mostrador(m, COBRE, CREME, INK, -1.45, 5.4, 0.9, 0.1, 130)
            mostrador(m, COBRE, CREME, INK, 1.45, 5.4, 0.9, 0.1, 20)
        else:  # o quadro das alavancas
            quadro = redondo(-2.5, 2.5, 4.9, 10.4, 0.5, 2)
            m.chapa("Casca", CREME, quadro, 0.24)
            m.friso("Quadro", COBRE, quadro, [(-0.22, 0), (-0.18, 0.4), (0.12, 0.4), (0.16, 0.24)], fecha=True)
            for k, sobe in enumerate((1, -1, 1)):
                x = -1.5 + 1.5 * k
                m.chapa("Casca", CHUMBO, redondo(x - 0.3, x + 0.3, 5.6, 8.4, 0.28, 2), 0.27)
                m.tube("Alavanca", COBRE, [(x, 7.0, 0.2), (x, 7.0 + 1.0 * sobe, 1.25)], 0.13, segments=6, cap_rings=1)
                m.sphere("Bola", VERM, 0.36, (x, 7.0 + 1.1 * sobe, 1.35), segments=7, rings=5)
                m.botao("Pisca_%sAviso%s" % (tag, "ABA"[k]), LUZ, x, 9.4, [(0.36, 0.24), (0.28, 0.48), (0, 0.56)], 8, **NEON)
    with m.lado("Frente"):
        chapas(m, FERRO, COBRE, X0, X1, linhas, 4.5, (-VAO - 0.6, VAO + 0.6, ALTO))
        for s in (-1, 1):
            cano(m, COBRE, [(s * 4.1, 0, 0.7), (s * 4.1, 11.2, 0.7), (s * 3.6, 11.9, 0.7), (0, 11.9, 0.7)], 0.42, 8, [((s * 4.1, 1.2, 0.7), "y"), ((s * 4.1, 7.6, 0.7), "y")])
            mostrador(m, COBRE, CREME, INK, s * 10.2, 7.3, 1.7, 0.1, 90 + 40 * s)
    # o fundo: a Dona Caldeira, com o fogão aceso na boca, e as duas engrenagens
    with m.lado("Fundo"):
        chapas(m, FERRO, COBRE, X0, X1, linhas, 4.5)
        x, y, R = 0, 7.7, 5.0
        m.botao("Caldeira", COBRE, x, y, [(R + 0.4, 0), (R + 0.36, 0.55), (R, 0.7)], 20)
        m.botao("Caldeira", FERRO, x, y, [(R, 0.6), (R * 0.985, 1.05), (R * 0.93, 1.35), (R * 0.72, 1.62), (0, 1.8)], 20)
        for k in range(20):
            a = math.radians(18 * k + 9)
            m.chapa("Casca", CHUMBO, oval(x + (R + 0.18) * math.cos(a), y + (R + 0.18) * math.sin(a), 0.13, n=5), 0.68)
        faixa = [(-4.3, 2.0), (-3.2, 2.9), (-1.6, 3.2), (0, 2.3), (1.6, 3.2), (3.2, 2.9), (4.3, 2.0), (4.1, 0.6), (2.9, -0.2), (1.4, -0.3), (0, 0.6), (-1.4, -0.3), (-2.9, -0.2), (-4.1, 0.6)]
        m.chapa("Casca", INK, [(x + a, y + b) for a, b in faixa], 1.84)
        for s in (-1, 1):
            mostrador(m, COBRE, CREME, INK, x + s * 1.85, y + 1.42, 1.04, 1.76, olho=True)
        volante(m, "Giraz_FundoNariz", VERM, x, y - 0.35, 0.72, 2.12)
        boca = [(-3.1, -1.5), (-1.6, -1.95), (0, -2.08), (1.6, -1.95), (3.1, -1.5), (2.7, -2.7), (1.5, -3.5), (0, -3.75), (-1.5, -3.5), (-2.7, -2.7)]
        m.chapa("Casca", BRASA, [(x + a, y + b) for a, b in boca], 1.86)
        m.friso("Boca", COBRE, [(x + a, y + b) for a, b in anti(boca)], [(-0.24, 1.5), (-0.24, 2.02), (0.2, 2.08), (0.2, 1.7)], fecha=True)
        for k in range(5):
            a = -2 + k
            m.chapa("Casca", CHUMBO, risco([(x + a, y - 1.55 - 0.42 * (1 - abs(a) / 3)), (x + a, y - 3.6 + 0.24 * a * a)], 0.13, 1), 1.96)
        for k in range(4):
            m.botao("Luz_Fundo", LUZ, x - 1.5 + k, y - 3.0 + 0.1 * abs(k - 1.5), [(0.24, 1.86), (0, 1.98)], 6, **NEON)
        cano(m, COBRE, [(x, 12.4, 1.0), (x, H, 1.0)], 1.0, 10, [((x, 13.0, 1.0), "y")])
        for s in (-1, 1):
            cano(m, COBRE, [(s * 1.6, 3.2, 0.7), (s * 18.4, 3.2, 0.7)], 0.5, 8, [((s * 7.6, 3.2, 0.7), "x")])
            m.chapa("Casca", CHUMBO, oval(s * 11.6, 8.6, 4.4, n=20), 0.12)
            dentada(m, "Giraz_FundoRoda%d" % (1 if s < 0 else 2), COBRE, s * 11.6, 8.6, 3.3, 2.3, 12, 0.7, 0.5, 6)
    # o teto: as chapas, os dois canos e o ventilador no tubo do meio
    with m.lado("Teto"):
        R, N = 5.6, 18
        m.vaza("Casca", CHUMBO, X0 - SOBRA, X1 + SOBRA, -13 - SOBRA, 15 + SOBRA, 0, 0, R, N)
        for x0, x1, y0, y1 in [(a, a + 7.6, b, b + 5.4) for a in (-15.6, -7.8 + 0.0, 0.2, 8.0) for b in (-12.8, 8.6)] + [(a, a + 7.6, b, b + 7.6) for a in (-15.6, 8.0) for b in (-7.0, 0.8)]:
            m.chapa("Casca", FERRO, redondo(x0, x1, y0, y1, 0.45, 1), 0.04)
        line = [[(q * math.cos(2 * math.pi * k / N), q * math.sin(2 * math.pi * k / N), z) for k in range(N + 1)] for q, z in ((R, 0), (R, -2.6))]
        m.fita("Casca", FERRO, line[0], line[1], lambda p: (-p.x, -p.y, 0))
        m.chapa("Casca", BRASA, oval(0, 0, R, n=N), -2.6)
        m.friso("Friso", COBRE, oval(0, 0, R + 0.4, n=N), [(-0.5, 0), (-0.42, 0.42), (0.36, 0.42), (0.44, 0)], fecha=True)
        for x in (-16.6, 16.6):
            cano(m, COBRE, [(x, -13.4, 0.9), (x, 15.4, 0.9)], 0.52, 8)
        for k in range(8):
            a = math.radians(45 * k + 22.5)
            m.botao("Luz_Teto", LUZ, 7.0 * math.cos(a), 7.0 * math.sin(a), [(0.36, 0.04), (0.26, 0.3), (0, 0.34)], 7, **NEON)
    pas = "Gira_TetoVentilador"
    for k in range(4):
        with m.em((0, 14.9, MEIO), (0, 90 * k, 0)):
            m.slab(pas, FERRO, lp.rounded_outline([(0.7, -0.6), (4.9, -1.5), (4.9, 1.3), (0.7, 0.6)], [0.1, 1.1, 1.1, 0.1], 3), 0.16, rot=(16, 0, 0), plane="XZ")
    m.torno(pas, FERRO, (0, 14.1, MEIO), [(0, 0), (0.8, 0.2), (1.0, 0.6), (1.0, 1.2)], 12)
    return m.fecha()


# ---------------------------------------------------------------------------
# 4 aço: a cápsula espacial
# ---------------------------------------------------------------------------

def ceu_de_estrelas(m, color, x0, x1, y0, y1, z, quantas, seed, fora=None):
    """Estrelinhas de quatro pontas espalhadas num pano de fundo; fora(x, y): onde não vai."""
    rng = random.Random(seed)
    while quantas > 0:
        x, y, r = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0.09, 0.26)
        if fora and fora(x, y):
            continue
        quantas -= 1
        m.chapa("Casca", color, [(x + q * math.sin(math.pi * k / 4), y + q * math.cos(math.pi * k / 4)) for k, q in enumerate((r, r * 0.34) * 4)][::-1] if r > 0.18 else [(x - r, y), (x, y - r), (x + r, y), (x, y + r)], z)


def escotilha(m, aro, ceu, estrela, x, y, r, seed, fundo=True):
    """A janela redonda da nave: o aro grosso com os parafusos e, lá fora, as estrelas."""
    m.friso("Aro", aro, oval(x, y, r + 0.24, n=15), [(-0.36, 0), (-0.34, 0.42), (0.16, 0.5), (0.3, 0.06)], fecha=True)
    if fundo:
        m.chapa("Casca", ceu, oval(x, y, r + 0.1, n=15), 0.06)
        ceu_de_estrelas(m, estrela, x - r, x + r, y - r, y + r, 0.09, 6, seed, lambda a, b: math.hypot(a - x, b - y) > r * 0.8)


def gavetas(m, fundo, porta, botao, x0, x1, y0, y1, nx, ny):
    """A parede de cofres de aluguel: as portinhas, cada uma com o segredo redondo e o puxador."""
    m.chapa("Casca", fundo, redondo(x0, x1, y0, y1, 0.35, 2), 0.04)
    w, h = (x1 - x0 - 0.2) / nx, (y1 - y0 - 0.2) / ny
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + 0.1 + w * (i + 0.5), y0 + 0.1 + h * (j + 0.5)
            m.chapa("Casca", porta, redondo(x - w / 2 + 0.1, x + w / 2 - 0.1, y - h / 2 + 0.1, y + h / 2 - 0.1, 0.22, 1), 0.08)
            m.chapa("Casca", fundo, oval(x + w * 0.2, y, 0.36, n=9), 0.11)
            m.chapa("Casca", botao, oval(x + w * 0.2, y, 0.17, n=6), 0.14)
            m.chapa("Casca", fundo, risco([(x - w * 0.24, y - 0.3), (x - w * 0.24, y + 0.3)], 0.09, 1), 0.11)


def aco():
    corpo, claro, escuro = tinta(4)
    ACO, CLARO, ESCURO = mix(corpo, claro, 0.35), mix(claro, corpo, 0.2), mix(escuro, (74, 92, 124), 0.5)
    NOITE, CORAL, AREIA, LUZ = (38, 46, 86), (232, 118, 92), (248, 190, 138), (196, 226, 255)
    m = Sala(4, sharp=46)
    with m.lado("Piso"):
        # as placas do piso abrem em roda, em volta da pista de pouso
        m.chapa("Chao", ESCURO, [(X0 - SOBRA, -15 - SOBRA), (X1 + SOBRA, -15 - SOBRA), (X1 + SOBRA, 13 + SOBRA), (X0 - SOBRA, 13 + SOBRA)])
        n = 16
        for r0, r1 in ((7.2, 12.2), (12.5, 17.6), (17.9, 26)):
            for k in range(n):
                a0, a1 = (2 * math.pi * (k + q) / n for q in (0, 1))
                g = 0.14 / r0
                pts = [(r * math.cos(a), r * math.sin(a)) for r, a in ((r0, a0 + g), (r1, a0 + g * r0 / r1), (r1 / math.cos((a1 - a0) / 2) if r1 > 20 else r1 * 1.02, (a0 + a1) / 2), (r1, a1 - g * r0 / r1), (r0, a1 - g), (r0 * 0.995, (a0 + a1) / 2))]
                poly = recorta(pts, X0, X1, -15, 13)
                if poly and not (abs((a0 + a1) / 2 - 1.5 * math.pi) < 0.25):
                    m.chapa("Chao", ACO, poly, 0.03)
        m.chapa("Chao", CLARO, [(-2.7, -15), (2.7, -15), (2.7, -5), (-2.7, -5)], 0.05)
        m.chapa("Chao", ESCURO, [(-2.35, -15), (2.35, -15), (2.35, -5), (-2.35, -5)], 0.08)
        for k in range(4):  # as setas da pista
            y = -13.9 + 2.0 * k
            m.chapa("Chao", CORAL, [(-1.5, y - 0.5), (0, y + 0.5), (1.5, y - 0.5), (1.5, y + 0.3), (0, y + 1.3), (-1.5, y + 0.3)], 0.11)
        roda(m, CLARO, 3.0, 6.9, 0.1)
        roda(m, ESCURO, 3.0, 6.5, 0.13)
        roda(m, CORAL, 4.6, 5.1, 0.16)
        for s in (-1, 1):
            for k in range(5):
                m.botao("Luz_Piso", LUZ, s * 2.98, -14.2 + 1.9 * k, [(0.24, 0.02), (0.18, 0.16), (0, 0.2)], 7, **NEON)
    m.pedestal(CLARO, [(3.36, 0), (3.36, 0.24), (2.45, 0.64), (3.3, 1.2), (3.34, 1.42), (3.0, 1.44)], NOITE, 3.05, 18, 0.08)
    parede_lisa(m, CLARO, lados=("Esq", "Dir"))
    frente_lisa(m, CLARO, ESCURO)

    def costela(x, vira=True):
        """A costela da nave: a cinta grossa que sobe a parede e vira no teto."""
        m.tira("Costela", ESCURO, x - 0.5, x + 0.5, [(0.7, 0), (0.7, 11.65 if vira else H)])
        for s in (-1, 1):
            m.cru("Costela", ESCURO, [[(x + s * 0.5, 0, 0), (x + s * 0.5, 0, 0.7), (x + s * 0.5, 11.65 if vira else H, 0.7), (x + s * 0.5, 11.65 if vira else H, 0)]], (s, 0, 0))
        if not vira:
            return
        parede, m.tag = m.tag, "Teto"  # (do alto da parede em diante ela some junto com o teto)
        m.tira("Costela", ESCURO, x - 0.5, x + 0.5, [(0.7, 11.65), (0.95, 12.4), (1.55, 13.25), (2.6, H - 0.1)])
        for s in (-1, 1):
            m.cru("Costela", ESCURO, [[(x + s * 0.5, b, a) for b, a in ((11.65, 0), (11.65, 0.7), (12.4, 0.95), (13.25, 1.55), (H - 0.1, 2.6), (H, 2.6), (H, 0))]], (s, 0, 0))
        m.tag = parede
    for tag, s in m.lados():
        for x in (-11.4, -3.9, 3.9, 11.2):
            costela(x)
        for k, (x0, x1) in enumerate(((-10.7, -4.6), (-3.2, 3.2), (4.6, 10.5))):
            x = (x0 + x1) / 2
            gavetas(m, ESCURO, ACO, CORAL, x0, x1, 0.5, 4.9, 3, 2)
            escotilha(m, ESCURO, NOITE, CLARO, x, 8.3, 1.95, 7 * k + s)
        for x in (-7.65, 7.55):
            m.botao("Luz_" + tag, LUZ, x, 11.1, [(0.4, 0.02), (0.32, 0.26), (0, 0.34)], 8, sx=2.4, **NEON)
        if s < 0:  # um planetinha
            m.chapa("Casca", AREIA, oval(0.3, 8.0, 0.95, n=14), 0.12)
            m.chapa("Casca", CORAL, risco([(-1.1, 7.6), (1.65, 8.45)], [0.1, 0.1], 2), 0.15)
        else:  # quem está espiando do lado de fora
            m.chapa("Casca", ACO, anti(curva([(-1.4, 6.95), (-1.45, 8.0), (-0.95, 9.2), (0, 9.62), (0.95, 9.2), (1.45, 8.0), (1.4, 6.95)], 2)), 0.12)
            m.chapa("Casca", INK, [(-1.24, 8.5), (0, 8.3), (1.24, 8.5), (1.22, 7.7), (0.55, 7.55), (0, 7.85), (-0.55, 7.55), (-1.22, 7.7)], 0.15)
            m.olhos(0, 8.05, 0.16, 0.6, 0.34, olhar=(-0.2, -0.3), cor=CLARO)
    with m.lado("Frente"):
        m.friso("Friso", ESCURO, [(-VAO - 0.47, 0), (-VAO - 0.47, ALTO + 0.2), (-VAO - 0.2, ALTO + 0.47), (VAO + 0.2, ALTO + 0.47), (VAO + 0.47, ALTO + 0.2), (VAO + 0.47, 0)], [(-0.45, 0), (-0.4, 0.5), (0.3, 0.5), (0.45, 0)])
        for s in (-1, 1):
            costela(s * 5.4)
            costela(s * 16.2)
            gavetas(m, ESCURO, ACO, CORAL, min(s * 6.4, s * 15.2), max(s * 6.4, s * 15.2), 0.5, 4.9, 4, 2)
            escotilha(m, ESCURO, NOITE, CLARO, s * 10.8, 8.3, 1.95, 60 + s)
    # o fundo: a janela redonda com o Planeta Ladrão lá fora
    y, R, N = 7.9, 5.5, 24
    with m.lado("Fundo"):
        m.vaza("Casca", CLARO, -8.2, 8.2, 0, H, 0, y, R, N)
        m.cru("Casca", CLARO, [[(s * 8.2, 0, 0), (s * (X1 + SOBRA), 0, 0), (s * (X1 + SOBRA), H, 0), (s * 8.2, H, 0)] for s in (-1, 1)], (0, 0, 1))
        aro = oval(0, y, R, n=N)
        m.fita("Aro", ESCURO, [(a, b, 0) for a, b in aro + aro[:1]], [(a, b, -1.2) for a, b in aro + aro[:1]], lambda p: (-p.x, y - p.y, 0))
        m.friso("Aro", ESCURO, oval(0, y, R + 0.5, n=N), [(-0.62, 0), (-0.55, 0.7), (-0.2, 1.0), (0.3, 1.0), (0.62, 0.2), (0.62, 0)], fecha=True)
        for k in range(12):
            a = math.radians(30 * k + 15)
            m.chapa("Casca", CORAL, oval((R + 0.45) * math.cos(a), y + (R + 0.45) * math.sin(a), 0.2, n=7), 1.03)
        x0, x1, y0, y1, z = -8.4, 8.4, y - 7.4, y + 7.4, -6.5  # a noite é uma caixa: de nenhum canto se vê o fim dela
        m.chapa("Casca", NOITE, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z)
        for (a, b), (q, w) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            m.cru("Casca", NOITE, [[(a, b, z), (q, w, z), (q, w, -1.0), (a, b, -1.0)]], (-(a + q), 2 * y - b - w, 0))
        px, py, r = 0.9, y + 0.5, 3.1
        ceu_de_estrelas(m, CLARO, -8, 8, y - 7, y + 7, -6.4, 42, 5, lambda a, b: math.hypot(a - px, b - py) < r + 0.8)
        # o planeta, em faixas, com o anel e a máscara
        cortes = [-90, -58, -36, -12, 10, 34, 58, 90]
        for k, (b0, b1) in enumerate(zip(cortes, cortes[1:])):
            line = [[(px + r * math.cos(math.radians(b)) * math.sin(math.radians(a)), py + r * math.sin(math.radians(b)), -5.6 + r * math.cos(math.radians(b)) * math.cos(math.radians(a))) for a in range(-90, 91, 18)] for b in (b0, b1)]
            m.fita("Casca", AREIA if k % 2 else CORAL, line[0], line[1], lambda p: (p.x - px, p.y - py, p.z + 5.6), weld=2e-3)
        with m.em((px, py - 0.5, -5.0), (0, 0, -14)):
            ring = [[(q * math.cos(math.radians(a)), -q * 0.26 * math.sin(math.radians(a)), q * 0.94 * math.sin(math.radians(a))) for a in range(-8, 189, 14)] for q in (r * 1.16, r * 1.62)]
            m.fita("Casca", CLARO, ring[0], ring[1], (0, 0.96, 0.27))
        faixa = [(-0.88, 0.32), (-0.6, 0.46), (-0.25, 0.42), (0, 0.27), (0.25, 0.42), (0.6, 0.46), (0.88, 0.32), (0.9, 0.08), (0.62, -0.04), (0.25, 0.0), (0, 0.12), (-0.25, 0.0), (-0.62, -0.04), (-0.9, 0.08)]

        def bola(a, b, q=1.06, px=px, py=py, r=r):
            return (px + r * a, py + r * b, -5.6 + r * q * math.sqrt(max(0.02, 1 - a * a - b * b)))
        cima, baixo = faixa[:7], faixa[7:][::-1]
        meio = [((a + q) / 2, (b + w) / 2) for (a, b), (q, w) in zip(cima, baixo)]
        for u, v in ((baixo, meio), (meio, cima)):
            m.fita("Casca", INK, [bola(a, b) for a, b in u], [bola(a, b) for a, b in v], (0, 0, 1))
        for s in (-1, 1):
            with m.em(bola(s * 0.42, 0.21, 1.08), (-12, s * 24, 0)):
                m.botao("Casca", CLARO, 0, 0, [(0.56, 0.0), (0, 0.2)], 9)
                m.botao("Casca", INK, 0, -0.1, [(0.27, 0.12), (0, 0.24)], 7)
        # a parede dos dois lados
        for s in (-1, 1):
            costela(s * 7.6, False)
            costela(s * 16.6, False)
            gavetas(m, ESCURO, ACO, CORAL, min(s * 8.6, s * 15.6), max(s * 8.6, s * 15.6), 0.5, 4.9, 3, 2)
            escotilha(m, ESCURO, NOITE, CLARO, s * 12.1, 8.3, 1.95, 80 + s)
        # o astronauta que fugiu com o saco: dá voltas para sempre
        fuga = "Giraz_FundoAstronauta"
        with m.em((-3.6, y + 2.2, -4.2), (0, 14, -22), 0.72):
            m.sphere(fuga, CLARO, 0.95, (0, 1.2, 0), segments=9, rings=6)
            m.botao(fuga, INK, 0, 1.2, [(0.7, 0.62), (0.5, 0.95), (0, 1.08)], 9, sx=1.05, sy=0.8)
            m.capsule(fuga, CLARO, 0.7, 0.72, (0, -0.2, 0), segments=8, rings=2)
            for q, line in enumerate((((0.55, 0.2, 0), (1.35, 0.7, 0.2), (1.7, 1.5, 0.2)), ((-0.55, 0.2, 0), (-1.4, 0.0, 0.3), (-1.9, 0.7, 0.3)), ((0.32, -0.9, 0), (0.7, -1.7, 0.2), (0.5, -2.5, 0)), ((-0.32, -0.9, 0), (-0.8, -1.6, 0.3), (-1.4, -2.2, 0)))):
                m.tube(fuga, CLARO, line, 0.3, segments=5, cap_rings=1)
            m.sphere(fuga, CORAL, 0.85, (-2.3, 1.7, 0.2), segments=8, rings=5, scale=(1, 0.95, 1))
            m.torno(fuga, CORAL, (-2.02, 2.42, 0.2), [(0.16, 0), (0.42, 0.42), (0, 0.42)], 7, (0, 0, -18))
    # o teto: a curva da nave, a claraboia redonda e o móbile dos planetas
    with m.lado("Teto"):
        R, N = 5.4, 20
        m.vaza("Casca", CLARO, X0 + 1.8, X1 - 1.8, -13 - SOBRA, 15 - 1.8, 0, 0, R, N)
        # a curva da nave, da parede ao teto: nas laterais e na do elevador (no fundo fica a janela)
        rings = [[(x + math.copysign(q, -x), 15 - q if y > 0 else y, z) for x, y in ((X0, -13 - SOBRA), (X0, 15), (X1, 15), (X1, -13 - SOBRA))] for z, q in ((2.35, 0.0), (1.5, 0.3), (0.6, 0.95), (0.0, 1.9))]
        for a, b in zip(rings, rings[1:]):
            m.fita("Curva", CLARO, a, b, lambda p: (-p.x * 0.6, -max(0.0, p.y - 10), 14))
        for y in (-11.2, -3.9, 3.9, 11.4):  # as costelas passam pelo teto, de um lado ao outro
            dentro = math.sqrt(max(0.0, (R + 0.7) ** 2 - y * y)) if abs(y) < R else 0.0
            for x0, x1 in ((X0 + 1.7, -dentro), (dentro, X1 - 1.7)):
                m.chapa("Casca", ESCURO, [(x0, y - 0.5), (x1, y - 0.5), (x1, y + 0.5), (x0, y + 0.5)], 0.06)
        line = [[(q * math.cos(2 * math.pi * k / N), q * math.sin(2 * math.pi * k / N), z) for k in range(N + 1)] for q, z in ((R, 0), (R, -1.4))]
        m.fita("Casca", ACO, line[0], line[1], lambda p: (-p.x, -p.y, 0))
        m.chapa("Casca", NOITE, oval(0, 0, R, n=N), -1.4)
        ceu_de_estrelas(m, CLARO, -R, R, -R, R, -1.34, 16, 9, lambda a, b: math.hypot(a, b) > R - 0.5)
        m.friso("Friso", ESCURO, oval(0, 0, R + 0.4, n=N), [(-0.5, 0), (-0.42, 0.42), (0.36, 0.42), (0.44, 0)], fecha=True)
        for k in range(8):
            a = math.radians(45 * k + 22.5)
            m.botao("Luz_Teto", LUZ, (R + 1.7) * math.cos(a), (R + 1.7) * math.sin(a), [(0.36, 0.02), (0.26, 0.22), (0, 0.28)], 7, **NEON)
    mobile, y = "Gira_TetoPlanetas", 12.9
    m.torus(mobile, CLARO, 3.6, 0.08, (0, y, MEIO), segments=20, tube_segments=3)
    m.torno(mobile, CLARO, (0, y, MEIO), [(0.09, 0), (0.09, 2.4)], 4)
    m.sphere(mobile, AREIA, 0.85, (0, y, MEIO), segments=9, rings=6)
    for k, (r, q, color) in enumerate(((3.6, 0.5, CORAL), (2.4, 0.34, CLARO), (3.6, 0.4, AREIA), (2.0, 0.26, CORAL))):
        a = math.radians(90 * k + 20)
        x, z = r * math.cos(a), MEIO + r * math.sin(a)
        m.rod(mobile, CLARO, (0, y, MEIO), (x, y, z), 0.06)
        m.sphere(mobile, color, q, (x, y, z), segments=7, rings=5)
    return m.fecha()


# ---------------------------------------------------------------------------
# 5 ouro: o palácio do Rei Ladrão
# ---------------------------------------------------------------------------

def xadrez(m, cores, passo):
    """O piso de pedra polida em losangos de duas cores."""
    d = passo / math.sqrt(2)
    n = int(40 / d) + 1
    polys = ([], [])
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            if (i + j) % 2:
                continue
            poly = recorta([(i * d, (j - 1) * d), ((i + 1) * d, j * d), (i * d, (j + 1) * d), ((i - 1) * d, j * d)], X0 - SOBRA, X1 + SOBRA, -15 - SOBRA, 13 + SOBRA)
            if poly:
                polys[i % 2].append([(x, y, 0) for x, y in poly])
    for color, rows in zip(cores, polys):
        m.cru("Casca", color, rows, (0, 0, 1))


def roda(m, color, r0, r1, z, n=24):
    """Um anel chapado no chão, em volta do pedestal."""
    ring = [[(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n + 1)] for r in (r0, r1)]
    m.fita("Casca", color, ring[0], ring[1], (0, 0, 1))


def pilha_de_moedas(m, color, x, y0, y1, r, seed, n=6, seg=5):
    """A coluna que é uma pilha de moedas, nenhuma bem certinha em cima da outra."""
    rng, h = random.Random(seed), (y1 - y0) / n
    for k in range(n):
        q = r - (0.12 if k % 2 else 0.0)
        m.meia("Moeda", color, x + rng.uniform(-0.09, 0.09), y0 + h * k, rng.uniform(0.0, 0.1), [(q - 0.2, 0), (q, 0.02), (q, h - 0.06), (q - 0.2, h)][1 if k % 2 else 0:3 if k % 2 else 4], seg)


def moeda(m, ouro, claro, x, y, r, preto=INK):
    """A moeda mascarada: a beirada alta, a cara funda e a máscara no meio."""
    m.botao("Moeda", ouro, x, y, [(r, 0), (r * 0.98, 0.36), (r * 0.84, 0.36), (r * 0.8, 0.24)], 13)
    k = r / 2.3
    borda = [(-1.5, 0.42), (-0.8, 0.66), (0, 0.34), (0.8, 0.66), (1.5, 0.42), (1.36, -0.32), (0.62, -0.5), (0, -0.08), (-0.62, -0.5), (-1.36, -0.32)]
    m.chapa("Casca", preto, [(x + k * a, y + k * b) for a, b in borda], 0.28)
    m.olhos(x, y + 0.08 * k, 0.29, 0.74 * k, 0.32 * k, cor=claro, preto=preto)


def retrato(m, x, y, tipo, ouro, preto, claro, z):
    """O busto em relevo de um parente do Rei, de máscara: cada um com o cabelo, a orelha ou o chapéu dele."""
    def r(pts, d, bev=0.14, at=0.0):
        pts = anti([(x + a, y + b) for a, b in pts])
        m.add("Retrato", ouro, shape_facets, None, raw=True, rings=[(pts, z + at), (encolhe(pts, bev), z + at + d)], back=False)
    largo = 2.0 if tipo in ("cao", "gato", "bebe") else 2.2
    r(curva([(-largo, 0.05), (-largo * 0.86, 1.1), (-0.95, 1.75), (0, 1.86), (0.95, 1.75), (largo * 0.86, 1.1), (largo, 0.05)], 2), 0.34)
    r(redondo(-0.5, 0.5, 1.4, 2.4, 0.2, 1), 0.44)
    cara = oval(0, 3.35, 1.2, 1.34, 12)
    if tipo == "vovo":
        r(oval(0, 3.6, 1.5, 1.52, 10), 0.36)
        r(oval(0, 5.3, 0.62, 0.55, 9), 0.44)
        for a in (-1.1, 0, 1.1):  # o colar de bolas
            r(oval(a * 0.66, 1.62 - 0.36 * (1 - (a / 1.4) ** 2), 0.24, n=6), 0.2, 0.1, 0.32)
    elif tipo == "cao":
        for q in (-1, 1):
            r(anti([(q * a, b) for a, b in ((0.7, 4.55), (1.5, 4.3), (1.95, 3.2), (1.7, 2.2), (1.2, 2.2), (0.95, 3.4))]), 0.6)
    elif tipo == "gato":
        for q in (-1, 1):
            r(anti([(q * a, b) for a, b in ((0.25, 4.5), (1.15, 5.45), (1.35, 3.6))]), 0.36)
    elif tipo == "cartola":
        r(redondo(-0.95, 0.95, 4.35, 6.0, 0.15, 1), 0.6)
        r(redondo(-1.6, 1.6, 4.22, 4.56, 0.16, 1), 0.8)
    elif tipo == "moca":
        r(curva([(-1.5, 1.9), (-1.75, 3.2), (-1.3, 4.7), (0, 5.15), (1.3, 4.7), (1.75, 3.2), (1.5, 1.9)], 2), 0.34)
        r(oval(0.95, 4.75, 0.42, n=7), 0.6)
    elif tipo == "bebe":
        r(risco(curva([(0, 4.5), (0.05, 5.1), (0.5, 5.3), (0.55, 4.95), (0.25, 4.95)], 2), 0.12), 0.4, 0.06)
        for q in (-1, 1):
            r(oval(q * 1.25, 3.2, 0.32, n=7), 0.4)
    r(cara, 0.56, 0.24)
    if tipo in ("cao", "gato"):
        r(oval(0, 2.86, 0.62, 0.46, 10), 0.3, 0.16, 0.44)
        m.chapa("Casca", preto, [(x + a, y + b) for a, b in oval(0, 3.08, 0.24, 0.17, 7)], z + 0.76)
    elif tipo == "bebe":
        r(oval(0, 2.66, 0.36, n=9), 0.24, 0.1, 0.5)
        r(oval(0, 2.66, 0.16, n=7), 0.2, 0.08, 0.7)
    else:
        r(oval(0, 3.06, 0.2, 0.3, 7), 0.24, 0.1, 0.5)
        if tipo == "cartola":
            r(curva([(-0.95, 2.95), (-0.5, 2.62), (0, 2.78), (0.5, 2.62), (0.95, 2.95), (0.5, 2.36), (0, 2.5), (-0.5, 2.36)], 1), 0.2, 0.08, 0.5)
    faixa = [(-1.2, 3.86), (-0.6, 4.02), (0, 3.78), (0.6, 4.02), (1.2, 3.86), (1.2, 3.42), (0.55, 3.22), (0, 3.44), (-0.55, 3.22), (-1.2, 3.42)]
    m.chapa("Casca", preto, [(x + a, y + b) for a, b in faixa], z + 0.6)
    m.olhos(x, y + 3.62, z + 0.61, 0.52, 0.24, cor=claro, preto=preto, n=7)


def moldura_de_arco(m, color, x, r, base, spring, w, d, n=8, chave=True):
    """O friso em volta de um arco, com a pedra do meio."""
    m.friso("Friso", color, arco(x, r + w / 2, base, spring, n), [(-w / 2, 0), (-w * 0.3, d), (w * 0.3, d), (w / 2, 0)])
    if chave:
        y = spring + r + w / 2
        m.relevo("Friso", color, [(x - w * 0.55, y - w * 0.9), (x + w * 0.55, y - w * 0.9), (x + w * 0.85, y + w * 0.9), (x - w * 0.85, y + w * 0.9)], d * 1.7, 0.1)


def rei(m, ouro, escuro, preto, claro):
    """O busto do Rei Ladrão, dentro do nicho do fundo."""
    z = -0.35
    m.meia("Rei", ouro, 0, 0, z, [(3.2, 0), (3.1, 0.8), (2.2, 2.2), (2.8, 3.6), (3.75, 4.8), (3.8, 5.4), (3.2, 6.1), (1.6, 6.75), (1.05, 7.2), (1.05, 7.7)], 9, a0=-22, a1=202, sz=0.55)
    m.tube("Colar", escuro, curva([(-1.75, 6.75, z + 0.75), (-1.75, 5.7, z + 1.72), (0, 4.35, z + 2.05), (1.75, 5.7, z + 1.72), (1.75, 6.75, z + 0.75)], 2), 0.16, segments=5, cap_rings=1)
    m.botao("Colar", escuro, 0, 4.05, [(0.78, 0), (0.74, 0.26), (0.5, 0.26), (0.46, 0.16)], 10, z=z + 1.9)
    for s in (-1, 1):
        m.sphere("Rei", ouro, 0.42, (s * 1.86, 8.75, z + 0.1), segments=6, rings=4, scale=(0.7, 1.1, 0.8))
    m.botao("Rei", ouro, 0, 8.9, [(1.86, -0.3), (1.84, 0.35), (1.55, 1.05), (0.95, 1.6), (0, 1.82)], 12, sy=1.08, z=z)
    # a barba, o bigode e o nariz
    m.botao("Barba", escuro, 0, 7.75, [(1.68, 0), (1.5, 0.9), (0.85, 1.65), (0, 1.92)], 10, sy=0.88, z=z)
    for s in (-1, 1):
        m.tube("Barba", escuro, [(0, 8.2, z + 1.98), (s * 0.7, 8.02, z + 1.86), (s * 1.3, 8.3, z + 1.35), (s * 1.62, 8.75, z + 1.05)], [0.24, 0.32, 0.26, 0.08], segments=5, cap_rings=1)
    m.sphere("Rei", ouro, 0.34, (0, 8.62, z + 1.86), segments=6, rings=4)
    # a coroa: o aro e as pontas com bolinha (só a metade da frente: a outra fica no nicho)
    low, high = [], []
    for k in range(9):
        a, tip = math.pi * (k - 0.5) / 7, k in (0, 2, 4, 6, 8)
        low.append((1.62 * math.cos(a), 9.95, z + 1.6 * math.sin(a)))
        high.append(((1.95 if tip else 1.78) * math.cos(a), 11.85 if tip else 10.75, z + (1.92 if tip else 1.75) * math.sin(a)))
        if tip:
            m.torno("Barba", escuro, (high[-1][0], 11.7, high[-1][2]), [(0, 0), (0.28, 0.26), (0, 0.54)], 5)
    m.fita("Rei", ouro, low, high, lambda p: (p.x, 0, p.z - z))
    m.meia("Barba", escuro, 0, 9.8, z, [(1.62, 0), (1.78, 0.2), (1.64, 0.44)], 8, a0=-12, a1=192)
    # a máscara dá a volta na cabeça
    ang = [math.radians(a) for a in (-82, -58, -34, -14, 0, 14, 34, 58, 82)]
    up, down = (0.3, 0.42, 0.5, 0.42, 0.3, 0.42, 0.5, 0.42, 0.3), (-0.24, -0.34, -0.42, -0.26, -0.12, -0.26, -0.42, -0.34, -0.24)
    line = lambda dy: [(1.95 * math.sin(a), 9.22 + v, z + 1.93 * math.cos(a)) for a, v in zip(ang, dy)]  # noqa: E731
    m.fita("Mascara", preto, line(down), line(up), lambda p: (p.x, 0, p.z - z))
    for s in (-1, 1):
        with m.em((s * 0.72, 9.24, z + 1.76), (0, s * 21, 0)):
            m.botao("Casca", claro, 0, 0, [(0.38, 0.02), (0, 0.15)], 8, sy=1.12)
            m.botao("Casca", preto, -s * 0.04, -0.06, [(0.18, 0.15), (0, 0.19)], 6, sy=1.12)


def ouro():
    corpo, claro, escuro = tinta(5)
    OURO, BRONZE, CREME, MEL = mix(claro, (248, 198, 106), 0.7), mix(escuro, (196, 140, 72), 0.6), (236, 222, 196), (212, 180, 138)
    VINHO, AZUL, LUZ = (142, 46, 62), (58, 70, 124), (255, 214, 140)
    m = Sala(5, sharp=44)
    with m.lado("Piso"):
        xadrez(m, (CREME, MEL), 3.8)
        m.chapa("Tapete", OURO, [(-2.3, -15.0), (2.3, -15.0), (2.3, -5.0), (-2.3, -5.0)], 0.04)
        m.chapa("Tapete", VINHO, [(-1.95, -15.0), (1.95, -15.0), (1.95, -5.0), (-1.95, -5.0)], 0.08)
        roda(m, OURO, 3.0, 6.0, 0.06)
        roda(m, VINHO, 3.0, 5.65, 0.1)
        roda(m, OURO, 4.2, 4.4, 0.13)
    m.pedestal(CREME, [(3.36, 0), (3.36, 0.3), (2.6, 0.56), (2.6, 0.84), (3.3, 1.1), (3.3, 1.44), (2.8, 1.44)], VINHO, 3.0, 16, 0.08)
    parede_lisa(m, CREME, lados=("Esq", "Dir"))
    frente_lisa(m, CREME, OURO)

    def barrado(*partes, todo):
        """O lambri de veludo com as réguas douradas, em cada pedaço, e a cimalha de ponta a ponta."""
        for a, b in partes:
            m.tira("Friso", OURO, a, b, [(0.32, 0), (0.32, 0.55), (0.14, 0.7)])
            m.chapa("Casca", VINHO, [(a, 0.6), (b, 0.6), (b, 3.1), (a, 3.1)], 0.14)
            m.tira("Friso", OURO, a, b, [(0.14, 2.96), (0.34, 3.08), (0.34, 3.32), (0.0, 3.44)])
        m.tira("Friso", OURO, *todo, [(0.0, 12.8), (0.34, 12.95), (0.42, 13.3), (0.9, 13.55), (0.9, 13.85), (1.0, H)])
    def pe_e_cabeca(x):
        m.meia("Coluna", BRONZE, x, 0, 0, [(1.4, 0), (1.4, 0.5), (0.95, 0.95)], 6)
        m.meia("Coluna", BRONZE, x, 11.95, 0, [(0.7, 0), (1.05, 0), (1.45, 0.85)], 6)

    familia = {"Esq": ("vovo", "cao", "cartola"), "Dir": ("moca", "gato", "bebe")}
    for tag, s in m.lados():
        barrado((MEIO, 13), todo=(MEIO - SOBRA, 13 + SOBRA))
        for x, tipo in zip((-7.7, 0, 7.6), familia[tag]):
            base, spring, r = 4.0, 8.4, 2.35
            m.chapa("Casca", VINHO, arco(x, r + 0.1, base, spring, 8)[::-1], 0.05)
            moldura_de_arco(m, OURO, x, r, base, spring, 0.42, 0.34)
            m.tira("Friso", OURO, x - r - 0.5, x + r + 0.5, [(0.0, base - 0.4), (0.42, base - 0.2), (0.05, base)])
            retrato(m, x, base, tipo, OURO, INK, CREME, 0.05)
            m.botao("Luz_" + tag, LUZ, x, 11.52, [(0.36, 0.2), (0.28, 0.52), (0, 0.6)], 7, **NEON)
        for x in (-3.85, 3.8):
            pilha_de_moedas(m, OURO, x, 0.9, 12.0, 0.95, 7 * s + x)
            pe_e_cabeca(x)
        for x in (-14.2, 12.3):  # a pilastra dos cantos
            m.tira("Friso", OURO, x - 0.7, x + 0.7, [(0.3, 3.4), (0.3, 12.0)])
    with m.lado("Frente"):
        barrado((X0, -VAO - 0.5), (VAO + 0.5, X1), todo=(X0 - SOBRA, X1 + SOBRA))
        m.friso("Friso", OURO, [(-VAO - 0.25, 0), (-VAO - 0.25, ALTO + 0.25), (VAO + 0.25, ALTO + 0.25), (VAO + 0.25, 0)], [(-0.25, 0), (-0.25, 0.3), (0.25, 0.3), (0.25, 0)])
        for s in (-1, 1):
            moeda(m, OURO, CREME, s * 10.4, 7.8, 2.5)
            m.tira("Friso", OURO, s * 16.9 - 0.7, s * 16.9 + 0.7, [(0.3, 3.4), (0.3, 12.9)])
    # o fundo: o nicho redondo com o Rei
    r, spring, funda, n = 5.3, 7.3, 3.8, 12
    with m.lado("Fundo"):
        boca = arco(0, r, 0, spring, n)
        topo = [p for p in boca[1:-1]]
        m.cru("Casca", CREME, [[(s * (X1 + SOBRA), 0, 0), (s * r, 0, 0), (s * r, spring, 0), (s * r, H, 0), (s * (X1 + SOBRA), H, 0)] for s in (-1, 1)]
              + [[(*p, 0), (*q, 0), (q[0], H, 0), (p[0], H, 0)] for p, q in zip(topo, topo[1:])], (0, 0, 1))
        for k in range(n):
            a0, a1 = math.pi * k / n, math.pi * (k + 1) / n

            def g(a, y, f):
                return (-r * f * math.cos(a), y, -funda * f * math.sin(a))
            fatia = [[g(a0, 0, 1), g(a1, 0, 1), g(a1, spring, 1), g(a0, spring, 1)]]
            for q in range(4):
                e0, e1 = math.pi / 2 * q / 4, math.pi / 2 * (q + 1) / 4
                fatia.append([p for i, p in enumerate([g(a0, spring + r * math.sin(e0), math.cos(e0)), g(a1, spring + r * math.sin(e0), math.cos(e0)), g(a1, spring + r * math.sin(e1), math.cos(e1)),
                                                       g(a0, spring + r * math.sin(e1), math.cos(e1))]) if q < 3 or i != 3])
            m.cru("Casca", VINHO if k % 2 else BRONZE, fatia, lambda p: (-p.x, 0.3 * (spring - p.y), 1.5))
        m.cru("Casca", MEL, [[(-r * math.cos(math.pi * k / n), 0, -funda * math.sin(math.pi * k / n)) for k in range(n + 1)]], (0, 1, 0))
        moldura_de_arco(m, OURO, 0, r - 0.06, 0, spring, 0.6, 0.5, 12)
        barrado((X0, -r - 0.6), (r + 0.6, X1), todo=(X0 - SOBRA, X1 + SOBRA))
        rei(m, OURO, BRONZE, INK, CREME)
        for s in (-1, 1):
            pilha_de_moedas(m, OURO, s * 7.3, 0.9, 12.0, 1.0, 40 + s)
            pe_e_cabeca(s * 7.3)
            moeda(m, OURO, CREME, s * 12.7, 7.8, 2.5)
    # o teto: a cúpula azul com as nervuras, e o lustre
    with m.lado("Teto"):
        R, N = 8.4, 20
        m.vaza("Casca", CREME, X0 - SOBRA, X1 + SOBRA, -13 - SOBRA, 15 + SOBRA, 0, 0, R, N)
        perfil = [(R, 0.0), (R, -1.0), (7.2, -2.9), (4.4, -4.4), (0.9, -4.95)]
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            line = [[(q * math.cos(2 * math.pi * k / N), q * math.sin(2 * math.pi * k / N), z) for k in range(N + 1)] for q, z in ((r0, z0), (r1, z1))]
            m.fita("Casca", MEL if z0 == 0 else AZUL, line[0], line[1], lambda p: (-p.x, -p.y, 4.0))
        m.friso("Friso", OURO, oval(0, 0, R + 0.35, n=N), [(-0.45, 0), (-0.3, 0.36), (0.25, 0.36), (0.4, 0)], fecha=True)
        for k in range(8):
            a = 2 * math.pi * k / 8
            ribs = [Vector((q * math.cos(a) * 0.985, q * math.sin(a) * 0.985, z + 0.08)) for q, z in perfil[1:]]
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.17
            m.fita("Casca", OURO, [p - side for p in ribs], [p + side for p in ribs], lambda p: (-p.x, -p.y, 4.0))
            for q, z, t in ((6.3, -3.18, 0.5), (4.0, -4.3, 0.5))[k % 2:k % 2 + 1]:  # as estrelas entre as nervuras
                b = a + 2 * math.pi / 8 * t + (0.16 if q < 5 else -0.12)
                o, u, v = Vector((q * math.cos(b), q * math.sin(b), z)), Vector((-math.sin(b), math.cos(b), 0)), Vector((math.cos(b) * 0.72, math.sin(b) * 0.72, 0.66))
                m.cru("Casca", OURO, [[tuple(o + w * (math.sin(math.pi * i / 4) * u + math.cos(math.pi * i / 4) * v)) for i, w in enumerate((0.42, 0.13) * 4)]], (-math.cos(b), -math.sin(b), 1), weld=0)
        m.botao("Casca", OURO, 0, 0, [(1.3, 0), (1.2, 0.3), (0, 0.5)], 10, z=-4.95)
    lustre, y = "Balanca_TetoLustre", 13.0
    m.tube(lustre, OURO, [(0, y + 0.8, MEIO), (0, 18.6, MEIO)], 0.09, segments=5, cap_rings=1)
    m.torno(lustre, OURO, (0, y - 1.25, MEIO), [(0, 0), (0.3, 0.3), (0.2, 0.55), (0.7, 1.3), (0.12, 2.6)], 8)
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        co, se = math.cos(a), math.sin(a)
        m.tube(lustre, OURO, [(0.4 * co, y - 0.1, MEIO + 0.4 * se), (1.5 * co, y - 0.8, MEIO + 1.5 * se), (2.5 * co, y - 0.65, MEIO + 2.5 * se), (2.8 * co, y, MEIO + 2.8 * se)], 0.11, segments=4, cap_rings=1)
        m.torno(lustre, OURO, (2.8 * co, y - 0.14, MEIO + 2.8 * se), [(0, 0), (0.38, 0.18), (0, 0.24)], 6)
        m.torno(lustre, LUZ, (2.8 * co, y + 0.02, MEIO + 2.8 * se), [(0, 0), (0.26, 0.38), (0, 0.94)], 6, **NEON)
    return m.fecha()


# ---------------------------------------------------------------------------
# 6 esmeralda: a estufa
# ---------------------------------------------------------------------------

def cristal(m, color, x, y, z, r, h, tomba=(0, 0), giro=0.0, seg=6):
    """O cristal em pé, de ponta fora do meio; tomba = (para dentro da sala, para o lado) em graus."""
    ponta = h * 0.72
    m.add("Cristal", color, shape_rings, P((x, y, z), (tomba[0], giro, tomba[1])), raw=True, rings=[circle(r * 0.8, 0, seg), circle(r, ponta, seg), [(r * 0.14, h, r * 0.08)]])


def folhona(m, color, base, topo, w, cai=1.0, n=4, label="Folha"):
    """A folha comprida, que sobe do canteiro e dobra na ponta: base e topo = (x, y, z); cai = quanto a ponta desce."""
    (x0, y0, z0), (x1, y1, z1) = base, topo
    pts, largo = [], []
    for k in range(n + 1):
        t = k / n
        pts.append((x0 + (x1 - x0) * t ** 1.3, y0 + (y1 - y0) * math.sin(t * math.pi / 2) - cai * t ** 4, z0 + (z1 - z0) * t ** 1.5))
        largo.append(w * math.sin(math.pi * t ** 0.85) if 0 < k < n else (w * 0.12 if k == 0 else 0.0))
    m.add(label, color, shape_folha, None, raw=True, linha=pts, largo=largo)


def moita(m, color, x, y, z, alto, seed, n=5, w=0.55, abre=2.2):
    """Um pé de planta: as folhas abrem em leque."""
    rng = random.Random(seed)
    for k in range(n):
        t = (k + 0.5) / n * 2 - 1
        folhona(m, color, (x + 0.12 * t, y, z), (x + abre * t + rng.uniform(-0.2, 0.2), y + alto * (1 - 0.38 * abs(t)) * rng.uniform(0.9, 1.08), min(FUNDURA - 0.45, z + rng.uniform(0.7, 1.3))), w * rng.uniform(0.85, 1.15), 0.12 * alto + 0.5 * abs(t))


def esmeralda():
    corpo, claro, escuro = tinta(6)
    GEMA, FOLHA, GRAMA, MATO = mix(corpo, claro, 0.28), (104, 178, 96), (124, 158, 98), (38, 92, 80)
    CREME, TABUA, NOITE, ROSA, LUZ = (230, 226, 204), (176, 134, 98), (34, 66, 92), (232, 110, 134), (255, 230, 158)
    PAREDE, RELVA = (150, 196, 168), (150, 182, 110)
    m = Sala(6, sharp=50)
    with m.lado("Piso"):
        m.chapa("Chao", GRAMA, [(X0 - SOBRA, -15 - SOBRA), (X1 + SOBRA, -15 - SOBRA), (X1 + SOBRA, 13 + SOBRA), (X0 - SOBRA, 13 + SOBRA)])
        for x, y, rx, ry, q in ((-10.5, -8, 4.2, 3.0, 1), (11, -9.5, 3.6, 2.6, 2), (-12, 4, 3.0, 4.2, 3), (11.6, 3.5, 3.4, 4.6, 4), (0, 10.2, 5.2, 1.8, 5)):  # o gramado mais claro
            m.chapa("Chao", RELVA, curva(seixo(x, y, rx, ry, q, 9) + seixo(x, y, rx, ry, q, 9)[:1], 2)[:-1], 0.03)
        # a passarela de tábuas até a roda de pedra com as esmeraldas
        for k in range(11):
            w = 2.35 + 0.12 * (-1) ** k
            m.chapa("Chao", TABUA, redondo(-w, w, -14.95 + 0.92 * k, -14.17 + 0.92 * k, 0.16, 1), 0.08)
        roda(m, CREME, 3.0, 6.2, 0.1)
        roda(m, GRAMA, 3.0, 3.9, 0.13)
        for k in range(10):
            a = math.radians(36 * k)
            co, se = math.cos(a), math.sin(a)
            for w, h, z, color in ((1.9, 1.25, 0.13, MATO), (1.6, 0.95, 0.15, GEMA), (0.95, 0.42, 0.17, CREME)):
                m.chapa("Chao", color, [(5.05 * co - v * co - u * se, 5.05 * se - v * se + u * co) for u, v in step_cut(w, h, 0.3 * h)], z)
    m.pedestal(CREME, [(3.3, 0), (3.36, 0.3), (2.7, 0.6), (2.6, 0.9), (3.2, 1.14), (3.36, 1.4), (3.1, 1.46)], PAREDE, 3.02, 16, 0.06)

    def cara(tag, a, b, vaos):
        """A parede da estufa: a mureta-canteiro, os janelões de arco com o mato lá fora e o musgo em cima da mureta."""
        for x, r in vaos:
            v = arco(x, r, 2.2, 11.9 - r, 8)[::-1]
            m.chapa("Casca", NOITE, v, 0.02)
            m.friso("Caixilho", CREME, v[::-1], [(-0.28, 0), (0, 0.36), (0.28, 0)])
            for dx in ((-r / 3, r / 3) if r > 2.6 else (0,)):
                m.tira("Caixilho", CREME, x + dx - 0.11, x + dx + 0.11, [(0.0, 2.2), (0.2, 2.2), (0.2, 11.8 - 0.4 * abs(dx))])
            rng = random.Random(int(x * 10) + ord(tag[0]))  # o mato, do lado de fora
            for k in range(5):
                q, d = x + r * (-0.66 + 0.33 * k) + rng.uniform(-0.15, 0.15), rng.choice((-1, 1))
                h = rng.uniform(4.6, 7.4)
                m.chapa("Casca", MATO, [(q - 0.12, 2.2), (q + 0.12, 2.2), (q + 0.5 + 0.3 * d, h * 0.72), (q + 0.75 * d, h), (q - 0.45 + 0.3 * d, h * 0.7)], 0.05)
    parede_lisa(m, PAREDE, y1=12.5)
    frente_lisa(m, PAREDE, CREME, y1=12.5)

    def canteiro(a, b):
        m.tira("Mureta", CREME, a, b, [(1.0, 0), (1.0, 0.3), (0.86, 0.42), (0.86, 1.2), (1.06, 1.34), (1.06, 1.64), (0.8, 1.72)])
        m.tira("Musgo", FOLHA, a, b, [(0.84, 1.66), (0.5, 1.86), (0.0, 1.8)])
    for tag, s in m.lados():
        cara(tag, MEIO, 13, ((-11.0, 3.2), (-3.7, 3.2), (3.6, 3.2), (10.0, 2.4)))
        canteiro(MEIO, 13)
        for k, (x, alto) in enumerate(((-13.2, 6.4), (-7.3, 5.2), (0.0, 6.2), (6.8, 5.4))):
            moita(m, FOLHA, x, 1.7, 0.45, alto, 10 * k + s, 4, 0.74, 2.3)
        for x, h, r, t in ((-10.4, 2.9, 0.5, 8), (-9.7, 1.9, 0.4, -14), (-3.9, 3.7, 0.58, -6), (-3.1, 2.3, 0.44, -18), (-4.7, 1.8, 0.4, 16), (3.4, 2.5, 0.46, 12), (4.2, 1.7, 0.36, -10), (10.6, 4.6, 0.7, 6), (11.6, 3.2, 0.56, -10), (9.6, 2.6, 0.5, 16), (12.2, 5.6, 0.62, -3)):
            cristal(m, GEMA, x, 1.6, 0.6, r, h, (9, t), 20 * x)
        for x in (-7.4, 7.0):  # o lampião de vaga-lume
            m.sweep("Gancho", CREME, [(x, 10.3, 0.0), (x, 10.95, 0.6), (x, 10.6, 1.2), (x, 9.6, 1.25)], 0.09, segments=4, caps=False)
            m.torno("Lampiao", CREME, (x, 9.3, 1.25), [(0.56, 0), (0.16, 0.4)], 8, bottom=True)
            m.torno("Luz_" + tag, LUZ, (x, 8.2, 1.25), [(0, 0), (0.44, 0.14), (0.58, 0.6), (0.44, 1.12)], 8, **NEON)
    with m.lado("Frente"):
        cara("Frente", X0, X1, ((-13.6, 3.2), (-7.0, 2.4), (7.0, 2.4), (13.6, 3.2)))
        for a, b in ((X0, -VAO - 1.0), (VAO + 1.0, X1)):
            canteiro(a, b)
        for s in (-1, 1):
            moita(m, FOLHA, s * 15.4, 1.7, 0.45, 6.2, 70 + s, 4, 0.72, 2.0)
            moita(m, FOLHA, s * 6.2, 1.7, 0.45, 4.6, 75 + s, 3, 0.66, 1.5)
            for x, h, r, t in ((10.2, 3.6, 0.56, -6), (11.1, 2.4, 0.44, -16), (9.4, 2.0, 0.42, 14)):
                cristal(m, GEMA, s * x, 1.6, 0.6, r, h, (9, s * t), 30 * x)
            m.sweep("Cipo", FOLHA, curva([(s * 4.2, 1.7, 0.5), (s * 3.75, 4.6, 0.5), (s * 4.0, 8.4, 0.45), (s * 3.0, 11.2, 0.5), (s * 0.1, 11.7, 0.5)], 2), 0.18, segments=4, caps=False)
            for y, d in ((3.2, 1), (5.6, 1), (7.6, 1), (9.8, 1)):
                folhona(m, FOLHA, (s * 3.9, y, 0.5), (s * (3.9 + 1.1 * d), y + 0.5, 1.0), 0.36, 0.7, 3)
    # o fundo: a flor carnívora de máscara, entre os cristais grandes
    with m.lado("Fundo"):
        cara("Fundo", X0, X1, ((-13.6, 3.2), (-6.4, 3.0), (6.4, 3.0), (13.6, 3.2)))
        canteiro(X0, X1)
        x, y, R = 0.0, 8.3, 2.55
        m.tube("Caule", FOLHA, curva([(0.5, 1.4, 0.6), (-0.7, 3.0, 0.8), (0.5, 4.6, 0.7), (0, 6.2, 0.6)], 2), 0.48, segments=7, cap_rings=1)
        for k in range(11):
            a = math.radians(360 * k / 11 + 90)
            co, se = math.cos(a), math.sin(a)
            m.add("Petala", ROSA, shape_folha, None, raw=True, linha=[(x + q * co, y + q * se, z) for q, z in ((1.7, 0.5), (3.0, 0.75), (4.1, 0.8), (4.75, 0.45))], largo=[0.5, 0.98, 0.72, 0.0], funda=0.2)
        m.botao("Cabeca", FOLHA, x, y, [(R, 0.3), (R * 1.0, 0.95), (R * 0.88, 1.5), (R * 0.56, 1.95), (0, 2.1)], 16, sx=1.12)
        boca = curva([(-1.95, -0.35), (-1.0, -0.72), (0, -0.86), (1.0, -0.72), (1.95, -0.35), (1.55, -1.35), (0.8, -1.86), (0, -2.0), (-0.8, -1.86), (-1.55, -1.35), (-1.95, -0.35)], 2)[:-1]

        def rosto(a, b, q=0.06):
            d = min(1.0, math.hypot(a / 1.12, b) / R)
            tabela = [(0.0, 2.1), (0.56, 1.95), (0.88, 1.5), (1.0, 0.95)]
            return next((z0 + (z1 - z0) * (d - d0) / (d1 - d0) for (d0, z0), (d1, z1) in zip(tabela, tabela[1:]) if d <= d1), 0.95) + q
        dentro = [(a * 0.5, -1.3 + (b + 1.3) * 0.5) for a, b in boca]
        em = lambda pts: [(x + a, y + b, rosto(a, b, 0.12)) for a, b in pts]  # noqa: E731
        m.fita("Boca", ROSA, em(boca + boca[:1]), em(dentro + dentro[:1]), (0, 0, 1))
        m.cru("Boca", ROSA, [em((p, q, (0, -1.3))) for p, q in zip(dentro, dentro[1:] + dentro[:1])], (0, 0, 1))
        for k in range(5):  # os dentes, em cima e embaixo
            a = -1.28 + 0.64 * k
            b = -0.86 + 0.13 * a * a
            m.cru("Dente", CREME, [[(x + a - 0.27, y + b + 0.04, rosto(a - 0.27, b, 0.2)), (x + a + 0.27, y + b + 0.04, rosto(a + 0.27, b, 0.2)), (x + a, y + b - 0.52, rosto(a, b - 0.52, 0.22))]], (0, 0, 1))
        for k in range(4):
            a = -0.93 + 0.62 * k
            b = -1.96 + 0.3 * a * a
            m.cru("Dente", CREME, [[(x + a - 0.25, y + b, rosto(a - 0.25, b, 0.2)), (x + a + 0.25, y + b, rosto(a + 0.25, b, 0.2)), (x + a, y + b + 0.46, rosto(a, b + 0.46, 0.22))]], (0, 0, 1))
        faixa = [(-2.55, 1.02, 0.2), (-1.75, 1.42, -0.04), (-0.9, 1.46, -0.1), (0, 1.0, 0.34), (0.9, 1.46, -0.1), (1.75, 1.42, -0.04), (2.55, 1.02, 0.2)]
        fino = []
        for (a, b, d), (q, w, e) in zip(faixa, faixa[1:]):
            fino += [(a, b, d), ((a + q) / 2, (b + w) / 2 + 0.02, (d + e) / 2)]
        fino.append(faixa[-1])
        for t0, t1 in ((0, 0.5), (0.5, 1)):
            m.fita("Casca", INK, *[[(x + a, y + d + (b - d) * t, rosto(a, d + (b - d) * t, 0.1)) for a, b, d in fino] for t in (t0, t1)], (0, 0, 1))
        for s in (-1, 1):
            with m.em((x + s * 1.05, y + 0.68, rosto(1.05, 0.68, 0.16)), (-14, s * 20, 0)):
                m.botao("Casca", CREME, 0, 0, [(0.52, 0), (0, 0.2)], 9, sy=1.12)
                m.botao("Casca", INK, -s * 0.06, -0.12, [(0.26, 0.12), (0, 0.24)], 7, sy=1.12)
            folhona(m, FOLHA, (s * 0.3, 3.4, 0.7), (s * 4.3, 5.6, 1.7), 0.78, 1.0, 5)
            folhona(m, FOLHA, (s * 0.3, 1.8, 0.7), (s * 3.6, 3.4, 1.7), 0.7, 1.2, 4)
            moita(m, FOLHA, s * 15.6, 1.7, 0.45, 6.6, 90 + s, 4, 0.76, 2.0)
            for a, h, r, t, inc in ((10.2, 7.6, 1.0, -3, 5), (11.7, 5.4, 0.8, -13, 8), (8.9, 5.0, 0.76, 13, 8), (12.8, 3.4, 0.6, -24, 10), (7.8, 3.0, 0.56, 24, 10), (10.6, 3.4, 0.62, -6, 17)):
                cristal(m, GEMA, s * a, 1.5, 0.75, r, h, (inc, s * t), 17 * a)
    # o telhado de vidro em duas águas, com a noite lá fora
    beiral, cumeeira = 12.5, 18.6
    alto = [(X0 - SOBRA, beiral), (0, cumeeira), (X1 + SOBRA, beiral)]
    m.tag = "Teto"
    for s, (p, q) in ((-1, alto[:2]), (1, alto[1:])):
        m.cru("Casca", NOITE, [[(p[0], p[1], Z0 - SOBRA), (q[0], q[1], Z0 - SOBRA), (q[0], q[1], SOBRA), (p[0], p[1], SOBRA)]], (-s, -1, 0))
        fora = math.degrees(math.atan2(cumeeira - beiral, X1 + SOBRA))
        with m.em((s * (X1 + SOBRA) / 2, (beiral + cumeeira) / 2, (Z0) / 2), (0, 0, -s * fora)), m.em(rot=(90, 0, 0)):
            meia = math.hypot(X1 + SOBRA, cumeeira - beiral) / 2
            for y in (-14.2, -7.1, 0, 7.1, 14.2):  # os caibros
                m.friso("Caibro", CREME, [(-meia, y), (meia, y)], [(-0.24, 0), (-0.2, 0.42), (0.2, 0.42), (0.24, 0)])
            for x in (-meia / 3, meia / 3):
                m.friso("Caibro", CREME, [(x, -14.4), (x, 14.4)], [(-0.16, 0), (-0.12, 0.28), (0.12, 0.28), (0.16, 0)])
            ceu_de_estrelas(m, CREME, -meia + 1, meia - 1, -13, 13, 0.05, 16, 30 + s)
    for z, way in ((Z0, 1), (0.0, -1)):  # as duas empenas
        m.cru("Casca", NOITE, [[(alto[0][0], beiral - 0.1, z), (alto[2][0], beiral - 0.1, z), (0, cumeeira, z)]], (0, 0, way))
        with m.em((0, 0, z), (0, 0 if way > 0 else 180, 0)):
            for a, b in (((X0, beiral + 0.1), (0, cumeeira - 0.1)), ((0, cumeeira - 0.1), (X1, beiral + 0.1)), ((X0, beiral), (X1, beiral))):
                m.friso("Caibro", CREME, [a, b], [(-0.3, 0), (-0.26, 0.4), (0.26, 0.4), (0.3, 0)])
            for x in (-6.2, 0, 6.2):
                m.friso("Caibro", CREME, [(x, beiral), (x, cumeeira - abs(x) * (cumeeira - beiral) / X1)], [(-0.16, 0), (-0.12, 0.28), (0.12, 0.28), (0.16, 0)])
            if way > 0:
                m.chapa("Casca", LUZ, oval(-3.1, 15.1, 1.15, n=16), 0.06)
                m.chapa("Casca", NOITE, oval(-2.6, 15.4, 0.98, n=16), 0.09)
                ceu_de_estrelas(m, CREME, -10, 12, 13, 17.5, 0.05, 12, 77, lambda a, b: b > cumeeira - 0.6 - abs(a) * 0.34 or math.hypot(a + 3.1, b - 15.1) < 1.6)
    m.tag = "Casca"
    m.tube("Balanca_TetoCipo", FOLHA, [(-9.0, 15.4, MEIO), (-9.0, 11.9, MEIO)], 0.1, segments=4, cap_rings=1)
    m.tube("Balanca_TetoCipo", FOLHA, [(9.0, 15.4, MEIO), (9.0, 11.9, MEIO)], 0.1, segments=4, cap_rings=1)
    for x in (-9.0, 9.0):
        for k in range(4):
            d = (-1) ** k
            for q in (d, -d):
                folhona(m, FOLHA, (x, 14.9 - 0.85 * k, MEIO), (x + q * 1.0, 15.1 - 0.85 * k, MEIO + 0.3), 0.36, 0.6, 2, "Balanca_TetoCipo")
    return m.fecha()


# ---------------------------------------------------------------------------
# 7 rubi: o teatro
# ---------------------------------------------------------------------------

def cortina(m, color, dentro, fora, y0, y1, amarra, dobras=5, label="Cortina", z=0.5, alto=0.34, presa=0.5):
    """Meia cortina de veludo, presa por um laço: dentro(t) = até onde ela chega no meio da boca, com t do pé (0) ao alto (1); fora = o x da beirada."""
    n = dobras * 2
    rows = []
    for t in (0.0, 0.16, amarra, amarra + 0.12, 0.72, 1.0):
        x1 = dentro(t)
        k = 1.0 if abs(t - amarra) > 0.02 else presa
        rows.append([(fora + (x1 - fora) * i / n, y0 + (y1 - y0) * t, z + alto * k * (1 if i % 2 else -1)) for i in range(n + 1)])
    for a, b in zip(rows, rows[1:]):
        m.fita(label, color, a, b, (0, 0, 1))


def cabeca(m, pele, preto, claro, x, y, z, k, olhar, enfeite=None, cor=None, giro=0.0):
    """Uma pessoa da plateia: a cabeça e os ombros, de máscara, com o olho no tesouro."""
    with m.em((x, y, z), (0, giro, 0), k):
        m.meia("Gente", pele, 0, -1.7, -0.1, [(1.15, 0), (1.0, 0.55), (0.38, 0.95)], 5, sz=0.6)
        m.botao("Gente", pele, 0, 0, [(0.84, -0.05), (0.7, 0.46), (0, 0.76)], 8, sy=1.1)
        m.fita("Casca", preto, [(-0.8, -0.12, 0.3), (-0.42, -0.2, 0.74), (0, -0.04, 0.86), (0.42, -0.2, 0.74), (0.8, -0.12, 0.3)], [(-0.8, 0.3, 0.3), (-0.42, 0.4, 0.72), (0, 0.24, 0.86), (0.42, 0.4, 0.72), (0.8, 0.3, 0.3)], (0, 0, 1))
        m.olhos(0, 0.1, 0.8, 0.34, 0.2, olhar=olhar, cor=claro, preto=preto, n=7)
        if enfeite in ("coque", "trancas", "topete"):  # o cabelo, e o que ele tem de especial
            m.botao("Enfeite", cor, 0, 0.5, [(0.84, -0.12), (0.62, 0.3), (0, 0.5)], 8, sy=0.62)
        if enfeite == "coque":
            m.sphere("Enfeite", cor, 0.4, (0, 1.14, 0), segments=7, rings=4)
        elif enfeite == "trancas":
            for d in (-1, 1):
                m.sphere("Enfeite", cor, 0.3, (d * 0.98, -0.1, 0), segments=6, rings=4, scale=(0.8, 1.5, 0.8))
        elif enfeite == "topete":
            m.torno("Enfeite", cor, (0.1, 0.72, 0.1), [(0.5, 0), (0.34, 0.42), (0, 0.6)], 6, (0, 0, -24))
        elif enfeite == "cartola":
            m.torno("Enfeite", cor, (0, 0.62, 0), [(0.5, -0.02), (0.95, 0), (0.56, 0.14), (0.62, 1.0), (0, 1.0)], 8)
        elif enfeite == "coroa":
            m.torno("Enfeite", cor, (0, 0.6, 0), [(0.6, 0), (0.66, 0.24), (0.82, 0.62), (0, 0.3)], 8)


def rubi():
    corpo, claro, escuro = tinta(7)
    RUBI, FUNDO, ROSA = mix(corpo, (222, 62, 88), 0.5), mix(escuro, (112, 32, 52), 0.5), mix(claro, (248, 176, 176), 0.5)
    OURO, CREME, TACO, TACO2, LUZ = (248, 204, 122), (240, 222, 202), (190, 128, 100), (166, 102, 82), (255, 218, 150)
    PAREDE = (164, 52, 70)
    m = Sala(7, sharp=46)

    def coracao(k, x=0.0, y=0.0, n=2):
        """O contorno macio do coração, com k de meia largura."""
        meio = curva([(0, -1.0), (0.52, -0.5), (0.94, 0.02), (0.98, 0.48), (0.66, 0.78), (0.26, 0.7), (0, 0.42)], n)
        return anti([(x + k * a, y + k * b) for a, b in meio] + [(x - k * a, y + k * b) for a, b in reversed(meio[1:-1])])
    with m.lado("Piso"):
        # o taco abre em raios, do pedestal para as paredes
        for q in range(2):
            polys = []
            for k in range(q, 28, 2):
                a0, a1 = 2 * math.pi * (k - 0.5) / 28, 2 * math.pi * (k + 0.5) / 28
                poly = recorta([(0, 0), (40 * math.cos(a0), 40 * math.sin(a0)), (40 * math.cos(a1), 40 * math.sin(a1))], X0 - SOBRA, X1 + SOBRA, -15 - SOBRA, 13 + SOBRA)
                polys.append([(x, y, 0) for x, y in poly])
            m.cru("Casca", (TACO, TACO2)[q], polys, (0, 0, 1))
        for w, color, z in ((2.35, OURO, 0.05), (2.0, RUBI, 0.08)):
            m.chapa("Tapete", color, [(-w, -15), (w, -15), (w, -4.5), (-w, -4.5)], z)
        for k, color, z in ((8.6, OURO, 0.06), (8.1, CREME, 0.1), (6.9, ROSA, 0.13), (6.5, CREME, 0.16)):
            m.chapa("Tapete", color, coracao(k, 0, 0.6 * k / 8.6), z)
    m.pedestal(CREME, [(3.36, 0), (3.36, 0.62), (2.9, 0.76), (2.9, 1.0), (3.3, 1.18), (3.3, 1.46), (3.0, 1.46)], CREME, 3.02, 16, 0.06)
    for k in range(10):
        a = 2 * math.pi * (k + 0.5) / 10
        with m.em((0, 0.34, MEIO), (0, math.degrees(a), 0)):
            m.botao("Luz_Pedestal", LUZ, 0, 0, [(0.17, 0), (0, 0.16)], 7, z=3.33, **NEON)
    parede_lisa(m, PAREDE, lados=("Esq", "Dir"))
    frente_lisa(m, PAREDE, OURO)

    def capitone(*partes, todo):
        """O barrado de veludo em gomos, com o corrimão, e a cimalha dourada."""
        for a, b in partes:
            m.chapa("Casca", FUNDO, [(a, 0), (b, 0), (b, 3.7), (a, 3.7)], 0.05)
            n = max(1, round((b - a) / 2.6))
            w = (b - a) / n
            polys = []
            for i in range(2 * n + 1):
                for j in range(3):
                    if (i + j) % 2 == 0:
                        x, y = a + w * i / 2, 0.5 + 1.6 * j
                        polys.append([(p, q, 0.09) for p, q in recorta([(x - w / 2 + 0.08, y), (x, y - 1.52), (x + w / 2 - 0.08, y), (x, y + 1.52)], a, b, 0.5, 3.7)])
            m.cru("Casca", RUBI, polys, (0, 0, 1), weld=0)
            m.tira("Friso", OURO, a, b, [(0.1, 0.0), (0.26, 0.1), (0.26, 0.42), (0.06, 0.55)])
            m.tira("Friso", OURO, a, b, [(0.05, 3.56), (0.34, 3.66), (0.34, 3.92), (0.0, 4.02)])
        m.tira("Friso", OURO, *todo, [(0.0, 12.7), (0.3, 12.85), (0.42, 13.25), (0.95, 13.5), (0.95, 13.8), (1.05, H)])
    plateia = {"Esq": (("coque", "cartola"), ("topete", "coroa"), ("cartola", "trancas")), "Dir": (("cartola", "trancas"), ("coque", "topete"), ("trancas", "coroa"))}
    for tag, s in m.lados():
        capitone((MEIO, 13), todo=(MEIO - SOBRA, 13 + SOBRA))
        for x, gente in zip((-9.3, -0.2, 8.6), plateia[tag]):
            r, base, spring = 3.05, 6.4, 8.6
            m.chapa("Casca", FUNDO, arco(x, r, base, spring, 8)[::-1], 0.04)
            m.friso("Friso", OURO, arco(x, r + 0.2, base, spring, 8), [(-0.24, 0), (-0.18, 0.36), (0.18, 0.36), (0.24, 0)])
            for d in (-1, 1):  # o pano recolhido dos dois lados
                m.chapa("Casca", RUBI, anti([(x + d * a, b) for a, b in ((3.0, 6.4), (3.0, 8.6), (2.72, 9.95), (1.9, 11.0), (0.2, 11.6), (1.3, 10.6), (2.1, 9.2), (2.35, 7.8), (2.5, 7.4), (2.2, 6.4))]), 0.07)
            # a sacada barriguda, com o coração na frente
            m.meia("Sacada", CREME, x, 0, 0, [(0.3, 4.3), (0.78, 4.8), (1.0, 5.8), (1.0, 6.55)], 7, sx=3.45, sz=1.75)
            m.meia("Friso", OURO, x, 0, 0, [(1.0, 6.5), (1.07, 6.58), (1.07, 6.92), (0.93, 6.95)], 7, sx=3.45, sz=1.75)
            with m.em((x, 5.72, 1.72), (-8, 0, 0)):
                m.relevo("Friso", OURO, coracao(0.8, n=1), 0.16, 0.16)
            for d, quem in zip((-1, 1), gente):
                cabeca(m, CREME, INK, CREME, x + d * 1.35, 8.3 + 0.15 * d, 0.6, 0.95, (-0.3 if x > 2 else 0.3 if x < -2 else 0.0, -0.3), quem, OURO, -14 if x > 2 else 14 if x < -2 else 0)
        for x in (-4.75, 4.2):  # o aplique de vela dupla
            m.botao("Aplique", OURO, x, 8.0, [(0.62, 0), (0.5, 0.22), (0, 0.3)], 8, sy=1.5)
            for d in (-1, 1):
                m.sweep("Aplique", OURO, [(x, 7.7, 0.2), (x + d * 0.62, 7.4, 0.75), (x + d * 0.8, 8.2, 0.8)], 0.1, segments=3, caps=False)
                m.torno("Luz_" + tag, LUZ, (x + d * 0.8, 8.12, 0.8), [(0, 0), (0.26, 0.36), (0, 0.94)], 6, **NEON)
    with m.lado("Frente"):
        capitone((X0, -VAO - 1.4), (VAO + 1.4, X1), todo=(X0 - SOBRA, X1 + SOBRA))
        for s in (-1, 1):
            cortina(m, RUBI, lambda t, s=s: s * (3.25 if t > 0.5 else 3.2), s * 5.4, 0.1, 12.3, 0.4, 3, z=0.5, alto=0.24)
            # as máscaras do teatro: a que ri e a que chora, e as duas são ladras
            with m.em((s * 11.2, 8.0, 0)):
                m.relevo("Mascara", CREME, curva([(-1.9, 1.5), (-1.0, 1.78), (0, 1.66), (1.0, 1.78), (1.9, 1.5), (2.0, 0.2), (1.3, -1.5), (0, -2.3), (-1.3, -1.5), (-2.0, 0.2), (-1.9, 1.5)], 2)[:-1], 0.5, 0.5)
                m.chapa("Casca", INK, [(-1.75, 1.0), (-0.8, 1.2), (0, 0.85), (0.8, 1.2), (1.75, 1.0), (1.6, 0.1), (0.7, -0.12), (0, 0.3), (-0.7, -0.12), (-1.6, 0.1)], 0.52)
                m.olhos(0, 0.55, 0.53, 0.82, 0.38, olhar=(-0.2 * s, -0.25), cor=CREME)
                m.chapa("Casca", RUBI, risco(curva([(-0.85, -0.95 + 0.22 * s), (0, -1.12 - 0.22 * s), (0.85, -0.95 + 0.22 * s)], 3), [0.08, 0.13, 0.16, 0.18, 0.16, 0.13, 0.08]), 0.53)
                m.friso("Fita", OURO, curva([(-2.0, 0.6), (-2.9, 0.2), (-2.5, -0.8), (-3.1, -1.6)], 2), [(-0.16, 0.05), (0, 0.2), (0.16, 0.05)])
                m.friso("Fita", OURO, curva([(2.0, 0.6), (2.9, 0.2), (2.5, -0.8), (3.1, -1.6)], 2), [(-0.16, 0.05), (0, 0.2), (0.16, 0.05)])
        m.friso("Friso", OURO, [(-5.6, 12.0), (5.6, 12.0)], [(-0.3, 0), (-0.24, 0.95), (0.24, 0.95), (0.3, 0)])
        for k in range(9):
            m.botao("Frente_Luz", LUZ, -4.8 + 1.2 * k, 12.0, [(0.19, 0.95), (0, 1.14)], 7, **NEON)
    # o fundo: o palco com a boca de coração
    palco, lobo, alt, fundo = 2.5, 3.9, 8.5, -4.6
    boca = [(-7.0, palco)] + [(-3.1 + lobo * math.cos(math.radians(a)), alt + lobo * math.sin(math.radians(a))) for a in (180, 158, 136, 114, 92, 70, 48.5)] + [(0, alt + math.sqrt(lobo ** 2 - 3.1 ** 2))]
    boca += [(-a, b) for a, b in reversed(boca[:-1])]
    with m.lado("Fundo"):
        topo = boca[1:-1]
        m.cru("Casca", PAREDE, [[(*p, 0), (*q, 0), (q[0], H, 0), (p[0], H, 0)] for p, q in zip(topo, topo[1:])] + [[(s * (X1 + SOBRA), 0, 0), (s * 7, 0, 0), (s * 7, palco, 0), (s * 7, alt, 0), (s * 7, H, 0), (s * (X1 + SOBRA), H, 0)] for s in (-1, 1)], (0, 0, 1))
        # lá dentro: o sol nascente do cenário, o chão do palco e as coxias
        for q in range(2):
            m.cru("Casca", (ROSA, CREME)[q], [[(x, y, fundo) for x, y in recorta([(0, 6.4)] + [(20 * math.cos(math.radians(a)), 6.4 + 20 * math.sin(math.radians(a))) for a in (18 * k - 9, 18 * k + 9)], -8.4, 8.4, palco, 13.6)] for k in range(q, 20, 2)], (0, 0, 1))
        m.cru("Casca", TACO, [[(-8.4, palco, 1.0), (8.4, palco, 1.0), (8.4, palco, fundo), (-8.4, palco, fundo)]], (0, 1, 0))
        m.cru("Casca", FUNDO, [[(s * 8.4, palco, fundo), (s * 8.4, 13.6, fundo), (s * 8.4, 13.6, 0), (s * 8.4, palco, 0)] for s in (-1, 1)], lambda p: (-p.x, 0, 0))
        m.cru("Casca", FUNDO, [[(-8.4, 13.6, fundo), (8.4, 13.6, fundo), (8.4, 13.6, 0), (-8.4, 13.6, 0)]], (0, -1, 0))
        m.friso("Boca", OURO, [(a * 1.0, b) for a, b in boca], [(-0.34, -0.1), (-0.3, 0.6), (0.1, 0.78), (0.46, 0.5), (0.5, 0)][::1])
        # a frente do palco, com a ribalta
        m.tira("Ribalta", OURO, -8.4, 8.4, [(1.0, palco - 0.5), (1.24, palco - 0.4), (1.24, palco + 0.12), (0.9, palco + 0.16)])
        m.chapa("Casca", FUNDO, [(-8.4, 0), (8.4, 0), (8.4, palco - 0.4), (-8.4, palco - 0.4)], 1.0)
        for s in (-1, 1):
            m.cru("Ribalta", OURO, [[(s * 8.4, 0, 0), (s * 8.4, 0, 1.0), (s * 8.4, palco + 0.12, 1.0), (s * 8.4, palco + 0.12, 0)]], (s, 0, 0))
        for k in range(5):
            m.chapa("Casca", OURO, coracao(0.72, -6.2 + 3.1 * k, 1.12, 1), 1.04)
        for k in range(7):
            m.botao("Luz_Fundo", LUZ, -6.3 + 2.1 * k, palco + 0.2, [(0.36, 0.72), (0.28, 1.04), (0, 1.14)], 6, sy=0.8, **NEON)
        for s in (-1, 1):
            cortina(m, RUBI, lambda t, s=s: s * (4.6 if t < 0.1 else 4.9 if t < 0.2 else 5.7 if t < 0.36 else 5.0 if t < 0.5 else 3.2 if t < 0.8 else 0.4), s * 7.6, palco, 12.7, 0.3, 4, z=-0.75, alto=0.3)
            m.tube("Laco", OURO, [(s * 5.6, palco + 2.9, -0.35), (s * 6.4, palco + 3.05, -0.2), (s * 7.2, palco + 3.4, -0.5)], 0.17, segments=5, cap_rings=1)
        capitone((X0, -8.5), (8.5, X1), todo=(X0 - SOBRA, X1 + SOBRA))
        for s in (-1, 1):  # as colunas do lado do palco e o camarote do canto
            m.meia("Coluna", CREME, s * 9.7, 4.0, 0, [(0.98, 0), (0.98, 0.4), (0.74, 0.7), (0.68, 7.4), (0.95, 8.0), (0.95, 8.6)], 6)
            m.relevo("Friso", OURO, coracao(1.75, s * 14.0, 8.6, 2), 0.34, 0.34)
            m.chapa("Casca", RUBI, coracao(1.2, s * 14.0, 8.62, 2), 0.36)
        # a estrela da peça: o rubi que roda no meio do palco
    joia = "Gira_FundoRubi"
    with m.em((0, 7.5, Z0 - 2.4)):
        aro = coracao(2.5, n=1)
        meio, mesa = encolhe(aro, 0.62), encolhe(aro, 1.15)
        for s in (-1, 1):  # as facetas dos dois lados e a mesa clara
            n = len(aro)
            m.cru(joia, RUBI, [[(*aro[k], 0), (*aro[(k + 1) % n], 0), (*meio[(k + 1) % n], 0.6 * s), (*meio[k], 0.6 * s)] for k in range(n)]
                  + [[(*meio[k], 0.6 * s), (*meio[(k + 1) % n], 0.6 * s), (*mesa[(k + 1) % n], 0.9 * s), (*mesa[k], 0.9 * s)] for k in range(n)], (0, 0, s), weld=0)
            m.cru(joia, ROSA, [[(*p, 0.9 * s) for p in mesa]], (0, 0, s), weld=0)
    with m.lado("Fundo"):
        m.torno("Base", OURO, (0, palco, -2.4), [(1.7, 0), (1.6, 0.4), (0.5, 0.7), (0.5, 1.6), (0.85, 2.0), (0, 2.1)], 10)
    # o teto: a cúpula de gomos, como uma sombrinha, e o lustre de gotas
    with m.lado("Teto"):
        R, N = 8.2, 18
        m.vaza("Casca", PAREDE, X0 - SOBRA, X1 + SOBRA, -13 - SOBRA, 15 + SOBRA, 0, 0, R, N)
        perfil = [(R, 0.0), (R, -0.9), (6.4, -2.6), (3.4, -3.7), (0.0, -4.1)]
        for k in range(N):
            a0, a1 = 2 * math.pi * k / N, 2 * math.pi * (k + 1) / N
            polys = [[p for i, p in enumerate([(q * math.cos(a), q * math.sin(a), z) for q, z, a in ((r0, z0, a0), (r0, z0, a1), (r1, z1, a1), (r1, z1, a0))]) if r1 > 0 or i != 3] for (r0, z0), (r1, z1) in zip(perfil, perfil[1:])]
            m.cru("Casca", CREME if k % 2 else ROSA, polys, lambda p: (-p.x, -p.y, 4.0))
        m.friso("Friso", OURO, oval(0, 0, R + 0.35, n=N), [(-0.45, 0), (-0.3, 0.4), (0.25, 0.4), (0.45, 0)], fecha=True)
    lustre, y = "Balanca_TetoLustre", 12.9
    m.rod(lustre, OURO, (0, y, MEIO), (0, 18.0, MEIO), 0.1)
    m.torno(lustre, OURO, (0, y - 0.3, MEIO), [(2.6, 0), (2.82, 0.26), (2.5, 0.5), (0.5, 1.5), (0.2, 2.2)], 13, top=False)
    m.torno(lustre, OURO, (0, y - 0.3, MEIO), [(2.6, 0), (0.0, 0.2)], 13, (180, 0, 0))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        x, z = 2.62 * math.cos(a), MEIO + 2.62 * math.sin(a)
        m.torno(lustre, LUZ, (x, y + 0.06, z), [(0, 0), (0.28, 0.38), (0, 0.94)], 6, **NEON)
        a += math.pi / 8
        x, z = 2.4 * math.cos(a), MEIO + 2.4 * math.sin(a)
        m.torno(lustre, RUBI, (x, y - 0.26, z), [(0, 0), (0.24, 0.42), (0, 0.76)], 4, (180, 0, 0))
    m.torno(lustre, RUBI, (0, y - 0.36, MEIO), [(0.3, 0), (0.55, 0.4), (0, 0.9)], 6, (180, 0, 0))
    return m.fecha()


# ---------------------------------------------------------------------------
# 8 diamante: a caverna de gelo com o céu aberto
# ---------------------------------------------------------------------------

def gelo(m, cores, a, b, seed, passo=3.0, y1=H, vao=False, calmo=None):
    """A parede de gelo lapidado: triângulos de tons diferentes, cada um virado para um lado; em cima ela se debruça para dentro. calmo(x, y): 0 = parede lisa."""
    rng = random.Random(seed)
    xs = malha(a - 0.3, b + 0.3, passo, (-VAO, VAO) if vao else ())
    ys = malha(0, y1, passo, (ALTO,) if vao else ())
    pts = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            borda = i in (0, len(xs) - 1) or j in (0, len(ys) - 1)
            boca = vao and abs(x) <= VAO + 0.01 and y <= ALTO + 0.01
            z = 0.12 if boca else 0.1 + (rng.uniform(0.05, 1.0) + 1.0 * macio((y - 9) / 5) + 0.6 * macio(1 - min(x - a, b - x) / 3)) * (calmo(x, y) if calmo else 1)
            pts[i, j] = (x + (0 if borda or boca or (vao and abs(abs(x) - VAO) < 0.01) else rng.uniform(-0.7, 0.7)), y + (0 if borda or boca or (vao and abs(y - ALTO) < 0.01) else rng.uniform(-0.6, 0.6)), min(z, FUNDURA - 0.1))
    tons = [[] for _ in cores]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if vao and -VAO - 0.01 < xs[i] and xs[i + 1] < VAO + 0.01 and ys[j + 1] <= ALTO + 0.01:
                continue
            p, q, r, s = pts[i, j], pts[i + 1, j], pts[i + 1, j + 1], pts[i, j + 1]
            for tri in ((p, q, r), (p, r, s)) if (i + j) % 2 else ((p, q, s), (q, r, s)):
                n = (Vector(tri[1]) - Vector(tri[0])).cross(Vector(tri[2]) - Vector(tri[0])).normalized()
                k = 0.5 + 0.9 * n.y + 0.5 * n.x + rng.uniform(-0.22, 0.22)  # o que olha para cima é mais claro
                tons[max(0, min(len(cores) - 1, int(k * len(cores))))].append(list(tri))
    for color, polys in zip(cores, tons):
        if polys:
            m.cru("Casca", color, polys, (0, 0, 1), weld=0)
    return pts


def brilhante(m, x, y, k, z0, d, claro, corpo, fundo):
    """O diamante de frente: a coroa em cima, o pavilhão embaixo, em facetas de três tons."""
    T = [(-2.6, 2.25), (-0.95, 2.25), (0.95, 2.25), (2.6, 2.25)]
    C = [(-4.3, 0.55), (-2.25, 0.35), (0, 0.3), (2.25, 0.35), (4.3, 0.55)]
    zt, zc, ponta = 0.55, (0.02, 0.86, 1.0, 0.86, 0.02), (0, -4.2, 0.1)
    t = [(a, b, zt) for a, b in T]
    q = [(a, b, z) for (a, b), z in zip(C, zc)]
    at = lambda pts: [(x + k * a, y + k * b, z0 + d * z) for a, b, z in pts]  # noqa: E731
    baixo = [(-1.35, -1.55, 0.86), (1.35, -1.55, 0.86)]
    for color, tris in ((claro, [(q[0], q[1], t[0]), (t[0], q[1], t[1]), (t[1], q[2], t[2]), (q[3], t[3], t[2])]),
                        (corpo, [(q[1], q[2], t[1]), (q[2], q[3], t[2]), (q[3], q[4], t[3]), (q[1], baixo[0], q[2]), (q[2], baixo[1], q[3]), (baixo[0], ponta, baixo[1])]),
                        (fundo, [(q[0], baixo[0], q[1]), (q[0], ponta, baixo[0]), (q[3], baixo[1], q[4]), (baixo[1], ponta, q[4])]), (claro, [(baixo[0], baixo[1], q[2])])):
        m.cru("Joia", color, [at(p) for p in tris], (0, 0, 1), weld=0)
    m.cru("Joia", claro, [[(x + k * a, y + k * b, z) for a, b, z in ((-2.6, 2.25, z0 + d * zt), (2.6, 2.25, z0 + d * zt), (2.6, 2.25, 0), (-2.6, 2.25, 0))]], (0, 1, 0), weld=0)
    for s in (-1, 1):
        m.cru("Joia", corpo, [[(x + s * k * a, y + k * b, z) for a, b, z in ((2.6, 2.25, 0), (2.6, 2.25, z0 + d * zt), (4.3, 0.55, z0 + d * 0.05), (4.3, 0.55, 0))]], (s, 0.6, 0), weld=0)


def diamante():
    corpo, claro, escuro = tinta(8)
    GELO, NEVE, AZUL = mix(corpo, (142, 194, 222), 0.7), mix(claro, corpo, 0.34), mix(escuro, (72, 122, 178), 0.7)
    MANSO = mix(AZUL, GELO, 0.55)  # (o tom do meio, só da parede: ela é o fundo, não a joia)
    PISO, NOITE, MENTA, LILAS = (104, 150, 190), (36, 46, 100), (104, 196, 178), (134, 116, 196)
    LATAO, LUZ = (238, 192, 112), (208, 238, 255)
    m = Sala(8, sharp=34, heavy=False)
    with m.lado("Piso"):
        m.chapa("Chao", PISO, [(X0 - SOBRA, -15 - SOBRA), (X1 + SOBRA, -15 - SOBRA), (X1 + SOBRA, 13 + SOBRA), (X0 - SOBRA, 13 + SOBRA)])
        # o gelo do chão tem placas mais claras, de cantos quebrados
        rng = random.Random(9)
        for x, y, q in ((-12.6, -9.5, 3.4), (11.8, -8.4, 3.8), (-13.0, 6.6, 3.6), (12.8, 5.4, 3.2), (-5.2, 11.2, 2.6), (6.0, 11.4, 2.4), (-14.8, -1.4, 2.6), (15.2, -1.6, 2.4), (-6.4, -12.4, 2.0), (6.6, -12.8, 2.1)):
            m.chapa("Chao", MANSO, recorta(seixo(x, y, q, q * 0.8, int(10 * x + y), 6, 0.2), X0, X1, -15, 13), 0.03)
        # o floco de neve gigante, com o pedestal no miolo
        for k in range(6):
            a = math.radians(60 * k)
            gira = lambda pts, a=a: [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in pts]  # noqa: E731
            m.chapa("Floco", NEVE, gira([(3.0, -0.42), (9.6, -0.42), (10.5, 0), (9.6, 0.42), (3.0, 0.42)]), 0.05)
            for x, w in ((5.9, 2.3), (7.9, 1.6)):
                for s in (-1, 1):
                    m.chapa("Floco", NEVE, gira(anti([(x - 0.3, 0.3 * s), (x + 0.42, 0.3 * s), (x + 0.42 + w * 0.62, s * (0.3 + w)), (x + w * 0.62 - 0.05, s * (0.36 + w))])), 0.05)
        m.chapa("Floco", NEVE, oval(0, 0, 5.0, n=6, a0=30, a1=390), 0.07)
        m.chapa("Floco", GELO, oval(0, 0, 4.5, n=6, a0=30, a1=390), 0.1)
        for k in range(4):  # a trilha de placas de gelo
            for s in (-1, 1):
                m.chapa("Placa", NEVE, oval(s * 1.12, -13.9 + 2.2 * k + (0.55 if s > 0 else -0.55), 1.16, n=6), 0.08)
                m.chapa("Placa", GELO, oval(s * 1.12, -13.9 + 2.2 * k + (0.55 if s > 0 else -0.55), 0.9, n=6), 0.11)
    m.pedestal(NEVE, [(3.36, 0), (3.3, 0.36), (2.5, 0.72), (3.3, 1.2), (3.36, 1.42), (3.1, 1.46)], NOITE, 3.05, 12, 0.06)
    tons = (mix(AZUL, MANSO, 0.5), MANSO, GELO)

    def feixe(lista, espelho=1, z=0.75):
        """Um buquê de cristais: (x, altura, raio, quanto tomba para o lado, quanto tomba para dentro), um claro e um azulado."""
        for k, (x, h, r, t, inc) in enumerate(lista):
            cristal(m, GELO if k % 3 == 1 else NEVE, espelho * x, -0.2, z, r, h, (inc, espelho * t), 23 * x)
    def neve(*montes):
        """A neve que o vento juntou no pé da parede: (x, meia largura, quanto sai, altura)."""
        for x, w, d, h in montes:
            m.meia("Neve", NEVE, x, 0, 0, [(1.0, 0), (0.86, h * 0.45), (0.5, h * 0.84), (0, h)], 8, sx=w, sz=d)
    for tag, s in m.lados():
        gelo(m, tons, MEIO, 13, 40 + s, 2.7)
        neve((-8.4, 2.6, 1.5, 1.0), (-4.6, 1.9, 1.2, 0.7), (3.4, 2.4, 1.4, 0.9), (6.4, 2.8, 1.7, 1.3))
        feixe(((-13.2, 8.6, 1.0, -4, 2), (-11.8, 5.2, 0.8, -14, 6), (-14.2, 4.0, 0.6, 12, 7), (-10.6, 2.6, 0.5, -26, 8)))
        feixe(((11.6, 9.8, 1.05, 3, 2), (10.0, 6.0, 0.85, 14, 6), (8.7, 3.2, 0.6, 26, 9)))
        for x in (-7.3, 7.0):  # a lâmpada de cristal, na garra de latão
            m.sweep("Garra", LATAO, [(x, 7.2, 0.3), (x, 7.0, 1.2), (x, 7.7, 1.45)], 0.13, segments=5, caps=False)
            m.torno("Garra", LATAO, (x, 7.6, 1.45), [(0.12, 0), (0.42, 0.3), (0.36, 0.42)], 6)
            m.torno("Luz_" + tag, LUZ, (x, 7.7, 1.45), [(0, 0), (0.5, 0.75), (0, 1.9)], 6, **NEON)
        feixe(((3.9, 4.4, 0.72, 8, 4), (5.1, 2.6, 0.55, 20, 8), (2.9, 2.4, 0.5, -14, 8)) if s < 0 else ((-4.4, 4.2, 0.72, -8, 4), (-5.5, 2.4, 0.52, -20, 8), (-3.5, 2.6, 0.55, 14, 8), (4.3, 3.6, 0.66, 6, 5), (3.3, 2.2, 0.5, -16, 8)))
        if s < 0:  # a luneta, apontada para o céu
            with m.em((-0.6, 5.9, 1.25), (0, 0, -52)):
                m.torno("Luneta", LATAO, (0, -2.7, 0), [(0, 0), (0.34, 0.0), (0.42, 0.16), (0.42, 0.5), (0.36, 0.55), (0.36, 1.5), (0.56, 1.56), (0.56, 3.3), (0.78, 3.36), (0.78, 5.4), (0.98, 5.5), (0.98, 5.95), (0.8, 5.95)], 16)
                m.torno("Lente", LATAO, (0, 0.7, 0), [(0.62, 0), (0.7, 0.14), (0.62, 0.28)], 16, top=False)
            for a, b in ((-1.7, 0.9), (1.4, 0.8), (-0.1, 2.0)):
                m.rod("Tripe", LATAO, (-0.5, 5.3, 1.2), (-0.5 + a, 0.0, b), 0.13)
            m.sphere("Tripe", LATAO, 0.42, (-0.5, 5.3, 1.2), segments=8, rings=6)
        else:  # o mapa do céu: a constelação do Ladrão com o saco
            m.chapa("Casca", LATAO, oval(0, 7.0, 3.5, n=20), 1.14)
            m.chapa("Casca", NOITE, oval(0, 7.0, 3.2, n=20), 1.18)
            E = dict(cab=(0.25, 9.15), nuca=(-0.05, 8.35), mao=(1.55, 7.75), cot=(0.95, 7.7), saco=(-1.35, 8.75), base=(-1.75, 7.85), bac=(-0.35, 6.6), j1=(0.75, 5.9), p1=(0.7, 4.75), j2=(-1.05, 5.75), p2=(-2.0, 5.55))
            for a, b in (("cab", "nuca"), ("nuca", "cot"), ("cot", "mao"), ("nuca", "saco"), ("saco", "base"), ("base", "nuca"), ("nuca", "bac"), ("bac", "j1"), ("j1", "p1"), ("bac", "j2"), ("j2", "p2")):
                m.chapa("Casca", GELO, risco([E[a], E[b]], 0.04, 1), 1.21)
            for k, (x, y) in enumerate(E.values()):
                q = 0.3 if k in (0, 4) else 0.2
                m.chapa("Casca", NEVE, [(x + w * math.sin(math.pi * i / 4), y + w * math.cos(math.pi * i / 4)) for i, w in enumerate((q, q * 0.36) * 4)][::-1], 1.24)
    with m.lado("Frente"):
        gelo(m, tons, X0, X1, 52, 2.7, vao=True)
        for s in (-1, 1):
            m.cru("Gelo", NEVE, [[(s * VAO, 0, 0.13), (s * VAO, ALTO, 0.13), (s * VAO, ALTO, -0.6), (s * VAO, 0, -0.6)]], (-s, 0, 0))
            feixe(((4.2, 9.6, 0.86, 0, 1), (5.6, 6.6, 0.8, -10, 4), (6.9, 3.8, 0.6, -20, 7), (15.6, 6.4, 0.9, 4, 4), (14.0, 3.8, 0.7, 16, 8)), s, 0.7)
        m.cru("Gelo", NEVE, [[(-VAO, ALTO, 0.13), (VAO, ALTO, 0.13), (VAO, ALTO, -0.6), (-VAO, ALTO, -0.6)]], (0, -1, 0))
        neve((-8.8, 2.2, 1.4, 0.9), (-11.8, 2.6, 1.6, 1.2), (8.6, 2.2, 1.4, 0.9), (12.4, 2.4, 1.5, 1.0))
        # o boneco de neve, que também é da turma
        x, z = 10.6, 1.04
        for y, q in ((1.35, 1.2), (3.2, 0.98), (4.75, 0.8)):
            m.sphere("Boneco", NEVE, q, (x, y, z), segments=12, rings=8, scale=(1, 0.94, 0.98))
        m.fita("Mascara", INK, [(x + 0.86 * math.sin(math.radians(a)), 4.72 + b, z + 0.86 * math.cos(math.radians(a))) for a, b in ((-75, 0), (-40, -0.08), (-14, 0.0), (0, 0.08), (14, 0.0), (40, -0.08), (75, 0))],
               [(x + 0.84 * math.sin(math.radians(a)), 4.72 + b, z + 0.84 * math.cos(math.radians(a))) for a, b in ((-75, 0.3), (-40, 0.44), (-14, 0.4), (0, 0.3), (14, 0.4), (40, 0.44), (75, 0.3))], (0, 0, 1))
        m.olhos(x, 4.92, z + 0.76, 0.34, 0.2, olhar=(-0.3, -0.2), cor=NEVE)
        m.torno("Nariz", LATAO, (x, 4.6, z + 0.74), [(0.15, 0), (0, 0.55)], 8, (96, 0, 0))
        for y in (3.55, 3.05):
            m.chapa("Casca", INK, oval(x, y, 0.13, n=7), z + 1.0)
        for d in (-1, 1):
            m.rod("Braco", LATAO, (x + d * 0.75, 3.4, z), (x + d * 1.9, 4.2 + 0.3 * d, z + 0.3), 0.09)
        m.torus("Cachecol", LATAO, 0.66, 0.2, (x, 4.05, z), segments=14, tube_segments=5)
    # o fundo: o diamante mascarado gigante, no meio dos cristais
    with m.lado("Fundo"):
        gelo(m, tons, X0, X1, 47, 2.7, calmo=lambda x, y: macio((math.hypot(x / 8.2, (y - 7.9) / 6.6) - 0.88) / 0.3))
        # o espelho escuro atrás dele: é o que faz o diamante saltar
        espelho = torto(oval(0, 7.9, 6.9, 5.7, 14), 0.35, 4)
        m.chapa("Casca", NEVE, encolhe(anti(espelho), -0.4), 0.28)
        m.chapa("Casca", NOITE, espelho, 0.32)
        for x, y, q in ((-5.2, 11.0, 0.62), (5.4, 10.4, 0.5), (-5.6, 6.2, 0.4), (4.9, 4.9, 0.5), (3.9, 12.5, 0.34), (-3.6, 3.8, 0.4)):
            m.chapa("Casca", NEVE, [(x + w * math.sin(math.pi * i / 4), y + w * math.cos(math.pi * i / 4)) for i, w in enumerate((q, q * 0.22) * 4)][::-1], 0.36)
        for s in (-1, 1):
            feixe(((7.6, 9.6, 1.1, -7, 1), (9.5, 12.2, 1.15, -5, 1), (5.7, 6.0, 0.9, -14, 4), (11.2, 8.4, 1.0, -13, 3), (4.2, 3.8, 0.7, -22, 8), (12.6, 4.6, 0.75, -24, 8), (15.4, 9.4, 1.15, 2, 2), (13.9, 5.4, 0.85, 12, 6), (16.8, 5.0, 0.8, -8, 6)), s, 0.7)
        k, x, y, z0, d = 1.32, 0.0, 8.7, 0.38, 1.55
        brilhante(m, x, y, k, z0, d, NEVE, GELO, AZUL)
        z = z0 + d + 0.05
        faixa = [(-3.35, 1.1), (-2.5, 1.72), (-1.3, 1.78), (0, 1.2), (1.3, 1.78), (2.5, 1.72), (3.35, 1.1), (3.1, -0.05), (2.2, -0.62), (0.95, -0.55), (0, 0.15), (-0.95, -0.55), (-2.2, -0.62), (-3.1, -0.05)]
        funda = lambda a: z - 0.28 * max(0.0, abs(a) - 1.4) ** 1.1  # noqa: E731  (a máscara dobra com as facetas)
        cima, baixo = faixa[:7], faixa[7:][::-1]
        m.fita("Casca", INK, [(x + k * a, y + k * b, funda(a)) for a, b in baixo], [(x + k * a, y + k * b, funda(a)) for a, b in cima], (0, 0, 1))
        for s in (-1, 1):
            with m.em((x + s * k * 1.62, y + k * 0.62, funda(1.62) + 0.05), (0, s * 13, 0)):
                m.botao("Casca", NEVE, 0, 0, [(0.92, 0.0), (0, 0.24)], 12)
                m.botao("Casca", INK, -s * 0.1, -0.2, [(0.44, 0.14), (0, 0.3)], 9)
                m.chapa("Casca", NEVE, oval(-s * 0.1 + 0.16, 0.0, 0.13, n=6), 0.33)
        m.chapa("Casca", INK, risco([(x + k * a, y + k * b) for a, b in curva([(-0.95, -1.12), (-0.3, -1.48), (0.5, -1.42), (1.15, -0.95)], 3)], [0.08, 0.11, 0.14, 0.16, 0.17, 0.17, 0.16, 0.14, 0.11, 0.08]), z)
    # o teto: a boca aberta para o céu, com os pingentes de gelo em volta
    with m.lado("Teto"):
        rng, N = random.Random(12), 18
        boca = [((10.6 + rng.uniform(-0.7, 0.7)) * math.cos(2 * math.pi * k / N), 0.4 + (8.8 + rng.uniform(-0.6, 0.6)) * math.sin(2 * math.pi * k / N), rng.uniform(0.5, 1.2)) for k in range(N)]
        fora = [(max(X0 - SOBRA, min(X1 + SOBRA, 40 * math.cos(2 * math.pi * k / N))), max(-13 - SOBRA, min(15 + SOBRA, 40 * math.sin(2 * math.pi * k / N))), rng.uniform(1.1, 1.6)) for k in range(N)]
        labio = [(x * 1.03, 0.4 + (y - 0.4) * 1.03, -1.3) for x, y, _ in boca]
        meio = [(p[0] * 0.5 + q[0] * 0.5 + rng.uniform(-0.6, 0.6), p[1] * 0.5 + q[1] * 0.5 + rng.uniform(-0.5, 0.5), rng.uniform(0.5, 1.9)) for p, q in zip(boca, fora)]
        tris = ([], [], [])
        for a, b in ((fora, meio), (meio, boca)):
            for i in range(N):
                j = (i + 1) % N
                for tri in ((a[i], a[j], b[i]), (a[j], b[j], b[i])) if i % 2 else ((a[i], a[j], b[j]), (a[i], b[j], b[i])):
                    tris[rng.choice((0, 1, 1, 2))].append(list(tri))
        for color, polys in zip(tons, tris):
            m.cru("Casca", color, polys, (0, 0, 1), weld=0)
        m.cru("Casca", NEVE, [[boca[i], boca[(i + 1) % N], labio[(i + 1) % N], labio[i]] for i in range(N)], lambda p: (-p.x, -p.y, 0), weld=0)
        for k in range(16):
            a = 2 * math.pi * (k + rng.uniform(-0.2, 0.2)) / 16
            f = rng.uniform(1.04, 1.32)
            x, y, h = 10.6 * f * math.cos(a), 0.4 + 8.8 * f * math.sin(a), rng.uniform(0.7, 1.35)
            m.torno("Pingente", NEVE, (x, y, FUNDURA - 0.05 - h), [(rng.uniform(0.28, 0.44), -0.4), (0.2, h * 0.45), (0, h)], 5, (90, 0, 0))
    # o céu: a meia cúpula azul, com a aurora, a lua, as estrelas e a constelação da Máscara
    O, R = Vector((0, H + 1.0, MEIO + 0.4)), 11.6

    def ceu(az, el, q=1.0):
        """az = 0 olha para o fundo da sala, 90 para a direita; el = a altura, em graus."""
        a, e = math.radians(az), math.radians(el)
        return O + Vector((R * q * math.sin(a) * math.cos(e), 0.68 * R * q * math.sin(e), -R * q * math.cos(a) * math.cos(e)))
    dentro = lambda p: O - p + Vector((0, 1, 0))  # noqa: E731
    alturas = (0, 22, 45, 68, 90)
    for e0, e1 in zip(alturas, alturas[1:]):
        for az in range(0, 360, 20):
            quad = [ceu(az, e0), ceu(az + 20, e0), ceu(az + 20, e1), ceu(az, e1)]
            m.cru("Casca", NOITE, [[tuple(p) for p in (quad if e1 < 90 else quad[:3])]], dentro)
    for color, base, alto, seed in ((MENTA, 40, 10, 2.0), (LILAS, 54, 9, 4.4)):  # a aurora: duas fitas que ondulam
        line = [[tuple(ceu(az, base + 5 * math.sin(az * 0.05 + seed) + w * (0.6 + 0.4 * math.sin(az * 0.09 + seed)), 0.93)) for az in range(-110, 111, 10)] for w in (0, alto)]
        m.fita("Casca", color, line[0], line[1], dentro)

    def estrela(az, el, r, color=NEVE):
        o = ceu(az, el, 0.97)
        back = (O - o).normalized()
        u = back.cross(Vector((0, 1, 0))).normalized()
        v = u.cross(back)
        m.cru("Casca", color, [[tuple(o + w * (math.sin(math.pi * i / 4) * u + math.cos(math.pi * i / 4) * v)) for i, w in enumerate((r, r * 0.34) * 4)]], back, weld=0)
    mask = [(a, e - 3) for a, e in ((-24, 25), (-17, 32), (-8, 32), (0, 26.5), (8, 32), (17, 32), (24, 25), (17, 18), (8, 18.5), (0, 23), (-8, 18.5), (-17, 18))]
    for (a, e), (b, f) in zip(mask, mask[1:] + mask[:1]):
        p, q = ceu(a, e, 0.975), ceu(b, f, 0.975)
        side = (q - p).cross(O - p).normalized() * 0.045
        m.cru("Casca", GELO, [[tuple(v) for v in (p - side, q - side, q + side, p + side)]], dentro, weld=0)
        estrela(a, e, 0.3)
    for a in (-12.5, 12.5):
        estrela(a, 22, 0.52)
    rng = random.Random(21)
    for k in range(46):
        a, e = rng.uniform(0, 360), rng.uniform(7, 76)
        if (min(a, 360 - a) > 32 or e > 34) and abs(a - 315) > 12:
            estrela(a, e, rng.uniform(0.12, 0.3))
    o = ceu(-46, 24, 0.95)  # a lua
    back = (O - o).normalized()
    u = back.cross(Vector((0, 1, 0))).normalized()
    m.disco("Casca", LUZ, o, 1.35, 16, u, u.cross(back), back)
    m.disco("Casca", NOITE, o + back * 0.1 + 0.55 * u + 0.3 * u.cross(back), 1.15, 16, u, u.cross(back), back)
    # os diamantinhos que rodam em cima do tesouro
    roda_de_joias = "Gira_TetoJoias"
    for k in range(6):
        a = math.radians(60 * k)
        with m.em((4.1 * math.cos(a), 12.75, MEIO + 4.1 * math.sin(a)), (0, -60 * k, 0)):
            m.torno(roda_de_joias, NEVE, (0, 0, 0), [(0, -0.8), (0.55, 0.1), (0.34, 0.42), (0, 0.42)], 6)
    return m.fecha()


SALAS = (pedra, ferro, aco, ouro, esmeralda, rubi, diamante)


def build():
    return [sala() for sala in SALAS]


if __name__ == "__main__":
    lp.run(build)
