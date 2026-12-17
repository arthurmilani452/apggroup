"""
Praia caprichada (fase 3, Task 15): as medidas dos modelos do Blender (art/blender/Praia.py) num lugar só, para o desenho,
o gerador (props.py, chamado pelo world.biome_praia) e os testes baterem.

Cada modelo é desenhado na escala 1, no frame da âncora da versão em blocos de hoje: chão em y = 0 (o FLOOR do mapa),
centro em x = z = 0, com a peça Pivot na origem.
  TorreSalvaVidas  a torre do salva-vidas: 4 pernas em (+-2, +-2) e o posto em cima; a frente (-Z) olha o mar e a escada
                   fica atrás (+Z, do lado da calçada)
  QuiosquePraia    o quiosque de praia: corpo de 10 x 6 x 10 e telhado de palha; a frente (-Z: balcão e toldo) olha a pista
  GuardaSol        o guarda-sol de 8 de diâmetro, com gomos listrados, num pau de 0,4
  CadeiraPraia     a espreguiçadeira (props.beach_chair): a cabeceira para +Z
  CasteloAreia     o castelo de areia de 4 x 4, com torres redondas e bandeirinha
  RedeVolei        a rede de vôlei de 9,6 ao longo de Z entre os 2 postes (z = +-5) e a bola em BALL
  PlantaPraia      as flores da areia (decor.flowers): tufo de folhas com flores

MODELS[nome]:
  solids  as Hitboxes, só onde a versão em blocos colide hoje (as pernas da torre, o corpo do quiosque, os postes da rede):
          (cx, cy, cz, sx, sy, sz, redondo), redondo = cilindro em pé de diâmetro sx
  colors  os rótulos que a âncora repinta (Color_<Rótulo>, as cores sorteadas de hoje)
  loose   os rótulos do desenho que ficam fora das Hitboxes na altura de quem anda, e não colidem (como na versão em
          blocos: a escada da torre, as pranchas e o toldo do quiosque, a rede e a bola)
  tris    limite de triângulos

Task 31 (mar mais vivo, spec A.9 item 7): a espuma na linha da água (FOAM) e os pontos dos saltos dos peixes e do golfinho
(LEAPS), que o world.sea_life põe e a tela (WorldLife) mexe. A água do terreno não muda.
"""
import math

TOWER_LEG = (2.0, 0.5, 6.0)  # as pernas da torre: em (+-2, +-2), 0,5 de lado e 6 de altura (o posto começa em cima delas)
HUT_BODY = (10.0, 6.0, 10.0)  # o corpo do quiosque (a Hitbox)
NET_POST = (5.0, 0.4, 4.8)  # os postes da rede: em z = +-5, 0,4 de lado e 4,8 de altura
BALL = (3.0, 0.6, 1.0, 1.2)  # a bola de vôlei na areia: centro (x, y, z) e diâmetro
# as gaivotas (Task 24, a Vida no mapa): os pontos de onde voam em círculo, em cima do mar a `sea` da linha da água (o
# TERRAIN["Shore"]), um de cada lado da avenida: (x desde o começo da zona, lado em z, altura, quantas). As voltas (o
# Config.WorldLife.Gulls) ficam longe da roda-gigante (no lado +z, x desde o começo da zona perto de 60) e dentro do muro.
GULLS = dict(sea=32.0, spots=[(150.0, 1, 32.0, 3), (70.0, -1, 36.0, 3)])

MODELS = {
    "TorreSalvaVidas": dict(
        solids=[(kx * TOWER_LEG[0], TOWER_LEG[2] / 2, kz * TOWER_LEG[0], TOWER_LEG[1], TOWER_LEG[2], TOWER_LEG[1], False)
                for kx in (-1, 1) for kz in (-1, 1)],
        colors=(), loose=("Escada",), tris=3000),
    "QuiosquePraia": dict(solids=[(0.0, HUT_BODY[1] / 2, 0.0, *HUT_BODY, False)], colors=("Parede",),
                          loose=("Prancha", "Toldo"), tris=3000),
    "GuardaSol": dict(solids=[], colors=("Gomo",), loose=(), tris=1200),
    "CadeiraPraia": dict(solids=[], colors=("Lona",), loose=(), tris=1200),
    "CasteloAreia": dict(solids=[], colors=(), loose=(), tris=1200),
    "RedeVolei": dict(solids=[(0.0, NET_POST[2] / 2, k * NET_POST[0], NET_POST[1], NET_POST[2], NET_POST[1], False) for k in (-1, 1)],
                      colors=(), loose=("Rede", "Bola"), tris=1200),
    "PlantaPraia": dict(solids=[], colors=("Flor", "Folha"), loose=(), tris=1200),
}


def solid_boxes(name):
    """As Hitboxes do modelo na escala 1, no frame da âncora: (cx, cy, cz, sx, sy, sz, redondo)."""
    return list(MODELS[name]["solids"])


