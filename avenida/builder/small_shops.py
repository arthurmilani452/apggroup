"""
As lojinhas: as cinco primeiras, uma por zona (docs/superpowers/plans/2026-12-23-avenida-lojinhas.md), e as seis de 27/12, que entraram no
lugar de um prédio ou enfeite que era só cenário. Um prédio pequeno cada uma, na pasta Workspace.SmallShops, e não em Workspace.Shops: o HUD da zona, a porta de vidro, os seguranças e as contas "uma loja por zona" não mexem nelas.
Cada Model <Id> (atributos ShopId e Zone) tem:
  Hall        o piso, as três paredes e o telhado reto: ficam à vista também com os modelos
  Fachada     a âncora de Fachada<Id> (moldura, vitrines, toldo e o nome em 3D); a versão em blocos segura a colisão
  NomeIngles  a âncora do nome em inglês, no lugar do da Fachada para quem lê em inglês (nomes_ingles.py; o Arcade não precisa)
  Marco       a âncora de Telhado<Id>, o marco em cima do telhado
  Movel1/2    os dois móveis, encostados na parede do fundo
  Pedestal    três, com o anel na cor da raridade; LootItems: os itens (Comum, Raro, Épico), girando, como nas lojas grandes
  Counter, Register, FechadoSign, Alarm, FrontDoor/Center, Rooms/SalesFloor: os nomes que o servidor e a tela já usam
  Sala, Mesao, Vivo   por dentro (ROOMS): as âncoras das paredes, do teto e do piso, do balcão que se vê e do que se mexe
O mapa inteiro tem teto de peças (test_part_budget), e cada peça a mais aqui vale por cinco: a luz de cada item fica num Attachment da
âncora dele, a da sala fica no telhado, e os vidros vão até o vão da porta.
O frame de dentro é (u, y, d): u para a direita de quem sai da loja, y a partir do piso, d da parede da frente para o fundo.
Nada aqui sorteia. O mapa é montado inteiro antes, e só depois sai o enfeite que tinha o pé no terreno (clear): nenhum outro objeto
muda de lugar.
"""
import json
import os

import common
import decor
import interiors
import nomes_ingles
import shops
from common import CF, GAP
from rbxlx import Color, Inst
from swap import anchor

EDGE = 39.0  # |z| da parede da frente (a calçada acaba em 34,95)
W, H, DEPTH, T = 36.0, 13.0, 28.0, 1.0  # a caixa do prédio e a grossura das paredes (contrato dos modelos)
Y0 = shops.FLOOR_TOP  # o topo do piso, igual ao das lojas grandes
PORCH = 4.0  # o piso começa na beira da calçada
START_X = 45.0  # Config.Map.AvenueStartX

DOOR = (5.0, 10.0)  # meia largura e altura do vão da porta
WINDOW = (3.0, 10.0)  # as vitrines: de y a y (no modelo, |u| de 6,5 a 16,5)
REGISTER_D = 15.0  # o caixa (Config.SmallShop.RegisterZ = EDGE + isto)
SPOTS = (("Comum", -10.5, 9.5), ("Raro", 10.5, 9.5), ("Epico", 0.0, 20.5))  # (raridade, u, d) dos pedestais
PEDESTAL = dict(d=3.4, h=3.0, ring=0.2)
ITEM_BLOCK = (1.8, 2.4, 1.8)  # o item na versão em blocos (o contrato pede uns 2,4 de altura)
FURNITURE_U = 11.0
NIGHT_TONE = 0.66  # o quanto do branco das letras do nome sobra aceso à noite (NightLights): creme quente que se lê de longe
GOLD, DOG = (255, 204, 64), (150, 88, 48)
SEA, SEA_LIGHT, FOAM, SHARK = (24, 132, 206), (58, 182, 236), (246, 252, 255), (104, 132, 160)
BONE, COIN = (246, 236, 206), (236, 168, 38)
MARK_D = 6.0  # o meio do marco do telhado: perto da rua, com o fundo dele (até 8) em cima do telhado

NEXT_LIMITS = dict(Telhado=1500, Fachada=3000, Movel=600, Item=350, Sala=4800, Mesao=1300, Vivo=700)  # o combinado com a arte, da Surf em diante

