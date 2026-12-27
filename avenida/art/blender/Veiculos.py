"""OS VEÍCULOS DA CORRIDA: o que as taças abrem (Config.Rides; Shared/RideRules decide o quê, Game/Rides solda no boneco, Shared/RideMoves faz andar).

  VeicBicicleta   a cargueira da padaria: roda pequena na frente e grande atrás, cesta trançada de pão quentinho, buzina de fom-fom, fitinha no guidão, para-barro de
                  calçadão e, na garupa, um pombo mascarado que vai de carona comendo o pão

Quadro de todos: a origem no chão, no meio; a frente para -Z, a direita para +X. Desenhados no tamanho do boneco R15 padrão (o quadril a 2,19 do chão): o servidor
estica para quem é maior ou menor. O que se mexe tem rótulo só dele: junta() marca o ponto do giro e com quem a peça vai junto. ponto() marca onde o corpo da pessoa
encosta (o pedal, o punho, o assento). Os dois vão para o Shared/RideShapes.luau, que este arquivo escreve (escreve()): a conta do movimento e o teste usam os números
do desenho. Outro arquivo de veículos usa a mesma classe Veiculo e escreve o dele: escreve(MODELOS, arquivo, nome).

Rodar: python3 avenida/art/blender/build_all.py Veiculos"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import Corrida  # noqa: E402
from Caes import calota, casco, deitada, em_pe, frente, pele  # noqa: E402
from LojinhasKit import C, shape_placa  # noqa: E402
from Malas import Peca, Q, shape_aneis, voltas  # noqa: E402

VIEW = (-1.1, 0.5, -1.2)
SHAPES = os.path.normpath(os.path.join(HERE, "..", "..", "src", "ReplicatedStorage", "Shared", "RideShapes.luau"))

TINTA, BRANCO, CREME = C("22253C"), C("FFFFFF"), C("FFF1D6")
CROMO, OURO, VERMELHO = C("D5DEEE"), C("FFC634"), C("EE3D3D")
NEON, VIDRO = dict(material="Neon"), dict(material="Glass")

JUNTAS = {}  # modelo -> {rótulo: (ponto, com quem vai junto ou None)}
PONTOS = {}  # modelo -> {nome: (ponto, rótulo da peça em que ele mora ou None)}
RESERVA = {}  # modelo -> [(rótulo, cor, centro, tamanho)]: as bolas esticadas que aparecem enquanto o modelo não foi enviado


class Veiculo(Peca):
    def __init__(self, nome, limite=2500, view=VIEW, liso=118):
        """liso: até quantos graus a dobra não aparece. Alto assim, o pneu de poucos lados sai redondo; a chapa continua reta porque a sombra pesa pela área."""
        super().__init__(nome, limite, view=view)
        self.sharp = math.radians(liso)
        JUNTAS[nome], PONTOS[nome], RESERVA[nome] = {}, {}, []

    def junta(self, rotulo, onde, pai=None, eixo=(1, 0, 0)):
        """A peça `rotulo` gira em volta de `onde` e vai junto com `pai`. Chame antes de desenhar; o pai vem antes do filho."""
        if pai is not None and pai not in JUNTAS[self.name]:
            raise ValueError(f"{self.name}: {rotulo} veio antes de {pai}")
        self.spin(rotulo, onde, eixo)
        JUNTAS[self.name][rotulo] = (tuple(round(float(c), 4) for c in onde), pai)

    def ponto(self, nome, onde, rotulo=None):
        PONTOS[self.name][nome] = (tuple(round(float(c), 4) for c in onde), rotulo)

    def reserva(self, rotulo, cor, centro, tamanho):
        RESERVA[self.name].append((rotulo, cor, centro, tamanho))

    def build_files(self, out_dir=lp.OUT, render=True):
        """O teto vale para o que vai para o Roblox: a barriga do pão dentro da cesta e a ponta do cano dentro do outro saem no alívio (hidden.py)."""
        teto, self.limit = self.limit, int(self.limit * 1.25)
        stats = super().build_files(out_dir, render)
        self.limit = stats["limit"] = teto
        if stats["triangles"] > teto:
            raise SystemExit(f"{self.name}: {stats['triangles']} triângulos depois do alívio (limite {teto})")
        return stats


# ------------------------------------------------------------------------------------------------------------------------------- o pincel


def shape_anel(bm, perfil, dentro, seg=18, fecha=True):
    """Um anel em volta do eixo X (pneu, aro, cubo): perfil [(x, raio)]; dentro: o (x, raio) do miolo, para saber o lado de fora."""
    vs = [[bm.verts.new((x, r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg))) for k in range(seg)] for x, r in perfil]
    for i in range(len(perfil) if fecha else len(perfil) - 1):
        j = (i + 1) % len(perfil)
        (x0, r0), (x1, r1) = perfil[i], perfil[j]
        fora = -(r1 - r0) * ((x0 + x1) / 2 - dentro[0]) + (x1 - x0) * ((r0 + r1) / 2 - dentro[1]) > 0
        for k in range(seg):
            q = (k + 1) % seg
            f = (vs[i][k], vs[i][q], vs[j][q], vs[j][k])
            bm.faces.new(f if fora else f[::-1])


def pneu(q, label, cor, onde, raio, tubo, seg=22, lados=4, chato=1.0):
    """O pneu gordo: um anel redondo de raio `raio` por fora, aberto por dentro (o aro tampa)."""
    passos = [math.radians(-112 + 224 * i / (lados - 1)) for i in range(lados)]
    perfil = [(tubo * chato * math.sin(a), raio - tubo + tubo * math.cos(a) / math.cos(math.radians(112 / (lados - 1)))) for a in passos]
    q.aberta(label, cor, shape_anel, onde, perfil=perfil, dentro=(0, raio - tubo), seg=seg, fecha=False)


def cano(q, label, cor, pts, raios, lados=6, tampa=(False, False), material=""):
    """Um tubo que passa pelos pontos, aberto onde se enterra em outra peça."""
    raios = raios if isinstance(raios, (list, tuple)) else [raios] * len(pts)
    q.aberta(label, cor, shape_aneis, aneis=voltas(pts, raios, lados), tampa0=tampa[0], tampa1=tampa[1], material=material)


def macio(pts, n=3, raios=None):
    return Corrida.curva(pts, n, raios)


def fita(q, label, cor, linha, larg, para=(0, 1, 0), afina=0.7, costas=True):
    """Um pano estreito que segue a linha, com as duas faces (costas=False: só a da frente): linha [ponto]; para: para onde a face olha."""
    cima, baixo = [], []
    for i, p in enumerate(linha):
        a, b = Vector(linha[max(i - 1, 0)]), Vector(linha[min(i + 1, len(linha) - 1)])
        lado = (b - a).cross(Vector(para)).normalized() * larg / 2 * (1 - (1 - afina) * i / (len(linha) - 1))
        n = lado.cross(b - a).normalized() * 0.012
        cima.append([tuple(Vector(p) - lado + n), tuple(Vector(p) + lado + n)])
        baixo.append([tuple(Vector(p) + lado - n), tuple(Vector(p) - lado - n)])
    for lado_ in (cima, baixo) if costas else (cima,):
        bm = bmesh.new()
        vs = [[bm.verts.new(v) for v in l] for l in lado_]
        for a, b in zip(vs, vs[1:]):
            bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.normal_update()
        quer = Vector(para) if lado_ is cima else -Vector(para)
        if sum((f.normal * f.calc_area()).dot(quer) for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bmesh.ops.transform(bm, matrix=q.at, verts=bm.verts)
        Corrida.cola(q.m, q.label or label, cor, "", bm)


def ovo(q, label, cor, onde, meios, rot=(0, 0, 0), seg=8, aneis=5, material=""):
    q.add(label, cor, lp.shape_sphere, lp.place(onde, rot), material, radius=1.0, segments=seg, rings=aneis, scale=meios)


def paralama(q, label, cor, eixo, raio, de, ate, larg, n=9, alto=0.07):
    """A capa da roda: do ângulo `de` ao `ate` (graus; 0 = para a frente, 90 = em cima, 180 = para trás), com as beiradas viradas para baixo."""
    aneis = []
    for i in range(n + 1):
        a = math.radians(de + (ate - de) * i / n)
        d = Vector((0, math.sin(a), -math.cos(a)))
        k = 1.0 if 0 < i < n else 0.86  # as pontas fecham um pouco
        aneis.append([tuple(Vector(eixo) + d * r + Vector((x * larg * k, 0, 0))) for x, r in
                      ((-0.5, raio - alto), (-0.26, raio + alto), (0.26, raio + alto), (0.5, raio - alto))])
    q.aberta(label, cor, shape_aneis, aneis=aneis, tampa0=True, tampa1=True)


def shape_pao(bm, perfil, seg, chato, inteiro):
    """A casca do pão, deitada no eixo Z. inteiro=False: sem a barriga, que fica enterrada nos outros pães."""
    aneis = [[bm.verts.new((r * math.cos(2 * math.pi * (i + 0.5) / seg), r * chato * math.sin(2 * math.pi * (i + 0.5) / seg), z)) for i in range(seg)] if r > 1e-6 else [bm.verts.new((0, 0, z))] for r, z in perfil]
    for a, b in zip(aneis, aneis[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            meio = math.sin(2 * math.pi * (i + 1) / seg)
            if meio < -0.45 and not inteiro:
                continue
            f = (a[0], b[i], b[j]) if len(a) == 1 else (a[i], b[0], a[j]) if len(b) == 1 else (a[i], b[i], b[j], a[j])
            bm.faces.new(f[::-1])


def pao(q, label, casca_, miolo, pos, rot, comp, raio, cortes=1, seg=8, chato=0.82, inteiro=False):
    """Pão francês (um corte só, no comprido) ou baguete (três cortes de lado): a casca dourada estufada e a pestana clara do corte."""
    p = Q(q, pos, rot)
    u = (0.0, 0.07, 0.30, 0.70, 0.93, 1.0) if cortes > 1 else (0.0, 0.14, 0.5, 0.86, 1.0)
    f = (0.0, 0.66, 1.0, 1.0, 0.66, 0.0) if cortes > 1 else (0.0, 0.74, 1.0, 0.74, 0.0)
    p.aberta(label, casca_, shape_pao, perfil=[(raio * b, comp * (a - 0.5)) for a, b in zip(u, f)], seg=seg, chato=chato, inteiro=inteiro)
    for i in range(cortes):
        z = comp * (0.0 if cortes == 1 else (i - (cortes - 1) / 2) * 0.235)
        larg, longo = (raio * 0.3, comp * 0.30) if cortes == 1 else (raio * 0.22, raio * 0.72)
        s = Q(p, (0, raio * chato * 0.9, z), (0, 0 if cortes == 1 else 52, 0), (larg, 0.09, longo))
        s.dome(label, miolo, 1.0, 1.0, segments=6, rings=1)


# ----------------------------------------------------------------------------------------------------------------------------- 1. a bicicleta

AZUL, VIME, COURO, CASCA = C("12B5B0"), C("F0C27C"), C("8E4E27"), C("DF8A34")
PENA, BICO = C("8FA6DC"), C("F2A23A")

BIKE = dict(tras=(0, 0.98, 1.72), raio_t=0.98, frente=(0, 0.72, -1.92), raio_f=0.72, meio=(0, 0.98, 0.15), manivela=0.42, pedal_x=0.62, selim=(0, 2.16, 0.66), punho=(1.17, 3.40, -0.80))


def pombo_de_carona(m, onde):
    """O pombo mascarado da garupa: gordo, de costas para quem pedala, com um pão francês inteiro no bico. É ele que a câmera de quem joga vê."""
    q = Q(m, onde, (0, 180, 0), 1.08, label="Pombo")
    n = 9
    aneis = [em_pe(0.24, 0.52, 0.12, 0.05, 0.05, -10, n=n), em_pe(0.27, 0.30, 0.27, 0.15, 0.18, 0, n=n), em_pe(0.34, 0.02, 0.375, 0.27, 0.32, 16, n=n), em_pe(0.47, -0.19, 0.36, 0.27, 0.33, 46, n=n),
             em_pe(0.70, -0.27, 0.25, 0.21, 0.23, 78, n=n), em_pe(0.83, -0.28, 0.285, 0.26, 0.26, 90, n=n), em_pe(1.07, -0.28, 0.275, 0.25, 0.25, 90, n=n), em_pe(1.20, -0.265, 0.17, 0.155, 0.155, 90, n=n)]
    # a máscara: a faixa escura dá a volta na cabeça inteira, com o nó atrás
    pele(q, "Pombo", aneis, lambda i, k: TINTA if i == 5 else PENA, pontas=((0, 0.27, 0.70), (0, 1.25, -0.26)))
    for s in (-1, 1):
        ovo(q, "Pombo", PENA, (s * 0.335, 0.42, 0.09), (0.10, 0.20, 0.38), (14, s * 6, s * 10), seg=6, aneis=4)  # a asa fechada
        olho = Q(q, (s * 0.128, 0.955, -0.505), (0, s * -24, 0))
        olho.dome("Pombo", BRANCO, 0.112, 0.075, rot=(-90, 0, 0), segments=7, rings=2)
        olho.dome("Pombo", TINTA, 0.062, 0.04, pos=(s * -0.02, 0.0, -0.058), rot=(-90, 0, 0), segments=6, rings=1)
        fita(q, "Pombo", TINTA, [(s * 0.02, 0.95, -0.05), (s * 0.13, 0.90, 0.22)], 0.12, (s * 0.35, 1, 0.3), 1.0)  # as duas pontas do nó
    q.dome("Pombo", TINTA, 0.075, 0.24, pos=(0, 0.80, -0.50), rot=(-94, 0, 0), segments=5, rings=1)
    pao(q, "Pombo", BICO, BRANCO, (0.10, 0.755, -0.80), (-24, 74, 0), 0.74, 0.19, seg=7, inteiro=True)


def bicicleta():
    m = Veiculo("VeicBicicleta")
    b = BIKE
    eixo = lambda y: b["frente"][2] + 0.28 * (y - b["frente"][1])  # a linha da direção: do eixo da roda da frente até o guidão
    m.junta("Guidao", (0, 2.1, eixo(2.1)), None, (0, 1, 0.28))
    m.junta("RodaF", b["frente"], "Guidao")
    m.junta("RodaT", b["tras"])
    m.junta("Pedivela", b["meio"])
    r, px = b["manivela"], b["pedal_x"]
    m.junta("PedalD", (px, b["meio"][1], b["meio"][2] - r), "Pedivela")
    m.junta("PedalE", (-px, b["meio"][1], b["meio"][2] + r), "Pedivela")
    ponta = (1.24, 3.385, -0.46)  # onde as fitas nascem, na ponta de trás do punho
    for l in "ABC":
        m.junta("Fita" + l, (0, ponta[1], ponta[2]), "Guidao")
    m.junta("Pombo", (0, 2.10, 1.82))
    for s, l in ((1, "D"), (-1, "E")):
        m.ponto("Pe" + l, (s * px, b["meio"][1] + 0.065, b["meio"][2] - s * r), "Pedal" + l)
        m.ponto("Mao" + l, (s * b["punho"][0], b["punho"][1], b["punho"][2]), "Guidao")
    m.ponto("Assento", b["selim"])
    q = Q(m)

    # as rodas: pneu gordo, aro creme, raio grosso e o cubo
    for label, onde, raio, seg in (("RodaT", b["tras"], b["raio_t"], 24), ("RodaF", b["frente"], b["raio_f"], 20)):
        pneu(q, label, TINTA, onde, raio, 0.155, seg=seg)
        dentro = raio - 0.25
        q.aberta(label, CREME, shape_anel, onde, perfil=[(-0.13, dentro + 0.05), (0.0, dentro - 0.075), (0.13, dentro + 0.05)], dentro=(0, dentro + 0.1), seg=seg, fecha=False)
        for i in range(4):
            a = math.pi * i / 4
            d = Vector((0, math.cos(a), math.sin(a))) * (dentro - 0.02)
            cano(q, label, CREME, [tuple(Vector(onde) - d), tuple(Vector(onde) + d)], 0.042, 3)
        q.lathe(label, CREME, [(0.0, -0.18), (0.13, -0.14), (0.13, 0.14), (0.0, 0.18)], pos=onde, rot=(0, 0, 90), segments=5)

    # o quadro: o tubo de cima desce numa barriga (bicicleta de vó), o de baixo segura a chapa do padeiro
    meio, selim = Vector(b["meio"]), Vector((0, 1.80, 0.50))
    cano(q, "Quadro", AZUL, macio([tuple(selim), (0, 1.67, -0.15), (0, 1.70, -0.85), (0, 2.03, eixo(2.03))], 2), 0.092, 5)
    cano(q, "Quadro", AZUL, macio([tuple(meio), (0, 1.05, -0.80), (0, 1.52, eixo(1.52))], 2), 0.105, 5)
    cano(q, "Quadro", AZUL, [tuple(meio), (0, 1.90, 0.53)], 0.095, 5)
    cano(q, "Quadro", AZUL, [(0, 1.42, eixo(1.42)), (0, 2.22, eixo(2.22))], 0.135, 6, (True, True))
    cano(q, "Quadro", AZUL, [(-0.19, *b["meio"][1:]), (0.19, *b["meio"][1:])], 0.17, 6, (True, True))
    for s in (-1, 1):
        cano(q, "Quadro", AZUL, [(s * 0.08, 0.98, 0.2), (s * 0.23, 0.97, 0.75), (s * 0.23, 0.98, 1.76)], 0.058, 4, (False, True))
        cano(q, "Quadro", AZUL, [(s * 0.06, 1.76, 0.52), (s * 0.23, 1.62, 0.78), (s * 0.23, 0.98, 1.70)], 0.05, 4)
    # a chapa: o pão em relevo dos dois lados
    contorno = lp.rounded_outline([(-0.60, 0.19), (0.40, 0.20), (0.33, -0.27), (-0.34, -0.23)], 0.13, 1)
    q.add("Quadro", CREME, lp.shape_prism, lp.place((0, 1.425, -0.32)), outline=contorno, depth=0.17, plane="ZY")
    for s in (-1, 1):
        lado = Q(q, (s * 0.085, 1.425, -0.42), (0, s * -90, 0))
        lado.dome("Quadro", CASCA, 1.0, 1.0, rot=(-90, 0, 0), scale=(0.25, 0.05, 0.125), segments=8, rings=1)
    # o cobre-corrente, do pedal até a roda
    guarda = lp.rounded_outline([(-0.30, 0.25), (0.10, 0.30), (1.66, 0.17), (1.66, -0.13), (0.10, -0.29), (-0.30, -0.25)], [0.2, 0.2, 0.14, 0.14, 0.2, 0.2], 1)
    q.aberta("Quadro", CREME, shape_placa, (0.17, 0.98, 0.15), (0, 90, 0), contorno=[(-z, y) for z, y in guarda], fundo=0.09, costas=False)

    # os para-lamas e o para-barro de calçadão
    paralama(q, "Quadro", CREME, b["tras"], 1.10, 10, 200, 0.42, n=8)
    paralama(q, "Quadro", CREME, b["frente"], 0.83, 40, 178, 0.44, n=5)
    barro = [(-0.19, 0.12), (0.19, 0.12), (0.25, -0.40), (0.0, -0.50), (-0.25, -0.40)]
    q.add("Quadro", CREME, lp.shape_prism, lp.place((0, 0.66, 2.765), (14, 0, 0)), outline=barro, depth=0.05, plane="XY")
    for y in (-0.09, -0.26):
        onda = [(x, y + 0.05 * math.sin(x * 15), 0) for x in (-0.21, -0.105, 0, 0.105, 0.21)]
        fita(Q(q, (0, 0.66, 2.80), (14, 0, 0)), "Quadro", COURO, onda, 0.085, (0, 0, 1), 1.0, costas=False)

    # a garupa cromada
    for s in (-1, 1):
        cano(q, "Cromo", CROMO, [(s * 0.12, 1.86, 0.70), (s * 0.28, 2.06, 1.08), (s * 0.28, 2.07, 2.30), (0, 2.07, 2.50)], 0.045, 4)
        cano(q, "Cromo", CROMO, [(s * 0.28, 2.05, 2.0), (s * 0.24, 1.0, 1.76)], 0.036, 3)
    cano(q, "Cromo", CROMO, [(-0.27, 2.06, 1.30), (0.27, 2.06, 1.30)], 0.036, 3)

    # o selim de couro no canote
    sela = [(0.24, 0.13, 0.10, 0.08, 2.09), (0.50, 0.21, 0.10, 0.10, 2.08), (0.80, 0.40, 0.12, 0.13, 2.09), (1.02, 0.43, 0.12, 0.12, 2.12), (1.15, 0.27, 0.08, 0.08, 2.13)]
    pele(q, "Couro", [em_pe(y, z, a, c1, b1, 0, n=9, e=2.3) for z, a, c1, b1, y in sela], COURO, pontas=((0, 2.09, 0.15), (0, 2.13, 1.19)))
    cano(q, "Cromo", CROMO, [(0, 1.78, 0.49), (0, 2.02, 0.58)], 0.065, 5)
    for s in (-1, 1):
        cano(q, "Cromo", CROMO, [(0, 1.84, 0.52), (s * 0.24, 1.86, 0.92), (s * 0.24, 2.06, 0.98)], 0.05, 4)

    # o pedivela: a coroa e os dois braços; o pedal de borracha
    q.dome("Pedivela", CROMO, 0.31, 0.10, pos=(0.27, b["meio"][1], b["meio"][2]), rot=(0, 0, -90), segments=12, rings=2)
    cano(q, "Pedivela", CROMO, [(-0.42, *b["meio"][1:]), (0.42, *b["meio"][1:])], 0.075, 4, (True, True))
    for s, l in ((1, "D"), (-1, "E")):
        x = s * 0.37
        cano(q, "Pedivela", CROMO, [(x, b["meio"][1], b["meio"][2] + s * 0.07), (x + s * 0.02, b["meio"][1], b["meio"][2] - s * (r + 0.04))], [0.09, 0.065], 4, (True, True))
        q.add("Pedal" + l, TINTA, lp.shape_prism, lp.place((s * px, b["meio"][1], b["meio"][2] - s * r)), outline=[(-0.18, 0.065), (0.18, 0.065), (0.15, -0.065), (-0.15, -0.065)],
              depth=0.46, plane="ZY")

    # a cesta trançada: dois tons de vime que passam um por cima do outro, a boca com a trança grossa, e o pão quentinho
    n, cz, linhas = 16, -2.42, [(1.68, 0.64, 0.47), (1.90, 0.73, 0.535), (2.12, 0.80, 0.59), (2.34, 0.865, 0.635), (2.56, 0.915, 0.675), (2.78, 0.955, 0.71)]
    aneis = []
    for i, (y, a, f) in enumerate(linhas):
        v = deitada(y, a, f, f, z=cz, n=n, e=3.0)
        aneis.append([tuple(Vector(p) + (Vector(p) - Vector((0, y, cz))) * (0.022 if (i + k) % 2 else -0.022)) for k, p in enumerate(v)])
    pele(q, "Cesta", aneis, lambda i, k: CASCA if (i + k) % 2 else VIME)
    q.aberta("Cesta", COURO, shape_aneis, aneis=[deitada(2.80 + dy, 0.965 + d, 0.72 + d, 0.72 + d, z=cz, n=n, e=3.0) for dy, d in ((-0.11, 0.02), (0.0, 0.10), (0.10, 0.01), (0.0, -0.08))])
    pele(q, "Cesta", [deitada(2.80, 0.885, 0.64, 0.64, z=cz, n=n, e=3.0)], COURO, pontas=((0, 2.62, cz), None), centros=[(0, 2.0, cz)])
    for s in (-1, 1):  # o ferro que segura a cesta no quadro
        cano(q, "Cromo", CROMO, [(s * 0.10, 1.50, eixo(1.5)), (s * 0.40, 1.64, -2.02), (s * 0.42, 1.65, -2.86)], 0.055, 3, (False, True))
    pao(q, "Pao", CASCA, CREME, (-0.34, 3.04, -2.34), (34, 18, 8), 1.70, 0.25, 3, seg=7, inteiro=True)
    pao(q, "Pao", CASCA, CREME, (0.40, 2.96, -2.46), (4, -20, -16), 1.40, 0.24, 3, seg=7)
    pao(q, "Pao", CASCA, CREME, (-0.36, 2.90, -2.88), (12, 74, 6), 0.80, 0.27, seg=7)
    pao(q, "Pao", CASCA, CREME, (0.34, 2.90, -2.94), (12, 104, -4), 0.78, 0.27, seg=7)
    pao(q, "Pao", CASCA, CREME, (0.44, 2.90, -2.02), (-10, 66, -8), 0.78, 0.27, seg=7)

    # o garfo, o guidão de passeio, os punhos, a buzina de fom-fom
    alto = eixo(2.86)
    for s in (-1, 1):
        cano(q, "Guidao", CROMO, [(0, 1.52, eixo(1.52)), (s * 0.25, 1.32, eixo(1.32)), (s * 0.255, 0.70, b["frente"][2])], 0.064, 4, (False, True))
        cano(q, "Guidao", CROMO, [(0, 2.86, alto), (s * 0.34, 2.93, alto - 0.13), (s * 0.76, 3.20, alto - 0.12), (s * 1.02, 3.37, alto + 0.04), (s * 1.13, 3.40, -1.0)], 0.07, 5)
        cano(q, "Guidao", VERMELHO, [(s * 1.115, 3.41, -1.10), (s * 1.18, 3.40, -0.80), (s * 1.24, 3.385, -0.46)], [0.115, 0.15, 0.115], 5, (True, True))
    cano(q, "Guidao", CROMO, [(0, 2.15, eixo(2.15)), (0, 2.94, eixo(2.94))], 0.09, 5, (False, True))
    fom = Q(q, (-0.56, 3.40, -1.42), (6, 8, 0))
    fom.aberta("Guidao", OURO, shape_aneis, aneis=[Corrida.volta((0, y, 0), 8, r1, r1) for y, r1 in ((0.0, 0.08), (0.36, 0.09), (0.55, 0.15), (0.68, 0.30), (0.45, 0.03))], rot=(-90, 0, 0))
    ovo(fom, "Guidao", VERMELHO, (0, 0, 0.17), (0.21, 0.21, 0.25), seg=7, aneis=4)

    # as fitinhas: cada cor é uma peça, com uma de cada lado, e cada uma treme no seu tempo
    for l, cor, dx, dy, comp, fase, vira in (("A", C("FFD23E"), 0.10, 0.10, 1.35, 0.0, 50), ("B", C("FF4F8B"), 0.27, -0.04, 1.15, 1.4, 20), ("C", C("35C36B"), 0.16, -0.24, 1.45, 2.6, 75)):
        for s in (-1, 1):
            linha = [(s * (ponta[0] + dx * t + 0.05 * math.sin(5 * t + fase)), ponta[1] + dy * t - 0.12 * t * t + 0.08 * math.sin(6.0 * t + fase) * t, ponta[2] + comp * t) for t in (0, 0.3, 0.65, 1.0)]
            fita(q, "Fita" + l, cor, linha, 0.19, (s * math.sin(math.radians(vira)), math.cos(math.radians(vira)), 0), 0.85)

    pombo_de_carona(m, (0, 2.08, 1.84))

    m.reserva("RodaT", TINTA, b["tras"], (0.32, 1.96, 1.96))
    m.reserva("RodaF", TINTA, b["frente"], (0.32, 1.44, 1.44))
    m.reserva("Quadro", AZUL, (0, 1.45, -0.5), (0.3, 0.9, 2.6))
    m.reserva("Quadro", AZUL, (0, 1.4, 0.9), (0.4, 1.0, 1.9))
    m.reserva("Couro", COURO, (0, 2.08, 0.66), (0.8, 0.26, 1.0))
    m.reserva("Guidao", CROMO, (0, 3.2, -1.2), (2.4, 0.3, 0.3))
    m.reserva("Guidao", CROMO, (0, 2.0, -1.5), (0.26, 2.0, 0.4))
    m.reserva("Cesta", VIME, (0, 2.25, cz), (2.0, 1.2, 1.5))
    m.reserva("Pao", CASCA, (0, 2.9, cz), (1.5, 0.7, 1.2))
    m.reserva("PedalD", TINTA, (px, b["meio"][1], b["meio"][2] - r), (0.44, 0.14, 0.38))
    m.reserva("PedalE", TINTA, (-px, b["meio"][1], b["meio"][2] + r), (0.44, 0.14, 0.38))
    m.reserva("Pombo", PENA, (0, 2.6, 1.86), (0.7, 1.0, 0.9))
    return m


# --------------------------------------------------------------------------------------------------------------------------------- o arquivo do jogo

MODELOS = [("Bicicleta", bicicleta)]


def luau(valor):
    if isinstance(valor, (tuple, list)):
        return "{ " + ", ".join(luau(v) for v in valor) + " }"
    if isinstance(valor, str):
        return '"%s"' % valor
    texto = ("%.4f" % valor).rstrip("0").rstrip(".") if isinstance(valor, float) else str(valor)
    return "0" if texto in ("-0", "") else texto


def texto(modelos=None, arquivo=SHAPES, de="Veiculos"):
    """O Shared/RideShapes.luau (ou o de outro arquivo de veículos): as juntas, os pontos e as peças de reserva, na ordem dos modelos [(id, função)], já desenhados."""
    out = ["-- %s: as juntas, os pontos do corpo e as peças de reserva dos veículos da corrida, tirados do desenho." % os.path.basename(arquivo).split(".")[0],
           "-- Escrito pelo art/blender/%s.py (build_all.py %s): NÃO MEXER À MÃO." % (de, de), "return {"]
    for id_, _ in modelos or MODELOS:
        nome = "Veic" + id_
        if nome not in JUNTAS:
            continue
        out.append("\t%s = {" % id_)
        out.append("\t\tJoints = {")
        for rotulo, (onde, pai) in JUNTAS[nome].items():
            out.append('\t\t\t{ Label = "%s", At = %s%s },' % (rotulo, luau([float(c) for c in onde]), ', Parent = "%s"' % pai if pai else ""))
        out.append("\t\t},\n\t\tPoints = {")
        for ponto, (onde, rotulo) in PONTOS[nome].items():
            out.append("\t\t\t%s = { At = %s%s }," % (ponto, luau([float(c) for c in onde]), ', On = "%s"' % rotulo if rotulo else ""))
        out.append("\t\t},\n\t\tBlocks = {")
        for rotulo, cor_, centro, tamanho in RESERVA[nome]:
            out.append('\t\t\t{ Name = "%s_%s", At = %s, Size = %s, Color = %s },' % (rotulo, lp.hexcolor(cor_), luau([float(c) for c in centro]), luau([float(c) for c in tamanho]), luau([int(lp.hexcolor(cor_)[i:i + 2], 16) for i in (0, 2, 4)])))
        out.append("\t\t},\n\t},")
    out.append("}\n")
    return "\n".join(out)


def escreve(modelos=None, arquivo=SHAPES, de="Veiculos"):
    if "PYTEST_CURRENT_TEST" in os.environ:  # o teste desenha para conferir, e não pode consertar sozinho o arquivo que confere
        return
    with open(arquivo, "w", encoding="utf-8") as f:
        f.write(texto(modelos, arquivo, de))


def build():
    modelos = [faz() for _, faz in MODELOS]
    escreve()
    return modelos


if __name__ == "__main__":
    lp.run(build)
