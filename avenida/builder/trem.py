"""
O Expresso Cochilo: o trem abandonado no fundo do Deserto (zona 3), na pasta Workspace.Trem. Dá para correr por dentro, da cabine da
locomotiva até a rampa do vagão de carga, e cada porta entre os vagões pode bater na cara de quem persegue (Game/Train, Shared/TrainRules).

Tudo sai de UMA origem (ORIGIN): o bico do limpa-trilhos e o giro. O frame de cada peça é o dos modelos (art/blender/Trem.py): -Z é a frente do
trem, -X o lado da rua, y = 0 a areia. As medidas que o mapa e o desenho dividem moram no art/blender/trem.json.

  Loco, Vagao1..4      por fora (Model3D TremLoco, TremCorreio, TremRestaurante, TremLeito, TremCarga): a tela some com o que fica entre a
                       câmera e quem corre (as peças Casca_ e Vidro_)
  Miolo1..3            por dentro (Trem...Dentro), com CullAt: de longe não se desenha
  Passagem1..4         a chapa e os gradis entre um vagão e o outro
  Porta1..4            a porta de correr de cada passagem, aberta: a tela corre as folhas (Folhas: PortaE_, PortaD_). Dentro: Plano, a peça fantasma
                       do vão (o -Z dela olha para a frente do trem), e Tranca, a única colisão, desligada até a portada
  Farol, Touca, Tatu   o que se mexe quando o trem acorda, cada um na âncora dele
  Pontos               as peças fantasma que o servidor e a tela leem: Carro1..5 (o volume de dentro), Fumaca, Olho, Apito
  Trilho, Duna         o caminho que o deserto está comendo

Os blocos de baixo levam no começo do nome o rótulo que a tela lê (Casca_, Lente, Palpebra, Corpo...): sem os modelos o trem acorda e abre a vista igual.
Nada aqui sorteia: o mapa é montado inteiro antes, e só depois sai o enfeite que tinha o pé no terreno (clear), como nas lojinhas.
"""
import json
import math
import os

import common
import decor
import interiors
import small_shops
from common import CF
from rbxlx import Inst
from swap import anchor, hitbox

# A origem: onde fica o bico do limpa-trilhos (x, z) e o giro do trem (90 = a locomotiva olha para casa, -X). Trocar aqui leva o trem inteiro.
ORIGIN = dict(x=583.0, z=-123.0, ry=90.0)

with open(os.path.join(common.ROOT, "art", "blender", "trem.json"), encoding="utf-8") as _f:
    M = json.load(_f)
FLOOR, IN, OUT, WALL, TOP = (M[k] for k in ("piso", "dentro", "fora", "parede", "cume"))
DOOR_W, DOOR_H = M["porta"]
CAR, GAP_Z, RAMP = M["vagao"], M["vao"], M["rampa"]
CAB0, CAB1 = M["cabine"]
STEP0, STEP1 = M["degrau_loco"]
SIDE0, SIDE1 = M["porta_lado"]

NOSE = 18.35  # do bico ao meio da locomotiva
CARS = ("TremCorreio", "TremRestaurante", "TremLeito", "TremCarga")
INSIDE = ("TremCorreioDentro", "TremRestauranteDentro", "TremLeitoDentro")
COUNT = len(CARS)
END = NOSE + CAB1 + COUNT * (GAP_Z + CAR)  # o fim do último vagão, a partir do bico
LENGTH = END + RAMP

ROOF_Y = 11.7  # o teto que segura o pulo
DEEP = 1.5  # o quanto o piso desce na areia: ninguém passa por baixo
SHIN = 0.5  # a grossura das paredes
STRIP = 2.25  # a meia largura do corredor livre
RAIL_X, RAIL_H = 2.95, 3.6  # os gradis das passagens
LAMP = dict(color=(255, 206, 140), range=15.0, brightness=0.45)  # a lâmpada velha de cada ponta do vagão: penumbra, não holofote
CLEAR = dict(side=13.0, front=17.5, back=11.0)  # o terreno que se limpa: para os lados, na frente do bico (até a calçada da travessa) e atrás da rampa

