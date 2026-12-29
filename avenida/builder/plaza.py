"""
Praça e Ferro-Velho em 3D (fase 3, Task 26; spec A.9 item 1): as medidas dos modelos do Blender (art/blender/Praca.py) num
lugar só, para o desenho, o gerador (world.build_plaza e world.build_junkshop, pelo props.structure_anchor) e os testes.

Cada modelo é desenhado na escala 1, no frame da âncora da versão em blocos de hoje (o pé da âncora em y = 0, a peça Pivot na
origem):
  FerroVelho      o Ferro-Velho (o Map.JunkShop), a âncora no pé do barraco em JUNK["at"], sem giro: a frente (o balcão)
                  para +Z, para o chafariz. O barraco de chapas remendadas (o fundo e os lados), o balcão de compra de
                  tábuas com a sucata em cima (o PromptPoint do jogo continua na peça Counter em blocos), o toldo listrado nos
                  postes, a lâmpada, a placa com a moldura dourada e a engrenagem (o texto FERRO-VELHO é do jogo: o SurfaceGui
                  da peça Title em blocos, na face de `text`), o guindaste amarelo saindo do canto de trás (CRANE) com o ímã
                  gigante (Ima, com o cabo: balança e gira devagar, Hover e Spin) em cima da pilha de carros amassados (PILE),
                  os pneus, os tambores e os caixotes
  Chafariz        o chafariz da praça em 3 níveis: a bacia grande com a borda (Borda) e a água (Agua), a coluna, a bacia do
                  meio, o pescoço e a taça de cima (onde a estátua pisa, na altura FOUNTAIN["cup"]), a água caindo de um
                  nível para o outro e os 4 esguichos (Jato)
  EstatuaMascote  a estátua dourada do mascote do jogo, personagem original: um ladrãozinho de desenho, cabeçudo, de gorro com
                  pompom, máscara e camisa listrada, erguendo o malote de dinheiro com o $ na mão direita e a outra mão na
                  cintura, num pedestal redondo; fica em cima da taça do chafariz, olhando para o nascimento (STATUE["ry"]:
                  a frente -Z do modelo vira +Z, o Spawn)
  CanteiroPraca   a floreira redonda da praça (uma de cada lado do chafariz): a borda de pedra com a faixa colorida, a terra e as
                  flores em volta (o arbusto de cima continua a âncora Arbusto de sempre)

MODELS[nome]:
  box     a caixa (min, max) da versão em blocos na escala 1, no frame da âncora (o modelo fica nela)
  solids  as Hitboxes: (cx, cy, cz, sx, sy, sz, redondo), redondo = cilindro em pé de diâmetro sx. Onde a versão em blocos
          colide (R-A9) e, no Ferro-Velho, a pilha de carros amassados (no lugar dos tambores de antes, que não colidiam: o
          jogador não atravessa a pilha que vê)
  colors  os rótulos que a âncora repinta (nenhum: as cores são as do desenho)
  loose   os rótulos do desenho que ficam fora das Hitboxes na altura de quem anda, e não colidem (como os blocos: a borda e a
          água do chafariz, as flores da floreira, a sucata, as prateleiras, os pneus, os tambores e os caixotes)
  tall    quanto o modelo pode passar da altura dos blocos (o guindaste sobe acima da placa)
  tris    limite de triângulos (a praça é a vista mais cheia do mapa, R-A16c: modelos enxutos)
  text    as áreas do texto do jogo: (eixo da normal, face em blocos, para dentro +1/-1, faixa no outro eixo do chão, faixa
          em y); a face do modelo fica 0,1 atrás
SPIN, RPM, HOVER e ALPHAS: as peças que se mexem (rótulo -> (ponto, eixo)), o atributo Spin ("<rótulo>:<rpm>"), o atributo
Hover ("<rótulo>:<studs>", a Vida no mapa sobe, desce e gira a peça) e o Alpha_<Rótulo> (a água).
"""
import math

