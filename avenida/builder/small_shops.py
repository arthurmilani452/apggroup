"""
As cinco lojinhas (docs/superpowers/plans/2026-12-23-avenida-lojinhas.md): um prédio pequeno por zona, na pasta Workspace.SmallShops,
e não em Workspace.Shops: o HUD da zona, a porta de vidro, os seguranças e as contas "uma loja por zona" não mexem nelas.
Cada Model <Id> (atributos ShopId e Zone) tem:
  Hall        o piso, as três paredes e o telhado reto: ficam à vista também com os modelos
  Fachada     a âncora de Fachada<Id> (moldura, vitrines, toldo e o nome em 3D); a versão em blocos segura a colisão
  Marco       a âncora de Telhado<Id>, o marco em cima do telhado
  Movel1/2    os dois móveis, encostados na parede do fundo
  Pedestal    três, com o anel na cor da raridade; LootItems: os itens (Comum, Raro, Épico), girando, como nas lojas grandes
  Counter, Register, FechadoSign, Alarm, FrontDoor/Center, Rooms/SalesFloor: os nomes que o servidor e a tela já usam
O mapa inteiro tem teto de peças (test_part_budget), e cada peça a mais aqui vale por cinco: a luz de cada item fica num Attachment da
âncora dele, a da sala fica no telhado, e os vidros vão até o vão da porta.
O frame de dentro é (u, y, d): u para a direita de quem sai da loja, y a partir do piso, d da parede da frente para o fundo.
Nada aqui sorteia. O mapa é montado inteiro antes, e só depois sai o enfeite que tinha o pé no terreno (clear): nenhum outro objeto
muda de lugar.
"""
import common
import decor
import interiors
import shops
from common import CF, GAP
from rbxlx import Color, Inst
from swap import anchor

EDGE = 28.0  # |z| da parede da frente (a calçada acaba em 23,95)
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
MARK_D = 6.0  # o meio do marco do telhado: perto da rua, com o fundo dele (até 8) em cima do telhado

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
        zone=2, side=-1, start=223.5,
        wall=(186, 240, 230), trim=(255, 132, 176), floor=(255, 236, 244), roof=(255, 148, 188), counter=(255, 176, 204),
        sign="GELA COCO", text=(255, 255, 255),
        items=(("Picole", (255, 96, 120)), ("MilkShake", (255, 196, 222)), ("SorveteDiamante", (150, 236, 255))),
        furniture=(("FreezerSorvete", (8, 4, 3), (240, 248, 255)), ("MesaSorvete", (4, 3, 4), (255, 214, 92))),
        mark=("ball", 4.6, 9.0, (255, 166, 200)), lamp=(255, 240, 236),
    ),
    "Brinquedos": dict(
        zone=3, side=-1, start=455.5,
        wall=(255, 212, 84), trim=(230, 60, 70), floor=(126, 204, 250), roof=(56, 126, 236), counter=(56, 126, 236),
        sign="PULA-PULA", text=(255, 255, 255),
        items=(("Piao", (230, 60, 70)), ("RoboCorda", (90, 200, 220)), ("UrsoGigante", (176, 112, 66))),
        furniture=(("EstanteBrinquedos", (8, 8, 2.5), (230, 60, 70)), ("TremBrinquedo", (8, 3, 3), (80, 190, 90))),
        mark=("box", 5.0, (8, 10, 6), (90, 200, 220)), lamp=(255, 240, 214),
    ),
    "Arcade": dict(
        zone=4, side=1, start=627,
        wall=(104, 76, 196), trim=(255, 62, 190), floor=(74, 58, 150), roof=(44, 32, 96), counter=(36, 214, 236),
        sign="ARCADE", text=(120, 250, 255),
        items=(("FichasArcade", (255, 204, 64)), ("CartuchoRaro", (120, 120, 140)), ("PeluciaGarra", (255, 130, 200))),
        furniture=(("Fliperama", (3.5, 7, 3.5), (255, 62, 190)), ("MaquinaGarra", (5, 8, 5), (36, 214, 236))),
        mark=("box", 3.6, (15, 6, 4), (240, 240, 250)), lamp=(214, 150, 255),
    ),
    "Relojoaria": dict(
        zone=5, side=-1, start=860,
        wall=(246, 240, 226), trim=(206, 162, 70), floor=(112, 72, 52), roof=(28, 62, 78), counter=(28, 62, 78),
        sign="RELOJOARIA", text=(255, 226, 150),
        items=(("Despertador", (230, 74, 64)), ("RelogioCuco", (150, 92, 54)), ("RelogioBolso", (255, 196, 58))),
        furniture=(("RelogioPendulo", (3, 9, 2.5), (120, 72, 44)), ("BalcaoRelojoeiro", (8, 4, 3), (28, 62, 78))),
        mark=("cylz", 6.4, (3, 12), (252, 250, 240)), lamp=(255, 230, 186),
    ),
}
# O máximo de triângulos de cada modelo no contrato: a conta por vista usa isto enquanto o modelo não está no models.json
LIMITS = dict(Telhado=1500, Fachada=2500, Movel=700, Item=400)

