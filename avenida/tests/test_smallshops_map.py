"""As lojinhas (docs/superpowers/plans/2026-12-23-avenida-lojinhas.md; as novas, uma a mais por zona, no pacote de 27/12) no mapa: o terreno, a
entrada, o alcance do E, os números do Config iguais aos do gerador e o resto do mapa no mesmo lugar."""
import math
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import carros  # noqa: E402
import common  # noqa: E402
import hideouts  # noqa: E402
import interiors  # noqa: E402
import museum  # noqa: E402
import nomes_ingles  # noqa: E402
import shops  # noqa: E402
import small_shops as small  # noqa: E402
import trampolines  # noqa: E402
import world  # noqa: E402
from test_builder import PART_CLASSES, _attrs, _config, _flag, _name, _pos, _prop, _size, _walk  # noqa: E402

FIRST = {"Padaria": 1, "Sorveteria": 2, "Brinquedos": 3, "Arcade": 4, "Relojoaria": 5}  # as de 23/12, uma por zona
LATER = {"PetShop": 1, "Surf": 2, "Fosseis": 3, "Tenis": 4, "Antiquario": 5, "Cambio": 6}  # e as de 27/12, a segunda de cada zona
ZONES = {**FIRST, **LATER}
IDS = list(ZONES)
# o enfeite que estava nos terrenos, e nada além dele: (nome, x do meio)
GONE = [("Ruazinha", 120), ("House", 120), ("Hedge", 114), ("Hedge", 126), ("Mailbox", 123), ("Bench", 112),  # Padaria
        ("Ruazinha", 107), ("House", 107), ("Mailbox", 110), ("PicketFence", 101), ("PicketFence", 113),  # a casinha de trás: a ruazinha
        ("BeachHut", 314), ("Palm", 295), ("Palm", 301), ("Palm", 308), ("Palm", 319), ("Sandcastle", 292),  # Sorveteria
        ("Bin", 619),  # Brinquedos
        ("ParkedCar", 822), ("ParkedCar", 828), ("ParkedCar", 841), ("ParkedCar", 848),  # Arcade
        ("ParkingLine", 819), ("ParkingLine", 825), ("ParkingLine", 832), ("ParkingLine", 838), ("ParkingLine", 845), ("ParkingLine", 851),
        ("Bench", 1110),  # Relojoaria
        ("FlowerBed", 1101), ("TopiaryArch", 1092), ("LawnStump", 1087),
        ("Ruazinha", 224), ("House", 224), ("Hedge", 219), ("Hedge", 229), ("Mailbox", 227), ("PicketFence", 204),  # PetShop: a casinha da frente
        ("Ruazinha", 211), ("House", 211), ("FlowerBed", 221),  # a de trás dela, com o canteiro
        ("Ruazinha", 198), ("House", 198), ("PicketFence", 192), ("Mailbox", 201),  # a vizinha, que encostava na parede
        ("Ruazinha", 159), ("House", 159), ("Hedge", 154), ("Hedge", 164), ("Mailbox", 162),  # e uma da fileira de trás, pelo peso da vista
        ("BeachHut", 510), ("BeachUmbrella", 494), ("BeachUmbrella", 504), ("BeachChair", 496), ("BeachTowel", 507),  # Surf: o quiosque de enfeite
        ("Rock", 729), ("Rock", 750), ("Tumbleweed", 755),  # Fosseis: duas pedras e uma bola de mato
        ("NeonTower", 965), ("NeonLetreiro", 955), ("Outdoor", 964), ("Planter", 979),  # Tenis: um prédio de neon, com o que ele tinha
        ("BusStop", 1115), ("FlowerBed", 1133), ("Fountain", 1136), ("FlowerBed", 1143)]  # Antiquario: um chafariz e o ponto
# e os únicos lugares que mudaram, (x, z) sem e com as lojinhas: a areia dos caranguejos (peça que ninguém vê, no primeiro ponto livre da
# praia) foi para trás da Sorveteria
CRAB_SAND = ("/Map/Critters/Areia", (305, -44), (305, -72))
# e o que andou ao longo da avenida, inteiro (nome, x de antes, x de agora): as palmeiras-imperiais dos terrenos da Relojoaria e do Antiquario, e o
# banco e a lixeira que tapavam a vitrine dele; a árvore do gramado do lado; no Deserto, o poste torto, o carro velho e o banco; e o banco da Tenis
MOVED = [("RoyalPalm", 1115, 1131), ("RoyalPalm", 1125, 1069), ("Bench", 1139, 1151), ("Bin", 1133, 1157), ("LawnTree", 1117, 1097),
         ("DesertPole", 731.76, 764.26), ("ParkedCar", 744.1, 712.1), ("Bench", 730, 762), ("Bench", 967, 1000)]
