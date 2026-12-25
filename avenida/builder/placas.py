"""As entradas das zonas (#91): os seis arcos e o tapume NOVAS ZONAS do fim da avenida.

O que se vê é o modelo do Blender (art/blender/Entradas.py; o do Centro Financeiro, Cofrao.py), um diferente do outro: o nome em letras 3D (uma malha por idioma, SignRules), o
número da zona como peça do cenário e um bicho mascarado que se mexe. Aqui ficam:
  a âncora        ZoneArch1 a 6 (atributo Zone) e SoonArch, no começo de cada zona (47, 285, 525, 765, 1005, 1245) e na frente da barreira. Os
                  cinco primeiros foram desenhados para a rua de 36 (os pilares a 26 do meio): a âncora cresce até os pilares caírem logo depois da
                  calçada da rua de 48 (HALF), igual nos três eixos (GROW), para as letras não deformarem. O sexto já nasceu na medida da rua nova
  a reserva       poucos blocos lisos com o nome da zona, só enquanto o modelo não tem ID (o texto tem BlockOnly: some com a troca)
  os pilares      as mesmas duas Hitboxes de sempre, fora da rua; o resto não colide
  as frases       a plaquinha de cada arco e as costas dele, que quem volta com o malote lê: letra de pincel do jogo (PermanentMarker), em
                  PT e EN pelo TextKey, no lugar que o plaquinhas.json diz (o mesmo que o Entradas.py lê para fazer a tábua embaixo)
Nada flutua e nada gira sem parar em cima dos arcos: os bichos balançam poucos graus (Sway) e a letra O da Cidade Neon falha de leve (Blink).
Os dois param com gráficos baixos e com menos movimento. De noite o nome acende na cor dele (NightGlow; a tela, NightLights)."""
import json
import math
import os

import common
from common import part
from decor import FACE_BACK, FACE_FRONT, FLOOR, FONT_HAND, SIZING_PPS, C, D, sign
from rbxlx import CF, Color, Inst, Token, UDim2
from swap import anchor, hitbox

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "blender")
with open(os.path.join(ART, "plaquinhas.json"), encoding="utf-8") as _f:
    PAINTED = json.load(_f)  # onde cada frase é pintada: (u, v, w) = (direita, cima, para fora) de quem chega, larg, alt, giro
FRONT_LIFT = 0.03  # a letra fica este tanto na frente da tábua do modelo (não cintila)
NOTE_THICK = 0.16  # a grossura da plaquinha do modelo
CARD, INK = (236, 206, 156), (43, 35, 64)

