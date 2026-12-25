"""
O chão molhado da Cidade Neon (zona 4; 25/12). O dono: "chão molhado refletindo as luzes e menos letreiros brigando entre si".
  floor()        o calçadão atrás da calçada, dos dois lados: pedrinha azul-arroxeada em leque (art/checker/chao_neon.png) no lugar
                 do xadrez quase preto. É a mesma peça Checker_neon de antes, com outra imagem.
  calm()         menos letreiro: no máximo um forte por fachada, e os postinhos, as placas e os caixotes soltos saem. Os três
                 hologramas vão cada um para o quarteirão da cor dele, num prédio que não tem outro letreiro.
  paint()        cada quarteirão com a cor dele (BLOCKS): rosa e âmbar do lado do Arcade, ciano do lado da loja de eletrônicos.
  reflections()  o reflexo das luzes: uma folha invisível deitada no chão na frente de cada fachada, com faixas finas e compridas na
                 cor do letreiro dela, que somem para o lado da rua (a imagem é branca, a tela tinge).
  puddles()      as poças grandes, com a cidade e o céu rosa dentro. O Game/Puddles lê a peça PocaNeon (o lugar, o giro e o atributo
                 Water, os meios-eixos da água): é nela que o policial escorrega.
  alley()        o beco atrás do Arcade, na esquina do Beco do Apagão (a travessa da zona, travessas.py): a barraquinha que estava na calçada, virada
                 para quem passa na travessa, os fios de lâmpada e o vapor do bueiro.
Imagem ainda sem ID: o chão usa a pedra em ondas da Praia tingida, e o reflexo e a poça usam a luz redonda dos postes. Nada fica
invisível e nada muda de lugar quando o ID chega.

Roda no fim do build_world, com a zona montada: tira, muda de lugar e pinta o que já está lá, e não sorteia com o RNG do mapa.
As origens são as constantes daqui de cima, uma por peça, na planta de agora (a rua larga, estica.py); o reflexo sai do lugar de cada prédio.
"""
import common
import props
import travessas
import world
from common import CF, RNG, box, reseed
from decor import frame
from rbxlx import Color, Color8, Content, Inst, Token, UDim2, V3

ZONE = 4
SEED = 1225
FLOOR_Y = 0.0  # o topo do calçadão (a peça Checker_neon)

# ------------------------------------------------------------------ as origens: (x, z) ou (x, z, giro)
SPLIT = travessas.TRAVESSAS[ZONE]["x"]  # do lado do Arcade: até a travessa o quarteirão rosa, dali em diante o âmbar
PUDDLES = (  # logo atrás da calçada, por onde se foge da rua; uma no asfalto de cada braço da travessa, longe da boca; e uma atrás do beco
    (802.0, 46.5, 10.0), (877.0, 57.0, 4.0), (914.0, 47.0, -8.0), (945.0, 47.0, 12.0), (850.0, 98.0, -8.0),
    (772.5, -48.0, -14.0), (810.0, -47.0, 12.0), (877.0, -59.0, -6.0),
)
STALL = (852.0, 81.0, -90.0)  # a barraquinha do beco (a da calçada mais perto dele muda para cá), virada para a travessa
ALLEY = (834.8, 67.0, 180.0)  # o pé da parede dos fundos do Arcade, olhando para o beco
STEAM = (857.4, 71.4)
LIGHTS = (((852.3, 12.6, 67.2), (839.2, 12.2, 74.6), 1), ((852.3, 12.6, 67.2), (839.2, 12.8, 92.6), 2))  # (de, até, trechos)
WALL_GLOWS = (  # a luz que sai de lado das lojas: (x, z, giro, largura, comprimento, cor, força)
    (852.9, 48.0, -90.0, 7.0, 9.4, (255, 190, 104), 0.62),
    (816.7, 56.0, 90.0, 7.0, 13.0, (255, 190, 104), 0.62),
    (910.9, -68.0, 90.0, 62.0, 13.0, (255, 92, 180), 0.7),
)