# o chafariz: o pé (o topo do piso do meio da praça), a bacia grande (diâmetro, altura), a coluna (diâmetro, altura, do topo da
# bacia para cima) e a altura da taça de cima, onde a estátua pisa
FOUNTAIN = dict(top=0.30, basin=(22.0, 1.0), pillar=(3.0, 5.0), cup=9.5)
STATUE = dict(ry=180.0)  # a frente (-Z do modelo) olha +Z: o Spawn, de onde o jogador chega
# o Ferro-Velho: o pé do ônibus (x, z; y = world.TOP), de frente para quem nasce, estacionado na vaga dele, do lado de fora do meio-fio da praça, no vão
# entre os caminhos das bases de 240 e 270 graus. Era em (23, -30) e depois em (26, -48.5), sempre na frente de um painel de líderes (dono, 25/12: "o ferro
# velho tinha que ir mais pra tras, ta tampando os rankings"): daqui ele não tampa nenhum dos quatro para quem está em qualquer ponto da praça
# (tests/test_ranking_boards.py), sobra um stud e meio ou mais entre ele e cada caminho (tests/test_praca_nova.py), e quem corre na esteira da base de 240
# graus continua vendo o chafariz, por fora da cara dele (tests/test_bases.py): é por isso que ele não fica mais perto da praça
JUNK = dict(at=(-16.3, -73.75))
# o guindaste: o mastro no canto de trás à esquerda do barraco (x, z, lado), dentro da Hitbox do fundo; o alto do mastro, as
# vigas da lança (de baixo, de cima; a lança vai até o ímã), a ponta da torre e o carrinho na ponta da lança (de baixo, de cima)
CRANE = dict(mast=(-6.35, -3.62, 1.0), top=15.2, jib=(15.3, 16.3), peak=17.6, trolley=(14.3, 15.35))
# a pilha de carros amassados (a Hitbox): o centro (x, z) e o tamanho (x, y, z), encostada no lado direito do barraco; Task 27:
# 1,5 stud para -x (o modelo e a Hitbox juntos), para a linha reta da praça até a base de 240 graus passar livre
PILE = dict(center=(7.35, -2.1), size=(4.0, 3.4, 3.0))
# o ímã: onde ele pende (x, z: em cima da metade de fora da pilha, longe do toldo quando gira), o alto do cabo (o Pivot_Ima,
# dentro do carrinho na ponta da lança) e o alto e o pé do ímã
MAGNET = dict(at=(9.6, -2.1), cable_top=14.9, top=9.0, bottom=6.3)
# os postes da borda da praça (graus; raio 41,6), do lado das bases. Os LAMPS_OUT saíram e só sorteiam: os três do lado da avenida ficavam na frente dos painéis de
# líderes (dono: nada na frente dos rankings, nem poste) e o de 255 graus, na boca da vaga do Ferro-Velho. De noite, quem clareia são as luzes dos painéis
# (ranking.py) e as do ônibus
LAMPS = (105, 135, 165, 195, 255, 30, 75, 285, 225)
LAMPS_OUT = (30, 75, 285, 255)
# as 2 floreiras redondas: o pé, o raio na praça, os ângulos e o tamanho (diâmetro, altura)
PLANTER = dict(y0=0.25, r=29.5, angles=(45, 225), d=7.0, h=1.0)

