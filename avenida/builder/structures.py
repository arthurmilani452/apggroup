"""
Construções que ainda eram blocos (fase 3, Task 19c): as medidas dos modelos do Blender (art/blender/Construcoes.py) num
lugar só, para o desenho, o gerador (props.py, chamado pelo world.py e pelo skyline.py) e os testes.

Cada modelo é desenhado na escala 1, no frame da âncora da versão em blocos de hoje (o pé da âncora em y = 0, a peça Pivot
na origem), no tamanho de referência abaixo:
  Farol            o farol do mar da Praia (skyline.lighthouse, fora dos muros): a pedra de LIGHTHOUSE["rock"] (a âncora
                   gira como a pedra), a torre listrada, a lanterna de vidro com a luz (Luz, _Neon) que gira e a cúpula
  CaixaDagua       a caixa-d'água do Deserto: 4 pernas em (+-3, +-3), o tanque redondo em cima, o telhado e a escada (+X)
  CasaVila1, 2     as casinhas de adobe da vila do Deserto: o corpo de VILLA (a âncora estica em x e z para o corpo
                   sorteado), a porta e o toldo listrado na frente (-Z, para a pista); a 1 com o telhado reto e as vigas, a 2
                   com a cúpula
  MuroDeserto      o muro de arenito com o arco do Deserto (o arco de pedra em blocos): os 2 pilares em x = +-9 (girados
                   +-4 graus) e a passagem no meio
  Carrossel        o carrossel do Bairro Nobre (o gazebo em blocos): o chão redondo, as 6 colunas douradas em ROUND["cols"]
                   (as Hitboxes), a lona listrada e o giro (Giro: o tablado, os cavalinhos e os cabos) que roda
  PalmeiraImperial a palmeira-imperial do Bairro Nobre (props.royal_palm), escala s: o tronco de 6,5 é a Hitbox
  Balaustrada      um trecho da balaustrada do Bairro Nobre (props.balustrade) de BALUSTER["piece"] entre os centros dos
                   pilares; a balaustrada comprida vira trechos iguais (a âncora estica no X)
  TopiariaBola     a topiaria de bola num cabo, no vaso (props.topiary, kind "ball")
  TopiariaTorre    a topiaria de três bolas empilhadas, no vaso (kind "stack")
  PortaoMansao     o portão dourado da mansão: os 2 pilares de mármore em x = +-5,2 e as 7 grades (as Hitboxes)
  FonteNobre       o chafariz do Bairro Nobre: a bacia de 12 e a coluna (as Hitboxes), a taça dourada e a água (Alpha_)
  CoberturaPosto   a cobertura do posto (props.gas_canopy, w x d de CANOPY): as 4 colunas, as 2 ilhas e as 4 bombas são
                   as Hitboxes
  CercaBranca      um lado da cerca branca de ripas da casinha do Bairro, de FENCE["length"] (a âncora estica no X): o
                   pilar do portãozinho em -X e o da ponta em +X; não colide (como os blocos)
  Parquinho        o parquinho do Bairro: o escorregador (-X) e os 2 balanços (+X); os postes dos balanços são as Hitboxes
  Passarela        a passarela de madeira da calçada até o píer da Praia, ao longo de Z: o piso é a Hitbox (anda-se nele)

MODELS[nome]:
  box     a caixa (min, max) da versão em blocos na escala 1, no frame da âncora (o modelo fica nela)
  solids  as Hitboxes, só onde a versão em blocos colide: (cx, cy, cz, sx, sy, sz, redondo[, giro]), redondo = cilindro em
          pé de diâmetro sx, giro = graus em Y em volta do próprio centro (os pilares do muro)
  colors  os rótulos que a âncora repinta (Color_<Rótulo>, a cor sorteada de hoje)
  loose   os rótulos do desenho que ficam fora das Hitboxes na altura de quem anda, e não colidem (como os blocos: a escada
          da caixa-d'água, o toldo e os vasos da casinha, os cavalinhos, os trilhos e os arabescos do portão, a taça e a
          água do chafariz, as mangueiras das bombas, o escorregador e os balanços, o corrimão da passarela)
  tall    quanto o modelo pode passar da altura dos blocos (a lona do carrossel e a cúpula da casinha sobem um pouco)
  tris    limite de triângulos
SPIN[nome] / RPM[nome]: as peças que se mexem (rótulo -> (ponto, eixo)) e o atributo Spin = "<rótulo>:<rpm>" (a Vida no mapa
gira a peça), como os marcos (landmarks.py). ALPHAS[nome]: Alpha_<Rótulo> (o vidro e a água).
"""
import math