# ------------------------------------------------------------------ as cores: três e um destaque por quarteirão
BLOCKS = {  # glass: a janela é Neon no modelo, então a cor dela é escura (clara, ela estoura e lava a cena)
    "rosa": dict(neon=(255, 98, 180), second=(150, 92, 240), glass=(92, 44, 88), wall=(58, 42, 86), roof=(76, 58, 108),
                 board=(120, 48, 128)),
    "ambar": dict(neon=(255, 170, 56), second=(240, 104, 84), glass=(98, 62, 38), wall=(66, 46, 80), roof=(86, 62, 98),
                  board=(136, 60, 84)),
    "ciano": dict(neon=(46, 230, 214), second=(70, 128, 240), glass=(34, 72, 104), wall=(38, 48, 92), roof=(54, 68, 118),
                  board=(28, 84, 140)),
}
# qual cor do quarteirão vai em cada rótulo do modelo e em cada peça em blocos
ROLES = {
    "NeonTower": dict(Parede="wall", Telhado="roof", Janela="glass", Faixa="neon", Quina="second"),
    "NeonScreen": dict(Neon="neon"),
    "NeonLetreiro": dict(Neon="neon"),
    "Outdoor": dict(Tela="board", Neon="neon"),
    "FoodStall": dict(Toldo="neon", Neon="neon"),
}
BLOCK_PARTS = {
    "Tower": "wall", "TowerSlab": "roof", "TowerMullion": "roof", "RoofBox": "roof", "TowerWindows": "glass", "TowerNeonBand": "neon",
    "RoofSign": "neon", "CornerNeon": "second", "ScreenNeon": "neon", "BladeNeon": "neon", "Billboard": "board", "BillboardNeon": "neon",
    "StallRoof": "neon", "StallLantern": "neon",
}
SIGN_TEXT = ("BladeSign", "StallSign")  # as letras destes são da cor do neon
LOOSE = ("NeonSignPost", "NeonSign", "Crate")
HOLO_BLOCK = {1: "ciano", 2: "ambar", 3: "rosa"}  # cada holograma é de uma cor só (neon.HOLO): ele mora no quarteirão dela
FRONT_ROW = 133.0  # |z| da fachada até onde vai a fileira da frente
IN_FRONT = 15.0  # outdoor a menos disto da fachada de um prédio com letreiro disputa com ele: sai

# ------------------------------------------------------------------ o chão e as folhas de luz
STONE = dict(image="chao_neon", tile=(16.0, 16.0), color=(104, 94, 164), reflect=0.06)
SPARE = dict(image="calcadao_ondas", tile=(10.0, 5.0), tint=(176, 160, 236), alpha=0.55)  # sem o ID da pedra: a onda da Praia, tingida
SPARE_GLOW = "poca_luz"  # sem o ID dos reflexos e da poça: a luz redonda dos postes
PUDDLE = dict(image="poca_neon", size=(13.4, 9.2), water=(0.40, 0.39), y=0.06, pps=40.0)
# as faixas: a força de cada uma e a largura (em studs; a da fachada é a do prédio, a do telão é a parte da largura dele)
SHINE = dict(y=0.12, reach=36.0, least=5.0, pps=10.0, front=0.70, screen=(0.85, 0.36), blade=(0.85, 5.5), corner=(0.60, 4.4))
SHEET = dict(thick=0.02, distance=260.0)
SIDEWALK_END = world.WALK1 + 0.35  # |z| onde o calçadão começa
LEDGE = 0.7  # quanto as lajes do prédio saem da parede: a luz nasce no pé delas
BULBS = ((255, 214, 128), (255, 150, 196))


def _walk(inst):
    yield inst
    for child in inst.children:
        yield from _walk(child)


def _same(a, b):
    return all(abs(p - q) < 1e-6 for p, q in zip(a, b))


def _box_of(name, point):
    return next(i for i, row in enumerate(common.BOXES) if row[0] == name and _same(row[1], point))


def _anchor_row(point):
    return next(i for i, row in enumerate(common.ANCHORS) if _same(row[1], point))


def _remove(group, inst):
    """Tira `inst` do mapa e das contas do gerador (common.BOXES e common.ANCHORS)."""
    group.children.remove(inst)
    for p in _walk(inst):
        if "CFrame" in p.props:
            at = p.props["CFrame"].p
            common.BOXES.pop(_box_of(p.name, at))
            if p.name == "Anchor":
                common.ANCHORS.pop(_anchor_row(at))


