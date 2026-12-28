"""
Banco Cofrão: o golpe da zona 6, no canto do fim da avenida (Config.BigHeists.Cofrao e Config.Cofrao; o servidor é o Game/Cofrao).

Fica em Workspace.BigHeists, como o Museu do Sol, e só entra no mapa quando a zona 6 abre (Config.Map.ActiveZones). Tudo é desenhado no quadro do
prédio e posto no mundo por build(x, y, z, ry): a origem (u, y, w) é a soleira da porta da frente, u para a direita, a frente em -w; y = 0 é o piso
do saguão e a praça fica em PLAZA (-1,2), que é a altura da calçada. No mapa (door_place) ele fica para fora da rua, virado 45 graus para quem
chega da praça central: a avenida passa reta do lado, e a praça dele abre uma boca em leque para a calçada. O Model Cofrao tem:
  Frame       a peça fantasma na origem, com o giro: o servidor e a tela fazem as contas do Config.Cofrao em cima dela
  Hall        pisos, paredes e forros: se veem e colidem, encostados por trás dos modelos (a câmera do Roblox não atravessa o que se vê)
  Shell       CofraoPredio (o lado de fora) com as Hitboxes: colunas, janelas, a rampa dos degraus, o telhado
  Pig, Name, Plaza, Lobby, VaultWall, VaultRoom, Tube   as outras âncoras paradas (o porco tem a moeda, as orelhas e os olhos que se mexem)
  Door, Clock CofraoPorta e CofraoRelogio: a tela gira e desliza as peças pelos rótulos (CofraoWorld)
  Backroom    a salinha do bueiro (não tem modelo: é feita aqui)
  DoorBlock   a colisão da porta fechada; DoorLeaf, a da porta aberta, encostada no saguão. O servidor liga e desliga
  Register    onde fica o prompt da furadeira, na frente da porta; Alarm, GuardPosts, FrontDoor, Rooms e Lights como nas lojas
  Sewers      Street (na praça, pede o Pé de Cabra) e Room (na salinha), um par só deles
A furadeira e as pilhas não estão aqui: cada tela desenha as suas. Nada aqui sorteia.

    python3 avenida/builder/cofrao.py saida.rbxlx            só o Banco em cima do terreno, para fotos e testes (nunca dentro do repositório)
    python3 avenida/builder/cofrao.py saida.rbxlx --mapa     o mapa inteiro de hoje com o Banco no lugar dele
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common  # noqa: E402
import decor  # noqa: E402
import ruas  # noqa: E402
import shops  # noqa: E402
from common import BALL, CF, CYL  # noqa: E402
from rbxlx import Color, Content, Inst, Token, UDim2  # noqa: E402
from swap import anchor, hitbox  # noqa: E402

ID, ZONE = "Cofrao", 6
# o lugar (Config.BigHeists.Cofrao): o lado da rua, da porta da frente até o fim da zona, da porta até a beira de fora da calçada, e quantos graus a
# frente vira para quem chega (0 = de frente para a rua). MOUTH = a largura da boca da praça na calçada
SIDE, BACK, WALK, TURN, MOUTH = -1, 93.0, 44.0, 45.0, 48.0
PLAZA = -1.2  # o piso da praça e o chão da zona, vistos da soleira (Config.Cofrao.Plaza)
CONFIG = os.path.join(common.ROOT, "src", "ReplicatedStorage", "Shared", "Config.luau")

STONE, STONE2, STONE3, MARBLE = (242, 235, 220), (216, 204, 182), (198, 190, 176), (228, 217, 198)
GLASS, GLASS2 = (96, 170, 235), (58, 122, 200)
STEEL, STEEL2, STEEL3 = (176, 186, 200), (92, 102, 120), (208, 216, 228)
GOLD, GOLD2, GOLD3 = (255, 196, 64), (234, 156, 36), (255, 226, 140)
PINK, PINK2, NAVY, BILL = (255, 150, 170), (238, 106, 138), (26, 40, 82), (88, 176, 104)
CREAM, INK, RED, WHITE, BRICK, BRICK2 = (255, 246, 220), (58, 26, 52), (198, 44, 66), (250, 248, 242), (196, 124, 98), (170, 100, 78)
WARM, COOL = (255, 214, 150), (214, 232, 255)

HALF, DEEP, PLAZA_R = 42.0, 66.0, 44.0  # a casca: a meia largura e o fundo; e o raio da praça
FRONT_R, REAR_R = 13.0, 18.0  # os cantos redondos da frente e do fundo
WALL = (0.25, 1.5)  # a colisão da parede da frente: a pele do modelo vai de z = 0 a 1,6, onde o saguão começa
COLUMNS, COLUMN_W = (-25.8, -14.2, 14.2, 25.8), -4.6
DOOR_AT, DOOR_R, HINGE = (0.0, 8.0, 32.0), 7.8, (8.6, 0.0, 30.0)
DOOR_ANGLE = 110.0
PINS = [105 + 30 * k for k in range(12)]  # o ângulo de cada tranca no plano da porta, como no CofraoDentro.py
PIN_SLIDE = 0.95
DRILL_AT, CLOCK_AT = (0.0, 0.0, 27.0), (0.0, 13.0, 63.0)
TUBE_IN, TUBE_OUT = (16.0, 0.0, 58.0), (33.0, 8.0, -1.0)
# o bueiro da praça fica na ponta dela, embaixo da moeda do focinho: à vista de quem chega, fora do caminho da calçada até a porta
STREET_SEWER, ROOM_SEWER = (-38.5, PLAZA, -8.0), (-34.0, 0.0, 14.0)
POSTS = ((-11.0, 13.0), (11.0, 13.0))
# os dois postes da boca da praça, como o Cofrao.py desenha: uma pilha de moedas com um globo em cima (a largura e a altura do que segura quem anda).
# De noite o globo acende e deita uma luz no chão, um dedo acima da beirada da praça
MARKS, MARK_SIZE = ((-8.73, -48.12), (-48.12, -8.73)), (4.5, 5.2)
MARK_POOL = dict(size=20.8, y=0.43, color=(255, 206, 128), alpha=0.34)
SEE_THROUGH = {"Vidro": 0.6}  # sem isto o vidro do modelo fica opaco e não se vê o saguão da rua (o Swaps lê o Alpha_Vidro da âncora)
# o que se mexe no porco, como o Cofrao.py desenha: a moeda desce pela fenda; as orelhas e os olhos giram de lado a lado
PIG_AT, PIG_PARTS = (0.0, 40.0, 26.0), {"Moeda": ((0.0, 20.0, 1.6), (0.0, 1.0, 0.0)), "Orelhas": ((0.0, 16.4, -2.6), (1.0, 0.0, 0.0)),
                                       "Olhos": ((0.0, 12.813, -8.551), (1.0, 0.0, 0.0))}
#   os balcões do saguão, (u, w, largura, fundo): o da esquerda esconde a passagem da salinha de quem está no salão
COUNTERS = ((-19.0, 20.6, 14.0, 2.4), (20.4, 8.6, 11.0, 2.4))
COUNTER_H, COUNTER_GLASS = 3.4, 7.4
REACH = 7.0  # o alcance do prompt do bueiro

# o que cada modelo do lado de dentro pode pesar (o contrato do CofraoDentro.py): a conta dos testes usa isto até ele chegar no models.json
INSIDE = dict(CofraoSaguao=10000, CofraoSala=8000, CofraoPorta=5000, CofraoParede=3000, CofraoTubo=3000, CofraoRelogio=1500)

SOFT = dict(collide=False, CanTouch=False, CanQuery=False)


def max_triangles():
    """O limite de triângulos de cada modelo do lado de dentro."""
    return dict(INSIDE)


def active_zones(path=CONFIG):
    """Quantas zonas estão abertas no Config."""
    with open(path, encoding="utf-8") as f:
        return int(re.search(r"\bActiveZones = (\d+)", f.read()).group(1))


def door_place():
    """(x, y, z, ry) da soleira no mapa: no canto do fim da zona 6, com o prédio inteiro para fora da calçada (shops.EDGE é onde ela acaba)."""
    x = common.MAP["AvenueStartX"] + ZONE * common.MAP["ZoneLength"] - BACK
    return x, decor.SIDEWALK - PLAZA, SIDE * (shops.EDGE + WALK), (0.0 if SIDE > 0 else 180.0) + SIDE * TURN


def street():
    """Para que lado da soleira fica a calçada, no quadro do prédio: (u, w), de tamanho 1."""
    a = math.radians(TURN)
    return SIDE * math.sin(a), -math.cos(a)


def grow(folder):
    """Põe o Banco na pasta BigHeists quando a zona dele está aberta."""
    if active_zones() >= ZONE:
        folder.add(build(*door_place()))


def _mul(a, b):
    return tuple(sum(a[3 * i + k] * b[3 * k + j] for k in range(3)) for i in range(3) for j in range(3))


class Quadro:
    """O quadro do prédio posto no mundo."""

    def __init__(self, x, y, z, ry):
        self.x, self.y, self.z, self.ry = x, y, z, ry
        c, s = round(math.cos(math.radians(ry)), 12), round(math.sin(math.radians(ry)), 12)
        self.r = (c, 0.0, s, 0.0, 1.0, 0.0, -s, 0.0, c)

    def at(self, u, y, w):
        r = self.r
        return round(self.x + r[0] * u + r[2] * w, 4), round(self.y + y, 4), round(self.z + r[6] * u + r[8] * w, 4)

    def solid(self, parent, name, u, y, w, color, mat="SmoothPlastic", **kw):
        """A caixa que se vê e colide, de u[0] a u[1], y[0] a y[1] e w[0] a w[1]."""
        c, size = [(a + b) / 2 for a, b in (u, y, w)], [b - a for a, b in (u, y, w)]
        return common.pbox(parent, name, *self.at(*c), *size, color, mat, ry=self.ry, **kw)

    def box(self, parent, name, c, size, color, mat="SmoothPlastic", ry=0.0, **kw):
        """Um bloco de enfeite: não colide nem entra em consulta."""
        kw = {**SOFT, **({} if max(size) >= 3 else {"CastShadow": False}), **kw}
        return common.pbox(parent, name, *self.at(*c), *size, color, mat, ry=self.ry + ry, **kw)

    def cyl(self, parent, name, c, h, d, color, mat="SmoothPlastic", axis="y", **kw):
        kw = {**SOFT, **({} if max(h, d) >= 3 else {"CastShadow": False}), **kw}
        ry, rz = math.radians(self.ry + (90 if axis == "z" else 0)), math.radians(90 if axis == "y" else 0)
        p = common.part(name, (h, d, d), CF.angles(*self.at(*c), 0, ry, rz), color, mat, shape=CYL, **kw)
        parent.add(p)
        return p

    def ball(self, parent, name, c, d, color, mat="SmoothPlastic", **kw):
        kw = {**SOFT, **({} if d >= 3 else {"CastShadow": False}), **kw}
        p = common.part(name, (d, d, d), CF(*self.at(*c)), color, mat, shape=BALL, **kw)
        parent.add(p)
        return p

    def rod(self, parent, name, a, b, d, color, mat="SmoothPlastic"):
        return decor.rod(parent, name, self.at(*a), self.at(*b), d, color, mat, exact=True)

    def ring(self, parent, name, c, r, d, color, n, mat="SmoothPlastic", a0=0.0, a1=360.0):
        """Um aro de pé, no plano da fachada: n canos em volta de c, do ângulo a0 ao a1."""
        pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), c[2]) for k in range(n + 1)]
        for a, b in zip(pts, pts[1:]):
            self.rod(parent, name, a, b, d, color, mat)

    def wedge(self, parent, name, c, size, basis, color, mat="SmoothPlastic", **kw):
        """Uma cunha com os eixos X, Y e Z dela em `basis` (colunas, no quadro): o canto reto fica em -Y e +Z."""
        x, y, z = basis
        local = (x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2])
        p = common.part(name, size, CF(*self.at(*c), _mul(self.r, local)), color, mat, cls="WedgePart", **{**SOFT, **kw})
        parent.add(p)
        return p

    def hit(self, parent, c, size, ry=0.0, round_=False):
        return hitbox(parent, *self.at(*c), *size, ry=self.ry + ry, round_=round_)

    def anchor(self, model, name, c=(0.0, 0.0, 0.0), ry=0.0, **kw):
        return anchor(model, name, *self.at(*c), ry=self.ry + ry, **kw)

    def ghost(self, parent, name, c, size=(1.0, 1.0, 1.0), ry=0.0, **kw):
        return common.ghost(parent, name, *self.at(*c), *size, ry=self.ry + ry, **kw)


def corners():
    """Os cantos redondos da casca em pedaços retos de 30 graus: (o centro do arco, a direção para fora, a distância da face até o centro, o
    comprimento, o giro em graus, quanto ele encolhe em altura: os vizinhos se cruzam e as beiradas não podem cintilar)."""
    out = []
    for s in (-1, 1):
        for cu, cw, r, front in ((HALF - FRONT_R, FRONT_R, FRONT_R, True), (HALF - REAR_R, DEEP - REAR_R, REAR_R, False)):
            for a in (15, 45, 75):
                nu, nw = s * math.sin(math.radians(a)), (-1 if front else 1) * math.cos(math.radians(a))
                k = r * math.cos(math.radians(15))
                out.append((s * cu, cw, nu, nw, k, 2 * r * math.sin(math.radians(15)), math.degrees(math.atan2(nu, nw)), 0.08 if a == 45 else 0.04))
    return out


def hall(q, bank):
    """Tudo que segura a pessoa e a câmera: as paredes ficam 0,1 atrás da pele dos modelos."""
    m = Inst("Model", "Hall")
    bank.add(m)
    low, top = PLAZA + 0.05, 20.4  # (as paredes entram no forro: nenhuma fresta de luz)
    # a casca por fora: a frente (com os vãos da porta e das janelas), os lados, o fundo e os cantos redondos
    for s in (-1, 1):
        def side(a, b):
            return (s * a, s * b) if s > 0 else (s * b, s * a)
        q.solid(m, "Front", side(7.3, 16.5), (low, top), WALL, STONE)
        q.solid(m, "Front", side(16.5, 23.5), (low, 2.1), WALL, STONE)
        q.solid(m, "Front", side(16.5, 23.5), (15.3, top), WALL, STONE)
        q.solid(m, "Front", side(23.5, 29.0), (low, top), WALL, STONE)
        q.solid(m, "Side", side(40.95, 41.95), (low, top), (FRONT_R, DEEP - REAR_R), STONE)
        q.solid(m, "Roof", side(28.7, 41.4), (20.1, 21.0), (FRONT_R + 0.1, DEEP - REAR_R - 0.1), STONE3)
        for cw, r, cu in ((FRONT_R, FRONT_R, HALF - FRONT_R), (DEEP - REAR_R, REAR_R, HALF - REAR_R)):
            q.cyl(m, "Roof", (s * cu, 20.5, cw), 0.9, 2 * r - 1.2, STONE3, collide=True, CanQuery=True)
    q.solid(m, "Front", (-7.3, 7.3), (15.5, top), WALL, STONE)
    q.solid(m, "Rear", (-HALF + REAR_R, HALF - REAR_R), (low, top), (DEEP - 1.05, DEEP - 0.05), STONE)
    for cu, cw, nu, nw, k, length, ry, less in corners():
        q.box(m, "Corner", (cu + nu * (k - 0.55), (low + top) / 2, cw + nw * (k - 0.55)), (length, top - low - less, 1.0), STONE, ry=ry, collide=True, CanQuery=True)
    # os pisos e os forros
    under = low + 0.1
    q.solid(m, "FloorLobby", (-27.0, 27.0), (under, -0.02), (0.0, 34.0), MARBLE, "Marble")
    q.solid(m, "FloorVault", (-20.8, 20.8), (under, -0.02), (34.0, 64.8), STEEL2, "Metal")
    q.solid(m, "FloorRoom", (-39.9, -27.0), (under, -0.02), (7.4, 30.6), (150, 142, 138), "Concrete")
    q.solid(m, "Roof", (-28.7, 28.7), (20.05, 21.05), (0.3, 64.9), STONE3)
    q.solid(m, "CeilingVault", (-20.9, 20.9), (16.1, 17.1), (34.0, 64.8), STEEL)
    q.solid(m, "CeilingRoom", (-39.9, -27.0), (12.0, 13.0), (7.4, 30.6), STONE2)
    # o saguão: os lados, com a passagem da salinha na esquerda
    q.solid(m, "WallR", (26.1, 27.1), (-0.5, top), (WALL[1], 30.05), STONE)
    for a, b, color, mat in ((-26.6, -26.1, STONE, "SmoothPlastic"), (-27.1, -26.6, BRICK, "Brick")):  # do lado da salinha é tijolo
        q.solid(m, "WallL", (a, b), (-0.5, top), (WALL[1], 23.0), color, mat)
        q.solid(m, "WallL", (a, b), (-0.5, top), (29.0, 30.05), color, mat)
        q.solid(m, "WallL", (a, b), (11.0, top), (23.0, 29.0), color, mat)
    # a salinha do bueiro, de tijolo
    q.solid(m, "RoomFront", (-40.0, -27.1), (-0.5, 12.4), (6.9, 7.9), BRICK, "Brick")
    q.solid(m, "RoomSide", (-40.4, -39.6), (-0.5, 12.4), (7.9, 30.05), BRICK, "Brick")
    q.solid(m, "RoomBack", (-40.0, -27.1), (-0.5, 12.4), (30.05, 33.95), BRICK, "Brick")
    # a parede do cofre, com o buraco de oito lados que o aro de aço cobre: azul do lado do saguão, aço do lado do cofre
    for wall, color, mat in (((30.05, 32.0), NAVY, "SmoothPlastic"), ((32.0, 33.95), STEEL, "Metal")):
        mid, thick = sum(wall) / 2, wall[1] - wall[0]
        for s in (-1, 1):
            a, b = sorted((s * 7.5, s * 27.1))
            q.solid(m, "VaultWall", (a, b), (-0.5, top), wall, color, mat)
            for y, leg, up in ((15.5, (4.39, 4.39), -1.0), (0.0, (2.9, 4.4), 1.0)):
                # a cunha: o canto reto dela no canto do buraco, as pernas para o meio e para baixo (ou para cima)
                q.wedge(m, "VaultCorner", (s * (7.5 - leg[0] / 2), y + up * leg[1] / 2, mid), (thick, leg[1], leg[0]),
                        ((0.0, 0.0, -s * up), (0.0, up, 0.0), (float(s), 0.0, 0.0)), color, mat)
        q.solid(m, "VaultWall", (-7.5, 7.5), (15.5, top), wall, color, mat)
    # o cofre
    for s in (-1, 1):
        a, b = sorted((s * 20.1, s * 21.1))
        q.solid(m, "VaultSide", (a, b), (-0.5, 16.4), (33.95, 64.1), STEEL, "Metal")
    q.solid(m, "VaultBack", (-21.0, 21.0), (-0.6, 16.5), (64.1, 65.0), STEEL, "Metal")
    return m


def _snout(q, m, c, r, out, color=GOLD2, dark=INK):
    """O focinho do porco em relevo, a marca do banco, olhando para a frente."""
    u, y, w = c
    q.cyl(m, "Snout", (u, y, w - out / 2), out, 2 * r, color, axis="z")
    for s in (-1, 1):
        q.cyl(m, "Nostril", (u + s * r * 0.42, y, w - out - 0.04), 0.12, r * 0.62, dark, axis="z")


def shell(q, bank):
    """O lado de fora: a âncora do CofraoPredio, a versão em blocos dela e as Hitboxes do que só o modelo mostra."""
    m = Inst("Model", "Shell")
    bank.add(m)
    # os degraus, um tampo em cima do outro, com os cantos redondos, e o tapete que chama para dentro
    for k, (half, w, r) in enumerate(((29.6, -4.0, 3.0), (31.6, -8.0, 5.0), (33.6, -12.0, 7.0))):
        y = -0.4 * k
        q.box(m, "Step", (0.0, y - 0.2, w / 2), (2 * (half - r), 0.4, -w), STONE)
        for s in (-1, 1):
            q.box(m, "Step", (s * (half - r / 2), y - 0.2, (w + r) / 2), (r, 0.4, -w - r), STONE)
            q.cyl(m, "Step", (s * (half - r), y - 0.205, w + r), 0.4, 2 * r, STONE)
        a, b = w + 0.15, (0.2 if k == 0 else w + 4.0)
        q.box(m, "Carpet", (0.0, y + 0.03, (a + b) / 2), (10.4, 0.06, b - a), RED)
        for s in (-1, 1):
            q.box(m, "CarpetEdge", (s * 5.55, y + 0.025, (a + b) / 2), (0.6, 0.05, b - a), GOLD)
    q.box(m, "Carpet", (0.0, PLAZA + 0.35, -14.2), (10.4, 0.06, 4.2), RED)
    # as colunas: pilhas de moedas gordas entre duas pedras
    for i, u in enumerate(COLUMNS):
        q.cyl(m, "ColumnBase", (u, -0.12, COLUMN_W), 2.2, 6.4, STONE)
        for k in range(5):
            off = (0.36 if k == (i * 2 + 1) % 5 else 0.0) * (-1 if u > 0 else 1)
            q.cyl(m, "Coin", (u + off, 0.98 + 3.15 * (k + 0.5), COLUMN_W - abs(off) * 0.6), 3.1, 5.3, (GOLD, GOLD2)[(k + i) % 2])
        q.cyl(m, "ColumnTop", (u, 17.15, COLUMN_W), 0.95, 6.2, STONE)
    # o pórtico, o frontão do nome e a cornija
    q.box(m, "Portico", (0.0, 18.85, -3.4), (60.8, 2.5, 9.2), STONE)
    q.box(m, "PorticoBand", (0.0, 18.6, -3.65), (61.4, 0.6, 9.5), GOLD)
    q.box(m, "Gable", (0.0, 25.1, -3.4), (30.0, 10.0, 6.4), NAVY)
    for s in (-1, 1):
        base = ((0.0, 0.0, -float(s)), (0.0, 1.0, 0.0), (-float(s), 0.0, 0.0))
        q.wedge(m, "Gable", (s * 21.2, 25.0, -3.4), (6.3, 9.8, 12.4), base, NAVY)
        q.wedge(m, "Gable", (s * 7.5, 31.35, -3.4), (6.3, 2.5, 15.0), base, NAVY)
        q.rod(m, "GableRim", (s * 28.0, 20.4, -6.7), (s * 15.0, 30.4, -6.7), 1.5, GOLD)
        q.rod(m, "GableRim", (s * 15.0, 30.4, -6.7), (0.0, 33.0, -6.7), 1.5, GOLD)
        q.ball(m, "GableBall", (s * 28.2, 21.2, -6.7), 3.0, GOLD)
    for s in (-1, 1):
        q.box(m, "Cornice", (s * (HALF - 0.1), 20.8, (FRONT_R + DEEP - REAR_R) / 2), (1.1, 1.3, DEEP - REAR_R - FRONT_R - 0.3), GOLD)
    q.box(m, "Cornice", (0.0, 20.8, DEEP - 0.1), (2 * (HALF - REAR_R) - 0.3, 1.3, 1.1), GOLD)
    for cu, cw, nu, nw, k, length, ry, less in corners():
        q.box(m, "Cornice", (cu + nu * (k + 0.1), 20.8, cw + nw * (k + 0.1)), (length + 0.3, 1.3 - less, 1.1), GOLD, ry=ry)
    # a porta: o aro de cofre
    q.ring(m, "DoorRing", (0.0, 6.05, -0.35), 10.1, 1.5, GOLD, 18, a0=-36.0, a1=216.0)
    # o tambor de vidro e a moeda gigante em que o porco pisa
    for y, h, d, color, mat in ((22.2, 2.2, 51.0, STONE, None), (28.9, 12.4, 49.0, GLASS, None), (26.4, 0.7, 49.6, GOLD, None), (35.7, 1.5, 50.6, GOLD, None),
                                (36.6, 0.9, 51.8, STONE, None), (38.35, 3.3, 29.6, GOLD, None)):
        q.cyl(m, "Drum", (0.0, y, 26.0), h, d, color, mat or "SmoothPlastic")
    # as janelas: as duas da frente mostram o saguão; as dos lados são de enfeite
    for s in (-1, 1):
        q.box(m, "Pane", (s * 20.0, 8.7, 0.65), (7.0, 13.2, 0.2), GLASS, "Glass", transparency=0.7)
        for u, y, sx, sy in ((s * 16.5, 8.7, 0.7, 14.4), (s * 23.5, 8.7, 0.7, 14.4), (s * 20.0, 15.4, 6.2, 0.8), (s * 20.0, 2.0, 6.2, 0.8)):
            q.box(m, "PaneFrame", (u, y, 0.1), (sx, sy, 0.7), GOLD)
        for w in (20.0, 31.0, 42.0):
            q.box(m, "WindowFrame", (s * HALF, 9.3, w), (0.5, 13.4, 7.0), GOLD)
            q.box(m, "Window", (s * (HALF + 0.1), 9.3, w), (0.6, 12.0, 5.6), GLASS2)
    # nos cantos da frente: a boca do tubo e a moeda com o focinho
    x, y = TUBE_OUT[0], TUBE_OUT[1]
    q.cyl(m, "TubeRim", (x, y, 1.1), 3.0, 9.0, GOLD, axis="z")
    q.ring(m, "TubeRing", (x, y, -0.85), 4.05, 1.3, GOLD, 14)
    q.cyl(m, "TubeHole", (x, y, -0.4), 0.1, 7.2, INK, axis="z")
    q.cyl(m, "Badge", (-x, y, 1.4), 4.2, 9.4, GOLD, axis="z")
    _snout(q, m, (-x, y, -0.7), 2.2, 0.4)

    # o que segura: janelas, o alto da porta, colunas (e o vão atrás delas, onde ninguém pode ficar preso), a rampa e o telhado
    for s in (-1, 1):
        q.hit(m, (s * 20.0, 8.7, sum(WALL) / 2), (7.0, 13.2, WALL[1] - WALL[0]))
    q.hit(m, (0.0, 13.75, sum(WALL) / 2), (14.6, 3.5, WALL[1] - WALL[0]))
    for u in COLUMNS:
        q.hit(m, (u, 8.2, COLUMN_W), (6.4, 18.8, 6.4), round_=True)
        q.hit(m, (u, 8.2, COLUMN_W / 2 + 0.1), (5.4, 18.8, -COLUMN_W + 0.3))
    q.wedge(m, "Hitbox", (0.0, PLAZA / 2, -6.0), (62.0, -PLAZA, 12.0), ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), STONE, transparency=1, collide=True,
            CanQuery=True)
    q.hit(m, (0.0, 18.85, -3.4), (60.8, 2.5, 9.0))
    q.hit(m, (0.0, 26.0, -1.0), (42.0, 12.0, 14.0))
    q.hit(m, (0.0, 29.2, 26.0), (54.0, 16.0, 40.0))
    q.hit(m, (0.0, 38.35, 26.0), (29.6, 3.3, 29.6), round_=True)
    q.anchor(m, "CofraoPredio", alphas=SEE_THROUGH)
    m.attributes["NightTone"] = 0.85  # as lâmpadas e as janelas são uma peça só, a Lampada: acende sempre, fora do sorteio das janelas da rua

    plaza = Inst("Model", "Plaza")
    bank.add(plaza)
    q.cyl(plaza, "Coin", (0.0, PLAZA - 0.35, 0.0), 0.6, 2 * PLAZA_R, GOLD)
    q.cyl(plaza, "CoinFace", (0.0, PLAZA - 0.3, 0.0), 0.6, 2 * PLAZA_R - 6.0, GOLD3)
    q.cyl(plaza, "CoinSnout", (0.0, PLAZA - 0.27, -30.0), 0.6, 20.0, GOLD)
    for s in (-1, 1):
        q.cyl(plaza, "CoinSnout", (s * 4.0, PLAZA - 0.24, -30.0), 0.6, 5.4, GOLD2)
    q.hit(plaza, (0.0, PLAZA - 0.5, 0.0), (2 * PLAZA_R, 1.0, 2 * PLAZA_R), round_=True)
    # a boca: do lado da rua a beirada da moeda abre e o piso segue reto até a calçada
    (du, dw), ry = street(), -SIDE * TURN

    def mouth(put, name, side, y, width, height, near, *look):
        """Uma chapa da boca: `side` studs para o lado do meio dela, de `near` studs da soleira até a calçada, com o topo em y."""
        far = (near + WALK) / 2
        put(plaza, *name, (du * far - dw * side, y - height / 2, dw * far + du * side), (width, height, WALK - near), *look, ry=ry)
    rim = math.sqrt((PLAZA_R - 3.0) ** 2 - (MOUTH / 2) ** 2)  # onde a boca toca na cara da moeda
    mouth(q.box, ("Mouth",), 0.0, PLAZA + 0.02, MOUTH - 0.2, 0.6, rim, GOLD3)
    for s in (-1, 1):
        mouth(q.box, ("MouthRim",), s * (MOUTH / 2 + 1.4), PLAZA - 0.02, 3.0, 0.6, rim - 1.6, GOLD)
    mouth(q.hit, (), 0.0, PLAZA, MOUTH + 5.8, 1.0, rim - 1.6)
    q.anchor(plaza, "CofraoPraca")
    plaza.attributes["NightTone"] = 0.72  # os globos acesos, sem estourar
    for u, w in MARKS:
        q.hit(plaza, (u, PLAZA + MARK_SIZE[1] / 2, w), (MARK_SIZE[0], MARK_SIZE[1], MARK_SIZE[0]), round_=True)
        mark_pool(q, plaza, u, w)

    name = Inst("Model", "Name")
    bank.add(name)
    x, y, z = q.at(0.0, 26.4, -6.75)
    board = decor.sign(name, "Board", x, y, z, 26.0, 8.4, 0.3, NAVY, "Banco Cofrão", GOLD, ry=q.ry, key="SHOP_Cofrao", font=decor.FONT_FAT)
    for gui in board.children:
        gui.attributes["BlockOnly"] = True  # o modelo já traz o nome em letras 3D
    q.anchor(name, "CofraoNome", alphas={"NomeEn": 1, "ContornoEn": 1})
    name.attributes.update(NightGlow="NomePt,NomeEn", NightSign=True, NightTone=0.6)
    return m


def mark_pool(q, parent, u, w):
    """A poça de luz de um poste da boca (a dos postes da rua, ruas.POOL): apagada de dia, o NightLights acende de noite. Ela cobre a calçada
    e acaba no meio-fio."""
    url = shops.ASSET_IDS.get(ruas.POOL["image"])
    if not url:
        return
    size = MARK_POOL["size"]
    p = q.ghost(parent, "MarkPool", (u, PLAZA + MARK_POOL["y"], w), (size, 0.02, size), CastShadow=False)
    image = Inst("ImageLabel", "Luz", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Image=Content(url), ImageColor3=Color.rgb(*MARK_POOL["color"]),
                 ImageTransparency=1 - MARK_POOL["alpha"])
    p.add(Inst("SurfaceGui", "Gui", Face=Token(1), SizingMode=Token(1), PixelsPerStud=ruas.POOL["pps"], LightInfluence=0.0, AutoLocalize=False,
               Enabled=False, MaxDistance=ruas.POOL["distance"], attributes={"NightPool": True}, children=[image]))


def pig(q, bank):
    """O porco-cofrinho mascarado, em pé na moeda do telhado."""
    m = Inst("Model", "Pig")
    bank.add(m)
    u, y, w = PIG_AT

    def at(a, b, c):
        return u + a, y + b, w + c
    q.ball(m, "Body", at(0, 11.6, 1.0), 17.6, PINK)
    for a in (-4.6, 4.6):
        for c in (-3.6, 5.8):
            q.cyl(m, "Leg", at(a, 2.6, c), 5.2, 4.6, PINK)
            q.cyl(m, "Hoof", at(a, 0.4, c), 0.8, 4.9, PINK2)
    q.cyl(m, "Snout", at(0, 11.2, -8.9), 3.4, 6.2, PINK, axis="z")
    q.cyl(m, "SnoutFace", at(0, 11.2, -10.7), 0.4, 5.4, PINK2, axis="z")
    q.box(m, "Mask", at(0, 14.4, -5.6), (15.0, 3.4, 5.2), NAVY)
    q.box(m, "Bow", at(0, 5.6, -7.0), (2.2, 2.0, 1.6), BILL)
    coin = Inst("Model", "Moeda")
    m.add(coin)
    q.cyl(coin, "Moeda", at(0, 20.4, 1.6), 1.4, 10.6, GOLD, axis="z")
    _snout(q, coin, at(0, 20.4, 0.9), 2.3, 0.2)
    ears, eyes = Inst("Model", "Orelhas"), Inst("Model", "Olhos")
    m.add(ears)
    m.add(eyes)
    for s in (-1, 1):
        q.cyl(m, "Nostril", at(s * 1.2, 11.2, -10.95), 0.2, 1.3, INK, axis="z")
        q.ball(m, "BowSide", at(s * 2.4, 5.6, -6.9), 3.2, BILL)
        q.ball(ears, "Orelhas", at(s * 5.4, 18.4, -2.8), 4.4, PINK)
        q.ball(ears, "Orelhas", at(s * 5.3, 18.3, -3.6), 3.4, PINK2)
        q.ball(eyes, "Olhos", at(s * 3.3, 14.4, -6.9), 3.2, WHITE)
        q.ball(eyes, "Olhos", at(s * 3.0, 14.2, -8.0), 1.5, INK)
    q.hit(m, at(0, 11.0, 0.0), (17.0, 22.0, 17.0), round_=True)
    q.anchor(m, "CofraoPorco", PIG_AT, parts=PIG_PARTS)
    m.attributes["Coin"] = True  # a tela solta a moeda na fenda de tempos em tempos (CofraoWorld)


def lobby(q, bank):
    """O saguão: a moeda no piso, os balcões, a fila com corda, os pilares e o lustre de moedas."""
    m = Inst("Model", "Lobby")
    bank.add(m)
    q.cyl(m, "FloorCoin", (0.0, 0.0, 14.0), 0.06, 20.0, GOLD)
    q.cyl(m, "FloorCoin", (0.0, 0.02, 14.0), 0.06, 18.2, GOLD3)
    q.cyl(m, "FloorCoin", (0.0, 0.04, 14.0), 0.06, 8.6, GOLD)
    for s in (-1, 1):
        q.cyl(m, "FloorCoin", (s * 1.8, 0.06, 14.0), 0.06, 2.4, GOLD2)
        q.box(m, "Skirting", (s * 26.0, 0.7, 12.2), (0.2, 1.4, 21.2), NAVY)
        q.box(m, "Rail", (s * 25.98, 1.6, 12.2), (0.26, 0.3, 21.2), GOLD)
    for u, w, sx, sz in COUNTERS:
        long = sx - sz
        q.box(m, "Counter", (u, COUNTER_H / 2 - 0.2, w), (long, COUNTER_H - 0.4, sz), NAVY)
        q.box(m, "CounterTop", (u, COUNTER_H - 0.2, w), (long, 0.4, sz + 0.5), GOLD)
        q.box(m, "CounterGlass", (u, (COUNTER_H + COUNTER_GLASS) / 2, w), (long, COUNTER_GLASS - COUNTER_H, 0.16), GLASS, "Glass", transparency=0.6)
        for s in (-1, 1):
            q.cyl(m, "CounterEnd", (u + s * long / 2, COUNTER_H / 2 - 0.2, w), COUNTER_H - 0.4, sz, NAVY)
            q.cyl(m, "CounterEnd", (u + s * long / 2, COUNTER_H - 0.2, w), 0.42, sz + 0.5, GOLD)
            q.cyl(m, "CounterPole", (u + s * long / 2, (COUNTER_H + COUNTER_GLASS) / 2, w), COUNTER_GLASS - COUNTER_H, 0.4, GOLD)
        q.hit(m, (u, COUNTER_GLASS / 2, w), (sx, COUNTER_GLASS, sz))
    for s in (-1, 1):  # a fila com corda
        for w in (4.6, 9.0):
            q.cyl(m, "Post", (s * 5.4, 1.6, w), 3.2, 0.4, GOLD)
            q.ball(m, "PostTop", (s * 5.4, 3.3, w), 0.8, GOLD)
            q.cyl(m, "PostFoot", (s * 5.4, 0.16, w), 0.32, 1.5, GOLD2)
        q.rod(m, "Rope", (s * 5.4, 2.9, 4.6), (s * 5.4, 2.2, 6.8), 0.34, RED)
        q.rod(m, "Rope", (s * 5.4, 2.2, 6.8), (s * 5.4, 2.9, 9.0), 0.34, RED)
    for k, (y, d) in enumerate(((17.4, 7.0), (16.4, 5.4), (15.5, 3.6))):  # o lustre: três moedas penduradas
        q.cyl(m, "Lamp", (0.0, y, 14.0), 0.7, d, (GOLD, GOLD2, GOLD)[k])
    q.ball(m, "LampBulb", (0.0, 14.8, 14.0), 1.5, CREAM, "Neon")
    q.cyl(m, "LampCord", (0.0, 18.9, 14.0), 2.4, 0.4, GOLD2)
    q.anchor(m, "CofraoSaguao", alphas=SEE_THROUGH)


def vault(q, bank):
    """O aro da porta, a porta, o cofre por dentro, o tubo, o relógio e a montanha do fundo."""
    m = Inst("Model", "VaultWall")
    bank.add(m)
    q.ring(m, "Ring", (0.0, 8.0, 29.7), 8.6, 1.5, STEEL2, 22, "Metal")
    q.box(m, "Sill", (0.0, 0.0, 32.0), (7.6, 0.06, 3.9), STEEL3, "Metal")
    for s in (-1, 1):
        q.cyl(m, "HingeKnob", (HINGE[0], 8.0 + s * 5.2, HINGE[2] - 0.4), 0.9, 1.7, GOLD, "Metal")
    q.anchor(m, "CofraoParede")

    door = Inst("Model", "Door")
    bank.add(door)
    leaf, wheel = Inst("Model", "Disco"), Inst("Model", "Volante")
    door.add(leaf)
    door.add(wheel)
    for name, y, w, h, d, color in (("Disco", 8.0, 30.0, 2.4, 15.6, STEEL2), ("Disco", 8.0, 28.95, 0.5, 14.4, STEEL), ("Disco", 8.0, 28.5, 0.6, 9.6, GOLD),
                                    ("Disco", 8.0, 28.4, 0.6, 8.6, STEEL3), ("Disco", 8.0, 31.3, 0.4, 9.2, STEEL2), ("Disco", 8.0, 31.6, 0.5, 5.0, GOLD),
                                    ("Disco", 8.0, 27.6, 1.4, 2.4, GOLD), ("Disco", 8.0, 26.9, 0.3, 1.9, WHITE)):
        q.cyl(leaf, name, (0.0, y, w), h, d, color, "Metal" if color != WHITE else "SmoothPlastic", axis="z")
    q.cyl(leaf, "Disco", (0.1, 7.8, 26.72), 0.1, 0.8, INK, axis="z")
    for s in (-1, 1):
        q.box(leaf, "Disco", (HINGE[0] - 1.9, 8.0 + s * 3.7, 28.1), (4.6, 1.8, 0.9), STEEL2, "Metal")
    q.ring(wheel, "Volante", (0.0, 8.0, 27.3), 2.45, 0.6, GOLD, 10, "Metal")
    for k in range(5):
        a = math.radians(90 + 72 * k)
        c, s = math.cos(a), math.sin(a)
        q.rod(wheel, "Volante", (1.1 * c, 8.0 + 1.1 * s, 27.3), (3.2 * c, 8.0 + 3.2 * s, 27.3), 0.5, GOLD, "Metal")
        q.ball(wheel, "Volante", (3.4 * c, 8.0 + 3.4 * s, 27.3), 0.95, RED)
    parts = {"Disco": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0)), "Volante": ((-HINGE[0], 8.0, -2.7), (0.0, 0.0, 1.0))}
    for k, a in enumerate(PINS):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pin = Inst("Model", f"Pino{k + 1}")
        door.add(pin)
        q.rod(pin, f"Pino{k + 1}", (4.7 * c, 8.0 + 4.7 * s, 28.9), (8.7 * c, 8.0 + 8.7 * s, 28.9), 1.0, GOLD, "Metal")
        parts[f"Pino{k + 1}"] = ((-HINGE[0], 8.0, 0.0), (-c, -s, 0.0))
    q.anchor(door, "CofraoPorta", HINGE, parts=parts)

    room = Inst("Model", "VaultRoom")
    bank.add(room)
    for s in (-1, 1):  # as gavetas de aço, em três fileiras
        for k in range(6):
            for y in (2.2, 6.2, 10.2):
                q.box(room, "Drawer", (s * 19.95, y, 37.0 + 4.6 * k), (0.5, 3.4, 4.0), STEEL3, "Metal")
        for y in (2.2, 6.2, 10.2):
            q.rod(room, "DrawerPull", (s * 19.6, y, 35.4), (s * 19.6, y, 61.6), 0.24, GOLD, "Metal")
        q.box(room, "Lamp", (s * 9.0, 15.95, 49.0), (1.2, 0.3, 22.0), CREAM, "Neon")
        q.box(room, "Lane", (s * 3.3, 0.0, 48.5), (0.4, 0.06, 28.0), GOLD)
    for k in range(4):
        for y in (2.2, 6.2):
            q.box(room, "Drawer", (-15.0 + 6.0 * k, y, 63.95), (5.0, 3.4, 0.5), STEEL3, "Metal")
    q.anchor(room, "CofraoSala")

    tube = Inst("Model", "Tube")
    bank.add(tube)
    u, _, w = TUBE_IN
    q.cyl(tube, "Glass", (u, 11.0, w), 10.2, 5.4, COOL, "Glass", transparency=0.6)
    for y, d in ((0.12, 6.8), (6.0, 6.2), (11.0, 6.2), (15.8, 6.6)):
        q.cyl(tube, "Ring", (u, y, w), 0.5, d, GOLD, "Metal")
    q.anchor(tube, "CofraoTubo", alphas=SEE_THROUGH)

    clock = Inst("Model", "Clock")
    bank.add(clock)
    u, y, w = CLOCK_AT
    q.cyl(clock, "Rim", (u, y, w + 0.5), 0.9, 6.0, GOLD, "Metal", axis="z")
    q.cyl(clock, "Face", (u, y, w + 0.1), 0.3, 5.2, WHITE, axis="z")
    for k in range(12):
        a = math.radians(30 * k)
        q.cyl(clock, "Tick", (u + 2.15 * math.sin(a), y + 2.15 * math.cos(a), w - 0.08), 0.1, 0.5 if k % 3 == 0 else 0.28, INK if k % 3 == 0 else STEEL2, axis="z")
    hand = Inst("Model", "Ponteiro")
    clock.add(hand)
    q.box(hand, "Ponteiro", (u, y + 0.85, w - 0.2), (0.36, 2.1, 0.12), RED)
    q.cyl(hand, "Ponteiro", (u, y, w - 0.24), 0.2, 0.8, RED, axis="z")
    q.anchor(clock, "CofraoRelogio", CLOCK_AT, parts={"Ponteiro": ((0.0, 0.0, 0.0), (0.0, 0.0, -1.0))})

    # a montanha do fundo, em quatro camadas (Monte1, a base, a Monte4, o porco de ouro): a tela de cada um esconde as de cima conforme ele pega as
    # pilhas (CofraoPiles). A colisão é um bloco só, alto o bastante para ninguém subir, entre as duas pilhas do fundo
    hill = Inst("Model", "Mountain")
    bank.add(hill)
    tiers = {}
    for k in range(1, 5):
        tiers[k] = Inst("Model", f"Monte{k}")
        hill.add(tiers[k])
    for k, u, y, h, d in ((1, -3.3, 0.9, 1.8, 5.0), (1, 3.3, 0.95, 1.9, 5.0), (1, 0.0, 1.1, 2.2, 5.6), (2, -1.4, 3.0, 1.6, 3.4), (2, 1.5, 3.05, 1.7, 3.2), (3, 0.0, 4.6, 1.5, 3.0)):
        q.cyl(tiers[k], f"Monte{k}", (u, y, 60.9), h, d, GOLD if (k + (u == 0.0)) % 2 else GOLD2, "Metal")
    for u, turn in ((-1.7, 14), (1.9, -10)):
        q.box(tiers[1], "Monte1", (u, 0.32, 57.7), (2.2, 0.64, 0.9), GOLD3, "Metal", ry=turn)
    q.ball(tiers[4], "Monte4", (0.0, 6.5, 60.9), 2.5, GOLD, "Metal")
    q.cyl(tiers[4], "Monte4", (0.0, 6.45, 59.65), 0.7, 1.1, GOLD3, "Metal", axis="z")
    for s in (-1, 1):
        q.box(tiers[4], "Monte4", (s * 0.75, 7.6, 60.6), (0.7, 0.8, 0.24), GOLD2, "Metal", ry=s * 14)
    q.hit(hill, (0.0, 3.75, 61.3), (9.2, 7.5, 5.4))
    q.anchor(hill, "CofraoMontanha", parts={f"Monte{k}": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0)) for k in tiers})


def backroom(q, bank):
    """A salinha do bueiro, onde o banco guarda a faxina e o arquivo morto: ninguém mandou modelo dela, então é feita aqui, de peças redondas e
    dos modelos que o jogo já tem (o gato que dorme no serviço, a caixa de luz, a lixeira)."""
    m = Inst("Model", "Backroom")
    bank.add(m)
    copper, wood = (196, 104, 62), (214, 152, 88)
    q.box(m, "Skirting", (-39.55, 0.5, 19.0), (0.12, 1.0, 22.0), BRICK2)
    q.box(m, "Skirting", (-27.15, 0.5, 15.4), (0.12, 1.0, 15.0), BRICK2)
    q.box(m, "Skirting", (-33.35, 0.47, 7.95), (12.2, 0.98, 0.12), BRICK2)
    q.box(m, "Skirting", (-33.35, 0.47, 30.0), (12.2, 0.98, 0.12), BRICK2)
    for w, d, color in ((9.5, 1.1, STEEL2), (11.0, 0.7, copper)):  # os canos que sobem, com as abraçadeiras, e o que atravessa a sala
        q.cyl(m, "Pipe", (-38.7, 6.0, w), 12.0, d, color, "Metal")
        for y in (3.0, 9.0):
            q.cyl(m, "PipeJoint", (-38.7, y, w), 0.5, d + 0.4, GOLD, "Metal")
    q.ball(m, "PipeJoint", (-38.7, 10.9, 11.0), 1.1, GOLD, "Metal")
    q.rod(m, "Pipe", (-38.7, 10.9, 11.0), (-38.7, 10.9, 30.0), 0.7, copper, "Metal")
    q.ring(m, "Valve", (-38.7, 6.2, 8.6), 0.8, 0.24, RED, 8)
    q.cyl(m, "Valve", (-38.7, 6.2, 8.7), 0.5, 0.4, GOLD, axis="z")
    # a estante do arquivo morto: caixas com tampa e etiqueta, e o gato em cima
    for w in (19.6, 28.4):
        for u in (-39.2, -36.8):
            q.cyl(m, "ShelfPost", (u, 4.6, w), 9.2, 0.4, STEEL2, "Metal")
            q.ball(m, "ShelfKnob", (u, 9.3, w), 0.6, GOLD)
    for y in (1.0, 4.4, 7.8):
        q.box(m, "Shelf", (-38.0, y, 24.0), (2.9, 0.3, 9.2), STEEL3, "Metal")
    for y, w, sx, sy, color, lid in ((1.15, 21.6, 2.6, 1.7, (214, 170, 116), (188, 140, 90)), (1.15, 25.0, 2.8, 2.0, (214, 170, 116), (188, 140, 90)),
                                     (4.55, 22.0, 2.7, 1.8, PINK, PINK2), (4.55, 25.6, 2.8, 1.6, (214, 170, 116), (188, 140, 90)),
                                     (7.95, 26.4, 2.4, 1.3, BILL, (58, 140, 78))):
        q.box(m, "File", (-38.0, y + sy / 2, w), (2.0, sy, sx), color)
        q.box(m, "FileLid", (-38.0, y + sy + 0.12, w), (2.24, 0.34, sx + 0.24), lid)
        q.box(m, "FileTag", (-36.97, y + sy * 0.5, w), (0.08, 0.6, 1.1), WHITE)
    cat = Inst("Model", "Cat")
    m.add(cat)
    q.anchor(cat, "Gato", (-38.0, 7.95, 21.9), ry=200, scale=1.25)
    # o canto da faxina: o balde com o esfregão, a caixa de luz e a lixeira
    q.cyl(m, "Bucket", (-29.2, 0.9, 10.2), 1.8, 2.0, GLASS2)
    q.cyl(m, "BucketRim", (-29.2, 1.8, 10.2), 0.24, 2.3, STEEL3, "Metal")
    q.rod(m, "Mop", (-29.1, 1.0, 10.1), (-28.0, 7.4, 8.7), 0.28, wood)
    q.ball(m, "MopHead", (-29.1, 1.9, 10.1), 1.3, CREAM)
    box, bin_ = Inst("Model", "FuseBox"), Inst("Model", "OfficeBin")
    m.add(box)
    m.add(bin_)
    q.anchor(box, "CaixaLuz", (-32.6, 2.2, 7.8), ry=180)
    q.anchor(bin_, "Lixeira", (-28.4, 0.0, 21.2), scale=1.5)
    q.cyl(m, "Cord", (-33.5, 11.0, 19.0), 2.0, 0.12, INK)
    q.cyl(m, "LampShade", (-33.5, 10.1, 19.0), 0.5, 2.4, GOLD)
    q.ball(m, "Bulb", (-33.5, 9.7, 19.0), 1.0, CREAM, "Neon")
    q.hit(m, (-38.0, 4.8, 24.0), (3.0, 9.6, 9.6))


def sewers(q, bank):
    """O par de bueiros do Banco: o da praça, de aro dourado com o focinho do porco, e o da salinha."""
    folder = Inst("Folder", "Sewers")
    bank.add(folder)
    look = Inst("Model", "SewerLids")
    bank.add(look)
    for name, (u, y, w) in (("Street", STREET_SEWER), ("Room", ROOM_SEWER)):
        q.cyl(look, "Rim", (u, y + 0.05, w), 0.1, 5.0, GOLD, "Metal")
        q.cyl(look, "Lid", (u, y + 0.08, w), 0.1, 4.2, STEEL2, "Metal")
        q.cyl(look, "Snout", (u, y + 0.13, w), 0.12, 2.2, GOLD, "Metal")
        for s in (-1, 1):
            q.cyl(look, "Nostril", (u + s * 0.46, y + 0.16, w), 0.12, 0.6, INK)
        g = q.ghost(folder, name, (u, y + 0.1, w), (1.0, 0.2, 1.0), attributes={"Zone": ZONE})
        prompt = Inst("ProximityPrompt", "SewerPrompt", ActionText="Entrar", ObjectText="Bueiro", MaxActivationDistance=REACH, HoldDuration=0.0, RequiresLineOfSight=False)
        prompt.attributes.update(For="All", ActionKey="SEWER_PROMPT", ObjectKey="SEWER_NAME")
        g.add(prompt)


def works(q, bank):
    """O que o servidor procura: a porta que fecha e abre, o caixa, o alarme, os postos dos robôs e a frente para a polícia; e as luzes."""
    def block(name, c, size, ry, on):
        p = common.box(name, *q.at(*c), *size, STONE, ry=q.ry + ry, transparency=1, CanTouch=False, collide=on)
        if not on:
            p.props["CanQuery"] = False
        bank.add(p)
    # fechada: o vão inteiro; dos lados dele, até o buraco redondo, nunca se passa
    block("DoorBlock", (0.0, 7.75, 31.0), (15.0, 15.5, 2.4), 0.0, True)
    for s in (-1, 1):
        q.hit(bank, (s * 5.95, 7.75, 32.0), (3.1, 15.5, 3.9))
    a = math.radians(DOOR_ANGLE)
    u, w = HINGE[0] - HINGE[0] * math.cos(a), HINGE[2] - HINGE[0] * math.sin(a)  # o meio do disco aberto
    block("DoorLeaf", (u, 8.0, w), (15.2, 15.6, 2.6), -DOOR_ANGLE, False)

    register = q.ghost(bank, "Register", (DRILL_AT[0], 3.0, DRILL_AT[2] + 0.4))
    register.attributes["ShopId"] = ID
    beacon = common.pbox(bank, "Alarm", *q.at(0.0, 18.3, 28.8), 1.8, 1.8, 1.8, (150, 30, 30), shape=BALL, **SOFT)
    q.box(bank, "AlarmBase", (0.0, 18.3, 29.8), (2.6, 2.2, 0.5), STEEL2, "Metal")
    beacon.add(Inst("PointLight", "Light", Color=Color.rgb(255, 40, 40), Range=60.0, Brightness=4.0, Enabled=False))
    door = Inst("Model", "FrontDoor")
    bank.add(door)
    q.ghost(door, "Center", (0.0, 1.8, -10.0))
    posts = Inst("Folder", "GuardPosts")
    bank.add(posts)
    for i, (u, w) in enumerate(POSTS, 1):
        q.ghost(posts, f"Post{i}", (u, 1.5, w), (2.0, 3.0, 2.0), attributes={"Kind": "RoboCofrao", "Facing": True})
    rooms = Inst("Folder", "Rooms")  # quem está aqui dentro vê a borda vermelha da tela durante o alarme (ShopAlarmEdge)
    bank.add(rooms)
    q.ghost(rooms, "SalesFloor", (0.0, 9.0, 16.0), (52.0, 20.0, 31.0))
    q.ghost(rooms, "Vault", (0.0, 9.0, 48.0), (41.0, 20.0, 33.0))
    lamps = Inst("Folder", "Lights")  # somadas, o chão não passa de 1,5 (test_interiors.py): recebia 3,4 e o saguão saía branco na tela
    bank.add(lamps)
    for name, at, color, rng, bright in (
        ("LobbyLamp", (0.0, 13.4, 13.0), WARM, 44.0, 0.95), ("DoorLamp", (0.0, 9.0, 22.0), WARM, 20.0, 0.45), ("VaultLamp", (0.0, 13.0, 44.0), COOL, 38.0, 0.85),
        ("VaultLamp", (0.0, 9.0, 55.0), WARM, 32.0, 0.75), ("RoomLamp", (-33.5, 9.0, 19.0), WARM, 22.0, 1.0), ("PorchLamp", (0.0, 14.0, -5.0), WARM, 30.0, 0.6)):
        decor.light(q.ghost(lamps, name, at, (0.4, 0.4, 0.4), CastShadow=False), color, rng, bright)


def build(x, y, z, ry):
    """O Model Cofrao com a soleira da porta em (x, y, z), a frente girada ry graus (0 = para -Z)."""
    q = Quadro(x, y, z, ry)
    bank = Inst("Model", ID, attributes={"ShopId": ID, "Zone": ZONE})
    q.ghost(bank, "Frame", (0.0, 0.0, 0.0))
    for part in (hall, shell, pig, lobby, vault, backroom, sewers, works):
        part(q, bank)
    return bank


def _copy(out, whole):
    """A cópia de teste, fora do repositório: o jogo com o Banco no lugar dele, no mapa inteiro ou sozinho em cima do terreno."""
    import build as game
    import world
    out = os.path.abspath(out)
    if out.startswith(os.path.normpath(os.path.join(common.ROOT, "..")) + os.sep):
        raise SystemExit("a cópia de teste não pode ficar dentro do repositório")
    real = world.build_world

    def lugar(asset_ids=None):
        top = real(asset_ids) if whole else [Inst("Model", "Map"), Inst("Folder", "Plots"), Inst("Folder", "BigHeists")]
        folder = next(i for i in top if i.name == "BigHeists")
        if not any(i.name == ID for i in folder.children):
            folder.add(build(*door_place()))
        return top
    world.build_world = lugar
    game.build(out)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    _copy(sys.argv[1], "--mapa" in sys.argv[2:])
    print("cópia de teste:", os.path.abspath(sys.argv[1]))
