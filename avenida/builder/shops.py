"""
Os 5 estabelecimentos do teste (GDD 7.1 a 7.3): prédio, caixa (Register), postos de segurança,
porta dos fundos, luz de alarme e, nos Eletrônicos, câmeras; na Joalheria, lasers.

Cada loja fica ao lado da pista, centrada em x = 45 + Start (o Register fica nesse x).
Coordenadas locais da loja: u = deslocamento em X, d = distância a partir da calçada (para longe da pista).
"""
from common import MAP, SHOPS, cyl, ghost, pbox, vbox
from rbxlx import Color, Inst, Token, UDim2

FLOOR_TOP = 0.2  # topo do piso da loja (acima do piso da zona, que fica em 0,05)
W, D, H = 44, 36, 9  # largura, profundidade e altura das paredes
EDGE = 24  # |z| onde a loja começa (depois da calçada)
SIDE = dict(Pastelaria=1, Quiosque=-1, Posto=1, Eletronicos=-1, Joalheria=1)
GUARD_KIND = dict(Pastelaria="Pasteleiro", Quiosque="SalvaVidas", Posto="Posto", Eletronicos="Eletronicos", Joalheria="Joalheria")
FONT_BLACK, FACE_FRONT, SIZING_PPS = 20, 5, 1

PALETTE = dict(
    Pastelaria=dict(wall=(250, 225, 150), trim=(200, 60, 50), roof=(200, 60, 50), sign=(200, 60, 50), text=(255, 240, 200), title="PASTEL & CIA"),
    Quiosque=dict(wall=(255, 255, 255), trim=(46, 214, 200), roof=(205, 170, 105), sign=(46, 214, 200), text=(255, 255, 255), title="QUIOSQUE MARE"),
    Posto=dict(wall=(215, 140, 100), trim=(190, 100, 70), roof=(170, 90, 65), sign=(90, 150, 80), text=(255, 245, 220), title="POSTO ESTRADA"),
    Eletronicos=dict(wall=(34, 34, 48), trim=(163, 91, 255), roof=(26, 26, 38), sign=(22, 22, 32), text=(46, 230, 214), title="ELETRO ZAP"),
    Joalheria=dict(wall=(250, 250, 250), trim=(255, 200, 61), roof=(240, 240, 235), sign=(40, 90, 50), text=(255, 200, 61), title="JOALHERIA ESTRELA"),
)


def center_x(shop_id):
    return MAP["AvenueStartX"] + SHOPS[shop_id][1]


def footprint(shop_id):
    """(cx, cz, largura, profundidade) ocupados pela loja, para os biomas não pisarem em cima."""
    s = SIDE[shop_id]
    return center_x(shop_id), s * (EDGE + D / 2), W + 4, D + 4


def _sign(parent, name, cx, cy, cz, sx, sy, sz, color, text, text_color, face_ry):
    """Placa com texto (SurfaceGui na face da frente) virada para `face_ry` (0: olha -Z, 180: olha +Z)."""
    board = pbox(parent, name, cx, cy, cz, sx, sy, sz, color, ry=face_ry)
    board.add(Inst("SurfaceGui", "Gui", Face=Token(FACE_FRONT), SizingMode=Token(SIZING_PPS), PixelsPerStud=24.0, LightInfluence=0.0, AutoLocalize=False, children=[
        Inst("TextLabel", "Text", Size=UDim2(1, 0, 1, 0), BackgroundTransparency=1.0, Text=text, TextScaled=True,
             Font=Token(FONT_BLACK), TextColor3=Color.rgb(*text_color)),
    ]))
    return board