SHOPS = {
    "Padaria": dict(
        zone=1, side=-1, start=68.5,
        wall=(255, 224, 176), trim=(196, 98, 52), floor=(236, 204, 158), roof=(178, 84, 48), counter=(150, 88, 50),
        sign="PÃO & PROSA", text=(255, 246, 226),
        items=(("PaoFrances", (232, 170, 92)), ("BoloMorango", (255, 130, 160)), ("SonhoOuro", (255, 196, 58))),
        furniture=(("VitrinePaes", (8, 4, 3), (196, 120, 66)), ("FornoPadaria", (7, 8, 4), (190, 92, 66))),
        mark=("cylx", 3.6, (13, 7), (226, 160, 82)), lamp=(255, 222, 172),
    ),
    "Sorveteria": dict(
        zone=2, side=-1, start=263.5,
        wall=(186, 240, 230), trim=(255, 132, 176), floor=(255, 236, 244), roof=(255, 148, 188), counter=(255, 176, 204),
        sign="GELA COCO", text=(255, 255, 255),
        items=(("Picole", (255, 96, 120)), ("MilkShake", (255, 196, 222)), ("SorveteDiamante", (150, 236, 255))),
        furniture=(("FreezerSorvete", (8, 4, 3), (240, 248, 255)), ("MesaSorvete", (4, 3, 4), (255, 214, 92))),
        mark=("ball", 4.6, 9.0, (255, 166, 200)), lamp=(255, 240, 236),
    ),
    "Brinquedos": dict(
        zone=3, side=-1, start=575.5,
        wall=(255, 212, 84), trim=(230, 60, 70), floor=(126, 204, 250), roof=(56, 126, 236), counter=(56, 126, 236),
        sign="PULA-PULA", text=(255, 255, 255),
        items=(("Piao", (230, 60, 70)), ("RoboCorda", (90, 200, 220)), ("UrsoGigante", (176, 112, 66))),
        furniture=(("EstanteBrinquedos", (8, 8, 2.5), (230, 60, 70)), ("TremBrinquedo", (8, 3, 3), (80, 190, 90))),
        mark=("box", 5.0, (8, 10, 6), (90, 200, 220)), lamp=(255, 240, 214),
    ),
    "Arcade": dict(
        zone=4, side=1, start=789.8,
        wall=(104, 76, 196), trim=(255, 62, 190), floor=(74, 58, 150), roof=(44, 32, 96), counter=(36, 214, 236),
        sign="ARCADE", text=(120, 250, 255),
        items=(("FichasArcade", (255, 204, 64)), ("CartuchoRaro", (120, 120, 140)), ("PeluciaGarra", (255, 130, 200))),
        furniture=(("Fliperama", (3.5, 7, 3.5), (255, 62, 190)), ("MaquinaGarra", (5, 8, 5), (36, 214, 236))),
        mark=("box", 3.6, (15, 6, 4), (240, 240, 250)), lamp=(214, 150, 255),
        glow={"Letra": (255, 214, 64), "Moldura": (96, 70, 226)},  # o nome amarelo e as vitrines roxas: o neon ciano do modelo estourava
    ),
    "Relojoaria": dict(
        zone=5, side=-1, start=1060,
        wall=(246, 240, 226), trim=(206, 162, 70), floor=(112, 72, 52), roof=(28, 62, 78), counter=(28, 62, 78),
        sign="RELOJOARIA", text=(255, 226, 150),
        items=(("Despertador", (230, 74, 64)), ("RelogioCuco", (150, 92, 54)), ("RelogioBolso", (255, 196, 58))),
        furniture=(("RelogioPendulo", (3, 9, 2.5), (120, 72, 44)), ("BalcaoRelojoeiro", (8, 4, 3), (28, 62, 78))),
        mark=("cylz", 6.4, (3, 12), (252, 250, 240)), lamp=(255, 230, 186),
    ),
    # ---- As seis de 27/12: a segunda lojinha de cada zona e a primeira do Centro Financeiro. Cada uma entrou no lugar do que ali era só cenário.
    # O que muda nelas: o nome em 3D já vem nas duas línguas dentro da Fachada (NomePt e NomeEn), sem a âncora NomeIngles das de cima; e a versão em
    # blocos é redonda (mark e blocks, as formas do _shapes), porque a loja abre antes de o modelo dela chegar.
    #   mark     o marco do telhado, no frame do Telhado<Id>: y 0 é o telhado e o -z olha a rua
    #   front    o que arredonda a fachada em blocos, no frame da loja: o rolo do toldo, em cima das vitrines, e as colunas dos cantos
    #   blocks   {móvel ou item: as formas}, no frame do modelo dele; a do móvel que leva "solid" é a que segura quem anda
    #   limits   o máximo de triângulos de cada modelo no combinado com a arte (o resto do que é por dentro também)
    #   yard     até quantos studs atrás da parede do fundo sai o que era do quintal da casa que saiu (YARD)
    #   homes    o x das casinhas do Bairro que saem junto, além das que perdem a ruazinha: a vizinha que encostava na parede da loja (198) e uma da
    #            fileira de trás (159), porque a vista mais pesada do mapa fica ali perto e, tapada pela da frente, ela pesa mais do que aparece
    #   hangs    (nome, x) do que fica do lado de fora do terreno e sai junto (estava pendurado no prédio que saiu) ou anda (slide)
    #   slide    {nome: quanto anda ao longo da avenida} do que muda de lugar em vez de sair, no lugar do SLIDE
    #   desk     o que fica em cima do balcão, na versão em blocos (o Mesao)
    #   shine    quanto da luz dos pedestais (interiors.ITEM_LIGHT) esta loja usa: na de tinta clara, a inteira lavava a cor dos itens
    "PetShop": dict(
        zone=1, side=-1, start=175,
        wall=(118, 200, 206), trim=(226, 56, 58), floor=(250, 224, 178), roof=(58, 146, 168), counter=(226, 56, 58),
        sign="PATA SUJA", text=(255, 250, 236),
        items=(("Coleira", (228, 62, 74)), ("AquarioBravo", (126, 214, 240)), ("OssoOuro", (255, 204, 64))),
        furniture=(("BanheiraPet", (8, 7, 4), (240, 248, 255)), ("CasinhasPet", (8, 8, 3.5), (226, 120, 70))),
        # o salsicha deitado, a cabeça para +x (de onde chega quem vem da praça): o corpo, o quadril, o peito, a cabeça, o focinho e o rabo
        mark=(("cylx", (-0.4, 2.6, 0), (12.4, 4.8), DOG), ("ball", (-6.6, 2.7, 0), 5.2, DOG), ("ball", (6.2, 3.0, 0), 5.6, DOG), ("ball", (8.0, 6.6, -1.8), 5.4, DOG),
              ("cylz", (8.0, 5.9, -5.0), (4.0, 2.6), (206, 150, 96)), ("ball", (8.0, 6.5, -7.1), 1.5, (44, 34, 36)), ("ball", (-9.4, 5.0, 0.4), 1.6, DOG)),
        front=(("cylx", (0, 9.5, -1.0), (34.6, 1.5), (255, 250, 236)), ("cyl", (-17.3, 6.0, -0.4), (12.0, 1.9), (116, 76, 52)), ("cyl", (17.3, 6.0, -0.4), (12.0, 1.9), (116, 76, 52))),
        blocks={
            "Coleira": (("cylz", (0, 1.25, 0), (0.7, 2.4), (228, 62, 74)), ("cylz", (0, 1.25, 0), (0.76, 1.6), (255, 244, 226)), ("ball", (0, 0.42, -0.4), 0.8, GOLD)),
            "AquarioBravo": (("ball", (0, 1.4, 0), 2.4, (150, 222, 246), "Glass", 0.55), ("ball", (0.1, 1.2, 0), 1.1, (255, 128, 48)), ("cyl", (0, 0.15, 0), (0.3, 1.5), (64, 176, 190))),
            "OssoOuro": (("cylx", (0, 1.25, 0), (1.9, 0.8), GOLD), ("ball", (-1.0, 1.25, 0), 1.25, GOLD), ("ball", (1.0, 1.25, 0), 1.25, GOLD)),
            "BanheiraPet": (("box", (0, 1.6, 0), (8, 3.2, 4), (240, 248, 255), "solid"), ("ball", (-1.7, 3.2, 0), 2.2, (255, 255, 255)), ("ball", (1.7, 3.5, -0.4), 1.3, (255, 214, 60)),
                            ("cyl", (3.3, 5.0, 1.4), (4.0, 0.5), (188, 200, 214))),
            "CasinhasPet": (("box", (0, 4.0, 0.2), (8, 8, 3.1), (226, 120, 70), "solid"), ("cylz", (-2.0, 2.2, -1.4), (0.3, 2.9), (74, 44, 40)), ("cylz", (2.0, 2.2, -1.4), (0.3, 2.9), (74, 44, 40)),
                            ("cylz", (0, 5.8, -1.4), (0.3, 2.9), (74, 44, 40))),
        },
        lamp=(236, 250, 255), yard=22.0, homes=(159.0, 198.0), limits=dict(Telhado=1300, Fachada=2800, Movel=550, Item=330, Sala=4500, Mesao=1100, Vivo=600),
    ),
    "Surf": dict(
        zone=2, side=1, start=450,
        wall=(246, 210, 142), trim=(232, 84, 58), floor=(230, 188, 126), roof=(24, 82, 146), counter=(96, 204, 206),
        sign="ONDA BRABA", text=(255, 255, 255),
        items=(("PeDePato", (255, 200, 46)), ("PranchaTubarao", (104, 132, 160)), ("ConchaPerola", (255, 160, 184))),
        furniture=(("RackPranchas", (8, 8.5, 3), (178, 118, 66)), ("AraraBoias", (8, 7.5, 3.5), (255, 128, 84))),
        # a onda vem quebrando para o -x (de onde chega quem vem da praça): o corpo, a crista que enrola e a espuma; embaixo dela, na prancha
        # amarela, o tubarão em pé, de óculos escuros
        mark=(("cylx", (0.6, 1.6, 0.6), (20.0, 3.2), SEA), ("cylz", (5.2, 5.0, 0.6), (6.6, 10.0), SEA), ("cylz", (3.0, 10.2, 0.4), (5.8, 7.4), SEA_LIGHT), ("cylz", (-1.6, 12.2, 0.2), (5.0, 4.4), SEA_LIGHT),
              ("cylz", (-5.0, 11.9, 0.0), (4.4, 3.0), SEA_LIGHT), ("ball", (-6.6, 10.9, 0.0), 2.2, FOAM), ("ball", (-3.6, 13.8, 0.2), 2.2, FOAM), ("ball", (0.8, 14.3, 0.4), 2.6, FOAM), ("ball", (-10.0, 1.5, 0.2), 2.6, FOAM),
              ("box", (-4.2, 3.5, -2.0), (8.6, 0.5, 2.4), (255, 210, 60)), ("cyl", (-3.4, 5.6, -1.9), (3.9, 2.8), SHARK), ("ball", (-3.7, 7.9, -2.1), 3.3, SHARK), ("cylx", (-5.5, 7.4, -2.2), (2.4, 2.0), SHARK),
              ("box", (-4.6, 8.5, -2.3), (1.9, 0.8, 3.3), (24, 26, 34))),
        front=(("cylx", (0, 9.5, -1.0), (34.6, 1.5), (255, 255, 255)), ("cyl", (-17.3, 6.0, -0.4), (12.0, 1.9), (255, 128, 84)), ("cyl", (17.3, 6.0, -0.4), (12.0, 1.9), (255, 128, 84))),
        blocks={
            "PeDePato": (("cylz", (-0.7, 0.85, 0), (0.35, 1.5), (255, 200, 46)), ("cylz", (0.7, 0.85, 0), (0.35, 1.5), (255, 200, 46)), ("ball", (-0.62, 1.95, 0), 0.95, (40, 60, 90)), ("ball", (0.62, 1.95, 0), 0.95, (40, 60, 90))),
            "PranchaTubarao": (("cyl", (0, 1.3, 0), (1.7, 1.0), SHARK), ("ball", (0, 2.15, 0), 1.0, SHARK), ("ball", (0, 0.45, 0), 1.0, (240, 246, 250))),
            "ConchaPerola": (("cyl", (0, 0.4, 0), (0.6, 2.2), (255, 160, 184)), ("cylz", (0, 1.45, 0.75), (0.5, 2.2), (255, 160, 184)), ("ball", (0, 1.15, -0.05), 1.0, (252, 248, 255))),
            "RackPranchas": (("box", (0, 4.2, 0.9), (8, 8.4, 1.1), (178, 118, 66), "solid"), ("cyl", (-2.6, 4.3, -0.3), (7.6, 1.8), (255, 210, 60), "solid"), ("cyl", (0, 4.3, -0.3), (7.6, 1.8), (240, 84, 84), "solid"),
                             ("cyl", (2.6, 4.3, -0.3), (7.6, 1.8), (46, 170, 230), "solid")),
            "AraraBoias": (("box", (0, 3.7, 1.2), (8, 7.4, 1.0), (20, 130, 200), "solid"), ("cylz", (-2.0, 3.0, 0.0), (1.4, 3.7), (240, 84, 84), "solid"), ("cylz", (2.0, 3.0, 0.0), (1.4, 3.7), (255, 210, 60), "solid"),
                           ("cylz", (-2.0, 3.0, -0.75), (0.2, 1.6), (20, 130, 200)), ("cylz", (2.0, 3.0, -0.75), (0.2, 1.6), (20, 130, 200))),
        },
        lamp=(255, 244, 210), limits=NEXT_LIMITS,
    ),
    "Fosseis": dict(
        zone=3, side=-1, start=696,
        wall=(190, 100, 54), trim=(36, 148, 144), floor=(222, 166, 106), roof=(150, 74, 44), counter=(190, 100, 54),
        sign="OSSO DURO", text=(255, 244, 214),
        items=(("DenteDino", (250, 240, 210)), ("OvoRachado", (196, 222, 160)), ("CranioCristal", (150, 224, 255))),
        furniture=(("MesaEscavacao", (8, 4.5, 4), (150, 96, 58)), ("EstanteFosseis", (8, 8, 3), (120, 78, 50))),
        # o esqueleto deitado no telhado, o rabo para o -x; o pescoço sobe e a cabeça passa por cima da porta, olhando a rua
        mark=(("cylx", (-3.6, 6.2, 1.0), (9.6, 1.5), BONE), ("ball", (-9.2, 5.2, 1.4), 1.7, BONE), ("ball", (-10.9, 3.9, 1.8), 1.4, BONE), ("cyl", (-7.0, 3.1, -1.4), (6.2, 1.0), BONE), ("cyl", (-4.2, 3.1, -1.8), (6.2, 1.0), BONE),
              ("cyl", (-1.4, 3.1, -1.8), (6.2, 1.0), BONE), ("ball", (1.8, 7.2, 0.4), 3.2, BONE), ("ball", (3.4, 8.8, -0.7), 3.2, BONE), ("ball", (4.5, 10.3, -2.4), 3.2, BONE), ("ball", (5.0, 11.0, -4.8), 4.6, BONE),
              ("cylz", (5.0, 10.2, -7.4), (4.0, 3.2), BONE), ("cylz", (5.0, 8.2, -6.4), (4.6, 1.3), (226, 210, 176)), ("ball", (3.3, 11.8, -6.2), 1.3, (74, 50, 40)), ("ball", (6.7, 11.8, -6.2), 1.3, (74, 50, 40))),
        front=(("cylx", (0, 9.5, -1.0), (34.6, 1.5), (250, 240, 210)), ("cyl", (-17.3, 6.0, -0.4), (12.0, 1.9), (176, 96, 56)), ("cyl", (17.3, 6.0, -0.4), (12.0, 1.9), (176, 96, 56))),
        blocks={
            "DenteDino": (("cyl", (0, 0.15, 0), (0.3, 1.9), (120, 78, 50)), ("ball", (0, 0.95, 0), 1.5, BONE), ("cyl", (0, 1.6, 0), (1.1, 1.0), BONE), ("ball", (0, 2.2, 0), 0.8, BONE)),
            "OvoRachado": (("cyl", (0, 0.15, 0), (0.3, 1.9), (230, 192, 104)), ("ball", (0, 1.35, 0), 2.1, (196, 222, 160)), ("ball", (0.3, 1.6, -0.8), 0.7, (255, 255, 255)), ("ball", (0.33, 1.6, -1.06), 0.34, (30, 28, 34))),
            "CranioCristal": (("ball", (0, 1.4, 0.2), 1.9, (150, 224, 255), "Glass", 0.25), ("ball", (0, 0.95, -0.75), 1.3, (150, 224, 255), "Glass", 0.25), ("ball", (-0.45, 1.6, -0.62), 0.5, (40, 60, 90)), ("ball", (0.45, 1.6, -0.62), 0.5, (40, 60, 90))),
            "MesaEscavacao": (("box", (0, 1.6, 0), (8, 3.2, 4), (150, 96, 58), "solid"), ("box", (0, 3.35, 0), (7.4, 0.5, 3.4), (236, 204, 140)), ("cylx", (-1.2, 3.8, -0.2), (3.4, 0.7), BONE), ("ball", (1.7, 3.9, -0.2), 1.2, BONE)),
            "EstanteFosseis": (("box", (0, 4.0, 0.6), (8, 8, 1.8), (120, 78, 50), "solid"), ("cylz", (-2.0, 5.8, -0.6), (0.9, 2.6), (222, 176, 120)), ("ball", (2.0, 5.6, -0.5), 2.0, (196, 222, 160)), ("cylz", (0.2, 2.2, -0.6), (0.9, 2.4), BONE)),
        },
        lamp=(255, 226, 170), limits=NEXT_LIMITS,
        # o carro velho e o poste torto do terreno vão para a areia vazia, um de cada lado da loja, e o banco sai da frente da vitrine
        slide={"ParkedCar": -32.0, "DesertPole": 32.5, "Bench": 32.0}, hangs=(("Bench", 730.0),),
    ),
    "Tenis": dict(
        zone=4, side=1, start=930, hangs=(("NeonLetreiro", 955.3), ("Bench", 967.0)), slide={"Bench": 33.0},  # o banco sai da frente da vitrine
        wall=(108, 205, 182), trim=(255, 122, 92), floor=(232, 180, 120), roof=(74, 60, 150), counter=(226, 90, 68),
        sign="PÉ DE VENTO", text=(255, 255, 255),
        items=(("CadarcoNeon", (84, 196, 164)), ("TenisFoguete", (240, 84, 84)), ("TenisDiamante", (170, 236, 255))),
        furniture=(("ParedeTenis", (8, 8, 2.5), (74, 62, 150)), ("ProvadorTenis", (7, 7, 4), (255, 122, 92))),
        # o tênis de cano alto com o bico para o -x: a sola redonda, o bico, o corpo, o cano, a bolinha do lado, os cadarços e a asinha branca
        mark=(("box", (0.3, 1.0, 0), (15.0, 2.0, 6.2), (250, 250, 255)), ("cyl", (-7.2, 1.0, 0), (2.0, 6.2), (250, 250, 255)), ("cyl", (7.8, 1.0, 0), (2.0, 6.2), (250, 250, 255)), ("ball", (-6.4, 3.4, 0), 5.6, (240, 218, 180)),
              ("cylx", (-1.6, 4.3, 0), (8.6, 5.6), (255, 122, 92)), ("cyl", (5.0, 6.6, 0), (9.6, 6.4), (255, 122, 92)), ("cyl", (5.0, 11.2, 0), (1.4, 7.0), (98, 190, 164)), ("cylz", (5.0, 8.4, -3.1), (0.6, 3.0), (250, 250, 255)),
              ("cylz", (-3.4, 7.1, 0), (4.8, 0.8), (250, 250, 255)), ("cylz", (-1.4, 7.4, 0), (4.8, 0.8), (250, 250, 255)), ("cylz", (0.6, 7.7, 0), (4.8, 0.8), (250, 250, 255)), ("cylx", (8.6, 9.6, -3.4), (5.6, 1.3), (255, 250, 240)),
              ("cylx", (8.0, 8.3, -3.4), (4.2, 1.2), (246, 236, 220)), ("cylx", (7.4, 7.1, -3.4), (2.8, 1.1), (236, 222, 200))),
        front=(("cylx", (0, 9.5, -1.0), (34.6, 1.5), (240, 218, 180)), ("cyl", (-17.3, 6.0, -0.4), (12.0, 1.9), (255, 122, 92)), ("cyl", (17.3, 6.0, -0.4), (12.0, 1.9), (255, 122, 92))),
        blocks={
            "CadarcoNeon": (("cyl", (0, 0.2, 0), (0.4, 1.9), (250, 250, 255)), ("cyl", (0, 1.2, 0), (1.6, 1.3), (84, 196, 164)), ("cyl", (0, 2.2, 0), (0.4, 1.9), (250, 250, 255))),
            "TenisFoguete": (("cylx", (0, 0.35, 0), (2.4, 0.7), (250, 250, 255)), ("ball", (-0.75, 0.95, 0), 1.2, (240, 84, 84)), ("cyl", (0.5, 1.3, 0), (1.7, 1.2), (240, 84, 84)), ("cylx", (1.45, 0.9, 0), (0.9, 0.7), (255, 176, 46))),
            "TenisDiamante": (("cylx", (0, 0.35, 0), (2.4, 0.7), (255, 255, 255)), ("ball", (-0.75, 0.95, 0), 1.2, (170, 236, 255), "Glass", 0.2), ("cyl", (0.5, 1.3, 0), (1.7, 1.2), (170, 236, 255), "Glass", 0.2)),
            "ParedeTenis": (("box", (0, 4.0, 0.5), (8, 8, 1.5), (74, 62, 150), "solid"), ("cylx", (-2.2, 5.9, -0.6), (2.4, 1.2), (98, 190, 164)), ("cylx", (2.0, 5.9, -0.6), (2.4, 1.2), (255, 210, 60)), ("cylx", (-2.0, 2.9, -0.6), (2.4, 1.2), (240, 84, 84)),
                            ("cylx", (2.2, 2.9, -0.6), (2.4, 1.2), (250, 250, 255))),
            "ProvadorTenis": (("box", (0, 3.5, 1.3), (7, 7, 1.4), (74, 62, 150), "solid"), ("cyl", (-2.5, 3.5, 0.0), (7.0, 1.9), (255, 122, 92), "solid"), ("cyl", (2.5, 3.5, 0.0), (7.0, 1.9), (255, 122, 92), "solid"),
                              ("cylx", (0, 1.0, -0.6), (3.2, 1.8), (250, 250, 255), "solid")),
        },
        lamp=(255, 226, 190), shine=0.55, limits=NEXT_LIMITS,
    ),
    "Antiquario": dict(
        zone=5, side=1, start=1082,
        wall=(196, 124, 72), trim=(122, 40, 58), floor=(150, 90, 56), roof=(116, 32, 54), counter=(150, 90, 56),
        sign="TREM VELHO", text=(255, 232, 178),
        items=(("VasoRachado", (92, 142, 204)), ("QuadroCapivara", (255, 204, 64)), ("CoroaRei", (255, 204, 64))),
        furniture=(("PianoVelho", (8, 6.5, 4), (104, 58, 40)), ("CristaleiraVelha", (7.5, 8.5, 3), (122, 40, 58))),
        # o gramofone: a caixa de madeira, o disco, o braço e a corneta que abre para a rua e para o -x
        mark=(("box", (3.4, 2.1, 0.4), (9.4, 3.4, 7.4), (134, 72, 46)), ("box", (3.4, 0.4, 0.4), (10.4, 0.8, 8.2), (92, 46, 32)), ("cyl", (3.4, 4.1, 0.4), (0.5, 6.6), (30, 28, 34)), ("cyl", (3.4, 4.3, 0.4), (0.5, 2.3), (214, 64, 64)),
              ("cyl", (7.0, 6.6, 1.6), (5.6, 1.0), GOLD), ("ball", (6.6, 9.4, 1.4), 1.9, GOLD), ("ball", (5.0, 10.4, 0.8), 2.6, GOLD), ("cylz", (3.4, 10.6, -0.6), (1.8, 4.0), GOLD), ("cylz", (2.4, 10.5, -2.0), (1.4, 6.6), GOLD),
              ("cylz", (1.6, 10.4, -3.1), (1.0, 9.4), (255, 214, 96)), ("cylz", (1.6, 10.4, -3.7), (0.3, 8.0), (196, 128, 36)), ("cylz", (1.8, 10.4, -3.9), (0.3, 3.4), (110, 62, 24))),
        front=(("cylx", (0, 9.5, -1.0), (34.6, 1.5), (255, 232, 178)), ("cyl", (-17.3, 6.0, -0.4), (12.0, 1.9), GOLD), ("cyl", (17.3, 6.0, -0.4), (12.0, 1.9), GOLD)),
        blocks={
            "VasoRachado": (("ball", (0, 1.0, 0), 1.9, (92, 142, 204)), ("cyl", (0, 1.95, 0), (0.7, 0.9), (92, 142, 204)), ("cyl", (0, 2.35, 0), (0.25, 1.4), (240, 246, 252)), ("box", (0.35, 1.1, -0.88), (1.0, 0.25, 0.16), (252, 240, 190))),
            "QuadroCapivara": (("box", (0, 1.35, 0.1), (2.6, 2.4, 0.3), GOLD), ("box", (0, 1.35, -0.08), (2.0, 1.8, 0.12), (120, 176, 156)), ("ball", (0, 1.3, 0.0), 1.2, (158, 102, 62)), ("ball", (0, 1.1, -0.5), 0.6, (190, 134, 86))),
            "CoroaRei": (("cyl", (0, 0.6, 0), (1.0, 2.1), GOLD), ("ball", (0, 1.05, 0), 1.7, (190, 34, 66)), ("ball", (-0.85, 1.4, 0), 0.6, GOLD), ("ball", (0.85, 1.4, 0), 0.6, GOLD), ("ball", (0, 2.0, 0), 0.7, GOLD)),
            "PianoVelho": (("box", (0, 3.2, 0.9), (8, 6.4, 2.2), (104, 58, 40), "solid"), ("box", (0, 1.45, -0.9), (7.4, 2.7, 1.7), (104, 58, 40), "solid"), ("box", (0, 2.95, -1.0), (7.0, 0.3, 1.5), (252, 246, 232)), ("box", (0, 3.15, -0.7), (6.6, 0.3, 0.8), (34, 30, 34))),
            "CristaleiraVelha": (("box", (0, 4.2, 0.5), (7.5, 8.4, 2.0), (122, 40, 58), "solid"), ("box", (0, 5.2, -0.7), (6.4, 5.0, 0.6), (210, 236, 246), "Glass", 0.55), ("cylz", (-1.5, 5.6, -0.6), (0.2, 1.9), (120, 160, 214)), ("cylz", (1.4, 4.4, -0.6), (0.2, 1.7), GOLD)),
        },
        lamp=(255, 226, 170), limits=NEXT_LIMITS,
        # a palmeira muda de canteiro, e o banco e a lixeira da calçada, que tapavam a vitrine, vão para a frente da joalheria
        # (a árvore do gramado do lado anda também: sem ela o trecho ficava ralo, test_lawn_scatter)
        slide={"RoyalPalm": -56.0, "Bench": 12.0, "Bin": 24.0, "LawnTree": -20.0}, hangs=(("Bench", 1139.0), ("Bin", 1133.0)),
    ),
    "Cambio": dict(
        zone=6, side=1, start=1288,
        wall=(142, 178, 116), trim=(255, 198, 64), floor=(206, 192, 150), roof=(62, 142, 90), counter=(176, 104, 62),
        sign="MOEDA FORTE", text=(255, 226, 120),
        items=(("Cofrinho", (255, 160, 190)), ("BarraOuro", (255, 204, 64)), ("MoedaGigante", (255, 204, 64))),
        furniture=(("CofreMoedas", (7, 8, 4), (70, 84, 96)), ("MaquinaMoedas", (5.5, 8.5, 4), (24, 104, 74))),
        # a pilha de moedas, cada vez mais torta para o -x; e duas em pé, encostadas nela
        mark=(("cyl", (1.4, 0.85, 0), (1.7, 9.0), GOLD), ("cyl", (1.9, 2.55, 0), (1.7, 9.0), COIN), ("cyl", (1.3, 4.25, 0), (1.7, 9.0), GOLD), ("cyl", (0.6, 5.95, 0), (1.7, 9.0), COIN), ("cyl", (0.9, 7.65, 0), (1.7, 9.0), GOLD),
              ("cyl", (-0.1, 9.35, 0), (1.7, 9.0), COIN), ("cyl", (-1.0, 11.05, 0), (1.7, 9.0), GOLD), ("cyl", (-2.2, 12.75, 0), (1.7, 9.0), COIN), ("cylz", (8.0, 3.4, -2.6), (1.3, 6.8), GOLD), ("cylz", (8.0, 3.4, -3.3), (0.3, 5.0), COIN),
              ("cyl", (-7.4, 0.7, -1.0), (1.4, 6.2), COIN), ("cyl", (-7.0, 2.0, -0.6), (1.2, 6.2), GOLD)),
        front=(("cylx", (0, 9.5, -1.0), (34.6, 1.5), GOLD), ("cyl", (-17.3, 6.0, -0.4), (12.0, 1.9), (246, 248, 250)), ("cyl", (17.3, 6.0, -0.4), (12.0, 1.9), (246, 248, 250))),
        blocks={
            "Cofrinho": (("ball", (0, 1.25, 0), 2.1, (255, 160, 190)), ("cylz", (0, 1.15, -1.05), (0.5, 0.85), (255, 128, 166)), ("cylx", (0, 1.7, -0.55), (1.9, 0.6), (34, 32, 44))),
            "BarraOuro": (("box", (0, 0.4, 0), (2.4, 0.8, 1.1), GOLD), ("box", (0.1, 1.2, 0.05), (2.2, 0.8, 1.0), (255, 220, 110))),
            "MoedaGigante": (("cylz", (0, 1.4, 0), (0.45, 2.7), GOLD), ("cylz", (0, 1.4, 0), (0.6, 2.0), COIN), ("cyl", (0, 0.12, 0), (0.24, 1.5), (24, 104, 74))),
            "CofreMoedas": (("box", (0, 4.0, 0.3), (7, 8, 3.3), (70, 84, 96), "solid"), ("cylz", (0, 4.3, -1.5), (0.5, 5.6), (168, 182, 194)), ("cylz", (0, 4.3, -1.8), (0.3, 2.0), GOLD)),
            "MaquinaMoedas": (("box", (0, 2.2, 0), (5.5, 4.4, 4), (24, 104, 74), "solid"), ("ball", (0, 6.3, 0), 4.3, (210, 236, 246), "Glass", 0.55), ("ball", (0, 5.8, 0), 3.1, GOLD), ("cylz", (0, 2.4, -1.95), (0.3, 1.7), GOLD)),
        },
        # o guichê, onde a arte pôs o dela: ele atende atrás do vidro
        desk=(("box", (3.15, 4.8, 14.9), (2.4, 3.1, 0.16), (210, 236, 246), "Glass", 0.6), ("cyl", (1.85, 4.8, 14.9), (3.2, 0.3), GOLD), ("cyl", (4.45, 4.8, 14.9), (3.2, 0.3), GOLD),
              ("cylx", (3.15, 6.4, 14.9), (2.9, 0.3), GOLD)),
        lamp=(240, 250, 255), limits=NEXT_LIMITS,
    ),
}
# O máximo de triângulos de cada modelo no contrato: a conta por vista usa isto enquanto o modelo não está no models.json
LIMITS = dict(Telhado=1500, Fachada=2500, Movel=700, Item=400)  # (o limits da loja, quando ela tem, vale no lugar)