def _move(inst, dx, dy, dz):
    """Muda `inst` de lugar, com tudo o que tem dentro, também nas contas do gerador."""
    for p in _walk(inst):
        if "CFrame" not in p.props:
            continue
        old = p.props["CFrame"]
        new = (old.p[0] + dx, old.p[1] + dy, old.p[2] + dz)
        i = _box_of(p.name, old.p)
        common.BOXES[i] = (common.BOXES[i][0], new, *common.BOXES[i][2:])
        if p.name == "Anchor":
            i = _anchor_row(old.p)
            common.ANCHORS[i] = (common.ANCHORS[i][0], new, *common.ANCHORS[i][2:])
        p.props["CFrame"] = CF(*new, old.r)


def _spot(inst):
    """O ponto de um enfeite: a âncora dele ou, sem âncora, a primeira peça."""
    parts = [p for p in _walk(inst) if "CFrame" in p.props]
    return next((p for p in parts if p.name == "Anchor"), parts[0]).props["CFrame"].p


def _group(zone, name):
    return [c for c in zone.children if c.name == name]


def block_of(x, z):
    return "ciano" if z < 0 else "rosa" if x < SPLIT else "ambar"


def towers_of(zone):
    """Os prédios da zona como estão no mapa: o meio, o lado da pista, o tamanho, onde a fachada encosta no chão e o que ela tem: o
    telão e o letreiro de bandeira (None sem)."""
    out = []
    signs = {name: [(h, _spot(h)) for h in _group(zone, name)] for name in ("NeonScreen", "NeonLetreiro")}
    for hold in _group(zone, "NeonTower"):
        body = next(p for p in hold.children if p.name == "Tower")
        (x, _, z), s = body.props["CFrame"].p, body.props["Size"]
        side = 1 if z > 0 else -1
        t = dict(hold=hold, cx=x, cz=z, side=side, w=s.x, h=s.y, d=s.z, s=hold.attributes.get("Model3DScale", 1.0),
                 ry=0 if side > 0 else 180, front=z - side * s.z / 2, block=block_of(x, z))
        for key, name, out_by in (("screen", "NeonScreen", 2.0), ("blade", "NeonLetreiro", 6.0)):
            t[key] = next((h for h, at in signs[name] if _over(t, at[0]) and abs(at[2] - t["front"]) < out_by), None)
        out.append(t)
    return out


def _over(t, x):
    return abs(x - t["cx"]) < t["w"] / 2


# ------------------------------------------------------------------ 1. o calçadão

def floor(m, ids):
    checker = next(c for c in m.children if c.name == "Checker")
    for p in checker.children:
        if not p.name.startswith("Checker_neon"):
            continue
        p.props["Color"] = Color8(*STONE["color"])
        p.props["Reflectance"] = STONE["reflect"]  # um fio do céu em cima da pedra: molhado
        look = STONE if ids.get(STONE["image"]) else SPARE
        texture = p.children[0]
        if ids.get(look["image"]):
            texture.props.update(Texture=Content(ids[look["image"]]), StudsPerTileU=look["tile"][0], StudsPerTileV=look["tile"][1])
        if look is SPARE:
            texture.props.update(Color3=Color.rgb(*SPARE["tint"]), Transparency=1 - SPARE["alpha"])


# ------------------------------------------------------------------ 2. menos letreiro

def calm(zone):
    """Um letreiro forte por fachada (o telão ganha da placa de bandeira) e nada solto pelo chão. Devolve [(nome, x, z)] do que saiu."""
    gone = []

    def out(inst):
        x, _, z = _spot(inst)
        gone.append((inst.name, x, z))
        _remove(zone, inst)

    for name in LOOSE:
        for inst in _group(zone, name):
            out(inst)
    front = [t for t in towers_of(zone) if abs(t["front"]) < FRONT_ROW]
    for t in front:
        if t["screen"] and t["blade"]:
            out(t["blade"])
            t["blade"] = None
    # os hologramas: um por quarteirão, no telhado de um prédio sem telão (o mais do fundo; a placa dele, se tem, sai)
    for hold in _group(zone, "Hologram"):
        block = HOLO_BLOCK[int(hold.attributes["Model3D"][-1])]
        home = max((t for t in front if t["block"] == block and not t["screen"]), key=lambda t: abs(t["front"]))
        if home["blade"]:
            out(home["blade"])
            home["blade"] = None
        x, y, z = _spot(hold)
        nx, ny, nz, _ = world.roof_spot(home, "holo")
        _move(hold, nx - x, ny - y, nz - z)
    for board in _group(zone, "Outdoor"):
        x, _, z = _spot(board)
        if any(_over(t, x) and 0 < t["side"] * (t["front"] - z) < IN_FRONT and (t["screen"] or t["blade"]) for t in front):
            out(board)
    return gone


