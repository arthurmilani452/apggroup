"""BOA NOITE, LADRÃO (Shared/BedtimeActs): a cama de dinheiro e o que ele veste para dormir. O ladrão deita atravessado: a cabeça para -X, os pés para +X, e a
câmera olha de +Z.

  CamaGrana       o monte de dinheiro com a marca do corpo no meio (Lie, no BedtimeActs, é a altura dela). Pivot no piso, no meio. O jogo cresce o monte com o
                  que a pessoa ganhou no dia e põe as pilhas do salão em volta.
  CobertaLadrao   a coberta listrada de preso, já com o morro das pernas e dos pés por baixo: serve em qualquer boneco. Pivot embaixo, na dobra da cintura (os pés
                  ficam para +X).
  ToucaDormir     a touca listrada caindo de lado, com o pompom. Pivot no alto da cabeça (o HatAttachment); a frente é -Z.
  TapaOlho        o tapa-olho com os cílios fechados bordados. Pivot no meio dos olhos, na frente do rosto; a frente é -Z.

Rodar: python3 avenida/art/blender/build_all.py BoaNoite"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

from CasaDentroB import BILL, Cena  # noqa: E402
from EsteirasNovas import curve  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import BRANCO, OURO, Peca, Q, gomos, shape_aneis  # noqa: E402

NOITE, NOITE2, CREME, VERMELHO = C("2F3C8F"), C("1F2866"), C("FFF3D2"), C("E8473C")
MONTE, VERDE = C("3C9E5C"), C("63D27C")
RX, RZ = 4.3, 3.05  # o monte, da ponta ao meio
LIE = 1.02  # a altura da marca do corpo


def liso(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def monte(x, z):
    """A altura do monte em (x, z): a beirada redonda, a marca do corpo no meio e o encosto mais alto na cabeça."""
    r = math.hypot(x / RX, z / RZ)
    if r >= 1:
        return 0.0
    alto = 1.5 * (1 - r ** 3.2) + 0.55 * math.exp(-((x + 3.0) / 1.0) ** 2 - (z / 1.7) ** 2) * (1 - r ** 6)
    marca = liso(1.35 - math.hypot(max(0, abs(x - 0.35) - 1.9), z * 1.25))
    return alto + (LIE - alto) * marca


def cama():
    m = Cena("CamaGrana", 3400, (0.35, 0.62, 1.4))
    n, voltas = 30, (0.16, 0.36, 0.56, 0.74, 0.88, 0.97, 1.0)
    rnd = random.Random(7)
    beira = [1 + 0.05 * math.sin(5 * a * 2 * math.pi / n) + 0.035 * rnd.uniform(-1, 1) for a in range(n)]
    aneis = []
    for v in voltas:
        anel = []
        for i in range(n):
            a = 2 * math.pi * i / n
            x, z = RX * v * beira[i] * math.cos(a), RZ * v * beira[i] * math.sin(a)
            anel.append((x, 0.0 if v == 1.0 else max(0.02, monte(RX * v * math.cos(a), RZ * v * math.sin(a))), z))
        aneis.append(anel)
    topo = [(0, monte(0, 0), 0)]
    m.cru("Monte", MONTE, [[topo[0], aneis[0][i], aneis[0][(i + 1) % n]] for i in range(n)], (0, 1, 0))
    m.cru("Monte", MONTE, [[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]] for a, b in zip(aneis, aneis[1:]) for i in range(n)], lambda c: (c.x * 0.15, 1, c.z * 0.15))
    # os maços: a volta do pé, encostada no monte, e os que afundaram nele; na cabeça, a cabeceira
    for i in range(15):
        a = 2 * math.pi * (i + 0.5) / 15
        r = 0.93 + 0.05 * rnd.uniform(-1, 1)
        m.maco((RX * r * math.cos(a), 0.0 if i % 3 else 0.02, RZ * r * math.sin(a)), turn=-math.degrees(math.atan2(RZ * math.cos(a), -RX * math.sin(a))) + rnd.uniform(-22, 22), w=1.42, d=0.78, tilt=0)
    for i in range(13):
        a = 2 * math.pi * (i + 0.2) / 13
        x, z = RX * 0.72 * math.cos(a), RZ * 0.76 * math.sin(a)
        m.maco((x, monte(x, z) - 0.2, z), turn=rnd.uniform(-80, 80), w=1.3, d=0.72, tilt=rnd.uniform(-16, 16))
    for x, y, z, turn, tilt in ((-3.25, 1.5, -0.95, 62, 8), (-3.3, 1.55, 0.55, 104, -8), (-3.55, 1.05, -0.2, 88, 0), (-2.7, 1.3, -1.55, 20, 10), (2.9, 0.98, -1.2, 40, 8)):
        m.maco((x, y, z), turn, w=1.42, d=0.78, tilt=tilt)
    # o monte é de notas: elas deitadas na pele dele, mais juntas onde o corpo não tapa
    for i in range(34):
        a, r = 2.39996 * i, 0.16 + 0.62 * ((i + 0.5) / 34) ** 0.6
        x, z = RX * r * math.cos(a), RZ * r * math.sin(a)
        e = 0.12
        gx, gz = (monte(x + e, z) - monte(x - e, z)) / (2 * e), (monte(x, z + e) - monte(x, z - e)) / (2 * e)
        m.nota((x, monte(x, z) + 0.035, z), (math.degrees(math.atan(gz)), rnd.uniform(0, 180), -math.degrees(math.atan(gx))), w=1.12, d=0.56, color=(BILL, VERDE)[i % 2])
    # notas soltas, o troco e umas barras
    for x, z, turn in ((-1.4, 1.75, 24), (0.6, 2.05, -18), (2.1, 1.65, 40), (3.35, 0.35, 78), (-2.6, 1.7, -36), (1.5, -1.9, 12), (-0.6, -2.0, -28), (3.0, -0.75, -60)):
        m.nota((x, monte(x, z) + 0.12, z), (rnd.uniform(-9, 9) + (16 if z > 0 else -16), turn, rnd.uniform(-9, 9)), w=1.05, d=0.55)
    for x, z in ((-2.0, 2.55), (-1.55, 2.75), (0.15, 2.72), (2.85, 2.3), (3.3, 1.95), (4.35, 0.75)):
        m.moeda((x, 0.08 + max(0, monte(x, z) - 0.12), z), (rnd.uniform(4, 20), 0, rnd.uniform(-14, 14)), seg=9)
    for x, y, z, turn in ((1.35, 0.0, 3.0, 8), (1.75, 0.0, 3.5, -4), (1.5, 0.4, 3.24, 4)):
        m.lingote((x, y, z), turn)
    m.pivot()
    return m


def coberta():
    """Uma pele de faixas fofas, da cintura (x = 0) até passar dos pés, com as beiradas caídas em cima do monte."""
    m = Peca("CobertaLadrao", 1500, view=(0.4, 0.7, 1.3))
    q = Q(m)
    longo, meia, lados = 3.35, 1.72, 14
    faixas = 7

    def alto(x, z):
        perna = 0.62 * math.exp(-(abs(abs(z) - 0.42) / 0.5) ** 2.4)  # as duas pernas
        pe = 0.5 * math.exp(-((x - 2.72) / 0.42) ** 2) * math.exp(-(abs(z) / 0.95) ** 4)  # os pés para cima
        joelho = 0.42 * math.exp(-((x - 1.15) / 0.55) ** 2 - ((z + 0.45) / 0.55) ** 2)
        cai = liso((meia - abs(z)) / 0.75)
        fim = liso((longo + 0.02 - x) / 0.45)
        return (0.3 + max(perna, 0.42 * math.exp(-(z / 1.05) ** 4)) + pe + joelho) * cai * fim

    def tira(k, cor):
        x0, x1 = longo * k / faixas, longo * (k + 1) / faixas
        aneis = []
        for u in (0.0, 0.18, 0.5, 0.82, 1.0):
            x = x0 + (x1 - x0) * u
            fofo = 0.085 * math.sin(math.pi * u) ** 0.6
            linha = []
            for i in range(lados + 1):
                z = -meia + 2 * meia * i / lados
                linha.append((x, alto(x, z) + fofo * liso((meia - abs(z)) / 0.4), z * (1 + 0.03 * math.sin(2.1 * k + 3 * u))))
            aneis.append(linha)
        return aneis

    def shape_pele(bm, aneis):
        vs = [[bm.verts.new(p) for p in a] for a in aneis]
        for a, b in zip(vs, vs[1:]):
            for i in range(len(a) - 1):
                bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
        bm.normal_update()
        import bmesh
        baixo = [f for f in bm.faces if f.normal.y < 0]
        if len(baixo) * 2 > len(bm.faces):
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))

    for k in range(faixas):
        q.aberta("Coberta", (NOITE, CREME)[k % 2], shape_pele, aneis=tira(k, None))
    # a dobra virada na cintura: um rolo gordo do forro vermelho que segue o morro
    linha = [(-0.02, alto(0.02, z) + 0.05, z) for z in [(-meia + 0.06) + (2 * meia - 0.12) * i / 12 for i in range(13)]]
    q.tube("Coberta", VERMELHO, linha, [0.12] + [0.2] * 11 + [0.12], segments=8, cap_rings=2)
    return m


def touca():
    """O gorro comprido de dormir. A barra abraça a testa; o corpo sobe, dobra e cai para o lado direito de quem olha (+X), com o pompom."""
    m = Peca("ToucaDormir", 900, view=(0.5, 0.35, -1.4))
    q = Q(m)
    linha, raios = curve([(0, -0.16, 0.02), (0.02, 0.24, 0.05), (0.2, 0.66, 0.1), (0.62, 0.9, 0.12), (1.08, 0.66, 0.1), (1.3, 0.2, 0.05)], [0.69, 0.64, 0.5, 0.37, 0.26, 0.16], 2)
    gomos(q, "Touca", (NOITE, CREME), linha, raios, lados=12, gordo=1.035, magro=0.985)
    q.torus("Touca", CREME, 0.66, 0.15, pos=(0, -0.2, 0.02), scale=(1.0, 1.15, 1.0), segments=16, tube_segments=7)
    q.sphere("Touca", BRANCO, 0.25, pos=(1.34, 0.0, 0.05), segments=10, rings=7)
    return m


def tapaolho():
    m = Peca("TapaOlho", 700, view=(0.25, 0.15, -1.4))
    q = Q(m)

    def frente(x):  # segue a curva do rosto
        return 0.5 - math.sqrt(max(0.0, 0.78 ** 2 - x * x)) + 0.28
    for s in (-1, 1):  # as duas almofadas
        q.dome("Pano", NOITE2, 0.33, 0.13, pos=(s * 0.29, 0, frente(s * 0.29) + 0.05), rot=(-90, -s * 16, 0), scale=(1.06, 1, 0.82), segments=14, rings=3, base=True)
        pontos = [(s * 0.29 + 0.17 * math.cos(math.radians(a)), -0.0 + 0.09 * math.sin(math.radians(a)), frente(s * 0.29 + 0.17 * math.cos(math.radians(a))) - 0.075) for a in range(200, 341, 28)]
        q.tube("Fio", OURO, pontos, 0.034, segments=5, cap_rings=1)
        for a in (214, 270, 326):  # os cílios
            x, y = 0.17 * math.cos(math.radians(a)), 0.09 * math.sin(math.radians(a))
            q.tube("Fio", OURO, [(s * 0.29 + x, y, frente(s * 0.29 + x) - 0.07), (s * 0.29 + x * 1.45, y - 0.1, frente(s * 0.29 + x * 1.4) - 0.06)], 0.027, segments=4, cap_rings=1)
    q.tube("Pano", NOITE2, [(-0.12, 0.03, frente(0) + 0.02), (0.12, 0.03, frente(0) + 0.02)], 0.07, segments=6, cap_rings=1)
    # o elástico em volta da cabeça
    volta = [(0.65 * math.sin(math.radians(a)), 0.03, 0.62 - 0.63 * math.cos(math.radians(a))) for a in range(38, 323, 20)]
    q.tube("Fita", VERMELHO, volta, 0.045, segments=5, cap_rings=1)
    return m


def build():
    return [cama(), coberta(), touca(), tapaolho()]


if __name__ == "__main__":
    lp.run(build)
