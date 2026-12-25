"""
Cidade Neon caprichada (fase 3, Task 21; spec A.6e e A.6h): as medidas dos modelos do Blender (art/blender/Neon.py) num lugar
só, para o desenho, o gerador (props.py, chamado pelo world.py) e os testes.

Cada modelo é desenhado na escala 1, no frame da âncora da versão em blocos (a peça Pivot na origem, a frente para -Z):
  Holograma1..3  o holograma do telhado de um prédio de neon (diamante, raio e estrela): o projetor redondo no telhado (o pé
                 da âncora em y = 0), o feixe de luz (Feixe, translúcido) e o Holo (o desenho de neon translúcido com o anel
                 em volta) que gira (Spin) e sobe e desce (Hover) em volta do eixo Y em HOLO["center"]
  BarracaLanche  a barraquinha de lanche de rua (frente -Z para a pista): o carrinho com as rodas e o balcão (a Hitbox), os 4
                 postes (Poste), o toldo listrado (Toldo, a âncora repinta a listra colorida), as lanternas penduradas
                 (Lanterna, neon), a comida no balcão (Comida) e o letreiro (Letreiro) com a moldura de neon (Neon); o texto
                 LANCHES é do jogo (a peça StallSign em blocos), na face da frente do letreiro
  LetreiroNeon   a moldura do letreiro de bandeira dos prédios (o BladeSign de antes): o centro da placa na origem, o
                 comprimento no X (+X sai do prédio para a pista, -X encosta nas lajes), o texto do jogo dos dois lados
                 (faces em z = +-0,25 da placa em blocos), o tubo de neon em volta (Neon, a cor do letreiro)
  VaralLuz       um trecho do varal de luzes (props.string_lights) com 4 lâmpadas: a corda de VARAL["length"] no X, de
                 ponta a ponta em y = 0 (o meio da corda na origem), o cabo curvo caindo VARAL["sag"] no meio, os bocais e as
                 lâmpadas de vidro (Vidro, translúcido) com o miolo de neon (Lampada1..4, uma peça por cor, que a âncora
                 repinta com a cor de cada uma); o varal comprido vira trechos iguais, cada um esticado (X na corda, Y na
                 queda) e inclinado ao longo da corda
  CarroVoador    o carro voador das rotas do céu (SkyRoutes, só na tela de cada jogador; não é âncora): a carroceria (Body,
                 que a rota repinta), a cúpula de vidro (Vidro), os jatos e o neon embaixo; a frente para -Z, o pé em y = 0
  Outdoor        o outdoor de poste da Cidade Neon (os Billboard* de antes): o poste (a Hitbox, o bloco que colidia), a
                 estrutura, a moldura, a tela (Tela, a cor sorteada do painel) com o texto do jogo na frente (face em z = -0,2
                 do painel em blocos), o tubo de neon embaixo (Neon) e as 3 luminárias em cima (Luz)
  Holofote       o holofote do telhado de um prédio de neon: a base redonda e a cabeça (Cabeca: o garfo e o canhão de luz
                 virado para cima, para -Z) que gira em volta do eixo Y (a Vida no mapa varre o céu com o feixe, atributo Sky)

MODELS[nome]: box (a caixa da versão em blocos na escala 1, no frame da âncora), solids (as Hitboxes: (cx, cy, cz, sx, sy, sz,
redondo)), colors (os rótulos que a âncora repinta), loose (os rótulos fora das Hitboxes na altura de quem anda), tall (quanto
o modelo pode passar da altura dos blocos), tris (limite de triângulos), text (as áreas do texto do jogo: (eixo da normal, face
em blocos, para dentro +1/-1, faixa no outro eixo do chão, faixa em y), o modelo fica 0,1 atrás). SPIN, RPM, HOVER e ALPHAS:
as peças que se mexem (rótulo -> (ponto, eixo)), o atributo Spin ("<rótulo>:<rpm>"), o atributo Hover ("<rótulo>:<studs>")
e o Alpha_<Rótulo> (o translúcido).
"""

STREET_TRIS = 1500  # a regra dos objetos de rua e placas
NEON_TRIS = 2500  # o teto da Task 21 para os outros

