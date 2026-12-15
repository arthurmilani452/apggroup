import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "builder"))

import build  # noqa: E402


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
