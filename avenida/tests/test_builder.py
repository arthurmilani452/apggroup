import base64
import json
import math
import os
import pickle
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "builder"))

import build  # noqa: E402
import shops as shops_mod  # noqa: E402
import bases  # noqa: E402
import boats  # noqa: E402
import carros  # noqa: E402
import cartao  # noqa: E402
import cofrao  # noqa: E402
import porco  # noqa: E402
import common  # noqa: E402
import ground as ground_mod  # noqa: E402
import ruas  # noqa: E402
import placas  # noqa: E402
import letreiros  # noqa: E402
import interiors  # noqa: E402
import small_shops  # noqa: E402
import trampolines  # noqa: E402
import travessas  # noqa: E402
from test_blender_models import seen as seen_triangles  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
# a avenida (Config.Map): de X0 a X0 + 8 zonas de ZL; a barreira fecha a última zona aberta; a rua vai de guia a guia (48) e as lojas começam em 35
X0, ZL, HALF = common.MAP["AvenueStartX"], common.MAP["ZoneLength"], common.MAP["AvenueWidth"] / 2
BARRIER, END = X0 + common.MAP["ActiveZones"] * ZL, X0 + common.MAP["AvenueLength"]
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
CONFIG = os.path.join(SHARED, "Config.luau")


def _value(el):
    """Valor de uma propriedade do XML (float/int/bool/token/Color3 como tupla)."""
    if el.tag == "Color3":
        return tuple(round(float(el.find(c).text) * 255) for c in "RGB")
    if el.tag in ("float", "double"):
        return float(el.text)
    if el.tag in ("int", "token"):
        return int(el.text)
    if el.tag == "bool":
        return el.text == "true"
    return el.text


def lighting_props(path):
    """{nome do item: {propriedade: valor}} para Lighting e seus efeitos."""
    root = ET.parse(path).getroot()
    lighting = next(i for i in root.findall("Item") if i.get("class") == "Lighting")
    result = {}
    for item in [lighting, *lighting.findall("Item")]:
        props = {el.get("name"): _value(el) for el in item.find("Properties")}
        result[props["Name"]] = props
    return result


def test_place_is_written_and_parses(tmp_path):
    out = build.build(str(tmp_path / "a.rbxlx"))
    root = ET.parse(out).getroot()
    assert root.tag == "roblox"
    classes = {i.get("class") for i in root.findall("Item")}
    assert {"Lighting", "Workspace", "ReplicatedStorage", "ServerScriptService", "StarterPlayer", "Players"} <= classes


def test_lighting_matches_gdd_13_2(tmp_path):
    props = lighting_props(build.build(str(tmp_path / "a.rbxlx")))
    lt = props["Lighting"]
    assert lt["Technology"] == 4 and lt["Brightness"] == 3 and lt["ClockTime"] == 14.5
    assert lt["Ambient"] == (110, 120, 145) and lt["OutdoorAmbient"] == (150, 160, 190)
    assert lt["ShadowSoftness"] == 0.5
    at = props["Atmosphere"]
    assert (at["Density"], at["Offset"], at["Glare"], at["Haze"]) == (0.32, 0, 0.3, 1)
    bl = props["Bloom"]
    assert (bl["Intensity"], bl["Size"], bl["Threshold"]) == (0.8, 40, 1.6)
    sr = props["SunRays"]
    assert (sr["Intensity"], sr["Spread"]) == (0.05, 0.6)
    cc = props["ColorCorrection"]
    assert (cc["Contrast"], cc["Saturation"], cc["Brightness"]) == (0.2, 0.25, 0.02)
    assert cc["TintColor"] == (248, 244, 255)


def test_players_and_folders(tmp_path):
    root = ET.parse(build.build(str(tmp_path / "a.rbxlx"))).getroot()
    players = next(i for i in root.findall("Item") if i.get("class") == "Players")
    assert players.find("Properties/bool[@name='CharacterAutoLoads']").text == "false"
    rs = next(i for i in root.findall("Item") if i.get("class") == "ReplicatedStorage")
    names = {i.find("Properties/string[@name='Name']").text for i in rs.findall("Item")}
    assert {"Shared", "Models3D", "VFX"} <= names


# ---------------------------------------------------------------- mapa

def _name(item):
    return item.find("Properties/string[@name='Name']").text


def _kids(item):
    return {_name(i): i for i in item.findall("Item")}


def _attrs(item):
    """Atributos de uma instância (AttributesSerialize) como dict."""
    el = item.find("Properties/BinaryString[@name='AttributesSerialize']")
    if el is None:
        return {}
    data = base64.b64decode(el.text)
    n = struct.unpack_from("<I", data, 0)[0]
    pos, out = 4, {}
    for _ in range(n):
        kl = struct.unpack_from("<I", data, pos)[0]
        key = data[pos + 4:pos + 4 + kl].decode()
        pos += 4 + kl
        kind = data[pos]
        pos += 1
        if kind == 0x03:
            out[key] = bool(data[pos])
            pos += 1
        elif kind == 0x06:
            out[key] = struct.unpack_from("<d", data, pos)[0]
            pos += 8
        elif kind == 0x0F:  # Color3: três float32 de 0 a 1
            out[key] = tuple(round(c * 255) for c in struct.unpack_from("<fff", data, pos))
            pos += 12
        elif kind == 0x11:  # Vector3: três float32
            out[key] = struct.unpack_from("<fff", data, pos)
            pos += 12
        else:
            vl = struct.unpack_from("<I", data, pos)[0]
            out[key] = data[pos + 4:pos + 4 + vl].decode()
            pos += 4 + vl
    return out


def _prop(item, name):
    el = item.find(f"Properties/*[@name='{name}']")
    return None if el is None else el


def _pos(item):
    cf = _prop(item, "CFrame")
    return tuple(float(cf.find(c).text) for c in "XYZ")


def _size(item):
    sz = _prop(item, "size")
    return tuple(float(sz.find(c).text) for c in "XYZ")


def _color(item):
    return int(_prop(item, "Color3uint8").text)


_BUILT = {}
# o que a montagem deixa na memória e os testes consultam depois: sai e volta junto com o arquivo
_LISTS = (("common", "ANCHORS"), ("common", "BOXES"), ("lawn", "PIECES"), ("lawn", "REPLACED"))


def save_map(path):
    """Monta a avenida em path e guarda ao lado (path + ".listas") o que a montagem deixou na memória: a rodada inteira usa os dois. É a
    avenida inteira, com a versão em blocos de cada âncora (whole): é ela que os testes comparam com o modelo. O arquivo do jogo é esta menos
    os blocos que o enxuga.py tira (test_estica.py), e a conta de peças do lugar é feita nele (test_part_budget)."""
    build.build(path, whole=True)
    with open(path + ".listas", "wb") as f:
        pickle.dump([list(getattr(sys.modules[module], name)) for module, name in _LISTS], f)


def _workspace(tmp_path):
    """O Workspace do lugar montado, lido de novo a cada chamada (cada teste mexe na cópia dele), com as listas do gerador como a montagem as
    deixou. Montar leva uns 8 s de processador e sai sempre igual, então só a primeira chamada de cada processo monta (ou lê o AVENIDA_MAPA,
    que a rodada inteira monta uma vez no começo, com save_map). Quem troca uma função ou um número do gerador (monkeypatch) chama o
    build.build direto, nunca esta."""
    if not _BUILT:
        path = os.environ.get("AVENIDA_MAPA")
        if not path:
            path = str(tmp_path / "m.rbxlx")
            save_map(path)
        with open(path + ".listas", "rb") as f:
            _BUILT["lists"] = pickle.load(f)
        with open(path, "rb") as f:
            _BUILT["place"] = f.read()
    for (module, name), kept in zip(_LISTS, _BUILT["lists"]):
        getattr(sys.modules[module], name)[:] = kept
    root = ET.fromstring(_BUILT["place"])
    return next(i for i in root.findall("Item") if i.get("class") == "Workspace")


def _walk(item):
    yield item
    for child in item.findall("Item"):
        yield from _walk(child)


def test_plots_layout(tmp_path):
    ws = _kids(_workspace(tmp_path))
    plots = _kids(ws["Plots"])
    assert sorted(plots) == [f"Plot{i}" for i in range(1, 8)]
    for i in range(1, 8):
        plot = plots[f"Plot{i}"]
        kids = _kids(plot)
        assert {"Ground", "Bounds", "Anchors"} <= set(kids)
        attrs = _attrs(plot)
        ang = 90 + 30 * (i - 1)
        assert attrs["Index"] == i and attrs["AngleDeg"] == ang
        gx, gy, gz = _pos(kids["Ground"])
        assert abs(math.hypot(gx, gz) - 160) <= 0.5
        assert abs(math.degrees(math.atan2(gz, gx)) % 360 - ang) < 0.5
        assert sorted(_size(kids["Ground"])[::2]) == [60, 70]
        assert _size(kids["Bounds"])[1] == 40
        bounds = kids["Bounds"]
        assert _prop(bounds, "Transparency").text == "1"
        assert _prop(bounds, "CanCollide").text == "false"
        anchors = _kids(kids["Anchors"])
        assert {"House", "Door", "Vault", "Farm", "Gate", "Sign", "Spawn"} <= set(anchors)
        # a frente (Gate) olha a praça: o portão está mais perto da origem que a casa
        ax, _, az = _pos(kids["Anchors"])
        def world(att):
            cf = _prop(att, "CFrame")
            lx, ly, lz = (float(cf.find(c).text) for c in "XYZ")
            r = [float(cf.find(f"R{k // 3}{k % 3}").text) for k in range(9)]
            anc = kids["Anchors"]
            acf = _prop(anc, "CFrame")
            ar = [float(acf.find(f"R{k // 3}{k % 3}").text) for k in range(9)]
            return (ax + ar[0] * lx + ar[2] * lz, az + ar[6] * lx + ar[8] * lz)
        gate, house = world(anchors["Gate"]), world(anchors["House"])
        assert math.hypot(*gate) < math.hypot(*house)


def test_plaza_and_spawn(tmp_path):
    ws = _kids(_workspace(tmp_path))
    mp = _kids(ws["Map"])
    assert {"Plaza", "Spawn", "JunkShop"} <= set(mp)
    plaza = mp["Plaza"]
    assert _attrs(plaza)["SafeZone"] is True
    assert _prop(plaza, "CanCollide").text == "false" and _prop(plaza, "Transparency").text == "1"
    assert mp["Spawn"].get("class") == "SpawnLocation"
    junk = next(i for i in _walk(mp["JunkShop"]) if i.get("class") == "Attachment" and _name(i) == "PromptPoint")
    assert junk is not None


def test_avenue_and_zones(tmp_path):
    ws = _kids(_workspace(tmp_path))
    # a pista em peças Avenue lado a lado (Task 21: a da Cidade Neon é molhada), da boca ao fim da zona 8
    pieces = sorted((p for p in ws["Map"].findall("Item") if _name(p) == "Avenue"), key=lambda p: _pos(p)[0])
    spans = [(_pos(p)[0] - _size(p)[0] / 2, _pos(p)[0] + _size(p)[0] / 2) for p in pieces]
    assert (X0, ZL, HALF, END) == (45, 240, 24, 1965)
    assert spans[0][0] == X0 and spans[-1][1] == END and all(a[1] == b[0] for a, b in zip(spans, spans[1:])), spans
    for avenue in pieces:
        _, _, az = _pos(avenue)
        _, _, sz = _size(avenue)
        assert sz == 2 * (HALF - 1) and az == 0  # o asfalto para na sarjeta, 1 antes da guia de cada lado
    zones = _kids(ws["Zones"])
    assert sorted(zones) == [f"Zone{i}" for i in range(1, 9)]
    for n in range(1, 9):
        z = zones[f"Zone{n}"]
        x, _, zz = _pos(z)
        sx, sy, sz = _size(z)
        assert (sx, sy, sz) == (ZL, 60, 2 * EDGE_WALLS["Side"])  # Task 32: de muro a muro em Z (Config.Terrain.Edge.Side)
        assert x - sx / 2 == X0 + ZL * (n - 1) and x + sx / 2 == X0 + ZL * n
        assert _attrs(z)["Zone"] == n
        assert _prop(z, "Transparency").text == "1"
        for flag in ("CanCollide", "CanTouch", "CanQuery"):
            assert _prop(z, flag).text == "false"


def test_barrier_and_soon_signs(tmp_path):
    ws = _kids(_workspace(tmp_path))
    barrier = _kids(ws["Map"])["Barrier"]
    bx, by, bz = _pos(barrier)
    sx, sy, sz = _size(barrier)
    assert bx == BARRIER == X0 + 6 * ZL and sy >= 12 and sz >= 240 and sx >= 1  # (a zona 6 abriu com o Banco Cofrão)
    assert _prop(barrier, "CanCollide") is None  # sólida (padrão)
    soon = [i for i in _walk(ws["Map"]) if i.get("class") == "TextLabel" and _attrs(i).get("TextKey") == "SOON"]
    assert len(soon) >= 3
    assert all(_prop(i, "Text").text == "EM BREVE" for i in soon)


GUARDS = {"Pastelaria": ("Pasteleiro", 1), "Quiosque": ("SalvaVidas", 1), "Posto": ("Posto", 2),
          "Eletronicos": ("Eletronicos", 3), "Joalheria": ("Joalheria", 3)}


def test_shops(tmp_path):
    shops = _kids(_kids(_workspace(tmp_path))["Shops"])
    assert sorted(shops) == sorted(GUARDS)
    for sid, (kind, count) in GUARDS.items():
        shop = shops[sid]
        kids = _kids(shop)
        assert {"Register", "GuardPosts", "BackDoor", "Alarm"} <= set(kids)
        assert _attrs(shop)["ShopId"] == sid and _attrs(shop)["Zone"] == common.SHOPS[sid][0]
        assert _attrs(kids["Register"])["ShopId"] == sid
        rx, _, rz = _pos(kids["Register"])
        assert rx == X0 + common.SHOPS[sid][1] and abs(rz) > HALF
        posts = list(kids["GuardPosts"].findall("Item"))
        assert sorted(_name(p) for p in posts) == [f"Post{i}" for i in range(1, count + 1)]
        for p in posts:
            assert _attrs(p)["Kind"] == kind
            assert _prop(p, "Transparency").text == "1" and _prop(p, "CanCollide").text == "false"
        assert any(i.get("class") == "PointLight" for i in _walk(kids["Alarm"]))
    assert len(_kids(shops["Eletronicos"])["Cameras"].findall("Item")) == 3
    assert len(_kids(shops["Joalheria"])["Lasers"].findall("Item")) == 4


# Task 16c: o chão de cada loja (largura, profundidade) e a d do caixa. 4/3 da Task 6 (o maior que cabe na zona); o
# Quiosque só fica mais largo (o mar começa logo atrás dele, test_quiosque_grows_along_the_avenue)
SHOP_FLOORS = dict(Pastelaria=(88, 72, 28), Quiosque=(88, 54, 21), Posto=(88, 72, 28), Eletronicos=(88, 72, 28),
                   Joalheria=(88, 72, 28))


def test_shops_are_bigger(tmp_path):
    """Fase 3, Task 6 (1,5 vez) e Task 16c (mais S2, o maior que cabe): piso 88 x 72 (o Quiosque, 88 x 54), paredes de 18,
    vão da porta de 16, o caixa na d de hoje vezes S2."""
    for sid, k in shops_mod.S2.items():
        assert 1.3 <= k <= 1.5 or (sid == "Quiosque" and k == 1), (sid, k)
    for sid, shop in _kids(_kids(_workspace(tmp_path))["Shops"]).items():
        w, d, reg_d = SHOP_FLOORS[sid]
        assert shops_mod.size(sid) == (w, d), sid
        kids = {_name(i): i for i in shop.findall("Item")}
        kids.update(_shell(shop))  # Task 17: a casca fica no Model Shell (a âncora da fachada)
        floor = kids["Floor"]
        sx, _, sz = _size(floor)
        assert abs(sx - w) < 1e-6 and abs(sz - (d - 0.1)) < 1e-6, (sid, sx, sz)  # a folga de 0,1 de hoje
        assert abs(_size(kids["BackWall"])[1] - 18) < 1e-6 and abs(_size(kids["FrontL"])[1] - 18) < 1e-6
        xc = _pos(kids["Register"])[0]
        left, right = _pos(kids["FrontL"])[0] + _size(kids["FrontL"])[0] / 2, _pos(kids["FrontR"])[0] - _size(kids["FrontR"])[0] / 2
        assert abs((right - left) - 16) < 1e-6, (sid, right - left)
        s = shops_mod.SIDE[sid]
        assert shops_mod.EDGE == HALF + 11 and abs(abs(_pos(kids["Register"])[2]) - (shops_mod.EDGE + reg_d)) < 1e-6 and (_pos(kids["Register"])[2] > 0) == (s > 0)
        assert abs(_pos(kids["Register"])[0] - xc) < 1e-6
        assert shops_mod.footprint(sid)[3] == d + 4


def test_quiosque_grows_along_the_avenue():
    """O Quiosque cresce só ao longo da avenida: tem a largura das outras lojas, cabe na reserva da zona dele (4 studs antes
    dos pilares dos arcos) e o fundo, com a faixa de mistura do terreno (BLEND), não chega ao mar da Praia (|z| = Shore; a
    água não muda): 1,3 vez mais fundo, ele ficaria em cima da água."""
    width, depth = shops_mod.size("Quiosque")
    assert (width, depth) == (shops_mod.size("Pastelaria")[0], 54), (width, depth)
    zone, zl, x0 = common.SHOPS["Quiosque"][0], common.MAP["ZoneLength"], common.MAP["AvenueStartX"]
    cx, _, w, _ = shops_mod.footprint("Quiosque")
    assert x0 + (zone - 1) * zl + 4 <= cx - w / 2 and cx + w / 2 <= x0 + zone * zl - 4, (cx - w / 2, cx + w / 2)
    back = shops_mod.EDGE + depth + BLEND
    assert back <= common.TERRAIN["Shore"] < shops_mod.EDGE + 1.3 * depth + BLEND, back


def _flat_tree(inst, skip=()):
    """Cada peça e Model de inst (menos os filhos chamados em skip), em ordem: caminho, classe, propriedades e atributos."""
    def val(v):
        if isinstance(v, dict) or hasattr(v, "__dict__"):
            return tuple((k, val(x)) for k, x in sorted((v if isinstance(v, dict) else vars(v)).items()))
        if isinstance(v, (tuple, list)):
            return tuple(val(x) for x in v)
        return round(v, 6) if isinstance(v, float) else v

    out = []

    def visit(i, path):
        out.append((path, i.cls, val(i.props), val(i.attributes)))
        for c in i.children:
            if c.name not in skip:
                visit(c, f"{path}/{c.name}")

    visit(inst, inst.name)
    return out


# as partes que sorteiam (Task 16c, common.reseed) e o que um sorteio a mais nelas pode mudar: (módulo, função, só quando
# este argumento vem, o que muda). "o que muda" é o nome de um filho do Map, um caminho Plots/... ou Shops/..., ou "fio" para
# as que põem peças direto no Map (a faixa de filhos que a função pôs)
SEED_PARTS = [("BIOMES", 1, None, "Zone1Decor"), ("BIOMES", 8, None, "Zone8Decor"), ("world", "build_bases_decor", None, "fio"),
              ("world", "build_edges", None, "fio"), ("skyline", "build_skyline", None, "Skyline"),
              ("world", "build_plot", 1, "Plots/Plot1"), ("shops", "build_shop", "Pastelaria", "Shops/Pastelaria")]


@pytest.mark.parametrize("part", SEED_PARTS, ids=lambda p: f"{p[1]}" if p[2] is None else f"{p[1]}-{p[2]}")
def test_each_part_draws_from_its_own_seed(monkeypatch, part):
    """Sementes por parte (Task 16c, common.reseed): um sorteio a mais no começo de uma parte (uma zona, a última inclusive,
    a decoração das bases, os muros, o horizonte, um terreno, uma loja) muda só essa parte. O resto do mapa (as outras
    zonas, os muros, o horizonte, as bases, os terrenos e as lojas) sai igual: as mesmas peças, nos mesmos lugares, com as
    mesmas âncoras."""
    import skyline
    import world
    kind, name, only, changes = part
    mod = dict(world=world, skyline=skyline, shops=shops_mod).get(kind)
    orig = world.BIOMES[name] if kind == "BIOMES" else getattr(mod, name)

    def build(extra):
        spans = []

        def wrapped(*args):
            if extra and (only is None or only in args):
                common.RNG.random()
            holder = args[0] if changes == "fio" else None
            n0 = len(holder.children) if holder else 0
            out = orig(*args)
            if holder:
                spans.append((n0, len(holder.children)))
            return out

        if kind == "BIOMES":
            monkeypatch.setitem(world.BIOMES, name, wrapped)
        else:
            monkeypatch.setattr(mod, name, wrapped)
        common.reset()
        out = world.build_world({})
        monkeypatch.undo()
        return out, spans

    def flat(folders, spans):
        rows, varied = [], []
        for top in folders:
            for k, c in enumerate(top.children):
                path = f"{top.name}/{c.name}"
                hit = (top.name == "Map" and any(a <= k < b for a, b in spans)) or changes in (c.name, path)
                (varied if hit else rows).append(_flat_tree(c))
        return rows, varied

    normal, shifted = build(False), build(True)
    assert [f.name for f in normal[0]] == [f.name for f in shifted[0]] == ["Map", "Plots", "Zones", "Shops", "BigHeists", "SmallShops", "Police", "Trem"]
    rows0, varied0 = flat(*normal)
    rows1, varied1 = flat(*shifted)
    assert varied0 and varied1 and varied0 != varied1, part  # a parte foi achada e o sorteio a mais mudou ela
    assert len(rows0) == len(rows1), (part, len(rows0), len(rows1))
    for a, b in zip(rows0, rows1):
        assert a == b, (part, a[0][0])


def test_shops_fit_their_zones(tmp_path):
    """Task 16c: a pegada de cada loja (shops.footprint, com o totem do Posto) fica dentro da zona dela e fora da reserva
    dos pilares dos arcos (4 studs de cada lado da divisa), nenhuma peça da loja encosta num arco, e o S2 é o maior que
    cabe: a loja mais apertada encosta na reserva."""
    ws = _workspace(tmp_path)
    zl, x0 = common.MAP["ZoneLength"], common.MAP["AvenueStartX"]
    slack = []
    for sid, (zone, _) in common.SHOPS.items():
        cx, _, w, _ = shops_mod.footprint(sid)
        lo, hi = x0 + (zone - 1) * zl + 4, x0 + zone * zl - 4
        slack.append(min(cx - w / 2 - lo, hi - (cx + w / 2)))
        assert slack[-1] >= -1e-6, (sid, cx - w / 2, cx + w / 2, lo, hi)
    assert min(slack) < 0.5, slack  # com S2 maior, alguma loja passaria da reserva
    def visible(p):
        tr = _prop(p, "Transparency")
        return tr is None or float(tr.text) < 1

    arches = [(_name(p), _corners(p)) for m in _walk(_kids(ws)["Map"])
              if m.get("class") == "Model" and _name(m).startswith("ZoneArch") for p in _parts(m) if visible(p)]
    assert arches
    for sid, shop in _kids(_kids(ws)["Shops"]).items():
        for p in _parts(shop):
            if not visible(p):
                continue
            pts = _corners(p)
            for name, qs in arches:
                apart = any(max(a[i] for a in pts) <= min(b[i] for b in qs) + 1e-3 or
                            max(b[i] for b in qs) <= min(a[i] for a in pts) + 1e-3 for i in range(3))
                assert apart, (sid, _name(p), name)


ROOMS = ("SalesFloor", "DisplayArea", "BackRoom")


def _shop_frame(shop):
    """(xc, s) da loja: o x do caixa e o lado da avenida."""
    reg = _pos(_kids(shop)["Register"])
    return reg[0], (1 if reg[2] > 0 else -1)


def _local_box(shop, part):
    """(u0, u1, y0, y1, d0, d1) da peça em coordenadas da loja (u em X a partir do caixa, d a partir da frente)."""
    xc, s = _shop_frame(shop)
    pts = _corners(part)
    xs, ys, ds = [q[0] - xc for q in pts], [q[1] for q in pts], [s * q[2] - shops_mod.EDGE for q in pts]
    return min(xs), max(xs), min(ys), max(ys), min(ds), max(ds)


def test_shop_rooms(tmp_path):
    """Task 16c: por dentro, três ambientes (peças fantasmas na pasta Rooms), da frente para o fundo: o salão com o caixa,
    as vitrines (o espaço livre da Task 18) e a sala dos fundos, com a porta dos fundos. Entre as vitrines e os fundos, a
    divisória (Partition, colide) vai de parede a parede e do chão ao teto, com um só vão de pelo menos 8 studs."""
    for sid, shop in _kids(_kids(_workspace(tmp_path))["Shops"]).items():
        (w, d), wall = shops_mod.size(sid), shops_mod.scale(sid)
        inner_u = w / 2 - wall
        kids = _kids(shop)
        rooms = _kids(kids["Rooms"])
        assert tuple(rooms) == ROOMS, (sid, list(rooms))
        boxes = []
        for name in ROOMS:
            p = rooms[name]
            assert _prop(p, "Transparency").text == "1" and not _flag(p, "CanCollide") and not _flag(p, "CanQuery"), (sid, name)
            b = _local_box(shop, p)
            assert abs(b[0] + inner_u) < 1e-6 and abs(b[1] - inner_u) < 1e-6, (sid, name, b)  # de parede a parede
            assert abs(b[3] - b[2] - shops_mod.H) < 1e-6, (sid, name, b)
            boxes.append(b)
        sales, display, back = boxes
        assert abs(sales[4] - wall) < 1e-6 and abs(back[5] - (d - wall)) < 1e-6, sid
        assert sales[5] <= display[4] + 1e-6 and display[5] < back[4], sid
        for name, b, least in (("SalesFloor", sales, 20), ("DisplayArea", display, 10), ("BackRoom", back, 12)):
            assert b[5] - b[4] >= least, (sid, name, b[5] - b[4])
        reg = _local_box(shop, kids["Register"])
        assert sales[4] < reg[4] and reg[5] < sales[5], (sid, reg)
        door = _local_box(shop, kids["BackDoor"])
        assert back[0] < door[0] and door[1] < back[1] and door[4] >= back[5], (sid, door)
        # a divisória: preenche o espaço entre as vitrines e os fundos, menos um vão
        walls = [p for p in kids["Shell"].findall("Item") if _name(p) == "Partition"]
        assert len(walls) == 2, sid
        spans = []
        for p in walls:
            b = _local_box(shop, p)
            assert _flag(p, "CanCollide"), sid
            assert abs(b[4] - display[5]) < 1e-6 and abs(b[5] - back[4]) < 1e-6, (sid, b)
            assert abs(b[2] - shops_mod.FLOOR_TOP) < 1e-6 and abs(b[3] - (shops_mod.FLOOR_TOP + shops_mod.H)) < 1e-6, (sid, b)
            spans.append((b[0], b[1]))
        (a0, a1), (b0, b1) = sorted(spans)
        assert abs(a0 + inner_u) < 1e-6 and abs(b1 - inner_u) < 1e-6, (sid, spans)
        assert b0 - a1 >= 8 - 1e-6, (sid, "vão", b0 - a1)