# e o reflexo no chão molhado (neon_chao.py): o do prédio que deu lugar à Tenis sai, e o do prédio de trás vai até os fundos dela
SHINE = ("/Map/NeonChao/Reflexo", [(965, 43), (965, 82)], [(965, 79)])
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    out = build.build(str(tmp_path_factory.mktemp("lojinhas") / "m.rbxlx"))  # monta aqui: a lista das âncoras tem de ser a deste mapa
    ws, anchors = next(i for i in ET.parse(out).getroot().findall("Item") if i.get("class") == "Workspace"), list(common.ANCHORS)
    folder = next(i for i in ws.findall("Item") if _name(i) == "SmallShops")
    return ws, folder, {_name(i): i for i in folder.findall("Item")}, anchors


def _child(parent, name):
    return next(i for i in parent.findall("Item") if _name(i) == name)


def _parts(model):
    """[(nome, colide, canto menor, canto maior)] das peças do Model (o giro das lojinhas é 0 ou 180: a caixa é a mesma)."""
    out = []
    for p in _walk(model):
        if p.get("class") in PART_CLASSES:
            c, s = _pos(p), _size(p)
            if _attrs(p).get("Shape") or _name(p) in ("Stand", "Ring"):
                s = (s[1], s[0], s[2])  # cilindro em pé: o eixo é o X da peça
            out.append((_name(p), _flag(p, "CanCollide"), [c[k] - s[k] / 2 for k in range(3)], [c[k] + s[k] / 2 for k in range(3)]))
    return out


def _table(name):
    return re.search(rf"^Config\.{name} = \{{(.*?)^\}}", _config(), re.M | re.S).group(1)


def _small_number(key):
    return float(re.search(rf"^Config\.SmallShop = \{{.*?\b{key} = ([\d.]+)", _config(), re.M).group(1))


# ---------------------------------------------------------------------------------------------------- a pasta e o Config

def test_small_shops_in_their_own_folder(mapa):
    ws, _, models, _ = mapa
    assert list(models) == IDS
    big = next(i for i in ws.findall("Item") if _name(i) == "Shops")
    assert {_name(i) for i in big.findall("Item")} == set(common.SHOPS), "lojinha não entra em Workspace.Shops"
    for sid, zone in ZONES.items():
        attrs = _attrs(models[sid])
        assert attrs["ShopId"] == sid and attrs["Zone"] == zone
        kids = {_name(i) for i in models[sid].findall("Item")}
        assert {"Hall", "Fachada", "Marco", "Movel1", "Movel2", "Pedestal", "LootItems", "Counter", "Register", "FechadoSign",
                "Alarm", "FrontDoor", "Rooms"} <= kids, (sid, kids)
        assert "GuardPosts" not in kids, "lojinha não tem segurança"
        light = _child(models[sid], "Alarm").find("Item")
        assert light.get("class") == "PointLight" and not _flag(light, "Enabled")


def test_config_and_builder_agree():
    """Start, Side e Zone do Config.SmallShops são os do gerador, e o caixa fica onde a rota pensa que ele está."""
    rows = {m.group(1): m.group(2) for m in re.finditer(r"^\t(\w+) = \{(.*?)^\t\},", _table("SmallShops"), re.M | re.S)}
    assert sorted(rows) == sorted(IDS) == sorted(small.SHOPS)
    for sid, row in rows.items():
        got = {k: float(re.search(rf"\b{k} = (-?[\d.]+)", row).group(1)) for k in ("Zone", "Start", "Side")}
        spec = small.SHOPS[sid]
        assert got == dict(Zone=spec["zone"], Start=spec["start"], Side=spec["side"]), sid
    assert _small_number("RegisterZ") == small.EDGE + small.REGISTER_D
    assert small.START_X == common.MAP["AvenueStartX"]


def test_loot_spots_module_is_generated():
    with open(os.path.join(SHARED, "SmallLootSpots.luau"), encoding="utf-8") as f:
        assert f.read() == small.loot_luau(), "rode o avenida/builder/build.py"


