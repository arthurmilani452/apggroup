"""
O BARÃO TOUCINHO, o porquinho-cofre de porcelana da praça (a Senha do dia, Config.DailyCode): a única peça dela que mora no mapa. Sentado numa almofada
de veludo, de cartola e monóculo, com as quatro janelinhas da senha na barriga e a plaquinha no pedestal.

Ele fica no lugar de um banco da roda, na ponta do raio claro de 135 graus, olhando para o chafariz: do lado oposto ao Ferro-Velho e para trás, porque nos
bancos mais perto da avenida ele tampava os painéis do ranking de quem vem das bases (test_senha.py faz a conta). O lugar é o Config.DailyCode.Place: mudou
lá, muda aqui, e o banco daquele ângulo sai sozinho (world.build_plaza).

É uma âncora de troca do modelo BaraoToucinho (art/blender/Toucinho.py), com a versão redonda em peças por baixo: cada peça leva o nome do rótulo dela no
modelo (Barriga, OrelhaE, OlhoD, Cartola...), porque quem dá vida a ele (StarterPlayerScripts/CodePig) mexe os dois pelo mesmo nome. O que a tela escreve
fica em duas coisas daqui que continuam depois da troca: a PlacaTexto (SENHA DO DIA) e os lugares das janelas (WINDOWS, que o CodePig repete).

Nada aqui sorteia: o lugar é fixo e as cores exatas. Entra logo depois da corrida, então as pistas dos pedestres e o lugar dos pombos (contas feitas do
mapa pronto) desviam sozinhos.
"""
import math
import os
import re

import common
from common import BOXES, CYL, part
from decor import FACE_FRONT, FONT_FAT, SIZING_PPS
from placas import _spins
from rbxlx import CF, Color, Inst, Int, Token, UDim2
from swap import anchor, hitbox


