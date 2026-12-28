"""
O bairro do Centro Financeiro (a zona 6): as torres, os vasos de moeda, os bancos de praça, a grama aparada e o banco sem taxa.

Tudo tem lugar por conta, na planta de agora (x de 1245 a 1485), e nada sorteia: a zona abriu depois das outras e não embaralha o resto do mapa.
O Banco Cofrão, no canto do fim (cofrao.py), é a estrela: do lado dele só fica alto o que está antes da travessa (a calculadora), e do arco até a
porta dele a vista é livre. As outras três torres ficam do outro lado da rua, uma diferente da outra. O que se vê é o modelo do Blender
(art/blender/Cofrao.py), e a versão em blocos arredondados fica por baixo dele; só as Hitboxes colidem.
  build        o que fica no gramado (Map.Zone6Decor): as torres com o piso da frente, os vasos, as árvores e o banco sem taxa
  street       o que fica na calçada (Map.StreetLife): a placa com o nome da rua, os bancos, os vasos e as lixeiras de se esconder
  money_tree   a árvore de dinheiro do meio da pracinha de cada braço da travessa (travessas.py)
  PIGEONS      onde pousa o bando de pombos da zona (world.build_critters)
"""
import functools
import math

import common
import decor
import props
import ruas
import street as street_spec
import travessas
from cofrao import Quadro
from decor import FLOOR, FONT_HAND, SIDEWALK, C, D
from rbxlx import Inst
from swap import hitboxes

STONE, STONE2 = (242, 235, 220), (216, 204, 182)
GLASS, GLASS2, SHINE = (96, 170, 235), (58, 122, 200), (190, 228, 252)
GOLD, GOLD2 = (255, 196, 64), (234, 156, 36)
NAVY, CORAL, PURPLE = (26, 40, 82), (214, 98, 82), (112, 96, 196)
BILL, BILL2, PINK, CREAM = (88, 176, 104), (52, 128, 76), (255, 150, 170), (255, 246, 220)
LIT, LCD = (255, 226, 150), (198, 226, 172)  # a janela acesa e o visor da calculadora
LEAF = (74, 178, 134)

# o que cada modelo pode pesar e as caixas que colidem, no quadro dele: (cx, cy, cz, sx, sy, sz, redondo)
MODELS = {
    "TorreFinanceira1": dict(tris=1500, solids=[(0, 27.5, 0, 28.6, 55, 13, False), (0, 27.5, 0, 16, 55, 25.6, False)]
                             + [(a * 8, 27.5, b * 6.5, 12.6, 55, 12.6, True) for a in (-1, 1) for b in (-1, 1)]),
    "TorreFinanceira2": dict(tris=1500, solids=[(0, 33.5, 0, 28.0, 67, 28.0, True)]),
    "TorreFinanceira3": dict(tris=1500, solids=[(0, 11.7, 0, 47.0, 23.4, 11, False), (0, 11.7, 0, 30, 23.4, 27.0, False)]
                             + [(a * 15, 11.7, b * 5, 16.6, 23.4, 16.6, True) for a in (-1, 1) for b in (-1, 1)]),
    "TorreFinanceira4": dict(tris=1500, solids=[(0, 20.2, 0, 24.0, 40.4, 15.2, False)]),
    "VasoFinanceiro": dict(tris=800, solids=[(0, 0.8, 0, 2.3, 1.6, 2.3, True)]),
}

