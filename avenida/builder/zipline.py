"""
Tirolesa e escadas (fase 3, Task 28; spec A.9 item 4): as medidas num lugar só, para o desenho (art/blender/Tirolesa.py),
o gerador (world.build_zipline e world.build_ladders), os pontos que o servidor lê (Game/Zipline) e os testes.

O morro (MOUND, o mesmo do Config.Terrain.Mound): os morros de antes (Tasks 10, 19c e 21) ficam todos FORA dos muros, só
para ver. A tirolesa precisa de um morro aonde se chega andando, então este é o único DENTRO dos muros: no gramado vazio do
fundo do Bairro (zona 1), atrás da Pastelaria e de frente para o mar da Praia (o lado oeste dela). Degraus de terreno de 4
em 4 studs (o FillCylinder arredonda a altura para o voxel) com 8 de largura cada: o terreno arredonda os degraus numa
rampa e sobe-se andando (TIERS: raio e superfície do topo, de fora para dentro).

A tirolesa: a torre alta (TorreTirolesa) no topo do morro, de frente para a Praia (o -Z do modelo olha o cabo): 4 pernas,
o deck a TOWER["deck"] do pé, guarda-corpo dos lados e atrás (aberto na escada, que sobe por trás, e na frente, de onde se
desce), o pórtico na frente com a roldana do cabo e a cobertura atrás. O cabo desce em linha reta até a torre baixa
(TorreTirolesaBaixa) na areia seca, perto do mar (LANDING): dois postes e a trave, onde o cabo acaba, com o freio e o
tapete de chegada. O jogador desliza preso à roldana (a raiz HANG abaixo do cabo), a roldana para END_OUT antes da trave,
com o pé DROP acima da areia, e o jogador cai na areia em LANDING.
  cable()         os pontos no mundo: Start (a roldana no começo, em cima de quem está no deck), Stop (onde a roldana
                  para), End (o fim do cabo, na trave), Landing (o pé na areia), Launch (o prompt "Descer") e o lugar das
                  duas torres (x, y0, z, giro)

As escadas: TrussPart invisível de 2 x 2 (o Roblox só deixa esse corte, comprimento em múltiplos de 2) encostada atrás do
prédio (o lado longe da pista), do chão até um pouco acima da beirada do telhado, e por cima o modelo Escada (de mão, de
madeira) em lances de LADDER["seg"] (esticados em Y para a altura) com os ganchos encostando no beiral / nas lajes. Em 2
casinhas do Bairro (cumeeira na largura: o beiral fica atrás) e em 2 prédios da Cidade Neon (telhado reto: a Hitbox do
corpo). O telhado das casinhas é de duas águas e a Hitbox delas é só o corpo (até o beiral): a escada põe nas duas águas
duas Hitboxes inclinadas, na face de cima do telhado do modelo (roof_planes), para quem sobe ficar em cima do telhado que
vê. Nenhuma escada nem a tirolesa (as pontas e o cabo inteiro, visto de cima) a menos de MIN_CLEAR de base ou loja.
"""
import math

import buildings
import trampolines

# o morro da tirolesa (Config.Terrain.Mound): centro e degraus (raio, superfície do topo), de fora para dentro
MOUND = dict(x=240.0, z=224.0, tiers=((36.0, 2.0), (28.0, 6.0), (20.0, 10.0), (12.0, 14.0)), material="Grass")
PLATEAU = MOUND["tiers"][-1][1]  # a superfície do topo do morro (o chão da torre alta)
SAND_TOP = -0.05  # a superfície da areia seca (TERRAIN["Top"])
LANDING = (398.0, 74.0)  # onde o jogador cai, na areia seca da Praia (x, z): logo depois do fim da travessa da Praia

STAND = 3.0  # da raiz ao pé do personagem (o R15 de sempre: HipHeight 2 + meia raiz)
HANG = 4.5  # do cabo à raiz (Config.Zipline.Hang): os braços para cima na roldana
LIFT = 0.5  # quem segura a roldana no deck sobe isso (o pé passa por cima da beirada da frente do deck ao sair)
DROP = 4.0  # o pé fica isso acima da areia quando a roldana para; depois o jogador cai
END_OUT = 2.5  # a roldana para isso antes da trave da torre baixa

