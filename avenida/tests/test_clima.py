"""O clima maluco no mapa e no código: os ganchos, a ordem dos sistemas, onde ficam as velas e os dois modelos"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "src/ServerScriptService"
SCREEN = ROOT / "src/StarterPlayer/StarterPlayerScripts"
CONFIG = (ROOT / "src/ReplicatedStorage/Shared/Config.luau").read_text()
CLIMA = CONFIG[CONFIG.index("Config.Clima = {"):CONFIG.index("-- Pedestres nas calçadas")]


def test_quem_pergunta_ao_clima():
    main = (GAME / "Main.server.luau").read_text()
    systems = re.search(r"local SYSTEMS: \{ string \} = \{(.*?)\}", main, re.S).group(1)
    order = re.findall(r'"(\w+)"', systems)
    assert order.index("NoteRain") < order.index("Clima")
    guards, police = (GAME / "Game/Guards.luau").read_text(), (GAME / "Game/Police.luau").read_text()
    assert guards.count("Registry.Clima.Dark()") == 2  # a câmera e o laser
    assert "Registry.Clima.Sight(radius)" in police and "Registry.Clima.Lost()" in police
    client = (SCREEN / "ClientMain.client.luau").read_text()
    assert "Hud.Clima = ClimaFX.Eta" in client


def test_o_dinheiro_da_chuva_so_sai_pelo_noterain():
    clima = (GAME / "Game/Clima.luau").read_text()
    assert "NoteRain.Drop(player" in clima and 'Kind = "Rob"' in clima
    assert "Economy" not in clima and "Bonus" not in clima and "DataStore" not in clima
    assert "FireServer" not in (SCREEN / "ClimaFX.luau").read_text()  # a tela não pede nada


@pytest.fixture(scope="module")
def solid():
    """as caixas do mapa que ocupam lugar perto do chão: tudo que se vê, também os blocos que um modelo do Blender troca (o vaso da porta)"""
    import sys
    sys.path.insert(0, str(ROOT))
    import xml.etree.ElementTree as ET
    boxes = []
    for item in ET.parse(ROOT / "place/AvenidaDoAssalto.rbxlx").getroot().iter("Item"):
        if item.get("class") != "Part":
            continue
        props = {p.get("name"): p for p in item.find("Properties")}
        if "Transparency" in props and float(props["Transparency"].text) >= 1:
            continue
        cf, size = props["CFrame"], props["size"] if "size" in props else props["Size"]
        x, y, z = (float(cf.find(a).text) for a in "XYZ")
        sx, sy, sz = (float(size.find(a).text) for a in "XYZ")
        r = [abs(float(cf.find(f"R{i}{j}").text)) for i in range(3) for j in range(3)]
        hx, hy, hz = (sum(r[3 * i + k] * s / 2 for k, s in enumerate((sx, sy, sz))) for i in range(3))
        if y + hy > 0.6 and y - hy < 4 and hx < 60 and hz < 60:
            boxes.append((x - hx, x + hx, z - hz, z + hz, props["Name"].text))
    return boxes


def test_as_velas_ficam_na_calcada_sem_nada_em_cima(solid):
    spots = [(float(x), float(z)) for x, z in re.findall(r"\{ ([\d.]+), (-?[\d.]+) \}", CLIMA[CLIMA.index("Candles = {"):CLIMA.index("Torch = {")])]
    assert len(spots) == 10
    for x, z in spots:
        assert 18 < abs(z) < 30, "na calçada"
        inside = [n for a, b, c, d, n in solid if a - 1.3 < x < b + 1.3 and c - 1.3 < z < d + 1.3]
        assert not inside, f"a vela em {x}, {z} encosta em {inside}"


def test_modelos():
    stats = {m["name"]: m for m in json.loads((ROOT / "art/blender/out/models.json").read_text())}
    candle, bag = stats["VelaGarrafa"], stats["SacoRasgado"]
    assert candle["min"][1] > -0.1 and 4 < candle["max"][1] < 5.5
    assert any(p.startswith("Chama_") and p.endswith("_Neon") for p in candle["parts"])
    foot = candle["part_centers"][next(p for p in candle["parts"] if p.startswith("Chama_"))][1] - 0.54
    assert abs(foot - float(re.search(r"Flame = ([\d.]+)", CLIMA).group(1))) < 0.1, "a chama cresce a partir do pavio"
    assert abs(bag["max"][1]) < 0.1 and -8.5 < bag["min"][1] < -7, "o saco pende do nó"
    for m in (candle, bag):
        assert m["triangles"] <= m["limit"]


def test_o_pastel_queimado_pinta_todas_as_pecas():
    burnt = CLIMA[CLIMA.index("Burnt = {"):]
    painted = set(re.findall(r"([0-9A-F]{6}) = \{", burnt[burnt.index("Paint = {"):burnt.index("Smoke = {")]))
    model = next(m for m in json.loads((ROOT / "art/blender/out/models.json").read_text()) if m["name"] == "ItemPastelGigante")
    assert painted == {re.search(r"_([0-9A-F]{6})", p).group(1) for p in model["parts"] if p != "Pivot"}
