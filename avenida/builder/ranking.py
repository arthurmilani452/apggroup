"""
Os quatro painéis de líderes, grandes, nos dois gramados da boca da avenida (dono, 29/12: "coloca os paneis de lideres aqui bem grandes e bem
feitos"): de um lado, em frente às casinhas, OS MAIS RICOS e LADRÕES DA SEMANA; do outro, entre o Ferro-Velho e a torre do relógio, TEMPO DE JOGO e
QUADRILHAS DA SEMANA. Os quatro têm o mesmo tamanho, a mesma altura e a mesma tela, dois a dois numa linha só, virados para o meio da praça, e um lado é
o espelho do outro na avenida. A boca da avenida, onde ficavam os dois pequenos, é livre.

Cada um é uma âncora de troca do modelo dele (art/blender/Lideres.py), com a versão redonda em peças por baixo. Duas peças continuam depois da troca, com a
SurfaceGui de cada uma: a Screen (a tela, onde a de cada jogador escreve a lista: StarterPlayerScripts/RankingBoards) e a Header (o letreiro, pela
TextKey). O ponto Statue (na Anchor do Board_Now, em cima do letreiro) é onde o servidor põe o boneco do primeiro lugar, de coroa (Game/RankingStatue).

Nada na frente deles: world.clear_lawn tira o enfeite do gramado (flor, canteiro, toco) entre a praça e as telas, e tests/test_ranking_boards.py faz a conta.

Nada aqui sorteia: os lugares são fixos e as cores exatas, então o resto do mapa sai igual com ou sem os painéis. A pasta entra logo
depois da praça, então as pistas dos pedestres e o lugar dos pombos (contas feitas do mapa pronto) desviam sozinhos.
"""
import math

from common import BALL, CYL, TERRAIN, ghost, part
from decor import FACE_FRONT, FONT_FAT, SIZING_PPS, WARM, D, light
from rbxlx import CF, Color, Inst, Int, Token, UDim2
from swap import anchor, hitbox

FLOOR = TERRAIN["Top"] - 0.05  # o pé entra um fio no gramado: nada flutua
TURN = 30.0  # quanto cada par vira para a praça (graus; 0 = de frente para o oeste)
NEAR, STEP = (50.6, 64.0), 25.8  # o meio do painel de dentro (x, |z|) e de um meio ao outro, na mesma linha: longe do quadro dos jogos da esteira das bases e da casinha
# as medidas do modelo (art/blender/Lideres.py): a tela e o letreiro (largura, altura, o meio em y, o meio em z) e a caixa que colide
SCREEN, HEADER = (18.6, 14.4, 10.0, -0.5), (14.0, 2.7, 19.1, -1.35)
BODY = (22.2, 21.0, 2.6)
STATUE_Y = 20.95  # em cima do letreiro
PPS = 50.0  # a tela tem 930 x 720 pontos: o RankingBoards desenha nessa medida
FAR = 280.0

# (nome, modelo, a chave do título, o texto do editor, o lado (o sinal do z), 0 = o de dentro e 1 = o de fora, a cor da tela, a da moldura, a da placa)
BOARDS = (
    ("Board_Now", "PainelRicos", "RANKING_TITLE_NOW", "OS MAIS RICOS", 1, 0, (14, 53, 41), (255, 200, 61), (28, 122, 80)),
    ("Board_Thieves", "PainelLadroes", "RANKING_TITLE_THIEVES", "LADRÕES DA SEMANA", 1, 1, (59, 22, 48), (39, 42, 62), (226, 70, 60)),
    ("Board_Gangs", "PainelQuadrilha", "RANKING_TITLE_GANGS", "QUADRILHAS DA SEMANA", -1, 0, (42, 27, 87), (123, 77, 219), (255, 138, 43)),
    ("Board_Time", "PainelTempo", "RANKING_TITLE_TIME", "TEMPO DE JOGO", -1, 1, (19, 43, 82), (39, 183, 180), (30, 58, 110)),
)
WHITE, CREAM, INK, GOLD = (255, 255, 255), (255, 244, 214), (39, 42, 62), (255, 200, 61)


def place(side, out):
    """O lugar (x, z) e o giro (graus) de um painel: a frente (-Z dele) olha para a praça."""
    t = math.radians(TURN)
    x, z = NEAR[0] - STEP * out * math.sin(t), NEAR[1] + STEP * out * math.cos(t)
    return x, side * z, 90.0 - side * TURN


def places():
    """{nome: (x, z, giro)} dos quatro."""
    return {b[0]: place(b[4], b[5]) for b in BOARDS}


def corners(margin=0.0, deep=0.0):
    """Os quatro cantos (x, z) do chão que cada painel ocupa, com margin studs a mais dos lados e atrás e deep na frente: {nome: [(x, z), ...]}."""
    out = {}
    for name, (x, z, ry) in places().items():
        r = math.radians(ry)
        half, back = 12.7 + margin, 1.9 + margin
        out[name] = [(x + u * math.cos(r) + w * math.sin(r), z - u * math.sin(r) + w * math.cos(r))
                     for u, w in ((-half, back), (half, back), (half, -3.9 - deep), (-half, -3.9 - deep))]
    return out


def _label(name, x, y, w, h, color, text="", key=None):
    return Inst("TextLabel", name, Position=UDim2(x, 0, y, 0), Size=UDim2(w, 0, h, 0), BackgroundTransparency=1.0, Text=text,
                TextScaled=True, Font=Token(FONT_FAT), TextColor3=Color.rgb(*color), ZIndex=Int(2),
                attributes={"TextKey": key} if key else {})