# a praça nova (25/12, pedido do dono: "a praça faz bem mais feita também"; o desenho é do art/blender/PracaNova.py). O piso é uma superfície só,
# na altura dos cilindros que colidem (levels, de fora para dentro: o meio-fio, a linha de barro, o calçadão, a rosa dos ventos e o mármore)
#   curb e curb_top  o meio-fio: de que raio a que raio, e o alto da pedra; stone = quantos graus cada pedra; joint = a junta (studs)
#   exits            as saídas {graus: meia abertura do meio-fio}: a avenida (0, larga como a rua) e os sete caminhos das bases
#   walk             o calçadão: o raio de dentro e o de fora; bands ondas escuras de band studs, waves idas e voltas na volta inteira, amp de altura,
#                    shore de folga nas beiradas, smooth pontos por onda
#   star             a rosa dos ventos: raio de dentro e de fora; long e short = a ponta das quatro grandes e das outras oito; valley = o fundo entre elas
#   gold             onde começa o friso de ouro em volta do mármore do chafariz; spawn = (x, z, raio) do aro em volta do disco da estrela
#   lights           quantas luzinhas na linha de barro (acendem de noite)
PISO = dict(levels=(0.10, 0.15, 0.20, 0.25, 0.30), curb=(43.2, 45.1), curb_top=0.24, stone=7.5, joint=0.07,
            exits={0: 30.0, **{a: 7.0 for a in (90, 120, 150, 180, 210, 240, 270)}}, walk=(31.7, 42.6), bands=3, band=1.5, waves=18, amp=1.2, shore=0.35, smooth=12,
            star=(15.6, 31.0), long=30.3, short=27.0, valley=20.5, gold=15.0, spawn=(0.0, 28.0, 5.05), lights=24, tris=9000)
# a vaga do Ferro-Velho: o chão de pedra encostado no lado de fora do meio-fio, onde o ônibus está estacionado (desenhado junto com o piso, no PisoPraca2).
# Fica no vão entre os caminhos das bases de 240 e 270 graus, e o lado esquerdo dela segue o caminho de 240
#   bus     o ônibus que para nela (o meio dele)
#   opens   de que ângulo a que ângulo o meio-fio da praça fica rente, na frente dela
#   points  os cantos dela (x, z), da ponta esquerda da abertura, pelo fundo, até a direita; corner = o raio de cada um
#   top     a altura do que se pisa (a da beira da praça e a do pé do ônibus); curb e curb_top = a largura e o alto da pedra em volta; stones = quantas
#   line    a linha de barro por dentro da pedra; columns e slab = as fileiras de lajes e o comprido de cada uma; joint = a junta
#   under   (x0, x1, z0, z1) no quadro do ônibus: o que ele esconde; as lajes dali não têm beirada
VAGA = dict(bus=JUNK["at"], opens=(247.5, 262.5), points=((-27.6, -59.58), (-27.6, -82.8), (-5.75, -82.8)), corner=(6.0, 4.5, 4.5),
            top=0.10, curb=0.8, curb_top=0.29, stones=12, line=0.5, columns=6, slab=4.0, joint=0.09, under=(-9.0, 6.6, -6.9, -0.2))
# a de antes (até 29/12), na frente dos painéis de líderes: é a do modelo PisoPraca, o da versão no ar, que não se exporta de novo
VAGA_ANTES = VAGA | dict(bus=(26.0, -48.5), opens=(285.0, 315.0), points=((14.0, -57.9), (37.2, -57.9), (37.2, -47.5)), corner=(4.5, 4.5, 6.0), stones=11)


def bay_floor():
    """O que segura a pessoa na vaga: três lajes (x, z, largura, fundo, giro em graus) que juntas são o desenho dela, sem sobrar para fora. A da direita
    e a do fundo são retas; a da esquerda segue o caminho da base de 240 graus. São as do Config.Map.ShopBay (quem compra está na praça)."""
    r, a = PISO["curb"][1], math.radians(VAGA["opens"][0])
    (x0, z0), ((kx, kz), (_, back), (right, _)) = (r * math.cos(a), r * math.sin(a)), VAGA["points"]
    long, turn = math.hypot(x0 - kx, z0 - kz), math.atan2(x0 - kx, z0 - kz)
    wide = (right - x0) / math.cos(turn)  # até encostar no lado direito
    return [((x0 + right) / 2, (z0 + back) / 2, right - x0, z0 - back, 0.0),
            ((x0 + kx) / 2 + wide / 2 * math.cos(turn), (z0 + kz) / 2 - wide / 2 * math.sin(turn), wide, long, math.degrees(turn)),
            ((kx + x0) / 2, (kz + back) / 2, x0 - kx, kz - back, 0.0)]