# (modelo, x, |z| do meio, lado, o piso de pedra da frente: (largura, até onde), os vasos do piso). A de gravata deu um passo para trás em 27/12: na
# frente dela, no lugar em que ela estava, fica a Moeda Forte (small_shops.py), e a porta dela dá para os fundos da loja (sem piso)
TOWERS = (
    ("TorreFinanceira4", 1261.5, 56.0, -1, (9.0, 47.0), (-7.0, 7.0)),
    ("TorreFinanceira1", 1333.0, 88.0, 1, None, ()),
    ("TorreFinanceira3", 1388.0, 64.0, 1, (30.0, 50.2), (-12.6, 12.6)),
    ("TorreFinanceira2", 1445.0, 56.5, 1, (9.0, 43.0), (-8.6, 8.6)),
)
TREES = ((1254.0, 70.0, 1.05), (1266.0, 92.0, 1.2), (1359.0, 92.0, 1.15), (1420.0, 90.0, 1.1), (1312.0, -88.0, 1.05), (1334.0, -104.0, 1.2))  # (x, z, escala)
# a calçada: (x, lado) de cada coisa, no que sobra entre os postes (world.LAMP_X), a boca da travessa e a boca da praça do Banco
BENCHES = ((1365.0, 1), (1445.0, 1), (1349.0, -1), (1442.0, -1))
BINS = ((1353.0, 1), (1433.0, 1), (1328.0, -1), (1430.0, -1))
VASES = ((1311.6, 1), (1405.0, 1), (1453.0, -1))
NO_FEE = (1322.0, -50.0)  # o banco sem taxa: um banco de praça sozinho no gramado
PIGEONS = ((1321.0, -41.4),)


def _alone(draw):
    """A madeira do banco e a lixeira sorteiam o tom: depois do desenho o sorteio volta ao que era, e o resto do mapa sai igual."""
    @functools.wraps(draw)
    def run(*args):
        state = common.RNG.getstate()
        try:
            return draw(*args)
        finally:
            common.RNG.setstate(state)
    return run


def _model(parent, name, model, x, y0, z, ry, scale=1.0, **kw):
    """Um modelo do bairro: a peça que troca, as caixas que colidem e o quadro para desenhar os blocos."""
    m = Inst("Model", name)
    parent.add(m)
    q = Quadro(x, y0, z, ry)
    q.anchor(m, model, scale=scale, **kw)
    hitboxes(m, MODELS[model]["solids"], x, y0, z, ry, scale)
    return m, q


def _prism(q, m, y0, y1, w, d, r, color, mat="SmoothPlastic", name="OfficeWall"):
    """Um andar de canto redondo: duas caixas cruzadas e um cilindro em cada canto (as beiradas a 0,02 uma da outra, para não cintilar)."""
    y, h = (y0 + y1) / 2, y1 - y0
    q.box(m, name, (0, y, 0), (w, h, d - 2 * r), color, mat)
    q.box(m, name, (0, y, 0), (w - 2 * r, h - 0.08, d), color, mat)
    for a in (-1, 1):
        for b in (-1, 1):
            q.cyl(m, name, (a * (w / 2 - r), y, b * (d / 2 - r)), h - 0.04, 2 * r, color, mat)


def _door(q, m, w, top, ring=GOLD):
    """A porta de topo redondo com o aro dourado, na face da frente (w)."""
    for k, (d, dw, color) in enumerate(((5.6, 0.1, ring), (4.6, 0.2, SHINE))):  # (o pé e as costas da folha a 0,02 dos do aro)
        foot = 0.4 + 0.02 * k
        q.box(m, "TowerDoor", (0, (foot + top - d / 2) / 2, w - dw / 2 - 0.01 * k), (d, top - d / 2 - foot, 0.3 + dw - 0.02 * k), color)
        q.cyl(m, "TowerDoor", (0, top - d / 2, w - dw / 2), 0.3 + dw, d - 0.04, color, axis="z")


def _tip(q, m, u, y, w, half, drop, thick, color):
    """A ponta de baixo da gravata: duas cunhas que se encontram no meio."""
    for s in (-1, 1):
        q.wedge(m, "Tie", (u + s * half / 2, y - drop / 2, w), (thick, drop, half), ((0.0, 0.0, -s), (0.0, -1.0, 0.0), (-s, 0.0, 0.0)), color, CastShadow=False)


