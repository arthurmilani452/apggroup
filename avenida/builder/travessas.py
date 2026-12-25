"""
A rua larga e as travessas (pedidos do dono: "aumentar as ruas em si", "mais larga eu diria ser mais estendida", "tudo muito bem feito na 3d"): as
medidas do corte da rua, as cores de cada zona, as seis travessas e as peças novas do chão, num lugar só, para o world.py, o ruas.py e os testes.
Os modelos são do art/blender/RuaNova.py (Rua*); sem modelo aparece a versão em blocos daqui.

O corte da avenida, do meio para fora (|z|, em studs):
  0 a 23,00        o asfalto (topo 0,12), com a linha da borda em LINE
  23,00 a 24,05    a sarjeta, mais funda (só se vê: por baixo passa o chão invisível base(), na altura da pista, e ninguém prende o pé)
  24,05 a 24,85    o meio-fio (topo 0,45), com o meio em CURB
  24,90 a 27,90    a faixa de serviço da calçada (postes, placas, lixeiras, bancos)
  27,90 a 34,95    a faixa de andar, livre (os pedestres andam em world.LANE_Z); as lojas começam em 35

A travessa de cada zona (TRAVESSAS) cruza a avenida em x: asfalto de 14, sarjeta e meio-fio dos dois lados (a rua fica com 16), calçada, e quatro
esquinas redondas com o meio da curva em (x +- MOUTH, +-CORNER). Cada braço acaba numa pracinha redonda com a cara da zona: serve de fuga e de
passeio, e ninguém bate num muro.

Colisão: só o chão (reto e liso, na altura da pista ou da calçada), o meio-fio (uma Hitbox comprida em cada trecho) e o tronco das árvores. Remendo,
trinca, tachão, lombada, faixa e pintura não colidem. Nada aqui sorteia.
"""
import math

import common
import decor
import ruas
from common import box
from decor import FLOOR, SIDEWALK, C, D, frame
from rbxlx import Color, Content, Inst, Token, UDim2
from swap import anchor, hitbox

ROAD = 0.12  # o topo da pista (world.ROAD)
ASPHALT = 23.0  # |z| onde o asfalto acaba e a sarjeta começa
CURB, CURB_W, CURB_TOP = 24.45, 0.8, 0.45  # o meio-fio: |z| do meio, a largura e o topo
WALK0, SPLIT, WALK1 = 24.9, 27.9, 34.95  # a calçada: a beira do meio-fio, a divisa das duas faixas e a beira de fora
SERVICE = 26.4  # |z| dos postes, das placas e dos móveis (o meio da faixa de serviço)
LINE = 22.7  # |z| da linha branca da borda, rente à sarjeta (a faixa de pedestre acaba em 22,4)
BASE, BASE_TOP = 24.9, 0.115  # o chão invisível por baixo da avenida inteira e das travessas: meia largura e topo (um fio abaixo do asfalto)
MOUTH, CORNER = 14.45, 30.45  # a esquina: o meio da curva (raio 6 no meio da pedra), a partir do meio da travessa (x) e da avenida (|z|)
CORNER_WALK, CORNER_STONE = 5.55, 6.4  # e os raios do canto da calçada e da beira de fora da pedra
HALF, SIDE_CURB, SIDE0 = 7.0, 8.45, 8.9  # a travessa: meio asfalto, o meio do meio-fio e a beira da calçada (que vai até MOUTH)


def H(text):
    return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))


# A cor de cada zona. road: a do meio da imagem do asfalto (a esquina e o remendo casam com ela) · image: a imagem (Shared/AssetIds) · kind: a
# família do meio-fio · curb: o que a âncora repinta nele · corner: o canto da calçada e o sol de pedra da esquina · service: a faixa de serviço ·
# worn: a faixa de pedestre gasta. A 6 vale para as três zonas fechadas
ZONES = {
    1: dict(road=H("70727C"), image="asfalto_bairro", kind="", curb=dict(Pedra="FAF8F2", Sarjeta="AEB0BA", Racha="8E90A0"),
            corner=("ECE0CA", "C4523A"), service=H("DCCDB4"), worn=True),
    2: dict(road=H("938F8A"), image="asfalto_praia", kind="", curb=dict(Pedra="FAF2DE", Sarjeta="D6C8AC", Racha="B4A688"),
            corner=("F2EEE4", "4A4A52"), service=H("E6DCC6"), worn=False),
    3: dict(road=H("846E60"), image="asfalto_deserto", kind="", curb=dict(Pedra="E6B884", Sarjeta="B8906C", Racha="7E5638"),
            corner=("EAC294", "B4744A"), service=H("D69E68"), worn=True),
    4: dict(road=H("6E6B93"), image="asfalto_neon", kind="Neon", curb=dict(Pedra="A79CD0", Sarjeta="7A74A8", Friso="2A8699"),
            corner=("C6BEDE", "8E6CD4"), service=H("8C82B4"), worn=False),
    5: dict(road=H("80808B"), image="asfalto_nobre", kind="Nobre", curb=dict(Pedra="E4DCD6", Sarjeta="B4ACAC", Filete="FFC440"),
            corner=("EAE4DC", "B8863C"), service=H("D8CCB4"), worn=False),
    6: dict(road=H("6B7082"), image="asfalto_financeiro", kind="", curb=dict(Pedra="757C94", Sarjeta="A0A6BA", Racha="444A5E"),
            corner=("CCC4B8", "6E6A70"), service=H("B4ACA2"), worn=False),
}
ROAD_TILE = 16.0  # studs que a imagem do asfalto cobre
# O fio que corre na sarjeta e entra na boca de lobo: na Praia e no Deserto é areia, no Neon é água acesa (o Bairro fica como vem no modelo)
STREAM = {2: ("F0D6A0", "FCEBC2"), 3: ("ECBE82", "F8DAA8"), 4: ("3E3A66", "9CEBFF"), 5: ("76767F", "F4F1EC"), 6: ("5A6278", "DCE6F4")}
WORN = {3: "736054"}  # o asfalto que aparece nos buracos da faixa de pedestre gasta (o do modelo é o do Bairro)
SERVICE_TILE = 3.0  # o ladrilho miúdo da faixa de serviço
TAR = dict(Remendo=0.79, Rolo=0.89, Piche=0.5, Trinca=0.57)  # o remendo e a trinca: a cor do asfalto da zona vezes isto