def test_items_stand_on_their_pedestals(mapa):
    """Em cada lojinha, três itens (Comum, Raro, Épico) no ponto do módulo, com o modelo do contrato, a luz e o giro."""
    _, _, models, _ = mapa
    for sid in IDS:
        rows = [r for r in small.loot_spots() if r["ShopId"] == sid]
        loot = _child(models[sid], "LootItems").findall("Item")
        assert [r["Rarity"] for r in rows] == ["Comum", "Raro", "Epico"] == [_attrs(m)["Rarity"] for m in loot]
        for row, model in zip(rows, loot):
            attrs = _attrs(model)
            assert (attrs["Item"], attrs["Slot"], attrs["ShopId"], attrs["Model3D"]) == (row["Item"], row["Slot"], sid, row["Item"])
            assert attrs["Spin"] == interiors.item_spin_attribute()
            x, y, z = _pos(_child(model, "Anchor"))
            px, py, pz = row["Position"]
            assert math.hypot(x - px, z - pz) < 1e-3 and abs(y - py - interiors.ITEM_FLOAT) < 1e-3
            lamp = _child(_child(model, "Anchor"), "ItemLight")  # o Loot pinta a luz na cor da raridade
            assert lamp.get("class") == "Attachment" and lamp.find("Item").get("class") == "PointLight"


# ---------------------------------------------------------------------------------------------------- o terreno

def _hits(lo, hi, rect):
    cx, cz, w, d = rect
    return hi[0] > cx - w / 2 and lo[0] < cx + w / 2 and hi[2] > cz - d / 2 and lo[2] < cz + d / 2


def _inside(sid):
    """(cx, cz, largura, profundidade) da sala, entre as faces de dentro das paredes, com 0,1 de folga: a caixa de um pilar redondo sobra na quina."""
    middle = small.SHOPS[sid]["side"] * (small.EDGE + small.DEPTH / 2)
    return small.center_x(sid), middle, small.W - 2 * small.T - 0.2, small.DEPTH - 2 * small.T - 0.2


def test_lots_are_empty(mapa):
    """Nada do mapa entra no terreno: nem âncora de modelo (com 1 stud de folga), nem peça que se vê ou que colide (fora o chão). Só o beco da
    Neon (builder/neon_chao.py) encosta, por fora, no Arcade: nasce no pé da parede dos fundos e não passa da parede para dentro da sala. E a
    plaquinha do cartão do ladrão (builder/cartao.py) fica na parede da frente, do lado da porta: quem confere o lugar dela é o test_cartao. O
    placa redonda da velocidade mínima (também do builder/cartao.py) fica em cima dela: o mesmo test_cartao confere. O
    nome em inglês (builder/nomes_ingles.py) é da própria loja, no ponto da fachada: quem confere é o test_ingles."""
    ws, folder, _, anchors = mapa
    mine = {id(i) for i in _walk(folder)}
    names = set(small.max_triangles()) | {kind for side in small.SIDES.values() for kind, _, _ in side} | {"PlacaCartao", "PlacaVelocidade"}  # e os detalhes das paredes dela
    names |= {nomes_ingles.model_name(sid) for sid in IDS}
    for sid in IDS:
        cx, cz, w, d = small.footprint(sid)
        near = [(n, p) for n, p, _, _ in anchors if n not in names and _hits(p, p, (cx, cz, w + 2, d + 1))]
        back = (cx, 0.0, small.SHOPS[sid]["side"] * (small.EDGE + small.DEPTH))
        assert near == ([("BecoArcade", pytest.approx(back))] if sid == "Arcade" else []), sid
    grounds = [i for i in ws.findall("Item") if _name(i) in ("Map", "Plots", "Shops", "BigHeists", "Police")]
    mine |= {id(p) for root in grounds for f in _walk(root) if _name(f) in ("CardSpots", "SpeedSpots") for p in _walk(f)}  # os pontos das plaquinhas, invisíveis
    alley = {id(p) for root in grounds for m in _walk(root) if _name(m) == "BecoParede" for p in _walk(m)}
    assert alley, "o beco da Neon sumiu: tire a exceção dele daqui"
    hits, looked = [], 0
    for root in grounds:
        for p in _walk(root):
            if p.get("class") not in PART_CLASSES or id(p) in mine or _attrs(p).get("EditOnly"):  # atributo: o _flag lê propriedade
                continue
            looked += 1
            c, s = _pos(p), _size(p)
            r = _prop(p, "CFrame")
            m = [[float(r.find(f"R{i}{j}").text) for j in range(3)] for i in range(3)]
            half = [sum(abs(m[i][j]) * s[j] / 2 for j in range(3)) for i in range(3)]
            lo, hi = [c[k] - half[k] for k in range(3)], [c[k] + half[k] for k in range(3)]
            if hi[1] <= small.Y0 or lo[1] > 40 or _name(p) in ("FallbackGround", "Lane"):
                continue
            for sid in IDS:
                if _hits(lo, hi, _inside(sid) if id(p) in alley else small.footprint(sid)):
                    hits.append((sid, _name(p), c))
    # a faixa de neon da beira da calçada da Cidade Neon encosta na beira do piso
    hits = [h for h in hits if h[1] != "WalkNeon"]
    assert hits == []
    assert looked > 5000, "o teste não está olhando o mapa"