LIGHTHOUSE = dict(rock=(26.0, 5.0, 22.0), ry=20.0, levels=4, level=7.0, d0=9.0, dd=0.8)  # a torre em 4 andares de 7, d 9 - 0,8 k
TANK = dict(leg=(3.0, 0.6, 12.0), tank=(12.0, 6.0, 9.0), roof=(1.2, 10.0), top=(1.0, 4.0), ladder=(4.7, 0.3, 16.0, 1.4))
VILLA = (12.5, 6.4, 12.0)  # o corpo de referência da casinha de adobe (largura, altura, fundo); a âncora estica em x e z
ARCH = dict(pillar=(9.0, 6.0, 14.0, 7.0, 4.0), lintel=(26.0, 4.2, 6.4, 15.5), top=(15.0, 1.6, 4.6, 18.2))
ROUND = dict(floor=(11.0, 0.6), cols=(4.4, 0.7, 6.6))  # o gazebo (Carrossel): o chão (d, h) e as colunas (raio, d, h)
BALUSTER = dict(piece=7.0)
FENCE = dict(length=7.5)
CANOPY = (24.0, 14.0, 8.2)  # largura, fundo e altura da cobertura do posto (props.gas_canopy)
BOARDWALK = (4.6, 0.8, 47.75)  # largura, grossura e comprimento da passarela (a areia seca acaba a 72 da pista)

STRUCTURE_TRIS = 4000  # os marcos e as casas
PROP_TRIS = 1500  # enfeites de rua (a regra dos objetos de rua e placas)


def _cols():
    r, d, h = ROUND["cols"]
    return [(round(r * math.cos(math.radians(60 * k)), 6), 0.3 + h / 2, round(r * math.sin(math.radians(60 * k)), 6), d, h, d, True)
            for k in range(6)]


