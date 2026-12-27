"""
A rua de cada zona e a noite (24/12, pedidos do dono: "cada zona com a sua rua", "a noite mais viva", "para não ficar muita coisa
no mapa", "nada genérico"): as medidas e as cores num lugar só, para o gerador (world.build_avenue, world.build_street e o build()
daqui), o desenho (art/blender/RuaZonas.py, art/checker/calcadas.py) e os testes. A Cidade Neon (zona 4) já tem a rua dela: não muda.

A cara de cada zona vem primeiro do CHÃO e da COR (GROUND): a calçada, o asfalto, o meio-fio e o poste, que trocam o que já existia
sem somar peça. Depois vêm poucas peças grandes, no lugar das miúdas que saíram (OUT: lixeiras, vasos e hidrantes; no Bairro Nobre, a
balaustrada inteira):
  Bairro (1)        calçada de caquinho, poste de concreto com a gambiarra e o pé pintado da Copa; árvore redonda, um varal de
                    bandeirinhas de São João, o orelhão e a roupa no varal
  Praia (2)         calçadão de ondas, poste de bambu; coqueiro, um varal de luz e o chinelo perdido (a rua é a Rua do Chinelo)
  Deserto (3)       asfalto queimado com a areia entrando, poste de tronco com lampião; cacto e o cacto que aluga sombra
  Bairro Nobre (5)  calçada de pedra clara com losango dourado, poste dourado de globo; canteiro no pé das palmeiras, dois varais de
                    luz e o vira-lata caramelo de ouro
  Financeiro (6)    calçada de pedra clara, poste de moeda com o braço de rabo de porco; o resto do bairro está no financeiro.py
As medidas da rua (a pista, o meio-fio, as duas faixas da calçada e as travessas) estão no travessas.py. O que sai sorteia o mesmo
(decor.skipped) e o que entra não sorteia, vem depois de tudo e fica fora da calçada (menos o orelhão, no lugar de um hidrante) e da
boca das ruazinhas.

A noite: as lâmpadas da bandeirinha e dos varais, a placa das lojas acesa inteira (SHOP_BOARD), a janela lateral das lojas (WINDOW) e
uma poça de luz embaixo de cada poste (POOL: uma imagem, sem PointLight nova), mais a lua grande e as estrelas (SKY) e uns vagalumes no
Bairro no lugar das folhas (Config.Weather.Night). Quem acende e apaga é a tela de cada jogador (StarterPlayerScripts/NightLights e
Weather).
"""
import math

STREET_TRIS = 1500  # a regra dos objetos de rua

# O chão de cada zona (o asfalto, o meio-fio e a faixa de serviço estão no travessas.ZONES). line/dash: a faixa da borda e o tracejado do meio.
# walk: a imagem da faixa de andar da calçada (Shared/AssetIds, desenhada em art/checker/calcadas.py), de quantos em quantos studs ela repete
# (ao longo da avenida, para os lados) e a cor da placa quando a imagem não está lá (com o ladrilho de sempre por cima).
WALK_W = 7.05  # a largura da faixa de andar da calçada (travessas.WALK1 - travessas.SPLIT)
PLAIN_TILE = (5.0, 5.0)  # o ladrilho liso (ladrilho_calcada), tingido na cor da placa
GROUND = {
    1: dict(line=(246, 244, 238), dash=(255, 215, 80),
            walk=dict(image="calcada_caquinho", tile=(8.0, 8.0), plain=(214, 128, 104))),
    2: dict(line=(252, 250, 244), dash=(255, 215, 80),
            walk=dict(image="calcadao_ondas", tile=(14.0, WALK_W), plain=(230, 228, 220))),
    3: dict(line=(232, 214, 184), dash=(236, 190, 104),
            walk=dict(image=None, tile=(4.7, 4.7), plain=(230, 186, 136))),
    5: dict(line=(255, 252, 242), dash=(255, 208, 92),
            walk=dict(image="calcada_nobre", tile=(7.0, WALK_W), plain=(248, 240, 224))),
    6: dict(line=(250, 248, 242), dash=(255, 208, 92),
            walk=dict(image=None, tile=(4.7, 4.7), plain=(226, 221, 212))),
}
# A areia que entra no asfalto do Deserto: uma faixa invisível com a imagem (areia no meio, línguas dos dois lados), centrada na sarjeta (que
# ela tapa): a metade de fora fica dentro do meio-fio, e a de dentro é a areia que se vê. Só entra com a imagem enviada.
SAND = dict(zone=3, image="areia_beira", z=23.55, width=7.4, tile=16.0, lift=0.075, thick=0.02)

