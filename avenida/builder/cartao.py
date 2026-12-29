"""
As PLAQUINHAS do CARTÃO DO LADRÃO (Config.Card): uma ao lado da porta de cada golpe, na altura do peito, onde fica o cartão de quem roubou por
último (Shared/CardRules, Game/Cards, StarterPlayerScripts/CardFX).

No arquivo do lugar cada uma é só a âncora do modelo PlacaCartao (art/blender): um ponto invisível, uma peça por plaquinha, porque o mapa está perto
do teto de peças. A madeira em blocos redondos (enquanto o modelo não vem) e a face do cartão são montadas na tela de cada um. O ponto da âncora é o
MEIO DAS COSTAS da plaquinha, encostado na parede; a frente dela é o -Z, como em todo modelo.

Em cima de cada uma, da zona 2 em diante, vai a placa redonda da VELOCIDADE MÍNIMA (Config.SpeedGate; pasta SpeedSpots): a âncora do modelo
PlacaVelocidade e a peça Face, invisível, com o número escrito. O número é o mesmo para todos; a cor do aro e o quanto falta são da tela de cada um
(StarterPlayerScripts/SpeedSigns).

O lugar sai da tabela Config.Card.Doors, com a mesma conta do CardRules (tests/test_cartao.py confere as duas). Nada aqui sorteia.
"""
import math
import os
import re

import cofrao
import common
import museum
import shops
import small_shops
from rbxlx import Color, Inst, Token, UDim2
from decor import FACE_FRONT, FONT_FAT, SIZING_PPS
from swap import anchor

CONFIG = os.path.join(common.ROOT, "src", "ReplicatedStorage", "Shared", "Config.luau")
MODEL = "PlacaCartao"
TRIANGLES = 250  # o máximo do contrato
SPEED = "PlacaVelocidade"
SPEED_TRIANGLES = 1100
SPEED_R = 1.55  # o raio da placa no modelo
SPEED_FACE = 1.7  # o lado do quadrado do número, dentro do rosto redondo
SPEED_K = (1.0, 0.86)  # o tamanho dela nas lojas grandes e nas lojinhas
SPEED_GAP = 0.12  # entre a plaquinha do cartão e ela (studs)
INK = (42, 51, 88)
FOLDERS = dict(Shops=tuple(common.SHOPS), SmallShops=tuple(small_shops.SHOPS), BigHeists=("MuseuSol", "Cofrao"))


def max_triangles():
    return {MODEL: TRIANGLES, SPEED: SPEED_TRIANGLES}


def table(path=CONFIG):
    """(Front, Doors, Board) do Config.Card: {pasta: linha da frente}, {id: [números]} e {W, H, D}."""
    with open(path, encoding="utf-8") as f:
        block = re.sub(r"--[^\n]*", "", re.search(r"^Config\.Card = \{(.*?)^\}", f.read(), re.S | re.M).group(1))
    front = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", re.search(r"Front = \{(.*?)\}", block).group(1))}
    doors = {k: [float(n) for n in v.split(",")] for k, v in re.findall(r"^\t\t(\w+) = \{ ([-\d., ]+) \},$", re.search(r"Doors = \{(.*?)^\t\}", block, re.S | re.M).group(1), re.M)}
    board = {k: float(v) for k, v in re.findall(r"\b([WHD]) = ([\d.]+)", re.search(r"Board = \{(.*?)\}", block).group(1))}
    return front, doors, board


def door_line(sid, front):
    """(x, z, para onde a porta olha) do meio da porta de `sid`, na linha da frente."""
    if sid == "Cofrao":
        x, _, z, ry = cofrao.door_place()
        a = math.radians(ry)
        return x, z, (-math.sin(a), -math.cos(a))
    if sid in common.SHOPS:
        x, side, line = shops.center_x(sid), shops.SIDE[sid], front["Shops"]
    elif sid in small_shops.SHOPS:
        x, side, line = small_shops.center_x(sid), small_shops.SHOPS[sid]["side"], front["SmallShops"]
    else:
        x, side, line = museum.X, math.copysign(1, museum.Z), front["BigHeists"]
    return x, side * line, (0.0, -side)