# o banco em arco, que segue a volta da praça: radius o raio do meio do assento, half meia largura (graus), seat a altura do assento e back a do encosto
#   box: a Hitbox (largura, altura, fundo) e shift o quanto ela recua do meio do assento. Nos vãos entre os caminhos: angles (o de 135 graus é do Barão
#   Toucinho, o de 255 é a boca da vaga do Ferro-Velho e os outros dois ficaram vazios: a praça respira)
BANCO = dict(radius=37.4, half=6.2, seat=1.55, back=3.45, box=(7.6, 1.6, 2.0), shift=0.15, angles=(105, 165, 195, 225), tris=1800)
# o caminho da praça até o portão de cada base (o comprido é o Z do modelo; o +Z é a praça), na altura dos blocos que colidem (world.py): lajes de
# ponta redonda no meio e o meio-fio baixo dos lados. slab = o comprido de cada fileira, joint = a junta, half = meia largura das lajes, curb = de que x
# a que x vai a pedra do lado, stone = o comprido dela
CAMINHO = dict(length=80.0, top=0.10, half=3.98, slab=4.0, joint=0.09, curb=(4.02, 4.72), curb_top=0.29, stone=8.0, tris=1500)

STRUCTURE_TRIS = 4000

MODELS = {
    "FerroVelho": dict(
        box=((-11.0838, 0.0, -3.9), (12.4, 13.0, 4.5)),
        solids=[(0.0, 4.05, -3.5, 14.0, 7.9, 0.8, False),
                *[(k * 6.4, 4.2, -0.9, 0.8, 7.8, 5.4, False) for k in (-1, 1)],
                (0.0, 1.6, 1.5, 13.0, 3.2, 2.4, False),
                *[(k * 7.2, 4.0, 4.0, 0.5, 8.0, 0.5, False) for k in (-1, 1)],
                (PILE["center"][0], PILE["size"][1] / 2, PILE["center"][1], *PILE["size"], False)],
        colors=(), loose=("Ima", "Sucata", "Prateleira", "Pneu", "Tambor", "Caixote", "Chapa"), tall=1.4, tris=6000,
        text=[("z", -2.4, -1, (-6.5, 6.5), (10.1, 12.7))]),
    "Chafariz": dict(
        box=((-11.25, 0.0, -11.25), (11.25, FOUNTAIN["cup"], 11.25)),
        solids=[(0.0, FOUNTAIN["basin"][1] / 2, 0.0, FOUNTAIN["basin"][0], FOUNTAIN["basin"][1], FOUNTAIN["basin"][0], True),
                (0.0, FOUNTAIN["basin"][1] + FOUNTAIN["pillar"][1] / 2, 0.0, FOUNTAIN["pillar"][0], FOUNTAIN["pillar"][1],
                 FOUNTAIN["pillar"][0], True)],
        colors=(), loose=("Borda", "Jato"), tall=1.05, tris=STRUCTURE_TRIS, text=[]),
    "EstatuaMascote": dict(box=((-1.05, 0.0, -1.05), (1.6, 5.75, 1.05)), solids=[], colors=(), loose=(), tall=1.15, tris=3000,
                           text=[]),
    "CanteiroPraca": dict(
        box=((-PLANTER["d"] / 2, 0.0, -PLANTER["d"] / 2), (PLANTER["d"] / 2, 1.06, PLANTER["d"] / 2)),
        solids=[(0.0, PLANTER["h"] / 2, 0.0, PLANTER["d"], PLANTER["h"], PLANTER["d"], True)],
        colors=(), loose=("Flor", "Flor2", "Flor3", "Miolo", "Folha"), tall=1.7, tris=1200, text=[]),
}

