"""
Museu do Sol: o golpe grande do Deserto, no terreno vazio em frente ao Posto (docs/superpowers/plans/2026-12-22-avenida-museu.md).

Fica na pasta Workspace.BigHeists, e não em Workspace.Shops: o estoque, a porta de vidro, os seguranças e as vitrines das lojas não
mexem nele. O Model MuseuSol tem:
  Shell       a âncora do modelo MuseuPredio (art/blender/Museu.py), com as Hitboxes dos pilares, das soleiras e da caixa; de noite as
              letras do nome acendem (NightGlow). A versão em blocos por baixo: os pilares, a faixa e o pedestal
  NomeIngles  a âncora das letras em inglês, no lugar das do prédio para quem lê em inglês (nomes_ingles.py)
  Relic       a âncora do modelo MuseuReliquia, em cima do pedestal, girando (Spin)
  Hall        o piso, as três paredes, o forro e os dois vidros: ficam à vista também com o modelo (ele não tem parede lisa)
  Register    o pedestal (invisível, colide): o servidor põe o prompt nele (Game/Museum), com o mesmo nome do caixa das lojas
  Alarm       a luz do alarme, apagada; FrontDoor/Center, o ponto da calçada para onde a polícia corre
Tudo no frame do prédio: (u, y, w) com a origem na calçada, em (x, 0, z), u = X do mundo e w = +Z, para a rua. Nada aqui sorteia.
"""
import common
import decor
import nomes_ingles
from rbxlx import Color, Inst, Token
from swap import anchor, hitbox

ID, ZONE = "MuseuSol", 3
X, Z = 680.0, -43.0  # a origem do prédio
BUILDING, RELIC = "MuseuPredio", "MuseuReliquia"
RELIC_AT = (0.0, 7.95, -9.0)
RELIC_RPM = 6
STONE, FLOOR_COLOR, NIGHT_BLUE, GOLD, GLASS = (242, 227, 198), (233, 220, 192), (18, 35, 58), (255, 194, 58), (190, 225, 240)
PILLARS = (-21.2, -13.6, -6.6, 6.6, 13.6, 21.2)
PEDESTAL = (0.0, 3.0, -9.0, 3.6, 5.3, 3.6)
#   nome, centro (u, y, w), tamanho, cor: o que se vê e colide
HALL = [
    ("Floor", (0.0, 0.14, -9.9), (48.0, 0.28, 26.8), FLOOR_COLOR),
    ("BackWall", (0.0, 8.7, -23.0), (44.0, 17.0, 1.0), STONE),
    ("WallL", (-22.0, 8.05, -11.0), (1.0, 15.9, 23.0), STONE),
    ("WallR", (22.0, 8.05, -11.0), (1.0, 15.9, 23.0), STONE),
    ("Ceiling", (0.0, 16.0, -10.0), (46.0, 1.1, 26.0), NIGHT_BLUE),
]
PANES = [(k * 14.25, 7.0, -2.4, 14.7, 9.0, 0.3) for k in (-1, 1)]
#   o que o modelo mostra e só a Hitbox segura: os pilares, as soleiras dos vidros e a caixa de madeira do salão
SOLIDS = [(u, 6.2, 0.35, 2.9, 12.2, 3.0) for u in PILLARS] + [(k * 14.25, 1.35, -2.45, 14.7, 2.5, 1.0) for k in (-1, 1)] + [
    (-14.6, 1.75, -17.6, 5.6, 3.1, 3.9)]
ALARM = (18.5, 17.6, -1.0)
DOOR = (0.0, 3.0, 4.0)  # a frente dela olha a rua: o policial para 4 studs adiante, na calçada
WARM = (255, 214, 150)


def footprint():
    """(cx, cz, largura, profundidade) do prédio no chão, com a marquise de fora (ela passa por cima da calçada)."""
    return X, Z - 10.5, 48.0, 28.0


def _at(c):
    return X + c[0], c[1], Z + c[2]


