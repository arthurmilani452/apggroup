"""
Os painéis do ranking na praça, um de cada lado da entrada da avenida, por onde todo mundo passa (o Top 10 dos mais ricos e o de quem mais ganhou na semana).

Cada um é uma âncora de troca do modelo PainelRanking (art/blender/Ranking.py), com a versão em blocos por baixo: um pergaminho de
desenho, com o rolo dourado em cima, o azul no chão e a moldura dourada. A peça Screen (12 x 9, o meio a 6,5 do chão; tudo vezes
SCALE) leva a SurfaceGui: o título (TextKey), o aviso (carregando, ninguém ainda) e 10 linhas vazias, que a tela de cada jogador
escreve (StarterPlayerScripts/RankingBoards). O ponto Statue (na Anchor do Board_Now, em cima do painel) é onde o servidor põe o
boneco do primeiro lugar, de coroa (Game/RankingStatue).

Nada aqui sorteia: os lugares são fixos e as cores exatas, então o resto do mapa sai igual com ou sem os painéis. A pasta entra logo
depois da praça, então as pistas dos pedestres e o lugar dos pombos (contas feitas do mapa pronto) desviam sozinhos.
"""
import math

from common import CYL, part
from decor import FACE_FRONT, FONT_BLACK, SIZING_PPS, D
from rbxlx import CF, Color, Inst, Int, Token, UDim2, V3
from swap import anchor, hitbox

SCALE = 0.95  # o painel inteiro tem 14 x 13 no modelo: os dois ficam fora da pista da avenida
FLOOR = 0.06  # o canto da boca da avenida (world.plaza_mouth, topo em 0,05); no anel de fora da praça (0,10) o pé entra um pouco
TURN = 90.0  # os dois olham reto para a praça, alinhados com o arco: mesma altura, mesma distância e o mesmo giro
# (nome, a chave do título, o texto do editor, x, z)
BOARDS = (
    ("Board_Now", "RANKING_TITLE_NOW", "OS MAIS RICOS", 36.0, -31.0),
    ("Board_Week", "RANKING_TITLE_WEEK", "TOP DA SEMANA", 36.0, 31.0),
)
ROWS = 10
STATUE_Y = 13.0  # o alto do painel (na escala 1), no modelo e nos blocos

GOLD, BLUE, NAVY, ROW = (255, 200, 61), (66, 78, 150), (30, 36, 70), (42, 50, 96)
WHITE, MONEY = (255, 255, 255), (80, 249, 148)
MEDALS = ((255, 206, 34), (206, 216, 236), (236, 150, 84))  # 1º, 2º e 3º; os outros, em SOFT
SOFT = (184, 196, 224)
PPS = 45.0


def yaw(x, z):
    """O giro (graus) do painel em (x, z): a frente dele (-Z) olha para o oeste, reto para a praça. Igual nos dois."""
    return TURN


def _label(name, x, y, w, h, color, align=2, text="", key=None):
    return Inst("TextLabel", name, Position=UDim2(x, 0, y, 0), Size=UDim2(w, 0, h, 0), BackgroundTransparency=1.0, Text=text,
                TextScaled=True, Font=Token(FONT_BLACK), TextColor3=Color.rgb(*color), TextXAlignment=Token(align), ZIndex=Int(2),
                attributes={"TextKey": key} if key else {})


def _gui(key, title):
    rows = []
    for k in range(ROWS):
        medal = MEDALS[k] if k < len(MEDALS) else SOFT
        rows.append(Inst("Frame", f"Row{k + 1}", Position=UDim2(0.03, 0, 0.155 + 0.083 * k, 0), Size=UDim2(0.94, 0, 0.075, 0),
                         BackgroundColor3=Color.rgb(*ROW), BorderSizePixel=Int(0), Visible=False, children=[
                             Inst("UICorner", "Corner"),
                             _label("Place", 0.01, 0.06, 0.11, 0.88, medal),
                             _label("PlayerName", 0.14, 0.06, 0.56, 0.88, WHITE, align=0),
                             _label("Value", 0.71, 0.06, 0.27, 0.88, MONEY, align=1)]))
    return Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=PPS, LightInfluence=0.0,
                AutoLocalize=False, MaxDistance=220.0, ZIndexBehavior=Token(1), children=[
                    _label("Title", 0.03, 0.02, 0.94, 0.12, GOLD, text=title, key=key),
                    _label("Status", 0.08, 0.42, 0.84, 0.1, SOFT, text="Carregando...", key="RANKING_LOADING"), *rows])


def build_board(name, key, title, x, z):
    m = Inst("Model", name)
    ry, s = yaw(x, z), SCALE
    r = math.radians(ry)

    def at(w):  # um ponto do eixo do painel, w para trás (+Z dele)
        return x + w * math.sin(r), z + w * math.cos(r)

    def roll(label, y, color):  # o cilindro do Roblox já nasce deitado no X
        m.add(part(label, (13.8 * s, 2.0 * s, 2.0 * s), CF.angles(x, FLOOR + y * s, z, 0, r, 0), color, shape=CYL, collide=False,
                   CanTouch=False, CanQuery=False))

    roll("RollTop", 12.0, GOLD)
    roll("RollBase", 1.0, BLUE)
    fx, fz = at(-0.1 * s)
    D(m, "Frame", fx, FLOOR + 6.5 * s, fz, 13.0 * s, 9.4 * s, 0.6 * s, GOLD, ry=ry, exact=True)
    gx, gz = at(-0.55 * s)
    screen = D(m, "Screen", gx, FLOOR + 6.5 * s, gz, 12.0 * s, 9.0 * s, 0.2 * s, NAVY, ry=ry, exact=True, shadow=False)
    screen.add(_gui(key, title))
    ghost = anchor(m, "PainelRanking", x, FLOOR, z, ry=ry, scale=s)
    if name == "Board_Now":
        ghost.add(Inst("Attachment", "Statue", CFrame=CF(0, STATUE_Y * s, 0)))
    hitbox(m, x, FLOOR + 6.5 * s, z, 14.0 * s, 13.0 * s, 2.0 * s, ry=ry)
    return m


def build():
    folder = Inst("Folder", "Ranking")
    for board in BOARDS:
        folder.add(build_board(*board))
    return folder
