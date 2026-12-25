"""
Rua com mais detalhe (fase 3, Task 32; spec A.9 item 8 e A.10): as medidas dos modelos do Blender (art/blender/Sinalizacao.py)
e das ruazinhas do Bairro num lugar só, para o desenho, o gerador (world.build_street e world.biome_bairro, pelos
props.traffic_light e props.street_sign) e os testes. Sem tufo de grama: o dono mandou tirar a grama (A.10).

Cada modelo é desenhado na escala 1, no frame da âncora da versão em blocos (o pé da âncora em y = 0, no topo da calçada; a
peça Pivot na origem):
  Semaforo  o semáforo de braço da faixa de pedestre: a base redonda e a coluna na linha dos postes da calçada (a pista dos
            pedestres passa do lado), o braço por cima da pista (o +X do modelo) e a cabeça pendurada na ponta dele, olhando o
            trânsito que chega (o -Z do modelo), com a placa preta de fundo, as palas e as 3 lâmpadas (Vermelho em cima,
            Amarelo, Verde embaixo; _Neon). As lâmpadas são peças que se mexem (SPIN: o Swaps junta cada uma num Model com o
            nome dela) e a Vida no mapa acende uma de cada vez (o atributo Traffic, a fase: CROSSING["phase"]). Só a coluna
            colide (a Hitbox, um cilindro de TRAFFIC["hit"]).
  PlacaRua  a placa de rua: o pé e a haste, a braçadeira e a moldura branca em volta da placa azul (a faixa de cima mais
            escura). O texto é do jogo: o SurfaceGui das duas faces da peça em blocos (o Swaps a deixa transparente), com o
            nome do jogo por cima, pequeno (a parte SIGN["top"] da altura), e o nome engraçado da rua da zona embaixo (STREETS:
            o texto em PT e a chave do Strings, PT e EN, que a tela troca pelo idioma do jogador). A face do modelo embaixo do
            texto fica 0,1 atrás da face em blocos; a moldura fica em volta da placa (nada na frente do texto). Só a haste
            colide (a Hitbox, um cilindro de SIGN["hit"]).

TRAFFIC (studs, no frame do modelo):
  base     diâmetro e altura da base         pole    diâmetro e alto da coluna (do chão ao topo do braço)
  arm      comprimento (+X) e grossura do braço
  head     a caixa da cabeça (x, y, z) e head_x, o meio dela no +X (a cabeça encosta embaixo do braço)
  lamp     diâmetro das lâmpadas, a distância entre elas (de cima para baixo: Vermelho, Amarelo, Verde) e quanto saem da
           frente da cabeça
  hit      diâmetro da Hitbox (a coluna; o pé do modelo fica dentro dela mais 0,5)
SIGN: o pé (diâmetro, altura), a haste (diâmetro), a placa em blocos (largura, altura, grossura), o meio dela em y, a parte de
  cima com o nome do jogo (fração da altura), a folga dos lados do texto (fração da largura) e o diâmetro da Hitbox.
CROSSING: onde ficam, ao longo da avenida, o semáforo e a placa de cada lado da faixa (studs do meio dela): `near` do lado sem
  loja; do lado da loja, longe da folha da porta da frente girando para fora (`shop_light` para o semáforo, na linha dos postes,
  e `shop_sign` para a placa, na beira de fora da calçada). O semáforo fica depois da faixa para quem anda do lado dele (o
  trânsito anda pela direita), a placa na esquina de antes. `phase`: o atributo Traffic dos dois semáforos de toda faixa (a
  mesma fase dos dois lados: os carros dos dois sentidos param juntos para o pedestre atravessar).
SIGN_Z: |z| das placas (a faixa de serviço da calçada, travessas.SERVICE).

As casinhas do Bairro (A.10: alinhadas para a rua, cada uma com uma ruazinha da calçada até a porta):
HOUSES  rows      |z| da frente do corpo das 3 fileiras (a da frente, a do meio e a de trás)
        pitch     o passo das casinhas numa fileira; a do meio fica meio passo para o lado (a ruazinha dela passa no meio das
                  da frente)
        first     o meio da primeira casinha da fileira da frente, a partir do começo da zona
        fence_out quanto a cerca passa do corpo de cada lado (e o terreno da casinha: o que fica reservado)
        gate      meia largura do portãozinho (o pilar fica fora da ruazinha)
        mailbox   distância da caixa de correio ao meio da ruazinha (do lado do meio da casinha)
        yard      quanto o terreno da casinha vai à frente da frente do corpo (a cerca fica a 6) e atrás do fundo
        cars      quantos carros parados o Bairro tem pelo menos (os 5 de antes da Task 32; world.bairro_car)
        front_cars quantos deles ficam pelo menos no gramado da frente da fileira da frente, à vista de quem passa na avenida
PATH    width, thick, tuck (quanto entra embaixo do degrau), material, color e trunk (a menor distância do meio da ruazinha ao
        tronco de uma árvore da calçada: a copa passa por cima)
"""
import buildings

TRAFFIC = dict(base=(1.2, 0.5), pole=(0.5, 11.0), arm=(11.8, 0.35), head=(1.3, 3.5, 1.5), head_x=11.2,
               lamp=(0.9, 1.1, 0.15), hit=1.0)
