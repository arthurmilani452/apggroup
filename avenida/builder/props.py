"""
Props da segunda passada de beleza (Task 25): móveis de rua, carros parados, barcos, palmeiras imperiais, topiarias,
varal de luzes e os marcos de cada zona (torre do relógio, roda-gigante, placa do posto, cata-vento, torre neon,
obelisco; fase 3, Task 13: âncoras dos modelos do Blender de art/blender/Marcos.py, com as medidas de landmarks.py) e a
praia (fase 3, Task 15: torre de salva-vidas, quiosque, guarda-sol, espreguiçadeira, castelo de areia, rede de vôlei e
planta; âncoras dos modelos de art/blender/Praia.py, com as medidas de beach.py). Task 19b: a floreira (Vaso) e o arco de
cerca viva (ArcoCercaViva) são âncoras dos modelos de art/blender/Natureza.py, com as medidas de nature.py.
Task 19c: as construções que ainda eram blocos (a caixa-d'água, as casinhas de adobe e o muro do Deserto, o carrossel, o
chafariz, o portão, a palmeira-imperial, a balaustrada e as topiarias do Bairro Nobre, a cobertura do posto, a cerca branca
e o parquinho do Bairro, a passarela da Praia) são âncoras dos modelos de art/blender/Construcoes.py, com as medidas de
structures.py, sorteando o mesmo que os blocos de antes (o mapa é semeado).
Task 21 (Cidade Neon caprichada): o varal de luzes (VaralLuz, em todo o mapa), o letreiro de bandeira dos prédios
(LetreiroNeon), o outdoor de poste (Outdoor), o holograma (Holograma1..3), o holofote (Holofote) e a barraquinha de lanche
(BarracaLanche) são âncoras dos modelos de art/blender/Neon.py, com as medidas de neon.py.
Task 32 (rua com mais detalhe): o semáforo das faixas de pedestre (Semaforo, com o atributo Traffic) e a placa de rua
(PlacaRua, o texto do jogo nas duas faces) são âncoras dos modelos de art/blender/Sinalizacao.py, com as medidas de street.py.
Tudo de peças (Part, WedgePart, cilindro, bola), nas regras do decor.py:
- decoração não colide, não é tocada e fica fora das consultas, a não ser com solid=True (corpo de carro, postes,
  pilares e o que é grande e alguém esbarraria);
- prop pequeno (maior lado menor que 3 studs) não faz sombra;
- só giro em Y nos blocos; cilindros (rod) podem ir em qualquer direção (o teste de cintilação deixa os redondos de fora);
- cor com ±6% de variação, a não ser exact=True (neon, letreiros, pintura de carro).

Convenção dos modelos virados: frame(x, z, ry) dá (u, w) -> (x, z), com u = direita local (X) e w = frente local (Z).
"""
import math

import beach
import boats
import common
import enfeites
import landmarks
import nature
import neon
import street
import structures
import trampolines
from common import CF, CYL, RNG, vary
from decor import (FACE_BACK, FACE_FRONT, FLOOR, FONT_FAT, FONT_HAND, OVERLAY, SIDEWALK, SIZING_PPS, B, C, D, DL, Wg, awning, flower_tuft, frame,
                   light, rod, sign)
from rbxlx import Color, Inst, Token, UDim2
from swap import anchor, hitbox, hitboxes

CAR_MODELS = ("CarroHatch", "CarroSeda", "CarroPicape")
# a caixa no chão (largura, comprimento; studs, escala 1) dos modelos de CAR_MODELS, a maior dos três (models.json; o
# test_rua_detalhe confere): o modelo passa um pouco da carroceria em blocos (a Hitbox). E a escala com que o mapa sorteia e reserva o
# lugar de cada carro parado (a do jogo é a carros.SCALE)
CAR_DRAWN = (4.54, 9.22)
CAR_SCALE = 1.15
CAR_COLORS = [(220, 55, 50), (40, 120, 220), (255, 200, 61), (250, 250, 250), (46, 190, 180), (255, 140, 50),
              (240, 110, 170), (120, 200, 90), (60, 62, 72)]
WHEEL = (34, 34, 40)


def _cyl_yaw(parent, name, x, y, z, length, d, ry, color, mat="SmoothPlastic", **kw):
    """Cilindro deitado ao longo do X local de algo girado ry graus em Y (rodas, eixos)."""
    r = math.radians(ry)
    return rod(parent, name, (x - math.cos(r) * length / 2, y, z + math.sin(r) * length / 2),
               (x + math.cos(r) * length / 2, y, z - math.sin(r) * length / 2), d, color, mat, **kw)


def _hit(m, L, u, w, cy, sx, sy, sz, ry):
    """Hitbox em coordenadas locais (u, w) de um frame()."""
    x, z = L(u, w)
    return hitbox(m, x, cy, z, sx, sy, sz, ry=ry)


def structure_anchor(m, parent, name, x, y0, z, ry=0.0, scale=1.0, colors=None, hits=None, spec=structures):
    """Âncora da construção `name` (structures.MODELS, Task 19c) com as peças que se mexem (Pivot_/Axis_ de structures.SPIN
    e Spin de structures.RPM), o vidro e a água (Alpha_ de structures.ALPHAS) e as Hitboxes: as de structures.solid_boxes na
    escala da âncora (um número) ou, com hits, as caixas dadas no mundo (cx, cy, cz, sx, sy, sz, redondo, giro). Põe `m` em
    `parent`. spec: o módulo da tabela, com MODELS, SPIN, ALPHAS, solid_boxes e spin_attribute como o structures (a praça e o
    Ferro-Velho da Task 26: plaza)."""
    anchor(m, name, x, y0, z, ry=ry, scale=scale, colors=colors, alphas=spec.ALPHAS.get(name), parts=spec.SPIN.get(name))
    if spec.spin_attribute(name):
        m.attributes["Spin"] = spec.spin_attribute(name)
    if hits is None:
        L = frame(x, z, ry)
        hits = []
        for b in spec.solid_boxes(name):
            cx, cy, cz, sx, sy, sz, rnd = b[:7]
            wx, wz = L(cx * scale, cz * scale)
            hits.append((wx, y0 + cy * scale, wz, sx * scale, sy * scale, sz * scale, rnd, ry + (b[7] if len(b) > 7 else 0.0)))
    for cx, cy, cz, sx, sy, sz, rnd, hry in hits:
        hitbox(m, cx, cy, cz, sx, sy, sz, ry=hry, round_=rnd)
    parent.add(m)
    return m


# ------------------------------------------------------------------ carros e barcos

def car(parent, x, z, ry, color=None, y0=FLOOR, s=CAR_SCALE, rusty=False, neon=False, model=None):
    """Carro parado de brinquedo (frente para +Z local): carroceria, cabine, faixa de vidro em volta da cabine, 4 rodas,
    farol e lanterna. rusty=True: carcaça enferrujada sem vidro (o Deserto).
    Âncora do modelo CarroVelho (rusty) ou CarroHatch, CarroSeda ou CarroPicape (sorteio do RNG), desenhados em s = 1 (a escala
    da âncora é o s); Color_Body repinta a carroceria na cor do carro. Só a Hitbox (a caixa da carroceria) colide. No fim do mapa o
    carros.grow refaz cada um no tamanho do boneco, com o `spec` guardado aqui (e o modelo já sorteado)."""
    color = color or RNG.choice(CAR_COLORS)
    model = model or ("CarroVelho" if rusty else RNG.choice(CAR_MODELS))
    m = Inst("Model", "ParkedCar")
    m.spec = dict(x=x, z=z, ry=ry, color=color, y0=y0, rusty=rusty, neon=neon, model=model)
    L = frame(x, z, ry)
    body = (150, 85, 55) if rusty else color
    mat = "CorrodedMetal" if rusty else "SmoothPlastic"
    bw, bl = 4.4 * s, 8.6 * s
    yb = y0 + 0.6 * s  # fundo da carroceria
    DL(m, "CarBody", L, 0, 0, yb + 0.8 * s, bw, 1.6 * s, bl, body, mat, ry, shadow=True, exact=not rusty)
    ytop = yb + 1.6 * s
    cab_h = 1.45 * s
    DL(m, "CarCabin", L, 0, -0.5 * s, ytop - 0.05 + cab_h / 2, bw - 0.6 * s, cab_h, 4.5 * s, body, mat, ry, shadow=True, exact=not rusty)
    if not rusty:
        DL(m, "CarGlass", L, 0, -0.5 * s, ytop + 0.62 * s, bw - 0.5 * s, 0.85 * s, 4.6 * s, (60, 85, 120), "Glass", ry,
           exact=True, shadow=False)
    rw = 0.95 * s  # raio da roda
    for k in (-1, 1):
        for j in (-1, 1):
            wx, wz = L(k * (bw / 2 - 0.25 * s), j * 2.9 * s)
            _cyl_yaw(m, "Wheel", wx, y0 + rw, wz, 0.9 * s, 2 * rw, ry, WHEEL, "Slate", shadow=False)
    lamp = (255, 240, 190)
    DL(m, "Headlights", L, 0, bl / 2 + 0.05, yb + 1.0 * s, bw - 0.8 * s, 0.45 * s, 0.1, lamp, "Neon" if neon else "SmoothPlastic", ry,
       exact=True, shadow=False)
    DL(m, "Taillights", L, 0, -bl / 2 - 0.05, yb + 1.0 * s, bw - 0.8 * s, 0.4 * s, 0.1, (220, 40, 40), "Neon" if neon else "SmoothPlastic", ry,
       exact=True, shadow=False)
    anchor(m, model, x, y0, z, ry=ry, scale=s, colors=None if rusty else {"Body": color})
    hitbox(m, x, yb + 0.8 * s, z, bw, 1.6 * s, bl, ry=ry)
    parent.add(m)
    return m


# cores do casco de cada barco (Color_Casco), que contrastam com a faixa e a borda do modelo
HULL_COLORS = {
    "Lancha": [(250, 250, 250), (255, 200, 61), (46, 190, 210), (255, 140, 180)],
    "Veleiro": [(40, 110, 205), (220, 60, 50), (46, 190, 210), (120, 200, 90)],
    "BarcoPesca": [(214, 58, 48), (255, 200, 61), (46, 190, 210), (60, 150, 90)],
    "Caiaque": [(255, 140, 30), (255, 90, 80), (60, 190, 230), (120, 200, 90)],
}
DUCK = (255, 210, 40)