# ---------------------------------------------------------------------------- Task 31: mar mais vivo
# O mar da Praia (o Config.Terrain.Beach): de cada lado da avenida, de |z| = TERRAIN["Shore"] (a linha da água) para fora, e
# em x da ponta da zona arredondada para o voxel mais `margin` até a outra ponta menos `margin` (as pontas são areia seca).
SEA = dict(voxel=4.0, margin=8.0)
# A espuma: uma faixa fina (thick) de cada lado. A própria peça é a faixa de espuma: branca, SmoothPlastic, meio transparente
# (Transparency `alpha`). Por cima, a Texture `image` (art/checker/espuma.py) na face de cima põe a renda: repete a cada
# `tile` studs ao longo da praia e uma vez na largura (`width`; a renda branca da imagem fica no meio). Não se sabe ao certo
# se o motor apaga a Texture junto com a transparência da peça; a faixa aparece como espuma de um jeito ou de outro.
# O meio da faixa fica `out` depois da linha da água, `lift` acima da água (acima das ondas), ao longo do mar todo menos
# `inset` em cada ponta: a renda beira a areia. O atributo Foam = `amp`: a tela leva a faixa `amp` para a areia (a onda
# subindo: a borda da faixa some embaixo da areia molhada) e `amp` para o mar, e volta.
# alpha: a transparência da faixa no lugar (a tela anima a peça entre Config.WorldLife.Foam.Part[1] e [2], em volta dela)
FOAM = dict(lift=0.2, thick=0.1, width=3.0, out=0.5, tile=12.0, amp=0.8, inset=0.5, image="espuma", alpha=0.6)
# Os pontos dos saltos (o meio do arco, no nível da água): uma peça fantasma `ghost` de cada lado com o atributo `attr` e um
# Attachment Salto em cada ponto de uma grade de `step` studs na faixa do mar de `near` a `far` da linha da água. O arco no
# chão, em qualquer rumo, cabe num círculo de raio `reach` em volta do ponto (metade do Length do Config.WorldLife e, nos
# peixes, o cardume ao lado); o círculo fica a `clear` das pontas de areia seca, do muro do mundo, do cabo da tirolesa, do
# píer e dos barcos. O golfinho salta longe da areia.
LEAPS = {
    "Peixe": dict(ghost="SaltosPeixe", attr="Fish", near=16.0, far=70.0, step=12.0, reach=6.0, clear=6.0),
    "Golfinho": dict(ghost="SaltosGolfinho", attr="Dolphin", near=64.0, far=150.0, step=16.0, reach=9.0, clear=10.0),
}


def sea_x(x0, zl):
    """(x0, x1) do mar da zona que começa em x0 (comprimento zl), como o TerrainPlan monta."""
    v = SEA["voxel"]

    def snap(a):
        return math.floor(a / v + 0.5) * v

    return snap(x0) + SEA["margin"], snap(x0 + zl) - SEA["margin"]


def foam_strip(x0, zl, shore, water, side):
    """A faixa de espuma do lado `side` (+1 ou -1): (cx, cy, cz, sx, sy, sz, ry). O -Z dela olha a areia (ry 0 do lado +z,
    180 do lado -z)."""
    F = FOAM
    s0, s1 = sea_x(x0, zl)
    cy = water + F["lift"] - F["thick"] / 2
    cz = side * (shore + F["out"])
    return (s0 + s1) / 2, cy, cz, s1 - s0 - 2 * F["inset"], F["thick"], F["width"], 0.0 if side > 0 else 180.0


def _seg_dist(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    n = dx * dx + dz * dz
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / n))
    return math.hypot(px - (ax + t * dx), pz - (az + t * dz))


def leap_spots(kind, x0, zl, shore, side, keepouts, edge):
    """Os pontos (x, z) dos saltos de `kind` (Peixe ou Golfinho) no mar do lado `side`: a grade de LEAPS[kind] sem os pontos
    cujo círculo (reach) chega a menos de `clear` de um dos `keepouts` ((ax, az, bx, bz, raio): um segmento no chão com a
    grossura dele; um ponto é um segmento de ponta igual) ou do muro `edge` (|z|). Não sorteia nada."""
    L = LEAPS[kind]
    s0, s1 = sea_x(x0, zl)
    r, clear, step = L["reach"], L["clear"], L["step"]
    lo, hi = s0 + clear + r, s1 - clear - r
    n = int((hi - lo) // step)
    xs = [lo + (hi - lo - n * step) / 2 + k * step for k in range(n + 1)]  # a grade no meio do mar
    out = []
    w = shore + L["near"]
    while w <= min(shore + L["far"], edge - clear - r) + 1e-9:
        for x in (round(a, 3) for a in xs):
            z = round(side * w, 3)
            if all(_seg_dist(x, z, ax, az, bx, bz) - rad - r >= clear for ax, az, bx, bz, rad in keepouts):
                out.append((x, z))
        w += step
    return out