# As travessas (uma por zona aberta, no meio da tira de estica.CORTES). x: o meio · ends: |z| do meio da pracinha de cada lado · name: a placa
# (o texto em PT e a chave do Strings) · tree: a árvore da calçada (modelo, escala, tronco na escala 1)
TRAVESSAS = {
    1: dict(x=261.5, ends={1: 150.0, -1: 150.0}, name=("Rua do Fiado", "STREET_FIADO"), tree=("ArvoreRedonda", 1.05, 1.3)),
    2: dict(x=397.0, ends={1: 50.0, -1: 50.0}, name=("Beco da Canga", "STREET_CANGA"), tree=("Coqueiro", 1.1, 1.3)),
    3: dict(x=551.0, ends={1: 140.0, -1: 140.0}, name=("Rua Sem Sombra", "STREET_SEM_SOMBRA"), tree=("Cacto", 1.4, 1.4)),
    4: dict(x=877.0, ends={1: 140.0, -1: 140.0}, name=("Beco do Apagão", "STREET_APAGAO"), tree=None),
    5: dict(x=1046.5, ends={1: 140.0, -1: 78.0}, name=("Rua do Troco", "STREET_TROCO"), tree=("ArvoreRedonda", 1.0, 1.3)),
    6: dict(x=1290.0, ends={1: 140.0, -1: 140.0}, name=("Beco do Boleto", "STREET_BOLETO"), tree=("ArvoreRedonda", 1.0, 1.3)),
}
OPEN = common.MAP["ActiveZones"]  # as zonas abertas: a travessa de uma zona fechada é só o desenho do chão, atrás do muro
# O canto do Banco Cofrão, no fim da zona 6 do lado -Z (frentes do banco): nada fixo no terreno dele (x de lot, |z| de deep) nem, na calçada, na
# boca da praça dele (x de gate)
BANK = dict(zone=6, side=-1, lot=(1345.0, 1470.0), deep=(35.0, 156.0), gate=(1368.0, 1416.0))
# a pracinha do fim de cada braço: o raio e o topo do anel de pedra, do piso e do miolo (cada um mais alto que o de fora: sem cintilar)
SQUARE = dict(ring=(16.8, 0.36), floor=(16.0, 0.42), heart=(8.6, 0.48))
SIGN_X = 13.2  # a placa da travessa, na esquina de antes para quem vem de carro (o trânsito anda pela direita), a partir do meio dela
SIDE_CROSS = 33.6  # |z| do meio da faixa de pedestre da boca da travessa

# O que a pista e o meio-fio da avenida têm de perto (world.road_life e world.curbs), em x do mapa: poucas peças, longe das faixas de pedestre, das
# bocas e umas das outras. drains: a boca de lobo (x, lado), perto de uma esquina · water: o meio do fio de água que corre para ela · bumps: a
# lombada, com o DEVAGAR de cada lado · patches: (remendo ou trinca, x, z, giro)
ROADSIDE = dict(
    manholes=((144.308, -9.0), (420.605, 9.0), (669.784, 9.0), (918.479, -9.0), (1113.274, 9.0),
              (1335.0, 9.0)),
    drains=((237.0, -1), (421.5, 1), (575.5, 1), (901.5, -1), (1071.0, 1)),
    water=((227.0, -1), (431.5, 1), (911.5, -1)),
    bumps=(119.5, 344.5, 619.5, 819.5, 1144.5),
    patches=(("RuaRemendo1", 72.0, -13.0, 12.0), ("RuaRemendo3", 160.0, 16.0, 90.0), ("RuaTrinca3", 226.0, 17.0, 20.0),
             ("RuaRemendo2", 303.0, 14.5, -15.0), ("RuaTrinca1", 448.0, -14.0, 30.0),
             ("RuaRemendo1", 650.0, -13.5, 8.0), ("RuaTrinca2", 743.0, 14.0, 40.0), ("RuaTrinca3", 590.0, -17.0, -20.0),
             ("RuaRemendo2", 988.0, 13.0, 10.0)),
)