def build_shop(shop_id):
    pal = PALETTE[shop_id]
    s = SIDE[shop_id]
    xc = center_x(shop_id)
    zone = SHOPS[shop_id][0]
    face = 0 if s > 0 else 180  # a placa olha para a pista

    shop = Inst("Model", shop_id, attributes={"ShopId": shop_id, "Zone": zone})

    def Z(d):
        return s * (EDGE + d)

    def Bx(name, u, y0, d, su, sy, sd, color, mat="SmoothPlastic", **kw):
        """Peça em coordenadas da loja: u (X), y0 (fundo), d (profundidade), tamanhos su, sy, sd."""
        return vbox(shop, name, xc + u, y0 + sy / 2, Z(d), su, sy, sd, color, mat, **kw)

    def Nx(name, u, y0, d, su, sy, sd, color, mat="Neon", **kw):
        return pbox(shop, name, xc + u, y0 + sy / 2, Z(d), su, sy, sd, color, mat, **kw)

    # ---- casca do prédio (as paredes se encostam sem se sobrepor)
    Bx("Floor", 0, FLOOR_TOP - 0.3, D / 2, W, 0.3, D - 0.1, (190, 190, 195), "Concrete")
    y0 = FLOOR_TOP
    Bx("BackWall", 0, y0, D - 0.5, W, H, 1, pal["wall"])
    Bx("WallL", -W / 2 + 0.5, y0, (D - 1) / 2, 1, H, D - 1, pal["wall"])
    Bx("WallR", W / 2 - 0.5, y0, (D - 1) / 2, 1, H, D - 1, pal["wall"])
    gap = 4  # meia largura da porta
    seg = (W - 2) / 2 - gap
    Bx("FrontL", -(gap + seg / 2), y0, 0.5, seg, H, 1, pal["wall"])
    Bx("FrontR", (gap + seg / 2), y0, 0.5, seg, H, 1, pal["wall"])
    Bx("Lintel", 0, y0 + 6, 0.5, gap * 2, H - 6, 1, pal["trim"])
    # vitrines (vidro um pouco à frente da parede) e faixa colorida na base
    for k, u in enumerate((-13, 13)):
        pbox(shop, f"Window{k}", xc + u, y0 + 4.25, Z(-0.3), 11, 4, 0.2, (190, 225, 240), "Glass", transparency=0.5)
        Bx(f"Skirt{k}", u, y0, -0.15, 15, 1.2, 0.3, pal["trim"])
    Bx("Roof", 0, y0 + H, D / 2, W + 2, 1, D + 2, pal["roof"])
    Bx("Awning", 0, y0 + 6.3, -2.3, 2 * gap + 8, 0.5, 4, pal["trim"])
    # placa com o nome, em cima do telhado, virada para a pista
    _sign(shop, "Sign", xc, y0 + H + 1 + 3.05, Z(1.5), 26, 5, 0.6, pal["sign"], pal["title"], pal["text"], face)
    for k, u in enumerate((-9, 9)):
        Bx(f"SignLeg{k}", u, y0 + H + 1.05, 1.5, 1, 0.5, 0.6, (60, 60, 70), "Metal")

    # ---- caixa (Register) em cima do balcão
    Bx("Counter", 0, y0, 14, 14, 3, 3, pal["trim"])
    register = Nx("Register", 0, y0 + 3.05, 14, 4, 2.2, 2.5, (255, 200, 61), mat="SmoothPlastic")
    register.attributes["ShopId"] = shop_id
    Nx("RegisterScreen", 0, y0 + 5.3, 14, 2.4, 1.2, 0.3, (46, 230, 160))

    # ---- porta dos fundos e luz de alarme
    pbox(shop, "BackDoor", xc + 12, y0 + 3.55, Z(D + 0.1), 5, 7, 0.4, (90, 70, 60), "Metal")
    beacon = pbox(shop, "Alarm", xc + W / 2 - 3, y0 + H + 1.05 + 1, Z(D - 3), 2, 2, 2, (150, 30, 30), "SmoothPlastic")
    beacon.add(Inst("PointLight", "Light", Color=Color.rgb(255, 40, 40), Range=40.0, Brightness=4.0, Enabled=False))

    # ---- postos de segurança (invisíveis; o servidor põe os guardas aqui)
    posts = Inst("Folder", "GuardPosts")
    shop.add(posts)
    kind = GUARD_KIND[shop_id]
    spots = dict(
        Pastelaria=[(7, 8)],
        Quiosque=[(-8, 10)],
        Posto=[(-10, 6), (10, 6)],
        Eletronicos=[(-14, 8), (14, 8), (0, 28)],
        Joalheria=[(-14, 7), (14, 7), (0, 26)],
    )[shop_id]
    for i, (u, d) in enumerate(spots, 1):
        p = ghost(posts, f"Post{i}", xc + u, y0 + 1.5, Z(d), 2, 3, 2)
        p.attributes["Kind"] = kind

    # ---- enfeites e coisas de cada loja
    extras = dict(Pastelaria=_pastelaria, Quiosque=_quiosque, Posto=_posto, Eletronicos=_eletronicos, Joalheria=_joalheria)[shop_id]
    extras(shop, Bx, Nx, Z, xc, y0, pal)
    return shop


def _pastelaria(shop, Bx, Nx, Z, xc, y0, pal):
    # fritadeira, vitrine de pastéis, mesas
    Bx("Fryer", -16, y0, 28, 6, 3.4, 4, (160, 160, 170), "Metal")
    Nx("FryerGlow", -16, y0 + 3.45, 28, 4, 0.3, 2.4, (255, 150, 40))
    Bx("Display", 14, y0, 24, 8, 2.4, 3, (255, 255, 255))
    pbox(shop, "DisplayGlass", xc + 14, y0 + 3.1, Z(24), 8, 1.4, 3, (190, 225, 240), "Glass", transparency=0.45)
    for k, u in enumerate((-14, -6, 6)):
        cyl(shop, f"Table{k}", xc + u, y0 + 1.4, Z(18), 0.4, 4, (255, 240, 200))
        cyl(shop, f"TableLeg{k}", xc + u, y0 + 0.7, Z(18), 1.4, 0.6, (120, 80, 50), "Wood")
    for k in range(5):
        pbox(shop, f"Pastel{k}", xc + 11 + k * 1.4, y0 + 2.75, Z(24), 1, 0.5, 1.4, (230, 170, 80))