# a água da Vida no mapa (Task 24). As bordas do modelo Chafariz (art/blender/Praca.py), no frame dele: (raio, altura) da
# borda da taça de cima (em volta dos pés da estátua), da borda da bacia do meio e do bico dos 4 esguichos; o raio de dentro da
# bacia grande (a água acaba nele)
RIMS = dict(cup=(1.9, 9.42), plate=(4.72, 6.95), nozzle=(6.4, 1.12), basin=10.45)
# os jatos: (estilo, raio, altura, ângulo em graus em volta do Y, alcance, subida, queda), no frame do modelo. O jato sai da boca
# (raio, altura, ângulo) e vai `alcance` studs no chão para fora (alcance > 0) ou para a coluna (< 0), subindo `subida` acima
# da boca e acabando `queda` abaixo dela (o arco de água na gravidade, o WorldLifeRules.Jet). O gerador põe um Attachment Jato
# por jato na Anchor do chafariz; a tela (WorldLife, atributo Fountain) faz as gotas (ParticleEmitter) e o fio d'água (Beam)
# de cada um. Nenhum passa pela estátua (ela fica em cima da taça) e todos caem dentro da bacia grande.
#   Esguicho  o arco dos 4 esguichos da bacia grande até a coluna (o arco Jato do modelo)
#   Taca      em volta dos pés da estátua: da borda da taça, para fora, caindo na bacia do meio
#   Cortina   as gotas descendo a cortina d'água da bacia do meio (6 das 12 fitas do modelo) até a bacia grande
#   Bacia     os repuxos na água da bacia grande, entre os esguichos
JETS = [
    *[("Esguicho", 6.3, 1.4, 45.0 + 90.0 * k, -4.2, 1.55, 0.2) for k in range(4)],
    *[("Taca", 1.98, 9.45, 60.0 * k, 1.6, 0.8, 2.5) for k in range(6)],
    *[("Cortina", 4.78, 6.95, 15.0 + 60.0 * k, 1.1, 0.0, 5.9) for k in range(6)],
    *[("Bacia", 8.6, 1.0, 22.5 + 45.0 * k, 0.5, 3.0, 0.0) for k in range(8)],
]

SPIN = {"FerroVelho": {"Ima": ((MAGNET["at"][0], MAGNET["cable_top"], MAGNET["at"][1]), (0.0, 1.0, 0.0))}}
RPM = {"FerroVelho": ("Ima", 2.0)}
HOVER = {"FerroVelho": ("Ima", 0.4)}
ALPHAS = {"Chafariz": {"Agua": 0.3, "Jato": 0.35}}


def solid_boxes(name):
    """As Hitboxes do modelo na escala 1, no frame da âncora: (cx, cy, cz, sx, sy, sz, redondo)."""
    return list(MODELS[name]["solids"])


def spin_attribute(name):
    """O valor do atributo Spin da âncora ("<rótulo>:<rpm>") ou None."""
    if name not in RPM:
        return None
    label, rpm = RPM[name]
    return f"{label}:{rpm:g}"


def hover_attribute(name):
    """O valor do atributo Hover da âncora ("<rótulo>:<studs>", quanto sobe e desce) ou None."""
    if name not in HOVER:
        return None
    label, amp = HOVER[name]
    return f"{label}:{amp:g}"


# ---- o Ferro-Velho de agora: o ônibus velho que virou loja (art/blender/FerroVelho.py), no frame da mesma âncora (JUNK, no topo da praça, sem giro):
# +Z é a praça, -X é a cara do ônibus. O barraco de antes (MODELS["FerroVelho"], ali em cima) saiu do mapa; os números dele ficam porque o Praca.py
# ainda sabe desenhá-lo.
RETIRED = ("FerroVelho",)
SHOP_FRONT = 0.35  # o z da lateral do ônibus que olha para a praça
SHOP_WINDOW = dict(x=(-3.4, 6.4), y=(3.45, 7.9))  # o vão da loja nessa lateral
# o balcão: um pedaço da lateral deitado. O PromptPoint (o ponto do aviso de comprar, no quadro da peça) fica no mesmo lugar do ônibus de sempre
COUNTER = dict(center=(1.6, 1.6, 1.5), size=(10.0, 3.2, 2.4), prompt=(-1.6, 2.6, 1.4))
# a porta dobrável, na ponta esquerda: PortaA é a folha da esquerda de quem olha, PortaB a da direita; cada uma gira em Y na borda de fora dela
DOOR = dict(x=(-6.9, -4.2), y=(0.95, 7.35), hinges=dict(PortaA=(-6.85, 0.95, 0.42), PortaB=(-4.25, 0.95, 0.42)), axis=(0.0, 1.0, 0.0),
            step=((-6.75, 0.0, 0.35), (-4.35, 0.55, 1.55)))