# a torre alta, no frame do modelo (y = 0 no pé, 0,1 abaixo do topo do morro; o -Z olha o cabo)
TOWER = dict(deck=12.0, half=3.5, thick=0.6, leg=2.6, leg_d=0.9, rail=1.4, rail_t=0.3, gap=1.4, gantry=21.5, canopy=19.0,
             beam=0.8)
TOWER_FOOT = PLATEAU - 0.1
# a torre baixa (y = 0 no pé, FLOOR; o -Z olha o morro): os 2 postes em x = +-post, até `top`; a trave em cima do fim do cabo
LOW = dict(post=2.8, post_d=0.8, top=13.6, beam=0.7)
FLOOR = SAND_TOP - 0.1

TRUSS = 2.0  # a seção da TrussPart (e o passo do comprimento dela)
GAP = 0.05
# o modelo Escada: um lance de `seg` de altura, os 2 trilhos em x = +-rail_x, degrau a cada `step`, os ganchos (para +Z, o
# lado da parede) de `hook` no alto do lance; os trilhos passam `up` acima da beirada do telhado
LADDER = dict(seg=10.0, rail_x=0.8, rail=(0.28, 0.22), step=1.0, rung_r=0.1, hook=1.8, up=0.8)
# o telhado das casinhas de cumeeira na largura (art/blender/Casas.py, gable_house e casinha1/2): a subida do oitão, quanto o
# beiral passa da parede (over) e dos lados (side) e a grossura da água
ROOFS = {
    "CasinhaBairro1": dict(rise=4.5, over=1.0, side=0.8, thick=0.7),
    "CasinhaBairro2": dict(rise=4.6, over=1.0, side=0.8, thick=0.7),
}
ROOF_HIT = 0.6  # a grossura das Hitboxes das águas (para baixo da face de cima do telhado)
LADDER_COUNT = {"House": 2, "NeonTower": 2}
MIN_CLEAR = 40.0  # studs livres entre a tirolesa (as pontas e o cabo) ou uma escada e qualquer base ou loja

# com gráficos leves as torres contam como se tivessem este tamanho (o atributo CullSize, Shared/CullRules): o cabo entre elas nunca some, e de longe
# ele ficaria preso no ar
CULL_SIZE = 100.0

MODELS = {
    "TorreTirolesa": dict(tris=4000),
    "TorreTirolesaBaixa": dict(tris=1500),
    "Escada": dict(tris=600),
}


def yaw_to(dx, dz):
    """O giro em Y (graus) que põe o -Z do modelo olhando o rumo (dx, dz) (o frame do decor.frame)."""
    return math.degrees(math.atan2(-dx, -dz))


def cable():
    """Os pontos da tirolesa no mundo (veja o começo do arquivo)."""
    mx, mz = MOUND["x"], MOUND["z"]
    lx, lz = LANDING
    dx, dz = lx - mx, lz - mz
    n = math.hypot(dx, dz)
    flat = (dx / n, 0.0, dz / n)
    ry = yaw_to(dx, dz)
    T = TOWER
    # a roldana no começo: em cima de quem fica no deck (erguido LIFT), embaixo do pórtico (no frame do modelo: x = 0, z = -leg)
    start = (mx + flat[0] * T["leg"], TOWER_FOOT + T["deck"] + LIFT + STAND + HANG, mz + flat[2] * T["leg"])
    stop = (lx, SAND_TOP + DROP + STAND + HANG, lz)
    run = math.hypot(stop[0] - start[0], stop[2] - start[2])
    slope = (stop[1] - start[1]) / run
    end = (lx + flat[0] * END_OUT, stop[1] + slope * END_OUT, lz + flat[2] * END_OUT)
    launch = (start[0], TOWER_FOOT + T["deck"] + 2.5, start[2])
    return dict(start=start, stop=stop, end=end, landing=(lx, SAND_TOP, lz), launch=launch, dir=flat, run=run,
                top=(mx, TOWER_FOOT, mz, ry), low=(end[0], FLOOR, end[2], yaw_to(-dx, -dz)), clamp=end[1] - FLOOR)


