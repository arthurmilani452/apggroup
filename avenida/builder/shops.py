"""
Os 5 estabelecimentos do teste (GDD 7.1 a 7.3): prédio, caixa (Register), postos de segurança,
porta dos fundos, luz de alarme e, nos Eletrônicos, câmeras; na Joalheria, lasers.

Cada loja fica ao lado da pista, centrada em x = 45 + Start (o Register fica nesse x).
Coordenadas locais da loja: u = deslocamento em X, d = distância a partir da calçada (para longe da pista).
"""
import math

import decor
import common
import interiors
import letreiros
import ruas
from common import MAP, SHOPS
from rbxlx import CF, Color, Content, Inst, Token, UDim2
from swap import anchor, hitbox

FLOOR_TOP = 0.2  # topo do piso da loja (acima do piso da zona, que fica em 0,05)
# Fase 3: lojas maiores. O desenho abaixo continua nas medidas antigas (W0, D0, H0, em "unidades de desenho"); toda peça
# passa pelos envoltórios _pbox, _vbox, _DD... que multiplicam u e d por scale(loja) e as alturas por SY.
S = 1.5  # Task 6: 1,5 vez maiores no chão (66 x 54, paredes de 14)
# Task 16c (spec A.10): mais S2 no chão, o maior que cabe em cada loja (test_shops_fit_their_zones). As medidas de cada
# loja saem só daqui (scale, size).
#   - 1,5 não cabe em nenhuma: o meio de cada loja fica a 50 studs da divisa com a zona seguinte, e a pegada (footprint,
#     W + 4) passaria da reserva dos pilares do arco (4 studs antes da divisa). O maior que cabe é 4/3: 33·S2 + 2 = 46,
#     a loja de 88 x 72.
#   - o Quiosque não fica mais fundo: o mar da Praia começa em |z| = 80 (a água não muda) e o fundo dele, com a faixa de
#     mistura do terreno, já chega lá (24 + 54 + 2). Ele cresce só ao longo da avenida: o desenho dele é mais largo
#     (WIDE0), na escala da Task 6 (S2 = 1): 88 x 54, a largura das outras; dentro, tudo fica onde estava (o interior com
#     escala 1) e sobra chão dos lados.
S2 = dict(Pastelaria=4 / 3, Quiosque=1.0, Posto=4 / 3, Eletronicos=4 / 3, Joalheria=4 / 3)
W0, D0, H0 = 44, 36, 9  # largura, profundidade e altura das paredes no desenho
WIDE0 = dict(Quiosque=88 / S)  # largura no desenho das lojas que crescem só ao longo da avenida
H = 18  # paredes de 18 em todas
SY = H / H0  # escala das alturas: 2
H6 = 14  # a parede da loja da Task 6: os modelos da placa (Task 8) e do interior (Task 9) foram desenhados nela
DOOR = 8  # meia largura da porta da frente
DOOR_TOP = 6 * SY  # o vão da frente vai do piso até a verga (o Lintel, que começa 6 acima do piso no desenho): 12
# Task 19 (spec A.7): a porta da frente, duas folhas de vidro com moldura no vão (o Model FrontDoor). Cada folha é a âncora
# do modelo PortaLojaFolha (art/blender/Portas.py), desenhada no frame da Anchor dela: a origem na dobradiça, no chão do
# vão; x da dobradiça para o meio do vão, y para cima, z a espessura. A dobradiça fica LEAF_HINGE do meio (um pouco para
# dentro do vão: aberta 95 graus, a folha não entra no batente nem no forro da fachada) e a folha cobre de LEAF_X[0] (atrás
# do eixo, rente ao batente) até LEAF_X[1] (a 0,05 do meio). O Panel (a colisão da folha) é a caixa inteira dela.
DOOR_MODEL = "PortaLojaFolha"
LEAF_HINGE = DOOR - 0.35
LEAF_X = (-0.3, LEAF_HINGE - 0.05)
LEAF_Y = (0.4, DOOR_TOP - 0.3)  # 0,4 de folga embaixo (passa por cima do meio-fio e do tapete) e 0,3 até a verga
LEAF_T = 0.4  # espessura
LEAF_GLASS_ALPHA = 0.9  # o Panel na versão em blocos: vidro quase invisível (não tapa a câmera da revelação; segura tiro)
# Parte D, Task 1: a placa FECHADA da porta (FechadoSign), direto na loja (fora da Shell e do FrontDoor: o Swaps esconderia
# as peças de uma âncora). No lugar ela fica apagada: invisível, sem colisão, toque nem consulta, com a SurfaceGui (o texto
# SHOP_FECHADA, que a tela traduz) e a luz vermelha desligadas; o servidor (ShopStock) acende tudo quando a loja fica sem
# estoque na rodada. Fica no meio do vão da porta, entre a frente da parede e o vidro das folhas fechadas (não bate na folha
# que abre para dentro; a que abre para fora só passa por ela no giro), pendurada a GAP da verga, acima da cabeça de quem
# entra, virada para a rua. Nada aqui sorteia.
CLOSED_SIGN = dict(w=9.0, h=2.2, t=0.2, gap=0.3, color=(200, 32, 44), text=(255, 246, 236))
CLOSED_LIGHT = dict(color=(255, 40, 40), range=14.0, brightness=3.0)
ROOF_TOP = FLOOR_TOP + (H0 + 1) * SY  # topo do telhado (1 de espessura no desenho)
EDGE = 35  # |z| onde a loja começa (depois da calçada, que acaba em 34,95)
SIDE = dict(Pastelaria=1, Quiosque=-1, Posto=1, Eletronicos=-1, Joalheria=1)
GUARD_KIND = dict(Pastelaria="Pasteleiro", Quiosque="SalvaVidas", Posto="Posto", Eletronicos="Eletronicos", Joalheria="Joalheria")
FONT_BLACK, FACE_FRONT, SIZING_PPS = 20, 5, 1
VISUAL = dict(collide=False, CanTouch=False, CanQuery=False)  # a placa do telhado só enfeita: nada colide

PALETTE = dict(
    Pastelaria=dict(wall=(250, 225, 150), trim=(200, 60, 50), roof=(200, 60, 50), sign=(200, 60, 50), text=(255, 240, 200), title="PASTEL & CIA"),
    Quiosque=dict(wall=(255, 255, 255), trim=(46, 214, 200), roof=(205, 170, 105), sign=(46, 214, 200), text=(255, 255, 255), title="QUIOSQUE MARÉ"),
    Posto=dict(wall=(215, 140, 100), trim=(190, 100, 70), roof=(170, 90, 65), sign=(90, 150, 80), text=(255, 245, 220), title="POSTO ESTRADA"),
    Eletronicos=dict(wall=(34, 34, 48), trim=(163, 91, 255), roof=(26, 26, 38), sign=(22, 22, 32), text=(46, 230, 214), title="ELETRO ZAP"),
    Joalheria=dict(wall=(250, 250, 250), trim=(255, 200, 61), roof=(240, 240, 235), sign=(40, 90, 50), text=(255, 200, 61), title="JOALHERIA ESTRELA"),
)
EXTRA_W = dict(Posto=10)  # o Posto tem o totem de preços ao lado do prédio, do lado do começo da zona (-X), no desenho
# vão da parede da frente atrás de cada vitrine (Window0 e Window1): em u, no desenho (o vidro vai de 7,5 a 18,5); em
# altura, em studs acima do piso (o vidro vai de 4,5 a 12,5). O vidro cobre o vão, então ninguém passa e a linha de visão
# dos seguranças é a mesma; quem passa na calçada vê o interior (os itens Vitrine* do interiors.LAYOUT)
WINDOW_OPENING = dict(u=(8.0, 18.0), y=(4.8, 12.2))
# Task 16c: por dentro, três ambientes (em studs da loja: u em X a partir do centro, d a partir da frente para o fundo),
# marcados por peças fantasmas na pasta Rooms, de parede a parede e do chão ao teto:
#   SalesFloor   o salão, da porta até SALES_END (no desenho; 1,5 atrás do balcão): o caixa fica nele, onde sempre esteve;
#   DisplayArea  as vitrines, do salão até a divisória: os pedestais dos itens das vitrines (Task 18, interiors.LOOT);
#   BackRoom     a sala dos fundos, da divisória até a parede do fundo: a porta dos fundos e o pedestal do Lendário.
# A divisória (duas peças Partition, que colidem) tem o vão PASSAGE (u0, u1, em studs) do chão ao teto. Ela fica, em cada
# loja, onde os postos de segurança e os lasers deixam livre (PARTITION_D, o meio dela, em studs; a Task 18 montou o
# interior em volta dela, e o modelo Fachada<ShopId> embrulha a divisória neste lugar); o vão fica na linha da câmera do
# fundo dos Eletrônicos até o caixa.
SALES_END = 17
PARTITION_D = dict(Pastelaria=54.5, Quiosque=37.175, Posto=57.0, Eletronicos=52.0, Joalheria=54.6)
PARTITION_T = 1.0
PASSAGE = (-23.0, -13.0)


def scale(shop_id):
    """Do desenho para a loja de verdade, no chão (u, d e tamanhos): S·S2. A parede tem 1 no desenho."""
    return S * S2[shop_id]


def width0(shop_id):
    """A largura da loja no desenho (W0; o Quiosque, mais largo)."""
    return WIDE0.get(shop_id, W0)