HALF, DRAWN = 37.0, 26.0  # os pilares, em z: aqui (2 depois da calçada) e no desenho dos modelos
GROW = HALF / DRAWN  # quanto a âncora de cada arco cresce
# tone: de noite as letras do nome acendem na cor delas, com este tanto da cor (cheia, a letra clara vira um borrão); a Cidade Neon já é acesa
ARCHES = {
    1: dict(model="ArcoBairro", name="1 · BAIRRO", key="ZONE_1", h=22.0, foot=4.6, pillar=(122, 80, 52), board=(255, 236, 196), ink=(226, 62, 58),
            sway="Rabo:14,Linguica:6,Tenis:6", tone=0.48),
    2: dict(model="ArcoPraia", name="2 · PRAIA", key="ZONE_2", h=17.0, foot=3.6, pillar=(28, 190, 184), board=(255, 250, 240), ink=(28, 104, 226),
            sway="Cabeca:6,Chinelao:6", tone=0.48),
    3: dict(model="ArcoDeserto", name="3 · DESERTO", key="ZONE_3", h=17.0, foot=3.6, pillar=(70, 158, 84), board=(126, 76, 46), ink=(255, 214, 112),
            sway="Galao:4", tone=0.5),
    4: dict(model="ArcoNeon", name="4 · CIDADE NEON", key="ZONE_4", h=17.0, foot=3.6, pillar=(34, 34, 82), board=(74, 48, 134), ink=(64, 226, 255),
            sway="Rabo:9", blink="PiscaPt,PiscaEn"),
    5: dict(model="ArcoNobre", name="5 · BAIRRO NOBRE", key="ZONE_5", h=17.0, foot=3.6, pillar=(250, 244, 236), board=(134, 24, 62), ink=(255, 200, 58),
            sway="Cabeca:12", tone=0.62),
    # grow: este modelo já é da rua de 48 (os pilares a 37) e não cresce; coins: os pilares em blocos são pilhas de moeda e a placa fica entre eles
    6: dict(model="ArcoFinanceiro", name="6 · CENTRO FINANCEIRO", key="ZONE_6", h=14.5, foot=3.8, pillar=(255, 196, 64), board=(26, 40, 82),
            ink=(255, 196, 64), sway="Cabeca:13", tone=0.6, grow=1.0, coins=True),
}
# as frases, na ordem das tábuas do plaquinhas.json: (chave, o português)
NOTES = {
    "ArcoBairro": dict(note=("ARCH1_NOTE", "CUIDADO:\nCÃO BRAVO!\n(mentira)"), behind=("ARCH1_BEHIND", "O CACHORRO\nNÃO VIU\nNADA!"),
                       back=[("ARCH1_BACK", "CORRE PRA CASA!")]),
    "ArcoPraia": dict(note=("ARCH2_NOTE", "PROCURA-SE\nO OUTRO PÉ!"), back=[("ARCH2_BACK_1", "OLHA A ONDA"), ("ARCH2_BACK_2", "DE POLÍCIA!")]),
    "ArcoDeserto": dict(note=("ARCH3_NOTE", "PROIBIDO\nRECLAMAR\nDO CALOR"), back=[("ARCH3_BACK", "DIA QUENTE,\nDINHEIRO QUENTE!")]),
    "ArcoNeon": dict(note=("ARCH4_NOTE", "LETRAS\nSEM NOTA\nFISCAL"), back=[("ARCH4_BACK", "APAGA A LUZ E CORRE!")]),
    "ArcoNobre": dict(note=("ARCH5_NOTE", "PROIBIDO\nENTRAR DE\nCHINELO"), back=[("ARCH5_BACK", "JÁ CONTAMOS\nOS TALHERES!")]),
    "ArcoFinanceiro": dict(note=("ARCH6_NOTE", "PROIBIDO\nDAR MILHO\nAOS SÓCIOS"), back=[("ARCH6_BACK", "OBRIGADO PELO SAQUE!")]),
    "ArcoObra": dict(note=("SOON_NOTE", "FUI TOMAR\nCAFÉ.\nVOLTO JÁ!"), board=("SOON_BOARD", "EM BREVE (SE O PEDREIRO VIER)"), back=[]),
}
SOON = dict(model="ArcoObra", x=4.0, sway="Tatu:6", tone=0.42, grow=1.4)  # x: a distância da barreira; grow: de uma ponta à outra da calçada


def _spins(model):
    """{rótulo: (ponto, eixo)} das peças que se mexem do modelo, do models.json (spin_axes)."""
    with open(os.path.join(ART, "out", "models.json"), encoding="utf-8") as f:
        row = next((r for r in json.load(f) if r["name"] == model), {})
    return {k: (tuple(v["point"]), tuple(v["axis"])) for k, v in row.get("spin_axes", {}).items()}


def _written(face, key, text, color):
    label = Inst("TextLabel", "Text", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Text=text, TextScaled=True, Font=Token(FONT_HAND),
                 TextColor3=Color.rgb(*color), attributes={"TextKey": key})
    return Inst("SurfaceGui", "Gui" if face == FACE_FRONT else "GuiBack", Face=Token(face), SizingMode=Token(SIZING_PPS), PixelsPerStud=24.0,
                LightInfluence=0.4, AutoLocalize=False, children=[label])


def _color(q, default):
    c = q.get("cor")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if c else default