def tower_tie(parent, x, y0, z, ry):
    """A torre de gravata: sete andares de vidro, a gola de pedra e a gravata azul-marinho com o alfinete de moeda."""
    m, q = _model(parent, "OfficeTower", "TorreFinanceira1", x, y0, z, ry)
    _prism(q, m, 0.0, 1.3, 29.0, 26.0, 6.4, STONE)
    _prism(q, m, 1.25, 6.3, 27.2, 24.2, 5.6, NAVY)
    _prism(q, m, 6.2, 7.9, 30.4, 27.4, 7.0, STONE)
    _prism(q, m, 7.85, 51.5, 28.0, 25.0, 6.0, GLASS)
    for k in range(1, 7):
        y = 7.9 + 6.4 * k - 0.65
        q.box(m, "OfficeBand", (0, y, 0), (28.5, 1.1, 13.4), STONE)
        q.box(m, "OfficeBand", (0, y, 0), (16.4, 1.0, 25.5), STONE)
    _prism(q, m, 51.4, 55.0, 30.4, 27.4, 7.0, STONE)
    face = -12.9
    q.box(m, "Tie", (0, 51.2, face - 1.1), (4.0, 3.4, 0.7), NAVY)
    for y, h, w, thick in ((46.0, 7.4, 3.2, 0.6), (38.9, 7.2, 4.2, 0.56), (31.9, 7.2, 5.2, 0.6)):
        q.box(m, "Tie", (0, y, face), (w, h, thick), NAVY)
        q.box(m, "TieStripe", (0, y, face - 0.08), (w + 0.04, 0.9, 0.6), GOLD)
    _tip(q, m, 0, 28.32, face, 2.6, 2.4, 0.6, NAVY)
    q.cyl(m, "TiePin", (0, 42.5, face - 0.3), 0.7, 3.0, GOLD, axis="z")
    for u, k in ((-9.0, 1), (9.0, 1), (9.0, 3), (-9.0, 4), (9.0, 6)):
        q.box(m, "TowerWindow", (u * 0.72, 7.9 + 6.4 * k + 2.4, -12.45), (3.0, 3.6, 0.3), LIT)
    _door(q, m, -12.1, 5.9)
    return m


def tower_coins(parent, x, y0, z, ry):
    """A torre de moedas: seis moedas de vidro verde com a beirada dourada, uma em cima da outra e nenhuma bem alinhada."""
    m, q = _model(parent, "OfficeTower", "TorreFinanceira2", x, y0, z, ry)
    q.cyl(m, "OfficeWall", (0, 0.7, 0), 1.4, 28.6, STONE)
    for k, (u, w, r) in enumerate(((0, 0, 13.4), (0.6, -0.3, 12.7), (-1.0, 0.5, 12.2), (0.8, 0.6, 11.6), (-0.3, -0.8, 11.0), (1.5, 0.2, 10.4))):
        y = 1.3 + 11.0 * k
        q.cyl(m, "OfficeWall", (u, y + 5.5, w), 9.0, 2 * r - 0.8, BILL if k % 2 == 0 else BILL2)
        for dy in (0.6, 10.4):
            q.cyl(m, "TowerRim", (u, y + dy, w), 1.2 - 0.02 * k, 2 * r, GOLD)
        for a in (-24, 24) if k % 2 == 0 else (0,):
            s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
            q.box(m, "TowerWindow", (u + s * (r - 0.45), y + 5.5, w - c * (r - 0.45)), (2.4, 3.8, 0.5), LIT, ry=-a)
    q.box(m, "TowerDoorway", (0, 3.3, -12.9), (7.4, 5.0, 1.6), GOLD2)
    _door(q, m, -13.7, 5.6)
    return m