def _check_shop_reachable(shop, sid, extra=()):
    """Andando de dentro da porta da frente, com a largura de um segurança (Config.GuardAI.AgentRadius = 2), dá para
    chegar ao alcance do caixa (10 studs), às vitrines e à sala dos fundos pelo vão, e ao ponto onde nasce o reforço (4
    studs da porta dos fundos na direção do caixa); e sobra chão livre nas vitrines e nos fundos. extra: mais caixas
    (u0, u1, y0, y1, d0, d1) que colidem (as folhas da porta da frente abertas, Task 19)."""
    radius, step = 2.0, 0.5
    kids = _kids(shop)
    solid = []
    for b in [_local_box(shop, p) for p in _parts(shop) if _flag(p, "CanCollide")] + list(extra):
        if b[3] <= shops_mod.FLOOR_TOP + 0.6 or b[2] >= shops_mod.FLOOR_TOP + 5.2:  # fora da altura do corpo
            continue
        solid.append(b)
    (w, depth), wall = shops_mod.size(sid), shops_mod.scale(sid)
    inner = w / 2 - wall
    nu, nd = int(2 * inner / step), int((depth - wall) / step)

    def cell_free(i, j):
        u, d = -inner + (i + 0.5) * step, (j + 0.5) * step
        return all(u + radius <= b[0] or u - radius >= b[1] or d + radius <= b[4] or d - radius >= b[5] for b in solid) \
            and abs(u) + radius <= inner and wall + radius <= d

    free = {(i, j) for i in range(nu) for j in range(nd) if cell_free(i, j)}
    start = (nu // 2, int((wall + radius + 0.5) / step))
    assert start in free, sid
    seen, todo = {start}, [start]
    while todo:
        i, j = todo.pop()
        for n in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if n in free and n not in seen:
                seen.add(n)
                todo.append(n)
    pts = [(-inner + (i + 0.5) * step, (j + 0.5) * step) for i, j in seen]
    reg = _local_box(shop, kids["Register"])
    ru, rd = (reg[0] + reg[1]) / 2, (reg[4] + reg[5]) / 2
    assert any(math.hypot(u - ru, d - rd) <= 10 for u, d in pts), (sid, "caixa")
    door = _local_box(shop, kids["BackDoor"])
    du, dd = (door[0] + door[1]) / 2, (door[4] + door[5]) / 2
    n = math.hypot(ru - du, rd - dd)
    su, sd = du + 4 * (ru - du) / n, dd + 4 * (rd - dd) / n
    assert any(math.hypot(u - su, d - sd) <= 1.0 for u, d in pts), (sid, "reforço", round(su, 1), round(sd, 1))
    rooms = _kids(kids["Rooms"])
    for name, least in (("DisplayArea", 300), ("BackRoom", 200)):
        b = _local_box(shop, rooms[name])
        area = sum(step * step for u, d in pts if b[4] <= d <= b[5])
        assert area >= least, (sid, name, area)


def test_shop_rooms_are_reachable(tmp_path):
    """Task 16c: andando de dentro da porta da frente, com a largura de um segurança (Config.GuardAI.AgentRadius = 2), dá
    para chegar ao alcance do caixa (10 studs), às vitrines e à sala dos fundos pelo vão, e ao ponto onde nasce o reforço
    (4 studs da porta dos fundos na direção do caixa); e sobra chão livre nas vitrines e nos fundos para a Task 18."""
    for sid, shop in _kids(_kids(_workspace(tmp_path))["Shops"]).items():
        _check_shop_reachable(shop, sid)


# ---------------------------------------------------------------- fachadas das lojas (fase 3, Task 17)

# as peças da casca que continuam colidindo (o Swaps só as deixa quase invisíveis): as paredes, o piso, o telhado, a
# divisória, as vitrines, as faixas da base e as faixas de neon de dentro dos Eletrônicos
SHELL_SOLID = {"Floor", "BackWall", "WallL", "WallR", "FrontL", "FrontR", "FrontLOuter", "FrontROuter", "SillL", "SillR",
               "HeadL", "HeadR", "Lintel", "Window0", "Window1", "Skirt0", "Skirt1", "Roof", "Partition", "NeonBand",
               "NeonBandL", "NeonBandR"}
# o que é do jogo: fica direto na loja, fora da Shell
SHOP_GAMEPLAY = ("Register", "RegisterScreen", "Counter", "Pendant", "GuardPosts", "BackDoor", "Alarm", "Rooms")
# os enfeites de fora que eram sólidos (o totem do Posto, as colunas da Joalheria): uma Hitbox do tamanho de cada um
SOLID_DECOR = dict(Posto=2, Joalheria=2)


def _shell(shop):
    """As filhas do Model Shell (a casca) de uma loja, pelo nome (a Partition aparece uma vez só)."""
    return _kids(_kids(shop)["Shell"])


def test_shop_shell_anchor(tmp_path):
    """Task 17: a casca de cada loja (paredes, piso, telhado, divisória, vitrines, faixas, toldos e enfeites de fora) fica
    no Model Shell, a âncora Fachada<ShopId>: no frame da âncora do interior (Task 9), na escala 1 (o modelo vem no tamanho
    da Task 16c) e com o vidro transparente. As peças da estrutura continuam colidindo e visíveis na versão em blocos (o
    Swaps só as esconde); enfeite não colide (o que era sólido ganha uma Hitbox do mesmo tamanho); nada de jogo (caixa,
    balcão, postos, câmeras, lasers, porta dos fundos, alarme, ambientes) fica dentro dela."""
    ws = _workspace(tmp_path)
    anchors = {}
    for name, pos, ry, scale in common.ANCHORS:
        anchors.setdefault(name, []).append((tuple(pos), ry, scale))
    for sid, shop in _kids(_kids(ws)["Shops"]).items():
        kids = _kids(shop)
        shell = kids["Shell"]
        attrs = _attrs(shell)
        assert shell.get("class") == "Model" and attrs.get("Model3D") == f"Fachada{sid}", sid
        assert "Model3DScale" not in attrs, sid
        assert attrs.get("Alpha_Vidro") == pytest.approx(0.55), sid
        s, xc = shops_mod.SIDE[sid], shops_mod.center_x(sid)
        assert anchors[f"Fachada{sid}"] == [((xc, shops_mod.FLOOR_TOP, s * shops_mod.EDGE), 0 if s > 0 else 180, 1.0)], sid
        here, interior = _box(_shell(shop)["Anchor"]), _box(_kids(kids[f"Dentro{sid}"])["Anchor"])
        assert here[0] == pytest.approx(interior[0]) and here[1] == pytest.approx(interior[1]), sid  # o frame do interior
        names = {_name(p) for p in _walk(shell)}
        assert {"Floor", "BackWall", "WallL", "WallR", "FrontL", "FrontR", "Lintel", "Roof", "Window0", "Window1",
                "Partition"} <= names, sid
        assert not names & {*SHOP_GAMEPLAY, "Cameras", "Lasers", "Camera1", "Laser1", "Lens1"}, sid
        assert set(SHOP_GAMEPLAY) <= set(kids) and not set(kids) & SHELL_SOLID, sid  # mudaram de lugar, sem cópia
        decor, hits = [], []
        for p in _parts(shell):
            name, alpha = _name(p), _prop(p, "Transparency")
            alpha = float(alpha.text) if alpha is not None else 0.0
            if name == "Anchor":
                continue
            if name == "Hitbox":
                assert _flag(p, "CanCollide") and not _flag(p, "CanTouch") and _flag(p, "CanQuery") and alpha == 1, sid
                hits.append(p)
            elif name in SHELL_SOLID:
                assert _flag(p, "CanCollide") and alpha < 1, (sid, name)
            else:
                assert not _flag(p, "CanCollide") and not _flag(p, "CanTouch") and not _flag(p, "CanQuery"), (sid, name)
                decor.append(p)
        assert len(decor) >= 5, sid
        assert len(hits) == SOLID_DECOR.get(sid, 0), (sid, len(hits))
        for h in hits:  # cada Hitbox no lugar e do tamanho de um enfeite que era sólido
            assert any(_pos(p) == pytest.approx(_pos(h)) and sorted(_size(p)) == pytest.approx(sorted(_size(h))) for p in decor), sid


def test_every_loot_spot_has_its_item(tmp_path):
    """Task 18b: no lugar montado, todo LootSpot (a pasta LootSpots de cada loja) tem em cima o item dele, um só, da loja
    certa: o LootItem da pasta LootItems com o mesmo Slot, a âncora do modelo "Item" + Item (um modelo do Blender da lista
    do dono, interiors.ITEMS, desta loja e da raridade do lugar), com a peça Anchor no ponto do LootSpot; o item não
    colide (sem Hitbox: quem colide é o pedestal) e gira (Spin)."""
    import interiors

    ws = _workspace(tmp_path)
    stats = json.load(open(os.path.join(HERE, "..", "art", "blender", "out", "models.json"), encoding="utf-8"))
    built = {row["name"] for row in stats}
    seen = 0
    for sid, shop in _kids(_kids(ws)["Shops"]).items():
        kids = _kids(shop)
        spots = [p for p in kids["LootSpots"].findall("Item")]
        items = [m for m in kids["LootItems"].findall("Item")]
        assert spots and len(items) == len(spots), (sid, len(spots), len(items))
        by_slot = {}
        for m in items:
            by_slot.setdefault(_attrs(m)["Slot"], []).append(m)
        for spot in spots:
            a = _attrs(spot)
            assert a["ShopId"] == sid, (sid, a)
            mine = by_slot.get(a["Slot"], [])
            assert len(mine) == 1, (sid, a["Slot"], len(mine))
            m = mine[0]
            ma = _attrs(m)
            name = ma["Model3D"]
            assert m.get("class") == "Model" and name == "Item" + a["Item"] and ma["Item"] == a["Item"], (sid, ma)
            spec = interiors.ITEMS[a["Item"]]
            assert spec["shop"] == sid and spec["rarity"] == a["Rarity"] == ma["Rarity"], (sid, a, spec)
            assert name in built, f"{name} não está no models.json (rode o build_all.py Itens)"
            assert _pos(_kids(m)["Anchor"]) == pytest.approx(_pos(spot)), (sid, a)
            assert "Hitbox" not in _kids(m) and not any(_flag(p, "CanCollide") for p in _parts(m)), (sid, name)
            assert ma.get("Spin") == interiors.item_spin_attribute(), (sid, ma)
            seen += 1
    assert seen == 26


def test_no_coplanar_overlaps(tmp_path):
    build.build(str(tmp_path / "m.rbxlx"))
    checked, skipped = common.overlap_stats(common.BOXES)
    # o piso impede o teste de ir encolhendo sem ninguém ver: conferidas menos 5% (Task 20: 4280; Task 21, com o chão
    # virando terreno e os lagos de terreno: 4237 conferidas, piso 4025; Task 25, segunda passada de beleza: 4614, piso 4383;
    # fase 3 Task 4, com as árvores cortadas para no máximo 80: 4214 conferidas, piso 4000)
    assert checked >= 4000, (checked, skipped)
    assert set(skipped) <= {"invisible", "round", "wedge"}, skipped  # nenhuma peça girada fica de fora
    assert skipped.get("wedge", 0) <= 20, skipped  # as cunhas do frontão e da porta do Banco Cofrão e da torre de gravata: a face inclinada não é a da caixa
    assert common.check_overlaps(common.BOXES) == []


def test_check_overlaps_detects_zfighting():
    common.BOXES.clear()
    a = ("A", (0, 0, 0), (4, 1, 4), 0.0, None)
    b = ("B", (1, 0, 0), (4, 1, 4), 0.0, None)  # mesmo topo e fundo, áreas cruzadas
    assert common.check_overlaps([a, b]) != []
    c = ("C", (1.05, 0.05, 0.05), (4, 1, 4), 0.0, None)  # afastada 0,05 em todos os planos: ok
    assert common.check_overlaps([a, c]) == []
    d = ("D", (0, 0, 0), (1, 1, 4), 90.0, None)  # girada 90 graus: vira 4 x 1, topo coplanar com A
    assert common.check_overlaps([a, d]) != []
    e = ("E", (0, 0, 0), (4, 1, 4), 0.0, "invisible")  # ignorada (invisível)
    assert common.check_overlaps([a, e]) == []


def test_check_overlaps_covers_any_yaw():
    a = ("A", (10, 0, 10), (6, 1, 4), 30.0, None)
    b = ("B", (10, 0, 10), (6, 1, 4), 30.0, None)  # mesmo giro, caixa idêntica: faces coincidem
    assert common.check_overlaps([a, b]) != []
    c = ("C", (10, 0.05, 10), (6, 1, 4), 30.0, None)  # 0,05 acima: só o lado coincide (mesmo plano em Z)
    assert any("Y" not in p.split("face ")[1][0] for p in common.check_overlaps([a, c]))
    d = ("D", (11, 0, 10), (3, 1, 3), 75.0, None)  # outro giro, mesmo topo e fundo, áreas cruzadas
    assert any("giros" in p for p in common.check_overlaps([a, d]))
    e = ("E", (40, 0, 10), (3, 1, 3), 75.0, None)  # outro giro mas longe
    assert common.check_overlaps([a, e]) == []


def test_edge_walls_and_barrier_collide(tmp_path):
    mp = _kids(_kids(_workspace(tmp_path))["Map"])
    edges = ("EdgeN", "EdgeN2", "EdgeS", "EdgeS2", "EdgeW", "EdgeE")
    for name in (*edges, "Barrier"):
        assert _prop(mp[name], "CanCollide") is None, name  # CanCollide padrão (true)
    for name in edges:
        assert _size(mp[name])[1] >= 30, name
        assert _prop(mp[name], "Transparency").text == "1"
    # os do norte e do sul vão de canto a canto sem vão, em pedaços que cabem no Roblox (uma peça vai só até 2.048 studs)
    for side in ("EdgeN", "EdgeS"):
        a, b = ((_pos(mp[n])[0] - _size(mp[n])[0] / 2, _pos(mp[n])[0] + _size(mp[n])[0] / 2) for n in (side, side + "2"))
        assert a[0] <= _pos(mp["EdgeW"])[0] and a[1] == b[0] and b[1] >= _pos(mp["EdgeE"])[0], (side, a, b)


def test_no_part_longer_than_roblox_allows(tmp_path):
    """Uma peça do Roblox vai só até 2.048 studs em cada eixo: a que passa encolhe sozinha ao carregar e abre um vão (no muro, no chão)."""
    bad = [(_name(p), _size(p)) for p in _parts(_workspace(tmp_path)) if max(_size(p)) > 2048]
    assert bad == [], bad


def test_leaf_tones_vary(tmp_path):
    """Copas, arbustos e cercas vivas (LeafyGrass) com tons variados em ±6% (o chão de grama agora é terreno)."""
    ws = _workspace(tmp_path)
    leaves = [_color(i) for i in _walk(ws) if i.get("class") == "Part" and _prop(i, "Material") is not None
              and _prop(i, "Material").text == "1284"]
    assert len(leaves) > 50
    same = sum(1 for a, b in zip(leaves, leaves[1:]) if a == b)
    assert same / len(leaves) < 0.05
    assert len(set(leaves)) > 20


PART_CLASSES = ("Part", "SpawnLocation", "WedgePart", "CornerWedgePart", "Seat", "TrussPart")


def test_part_budget(tmp_path):
    root = ET.parse(build.build(str(tmp_path / "m.rbxlx"))).getroot()  # o lugar de verdade, já enxuto (enxuga.py)
    ws = next(i for i in root.findall("Item") if i.get("class") == "Workspace")
    parts = [i for i in _walk(ws) if i.get("class") in PART_CLASSES]
    # Task 20: 5.496 peças; Task 21 tira o chão de peças (agora é terreno): 5.181; Task 25 (segunda passada de beleza:
    # vida na calçada, carros, marcos das zonas, copas em vários volumes) sobe o teto para 7.000
    # Fase 3 (Task 8): âncoras e Hitboxes dos carros e objetos de rua; o teto passa a 10.000
    assert len(parts) <= 10000, len(parts)


# ---------------------------------------------------------------- caminhos livres, postes, arcos e horizonte (Task 20)

def _box(item):
    """(pos, eixos locais no mundo, meio-tamanho) de uma peça."""
    cf = _prop(item, "CFrame")
    p = [float(cf.find(c).text) for c in "XYZ"]
    r = [float(cf.find(f"R{k // 3}{k % 3}").text) for k in range(9)]
    axes = [(r[0 + j], r[3 + j], r[6 + j]) for j in range(3)]  # colunas da matriz = eixos locais X, Y, Z
    half = [s / 2 for s in _size(item)]
    return p, axes, half


def _corners(item):
    p, axes, half = _box(item)
    out = []
    for a in (-1, 1):
        for b in (-1, 1):
            for c in (-1, 1):
                out.append(tuple(p[i] + a * half[0] * axes[0][i] + b * half[1] * axes[1][i] + c * half[2] * axes[2][i] for i in range(3)))
    return out


def _flag(item, name, default=True):
    el = _prop(item, name)
    return default if el is None else el.text == "true"


def _parts(item):
    return [i for i in _walk(item) if i.get("class") in PART_CLASSES]


def _blocking(ws):
    """Peças que colidem e ficam acima do chão (topo acima de 0,5 stud): as que podem travar alguém."""
    out = []
    for p in _parts(ws):
        if not _flag(p, "CanCollide"):
            continue
        pts = _corners(p)
        if max(q[1] for q in pts) > 0.5:
            out.append((p, pts))
    return out


def _hits_rect(item, pts, center, axes, half):
    """Teste de eixos separadores no plano XZ entre a peça e um retângulo (centro, 2 eixos, meio-tamanho)."""
    _, local, _ = _box(item)
    test_axes = list(axes)
    for ax in local:
        if abs(ax[1]) < 0.5:  # eixo local deitado: lado da pegada da peça
            n = math.hypot(ax[0], ax[2])
            test_axes.append((ax[0] / n, ax[2] / n))
    rect = [(center[0] + a * half[0] * axes[0][0] + b * half[1] * axes[1][0], center[1] + a * half[0] * axes[0][1] + b * half[1] * axes[1][1])
            for a in (-1, 1) for b in (-1, 1)]
    for ax in test_axes:
        d1 = [q[0] * ax[0] + q[2] * ax[1] for q in pts]
        d2 = [q[0] * ax[0] + q[1] * ax[1] for q in rect]
        if min(max(d1), max(d2)) - max(min(d1), min(d2)) <= 1e-3:
            return False
    return True


def test_road_and_base_paths_are_clear(tmp_path):
    ws = _workspace(tmp_path)
    barrier = _pos(_kids(_kids(ws)["Map"])["Barrier"])[0]
    # só as Hitboxes das viaturas paradas rente ao meio-fio (parte C, Task 3); o resto da pasta Police segue a regra da pista
    police = {id(p) for car in _kids(ws)["Police"].findall("Item") if _name(car).startswith("Viatura_")
              for p in _parts(car) if _name(p) == "Hitbox"}
    blocking = [(p, pts) for p, pts in _blocking(ws) if id(p) not in police]
    bad = []
    # pista: de guia a guia, da boca até a barreira
    x0, x1 = X0, barrier - 1.5
    for p, pts in blocking:
        if _hits_rect(p, pts, ((x0 + x1) / 2, 0), ((1, 0), (0, 1)), ((x1 - x0) / 2, HALF)):
            bad.append(("pista", _name(p), round(_pos(p)[0], 1)))
    # a viatura fica rente ao meio-fio: o meio da pista (|z| < 14, mais da metade dela) continua livre para quem anda de ponta a ponta
    for p, pts in _blocking(ws):
        if id(p) in police and _hits_rect(p, pts, ((x0 + x1) / 2, 0), ((1, 0), (0, 1)), ((x1 - x0) / 2, 14)):
            bad.append(("pista (viatura)", _name(p), round(_pos(p)[0], 1)))
    # caminho da praça (raio 45) até a frente de cada terreno (raio 125), 8 de largura + 1 de folga de cada lado
    r0, r1 = common.MAP["PlazaRadius"], common.MAP["PlotRadius"] - common.MAP["PlotDepth"] / 2
    for ang in common.MAP["PlotAngles"]:
        th = math.radians(ang)
        c, s = math.cos(th), math.sin(th)
        mid = (r0 + r1) / 2
        for p, pts in blocking:
            if _hits_rect(p, pts, (mid * c, mid * s), ((c, s), (-s, c)), ((r1 - r0) / 2, 5)):
                bad.append((f"caminho {ang}", _name(p)))
    assert bad == [], bad[:20]


def _lamps(ws):
    """(x, z, modelo) de cada StreetLamp, pela coluna (Pole)."""
    out = []
    for m in _walk(ws):
        if m.get("class") == "Model" and _name(m) == "StreetLamp":
            pole = _kids(m)["Pole"]
            x, _, z = _pos(pole)
            out.append((x, z, m))
    return out


def test_avenue_lamp_every_40_studs(tmp_path):
    """Um poste a cada 40 studs de cada lado (com 2 de folga nas esquinas). O vão vai até 60 onde não cabe um poste: na boca de uma travessa, na
    frente de uma lojinha (o poste riscava o nome dela para quem vem da praça: world.FOR_THE_NAMES) e na boca da praça do Banco."""
    ws = _workspace(tmp_path)
    barrier = _pos(_kids(_kids(ws)["Map"])["Barrier"])[0]
    lamps = [l for l in _lamps(ws) if X0 <= l[0] <= barrier and travessas.WALK0 < abs(l[1]) < travessas.SPLIT]
    zone4 = (X0 + 3 * ZL, X0 + 4 * ZL)
    for side in (-1, 1):
        xs = sorted(l[0] for l in lamps if l[1] * side > 0)
        assert xs, side
        assert xs[0] - X0 <= 40 and barrier - xs[-1] <= 40, (side, xs[0], xs[-1])
        free = [x for x, _ in travessas.mouths()] + [small_shops.center_x(sid) for sid, q in small_shops.SHOPS.items() if q["side"] == side]
        free += [sum(travessas.BANK["gate"]) / 2] if side == travessas.BANK["side"] else []
        for a, b in zip(xs, xs[1:]):
            assert b - a <= (60 if any(a < x < b for x in free) else 42), (side, a, b)
    for x, z, m in lamps:
        assert any(i.get("class") == "PointLight" for i in _walk(m)), (x, z)
        pole = _kids(m)["Pole"]
        assert any(_name(h) == "Hitbox" and _flag(h, "CanCollide") for h in _parts(m)), (x, z)  # poste bloqueia (a Hitbox)
        if zone4[0] < x < zone4[1]:
            assert _prop(pole, "Material").text == "1088", (x, z)  # na Cidade Neon o poste é de metal escuro: só a lâmpada brilha (LV4, o dono pediu menos brilho)


def test_zone_entrance_arches(tmp_path):
    mp = _kids(_kids(_workspace(tmp_path))["Map"])
    for n in range(1, common.MAP["ActiveZones"] + 1):
        arch = mp[f"ZoneArch{n}"]
        assert _attrs(arch)["Zone"] == n
        x0 = X0 + ZL * (n - 1)
        labels = [i for i in _walk(arch) if i.get("class") == "TextLabel"]
        assert any(_prop(i, "Text").text.startswith(f"{n} ·") for i in labels), n
        parts = _parts(arch)
        over = [p for p in parts if min(q[2] for q in _corners(p)) < -10 and max(q[2] for q in _corners(p)) > 10]
        assert over, n  # alguma peça atravessa a pista por cima
        for p in over:
            pts = _corners(p)
            assert x0 - 5 <= sum(q[0] for q in pts) / 8 <= x0 + 15, (n, _name(p))
            assert min(q[1] for q in pts) >= 12, (n, _name(p))  # passa por cima de todo mundo
            assert not _flag(p, "CanCollide"), (n, _name(p))
        pillars = [p for p in parts if _flag(p, "CanCollide")]
        assert len(pillars) >= 2 and all(min(abs(q[2]) for q in _corners(p)) > HALF + 9 for p in pillars), n  # fora da rua e da faixa de andar da calçada


def test_skyline_beyond_edge_walls(tmp_path):
    mp = _kids(_kids(_workspace(tmp_path))["Map"])
    parts = _parts(mp["Skyline"])
    assert len(parts) >= 150, len(parts)
    sides = set()
    tallest = 0
    for p in parts:
        pts = _corners(p)
        xs, zs = [q[0] for q in pts], [q[2] for q in pts]
        side, west, east = EDGE_WALLS["Side"], EDGE_WALLS["West"], EDGE_WALLS["East"]
        outside = max(zs) <= -side or min(zs) >= side or max(xs) <= west or min(xs) >= east
        assert outside, (_name(p), round(min(xs)), round(max(xs)), round(min(zs)), round(max(zs)))
        assert not _flag(p, "CanCollide") and not _flag(p, "CastShadow"), _name(p)
        sides |= {s for s, ok in (("N", max(zs) <= -side), ("S", min(zs) >= side), ("W", max(xs) <= west), ("E", min(xs) >= east)) if ok}
        tallest = max(tallest, max(q[1] for q in pts))
    assert sides == {"N", "S", "W", "E"}, sides
    assert tallest >= 150, tallest


def test_decor_flags(tmp_path):
    """No mapa, prop pequeno não colide nem faz sombra; o que não colide também não é tocado nem consultado."""
    mp = _kids(_workspace(tmp_path))["Map"]
    bad = []
    for p in _parts(mp):
        if p.get("class") == "SpawnLocation" or _prop(p, "Transparency") is not None and _prop(p, "Transparency").text == "1":
            continue
        if max(_size(p)) < 3 and (_flag(p, "CanCollide") or _flag(p, "CastShadow")):
            bad.append(("pequeno", _name(p)))
        if not _flag(p, "CanCollide") and (_flag(p, "CanTouch") or _flag(p, "CanQuery")):
            bad.append(("toque/consulta", _name(p)))
    assert bad == [], (len(bad), bad[:15])


# ---------------------------------------------------------------- sincronia com Config.luau

def _config():
    return open(CONFIG, encoding="utf-8").read()


def test_map_matches_config():
    text = _config()
    block = re.search(r"Config\.Map = \{(.*?)\n\}", text, re.S).group(1)
    for key, value in common.MAP.items():
        m = re.search(rf"\b{key} = (\{{[^}}]*\}}|\d+)", block)
        assert m, key
        want = [int(n) for n in re.findall(r"\d+", m.group(1))]
        got = value if isinstance(value, list) else [value]
        assert got == want, key


def test_shops_match_config():
    text = _config()
    block = re.search(r"Config\.Shops = \{(.*?)\n\}", text, re.S).group(1)
    found = {m[0]: (int(m[1]), int(m[2])) for m in re.findall(r"(\w+) = \{\s*Zone = (\d+), Start = (\d+)", block)}
    for sid, pair in common.SHOPS.items():
        assert found[sid] == pair, sid
    # lado da pista de cada loja (o terreno põe chão sem grama animada embaixo da loja)
    import shops
    sides = {m[0]: int(m[1]) for m in re.findall(r"(\w+) = \{\s*Zone = \d+, Start = \d+, Side = (-?\d+)", block)}
    assert sides == shops.SIDE


def test_zone_colors_match_config():
    text = _config()
    block = re.search(r"Config\.Zones = \{(.*?)\n\}", text, re.S).group(1)
    rows = re.findall(r"Colors = \{(.*?)\}, Light", block)
    assert len(rows) == 8
    for n, row in enumerate(rows, 1):
        triples = [tuple(int(v) for v in t) for t in re.findall(r"\{ *(\d+), *(\d+), *(\d+) *\}", row + "}")]
        assert triples == common.ZONE_COLORS[n], n


# ---------------------------------------------------------------- chão de terreno (Task 21)

GONE = {"BaseGround", "WestFloor", "Floor", "Seabed", "Sea", "Foam", "Wave", "Patch", "Dune", "PondRim", "Pond", "PondBed"}


def test_ground_is_terrain(tmp_path):
    """O chão de peças virou terreno: sem BaseGround, WestFloor, pisos de zona, mar de vidro nem manchas."""
    root = ET.parse(build.build(str(tmp_path / "t.rbxlx"))).getroot()
    ws = next(i for i in root.findall("Item") if i.get("class") == "Workspace")
    names = {_name(p) for p in _parts(_kids(ws)["Map"])}  # (o piso das lojas, em Shops, também se chama Floor)
    assert not (names & GONE), names & GONE
    terrain = next(i for i in ws.findall("Item") if i.get("class") == "Terrain")
    # sem grama animada no arquivo do lugar: o cliente fica com o valor do arquivo (o TerrainBuilder só muda no servidor),
    # e a grama alta furava o chão em xadrez (pedido do dono em 17/12: "tira a grama")
    assert _prop(terrain, "Decoration").text == "false"
    assert re.search(r"\bDecoration = false\b", _config()), "Config.Terrain.Decoration tem de ficar false também"
    assert any(i.get("class") == "Clouds" for i in terrain.findall("Item"))
    # o Ground de cada base continua (mesmo retângulo), mas não aparece nem colide: embaixo dele está o terreno
    for plot in _kids(_kids(ws)["Plots"]).values():
        ground = _kids(plot)["Ground"]
        assert _prop(ground, "Transparency").text == "1"
        assert _prop(ground, "CanCollide").text == "false"
    # chão reserva (modo de edição e terreno com erro): embaixo do terreno e do chão de fora, sem sombra, marcado EditOnly
    # (uma pasta com pedaços lado a lado: uma peça do Roblox vai só até 2.048 studs, e o chão tem 2.304)
    fb = _kids(_kids(ws)["Map"])["FallbackGround"]
    assert fb.get("class") == "Folder" and _attrs(fb)["EditOnly"] is True
    at, x1, half = common.TERRAIN["Extent"]
    pieces = sorted(_parts(fb), key=lambda p: _pos(p)[0])
    for p in pieces:
        top = _pos(p)[1] + _size(p)[1] / 2
        assert top == common.TERRAIN["FallbackTop"] and top < common.TERRAIN["Top"] - 0.3, top
        assert _prop(p, "CastShadow").text == "false"
        assert _pos(p)[0] - _size(p)[0] / 2 == at and _size(p)[0] <= 2048 and _size(p)[2] == 2 * half and _pos(p)[2] == 0
        at += _size(p)[0]
    assert at == x1
    # o servidor monta o terreno antes de qualquer jogador nascer (logo depois do Analytics)
    sss = next(i for i in root.findall("Item") if i.get("class") == "ServerScriptService")
    main = next(i for i in _walk(sss) if i.get("class") == "Script" and _name(i) == "Main")
    source = _prop(main, "Source").text
    order = re.search(r"local SYSTEMS: \{ string \} = \{([^}]*)\}", source).group(1)
    systems = re.findall(r'"(\w+)"', order)
    assert systems.index("TerrainBuilder") == systems.index("Analytics") + 1, systems


def test_terrain_matches_config():
    text = _config()
    block = re.search(r"Config\.Terrain = \{(.*?)\n\}", text, re.S).group(1)
    t = common.TERRAIN
    assert float(re.search(r"\bTop = (-?[\d.]+)", block).group(1)) == t["Top"]
    beach = re.search(r"Beach = \{([^}]*)\}", block).group(1)
    for key, name in (("WaterTop", "WaterTop"), ("Shore", "Shore"), ("Far", "Far")):
        assert float(re.search(rf"\b{name} = (-?[\d.]+)", beach).group(1)) == t[key], key
    ponds = [tuple(int(v) for v in m) for m in re.findall(r"\{ X = (-?\d+), Z = (-?\d+), SizeX = (\d+), SizeZ = (\d+) \}", block)]
    assert ponds == [tuple(p) for p in t["Ponds"]]
    ext = re.search(r"Extent = \{ West = (-?\d+), East = (-?\d+), Side = (\d+) \}", block)
    assert tuple(int(v) for v in ext.groups()) == t["Extent"]
    assert re.search(r'Fallback = "FallbackGround"', block)
    # o pé dos props (FLOOR) fica 0,1 enterrado no terreno (nada flutua) e as camadas finas (OVERLAY) 0,1 acima dele
    import decor
    assert abs(decor.FLOOR + 0.1 - t["Top"]) < 1e-9
    assert abs(decor.OVERLAY - 0.1 - t["Top"]) < 1e-9


def _flat_faces(item):
    """Alturas das faces viradas para cima de uma peça visível (bloco, cunha pelo fundo, cilindro pela ponta)."""
    cf = _prop(item, "CFrame")
    y = float(cf.find("Y").text)
    r = [float(cf.find(f"R{k // 3}{k % 3}").text) for k in range(9)]
    size = _size(item)
    shape = _prop(item, "shape")
    shape = 1 if shape is None else int(shape.text)
    out = []
    for j in range(3):
        if abs(abs(r[3 + j]) - 1) < 1e-4:  # o eixo local j está em pé
            if shape == 0 or (shape == 2 and j != 0):
                continue  # bola, ou cilindro deitado: sem face plana em cima
            out.append(y + size[j] / 2)
    return out


def test_no_part_face_on_terrain_top(tmp_path):
    """Nenhuma face de cima de peça visível no plano do topo do terreno (cintilaria com o chão)."""
    ws = _workspace(tmp_path)
    top = common.TERRAIN["Top"]
    bad = []
    for p in _parts(ws):
        tr = _prop(p, "Transparency")
        if tr is not None and float(tr.text) >= 1:
            continue
        if any(abs(f - top) < 0.03 for f in _flat_faces(p)):
            bad.append((_name(p), [round(v, 2) for v in _pos(p)]))
    assert bad == [], bad[:10]


def _lune():
    return shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)