# ------------------------------------------------------------------ 3. a cor de cada quarteirão

def paint(zone):
    for hold in zone.children:
        roles = ROLES.get(hold.name)
        if not roles:
            continue
        x, _, z = _spot(hold)
        look = BLOCKS[block_of(x, z)]
        for label, role in roles.items():
            hold.attributes[f"Color_{label}"] = look[role]
        for p in _walk(hold):
            if p.name in BLOCK_PARTS:
                p.props["Color"] = Color8(*look[BLOCK_PARTS[p.name]])
            if p.name in SIGN_TEXT:
                for label in (q for q in _walk(p) if q.cls == "TextLabel"):
                    label.props["TextColor3"] = Color.rgb(*look["neon"])


# ------------------------------------------------------------------ 4. as folhas de luz deitadas no chão

def sheet(parent, name, x, z, turn, width, length, y, pictures, order, pps, attributes=None):
    """Folha invisível deitada no chão com as imagens de `pictures`: (url, lado, começo, largura, comprimento, cor, força), em studs. A
    borda onde a luz nasce fica com o meio em (x, z) e ela corre `length` para a frente (-Z local) de algo girado `turn`; `lado` é o X
    local. A SurfaceGui de cima corre no X pelo +Z da peça e no Y pelo -X dela (medido): por isso a peça gira turn - 90."""
    cx, cz = frame(x, z, turn)(0, -length / 2)
    p = box(name, cx, y - SHEET["thick"] / 2, cz, length, SHEET["thick"], width, (255, 255, 255), ry=turn - 90.0, transparency=1,
            collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
    labels = [Inst("ImageLabel", "Luz", Position=UDim2(0.5 - u / width - wide / width / 2, 0, start / length, 0),
                   Size=UDim2(wide / width, 0, long / length, 0), BackgroundTransparency=1.0, Image=Content(url),
                   ImageColor3=Color.rgb(*color), ImageTransparency=1 - alpha)
              for url, u, start, wide, long, color, alpha in pictures]
    p.add(Inst("SurfaceGui", "Gui", Face=Token(1), SizingMode=Token(1), PixelsPerStud=pps, LightInfluence=0.0, AutoLocalize=False,
               MaxDistance=SHEET["distance"], ZOffset=float(order), attributes={"Shine": True}, children=labels))
    p.attributes.update(attributes or {})
    parent.add(p)
    return p


def _streak(ids, image, u, wide, long, color, alpha):
    """O borrão de uma luz que nasce no pé da parede. Sem o ID dele: a luz redonda dos postes, esticada, com o meio perto da parede."""
    if ids.get(image):
        return [(ids[image], u, 0.0, wide, long, color, alpha)]
    if ids.get(SPARE_GLOW):
        return [(ids[SPARE_GLOW], u, -0.45 * long, wide * 1.15, 1.45 * long, color, alpha * 0.62)]
    return []


def _reach(t, towers):
    """Até onde o reflexo da fachada corre: a calçada ou o que estiver na frente (outro prédio, os fundos do Arcade)."""
    foot, ends = abs(t["front"]), [SIDEWALK_END]
    for o in towers:
        if o["side"] == t["side"] and abs(o["cx"] - t["cx"]) < (o["w"] + t["w"]) / 2 - 3.0 and abs(o["cz"]) < foot:
            ends.append(abs(o["cz"]) + o["d"] / 2)
    if ALLEY[1] * t["side"] > 0 and abs(ALLEY[0] - t["cx"]) < 18.0 + t["w"] / 2 - 3.0 and abs(ALLEY[1]) < foot:
        ends.append(abs(ALLEY[1]))
    return min(SHINE["reach"], foot - LEDGE - max(ends))


def reflections(out, zone, ids):
    towers = towers_of(zone)
    for t in towers:
        long = _reach(t, towers)
        if abs(t["front"]) > FRONT_ROW or long < SHINE["least"]:
            continue
        look = BLOCKS[t["block"]]
        pictures = _streak(ids, "reflexo_faixas", 0.0, t["w"] * 0.94, long, look["neon"], SHINE["front"])
        alpha, wide = SHINE["corner"]
        pictures += _streak(ids, "reflexo_neon", -(t["w"] / 2 - 0.4), wide, long, look["second"], alpha)
        for key in ("screen", "blade"):
            if t[key]:
                alpha, wide = SHINE[key]
                u = t["side"] * (_spot(t[key])[0] - t["cx"])
                pictures += _streak(ids, "reflexo_neon", u, wide * (t["w"] if key == "screen" else 1.0), long, look["neon"], alpha)
        if pictures:
            x, z = frame(t["cx"], t["front"], t["ry"])(0, -LEDGE)
            sheet(out, "Reflexo", x, z, t["ry"], t["w"] + 5.0, long, FLOOR_Y + SHINE["y"], pictures, 1, SHINE["pps"])
    for x, z, turn, wide, long, color, alpha in WALL_GLOWS:
        pictures = _streak(ids, "reflexo_faixas" if wide > 20 else "reflexo_neon", 0.0, wide, long, color, alpha)
        if pictures:
            sheet(out, "Reflexo", x, z, turn, wide, long, FLOOR_Y + SHINE["y"], pictures, 1, SHINE["pps"])


def ground_y(x):
    """O topo do chão onde uma poça mora: o asfalto da travessa ou o calçadão."""
    return travessas.ROAD if abs(x - travessas.TRAVESSAS[ZONE]["x"]) < travessas.HALF else FLOOR_Y


def puddles(out, ids):
    """As poças grandes: a peça PocaNeon é a folha da imagem e o que o servidor lê (Water = os meios-eixos da água, no X e no Z dela)."""
    w, d = PUDDLE["size"]
    for x, z, turn in PUDDLES:
        if ids.get(PUDDLE["image"]):
            pictures = [(ids[PUDDLE["image"]], 0.0, 0.0, w, d, (255, 255, 255), 1.0)]
        elif ids.get(SPARE_GLOW):
            pictures = [(ids[SPARE_GLOW], 0.0, 0.0, w, d, (255, 150, 214), 0.85),
                        (ids[SPARE_GLOW], 0.6, 0.35 * d, w * 0.8, d * 0.6, (150, 104, 232), 0.7)]
        else:
            pictures = []
        # os prédios de dentro da poça ficam do lado dos prédios de verdade: a borda de cima da imagem é a de longe da rua
        ry = turn + (0.0 if z > 0 else 180.0)
        sx, sz = frame(x, z, ry)(0, d / 2)
        sheet(out, "PocaNeon", sx, sz, ry, w, d, ground_y(x) + PUDDLE["y"], pictures, 0, PUDDLE["pps"],
              dict(Zone=ZONE, Water=V3(d * PUDDLE["water"][1], 0.0, w * PUDDLE["water"][0])))


# ------------------------------------------------------------------ 5. o beco

def alley(out, zone):
    # a barraquinha: a da calçada mais perto do beco, do mesmo lado, sai de lá e entra aqui (a cor é a do quarteirão, paint)
    old = min((h for h in _group(zone, "FoodStall") if _spot(h)[2] > 0), key=lambda h: abs(_spot(h)[0] - STALL[0]))
    _remove(zone, old)
    props.food_stall(zone, *STALL, BLOCKS["rosa"]["neon"])
    for a, b, runs in LIGHTS:
        props.string_lights(out, a, b, BULBS, sag=1.7, bulbs=4 * runs)
    steam = common.ghost(out, "BecoVapor", STEAM[0], FLOOR_Y + 0.06, STEAM[1], 1.6, 0.04, 1.6, CastShadow=False)
    steam.attributes["Steam"] = True


def build(m, asset_ids=None):
    """Monta tudo na zona já pronta. Devolve (o Model NeonChao, a lista do que saiu); o RNG do mapa sai como entrou."""
    ids = asset_ids or {}
    zone = next(c for c in m.children if c.name == f"Zone{ZONE}Decor")
    state = RNG.getstate()
    reseed(SEED)
    try:
        out = Inst("Model", "NeonChao", attributes={"Zone": ZONE})
        floor(m, ids)
        gone = calm(zone)
        alley(out, zone)
        paint(zone)
        reflections(out, zone, ids)
        puddles(out, ids)
        m.add(out)
        return out, gone
    finally:
        RNG.setstate(state)