def boat(parent, x, z, ry, water, color=None, sail=False, kind=None):
    """Barco boiando, proa para +Z local (fase 3, Task 12): âncora do modelo `kind` do Blender (boats.BOATS: Lancha, Veleiro,
    BarcoPesca, Caiaque ou BoiaPato; sem kind, o Veleiro com vela e, sem vela, Lancha ou BarcoPesca no sorteio) com a Anchor
    no nível da água, Bob = true (balança, a Vida no mapa) e Color_Casco (a cor do casco; a boia de pato é sempre amarela).
    Só a Hitbox colide: a caixa do casco (boats.solid_boxes), para subir no barco nadando. Os blocos seguem as medidas do
    casco: casco com a quilha embaixo d'água, proa em cunha e faixa, e o que cada um tem em cima (para-brisa e motor, casa do
    leme, mastro e vela; o caiaque com o assento e o remo; o pato com a cabeça e o bico)."""
    kind = kind or ("Veleiro" if sail else RNG.choice(boats.MOTOR))
    W, z0, z1, keel, deck = boats.BOATS[kind]["hull"]
    m = Inst("Model", "Boat")
    L = frame(x, z, ry)
    yc, hh = water + (keel + deck) / 2, deck - keel  # meio e altura do casco
    top = water + deck
    colors = None
    if kind == "BoiaPato":
        DL(m, "DuckBody", L, 0, (z0 + z1) / 2, yc, W - 0.4, hh, z1 - z0, DUCK, "SmoothPlastic", ry, exact=True, shadow=True)
        hx, hz = L(0, z1 - 0.95)
        B(m, "DuckHead", hx, top + 1.75, hz, 3.0, DUCK, exact=True)
        DL(m, "DuckBeak", L, 0, z1 + 0.75, top + 1.55, 1.4, 0.5, 1.0, (255, 128, 24), "SmoothPlastic", ry, exact=True, shadow=False)
        for k in (-1, 1):
            ex, ez = L(k * 0.62, z1 + 0.27)
            B(m, "DuckEye", ex, top + 2.25, ez, 0.7, (255, 255, 255), exact=True)
        tx, tz = L(0, z0 + 0.6)
        Wg(m, "DuckTail", tx, top + 0.5, tz, 1.6, 1.0, 1.2, DUCK, ry=ry, exact=True)
    elif kind == "Caiaque":
        color = color or RNG.choice(HULL_COLORS[kind])
        colors = {"Casco": color}
        end = 1.4  # as duas pontas em cunha
        DL(m, "KayakHull", L, 0, (z0 + z1) / 2, yc, W, hh, z1 - z0 - 2 * end, color, "SmoothPlastic", ry, exact=True, shadow=True)
        for w, turn in ((z1 - end / 2, 180), (z0 + end / 2, 0)):
            bx, bz = L(0, w)
            Wg(m, "KayakEnd", bx, yc, bz, W, hh, end, color, ry=ry + turn, exact=True, shadow=False)
        DL(m, "KayakSeat", L, 0, -0.5, top + 0.05, 0.9, 0.1, 1.7, (40, 40, 46), "SmoothPlastic", ry, exact=True, shadow=False)
        r = math.radians(ry + 18)
        c = L(0.05, -0.3)
        rod(m, "KayakPaddle", (c[0] - math.sin(r) * 2.4, top + 0.18, c[1] - math.cos(r) * 2.4),
            (c[0] + math.sin(r) * 2.4, top + 0.18, c[1] + math.cos(r) * 2.4), 0.12, (255, 214, 40), exact=True, shadow=False)
    else:
        color = color or RNG.choice(HULL_COLORS[kind])
        colors = {"Casco": color}
        bow = 2.6  # a proa em cunha
        zb = z1 - bow
        DL(m, "BoatHull", L, 0, (z0 + zb) / 2, yc, W, hh, zb - z0, color, "SmoothPlastic", ry, exact=True, shadow=True)
        bx, bz = L(0, zb + bow / 2)
        Wg(m, "BoatBow", bx, yc, bz, W, hh, bow, color, ry=ry + 180, exact=True, shadow=True)
        DL(m, "BoatStripe", L, 0, (z0 + zb) / 2, top - 0.27, W + 0.1, 0.3, zb - z0 + 0.1, (40, 60, 120), "SmoothPlastic", ry,
           exact=True, shadow=False)
        if kind == "Veleiro":
            zm = 1.0
            DL(m, "BoatMast", L, 0, zm, top + 5.2, 0.3, 10.4, 0.3, (240, 240, 246), "SmoothPlastic", ry, exact=True)
            sx, sz = L(0, zm - 2.7)
            Wg(m, "BoatSail", sx, top + 6.0, sz, 0.15, 7.6, 5.0, (255, 255, 255), ry=ry, exact=True)
        elif kind == "BarcoPesca":
            DL(m, "BoatCabin", L, 0, -1.3, top + 1.2, 3.0, 2.4, 3.4, (246, 246, 242), "SmoothPlastic", ry, exact=True, shadow=True)
            DL(m, "BoatRoof", L, 0, -1.25, top + 2.55, 3.5, 0.3, 4.1, (46, 120, 205), "SmoothPlastic", ry, exact=True, shadow=True)
            DL(m, "BoatWindow", L, 0, 0.42, top + 1.55, 2.4, 0.85, 0.12, (130, 200, 240), "Glass", ry, exact=True)
            DL(m, "BoatMast", L, 0, 2.6, top + 2.8, 0.25, 5.6, 0.25, (255, 204, 40), "SmoothPlastic", ry, exact=True)
        else:  # Lancha
            DL(m, "BoatWindow", L, 0, 1.0, top + 0.45, W - 0.8, 0.9, 0.12, (150, 214, 245), "Glass", ry, exact=True)
            DL(m, "BoatSeat", L, 0, -1.6, top + 0.35, W - 0.9, 0.7, 2.6, (46, 120, 220), "SmoothPlastic", ry, exact=True, shadow=False)
            DL(m, "BoatMotor", L, 0, z0 - 0.45, top - 0.25, 0.8, 1.7, 0.8, (54, 56, 66), "SmoothPlastic", ry, exact=True, shadow=False)
    anchor(m, kind, x, water, z, ry=ry, colors=colors)
    m.attributes["Bob"] = True
    hitboxes(m, boats.solid_boxes(kind), x, water, z, ry)
    parent.add(m)
    return m


def pier(parent, x, z, ry, y0=FLOOR):
    """Píer de madeira (fase 3, Task 12): âncora do modelo Pier (boats.PIER: 4 x 24, o mar no +Z local) com a Anchor no chão
    da areia, no meio do tabuado. Os blocos: o tabuado e as estacas, até o fundo do mar (as duas da ponta do mar sobem acima
    do tabuado, onde as cordas dos barcos amarrados ficam). Só a Hitbox (o tabuado) colide; o píer não balança."""
    p = boats.PIER
    W, length, top, thick = p["width"], p["length"], p["top"], p["thick"]
    m = Inst("Model", "Pier")
    L = frame(x, z, ry)
    DL(m, "PierDeck", L, 0, 0, y0 + top - thick / 2, W, thick, length, (186, 134, 86), "WoodPlanks", ry, exact=True, shadow=True)
    bottom = y0 - 6.0
    for w in (-length / 2 + 1.0, -3.5, 3.5, length / 2 - 0.4):
        high = y0 + (top + 1.3 if w > length / 2 - 1 else top - thick)
        for k in (-1, 1):
            px, pz = L(k * (W / 2 + 0.12), w)
            C(m, "PierPost", px, (bottom + high) / 2, pz, high - bottom, 0.6, (120, 88, 58), "Wood", exact=True)
    anchor(m, "Pier", x, y0, z, ry=ry)
    hitboxes(m, boats.solid_boxes("Pier"), x, y0, z, ry)
    parent.add(m)
    return m


# ------------------------------------------------------------------ calçada

# A lixeira no tamanho do boneco (5,3 de altura; o dono: "a lixeira ... está muito pequena"): a comum fica com 3 studs de altura e a de se
# esconder com 3,9 por 2,9 de largura, para dar para acreditar que cabe alguém. BIN_R = o raio do modelo na escala 1 (models.json)
BIN_SCALE, BIN_HIDE, BIN_R = 1.7, 2.2, 0.66


def bin_(parent, x, z, y0=SIDEWALK, color=(60, 140, 90), s=BIN_SCALE):
    """Lixeira redonda com tampa, na escala s: âncora do modelo Lixeira (Color_Bin = a cor da zona); só a Hitbox (cilindro) colide."""
    m = Inst("Model", "Bin")
    C(m, "Bin", x, y0 + 0.7 * s, z, 1.5 * s, 1.1 * s, color, "Metal", shadow=False)
    C(m, "BinLid", x, y0 + 1.55 * s, z, 0.2 * s, 1.3 * s, (60, 62, 70), "Metal", shadow=False)
    anchor(m, "Lixeira", x, y0, z, scale=s, colors={"Bin": color})
    hitbox(m, x, y0 + 0.85 * s, z, 1.3 * s, 1.7 * s, 1.3 * s, round_=True)
    parent.add(m)
    return m


def hydrant(parent, x, z, y0=SIDEWALK):
    """Hidrante: âncora do modelo Hidrante; só a Hitbox (cilindro) colide."""
    m = Inst("Model", "Hydrant")
    C(m, "Hydrant", x, y0 + 0.6, z, 1.3, 0.8, (220, 50, 45), "Metal", shadow=False)
    B(m, "HydrantCap", x, y0 + 1.35, z, 0.7, (240, 200, 60), "Metal")
    C(m, "HydrantNozzle", x, y0 + 0.9, z, 0.9, 0.35, (220, 50, 45), "Metal", axis="z", shadow=False)
    anchor(m, "Hidrante", x, y0, z)
    hitbox(m, x, y0 + 0.875, z, 0.9, 1.75, 0.9, round_=True)
    parent.add(m)
    return m


def planter(parent, x, z, ry, y0=SIDEWALK, box=(190, 184, 176), leaf=None, flowers_=None):
    """Floreira de concreto na calçada: âncora do modelo Vaso (nature.py), Color_Vaso = a cor da caixa, as folhas
    (Color_Folha e os tons) e as duas flores (Color_Flor à esquerda, -X, e Color_Flor2 à direita) nas cores sorteadas. Os
    blocos: a caixa, um arbusto e duas flores. Nada colide."""
    m = Inst("Model", "Planter")
    L = frame(x, z, ry)
    D(m, "Planter", x, y0 + 0.55, z, 3.2, 1.1, 1.3, box, "Concrete", ry, shadow=False)
    leaf = leaf or RNG.choice([(70, 150, 60), (55, 125, 55)])
    B(m, "PlanterBush", x, y0 + 1.35, z, 1.5, leaf, "LeafyGrass")
    cols = flowers_ or [(255, 111, 181), (255, 200, 61), (255, 90, 80), (170, 120, 255)]
    picked = []
    for k in (-1, 1):
        fx, fz = L(k * 1.05, 0)
        picked.append(RNG.choice(cols))
        B(m, "Flower", fx, y0 + 1.25, fz, 0.75, picked[-1])
    anchor(m, "Vaso", x, y0, z, ry=ry, colors={"Vaso": box, "Flor": picked[0], "Flor2": picked[1], **nature.tones(leaf, "Folha")})
    parent.add(m)
    return m


def street_bench(parent, x, z, ry, y0=SIDEWALK, wood=(165, 112, 66), metal=(55, 58, 68)):
    """Banco de praça (assento, encosto e dois pés) com o encosto para trás (-Z local): âncora do modelo Banco a 0,88
    (o banco desenhado tem 5 de largura), com a madeira e o ferro repintados quando a zona tem as cores dela (ruas.BENCH); só a
    Hitbox (a caixa do assento) colide."""
    m = Inst("Model", "Bench")
    L = frame(x, z, ry)
    DL(m, "BenchSeat", L, 0, 0, y0 + 1.25, 4.4, 0.3, 1.4, wood, "WoodPlanks", ry)
    DL(m, "BenchBack", L, 0, -0.65, y0 + 2.1, 4.4, 1.2, 0.25, wood, "WoodPlanks", ry)
    for k in (-1, 1):
        DL(m, "BenchLeg", L, k * 1.8, -0.1, y0 + 0.55, 0.35, 1.1, 1.3, metal, "Metal", ry)
    plain = (tuple(wood), tuple(metal)) == ((165, 112, 66), (55, 58, 68))
    anchor(m, "Banco", x, y0, z, ry=ry, scale=0.88, colors=None if plain else {"Wood": wood, "Iron": metal})
    hitbox(m, x, y0 + 0.7, z, 4.4, 1.4, 1.4, ry=ry)
    parent.add(m)
    return m


SIGNAL_DARK = (52, 56, 66)  # o ferro do semáforo e da placa de rua
SIGNAL_HEAD = (36, 38, 46)
SIGNAL_LAMPS = {"Vermelho": (235, 52, 46), "Amarelo": (255, 190, 40), "Verde": (40, 220, 110)}


