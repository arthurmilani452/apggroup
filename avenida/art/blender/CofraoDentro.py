"""
CofraoDentro: o Banco Cofrão por dentro (a zona 6), com a porta do cofre e os robôs que guardam o saguão. O lado de fora é do Cofrao.py.
  CofraoPorta      a porta redonda do cofre: Disco (tudo que gira na dobradiça), Volante e Pino1 a Pino12 (as trancas)
  CofraoParede     a parede do cofre, com o aro de aço, as argolas em que as trancas entram e a parte parada da dobradiça

Todos usam o quadro do prédio: a origem no meio da porta da rua, no piso; X para a direita, Y para cima, a frente em -Z. A Pivot do que é prédio fica
nessa origem (cada coisa é desenhada no lugar dela); a da porta, no eixo da dobradiça, no piso, com a porta FECHADA.

A porta. Quem anima usa os rótulos do models.json (spin_axes e slide_axes), no frame da porta fechada:
  Disco    gira no eixo da dobradiça: -110 graus em volta de +Y abre para o saguão. O Volante e os Pinos vão junto com ele.
  Volante  gira no centro da porta.
  Pino1..  deslizam CURSO studs para o centro. Contam no sentido do relógio para quem está no saguão, do alto: 1 é o primeiro depois do meio-dia.
Recolhidos, os pinos ficam para dentro da beirada do disco: só então a porta pode girar. Aberta, ela varre um círculo de raio 16,6 em volta da
dobradiça: nada do saguão pode ficar ali.

Rodar: python3 avenida/art/blender/build_all.py CofraoDentro"""
import contextlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from CasaDentroB import Cena  # noqa: E402

PORTA_TRIS, PAREDE_TRIS = 5000, 3000

c = lp.rgb
NEON, METAL, GLASS, MARBLE = (dict(material=k) for k in ("Neon", "Metal", "Glass", "Marble"))
STEEL, STEEL_DARK, STEEL_LIGHT = c(176, 186, 200), c(92, 102, 120), c(208, 216, 228)
GOLD, GOLD_DARK = c(255, 196, 64), c(214, 146, 36)
STONE, NAVY, BLUE, PINK, BILL = c(242, 235, 220), c(26, 40, 82), c(96, 170, 235), c(255, 150, 170), c(88, 176, 104)
WHITE, INK, RED, PINK_DARK, PALE = c(250, 248, 242), c(30, 28, 40), c(228, 52, 56), c(206, 78, 112), c(206, 246, 190)
SMOOTH = lp.ORGANIC_ANGLE  # as beiradas redondas ficam lisas com menos passos


