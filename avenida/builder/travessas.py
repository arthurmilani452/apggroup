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
esquinas redondas com o meio da curva em (x +- MOUTH, +-CORNER). Cada zona acaba a travessa dela de um jeito (ENDS), e os dois braços não têm o
mesmo comprimento: serve de fuga e de passeio, e ninguém bate num muro.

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
            corner=(H("ECE0CA"), H("C4523A")), service=H("DCCDB4"), worn=True),
    2: dict(road=H("938F8A"), image="asfalto_praia", kind="", curb=dict(Pedra="FAF2DE", Sarjeta="D6C8AC", Racha="B4A688"),
            corner=(H("F2EEE4"), H("4A4A52")), service=H("E6DCC6"), worn=False),
    3: dict(road=H("846E60"), image="asfalto_deserto", kind="", curb=dict(Pedra="E6B884", Sarjeta="B8906C", Racha="7E5638"),
            corner=(H("EAC294"), H("B4744A")), service=H("D69E68"), worn=True),
    4: dict(road=H("6E6B93"), image="asfalto_neon", kind="Neon", curb=dict(Pedra="A79CD0", Sarjeta="7A74A8", Friso="2A8699"),
            corner=(H("C6BEDE"), H("8E6CD4")), service=H("8C82B4"), worn=False),
    5: dict(road=H("80808B"), image="asfalto_nobre", kind="Nobre", curb=dict(Pedra="E4DCD6", Sarjeta="B4ACAC", Filete="FFC440"),
            corner=(H("EAE4DC"), H("B8863C")), service=H("D8CCB4"), worn=False),
    6: dict(road=H("6B7082"), image="asfalto_financeiro", kind="", curb=dict(Pedra="757C94", Sarjeta="A0A6BA", Racha="444A5E"),
            corner=(H("CCC4B8"), H("6E6A70")), service=H("B4ACA2"), worn=False),
}
ROAD_TILE = 16.0  # studs que a imagem do asfalto cobre
# O fio que corre na sarjeta e entra na boca de lobo: na Praia e no Deserto é areia, no Neon é água acesa (o Bairro fica como vem no modelo)
STREAM = {2: dict(Agua="F0D6A0", Brilho="FCEBC2"), 3: dict(Agua="ECBE82", Brilho="F8DAA8"), 4: dict(Agua="3E3A66", Brilho="9CEBFF"),
          5: dict(Agua="76767F", Brilho="F4F1EC"), 6: dict(Agua="5A6278", Brilho="DCE6F4")}
WORN = {3: "736054"}  # o asfalto que aparece nos buracos da faixa de pedestre gasta (o do modelo é o do Bairro)
SERVICE_TILE = 3.0  # o ladrilho miúdo da faixa de serviço
TAR = dict(Remendo=0.79, Rolo=0.89, Piche=0.5, Trinca=0.57)  # o remendo e a trinca: a cor do asfalto da zona vezes isto