def traffic_light(parent, x, z, side, phase, y0=SIDEWALK):
    """Semáforo de braço da faixa de pedestre (Task 32), no lado `side` da avenida, na linha dos postes (street.TRAFFIC): a base
    e a coluna, o braço por cima da pista e a cabeça pendurada na ponta dele com as 3 lâmpadas de Neon (Vermelho, Amarelo e
    Verde, de cima para baixo, peças com esses nomes) olhando o trânsito que chega. Âncora do modelo Semaforo girada 90 * side
    (o -Z do modelo, a frente da cabeça, olha -X do lado +Z; o +X, o braço, vai para a pista), com o atributo Traffic = phase
    (a fase, 0 ou 1, a mesma nos dois da faixa: a Vida no mapa acende uma lâmpada de cada vez) e as lâmpadas como peças que se
    mexem (street.SPIN: o Swaps junta cada uma num Model com o nome dela). Só a Hitbox (a coluna) colide; nada sorteia."""
    T = street.TRAFFIC
    ry = 90.0 * side
    L = frame(x, z, ry)
    m = Inst("Model", "TrafficLight")
    bd, bh = T["base"]
    pd, ph = T["pole"]
    al, at = T["arm"]
    hw, hh, hd = T["head"]
    C(m, "SignalBase", x, y0 + bh / 2, z, bh, bd, SIGNAL_DARK, "Metal", exact=True, shadow=False)
    C(m, "SignalPole", x, y0 + ph / 2, z, ph, pd, SIGNAL_DARK, "Metal", exact=True, shadow=False)
    ax, az = L(al / 2, 0)
    D(m, "SignalArm", ax, y0 + ph - at / 2, az, al, at, at, SIGNAL_DARK, "Metal", ry, exact=True, shadow=False)
    hx, hz = L(T["head_x"], 0)
    D(m, "SignalHead", hx, y0 + ph - at - hh / 2, hz, hw, hh, hd, SIGNAL_HEAD, "SmoothPlastic", ry, exact=True, shadow=True)
    for label, ((px, py, pz), _) in street.SPIN["Semaforo"].items():
        lx, lz = L(px, pz)
        # disco deitado no eixo da cabeça (o Z do modelo, que é o X do mundo nos dois lados)
        C(m, label, lx, y0 + py, lz, T["lamp"][2], T["lamp"][0], SIGNAL_LAMPS[label], "Neon", axis="x", exact=True, shadow=False)
    m.attributes["Traffic"] = int(phase)
    return structure_anchor(m, parent, "Semaforo", x, y0, z, ry=ry, spec=street)


def street_sign(parent, x, z, name, y0=SIDEWALK, ry=0.0):
    """Placa de rua (Task 32; street.SIGN): o pé e a haste, e a placa com o texto do jogo nas duas faces (SurfaceGui): o
    nome do jogo por cima, pequeno (chave GAME_NAME), e o nome da rua embaixo (name = (texto em PT, chave STREET_*), como em
    street.STREETS: a tela troca o texto pela chave, no idioma do jogador). As cores e a letra são as da entrada da zona
    (street.LOOKS, pela chave). Âncora do modelo PlacaRua com Color_Placa e Color_Moldura (a moldura fica em volta da placa; o
    Swaps deixa a placa em blocos transparente e o texto continua). Só a Hitbox (a haste) colide; nada sorteia."""
    S = street.SIGN
    plate, border, ink, letter = street.LOOKS.get(name[1], street.PLAIN)
    font = {"hand": FONT_HAND, "fat": FONT_FAT}[letter]
    w, h, d = S["board"]
    bd, bh = S["base"]
    low = S["board_y"] - h / 2
    m = Inst("Model", "StreetSign")
    C(m, "SignBase", x, y0 + bh / 2, z, bh, bd, SIGNAL_DARK, "Metal", exact=True, shadow=False)
    C(m, "SignPole", x, y0 + low / 2, z, low, S["pole"], SIGNAL_DARK, "Metal", exact=True, shadow=False)
    board = D(m, "SignBoard", x, y0 + S["board_y"], z, w, h, d, plate, "SmoothPlastic", ry, exact=True, shadow=False)
    pad, top = S["pad"], S["top"]
    for face, gui in ((FACE_FRONT, "Gui"), (FACE_BACK, "GuiBack")):
        lines = [Inst("TextLabel", label, Position=UDim2(pad, 0, y, 0), Size=UDim2(1 - 2 * pad, 0, size, 0),
                      BackgroundTransparency=1.0, Text=text, TextScaled=True, Font=Token(font),
                      TextColor3=Color.rgb(*ink), attributes={"TextKey": k})
                 for label, y, size, text, k in (("Top", 0.0, top, "AVENIDA DO ASSALTO", "GAME_NAME"),
                                                 ("Name", top, 1 - top, *name))]
        board.add(Inst("SurfaceGui", gui, Face=Token(face), SizingMode=Token(SIZING_PPS), PixelsPerStud=24.0, LightInfluence=0.0,
                       AutoLocalize=False, children=lines))
    return structure_anchor(m, parent, "PlacaRua", x, y0, z, ry=ry, colors={"Placa": plate, "Moldura": border}, spec=street)


def bus_stop(parent, x, z, ry, y0=SIDEWALK, roof=(46, 160, 200), ad=(255, 200, 61), ad_neon=False):
    """Ponto de ônibus virado para -Z local (a pista): teto, vidro de trás, 2 colunas, banco, painel de propaganda de
    lado e a plaquinha "PONTO" (chave BUS_STOP) num poste. Âncora do modelo PontoOnibus (Color_Roof, Color_Ad); só as 3
    Hitboxes (as 2 colunas e o banco) colidem."""
    m = Inst("Model", "BusStop")
    L = frame(x, z, ry)
    DL(m, "ShelterRoof", L, 0, 0.2, y0 + 7.1, 8.6, 0.35, 3.8, roof, "Metal", ry, exact=True, shadow=True)
    DL(m, "ShelterGlass", L, 0, 1.45, y0 + 3.95, 7.6, 4.2, 0.15, (190, 225, 240), "Glass", ry, exact=True, transparency=0.45)
    for k in (-1, 1):
        DL(m, "ShelterPost", L, k * 4.0, 1.45, y0 + 3.475, 0.35, 6.95, 0.35, (70, 74, 84), "Metal", ry)
    DL(m, "ShelterBench", L, 0, 0.85, y0 + 1.3, 6.0, 0.3, 0.9, (165, 112, 66), "WoodPlanks", ry)
    DL(m, "ShelterBenchLeg", L, 0, 0.85, y0 + 0.6, 0.4, 1.1, 0.7, (70, 74, 84), "Metal", ry)
    DL(m, "ShelterAd", L, 4.25, 0.3, y0 + 3.9, 0.15, 4.0, 2.4, ad, "Neon" if ad_neon else "SmoothPlastic", ry, exact=True, shadow=False)
    px, pz = L(-5.2, -0.6)
    C(m, "BusSignPole", px, y0 + 3.4, pz, 6.8, 0.25, (70, 74, 84), "Metal", shadow=False)
    sign(m, "BusSign", px, y0 + 6.3, pz, 1.7, 1.2, 0.12, (30, 80, 160), "PONTO", (255, 255, 255), ry=ry + 90, key="BUS_STOP", back=True)
    anchor(m, "PontoOnibus", x, y0, z, ry=ry, colors={"Roof": roof, "Ad": ad})
    for k in (-1, 1):
        _hit(m, L, k * 4.0, 1.45, y0 + 3.475, 0.35, 6.95, 0.35, ry)
    _hit(m, L, 0, 0.85, y0 + 0.725, 6.0, 1.45, 0.9, ry)
    parent.add(m)
    return m


def newsstand(parent, x, z, ry, y0=FLOOR, color=(46, 120, 90)):
    """Banca de jornal virada para -Z local: caixa, toldo, balcão com revistas coloridas e letreiro (BANCA). Âncora do modelo
    Banca (Color_Body = a cor da caixa); só a Hitbox (a caixa) colide."""
    m = Inst("Model", "Newsstand")
    L = frame(x, z, ry)
    DL(m, "StandBody", L, 0, 0.4, y0 + 1.9, 5.0, 3.8, 3.2, color, "Metal", ry, shadow=True)
    DL(m, "StandRoof", L, 0, 0.1, y0 + 3.95, 5.6, 0.3, 4.2, (240, 240, 235), "Metal", ry, shadow=True)
    DL(m, "StandCounter", L, 0, -1.45, y0 + 1.1, 4.6, 0.25, 0.6, (240, 240, 235), "Metal", ry)
    for k, c in enumerate(((255, 90, 80), (255, 200, 61), (60, 190, 230), (255, 111, 181))):
        DL(m, "Magazine", L, -1.65 + k * 1.1, -1.25, y0 + 2.3, 0.85, 1.1, 0.1, c, "SmoothPlastic", ry, exact=True)
    sx, sz = L(0, -1.3)
    sign(m, "StandSign", sx, y0 + 3.35, sz, 4.6, 0.8, 0.12, (255, 200, 61), "BANCA", (30, 40, 60), ry=ry, key="NEWSSTAND")
    anchor(m, "Banca", x, y0, z, ry=ry, colors={"Body": color})
    _hit(m, L, 0, 0.4, y0 + 1.9, 5.0, 3.8, 3.2, ry)
    parent.add(m)
    return m


# ------------------------------------------------------------------ plantas

def royal_palm(parent, x, z, y0=FLOOR, s=1.0):
    """Palmeira-imperial (Bairro Nobre): tronco reto claro, palmito verde e 6 folhas caindo para fora. Âncora do modelo
    PalmeiraImperial (structures.py) na escala s, girada como as folhas (a primeira folha no -Z do modelo); só a Hitbox (o
    tronco de baixo, o bloco que colidia com s >= 0,9) colide."""
    m = Inst("Model", "RoyalPalm")
    h1, h2 = 6.5 * s, 5.5 * s
    C(m, "PalmTrunk", x, y0 + h1 / 2, z, h1, 1.5 * s, (200, 195, 185), "Concrete")
    C(m, "PalmTrunk", x, y0 + h1 + h2 / 2, z, h2, 1.25 * s, (210, 205, 195), "Concrete")
    top = y0 + h1 + h2
    C(m, "PalmCrown", x, top + 1.1 * s, z, 2.2 * s, 1.3 * s, (90, 150, 70), "LeafyGrass")
    base = RNG.uniform(0, 60)
    for k in range(6):
        ry = base + k * 60
        r = math.radians(ry)
        ox, oz = -math.sin(r) * 2.8 * s, -math.cos(r) * 2.8 * s
        Wg(m, "Frond", x + ox, top + 2.0 * s + k * 0.05, z + oz, 1.9 * s, 1.4 * s, 5.4 * s,
           RNG.choice([(50, 140, 70), (70, 160, 80), (40, 125, 65)]), "LeafyGrass", ry=ry, shadow=True)
    return structure_anchor(m, parent, "PalmeiraImperial", x, y0, z, ry=base, scale=s, hits=None if s >= 0.9 else [])


def topiary(parent, x, z, y0=FLOOR, kind="ball", pot=(240, 240, 235), leaf=(40, 110, 55)):
    """Topiaria num vaso: bola num cabo (ball) ou três bolas empilhadas (stack). Âncora do modelo TopiariaBola ou
    TopiariaTorre (structures.py); nada colide."""
    m = Inst("Model", "Topiary")
    D(m, "TopiaryPot", x, y0 + 0.6, z, 1.6, 1.2, 1.6, pot, "Marble")
    if kind == "stack":
        for k, (d, y) in enumerate(((2.2, 2.2), (1.7, 3.8), (1.2, 5.0))):
            B(m, "Topiary", x, y0 + y, z, d, leaf, "LeafyGrass")
    else:
        C(m, "TopiaryStem", x, y0 + 2.0, z, 1.8, 0.3, (110, 76, 48), "Wood")
        B(m, "Topiary", x, y0 + 3.7, z, 2.6, leaf, "LeafyGrass")
    return structure_anchor(m, parent, "TopiariaTorre" if kind == "stack" else "TopiariaBola", x, y0, z)


