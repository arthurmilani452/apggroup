"""As entradas das zonas (#91): os cinco arcos e o tapume NOVAS ZONAS do fim da avenida.

O que se vê é o modelo do Blender (art/blender/Entradas.py), um diferente do outro: o nome em letras 3D (uma malha por idioma, SignRules), o
número da zona como peça do cenário e um bicho mascarado que se mexe. Aqui ficam:
  a âncora        ZoneArch1 a 5 (atributo Zone) e SoonArch, no lugar dos arcos de sempre: 47, 245, 445, 645, 845 e a frente da barreira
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
from decor import FACE_BACK, FACE_FRONT, FLOOR, SIZING_PPS, D, sign
from rbxlx import CF, Color, Inst, Token, UDim2
from swap import anchor, hitbox

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "blender")
with open(os.path.join(ART, "plaquinhas.json"), encoding="utf-8") as _f:
    PAINTED = json.load(_f)  # onde cada frase é pintada: (u, v, w) = (direita, cima, para fora) de quem chega, larg, alt, giro
FONT_HAND = 38  # Enum.Font.PermanentMarker (tem todos os acentos do português)
FRONT_LIFT = 0.03  # a letra fica este tanto na frente da tábua do modelo (não cintila)
NOTE_THICK = 0.16  # a grossura da plaquinha do modelo
CARD, INK = (236, 206, 156), (43, 35, 64)

HALF = 26.0  # os pilares, em z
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
}
# as frases, na ordem das tábuas do plaquinhas.json: (chave, o português)
NOTES = {
    "ArcoBairro": dict(note=("ARCH1_NOTE", "CUIDADO:\nCÃO BRAVO!\n(mentira)"), behind=("ARCH1_BEHIND", "O CACHORRO\nNÃO VIU\nNADA!"),
                       back=[("ARCH1_BACK", "CORRE PRA CASA!")]),
    "ArcoPraia": dict(note=("ARCH2_NOTE", "PROCURA-SE\nO OUTRO PÉ!"), back=[("ARCH2_BACK_1", "OLHA A ONDA"), ("ARCH2_BACK_2", "DE POLÍCIA!")]),
    "ArcoDeserto": dict(note=("ARCH3_NOTE", "PROIBIDO\nRECLAMAR\nDO CALOR"), back=[("ARCH3_BACK", "DIA QUENTE,\nDINHEIRO QUENTE!")]),
    "ArcoNeon": dict(note=("ARCH4_NOTE", "LETRAS\nSEM NOTA\nFISCAL"), back=[("ARCH4_BACK", "APAGA A LUZ E CORRE!")]),
    "ArcoNobre": dict(note=("ARCH5_NOTE", "PROIBIDO\nENTRAR DE\nCHINELO"), back=[("ARCH5_BACK", "JÁ CONTAMOS\nOS TALHERES!")]),
    "ArcoObra": dict(note=("SOON_NOTE", "FUI TOMAR\nCAFÉ.\nVOLTO JÁ!"), board=("SOON_BOARD", "EM BREVE (SE O PEDREIRO VIER)"), back=[]),
}
SOON = dict(model="ArcoObra", x=2.8, sway="Tatu:6", tone=0.42)  # x: a distância da barreira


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


def painted(parent, name, x, y0, q, w0, w1, board, front=None, back=None, ink=INK):
    """Uma frase pintada à mão numa tábua fina e inclinada (q: um lugar do plaquinhas.json), de w0 (as costas) a w1 (a cara). Sem o modelo ela é
    a tábua; com ele, o Swaps a deixa invisível e a letra fica em cima da tábua do modelo."""
    p = part(name, (q["larg"] * 0.9, q["alt"] * 0.86, w1 - w0), CF.angles(x - (w0 + w1) / 2, y0 + q["v"], q["u"], math.radians(-q["giro"]), math.radians(90), 0),
             board, collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
    # o giro é no plano da própria tábua: a cara e as costas estão onde a tábua reta estaria, e é assim que ela entra na conta da cintilação
    common.BOXES[-1] = (name, (x - (w0 + w1) / 2, y0 + q["v"], q["u"]), (q["larg"] * 0.9, q["alt"] * 0.86, w1 - w0), 90.0, None)
    for face, line in ((FACE_FRONT, front), (FACE_BACK, back)):
        if line:
            p.add(_written(face, line[0], line[1], _color(q, ink)))
    parent.add(p)
    return p


def _phrases(m, model, x, y0, board):
    """A plaquinha e as costas do arco."""
    spot, text = PAINTED[model], NOTES[model]
    q = spot["plaquinha"]
    painted(m, "Note", x, y0, q, q["w"] - NOTE_THICK - FRONT_LIFT, q["w"] + FRONT_LIFT, CARD, front=text["note"], back=text.get("behind"))
    if "tabua" in spot:
        q = spot["tabua"]
        painted(m, "Board", x, y0, q, q["w"] - 0.1, q["w"] + FRONT_LIFT, CARD, front=text["board"])
    for q, line in zip(spot["costas"], text["back"]):
        painted(m, "Back", x, y0, q, q["w"] - FRONT_LIFT, q["w"] + 0.1, board, back=line, ink=(255, 250, 240))


def _only_blocks(board):
    """O texto da reserva em blocos some quando o modelo chega (ele já traz o nome em letras 3D)."""
    for gui in board.children:
        gui.attributes["BlockOnly"] = True
    return board


def _life(m, model, x, y0, sway, blink=None, tone=None):
    # sem a tela (o servidor), vale o português; a tela de cada pessoa troca (WorldSigns.localizeMesh)
    alphas = {"NomeEn": 1.0, **({"PiscaEn": 1.0} if blink else {})}
    anchor(m, model, x, y0, 0.0, alphas=alphas, parts=_spins(model))
    m.attributes["Sway"] = sway
    if blink:
        m.attributes["Blink"], m.attributes["BlinkMode"] = blink, "falha"  # quase sempre acesa, com duas piscadas rápidas
    if tone:
        m.attributes.update(NightGlow="NomePt,NomeEn", NightSign=True, NightTone=tone)


def zone_entrance(parent, n, x, y0=FLOOR):
    """A entrada da zona n em x: o Model ZoneArch<n> (atributo Zone), a reserva em blocos, as frases, a âncora do modelo e os dois pilares que
    colidem."""
    a = ARCHES[n]
    m = Inst("Model", f"ZoneArch{n}", attributes={"Zone": n})
    for k in (-1, 1):
        D(m, "Pillar", x, y0 + 0.05 + a["h"] / 2, k * HALF, 3.2, a["h"], 3.2, a["pillar"], exact=True)
    D(m, "Beam", x, y0 + a["h"] - 1.0, 0, 1.6, 1.4, 2 * HALF - 3.3, a["pillar"], exact=True)
    if n == 1:  # a boca da avenida: o nome do jogo em cima e a zona pendurada embaixo
        _only_blocks(sign(m, "Title", x, y0 + 26.4, 0, 48, 7.6, 1.0, (24, 30, 62), "AVENIDA DO ASSALTO", (255, 212, 56), ry=90, key="GAME_NAME", back=True))
    _only_blocks(sign(m, "Sign", x, y0 + (15.4 if n == 1 else a["h"] + 3.4), 0, 24, 5.0, 0.8, a["board"], a["name"], a["ink"], ry=90, key=a["key"], back=True))
    _phrases(m, a["model"], x, y0, a["board"])
    _life(m, a["model"], x, y0, a["sway"], a.get("blink"), a.get("tone"))
    for k in (-1, 1):
        hitbox(m, x, y0 + (a["h"] + 0.05) / 2, k * HALF, a["foot"], a["h"] + 0.05, a["foot"])
    parent.add(m)
    return m


def hoarding(parent, bx, y0=FLOOR):
    """O fim da avenida: o tapume de portas e tábuas velhas na frente da barreira (a face dela em bx - 1), com NOVAS ZONAS em letra de pedreiro, o
    tatu de cone na cabeça e a plaquinha "volto já". As artes das zonas 6, 7 e 8 continuam embaixo. Nada colide (a barreira é que fecha a rua)."""
    m = Inst("Model", "SoonPortal")
    arch = Inst("Model", "SoonArch")
    x = bx - SOON["x"]
    for k in (-1, 1):
        D(arch, "Pillar", x, y0 + 0.05 + 11.5, k * 25.0, 1.2, 23.0, 1.2, (255, 204, 40), exact=True)
    D(arch, "Planks", x, y0 + 14.0, 0, 0.5, 13.0, 39.0, (196, 146, 92), exact=True)
    _only_blocks(sign(arch, "Sign", x - 0.45, y0 + 15.6, 0, 32, 7.0, 0.3, (24, 30, 62), "NOVAS ZONAS", (255, 204, 40), ry=90, key="SOON_PORTAL"))
    _phrases(arch, SOON["model"], x, y0, CARD)
    _life(arch, SOON["model"], x, y0, SOON["sway"], tone=SOON["tone"])
    m.add(arch)
    parent.add(m)
    return m


def skip_colors(n):
    """O mapa é semeado: os arcos antigos sorteavam a cor de n peças. Gasta os mesmos sorteios, para o resto do mapa ficar igual."""
    for _ in range(n):
        common.vary((0, 0, 0), common.RNG)
