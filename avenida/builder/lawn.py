"""
Gramado com mais vida (parte E, Task 2): árvores altas, árvores floridas, tufos de flores e tocos espalhados nos gramados em volta
das bases e nas zonas 1 (Bairro) e 5 (Bairro Nobre), que o xadrez do chão deixava vazios. Os quatro modelos saem de
art/blender/Natureza.py (as medidas em nature.LAWN); cada peça é uma âncora de troca (swap.anchor) com a versão em blocos por
baixo (o tronco e a copa; o capim e uma flor; o toco), então sem o modelo nada some.

Nada engancha: só o tronco da árvore colide (a Hitbox redonda, como nas outras árvores); o tufo e o toco são enfeite de chão
(nada de colisão, toque ou consulta). Cada peça fica longe de tudo que o mapa já tem (cada gramado confere o que o bioma dele
já pôs, o registro de peças da common.BOXES e as lojas) e das pistas dos pedestres, dos caminhos e dos terrenos das bases, da
praça, da avenida e das paredes das lojas (os detalhes de parede da Task 1 saem até 2,4 da parede: a folga de 5 até a parede
deixa mais de 2 studs até eles).

O sorteio é o de semente fixa de sempre (common.reseed), cada gramado na sua semente (PART_SEEDS lawn_*): mudar o que uma parte
do mapa sorteia não muda o gramado de outra. As cotas (QUOTAS) são os limites de peças e de triângulos por vista de cada gramado:
o teto do celular (600.000 triângulos por vista e 10.000 peças) sobrou pouco depois das Tasks anteriores, e as Tasks 3, 4 e 5
também precisam de lugar, então o gramado usa no máximo 40% do que sobrava (o test_lawn_scatter confere). Onde sobrou pouco (a
zona 1 e as bases que ela enxerga) entram mais tufos e tocos, que custam pouco, e poucas árvores.
"""
import json
import math
import os

import nature
from common import ANCHORS, BOXES, MAP, PART_SEEDS, RNG, SHOPS, reseed
from decor import B, C, D, FLOOR, FLOWERS, LEAF
from rbxlx import Inst
from swap import anchor, hitboxes

X0, ZL = MAP["AvenueStartX"], MAP["ZoneLength"]
VIEW_RADIUS = 300  # a vista do celular (o test_swap_triangle_budget)
# a praça e o meio de cada zona: as vistas das cotas (a regra E3 da parte E contava do centro de cada zona). O teto de verdade, do pior
# ponto da avenida, é o do test_builder.test_swap_triangle_budget; mudar estas vistas sorteia o gramado de novo, então elas ficam
def views(zl):
    """As vistas das cotas com zonas de `zl` studs (o estica.planta_velha monta as de antes)."""
    return {0: (0.0, 0.0), **{n: (X0 + (n - 0.5) * zl, 0.0) for n in range(1, MAP["ZoneCount"] + 1)}}


VIEWS = views(ZL)

# o que cada modelo custa no orçamento: triângulos (o do models.json; o test_lawn_scatter confere que são os mesmos)
# e peças em blocos (a Anchor, a Hitbox, o tronco e as copas; ver as funções abaixo)
TRIS = {"ArvoreAlta": 527, "ArvoreFlorida": 583, "TufoFlores": 179, "Toco": 218}
# o que as cotas (QUOTAS) contam por peça: os triângulos de quando o gramado foi espalhado. A revisão final da parte E deixou os 4
# modelos mais leves (TRIS) sem mexer no gramado: com a conta de antes, que é maior, as mesmas peças caem nos mesmos lugares e a cota
# continua do lado do celular
LAYOUT_TRIS = {"ArvoreAlta": 752, "ArvoreFlorida": 812, "TufoFlores": 272, "Toco": 340}
PARTS = {"ArvoreAlta": 5, "ArvoreFlorida": 5, "TufoFlores": 3, "Toco": 2}
# quanto cada tipo entra no sorteio (as árvores são poucas: custam mais peças e triângulos) e a escala sorteada de cada um
WEIGHTS = {"ArvoreAlta": 0.09, "ArvoreFlorida": 0.09, "TufoFlores": 0.42, "Toco": 0.40}
SCALES = {"ArvoreAlta": (0.85, 1.3), "ArvoreFlorida": (0.85, 1.3), "TufoFlores": (1.6, 2.2), "Toco": (1.3, 1.8)}

