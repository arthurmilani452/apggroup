"""
As zonas 6 a 8 bonitas sem abrir (parte E, Task 5). Elas continuam fechadas ("Em breve"): a barreira do fim da zona 5 segue sólida,
de um muro ao outro, e atrás dela não há loja, item, prompt nem polícia. O que muda é o que se vê:

  o portal     um arco amarelo na frente da barreira (portal): o modelo ArcoEmBreve (art/blender/PortalEmBreve.py, o único modelo novo
               desta tarefa: dois pilares nas calçadas, fora das pistas dos pedestres, o arco de tubo e as lâmpadas coloridas) e o
               letreiro "NOVAS ZONAS" (TextKey SOON_PORTAL, em PT e EN; o "EM BREVE" da placa da barreira, SOON, fica onde estava,
               embaixo). Nada dele colide: a barreira de trás é que fecha a avenida
  as praças    cada praça (o chão de cada zona fechada) leva canteiros, árvores, tufos, tocos, pedras e, no Vulcão, as poças de
               lava, espalhados até o chão vazio acabar (fill); e as obras que já existiam (o prédio em obra de cada zona) ganham a
               cerca de obra colorida (cavaletes e cones) na frente, como um canteiro de obra de verdade (fence_sites)

Tudo é âncora de troca (swap.anchor) de um modelo que o mapa já tem (ArvoreAlta, ArvoreFlorida, TufoFlores e Toco da Task 2, Canteiro,
Pedra, PocaLava da Task 3, Cavalete e Cone das obras; o arco do portal é o único modelo novo), cada um com uma versão em blocos enxuta por baixo (poucas peças: o teto de
peças do celular sobrou pouco), então sem o modelo nada some. Só o tronco das árvores colide (a Hitbox redonda, como no gramado).

Nada aqui sorteia do RNG do mapa: o lugar sai do maior buraco vazio da praça, e o tipo, o giro, o tamanho e as cores saem de uma conta
fixa do lugar (enfeites.mix), os blocos levam cor exata (exact). O resto do mapa sai igual, com ou sem esta parte.
"""
import math

import lawn
import nature
import obras
from common import ANCHORS, BOXES, MAP
from decor import B, C, D, FLOOR, rod, sign
from enfeites import between, lava_look, lava_pool, mix
from rbxlx import Inst
from swap import anchor, hitboxes

X0, ZL = MAP["AvenueStartX"], MAP["ZoneLength"]
ZONES = (6, 7, 8)
X_EDGE = 6.0  # das pontas da zona
Z_LO, Z_HI = 28.0, 240.0  # o chão da praça: |z| de 28 (atrás da calçada) a 240
STEP = 4.0  # a grade de conta do chão (a mesma do test_em_breve)
SEE = 20.0  # "o chão sem nada": nada (peça do mapa) num raio de 20 studs
PARTS_CAP = 345  # as peças que a praça e o portal podem gastar juntas (o celular está a poucas centenas do teto de 10.000)
CLEAR = 0.8  # folga até uma peça que já está no mapa
APART = 3.0  # folga entre duas peças novas
NEAR = 110.0  # até aqui da avenida (|z|) é o que se vê da barreira e da pista: as peças grandes (árvores e canteiros) ficam aqui; o fundo leva só peças leves
LIGHT = 350  # (as peças de até tantos triângulos)
MIN_GAP = 8.0  # o menor buraco (folga até o que já existe) que ainda ganha uma peça