# Os detalhes das paredes de fora (os modelos do DetalhesParede.py, como nas lojas grandes), que eram lisas: por lado, (modelo, distância a
# partir da frente, altura do pé); por baixo, só o primeiro bloco de cada um. Todos ficam acima da cabeça de quem passa ao lado
SIDES = {-1: (("Cartaz", 7.0, 3.4), ("JanelaLateral", 17.0, 3.2)), 1: (("JanelaLateral", 9.0, 3.2), ("ArCondicionado", 20.0, 6.0))}
# Nas de 27/12, só o detalhe da frente de cada lado: o de trás fica no fundo do vão entre dois prédios, onde da rua não se vê, e cada peça pesa no celular
SIDES_LEAN = {k: details[:1] for k, details in SIDES.items()}

# As peças que se mexem (o WorldLife, na tela): {modelo: ({rótulo: (ponto, eixo)}, os atributos da âncora)}. Os pontos são os do spin_axes
# do models.json (o test_smallshops_map.py confere): o robô acena e a corda dele gira, o relógio marca a hora do jogo e o pêndulo balança
MOVES = {
    "TelhadoBrinquedos": ({"Aceno": ((-2.9, 6.9, 0.0), (0.0, 0.0, 1.0)), "Corda": ((0.0, 12.0, 0.0), (0.0, 1.0, 0.0))},
                          dict(Sway="Aceno:15", Spin="Corda:10")),
    # os ponteiros ficam parados: o Clock do WorldLife é só da torre do relógio (test_vida.py)
    "TelhadoRelojoaria": ({"Ponteiro": ((0.0, 7.75, -1.7), (0.0, 0.0, 1.0)), "PonteiroMin": ((0.0, 7.75, -1.7), (0.0, 0.0, 1.0))}, {}),
    "RelogioPendulo": ({"Pendulo": ((0.0, 5.3, -0.15), (0.0, 0.0, 1.0))}, dict(Sway="Pendulo:9")),
}

