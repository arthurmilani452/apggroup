"""
Zonas em obras caprichadas (fase 3, Task 33; spec A.9 item 9): as medidas dos modelos do Blender (art/blender/Obras.py) num
lugar só, para o desenho, o gerador (world.construction e build_edges, pelo props.structure_anchor) e os testes.

As zonas fechadas (depois de Config.ActiveZones até Config.ZoneCount: 7 Montanha Nevada e 8 Vulcão) ficam atrás da
barreira do fim da zona 6; o canteiro de cada uma (world.construction) e os cones e cavaletes da frente da barreira viram
âncoras. Cada modelo é desenhado na escala 1, no frame da âncora da versão em blocos (o pé em y = 0, a peça Pivot na origem):
  Guindaste    o guindaste de torre (world.crane) com a torre de H de altura (CRANE["h"]): a base de concreto, a torre de
               treliça amarela, a cabine, a lança para +X com o carrinho, o cabo, o gancho e a viga pendurada, a contralança
               com os contrapesos e a ponta com os tirantes. A âncora estica só no Y para a torre sorteada (crane_scale)
  Tapume       o tapume das obras (world.soon_sign), a frente (-Z) para a pista: a moldura (os 2 postes nos pés de concreto,
               a trave de cima, o rodapé listrado de amarelo e preto, as escoras de trás, as lâmpadas e a placa de cima, onde
               fica o texto EM BREVE do jogo). A arte é uma imagem desenhada por script (art/obras/make.py, uma por zona
               fechada: o nome e um desenho do que vem), no SurfaceGui da peça TapumeArte, a chapa visível em blocos fora
               da âncora (TAPUME["art"]), dentro da moldura
  Operario     o operário parado (world.worker), a frente (-Z) para a pista: corpo de bloco arredondado, calça, botas,
               colete laranja com as faixas, capacete com aba. A âncora repinta o capacete, o colete e a pele (WORKER_LOOKS)
  Cone         o cone de obra (world.cone): a base quadrada de borracha, o cone laranja com as 2 faixas brancas
  Cavalete     o cavalete listrado (world.barrier_board): a tábua de vermelho e branco e os pés em A; a âncora fica no meio
               da caixa dos blocos (CAVALETE["at"]: a tábua em blocos sai 1 stud para +X dos pés)
  Andaime2, 3  o andaime (world.scaffold) de SCAFFOLD com 2 andares (altura 12) ou 3 (altura 18): os 4 tubos, as tábuas de
               cada andar na altura dos blocos (o operário pisa na de cima), os guarda-corpos amarelos, as diagonais e a
               escadinha
  PredioObra3, 4, 5  o prédio em construção (world.skeleton) de SKELETON com 3, 4 ou 5 lajes (uma a cada 8 studs): os 4
               pilares (Pilar, a âncora repinta na cor sorteada), as lajes, a parede de tijolo pela metade embaixo, os
               ferros saindo do alto e a pilha de tijolos em cima
  MonteTerra   o monte de terra cavada (world.dirt), baixo e largo, fosco (material Ground): o monte (Terra, a âncora repinta
               na cor sorteada, a terra clara de EARTH) em cima da camada de baixo mais escura (Camada, a âncora repinta
               com EARTH_LAYER da mesma cor), as pedras cinza, a pá fincada e o carrinho de mão com terra

Revisão da Task 33: a barreira do fim da avenida também é tapume. Na face dela do lado da zona aberta (a que o jogador vê da pista),
as artes das zonas fechadas ficam lado a lado embaixo do tapume NOVAS ZONAS (BARRIER_ART, barrier_art).

MODELS[nome]:
  box     a caixa (min, max) da versão em blocos na escala 1, no frame da âncora (o modelo fica nela)
  solids  as Hitboxes: (cx, cy, cz, sx, sy, sz, redondo). Nada das obras colidia em blocos (fica atrás da barreira ou é
          enfeite da pista): só o operário tem Hitbox (o corpo)
  colors  os rótulos que a âncora repinta (Color_<Rótulo>)
  loose   os rótulos do desenho que ficam fora das Hitboxes na altura de quem anda (nenhum: só o operário tem Hitbox)
  tall    quanto o modelo pode passar da altura dos blocos
  tris    limite de triângulos (os de rua e placa, 1.500; o guindaste e o prédio, como as construções da Task 19c)
SPIN, RPM e ALPHAS: nada se mexe nem é transparente nas obras (o canteiro fica parado, como os blocos).
"""