# o que cada tipo tem: o pé (raio, na escala 1), o alcance (o que ocupa de verdade, na escala 1, a copa das árvores incluída) e a faixa
# de escala; o modelo de cada um
KINDS = {
    "ArvoreAlta": dict(model="ArvoreAlta", foot=0.7, reach=3.4, scale=(1.1, 1.6)),
    "ArvoreFlorida": dict(model="ArvoreFlorida", foot=0.75, reach=4.3, scale=(1.1, 1.6)),
    "Tufo": dict(model="TufoFlores", foot=1.2, reach=1.2, scale=(2.2, 3.0)),
    "Toco": dict(model="Toco", foot=1.1, reach=1.1, scale=(1.8, 2.5)),
    "Canteiro": dict(model="Canteiro", foot=3.9, reach=4.2, scale=(1.0, 1.5)),
    "Pedra": dict(model="Pedra1", foot=1.4, reach=1.4, scale=(2.2, 3.8)),
    "Poca": dict(model="PocaLava", foot=7.0, reach=7.0, scale=(0.9, 1.0)),
}
# quanto cada tipo entra em cada zona (a Task 2 e as outras: Centro Financeiro, de canteiros e árvores de rua; Montanha, de pinheiros
# de folha escura, tocos e pedras; Vulcão, de poças de lava, pedras e tocos de mato queimado)
THEME = {
    6: {"ArvoreAlta": 0.2, "ArvoreFlorida": 0.2, "Canteiro": 0.2, "Tufo": 0.4},
    7: {"ArvoreAlta": 0.3, "ArvoreFlorida": 0.15, "Toco": 0.2, "Pedra": 0.25, "Tufo": 0.1},
    8: {"Poca": 0.3, "Pedra": 0.35, "Toco": 0.2, "ArvoreAlta": 0.1, "Tufo": 0.05},
}
LEAVES = {6: [(70, 150, 60), (90, 170, 70), (55, 125, 55), (110, 180, 75)],
          7: [(40, 95, 70), (52, 110, 84), (36, 84, 66), (60, 120, 96)],
          8: [(88, 70, 52), (104, 74, 48), (70, 60, 52), (120, 84, 50)]}
BLOSSOMS = {6: [(255, 150, 200), (250, 240, 245), (255, 205, 130), (205, 170, 255)],
            7: [(245, 248, 255), (215, 230, 248), (235, 225, 250)],
            8: [(255, 140, 60), (240, 96, 56), (255, 176, 84)]}
FLOWERS = {6: [(255, 111, 181), (255, 200, 61), (255, 90, 80), (170, 120, 255), (255, 255, 255), (255, 150, 60)],
           7: [(255, 255, 255), (190, 215, 245), (170, 120, 255), (255, 200, 61)],
           8: [(255, 150, 60), (255, 96, 40), (255, 200, 61), (255, 120, 90)]}
ROCKS = {6: (125, 120, 112), 7: (170, 178, 192), 8: (60, 45, 45)}
BARK = (112, 78, 50)
SOIL, BORDER = (105, 75, 52), (200, 195, 185)
LAVA = (255, 90, 30)  # a cor da lava do Vulcão (Config.Zones, a 2ª cor)
SALT = {"kind": 200, "ry": 210, "scale": 220, "color": 230, "color2": 240}

# a cerca de obra: o cavalete (o meio da tábua vermelha e branca fica no meio do modelo) e o cone
FENCE = dict(step=7.0, back=15.0, cones=11.5)
SHARE = {6: 0.44, 7: 0.24, 8: 0.32}  # quanto das peças de cada zona (a 6 tem mais chão aberto e peças maiores; a 7 já tinha os pinheiros)
PORTAL_PARTS = 17  # as peças do portal (o test_em_breve confere)
TRIS_CAP = 34000  # e os triângulos que a praça e o portal podem gastar juntos (o mapa dentro dos muros tem até 1.200.000 e sobrou pouco)
PORTAL_TRIS = 588
# os triângulos de cada modelo com que as praças foram montadas (o models.json de quando a Task 5 rodou; a Pedra é a mais pesada das três):
# a revisão final da parte E deixou a ArvoreAlta, a ArvoreFlorida, o Tufo e o Toco mais leves sem mexer nas praças, então esta conta (a
# da cota TRIS_CAP) continua a favor do celular; o test_em_breve confere que nenhum é menos que o modelo de hoje
TRIS = {"ArvoreAlta": 752, "ArvoreFlorida": 812, "Tufo": 272, "Toco": 340, "Canteiro": 872, "Pedra": 192, "Poca": 304, "Cavalete": 356,
        "Cone": 252}
PARTS = {"ArvoreAlta": 4, "ArvoreFlorida": 4, "Tufo": 3, "Toco": 2, "Canteiro": 3, "Pedra": 2, "Poca": 2}


# ---------------------------------------------------------------------------------------------------- o portal