def test_the_alley_kit_stays_outside_the_arcade():
    """A BecoArcade (builder/neon_chao.py) é a única âncora de fora aceita no terreno de uma lojinha: é o rodapé, a moldura e o cano da
    parede de FORA da própria Arcade. A medida, no desenho inteiro dela (cada aresta, de meio em meio stud): nada passa da grossura da parede
    para dentro da sala, e tudo fica a mais de 15 studs da porta."""
    pytest.importorskip("bpy")
    blender = os.path.join(HERE, "..", "art", "blender")
    if blender not in sys.path:
        sys.path.insert(0, blender)
    import Beco
    import neon_chao

    cx, back = small.center_x("Arcade"), small.EDGE + small.DEPTH
    assert small.SHOPS["Arcade"]["side"] == 1 and neon_chao.ALLEY == (cx, back, 180)
    deepest, nearest = 0.0, math.inf
    for group in Beco.beco_arcade().groups.values():
        for edge in group["bm"].edges:
            a, b = (tuple(v.co) for v in edge.verts)
            steps = max(1, math.ceil(math.dist(a, b) / 0.5))
            for k in range(steps + 1):
                x, z = (cx - (a[i] + (b[i] - a[i]) * k / steps) if i == 0 else back - (a[i] + (b[i] - a[i]) * k / steps) for i in (0, 2))
                deepest = max(deepest, min(small.W / 2 - abs(x - cx), back - z, z - small.EDGE))  # quanto entrou, da face de fora mais perto
                nearest = min(nearest, math.hypot(x - cx, z - small.EDGE))
    assert deepest < small.T, deepest
    assert nearest > 15, nearest


def test_lots_keep_their_distance():
    """Longe das lojas, do museu, dos trampolins e uma da outra; o prédio inteiro dentro da zona dele e fora da calçada."""
    big = [shops.footprint(sid) for sid in common.SHOPS] + [museum.footprint()]
    for sid in IDS:
        cx, cz, w, d = small.footprint(sid)
        for x, z, bw, bd in big + [small.footprint(o) for o in IDS if o != sid]:
            gap = max(abs(cx - x) - (w + bw) / 2, abs(cz - z) - (d + bd) / 2)
            assert gap > 3, (sid, x, z, gap)
        zone = small.SHOPS[sid]["zone"]
        start = common.MAP["AvenueStartX"] + (zone - 1) * common.MAP["ZoneLength"]
        foot = 2.0 + 3.0  # meio pé do portal da zona e os mesmos 3 studs das lojas
        assert start + foot < cx - w / 2 and cx + w / 2 < start + common.MAP["ZoneLength"] - foot
        assert abs(cz) - d / 2 >= world.WALK1


JUMP_CLEAR = 20.0  # da borda do trampolim, da escada de telhado e da tirolesa até a lojinha


def test_jumps_land_away_and_the_roof_gives_nothing(mapa):
    """Quem pula do trampolim, sobe numa escada ou desce a tirolesa não cai na lojinha (a regra dos 40 studs das bases e das lojas
    grandes, MIN_CLEAR, é de quem tem muro para pular; a lojinha é fechada em cima). E, de pé no telhado dela, o E não alcança nada."""
    ws, _, models, _ = mapa
    spots = []
    for i in _walk(ws):
        if i.get("class") == "Model" and _name(i) == "Trampoline":
            x, _, z = _pos(_child(i, "Anchor"))
            spots.append(("Trampoline", x, z, trampolines.DIAMETER / 2))
        elif _name(i) in ("Truss", "Landing") and i.get("class") in PART_CLASSES:
            x, _, z = _pos(i)
            spots.append((_name(i), x, z, 1.0))
    assert {s[0] for s in spots} == {"Trampoline", "Truss", "Landing"}
    for name, x, z, radius in spots:
        for sid in IDS:
            cx, cz, w, d = small.footprint(sid)
            gap = math.hypot(max(abs(x - cx) - w / 2, 0), max(abs(z - cz) - d / 2, 0)) - radius
            assert gap >= JUMP_CLEAR, (sid, name, (x, z), round(gap, 1))
    for sid in IDS:
        top = max(hi[1] for n, _, _, hi in _parts(models[sid]) if n in ("Roof", "Band"))
        highest = max(_pos(_child(models[sid], "Register"))[1], small.Y0 + small.item_y() + interiors.ITEM_FLOAT)
        assert top + 2.5 - highest > _small_number("PromptDistance"), sid