# Os modelos novos: o máximo de triângulos de cada um (o que ainda não tem linha no models.json entra na conta de peso por este número)
MODELS = {
    "RuaMeioFio": 220, "RuaMeioFioCurto": 80, "RuaMeioFioQuina": 160, "RuaMeioFioNeon": 220, "RuaMeioFioCurtoNeon": 80, "RuaMeioFioQuinaNeon": 160,
    "RuaMeioFioNobre": 220, "RuaMeioFioCurtoNobre": 80, "RuaMeioFioQuinaNobre": 160, "RuaRampa": 500, "RuaBocaLobo": 500, "RuaBueiro": 500,
    "RuaLombada": 500, "RuaTachao": 80, "RuaRemendo1": 200, "RuaRemendo2": 200, "RuaRemendo3": 200, "RuaTrinca1": 200, "RuaTrinca2": 200,
    "RuaTrinca3": 200, "RuaFaixa": 500, "RuaFaixaGasta": 500, "RuaFaixaRua": 220, "RuaFaixaRuaGasta": 220, "RuaSeta": 80, "RuaDevagar": 400,
    "RuaAgua": 100,
}
PAINT = H("F6F5F0")


def max_triangles():
    """{modelo: máximo de triângulos} das peças da rua."""
    return dict(MODELS)


def tar(n):
    """A cor de cada parte do remendo e da trinca na zona n."""
    return {label: tuple(round(c * k) for c in ZONES[n]["road"]) for label, k in TAR.items()}


def stream(n):
    """As cores do fio da sarjeta na zona n: {Agua, Brilho} (vazio: as do modelo)."""
    return {label: H(c) for label, c in zip(("Agua", "Brilho"), STREAM.get(n, ()))}


def mouths():
    """[(x do meio da travessa, zona)] de cada boca da avenida, na ordem (a da zona fechada também: o meio-fio já para nela)."""
    return sorted((t["x"], n) for n, t in TRAVESSAS.items())


def runs(a, b):
    """Os trechos de [a, b] (x) sem as bocas das travessas: onde vão o meio-fio, a calçada e a linha da borda."""
    out, at = [], a
    for x, _ in mouths():
        if a < x < b:
            out.append((at, x - MOUTH))
            at = x + MOUTH
    return out + [(at, b)]


# ------------------------------------------------------------------ o chão

def plate(parent, name, x0, x1, z0, z1, top, thick, color, mat="Concrete", along="x", image=None, tile=(5.0, 5.0), tint=(255, 255, 255), solid=True, **kw):
    """Uma chapa de chão de x0 a x1 e de z0 a z1 (em qualquer ordem), com a imagem repetindo na face de cima; along: para que lado corre o U da
    imagem ("z" gira a chapa 90 graus: o comprimento dela é o da travessa)."""
    sx, sz = abs(x1 - x0), abs(z1 - z0)
    size = (sx, thick, sz) if along == "x" else (sz, thick, sx)
    p = D(parent, name, (x0 + x1) / 2, top - thick / 2, (z0 + z1) / 2, *size, color, mat, ry=0.0 if along == "x" else 90.0, solid=solid, exact=True,
          shadow=False, **kw)
    if image:
        p.add(Inst("Texture", "Ladrilho", Face=Token(1), StudsPerTileU=float(tile[0]), StudsPerTileV=float(tile[1]), Texture=Content(image),
                   Color3=Color.rgb(*tint)))
    return p


def asphalt(parent, name, n, x0, x1, z0, z1, ids, along="x", **kw):
    """O asfalto da zona n: a cor do meio da imagem e, com ela enviada, a imagem por cima."""
    zone = ZONES[n]
    return plate(parent, name, x0, x1, z0, z1, ROAD, 1.0, zone["road"], "Asphalt", along, ids.get(zone["image"]), (ROAD_TILE, ROAD_TILE), **kw)


def base(parent, name, x0, x1, z0, z1):
    """O chão invisível na altura da pista: por baixo da sarjeta e da esquina, para ninguém prender o pé."""
    p = box(name, (x0 + x1) / 2, BASE_TOP - 0.5, (z0 + z1) / 2, abs(x1 - x0), 1.0, abs(z1 - z0), (120, 122, 130), "Asphalt", transparency=1,
            CanTouch=False, CastShadow=False)
    parent.add(p)
    return p