class Peca(Cena):
    """A Cena das casas (um frame dentro do outro) com as formas de cofre: o torno aberto, olhando para a frente, e a placa sem fundo."""

    def __init__(self, name, limit, view):
        super().__init__(name, limit, view)
        self.sharp = SMOOTH

    @contextlib.contextmanager
    def quadro(self, matrix):
        old = self.base
        self.base = old @ matrix
        yield self
        self.base = old

    def raio(self, graus):
        """O frame de quem olha para fora do círculo, no plano da frente: a frente (-Z) para o lado do ângulo, o alto (+Y) para o saguão."""
        a = math.radians(graus)
        u, t = (math.cos(a), math.sin(a), 0.0), (-math.sin(a), math.cos(a), 0.0)
        return self.quadro(Matrix(((t[0], 0, -u[0], 0), (t[1], 0, -u[1], 0), (0, -1, 0, 0), (0, 0, 0, 1))))

    def giro(self, label, color, perfil, n=32, fase=0.0, vivo=(), **mat):
        """A superfície de revolução em volta do eixo da frente: perfil [(raio, quanto sai para a frente), ...]. O lado de fora fica à direita de quem
        anda pelo perfil com a frente para cima: de trás para a frente pelo lado de fora, e da beirada para o meio pela face. Sem tampa: o que não
        se vê não se desenha. As faces planas largas ficam com a sombra só delas (e os anéis de `vivo` também)."""
        ring = [[Vector((r * math.cos(fase + 2 * math.pi * k / n), r * math.sin(fase + 2 * math.pi * k / n), -f)) for k in range(n)] if r > 1e-6
                else [Vector((0, 0, -f))] for r, f in perfil]
        hard = set(vivo)
        for k, ((r0, f0), (r1, f1)) in enumerate(zip(perfil, perfil[1:])):
            if abs(f1 - f0) < 1e-6 and abs(r1 - r0) > 0.3:
                hard |= {k, k + 1}
        bm = bmesh.new()
        rows = [[bm.verts.new(self.base @ p) for p in row] for row in ring]
        flip = self.base.to_3x3().determinant() < 0
        for a, b in zip(rows, rows[1:]):
            for k in range(n):
                j = (k + 1) % n
                if len(a) == 1:
                    face = (a[0], b[k], b[j])
                elif len(b) == 1:
                    face = (a[k], b[0], a[j])
                else:
                    face = (a[k], b[k], b[j], a[j])
                bm.faces.new(face[::-1] if flip else face)
        for k in hard:
            row = set(rows[k])
            for v in row:
                for e in v.link_edges:
                    if e.other_vert(v) in row:
                        e.smooth = False
        mesh = bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        self.join(label, color, mat.get("material", ""), mesh)

    def linhas(self, label, color, rows, ciclo=False, tampa=False, vivo=(), para=None, **mat):
        """A pele entre linhas de pontos (todas do mesmo tamanho); ciclo: cada linha fecha nela mesma; tampa: a última linha vira um polígono. `para` é o
        lado de quem olha: a pele vira a face para lá (sem ele, vale a ordem dos pontos)."""
        bm = bmesh.new()
        grid = [[bm.verts.new(self.base @ Vector(p)) for p in row] for row in rows]
        n = len(rows[0])
        for a, b in zip(grid, grid[1:]):
            for k in range(n if ciclo else n - 1):
                j = (k + 1) % n
                quad = [a[k], a[j], b[j], b[k]]
                if len({tuple(round(x, 5) for x in v.co) for v in quad}) > 2:
                    bm.faces.new(quad)
        if tampa:
            bm.faces.new(grid[-1])
        for k in vivo:
            row = grid[k]
            for a, b in zip(row, row[1:] + ([row[0]] if ciclo else [])):
                e = bm.edges.get((a, b))
                if e is not None:
                    e.smooth = False
        if para is not None:
            olho = self.base.to_3x3() @ Vector(para)
            virada = sum(f.calc_area() * f.normal.dot(olho) for f in bm.faces if not f.normal_update()) < 0
        else:
            virada = self.base.to_3x3().determinant() < 0
        if virada:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        mesh = bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        self.join(label, color, mat.get("material", ""), mesh)

    def placa(self, label, color, w, h, alto, r=0.3, chanfro=0.12, passos=2, pos=(0, 0, 0), rot=(0, 0, 0), **mat):
        """A placa gordinha encostada numa parede: a beirada redonda e a face que olha para -Z; o fundo, em z = 0, não se desenha."""
        a, b = w / 2, h / 2
        chanfro = min(chanfro, 0.45 * min(w, h), 0.9 * alto)
        fora = lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], min(r, 0.96 * a, 0.96 * b), passos)
        a, b = a - chanfro, b - chanfro
        dentro = lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], max(0.02, min(r - chanfro, 0.96 * a, 0.96 * b)), passos)
        with self.em(pos, rot):
            self.linhas(label, color, [[(x, y, -z) for x, y in line][::-1] for line, z in ((fora, 0), (fora, alto - chanfro), (dentro, alto))], ciclo=True,
                        tampa=True, vivo=(2,), **mat)

    def chapa(self, label, color, pts, f0, f1, **mat):
        """O desenho em relevo: o contorno (x, y), de lado de f0 a f1 e com a face para a frente (o fundo não se desenha)."""
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
        pts = pts if area < 0 else pts[::-1]
        self.linhas(label, color, [[(x, y, -f) for x, y in pts] for f in (f0, f1)], ciclo=True, tampa=True, vivo=(1,), **mat)

    def cupula(self, label, color, r, h, n=12, aneis=3, pos=(0, 0, 0), rot=(0, 0, 0), escala=None, **mat):
        """A meia bola virada para a frente, sem o fundo."""
        with self.em(pos, rot, escala):
            self.giro(label, color, [(r * math.cos(math.pi / 2 * k / aneis), h * math.sin(math.pi / 2 * k / aneis)) for k in range(aneis)] + [(0, h)], n, **mat)

    def parafuso(self, label, color, pos, r=0.34, h=0.24, n=8, **mat):
        """A cabeça redonda de um parafuso, olhando para a frente."""
        with self.em(pos):
            self.giro(label, color, [(r, 0), (r * 0.86, h * 0.72), (0, h)], n, fase=0.3, **mat)


# ---------------------------------------------------------------------------
# a porta do cofre
# ---------------------------------------------------------------------------

EIXO = (8.6, 0.0, 30.0)  # a dobradiça, no piso, no quadro do prédio
MEIO = (-8.6, 8.0, 0.0)  # o centro da porta, no frame dela
RAIO, VAO = 7.8, 7.0  # o disco e o vão da parede
PINOS = [105 + 30 * k for k in range(12)]  # o ângulo de cada tranca (graus, no plano XY): no relógio de quem está no saguão, 1 é o primeiro
PINO_F, PINO_R, CURSO = 0.92, 0.5, 0.95  # a frente do eixo dos pinos, a grossura e quanto recolhem
PONTA = 8.8  # até onde vai a ponta do pino com a porta trancada
ALCA = 3.7  # a altura das duas alças da dobradiça, para cima e para baixo do meio