# ---- Por dentro (o contrato das lojinhas por dentro). Três âncoras por lojinha, todas com a origem no piso, no meio da parede da frente (x = u,
# z = d para o fundo, y para cima, como a Fachada): Sala<Loja> são as paredes por dentro, o teto, o piso e o que fica encostado; Mesao<Loja> é o
# balcão que se vê (o Counter e o tampo continuam colidindo onde sempre estiveram); Vivo<Loja> é o que se mexe, a única que não some de longe.
ROOM_LIMITS = dict(Sala=5500, Mesao=1500, Vivo=900)  # triângulos por lojinha (quem tem dois Vivos divide os 900)
COUNTER_ALPHA = 0.98  # Config.Combat.WallModelAlpha: quase invisível, como a casca das lojas, e segura tiro
# {modelo: {Rótulo: transparência}} de quem não usa só o vidro de sempre (interiors.GLASS_ALPHA)
ROOM_ALPHA = {
    "MesaoPadaria": {"Vidro": 0.8},  # a vitrine do balcão: vidro quase limpo, para os bolos aparecerem
    "SalaRelojoaria": {**interiors.GLASS_ALPHA, "AvisoEn": 1.0},  # a plaquinha do cuco: em português até a tela ler o idioma (WorldSigns)
}
# Por lojinha:
#   solids  o que colide, encostado na parede (até 2,6 para dentro), que é também a versão em blocos: (nome, centro (u, y, d), tamanho, cor)
#   vivo    {modelo: o giro}. rpm: voltas por minuto; label, at e axis: o rótulo, o ponto e o eixo da peça que gira, enquanto o modelo não está
#           no models.json (depois vale o spin_axes de lá: _spin_of); rpm negativo gira ao contrário (o Spin é sempre para a frente, até 10
#           (test_vida.py): quem vira é o eixo); phase: de onde sai na volta, em graus (WorldLife, SpinPhase), para o que encaixa em outra
#           peça; block: a versão em blocos, (forma, centro, tamanho, cor), com a forma "cyl" (em pé: altura e diâmetro), "ball" (diâmetro) ou "box"
WOOD = (178, 118, 66)
ROOMS = {
    "Padaria": dict(
        solids=(("Shelf", (-16.15, 6.8, 15.0), (1.7, 0.4, 24.0), WOOD), ("Shelf", (-5.2, 6.8, 26.15), (20.2, 0.4, 1.7), WOOD),
                ("Shelf", (16.15, 6.8, 11.75), (1.7, 0.4, 17.5), WOOD), ("Sacks", (15.8, 1.5, 20.0), (2.4, 3.0, 4.6), (240, 232, 212))),
        vivo={"VivoPadaria": dict(rpm=10, label="Helice", at=(0.0, 9.9, 11.4), axis=(0.0, 1.0, 0.0),
                                  block=("cyl", (0, 9.9, 11.4), (0.2, 8.0), WOOD))}),
    "Sorveteria": dict(
        solids=(("Freezer", (15.7, 1.8, 17.1), (2.6, 3.6, 6.0), (255, 253, 246)), ("Penguin", (15.5, 4.6, 18.2), (2.2, 2.0, 2.6), (70, 88, 154)),
                ("Stools", (-15.7, 1.3, 17.7), (2.6, 2.6, 8.6), (255, 180, 188)), ("Backs", (-16.25, 4.3, 17.7), (1.5, 3.4, 8.6), (255, 127, 166)),
                ("Machine", (5.2, 4.7, 25.7), (3.4, 9.4, 2.6), (47, 201, 187)), ("Sundae", (0.0, 7.6, 26.35), (6.0, 7.6, 1.3), (165, 235, 221))),
        vivo={"VivoSorveteria": dict(rpm=10, label="Espiral", at=(5.2, 4.0, 25.4), axis=(0.0, 1.0, 0.0),
                                     block=("cyl", (5.2, 4.0, 24.2), (1.6, 1.0), (255, 250, 240)))}),
    "Brinquedos": dict(
        solids=(("Bear", (12.9, 3.9, 25.7), (5.4, 4.6, 2.6), (190, 126, 76)), ("BearHead", (12.9, 7.8, 25.8), (4.2, 3.2, 2.4), (190, 126, 76)),
                ("Rings", (-15.7, 2.1, 20.4), (2.6, 4.2, 2.6), (76, 142, 220))),
        vivo={"VivoBrinquedos": dict(rpm=2.5, label="Trem", at=(0.0, 9.55, 13.8), axis=(0.0, 1.0, 0.0),
                                     block=("box", (0, 10.0, 25.2), (6.0, 1.4, 1.4), (230, 60, 70)))}),
    "Arcade": dict(
        solids=(("RaceCar", (15.7, 1.5, 18.24), (2.6, 3.0, 4.88), (224, 70, 143)), ("RaceScreen", (15.7, 3.9, 21.45), (2.6, 7.8, 1.5), (122, 116, 210)),
                ("DancePad", (-15.7, 0.3, 18.0), (2.6, 0.6, 3.8), (122, 116, 210)), ("DanceScreen", (-15.7, 3.9, 21.05), (2.6, 7.8, 2.1), (122, 59, 146)),
                ("Rocket", (6.05, 4.6, 25.7), (3.4, 9.2, 2.6), (255, 240, 220)), ("Fish", (-6.05, 3.8, 25.7), (4.2, 7.6, 2.6), (53, 194, 207))),
        vivo={"VivoArcade": dict(rpm=4, label="Globo", at=(0.0, 10.25, 11.0), axis=(0.0, 1.0, 0.0),
                                 block=("ball", (0, 10.25, 11.0), 2.8, (214, 220, 240)))}),
    "Relojoaria": dict(
        solids=(("Armchair", (-15.7, 2.6, 18.2), (2.6, 5.2, 4.0), (207, 63, 85)), ("SideTable", (-15.9, 1.05, 14.6), (2.0, 2.1, 1.9), (116, 70, 41))),
        # as duas engrenagens têm 15 e 10 dentes e saem encaixadas: as voltas ficam na razão 2 para -3, senão um dente atravessa o outro
        vivo={"VivoRelojoaria": dict(rpm=2, phase=0, share=450, label="Engrenagem", at=(3.1, 10.7, 12.4), axis=(0.0, 1.0, 0.0),
                                     block=("cyl", (3.1, 10.7, 12.4), (0.5, 7.0), (206, 162, 70))),
              "VivoRelojoaria2": dict(rpm=-3, phase=0, share=450, label="Engrenagem", at=(-4.9, 10.7, 12.4), axis=(0.0, 1.0, 0.0),
                                      block=("cyl", (-4.9, 10.7, 12.4), (0.5, 4.6), (226, 186, 96)))}),
    # as de 27/12 (o combinado com a arte): o que está encostado, dos dois lados do meio da loja, e o que se mexe
    "PetShop": dict(
        solids=(("FoodBags", (-15.7, 1.8, 17.8), (2.6, 3.6, 7.6), (255, 190, 90)), ("FishTanks", (15.7, 3.6, 17.8), (2.6, 7.2, 7.6), (86, 178, 214))),
        vivo={"VivoPetShop": dict(rpm=8, label="Roda", at=(0.0, 8.4, 25.6), axis=(0.0, 0.0, 1.0), block=("cylz", (0, 8.4, 25.9), (1.2, 4.6), (255, 176, 66)))}),
    "Surf": dict(
        solids=(("Bench", (-15.7, 1.2, 17.8), (2.6, 2.4, 7.6), (255, 210, 60)), ("WetsuitRack", (15.9, 3.9, 17.8), (2.2, 5.4, 7.0), (44, 52, 70))),
        vivo={"VivoSurf": dict(rpm=4, label="Ciranda", at=(0.0, 10.2, 11.0), axis=(0.0, 1.0, 0.0), block=("cyl", (0, 10.2, 11.0), (0.3, 4.4), (104, 132, 160)))}),
    "Fosseis": dict(
        solids=(("Crates", (-15.7, 2.1, 17.8), (2.6, 4.2, 7.2), WOOD), ("GiantSkull", (15.7, 2.6, 17.8), (2.6, 5.2, 7.0), (246, 236, 206))),
        vivo={"VivoFosseis": dict(rpm=2, label="Voador", at=(0.0, 10.0, 11.4), axis=(0.0, 1.0, 0.0), block=("cyl", (0, 10.2, 11.4), (0.3, 5.0), (246, 236, 206)))}),
    "Tenis": dict(
        solids=(("ShoeBoxes", (-15.7, 3.4, 17.6), (2.6, 6.8, 7.2), (255, 176, 46)), ("SkateRamp", (15.7, 1.6, 17.6), (2.6, 3.2, 7.6), (178, 118, 66))),
        vivo={"VivoTenis": dict(rpm=3, label="Par", at=(0.0, 9.8, 11.0), axis=(0.0, 1.0, 0.0), block=("ball", (0, 9.8, 11.0), 2.0, (98, 190, 164)))}),
    "Antiquario": dict(
        solids=(("OldSofa", (-15.7, 2.3, 17.8), (2.6, 4.6, 7.4), (150, 60, 74)), ("Trunks", (15.7, 2.6, 17.8), (2.6, 5.2, 7.0), (134, 84, 50))),
        vivo={"VivoAntiquario": dict(rpm=6, label="Bailarina", at=(0.0, 8.0, 25.4), axis=(0.0, 1.0, 0.0), block=("cyl", (0, 8.0, 25.4), (2.6, 1.6), (255, 170, 190)))}),
    "Cambio": dict(
        solids=(("MoneyBags", (-15.7, 1.9, 17.8), (2.6, 3.8, 7.2), (196, 168, 116)), ("GoldBars", (15.7, 1.7, 17.8), (2.6, 3.4, 7.2), (255, 204, 64))),
        vivo={"VivoCambio": dict(rpm=6, label="Moeda", at=(0.0, 8.8, 25.2), axis=(0.0, 1.0, 0.0), block=("cylz", (0, 8.8, 25.2), (0.6, 3.4), (255, 204, 64)))}),
}
BACKWARDS = {name for room in ROOMS.values() for name, move in room["vivo"].items() if move["rpm"] < 0}
_MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art", "blender", "out", "models.json")