# as cores da versão em blocos (as dos modelos)
IRON, GOLD, CREAM = (62, 70, 94), (240, 180, 66), (250, 232, 194)
GREEN, WINE, INDIGO, MILK = (34, 120, 112), (172, 48, 62), (76, 72, 164), (252, 240, 214)
TEAL, NIGHT, WOOD, PLANK, SAND = (48, 168, 166), (48, 46, 104), (170, 108, 64), (214, 156, 98), (238, 146, 66)
LOOK = {  # (parede, faixa, telhado) de cada vagão fechado
    "TremCorreio": (WINE, CREAM, GREEN),
    "TremRestaurante": (MILK, TEAL, WINE),
    "TremLeito": (INDIGO, CREAM, NIGHT),
}

# a mobília que segura a pessoa: (x0, x1, z0, z1, altura) no frame do vagão. O corredor do meio (|x| < STRIP) fica livre de ponta a ponta
FURNITURE = {
    "TremCorreio": ((2.6, IN, -4.9, 4.9, 7.0), (-IN, -2.3, -4.3, 4.3, 3.3), (2.35, IN, 6.9, 12.0, 2.4), (-IN, -2.35, 8.3, 10.9, 3.2)),
    "TremRestaurante": ((-IN, -2.35, -11.7, -5.1, 4.0), (-IN, -2.35, 5.1, 11.7, 4.0), (2.35, IN, -11.7, -5.1, 4.0), (2.5, IN, -3.95, 3.95, 3.3),
                        (2.5, IN, 4.9, 6.9, 6.0), (2.7, IN, 8.9, 11.5, 4.0)),
    "TremLeito": ((2.3, IN, -12.4, -4.8, 8.0), (-IN, -2.3, -12.4, -4.8, 8.0), (2.3, IN, 4.8, 12.4, 8.0), (-IN, -2.3, 4.8, 12.4, 8.0), (2.6, IN, -0.6, 1.8, 2.7),
                  (-IN, -2.5, -1.5, 1.5, 2.7)),
    "TremCarga": ((2.3, IN, -12.2, -9.0, 3.8), (-IN, -2.3, -8.3, -5.3, 2.7), (2.3, IN, 2.6, 5.4, 2.8), (-IN, -2.4, 10.0, 12.4, 1.9), (2.3, IN, -7.2, -4.0, 3.2),
                  (-IN, -2.3, -1.2, 5.2, 1.7), (2.3, IN, 7.8, 11.0, 1.8), (-IN, -2.4, -12.5, -10.3, 3.0)),
}

# as dunas que o vento encostou: (lado, z a partir do bico, giro, (largura, altura, comprimento) em escala). Lado -1 é o da rua: a areia sobe até a
# roda e some no chão para fora; do outro lado, a mesma duna virada. Nenhuma na frente das saídas. As duas últimas atravessam o trilho nas pontas
CREST = 4.9  # a crista encosta na cara das rodas
DUNES = (
    (-1, 11.4, 3, (1.0, 1.0, 0.86)), (1, 9.5, -4, (1.1, 1.1, 1.0)), (1, 22.0, 5, (0.8, 0.7, 0.6)),
    (-1, 46.5, -3, (0.9, 0.95, 1.0)), (-1, 62.0, 4, (0.8, 0.7, 0.75)), (1, 52.0, 3, (1.2, 1.2, 1.5)),
    (-1, 75.6, -3, (0.9, 0.8, 0.66)), (-1, 96.4, 4, (0.95, 0.95, 0.72)), (1, 87.0, -3, (1.2, 1.25, 1.8)),
    (-1, 111.0, 3, (1.0, 1.05, 1.05)), (-1, 126.6, -4, (0.8, 0.75, 0.8)), (1, 119.0, 4, (1.2, 1.15, 1.5)),
    (-1, 146.5, 3, (1.05, 1.15, 1.2)), (1, 150.0, -3, (1.1, 1.2, 1.4)),
    (0, -9.0, 84, (0.8, 0.62, 1.05)), (0, LENGTH + 4.4, 93, (1.0, 0.6, 1.1)),
)
TRACK, TRACK_SCALE = 19.9, 0.995  # o comprimento de um pedaço de trilho (o modelo tem 20): os dez vão da calçada da travessa à divisa com a zona 4
TRACKS = tuple(-CLEAR["front"] + TRACK * (k + 0.5) for k in range(10))