def porta():
    m = Peca("CofraoPorta", PORTA_TRIS, (-0.55, 0.28, -1.0))
    m.spin("Disco", (0, 0, 0), (0, 1, 0))
    m.spin("Volante", (MEIO[0], MEIO[1], -2.7), (0, 0, 1))
    for k, a in enumerate(PINOS):
        m.slide(f"Pino{k + 1}", (-math.cos(math.radians(a)), -math.sin(math.radians(a)), 0), CURSO)
    with m.em(MEIO):
        # o disco num perfil só, do meio de trás ao meio da frente: o bujão em degraus, o aro grosso, o rebaixo das trancas e a tampa do meio
        m.giro("Disco", STEEL_DARK, [(1.2, -1.12), (4.6, -1.12)], 32, **METAL)
        m.giro("Disco", STEEL_LIGHT, [(4.6, -1.12), (4.74, -1.34), (5.0, -1.4), (5.76, -1.4), (6.1, -1.22), (6.2, -0.62)], 32, **METAL)
        m.giro("Disco", STEEL, [(6.2, -0.62), (6.85, -0.5), (6.85, 0.06), (7.64, 0.06), (7.8, 0.24)], 40, **METAL)
        m.giro("Disco", STEEL_DARK, [(7.8, 0.24), (7.8, 0.98)], 40, **METAL)
        m.giro("Disco", STEEL, [(7.8, 0.98), (7.58, 1.42), (7.2, 1.6), (6.76, 1.6), (6.44, 1.42), (6.35, 0.66)], 40, **METAL)
        m.giro("Disco", STEEL_DARK, [(6.35, 0.66), (4.8, 0.66)], 40, **METAL)
        m.giro("Disco", GOLD, [(4.8, 0.66), (4.74, 1.5), (4.36, 1.8)], 32, **METAL)
        m.giro("Disco", STEEL_LIGHT, [(4.36, 1.78), (1.3, 1.78)], 32, **METAL)
        for a in range(0, 360, 30):
            if a not in (30, 330):  # ali passam as alças da dobradiça
                m.parafuso("Disco", GOLD, (7.0 * math.cos(math.radians(a)), 7.0 * math.sin(math.radians(a)), -1.56), r=0.4, h=0.28, n=7, **METAL)
        olho_magico(m)
        aviso(m)
        avesso(m)
        sapata(m)
        # as trancas: o ferrolho e o pegador, que some debaixo da tampa do meio
        for k, a in enumerate(PINOS):
            with m.em((0, 0, -PINO_F)), m.raio(a):
                m.giro(f"Pino{k + 1}", GOLD, [(PINO_R, 4.5), (PINO_R, PONTA - 0.3), (0.3, PONTA), (0, PONTA)], 8, **METAL)
                m.giro(f"Pino{k + 1}", RED, [(PINO_R, 5.5), (0.78, 5.64), (0.78, 6.04), (PINO_R, 6.18)], 8)
        volante(m)
    dobradica(m)
    m.pivot()
    return m


def olho_magico(m):
    """O olho mágico, no meio do volante: alguém espia do outro lado (a pálpebra é cor de porco) e olha, desconfiado, para a furadeira."""
    m.giro("Disco", GOLD, [(1.36, 1.78), (1.36, 2.9), (1.2, 3.16), (1.0, 3.16), (0.96, 2.9)], 20, **METAL)
    with m.em((0, 0, -2.86)):
        m.cupula("Disco", WHITE, 0.99, 0.46, 18)
        with m.em((0.1, -0.3, -0.34), (-22, 6, 0)):
            m.cupula("Disco", BLUE, 0.46, 0.12, 12, 2)
            m.cupula("Disco", INK, 0.26, 0.2, 10, 2)
            m.cupula("Disco", WHITE, 0.09, 0.26, 6, 2, pos=(-0.1, 0.1, 0))
        # a pálpebra: a casca de cima, caída pela metade
        rows = []
        for j in range(4):
            q = math.radians(30 * j)
            rows.append([(1.0 * math.cos(math.radians(x)), 0.1 + 0.92 * math.sin(math.radians(x)) * math.cos(q), -0.58 * math.sin(q) * math.sin(math.radians(x)) ** 0.6)
                         for x in range(0, 181, 20)])
        m.linhas("Disco", PINK, rows, para=(0, 0.3, -1))


def aviso(m):
    """O aviso pintado, sem letra: bicho mascarado, não. Fica embaixo do volante, na altura dos olhos de quem chega."""
    with m.em((0, -3.58, -1.78)):
        m.giro("Disco", RED, [(1.04, 0), (1.0, 0.09), (0.82, 0.09), (0.82, 0.05)], 18)
        m.giro("Disco", WHITE, [(0.82, 0.05), (0, 0.05)], 18)
        face = [(-0.5, 0.5), (-0.44, 0.14), (-0.5, -0.12), (-0.3, -0.44), (0, -0.56), (0.3, -0.44), (0.5, -0.12), (0.44, 0.14), (0.5, 0.5), (0.18, 0.34), (-0.18, 0.34)]
        m.chapa("Disco", GOLD_DARK, face, 0.05, 0.1)
        m.chapa("Disco", INK, [(-0.47, 0.14), (-0.5, -0.1), (-0.16, -0.16), (0, -0.02), (0.16, -0.16), (0.5, -0.1), (0.47, 0.14)], 0.1, 0.14)
        for x in (-0.24, 0.24):
            m.chapa("Disco", WHITE, [(x - 0.1, 0.0), (x - 0.06, -0.07), (x + 0.06, -0.07), (x + 0.1, 0.0), (x + 0.06, 0.07), (x - 0.06, 0.07)], 0.14, 0.17)
        with m.em(rot=(0, 0, 45)):
            m.chapa("Disco", RED, [(-0.84, -0.1), (0.84, -0.1), (0.84, 0.1), (-0.84, 0.1)], 0.17, 0.24)


