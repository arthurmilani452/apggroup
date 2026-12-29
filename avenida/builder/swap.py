"""
Troca por modelo: a versão em blocos de cada objeto vira uma âncora que o Swaps (servidor) troca pelo modelo do Blender.
  anchor(...)  marca o Model com o atributo Model3D e põe a peça fantasma Anchor (o ponto e o giro no chão)
  hitbox(...)  a única peça que colide: caixa ou cilindro em pé, liso, invisível, que a linha de visão enxerga
Sem modelo, a versão em blocos aparece e a colisão é a mesma, porque só a Hitbox colide.
"""
import math

import common
from common import CF, CYL
from rbxlx import V3

# Modelos do Blender com a peça Janela_<cor> (o vidro, uma peça só com todas as janelas) que NÃO é neon: a âncora deles leva
# NightGlow = "Janela" e a tela (StarterPlayerScripts/NightLights) troca essa peça do clone para Neon à noite. Os de neon
# (PredioNeon, TorreHorizonte) já são acesos. Ficam de fora as peças Janela_ que são a pele inteira do prédio (o vidro das
# torres PredioFinanceiro, ~40% da superfície do modelo): acesas virariam uma coluna sólida de luz; de noite o vidro escuro já
# lê como noite. test_dia_noite.py confere a lista com o models.json pela área da peça Janela_ (no máximo 10% do modelo).
NIGHT_WINDOWS = frozenset({
    "CasinhaBairro1", "CasinhaBairro2", "CasinhaBairro3", "Mansao", "BarcoPesca",
    "TorreRelogio", "QuiosquePraia", "TorreSalvaVidas", "CasaVila1", "CasaVila2", "Farol",
    "TremBrinquedo", "TorreFinanceira1", "TorreFinanceira2", "TorreFinanceira3", "TorreFinanceira4",
})
# O mesmo com outro rótulo no lugar de Janela, e o letreiro que acende inteiro, sempre, na cor dele (NightSign): a janela do lado das
# lojas; a lâmpada dos postes das zonas (apagada de dia) e as da bandeirinha (a noite mais viva, ruas.py). Nenhuma peça nova: a que já
# existe acende. As letras dos letreiros das lojas grandes e das entradas marcam o próprio NightGlow (letreiros.py e placas.py).
NIGHT_LABELS = {"JanelaLateral": "Vidro"}
NIGHT_BOARDS = {**{f"Poste{zone}Vidro": "Lampada" for zone in ("Bairro", "Praia", "Deserto", "Nobre", "Financeiro")}, "Bandeirinhas": "Lampada",
                "PalcoEsteira": "Lampada",
                "CofraoPraca": "Lampada", "CofraoPredio": "Lampada", "PisoPraca2": "Lampada"}
# O brilho da Cidade Neon (dono, 27/12: "tirar um pouco o brilho da cidade neon"). No Neon do Roblox a cor é a própria luz: o atributo
# NeonDim da âncora diz o tanto dela que fica em toda peça de Neon do clone (Swaps). Quem ofusca mais (o contorno das lojas, os telões)
# desce mais; as linhas do chão descem na cor (NEON_LINES, com world.road_lines, walk_neon e dashes). O clarão em volta é o Bloom da
# zona (Config.Zones[4].Light). O semáforo e o que fica dentro das lojas não mudam: lá a luz é o sinal
NEON_DIM = {
    "FachadaEletronicos": 0.55, "LetreiroEletronicos": 0.8, "FachadaArcade": 0.6, "TelhadoArcade": 0.6, "BecoArcade": 0.8,
    "PredioNeon1": 0.85, "PredioNeon2": 0.85, "TorreHorizonte": 0.8, "TorreNeon": 0.8,
    "RuaMeioFioNeon": 0.8, "RuaMeioFioQuinaNeon": 0.8, "RuaMeioFioCurtoNeon": 0.8,
    "TelaoNeon": 0.6, "Outdoor": 0.65, "LetreiroNeon": 0.65, "Holofote": 0.65, "BarracaLanche": 0.7,
    "Holograma1": 0.65, "Holograma2": 0.65, "Holograma3": 0.65, "ArcoNeon": 0.85,
}
NEON_LINES = 0.5


def soft(rgb, k=NEON_LINES):
    """A cor de um neon com menos brilho: o tanto k dela."""
    return tuple(round(c * k) for c in rgb)