def place(sid, spot, front):
    """(x, y, z, giro em graus, tamanho) da plaquinha: o meio das costas dela."""
    x, z, (ox, oz) = door_line(sid, front)
    u, y, out = spot[:3]
    lx, lz = -oz, ox  # a esquerda de quem olha da rua
    a = math.radians(spot[3] if len(spot) > 3 else 0.0) * (-1 if u < 0 else 1)
    fx, fz = math.cos(a) * ox - math.sin(a) * lx, math.cos(a) * oz - math.sin(a) * lz
    turn = math.degrees(math.atan2(-fx, -fz)) % 360
    return x + lx * u + ox * out, y, z + lz * u + oz * out, round(turn, 6), spot[4] if len(spot) > 4 else 1.0


def places():
    """{id: (x, y, z, giro, tamanho)} das plaquinhas dos golpes que estão no mapa."""
    front, doors, _ = table()
    here = [sid for ids in FOLDERS.values() for sid in ids if sid != "Cofrao" or cofrao.active_zones() >= cofrao.ZONE]
    return {sid: place(sid, doors[sid], front) for sid in here}


def build():
    """A pasta CardSpots do mapa: um Model por porta, com o nome do golpe. Quem escreve de quem é a porta são os atributos dele (Game/Cards)."""
    folder = Inst("Folder", "CardSpots")
    for sid, (x, y, z, turn, scale) in places().items():
        spot = Inst("Model", sid)
        anchor(spot, MODEL, x, y, z, ry=turn, scale=scale)
        folder.add(spot)
    return folder


def minimum(path=CONFIG):
    """[km/h que cada zona pede] do Config.SpeedGate."""
    with open(path, encoding="utf-8") as f:
        return [int(n) for n in re.search(r"^Config\.SpeedGate = \{ Min = \{ ([\d, ]+) \}", f.read(), re.M).group(1).split(",")]


def zone_of(sid):
    if sid == "Cofrao":
        return cofrao.ZONE
    if sid in common.SHOPS:
        return common.SHOPS[sid][0]
    return small_shops.SHOPS[sid]["zone"] if sid in small_shops.SHOPS else museum.ZONE


def speed_places():
    """{id: (x, y, z, giro, tamanho, km/h)} das placas de velocidade: as costas dela no mesmo plano da plaquinha do cartão, logo em cima."""
    need, (_, _, board) = minimum(), table()
    out = {}
    for sid, (x, y, z, turn, scale) in places().items():
        kmh = need[zone_of(sid) - 1]
        if kmh:
            k = SPEED_K[0 if scale == 1 else 1]
            out[sid] = (x, y + board["H"] / 2 * scale + SPEED_GAP + SPEED_R * k, z, turn, k, kmh)
    return out


def build_speed():
    """A pasta SpeedSpots: um Model por porta, com o nome do golpe."""
    folder = Inst("Folder", "SpeedSpots")
    for sid, (x, y, z, turn, k, kmh) in speed_places().items():
        spot = Inst("Model", sid)
        anchor(spot, SPEED, x, y, z, ry=turn, scale=k)
        a, out = math.radians(turn), 0.42 * k
        label = Inst("TextLabel", "Num", Size=UDim2(1, 0, 0.7, 0), Position=UDim2(0, 0, 0.04, 0), BackgroundTransparency=1.0, Text=str(kmh), TextScaled=True,
                     Font=Token(FONT_FAT), TextColor3=Color.rgb(*INK))
        unit = Inst("TextLabel", "Unit", Size=UDim2(1, 0, 0.28, 0), Position=UDim2(0, 0, 0.7, 0), BackgroundTransparency=1.0, Text="KM/H", TextScaled=True,
                    Font=Token(FONT_FAT), TextColor3=Color.rgb(*INK))
        gui = Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=60.0, LightInfluence=0.15, AutoLocalize=False,
                   MaxDistance=160.0, children=[label, unit])
        face = common.ghost(spot, "Face", x - math.sin(a) * out, y, z - math.cos(a) * out, SPEED_FACE * k, SPEED_FACE * k, 0.05, ry=turn)
        face.add(gui)
        folder.add(spot)
    return folder