def avesso(m):
    """O lado de dentro: a engrenagem que puxa as trancas, com o focinho do porco do banco no meio."""
    with m.em(rot=(0, 180, 0)):
        for a in PINOS:
            with m.em((0, 0, -1.12)), m.raio(180 - a):  # meia-cana: a metade de trás está na chapa
                m.linhas("Disco", STEEL_LIGHT, [[(0.3 * math.cos(math.radians(q)), 0.3 * math.sin(math.radians(q)), -r) for q in (180, 120, 60, 0)] for r in (2.0, 4.62)], **METAL)
        dente = []
        for k in range(12):
            for da, r in ((-10.5, 2.1), (-6.5, 2.62), (6.5, 2.62), (10.5, 2.1)):
                a = math.radians(30 * k + da)
                dente.append((r * math.cos(a), r * math.sin(a)))
        m.chapa("Disco", GOLD, dente, 1.12, 1.62, **METAL)
        with m.em((0, 0, 0), scale=(1.14, 0.94, 1)):
            m.giro("Disco", PINK, [(1.3, 1.6), (1.36, 2.0), (1.16, 2.24), (0, 2.24)], 18)
            for x in (-0.44, 0.44):
                m.chapa("Disco", PINK_DARK, [(x + 0.2 * math.cos(2 * math.pi * k / 10), 0.36 * math.sin(2 * math.pi * k / 10)) for k in range(10)], 2.2, 2.29)


def sapata(m):
    """O pé do disco: fecha o vão reto da soleira e corre rente ao piso."""
    w, y0 = 3.86, 0.07 - MEIO[1]
    pts = [(-w, y0), (-w, y0 + 1.3), (-w + 0.5, y0 + 1.75), (w - 0.5, y0 + 1.75), (w, y0 + 1.3), (w, y0)]
    frente = [(0.965 * x, y0 + 0.92 * (y - y0)) for x, y in pts]
    m.linhas("Disco", STEEL_DARK, [[(x, y, -f) for x, y in line] for line, f in ((pts, 0.02), (pts, 0.92), (frente, 1.12))], ciclo=True, tampa=True, vivo=(2,), **METAL)
    with m.em(rot=(0, 180, 0)):
        m.linhas("Disco", STEEL_DARK, [[(x, y, 0.02) for x, y in pts]] * 2, ciclo=True, tampa=True, **METAL)
    for k in range(5):  # a faixa de perigo
        x = -3.0 + 1.5 * k
        m.chapa("Disco", GOLD, [(x - 0.62, y0 + 0.16), (x + 0.02, y0 + 0.16), (x + 0.42, y0 + 0.92), (x - 0.22, y0 + 0.92)], 1.1, 1.18)


def volante(m):
    """A roda de cinco braços em volta do olho, com as bolas vermelhas de pegar."""
    with m.em((0, 0, -2.7)):
        m.torus("Volante", GOLD, 2.42, 0.32, rot=(90, 0, 0), segments=24, tube_segments=6, **METAL)
        m.giro("Volante", GOLD, [(1.42, -0.36), (1.82, -0.2), (1.82, 0.2), (1.42, 0.36)], 18, **METAL)
        for k in range(5):
            with m.raio(90 + 72 * k):
                m.giro("Volante", GOLD, [(0.36, 1.6), (0.27, 2.2), (0.27, 3.0)], 7, **METAL)
                m.giro("Volante", RED, [(0.27, 2.82), (0.48, 2.98), (0.55, 3.28), (0.42, 3.6), (0, 3.78)], 8)


def dobradica(m):
    """As duas alças que abraçam o disco e giram no pino da parede: a luva em volta do pino e a língua de ponta redonda por cima do aro."""
    for s in (1, -1):
        y = MEIO[1] + s * ALCA
        m.lathe("Disco", STEEL_DARK, [(0.95, y - 1.12), (1.1, y - 0.94), (1.1, y + 0.94), (0.95, y + 1.12)], segments=12, **METAL)
        rows = []
        for x, alto, frente, fundo in ((0.1, 0.96, 1.08, 0.4), (-0.6, 0.96, 1.5, 0.9), (-1.3, 0.94, 2.18, 1.3), (-3.3, 0.94, 2.22, 1.3), (-3.92, 0.68, 2.14, 1.3), (-4.2, 0.24, 1.9, 1.3)):
            k = min(0.22, 0.6 * alto)
            rows.append([(x, y + v, -f) for v, f in ((-alto, fundo), (-alto, frente - k), (-alto + k, frente), (alto - k, frente), (alto, frente - k), (alto, fundo))])
        m.linhas("Disco", STEEL_DARK, rows, para=(0, 0, -1), **METAL)
        for x in (-1.9, -3.2):
            m.parafuso("Disco", GOLD, (x, y, -2.2), r=0.46, h=0.3, n=7, **METAL)


# ---------------------------------------------------------------------------
# a parede do cofre
# ---------------------------------------------------------------------------