def tumbleweed(parent, x, z, y0=FLOOR):
    d = RNG.uniform(1.6, 2.2)
    m = Inst("Model", "Tumbleweed")
    B(m, "Tumbleweed", x, y0 + d * 0.45, z, d, (175, 135, 85), "Wood")
    a = RNG.uniform(0, 2 * math.pi)
    B(m, "Tumbleweed", x + d * 0.45 * math.cos(a), y0 + d * 0.3, z + d * 0.45 * math.sin(a), d * 0.6, (160, 120, 75), "Wood")
    enfeites.tumbleweed(m, x, y0, z, d, a)  # parte E, Task 3: o modelo BolaMato (nada colide)
    parent.add(m)


# ------------------------------------------------------------------ praia (fase 3, Task 15)

def _beach(m, parent, name, x, y0, z, ry=0.0, colors=None):
    """Âncora do modelo da praia `name` (beach.MODELS) com as Hitboxes de beach.solid_boxes; põe `m` em `parent`."""
    anchor(m, name, x, y0, z, ry=ry, colors=colors)
    hitboxes(m, beach.solid_boxes(name), x, y0, z, ry)
    parent.add(m)
    return m


def beach_chair(parent, x, z, ry, color, y0=FLOOR):
    """Espreguiçadeira (cabeceira para +Z local): âncora do modelo CadeiraPraia (beach.py), Color_Lona = a cor do pano.
    Os blocos: assento, encosto em cunha e pés. Nada colide."""
    m = Inst("Model", "BeachChair")
    L = frame(x, z, ry)
    DL(m, "ChairSeat", L, 0, 0.1, y0 + 0.55, 1.7, 0.3, 4.6, color, "Fabric", ry, exact=True)
    bx, bz = L(0, 1.7)
    Wg(m, "ChairBack", bx, y0 + 0.7 + 0.8, bz, 1.7, 1.6, 1.4, color, "Fabric", ry=ry, exact=True)
    DL(m, "ChairLegs", L, 0, 0.1, y0 + 0.22, 1.4, 0.45, 4.0, (240, 240, 240), "Metal", ry)
    return _beach(m, parent, "CadeiraPraia", x, y0, z, ry=ry, colors={"Lona": color})


def umbrella(parent, x, z, color, y0=FLOOR):
    """Guarda-sol fincado na areia: âncora do modelo GuardaSol (beach.py), Color_Gomo = a cor dos gomos. Os blocos: o pau,
    o disco na cor e o miolo branco. Nada colide."""
    m = Inst("Model", "BeachUmbrella")
    C(m, "UmbrellaPole", x, y0 + 3.3, z, 6.6, 0.4, (240, 240, 240), shadow=False)
    C(m, "Umbrella", x, y0 + 6.6, z, 0.6, 8, color, exact=True, shadow=True)
    C(m, "UmbrellaTop", x, y0 + 7.05, z, 0.3, 4, (255, 255, 255), exact=True)
    return _beach(m, parent, "GuardaSol", x, y0, z, colors={"Gomo": color})


def lifeguard_tower(parent, x, z, side, y0=FLOOR):
    """Torre de salva-vidas no lado `side` (+1/-1 em Z) da praia, virada para o mar: âncora do modelo TorreSalvaVidas
    (beach.py) com o -Z do modelo para o mar. Os blocos: 4 pernas, o posto, a cabine vermelha, o telhado em duas águas, a
    escada do lado da calçada e a bandeira no mastro. Só as Hitboxes (as 4 pernas) colidem."""
    m = Inst("Model", "LifeguardTower")
    for dx, dz in ((-2, -2), (-2, 2), (2, -2), (2, 2)):
        D(m, "TowerLeg", x + dx, y0 + 3, z + dz, 0.5, 6, 0.5, (250, 250, 250), "Wood", exact=True)
    D(m, "TowerDeck", x, y0 + 6.2, z, 5.6, 0.4, 5.6, (230, 230, 230), "WoodPlanks", shadow=True)
    D(m, "TowerCabin", x, y0 + 7.9, z, 4.4, 3, 4.4, (240, 60, 50), shadow=True)
    Wg(m, "TowerRoof", x, y0 + 10.15, z - 1.3, 5.4, 1.5, 2.6, (250, 250, 250), ry=0, exact=True)
    Wg(m, "TowerRoof", x, y0 + 10.15, z + 1.3, 5.4, 1.5, 2.6, (250, 250, 250), ry=180, exact=True)
    D(m, "TowerLadder", x, y0 + 3.1, z - side * 3.0, 1.6, 6.2, 0.3, (200, 170, 120), "WoodPlanks")
    C(m, "FlagPole", x + 2.5, y0 + 6.4 + 3.5, z + 2.5, 7, 0.25, (230, 230, 230), shadow=False)
    D(m, "Flag", x + 2.5, y0 + 12.6, z + 3.5, 0.1, 1.2, 1.8, (255, 200, 61), exact=True)
    return _beach(m, parent, "TorreSalvaVidas", x, y0, z, ry=0 if side < 0 else 180)


def beach_hut(parent, x, z, side, wall, trim, y0=FLOOR):
    """Quiosque de praia no lado `side` (+1/-1 em Z), com a frente para a pista: âncora do modelo QuiosquePraia (beach.py)
    com o -Z do modelo para a pista, Color_Parede = a cor das paredes (wall). Os blocos: o corpo, o telhado de palha em
    duas águas, a porta, o toldo listrado (trim e branco) e três pranchas fincadas na areia. Só a Hitbox (o corpo) colide."""
    m = Inst("Model", "BeachHut")
    zf = z - side * 5
    D(m, "HutBody", x, y0 + 3, z, 10, 6, 10, wall)
    for k, ry in ((-1, 0), (1, 180)):
        Wg(m, "HutRoof", x, y0 + 6 + 1.6, z + k * 3.25, 12.6, 3.2, 6.5, (210, 175, 110), "Fabric", ry=ry, shadow=True)
    D(m, "HutDoor", x, y0 + 0.1 + 2.2, zf - side * 0.15, 3, 4.4, 0.3, trim, exact=True)
    awning(m, x, y0 + 5.2, zf - side * 1.6, 8, 3, [trim, (255, 255, 255)], ry=0 if side > 0 else 180)
    for k, c in enumerate(((46, 214, 200), (255, 111, 181), (255, 200, 61))):
        D(m, "Surfboard", x + 6.0 + k * 0.9, y0 + 2.6, zf - side * (0.8 + 0.4 * k), 0.8, 5.4, 0.25, c, exact=True, ry=8 * (k - 1))
    return _beach(m, parent, "QuiosquePraia", x, y0, z, ry=0 if side > 0 else 180, colors={"Parede": wall})


def sandcastle(parent, x, z, y0=FLOOR):
    """Castelo de areia: âncora do modelo CasteloAreia (beach.py). Os blocos: dois degraus de areia e a bandeirinha. Nada
    colide."""
    m = Inst("Model", "Sandcastle")
    D(m, "Castle", x, y0 + 0.8, z, 4, 1.6, 4, (230, 205, 140), "Sand", shadow=False)
    D(m, "Castle", x, y0 + 2.0, z, 2.4, 0.9, 2.4, (230, 205, 140), "Sand")
    D(m, "CastleFlag", x, y0 + 3.0, z, 0.5, 1.1, 0.1, (255, 90, 80), exact=True)
    return _beach(m, parent, "CasteloAreia", x, y0, z)


def volley_net(parent, x, z, y0=FLOOR):
    """Rede de vôlei de praia ao longo de Z, com a bola na areia: âncora do modelo RedeVolei (beach.py). Os blocos: os 2
    postes, a rede e a bola. Só as Hitboxes (os postes) colidem."""
    m = Inst("Model", "VolleyNet")
    for k in (-1, 1):
        D(m, "NetPost", x, y0 + 2.4, z + k * 5, 0.4, 4.8, 0.4, (250, 250, 250), exact=True)
    D(m, "Net", x, y0 + 3.6, z, 0.1, 1.6, 9.6, (250, 250, 250), exact=True, transparency=0.2)
    B(m, "Ball", x + 3, y0 + 0.6, z + 1, 1.2, (255, 200, 61), exact=True)
    return _beach(m, parent, "RedeVolei", x, y0, z)


def beach_plant(parent, x, z, y0=FLOOR, colors=((255, 140, 180), (255, 220, 120))):
    """Planta da areia: âncora do modelo PlantaPraia (beach.py), Color_Flor e Color_Folha = as cores sorteadas. Os blocos:
    o tufo de flores do decor.flower_tuft (2 flores). Nada colide."""
    m = Inst("Model", "BeachPlant")
    flower, leaf, _, _ = flower_tuft(m, x, z, y0, 2, 0.8, colors=list(colors))
    return _beach(m, parent, "PlantaPraia", x, y0, z, colors={"Flor": flower, "Folha": leaf})


# ------------------------------------------------------------------ varal de luzes (em todo o mapa)

def string_lights(parent, p0, p1, colors, sag=2.2, bulbs=8):
    """Varal de lâmpadas entre dois pontos altos, o cabo caindo `sag` no meio (não colide). Fase 3, Task 21 (spec A.6h): em
    trechos iguais de neon.VARAL["bulbs"] lâmpadas (round(bulbs / 4) trechos, pelo menos 1), cada um a âncora do modelo VaralLuz
    (cabo curvo, bocal e lâmpada de vidro com brilho) no meio da corda do trecho, inclinada ao longo dela (tilt), esticada no X
    (a corda) e no Y (o quanto o cabo cai no meio do trecho), com Color_Lampada1..4 = a cor de cada lâmpada (as de antes, na
    ordem). Os blocos: 2 cabos por trecho (num varal de 2 trechos, os 4 de antes, sorteando a mesma cor) e as lâmpadas.
    Cada trecho balança inteiro em volta da corda (Sway = neon.SWAY graus, Task 24: a Vida no mapa)."""
    per = neon.VARAL["bulbs"]
    n = max(1, round(bulbs / per))

    def at(t):
        return (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t - sag * 4 * t * (1 - t), p0[2] + (p1[2] - p0[2]) * t)

    for k in range(n):
        a, mid, b = at(k / n), at((k + 0.5) / n), at((k + 1) / n)
        m = Inst("Model", "StringLights")
        rod(m, "LightCable", a, mid, neon.VARAL["cable"], (30, 30, 40), "Metal", shadow=False)
        rod(m, "LightCable", mid, b, neon.VARAL["cable"], (30, 30, 40), "Metal", shadow=False)
        cols = []
        for j in range(per):
            i = k * per + j
            x, y, z = at((i + 0.5) / (n * per))
            cols.append(colors[i % len(colors)])
            B(m, "LightBulb", x, y - neon.VARAL["drop"], z, neon.VARAL["ball"], cols[-1], "Neon", exact=True)
        chord = [b[i] - a[i] for i in range(3)]
        flat = math.hypot(chord[0], chord[2])
        length = math.hypot(flat, chord[1])
        drop = (a[1] + b[1]) / 2 - mid[1]
        anchor(m, "VaralLuz", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, ry=math.degrees(math.atan2(-chord[2], chord[0])),
               tilt=math.degrees(math.atan2(chord[1], flat)), scale=(length / neon.VARAL["length"], drop / neon.VARAL["sag"], 1.0),
               colors={f"Lampada{j + 1}": c for j, c in enumerate(cols)}, alphas=neon.ALPHAS["VaralLuz"])
        m.attributes["Sway"] = neon.SWAY
        parent.add(m)


# ------------------------------------------------------------------ marcos das zonas