def tower_bolsa(parent, x, y0, z, ry):
    """A Bolsa: baixa e larga, com o quadro de números na frente e o sino de ouro no telhado."""
    m, q = _model(parent, "OfficeTower", "TorreFinanceira3", x, y0, z, ry)
    _prism(q, m, 0.0, 1.4, 47.2, 27.2, 8.4, STONE)
    _prism(q, m, 1.35, 7.1, 45.0, 25.0, 7.4, NAVY)
    _prism(q, m, 7.0, 8.8, 48.6, 28.6, 9.0, STONE)
    _prism(q, m, 8.75, 21.3, 46.0, 26.0, 8.0, CORAL)
    _prism(q, m, 21.2, 23.4, 48.4, 28.4, 9.0, STONE)
    q.cyl(m, "Bell", (0, 24.2, 0), 1.6, 24.4, NAVY)
    q.ball(m, "Bell", (0, 21.9, 0), 23.4, GOLD)
    q.cyl(m, "Bell", (0, 34.0, 0), 1.6, 2.4, GOLD2)
    q.ball(m, "Bell", (0, 35.4, 0), 5.0, GOLD)
    q.box(m, "Board", (0, 14.9, -13.3), (31.6, 12.0, 0.8), GOLD)
    q.box(m, "Board", (0, 14.9, -13.5), (30.0, 10.4, 0.8), NAVY)
    for k, (h, color) in enumerate(((2.6, BILL), (4.0, BILL), (3.2, PINK), (5.4, BILL), (7.0, GOLD))):  # o gráfico do dia: sobe, cai um pouco e sobe
        q.box(m, "BoardBar", (-10.4 + 5.2 * k, 10.8 + h / 2, -13.75), (3.0, h, 0.7), color)
    for s in (-1, 1):
        q.box(m, "TowerWindow", (s * 12.4, 4.2, -12.5), (3.2, 3.4, 0.3), LIT)
    _door(q, m, -12.5, 6.4)
    return m


def tower_calculator(parent, x, y0, z, ry):
    """A calculadora: o prédio roxo de canto redondo com o visor, as dezesseis teclas e a fita de papel saindo por cima."""
    m, q = _model(parent, "OfficeTower", "TorreFinanceira4", x, y0, z, ry)
    q.box(m, "OfficeWall", (0, 20.4, 0), (24.0, 34.0, 15.1), PURPLE)
    q.box(m, "OfficeWall", (0, 20.4, 0), (18.0, 40.0, 15.0), PURPLE)
    for a in (-1, 1):
        for b in (-1, 1):
            q.cyl(m, "OfficeWall", (a * 9.0, 20.4 + b * 17.0, 0), 15.05, 6.0, PURPLE, axis="z")
    q.box(m, "Screen", (0, 33.6, -7.5), (21.2, 8.8, 0.5), NAVY)
    q.box(m, "Screen", (0, 33.6, -7.65), (20.0, 7.56, 0.5), LCD)
    for k in range(4):
        q.box(m, "ScreenDigit", (8.0 - 3.6 * k, 33.4, -7.8), (2.2, 4.4, 0.4), BILL2)
        q.box(m, "ScreenDigit", (8.0 - 3.6 * k, 33.4 + (0.9 if k % 2 else -0.9), -7.85), (0.9, 1.5, 0.4), LCD)
    for i in range(4):
        for j in range(4):
            color = GOLD if j == 3 else PINK if (i, j) == (3, 0) else LIT if (i * 4 + j) % 5 == 1 else CREAM
            q.box(m, "Key", (-7.5 + 5.0 * j, 26.0 - 5.2 * i, -7.8), (4.0, 4.0, 1.0), color)
    q.box(m, "Paper", (0, 44.0, 1.4), (12.0, 8.4, 0.4), CREAM)
    q.cyl(m, "Paper", (0, 47.9, 0.4), 12.04, 2.2, CREAM, axis="x")
    return m


def vase(parent, x, z, y0, s=1.0, ry=0.0):
    """O vaso do bairro: de pedra com o aro dourado e a arvorezinha redonda que dá moeda."""
    m, q = _model(parent, "MoneyVase", "VasoFinanceiro", x, y0, z, ry, s)
    q.cyl(m, "Vase", (0, 0.62 * s, 0), 1.24 * s, 2.2 * s, STONE)
    q.cyl(m, "Vase", (0, 1.12 * s, 0), 0.34 * s, 2.4 * s, GOLD)
    q.cyl(m, "VaseTrunk", (0, 1.9 * s, 0), 1.6 * s, 0.42 * s, (150, 104, 72))
    q.ball(m, "VaseBush", (0, 3.72 * s, 0), 2.6 * s, LEAF)
    for a, dy in ((20, 0.5), (140, -0.3), (260, 0.2)):
        r = math.radians(a)
        q.ball(m, "VaseCoin", (1.12 * s * math.sin(r), (3.72 + dy) * s, -1.12 * s * math.cos(r)), 0.56 * s, GOLD)
    return m