def size(shop_id):
    """(W, D): largura e profundidade da loja de verdade (88 x 72; o Quiosque, 88 x 54)."""
    return width0(shop_id) * scale(shop_id), D0 * scale(shop_id)


def window_opening(shop_id):
    """O vão atrás de cada vitrine em studs da loja: u (u0, u1) e altura acima do piso (y0, y1)."""
    k = scale(shop_id)
    return dict(u=tuple(u * k for u in WINDOW_OPENING["u"]), y=WINDOW_OPENING["y"])


# ---- envoltórios: recebem as medidas do desenho (antigas) e criam a peça na escala nova, em volta do canto da loja
_O = dict(xc=0.0, zo=0.0, k=S, w0=W0)  # da loja que está sendo montada: o canto, a escala no chão e a largura no desenho


def _X(x):
    return _O["xc"] + (x - _O["xc"]) * _O["k"]


def _Z(z):
    return _O["zo"] + (z - _O["zo"]) * _O["k"]


def _Y(y):
    return FLOOR_TOP + (y - FLOOR_TOP) * SY


def _boxlike(fn):
    def wrap(parent, name, cx, cy, cz, sx, sy, sz, *a, **kw):
        return fn(parent, name, _X(cx), _Y(cy), _Z(cz), sx * _O["k"], sy * SY, sz * _O["k"], *a, **kw)
    return wrap


_pbox, _vbox, _ghost = (_boxlike(f) for f in (common.pbox, common.vbox, common.ghost))
DD, Wg = _boxlike(decor.D), _boxlike(decor.Wg)


def _furniture(fn):
    """Como _boxlike, mas com as alturas do interior (as da loja da Task 6 vezes S2, como o modelo Dentro<ShopId>): o
    balcão (interiors.counter) e o caixa."""
    def wrap(parent, name, cx, cy, cz, sx, sy, sz, *a, **kw):
        ky = H6 / H0 * _O["k"] / S
        return fn(parent, name, _X(cx), FLOOR_TOP + (cy - FLOOR_TOP) * ky, _Z(cz), sx * _O["k"], sy * ky, sz * _O["k"], *a, **kw)
    return wrap


_fpbox, _fvbox = _furniture(common.pbox), _furniture(common.vbox)


def C(parent, name, cx, cy, cz, h, d, color, *a, axis="y", **kw):
    return decor.C(parent, name, _X(cx), _Y(cy), _Z(cz), h * (SY if axis == "y" else _O["k"]), d * _O["k"], color, *a, axis=axis,
                   **kw)


def B(parent, name, cx, cy, cz, d, color, *a, **kw):
    return decor.B(parent, name, _X(cx), _Y(cy), _Z(cz), d * _O["k"], color, *a, **kw)


def _dsign(parent, name, cx, cy, cz, sx, sy, sz, *a, **kw):
    return decor.sign(parent, name, _X(cx), _Y(cy), _Z(cz), sx * _O["k"], sy * SY, sz * _O["k"], *a, **kw)


def _light(part_, color, rng, brightness):
    decor.light(part_, color, rng * _O["k"], brightness)


def center_x(shop_id):
    return MAP["AvenueStartX"] + SHOPS[shop_id][1]


def footprint(shop_id):
    """(cx, cz, largura, profundidade) ocupados pela loja, para os biomas não pisarem em cima: o prédio com 2 studs de
    folga e, no Posto, o totem do lado -X (então cx fica à esquerda do meio da loja)."""
    s, (w, d) = SIDE[shop_id], size(shop_id)
    extra = EXTRA_W.get(shop_id, 0) * scale(shop_id)
    return center_x(shop_id) - extra / 2, s * (EDGE + d / 2), w + 4 + extra, d + 4


def _sign(parent, name, cx, cy, cz, sx, sy, sz, color, text, text_color, face_ry, key=None, **kw):
    """Placa com texto (SurfaceGui na face da frente) virada para `face_ry` (0: olha -Z, 180: olha +Z), em studs de verdade.
    key vira o atributo TextKey do TextLabel (a tela troca o texto pelo idioma do jogador)."""
    board = common.pbox(parent, name, cx, cy, cz, sx, sy, sz, color, ry=face_ry, **kw)
    board.add(Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=24.0, LightInfluence=0.0, AutoLocalize=False, children=[
        Inst("TextLabel", "Text", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Text=text, TextScaled=True,
             Font=Token(FONT_BLACK), TextColor3=Color.rgb(*text_color), attributes={"TextKey": key} if key else {}),
    ]))
    return board


def _front_wall(shell, shop_id, xc, s, color):
    """Parede da frente (em studs da loja: d de 0 a 1 no desenho, altura H), dos dois lados da porta (meia largura DOOR),
    com o vão de cada vitrine aberto (window_opening): FrontL/FrontR do lado da porta, Front?Outer na quina, o peitoril
    (Sill?) embaixo do vão e a verga (Head?) em cima. Uma cor sorteada por lado, para a parede não ficar manchada."""
    opening, wall, door = window_opening(shop_id), scale(shop_id), DOOR
    (o0, o1), (h0, h1) = opening["u"], opening["y"]
    edge = size(shop_id)[0] / 2 - wall  # a parede do lado começa aqui
    z = s * (EDGE + wall / 2)
    for side, k in (("L", -1), ("R", 1)):
        c = common.vary(color, common.RNG)
        for name, u0, u1, y0, y1 in ((f"Front{side}", door, o0, 0, H), (f"Front{side}Outer", o1, edge, 0, H),
                                      (f"Sill{side}", o0, o1, 0, h0), (f"Head{side}", o0, o1, h1, H)):
            common.pbox(shell, name, xc + k * (u0 + u1) / 2, FLOOR_TOP + (y0 + y1) / 2, z, u1 - u0, y1 - y0, wall, c)


def _rooms(shop, shell, shop_id, xc, s, color):
    """Os três ambientes (peças fantasmas na pasta Rooms, na loja) e a divisória com o vão (Partition, na casca `shell`, na
    cor `color`, a do acabamento da loja: de dentro se vê onde acaba o salão), em studs da loja."""
    (w, d), wall = size(shop_id), scale(shop_id)
    inner, sales, mid, half = w / 2 - wall, SALES_END * wall, PARTITION_D[shop_id], PARTITION_T / 2
    rooms = Inst("Folder", "Rooms")
    shop.add(rooms)
    for name, d0, d1 in (("SalesFloor", wall, sales), ("DisplayArea", sales, mid - half), ("BackRoom", mid + half, d - wall)):
        common.ghost(rooms, name, xc, FLOOR_TOP + H / 2, s * (EDGE + (d0 + d1) / 2), 2 * inner, H, d1 - d0)
    for u0, u1 in ((-inner, PASSAGE[0]), (PASSAGE[1], inner)):
        common.pbox(shell, "Partition", xc + (u0 + u1) / 2, FLOOR_TOP + H / 2, s * (EDGE + mid), u1 - u0, H, PARTITION_T, color)