SIGN = dict(base=(0.6, 0.2), pole=0.3, board=(5.0, 1.8, 0.35), board_y=7.7, top=0.32, pad=0.04, hit=0.6)
CROSSING = dict(near=7.5, shop_light=16.0, shop_sign=18.5, phase=0)
SIGN_Z = 26.4  # travessas.SERVICE

# o nome engraçado da rua de cada zona aberta: (o texto em PT, a chave do Strings, em PT e EN)
STREETS = {1: ("Rua do Pastel", "STREET_PASTEL"), 2: ("Rua do Chinelo", "STREET_CHINELO"), 3: ("Rua do Calorão", "STREET_CALOR"),
           4: ("Av. Pisca-Pisca", "STREET_PISCA"), 5: ("Av. do Malote", "STREET_MALOTE"),
           6: ("Av. do Faz-Me-Rir", "STREET_FAZ_ME_RIR")}

# a placa de cada rua com a cara da entrada da zona dela (placas.ARCHES): (a placa, a moldura, a letra, o tipo de letra: hand = o pincel,
# fat = a gordinha). A letra é sempre clara numa placa escura: ela não apaga de noite, a placa sim
LOOKS = {"STREET_PASTEL": ((188, 44, 42), (255, 236, 196), (255, 240, 206), "hand"),
         "STREET_CHINELO": ((12, 122, 138), (255, 250, 240), (255, 255, 255), "hand"),
         "STREET_CALOR": ((112, 66, 40), (236, 206, 156), (255, 214, 112), "hand"),
         "STREET_PISCA": ((34, 30, 82), (255, 72, 176), (64, 226, 255), "fat"),
         "STREET_MALOTE": ((124, 22, 58), (255, 200, 58), (255, 222, 130), "fat"),
         "STREET_FAZ_ME_RIR": ((26, 40, 82), (255, 196, 64), (255, 226, 140), "fat"),
         # as travessas (travessas.TRAVESSAS): a letra da zona, noutra cor, para a esquina ler de longe que são duas ruas
         "STREET_FIADO": ((24, 104, 72), (255, 236, 196), (255, 240, 206), "hand"),
         "STREET_CANGA": ((196, 52, 104), (255, 250, 240), (255, 255, 255), "hand"),
         "STREET_SEM_SOMBRA": ((146, 60, 24), (236, 206, 156), (255, 236, 176), "hand"),
         "STREET_APAGAO": ((20, 20, 34), (144, 118, 238), (255, 214, 92), "fat"),
         "STREET_TROCO": ((22, 74, 58), (255, 200, 58), (255, 222, 130), "fat"),
         "STREET_BOLETO": ((92, 40, 112), (255, 196, 64), (255, 236, 190), "fat")}
PLAIN = LOOKS["STREET_PASTEL"]  # uma rua sem visual próprio

STREET_TRIS = 1500  # a regra dos objetos de rua e das placas


def _lamps():
    """As 3 lâmpadas (rótulo -> (o meio, o eixo para onde olham)), de cima para baixo, na frente da cabeça (o -Z)."""
    T = TRAFFIC
    hx, (_, hh, hd) = T["head_x"], T["head"]
    yc = T["pole"][1] - T["arm"][1] - hh / 2
    z = -hd / 2 - T["lamp"][2] / 2
    return {label: ((hx, round(yc + (1 - k) * T["lamp"][1], 4), z), (0.0, 0.0, -1.0))
            for k, label in enumerate(("Vermelho", "Amarelo", "Verde"))}


SPIN = {"Semaforo": _lamps()}
ALPHAS = {}

MODELS = {
    "Semaforo": dict(solids=[(0.0, TRAFFIC["pole"][1] / 2, 0.0, TRAFFIC["hit"], TRAFFIC["pole"][1], TRAFFIC["hit"], True)],
                     tris=STREET_TRIS),
    "PlacaRua": dict(solids=[(0.0, (SIGN["board_y"] - SIGN["board"][1] / 2) / 2, 0.0, SIGN["hit"],
                              SIGN["board_y"] - SIGN["board"][1] / 2, SIGN["hit"], True)],
                     tris=STREET_TRIS),
}

HOUSES = dict(rows=(40.0, 80.0, 120.0), pitch=26.0, first=23.0, fence_out=2.0, gate=2.0, mailbox=2.6, yard=(8.0, 1.5), cars=5,
              front_cars=2)
PATH = dict(width=2.6, thick=0.08, tuck=0.3, material="Cobblestone", color=(184, 176, 162), trunk=3.0)
BLOCK_STEP = 2.15  # a frente do degrau em blocos da casinha (world.house: o Step vai de 0,25 a 2,15 da frente do corpo)


def solid_boxes(name):
    """As Hitboxes do modelo na escala 1, no frame da âncora: (cx, cy, cz, sx, sy, sz, redondo)."""
    return list(MODELS[name]["solids"])


def spin_attribute(name):
    """Nenhum gira (as lâmpadas só acendem e apagam)."""
    return None


def door_gap(name, s):
    """Quanto a ruazinha acaba antes da frente do corpo da casinha `name` na escala s: no degrau do modelo (buildings.DOOR_STEP)
    ou no de blocos, o que vier antes (a ruazinha entra PATH["tuck"] embaixo dos dois)."""
    _, zc, depth = buildings.DOOR_STEP[name]
    body = buildings.MODELS[name]["body"][2]
    return min(s * (abs(zc) + depth / 2 - body / 2), BLOCK_STEP)