def _landmark(m, name, x, y0, z, ry=0.0, scale=1.0, colors=None, alphas=None):
    """Âncora do marco `name` (landmarks.MODELS) com as Hitboxes da base e os atributos das peças que se mexem (Pivot_ e
    Axis_ de landmarks.SPIN, Spin de landmarks.RPM) e do relógio (Clock)."""
    anchor(m, name, x, y0, z, ry=ry, scale=scale, colors=colors, alphas=alphas, parts=landmarks.SPIN.get(name))
    if landmarks.spin_attribute(name):
        m.attributes["Spin"] = landmarks.spin_attribute(name)
    if name in landmarks.CLOCK:
        m.attributes["Clock"] = True
    hitboxes(m, landmarks.solid_boxes(name), x, y0, z, ry, scale)


def clock_tower(parent, x, z, ry, y0=FLOOR):
    """Torre do relógio do Bairro (marco: aparece da praça). Frente (relógio) para -Z local e de lado para -X local.
    Âncora do modelo TorreRelogio (um mostrador em cada face, os ponteiros são peças que se mexem: Pivot_/Axis_ de cada
    Ponteiro... e Clock = true, landmarks.SPIN); só as Hitboxes (o pedestal e o corpo) colidem."""
    m = Inst("Model", "ClockTower")
    L = frame(x, z, ry)
    brick, cream, roof = (185, 85, 60), (245, 232, 200), (200, 60, 50)
    D(m, "TowerBase", x, y0 + 1.0, z, 9, 2.0, 9, (200, 195, 185), "Concrete", ry, shadow=True)
    D(m, "TowerBody", x, y0 + 2.0 + 11, z, 7, 22, 7, brick, "Brick", ry, shadow=True)
    D(m, "TowerBand", x, y0 + 13.5, z, 7.4, 0.8, 7.4, cream, "Concrete", ry, shadow=True)
    D(m, "TowerCornice", x, y0 + 24.4, z, 8.2, 0.8, 8.2, cream, "Concrete", ry, shadow=True)
    D(m, "TowerTop", x, y0 + 24.8 + 2.6, z, 6.2, 5.2, 6.2, cream, "Concrete", ry, shadow=True)
    for u, w, face in ((0, -3.15, 0), (-3.15, 0, 90)):
        cx, cz = L(u, w)
        rr = math.radians(ry + face)
        # mostrador: disco branco com aro dourado, ponteiros às 3 horas
        ax = (-math.sin(rr), -math.cos(rr))  # normal da face (para fora)
        rod(m, "ClockRim", (cx, y0 + 27.4, cz), (cx + ax[0] * 0.3, y0 + 27.4, cz + ax[1] * 0.3), 4.6, (255, 200, 61), "Metal", exact=True)
        rod(m, "ClockFace", (cx, y0 + 27.4, cz), (cx + ax[0] * 0.45, y0 + 27.4, cz + ax[1] * 0.45), 3.9, (250, 248, 240), exact=True)
        hx, hz = cx + ax[0] * 0.55, cz + ax[1] * 0.55
        D(m, "ClockHand", hx, y0 + 28.15, hz, 0.25, 1.6, 0.1, (40, 40, 48), ry=ry + face, exact=True)
        rx, rz = hx + math.cos(rr) * 0.6, hz - math.sin(rr) * 0.6
        D(m, "ClockHand", rx, y0 + 27.4, rz, 1.4, 0.25, 0.12, (40, 40, 48), ry=ry + face, exact=True)
    rtop = y0 + 30.0
    for k, rr in ((1, 180), (-1, 0)):  # cada água sobe para o meio (a cunha sobe para o seu +Z local)
        wx, wz = L(0, k * 1.85)
        Wg(m, "TowerRoof", wx, rtop + 2.0, wz, 7.4, 4.0, 3.7, roof, ry=ry + rr, shadow=True)
    C(m, "TowerSpire", x, rtop + 4.0 + 1.8, z, 3.6, 0.4, (255, 200, 61), "Metal", exact=True, shadow=False)
    B(m, "TowerBall", x, rtop + 7.8, z, 1.0, (255, 200, 61), "Metal", exact=True)
    _landmark(m, "TorreRelogio", x, y0, z, ry)
    parent.add(m)
    return m


def ferris_wheel(parent, x, z, ry=0.0, y0=FLOOR, r=17.0, n=12):
    """Roda-gigante da Praia (marco): roda no plano do X local (de frente para o seu Z local, girada ry em Y), aro de
    neon, raios, 12 cabines coloridas penduradas, eixo e dois cavaletes. Âncora do modelo RodaGigante (desenhado com
    r = 17; a escala da âncora é r / 17): a Roda (o aro, os raios e as cápsulas) é a peça que se mexe (Pivot_Roda,
    Axis_Roda e Spin = "Roda:0.5"); só as Hitboxes (a plataforma e o pé de cada cavalete) colidem."""
    m = Inst("Model", "FerrisWheel")
    L = frame(x, z, ry)
    hy = y0 + r + 5.0
    cols = [(255, 90, 80), (255, 200, 61), (46, 214, 200), (255, 111, 181), (60, 150, 240), (255, 150, 60)]
    D(m, "WheelBase", x, y0 + 0.6, z, 2 * r * 0.75, 1.2, 9, (200, 195, 185), "Concrete", ry, shadow=True)
    for k in (-1, 1):
        for j in (-1, 1):
            bx, bz = L(j * r * 0.62, k * 3.2)
            tx, tz = L(0, k * 1.4)
            rod(m, "WheelLeg", (bx, y0 + 1.0, bz), (tx, hy, tz), 1.0, (240, 240, 245), "Metal")
    a0, a1 = L(0, -2.2), L(0, 2.2)
    rod(m, "WheelAxle", (a0[0], hy, a0[1]), (a1[0], hy, a1[1]), 1.6, (200, 200, 210), "Metal")
    h0, h1 = L(0, -0.5), L(0, 0.5)
    rod(m, "WheelHub", (h0[0], hy, h0[1]), (h1[0], hy, h1[1]), 3.2, (255, 200, 61), "Metal", exact=True)
    pts = []
    for k in range(n):
        ang = 2 * math.pi * k / n
        px, pz = L(r * math.cos(ang), 0)
        pts.append((px, hy + r * math.sin(ang), pz))
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        rod(m, "WheelRim", a, b, 0.7, (255, 111, 181), "Neon", exact=True, shadow=False)
        rod(m, "WheelSpoke", (x, hy, z), a, 0.3, (245, 245, 250), "Metal", shadow=False)
        D(m, "Gondola", a[0], a[1] - 1.6, a[2], 3.0, 2.5, 2.6, cols[k % len(cols)], "SmoothPlastic", ry, exact=True, shadow=True)
    _landmark(m, "RodaGigante", x, y0, z, ry, scale=r / landmarks.WHEEL["r"])
    parent.add(m)
    return m


def gas_pylon(parent, x, z, ry, y0=FLOOR, arrow_dir=1):
    """Placa alta de beira de estrada do Posto (marco do Deserto): dois postes, placa com GASOLINA (chave ROAD_GAS)
    virada para a pista (-Z local) e seta de neon apontando para o posto (arrow_dir = +1 ou -1 em u).
    Âncora do modelo TotemPosto (o totem de preços, com a seta para +u); o texto GASOLINA continua na placa em blocos (o
    Swaps deixa a peça transparente e o texto aparece na frente do painel creme do modelo). Com arrow_dir = -1 a âncora
    esconde a seta do modelo (Alpha_Seta = 1) e a seta em blocos fica fora da âncora. Só as Hitboxes (a base e os postes)
    colidem."""
    m = Inst("Model", "GasPylon")
    L = frame(x, z, ry)
    for k in (-1, 1):
        px, pz = L(k * 3.5, 0)
        C(m, "PylonPole", px, y0 + 11, pz, 22, 1.0, (200, 200, 205), "Metal")
    D(m, "PylonBoard", x, y0 + 25, z, 13, 6.4, 1.0, (200, 60, 50), "SmoothPlastic", ry, exact=True, shadow=True)
    sx, sz = L(0, -0.55)
    sign(m, "PylonSign", sx, y0 + 25.4, sz, 12, 4.4, 0.1, (255, 245, 220), "GASOLINA", (200, 60, 50), ry=ry, key="ROAD_GAS", back=False)
    DL(m, "PylonNeonTop", L, 0, -0.6, y0 + 28.35, 13.2, 0.3, 0.2, (255, 200, 61), "Neon", ry, exact=True)
    DL(m, "PylonNeonBottom", L, 0, -0.6, y0 + 21.65, 13.2, 0.3, 0.2, (255, 200, 61), "Neon", ry, exact=True)
    arrow = m if arrow_dir > 0 else parent  # a seta do modelo aponta para +u: a do outro lado fica em blocos
    DL(arrow, "ArrowShaft", L, -arrow_dir * 1.0, -0.6, y0 + 19.0, 7, 1.0, 0.3, (255, 200, 61), "Neon", ry, exact=True)
    ax_, az_ = L(arrow_dir * 3.6, -0.6)
    Wg(arrow, "ArrowHead", ax_, y0 + 19.0, az_, 0.3, 2.4, 2.2, (255, 200, 61), "Neon", ry=ry - arrow_dir * 90, exact=True)
    _landmark(m, "TotemPosto", x, y0, z, ry, alphas=None if arrow_dir > 0 else {"Seta": 1.0})
    parent.add(m)
    return m


def windmill(parent, x, z, ry, y0=FLOOR):
    """Cata-vento de fazenda (Deserto): 4 pernas inclinadas, travessas, plataforma, rotor de frente para -Z local e leme.
    Âncora do modelo Moinho: as Pas (a roda de pás) são a peça que se mexe (Pivot_Pas, Axis_Pas e Spin = "Pas:3"); só as
    Hitboxes (o pé de cada perna e a bomba d'água) colidem."""
    m = Inst("Model", "Windmill")
    L = frame(x, z, ry)
    top = y0 + 20
    for k in (-1, 1):
        for j in (-1, 1):
            bx, bz = L(k * 3.2, j * 3.2)
            tx, tz = L(k * 0.7, j * 0.7)
            rod(m, "MillLeg", (bx, y0, bz), (tx, top, tz), 0.45, (120, 110, 100), "Metal")
    for f in (0.35, 0.68):
        w = 3.2 - 2.5 * f
        D(m, "MillBrace", x, y0 + 20 * f, z, 2 * w + 0.5, 0.3, 2 * w + 0.5, (120, 110, 100), "Metal", ry, shadow=False)
    D(m, "MillDeck", x, top + 0.2, z, 2.6, 0.4, 2.6, (150, 110, 70), "WoodPlanks", ry)
    D(m, "MillPost", x, top + 1.1, z, 0.5, 1.6, 0.5, (60, 60, 70), "Metal", ry)
    hx, hz = L(0, -1.6)
    rd = math.radians(ry)
    nx, nz = -math.sin(rd), -math.cos(rd)
    rod(m, "MillRotor", (hx, top + 2.4, hz), (hx + nx * 0.3, top + 2.4, hz + nz * 0.3), 9.0, (245, 245, 240), "Metal")
    for (sx, sy, off) in ((8.6, 0.6, 0.4), (0.6, 8.6, 0.46)):  # as pás em profundidades diferentes (sem faces coincidentes)
        D(m, "MillBlade", hx + nx * off, top + 2.4, hz + nz * off, sx, sy, 0.15, (200, 60, 50), ry=ry, exact=True)
    rod(m, "MillHub", (hx, top + 2.4, hz), (hx + nx * 0.8, top + 2.4, hz + nz * 0.8), 1.4, (60, 60, 70), "Metal")
    DL(m, "MillBody", L, 0, 0.1, top + 2.4, 1.0, 1.0, 3.4, (60, 60, 70), "Metal", ry)
    DL(m, "MillTail", L, 0, 3.6, top + 2.6, 0.15, 2.2, 3.6, (245, 245, 240), "Metal", ry)
    _landmark(m, "Moinho", x, y0, z, ry)
    parent.add(m)
    return m