def paving(n, ids):
    """A faixa de andar da zona n: (a cor da chapa, a imagem, o ladrilho, a tinta da imagem). Com a imagem da zona enviada (ruas.GROUND), ela já vem
    com as cores; sem, o ladrilho de sempre tingido na cor da placa."""
    G = ruas.GROUND.get(n)
    if G:
        color, own = G["walk"]["plain"], ids.get(G["walk"]["image"])
        if own:
            return color, own, G["walk"]["tile"], (255, 255, 255)
        return color, ids.get("ladrilho_calcada"), ruas.PLAIN_TILE, color
    color = (198, 190, 222) if n == 4 else (204, 196, 184)
    return color, ids.get("ladrilho_calcada"), ruas.PLAIN_TILE, color


def sidewalk(parent, n, x0, x1, side, ids):
    """A calçada de um trecho da avenida: a faixa de serviço, de ladrilho miúdo, e a faixa de andar com a cara da zona."""
    thick, service, plain = SIDEWALK - FLOOR, ZONES[n]["service"], ids.get("ladrilho_calcada")
    plate(parent, "Sidewalk", x0, x1, side * WALK0, side * SPLIT, SIDEWALK, thick, service, image=plain, tile=(SERVICE_TILE, SERVICE_TILE), tint=service)
    color, image, tile, tint = paving(n, ids)
    plate(parent, "Sidewalk", x0, x1, side * SPLIT, side * WALK1, SIDEWALK, thick, color, image=image, tile=tile, tint=tint)


# ------------------------------------------------------------------ o meio-fio

LONG, SHORT = 20.0, 5.0  # o comprimento do RuaMeioFio e do RuaMeioFioCurto
STRETCH = 44.0  # um pedaço esticado não passa muito disto (as pedras ficam com uns 10 studs)


def facing(rx, rz):
    """O giro (graus) de quem olha (-Z do modelo) para (rx, rz)."""
    return math.degrees(math.atan2(-rx, -rz)) + 0.0


def curb_blocks(m, a, b, road, color, solid=False):
    """A versão em blocos de um trecho reto do meio-fio, do ponto a ao b (a linha do meio da pedra), com a pista do lado `road` (um vetor de tamanho
    1): a pedra, a quina redonda dela do lado da pista e o fundo da sarjeta."""
    (x0, z0), (x1, z1) = a, b
    cx, cz, length = (x0 + x1) / 2, (z0 + z1) / 2, math.hypot(x1 - x0, z1 - z0)
    axis = "x" if abs(x1 - x0) > abs(z1 - z0) else "z"
    ry = 0.0 if axis == "x" else 90.0
    kw = dict(exact=True, shadow=False)
    D(m, "Curb", cx, CURB_TOP - 0.25, cz, length, 0.5, CURB_W, color, "Concrete", ry=ry, solid=solid, **kw)
    off = CURB_W / 2 - 0.17
    C(m, "CurbRound", cx + road[0] * off, CURB_TOP - 0.17, cz + road[1] * off, length, 0.5, color, "Concrete", axis=axis, **kw)
    off = CURB_W / 2 + 0.525
    D(m, "Gutter", cx + road[0] * off, -0.04, cz + road[1] * off, length, 0.2, 1.05, tuple(round(c * 0.7) for c in color), "Concrete", ry=ry, **kw)


def curb_run(parent, n, a, b, road, specials=()):
    """O meio-fio reto de a a b (pontos (x, z) da linha do meio da pedra), com a pista do lado `road`: os pedaços do modelo esticados no comprimento
    e, entre eles, as peças `specials` [(distância de a até o meio dela, comprimento, função(x, z, giro))] (a rampa, a boca de lobo). A versão em
    blocos do trecho inteiro mora no primeiro pedaço: com o modelo no lugar, sai junto com ele."""
    (x0, z0), (x1, z1) = a, b
    length = math.hypot(x1 - x0, z1 - z0)
    ux, uz, ry = (x1 - x0) / length, (z1 - z0) / length, facing(*road)
    zone, first, begin = ZONES[n], True, 0.0
    colors = {label: H(c) for label, c in zone["curb"].items()}
    for t, size, make in [*sorted(specials, key=lambda s: s[0]), (length + 1.0, 2.0, None)]:  # (o último, de mentira, fecha o trecho)
        gap = t - size / 2 - begin
        count = max(1, round(gap / STRETCH)) if gap > 0.2 else 0
        name, unit = ("RuaMeioFio", LONG) if count and gap / count >= 9 else ("RuaMeioFioCurto", SHORT)
        for k in range(count):
            m = Inst("Model", "CurbStone")
            if first:
                curb_blocks(m, a, b, road, colors["Pedra"])
                first = False
            d = begin + gap / count * (k + 0.5)
            anchor(m, name + zone["kind"], x0 + ux * d, 0.0, z0 + uz * d, ry=ry, scale=(round(gap / count / unit, 4), 1.0, 1.0),
                   colors={label: c for label, c in colors.items() if not (unit == SHORT and label == "Racha")})
            parent.add(m)
        if make:
            make(x0 + ux * t, z0 + uz * t, ry)
        begin = t + size / 2