def at(x, y, z):
    """Um ponto do trem no mundo: x para o lado (-X = a rua), y a partir da areia, z a partir do bico."""
    r = math.radians(ORIGIN["ry"])
    return ORIGIN["x"] + x * math.cos(r) + z * math.sin(r), y, ORIGIN["z"] - x * math.sin(r) + z * math.cos(r)


def car_z(i):
    """O meio do vagão i (1 a COUNT), a partir do bico."""
    return NOSE + CAB1 + GAP_Z + CAR / 2 + (i - 1) * (GAP_Z + CAR)


def door_z(i):
    """O plano da porta i (1 a COUNT): na parede da frente do vagão i; a do vagão de carga, que é aberto, fica na de trás do anterior."""
    if i < COUNT:
        return car_z(i) - CAR / 2 + 0.2
    return car_z(i - 1) + CAR / 2 - 0.2


def model_names():
    """Os modelos do Blender que o trem usa."""
    return ("TremLoco", "TremPalpebra", "TremTouca", *CARS, *INSIDE, "TremPassagem", "TremPorta", "TremTrilho", "TremDuna", "TremTatu")


# ------------------------------------------------------------------ o terreno

def in_lot(x, z):
    """O ponto do mundo fica no terreno do trem?"""
    r = math.radians(ORIGIN["ry"])
    dx, dz = x - ORIGIN["x"], z - ORIGIN["z"]
    side, along = dx * math.cos(r) - dz * math.sin(r), dx * math.sin(r) + dz * math.cos(r)
    return abs(side) <= CLEAR["side"] and -CLEAR["front"] <= along <= LENGTH + CLEAR["back"]


def clear(m):
    """Tira do mapa o enfeite que tinha o pé no terreno (os filhos dos grupos do mapa) e devolve [(nome, x, z)]: o test_trem.py prende a lista."""
    gone = []
    for group in m.children:
        for prop in list(group.children):
            spot = small_shops._spot_of(prop) if prop.cls == "Model" else None
            if spot and in_lot(*spot):
                gone.append((prop.name, *spot))
                small_shops._forget(prop)
                group.children.remove(prop)
    return gone


# ------------------------------------------------------------------ as peças

def block(parent, name, x, y, z, size, color, mat="SmoothPlastic", **kw):
    """Um bloco da versão sem modelo: não segura ninguém (só as Hitbox seguram)."""
    return decor.D(parent, name, *at(x, y, z), *size, color, mat, ry=ORIGIN["ry"], exact=True, shadow=False, **kw)