def _axes_of(name):
    """{rótulo: (ponto, eixo)} das peças que se mexem no modelo `name` (o spin_axes do models.json); {} sem o modelo lá."""
    if not os.path.exists(_MODELS):
        return {}
    with open(_MODELS, encoding="utf-8") as f:
        row = next((row for row in json.load(f) if row["name"] == name), {})
    return {k: (tuple(v["point"]), tuple(v["axis"])) for k, v in (row.get("spin_axes") or {}).items()}


def _spin_of(name, spec):
    """({rótulo: (ponto, eixo)}, os atributos da âncora) do Vivo `name`: o spin_axes do models.json ou, sem o modelo, o da tabela ROOMS."""
    parts = _axes_of(name) or {spec["label"]: (spec["at"], spec["axis"])}
    if name in BACKWARDS:
        parts = {k: (point, tuple(-a + 0.0 for a in axis)) for k, (point, axis) in parts.items()}
    first = spec["label"] if spec["label"] in parts else next(iter(parts))
    return parts, dict(Spin=f"{first}:{abs(spec['rpm'])}", **({"SpinPhase": spec["phase"]} if "phase" in spec else {}))


MOVES.update({name: _spin_of(name, spec) for room in ROOMS.values() for name, spec in room["vivo"].items()})

# O que se mexe no marco das seis de 27/12: aqui fica só o jeito (graus do balanço, voltas por minuto); o ponto e o eixo são os do modelo. Sem o
# modelo no models.json não há peça para mexer
MARK_MOVES = {
    "TelhadoPetShop": dict(Sway={"Rabo": 14}),
    "TelhadoSurf": dict(Sway={"Tubarao": 6}),
    "TelhadoFosseis": dict(Sway={"Queixo": 7}),
    "TelhadoTenis": dict(Sway={"AsaA": 12, "AsaB": 12}),
    "TelhadoAntiquario": dict(Spin={"Disco": 6}),
    "TelhadoCambio": dict(Sway={"Topo": 4}),
}