# o guindaste de torre em blocos (world.crane) na altura de referência: a base (lado, altura), o lado da torre e a altura H
# da torre (a âncora estica no Y para 2 + h, a torre sorteada: 44, 52 ou 60)
CRANE = dict(h=52.0, base=(8.0, 2.0), tower=2.4)
# o tapume (world.soon_sign): a largura dos postes de fora a fora, os postes (lado, altura), os pés de concreto (x, altura,
# fundo), a chapa da arte (largura, altura, grossura e a altura do meio; fora da âncora, visível) e a placa de cima (EM
# BREVE: largura, altura, grossura e a altura do meio)
TAPUME = dict(post_x=12.6, post=(0.8, 12.0), foot=(1.4, 0.6, 1.8), art=(24.0, 9.6, 0.2, 6.4), header=(14.0, 2.6, 0.5, 13.4))
# o operário em blocos (world.worker): as pernas (largura, altura, fundo), o corpo com os braços (largura, altura, fundo), o
# diâmetro da cabeça e o capacete (diâmetro, altura)
WORKER = dict(legs=(1.5, 2.0, 0.9), body=(2.6, 2.1, 1.1), head=1.5, helmet=(1.8, 0.45))
WORKER_HELMET_SINK = 0.3  # quanto o capacete entra na cabeça
# (capacete, colete, pele) de cada operário, pela ordem em que são postos (sem sorteio)
WORKER_LOOKS = [
    ((255, 204, 0), (255, 120, 30), (241, 194, 150)),
    ((250, 250, 250), (190, 240, 40), (160, 110, 75)),
    ((255, 120, 30), (190, 240, 40), (224, 172, 120)),
    ((40, 120, 220), (255, 120, 30), (110, 75, 50)),
    ((255, 204, 0), (190, 240, 40), (198, 134, 66)),
]
WORKER_BESIDE = 15.6  # o operário do lado do tapume: o meio dele a 15,6 do meio do tapume (fora da reserva de 28 do Placer)
# o cavalete em blocos (world.barrier_board): a âncora fica a +0,6 em X do x pedido (o meio da caixa: as faixas de x - 2 a
# x + 4, os pés em x +- 2,6)
CAVALETE = dict(at=0.6)
# o andaime (world.scaffold): largura, fundo, as alturas sorteadas (o número de andares é int(h // 6)) e onde fica o operário
# na tábua de cima (u, w no frame da âncora: a frente, -Z, para a pista)
SCAFFOLD = dict(w=12.0, d=8.0, heights=(12.0, 18.0), worker=(2.0, -1.5))
# o prédio em construção (world.skeleton): o lado e o vão entre as lajes (as alturas sorteadas, 24, 32 e 40, dão 3, 4 e 5)
SKELETON = dict(w=20.0, floor=8.0, heights=(24.0, 32.0, 40.0))

