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
                 para quem passa na travessa, os fios de lâmpada, o vapor da grelha, as paredes lisas do Arcade vestidas (Beco.py), o mural do
                 mico com a lâmpada de verdade na mão, as duas janelas de tijolo de vidro acesas por dentro e o gato do espetinho em cima
                 do ar-condicionado.
  warnings()     o cavalete de piso molhado, com o policial de pernas para o ar, do lado das duas poças mais perto da avenida.
Imagem ainda sem ID: o chão usa a pedra em ondas da Praia tingida, o reflexo e a poça usam a luz redonda dos postes, o mural é só a lua
rosa e o tijolo de vidro é uma chapa acesa. Modelo ainda sem ID: ficam os blocos. Nada fica invisível e nada muda de lugar quando o ID chega.

Roda no fim do build_world, com a zona montada: tira, muda de lugar e pinta o que já está lá, e não sorteia com o RNG do mapa.
As origens são as constantes daqui de cima, uma por peça, na planta de agora (a rua larga, estica.py); o reflexo sai do lugar de cada prédio.
"""
import common
import decor
import props
import small_shops
import travessas
import world
from common import CF, RNG, box, reseed
from decor import frame
from rbxlx import Color, Color8, Content, Inst, Token, UDim2, V3
from swap import anchor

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
ALLEY = (834.8, 67.0, 180.0)  # o pé da parede dos fundos do Arcade, olhando para o beco: a origem do BecoArcade
SIGNS = ((794.2, 43.4, 24.0), (921.6, 43.2, -20.0))  # os cavaletes de piso molhado, cada um na beira de uma poça
LIGHTS = (  # (de, até, o quanto o fio cai): por cima da barraquinha e, em zigue-zague, corredor adentro
    ((852.3, 12.6, 67.2), (839.2, 12.8, 92.6), 1.0), ((852.3, 12.6, 67.2), (839.2, 12.2, 74.6), 0.55), ((839.2, 12.2, 74.6), (817.4, 12.4, 67.6), 0.9),
)
WALL_GLOWS = (  # a luz que sai de lado das lojas: (x, z, giro, largura, comprimento, cor, força)
    (852.9, 48.0, -90.0, 7.0, 9.4, (255, 190, 104), 0.62),
    (816.7, 56.0, 90.0, 7.0, 13.0, (255, 190, 104), 0.62),
    (910.9, -68.0, 90.0, 62.0, 13.0, (255, 92, 180), 0.7),
    (849.0, 67.5, 180.0, 4.6, 7.6, (255, 190, 104), 0.72),  # a lâmpada do mural
    (854.9, 81.0, -90.0, 7.6, 7.4, (255, 98, 180), 0.62),  # a barraquinha do beco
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

# ------------------------------------------------------------------ o beco (Beco.py), de frente para a parede dos fundos: u para a direita, v para
# cima, w para fora
BULB = (14.22, 7.03, 0.72)  # a lâmpada de verdade, na mão do mico do mural
GRATE = (22.6, 4.4)  # (u, w): de onde sai o vapor
MURAL = dict(image="mural_beco", at=(11.4, 6.7), size=(11.6, 9.0625), tint=(236, 226, 240), pps=60.0)  # o tom: tinta na parede, não tela acesa
MOON = (-0.9, -0.02, 7.6, (236, 112, 184))  # sem o ID do mural: a lua rosa dele (du, dv, diâmetro, cor)
LAMP = dict(color=(255, 200, 120), Angle=130.0, Range=16.0, Brightness=1.6)
# as duas janelas de tijolo de vidro do corredor (a moldura é do BecoArcade), acesas por dentro; na frente de cada uma, no alto, a luz morna
# do varal (light: o ponto na frente da peça, cor, alcance, brilho). bare: a cor do vidro sem o ID
GLASS = dict(image="vidro_beco", at=((0.75, 7.7), (-14.2, 7.7)), size=(4.4, 2.2), pps=90.0, bare=(118, 58, 150),
             light=((0.0, 2.2, -3.0), (255, 204, 140), 15.0, 1.5))
# o gato, no meio do tampo do ar-condicionado (`up` acima do pé do aparelho); light: a luz que o mostra a quem passa na avenida
CAT = dict(up=4.1, out=1.2, tail=((2.55, 0.42, -0.5), (0.0, 0.0, 1.0)), sway=9, light=((-0.6, -3.4, -4.2), (255, 204, 150), 15.0, 1.8))
KIT = dict(skirt=(56, 42, 122), trim=(134, 104, 220), pipe=(206, 84, 168), steel=(104, 100, 134), lamp=(255, 206, 112),
           fur=(250, 148, 52), sign=(255, 204, 52))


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
    """Até onde o reflexo da fachada corre: a calçada ou o que estiver na frente (outro prédio, os fundos do Arcade ou de uma lojinha)."""
    foot, ends = abs(t["front"]), [SIDEWALK_END]
    for o in towers:
        if o["side"] == t["side"] and abs(o["cx"] - t["cx"]) < (o["w"] + t["w"]) / 2 - 3.0 and abs(o["cz"]) < foot:
            ends.append(abs(o["cz"]) + o["d"] / 2)
    if ALLEY[1] * t["side"] > 0 and abs(ALLEY[0] - t["cx"]) < 18.0 + t["w"] / 2 - 3.0 and abs(ALLEY[1]) < foot:
        ends.append(abs(ALLEY[1]))
    for sid, spec in small_shops.SHOPS.items():  # os fundos da lojinha que entrou no lugar do prédio da frente (a de tênis, 27/12)
        back = small_shops.EDGE + small_shops.DEPTH
        if spec["zone"] == ZONE and spec["side"] == t["side"] and abs(small_shops.center_x(sid) - t["cx"]) < (small_shops.W + t["w"]) / 2 - 3.0 and back < foot:
            ends.append(back)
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

def _wall_at(u, v, w):
    """Um ponto da parede dos fundos do Arcade (u para a direita de quem olha, v para cima, w para fora), no mundo."""
    x, z = frame(*ALLEY)(-u, -w)
    return x, v, z


def _plain(parent, name, at, size, color, ry=ALLEY[2]):
    """Um bloco da versão sem modelo: não colide."""
    return decor.D(parent, name, *at, *size, color, ry=ry, exact=True, shadow=False)


def arcade_walls(out):
    """O BecoArcade: o rodapé, os pilares, a moldura, o cano, a lâmpada, as patas do gato e a grelha; por baixo, os blocos. Tudo do lado de
    fora da parede da loja (test_smallshops_map.py mede)."""
    (hw, hd), top = (small_shops.W / 2, small_shops.DEPTH - 0.7), small_shops.H - small_shops.T + small_shops.Y0
    m = Inst("Model", "BecoParede")
    for name, v, h, d, color in (("Rodape", 1.0, 1.86, 0.42, KIT["skirt"]), ("Moldura", top - 0.42, 0.6, 0.36, KIT["trim"])):
        out_by = common.GAP + d
        _plain(m, name, _wall_at(out_by / 2, v, out_by - d / 2), (2 * hw + out_by, h, d), color)  # a dos fundos passa da esquina
        _plain(m, name, _wall_at(hw + out_by - d / 2, v, -hd / 2), (d, h, hd), color)
    x, _, z = _wall_at(-7.2, 0, 0.56)
    decor.C(m, "Cano", x, 5.9, z, 11.4, 0.76, KIT["pipe"], exact=True, shadow=False)
    decor.B(m, "Lampada", *_wall_at(*BULB), 0.95, KIT["lamp"], "Neon", exact=True)
    x, _, z = _wall_at(GRATE[0], 0, GRATE[1])
    _plain(m, "Grelha", (x, 0.13, z), (3.6, 0.14, 3.6), KIT["steel"])
    anchor(m, "BecoArcade", ALLEY[0], FLOOR_Y, ALLEY[1], ry=ALLEY[2])
    out.add(m)


def _picture(out, name, at, look, url, tint=(255, 255, 255)):
    """Uma folha invisível encostada na parede dos fundos do Arcade, com a imagem `url`; sem ela, o bloco aceso da cor look["bare"] (se tem)."""
    bare = look.get("bare") if not url else None
    p = box(name, *_wall_at(*at, common.GAP + 0.04), *look["size"], 0.08, bare or (255, 255, 255), "Neon" if bare else "SmoothPlastic", ry=ALLEY[2],
            transparency=0 if bare else 1, collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
    if url:
        label = Inst("ImageLabel", "Imagem", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Image=Content(url), ImageColor3=Color.rgb(*tint))
        p.add(Inst("SurfaceGui", "Gui", Face=Token(decor.FACE_FRONT), SizingMode=Token(1), PixelsPerStud=look["pps"], LightInfluence=0.0, AutoLocalize=False,
                   MaxDistance=SHEET["distance"], attributes={"Shine": True}, children=[label]))
    out.add(p)
    return p


def _glow(part, look):
    """Uma luz sem peça: num Attachment de `part`, no ponto dado no frame dela."""
    at, color, far, bright = look
    part.add(decor.light(Inst("Attachment", "Luz", CFrame=CF(*at)), color, far, bright))


def mural(out, ids):
    """O mural é tinta: uma folha com a imagem encostada na parede; a luz da lâmpada sai dela para o beco."""
    url = ids.get(MURAL["image"])
    p = _picture(out, "BecoMural", MURAL["at"], MURAL, url, MURAL["tint"])
    p.add(Inst("SpotLight", "Light", Face=Token(decor.FACE_FRONT), Color=Color.rgb(*LAMP["color"]), Shadows=False,
               **{k: LAMP[k] for k in ("Angle", "Range", "Brightness")}))
    if not url:
        du, dv, d, color = MOON
        x, y, z = _wall_at(MURAL["at"][0] + du, MURAL["at"][1] + dv, 0.1)
        decor.C(out, "BecoLua", x, y, z, 0.1, d, color, axis="z", exact=True, shadow=False)


def glass(out, ids):
    for at in GLASS["at"]:
        _glow(_picture(out, "BecoVidro", at, GLASS, ids.get(GLASS["image"])), GLASS["light"])


def bandit_cat(out):
    """O gato em cima do ar-condicionado do lado do Arcade: ele fica onde o aparelho está (small_shops.SIDES)."""
    shop, k = "Arcade", 1
    d, y = next((d, y) for kind, d, y in small_shops.SIDES[k] if kind == "ArCondicionado")
    turn = -90.0 * k * small_shops.SHOPS[shop]["side"]
    x, y, z = small_shops._at(shop, k * small_shops.W / 2, y + CAT["up"], d)
    L = frame(*frame(x, z, turn)(0, -CAT["out"]), turn)
    m = Inst("Model", "GatoDoBeco")
    for name, u, v, w, size in (("Corpo", 0.5, 0.7, 0.0, (3.6, 1.3, 1.6)), ("Cabeca", -1.3, 1.25, -0.5, (1.7, 1.5, 1.4))):
        bx, bz = L(u, w)
        _plain(m, name, (bx, y + v, bz), size, KIT["fur"], turn)
    ax, az = L(0, 0)
    _glow(anchor(m, "GatoBandido", ax, y, az, ry=turn, parts={"Rabo": CAT["tail"]}), CAT["light"])
    m.attributes["Sway"] = f"Rabo:{CAT['sway']}"
    out.add(m)


def warnings(out):
    for x, z, turn in SIGNS:
        m = Inst("Model", "PisoMolhado")
        _plain(m, "Placa", (x, FLOOR_Y + 1.7, z), (2.1, 3.2, 0.5), KIT["sign"], turn)
        anchor(m, "PlacaMolhado", x, FLOOR_Y + 0.05, z, ry=turn)
        out.add(m)


def alley(out, zone, ids):
    # as quatro barraquinhas iguais viram duas, uma de cada lado da avenida: a daqui (a cor é a do quarteirão, paint) no lugar das duas da
    # calçada do Arcade, e do outro lado sai a que ficou colada no ponto de ônibus, na boca da travessa
    stalls = _group(zone, "FoodStall")
    keep = max((h for h in stalls if _spot(h)[2] < 0), key=lambda h: abs(_spot(h)[0] - STALL[0]))
    for h in stalls:
        if h is not keep:
            _remove(zone, h)
    props.food_stall(zone, *STALL, BLOCKS["rosa"]["neon"])
    for a, b, sag in LIGHTS:
        props.string_lights(out, a, b, BULBS, sag=sag, bulbs=4)
    arcade_walls(out)
    mural(out, ids)
    glass(out, ids)
    bandit_cat(out)
    x, _, z = _wall_at(GRATE[0], 0, GRATE[1])
    steam = common.ghost(out, "BecoVapor", x, FLOOR_Y + 0.24, z, 1.6, 0.04, 1.6, CastShadow=False)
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
        alley(out, zone, ids)
        warnings(out)
        paint(zone)
        reflections(out, zone, ids)
        puddles(out, ids)
        m.add(out)
        return out, gone
    finally:
        RNG.setstate(state)
