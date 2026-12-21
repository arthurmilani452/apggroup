"""
Natureza em 3D (fase 3, Task 19b): as medidas dos modelos do Blender (art/blender/Natureza.py) num lugar só, para o desenho,
o gerador (decor.bush, flowers, flowerbed, hedge e rock; props.planter e topiary_arch) e os testes.

Cada modelo é desenhado na escala 1, no frame da âncora da versão em blocos de hoje (chão em y = 0, centro em x = z = 0, a
peça Pivot na origem), no tamanho de referência abaixo; a âncora escala cada um pelo tamanho do bloco:
  Arbusto1..3      o arbusto de BUSH_D de diâmetro (decor.bush, escala d / BUSH_D): o 1 é a bola só (os de d < 2,4); o 2 e
                   o 3 têm a bola menor para +X (a âncora gira para o lado sorteado)
  Flores           o tufo de flores de FLOWERS_SPREAD (decor.flowers, escala spread / FLOWERS_SPREAD)
  Canteiro         o canteiro de BED (decor.flowerbed): borda, terra, flores em fileiras e um arbusto em cada ponta; estica
                   em x e z (Model3DScale em Vector3), com o lado comprido no X
  CercaViva        um trecho de cerca viva de HEDGE (comprimento, altura, grossura; decor.hedge): estica nos três eixos
                   (Model3DScale em Vector3); a cerca comprida vira trechos de no máximo HEDGE_PIECE
  Vaso             a floreira de concreto da calçada (props.planter), no tamanho dela
  Pedra1..3        a pedra cinza de ROCK (o bloco grande da decor.rock de s = 1, nos lados do meio do sorteio), esticada
                   nos lados sorteados de cada pedra (Model3DScale em Vector3)
  PedraDeserto1..2 a pedra de arenito do Deserto (decor.rock com mat Sandstone), como a Pedra
  ArcoCercaViva    o arco de cerca viva do Bairro Nobre (props.topiary_arch), no tamanho dele
  (parte E, Task 2, o gramado com mais vida: LAWN, no fim deste arquivo, com ArvoreAlta, ArvoreFlorida, TufoFlores e Toco)

MODELS[nome]:
  box     a caixa (min, max) da versão em blocos na escala 1 (o modelo fica nela; y a partir do chão)
  solids  as Hitboxes, só onde a versão em blocos colide hoje: (cx, cy, cz, sx, sy, sz, redondo). A cerca viva alta
          (h >= 3) e a pedra grande (s >= 3) colidem pela caixa do bloco (o gerador põe a Hitbox no tamanho dele)
  colors  os rótulos que a âncora repinta (Color_<Rótulo>, as cores sorteadas de hoje); as folhagens e as pedras levam os
          três tons de tones()
  tris    limite de triângulos (são muitos no mapa: o orçamento R-A14)
"""

BUSH_D = 2.8  # o diâmetro do arbusto de referência (o padrão da decor.bush)
FLOWERS_SPREAD = 1.6  # o espalhamento do tufo de referência (o padrão da decor.flowers)
BED = (8.0, 3.0)  # o canteiro de referência: comprimento (X) e largura (Z)
HEDGE = (12.0, 2.6, 2.4)  # o trecho de cerca viva de referência: comprimento (X), altura e grossura (Z)
HEDGE_PIECE = 18.0  # a cerca viva mais comprida que isto vira trechos iguais (o modelo não estica demais)
ROCK = (1.25, 0.8, 1.1)  # o bloco grande da pedra de s = 1: lados (X, Z) no meio do sorteio e a altura

BUSHES = ("Arbusto1", "Arbusto2", "Arbusto3")
ROCKS = ("Pedra1", "Pedra2", "Pedra3")
DESERT_ROCKS = ("PedraDeserto1", "PedraDeserto2")

LEAVES = ("Folha", "FolhaEscura", "FolhaClara")
STONES = ("Pedra", "PedraEscura", "PedraClara")


def tones(color, label):
    """{label: a cor, label + "Escura": 78% dela, label + "Clara": 120% (até 255)}: os três tons de uma folhagem (Folha) ou
    de uma pedra (Pedra), que a âncora repinta a partir da cor sorteada de hoje (o Natureza.py usa os mesmos)."""
    r, g, b = (int(c) for c in color)
    return {label: (r, g, b), label + "Escura": tuple(int(c * 0.78) for c in (r, g, b)),
            label + "Clara": tuple(min(255, int(c * 1.2)) for c in (r, g, b))}