def boca(r, n=36):
    """O contorno do vão no raio r, do pé da direita ao pé da esquerda, por cima: o círculo e, embaixo, os dois lados retos que descem até o piso
    (3,5 studs para cada lado do meio no raio 7: dá para entrar andando)."""
    x = 3.5 + (r - VAO) * 0.9
    a0 = -math.acos(x / r)
    arc = [(r * math.cos(a0 + (math.pi - 2 * a0) * k / n), 8 + r * math.sin(a0 + (math.pi - 2 * a0) * k / n)) for k in range(n + 1)]
    return [(x, 0.0)] + [(u, max(0.0, v)) for u, v in arc] + [(-x, 0.0)]


RAIO_CLARO, RAIO_ESCURO = c(52, 88, 172), c(38, 60, 122)


def na_borda(pts, x1, y0, y1):
    """Cada ponto do contorno do vão, levado do centro (0, 8) até a beirada da parede."""
    out = []
    for x, y in pts:
        dx, dy = x, y - 8
        k = min([(x1 if dx > 0 else -x1) / dx if abs(dx) > 1e-6 else 1e9, ((y1 if dy > 0 else y0) - 8) / dy if abs(dy) > 1e-6 else 1e9])
        out.append((dx * k, 8 + dy * k))
    return out


def corta(poly, x0, x1, y0, y1):
    """O polígono convexo cortado pelo retângulo."""
    for axis, limit, side in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            da, db = side * (a[axis] - limit), side * (b[axis] - limit)
            if da >= 0:
                out.append(a)
            if da * db < 0:
                t = da / (da - db)
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        poly = out
    return poly


def raio_de_sol(m, a0, a1, cor):
    """Um raio em relevo, da moldura da porta até a beirada da parede, com a quina arredondada."""
    p, q = (math.radians(a) for a in (a0, a1))
    poly = [(r * math.cos(a), 8 + r * math.sin(a)) for r, a in ((10.4, p), (40, p), (40, q), (10.4, q))]
    poly = corta(poly, -25.4, 25.4, 1.5, 17.8)
    if len(poly) < 3:
        return
    cx, cy = sum(x for x, _ in poly) / len(poly), sum(y for _, y in poly) / len(poly)
    d = 0.16
    dentro = [(x - d * (1 if x > cx else -1), y - d * (1 if y > cy else -1)) for x, y in poly]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) > 0:
        poly, dentro = poly[::-1], dentro[::-1]
    m.linhas("Raio", cor, [[(x, y, -f) for x, y in line] for line, f in ((poly, 0), (poly, 0.14), (dentro, 0.26))], ciclo=True, tampa=True, vivo=(2,))


def parede():
    m = Peca("CofraoParede", PAREDE_TRIS, (-0.5, 0.25, -1.0))
    with m.em((0, 0, 30)):
        def aro(label, color, perfil, **mat):
            m.linhas(label, color, [[(x, y, -f) for x, y in boca(r)] for r, f in perfil], **mat)

        # a parede: o fundo azul com o vão, e um sol de raios em relevo que aponta para a porta
        m.linhas("Parede", NAVY, [[(x, y, 0) for x, y in boca(9.5)], [(x, y, 0) for x, y in na_borda(boca(9.5), 26, 0, 20)]])
        for k, a in enumerate(range(-28, 209, 16)):
            raio_de_sol(m, a - 6.2, a + 6.2, RAIO_CLARO if k % 2 else RAIO_ESCURO)
        for x0, x1, y0, y1, f, cor in ((-26, 26, 18.7, 20, 0.6, STONE), (-26, 26, 18.3, 18.7, 0.4, GOLD), (-26, -6.2, 0, 1, 0.34, STONE), (6.2, 26, 0, 1, 0.34, STONE)):  # a cornija e o rodapé
            m.box("Friso", cor, (x1 - x0, y1 - y0, f), pos=((x0 + x1) / 2, (y0 + y1) / 2, -f / 2), bevel=0.14, **(METAL if cor == GOLD else {}))
        # o aro: a garganta, o assento da porta e a moldura de aço escuro com o fio de ouro
        aro("Garganta", STEEL, [(7.25, -4.0), (7.0, -3.8), (7.0, -0.2), (7.14, 0.0), (7.9, 0.0)], **METAL)
        aro("Aro", STEEL_DARK, [(7.9, 0.0), (7.95, 0.26), (8.1, 0.38), (9.24, 0.38), (9.5, 0.24)], **METAL)
        aro("Fio", GOLD, [(9.5, 0.24), (9.6, 0.34), (9.86, 0.34), (10.0, 0.0)], **METAL)
        with m.em((0, 8, 0)):
            for a in PINOS:
                if a in (15, 345, 255, 285):
                    continue  # duas entram na dobradiça e duas na soleira
                with m.raio(a):  # a argola em que a tranca entra
                    arco = [(0.86, 0.3), (0.86, 1.05), (0.6, 1.55), (0.0, 1.78), (-0.6, 1.55), (-0.86, 1.05), (-0.86, 0.3)]
                    m.prism("Argola", STEEL_LIGHT, arco, 0.62, pos=(0, 0, -8.42), plane="XY", bevel=0.13, **METAL)
            for a in range(30, 360, 30):
                if a not in (30, 330, 240, 270, 300):
                    m.parafuso("Rebite", GOLD, (8.7 * math.cos(math.radians(a)), 8.7 * math.sin(math.radians(a)), -0.36), r=0.36, h=0.26, n=7, **METAL)
        # a parte parada da dobradiça: o miolo, o pino e as duas bolas das pontas
        with m.em((EIXO[0], MEIO[1], 0)):
            m.lathe("Aro", STEEL, [(0.6, -2.5), (0.76, -2.36), (0.76, 2.36), (0.6, 2.5)], segments=12, **METAL)
            for s in (1, -1):
                m.dome("Rebite", GOLD, 0.8, 0.7, pos=(0, s * (ALCA + 1.16), 0), rot=(0, 0, 0 if s > 0 else 180), segments=12, rings=3, **METAL)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# o robô: o caixa eletrônico que ganhou pernas