def build():
    folder = Inst("Folder", "BigHeists")
    museum = Inst("Model", ID, attributes={"ShopId": ID, "Zone": ZONE})
    folder.add(museum)

    hall = Inst("Model", "Hall")
    museum.add(hall)
    for name, c, size, color in HALL:
        common.pbox(hall, name, *_at(c), *size, color)
    for u, y, w, *size in PANES:
        common.pbox(hall, "Pane", *_at((u, y, w)), *size, GLASS, "Glass", transparency=0.75)

    shell = Inst("Model", "Shell")
    museum.add(shell)
    look = dict(exact=True, shadow=False)
    for u in PILLARS:
        decor.C(shell, "Pillar", *_at((u, 6.2, 0.35)), 12.0, 2.4, STONE, **look)
    decor.D(shell, "Band", *_at((0.0, 13.6, 0.35)), 46.0, 2.6, 2.6, GOLD, **look)
    u, y, w, *size = PEDESTAL
    decor.D(shell, "Pedestal", *_at((u, y, w)), size[0] - 0.2, size[1] - 0.2, size[2] - 0.2, STONE, **look)
    for u, y, w, *size in SOLIDS:
        hitbox(shell, *_at((u, y, w)), *size)
    anchor(shell, BUILDING, X, 0.0, Z)
    shell.attributes["NightGlow"] = "Letra"
    shell.attributes["NightSign"] = True  # o nome acende sempre à noite (as janelas do mapa entram num sorteio)
    nomes_ingles.build(museum, "Museu", (X, 0.0, Z))  # o nome para quem lê em inglês

    relic = Inst("Model", "Relic")
    museum.add(relic)
    rx, ry, rz = _at(RELIC_AT)
    decor.B(relic, "Sun", rx, ry, rz, 2.4, GOLD, "Metal", **look)
    anchor(relic, RELIC, rx, ry, rz, parts={"Sol": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))})
    relic.attributes["Spin"] = f"Sol:{RELIC_RPM}"

    u, y, w, *size = PEDESTAL
    register = common.pbox(museum, "Register", *_at((u, y, w)), *size, STONE, transparency=1, CanTouch=False)
    register.attributes["ShopId"] = ID

    beacon = common.pbox(museum, "Alarm", *_at(ALARM), 2.0, 2.0, 2.0, (150, 30, 30), collide=False, CanTouch=False, CanQuery=False, shape=common.BALL)
    common.alarm_base(museum, "Alarm")
    beacon.add(Inst("PointLight", "Light", Color=Color.rgb(255, 40, 40), Range=60.0, Brightness=4.0, Enabled=False))
    door = Inst("Model", "FrontDoor")
    museum.add(door)
    common.ghost(door, "Center", *_at(DOOR), 1.0, 1.0, 1.0, ry=180)

    rooms = Inst("Folder", "Rooms")  # quem está aqui dentro vê a borda vermelha da tela durante o alarme (ShopAlarmEdge)
    museum.add(rooms)
    common.ghost(rooms, "SalesFloor", *_at((0.0, 7.8, -12.5)), 43.0, 15.0, 20.0)

    lamps = Inst("Folder", "Lights")
    museum.add(lamps)
    spot = common.ghost(lamps, "RelicLamp", *_at((0.0, 14.8, -9.0)), 0.4, 0.4, 0.4, CastShadow=False)
    spot.add(Inst("SpotLight", "Light", Color=Color.rgb(255, 224, 168), Range=16.0, Angle=55.0, Brightness=2.4, Face=Token(4), Shadows=False))
    for at, rng, bright in (((0.0, 12.5, -14.0), 24.0, 1.1), ((0.0, 9.4, 4.6), 16.0, 1.1)):
        decor.light(common.ghost(lamps, "HallLamp", *_at(at), 0.4, 0.4, 0.4, CastShadow=False), WARM, rng, bright)
    return folder