def solid(parent, x0, x1, y0, y1, z0, z1):
    """A caixa invisível que segura quem passa, de canto a canto."""
    return hitbox(parent, *at((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), abs(x1 - x0), y1 - y0, abs(z1 - z0), ry=ORIGIN["ry"])


def slope(parent, low, high, half, thick=1.0):
    """A rampa invisível por cima dos degraus: a face de cima passa por `low` e `high` (x, y, z), com `half` de meia largura."""
    a, b = at(*low), at(*high)
    size = math.dist(a, b)
    look = [(q - p) / size for p, q in zip(a, b)]  # o -Z da peça olha ladeira acima
    flat = math.hypot(look[0], look[2])
    right = (-look[2] / flat, 0.0, look[0] / flat)
    up = (-look[1] * look[0] / flat, flat, -look[1] * look[2] / flat)
    c = tuple((p + q) / 2 - u * thick / 2 for p, q, u in zip(a, b, up))
    cf = CF(*c, tuple(v for k in range(3) for v in (right[k], up[k], -look[k])))
    p = common.part("Hitbox", (2 * half, thick, size), cf, (255, 255, 255), transparency=1, CanTouch=False)
    common.BOXES[-1] = ("Hitbox", c, (2 * half, thick, size), math.degrees(math.atan2(-look[0], -look[2])), "invisible")
    parent.add(p)
    return p


def put(model, name, x, y, z, turn=0.0, **kw):
    """A âncora do modelo `name` no ponto (x, y, z) do trem, girada `turn` graus a mais que ele."""
    return anchor(model, name, *at(x, y, z), ry=ORIGIN["ry"] + turn, **kw)


def end_walls(parent, z, y1=ROOF_Y):
    """A parede da ponta em z: um pedaço de cada lado do vão da porta."""
    for s in (-1, 1):
        solid(parent, s * DOOR_W / 2, s * OUT, FLOOR, y1, z - SHIN / 2, z + SHIN / 2)


def build_loco(folder):
    loco = Inst("Model", "Loco")
    folder.add(loco)
    c = NOSE
    mid, half = c + (CAB0 + CAB1) / 2, CAB1 - CAB0
    # em blocos: a caldeira, a caixa da fumaça, a chaminé, os tanques e a cabine
    decor.C(loco, "Boiler", *at(0, 7.3, c - 1.0), 15.0, 5.9, GREEN, axis="x", exact=True, shadow=False)
    decor.C(loco, "Smokebox", *at(0, 7.3, c - 11.0), 4.7, 6.3, IRON, axis="x", exact=True, shadow=False)
    decor.C(loco, "Stack", *at(0, 12.6, c - 10.6), 5.0, 2.8, IRON, exact=True, shadow=False)
    decor.C(loco, "Dome", *at(0, 10.9, c - 1.7), 2.6, 3.2, GOLD, exact=True, shadow=False)
    for s in (-1, 1):
        block(loco, "Tank", s * 3.95, 6.05, c - 0.85, (2.0, 4.6, 13.4), GREEN)
    block(loco, "Deck", 0, 3.3, c - 4.4, (10.0, 0.6, 20.6), WINE)
    block(loco, "Under", 0, 1.4, c - 3.2, (8.2, 3.1, 18.2), IRON)
    block(loco, "Catcher", 0, 1.4, c - 15.2, (8.4, 2.6, 3.4), WINE)
    block(loco, "Baixo_Cabine", 0, FLOOR - 0.35, mid, (2 * OUT, 0.7, half), WOOD)
    block(loco, "Casca_Teto", 0, WALL + 0.9, mid, (2 * OUT + 1.0, 0.9, half + 1.4), WINE)
    block(loco, "Casca_Frente", 0, (FLOOR + WALL) / 2 + 0.2, c + CAB0 + 0.2, (2 * OUT - 0.2, WALL - FLOOR + 0.4, 0.4), CREAM)
    for s in (-1, 1):
        for z in (CAB0 + 0.35, STEP0 + 0.1, STEP1 - 0.1, CAB1 - 0.35):
            block(loco, "Casca_Coluna", s * (OUT - 0.25), (FLOOR + WALL) / 2 + 0.2, c + z, (0.5, WALL - FLOOR + 0.36, 0.6), CREAM)
        block(loco, "Casca_Lado", s * (OUT - 0.25), FLOOR + 1.75, c + (CAB0 + STEP0) / 2 + 0.2, (0.36, 3.4, STEP0 - CAB0 - 0.8), GREEN)
        block(loco, "Step", s * (OUT + 1.35), 0.6, c + (STEP0 + STEP1) / 2, (2.7, 1.2, STEP1 - STEP0), PLANK)
    put(loco, "TremLoco", 0, 0, c, alphas={"NomeEn": 1.0})

    # o que segura: o bico, a máquina e a cabine
    solid(loco, -4.6, 4.6, -DEEP, 3.4, c - 18.0, c - 13.6)
    solid(loco, -OUT, OUT, -DEEP, 8.6, c - 13.6, c + CAB0)
    solid(loco, -2.9, 2.9, 8.6, ROOF_Y, c - 13.6, c + CAB0)
    solid(loco, -OUT, OUT, 8.6, ROOF_Y, c + CAB0 - 0.4, c + CAB0 + 0.4)
    solid(loco, -OUT, OUT, -DEEP, FLOOR, c + CAB0, c + CAB1)
    solid(loco, -2.7, 2.7, FLOOR, 8.6, c + CAB0, c + CAB0 + 1.6)  # a fornalha
    gate0, gate1 = (STEP0 + STEP1) / 2 - DOOR_W / 2, (STEP0 + STEP1) / 2 + DOOR_W / 2
    for s in (-1, 1):
        solid(loco, s * IN, s * OUT, FLOOR, ROOF_Y, c + CAB0, c + gate0)
        solid(loco, s * IN, s * OUT, FLOOR, ROOF_Y, c + gate1, c + CAB1)
        slope(loco, (s * (OUT + 3.2), -0.05, c + (gate0 + gate1) / 2), (s * (OUT - 0.1), FLOOR, c + (gate0 + gate1) / 2), DOOR_W / 2 + 0.3)
    end_walls(loco, c + CAB1 - SHIN / 2)
    solid(loco, -OUT, OUT, ROOF_Y, ROOF_Y + 1.0, c + CAB0, c + CAB1)
    return loco


def build_car(folder, i):
    name = CARS[i - 1]
    car = Inst("Model", f"Vagao{i}")
    folder.add(car)
    z = car_z(i)
    z0, z1 = z - CAR / 2, z + CAR / 2
    closed = name in LOOK
    side_door = name == "TremRestaurante"
    block(car, "Baixo_Piso", 0, FLOOR - 0.3, z, (2 * OUT, 0.6, CAR), WOOD)
    for s in (-1, 1):
        for k in (-1, 1):
            block(car, "Baixo_Truque", s * (OUT - 0.9), 0.55, z + k * (CAR / 2 - 5.4), (0.8, 1.6, 6.4), IRON)
    if closed:
        wall, band, roof = LOOK[name]
        block(car, "Casca_Teto", 0, WALL + 0.75, z, (2 * OUT + 1.1, 1.0, CAR + 1.0), roof)
        block(car, "Casca_Cume", 0, WALL + 1.6, z, (2 * OUT - 2.4, 0.7, CAR + 0.8), roof)
        for s in (-1, 1):
            x = s * (OUT - 0.25)
            block(car, "Casca_Faixa", x, 10.0, z, (0.5, 1.8, CAR - 0.1), band)
            spans = ((z0 + 0.1, z + SIDE0 - 0.3), (z + SIDE1 + 0.3, z1 - 0.1)) if side_door and s < 0 else ((z0 + 0.1, z1 - 0.1),)
            for a, b in spans:
                block(car, "Casca_Saia", x, (FLOOR + 5.2) / 2, (a + b) / 2, (0.46, 5.2 - FLOOR, b - a), wall)
            posts = [z0 + 1.6, z1 - 1.6] + ([z - 3.6, z + 3.6] if side_door and s < 0 else [z])
            for p in posts:
                block(car, "Casca_Pilar", x, 7.15, p, (0.42, 4.1, 2.6 if p != z else 9.0), wall)
        for q in (z0 + 0.2, z1 - 0.2):
            for s in (-1, 1):
                block(car, "Casca_Ponta", s * (DOOR_W / 2 + (OUT - DOOR_W / 2) / 2 - 0.1), (FLOOR + 9.02) / 2, q, (OUT - DOOR_W / 2 - 0.4, 8.98 - FLOOR, 0.36), wall)
    else:
        for s in (-1, 1):
            block(car, "Rail", s * (OUT - 0.3), FLOOR + 1.75, z, (0.4, 3.3, CAR), PLANK)
        for x, zz, w, h, d, color in ((3.35, -10.6, 2.0, 2.0, 3.0, PLANK), (-3.35, -6.8, 2.0, 2.6, 2.8, TEAL), (3.35, 4.0, 2.0, 2.7, 2.7, PLANK), (3.4, -5.6, 2.0, 1.7, 3.0, (244, 204, 104)),
                                      (-3.4, 2.0, 2.0, 1.7, 6.2, (244, 204, 104)), (3.4, 9.4, 2.0, 1.7, 3.0, (244, 204, 104))):
            block(car, "Crate", x, FLOOR + h / 2, z + zz, (w, h, d), color)
    if side_door:
        block(car, "Step", -(OUT + 1.35), 0.6, z, (2.7, 1.2, SIDE1 - SIDE0 + 0.6), PLANK)
    put(car, name, 0, 0, z, alphas=interiors.GLASS_ALPHA)

    # o que segura: o piso, as paredes, o teto e a mobília
    solid(car, -OUT, OUT, -DEEP, FLOOR, z0, z1)
    high = ROOF_Y if closed else FLOOR + 3.7
    for s in (-1, 1):
        if side_door and s < 0:
            solid(car, s * IN, s * OUT, FLOOR, high, z0, z + SIDE0)
            solid(car, s * IN, s * OUT, FLOOR, high, z + SIDE1, z1)
            slope(car, (s * (OUT + 3.2), -0.05, z), (s * (OUT - 0.1), FLOOR, z), (SIDE1 - SIDE0) / 2 + 0.3)
        else:
            solid(car, s * IN, s * OUT, FLOOR, high, z0, z1)
    end_walls(car, z0 + SHIN / 2, high)
    end_walls(car, z1 - SHIN / 2, high)
    if closed:
        solid(car, -OUT, OUT, ROOF_Y, ROOF_Y + 1.0, z0, z1)
    else:  # a rampa de trás, do tombadilho até a areia
        slope(car, (0, -0.05, z1 + RAMP), (0, FLOOR, z1 - 0.1), DOOR_W / 2 + 0.2)
        block(car, "Ramp", 0, 0.9, z1 + 1.7, (DOOR_W, 0.5, 3.6), PLANK)
    for x0, x1, a, b, h in FURNITURE[name]:
        solid(car, x0, x1, FLOOR, FLOOR + h, z + a, z + b)

    if closed:
        room = Inst("Model", f"Miolo{i}")
        folder.add(room)
        room.attributes["CullAt"] = interiors.CULL_AT
        for x0, x1, a, b, h in FURNITURE[name]:
            block(room, "Block", (x0 + x1) / 2, FLOOR + h * 0.45, z + (a + b) / 2, (x1 - x0 - 0.3, h * 0.9, b - a - 0.3), band)
        block(room, "Rug", 0, FLOOR + 0.06, z, (3.4, 0.12, CAR - 2.0), roof)
        spot = put(room, INSIDE[i - 1], 0, 0, z, alphas={**interiors.GLASS_ALPHA, "Bulbo": 0.55})  # o bulbo não é Vidro: não some com a janela
        for q in (-7.4, 7.4):  # as duas lâmpadas do teto: a tela pisca quando o trem acorda
            lamp = Inst("Attachment", "Lampada", CFrame=CF(0, 9.8, q))
            decor.light(lamp, LAMP["color"], LAMP["range"], LAMP["brightness"])
            spot.add(lamp)
    return car


def build_link(folder, i):
    """A passagem i e a porta dela."""
    link = Inst("Model", f"Passagem{i}")
    folder.add(link)
    z = car_z(i) - CAR / 2 - GAP_Z / 2
    block(link, "Plate", 0, FLOOR - 0.25, z, (5.6, 0.5, GAP_Z), IRON)
    for s in (-1, 1):
        block(link, "Rail", s * 2.82, FLOOR + 1.7, z, (0.24, 3.4, 2.2), IRON)
        solid(link, s * (RAIL_X - 0.2), s * (RAIL_X + 0.2), FLOOR, FLOOR + RAIL_H, z - GAP_Z / 2, z + GAP_Z / 2)
    put(link, "TremPassagem", 0, 0, z)
    solid(link, -RAIL_X, RAIL_X, -DEEP, FLOOR, z - GAP_Z / 2, z + GAP_Z / 2)

    # as folhas numa âncora só delas, ao lado do Plano e da Tranca: a troca pelo modelo tira os blocos da âncora
    door = Inst("Model", f"Porta{i}", attributes={"Index": i})
    folder.add(door)
    leaves = Inst("Model", "Folhas")
    door.add(leaves)
    d = door_z(i)
    for s, name in ((-1, "PortaE"), (1, "PortaD")):  # em blocos, as folhas também moram dentro da parede
        block(leaves, name, s * (DOOR_W * 0.75 + 0.02), FLOOR + DOOR_H / 2, d, (DOOR_W / 2 - 0.06, DOOR_H - 0.1, 0.22), WINE)
    put(leaves, "TremPorta", 0, FLOOR, d)
    common.ghost(door, "Plano", *at(0, FLOOR + DOOR_H / 2, d), DOOR_W, DOOR_H, 0.2, ry=ORIGIN["ry"])
    bar = hitbox(door, *at(0, FLOOR + DOOR_H / 2 + 0.5, d), DOOR_W + 0.6, DOOR_H + 1.0, 0.8, ry=ORIGIN["ry"])
    bar.name = "Tranca"
    bar.props["CanCollide"] = False
    bar.props["CanQuery"] = False
    return link


def build_extras(folder):
    """O que se mexe (o farol, a touca, o tatu) e os pontos que o servidor e a tela leem."""
    c = NOSE
    x, y, z = M["farol"]
    eye = Inst("Model", "Farol")
    folder.add(eye)
    decor.B(eye, "Lente", *at(x, y, c + z + 0.6), 3.0, (255, 236, 176), exact=True, shadow=False)
    decor.B(eye, "Palpebra", *at(x, y + 0.75, c + z + 0.75), 3.1, GREEN, exact=True, shadow=False)
    put(eye, "TremPalpebra", x, y, c + z, parts={"Palpebra": ((0, 0, 0), (1, 0, 0))})
    x, y, z = M["chamine"]
    cap = Inst("Model", "Touca")
    folder.add(cap)
    decor.C(cap, "Cap", *at(x, y + 0.8, c + z), 1.6, 3.5, WINE, exact=True, shadow=False)
    decor.B(cap, "Pompom", *at(x, y + 2.0, c + z + 1.6), 1.5, CREAM, exact=True, shadow=False)
    put(cap, "TremTouca", x, y, c + z)
    x, y, z = M["tatu"]
    boss = Inst("Model", "Tatu")
    folder.add(boss)
    decor.B(boss, "Corpo", *at(x + 0.6, y + 1.4, c + z), 3.0, (52, 78, 150), exact=True, shadow=False)
    decor.B(boss, "Cabeca", *at(x + 0.2, y + 3.4, c + z), 2.4, (176, 136, 112), exact=True, shadow=False)
    put(boss, "TremTatu", x, y, c + z, turn=90.0, alphas={"Bolha": 0.45})

    dots = Inst("Model", "Pontos")
    folder.add(dots)
    for name, point in (("Olho", "farol"), ("Fumaca", "chamine"), ("Apito", "apito")):
        px, py, pz = M[point]
        common.ghost(dots, name, *at(px, py, c + pz), 0.4, 0.4, 0.4, ry=ORIGIN["ry"])
    mid, half = c + (CAB0 + CAB1) / 2, CAB1 - CAB0
    height = ROOF_Y - FLOOR
    rooms = [(mid, half)] + [(car_z(i), CAR) for i in range(1, COUNT + 1)]
    for i, (rz, depth) in enumerate(rooms, 1):  # o volume de dentro de cada carro, com metade da passagem de cada lado
        room = common.ghost(dots, f"Carro{i}", *at(0, FLOOR + height / 2, rz), 2 * IN, height, depth + GAP_Z, ry=ORIGIN["ry"])
        room.attributes.update(Index=i, Half=depth / 2)


def build_ground(folder):
    for k, z in enumerate(TRACKS, 1):
        rail = Inst("Model", "Trilho")
        folder.add(rail)
        for s in (-1, 1):
            block(rail, "Rail", s * 4.1, 0.3, z, (0.5, 0.5, TRACK - 0.02 * (k % 2)), IRON)
        put(rail, "TremTrilho", 0, 0, z, scale=(1.0, 1.0, TRACK_SCALE))
    for side, z, turn, scale in DUNES:
        dune = Inst("Model", "Duna")
        folder.add(dune)
        d = 6.4 * scale[1]
        decor.B(dune, "Sand", *at(side * (CREST + 0.8), -0.34 * d, z), d, SAND, exact=True, shadow=False)
        put(dune, "TremDuna", side * CREST, 0, z, turn=turn + (180 if side > 0 else 0), scale=scale)


def build(m):
    """Abre o terreno no mapa já montado e devolve a pasta Trem."""
    clear(m)
    folder = Inst("Folder", "Trem")
    build_loco(folder)
    for i in range(1, COUNT + 1):
        build_car(folder, i)
    for i in range(1, COUNT + 1):
        build_link(folder, i)
    build_extras(folder)
    build_ground(folder)
    return folder
