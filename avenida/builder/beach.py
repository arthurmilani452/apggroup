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
"""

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
