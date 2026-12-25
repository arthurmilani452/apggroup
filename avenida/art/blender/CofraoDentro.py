"""
CofraoDentro: o Banco Cofrão por dentro (a zona 6), com a porta do cofre e os robôs que guardam o saguão. O lado de fora é do Cofrao.py.
  CofraoSaguao     o saguão: piso de raios com a moeda do porco, colunas de moedas, lustre, os balcões do jabuti e da galinha, a fila e o banco de espera
  CofraoParede     a parede do cofre, com o aro de aço, as argolas em que as trancas entram e a parte parada da dobradiça
  CofraoPorta      a porta redonda: Disco (tudo que gira na dobradiça), Volante e Pino1 a Pino12 (as trancas)
  CofraoSala       o cofre: as paredes de gavetinhas (uma aberta, com o patinho; uma toca de rato), o tapete e as quatro luminárias
  CofraoMontanha   a montanha do fundo, em quatro camadas: Monte1 (embaixo) a Monte4 (o porco de ouro no alto)
  CofraoPilhaNota, CofraoPilhaMoeda, CofraoPilhaOuro   o que se pega, em três camadas: some de Monte3 (com o brilho) para Monte1
  CofraoFuradeira  o tatuzão de aço: Broca e Ponteiro (o do calor)
  CofraoRelogio    o relógio do cofre: Ponteiro
  CofraoTubo       o cano de vidro, da cabine no canto do cofre até a boca na fachada
  CofraoRobo...    as seis peças do robô, soldadas nos membros do R15 (VESTE)

Todos usam o quadro do prédio: a origem no meio da porta da rua, no piso; X para a direita, Y para cima, a frente em -Z. A Pivot do que é prédio fica
nessa origem (cada coisa é desenhada no lugar dela); a da porta, no eixo da dobradiça, no piso, com a porta FECHADA; a da furadeira e das pilhas, no
meio, no piso; a do relógio, no meio do mostrador; a das peças do robô, no meio do membro.

O que se mexe (spin_axes e slide_axes do models.json; o ângulo é o da regra da mão direita em volta do eixo):
  porta      Disco    gira na dobradiça: -110 graus em volta de +Y abre para o saguão. O Volante e os Pinos vão junto com ele.
             Volante  gira no centro da porta.
             Pino1..  deslizam CURSO studs para o centro. Contam no sentido do relógio para quem está no saguão, do alto: 1 é o primeiro depois do
                      meio-dia. Recolhidos, ficam para dentro da beirada do disco: só então a porta pode girar. Aberta, ela varre um círculo de raio
                      16,6 em volta da dobradiça: nada do saguão pode ficar ali.
  furadeira  Broca    gira no eixo dela (+Z, para a porta). Com a Pivot em (0, 0, 27), sem girar, a ponta encosta na chapa.
             Ponteiro desenhado no frio; 240 graus depois é o fim do vermelho.
  relógio    Ponteiro desenhado no meio-dia. O eixo é -Z: o sentido do relógio, para quem está no cofre, é o ângulo NEGATIVO.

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

PORTA_TRIS, PAREDE_TRIS, TUBO_TRIS, FURADEIRA_TRIS, PILHA_TRIS, RELOGIO_TRIS, SALA_TRIS, MONTANHA_TRIS, SAGUAO_TRIS = 5000, 3000, 3000, 2500, 500, 1500, 8000, 2400, 10000

c = lp.rgb
NEON, METAL, GLASS, MARBLE = (dict(material=k) for k in ("Neon", "Metal", "Glass", "Marble"))
STEEL, STEEL_DARK, STEEL_LIGHT = c(176, 186, 200), c(92, 102, 120), c(208, 216, 228)
GOLD, GOLD_DARK, GOLD_LIGHT, BRILHO = c(255, 196, 64), c(214, 146, 36), c(255, 224, 120), c(255, 246, 200)
STONE, NAVY, BLUE, PINK, BILL, BILL_LIGHT = c(242, 235, 220), c(26, 40, 82), c(96, 170, 235), c(255, 150, 170), c(88, 176, 104), c(128, 206, 136)
WHITE, INK, RED, PINK_DARK, PINK_LIGHT, PALE = c(250, 248, 242), c(30, 28, 40), c(228, 52, 56), c(206, 78, 112), c(255, 178, 192), c(206, 246, 190)
# a pedra e o tapete da fachada (Cofrao.py), para os tons casarem na quina
PEDRA, PEDRA_CLARA, PEDRA_ESCURA, TAPETE = c(230, 211, 176), c(242, 228, 198), c(212, 190, 152), c(198, 44, 66)
MADEIRA, COBRE = c(150, 92, 58), c(236, 164, 48)
VIDRO = c(176, 226, 248)  # como o das lojas: o jogo deixa transparente o que tem o rótulo Vidro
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

    def arco(self, label, color, r0, r1, a0, a1, f, passos=5, **mat):
        """A faixa pintada entre dois raios, na frente de um mostrador."""
        ang = [math.radians(a0 + (a1 - a0) * k / passos) for k in range(passos + 1)]
        self.linhas(label, color, [[(r * math.cos(a), r * math.sin(a), -f) for a in ang] for r in (r0, r1)], para=(0, 0, -1), **mat)

    def brilho(self, label, pos, s):
        """A fagulha de seis pontas (24 triângulos), encostada numa quina: é ela que chama a mão."""
        o, polys = Vector(pos), []
        for axis in range(3):
            for side in (1, -1):
                tip = Vector([side * s if k == axis else 0.0 for k in range(3)])
                u, v = [k for k in range(3) if k != axis]
                ring = []
                for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
                    q = [0.0, 0.0, 0.0]
                    q[axis], q[u], q[v] = side * 0.15 * s, a * 0.15 * s, b * 0.15 * s
                    ring.append(Vector(q))
                polys += [[o + tip, o + ring[k], o + ring[(k + 1) % 4]] for k in range(4)]
        self.cru(label, BRILHO, polys, lambda q: q - o, **NEON)

    def maco(self, label, pos, giro=0.0, w=1.5, d=0.84, h=0.44):
        """O maço de notas (52 triângulos): os lados claros, das notas empilhadas, a de cima verde e a cinta de papel. pos: o meio do fundo."""
        a, b = w / 2, d / 2

        def volta(k):
            r = 0.1
            return [(-a + r, -b * k), (-a * k, -b + r), (-a * k, b - r), (-a + r, b * k), (a - r, b * k), (a * k, b - r), (a * k, -b + r), (a - r, -b * k)]

        with self.em(pos, (0, giro, 0)):
            self.linhas(label, PALE, [[(x, y, z) for x, z in volta(0.96)] for y in (0, h - 0.09)], ciclo=True)
            self.linhas(label, BILL, [[(x, y, z) for x, z in volta(k)] for y, k in ((h - 0.1, 1.0), (h, 0.93))], ciclo=True, tampa=True)
            self.linhas(label, WHITE, [[(x, y, z) for x in (0.2, -0.2)] for y, z in ((0, -b - 0.03), (h + 0.02, -b - 0.03), (h + 0.02, b + 0.03), (0, b + 0.03))], vivo=(1, 2))
            for s in (1, -1):
                self.linhas(label, PALE, [[(s * 0.5 * a + s * 0.12 * w * u, h + 0.012, 0.3 * d * v) for u in (1, -1)] for v in (1, -1)], para=(0, 1, 0))

    def barra_ouro(self, label, pos, giro=0.0, w=1.7, d=0.68, h=0.5, cai=0.0):
        """O lingote gordinho de quina redonda (38 triângulos). pos: o meio do fundo."""
        def volta(kw, kd):
            a, b, r = w / 2 * kw, d / 2 * kd, 0.12
            return [(-a + r, -b), (-a, -b + r), (-a, b - r), (-a + r, b), (a - r, b), (a, b - r), (a, -b + r), (a - r, -b)]

        with self.em(pos, (0, giro, cai)):
            self.linhas(label, GOLD, [[(x, y, z) for x, z in volta(*k)] for y, k in ((0, (1, 1)), (h * 0.82, (0.9, 0.78)))], ciclo=True, **METAL)
            self.linhas(label, GOLD_LIGHT, [[(x, y, z) for x, z in volta(*k)] for y, k in ((h * 0.82, (0.9, 0.78)), (h, (0.8, 0.6)))], ciclo=True, tampa=True, vivo=(1,), **METAL)

    def moedao(self, label, pos, rot=(0, 0, 0), r=0.6, h=0.2, n=9):
        """A moeda gorda, deitada (31 triângulos): a borda, a face e o rebaixo mais escuro. pos: o meio do fundo, que não se desenha."""
        with self.em(pos, rot), self.em(rot=(90, 0, 0)):
            self.giro(label, GOLD, [(r, 0), (r, h), (0, h)], n, **METAL)
            self.linhas(label, GOLD_DARK, [[(0.64 * r * math.cos(2 * math.pi * k / n), 0.64 * r * math.sin(2 * math.pi * k / n), -h - 0.014) for k in range(n)]] * 2, ciclo=True,
                        tampa=True, para=(0, 0, -1), **METAL)

    def almofada(self, label, color, w, h, alto, r=0.35, chanfro=0.17, pos=(0, 0, 0), rot=(0, 0, 0), passos=1, **mat):
        """A frente de gaveta (22 triângulos; 34 com passos=2, de canto mais redondo): a beirada em rampa; o fundo não se desenha."""
        def volta(a, b, r):
            return [(sx * (a - r) + r * math.cos(math.radians(g - 90 * k / passos)), sy * (b - r) + r * math.sin(math.radians(g - 90 * k / passos)))
                    for sx, sy, g in ((-1, -1, 270), (-1, 1, 180), (1, 1, 90), (1, -1, 0)) for k in range(passos + 1)]

        a, b = w / 2, h / 2
        with self.em(pos, rot):
            self.linhas(label, color, [[(x, y, -z) for x, y in line] for line, z in ((volta(a, b, r), 0), (volta(a - chanfro, b - chanfro, r * 0.8), alto))], ciclo=True, tampa=True,
                        vivo=(1,), **mat)

    def concha(self, label, color, pos, w=1.0, **mat):
        """O puxador de concha (10 triângulos), com a boca para baixo."""
        a = w / 2
        perfil = [(0.18, 0.0), (0.18, 0.2), (0.02, 0.34), (-0.16, 0.34)]
        with self.em(pos):
            self.linhas(label, color, [[(x * (1 if k < 2 else 0.9), y, -z) for k, (y, z) in enumerate(perfil)] for x in (-a, a)], para=(0, 0.4, -1), **mat)
            for s in (1, -1):
                self.linhas(label, color, [[(s * a * (1 if k < 2 else 0.9), y, -z) for k, (y, z) in enumerate(perfil)]] * 2, ciclo=True, tampa=True, para=(s, 0, 0), **mat)

    def numero(self, label, color, texto, alto, pos, relevo=0.12, **mat):
        """Um número de cofre, em relevo, com os algarismos desenhados aqui (1 e 7: os dois que ladrão mais gosta)."""
        u = alto / 6
        largo = {"1": 2.6, "7": 4.0}
        total = sum(largo[k] for k in texto) + 0.9 * (len(texto) - 1)
        x0 = total / 2  # quem olha tem o X para a esquerda
        with self.em(pos):
            for k in texto:
                pts = {"1": [(0.2, 4.4), (1.3, 6), (2.6, 6), (2.6, 0), (1.2, 0), (1.2, 4.2), (0.8, 3.8)],
                       "7": [(0, 6), (4, 6), (4, 4.8), (2.2, 0), (0.7, 0), (2.4, 4.7), (0, 4.7)]}[k]
                self.chapa(label, color, [((x0 - x) * u, (y - 3) * u) for x, y in pts], 0, relevo, **mat)
                x0 -= largo[k] + 0.9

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
PE = 0.13  # a folga do pé da porta com o piso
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
    """O pé do disco: fecha o vão reto da soleira e passa rente por cima do tapete e do aro da moeda do piso (0,1)."""
    w, y0 = 3.86, PE - MEIO[1]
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
    for quina in ((-x1, y1), (x1, y1)):  # o ponto mais perto de cada quina de cima vai para ela: a parede fecha no canto da sala
        perto = min(range(len(out)), key=lambda k: math.dist(out[k], quina))
        out[perto] = quina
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


COFRE, COFRE_CLARO, COFRE_ESCURO = c(134, 150, 182), c(172, 186, 212), c(62, 72, 98)  # o aço azulado do lado de dentro do cofre


def porco_da_parede(m):
    """O porco do banco na chave do aro, de olho em quem entra."""
    with m.em((0, 17.7, -0.36)):
        m.cupula("Porco", PINK, 1.34, 0.95, 16, 3, escala=(1.16, 1, 1))
        with m.em((0, -0.24, -0.72)):
            m.giro("Porco", PINK_LIGHT, [(0.6, 0), (0.62, 0.3), (0.5, 0.42), (0, 0.42)], 14)
            for x in (-0.2, 0.2):
                m.chapa("Focinho", PINK_DARK, [(x + 0.09 * math.cos(math.pi * k / 3), 0.17 * math.sin(math.pi * k / 3)) for k in range(6)], 0.4, 0.45)
        for s in (1, -1):
            m.cupula("Olho", INK, 0.2, 0.16, 8, 2, pos=(s * 0.64, 0.34, -0.78))
            m.linhas("Porco", PINK_LIGHT, [[(s * x, y, -f) for x, y, f in line] for line in (((1.5, 1.7, 0.5), (1.5, 1.7, 0.5)), ((1.42, 0.86, 0.56), (0.7, 1.32, 0.66)), ((1.26, 0.6, 0.2), (0.5, 1.2, 0.2)))],
                     para=(0, 0, -1))
            m.linhas("Porco", PINK_LIGHT, [[(s * x, y, -f) for x, y, f in line] for line in (((1.5, 1.7, 0.5), (1.5, 1.7, 0.5)), ((1.42, 0.86, 0.5), (0.7, 1.32, 0.6)))], para=(0, 0, 1))


def parede():
    m = Peca("CofraoParede", PAREDE_TRIS, (-0.5, 0.25, -1.0))
    with m.em((0, 0, 30)):
        def aro(label, color, perfil, **mat):
            m.linhas(label, color, [[(x, y, -f) for x, y in boca(r)] for r, f in perfil], **mat)

        # a parede: o fundo azul com o vão, e um sol de raios em relevo que aponta para a porta
        m.linhas("Parede", NAVY, [[(x, y, 0) for x, y in boca(9.5)], [(x, y, 0) for x, y in na_borda(boca(9.5), 26, 0, 20)]])
        for k, a in enumerate(range(-28, 209, 16)):
            raio_de_sol(m, a - 6.2, a + 6.2, RAIO_CLARO if k % 2 else RAIO_ESCURO)
        for x0, x1, y0, y1, f, cor in ((-26, 26, 18.7, 20, 0.6, PEDRA_CLARA), (-26, 26, 18.3, 18.7, 0.4, GOLD), (-26, -6.2, 0, 1, 0.34, PEDRA_CLARA), (6.2, 26, 0, 1, 0.34, PEDRA_CLARA)):  # a cornija e o rodapé
            m.box("Friso", cor, (x1 - x0, y1 - y0, f), pos=((x0 + x1) / 2, (y0 + y1) / 2, -f / 2), bevel=0.14, **(METAL if cor == GOLD else {}))
        # o aro: a garganta, o assento da porta e a moldura de aço escuro com o fio de ouro
        aro("Garganta", STEEL, [(7.25, -4.0), (7.0, -3.8), (7.0, -0.2), (7.14, 0.0), (7.9, 0.0)], **METAL)
        aro("Aro", STEEL_DARK, [(7.9, 0.0), (7.95, 0.26), (8.1, 0.38), (9.24, 0.38), (9.5, 0.24)], **METAL)
        aro("Fio", GOLD, [(9.5, 0.24), (9.6, 0.34), (9.86, 0.34), (10.0, 0.0)], **METAL)
        with m.em((0, 8, 0)):
            for a in PINOS:
                if a % 360 in (15, 345, 255, 285):
                    continue  # duas entram na dobradiça (a argola ali barrava a porta) e duas na soleira
                with m.raio(a):  # a argola em que a tranca entra
                    arco = [(0.86, 0.3), (0.86, 1.05), (0.6, 1.55), (0.0, 1.78), (-0.6, 1.55), (-0.86, 1.05), (-0.86, 0.3)]
                    m.prism("Argola", STEEL_LIGHT, arco, 0.62, pos=(0, 0, -8.42), plane="XY", bevel=0.13, **METAL)
            for a in range(30, 360, 30):
                if a not in (30, 330, 240, 270, 300):
                    m.parafuso("Rebite", GOLD, (8.7 * math.cos(math.radians(a)), 8.7 * math.sin(math.radians(a)), -0.36), r=0.36, h=0.26, n=7, **METAL)
        # do lado de dentro do cofre: a chapa e o aro de ouro em volta do vão
        dentro = boca(7.25)
        m.linhas("Fundo", COFRE_ESCURO, [[(x, y, 4) for x, y in line] for line in (dentro, na_borda(dentro, 20, 0, 16))], para=(0, 0, 1), **METAL)
        m.linhas("Fio", GOLD, [[(x, y, 4 + f) for x, y in boca(r)] for r, f in ((7.25, 0), (7.35, 0.3), (7.85, 0.3), (8.0, 0))], para=(0, 0, 1), **METAL)
        # a soleira: a chapa que fecha o piso do vão, com os dois furos em que as trancas de baixo entram
        m.box("Aro", STEEL_DARK, (7.0, 0.3, 5.4), pos=(0, -0.11, 1.6), bevel=0.05, **METAL)
        for a in (255, 285):
            m.disco("Furo", INK, (PONTA * math.cos(math.radians(a)), 0.05, -PINO_F), 0.62, n=10)
        porco_da_parede(m)
        # a parte parada da dobradiça: o miolo, o pino e as duas bolas das pontas
        with m.em((EIXO[0], MEIO[1], 0)):
            m.lathe("Aro", STEEL, [(0.6, -2.5), (0.76, -2.36), (0.76, 2.36), (0.6, 2.5)], segments=12, **METAL)
            for s in (1, -1):
                m.dome("Rebite", GOLD, 0.8, 0.7, pos=(0, s * (ALCA + 1.16), 0), rot=(0, 0, 0 if s > 0 else 180), segments=12, rings=3, **METAL)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# o cofre por dentro
# ---------------------------------------------------------------------------

LUZ = c(255, 214, 140)  # o vidro das quatro luminárias: é debaixo delas que ficam as poças de luz
LUMINARIAS = [(x, 11.4, z) for x in (-9.5, 9.5) for z in (42.0, 55.0)]  # a boca de cada uma, no quadro do prédio
PISO = c(66, 76, 106)
POCA = ((1.25, c(196, 158, 98)), (2.35, c(142, 122, 98)), (3.3, c(98, 96, 108)))  # a poça de luz no piso, pintada: do meio para fora
# as quatro paredes por dentro: o meio dela no piso, quanto gira para a frente (-Z) olhar para dentro, e a meia largura
FUNDO, DIREITA, ESQUERDA, ENTRADA = ((0, 0, 64), 0, 20), ((-20, 0, 49), -90, 15), ((20, 0, 49), 90, 15), ((0, 0, 34), 180, 20)
GAVETA_Y, GAVETA_H, FILEIRAS = 1.4, 3.0, 4  # onde começa a primeira fileira, a altura e quantas são


def sala():
    """O cofre por dentro: as paredes de gavetas de aço com puxador de latão e número em relevo, uma aberta com o patinho mascarado, o tapete vermelho
    até a montanha, as quatro luminárias e o buraco do rato. O teto e as paredes são escuros de propósito: quem acende a sala é a poça de luz."""
    m = Peca("CofraoSala", SALA_TRIS, (0.3, 0.5, -1.0))
    # piso, tapete e as quatro rodas em que a luz cai
    m.cru("Piso", PISO, [[(-20, 0, 34), (-20, 0, 64), (20, 0, 64), (20, 0, 34)]], (0, 1, 0))
    with m.em((0, 0, 45.6), (90, 0, 0)):
        m.almofada("Ouro", GOLD, 6.4, 22.4, 0.05, r=0.7, chanfro=0.06, **METAL)
        m.almofada("Tapete", TAPETE, 5.6, 21.6, 0.09, r=0.6, chanfro=0.05)
    for x, _, z in LUMINARIAS:
        m.anel("Ouro", GOLD, (x, 0.04, z), 3.3, 3.6, n=22, **METAL)
        r0 = 0.0
        for k, (r, cor) in enumerate(POCA):
            if k == 0:
                m.disco("Poca", cor, (x, 0.04, z), r, n=22)
            else:
                m.anel("Poca", cor, (x, 0.04, z), r0, r, n=22)
            r0 = r
        luminaria(m, (x, z))
    # teto: escuro, com vigas e a roda dentada do banco no meio
    m.cru("Teto", NAVY, [[(-20, 16, 34), (-20, 16, 64), (20, 16, 64), (20, 16, 34)]], (0, -1, 0))
    for z in (36.6, 48.5, 60.4):
        m.linhas("Viga", COFRE_ESCURO, [[(x, y, z + d) for y, d in ((16, -0.7), (15.2, -0.6), (15.0, -0.4), (15.0, 0.4), (15.2, 0.6), (16, 0.7))] for x in (-20, 20)], para=(0, -1, 0), **METAL)
    for parede_, vazias, juntas in ((FUNDO, {(4, 3), (3, 0), (4, 0), (5, 0), (4, 1)}, ()), (DIREITA, {PATO_EM}, ((4, 1),)), (ESQUERDA, (), ((3, 1),)),
                                    (ENTRADA, {(k, r) for k in range(2, 7) for r in range(FILEIRAS)}, ())):
        paredao(m, parede_, vazias, juntas)
    for x, z, a in ((20, 64, 180), (-20, 64, 270), (-20, 34, 0), (20, 34, 90)):  # as quinas, redondas
        ang = [math.radians(a + 22.5 * k) for k in range(5)]
        for cor, r, y0, y1 in ((COFRE_ESCURO, 1.3, 0, 16), (GOLD, 1.45, 1.1, 1.5), (GOLD, 1.45, 13.3, 13.7)):
            m.linhas("Quina" if r < 1.4 else "Ouro", cor, [[(x + r * math.cos(t), y, z + r * math.sin(t)) for t in ang] for y in (y0, y1)], para=(1 if x < 0 else -1, 0, 1 if z < 49 else -1), **METAL)
    gaveta_do_pato(m)
    toca_do_rato(m)
    m.pivot()
    return m


PATO_EM = (2, 1)  # (coluna, fileira) da gaveta aberta, na parede da direita de quem entra
# os números em relevo: (a parede: 0 fundo, 1 direita, 2 esquerda, 3 entrada; a coluna; a fileira)
NUMEROS = {(0, 1, 2): "71", (0, 7, 2): "17", (0, 2, 3): "1", (0, 6, 3): "77", (0, 0, 1): "7", (1, 0, 2): "17", (1, 3, 3): "11", (1, 6, 2): "7", (2, 5, 2): "71", (2, 6, 3): "7",
           (2, 1, 3): "111", (2, 2, 2): "1", (3, 0, 2): "7", (3, 8, 2): "1"}


def luminaria(m, onde):
    """O prato de latão pendurado, com o vidro aceso virado para baixo."""
    x, z = onde
    m.sweep("Fio", INK, [(x, 16, z), (x, 12.9, z)], 0.07, segments=4)
    m.lathe("Ouro", GOLD, [(1.78, 11.36), (1.74, 11.6), (1.16, 12.4), (0.4, 12.8), (0.22, 13.1), (0, 13.16)], pos=(x, 0, z), segments=14, **METAL)
    m.disco("Luz", LUZ, (x, 11.44, z), 1.62, n=14, toward=(0, -1, 0), **NEON)


def paredao(m, parede_, vazias, juntas):
    """Uma parede de gavetas: a chapa escura do fundo, o rodapé, a cornija e as frentes; `juntas` são as portas de 2 x 2 (coluna, fileira de baixo)."""
    pos, giro, meia = parede_
    colunas = 9 if meia == 20 else 7
    util = 2 * meia - 2.0
    w = util / colunas
    lado = {FUNDO[1]: 0, DIREITA[1]: 1, ESQUERDA[1]: 2, ENTRADA[1]: 3}[giro]
    with m.em(pos, (0, giro, 0)):
        if parede_ is not ENTRADA:  # a parede da porta é do CofraoParede
            m.linhas("Viga", COFRE_ESCURO, [[(x, y, 0) for y in (0, 16)] for x in (-meia, meia)], para=(0, 0, -1), **METAL)
        trechos = [(-meia, meia)] if parede_ is not ENTRADA else [(-meia, -8.2), (8.2, meia)]
        for x0, x1 in trechos:
            m.linhas("Rodape", NAVY, [[(x, y, -f) for y, f in ((0, 0.62), (0.95, 0.62), (1.12, 0.45), (1.2, 0))] for x in (x0, x1)], para=(0, 0.3, -1))
            m.linhas("Ouro", GOLD, [[(x, y, -f) for y, f in ((0.92, 0.6), (1.0, 0.74), (1.14, 0.74), (1.22, 0.5))] for x in (x0, x1)], para=(0, 0, -1), **METAL)
        for x0, x1 in [(-meia, meia)]:
            m.linhas("Viga", COFRE_ESCURO, [[(x, y, -f) for y, f in ((13.5, 0), (13.7, 0.7), (14.6, 0.9), (16, 1.6))] for x in (x0, x1)], para=(0, -0.3, -1), **METAL)
            m.linhas("Ouro", GOLD, [[(x, y, -f) for y, f in ((13.44, 0.4), (13.5, 0.8), (13.66, 0.86), (13.76, 0.7))] for x in (x0, x1)], para=(0, 0, -1), **METAL)
        grandes = {(k + a, r + b) for k, r in juntas for a in (0, 1) for b in (0, 1)}
        for k in range(colunas):
            for r in range(FILEIRAS):
                if (k, r) in vazias or (k, r) in grandes:
                    continue
                x, y = -util / 2 + (k + 0.5) * w, GAVETA_Y + (r + 0.5) * GAVETA_H
                semente = (7 * k + 11 * r + 5 * lado + k * r) % 13
                cor = COFRE_CLARO if semente in (2, 5, 9) else GOLD if semente == 7 else COFRE
                m.almofada("Gaveta", cor, w - 0.26, GAVETA_H - 0.26, 0.36, r=0.55, chanfro=0.2, pos=(x, y, 0), passos=2, **METAL)
                m.concha("Puxador", GOLD if cor != GOLD else STEEL_DARK, (x, y - 0.5, -0.34), w=1.3, **METAL)
                if (lado, k, r) in NUMEROS:
                    m.numero("Numero", GOLD_LIGHT if cor != GOLD else INK, NUMEROS[lado, k, r], 1.0, (x, y + 0.52, -0.34), **(METAL if cor != GOLD else {}))
        for k, r in juntas:
            cofrinho(m, (-util / 2 + (k + 1) * w, GAVETA_Y + (r + 1) * GAVETA_H, 0), 2 * w - 0.24, 2 * GAVETA_H - 0.24)


def cofrinho(m, pos, w, h):
    """O cofre dentro do cofre: a porta de 2 x 2, com o volante de três braços e o número 171."""
    with m.em(pos):
        m.almofada("Gaveta", COFRE_CLARO, w, h, 0.42, r=0.8, chanfro=0.26, passos=3, **METAL)
        m.giro("Ouro", GOLD, [(1.72, 0.38), (1.66, 0.62), (1.42, 0.62), (1.36, 0.42)], 20, **METAL)
        m.giro("Viga", COFRE_ESCURO, [(1.36, 0.44), (0, 0.44)], 20, **METAL)
        m.torus("Ouro", GOLD, 0.86, 0.13, pos=(0, 0, -0.86), rot=(90, 0, 0), segments=14, tube_segments=5, **METAL)
        m.giro("Ouro", GOLD, [(0.24, 0.42), (0.24, 0.9), (0, 1.02)], 8, **METAL)
        for k in range(3):
            with m.em((0, 0, -0.84)), m.raio(90 + 120 * k):
                m.giro("Ouro", GOLD, [(0.1, 0.1), (0.09, 0.86)], 5, **METAL)
        m.numero("Numero", GOLD_LIGHT, "171", 0.9, (-w / 2 + 1.45, h / 2 - 0.95, -0.38), **METAL)


def pato(m, pos, giro, k=1.0):
    """O patinho de borracha, com a máscara de ladrão."""
    with m.em(pos, (0, giro, 0), scale=(k, k, k)):
        m.sphere("Pato", PATO, 0.8, pos=(0, 0.5, 0.16), scale=(0.92, 0.72, 1.14), segments=10, rings=6)
        m.cru("Pato", PATO, [[(-0.3, 0.7, 0.84), (0.3, 0.7, 0.84), (0, 1.08, 1.26)], [(-0.3, 0.7, 0.84), (0, 1.08, 1.26), (0, 0.5, 1.04)], [(0.3, 0.7, 0.84), (0, 1.08, 1.26), (0, 0.5, 1.04)]],
              lambda q: q - Vector((0, 0.74, 0.86)))
        m.sphere("Pato", PATO, 0.56, pos=(0, 1.34, -0.34), segments=10, rings=6)
        with m.em((0, 1.42, -0.34), (90, 0, 0)):
            m.giro("Preto", INK, [(0.55, -0.12), (0.585, -0.1), (0.585, 0.12), (0.54, 0.14)], 12)
        for s in (1, -1):
            with m.em((0, 1.42, -0.34), (0, s * 24, 0)):
                m.cupula("Branco", WHITE, 0.13, 0.08, 8, 1, pos=(0, 0, -0.56))
                m.cupula("Preto", INK, 0.06, 0.03, 6, 1, pos=(0, 0, -0.63))
        with m.em((0, 1.18, -0.82), scale=(1.5, 0.72, 1)):
            m.giro("Bico", BICO, [(0.2, -0.06), (0.21, 0.14), (0.12, 0.34), (0, 0.38)], 8)


PATO, BICO = c(255, 220, 40), c(255, 128, 32)


def gaveta_do_pato(m):
    """A gaveta aberta na altura dos olhos, à direita de quem entra: cheia de moeda e com o patinho tomando banho."""
    pos, giro, meia = DIREITA
    w = (2 * meia - 2.0) / 7
    x, y, sai = -(2 * meia - 2.0) / 2 + (PATO_EM[0] + 0.5) * w, GAVETA_Y + (PATO_EM[1] + 0.5) * GAVETA_H, 3.1
    a, b = w / 2 - 0.2, GAVETA_H / 2 - 0.2
    with m.em(pos, (0, giro, 0)), m.em((x, y, 0)):
        m.linhas("Buraco", INK, [[(u, v, -0.02) for u in (-a, a)] for v in (-b, b)], para=(0, 0, -1))
        with m.em((0, 0, -sai)):
            m.almofada("Gaveta", GOLD, w - 0.26, GAVETA_H - 0.26, 0.36, r=0.55, chanfro=0.2, passos=2, **METAL)
            m.concha("Puxador", STEEL_DARK, (0, -0.5, -0.34), w=1.3, **METAL)
            m.numero("Preto", INK, "17", 1.0, (0, 0.52, -0.34))
            m.linhas("Gaveta", GOLD, [[(u, v, 0) for u in (-w / 2 + 0.12, w / 2 - 0.12)] for v in (-GAVETA_H / 2 + 0.12, GAVETA_H / 2 - 0.12)], para=(0, 0, 1), **METAL)
        alto = 0.6  # os lados são mais baixos que a frente
        for s in (1, -1):
            m.cru("Lado", COFRE_CLARO, [[(s * a, -b, 0), (s * a, alto, 0), (s * a, alto, -sai), (s * a, -b, -sai)]], (s, 0, 0), **METAL)
            m.cru("Lado", COFRE_CLARO, [[(s * a, alto, 0), (s * (a - 0.16), alto, 0), (s * (a - 0.16), alto, -sai), (s * a, alto, -sai)]], (0, 1, 0), **METAL)
            m.cru("Lado", COFRE_CLARO, [[(s * (a - 0.16), -b, 0), (s * (a - 0.16), alto, 0), (s * (a - 0.16), alto, -sai), (s * (a - 0.16), -b, -sai)]], (-s, 0, 0), **METAL)
        m.cru("Lado", COFRE_CLARO, [[(-a, -b, 0), (a, -b, 0), (a, -b, -sai), (-a, -b, -sai)]], (0, -1, 0), **METAL)
        m.cru("Ouro", GOLD, [[(-a + 0.16, 0.3, 0), (a - 0.16, 0.3, 0), (a - 0.16, 0.3, -sai), (-a + 0.16, 0.3, -sai)]], (0, 1, 0), **METAL)
        for u, z, tilt in ((-1.25, -0.6, 14), (1.25, -0.9, -18), (-1.28, -2.3, 20), (1.2, -2.45, -12)):
            m.moedao("Ouro", (u, 0.24, z), (tilt, 0, tilt), r=0.46, h=0.16, n=8)
        pato(m, (0, 0.06, -1.6), 24, 1.12)


def toca_do_rato(m):
    """No rodapé do fundo, à esquerda de quem entra: a toca, dois olhos acesos e a moeda que o rato já separou."""
    with m.em((12.4, 0, 63.36)):
        arco_ = [(0.62, 0.04), (0.62, 0.42), (0.44, 0.72), (0.0, 0.86), (-0.44, 0.72), (-0.62, 0.42), (-0.62, 0.04)]
        m.linhas("Preto", INK, [[(x, y, -0.04) for x, y in arco_]] * 2, ciclo=True, tampa=True, para=(0, 0, -1))
        for s in (1, -1):
            m.cupula("Olho", BRILHO, 0.1, 0.05, 6, 1, pos=(s * 0.18, 0.46, -0.05), **NEON)
        m.cupula("Rosa", PINK, 0.08, 0.08, 6, 1, pos=(0, 0.3, -0.06))
        m.moedao("Ouro", (-0.86, 0.0, -0.5), (6, 0, 4), r=0.4, h=0.14, n=9)


def montanha():
    """A montanha do fundo do cofre, em quatro partes que somem de cima para baixo conforme o roubo (Monte4 a Monte1): o rei porco de ouro, o alto, o
    meio e a base. No quadro do prédio, encostada na parede do fundo, embaixo do relógio."""
    m = Peca("CofraoMontanha", MONTANHA_TRIS, (-0.4, 0.45, -1.0))
    for k in range(1, 5):
        m.separate(f"Monte{k}")
    with m.em((0, 0, 61.6)):
        def morro(label, r, h, y, n, fundo=0.62, x=0):
            m.dome(label, GOLD_DARK, r, h, pos=(x, y, 0), scale=(1, 1, fundo), segments=n, rings=3, **METAL)

        def em_volta(label, r, y, itens, fundo=0.62, x=0):
            for tipo, a, sobe, giro, tomba in itens:
                t = math.radians(a)
                pos = (x + r * math.cos(t), y + sobe, -fundo * r * math.sin(t))
                if tipo == "m":
                    with m.em(pos, (0, a, 0)):
                        m.moedao(label, (0, 0, 0), (0, giro, -tomba), r=0.62, h=0.2)
                elif tipo == "n":
                    with m.em(pos, (tomba, giro, 0)):
                        m.maco(label, (0, 0, 0), 0, w=1.8, d=1.0, h=0.52)
                else:
                    with m.em(pos, (tomba, giro, 0)):
                        m.barra_ouro(label, (0, 0, 0), 0, w=1.9, d=0.76, h=0.56)

        morro("Monte1", 5.8, 2.1, 0, 18, x=0.3)  # a base fica entre as duas pilhas de ouro de pegar, em x = -7 e x = 8
        em_volta("Monte1", 5.5, 0, (("n", 34, 0, 20, 0), ("n", 62, 0, -8, 0), ("b", 98, 0, 4, 0), ("n", 128, 0, 14, 0), ("m", 48, 0.1, 0, 14), ("m", 80, 0.05, 0, 20), ("m", 114, 0.1, 0, 12),
                                    ("m", 146, 0.1, 0, 22), ("m", 14, 0.1, 0, 18)), x=0.3)
        em_volta("Monte1", 4.7, 1.0, (("m", 40, 0, 0, 30), ("m", 66, 0.1, 0, 34), ("m", 92, 0.05, 0, 30), ("m", 122, 0.1, 0, 34), ("m", 150, 0, 0, 30)))
        morro("Monte2", 4.4, 2.0, 1.5, 15)
        em_volta("Monte2", 3.9, 1.9, (("b", 46, 0, 40, 0), ("n", 80, 0, 6, 0), ("n", 112, 0, -14, 0), ("b", 140, 0, -38, 0), ("m", 62, 0.5, 0, 34), ("m", 96, 0.6, 0, 30), ("m", 128, 0.5, 0, 36),
                                      ("m", 20, 0.1, 0, 26), ("m", 160, 0.1, 0, 26)))
        morro("Monte3", 2.5, 1.7, 3.2, 12, 0.7)
        em_volta("Monte3", 2.1, 3.5, (("n", 60, 0, 24, 0), ("n", 122, 0, -20, 0), ("m", 90, 0.4, 0, 34), ("m", 28, 0.2, 0, 30), ("m", 152, 0.2, 0, 30)), 0.7)
        rei_porco(m, "Monte4", (0, 4.7, -0.1))
    m.pivot()
    return m


def rei_porco(m, label, pos):
    """O cofrinho de ouro, de máscara e coroa."""
    with m.em(pos):
        m.sphere(label, GOLD, 1.3, pos=(0, 1.3, 0.1), scale=(1.08, 0.94, 1.16), segments=14, rings=8, **METAL)
        with m.em((0, 1.24, 0.1)):
            m.giro(label, GOLD_LIGHT, [(0.5, 1.3), (0.52, 1.72), (0.42, 1.82), (0, 1.82)], 12, **METAL)
            for x in (-0.17, 0.17):
                m.linhas(label, INK, [[(x + 0.08 * u, 0.16 * v, -1.84) for u, v in ((1, 0.6), (0, 1), (-1, 0.6), (-1, -0.6), (0, -1), (1, -0.6))]] * 2, ciclo=True, tampa=True, para=(0, 0, -1))
        # a máscara: a faixa que contorna a cara
        faixa = []
        for x in range(-70, 71, 20):
            t = math.radians(x)
            alto = 0.2 + 0.1 * math.cos(2 * t)
            faixa.append([(1.36 * math.sin(t) * math.cos(math.radians(v)) * 1.08 * 0.97, 1.3 + 1.36 * 0.94 * math.sin(math.radians(v)), 0.1 - 1.36 * 1.16 * math.cos(t) * math.cos(math.radians(v)))
                          for v in (31 - 46 * alto, 31 + 46 * alto)])
        m.linhas(label, INK, faixa, para=(0, 0.4, -1))
        for s in (1, -1):
            with m.em((0, 1.3, 0.1), (0, s * 24, 0)), m.em(rot=(29, 0, 0)):
                m.cupula(label, WHITE, 0.22, 0.12, 9, 2, pos=(0, 0, -1.46))
                m.cupula(label, INK, 0.1, 0.05, 6, 1, pos=(-s * 0.05, -0.04, -1.56))
            m.sphere(label, GOLD, 0.42, pos=(s * 0.92, 2.36, -0.3), rot=(-14, 0, -s * 34), scale=(0.72, 1.0, 0.34), segments=7, rings=4, **METAL)
            for z in (-0.62, 0.72):
                m.cylinder(label, GOLD, 0.6, 0.3, pos=(s * 0.62, 0.22, z), segments=7, **METAL)
        coroa = [(0.62 * math.cos(2 * math.pi * k / 12), 0.62 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
        with m.em((0, 2.42, 0.1), (-6, 0, 6)):
            baixo, cima = [(x, 0, z) for x, z in coroa], [(1.14 * x, 0.34 + 0.34 * ((k + 1) % 2), 1.14 * z) for k, (x, z) in enumerate(coroa)]
            for lado in (1, -1):
                m.cru(label, GOLD_LIGHT, [[baixo[k], baixo[(k + 1) % 12], cima[(k + 1) % 12], cima[k]] for k in range(12)], lambda q, lado=lado: Vector((lado * q.x, 0, lado * q.z)), weld=0, **METAL)
            m.brilho(label, (0.62, 0.72, -0.3), 0.5)


# ---------------------------------------------------------------------------
# as pilhas de pegar: cada uma em três partes, que somem de cima para baixo (Monte3, Monte2 e Monte1)
# ---------------------------------------------------------------------------

MONTES = ("Monte1", "Monte2", "Monte3")


def pilha(name):
    m = Peca(name, PILHA_TRIS, (-0.7, 0.75, -1.0))
    for label in MONTES:
        m.separate(label)
    return m


def pilha_nota():
    """Seis maços e, no alto, um leque de notas."""
    m = pilha("CofraoPilhaNota")
    for pos, turn in (((-0.68, 0, 0.42), 7), ((0.72, 0, 0.36), -9), ((0.02, 0, -0.5), 3)):
        m.maco("Monte1", pos, turn)
    for pos, turn in (((-0.42, 0.44, -0.04), 68), ((0.5, 0.44, 0.0), 104)):
        m.maco("Monte2", pos, turn)
    m.maco("Monte3", (0.04, 0.88, -0.06), 16)
    for k in range(5):
        t = 34 - 17 * k
        with m.em((0.04, 1.2, 0.02 + 0.045 * k), (-8, 12, t)):
            for z, side in ((0, -1), (0.02, 1)):
                m.linhas("Monte3", BILL if k % 2 == 0 else BILL_LIGHT, [[(x, y, z) for x in (-0.29, 0.29)] for y in (0, 1.02)], para=(0, 0, side))
                m.linhas("Monte3", PALE, [[(x, y, z + 0.012 * side) for x in (-0.15, 0.15)] for y in (0.52, 0.86)], para=(0, 0, side))
    m.brilho("Monte3", (-0.62, 1.98, -0.06), 0.42)
    m.pivot()
    return m


def pilha_moeda():
    """O monte de moedas gordas, uma pilha torta e, de pé, a moeda do porco."""
    m = pilha("CofraoPilhaMoeda")
    m.dome("Monte1", GOLD_DARK, 0.96, 0.36, pos=(0.02, 0, 0.02), segments=9, rings=2, **METAL)
    for pos, rot, r in (((0.62, 0.02, -0.66), (4, 0, -5), 0.62), ((-0.74, 0.04, -0.5), (-10, 0, 9), 0.58), ((-0.72, 0.06, 0.6), (16, 30, 18), 0.62), ((0.72, 0.12, 0.5), (24, -30, -22), 0.6),
                        ((-0.02, 0.2, -0.92), (-34, 6, 0), 0.52)):
        m.moedao("Monte1", pos, rot, r=r)
    for k, (x, z, r) in enumerate(((0.05, 0.04, 0.72), (-0.08, -0.04, 0.68), (0.08, 0.05, 0.64))):
        m.moedao("Monte2", (x, 0.36 + 0.25 * k, z), (4 - 4 * k, 40 * k, 3 * k - 3), r=r, h=0.25)
    with m.em((0.04, 1.98, 0.06), (-10, 14, 8)):
        r = 0.92
        m.giro("Monte3", GOLD, [(0, -0.16), (r, -0.16), (r, 0.16), (r * 0.76, 0.16), (r * 0.72, 0.08)], 13, **METAL)
        m.giro("Monte3", GOLD_DARK, [(r * 0.72, 0.08), (0, 0.08)], 13, **METAL)
        with m.em(scale=(1.2, 1, 1)):
            m.giro("Monte3", GOLD_LIGHT, [(0.4, 0.08), (0.38, 0.26), (0, 0.26)], 9, **METAL)
            for x in (-0.14, 0.14):
                m.linhas("Monte3", GOLD_DARK, [[(x + 0.06 * u, 0.13 * v, -0.275) for u, v in ((1, 0.6), (0, 1), (-1, 0.6), (-1, -0.6), (0, -1), (1, -0.6))]] * 2, ciclo=True, tampa=True, para=(0, 0, -1), **METAL)
    m.brilho("Monte3", (-0.6, 2.62, -0.12), 0.42)
    m.pivot()
    return m


def pilha_ouro():
    """As barras de ouro em cruz e, no trono, um porquinho de ouro."""
    m = pilha("CofraoPilhaOuro")
    for z, turn, x in ((-0.76, 3, 0.05), (0.0, -2, -0.06), (0.76, 4, 0.02)):
        m.barra_ouro("Monte1", (x, 0, z), turn)
    for x, turn in ((-0.42, 86), (0.42, 95)):
        m.barra_ouro("Monte2", (x, 0.5, 0), turn, w=1.8)
    m.barra_ouro("Monte3", (0, 1.0, 0), 24, w=1.6)
    with m.em((0, 1.5, 0), (0, 24, 0)):  # o porquinho, de lado na barra e olhando para a frente
        m.sphere("Monte3", GOLD, 0.46, pos=(0, 0.5, 0.04), scale=(1, 0.92, 1.12), segments=9, rings=5, **METAL)
        with m.em((0, 0.48, 0)):
            m.giro("Monte3", GOLD_LIGHT, [(0.21, 0.4), (0.21, 0.6), (0, 0.6)], 8, **METAL)
        for s in (1, -1):
            m.cru("Monte3", GOLD, [[(s * 0.12, 0.84, -0.2), (s * 0.4, 0.74, -0.16), (s * 0.34, 1.08, -0.34)], [(s * 0.12, 0.84, -0.2), (s * 0.34, 1.08, -0.34), (s * 0.4, 0.74, -0.02), ]], lambda q: q - Vector((0, 0.5, 0)), **METAL)
            for z in (-0.2, 0.26):
                m.cylinder("Monte3", GOLD, 0.24, 0.11, pos=(s * 0.22, 0.1, z), segments=5, **METAL)
    m.brilho("Monte3", (-0.5, 2.44, -0.2), 0.42)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# a furadeira: o tatuzão
# ---------------------------------------------------------------------------

TATU, TATU_CLARO, PELE = c(240, 124, 40), c(255, 180, 84), c(255, 208, 170)
FURA_Y, FURA_Z = 4.2, -0.9  # a altura do eixo da broca e onde começa o mandril: a ponta fica em z = +1,22, na chapa da porta com a Pivot em (0, 0, 27)
MOSTRADOR = ((0.0, 5.7, -3.62), 28.0)  # o meio do mostrador e quanto ele deita para trás


def furadeira():
    """O tatuzão: o tatu mascarado que fura cofre. A cara e a broca olham para a porta (+Z); o mostrador e as manoplas, para quem segura (-Z). O
    Ponteiro nasce no verde (frio): +240 graus em volta do eixo dele levam ao fim do vermelho."""
    m = Peca("CofraoFuradeira", FURADEIRA_TRIS, (0.9, 0.5, 0.75))
    tilt = math.radians(MOSTRADOR[1])
    m.spin("Broca", (0, FURA_Y, 0.4), (0, 0, 1))
    m.spin("Ponteiro", MOSTRADOR[0], (0, -math.sin(tilt), math.cos(tilt)))
    with m.em((0, FURA_Y, FURA_Z), (0, 180, 0)):  # aqui a frente (-Z) é a porta
        m.giro("Casco", TATU, [(0, -3.2), (0.62, -3.1), (0.98, -2.74), (1.1, -2.3), (1.0, -2.2)], 16)
        for k in range(3):
            f = -2.2 + 0.36 * k
            m.giro("Cinta", TATU_CLARO, [(1.0, f), (1.15, f + 0.07), (1.15, f + 0.28), (1.0, f + 0.36)], 16)
        m.giro("Casco", TATU, [(1.0, -1.12), (1.12, -1.02), (1.04, -0.72), (0.84, -0.52), (0.6, -0.5)], 16)
        m.giro("Pele", PELE, [(0.74, -0.6), (0.68, -0.3), (0.48, 0.0), (0.3, 0.04)], 14)
        m.giro("Mascara", INK, [(0.72, -0.5), (0.76, -0.44), (0.71, -0.2), (0.63, -0.18)], 14)
        for s in (1, -1):
            with m.em((0, 0, 0.32)), m.raio(90 + s * 42):
                m.cupula("Olho", WHITE, 0.24, 0.2, 10, 2, pos=(0, 0, -0.64))
                m.cupula("Mascara", INK, 0.12, 0.08, 8, 1, pos=(-s * 0.03, 0.09, -0.8))
            m.sphere("Casco", TATU, 0.5, pos=(s * 0.42, 1.12, 0.78), rot=(14, 0, -s * 26), scale=(0.46, 0.86, 0.24), segments=8, rings=5)
        m.giro("Mandril", STEEL_DARK, [(0.3, 0.0), (0.52, 0.06), (0.52, 0.32), (0.4, 0.46), (0.2, 0.46)], 12, **METAL)
        # a broca: o miolo e a rosca, que afina até a ponta
        fim = 1.22 - FURA_Z
        m.giro("Broca", STEEL, [(0.3, 0.44), (0.24, 1.2), (0, fim)], 8, **METAL)
        voltas, passos = 3, 9
        rosca = []
        for k in range(voltas * passos + 1):
            t = k / (voltas * passos)
            a, f, r = 2 * math.pi * k / passos, 0.6 + (fim - 0.72) * t, 0.54 * (1 - t) ** 0.8 + 0.05
            dentro = max(0.02, 0.3 * (1 - t))
            rosca.append([(q * math.cos(a), q * math.sin(a), -g) for q, g in ((dentro, f - 0.12), (r, f), (dentro, f + 0.12))])
        m.linhas("Broca", GOLD, rosca, **METAL)
    # as manoplas de borracha
    for s in (1, -1):
        m.sweep("Manopla", STEEL_DARK, [(s * 0.9, 4.1, -2.9), (s * 1.42, 4.2, -3.3), (s * 1.52, 4.24, -3.9)], 0.13, segments=6, **METAL)
        with m.em((s * 1.52, 4.24, -3.8)):
            m.giro("Borracha", RED, [(0.14, 0), (0.24, 0.06), (0.18, 0.24), (0.24, 0.42), (0.18, 0.6), (0.25, 0.8), (0.16, 0.92), (0, 0.92)], 8)
    mostrador(m)
    # o rabo: o fio de ligar
    m.sweep("Cinta", TATU_CLARO, [(0, 3.7, -3.95), (0.2, 3.35, -4.4), (0.66, 3.12, -4.75), (1.16, 3.3, -4.86), (1.34, 3.72, -4.84)], [0.27, 0.22, 0.17, 0.12, 0.05], segments=7)
    # o tripé, com as patas de tatu
    m.box("Mandril", STEEL_DARK, (1.3, 0.66, 1.9), pos=(0, 3.0, -2.6), bevel=0.16, **METAL)
    m.lathe("Mandril", STEEL_DARK, [(0.34, 2.8), (0.34, 2.3), (0.46, 2.2), (0.46, 1.9), (0.2, 1.8)][::-1], pos=(0, 0, -2.6), segments=10, **METAL)
    for a in (52, -52, 180):
        with m.em((0, 0, -2.6), (0, a, 0)):  # +Z local: para fora
            m.sweep("Perna", STEEL, [(0, 2.1, 0.2), (0, 1.62, 1.16), (0, 0.24, 1.86)], [0.2, 0.19, 0.16], segments=6, **METAL)
            m.sphere("Joelho", GOLD, 0.28, pos=(0, 1.62, 1.16), segments=8, rings=4, **METAL)
            m.dome("Pata", TATU, 0.42, 0.4, pos=(0, 0, 1.96), scale=(1, 1, 1.24), segments=10, rings=2)
            for x in (-0.24, 0, 0.24):
                with m.em((x, 0.1, 2.3), (-8, 180 + 40 * x, 0)):
                    m.giro("Garra", STONE, [(0.1, 0), (0.09, 0.16), (0, 0.36)], 5)
    m.pivot()
    return m


def mostrador(m):
    """O termômetro da broca, virado para quem segura: do verde (frio) ao vermelho (fervendo)."""
    pos, tilt = MOSTRADOR
    m.sweep("Manopla", STEEL_DARK, [(0, 4.9, -3.0), (0, 5.5, -3.4)], 0.28, segments=8, **METAL)
    with m.em(pos, (tilt, 0, 0)):
        m.giro("Joelho", GOLD, [(0, -0.3), (0.7, -0.26), (0.98, -0.08), (1.02, 0.12), (0.92, 0.24), (0.8, 0.18), (0.8, 0.04)], 18, **METAL)
        m.giro("Olho", WHITE, [(0.8, 0.04), (0, 0.04)], 18)
        for cor, a0, a1 in ((BILL, -30, 78), (GOLD, 78, 142), (RED, 142, 210)):
            m.arco("Faixa", cor, 0.46, 0.74, a0, a1, 0.055, passos=5)
        with m.em(rot=(0, 0, -30)):  # o começo do verde
            m.chapa("Ponteiro", INK, [(-0.16, -0.05), (-0.16, 0.05), (0.3, 0.07), (0.7, 0.0), (0.3, -0.07)], 0.08, 0.14)
        m.giro("Ponteiro", INK, [(0.14, 0.06), (0.14, 0.18), (0, 0.22)], 8)


# ---------------------------------------------------------------------------
# o relógio do cofre
# ---------------------------------------------------------------------------

def relogio():
    """O porco-relógio, no alto da parede do fundo: 12 marcas, uma por segundo; o Ponteiro nasce no 12 e -360 graus em volta de -Z (o eixo da âncora
    do builder/cofrao.py) dão a volta no sentido do relógio de quem está dentro do cofre. Os três últimos segundos são vermelhos."""
    m = Peca("CofraoRelogio", RELOGIO_TRIS, (-0.4, 0.1, -1.0))
    m.spin("Ponteiro", (0, 0, 0), (0, 0, -1))
    m.giro("Aro", GOLD, [(2.1, -0.9), (2.5, -0.7), (2.66, -0.3), (2.62, 0.1), (2.42, 0.34), (2.2, 0.3), (2.14, 0.1)], 28, **METAL)
    m.giro("Face", STONE, [(2.14, 0.1), (0, 0.1)], 28)
    # o tempo passa do verde ao vermelho; no relógio de quem olha, o ângulo cresce para a direita dele
    for cor, a0, a1, n in ((BILL, 92, 268, 8), (GOLD, 272, 358, 4), (RED, 362, 448, 4)):
        m.arco("Faixa", cor, 1.78, 2.06, a0, a1, 0.115, passos=n)
    for k in range(12):
        with m.em(rot=(0, 0, 90 + 30 * k)):
            big = k % 3 == 0
            w, a = (0.1, 1.3) if big else (0.07, 1.46)
            m.chapa("Marca", NAVY, [(a, -w), (1.72, -w), (1.72, w), (a, w)], 0.1, 0.18)
    # a cara do porco: os olhos de olho no dinheiro e o focinho no eixo do ponteiro
    for s in (1, -1):
        m.cupula("Olho", WHITE, 0.36, 0.14, 12, 2, pos=(s * 0.56, 0.62, -0.1), escala=(1, 1.15, 1))
        m.cupula("Marca", INK, 0.17, 0.08, 8, 2, pos=(s * 0.5, 0.48, -0.22))
        with m.em((s * 1.72, 1.98, 0.1), (0, 0, -s * 40)):  # as orelhas
            m.sphere("Porco", PINK, 0.8, pos=(0, 0.36, 0), scale=(0.74, 1.0, 0.36), segments=10, rings=5)
            m.cupula("Miolo", PINK_DARK, 0.46, 0.08, 10, 1, pos=(0, 0.36, -0.26), escala=(0.8, 1.2, 1))
        m.sphere("Porco", PINK, 0.42, pos=(s * 1.0, -2.52, -0.1), scale=(1, 0.8, 1.3), segments=8, rings=4)  # os pés
    with m.em(scale=(1.16, 0.94, 1)):
        m.giro("Focinho", PINK, [(0.56, 0.1), (0.6, 0.44), (0.48, 0.6), (0, 0.6)], 16)
        for x in (-0.2, 0.2):
            m.chapa("Miolo", PINK_DARK, [(x + 0.09 * math.cos(math.pi * k / 4), 0.18 * math.sin(math.pi * k / 4)) for k in range(8)], 0.58, 0.63)
    m.giro("Ponteiro", RED, [(0.72, 0.2), (0.72, 0.32), (0.5, 0.34)], 16)
    m.chapa("Ponteiro", RED, [(-0.15, 0.62), (0.15, 0.62), (0.11, 1.3), (0.27, 1.3), (0, 1.76), (-0.27, 1.3), (-0.11, 1.3)], 0.2, 0.32)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# o tubo que cospe quem ficou
# ---------------------------------------------------------------------------

TUBO_R = 2.6  # o vidro; os aros vão até 2,95 (o furo da fachada tem raio 3,4)
TUBO_PORTA, TUBO_PORTA_ALTO = (208, 284), 6.6  # a abertura da cabine: os ângulos no piso (0 = +X, 90 = +Z) e a altura


def curva(a, b, c_, n):
    """A curva de a até c_ que encosta em b (n passos)."""
    a, b, c_ = Vector(a), Vector(b), Vector(c_)
    return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c_) for t in (k / n for k in range(n + 1))]


# o meio do tubo, do piso do cofre até a boca da fachada: sobe pela cabine, atravessa a parede e corre por trás do saguão
CAMINHO = [(16, 0.3, 58), (16, 7.2, 58)] + curva((16, 8.6, 58), (16, 12.4, 58), (20, 12.4, 58), 4) + curva((28, 12.4, 58), (33, 12.4, 58), (33, 12.2, 52.5), 5) + [
    (33, 8.4, 20), (33, 8, 14), (33, 8, -1)]


def tubo():
    """O tubo de vidro com aros de latão: a cabine redonda no canto do cofre, com a porta virada para o meio, e a boca na fachada."""
    m = Peca("CofraoTubo", TUBO_TRIS, (-0.8, 0.5, -0.9))
    n, porta_ = 16, TUBO_PORTA
    # a cabine: o vidro em volta, menos a porta
    a0, a1 = porta_[1] - 360, porta_[0]
    ang = [math.radians(a0 + (a1 - a0) * k / 12) for k in range(13)]
    m.linhas("Vidro", VIDRO, [[(16 + TUBO_R * math.cos(a), y, 58 + TUBO_R * math.sin(a)) for a in ang] for y in (0.3, TUBO_PORTA_ALTO)], para=None, **GLASS)
    m.sweep("Vidro", VIDRO, [(16, TUBO_PORTA_ALTO, 58)] + CAMINHO[2:], TUBO_R, segments=n, caps=False, **GLASS)
    # o umbral da porta, de latão
    w0, w1 = (math.radians(a) for a in porta_)
    m.sweep("Aro", GOLD, [(16 + TUBO_R * math.cos(w0), 0.2, 58 + TUBO_R * math.sin(w0)), (16 + TUBO_R * math.cos(w0), TUBO_PORTA_ALTO, 58 + TUBO_R * math.sin(w0))], 0.2, segments=7, **METAL)
    m.sweep("Aro", GOLD, [(16 + TUBO_R * math.cos(w1), 0.2, 58 + TUBO_R * math.sin(w1)), (16 + TUBO_R * math.cos(w1), TUBO_PORTA_ALTO, 58 + TUBO_R * math.sin(w1))], 0.2, segments=7, **METAL)
    # a base, com a mola que joga para cima
    m.lathe("Base", NAVY, [(3.1, 0.0), (3.1, 0.18), (2.9, 0.34), (0, 0.34)], pos=(16, 0, 58), segments=20)
    m.lathe("Alvo", GOLD, [(1.9, 0.34), (1.86, 0.42), (1.5, 0.42), (1.46, 0.34)], pos=(16, 0, 58), segments=16, **METAL)
    m.lathe("Alvo", RED, [(1.0, 0.34), (0.96, 0.46), (0, 0.46)], pos=(16, 0, 58), segments=14)
    # os aros de latão
    pts = [Vector(p) for p in CAMINHO]

    def aro(p, d, r=TUBO_R, w=0.26):
        with m.quadro(Matrix.Translation(Vector(p)) @ Vector(d).normalized().to_track_quat("-Z", "Y").to_matrix().to_4x4()):
            m.giro("Aro", GOLD, [(r - 0.02, -w), (r + 0.3, -w * 0.7), (r + 0.35, 0), (r + 0.3, w * 0.7), (r - 0.02, w)], n, **METAL)

    aro((16, 6.8, 58), (0, 1, 0))
    aro((16, 9.4, 58), (0, 1, 0))
    for p, d in (((19.7, 12.4, 58), (1, 0, 0)), ((27.4, 12.4, 58), (1, 0, 0))):
        aro(p, d)
    a, b = Vector((33, 12.2, 52.5)), Vector((33, 8.4, 20))
    for k in range(4):
        aro(a.lerp(b, k / 3), b - a)
    aro((33, 8, 9), (0, 0, -1))
    # a boca da fachada: a corneta de latão, com a beirada listrada
    with m.em((33, 8, 0)):
        m.giro("Aro", GOLD, [(TUBO_R - 0.02, -1.2), (2.86, -1.0), (2.95, 0.4), (2.95, 0.86), (2.8, 1.0), (2.5, 1.0), (2.4, 0.86), (2.4, -0.6)], 20, **METAL)
        for k in range(10):
            m.arco("Listra", RED, 2.52, 2.78, 36 * k, 36 * k + 18, 1.012, passos=2)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# o saguão
# ---------------------------------------------------------------------------

MOEDA_Z, MOEDA_R = 14.0, 7.0  # a moeda do piso: o meio e o raio
# os balcões (x, z, comprimento): 2,4 de fundo, tampo em 3,4 e vidro até 7,4. A colisão deles é do builder/cofrao.py
BALCOES = ((-19.0, 20.6, 14.0), (20.4, 8.6, 11.0))
POSTES_FILA = [(s * 5.4, z) for s in (-1, 1) for z in (4.6, 9.0)]
PASSAGEM = (26.0, 3.0, 8.0)  # a da salinha do bueiro, na parede da esquerda: o meio (z), a meia largura e onde o arco começa (vai até y = 11)
SAGUAO_Z = (1.6, 30.0)  # da cara de dentro da fachada até a parede do cofre


def saguao():
    """O saguão: piso de raios em volta da moeda do porco, tapete da rua até a porta do cofre, colunas de moedas, lustre, os dois balcões (o jabuti do
    caixa e a galinha dos ovos de ouro), a fila com corda e o banco de espera, em que alguém ainda espera. Na frente não há parede: ela é do CofraoPredio."""
    m = Peca("CofraoSaguao", SAGUAO_TRIS, (-0.35, 0.55, -1.0))
    piso_do_saguao(m)
    moeda_do_piso(m)
    teto_do_saguao(m)
    for s in (1, -1):
        parede_do_saguao(m, s)
    passagem(m)
    lustre(m)
    for x, z in POSTES_FILA:
        m.lathe("Ouro", GOLD, [(0.78, 0.0), (0.72, 0.16), (0.18, 0.4), (0.16, 2.9), (0.4, 3.14), (0, 3.6)], pos=(x, 0.0, z), segments=7, **METAL)
    for s in (1, -1):
        m.sweep("Corda", TAPETE, [(s * 5.4, 2.92 - 0.72 * math.sin(math.pi * t), 4.6 + 4.4 * t) for t in (0, 0.16, 0.38, 0.62, 0.84, 1)], 0.2, segments=5, caps=False)
    for x, z, comprimento in BALCOES:
        with m.em((x, 0, z)):
            balcao(m, comprimento)
    with m.em((-19.0, 0, 22.9)):
        jabuti(m)
    with m.em((20.4, 0, 11.4)):
        galinha(m)
    with m.em((-24.3, 0, 7.0), (0, -90, 0)):
        espera(m)
    for x in (-13.2, 13.2):
        with m.em((x, 0, 4.0)):
            arvore_de_dinheiro(m)
    m.pivot()
    return m


def meia_volta(raio, a0, a1, n):
    return [(raio * math.cos(math.radians(a0 + (a1 - a0) * k / n)), raio * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def piso_do_saguao(m):
    x1, (z0, z1), azul, filete = 26.0, SAGUAO_Z, 1.5, 0.28
    fim = azul + filete
    for k in range(24):
        a, b = (math.radians(15 * j) for j in (k, k + 1))
        poly = corta([(r * math.cos(t), MOEDA_Z + r * math.sin(t)) for r, t in ((6.6, a), (60, a), (60, b), (6.6, b))], -x1 + fim, x1 - fim, z0 + fim, z1 - fim)
        m.cru("Piso", PEDRA_ESCURA if k % 2 else PEDRA_CLARA, [[(x, 0, z) for x, z in poly]], (0, 1, 0))

    def volta(d):
        return [(-x1 + d, z0 + d), (x1 - d, z0 + d), (x1 - d, z1 - d), (-x1 + d, z1 - d)]

    for label, cor, d0, d1, mat in (("Faixa", NAVY, 0, azul, {}), ("Ouro", GOLD, azul, fim, METAL)):
        p, q = volta(d0), volta(d1)
        m.cru(label, cor, [[(x, 0, z) for x, z in (p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k])] for k in range(4)], (0, 1, 0), **mat)
    # o tapete vem da rua (|x| até 5,2, com o filete até 5,9), some na moeda e continua até a soleira do cofre

    def na_moeda(x, lado):
        return MOEDA_Z + lado * math.sqrt((MOEDA_R + 0.02) ** 2 - x * x)

    def ponta(d):  # do lado +X ao lado -X, passando pela frente do cofre
        r = 1.3 + d
        canto = [(3.9 + u, 27.3 + v) for u, v in meia_volta(r, 0, 90, 3)]
        return [(5.2 + d, na_moeda(5.2 + d, 1))] + canto + [(-x, z) for x, z in canto[::-1]] + [(-5.2 - d, na_moeda(5.2 + d, 1))]

    xs = [5.2, 3.4, 1.7, 0, -1.7, -3.4, -5.2]
    m.linhas("Tapete", TAPETE, [[(x, 0.06, z0) for x in xs], [(x, 0.06, na_moeda(x, -1)) for x in xs]], para=(0, 1, 0))
    meio = ponta(0)
    m.cru("Tapete", TAPETE, [[(x, 0.06, z) for x, z in meio + [(x, na_moeda(x, 1)) for x in xs[1:-1][::-1]]]], (0, 1, 0))
    corte = ((0, 0.06), (0.1, 0.09), (0.6, 0.09), (0.7, 0))
    m.linhas("Ouro", GOLD, [[(x, y, z) for x, z in ponta(d)] for d, y in corte], para=(0, 1, 0), **METAL)
    for s in (1, -1):
        m.linhas("Ouro", GOLD, [[(s * (5.2 + d), y, z) for z in (z0, na_moeda(5.2 + d, -1))] for d, y in corte], para=(0, 1, 0), **METAL)


def moeda_do_piso(m):
    """A moeda do Cofrão, em relevo baixo: a cara do porco mascarado, de pé para quem entra."""
    def oval(x, y, a, b, n):
        return [(x + a * math.cos(2 * math.pi * k / n), y + b * math.sin(2 * math.pi * k / n)) for k in range(n)]

    with m.em((0, 0, MOEDA_Z), (90, 0, 0)):  # +Y daqui é o fundo do saguão, +X continua +X
        m.giro("Ouro", GOLD, [(7.08, 0), (6.98, 0.1), (6.24, 0.1), (6.14, 0.05)], 28, **METAL)
        m.giro("Campo", GOLD_LIGHT, [(6.14, 0.05), (0, 0.05)], 28, **METAL)
        for s in (1, -1):
            m.chapa("Ouro", GOLD, [(s * x, y) for x, y in ((3.9, 1.5), (4.5, 4.3), (4.1, 4.6), (1.3, 3.6))], 0.05, 0.08, **METAL)
        m.chapa("Ouro", GOLD, oval(0, 0, 4.5, 3.9, 20), 0.05, 0.1, **METAL)
        meia = [(0, 1.0), (0.9, 0.55), (2.6, 0.3), (4.1, 0.9), (4.45, 1.5), (3.9, 2.35), (2.0, 2.6), (0, 2.1)]
        m.chapa("Mascara", NAVY, meia + [(-x, y) for x, y in meia[-2:0:-1]], 0.1, 0.13)
        for s in (1, -1):
            m.chapa("Branco", WHITE, oval(s * 1.95, 1.4, 0.72, 0.62, 10), 0.13, 0.15)
            m.chapa("Preto", INK, oval(s * 1.75, 1.3, 0.32, 0.36, 7), 0.15, 0.17)
            m.chapa("Cobre", GOLD_DARK, oval(s * 0.62, -1.0, 0.3, 0.52, 7), 0.14, 0.16, **METAL)
        m.chapa("Campo", GOLD_LIGHT, oval(0, -1.0, 1.75, 1.25, 14), 0.1, 0.14, **METAL)
        m.arco("Cobre", GOLD_DARK, 2.62, 2.92, 222, 318, 0.12, passos=6, **METAL)


def teto_do_saguao(m):
    x1, (z0, z1) = 26.0, SAGUAO_Z
    aberta = []
    for k in range(18):
        a, b = (math.radians(20 * j) for j in (k, k + 1))
        poly = corta([(r * math.cos(t), MOEDA_Z + r * math.sin(t)) for r, t in ((8.6, a), (60, a), (60, b), (8.6, b))], -x1, x1, z0, z1)
        aberta.append([(x, 20, z) for x, z in poly])
    m.cru("Teto", PEDRA_CLARA, aberta, (0, -1, 0))
    with m.em((0, 20, MOEDA_Z), (-90, 0, 0)):  # aqui a frente é para baixo: o sol da parede do cofre, em volta do lustre
        m.giro("Ouro", GOLD, [(9.5, 0), (9.3, 0.4), (8.6, 0.3), (8.5, 0)], 20, **METAL)
        m.disco("Faixa", NAVY, (0, 0, 0), 8.6, n=20, v=(0, 1, 0), toward=(0, 0, -1))
        raios = [[(r * math.cos(t), r * math.sin(t), -0.06) for r, t in ((2.2, a), (8.2, a), (8.2, b), (2.2, b))] for a, b in ((math.radians(30 * k - 8), math.radians(30 * k + 8)) for k in range(12))]
        m.cru("Raio", RAIO_CLARO, raios, (0, 0, -1))


def coluna(m, x):
    """A meia coluna de moedas gordas, entre duas pedras. No frame da parede, em x."""
    def meia(label, cor, perfil, n=6, **mat):
        m.linhas(label, cor, [[(x + r * math.cos(math.pi * k / n), y, -r * math.sin(math.pi * k / n)) for k in range(n + 1)] for r, y in perfil], para=(0, 0, -1), **mat)

    meia("Pedra", PEDRA_CLARA, [(1.42, 0), (1.42, 1.0), (1.14, 1.4)])
    for k in range(6):
        y = 1.3 + 2.55 * k
        borda = [(0.92, y), (1.14, y + 0.22), (1.14, y + 2.33)] + ([(0.92, y + 2.55)] if k < 3 else [])  # as de cima ninguém vê de cima
        meia("Cobre" if k % 2 else "Ouro", COBRE if k % 2 else GOLD, borda, **METAL)
    meia("Pedra", PEDRA_CLARA, [(1.0, 16.6), (1.5, 17.3), (1.5, 20)])


def parede_do_saguao(m, s):
    """Uma parede do lado, com o rodapé e a cornija na altura dos da fachada: lambri azul até a cintura, o quadro e as colunas."""
    z0, z1 = SAGUAO_Z
    meio, abre, sobe = PASSAGEM

    def u(z):  # o x do frame da parede: quem olha para ela tem o +x à esquerda
        return s * (15.8 - z)

    with m.em((s * 26, 0, 15.8), (0, s * 90, 0)):
        if s > 0:
            m.linhas("Parede", PEDRA, [[(u(z), y, 0) for z in (z0, z1)] for y in (0, 20)], para=(0, 0, -1))
            baixos = [(z0, z1)]
        else:
            for a, b in ((z0, meio - abre), (meio + abre, z1)):
                m.linhas("Parede", PEDRA, [[(u(z), y, 0) for z in (a, b)] for y in (0, 20)], para=(0, 0, -1))
            vao = [(meio + x, sobe + y) for x, y in meia_volta(abre, 180, 0, 8)]
            m.linhas("Parede", PEDRA, [[(u(z), y, 0) for z, y in vao], [(u(z), 20, 0) for z, _ in vao]], para=(0, 0, -1))
            baixos = [(z0, meio - abre - 0.8)]
        for a, b in baixos:
            m.linhas("Pedra", PEDRA_CLARA, [[(u(z), y, -f) for z in (a, b)] for y, f in ((0, 0.34), (0.8, 0.34), (1.0, 0.2))], para=(0, 0.4, -1))
            m.linhas("Faixa", NAVY, [[(u(z), y, -0.12) for z in (a, b)] for y in (0.9, 5.1)], para=(0, 0, -1))
            m.linhas("Ouro", GOLD, [[(u(z), y, -f) for z in (a, b)] for y, f in ((5.0, 0.12), (5.06, 0.32), (5.36, 0.32), (5.46, 0))], para=(0, 0, -1), **METAL)
        m.linhas("Ouro", GOLD, [[(u(z), y, -f) for z in (z0, z1)] for y, f in ((18.3, 0), (18.3, 0.36), (18.7, 0.36))], para=(0, -0.4, -1), **METAL)
        m.linhas("Pedra", PEDRA_CLARA, [[(u(z), y, -f) for z in (z0, z1)] for y, f in ((18.7, 0.36), (18.7, 0.55), (20, 0.55))], para=(0, -0.4, -1))
        colunas = (3.4, 12.0, 20.6) if s > 0 else (3.4, 10.9, 18.0)
        for z in colunas:
            coluna(m, u(z))
        # as almofadas do lambri, entre as colunas
        for a, b, n in ((3.4, 12.0, 2), (12.0, 20.6, 2), (20.6, 29.6, 2)) if s > 0 else ((3.4, 10.9, 2), (10.9, 18.0, 2)):
            livre = (b - a - 2.5) / n
            for k in range(n):
                z = a + 1.25 + livre * (k + 0.5)
                m.almofada("Lambri", RAIO_ESCURO, livre - 0.4, 3.1, 0.14, r=0.4, chanfro=0.12, pos=(u(z), 3.05, -0.12))
        if s > 0:
            with m.em((u(16.3), 11.6, 0)):
                fundador(m)
        else:
            with m.em((u(14.45), 11.4, 0)):
                grafico(m)


def passagem(m):
    """A moldura da passagem para a salinha do bueiro, com a grossura da parede."""
    meio, abre, sobe = PASSAGEM

    def linha(d):
        r = abre + d
        return [(meio - r, 0)] + [(meio + x, sobe + y) for x, y in meia_volta(r, 180, 0, 9)] + [(meio + r, 0)]

    with m.em((-26, 0, 15.8), (0, -90, 0)):
        for label, cor, perfil, mat in (("Pedra", PEDRA_ESCURA, ((0, 1.12), (0, -0.3)), {}), ("Ouro", GOLD, ((0, -0.3), (0.14, -0.42), (0.6, -0.42), (0.78, 0)), METAL)):
            m.cru(label, cor, [[(z - 15.8, y, f) for z, y, f in ((*p0, f0), (*p1, f0), (*q1, f1), (*q0, f1))]
                               for (d0, f0), (d1, f1) in zip(perfil, perfil[1:]) for p0, p1, q0, q1 in zip(linha(d0), linha(d0)[1:], linha(d1), linha(d1)[1:])],
                  (lambda q: Vector((meio - 15.8 - q.x, min(0.0, sobe - q.y), 0))) if label == "Pedra" else (0, 0, -1), **mat)


def moldura(m, w, h, fundo):
    """O quadro de parede: a moldura gorda de ouro e o fundo pintado."""
    a, b = w / 2, h / 2

    def volta(d, r=0.9):
        return lp.rounded_outline([(-a - d, -b - d), (a + d, -b - d), (a + d, b + d), (-a - d, b + d)], r + d, 3)

    m.linhas("Ouro", GOLD, [[(x, y, -f) for x, y in volta(d)][::-1] for d, f in ((0.62, 0.0), (0.52, 0.46), (0.1, 0.42), (0, 0.1))], ciclo=True, **METAL)
    m.linhas("Fundo", fundo, [[(x, y, -0.1) for x, y in volta(0.02)][::-1]] * 2, ciclo=True, tampa=True)


def fundador(m):
    """O retrato do fundador: o porco de cartola, monóculo e bigode, com a máscara que ele jura que é de família."""
    moldura(m, 5.2, 6.4, c(58, 140, 112))
    with m.em((0, -0.75, -0.1)):
        ombros = [(-2.3, -2.42), (-2.0, -1.5), (-1.1, -0.9), (1.1, -0.9), (2.0, -1.5), (2.3, -2.42)]
        m.linhas("Terno", NAVY, [[(x * k, -2.42 + (y + 2.42) * k, -f) for x, y in ombros] for k, f in ((1, 0), (0.93, 0.36), (0.6, 0.52))] + [[(0, -2.42, -0.54)] * 6], para=(0, 0.4, -1))
        m.chapa("Branco", WHITE, [(-0.7, -0.75), (0.7, -0.75), (0, -2.3)], 0.42, 0.56)
        for s in (1, -1):  # a gravata-borboleta verde
            m.chapa("Gravata", BILL, [(0, -0.98), (s * 0.72, -0.62), (s * 0.72, -1.42), (0, -1.12)], 0.54, 0.74)
            m.chapa("Porco", PINK, [(s * x, y) for x, y in ((0.9, 1.7), (1.95, 2.0), (1.8, 0.7))], 0.2, 0.42)
        m.cupula("Porco", PINK, 1.86, 0.72, 14, 2, pos=(0, 0.42, 0), escala=(1.05, 0.92, 1))
        meia = [(0, 0.95), (0.8, 0.62), (1.5, 0.7), (1.78, 1.05), (1.4, 1.42), (0, 1.36)]
        m.chapa("Mascara", INK, meia + [(-x, y) for x, y in meia[-2:0:-1]], 0.4, 0.76)
        for s in (1, -1):
            m.cupula("Branco", WHITE, 0.34, 0.16, 8, 1, pos=(s * 0.78, 1.06, -0.74))
            m.cupula("Preto", INK, 0.15, 0.06, 6, 1, pos=(s * 0.68, 1.0, -0.86))
        m.torus("Ouro", GOLD, 0.46, 0.08, pos=(-0.78, 1.06, -0.82), rot=(90, 0, 0), segments=10, tube_segments=3, **METAL)
        m.sweep("Ouro", GOLD, [(-1.2, 0.9, -0.82), (-1.5, 0.1, -0.7), (-1.3, -0.9, -0.52)], 0.05, segments=3, caps=False, **METAL)
        with m.em((0, 0.1, -0.6), scale=(1.2, 0.95, 1)):
            m.giro("Porco", PINK_LIGHT, [(0.56, 0), (0.54, 0.34), (0.42, 0.44), (0, 0.44)], 10)
            for x in (-0.18, 0.18):
                m.linhas("Focinho", PINK_DARK, [[(x + 0.09 * math.cos(math.pi * k / 3), 0.17 * math.sin(math.pi * k / 3), -0.455) for k in range(6)]] * 2, ciclo=True, tampa=True, para=(0, 0, -1))
        for s in (1, -1):  # o bigode de pontas viradas
            m.sweep("Preto", INK, [(0, -0.52, -0.8), (s * 0.5, -0.66, -0.82), (s * 1.0, -0.56, -0.74), (s * 1.3, -0.2, -0.62)], [0.16, 0.2, 0.13, 0.03], segments=5, caps=False)
        with m.em((0, 2.02, -0.1), (0, 0, -7)):  # a cartola
            m.almofada("Preto", INK, 1.9, 1.9, 0.62, r=0.3, chanfro=0.12, pos=(0, 0.95, 0))
            m.almofada("Preto", INK, 2.9, 0.36, 0.76, r=0.16, chanfro=0.08)
            m.almofada("Gravata", BILL, 1.96, 0.4, 0.68, r=0.08, chanfro=0.05, pos=(0, 0.4, 0))


def grafico(m):
    """O gráfico dos lucros: as barras são pilhas de moeda e a seta não coube no quadro."""
    moldura(m, 4.6, 5.4, NAVY)
    for k, quantas in enumerate((1, 2, 3, 5)):
        x = 1.62 - 1.08 * k  # cresce para a direita de quem olha
        for j in range(quantas):
            m.almofada("Cobre" if j % 2 else "Ouro", COBRE if j % 2 else GOLD, 0.86, 0.6, 0.34, r=0.24, chanfro=0.1, pos=(x, -2.0 + 0.62 * j, -0.1), **METAL)
    pts = [(2.0, -1.0), (0.95, -0.2), (0.5, -0.6), (-1.2, 1.5), (-1.8, 1.1), (-3.0, 3.5)]
    m.sweep("Seta", BILL, [(x, y, -0.66) for x, y in pts], 0.18, segments=5)
    with m.em((-3.0, 3.5, -0.66), (0, 0, 24)):
        m.lathe("Seta", BILL, [(0, -0.1), (0.62, -0.05), (0, 1.25)], segments=7)


def lustre(m):
    """O lustre: três aros de moedas penduradas em volta de um miolo aceso."""
    with m.em((0, 0, MOEDA_Z)):
        m.lathe("Ouro", GOLD, [(0.2, 18.7), (1.5, 19.5), (1.6, 20.0)], segments=9, **METAL)
        m.sweep("Ouro", GOLD, [(0, 19.0, 0), (0, 13.4, 0)], 0.18, segments=5, caps=False, **METAL)
        m.lathe("Luz", LUZ, [(0.35, 13.5), (0.98, 13.9), (1.05, 14.8), (0.35, 15.6)], segments=9, **NEON)
        m.lathe("Luz", LUZ, [(0.3, 16.1), (0.8, 16.4), (0.8, 17.1), (0.3, 17.4)], segments=8, **NEON)
        m.lathe("Ouro", GOLD, [(0, 12.8), (0.5, 13.4), (0.3, 13.6)], segments=8, **METAL)
        for y, r, n, lados in ((17.6, 3.7, 11, 15), (16.0, 2.6, 8, 11), (14.5, 1.65, 5, 9)):
            m.torus("Ouro", GOLD, r, 0.15, pos=(0, y, 0), segments=lados, tube_segments=3, **METAL)
            for k in range(2):
                a = math.radians(90 * k + 10 * n)
                m.sweep("Ouro", GOLD, [(-r * math.cos(a), y, -r * math.sin(a)), (r * math.cos(a), y, r * math.sin(a))], 0.08, segments=3, caps=False, **METAL)
            for k in range(n):
                with m.em(rot=(0, 360 * k / n, 0)), m.em((0, y - 0.7, -r)):
                    m.giro("Cobre" if k % 2 else "Ouro", COBRE if k % 2 else GOLD, [(0, -0.1), (0.7, -0.1), (0.7, 0.1), (0, 0.1)], 7, **METAL)


GUICHE = 2.5  # meia largura do arco do guichê


def balcao(m, comprimento):
    """O balcão de pontas redondas, com um vidro de cada lado e, no meio, o arco do guichê, sem vidro nenhum: é por ele que se vê quem atende. A
    frente é -Z."""
    a = comprimento / 2 - 1.2

    def volta(d):
        r = 1.2 + d
        return [(-a + r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for t in (270, 230, 180, 130, 90)] + [
            (a + r * math.cos(math.radians(t)), r * math.sin(math.radians(t))) for t in (90, 50, 0, -50, -90)]

    def faixa(label, cor, perfil, tampa=False, **mat):
        m.linhas(label, cor, [[(x, y, z) for x, z in volta(d)] for d, y in perfil], ciclo=True, tampa=tampa, **mat)

    faixa("Ouro", GOLD, ((0.02, 0.0), (0.08, 0.1), (0.08, 0.5), (0, 0.6)), **METAL)
    faixa("Faixa", NAVY, ((0, 0.56), (0, 2.9)))
    faixa("Pedra", PEDRA_CLARA, ((0, 2.86), (0.26, 3.02), (0.26, 3.3), (0.16, 3.4)), tampa=True)
    for s in (1, -1):
        w = a - 1.5
        m.almofada("Lambri", RAIO_CLARO, w, 1.6, 0.14, r=0.4, chanfro=0.12, pos=(s * (1.35 + w / 2), 1.74, -1.2))
    with m.em((0, 1.74, -1.2)):  # a moeda do banco
        m.giro("Ouro", GOLD, [(1.04, 0), (1.0, 0.24), (0.8, 0.12)], 14, **METAL)
        m.giro("Campo", GOLD_LIGHT, [(0.8, 0.12), (0, 0.12)], 14, **METAL)
        with m.em(scale=(1.25, 1, 1)):
            m.giro("Ouro", GOLD, [(0.42, 0.12), (0.4, 0.3), (0, 0.3)], 9, **METAL)
            for x in (-0.15, 0.15):
                m.linhas("Preto", INK, [[(x + 0.08 * math.cos(math.pi * k / 3), 0.16 * math.sin(math.pi * k / 3), -0.315) for k in range(6)]] * 2, ciclo=True, tampa=True, para=(0, 0, -1))
    for s in (1, -1):  # os vidros, até y = 7,3 (o builder/cofrao.py segura quem tenta pular até 7,4)
        fora = [(s * x, y) for x, y in ((a, 3.4), (a, 6.6), (a - 0.24, 7.1), (a - 0.7, 7.3), (GUICHE, 7.3))]
        for lado in (1, -1):
            m.cru("Vidro", VIDRO, [[(x, y, 0.05 * lado) for x, y in fora + [(s * GUICHE, 3.4)]]], (0, 0, lado), **GLASS)
        m.sweep("Ouro", GOLD, [(x, y, 0) for x, y in fora], 0.15, segments=4, caps=False, **METAL)
    m.sweep("Ouro", GOLD, [(-GUICHE, 3.3, 0)] + [(x, 5.9 + y, 0) for x, y in meia_volta(GUICHE, 180, 0, 8)] + [(GUICHE, 3.3, 0)], 0.22, segments=5, caps=False, **METAL)


JABUTI, JABUTI_ESCURO, CASCO = c(150, 176, 92), c(112, 138, 66), c(142, 92, 48)


def jabuti(m):
    """O caixa: um jabuti de viseira, óculos e gravata, no banquinho, com o carimbo na mão. Ele já vai atender."""
    m.lathe("Ouro", GOLD, [(0.95, 0), (0.9, 0.16), (0.2, 0.3), (0.2, 2.3)], segments=8, **METAL)
    m.lathe("Tapete", TAPETE, [(0.9, 2.3), (1.0, 2.45), (0.94, 2.72), (0, 2.8)], segments=9)
    m.sphere("Casco", CASCO, 1.62, pos=(0, 4.3, 0.55), rot=(-8, 0, 0), scale=(1.02, 1.08, 0.72), segments=10, rings=6)
    with m.em((0, 4.3, 0.55), (-8, 180, 0)):  # as placas do casco, para quem vem por trás
        for x, y, z, r in ((0, 0.05, -1.08, 0.62), (0.92, 0.55, -0.78, 0.46), (-0.92, 0.55, -0.78, 0.46), (0.86, -0.62, -0.78, 0.46), (-0.86, -0.62, -0.78, 0.46), (0, 1.18, -0.72, 0.46)):
            m.cupula("Placa", c(226, 168, 82), r, 0.2, 6, 1, pos=(x, y, z), rot=(-18 * y, 26 * -x, 0))
    m.sphere("Barriga", c(244, 214, 142), 1.34, pos=(0, 4.15, 0.12), scale=(1, 1.08, 0.74), segments=10, rings=5)
    m.sweep("Jabuti", JABUTI, [(0, 5.0, 0.2), (0, 5.7, -0.1), (0, 6.2, -0.5)], [0.5, 0.42, 0.44], segments=7, caps=False)
    with m.em((0, 6.35, -0.75), (6, 0, 5)):
        m.sphere("Jabuti", JABUTI, 0.8, scale=(1.0, 0.86, 1.12), segments=10, rings=6)
        for s in (1, -1):
            with m.em((s * 0.36, 0.2, -0.72), (0, s * -14, 0)):
                m.cupula("Branco", WHITE, 0.3, 0.2, 8, 1)
                m.cupula("Preto", INK, 0.13, 0.05, 6, 1, pos=(-s * 0.04, -0.12, -0.15))
                # a pálpebra pesada
                m.linhas("Escuro", JABUTI_ESCURO, [[(0.33 * math.cos(math.radians(t)) * k, 0.02 + 0.33 * math.sin(math.radians(t)) * k, -f) for t in range(0, 181, 45)]
                                                   for k, f in ((1, 0), (0.8, 0.19), (0.02, 0.26))], para=(0, 0.6, -1))
            m.torus("Ouro", GOLD, 0.34, 0.055, pos=(s * 0.37, 0.12, -0.92), rot=(90, 0, s * -10), segments=8, tube_segments=3, **METAL)
        m.sweep("Preto", INK, [(0.42, -0.34, -0.72), (0.2, -0.4, -0.84), (-0.2, -0.4, -0.84), (-0.42, -0.34, -0.72)], 0.045, segments=3, caps=False)
        # a viseira verde
        aba = [(math.cos(math.radians(t)), math.sin(math.radians(t))) for t in range(180, 361, 36)]
        for y, lado in ((0, 1), (-0.05, -1)):
            m.linhas("Viseira", BILL, [[(0.82 * x, 0.4 + y, 0.86 * z - 0.02) for x, z in aba], [(1.02 * x, 0.26 + y, 1.5 * z - 0.06) for x, z in aba]], para=(0, lado, 0))
        with m.em((0, 0.36, 0), (90, 0, 0)):
            m.giro("Escuro", c(58, 124, 74), [(0.88, -0.12), (0.86, 0.12), (0.76, 0.14)], 10)
    for s in (1, -1):
        m.lathe("Gravata", RED, [(0.08, 0.0), (0.26, 0.46), (0, 0.52)], pos=(0, 5.05, -0.86), rot=(0, 0, s * 90), segments=5)
    # os braços no balcão: um com o carimbo, o outro segurando o queixo do lado
    m.sweep("Jabuti", JABUTI, [(1.15, 4.9, 0), (1.5, 4.1, -0.7), (1.14, 3.75, -1.9)], [0.34, 0.32, 0.32], segments=6)
    m.sweep("Jabuti", JABUTI, [(-1.15, 4.9, 0), (-1.6, 4.2, -0.6), (-1.12, 4.35, -1.8)], [0.34, 0.32, 0.32], segments=6)
    m.lathe("Madeira", MADEIRA, [(0.34, 0), (0.34, 0.24), (0.13, 0.36), (0.13, 0.76), (0.25, 0.92), (0, 1.12)], pos=(-1.1, 3.94, -2.1), segments=7)
    for s in (1, -1):
        m.sweep("Jabuti", JABUTI, [(s * 0.6, 3.05, -0.1), (s * 0.86, 2.7, -0.7), (s * 0.88, 1.8, -0.66)], [0.38, 0.36, 0.4], segments=6)
    # a papelada que falta carimbar
    with m.em((3.5, 3.4, -1.5)):
        for k, (dx, giro, cor) in enumerate(((0, 4, WHITE), (0.1, -9, PALE), (-0.06, 12, WHITE), (0.12, -4, PINK_LIGHT), (0.26, 10, WHITE))):
            folha = lp.rounded_outline([(-0.68, -0.5), (0.68, -0.5), (0.68, 0.5), (-0.68, 0.5)], 0.1, 1)
            with m.em((dx, 0.4 * k, 0), (0, giro, 0)):
                m.linhas("Papel", cor, [[(x, y, z) for x, z in folha[::-1]] for y in (0, 0.38)], ciclo=True, tampa=True, vivo=(1,))


def galinha(m):
    """A galinha dos ovos de ouro, no trono dela, atrás do vidro."""
    m.lathe("Pedra", PEDRA_CLARA, [(1.3, 0), (1.3, 0.5), (0.95, 0.8), (0.9, 2.6), (1.3, 2.95), (1.3, 3.3)], segments=11)
    m.lathe("Tapete", TAPETE, [(1.0, 3.2), (1.62, 3.36), (1.66, 3.6), (1.2, 3.84), (0, 3.9)], segments=11)
    m.torus("Ninho", c(232, 188, 92), 1.0, 0.34, pos=(0, 4.0, 0), segments=10, tube_segments=4)
    for x, z in ((-0.86, -0.92), (0.02, -1.24), (0.9, -0.86)):
        m.sphere("Ouro", GOLD, 0.42, pos=(x, 4.16, z), scale=(0.86, 1.14, 0.86), segments=7, rings=4, **METAL)
    m.sphere("Branco", WHITE, 1.16, pos=(0, 5.05, 0.1), scale=(0.94, 0.86, 1.12), segments=10, rings=6)
    m.sweep("Branco", WHITE, [(0, 5.3, -0.5), (0, 6.0, -0.86), (0, 6.55, -0.86)], [0.78, 0.52, 0.5], segments=8, caps=False)
    with m.em((0, 6.6, -0.86)):
        m.sphere("Branco", WHITE, 0.56, segments=9, rings=5)
        with m.em((0, 0.08, 0), (90, 0, 0)):
            m.giro("Mascara", NAVY, [(0.6, -0.15), (0.6, 0.17)], 10)
        for s in (1, -1):
            with m.em((0, 0.08, 0), (0, s * 30, 0)):
                m.cupula("Branco", WHITE, 0.17, 0.1, 7, 1, pos=(0, 0, -0.56))
                m.cupula("Preto", INK, 0.08, 0.04, 6, 1, pos=(0, 0, -0.65))
        m.lathe("Bico", BICO, [(0.2, 0), (0, 0.5)], pos=(0, -0.1, -0.48), rot=(-96, 0, 0), segments=6)
        for y, z, r in ((0.6, -0.3, 0.18), (0.72, -0.02, 0.22), (0.6, 0.27, 0.19)):
            m.sphere("Crista", RED, r, pos=(0, y, z), scale=(0.6, 1.2, 1), segments=5, rings=3)
        m.sphere("Crista", RED, 0.15, pos=(0, -0.42, -0.52), scale=(0.7, 1.4, 0.8), segments=5, rings=3)
    for s in (1, -1):
        m.sphere("Pena", c(236, 226, 206), 0.74, pos=(s * 1.02, 5.1, 0.24), rot=(16, 0, s * 8), scale=(0.3, 0.72, 1.1), segments=7, rings=4)
    for k in (-1, 0, 1):
        m.sphere("Pena", c(236, 226, 206) if k else WHITE, 0.7, pos=(k * 0.34, 5.86, 1.22), rot=(38, 0, -k * 18), scale=(0.34, 1.05, 0.5), segments=6, rings=3)


OSSO, MALETA = c(244, 238, 218), c(120, 72, 46)


def espera(m):
    """O banco de espera, com quem está na fila desde que o Cofrão abriu: ainda de gravata e com a senha na mão."""
    for x in (-1.15, 1.15):
        with m.em((x, 1.36, -0.05), (90, 0, 0)):
            m.almofada("Tapete", TAPETE, 2.2, 2.2, 0.56, r=0.44, chanfro=0.2, passos=2)
        m.almofada("Tapete", TAPETE, 2.2, 2.2, 0.56, r=0.5, chanfro=0.2, pos=(x, 2.72, 1.2), rot=(8, 0, 0), passos=2)
    m.box("Madeira", MADEIRA, (4.7, 0.4, 2.4), pos=(0, 1.16, 0), bevel=0.0)
    m.box("Madeira", MADEIRA, (4.7, 1.9, 0.2), pos=(0, 2.56, 1.24), rot=(8, 0, 0), bevel=0.0)
    for s in (1, -1):
        with m.em((s * 2.5, 2.2, -1.2)):
            m.giro("Madeira", MADEIRA, [(0.46, -2.3), (0.46, 0), (0.36, 0.1), (0, 0.1)], 9)
        m.box("Madeira", MADEIRA, (0.5, 1.6, 2.1), pos=(s * 2.5, 1.3, 0), bevel=0.0)
        for z in (-0.8, 0.8):
            m.sphere("Ouro", GOLD, 0.3, pos=(s * 2.4, 0.28, z), segments=6, rings=3, **METAL)

    def osso(a, b, r=0.1):
        a, b = Vector(a), Vector(b)
        m.sweep("Osso", OSSO, [a, a.lerp(b, 0.18), a.lerp(b, 0.82), b], [r * 1.9, r, r, r * 1.9], segments=4)

    with m.em((0.95, 0, 0)):
        m.sphere("Osso", OSSO, 0.6, pos=(0, 2.14, 0.1), scale=(1, 0.5, 0.6), segments=7, rings=3)
        m.sweep("Osso", OSSO, [(0, 2.2, 0.2), (0.02, 3.0, 0.36), (0.06, 3.9, 0.2), (0.1, 4.2, 0.0)], 0.12, segments=4, caps=False)
        for y, r, x in ((2.86, 0.5, 0.02), (3.24, 0.6, 0.03), (3.62, 0.56, 0.05)):
            m.torus("Osso", OSSO, r, 0.1, pos=(x, y, 0.02), rot=(-12, 0, 3), scale=(1, 1, 0.66), segments=8, tube_segments=3)
        with m.em((0.16, 4.7, -0.12), (-14, 12, -20)):  # o crânio caído para o lado
            m.sphere("Osso", OSSO, 0.66, scale=(0.94, 0.94, 1.04), segments=9, rings=6)
            m.box("Osso", OSSO, (0.72, 0.36, 0.5), pos=(0, -0.62, -0.3), rot=(16, 0, 0), bevel=0.12)
            for s in (1, -1):
                m.cupula("Preto", INK, 0.2, 0.05, 8, 1, pos=(s * 0.25, 0.0, -0.61), rot=(0, s * -20, 0), escala=(1, 1.15, 1))
            m.chapa("Preto", INK, [(-0.08, -0.32), (0.08, -0.32), (0, -0.16)], 0.62, 0.68)
            m.chapa("Preto", INK, [(-0.25, -0.5), (0.25, -0.5), (0.25, -0.4), (-0.25, -0.4)], 0.46, 0.58)
        osso((0.62, 3.84, 0.1), (0.94, 3.0, 0.1))
        osso((0.94, 3.0, 0.1), (0.5, 2.4, -0.86))
        osso((-0.52, 3.84, 0.1), (-0.96, 3.0, 0.0))
        osso((-0.96, 3.0, 0.0), (-1.1, 2.06, -0.5))
        for s in (1, -1):
            osso((s * 0.36, 2.1, 0), (s * 0.42, 2.0, -1.46), 0.12)
            osso((s * 0.42, 2.0, -1.46), (s * 0.46, 0.3, -1.5), 0.12)
            m.sphere("Osso", OSSO, 0.36, pos=(s * 0.48, 0.16, -1.76), scale=(0.66, 0.46, 1.2), segments=6, rings=3)
        m.chapa("Gravata", RED, [(-0.12, 3.92), (0.12, 3.92), (0.22, 2.7), (0, 2.42), (-0.22, 2.7)], 0.4, 0.5)
        with m.em((0.42, 2.72, -1.0), (-18, 0, 8)):  # a senha
            m.box("Papel", WHITE, (0.7, 0.96, 0.06), bevel=0.0)
            m.box("Gravata", RED, (0.72, 0.2, 0.08), pos=(0, 0.3, 0), bevel=0.0)
    # a maleta, no lugar vazio
    with m.em((-1.35, 2.42, -0.1), (0, 12, 0)):
        m.almofada("Maleta", MALETA, 1.5, 1.05, 0.5, r=0.24, chanfro=0.1, pos=(0, 0, 0.23), passos=2)  # as costas dela, no encosto, ninguém vê
        m.sweep("Maleta", MALETA, [(-0.3, 0.5, 0), (-0.24, 0.72, 0), (0.24, 0.72, 0), (0.3, 0.5, 0)], 0.07, segments=4, caps=False)
        m.box("Ouro", GOLD, (0.3, 0.2, 0.08), pos=(0, 0.16, -0.28), bevel=0.0, **METAL)


def arvore_de_dinheiro(m):
    """Aqui dinheiro dá em árvore: o vaso azul com a copa de notas e umas moedas maduras."""
    m.lathe("Faixa", NAVY, [(0.74, 0.0), (1.12, 1.46)], segments=10)
    m.lathe("Ouro", GOLD, [(1.12, 1.4), (1.3, 1.5), (1.3, 1.76), (1.02, 1.8), (1.0, 1.6)], segments=10, **METAL)
    m.disco("Madeira", MADEIRA, (0, 1.62, 0), 1.06, n=10)
    m.sweep("Madeira", MADEIRA, [(0, 1.5, 0), (0.16, 2.6, 0.05), (-0.06, 3.7, 0), (0.0, 4.9, 0)], [0.28, 0.22, 0.19, 0.12], segments=5)
    copa = [(5.35, 0.15, 30, 4, 45), (4.6, 0.35, 4, 6, 10), (3.75, 0.4, -20, 6, 40)]  # (altura, onde a nota começa, quanto ela sobe em graus, quantas, fase)
    for alto, comeca, sobe, quantas, fase in copa:
        for k in range(quantas):
            volta = fase + 360 * k / quantas
            a = math.radians(volta)
            tom = (BILL, BILL_LIGHT)[(k + quantas) % 2]
            with m.em((comeca * math.cos(a), alto + 0.12 * (k % 2), comeca * math.sin(a)), (0, -volta, 0)), m.em(rot=(10 * (-1) ** k, 0, sobe)):
                for lado in (1, -1):
                    y = 0.012 * lado
                    m.linhas("Nota", tom, [[(x, y + h, z) for z in (-0.5, 0.5)] for x, h in ((0, 0.0), (1.0, 0.16), (1.95, -0.1))], para=(0, lado, 0))
                m.linhas("Papel", PALE, [[(x, h + 0.026, z) for z in (-0.27, 0.27)] for x, h in ((0.72, 0.115), (1.0, 0.16), (1.35, 0.07))], para=(0, 1, 0))
    for k, (x, y, z) in enumerate(((1.0, 3.3, -0.9), (-1.0, 3.5, -1.0), (0.1, 4.2, -1.5))):
        with m.em((x, y, z), (0, 40 * k, 0)):
            m.giro("Ouro", GOLD, [(0, -0.08), (0.42, -0.08), (0.42, 0.08), (0, 0.08)], 7, **METAL)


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
    return [saguao(), porta(), parede(), sala(), montanha(), pilha_nota(), pilha_moeda(), pilha_ouro(), furadeira(), relogio(), tubo(), robo_corpo(), robo_base(), robo_braco(), robo_mao(), robo_perna(), robo_pe()]


if __name__ == "__main__":
    lp.run(build)
