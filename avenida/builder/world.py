"""
O mapa do Avenida do Assalto (GDD 4 e 13.1): praça, 7 terrenos, avenida, 8 zonas com bioma, obras das zonas 7 e 8
e o horizonte (skyline.py). Os props que se repetem estão em decor.py.

O chão (grama, areia, mar, lagos) é terreno do Roblox, montado pelo servidor quando liga (TerrainBuilder e
Shared/TerrainPlan, Task 21); aqui ficam só as peças que precisam ser lisas e retas (pista, calçadas, praça, caminhos).
Alturas (topo): terreno -0,05 (TERRAIN["Top"]), água -0,8, props das zonas a partir de -0,15 (FLOOR: o pé fica 0,1
enterrado no terreno, nada flutua), camadas finas por cima do chão a partir de 0,05 (OVERLAY), praça 0,10 a 0,30
(anéis), pisos das bases 0,20, pista 0,12, calçada 0,30. Peças encostadas ficam afastadas 0,05 stud ou com as faces viradas para lados opostos (ver check_overlaps
em common.py). Decoração não colide, a não ser postes, prédios, pilares e troncos grossos (decor.py).

Fase 3 (Task 11): as casinhas do Bairro, as mansões do Bairro Nobre e os prédios da Cidade Neon são âncoras dos modelos do
Blender (art/blender/Casas.py; medidas, escolha pelo formato e escala pela altura em buildings.py), e as mesas de arenito do
Deserto são âncoras do modelo Mesa (R-A13). Os blocos ficam embaixo (sem modelo, nada muda) e só as Hitboxes colidem.
Task 12: os barcos da Praia (Lancha, Veleiro, BarcoPesca, Caiaque e BoiaPato, props.boat) e o píer (Pier, props.pier) são
âncoras dos modelos do Blender (art/blender/Barcos.py; medidas em boats.py), os barcos com Bob (balançam na Vida no mapa).
Task 15: a torre do salva-vidas, os quiosques, os guarda-sóis, as espreguiçadeiras, os castelos de areia, a rede de vôlei e
as plantas da Praia são âncoras dos modelos do Blender (art/blender/Praia.py; medidas em beach.py, os blocos em props.py).
Task 19b: os arbustos, as flores, os canteiros, as cercas vivas (também a das casinhas), as floreiras, as pedras e os arcos
de cerca viva são âncoras dos modelos do Blender (art/blender/Natureza.py; medidas em nature.py, os blocos em decor.py e
props.py), e os dois lagos do lado da praça saíram (PLAZA_LAWNS).
Task 19c: o que ainda era blocos vira âncora dos modelos do Blender (art/blender/Construcoes.py; medidas em structures.py,
os blocos nos ajudantes do props.py): a caixa-d'água, as casinhas de adobe e o muro (o arco de pedra) do Deserto, o carrossel
(o gazebo), o chafariz, os portões, as palmeiras-imperiais, a balaustrada e as topiarias do Bairro Nobre, a cobertura do
posto, a cerca branca e o parquinho do Bairro e a passarela da Praia; os morros de neve da zona 7 viram o modelo
MontanhaNeve (o do horizonte, Task 10), e o morro com cratera da zona 8 também (lava_hill, com a ponta cor de lava). O farol
do mar fica no skyline.py.
Task 20 (fase 3, build_avenue): a calçada de ladrilho (Texture com a imagem art/checker/ladrilho_calcada.png, tingida na cor
de cada placa), a quina redonda do meio-fio (um cilindro só visual), as faixas de pedestre de listras largas, os bueiros
redondos com grade e o halo de brilho das faixas da Cidade Neon.
Task 21 (fase 3, Cidade Neon caprichada; medidas em neon.py, modelos em art/blender/Neon.py): a pista da zona 4 molhada
(Reflectance) com poças de vidro, o vapor do bueiro (atributo Steam), o letreiro de bandeira dos prédios na moldura
LetreiroNeon e os outdoors na âncora Outdoor (os dois sorteando o mesmo de antes) e, depois de tudo o que a zona já sorteava
(neon_extras), os telões das fachadas (Screens), os hologramas e os holofotes (Sky) nos telhados, as barraquinhas de lanche e
as rotas dos carros voadores (SkyRoutes). O que se mexe é da Vida no mapa (StarterPlayerScripts/WorldLife).
Task 26 (fase 3, praça e Ferro-Velho; medidas em plaza.py, modelos em art/blender/Praca.py): o chafariz da praça (Chafariz, 3
níveis, com o atributo Fountain), a estátua dourada do mascote em cima dele (EstatuaMascote), as 2 floreiras redondas
(CanteiroPraca) e o Ferro-Velho (o Map.JunkShop é a âncora do OnibusSucata: o balcão de compra, a peça Counter com o PromptPoint,
fica com o nome e no lugar) viram âncoras dos modelos do Blender, sorteando o mesmo que os blocos de antes.
Task 27 (fase 3, bases em 3D; medidas em bases.py, modelo em art/blender/Bases.py): as linhas pintadas em volta de cada base
(a âncora LinhasBase, na cor da base, e as faixas em blocos) e a âncora Treadmill da esteira de velocidade (o PlotBuilder monta).
Task 28 (fase 3, tirolesa e escadas; medidas em zipline.py, modelos em art/blender/Tirolesa.py): a tirolesa do morro do Bairro
(o Config.Terrain.Mound) até a areia da Praia (build_zipline) e as escadas de mão em 4 telhados (build_ladders), depois das
zonas e sem sorteio.
Task 31 (fase 3, mar mais vivo; medidas em beach.py): no fim da Praia (sea_life, sem sorteio), a faixa de espuma na linha da
água e os pontos dos saltos dos peixes e do golfinho, longe do cabo da tirolesa, do píer e dos barcos. A água não muda.
Task 32 (fase 3, rua com mais detalhe; medidas em street.py, modelos em art/blender/Sinalizacao.py): nas esquinas de cada faixa
de pedestre, o semáforo (Semaforo, atributo Traffic: a Vida no mapa troca as cores) e a placa de rua (PlacaRua, o nome do jogo e
o da rua da zona) de cada lado (build_street, sem sorteio); e as casinhas do Bairro alinhadas em fileiras de frente para a pista,
cada uma com a ruazinha de pedra até a porta (bairro_houses), com os marcos do Bairro atrás delas.
Task 35 (fase 3, bichinhos): os lugares dos pombos na praça e dos caranguejos na areia da Praia (build_critters, peças fantasmas
na pasta Map.Critters, do mapa já montado, sem sorteio); a tela de cada jogador põe os bichos (StarterPlayerScripts/Critters).
A rua larga (25/12; estica.py e travessas.py): a pista com 48, a calçada com 10, cada zona com 240 e uma travessa por zona. As zonas, as
árvores da calçada e os lugares dos móveis continuam sorteados na planta de antes (os números soltos dos biomas, 26, 28, 240..., são dela) e
o estica.abrir leva tudo para a planta de agora; o que tem lugar por conta é desenhado direto nela (build_world).
"""
import math

import acabamento
import bases
import beach
import boats
import buildings
import cofrao
import corrida
import decor
import em_breve
import enfeites
import estica
import financeiro
import ground
import lawn
import museum
import neon as neon_spec  # as medidas da Task 21 (o nome `neon` é a paleta da zona nas funções daqui)
import obras
import placas
import plaza as plaza_spec  # as medidas da Task 26 (o nome `plaza` é a peça da zona segura em build_plaza)
import porco
import props
import ranking
import ruas
import shops
import small_shops
import skyline
import street as street_spec  # as medidas da Task 32 (o nome `street` é usado nas zonas para outras coisas)
import trampolines
import travessas
import zipline
from common import ANCHORS, BOXES, GAP, MAP, PART_SEEDS, RNG, SHOPS, TERRAIN, ZONE_COLORS, box, ghost, part, reseed, wall
from decor import B, C, D, FLOOR, OVERLAY, SIDEWALK, Wg, frame, sign
from rbxlx import CF, Color, Content, Inst, Int, Token, UDim2
from swap import anchor, hitbox, hitboxes, soft

TOP = 0.10  # topo da praça (borda) e dos terrenos
ROAD = 0.12  # topo da pista

ZL = MAP["ZoneLength"]
ZW = MAP["ZoneWidth"]
X0 = MAP["AvenueStartX"]
HALF = ZW // 2
ROAD_HALF = MAP["AvenueWidth"] // 2
LONGEST = 2048  # o maior tamanho de uma peça no Roblox, em cada eixo
EDGE = 271  # limite do mundo dos lados (muros invisíveis); o muro do oeste fica em ground.WEST
WALK0, WALK1 = travessas.WALK0, travessas.WALK1  # calçada: |z| de 24,9 a 34,95 (as lojas começam em 35)
LAMP_Z = travessas.SERVICE  # os postes, no meio da faixa de serviço da calçada (travessas.py)
BARRIER_X = X0 + MAP["ActiveZones"] * ZL
PAVING = "ladrilho_calcada"  # a imagem do ladrilho liso (art/checker/ladrilho.py), tingida na cor de cada placa (travessas.sidewalk)
# x dos postes de cada lado: os de antes (um a cada 40, desencontrados) na planta de agora e mais um em cada boca de travessa. Na zona 6, do lado
# -Z, por conta: a boca da praça do Banco fica livre (travessas.BANK)
LAMP_X = {1: sorted([estica.X(X0 + 20 + 40.0 * k) for k in range(30)] + [278.5, 380.0, 534.0, 860.0, 1063.5, 1307.5]),
          -1: sorted([estica.X(X0 + 10 + 40.0 * k) for k in range(25)] + [244.5, 414.0, 534.0, 894.0, 1063.5]
                     + [1255.0, 1310.0, 1336.0, 1362.0, 1422.0, 1462.0])}
# O nome de uma lojinha é baixo: um poste até uns 37 studs antes dela risca o nome para quem vem da praça pelo meio da pista (test_estica). Os que caíam
# ali foram para o vão entre as lojas ou para depois da porta (o x de antes -> o de agora), e os dois que cortavam a vitrine da Pé de Vento e da Moeda
# Forte, para o lado da loja; na frente da porta não fica nenhum (small_shops.clear)
FOR_THE_NAMES = {-1: {95.0: 76.0, 215.0: 226.0, 244.5: 247.5, 295.0: 278.5, 615.0: 634.0, 735.0: 750.0, 1095.0: 1112.5}, 1: {825.0: 841.5, 985.0: 995.0, 1105.0: 1103.0, 1345.0: 1358.0}}
LAMP_X = {side: sorted(FOR_THE_NAMES[side].get(x, x) for x in xs) for side, xs in LAMP_X.items()}
ASSET_IDS = {}  # as imagens enviadas (Shared/AssetIds) do build_world em andamento: os telões da Cidade Neon (Task 21)


def zone_x0(n):
    return X0 + ZL * (n - 1)


class Placer:
    """Guarda retângulos já ocupados (x, z) para os enfeites das zonas não se sobreporem.
    Task 32 (as ruazinhas do Bairro): `crowns` são as reservas das árvores da calçada (build_boulevard; a copa passa por cima de
    uma ruazinha, só o tronco atrapalha) e `sidewalk` os móveis da beira de fora da calçada, (lado, x0, x1) (build_street; a
    boca de uma ruazinha fica livre deles)."""

    def __init__(self):
        self.rects = []
        self.crowns = []
        self.sidewalk = []

    def reserve(self, cx, cz, w, d, m=0.0):
        self.rects.append((cx - w / 2 - m, cz - d / 2 - m, cx + w / 2 + m, cz + d / 2 + m))

    def reserve_crown(self, cx, cz, w, d):
        """Reserva como reserve e marca como copa de árvore da calçada (o tronco no meio)."""
        self.reserve(cx, cz, w, d)
        self.crowns.append((self.rects[-1], (cx, cz)))

    def free_under_crowns(self, cx, cz, w, d, m, trunk):
        """Como free, mas a reserva de uma árvore da calçada só conta no tronco: o retângulo a `trunk` ou mais do meio dele (a
        copa passa por cima de um carro parado no gramado da frente, Task 32)."""
        x0, z0, x1, z1 = cx - w / 2 - m, cz - d / 2 - m, cx + w / 2 + m, cz + d / 2 + m
        crowns = {r for r, _ in self.crowns}
        if not all(x1 <= r[0] or x0 >= r[2] or z1 <= r[1] or z0 >= r[3] for r in self.rects if r not in crowns):
            return False
        return all(math.hypot(max(x0 - tx, 0, tx - x1), max(z0 - tz, 0, tz - z1)) >= trunk for _, (tx, tz) in self.crowns)

    def path_free(self, x, z0, z1, width, trunk, m=0.5):
        """A ruazinha (Task 32) de largura `width` em x, de z0 a z1 (do mesmo lado), livre: fora das reservas (a de uma árvore da
        calçada só conta no tronco: o meio da ruazinha a `trunk` ou mais dele) e, na boca dela (a beira da calçada), fora dos
        móveis da calçada daquele lado."""
        x0, x1 = x - width / 2 - m, x + width / 2 + m
        lo, hi = min(z0, z1) - m, max(z0, z1) + m
        crowns = {r for r, _ in self.crowns}
        if not all(x1 <= r[0] or x0 >= r[2] or hi <= r[1] or lo >= r[3] for r in self.rects if r not in crowns):
            return False
        if any(lo < tz < hi and abs(tx - x) < trunk for _, (tx, tz) in self.crowns):
            return False
        side = 1 if z0 + z1 > 0 else -1
        return all(s != side or x1 <= a or x0 >= b for s, a, b in self.sidewalk)

    def free(self, cx, cz, w, d, m=1.5):
        x0, z0, x1, z1 = cx - w / 2 - m, cz - d / 2 - m, cx + w / 2 + m, cz + d / 2 + m
        return all(x1 <= r[0] or x0 >= r[2] or z1 <= r[1] or z0 >= r[3] for r in self.rects)

    def spot(self, zx0, w, d, zlo, zhi, side, margin=1.5, tries=40, xpad=3):
        """Sorteia um lugar livre w x d na faixa |z| entre zlo e zhi do lado `side` da zona que começa em zx0
        (a pelo menos xpad das pontas da zona)."""
        for _ in range(tries):
            cx = RNG.uniform(zx0 + w / 2 + xpad, zx0 + ZL - w / 2 - xpad)
            cz = side * RNG.uniform(zlo + d / 2, zhi - d / 2)
            if self.free(cx, cz, w, d, margin):
                self.reserve(cx, cz, w, d)
                return cx, cz
        return None


class Keepout:
    """Lugares proibidos no lado oeste (praça, terrenos, caminhos, cerca viva) e o que já foi posto (círculos)."""

    def __init__(self):
        self.circles = []
        self.rects = []
        self.rings = []

    def circle(self, x, z, r):
        self.circles.append((x, z, r))

    def rect(self, cx, cz, ang, ha, hb):
        """Retângulo com meio-comprimento ha no rumo `ang` (graus, no plano XZ) e meia-largura hb."""
        a = math.radians(ang)
        self.rects.append((cx, cz, math.cos(a), math.sin(a), ha, hb))

    def ring(self, r0, r1, a0, a1):
        self.rings.append((r0, r1, a0, a1))

    def free(self, x, z, r):
        if not (-EDGE + 4 + r < x < X0 - 4 - r and abs(z) < EDGE - 4 - r):
            return False
        for cx, cz, cr in self.circles:
            if math.hypot(x - cx, z - cz) < cr + r:
                return False
        for cx, cz, ax, az, ha, hb in self.rects:
            dx, dz = x - cx, z - cz
            if abs(dx * ax + dz * az) < ha + r and abs(-dx * az + dz * ax) < hb + r:
                return False
        rr, ang = math.hypot(x, z), math.degrees(math.atan2(z, x)) % 360
        for r0, r1, a0, a1 in self.rings:
            if r0 - r < rr < r1 + r and a0 <= ang <= a1:
                return False
        return True

    def copy(self):
        k = Keepout()
        k.circles, k.rects, k.rings = list(self.circles), list(self.rects), list(self.rings)
        return k

    def spot(self, x0, x1, z0, z1, r, tries=60, pred=None):
        for _ in range(tries):
            x, z = RNG.uniform(x0, x1), RNG.uniform(z0, z1)
            if (pred is None or pred(x, z)) and self.free(x, z, r):
                self.circle(x, z, r)
                return x, z
        return None


# ------------------------------------------------------------------ casas e prédios das zonas

HOUSE_WALLS = [(245, 232, 200), (250, 240, 215), (250, 226, 165), (192, 228, 205), (188, 216, 240), (250, 208, 180), (226, 212, 240)]
HOUSE_ROOFS = [(200, 60, 50), (200, 60, 50), (210, 95, 55), (60, 86, 140), (72, 128, 82), (128, 86, 62)]
DOORS = [(110, 70, 45), (60, 110, 150), (60, 120, 80), (200, 60, 50), (250, 250, 245)]


GLOW = {"NightGlow": True}  # a janela acende à noite (Task 22: a tela, StarterPlayerScripts/NightLights, a põe em Neon)


def house(m, cx, zf, side, name, s, wall_c, roof_c, trim=(250, 248, 240), fence=None):
    """Casinha do Bairro com a frente em zf olhando a pista: âncora do modelo `name` (CasinhaBairro<k>, buildings.house_model)
    na escala s; o corpo em blocos é o corpo do modelo nessa escala (buildings.fit), e só as Hitboxes (o corpo e, no
    alpendre, as duas colunas) colidem. Color_Parede, Color_Telhado e Color_Porta repintam o modelo nas cores sorteadas.
    Versão em blocos: corpo, rodapé, telhado de duas águas (cunhas; a CasinhaBairro3 com a empena para a rua), chaminé, porta,
    janelas com moldura e degrau; alpendre (laje e duas colunas) na CasinhaBairro2 e floreiras na CasinhaBairro1.
    Task 32: a porta, o degrau e o portãozinho ficam no x da porta do modelo (buildings.DOOR_STEP: a CasinhaBairro3 tem a porta
    de lado e, em blocos, uma janela larga do outro lado, como o modelo); a ruazinha (bairro_path) chega no degrau.
    fence: "white" (cerca branca de ripas com portãozinho, âncoras do modelo CercaBranca pelo props.picket_fence) ou "hedge"
    (cerca viva baixa, âncora do modelo CercaViva pelo decor.hedge) a 6 studs da frente, fora da âncora da casinha."""
    f = -side  # a frente olha para a pista
    ry = 0 if side > 0 else 180  # o -Z do modelo para a pista
    W, H, Dp = buildings.MODELS[name]["body"]
    w, h, d = W * s, H * s, Dp * s
    cz = zf - f * d / 2
    dx = buildings.DOOR_STEP[name][0] * s * side  # o x da porta do modelo (o X do modelo vira -X do mundo no lado -Z)
    hold = Inst("Model", "House")
    door_c = RNG.choice(DOORS)
    D(hold, "HouseBody", cx, FLOOR + h / 2, cz, w, h, d, wall_c)
    D(hold, "HouseBase", cx, FLOOR + 0.3, cz, w + 0.3, 0.7, d + 0.3, (190, 182, 170), "Concrete", shadow=False)
    rh = min(w, d) * 0.34
    if name == "CasinhaBairro3":  # a empena para a rua: as duas águas para os lados
        for k, wry in ((-1, ry + 90), (1, ry - 90)):
            x, z = frame(cx, cz, ry)(k * (w + 2) / 4, 0)
            Wg(hold, "Roof", x, FLOOR + h + rh / 2, z, d + 2, rh, (w + 2) / 2, roof_c, ry=wry, shadow=True)
    else:
        for k, wry in ((1, ry), (-1, ry + 180)):  # água da frente e água de trás
            Wg(hold, "Roof", cx, FLOOR + h + rh / 2, cz + k * f * (d + 2) / 4, w + 2, rh, (d + 2) / 2, roof_c, ry=wry, shadow=True)
    D(hold, "Chimney", cx + w / 4, FLOOR + h + rh * 0.55 + 0.9, cz - f * d / 4, 1.6, rh * 0.9 + 1.8, 1.6, (160, 92, 72), "Brick", shadow=True)
    D(hold, "DoorFrame", cx + dx, FLOOR + 2.95, zf + f * 0.1, 3.8, 5.6, 0.2, trim)
    D(hold, "Door", cx + dx, FLOOR + 2.7, zf + f * 0.3, 3.0, 5.0, 0.2, door_c, "Wood")
    wy = FLOOR + 0.15 + h * 0.56
    if dx:  # a janela larga do outro lado da porta (a do modelo: 4,4 x 2,8 em -3,3 do X dele)
        x = cx - dx * 3.3 / buildings.DOOR_STEP[name][0]
        D(hold, "WindowFrame", x, wy, zf + f * 0.1, 4.4 * s + 0.8, 3.6, 0.2, trim)
        D(hold, "Window", x, wy, zf + f * 0.3, 4.4 * s, 2.8, 0.2, (175, 215, 235), exact=True, attributes=GLOW)
    for k in () if dx else (-1, 1):
        x = cx + k * w / 3.2
        D(hold, "WindowFrame", x, wy, zf + f * 0.1, 3.4, 3.4, 0.2, trim)
        D(hold, "Window", x, wy, zf + f * 0.3, 2.6, 2.6, 0.2, (175, 215, 235), exact=True, attributes=GLOW)
        if name == "CasinhaBairro1":  # floreira
            D(hold, "WindowBox", x, wy - 1.95, zf + f * 0.55, 3.0, 0.6, 0.7, (150, 100, 65), "WoodPlanks")
            for j in (-1, 1):
                B(hold, "Flower", x + j * 0.7, wy - 1.45, zf + f * 0.6, 0.7, RNG.choice(decor.FLOWERS))
    D(hold, "Step", cx + dx, FLOOR + 0.25, zf + f * 1.2, 5, 0.5, 1.9, (200, 195, 185), "Concrete")
    if name == "CasinhaBairro2":  # alpendre: laje em cima das duas colunas do modelo (as Hitboxes redondas)
        posts = buildings.MODELS[name]["solids"]
        top = posts[0][1] * s + posts[0][4] * s / 2
        pz = -posts[0][2] * s  # da frente da casa ao meio das colunas (o corpo vai de -d/2 a d/2)
        D(hold, "PorchRoof", cx, FLOOR + top + 0.18, zf + f * (pz - d / 2) * 0.5 + f * 0.6, abs(posts[0][0]) * 2 * s + 2.4, 0.35,
          pz - d / 2 + 1.6, roof_c, shadow=True)
        for px, py, pzz, pd, ph, _, _ in posts:
            x, z = frame(cx, cz, ry)(px * s, pzz * s)
            D(hold, "PorchPost", x, FLOOR + py * s, z, 0.35, ph * s, 0.35, trim)
    anchor(hold, name, cx, FLOOR, cz, ry=ry, scale=s, colors={"Parede": wall_c, "Telhado": roof_c, "Porta": door_c})
    hitboxes(hold, buildings.solid_boxes(name), cx, FLOOR, cz, ry, s)
    m.add(hold)
    if fence:
        zy = zf + f * 6
        half = w / 2 + street_spec.HOUSES["fence_out"]
        for k in (-1, 1):
            u0, u1 = street_spec.HOUSES["gate"], half - k * dx  # do portão (na porta) até a ponta
            fx = cx + dx + k * (u0 + u1) / 2
            if fence == "hedge":
                decor.hedge(m, fx, zy, u1 - u0, 1.2, 1.8, y0=FLOOR, color=(50, 125, 60), shadow=False)
            else:
                props.picket_fence(m, cx + dx, zy, k, u0, u1, trim)


def bairro_path(m, pl, x, side, far):
    """A ruazinha de pedra de uma casinha do Bairro (Task 32, street.PATH): uma peça reta (Ruazinha) em x, da beira de fora da
    calçada (|z| = WALK1 + GAP) até |z| = far (embaixo do degrau da porta), fina, no nível do chão (o fundo no OVERLAY, como as
    outras camadas finas: sem cintilar com o terreno nem com o xadrez), sem colisão, toque, consulta nem sombra. Fica
    reservada no Placer (nada sorteado depois cai em cima dela)."""
    P = street_spec.PATH
    near = WALK1 + GAP
    D(m, "Ruazinha", x, OVERLAY + P["thick"] / 2, side * (near + far) / 2, P["width"], P["thick"], far - near, P["color"],
      P["material"], shadow=False)
    pl.reserve(x, side * (near + far) / 2, P["width"], far - near)


def bairro_houses(m, pl, x0, pal):
    """As casinhas do Bairro (Task 32, spec A.10) alinhadas de frente para a pista, em fileiras de passo igual (street.HOUSES; os
    lugares de bairro_slots: a do meio meio passo para o lado, a de trás atrás das da frente), cada uma com a ruazinha de pedra
    dela (bairro_path) da beira da calçada até o degrau da porta do modelo, que passa no meio das casinhas da frente. Um lugar
    fica vazio se a casinha com o terreno dela (a cerca e a caixa de correio na frente, um pouco atrás) ou a ruazinha não cabem
    (a torre do relógio, a loja, o ponto de ônibus, uma casinha da frente...): a de trás só entra onde a da frente ficou vazia.
    Cada casinha sorteia o modelo e a altura (se não cabe, tenta as outras, a mais estreita primeiro), a garagem (o carro
    parado, bairro_car), a cerca (a CasinhaBairro3, de porta de lado, nunca a branca: um lado ficaria curto demais para o
    modelo da cerca) e as cores. Os carros entram depois de todas as casinhas e ruazinhas dos dois lados (um carro não tapa a
    ruazinha de outra casinha): primeiro no gramado da frente da fileira da frente, à vista de quem passa, onde couber; depois
    o das garagens sorteadas; e, se o Bairro ainda tem menos de HOUSES["cars"], nos quintais das casinhas até chegar lá."""
    H, P = street_spec.HOUSES, street_spec.PATH
    homes, garages = [], []
    for side in (-1, 1):
        for k, hx in bairro_slots(x0):
            row = H["rows"][k]
            first = buildings.house_model(RNG.uniform(12, 15.5), RNG.uniform(11, 14))  # a casinha pelo formato
            h = RNG.uniform(6.4, 8.2)
            names = [first] + sorted((n for n in buildings.HOUSES if n != first), key=lambda n: buildings.MODELS[n]["body"][0])
            fit = None
            for name in names:
                s, (w, _, d) = buildings.fit(name, h)
                door = hx + buildings.DOOR_STEP[name][0] * s * side
                far = row - street_spec.door_gap(name, s) + P["tuck"]
                span, deep = w + 2 * H["fence_out"], d + H["yard"][0] + H["yard"][1]
                rect = (hx, side * (row - H["yard"][0] + deep / 2), span, deep)
                if hx + span / 2 > x0 + ZL - 2:
                    continue
                if pl.free(*rect, 0.2) and pl.path_free(door, side * (WALK1 + GAP), side * far, P["width"], P["trunk"]):
                    fit = (name, s, w, d, door, far, rect)
                    break
            if fit is None:
                continue
            name, s, w, d, door, far, rect = fit
            garage = RNG.random() < 0.3
            fence = RNG.choice(("hedge", "hedge", None) if door != hx else ("white", "white", "hedge", None))
            wall_c = pal[1] if RNG.random() < 0.35 else RNG.choice(HOUSE_WALLS)
            roof_c = pal[2] if RNG.random() < 0.4 else RNG.choice(HOUSE_ROOFS)
            pl.reserve(*rect)
            house(m, hx, side * row, side, name, s, wall_c, roof_c, fence=fence)
            bairro_path(m, pl, door, side, far)
            if fence or garage:  # a caixa de correio do lado da ruazinha (do lado do meio da casinha)
                mail = H["mailbox"] * (-1 if door > hx + 0.5 else 1)
                decor.mailbox(m, door + mail, side * (row - 7.2), 0 if side < 0 else 180)
            homes.append((side, k, hx, row, w, d, door))
            if garage:
                garages.append(homes[-1])
    # os carros (bairro_car): primeiro no gramado da frente da fileira da frente, à vista de quem passa na avenida, onde couber
    # (até HOUSES["cars"]); depois o das garagens sorteadas que ainda não têm; e, se faltar, nos quintais da frente das de trás
    # e, por último, do lado ou atrás da casinha
    have = set()

    def park(i, kinds):
        if i not in have and bairro_car(m, pl, *homes[i], kinds=kinds):
            have.add(i)

    for i in range(len(homes)):
        if len(have) < H["cars"]:
            park(i, ("front",))
    for i, home in enumerate(homes):
        if home in garages:
            park(i, CAR_KINDS)
    for kinds in (("yard",), ("side", "back")):
        for i in range(len(homes)):
            if len(have) < H["cars"]:
                park(i, kinds)