# Os postes: a cor dos blocos (a reserva sem modelo) e o modelo. O braço, a luz e a coluna que colide são os de sempre.
LAMPS = {
    1: dict(model="PosteBairroVidro", pole=(208, 202, 192)),
    2: dict(model="PostePraiaVidro", pole=(222, 194, 116)),
    3: dict(model="PosteDesertoVidro", pole=(134, 88, 56)),
    5: dict(model="PosteNobreVidro", pole=(236, 178, 62)),
    6: dict(model="PosteFinanceiroVidro", pole=(26, 40, 82)),
}
BENCH = {  # as cores do banco (madeira, ferro)
    1: ((64, 150, 92), (244, 240, 230)), 2: ((250, 248, 240), (46, 196, 204)), 3: ((206, 130, 76), (98, 66, 50)),
    5: ((252, 248, 238), (222, 170, 68)), 6: ((120, 78, 52), (40, 52, 92)),
}

# O que sai da calçada (desenhado de mentira, para gastar os mesmos sorteios): {zona: tipos}
OUT = {1: ("bin", "planter", "hydrant"), 2: ("planter", "hydrant"), 3: ("planter", "hydrant"), 5: ("hydrant", "balustrade")}

# O que entra. Cada linha: o lado da avenida (+1 é o +Z), x e a distância até o meio da pista (as árvores ficam logo depois da calçada)
TREES = {  # (modelo, escala)
    # (a quarta do Bairro, em -219,5, e o terceiro cacto do Deserto, em -745, saíram em 27/12: ficavam na frente da Pata Suja e da Osso Duro)
    1: ("ArvoreRedonda", 1.0, ((1, 87.5, 36.7), (1, 126.5, 36.7), (-1, 152.5, 36.7))),
    2: ("Coqueiro", 1.12, ((1, 365.0, 37.8), (1, 451.0, 37.8), (-1, 352.0, 37.8))),
    3: ("Cacto", 1.45, ((1, 592.0, 38.0), (-1, 586.0, 38.0))),
}
TRUNK = {"ArvoreRedonda": 1.3, "Coqueiro": 1.3, "Cacto": 1.4}  # o tronco que colide, na escala 1
# canteiro no pé da palmeira do Bairro Nobre (o meio é o do tronco); o segundo e a palmeira dele, que estavam em 1125, abriram a porta da Trem
# Velho em 27/12 (small_shops.py leva a palmeira)
BEDS = ((1, 1069.0), (1, 1085.0), (-1, 1075.0), (-1, 1155.0))
BED = dict(z=38.6, scale=1.0, flowers={"Flor": (255, 111, 181), "Flor2": (255, 200, 61), "Flor3": (255, 255, 255)})

SEED = 111  # a semente desta parte (common.reseed; veja world.PART_SEEDS)
# De poste a poste, por cima da pista (do poste do lado +Z em x ao mais perto dele do lado -Z, uns 10 antes), sempre no alto (TOP acima da
# calçada): só as bandeirinhas. Os varais de lâmpada saíram (dono, 27/12: "tirar aquelas luz que estao nos postes que estao feias")
TOP = 12.9
STRING = dict(length=44.0, sag=2.2, flags=18)  # o desenho da Bandeirinhas: a corda, quanto cai e quantas bandeirinhas
FLAGS = (145.0,)  # um varal só, entre a Padaria e a Pastelaria: não passa na frente do letreiro de nenhuma
SWAY = dict(Bandeirinhas=3.0, VaralRoupa="Roupa:9")  # graus (a Vida no mapa balança)

