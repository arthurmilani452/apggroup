"""
A CronometroPlaca, na boca da praça: a única peça da CORRIDA DO CAMBURÃO (Config.Race) que mora no mapa. Um cronômetro gordo, de pé, que diz quanto
falta para a próxima, dos dois lados: para quem está na praça e para quem volta da avenida. Os pórticos infláveis, as garrafinhas, o pódio e a
capivara são montados só na hora, na tela de cada um (StarterPlayerScripts/RaceFX): fora da corrida, nada fica parado na rua.

É uma âncora de troca do modelo CronometroPlaca (art/blender/Corrida.py), com a versão redonda em peças por baixo. O visor é a peça Painel daqui: as
duas SurfaceGui ficam nela também depois da troca (o Swaps a deixa invisível), um fio na frente do vidro do modelo. O número (Time) quem escreve é a
tela, uma vez por segundo; CORRIDA EM vai pela chave RACE_IN.

Nada aqui sorteia: o lugar é fixo e as cores exatas. Entra logo depois do ranking, então as pistas dos pedestres e o lugar dos pombos (contas feitas do
mapa pronto) desviam sozinhos.
"""
import math

from common import BALL, CYL, part
from decor import FACE_BACK, FACE_FRONT, FONT_FAT, SIZING_PPS, D
from placas import _spins
from rbxlx import CF, Color, Inst, Int, Token, UDim2
from swap import anchor, hitbox

FLOOR = 0.06  # o mesmo chão dos painéis do ranking (world.plaza_mouth)
TURN = 90.0  # a frente (-Z) olha para a praça, como o painel do lado
AT = (36.0, -20.4)  # ao lado do OS MAIS RICOS, fora da pista e do caminho dos pedestres
VISOR = (4.6, 2.0, 2.44)  # o Painel do modelo tem 2,4 de fundo: o texto fica um fio na frente dele, dos dois lados
VISOR_Y = 3.66
PPS = 60.0

YELLOW, CREAM, GREEN, NIGHT = (255, 214, 40), (255, 246, 214), (34, 178, 88), (24, 24, 46)
RED, BLUE, WHITE, INK = (236, 58, 62), (36, 104, 232), (255, 252, 244), (30, 30, 42)


def _label(name, y, h, color, text, key=None):
    return Inst("TextLabel", name, Position=UDim2(0.04, 0, y, 0), Size=UDim2(0.92, 0, h, 0), BackgroundTransparency=1.0, Text=text, TextScaled=True,
                Font=Token(FONT_FAT), TextColor3=Color.rgb(*color), ZIndex=Int(2), attributes={"TextKey": key} if key else {})


def _gui(name, face):
    return Inst("SurfaceGui", name, Face=Token(face), SizingMode=Token(SIZING_PPS), PixelsPerStud=PPS, LightInfluence=0.0, AutoLocalize=False,
                MaxDistance=260.0, ZIndexBehavior=Token(1), children=[
                    _label("Caption", 0.05, 0.29, WHITE, "CORRIDA EM", key="RACE_IN"), _label("Time", 0.35, 0.62, YELLOW, "30:00")])


def build():
    m = Inst("Model", "CronometroPlaca")
    x, z = AT
    r = math.radians(TURN)

    def at(px, pz):  # um ponto do modelo (a frente dele é -Z) no chão do mapa
        return x + px * math.cos(r) + pz * math.sin(r), z - px * math.sin(r) + pz * math.cos(r)

    def round_(name, size, px, y, pz, color, shape, turn=0.0):
        wx, wz = at(px, pz)
        m.add(part(name, size, CF.angles(wx, FLOOR + y, wz, 0, r + turn, 0), color, shape=shape, collide=False, CanTouch=False, CanQuery=False,
                   CastShadow=max(size) >= 3))  # miúdo não faz sombra

    lying = math.pi / 2  # o cilindro nasce deitado no X: assim ele olha para a frente
    round_("Caixa", (1.7, 5.6, 5.6), 0, 3.95, 0, YELLOW, CYL, lying)
    round_("Mostrador", (1.9, 4.8, 4.8), 0, 3.95, 0, CREAM, CYL, lying)
    for side in (-1, 1):
        round_("Pe", (1.6, 1.6, 1.6), 1.2 * side, 0.8, -0.3, BLUE, BALL)
        round_("Olho", (1.0, 1.0, 1.0), 0.6 * side, 5.55, -0.75, WHITE, BALL)
        round_("Pupila", (0.5, 0.5, 0.5), 0.55 * side, 5.5, -1.1, INK, BALL)
    round_("Botao", (1.4, 1.4, 1.4), 0, 7.0, 0, RED, BALL)
    fx, fz = at(0, 0)
    D(m, "Moldura", fx, FLOOR + VISOR_Y, fz, VISOR[0] + 0.5, VISOR[1] + 0.5, VISOR[2] - 0.2, GREEN, ry=TURN, exact=True, shadow=False)
    screen = D(m, "Visor", fx, FLOOR + VISOR_Y, fz, *VISOR, NIGHT, ry=TURN, exact=True, shadow=False)
    screen.add(_gui("Front", FACE_FRONT))
    screen.add(_gui("Back", FACE_BACK))
    # o que se mexe no último minuto (a tela): as asas, o pé que bate no chão e o botão que afunda
    anchor(m, "CronometroPlaca", x, FLOOR, z, ry=TURN, parts={**_spins("CronometroPlaca"), "Botao": ((0.0, 7.07, 0.0), (0.0, 1.0, 0.0))})
    hitbox(m, x, FLOOR + 3.8, z, 5.0, 7.6, 1.9, ry=TURN)
    return m