def curb_wall(parent, x0, x1, z0, z1):
    """A colisão do meio-fio de um trecho: uma Hitbox só, comprida, da sarjeta à calçada."""
    hitbox(parent, (x0 + x1) / 2, CURB_TOP / 2 - 0.05, (z0 + z1) / 2, abs(x1 - x0), CURB_TOP + 0.1, abs(z1 - z0))


# ------------------------------------------------------------------ as peças do meio-fio e do asfalto

def _bits(m, x, z, ry):
    """(tira, disco): uma tira e um disco finos da versão em blocos, no frame da peça em (x, z) girada ry."""
    L, kw = frame(x, z, ry), dict(exact=True, shadow=False)

    def strip(name, u, w, y, su, h, sw, color, mat="SmoothPlastic", turn=0.0):
        px, pz = L(u, w)
        return D(m, name, px, y, pz, su, h, sw, color, mat, ry=ry + turn, **kw)

    def disc(name, u, w, y, h, d, color, mat="SmoothPlastic"):
        px, pz = L(u, w)
        return C(m, name, px, y, pz, h, d, color, mat, **kw)

    return strip, disc


def ramp(parent, n, x, z, ry):
    """A rampa de cadeira de rodas (RuaRampa, 6 studs), com o piso tátil amarelo, no lugar de um pedaço do meio-fio."""
    m = Inst("Model", "CurbRamp")
    strip, _ = _bits(m, x, z, ry)
    strip("RampBlue", 0, 0.95, SIDEWALK + 0.03, 5.0, 0.06, 1.0, H("2C70CE"))
    strip("RampTactile", 0, 1.72, SIDEWALK + 0.03, 6.0, 0.06, 0.5, H("FFCB2E"))
    anchor(m, "RuaRampa", x, 0.0, z, ry=ry, colors={k: H(c) for k, c in ZONES[n]["curb"].items() if k in ("Pedra", "Sarjeta")})
    parent.add(m)


def drain(parent, n, x, z, ry):
    """A boca de lobo (RuaBocaLobo, 5 studs), com o bicho mascarado espiando lá de dentro, no lugar de um pedaço do meio-fio."""
    m = Inst("Model", "StormDrain")
    strip, _ = _bits(m, x, z, ry)
    strip("DrainMouth", 0, -0.3, 0.24, 3.4, 0.3, 0.5, H("16141E"))
    strip("DrainGrate", 0, -0.92, 0.09, 3.2, 0.06, 0.8, H("30384E"), "Metal")
    anchor(m, "RuaBocaLobo", x, 0.0, z, ry=ry, colors={**{k: H(c) for k, c in ZONES[n]["curb"].items() if k in ("Pedra", "Sarjeta")}, **stream(n)})
    parent.add(m)


def corner(parent, n, k, side):
    """A esquina da travessa da zona n do lado k (-1: a de x menor) e do lado `side` da avenida: o canto redondo da calçada, que colide, e a âncora
    da quina (o asfalto em volta, a sarjeta, a pedra em curva e o sol de pedra no canto)."""
    zone = ZONES[n]
    x, cx, cz = TRAVESSAS[n]["x"], TRAVESSAS[n]["x"] + k * MOUTH, side * CORNER
    walk, stone = H(zone["corner"][0]), H(zone["curb"]["Pedra"])
    kw = dict(exact=True, shadow=False)
    C(parent, "CornerWalk", cx, (0.25 + FLOOR) / 2, cz, 0.25 - FLOOR, 2 * CORNER_WALK, walk, "Concrete", solid=True, **kw)
    m = Inst("Model", "CurbCorner")
    D(m, "CornerRoad", x + k * (HALF + MOUTH) / 2, ROAD - 0.105, side * (ASPHALT + CORNER) / 2, MOUTH - HALF, 0.2, CORNER - ASPHALT, zone["road"], "Asphalt", **kw)
    C(m, "CornerStone", cx, 0.1, cz, 0.2, 2 * CORNER_STONE, stone, "Concrete", **kw)
    colors = {label: H(c) for label, c in zone["curb"].items() if label != "Racha"}
    turn = {(-1, 1): 0.0, (1, 1): 90.0, (1, -1): 180.0, (-1, -1): -90.0}[k, side]
    anchor(m, f"RuaMeioFioQuina{zone['kind']}", cx, 0.0, cz, ry=turn, colors={**colors, "Asfalto": zone["road"], "Calcada": walk, "Raio": H(zone["corner"][1])})
    parent.add(m)


def crosswalk(parent, n, x, z, ry, side_street=False):
    """A faixa de pedestre: a da avenida (RuaFaixa, de sarjeta a sarjeta) ou a da boca da travessa (RuaFaixaRua); a gasta nas zonas mais batidas."""
    m = Inst("Model", "Crosswalk")
    strip, _ = _bits(m, x, z, ry)
    count, wide, half, deep = (3, 2.8, 6.2, 7.0) if side_street else (8, 3.4, 22.4, 9.0)
    step = (2 * half - wide) / (count - 1)
    for i in range(count):
        strip("Zebra", 0, -half + wide / 2 + step * i, ROAD + 0.025, deep, 0.05, wide, (245, 245, 240))
    anchor(m, ("RuaFaixaRua" if side_street else "RuaFaixa") + ("Gasta" if ZONES[n]["worn"] else ""), x, ROAD, z, ry=ry,
           colors={"Gasto": H(WORN[n])} if n in WORN else None)
    parent.add(m)