BULBS = [(255, 232, 120), (255, 120, 180), (120, 232, 255), (255, 160, 60)]  # as 4 cores das lâmpadas (LuzAmarela, LuzRosa, LuzAzul, LuzLaranja)
PORTAL = dict(x=2.8, z=25.0, h=24.0, rise=6.0, tube=1.6, pillar=2.2, sign=(46.0, 4.8, 0.5), sign_y=19.4, segments=5)
YELLOW, DARK = (255, 200, 61), (40, 40, 48)


def portal(parent, bx):
    """O portal "Em breve" na frente da barreira (a face dela do lado da zona 5, em x = bx - 1): o arco amarelo, âncora do modelo
    ArcoEmBreve (art/blender/PortalEmBreve.py: os 2 pilares de topo redondo nos pés de concreto, o arco de tubo e as 11 lâmpadas de
    neon), com a versão em blocos por baixo (os pilares, o arco em 5 tubos e 6 lâmpadas); e o letreiro NOVAS ZONAS (TextKey
    SOON_PORTAL) entre os pilares, fora da âncora (uma tábua em blocos com o texto do jogo: o Swaps esconde os blocos de dentro dela).
    Os pilares ficam nas calçadas, a PORTAL["z"] da avenida, fora das pistas dos pedestres (que andam a 19,5). Nada colide. O Model
    SoonPortal fica no `parent` (o Map)."""
    P = PORTAL
    m = Inst("Model", "SoonPortal")
    arch = Inst("Model", "SoonArch")
    x = bx - P["x"]
    for k in (-1, 1):
        z = k * P["z"]
        D(arch, "PortalFoot", x, FLOOR + 0.5, z, 3.6, 1.04, 3.6, (175, 175, 180), "Concrete", exact=True, shadow=False)
        C(arch, "PortalPillar", x, FLOOR + 1.0 + (P["h"] - 1.0) / 2, z, P["h"] - 1.0, P["pillar"], YELLOW, "Metal", exact=True)
    top = FLOOR + P["h"]
    pts = []
    for i in range(P["segments"] + 1):
        u = -1 + 2 * i / P["segments"]
        pts.append((x, top + P["rise"] * (1 - u * u), u * P["z"]))
    for a, b in zip(pts, pts[1:]):
        rod(arch, "PortalArc", a, b, P["tube"], YELLOW, "Metal", exact=True)
    for i, (px, py, pz) in enumerate(pts):  # as lâmpadas do arco (acesas: Neon), cada uma de uma cor
        B(arch, "PortalBulb", px - 1.0, py, pz, 1.2, BULBS[i % len(BULBS)], "Neon", exact=True, shadow=False)
    anchor(arch, "ArcoEmBreve", x, FLOOR, 0.0)
    m.add(arch)
    sw, sh, sd = P["sign"]
    sign(m, "PortalSign", x - 0.2, FLOOR + P["sign_y"], 0, sw, sh, sd, DARK, "NOVAS ZONAS", YELLOW, ry=90, key="SOON_PORTAL", shadow=False)
    parent.add(m)
    return m


# ---------------------------------------------------------------------------------------------------- as peças

def _pick(zone, n, near=True):
    """O tipo da peça de número n da zona (a ordem em que as peças entram, uma conta para perto da avenida e outra para o fundo): do tema
    da zona (no fundo, só os tipos leves: LIGHT), pela conta fixa (o embaralhado de inteiros do número e da zona: o tipo não depende do lugar
    da grade, que repete números redondos)."""
    theme = {k: w for k, w in THEME[zone].items() if near or TRIS[k] <= LIGHT}
    u = between(n, zone * 2 + (0 if near else 1), SALT["kind"], 0.0, sum(theme.values()))
    acc = 0.0
    for kind, w in theme.items():
        acc += w
        if u < acc:
            return kind
    return next(iter(theme))