# ---------------------------------------------------------------------------

# o tamanho de cada membro do R15 em que a peça foi desenhada (os três primeiros são os do Config.GuardLook.R15): quem solda escala pelo membro de verdade
MEMBRO = {"UpperTorso": (2, 1.6, 1), "LowerTorso": (2, 0.4, 1), "RightHand": (1, 0.3, 1), "RightUpperArm": (1, 1.24, 1), "RightLowerArm": (1, 1.12, 1),
          "RightUpperLeg": (1, 1.36, 1), "RightLowerLeg": (1, 1.3, 1), "RightFoot": (1, 0.3, 1)}
FORA_BRACO, FORA_PERNA, FORA_PE, GIRO_PE = 0.42, 0.24, 0.24, 10  # o robô é mais largo que o R15: os membros saem para o lado; o pé abre de pato
# peça -> os membros em que ela veste do lado DIREITO: (membro, ponto da Pivot no frame dele, giro em graus). No esquerdo é o espelho: X e o giro com o
# sinal trocado, com a mesma peça (todas são iguais dos dois lados)
VESTE = {
    "CofraoRoboCorpo": [("UpperTorso", (0, 0, 0), (0, 0, 0))],
    "CofraoRoboBase": [("LowerTorso", (0, 0, 0), (0, 0, 0))],
    "CofraoRoboBraco": [("RightUpperArm", (FORA_BRACO, 0, 0), (0, 0, 0)), ("RightLowerArm", (FORA_BRACO, 0, 0), (0, 0, 0))],
    "CofraoRoboMao": [("RightHand", (FORA_BRACO, 0, 0), (0, 0, 0))],
    "CofraoRoboPerna": [("RightUpperLeg", (FORA_PERNA, 0, 0), (0, 0, 0)), ("RightLowerLeg", (FORA_PERNA, 0, 0), (0, 0, 0))],
    "CofraoRoboPe": [("RightFoot", (FORA_PE, 0, 0), (0, -GIRO_PE, 0))],
}
TELA = dict(centro=(0.0, 1.4, -1.13), tamanho=(1.9, 1.14), tomba=4.0)  # a tela no frame do UpperTorso de 2 x 1,6 x 1: o meio, largura e altura, e quanto deita para trás
ROBO, ROBO_ESCURO, LUVA = c(46, 104, 226), NAVY, c(255, 206, 34)
TELA_COR, OLHO = c(16, 24, 54), c(120, 240, 255)
CHINELO, TIRA, MEIA = c(34, 160, 92), c(255, 214, 40), WHITE


def tela_frame():
    """O frame da face da tela, no frame da CofraoRoboCorpo: X e Y no plano dela, a frente em -Z."""
    x, y, z = TELA["centro"]
    return lp.place((x, y, z), (TELA["tomba"], 0, 0))


def veste(name, limit, view=(-0.6, 0.35, -1.0)):
    m = Peca(name, limit, view)
    part, point, _ = VESTE[name][0]
    m.attach(part, point, MEMBRO[part])
    return m


def robo_corpo():
    """O caixa eletrônico: a tela é a cara, a boca aberta é a saída das notas e a monocelha franzida é a aba de cima."""
    m = veste("CofraoRoboCorpo", 1500)
    for label in ("Tela", "Rosto", "Sirene"):
        m.separate(label)
    lado = lp.rounded_outline([(0.8, -1.02), (-0.86, -1.02), (-0.98, 0.3), (-0.84, 2.42), (0.84, 2.42)], [0.45, 0.42, 0, 0.5, 0.55], 3)
    m.slab("Corpo", ROBO, lado, 2.9, plane="ZY", bevel=0.34, segments=2)
    with m.em((0, 0.62, -0.88), (TELA["tomba"], 0, 0)):  # a frente clara, deitada como a frente do corpo
        m.placa("Frente", STONE, 2.4, 2.9, 0.14, r=0.42, chanfro=0.1, passos=3)
        m.placa("Moldura", ROBO_ESCURO, 2.24, 1.42, 0.26, r=0.4, chanfro=0.12, passos=3, pos=(0, 0.76, 0))
        m.placa("Tela", TELA_COR, *TELA["tamanho"], 0.3, r=0.26, chanfro=0.04, passos=2, pos=(0, 0.76, 0))
        for s in (1, -1):  # o rosto que fica sem a imagem: dois olhos com a pálpebra caída para o meio
            m.chapa("Rosto", OLHO, [(s * x, 0.76 + y) for x, y in ((0.2, -0.3), (0.62, -0.3), (0.7, -0.2), (0.7, 0.3), (0.12, 0.08), (0.12, -0.2))], 0.3, 0.34, **NEON)
        boca_de_notas(m)
        for x, cor in ((-0.62, RED), (0, GOLD), (0.62, BILL)):
            m.cupula("Botao", cor, 0.17, 0.13, 10, 2, pos=(x, -1.21, -0.13))
    # a monocelha: a aba de aço em V, que faz a cara de bravo de qualquer distância
    m.sweep("Testa", ROBO_ESCURO, [(-1.5, 2.6, -0.84), (-1.24, 2.5, -0.94), (-0.6, 2.24, -1.06), (-0.14, 2.09, -1.1), (0.14, 2.09, -1.1), (0.6, 2.24, -1.06), (1.24, 2.5, -0.94), (1.5, 2.6, -0.84)],
            [0.1, 0.23, 0.29, 0.28, 0.28, 0.29, 0.23, 0.1], segments=8)
    for s in (1, -1):
        with m.em((s * 1.4, 0.62, 0), (0, -s * 90, 0)):
            m.cupula("Ombro", STEEL_DARK, 0.56, 0.3, 12, 2, **METAL)
    # a sirene na cabeça
    m.lathe("Testa", ROBO_ESCURO, [(0.5, 2.36), (0.46, 2.54), (0.36, 2.56)], segments=12)
    m.dome("Sirene", RED, 0.34, 0.44, pos=(0, 2.55, 0), segments=12, rings=3, **NEON)
    costas(m)
    m.pivot()
    return m