MODELS = {
    "Farol": dict(box=((-13.0, 0.0, -11.0), (13.0, 39.0, 11.0)), solids=[], colors=(), loose=(), tall=1.1,
                  tris=STRUCTURE_TRIS),
    "CaixaDagua": dict(box=((-5.0, 0.0, -5.0), (5.0, 20.2, 5.0)),
                       solids=[*[(kx * 3.0, 6.0, kz * 3.0, 0.6, 12.0, 0.6, False) for kx in (-1, 1) for kz in (-1, 1)],
                               (0.0, 15.0, 0.0, 9.0, 6.0, 9.0, True)],
                       colors=(), loose=("Escada",), tall=1.1, tris=3000),
    "CasaVila1": dict(box=((-6.75, 0.0, -8.7), (6.75, 7.2, 6.5)), solids=[(0.0, 3.2, 0.0, *VILLA, False)],
                      colors=("Parede",), loose=("Toldo", "Vaso"), tall=1.25, tris=STRUCTURE_TRIS),
    "CasaVila2": dict(box=((-6.75, 0.0, -8.7), (6.75, 7.2, 6.5)), solids=[(0.0, 3.2, 0.0, *VILLA, False)],
                      colors=("Parede",), loose=("Toldo", "Vaso"), tall=1.45, tris=STRUCTURE_TRIS),
    "MuroDeserto": dict(box=((-13.104, 0.0, -3.701), (13.104, 19.0, 3.701)),
                        solids=[(k * 9.0, 7.0, 0.0, 6.0, 14.0, 7.0, False, k * 4.0) for k in (-1, 1)],
                        colors=(), loose=(), tall=1.1, tris=STRUCTURE_TRIS),
    "Carrossel": dict(box=((-5.7, 0.0, -5.7), (5.7, 8.5, 5.7)), solids=_cols(), colors=(), loose=("Giro",), tall=1.45,
                      tris=STRUCTURE_TRIS),
    "PalmeiraImperial": dict(box=((-5.238, 0.0, -5.5), (5.238, 14.95, 5.5)), solids=[(0.0, 3.25, 0.0, 1.5, 6.5, 1.5, True)],
                             colors=(), loose=(), tall=1.1, tris=800),
    "Balaustrada": dict(box=((-4.0, -0.05, -0.5), (4.0, 2.55, 0.5)), solids=[], colors=(), loose=(), tall=1.1, tris=PROP_TRIS),
    "TopiariaBola": dict(box=((-1.3, 0.0, -1.3), (1.3, 5.0, 1.3)), solids=[], colors=(), loose=(), tall=1.1, tris=800),
    "TopiariaTorre": dict(box=((-1.1, 0.0, -1.1), (1.1, 5.6, 1.1)), solids=[], colors=(), loose=(), tall=1.1, tris=800),
    "PortaoMansao": dict(box=((-6.0, 0.0, -0.8), (6.0, 7.3, 0.8)),
                         solids=[*[(k * 5.2, 3.0, 0.0, 1.6, 6.0, 1.6, False) for k in (-1, 1)],
                                 *[(round(-3.3 + 1.1 * k, 6), 2.4, 0.0, 0.3, 4.6, 0.3, False) for k in range(7)]],
                         colors=(), loose=("Trilho", "Arabesco", "Brasao"), tall=1.1, tris=PROP_TRIS),
    "FonteNobre": dict(box=((-6.0, 0.0, -6.0), (6.0, 7.2, 6.0)),
                       solids=[(0.0, 0.7, 0.0, 12.0, 1.4, 12.0, True), (0.0, 3.4, 0.0, 1.6, 4.0, 1.6, True)],
                       colors=(), loose=("Taca", "Jato"), tall=1.2, tris=3000),
    "CoberturaPosto": dict(box=((-12.1, 0.0, -7.1), (12.1, 9.4, 7.1)),
                           solids=[*[(kx * 9.0, 4.1, kz * 4.5, 0.9, 8.2, 0.9, False) for kx in (-1, 1) for kz in (-1, 1)],
                                   *[(k * 4.5, 0.4, 0.0, 2.2, 0.8, 7.0, False) for k in (-1, 1)],
                                   *[(k * 4.5, 2.4, j * 1.9, 1.5, 3.2, 1.1, False) for k in (-1, 1) for j in (-1, 1)]],
                           colors=(), loose=("Mangueira",), tall=1.1, tris=3000),
    "CercaBranca": dict(box=((-3.975, 0.0, -0.225), (3.8, 2.0, 0.225)), solids=[], colors=(), loose=(), tall=1.1, tris=800),
    "Parquinho": dict(box=((-4.5, 0.0, -2.8), (10.2, 5.5, 2.8)),
                      solids=[(dx, 2.6, dz, 0.35, 5.2, 0.35, False) for dx in (6.0, 9.5) for dz in (-2.6, 2.6)],
                      colors=(), loose=("Escorregador", "Balanco"), tall=1.2, tris=2500),
    "Passarela": dict(box=((-2.65, 0.0, -23.875), (2.65, 1.95, 23.875)), solids=[(0.0, 0.4, 0.0, *BOARDWALK, False)],
                      colors=(), loose=("Corrimao",), tall=1.1, tris=PROP_TRIS),
}

SPIN = {
    "Farol": {"Luz": ((0.0, 35.0, 0.0), (0.0, 1.0, 0.0))},
    "Carrossel": {"Giro": ((0.0, 0.0, 0.0), (0.0, 1.0, 0.0))},
}
RPM = {"Farol": ("Luz", 4.0), "Carrossel": ("Giro", 3.0)}
ALPHAS = {"Farol": {"Vidro": 0.45}, "FonteNobre": {"Agua": 0.3, "Jato": 0.35}}


def solid_boxes(name):
    """As Hitboxes do modelo na escala 1, no frame da âncora: (cx, cy, cz, sx, sy, sz, redondo[, giro])."""
    return list(MODELS[name]["solids"])


def spin_attribute(name):
    """O valor do atributo Spin da âncora ("<rótulo>:<rpm>") ou None."""
    if name not in RPM:
        return None
    label, rpm = RPM[name]
    return f"{label}:{rpm:g}"