def terrain_columns(tmp_path):
    """O plano do terreno visto de cima (pelo TerrainPlan, no Lune): {(ix, iz): (topo, material, água)} e o tamanho da coluna."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    out = tmp_path / "terrain.json"
    script = os.path.join(HERE, "..", "tools", "preview", "terrain.luau")
    subprocess.run([lune, "run", script, CONFIG, os.path.join(SHARED, "TerrainPlan.luau"), str(out)], check=True, capture_output=True)
    data = json.loads(out.read_text())
    mats = data["materials"]
    cols = {(c[0], c[1]): (c[2], mats[c[3] - 1] if c[3] else None, c[4]) for c in data["cells"]}
    return cols, data["cell"]


FLAT = {"Walk", "HousePad", "FarmPad", "StageRim", "PlazaPath", "PathBorder", "Avenue", "Apron", "Curb", "Sidewalk", "PlazaFloor",
        "PlazaInner", "PlazaRing", "PlazaCenter", "PlazaBay", "Spawn", "Floor"}
# o Roblox mistura o material da borda numa faixa de ~2 studs (medido num servidor: Config.Terrain.Under.Blend)
BLEND = 2


def test_flat_floors_sit_on_terrain_without_grass(tmp_path):
    """Pisos lisos (pista, calçada, praça, caminhos, pisos das bases) em cima de terreno sem grama animada
    (Grass) e sem água: a grama atravessaria o piso. Confere cada coluna de 4 studs embaixo de cada piso, com a
    faixa de mistura de material (BLEND) em volta, e que o terreno fica abaixo do piso."""
    cols, cell = terrain_columns(tmp_path)
    ws = _workspace(tmp_path)
    bad = []
    seen = 0
    for p in _parts(ws):
        if _name(p) not in FLAT:
            continue
        seen += 1
        pos, axes, half = _box(p)
        shape = _prop(p, "shape")
        if shape is not None and int(shape.text) == 2:  # cilindro em pé (praça): círculo de raio = metade do diâmetro
            radius = half[1] + BLEND
            pts = [(pos[0] + radius * math.cos(a / 16 * math.pi), pos[2] + radius * math.sin(a / 16 * math.pi)) for a in range(32)]
            pts += [(pos[0] + u, pos[2] + w) for u in range(-int(radius), int(radius) + 1, 2) for w in range(-int(radius), int(radius) + 1, 2)
                    if u * u + w * w <= radius * radius]
        else:
            # pontos no retângulo do chão da peça (eixos locais deitados), de 1 em 1 stud, bordas incluídas
            flat = [j for j in range(3) if abs(axes[j][1]) < 0.5]
            (a, b) = flat
            ha, hb = half[a] + BLEND, half[b] + BLEND
            na, nb = max(1, math.ceil(ha * 2)), max(1, math.ceil(hb * 2))
            pts = []
            for i in range(na + 1):
                for k in range(nb + 1):
                    u = -ha + 2 * ha * i / na
                    w = -hb + 2 * hb * k / nb
                    pts.append((pos[0] + u * axes[a][0] + w * axes[b][0], pos[2] + u * axes[a][2] + w * axes[b][2]))
        for x, z in pts:
            col = cols.get((math.floor(x / cell), math.floor(z / cell)))
            if col is None or col[0] is False or col[1] == "Grass" or col[2] is not False or col[0] > common.TERRAIN["Top"] + 1e-6:
                bad.append((_name(p), round(x, 1), round(z, 1), col))
                break
    assert seen > 150, seen
    assert bad == [], bad[:10]


def test_terrain_engine_check_script_compiles(tmp_path):
    """O script do avenida/tools/smoke/terrain_check.py (Config + TerrainPlan + TerrainBuilder de verdade, para rodar
    num servidor do Roblox) compila como Luau. O check em si precisa da Open Cloud: rode à mão depois de mexer no terreno."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import terrain_check
    script = terrain_check.build_script()
    assert "TerrainBuilder.Init()" in script and "SurfaceLift" in script
    (tmp_path / "check.luau").write_text(script)
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "check.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]
    assert len(terrain_check.probes()) >= 60


def test_terrain_seam_tolerance_is_half_a_voxel():
    """A divisa de zona do terrain_check vale meio voxel para cada lado da grade (o motor pinta voxels inteiros): as medidas
    reais do x=245 (grade em 244; areia a partir de 242 numa linha e de 246 em outra) passam, e 3 studs de erro não."""
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import terrain_check
    assert terrain_check.VOXEL == 4
    assert terrain_check.seam_ok(242, 245) and terrain_check.seam_ok(246, 245)  # medido no Roblox
    assert terrain_check.seam_ok(446, 445) and terrain_check.seam_ok(444, 445)
    assert not terrain_check.seam_ok(241, 245) and not terrain_check.seam_ok(248, 245) and not terrain_check.seam_ok(None, 245)


def test_game_check_hitbox_families_from_the_committed_place():
    """O game_check lê do .rbxlx gerado quais famílias de âncora colidem (todas as âncoras do nome têm Hitbox): lista vazia deixaria
    a conferência das Hitbox passar sem olhar nada."""
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import game_check
    fam = set(game_check.hitbox_families())
    assert len(fam) >= 30, len(fam)
    assert {"CarroSeda", "Trampolim", "Banco"} <= fam, sorted(fam)[:20]
    assert not fam & {"Cone", "Cavalete"}, "cones e cavaletes não colidiam"
    assert game_check.HITBOX_FAMILY_COUNT == len(fam)


def test_game_check_swap_rows_offline():
    """As linhas "trocas" do game_check com resultados falsos da sessão (sem Open Cloud): resultado ausente e lugar sem âncoras
    falham cada um com a sua mensagem; a linha info conta só as âncoras sem ID em Config.Models, não as que têm ID e não
    chegaram (essas já falham na linha do Models.Init, com a contagem certa mesmo com mais de 6 faltando)."""
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import game_check

    def run(sw, families=68):
        rows, infos = [], []
        game_check.swap_rows(sw, families, lambda ok, text: rows.append((ok, text)), infos.append)
        return rows, infos

    def good(**over):
        sw = {"anchors": 940, "expected": 938, "sent": 938, "swapped": 938, "unswapped": [], "missing": [], "missingCount": 0,
              "noId": 2, "badClone": [], "badSolid": [], "hitboxes": 596, "models": 104, "noHitbox": [], "families": 278,
              "leftover": 0, "blocks": 2578, "meshes": 7914, "partsBefore": 9625, "partsAfter": 11144}
        sw.update(over)
        return sw

    for missing in (None, {}, []):  # o bloco 5z não rodou (Luau devolve [] para tabela vazia)
        rows, infos = run(missing)
        assert len(rows) == 1 and not rows[0][0] and "não devolveu o resultado" in rows[0][1] and not infos
    rows, infos = run(good(anchors=0, expected=0, sent=0, swapped=0, noId=0, families=0))
    assert len(rows) == 1 and not rows[0][0] and "nenhuma âncora" in rows[0][1] and "não devolveu" not in rows[0][1]

    rows, infos = run(good())
    assert len(rows) == 5 and all(ok for ok, _ in rows), rows
    # bloco escondido sem função que ficou no mapa (o Swaps tinha que apagar) falha sozinho
    rows, _ = run(good(leftover=3))
    assert [text for ok, text in rows if not ok] == [text for _, text in rows if "(3)" in text] and len(rows) == 5, rows
    assert sum(not ok for ok, _ in rows) == 1, rows
    rows, infos = run(good())
    assert infos == ["trocas: 2 âncoras com nome sem ID em Config.Models (nem modelo em Models3D) ficam em blocos, de propósito"]

    # 8 âncoras com ID não chegaram (a lista para em 6): falha com 930 de 938, e a info não conta essas 8
    rows, infos = run(good(sent=930, swapped=930, missing=["Banco"] * 6, missingCount=8))
    assert not rows[0][0] and "930 de 938" in rows[0][1] and all(ok for ok, _ in rows[1:]), rows
    assert infos and infos[0].startswith("trocas: 2 âncoras")
    rows, infos = run(good(noId=0))
    assert not infos

    # conferências sem nada para olhar falham
    assert not run(good(expected=0))[0][0][0]
    assert not run(good(sent=0, swapped=0))[0][1][0]
    assert not run(good(families=0))[0][3][0]
    assert not run(good(), families=0)[0][3][0]
    # cada falha de verdade
    assert not run(good(swapped=937, unswapped=["Workspace.Map.Banco (Banco)"]))[0][1][0]
    assert not run(good(badClone=["x"]))[0][2][0] and not run(good(badSolid=["y"]))[0][2][0]
    assert not run(good(noHitbox=["z"]))[0][3][0]


def test_police_check_rows_offline():
    """As linhas do police_check com resultados falsos da sessão (sem Open Cloud): um resultado bom passa tudo, e cada campo
    quebrado derruba a sua linha (e só ela), inclusive as linhas de decisão."""
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import police_check

    def good():
        return {"base": {"ok": True, "err": False}, "inits": [{"name": "Police", "ok": True, "err": False}], "downTime": 20, "giveUp": 15,
                "logs": [], "r": {
                    "want": 7, "total": 7, "zones": {"2": 1, "3": 2, "4": 2, "5": 2}, "perZone": {"2": 1, "3": 2, "4": 2, "5": 2}, "unsafe": 0, "bad": 0,
                    "hasOfficer": True, "spot": True, "err": False, "gave": 3, "wantGave": 3, "carrying": True,
                    "chasing": True, "chased": True, "walkTo": 0, "walkSpeed": 27, "wantSpeed": 27,
                    "knocked": True, "stamina": 0,
                    "after": {"carrying": False, "attr": 0, "floor": 0, "note": "POLICE_RECOVERED",
                              "log": {"ev": "policia_recuperou", "v": 300}},
                    "released": True, "plazaPre": True, "plazaGaveUp": True, "plazaChased": True, "backPost": 0,
                    "tutorialIgnored": True, "tutorialControl": True,
                    "preVanish": True, "vanished": True, "rechased": True, "removed": True,
                    "cdSwung": True, "cdStill": True, "cdToTarget": 0, "cdToSelf": 4, "cdSpeed": 27,
                    "hitPre": True, "hitGaveUp": True, "hitSecs": 16.1,
                    "swapPre": True, "swapTo": 0, "swapFirst": 60,
                    "mirrorZone": 3, "laneChase": True, "laneZ": 19.5, "homeZ": 19.5,
                    "staleChased": True, "staleCleared": True,
                    "fellBack": True, "flungBack": True, "lostFree": True, "rebuilt": True, "rebuiltAtPost": True, "rebuiltTotal": 7,
                    "officerKnocked": True, "officerBack": [9.1], "backWalks": [True, True, 0, 7.3],
                    "officerWake": True, "downSeconds": 20.1, "atPost": 10, "healthBack": True, "free": True}}

    def failing(mutate):
        res = good()
        mutate(res)
        lines, bad = police_check.check(res)
        return [l for l in lines if l.startswith("FALHOU")], bad

    lines, bad = police_check.check(good())
    assert bad == 0 and len(lines) == 21 and all(l.startswith("ok") for l in lines), lines
    cases = {  # campo quebrado -> trecho do texto da única linha que tem de falhar
        "chasing": ("chasing", False, "é perseguido"), "chased": ("chased", False, "é perseguido"),
        "walkTo": ("walkTo", 20, "é perseguido"), "walkSpeed": ("walkSpeed", 7.5, "é perseguido"),
        "knocked": ("knocked", False, "bate e nocauteia"), "stamina": ("stamina", 5, "bate e nocauteia"),
        "released": ("released", False, "deixa de ser perseguido"),
        "plazaPre": ("plazaPre", False, "na praça"), "plazaGaveUp": ("plazaGaveUp", False, "na praça"),
        "plazaChased": ("plazaChased", False, "na praça"), "backPost": ("backPost", 9, "na praça"),
        "tutorialIgnored": ("tutorialIgnored", False, "tutorial"), "tutorialControl": ("tutorialControl", False, "tutorial"),
        "preVanish": ("preVanish", False, "alvo que some"), "vanished": ("vanished", False, "alvo que some"),
        "rechased": ("rechased", False, "alvo que some"), "removed": ("removed", False, "alvo que some"),
        "nunca levanta": ("officerBack", None, "senta tonto"), "levanta tarde": ("officerBack", [18], "senta tonto"), "levanta na hora": ("officerBack", [1], "senta tonto"),
        "volta preso": ("backWalks", [False, True, 0, 7.3], "senta tonto"), "volta brigando": ("backWalks", [True, False, 0, 7.3], "senta tonto"),
        "volta para outro lugar": ("backWalks", [True, True, 9, 7.3], "senta tonto"), "volta parado": ("backWalks", [True, True, 0, 0], "senta tonto"),
        "officerWake": ("officerWake", False, "vale de novo em DownTime"), "downSeconds": ("downSeconds", 5, "vale de novo em DownTime"),
        "atPost": ("atPost", 16, "vale de novo em DownTime"), "healthBack": ("healthBack", False, "vale de novo em DownTime"),
        "cdSwung": ("cdSwung", False, "na espera do próximo"), "cdStill": ("cdStill", False, "na espera do próximo"),
        "cdToTarget": ("cdToTarget", 4, "na espera do próximo"), "cdToSelf": ("cdToSelf", 0, "na espera do próximo"),
        "cdSpeed": ("cdSpeed", 7.5, "na espera do próximo"),
        "hitGaveUp": ("hitGaveUp", False, "não renovam a paciência"), "hitSecs": ("hitSecs", 30, "não renovam a paciência"),
        "swapTo": ("swapTo", 40, "troca o alvo"), "swapFirst": ("swapFirst", 2, "troca o alvo"),
        "laneZ": ("laneZ", -19.5, "pista de casa"), "laneChase": ("laneChase", False, "pista de casa"),
        "staleCleared": ("staleCleared", False, "Chased velho"), "staleChased": ("staleChased", False, "Chased velho"),
        "fellBack": ("fellBack", False, "policial perdido"), "flungBack": ("flungBack", False, "policial perdido"),
        "rebuilt": ("rebuilt", False, "policial perdido"), "rebuiltTotal": ("rebuiltTotal", 6, "policial perdido"),
        "total": ("total", 6, "7 policiais"), "unsafe": ("unsafe", 1, "nenhum nasce"),
    }
    for name, (key, value, text) in cases.items():
        rows, bad = failing(lambda res, key=key, value=value: res["r"].__setitem__(key, value))
        assert bad == 1 and text in rows[0], (name, rows)
    rows, bad = failing(lambda res: res["r"]["zones"].__setitem__("1", 1))
    assert bad == 1 and "7 policiais" in rows[0], rows
    rows, bad = failing(lambda res: res["r"]["after"].__setitem__("floor", 1))
    assert bad == 1 and "malote é recuperado" in rows[0], rows
    rows, bad = failing(lambda res: res["r"]["after"].__setitem__("note", None))
    assert bad == 1 and "malote é recuperado" in rows[0], rows
    rows, bad = failing(lambda res: res["logs"].append({"kind": "MessageError", "text": "x"}))
    assert bad == 1 and "Output" in rows[0], rows
    rows, bad = failing(lambda res: res["inits"].append({"name": "Loot", "ok": False, "err": "boom"}))
    assert bad == 1 and "ligam" in rows[0], rows


def test_police_check_script_compiles(tmp_path):
    """O script do avenida/tools/smoke/police_check.py (as fontes de verdade da polícia e das suas dependências + os policiais
    e os carregadores falsos) compila como Luau e cabe no limite do Open Cloud. O check em si precisa da Open Cloud: rode à
    mão depois de mexer na polícia."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import game_check
    import police_check
    script = police_check.build_script()
    assert len(script.encode("utf-8")) < game_check.SIZE_LIMIT
    names = [n for n, _ in police_check.game_sources()]
    assert {"Police", "Chase", "GuardBody", "Combat", "Carry", "Loot"} <= set(names)
    assert police_check.systems()[-1] == "Police" and "Registry[name].Init()" in script
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    (tmp_path / "police.luau").write_text(script)
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "police.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]


def test_game_check_slim_keeps_code_and_lines():
    """O corte do game_check: saem os comentários e o recuo, os textos ficam e as linhas continuam no mesmo número."""
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import game_check
    assert game_check.slim('--[[\n\ta\n]]\nlocal a = 1 -- sai\n\t-- some\n\treturn "--[["\n') == '\n\n\nlocal a = 1\n\nreturn "--[["\n'
    kept = 'local a = [[\n\t-- texto\n]]\nlocal b = `--{a}  \n\t`\nlocal c = "\\"--" .. \'--\'\n'
    assert game_check.slim(kept) == kept
    assert game_check.slim("do -- a\n\tx() -- b\nend\n", indent=True) == "do\n\tx()\nend\n"
    for name, text in game_check.modules(game_check.SHARED) + game_check.modules(game_check.GAME):
        short = game_check.slim(text)
        assert short.count("\n") == text.count("\n"), name
        assert game_check.slim(short) == short, name
        for old, new in zip(text.split("\n"), short.split("\n")):
            assert old.strip().startswith(new), (name, old)


def test_escape_check_rows_offline():
    """As linhas do escape_check com resultados falsos da sessão (sem Open Cloud): o resultado bom passa tudo, e cada campo quebrado
    derruba a sua linha e só ela."""
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import escape_check

    numbers = {"skLift": 0.9, "slipSecs": 2.1, "hideAt": 0.0, "hideSecs": 4.1, "sewerAt": 0.1, "sewerShift": 70.0, "mapBad": []}

    def good():
        r = {"hasOfficer": True, "err": False}
        for _, wants in escape_check.ROWS:
            for key, want in wants.items():
                r[key] = numbers[key] if callable(want) else want
        return {"base": {"ok": True, "err": False}, "inits": [{"name": "Escape", "ok": True, "err": False}], "logs": [], "r": r}

    lines, bad = escape_check.check(good())
    assert bad == 0 and len(lines) == len(escape_check.ROWS) + 3 and all(x.startswith("ok") for x in lines), lines
    assert sum(len(wants) for _, wants in escape_check.ROWS) == len(good()["r"]) - 2, "o mesmo campo em duas linhas"
    for text, wants in escape_check.ROWS:
        for key, want in wants.items():
            for value in (None, 999):
                res = good()
                res["r"][key] = value
                rows, bad = escape_check.check(res)
                assert bad == 1 and [x for x in rows if x.startswith("FALHOU")][0].startswith("FALHOU " + text), (key, value)
    for change, text in ((lambda q: q["logs"].append({"kind": "MessageError", "text": "x"}), "Output"),
                         (lambda q: q["inits"].append({"name": "Loot", "ok": False, "err": "boom"}), "ligam"),
                         (lambda q: q["r"].__setitem__("err", "boom"), "não terminou")):
        res = good()
        change(res)
        rows, bad = escape_check.check(res)
        assert bad == 1 and text in [x for x in rows if x.startswith("FALHOU")][0], rows


def test_escape_check_script_compiles(tmp_path):
    """O script do avenida/tools/smoke/escape_check.py (as fontes de verdade da fuga, da polícia e dos seguranças) compila como Luau,
    cabe no limite do Open Cloud e liga os sistemas na ordem do Main, com o Escape depois da polícia."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import escape_check
    import game_check
    script = escape_check.build_script()
    assert len(script.encode("utf-8")) < game_check.SIZE_LIMIT
    assert {"Escape", "Police", "Guards", "Combat", "Carry", "Loot", "Shops", "Economy"} <= {n for n, _ in escape_check.game_sources()}
    order = escape_check.systems()
    assert order.index("Escape") > order.index("Police") and "Guards" in order
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    (tmp_path / "escape.luau").write_text(script)
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "escape.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]


def test_game_engine_check_script_compiles(tmp_path):
    """O script do avenida/tools/smoke/game_check.py (todos os ModuleScripts de avenida/src + o que o Main faz ao
    ligar + specs puros, para rodar num servidor do Roblox) compila como Luau e liga os sistemas na ordem do Main.
    O check em si precisa da Open Cloud: rode à mão depois de mexer no servidor."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import game_check
    script = game_check.build_checks_script()
    specs_scripts = game_check.build_specs_scripts()
    main = open(os.path.join(HERE, "..", "src", "ServerScriptService", "Main.server.luau"), encoding="utf-8").read()
    assert game_check.systems() and all(f'"{name}"' in main for name in game_check.systems())
    assert "m.Source = item[2]" in script and "Registry[name].Init()" in script
    names = [n for n, _ in game_check.modules(os.path.join(HERE, "..", "src", "ServerScriptService", "Game"))]
    assert set(game_check.systems()) <= set(names), "todo sistema do Main tem o seu ModuleScript"
    spec_names = [n for n, _ in game_check.specs()[0]]
    assert "plotbuilder_spec" not in spec_names and len(spec_names) >= 10  # o que usa o Lune fica de fora
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    for name, text in [("check", script)] + [(f"specs{k}", t) for k, t in enumerate(specs_scripts)]:  # todas as corridas compilam
        (tmp_path / f"{name}.luau").write_text(text)
        out = subprocess.run([lune, "run", str(runner), str(tmp_path / f"{name}.luau")], capture_output=True, text=True)
        assert out.returncode == 0 and "ok" in out.stdout, (name, out.stderr[-2000:])


def test_guards_engine_check_script_compiles(tmp_path):
    """O script do avenida/tools/smoke/guards_check.py (Config + GuardBody de verdade, para rodar num servidor do
    Roblox) compila como Luau. O check em si precisa da Open Cloud: rode à mão depois de mexer nos seguranças."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import guards_check
    script = guards_check.build_script()
    assert "GuardBody.Build" in script and "CreateHumanoidModelFromDescription" in script
    assert script.count("CreateHumanoidModelFromDescription") >= 3  # o GuardBody e as duas cópias da reserva
    (tmp_path / "check.luau").write_text(script)
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "check.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]


