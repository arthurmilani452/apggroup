"""OS VEÍCULOS DA CORRIDA: o que as taças abrem (Config.Rides; Shared/RideRules decide o quê, Game/Rides solda no boneco, Shared/RideMoves faz andar).

  VeicBicicleta   a cargueira da padaria: roda pequena na frente e grande atrás, cesta trançada de pão quentinho, buzina de fom-fom, fitinha no guidão, para-barro de
                  calçadão e, na garupa, um pombo mascarado que vai de carona comendo o pão
  VeicPatinete    o remendado: cada pedaço veio de uma coisa. Guidão de cabo de vassoura, muita fita prateada, curativo na rachadura, uma roda grande e uma de patins, um
                  chinelo de freio, um cata-vento e, amarrado na proa, um patinho de borracha mascarado
  VeicHoverboard  a ARRAIA: a prancha que flutua é uma arraia-pintada de máscara e dente de ouro. Bate as asas, sobe-se nela por dois chinelos gigantes e o rabo
                  leva uma lâmpada de vidro acesa por dentro. Embaixo, dois anéis de luz e a cara de sorriso da barriga, que aparece na pirueta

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
from LojinhasKit import C, estrela, shape_placa  # noqa: E402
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


def mancha(q, label, cor, tree, x, z, rx, rz=None, giro=0.0, n=8, sobe=0.014, de_baixo=False, material=""):
    """Uma pinta que acompanha a superfície (casco()): cada ponto da volta assenta nela, `sobe` para fora. de_baixo: na barriga."""
    lado = -1 if de_baixo else 1

    def pousa(px, pz):
        p, normal, _, _ = tree.ray_cast(Vector((px, 9.0 * lado, pz)), Vector((0, -lado, 0)))
        if p is None:
            p, normal, _, _ = tree.find_nearest(Vector((px, 0.9, pz)))
        if normal.y * lado < 0:
            normal = -normal
        return p + normal * sobe
    rz, g = rz or rx, math.radians(giro)
    volta = [(rx * math.cos(2 * math.pi * k / n), rz * math.sin(2 * math.pi * k / n)) for k in range(n)]
    bm = bmesh.new()
    meio = bm.verts.new(pousa(x, z))
    borda = [bm.verts.new(pousa(x + u * math.cos(g) - v * math.sin(g), z + u * math.sin(g) + v * math.cos(g))) for u, v in volta]
    for k in range(n):
        f = (meio, borda[(k + 1) % n], borda[k])
        bm.faces.new(f if lado > 0 else f[::-1])
    Corrida.cola(q.m, q.label or label, cor, material, bm)


def adesivo(q, label, cor, tree, onde, olha, contorno, giro=0.0, sobe=0.012):
    """Um adesivo que acompanha a superfície (casco()): o contorno (u, v), visto por quem olha para ela de `olha`, projetado nela."""
    olha = Vector(olha).normalized()
    direita = Vector((0, 1, 0)).cross(olha).normalized()
    cima, g = olha.cross(direita), math.radians(giro)
    pts = [(0.0, 0.0)] + [(u * math.cos(g) - v * math.sin(g), u * math.sin(g) + v * math.cos(g)) for u, v in contorno]
    bm, vs = bmesh.new(), []
    for u, v in pts:
        de = Vector(onde) + direita * u + cima * v
        p, normal, _, _ = tree.ray_cast(de + olha * 0.8, -olha)
        if p is None:
            p, normal, _, _ = tree.find_nearest(de)
        vs.append(bm.verts.new(p + (normal if normal.dot(olha) > 0 else -normal) * sobe))
    for k in range(1, len(vs)):
        bm.faces.new((vs[0], vs[k], vs[k + 1 if k + 1 < len(vs) else 1]))
    bm.normal_update()
    if sum((f.normal * f.calc_area()).dot(olha) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    Corrida.cola(q.m, q.label or label, cor, "", bm)


def cinta(q, label, cor, onde, rx, ry, larg, grosso=0.03, de=-10, ate=190, n=9, rot=(0, 0, 0)):
    """Uma tira chata que abraça uma coisa redonda: o arco (graus, no plano XY dela) com a largura em Z."""
    aneis = []
    for i in range(n + 1):
        a = math.radians(de + (ate - de) * i / n)
        c, s_ = math.cos(a), math.sin(a)
        aneis.append([((rx + g) * c, (ry + g) * s_, z) for g, z in ((0, -larg / 2), (grosso, -larg / 2 + 0.01), (grosso, larg / 2 - 0.01), (0, larg / 2))])
    q.aberta(label, cor, shape_aneis, onde, rot, aneis=aneis, tampa0=True, tampa1=True)


def enrolada(q, label, cor, a, b, raio, voltas_=4, lados=7):
    """Fita adesiva enrolada num cano, de a até b: cada volta sobra um pouco sobre a outra."""
    a, b = Vector(a), Vector(b)
    pts, raios = [], []
    for i in range(voltas_ * 2 + 1):
        pts.append(tuple(a + (b - a) * i / (voltas_ * 2)))
        raios.append(raio * (0.9 if i in (0, voltas_ * 2) else 1.13 if i % 2 else 1.0))
    cano(q, label, cor, pts, raios, lados, (True, True))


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


# ------------------------------------------------------------------------------------------------------------------------------- 2. o patinete

ROSA, CABO, PRATA, LIMA = C("FF3F86"), C("EDBE7C"), C("C3CCDC"), C("9BE33C")
PATO, LARANJA, CURATIVO, ANIL, AMARELO = C("FFD23E"), C("FF8A1F"), C("FFC79E"), C("2F7BFF"), C("FFD23E")

PATINETE = dict(frente=(0, 0.44, -1.80), raio_f=0.44, tras=(0, 0.33, 1.70), raio_t=0.33, chao=0.50, inclina=0.19, punho=(0.98, 3.42, -1.22))


def patinho(m, onde, rot):
    """O patinho de borracha da proa: gordo, brilhando, de máscara de ladrão, amarrado com fita."""
    q = Q(m, onde, rot, 1.12, label="Pato")
    n = 10
    aneis = [em_pe(0.40, 0.42, 0.07, 0.04, 0.05, -24, n=n), em_pe(0.28, 0.30, 0.22, 0.12, 0.18, -8, n=n), em_pe(0.24, 0.06, 0.335, 0.21, 0.25, 8, n=n), em_pe(0.27, -0.16, 0.32, 0.24, 0.27, 34, n=n),
             em_pe(0.47, -0.21, 0.22, 0.20, 0.20, 80, n=n), em_pe(0.60, -0.21, 0.285, 0.27, 0.27, 90, n=n), em_pe(0.80, -0.21, 0.285, 0.27, 0.27, 90, n=n), em_pe(0.97, -0.20, 0.17, 0.16, 0.16, 90, n=n)]
    pele(q, "Pato", aneis, lambda i, k: TINTA if i == 5 else PATO, pontas=((0, 0.45, 0.50), (0, 1.03, -0.19)))
    for s in (-1, 1):
        ovo(q, "Pato", PATO, (s * 0.31, 0.30, 0.08), (0.08, 0.13, 0.22), (22, s * 8, s * 12), seg=7, aneis=4)
        olho = Q(q, (s * 0.135, 0.705, -0.448), (0, s * -26, 0))
        olho.dome("Pato", BRANCO, 0.105, 0.07, rot=(-90, 0, 0), segments=12, rings=2)
        olho.dome("Pato", TINTA, 0.058, 0.035, pos=(s * -0.018, 0.0, -0.055), rot=(-90, 0, 0), segments=9, rings=1)
    ovo(q, "Pato", LARANJA, (0, 0.575, -0.53), (0.15, 0.05, 0.16), (10, 0, 0), seg=9, aneis=4)
    ovo(q, "Pato", LARANJA, (0, 0.52, -0.49), (0.10, 0.035, 0.12), (-12, 0, 0), seg=7, aneis=4)
    q.dome("Pato", PATO, 0.06, 0.12, pos=(0, 1.0, -0.17), rot=(28, 0, 0), segments=6, rings=2)  # o topetinho
    return q


def patinete():
    m = Veiculo("VeicPatinete")
    b = PATINETE
    eixo = lambda y: b["frente"][2] + b["inclina"] * (y - b["frente"][1])  # a linha da direção
    chao = b["chao"]
    m.junta("Guidao", (0, 1.30, eixo(1.30)), None, (0, 1, b["inclina"]))
    m.junta("RodaF", b["frente"], "Guidao")
    m.junta("Catavento", (-1.16, 4.06, eixo(3.5) - 0.02), "Guidao", (0, 0, 1))
    m.junta("Pato", (0, 3.40, eixo(3.4) - 0.26), "Guidao")
    m.junta("Ponta", (0.10, 2.10, eixo(2.1) + 0.13), "Guidao")
    m.junta("Tabua", (0, 1.05, eixo(1.05)), None, (0, 1, b["inclina"]))  # a tábua dá a volta no cano, na manobra
    m.junta("RodaT", b["tras"], "Tabua")
    m.junta("Freio", (0, 0.68, 1.16), "Tabua")
    for s, l in ((1, "D"), (-1, "E")):
        m.ponto("Mao" + l, (s * b["punho"][0], b["punho"][1], b["punho"][2]), "Guidao")
    m.ponto("PeE", (-0.03, chao, -0.42), "Tabua")
    m.ponto("PeD", (0.03, chao, 0.74), "Tabua")
    m.ponto("PeFreio", (0, 0.86, 1.62), "Freio")
    q = Q(m)

    # as rodas, cada uma de um lugar: a grande de patinete, com estrela de cinco pontas, e a de patins, gorda e verde
    pneu(q, "RodaF", TINTA, b["frente"], b["raio_f"], 0.115, seg=20)
    q.aberta("RodaF", CREME, shape_anel, b["frente"], perfil=[(-0.10, 0.27), (0.0, 0.225), (0.10, 0.27)], dentro=(0, 0.4), seg=20, fecha=False)
    for i in range(5):
        a = 2 * math.pi * i / 5
        d = Vector((0, math.cos(a), math.sin(a)))
        cano(q, "RodaF", CREME, [tuple(Vector(b["frente"]) + d * 0.05), tuple(Vector(b["frente"]) + d * 0.27)], [0.075, 0.055], 4)
    q.lathe("RodaF", CREME, [(0.0, -0.15), (0.10, -0.12), (0.10, 0.12), (0.0, 0.15)], pos=b["frente"], rot=(0, 0, 90), segments=7)
    r = b["raio_t"]
    q.aberta("RodaT", LIMA, shape_anel, b["tras"], perfil=[(-0.13, 0.02), (-0.20, 0.13), (-0.195, r - 0.08), (-0.11, r), (0.11, r), (0.195, r - 0.08), (0.20, 0.13), (0.13, 0.02)], dentro=(0, 0.2), seg=16, fecha=False)

    # a tábua: uma peça só, que sobe num pescoço até o cano. Em cima, a lixa escura
    n = 12
    linhas = [(1.36, 0.40, 0.055, 0.06, 0.435, 0), (1.10, 0.475, 0.075, 0.085, 0.425, 0), (0.30, 0.49, 0.075, 0.09, 0.425, 0), (-0.70, 0.47, 0.075, 0.09, 0.425, 0), (-1.02, 0.35, 0.09, 0.09, 0.45, 16),
              (-1.26, 0.21, 0.11, 0.10, 0.60, 48), (-1.44, 0.155, 0.12, 0.11, 0.86, 68), (-1.56, 0.14, 0.12, 0.11, 1.16, 78)]
    aneis = [em_pe(y, z, a, cima, baixo, sobe, n=n, e=3.2, eb=2.6) for z, a, cima, baixo, y, sobe in linhas]
    pele(q, "Tabua", aneis, lambda i, k: TINTA if i in (1, 2) and k in (4, 5, 6, 7) else ROSA, pontas=((0, 0.435, 1.44), None))
    cano(q, "Tabua", ROSA, [(0, 0.80, eixo(0.80)), (0, 1.42, eixo(1.42))], 0.17, 9, (True, True))
    for s in (-1, 1):  # o garfinho que segura a roda de patins
        cano(q, "Tabua", ROSA, [(s * 0.27, 0.42, 1.20), (s * 0.28, 0.37, 1.48), (s * 0.275, 0.33, 1.76)], [0.075, 0.07, 0.065], 5, (False, True))
    cano(q, "Tabua", ROSA, [(-0.36, *b["tras"][1:]), (0.36, *b["tras"][1:])], 0.055, 6, (True, True))
    # a rachadura e os dois curativos em X; a fita que segura a tábua inteira
    topo = chao + 0.004
    for giro in (38, -42):
        c = Q(q, (0.05, topo + (0.012 if giro > 0 else 0), 0.17), (0, giro, 0))
        c.add("Tabua", CURATIVO, lp.shape_prism, lp.place((0, 0.008, 0)), outline=lp.rounded_outline([(-0.30, -0.085), (0.30, -0.085), (0.30, 0.085), (-0.30, 0.085)], 0.08, 2), depth=0.03, plane="XZ")
    c.add("Tabua", CURATIVO, lp.shape_prism, lp.place((0, 0.05, 0), (0, 40, 0)), outline=lp.rounded_outline([(-0.085, -0.085), (0.085, -0.085), (0.085, 0.085), (-0.085, 0.085)], 0.03, 1), depth=0.03, plane="XZ")
    q.aberta("Tabua", PRATA, shape_aneis, aneis=[em_pe(0.425, z, 0.505, 0.088, 0.10, 0, n=n, e=3.2, eb=2.6) for z in (-0.44, -0.66)])
    q.aberta("Tabua", PRATA, shape_aneis, aneis=[em_pe(y, z, a, 0.088, 0.10, 0, n=n, e=3.2, eb=2.6) for y, z, a in ((0.425, 1.22, 0.475), (0.425, 1.02, 0.495))])

    # o chinelo de freio, por cima da roda de trás
    f = Q(q, (0, 0.74, 1.66), (15, 180, 0))
    meia = [(0.0, 0.62), (0.20, 0.60), (0.33, 0.46), (0.38, 0.22), (0.35, -0.02), (0.30, -0.24), (0.29, -0.40), (0.20, -0.57)]
    sola = [(u, v) for u, v in meia] + [(0.0, -0.61)] + [(-u, v) for u, v in meia[:0:-1]]
    f.aberta("Freio", ANIL, shape_placa, rot=(-90, 0, 0), contorno=sola, fundo=0.11, borda=0.035)
    for s in (-1, 1):
        cano(f, "Freio", BRANCO, macio([(0.0, 0.08, -0.42), (s * 0.11, 0.24, -0.34), (s * 0.30, 0.24, -0.08), (s * 0.35, 0.07, 0.16)], 2), [0.045, 0.05, 0.055, 0.06, 0.06, 0.055, 0.05], 4)

    # o cano da direção: embaixo o de verdade, em cima um cabo de vassoura, e no meio a fita que junta os dois
    for s in (-1, 1):
        cano(q, "Guidao", ROSA, [(0, 1.02, eixo(1.02)), (s * 0.17, 0.90, eixo(0.90)), (s * 0.18, 0.44, b["frente"][2])], [0.07, 0.07, 0.055], 5, (False, True))
    cano(q, "Guidao", ROSA, [(0, 1.38, eixo(1.38)), (0, 1.92, eixo(1.92) + 0.02)], 0.105, 8)
    cano(q, "Guidao", CABO, [(0, 1.98, eixo(1.98) + 0.02), (0, 3.56, eixo(3.56))], 0.085, 8, (False, True))
    enrolada(q, "Guidao", PRATA, (0.01, 1.70, eixo(1.70) + 0.01), (0, 2.26, eixo(2.26) + 0.02), 0.145, 4, 8)
    barra = [(-1.24, 3.47, eixo(3.44) + 0.10), (-0.5, 3.45, eixo(3.44) + 0.03), (0.5, 3.41, eixo(3.44) + 0.03), (1.26, 3.37, eixo(3.44) + 0.10)]
    cano(q, "Guidao", CABO, barra, 0.08, 7, (True, True))
    enrolada(q, "Guidao", PRATA, (-0.20, 3.44, eixo(3.44) + 0.02), (0.20, 3.42, eixo(3.44) + 0.02), 0.135, 2, 8)
    # um punho é de bicicleta, o outro é só fita
    cano(q, "Guidao", VERMELHO, [(-1.28, 3.475, eixo(3.44) + 0.11), (-0.98, 3.465, eixo(3.44) + 0.075), (-0.72, 3.455, eixo(3.44) + 0.05)], [0.125, 0.14, 0.12], 8, (True, True))
    enrolada(q, "Guidao", PRATA, (0.74, 3.395, eixo(3.44) + 0.05), (1.22, 3.37, eixo(3.44) + 0.10), 0.125, 3, 8)
    fita(q, "Ponta", PRATA, [(0.10, 2.10, eixo(2.1) + 0.13), (0.15, 2.08, eixo(2.1) + 0.32), (0.13, 2.02, eixo(2.1) + 0.50), (0.19, 1.99, eixo(2.1) + 0.68)], 0.17, (0.95, 0.3, 0), 0.9)

    # o cata-vento na ponta do guidão: seis pás gordas e o miolo
    cx, cy, cz = -1.16, 4.06, eixo(3.5) - 0.02
    cano(q, "Guidao", CABO, [(cx, 3.44, cz + 0.12), (cx, cy + 0.02, cz + 0.07)], 0.032, 5, (False, True))
    for i in range(6):
        pa = Q(q, (cx, cy, cz), (0, 0, 60 * i))
        ovo(pa, "Catavento", (LIMA, ANIL)[i % 2], (0.055, 0.215, -0.01), (0.115, 0.195, 0.035), (0, 32, -14), seg=4, aneis=6)
    ovo(q, "Catavento", LARANJA, (cx, cy, cz), (0.085, 0.085, 0.085), seg=8, aneis=4)

    # a estrela colada no pescoço (quem anda vê) e, na frente do cano, o emblema: uma tampinha de garrafa
    adesivo(q, "Tabua", AMARELO, casco(m, "Tabua", cores=[ROSA]), (0.02, 0.62, -1.18), (0, 0.8, 0.6), estrela(0.16, 0.078), -14)
    tampa = Q(q, (0, 1.14, eixo(1.14) - 0.165), (-90 + math.degrees(math.atan(b["inclina"])), 0, 0))
    tampa.lathe("Tabua", PRATA, [(0.165, -0.08), (0.13, 0.045)], segments=12)
    tampa.dome("Tabua", AMARELO, 0.132, 0.035, pos=(0, 0.042, 0), segments=12, rings=1)

    p = patinho(m, (0, 3.28, eixo(3.4) - 0.30), (6, 0, 0))
    cinta(p, "Pato", PRATA, (0, 0.235, 0.04), 0.345, 0.235, 0.15, 0.022, -25, 205, 9)

    m.reserva("RodaF", TINTA, b["frente"], (0.26, 0.88, 0.88))
    m.reserva("RodaT", LIMA, b["tras"], (0.40, 0.66, 0.66))
    m.reserva("Tabua", ROSA, (0, 0.43, 0.20), (1.0, 0.24, 2.7))
    m.reserva("Tabua", ROSA, (0, 0.80, -1.42), (0.36, 0.9, 0.5))
    m.reserva("Freio", ANIL, (0, 0.76, 1.66), (0.72, 0.16, 1.2))
    m.reserva("Guidao", CABO, (0, 2.5, eixo(2.5)), (0.22, 2.3, 0.6))
    m.reserva("Guidao", CABO, (0, 3.43, eixo(3.44)), (2.5, 0.2, 0.24))
    m.reserva("Pato", PATO, (0, 3.60, eixo(3.4) - 0.36), (0.72, 0.62, 0.86))
    m.reserva("Pato", PATO, (0, 4.05, eixo(3.4) - 0.56), (0.62, 0.62, 0.62))
    m.reserva("Catavento", ANIL, (cx, cy, cz), (0.76, 0.76, 0.12))
    return m


# ----------------------------------------------------------------------------------------------------------------------------- 3. o hoverboard

ROXO, LILAS, BARRIGA = C("5B3FE4"), C("C9BBFF"), C("E9E4FF")
CIANO, VERDE = C("38F0FF"), C("1FB25A")
TAMPO = 1.04  # a altura de onde se pisa: a prancha flutua


def chinelo(q, label, onde, giro):
    """O chinelo gigante colado no lombo: a sola grossa amarela e a tira verde em V, com folga para o pé passar por dentro. O bico é o v +."""
    p = Q(q, onde, (0, giro, 0))
    meia = [(0.0, 0.80), (0.27, 0.77), (0.47, 0.60), (0.56, 0.32), (0.53, 0.0), (0.45, -0.30), (0.44, -0.52), (0.31, -0.74)]  # do bico ao calcanhar
    sola = Corrida.curva([(u, v, 0) for u, v in meia] + [(0.0, -0.80, 0)] + [(-u * (0.94 if v > 0 else 1.0), v, 0) for u, v in meia[:0:-1]], 1)
    p.aberta(label, AMARELO, shape_placa, rot=(-90, 0, 0), contorno=[(u, v) for u, v, _ in sola], fundo=0.13, borda=0.045, costas=False)
    for s in (-1, 1):
        cano(p, label, VERDE, macio([(0.0, 0.09, -0.58), (s * 0.12, 0.28, -0.54), (s * 0.50, 0.37, -0.20), (s * 0.55, 0.09, 0.22)], 2), [0.06, 0.075, 0.08, 0.095, 0.10, 0.09, 0.08], 4)


def hoverboard():
    """A ARRAIA. O lombo é reto no meio (y = TAMPO); as asas nascem dele e batem, a cabeça levanta um pouco e o rabo fino sai atrás com a lâmpada na ponta."""
    m = Veiculo("VeicHoverboard", view=(-0.95, 0.85, -1.25), liso=100)
    m.junta("Corpo", (0, 0.86, 0))
    for s, l in ((-1, "E"), (1, "D")):
        m.junta("Asa" + l, (s * 0.74, 0.86, 0.0), "Corpo", (0, 0, 1))
    m.junta("Rabo", (0, 0.88, 1.95), "Corpo", (0, 1, 0))
    m.junta("Ponta", (0, 0.92, 2.80), "Rabo", (0, 1, 0))
    q = Q(m)

    # o corpo: voltas atravessadas, de trás para a frente (z, meia largura, as costas, a barriga, a altura do meio)
    linhas = [(2.10, 0.12, 0.085, 0.08, 0.89), (1.80, 0.28, 0.15, 0.12, 0.88), (1.45, 0.54, 0.178, 0.17, 0.862), (1.05, 0.76, 0.18, 0.21, 0.86), (0.35, 0.90, 0.18, 0.24, 0.86),
              (-0.50, 0.93, 0.18, 0.245, 0.86), (-1.15, 0.92, 0.185, 0.235, 0.86), (-1.58, 0.88, 0.215, 0.22, 0.865), (-1.98, 0.79, 0.25, 0.20, 0.88), (-2.28, 0.63, 0.22, 0.175, 0.89), (-2.44, 0.44, 0.14, 0.12, 0.89)]
    n = 18
    aneis = [em_pe(y, z, a, cima, baixo, 0, n=n, e=2.7, eb=2.2) for z, a, cima, baixo, y in linhas]

    def cor(i, k):
        if k < 4 or k >= n - 4:
            return BARRIGA
        return TINTA if i == 7 else ROXO  # a máscara: a faixa escura na altura dos olhos
    pele(q, "Corpo", aneis, cor, pontas=((0, 0.89, 2.20), (0, 0.89, -2.50)))
    corpo = casco(m, "Corpo")

    # a cara: o olho de sapo em cima da máscara, o sorriso torto com um dente de ouro, os dois chifrinhos moles de arraia
    for s in (-1, 1):
        q.dome("Corpo", TINTA, 0.31, 0.34, pos=(s * 0.46, 1.02, -1.76), rot=(-6, 0, s * -8), segments=10, rings=3)
        o = Q(q, (s * 0.485, 1.20, -1.92), (26, s * -14, 0))
        o.dome("Corpo", BRANCO, 0.245, 0.16, rot=(-90, 0, 0), scale=(1, 1, 1.1), segments=13, rings=3)
        o.dome("Corpo", TINTA, 0.135, 0.07, pos=(s * -0.035, -0.015, -0.118), rot=(-90, 0, 0), scale=(1, 1, 1.1), segments=10, rings=2)
        o.dome("Corpo", BRANCO, 0.044, 0.03, pos=(s * -0.035 + 0.045, 0.035, -0.172), rot=(-90, 0, 0), segments=5, rings=1)
        # a pálpebra pesada de malandra
        o.add("Corpo", ROXO, lp.shape_dome, lp.place((0, 0.075, 0.03), (-14, 0, s * 9)) @ Matrix.Diagonal((1.0, 1.0, 0.86, 1.0)), radius=0.275, height=0.225, segments=11, rings=2)
        cano(q, "Corpo", ROXO, macio([(s * 0.50, 0.90, -2.10), (s * 0.60, 0.92, -2.46), (s * 0.56, 0.95, -2.78), (s * 0.40, 0.96, -2.96)], 2), [0.16, 0.17, 0.165, 0.15, 0.135, 0.11, 0.08], 5)
        ovo(q, "Corpo", LILAS, (s * 0.385, 0.96, -2.97), (0.095, 0.095, 0.095), seg=7, aneis=4)
    sorriso = macio([(-0.47, 0.99, -2.40), (-0.34, 0.87, -2.475), (-0.10, 0.815, -2.505), (0.16, 0.83, -2.505), (0.36, 0.90, -2.47), (0.48, 1.03, -2.385)], 2)
    cano(q, "Corpo", TINTA, sorriso, 0.045, 4, (True, True))
    for x, y, cor_, giro in ((-0.21, 0.755, BRANCO, 8), (0.25, 0.775, OURO, -10)):
        ovo(q, "Corpo", cor_, (x, y, -2.50), (0.088, 0.115, 0.055), (0, 0, giro), seg=7, aneis=4)

    # os chinelos: é neles que se sobe
    chinelo(q, "Corpo", (-0.04, TAMPO - 0.02, -0.88), -68)
    chinelo(q, "Corpo", (-0.04, TAMPO - 0.02, 0.90), -94)

    # as asas: voltas em pé, da raiz (dentro do corpo) para a ponta, que vira para cima
    estacoes = [(0.60, 0.86, -1.50, 1.12, 0.165), (0.95, 0.86, -1.36, 1.02, 0.135), (1.28, 0.865, -1.05, 0.90, 0.105), (1.60, 0.885, -0.62, 0.84, 0.08), (1.88, 0.92, -0.14, 0.84, 0.056), (2.10, 0.98, 0.32, 0.86, 0.034)]
    na = 10
    for s, l in ((-1, "E"), (1, "D")):
        asa = "Asa" + l
        voltas_ = []
        for x, y, z0, z1, h in estacoes:
            c, r = (z0 + z1) / 2, (z1 - z0) / 2
            voltas_.append([(s * x, y + h * math.sin(2 * math.pi * k / na) * (0.9 if math.sin(2 * math.pi * k / na) < 0 else 1.0), c - r * math.cos(2 * math.pi * k / na)) for k in range(na)])
        pele(q, asa, voltas_, lambda i, k: ROXO if k < na // 2 else BARRIGA, pontas=(None, (s * 2.20, 1.02, 0.68)))
        cano(q, asa, CIANO, [(s * x, y, z0 - 0.005) for x, y, z0, z1, h in estacoes] + [(s * 2.20, 1.02, 0.66)], [0.05, 0.05, 0.05, 0.046, 0.04, 0.034, 0.02], 4, material="Neon")
        pele_ = casco(m, asa)
        for x, z, r in ((1.14, -0.60, 0.135), (1.12, 0.46, 0.155), (1.46, -0.14, 0.12), (1.52, 0.46, 0.10), (1.80, 0.27, 0.08), (1.18, -0.06, 0.07)):
            mancha(q, asa, LILAS, pele_, s * x, z, r, n=11 if r > 0.09 else 8)
    for x, z, r in ((0.08, -1.38, 0.075), (-0.60, 0.0, 0.10), (0.60, 0.03, 0.09), (-0.16, 1.70, 0.06)):
        mancha(q, "Corpo", LILAS, corpo, x, z, r, n=9)

    # a cara da barriga: só aparece na pirueta (ou para quem está embaixo)
    for s in (-1, 1):
        mancha(q, "Corpo", TINTA, corpo, s * 0.30, -1.50, 0.075, 0.10, n=7, de_baixo=True)
        for i in range(3):
            mancha(q, "Corpo", ROXO, corpo, s * (0.50 - 0.05 * i), -0.62 + 0.20 * i, 0.16, 0.035, s * 14, n=6, de_baixo=True)
    cano(q, "Corpo", TINTA, macio([(-0.34, 0.655, -1.26), (-0.18, 0.625, -1.14), (0.18, 0.625, -1.14), (0.34, 0.655, -1.26)], 2), 0.03, 4)
    # os dois anéis de luz que fazem ela flutuar
    for z in (-0.35, 0.95):
        q.torus("Luz", CIANO, 0.36, 0.05, pos=(0, 0.625 if z < 0 else 0.655, z), segments=15, tube_segments=3, **NEON)

    # o rabo e a lâmpada: o vidro é transparente, e lá dentro está o fio aceso
    cano(q, "Rabo", ROXO, macio([(0, 0.89, 1.92), (0, 0.885, 2.35), (0, 0.92, 2.84)], 2), [0.13, 0.105, 0.09, 0.08, 0.072], 6)
    cano(q, "Ponta", ROXO, macio([(0, 0.915, 2.78), (0, 1.02, 3.10), (0, 1.27, 3.28), (0, 1.50, 3.24)], 2), [0.072, 0.066, 0.062, 0.058, 0.055, 0.05, 0.05], 6)
    luz = Q(q, (0, 1.49, 3.245), (-10, 0, 0))
    luz.lathe("Ponta", OURO, [(0.0, -0.02), (0.10, 0.0), (0.085, 0.05), (0.105, 0.09), (0.10, 0.17), (0.0, 0.17)], segments=8)
    luz.lathe("Ponta", CIANO, [(0.0, 0.15), (0.035, 0.18), (0.055, 0.30), (0.095, 0.40), (0.075, 0.50), (0.0, 0.54)], segments=7, **NEON)
    luz.lathe("Ponta", C("CFF8FF"), [(0.085, 0.15), (0.12, 0.23), (0.205, 0.34), (0.225, 0.45), (0.175, 0.57), (0.09, 0.635), (0.0, 0.65)], segments=10, **VIDRO)

    m.ponto("PeE", (-0.04, TAMPO + 0.115, -0.88), "Corpo")
    m.ponto("PeD", (-0.04, TAMPO + 0.115, 0.90), "Corpo")
    m.reserva("Corpo", ROXO, (0, 0.86, -0.3), (1.8, 0.42, 4.2))
    m.reserva("AsaE", ROXO, (-1.4, 0.88, -0.1), (1.7, 0.24, 1.9))
    m.reserva("AsaD", ROXO, (1.4, 0.88, -0.1), (1.7, 0.24, 1.9))
    m.reserva("Rabo", ROXO, (0, 0.9, 2.4), (0.24, 0.22, 1.1))
    m.reserva("Ponta", CIANO, (0, 1.6, 3.2), (0.42, 0.5, 0.42))
    m.reserva("Corpo", AMARELO, (0, 1.10, -0.88), (1.4, 0.16, 1.1))
    m.reserva("Corpo", AMARELO, (0, 1.10, 0.90), (1.4, 0.16, 1.1))
    m.reserva("Corpo", BRANCO, (-0.48, 1.2, -1.95), (0.42, 0.42, 0.3))
    m.reserva("Corpo", BRANCO, (0.48, 1.2, -1.95), (0.42, 0.42, 0.3))
    return m


# -------------------------------------------------------------------------------------------------------------- 4. a caixa que cai do céu com o prêmio

PINHO, MADEIRA, PALHA, PAPEL = C("EDB465"), C("C98A48"), C("FFE07A"), C("FFF3DC")
MICO, MICO_E, CARA = C("F68A22"), C("CE5C16"), C("FACE9E")  # o mesmo mico-leão da Cidade Neon (Entradas.py)
CAIXA = dict(meio=2.1, chao=0.32, alto=3.70, tampa=4.02, aba=8.85, topo=10.65, raio=4.1)


def folha(q, label, cor, contorno, onde=(0, 0, 0), giro=0.0, k=1.0):
    """Um carimbo chapado: o contorno (u, v) pintado numa tábua, de frente para o +Z do quadro."""
    bm = bmesh.new()
    pts = [Vector((u * k, v * k, 0)) for u, v in contorno]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    bm.faces.new([bm.verts.new(p) for p in pts])
    bmesh.ops.transform(bm, matrix=q.at @ lp.place(onde, (0, 0, giro)), verts=bm.verts)
    Corrida.cola(q.m, q.label or label, cor, "", bm)


def tira(linha, larg):
    """O contorno de um risco grosso que segue a linha [(u, v)]: a asa da taça."""
    a, b = [], []
    for i, p in enumerate(linha):
        d = (Vector(linha[min(i + 1, len(linha) - 1)]) - Vector(linha[max(i - 1, 0)])).normalized() * larg / 2
        a.append((p[0] - d.y, p[1] + d.x))
        b.append((p[0] + d.y, p[1] - d.x))
    return a + b[::-1]


def cupula(q, label, cores, raio, base, topo, gomos=8, sub=3, aba=0.46):
    """O pano do guarda-sol: gomos fofos entre as varetas, uma cor por vez, e a aba de bico redondo com as cores trocadas. Por dentro, o mesmo pano."""
    n, alto = gomos * sub, topo - base

    def volta(r, h, murcha, cai=0.0):
        out = []
        for k in range(n):
            u = (k % sub) / sub
            meio = math.sin(math.pi * u)  # 0 na vareta, 1 no meio do gomo
            a = 2 * math.pi * k / n
            out.append((raio * r * (1 - murcha * meio) * math.cos(a), base + alto * h - cai * (0.45 + 0.55 * meio), raio * r * (1 - murcha * meio) * math.sin(a)))
        return out
    fora = [volta(0.36, 0.93, 0.02), volta(0.70, 0.66, 0.035), volta(0.92, 0.27, 0.05), volta(1.0, 0.0, 0.06)]
    pele(q, label, fora, lambda i, k: cores[(k // sub) % 2], pontas=((0, topo, 0), None), centros=[(0, base - 2, 0)] * 4)
    pele(q, label, [volta(0.99, -0.02, 0.06)], lambda i, k: cores[(k // sub) % 2], pontas=((0, topo - 0.14, 0), None), centros=[(0, topo + 4, 0)])
    barra = [volta(1.0, 0.0, 0.06), volta(1.015, 0.0, 0.05, aba)]
    pele(q, label, barra, lambda i, k: cores[(k // sub + 1) % 2], centros=[(0, base, 0)] * 2)
    pele(q, label, [volta(0.99, -0.02, 0.06), volta(1.0, 0.0, 0.05, aba)], lambda i, k: cores[(k // sub + 1) % 2],
         centros=[[tuple(Vector(p) * 2 - Vector((0, p[1], 0))) for p in volta(1.0, 0.0, 0.05)]] * 2)


def mico_de_vigia(m, onde, mastro):
    """O mico-leão-dourado mascarado, de pé na tampa: uma mão no cabo do guarda-sol, a outra na testa, procurando onde pousar."""
    q = Q(m, onde, (0, 14, -11), 1.62, label="Mico")
    para = q.at.inverted()
    pega = [tuple(para @ Vector((mastro[0], y, mastro[1]))) for y in (onde[1] + 1.95,)][0]
    n = 9
    pele(q, "Mico", [deitada(y, a, f, t, z=z, n=n) for y, a, f, t, z in ((0.40, 0.20, 0.17, 0.20, 0.03), (0.54, 0.31, 0.27, 0.29, 0.02), (0.82, 0.33, 0.29, 0.27, 0.0), (1.10, 0.27, 0.22, 0.22, 0.0), (1.30, 0.20, 0.17, 0.17, 0.0))],
         MICO, pontas=((0, 0.34, 0.03), None))
    for s in (-1, 1):
        cano(q, "Mico", MICO, [(s * 0.17, 0.55, 0.0), (s * 0.27, 0.34, -0.08), (s * 0.25, 0.08, -0.02)], [0.15, 0.13, 0.095], 6)
        ovo(q, "Mico", MICO_E, (s * 0.27, 0.075, -0.13), (0.13, 0.085, 0.23), (0, s * -14, 0), seg=7, aneis=3)
    # o braço do cabo e o braço da testa
    cano(q, "Mico", MICO, macio([(-0.20, 1.16, 0.02), (-0.40, 1.02, 0.22), tuple(Vector(pega) + Vector((0.02, -0.02, -0.06)))], 2), [0.12, 0.115, 0.105, 0.10, 0.09], 5)
    ovo(q, "Mico", MICO_E, pega, (0.135, 0.12, 0.135), seg=7, aneis=3)
    cano(q, "Mico", MICO, macio([(0.20, 1.16, 0.0), (0.66, 1.24, -0.16), (0.52, 1.80, -0.56)], 2), [0.12, 0.115, 0.115, 0.10, 0.085], 5)
    ovo(q, "Mico", MICO_E, (0.34, 1.93, -0.63), (0.25, 0.06, 0.12), (12, 22, -14), seg=8, aneis=3)
    # o rabão: dá a volta no cabo e termina num pincel
    volta_ = [(0.0, 0.44, 0.18), (0.18, 0.40, 0.62), (-0.10, 0.62, 0.98), (-0.62, 0.86, 0.92), (-0.74, 1.10, 0.46), (-0.34, 1.32, 0.34), (-0.12, 1.55, 0.66), (-0.36, 1.86, 0.96)]
    linha, raios = macio(volta_, 2, [0.10, 0.105, 0.10, 0.10, 0.095, 0.095, 0.10, 0.10])
    cano(q, "Mico", MICO, linha, raios, 4)
    ovo(q, "Mico", MICO_E, (-0.46, 2.02, 1.08), (0.14, 0.26, 0.14), (24, 0, 26), seg=6, aneis=4)

    # a juba em pontas macias, a cara clara, a máscara e os olhos
    h = Q(q, (0, 1.66, -0.06), (4, 6, 8))
    pontas = 22

    def juba(r, z, bico):
        out = []
        for k in range(pontas):
            a = 2 * math.pi * (k + 0.5) / pontas
            rr = r + (bico if k % 2 else -bico)
            out.append((rr * 1.06 * math.sin(a), rr * math.cos(a) + 0.02, z))
        return out
    pele(h, "Mico", [juba(0.50, 0.30, 0.02), juba(0.74, -0.02, 0.085), juba(0.52, -0.20, 0.02), juba(0.40, -0.18, 0.0)], MICO, pontas=((0, 0.02, 0.46), None),
         centros=[(0, 0, 0.05), (0, 0, 0.05), (0, 0, 0.10), (0, 0, 0.20)])
    centro, raio = (0, -0.02, -0.04), (0.45, 0.43, 0.40)
    h.dome("Mico", CARA, 1.0, 1.0, pos=centro, rot=(-90, 0, 0), scale=(raio[0], raio[2], raio[1]), segments=13, rings=3)
    calota(h, "Mico", TINTA, centro, raio, (0, 0.18, -1), 58, fora=0.018, seg=14, voltas_=2, oval=(1.12, 0.52))
    for s in (-1, 1):
        o = Q(h, (s * 0.165, 0.065, -0.40), (8, s * -20, 0))
        o.dome("Mico", BRANCO, 0.125, 0.085, rot=(-90, 0, 0), scale=(1, 1, 1.12), segments=10, rings=2)
        o.dome("Mico", TINTA, 0.068, 0.04, pos=(s * -0.012 + 0.02, 0.005, -0.068), rot=(-90, 0, 0), segments=8, rings=1)
    ovo(h, "Mico", CARA, (0, -0.19, -0.42), (0.19, 0.125, 0.13), seg=8, aneis=4)
    h.dome("Mico", MICO_E, 0.075, 0.05, pos=(0, -0.13, -0.53), rot=(-78, 0, 0), scale=(1, 1, 0.7), segments=7, rings=1)
    cano(h, "Mico", TINTA, [(-0.13, -0.225, -0.515), (-0.05, -0.27, -0.55), (0.06, -0.265, -0.55), (0.155, -0.195, -0.505)], [0.012, 0.022, 0.022, 0.012], 3)
    # o topete
    h.dome("Mico", MICO, 0.12, 0.28, pos=(0.02, 0.66, -0.06), rot=(-22, 0, -10), segments=6, rings=2)
    h.dome("Mico", MICO, 0.10, 0.20, pos=(-0.12, 0.64, -0.04), rot=(-18, 0, 20), segments=6, rings=2)


def caixa():
    """O caixote de feira que traz o veículo novo: cai pendurado num guarda-sol, com um mico mascarado de vigia. As quatro paredes abrem como flor e a tampa
    vai embora com o guarda-sol e o mico. Os carimbos: a taça FRÁGIL já quebrada e as setas de ESTE LADO PARA CIMA apontando para baixo."""
    m = Veiculo("VeicCaixa", view=(-0.9, 0.35, -1.3), liso=100)
    b = CAIXA
    w, chao, alto, tampa = b["meio"], b["chao"], b["alto"], b["tampa"]
    m.junta("Fundo", (0, 0, 0))
    paredes = {"F": ((0, chao, -w), (1, 0, 0), (0, 180, 0)), "T": ((0, chao, w), (1, 0, 0), (0, 0, 0)), "E": ((-w, chao, 0), (0, 0, 1), (0, -90, 0)), "D": ((w, chao, 0), (0, 0, 1), (0, 90, 0))}
    for l, (onde, eixo, _) in paredes.items():
        m.junta("Parede" + l, onde, None, eixo)
    m.junta("Tampa", (0, tampa, 0))
    m.junta("Sol", (0, tampa, 0), "Tampa")
    m.junta("Mico", (0, tampa + 1.95, 0), "Sol")
    m.ponto("Topo", (0, b["topo"], 0), "Sol")  # o pano fecha pendurado daqui
    q = Q(m)

    # as paredes: três tábuas grossas de canto redondo, cada uma pregada um pouco torta
    linhas = 3
    passo = (alto - chao) / linhas
    torto = {"F": (1.0, -0.7, 0.5), "T": (-0.6, 0.9, -0.8), "E": (0.8, 0.4, -1.0), "D": (-0.9, 0.6, 0.7)}
    for l, (onde, _, rot) in paredes.items():
        p = Q(q, (onde[0], 0, onde[2]), rot, label="Parede" + l)
        for i in range(linhas):
            larg = 2 * w - 0.10 + 0.05 * (i % 2)
            t = [(-larg / 2, -passo / 2 + 0.02), (larg / 2, -passo / 2 + 0.02), (larg / 2, passo / 2 - 0.02), (-larg / 2, passo / 2 - 0.02)]  # o canto vivo fica dentro da cantoneira
            p.aberta("", PINHO, shape_placa, (0, chao + passo * (i + 0.5), -0.10), (0, 0, torto[l][i]), contorno=t, fundo=0.22, borda=0.08)
        frente_ = 0.135
        if l in "ED":  # ESTE LADO PARA CIMA... de cabeça para baixo
            for u in (-0.72, 0.72):
                seta = lp.rounded_outline([(0, -1.05), (0.60, -0.36), (0.24, -0.36), (0.24, 0.62), (-0.24, 0.62), (-0.24, -0.36), (-0.60, -0.36)], [0.10, 0.10, 0.03, 0.06, 0.06, 0.03, 0.10], 1)
                folha(p, "", TINTA, seta, (u, 2.0, frente_), 3)
            folha(p, "", TINTA, lp.rounded_outline([(-1.30, -0.10), (1.30, -0.10), (1.30, 0.10), (-1.30, 0.10)], 0.07, 1), (0.04, 2.93, frente_), 3)
        elif l == "T":  # o carimbo da casa: a máscara
            meia = [(0.0, 0.30), (0.45, 0.52), (1.05, 0.46), (1.42, 0.62), (1.30, 0.10), (0.95, -0.42), (0.45, -0.46), (0.0, -0.12)]
            folha(p, "", TINTA, meia + [(-u, v) for u, v in meia[-2:0:-1]], (0, 2.05, frente_), -4)
            for s in (-1, 1):
                folha(p, "", PINHO, [(0.27 * math.cos(2 * math.pi * k / 9), 0.20 * math.sin(2 * math.pi * k / 9)) for k in range(9)], (s * 0.62, 2.07 - s * 0.04, frente_ + 0.012), -4 + s * 12)
        else:  # a etiqueta de FRÁGIL: a taça já chegou rachada, com uma asa caída
            e = Q(p, (0.06, 2.0, 0.12), (0, 0, -5))
            e.aberta("", PAPEL, shape_placa, contorno=lp.rounded_outline([(-1.18, -1.34), (1.18, -1.34), (1.18, 1.34), (-1.18, 1.34)], 0.24, 2), fundo=0.035, costas=False)
            meia = [(0.0, -0.98), (0.52, -0.98), (0.52, -0.78), (0.22, -0.66), (0.12, -0.42), (0.17, -0.22), (0.46, 0.04), (0.62, 0.40), (0.67, 0.92)]
            folha(e, "", TINTA, meia + [(-u, v) for u, v in meia[:0:-1]], (0, 0, 0.047), 0)
            asa = tira(macio([(0.60, 0.76), (0.86, 0.80), (0.98, 0.60), (0.88, 0.32), (0.52, 0.14)], 2), 0.13)
            folha(e, "", TINTA, [(-u, v) for u, v in asa], (0, 0, 0.047))
            folha(e, "", TINTA, asa, (0.30, -1.22, 0.047), 28)
            folha(e, "", PAPEL, [(0.10, 0.94), (0.30, 0.94), (0.14, 0.60), (0.34, 0.50), (-0.02, -0.02), (0.08, 0.38), (-0.10, 0.46)], (0, 0, 0.058))
    for l, z in (("F", -w), ("T", w)):  # as cantoneiras de ferro, que vão com a parede da frente e a de trás
        for s in (-1, 1):
            pele(q, "Parede" + l, [deitada(y, 0.24, 0.24, 0.24, z=z, x=s * w, n=8, e=4) for y in (chao + 0.02, alto - 0.02)], TINTA, pontas=(None, (s * w, alto, z)))

    # o fundo com a palha, que aparece quando abre
    pele(q, "Fundo", [deitada(y, a, a, a, n=12, e=6) for y, a in ((0.0, w + 0.02), (0.06, w + 0.12), (0.25, w + 0.12), (chao, w))], MADEIRA, pontas=((0, 0, 0), (0, chao, 0)))
    n = 16

    def monte(y, r, giro):
        out = []
        for k in range(n):
            a = 2 * math.pi * k / n
            rr = r * (1 + 0.05 * math.sin(3 * a + giro) + 0.04 * math.sin(5 * a + 2 * giro))
            out.append((rr * math.cos(a), y + 0.05 * math.sin(4 * a + giro), rr * math.sin(a)))
        return out
    pele(q, "Fundo", [monte(0.30, 1.92, 0.4), monte(0.62, 1.56, 1.3), monte(0.80, 0.85, 2.4)], PALHA, pontas=(None, (0, 0.86, 0)))
    for k in range(9):
        a = 2 * math.pi * (k + 0.3) / 9
        r = 1.1 + 0.35 * (k % 2)
        cano(q, "Fundo", PALHA, [(r * math.cos(a), 0.5, r * math.sin(a)), ((r + 0.5) * math.cos(a + 0.3), 0.96 + 0.1 * (k % 3), (r + 0.5) * math.sin(a + 0.3))], [0.055, 0.035], 3, (False, True))
    for sx in (-1, 1):
        for sz in (-1, 1):
            ovo(q, "Fundo", OURO, (sx * w, 0.26, sz * w), (0.40, 0.25, 0.40), seg=7, aneis=3)
            ovo(q, "Tampa", OURO, (sx * w, tampa - 0.16, sz * w), (0.44, 0.30, 0.44), seg=8, aneis=3)

    # a tampa: três tábuas e o buraco do cabo
    for i in range(3):
        z = (i - 1) * 1.43
        t = lp.rounded_outline([(-w - 0.16, -0.70), (w + 0.16, -0.70), (w + 0.16, 0.70), (-w - 0.16, 0.70)], 0.18, 1)
        q.aberta("Tampa", MADEIRA, shape_placa, (0, tampa - 0.32, z), (-90, (-0.8, 0.5, 0.9)[i], 0), contorno=t, fundo=0.32, borda=0.08)
    q.dome("Tampa", OURO, 0.44, 0.24, pos=(0, tampa - 0.02, 0), segments=10, rings=2)

    # o guarda-sol de praia: o cabo, as varetas, o pano, a bola da ponta e as cordas até os cantos da caixa
    cano(q, "Sol", CREME, [(0, tampa - 0.1, 0), (0, b["topo"] - 0.05, 0)], 0.13, 8)
    cupula(q, "Sol", (VERMELHO, CREME), b["raio"], b["aba"], b["topo"])
    q.lathe("Sol", OURO, [(0.0, -0.10), (0.20, -0.06), (0.16, 0.08), (0.30, 0.26), (0.28, 0.46), (0.14, 0.60), (0.0, 0.63)], pos=(0, b["topo"], 0), segments=9)
    for k in range(8):
        a = 2 * math.pi * k / 8
        c, s_ = math.cos(a), math.sin(a)
        cano(q, "Sol", CREME, [(0.12 * c, b["aba"] - 0.5, 0.12 * s_), (b["raio"] * 0.62 * c, b["aba"] + 0.32 * (b["topo"] - b["aba"]), b["raio"] * 0.62 * s_)], 0.05, 3)
        if k % 2:  # uma corda por canto, direto para fora: a cara do mico fica livre
            cano(q, "Sol", CREME, [(math.copysign(w, c), tampa - 0.05, math.copysign(w, s_)), (b["raio"] * 0.985 * c, b["aba"] - 0.05, b["raio"] * 0.985 * s_)], 0.05, 4)

    mico_de_vigia(m, (0.62, tampa, -0.86), (0.0, 0.0))

    m.reserva("Fundo", MADEIRA, (0, 0.2, 0), (4.8, 0.5, 4.8))
    for l, (onde, _, _) in paredes.items():
        deitado = l in "ED"
        m.reserva("Parede" + l, PINHO, (onde[0], 2.0, onde[2]), (0.5, 3.9, 4.6) if deitado else (4.6, 3.9, 0.5))
    m.reserva("Tampa", MADEIRA, (0, tampa - 0.12, 0), (5.0, 0.6, 5.0))
    m.reserva("Sol", CREME, (0, 7.0, 0), (0.3, 6.0, 0.3))
    m.reserva("Sol", VERMELHO, (0, 9.0, 0), (8.2, 2.6, 8.2))
    m.reserva("Sol", OURO, (0, 10.6, 0), (0.6, 0.6, 0.6))
    m.reserva("Mico", MICO, (0.62, tampa + 1.1, -0.86), (1.0, 1.8, 0.9))
    m.reserva("Mico", MICO, (0.9, tampa + 2.4, -0.95), (1.9, 1.9, 1.1))
    m.reserva("Mico", CARA, (0.9, tampa + 2.4, -1.4), (1.1, 1.1, 0.6))
    return m


# --------------------------------------------------------------------------------------------------------------------------------- o arquivo do jogo

MODELOS = [("Bicicleta", bicicleta), ("Patinete", patinete), ("Hoverboard", hoverboard), ("Caixa", caixa)]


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