LAUNDRY = dict(half=4.0, top=4.7)  # o varal de roupa: meia distância entre os paus e a altura da corda
# As peças únicas: (modelo, zona, lado, x, z, giro a mais em graus, escala). A frente (-Z do modelo) olha a pista.
PHONE_Z = 26.1  # a faixa de serviço da calçada (travessas.SERVICE), com a cúpula fora do caminho dos pedestres
ONES = (
    ("Orelhao", 1, 1, 101.0, PHONE_Z, 0.0, 1.0),
    ("VaralRoupa", 1, -1, 178.5, 40.0, 0.0, 1.1),
    ("ChineloPerdido", 2, 1, 325.0, 42.0, 14.0, 1.6),
    ("CactoChapeu", 3, 1, 619.6, 38.6, 12.0, 1.2),
    ("CarameloOuro", 5, 1, 1101.5, 37.8, 0.0, 1.15),
)
# As caixas que colidem, no frame do modelo: (cx, cy, cz, sx, sy, sz, redondo)
SOLIDS = {
    "Orelhao": ((0.0, 3.4, 0.45, 1.7, 6.8, 1.7, True),),
    "VaralRoupa": ((-4.0, 2.5, 0.0, 0.4, 5.0, 0.4, True), (4.0, 2.5, 0.0, 0.4, 5.0, 0.4, True)),
    "ChineloPerdido": (),
    "CactoChapeu": ((0.0, 3.0, 0.0, 2.0, 6.0, 2.0, True),),
    "CarameloOuro": ((0.0, 1.05, 0.0, 2.7, 2.1, 2.9, False),),
}
# As plaquinhas com texto do jogo: o meio e o tamanho da peça em blocos no frame do modelo (a face da frente, -Z, é a do texto), a chave
# do Strings, o texto em PT, a cor da placa e a do texto
SIGNS = {
    "ChineloPerdido": dict(at=(1.35, 2.35, 0.3), size=(2.7, 1.5, 0.12), key="STREET_LOST_FLIP", text="PROCURA-SE\nO OUTRO PÉ",
                           board=(236, 202, 148), ink=(48, 32, 26)),
    "CactoChapeu": dict(at=(2.05, 1.35, -0.62), size=(2.6, 1.5, 0.12), key="STREET_SHADE", text="ALUGA-SE\nSOMBRA",
                        board=(236, 196, 138), ink=(56, 30, 22)),
    "CarameloOuro": dict(at=(0.0, 1.1, -1.29), size=(1.9, 0.95, 0.12), key="STREET_CARAMELO", text="CARAMELO,\nDONO DA RUA",
                         board=(240, 176, 52), ink=(74, 36, 8)),
}
INK_FONT = 38  # Enum.Font.PermanentMarker: a letra de quem escreveu à mão, com canetão
SIGN_PPS, SIGN_FAR = 60.0, 140.0  # a nitidez do texto (de perto) e até onde ele é desenhado, em studs

# A noite
SHOP_BOARD = "Board"  # a tábua do letreiro das lojas grandes (Placa<Loja>): acende inteira, na cor dela
WINDOW = ("JanelaLateral", "Vidro")  # a janela do lado das lojas
# A poça de luz: uma peça invisível com a imagem redonda (SurfaceGui sem luz do ambiente), apagada de dia, bem embaixo da lâmpada: pega a
# calçada, o meio-fio e a pista (por isso fica acima do meio-fio, dos tapetes das lojas, da base das placas e do deque, as partes mais altas:
# pelo menos POOL_LIFT longe da face de cima de qualquer peça, para nada cintilar). Cada peça tem as duas poças de um par de postes, um de
# cada lado da avenida (metade das peças); a imagem é redonda e o par é igual virado de ponta-cabeça: não tem lado certo.
POOL_LIFT = 0.05  # a mesma folga do common.check_overlaps
POOL = dict(image="poca_luz", size=(21.0, 17.0), z=21.4, y=0.65, thick=0.02, color=(255, 206, 128), alpha=0.42, distance=220.0, pps=8.0)
# O céu: a lua do jogo (art/ceu/lua.py: as manchas são a cara do vira-lata caramelo; o disco é 0,76 da imagem) e mais estrelas. No Roblox
# o padrão é MoonAngularSize 11 e StarCount 3000
SKY = dict(image="lua", moon=23.0, stars=5000)

MODELS = {  # triângulos (desenhados) no máximo
    # os postes das zonas com a luminária de vidro e a lâmpada dentro (PostesVidro.py)
    "PosteBairroVidro": dict(tris=960), "PostePraiaVidro": dict(tris=760), "PosteDesertoVidro": dict(tris=760), "PosteNobreVidro": dict(tris=1020),
    "PosteFinanceiroVidro": dict(tris=1020),
    "Bandeirinhas": dict(tris=900), "Orelhao": dict(tris=1200), "VaralRoupa": dict(tris=1200),
    "ChineloPerdido": dict(tris=800), "CactoChapeu": dict(tris=1200), "CarameloOuro": dict(tris=1500),
}