def build_shop(shop_id):
    pal = PALETTE[shop_id]
    s = SIDE[shop_id]
    xc = center_x(shop_id)
    zone = SHOPS[shop_id][0]
    face = 0 if s > 0 else 180  # a placa olha para a pista

    _O.update(xc=xc, zo=s * EDGE, k=scale(shop_id), w0=width0(shop_id))
    w0 = _O["w0"]
    width, depth = size(shop_id)
    shop = Inst("Model", shop_id, attributes={"ShopId": shop_id, "Zone": zone})
    # Task 17: a casca (paredes, piso, telhado, divisória, vitrines, faixas, toldos e enfeites de fora) é a âncora do modelo
    # Fachada<ShopId>, no frame do interior (Task 9) e já no tamanho da Task 16c (escala 1). Quem colide na versão em
    # blocos continua colidindo com o modelo (o Swaps só deixa a estrutura quase invisível); enfeite não colide
    shell = Inst("Model", "Shell")
    anchor(shell, f"Fachada{shop_id}", xc, FLOOR_TOP, s * EDGE, ry=0 if s > 0 else 180, alphas=interiors.GLASS_ALPHA,
           colors=interiors.mood(shop_id, "shell"))
    shop.add(shell)

    def Z(d):
        return s * (EDGE + d)

    def Bx(name, u, y0, d, su, sy, sd, color, mat="SmoothPlastic", **kw):
        """Peça da casca em coordenadas da loja: u (X), y0 (fundo), d (profundidade), tamanhos su, sy, sd."""
        return _vbox(shell, name, xc + u, y0 + sy / 2, Z(d), su, sy, sd, color, mat, **kw)

    def Nx(name, u, y0, d, su, sy, sd, color, mat="Neon", **kw):
        return _pbox(shell, name, xc + u, y0 + sy / 2, Z(d), su, sy, sd, color, mat, **kw)

    # ---- casca do prédio (as paredes se encostam sem se sobrepor)
    # (o piso não ganha altura: seu topo continua em FLOOR_TOP, acima do piso da zona)
    common.vbox(shell, "Floor", xc, FLOOR_TOP - 0.15, s * (EDGE + depth / 2), width, 0.3, depth - 0.1, (190, 190, 195), "Concrete")
    y0 = FLOOR_TOP
    Bx("BackWall", 0, y0, D0 - 0.5, w0, H0, 1, pal["wall"])
    Bx("WallL", -w0 / 2 + 0.5, y0, (D0 - 1) / 2, 1, H0, D0 - 1, pal["wall"])
    Bx("WallR", w0 / 2 - 0.5, y0, (D0 - 1) / 2, 1, H0, D0 - 1, pal["wall"])
    _front_wall(shell, shop_id, xc, s, pal["wall"])
    Bx("Lintel", 0, y0 + 6, 0.5, 2 * DOOR / _O["k"], H0 - 6, 1, pal["trim"])
    # vitrines (vidro um pouco à frente da parede) e faixa colorida na base
    for k, u in enumerate((-13, 13)):
        _pbox(shell, f"Window{k}", xc + u, y0 + 4.25, Z(-0.3), 11, 4, 0.2, (190, 225, 240), "Glass", transparency=0.5)
        Bx(f"Skirt{k}", u, y0, -0.15, 15, 1.2, 0.3, pal["trim"])
    Bx("Roof", 0, y0 + H0, D0 / 2, w0 + 2, 1, D0 + 2, pal["roof"])
    # placa com o nome, em cima do telhado, virada para a pista: a versão em blocos (a tábua com o texto e as 2 pernas, na escala
    # S2 por inteiro) do letreiro gigante da loja (letreiros.py: a âncora do modelo Letreiro<ShopId>, o balanço, as lâmpadas e a
    # noite). Sem Hitbox: fica no telhado.
    k2, kx = S2[shop_id], scale(shop_id)
    ky = H6 / H0 * k2
    zs = _Z(Z(1.5))
    placa = Inst("Model", f"Placa{shop_id}")
    _sign(placa, "Sign", xc, ROOF_TOP + 3.05 * ky, zs, 26 * kx, 5 * ky, 0.6 * kx, pal["sign"], pal["title"], pal["text"], face,
          key=f"SIGN_{shop_id}", **VISUAL)
    for k, u in enumerate((-9, 9)):
        common.vbox(placa, f"SignLeg{k}", xc + u * kx, ROOF_TOP + 0.3 * ky, zs, kx, 0.5 * ky, 0.6 * kx, (60, 60, 70), "Metal", **VISUAL)
    letreiros.anchor_sign(placa, shop_id, xc, ROOF_TOP, zs, face)
    shop.add(placa)

    # ---- caixa (Register) em cima do balcão (nas alturas do interior: interiors.counter)
    # (o Counter só colide: quem aparece é o modelo Balcao<ShopId> ou, sem ele, a cópia em blocos: _counter_model)
    _fvbox(shop, "Counter", xc, y0 + 1.5, Z(14), 14, 3, 3, pal["trim"], transparency=1)
    register = _fpbox(shop, "Register", xc, y0 + 3.05 + 1.1, Z(14), 4, 2.2, 2.5, (255, 200, 61))
    register.attributes["ShopId"] = shop_id
    _fpbox(shop, "RegisterScreen", xc, y0 + 5.3 + 0.6, Z(14), 2.4, 1.2, 0.3, (46, 230, 160), "Neon")
    # luz pendurada em cima do caixa: o caixa aparece de quem olha da porta
    pend = DD(shop, "Pendant", xc, y0 + 7.85, Z(14), 3, 0.3, 1.2, interiors.mood(shop_id, "pendant") or (255, 226, 160), "Neon", exact=True)
    _light(pend, (255, 220, 170), 30.0, 1.6)
    DD(shop, "PendantCord", xc, y0 + 8.7, Z(14), 0.15, 1.0, 0.15, (40, 40, 44))
    DD(shop, "PendantShade", xc, y0 + 8.15, Z(14), 3.4, 0.3, 1.6, pal["trim"], "Metal", exact=True)

    # ---- porta dos fundos e luz de alarme
    _pbox(shop, "BackDoor", xc + 12, y0 + 3.55, Z(D0 + 0.1), 5, 7, 0.4, (90, 70, 60), "Metal")
    beacon = _pbox(shop, "Alarm", xc + w0 / 2 - 3, y0 + H0 + 1.05 + 1, Z(D0 - 3), 2, 2, 2, (150, 30, 30), "SmoothPlastic", shape=common.BALL)
    common.alarm_base(shop, "Alarm")
    beacon.add(Inst("PointLight", "Light", Color=Color.rgb(255, 40, 40), Range=40.0 * _O["k"], Brightness=4.0, Enabled=False))

    # ---- postos de segurança (invisíveis; o servidor põe os guardas aqui)
    posts = Inst("Folder", "GuardPosts")
    shop.add(posts)
    kind = GUARD_KIND[shop_id]
    spots = dict(
        Pastelaria=[(7, 8)],
        Quiosque=[(-8, 5)],  # à frente da cadeira (que fica em d 9 a 11,3): o R15 não nasce dentro dela
        Posto=[(-10, 6), (10, 6)],
        Eletronicos=[(-14, 8), (14, 8), (0, 28)],
        Joalheria=[(-14, 7), (14, 7), (0, 26)],
    )[shop_id]
    for i, (u, d) in enumerate(spots, 1):
        p = _ghost(posts, f"Post{i}", xc + u, y0 + 1.5, Z(d), 2, 3, 2)
        p.attributes["Kind"] = kind

    # ---- os três ambientes e a divisória da sala dos fundos (Task 16c)
    _rooms(shop, shell, shop_id, xc, s, pal["trim"])

    # ---- enfeites e coisas de cada loja
    extras = dict(Pastelaria=_pastelaria, Quiosque=_quiosque, Posto=_posto, Eletronicos=_eletronicos, Joalheria=_joalheria)[shop_id]
    extras(shop, Bx, Nx, Z, xc, y0, pal)
    facade = dict(Pastelaria=_front_pastelaria, Quiosque=_front_quiosque, Posto=_front_posto, Eletronicos=_front_eletronicos, Joalheria=_front_joalheria)[shop_id]
    facade(shell, Z, xc, y0, pal, s)
    _front_door(shop, shop_id, xc, s, pal["trim"], face)
    _closed_sign(shop, shop_id, xc, s, face)
    _wall_details(shop, shop_id, xc, s, pal["trim"])
    return shop


# ---- Parte E, Task 1: detalhes nas paredes de fora (as duas laterais e o fundo), que eram paredes grandes e lisas
# Cada detalhe é uma âncora de troca na pasta WallDetails da loja (os modelos do art/blender/DetalhesParede.py, rente à parede:
# o fundo do modelo entra 0,1 nela e ele sai para fora; o pé em y = 0 no chão da âncora). Os detalhes ficam fora da Shell (o Swaps
# esconde as peças dentro de uma âncora) e dos interiores (que estão no limite de triângulos). A versão em blocos por baixo é só
# enfeite (sem colisão, toque nem consulta). Nada aqui sorteia: cada loja tem a sua tabela, para o mapa sair sempre igual.
#   parede L: a lateral do -X (a frente do detalhe olha para -X) e R: a do +X; t é o d (a distância a partir da frente) do meio
#   do detalhe; B: o fundo, t é o u (o X a partir do caixa); y é a altura do pé acima do piso; cor: a moldura da janela e o papel
#   do cartaz, que repintam por loja (Color_Frame e Color_Poster).
# O que sobra livre: a frente (d < 3: toldos, vasos, totem do Posto), a porta dos fundos (u de 19 a 29) e o telhado (de 18).
WALL_Y = dict(JanelaLateral=4.5, JanelaGrande=4.0, Calha=0.0, ArCondicionado=6.0, CaixaLuz=3.0, CaixaLuzAlta=4.6, Cartaz=4.5)
BIG_WINDOW = 1.25  # a janela grande é a JanelaLateral esticada por inteiro (uns 8,4 x 10): para as paredes altas
WALL_MODEL = dict(JanelaGrande="JanelaLateral", CaixaLuzAlta="CaixaLuz")  # CaixaLuzAlta: acima do fio de neon do circuito
WALL_SCALE = dict(JanelaGrande=BIG_WINDOW)
# a versão em blocos de cada detalhe, no frame do modelo (x, y, z do centro, tamanho; cor): "frame" e "poster" são as repintadas
WALL_BLOCKS = dict(
    JanelaLateral=[("Frame", (0, 4.3, -0.25), (6.1, 7.7, 0.8), "frame", "SmoothPlastic"),
                   ("Glass", (0, 4.3, -0.7), (4.6, 6.0, 0.2), (150, 205, 235), "SmoothPlastic"),
                   ("Sill", (0, 0.35, -0.65), (6.7, 0.7, 1.5), "frame", "SmoothPlastic")],
    Calha=[("Pipe", (0, 8.6, -0.35), (0.8, 17.0, 0.8), (150, 156, 168), "Metal")],
    ArCondicionado=[("Body", (0, 2.45, -1.2), (5.4, 3.3, 2.1), (236, 240, 242), "SmoothPlastic")],
    CaixaLuz=[("Box", (0, 1.8, -0.45), (2.6, 3.6, 1.1), (128, 140, 136), "SmoothPlastic"),
              ("Conduit", (0, 5.6, -0.3), (0.4, 4.0, 0.4), (88, 94, 104), "Metal")],
    Cartaz=[("Poster", (0, 2.9, 0.0), (4.4, 5.8, 0.22), "poster", "SmoothPlastic")],
)
J, G, C_, A, L_, P, LA = "JanelaLateral", "JanelaGrande", "Calha", "ArCondicionado", "CaixaLuz", "Cartaz", "CaixaLuzAlta"
# (kind, t, cor do cartaz opcional). Os vãos entre detalhes (e os painéis e pilastras que a Fachada já tem) não passam de 14
# studs (test_wall_details.py), e nada cobre o que a Fachada já põe na parede (o painel emoldurado, a pilastra, o celular de
# neon...). Agrupados: calha nas quinas, janela grande onde a parede é livre, ar-condicionado e caixa de luz entre as janelas,
# cartaz na altura dos olhos.
WALL_DETAILS = dict(
    Pastelaria=dict(
        L=[(C_, 4), (J, 10), (A, 35), (L_, 41), (G, 62), (C_, 69)],
        R=[(C_, 4), (J, 10), (L_, 33), (A, 40), (G, 62), (C_, 69)],
        B=[(C_, -41), (G, -30), (P, -17, (255, 200, 61)), (A, -5), (L_, 7), (J, 36), (C_, 41)]),
    Quiosque=dict(
        L=[(C_, 4), (G, 14), (P, 26, (255, 111, 181)), (A, 36), (J, 45), (C_, 51.5)],
        R=[(C_, 4), (G, 14), (L_, 25), (A, 34), (P, 42, (46, 214, 200)), (C_, 51.5)],
        B=[(C_, -41), (G, -30), (P, -18, (46, 214, 200)), (A, -7), (L_, 5), (J, 31), (P, 38.5, (255, 111, 181))]),
    Posto=dict(
        L=[(L_, 12), (G, 34), (A, 41.5), (G, 62), (C_, 69)],  # o totem de preços fica na frente do lado -X (d até uns 10)
        R=[(C_, 4), (J, 10), (P, 33, (90, 150, 80)), (L_, 40), (G, 62), (C_, 69)],
        B=[(C_, -41), (G, -30), (A, -17), (P, -5, (255, 160, 60)), (L_, 7), (J, 36), (C_, 41)]),
    Eletronicos=dict(
        L=[(C_, 5), (P, 9, (46, 230, 214)), (LA, 23), (L_, 34), (L_, 48)],  # o celular, o raio e o controle de neon já estão nas paredes
        R=[(C_, 5), (A, 9), (LA, 23), (P, 31.5, (255, 111, 181)), (L_, 48)],
        B=[(C_, -41), (J, -33), (L_, -23), (G, -11), (P, 2, (255, 111, 181)), (J, 37), (C_, 42)]),
    Joalheria=dict(
        L=[(C_, 4), (G, 13), (L_, 19.5), (A, 35), (L_, 43), (G, 58), (L_, 65.5), (C_, 69)],
        R=[(C_, 4), (G, 13), (L_, 19.5), (A, 35), (P, 42, (200, 60, 50)), (G, 58), (P, 65.5, (255, 111, 181)), (C_, 69)],
        B=[(C_, -41), (G, -30), (P, -17, (200, 60, 50)), (A, -5), (L_, 6.5), (J, 36), (C_, 41)]),
)