def bump(parent, x):
    """A lombada (RuaLombada), de sarjeta a sarjeta: amarela com as listras pretas. Só se vê: quem corre passa reto."""
    m = Inst("Model", "SpeedBump")
    kw = dict(exact=True, shadow=False)
    r = 3.0
    C(m, "Bump", x, ROAD + 0.4 - r, 0, 2 * ASPHALT, 2 * r, H("FFCB2E"), axis="z", **kw)
    for i in range(5):
        C(m, "BumpStripe", x, ROAD + 0.43 - r, -18.4 + 9.2 * i, 4.6, 2 * r, H("26262E"), axis="z", **kw)
    anchor(m, "RuaLombada", x, ROAD, 0.0)
    parent.add(m)


def slow(parent, x, z, ry):
    """DEVAGAR pintado na pista (RuaDevagar; SLOW para quem joga em inglês): lê-se andando para a frente (-Z) da peça."""
    m = Inst("Model", "SlowPaint")
    # na face de cima, o Roblox põe o X da tela no Z da peça e o Y dela no -X (medido: rua_check.py); por isso a chapa vai girada 90 graus
    p = D(m, "SlowText", x, ROAD + 0.02, z, 5.0, 0.04, 9.8, PAINT, ry=ry + 90.0, exact=True, shadow=False, transparency=1)
    label = Inst("TextLabel", "Text", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Text="DEVAGAR", TextScaled=True, Font=Token(decor.FONT_BLACK),
                 TextColor3=Color.rgb(*PAINT), attributes={"TextKey": "STREET_SLOW"})
    p.add(Inst("SurfaceGui", "Gui", Face=Token(1), SizingMode=Token(decor.SIZING_PPS), PixelsPerStud=24.0, LightInfluence=1.0, AutoLocalize=False,
               attributes={"BlockOnly": True}, children=[label]))
    anchor(m, "RuaDevagar", x, ROAD, z, ry=ry, alphas={"NomeEn": 1.0})
    parent.add(m)


def arrow(parent, x, z, ry):
    """A seta da pista (RuaSeta), que aponta para a frente (-Z) da peça."""
    m = Inst("Model", "RoadArrow")
    strip, _ = _bits(m, x, z, ry)
    strip("RoadArrowShaft", 0, 0.9, ROAD + 0.025, 0.8, 0.05, 6.2, PAINT)
    strip("RoadArrowHead", 0, -2.1, ROAD + 0.03, 1.8, 0.05, 1.8, PAINT, turn=45.0)
    anchor(m, "RuaSeta", x, ROAD, z, ry=ry)
    parent.add(m)


PATCH = {"RuaRemendo1": (5.85, 3.8), "RuaRemendo2": (3.7, 3.0), "RuaRemendo3": (2.1, 10.9), "RuaTrinca1": (7.3, 0.22), "RuaTrinca2": (4.5, 0.22),
         "RuaTrinca3": (5.3, 0.22)}  # o tamanho da versão em blocos (no X e no Z da peça)


def patch(parent, n, name, x, z, ry):
    """Um remendo ou uma trinca do asfalto, na cor da zona. A RuaTrinca3 virou canteiro: as florzinhas dela aparecem na versão em blocos também."""
    m = Inst("Model", "RoadPatch")
    strip, disc = _bits(m, x, z, ry)
    colors = tar(n)
    crack = "Trinca" in name
    strip("RoadPatchTar", 0, 0, ROAD + 0.015, PATCH[name][0], 0.03, PATCH[name][1], colors["Trinca" if crack else "Remendo"], "Concrete")
    if name == "RuaTrinca3":
        disc("RoadPatchGrass", 0.4, 0, ROAD + 0.2, 0.4, 0.9, H("56B84E"), "Grass")
    paint = ("Trinca",) if crack else ("Remendo", "Piche") if name == "RuaRemendo2" else ("Remendo", "Rolo", "Piche")  # o 2 é o que não tem rolo
    anchor(m, name, x, ROAD, z, ry=ry, colors={k: colors[k] for k in paint})
    parent.add(m)


def stud(parent, x, z):
    """O tachão amarelo (RuaTachao)."""
    m = Inst("Model", "RoadStud")
    strip, _ = _bits(m, x, z, 0.0)
    strip("Stud", 0, 0, ROAD + 0.08, 0.46, 0.16, 0.5, H("FFCB2E"))
    anchor(m, "RuaTachao", x, ROAD, z)
    parent.add(m)


