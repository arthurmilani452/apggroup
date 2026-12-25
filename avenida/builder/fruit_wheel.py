"""
A RODA DAS FRUTAS: a roda-gigante da Praia, em que dá para subir (Game/Wheel, Shared/WheelRides). Fica no lugar da roda de antes
(props.ferris_wheel a chama com o ponto e o giro que o sorteio da Praia deu) e gira no mesmo ritmo quando está vazia.
As medidas daqui são as mesmas do desenho do Blender (art/blender/RodaFrutas.py), da versão em blocos e das peças fantasma que o servidor lê.
Frame: x ao longo do plano da roda, y para cima, a frente é -z (a escadinha, que olha para a avenida e para a praça); y = 0 é o pé dela.

  build(parent, x, z, ry, y0)   a roda inteira: a base, a roda, as doze cabines e o siri. Nada daqui sorteia
  pin(k), pod(k)                onde fica o pino e o chão da cabine k (0 a 11) com a roda parada em 0
  solid_boxes(name)             o que colide em cada modelo
"""
import math

import common
import decor
from rbxlx import V3, Inst
from swap import anchor, hitboxes

# o eixo fica a `hub` do chão; o pino de cada cabine a `r` do eixo; os dois planos de raios em z = -gap e +gap; a cabine é desenhada na escala
# `size` e desce `drop` do pino (o tests/test_roda.py confere que ela não bate na vizinha, nos raios nem na areia, na volta inteira)
WHEEL = W = dict(hub=25.4, r=17.2, pods=12, gap=3.6, size=1.2, drop=7.35, rpm=0.5)
FRUITS = ("Coco", "Melancia", "Abacaxi", "Caju", "Manga", "Limao")  # a cabine k é a fruta k % 6: cada uma aparece duas vezes, uma em frente da outra
DECK = dict(x=9.0, z0=-9.4, z1=-3.75, top=1.5)  # o deck de madeira, na frente
STEPS = dict(x=2.7, z=(-10.35, -11.3), top=(1.0, 0.5))  # a escadinha: a beirada da frente e a altura de cada degrau
FEET = ((11.2, 5.5), (11.2, -5.6))  # o pé de cada perna dos cavaletes (espelhado em x)
SEAT = (0.0, -4.78, 0.0)  # o HumanoidRootPart de quem senta, a partir do pino, olhando para a frente (-z)
BOARD = (0.0, -5.0)  # onde a pessoa espera a cabine, no deck
LEAVE = (-4.6, -6.6)  # onde ela sai
BOOTH = (7.0, -11.5)  # o posto do operador, na areia, do lado da escadinha: o siri em cima do tambor dele (a altura do tambor: BOOTH_TOP)
BOOTH_TOP = 2.6
RULER = (-6.6, -10.4, 12.0)  # a placa da altura, na areia: x, z e o giro
CRAB_TURN = 28.0  # o siri olha para quem espera a cabine
LEVER = (-1.5, -1.05, -0.5)  # o eixo da alavanca, a partir do tablado do siri
SIGN_Z = DECK["z0"] - 0.17  # a face da placa com o nome da roda
STRINGS = {  # o texto que fica no arquivo do lugar; na tela vale o do idioma de cada um (Shared/Strings, a mesma chave)
    "WHEEL_SIGN": "RODA DAS FRUTAS", "WHEEL_RULER": "SÓ SOBE QUEM\nFOR MAIOR\nQUE O SIRI",
    "PROMPT_WHEEL": "Subir", "PROMPT_WHEEL_NAME": "Roda das Frutas",
}
TRIS = {"RodaFrutas": 5000, "RodaBase": 2500, "SiriRoda": 1800, "GuardaSolVoo": 500, **{f"Cabine{f}": 550 for f in FRUITS}}


def pin(k, turn=0.0):
    """O pino da cabine k: (x, y) no frame da roda, com ela girada `turn` radianos."""
    a = 2 * math.pi * k / WHEEL["pods"] + turn
    return WHEEL["r"] * math.cos(a), WHEEL["hub"] + WHEEL["r"] * math.sin(a)


def _ruler_text():
    """O meio do texto da placa da altura (u, y, w): a parte de cima dela, na frente do papel."""
    a = math.radians(RULER[2])
    u, w = 0.36, -0.32
    return RULER[0] + u * math.cos(a) + w * math.sin(a), 3.6, RULER[1] - u * math.sin(a) + w * math.cos(a)