# os desenhos de antes desses postes, sem o vidro: só a versão no ar usa; a luminária de vidro nasce deles (PostesVidro.py)
OLD_LAMPS = {"PosteBairro": dict(tris=900), "PostePraia": dict(tris=700), "PosteDeserto": dict(tris=700), "PosteNobre": dict(tris=960)}


def lamp_x(side, n, x0):
    """Os x dos postes da zona n (que começa em x0) do lado `side` (world.LAMP_X), para as poças de luz: tantos de um lado quanto do outro."""
    import world
    return [x for x in world.lamp_xs(side) if x0 < x < x0 + world.ZL]


def across(xa):
    """O poste do lado -Z em que acaba a corda que sai do poste do lado +Z em xa: o mais perto de uns 10 studs antes."""
    import world
    return min(world.lamp_xs(-1), key=lambda x: abs(x - (xa - 10.0)))


# ------------------------------------------------------------------ no mapa (o world.build_world chama no fim, sem sortear)

def _sign(m, name, x, y0, z, ry, s):
    """A plaquinha com o texto do jogo na peça única `name`: a letra de mão, com uma folga em volta (quem escreveu não foi até a beira)."""
    import decor
    from rbxlx import Token, UDim2
    S = SIGNS.get(name)
    if not S:
        return
    (u, h, w), (sx, sy, sz) = ([s * v for v in S[k]] for k in ("at", "size"))
    px, pz = decor.frame(x, z, ry)(u, w)
    board = decor.sign(m, "HandSign", px, y0 + h, pz, sx, sy, sz, S["board"], S["text"], S["ink"], ry=ry, key=S["key"], shadow=False)
    gui = board.children[-1]
    gui.props.update(PixelsPerStud=SIGN_PPS, MaxDistance=SIGN_FAR)
    gui.children[0].props.update(Font=Token(INK_FONT), Position=UDim2(0.06, 0, 0.07, 0), Size=UDim2(0.88, 0, 0.86, 0))


def _blocks(m, name, x, y0, z, ry, s):
    """A reserva em blocos de cada peça única (aparece só enquanto o modelo não chega)."""
    from decor import B, C, DL, frame
    L = frame(x, z, ry)
    kw = dict(exact=True, shadow=False)

    def bar(part, u, w, h0, h1, d, color, mat="Wood"):
        px, pz = L(u * s, w * s)
        C(m, part, px, y0 + (h0 + h1) / 2 * s, pz, (h1 - h0) * s, d * s, color, mat, **kw)

    def slab(part, u, w, h, sx, sy, sz, color):
        DL(m, part, L, u * s, w * s, y0 + h * s, sx * s, sy * s, sz * s, color, ry=ry, **kw)

    if name == "Orelhao":
        bar("PhonePole", 0, 0.75, 0, 4.6, 0.38, (84, 92, 108), "Metal")
        px, pz = L(0, 0.2 * s)
        B(m, "PhoneDome", px, y0 + 5.3 * s, pz, 3.2 * s, (255, 128, 34), **kw)
    elif name == "VaralRoupa":
        half, top = LAUNDRY["half"], LAUNDRY["top"]
        for k in (-1, 1):
            bar("LinePole", k * half, 0, 0, top + 0.4, 0.3, (160, 112, 68))
        for u, w, h, c in ((-2.75, 1.5, 2.0, (255, 212, 44)), (-0.55, 1.7, 1.4, (250, 248, 242)), (1.05, 0.6, 1.5, (38, 140, 226)), (2.75, 1.9, 2.3, (255, 120, 100))):
            slab("Cloth", u, 0, top - 0.3 - h / 2, w, h, 0.12, c)
    elif name == "ChineloPerdido":
        slab("FlipFlop", -0.95, -0.35, 0.45, 1.6, 0.3, 3.2, (28, 128, 220))
        bar("SignPole", 1.35, 0.54, 0, 2.6, 0.2, (176, 124, 74))
    elif name == "CactoChapeu":
        bar("Cactus", 0, 0, 0, 5.8, 1.9, (64, 168, 86), "SmoothPlastic")
        bar("Hat", 0, 0, 5.5, 5.85, 3.8, (246, 210, 120))
        bar("HatTop", 0, 0, 5.8, 6.8, 1.9, (246, 210, 120))
    elif name == "CarameloOuro":
        slab("Pedestal", 0, 0, 1.05, 2.4, 2.1, 2.6, (248, 244, 236))
        bar("StatueBody", 0, 0, 2.1, 4.3, 1.3, (240, 176, 52), "Metal")
        B(m, "StatueHead", x, y0 + 4.8 * s, z, 1.4 * s, (240, 176, 52), "Metal", **kw)