def _quiosque(shop, Bx, Nx, Z, xc, y0, pal):
    # cadeira alta de salva-vidas, pranchas, boia
    Bx("ChairSeat", -8, y0 + 5, 10, 3, 0.4, 3, (255, 255, 255))
    Bx("ChairBack", -8, y0 + 5.45, 11.3, 3, 2, 0.4, (255, 255, 255))
    for k, (du, dd) in enumerate(((-1.2, 9), (1.2, 9), (-1.2, 11), (1.2, 11))):
        Bx(f"ChairLeg{k}", -8 + du, y0, dd, 0.4, 5, 0.4, (200, 60, 50))
    for k, c in enumerate(((46, 214, 200), (255, 111, 181), (255, 200, 61))):
        Bx(f"Surfboard{k}", 15 + k * 2.2, y0, 30, 1.4, 9, 0.4, c)
    for k in range(3):
        cyl(shop, f"Ring{k}", xc - 18, y0 + 3.2 + k * 0.15, Z(26), 0.4, 3, (255, 90, 80) if k % 2 else (255, 255, 255))
    Bx("Cooler", 6, y0, 20, 4, 2.5, 3, (46, 214, 200))


def _posto(shop, Bx, Nx, Z, xc, y0, pal):
    # duas bombas sob o telhado, pilhas de pneus e barris de óleo
    for k, u in enumerate((-14, 14)):
        Bx(f"PumpBase{k}", u, y0, 24, 5, 0.4, 3, (230, 230, 230))
        Bx(f"Pump{k}", u, y0 + 0.4, 24, 2.4, 4.2, 1.6, (200, 60, 50))
        Nx(f"PumpScreen{k}", u, y0 + 3.2, 23.1, 1.6, 0.9, 0.2, (46, 230, 160))
        Bx(f"PumpHose{k}", u + 1.6, y0 + 0.4, 24, 0.3, 2.6, 0.3, (30, 30, 34))
    for k in range(3):
        cyl(shop, f"Tire{k}", xc - 18, y0 + 0.6 + k * 1.2, Z(31), 1.2, 3.6, (40, 40, 44), "Slate")
    for k in range(2):
        cyl(shop, f"Barrel{k}", xc + 17 + k * 2.4, y0 + 1.2, Z(31), 2.4, 2, (200, 70, 50), "CorrodedMetal")


def _eletronicos(shop, Bx, Nx, Z, xc, y0, pal):
    # estantes com telas neon, faixas de neon nas paredes e as 3 câmeras no teto
    for k, (u, c) in enumerate(((-16, (163, 91, 255)), (0, (46, 230, 214)), (16, (255, 111, 181)))):
        Bx(f"Shelf{k}", u, y0, 24, 8, 4, 1.6, (60, 60, 75))
        Nx(f"Screen{k}", u, y0 + 4.05, 24, 7, 3, 0.3, c)
    Nx("NeonBand", 0, y0 + 7.3, 35.3, 38, 0.6, 0.2, (163, 91, 255))
    Nx("NeonBandL", -21.4, y0 + 7.3, 17, 0.2, 0.6, 30, (46, 230, 214))
    Nx("NeonBandR", 21.4, y0 + 7.3, 17, 0.2, 0.6, 30, (255, 111, 181))
    cams = Inst("Folder", "Cameras")
    shop.add(cams)
    for k, (u, d) in enumerate(((-12, 10), (12, 20), (-12, 30)), 1):
        cam = vbox(cams, f"Camera{k}", xc + u, y0 + H - 0.05 - 0.7, Z(d), 1.4, 1.4, 2.4, (40, 40, 48), "Metal")
        pbox(shop, f"Lens{k}", xc + u, y0 + H - 1.55, Z(d), 0.6, 0.2, 0.6, (255, 60, 60))
        cam.attributes["Camera"] = k


def _joalheria(shop, Bx, Nx, Z, xc, y0, pal):
    # vitrines de vidro com joias, colunas douradas e os 4 lasers no chão
    for k, u in enumerate((-15, 15)):
        Bx(f"Case{k}", u, y0, 30, 8, 2.4, 3, (255, 255, 255))
        pbox(shop, f"CaseGlass{k}", xc + u, y0 + 3.1, Z(30), 8, 1.4, 3, (190, 225, 240), "Glass", transparency=0.45)
        pbox(shop, f"Gem{k}", xc + u, y0 + 3.05, Z(30), 1.2, 1.2, 1.2, (46, 230, 214), "Neon", ry=45)
    for k, u in enumerate((-19, 19)):
        Bx(f"Column{k}", u, y0, 12, 2, H, 2, (255, 200, 61))
    lasers = Inst("Folder", "Lasers")
    shop.add(lasers)
    for k, d in enumerate((14, 19, 24, 29), 1):
        ls = pbox(lasers, f"Laser{k}", xc, y0 + 0.2, Z(d), 30, 0.15, 0.4, (255, 40, 60), "Neon", collide=False)
        ls.attributes["Laser"] = k


def build_shops():
    folder = Inst("Folder", "Shops")
    for sid in SHOPS:
        folder.add(build_shop(sid))
    return folder