# As travessas (uma por zona aberta, no meio da tira de estica.CORTES). x: o meio · ends: |z| do meio do que acaba cada braço (ENDS; na Praia e no
# Deserto, a ponta do deck, a beira da areia e onde a estrada some) · name: a placa (o texto em PT e a chave do Strings) · tree: a árvore da calçada
# (modelo, escala, tronco na escala 1), uma por braço comprido
TRAVESSAS = {
    1: dict(x=261.5, ends={1: 150.0, -1: 118.0}, name=("Rua do Fiado", "STREET_FIADO"), tree=("ArvoreAlta", 0.9, 1.2)),
    2: dict(x=397.0, ends={1: 48.0, -1: 108.0}, name=("Beco da Canga", "STREET_CANGA"), tree=None),
    3: dict(x=551.0, ends={1: 104.0, -1: 132.0}, name=("Rua Sem Sombra", "STREET_SEM_SOMBRA"), tree=("Cacto", 1.4, 1.4)),
    4: dict(x=877.0, ends={1: 140.0, -1: 112.0}, name=("Beco do Apagão", "STREET_APAGAO"), tree=None),
    5: dict(x=1046.5, ends={1: 140.0, -1: 81.5}, name=("Rua do Troco", "STREET_TROCO"), tree=("ArvoreFlorida", 0.95, 1.3)),
    6: dict(x=1290.0, ends={1: 140.0, -1: 118.0}, name=("Beco do Boleto", "STREET_BOLETO"), tree=("ArvoreAlta", 0.9, 1.2)),
}
OPEN = common.MAP["ActiveZones"]  # as zonas abertas: a travessa de uma zona fechada é só o desenho do chão, atrás do muro
# O canto do Banco Cofrão, no fim da zona 6 do lado -Z (frentes do banco): nada fixo no terreno dele (x de lot, |z| de deep) nem, na calçada, na
# boca da praça dele (x de gate)
BANK = dict(zone=6, side=-1, lot=(1345.0, 1470.0), deep=(35.0, 156.0), gate=(1368.0, 1416.0))
# a pracinha redonda do fim (Neon e Financeiro): o raio e o topo do anel de pedra, do piso e do miolo (cada um mais alto que o de fora: sem
# cintilar). O que mora numa pracinha pousa em SEAT: os modelos que pousam no chão não têm o fundo (art/blender/hidden.py), então entram um fio no piso
SQUARE = dict(ring=(16.8, 0.35), floor=(16.0, 0.40), heart=(8.6, 0.45))
SEAT = 0.35
# a rotatória do Bairro: a volta de calçada, a beira de pedra e o asfalto, um fio abaixo da pista da travessa (ROAD), que entra por cima deles; no
# meio, a ilha redonda, feita de quatro quinas do meio-fio
ROUND = dict(ring=(19.0, 0.0), edge=(15.6, 0.04), road=(15.0, 0.08))
DECK = dict(start=45.0, top=0.35, wide=10.4, tip=(17.0, 11.0))  # o deck da Praia: onde ele começa, o topo, a largura e a ponta (largura, comprimento)
SAND, WOOD, OLD_WOOD = H("F0DCA0"), H("BA8A56"), H("A87C54")  # a areia do terreno da Praia, a madeira do deck e a da cerca quebrada
DIRT = (H("B4743E"), H("C6803F"), H("D68A42"))  # a estrada de terra, do asfalto para a areia do Deserto (cada vez mais a cor dela)
SIGN_X = 13.2  # a placa da travessa, na esquina de antes para quem vem de carro (o trânsito anda pela direita), a partir do meio dela
SIDE_CROSS = 33.6  # |z| do meio da faixa de pedestre da boca da travessa