def neon_spire(parent, x, z, y0=FLOOR, h=92.0):
    """Torre de TV da Cidade Neon (marco, aparece de longe): haste escura, anéis de neon, mirante e antena com luz.
    Âncora do modelo TorreNeon (desenhado com h = 92; a escala da âncora é h / 92); só as Hitboxes (o pódio e a haste)
    colidem."""
    m = Inst("Model", "NeonSpire")
    D(m, "SpireBase", x, y0 + 2.0, z, 14, 4.0, 14, (40, 40, 56), "Concrete", shadow=True)
    shaft = h * 0.86 + 1.0  # a haste termina dentro do mirante
    C(m, "SpireShaft", x, y0 + 4 + shaft / 2, z, shaft, 4.4, (44, 44, 62), "Concrete", shadow=True)
    for k, (f, c) in enumerate(((0.28, (46, 230, 214)), (0.5, (163, 91, 255)), (0.72, (255, 111, 181)))):
        C(m, "SpireRing", x, y0 + 4 + h * f, z, 0.7, 9.0 - k * 1.2, c, "Neon", exact=True, shadow=False)
    pod = y0 + 4 + h * 0.86
    C(m, "SpirePod", x, pod, z, 6.0, 15, (50, 50, 70), "Metal", shadow=True)
    C(m, "SpirePodNeon", x, pod, z, 1.0, 15.4, (46, 230, 214), "Neon", exact=True, shadow=False)
    C(m, "SpirePodTop", x, pod + 3.6, z, 1.2, 10, (60, 60, 80), "Metal", shadow=True)
    C(m, "SpireAntenna", x, pod + 4.2 + 9, z, 18, 0.8, (180, 180, 190), "Metal", shadow=False)
    B(m, "SpireLight", x, pod + 4.2 + 18.6, z, 1.6, (255, 60, 80), "Neon", exact=True)
    _landmark(m, "TorreNeon", x, y0, z, scale=h / landmarks.SPIRE["h"])
    parent.add(m)
    return m