def tower_solids():
    """As Hitboxes da torre alta na escala 1, no frame do modelo: (cx, cy, cz, sx, sy, sz, redondo). As 4 pernas (as da
    frente sobem até o pórtico, as de trás até a cobertura), o deck e o guarda-corpo dos lados e de trás (aberto no meio,
    onde a escada chega)."""
    T = TOWER
    h, t, d, r = T["half"], T["thick"], T["deck"], T["rail"]
    out = []
    for kx in (-1, 1):
        for kz in (-1, 1):
            top = T["gantry"] if kz < 0 else T["canopy"]
            out.append((kx * T["leg"], top / 2, kz * T["leg"], T["leg_d"], top, T["leg_d"], True))
    out.append((0.0, d - t / 2, 0.0, 2 * h, t, 2 * h, False))
    rt = T["rail_t"]
    for kx in (-1, 1):
        out.append((kx * (h - rt / 2), d + r / 2, 0.0, rt, r, 2 * h, False))
        a, b = T["gap"], h - rt
        out.append((kx * (a + b) / 2, d + r / 2, h - rt / 2, b - a, r, rt, False))
    return out


def low_solids():
    """As Hitboxes da torre baixa: os 2 postes (redondos)."""
    L = LOW
    return [(k * L["post"], L["top"] / 2, 0.0, L["post_d"], L["top"], L["post_d"], True) for k in (-1, 1)]


def tower_truss():
    """A TrussPart da torre alta, no frame do modelo: (cx, cy, cz, comprimento); atrás (+Z), do pé ao topo do deck."""
    h = TOWER["half"]
    return (0.0, TOWER["deck"] / 2, h + GAP + TRUSS / 2, TOWER["deck"])


# ------------------------------------------------------------------ escadas nos telhados

def roof_top(name, u):
    """A altura (do pé) da face de cima do telhado da casinha `name` a u do meio (na direção do fundo), na escala 1."""
    W, H, D = buildings.MODELS[name]["body"]
    R = ROOFS[name]
    k = R["rise"] / (D / 2)
    return H + R["rise"] - k * abs(u) + R["thick"] * math.hypot(1.0, k)


def eave(name):
    """(u da ponta do beiral, altura da face de cima na ponta) na escala 1."""
    D = buildings.MODELS[name]["body"][2]
    e = D / 2 + ROOFS[name]["over"]
    return e, roof_top(name, e)


def roof_planes(name):
    """As 2 Hitboxes das águas na escala 1, no frame do modelo: (cy, cz, comprimento em x, grossura, largura na água, giro em
    graus no X do modelo, como o CFrame.Angles(giro, 0, 0) depois do giro em Y da casinha: o Z da caixa desce a água); a
    face de cima de cada uma é a face de cima do telhado, da cumeeira até a ponta do beiral."""
    W, H, D = buildings.MODELS[name]["body"]
    R = ROOFS[name]
    k = R["rise"] / (D / 2)
    n = math.hypot(1.0, k)
    e = D / 2 + R["over"]
    length = W + 2 * R["side"]
    out = []
    for side in (-1, 1):
        u = side * e / 2
        y = roof_top(name, u)
        # o meio da caixa: ROOF_HIT / 2 abaixo da face de cima, na normal da água (para cima e para fora)
        cy = y - ROOF_HIT / 2 / n
        cz = u - side * k * ROOF_HIT / 2 / n
        out.append((cy, cz, length, ROOF_HIT, e * n, side * math.degrees(math.atan(k))))
    return out


def truss_length(edge):
    """O comprimento da TrussPart (múltiplo de 2) do chão (FLOOR) até pelo menos 0,3 acima da beirada `edge` (altura do pé)."""
    return TRUSS * math.ceil((edge + 0.3) / TRUSS - 1e-9)


def ladder_segments(height):
    """(quantos lances, escala Y de cada um) do modelo Escada para uma escada de `height` de altura."""
    n = max(1, round(height / LADDER["seg"]))
    return n, height / (n * LADDER["seg"])


def ladder_spot(kind, name, scale):
    """Onde vai a escada no frame do prédio (o -Z olha a pista, então atrás é +Z), na escala do prédio:
    (w da face de dentro da TrussPart, altura da beirada do telhado do pé). Casinha: atrás do beiral (a ponta da água);
    prédio de neon: atrás das lajes (PLATE_OUT da caixa do corpo) e o telhado no topo do corpo (a Hitbox)."""
    W, H, D = buildings.MODELS[name]["body"]
    if kind == "House":
        e, top = eave(name)
        return e * scale + GAP, top * scale
    return (D / 2 + buildings.PLATE_OUT) * scale + GAP, H * scale


def gap_to_bases_and_shops(x, z, plots, shops):
    """A menor distância do ponto a uma base ou loja (trampolines.wall_gap: os retângulos das bases e shops.footprint)."""
    return trampolines.wall_gap(x, z, plots, shops)