def solid_boxes(name):
    """As caixas que colidem do modelo `name` (cx, cy, cz, sx, sy, sz, redondo), no frame dele: o deck, os degraus, o tablado do siri, a placa da
    altura e o pé de cada perna. A roda e as cabines não colidem: passam por cima da areia, atrás do deck."""
    if name != "RodaBase":
        return []
    d, s = DECK, STEPS
    out = [(0.0, d["top"] / 2, (d["z0"] + d["z1"]) / 2, 2 * d["x"], d["top"], d["z1"] - d["z0"], False)]
    for z, top in zip(s["z"], s["top"]):
        out.append((0.0, top / 2, z + 0.42, 2 * s["x"], top, 1.15, False))
    out.append((BOOTH[0], BOOTH_TOP / 2 + 1.2, BOOTH[1], 3.3, BOOTH_TOP + 2.4, 3.3, True))
    out.append((RULER[0], 2.4, RULER[1], 3.4, 4.8, 0.5, False))
    for x, z in FEET:
        for side in (-1, 1):
            out.append((side * (x - 0.75), 3.0, z, 3.4, 6.0, 2.6, False))
    return out


# as peças que giram em cada modelo (rótulo -> ponto e eixo): o art/blender/RodaFrutas.py grava as mesmas no models.json. Quem mexe em todas é a
# tela da roda (StarterPlayerScripts/WheelRide), pela hora do servidor
SPIN = {
    "RodaFrutas": {"Roda": ((0.0, WHEEL["hub"], 0.0), (0.0, 0.0, 1.0)), "Lampada": ((0.0, WHEEL["hub"], 0.0), (0.0, 0.0, 1.0))},
    "SiriRoda": {"Alavanca": (LEVER, (1.0, 0.0, 0.0))},
    **{f"Cabine{f}": {"Cabine": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))} for f in FRUITS},
}
# a versão em blocos: a cor da fruta e a do guarda-sol de cada cabine
BLOCKS = {"Coco": ((140, 84, 46), (255, 111, 160)), "Melancia": ((74, 178, 78), (244, 72, 84)), "Abacaxi": ((246, 178, 48), (44, 176, 160)),
          "Caju": ((236, 58, 40), (255, 206, 80)), "Manga": ((255, 184, 44), (255, 150, 40)), "Limao": ((126, 200, 52), (255, 240, 120))}
# à noite as lampadinhas (as peças Lampada dos modelos) acendem na cor delas, num tom mais fundo: luz de festa junina, sem estourar
NIGHT = {"NightGlow": "Lampada", "NightSign": True, "NightTone": 0.8}
CREAM, WOOD, TEAL, CORAL, INK = (252, 246, 232), (206, 140, 80), (32, 172, 170), (246, 98, 66), (92, 44, 30)