def _wall_details(shop, shop_id, xc, s, trim):
    """A pasta WallDetails da loja com as âncoras da tabela WALL_DETAILS (veja acima)."""
    width, depth = size(shop_id)
    folder = Inst("Folder", "WallDetails")
    shop.add(folder)
    for wall, items in WALL_DETAILS[shop_id].items():
        for k, (kind, t, *rest) in enumerate(items, 1):
            if wall == "L":
                x, z, ry = xc - width / 2, s * (EDGE + t), 90.0
            elif wall == "R":
                x, z, ry = xc + width / 2, s * (EDGE + t), -90.0
            else:
                x, z, ry = xc + t, s * (EDGE + depth), 180.0 if s > 0 else 0.0
            y = FLOOR_TOP + WALL_Y[kind]
            sc = WALL_SCALE.get(kind, 1.0)
            colors = {}
            if kind in (J, G):
                colors["Frame"] = trim
            elif kind == P:
                colors["Poster"] = rest[0]
            m = Inst("Model", f"{kind}_{wall}{k}")
            r = math.radians(ry)
            for name, (lx, ly, lz), (sx, sy, sz), color, material in WALL_BLOCKS[WALL_MODEL.get(kind, kind)]:
                lx, ly, lz, sx, sy, sz = (v * sc for v in (lx, ly, lz, sx, sy, sz))
                if color == "frame":
                    color = trim
                elif color == "poster":
                    color = colors["Poster"]
                wx, wz = x + lx * math.cos(r) + lz * math.sin(r), z - lx * math.sin(r) + lz * math.cos(r)
                common.pbox(m, name, wx, y + ly, wz, sx, sy, sz, color, material, ry=ry, **VISUAL)
            anchor(m, WALL_MODEL.get(kind, kind), x, y, z, ry=ry, scale=sc, colors=colors)
            folder.add(m)


def closed_gui():
    """O texto FECHADA da placa (apagado; o servidor liga), igual nas lojas grandes e nas lojinhas."""
    return Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=24.0, LightInfluence=0.0,
                AutoLocalize=False, Enabled=False, children=[
                    Inst("TextLabel", "Text", Position=UDim2(0.04, 0, 0.1, 0), Size=UDim2(0.92, 0, 0.8, 0), BackgroundTransparency=1.0,
                         Text="FECHADA", TextScaled=True, Font=Token(FONT_BLACK), TextColor3=Color.rgb(*CLOSED_SIGN["text"]),
                         attributes={"TextKey": "SHOP_FECHADA"}),
                ])


def _closed_sign(shop, shop_id, xc, s, face):
    """A placa FECHADA apagada no vão da porta (veja CLOSED_SIGN): a frente da peça (a face da SurfaceGui) olha para a rua."""
    c = CLOSED_SIGN
    glass = scale(shop_id) / 2 - LEAF_T / 2  # a frente do vidro das folhas fechadas, a partir da frente da parede
    top = FLOOR_TOP + DOOR_TOP - c["gap"]
    sign = common.pbox(shop, "FechadoSign", xc, top - c["h"] / 2, s * (EDGE + glass / 2), c["w"], c["h"], c["t"], c["color"],
                       ry=face, transparency=1, collide=False, CanTouch=False, CanQuery=False)
    sign.add(closed_gui())
    sign.add(Inst("PointLight", "Light", Color=Color.rgb(*CLOSED_LIGHT["color"]), Range=CLOSED_LIGHT["range"],
                  Brightness=CLOSED_LIGHT["brightness"], Enabled=False))
    return sign


def _front_door(shop, shop_id, xc, s, trim, face):
    """Task 19 (spec A.7): o Model FrontDoor no vão da frente, direto na loja (fora da Shell: o Swaps esconde as peças em
    blocos dentro da âncora da fachada). Nada aqui sorteia (a semente da loja fica como estava).
      Center    peça fantasma no meio do vão, na altura do peito, olhando para a pista (LookVector para fora), com o
                DoorPrompt (apertar E, sem segurar, a 8 studs; o ShopDoors troca o ActionKey entre PROMPT_DOOR_OPEN e
                PROMPT_DOOR_CLOSE)
      Leaf1/2   as folhas, cada uma a âncora PortaLojaFolha (Color_Moldura no acabamento da loja, o vidro transparente) com a
                Anchor e a Hinge (fantasma, o eixo em pé) na dobradiça, o Panel (a colisão da folha, a caixa inteira dela:
                colide e entra na linha de visão; vidro quase invisível na versão em blocos, com um PathfindingModifier
                PassThrough: o caminho dos seguranças passa pela porta, que eles empurram) e a moldura e os puxadores em
                blocos (enfeite). A Leaf1 tem a dobradiça em -X e vai para +X (giro 0); a Leaf2, o contrário (giro 180).
    O ShopDoors gira cada folha inteira (o Panel, as fantasmas, os blocos e o modelo 3D) no eixo Y da dobradiça."""
    t = scale(shop_id)
    z = s * (EDGE + t / 2)  # no meio da espessura da parede da frente
    door = Inst("Model", "FrontDoor")
    shop.add(door)
    center = common.ghost(door, "Center", xc, FLOOR_TOP + 4.5, z, 1, 1, 1, ry=face)
    center.add(Inst("ProximityPrompt", "DoorPrompt", ActionText="Abrir", MaxActivationDistance=8.0, HoldDuration=0.0,
                    RequiresLineOfSight=False, attributes={"ActionKey": "PROMPT_DOOR_OPEN"}))
    (x0, x1), (y0, y1), half = LEAF_X, LEAF_Y, LEAF_T / 2
    deco = dict(collide=False, CanTouch=False, CanQuery=False)
    for name, k in (("Leaf1", -1), ("Leaf2", 1)):
        hx, ry = xc + k * LEAF_HINGE, 0 if k < 0 else 180
        leaf = Inst("Model", name)
        door.add(leaf)
        anchor(leaf, DOOR_MODEL, hx, FLOOR_TOP, z, ry=ry, colors={"Moldura": trim}, alphas=interiors.GLASS_ALPHA)
        common.ghost(leaf, "Hinge", hx, FLOOR_TOP + (y0 + y1) / 2, z, 0.2, y1 - y0, 0.2, ry=ry)

        def piece(pname, a, b, c, d, w0, w1, color, material="SmoothPlastic", **kw):
            """Peça da folha de x a..b, y c..d (acima do piso) e z w0..w1, no frame da Anchor (x da dobradiça para o meio)."""
            cx = hx - k * (a + b) / 2  # +x da folha é -k no mundo
            return common.pbox(leaf, pname, cx, FLOOR_TOP + (c + d) / 2, z + (w0 + w1) / 2 * (1 if k < 0 else -1), b - a,
                               d - c, w1 - w0, color, material, ry=ry, **kw)

        panel = piece("Panel", x0, x1, y0, y1, -half, half, (190, 225, 240), "Glass", transparency=LEAF_GLASS_ALPHA,
                      CanTouch=False)
        panel.add(Inst("PathfindingModifier", "PassThrough", PassThrough=True))
        # a moldura e os puxadores em blocos (quando o modelo não chega), um pouco para dentro do Panel
        g = 0.03
        stile, rail = 0.7, (1.2, 0.8)
        for pname, a, b, c, d in (("Frame", x0 + g, x0 + stile, y0 + g, y1 - g), ("Frame", x1 - stile, x1 - g, y0 + g, y1 - g),
                                  ("Frame", x0 + stile, x1 - stile, y0 + g, y0 + rail[0]),
                                  ("Frame", x0 + stile, x1 - stile, y1 - rail[1], y1 - g)):
            piece(pname, a, b, c, d, -half + g, half - g, trim, **deco)
        for w in (half, -half - 0.3):  # no montante do meio, nas duas faces (como o puxador do modelo)
            piece("Handle", x1 - stile / 2 - 0.12, x1 - stile / 2 + 0.12, 3.8, 7.8, w, w + 0.3, (200, 204, 214), "Metal", **deco)