# O enfeite que sai do terreno (clear): o que tem o pé no prédio, com esta folga, e o móvel da calçada na frente do vão da porta
CLEAR = dict(margin=1.0, door=5.5, walk=22.0)
CANOPY = {"Palm": 7.0}  # e a árvore do lado de fora cuja copa entraria pelo telhado: o raio da copa do modelo dela


def center_x(sid):
    return START_X + SHOPS[sid]["start"]


def footprint(sid):
    """(cx, cz, largura, profundidade) do terreno no chão: o prédio e o piso da frente, até a calçada."""
    return center_x(sid), SHOPS[sid]["side"] * (EDGE + (DEPTH - PORCH) / 2), W, DEPTH + PORCH


def model_names(sid):
    """{modelo do Blender: o máximo de triângulos dele} da lojinha."""
    spec = SHOPS[sid]
    out = {f"Telhado{sid}": LIMITS["Telhado"], f"Fachada{sid}": LIMITS["Fachada"]}
    out.update({name: LIMITS["Movel"] for name, _, _ in spec["furniture"]})
    out.update({name: LIMITS["Item"] for name, _ in spec["items"]})
    return out


def max_triangles():
    """{modelo: máximo de triângulos do contrato} de todas as lojinhas."""
    return {name: limit for sid in SHOPS for name, limit in model_names(sid).items()}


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


def _in_lot(name, x, z):
    """O enfeite `name` com o pé em (x, z) fica no terreno de uma lojinha (o pé, ou a copa dele), ou na calçada, na frente da porta dela?"""
    margin = CANOPY.get(name, CLEAR["margin"])
    for sid, spec in SHOPS.items():
        u, d = abs(x - center_x(sid)), spec["side"] * z
        if u <= W / 2 + margin and EDGE - PORCH <= d <= EDGE + DEPTH + margin:
            return True
        if u <= CLEAR["door"] and CLEAR["walk"] <= d <= EDGE:
            return True
    return False


def _cut_path(path):
    """A ruazinha de pedra das casinhas do Bairro que passa por um terreno: None (nada dela no terreno), "tira" (acaba dentro dele) ou a
    peça nova, que começa atrás do prédio."""
    size, at = path.props["Size"], path.props["CFrame"].p
    for sid, spec in SHOPS.items():
        s, near = spec["side"], EDGE + DEPTH + 2 * GAP
        if abs(at[0] - center_x(sid)) >= (W + size.x) / 2 or at[2] * s < 0 or abs(at[2]) - size.z / 2 > near:
            continue
        far = abs(at[2]) + size.z / 2
        if far < near + 2:
            return "tira"
        new = common.box(path.name, at[0], at[1], s * (near + far) / 2, size.x, size.y, far - near, (0, 0, 0))
        new.props.update({k: v for k, v in path.props.items() if k not in ("Size", "CFrame")})
        return new
    return None