def money_tree(parent, x, z, y0):
    """O meio da pracinha da travessa: a árvore de dinheiro, o vaso do bairro em ponto grande."""
    return vase(parent, x, z, y0, 2.3)


def _bench(parent, x, z, ry, y0):
    return props.street_bench(parent, x, z, ry, y0=y0, **dict(zip(("wood", "metal"), ruas.BENCH[6])))


def no_fee(parent):
    """O banco sem taxa: um banco de praça de verdade, com a placa pintada à mão do lado."""
    x, z = NO_FEE
    m = Inst("Model", "NoFeeBank")
    C(m, "NoFeeFloor", x + 2.4, (0.08 + FLOOR) / 2, z, 0.08 - FLOOR, 13.0, STONE2, "Concrete", exact=True, shadow=False)
    _bench(m, x, z, 0.0, 0.08)
    for k in (-1, 1):
        D(m, "NoFeeLeg", x + 6.0 + k * 1.6, 1.3, z - 0.6, 0.34, 2.6, 0.34, (120, 78, 52), "Wood", exact=True, shadow=False)
    decor.sign(m, "NoFeeSign", x + 6.0, 3.1, z - 0.3, 5.0, 2.7, 0.3, CREAM, "BANCO\nSEM TAXA", NAVY, ry=180, key="STREET_NO_FEE", font=FONT_HAND)
    parent.add(m)


def _tree(parent, x, z, s):
    decor._tree_model(parent, "ArvoreRedonda", "BankTree", x, z, FLOOR, s, (x * 37 + z * 11) % 360, 1.3, True)
    ruas.tree_blocks(parent.children[-1], "ArvoreRedonda", x, z, FLOOR, s)


@_alone
def build(m, pl):
    """O que fica no gramado da zona 6."""
    draw = dict(TorreFinanceira1=tower_tie, TorreFinanceira2=tower_coins, TorreFinanceira3=tower_bolsa, TorreFinanceira4=tower_calculator)
    for model, x, z, side, floor, vases in TOWERS:
        draw[model](m, x, FLOOR, side * z, 0.0 if side > 0 else 180.0)
        pl.reserve(x, side * z, 50 if model == "TorreFinanceira3" else 32, 30)
        if not floor:
            continue
        (wide, reach), near = floor, travessas.WALK1 + 0.05
        D(m, "Forecourt", x, (0.1 + FLOOR) / 2, side * (near + reach) / 2, wide, 0.1 - FLOOR, reach - near, STONE2, "Concrete", exact=True, shadow=False,
          solid=True)
        for u in vases:
            vase(m, x + u, side * (reach - 3.4), 0.1 if abs(u) < wide / 2 else FLOOR + 0.1)
    for x, z, s in TREES:
        _tree(m, x, z, s)
    no_fee(m)


@_alone
def street(m):
    """O que fica na calçada da zona 6, na faixa de serviço: a de andar fica livre."""
    props.street_sign(m, 1259.0, street_spec.SIGN_Z, street_spec.STREETS[6])
    for x, side in BENCHES:
        _bench(m, x, side * (travessas.WALK0 + 1.2), 0.0 if side > 0 else 180.0, SIDEWALK)
    for x, side in BINS:
        s = props.BIN_HIDE
        props.bin_(m, x, side * (travessas.WALK0 + 0.1 + props.BIN_R * s), color=BILL, s=s)
    for x, side in VASES:
        vase(m, x, side * travessas.SERVICE, SIDEWALK)