def _gui(label):
    return Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=PPS, LightInfluence=0.0,
                AutoLocalize=False, MaxDistance=FAR, ZIndexBehavior=Token(1), children=[label])


def _blocks(m, name, at, r, frame, plate):
    """A versão redonda em peças, que só aparece sem o modelo: a moldura gorda, a placa do letreiro, o pé e o que diz de quem é o painel."""
    def piece(label, size, x, y, z, color, shape, turn=0.0, up=0.0):
        wx, wz = at(x, z)
        m.add(part(label, size, CF.angles(wx, FLOOR + y, wz, 0, r + turn, up), color, shape=shape, collide=False, CanTouch=False, CanQuery=False,
                   CastShadow=max(size) >= 3))

    (hx, hy), fat, mid, facing = (10.2, 8.1), 1.75, SCREEN[2], math.pi / 2
    for k in (-1, 1):
        piece("FrameRow", (2 * hx, fat, fat), 0, mid + k * hy, 0.1, frame, CYL)
        piece("FrameColumn", (2 * hy, fat, fat), k * hx, mid, 0.1, frame, CYL, up=math.pi / 2)
        for j in (-1, 1):
            piece("FrameCorner", (fat, fat, fat), k * hx, mid + j * hy, 0.1, frame, BALL)
        piece("PlateEnd", (1.5, 3.4, 3.4), k * 6.1, HEADER[2], -0.55, plate, CYL, turn=facing)
        piece("Foot", (2.2, 2.2, 2.2), k * 5.4, 0.7, 0.1, plate, BALL)
    y, face = 22.0, -1.4
    if name == "Board_Now":
        for k in (-1, 1):
            piece("Coin", (0.5, 3.4, 3.4), k * 9.1, HEADER[2] + 0.1, -1.2, GOLD, CYL, turn=facing)
    elif name == "Board_Thieves":
        piece("Face", (4.4, 4.4, 4.4), 0, y, 0.4, (242, 185, 139), BALL)
        piece("Hat", (3.9, 3.9, 3.9), 0, y + 1.3, 0.5, plate, BALL)
        for k in (-1, 1):
            piece("Eye", (1.1, 1.1, 1.1), k * 0.85, y + 0.1, face - 0.1, CREAM, BALL)
            piece("Pupil", (0.5, 0.5, 0.5), k * 0.85, y + 0.05, face - 0.55, INK, BALL)
    elif name == "Board_Time":
        piece("Clock", (1.9, 4.8, 4.8), 0, y + 0.4, 0.3, frame, CYL, turn=facing)
        piece("Dial", (2.1, 4.1, 4.1), 0, y + 0.4, 0.3, CREAM, CYL, turn=facing)
        for k in (-1, 1):
            piece("Bell", (1.8, 1.8, 1.8), k * 1.7, y + 2.6, 0.3, GOLD, BALL)
    else:
        for x, d, color in ((-3.7, 3.2, plate), (0, 4.0, (178, 122, 72)), (3.7, 3.1, (142, 155, 181))):
            piece("Head", (d, d, d), x, y, 0.2, color, BALL)


def build_board(name, model, key, title, side, out, back, frame, plate):
    m = Inst("Model", name)
    x, z, ry = place(side, out)
    r = math.radians(ry)

    def at(u, w):  # um ponto do painel (u para o lado, w para trás: o +Z dele) no chão do mapa
        return x + u * math.cos(r) + w * math.sin(r), z - u * math.sin(r) + w * math.cos(r)

    def block(label, w, h, y, depth, deep, color):
        bx, bz = at(0, deep)
        return D(m, label, bx, FLOOR + y, bz, w, h, depth, color, ry=ry, exact=True, shadow=False)

    block("Back", 20.4, 16.2, SCREEN[2], 0.8, 0.15, back)
    block("Plate", 12.2, 3.4, HEADER[2], 1.4, -0.55, plate)
    block("Base", 18.4, 0.6, 0.3, 3.4, 0.0, plate)
    _blocks(m, name, at, r, frame, plate)
    screen = block("Screen", SCREEN[0], SCREEN[1], SCREEN[2], 0.2, SCREEN[3], back)
    screen.add(_gui(_label("Status", 0.08, 0.57, 0.84, 0.12, CREAM, text="Carregando...", key="RANKING_LOADING")))
    header = block("Header", HEADER[0], HEADER[1], HEADER[2], 0.1, HEADER[3], plate)
    sign = _label("Title", 0.03, 0.17, 0.94, 0.8, CREAM, text=title, key=key)
    sign.add(Inst("UIStroke", "Stroke", Color=Color.rgb(*INK), Thickness=4.0))  # a beirada escura: o letreiro se lê de longe em qualquer cor
    header.add(_gui(sign))
    lx, lz = at(0, -9.0)
    light(ghost(m, "Glow", lx, FLOOR + 13.0, lz, 0.2, 0.2, 0.2, CastShadow=False), WARM, 28.0, 1.1, night=True)  # de noite clareia a moldura e o gramado (NightLights)
    pin = anchor(m, model, x, FLOOR, z, ry=ry)
    if name == "Board_Now":
        pin.add(Inst("Attachment", "Statue", CFrame=CF(0, STATUE_Y, 0.1)))
    bx, bz = at(0, 0.1)
    hitbox(m, bx, FLOOR + BODY[1] / 2, bz, *BODY, ry=ry)
    return m


def build():
    folder = Inst("Folder", "Ranking")
    for board in BOARDS:
        folder.add(build_board(*board))
    return folder