# a arte do tapume de cada zona fechada (art/obras/make.py; o ID no Shared/AssetIds)
ART = {7: "tapume_montanha", 8: "tapume_vulcao"}
# o nome da zona na faixa do alto da arte: a imagem é uma só e vem escrita em português, então uma etiqueta de texto tapa a faixa (a mesma cor)
# e escreve o nome no idioma de cada pessoa. A chave, o texto do editor, a cor da faixa e onde a faixa começa e acaba no desenho (px de 1000)
TITLE = {7: ("ZONE_7", "7 · MONTANHA NEVADA", (70, 140, 220), 162.0, 838.0), 8: ("ZONE_8", "8 · VULCÃO", (220, 70, 40), 320.0, 680.0)}
TITLE_BAND = dict(side=16.0, top=25.0, bottom=83.0, ink=(34, 28, 46), line=6.0)  # por dentro do contorno: a folga dos lados, o alto, o pé e a borda da letra
ART_PPS = 36.0  # px por stud da arte: a letra da etiqueta fica tão nítida quanto a do desenho
# as artes na face da barreira do lado da zona aberta (world.build_edges): a largura de cada chapa (a altura é a da proporção da
# arte, 2,5 por 1), o vão entre elas, o alto delas (embaixo da tábua EM BREVE do tapume, que começa em 10,3: placas.hoarding), quanto a
# face da frente delas fica na frente da face da barreira (bx - 1) e a grossura. Cabem dentro da pista (com três, z de -23,7 a 23,7): longe
# das pistas dos pedestres das calçadas
BARRIER_ART = dict(w=15.6, gap=0.3, top=8.6, front=0.8, depth=0.2)

# a terra do monte de terra (world.dirt: a cor dos blocos, que vira Color_Terra) e quanto mais escura é a camada de baixo
EARTH = (160, 110, 60)
EARTH_LAYER = 0.82

STRUCTURE_TRIS = 4000  # o guindaste e o prédio (como as construções da Task 19c)
PROP_TRIS = 1500  # a regra dos objetos de rua e placas


def art_ratio():
    """A proporção (largura / altura) das artes dos tapumes (a chapa TapumeArte e a imagem do make.py)."""
    return TAPUME["art"][0] / TAPUME["art"][1]


def title_box(zone):
    """A etiqueta do nome da zona na arte dela: (x, y, largura, altura) em partes do desenho."""
    _, _, _, x0, x1 = TITLE[zone]
    B = TITLE_BAND
    return (x0 + B["side"]) / 1000, B["top"] / 400, (x1 - x0 - 2 * B["side"]) / 1000, (B["bottom"] - B["top"]) / 400


def barrier_art(bx):
    """As chapas das artes na face da barreira (em x = bx) do lado da zona aberta: [(x, y, z, largura, altura, zona)], na ordem das
    zonas, da esquerda para a direita de quem olha a barreira da pista (para +X, a direita é +Z), com o meio de todas em z = 0."""
    A = BARRIER_ART
    w, h = A["w"], A["w"] / art_ratio()
    zones = sorted(ART)
    x = bx - 1 - A["front"] + A["depth"] / 2
    return [(x, A["top"] - h / 2, (k - (len(zones) - 1) / 2) * (w + A["gap"]), w, h, n) for k, n in enumerate(zones)]


def layer_color(c):
    """A cor da camada de baixo do monte de terra (Color_Camada) para a terra de cor c."""
    return tuple(round(v * EARTH_LAYER) for v in c)


def crane_box(h=CRANE["h"]):
    """A caixa (min, max) do guindaste em blocos com a torre de altura h, no frame da âncora (o pé da base em y = 0)."""
    top = CRANE["base"][1] + h
    return (-16.0, 0.0, -4.0), (30.0, top + 7.2, 4.0)


def crane_scale(h):
    """A escala (x, y, z) da âncora do guindaste com a torre de altura h: só o Y estica, para o alto da torre (2 + h)."""
    return 1.0, (CRANE["base"][1] + h) / (CRANE["base"][1] + CRANE["h"]), 1.0