# O que a pista e o meio-fio da avenida têm de perto (world.road_life e world.curbs), em x do mapa: poucas peças, longe das faixas de pedestre, das
# bocas e umas das outras. drains: a boca de lobo (x, lado), perto de uma esquina · water: o meio do fio de água que corre para ela · bumps: a
# lombada, com o DEVAGAR de cada lado · patches: (remendo ou trinca, x, z, giro)
ROADSIDE = dict(
    manholes=((144.308, -9.0), (420.605, 9.0), (669.784, 9.0), (918.479, -9.0), (1113.274, 9.0),
              (1335.0, 9.0)),
    drains=((237.0, -1), (421.5, 1), (575.5, 1), (901.5, -1), (1071.0, 1), (1311.0, -1)),
    water=((227.0, -1), (431.5, 1), (911.5, -1)),
    bumps=(119.5, 344.5, 619.5, 819.5, 1144.5, 1444.5),
    patches=(("RuaRemendo1", 72.0, -13.0, 12.0), ("RuaRemendo3", 160.0, 16.0, 90.0), ("RuaTrinca3", 226.0, 17.0, 20.0),
             ("RuaRemendo2", 303.0, 14.5, -15.0), ("RuaTrinca1", 448.0, -14.0, 30.0),
             ("RuaRemendo1", 650.0, -13.5, 8.0), ("RuaTrinca2", 743.0, 14.0, 40.0), ("RuaTrinca3", 590.0, -17.0, -20.0),
             ("RuaRemendo2", 988.0, 13.0, 10.0), ("RuaRemendo1", 1322.0, -17.0, 12.0)),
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
    return {label: H(c) for label, c in STREAM.get(n, {}).items()}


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
STRETCH, LEAST = 52.0, 16.0  # um pedaço esticado vai até 2,6 vezes o modelo; abaixo de LEAST entra o Curto (a pedra fica do tamanho da vizinha)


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
        count = max(1, math.ceil(gap / STRETCH - 0.02)) if gap > 0.2 else 0
        name, unit = ("RuaMeioFio", LONG) if count and gap / count >= LEAST else ("RuaMeioFioCurto", SHORT)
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


def bend(m, n, x, z, turn):
    """A âncora da quina do meio-fio em `m`: a pedra em curva em volta de (x, z), com a sarjeta e o asfalto do lado de fora."""
    zone = ZONES[n]
    colors = {label: H(c) for label, c in zone["curb"].items() if label != "Racha"}
    anchor(m, f"RuaMeioFioQuina{zone['kind']}", x, 0.0, z, ry=turn,
           colors={**colors, "Asfalto": zone["road"], "Calcada": zone["corner"][0], "Raio": zone["corner"][1]})


def corner(parent, n, k, side):
    """A esquina da travessa da zona n do lado k (-1: a de x menor) e do lado `side` da avenida: o canto redondo da calçada, que colide, e a âncora
    da quina (o asfalto em volta, a sarjeta, a pedra em curva e o sol de pedra no canto)."""
    zone = ZONES[n]
    x, cx, cz = TRAVESSAS[n]["x"], TRAVESSAS[n]["x"] + k * MOUTH, side * CORNER
    walk, stone = zone["corner"][0], H(zone["curb"]["Pedra"])
    kw = dict(exact=True, shadow=False)
    C(parent, "CornerWalk", cx, (0.25 + FLOOR) / 2, cz, 0.25 - FLOOR, 2 * CORNER_WALK, walk, "Concrete", solid=True, **kw)
    m = Inst("Model", "CurbCorner")
    D(m, "CornerRoad", x + k * (HALF + MOUTH) / 2, ROAD - 0.105, side * (ASPHALT + CORNER) / 2, MOUTH - HALF, 0.2, CORNER - ASPHALT, zone["road"], "Asphalt", **kw)
    C(m, "CornerStone", cx, 0.1, cz, 0.2, 2 * CORNER_STONE, stone, "Concrete", **kw)
    bend(m, n, cx, cz, {(-1, 1): 0.0, (1, 1): 90.0, (1, -1): 180.0, (-1, -1): -90.0}[k, side])
    parent.add(m)


def crosswalk(parent, n, x, z, ry, side_street=False):
    """A faixa de pedestre: a da avenida (RuaFaixa, de sarjeta a sarjeta) ou a da boca da travessa (RuaFaixaRua); a gasta nas zonas mais batidas."""
    m = Inst("Model", "Crosswalk")
    strip, _ = _bits(m, x, z, ry)
    count, wide, half, deep = (4, 2.2, 6.2, 7.0) if side_street else (11, 2.8, 22.4, 9.0)  # as listras do modelo (art/blender/RuaNova.py)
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
    """DEVAGAR pintado na pista (SLOW para quem joga em inglês), numa peça só, com o texto na face de cima: lê-se andando para a frente (-Z) dela."""
    # na face de cima, o Roblox põe o X da tela no Z da peça e o Y dela no -X (medido: rua_check.py); por isso a chapa vai girada 90 graus
    p = D(parent, "SlowText", x, ROAD + 0.02, z, 5.0, 0.04, 9.8, PAINT, ry=ry + 90.0, exact=True, shadow=False, transparency=1)
    label = Inst("TextLabel", "Text", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Text="DEVAGAR", TextScaled=True, Font=Token(decor.FONT_BLACK),
                 TextColor3=Color.rgb(*PAINT), attributes={"TextKey": "STREET_SLOW"})
    p.add(Inst("SurfaceGui", "Gui", Face=Token(1), SizingMode=Token(decor.SIZING_PPS), PixelsPerStud=24.0, LightInfluence=1.0, AutoLocalize=False,
               children=[label]))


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

def _verge(m, n, x, side, z0, kerb, walk, ids):
    """Os dois lados da travessa, de |z| = z0 em diante: a Hitbox do meio-fio e as pedras até kerb, e a calçada (com a cara da zona) até walk. kerb
    e walk: um número ou {-1: ..., 1: ...} (cada lado acaba num lugar)."""
    color, image, tile, tint = paving(n, ids)
    for k in (-1, 1):
        stone, paved = (v[k] if isinstance(v, dict) else v for v in (kerb, walk))
        plate(m, "Sidewalk", x + k * SIDE0, x + k * MOUTH, side * z0, side * paved, SIDEWALK, SIDEWALK - FLOOR, color, along="z", image=image,
              tile=(tile[0], MOUTH - SIDE0) if image and tile[1] != tile[0] else tile, tint=tint)
        curb_wall(m, x + k * (SIDE0 - 0.05), x + k * (SIDE_CURB - 0.4), side * z0, side * stone)
        curb_run(m, n, (x + k * SIDE_CURB, side * z0), (x + k * SIDE_CURB, side * stone), (-k, 0.0))


def _road(m, n, x, side, road, kerb, walk, ids):
    """A rua de um braço: o asfalto (e o chão invisível por baixo da sarjeta) até |z| = road, o meio-fio até kerb e a calçada até walk."""
    asphalt(m, "SideStreet", n, x - HALF, x + HALF, side * ASPHALT, side * road, ids, along="z")
    base(m, "SideFloor", x - MOUTH, x + MOUTH, side * BASE, side * road)
    _verge(m, n, x, side, CORNER, kerb, walk, ids)


def _disc(m, name, x, z, r, top, color, mat="Concrete", solid=True):
    """Um piso redondo rente ao chão."""
    C(m, name, x, (top + FLOOR) / 2, z, top - FLOOR, 2 * r, color, mat, exact=True, shadow=False, solid=solid)


def _tree(m, model, s, trunk, x, z, y0):
    decor._tree_model(m, model, "StreetTree", x, z, y0, s, (x * 37 + z * 11) % 360, trunk, True)
    ruas.tree_blocks(m.children[-1], model, x, z, y0, s)


def _bench(m, n, x, z, ry, y0=SEAT):
    import props
    paint = dict(zip(("wood", "metal"), ruas.BENCH[n])) if n in ruas.BENCH else {}
    props.street_bench(m, x, z, ry, y0=y0, **paint)


# ------------------------------------------------------------------ o fim de cada travessa
# Cada função faz um braço inteiro (a rua e o que acaba nela), com o meio do fim em |z| = end, no lado `side`

def _roundabout(m, n, x, side, end, ids):
    """Bairro: a rotatória com a árvore no meio da ilha. A rua entra nela, dá a volta e sai; a calçada continua em volta, rente ao chão."""
    zone, z = ZONES[n], side * end
    (r0, y0), (r1, y1), (r2, y2) = ROUND["ring"], ROUND["edge"], ROUND["road"]
    stop = end - math.sqrt(r1 * r1 - SIDE_CURB * SIDE_CURB)
    _road(m, n, x, side, end - math.sqrt(r2 * r2 - HALF * HALF) + 0.4, stop, stop + 0.6, ids)
    _disc(m, "SquareRing", x, z, r0, y0, zone["corner"][0])
    _disc(m, "SquareEdge", x, z, r1, y1, H(zone["curb"]["Pedra"]))
    _disc(m, "SquareFloor", x, z, r2, y2, zone["road"], "Asphalt")
    C(m, "SquareHeart", x, (0.25 + FLOOR) / 2, z, 0.25 - FLOOR, 2 * CORNER_WALK, zone["corner"][0], "Concrete", solid=True, exact=True, shadow=False)
    for turn in (0.0, 90.0, 180.0, -90.0):  # a ilha: quatro quinas do meio-fio com o meio no mesmo lugar
        q = Inst("Model", "CurbCorner")
        if turn == 0.0:
            C(q, "CornerStone", x, 0.12, z, 0.2, 2 * CORNER_STONE, H(zone["curb"]["Pedra"]), "Concrete", exact=True, shadow=False)
        bend(q, n, x, z, turn)
        m.add(q)
    _tree(m, "ArvoreAlta" if side > 0 else "ArvoreFlorida", 1.25 if side > 0 else 1.35, 1.25, x, z, SIDEWALK)
    _bench(m, n, x, side * (end + 17.0), 180.0 if side > 0 else 0.0, y0=y0)


def _drift(m, x, side, end):
    """A areia que o vento trouxe para cima do fim da rua: uns montinhos baixos, e o asfalto some neles."""
    for u, w, r, top in ((-6.2, 1.2, 5.4, 0.21), (5.4, 0.2, 6.6, 0.17), (0.6, 3.6, 7.6, 0.02)):
        _disc(m, "SandDrift", x + u, side * (end + w), r, top, SAND, "Sand", solid=False)


def _sea(m, n, x, side, end, ids):
    """Praia, sem rotatória: de um lado um deck de madeira que entra no mar; do outro a rua acaba na areia, com o guarda-sol e a cadeira."""
    import props
    if side > 0:
        _road(m, n, x, side, end, end - 2.0, end - 2.0, ids)
        _drift(m, x, side, end)
        props.umbrella(m, x - 13.6, side * (end + 7.0), (255, 111, 181))
        props.beach_chair(m, x - 13.2, side * (end + 9.4), 0.0 if side < 0 else 180.0, (255, 200, 61))
        _tree(m, "Coqueiro", 1.1, 1.3, x + 13.0, side * (end + 4.0), FLOOR)
        return
    a, top, wide, (tip_w, tip_l) = (DECK[k] for k in ("start", "top", "wide", "tip"))
    _road(m, n, x, side, a + 2.0, a, a, ids)
    for k in (-1, 1):
        _disc(m, "SandDrift", x + k * 8.2, side * (a + 2.2), 4.6, 0.19 if k > 0 else 0.23, SAND, "Sand", solid=False)
    run = end - tip_l
    mid, long, kw = side * (a + run) / 2, run - a, dict(exact=True, shadow=False)
    deck = Inst("Model", "SeaDeck")
    D(deck, "SeaDeckFloor", x, top - 0.4, mid, wide, 0.8, long, WOOD, "WoodPlanks", **kw)
    for k in (-1, 1):
        D(deck, "SeaDeckRail", x + k * (wide / 2 + 0.3), top + 1.4, mid, 0.5, 0.3, long - 6.0, (240, 240, 235), "Wood", **kw)
        for t in (0.06, 0.5, 0.94):
            D(deck, "SeaDeckPost", x + k * (wide / 2 + 0.3), top + 0.7, side * (a + long * t), 0.6, 1.6, 0.5, (240, 240, 235), "Wood", **kw)
    span, _, length = props.structures.BOARDWALK
    props.structure_anchor(deck, m, "Passarela", x, top - 0.8, mid, scale=(wide / span, 1.0, long / length),
                           hits=[(x, top - 0.4, mid, wide, 0.8, long, False, 0.0)])
    D(m, "SeaDeckTip", x, top - 0.3, side * (end - tip_l / 2), tip_w, 0.6, tip_l, WOOD, "WoodPlanks", solid=True, **kw)
    for k in (-1, 1):
        for w in (1.0, tip_l - 1.0):  # as estacas da ponta passam do tabuado, como as do píer
            C(m, "SeaDeckPile", x + k * (tip_w / 2 - 0.1), top - 2.4, side * (run + w), 7.4, 0.9, (120, 88, 58), "Wood", **kw)
    _bench(m, n, x - 3.4, side * (end - 3.6), 180.0 if side < 0 else 0.0)
    decor.garden_lamp(m, x + 6.0, side * (end - 2.6), y0=top)


def _dust(m, n, x, side, end, ids):
    """Deserto: o asfalto acaba quebrado e vira uma estrada de terra que some na areia, com a cerca caindo e um cacto no fim."""
    import acabamento
    import structures
    a, turn = 57.0, 1 if side > 0 else -1
    _road(m, n, x, side, a, {-1: a - 1.5, 1: a - 7.0}, {-1: a - 5.0, 1: a - 9.5}, ids)
    count = max(2, round((end - a) / 25.0))
    step = (end - a) / count
    for i in range(count):
        ry, u = (4.0, -5.0, 9.0)[i] * turn, (0.0, 0.8, -0.9)[i]
        z, top, wide = side * (a - 1.0 + step * (i + 0.5)), 0.11 - 0.025 * i, 12.6 - 2.4 * i  # (o xadrez da areia fica em 0: nada a menos de 0,05 dele)
        kw = dict(exact=True, shadow=False)
        D(m, "DirtRoad", x + u, top - 0.15, z, wide, 0.3, step + 1.0, DIRT[i], "Ground", ry=ry, **kw)
        # a ponta de cada pedaço é redonda: a estrada faz a curva e acaba sem canto
        tip = frame(x + u, z, ry)(0.0, side * (step + 1.0) / 2)
        C(m, "DirtTip", tip[0], top - 0.16, tip[1], 0.3, wide - 0.1, DIRT[i], "Ground", **kw)
        if i < 2:  # os dois trilhos de roda, mais escuros
            L = frame(x + u, z, ry)
            for k in (-1, 1):
                px, pz = L(k * 2.7, 0.0)
                D(m, "DirtRut", px, top - 0.135, pz, 1.2, 0.3, step + 3.0, tuple(round(c * 0.86) for c in DIRT[i]), "Ground", ry=ry, **kw)
    old = {"Bola": OLD_WOOD, "Pilar": tuple(round(c * 0.8) for c in OLD_WOOD), "Ripa": OLD_WOOD, "Trilho": tuple(round(c * 0.72) for c in OLD_WOOD)}
    k = -turn
    for i, (w, tilt, out) in enumerate(((9.0, 2.0, 0.0), (20.0, -7.0, 0.7), (37.0, 11.0, -0.8))[:count]):  # falta um pedaço no meio, e o último já caiu
        fence, fx, fz, long = Inst("Model", "BrokenFence"), x + k * (8.4 + out), side * (a + w), 9.6
        D(fence, "FenceRail", fx, FLOOR + 1.45, fz, 0.25, 0.3, long, OLD_WOOD, "WoodPlanks", exact=True, shadow=False)
        for t in (-1, 1):
            D(fence, "FencePost", fx, FLOOR + 1.0, fz + t * (long / 2 - 0.2), 0.45, 2.0, 0.45, OLD_WOOD, "WoodPlanks", exact=True, shadow=False)
        anchor(fence, "CercaBranca", fx, FLOOR, fz, ry=90.0, scale=(long / structures.FENCE["length"], 1.15, 1.0), colors=old, tilt=tilt)
        m.add(fence)
    _tree(m, "Cacto", 2.1, 1.4, x - 2.0 * turn, side * (end + 5.0), FLOOR)
    if side < 0:
        acabamento.place(m, "Ossada", x + 10.6, side * (end - 12.0), 34.0, 1.25, {"Osso": acabamento.BONE_TONES[0]})


def _square(m, n, x, z, heart=None, floor=None, ring=None):
    """A pracinha redonda: o anel de pedra, o piso e o miolo, um degrauzinho cada."""
    zone = ZONES[n]
    for name, color in (("ring", ring or H(zone["curb"]["Pedra"])), ("floor", floor or zone["corner"][0]), ("heart", heart or zone["corner"][1])):
        r, top = SQUARE[name]
        _disc(m, "Square" + name.capitalize(), x, z, r, top, color)


def _to_square(m, n, x, side, end, ids):
    """A rua até a pracinha redonda: o asfalto entra um pouco embaixo do anel, e o meio-fio encosta nele."""
    r = SQUARE["ring"][0]
    stop = end - math.sqrt(r * r - SIDE_CURB * SIDE_CURB) + 0.1
    _road(m, n, x, side, end - math.sqrt(r * r - HALF * HALF) + 0.8, stop, stop + 6.2, ids)


def _neon(m, n, x, side, end, ids):
    """Cidade Neon: a pracinha acesa, mais escura no meio, em volta do único poste do bairro que não acende."""
    z, dark = side * end, H("2C2846")
    _to_square(m, n, x, side, end, ids)
    _square(m, n, x, z, heart=dark, floor=H("8E84B8"))
    top = SQUARE["heart"][1]
    decor.street_lamp(m, x, z, side, y0=SEAT, lit=False, glow=(70, 72, 90), pole=(64, 66, 78))
    for i, (d, color) in enumerate(((14.6, (64, 226, 255)), (13.8, dark), (9.4, (255, 72, 176)), (8.6, dark))):  # dois aros de neon no chão
        C(m, "NeonRing", x, top + 0.02 + 0.02 * i, z, 0.04, d, color, "Concrete" if i % 2 else "Neon", exact=True, shadow=False)
    for u, ry in ((-11.6, -90.0), (11.6, 90.0)) if side > 0 else ((11.6, 90.0),):  # os bancos olham o meio (o encosto fica para fora)
        _bench(m, n, x + u, z, ry)


def _marble(m, n, x, side, end, ids):
    """Bairro Nobre: um largo de mármore, de canto reto. O de +Z tem o chafariz; o de -Z é a entrada do Jardim da Madame (labirinto.py): o meio fica
    livre para quem vem correndo ver o arco e entrar, e uma passadeira liga o largo ao caminho de pedra dele."""
    import props
    zone, z, big = ZONES[n], side * end, side > 0
    wide, deep = (31.0, 27.0) if big else (27.0, 23.0)
    edge = end - deep / 2 - 0.8
    _road(m, n, x, side, edge + 0.4, edge, edge + 0.4, ids)
    kw = dict(exact=True, shadow=False, solid=True)
    for name, w, d, (_, top), thick, color in (("SquareRing", wide + 1.6, deep + 1.6, SQUARE["ring"], 0.6, zone["corner"][1]),
                                               ("SquareFloor", wide, deep, SQUARE["floor"], 0.15, zone["corner"][0])):
        D(m, name, x, top - thick / 2, z, w, thick, d, color, "Marble", **kw)
    if big:
        _disc(m, "SquareHeart", x, z, SQUARE["heart"][0], SQUARE["heart"][1], H("D8B25E"), "Marble")
        props.nobre_fountain(m, x, z, (255, 200, 61), y0=SEAT)
    else:
        D(m, "SquareWalk", x, 0.0, side * (end + deep / 2 + 1.5), 8.0, 0.6, 3.0, zone["corner"][0], "Marble", **kw)
    for u, ry in ((-wide / 2 + 3.5, -90.0), (wide / 2 - 3.5, 90.0)):
        _bench(m, n, x + u, z, ry)


def _coin(m, n, x, side, end, ids):
    """Centro Financeiro: a pracinha é uma moeda gigante no chão, com a árvore de dinheiro no meio."""
    import financeiro
    z = side * end
    _to_square(m, n, x, side, end, ids)
    _square(m, n, x, z, heart=H("F0C050"), floor=H("E4DCC8"), ring=H("D89A2C"))
    financeiro.money_tree(m, x, z, SEAT)
    for u, ry in ((-11.6, -90.0), (11.6, 90.0)) if side > 0 else ((-11.6, -90.0),):
        _bench(m, n, x + u, z, ry)


ENDS = {1: _roundabout, 2: _sea, 3: _dust, 4: _neon, 5: _marble, 6: _coin}  # (o dono: "e nao sao todas iguais e no mesmo estilo")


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
        C(m, "CornerWalk", x + k * MOUTH, (0.25 + FLOOR) / 2, side * CORNER, 0.25 - FLOOR, 2 * CORNER_WALK, zone["corner"][0], "Concrete", **kw)
        C(m, "CornerStone", x + k * MOUTH, 0.1, side * CORNER, 0.2, 2 * CORNER_STONE, stone, "Concrete", **kw)
        D(m, "CornerRoad", x + k * (HALF + MOUTH) / 2, ROAD - 0.105, side * (ASPHALT + CORNER) / 2, MOUTH - HALF, 0.2, CORNER - ASPHALT, zone["road"], "Asphalt", **kw)
    for name, color in (("ring", stone), ("floor", zone["corner"][0])):
        _disc(m, "Square" + name.capitalize(), x, side * end, SQUARE[name][0], SQUARE[name][1], color, solid=False)


def travessa(m, n, side, ids):
    """Um braço da travessa da zona n, para o lado `side`: a rua com o fim da zona (ENDS), as duas esquinas, a faixa de pedestre da boca, a placa com
    o nome (uma por travessa, escrita nas duas faces) e a árvore da calçada."""
    import props
    if n > OPEN:
        return _closed(m, n, side, ids)
    T = TRAVESSAS[n]
    x, end = T["x"], T["ends"][side]
    ENDS[n](m, n, x, side, end, ids)
    for k in (-1, 1):
        corner(m, n, k, side)
    crosswalk(m, n, x, side * SIDE_CROSS, 90.0, side_street=True)
    if side > 0:  # na esquina de antes para quem vem da praça
        props.street_sign(m, x - SIGN_X, side * (CORNER - 3.4), T["name"], ry=90.0)
    if T["tree"]:
        model, s, trunk = T["tree"]
        reach = 44.0 if n == 3 else (CORNER + end - 14.0) / 2  # no meio da calçada (a do Deserto é curta)
        _tree(m, model, s, trunk, x + side * 12.7, side * reach, SIDEWALK)


def build(ids):
    """[Model Travessa<n>]: as travessas. O que os ajudantes sorteiam nelas (o tom de um banco, de um poste) não embaralha o resto da avenida."""
    out, state = [], common.RNG.getstate()
    for n in sorted(TRAVESSAS):
        m = Inst("Model", f"Travessa{n}", attributes={"Zone": n})
        for side in (1, -1):
            travessa(m, n, side, ids)
        out.append(m)
    common.RNG.setstate(state)
    return out
