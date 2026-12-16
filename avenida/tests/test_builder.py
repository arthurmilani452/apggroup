import base64
import math
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "builder"))

import build  # noqa: E402
import common  # noqa: E402

CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "ReplicatedStorage", "Shared", "Config.luau")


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


def _workspace(tmp_path):
    root = ET.parse(build.build(str(tmp_path / "m.rbxlx"))).getroot()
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
    avenue = _kids(ws["Map"])["Avenue"]
    ax, _, az = _pos(avenue)
    sx, _, sz = _size(avenue)
    assert (ax - sx / 2, ax + sx / 2) == (45, 1645) and sz == 36 and az == 0
    zones = _kids(ws["Zones"])
    assert sorted(zones) == [f"Zone{i}" for i in range(1, 9)]
    for n in range(1, 9):
        z = zones[f"Zone{n}"]
        x, _, zz = _pos(z)
        sx, sy, sz = _size(z)
        assert (sx, sy, sz) == (200, 60, 240)
        assert x - sx / 2 == 45 + 200 * (n - 1) and x + sx / 2 == 45 + 200 * n
        assert _attrs(z)["Zone"] == n
        assert _prop(z, "Transparency").text == "1"
        for flag in ("CanCollide", "CanTouch", "CanQuery"):
            assert _prop(z, flag).text == "false"


def test_barrier_and_soon_signs(tmp_path):
    ws = _kids(_workspace(tmp_path))
    barrier = _kids(ws["Map"])["Barrier"]
    bx, by, bz = _pos(barrier)
    sx, sy, sz = _size(barrier)
    assert bx == 45 + 5 * 200 and sy >= 12 and sz >= 240 and sx >= 1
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
        assert rx == 45 + common.SHOPS[sid][1] and abs(rz) > 18
        posts = list(kids["GuardPosts"].findall("Item"))
        assert sorted(_name(p) for p in posts) == [f"Post{i}" for i in range(1, count + 1)]
        for p in posts:
            assert _attrs(p)["Kind"] == kind
            assert _prop(p, "Transparency").text == "1" and _prop(p, "CanCollide").text == "false"
        assert any(i.get("class") == "PointLight" for i in _walk(kids["Alarm"]))
    assert len(_kids(shops["Eletronicos"])["Cameras"].findall("Item")) == 3
    assert len(_kids(shops["Joalheria"])["Lasers"].findall("Item")) == 4


def test_no_coplanar_overlaps(tmp_path):
    build.build(str(tmp_path / "m.rbxlx"))
    checked, skipped = common.overlap_stats(common.BOXES)
    assert checked >= 1900, (checked, skipped)  # o piso impede o teste de ir encolhendo sem ninguém ver
    assert set(skipped) <= {"invisible", "round"}, skipped  # nenhuma peça girada fica de fora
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
    for name in ("EdgeN", "EdgeS", "EdgeW", "EdgeE", "Barrier"):
        assert _prop(mp[name], "CanCollide") is None, name  # CanCollide padrão (true)
    for name in ("EdgeN", "EdgeS", "EdgeW", "EdgeE"):
        assert _size(mp[name])[1] >= 30, name
        assert _prop(mp[name], "Transparency").text == "1"


def test_grass_tones_vary(tmp_path):
    ws = _workspace(tmp_path)
    grass = [_color(i) for i in _walk(ws) if i.get("class") == "Part" and _prop(i, "material") is None
             and _prop(i, "Material") is not None and _prop(i, "Material").text == "1280"]
    assert len(grass) > 50
    same = sum(1 for a, b in zip(grass, grass[1:]) if a == b)
    assert same / len(grass) < 0.05
    assert len(set(grass)) > 20


def test_part_budget(tmp_path):
    ws = _workspace(tmp_path)
    parts = [i for i in _walk(ws) if i.get("class") in ("Part", "SpawnLocation")]
    assert len(parts) < 4000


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


def test_zone_colors_match_config():
    text = _config()
    block = re.search(r"Config\.Zones = \{(.*?)\n\}", text, re.S).group(1)
    rows = re.findall(r"Colors = \{(.*?)\}, Light", block)
    assert len(rows) == 8
    for n, row in enumerate(rows, 1):
        triples = [tuple(int(v) for v in t) for t in re.findall(r"\{ *(\d+), *(\d+), *(\d+) *\}", row + "}")]
        assert triples == common.ZONE_COLORS[n], n