# As cotas de cada gramado: peças (todas, a Anchor e a Hitbox incluídas) e triângulos por vista. 40% do que sobrava em cada vista
# (600.000 menos o que o mapa tinha antes da tarefa: praça 524.956, zona 1 580.270, zona 2 409.694, zona 3 380.108, zona 4 379.132, zona
# 5 315.286, zona 6 201.980) e das peças (10.000 menos 9.054): praça 30.017, zona 1 7.892, zona 2 76.122, zona 4 88.347, zona 5 113.886,
# zona 6 159.208 e 378 peças. Os gramados juntos: bases 200 + zona 1 30 + zona 5 140 = 370 peças (a zona 1 gasta os triângulos antes das peças); a praça 26.000 + 4.000 = 30.000, a zona
# 1 4.400 + 3.400 = 7.800. Uma vista que o gramado não alcança não está na cota (e uma peça que cairia nela não entra).
QUOTAS = {
    "bases": dict(parts=200, tris={0: 26000, 1: 4400}),
    "zona1": dict(parts=30, tris={0: 4000, 1: 3400, 2: 9000}),
    "zona5": dict(parts=140, tris={4: 30000, 5: 30000, 6: 20000}),
}
# A densidade que coube (a meta do plano era uma peça a cada 400 studs² livres, o que não cabe no teto de peças): o gramado livre
# (lawn.free_area) por peça, no máximo, em cada lugar e no total (medido: bases ~1.3, zona 1 ~5.5, zona 5 1.290, tudo ~1.65; a zona 1
# é a que pesa, porque a vista dela já estava a 19.730 triângulos do teto). O test_lawn_density_achieved confere. Revisão final da parte E: as
# duas árvores da zona 5 a menos de BARRIER_CLEAR da barreira saíram (a zona 5 ficou em 1.351 por peça; o limite dela foi de 1.300 a 1.400).
# Com a rua larga a zona 1 foi a 6.487; na zona 5 ficaram só as árvores (12.016): o labirinto.py tira os tufos, os tocos e as moitas soltas dela.
# Na praça limpa (25/12, o dono pediu) saíram também os tufos e os tocos soltos em volta dela e das bases (world.CLEAN): o total foi a 2.815.
DENSITY = dict(goal=400, free=dict(bases=1400, zona1=6600, zona5=13000), overall=2900)

SHOP_CLEAR = 5.0  # da parede da loja até o pé da peça (o footprint do shops.py já tem 2 de folga da parede): os detalhes de parede da
# Task 1 saem até 2,4 da parede, então sobram 2,6 deles até a borda da peça; as árvores ficam mais longe (SHOP_CLEAR_TREE: 3,6)
SHOP_CLEAR_TREE = 6.0
BOX_CLEAR = 0.4  # folga até uma peça em blocos que já está no mapa
LOW = 3.0  # só conta como obstáculo a peça em blocos que começa abaixo disso (o resto é copa e telhado: passa por cima)
HUGE = 150.0  # peça em blocos maior que isso (a pista, o chão) não entra na conta: a avenida e as zonas têm a regra delas
GAP = 0.8  # folga entre duas peças do gramado
TREE_APART = {"same": 16.0, "other": 9.0}  # distância mínima entre árvores do mesmo tipo e de tipos diferentes
TRIES = 3000

# a barreira do fim da zona 6 (x = 1485, 14 de altura): dois jogadores, um em cima do outro, subiam num tronco a 4 ou 5 studs dela e
# pulavam para a zona fechada. Nenhuma árvore fica a menos de BARRIER_CLEAR dela do lado da zona aberta (static_blocked com tree=True; na planta
# de antes, em que o gramado é sorteado, ela ainda está no fim da zona 5: nada muda de lugar)
BARRIER_X = X0 + MAP["ActiveZones"] * ZL
BARRIER_CLEAR = 15.0
STREET = 37.0  # |z| até onde vai a rua: a pista, a calçada (até 34,95) e a frente das lojas (a partir de 35), com 2 de folga