def _one(parent, name, x, y0, z, ry, s):
    from rbxlx import Inst
    from swap import anchor, hitboxes
    m = Inst("Model", name)
    _blocks(m, name, x, y0, z, ry, s)
    _sign(m, name, x, y0, z, ry, s)
    top = LAUNDRY["top"]
    anchor(m, name, x, y0, z, ry=ry, scale=s, parts={"Roupa": ((0, top, 0), (1, 0, 0))} if name == "VaralRoupa" else None)
    hitboxes(m, [(*(s * v for v in row[:6]), row[6]) for row in SOLIDS[name]], x, y0, z, ry)
    if name in SWAY:
        m.attributes["Sway"] = SWAY[name]
    parent.add(m)


def _flags(parent, xa, top, lamp_z):
    """As bandeirinhas do poste do lado +Z em xa ao do outro lado (across): uma âncora no meio da corda, com o X do modelo ao longo dela."""
    import decor
    from rbxlx import Inst
    from swap import anchor
    a, b = (xa, top, lamp_z), (across(xa), top, -lamp_z)
    chord = math.hypot(b[0] - a[0], b[2] - a[2])
    ry = math.degrees(math.atan2(-(b[2] - a[2]), b[0] - a[0]))
    m = Inst("Model", "Bandeirinhas")
    mid = ((a[0] + b[0]) / 2, top - STRING["sag"], (a[2] + b[2]) / 2)
    for p, q in ((a, mid), (mid, b)):
        decor.rod(m, "StreetCable", p, q, 0.1, (40, 40, 50), "Metal", shadow=False, exact=True)
    cols = ((236, 62, 54), (255, 202, 46), (38, 140, 226), (52, 178, 92), (255, 120, 176))
    for k in range(8):
        t = (k + 0.5) / 8
        y = top - STRING["sag"] * 4 * t * (1 - t)
        decor.D(m, "StreetFlag", a[0] + (b[0] - a[0]) * t, y - 0.9, a[2] + (b[2] - a[2]) * t, 1.3, 1.6, 0.08, cols[k % 5], ry=ry, exact=True, shadow=False)
    s = chord / STRING["length"]
    anchor(m, "Bandeirinhas", (a[0] + b[0]) / 2, top, (a[2] + b[2]) / 2, ry=ry, scale=1.0 if abs(s - 1) < 0.01 else (round(s, 4), 1.0, 1.0))
    m.attributes["Sway"] = SWAY["Bandeirinhas"]
    parent.add(m)


def build(asset_ids=None):
    """Model StreetZones: as árvores, as bandeirinhas, as peças únicas e as poças de luz, no fim do mapa. O sorteio do mapa sai como entrou (o
    desta parte é da semente dela)."""
    from common import RNG, reseed
    state = RNG.getstate()
    reseed(SEED)
    try:
        return _build(asset_ids or {})
    finally:
        RNG.setstate(state)