def test_nothing_else_moved(monkeypatch):
    """O mapa sem as lojinhas e com elas: some só o enfeite da lista GONE, e nada mais muda de lugar (nem os postos da polícia, as
    viaturas, as pistas dos pedestres e os bichinhos, que saem do mapa pronto), fora a CRAB_SAND, o SHINE e os MOVED. Os esconderijos
    da fuga e os carros parados ficam de fora: eles procuram lugar no mapa pronto (test_hideouts.py e test_carros.py)."""
    monkeypatch.setattr(hideouts, "build_hideouts", lambda *_: None)
    monkeypatch.setattr(carros, "grow", lambda *_: [])

    def dump(roots):
        out = []

        def walk(inst, path):
            path += "/" + inst.name
            frame = inst.props.get("CFrame")
            if frame is not None:
                size = inst.props.get("Size")
                out.append((path, tuple(round(v, 4) for v in (*frame.p, *frame.r)), (size.x, size.y, size.z) if size else None))
            for child in inst.children:
                walk(child, path)

        for root in roots:
            if root.name != "SmallShops":
                walk(root, "")
        return out

    ids = build.read_asset_ids()
    gone, clear = [], small.clear
    monkeypatch.setattr(small, "clear", lambda m: gone.extend(clear(m)))
    common.reset()
    after = Counter(dump(world.build_world(ids)))
    monkeypatch.setattr(small, "build", lambda m: small.Inst("Folder", "SmallShops"))
    common.reset()
    before = Counter(dump(world.build_world(ids)))
    assert sorted((name, round(x)) for name, x, _ in gone) == sorted(GONE)
    names = {name for name, _ in GONE}
    old, new = list((before - after).elements()), list((after - before).elements())
    sand, was, now = CRAB_SAND
    assert [(p[0], p[2]) for path, p, _ in old if path == sand] == [was] and [(p[0], p[2]) for path, p, _ in new if path == sand] == [now]
    for what, x0, x1 in MOVED:
        left, came = ([row for row in rows if what in row[0].split("/") and abs(row[1][0] - x) < 6] for rows, x in ((old, x0), (new, x1)))
        assert left and sorted(((path, (round(p[0] + x1 - x0, 4), *p[1:]), size) for path, p, size in left), key=str) == sorted(came, key=str), what
        old, new = [row for row in old if row not in left], [row for row in new if row not in came]
    shine, was, now = SHINE
    assert [sorted((round(p[0]), round(p[2])) for path, p, _ in rows if path == shine) for rows in (old, new)] == [was, now]
    lost = [row[0].split("/") for row in old if row[0] not in (sand, shine)]
    assert lost and all(names & set(path) for path in lost), [p for p in lost if not names & set(p)]
    assert [row for row in new if row[0] not in (sand, shine)] == []


# ---------------------------------------------------------------------------------------------------- por dentro

def test_way_in_is_wide(mapa):
    """Da calçada até o caixa, um corredor de 8 studs sem nada entre o joelho e a cabeça."""
    _, _, models, _ = mapa
    for sid in IDS:
        x, s = small.center_x(sid), small.SHOPS[sid]["side"]
        for name, solid, lo, hi in _parts(models[sid]):
            near, far = sorted((s * lo[2], s * hi[2]))
            if solid and lo[1] < 6.5 and hi[1] > small.Y0 + 0.5 and lo[0] < x + 4 and hi[0] > x - 4:
                assert near >= small.EDGE + small.REGISTER_D - 1.6, (sid, name, near, far)


def test_walls_close_the_room(mapa):
    """Fundo, lados e telhado se encostam: só se entra pela porta."""
    _, _, models, _ = mapa
    for sid in IDS:
        b = {n: (lo, hi) for n, solid, lo, hi in _parts(models[sid]) if solid}
        s = small.SHOPS[sid]["side"]
        near = lambda box: min(s * box[0][2], s * box[1][2])  # noqa: E731
        far = lambda box: max(s * box[0][2], s * box[1][2])  # noqa: E731
        for wall in ("WallL", "WallR"):
            assert abs(near(b["BackWall"]) - far(b[wall])) < 1e-6 and near(b[wall]) <= near(b["Pane"]) + 0.2
            assert abs(b[wall][1][1] - b["Roof"][0][1]) < 1e-6
        assert abs(b["Floor"][1][1] - b["BackWall"][0][1]) < 1e-6
        assert near(b["Band"]) < near(b["Roof"]) < far(b["Band"]), "o telhado entra na faixa da frente"