BLOSSOMS = [(255, 150, 200), (250, 240, 245), (255, 205, 130), (205, 170, 255)]  # a copa da árvore florida: rosa, branca, pêssego, lilás
BARK = (112, 78, 50)

_MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "blender", "out", "models.json")
_STATS = {}


def _model_box(name):
    """A caixa (min, max) do modelo `name` no chão (x, z), do models.json; None se ele não está lá."""
    if not _STATS and os.path.exists(_MODELS):
        with open(_MODELS, encoding="utf-8") as f:
            _STATS.update({row["name"]: row for row in json.load(f)})
    row = _STATS.get(name)
    return None if row is None else (row["min"], row["max"])


REPLACED = []  # (x, z) das árvores redondas que viraram ArvoreAlta ou ArvoreFlorida (replace_tree): a cota de árvores do decor as conta
PIECES = []  # (primeiro, último + 1) de common.BOXES de cada peça do gramado: o test_lawn_scatter tira as peças dele do que já havia


def reset():
    PIECES.clear()
    REPLACED.clear()


def site_of(x, z):
    """O gramado de um ponto: bases (a oeste da avenida), zona 1 ou zona 5; None fora deles."""
    if x < X0:
        return "bases"
    zone = int((x - X0) // ZL) + 1
    return {1: "zona1", 5: "zona5"}.get(zone)


def views_of(x, z):
    return [n for n, (cx, cz) in VIEWS.items() if math.hypot(x - cx, z - cz) <= VIEW_RADIUS]


# ---------------------------------------------------------------------------------------------------- o que já está no mapa

class _Index:
    """As peças em blocos já postas (common.BOXES) baixas e menores que HUGE, num balde de 16 x 16: devolve se um círculo (x, z, r)
    cai em cima de alguma. Caixa: o retângulo girado; bola e cilindro (reason "round", o maior lado é a altura de um cilindro em pé):
    o círculo do menor lado. `until`: só o que tem o meio até esse X (o que uma zona acha livre não pode depender da vizinha da frente)."""
    CELL = 16.0

    def __init__(self, skip=(), until=math.inf):
        self.cells = {}
        skipped = set()
        for lo, hi in skip:
            skipped.update(range(lo, hi))
        for i, (name, (cx, cy, cz), (sx, sy, sz), ry, reason) in enumerate(BOXES):
            if i in skipped or cx > until or (reason == "invisible" and name != "Hitbox"):
                continue
            if reason == "round":
                if cy - max(sx, sy, sz) / 2 > LOW:
                    continue
                shape = ("circle", cx, cz, min(sx, sy, sz) / 2)
                ext = shape[3]
            else:
                if sx > HUGE or sz > HUGE or cy - sy / 2 > LOW:
                    continue
                r = math.radians(ry)
                c, s = math.cos(r), math.sin(r)
                shape = ("box", cx, cz, c, s, sx / 2, sz / 2)
                ext = abs(c) * sx / 2 + abs(s) * sz / 2, abs(s) * sx / 2 + abs(c) * sz / 2
                ext = max(ext)
            self._add(shape, cx, cz, ext)
        for name, (ax, ay, az), ry, scale in ANCHORS:  # o pé de cada modelo do mapa (a caixa dele no models.json, na escala e no giro)
            box = _model_box(name)
            if box is None or ax > until or name in nature.LAWN_MODELS:
                continue
            sx, sz = (scale[0], scale[2]) if isinstance(scale, (tuple, list)) else (scale, scale)
            (x0, y0, z0), (x1, y1, z1) = box
            if (x1 - x0) * sx > HUGE or (z1 - z0) * sz > HUGE or ay + y0 > LOW:
                continue
            u, w = (x0 + x1) / 2 * sx, (z0 + z1) / 2 * sz
            r = math.radians(ry)
            c, s = math.cos(r), math.sin(r)
            cx, cz = ax + u * c + w * s, az - u * s + w * c
            hx, hz = (x1 - x0) * sx / 2, (z1 - z0) * sz / 2
            self._add(("box", cx, cz, c, s, hx, hz), cx, cz, math.hypot(hx, hz))

    def _add(self, shape, cx, cz, ext):
        for a in range(math.floor((cx - ext) / self.CELL), math.floor((cx + ext) / self.CELL) + 1):
            for b in range(math.floor((cz - ext) / self.CELL), math.floor((cz + ext) / self.CELL) + 1):
                self.cells.setdefault((a, b), []).append(shape)

    def hit(self, x, z, r):
        for a in range(math.floor((x - r) / self.CELL), math.floor((x + r) / self.CELL) + 1):
            for b in range(math.floor((z - r) / self.CELL), math.floor((z + r) / self.CELL) + 1):
                for shape in self.cells.get((a, b), ()):
                    if shape[0] == "circle":
                        if math.hypot(x - shape[1], z - shape[2]) < r + shape[3]:
                            return True
                    else:
                        _, cx, cz, c, s, hx, hz = shape
                        dx, dz = x - cx, z - cz
                        u, v = dx * c - dz * s, dx * s + dz * c  # BOXES grava o giro como CF.angles(0, ry, 0)
                        if math.hypot(max(abs(u) - hx, 0), max(abs(v) - hz, 0)) < r:
                            return True
        return False


def _rect_dist(x, z, cx, cz, hx, hz):
    return math.hypot(max(abs(x - cx) - hx, 0), max(abs(z - cz) - hz, 0))


def static_blocked(x, z, r, tree=False):
    """O que o mapa guarda sem sorteio (as lojas, a avenida, a praça, os terrenos das bases e os caminhos deles), para o pé de raio
    r em (x, z): True se não pode ficar. Os gramados também conferem o que o bioma deles já pôs (o Placer e o Keepout). tree: o pé é o
    de uma árvore (o tronco colide), que também não fica perto da barreira (BARRIER_CLEAR, do lado da zona aberta)."""
    import shops
    if tree and BARRIER_X - BARRIER_CLEAR - r < x < BARRIER_X:
        return True
    if x > X0 - 8 and abs(z) < STREET + r:  # a pista, as calçadas e a boca da avenida
        return True
    if math.hypot(x, z) < MAP["PlazaRadius"] + 2 + r:
        return True
    for sid in SHOPS:
        cx, cz, w, d = shops.footprint(sid)
        if _rect_dist(x, z, cx, cz, w / 2 + SHOP_CLEAR - 2, d / 2 + SHOP_CLEAR - 2) < r:  # a parede mais SHOP_CLEAR (o footprint já tem 2)
            return True
    R, pw, pd, r0 = MAP["PlotRadius"], MAP["PlotWidth"], MAP["PlotDepth"], MAP["PlazaRadius"]
    for ang in MAP["PlotAngles"]:
        th = math.radians(ang)
        c, s = math.cos(th), math.sin(th)
        for mid, ha, hb in ((R, pd / 2 + 2, pw / 2 + 2), ((r0 + R - pd / 2) / 2, (R - pd / 2 - r0) / 2 + 1, 6.5)):  # o terreno e o caminho
            dx, dz = x - mid * c, z - mid * s
            u, v = dx * c + dz * s, -dx * s + dz * c
            if math.hypot(max(abs(u) - ha, 0), max(abs(v) - hb, 0)) < r:
                return True
    return False


# ---------------------------------------------------------------------------------------------------- as peças

def _tree_blocks(m, name, x, z, y0, s, leaf=None):
    """A versão em blocos de uma árvore: o tronco e a copa (uma bola grande e uma menor em cima), nas cores da âncora. Devolve as
    cores que a âncora repinta (Color_<Rótulo>)."""
    leaf = leaf or RNG.choice(LEAF)
    if name == "ArvoreAlta":
        C(m, "Trunk", x, y0 + 3.8 * s, z, 7.6 * s, 1.2 * s, BARK, "Wood")
        B(m, "Leaves", x, y0 + 9.4 * s, z, 6.2 * s, tuple(int(c * 0.82) for c in leaf), "LeafyGrass")
        B(m, "Leaves", x, y0 + 12.6 * s, z, 4.4 * s, leaf, "LeafyGrass")
        return nature.tones(leaf, "Folha")
    blossom = RNG.choice(BLOSSOMS)
    C(m, "Trunk", x, y0 + 2.4 * s, z, 4.8 * s, 1.3 * s, BARK, "Wood")
    B(m, "Leaves", x, y0 + 7.3 * s, z, 8.2 * s, blossom, "LeafyGrass")
    B(m, "Leaves", x, y0 + 9.3 * s, z, 4.6 * s, tuple(min(255, int(c * 1.12)) for c in blossom), "LeafyGrass")
    greens = nature.tones(RNG.choice(LEAF), "Folha")
    return {**nature.tones(blossom, "Copa"), "Folha": greens["Folha"], "FolhaEscura": greens["FolhaEscura"]}


def _tuft_blocks(m, x, z, y0, s, ry):
    """O tufo: o montinho de folhas e uma flor redonda (a 1ª das duas cores sorteadas)."""
    leaf = RNG.choice(LEAF)
    first, second = RNG.choice(FLOWERS), RNG.choice(FLOWERS)
    D(m, "TuftLeaves", x, y0 + 0.3 * s, z, 2.4 * s, 0.6 * s, 2.3 * s, leaf, "LeafyGrass", ry=ry, shadow=False)
    B(m, "TuftFlower", x, y0 + 1.0 * s, z, 0.8 * s, first, shadow=False)
    return {"Flor": first, "Flor2": second, **nature.tones(leaf, "Folha")}


def _stump_blocks(m, x, z, y0, s):
    C(m, "Trunk", x, y0 + 0.65 * s, z, 1.3 * s, 2.0 * s, BARK, "Wood", shadow=False)


def place(parent, name, x, z, ry, s, y0=FLOOR, leaf=None, holder=None):
    """Põe a peça `name` em (x, z): o Model com a versão em blocos e a âncora (e, nas árvores, a Hitbox do tronco)."""
    first = len(BOXES)
    m = Inst("Model", holder or {"ArvoreAlta": "LawnTree", "ArvoreFlorida": "LawnTree", "TufoFlores": "LawnTuft", "Toco": "LawnStump"}[name])
    if name in nature.LAWN_TREES:
        colors = _tree_blocks(m, name, x, z, y0, s, leaf)
    elif name == "TufoFlores":
        colors = _tuft_blocks(m, x, z, y0, s, ry % 90)
    else:
        _stump_blocks(m, x, z, y0, s)
        colors = None
    anchor(m, name, x, y0, z, ry=ry, scale=s, colors=colors)
    hitboxes(m, nature.LAWN[name]["solids"], x, y0, z, ry=0.0, scale=s)
    parent.add(m)
    PIECES.append((first, len(BOXES)))
    return m


def eligible(x, z, kind, s):
    """Se uma árvore redonda do decor.tree pode ser trocada: de gramado (as bases e as zonas 1 e 5, dentro dos muros, a 30 ou mais da avenida),
    sem pinheiro e sem a árvore da casa na árvore (s >= 2)."""
    return not (kind == "pine" or s >= 2.0 or abs(z) < 30 or abs(z) > 255 or not -255 < x < 1700 or site_of(x, z) is None)  # (na planta de antes)


def variant_for(x, z, kind, s):
    """A troca das árvores redondas elegíveis: um terço delas (pela posição, sem sortear: o resto do mapa sai igual) vira ArvoreAlta ou
    ArvoreFlorida. A troca é de uma por uma: quase o mesmo custo de triângulos, só a cara muda."""
    if not eligible(x, z, kind, s):
        return None
    h = _mix(int(round(x * 16)), int(round(z * 16)))
    return ("ArvoreAlta", "ArvoreFlorida")[(h // 3) % 2] if h % 3 == 0 else None


SWAP_SALT = 0


def _mix(a, b):
    """Mistura de inteiros (splitmix64) das coordenadas: as árvores caem em grades de números redondos, e uma conta simples (x * 7 + z * 13)
    as junta em poucos grupos; esta espalha, então perto de um terço delas cai no grupo da troca."""
    h = (a * 0x9E3779B97F4A7C15 + b * 0xC2B2AE3D27D4EB4F + SWAP_SALT * 0x165667B19E3779F9) & 0xFFFFFFFFFFFFFFFF
    h = ((h ^ (h >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    h = ((h ^ (h >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return h ^ (h >> 31)


def replace_tree(parent, name, x, z, y0, s, ry, leaf=None):
    """Põe `name` no lugar de uma árvore redonda de escala s (a escala do modelo novo é 0,8 dela, entre 0,85 e 1,4: ele é mais alto)."""
    s2 = round(min(1.4, max(0.85, 0.8 * s)), 2)
    m = place(parent, name, x, z, ry, s2, y0, leaf=leaf, holder="Tree")
    REPLACED.append((x, z))
    del PIECES[-1]  # (não é uma peça do gramado: não conta na cota dele)
    return m


# ---------------------------------------------------------------------------------------------------- o espalhar

def scatter(parent, site, bounds, free, claim, weight=None, trees=1.0):
    """Espalha o gramado `site` ("bases", "zona1" ou "zona5") em `parent`, com a semente dele.
    bounds: (x0, x1, z0, z1) onde sortear. free(x, z, r) -> bool: o que o bioma já pôs (Keepout ou Placer) deixa o pé de raio r em
    (x, z)? claim(x, z, r) marca o lugar como ocupado. weight(x, z) -> 0 a 1: a chance de manter um ponto sorteado (o gramado perto
    de onde se anda é mais cheio que o do fundo). trees: quanto das árvores entra no sorteio (1 = o de WEIGHTS; a zona 1, que tem
    pouco orçamento de triângulos, quase só leva tufos e tocos). O sorteio do mapa volta ao ponto em que estava (como no decor.tree):
    o gramado sorteia só na semente dele."""
    outer = RNG.getstate()
    try:
        return _scatter(parent, site, bounds, free, claim, weight, trees)
    finally:
        RNG.setstate(outer)


def _scatter(parent, site, bounds, free, claim, weight, trees):
    reseed(PART_SEEDS[f"lawn_{site}"])
    quota = QUOTAS[site]
    index = _Index(skip=PIECES)  # (as peças do gramado de antes são peças do mapa também: entram)
    left_parts = quota["parts"]
    left = dict(quota["tris"])
    placed = []  # (x, z, r, modelo, giro, escala)
    names = list(WEIGHTS)
    x0, x1, z0, z1 = bounds
    for _ in range(TRIES):
        fit = [n for n in names if PARTS[n] <= left_parts]
        if not fit:
            break
        name = RNG.choices(fit, [WEIGHTS[n] * (trees if n in nature.LAWN_TREES else 1.0) for n in fit])[0]
        near = placed and RNG.random() < 0.5 and name not in nature.LAWN_TREES  # os tufos e tocos se juntam em volta de outra peça
        if near:
            bx, bz, br = RNG.choice(placed)[:3]
            ang, dist = RNG.uniform(0, 2 * math.pi), br + RNG.uniform(1.8, 6.0)
            x, z = bx + dist * math.cos(ang), bz + dist * math.sin(ang)
        else:
            x, z = RNG.uniform(x0, x1), RNG.uniform(z0, z1)
        s = round(RNG.uniform(*SCALES[name]), 2)
        ry = round(RNG.uniform(0, 360), 1)
        if not (x0 <= x <= x1 and z0 <= z <= z1) or (weight and RNG.random() > weight(x, z)):
            continue
        r = nature.LAWN[name]["foot"] * s
        if not _fits(name, x, z, r, s, ry, placed, free, index):
            continue
        views = views_of(x, z)
        if any(LAYOUT_TRIS[name] > left.get(n, 0) for n in views):
            continue
        for n in views:
            left[n] -= LAYOUT_TRIS[name]
        left_parts -= PARTS[name]
        if name in nature.LAWN_TREES and static_blocked(x, z, r, tree=True):
            # a árvore perto da barreira (veja BARRIER_CLEAR) é sorteada e montada de mentira, como as outras, e some do mapa: o resto do
            # gramado (o lugar, a cor e a cota de cada peça) sai igual ao de antes da regra
            boxes, anchors, pieces = len(BOXES), len(ANCHORS), len(PIECES)
            place(Inst("Model", "Skipped"), name, x, z, ry, s)
            del BOXES[boxes:], ANCHORS[anchors:], PIECES[pieces:]
        else:
            place(parent, name, x, z, ry, s)
        claim(x, z, r + 0.5)
        placed.append((x, z, r, name, ry, s))
    return [p for p in placed if not (p[3] in nature.LAWN_TREES and static_blocked(p[0], p[1], p[2], tree=True))]


def _fits(name, x, z, r, s, ry, placed, free, index):
    tree = name in nature.LAWN_TREES
    clear = SHOP_CLEAR_TREE if tree else SHOP_CLEAR
    # o canopy da árvore passa por cima, mas a copa não pode encostar na parede de uma loja nem num poste: a mesma folga dos blocos
    reach = r + (4.0 * s if tree else 0.0)
    if static_blocked(x, z, reach + (clear - SHOP_CLEAR)):
        return False
    if not free(x, z, reach + BOX_CLEAR) or index.hit(x, z, r + BOX_CLEAR):
        return False
    for px, pz, pr, pname, pry, ps in placed:
        d = math.hypot(x - px, z - pz)
        if d < r + pr + GAP:
            return False
        if tree and pname in nature.LAWN_TREES and d < TREE_APART["same" if pname == name else "other"]:
            return False
        if d <= 12.0 and pname == name and abs((ry - pry + 180) % 360 - 180) < 15 and abs(s - ps) < 0.05:
            return False  # nada de cópia: o mesmo modelo, no mesmo giro e na mesma escala, ao lado
        if tree and pname == name and d <= 12.0:
            return False
    return True


# ---------------------------------------------------------------------------------------------------- a conta do que sobrou

def free_area(boxes, own):
    """O gramado livre de cada lugar, em studs²: os pontos de uma grade de 4 x 4 dentro da área sorteável do lugar (SITE_BOUNDS) que
    o mapa deixa livre (static_blocked e as peças em blocos baixas de `boxes`, tirando as do gramado, `own`) para um tufo."""
    saved = BOXES[:]
    try:
        BOXES[:] = boxes
        index = _Index(skip=own)
    finally:
        BOXES[:] = saved
    out = {}
    foot = nature.LAWN["TufoFlores"]["foot"]
    for site, (x0, x1, z0, z1) in SITE_BOUNDS.items():
        n = 0
        for i in range(int((x1 - x0) // 4)):
            for j in range(int((z1 - z0) // 4)):
                x, z = x0 + 2 + 4 * i, z0 + 2 + 4 * j
                if not static_blocked(x, z, foot) and not index.hit(x, z, foot + BOX_CLEAR):
                    n += 1
        out[site] = 16.0 * n
    return out


def site_bounds(zl, far):
    """Onde cada gramado sorteia: as bases a oeste da avenida (dentro dos muros), as zonas 1 e 5 (atrás das calçadas, até |z| = far), com
    zonas de `zl` studs (o estica.planta_velha monta as de antes: é nelas que o gramado sorteia)."""
    return {
        "bases": (-254.0, X0 - 5.0, -254.0, 254.0),
        "zona1": (X0 + 4.0, X0 + zl - 4.0, -far, far),
        "zona5": (X0 + 4 * zl + 4.0, X0 + 5 * zl - 4.0, -far, far),
    }


SITE_BOUNDS = site_bounds(ZL, 256.0)