def boca_de_notas(m):
    """O sorriso de quem mastiga dinheiro: a boca aberta, cinco notas como dentes e uma que ficou para fora, como a língua."""
    def alto(x):
        return -0.16 + 0.1 * x * x

    xs = [0.94 * math.cos(math.pi * k / 8) for k in range(9)]
    baixo = [(x, alto(x) - 0.66 * math.sqrt(max(0.0, 1 - (x / 0.98) ** 2))) for x in xs]
    boca = baixo + [(x, alto(x) + 0.08) for x in (-0.9, -0.45, 0, 0.45, 0.9)]
    fora = [(1.1 * x, -0.44 + 1.2 * (y + 0.44)) for x, y in boca]
    m.linhas("Labio", STEEL_DARK, [[(x, y, -f) for x, y in line] for line, f in ((fora, 0.1), (fora, 0.24), (boca, 0.27), (boca, 0.15))], ciclo=True, para=(0, 0, -1), **METAL)
    m.linhas("Boca", INK, [[(x, y, -0.15) for x, y in boca]] * 2, ciclo=True, tampa=True, para=(0, 0, -1))
    for k, x in enumerate((-0.68, -0.34, 0, 0.34, 0.68)):
        with m.em((x, alto(x) + 0.05, -0.17), ((10, 18, 6, 14, 20)[k], 0, 12 * x)):
            h = (0.3, 0.36, 0.33, 0.38, 0.29)[k]
            m.linhas("Nota", BILL, [[(0.15, 0, 0), (-0.15, 0, 0)], [(0.15, -h, 0), (-0.15, -h, 0)]], para=(0, 0, -1))
            m.linhas("NotaClara", PALE, [[(0.08, -0.12, -0.02), (-0.08, -0.12, -0.02)], [(0.08, -h + 0.07, -0.02), (-0.08, -h + 0.07, -0.02)]], para=(0, 0, -1))
    # a língua: uma nota de verdade, com o meio claro
    lingua = [(-0.6, 0.12), (-0.62, 0.32), (-0.72, 0.5), (-0.92, 0.6), (-1.12, 0.58)]
    with m.em((0.24, 0, 0), (0, 0, 8)):
        m.linhas("Lingua", PALE, [[(0.13, y, -f - 0.02), (-0.13, y, -f - 0.02)] for y, f in lingua[1:4]], para=(0, 0, -1))
        volta = [(0.27, 0.04), (-0.27, 0.04), (-0.27, 0), (0.27, 0)]
        m.linhas("Lingua", BILL, [[(x, y, -f + d) for x, d in volta] for y, f in lingua], ciclo=True, tampa=True)


def costas(m):
    """Atrás: a portinha de quem conserta (com a roda de um cofre pequeno) e o rabo de tomada, enrolado como o do porco, com os três pinos."""
    with m.em((0, 1.0, 0.86), (0, 180, 0)):
        m.placa("Frente", STONE, 1.9, 1.9, 0.12, r=0.4, chanfro=0.09, passos=2)
        m.giro("Ouro", GOLD, [(0.52, 0.1), (0.5, 0.24), (0.34, 0.26), (0.32, 0.12)], 14, **METAL)
        m.cupula("Ouro", GOLD, 0.17, 0.16, 8, 2, pos=(0, 0, -0.1), **METAL)
        for k in range(3):
            with m.em((0, 0, -0.17)), m.raio(90 + 120 * k):
                m.linhas("Ouro", GOLD, [[(0.07, -0.04, -r), (0.05, 0.06, -r), (-0.05, 0.06, -r), (-0.07, -0.04, -r)] for r in (0.1, 0.4)], para=(0, 1, 0), **METAL)
    pts = [(0, -0.42, 0.72), (0, -0.44, 1.0)]
    pts += [(0.32 * math.sin(t), -0.34 + 0.32 * math.cos(t), 1.06 + 0.07 * k) for k, t in enumerate([0.95 * j + 2.6 for j in range(8)])]
    m.sweep("Rabo", INK, pts, 0.09, segments=6)
    a, b = Vector(pts[-2]), Vector(pts[-1])
    with m.quadro(Matrix.Translation(b) @ (b - a).to_track_quat("-Z", "Y").to_matrix().to_4x4()):
        m.giro("Tomada", STONE, [(0.1, -0.08), (0.2, 0), (0.3, 0.26), (0.28, 0.4), (0, 0.4)], 8)
        for x, y in ((-0.15, -0.05), (0, 0.08), (0.15, -0.05)):  # o do meio é o terra
            with m.em((x, y, 0)):
                m.giro("Ouro", GOLD, [(0.055, 0.38), (0.055, 0.68), (0, 0.72)], 5, **METAL)