def test_nobody_robs_through_the_wall(mapa):
    """Do lado de fora (a face de fora das paredes, dos vidros e do fundo) não se alcança o E do caixa nem o dos itens."""
    _, _, models, _ = mapa
    reach = _small_number("PromptDistance")
    for sid in IDS:
        spec = small.SHOPS[sid]
        points = [(0.0, small.REGISTER_D)] + [(u, d) for _, u, d in small.SPOTS]
        assert spec["side"] in (1, -1)
        for u, d in points:
            assert small.W / 2 - abs(u) + 0.4 > reach, (sid, u, "pela parede do lado")
            assert small.DEPTH - d + 0.4 > reach, (sid, d, "pelo fundo")
            assert d + 0.15 + 0.4 > reach, (sid, d, "pela vitrine")


def test_room_to_walk_around(mapa):
    """Entre o balcão, os pedestais, os móveis e as paredes cabe um personagem (2,5 studs ou mais), e o E do Épico tem onde ficar."""
    _, _, models, _ = mapa
    for sid in IDS:
        solids = [(n, lo, hi) for n, solid, lo, hi in _parts(models[sid]) if solid and lo[1] < 5 and hi[1] > 1]
        stands = [b for b in solids if b[0] == "Stand"]
        assert len(stands) == 3
        for name, lo, hi in stands:
            for other, lo2, hi2 in solids:
                if (lo2, hi2) == (lo, hi) or other in ("Counter", "CounterTop", "Register"):
                    continue
                gap = math.hypot(max(lo2[0] - hi[0], lo[0] - hi2[0], 0), max(lo2[2] - hi[2], lo[2] - hi2[2], 0))
                assert gap >= 2.5, (sid, name, other, round(gap, 2))


def test_door_faces_the_street(mapa):
    """A polícia corre para 4 studs à frente do Center: a calçada, fora do prédio."""
    _, _, models, _ = mapa
    for sid in IDS:
        s = small.SHOPS[sid]["side"]
        center = _child(_child(models[sid], "FrontDoor"), "Center")
        look = -float(_prop(center, "CFrame").find("R22").text)
        x, _, z = _pos(center)
        assert look == pytest.approx(-s) and world.WALK0 < s * (z + 4 * look) < world.WALK1 and abs(x - small.center_x(sid)) < 0.01
        register = _child(models[sid], "Register")
        assert -float(_prop(register, "CFrame").find("R22").text) == pytest.approx(-s), "o caixa olha a rua"
        assert s * _pos(register)[2] == pytest.approx(_small_number("RegisterZ"))


def test_block_sign_leaves_with_the_blocks(mapa):
    """O nome em blocos sai quando o modelo (que já traz o nome em 3D) entra: senão os dois aparecem, um atrás do outro."""
    _, _, models, _ = mapa
    for sid in small.SHOPS:
        guis = [i for i in _walk(_child(models[sid], "Fachada")) if i.get("class") == "SurfaceGui"]
        assert len(guis) == 1 and _attrs(guis[0]).get("BlockOnly") is True, sid


def test_part_count_per_shop(mapa):
    """Cada lojinha tem no máximo 58 peças, com a base da lâmpada de alarme (o mapa inteiro tem teto, test_part_budget). Eram 46: a sala, o
    balcão e o que se mexe entraram em três âncoras, cada uma com o ponto dela, a versão em blocos e o que colide (seis móveis na Sorveteria
    e no Arcade). E o ponto do nome em inglês (invisível, nomes_ingles.py). As de 27/12 vão até 84: a versão em blocos delas é a que abre
    a loja enquanto o modelo não chega, então o marco, os móveis e os itens têm forma (três a quinze peças redondas), e não um bloco só."""
    _, _, models, _ = mapa
    counts = {sid: sum(1 for p in _walk(models[sid]) if p.get("class") in PART_CLASSES) for sid in IDS}
    assert max(counts[sid] for sid in FIRST) <= 58 and max(counts[sid] for sid in LATER) <= 84, counts


def test_models_follow_the_contract():
    """O modelo do contrato que já está no models.json respeita o máximo de triângulos que a conta por vista supôs."""
    from test_blender_models import rows, seen
    stats = rows()
    names = small.max_triangles()
    assert len(names) == len(IDS) * 7 + sum(len(small.rooms(sid)) for sid in IDS)
    for name, limit in names.items():
        if name in stats:
            assert stats[name]["triangles"] <= limit, (name, stats[name]["triangles"], limit)
            if name in small.letters():  # o nome nas duas línguas no mesmo modelo: a tela mostra uma, e a conta da vista contou com isso
                assert seen(stats[name]) <= limit - small.LETTERS, (name, seen(stats[name]), stats[name].get("languages"))