def _mark_moves(name, ways):
    axes = _axes_of(name)
    attrs = {way: ",".join(f"{label}:{much}" for label, much in rows.items() if label in axes) for way, rows in ways.items()}
    return {label: axes[label] for rows in ways.values() for label in rows if label in axes}, {way: text for way, text in attrs.items() if text}


MOVES.update({name: _mark_moves(name, ways) for name, ways in MARK_MOVES.items() if _axes_of(name)})

# O enfeite que sai do terreno (clear): o que tem o pé no prédio, com esta folga, e o móvel da calçada na frente do vão da porta
CLEAR = dict(margin=1.0, door=5.5, walk=25.0)
HOME = ("House", "Mailbox", "PicketFence", "Hedge")  # o que é de uma casinha do Bairro, e o terreno dela a partir da porta:
HOME_LOT = (13.0, -9.0, 16.0)  # para cada lado (meio passo da fileira), para a rua e para trás
# triângulos de cada nome em 3D na fachada de duas línguas (letters), quando o modelo ainda não chegou: a tela desenha um nome só. Era 700, um palpite de
# antes da arte; os nomes saíram com 264 a 599 e a fachada usou a diferença (a mais cheia desenha 2.617). Quem segura o que aparece é a vista inteira, com
# o peso de verdade de cada modelo (VIEW_CAP, test_builder: a pior vista, a da Pata Suja, segue uns 33.000 abaixo dos 600.000)
LETTERS = 350
YARD = ("FlowerBed", "Flowers")  # as flores do quintal de uma casinha que saiu: sem a casa, ficavam soltas atrás da loja
PAINT = ("ParkingLine",)  # as vagas pintadas do estacionamento são peças soltas, não um Model
SLIDE = {"RoyalPalm": 16.0}  # este não sai: anda isto ao longo da avenida (o Bairro Nobre tem de ter as sete palmeiras-imperiais)
# o holograma do telhado de um prédio de neon que saiu fica: o neon_chao.calm, que roda depois, leva cada um para outro prédio do quarteirão dele
MOVED_LATER = {"Hologram"}
CANOPY = {"Palm": 7.0, "BeachUmbrella": 4.5, "BeachChair": 4.0}  # e o do lado de fora cuja copa entraria pelo prédio: o raio dela


def center_x(sid):
    return START_X + SHOPS[sid]["start"]


def footprint(sid):
    """(cx, cz, largura, profundidade) do terreno no chão: o prédio e o piso da frente, até a calçada."""
    return center_x(sid), SHOPS[sid]["side"] * (EDGE + (DEPTH - PORCH) / 2), W, DEPTH + PORCH


def _limit(sid, kind):
    """O máximo de triângulos de um tipo de modelo na lojinha: o limits dela ou, sem ele, o de todas."""
    return SHOPS[sid].get("limits", {}).get(kind) or LIMITS.get(kind) or ROOM_LIMITS[kind]


def bilingual(sid):
    """O nome em 3D da lojinha vem nas duas línguas dentro da Fachada (as de 27/12)? As cinco primeiras têm o inglês à parte (nomes_ingles.py)."""
    return "limits" in SHOPS[sid]


def rooms(sid):
    """{modelo: o máximo de triângulos} do que fica por dentro da lojinha: a Sala, o Mesao e o Vivo."""
    out = {f"{kind}{sid}": _limit(sid, kind) for kind in ("Sala", "Mesao")}
    out.update({name: spec.get("share", _limit(sid, "Vivo")) for name, spec in ROOMS[sid]["vivo"].items()})
    return out


def model_names(sid):
    """{modelo do Blender: o máximo de triângulos dele} da lojinha."""
    spec = SHOPS[sid]
    out = {f"{kind}{sid}": _limit(sid, kind) for kind in ("Telhado", "Fachada")}
    out.update({name: _limit(sid, "Movel") for name, _, _ in spec["furniture"]})
    out.update({name: _limit(sid, "Item") for name, _ in spec["items"]})
    out.update(rooms(sid))
    return out


def max_triangles():
    """{modelo: máximo de triângulos do contrato} de todas as lojinhas."""
    return {name: limit for sid in SHOPS for name, limit in model_names(sid).items()}


def letters():
    """{fachada das de 27/12: quanto pesa, no mínimo, o nome em cada língua}: as duas moram no mesmo modelo e a tela mostra uma só (WorldSigns), então
    a conta da vista desconta a outra."""
    return {f"Fachada{sid}": {"Pt": LETTERS, "En": LETTERS} for sid in SHOPS if bilingual(sid)}


def _at(sid, u, y, d):
    s = SHOPS[sid]["side"]
    return center_x(sid) + s * u, Y0 + y, s * (EDGE + d)


def item_y():
    """O tampo do pedestal com o anel, a partir do piso: onde fica a base do item."""
    return PEDESTAL["h"] + PEDESTAL["ring"]


def loot_spots():
    """Os lugares dos itens das lojinhas, como o shops.loot_spots() das grandes: vira o Shared/SmallLootSpots.luau."""
    out = []
    for sid, spec in SHOPS.items():
        for slot, ((rarity, u, d), (name, _)) in enumerate(zip(SPOTS, spec["items"]), 1):
            out.append(dict(ShopId=sid, Slot=slot, Rarity=rarity, Item=name, Position=_at(sid, u, item_y(), d)))
    return out


def loot_luau():
    """O texto do módulo Shared/SmallLootSpots.luau (gerado pelo build.py)."""
    return "\n".join([
        "--!strict",
        "-- GERADO pelo avenida/builder/build.py da tabela SHOPS do avenida/builder/small_shops.py: não edite aqui (mude a tabela e",
        "-- rode o build.py; o pytest confere que este arquivo é igual à tabela).",
        "--",
        "-- Os lugares dos itens das lojinhas (Config.SmallShops), no formato do Shared/LootSpots: três por lojinha, sem Lendário. O modelo",
        "-- do Blender de cada item tem o nome do item, sem o \"Item\" na frente que os das lojas grandes levam.",
        "local LootSpots = require(script.Parent.LootSpots)",
        "",
        "local SmallLootSpots: { LootSpots.Spot } = {",
        *[interiors.spot_row(r) for r in loot_spots()],
        "}",
        "",
        "return SmallLootSpots",
        "",
    ])


# ------------------------------------------------------------------ o terreno

def _spot_of(inst):
    """(x, z) da Anchor de um Model, ou do meio de uma peça."""
    part = inst.find("Anchor") if inst.cls == "Model" else inst
    frame = part.props.get("CFrame") if part else None
    return (frame.p[0], frame.p[2]) if frame else None