def clear(m):
    """Tira do mapa o enfeite dos terrenos (os filhos dos grupos do mapa: ZoneNDecor, StreetLife, Boulevard) e encurta a ruazinha que
    passava por um deles. Devolve [(nome, x, z)] do que saiu: o test_smallshops_map.py prende a lista."""
    gone = []
    for group in m.children:
        for prop in list(group.children):
            if prop.name == "Ruazinha":
                new = _cut_path(prop)
                if new is None:
                    continue
                if new != "tira":
                    group.children.insert(group.children.index(prop), new)
            else:
                spot = _spot_of(prop)
                if not spot or prop.cls != "Model" or not _in_lot(prop.name, *spot):
                    continue
            gone.append((prop.name, *_spot_of(prop)))
            _forget(prop)
            group.children.remove(prop)
    return gone


# ------------------------------------------------------------------ o prédio

def _mark(model, sid, spec, face):
    """O marco do telhado em blocos, uma forma só: "ball" (diâmetro), "cylx" (altura e diâmetro, deitado de lado), "cylz" (de frente
    para a rua) ou "box" (tamanho), com a altura do meio dela em cima do telhado."""
    kind, up, size, color = spec["mark"]
    x, y, z = _at(sid, 0, H + up, MARK_D)
    if kind == "box":
        decor.D(model, "Mark", x, y, z, *size, color, ry=face, exact=True)
    elif kind == "ball":
        decor.B(model, "Mark", x, y, z, size, color, exact=True)
    else:
        decor.C(model, "Mark", x, y, z, *size, color, axis=kind[-1], exact=True)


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
    decor.sign(front, "Band", *at(0, (dh + H + GAP) / 2, 0), W - 2 * GAP, H - dh + GAP, T, spec["trim"], spec["sign"], spec["text"], ry=face,
               key=f"SIGN_{sid}", solid=True)
    anchor(front, f"Fachada{sid}", *at(0, 0, 0), ry=face, alphas=interiors.GLASS_ALPHA)
    front.attributes["NightGlow"] = "Letra"
    front.attributes["NightSign"] = True  # o nome acende sempre à noite, como o do Museu

    mark = Inst("Model", "Marco")
    shop.add(mark)
    _mark(mark, sid, spec, face)
    anchor(mark, f"Telhado{sid}", *at(0, H, MARK_D), ry=face)

    for k, (name, size, color) in enumerate(spec["furniture"]):
        piece = Inst("Model", f"Movel{k + 1}")
        shop.add(piece)
        u, d = (-1, 1)[k] * FURNITURE_U, DEPTH - T - GAP - size[2] / 2
        block(piece, "Block", u, size[1] / 2, d, size, color)
        anchor(piece, name, *at(u, 0, d), ry=face, alphas=interiors.GLASS_ALPHA)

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
        decor.D(loot, "Item", x, y + interiors.ITEM_FLOAT + ih / 2, z, iw, ih, idp, color, ry=face, exact=True, shadow=False)
        spot = anchor(loot, name, x, y + interiors.ITEM_FLOAT, z, ry=face, parts=interiors.ITEM_SPIN)
        look = interiors.ITEM_LIGHT
        spot.add(decor.light(Inst("Attachment", "ItemLight", CFrame=CF(0, 3.2, -1.2)), look["color"], look["range"], look["brightness"]))
        loot.attributes["Spin"] = interiors.item_spin_attribute()
    shop.add(items)

    decor.C(shop, "Rug", *at(0, 0.04, 8), 0.12, 9.0, spec["trim"], exact=True, shadow=False)
    block(shop, "Counter", 0, 1.6, REGISTER_D, (8, 3.2, 3), spec["counter"])
    register = block(shop, "Register", 0, 3.2 + 0.8, REGISTER_D, (2.8, 1.6, 2), (255, 200, 61))
    register.attributes["ShopId"] = sid

    c = shops.CLOSED_SIGN
    closed = block(shop, "FechadoSign", 0, dh - c["gap"] - c["h"] / 2, 0, (c["w"], c["h"], c["t"]), c["color"], transparency=1,
                   collide=False, CanTouch=False, CanQuery=False)
    closed.add(shops.closed_gui())
    light = shops.CLOSED_LIGHT
    closed.add(Inst("PointLight", "Light", Color=Color.rgb(*light["color"]), Range=light["range"], Brightness=light["brightness"], Enabled=False))

    beacon = block(shop, "Alarm", W / 2 - 3, H + 1, 3, (2, 2, 2), (150, 30, 30), collide=False, CanTouch=False, CanQuery=False)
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