def water(parent, n, x, z, ry):
    """O fio de água da sarjeta com o barquinho de papel (RuaAgua), correndo para a boca de lobo: na Praia e no Deserto, um fio de areia."""
    m = Inst("Model", "GutterWater")
    strip, _ = _bits(m, x, z, ry)
    colors = stream(n)
    strip("Water", 0, -0.92, 0.08, 13.0, 0.04, 0.5, colors.get("Agua", H("71828F")), "Sand" if n in (2, 3) else "Glass")
    anchor(m, "RuaAgua", x, 0.0, z, ry=ry, colors=colors)
    parent.add(m)


def manhole(parent, n, x, z):
    """O bueiro redondo (RuaBueiro): o aro (Manhole) e a tampa (ManholeHole) em blocos. Devolve o aro (a Cidade Neon põe nele o vapor)."""
    m = Inst("Model", "RoadManhole")
    _, disc = _bits(m, x, z, 0.0)
    rim = disc("Manhole", 0, 0, ROAD + 0.02, 0.04, decor.MANHOLE_D, H("30384E"))
    disc("ManholeHole", 0, 0, ROAD + 0.05, 0.04, decor.MANHOLE_D - 0.6, H("4E5870"))
    anchor(m, "RuaBueiro", x, ROAD, z, ry=(x * 7) % 360)
    parent.add(m)
    return rim


# ------------------------------------------------------------------ as travessas

def _verge(m, n, x, side, z0, z1, ids):
    """Os dois lados da travessa, de z0 a z1 (|z|): a calçada (com a cara da zona), a Hitbox do meio-fio e as pedras."""
    color, image, tile, tint = paving(n, ids)
    for k in (-1, 1):
        plate(m, "Sidewalk", x + k * SIDE0, x + k * MOUTH, side * z0, side * (z1 + 6.2), SIDEWALK, SIDEWALK - FLOOR, color, along="z", image=image,
              tile=(tile[0], MOUTH - SIDE0) if image and tile[1] != tile[0] else tile, tint=tint)
        curb_wall(m, x + k * (SIDE0 - 0.05), x + k * (SIDE_CURB - 0.4), side * z0, side * z1)
        curb_run(m, n, (x + k * SIDE_CURB, side * z0), (x + k * SIDE_CURB, side * z1), (-k, 0.0))


def _square(m, n, x, z, scale=1.0):
    """A pracinha do fim do braço: o anel de pedra, o piso e o miolo, um degrauzinho cada."""
    zone, kw = ZONES[n], dict(exact=True, shadow=False, solid=True)
    walk, stone, ray = H(zone["corner"][0]), H(zone["curb"]["Pedra"]), H(zone["corner"][1])
    for name, (r, top), color in (("SquareRing", SQUARE["ring"], stone), ("SquareFloor", SQUARE["floor"], walk), ("SquareHeart", SQUARE["heart"], ray)):
        C(m, name, x, (top + FLOOR) / 2, z, top - FLOOR, 2 * r * scale, color, "Concrete", **kw)
    return SQUARE["heart"][1]


def _tree(m, model, s, trunk, x, z, y0):
    decor._tree_model(m, model, "StreetTree", x, z, y0, s, (x * 37 + z * 11) % 360, trunk, True)
    ruas.tree_blocks(m.children[-1], model, x, z, y0, s)


def _heart(m, n, x, z, side, y0):
    """O que mora no meio da pracinha de cada zona: uma coisa grande e um lugar para sentar."""
    import props
    seats = ((-9.6, 0.0, -90.0), (9.6, 0.0, 90.0))  # os bancos olham o meio da praça (o encosto fica para fora)
    if n == 1:
        _tree(m, "ArvoreRedonda", 1.7, 1.3, x, z, y0)
    elif n == 2:
        _tree(m, "Coqueiro", 1.35, 1.3, x, z, y0)
        props.umbrella(m, x - 6.4, z + side * 1.5, (255, 111, 181) if side > 0 else (46, 190, 200), y0=SQUARE["floor"][1])
        props.beach_chair(m, x - 6.4, z + side * 3.0, 0.0 if side < 0 else 180.0, (255, 214, 72), y0=SQUARE["floor"][1])
        seats = ((7.4, 0.0, 90.0),)
    elif n == 3:
        _tree(m, "Cacto", 2.1, 1.4, x, z, y0)
    elif n == 4:
        # o Beco do Apagão: o único poste do bairro que não acende, com um anel de neon no chão em volta
        decor.street_lamp(m, x, z, side, y0=y0, lit=False, glow=(70, 72, 90), pole=(64, 66, 78))
        for d, color in ((9.4, (255, 72, 176)), (8.6, H(ZONES[4]["corner"][0]))):
            C(m, "NeonRing", x, y0 + (0.03 if d > 9 else 0.06), z, 0.06, d, color, "Neon" if d > 9 else "Concrete", exact=True, shadow=False)
    elif n == 6:
        import financeiro
        financeiro.money_tree(m, x, z, y0)
    else:
        props.nobre_fountain(m, x, z, (255, 200, 61), y0=y0)
    paint = dict(zip(("wood", "metal"), ruas.BENCH[n])) if n in ruas.BENCH else {}
    if n != 5 or side > 0:
        for u, w, ry in seats:
            props.street_bench(m, x + u, z + w, ry, y0=SQUARE["floor"][1], **paint)