def test_moving_parts_match_the_models(mapa):
    """As peças que se mexem (o robô acena, a corda gira, o pêndulo balança) usam o ponto e o eixo do models.json, e a âncora leva os
    atributos que o WorldLife lê."""
    from test_blender_models import rows
    stats = rows()
    _, _, models, _ = mapa
    anchors = {_attrs(m).get("Model3D"): _attrs(m) for sid in IDS for m in _walk(models[sid]) if m.get("class") == "Model"}
    for name, (parts, moves) in small.MOVES.items():
        for label, (point, axis) in parts.items():
            assert f"Pivot_{label}" in anchors[name] and f"Axis_{label}" in anchors[name]
            if name in stats:
                back = -1 if name in small.BACKWARDS else 1  # quem gira ao contrário leva o eixo virado
                assert stats[name]["spin_axes"][label] == {"point": list(point), "axis": [back * a for a in axis]}, (name, label)
        for key, value in moves.items():
            assert anchors[name][key] == value and (not isinstance(value, str) or value.split(":")[0] in parts), (name, key)
    for name in small.max_triangles():
        if name in stats:
            moving = set(stats[name].get("spin_axes") or {}) - {"Item"}
            assert moving == set(small.MOVES.get(name, ({},))[0]), (name, moving)


def test_gears_of_the_clock_shop_mesh(mapa):
    """As duas engrenagens da Relojoaria (15 e 10 dentes) giram uma contra a outra, na razão dos dentes, e saem as duas da posição desenhada
    (SpinPhase 0): sem isso o WorldLife põe cada peça num ponto da volta, e um dente atravessaria o outro."""
    _, _, models, _ = mapa
    big, little = (_attrs(_rooms(models["Relojoaria"])[name]) for name in ("VivoRelojoaria", "VivoRelojoaria2"))
    assert big["SpinPhase"] == little["SpinPhase"] == 0
    turns = [float(g["Spin"].split(":")[1]) for g in (big, little)]
    assert min(turns) > 0 and turns[0] * 15 == pytest.approx(turns[1] * 10)
    assert sum(a * b for a, b in zip(small.MOVES["VivoRelojoaria"][0]["Engrenagem"][1], small.MOVES["VivoRelojoaria2"][0]["Engrenagem"][1])) == pytest.approx(-1, abs=1e-3)


# ---------------------------------------------------------------------------------------------------- a sala, o balcão e o que se mexe

QUOTA = dict(Sala=5500, Mesao=1500, Vivo=900)  # triângulos por loja (o Vivo é a soma dos que ela tiver); as de 27/12 têm o limite de cada uma
COUNTER = ((0.0, 1.45, small.REGISTER_D), (8.0, 2.9, 3.0))  # o balcão que colide: centro (u, y, d) e tamanho, os de sempre
TOP = ((0.0, 3.05, small.REGISTER_D), (8.6, 0.3, 3.2))  # e o tampo dele


def _rooms(shop):
    """{nome do modelo: o Model} das âncoras de dentro da lojinha (Sala, Mesao e Vivo)."""
    out = {}
    for m in shop.findall("Item"):
        name = _attrs(m).get("Model3D", "") if m.get("class") == "Model" else ""
        if name.startswith(tuple(QUOTA)):
            out[name] = m
    return out


def _frame(sid, lo, hi):
    """(centro, tamanho) de uma caixa do mundo no frame da loja (u, y, d)."""
    s = small.SHOPS[sid]["side"]
    c = [(a + b) / 2 for a, b in zip(lo, hi)]
    return (s * (c[0] - small.center_x(sid)), c[1] - small.Y0, s * c[2] - small.EDGE), tuple(b - a for a, b in zip(lo, hi))


def _same(box, want):
    return all(abs(a - b) < 1e-6 for got, exp in zip(box, want) for a, b in zip(got, exp))


