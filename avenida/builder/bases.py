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
  STAGE              o palco da esteira (modelo PalcoEsteira), do lado de fora do muro, no gramado do lado do caminho do portão
                     (pedido do dono, 24/12: "a esteira tinha que ficar pra fora da base, de frente pra praça"): `at` o centro no
                     frame do terreno, `radius` o disco, `inner` o degrau de cima, `step` e `top` as duas alturas, `yaw` o giro da
                     esteira: quem corre olha RETO para o centro da praça, onde ficam a fonte e a árvore de Natal (correção do dono, 24/12:
                     "tem que ir pro centro de onde tá a árvore"); ele sai do lugar do palco (atan2), nunca à mão, e o Config faz a mesma
                     conta. `back` quanto a origem dela fica atrás do centro (as frentes compridas e as curtas ficam no meio), `clear` a
                     folga em volta sem enfeite do sorteio, `sight` a meia largura da linha até a praça sem nada alto (clear_stages),
                     `spots` os holofotes: a que ângulo da frente fica cada um dos dois lados (a frente e a subida ficam livres), `stones`
                     as pedras que levam do caminho do portão até a subida, `light` a luz de noite em cima do palco (uma PointLight só, apagada de dia e com gráficos baixos) e `pool` a poça de
                     luz na grama em volta (a imagem das poças dos postes, que fica também com gráficos baixos)
  TREADMILL          a âncora Treadmill do terreno (x, z), em cima do palco; com STAGE["yaw"] e STAGE["top"], a mesma do
                     Config.PlotLook.Treadmill (At, Yaw, Up)
  MINT               a âncora Farm do terreno (x, z): a máquina de dinheiro grande, com a frente (+X) para o caminho
  YARD               o quintal (modelo Quintal4, com as luzes do caminho de vidro e o piso dos tesouros, e o piso em blocos): o piso da máquina, as pedras que o ligam ao caminho, a mesa do
                     plano (`table`: o centro e o raio do tapete dela), os canteiros da frente e as lampadinhas do caminho, em (u, w,
                     tamanhos) no frame do terreno
  TRIS               o limite de triângulos de cada modelo (as bases contam 7 vezes nas vistas, R-A16c: tudo enxuto)
  FARM_MACHINES_MAX  quantas máquinas de dinheiro uma base tem no máximo (Config.PlotLook.FarmMachines)
  CORRIDOR_CLEAR     a folga mínima entre a linha reta do chafariz até a frente de cada base e qualquer Hitbox
"""
import math

from common import MAP

COLORS = [(255, 90, 80), (255, 160, 60), (255, 220, 70), (90, 200, 110), (60, 190, 230), (110, 120, 250), (230, 110, 220)]
LINES = dict(inset=2.0, front=32.5, width=0.8, radius=3.0, gap=4.4, thick=0.04, edge=0.15)
# o lugar do prédio atrás da casa (Shared/LevelBook.Tower: Z, D, Back e W), em studs para trás do centro do terreno: from, to e a meia largura; room = a folga de cada
# coisa do gramado (a copa da árvore)
TOWER = dict(**{"from": 7.65, "to": 51}, half=15, room=dict(Tree=5, LawnTree=4, Bush=2, Flowers=1.5, Rock=2.5, LawnStump=2, LawnTuft=2.5))

STAGE = dict(at=(17.0, 56.0), radius=10.0, inner=8.8, step=0.35, top=0.7, sink=0.07, back=2.5, clear=1.2, sight=2.0, spots=(62, 90, 118),
             stones=((-11.3, -4.4), (-9.2, -6.9)),
             light=dict(y=7.0, range=42.0, brightness=2.3, color=(255, 214, 140)), pool=dict(size=40.0, y=0.2, alpha=0.45))
STAGE["yaw"] = round(math.degrees(math.atan2(MAP["PlotRadius"] - STAGE["at"][1], STAGE["at"][0])), 2)
TREADMILL = (round(STAGE["at"][0] + STAGE["back"] * math.cos(math.radians(STAGE["yaw"])), 2),
             round(STAGE["at"][1] - STAGE["back"] * math.sin(math.radians(STAGE["yaw"])), 2))
MINT = (-18.5, 8.0)
YARD = dict(
    pads=dict(FarmPad=(-18.1, 8.0, 17.8, 18.6)),  # nome: (u, w, tamanho em u, tamanho em w)
    corner=0.7,
    links=[(-5.35, 8.0, 2.0, 5.2), (-7.9, 8.0, 2.0, 4.4)],
    treasure=(-16.4, 24.7, 20.0, 13.2),  # o piso dos tesouros, logo depois do portão, à esquerda (Shared/TreasureBook.At)
    step=(-5.2, 21.6, 1.8, 4.6),  # a pedra que liga o piso dos tesouros ao caminho
    table=(17.4, 9.0, 5.2),
    beds=[(16.6, 29.9, 19.6, 2.9)],  # o canteiro da frente, encostado na linha pintada (do outro lado ficam os tesouros)
    lamps=[(5.7, 26.4), (-5.7, 26.4), (5.7, 0.6), (-5.7, 0.6)],
)
TRIS = dict(Cerca1=1000, Cerca2=1000, Cerca3=1000, Farm=330, Esteira=560, LinhasBase=160, Quintal2=3400, Quintal3=3600, Quintal4=3600, PalcoEsteira=1800)
PORTAO_TRIS = dict(Portao1=1200, Portao2=1500, Portao3=1450)  # as folhas do portão de cada cercado (art/blender/Portoes.py), como desenhadas; entra uma por base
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