def test_guard_posts_are_clear_of_solid_parts(tmp_path):
    """Revisão final fase 2: o segurança R15 não pode nascer dentro de peça que colide (a cadeira do salva-vidas
    o prendia). Nenhuma peça sólida a menos de 2 studs do centro de um GuardPost, na altura do tronco/cabeça."""
    ws = _workspace(tmp_path)
    solid = [(p, pts) for p in _parts(ws) if _flag(p, "CanCollide") for pts in [_corners(p)]]
    bad = []
    for sid, shop in _kids(_kids(ws)["Shops"]).items():
        for post in _kids(_kids(shop)["GuardPosts"]).values():
            px, _, pz = _pos(post)
            floor = 0.2  # topo do piso da loja
            for p, pts in solid:
                ys = [q[1] for q in pts]
                if max(ys) <= floor + 0.6 or min(ys) >= floor + 5.2:  # fora da altura do tronco e da cabeça
                    continue
                if _hits_rect(p, pts, (px, pz), ((1, 0), (0, 1)), (2, 2)):
                    bad.append((sid, _name(post), _name(p)))
    assert bad == [], bad


def _segment_hits_box(a, b, part):
    """O segmento a-b atravessa a caixa (orientada) da peça?"""
    return _segment_hits_obb(a, b, *_box(part))


def _segment_hits_obb(a, b, c, axes, half):
    """O segmento a-b atravessa a caixa de centro c, eixos locais `axes` (no mundo) e meio-tamanho `half`?"""

    def local(v):
        d = [v[i] - c[i] for i in range(3)]
        return [sum(d[i] * axes[j][i] for i in range(3)) for j in range(3)]

    la, lb = local(a), local(b)
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = lb[i] - la[i]
        if abs(d) < 1e-9:
            if abs(la[i]) > half[i]:
                return False
            continue
        u0, u1 = sorted(((-half[i] - la[i]) / d, (half[i] - la[i]) / d))
        t0, t1 = max(t0, u0), min(t1, u1)
        if t0 > t1:
            return False
    return True


def _reveal_cameras(reg, shop_id):
    """As posições da câmera da revelação (Cutscenes.Show) de uma loja, no começo e no fim do movimento (Push), para o
    caixa no ponto `reg`: [(rótulo, ponto)]."""
    show = re.search(r"Show = \{ Seconds = [\d.]+, Offset = \{ (-?[\d.]+), (-?[\d.]+), (-?[\d.]+) \}.*?Push = ([\d.]+)", _config())
    assert show, "Config.Cutscenes.Show não encontrado"
    ox, oy, oz, push = (float(v) for v in show.groups())
    near = re.search(r"Show = \{[^\n]*Near = \{([^}]*)\}", _config())
    assert near, "Config.Cutscenes.Show.Near não encontrado"
    scale = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", near.group(1))}.get(shop_id, 1)
    ox, oy, oz = ox * scale, oy * scale, oz * scale
    side = -1 if reg[2] > 0 else 1  # mesma regra do Cutscenes.Show
    cam = (reg[0] + ox, reg[1] + oy, reg[2] + side * oz)
    end = tuple(cam[i] + (reg[i] - cam[i]) * push for i in range(3))
    return [("início", cam), ("fim", end)]


def test_shop_reveal_camera_sees_register_from_road_side(tmp_path):
    """Revisão final fase 2 (Cutscenes.Show): a câmera da revelação fica do lado da pista de cada loja e nada visível
    (Transparency < 0,9) atravessa a linha câmera-caixa, do começo ao fim do movimento (Push)."""
    ws = _workspace(tmp_path)
    everything = _parts(ws)
    for sid, shop in _kids(_kids(ws)["Shops"]).items():
        reg_part = _kids(shop)["Register"]
        reg = _pos(reg_part)
        for label, c in _reveal_cameras(reg, sid):
            assert abs(c[2]) < abs(reg[2]), (sid, label, "câmera atrás da loja")
            blockers = []
            for p in everything:
                tr = _prop(p, "Transparency")
                if (float(tr.text) if tr is not None else 0.0) >= 0.9 or p is reg_part:
                    continue
                if _segment_hits_box(c, reg, p):
                    blockers.append(_name(p))
            assert blockers == [], (sid, label, sorted(set(blockers)))


# ---------------------------------------------------------------- portas da frente (fase 3, Task 19)

DOOR_MODEL = "PortaLojaFolha"
DOOR_GAP = 16  # o vão da frente (Task 16c: meia porta de 8)
DOOR_SLACK = 0.1  # folga que as folhas fechadas deixam no meio e em cada batente (ninguém passa)