def test_room_counter_and_mover_have_their_own_anchors(mapa):
    """Cada lojinha tem a Sala, o Mesao e o Vivo, todos com a origem no piso, no meio da parede da frente, olhando a rua. Os dois primeiros
    só aparecem de perto (CullAt) e não têm peça que se mexe; o que se mexe fica no Vivo, que nunca some."""
    _, _, models, _ = mapa
    for sid in IDS:
        s = small.SHOPS[sid]["side"]
        rooms = _rooms(models[sid])
        assert set(rooms) == set(small.rooms(sid)) and {f"{k}{sid}" for k in QUOTA} <= set(rooms), (sid, set(rooms))
        for kind, most in QUOTA.items():
            limits = [t for name, t in small.max_triangles().items() if name.startswith(kind + sid)]
            assert limits and sum(limits) == (most if sid in FIRST else small.SHOPS[sid]["limits"][kind]) <= most, (sid, kind, limits)
        for name, model in rooms.items():
            attrs, ghost = _attrs(model), _child(model, "Anchor")
            assert _pos(ghost) == pytest.approx((small.center_x(sid), small.Y0, s * small.EDGE)), name
            assert float(_prop(ghost, "CFrame").find("R22").text) == pytest.approx(s), name
            moving = {k[6:] for k in attrs if k.startswith("Pivot_")}
            # a vitrine do balcão da Padaria: vidro quase limpo, porque a graça são os bolos lá atrás
            assert attrs["Alpha_Vidro"] == (0.8 if name == "MesaoPadaria" else interiors.GLASS_ALPHA["Vidro"]), name
            assert attrs.get("Alpha_AvisoEn") == (1.0 if name == "SalaRelojoaria" else None), "a plaquinha do cuco aparece numa língua só"
            if name.startswith("Vivo"):
                assert "CullAt" not in attrs and moving and "Spin" in attrs, name
                assert attrs["Spin"].split(":")[0] in moving, name
            else:
                assert attrs["CullAt"] == interiors.CULL_AT and not moving, name


def test_blocks_inside_leave_with_the_model(mapa):
    """Sem o modelo, cada âncora de dentro mostra os blocos dela (o tapete, o tampo, a frente do balcão...); com ele, o Swaps apaga todos
    os que não colidem. Nada fora do lugar: o que colide na Sala encosta numa parede (até 2,6 para dentro) e deixa 3,5 studs livres em volta
    do balcão e dos pedestais; no Mesao, só o tampo de sempre; no Vivo, nada."""
    _, _, models, _ = mapa
    for sid in IDS:
        stands = [(u, d) for _, u, d in small.SPOTS]
        assert len(_rooms(models[sid])) >= len(QUOTA), sid
        for name, model in _rooms(models[sid]).items():
            blocks = [b for b in _parts(model) if b[0] != "Anchor"]
            assert any(n != "Hitbox" for n, *_ in blocks), (name, "sem versão em blocos")
            solids = [(n, *_frame(sid, lo, hi)) for n, solid, lo, hi in blocks if solid]
            if name.startswith("Vivo"):
                assert solids == [], name
            elif name.startswith("Mesao"):
                assert [n for n, *_ in solids] == ["CounterTop"] and _same(solids[0][1:], TOP), solids
            for n, (u, y, d), (w, h, dp) in solids if name.startswith("Sala") else ():
                inside = small.W / 2 - small.T - (abs(u) - w / 2), small.DEPTH - small.T - (d - dp / 2), d + dp / 2 - small.T / 2
                assert min(inside) <= 2.6 + 1e-6, (name, n, inside)
                assert abs(u) + w / 2 <= small.W / 2 - small.T + 0.01 and y + h / 2 <= small.H - small.T + 0.01 and d + dp / 2 <= small.DEPTH - small.T + 0.01
                if y - h / 2 < 6.5:  # da altura da cabeça para baixo
                    gaps = [math.hypot(max(abs(u - a) - w / 2, 0), max(abs(d - b) - dp / 2, 0)) - small.PEDESTAL["d"] / 2 for a, b in stands]
                    gaps.append(math.hypot(max(abs(u) - w / 2 - 4, 0), max(abs(d - small.REGISTER_D) - dp / 2 - 1.5, 0)))
                    assert min(gaps) >= 3.5 - 1e-6, (name, n, gaps)
                    assert abs(u) - w / 2 >= 5.0 or d - dp / 2 > small.REGISTER_D, (name, n, "no corredor da porta")


def test_counter_keeps_its_place_and_its_body(mapa):
    """O balcão de verdade (Counter, direto na loja: o atendente procura por ele) não muda de lugar, de tamanho nem de colisão. Quem se vê é
    o bloco do Mesao, que sai quando o balcão do Blender chega; o Counter fica quase invisível, como a casca das lojas, e segura tiro."""
    _, _, models, _ = mapa
    alpha = float(re.search(r"WallModelAlpha = ([\d.]+)", _config()).group(1))
    for sid in IDS:
        counter = _child(models[sid], "Counter")
        _, solid, lo, hi = next(p for p in _parts(models[sid]) if p[0] == "Counter")
        assert solid and _same(_frame(sid, lo, hi), COUNTER) and float(_prop(counter, "Transparency").text) == pytest.approx(alpha)
        front = next(p for p in _parts(_rooms(models[sid])[f"Mesao{sid}"]) if p[0] == "Front")
        assert not front[1] and _same(_frame(sid, front[2], front[3]), COUNTER), sid
        assert "Rug" not in {_name(i) for i in models[sid].findall("Item")}, "o tapete em blocos sai com a sala"