# o guindaste de agora: a torre no teto, a ponta da lança e o ímã (o meio, a altura do prato e o que ele carrega), por cima da pilha
SHOP_CRANE = dict(base=(3.1, 10.05, -4.7), tip=(8.5, 16.4, -2.3))
SHOP_MAGNET = dict(at=(8.5, -2.3), top=8.6, bottom=5.7)
# drawn: quantos triângulos o desenho pode ter antes do que ninguém vê sair (o que vale no jogo é o `tris`)
# a sombra dele no chão (x, z), a volta toda: a cara, o canto do para-choque, o degrau, o balcão e a pilha (medida no OnibusSucata.fbx)
BUS_OUTLINE = ((-9.51, -5.61), (-8.95, -6.83), (-5.6, -7.59), (4.6, -7.59), (6.88, -7.04), (9.56, -2.81), (9.68, -2.3), (9.37, -0.8), (6.25, 2.73), (5.85, 2.93),
               (-2.65, 2.93), (-7.98, 1.52), (-9.24, 0.51))
MODELS |= {
    "OnibusSucata": dict(
        box=((-9.52, 0.0, -7.22), (9.65, 16.741, 2.9)),
        # o ônibus é uma caixa só, da cara à traseira e até o teto: fecha também o vão da porta e a loja atrás do balcão (ninguém anda para dentro
        # do ônibus de verdade). Na frente dela, só o balcão
        solids=[(-1.25, 4.95, -3.45, 16.4, 9.9, 7.7, False),
                (*COUNTER["center"], *COUNTER["size"], False),
                (PILE["center"][0], PILE["size"][1] / 2, PILE["center"][1], *PILE["size"], False)],
        colors=(), loose=("Ima", "Degrau"), tall=1.05, tris=9000, drawn=9900, text=[],
        top=((-3.6, 3.2, 0.3), (6.8, 9.0, 3.0))),  # em cima do balcão: a balança, a campainha e o toldo ficam fora das Hitboxes
}
SPIN["OnibusSucata"] = {"Ima": ((SHOP_MAGNET["at"][0], SHOP_CRANE["tip"][1], SHOP_MAGNET["at"][1]), (0.0, 1.0, 0.0)),
                        **{leaf: (point, DOOR["axis"]) for leaf, point in DOOR["hinges"].items()}}
RPM["OnibusSucata"] = ("Ima", 2.0)
HOVER["OnibusSucata"] = ("Ima", 0.4)
ALPHAS["OnibusSucata"] = {"NomeEn": 1.0}  # o nome em letras 3D nos dois idiomas: a tela (WorldSigns) mostra o da pessoa

# ---- o gambá que vende (GambaSucata), no quadro dele: a origem no chão, entre os pés, a frente para -Z e o BracoE no lado +X. Os pontos de giro das
# peças que se mexem (os nomes são os da cena, Config.JunkShop.Joints): o pescoço, as têmporas (os óculos giram ali), a raiz do rabo e os ombros.
# Down: quantos graus os óculos descem, da testa até os olhos
GAMBA = dict(Neck=(0.0, 2.84, -0.02), Temple=(0.0, 3.79, -0.04), Rabo=(-0.12, 1.05, 0.52), BracoE=(0.68, 2.46, 0.02), BracoD=(-0.68, 2.46, 0.02), Down=55.0)
VENDOR = dict(at=(3.2, 1.2, -1.4), giro=180.0)  # onde ele fica no mapa, no frame da JUNK: atrás do balcão, em cima de um caixote, de cara para a praça