def painted(parent, name, x, y0, q, w0, w1, k, board, front=None, back=None, ink=INK):
    """Uma frase pintada à mão numa tábua fina e inclinada (q: um lugar do plaquinhas.json, no tamanho do desenho; k: quanto a âncora cresce), de
    w0 (as costas) a w1 (a cara). Sem o modelo ela é a tábua; com ele, o Swaps a deixa invisível e a letra fica em cima da tábua do modelo."""
    at, size = (x - (w0 + w1) / 2, y0 + q["v"] * k, q["u"] * k), (q["larg"] * 0.9 * k, q["alt"] * 0.86 * k, w1 - w0)
    p = part(name, size, CF.angles(*at, math.radians(-q["giro"]), math.radians(90), 0), board, collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
    # o giro é no plano da própria tábua: a cara e as costas estão onde a tábua reta estaria, e é assim que ela entra na conta da cintilação
    common.BOXES[-1] = (name, at, size, 90.0, None)
    for face, line in ((FACE_FRONT, front), (FACE_BACK, back)):
        if line:
            p.add(_written(face, line[0], line[1], _color(q, ink)))
    parent.add(p)
    return p


def _phrases(m, model, x, y0, k, board):
    """A plaquinha e as costas do arco, que cresceu k vezes."""
    spot, text = PAINTED[model], NOTES[model]
    q = spot["plaquinha"]
    if "letra" in q:  # só a escrita sai de trás do que tapa a beirada da tábua (no Bairro, o último A de AVENIDA)
        (aside, part_of), tilt = q["letra"], math.radians(q["giro"])
        q = {**q, "u": q["u"] + aside * math.cos(tilt), "v": q["v"] + aside * math.sin(tilt), "larg": q["larg"] * part_of}
    painted(m, "Note", x, y0, q, (q["w"] - NOTE_THICK) * k - FRONT_LIFT, q["w"] * k + FRONT_LIFT, k, CARD, front=text["note"], back=text.get("behind"))
    if "tabua" in spot:
        q = spot["tabua"]
        painted(m, "Board", x, y0, q, q["w"] * k - 0.1, q["w"] * k + FRONT_LIFT, k, CARD, front=text["board"])
    for q, line in zip(spot["costas"], text["back"]):
        painted(m, "Back", x, y0, q, q["w"] * k - FRONT_LIFT, q["w"] * k + 0.1, k, board, back=line, ink=(255, 250, 240))


def _only_blocks(board):
    """O texto da reserva em blocos some quando o modelo chega (ele já traz o nome em letras 3D)."""
    for gui in board.children:
        gui.attributes["BlockOnly"] = True
    return board


def _life(m, model, x, y0, k, sway, blink=None, tone=None):
    # sem a tela (o servidor), vale o português; a tela de cada pessoa troca (WorldSigns.localizeMesh)
    alphas = {"NomeEn": 1.0, **({"PiscaEn": 1.0} if blink else {}), **({"ContornoEn": 1.0} if model == "ArcoFinanceiro" else {})}
    anchor(m, model, x, y0, 0.0, scale=k, alphas=alphas, parts=_spins(model))
    m.attributes["Sway"] = sway
    if blink:
        m.attributes["Blink"], m.attributes["BlinkMode"] = blink, "falha"  # quase sempre acesa, com duas piscadas rápidas
    if tone:
        m.attributes.update(NightGlow="NomePt,NomeEn", NightSign=True, NightTone=tone)


def _coins(m, x, y0, h):
    """A reserva em blocos da entrada do Centro Financeiro: duas pilhas de moeda, com os dois braços que seguram a placa no meio."""
    for k in (-1, 1):
        C(m, "PillarBase", x, y0 + 0.5, k * HALF, 1.0, 5.4, (242, 235, 220), exact=True)
        for i in range(8):
            C(m, "Pillar", x, y0 + 1.05 + (i + 0.5) * (h - 2.4) / 8, k * HALF, (h - 2.4) / 8 - 0.06, 4.3, ((255, 196, 64), (234, 156, 36))[i % 2],
              exact=True, shadow=i == 0)
        C(m, "PillarTop", x, y0 + h - 0.65, k * HALF, 1.3, 5.2, (242, 235, 220), exact=True)
        for y in (14.6, 19.0):
            C(m, "Beam", x, y0 + y, k * 33.2, 4.6, 0.8, (255, 196, 64), axis="z", exact=True, shadow=False)


def zone_entrance(parent, n, x, y0=FLOOR):
    """A entrada da zona n em x: o Model ZoneArch<n> (atributo Zone), a reserva em blocos, as frases, a âncora do modelo e os dois pilares que
    colidem."""
    a, g = ARCHES[n], GROW
    m = Inst("Model", f"ZoneArch{n}", attributes={"Zone": n})
    h, wide = a["h"] * g, 3.2 * g
    if a.get("coins"):
        _coins(m, x, y0, h)
    else:
        for k in (-1, 1):
            D(m, "Pillar", x, y0 + 0.05 + h / 2, k * HALF, wide, h, wide, a["pillar"], exact=True)
        D(m, "Beam", x, y0 + h - 1.0 * g, 0, wide / 2, 1.4 * g, 2 * HALF - wide - 0.1, a["pillar"], exact=True)
    if n == 1:  # a boca da avenida: o nome do jogo em cima e a zona pendurada embaixo
        _only_blocks(sign(m, "Title", x, y0 + 26.4 * g, 0, 48 * g, 7.6 * g, 1.0, (24, 30, 62), "ROUBE A AVENIDA", (255, 212, 56), ry=90, key="GAME_NAME", back=True))
    board = (y0 + 16.9, 62.0, 8.6) if a.get("coins") else (y0 + (15.4 if n == 1 else a["h"] + 3.4) * g, 24 * g, 5.0 * g)
    _only_blocks(sign(m, "Sign", x, board[0], 0, board[1], board[2], 0.8, a["board"], a["name"], a["ink"], ry=90, key=a["key"], back=True))
    grow = a.get("grow", GROW)
    _phrases(m, a["model"], x, y0, grow, a["board"])
    _life(m, a["model"], x, y0, grow, a["sway"], a.get("blink"), a.get("tone"))
    for k in (-1, 1):
        hitbox(m, x, y0 + (h + 0.05) / 2, k * HALF, a["foot"] * g, h + 0.05, a["foot"] * g)
    parent.add(m)
    return m


def hoarding(parent, bx, y0=FLOOR):
    """O fim da avenida: o tapume de portas e tábuas velhas na frente da barreira (a face dela em bx - 1), com NOVAS ZONAS em letra de pedreiro, o
    tatu de cone na cabeça e a plaquinha "volto já". As artes das zonas 7 e 8 continuam embaixo. Nada colide (a barreira é que fecha a rua)."""
    m = Inst("Model", "SoonPortal")
    arch = Inst("Model", "SoonArch")
    x, g = bx - SOON["x"], SOON["grow"]
    for k in (-1, 1):
        D(arch, "Pillar", x, y0 + 0.05 + 11.5 * g, k * 25.0 * g, 1.2, 23.0 * g, 1.2, (255, 204, 40), exact=True)
    D(arch, "Planks", x, y0 + 14.0 * g, 0, 0.5, 13.0 * g, 39.0 * g, (196, 146, 92), exact=True)
    _only_blocks(sign(arch, "Sign", x - 0.45, y0 + 15.6 * g, 0, 32 * g, 7.0 * g, 0.3, (24, 30, 62), "NOVAS ZONAS", (255, 204, 40), ry=90, key="SOON_PORTAL"))
    _phrases(arch, SOON["model"], x, y0, g, CARD)
    _life(arch, SOON["model"], x, y0, g, SOON["sway"], tone=SOON["tone"])
    m.add(arch)
    parent.add(m)
    return m


def skip_colors(n):
    """O mapa é semeado: os arcos antigos sorteavam a cor de n peças. Gasta os mesmos sorteios, para o resto do mapa ficar igual."""
    for _ in range(n):
        common.vary((0, 0, 0), common.RNG)