def anchor(model, name, x, y0, z, ry=0.0, scale=1.0, colors=None, alphas=None, parts=None, tilt=0.0):
    """Marca `model` para trocar pelo modelo `name`; devolve a peça fantasma Anchor em (x, y0, z) girada ry graus em Y.
    scale: um número (a mesma escala nos 3 eixos) ou (x, y, z), a escala de cada eixo do frame do modelo (atributo
    Model3DScale em Vector3: a cerca viva estica no comprimento sem engrossar).
    colors: {Rótulo: (r, g, b)} repinta, depois da troca, as peças do modelo chamadas <Rótulo>_... (atributo Color_<Rótulo>).
    alphas: {Rótulo: transparência} deixa essas peças transparentes (atributo Alpha_<Rótulo>): o vidro do Roblox (material
    Glass) só deixa ver o que tem atrás com Transparency acima de 0.
    parts: {Rótulo: (ponto, eixo)} as peças que se mexem (a roda, as pás, os ponteiros, a lona): atributos Pivot_<Rótulo>
    (Vector3, o ponto no frame do modelo, escala 1) e Axis_<Rótulo> (Vector3, o eixo, de tamanho 1). O Swaps junta as peças
    <Rótulo>_... num Model <Rótulo> dentro do clone com o pivô no ponto e o UpVector no eixo (a tela só gira ou desliza o
    Model).
    tilt: graus em volta do Z do modelo depois do giro em Y (o X do modelo sobe ou desce: o trecho do varal ao longo da
    corda, Task 21); o Swaps põe o clone no CFrame inteiro da Anchor."""
    model.attributes["Model3D"] = name
    if name in NIGHT_WINDOWS:
        model.attributes["NightGlow"] = "Janela"
    elif name in NIGHT_LABELS or name in NIGHT_BOARDS:
        model.attributes["NightGlow"] = NIGHT_LABELS.get(name) or NIGHT_BOARDS[name]
        if name in NIGHT_BOARDS:
            model.attributes["NightSign"] = True
    if name in NEON_DIM:
        model.attributes["NeonDim"] = NEON_DIM[name]
    if isinstance(scale, (tuple, list)):
        if any(s != 1 for s in scale):
            model.attributes["Model3DScale"] = V3(*(float(s) for s in scale))
    elif scale != 1:
        model.attributes["Model3DScale"] = scale
    for label, rgb in (colors or {}).items():
        model.attributes[f"Color_{label}"] = tuple(int(c) for c in rgb)
    for label, alpha in (alphas or {}).items():
        model.attributes[f"Alpha_{label}"] = float(alpha)
    for label, (point, axis) in (parts or {}).items():
        n = math.sqrt(sum(a * a for a in axis))
        model.attributes[f"Pivot_{label}"] = V3(*(float(c) for c in point))
        model.attributes[f"Axis_{label}"] = V3(*(a / n + 0.0 for a in axis))
    if tilt:
        ghost = common.part("Anchor", (0.2, 0.2, 0.2), CF.angles(x, y0, z, 0, math.radians(ry), math.radians(tilt)), (255, 255, 255),
                            transparency=1, collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
        common.BOXES[-1] = ("Anchor", (x, y0, z), (0.2, 0.2, 0.2), ry, "invisible")
        model.add(ghost)
    else:
        ghost = common.ghost(model, "Anchor", x, y0, z, 0.2, 0.2, 0.2, ry=ry, CastShadow=False)
    common.ANCHORS.append((name, (x, y0, z), ry, scale))
    return ghost


def hitbox(parent, cx, cy, cz, sx, sy, sz, ry=0.0, round_=False):
    """Peça Hitbox invisível que colide (CanTouch desligado, CanQuery ligado). round_: cilindro em pé, diâmetro sx e altura sy."""
    if round_:
        p = common.part("Hitbox", (sy, sx, sx), CF.angles(cx, cy, cz, 0, math.radians(ry), math.radians(90)), (255, 255, 255),
                        shape=CYL, transparency=1, CanTouch=False)
        common.BOXES[-1] = ("Hitbox", (cx, cy, cz), (sx, sy, sx), 0.0, "invisible")
    else:
        p = common.box("Hitbox", cx, cy, cz, sx, sy, sz, (255, 255, 255), ry=ry, transparency=1, CanTouch=False)
    parent.add(p)
    return p


def hitboxes(parent, boxes, x, y0, z, ry=0.0, scale=1.0):
    """Uma Hitbox por caixa do modelo (cx, cy, cz, sx, sy, sz, redondo), dada no frame da âncora em (x, y0, z) girada ry
    e na escala `scale` (as caixas que colidem de um modelo do Blender, como buildings.solid_boxes)."""
    r = math.radians(ry)
    out = []
    for cx, cy, cz, sx, sy, sz, rnd in boxes:
        u, w = cx * scale, cz * scale
        wx, wz = x + u * math.cos(r) + w * math.sin(r), z - u * math.sin(r) + w * math.cos(r)
        out.append(hitbox(parent, wx, y0 + cy * scale, wz, sx * scale, sy * scale, sz * scale, ry=ry, round_=rnd))
    return out