# Holograma: o projetor (raio, altura), o centro do Holo (gira e flutua em volta dele) e a cor de cada um
HOLO = dict(base=(2.0, 0.7), center=6.5, ball=7.0, colors={1: (46, 230, 214), 2: (255, 214, 60), 3: (255, 111, 181)})
# Barraquinha: o corpo (largura, altura, fundo e o centro em z), o toldo (largura, altura do meio, grossura, fundo), o
# letreiro (largura, altura, grossura, o centro em y e em z) e as lanternas (x, y, z, diâmetro)
STALL = dict(body=(7.2, 3.3, 4.1, -0.15), roof=(7.4, 6.9, 1.0, 4.5), sign=(5.0, 1.5, 0.3, 8.25, -1.6),
             lanterns=((-2.4, 5.9, -2.25), (0.0, 5.9, -2.25), (2.4, 5.9, -2.25)), lantern_d=0.8,
             posts=((-3.2, -1.95), (3.2, -1.95), (-3.2, 1.65), (3.2, 1.65)))
# Letreiro de bandeira: a placa em blocos (comprimento, altura, grossura) e as duas faixas de neon (comprimento, altura,
# grossura e a altura do centro), como o world.neon_tower punha
LETREIRO = dict(board=(6.0, 2.6, 0.5), neon=(6.2, 0.3, 0.6, 1.45))
# Varal: um trecho de `bulbs` lâmpadas, de `length` studs, caindo `sag` no meio (a escala Y da âncora é a queda do trecho / sag)
VARAL = dict(length=22.0, sag=0.6, bulbs=4, drop=0.45, ball=0.65, cable=0.12)
# Outdoor: o painel (largura, altura, grossura, centro em y), a moldura em blocos (atrás), o poste, o neon e as luminárias
OUTDOOR = dict(panel=(15.0, 6.0, 0.4, 17.0), frame=(16.0, 7.0, 0.4, 0.4), post=(1.0, 14.0, 1.0, 0.9), neon=(16.2, 0.3, 0.5, 13.35, -0.05),
               lamps=(-5.0, 0.0, 5.0), lamp=(0.8, 0.8, 0.8, 20.9, -1.4))
# o que os outdoors dizem: (o texto em PT, a chave do Strings), em três linhas curtas; o sorteio é o de sempre (dois por lado)
OUTDOOR_JOKES = [("ABERTO 24H\n(FECHA PRO\nALMOÇO)", "OUTDOOR_24H"), ("VOCÊ LEU?\nAGORA É\nCÚMPLICE!", "OUTDOOR_READ"),
                 ("DINHEIRO NÃO\nDÁ EM ÁRVORE.\nJÁ OLHEI!", "OUTDOOR_TREE"), ("SORRIA,\nLADRÃO! VOCÊ\nESTÁ NA TV", "OUTDOOR_TV"),
                 ("HOTEL\n3 ESTRELAS\n(2 QUEIMADAS)", "OUTDOOR_HOTEL")]
# Holofote: a base (raio, altura), a altura do eixo do canhão, o comprimento e o raio dele e o giro para cima (graus do chão)
SPOT = dict(base=(1.6, 0.6), pivot=2.0, barrel=(2.4, 0.9), tilt=70.0)  # 20 graus da vertical: o Config.WorldLife.Sky.Tilt
# Carro voador: o tamanho (largura, altura, comprimento)
FLYER = (4.4, 2.6, 8.4)

MODELS = {
    **{f"Holograma{k}": dict(box=((-3.5, 0.0, -3.5), (3.5, 10.0, 3.5)), solids=[], colors=(), loose=("Holo", "Feixe", "Base"),
                             tall=1.1, tris=NEON_TRIS, text=[]) for k in (1, 2, 3)},
    "BarracaLanche": dict(box=((-3.7, 0.0, -2.65), (3.7, 9.0, 2.0)), solids=[(0.0, 1.65, -0.15, 7.2, 3.3, 4.1, False)],
                          colors=("Toldo", "Neon"), loose=("Poste", "Lanterna", "Comida", "Toldo", "ToldoBranco"), tall=1.15, tris=NEON_TRIS,
                          text=[("z", -1.75, 1, (-2.5, 2.5), (7.5, 9.0))]),
    "LetreiroNeon": dict(box=((-3.1, -1.6, -0.3), (3.1, 1.6, 0.3)), solids=[], colors=("Neon",), loose=(), tall=1.15,
                         tris=STREET_TRIS, text=[("z", -0.25, 1, (-3.0, 3.0), (-1.3, 1.3)), ("z", 0.25, -1, (-3.0, 3.0), (-1.3, 1.3))]),
    "VaralLuz": dict(box=((-11.0033, -1.3375, -0.325), (11.0033, 0.0599, 0.325)), solids=[],
                     colors=("Lampada1", "Lampada2", "Lampada3", "Lampada4"), loose=(), tall=1.0, tris=STREET_TRIS, text=[]),
    "CarroVoador": dict(box=((-2.2, 0.0, -4.2), (2.2, 2.6, 4.2)), solids=[], colors=("Body",), loose=(), tall=1.15,
                        tris=NEON_TRIS, text=[]),
    "Outdoor": dict(box=((-8.1, 0.0, -1.8), (8.1, 21.3, 1.4)), solids=[(0.0, 7.0, 0.9, 1.0, 14.0, 1.0, False)],
                    colors=("Tela", "Neon"), loose=("Luz",), tall=1.1, tris=STREET_TRIS,
                    text=[("z", -0.2, 1, (-7.5, 7.5), (14.0, 20.0))]),
    "Holofote": dict(box=((-1.6, 0.0, -1.6), (1.6, 3.4354, 1.6)), solids=[], colors=(), loose=("Cabeca", "Base"), tall=1.25,
                     tris=STREET_TRIS, text=[]),
}