def frame_parts(shop_id):
    """Todas as peças de uma loja no frame da âncora Fachada<ShopId> (o do interior: x = s·u, y acima do FLOOR_TOP, z = d),
    cada uma um dict: path (o caminho dentro da loja, como "Shell/BackWall" ou "Cameras/Camera1"), name, cls, pos (o
    centro), rot (o giro, matriz 3 x 3 por linhas), size, collide e transparency. Para o Blender (art/blender/Fachadas.py)
    e os testes: monta a loja na semente dela e devolve o sorteio e os registros do gerador como estavam."""
    state, nb, na = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        common.reseed(300 + list(SHOPS).index(shop_id))
        shop = build_shop(shop_id)
    finally:
        common.RNG.setstate(state)
        del common.BOXES[nb:]
        del common.ANCHORS[na:]
    s, xc = SIDE[shop_id], center_x(shop_id)
    flip = (s, 1, s)  # o giro da âncora (0 ou 180 graus em Y)

    def walk(inst, path):
        for child in inst.children:
            yield f"{path}{child.name}", child
            yield from walk(child, f"{path}{child.name}/")

    out = []
    for path, p in walk(shop, ""):
        if "CFrame" not in p.props or p.name == "Anchor":
            continue
        cf, sz = p.props["CFrame"], p.props["Size"]
        x, y, z = cf.p
        out.append(dict(path=path, name=p.name, cls=p.cls, pos=(s * (x - xc), y - FLOOR_TOP, s * z - EDGE),
                        rot=tuple(flip[i // 3] * cf.r[i] + 0.0 for i in range(9)), size=(sz.x, sz.y, sz.z),
                        collide=p.props.get("CanCollide", True), transparency=float(p.props.get("Transparency", 0.0))))
    return out


def shell_parts(shop_id):
    """As peças da casca (o Model Shell) de uma loja no frame da âncora Fachada<ShopId> (veja frame_parts)."""
    return [p for p in frame_parts(shop_id) if p["path"].startswith("Shell/")]


# ---- fachadas (Task 20): cada loja com a sua cara; tudo do lado de fora é decoração (não colide). Task 17: elas ficam
# na casca (o Model Shell); o enfeite que era sólido (o totem do Posto, as colunas da Joalheria) ganha uma Hitbox do
# tamanho dele, e quem colide é só ela


def _solid(shell, part, round_=False):
    """Hitbox no lugar e do tamanho do enfeite `part` (que não colide); round_: cilindro em pé (Size = altura, diâmetro,
    diâmetro)."""
    x, y, z = part.props["CFrame"].p
    sz = part.props["Size"]
    if round_:
        return hitbox(shell, x, y, z, sz.y, sz.x, sz.y, round_=True)
    return hitbox(shell, x, y, z, sz.x, sz.y, sz.z)


def _awning(shell, Z, xc, u, y, w, depth, colors, s):
    """Toldo listrado inclinado na frente da loja (a parte baixa olha para a pista)."""
    decor.awning(shell, _X(xc + u), _Y(y), _Z(Z(-depth / 2)), w * _O["k"], depth * _O["k"], colors, ry=0 if s > 0 else 180,
                 n=max(3, round(w / 3.0)), rise=1.4 * SY)


def _pot(shell, x, z, y0, leaf=(60, 140, 70), pot=(200, 110, 80)):
    DD(shell, "Pot", x, y0 + 0.5, z, 1.4, 1.0, 1.4, pot)
    B(shell, "PotPlant", x, y0 + 1.6, z, 1.8, leaf, "LeafyGrass")


def _front_pastelaria(shell, Z, xc, y0, pal, s):
    red, white = pal["trim"], (255, 250, 240)
    _awning(shell, Z, xc, 0, y0 + 6.6, _O["w0"] - 4, 3.4, [red, white], s)
    # pastel gigante atrás da placa: a metade de cima (meia-lua) aparece por cima dela, com a borda mais escura
    top = y0 + H0 + 1
    sign_top = top + 5.55
    DD(shell, "PastelStand", xc, top + 0.8, Z(4.2), 10, 1.6, 3, pal["trim"], shadow=True)
    C(shell, "GiantPastel", xc, sign_top, Z(4.2), 2.4, 10, (238, 182, 92), axis="z", shadow=True)
    C(shell, "GiantPastelEdge", xc, sign_top, Z(4.2), 2.0, 10.8, (205, 140, 65), axis="z", shadow=True)
    for k in (-1, 1):
        _pot(shell, xc + k * 5.6, Z(-1.2), 0.3)
    DD(shell, "MenuBoard", xc - 8.5, y0 + 1.7, Z(-1.2), 2.6, 3.0, 0.25, (45, 50, 45), "Wood", ry=0)
    for k in range(3):
        DD(shell, "MenuLine", xc - 8.5, y0 + 2.3 + k * 0.6, Z(-1.2) - s * 0.16, 1.8, 0.18, 0.05, [(255, 255, 255), (255, 200, 61), (255, 150, 150)][k], exact=True)


def _front_quiosque(shell, Z, xc, y0, pal, s):
    straw = (215, 180, 110)
    w0 = _O["w0"]
    DD(shell, "Thatch", xc, y0 + H0 + 1.4, Z(D0 / 2), w0 + 8, 0.8, D0 + 8, straw, "Fabric", shadow=True)
    DD(shell, "ThatchTop", xc, y0 + H0 + 2.2, Z(D0 / 2 + 3), w0 - 10, 0.8, D0 - 14, (225, 190, 120), "Fabric", shadow=True)
    _awning(shell, Z, xc, 0, y0 + 6.6, w0 - 4, 3.0, [pal["trim"], (255, 255, 255)], s)
    for k, c in enumerate(((46, 214, 200), (255, 111, 181), (255, 200, 61))):
        DD(shell, "Surfboard", xc - 17 - k * 1.8, y0 + 3.0, Z(-0.7), 1.3, 6.0, 0.35, c, exact=True)
    # coco gigante com canudo e guarda-chuvinha no telhado de palha
    top = y0 + H0 + 2.6
    B(shell, "GiantCoconut", xc + 15, top + 2.6, Z(12), 6, (120, 80, 45), "Wood", shadow=True)
    DD(shell, "GiantStraw", xc + 15.8, top + 6.6, Z(12), 0.5, 3.6, 0.5, (255, 90, 80), exact=True)
    C(shell, "GiantUmbrella", xc + 14.0, top + 6.6, Z(12), 0.3, 4.0, (255, 111, 181), exact=True)
    DD(shell, "GiantUmbrellaStick", xc + 14.0, top + 5.6, Z(12), 0.2, 2.0, 0.2, (250, 250, 250), exact=True)


def _front_posto(shell, Z, xc, y0, pal, s):
    green = pal["sign"]
    _awning(shell, Z, xc, 0, y0 + 6.6, 12, 3.2, [green, (255, 245, 220)], s)
    for k, u in enumerate((-13, 13)):
        _awning(shell, Z, xc, u, y0 + 6.6, 11, 2.4, [(255, 160, 60), (255, 245, 220)], s)
    # totem de preços ao lado do prédio, do lado do começo da zona (do outro, a loja encosta no arco da zona seguinte),
    # junto da cobertura das bombas (marca inventada: só "$" e faixas)
    u, d = -(_O["w0"] / 2 + 5), 3
    _solid(shell, DD(shell, "TotemBase", xc + u, y0 + 0.5, Z(d), 3.4, 1.0, 3.4, (90, 90, 100), "Concrete"))
    _solid(shell, DD(shell, "TotemPole", xc + u, y0 + 1 + 7, Z(d), 1.4, 14, 1.4, (200, 200, 205), "Metal"))
    DD(shell, "TotemBox", xc + u, y0 + 15 + 4.5, Z(d), 8, 9, 1.6, green, shadow=True)
    _dsign(shell, "TotemSign", xc + u, y0 + 15 + 6.4, Z(d) - s * 0.85, 6.6, 3.6, 0.1, (255, 245, 220), "$", green, ry=0 if s > 0 else 180, back=False)
    for k in range(3):
        DD(shell, "TotemPrice", xc + u, y0 + 16.4 + k * 1.1, Z(d) - s * 0.85, 6.0, 0.6, 0.1, [(255, 200, 61), (255, 120, 60), (255, 255, 255)][k], "Neon", exact=True)
    for k in range(3):
        C(shell, "TireStack", xc - _O["w0"] / 2 + 2.5, y0 + 0.35 + k * 0.72, Z(-1.6), 0.7, 2.6, (40, 40, 44), "Slate")


def _front_eletronicos(shell, Z, xc, y0, pal, s):
    cyan, purple, pink = (46, 230, 214), (163, 91, 255), (255, 111, 181)
    w0 = _O["w0"]
    DD(shell, "FrameNeonTop", xc, y0 + H0 - 0.4, Z(-0.15), w0 - 1, 0.3, 0.3, purple, "Neon", exact=True)
    for k in (-1, 1):
        DD(shell, "FrameNeonSide", xc + k * (w0 / 2 - 0.65), y0 + H0 / 2, Z(-0.15), 0.3, H0 - 1.4, 0.3, cyan if k < 0 else pink, "Neon", exact=True)
    DD(shell, "Canopy", xc, y0 + 6.65, Z(-1.7), 12, 0.4, 3.4, (40, 40, 56), "Metal", shadow=True)
    DD(shell, "CanopyNeon", xc, y0 + 6.3, Z(-3.3), 12, 0.2, 0.2, cyan, "Neon", exact=True)
    # notebook gigante no telhado, atrás da placa
    top = y0 + H0 + 1 + 3.0  # num pedestal, para a tela aparecer por cima da placa
    DD(shell, "LaptopStand", xc, top - 1.5, Z(12), 8, 3.0, 5, (40, 40, 56), "Metal", shadow=True)
    DD(shell, "LaptopBase", xc, top + 0.4, Z(12), 14, 0.8, 9, (60, 62, 76), "Metal", shadow=True)
    DD(shell, "LaptopScreen", xc, top + 0.8 + 4.5, Z(16.2), 14, 9, 0.6, (60, 62, 76), "Metal", shadow=True)
    DD(shell, "LaptopDisplay", xc, top + 0.8 + 4.5, Z(15.85), 12.6, 7.6, 0.1, cyan, "Neon", exact=True)
    DD(shell, "LaptopKeys", xc, top + 0.85, Z(10.8), 11, 0.1, 4.6, (30, 30, 40), exact=True)


def _front_joalheria(shell, Z, xc, y0, pal, s):
    gold, green = pal["trim"], pal["sign"]
    for k in (-1, 1):
        _solid(shell, C(shell, "DoorColumn", xc + k * 5.4, y0 + 4.1, Z(-1.3), 8.2, 1.5, gold, "Metal", exact=True), round_=True)
        DD(shell, "ColumnCap", xc + k * 5.4, y0 + 8.45, Z(-1.3), 2.2, 0.5, 2.2, gold, "Metal", exact=True)
    DD(shell, "Entablature", xc, y0 + 9.1, Z(-1.3), 14, 0.8, 2.8, (250, 250, 250), "Marble")
    for k in (-1, 1):
        Wg(shell, "Pediment", xc + k * 3.5, y0 + 9.5 + 1.2, Z(-1.3), 2.6, 2.4, 7, (250, 250, 250), ry=90 if k < 0 else -90)
    for u in (-13, 13):
        _awning(shell, Z, xc, u, y0 + 6.6, 12, 2.8, [green, gold], s)
    DD(shell, "Carpet", xc, 0.32, Z(-2.55), 6, 0.04, 5.0, (190, 40, 50), "Fabric")
    for k in (-1, 1):
        _pot(shell, xc + k * 8, Z(-1.2), 0.3, leaf=(40, 110, 55), pot=gold)
    # diamante gigante (blocos de vidro girados 45 graus, miolo de neon) numa coluna dourada atrás da placa
    top = y0 + H0 + 1
    u, d = 0, 6
    DD(shell, "GemStand", xc + u, top + 2.6, Z(d), 2.2, 5.2, 2.2, gold, "Metal", exact=True, shadow=True)
    base = top + 5.2
    for k, (w, h, y) in enumerate(((2.4, 1.4, 0.7), (4.6, 1.6, 2.2), (7.4, 1.0, 3.5), (5.8, 1.2, 4.6), (3.6, 0.6, 5.5))):
        DD(shell, "Gem", xc + u, base + y, Z(d), w, h, w, (150, 240, 255), "Glass", ry=45, exact=True, shadow=True, transparency=0.15)
    DD(shell, "GemCore", xc + u, base + 3.5, Z(d), 3.4, 0.6, 3.4, (46, 230, 214), "Neon", ry=45, exact=True)


# ---- interior (fase 3, Tasks 9 e 18): o leiaute é o interiors.LAYOUT, em studs da loja de verdade (a da Task 16c). Cada
# loja ganha a âncora Dentro<ShopId> (o modelo, giro 0 do lado +1 e 180 do lado -1, sem escala), com a versão em blocos
# de cada item (sem colisão, na cor exata: o interior não sorteia nada) e uma Hitbox do tamanho da caixa de cada item que
# colide; e, no mesmo ponto e giro, as âncoras do balcão, do piso, das paredes e do teto e da peça viva (interiors.ROOM_BLOCKS:
# Balcao, Piso, Salao e Vivo<ShopId>). Ficam fora delas e como estavam: o caixa, o Counter (a colisão do balcão), a luz pendurada, os
# postos, a porta dos fundos, o alarme, as câmeras e os lasers; e, na pasta LootSpots, os lugares dos itens das vitrines
# (interiors.LOOT), com o item de cada lugar na pasta LootItems (Task 18b).

# versão em blocos de cada item (quando o modelo não chega): cor e material
INTERIOR_LOOK = dict(
    Fritadeira=((172, 174, 184), "Metal"), Bancada=((226, 228, 236), "Metal"), Cardapio=((44, 62, 52), "SmoothPlastic"),
    GeladeiraRefri=((214, 44, 50), "SmoothPlastic"), SacosFarinha=((240, 232, 212), "Fabric"),
    Mesa=((255, 240, 200), "SmoothPlastic"), Banquinho=((214, 58, 52), "SmoothPlastic"), Luminaria=((255, 222, 160), "Neon"),
    Chapa=((150, 152, 162), "Metal"), CartazPreco=((40, 44, 40), "SmoothPlastic"),
    CadeiraSalvaVidas=((250, 250, 250), "Wood"), Cocos=((96, 168, 72), "SmoothPlastic"), Prancha=((46, 214, 200), "SmoothPlastic"),
    Boia=((255, 90, 80), "SmoothPlastic"), Isopor=((240, 248, 255), "SmoothPlastic"), PrateleiraChinelos=((205, 165, 105), "Wood"),
    Espreguicadeira=((255, 200, 61), "Fabric"), GuardaSol=((255, 111, 181), "Fabric"), PrateleiraOculos=((60, 60, 72), "Metal"),
    RedePesca=((220, 200, 150), "Fabric"),
    Geladeira=((205, 212, 222), "Metal"), PrateleiraSalgadinho=((214, 84, 62), "SmoothPlastic"),
    FreezerSorvete=((240, 245, 255), "SmoothPlastic"), PilhaPneus=((42, 42, 46), "Slate"), Barril=((206, 70, 52), "CorrodedMetal"),
    CarrinhoCompras=((200, 204, 214), "Metal"), MaquinaCafe=((60, 50, 46), "Metal"), PrateleiraOleo=((70, 150, 80), "Metal"),
    PrateleiraTV=((52, 52, 66), "Metal"), ExpositorCelulares=((238, 238, 248), "SmoothPlastic"),
    ExpositorVideogame=((40, 40, 56), "SmoothPlastic"), CadeiraGamer=((163, 91, 255), "SmoothPlastic"),
    CaixaSom=((30, 30, 40), "SmoothPlastic"), NeonParede=((46, 230, 214), "Neon"), Telao=((46, 230, 214), "Neon"),
    MesaNotebooks=((40, 40, 56), "SmoothPlastic"), PrateleiraFones=((30, 30, 40), "SmoothPlastic"),
    RackServidor=((30, 32, 44), "Metal"),
    Coluna=((255, 200, 61), "Metal"), TapeteVermelho=((190, 40, 50), "Fabric"), VitrineJoias=((250, 250, 250), "Marble"),
    CofreGrande=((122, 128, 142), "DiamondPlate"), Lustre=((255, 200, 61), "Neon"), Pufe=((40, 112, 62), "Fabric"),
    Espelho=((200, 230, 245), "Glass"), Poltrona=((150, 30, 60), "Fabric"), AlmofadaJoias=((246, 246, 242), "Marble"),
    Cortina=((150, 30, 60), "Fabric"),
    Planta=((60, 150, 70), "Grass"), Quadro=((240, 220, 160), "Wood"), Relogio=((250, 250, 250), "SmoothPlastic"),
    Cartaz=((255, 200, 61), "SmoothPlastic"), NeonPlaca=((255, 111, 181), "Neon"), Caixas=((200, 160, 110), "SmoothPlastic"),
    Estante=((150, 104, 66), "Wood"), Botijao=((210, 60, 50), "Metal"), Holofote=((255, 236, 170), "Glass"),
)
# as vitrines da frente: uma base até o peitoril (WINDOW_OPENING, y) e, em cima, um bloco aceso na cor do que se vê de fora
VITRINE_GLOW = dict(
    VitrinePasteis=(255, 190, 90), VitrineSalgados=(255, 150, 60), VitrineCocos=(110, 220, 90), VitrinePranchas=(46, 214, 200),
    VitrineBebidas=(255, 70, 80), VitrineSalgadinhos=(255, 200, 61), VitrineTVs=(46, 230, 214), VitrineGames=(163, 91, 255),
    VitrineColares=(255, 200, 61), VitrineAneis=(120, 220, 255),
)
LOOT_SPOT = (2.0, 0.2, 2.0)  # a peça fantasma LootSpot: chata, no meio do tampo do pedestal (o ponto onde o item fica)


def _interior_blocks(model, it, cx, cz, pal):
    """A versão em blocos de um item (sem colisão, fora das consultas, na cor exata), dentro da caixa dele."""
    name = it["name"]
    su, sy, sd = it["size"]
    y0 = FLOOR_TOP + it["y"]
    if name in VITRINE_GLOW:
        base = WINDOW_OPENING["y"][0]
        decor.D(model, name, cx, y0 + base / 2, cz, su, base, sd, pal["trim"], exact=True)
        decor.D(model, name + "Glow", cx, y0 + base + (sy - base) / 2, cz, su - 2, sy - base, sd - 1, VITRINE_GLOW[name], "Neon",
                exact=True)
        return
    if name.startswith("Pedestal"):  # o pedestal na cor da loja e, no tampo, o anel aceso na cor da raridade
        rarity = name[len("Pedestal"):]
        top = interiors.pedestal_of(rarity)["top"]
        decor.D(model, name, cx, y0 + (top - 0.3) / 2, cz, su, top - 0.3, sd, pal["trim"], exact=True)
        decor.D(model, name + "Ring", cx, y0 + top - 0.15, cz, su - 0.4, 0.3, sd - 0.4, interiors.RARITY_COLOR[rarity], "Neon",
                exact=True)
        return
    color, mat = INTERIOR_LOOK[name]
    decor.D(model, name, cx, y0 + sy / 2, cz, su, sy, sd, color, mat, exact=True)


def _room_anchor(shop, kind, shop_id, xc, cull=True, **kw):
    """Um Model <kind><ShopId> com a âncora do interior: a origem no chão, no meio da frente da loja, olhando para o fundo."""
    s, name = SIDE[shop_id], f"{kind}{shop_id}"
    model = Inst("Model", name)
    anchor(model, name, xc, FLOOR_TOP, s * EDGE, ry=0 if s > 0 else 180, alphas=interiors.GLASS_ALPHA, **kw)
    if cull:
        model.attributes["CullAt"] = interiors.CULL_AT  # da rua, de longe, ninguém vê lá dentro (ModelCull)
    shop.add(model)
    return model


def _interior(shop, shop_id, xc, pal):
    s = SIDE[shop_id]
    model = _room_anchor(shop, "Dentro", shop_id, xc, colors=interiors.mood(shop_id, "inside"))
    for it in interiors.LAYOUT[shop_id]:
        su, sy, sd = it["size"]
        cx, cy, cz = xc + it["u"], FLOOR_TOP + it["y"] + sy / 2, s * (EDGE + it["d"])
        _interior_blocks(model, it, cx, cz, pal)
        if it["solid"]:
            hitbox(model, cx, cy, cz, su, sy, sd)
    _room(shop, shop_id, xc)
    _loot_spots(shop, shop_id)
    _loot_items(shop, shop_id)
    _vault_lock(shop, shop_id)
    if shop_id in interiors.STAFF_DOOR["shops"]:
        _staff_door(shop, shop_id, xc)


def _staff_door(shop, shop_id, xc):
    """A porta da sala das câmeras (interiors.STAFF_DOOR): encostada na face de dentro da parede do fundo, em frente à BackDoor e olhando para a loja. Só enfeite,
    sem colisão: quem anda é o segurança, e a tela o desenha atravessando o escuro do vão."""
    s, k, spec = SIDE[shop_id], scale(shop_id), interiors.STAFF_DOOR
    x, z = xc + 12 * k, s * (EDGE + (D0 - 1) * k)
    model = Inst("Model", "PortaReforco")
    anchor(model, "PortaReforco", x, FLOOR_TOP, z, ry=0 if s > 0 else 180, parts={"Folha": (spec["hinge"], (0, 1, 0))})
    model.attributes["CullAt"] = interiors.CULL_AT
    for name, bx, by, bz, sx, sy, sz, color, mat in spec["blocks"]:
        decor.D(model, name, x + s * bx, FLOOR_TOP + by, z + s * bz, sx, sy, sz, color, mat, exact=True, shadow=False)
    lamp = spec["lamp"]
    ghost = common.ghost(model, "Abajur", x + s * lamp["at"][0], FLOOR_TOP + lamp["at"][1], z + s * lamp["at"][2], 0.2, 0.2, 0.2, CastShadow=False)
    decor.light(ghost, lamp["color"], lamp["range"], lamp["brightness"])
    shop.add(model)


def _room(shop, shop_id, xc):
    """O balcão, o piso, as paredes e o teto da loja e, se ela tem, a peça viva (interiors.ROOM_BLOCKS): a versão em blocos, sem colisão e na cor
    exata, e as Hitbox do que é grosso em volta do balcão. Não sorteia nada."""
    s = SIDE[shop_id]
    for kind, blocks in interiors.ROOM_BLOCKS[shop_id].items():
        live = interiors.LIVE[shop_id] if kind == "Vivo" else None
        model = _room_anchor(shop, kind, shop_id, xc, cull=not live, parts=live and live["parts"])
        if live:
            model.attributes.update(live["moves"])
        if kind == "Balcao":
            _counter_model(shop, model, shop_id, xc)
        for b in blocks:
            su, sy, sd = b["size"]
            decor.D(model, b["name"], xc + b["u"], FLOOR_TOP + b["y"] + sy / 2, s * (EDGE + b["d"]), su, sy, sd, b["color"], b["mat"], exact=True,
                    shadow=False)


def _counter_model(shop, model, shop_id, xc):
    """O que é só do balcão: a cópia visível do Counter (que virou só colisão), as Hitbox dos lados e de trás e, no Posto, a frase do para-choque."""
    s = SIDE[shop_id]
    counter = next(k for k in shop.children if k.name == "Counter")
    at, size = counter.props["CFrame"].p, counter.props["Size"]
    copy = decor.D(model, "Balcao", *at, size.x, size.y, size.z, (255, 255, 255), exact=True)
    copy.props["Color"] = counter.props["Color"]
    for u0, u1, y0, y1, d0, d1 in interiors.COUNTER_BOXES[shop_id]:
        hitbox(model, xc + (u0 + u1) / 2, FLOOR_TOP + (y0 + y1) / 2, s * (EDGE + (d0 + d1) / 2), u1 - u0, y1 - y0, d1 - d0)
    if shop_id == "Posto":
        b = interiors.BUMPER
        su, sy, sd = b["size"]
        decor.sign(model, "Parachoque", xc + b["u"], FLOOR_TOP + b["y"] + sy / 2, s * (EDGE + b["d"]), su, sy, sd, b["color"], b["text"], b["ink"],
                   ry=0 if s > 0 else 180, key=b["key"], shadow=False)
    lamp = interiors.COUNTER_LIGHT[shop_id]
    if lamp:  # uma peça fantasma com a luz, como a ItemLight das vitrines
        u, y, d = lamp["at"]
        ghost = common.ghost(model, "BalcaoLuz", xc + u, FLOOR_TOP + y, s * (EDGE + d), 0.2, 0.2, 0.2, CastShadow=False)
        decor.light(ghost, lamp["color"], lamp["range"], lamp["brightness"])
    if interiors.mood(shop_id, "beams"):
        _beams(model, shop_id, xc)


def _beams(model, shop_id, xc):
    """A luz que o balcão joga no chão (interiors.MOOD: beams): uma peça invisível deitada com uma imagem por farol (a poça de luz dos postes,
    ruas.POOL, mas acesa o dia todo)."""
    b, s = interiors.mood(shop_id, "beams"), SIDE[shop_id]
    url = ASSET_IDS.get(ruas.POOL["image"])
    if not url:
        return
    w, deep = b["size"]
    d0, d1 = min(d for _, d in b["at"]) - deep / 2, max(d for _, d in b["at"]) + deep / 2
    wide = 2 * max(abs(u) for u, _ in b["at"]) + w
    p = common.box("FarolChao", xc, FLOOR_TOP + b["y"], s * (EDGE + (d0 + d1) / 2), wide, 0.02, d1 - d0, (255, 255, 255), ry=0 if s > 0 else 180,
                   transparency=1, collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
    # na face de cima, o Roblox põe o X da tela no Z da peça e o Y da tela no -X dela (como em ruas.py)
    images = [Inst("ImageLabel", "Luz", Position=UDim2((d - deep / 2 - d0) / (d1 - d0), 0, 0.5 - (s * u + w / 2) / wide, 0), Size=UDim2(deep / (d1 - d0), 0, w / wide, 0),
                   BackgroundTransparency=1.0, Image=Content(url), ImageColor3=Color.rgb(*b["color"]), ImageTransparency=1 - b["alpha"]) for u, d in b["at"]]
    p.add(Inst("SurfaceGui", "Gui", Face=Token(1), SizingMode=Token(1), PixelsPerStud=ruas.POOL["pps"], LightInfluence=0.0, AutoLocalize=False,
               MaxDistance=float(interiors.CULL_AT), attributes={"Shine": True}, children=images))  # Shine: a prévia desenha a luz de dia também
    model.add(p)


def loot_spots():
    """Os lugares dos itens das vitrines de todas as lojas (interiors.LOOT), na ordem das lojas e dos lugares, cada um
    {ShopId, Slot, Rarity, Item, Position}: Position é o ponto no mundo onde o item fica (o meio do tampo do pedestal). É
    o que vira o módulo Shared/LootSpots.luau e as peças LootSpot."""
    out = []
    for sid in SHOPS:
        s, xc = SIDE[sid], center_x(sid)
        for spot in interiors.LOOT[sid]:
            pos = (xc + spot["u"], FLOOR_TOP + interiors.spot_top(spot), s * (EDGE + spot["d"]))
            out.append(dict(ShopId=sid, Slot=spot["slot"], Rarity=spot["rarity"], Item=spot["item"], Position=pos))
    return out


def _loot_spots(shop, shop_id):
    """A pasta LootSpots: uma peça fantasma LootSpot em cada lugar de item, com os atributos ShopId, Slot, Rarity e Item."""
    folder = Inst("Folder", "LootSpots")
    shop.add(folder)
    for row in loot_spots():
        if row["ShopId"] != shop_id:
            continue
        p = common.ghost(folder, "LootSpot", *row["Position"], *LOOT_SPOT)
        p.attributes.update(ShopId=shop_id, Slot=row["Slot"], Rarity=row["Rarity"], Item=row["Item"])


def _loot_items(shop, shop_id):
    """A pasta LootItems (Task 18b): o item em cima de cada pedestal, um Model LootItem por lugar com os atributos do lugar
    (ShopId, Slot, Rarity, Item; a parte D esconde o item roubado e põe de volta): a âncora do modelo "Item" + Item no
    ponto do LootSpot, com o giro do interior (a frente do item olha a porta da loja), o Spin (todas as peças do modelo
    giram devagar em volta do eixo Y que passa pela Pivot) e, sem o modelo, um bloco da cor do item na caixa dele
    (interiors.ITEMS), flutuando dentro do vidro; e a luz da vitrine (a peça fantasma ItemLight com a PointLight, no alto
    da caixa de vidro, do lado da porta: acende a frente do item embaixo da tampa do pedestal). Sem Hitbox: quem colide é o
    pedestal. Não sorteia nada."""
    folder = Inst("Folder", "LootItems")
    shop.add(folder)
    ry = 0 if SIDE[shop_id] > 0 else 180
    for row in loot_spots():
        if row["ShopId"] != shop_id:
            continue
        spec = interiors.ITEMS[row["Item"]]
        x, y, z = row["Position"]
        w, h, d = spec["size"]
        m = Inst("Model", "LootItem")
        m.attributes.update(ShopId=shop_id, Slot=row["Slot"], Rarity=row["Rarity"], Item=row["Item"])
        decor.D(m, "Item", x, y + interiors.ITEM_FLOAT + h / 2, z, w, h, d, spec["color"], spec["material"], ry=ry,
                exact=True, shadow=False)
        ly, lz = interiors.item_light_at(row["Rarity"])
        lamp = common.ghost(m, "ItemLight", x, y + ly, z + lz * SIDE[shop_id], 0.2, 0.2, 0.2, CastShadow=False)
        decor.light(lamp, interiors.ITEM_LIGHT["color"], interiors.ITEM_LIGHT["range"], interiors.ITEM_LIGHT["brightness"])
        anchor(m, "Item" + row["Item"], x, y, z, ry=ry, parts=interiors.ITEM_SPIN)
        m.attributes["Spin"] = interiors.item_spin_attribute()
        folder.add(m)


def _vault_lock(shop, shop_id):
    """A tranca de gambiarra da vitrine do Lendário (Game/Hacker manda, StarterPlayerScripts/VaultLock acende, solta e vira para quem mexe):
    um Model VaultLock na loja, fora da LootItems (a cena do roubo mede e esconde o que está lá), âncora do modelo TravaLendario no meio do
    tampo, com a frente para a porta. As travas que a loja não usa ficam transparentes no modelo e não entram na versão em blocos: um
    pregador e uma lâmpada por canto, a tomada e a luzinha dela. Nada colide."""
    row = next(r for r in loot_spots() if r["ShopId"] == shop_id and r["Rarity"] == "Lendario")
    x, y, z = row["Position"]
    f, count = SIDE[shop_id], interiors.VAULT_LOCKS[shop_id]
    ry = 0 if f > 0 else 180
    m = Inst("Model", "VaultLock")
    m.attributes["ShopId"] = shop_id
    ghosts = dict(collide=False, CanTouch=False, CanQuery=False, CastShadow=False)
    for i, (sx, sz) in enumerate(interiors.VAULT_CORNERS[:count], 1):
        decor.D(m, f"Pin{i}", x + f * sx * 2.75, y + 0.55, z + f * sz * 2.75, 0.46, 0.5, 1.6, (236, 178, 104), "Wood",
                ry=ry + math.degrees(math.atan2(sx, sz)), exact=True, shadow=False)
        m.add(common.part(f"Luz{i}", (0.46, 0.46, 0.46), CF(x + f * sx * 2.45, y + 1.78, z + f * sz * 2.45), (255, 62, 56), "Neon",
                          shape=common.BALL, **ghosts))
    decor.D(m, "Tomada", x, y - 0.26, z - f * 2.62, 1.9, 1, 0.2, (246, 238, 214), exact=True, shadow=False)
    decor.D(m, "Painel", x + f * 0.5, y - 0.26, z - f * 2.74, 0.32, 0.32, 0.14, (255, 62, 56), "Neon", exact=True, shadow=False)
    unused = {f"{label}{i}": 1 for i in range(count + 1, len(interiors.VAULT_CORNERS) + 1) for label in ("Pin", "Luz")}
    anchor(m, "TravaLendario", x, y, z, ry=ry, alphas=unused)
    shop.add(m)


def _pastelaria(shop, Bx, Nx, Z, xc, y0, pal):
    _interior(shop, "Pastelaria", xc, pal)


def _quiosque(shop, Bx, Nx, Z, xc, y0, pal):
    _interior(shop, "Quiosque", xc, pal)


def _posto(shop, Bx, Nx, Z, xc, y0, pal):
    _interior(shop, "Posto", xc, pal)


def _eletronicos(shop, Bx, Nx, Z, xc, y0, pal):
    # o interior, as faixas de neon nas paredes e as 3 câmeras no teto
    _interior(shop, "Eletronicos", xc, pal)
    Nx("NeonBand", 0, y0 + 7.3, 35.3, 38, 0.6, 0.2, (163, 91, 255))
    Nx("NeonBandL", -21.4, y0 + 7.3, 17, 0.2, 0.6, 30, (46, 230, 214))
    Nx("NeonBandR", 21.4, y0 + 7.3, 17, 0.2, 0.6, 30, (255, 111, 181))
    cams = Inst("Folder", "Cameras")
    shop.add(cams)
    for k, (u, d) in enumerate(((-12, 10), (12, 20), (-12, 30)), 1):
        cam = _vbox(cams, f"Camera{k}", xc + u, y0 + H0 - 0.05 - 0.7, Z(d), 1.4, 1.4, 2.4, (40, 40, 48), "Metal")
        _pbox(shop, f"Lens{k}", xc + u, y0 + H0 - 1.55, Z(d), 0.6, 0.2, 0.6, (255, 60, 60))
        cam.attributes["Camera"] = k


def _joalheria(shop, Bx, Nx, Z, xc, y0, pal):
    # o interior (vitrines de joias, colunas douradas, tapete, cofre) e os 4 lasers no chão
    _interior(shop, "Joalheria", xc, pal)
    lasers = Inst("Folder", "Lasers")
    shop.add(lasers)
    for k, d in enumerate((14, 19, 24, 29), 1):
        ls = _pbox(lasers, f"Laser{k}", xc, y0 + 0.2, Z(d), 30, 0.15, 0.4, (255, 40, 60), "Neon", collide=False)
        ls.attributes["Laser"] = k


ASSET_IDS = {}  # as imagens enviadas (Shared/AssetIds) do build_shops em andamento: a poça de luz dos faróis do Posto


def build_shops(asset_ids=None):
    ASSET_IDS.clear()
    ASSET_IDS.update(asset_ids or {})
    folder = Inst("Folder", "Shops")
    for k, sid in enumerate(SHOPS):
        common.reseed(300 + k)  # cada loja sorteia da sua semente (a regra está em common.PART_SEEDS)
        folder.add(build_shop(sid))
    return folder