def _build(ids):
    import decor
    import travessas
    from common import MAP, box
    from rbxlx import Color, Content, Inst, Token, UDim2
    zl, start = MAP["ZoneLength"], MAP["AvenueStartX"]
    lamp_z = travessas.SERVICE
    out = Inst("Model", "StreetZones")
    for n, (model, s, spots) in TREES.items():
        for side, x, z in spots:
            decor._tree_model(out, model, "StreetTree", x, side * z, decor.FLOOR, s, (x * 37) % 360, TRUNK[model], True)
            tree_blocks(out.children[-1], model, x, side * z, decor.FLOOR, s)
    top = decor.SIDEWALK + TOP
    for xa in FLAGS:
        _flags(out, xa, top, lamp_z)
    for side, x in BEDS:
        props_bed(out, x, side * BED["z"], BED["scale"])
    for name, n, side, x, z, turn, s in ONES:
        y0 = decor.SIDEWALK if name == "Orelhao" else decor.FLOOR
        _one(out, name, x, y0, side * z, (0.0 if side > 0 else 180.0) + turn * side, s)
    # as poças de luz
    url = ids.get(POOL["image"])
    if url:
        w, d = POOL["size"]
        # um poste de cada lado por peça, na ordem da avenida inteira: numa divisa, o número de postes de cada lado da zona pode ser diferente
        right_side, left_side = ([x for n in GROUND for x in lamp_x(side, n, start + zl * (n - 1))] for side in (1, -1))
        for right, left in zip(right_side, left_side, strict=True):
            x, wide, deep = (right + left) / 2, w + abs(right - left), d + 2 * POOL["z"]
            p = box("PocaLuz", x, POOL["y"], 0, wide, POOL["thick"], deep, (255, 255, 255), transparency=1, collide=False,
                    CanTouch=False, CanQuery=False, CastShadow=False)
            # na face de cima, o Roblox põe o X da tela no Z da peça e o Y da tela no -X dela (medido no servidor: rua_check.py)
            images = [Inst("ImageLabel", "Luz", Position=UDim2(0.5 + (side * POOL["z"] - d / 2) / deep, 0, 0.5 - (lx - x + w / 2) / wide, 0),
                           Size=UDim2(d / deep, 0, w / wide, 0), BackgroundTransparency=1.0, Image=Content(url),
                           ImageColor3=Color.rgb(*POOL["color"]), ImageTransparency=1 - POOL["alpha"]) for side, lx in ((1, right), (-1, left))]
            p.add(Inst("SurfaceGui", "Gui", Face=Token(1), SizingMode=Token(1), PixelsPerStud=POOL["pps"], LightInfluence=0.0,
                       AutoLocalize=False, Enabled=False, MaxDistance=POOL["distance"], attributes={"NightPool": True}, children=images))
            out.add(p)
    return out


def props_bed(parent, x, z, s):
    """O canteiro de flores no pé da palmeira, deitado ao longo da rua (o mesmo modelo dos jardins); não colide."""
    from rbxlx import Inst
    from swap import anchor
    import decor
    m = Inst("Model", "FlowerBed")
    decor.C(m, "BedStone", x, decor.FLOOR + 0.25, z, 0.5, 4.4, (214, 206, 192), exact=True, shadow=False)
    decor.C(m, "BedFlowers", x, decor.FLOOR + 0.75, z, 0.6, 3.8, (84, 176, 66), "LeafyGrass", exact=True, shadow=False)
    anchor(m, "Canteiro", x, decor.FLOOR, z, scale=s, colors=BED["flowers"])
    parent.add(m)


def tree_blocks(m, model, x, z, y0, s):
    """A reserva em blocos das árvores da rua (sem sortear)."""
    from decor import B, C
    kw = dict(exact=True, shadow=False)
    if model == "ArvoreRedonda":
        C(m, "Trunk", x, y0 + 2.5 * s, z, 5.0 * s, 1.3 * s, (110, 76, 48), "Wood", **kw)
        B(m, "Leaves", x, y0 + 7.0 * s, z, 7.4 * s, (84, 182, 68), "LeafyGrass", **kw)
    elif model == "ArvoreAlta":
        C(m, "Trunk", x, y0 + 3.8 * s, z, 7.6 * s, 1.2 * s, (132, 88, 54), "Wood", **kw)
        B(m, "Leaves", x, y0 + 9.4 * s, z, 6.2 * s, (69, 144, 54), "LeafyGrass", **kw)
        B(m, "Leaves", x, y0 + 12.6 * s, z, 4.4 * s, (84, 176, 66), "LeafyGrass", **kw)
    elif model == "ArvoreFlorida":
        C(m, "Trunk", x, y0 + 2.4 * s, z, 4.8 * s, 1.3 * s, (132, 88, 54), "Wood", **kw)
        B(m, "Leaves", x, y0 + 7.3 * s, z, 8.2 * s, (255, 150, 200), "LeafyGrass", **kw)
        B(m, "Leaves", x, y0 + 9.3 * s, z, 4.6 * s, (255, 180, 240), "LeafyGrass", **kw)
    elif model == "Coqueiro":
        C(m, "Trunk", x, y0 + 5.0 * s, z, 10.0 * s, 1.0 * s, (176, 128, 80), "Wood", **kw)
        C(m, "Leaves", x, y0 + 10.6 * s, z, 0.9 * s, 9.0 * s, (66, 174, 72), "LeafyGrass", **kw)
    else:
        C(m, "Trunk", x, y0 + 2.6 * s, z, 5.2 * s, 1.3 * s, (64, 168, 86), "Grass", **kw)