def _forget(inst):
    """Tira das contas do build (common.BOXES e common.ANCHORS) tudo o que está dentro de `inst`."""
    frame = inst.props.get("CFrame")
    if frame is not None:
        entry = next(b for b in common.BOXES if b[0] == inst.name and all(abs(a - b_) < 1e-6 for a, b_ in zip(b[1], frame.p)))
        common.BOXES.remove(entry)
        if inst.name == "Anchor":
            common.ANCHORS.remove(next(a for a in common.ANCHORS if all(abs(p - q) < 1e-6 for p, q in zip(a[1], frame.p))))
    for child in inst.children:
        _forget(child)


def _slide(inst, dx):
    """Leva `inst`, com tudo o que tem dentro, `dx` studs ao longo da avenida, também nas contas do build."""
    frame = inst.props.get("CFrame")
    if frame is not None:
        x, y, z = frame.p
        moved = (x + dx, y, z)
        i = next(i for i, b in enumerate(common.BOXES) if b[0] == inst.name and all(abs(a - b_) < 1e-6 for a, b_ in zip(b[1], frame.p)))
        common.BOXES[i] = (common.BOXES[i][0], moved, *common.BOXES[i][2:])
        if inst.name == "Anchor":
            i = next(i for i, a in enumerate(common.ANCHORS) if all(abs(p - q) < 1e-6 for p, q in zip(a[1], frame.p)))
            common.ANCHORS[i] = (common.ANCHORS[i][0], moved, *common.ANCHORS[i][2:])
        inst.props["CFrame"] = CF(*moved, frame.r)
    if getattr(inst, "spec", None):  # o carro parado: o carros.grow, que roda depois, parte daqui
        inst.spec["x"] += dx
    for child in inst.children:
        _slide(child, dx)


def _in_lot(name, x, z):
    """A lojinha em cujo terreno fica o enfeite `name` com o pé em (x, z) (o pé, ou a copa dele), ou na calçada, na frente da porta dela; None
    se nenhuma."""
    if name in MOVED_LATER:
        return None
    margin = CANOPY.get(name, CLEAR["margin"])
    for sid, spec in SHOPS.items():
        u, d = abs(x - center_x(sid)), spec["side"] * z
        if u <= W / 2 + margin and EDGE - PORCH <= d <= EDGE + DEPTH + margin:
            return sid
        if u <= CLEAR["door"] and CLEAR["walk"] <= d <= EDGE:
            return sid
        if name in YARD and u <= W / 2 + margin and EDGE + DEPTH <= d <= EDGE + DEPTH + spec.get("yard", 0):
            return sid
        if d > 0 and any(name == what and abs(x - where) < 1.0 for what, where in spec.get("hangs", ())):
            return sid
    return None


def _home(path):
    """(x, lado, |z| da porta) da casinha do Bairro dona da ruazinha, se a ruazinha passa por um terreno; None se não passa. Uma casinha
    não fica sem a ruazinha dela (test_every_house_has_its_footpath): sem a ruazinha, sai a casinha inteira."""
    at, size = path.props["CFrame"].p, path.props["Size"]
    for sid, spec in SHOPS.items():
        if at[2] * spec["side"] > 0 and (abs(at[0] - center_x(sid)) < (W + size.x) / 2 or at[0] in spec.get("homes", ())):
            return at[0], spec["side"], abs(at[2]) + size.z / 2
    return None


def clear(m):
    """Tira do mapa o enfeite dos terrenos (os filhos dos grupos do mapa: ZoneNDecor, StreetLife, Boulevard) e as casinhas que perderiam a
    ruazinha; o que está em SLIDE anda para o lado, em vez de sair. Devolve [(nome, x, z)] do que saiu: o test_smallshops_map.py prende
    a lista."""
    homes = [h for h in (_home(p) for g in m.children for p in g.children if p.name == "Ruazinha") if h]

    def goes(prop):
        spot = _spot_of(prop)
        if not spot:
            return False
        if prop.name == "Ruazinha":
            return _home(prop) is not None
        if prop.name in HOME and any(abs(spot[0] - x) < HOME_LOT[0] and HOME_LOT[1] < spot[1] * s - door < HOME_LOT[2] for x, s, door in homes):
            return True
        return (prop.cls == "Model" or prop.name in PAINT) and _in_lot(prop.name, *spot) is not None

    gone = []
    for group in m.children:
        for prop in [p for p in group.children if goes(p)]:
            slide = SHOPS.get(_in_lot(prop.name, *_spot_of(prop)), {}).get("slide", SLIDE)
            if prop.name in slide:
                _slide(prop, slide[prop.name])
                continue
            gone.append((prop.name, *_spot_of(prop)))
            _forget(prop)
            group.children.remove(prop)
    return gone


# ------------------------------------------------------------------ o prédio

def _shapes(model, name, rows, at, face):
    """As formas redondas da versão em blocos, no frame do modelo (`at` leva x, y e z dele para o mapa). Cada linha: (forma, (x, y, z) do meio,
    tamanho, cor[, material ou "solid"[, transparência]]). As formas: "ball" (diâmetro), "cyl" (em pé: altura e diâmetro), "cylx" e "cylz" (deitado de
    lado, ou de frente para a rua) e "box" (largura, altura, fundo). "solid" é a que colide."""
    for kind, middle, size, color, *look in rows:
        solid = "solid" in look
        kw = dict(exact=True, solid=solid)
        if look and not solid:
            kw.update(mat=look[0], shadow=False, **({"transparency": look[1]} if len(look) > 1 else {}))
        x, y, z = at(*middle)
        if kind == "box":
            decor.D(model, name, x, y, z, *size, color, ry=face, **kw)
        elif kind == "ball":
            decor.B(model, name, x, y, z, size, color, **kw)
        else:
            decor.C(model, name, x, y, z, *size, color, axis=kind[3:] or "y", **kw)


LAMP_GLASS, LAMP_CLEAR = (232, 244, 255), 0.6  # a luminária das de 27/12: o vidro que se vê através e a lâmpada pequena, acesa, dentro dele
LAMPS = ((-5.75, 8.6, -1.0), (5.75, 8.6, -1.0))  # uma de cada lado da porta (u, y, d)


def _lamp(model, spec, at, big=1.3):
    decor.B(model, "Globo", *at, big, LAMP_GLASS, "Glass", exact=True, shadow=False, transparency=LAMP_CLEAR)
    decor.B(model, "Lampada", *at, big * 0.42, spec["lamp"], "Neon", exact=True, shadow=False)


def _mark(model, sid, spec, face):
    """O marco do telhado em blocos. Nas cinco primeiras, uma forma só: "ball" (diâmetro), "cylx" (altura e diâmetro, deitado de lado), "cylz" (de
    frente para a rua) ou "box" (tamanho), com a altura do meio dela em cima do telhado; nas de 27/12, as formas do _shapes."""
    if not isinstance(spec["mark"][0], str):
        _shapes(model, "Mark", spec["mark"], lambda u, y, z: _at(sid, u, H + y, MARK_D + z), face)
        return
    kind, up, size, color = spec["mark"]
    x, y, z = _at(sid, 0, H + up, MARK_D)
    if kind == "box":
        decor.D(model, "Mark", x, y, z, *size, color, ry=face, exact=True)
    elif kind == "ball":
        decor.B(model, "Mark", x, y, z, size, color, exact=True)
    else:
        decor.C(model, "Mark", x, y, z, *size, color, axis=kind[-1], exact=True)


def _alphas(sid, front=False):
    """{rótulo: transparência} dos modelos das de 27/12: o vidro de sempre, o vidro das luminárias (a lâmpada aparece dentro) e, na Fachada, o nome em
    inglês, que fica escondido até a tela ler o idioma (WorldSigns). None nas cinco primeiras: o de sempre."""
    if not bilingual(sid):
        return None
    return {**interiors.GLASS_ALPHA, "Globo": LAMP_CLEAR, **({"NomeEn": 1.0, "ContornoEn": 1.0} if front else {})}


def _swap(model, name, at, face, colors=None, alphas=None):
    """Marca `model` para trocar pelo modelo `name` do Blender, com o vidro transparente e as peças que se mexem (MOVES)."""
    parts, moves = MOVES.get(name, (None, {}))
    anchor(model, name, *at, ry=face, colors=colors, alphas=alphas or ROOM_ALPHA.get(name, interiors.GLASS_ALPHA), parts=parts)
    model.attributes.update(moves)


def _rooms(shop, sid, spec, at, block, face):
    """Por dentro: a Sala, o Mesao e cada Vivo, com a versão em blocos de cada um (o que não colide sai quando o modelo chega)."""
    room = Inst("Model", "Sala")
    shop.add(room)
    decor.C(room, "Rug", *at(0, 0.04, 8), 0.12, 9.0, spec["trim"], exact=True, shadow=False)
    for name, centre, size, color in ROOMS[sid]["solids"]:
        block(room, name, *centre, size, color)
    table = Inst("Model", "Mesao")
    shop.add(table)
    block(table, "Front", 0, 1.45, REGISTER_D, (8, 2.9, 3), spec["counter"], collide=False, CanTouch=False, CanQuery=False)
    block(table, "CounterTop", 0, 3.05, REGISTER_D, (8.6, 0.3, 3.2), spec["trim"])
    _shapes(table, "Desk", spec.get("desk", ()), at, face)
    for model, kind in ((room, "Sala"), (table, "Mesao")):
        _swap(model, f"{kind}{sid}", at(0, 0, 0), face, alphas=_alphas(sid))
        model.attributes["CullAt"] = interiors.CULL_AT  # da rua, de longe, ninguém vê lá dentro (ModelCull)
    for name, move in ROOMS[sid]["vivo"].items():
        mover = Inst("Model", name)
        shop.add(mover)
        kind, centre, size, color = move["block"]
        if kind == "box":
            decor.D(mover, "Mover", *at(*centre), *size, color, ry=face, exact=True)
        elif kind == "ball":
            decor.B(mover, "Mover", *at(*centre), size, color, exact=True)
        else:
            decor.C(mover, "Mover", *at(*centre), *size, color, axis=kind[3:] or "y", exact=True)
        _swap(mover, name, at(0, 0, 0), face, alphas=_alphas(sid))