def scaffold_levels(h):
    return int(h // 6)


def scaffold_planks(h):
    """As alturas (do pé) do meio das tábuas de cada andar do andaime de altura h, como world.scaffold."""
    n = scaffold_levels(h)
    return [lv * h / (n + 1) for lv in range(1, n + 1)]


def scaffold_top(h):
    """A altura (do pé) do topo da tábua de cima do andaime de altura h (as tábuas têm 0,3), onde o operário pisa."""
    return scaffold_planks(h)[-1] + 0.15


def _scaffold_box(h):
    w, d = SCAFFOLD["w"], SCAFFOLD["d"]
    return (-w / 2 - 0.25, 0.0, -d / 2 - 0.25), (w / 2 + 0.25, h, d / 2 + 0.25)


def _skeleton_box(floors):
    w = SKELETON["w"]
    return (-w / 2, 0.0, -w / 2), (w / 2, floors * SKELETON["floor"] + 0.4, w / 2)


def _worker_box():
    lh, (bw, bh, _), hd, (cd, ch) = WORKER["legs"][1], WORKER["body"], WORKER["head"], WORKER["helmet"]
    top = lh + bh + hd - WORKER_HELMET_SINK + ch  # o capacete entra 0,3 na cabeça (world.worker)
    return (-bw / 2, 0.0, -cd / 2), (bw / 2, round(top, 6), cd / 2)


def worker_hitbox():
    """A Hitbox do operário, no frame da âncora: o corpo inteiro em pé."""
    (lo, hi) = _worker_box()
    return (0.0, hi[1] / 2, 0.0, hi[0] - lo[0], hi[1], 1.4, False)


def _tapume_box():
    px, pw, (fw, _, fd), (_, hh, _, hy) = TAPUME["post_x"], TAPUME["post"][0], TAPUME["foot"], TAPUME["header"]
    return (-px - max(pw, fw) / 2, 0.0, -fd / 2), (px + max(pw, fw) / 2, hy + hh / 2, fd / 2)


MODELS = {
    "Guindaste": dict(box=crane_box(), solids=[], colors=(), loose=(), tall=1.05, tris=STRUCTURE_TRIS),
    "Tapume": dict(box=_tapume_box(), solids=[], colors=(), loose=(), tall=1.1, tris=PROP_TRIS),
    "Operario": dict(box=_worker_box(), solids=[worker_hitbox()], colors=("Capacete", "Colete", "Pele"), loose=(), tall=1.1,
                     tris=1000),
    "Cone": dict(box=((-1.0, 0.0, -1.0), (1.0, 2.9, 1.0)), solids=[], colors=(), loose=(), tall=1.1, tris=600),
    "Cavalete": dict(box=((-3.4, 0.0, -0.3), (3.4, 3.0, 0.3)), solids=[], colors=(), loose=(), tall=1.25, tris=PROP_TRIS),
    **{f"Andaime{scaffold_levels(h)}": dict(box=_scaffold_box(h), solids=[], colors=(), loose=(), tall=1.1, tris=2500)
       for h in SCAFFOLD["heights"]},
    **{f"PredioObra{int(h // SKELETON['floor'])}": dict(box=_skeleton_box(int(h // SKELETON["floor"])), solids=[],
                                                         colors=("Pilar",), loose=(), tall=1.15, tris=STRUCTURE_TRIS)
       for h in SKELETON["heights"]},
    "MonteTerra": dict(box=((-7.0, 0.0, -5.0), (7.0, 6.0, 5.0)), solids=[], colors=("Terra", "Camada"), loose=(), tall=1.25,
                       tris=PROP_TRIS),
}

SPIN = {}
RPM = {}
ALPHAS = {}


def solid_boxes(name):
    """As Hitboxes do modelo na escala 1, no frame da âncora: (cx, cy, cz, sx, sy, sz, redondo)."""
    return list(MODELS[name]["solids"])


def spin_attribute(name):
    """O valor do atributo Spin da âncora ("<rótulo>:<rpm>") ou None (nada gira nas obras)."""
    if name not in RPM:
        return None
    label, rpm = RPM[name]
    return f"{label}:{rpm:g}"
