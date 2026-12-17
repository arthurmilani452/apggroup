"""
Casas e prédios dos biomas (fase 3, Task 11): as medidas dos modelos do Blender (art/blender/Casas.py) num lugar só, para o
desenho, o gerador (world.py e skyline.py) e os testes baterem.

Cada modelo é desenhado na escala 1, no frame da âncora da versão em blocos: chão em y = 0 (o FLOOR do mapa), o corpo
centrado em x = z = 0 e a frente para -Z (o lado que olha a pista). `body` = (W, H, D) é a caixa das paredes: a Hitbox, e
H é a altura até o beiral (casas) ou até o topo do corpo (prédios), a que a âncora escala. `solids` são as outras caixas
que colidem (colunas, alas, o piso do pórtico), (cx, cy, cz, sx, sy, sz, redondo): redondo = cilindro em pé de diâmetro sx.

Quem escolhe o modelo (variante pelo formato) e a escala (pela altura):
  house_model(w, d)          CasinhaBairro<k> com a largura/fundo mais perto
  tower_model(kind, w, h)    PredioNeon<k> ("neon") ou PredioFinanceiro<k> ("glass") com a altura/largura mais perto;
                             TorreHorizonte ("far") é uma só
  fit(name, h)               (escala, (largura, altura, fundo)) do modelo na altura h

R-A13: as mesas de arenito do Deserto dentro dos muros viram âncoras do modelo Mesa (art/blender/Montanhas.py, 100 de
largura na escala 1); MESA_SOLIDS são as Hitboxes dela, caixas em cruz dentro do paredão (medidas nos anéis do desenho:
o andar de baixo até o primeiro degrau, o de cima até o topo, e a torre de pedra do lado). O cascalho do pé fica de fora.
"""

MODELS = {
    # Bairro: casinha quadrada (chalé com floreiras), casinha com alpendre e casinha larga com a empena para a rua
    "CasinhaBairro1": dict(body=(12.6, 7.2, 12.6), solids=[]),
    "CasinhaBairro2": dict(body=(14.0, 7.2, 12.7), solids=[(-2.6, 3.0, -9.35, 0.7, 6.0, 0.7, True),
                                                          (2.6, 3.0, -9.35, 0.7, 6.0, 0.7, True)]),
    "CasinhaBairro3": dict(body=(15.0, 7.0, 12.0), solids=[]),
    # Bairro Nobre: o mesmo tamanho da mansão em blocos (corpo de 30 x 13 x 20, alas, pórtico com 4 colunas)
    "Mansao": dict(body=(30.0, 13.0, 20.0), solids=[(-19.45, 4.45, 2.0, 9.0, 9.0, 14.0, False),
                                                   (19.45, 4.45, 2.0, 9.0, 9.0, 14.0, False),
                                                   (0.0, 0.35, -13.5, 16.0, 0.7, 7.0, False),
                                                   *[(x, 5.1, -16.0, 1.3, 8.8, 1.3, True) for x in (-6.0, -2.0, 2.0, 6.0)]]),
    # Cidade Neon: prédio baixo e prédio alto
    "PredioNeon1": dict(body=(22.0, 34.0, 19.0), solids=[]),
    "PredioNeon2": dict(body=(22.0, 56.0, 19.0), solids=[]),
    # horizonte (fora dos muros, sem Hitbox): torres de vidro do Centro Financeiro e as torres escuras da Cidade Neon
    "PredioFinanceiro1": dict(body=(26.0, 110.0, 26.0), solids=[]),
    "PredioFinanceiro2": dict(body=(24.0, 160.0, 24.0), solids=[]),
    "TorreHorizonte": dict(body=(24.0, 72.0, 24.0), solids=[]),
}
HOUSES = ("CasinhaBairro1", "CasinhaBairro2", "CasinhaBairro3")
# Task 32: a porta das casinhas no modelo (art/blender/Casas.py), escala 1: (x do meio da porta, z do meio do degrau, fundo do
# degrau). A ruazinha do Bairro (street.PATH) vai da calçada até esse degrau; a CasinhaBairro3 tem a porta de lado
DOOR_STEP = {"CasinhaBairro1": (0.0, -7.02, 1.5), "CasinhaBairro2": (0.0, -10.75, 1.0), "CasinhaBairro3": (3.7, -6.72, 1.5)}
TOWERS = {"neon": ("PredioNeon1", "PredioNeon2"), "glass": ("PredioFinanceiro1", "PredioFinanceiro2"), "far": ("TorreHorizonte",)}

# Hitboxes do modelo Mesa na escala 1 (frame da âncora), (cx, cy, cz, sx, sy, sz, redondo)
MESA_SOLIDS = [
    (-6.7, 14.0, 1.05, 51.0, 28.0, 35.0, False), (-6.7, 14.0, 1.05, 25.0, 28.0, 46.5, False),  # até o degrau (y 28)
    (-4.25, 38.25, -0.4, 45.5, 20.5, 31.5, False), (-4.25, 38.25, -0.4, 23.0, 20.5, 41.5, False),  # do degrau ao topo
    (40.3, 15.0, 7.9, 8.5, 30.0, 7.0, False),  # a torre de pedra
]

# o que o desenho e a versão em blocos têm em comum
PLATE_OUT = 0.4  # as lajes dos prédios de neon passam isto da caixa do corpo (a placa de bandeira encosta nelas)
BLADE_INSET = 2.4  # a placa de bandeira sai do montante a esta distância da quina (escala 1)


def house_model(w, d):
    """A casinha com a proporção largura/fundo mais perto da de w x d."""
    return min(HOUSES, key=lambda n: abs(MODELS[n]["body"][0] / MODELS[n]["body"][2] - w / d))


def tower_model(kind, w, h):
    """O prédio (neon, glass ou far) com a proporção altura/largura mais perto da de h / w."""
    return min(TOWERS[kind], key=lambda n: abs(MODELS[n]["body"][1] / MODELS[n]["body"][0] - h / w))


def fit(name, h):
    """Escala do modelo para a altura h e o tamanho do corpo nessa escala."""
    W, H, D = MODELS[name]["body"]
    s = h / H
    return s, (W * s, h, D * s)


def solid_boxes(name):
    """Todas as caixas que colidem (o corpo primeiro), na escala 1: (cx, cy, cz, sx, sy, sz, redondo)."""
    W, H, D = MODELS[name]["body"]
    return [(0.0, H / 2, 0.0, W, H, D, False), *MODELS[name]["solids"]]