def _door_config():
    """Config.ShopDoors: {Swing, Angle, AutoClose, AutoCloseRadius, PushDelay, TutorialReach}."""
    m = re.search(r"^Config\.ShopDoors = \{([^}]*)\}", _config(), re.M)
    assert m, "Config.ShopDoors não encontrado"
    return {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", m.group(1))}


def _see_through():
    """Config.Combat.SeeThrough: peça com Transparency daí para cima não segura golpe nem tiro."""
    return float(re.search(r"\bSeeThrough = ([\d.]+)", _config()).group(1))


def _door_gap(shop):
    """(u0, u1, top, d0, d1) do vão da frente em coordenadas da loja: entre a FrontL e a FrontR, do piso até a verga (o
    Lintel) e na espessura da parede."""
    shell = _shell(shop)
    left, right, lintel = (_local_box(shop, shell[n]) for n in ("FrontL", "FrontR", "Lintel"))
    return left[1], right[0], lintel[2], left[4], left[5]


def _open_leaves(shop, way):
    """As duas folhas da porta da frente abertas Config.ShopDoors.Angle graus pela dobradiça (girando no eixo Y do mundo,
    como o ShopDoors), way = 1 para dentro da loja e -1 para fora: para cada Panel, a caixa orientada (centro, eixos,
    meio-tamanho) no mundo e os 8 cantos em coordenadas da loja (u, y, d)."""
    angle = math.radians(_door_config()["Angle"])
    xc, s = _shop_frame(shop)
    out = []
    for name in ("Leaf1", "Leaf2"):
        leaf = _kids(_kids(_kids(shop)["FrontDoor"])[name])
        hinge = _pos(leaf["Hinge"])
        c, axes, half = _box(leaf["Panel"])
        vx, vz = c[0] - hinge[0], c[2] - hinge[2]  # da dobradiça até o meio da folha
        # CFrame.Angles(0, a, 0) leva (x, z) para (x cos a + z sin a, -x sin a + z cos a): a ponta anda (vz, -vx) por a;
        # para dentro é +s em z
        a = way * angle * (1 if -vx * s > 0 else -1)

        def turn(v, a=a):
            return (v[0] * math.cos(a) + v[2] * math.sin(a), v[1], -v[0] * math.sin(a) + v[2] * math.cos(a))

        rel = turn((c[0] - hinge[0], c[1] - hinge[1], c[2] - hinge[2]))
        center = (hinge[0] + rel[0], hinge[1] + rel[1], hinge[2] + rel[2])
        taxes = [turn(ax) for ax in axes]
        corners = []
        for i in (-1, 1):
            for j in (-1, 1):
                for k in (-1, 1):
                    q = [center[n] + i * half[0] * taxes[0][n] + j * half[1] * taxes[1][n] + k * half[2] * taxes[2][n] for n in range(3)]
                    corners.append((q[0] - xc, q[1], s * q[2] - shops_mod.EDGE))
        out.append(((center, taxes, half), corners))
    return out


def test_front_doors(tmp_path):
    """Task 19 (spec A.7): no vão da frente de cada loja (16 de largura, do piso à verga), o Model FrontDoor, fora da Shell (o
    Swaps esconderia as peças dentro da âncora da fachada), com as folhas Leaf1 e Leaf2 e a peça fantasma Center no meio do
    vão, olhando para a pista, com o DoorPrompt (8 studs, sem segurar, sem linha de visão, ActionKey PROMPT_DOOR_OPEN).
    Cada folha é a âncora PortaLojaFolha (sem escala, Color_Moldura na cor do acabamento da loja, o vidro transparente) com a
    Anchor na dobradiça (no chão do vão, girada 0 na folha que vai para +X e 180 na que vai para -X), a Hinge fantasma no
    eixo da dobradiça e o Panel, a colisão da folha: colide, entra na consulta (linha de visão), não toca, quase transparente
    (o vidro da versão em blocos não tapa a câmera da revelação) e com um PathfindingModifier PassThrough (o caminho dos
    seguranças atravessa a porta, que eles empurram). O resto da folha é enfeite (não colide). Fechadas, as duas folhas tapam
    o vão: de batente a batente (folga de até 0,1 no meio e em cada batente), do chão (até 0,5) até perto da verga (até 0,5)
    e dentro da espessura da parede."""
    ws = _workspace(tmp_path)
    anchors = [a for a in common.ANCHORS if a[0] == DOOR_MODEL]
    assert len(anchors) == 2 * len(common.SHOPS), anchors
    floor = shops_mod.FLOOR_TOP
    for sid, shop in _kids(_kids(ws)["Shops"]).items():
        kids = _kids(shop)
        assert "FrontDoor" in kids and kids["FrontDoor"].get("class") == "Model", sid
        assert not any(_name(i) in ("FrontDoor", "Leaf1", "Leaf2", "DoorPrompt") for i in _walk(kids["Shell"])), sid
        door = _kids(kids["FrontDoor"])
        assert sorted(door) == ["Center", "Leaf1", "Leaf2"], (sid, sorted(door))
        u0, u1, top, d0, d1 = _door_gap(shop)
        assert abs((u1 - u0) - DOOR_GAP) < 1e-6 and abs(top - (floor + 12)) < 1e-6, (sid, u0, u1, top)
        s = shops_mod.SIDE[sid]
        # o Center: fantasma no meio do vão, olhando para a pista, com o prompt
        center = door["Center"]
        assert _prop(center, "Transparency").text == "1" and not _flag(center, "CanCollide") and not _flag(center, "CanQuery"), sid
        cb = _local_box(shop, center)
        assert abs((cb[0] + cb[1]) / 2 - (u0 + u1) / 2) < 1e-6 and d0 <= (cb[4] + cb[5]) / 2 <= d1, (sid, cb)
        assert floor + 2 <= (cb[2] + cb[3]) / 2 <= floor + 7, (sid, cb)
        look = [-a for a in _box(center)[1][2]]  # LookVector = -Z da peça
        assert look[2] * s < -0.99, (sid, "o Center olha para a pista", look)
        prompts = [i for i in center.findall("Item") if i.get("class") == "ProximityPrompt"]
        assert [_name(p) for p in prompts] == ["DoorPrompt"], sid
        prompt = prompts[0]
        assert float(_prop(prompt, "MaxActivationDistance").text) == 8 and float(_prop(prompt, "HoldDuration").text) == 0, sid
        assert _prop(prompt, "RequiresLineOfSight").text == "false", sid
        assert _attrs(prompt).get("ActionKey") == "PROMPT_DOOR_OPEN", sid
        assert "ShopId" not in _attrs(center), sid  # o PromptFilter acharia que é o caixa
        # as folhas
        spans = []
        hinges = []
        for name in ("Leaf1", "Leaf2"):
            leaf = door[name]
            attrs = _attrs(leaf)
            assert leaf.get("class") == "Model" and attrs.get("Model3D") == DOOR_MODEL and "Model3DScale" not in attrs, (sid, name)
            assert attrs.get("Color_Moldura") == shops_mod.PALETTE[sid]["trim"], (sid, name, attrs)
            assert attrs.get("Alpha_Vidro") == pytest.approx(0.55), (sid, name)
            parts = _kids(leaf)
            assert {"Anchor", "Hinge", "Panel"} <= set(parts), (sid, name, sorted(parts))
            hinge, panel = parts["Hinge"], parts["Panel"]
            assert _prop(hinge, "Transparency").text == "1" and not _flag(hinge, "CanCollide") and not _flag(hinge, "CanQuery")
            hp = _pos(hinge)
            hu, hd = hp[0] - _shop_frame(shop)[0], s * hp[2] - shops_mod.EDGE
            assert abs(_box(hinge)[1][1][1]) > 0.999, (sid, name, "a Hinge em pé")
            assert u0 < hu < u1 and d0 < hd < d1 and abs(abs(hu) - 8) < 0.5, (sid, name, hu, hd)
            ax, ay, az = _pos(parts["Anchor"])
            assert (ax, az) == pytest.approx((hp[0], hp[2])) and ay == pytest.approx(floor), (sid, name)
            ry = 0 if hu < 0 else 180  # a folha vai da dobradiça para o meio do vão
            mine = [(r, sc) for _, (x, y, z), r, sc in anchors if abs(x - ax) < 1e-3 and abs(z - az) < 1e-3 and abs(y - floor) < 1e-6]
            assert mine == [(ry, 1.0)], (sid, name, ry, mine)
            assert _flag(panel, "CanCollide") and _flag(panel, "CanQuery") and not _flag(panel, "CanTouch"), (sid, name)
            alpha = float(_prop(panel, "Transparency").text)
            assert 0.9 <= alpha < _see_through(), (sid, name, alpha)  # segura golpe e tiro (CombatRules.SeeThrough)
            mods = [i for i in panel.findall("Item") if i.get("class") == "PathfindingModifier"]
            assert len(mods) == 1 and _prop(mods[0], "PassThrough").text == "true", (sid, name)
            for p in _parts(leaf):
                if _name(p) not in ("Panel",):
                    assert not _flag(p, "CanCollide") and not _flag(p, "CanQuery") and not _flag(p, "CanTouch"), (sid, name, _name(p))
            b = _local_box(shop, panel)
            assert b[2] <= floor + 0.5 and b[3] >= top - 0.5 and b[3] < top, (sid, name, b)
            assert d0 <= b[4] and b[5] <= d1, (sid, name, b)
            assert b[0] <= hu <= b[1], (sid, name, "a dobradiça na folha")
            spans.append((b[0], b[1]))
            hinges.append(hu)
        (a0, a1), (b0, b1) = sorted(spans)
        slack = DOOR_SLACK + 1e-6
        assert a0 - u0 <= slack and u1 - b1 <= slack and 0 <= b0 - a1 <= slack, (sid, spans)
        assert a0 >= u0 - 1e-6 and b1 <= u1 + 1e-6, (sid, spans)
        assert sorted(hinges)[0] < 0 < sorted(hinges)[1], (sid, hinges)


def test_open_front_doors_leave_the_shop_free(tmp_path):
    """Task 19 (regra R-A7, o jogo fica livre): as folhas abertas (Config.ShopDoors.Angle graus pela dobradiça, para dentro e
    para fora) deixam a passagem da porta com pelo menos 14 studs, não tapam a linha da câmera da revelação até o caixa e,
    mesmo se colidissem, os seguranças ainda chegam ao caixa, às vitrines, aos fundos e ao ponto do reforço."""
    assert _door_config() == {"Swing": 0.4, "Angle": 95, "AutoClose": 20, "AutoCloseRadius": 10, "PushDelay": 0.8,
                              "TutorialReach": 30}  # a do tutorial abre de longe para quem chega correndo (o começo, a 44 studs/s)
    ws = _workspace(tmp_path)
    for sid, shop in _kids(_kids(ws)["Shops"]).items():
        u0, u1, _, d0, d1 = _door_gap(shop)
        reg = _pos(_kids(shop)["Register"])
        for way in (1, -1):
            leaves = _open_leaves(shop, way)
            boxes = []
            for (c, axes, half), corners in leaves:
                us, ys, ds = [q[0] for q in corners], [q[1] for q in corners], [q[2] for q in corners]
                boxes.append((min(us), max(us), min(ys), max(ys), min(ds), max(ds)))
                # a folha aberta fica de lado, rente ao batente dela
                assert max(abs(u) for u in us) <= DOOR_GAP / 2 + 1.0, (sid, way, max(abs(u) for u in us))
                assert (max(ds) > d1 + 6) if way > 0 else (min(ds) < d0 - 6), (sid, way, "abriu para o lado certo")
                for label, cam in _reveal_cameras(reg, sid):
                    assert not _segment_hits_obb(cam, reg, c, axes, half), (sid, way, label)
            inner = min(abs(q[0]) for _, corners in leaves for q in corners)
            assert 2 * inner >= 14, (sid, way, "passagem", 2 * inner)
            _check_shop_reachable(shop, sid, boxes)


# ---------------------------------------------------------------- árvores cortadas e vulcão (fase 3, Task 4)

TREE_MODELS = ("ArvoreRedonda", "Pinheiro", "Coqueiro", "Cacto")
EDGE_WALLS = dict(West=-260, East=2020, Side=271)  # Config.Terrain.Edge


def _tree_anchors(tmp_path):
    _workspace(tmp_path)
    return [(n, p) for n, p, _, _ in common.ANCHORS if n in TREE_MODELS]


def _inside_walls(x, z):
    return EDGE_WALLS["West"] <= x <= EDGE_WALLS["East"] and abs(z) <= EDGE_WALLS["Side"]


def test_trees_at_most_80_inside_walls(tmp_path):
    inside = [(n, p) for n, p in _tree_anchors(tmp_path) if _inside_walls(p[0], p[2])]
    assert 20 <= len(inside) <= 80, len(inside)  # cortou, mas o mapa não ficou pelado


def _dist_to_rect(x, z, cx, cz, hx, hz, c=1.0, s=0.0):
    """Distância de (x, z) a um retângulo de centro (cx, cz), meio-tamanho (hx, hz) e eixo local (c, s)."""
    dx, dz = x - cx, z - cz
    u, v = dx * c + dz * s, -dx * s + dz * c
    return math.hypot(max(abs(u) - hx, 0), max(abs(v) - hz, 0))


def test_trees_clear_of_running_paths(tmp_path):
    from shops import footprint
    trees = [p for _, p in _tree_anchors(tmp_path) if _inside_walls(p[0], p[2])]
    r0, r1 = common.MAP["PlazaRadius"], common.MAP["PlotRadius"] - common.MAP["PlotDepth"] / 2
    # as poucas árvores da rua de cada zona ficam do lado da calçada de propósito (a distância delas: test_ruas.py)
    street = {(x, side * z) for _, _, spots in ruas.TREES.values() for side, x, z in spots}
    assert street <= {(x, z) for x, _, z in trees}
    bad = []
    for x, _, z in trees:
        if (x, z) not in street and x >= X0 and _dist_to_rect(x, z, (X0 + EDGE_WALLS["East"]) / 2, 0, (EDGE_WALLS["East"] - X0) / 2, HALF + 11) < 6:
            bad.append(("avenida", x, z))
        if math.hypot(x, z) < common.MAP["PlazaRadius"] + 6:
            bad.append(("praça", x, z))
        for ang in common.MAP["PlotAngles"]:
            th = math.radians(ang)
            c, s = math.cos(th), math.sin(th)
            mid = (r0 + r1) / 2
            if _dist_to_rect(x, z, mid * c, mid * s, (r1 - r0) / 2, 5, c, s) < 6:
                bad.append((f"caminho {ang}", x, z))
        for sid in common.SHOPS:
            cx, cz, w, d = footprint(sid)
            if _dist_to_rect(x, z, cx, cz, w / 2, d / 2) < 6:
                bad.append((sid, x, z))
        for px, pz, sx, sz in common.TERRAIN["Ponds"]:
            if _dist_to_rect(x, z, px, pz, sx / 2, sz / 2) < 6:
                bad.append(("lago", x, z))
    assert bad == [], bad[:20]


def test_tree_blocks_do_not_collide(tmp_path):
    ws = _workspace(tmp_path)
    models = [i for i in _walk(ws) if i.get("class") == "Model" and _attrs(i).get("Model3D") in TREE_MODELS]
    assert models
    for m in models:
        for p in _parts(m):
            name = _name(p)
            if name == "Hitbox":
                assert _flag(p, "CanCollide") and not _flag(p, "CanTouch"), name
            else:
                assert not _flag(p, "CanCollide"), (name, _pos(p))


def test_volcano_is_anchor_with_smoke(tmp_path):
    ws = _workspace(tmp_path)
    vol = [a for a in common.ANCHORS if a[0] == "Vulcao"]
    assert len(vol) == 1 and vol[0][2] == 0
    smoke = next(i for i in _walk(ws) if i.get("class") == "Part" and _name(i) == "VolcanoSmoke")
    emitters = [i for i in smoke.findall("Item") if i.get("class") == "ParticleEmitter"]
    assert len(emitters) == 2
    holder = [i for i in _walk(ws) if i.get("class") == "Model" and _attrs(i).get("Model3D") == "Vulcao"]
    assert len(holder) == 1
    assert smoke not in list(_walk(holder[0]))  # a fumaça fica fora do que o Swaps esconde


# ---------------------------------------------------------------- carros, objetos de rua, arcos e placas (fase 3, Task 8)

STREET_MODELS = {"ParkedCar", "StreetLamp", "GardenLamp", "BusStop", "Newsstand", "Bench", "Bin", "Hydrant"}
CAR_MODELS = {"CarroHatch", "CarroSeda", "CarroPicape", "CarroVelho"}
BLENDER = os.path.join(HERE, "..", "art", "blender")


def _models_json():
    with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


# o mesmo do test_blender_models: os modelos das lojinhas e das lojas grandes por dentro que ainda não estão no models.json (esvazia
# sozinho quando eles chegam). A conta de triângulos não os pula: usa o máximo do contrato de cada um
MODEL_LIMITS = {**small_shops.max_triangles(), **interiors.max_triangles(), **cofrao.max_triangles(), **porco.max_triangles(), **cartao.max_triangles()}
PENDING_MODELS = frozenset(MODEL_LIMITS) - set(_models_json())


def _anchored(ws, names=None):
    """Models com Model3D (e o nome do Model, se `names`)."""
    return [i for i in _walk(ws) if i.get("class") == "Model" and "Model3D" in _attrs(i) and (names is None or _name(i) in names)]


def test_street_props_are_anchors(tmp_path):
    ws = _workspace(tmp_path)
    seen = {}
    for m in _walk(ws):
        if m.get("class") != "Model" or _name(m) not in STREET_MODELS:
            continue
        seen[_name(m)] = seen.get(_name(m), 0) + 1
        attrs = _attrs(m)
        assert "Model3D" in attrs, (_name(m), _pos(next(iter(_parts(m)))))
        kids = [_name(c) for c in m.findall("Item")]
        assert "Anchor" in kids and "Hitbox" in kids, (_name(m), kids)
        for p in _parts(m):
            if _name(p) == "Hitbox":
                assert _flag(p, "CanCollide") and not _flag(p, "CanTouch"), _name(m)
            else:
                assert not _flag(p, "CanCollide"), (_name(m), _name(p))
    assert set(seen) == STREET_MODELS, seen
    cars = [m for m in _anchored(ws, {"ParkedCar"})]
    assert {_attrs(m)["Model3D"] for m in cars} <= CAR_MODELS and len(cars) == 9  # a picape do posto não coube no tamanho novo (carros.py)
    assert len({_attrs(m)["Model3D"] for m in cars}) == 4  # os 3 modelos inteiros e o CarroVelho do Deserto (que só chegou para o lado da Osso Duro)
    for m in cars:  # R-A1: o modelo é desenhado em s = 1; a escala da âncora é o s do carro
        assert abs(_attrs(m).get("Model3DScale", 1) - carros.SCALE) < 1e-9
    for m in _anchored(ws, {"Bench"}):
        assert _attrs(m)["Model3D"] in ("Banco", "BancoPraca")  # o da praça é o banco em arco
    # o carro enferrujado é o CarroVelho (a carcaça sem vidro), e só ele
    for m in cars:
        rusty = any(_name(p) == "CarBody" and _prop(p, "Material").text == "1040" for p in _parts(m))
        assert (_attrs(m)["Model3D"] == "CarroVelho") == rusty


def test_street_props_recolour_attributes(tmp_path):
    ws = _workspace(tmp_path)
    colours = set()
    for m in _anchored(ws, {"ParkedCar"}):
        attrs = _attrs(m)
        if attrs["Model3D"] == "CarroVelho":
            continue
        body = next(p for p in _parts(m) if _name(p) == "CarBody")
        c = _color(body)
        assert attrs["Color_Body"] == ((c >> 16) & 255, (c >> 8) & 255, c & 255), attrs
        colours.add(attrs["Color_Body"])
    assert len(colours) >= 4, colours  # os carros mantêm cores variadas
    bins = {_attrs(m)["Color_Bin"] for m in _anchored(ws, {"Bin"})}
    assert len(bins) >= 3, bins  # uma cor de lixeira por zona
    lamps = [_attrs(m) for m in _anchored(ws, {"StreetLamp"})]
    assert any("Color_Lampada" in a and "Color_Iron" in a for a in lamps)  # os postes neon e dourados
    assert any("Color_Body" in _attrs(m) for m in _anchored(ws, {"Newsstand"}))


def _local_footprint(anchor_model, hitboxes):
    """(u0, u1, w0, w1) da união das Hitboxes no frame da Anchor (u = X local, w = Z local)."""
    ghost = next(p for p in _parts(anchor_model) if _name(p) == "Anchor")
    (px, _, pz), axes, _ = _box(ghost)
    us, ws_ = [], []
    for h in hitboxes:
        for q in _corners(h):
            us.append((q[0] - px) * axes[0][0] + (q[2] - pz) * axes[0][2])
            ws_.append((q[0] - px) * axes[2][0] + (q[2] - pz) * axes[2][2])
    return min(us), max(us), min(ws_), max(ws_)


def _solid_footprints():
    """Pegada no chão das partes sólidas do PontoOnibus (as ilhas de malha que tocam o chão e têm pelo menos 0,25 em x e z:
    as 2 colunas e os pés do banco) e da Banca (a caixa: Body; o balcão, as revistas e a placa ficam por fora dela, como nos blocos), do desenho do Blender em Rua.py; o teto, o toldo,
    a plaquinha e o painel que passam de 3 studs não contam (como nas versões em blocos)."""
    pytest.importorskip("bpy")
    sys.path.insert(0, BLENDER)
    import Rua

    models = {m.name: m for m in Rua.build()}
    out = {}
    banca = [v.co for g in models["Banca"].groups.values() if g["label"] == "Body" for v in g["bm"].verts]
    out["Banca"] = (min(c.x for c in banca), max(c.x for c in banca), min(c.z for c in banca), max(c.z for c in banca))
    cos = []
    for g in models["PontoOnibus"].groups.values():
        if g["label"] in ("Pivot", "Roof", "Glass"):
            continue
        seen = set()
        for v0 in g["bm"].verts:
            if v0.index in seen:
                continue
            island, stack = [], [v0]
            seen.add(v0.index)
            while stack:
                v = stack.pop()
                island.append(v.co)
                for e in v.link_edges:
                    o = e.other_vert(v)
                    if o.index not in seen:
                        seen.add(o.index)
                        stack.append(o)
            xs, ys, zs = [c.x for c in island], [c.y for c in island], [c.z for c in island]
            if min(ys) <= 0.3 and max(xs) - min(xs) >= 0.25 and max(zs) - min(zs) >= 0.25:
                cos += island
    out["PontoOnibus"] = (min(c.x for c in cos), max(c.x for c in cos), min(c.z for c in cos), max(c.z for c in cos))
    return out


def test_street_models_fit_hitbox(tmp_path):
    """O modelo no chão passa no máximo 0,5 stud de cada lado da Hitbox (senão o jogador atravessa o que vê). Ponto de ônibus
    e banca (R-A9): a pegada das partes sólidas ao nível do chão (o teto e o toldo passam por cima, como nos blocos)."""
    ws = _workspace(tmp_path)
    stats = _models_json()
    solid = _solid_footprints() if _anchored(ws, {"BusStop", "Newsstand"}) else {}
    checked = {}
    for m in _anchored(ws, {"ParkedCar", "Bench", "Bin", "Hydrant", "BusStop", "Newsstand"}):
        attrs = _attrs(m)
        name, scale = attrs["Model3D"], attrs.get("Model3DScale", 1)
        hit = _local_footprint(m, [p for p in _parts(m) if _name(p) == "Hitbox"])
        if name in solid:
            box = solid[name]
        else:
            row = stats[name]
            box = (row["min"][0], row["max"][0], row["min"][2], row["max"][2])
        got = (box[0] * scale, box[1] * scale, box[2] * scale, box[3] * scale)
        for side, (g, h, sign) in enumerate(zip(got, hit, (-1, 1, -1, 1))):
            assert (g - h) * sign <= 0.5 + 1e-6, (name, "uuww"[side], round(g, 3), round(h, 3))
        checked[name] = checked.get(name, 0) + 1
    assert set(checked) == {"CarroHatch", "CarroSeda", "CarroPicape", "CarroVelho", "Banco", "BancoPraca", "LixeiraEsconde", "Hidrante", "PontoOnibus", "Banca"}, checked


VIEW_RADIUS = 300  # R-A16: o que um jogador vê de uma vez (a avenida é comprida e tem névoa)
# Os tetos do celular (R-A16d; os testes de cada família da parte E também usam estes): triângulos por vista e peças do lugar.
VIEW_CAP, PART_CAP = 600000, 10000
# O pacote de 25/12 (a avenida 320 studs mais comprida e mais larga, a zona 6 aberta com o Banco Cofrão, o trem, o labirinto, a roda-gigante, o beco e
# as dez lojas por dentro) não mexe no teto da VISTA, que é o que o celular desenha a cada quadro: a pior continua abaixo dos 600.000. Sobem os dois
# que só custam memória: o mapa todo de perto ao mesmo tempo (MAP_CAP; não acontece, a névoa e o raio cortam) e a malha guardada uma vez por
# modelo (MESH_CAP). Uma malha do Roblox guarda de 70 a 170 bytes por triângulo (vértices repartidos ou não): 250.000 a mais são de 17 a 42 MB.
# O que só existe de vez em quando (o Carnaval, os pórticos da corrida) fica no servidor até a hora (ModelNames.ServerOnly) e não pesa
# As seis lojas de 28/12 são 60 modelos que não existiam (74.000 triângulos, com o nome da fachada em duas línguas: a tela desenha um), cada um guardado
# uma vez, no lugar de prédios repetidos, que não guardavam nada a mais: MESH_CAP vai de 850.000 a 890.000 (de 3 a 7 MB). O que o celular desenha não
# subiu: a pior vista mede 565.641 (zona 1), abaixo dos mesmos 600.000, e o mapa todo, 1.585.032, abaixo dos mesmos 1.700.000
# Os quatro painéis de líderes de 29/12 (13.500 triângulos, cada um um modelo só dele, no lugar de dois iguais de 1.144): MESH_CAP vai a 903.000 (1 a 2 MB).
# A pior vista não subiu (564.209: três postes da praça saíram)
MAP_CAP, MESH_CAP = 1700000, 903000
# Revisão final da parte E: a conta por vista olha do pior ponto, não só do centro de cada zona. A avenida inteira, de VIEW_STEP em
# VIEW_STEP studs, no meio da pista e nas duas calçadas (VIEW_LANES: as pistas dos pedestres ficam em |z| 29), mais a praça e o meio de
# cada terreno das bases. (Do centro da zona 1, x = 145, a vista dava 592.690; 10 studs a oeste, em x = 135, a base de 180 graus entra no
# raio de 300 e dava 609.500.)
VIEW_STEP = 5
VIEW_LANES = (0.0, 29.0, -29.0)


def _zone_centres():
    """O centro de cada zona (x, z), dos números do mapa (common.MAP): a praça (0, a origem, onde ficam as bases em volta) e as
    zonas 1 a ZoneCount no meio de cada trecho da avenida."""
    m = common.MAP
    return {0: (0.0, 0.0), **{n: (m["AvenueStartX"] + (n - 0.5) * m["ZoneLength"], 0.0) for n in range(1, m["ZoneCount"] + 1)}}


def _view_points():
    """Os lugares de onde a conta por vista olha: [(vista, x, z)]. A praça (0, 0) e o meio de cada terreno das bases (a vista 0) e a avenida
    toda, de AvenueStartX até o fim, a cada VIEW_STEP studs em cada uma das VIEW_LANES (a vista da zona daquele trecho; o fim da avenida
    conta na última zona). Os centros de _zone_centres estão entre eles."""
    m = common.MAP
    out = [(0, 0.0, 0.0)]
    for ang in m["PlotAngles"]:
        th = math.radians(ang)
        out.append((0, m["PlotRadius"] * math.cos(th), m["PlotRadius"] * math.sin(th)))
    x0, length, zl = m["AvenueStartX"], m["AvenueLength"], m["ZoneLength"]
    for k in range(int(length // VIEW_STEP) + 1):
        x = x0 + k * VIEW_STEP
        n = min(m["ZoneCount"], int((x - x0) // zl) + 1)
        out += [(n, float(x), z) for z in VIEW_LANES]
    return out


FOUND_LATE = {"PortaReforco"}  # some de longe e tem peça que se mexe: quem a mexe procura a folha na hora de abrir (StaffDoor), não a guarda


def _budget_numbers(ws, crowd=False):
    """A conta do test_swap_triangle_budget (abaixo tem a explicação) do Workspace `ws`: {"pior por zona" (de cada vista, o pior ponto:
    (triângulos, x, z)), "pior" (o pior ponto de todos), "por zona" (o centro de cada zona, para comparar), "bases por zona" (o que as
    bases somam no centro de cada zona), "dentro", "horizonte", "malha", "bichinhos"}. crowd = com um grandão na rua (ModelCull.Crowd): o
    miúdo aparece só até Config.Details.Crowd."""
    stats = _models_json()
    stats.update({name: {"triangles": tris, "languages": small_shops.letters().get(name)} for name, tris in MODEL_LIMITS.items() if name in PENDING_MODELS})
    inside = outside = 0
    used = set()
    # o miúdo (até Config.Details.Size studs, sem peça que se mexe) some da tela de longe, com qualquer gráfico (ModelCull)
    tiny = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", re.search(r"^Config\.Details = \{([^}]*)\}", _config(), re.M).group(1))}
    details, rooms = set(), {}
    for m in _anchored(ws):
        attrs = _attrs(m)
        scale = attrs.get("Model3DScale", 1)
        size = stats[attrs["Model3D"]].get("longest", 1e9) * (max(scale) if isinstance(scale, tuple) else scale)
        x, _, z = _pos(_kids(m)["Anchor"])
        if "CullAt" in attrs:  # o que fica dentro de uma loja: some da tela a CullAt studs da porta, com qualquer gráfico
            assert attrs["Model3D"] in FOUND_LATE or not any(k.startswith("Pivot_") for k in attrs), (attrs["Model3D"], "peça que se mexe nunca some: âncora separada")
            rooms[(attrs["Model3D"], round(x, 2), round(z, 2))] = attrs["CullAt"] + tiny["CullMargin"]
        elif size <= tiny["Size"] and not any(k.startswith("Pivot_") for k in attrs):
            details.add((attrs["Model3D"], round(x, 2), round(z, 2)))
    seen = []  # (x, z, triângulos, até onde aparece) de tudo que a conta por vista soma
    for name, (x, _, z), _, _ in common.ANCHORS:
        assert name in stats, name
        used.add(name)
        tris = seen_triangles(stats[name])
        if _inside_walls(x, z):
            inside += tris
        else:
            outside += tris
        spot = (name, round(x, 2), round(z, 2))
        far = rooms.get(spot) or (tiny["Crowd" if crowd else "ModelCullRange"] + tiny["CullMargin"] if spot in details else VIEW_RADIUS)
        seen.append((x, z, tris, min(far, VIEW_RADIUS)))
    houses = [f"Casa{n}" for n in range(1, 5) if f"Casa{n}" in stats]
    locks = [name for name in stats if name.startswith("Trava") and stats[name]["script"] == "Travas.py"]
    per_plot = max((stats[h]["triangles"] for h in houses), default=0)
    # Com a casa por dentro (Config.Home.On) o cofre e a máquina de dinheiro moram no salão, 260 studs acima do terreno, e só a tela de quem
    # está lá os desenha (HomeInside): saem das vistas da rua; no canto do quintal fica o jardinzinho (PlotBuilder.buildCorner)
    home = re.search(r"^Config\.Home = \{\n\tOn = true,", _config(), re.M) is not None
    small = (0 if home else stats["Cofre"]["triangles"]) + 4 * max(stats[p]["triangles"] for p in locks)  # de longe, somem (Config.FX.Near.Whole)
    # Task 27: o resto da base que o PlotBuilder troca na hora (a cerca mais pesada, a máquina de dinheiro grande e a
    # esteira; as linhas pintadas e o Quintal são âncoras do gerador e já contam acima)
    fences = [f"Cerca{n}" for n in range(1, 4)] + [f"Portao{n}" for n in range(1, 4)]
    # a esteira do nível (Esteira1 a 15) e a máquina de dinheiro (Maquina1 a 15): cada base mostra uma de cada (a conta usa a mais pesada nas
    # 7). Ficam só no servidor (ModelNames.ServerOnly) e a tela recebe só as das bases: na malha, no pior caso, as 7 mais pesadas
    looks = [[f"{kind}{n}" for n in range(1, 16)] for kind in ("Esteira", "Maquina")]
    runtime = fences + ["Farm", "Porta", "Cofre"] + locks + [name for names in looks
                                                for name in sorted(names, key=lambda name: -stats[name]["triangles"])[:len(common.MAP["PlotAngles"])]]
    # o cercado com as folhas do portão dele, sem o portão desenhado na cerca (sai do mapa); de longe, sem o miúdo das folhas
    gated = [stats[f"Cerca{n}"]["triangles"] + stats[f"Portao{n}"]["triangles"] - bases.PORTAO_VELHO[n] for n in range(1, 4)]
    per_plot += stats["Porta"]["triangles"]
    if home:  # o jardinzinho do canto (Config.PlotLook.Corner): o mais pesado dos quatro
        corner = re.search(r"^\tCorner = \{(.*?)^\t\},", _config(), re.S | re.M).group(1)
        per_plot += max(sum(seen_triangles(stats[name]) for name in re.findall(r'\{ "(\w+)", -?[\d.]+', items)) for items in re.findall(r"Items = (.*)", corner))
    # o miúdo delas (as peças Perto_) só aparece até Config.FX.Near.Far da câmera (mais a folga): nas bases mais longe, sobra a forma grande
    near = re.search(r'^Config\.FX\.Near = \{ Far = (\d+), LowFar = \d+, Margin = (\d+),.*Whole = \{ "Cofre", "Trava" \}', _config(), re.M)
    reach = int(near.group(1)) + int(near.group(2))
    # (a mais pesada de perto, a mais pesada de longe, onde fica no terreno) da esteira e da máquina
    looks = [(max(stats[name]["triangles"] for name in names), max(stats[name]["triangles"] - (stats[name].get("near") or 0) for name in names), at)
             for names, at in zip(looks, (bases.TREADMILL, bases.MINT))][:1 if home else 2] + [(small, 0, (0, 0))]  # as travas, na frente da casa
    looks.append((max(gated), max(tris - stats[f"Portao{n}"]["near"] for n, tris in enumerate(gated, 1)), (0, 34)))  # o portão, na frente do terreno
    plots = []
    for ang in common.MAP["PlotAngles"]:
        px, pz = common.MAP["PlotRadius"] * math.cos(math.radians(ang)), common.MAP["PlotRadius"] * math.sin(math.radians(ang))
        inside += per_plot + sum(close for close, _, _ in looks)
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        # o terreno olha para o meio da praça: w para dentro, u para o lado
        plots.append((px, pz, [(close, far, px - w * c - u * s, pz - w * s + u * c) for close, far, (u, w) in looks]))
    unique = sum(stats[name]["triangles"] for name in used) + sum(stats[h]["triangles"] for h in houses) \
        + sum(stats[name]["triangles"] for name in runtime)
    # Task 35: os bichinhos que a tela de cada jogador põe (não são âncoras): os pombos de cada bando e os caranguejos de cada
    # trecho de areia (Map.Critters) e os cachorros e gatos dos pedestres (o pior caso: todos do bicho mais pesado, perto de quem
    # olha de qualquer ponto que enxergue as zonas 1 a 5, onde os pedestres andam); contam em (a), (b) e, os 4 modelos, em (c)
    text = _config()
    block = re.search(r"^Config\.Critters = \{(.*?)\n\}", text, re.S | re.M).group(1)
    per_flock = int(re.search(r"\bPerFlock = (\d+)", block).group(1))
    per_area = int(re.search(r"\bPerArea = (\d+)", block).group(1))
    every = int(re.search(r"\bPets = \{ Every = (\d+)", block).group(1))
    walkers = int(re.search(r"^Config\.Pedestrians = \{ PerPlayer = (\d+)", text, re.M).group(1))
    # os de juntas (Config.CritterLook): enquanto o modelo novo não tem número a tela usa o de hoje, então na vista conta o mais pesado dos dois, e na malha
    # guardada, os dois
    pares = (("Pombo", "BicPombo"), ("Caranguejo", "BicCaranguejo"), ("Cachorro", "BicCao"), ("Gato", "BicGato"))
    bicho = {old: max(stats[n]["triangles"] for n in (old, new) if n in stats) for old, new in pares}
    critters = 0
    for _, name, (x, _, z), _, _ in _critter_spots(ws):
        tris = per_flock * bicho["Pombo"] if name == "Pombos" else per_area * bicho["Caranguejo"]
        critters += tris
        seen.append((x, z, tris, VIEW_RADIUS))
    pets = walkers // every * max(bicho["Cachorro"], bicho["Gato"])
    inside += critters + pets
    unique += sum(stats[n]["triangles"] for par in pares for n in par if n in stats)
    active = int(re.search(r"\bActiveZones = (\d+)", text).group(1))  # (Config.Map: só as zonas 1 a 5 funcionam)
    walk_end = common.MAP["AvenueStartX"] + active * common.MAP["ZoneLength"]

    def look(cx, cz):
        """(triângulos da vista de (cx, cz), o que as bases somam nela)."""
        r2 = VIEW_RADIUS * VIEW_RADIUS
        tris = sum(t for x, z, t, reach_ in seen if (x - cx) ** 2 + (z - cz) ** 2 <= reach_ * reach_)
        base = sum(per_plot + sum(close if math.hypot(u - cx, w - cz) <= reach else far for close, far, u, w in at)
                   for x, z, at in plots if (x - cx) ** 2 + (z - cz) ** 2 <= r2)
        return tris + base + (pets if cx - VIEW_RADIUS <= walk_end else 0), base

    centres = {n: look(cx, cz) for n, (cx, cz) in _zone_centres().items()}
    worst = {}
    for n, x, z in _view_points():
        tris, _ = look(x, z)
        if n not in worst or tris > worst[n][0]:
            worst[n] = (tris, x, z)
    return {"pior por zona": worst, "pior": max(worst.values()), "por zona": {n: v[0] for n, v in centres.items()},
            "bases por zona": {n: v[1] for n, v in centres.items()}, "dentro": inside, "horizonte": outside, "malha": unique,
            "bichinhos": critters + pets}


def test_view_points_cover_the_avenue():
    """A conta por vista olha da avenida inteira (de VIEW_STEP em VIEW_STEP studs, no meio da pista e nas duas calçadas), da praça e
    do meio de cada terreno das bases, e os centros das zonas (a conta de antes) estão entre os pontos."""
    pts = _view_points()
    m = common.MAP
    xs = sorted({x for n, x, z in pts if n > 0})
    assert xs[0] == m["AvenueStartX"] and xs[-1] == m["AvenueStartX"] + m["AvenueLength"], (xs[0], xs[-1])
    assert all(b - a == VIEW_STEP for a, b in zip(xs, xs[1:])) and VIEW_STEP <= 10
    import world
    assert {z for n, x, z in pts if n > 0} == {0.0, 29.0, -29.0} == {0.0, world.LANE_Z, -world.LANE_Z}
    assert sum(1 for n, x, z in pts if n == 0) == 1 + len(m["PlotAngles"])
    keys = {(round(x, 6), round(z, 6)) for _, x, z in pts}
    assert all((round(x, 6), round(z, 6)) in keys for x, z in _zone_centres().values())
    # cada trecho da avenida conta na zona dele
    assert all(n == min(m["ZoneCount"], int((x - m["AvenueStartX"]) // m["ZoneLength"]) + 1) for n, x, z in pts if n > 0)


def test_swap_triangle_budget(tmp_path):
    """A conta do celular, R-A16 e R-A16b (no lugar do teto único de 600.000 dentro dos muros da R-A14). A avenida é comprida
    e tem névoa: um jogador nunca vê o mapa todo de uma vez, então a soma do mapa inteiro exagera o que é desenhado. O que
    conta:
    (a) por vista: de cada ponto de _view_points (revisão final da parte E: a avenida toda a cada VIEW_STEP studs, no meio da pista
        e nas duas calçadas, a praça e o meio de cada terreno das bases; antes eram só os centros das zonas), os triângulos ×
        âncoras a até VIEW_RADIUS em (x, z) e as bases dos terrenos a até VIEW_RADIUS, até VIEW_CAP = 600.000 (R-A16b: as bases
        se veem da praça e da zona 1, então a vista conta o pior caso delas, e o teto sobe de 350.000 para 450.000; R-A16c: com
        as fachadas das lojas a zona 1 passou de 450.000 por pouco, e o teto vai a 500.000 até o teste no celular do dono decidir;
        R-A16d: com os itens das vitrines (Task 18b) e o resto das bases em 3D (Task 27) o teto vai a 600.000). O miúdo (flor, arbusto,
        cone: Config.Details) some da tela a 195 studs e só conta até lá, e o de dentro das lojas (o atributo CullAt), a 175;
    (b) o mapa todo dentro dos muros, até 1.312.000 (R-A16d; era 1.000.000, 1.200.000 e 1.250.000; as entradas das zonas, #91, são os marcos da
        avenida: 34.000 a mais no mapa todo e 10.000 na pior vista, que vê uma ou duas de cada vez);
    (c) a malha guardada (o Roblox guarda a malha de um modelo uma vez: a soma dos triângulos de cada modelo diferente usado),
        até 500.000 (R-A16d dizia 400.000; as 7 máquinas de dinheiro e as 7 esteiras mais pesadas ao mesmo tempo somam 145.000, e só
        se as 7 bases tiverem as mais caras: a tela recebe só os modelos das bases que existem, ModelNames.ServerOnly); #91 leva a 540.000: as seis
        entradas guardam o nome em duas línguas (21.000 de letras) e a tela desenha uma só (seen_triangles). O pacote de 24/12 (cinco letreiros
        em 3D, carro-forte, casas por dentro, estante, enfeites da rua) levou a 600.000: é memória guardada uma vez, não é desenho por quadro. O de
        25/12 leva (b) a 1.700.000 e (c) a 850.000, as seis lojas de 28/12 levam (c) a 890.000 e os painéis de líderes, a 903.000 (MAP_CAP e MESH_CAP, com a conta ao lado deles);
    (d) o horizonte fora dos muros (montanhas, vulcão, torres, árvores distantes e o farol), até 250.000.
    R-A16d (os tetos de agora): a malha guardada custa memória uma vez, não a cada quadro, e o Roblox simplifica sozinho as
    MeshParts de longe (LOD automático); o teste no celular do dono na próxima publicação decide, e os gráficos baixos
    (LowGfx) são a saída se pesar. Os modelos continuam enxutos.
    As bases: o PlotBuilder põe na hora, em cada um dos 7 terrenos (dentro dos muros), a Casa<n> do nível (o modelo do
    Blender, quando existe), a Porta, o Cofre e uma Trava<Id> por vaga (até 4); não são âncoras do gerador. Pior caso: a casa mais
    pesada e a trava mais pesada em todas as vagas, no lugar de cada terreno; contam em (a), (b) e (c). Task 27: também a cerca mais pesada (Cerca1 a 3, com as folhas do portão dela, o Portao1 a 3), a máquina de dinheiro mais
    pesada (Maquina1 a 15) e a esteira mais pesada (Esteira1 a 15), em (a), (b) e (c) (em (c), as 7
    mais pesadas de cada, uma por base). De longe (Config.FX.Near) o miúdo das duas e do portão, o cofre e as travas somem da tela, e (a) conta assim. Com a casa por dentro (Config.Home) o cofre e a máquina saem
    da rua, e no lugar dela entra o jardinzinho do canto. A mensagem de erro mostra
    o pior ponto de cada vista ("pior por zona": triângulos, x, z) e o pior de todos ("pior"). Task 35: os bichinhos
    da tela (os bandos de pombos e os caranguejos de Map.Critters e os cachorros e gatos dos pedestres) também contam em (a),
    (b) e (c). O Roblox ainda simplifica de longe (RenderFidelity automática) e não desenha o que está fora da tela."""
    ws = _workspace(tmp_path)
    numbers = _budget_numbers(ws)
    worst, inside, unique, outside = numbers["pior por zona"], numbers["dentro"], numbers["malha"], numbers["horizonte"]
    assert all(v[0] <= VIEW_CAP for v in worst.values()), numbers  # R-A16d, do pior ponto de cada vista
    assert inside <= MAP_CAP, numbers  # o mapa todo de perto ao mesmo tempo, que não acontece: a vista é a conta (a)
    assert unique <= MESH_CAP, numbers
    assert outside <= 250000, numbers


def _low_gfx():
    """Config.LowGfx (o corte dos modelos 3D com "gráficos leves", StarterPlayerScripts/ModelCull e Shared/CullRules): os dois degraus."""
    block = re.search(r"^Config\.LowGfx = \{(.*?)^\}", _config(), re.M | re.S).group(1)
    numbers = lambda text: {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", text)}  # noqa: E731
    return numbers(re.sub(r"\w+ = \{[^}]*\}", "", block)), numbers(re.search(r"More = \{([^}]*)\}", block).group(1))


def _shop_fronts(ws):
    """{âncora: a fachada da loja dela}, de tudo o que está dentro de uma loja. Com "gráficos leves" o ModelCull apaga a loja INTEIRA junto com a fachada
    (cull_tela_spec: o item da vitrine, que gira e por isso não sai do mapa, fica apagado): o marco do telhado, o letreiro, a peça viva e os itens
    não são desenhados numa loja que já sumiu. Os nomes são os do script: a fachada tem de ser uma FRONTS, numa pasta de SHOPS."""
    with open(os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts", "ModelCull.luau"), encoding="utf-8") as f:
        script = f.read()
    names = {k: set(re.findall(r"(\w+) = true", re.search(rf"^local {k} = \{{([^}}]*)\}}", script, re.M).group(1))) for k in ("FRONTS", "SHOPS")}
    fronts = {}
    for folder in ws.findall("Item"):
        if _name(folder) in names["SHOPS"]:
            for shop in folder.findall("Item"):
                front = [m for m in shop.findall("Item") if _name(m) in names["FRONTS"] and "Model3D" in _attrs(m)]
                assert len(front) == 1, _name(shop)  # toda loja some inteira, as novas também
                fronts.update({m: front[0] for m in _anchored(shop)})
    return fronts


def test_low_gfx_cull_draws_about_one_view(tmp_path):
    """Revisão final da parte A, I3: com "gráficos baixos" a tela tira do mapa o clone de cada âncora mais longe da câmera que
    ModelCullRange (o mesmo raio VIEW_RADIUS da conta por vista acima), ou SizeFactor vezes o tamanho do modelo, o que for maior;
    as âncoras com peça que se mexe (Pivot_<Rótulo>) ficam sempre. O que é de dentro de uma loja (o atributo CullAt) e o miúdo
    (Config.Details) somem antes, com qualquer gráfico. O que está dentro de uma loja some com a fachada dela, até o que se mexe
    (_shop_fronts): sem isto a conta somava, de longe, o telhado e os itens de lojas que a tela já apagou. A mesma conta do CullRules (Rule, Range e Cullable), feita aqui com o
    maior lado da caixa do models.json na escala da âncora: de cada centro de zona, os triângulos das âncoras que continuam na
    tela ficam no teto por vista (600.000, R-A16d) e bem abaixo do mapa todo (no máximo 60% dele), e o raio é o da conta por
    vista. As bases e os bichinhos não são âncoras e não entram (a conta por vista acima já os soma). O segundo degrau (More), que
    só o automático liga (Config.AutoGfx), corta mais perto e nunca desenha mais que o primeiro."""
    low, more = _low_gfx()
    assert low["ModelCullRange"] == VIEW_RADIUS, low
    assert 150 <= more["ModelCullRange"] < low["ModelCullRange"] and 4 <= more["SizeFactor"] < low["SizeFactor"], more
    tiny = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", re.search(r"^Config\.Details = \{([^}]*)\}", _config(), re.M).group(1))}
    ws = _workspace(tmp_path)
    stats = _models_json()
    centres = _zone_centres()
    rows, where, fronts = [], {}, _shop_fronts(ws)
    assert len({id(f) for f in fronts.values()}) == len(common.SHOPS) + len(small_shops.SHOPS) + 2  # o museu e o banco
    for m in _anchored(ws):
        attrs = _attrs(m)
        if attrs["Model3D"] in PENDING_MODELS:
            continue
        row = stats[attrs["Model3D"]]
        scale = attrs.get("Model3DScale", 1)
        scale = max(scale) if isinstance(scale, tuple) else scale
        size = max(row["max"][i] - row["min"][i] for i in range(3)) * scale
        keep = any(k.startswith("Pivot_") for k in attrs) and not attrs.get("CullMoves")  # CullMoves: quem anima guarda as peças (o porco)
        x, _, z = _pos(_kids(m)["Anchor"])
        size = max(size, attrs.get("CullSize", 0))  # CullSize: some com o que está preso nela (as torres da tirolesa, com o cabo)
        if "CullAt" in attrs:
            reach = (attrs["CullAt"],) * 2
        elif size <= tiny["Size"]:
            reach = (max(tiny["ModelCullRange"], tiny["SizeFactor"] * size),) * 2
        else:
            reach = tuple(max(cut["ModelCullRange"], cut["SizeFactor"] * size) for cut in (low, more))
        where[m] = (x, z, reach)
        rows.append((x, z, seen_triangles(row), reach, keep, fronts.get(m)))
    total = sum(r[2] for r in rows)
    near = lambda x, z, reach, cx, cz, step: math.hypot(x - cx, z - cz) <= reach[step]  # noqa: E731
    drawn, least = ({n: sum(t for x, z, t, reach, keep, front in rows
                            if (front is None or near(*where[front], cx, cz, step)) and (keep or near(x, z, reach, cx, cz, step)))
                     for n, (cx, cz) in centres.items()} for step in (0, 1))
    assert all(v <= 600000 for v in drawn.values()), (drawn, total)
    assert max(drawn.values()) <= 0.6 * total, (drawn, total)
    assert all(least[n] < v for n, v in drawn.items()) and sum(least.values()) <= 0.85 * sum(drawn.values()), (least, drawn)


def test_shop_sign_text_kept(tmp_path):
    ws = _workspace(tmp_path)
    shops = [i for i in _walk(ws) if i.get("class") == "Model" and "ShopId" in _attrs(i) and _name(i) in common.SHOPS]
    assert len(shops) == 5
    for shop in shops:
        sid = _name(shop)
        holders = [c for c in shop.findall("Item") if c.get("class") == "Model" and _attrs(c).get("Model3D") == letreiros.model_name(sid)]
        assert len(holders) == 1, sid
        holder = holders[0]
        sign = _kids(holder)["Sign"]
        gui = sign.find("Item[@class='SurfaceGui']")
        assert gui is not None and gui.find("Item[@class='TextLabel']") is not None, sid  # o texto fica na peça em blocos
        assert _attrs(gui)["BlockOnly"] is True, sid  # e sai quando o letreiro de letras 3D chega (Swaps)
        assert _attrs(gui.find("Item[@class='TextLabel']"))["TextKey"] == f"SIGN_{sid}"
        ghost = _kids(holder)["Anchor"]
        s = shops_mod.SIDE[sid]
        gx, gy, gz = _pos(ghost)
        # Task 16c: a 1,5 da frente no desenho (d = 3; no Quiosque, 2,25), no topo do telhado (20,2); o letreiro novo já nasce no
        # tamanho da loja (letreiros.py), sem escala
        k = shops_mod.S2[sid]
        assert gx == shops_mod.center_x(sid) and abs(gz - s * (shops_mod.EDGE + 2.25 * k)) < 1e-6 and abs(gy - 20.2) < 1e-6, (sid, gx, gy, gz)
        assert _attrs(holder).get("Model3DScale", 1) == 1, sid
        sx, sy, sz = _pos(sign)
        assert abs(sx - gx) < 1e-6 and abs(sz - gz) < 1e-6 and sy > gy, sid  # a placa sobe do telhado, no mesmo eixo
        assert "Hitbox" not in _kids(holder), sid  # a placa fica no telhado: sem colisão
        assert not any(_flag(p, "CanCollide") for p in _parts(holder)), sid
        assert shop.findall("Item[@class='Part']"), sid


def test_shop_signs_clear_of_neighbours_and_arches(tmp_path):
    """Os letreiros das lojas (até 80 de largura; a placa em blocos tem 52) não encostam no da loja do lado nem nos arcos das zonas."""
    ws = _workspace(tmp_path)
    stats = _models_json()
    arches = {a["model"] for a in placas.ARCHES.values()}
    big = {letreiros.model_name(sid) for sid in common.SHOPS}
    signs = []
    for m in _anchored(ws):
        name = _attrs(m)["Model3D"]
        if name in big or name in arches:
            ghost = next(p for p in _parts(m) if _name(p) == "Anchor")
            place, axes, _ = _box(ghost)
            k = _attrs(m).get("Model3DScale", 1)
            corners = [[place[i] + k * (stats[name][ex][0] * axes[0][i] + stats[name][ez][2] * axes[2][i]) for i in (0, 2)]
                       for ex in ("min", "max") for ez in ("min", "max")]
            lo, hi = [min(c[i] for c in corners) for i in (0, 1)], [max(c[i] for c in corners) for i in (0, 1)]
            signs.append((name, lo, hi))  # o retângulo no chão, virado como a âncora (o letreiro não é igual dos dois lados)
    assert sum(1 for s in signs if s[0] in big) == 5 and sum(1 for s in signs if s[0] in arches) == 6  # um arco por zona aberta
    for i, a in enumerate(signs):
        for b in signs[i + 1:]:
            if a[0] in arches and b[0] in arches:
                continue
            gap_x, gap_z = (max(a[1][i] - b[2][i], b[1][i] - a[2][i]) for i in (0, 1))
            assert gap_x >= 5 or gap_z >= 5, (a[0], b[0], gap_x, gap_z)


# ---------------------------------------------------------------- montanhas, mesas e morros do horizonte (fase 3, Task 10)

MOUNTAIN_RATIOS = {1: 1.6, 2: 2.2, 3: 3.0}  # MontanhaPedra<k> / MontanhaNeve<k>: largura / altura da silhueta
MOUNTAIN_NAMES = {f"Montanha{kind}{k}" for kind in ("Pedra", "Neve") for k in MOUNTAIN_RATIOS} | {"Mesa", "Morro"}


def _yaw(item):
    """Giro em Y (graus) de uma peça: o eixo X local no mundo é (cos, 0, -sen)."""
    _, axes, _ = _box(item)
    return math.degrees(math.atan2(-axes[0][2], axes[0][0]))


def _outside_walls(xs, zs):
    return max(zs) <= -EDGE_WALLS["Side"] or min(zs) >= EDGE_WALLS["Side"] or max(xs) <= EDGE_WALLS["West"] \
        or min(xs) >= EDGE_WALLS["East"]


def test_mountains_are_anchors(tmp_path):
    """Toda montanha (Mountain e MountainCap, as cumeeiras), mesa (Mesa) e morro do horizonte fica dentro de uma âncora:
    MontanhaPedra<k> ou MontanhaNeve<k> (k pela largura/altura mais perto; Neve se tem ponta), Morro (as de grama) e Mesa,
    escala w / 100, girada para a largura do modelo (X) cruzar a cumeeira e o ombro ficar do lado do ombro em blocos. A
    âncora e o modelo inteiro (a caixa do models.json, escalada e girada) ficam fora dos muros, sem Hitbox. Nenhuma âncora
    dentro de outra (os morros em volta do vulcão continuam blocos dentro da âncora Vulcao), menos o vendedor do Ferro-Velho, que
    a cena da loja procura dentro do Map.JunkShop: o Swaps troca cada uma por conta própria (tests/swapinner_spec.luau)."""
    ws = _workspace(tmp_path)
    stats = _models_json()
    loose = []

    def visit(item, anchored):
        anchored = anchored or (item.get("class") == "Model" and "Model3D" in _attrs(item))
        if item.get("class") in PART_CLASSES and _name(item) in ("Mountain", "MountainCap", "Mesa") and not anchored:
            loose.append((_name(item), _pos(item)))
        for child in item.findall("Item"):
            visit(child, anchored)

    sky = _kids(_kids(ws)["Map"])["Skyline"]
    visit(sky, False)  # (as mesas de pedra da zona 3, dentro dos muros, são do world.py: test_desert_mesas_are_anchors)
    assert loose == [], loose[:10]
    for m in _anchored(ws):
        inner = [i for i in _walk(m) if i is not m and i.get("class") == "Model" and "Model3D" in _attrs(i)]
        nested = [("OnibusSucata", "Vendor", "GambaSucata")] if _name(m) == "JunkShop" else []
        assert [(_attrs(m)["Model3D"], _name(i), _attrs(i)["Model3D"]) for i in inner] == nested, _name(m)

    holders = [m for m in _anchored(sky) if _attrs(m)["Model3D"] in MOUNTAIN_NAMES]
    used = {}
    for m in holders:
        attrs = _attrs(m)
        name, scale = attrs["Model3D"], attrs.get("Model3DScale", 1)
        used[name] = used.get(name, 0) + 1
        kids = [c for c in m.findall("Item") if c.get("class") in PART_CLASSES]
        ghost = next(p for p in kids if _name(p) == "Anchor")
        assert "Hitbox" not in [_name(p) for p in kids], name
        ax, ay, az = _pos(ghost)
        yaw = _yaw(ghost)
        if name == "Mesa":
            base = next(p for p in kids if _name(p) == "Mesa")  # o bloco de baixo: largura w
            assert abs(scale - _size(base)[0] / 100) < 1e-6, (name, scale, _size(base))
            assert abs((yaw - _yaw(base) + 180) % 360 - 180) < 1e-3, (name, yaw, _yaw(base))
            assert attrs["Color_Sand"] and attrs["Color_SandLow"] and attrs["Color_SandHigh"], attrs
        else:
            ridges = [p for p in kids if _name(p) == "Mountain"]
            main, shoulder = ridges[:2], ridges[2:4]
            w, h = 2 * _size(main[0])[2], _size(main[0])[1]
            grass = _prop(main[0], "Material").text == "1280"
            capped = any(_name(p) == "MountainCap" for p in kids)
            k = min(MOUNTAIN_RATIOS, key=lambda j: abs(MOUNTAIN_RATIOS[j] - w / h))
            want = "Morro" if grass else f"Montanha{'Neve' if capped else 'Pedra'}{k}"
            assert name == want, (name, want, round(w, 1), round(h, 1), grass, capped)
            assert abs(scale - w / 100) < 1e-6, (name, scale, w)
            # a largura do modelo (X local) cruza a cumeeira (X local da cunha): 90 graus entre os dois
            assert abs((yaw - _yaw(main[0])) % 180 - 90) < 1e-3, (name, yaw, _yaw(main[0]))
            # o ombro (a cumeeira menor) fica no +X do modelo, como no desenho do Blender
            sx, _, sz = _pos(shoulder[0])
            r = math.radians(yaw)
            assert (sx - ax) * math.cos(r) - (sz - az) * math.sin(r) > 0, (name, (ax, az), (sx, sz), yaw)
            label = "Grass" if grass else "Rock"
            c = _color(main[0])
            block = ((c >> 16) & 255, (c >> 8) & 255, c & 255)
            assert all(abs(a - b) <= 0.07 * max(block) + 1 for a, b in zip(attrs[f"Color_{label}"], block)), (attrs, block)
            if capped:
                assert "Color_Snow" in attrs, (name, attrs)
        # todo Color_<Rótulo> da âncora pinta peças que o modelo tem
        labels = {p.split("_")[0] for p in stats[name]["parts"]}
        for key in attrs:
            if key.startswith("Color_"):
                assert key[6:] in labels, (name, key, sorted(labels))
        # a caixa do modelo (escalada e girada) inteira fora dos muros
        row = stats[name]
        r = math.radians(yaw)
        xs, zs = [], []
        for u in (row["min"][0], row["max"][0]):
            for v in (row["min"][2], row["max"][2]):
                xs.append(ax + scale * (u * math.cos(r) + v * math.sin(r)))
                zs.append(az + scale * (-u * math.sin(r) + v * math.cos(r)))
        assert _outside_walls(xs, zs), (name, (round(ax), round(az)), round(min(xs)), round(max(xs)), round(min(zs)), round(max(zs)))
        assert ay < 0, (name, ay)  # o pé fica um pouco enterrado
        assert scale * row["longest"] < 1000, (name, scale)  # MeshPart: até 2.048 studs por eixo
    assert used.get("Mesa") == 8, used
    assert used.get("Morro", 0) >= 15, used
    assert sum(v for n, v in used.items() if n.startswith("MontanhaNeve")) >= 20, used
    assert sum(v for n, v in used.items() if n.startswith("MontanhaPedra")) >= 10, used


# ---------------------------------------------------------------- casas e prédios dos biomas (fase 3, Task 11)

import buildings  # noqa: E402

FLOOR = common.TERRAIN["Top"] - 0.1  # decor.FLOOR: o pé das coisas no chão de terreno
# peça do corpo em blocos -> (nome do Model da âncora, modelos possíveis)
BUILDING_PARTS = {"HouseBody": ("House", buildings.HOUSES), "Mansion": ("Mansion", ("Mansao",)),
                  "Tower": ("NeonTower", buildings.TOWERS["neon"])}


def _anchor_of(root):
    """[(peça, o Model da âncora mais perto acima dela ou None)] para todas as peças de root."""
    out = []

    def visit(item, holder):
        if item.get("class") == "Model" and "Model3D" in _attrs(item):
            holder = item
        if item.get("class") in PART_CLASSES:
            out.append((item, holder))
        for c in item.findall("Item"):
            visit(c, holder)

    visit(root, None)
    return out


def _in_part_box(q, part, slack=1e-3):
    p, axes, half = _box(part)
    return all(abs(sum((q[i] - p[i]) * axes[k][i] for i in range(3))) <= half[k] + slack for k in range(3))


def _rgb(item):
    c = _color(item)
    return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


def _near(a, b, k=0.07):
    return all(abs(x - y) <= k * max(b) + 1 for x, y in zip(a, b))


def _front(ghost):
    """O rumo (x, z) da frente do modelo (o -Z local da Anchor) no mundo."""
    _, axes, _ = _box(ghost)
    return -axes[2][0], -axes[2][2]


def _check_solids(holder, model, scale):
    """Cada caixa de buildings.solid_boxes(model) tem a sua Hitbox: escalada e posta no frame da Anchor."""
    ghost = _kids(holder)["Anchor"]
    g, axes, _ = _box(ghost)
    hits = [p for p in _parts(holder) if _name(p) == "Hitbox"]
    want = buildings.solid_boxes(model)
    assert len(hits) == len(want), (model, len(hits), len(want))
    for cx, cy, cz, sx, sy, sz, rnd in want:
        c = [g[i] + axes[0][i] * cx * scale + axes[1][i] * cy * scale + axes[2][i] * cz * scale for i in range(3)]
        size = (sy * scale, sx * scale, sx * scale) if rnd else (sx * scale, sy * scale, sz * scale)
        found = [h for h in hits if all(abs(a - b) < 1e-3 for a, b in zip(_pos(h), c))
                 and all(abs(a - b) < 1e-3 for a, b in zip(_size(h), size))]
        assert found, (model, (cx, cy, cz), [round(v, 2) for v in c], size)


def test_houses_are_anchors_with_hitbox(tmp_path):
    """Toda casa (HouseBody), mansão (Mansion) e prédio de neon (Tower) fica dentro de uma âncora: modelo pela forma, escala
    pela altura (o corpo do modelo na escala da âncora é o corpo em blocos), frente para a pista, cores da versão em blocos;
    só a Hitbox colide, e a Hitbox cobre o corpo (uma por caixa de buildings.solid_boxes)."""
    ws = _workspace(tmp_path)
    mp = _kids(ws)["Map"]
    loose, seen = [], {}
    for p, holder in _anchor_of(mp):
        part = _name(p)
        if part not in BUILDING_PARTS:
            continue
        label, models = BUILDING_PARTS[part]
        if holder is None or _name(holder) != label:
            loose.append((part, _pos(p)))
            continue
        attrs = _attrs(holder)
        model, scale = attrs["Model3D"], attrs.get("Model3DScale", 1)
        assert model in models, (part, model)
        seen[model] = seen.get(model, 0) + 1
        for k in _parts(holder):
            if _name(k) == "Hitbox":
                assert _flag(k, "CanCollide") and not _flag(k, "CanTouch") and _flag(k, "CanQuery"), model
            else:
                assert not _flag(k, "CanCollide"), (model, _name(k))
        hits = [k for k in _parts(holder) if _name(k) == "Hitbox"]
        assert any(all(_in_part_box(q, h) for q in _corners(p)) for h in hits), (model, _pos(p))  # a Hitbox cobre o corpo
        W, H, D = buildings.MODELS[model]["body"]
        assert all(abs(a - b) < 1e-3 for a, b in zip(_size(p), (W * scale, H * scale, D * scale))), (model, _size(p), scale)
        ghost = _kids(holder)["Anchor"]
        gx, gy, gz = _pos(ghost)
        bx, by, bz = _pos(p)
        assert abs(gx - bx) < 1e-6 and abs(gz - bz) < 1e-6 and abs(gy - FLOOR) < 1e-6, (model, (gx, gy, gz), (bx, bz))
        assert abs(by - _size(p)[1] / 2 - FLOOR) < 1e-6, (model, by)
        fx, fz = _front(ghost)
        assert abs(fx) < 1e-6 and fz * (-1 if gz > 0 else 1) > 0.999, (model, gz, (fx, fz))  # a frente olha a pista
        _check_solids(holder, model, scale)
        assert "Color_Parede" in attrs and "Color_Telhado" in attrs, (model, attrs)
        assert _near(attrs["Color_Parede"], _rgb(p)), (model, attrs["Color_Parede"], _rgb(p))
        if part == "HouseBody":
            assert "Color_Porta" in attrs, attrs
            roof = next(k for k in _parts(holder) if _name(k) == "Roof")
            assert _near(attrs["Color_Telhado"], _rgb(roof)), (attrs["Color_Telhado"], _rgb(roof))
        if part == "Tower":
            assert "Color_Faixa" in attrs and "Color_Janela" in attrs, attrs
        labels = {q.split("_")[0] for q in _models_json()[model]["parts"]}
        assert {k[6:] for k in attrs if k.startswith("Color_")} <= labels, (model, attrs, labels)
    assert loose == [], loose[:10]
    # eram 15: em 27/12 a Pata Suja entrou no lugar de quatro (duas da fileira da frente e duas da de trás)
    assert sum(seen.get(n, 0) for n in buildings.HOUSES) >= 11 and all(seen.get(n) for n in buildings.HOUSES), seen
    assert seen.get("Mansao", 0) >= 3, seen
    assert sum(seen.get(n, 0) for n in buildings.TOWERS["neon"]) >= 12 and all(seen.get(n) for n in buildings.TOWERS["neon"]), seen


def test_neon_blade_signs_stay_blocks(tmp_path):
    """A placa de bandeira dos prédios de neon (o texto do jogo) fica fora da âncora do prédio, na âncora da moldura dela
    (LetreiroNeon, Task 21: o Swaps esconde o bloco e o texto continua), e encosta nas lajes do modelo: a ponta de dentro fica
    na frente das lajes (PLATE_OUT da caixa do corpo, na escala)."""
    ws = _workspace(tmp_path)
    mp = _kids(ws)["Map"]
    towers = [h for h in _anchored(mp, {"NeonTower"})]
    blades = [(p, holder) for p, holder in _anchor_of(mp) if _name(p) == "BladeSign"]
    # eram 6: desde 25/12, no máximo um letreiro forte por fachada (builder/neon_chao.py), e o prédio de um dos dois que ficaram deu lugar à Pé de Vento em 27/12
    assert len(blades) == 1, len(blades)
    for p, holder in blades:
        assert holder is not None and _attrs(holder)["Model3D"] == "LetreiroNeon", _pos(p)
        assert p.find("Item[@class='SurfaceGui']") is not None
        x, _, z = _pos(p)
        t = min(towers, key=lambda h: math.hypot(_pos(_kids(h)["Anchor"])[0] - x, _pos(_kids(h)["Anchor"])[2] - z))
        body = next(k for k in _parts(t) if _name(k) == "Tower")
        scale = _attrs(t).get("Model3DScale", 1)
        bx, _, bz = _pos(body)
        w, _, d = _size(body)
        side = 1 if bz > 0 else -1
        plates = bz - side * (d / 2 + buildings.PLATE_OUT * scale)  # a frente das lajes, do lado da pista
        zs = [q[2] for q in _corners(p)]
        inner = max(zs) if side > 0 else min(zs)
        assert abs(inner - plates) < 0.06, (round(inner, 3), round(plates, 3))
        assert abs(x - bx) <= w / 2, (x, bx, w)


SKY_TOWERS = {"TorreHorizonte", "PredioFinanceiro1", "PredioFinanceiro2"}


def _model_box_world(ghost, name, scale):
    """xs, zs dos cantos da caixa do models.json do modelo, escalada e girada pela Anchor."""
    row = _models_json()[name]
    g, axes, _ = _box(ghost)
    xs, zs = [], []
    for u in (row["min"][0], row["max"][0]):
        for v in (row["min"][2], row["max"][2]):
            xs.append(g[0] + scale * (u * axes[0][0] + v * axes[2][0]))
            zs.append(g[2] + scale * (u * axes[0][2] + v * axes[2][2]))
    return xs, zs


def test_far_towers_are_anchors(tmp_path):
    """Os prédios do horizonte (skyline.tower) viram âncoras sem Hitbox: as torres escuras de neon da zona 4 o TorreHorizonte,
    as de vidro do Centro Financeiro o PredioFinanceiro<k> (altura/largura mais perto); escala pela altura do bloco, frente
    para a pista, modelo inteiro fora dos muros."""
    ws = _workspace(tmp_path)
    sky = _kids(_kids(ws)["Map"])["Skyline"]
    loose, used = [], {}
    for p, holder in _anchor_of(sky):
        if _name(p) != "FarTower":
            continue
        if holder is None or _name(holder) != "SkyTower":
            loose.append(_pos(p))
            continue
        attrs = _attrs(holder)
        name, scale = attrs["Model3D"], attrs.get("Model3DScale", 1)
        used[name] = used.get(name, 0) + 1
        glass = any(_name(k) == "FarTowerBand" and _prop(k, "Material").text == "1568" for k in _parts(holder))
        w, h, _ = _size(p)
        assert name == (buildings.tower_model("glass", w, h) if glass else "TorreHorizonte"), (name, glass, w, h)
        assert abs(scale - h / buildings.MODELS[name]["body"][1]) < 1e-6, (name, scale, h)
        assert "Hitbox" not in [_name(k) for k in _parts(holder)], name
        ghost = _kids(holder)["Anchor"]
        gx, gy, gz = _pos(ghost)
        px, py, pz = _pos(p)
        assert abs(gx - px) < 1e-5 and abs(gz - pz) < 1e-5 and abs(gy - (py - h / 2)) < 1e-5, (name, _pos(ghost), _pos(p))
        fx, fz = _front(ghost)
        assert fz * (-1 if gz > 0 else 1) > 0.999, (name, gz, fz)
        assert "Color_Parede" in attrs, attrs
        xs, zs = _model_box_world(ghost, name, scale)
        assert _outside_walls(xs, zs), (name, round(gx), round(gz))
    assert loose == [], loose[:5]
    assert used.get("TorreHorizonte", 0) >= 10 and used.get("PredioFinanceiro1") and used.get("PredioFinanceiro2"), used


def test_desert_mesas_are_anchors(tmp_path):
    """R-A13: as mesas de arenito do Deserto, dentro dos muros (world.py: a mesa grande, Mesa, e o morrote, Butte), viram
    âncoras do modelo Mesa (escala largura/100, o giro do bloco de baixo, as faixas nas cores dos blocos) com Hitboxes
    dentro da caixa do modelo; os blocos não colidem."""
    ws = _workspace(tmp_path)
    mp = _kids(ws)["Map"]
    sky = _kids(mp)["Skyline"]
    sky_parts = {id(p) for p in _parts(sky)}
    holders = []
    for p, holder in _anchor_of(mp):
        if _name(p) not in ("Mesa", "Butte") or id(p) in sky_parts:
            continue
        assert holder is not None and _attrs(holder)["Model3D"] == "Mesa", (_name(p), _pos(p))
        if holder not in holders:
            holders.append(holder)
    assert len(holders) >= 3, len(holders)
    stats = _models_json()
    for m in holders:
        attrs = _attrs(m)
        scale = attrs["Model3DScale"]
        blocks = [k for k in _parts(m) if _name(k) in ("Mesa", "Butte")]
        base = max(blocks, key=lambda k: _size(k)[0])
        assert abs(scale - _size(base)[0] / 100) < 1e-6, (scale, _size(base))
        ghost = _kids(m)["Anchor"]
        assert abs((_yaw(ghost) - _yaw(base) + 180) % 360 - 180) < 1e-3, (_yaw(ghost), _yaw(base))
        gx, gy, gz = _pos(ghost)
        assert _inside_walls(gx, gz) and abs(gy - FLOOR) < 1e-6, (gx, gy, gz)
        assert {"Color_SandLow", "Color_Sand", "Color_SandHigh"} <= set(attrs), attrs
        hits = [k for k in _parts(m) if _name(k) == "Hitbox"]
        assert hits
        row = stats["Mesa"]
        _, axes, _ = _box(ghost)
        for k in _parts(m):
            if _name(k) == "Hitbox":
                assert _flag(k, "CanCollide") and not _flag(k, "CanTouch"), "Hitbox"
                for q in _corners(k):  # dentro da caixa do modelo (no frame da âncora)
                    u = (q[0] - gx) * axes[0][0] + (q[2] - gz) * axes[0][2]
                    v = (q[0] - gx) * axes[2][0] + (q[2] - gz) * axes[2][2]
                    assert row["min"][0] * scale <= u <= row["max"][0] * scale and row["min"][2] * scale <= v <= row["max"][2] * scale
                    assert q[1] <= gy + row["max"][1] * scale + 1e-3
            else:
                assert not _flag(k, "CanCollide"), _name(k)
        assert any(_in_part_box(_pos(base), h) for h in hits)  # a Hitbox pega o miolo da mesa


def test_far_trees_are_anchors(tmp_path):
    """R-A13: as árvores do horizonte (skyline.far_tree e far_pine) viram âncoras ArvoreRedonda e Pinheiro, sem Hitbox, na
    altura da versão em blocos, fora dos muros."""
    ws = _workspace(tmp_path)
    sky = _kids(_kids(ws)["Map"])["Skyline"]
    stats = _models_json()
    loose, used = [], {}
    for p, holder in _anchor_of(sky):
        if _name(p) not in ("FarTrunk", "FarLeaves", "FarPine"):
            continue
        if holder is None:
            loose.append((_name(p), _pos(p)))
            continue
        name = _attrs(holder)["Model3D"]
        assert name == ("Pinheiro" if _name(p) == "FarPine" else "ArvoreRedonda"), (_name(p), name)
    for m in _anchored(sky, {"Tree"}):
        attrs = _attrs(m)
        name, scale = attrs["Model3D"], attrs.get("Model3DScale", 1)
        used[name] = used.get(name, 0) + 1
        assert "Hitbox" not in [_name(k) for k in _parts(m)], name
        assert not any(_flag(k, "CanCollide") for k in _parts(m)), name
        ghost = _kids(m)["Anchor"]
        gy = _pos(ghost)[1]
        top = max(q[1] for k in _parts(m) if _name(k) != "Anchor" for q in _corners(k))
        assert abs(stats[name]["max"][1] * scale - (top - gy)) <= 0.12 * (top - gy), (name, scale, top - gy)
        xs, zs = _model_box_world(ghost, name, scale)
        assert _outside_walls(xs, zs), (name, _pos(ghost))
    assert loose == [], loose[:5]
    assert used.get("ArvoreRedonda", 0) >= 60 and used.get("Pinheiro", 0) >= 10, used


# ---------------------------------------------------------------- barcos e píer da Praia (fase 3, Task 12)

BOAT_MODELS = set(boats.BOATS)
BOAT_PARTS = ("Boat", "Kayak", "Duck", "Pier")  # o começo do nome das peças em blocos dos barcos e do píer
BEACH = common.MAP["AvenueStartX"] + common.MAP["ZoneLength"], common.MAP["AvenueStartX"] + 2 * common.MAP["ZoneLength"]
SEA_MARGIN = 8  # Config.Terrain.Beach.Margin: areia seca nas pontas da zona
BOARDWALK_TOP = 0.6  # topo da passarela de madeira que vem da calçada (o tabuado do píer fica no mesmo nível)


def _hitbox_points(hit, step=1.0):
    """Pontos (x, z) da pegada de uma Hitbox (bordas incluídas), de step em step."""
    p, axes, half = _box(hit)
    flat = [j for j in range(3) if abs(axes[j][1]) < 0.5]
    a, b = flat
    na, nb = max(1, math.ceil(2 * half[a] / step)), max(1, math.ceil(2 * half[b] / step))
    out = []
    for i in range(na + 1):
        for k in range(nb + 1):
            u, w = -half[a] + 2 * half[a] * i / na, -half[b] + 2 * half[b] * k / nb
            out.append((p[0] + u * axes[a][0] + w * axes[b][0], p[2] + u * axes[a][2] + w * axes[b][2]))
    return out


def _in_pond(x, z):
    return any(abs(x - px) <= sx / 2 and abs(z - pz) <= sz / 2 for px, pz, sx, sz in common.TERRAIN["Ponds"])


def _check_boxes(holder, model, scale=1.0):
    """Cada caixa de boats.solid_boxes(model) tem a sua Hitbox, posta no frame da Anchor; e só elas."""
    ghost = _kids(holder)["Anchor"]
    g, axes, _ = _box(ghost)
    hits = [p for p in _parts(holder) if _name(p) == "Hitbox"]
    want = boats.solid_boxes(model)
    assert len(hits) == len(want), (model, len(hits), len(want))
    for cx, cy, cz, sx, sy, sz, _ in want:
        c = [g[i] + axes[0][i] * cx * scale + axes[1][i] * cy * scale + axes[2][i] * cz * scale for i in range(3)]
        found = [h for h in hits if all(abs(a - b) < 1e-3 for a, b in zip(_pos(h), c))
                 and all(abs(a - b) < 1e-3 for a, b in zip(_size(h), (sx * scale, sy * scale, sz * scale)))]
        assert found, (model, [round(v, 2) for v in c])


def _piers(ws):
    """[(Model do píer, Hitbox, (x, z) da ponta da areia, (x, z) da ponta do mar, rumo (x, z) para o mar)]."""
    out = []
    for m in _anchored(ws):
        if _attrs(m)["Model3D"] != "Pier":
            continue
        hit = next(p for p in _parts(m) if _name(p) == "Hitbox")
        ghost = _kids(m)["Anchor"]
        _, axes, _ = _box(ghost)
        to_sea = (axes[2][0], axes[2][2])  # o +Z local da âncora
        p, _, half = _box(hit)
        land = (p[0] - to_sea[0] * half[2], p[2] - to_sea[1] * half[2])
        sea = (p[0] + to_sea[0] * half[2], p[2] + to_sea[1] * half[2])
        out.append((m, hit, land, sea, to_sea))
    return out


def test_boats_on_the_water(tmp_path):
    """Toda âncora de barco (Lancha, Veleiro, BarcoPesca, Caiaque, BoiaPato) boia no mar da Praia: a Anchor no nível da água,
    a pegada da Hitbox (a caixa do casco, boats.solid_boxes) toda em cima de água do terreno (coluna com água, o fundo de
    areia abaixo da quilha), dentro do mar da zona 2 e dos muros, fora dos lagos; com Bob = true (a Vida no mapa faz
    balançar) e Color_Casco (a cor do casco em blocos) nos que repintam o casco. Os 4 barcos de hoje mais 6 (com caiaque e
    boia de pato) ficam longe da areia; os amarrados no píer, junto dele (test_pier_links_dry_sand_to_water)."""
    cols, cell = terrain_columns(tmp_path)
    ws = _workspace(tmp_path)
    found = [m for m in _anchored(ws) if _attrs(m)["Model3D"] in BOAT_MODELS]
    piers = _piers(ws)
    bad, free, kinds, free_kinds = [], 0, {}, set()
    for m in found:
        attrs = _attrs(m)
        model = attrs["Model3D"]
        kinds[model] = kinds.get(model, 0) + 1
        assert attrs.get("Bob") is True, (model, attrs)
        assert "Model3DScale" not in attrs, (model, attrs)
        ghost = _kids(m)["Anchor"]
        assert abs(_pos(ghost)[1] - common.TERRAIN["WaterTop"]) < 1e-6, (model, _pos(ghost))
        _check_boxes(m, model)
        hit = next(p for p in _parts(m) if _name(p) == "Hitbox")
        keel = _pos(hit)[1] - _size(hit)[1] / 2
        pts = _hitbox_points(hit)
        for x, z in pts:
            col = cols.get((math.floor(x / cell), math.floor(z / cell)))
            ok = (BEACH[0] + SEA_MARGIN < x < BEACH[1] - SEA_MARGIN and abs(z) < EDGE_WALLS["Side"] - 2 and not _in_pond(x, z)
                  and col is not None and col[2] == common.TERRAIN["WaterTop"] and col[0] is not False and col[0] < keel - 0.25)
            if not ok:
                bad.append((model, round(x, 1), round(z, 1), col))
                break
        if boats.BOATS[model]["casco"]:
            hull = next(p for p in _parts(m) if _name(p) in ("BoatHull", "KayakHull"))
            assert attrs.get("Color_Casco") == _rgb(hull), (model, attrs, _rgb(hull))
            assert "Casco" in {q.split("_")[0] for q in _models_json()[model]["parts"]}, model
        else:
            assert not any(k.startswith("Color_") for k in attrs), (model, attrs)
        moored = any(abs(_pos(hit)[0] - pier[0]) < 8 and abs(_pos(hit)[2] - pier[1]) < 14
                     for pier in [(_pos(h)[0], _pos(h)[2]) for _, h, _, _, _ in piers])
        if not moored:
            free += 1
            free_kinds.add(model)
            assert min(abs(z) for _, z in pts) >= common.TERRAIN["Shore"] + 15, (model, "perto da areia", _pos(hit))
    assert bad == [], bad[:10]
    assert set(kinds) == BOAT_MODELS, kinds  # os 5 modelos aparecem
    assert free >= 10 and {"Caiaque", "BoiaPato"} <= free_kinds, (free, free_kinds)
    assert len(found) == free + 2 * len(piers), (len(found), free, len(piers))
    # nenhum casco encosta em outro (nem no tabuado do píer)
    hits = [next(p for p in _parts(m) if _name(p) == "Hitbox") for m in found] + [h for _, h, _, _, _ in piers]
    for i, a in enumerate(hits):
        for b in hits[i + 1:]:
            assert not _overlap_xz(a, b), (_pos(a), _pos(b))


def _overlap_xz(a, b):
    """Se as pegadas (retângulos girados em Y) de duas peças se cruzam."""
    p, axes, half = _box(b)
    flat = [j for j in range(3) if abs(axes[j][1]) < 0.5]
    return _hits_rect(a, _corners(a), (p[0], p[2]), [(axes[j][0], axes[j][2]) for j in flat], [half[j] for j in flat])


def test_pier_links_dry_sand_to_water(tmp_path):
    """O píer (âncora Pier, 4 x 24) sai da areia seca e entra no mar: a ponta da areia fica em cima de areia seca do terreno
    (pelo menos 2 studs) e a do mar em cima de água (pelo menos 8); o tabuado (a Hitbox) fica no nível da passarela de madeira
    que vem da calçada e encosta nela; 2 barcos amarrados, um de cada lado, com a proa para o mar e um vão de água entre o
    casco e o tabuado. Sem Bob (o píer não balança)."""
    cols, cell = terrain_columns(tmp_path)
    ws = _workspace(tmp_path)
    piers = _piers(ws)
    assert 1 <= len(piers) <= 2, len(piers)
    p = boats.PIER
    boards = [q for q in _parts(ws) if _name(q) == "Boardwalk"]
    boat_models = [m for m in _anchored(ws) if _attrs(m)["Model3D"] in BOAT_MODELS]
    for m, hit, land, sea, to_sea in piers:
        attrs = _attrs(m)
        assert "Bob" not in attrs and "Model3DScale" not in attrs, attrs
        ghost = _kids(m)["Anchor"]
        assert abs(_pos(ghost)[1] - FLOOR) < 1e-6, _pos(ghost)
        _check_boxes(m, "Pier")
        assert abs(_pos(hit)[1] + _size(hit)[1] / 2 - BOARDWALK_TOP) < 1e-6, _pos(hit)
        assert abs(to_sea[0]) < 1e-6 and abs(abs(to_sea[1]) - 1) < 1e-6 and to_sea[1] * land[1] > 0, (to_sea, land)  # mar para fora
        # ao longo do meio do tabuado, da areia para o mar: areia seca e depois água
        dry = wet = 0
        n = int(p["length"])
        for k in range(n + 1):
            x, z = land[0] + to_sea[0] * k, land[1] + to_sea[1] * k
            col = cols.get((math.floor(x / cell), math.floor(z / cell)))
            if col[2] is False and col[0] == common.TERRAIN["Top"]:
                assert wet == 0, ("areia depois da água", x, z)
                dry += 1
            elif col[2] == common.TERRAIN["WaterTop"]:
                wet += 1
            else:
                raise AssertionError(("nem areia seca nem água", x, z, col))
        assert dry >= 2 and wet >= 8, (dry, wet)
        # encosta na passarela de madeira, no mesmo nível
        touch = [b for b in boards if abs(_pos(b)[0] - _pos(hit)[0]) < 1.0 and abs(_pos(b)[1] + _size(b)[1] / 2 - BOARDWALK_TOP) < 1e-6
                 and abs(abs(_pos(b)[2]) + _size(b)[2] / 2 - abs(land[1])) <= 0.1]
        assert touch, ("passarela", land)
        # 2 barcos amarrados, um de cada lado, paralelos ao píer com a proa para o mar
        sides = []
        for b in boat_models:
            bh = next(q for q in _parts(b) if _name(q) == "Hitbox")
            bx, _, bz = _pos(bh)
            if abs(bx - _pos(hit)[0]) < 8 and abs(bz - _pos(hit)[2]) < 14:
                gap = abs(bx - _pos(hit)[0]) - _size(bh)[0] / 2 - p["width"] / 2
                assert 0.2 <= gap <= 1.0, (_attrs(b)["Model3D"], gap)
                assert min(abs(bz) - _size(bh)[2] / 2, abs(bz) + _size(bh)[2] / 2) >= min(abs(land[1]), abs(sea[1])), "fora do píer"
                _, baxes, _ = _box(_kids(b)["Anchor"])
                assert abs(baxes[2][0] - to_sea[0]) < 1e-6 and abs(baxes[2][2] - to_sea[1]) < 1e-6, "proa para o mar"
                sides.append(math.copysign(1, bx - _pos(hit)[0]))
        assert sorted(sides) == [-1, 1], sides


def test_boats_and_pier_only_hitboxes_collide(tmp_path):
    """Nos barcos e no píer só a Hitbox colide (com CanQuery para a linha de visão, sem toque); os blocos e a Anchor não. E
    nenhuma peça em blocos de barco ou de píer fica fora de uma âncora."""
    ws = _workspace(tmp_path)
    mp = _kids(ws)["Map"]
    seen = 0
    for m in _anchored(mp):
        if _attrs(m)["Model3D"] not in BOAT_MODELS | {"Pier"}:
            continue
        seen += 1
        for q in _parts(m):
            if _name(q) == "Hitbox":
                assert _flag(q, "CanCollide") and not _flag(q, "CanTouch") and _flag(q, "CanQuery"), _attrs(m)["Model3D"]
            else:
                assert not _flag(q, "CanCollide"), (_attrs(m)["Model3D"], _name(q))
    assert seen >= 15, seen
    loose = [(_name(q), _pos(q)) for q, holder in _anchor_of(mp) if holder is None and _name(q).startswith(BOAT_PARTS)]
    assert loose == [], loose[:10]


# ---------------------------------------------------------------- marcos das zonas (fase 3, Task 13)

import landmarks  # noqa: E402
import props  # noqa: E402
from rbxlx import Inst  # noqa: E402

# o Model em blocos de cada marco -> o modelo do Blender (landmarks.MODELS)
LANDMARKS = {"ClockTower": "TorreRelogio", "Windmill": "Moinho", "NeonSpire": "TorreNeon",  # (a roda-gigante: tests/test_roda.py)
             "Obelisk": "Obelisco", "GasPylon": "TotemPosto"}
# as peças em blocos dos marcos (o "TowerRoof" também é o telhado da torre do salva-vidas da Praia: fica de fora)
LANDMARK_BLOCKS = {
    "TowerBase", "TowerBody", "TowerBand", "TowerCornice", "TowerTop", "ClockRim", "ClockFace", "ClockHand", "TowerSpire",
    "TowerBall", "WheelBase", "WheelLeg", "WheelAxle", "WheelHub", "WheelRim", "WheelSpoke", "Gondola", "PylonPole",
    "PylonBoard", "PylonSign", "PylonNeonTop", "PylonNeonBottom", "ArrowShaft", "ArrowHead", "MillLeg", "MillBrace",
    "MillDeck", "MillPost", "MillRotor", "MillBlade", "MillHub", "MillBody", "MillTail", "SpireBase", "SpireShaft",
    "SpireRing", "SpirePod", "SpirePodNeon", "SpirePodTop", "SpireAntenna", "SpireLight", "ObeliskBasin", "ObeliskWater",
    "ObeliskPlinth", "ObeliskBand", "ObeliskShaft", "ObeliskTip", "ObeliskJet",
}


def _check_hitboxes(holder, want, scale=1.0):
    """Cada caixa de `want` (cx, cy, cz, sx, sy, sz, redondo; frame da Anchor, escala 1) tem a sua Hitbox; e só elas."""
    ghost = _kids(holder)["Anchor"]
    g, axes, _ = _box(ghost)
    hits = [p for p in _parts(holder) if _name(p) == "Hitbox"]
    assert len(hits) == len(want), (_attrs(holder).get("Model3D"), len(hits), len(want))
    for cx, cy, cz, sx, sy, sz, rnd in want:
        c = [g[i] + axes[0][i] * cx * scale + axes[1][i] * cy * scale + axes[2][i] * cz * scale for i in range(3)]
        size = (sy * scale, sx * scale, sx * scale) if rnd else (sx * scale, sy * scale, sz * scale)
        found = [h for h in hits if all(abs(a - b) < 1e-3 for a, b in zip(_pos(h), c))
                 and all(abs(a - b) < 1e-3 for a, b in zip(_size(h), size))]
        assert found, (_attrs(holder).get("Model3D"), (cx, cy, cz), [round(v, 2) for v in c], size)


def test_landmarks_are_anchors(tmp_path):
    """Os 5 marcos das zonas são âncoras do modelo deles (landmarks.MODELS), cada um uma vez, com a Anchor no chão: só as
    Hitboxes da base (landmarks.solid_boxes) colidem; as pás têm Spin = "<rótulo>:<rpm>" e o relógio Clock = true;
    cada peça que se mexe tem Pivot_<Rótulo> e Axis_<Rótulo> (o landmarks.SPIN, que o models.json também grava); a água do
    chafariz, Alpha_. Nenhuma peça em blocos de marco fica fora da âncora."""
    ws = _workspace(tmp_path)
    mp = _kids(ws)["Map"]
    stats = _models_json()
    found = {}
    for m in _walk(mp):
        if m.get("class") == "Model" and _name(m) in LANDMARKS:
            found.setdefault(_name(m), []).append(m)
    assert set(found) == set(LANDMARKS), sorted(found)
    for label, holders in found.items():
        assert len(holders) == 1, (label, len(holders))
        m = holders[0]
        model = LANDMARKS[label]
        attrs = _attrs(m)
        assert attrs.get("Model3D") == model and "Model3DScale" not in attrs, (label, attrs)
        ghost = _kids(m)["Anchor"]
        assert abs(_pos(ghost)[1] - FLOOR) < 1e-6, (model, _pos(ghost))
        _check_hitboxes(m, landmarks.solid_boxes(model))
        for q in _parts(m):
            if _name(q) == "Hitbox":
                assert _flag(q, "CanCollide") and not _flag(q, "CanTouch") and _flag(q, "CanQuery"), model
            else:
                assert not _flag(q, "CanCollide"), (model, _name(q))
        spins = landmarks.SPIN.get(model, {})
        moving = {k[6:] for k in attrs if k.startswith("Pivot_")}
        assert moving == set(spins) and {k[5:] for k in attrs if k.startswith("Axis_")} == set(spins), (model, sorted(attrs))
        for part, (point, axis) in spins.items():
            assert attrs[f"Pivot_{part}"] == pytest.approx(point, abs=1e-4), (model, part)
            assert attrs[f"Axis_{part}"] == pytest.approx(axis, abs=1e-6), (model, part)
        assert attrs.get("Spin") == {"Moinho": "Pas:3"}.get(model), (model, attrs.get("Spin"))
        assert attrs.get("Clock") is (True if model == "TorreRelogio" else None), (model, attrs.get("Clock"))
        alphas = {k[6:]: v for k, v in attrs.items() if k.startswith("Alpha_")}
        assert alphas == landmarks.ALPHAS.get(model, {}), (model, alphas)
        labels = {p.split("_")[0] for p in stats[model]["parts"]}
        assert set(spins) | set(alphas) <= labels, (model, sorted(labels))
    loose = [(_name(q), _pos(q)) for q, holder in _anchor_of(mp) if _name(q) in LANDMARK_BLOCKS
             and (holder is None or _name(holder) not in LANDMARKS)]
    assert loose == [], loose[:10]


def test_gas_pylon_arrow_both_ways():
    """O modelo TotemPosto tem a seta para +X local (arrow_dir = 1, o lado do posto de hoje). Com arrow_dir = -1 a âncora
    esconde a seta do modelo (Alpha_Seta = 1) e a seta em blocos fica fora da âncora (o Swaps não esconde): aponta certo
    com ou sem o modelo."""
    for arrow_dir, alpha in ((1, None), (-1, 1.0)):
        parent = Inst("Model", "Parent")
        props.gas_pylon(parent, 10, 20, 0 if arrow_dir > 0 else 180, y0=0, arrow_dir=arrow_dir)
        holder = next(c for c in parent.children if c.name == "GasPylon")
        assert holder.attributes["Model3D"] == "TotemPosto"
        assert holder.attributes.get("Alpha_Seta") == alpha, holder.attributes
        arrows = {"ArrowShaft", "ArrowHead"}
        inside = {c.name for c in holder.children} & arrows
        outside = {c.name for c in parent.children} & arrows
        assert (inside, outside) == ((arrows, set()) if arrow_dir > 0 else (set(), arrows)), (arrow_dir, inside, outside)
        for c in parent.children:
            if c.name in arrows:
                assert c.props.get("CanCollide") is False


# ---------------------------------------------------------------- trampolins (fase 3, Task 14)

def _trampoline_anchors(ws):
    return [m for m in _walk(ws) if m.get("class") == "Model" and _attrs(m).get("Model3D") == "Trampolim"]


def test_trampolines_are_anchors_with_bounce(tmp_path):
    """3 trampolins: no parquinho do Bairro (zona 1), na areia da Praia (zona 2) e no gramado do Bairro Nobre (zona 5), um em
    cada. Cada um é uma âncora do modelo Trampolim com a Hitbox da base (trampolines.solid_boxes: o único que colide), a
    lona como peça que se mexe (Pivot_Lona, Axis_Lona) e a peça fantasma Bounce em cima da lona: CanTouch ligado, sem
    colisão nem consulta, atributo Trampoline = true."""
    t = trampolines
    ws = _workspace(tmp_path)
    found = _trampoline_anchors(_kids(ws)["Map"])
    assert len(found) == 3, len(found)
    zones = sorted(int((_pos(_kids(m)["Anchor"])[0] - common.MAP["AvenueStartX"]) // common.MAP["ZoneLength"]) + 1 for m in found)
    assert zones == [1, 2, 5], zones
    for m in found:
        attrs, kids = _attrs(m), _kids(m)
        assert attrs["Pivot_Lona"] == pytest.approx(t.LONA_POINT, abs=1e-4) and attrs["Axis_Lona"] == pytest.approx(t.LONA_AXIS)
        assert "Model3DScale" not in attrs
        gx, gy, gz = _pos(kids["Anchor"])
        assert abs(gy - FLOOR) < 1e-6
        hits = [p for p in _parts(m) if _name(p) == "Hitbox"]
        assert len(hits) == 1
        (cx, cy, cz, sx, sy, sz, rnd), = t.solid_boxes()
        assert rnd and _size(hits[0]) == pytest.approx((sy, sx, sx), abs=1e-3)
        assert _pos(hits[0]) == pytest.approx((gx + cx, gy + cy, gz + cz), abs=1e-3)
        assert _flag(hits[0], "CanCollide") and not _flag(hits[0], "CanTouch") and _flag(hits[0], "CanQuery")
        bounce = [p for p in _parts(m) if _name(p) == "Bounce"]
        assert len(bounce) == 1
        b = bounce[0]
        bx, by, bz, bd, bh = t.bounce_box()
        assert _pos(b) == pytest.approx((gx + bx, gy + by, gz + bz), abs=1e-3) and _size(b) == pytest.approx((bh, bd, bd), abs=1e-3)
        assert _flag(b, "CanTouch") and not _flag(b, "CanCollide") and not _flag(b, "CanQuery")
        assert _prop(b, "Transparency") is not None and float(_prop(b, "Transparency").text) == 1.0
        assert _attrs(b).get("Trampoline") is True
        assert [_name(p) for p in _parts(m) if _flag(p, "CanCollide") and _name(p) != "Hitbox"] == []
        top = _pos(b)[1] + _size(b)[0] / 2 - gy
        assert top > t.MAT_TOP > _pos(b)[1] - _size(b)[0] / 2 - gy  # a lona fica dentro do Bounce: quem pisa encosta nele


def test_trampolines_are_far_from_bases_and_shops(tmp_path):
    """Pula-se 30 studs: o trampolim fica a pelo menos 40 studs (da borda) de qualquer base (muro, cerca e telhado ficam
    dentro do retângulo do terreno) e de qualquer loja (a pegada de shops.footprint)."""
    ws = _workspace(tmp_path)
    found = _trampoline_anchors(_kids(ws)["Map"])
    assert len(found) == 3
    R, pw, pd = common.MAP["PlotRadius"], common.MAP["PlotWidth"], common.MAP["PlotDepth"]
    for m in found:
        x, _, z = _pos(_kids(m)["Anchor"])
        for ang in common.MAP["PlotAngles"]:
            th = math.radians(ang)
            dx, dz = x - R * math.cos(th), z - R * math.sin(th)
            u, w = -dx * math.sin(th) + dz * math.cos(th), dx * math.cos(th) + dz * math.sin(th)
            gap = math.hypot(max(abs(u) - pw / 2, 0), max(abs(w) - pd / 2, 0))
            assert gap - trampolines.DIAMETER / 2 >= trampolines.MIN_CLEAR, (x, z, ang, gap)
        for sid in common.SHOPS:
            cx, cz, w, d = shops_mod.footprint(sid)
            gap = math.hypot(max(abs(x - cx) - w / 2, 0), max(abs(z - cz) - d / 2, 0))
            assert gap - trampolines.DIAMETER / 2 >= trampolines.MIN_CLEAR, (x, z, sid, gap)
        assert trampolines.wall_gap(x, z, trampolines.plot_rects(common.MAP), [shops_mod.footprint(s) for s in common.SHOPS]) \
            - trampolines.DIAMETER / 2 >= trampolines.MIN_CLEAR


def test_trampolines_stand_where_promised(tmp_path):
    """O do Bairro fica perto do parquinho (o escorregador SlideDeck), o da Praia na areia seca (entre a calçada e o mar) e
    o do Bairro Nobre no gramado (fora dos canteiros e da pista); nenhum em cima de outra peça que colide."""
    ws = _workspace(tmp_path)
    mp = _kids(ws)["Map"]
    found = sorted(_trampoline_anchors(mp), key=lambda m: _pos(_kids(m)["Anchor"])[0])
    slide = [p for p in _walk(mp) if p.get("class") == "Part" and _name(p) == "SlideDeck"]
    assert len(slide) == 1
    sx, _, sz = _pos(slide[0])
    ax, _, az = _pos(_kids(found[0])["Anchor"])
    assert math.hypot(ax - sx, az - sz) <= 45, (ax, az, sx, sz)
    px, _, pz = _pos(_kids(found[1])["Anchor"])
    assert 26 <= abs(pz) <= common.TERRAIN["Shore"] - ground_mod.BEACH_DRY - 5, pz
    for m in found:
        x, _, z = _pos(_kids(m)["Anchor"])
        assert abs(z) >= 26 + 5, (x, z)  # fora da pista e da calçada
        mine = {id(p) for p in _walk(m)}
        r = trampolines.DIAMETER / 2
        for p in _parts(mp):
            if id(p) in mine or not _flag(p, "CanCollide"):
                continue
            pts = _corners(p)
            if max(q[1] for q in pts) <= 0.5:
                continue
            overlap = (min(q[0] for q in pts) < x + r and max(q[0] for q in pts) > x - r
                       and min(q[2] for q in pts) < z + r and max(q[2] for q in pts) > z - r)
            assert not overlap, (_name(p), x, z)


# ---------------------------------------------------------------- praia caprichada (fase 3, Task 15)

import beach  # noqa: E402

# o Model em blocos de cada objeto da praia -> o modelo do Blender (beach.MODELS), e quantos o mapa tem pelo menos
BEACH_PROPS = {"LifeguardTower": "TorreSalvaVidas", "BeachHut": "QuiosquePraia", "BeachUmbrella": "GuardaSol",
               "BeachChair": "CadeiraPraia", "Sandcastle": "CasteloAreia", "VolleyNet": "RedeVolei", "BeachPlant": "PlantaPraia"}
# dois quiosques: um deu lugar à Sorveteria e outro à Onda Braba, a loja de surfe (27/12)
BEACH_COUNT = {"TorreSalvaVidas": 2, "QuiosquePraia": 2, "GuardaSol": 8, "CadeiraPraia": 4, "CasteloAreia": 4, "RedeVolei": 1,
               "PlantaPraia": 6}
# a peça em blocos no meio de cada objeto (a âncora fica embaixo do centro dela, no chão)
BEACH_MARK = {"TorreSalvaVidas": "TowerDeck", "QuiosquePraia": "HutBody", "GuardaSol": "UmbrellaPole", "CasteloAreia": "CastleFlag",
              "PlantaPraia": "FlowerLeaves"}
# as peças em blocos dos objetos da praia: nenhuma fica fora de uma âncora (as pranchas da loja Quiosque são da loja)
BEACH_BLOCKS = {"TowerLeg", "TowerDeck", "TowerCabin", "TowerLadder", "FlagPole", "Flag", "HutBody", "HutRoof", "HutDoor", "Surfboard",
                "UmbrellaPole", "Umbrella", "UmbrellaTop", "ChairSeat", "ChairBack", "ChairLegs", "Castle", "CastleFlag", "NetPost",
                "Net", "Ball", "FlowerLeaves"}
HUT_WALLS = [common.ZONE_COLORS[2][1], (255, 170, 200), (255, 222, 120), common.ZONE_COLORS[2][2]]
UMBRELLA_COLORS = [(255, 111, 181), (255, 200, 61), common.ZONE_COLORS[2][1], (255, 90, 80)]
TOWEL_COLORS = [(255, 111, 181), (255, 255, 255), (255, 200, 61), (60, 190, 230)]
SAND_FLOWERS = [(255, 140, 180), (255, 220, 120)]


def _beach_props(mp):
    """{modelo: [Model da âncora]} dos objetos da praia."""
    out = {}
    for m in _walk(mp):
        if m.get("class") == "Model" and _name(m) in BEACH_PROPS:
            out.setdefault(BEACH_PROPS[_name(m)], []).append(m)
    return out


def _beach_loose(mp):
    """As peças em blocos da praia (BEACH_BLOCKS, na zona 2) fora de um Model de BEACH_PROPS e fora das lojas."""
    out = []

    def visit(item, holder, shop):
        if item.get("class") == "Model":
            shop = shop or "ShopId" in _attrs(item)
            holder = holder or _name(item) in BEACH_PROPS
        if item.get("class") in PART_CLASSES and _name(item) in BEACH_BLOCKS and not (holder or shop) \
                and BEACH[0] < _pos(item)[0] < BEACH[1]:
            out.append((_name(item), _pos(item)))
        for c in item.findall("Item"):
            visit(c, holder, shop)

    visit(mp, False, False)
    return out


def test_beach_props_are_anchors(tmp_path):
    """Os objetos da praia (a torre do salva-vidas, os quiosques, os guarda-sóis, as espreguiçadeiras, os castelos de areia,
    a rede de vôlei e as plantas) são âncoras do modelo deles (beach.MODELS), com a Anchor no chão, no lugar da versão em
    blocos: só as Hitboxes de beach.solid_boxes colidem (as pernas da torre, o corpo do quiosque, os postes da rede; com
    CanQuery, sem toque). A torre olha o mar, o quiosque a pista e a espreguiçadeira fica no giro dela. Nenhuma peça em
    blocos da praia fica fora de uma âncora."""
    ws = _workspace(tmp_path)
    mp = _kids(ws)["Map"]
    found = _beach_props(mp)
    assert all(len(found.get(k, [])) >= n for k, n in BEACH_COUNT.items()), {k: len(found.get(k, [])) for k in BEACH_COUNT}
    for model, holders in found.items():
        for m in holders:
            attrs = _attrs(m)
            assert attrs.get("Model3D") == model and "Model3DScale" not in attrs, (model, attrs)
            ghost = _kids(m)["Anchor"]
            gx, gy, gz = _pos(ghost)
            assert abs(gy - FLOOR) < 1e-6, (model, gy)
            assert BEACH[0] < gx < BEACH[1] and 26 <= abs(gz) <= common.TERRAIN["Shore"], (model, gx, gz)
            _check_hitboxes(m, beach.solid_boxes(model))
            for q in _parts(m):
                if _name(q) == "Hitbox":
                    assert _flag(q, "CanCollide") and not _flag(q, "CanTouch") and _flag(q, "CanQuery"), model
                else:
                    assert not _flag(q, "CanCollide"), (model, _name(q))
            parts = _parts(m)
            if model in BEACH_MARK:
                mark = next(p for p in parts if _name(p) == BEACH_MARK[model])
                assert abs(_pos(mark)[0] - gx) < 1e-6 and abs(_pos(mark)[2] - gz) < 1e-6, (model, _pos(mark), (gx, gz))
            fx, fz = _front(ghost)
            if model == "TorreSalvaVidas":  # o -Z do modelo (a janela do salva-vidas) olha o mar
                assert abs(fx) < 1e-6 and fz * math.copysign(1, gz) > 0.999, (model, gz, fx, fz)
            elif model == "QuiosquePraia":  # o -Z (o balcão e o toldo) olha a pista
                assert abs(fx) < 1e-6 and fz * math.copysign(1, gz) < -0.999, (model, gz, fx, fz)
            elif model == "CadeiraPraia":  # no giro do assento, que fica 0,1 para a cabeceira (+Z local) da âncora
                seat = next(p for p in parts if _name(p) == "ChairSeat")
                _, axes, _ = _box(seat)
                assert abs(axes[2][0] + fx) < 1e-6 and abs(axes[2][2] + fz) < 1e-6, (model, axes[2], (fx, fz))
                sx, _, sz = _pos(seat)
                assert abs(sx - (gx - 0.1 * fx)) < 1e-6 and abs(sz - (gz - 0.1 * fz)) < 1e-6, (model, (sx, sz), (gx, gz))
            elif model == "RedeVolei":  # no meio dos 2 postes, a rede ao longo de Z
                posts = sorted(_pos(p) for p in parts if _name(p) == "NetPost")
                assert len(posts) == 2 and abs(posts[0][0] - gx) < 1e-6 and abs(posts[1][0] - gx) < 1e-6, (posts, gx)
                assert abs((posts[0][2] + posts[1][2]) / 2 - gz) < 1e-6 and abs(fx) < 1e-6, (posts, gz)
    loose = _beach_loose(mp)
    assert loose == [], loose[:10]


def test_beach_props_recolour_like_the_blocks(tmp_path):
    """As cores sorteadas de hoje vão na âncora (Color_<Rótulo>): o quiosque com Color_Parede (a cor do corpo em blocos, uma
    das 4 das paredes), o guarda-sol com Color_Gomo (a cor do disco), a espreguiçadeira com Color_Lona (a do assento) e a
    planta com Color_Flor (a primeira flor) e Color_Folha (as folhas). Os rótulos repintados são os de beach.MODELS, e cada
    um é uma peça do modelo (models.json). O mapa continua com cores variadas."""
    ws = _workspace(tmp_path)
    found = _beach_props(_kids(ws)["Map"])
    stats = _models_json()
    seen = {}
    for model, holders in found.items():
        want = set(beach.MODELS[model]["colors"])
        assert want <= {q.split("_")[0] for q in stats[model]["parts"]}, (model, want, stats[model]["parts"])
        for m in holders:
            got = {k[6:]: v for k, v in _attrs(m).items() if k.startswith("Color_")}
            assert set(got) == want, (model, got)
            first = {}
            for p in _parts(m):
                first.setdefault(_name(p), p)
            if model == "QuiosquePraia":
                assert got["Parede"] in HUT_WALLS and _near(_rgb(first["HutBody"]), got["Parede"]), (got, _rgb(first["HutBody"]))
            elif model == "GuardaSol":
                assert got["Gomo"] in UMBRELLA_COLORS and _rgb(first["Umbrella"]) == got["Gomo"], got
            elif model == "CadeiraPraia":
                assert got["Lona"] in TOWEL_COLORS and _rgb(first["ChairSeat"]) == got["Lona"], got
            elif model == "PlantaPraia":
                assert got["Flor"] in SAND_FLOWERS and _near(_rgb(first["Flower"]), got["Flor"]), (got, _rgb(first["Flower"]))
                assert _near(_rgb(first["FlowerLeaves"]), got["Folha"]), (got, _rgb(first["FlowerLeaves"]))
            for label, rgb in got.items():
                seen.setdefault((model, label), set()).add(rgb)
    assert len(seen[("GuardaSol", "Gomo")]) >= 3 and len(seen[("CadeiraPraia", "Lona")]) >= 2, seen
    assert len(seen[("PlantaPraia", "Flor")]) == 2 and len(seen[("QuiosquePraia", "Parede")]) >= 2, seen


# ---------------------------------------------------------------- pedestres nas calçadas (fase 3, Task 34)

def _lanes(ws):
    """As pistas dos pedestres (Map.Walkways): [(peça, A, B, zona)], A e B nas pontas do lado maior, no chão (o fundo da peça)."""
    out = []
    for item in _kids(_kids(ws)["Map"])["Walkways"].findall("Item"):
        p, axes, half = _box(item)
        j = 0 if half[0] >= half[2] else 2
        g = p[1] - half[1]
        a = (p[0] - axes[j][0] * half[j], g, p[2] - axes[j][2] * half[j])
        b = (p[0] + axes[j][0] * half[j], g, p[2] + axes[j][2] * half[j])
        out.append((item, a, b, _attrs(item).get("Zone")))
    return out


def _footprint(item):
    """O pé da peça no chão: ("circle", (x, z), raio) para bola e cilindro em pé; ("box", (x, z), (eixo u, eixo v), (hu, hv))
    para peça só girada em Y; e, para a inclinada, a caixa alinhada das 8 quinas."""
    p, axes, half = _box(item)
    shape = _prop(item, "shape")
    shape = 1 if shape is None else int(shape.text)
    up = [j for j in range(3) if abs(abs(axes[j][1]) - 1) < 1e-4]
    if shape == 0:
        return "circle", (p[0], p[2]), min(half)
    if shape == 2 and up == [0]:
        return "circle", (p[0], p[2]), min(half[1], half[2])
    if up:
        flat = [j for j in range(3) if j != up[0]]
        return "box", (p[0], p[2]), [(axes[j][0], axes[j][2]) for j in flat], [half[j] for j in flat]
    pts = _corners(item)
    xs, zs = [q[0] for q in pts], [q[2] for q in pts]
    return "box", ((min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2), [(1, 0), (0, 1)], [(max(xs) - min(xs)) / 2, (max(zs) - min(zs)) / 2]


def _seg_point(a, b, x, z):
    """Distância no chão (x, z) do segmento a-b até o ponto."""
    dx, dz = b[0] - a[0], b[2] - a[2]
    k = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[2]) * dz) / max(dx * dx + dz * dz, 1e-12)))
    return math.hypot(a[0] + k * dx - x, a[2] + k * dz - z)


def _seg_footprint(a, b, fp):
    """Distância no chão do segmento a-b até o pé da peça (_footprint); 0 se cruzar."""
    if fp[0] == "circle":
        return max(0.0, _seg_point(a, b, *fp[1]) - fp[2])
    _, c, (u, v), (hu, hv) = fp

    def loc(x, z):
        return (x - c[0]) * u[0] + (z - c[1]) * u[1], (x - c[0]) * v[0] + (z - c[1]) * v[1]

    (au, av), (bu, bv) = loc(a[0], a[2]), loc(b[0], b[2])
    t0, t1, crosses = 0.0, 1.0, True
    for p0, dp, h in ((au, bu - au, hu), (av, bv - av, hv)):
        if abs(dp) < 1e-12:
            crosses = crosses and abs(p0) <= h
            continue
        s0, s1 = sorted(((-h - p0) / dp, (h - p0) / dp))
        t0, t1 = max(t0, s0), min(t1, s1)
        crosses = crosses and t0 <= t1
    if crosses:
        return 0.0
    box_d = [math.hypot(max(abs(q) - hu, 0), max(abs(w) - hv, 0)) for q, w in ((au, av), (bu, bv))]
    corner_d = [_seg_point((au, 0, av), (bu, 0, bv), cu, cv) for cu in (-hu, hu) for cv in (-hv, hv)]
    return min(box_d + corner_d)


def test_walkways(tmp_path):
    """Task 34 (spec A.5): as pistas dos pedestres são peças fantasmas Lane na pasta Workspace.Map.Walkways (sem colisão, toque
    nem consulta, invisíveis, ancoradas, só giradas em Y), com o atributo Zone (0 na praça, 1 a 6 nas zonas abertas): pelo menos 2 por
    zona aberta e 2 na praça, nenhuma depois da barreira, cada uma com pelo menos world.WALK["min"] studs."""
    import world
    last = common.MAP["ActiveZones"]
    ws = _workspace(tmp_path)
    walk = _kids(_kids(ws)["Map"])["Walkways"]
    assert walk.get("class") == "Folder"
    lanes = _lanes(ws)
    count, length = {}, {}
    for item, a, b, zone in lanes:
        where = (_name(item), zone, [round(v, 1) for v in a], [round(v, 1) for v in b])
        assert item.get("class") == "Part" and _name(item) == "Lane", where
        assert _prop(item, "Transparency").text == "1" and not _flag(item, "CanCollide"), where
        assert not _flag(item, "CanTouch") and not _flag(item, "CanQuery") and _flag(item, "Anchored", False), where
        _, axes, _ = _box(item)
        assert abs(axes[1][1] - 1) < 1e-9, where  # deitada no chão: só giro em Y
        assert isinstance(zone, float) and zone == int(zone) and 0 <= zone <= last, where
        assert math.hypot(b[0] - a[0], b[2] - a[2]) >= world.WALK["min"] - 1e-6, where
        count[int(zone)] = count.get(int(zone), 0) + 1
        side = 0 if zone == 0 else (1 if a[2] > 0 else -1)
        length[int(zone), side] = length.get((int(zone), side), 0) + math.hypot(b[0] - a[0], b[2] - a[2])
    assert set(count) == set(range(last + 1)) and min(count.values()) >= 2, count
    # o pedestre anda de verdade: cada calçada de cada zona com pelo menos 120 studs de pista, e a praça com 150
    assert all(length.get((z, s), 0) >= 120 for z in range(1, last + 1) for s in (1, -1)) and length[0, 0] >= 150, length


def test_walkways_are_clear(tmp_path):
    """Task 34: nenhum pedestre atravessa o que se vê ou o que colide. Cada pista (o segmento no chão, com o raio do corpo,
    world.WALK["body"], de pelo menos 1: os ombros do R15 têm 2 studs) fica longe de toda Hitbox, de toda peça que colide e de
    toda peça visível na altura do corpo (do pé passando o que fica até WALK["step"] acima do chão, como o meio-fio e a faixa
    pintada, até WALK["head"]): postes, bancos, lixeiras, hidrantes, floreiras, a placa da rua, o ponto de ônibus, as
    barraquinhas da Cidade Neon, as fachadas e os enfeites das lojas, os portais e os pilares dos arcos, a barreira, o
    chafariz, o Ferro-Velho com a pilha de carros e as floreiras da praça. O Spawn (o piso de nascer) também, de qualquer
    altura. E nenhuma folha da porta da frente das lojas alcança uma pista, aberta em qualquer ângulo (para dentro ou para
    fora): a pista fica a mais que o alcance da folha (o canto dela mais longe da dobradiça) mais o corpo de cada dobradiça."""
    import world
    W = world.WALK
    assert W["body"] >= 1.0 and W["head"] >= 5.2
    ws = _workspace(tmp_path)
    lanes = _lanes(ws)
    obstacles = []
    for p in _parts(ws):
        visible = _prop(p, "Transparency") is None or float(_prop(p, "Transparency").text) < 1
        if not (_flag(p, "CanCollide") or visible or p.get("class") == "SpawnLocation"):
            continue
        ys = [q[1] for q in _corners(p)]
        fp = _footprint(p)
        reach = fp[2] if fp[0] == "circle" else math.hypot(*fp[3])
        obstacles.append((p, min(ys), max(ys), fp, reach))
    bad = []
    for lane, a, b, zone in lanes:
        g = a[1]
        lo, hi = (min(a[0], b[0]), min(a[2], b[2])), (max(a[0], b[0]), max(a[2], b[2]))
        for p, y0, y1, fp, reach in obstacles:
            c = fp[1]
            if c[0] < lo[0] - reach - 2 or c[0] > hi[0] + reach + 2 or c[1] < lo[1] - reach - 2 or c[1] > hi[1] + reach + 2:
                continue
            if p.get("class") != "SpawnLocation" and (y1 <= g + W["step"] or y0 >= g + W["head"]):
                continue
            d = _seg_footprint(a, b, fp)
            if d < W["body"] - 1e-6:
                bad.append((int(zone), [round(v, 1) for v in a], [round(v, 1) for v in b], _name(p), round(d, 3)))
    # as portas da frente: o alcance de cada folha (o canto mais longe da dobradiça, no chão)
    doors = 0
    for shop in _kids(_kids(ws)["Shops"]).values():
        for name in ("Leaf1", "Leaf2"):
            leaf = _kids(_kids(_kids(shop)["FrontDoor"])[name])
            hx, _, hz = _pos(leaf["Hinge"])
            reach = max(math.hypot(q[0] - hx, q[2] - hz) for p in _parts(_kids(_kids(shop)["FrontDoor"])[name])
                        if _name(p) not in ("Hinge", "Anchor") for q in _corners(p))
            assert reach > 7, (_name(shop), name, reach)  # a folha inteira (8 de meia porta)
            doors += 1
            for lane, a, b, zone in lanes:
                d = _seg_point(a, b, hx, hz)
                if d < reach + W["body"] - 1e-6:
                    bad.append((int(zone), [round(v, 1) for v in a], [round(v, 1) for v in b], f"{_name(shop)}/{name}", round(d, 2)))
    assert doors == 2 * len(common.SHOPS)
    assert bad == [], bad[:20]


def test_pedestrians_wired():
    """Task 34: o PedestrianBodies liga no servidor logo depois do Guards (Main, SYSTEMS), a tela liga o Pedestrians (ClientMain,
    num pcall como os outros do mundo na tela) e o Config.Pedestrians tem os números da tarefa."""
    src = os.path.join(HERE, "..", "src")
    main = open(os.path.join(src, "ServerScriptService", "Main.server.luau"), encoding="utf-8").read()
    systems = re.findall(r'"(\w+)"', re.search(r"local SYSTEMS: \{ string \} = \{([^}]*)\}", main).group(1))
    # a Police (parte C, Task 4) entra logo depois do Guards, a Escape (a fuga) depois dela, o Cofrao (o Banco da zona 6) em seguida, a Store (a
    # loja de Robux) depois da Escape, de quem pinta o skate, e o PedestrianBodies por fim
    at = systems.index("Guards")
    assert systems[at:at + 6] == ["Guards", "Police", "Escape", "Cofrao", "Store", "PedestrianBodies"], systems
    client = open(os.path.join(src, "StarterPlayer", "StarterPlayerScripts", "ClientMain.client.luau"), encoding="utf-8").read()
    assert re.search(r'local pedestriansLoaded, Pedestrians = pcall\(function\(\)\n\treturn require\(script\.Parent:WaitForChild\("Pedestrians"\)\)', client)
    assert re.search(r"\bPedestrians = Pedestrians\.Start,", client)
    assert re.search(r"^Config\.Pedestrians = \{ PerPlayer = 12, LowGfx = 6, LowMore = 3, Outfits = 12, Speed = \{ 4, 6\.5 \}, Pause = \{ 2\.4, 5 \}, "
                     r"FleeRadius = 60, FleeTime = 6, FleeSpeed = 14 \}", _config(), re.M)
    # revisão final (T34): a pasta dos corpos vai para o ReplicatedStorage com o primeiro corpo pronto (o primeiro jogador num
    # servidor novo não fica sem pedestres), com Ready no fim; a tela espera o resto lendo o Count a cada volta (o servidor
    # baixa para os que montou) ou o Ready
    bodies = open(os.path.join(src, "ServerScriptService", "Game", "PedestrianBodies.luau"), encoding="utf-8").read()
    assert 'publish("PedestrianBodies", LOOK, Config.Pedestrians.Outfits, deadline)' in bodies  # (a mesma conta monta os ladrões rivais, depois do povo)
    loop = bodies[bodies.index("for k = 1, want do"):bodies.index('folder:SetAttribute("Ready", true)')]
    assert "folder.Parent = ReplicatedStorage" in loop and loop.index("count += 1") < loop.index("folder.Parent = ReplicatedStorage")
    assert 'folder:SetAttribute("Count", count)' in bodies
    peds = open(os.path.join(src, "StarterPlayer", "StarterPlayerScripts", "Pedestrians.luau"), encoding="utf-8").read()
    load = peds[peds.index("local function loadBodies()"):peds.index("-- as pistas das peças Lane")]
    wait = load[load.index("while os.clock() < deadline"):]
    assert 'source:GetAttribute("Ready") ~= true' in wait and 'local want = source:GetAttribute("Count")' in wait
    assert load.index('WaitForChild("PedestrianBodies", LOOK.BodyWait)') < load.index("local deadline = os.clock() + LOOK.BodyWait")


def test_pedestrians_engine_check_script_compiles(tmp_path):
    """O script do avenida/tools/smoke/pedestrians_check.py (o Pedestrians.luau de verdade com o jogador e a câmera de mentira,
    as pistas do gerador e os corpos do PedestrianBodies, para rodar num servidor do Roblox) compila como Luau. O check em si
    precisa da Open Cloud: rode à mão depois de mexer nos pedestres."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import pedestrians_check
    script = pedestrians_check.build_script()
    assert "_G.PedestriansTestPlayer" in script and "_G.PedestriansTestCamera" in script and "PedestrianBodies" in script
    (tmp_path / "check.luau").write_text(script)
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "check.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]


# ---------------------------------------------------------------- bichinhos (fase 3, Task 35)

def _critter_spots(ws):
    """Os lugares dos bichinhos (Map.Critters): [(peça, nome, centro, meio-tamanho, chão)]."""
    out = []
    for item in _kids(_kids(ws)["Map"])["Critters"].findall("Item"):
        p, axes, half = _box(item)
        out.append((item, _name(item), p, half, p[1] - half[1]))
    return out


def test_critter_spots(tmp_path):
    """Task 35 (spec A.9 item 3): os lugares dos bichinhos são peças fantasmas na pasta Workspace.Map.Critters (sem colisão,
    toque nem consulta, invisíveis, ancoradas, sem giro), com o fundo no chão: CRITTERS["flocks"] Pombos (o chão de um bando,
    flock x flock) no piso da praça, mais os do Centro Financeiro (financeiro.PIGEONS) na grama dele, e CRITTERS["sands"] Areia (sand) de cada lado da avenida, na Praia, no topo da camada em
    xadrez (a areia). Um lugar não encosta no outro. Que ficam livres, longe das pistas e em cima da areia de terreno de verdade é
    o critters_spec (Lune) que confere, no lugar gerado."""
    import financeiro
    import world
    W = world.CRITTERS
    ws = _workspace(tmp_path)
    assert _kids(_kids(ws)["Map"])["Critters"].get("class") == "Folder"
    spots = _critter_spots(ws)
    flocks = [s for s in spots if s[1] == "Pombos"]
    sands = [s for s in spots if s[1] == "Areia"]
    suits = [s for s in flocks if (s[2][0], s[2][2]) in financeiro.PIGEONS]
    assert len(suits) == len(financeiro.PIGEONS) == 1 and all(world.zone_of(s[2][0]) == 6 for s in suits)
    assert len(flocks) == W["flocks"] + len(suits) and len(sands) == 2 * W["sands"], [(s[1], s[2]) for s in spots]
    assert len(spots) == len(flocks) + len(sands)
    x0 = world.zone_x0(2)
    for item, name, p, half, g in spots:
        where = (name, [round(v, 1) for v in p])
        assert item.get("class") == "Part" and _prop(item, "Transparency").text == "1" and not _flag(item, "CanCollide"), where
        assert not _flag(item, "CanTouch") and not _flag(item, "CanQuery") and _flag(item, "Anchored", False), where
        _, axes, _ = _box(item)
        assert abs(axes[0][0] - 1) < 1e-9 and abs(axes[1][1] - 1) < 1e-9, where  # sem giro
        if name == "Pombos":
            assert half[0] == half[2] == W["flock"] / 2, where
            if (p[0], p[2]) in financeiro.PIGEONS:
                assert abs(g - (common.TERRAIN["Top"] + 0.05)) < 1e-9 and abs(p[2]) - half[2] > world.WALK1, where  # na grama, fora da calçada
                continue
            assert math.hypot(p[0], p[2]) + math.hypot(half[0], half[2]) <= common.MAP["PlazaRadius"] - 1, where
            assert 0.1 <= g <= 0.31, where  # o piso da praça (anéis de 0,15 a 0,30)
        else:
            assert (2 * half[0], 2 * half[2]) == W["sand"], where
            assert x0 + W["sand_end"] <= p[0] - half[0] and p[0] + half[0] <= x0 + world.ZL - W["sand_end"], where
            assert W["sand_z"][0] <= abs(p[2]) - half[2] and abs(p[2]) + half[2] <= W["sand_z"][1], where
            assert abs(g - (common.TERRAIN["Top"] + 0.05)) < 1e-9, where  # o topo da camada em xadrez
    assert {math.copysign(1, s[2][2]) for s in sands} == {-1, 1}  # dos dois lados da avenida
    for i, a in enumerate(spots):
        for b in spots[i + 1:]:
            assert abs(a[2][0] - b[2][0]) >= a[3][0] + b[3][0] or abs(a[2][2] - b[2][2]) >= a[3][2] + b[3][2], (a[1], a[2], b[1], b[2])
    assert W["sand_z"][1] < common.TERRAIN["Shore"] - world.ground.BEACH_DRY  # antes da rampa do mar
    # os bichos dos pedestres: cada Lane com o lado (PetSide, +1 à direita de quem anda de A para B) e os trechos bloqueados
    # (PetBlocks, "de:até;..." desde A); nas calçadas das zonas o lado é o de fora (longe da pista dos carros)
    for lane, a, b, zone in _lanes(ws):
        at = _attrs(lane)
        assert at.get("PetSide") in (1, -1), at
        length = math.hypot(b[0] - a[0], b[2] - a[2])
        for item in filter(None, at.get("PetBlocks", "").split(";")):
            lo, hi = (float(v) for v in item.split(":"))
            assert -0.1 <= lo < hi <= length + 0.1, (item, length)
        if zone != 0:
            ux, uz = (b[0] - a[0]) / length, (b[2] - a[2]) / length
            right_z = ux  # à direita de A para B: (-uz, ux)
            assert math.copysign(1, at["PetSide"] * right_z) == math.copysign(1, a[2]), (zone, a, at["PetSide"])


def test_critters_wired():
    """Task 35: a tela liga o Critters (ClientMain, num pcall como os outros do mundo na tela) passando o Pedestrians, que mostra os
    pedestres só para ler (Pedestrians.Each: a vaga, o walker, a pista, se está perto, o boneco, se ele já toca um clipe dele e se está assustado); o
    Critters usa o Shared/CritterRules e o
    Config.Critters tem os números da tarefa (8 studs, 1 em cada 4 pedestres, cachorros e gatos)."""
    src = os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts")
    client = open(os.path.join(src, "ClientMain.client.luau"), encoding="utf-8").read()
    assert re.search(r'local crittersLoaded, Critters = pcall\(function\(\)\n\treturn require\(script\.Parent:WaitForChild\("Critters"\)\)', client)
    assert re.search(r"\bCritters = \{ Start = function\(\) end \}", client)
    assert re.search(r"\bCritters = function\(\)\n\t+Critters\.Start\(Pedestrians\)", client)
    peds = open(os.path.join(src, "Pedestrians.luau"), encoding="utf-8").read()
    assert re.search(r"function Pedestrians\.Each\(fn: \(number, WalkPlan\.Walker, WalkPlan\.Lane, boolean, Model, boolean, boolean\) -> \(\)\)\n"
                     r"\tfor k, ped in peds do\n\t\tfn\(k, ped\.walker, lanes\[ped\.walker\.Lane\], ped\.awake, ped\.model, ped\.kind ~= nil, ped\.scared\)\n\tend\nend", peds)
    # as pistas levam o lado do bicho e os trechos bloqueados (os atributos do gerador) até o CritterRules.PetSpot
    assert 'PetSide = p:GetAttribute("PetSide"),' in peds and 'PetBlocks = p:GetAttribute("PetBlocks"),' in peds
    critters = open(os.path.join(src, "Critters.luau"), encoding="utf-8").read()
    assert 'require(Shared:WaitForChild("CritterRules"))' in critters and "pedestrians.Each(" in critters
    assert 'GetAttributeChangedSignal("LowGfx")' in critters and ":BulkMoveTo(" in critters
    text = _config()
    block = re.search(r"^Config\.Critters = \{(.*?)\n\}", text, re.S | re.M).group(1)
    assert re.search(r"\bFleeRadius = 8,", block)
    assert re.search(r'\bPets = \{ Every = 4, Kinds = \{ "Cachorro", "Gato" \},', block)
    for name in ("Pombo", "Caranguejo", "Cachorro", "Gato"):
        assert re.search(rf"^\t{name} = \d+,$", text, re.M), f"{name} sem ID no Config.Models"


def test_critters_engine_check_script_compiles(tmp_path):
    """O script do avenida/tools/smoke/critters_check.py (o Critters.luau de verdade com o jogador, a câmera e a lista de jogadores
    de mentira, os lugares e as pistas do gerador e os modelos do Config.Models, para rodar num servidor do Roblox) compila como
    Luau. O check em si precisa da Open Cloud: rode à mão depois de mexer nos bichinhos."""
    lune = _lune()
    if not lune:
        pytest.skip("lune não instalado")
    sys.path.insert(0, os.path.join(HERE, "..", "tools", "smoke"))
    import critters_check
    script = critters_check.build_script()
    assert "_G.CrittersTestPlayer" in script and "_G.CrittersTestCamera" in script and "_G.CrittersTestPlayers" in script
    (tmp_path / "check.luau").write_text(script)
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "check.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]


def test_body_animations_and_escape_scenes_in_place(tmp_path):
    """As animações e as cenas da fuga (F-6 e F-7) entram no lugar gerado: as telas novas, as regras puras, o aviso EscapeAnim
    ligado no ClientMain e as duas cenas no Cutscenes."""
    root = ET.parse(build.build(str(tmp_path / "a.rbxlx"))).getroot()
    source = {_name(i): i.find("Properties/*[@name='Source']").text or "" for i in root.iter("Item")
              if i.get("class") in ("ModuleScript", "LocalScript")}
    assert {"BodyAnim", "EscapeFX", "BodyClips", "EscapeFxRules", "CutRules"} <= set(source)
    client = source["ClientMain"]
    assert '"EscapeAnim"' in client and "EscapeFX.On(data)" in client
    for scene in ("Sewer", "Escaped"):
        assert re.search(rf"^function Cutscenes\.{scene}\(", source["Cutscenes"], re.M), scene