SPIN = {**{f"Holograma{k}": {"Holo": ((0.0, HOLO["center"], 0.0), (0.0, 1.0, 0.0))} for k in (1, 2, 3)},
        "Holofote": {"Cabeca": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))}}
RPM = {f"Holograma{k}": ("Holo", 8.0) for k in (1, 2, 3)}
HOVER = {f"Holograma{k}": ("Holo", 0.6) for k in (1, 2, 3)}
ALPHAS = {**{f"Holograma{k}": {"Holo": 0.3, "Feixe": 0.65} for k in (1, 2, 3)}, "CarroVoador": {"Vidro": 0.35},
          "VaralLuz": {"Vidro": 0.55}}
HOLOGRAMS = ("Holograma1", "Holograma2", "Holograma3")
SWAY = 6.0  # o varal de luzes balança (Task 24): o atributo Sway, os graus que o trecho inteiro gira em volta da corda

# Onde as coisas ficam na Cidade Neon (o world.biome_neon, depois de tudo o que sorteava antes, para não mudar o resto):
# o holograma e o holofote no telhado do prédio (no frame do modelo do prédio, na escala 1: o meio, um pouco para a frente ou
# para trás), as barraquinhas logo depois da calçada (|z| entre STALL_Z) e longe das faixas, os telões na fachada
ROOF_SPOT = dict(holo=(0.0, -2.5), spot=(0.0, 6.0), top=0.25)  # (x, z) no frame do prédio e quanto o telhado do modelo sobe
SPOT_SCALE = 1.6  # o holofote no telhado, vezes a escala do prédio (aparece da rua)
STALL_Z = (36.5, 42.0)
STALL_COUNT, HOLOGRAM_COUNT, SPOT_COUNT, SCREEN_COUNT = 4, 3, 4, 4
# o telão: a largura (fração da largura do prédio, até max), 16:9, a moldura, as grossuras, a altura do meio (fração da
# altura do prédio, pelo menos `low`: acima dos outdoors, que escondiam a tela) e os prédios que servem (pelo menos `tall`)
SCREEN = dict(width=0.58, max=14.0, ratio=9 / 16, border=0.6, depth=0.5, face=0.2, gap=0.05, mid=0.58, low=28.0, tall=38.0)
SCREENS = ("tela_1", "tela_2", "tela_3", "tela_4", "tela_5", "tela_6")  # as imagens dos telões (art/neon/telas, Shared/AssetIds)
PUDDLES = dict(count=10, d=(3.4, 7.0), z=(1.5, 20.3), thick=0.02, lift=0.005, color=(40, 44, 70), reflect=0.5, alpha=0.25)
WET = dict(reflect=0.25, color=(78, 78, 92))  # a pista da Cidade Neon molhada
# as rotas do céu dos carros voadores: (altura, velocidade, cor, pontos (x a partir do começo da zona, z)); o laço fecha. As duas
# baixas ficam a 35 studs ou mais das entradas da zona 4 (0) e da 5 (240): em cima do nome de uma zona nada voa
SKY_ROUTES = [
    (36.0, 34.0, (255, 111, 181), [(35, -8), (80, -14), (160, -8), (205, -11), (205, 11), (160, 8), (80, 14), (35, 11)]),
    (44.0, 28.0, (46, 230, 214), [(205, 5), (165, 0), (75, 5), (35, 0), (35, -19), (75, -24), (165, -19), (205, -24)]),
    (90.0, 40.0, (255, 214, 60), [(20, -161), (140, -71), (220, 51), (240, 161), (160, 111), (60, -31)]),
    (100.0, 36.0, (163, 91, 255), [(220, -181), (150, -51), (30, 71), (10, 181), (90, 121), (190, 0)]),
]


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