def robo_base():
    m = veste("CofraoRoboBase", 230)
    m.box("Base", ROBO_ESCURO, (2.5, 0.66, 1.56), pos=(0, -0.13, 0), bevel=0.26, segments=2)
    a, b = 1.38, 0.9
    volta = lp.rounded_outline([(-a, -b), (a, -b), (a, b), (-a, b)], 0.42, 3)
    m.linhas("Cinta", GOLD, [[(x * k, y, z * k) for x, z in volta] for y, k in ((0.06, 0.9), (0.03, 1.0), (-0.2, 1.0), (-0.24, 0.9))], ciclo=True, **METAL)
    m.pivot()
    return m


def robo_braco():
    """A mola em volta do miolo escuro, igual no braço e no antebraço."""
    m = veste("CofraoRoboBraco", 290)
    m.sharp = math.radians(80)
    voltas, passos = 3, 7
    n = voltas * passos
    pts = [(0.3 * math.cos(2 * math.pi * k / passos), 0.62 - 1.2 * k / n, 0.3 * math.sin(2 * math.pi * k / passos)) for k in range(n + 1)]
    m.sweep("Mola", STEEL_LIGHT, pts, 0.105, segments=5, **METAL)
    m.lathe("Miolo", ROBO_ESCURO, [(0.14, 0.72), (0.2, 0.6), (0.2, -0.6), (0.14, -0.72)], segments=7)
    m.pivot()
    return m


def robo_mao():
    """A luva de lavar louça: o punho virado, três dedos gordos e o dedão para a frente."""
    m = veste("CofraoRoboMao", 330)
    with m.em(rot=(90, 0, 0)):
        m.giro("Luva", LUVA, [(0.34, -0.1), (0.42, 0.1), (0.54, 0.36), (0.55, 0.44), (0.46, 0.46), (0.4, 0.3)], 10)
    m.sphere("Luva", LUVA, 0.5, pos=(0, -0.24, 0), scale=(0.72, 0.8, 1.02), segments=8, rings=5)

    def dedo(pos, rot, r, h):
        with m.em(pos, rot):
            m.giro("Luva", LUVA, [(r * 0.92, 0), (r, h * 0.7), (r * 0.7, h * 0.95), (0, h)], 7)

    for z, abre in ((-0.33, 16), (0.02, 0), (0.36, -16)):
        dedo((0, -0.42, z), (-90 + abre, 0, 0), 0.19, 0.52)
    dedo((0, -0.16, -0.4), (-34, 0, 0), 0.18, 0.46)
    m.pivot()
    return m


def robo_perna():
    """A perna de borracha sanfonada, igual na coxa e na canela."""
    m = veste("CofraoRoboPerna", 150)
    with m.em(rot=(90, 0, 0)):
        m.giro("Perna", ROBO_ESCURO, [(0.36, -0.7), (0.46, -0.52), (0.36, -0.32), (0.47, -0.08), (0.36, 0.14), (0.47, 0.38), (0.36, 0.66)], 10)
    m.pivot()
    return m


def robo_pe():
    """Meia com chinelo."""
    m = veste("CofraoRoboPe", 310)
    with m.em((0, -0.15, -0.3), (90, 0, 0)):
        m.placa("Chinelo", CHINELO, 1.36, 2.3, 0.26, r=0.62, chanfro=0.07, passos=3)
    with m.em(rot=(90, 0, 0)):
        m.cupula("Meia", MEIA, 0.56, 0.62, 12, 3, pos=(0, -0.34, -0.1), escala=(1, 1.75, 1))
        m.giro("Meia", MEIA, [(0.53, 0.16), (0.53, 0.98), (0.47, 1.03), (0.3, 0.96)], 10)  # o cano, com as duas listras
        for f, cor in ((0.62, RED), (0.82, CHINELO)):
            m.giro("Listra", cor, [(0.552, f - 0.06), (0.552, f + 0.06)], 10)
    for s in (1, -1):
        m.sweep("Tira", TIRA, [(0, 0.56, -1.02), (s * 0.34, 0.64, -0.6), (s * 0.64, 0.12, 0.0)], 0.1, segments=5)
    m.pivot()
    return m


def build():
    return [porta(), parede(), robo_corpo(), robo_base(), robo_braco(), robo_mao(), robo_perna(), robo_pe()]


if __name__ == "__main__":
    lp.run(build)