# a pegada no chão do MODELO do carro parado (largura, comprimento), que passa um pouco da Hitbox (props.CAR_DRAWN na escala de
# sempre), e a folga dela para uma ruazinha ou outra reserva do Placer
CAR_SPOT = tuple(c * props.CAR_SCALE for c in props.CAR_DRAWN)
CAR_CLEAR = 0.2


CAR_KINDS = ("front", "yard", "side", "back")


def bairro_car(m, pl, side, k, hx, row, w, d, door, kinds=CAR_KINDS):
    """O carro parado de uma casinha do Bairro (Task 32), no primeiro lugar livre (no Placer, pela pegada do modelo, CAR_SPOT,
    com CAR_CLEAR de folga) dos tipos `kinds`, nesta ordem:
      front  o gramado da frente da fileira da frente (entre a calçada e o terreno das casinhas da frente, à vista de quem passa
             na avenida), de lado para a pista, colado na ruazinha da casinha (um de cada lado; a copa das árvores da calçada
             passa por cima, só o tronco conta). Entre duas ruazinhas a 13 studs não cabe: cabe onde a do lado falta (na ponta
             de uma fileira, do lado de uma ruazinha que passa por um lugar vazio da frente);
      yard   nas fileiras de trás, o quintal da frente da casinha, encostado no terreno dela, colado na ruazinha;
      side   do lado da casinha, depois da ponta da cerca;
      back   no quintal de trás, de lado.
    Devolve o tipo do lugar, ou None se não coube."""
    H, P = street_spec.HOUSES, street_spec.PATH
    cw, cl = CAR_SPOT
    along = P["width"] / 2 + CAR_CLEAR + cl / 2  # do meio da ruazinha ao meio do carro de lado para a pista
    lawn = (WALK1 + H["rows"][0] - H["yard"][0]) / 2  # o meio do gramado da frente da fileira da frente
    spots = [("front", door + k2 * along, side * lawn, cl, cw, 90 * k2) for k2 in (1, -1)]
    if k > 0:
        yard = row - H["yard"][0] - CAR_CLEAR - cw / 2 - 0.3
        spots += [("yard", door + k2 * along, side * yard, cl, cw, 90 * k2) for k2 in (1, -1)]
    beside = w / 2 + H["fence_out"] + CAR_CLEAR + cw / 2
    spots += [("side", hx + k2 * beside, side * (row + 3), cw, cl, 180 if side > 0 else 0) for k2 in (1, -1)]
    spots.append(("back", hx, side * (row + d + H["yard"][1] + CAR_CLEAR + cw / 2), cl, cw, 90))
    m_ = CAR_CLEAR - 0.05  # a folga na conferência (um pouco menos que a do lugar: o arredondamento não tira o lugar)
    for kind, gx, gz, sw, sd, ry in spots:
        if kind not in kinds:
            continue
        if pl.free_under_crowns(gx, gz, sw, sd, m_, CAR_TRUNK) if kind in ("front", "yard") else pl.free(gx, gz, sw, sd, m_):
            pl.reserve(gx, gz, sw, sd)
            props.car(m, gx, gz, ry)
            return kind
    return None


def mansion(m, cx, cz, side, pal):
    """Mansão do Bairro Nobre: corpo de dois andares com rodapé, faixa dourada entre os andares, cornija e telhado de
    duas águas de ardósia, duas chaminés, alas baixas dos lados, pórtico com 4 colunas e frontão, e porta e janelas com
    moldura dourada. Âncora do modelo Mansao (desenhado neste tamanho, escala 1); só as Hitboxes colidem (o corpo, as alas,
    o piso do pórtico e as 4 colunas: buildings.solid_boxes)."""
    f = -side
    ry = 0 if side > 0 else 180
    W, H, Dp = buildings.MODELS["Mansao"]["body"]
    w, d, h = W, Dp, H
    root, m = m, Inst("Model", "Mansion")
    zf = cz + f * d / 2
    white, gold = pal[1], pal[2]
    slate = (64, 74, 100)
    D(m, "Mansion", cx, FLOOR + h / 2, cz, w, h, d, white)
    D(m, "MansionPlinth", cx, FLOOR + 0.4, cz, w + 0.4, 1.0, d + 0.3, (205, 200, 190), "Marble", shadow=False)
    D(m, "MansionBand", cx, FLOOR + 6.6, cz, w + 0.3, 0.5, d + 0.3, gold, "Metal", exact=True, shadow=True)
    D(m, "MansionCornice", cx, FLOOR + h + 0.4, cz, w + 1.2, 0.8, d + 1.2, (245, 243, 238), "Marble", shadow=True)
    rtop = FLOOR + h + 0.8
    front_ry = 0 if f < 0 else 180
    for k, wry in ((1, front_ry), (-1, front_ry + 180)):
        Wg(m, "MansionRoof", cx, rtop + 3.0, cz + k * f * (d + 1) / 4, w + 1, 6.0, (d + 1) / 2, slate, "Slate", ry=wry, shadow=True)
    for k in (-1, 1):
        D(m, "MansionChimney", cx + k * w / 3, rtop + 4.0, cz - f * 2.5, 1.8, 6.0, 1.8, (235, 230, 222), "Brick", shadow=True)
    # alas baixas dos lados (um pouco para trás da frente)
    for k in (-1, 1):
        wx = cx + k * (w / 2 + 4.45)
        D(m, "MansionWing", wx, FLOOR + 4.45, cz - f * 2, 9, 9, 14, white)
        D(m, "MansionWingTop", wx, FLOOR + 9.25, cz - f * 2, 9.6, 0.6, 14.6, gold, "Metal", exact=True, shadow=True)
        D(m, "WindowFrame", wx, FLOOR + 4.6, cz + f * 5.1, 3.4, 4.2, 0.2, gold, "Metal", exact=True)
        D(m, "Window", wx, FLOOR + 4.6, cz + f * 5.3, 2.6, 3.4, 0.2, (175, 215, 235), exact=True, attributes=GLOW)
    # pórtico: laje e frontão triangular apoiados em 4 colunas
    pz = zf + f * 3.5
    D(m, "PorchFloor", cx, FLOOR + 0.35, pz, 16, 0.7, 7, (235, 232, 225), "Marble")
    D(m, "PorchStep", cx, FLOOR + 0.15, zf + f * 7.75, 12, 0.3, 1.4, (235, 232, 225), "Marble")
    for k in range(4):
        C(m, "Column", cx - 6 + k * 4, FLOOR + 0.7 + 4.4, pz + f * 2.5, 8.8, 1.3, white, "Marble")
    D(m, "PorchRoof", cx, FLOOR + 9.5 + 0.4, pz, 16.6, 0.8, 7.4, gold, "Metal", shadow=True)
    for k in (-1, 1):  # cunhas de lado (o triângulo olha para a frente), cada uma descendo para fora
        Wg(m, "Pediment", cx + k * 4.15, FLOOR + 10.35 + 1.6, pz, 7.2, 3.2, 8.3, white, ry=90 if k < 0 else -90, shadow=True)
    D(m, "DoorFrame", cx, FLOOR + 0.72 + 3.2, zf + f * 0.1, 5.0, 6.4, 0.2, gold, "Metal", exact=True)
    D(m, "Door", cx, FLOOR + 0.7 + 3, zf + f * 0.3, 4, 6, 0.3, (90, 60, 40), "Wood")
    for k in (-1, 1):
        for fl in range(2):
            x = cx + k * 11.5
            D(m, "WindowFrame", x, FLOOR + 3.6 + fl * 5.6, zf + f * 0.1, 3.4, 4.2, 0.2, gold, "Metal", exact=True)
            D(m, "Window", x, FLOOR + 3.6 + fl * 5.6, zf + f * 0.3, 2.6, 3.4, 0.2, (175, 215, 235), exact=True, attributes=GLOW)
    anchor(m, "Mansao", cx, FLOOR, cz, ry=ry, colors={"Parede": white, "Telhado": slate})
    hitboxes(m, buildings.solid_boxes("Mansao"), cx, FLOOR, cz, ry)
    root.add(m)


WINDOW_LIT = [(54, 46, 100), (36, 80, 98), (92, 66, 50), (72, 42, 88), (42, 64, 108)]  # janelas acesas (neon fraco)
BLADES = [("HOTEL", "NEON_HOTEL"), ("CINEMA", "NEON_CINEMA"), ("PIZZARIA", "NEON_PIZZA"), ("FLIPERAMA", "NEON_ARCADE"),
          ("KARAOKÊ", "NEON_KARAOKE"), ("LANCHES", "NEON_SNACKS")]