def _look(kind, zone, x, z):
    """O giro, a escala e as cores de uma peça, tudo da conta fixa do lugar."""
    ry = round(between(x, z, SALT["ry"], 0.0, 360.0), 1)
    lo, hi = KINDS[kind]["scale"]
    s = round(between(x, z, SALT["scale"], lo, hi), 2)
    pick = lambda pal, salt: pal[mix(x, z, salt) % len(pal)]  # noqa: E731
    if kind == "ArvoreAlta":
        return ry, s, nature.tones(pick(LEAVES[zone], SALT["color"]), "Folha")
    if kind == "ArvoreFlorida":  # (as folhas dela são só a Folha e a FolhaEscura: não tem FolhaClara)
        greens = nature.tones(pick(LEAVES[zone], SALT["color2"]), "Folha")
        return ry, s, {**nature.tones(pick(BLOSSOMS[zone], SALT["color"]), "Copa"), "Folha": greens["Folha"], "FolhaEscura": greens["FolhaEscura"]}
    if kind == "Tufo":
        flor = pick(FLOWERS[zone], SALT["color"])
        other = pick(FLOWERS[zone], SALT["color2"])
        return ry, s, {"Flor": flor, "Flor2": other, **nature.tones(pick(LEAVES[zone], SALT["color2"]), "Folha")}
    if kind == "Canteiro":
        pal = FLOWERS[zone]
        return (ry // 90) * 90.0, s, {f"Flor{n}" if n > 1 else "Flor": pal[mix(x, z, SALT["color"] + n) % len(pal)] for n in (1, 2, 3)}
    if kind == "Pedra":
        return ry % 90, s, nature.tones(ROCKS[zone], "Pedra")
    if kind == "Poca":
        return between(x, z, SALT["ry"], -14.0, 14.0), s, {"Lava": LAVA}
    return ry, s, {}


def _blocks(m, kind, zone, x, z, ry, s, colors):
    """A versão em blocos de uma peça (poucas peças, de cor exata), debaixo da âncora."""
    if kind == "ArvoreAlta":
        C(m, "Trunk", x, FLOOR + 3.8 * s, z, 7.6 * s, 1.2 * s, BARK, "Wood", exact=True, shadow=False)
        B(m, "Leaves", x, FLOOR + 10.4 * s, z, 6.0 * s, colors["Folha"], "LeafyGrass", exact=True, shadow=False)
    elif kind == "ArvoreFlorida":
        C(m, "Trunk", x, FLOOR + 2.4 * s, z, 4.8 * s, 1.3 * s, BARK, "Wood", exact=True, shadow=False)
        B(m, "Leaves", x, FLOOR + 7.3 * s, z, 8.0 * s, colors["Copa"], "LeafyGrass", exact=True, shadow=False)
    elif kind == "Tufo":
        D(m, "TuftLeaves", x, FLOOR + 0.3 * s, z, 2.4 * s, 0.6 * s, 2.3 * s, colors["Folha"], "LeafyGrass", ry=ry % 90, exact=True, shadow=False)
        B(m, "TuftFlower", x, FLOOR + 1.0 * s, z, 0.8 * s, colors["Flor"], exact=True, shadow=False)
    elif kind == "Toco":
        C(m, "Trunk", x, FLOOR + 0.65 * s, z, 1.3 * s, 2.0 * s, BARK, "Wood", exact=True, shadow=False)
    elif kind == "Canteiro":
        bw, bd = nature.BED
        D(m, "BedBorder", x, FLOOR + 0.3 * s, z, bw * s, 0.6, bd * s, BORDER, "Concrete", ry=ry, exact=True, shadow=False)
        D(m, "BedSoil", x, FLOOR + 0.72, z, (bw - 0.7) * s, 0.24, (bd - 0.7) * s, colors["Flor"], "Ground", ry=ry, exact=True, shadow=False)
    elif kind == "Pedra":
        rx, rh, rz = nature.ROCK
        D(m, "Rock", x, FLOOR + s * 0.38, z, rx * s, rh * s, rz * s, ROCKS[zone], "Rock", ry=ry, exact=True, shadow=False)
    else:  # Poca: o retângulo aceso, no giro e no tamanho da âncora (enfeites.lava_look, a mesma conta da lava_pool)
        lry, sx, sz = lava_look(x, z)
        D(m, "Lava", x, FLOOR + 0.1, z, 14 * sx, 0.2, 10 * sz, LAVA, "Neon", ry=lry, exact=True, shadow=False)


def place(parent, kind, zone, x, z, ry, s, colors):
    """Põe a peça `kind` em (x, z): o Model com a versão em blocos e a âncora do modelo dela (nas árvores, a Hitbox do tronco: a
    única peça que colide)."""
    model = KINDS[kind]["model"]
    m = Inst("Model", "Soon" + kind)
    _blocks(m, kind, zone, x, z, ry, s, colors)
    if kind == "Pedra":
        anchor(m, ("Pedra1", "Pedra2", "Pedra3")[mix(x, z, SALT["kind"] + 1) % 3], x, FLOOR, z, ry=ry, scale=(s, s, s), colors=colors)
    elif kind == "Poca":
        lava_pool(m, x, FLOOR, z, colors["Lava"])
    elif kind == "Canteiro":
        anchor(m, model, x, FLOOR, z, ry=ry, scale=(s, 1, s), colors=colors)
    else:
        anchor(m, model, x, FLOOR, z, ry=ry, scale=s, colors=colors or None)
    if kind in nature.LAWN_TREES:
        hitboxes(m, nature.LAWN[model]["solids"], x, FLOOR, z, ry=0.0, scale=s)
    parent.add(m)
    return m


# ---------------------------------------------------------------------------------------------------- a praça

def _grid(x0):
    """Os pontos de conta do chão da praça da zona que começa em x0 (a grade de STEP, |z| de Z_LO a Z_HI)."""
    pts = []
    for i in range(int((ZL - 2 * X_EDGE) // STEP) + 1):
        x = x0 + X_EDGE + STEP * i
        for j in range(int((Z_HI - Z_LO) // STEP) + 1):
            for side in (-1, 1):
                pts.append((x, side * (Z_LO + STEP * j)))
    return pts


def _nearest(index, x, z, hi=40.0):
    """Até onde (em studs, de 2 em 2, até `hi`) o ponto (x, z) fica livre das peças em blocos do mapa."""
    lo_r, hi_r = 0, int(hi // 2)
    if index.hit(x, z, 0.0):
        return 0.0
    while lo_r < hi_r:  # a maior folga r tal que não bate
        mid = (lo_r + hi_r + 1) // 2
        if index.hit(x, z, 2.0 * mid):
            hi_r = mid - 1
        else:
            lo_r = mid
    return 2.0 * lo_r


def fill(parent, pl, zone, x0, budget, tris):
    """Preenche a praça da zona `zone` (que começa em x0): põe uma peça por vez no maior buraco vazio (o ponto da grade mais longe de
    tudo o que o mapa já tem e do que já pôs), até as peças de `budget` acabarem ou nenhum buraco passar de MIN_GAP. Devolve o Model
    EmBreve com as peças (já em `parent`) e quantas peças em blocos e triângulos gastou. Passou dos `tris` do que o modelo escolhido pesa, o lugar
    leva o tipo mais leve do tema da zona."""
    holder = Inst("Model", "EmBreve")
    index = lawn._Index()
    pts = _grid(x0)
    gap = [_nearest(index, x, z) for x, z in pts]  # a folga de cada ponto da grade até o que já existe
    # onde uma peça nova pode cair: a grade, longe da pista, das lojas e do que o mapa já tem
    cand = [k for k, (x, z) in enumerate(pts) if gap[k] >= MIN_GAP and not lawn.static_blocked(x, z, 3.0)]
    placed, spent, weight = [], 0, 0
    cheapest = min(THEME[zone], key=lambda k: TRIS[k])
    while spent < budget:
        best, score = None, MIN_GAP
        for k in cand:
            g = gap[k] * (1.0 if abs(pts[k][1]) <= NEAR else 0.75)  # o buraco perto da avenida vem primeiro
            if g > score:
                score, best = g, k
        if best is None:
            break
        x, z = pts[best]
        near = abs(z) <= NEAR
        kind = _pick(zone, sum(1 for p in placed if (abs(p[1]) <= NEAR) == near), near)
        if weight + TRIS[kind] > tris:
            kind = cheapest
        if weight + TRIS[kind] > tris:
            break
        ry, s, colors = _look(kind, zone, x, z)
        spec = KINDS[kind]
        reach = spec["reach"] * s
        gap[best] = 0.0  # (se não couber aqui, não tenta de novo)
        if spent + PARTS[kind] > budget:
            continue
        if lawn.static_blocked(x, z, reach) or not pl.free(x, z, 2 * reach, 2 * reach, 1.0) or index.hit(x, z, reach + CLEAR):
            continue
        if any(math.hypot(x - px, z - pz) < reach + pr + APART for px, pz, pr in placed):
            continue
        place(holder, kind, zone, x, z, ry, s, colors)
        pl.reserve(x, z, 2 * reach, 2 * reach)
        placed.append((x, z, reach))
        spent += PARTS[kind]
        weight += TRIS[kind]
        for k in cand:  # o buraco menor em volta da peça nova
            gap[k] = min(gap[k], math.hypot(pts[k][0] - x, pts[k][1] - z) - reach) if gap[k] else 0.0
    parent.add(holder)
    return holder, spent, weight


# ---------------------------------------------------------------------------------------------------- a cerca de obra

def _fence_piece(parent, kind, x, z, ry=0.0):
    m = Inst("Model", "Soon" + kind)
    if kind == "Cavalete":
        D(m, "BarBoard", x, FLOOR + 2.4, z, 6.4, 1.2, 0.4, (230, 60, 50), exact=True, shadow=False, ry=ry)
        D(m, "BarStripe", x, FLOOR + 2.4, z, 2.2, 1.3, 0.44, (245, 245, 245), exact=True, shadow=False, ry=ry)
        anchor(m, "Cavalete", x + obras.CAVALETE["at"], FLOOR, z, ry=ry)
    else:
        D(m, "Cone", x, FLOOR + 1.4, z, 1.4, 2.8, 1.4, (255, 120, 30), exact=True, shadow=False)
        anchor(m, "Cone", x, FLOOR, z)
    parent.add(m)


def fence_sites(parent, pl, zone, budget=60):
    """A cerca de obra colorida na frente do prédio em obra de cada zona (o lado da avenida): 3 cavaletes vermelhos e brancos lado a
    lado e um cone em cada ponta, onde o mapa está livre. Devolve o Model Cerca (já em `parent`) e quantas peças e triângulos gastou."""
    holder = Inst("Model", "EmBreveCerca")
    index = lawn._Index()
    spent = weight = 0
    for name, (ax, _, az), _, _ in list(ANCHORS):
        if not name.startswith("PredioObra") or X0 + (zone - 1) * ZL > ax or ax >= X0 + zone * ZL:
            continue
        z = az - math.copysign(FENCE["back"], az)
        row = [("Cavalete", ax + k * FENCE["step"], z) for k in (-1, 0, 1)] + [("Cone", ax + k * FENCE["cones"] * 1.45, z) for k in (-1, 1)]
        for kind, x, zz in row:
            cost = 3 if kind == "Cavalete" else 2
            half = 3.4 if kind == "Cavalete" else 1.0
            if spent + cost > budget or lawn.static_blocked(x, zz, half) or not pl.free(x, zz, 2 * half, 1.0 if kind == "Cavalete" else 2 * half, 0.2) \
                    or index.hit(x, zz, half + 0.2):
                continue
            _fence_piece(holder, kind, x, zz)
            pl.reserve(x, zz, 2 * half, 1.0 if kind == "Cavalete" else 2 * half)
            spent += cost
            weight += TRIS[kind]
    parent.add(holder)
    return holder, spent, weight


def dress(parent, pl, zone, x0):
    """A zona fechada `zone` (que começa em x0) bonita: a cerca de obra na frente dos prédios em obra e, depois, as peças da praça. Põe
    tudo em `parent` (o Zone<n>Decor), depois de tudo que a zona já tem (o Placer e as peças em blocos). Cada zona fica na parte dela (SHARE)
    das peças (PARTS_CAP) e dos triângulos (TRIS_CAP) do portal e das praças. Devolve (peças, triângulos) gastos."""
    _, fence, fence_tris = fence_sites(parent, pl, zone)
    _, spent, weight = fill(parent, pl, zone, x0, int((PARTS_CAP - PORTAL_PARTS) * SHARE[zone]) - fence,
                            int((TRIS_CAP - PORTAL_TRIS) * SHARE[zone]) - fence_tris)
    return fence + spent, fence_tris + weight