def build(parent, x, z, ry, y0):
    """A roda no mapa: a pasta FruitWheel com o modelo Base (o deck, o chamado de subir e as peças fantasma), Wheel, Crab e as doze Cabin. Os
    atributos do modelo são o que o servidor e a tela precisam para saber onde cada cabine está (Shared/WheelRides)."""
    r = math.radians(ry)

    def at(u, y, w):
        return x + u * math.cos(r) + w * math.sin(r), y0 + y, z - u * math.sin(r) + w * math.cos(r)

    def block(m, name, u, y, w, size, color, mat="SmoothPlastic", **kw):
        return decor.D(m, name, *at(u, y, w), *size, color, mat, ry=ry, exact=True, **kw)

    root = Inst("Model", "FruitWheel", attributes={"Wheel": True, "Radius": W["r"], "Pods": W["pods"], "Rpm": W["rpm"], "Seat": V3(*SEAT)})
    parent.add(root)
    base = Inst("Model", "Base")
    root.add(base)
    d = DECK
    block(base, "Deck", 0, d["top"] / 2, (d["z0"] + d["z1"]) / 2, (2 * d["x"], d["top"], d["z1"] - d["z0"]), WOOD, "Wood")
    for k, (w, top) in enumerate(zip(STEPS["z"], STEPS["top"])):  # (cada degrau um dedo mais estreito e mais fundo: nada cintila)
        block(base, "Step", 0, top / 2 - 0.04 * (k + 1), w + 0.42, (2 * STEPS["x"] - 0.1 * k, top, 1.1), WOOD, "Wood")
    for fx, fz in FEET:
        for side in (-1, 1):
            decor.rod(base, "Leg", at(side * fx, 0.4, fz), at(side * 0.9, W["hub"], math.copysign(4.75, fz)), 1.6, TEAL, exact=True)
    decor.rod(base, "Axle", at(0, W["hub"], -5.4), at(0, W["hub"], 5.4), 2.4, TEAL, exact=True)
    decor.C(base, "Stand", *at(BOOTH[0], BOOTH_TOP / 2, BOOTH[1]), BOOTH_TOP, 3.0, CORAL, exact=True)
    block(base, "Shade", BOOTH[0] + 1.0, BOOTH_TOP + 5.0, BOOTH[1] + 1.0, (4.4, 0.4, 4.4), CORAL)
    # o nome e a placa da altura: a letra fica depois da troca (o modelo traz a tábua)
    for name, u, y, w, turn, size, key in (("NamePlate", 0, 8.35, SIGN_Z, 0.0, (7.2, 1.5, 0.1), "WHEEL_SIGN"),
                                           ("RulerPlate", *_ruler_text(), RULER[2], (2.1, 1.5, 0.1), "WHEEL_RULER")):
        decor.sign(base, name, *at(u, y, w), *size, CREAM, STRINGS[key], INK, ry=ry + turn, key=key, font=decor.FONT_FAT)
    anchor(base, "RodaBase", *at(0, 0, 0), ry=ry)
    base.attributes.update(NIGHT)
    hitboxes(base, solid_boxes("RodaBase"), x, y0, z, ry)

    wheel = Inst("Model", "Wheel")
    root.add(wheel)
    for k in range(W["pods"]):
        a, b = pin(k), pin(k + 1)
        decor.rod(wheel, "Rim", at(*a, W["gap"]), at(*b, W["gap"]), 0.9, CREAM, exact=True, shadow=False)
        decor.rod(wheel, "Spoke", at(0, W["hub"], 0), at(*a, 0), 0.6, CREAM, exact=True, shadow=False)
    decor.rod(wheel, "Orange", at(0, W["hub"], -5.9), at(0, W["hub"], 5.9), 8.8, (255, 140, 36), exact=True)
    anchor(wheel, "RodaFrutas", *at(0, 0, 0), ry=ry, parts=SPIN["RodaFrutas"])
    wheel.attributes.update(NIGHT)

    crab = Inst("Model", "Crab")
    root.add(crab)
    top = BOOTH_TOP
    decor.B(crab, "Body", *at(BOOTH[0], top + 1.1, BOOTH[1]), 2.2, (240, 84, 54), exact=True)
    for side in (-1, 1):
        decor.B(crab, "Eye", *at(BOOTH[0] + 0.4 * side - 0.2, top + 2.3, BOOTH[1] - 0.5), 0.8, (250, 250, 248), exact=True)
    anchor(crab, "SiriRoda", *at(BOOTH[0], top, BOOTH[1]), ry=ry + CRAB_TURN, parts=SPIN["SiriRoda"])

    for k in range(W["pods"]):
        fruit = FRUITS[k % len(FRUITS)]
        skin, shade = BLOCKS[fruit]
        u, y = pin(k)
        cabin = Inst("Model", "Cabin", attributes={"Pod": k + 1})
        root.add(cabin)
        decor.B(cabin, "Fruit", *at(u, y - 4.3, 0), 5.8, skin, exact=True)
        decor.C(cabin, "Shade", *at(u, y - 1.0, 0), 0.7, 6.2, shade, exact=True)
        anchor(cabin, f"Cabine{fruit}", *at(u, y, 0), ry=ry, parts=SPIN[f"Cabine{fruit}"])

    # o que o servidor lê: o eixo (a frente da peça é a da roda), onde a pessoa espera e onde ela sai
    for name, spot in (("Hub", (0, W["hub"], 0)), ("Board", (BOARD[0], d["top"] + 3.0, BOARD[1])), ("Leave", (LEAVE[0], d["top"] + 3.0, LEAVE[1]))):
        ghost = common.ghost(root, name, *at(*spot), 1.0, 1.0, 1.0, ry=ry, CastShadow=False)
        if name == "Board":
            ghost.add(Inst("ProximityPrompt", "WheelPrompt", ActionText=STRINGS["PROMPT_WHEEL"], ObjectText=STRINGS["PROMPT_WHEEL_NAME"],
                           MaxActivationDistance=9.0, HoldDuration=0.35, RequiresLineOfSight=False,
                           attributes={"ActionKey": "PROMPT_WHEEL", "ObjectKey": "PROMPT_WHEEL_NAME"}))
    return root