def _place():
    """Onde na praça: o Config.DailyCode.Place (graus e studs, do meio dela)."""
    with open(os.path.join(common.ROOT, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        code = re.search(r"\nConfig\.DailyCode = \{\n(.*?)\n\}", f.read(), re.S).group(1)
    return tuple(float(v) for v in re.search(r"\tPlace = \{ Angle = ([\d.]+), Radius = ([\d.]+) \}", code).groups())


ANGLE, RADIUS = _place()
FLOOR = 0.25 if RADIUS < 28.5 else 0.2  # o piso ali: o de pedra do meio (raio 31) ou o anel claro de fora
TURN = 90.0 - ANGLE  # a frente (-Z) olha para o meio da praça
AT = (RADIUS * math.cos(math.radians(ANGLE)), RADIUS * math.sin(math.radians(ANGLE)))
GONE = (ANGLE, 45.0)  # os bancos da praça que saíram: o do lugar dele e o da frente do TOP DA SEMANA, para o mapa não ficar mais pesado
WIDE, TALL = 5.0, 6.5
# as janelas, no quadro do porco: o meio de cada uma (na ordem de quem olha), a altura, o lado e o plano da frente. Iguais nas duas versões
WINDOWS = dict(x=(1.5375, 0.5125, -0.5125, -1.5375), y=3.0, side=0.95, front=-1.95)
PLATE = dict(y=0.42, size=(2.38, 0.6), front=-2.52)  # a plaquinha

CHINA, SHINE, SHADE = (233, 239, 250), (255, 255, 255), (191, 208, 243)
BLUE, NAVY, NAVY2, PANE = (47, 91, 208), (31, 42, 86), (44, 58, 116), (39, 52, 107)
GOLD, CREAM, TAPE = (255, 198, 52), (255, 246, 222), (240, 207, 134)
PINK, PINK2, WINE, VELVET, INK = (255, 157, 180), (255, 195, 208), (142, 47, 79), (217, 48, 74), (36, 38, 58)

# o que se mexe na versão em peças: o rótulo -> (ponto, eixo), no quadro do porco. No modelo valem os do models.json, os mesmos rótulos
SPINS = {
    "Barriga": ((0.0, 3.0, -1.2), (0.0, 0.0, 1.0)), "OrelhaE": ((-1.12, 5.3, -0.4), (0.0, 0.0, 1.0)), "OrelhaD": ((1.12, 5.3, -0.4), (0.0, 0.0, 1.0)),
    "OlhoE": ((-0.77, 5.08, -1.62), (1.0, 0.0, 0.0)), "OlhoD": ((0.77, 5.08, -1.62), (1.0, 0.0, 0.0)), "Focinho": ((0.0, 4.5, -1.7), (1.0, 0.0, 0.0)),
    "Cartola": ((0.1, 5.62, -0.4), (0.0, 0.0, 1.0)), "Monoculo": ((-0.77, 5.08, -1.8), (0.0, 0.0, 1.0)), "Rabo": ((0.0, 2.5, 2.1), (0.0, 0.0, 1.0)),
}


def max_triangles():
    """O máximo do contrato, para as contas do mapa enquanto o modelo não chega."""
    return {"BaraoToucinho": 4500}


def _turned(rx, ry, rz):
    """O giro de uma peça no quadro do porco (graus, CFrame.Angles) já com o giro dele na praça: R(TURN em Y) x R(peça)."""
    a, b = CF.angles(0, 0, 0, 0, math.radians(TURN), 0).r, CF.angles(0, 0, 0, *(math.radians(v) for v in (rx, ry, rz))).r
    return tuple(sum(a[3 * i + k] * b[3 * k + j] for k in range(3)) for i in range(3) for j in range(3))


def at(x, z):
    """Um ponto do chão do porco no chão do mapa."""
    r = math.radians(TURN)
    return AT[0] + x * math.cos(r) + z * math.sin(r), AT[1] - x * math.sin(r) + z * math.cos(r)


class _Pig:
    """As peças redondas: o ovo (uma malha de bola, que estica) e o disco (o cilindro), em pé ou de frente para quem olha."""

    def __init__(self, model):
        self.m = model

    def put(self, name, size, x, y, z, color, turn, shape=None, material="SmoothPlastic", children=(), **kw):
        wx, wz = at(x, z)
        p = part(name, size, CF(wx, FLOOR + y, wz, _turned(*turn)), color, material, shape=shape, collide=False, CanTouch=False, CanQuery=False,
                 CastShadow=max(size) >= 2, **kw)
        # para o teste de cintilação: o ovo é redondo (não tem face reta), e a peça reta entra na conta com o giro dela
        spot = BOXES[-1]
        if children:
            BOXES[-1] = (*spot[:4], "round")
        elif spot[4] == "other" and not turn[0] and not turn[2]:
            BOXES[-1] = (*spot[:3], TURN + turn[1], None)
        for child in children:
            p.add(child)
        self.m.add(p)
        return p

    def egg(self, name, size, x, y, z, color, turn=(0, 0, 0), **kw):
        return self.put(name, size, x, y, z, color, turn, children=[Inst("SpecialMesh", "Mesh", MeshType=Token(3))], **kw)

    def disc(self, name, d, h, x, y, z, color, facing=False, turn=(0, 0, 0), **kw):
        # o cilindro nasce deitado no X: em pé, gira em Z; olhando para a frente, em Y
        rx, ry, rz = turn
        return self.put(name, (h, d, d), x, y, z, color, (rx, ry + 90, rz) if facing else (rx, ry, rz + 90), shape=CYL, **kw)

    def flower(self, x, y, z, k, pitch=0.0):
        for i in range(4):
            a = math.radians(45 + 90 * i)
            self.egg("Corpo", (0.34 * k, 0.34 * k, 0.1), x + 0.2 * k * math.cos(a), y + 0.2 * k * math.sin(a), z + math.sin(math.radians(pitch)) * 0.2 * k * math.sin(a),
                     BLUE, (pitch, 0, 0))
        self.egg("Corpo", (0.2 * k, 0.2 * k, 0.12), x, y, z - 0.03, GOLD, (pitch, 0, 0))


def _plate_gui():
    def label(name, x, w, color, text, key=None, **kw):
        return Inst("TextLabel", name, Position=UDim2(x, 0, 0.08, 0), Size=UDim2(w, 0, 0.84, 0), BackgroundTransparency=1.0, Text=text, TextScaled=True,
                    Font=Token(FONT_FAT), TextColor3=Color.rgb(*color), ZIndex=Int(2), attributes={"TextKey": key} if key else {}, **kw)
    return Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=110.0, LightInfluence=0.35, AutoLocalize=False,
                MaxDistance=70.0, ZIndexBehavior=Token(1), children=[label("Title", 0.05, 0.9, NAVY, "SENHA DO DIA", key="CODE_TITLE")])


def build():
    m = Inst("Model", "BaraoToucinho")
    p = _Pig(m)
    # o pedestal, a almofada e a plaquinha
    p.disc("Pedestal", WIDE, 0.3, 0, 0.15, 0, NAVY)
    p.disc("Pedestal", 4.72, 0.42, 0, 0.51, 0, NAVY2)
    p.disc("Pedestal", 4.84, 0.1, 0, 0.75, 0, GOLD, material="Metal")
    p.egg("Pedestal", (4.6, 1.0, 4.4), 0, 1.02, 0.05, VELVET)
    w, h = PLATE["size"]
    # de cantos redondos: um miolo e duas pontas (o da frente 0,02 mais curto: as pontas dos dois, dentro das bolinhas, não ficam no mesmo plano)
    for name, dx, dh, color, z, less in (("Placa", w + 0.16, h + 0.16, GOLD, -2.42, 0), ("Placa", w, h, CREAM, -2.45, 0.02)):
        p.put(name, (dx - dh - less, dh, 0.12), 0, PLATE["y"], z, color, (0, 0, 0))
        for k in (-1, 1):
            p.disc(name, dh, 0.12, k * (dx - dh) / 2, PLATE["y"], z, color, facing=True)
    text = p.put("PlacaTexto", (w - 0.2, h, 0.05), 0, PLATE["y"], PLATE["front"] + 0.025, CREAM, (0, 0, 0), transparency=1)
    text.add(_plate_gui())
    # o corpo, as patas e os braços
    p.egg("Corpo", (4.86, 3.9, 4.1), 0, 2.78, 0.3, CHINA)
    for k in (-1, 1):
        p.egg("Corpo", (1.5, 1.35, 1.9), k * 1.5, 1.42, -0.95, CHINA)
        p.egg("Corpo", (1.3, 1.3, 0.9), k * 1.52, 1.4, -1.75, BLUE)
        p.egg("Corpo", (0.86, 0.86, 0.3), k * 1.52, 1.42, -2.12, PINK2)
        p.egg("Corpo", (1.0, 0.95, 1.9), k * 1.86, 3.98, -0.75, CHINA, (0, k * -14, 0))
        p.egg("Corpo", (0.8, 0.78, 0.8), k * 1.72, 3.98, -1.68, BLUE)
    # a barriga: o disco com o aro dourado, a moldura comprida e as quatro janelas
    p.egg("Barriga", (4.84, 3.0, 1.3), 0, 2.98, -1.12, GOLD)
    p.egg("Barriga", (4.62, 2.8, 1.5), 0, 2.98, -1.14, CHINA)
    for size, color, z, deep, wide in ((1.42, GOLD, -1.56, 0.66, 3.08), (1.24, NAVY, -1.6, 0.66, 3.06)):
        p.put("Barriga", (wide, size, deep), 0, WINDOWS["y"], z, color, (0, 0, 0))
        for k in (-1, 1):
            p.disc("Barriga", size, deep, k * 1.54, WINDOWS["y"], z, color, facing=True)
    for i, x in enumerate(WINDOWS["x"], 1):
        p.disc("Barriga", 1.0, 0.06, x, WINDOWS["y"], -1.905, GOLD, facing=True)
        p.disc(f"Janela{i}", 0.88, 0.06, x, WINDOWS["y"], WINDOWS["front"] + 0.03, PANE, facing=True)
    p.flower(0, 1.98, -1.7, 1.25, -32)  # as duas miúdas, do lado, só existem no modelo: aqui elas passavam o mapa das 10.000 peças
    # a cabeça, metida a rica
    p.egg("Corpo", (3.56, 2.3, 3.0), 0, 4.68, -0.5, CHINA)
    for k, side in ((-1, "E"), (1, "D")):
        p.egg("Corpo", (0.62, 0.44, 0.3), k * 1.2, 4.42, -1.66, PINK2, (0, k * -34, 0))
        p.egg("Corpo", (0.8, 0.84, 0.7), k * 0.77, 5.08, -1.62, SHINE)
        p.egg("Corpo", (0.44, 0.5, 0.2), k * 0.73, 5.04, -1.92, INK)
        p.egg("Corpo", (0.17, 0.18, 0.08), k * 0.73 + 0.09, 5.15, -2.02, SHINE)
        p.egg(f"Olho{side}", (0.92, 0.46, 0.86), k * 0.77, 5.37, -1.63, SHADE, (8, 0, k * -15))  # caída para fora: a cara de quem se acha
        p.egg(f"Orelha{side}", (0.92, 1.3, 0.44), k * 1.3, 5.62, -0.4, CHINA, (0, 0, k * -24))
        p.egg(f"Orelha{side}", (0.54, 0.86, 0.3), k * 1.3, 5.62, -0.52, PINK, (0, 0, k * -24))
    p.disc("OrelhaD", 0.3, 0.72, 1.42, 5.72, -0.5, TAPE, turn=(0, 0, 80))  # a orelha já quebrou e foi colada com fita
    p.egg("Focinho", (1.4, 1.2, 1.3), 0, 4.5, -1.9, PINK)
    p.egg("Focinho", (1.08, 0.9, 0.5), 0, 4.52, -2.36, PINK2)
    for k in (-1, 1):
        p.egg("Focinho", (0.18, 0.3, 0.14), k * 0.2, 4.54, -2.58, WINE)
    p.disc("Monoculo", 1.2, 0.1, -0.77, 5.08, -1.74, GOLD, facing=True, material="Metal")
    p.disc("Monoculo", 1.0, 0.1, -0.77, 5.08, -1.755, CHINA, facing=True)
    for i in range(5):  # a correntinha, até a pata
        t = i / 4
        p.egg("Monoculo", (0.13, 0.13, 0.13), -1.28 - 0.5 * t, 4.86 - 0.66 * t - 0.22 * math.sin(math.pi * t), -1.74 - 0.12 * t, GOLD)
    hat = (0, 0, -9)
    p.disc("Cartola", 1.8, 0.12, 0.1, 5.76, -0.4, NAVY, turn=hat)
    p.disc("Cartola", 1.16, 0.24, 0.13, 5.93, -0.4, VELVET, turn=hat)
    p.disc("Cartola", 1.14, 0.52, 0.19, 6.24, -0.4, NAVY, turn=hat)
    for d, x, y, z in ((0.34, 0, 2.5, 2.3), (0.28, 0.16, 2.68, 2.44), (0.24, 0.02, 2.86, 2.5), (0.2, -0.12, 2.74, 2.58)):
        p.egg("Rabo", (d, d, d), x, y, z, PINK)
    anchor(m, "BaraoToucinho", AT[0], FLOOR, AT[1], ry=TURN, parts=_spins("BaraoToucinho") or SPINS)
    m.attributes["CullMoves"] = True  # de longe ele some como qualquer enfeite, mesmo com peça que se mexe: o CodePig guarda as peças (CullRules)
    hitbox(m, AT[0], FLOOR + 3.1, AT[1], WIDE - 0.1, 6.2, WIDE - 0.1, round_=True)
    return m