def _closed(m, n, side, ids):
    """Um braço da travessa de uma zona fechada, visto de cima do muro: a rua, as calçadas, as esquinas e a pracinha, sem âncora nem colisão."""
    T, zone, kw = TRAVESSAS[n], ZONES[n], dict(exact=True, shadow=False)
    x, end, stone = T["x"], T["ends"][side], H(ZONES[n]["curb"]["Pedra"])
    asphalt(m, "SideStreet", n, x - HALF, x + HALF, side * ASPHALT, side * end, ids, along="z", solid=False)
    color, image, tile, tint = paving(n, ids)
    for k in (-1, 1):
        plate(m, "Sidewalk", x + k * SIDE0, x + k * MOUTH, side * CORNER, side * (end - 9.0), SIDEWALK, SIDEWALK - FLOOR, color, along="z", image=image,
              tile=tile, tint=tint, solid=False)
        D(m, "Curb", x + k * SIDE_CURB, CURB_TOP - 0.25, side * (CORNER + end - 14.0) / 2, CURB_W, 0.5, end - 14.0 - CORNER, stone, "Concrete", **kw)
        C(m, "CornerWalk", x + k * MOUTH, (0.25 + FLOOR) / 2, side * CORNER, 0.25 - FLOOR, 2 * CORNER_WALK, H(zone["corner"][0]), "Concrete", **kw)
        C(m, "CornerStone", x + k * MOUTH, 0.1, side * CORNER, 0.2, 2 * CORNER_STONE, stone, "Concrete", **kw)
        D(m, "CornerRoad", x + k * (HALF + MOUTH) / 2, ROAD - 0.105, side * (ASPHALT + CORNER) / 2, MOUTH - HALF, 0.2, CORNER - ASPHALT, zone["road"], "Asphalt", **kw)
    for name, (r, top), color in (("SquareRing", SQUARE["ring"], stone), ("SquareFloor", SQUARE["floor"], H(zone["corner"][0]))):
        C(m, name, x, (top + FLOOR) / 2, side * end, top - FLOOR, 2 * r, color, "Concrete", **kw)


def travessa(m, n, side, ids):
    """Um braço da travessa da zona n, para o lado `side`: a rua, as calçadas, as duas esquinas, a faixa de pedestre da boca, a placa com o nome, as
    árvores e a pracinha do fim."""
    import props
    if n > OPEN:
        return _closed(m, n, side, ids)
    T = TRAVESSAS[n]
    x, end = T["x"], T["ends"][side]
    small = 0.75 if n == 2 else 1.0  # a pracinha da Praia é menor: a areia, a torre da tirolesa e o mar vêm logo depois
    ring = SQUARE["ring"][0] * small
    reach = end - math.sqrt(ring * ring - HALF * HALF) + 0.8  # o asfalto entra um pouco embaixo do anel
    stop = end - math.sqrt(ring * ring - SIDE_CURB * SIDE_CURB) + 0.1  # e o meio-fio encosta nele
    asphalt(m, "SideStreet", n, x - HALF, x + HALF, side * ASPHALT, side * reach, ids, along="z")
    base(m, "SideFloor", x - MOUTH, x + MOUTH, side * BASE, side * reach)
    _verge(m, n, x, side, CORNER, stop, ids)
    for k in (-1, 1):
        corner(m, n, k, side)
    crosswalk(m, n, x, side * SIDE_CROSS, 90.0, side_street=True)
    # a placa fica na esquina de antes para quem vem de carro (do lado +Z o trânsito vai para +X)
    props.street_sign(m, x - side * SIGN_X, side * (CORNER - 3.4), T["name"], ry=90.0)
    y0 = _square(m, n, x, side * end, small)
    _heart(m, n, x, side * end, side, y0)
    if T["tree"]:
        model, s, trunk = T["tree"]
        room = stop - CORNER
        for i in range(min(2, int(room // 34))):
            k = 1 if (i + (side > 0)) % 2 else -1
            _tree(m, model, s, trunk, x + k * 12.7, side * (CORNER + room * (i + 1) / (min(2, int(room // 34)) + 1)), SIDEWALK)


def build(ids):
    """[Model Travessa<n>]: as travessas."""
    out = []
    for n in sorted(TRAVESSAS):
        state = common.RNG.getstate()
        m = Inst("Model", f"Travessa{n}", attributes={"Zone": n})
        for side in (1, -1):
            travessa(m, n, side, ids)
        if n == 6:  # a zona 6 abriu depois das outras: o que os ajudantes sorteiam nela não embaralha o resto da avenida
            common.RNG.setstate(state)
        out.append(m)
    return out
