"""
Bases em 3D por completo (fase 3, Task 27; spec A.9 item 2 e A.10 "Bases: linhas pintadas"): as medidas que o gerador
(world.build_plot), o desenho (art/blender/Bases.py) e os testes dividem. As do PlotBuilder (as cercas, a máquina de
dinheiro, a placa do dono e a esteira) ficam no Config.PlotLook e chegam ao Blender pelo art/blender/baselayout.luau.

  COLORS             a cor de cada terreno, na ordem dos terrenos (as estacas dos cantos, as linhas pintadas e o neon da placa
                     do dono); a mesma lista do Config.PlotLook.Colors (o pytest confere)
  LINES              as linhas pintadas no chão em volta de cada base, no frame do terreno (u = tangente, w = frente): a borda
                     de fora recuada `inset` da borda do terreno nos lados e no fundo (os cercados ficam na borda) e, na
                     frente, em w = `front` (1 stud antes do portão); aberta no caminho do portão (|u| < `gap`); `width` de
                     largura e `thick` de espessura; no modelo LinhasBase os cantos são redondos (raio `radius`, o de fora) e
                     a faixa ganha uma borda branca de `edge` de cada lado (aparece em qualquer chão); nas faixas em blocos
                     (sem o modelo) os cantos ficam retos e sem a borda
  TREADMILL          a âncora Treadmill do terreno (x, z): a esteira de velocidade (spec parte D), do outro lado do caminho, em
                     frente à farm; a mesma do Config.PlotLook.Treadmill.At
  MINT               a âncora Farm do terreno (x, z): a máquina de dinheiro grande, com a frente (+X) para o caminho
  YARD               o quintal (modelo Quintal e os pisos em blocos): o piso da máquina, o tapete da esteira, as pedras que ligam os dois ao
                     caminho, os canteiros da frente e as lampadinhas do caminho, em (u, w, tamanhos) no frame do terreno
  TRIS               o limite de triângulos de cada modelo (as bases contam 7 vezes nas vistas, R-A16c: tudo enxuto)
  FARM_MACHINES_MAX  quantas máquinas de dinheiro uma base tem no máximo (Config.PlotLook.FarmMachines)
  CORRIDOR_CLEAR     a folga mínima entre a linha reta do chafariz até a frente de cada base e qualquer Hitbox
"""
import math

from common import MAP

COLORS = [(255, 90, 80), (255, 160, 60), (255, 220, 70), (90, 200, 110), (60, 190, 230), (110, 120, 250), (230, 110, 220)]
LINES = dict(inset=2.0, front=32.5, width=0.8, radius=3.0, gap=4.4, thick=0.04, edge=0.15)
TREADMILL = (20.0, 8.0)
MINT = (-18.5, 8.0)
YARD = dict(
    pads=dict(FarmPad=(-18.1, 8.0, 17.8, 18.6), TreadPad=(17.9, 8.0, 18.2, 14.0)),  # nome: (u, w, tamanho em u, tamanho em w)
    corner=0.7,
    links=[(-5.35, 8.0, 2.0, 5.2), (-7.9, 8.0, 2.0, 4.4), (5.35, 8.0, 2.0, 5.2), (7.75, 8.0, 1.7, 4.4)],
    beds=[(-16.6, 29.9, 19.6, 2.9), (16.6, 29.9, 19.6, 2.9)],  # os canteiros da frente, encostados na linha pintada
    lamps=[(5.7, 26.4), (-5.7, 26.4), (5.7, 0.6), (-5.7, 0.6)],
)
TRIS = dict(Cerca1=1000, Cerca2=1000, Cerca3=1000, Farm=330, Esteira=560, LinhasBase=160, Quintal=3300)
PORTAO_TRIS = dict(Portao1=1150, Portao2=1400, Portao3=1450)  # as folhas do portão de cada cercado (art/blender/Portoes.py), como desenhadas; entra uma por base
PORTAO_VELHO = {1: 210, 2: 186, 3: 247}  # o portão desenhado na Cerca<n> (peças Portao_): o PlotBuilder tira, então não conta no peso
ESTEIRA_TRIS = 8300  # cada uma das 15 esteiras dos níveis (art/blender/Esteiras.py), como desenhada; no mapa entra uma por base
MAQUINA_TRIS = 16500  # cada uma das 15 máquinas de dinheiro dos níveis (art/blender/Maquinas.py), como desenhada; no mapa entra uma por base
LONGE_TRIS = 3300  # o que sobra de uma esteira ou máquina de nível vista de longe: o miúdo (as peças Perto) some da tela (Shared/CullRules.Near, BaseNear)
FARM_MACHINES_MAX = 3
CORRIDOR_CLEAR = 0.3


def _edges():
    """(u de fora dos lados, w de fora do fundo, w de fora da frente) da faixa."""
    L = LINES
    return MAP["PlotWidth"] / 2 - L["inset"], -MAP["PlotDepth"] / 2 + L["inset"], L["front"]


def line_strips():
    """As faixas em blocos: [(u0, u1, w0, w1)] no frame do terreno. Os lados vão do fundo até a frente; o fundo e as duas
    metades da frente ficam entre os lados (encostam neles, sem cobrir)."""
    xo, bo, fo = _edges()
    wd, g = LINES["width"], LINES["gap"]
    xi, bi, fi = xo - wd, bo + wd, fo - wd
    return [(-xo, -xi, bo, fo), (xi, xo, bo, fo), (-xi, xi, bo, bi), (-xi, -g, fi, fo), (g, xi, fi, fo)]


def line_path(steps=4):
    """A linha do meio da faixa do modelo, com os cantos redondos, aberta no caminho do portão: [(u, w, nu, nw)], o ponto e
    a normal para fora (de tamanho 1), da ponta direita do vão, dando a volta pela direita, o fundo e a esquerda, até a
    ponta esquerda. A borda de fora é o ponto + normal * width / 2 (nos cantos, o raio `radius`); a de dentro, o ponto -."""
    xo, bo, fo = _edges()
    half = LINES["width"] / 2
    uc, bc, fc = xo - half, bo + half, fo - half  # a linha do meio
    rc = LINES["radius"] - half
    out = [(LINES["gap"], fc, 0.0, 1.0)]
    # cantos: o centro do arco e os ângulos (graus) de começo e fim, na ordem da volta
    for cu, cw, a0, a1 in ((uc - rc, fc - rc, 90, 0), (uc - rc, bc + rc, 0, -90), (-uc + rc, bc + rc, -90, -180),
                           (-uc + rc, fc - rc, 180, 90)):
        for k in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * k / steps)
            nu, nw = math.cos(a), math.sin(a)
            out.append((cu + rc * nu, cw + rc * nw, nu, nw))
    out.append((-LINES["gap"], fc, 0.0, 1.0))
    return out