def _bush_box(side):
    d = BUSH_D
    return ((-d / 2, 0.0, -d / 2), ((0.75 if side else 0.5) * d, 0.82 * d, d / 2))


_rock_box = ((-ROCK[0] / 2, -0.02, -ROCK[2] / 2), (ROCK[0] / 2, 0.78, ROCK[2] / 2))

MODELS = {
    "Arbusto1": dict(box=_bush_box(False), solids=[], colors=LEAVES, tris=600),
    "Arbusto2": dict(box=_bush_box(True), solids=[], colors=LEAVES, tris=700),
    "Arbusto3": dict(box=_bush_box(True), solids=[], colors=LEAVES, tris=700),
    "Flores": dict(box=((-1.07, 0.0, -1.07), (1.07, 1.32, 1.07)), solids=[], colors=("Flor", "Flor2") + LEAVES, tris=600),
    "Canteiro": dict(box=((-BED[0] / 2, 0.0, -BED[1] / 2), (BED[0] / 2, 1.92, BED[1] / 2)), solids=[],
                     colors=("Flor", "Flor2", "Flor3"), tris=1200),
    "CercaViva": dict(box=((-HEDGE[0] / 2, 0.0, -HEDGE[2] / 2), (HEDGE[0] / 2, HEDGE[1], HEDGE[2] / 2)), solids=[],
                      colors=LEAVES, tris=800),
    "Vaso": dict(box=((-1.6, 0.0, -0.75), (1.6, 2.1, 0.75)), solids=[], colors=("Vaso", "Flor", "Flor2") + LEAVES, tris=800),
    **{name: dict(box=_rock_box, solids=[], colors=STONES, tris=400) for name in ROCKS},
    **{name: dict(box=_rock_box, solids=[], colors=STONES, tris=500) for name in DESERT_ROCKS},
    "ArcoCercaViva": dict(box=((-3.8, 0.0, -1.25), (3.8, 7.4, 0.9)),
                          solids=[(k * 3.0, 3.0, 0.0, 1.6, 6.0, 1.6, False) for k in (-1, 1)],
                          colors=("Flor",) + LEAVES, tris=1500),
}


def solid_boxes(name):
    """As Hitboxes fixas do modelo na escala 1, no frame da âncora: (cx, cy, cz, sx, sy, sz, redondo)."""
    return list(MODELS[name]["solids"])


# ---------------------------------------------------------------------------------------------------- gramado (parte E, Task 2)
# Os quatro modelos do gramado com mais vida (art/blender/Natureza.py), espalhados pelo builder/lawn.py. Cada um no frame da
# âncora (chão em y = 0, centro em x = z = 0, a Pivot na origem), na escala 1; a âncora escala pelo número sorteado.
#   box     a caixa (min, max) do modelo na escala 1
#   solids  as Hitboxes (como em MODELS): só o tronco das árvores, um cilindro em pé do chão até o começo da copa; o tufo e o toco
#           não colidem
#   colors  os rótulos que a âncora repinta (Color_<Rótulo>): as folhas e, na árvore florida, a copa (3 tons da cor da flor);
#           no tufo as duas flores
#   foot    o raio do pé da peça no chão (o tronco da árvore, o tufo e o toco inteiros), que o lawn.py usa para afastar de tudo
#   tris    limite de triângulos (as árvores até 1.500 e o resto até 600)
LAWN_TREES = ("ArvoreAlta", "ArvoreFlorida")
LAWN_MODELS = LAWN_TREES + ("TufoFlores", "Toco")
BLOSSOM_TONES = ("Copa", "CopaEscura", "CopaClara")

LAWN = {
    "ArvoreAlta": dict(box=((-3.5, 0.0, -3.5), (3.5, 15.5, 3.5)), solids=[(0.0, 3.5, 0.0, 1.3, 7.0, 1.3, True)], colors=LEAVES,
                       tris=1500, foot=0.7),
    "ArvoreFlorida": dict(box=((-4.5, 0.0, -4.5), (4.5, 10.4, 4.5)), solids=[(0.0, 2.4, 0.0, 1.3, 4.8, 1.3, True)],
                          colors=LEAVES[:2] + BLOSSOM_TONES, tris=1500, foot=0.75),
    "TufoFlores": dict(box=((-1.2, 0.0, -1.2), (1.2, 1.3, 1.2)), solids=[], colors=("Flor", "Flor2") + LEAVES, tris=600, foot=1.2),
    "Toco": dict(box=((-1.2, 0.0, -1.2), (1.2, 1.35, 1.2)), solids=[], colors=(), tris=600, foot=1.1),
}