def obelisk(parent, x, z, y0=FLOOR, gold=(255, 200, 61)):
    """Obelisco de mármore com ponta dourada no meio de um chafariz redondo (marco do Bairro Nobre). Âncora do modelo
    Obelisco (a água e os jatos com Alpha_, landmarks.ALPHAS; outro dourado repinta o Dourado do modelo); só as Hitboxes
    (a bacia, o pedestal e o pé do obelisco) colidem."""
    m = Inst("Model", "Obelisk")
    C(m, "ObeliskBasin", x, y0 + 0.7, z, 1.4, 20, (235, 235, 240), "Marble")
    C(m, "ObeliskWater", x, y0 + 1.45, z, 0.2, 18.4, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    D(m, "ObeliskPlinth", x, y0 + 3.0, z, 7, 6.0, 7, (240, 238, 232), "Marble", shadow=True)
    D(m, "ObeliskBand", x, y0 + 6.25, z, 7.4, 0.5, 7.4, gold, "Metal", exact=True, shadow=True)
    y = y0 + 6.5
    for k, (w, hh) in enumerate(((4.4, 10), (3.8, 10), (3.2, 10))):
        D(m, "ObeliskShaft", x, y - 0.05 * k + hh / 2, z, w, hh, w, (245, 243, 238), "Marble", shadow=True)
        y += hh - 0.05
    for k, rr in ((1, 180), (-1, 0)):  # 0,05 mais larga que a haste de cima (sem faces coincidentes)
        Wg(m, "ObeliskTip", x, y - 0.15 + 1.6, z + k * 0.825, 3.3, 3.2, 1.65, gold, "Metal", ry=rr, exact=True, shadow=True)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        C(m, "ObeliskJet", x + 6.2 * math.cos(a), y0 + 2.2, z + 6.2 * math.sin(a), 1.6, 0.5, (170, 235, 250), "Glass", exact=True,
          transparency=0.35, shadow=False)
    _landmark(m, "Obelisco", x, y0, z, colors=None if tuple(gold) == (255, 200, 61) else {"Dourado": gold},
              alphas=landmarks.ALPHAS["Obelisco"])
    parent.add(m)
    return m


def topiary_arch(parent, x, z, ry, y0=FLOOR, leaf=(40, 105, 55), flower=(255, 111, 181)):
    """Arco de cerca viva (como nas artes do Bairro Nobre), com as flores na frente (-Z local): âncora do modelo
    ArcoCercaViva (nature.py), Color_Flor = a cor das flores e as folhas (Color_Folha e os tons). Os blocos: dois pilares de
    folhas, a viga em cima e flores. Só as Hitboxes (os pilares, nature.solid_boxes) colidem."""
    m = Inst("Model", "TopiaryArch")
    L = frame(x, z, ry)
    for k in (-1, 1):
        DL(m, "HedgeArch", L, k * 3.0, 0, y0 + 3.0, 1.6, 6.0, 1.6, leaf, "LeafyGrass", ry, shadow=True)
        fx, fz = L(k * 3.0, -0.75)
        B(m, "ArchFlower", fx, y0 + 4.2, fz, 0.8, flower, exact=True)
    DL(m, "HedgeArch", L, 0, 0, y0 + 6.7, 7.6, 1.4, 1.8, leaf, "LeafyGrass", ry, shadow=True)
    for k in (-1, 0, 1):
        fx, fz = L(k * 2.4, -0.85)
        B(m, "ArchFlower", fx, y0 + 6.6, fz, 0.8, flower if k else (255, 255, 255), exact=True)
    anchor(m, "ArcoCercaViva", x, y0, z, ry=ry, colors={"Flor": flower, **nature.tones(leaf, "Folha")})
    hitboxes(m, nature.solid_boxes("ArcoCercaViva"), x, y0, z, ry)
    parent.add(m)
    return m


def balustrade(parent, x0, x1, z, y0=SIDEWALK, gold=(255, 200, 61)):
    """Balaustrada baixa de mármore ao longo de X (Bairro Nobre): rodapé, corrimão e pilares com bola dourada nas pontas
    (não colide: é enfeite da beira da calçada). Fase 3 (Task 19c): entre os pilares das pontas, trechos iguais de mais ou
    menos BALUSTER["piece"] (de centro a centro de pilar), cada um uma âncora do modelo Balaustrada esticada no X (o pilar
    de cada ponta do trecho fica no modelo), com os blocos dele: o rodapé, os balaústres e o corrimão do trecho e o pilar
    da esquerda (o último também o da direita). Nos pilares do meio, o rodapé, os balaústres e o corrimão de cada trecho
    acabam dentro do pilar, cada um num ponto (sem faces coincidentes). As cores sorteadas uma vez e na ordem de antes (o
    rodapé, os balaústres, o corrimão e os dois pilares das pontas; os pilares do meio pegam a do primeiro)."""
    base, spindles, rail = vary((235, 232, 225), RNG), vary((240, 238, 232), RNG), vary((245, 243, 238), RNG)
    pillars = [vary((245, 243, 238), RNG) for _ in range(2)]
    p0, p1 = x0 + 0.55, x1 - 0.55
    n = max(1, round((p1 - p0) / structures.BALUSTER["piece"]))
    step = (p1 - p0) / n
    for i in range(n):
        a, b = p0 + i * step, p0 + (i + 1) * step
        m = Inst("Model", "Balustrade")
        for name, cy, sy, sz, c, end, inset in (("BalBase", 0.2, 0.4, 0.7, base, 0.1, 0.2),
                                                ("BalSpindles", 0.9, 1.1, 0.3, spindles, 0.3, 0.3),
                                                ("BalRail", 1.55, 0.3, 0.6, rail, 0.1, 0.1)):
            lo, hi = (x0 + end if i == 0 else a + inset), (x1 - end if i == n - 1 else b - inset)
            D(m, name, (lo + hi) / 2, y0 + cy, z, hi - lo, sy, sz, c, "Marble", shadow=False, exact=True)
        for x, c in [(a, pillars[0])] + ([(b, pillars[1])] if i == n - 1 else []):
            D(m, "BalPillar", x, y0 + 0.925, z, 1.0, 1.95, 1.0, c, "Marble", shadow=False, exact=True)
            B(m, "BalBall", x, y0 + 2.2, z, 0.7, gold, "Metal", exact=True)
        structure_anchor(m, parent, "Balaustrada", (a + b) / 2, y0, z, scale=(step / structures.BALUSTER["piece"], 1.0, 1.0), hits=[])


def pump_island(parent, x, z, ry, y0=FLOOR):
    """Ilha de bomba de gasolina: meio-fio, bomba vermelha com tela e mangueira. Os blocos não colidem: as Hitboxes da ilha e
    das bombas são da âncora CoberturaPosto (gas_canopy)."""
    L = frame(x, z, ry)
    DL(parent, "PumpIsland", L, 0, 0, y0 + 0.4, 2.2, 0.8, 7.0, (220, 220, 225), "Concrete", ry, shadow=False)
    for k in (-1, 1):
        DL(parent, "GasPump", L, 0, k * 1.9, y0 + 0.8 + 1.6, 1.5, 3.2, 1.1, (200, 60, 50), "SmoothPlastic", ry, shadow=True,
           exact=True)
        DL(parent, "GasPumpScreen", L, 0.8, k * 1.9, y0 + 0.8 + 2.4, 0.1, 0.8, 0.8, (46, 230, 160), "Neon", ry, exact=True)
        DL(parent, "GasPumpTop", L, 0, k * 1.9, y0 + 0.8 + 3.35, 1.7, 0.3, 1.3, (255, 245, 220), "SmoothPlastic", ry, exact=True)


def gas_canopy(parent, x, z, ry, w=24.0, d=14.0, y0=FLOOR, color=(200, 60, 50)):
    """Cobertura do posto (de frente para a pista): 4 colunas, laje branca com faixa vermelha e luz embaixo, duas ilhas de
    bomba. Âncora do modelo CoberturaPosto (structures.py, desenhado com w x d = CANOPY); só as Hitboxes (as colunas, as
    ilhas e as bombas, os blocos que colidiam) colidem. A luz (PointLight) fica no bloco da faixa de luz."""
    m = Inst("Model", "GasCanopy")
    L = frame(x, z, ry)
    hgt = 8.2
    for k in (-1, 1):
        for j in (-1, 1):
            DL(m, "CanopyPost", L, k * (w / 2 - 3), j * (d / 2 - 2.5), y0 + hgt / 2, 0.9, hgt, 0.9, (235, 235, 240), "Metal", ry)
    DL(m, "CanopyRoof", L, 0, 0, y0 + hgt + 0.6, w, 1.2, d, (250, 250, 250), "SmoothPlastic", ry, shadow=True)
    DL(m, "CanopyStripe", L, 0, 0, y0 + hgt + 0.55, w + 0.2, 0.6, d + 0.2, color, "SmoothPlastic", ry, exact=True, shadow=False)
    glow = DL(m, "CanopyLight", L, 0, 0, y0 + hgt - 0.08, w - 4, 0.12, 1.2, (255, 250, 230), "Neon", ry, exact=True)
    light(glow, (255, 245, 220), 26.0, 1.0)
    for k in (-1, 1):
        pump_island(m, *L(k * (w / 2 - 7.5), 0), ry, y0)
    return structure_anchor(m, parent, "CoberturaPosto", x, y0, z, ry=ry, scale=w / structures.CANOPY[0])


def parking_lines(parent, x0, x1, z0, z1, n, y=OVERLAY):
    """Faixas brancas de estacionamento (camada fina em cima do asfalto): n vagas ao longo de X."""
    step = (x1 - x0) / n
    for k in range(n + 1):
        D(parent, "ParkingLine", x0 + k * step, y + 0.03, (z0 + z1) / 2, 0.35, 0.06, abs(z1 - z0), (235, 235, 230), exact=True, shadow=False)


def trampoline(parent, x, z, y0=FLOOR):
    """Trampolim de parquinho (fase 3, Task 14): âncora do modelo Trampolim (trampolines.py). A versão em blocos é a base, a
    borda e a lona redondas; só a Hitbox (o cilindro da base até a altura da lona) colide. A lona é a peça que se mexe
    (Pivot_Lona, Axis_Lona: o servidor afunda ela com o Effect Bounce) e a peça fantasma Bounce em cima dela (CanTouch
    ligado, atributo Trampoline = true, sem colisão nem consulta) é o que o Trampolines (servidor) escuta."""
    t = trampolines
    m = Inst("Model", "Trampoline")
    top = t.MAT_TOP
    C(m, "TrampolineBase", x, y0 + 0.8, z, 1.6, t.DIAMETER - 0.8, (120, 130, 152), "Metal", exact=True, shadow=True)
    C(m, "TrampolinePad", x, y0 + top - 0.2, z, 0.6, t.DIAMETER, (232, 56, 60), exact=True, shadow=True)
    C(m, "TrampolineMat", x, y0 + top - 0.1, z, 0.2, 2 * t.MAT_RADIUS, (60, 150, 240), exact=True, shadow=False)
    anchor(m, t.MODEL, x, y0, z, parts=t.SPIN[t.MODEL])
    hitboxes(m, t.solid_boxes(), x, y0, z)
    cx, cy, cz, d, h = t.bounce_box()
    pad = common.part("Bounce", (h, d, d), CF.angles(x + cx, y0 + cy, z + cz, 0, 0, math.radians(90)), (255, 255, 255), shape=CYL,
                      collide=False, transparency=1, CanTouch=True, CanQuery=False, CastShadow=False)
    common.BOXES[-1] = ("Bounce", (x + cx, y0 + cy, z + cz), (d, h, d), 0.0, "invisible")
    pad.attributes["Trampoline"] = True
    m.add(pad)
    parent.add(m)
    return m


# ------------------------------------------------------------------ construções (fase 3, Task 19c)

def water_tank(parent, x, z, y0=FLOOR):
    """Caixa-d'água do Deserto: 4 pernas de madeira, o tanque redondo, o telhado em cone e a escada (+X). Âncora do modelo
    CaixaDagua (structures.py); só as Hitboxes (as pernas e o tanque, os blocos que colidiam) colidem."""
    m = Inst("Model", "WaterTank")
    for dx, dz in ((-3, -3), (-3, 3), (3, -3), (3, 3)):
        D(m, "TankLeg", x + dx, y0 + 6, z + dz, 0.6, 12, 0.6, (120, 90, 70), "Wood", shadow=True)
    C(m, "WaterTank", x, y0 + 15, z, 6, 9, (110, 160, 190), "Metal", shadow=True)
    C(m, "TankRoof", x, y0 + 18.6, z, 1.2, 10, (190, 100, 70), "Metal", shadow=True)
    C(m, "TankRoofTop", x, y0 + 19.7, z, 1.0, 4, (190, 100, 70), "Metal")
    D(m, "TankLadder", x + 4.7, y0 + 8, z, 0.3, 16, 1.4, (90, 70, 60), "Metal")
    return structure_anchor(m, parent, "CaixaDagua", x, y0, z)


def adobe_house(parent, x, z, w, d, side, wall, k, y0=FLOOR):
    """Casinha de adobe da vila do Deserto (corpo w x 6,4 x d) no lado `side` (+1/-1 em Z), com a porta, a janela e o toldo
    listrado na frente (para a pista). Âncora do modelo CasaVila1 (k par) ou CasaVila2 (k ímpar), esticada em x e z para o
    corpo (structures.VILLA), com o -Z do modelo para a pista e Color_Parede = a cor sorteada da parede; só a Hitbox (o
    corpo, o bloco que colidia) colide."""
    m = Inst("Model", "AdobeHouse")
    zf = z - side * d / 2
    body = D(m, "AdobeBody", x, y0 + 3.2, z, w, 6.4, d, wall, "Sandstone")
    D(m, "AdobeRoof", x, y0 + 6.4 + 0.4, z, w + 1, 0.8, d + 1, (170, 90, 65), "Sandstone", shadow=True)
    D(m, "Door", x, y0 + 2.5, zf - side * 0.15, 3, 5, 0.3, (110, 70, 45), "Wood")
    D(m, "Window", x + w / 3.2, y0 + 4, zf - side * 0.15, 2.4, 2, 0.3, (90, 60, 45), "Wood", attributes={"NightGlow": True})
    awning(m, x, y0 + 5.4, zf - side * 1.3, 4.6, 2.4, [(90, 150, 80), (240, 230, 200)], ry=0 if side > 0 else 180)
    c = body.props["Color"]
    W, H, Dp = structures.VILLA
    return structure_anchor(m, parent, f"CasaVila{1 + k % 2}", x, y0, z, ry=0 if side > 0 else 180, scale=(w / W, 1.0, d / Dp),
                            colors={"Parede": (c.r, c.g, c.b)}, hits=[(x, y0 + 3.2, z, w, 6.4, d, False, 0.0)])


def desert_wall(parent, x, z, y0=FLOOR):
    """Muro de arenito com o arco do Deserto (o arco de pedra em blocos: 2 pilares e a viga em cima). Âncora do modelo
    MuroDeserto (structures.py); só as Hitboxes (os 2 pilares, os blocos que colidiam, girados como eles) colidem."""
    m = Inst("Model", "DesertWall")
    for k in (-1, 1):
        D(m, "ArchRock", x + k * 9, y0 + 7, z, 6, 14, 7, (200, 110, 75), "Sandstone", ry=k * 4, shadow=True)
    D(m, "ArchRock", x, y0 + 15.5, z, 26, 4.2, 6.4, (210, 120, 80), "Sandstone", ry=2, shadow=True)
    D(m, "ArchRock", x - 2, y0 + 18.2, z + 0.4, 15, 1.6, 4.6, (220, 135, 85), "Sandstone", ry=5, shadow=True)
    return structure_anchor(m, parent, "MuroDeserto", x, y0, z)


def carousel(parent, x, z, gold, y0=FLOOR):
    """Carrossel do Bairro Nobre (o gazebo em blocos: o chão redondo, 6 colunas, o teto dourado e o topo). Âncora do modelo
    Carrossel (structures.py): o Giro (o tablado e os cavalinhos) é a peça que roda (Pivot_Giro, Axis_Giro e Spin); só as
    Hitboxes (as 6 colunas, os blocos que colidiam) colidem."""
    m = Inst("Model", "Carousel")
    C(m, "GazeboFloor", x, y0 + 0.3, z, 0.6, 11, (240, 240, 235), "Marble")
    for k in range(6):
        a = k * math.pi / 3
        C(m, "GazeboColumn", x + 4.4 * math.cos(a), y0 + 3.6, z + 4.4 * math.sin(a), 6.6, 0.7, (250, 250, 250), "Marble")
    C(m, "GazeboRoof", x, y0 + 7.3, z, 0.8, 11.4, gold, "Metal", exact=True)
    C(m, "GazeboRoofTop", x, y0 + 8.1, z, 0.8, 6, (240, 240, 235), "Marble")
    return structure_anchor(m, parent, "Carrossel", x, y0, z)


def nobre_fountain(parent, x, z, gold, y0=FLOOR):
    """Chafariz do Bairro Nobre: a bacia de mármore com a água, a coluna, a taça e a bola douradas. Âncora do modelo
    FonteNobre (structures.py; a água com Alpha_); só as Hitboxes (a bacia e a coluna, os blocos que colidiam) colidem."""
    m = Inst("Model", "Fountain")
    C(m, "FountainBasin", x, y0 + 0.7, z, 1.4, 12, (235, 235, 240), "Marble")
    C(m, "FountainWater", x, y0 + 1.45, z, 0.2, 10.4, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    C(m, "FountainPillar", x, y0 + 3.4, z, 4, 1.6, (235, 235, 240), "Marble")
    C(m, "FountainBowl", x, y0 + 5.6, z, 0.6, 5, gold, "Metal", exact=True)
    B(m, "FountainTop", x, y0 + 6.5, z, 1.4, gold, "Metal", exact=True)
    return structure_anchor(m, parent, "FonteNobre", x, y0, z)


def mansion_gate(parent, x, gz, side, gold, hedge, y0=FLOOR):
    """Portão dourado na frente da mansão (ao longo de X, em z = gz): 2 pilares de mármore com bola dourada, 7 grades e 2
    trilhos; `hedge(k)` põe a cerca viva do lado k (-1/+1) em `parent`, fora da âncora, na ordem de antes (depois do pilar
    desse lado). Âncora do modelo PortaoMansao (structures.py) com o -Z para a pista; só as Hitboxes (os pilares e as
    grades, os blocos que colidiam) colidem."""
    m = Inst("Model", "Gate")
    for k in (-1, 1):
        D(m, "GatePillar", x + k * 5.2, y0 + 3, gz, 1.6, 6, 1.6, (245, 245, 240), "Marble")
        B(m, "GatePillarBall", x + k * 5.2, y0 + 6.6, gz, 1.4, gold, "Metal", exact=True)
        hedge(k)
    for k in range(7):
        D(m, "GateBar", x - 3.3 + k * 1.1, y0 + 2.4, gz, 0.3, 4.6, 0.3, gold, "Metal", exact=True)
    D(m, "GateRail", x, y0 + 4.85, gz, 8.6, 0.4, 0.4, gold, "Metal", exact=True)
    D(m, "GateRail", x, y0 + 0.7, gz, 8.6, 0.3, 0.35, gold, "Metal", exact=True)
    return structure_anchor(m, parent, "PortaoMansao", x, y0, gz, ry=0 if side > 0 else 180)


def picket_fence(parent, cx, zy, k, u0, u1, trim, y0=FLOOR):
    """Um lado (k = -1/+1) da cerca branca de ripas da casinha do Bairro, de cx + k * u0 (o pilar do portãozinho) até
    cx + k * u1 (a ponta), em z = zy. Âncora do modelo CercaBranca esticada no X (structures.FENCE), com o pilar do portão no
    -X do modelo (girada 180 no lado k = -1). Nada colide (como os blocos)."""
    m = Inst("Model", "PicketFence")
    fx = cx + k * (u0 + u1) / 2
    D(m, "FenceRail", fx, y0 + 1.45, zy, u1 - u0, 0.3, 0.25, trim, "WoodPlanks", shadow=False)
    D(m, "FenceBoard", fx, y0 + 0.75, zy, u1 - u0 - 0.1, 0.9, 0.2, trim, "WoodPlanks", shadow=False)
    D(m, "FencePost", cx + k * u0, y0 + 1.0, zy, 0.45, 2.0, 0.45, trim, "WoodPlanks")
    D(m, "FencePost", cx + k * (u1 - 0.15), y0 + 0.95, zy, 0.4, 1.9, 0.4, trim, "WoodPlanks")
    return structure_anchor(m, parent, "CercaBranca", fx, y0, zy, ry=0 if k > 0 else 180,
                            scale=((u1 - u0) / structures.FENCE["length"], 1.0, 1.0), hits=[])


def playground(parent, x, z, y0=FLOOR):
    """Parquinho do Bairro: o escorregador (a torre em x - 3 e a rampa para +X) e os 2 balanços (em x + 6 e x + 9,5). Âncora do
    modelo Parquinho (structures.py); só as Hitboxes (os postes dos balanços, os blocos que colidiam) colidem."""
    m = Inst("Model", "Playground")
    D(m, "SlideDeck", x - 3, y0 + 4, z, 3, 0.5, 3, (255, 200, 61), exact=True, shadow=True)
    for dx, dz in ((-1.3, -1.3), (-1.3, 1.3), (1.3, -1.3), (1.3, 1.3)):
        D(m, "SlideLeg", x - 3 + dx, y0 + 1.9, z + dz, 0.3, 3.8, 0.3, (60, 120, 220), "Metal", exact=True)
    Wg(m, "Slide", x + 1.5, y0 + 2.0, z, 2.2, 3.8, 6, (60, 190, 230), ry=-90, exact=True, shadow=True)
    for dx in (6.0, 9.5):
        D(m, "SwingPost", x + dx, y0 + 2.6, z - 2.6, 0.35, 5.2, 0.35, (255, 90, 80), "Metal", exact=True)
        D(m, "SwingPost", x + dx, y0 + 2.6, z + 2.6, 0.35, 5.2, 0.35, (255, 90, 80), "Metal", exact=True)
        D(m, "SwingBar", x + dx, y0 + 5.35, z, 0.35, 0.3, 5.6, (255, 90, 80), "Metal", exact=True)
        D(m, "SwingSeat", x + dx, y0 + 1.3, z, 1.4, 0.2, 0.7, (255, 200, 61), exact=True)
        D(m, "SwingRope", x + dx, y0 + 3.3, z, 0.12, 3.9, 0.12, (60, 60, 60))
    return structure_anchor(m, parent, "Parquinho", x, y0, z)


def boardwalk(parent, px, z0, z1):
    """Passarela de madeira da calçada (z0) até a ponta do píer na areia (z1), em x = px: o tabuado, os corrimãos e os
    postes. Âncora do modelo Passarela (structures.py; ao longo de Z, esticada no comprimento) com o pé no fundo do tabuado;
    só a Hitbox (o tabuado, o bloco que colidia: anda-se nele) colide."""
    m = Inst("Model", "Boardwalk")
    D(m, "Boardwalk", px, 0.2, (z0 + z1) / 2, 4.6, 0.8, abs(z1 - z0), (175, 130, 85), "WoodPlanks", shadow=False)
    for k in (-1, 1):
        D(m, "BoardwalkRail", px + k * 2.45, 1.6, (z0 + z1) / 2, 0.3, 0.3, abs(z1 - z0) - 6, (240, 240, 235), "Wood", shadow=False)
        for t in (0.06, 0.5, 0.94):
            D(m, "BoardwalkPost", px + k * 2.45, 0.9, z0 + (z1 - z0) * t, 0.4, 1.6, 0.4, (240, 240, 235), "Wood")
    length = abs(z1 - z0)
    return structure_anchor(m, parent, "Passarela", px, -0.2, (z0 + z1) / 2, scale=(1.0, 1.0, length / structures.BOARDWALK[2]),
                            hits=[(px, 0.2, (z0 + z1) / 2, 4.6, 0.8, length, False, 0.0)])


# ------------------------------------------------------------------ Cidade Neon caprichada (fase 3, Task 21)

def neon_blade(parent, bx, by, bz, text, key, color, side):
    """Letreiro de bandeira de um prédio de neon (world.neon_tower): a placa com o texto do jogo dos dois lados e as 2 faixas de
    neon, saindo da fachada do prédio do lado `side` para a pista. Âncora do modelo LetreiroNeon (neon.py; a moldura do
    Blender, spec A.6h) no centro da placa, com o +X do modelo para a pista (o -X encosta nas lajes), Color_Neon = a cor do
    neon e Blink = "Neon" (a Vida no mapa pisca); nada colide (como os blocos). Não sorteia nada."""
    m = Inst("Model", "NeonLetreiro")
    bl, bh, bt = neon.LETREIRO["board"]
    nl, nh, nt, ny = neon.LETREIRO["neon"]
    sign(m, "BladeSign", bx, by, bz, bl, bh, bt, (24, 22, 36), text, color, ry=90, key=key, back=True, shadow=True)
    for dy in (-ny, ny):
        D(m, "BladeNeon", bx, by + dy, bz, nt, nh, nl, color, "Neon", exact=True, shadow=False)
    anchor(m, "LetreiroNeon", bx, by, bz, ry=90 if side > 0 else -90, colors={"Neon": color})
    m.attributes["Blink"] = "Neon"
    parent.add(m)
    return m


def billboard(parent, x, z, side, text, colors, y0=FLOOR, key=None):
    """Outdoor de poste da Cidade Neon virado para a pista (lado `side`): a tela com o texto do jogo (key: a chave do Strings), na letra
    gordinha, branca com borda azul-noite (se lê em qualquer cor de tela); a moldura atrás, o poste,
    a faixa de neon embaixo e (novas, sem sortear) as 3 luminárias em cima. Âncora do modelo Outdoor (neon.py) com
    Color_Tela = a cor sorteada do painel, Color_Neon = a do neon e Blink = "Neon"; só a Hitbox (o poste, o bloco que
    colidia) colide. Sorteia o mesmo que os blocos de antes (world.biome_neon)."""
    m = Inst("Model", "Outdoor")
    ry = 0 if side > 0 else 180
    L = frame(x, z, ry)
    pw, ph, pt, py = neon.OUTDOOR["panel"]
    fw, fh, ft, fz = neon.OUTDOOR["frame"]
    sw, sh, sd, sz = neon.OUTDOOR["post"]
    c = RNG.choice(colors)
    D(m, "BillboardPost", x, y0 + sh / 2, z + side * sz, sw, sh, sd, (60, 60, 75), "Metal", shadow=True)
    D(m, "BillboardFrame", x, y0 + py, z + side * fz, fw, fh, ft, (40, 40, 52), "Metal", shadow=True)
    sign(m, "Billboard", x, y0 + py, z, pw, ph, pt, c, text, (255, 255, 255), ry=ry, key=key, font=FONT_FAT, stroke=(28, 22, 64))
    nw, nh, nd, ny, nz = neon.OUTDOOR["neon"]
    glow = RNG.choice(colors)
    D(m, "BillboardNeon", x, y0 + ny, z + side * nz, nw, nh, nd, glow, "Neon", exact=True, shadow=False)
    lw, lh, ld, ly, lz = neon.OUTDOOR["lamp"]
    for u in neon.OUTDOOR["lamps"]:
        DL(m, "BillboardLamp", L, u, lz, y0 + ly, lw, lh, ld, (60, 60, 75), "Metal", ry, exact=True, shadow=False)
    anchor(m, "Outdoor", x, y0, z, ry=ry, colors={"Tela": c, "Neon": glow})
    m.attributes["Blink"] = "Neon"
    hitbox(m, x, y0 + sh / 2, z + side * sz, sw, sh, sd)
    parent.add(m)
    return m


def hologram(parent, k, x, y0, z, ry=0.0):
    """Holograma do telhado de um prédio de neon (k = 1 diamante, 2 raio, 3 estrela): o projetor redondo com o anel de neon e,
    em cima, o desenho de neon translúcido (nos blocos, uma bola). Âncora do modelo Holograma<k> (neon.py) com o Holo que gira
    (Spin) e sobe e desce (Hover) em volta do eixo Y (Pivot_Holo, Axis_Holo), Alpha_Holo e Alpha_Feixe; nada colide (fica no
    telhado). Não sorteia nada."""
    name = f"Holograma{k}"
    m = Inst("Model", "Hologram")
    r, h = neon.HOLO["base"]
    color = neon.HOLO["colors"][k]
    C(m, "HoloBase", x, y0 + h / 2, z, h, 2 * r, (40, 40, 56), "Metal", exact=True, shadow=False)
    C(m, "HoloRing", x, y0 + h + 0.075, z, 0.15, 2 * r - 0.4, color, "Neon", exact=True, shadow=False)
    B(m, "Holo", x, y0 + neon.HOLO["center"], z, neon.HOLO["ball"], color, "Neon", exact=True, shadow=False, transparency=0.5)
    anchor(m, name, x, y0, z, ry=ry, alphas=neon.ALPHAS[name], parts=neon.SPIN[name])
    m.attributes["Spin"] = neon.spin_attribute(name)
    m.attributes["Hover"] = neon.hover_attribute(name)
    parent.add(m)
    return m


def searchlight(parent, x, y0, z, ry, phase, scale=1.0):
    """Holofote do telhado de um prédio de neon: a base redonda, o garfo e o canhão virado para o céu (para -Z local), na
    escala `scale`. Âncora do modelo Holofote (neon.py) com a cabeça que gira em volta do eixo Y (Pivot_Cabeca, Axis_Cabeca), o
    atributo Sky = `phase` (o ângulo de saída, em graus: a Vida no mapa varre o céu com o feixe, de um lado para o outro) e o
    Attachment Beam na Anchor, na altura do eixo do canhão (de onde o feixe sai); nada colide. Não sorteia nada."""
    m = Inst("Model", "Searchlight")
    L = frame(x, z, ry)
    r, h = (v * scale for v in neon.SPOT["base"])
    py = neon.SPOT["pivot"] * scale
    length, radius = (v * scale for v in neon.SPOT["barrel"])
    C(m, "SpotBase", x, y0 + h / 2, z, h, 2 * r, (44, 44, 60), "Metal", exact=True, shadow=False)
    for k in (-1, 1):
        DL(m, "SpotYoke", L, k * (radius + 0.2 * scale), 0, y0 + (h + py + 0.3 * scale) / 2, 0.25 * scale, py + 0.3 * scale - h,
           0.6 * scale, (60, 60, 76), "Metal", ry, exact=True, shadow=False)
    up = math.radians(neon.SPOT["tilt"])
    back, front = L(0, math.cos(up) * length / 2), L(0, -math.cos(up) * length / 2)
    rod(m, "SpotBarrel", (back[0], y0 + py - math.sin(up) * length / 2, back[1]), (front[0], y0 + py + math.sin(up) * length / 2, front[1]),
        2 * radius, (230, 230, 240), "Metal", exact=True, shadow=False)
    ghost = anchor(m, "Holofote", x, y0, z, ry=ry, scale=scale, parts=neon.SPIN["Holofote"])
    ghost.add(Inst("Attachment", "Beam", CFrame=CF(0, py, 0)))
    m.attributes["Sky"] = float(phase)
    parent.add(m)
    return m


def food_stall(parent, x, z, ry, color, y0=FLOOR):
    """Barraquinha de lanche de rua da Cidade Neon, com a frente (o balcão) para -Z local (a pista): o carrinho, os 4 postes,
    o toldo, as 3 lanternas e o letreiro LANCHES (o texto do jogo, chave NEON_SNACKS) na cor de neon `color`. Âncora do modelo
    BarracaLanche (neon.py) com Color_Toldo e Color_Neon = `color` e Blink = "Neon"; só a Hitbox (o carrinho com o balcão)
    colide. Não sorteia nada."""
    m = Inst("Model", "FoodStall")
    L = frame(x, z, ry)
    bw, bh, bd, bz = neon.STALL["body"]
    rw, ryy, rt, rd = neon.STALL["roof"]
    DL(m, "StallBody", L, 0, bz, y0 + bh / 2, bw, bh, bd, (60, 56, 80), "SmoothPlastic", ry, exact=True, shadow=True)
    DL(m, "StallRoof", L, 0, bz - 0.1, y0 + ryy, rw, rt, rd, color, "SmoothPlastic", ry, exact=True, shadow=True)
    low = ryy - rt / 2
    for u, w in neon.STALL["posts"]:
        DL(m, "StallPost", L, u, w, y0 + (bh + low) / 2, 0.24, low - bh, 0.24, (230, 230, 235), "Metal", ry, exact=True)
    sw, sh, st, sy, sz = neon.STALL["sign"]
    gx, gz = L(0, sz)
    sign(m, "StallSign", gx, y0 + sy, gz, sw, sh, st, (24, 22, 36), "LANCHES", color, ry=ry, key="NEON_SNACKS")
    for u, yy, w in neon.STALL["lanterns"]:
        lx, lz = L(u, w)
        B(m, "StallLantern", lx, y0 + yy, lz, neon.STALL["lantern_d"], color, "Neon", exact=True)
    anchor(m, "BarracaLanche", x, y0, z, ry=ry, colors={"Toldo": color, "Neon": color})
    m.attributes["Blink"] = "Neon"
    hx, hz = L(0, bz)
    hitbox(m, hx, y0 + bh / 2, hz, bw, bh, bd, ry=ry)
    parent.add(m)
    return m