def neon_tower(m, cx, cz, side, name, s, neon, blade=None):
    """Prédio da Cidade Neon: âncora do modelo `name` (PredioNeon1 baixo ou PredioNeon2 alto, buildings.tower_model) na
    escala s, com o corpo em blocos do tamanho do corpo do modelo nessa escala; só a Hitbox (o corpo) colide. Color_Parede,
    Color_Janela (as janelas acesas), Color_Faixa (a faixa de neon do alto e o letreiro) e Color_Quina (o neon da quina)
    repintam o modelo. Versão em blocos: na frente, um painel de janelas acesas (neon fraco) com lajes e montantes escuros
    por cima (a grade de janelas), faixa de neon no alto, faixa vertical na quina, letreiro e antena no topo.
    blade=(texto, chave): o letreiro de bandeira com o texto (dos dois lados) sai de um montante da frente e encosta nas
    lajes do modelo, fora da âncora do prédio, na âncora dele (props.neon_blade: a moldura LetreiroNeon, Task 21).
    Devolve o prédio (o centro, o lado, o modelo, a escala, o tamanho do corpo, o giro, a cor da faixa e se tem letreiro):
    os telões, os hologramas e os holofotes da Task 21 vão nele (neon_extras)."""
    f = -side
    ry = 0 if side > 0 else 180
    W, H, Dp = buildings.MODELS[name]["body"]
    w, h, d = W * s, H * s, Dp * s
    zf = cz + f * d / 2
    L = frame(cx, cz, ry)
    hold = Inst("Model", "NeonTower")
    body = (34, 34, 50)
    c1, c2 = RNG.sample(neon, 2)
    lit = RNG.choice(WINDOW_LIT)
    D(hold, "Tower", cx, FLOOR + h / 2, cz, w, h, d, body, "Concrete")
    bot, top = 4.0, h - 3.0
    D(hold, "TowerWindows", cx, FLOOR + (bot + top) / 2, zf + f * 0.15, w - 2.4, top - bot, 0.2, lit, "Neon", exact=True, shadow=False)
    floors = max(2, int((top - bot) // 5))
    for k in range(floors + 1):
        y = FLOOR + bot + k * (top - bot) / floors
        if k == floors:
            D(hold, "TowerNeonBand", cx, y, zf + f * 0.45, w - 1.6, 1.4, 0.3, c1, "Neon", exact=True, shadow=False)
        else:
            D(hold, "TowerSlab", cx, y, zf + f * 0.45, w - 1.6, 1.4, 0.3, (46, 46, 64), "Concrete", shadow=False)
    cols = max(2, int(w // 6))
    for k in range(1, cols):
        x = cx - (w - 2.4) / 2 + k * (w - 2.4) / cols
        D(hold, "TowerMullion", x, FLOOR + (bot + top) / 2, zf + f * 0.435, 0.7, top - bot, 0.23, (46, 46, 64), "Concrete", shadow=False)
    x, z = L(-(w / 2 + 0.15), -d / 2 + 1.2)  # a quina de neon do modelo: à direita de quem olha a frente
    D(hold, "CornerNeon", x, FLOOR + h / 2, z, 0.3, h - 4, 0.6, c2, "Neon", exact=True, shadow=False)
    D(hold, "RoofBox", cx - w / 4, FLOOR + h + 1.2, cz, 5, 2.4, 5, (50, 50, 66), "Metal")
    D(hold, "RoofSign", cx + w / 5, FLOOR + h + 2.05, zf - f * 2.5, w * 0.45, 4, 0.6, c1, "Neon", exact=True)
    C(hold, "Antenna", cx - w / 4, FLOOR + h + 2.4 + 4, cz, 8, 0.35, (160, 160, 170), "Metal", shadow=False)
    B(hold, "AntennaLight", cx - w / 4, FLOOR + h + 10.6, cz, 0.8, (255, 60, 80), "Neon", exact=True)
    anchor(hold, name, cx, FLOOR, cz, ry=ry, scale=s, colors={"Parede": body, "Telhado": (50, 50, 66), "Janela": lit, "Faixa": c1, "Quina": c2})
    hitboxes(hold, buildings.solid_boxes(name), cx, FLOOR, cz, ry, s)
    m.add(hold)
    if blade:
        text, key = blade
        k = RNG.choice((-1, 1))
        bx = cx + k * (W / 2 - buildings.BLADE_INSET) * s  # no montante da frente
        by = FLOOR + min(h - 6, RNG.uniform(10, 16))
        bz = zf + f * (buildings.PLATE_OUT * s + 3.0)  # sai das lajes do modelo na direção da pista
        props.neon_blade(m, bx, by, bz, text, key, c2, side)
    return dict(cx=cx, cz=cz, side=side, name=name, s=s, w=w, h=h, d=d, ry=ry, glow=c1, blade=bool(blade))


# ------------------------------------------------------------------ obras (zonas 7 e 8)
# Task 33 (fase 3, zonas em obras caprichadas; medidas em obras.py, modelos em art/blender/Obras.py): cada peça do canteiro
# (o andaime, o prédio em obra, o monte de terra, o guindaste e o tapume, no lugar da placa "Em breve") e os cones e cavaletes da
# frente da barreira são âncoras, sorteando o mesmo que os blocos de antes; o tapume leva a arte da zona que vem e os operários
# ficam no alto dos andaimes e do lado dos tapumes (sem sorteio). Nada colide, a não ser a Hitbox dos operários.

def cone(m, x, z, y0=FLOOR):
    """Cone de obra com o pé em y0 (no chão de terreno, FLOOR; em cima da pista, ROAD). Âncora do modelo Cone no meio do pé;
    nada colide (enfeite, como os blocos)."""
    c = Inst("Model", "TrafficCone")
    D(c, "ConeBase", x, y0 + 0.15, z, 2, 0.3, 2, (40, 40, 44))
    D(c, "Cone", x, y0 + 0.3 + 0.9, z, 1.2, 1.8, 1.2, (255, 120, 30))
    D(c, "ConeStripe", x, y0 + 0.3 + 0.95, z, 1.3, 0.4, 1.3, (255, 255, 255), exact=True)
    D(c, "ConeTip", x, y0 + 0.3 + 2.2, z, 0.7, 0.8, 0.7, (255, 120, 30))
    return props.structure_anchor(c, m, "Cone", x, y0, z, spec=obras)


def barrier_board(m, x, z, y0=FLOOR):
    """Cavalete listrado vermelho e branco. Âncora do modelo Cavalete no meio da caixa dos blocos (obras.CAVALETE: as faixas
    saem 1 stud para +X dos pés); nada colide (enfeite, como os blocos)."""
    b = Inst("Model", "Sawhorse")
    for k in range(3):
        c = (230, 60, 50) if k % 2 == 0 else (245, 245, 245)
        D(b, "BarStripe", x - 2 + k * 2 + 1, y0 + 2.4, z, 2, 1.2, 0.4, c)
    for k in (-1, 1):
        D(b, "BarLeg", x + k * 2.6, y0 + 1.4, z, 0.4, 2.8, 0.6, (90, 90, 100), "Metal")
    return props.structure_anchor(b, m, "Cavalete", x + obras.CAVALETE["at"], y0, z, spec=obras)


def scaffold(m, cx, cz, w, d, h, side=1):
    """Andaime de w x d e altura h com int(h // 6) andares de tábuas. Âncora do modelo Andaime<andares> de frente (-Z) para a
    pista (o lado `side`); nada colide (como os blocos)."""
    s = Inst("Model", "Scaffold")
    for sx in (-1, 1):
        for sz in (-1, 1):
            D(s, "ScPole", cx + sx * w / 2, FLOOR + h / 2, cz + sz * d / 2, 0.5, h, 0.5, (200, 200, 208), "Metal", shadow=True)
    for lv in range(1, int(h // 6) + 1):
        y = FLOOR + lv * h / (int(h // 6) + 1)
        D(s, "ScPlank", cx, y, cz, w - 0.5, 0.3, d - 0.5, (170, 130, 80), "WoodPlanks", shadow=True)
        for sz in (-1, 1):
            D(s, "ScRail", cx, y + 1.1, cz + sz * d / 2, w, 0.3, 0.3, (230, 190, 40), "Metal", shadow=True)
    return props.structure_anchor(s, m, f"Andaime{obras.scaffold_levels(h)}", cx, FLOOR, cz, ry=0 if side > 0 else 180, spec=obras)


def skeleton(m, cx, cz, w, h, color, side=1):
    """Prédio em construção: pilares e lajes de concreto (aparece de longe, por cima da barreira). Âncora do modelo
    PredioObra<lajes> de frente (-Z) para a pista, com Color_Pilar = a cor sorteada do primeiro pilar; nada colide."""
    s = Inst("Model", "Skeleton")
    floors = int(h // 8)
    columns = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            columns.append(D(s, "Column", cx + sx * (w / 2 - 1), FLOOR + h / 2, cz + sz * (w / 2 - 1), 1.6, h, 1.6, color, "Concrete",
                             shadow=True))
    for lv in range(1, floors + 1):
        D(s, "FloorSlab", cx, FLOOR + lv * 8, cz, w, 0.8, w, (150, 155, 165), "Concrete", shadow=True)
    c = columns[0].props["Color"]
    return props.structure_anchor(s, m, f"PredioObra{floors}", cx, FLOOR, cz, ry=0 if side > 0 else 180,
                                  colors={"Pilar": (c.r, c.g, c.b)}, spec=obras)


def dirt(m, cx, cz, side=1, color=obras.EARTH):
    """Monte de terra em 3 degraus (a terra clara de obras.EARTH). Âncora do modelo MonteTerra de frente (-Z) para a pista,
    com Color_Terra = a cor sorteada do primeiro degrau e Color_Camada = ela mais escura (a camada de baixo); nada colide."""
    s = Inst("Model", "DirtPile")
    first = D(s, "Dirt", cx, FLOOR + 1, cz, 14, 2, 10, color, "Ground", shadow=True)
    D(s, "Dirt", cx, FLOOR + 3, cz, 9, 2, 6, color, "Ground", shadow=True)
    D(s, "Dirt", cx, FLOOR + 5, cz, 4, 2, 3, color, "Ground", shadow=True)
    c = (first.props["Color"].r, first.props["Color"].g, first.props["Color"].b)
    return props.structure_anchor(s, m, "MonteTerra", cx, FLOOR, cz, ry=0 if side > 0 else 180,
                                  colors={"Terra": c, "Camada": obras.layer_color(c)}, spec=obras)


def crane(m, cx, cz, h=52, color=(240, 190, 40)):
    """Guindaste de torre (alto: aparece de longe, por cima da barreira), a lança para +X. Âncora do modelo Guindaste no pé da
    base, esticada só no Y para a torre de altura h (obras.crane_scale); nada colide (como os blocos)."""
    s = Inst("Model", "Crane")
    D(s, "CraneBase", cx, FLOOR + 1, cz, 8, 2, 8, (90, 90, 100), "Concrete", shadow=True)
    D(s, "CraneTower", cx, FLOOR + 2 + h / 2, cz, 2.4, h, 2.4, color, "Metal", shadow=True)
    for k in range(int(h // 6)):
        D(s, "CraneBrace", cx, FLOOR + 5 + k * 6, cz, 2.9, 0.4, 2.9, (200, 150, 30), "Metal", shadow=False)
    top = FLOOR + 2 + h
    D(s, "CraneJib", cx + 12, top + 0.9, cz, 36, 1.8, 1.8, color, "Metal", shadow=True)
    D(s, "CraneCounterJib", cx - 9, top + 0.9, cz, 14, 1.4, 1.4, color, "Metal", shadow=True)
    D(s, "CraneWeight", cx - 13, top - 1.2, cz, 4, 3, 3, (90, 90, 100), "Concrete", shadow=True)
    D(s, "CraneCab", cx + 1.8, top - 1.4, cz, 3, 3, 3, (60, 70, 90), shadow=True)
    D(s, "CranePeak", cx, top + 4.5, cz, 1.2, 5.4, 1.2, color, "Metal", shadow=True)
    D(s, "CraneCable", cx + 26, top - 7.1, cz, 0.2, 14, 0.2, (40, 40, 44), "Metal")
    D(s, "CraneHook", cx + 26, top - 14.4, cz, 1.4, 0.6, 1.4, (40, 40, 44), "Metal")
    D(s, "CraneLoad", cx + 26, top - 15.9, cz, 8, 2.4, 2.4, (200, 90, 50), "Metal", shadow=True)
    return props.structure_anchor(s, m, "Guindaste", cx, FLOOR, cz, scale=obras.crane_scale(h), spec=obras)


TAPUME_BOARD = (214, 186, 140)  # a chapa de compensado do tapume (o verso da arte)


def soon_sign(m, cx, cz, side, zone):
    """Tapume das obras (no lugar da placa "Em breve"), de frente para a pista: os 2 postes nos pés de concreto e a placa de
    cima com EM BREVE (a tela troca o texto pela chave SOON), âncora do modelo Tapume (a moldura); e, fora da âncora, a chapa
    TapumeArte com a arte da zona que vem (obras.ART: o ImageLabel com o ID do Shared/AssetIds), visível: a arte nunca fica numa
    peça que o Swaps deixa transparente. Sorteia o mesmo que a placa de antes (as cores dos 2 postes); nada colide."""
    T = obras.TAPUME
    ry = 0 if side > 0 else 180
    L = frame(cx, cz, ry)
    h = Inst("Model", "Hoarding")
    pw, ph = T["post"]
    fw, fh, fd = T["foot"]
    for k in (-1, 1):  # o poste em pé em cima do pé de concreto
        x, z = L(k * T["post_x"], 0)
        D(h, "SignPost", x, FLOOR + (fh + ph) / 2, z, pw, ph - fh, pw, (90, 90, 100), "Metal", ry, shadow=True)
    for k in (-1, 1):
        x, z = L(k * T["post_x"], 0)
        D(h, "TapumeFoot", x, FLOOR + fh / 2, z, fw, fh, fd, (175, 175, 180), "Concrete", ry, exact=True, shadow=False)
    hw, hh, hd, hy = T["header"]
    sign(h, "SoonSign", cx, FLOOR + hy, cz, hw, hh, hd, (255, 200, 61), "EM BREVE", (40, 40, 48), ry, key="SOON", shadow=False)
    aw, ah, ad, ay = T["art"]
    art_board(m, cx, FLOOR + ay, cz, aw, ah, ad, ry, zone)
    return props.structure_anchor(h, m, "Tapume", cx, FLOOR, cz, ry=ry, spec=obras)


def art_board(m, x, y, z, w, h, d, ry, zone):
    """A chapa TapumeArte de w x h x d, visível e sem colisão, com a arte da zona fechada `zone` (obras.ART: o ImageLabel com o
    ID do Shared/AssetIds) no SurfaceGui da face da frente (-Z local, para onde ry manda): no tapume das zonas fechadas e na
    face da barreira do lado da zona aberta (build_edges). Por cima da faixa do desenho, o nome da zona no idioma da pessoa
    (obras.TITLE: TextKey)."""
    art = D(m, "TapumeArte", x, y, z, w, h, d, TAPUME_BOARD, "WoodPlanks", ry, exact=True, shadow=True)
    key = obras.ART[zone]
    image = dict(Image=Content(ASSET_IDS[key])) if key in ASSET_IDS else {}
    label = Inst("ImageLabel", "Art", Size=UDim2(1, 0, 1, 0), BackgroundColor3=Color.rgb(*TAPUME_BOARD), BorderSizePixel=Int(0), **image)
    name, text, band, _, _ = obras.TITLE[zone]
    tx, ty, tw, th = obras.title_box(zone)
    title = Inst("TextLabel", "Title", Position=UDim2(tx, 0, ty, 0), Size=UDim2(tw, 0, th, 0), BackgroundColor3=Color.rgb(*band),
                 BorderSizePixel=Int(0), Text=text, TextScaled=True, Font=Token(decor.FONT_BLACK), TextColor3=Color.rgb(255, 255, 255),
                 ZIndex=Int(2), attributes={"TextKey": name}, children=[
                     Inst("UICorner", "Corner"),
                     Inst("UIStroke", "Stroke", Color=Color.rgb(*obras.TITLE_BAND["ink"]), Thickness=obras.TITLE_BAND["line"] / 1000 * w * obras.ART_PPS)])
    art.add(Inst("SurfaceGui", "Gui", Face=Token(decor.FACE_FRONT), SizingMode=Token(decor.SIZING_PPS), PixelsPerStud=obras.ART_PPS,
                 LightInfluence=0.0, AutoLocalize=False, children=[label, title]))
    return art


def worker(m, x, y0, z, ry, look):
    """Operário parado em pé em y0, de frente (-Z) para onde ry manda: as pernas, o corpo com os braços (o colete), a cabeça
    e o capacete em blocos, nas cores exatas de look (obras.WORKER_LOOKS: capacete, colete, pele), sem sorteio. Âncora do
    modelo Operario com Color_Capacete, Color_Colete e Color_Pele; só a Hitbox (o corpo em pé, obras.worker_hitbox) colide."""
    W = obras.WORKER
    helmet, vest, skin = look
    (lw, lh, ld), (bw, bh, bd), hd, (cd, ch) = W["legs"], W["body"], W["head"], W["helmet"]
    o = Inst("Model", "Worker")
    D(o, "WorkerLegs", x, y0 + lh / 2, z, lw, lh, ld, (60, 90, 150), ry=ry, exact=True)
    D(o, "WorkerBody", x, y0 + lh + bh / 2, z, bw, bh, bd, vest, ry=ry, exact=True)
    B(o, "WorkerHead", x, y0 + lh + bh + hd / 2, z, hd, skin, exact=True)
    C(o, "WorkerHelmet", x, y0 + lh + bh + hd - obras.WORKER_HELMET_SINK + ch / 2, z, ch, cd, helmet, exact=True)
    return props.structure_anchor(o, m, "Operario", x, y0, z, ry=ry, colors={"Capacete": helmet, "Colete": vest, "Pele": skin},
                                  spec=obras)


def _look(zone, i):
    return obras.WORKER_LOOKS[(zone + i) % len(obras.WORKER_LOOKS)]


def construction(m, pl, zone, x0, pal):
    """Canteiro de obras das zonas 7 e 8 (atrás da barreira de 14 studs): andaimes (com um operário na tábua de cima), terra,
    prédios em obra, guindastes altos e os tapumes com a arte da zona. Os cones e cavaletes ficam na frente da barreira
    (build_edges). Devolve (os tapumes (x, z, giro), quantos operários já pôs), para o construction_crew no fim da zona."""
    hoardings, crew = [], 0
    for side in (-1, 1):
        ry = 0 if side > 0 else 180
        s = pl.spot(x0, 14, 10, 40, 100, side, 3.0)
        if s:
            h = RNG.choice((12, 18))
            scaffold(m, s[0], s[1], 12, 8, h, side)
            wx, wz = frame(s[0], s[1], ry)(*obras.SCAFFOLD["worker"])
            worker(m, wx, FLOOR + obras.scaffold_top(h), wz, ry, _look(zone, crew))
            crew += 1
        s = pl.spot(x0, 22, 22, 45, 110, side, 3.0)
        if s:
            skeleton(m, s[0], s[1], 20, RNG.choice((24, 32, 40)), pal[-1] if zone != 7 else (140, 150, 165), side)
        s = pl.spot(x0, 14, 10, 40, 110, side, 3.0)
        if s:
            dirt(m, s[0], s[1], side, color=pal[1] if zone == 8 else obras.EARTH)
        s = pl.spot(x0, 10, 10, 60, 115, side, 3.0)
        if s:
            crane(m, *s, h=RNG.choice((44, 52, 60)))
    for side in (-1, 1):
        s = pl.spot(x0, 28, 2, 30, 50, side, 2.0)
        if s:
            soon_sign(m, s[0], s[1], side, zone)
            hoardings.append((s[0], s[1], 0 if side > 0 else 180))
    return hoardings, crew


def construction_crew(m, pl, zone, site):
    """O operário do lado de cada tapume, no fim da zona (depois de tudo o que ela sorteia: nada muda de lugar), sem sorteio: a
    obras.WORKER_BESIDE do meio do tapume, no X dele (de um lado ou, ocupado, do outro), onde o Placer estiver livre."""
    hoardings, crew = site
    _, _, _, sx, _, sz, _ = obras.worker_hitbox()
    for x, z, ry in hoardings:
        L = frame(x, z, ry)
        for k in (1, -1):
            wx, wz = L(k * obras.WORKER_BESIDE, 0)
            if pl.free(wx, wz, sx, sz, 0.2):
                pl.reserve(wx, wz, sx, sz)
                worker(m, wx, FLOOR, wz, ry, _look(zone, crew))
                crew += 1
                break


# ------------------------------------------------------------------ biomas

def pick(pl, xs, zs, w, d, margin=1.5):
    """O primeiro lugar livre (w x d) entre os candidatos (x em xs, z em zs), já reservado; ou None."""
    for x in xs:
        for z in zs:
            if pl.free(x, z, w, d, margin):
                pl.reserve(x, z, w, d)
                return x, z
    return None


def trampoline_spot(pl, x0, zlo, zhi, around, w=14.0):
    """Lugar do trampolim (props.trampoline): o mais perto de `around` (x, z) com w x w livres no Placer, |z| entre zlo e zhi
    (os dois lados da zona), a pelo menos trampolines.MIN_CLEAR studs de qualquer base e loja (quem pula 30 studs não cai
    em muro nem telhado). Sem sorteio: a grade é varrida do mais perto para o mais longe, então o resto do mapa não muda."""
    plots = trampolines.plot_rects(MAP)
    shop_rects = [shops.footprint(sid) for sid in SHOPS]
    best = None
    for k in range(int((ZL - w - 6) // 2) + 1):
        cx = x0 + w / 2 + 3 + 2 * k
        for side in (-1, 1):
            for j in range(int((zhi - zlo - w) // 2) + 1):
                cz = side * (zlo + w / 2 + 2 * j)
                d = math.hypot(cx - around[0], cz - around[1])
                if (best is None or d < best[0]) and pl.free(cx, cz, w, w, 1.5) and \
                        trampolines.wall_gap(cx, cz, plots, shop_rects) - trampolines.DIAMETER / 2 >= trampolines.MIN_CLEAR:
                    best = (d, cx, cz)
    if best is None:
        return None
    pl.reserve(best[1], best[2], w, w)
    return best[1], best[2]


def volley_spot(pl, x0, side, zlo, zhi, w=14.0, d=10.0):
    """Lugar da rede de vôlei (w x d livres no Placer, |z| entre zlo e zhi do lado `side`) quando o sorteio não achou: o mais
    perto do meio da areia da zona. Sem sorteio (a grade é varrida), então o resto do mapa não muda."""
    mid = (x0 + ZL / 2, side * (zlo + zhi) / 2)
    cands = [(x0 + w / 2 + 3 + 2 * i, side * (zlo + d / 2 + 2 * j))
             for i in range(int((ZL - w - 6) // 2) + 1) for j in range(int((zhi - zlo - d) // 2) + 1)]
    for cx, cz in sorted(cands, key=lambda c: math.hypot(c[0] - mid[0], c[1] - mid[1])):
        if pl.free(cx, cz, w, d, 1.5):
            pl.reserve(cx, cz, w, d)
            return cx, cz
    return None


BAIRRO_BACK = 140  # |z| de onde ficam os marcos do Bairro (Task 32): atrás das fileiras de casinhas
CAR_TRUNK = 1.0  # a menor distância de um carro parado no gramado ao meio do tronco de uma árvore da calçada (Task 32)


def biome_bairro(m, pl, x0):
    pal = ZONE_COLORS[1]
    # Task 32: o morro da tirolesa (Task 28, Config.Terrain.Mound) fica livre do que a zona sorteia (a tirolesa reserva de novo)
    r = zipline.MOUND["tiers"][0][0]
    pl.reserve(zipline.MOUND["x"], zipline.MOUND["z"], 2 * r + 4, 2 * r + 4)
    # marco: torre do relógio numa pracinha perto da entrada (aparece da praça), com bancos e canteiros
    s = pick(pl, [x0 + 30 + 4 * k for k in range(8)], [-44, -48, -52], 22, 18, 2.0)
    if s:
        x, z = s
        props.clock_tower(m, x, z, 0)
        for k in (-1, 1):
            decor.bench(m, x + k * 8.2, z + 4.5, 90 * k)
            decor.flowerbed(m, x + k * 8.2, z - 4.5, 3.2, 6.5, colors=[(255, 90, 80), (255, 200, 61), (255, 255, 255)])
    # Task 32 (spec A.10): as casinhas em fileiras de frente para a pista, cada uma com a ruazinha de pedra até a porta;
    # algumas com o carro parado do lado
    bairro_houses(m, pl, x0, pal)
    # marcos: campinho de futebol, árvore grande com casa na árvore e parquinho, atrás das casinhas
    s = pl.spot(x0, 44, 28, BAIRRO_BACK, 240, -1, 2.0)
    if s:
        x, z = s
        D(m, "Pitch", x, OVERLAY + 0.04, z, 40, 0.08, 24, (90, 175, 80), "Grass", shadow=False)
        for dz in (-11.6, 11.6):
            D(m, "PitchLine", x, OVERLAY + 0.1, z + dz, 40, 0.04, 0.4, (250, 250, 250), exact=True, shadow=False)
        for dx in (-19.6, 0, 19.6):
            D(m, "PitchLine", x + dx, OVERLAY + 0.1, z, 0.4, 0.04, 22.8, (250, 250, 250), exact=True, shadow=False)
        for k in (-1, 1):  # parte E, Task 3: cada trave é a âncora do modelo Trave; só as Hitboxes dos postes colidem
            goal = Inst("Model", "Goal")
            for dz in (-3, 3):
                D(goal, "GoalPost", x + k * 20.6, FLOOR + 1.6, z + dz, 0.4, 3.2, 0.4, (250, 250, 250), exact=True)
            D(goal, "GoalBar", x + k * 20.6, FLOOR + 3.4, z, 0.4, 0.4, 6.4, (250, 250, 250), exact=True)
            enfeites.goal(goal, x + k * 20.6, FLOOR, z, k, [(x + k * 20.6, FLOOR + 1.6, z + dz) for dz in (-3, 3)])
            m.add(goal)
    s = pl.spot(x0, 22, 22, BAIRRO_BACK, 240, 1, 2.0)
    if s:
        x, z = s
        if decor.tree(m, x, z, FLOOR, 2.1, "round", leaf=(70, 150, 60)):  # o balanço só fica onde a árvore ficou
            swing = Inst("Model", "Swing")  # parte E, Task 3: o galho, a corda e o pneu são a âncora do modelo Balanco
            D(swing, "Branch", x + 3.6, FLOOR + 8.2, z, 5.6, 0.8, 0.8, (110, 76, 48), "Wood", shadow=True)
            D(swing, "SwingRope", x + 5.6, FLOOR + 5.6, z, 0.15, 4.4, 0.15, (90, 80, 60))
            C(swing, "TireSwing", x + 5.6, FLOOR + 2.4, z, 0.8, 2.4, (40, 40, 44), "Slate", axis="z")
            enfeites.tire_swing(swing, x + 5.6, FLOOR, z)
            m.add(swing)
        decor.bench(m, x - 6, z + 5, 120)
    s = pl.spot(x0, 22, 12, BAIRRO_BACK, 240, 1, 2.0)
    if s:
        x, z = s
        props.playground(m, x, z)
        # marco: trampolim (3D, a lona afunda e a pessoa cambalhota) ao lado do parquinho
        s = trampoline_spot(pl, x0, BAIRRO_BACK - 10, 245, (x, z))
        if s:
            props.trampoline(m, *s)
    for side in (-1, 1):
        for _ in range(14):
            s = pl.spot(x0, 8, 8, 28, 245, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(0.8, 1.6), RNG.choice(("round", "round", "block")))
        for _ in range(8):
            s = pl.spot(x0, 3, 3, 26, 200, side, 0.5)
            if s:
                decor.bush(m, *s, FLOOR, RNG.uniform(2.2, 3.2))
        for _ in range(9):
            s = pl.spot(x0, 3, 3, 26, 160, side, 0.5)
            if s:
                decor.flowers(m, *s, FLOOR, 3)
        for _ in range(2):
            s = pl.spot(x0, 9, 4, 26, 90, side, 1.0)
            if s:
                decor.flowerbed(m, s[0], s[1], 8, 3.0)
    lawn_zone(m, pl, "zona1")  # o gramado com mais vida (parte E, Task 2), com a semente própria dele


def lawn_zone(m, pl, site):
    """O gramado com mais vida (parte E, Task 2; lawn.py) de uma zona (site "zona1" ou "zona5"), depois de tudo que o bioma pôs: as
    peças ficam fora das reservas do Placer (e entram nelas), o fundo (|z| acima de 110) é mais vazio que o perto da avenida, e a zona 1 (pouco orçamento de triângulos) leva poucas árvores."""
    lawn.scatter(m, site, lawn.SITE_BOUNDS[site], lambda x, z, r: pl.free(x, z, 2 * r, 2 * r, 1.0),
                 lambda x, z, r: pl.reserve(x, z, 2 * r, 2 * r), weight=lambda x, z: 1.0 if abs(z) < 110 else 0.2,
                 trees=0.3 if site == "zona1" else 1.0)


def boat_spot(spots, x0, side, zlo, zhi, gap=16.0, tries=60):
    """Um lugar (x, z) no mar da Praia (zona que começa em x0, lado `side`, |z| entre zlo e zhi) a pelo menos `gap` dos barcos
    de `spots` (e guarda nele)."""
    for _ in range(tries):
        x, z = RNG.uniform(x0 + 22, x0 + ZL - 22), side * RNG.uniform(zlo, zhi)
        if all(math.hypot(x - a, z - b) >= gap for a, b in spots):
            spots.append((x, z))
            return x, z
    return None


def biome_praia(m, pl, x0):
    pal = ZONE_COLORS[2]
    shore = TERRAIN["Shore"]  # o mar (terreno com água de verdade) começa aqui
    water = TERRAIN["WaterTop"]
    huts = [pal[1], (255, 170, 200), (255, 222, 120), pal[2]]
    # marco: roda-gigante na areia do lado sem loja, girada 60 graus: de longe (da praça e da avenida) aparece quase de
    # frente, e de perto, da pista, de lado
    s = pick(pl, [x0 + 60 + 8 * k for k in range(10)], [56, 58], 32, 42, 2.0)
    if s:
        props.ferris_wheel(m, s[0], s[1], 60)
    # marco: trampolim na areia seca, perto da roda-gigante (entre a calçada e o mar)
    s = trampoline_spot(pl, x0, 30, shore - ground.BEACH_DRY - 3, (x0 + 100, 50))
    if s:
        props.trampoline(m, *s)
    for side in (-1, 1):
        # passarela de madeira da calçada até a areia seca e o píer (âncora Pier, 4 x 24) dali até o mar, com 2 barcos
        # amarrados, um de cada lado (antes de reservar o mar)
        land = shore - ground.BEACH_DRY  # |z| da ponta do píer na areia: a areia seca acaba aqui (começa a rampa do mar)
        z0, z1 = side * 24.2, side * (land - 0.05)
        px = None
        for _ in range(60):
            cand = RNG.uniform(x0 + 30, x0 + ZL - 30)
            if pl.free(cand, side * (24.2 + shore) / 2, 7, shore - 24.2, 0.5):
                px = cand
                break
        pl.reserve(x0 + ZL / 2, side * (shore + EDGE) / 2, ZL, EDGE - shore)
        spots = []  # barcos deste lado (x, z): um não encosta no outro
        if px is not None:
            pl.reserve(px, side * (24.2 + shore) / 2, 7, shore - 24.2)
            props.boardwalk(m, px, z0, z1)
            pc, ry = side * (land + boats.PIER["length"] / 2), 0 if side > 0 else 180
            props.pier(m, px, pc, ry)
            Lp = frame(px, pc, ry)
            for k, kind in ((-1, "Lancha"), (1, RNG.choice(("BarcoPesca", "Veleiro")))):
                u, w = boats.moor_offset(kind)
                spots.append(Lp(k * u, w))
                props.boat(m, *spots[-1], ry, water, kind=kind)
            spots.append(Lp(0, boats.PIER["length"] / 2))
        # no mar, longe da areia: os 4 barquinhos de hoje (a vela e a motor) e mais 3 de cada lado: caiaque e boia de pato
        # (mais perto, para ver da areia) e outro a motor
        for kind, near in (("Veleiro", False), (None, False), ("Caiaque", True), ("BoiaPato", True), (None, False)):
            s = boat_spot(spots, x0, side, shore + 22, shore + 80) if near else boat_spot(spots, x0, side, shore + 24, EDGE - 26)
            if s:
                props.boat(m, s[0], s[1], RNG.uniform(0, 360), water, kind=kind)
        # regra: o que importa ganha areia primeiro. As torres (marcos) e os quiosques, os maiores, vêm antes dos coqueiros e
        # dos guarda-sóis, que cabem em qualquer canto (o contrário deixava a areia lotada sem eles).
        # marco: torre de salva-vidas (uma de cada lado), virada para o mar
        s = pl.spot(x0, 8, 8, 46, shore - 6, side, 2.0)
        if s:
            props.lifeguard_tower(m, *s, side)
        # quiosques de praia: paredes coloridas, telhado de palha, toldo e pranchas fincadas na areia
        for _ in range(2):
            s = pl.spot(x0, 14, 13, 34, shore - 6, side, 1.5)
            if s:
                wall = RNG.choice(huts)
                props.beach_hut(m, *s, side, wall, pal[1])
        for _ in range(7):
            s = pl.spot(x0, 9, 9, 28, shore - 6, side, 1.0)
            if s:
                decor.palm(m, *s, FLOOR, RNG.uniform(0.95, 1.3))
        for _ in range(5):
            s = pl.spot(x0, 8, 8, 28, shore - 4, side, 0.8)
            if s:
                x, z = s
                c1 = RNG.choice([(255, 111, 181), (255, 200, 61), pal[1], (255, 90, 80)])
                props.umbrella(m, x, z, c1)
                towel = RNG.choice([(255, 111, 181), (255, 255, 255), (255, 200, 61), (60, 190, 230)])
                if RNG.random() < 0.6:
                    props.beach_chair(m, x + 2.6, z, 0 if side > 0 else 180, towel)
                else:
                    mat = Inst("Model", "BeachTowel")  # parte E, Task 3: a toalha é a âncora do modelo ToalhaPraia (nada colide)
                    D(mat, "Towel", x + 3, OVERLAY + 0.06, z, 2.2, 0.12, 4.4, towel, "Fabric")
                    enfeites.towel(mat, x + 3, OVERLAY, z, towel)
                    m.add(mat)
        for _ in range(3):
            s = pl.spot(x0, 5, 5, 28, shore - 4, side, 0.5)
            if s:
                props.sandcastle(m, *s)
        # marco: vôlei de praia (o lugar sorteado aqui; sem lugar, depois das plantas pela grade, sem sorteio)
        net = pl.spot(x0, 14, 10, 30, shore - 6, side, 1.5)
        for _ in range(4):
            s = pl.spot(x0, 2, 2, 28, shore - 4, side, 0.5)
            if s:
                props.beach_plant(m, *s)
        net = net or volley_spot(pl, x0, side, 30, shore - 6)
        if net:
            props.volley_net(m, *net)


def gull_spots(m, x0, shore):
    """As gaivotas da Praia (Task 24): uma peça fantasma Gaivotas em cada ponto de beach.GULLS, em cima do mar (a `sea` da
    linha da água, longe da roda-gigante), com o atributo Gulls = quantas voam em círculo dali (a tela, WorldLife, faz as
    gaivotas). Não sorteia nada."""
    for u, side, height, count in beach.GULLS["spots"]:
        ghost(m, "Gaivotas", x0 + u, height, side * (shore + beach.GULLS["sea"]), 1, 1, 1, CastShadow=False,
              attributes={"Gulls": int(count)})


def sea_keepouts(x0):
    """O que os saltos do mar evitam (Task 31), como segmentos no chão com a grossura de cada um (ax, az, bx, bz, raio): o
    cabo da tirolesa (da roldana no alto até o fim na trave, visto de cima), cada píer (o tabuado) e cada barco (a caixa do
    casco em volta da âncora) que a zona que começa em x0 já pôs."""
    c = zipline.cable()
    out = [(c["start"][0], c["start"][2], c["end"][0], c["end"][2], 0.0)]
    for name, (x, _, z), ry, _ in ANCHORS:
        if not x0 <= x <= x0 + ZL:
            continue
        if name == "Pier":
            half = boats.PIER["length"] / 2
            dx, dz = -math.sin(math.radians(ry)) * half, -math.cos(math.radians(ry)) * half  # ao longo do Z da âncora
            out.append((x - dx, z - dz, x + dx, z + dz, boats.PIER["width"] / 2))
        elif name in boats.BOATS:
            W, z0, z1, _, _ = boats.BOATS[name]["hull"]
            out.append((x, z, x, z, math.hypot(W / 2, max(abs(z0), abs(z1)))))
    return out


def sea_life(m, x0, shore):
    """O mar mais vivo da Praia (Task 31, spec A.9 item 7; medidas em beach.FOAM e beach.LEAPS), de cada lado da avenida: a faixa
    de espuma (Espuma) na linha da água, a própria peça branca e meio transparente (beach.FOAM alpha), sem colisão, toque,
    consulta nem sombra, com a renda da Texture de espuma por cima (a imagem beach.FOAM["image"] do Shared/AssetIds; sem a
    imagem, sem faixa) e o atributo Foam (o vai e volta); e as peças fantasma dos saltos (SaltosPeixe com Fish,
    SaltosGolfinho com Dolphin) com um Attachment Salto em cada ponto, longe do cabo da tirolesa, do píer e dos barcos que a
    zona já pôs (sea_keepouts). A tela (WorldLife) mexe a espuma e faz os peixes e o golfinho saltarem. A água do terreno
    não muda. Não sorteia nada."""
    water = TERRAIN["WaterTop"]
    F = beach.FOAM
    url = ASSET_IDS.get(F["image"])
    keep = sea_keepouts(x0)
    for side in (1, -1):
        if url:
            cx, cy, cz, sx, sy, sz, ry = beach.foam_strip(x0, ZL, shore, water, side)
            # a peça é a faixa de espuma (branca, meio transparente); a Texture põe a renda, que o motor pode ou não apagar junto
            foam = box("Espuma", cx, cy, cz, sx, sy, sz, (255, 255, 255), ry=ry, transparency=F["alpha"], collide=False,
                       CanTouch=False, CanQuery=False, CastShadow=False)
            foam.attributes["Foam"] = F["amp"]
            foam.add(Inst("Texture", "Bolhas", Face=Token(1), StudsPerTileU=F["tile"], StudsPerTileV=F["width"], Texture=Content(url)))
            m.add(foam)
        for kind, L in beach.LEAPS.items():
            gx, gz = x0 + ZL / 2, side * (shore + (L["near"] + L["far"]) / 2)
            spots = ghost(m, L["ghost"], gx, water, gz, 1, 1, 1, CastShadow=False, attributes={L["attr"]: True})
            for x, z in beach.leap_spots(kind, x0, ZL, shore, side, keep, EDGE):
                spots.add(Inst("Attachment", "Salto", CFrame=CF(round(x - gx, 3), 0.0, round(z - gz, 3))))


def biome_deserto(m, pl, x0):
    pal = ZONE_COLORS[3]
    # o posto de verdade: cobertura com as bombas ao lado da loja do Posto, um carro abastecendo e a placa alta de beira
    # de estrada (marco do Deserto) com a seta para o posto
    ss = shops.SIDE["Posto"]
    fx, _, fw, _ = shops.footprint("Posto")  # com o totem de preços do lado -X
    s = pick(pl, [fx - fw / 2 - 16 - 2 * k for k in range(6)], [ss * 39, ss * 42], 28, 18, 1.0)
    if s:
        x, z = s
        props.gas_canopy(m, x, z, 0 if ss > 0 else 180)
        props.car(m, x - 0.8, z, 0, color=(46, 120, 220))
        p_ = pick(pl, [x - 22 - 2 * k for k in range(8)], [ss * 31, ss * 34], 15, 4, 1.0)
        if p_:
            props.gas_pylon(m, p_[0], p_[1], 0 if ss > 0 else 180, arrow_dir=1 if ss > 0 else -1)
    # cata-vento de fazenda e uma carcaça de carro enferrujada do outro lado
    s = pl.spot(x0, 10, 10, 50, 110, -ss, 2.0)
    if s:
        props.windmill(m, s[0], s[1], 0 if -ss > 0 else 180)
    s = pl.spot(x0, 12, 8, 36, 90, -ss, 2.0)
    if s:
        props.car(m, s[0], s[1], RNG.uniform(60, 120), rusty=True)
    for side in (-1, 1):
        # marcos: mesa de pedra grande, arco de rocha (o muro, MuroDeserto) e caixa-d'água
        s = pl.spot(x0, 46, 34, 110, 200, side, 4.0)
        if s:
            x, z = s
            mesa = Inst("Model", "Mesa")  # R-A13: âncora do modelo Mesa (o da Task 10), Hitboxes em cruz dentro do paredão
            colors = ((190, 100, 70), (210, 120, 75), (225, 140, 85))
            for i, (k, c) in enumerate(zip((1.0, 0.86, 0.74), colors)):
                D(mesa, "Mesa", x, FLOOR + 6 + i * 11, z, 42 * k, 12.2, 30 * k, c, "Sandstone", ry=i * 3, shadow=True)
            anchor(mesa, "Mesa", x, FLOOR, z, scale=42 / 100, colors=dict(zip(skyline.MESA_LABELS, colors)))
            hitboxes(mesa, buildings.MESA_SOLIDS, x, FLOOR, z, 0.0, 42 / 100)
            m.add(mesa)
        s = pl.spot(x0, 20, 16, 60, 120, side, 3.0)  # morrote de arenito no meio do caminho até as mesas (profundidade)
        if s:
            x, z = s
            ry = RNG.uniform(0, 40)
            butte = Inst("Model", "Mesa")  # R-A13: o modelo Mesa pequeno (17 de largura), como a mesa grande
            colors = ((200, 110, 75), (215, 125, 80), (230, 145, 90))
            for i, (k, c) in enumerate(zip((1.0, 0.78, 0.55), colors)):
                D(butte, "Butte", x, FLOOR + 3.5 + i * 6.8, z, 17 * k, 7.2, 13 * k, c, "Sandstone", ry=ry + i * 5, shadow=True)
            anchor(butte, "Mesa", x, FLOOR, z, ry=ry, scale=17 / 100, colors=dict(zip(skyline.MESA_LABELS, colors)))
            hitboxes(butte, buildings.MESA_SOLIDS, x, FLOOR, z, ry, 17 / 100)
            m.add(butte)
        s = pl.spot(x0, 26, 10, 40, 110, side, 3.0)
        if s:
            props.desert_wall(m, *s)  # o arco de pedra (o "muro quadradão" que o dono viu)
        s = pl.spot(x0, 10, 10, 36, 100, side, 2.0)
        if s:
            props.water_tank(m, *s)
        for k in range(2):  # a vila: duas casinhas de adobe de cada lado
            w, d = RNG.uniform(11, 14), RNG.uniform(11, 13)
            s = pl.spot(x0, w + 2, d + 4, 30, 100, side, 2.0)
            if s:
                props.adobe_house(m, s[0], s[1], w, d, side, pal[1], k)
        for _ in range(15):
            s = pl.spot(x0, 6, 6, 27, 240, side, 1.0)
            if s:
                decor.cactus(m, *s, FLOOR, RNG.uniform(0.9, 1.6), pal[2])
        for _ in range(12):
            s = pl.spot(x0, 5, 5, 27, 240, side, 0.5)
            if s:
                decor.rock(m, s[0], s[1], RNG.uniform(1.6, 4.0), FLOOR, (175, 105, 75), "Sandstone")
        for _ in range(5):
            s = pl.spot(x0, 3, 3, 27, 120, side, 0.5)
            if s:
                props.tumbleweed(m, s[0], s[1])
    acabamento.scatter(m, pl, x0)  # ossadas, placas velhas e postes tortos (parte E, Task 4), depois de tudo que a zona sorteia


def biome_neon(m, pl, x0):
    pal = ZONE_COLORS[4]
    neon = pal[1:]
    # marco: torre de TV com anéis de neon, no fundo do lado sem loja (aparece de longe)
    s = pl.spot(x0, 18, 18, 120, 180, 1, 4.0, xpad=60)
    if s:
        props.neon_spire(m, *s)
    # estacionamento perto da pista, do lado sem loja: 5 vagas pintadas e carros parados de frente para a pista
    s = pl.spot(x0, 36, 16, 27, 50, 1, 2.0, xpad=24)
    if s:
        x, z = s
        props.parking_lines(m, x - 16.25, x + 16.25, z - 7, z + 7, 5)
        for k in range(5):
            if k != 2:
                props.car(m, x - 13 + k * 6.5, z + 0.5, 180)
    blades = list(BLADES)
    RNG.shuffle(blades)
    towers = []
    for side in (-1, 1):
        for row, n, (wa, wb), (da, db), (ha, hb), (zlo, zhi), margin in (
                ("front", 5, (18, 26), (16, 22), (26, 56), (30, 120), 2.0), ("back", 3, (22, 30), (20, 26), (40, 70), (125, 240), 3.0)):
            for _ in range(n):
                w, d, h = RNG.uniform(wa, wb), RNG.uniform(da, db), RNG.uniform(ha, hb)
                name = buildings.tower_model("neon", w, h)  # o prédio pelo formato, na escala da altura
                k, (w, h, d) = buildings.fit(name, h)
                s = pl.spot(x0, w + 3, d + 3, zlo, zhi, side, margin, xpad=18)
                if s:
                    t = neon_tower(m, s[0], s[1], side, name, k, neon, blade=(blades.pop() if blades else None) if row == "front" else None)
                    towers.append(dict(t, row=row))
        # outdoor (o recado engraçado da vez, neon.OUTDOOR_JOKES, e neon embaixo: a âncora Outdoor, Task 21) e letreiros verticais
        for text, key in RNG.sample(neon_spec.OUTDOOR_JOKES, 2):
            s = pl.spot(x0, 16, 3, 30, 70, side, 2.0)
            if s:
                props.billboard(m, s[0], s[1], side, text, neon, key=key)
        for _ in range(3):
            s = pl.spot(x0, 1.4, 1.4, 27, 80, side, 1.5)
            if s:
                c = RNG.choice(neon)
                D(m, "NeonSignPost", s[0], FLOOR + 1.5, s[1], 0.4, 3, 0.4, (60, 60, 75), "Metal")
                D(m, "NeonSign", s[0], FLOOR + 5, s[1], 1.2, 4, 0.3, c, "Neon", exact=True, ry=RNG.choice((0, 90)))
        for _ in range(4):
            s = pl.spot(x0, 2, 2, 26, 110, side, 0.5)
            if s:
                D(m, "Crate", s[0], FLOOR + 0.6, s[1], 1.2, 1.2, 1.2, (50, 50, 66), "Metal", ry=RNG.uniform(0, 90))
    neon_extras(m, pl, x0, towers)


def roof_spot(t, which):
    """(x, y0, z, giro) no telhado do prédio de neon t (o dicionário do neon_tower): o ponto neon_spec.ROOF_SPOT[which] do
    frame do modelo na escala dele, em cima do telhado do modelo."""
    u, w = neon_spec.ROOF_SPOT[which]
    x, z = frame(t["cx"], t["cz"], t["ry"])(u * t["s"], w * t["s"])
    return x, FLOOR + t["h"] + neon_spec.ROOF_SPOT["top"] * t["s"], z, t["ry"]


def screen_size(t):
    """(largura, altura, y do meio) do telão no prédio de neon t: SCREEN["width"] da largura do prédio (até max), 16:9, o meio
    em SCREEN["mid"] da altura do prédio e pelo menos SCREEN["low"] (acima dos outdoors), embaixo da coroa."""
    S = neon_spec.SCREEN
    sw = min(S["max"], S["width"] * t["w"])
    sh = sw * S["ratio"]
    return sw, sh, FLOOR + min(max(t["h"] * S["mid"], S["low"]), t["h"] - 3 - sh / 2 - S["border"] - 1.5)


def screen_hidden(t, towers):
    """Se outro prédio, mais perto da pista do mesmo lado, fica na frente do telão do prédio t (cobre a largura dele acima do
    pé da tela): da rua não se veria a tela."""
    sw, sh, y = screen_size(t)
    x0, x1 = t["cx"] - sw / 2, t["cx"] + sw / 2
    return any(o is not t and o["side"] == t["side"] and abs(o["cz"]) < abs(t["cz"]) and o["cx"] - o["w"] / 2 < x1
               and o["cx"] + o["w"] / 2 > x0 and FLOOR + o["h"] > y - sh / 2 for o in towers)


def neon_screen(m, t, i):
    """Telão na fachada (para a pista) do prédio de neon t: a moldura escura encostada na frente das lajes do modelo, a tela
    com o SurfaceGui e o ImageLabel (já com a primeira imagem, pelo Shared/AssetIds) e a faixa de neon embaixo, na cor da
    faixa do prédio; nada colide. Atributo Screens: 3 imagens das neon_spec.SCREENS, a partir da i-ésima (a Vida no mapa
    troca a cada Config.WorldLife.ScreenEvery s)."""
    S = neon_spec.SCREEN
    f = -t["side"]
    sw, sh, y = screen_size(t)
    b = S["border"]
    plates = t["cz"] + f * (t["d"] / 2 + buildings.PLATE_OUT * t["s"])
    fz = plates + f * (S["gap"] + S["depth"] / 2)
    tela = Inst("Model", "NeonScreen")  # parte E, Task 3: a moldura e o fio de neon são a âncora do modelo TelaoNeon; a Screen fica
    D(tela, "ScreenFrame", t["cx"], y, fz, sw + 2 * b, sh + 2 * b, S["depth"], (30, 30, 44), "Metal", t["ry"], exact=True, shadow=False)
    D(tela, "ScreenNeon", t["cx"], y - sh / 2 - b - 0.2, fz, sw + 2 * b, 0.3, 0.3, t["glow"], "Neon", t["ry"], exact=True, shadow=False)
    screen = D(tela, "Screen", t["cx"], y, plates + f * (S["gap"] + S["depth"] + S["face"] / 2), sw, sh, S["face"], (12, 12, 20),
               "SmoothPlastic", t["ry"], exact=True, shadow=False)
    keys = [neon_spec.SCREENS[(i + 2 * k) % len(neon_spec.SCREENS)] for k in range(3)]
    screen.attributes["Screens"] = ",".join(keys)
    image = dict(Image=Content(ASSET_IDS[keys[0]])) if keys[0] in ASSET_IDS else {}
    label = Inst("ImageLabel", "Image", Size=UDim2(1, 0, 1, 0), BackgroundColor3=Color.rgb(12, 12, 20), BorderSizePixel=Int(0), **image)
    screen.add(Inst("SurfaceGui", "Gui", Face=Token(decor.FACE_FRONT), SizingMode=Token(decor.SIZING_PPS), PixelsPerStud=24.0,
                    LightInfluence=0.0, AutoLocalize=False, children=[label]))
    enfeites.neon_screen(tela, t, sw, sh, y, plates + f * S["gap"], b)
    m.add(tela)
    return screen


def neon_stalls(m, pl, x0):
    """As barraquinhas de lanche (Task 21): neon_spec.STALL_COUNT, metade de cada lado, logo depois da calçada (o balcão a 1
    stud dela), viradas para a pista, fora da frente das faixas de pedestre, longe das lojas e dos pilares dos arcos e do que
    já está no Placer."""
    colors = ZONE_COLORS[4][1:] + [(255, 200, 61)]
    crossings = [shops.center_x(sid) for sid in SHOPS]
    feet = [shops.footprint(sid) for sid in SHOPS]
    for i in range(neon_spec.STALL_COUNT):
        side = 1 if i % 2 == 0 else -1
        for _ in range(80):
            x = RNG.uniform(x0 + 12, x0 + ZL - 12)
            z = side * RNG.uniform(neon_spec.STALL_Z[0] + 1.9, neon_spec.STALL_Z[1] - 2.0)
            if any(abs(x - cx) < decor.CROSSWALK_HALF + 2 + 4.6 for cx in crossings):
                continue
            if not all(abs(x - fx) > fw / 2 + 6.5 or abs(z - fz) > fd / 2 + 5.0 for fx, fz, fw, fd in feet):
                continue
            if pl.free(x, z, 8, 5.5, 1.0):
                pl.reserve(x, z, 8, 5.5)
                props.food_stall(m, x, z, 0 if side > 0 else 180, colors[i % len(colors)])
                break


def sky_routes(m, x0):
    """As rotas do céu dos carros voadores (Task 21): a pasta SkyRoutes com uma rota por neon_spec.SKY_ROUTES (Route1...), os
    pontos fantasmas P1, P2... na altura da rota, e os atributos Speed (studs/s), Color_Body e Alpha_Vidro (o vidro da
    cúpula); a Vida no mapa põe um CarroVoador em cada rota (só na tela de cada jogador, sem colisão)."""
    folder = Inst("Folder", "SkyRoutes")
    for k, (y, speed, color, pts) in enumerate(neon_spec.SKY_ROUTES, 1):
        route = Inst("Model", f"Route{k}", attributes={"Speed": float(speed), "Color_Body": tuple(color),
                                                       **{f"Alpha_{label}": a for label, a in neon_spec.ALPHAS["CarroVoador"].items()}})
        for j, (dx, z) in enumerate(pts, 1):
            ghost(route, f"P{j}", x0 + dx, y, z, 0.4, 0.4, 0.4)
        folder.add(route)
    m.add(folder)


def neon_extras(m, pl, x0, towers):
    """O que a Task 21 pôs na Cidade Neon, depois de tudo o que a zona já sorteava (o resto fica igual): os telões nos prédios
    altos da frente mais perto da pista que se veem da rua (no alto da fachada, acima dos outdoors), os 3 hologramas nos
    telhados de 3 prédios da frente (longe um do outro), os holofotes nos 2 prédios de trás mais altos de cada lado
    (completando com os da frente), as barraquinhas e as rotas do céu."""
    front = sorted((t for t in towers if t["row"] == "front"), key=lambda t: abs(t["cz"]))
    seen = [t for t in front if not screen_hidden(t, towers)]  # da rua dá para ver a fachada
    tall = [t for t in seen if t["h"] >= neon_spec.SCREEN["tall"]]
    for i, t in enumerate((tall + [t for t in seen if t not in tall])[:neon_spec.SCREEN_COUNT]):
        neon_screen(m, t, i)
    chosen = []
    for t in front:
        if len(chosen) < neon_spec.HOLOGRAM_COUNT and all(abs(t["cx"] - c["cx"]) >= 40 for c in chosen):
            chosen.append(t)
    for k, t in enumerate(chosen, 1):
        props.hologram(m, k, *roof_spot(t, "holo"))
    spots = []
    for side in (-1, 1):
        spots += sorted((t for t in towers if t["row"] == "back" and t["side"] == side), key=lambda t: -t["h"])[:2]
    spots += sorted((t for t in front if t not in chosen), key=lambda t: -t["h"])
    for k, t in enumerate(spots[:neon_spec.SPOT_COUNT]):
        props.searchlight(m, *roof_spot(t, "spot"), phase=(-35.0, 35.0, -12.0, 12.0)[k], scale=neon_spec.SPOT_SCALE * t["s"])
    neon_stalls(m, pl, x0)


def biome_nobre(m, pl, x0):
    pal = ZONE_COLORS[5]  # o gramado aparado é terreno (LeafyGrass); o verde-escuro da paleta fica nas cercas vivas
    gold = pal[2]
    # marco: obelisco de mármore com ponta dourada num chafariz, do lado sem loja (aparece de longe)
    side_free = -shops.SIDE["Joalheria"]
    s = pick(pl, [x0 + 96 + 6 * k for k in range(8)], [side_free * 50, side_free * 56], 24, 24, 2.0)
    if s:
        props.obelisk(m, *s)
        for k in (-1, 1):
            props.topiary(m, s[0] + k * 9.5, s[1] - side_free * 9.5, kind="stack")
    # marco: trampolim no gramado aparado, no meio da zona
    s = trampoline_spot(pl, x0, 30, 110, (x0 + 100, side_free * 80))
    if s:
        props.trampoline(m, *s)
    for side in (-1, 1):
        for _ in range(2):
            s = pl.spot(x0, 52, 48, 40, 150, side, 3.0)
            if s:
                x, z = s
                mansion(m, x, z + side * 10, side, pal)
                props.car(m, x, z - side * 13.5, 180 if side > 0 else 0, color=RNG.choice([(250, 250, 250), (60, 62, 72), gold, (40, 90, 50)]))
                for k in (-1, 1):
                    props.topiary(m, x + k * 4.6, z - side * 18.6)
                # marco: portão dourado com cerca viva dos lados, na frente da mansão
                gz = z - side * 21
                props.mansion_gate(m, x, gz, side, gold, lambda k: decor.hedge(m, x + k * 11.2, gz, 9.6, 2.2, 3.2, color=(35, 100, 50)))
                D(m, "Driveway", x, OVERLAY + 0.04, z - side * 14.8, 6, 0.08, 11.6, (225, 220, 210), "Concrete", shadow=False)
        for _ in range(7):
            w = RNG.uniform(7, 12)
            s = pl.spot(x0, w, 2.4, 26.5, 200, side, 0.8)
            if s:
                decor.hedge(m, s[0], s[1], w, 2.4, 2.6)
        for _ in range(5):
            s = pl.spot(x0, 6, 6, 28, 230, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(1.0, 1.4), "pine", leaf=(40, 105, 55))
        for _ in range(4):
            s = pl.spot(x0, 8, 8, 30, 230, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(1.1, 1.5), "round", leaf=(45, 115, 60))
        for _ in range(7):  # o fundo do Bairro Nobre não fica um gramado vazio: bosque de pinheiros e árvores
            s = pl.spot(x0, 9, 9, 150, 240, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(1.1, 1.7), RNG.choice(("pine", "round")), leaf=(40, 105, 55))
        s = pl.spot(x0, 13, 13, 30, 110, side, 2.0)
        if s:
            props.nobre_fountain(m, *s, gold)
        s = pl.spot(x0, 12, 12, 40, 140, side, 2.0)
        if s:
            props.carousel(m, *s, gold)  # o gazebo virou o carrossel (o dono: "um carrossel, que é um trem mó feião")
        for _ in range(3):
            s = pl.spot(x0, 8, 3.4, 26, 80, side, 1.0)
            if s:
                decor.flowerbed(m, s[0], s[1], 7.4, 3, colors=[(255, 255, 255), (255, 200, 61), (255, 111, 181)])
        for _ in range(2):  # arcos de cerca viva com flores, como nas artes
            s = pl.spot(x0, 10, 4, 30, 90, side, 1.5)
            if s:
                props.topiary_arch(m, s[0], s[1], 0, flower=RNG.choice([(255, 111, 181), (255, 200, 61), (255, 90, 80)]))
        for _ in range(5):
            s = pl.spot(x0, 3, 3, 26, 200, side, 0.5)
            if s:
                decor.flowers(m, *s, FLOOR, 3, colors=[(255, 255, 255), (255, 200, 61), (255, 150, 200)])
    lawn_zone(m, pl, "zona5")  # o gramado com mais vida (parte E, Task 2), com a semente própria dele


def biome_financeiro(m, pl, x0):
    """O Centro Financeiro não sorteia nada na planta de antes: o bairro inteiro tem lugar por conta e entra no finish_zone (financeiro.py)."""


def snow_hill(m, x, z, pal):
    """Morro de neve da Montanha (zona 7): 4 lajes de 60 x 50 em escada, a de cima de neve. Task 19c: âncora do modelo do
    horizonte (MontanhaNeve<k>, skyline.mountain_model; 100 de largura e largura / altura MOUNTAIN_RATIOS[k]) na largura dos
    blocos e esticada para a altura deles (49), as faixas na cor das lajes e a neve na cor da neve; nada colide."""
    hill = Inst("Model", "Hill")
    for i in range(4):
        k = 1 - i * 0.24
        c = pal[0] if i == 3 else pal[1]
        D(hill, "Hill", x, FLOOR + i * 12 + 6.5, z, 60 * k, 13, 50 * k, c, "Snow" if i == 3 else "Slate", ry=i * 7, shadow=True)
    name = skyline.mountain_model(60, 49, cap=pal[0])
    colors = {label: skyline._shade(pal[1], f) for label, f in skyline.MOUNTAIN_SHADES.items()}
    anchor(hill, name, x, FLOOR, z, scale=(0.6, 49 / (100 / skyline.MOUNTAIN_RATIOS[int(name[-1])]), 0.6),
           colors={**colors, "Snow": pal[0]})
    m.add(hill)


def biome_montanha(m, pl, x0):
    pal = ZONE_COLORS[7]
    site = construction(m, pl, 7, x0, pal)
    for side in (-1, 1):
        for _ in range(7):
            s = pl.spot(x0, 8, 8, 26, 240, side, 1.0)
            if s:
                decor.tree(m, *s, FLOOR, RNG.uniform(1.0, 1.5), "pine", leaf=(40, 95, 70))
        for _ in range(2):
            s = pl.spot(x0, 60, 50, 130, 245, side, 4.0)
            if s:
                snow_hill(m, *s, pal)
    construction_crew(m, pl, 7, site)  # o operário do lado de cada tapume, depois de tudo o que a zona sorteia


def biome_vulcao(m, pl, x0):
    pal = ZONE_COLORS[8]
    site = construction(m, pl, 8, x0, pal)
    for side in (-1, 1):
        for _ in range(3):
            s = pl.spot(x0, 16, 12, 45, 200, side, 2.0)
            if s:
                pool = Inst("Model", "LavaPool")  # parte E, Task 3: a poça é a âncora do modelo PocaLava (nada colide)
                D(pool, "Lava", s[0], FLOOR + 0.1, s[1], 14, 0.2, 10, pal[1], "Neon", exact=True, shadow=False)
                enfeites.lava_pool(pool, s[0], FLOOR, s[1], pal[1])
                m.add(pool)
        for _ in range(4):
            s = pl.spot(x0, 8, 8, 26, 240, side, 1.0)
            if s:
                decor.rock(m, s[0], s[1], RNG.uniform(2, 4), FLOOR, (60, 45, 45), "Slate")
    s = pl.spot(x0, 90, 80, 140, 245, 1, 4.0)
    if s:
        lava_hill(m, *s, pal)
    construction_crew(m, pl, 8, site)  # o operário do lado de cada tapume, depois de tudo o que a zona sorteia


def lava_hill(m, x, z, pal):
    """Morro do Vulcão (zona 8): 5 lajes de 90 x 80 em escada e a cratera de lava em cima. Âncora do modelo de montanha com
    ponta (MontanhaNeve<k>, como o snow_hill da zona 7) na largura dos blocos e esticada para a altura deles (91), as faixas
    na cor das lajes e a ponta na cor da lava; nada colide. Sorteia o mesmo que os blocos soltos de antes."""
    hill = Inst("Model", "Hill")
    for i in range(5):
        k = 1 - i * 0.18
        D(hill, "Hill", x, FLOOR + i * 18 + 9.5, z, 90 * k, 19, 80 * k, pal[0], "Slate", ry=i * 6, shadow=True)
    D(hill, "Crater", x, FLOOR + 91 + 0.3, z, 26, 0.6, 22, pal[1], "Neon", exact=True, ry=24, shadow=False)
    name = skyline.mountain_model(90, 91, cap=pal[1])
    colors = {label: skyline._shade(pal[0], f) for label, f in skyline.MOUNTAIN_SHADES.items()}
    anchor(hill, name, x, FLOOR, z, scale=(0.9, 91 / (100 / skyline.MOUNTAIN_RATIOS[int(name[-1])]), 0.9),
           colors={**colors, "Snow": pal[1]})
    m.add(hill)


BIOMES = {1: biome_bairro, 2: biome_praia, 3: biome_deserto, 4: biome_neon, 5: biome_nobre, 6: biome_financeiro, 7: biome_montanha, 8: biome_vulcao}


def finish_zone(m, pl, n):
    """O que a zona n tem com lugar por conta, sem sorteio, já na planta de agora, depois de tudo o que ela sorteou: as gaivotas, a espuma e os
    saltos do mar da Praia, as rotas dos carros voadores da Cidade Neon, o bairro do Centro Financeiro (financeiro.py) e a cerca e a praça das obras
    das zonas fechadas (parte E, Task 5)."""
    x0 = zone_x0(n)
    if n == 2:
        gull_spots(m, x0, TERRAIN["Shore"])
        sea_life(m, x0, TERRAIN["Shore"])
    elif n == 4:
        sky_routes(m, x0)
    elif n == 6:
        financeiro.build(m, pl)
    elif n > MAP["ActiveZones"]:
        em_breve.dress(m, pl, n, x0)


# ------------------------------------------------------------------ praça

def drawn_and_dropped(make):
    """Monta e joga fora: a peça saiu do mapa, mas o que ela sorteava continua sorteado, e as cores de tudo que vem depois não mudam."""
    boxes, anchors = len(BOXES), len(ANCHORS)
    make()
    del BOXES[boxes:], ANCHORS[anchors:]


def build_plaza(m):
    R = MAP["PlazaRadius"]
    # zona segura: cilindro invisível de raio 45
    plaza = part("Plaza", (40, R * 2, R * 2), CF.angles(0, 20, 0, 0, 0, math.radians(90)), (255, 255, 255), shape=2,
                 collide=False, transparency=1, CanTouch=False, CanQuery=False)
    plaza.attributes["SafeZone"] = True
    m.add(plaza)
    deco = Inst("Model", "PlazaDecor")
    # piso em anéis (cada anel um pouco mais alto que o de fora): estes só colidem. O que se vê é o PisoPraca2 (plaza_floor), na mesma altura
    for who, name, cy, h, d, color, mat in ((m, "PlazaFloor", TOP - 0.5, 1, R * 2, (214, 208, 198), "Concrete"),
                                            (deco, "PlazaRing", 0.10, 0.1, 86.4, (160, 120, 96), "Brick"),
                                            (deco, "PlazaRing", 0.15, 0.1, 83.6, (222, 216, 204), "Concrete"),
                                            (m, "PlazaInner", 0.2, 0.1, 62, (196, 186, 170), "Cobblestone"),
                                            (deco, "PlazaCenter", 0.25, 0.1, 30, (230, 224, 214), "Marble")):
        C(who, name, 0, cy, 0, h, d, color, mat, solid=True, shadow=False).props["Transparency"] = 1.0
    # a vaga do Ferro-Velho, do lado de fora do círculo: as lajes que seguram a pessoa, na altura da beira da praça (o desenho dela vem com o piso)
    for x, z, wide, deep, ry in plaza_spec.bay_floor():
        D(m, "PlazaBay", x, plaza_spec.VAGA["top"] - 0.5, z, wide, 1, deep, (214, 208, 198), "Concrete", ry=ry, solid=True, shadow=False, exact=True, transparency=1.0)
    top = plaza_spec.FOUNTAIN["top"]  # 0,30: o topo do piso do meio
    for k in range(8):  # (os raios claros de antes: só o sorteio da cor deles)
        drawn_and_dropped(lambda: D(Inst("Model", "Out"), "PlazaSpoke", 0, 0, 0, 1, 1, 1, (232, 226, 214), "Concrete"))
    plaza_floor(deco)
    # chafariz de 3 níveis (âncora do modelo Chafariz) e a estátua dourada do mascote em cima da taça
    plaza_fountain(deco, top)
    mascot_statue(deco, 0, top + plaza_spec.FOUNTAIN["cup"], 0, plaza_spec.STATUE["ry"])
    # (os oito canteiros saíram: o dono pediu a praça sem flor e sem arbusto; fica só o que eles sorteavam)
    for k in range(8):
        a = 22.5 + 45 * k
        r = math.radians(a)
        drawn_and_dropped(lambda: decor.flowerbed(Inst("Model", "Out"), 22 * math.cos(r), 22 * math.sin(r), 7.5, 3.2, ry=90 - a, y0=0.25))
    # bancos e postes nos vãos entre os caminhos das bases (os caminhos saem a 90, 120, ..., 270 graus)
    for a in (105, 135, 165, 195, 255, 45, 225):
        r = math.radians(a)
        # (o banco reto de antes: só o sorteio da cor dele)
        drawn_and_dropped(lambda: decor.bench(Inst("Model", "Out"), 36.2 * math.cos(r), 36.2 * math.sin(r), 270 - a, y0=0.2))
        if a in plaza_spec.BANCO["angles"]:  # o de 135 graus deu o lugar ao Barão Toucinho (Config.DailyCode.Place), e o de 45, os triângulos
            plaza_bench(deco, a)
    for a in plaza_spec.LAMPS:
        r = math.radians(a)
        if a in plaza_spec.LAMPS_OUT:
            drawn_and_dropped(lambda: decor.garden_lamp(Inst("Model", "Out"), 41.6 * math.cos(r), 41.6 * math.sin(r), y0=0.2, h=7.5))
        else:
            decor.garden_lamp(deco, 41.6 * math.cos(r), 41.6 * math.sin(r), y0=0.2, h=7.5)
    # (as duas floreiras redondas com o arbusto grande também saíram)
    for a in plaza_spec.PLANTER["angles"]:
        r = math.radians(a)
        x, z = plaza_spec.PLANTER["r"] * math.cos(r), plaza_spec.PLANTER["r"] * math.sin(r)
        drawn_and_dropped(lambda: plaza_planter(Inst("Model", "Out"), x, z))
        drawn_and_dropped(lambda: decor.bush(Inst("Model", "Out"), x, z, 1.3, 4.2))
    m.add(deco)
    # ponto de nascimento: o Spawn (o lugar e o tamanho de sempre) e o disco da estrela em cima (a âncora DiscoNascer, parte E, Task 4)
    acabamento.spawn_disc(m)
    build_junkshop(m)


def plaza_floor(parent):
    """O piso que se vê na praça (25/12, pedido do dono): âncora do modelo PisoPraca2, uma superfície só na altura dos cilindros que colidem, com a
    vaga do Ferro-Velho encostada nela (o PisoPraca, o da versão no ar, tem a vaga no lugar de antes: entra enquanto o novo não vem, ModelNames). Sem
    modelo nenhum, os mesmos anéis lisos em blocos, sem as ondas nem a rosa dos ventos, e a vaga em três. Nada aqui colide nem sorteia."""
    P = plaza_spec.PISO
    m = Inst("Model", "PlazaPaving")
    anchor(m, "PisoPraca2", 0, 0, 0)
    for y, r, color in zip(P["levels"], (45.0, P["curb"][0], P["walk"][1], P["star"][1], P["star"][0]),
                           ((214, 206, 194), (184, 96, 66), (236, 228, 212), (233, 214, 180), (246, 242, 234))):
        C(m, "PavingRing", 0, y - 0.05, 0, 0.1, r * 2, color, "Concrete", exact=True, shadow=False)
    for x, z, wide, deep, ry in plaza_spec.bay_floor():  # (a girada um dedo mais funda: onde elas se cruzam, uma só fica por cima)
        D(m, "PavingBay", x, plaza_spec.VAGA["top"] - (0.09 if ry else 0.05), z, wide, 0.1, deep, (226, 214, 194), "Concrete", ry=ry, exact=True, shadow=False)
    parent.add(m)
    return m


def plaza_bench(parent, a):
    """O banco em arco da praça, no ângulo a (graus), de frente para o chafariz: âncora do modelo BancoPraca; só a Hitbox (a caixa do assento)
    colide. Até o modelo chegar, o assento e o encosto retos, em dois pedaços cada, e os três pés."""
    B = plaza_spec.BANCO
    r = math.radians(a)
    x, z, ry, y0 = B["radius"] * math.cos(r), B["radius"] * math.sin(r), 270.0 - a, plaza_spec.PISO["levels"][2]
    m = Inst("Model", "Bench")
    L = frame(x, z, ry)
    wide, high, deep = B["box"]
    for side in (-1, 1):
        turn = ry - side * B["half"] / 2
        up = max(side, 0) * 0.06  # as duas metades se cruzam no meio: uma um dedo acima, para não piscar
        decor.DL(m, "BenchSeat", L, side * wide / 4, 0.1, y0 + B["seat"] - 0.1 + up, wide / 2, 0.2, 1.6, (186, 116, 62), "WoodPlanks", turn, exact=True)
        decor.DL(m, "BenchBack", L, side * wide / 4, -1.15, y0 + (B["seat"] + B["back"]) / 2 + 0.1 + up, wide / 2, 1.5, 0.2, (208, 138, 78), "WoodPlanks", turn, exact=True)
    for u in (-3.1, 0.0, 3.1):
        decor.DL(m, "BenchLeg", L, u, -0.2, y0 + B["seat"] / 2 - 0.1, 0.25, B["seat"] - 0.2, 1.7, (48, 54, 74), "Metal", ry, exact=True, shadow=False)
    anchor(m, "BancoPraca", x, y0, z, ry=ry)
    bx, bz = L(0, -B["shift"])
    hitbox(m, bx, y0 + high / 2, bz, wide, high, deep, ry=ry)
    parent.add(m)
    return m


def base_path(plot, th, ry):
    """O caminho da praça até o portão da base, no ângulo th (radianos): âncora do modelo CaminhoPraca. Só colidem as três Hitbox, nas medidas dos
    blocos de sempre (a pedra e as duas bordas); os blocos ficam até o modelo chegar. Sorteia o mesmo que antes."""
    R, pd = MAP["PlotRadius"], MAP["PlotDepth"]
    mid = (MAP["PlazaRadius"] + R - pd / 2) / 2
    plen = R - pd / 2 - MAP["PlazaRadius"]
    assert plen == plaza_spec.CAMINHO["length"], "o CaminhoPraca foi desenhado para outro comprimento"
    px, pz = mid * math.cos(th), mid * math.sin(th)
    m = Inst("Model", "PlazaWalk")
    D(m, "PlazaPath", px, TOP - 0.15, pz, 8, 0.3, plen, (196, 186, 170), "Cobblestone", ry=ry, shadow=False)
    hitbox(m, px, TOP - 0.15, pz, 8, 0.3, plen, ry=ry)
    P = frame(px, pz, ry)
    for k in (-1, 1):
        bx, bz = P(k * 4.35, 0)
        D(m, "PathBorder", bx, TOP - 0.1 + 0.09, bz, 0.6, 0.38, plen - 0.2, (150, 140, 128), "Concrete", ry=ry, shadow=False)
        hitbox(m, bx, TOP - 0.1 + 0.09, bz, 0.6, 0.38, plen - 0.2, ry=ry)
    anchor(m, "CaminhoPraca", px, 0, pz, ry=ry)
    plot.add(m)


def plaza_fountain(parent, top):
    """Chafariz da praça, 3 níveis: a bacia de mármore com a borda de granito em 12 blocos e a água, a coluna, a bacia do meio
    com a água, o pescoço, a taça dourada de cima e os 4 esguichos. Âncora do modelo Chafariz (plaza.py) com o pé em `top`, o
    atributo Fountain com os jatos d'água (fountain_jets, Task 24) e a água translúcida (Alpha_Agua, Alpha_Jato); só as
    Hitboxes (a bacia e a coluna, os blocos que colidiam) colidem. O jato e o borrifo do alto de antes saíram: a estátua
    (mascot_statue) fica em cima da taça. Sorteia o mesmo que os blocos de antes."""
    m = Inst("Model", "PlazaFountain")
    C(m, "FountainBasin", 0, top + 0.5, 0, 1.0, 22, (232, 232, 238), "Marble")
    for k in range(12):
        a = k * 30
        r = math.radians(a)
        hgt = 0.9 if k % 2 else 0.95
        D(m, "FountainRim", 10.6 * math.cos(r), top + 0.75 - 0.05 * (k % 2) + hgt / 2, 10.6 * math.sin(r), 1.3, hgt, 5.9, (205, 200, 196), "Granite", ry=-a)
    C(m, "FountainWater", 0, top + 1.25, 0, 0.1, 20.2, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    C(m, "FountainPillar", 0, top + 1.0 + 2.5, 0, 5, 3, (232, 232, 238), "Marble")
    C(m, "FountainBowl", 0, top + 6.4, 0, 0.8, 9, (232, 232, 238), "Marble")
    C(m, "FountainBowlWater", 0, top + 6.82, 0, 0.1, 8, (70, 185, 235), "Glass", exact=True, transparency=0.3)
    C(m, "FountainNeck", 0, top + 7.9, 0, 2.2, 1.4, (232, 232, 238), "Marble")
    C(m, "FountainCup", 0, top + 9.25, 0, 0.5, 3.6, (255, 200, 61), "Metal", exact=True)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        C(m, "FountainJet", 6.4 * math.cos(a), top + 2.1, 6.4 * math.sin(a), 1.6, 0.5, (170, 235, 250), "Glass", exact=True, transparency=0.35)
    m.attributes["Fountain"] = True
    props.structure_anchor(m, parent, "Chafariz", 0, top, 0, spec=plaza_spec)
    fountain_jets(m.find("Anchor"))
    return m


def fountain_jets(ghost):
    """Os jatos d'água do chafariz (Task 24): um Attachment Jato por jato de plaza.JETS na Anchor (o frame do modelo), na boca,
    com o LookVector para onde a água vai no chão e os atributos Style, Reach (o alcance), Rise (a subida acima da boca) e
    Drop (a queda do fim abaixo da boca). A tela (WorldLife, atributo Fountain) faz as gotas e o fio d'água. Não sorteia."""
    for style, r, y, ang, reach, rise, drop in plaza_spec.JETS:
        t = math.radians(ang)
        dx, dz = (math.cos(t), math.sin(t)) if reach > 0 else (-math.cos(t), -math.sin(t))
        # CFrame.Angles(0, ry, 0) olha para (-sen ry, 0, -cos ry)
        cf = CF.angles(r * math.cos(t), y, r * math.sin(t), 0.0, math.atan2(-dx, -dz), 0.0)
        ghost.add(Inst("Attachment", "Jato", CFrame=cf, attributes={"Style": style, "Reach": float(abs(reach)),
                                                                     "Rise": float(rise), "Drop": float(drop)}))


def mascot_statue(parent, x, y0, z, ry):
    """Estátua dourada do mascote do jogo (um ladrãozinho de desenho erguendo o malote) em cima da taça do chafariz: nos
    blocos, o pedestal, o corpo, a cabeça e o malote erguido do lado direito (+X do modelo). Âncora do modelo EstatuaMascote
    (plaza.py) girada ry (a frente, o -Z do modelo, olha o nascimento); fica no alto, sem Hitbox. Não sorteia nada."""
    m = Inst("Model", "MascotStatue")
    L = frame(x, z, ry)
    gold, dark = (255, 200, 61), (205, 150, 40)
    C(m, "StatueBase", x, y0 + 0.225, z, 0.45, 2.1, dark, "Metal", exact=True)
    C(m, "StatueBody", x, y0 + 1.65, z, 2.4, 1.5, gold, "Metal", exact=True)
    B(m, "StatueHead", x, y0 + 3.55, z, 1.9, gold, "Metal", exact=True)
    bx, bz = L(0.95, 0.0)
    B(m, "StatueBag", bx, y0 + 5.1, bz, 1.3, dark, "Metal", exact=True)
    return props.structure_anchor(m, parent, "EstatuaMascote", x, y0, z, ry=ry, spec=plaza_spec)


def plaza_planter(parent, x, z):
    """Floreira redonda da praça: o vaso de concreto e a terra (o arbusto grande de cima é a âncora de sempre, decor.bush, que
    vem depois, fora daqui). Âncora do modelo CanteiroPraca (plaza.py); só a Hitbox (o vaso, o bloco que colidia) colide.
    Sorteia o mesmo que os blocos de antes."""
    m = Inst("Model", "PlazaPlanter")
    y0 = plaza_spec.PLANTER["y0"]
    C(m, "Planter", x, y0 + 0.5, z, 1.0, 7, (190, 184, 176), "Concrete")
    C(m, "PlanterSoil", x, 1.28, z, 0.06, 6.2, (95, 70, 50), "Ground")
    return props.structure_anchor(m, parent, "CanteiroPraca", x, y0, z, spec=plaza_spec)


def build_junkshop(m):
    """O Ferro-Velho: um ônibus velho que virou loja, com a lateral aberta para a praça (o modelo OnibusSucata, art/blender/FerroVelho.py; as medidas
    em plaza.py). O Map.JunkShop é a âncora dele, em JUNK["at"], sem giro (a frente para +Z, de onde se nasce), estacionado na vaga dele (VAGA), do lado
    de fora da praça. O balcão de compra é coisa de jogo: a peça Counter com o PromptPoint fica com o nome, e o ponto no mesmo lugar do ônibus de sempre
    (o Economy, o JunkShop da tela e o TutorialUI o acham dentro do Map.JunkShop). Os blocos são a reserva sem modelo e não colidem: só as Hitboxes. O ímã balança e gira (Hover e Spin), as lâmpadas do
    letreiro correm (Blink) e o nome acende à noite (NightGlow). Sorteia o mesmo que o barraco de antes (na semente da praça, depois dela)."""
    placas.skip_colors(20)
    shop = Inst("Model", "JunkShop")
    cx, cz = plaza_spec.JUNK["at"]
    orange, cream, teal, teal2 = (245, 113, 60), (255, 239, 208), (47, 169, 162), (30, 124, 128)
    yellow, dark, steel, red = (255, 197, 49), (32, 36, 58), (170, 180, 200), (232, 67, 63)
    blue, green, glass = (62, 142, 230), (47, 180, 87), (169, 224, 245)

    def block(name, x, y, z, sx, sy, sz, color, mat="SmoothPlastic", **kw):
        return D(shop, name, cx + x, TOP + y, cz + z, sx, sy, sz, color, mat, exact=True, **kw)

    def tube(name, x, y, z, h, d, color, axis="y", **kw):
        return C(shop, name, cx + x, TOP + y, cz + z, h, d, color, axis=axis, exact=True, **kw)

    def pole(name, a, b, d, color):
        return decor.rod(shop, name, *((cx + x, TOP + y, cz + z) for x, y, z in (a, b)), d, color, exact=True)

    # o ônibus: a saia verde, o corpo creme com o vão da loja, o teto redondo e a cara cansada para -X
    block("BusBottom", -0.85, 1.95, -3.45, 15.5, 2.7, 7.5, teal)
    block("BusBack", -0.85, 5.85, -5.15, 15.5, 5.1, 4.1, cream)
    block("BusFront", -6.1, 5.85, -1.4, 5.0, 5.1, 3.4, cream)
    block("BusPost", 6.65, 5.85, -1.4, 0.5, 5.1, 3.4, cream)
    block("BusPanel", 1.4, 5.85, -3.05, 10.0, 5.1, 0.1, (79, 98, 184))
    block("BusRoof", -0.85, 9.22, -3.45, 15.3, 1.66, 5.9, orange)
    for z in (-0.5, -6.4):
        tube("BusRoofEdge", -0.85, 9.2, z, 15.5, 1.64, orange, axis="x")
    block("BusNose", -9.0, 4.5, -3.45, 0.8, 7.8, 5.9, cream)
    for z in (-0.5, -6.4):
        tube("BusCorner", -8.6, 4.5, z, 7.8, 1.6, cream)
    block("BusGlass", -9.38, 6.6, -3.45, 0.1, 2.5, 4.9, glass)
    for z in (-1.75, -5.15):
        tube("BusEye", -9.4, 3.7, z, 0.2, 1.5, (255, 243, 184), axis="x")
        tube("BusPupil", -9.46, 3.6, z, 0.12, 0.6, dark, axis="x")
    tube("BusBumper", -9.2, 1.4, -3.45, 5.6, 0.55, steel, axis="z")
    tube("BusWheel", -7.9, 1.0, 0.35, 0.7, 2.0, dark, axis="z")
    # a porta
    block("BusDoor", -5.55, 4.15, 0.34, 2.7, 6.4, 0.2, yellow)
    block("BusDoorGlass", -5.55, 5.0, 0.42, 2.1, 3.4, 0.1, glass)
    # o balcão (a peça do jogo), o tampo e o toldo
    counter = D(shop, "Counter", cx + plaza_spec.COUNTER["center"][0], TOP + plaza_spec.COUNTER["center"][1], cz + plaza_spec.COUNTER["center"][2],
                *plaza_spec.COUNTER["size"], teal2, exact=True)
    counter.add(Inst("Attachment", "PromptPoint", CFrame=CF(*plaza_spec.COUNTER["prompt"])))
    block("CounterTop", 1.6, 3.3, 1.55, 10.3, 0.25, 2.7, cream)
    block("Hood", 1.6, 8.25, 1.4, 9.8, 0.22, 2.3, yellow)
    # as armas no painel e a luz quente em cima delas
    block("Tool", -2.3, 5.8, -2.9, 1.2, 2.6, 0.2, green)
    pole("Tool", (-0.6, 4.2, -2.7), (-0.9, 7.3, -2.7), 0.6, (224, 165, 101))
    pole("Tool", (2.4, 7.1, -2.7), (5.6, 7.4, -2.7), 0.55, (211, 219, 232))
    decor.light(block("Lamp", 1.5, 7.95, -1.3, 5.0, 0.3, 0.6, (255, 226, 150), "Neon"), (255, 206, 138), 18.0, 1.2)
    # o nome, só enquanto o modelo não chega (ele já traz o nome em letras 3D)
    for gui in sign(shop, "Title", cx - 1.05, TOP + 11.2, cz + 0.5, 13.8, 2.6, 0.4, dark, "FERRO-VELHO", (255, 210, 63), ry=180, key="SIGN_JUNKSHOP",
                    shadow=True).children:
        gui.attributes["BlockOnly"] = True
    # o guindaste, o ímã e a pilha de carros amassados
    base, tip = plaza_spec.SHOP_CRANE["base"], plaza_spec.SHOP_CRANE["tip"]
    pole("Crane", base, tip, 1.0, yellow)
    x, z = plaza_spec.SHOP_MAGNET["at"]
    tube("CraneCable", x, 12.5, z, 7.8, 0.18, dark)
    tube("Magnet", x, 8.05, z, 0.9, 2.3, red)
    (px, pz), (_, _, _) = plaza_spec.PILE["center"], plaza_spec.PILE["size"]
    for k, (color, ry) in enumerate(((blue, 4), (yellow, -7), (red, 6))):
        block("PileCar", px + 0.4, 0.56 + 1.14 * k, pz, 2.5, 1.08, 2.7, color, ry=ry)
    junk_vendor(shop)
    props.structure_anchor(shop, m, "OnibusSucata", cx, TOP, cz, spec=plaza_spec)
    shop.attributes.update(Hover=plaza_spec.hover_attribute("OnibusSucata"), Blink="LampA,LampB,LampC", BlinkMode="corre", NightGlow="NomePt,NomeEn",
                           NightSign=True, NightTone=0.6, CullMoves=True)  # CullMoves: com gráficos leves ele some de longe, mesmo com o ímã que gira (CullRules)


def junk_vendor(shop):
    """O gambá que vende no Ferro-Velho: o Map.JunkShop.Vendor, uma âncora dentro da outra (o Swaps troca cada uma por conta própria), atrás do balcão
    e em cima de um caixote que ninguém vê, de cara para a praça. A cena da loja (JunkScene, na tela) mexe nele. Os blocos são a reserva sem modelo."""
    x0, y0, z0 = (a + b for a, b in zip((plaza_spec.JUNK["at"][0], TOP, plaza_spec.JUNK["at"][1]), plaza_spec.VENDOR["at"]))
    fur, face, mask, rosy = (154, 146, 172), (255, 243, 226), (51, 41, 63), (247, 154, 166)
    vendor = Inst("Model", "Vendor")
    C(vendor, "VendorBody", x0, y0 + 1.7, z0, 2.4, 1.6, (255, 197, 49), exact=True)
    B(vendor, "VendorHead", x0, y0 + 3.55, z0, 1.7, fur, exact=True)
    B(vendor, "VendorFace", x0, y0 + 3.36, z0 + 0.45, 1.3, face, exact=True)
    B(vendor, "VendorNose", x0, y0 + 3.42, z0 + 1.1, 0.4, rosy, exact=True)
    for s in (-1, 1):
        B(vendor, "VendorMask", x0 + s * 0.42, y0 + 3.8, z0 + 0.42, 0.84, mask, exact=True)
        B(vendor, "VendorEye", x0 + s * 0.34, y0 + 3.8, z0 + 0.7, 0.42, (255, 255, 255), exact=True)
        C(vendor, "VendorEar", x0 + s * 0.9, y0 + 4.2, z0 - 0.05, 0.2, 0.8, mask, axis="z", exact=True)
    C(vendor, "VendorGoggles", x0, y0 + 4.35, z0 + 0.3, 1.5, 0.5, (226, 163, 52), axis="x", exact=True)
    anchor(vendor, "GambaSucata", x0, y0, z0, ry=plaza_spec.VENDOR["giro"])
    shop.add(vendor)


def build_main_arch(m):
    """A entrada da praça (a zona 1, na boca da avenida): placas.py e o modelo ArcoBairro."""
    placas.skip_colors(7)
    placas.zone_entrance(m, 1, X0 + 2)


# ------------------------------------------------------------------ avenida

# O arco de cada zona fica perto da linha dela, mais para lá ou para cá conforme o que tem em volta: o 2, antes da linha (o pilar não tapa o nome da
# Gela Coco, que vem logo depois); os outros, um pouco para dentro (a loja do fim da zona de antes tem beiral e letreiro)
ARCH_IN = {2: -2.0, 3: 3.0}


def arch_x(n):
    """O x do arco da zona n."""
    return zone_x0(n) + ARCH_IN.get(n, 2.0)


def zone_of(x):
    """A zona (1 a 8) de um x da avenida."""
    return min(MAP["ZoneCount"], int((x - X0) // ZL) + 1)


def plaza_mouth(m, ids):
    """Os dois cantos entre a praça redonda e a calçada larga da avenida: o piso do Bairro, rente ao chão, um pouco mais baixo que a praça."""
    color, image, tile, tint = travessas.paving(1, ids)
    for k in (-1, 1):
        travessas.plate(m, "PlazaMouth", 28.0, X0, k * travessas.ASPHALT, k * WALK1, 0.05, 0.2, color, image=image, tile=tile, tint=tint)


def curbs(ave, n, a, b, closed):
    """O meio-fio de um trecho da avenida (de x = a até b, na zona n), dos dois lados: a colisão, as pedras do modelo e, no meio delas, as rampas
    da faixa de pedestre e a boca de lobo (travessas.ROADSIDE). Nas zonas fechadas, só os blocos, que colidem."""
    T = travessas
    for k in (-1, 1):
        z = k * T.CURB
        if closed:
            T.curb_blocks(ave, (a, z), (b, z), (0, -k), T.H(T.ZONES[6]["curb"]["Pedra"]), solid=True)
            continue
        T.curb_wall(ave, a, b, k * (T.CURB - 0.4), k * WALK0)
        kinds = {"ramp": (6.0, T.ramp), "drain": (5.0, T.drain)}
        specials = [("ramp", shops.center_x(sid)) for sid in SHOPS] + [("drain", x) for x, side in T.ROADSIDE["drains"] if side == k]
        T.curb_run(ave, n, (a, z), (b, z), (0, -k),
                   [(x - a, kinds[kind][0], lambda px, pz, ry, make=kinds[kind][1]: make(ave, n, px, pz, ry)) for kind, x in specials if a < x < b])


def road_lines(ave, n, a, b):
    """A linha da borda (a da zona, ruas.GROUND) num trecho da avenida, rente à sarjeta; na Cidade Neon, de neon ciano."""
    G, neon = ruas.GROUND.get(n), n == 4
    for k in (-1, 1):
        D(ave, "LaneLine", (a + b) / 2, ROAD + 0.025, k * travessas.LINE, b - a, 0.05, 0.5, soft((46, 230, 214)) if neon else G["line"] if G else (240, 240, 235),
          "Neon" if neon else "SmoothPlastic", exact=True, shadow=False)


def walk_neon(ave, a, b):
    """O friso de neon roxo na beira de fora da calçada da Cidade Neon (de x = a até b): para na frente da loja."""
    for k in (-1, 1):
        cuts = [(shops.center_x(sid) - shops.size(sid)[0] / 2 - 1, shops.center_x(sid) + shops.size(sid)[0] / 2 + 1)
                for sid in SHOPS if shops.SIDE[sid] == k and a < shops.center_x(sid) < b]
        x = a
        for c0, c1 in sorted(cuts) + [(b, b)]:
            if c0 - x > 1:
                D(ave, "WalkNeon", (x + c0) / 2, SIDEWALK - 0.15, k * (WALK1 + 0.15), c0 - x, 0.5, 0.3, soft((163, 91, 255)), "Neon", exact=True, shadow=False)
            x = c1


# As faixas brancas tracejadas que separam as duas pistas de cada mão: |z|, de quanto em quanto, o comprimento e a largura de cada traço (mais finas
# que a amarela do meio), e a cor (na Cidade Neon, um branco azulado, que não acende)
LANES = dict(z=12.0, every=30.0, long=9.0, wide=0.4, color=(238, 236, 228), neon=(178, 214, 240))


def lanes(ave, crossings):
    """As faixas tracejadas entre as pistas, até a barreira: param nas esquinas, nas faixas de pedestre e na lombada, e pulam os remendos."""
    L, half = LANES, LANES["long"] / 2
    busy = [(x, decor.CROSSWALK_HALF + 1.5) for x in crossings] + [(x, travessas.MOUTH - 0.5) for x, _ in travessas.mouths()]
    busy += [(x, 3.5) for x in travessas.ROADSIDE["bumps"]]
    for i in range(int((BARRIER_X - X0 - 6.0 - 2 * half) / L["every"]) + 1):
        x = X0 + 6.0 + half + i * L["every"]
        if any(abs(x - at) < half + free for at, free in busy):
            continue
        for k in (-1, 1):
            if all(abs(x - px) > half + 5.5 or abs(k * L["z"] - pz) > 3.0 for _, px, pz, _ in travessas.ROADSIDE["patches"]):
                D(ave, "LaneDash", x, ROAD + 0.025, k * L["z"], L["long"], 0.05, L["wide"], L["neon" if zone_of(x) == 4 else "color"], exact=True, shadow=False)


def dashes(ave, crossings):
    """O tracejado do meio, um a cada 25 studs, fora das faixas de pedestre, das bocas das travessas e das lombadas; nas zonas fechadas, uma
    linha só. Na Cidade Neon, de neon rosa com halo."""
    busy = [(x - decor.CROSSWALK_HALF - 0.5, x + decor.CROSSWALK_HALF + 0.5) for x in crossings]
    busy += [(x - travessas.MOUTH, x + travessas.MOUTH) for x, _ in travessas.mouths()]
    busy += [(x - 2.5, x + 2.5) for x in travessas.ROADSIDE["bumps"]]
    for i in range(math.floor((BARRIER_X - X0 - 16) / 25) + 1):  # o traço (8) inteiro antes da barreira
        x = X0 + 12 + i * 25
        if any(x + 4 > c0 and x - 4 < c1 for c0, c1 in busy):
            continue
        n = zone_of(x)
        if n == 4:
            pink = soft((255, 111, 181), 0.6)
            D(ave, "Dash", x, ROAD + 0.025, 0, 8, 0.05, 0.6, pink, "Neon", exact=True, shadow=False)
            D(ave, "DashGlow", x, ROAD + 0.02, 0, 9, 0.02, 1.6, pink, "Neon", exact=True, shadow=False, transparency=0.8)
        else:
            D(ave, "Dash", x, ROAD + 0.025, 0, 8, 0.05, 0.6, ruas.GROUND[n]["dash"] if n in ruas.GROUND else (255, 215, 80), exact=True, shadow=False)
    end = X0 + MAP["AvenueLength"]
    D(ave, "Dash", (BARRIER_X + end) / 2, ROAD + 0.025, 0, end - BARRIER_X - 4, 0.05, 0.6, (255, 215, 80), exact=True, shadow=False)


def road_life(ave):
    """O que a pista tem de perto (travessas.ROADSIDE): os bueiros, as lombadas com o DEVAGAR antes delas (na pista de dentro, onde os carros
    andam), as setas (na de fora), os remendos, as trincas e o fio de água da sarjeta. Nada colide."""
    inner, outer = LANES["z"] / 2, (LANES["z"] + travessas.ASPHALT) / 2
    R, T = travessas.ROADSIDE, travessas
    for x, z in [q for q in R["manholes"] if q[0] < BARRIER_X]:
        rim = T.manhole(ave, zone_of(x), x, z)
        if zone_of(x) == 4:
            rim.attributes["Steam"] = True  # o vapor iluminado da Cidade Neon (a Vida no mapa, Task 21)
    for x in [q for q in R["bumps"] if q < BARRIER_X]:
        T.bump(ave, x)
        for k in (-1, 1):  # o trânsito anda pela direita: do lado +Z para +X
            T.slow(ave, x - k * 13.0, k * inner, T.facing(k, 0))
    for sid in SHOPS:
        for k in (-1, 1):
            T.arrow(ave, shops.center_x(sid) - k * 16.0, k * outer, T.facing(k, 0))
    for name, x, z, ry in [q for q in R["patches"] if q[1] < BARRIER_X]:
        T.patch(ave, zone_of(x), name, x, z, ry)
    for x, side in R["water"]:
        T.water(ave, zone_of(x), x, side * T.CURB, 0.0 if side > 0 else 180.0)


def build_avenue(m, asset_ids=None):
    """A avenida (travessas.py tem as medidas do corte e as peças): o asfalto de cada zona, o chão invisível na altura da pista por baixo da
    sarjeta, o meio-fio, a calçada em duas faixas, a pintura, os postes e as entradas das zonas."""
    ids, T, shut = asset_ids or {}, travessas, MAP["ActiveZones"] + 1  # shut: as zonas fechadas (Em breve), desta em diante, numa peça só
    end = X0 + MAP["AvenueLength"]
    stretches = [(n, min(n, 6), zone_x0(n), end if n == shut else zone_x0(n + 1)) for n in range(1, shut + 1)]  # (zona, a cara dela, x de a até b)
    # o asfalto em peças, uma por zona aberta e uma só do Em breve; o da Cidade Neon molhado, refletindo o neon (Task 21)
    for n, look, a, b in stretches:
        wet = dict(Reflectance=neon_spec.WET["reflect"]) if n == 4 else {}
        m.add(asphalt_plate("Avenue", look, a, b, ids, **wet))
    m.add(asphalt_plate("Apron", 1, X0 - 7, X0, ids))
    plaza_mouth(m, ids)
    ave = Inst("Model", "AvenueDecor")
    T.base(ave, "AvenueFloor", X0 - 7, end, -T.BASE, T.BASE)
    for n, look, x0, x1 in stretches:
        for a, b in T.runs(x0, x1):
            curbs(ave, look, a, b, n == shut)
            road_lines(ave, look, a, b)
            for k in (-1, 1):
                T.sidewalk(ave, look, a, b, k, ids)
            if n == 4:
                walk_neon(ave, max(a, arch_x(4) + 3), min(b, zone_x0(5) - 3))  # longe dos pilares das entradas
    crossings = [shops.center_x(sid) for sid in SHOPS]
    dashes(ave, crossings)
    lanes(ave, crossings)
    for cx in crossings:  # a faixa de pedestre na porta de cada loja
        T.crosswalk(ave, zone_of(cx), cx, 0.0, 0.0)
    road_life(ave)
    sand(ave, ids.get(ruas.SAND["image"]))
    # os postes (LAMP_X), até a barreira; na Cidade Neon, de neon; nas outras, o poste da zona (ruas.LAMPS)
    neon = ZONE_COLORS[4][1:]
    for side in (1, -1):
        for k, x in enumerate(q for q in lamp_xs(side) if q < BARRIER_X):
            zone = zone_of(x)
            glow = neon[k % len(neon)] if zone == 4 else None
            own, state = ruas.LAMPS.get(zone, {}), RNG.getstate()
            decor.street_lamp(ave, x, side * LAMP_Z, side, neon=glow, glow=(255, 226, 170) if zone == 5 else decor.WARM,
                              pole=own.get("pole", (64, 66, 78)), model=own.get("model"))
            if zone == 6:  # a zona 6 abriu depois: o tom que o poste dela sorteia não muda o das outras
                RNG.setstate(state)
    m.add(ave)
    for street in T.build(ids):  # as travessas, uma por zona (a da zona fechada, só o chão)
        m.add(street)
    # as entradas das zonas abertas, da 2 em diante (placas.py)
    for n in range(2, shut):
        placas.zone_entrance(m, n, arch_x(n))
    wet_puddles(ave)


def asphalt_plate(name, n, a, b, ids, **kw):
    """O asfalto da avenida na zona n, de x = a até b, de sarjeta a sarjeta."""
    hold = Inst("Model", "Hold")
    return travessas.asphalt(hold, name, n, a, b, -travessas.ASPHALT, travessas.ASPHALT, ids, **kw)


def sand(ave, url):
    """A areia que entra no asfalto do Deserto, dos dois lados (ruas.SAND): só com a imagem enviada. Não colide nem é tocada."""
    S = ruas.SAND
    if not url:
        return
    for a, b in travessas.runs(zone_x0(S["zone"]), zone_x0(S["zone"] + 1)):
        for k in (-1, 1):
            strip = box("AreiaBeira", (a + b) / 2, ROAD + S["lift"], k * S["z"], b - a, S["thick"], S["width"], (236, 198, 134),
                        transparency=1, collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
            strip.add(Inst("Texture", "Areia", Face=Token(1), StudsPerTileU=S["tile"], StudsPerTileV=S["width"], Texture=Content(url)))
            ave.add(strip)


def wet_puddles(ave):
    """Poças na pista molhada da Cidade Neon (Task 21), depois de tudo o que a avenida já sorteava: discos finos de vidro (Glass,
    Reflectance, um pouco translúcidos) PUDDLES["lift"] acima da pista, sem colisão, toque nem consulta, entre o tracejado do
    meio e as faixas da borda, fora da frente das faixas de pedestre e do bueiro e sem encostar uma na outra (nenhuma outra
    peça fica ali: sem cintilar)."""
    P = neon_spec.PUDDLES
    x0, x1 = zone_x0(4), zone_x0(5)
    crossings = [shops.center_x(sid) for sid in SHOPS if x0 < shops.center_x(sid) < x1]
    # o que a pista tem: os bueiros e a pintura (cada um pelo círculo em volta dele) e a boca da travessa
    flat = {"RoadManhole": decor.MANHOLE_D / 2, "RoadArrow": 4.3, "RoadPatch": 3.8, "SpeedBump": 2.0}
    marks = [(c.props["CFrame"].p, flat[p.name]) for p in ave.children if p.name in flat for c in p.children if c.name == "Anchor"]
    marks += [(p.props["CFrame"].p, 5.6) for p in ave.children if p.name == "SlowText"]
    placed = []
    for _ in range(400):
        if len(placed) == P["count"]:
            break
        d = RNG.uniform(*P["d"])
        r = d / 2
        x = RNG.uniform(x0 + r + 1, x1 - r - 1)
        z = RNG.choice((-1, 1)) * RNG.uniform(P["z"][0] + r, P["z"][1] - r)
        if any(abs(x - cx) < decor.CROSSWALK_HALF + r + 0.5 for cx in crossings):
            continue
        if any(math.hypot(x - q[0], z - q[2]) < near + r + 0.5 for q, near in marks) or any(abs(x - q) < 2.0 + r for q in travessas.ROADSIDE["bumps"]):
            continue
        if any(abs(x - q) < travessas.MOUTH + r for q, _ in travessas.mouths()) or abs(abs(z) - LANES["z"]) < r + LANES["wide"]:
            continue
        if any(math.hypot(x - px, z - pz) < r + pr + 1.0 for px, pz, pr in placed):
            continue
        placed.append((x, z, r))
        C(ave, "Puddle", x, ROAD + P["lift"] + P["thick"] / 2, z, P["thick"], d, P["color"], "Glass", exact=True, shadow=False,
          transparency=P["alpha"], Reflectance=P["reflect"])


def build_boulevard(pl):
    """Árvores logo depois da calçada, entre os postes (20 studs de cada poste): árvores no Bairro, coqueiros na Praia e
    palmeiras-imperiais no Bairro Nobre. Fora das frentes das lojas e dos pilares dos arcos."""
    m = Inst("Model", "Boulevard")
    z0 = WALK1 + 3.6
    for side, first in ((1, X0 + 40), (-1, X0 + 30)):
        x = first
        while x < BARRIER_X - 6:
            zone = int((x - X0) // ZL) + 1
            near_arch = min(abs(x - zone_x0(n)) for n in range(1, 7)) < 9
            near_shop = any(shops.SIDE[sid] == side and abs(x - shops.footprint(sid)[0]) < shops.footprint(sid)[2] / 2 + 4 for sid in SHOPS)
            if zone in (1, 2, 5) and not near_arch and not near_shop:
                z = side * z0
                if zone == 2:
                    decor.palm(m, x, z, FLOOR, RNG.uniform(1.0, 1.2), lean=RNG.choice((80, 100)) if side > 0 else RNG.choice((260, 280)))
                elif zone == 5:
                    props.royal_palm(m, x, z, FLOOR, RNG.uniform(1.0, 1.12))
                else:
                    decor.tree(m, x, z, FLOOR, RNG.uniform(1.0, 1.2), "round")
                pl.reserve_crown(x, z, 8, 8)
            x += 40
    return m


STREET = {  # cor de cada zona: lixeira, teto do ponto de ônibus, propaganda do ponto (neon na Cidade Neon) e floreira
    1: dict(bin=(60, 140, 90), roof=(46, 160, 200), ad=(255, 200, 61), box=(190, 184, 176)),
    2: dict(bin=(46, 190, 200), roof=(255, 111, 181), ad=(46, 214, 200), box=(240, 235, 225)),
    3: dict(bin=(220, 120, 50), roof=(190, 100, 70), ad=(255, 200, 61), box=(200, 110, 80)),
    4: dict(bin=(120, 70, 200), roof=(40, 40, 56), ad=(255, 111, 181), box=(60, 60, 76), neon=True),
    5: dict(bin=(40, 90, 50), roof=(255, 200, 61), ad=(255, 255, 255), box=(240, 238, 232)),
    6: dict(bin=(88, 176, 104)),
}


def lamp_xs(side):
    """x de cada poste da avenida do lado `side` (LAMP_X)."""
    return LAMP_X[side]


def crossing_corners():
    """Task 32: o semáforo e a placa de rua de cada lado de cada faixa de pedestre (street.CROSSING), [(tipo, x, lado, fase)]:
    "light" na linha dos postes, depois da faixa para quem anda daquele lado (o trânsito anda pela direita: do lado +Z para +X),
    com a fase (o atributo Traffic, a mesma nos dois da faixa: numa faixa no meio da quadra os carros dos dois sentidos param
    juntos para o pedestre atravessar); "sign" na beira de fora da calçada, na esquina de antes.
    Do lado da loja, os dois ficam longe da folha da porta da frente girando para fora."""
    K = street_spec.CROSSING
    out = []
    for sid in SHOPS:
        cx, shop_side = shops.center_x(sid), shops.SIDE[sid]
        for side in (1, -1):
            own = side == shop_side
            out.append(("light", cx + side * (K["shop_light"] if own else K["near"]), side, K["phase"]))
            out.append(("sign", cx - side * (K["shop_sign"] if own else K["near"]), side, None))
    return out


def bairro_slots(x0):
    """Task 32: o meio de cada lugar das fileiras de casinhas do Bairro (street.HOUSES), na ordem em que o biome_bairro tenta:
    [(fileira, x)]; a fileira 1 (a do meio) fica meio passo para o lado, e a ruazinha dela passa no meio das da frente."""
    H = street_spec.HOUSES
    out = []
    for k in range(len(H["rows"])):
        x = x0 + H["first"] + (k % 2) * H["pitch"] / 2
        while x < x0 + ZL:
            out.append((k, x))
            x += H["pitch"]
    return out


def street_plan(pl):
    """Onde fica cada coisa da calçada (Task 25), zonas 1 a 5 (a da 6 tem lugar por conta: financeiro.STREET), na planta de antes (não sorteia nem desenha): bancos, lixeiras, floreiras e
    hidrante, ponto de ônibus e banca de jornal, a placa de rua com o nome da rua da zona e, no Bairro Nobre, a balaustrada. Nada na frente das
    lojas, das faixas de pedestre e dos arcos.
    Task 32: nas esquinas de cada faixa, o semáforo e a placa de rua de cada lado (crossing_corners). No Bairro, os móveis pequenos e a banca
    ficam fora da boca de cada ruazinha das casinhas (bairro_slots); o ponto de ônibus, que não cabe entre duas, tapa uma. Cada móvel fica
    marcado no Placer (pl.sidewalk): a ruazinha não sai atrás dele.
    Devolve [(peça, zona, lado, x, extra)] na ordem em que o build_street desenha."""
    out = []
    for n in range(1, 6):
        x0 = zone_x0(n)
        bus_side = 1 if n % 2 else -1
        for side in (-1, 1):
            busy = [(x - 2.0, x + 2.0) for x in lamp_xs(side) if x0 - 5 < x < x0 + ZL + 5]
            busy += [(x0 - 8, x0 + 8), (x0 + ZL - 8, x0 + ZL + 8)]  # pilares dos arcos
            for sid in SHOPS:
                cx = shops.center_x(sid)
                if shops.SIDE[sid] == side:
                    fx, _, fw, _ = shops.footprint(sid)
                    busy.append((fx - fw / 2 - 2, fx + fw / 2 + 2))
                busy.append((cx - decor.CROSSWALK_HALF - 2, cx + decor.CROSSWALK_HALF + 2))  # a faixa de pedestre chega dos dois lados
            # Task 32: o semáforo e a placa das esquinas (fixos) e, no Bairro, a boca das ruazinhas das casinhas
            corners = [c for c in crossing_corners() if c[2] == side and x0 < c[1] < x0 + ZL]
            for kind, x, _, _ in corners:
                half = street_spec.TRAFFIC["base"][0] / 2 if kind == "light" else street_spec.SIGN["board"][0] / 2
                busy.append((x - half - 0.6, x + half + 0.6))
                if kind == "sign":
                    pl.sidewalk.append((side, x - half, x + half))
            mouth = street_spec.PATH["width"] / 2 + 0.3
            mouths = [(x - mouth, x + mouth) for _, x in bairro_slots(x0)] if n == 1 else []

            def put(w, pref, z=None, mouths_ok=False):
                """x livre na calçada (perto de pref) para um móvel de largura w; marca como ocupado (e no pl.sidewalk). Fora da
                boca das ruazinhas do Bairro, a não ser com mouths_ok."""
                for off in [0] + [k * sgn for k in range(2, 70, 2) for sgn in (1, -1)]:
                    x = pref + off
                    if not (x0 + 6 < x < x0 + ZL - 6):
                        continue
                    a, b = x - w / 2 - 0.6, x + w / 2 + 0.6
                    if all(b <= c0 or a >= c1 for c0, c1 in busy + ([] if mouths_ok else mouths)):
                        if z is not None and not pl.free(x, z[0], z[1], z[2], 0.3):
                            continue
                        busy.append((a, b))
                        pl.sidewalk.append((side, x - w / 2, x + w / 2))
                        return x
                return None

            shift = 0 if side > 0 else 17
            # ponto de ônibus (um por zona, lados alternados) ou banca de jornal (zonas 1 e 4, do outro lado)
            if side == bus_side:
                x = put(11, x0 + 60 + shift, (side * 26.1, 11, 4.4), mouths_ok=True)
                if x is not None:
                    pl.reserve(x, side * 26.1, 11, 4.4)
                    out.append(("bus_stop", n, side, x, None))
            elif n in (1, 4):
                x = put(6.4, x0 + 130 + shift, (side * 26.4, 6.4, 5))
                if x is not None:
                    pl.reserve(x, side * 26.4, 6.4, 5)
                    out.append(("newsstand", n, side, x, None))
            wanted = [("bench", 4.4, x0 + 48 + shift), ("bench", 4.4, x0 + 152 + shift), ("bin", 1.3, x0 + 33 + shift), ("bin", 1.3, x0 + 118 + shift)]
            wanted += [("planter", 3.2, x0 + 84 + shift), ("planter", 3.2, x0 + 176 - shift)] if n != 5 else []
            wanted += [("hydrant", 0.9, x0 + 100 + shift)]
            wanted += [("sign", street_spec.SIGN["board"][0], x0 + 14)] if side > 0 else []  # a placa da entrada da zona
            for kind, w, pref in wanted:
                x = put(w, pref)
                if x is not None:
                    out.append((kind, n, side, x, None))
            out += [("light" if kind == "light" else "corner", n, side, x, phase) for kind, x, _, phase in corners]
            if n == 5:  # balaustrada logo depois da calçada, em trechos (com passagens), fora da frente da loja
                a = x0 + 9
                while a < x0 + ZL - 12:
                    b = min(a + 22, x0 + ZL - 9)
                    clear = all(b + 0.5 <= c0 or a - 0.5 >= c1 for c0, c1 in busy if c1 - c0 > 8)
                    if clear and b - a > 6:
                        out.append(("balustrade", n, side, a, b))
                    a = b + 6
        if n == 4:  # os varais de lâmpada saíram (dono, 27/12: "tirar aquelas luz que estao nos postes"): só gastam o sorteio deles
            out.append(("strings", n, 0, x0, None))
    return out


def neon_strings(m, n):
    """Os varais de neon da Cidade Neon cruzando a pista em zigue-zague, de poste a poste: cada poste do lado +Z ao vizinho de antes do lado -Z e,
    um sim, um não, ao de depois também."""
    x0, cols, top = zone_x0(n), ZONE_COLORS[4][1:] + [(255, 200, 61)], SIDEWALK + 12.9
    right, left = ([x for x in lamp_xs(side) if x0 < x < x0 + ZL] for side in (1, -1))
    for i, xa in enumerate(right):
        before, after = [x for x in left if x < xa], [x for x in left if x > xa and i % 2 == 0]
        if before:
            props.string_lights(m, (xa, top, LAMP_Z), (before[-1], top, -LAMP_Z), cols)
        if after:
            props.string_lights(m, (xa, top, LAMP_Z), (after[0], top, -LAMP_Z), cols[::-1], sag=2.6, bulbs=9)


def build_street(plan):
    """Vida na calçada (Task 25), do street_plan, na planta de agora: os móveis ficam na faixa de serviço, junto do meio-fio (os bancos de costas
    para a pista, a lixeira encostada na beira), e a faixa de andar fica livre; o ponto de ônibus e a banca, logo depois da calçada. Na Cidade
    Neon, os varais de neon por cima da pista (neon_strings). O que a rua da zona trocou (ruas.OUT) sorteia o mesmo e não aparece."""
    import hideouts  # as zonas com esconderijo: lá a lixeira é a de se esconder, maior (hideouts importa world)
    m = Inst("Model", "StreetLife")
    for kind, n, side, x, extra in plan:
        th, back = STREET[n], 0 if side > 0 else 180
        x = estica.X(x)

        def piece(helper):
            return decor.skipped(helper) if kind in ruas.OUT.get(n, ()) else helper

        if kind == "bus_stop":
            props.bus_stop(m, x, side * (WALK1 + 1.95), back, FLOOR, th["roof"], th["ad"], th.get("neon", False))
        elif kind == "newsstand":
            props.newsstand(m, x, side * (WALK1 + 2.35), back, FLOOR, color=(46, 120, 90) if n == 1 else (60, 50, 110))
        elif kind == "bench":
            paint = dict(zip(("wood", "metal"), ruas.BENCH[n])) if n in ruas.BENCH else {}
            props.street_bench(m, x, side * (WALK0 + 1.2), back, **paint)
        elif kind == "bin":
            bs = props.BIN_HIDE if n in hideouts.ZONES else props.BIN_SCALE
            piece(props.bin_)(m, x, side * (WALK0 + 0.1 + props.BIN_R * bs), color=th["bin"], s=bs)
        elif kind == "planter":
            flw = [(255, 111, 181), (255, 200, 61)] if n == 3 else None
            piece(props.planter)(m, x, side * LAMP_Z, 0, box=th["box"], leaf=(90, 150, 80) if n == 3 else None, flowers_=flw)
        elif kind == "hydrant":
            piece(props.hydrant)(m, x, side * (WALK0 + 1.1))
        elif kind == "light":
            props.traffic_light(m, x, side * LAMP_Z, side, extra)
        elif kind in ("sign", "corner"):
            props.street_sign(m, x, side * street_spec.SIGN_Z, street_spec.STREETS[n], ry=back if kind == "corner" else 0)
        elif kind == "balustrade":
            piece(props.balustrade)(m, x, estica.X(extra), side * (WALK1 + 0.45), FLOOR)
        else:
            neon_strings(Inst("Model", "Fora"), n)
    financeiro.street(m)  # a calçada da zona 6, com lugar por conta
    return m


def build_plot(i, ang):
    R = MAP["PlotRadius"]
    th = math.radians(ang)
    cx, cz = round(R * math.cos(th), 3), round(R * math.sin(th), 3)
    ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th)))
    L = frame(cx, cz, ry)  # eixos locais (X: tangente, Z: frente) no mundo

    def Bx(parent, name, u, y, w, su, sy, sw, color, mat="SmoothPlastic", **kw):
        x, z = L(u, w)
        return D(parent, name, x, y, z, su, sy, sw, color, mat, ry=ry, **kw)

    pw, pd = MAP["PlotWidth"], MAP["PlotDepth"]
    plot = Inst("Model", f"Plot{i}", attributes={"Index": i, "AngleDeg": ang})
    x, z = L(0, 0)
    # o chão da base é terreno (grama); a peça Ground fica só como referência do retângulo (invisível, sem colisão)
    ghost(plot, "Ground", x, TOP - 0.5, z, pw, 1, pd, ry=ry)
    ghost(plot, "Bounds", x, TOP + 20, z, pw, 40, pd, ry=ry)
    # caminho do portão até a casa, pátio da casa e piso da máquina de dinheiro (o Quintal4 desenha por cima)
    Bx(plot, "Walk", 0, TOP + 0.05, 17, 8, 0.1, 36, (205, 198, 186), "Concrete", solid=True, shadow=False)
    Bx(plot, "HousePad", 0, TOP + 0.05, -14, 30, 0.1, 24, (168, 162, 154), "Concrete", solid=True, shadow=False)
    u, w, su, sw = bases.YARD["pads"]["FarmPad"]
    cut = bases.YARD["corner"] * 2  # o piso em blocos tem canto reto: recua para não sobrar fora do desenho redondo
    Bx(plot, "FarmPad", u, TOP + 0.05, w, su - cut, 0.1, sw - cut, (224, 208, 180), "Concrete", solid=True, shadow=False)
    decor.vary((52, 58, 96), RNG)  # (o tapete da esteira saiu daqui: a cor dele continua sorteada, e as de depois não mudam)
    # estacas coloridas nos cantos (cada terreno tem a sua cor)
    flag = bases.COLORS[i - 1]
    for su in (-1, 1):
        for sw in (-1, 1):
            Bx(plot, "Stake", su * 29, TOP + 1.5, sw * 34, 0.8, 3, 0.8, flag, exact=True)
    # linhas pintadas no chão em volta da base, na cor dela (Task 27, spec A.10): a âncora do LinhasBase (cantos redondos) e as
    # faixas em blocos (finas, sem colisão, toque nem consulta, entre o chão de terreno e os pisos da base; cantos retos)
    lines = Inst("Model", "Lines")
    anchor(lines, "LinhasBase", x, OVERLAY, z, ry=ry, colors={"Linha": flag})
    thick = bases.LINES["thick"]
    for u0, u1, w0, w1 in bases.line_strips():
        Bx(lines, "Line", (u0 + u1) / 2, OVERLAY + thick / 2, (w0 + w1) / 2, u1 - u0, thick, w1 - w0, flag, exact=True, shadow=False)
    plot.add(lines)
    yard = Inst("Model", "Yard")
    anchor(yard, "Quintal4", x, TOP, z, ry=ry, colors={"Cor": flag}, alphas=decor.GLASS)
    build_table(yard, L, ry)
    plot.add(yard)
    plot.add(build_stage(L, ry, flag))
    base_path(plot, th, ry)  # o caminho de pedra da praça até a frente do terreno
    # âncoras: Part invisível no centro do terreno, orientada como o terreno (frente = +Z local)
    # a placa (Sign) fica na frente da fachada, em cima da varanda: o telhado do Sobrado não esconde o cartão
    anchors = ghost(plot, "Anchors", x, TOP, z, 1, 0.2, 1, ry=ry)
    for name, (u, y, w) in dict(House=(0, 0, -14), Door=(0, 0, -2), Vault=(0, 1, -14), Farm=(bases.MINT[0], 0, bases.MINT[1]), Gate=(0, 0, 34), Sign=(0, 24, 2), Spawn=(0, 0, 24)).items():
        anchors.add(Inst("Attachment", name, CFrame=CF(u, y, w)))
    # a esteira de velocidade fica do lado de fora, em cima do palco; quem corre (o -X dela) olha reto para o centro da praça (bases.STAGE)
    S = bases.STAGE
    anchors.add(Inst("Attachment", "Treadmill", CFrame=CF.angles(bases.TREADMILL[0], S["top"], bases.TREADMILL[1], 0, math.radians(S["yaw"]), 0)))
    return plot


def build_table(yard, L, ry):
    """A mesa do plano, em peças, até o Quintal4 chegar: o carretel com o mapa em cima. A Hitbox do carretel fica (dá para contornar)."""
    u, w, _ = bases.YARD["table"]
    x, z = L(u, w)
    C(yard, "TableFoot", x, TOP + 1.2, z, 2.4, 2.2, (150, 98, 54), "Wood", exact=True, shadow=False)
    C(yard, "TableTop", x, TOP + 2.55, z, 0.3, 4.8, (196, 138, 82), "Wood", exact=True, shadow=False)
    D(yard, "TableMap", x, TOP + 2.73, z, 3.0, 0.06, 2.1, (240, 226, 190), ry=ry, exact=True, shadow=False)
    hitbox(yard, x, TOP + 1.35, z, 4.6, 2.7, 4.6, round_=True)


def build_stage(L, ry, flag):
    """O palco da esteira (bases.STAGE), do lado de fora do muro, virado para a praça: o disco baixinho de dois degraus que se pisa (as
    duas Hitbox redondas), o aro na cor da base e a fita de luz no degrau. Fica no terreno mesmo sem dono: o PlotBuilder só põe a esteira em
    cima. De noite a luz (na própria Anchor, que fica depois da troca) e a poça na grama acendem o chão em volta."""
    S = bases.STAGE
    x, z = L(*S["at"])
    m = Inst("Model", "Stage")
    C(m, "StageRim", x, TOP + S["step"] / 2, z, S["step"], 2 * S["radius"], flag, exact=True, shadow=False)
    C(m, "StageGlow", x, TOP + (S["top"] - 0.1) / 2, z, S["top"] - 0.1, 2 * S["inner"] + 0.1, (255, 214, 120), "Neon", exact=True, shadow=False)
    C(m, "StageTop", x, TOP + S["top"] / 2, z, S["top"], 2 * S["inner"], (58, 62, 78), "Metal", exact=True, shadow=False)
    # o palco desenhado fica um tapete (0,07) mais baixo que as Hitbox: o tapete e a água das esteiras têm o alto no mesmo plano do tampo, e dois
    # planos iguais piscam na tela; assim eles pousam no palco
    ghost_ = anchor(m, "PalcoEsteira", x, TOP - S["sink"], z, ry=ry, colors={"Cor": flag})
    lamp, pool = S["light"], S["pool"]
    ghost_.add(decor.light(Inst("Attachment", "NightSpot", CFrame=CF(0, lamp["y"], 0)), lamp["color"], lamp["range"], lamp["brightness"], night=True))
    url = ASSET_IDS.get(ruas.POOL["image"])
    if url:
        size = pool["size"]
        p = box("StagePool", x, TOP + pool["y"], z, size, 0.02, size, (255, 255, 255), ry=ry, transparency=1, collide=False,
                CanTouch=False, CanQuery=False, CastShadow=False)
        image = Inst("ImageLabel", "Luz", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Image=Content(url),
                     ImageColor3=Color.rgb(*lamp["color"]), ImageTransparency=1 - pool["alpha"])
        p.add(Inst("SurfaceGui", "Gui", Face=Token(1), SizingMode=Token(1), PixelsPerStud=ruas.POOL["pps"], LightInfluence=0.0,
                   AutoLocalize=False, Enabled=False, MaxDistance=ruas.POOL["distance"], attributes={"NightPool": True}, children=[image]))
        m.add(p)
    for size, top in ((S["radius"], S["step"]), (S["inner"], S["top"])):
        hitbox(m, x, TOP + top / 2, z, 2 * size, top, 2 * size, ry=ry, round_=True)
    return m


def forget(inst):
    """Tira das contas do build (BOXES, ANCHORS e os pedaços do gramado) uma peça já sorteada que sai do mapa, com tudo que está dentro dela."""
    at = inst.props.get("CFrame")
    if at is not None:
        k = next(k for k, b in enumerate(BOXES) if b[0] == inst.name and all(abs(p - q) < 1e-6 for p, q in zip(b[1], at.p)))
        del BOXES[k]
        lawn.PIECES[:] = [(a - (a > k), b - (b > k)) for a, b in lawn.PIECES]
        if inst.name == "Anchor":
            ANCHORS.remove(next(a for a in ANCHORS if all(abs(p - q) < 1e-6 for p, q in zip(a[1], at.p))))
    for child in inst.children:
        forget(child)


# o gramado limpo em volta da praça e das bases (dono, 25/12: "tirar uns arbusto e aquelas flores que ficam poluindo ali"): até este raio, atrás da
# cerca viva das bases, não fica flor, tufo, arbusto, toco nem pedra solta. As árvores, os postes e os bancos ficam
CLEAN = dict(radius=MAP["PlotRadius"] + MAP["PlotDepth"] / 2 + 10, names=("Flowers", "LawnTuft", "Bush", "LawnStump", "Rock"))


def clear_lawn(deco):
    """Tira o miúdo solto do gramado (CLEAN) depois de todo sorteio: o resto do mapa fica onde estava."""
    for prop in [p for p in deco.children if p.cls == "Model" and p.name in CLEAN["names"]]:
        if math.hypot(*small_shops._spot_of(prop)) < CLEAN["radius"]:
            forget(prop)
            deco.children.remove(prop)
    lawn.PIECES[:] = [(a, b) for a, b in lawn.PIECES if b > a]


def clear_stages(deco):
    """Tira do gramado das bases o que o sorteio pôs embaixo dos palcos da esteira (bases.STAGE): flores, tufos, arbustos; e o que é alto
    na linha de cada um até a praça (quem corre vê a fonte e a árvore). O sorteio já aconteceu, então o resto do mapa fica onde estava; as
    contas do build (BOXES, ANCHORS e os pedaços do gramado) acompanham."""
    S = bases.STAGE
    spots = []
    for ang in MAP["PlotAngles"]:
        th = math.radians(ang)
        ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th)))
        spots.append(frame(MAP["PlotRadius"] * math.cos(th), MAP["PlotRadius"] * math.sin(th), ry)(*S["at"]))

    def in_sight(x, z, sx, sz):
        """a distância de (x, z) até a linha reta do palco à beira da praça"""
        d = math.hypot(sx, sz)
        k = min(max(1 - (x * sx + z * sz) / d ** 2, 0), 1 - MAP["PlazaRadius"] / d)
        return math.hypot(x - sx * (1 - k), z - sz * (1 - k))

    tall = {"Bush": 1.6, "LawnTuft": 2.5, "LawnStump": 1.9, "Rock": 1.5}  # o raio de cada um
    for prop in [p for p in deco.children if p.cls == "Model" and p.name in ("Flowers", *tall)]:
        x, z = small_shops._spot_of(prop)
        if any(math.hypot(x - sx, z - sz) < S["radius"] + S["clear"]
               or prop.name in tall and in_sight(x, z, sx, sz) < S["sight"] + tall[prop.name] for sx, sz in spots):
            forget(prop)
            deco.children.remove(prop)
    lawn.PIECES[:] = [(a, b) for a, b in lawn.PIECES if b > a]


def clear_towers(deco):
    """Tira do gramado de trás das bases o que ficaria dentro do prédio que cresce com o nível (bases.TOWER; Shared/LevelBook.Tower). A cerca viva
    fica: o prédio nasce em volta dela. O sorteio já aconteceu, então o resto do mapa fica onde estava."""
    T = bases.TOWER
    spots = [(MAP["PlotRadius"] * math.cos(math.radians(a)), MAP["PlotRadius"] * math.sin(math.radians(a)), math.radians(a)) for a in MAP["PlotAngles"]]
    for prop in [p for p in deco.children if p.cls == "Model" and p.name in T["room"]]:
        x, z = small_shops._spot_of(prop)
        room = T["room"][prop.name]
        for px, pz, a in spots:
            back = (x - px) * math.cos(a) + (z - pz) * math.sin(a)  # quanto atrás do centro do terreno
            side = -(x - px) * math.sin(a) + (z - pz) * math.cos(a)
            if T["from"] - room < back < T["to"] + room and abs(side) < T["half"] + room:
                forget(prop)
                deco.children.remove(prop)
                break
    lawn.PIECES[:] = [(a, b) for a, b in lawn.PIECES if b > a]


# ------------------------------------------------------------------ em volta das bases (lado oeste)

# Onde ficavam os dois lagos do lado da praça (x, z, tamanho em x, tamanho em z), que saíram na Task 19b (pedido do dono:
# "esse lago aqui tem que tirar, essas pedras"): o gramado deles fica livre (nem árvore nem enfeite, como em volta dos
# lagos), e o sorteio do resto do mapa fica igual (gone_ponds).
PLAZA_LAWNS = [(22, -80, 20, 16), (22, 80, 20, 16)]


def gone_ponds(ko):
    """Sorteia o que os dois lagos do lado da praça sorteavam (as pedras da beira, as vitórias-régias e os juncos), sem pôr
    nada, e reserva o gramado deles em `ko`: o mapa é semeado, e o resto dele fica onde estava. Uma pedra da beira sorteava o
    lugar, o tamanho, o giro, os dois lados e a cor (a do lado da avenida, que ficava com os juncos, só o lugar); uma
    vitória-régia o lugar, o tamanho e a cor; um junco a cor."""
    for x, z, sx, sz in PLAZA_LAWNS:
        for k in range(10):
            d = (k + RNG.uniform(0.2, 0.8)) / 10 * (2 * (sx + sz))
            if not sx <= d < sx + sz:
                for _ in range(5):
                    RNG.random()
        for _ in range(5 * 4 + 5):
            RNG.random()
        ko.circle(x, z, math.hypot(sx, sz) / 2 + 2.5)


def build_bases_decor(m):
    """Cerca viva e árvores atrás da meia-lua, canteiro e caixa de correio na frente de cada terreno,
    postes de jardim nos caminhos, manchas de grama, flores e arbustos (nada dentro dos 60 x 70)."""
    deco = Inst("Model", "BasesDecor")
    R, pw, pd = MAP["PlotRadius"], MAP["PlotWidth"], MAP["PlotDepth"]
    ko = Keepout()
    ko.circle(0, 0, MAP["PlazaRadius"] + 2)
    ko.rect(X0 - 1, 0, 0, 8, 30)  # boca da avenida
    for ang in MAP["PlotAngles"]:
        th = math.radians(ang)
        ko.rect(R * math.cos(th), R * math.sin(th), ang, pd / 2 + 2, pw / 2 + 2)
        mid = (MAP["PlazaRadius"] + R - pd / 2) / 2
        ko.rect(mid * math.cos(th), mid * math.sin(th), ang, (R - pd / 2 - MAP["PlazaRadius"]) / 2 + 1, 6.5)
    # cerca viva em anel atrás das bases (segmentos de 15 graus, alturas alternadas)
    rh = R + pd / 2 + 6
    for k, a in enumerate(range(75, 285, 15)):
        r = math.radians(a + 7.5)
        seg = 2 * rh * math.sin(math.radians(7.5)) + 0.6
        hgt = 3.2 + 0.3 * (k % 2)
        y0 = FLOOR - 0.1 * (k % 2)
        decor.hedge(deco, rh * math.cos(r), rh * math.sin(r), seg, 2.6, hgt, ry=-(a + 7.5) + 90, y0=y0, color=(45, 120, 60))
    ko.ring(rh - 2, rh + 2, 70, 290)
    # árvores grandes nos vãos entre as bases (no fundo) e atrás da cerca viva
    for a in range(105, 256, 30):
        r = math.radians(a)
        x, z = (R + 26) * math.cos(r), (R + 26) * math.sin(r)
        decor.tree(deco, x, z, FLOOR, RNG.uniform(1.4, 1.8), RNG.choice(("round", "block")))
        ko.circle(x, z, 6)
    for _ in range(22):
        s = ko.spot(-256, 40, -256, 256, 4.5, pred=lambda x, z: math.hypot(x, z) > rh + 5)
        if s:
            decor.tree(deco, *s, FLOOR, RNG.uniform(1.2, 1.9), RNG.choice(("round", "round", "block", "pine")))
    # na frente de cada terreno: a caixa de correio, fora dos 60 x 70 e fora do caminho (os dois canteiros de antes só sorteiam)
    for i, ang in enumerate(MAP["PlotAngles"], 1):
        th = math.radians(ang)
        ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th)))
        L = frame(R * math.cos(th), R * math.sin(th), ry)
        for k in (-1, 1):
            x, z = L(k * 15, pd / 2 + 3.2)
            drawn_and_dropped(lambda: decor.flowerbed(Inst("Model", "Out"), x, z, 10, 2.8, ry=ry))  # sem canteiro no pé do muro (a praça limpa, 25/12)
            ko.circle(x, z, 5.5)
        x, z = L(6.6, pd / 2 + 2.4)
        decor.mailbox(deco, x, z, ry, color=bases.COLORS[i - 1])
        ko.circle(x, z, 1.5)
        # os postes de jardim do caminho das bases saíram (dono, 29/12: "tira isso aqui", "de todas as bases"); só sorteiam, e o lugar deles fica livre
        for j, rr in enumerate((62, 88, 114)):
            off = 7.2 * (1 if j % 2 == 0 else -1)
            lx, lz = rr * math.cos(th) - off * math.sin(th), rr * math.sin(th) + off * math.cos(th)
            drawn_and_dropped(lambda: decor.garden_lamp(Inst("Model", "Out"), lx, lz, FLOOR, h=6.5, lit=j != 1))
            ko.circle(lx, lz, 1.5)
    # os dois lagos do lado da praça saíram (Task 19b): o gramado deles fica livre e o sorteio do resto continua igual
    gone_ponds(ko)
    # mais vida perto da praça, entre os caminhos: bancos de frente para o caminho, arvorezinhas, arbustos e flores
    inner = lambda x, z: 52 < math.hypot(x, z) < 124  # noqa: E731
    for ang in MAP["PlotAngles"]:
        th = math.radians(ang)
        side = 1 if ang % 60 == 0 else -1
        bx, bz = 96 * math.cos(th) - side * 9.2 * math.sin(th), 96 * math.sin(th) + side * 9.2 * math.cos(th)
        if ko.free(bx, bz, 3):
            ry = math.degrees(math.atan2(-math.cos(th), -math.sin(th))) + (90 if side > 0 else -90)
            decor.bench(deco, bx, bz, ry)
            ko.circle(bx, bz, 3)
    for _ in range(9):
        s = ko.spot(-150, 36, -150, 150, 3.2, pred=inner)
        if s:
            decor.tree(deco, *s, FLOOR, RNG.uniform(0.75, 0.88), RNG.choice(("round", "block")))
    # (Task 19b: as flores daqui e os arbustos de fora são modelos do Blender; a Task 19c pôs de volta todos, com o orçamento
    # de triângulos por vista da R-A16)
    for _ in range(14):
        s = ko.spot(-150, 36, -150, 150, 1.6, pred=inner)
        if s:
            decor.bush(deco, *s, FLOOR, RNG.uniform(1.8, 2.8))
    for _ in range(30):
        s = ko.spot(-150, 36, -150, 150, 1.3, pred=inner)
        if s:
            decor.flowers(deco, *s, FLOOR, 3)
    # arbustos, flores e pedras
    for _ in range(26):
        s = ko.spot(-250, 38, -250, 250, 1.8)
        if s:
            decor.bush(deco, *s, FLOOR, RNG.uniform(2.0, 3.2))
    for _ in range(42):
        s = ko.spot(-250, 38, -250, 250, 1.4)
        if s:
            decor.flowers(deco, *s, FLOOR, 3)
    for _ in range(10):
        s = ko.spot(-250, 38, -250, 250, 2.2)
        if s:
            decor.rock(deco, *s, RNG.uniform(1.4, 2.6), FLOOR)
    # o gramado com mais vida (parte E, Task 2; lawn.py): árvores altas e floridas, tufos de flores e tocos nos vãos, com a semente
    # própria dele (os sorteios de cima não mudam)
    lawn.scatter(deco, "bases", lawn.SITE_BOUNDS["bases"], ko.free, ko.circle)
    clear_lawn(deco)  # o gramado limpo e o lugar dos palcos da esteira, depois de todo sorteio
    clear_stages(deco)
    clear_towers(deco)
    m.add(deco)


def build_zone_parts(zones):
    """As caixas fantasmas de Workspace.Zones (a zona de quem está nelas: ZoneLight, Pedestrians, o passo 1 do Tutorial):
    o trecho da avenida da zona em X, de 0 a 60 em Y e, em Z, de muro a muro (Task 32: EDGE, o Config.Terrain.Edge.Side; com
    a largura da zona, ZoneWidth, o que ficava a mais de 120 da pista, como os marcos do Bairro, contava como a praça)."""
    for n in range(1, MAP["ZoneCount"] + 1):
        x0 = zone_x0(n)
        z = ghost(zones, f"Zone{n}", x0 + ZL / 2, 30, 0, ZL, 60, 2 * EDGE)
        z.attributes["Zone"] = n


def build_edges(m):
    """Muros invisíveis no limite do mundo e a barreira sólida no fim da última zona aberta (os enfeites dela não colidem)."""
    west, east = ground.WEST, X0 + MAP["AvenueLength"] + 55
    mid, long = (west + east) / 2, east - west + 2
    # os do norte e do sul, em dois pedaços: uma peça do Roblox vai só até 2.048 studs (LONGEST), e o que passa ficaria sem muro
    walls = [
        ("EdgeN", (mid - long / 4, 40, -EDGE), (long / 2, 80, 2)), ("EdgeN2", (mid + long / 4, 40, -EDGE), (long / 2, 80, 2)),
        ("EdgeS", (mid - long / 4, 40, EDGE), (long / 2, 80, 2)), ("EdgeS2", (mid + long / 4, 40, EDGE), (long / 2, 80, 2)),
        ("EdgeW", (west, 40, 0), (2, 80, 2 * EDGE)), ("EdgeE", (east, 40, 0), (2, 80, 2 * EDGE)),
    ]
    for name, (cx, cy, cz), (sx, sy, sz) in walls:
        wall(m, name, cx, cy, cz, sx, sy, sz)
    # barreira: vai de um muro ao outro, 14 de altura
    bx = BARRIER_X
    m.add(box("Barrier", bx, 7, 0, 2, 14, 2 * EDGE, (150, 150, 158), "Concrete"))
    # a tábua branca de um lado ao outro, com as listras vermelhas um fio à frente
    D(m, "BarrierStripe", bx - 1.2, 3.2, 0, 0.3, 2.4, 144, (250, 250, 250), exact=True, shadow=False)
    for k in range(18):
        D(m, "BarrierStripe", bx - 1.25, 3.2, -68 + k * 8, 0.3, 2.3, 4, (230, 60, 50), exact=True, shadow=False)
    # Task 33 (revisão): a barreira é o tapume que o jogador vê da pista: as artes das zonas fechadas (7 e 8, da esquerda para a
    # direita de quem olha da pista) lado a lado embaixo do tapume, viradas para a zona aberta (ry 90)
    arts = Inst("Model", "BarrierArt")
    for x, y, z, w, h, zone in obras.barrier_art(bx):
        art_board(arts, x, y, z, w, h, obras.BARRIER_ART["depth"], 90, zone)
    m.add(arts)
    placas.hoarding(m, bx)  # o tapume NOVAS ZONAS, na frente da barreira (#91)
    # cones na frente da barreira (enfeite: não colidem)
    obra = Inst("Model", "BarrierCones")
    for k in range(-4, 5):
        cone(obra, bx - 5, k * 5.6, ROAD - 0.03)  # o pé entra um pouco na pista (as faixas pintadas ficam dentro dele)
    for k in (-1, 1):
        barrier_board(obra, bx - 8, k * (travessas.SPLIT + WALK1) / 2, SIDEWALK)
    m.add(obra)


# ------------------------------------------------------------------ tirolesa e escadas (Task 28)

CABLE = (52, 56, 70)  # o cabo de aço escuro
LADDER_WOOD = (226, 182, 124)  # a madeira clara da escada de mão (a do modelo Escada)


def _truss(parent, x, y, z, length, ry):
    """A TrussPart invisível de 2 x `length` x 2 (o Roblox só deixa esse corte) em pé, com o centro em (x, y, z): só ela colide
    (o jogador sobe por ela); sem toque, na consulta (a linha de visão e o raycast de quem sobe a enxergam)."""
    p = part("Truss", (zipline.TRUSS, length, zipline.TRUSS), CF.angles(x, y, z, 0, math.radians(ry), 0), (255, 255, 255),
             cls="TrussPart", transparency=1, CanTouch=False, CastShadow=False)
    parent.add(p)
    return p


def _tilted_hitbox(parent, x, y, z, size, ry, tilt):
    """Hitbox invisível girada ry graus em Y e depois tilt graus no X dela (a água do telhado: CFrame.Angles(0, ry, 0) *
    CFrame.Angles(tilt, 0, 0))."""
    a, b = math.radians(ry), math.radians(tilt)
    c, s, ct, st = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    r = (c, s * st, s * ct, 0.0, ct, -st, -s, c * st, c * ct)
    p = part("Hitbox", size, CF(x, y, z, r), (255, 255, 255), transparency=1, CanTouch=False)
    parent.add(p)
    return p


def build_zipline(m, pl):
    """A tirolesa (Task 28, spec A.9 item 4; medidas em zipline.py, modelos em art/blender/Tirolesa.py), do topo do morro do
    Bairro (o Config.Terrain.Mound, o único morro dentro dos muros) até a areia seca da Praia. Nada sorteia: o resto do mapa
    fica igual. O Model Tirolesa (atributo Zipline = true) tem:
      TorreAlta    a âncora TorreTirolesa no topo do morro, de frente para o cabo, com as Hitboxes de zipline.tower_solids (as
                   pernas, o deck e o guarda-corpo) e a TrussPart Truss atrás, do topo do morro até o deck (sobe-se por ela);
                   os blocos (quando o modelo não chega) não colidem
      TorreBaixa   a âncora TorreTirolesaBaixa na areia, com os 2 postes (Hitboxes)
      Cabo         o cabo (cilindro fino, não colide) da garra do pórtico até a trave da torre baixa
      Start, Stop, Landing, Launch  as peças fantasmas que o servidor (Game/Zipline) lê: a roldana no começo e onde ela para,
                   o pé na areia e o prompt "Descer" (ZiplinePrompt, apertar E, sem segurar) em cima do deck
    Reserva no Placer o morro e a chegada (o que vier depois não pisa neles)."""
    c = zipline.cable()
    T = zipline.TOWER
    hold = Inst("Model", "Tirolesa", attributes={"Zipline": True})
    # a torre alta: os blocos (4 pernas, o deck, os guarda-corpos, o pórtico e a escada de trás), a âncora e as Hitboxes
    x, y0, z, ry = c["top"]
    L = frame(x, z, ry)
    top = Inst("Model", "TorreAlta")
    wood, dark = (204, 150, 96), (150, 100, 62)
    for kx in (-1, 1):
        for kz in (-1, 1):
            h = (T["gantry"] if kz < 0 else T["canopy"]) - 0.05  # (o topo 0,05 abaixo da viga e da cobertura: sem cintilar)
            u, w = L(kx * T["leg"], kz * T["leg"])
            D(top, "TowerPost", u, y0 + h / 2, w, 0.8, h, 0.8, dark, "Wood", ry, exact=True)
    u, w = L(0, 0)
    D(top, "TowerDeck", u, y0 + T["deck"] - T["thick"] / 2, w, 2 * T["half"], T["thick"], 2 * T["half"], wood, "WoodPlanks", ry,
      exact=True)
    for kx in (-1, 1):
        u, w = L(kx * (T["half"] - 0.15), 0)
        D(top, "TowerRail", u, y0 + T["deck"] + T["rail"] - 0.15, w, 0.3, 0.3, 2 * T["half"], (232, 56, 60), "SmoothPlastic", ry,
          exact=True)
    u, w = L(0, -T["leg"])
    D(top, "TowerBeam", u, y0 + T["gantry"] - T["beam"] / 2, w, 2 * T["leg"] + 1.0, T["beam"], 0.9, (255, 204, 40),
      "SmoothPlastic", ry, exact=True)
    u, w = L(0, T["leg"] - 0.5)
    D(top, "TowerRoof", u, y0 + T["canopy"] + 0.15, w, 2 * T["leg"] + 1.6, 0.3, 5.0, (232, 56, 60), "Fabric", ry, exact=True)
    tx, ty, tz, tl = zipline.tower_truss()
    for k in (-1, 1):
        u, w = L(tx + k * zipline.LADDER["rail_x"], tz + zipline.TRUSS / 2 - 0.2)
        D(top, "TowerLadder", u, y0 + (T["deck"] + zipline.LADDER["up"]) / 2, w, 0.28, T["deck"] + zipline.LADDER["up"], 0.22,
          LADDER_WOOD, "Wood", ry, exact=True)
    anchor(top, "TorreTirolesa", x, y0, z, ry=ry)
    top.attributes["CullSize"] = zipline.CULL_SIZE
    hitboxes(top, zipline.tower_solids(), x, y0, z, ry)
    hold.add(top)
    u, w = L(tx, tz)
    _truss(hold, u, y0 + ty, w, tl, ry)
    # a torre baixa: os 2 postes e a trave em blocos, a âncora e os postes (Hitboxes)
    bx, by0, bz, bry = c["low"]
    Lb = frame(bx, bz, bry)
    low = Inst("Model", "TorreBaixa")
    W = zipline.LOW
    for k in (-1, 1):
        u, w = Lb(k * W["post"], 0)
        D(low, "LowPost", u, by0 + (W["top"] - 0.05) / 2, w, 0.8, W["top"] - 0.05, 0.8, dark, "Wood", bry, exact=True)
    u, w = Lb(0, 0)
    D(low, "LowBeam", u, by0 + W["top"] - W["beam"] / 2, w, 2 * W["post"] + 1.0, W["beam"], 0.9, (255, 204, 40),
      "SmoothPlastic", bry, exact=True)
    anchor(low, "TorreTirolesaBaixa", bx, by0, bz, ry=bry)
    low.attributes["CullSize"] = zipline.CULL_SIZE
    hitboxes(low, zipline.low_solids(), bx, by0, bz, bry)
    hold.add(low)
    # o cabo e os pontos do servidor
    decor.rod(hold, "Cabo", c["start"], c["end"], 0.4, CABLE, "Metal", exact=True, shadow=False)
    for name in ("start", "stop", "landing"):
        ghost(hold, name.capitalize(), *c[name], 0.4, 0.4, 0.4)
    launch = ghost(hold, "Launch", *c["launch"], 1.0, 1.0, 1.0, ry=ry)
    launch.add(Inst("ProximityPrompt", "ZiplinePrompt", ActionText="Descer", ObjectText="Tirolesa", MaxActivationDistance=8.0,
                    HoldDuration=0.0, RequiresLineOfSight=False,
                    attributes={"ActionKey": "PROMPT_ZIPLINE", "ObjectKey": "PROMPT_TIROLESA"}))
    m.add(hold)
    r = zipline.MOUND["tiers"][0][0]
    pl.reserve(zipline.MOUND["x"], zipline.MOUND["z"], 2 * r, 2 * r)
    pl.reserve(c["landing"][0], c["landing"][2], 8, 8)
    return hold


def _ladder_candidates(m):
    """[(tipo, Model da zona, Model do prédio, modelo, escala, x, z, giro)] das casinhas (House) e dos prédios de neon
    (NeonTower) já postos nas zonas, na ordem do mapa."""
    out = []
    for zone in m.children:
        if zone.cls != "Model" or not zone.name.startswith("Zone"):
            continue
        for b in zone.children:
            if b.cls == "Model" and b.name in ("House", "NeonTower") and "Model3D" in b.attributes:
                g = b.find("Anchor").props["CFrame"]
                ry = math.degrees(math.atan2(g.r[2], g.r[0]))
                out.append((b.name, zone, b, b.attributes["Model3D"], float(b.attributes.get("Model3DScale", 1)), g.p[0], g.p[2], ry))
    return out


def _roof_props():
    """(x, z) das âncoras dos telhados dos prédios de neon (os hologramas e os holofotes da Task 21)."""
    return [(x, z) for name, (x, _, z), _, _ in ANCHORS if name.startswith(("Holograma", "Holofote"))]


def build_ladders(m, pl):
    """As escadas de mão (Task 28, spec A.9 item 4; medidas em zipline.py, modelo Escada em art/blender/Tirolesa.py) em 4
    telhados, escolhidos sem sorteio entre os prédios que as zonas já puseram (o mapa fica igual):
      2 casinhas do Bairro de cumeeira na largura (CasinhaBairro1 e 2, zipline.ROOFS: o beiral fica atrás), as mais perto da
        praça (o menor x);
      2 prédios da Cidade Neon sem holograma nem holofote no telhado, os mais baixos (a subida mais curta);
    os dois só onde o prédio inteiro e a escada ficam a zipline.MIN_CLEAR ou mais de toda base e loja e o lugar da escada
    (atrás do prédio, o lado longe da pista) está livre no Placer. Cada uma é um Model Ladder (atributo Ladder = o tipo do
    prédio) na zona do prédio, com: a TrussPart Truss (invisível, a única peça que colide; do chão até um pouco acima da
    beirada do telhado), os lances do modelo Escada por cima dela (âncoras Escada1..n, esticadas em Y; os blocos dos trilhos
    e degraus não colidem) e, na casinha, as 2 Hitboxes inclinadas das águas do telhado (zipline.roof_planes): a Hitbox da
    casinha é só o corpo, até o beiral, e o telhado de duas águas fica em cima dela."""
    plots = trampolines.plot_rects(MAP)
    shop_rects = [shops.footprint(sid) for sid in SHOPS]
    roof_props = _roof_props()
    picked = {"House": [], "NeonTower": []}
    for kind, zone, b, name, s, x, z, ry in _ladder_candidates(m):
        if kind == "House" and name not in zipline.ROOFS:
            continue
        W, H, Dp = buildings.MODELS[name]["body"]
        if kind == "NeonTower" and any(abs(px - x) <= W * s / 2 + 1 and abs(pz - z) <= Dp * s / 2 + 1 for px, pz in roof_props):
            continue
        inner, edge = zipline.ladder_spot(kind, name, s)
        L = frame(x, z, ry)
        tx, tz = L(0, inner + zipline.TRUSS / 2)
        # o prédio inteiro e a escada longe de base e loja (a borda de 1 em 1 stud)
        pts = [L(u, w) for u in [i - W * s / 2 for i in range(int(W * s) + 1)] + [W * s / 2] for w in (-Dp * s / 2, Dp * s / 2)]
        pts += [L(u, w) for w in [i - Dp * s / 2 for i in range(int(Dp * s) + 1)] + [Dp * s / 2] for u in (-W * s / 2, W * s / 2)]
        pts += [L(u, w) for u in (-1, 1) for w in (inner, inner + zipline.TRUSS)]
        if min(zipline.gap_to_bases_and_shops(px, pz, plots, shop_rects) for px, pz in pts) < zipline.MIN_CLEAR:
            continue
        # o lugar da escada livre no Placer (fora a reserva do próprio prédio, que passa um pouco da parede de trás)
        rx0, rx1 = tx - zipline.TRUSS / 2 - 0.5, tx + zipline.TRUSS / 2 + 0.5
        rz0, rz1 = tz - zipline.TRUSS / 2 - 0.5, tz + zipline.TRUSS / 2 + 0.5
        own = [r for r in pl.rects if r[0] <= x <= r[2] and r[1] <= z <= r[3]]
        if any(not (rx1 <= r[0] or rx0 >= r[2] or rz1 <= r[1] or rz0 >= r[3]) for r in pl.rects if r not in own):
            continue
        picked[kind].append((zone, name, s, x, z, ry, inner, edge, (tx, tz)))
    picked["House"].sort(key=lambda t: (t[3], t[4]))
    picked["NeonTower"].sort(key=lambda t: buildings.MODELS[t[1]]["body"][1] * t[2])
    out = []
    for kind in ("House", "NeonTower"):
        for zone, name, s, x, z, ry, inner, edge, (tx, tz) in picked[kind][:zipline.LADDER_COUNT[kind]]:
            out.append(_ladder(zone, kind, name, s, x, z, ry, inner, edge))
            pl.reserve(tx, tz, zipline.TRUSS, zipline.TRUSS)
    return out


def _ladder(zone, kind, name, s, x, z, ry, inner, edge):
    """Uma escada de mão atrás do prédio (veja build_ladders) no Model da zona."""
    La = zipline.LADDER
    L = frame(x, z, ry)
    lad = Inst("Model", "Ladder", attributes={"Ladder": kind})
    length = zipline.truss_length(edge)
    tx, tz = L(0, inner + zipline.TRUSS / 2)
    _truss(lad, tx, FLOOR + length / 2, tz, length, ry)
    # os lances do modelo Escada, no plano da face de fora da TrussPart, com o +Z (os ganchos) para a parede
    plane = inner + zipline.TRUSS - 0.2
    height = edge + La["up"]
    n, sy = zipline.ladder_segments(height)
    seg = La["seg"] * sy
    px, pz = L(0, plane)
    for k in range(n):
        step = Inst("Model", f"Escada{k + 1}")
        y0 = FLOOR + k * seg
        for j in (-1, 1):
            u, w = L(j * La["rail_x"], plane)
            D(step, "LadderRail", u, y0 + seg / 2, w, La["rail"][0], seg, La["rail"][1], LADDER_WOOD, "Wood", ry, exact=True)
        for i in range(5):
            D(step, "LadderRung", px, y0 + (i + 0.5) * seg / 5, pz, 2 * La["rail_x"], 0.2, 0.2, LADDER_WOOD, "Wood", ry, exact=True)
        anchor(step, "Escada", px, y0, pz, ry=ry + 180, scale=(1.0, sy, 1.0))
        lad.add(step)
    if kind == "House":
        for cy, cz, length_x, thick, slant, tilt in zipline.roof_planes(name):
            u, w = L(0, cz * s)
            _tilted_hitbox(lad, u, FLOOR + cy * s, w, (length_x * s, thick * s, slant * s), ry, tilt)
    zone.add(lad)
    return lad


# ------------------------------------------------------------------ pedestres (Task 34)

# Task 34 (fase 3, spec A.5): as pistas dos pedestres, que só a tela de cada jogador mostra (StarterPlayerScripts/Pedestrians;
# as contas no Shared/WalkPlan). Cada pista é uma peça fantasma Lane na pasta Map.Walkways, com o atributo Zone (0 na praça, 1 a
# 5 nas zonas): o pedestre anda no segmento do meio dela, ao longo do lado maior, com o pé no fundo da peça (o chão).
# Elas saem do mapa já montado: uma linha em cada calçada de cada zona (LANE_Z) e, na praça, o quadrado em volta do chafariz e
# o hexágono de fora, cortadas onde o corpo (raio body, mais slack) passaria por uma peça que colide (as Hitboxes também) ou
# que aparece na altura do corpo (de step acima do chão, o que o pé passa por cima como o meio-fio e a faixa pintada, até
# head), pelo Spawn (de qualquer altura) ou pelo alcance das folhas da porta da frente das lojas (a folha inteira girando em
# volta da dobradiça, em qualquer ângulo). Cada trecho livre com pelo menos `min` studs vira uma pista. Nada aqui sorteia.
#   body    raio do corpo do pedestre (o R15: ombros de 2 studs)        foot    meia largura dos pés (o pé inteiro na calçada)
#   square  meio lado do quadrado em volta do chafariz                   ring    o hexágono de fora: raio, lados, giro do 1º canto
#   height  altura da peça Lane (a pista fica no fundo dela)
WALK = dict(body=1.0, foot=0.5, step=0.5, head=5.5, slack=0.05, min=10.0, square=13.5, ring=(31.0, 6, 30.0), height=1.0)
# |z| da linha das calçadas: na faixa de andar, com o corpo rente à faixa de serviço (os postes e os móveis ficam lá), longe das folhas das
# portas das lojas, que abrem para fora
LANE_Z = travessas.SPLIT + WALK["body"] + 0.1


def _walk_shape(p):
    """O pé de uma peça no chão e a altura dela: ("circle", (x, z), raio, y0, y1) para bola e cilindro em pé; ("box", (x, z),
    (eixo u, eixo v), (hu, hv), y0, y1) para peça só girada em Y; e a caixa alinhada das 8 quinas para a inclinada."""
    cf, s = p.props["CFrame"], p.props["Size"]
    c, r = cf.p, cf.r
    axes = [(r[j], r[3 + j], r[6 + j]) for j in range(3)]
    half = (s.x / 2, s.y / 2, s.z / 2)
    ext = sum(abs(axes[j][1]) * half[j] for j in range(3))
    y0, y1 = c[1] - ext, c[1] + ext
    shape = p.props.get("Shape")
    shape = shape.value if shape is not None else 1
    up = [j for j in range(3) if abs(abs(axes[j][1]) - 1) < 1e-6]
    if shape == 0:
        return "circle", (c[0], c[2]), min(half), y0, y1
    if shape == 2 and up == [0]:
        return "circle", (c[0], c[2]), min(half[1], half[2]), y0, y1
    if up:
        u, v = [j for j in range(3) if j != up[0]]
        return "box", (c[0], c[2]), ((axes[u][0], axes[u][2]), (axes[v][0], axes[v][2])), (half[u], half[v]), y0, y1
    signs = [(a, b, d) for a in (-1, 1) for b in (-1, 1) for d in (-1, 1)]
    xs = [c[0] + sum(k[j] * axes[j][0] * half[j] for j in range(3)) for k in signs]
    zs = [c[2] + sum(k[j] * axes[j][2] * half[j] for j in range(3)) for k in signs]
    center, size = ((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2), ((max(xs) - min(xs)) / 2, (max(zs) - min(zs)) / 2)
    return "box", center, ((1, 0), (0, 1)), size, y0, y1


def _walk_parts(roots):
    """As peças que contam para os pedestres (as que colidem ou aparecem, e o Spawn): [(peça, forma, raio que cobre o pé)]."""
    out = []

    def visit(inst):
        for child in inst.children:
            if child.cls in ("Part", "SpawnLocation", "WedgePart", "CornerWedgePart", "Seat", "TrussPart"):
                if child.props.get("CanCollide", True) or child.props.get("Transparency", 0.0) < 1 or child.cls == "SpawnLocation":
                    shape = _walk_shape(child)
                    out.append((child, shape, shape[2] if shape[0] == "circle" else math.hypot(*shape[3])))
            visit(child)

    for root in roots:
        visit(root)
    return out


def _span_hit(a, b, shape, margin):
    """O trecho (t0, t1) do segmento a-b (no chão, t de 0 a 1) a menos de `margin` do pé `shape` (a caixa, crescida margin
    nos dois eixos dela); None se não chega."""
    d = (b[0] - a[0], b[1] - a[1])
    if shape[0] == "circle":
        (cx, cz), r = shape[1], shape[2] + margin
        f = (a[0] - cx, a[1] - cz)
        qa, qb, qc = d[0] ** 2 + d[1] ** 2, 2 * (f[0] * d[0] + f[1] * d[1]), f[0] ** 2 + f[1] ** 2 - r * r
        disc = qb * qb - 4 * qa * qc
        if qa < 1e-12 or disc <= 0:
            return None
        t0, t1 = (-qb - math.sqrt(disc)) / (2 * qa), (-qb + math.sqrt(disc)) / (2 * qa)
        return (max(0.0, t0), min(1.0, t1)) if t1 >= 0 and t0 <= 1 else None
    (cx, cz), axes, half = shape[1], shape[2], shape[3]
    t0, t1 = 0.0, 1.0
    for (ux, uz), h in zip(axes, half):
        p0 = (a[0] - cx) * ux + (a[1] - cz) * uz
        dp = d[0] * ux + d[1] * uz
        h += margin
        if abs(dp) < 1e-12:
            if abs(p0) > h:
                return None
            continue
        s0, s1 = sorted(((-h - p0) / dp, (h - p0) / dp))
        t0, t1 = max(t0, s0), min(t1, s1)
        if t0 > t1:
            return None
    return t0, t1


def _walk_inside(x, z, shape):
    """O ponto (x, z) está no pé `shape`?"""
    (cx, cz) = shape[1]
    if shape[0] == "circle":
        return math.hypot(x - cx, z - cz) <= shape[2]
    return all(abs((x - cx) * ux + (z - cz) * uz) <= h for (ux, uz), h in zip(shape[2], shape[3]))


def _walk_ground(a, b, floors, n=9):
    """O chão embaixo de n pontos da pista a-b (o topo mais alto das peças baixas, `floors`, até WALK["step"], em cada ponto; sem
    peça, o terreno): o mais baixo e o mais alto deles."""
    tops = []
    for k in range(n):
        x, z = a[0] + (b[0] - a[0]) * k / (n - 1), a[1] + (b[1] - a[1]) * k / (n - 1)
        tops.append(max((shape[-1] for _, shape, _ in floors if _walk_inside(x, z, shape)), default=TERRAIN["Top"]))
    return min(tops), max(tops)


def _door_reaches(shop_folder):
    """O alcance de cada folha da porta da frente das lojas: [(x, z da dobradiça, raio)], o canto da folha mais longe da
    dobradiça (a folha gira inteira em volta dela, para dentro ou para fora)."""
    out = []
    for shop in shop_folder.children:
        door = shop.find("FrontDoor")
        for leaf in door.children if door is not None else []:
            hinge = leaf.find("Hinge")
            if hinge is None:
                continue
            hx, _, hz = hinge.props["CFrame"].p
            reach = 0.0
            for child, shape, cover in _walk_parts([leaf]):
                if child.name not in ("Hinge", "Anchor"):
                    reach = max(reach, math.hypot(shape[1][0] - hx, shape[1][1] - hz) + cover)
            out.append(((hx, hz), reach))
    return out


# O pedreiro do fim da avenida (Config.WorksLook, Place) toma o café dele na calçada, embaixo do bilhete: (x, z) dele e até onde a caneca chega.
# A pista do povo da rua acaba antes: quem passeia dá meia-volta sem atravessar a caneca (tests/test_pedreiro.py confere os dois lados)
PEDREIRO = ((1477.3, 26.6), 2.6)


def build_walkways(m, shop_folder):
    """A pasta Walkways com as pistas dos pedestres (veja WALK), a partir do mapa `m` e das lojas já montados."""
    folder = Inst("Folder", "Walkways")
    parts = _walk_parts([m, shop_folder])
    floors = [q for q in parts if q[1][-1] <= WALK["step"]]
    doors = [(("circle", c, r, -1e9, 1e9), r) for c, r in [*_door_reaches(shop_folder), PEDREIRO]]
    margin = WALK["body"] + WALK["slack"]
    candidates = []  # (a, b, zona): na praça, o quadrado e o hexágono; nas zonas abertas, a linha de cada calçada
    h = WALK["square"]
    sq = [(h, h), (-h, h), (-h, -h), (h, -h)]
    candidates += [(sq[k], sq[(k + 1) % 4], 0) for k in range(4)]
    r, n, a0 = WALK["ring"]
    hexa = [(r * math.cos(math.radians(a0 + 360 * k / n)), r * math.sin(math.radians(a0 + 360 * k / n))) for k in range(n)]
    candidates += [(hexa[k], hexa[(k + 1) % n], 0) for k in range(n)]
    for zone in range(1, round((BARRIER_X - X0) / ZL) + 1):  # as zonas abertas (até a barreira)
        for a, b in travessas.runs(zone_x0(zone), zone_x0(zone + 1)):  # a boca da travessa corta a calçada
            for side in (1, -1):
                candidates.append(((a + WALK["foot"], side * LANE_Z), (b - WALK["foot"], side * LANE_Z), zone))
    for a, b, zone in candidates:
        lo, hi = (min(a[0], b[0]) - margin, min(a[1], b[1]) - margin), (max(a[0], b[0]) + margin, max(a[1], b[1]) + margin)
        under = [q for q in floors if lo[0] - q[2] <= q[1][1][0] <= hi[0] + q[2] and lo[1] - q[2] <= q[1][1][1] <= hi[1] + q[2]]
        g = _walk_ground(a, b, under, 41)[0]  # o chão mais baixo da linha: o que fica até step acima dele o pé passa
        cuts = []
        for p, shape, cover in parts + [(None, s, c) for s, c in doors]:
            (cx, cz) = shape[1]
            if not (lo[0] - cover <= cx <= hi[0] + cover and lo[1] - cover <= cz <= hi[1] + cover):
                continue
            if (p is None or p.cls != "SpawnLocation") and (shape[-1] <= g + WALK["step"] or shape[-2] >= g + WALK["head"]):
                continue
            hit = _span_hit(a, b, shape, margin)
            if hit:
                cuts.append(hit)
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        t = 0.0
        for c0, c1 in sorted(cuts) + [(1.0, 1.0)]:
            if (c0 - t) * length >= WALK["min"]:
                p0 = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                p1 = (a[0] + (b[0] - a[0]) * c0, a[1] + (b[1] - a[1]) * c0)
                size = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                y = _walk_ground(p0, p1, under)[1]  # o pé no chão mais alto do trecho (o tapete da Joalheria fica no corte da porta)
                lane = ghost(folder, "Lane", round((p0[0] + p1[0]) / 2, 3), round(y + WALK["height"] / 2, 3), round((p0[1] + p1[1]) / 2, 3),
                             round(size, 3), WALK["height"], 2 * WALK["body"], ry=math.degrees(math.atan2(-(p1[1] - p0[1]), p1[0] - p0[0])))
                lane.attributes["Zone"] = zone
            t = max(t, c1)
    return folder


# ------------------------------------------------------------------ bichinhos (Task 35)

# Task 35 (fase 3, spec A.9 item 3): os lugares dos bichinhos, que só a tela de cada jogador mostra (StarterPlayerScripts/
# Critters; as contas no Shared/CritterRules). Cada lugar é uma peça fantasma na pasta Map.Critters, com o fundo no chão:
#   Pombos  o chão de um bando de pombos na praça (flock x flock), em cima do piso dela (sem degrau maior que flat), longe das
#           pistas dos pedestres da praça (lane_gap: ninguém pisa no bando) e do Spawn (spawn_gap: quem nasce não espanta)
#   Areia   um trecho de areia da Praia com caranguejos (sand: x, z), na faixa |z| de sand_z (da areia do meio até antes da rampa
#           do mar, ground.BEACH_DRY), sands de cada lado da avenida, longe das pontas da zona (sand_end)
# Nada que colide ou aparece (nem o Spawn) fica em cima de um lugar, crescido clear: de step (o piso da praça; na areia, step_sand:
# nem toalha, calçada ou passarela) até head acima do chão. Os lugares saem de uma grade (grid) do mapa já montado, os mais
# espalhados (o primeiro bando o mais perto da avenida; a primeira areia de cada lado a mais perto do mar). Nada aqui sorteia.
# Os bichos dos pedestres andam AO LADO do dono (Config.Critters.Pets.Side do meio da pista): em cada peça Lane, o atributo PetSide
# (+1: à direita de quem anda de A para B, ao longo do X da peça; -1: à esquerda) é o lado com menos trecho bloqueado, e
# PetBlocks ("de:até;..." em studs desde A) os trechos em que o bicho ao lado (pet: o meio a side do meio da pista, meio
# comprimento e meia largura em half, até height de altura) sairia do piso da pista (o meio-fio, a pista dos carros, a grama:
# outro chão a mais de flat) ou bateria em alguma coisa que aparece ou colide (os postes não contam: passar rente a um poste é
# rápido e o bicho não colide); ali o bicho anda atrás do dono (CritterRules.PetSpot). As peças batem por conta (_pet_lane); o
# piso é conferido a cada pet_step studs.
CRITTERS = dict(flock=8.0, flocks=4, lane_gap=2.5, spawn_gap=12.0, sand=(12.0, 6.0), sands=2, sand_z=(41.0, TERRAIN["Shore"] - ground.BEACH_DRY - 1),
                sand_end=14.0, step=0.5, step_sand=0.05, head=4.0, clear=1.5, flat=0.06, grid=2.0, height=1.0,
                pet=dict(side=1.7, half=(1.45, 0.6), height=2.2), pet_step=0.5)
LAMPS = ("StreetLamp", "GardenLamp")  # os Models dos postes (decor.street_lamp e decor.garden_lamp)


def _critter_cells(parts, cell=8.0):
    """As peças (de _walk_parts) em baldes de cell x cell no chão, pela caixa alinhada do pé: {(i, j): [(peça, forma, ex, ez)]}."""
    out = {}
    for p, shape, _ in parts:
        if shape[0] == "circle":
            ex = ez = shape[2]
        else:
            (ux, uz), (vx, vz) = shape[2]
            hu, hv = shape[3]
            ex, ez = abs(ux) * hu + abs(vx) * hv, abs(uz) * hu + abs(vz) * hv
        cx, cz = shape[1]
        for i in range(math.floor((cx - ex) / cell), math.floor((cx + ex) / cell) + 1):
            for j in range(math.floor((cz - ez) / cell), math.floor((cz + ez) / cell) + 1):
                out.setdefault((i, j), []).append((p, shape, ex, ez))
    return out


def _critter_free(cells, cx, cz, hx, hz, g, step, cell=8.0):
    """Nada que aparece ou colide em cima do retângulo (cx ± hx, cz ± hz) crescido CRITTERS["clear"], de g + step até g + head
    (o Spawn de qualquer altura), pela caixa alinhada do pé de cada peça."""
    c = CRITTERS["clear"]
    seen = set()
    for i in range(math.floor((cx - hx - c) / cell), math.floor((cx + hx + c) / cell) + 1):
        for j in range(math.floor((cz - hz - c) / cell), math.floor((cz + hz + c) / cell) + 1):
            for p, shape, ex, ez in cells.get((i, j), ()):
                if id(p) in seen:
                    continue
                seen.add(id(p))
                if p.cls != "SpawnLocation" and (shape[-1] <= g + step or shape[-2] >= g + CRITTERS["head"]):
                    continue
                if abs(shape[1][0] - cx) < hx + c + ex and abs(shape[1][1] - cz) < hz + c + ez:
                    return False
    return True


def _critter_spread(cands, count, first, apart):
    """count lugares (x, z, ...) dos candidatos, os mais espalhados: o primeiro pelo `first` (menor), depois sempre o mais longe
    dos já escolhidos, a pelo menos `apart` de cada um (a diagonal do lugar: um não encosta no outro)."""
    if not cands:
        return []
    chosen = [min(cands, key=first)]
    while len(chosen) < count:
        def gap(q):
            return min(math.hypot(q[0] - c[0], q[1] - c[1]) for c in chosen)
        best = max(cands, key=gap)
        if gap(best) < apart:
            break
        chosen.append(best)
    return chosen


def build_critters(m, solid, walkways):
    """A pasta Critters com os lugares dos bichinhos (veja CRITTERS), a partir do mapa `m`, das lojas (solid) e das pistas dos pedestres."""
    folder = Inst("Folder", "Critters")
    parts = _walk_parts([m, *solid])
    cells = _critter_cells(parts)
    floors = [q for q in parts if q[1][-1] <= CRITTERS["step"]]
    floor_cells = _critter_cells(floors)
    grid, half = CRITTERS["grid"], CRITTERS["flock"] / 2
    # pombos: as pistas da praça (zona 0) e o Spawn
    lanes = []
    for lane in walkways.children:
        if lane.attributes.get("Zone") != 0:
            continue
        cf, size = lane.props["CFrame"], lane.props["Size"]
        ux, uz = cf.r[0], cf.r[6]  # o X da peça (a pista vai ao longo do lado maior, o X)
        (x, _, z), h = cf.p, size.x / 2
        lanes.append(("box", (x, z), ((ux, uz), (-uz, ux)), (h, size.z / 2)))
    spawn = next(p for p, _, _ in parts if p.cls == "SpawnLocation")
    sx, _, sz = spawn.props["CFrame"].p
    reach = MAP["PlazaRadius"] - half * math.sqrt(2) - 1
    flocks = []
    for i in range(-int(reach // grid), int(reach // grid) + 1):
        for j in range(-int(reach // grid), int(reach // grid) + 1):
            x, z = i * grid, j * grid
            if math.hypot(x, z) > reach or math.hypot(x - sx, z - sz) < CRITTERS["spawn_gap"]:
                continue
            tops = []
            for dx in (-half, 0, half):
                for dz in (-half, 0, half):
                    px, pz = x + dx, z + dz
                    tops.append(max((s[-1] for _, s, _, _ in floor_cells.get((math.floor(px / 8), math.floor(pz / 8)), ())
                                     if _walk_inside(px, pz, s)), default=TERRAIN["Top"]))
            g = max(tops)
            if g - min(tops) > CRITTERS["flat"] or g < 0.1:
                continue
            box_ = ("box", (x, z), ((1, 0), (0, 1)), (half, half))
            if any(_span_hit(_lane_end(l, -1), _lane_end(l, 1), box_, CRITTERS["lane_gap"]) for l in lanes):
                continue
            if _critter_free(cells, x, z, half, half, g, CRITTERS["step"]):
                flocks.append((x, z, g))
    for x, z, g in _critter_spread(flocks, CRITTERS["flocks"], lambda q: (-q[0], q[1]), CRITTERS["flock"] * math.sqrt(2)):
        ghost(folder, "Pombos", x, g + CRITTERS["height"] / 2, z, CRITTERS["flock"], CRITTERS["height"], CRITTERS["flock"])
    for x, z in financeiro.PIGEONS:  # e os sócios do Centro Financeiro, na grama da frente do banco sem taxa
        ghost(folder, "Pombos", x, TERRAIN["Top"] + 0.05 + CRITTERS["height"] / 2, z, CRITTERS["flock"], CRITTERS["height"], CRITTERS["flock"])
    # caranguejos: a areia seca da Praia, de cada lado da avenida
    (w, d), (z0, z1) = CRITTERS["sand"], CRITTERS["sand_z"]
    g = TERRAIN["Top"] + 0.05  # o topo da camada em xadrez (ground.layer)
    x0 = zone_x0(ground.BEACH_ZONE)
    for side in (1, -1):
        sands = []
        for i in range(int((ZL - 2 * CRITTERS["sand_end"] - w) // grid) + 1):
            x = x0 + CRITTERS["sand_end"] + w / 2 + i * grid
            for j in range(int((z1 - z0 - d) // grid) + 1):
                z = side * (z0 + d / 2 + j * grid)
                if _critter_free(cells, x, z, w / 2, d / 2, g, CRITTERS["step_sand"]):
                    sands.append((x, z))
        for x, z in _critter_spread(sands, CRITTERS["sands"], lambda q: (-abs(q[1]), q[0]), math.hypot(w, d)):
            ghost(folder, "Areia", x, g + CRITTERS["height"] / 2, z, w, CRITTERS["height"], d)
    # os bichos dos pedestres: o lado de cada pista e os trechos bloqueados dela
    lamps = _lamp_parts(m)
    for lane in walkways.children:
        lane.attributes["PetSide"], lane.attributes["PetBlocks"] = _pet_lane(lane, cells, floor_cells, lamps)
    return folder


def _lamp_parts(root):
    """id() de cada peça de um poste (os Models LAMPS) dentro de root."""
    out = set()

    def visit(inst, lamp):
        for child in inst.children:
            inside = lamp or (child.cls == "Model" and child.name in LAMPS)
            if inside and child.cls != "Model":
                out.add(id(child))
            visit(child, inside)

    visit(root, False)
    return out


def _pet_lane(lane, cells, floor_cells, lamps):
    """(PetSide, PetBlocks) de uma peça Lane (veja CRITTERS["pet"]). Em cada lado, a linha do meio do bicho (a side da pista,
    estendida meio comprimento além das pontas): cada peça que bate nela (a meia largura) bloqueia as posições do bicho em que o
    pé dele (meio comprimento para cada lado) alcança o trecho batido; o piso é conferido a cada pet_step (5 pontos do pé)."""
    P = CRITTERS["pet"]
    cf, size = lane.props["CFrame"], lane.props["Size"]
    ux, uz = cf.r[0], cf.r[6]  # de A para B (o X da peça)
    nx, nz = -uz, ux  # à direita de quem anda de A para B
    (cx, cy, cz), h, g = cf.p, size.x / 2, cf.p[1] - size.y / 2
    length = 2 * h
    hl, hw = P["half"]
    step = CRITTERS["pet_step"]

    def floor_top(px, pz):
        return max((sh[-1] for _, sh, _, _ in floor_cells.get((math.floor(px / 8), math.floor(pz / 8)), ()) if _walk_inside(px, pz, sh)),
                   default=TERRAIN["Top"])

    def spans(side):
        ox, oz = cx + side * nx * P["side"], cz + side * nz * P["side"]  # o meio da linha do bicho
        a = (ox - ux * (h + hl), oz - uz * (h + hl))
        b = (ox + ux * (h + hl), oz + uz * (h + hl))
        out, seen = [], set()
        reach = hw + 1
        for i in range(math.floor((min(a[0], b[0]) - reach) / 8), math.floor((max(a[0], b[0]) + reach) / 8) + 1):
            for j in range(math.floor((min(a[1], b[1]) - reach) / 8), math.floor((max(a[1], b[1]) + reach) / 8) + 1):
                for p, shape, _, _ in cells.get((i, j), ()):
                    if id(p) in seen or id(p) in lamps:
                        continue
                    seen.add(id(p))
                    if p.cls != "SpawnLocation" and (shape[-1] <= g + CRITTERS["flat"] or shape[-2] >= g + P["height"]):
                        continue
                    hit = _span_hit(a, b, shape, hw)
                    if hit:  # a linha batida (desde A) e as posições do bicho que alcançam esse trecho
                        p0, p1 = hit[0] * (length + 2 * hl) - hl, hit[1] * (length + 2 * hl) - hl
                        out.append((p0 - hl, p1 + hl))
        for k in range(int(length / step) + 2):
            u = min(k * step, length)
            px, pz = ox + ux * (u - h), oz + uz * (u - h)
            pts = [(px, pz)] + [(px + sa * ux * hl + sb * nx * hw, pz + sa * uz * hl + sb * nz * hw) for sa in (-1, 1) for sb in (-1, 1)]
            if any(abs(floor_top(x, z) - g) > CRITTERS["flat"] for x, z in pts):
                out.append((u - step, u + step))
        merged = []
        for lo, hi in sorted((max(lo, -0.05), min(hi, length + 0.05)) for lo, hi in out if hi > -0.05 and lo < length + 0.05):
            if merged and lo <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
            else:
                merged.append((lo, hi))
        return merged

    marks = {side: spans(side) for side in (1, -1)}
    if lane.attributes.get("Zone") == 0:
        side = min((1, -1), key=lambda k: (sum(hi - lo for lo, hi in marks[k]), -k))  # empate: +1
    else:
        side = 1 if cz * nz > 0 else -1  # na calçada, o lado das lojas: longe da pista dos carros e dos postes
    # arredondado para fora (a ponta da pista fica dentro do trecho que chega nela)
    return side, ";".join(f"{math.floor(lo * 100) / 100:.2f}:{math.ceil(hi * 100) / 100:.2f}" for lo, hi in marks[side])


def _lane_end(lane, k):
    """A ponta (x, z) da pista (a caixa do pé de uma peça Lane): k = -1 no começo, 1 no fim."""
    (x, z), ((ux, uz), _), (h, _) = lane[1], lane[2], lane[3]
    return x + k * ux * h, z + k * uz * h


def clear_boards(contas, groups, pl):
    """O gramado dos painéis de líderes (ranking.py): nada fica embaixo deles nem na frente, dali até a praça (dono: nada na frente dos rankings), e nada
    que ainda vai ser posto cai ali. O sorteio já aconteceu, então o resto do mapa fica onde estava."""
    spots = [(x, z, math.radians(ry)) for x, z, ry in ranking.places().values()]

    def ahead(x, z, r=3.0):  # dentro do corredor da largura do painel, de trás dele até a beira da praça
        for bx, bz, a in spots:
            u, w = (x - bx) * math.cos(a) - (z - bz) * math.sin(a), (x - bx) * math.sin(a) + (z - bz) * math.cos(a)
            if abs(u) < 12.7 + r and -48 < w < 2.5 + r:
                return True
        return False

    for deco in groups:
        for piece in list(deco.children):
            if piece.cls == "Model" and ahead(*estica.lugar(piece)):
                contas.esquecer(piece)
                deco.children.remove(piece)
    for corners in ranking.corners(margin=1.0, deep=12.0).values():
        xs, zs = [c[0] for c in corners], [c[1] for c in corners]
        pl.reserve((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2, max(xs) - min(xs), max(zs) - min(zs))


def open_map(m, boulevard, decos, pl):
    """Leva as árvores da calçada e as zonas para a planta de agora (estica.abrir) e acerta o que não anda rígido: a passarela da Praia, que vai
    da calçada à areia, e os enfeites que ficaram na boca larga da avenida ou na frente dos painéis de líderes (clear_boards)."""
    contas = estica.abrir([boulevard, *decos.values()], pl)
    beach_deco, walks = decos[2], []
    for piece in [c for c in beach_deco.children if c.name == "Boardwalk"]:
        x, z = estica.lugar(piece)
        walks.append((x, 1 if z > 0 else -1))
        contas.esquecer(piece)
        beach_deco.children.remove(piece)
    bases_deco = next(c for c in m.children if c.name == "BasesDecor")
    for piece in list(bases_deco.children):
        x, z = estica.lugar(piece)
        if x > 26 and abs(z) < WALK1 + 5:
            contas.esquecer(piece)
            bases_deco.children.remove(piece)
    clear_boards(contas, [bases_deco, decos[1]], pl)
    # o canto do Banco Cofrão, no fim da zona 6, fica livre (travessas.BANK)
    (x0, x1), (z0, z1), side = (travessas.BANK[k] for k in ("lot", "deep", "side"))
    pl.reserve((x0 + x1) / 2, side * (z0 + z1) / 2, x1 - x0, z1 - z0)
    contas.feche()
    reseed(PART_SEEDS["boardwalk"])
    for x, side in walks:
        props.boardwalk(beach_deco, x, side * (WALK1 + 0.25), side * (TERRAIN["Shore"] - ground.BEACH_DRY - 0.05))


def build_world(asset_ids=None):
    m = Inst("Model", "Map")  # o chão é terreno (TerrainBuilder): aqui só as peças
    lawn.reset()
    ASSET_IDS.clear()
    ASSET_IDS.update(asset_ids or {})
    # chão reserva, embaixo de onde fica o terreno: aparece no modo de edição do Studio (o terreno nasce no Play) e segura
    # os jogadores se o terreno falhar; o TerrainBuilder apaga (a pasta) quando monta o terreno sem erro. Dois pedaços (LONGEST)
    x0, x1, half = TERRAIN["Extent"]
    fb, long = Inst("Folder", "FallbackGround", attributes={"EditOnly": True}), (x1 - x0) / 2
    for k in (0, 1):
        piece = box("FallbackGround", x0 + long * (k + 0.5), TERRAIN["FallbackTop"] - 1, 0, long, 2, 2 * half, (95, 150, 80), "Grass", CastShadow=False)
        piece.attributes["EditOnly"] = True
        fb.add(piece)
    m.add(fb)
    # cada parte que sorteia começa da sua semente (common.reseed): mudar uma não embaralha as outras
    reseed(PART_SEEDS["plaza"])
    build_plaza(m)

    # as bases, a calçada, as zonas e o gramado, na planta de antes (estica.py)
    pl, decos = Placer(), {}
    with estica.planta_velha():
        reseed(PART_SEEDS["bases_decor"])
        build_bases_decor(m)
        for sid in SHOPS:
            pl.reserve(*shops.footprint(sid))
        for n in range(1, MAP["ZoneCount"] + 1):
            pl.reserve(zone_x0(n), 26, 8, 8)  # pilares dos arcos
            pl.reserve(zone_x0(n), -26, 8, 8)
        reseed(PART_SEEDS["boulevard"])
        boulevard = build_boulevard(pl)
        plan = street_plan(pl)
        for n in range(1, MAP["ZoneCount"] + 1):
            decos[n] = Inst("Model", f"Zone{n}Decor")
            reseed(n)
            BIOMES[n](decos[n], pl, zone_x0(n))
    open_map(m, boulevard, decos, pl)

    # daqui em diante, a planta de agora
    m.add(ranking.build())  # os quatro painéis de líderes, nos dois gramados da boca da avenida (não sorteia)
    m.add(corrida.build())  # o cronômetro da corrida, na boca da avenida (não sorteia)
    m.add(porco.build())  # o porquinho-cofre da senha do dia, na praça (não sorteia)
    reseed(PART_SEEDS["main_arch"])
    build_main_arch(m)
    reseed(PART_SEEDS["avenue"])
    build_avenue(m, asset_ids or {})
    reseed(PART_SEEDS["street"])
    m.add(build_street(plan))
    m.add(boulevard)
    for n, deco in decos.items():
        finish_zone(deco, pl, n)
        m.add(deco)
    # Task 28: a tirolesa do morro do Bairro até a areia da Praia e as escadas em 4 telhados (sem sorteio, depois das zonas)
    build_zipline(m, pl)
    build_ladders(m, pl)
    reseed(PART_SEEDS["edges"])
    build_edges(m)
    reseed(PART_SEEDS["skyline"])
    m.add(skyline.build_skyline())
    m.add(ground.layer(asset_ids or {}))  # chão em xadrez (camada visual por cima do terreno)

    plots = Inst("Folder", "Plots")
    for i, ang in enumerate(MAP["PlotAngles"], 1):
        reseed(200 + i)
        plots.add(build_plot(i, ang))
    zones = Inst("Folder", "Zones")
    build_zone_parts(zones)
    shop_folder = shops.build_shops(asset_ids)
    heists = museum.build()  # o Museu do Sol, no terreno vazio do Deserto (não sorteia)
    cofrao.grow(heists)  # o Banco Cofrão, no fim da zona 6: só entra quando ela abrir (Config.Map.ActiveZones; não sorteia)
    small = small_shops.build(m)  # as cinco lojinhas: tira só o enfeite do terreno delas (não sorteia)
    walkways = build_walkways(m, shop_folder)  # Task 34: as pistas dos pedestres, do mapa já montado (não sorteia)
    m.add(walkways)
    m.add(build_critters(m, [shop_folder, small], walkways))  # Task 35: os lugares dos bichinhos, do mapa e das pistas (não sorteia)
    import police  # Task 3 (parte C): os postos e as viaturas, do mapa e das pistas já montados (não sorteia); police importa world
    posts = police.build_police(m, shop_folder, walkways)
    import hideouts  # a fuga: esconderijos e bueiros, por cima de tudo o que já está montado (não sorteia); importa world
    hideouts.build_hideouts(m, [shop_folder, heists, small], walkways, posts)
    m.add(ruas.build(asset_ids or {}))  # a rua de cada zona e a noite: por último, no que sobrou livre (não sorteia)
    import neon_chao  # o chão molhado da Cidade Neon, os letreiros por quarteirão e o beco: com a zona toda montada (não sorteia)
    neon_chao.build(m, asset_ids or {})
    import labirinto  # o jardim da Madame, no Bairro Nobre: por cima de tudo o que já está montado (não sorteia)
    labirinto.build(m, asset_ids or {})
    import carros  # os carros parados no tamanho do boneco, com o mapa inteiro montado (não sorteia); importa world
    carros.grow([m, plots, shop_folder, heists, small, posts])
    import trem  # o Expresso Cochilo, no fundo do Deserto: por último, tira só o enfeite do terreno dele (não sorteia)
    train = trem.build(m)
    import cartao  # as plaquinhas do cartão do ladrão, ao lado de cada porta: só o ponto de cada uma (não sorteia)
    m.add(cartao.build())
    m.add(cartao.build_speed())  # e, em cima delas, a placa da velocidade mínima do lugar
    roots = [m, plots, zones, shop_folder, heists, small, posts, train]
    import trilhas  # por onde os ladrões rivais andam, com o mapa inteiro montado (não sorteia); importa world
    m.add(trilhas.build(roots))
    return roots