def build_shop(sid):
    spec = SHOPS[sid]
    face = 0 if spec["side"] > 0 else 180
    shop = Inst("Model", sid, attributes={"ShopId": sid, "Zone": spec["zone"]})

    def at(u, y, d):
        return _at(sid, u, y, d)

    def block(parent, name, u, y, d, size, color, mat="SmoothPlastic", **kw):
        """Bloco com o centro em (u, y, d) do frame da loja."""
        return common.pbox(parent, name, *at(u, y, d), *size, color, mat, ry=face, **kw)

    hall = Inst("Model", "Hall")
    shop.add(hall)
    block(hall, "Floor", 0, -0.175, (DEPTH - PORCH) / 2, (W, 0.35, DEPTH + PORCH), spec["floor"])
    block(hall, "BackWall", 0, (H - T) / 2, DEPTH - T / 2, (W, H - T, T), spec["wall"])
    for name, k in (("WallL", -1), ("WallR", 1)):
        block(hall, name, k * (W - T) / 2, (H - T) / 2, (DEPTH - T) / 2, (T, H - T, DEPTH - T), spec["wall"])
    roof = block(hall, "Roof", 0, H - T / 2, DEPTH / 2 + 0.4, (W + 0.6, T, DEPTH), spec["roof"])
    decor.light(roof, spec["lamp"], 36.0, 1.8)  # a luz da sala: sem sombra, passa pela laje

    # a fachada em blocos: as duas muretas, os vidros e a faixa de cima com o nome
    front = Inst("Model", "Fachada")
    shop.add(front)
    (du, dh), (v0, v1) = DOOR, WINDOW
    inner = W / 2 - T
    for k in (-1, 1):
        block(front, "Sill", k * (du + inner) / 2, v0 / 2, 0, (inner - du, v0, T), spec["trim"])
        block(front, "Pane", k * (du + inner) / 2, (v0 + v1) / 2, 0, (inner - du, v1 - v0, 0.3), (190, 225, 240), "Glass", transparency=0.7)
    # (a faixa um GAP mais alta e mais estreita: não cintila com o telhado nem com as paredes)
    band = decor.sign(front, "Band", *at(0, (dh + H + GAP) / 2, 0), W - 2 * GAP, H - dh + GAP, T, spec["trim"], spec["sign"], spec["text"], ry=face,
                      key=f"SIGN_{sid}", solid=True)
    band.children[0].attributes["BlockOnly"] = True  # o modelo já traz o nome em letras 3D: a troca tira este
    _shapes(front, "Trim", spec.get("front", ()), at, face)
    for spot in LAMPS if bilingual(sid) else ():
        _lamp(front, spec, at(*spot))
    _swap(front, f"Fachada{sid}", at(0, 0, 0), face, spec.get("glow"), _alphas(sid, front=True))
    front.attributes["NightGlow"] = "NomePt,NomeEn,Lampada" if bilingual(sid) else "Letra"
    front.attributes["NightSign"] = True  # o nome acende sempre à noite, como o do Museu
    front.attributes["NightTone"] = NIGHT_TONE  # (as letras são quase brancas: acesas no tom cheio viram um borrão de luz)
    nomes_ingles.build(shop, sid, at(0, 0, 0), face, NIGHT_TONE)  # o nome para quem lê em inglês

    mark = Inst("Model", "Marco")
    shop.add(mark)
    _mark(mark, sid, spec, face)
    _swap(mark, f"Telhado{sid}", at(0, H, MARK_D), face, alphas=_alphas(sid))

    blocks = spec.get("blocks", {})
    for k, (name, size, color) in enumerate(spec["furniture"]):
        piece = Inst("Model", f"Movel{k + 1}")
        shop.add(piece)
        u, d = (-1, 1)[k] * FURNITURE_U, DEPTH - T - GAP - size[2] / 2
        if name in blocks:
            _shapes(piece, "Block", blocks[name], lambda x, y, z, u=u, d=d: at(u + x, y, d + z), face)
        else:
            block(piece, "Block", u, size[1] / 2, d, size, color)
        _swap(piece, name, at(u, 0, d), face, alphas=_alphas(sid))

    for k, details in (SIDES_LEAN if bilingual(sid) else SIDES).items():
        for kind, d, y in details:
            detail = Inst("Model", kind)
            shop.add(detail)
            colors = {"JanelaLateral": {"Frame": spec["trim"]}, "Cartaz": {"Poster": spec["trim"]}}.get(kind, {})
            name, (_, by, bz), size, color, material = shops.WALL_BLOCKS[kind][0]
            turn = -90.0 * k * spec["side"]
            common.pbox(detail, name, *at(k * (W / 2 - bz), y + by, d), *size, spec["trim"] if colors else color, material, ry=turn, **shops.VISUAL)
            anchor(detail, kind, *at(k * W / 2, y, d), ry=turn, colors=colors)

    items = Inst("Folder", "LootItems")
    for slot, ((rarity, u, d), (name, color)) in enumerate(zip(SPOTS, spec["items"]), 1):
        stand = Inst("Model", "Pedestal")
        shop.add(stand)
        h, dia, ring = PEDESTAL["h"], PEDESTAL["d"], PEDESTAL["ring"]
        decor.C(stand, "Stand", *at(u, h / 2, d), h, dia, spec["trim"], solid=True, exact=True)
        decor.C(stand, "Ring", *at(u, h + ring / 2, d), ring, dia - 0.4, interiors.RARITY_COLOR[rarity], "Neon", exact=True)
        loot = Inst("Model", "LootItem", attributes=dict(ShopId=sid, Slot=slot, Rarity=rarity, Item=name))
        items.add(loot)
        x, y, z = at(u, item_y(), d)
        iw, ih, idp = ITEM_BLOCK
        if name in blocks:
            _shapes(loot, "Item", blocks[name], lambda bx, by, bz, u=u, d=d: at(u + bx, item_y() + interiors.ITEM_FLOAT + by, d + bz), face)
        else:
            decor.D(loot, "Item", x, y + interiors.ITEM_FLOAT + ih / 2, z, iw, ih, idp, color, ry=face, exact=True, shadow=False)
        spot = anchor(loot, name, x, y + interiors.ITEM_FLOAT, z, ry=face, parts=interiors.ITEM_SPIN)
        look = interiors.ITEM_LIGHT
        spot.add(decor.light(Inst("Attachment", "ItemLight", CFrame=CF(0, 3.2, -1.2)), look["color"], look["range"], look["brightness"] * spec.get("shine", 1)))
        loot.attributes["Spin"] = interiors.item_spin_attribute()
    shop.add(items)

    _rooms(shop, sid, spec, at, block, face)
    # o balcão que colide, direto na loja (o atendente da cena do roubo procura por ele): quem se vê é o do Mesao
    block(shop, "Counter", 0, 1.45, REGISTER_D, (8, 2.9, 3), spec["counter"], transparency=COUNTER_ALPHA, CastShadow=False)
    common.BOXES[-1] = (*common.BOXES[-1][:4], "invisible")
    register = block(shop, "Register", 0, 3.2 + 0.8, REGISTER_D, (2.8, 1.6, 2), (255, 200, 61))
    register.attributes["ShopId"] = sid

    c = shops.CLOSED_SIGN
    closed = block(shop, "FechadoSign", 0, dh - c["gap"] - c["h"] / 2, 0, (c["w"], c["h"], c["t"]), c["color"], transparency=1,
                   collide=False, CanTouch=False, CanQuery=False)
    closed.add(shops.closed_gui())
    light = shops.CLOSED_LIGHT
    closed.add(Inst("PointLight", "Light", Color=Color.rgb(*light["color"]), Range=light["range"], Brightness=light["brightness"], Enabled=False))

    beacon = block(shop, "Alarm", W / 2 - 3, H + 1, 3, (2, 2, 2), (150, 30, 30), collide=False, CanTouch=False, CanQuery=False, shape=common.BALL)
    common.alarm_base(shop, "Alarm")
    beacon.add(Inst("PointLight", "Light", Color=Color.rgb(255, 40, 40), Range=50.0, Brightness=4.0, Enabled=False))
    door = Inst("Model", "FrontDoor")  # sem folhas: só o ponto que olha a rua, e a polícia para 4 studs adiante, na calçada
    shop.add(door)
    common.ghost(door, "Center", *at(0, 3, -2), 1.0, 1.0, 1.0, ry=face)

    rooms = Inst("Folder", "Rooms")  # quem está aqui dentro vê a borda vermelha da tela durante o alarme (ShopAlarmEdge)
    shop.add(rooms)
    common.ghost(rooms, "SalesFloor", *at(0, 6, DEPTH / 2), W - 2 * T, 12.0, DEPTH - 2 * T)
    return shop


def build(m):
    """Abre os terrenos no mapa já montado e devolve a pasta SmallShops."""
    clear(m)
    folder = Inst("Folder", "SmallShops")
    for sid in SHOPS:
        folder.add(build_shop(sid))
    return folder
