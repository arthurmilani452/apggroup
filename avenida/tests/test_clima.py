"""O clima maluco no mapa e no código: os ganchos, a ordem dos sistemas, onde ficam as velas e os dois modelos"""
import functools
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "builder"))

import common  # noqa: E402
import estica  # noqa: E402
import placas  # noqa: E402

GAME = ROOT / "src/ServerScriptService"
SCREEN = ROOT / "src/StarterPlayer/StarterPlayerScripts"
CONFIG = (ROOT / "src/ReplicatedStorage/Shared/Config.luau").read_text()
CLIMA = CONFIG[CONFIG.index("Config.Clima = {"):CONFIG.index("-- Pedestres nas calçadas")]
ROAD_HALF = common.MAP["AvenueWidth"] / 2  # a meia pista
# x da entrada de cada zona aberta e, no fim, da barreira
ENTRIES = [common.MAP["AvenueStartX"] + common.MAP["ZoneLength"] * k for k in range(common.MAP["ActiveZones"] + 1)]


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


@functools.lru_cache(maxsize=1)
def every_box():
    """as caixas do mapa que se veem (x0, x1, z0, z1, nome, y0, y1), também os blocos que um modelo do Blender troca (o vaso da porta)"""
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
        if hx < 60 and hz < 60:
            boxes.append((x - hx, x + hx, z - hz, z + hz, props["Name"].text, y - hy, y + hy))
    return boxes


@pytest.fixture(scope="module")
def solid():
    """as caixas que ocupam lugar perto do chão"""
    return [b[:5] for b in every_box() if b[6] > 0.6 and b[5] < 4]


def high_boxes():
    """as caixas do mapa que passam por cima da avenida (x0, x1, z0, z1, nome, y0, y1)"""
    return [b for b in every_box() if b[6] > 11 and b[1] > ENTRIES[0] and b[0] < ENTRIES[-1] + 1 and b[2] < ROAD_HALF and b[3] > -ROAD_HALF]


def test_as_velas_ficam_na_calcada_sem_nada_em_cima(solid):
    spots = [(float(x), float(z)) for x, z in re.findall(r"\{ ([\d.]+), (-?[\d.]+) \}", CLIMA[CLIMA.index("Candles = {"):CLIMA.index("Torch = {")])]
    assert len(spots) == 10
    for x, z in spots:
        assert ROAD_HALF < abs(z) < estica.Z(30), "na calçada"
        inside = [n for a, b, c, d, n in solid if a - 1.3 < x < b + 1.3 and c - 1.3 < z < d + 1.3]
        assert not inside, f"a vela em {x}, {z} encosta em {inside}"


def number(name, text=CLIMA):
    return float(re.search(name + r" = (-?[\d.]+)", text).group(1))


def test_o_helicoptero_nao_encosta_em_nada():
    """ele com o saco pendurado: por cima dos arcos das zonas (os do mapa e, quando existirem, os do Blender) e, na Cidade Neon, por baixo dos carros
    voadores; entre os arcos o saco passa livre da rua"""
    import neon
    models = {m["name"]: m for m in json.loads((ROOT / "art/blender/out/models.json").read_text())}
    chopper = CLIMA[CLIMA.index("Chopper = {"):CLIMA.index("Fall = {")]
    arch, under = re.search(r"Arch = \{([^}]*)\}", chopper).group(1), re.search(r"Under = \{([^}]*)\}", chopper).group(1)
    scale, bob = number("Scale", chopper), 0.8
    below = number("Rope", chopper) - 0.6 - models["SacoRasgado"]["min"][1] * number("BagScale", chopper) + bob  # do pé dele à barriga do saco
    above = models["Helicoptero"]["max"][1] * scale + bob
    wide = number("Sway", chopper) + models["SacoRasgado"]["max"][0] * number("BagScale", chopper) + 1
    over = [(n, y1) for a, b, c, d, n, y0, y1 in high_boxes() if c < wide and d > -wide]
    assert max(y1 for _, y1 in over) > 22, "os arcos do mapa"
    # o tamanho de cada um na rua larga (a escala da âncora dele)
    grow = {**{a["model"]: a.get("grow", placas.GROW) for a in placas.ARCHES.values()}, placas.SOON["model"]: placas.SOON["grow"]}
    assert set(grow) >= {"Arco" + n for n in ("Bairro", "Praia", "Deserto", "Neon", "Nobre", "Financeiro", "Obra")}
    tops = over + [(n, models[n]["max"][1] * g) for n, g in grow.items() if n in models]
    for name, top in tops:
        assert number("High", arch) - below > top + 0.5, f"o saco encosta em {name}, que vai até {top}"
    cars = min(route[0] for route in neon.SKY_ROUTES)
    assert number("High", under) + above < cars - 1, "embaixo dos carros voadores"
    street = [(n, y1) for a, b, c, d, n, y0, y1 in high_boxes() if c < wide and d > -wide and all(b < x - 14 or a > x + 14 for x in ENTRIES)]
    for name, top in street:
        assert number("High", under) - below > top, f"o saco encosta em {name}, no meio da zona"


def test_o_pastel_queimado_passa_ao_lado_do_letreiro():
    """do tacho, no telhado da Pastelaria, até a avenida (a conta do ClimaFX: cai a 70): ele não atravessa o letreiro, a parede nem o boneco inflável
    do item dourado (Config.Loot.Shine.Street: 15 de altura, a boia com 6,6 de raio)"""
    stove, burnt = CLIMA[CLIMA.index("Stove = {"):], CLIMA[CLIMA.index("Burnt = {"):]
    x0, y0, z0 = (float(v) for v in re.search(r"At = \{ ([\d.]+), ([\d.]+), ([\d.]+) \}", stove).groups())
    a, b, c, d = (float(v) for v in re.search(r"To = \{ X = \{ ([\d.]+), ([\d.]+) \}, Z = \{ (-?[\d.]+), ([\d.]+) \}", burnt).groups())
    time, half = number(r"\bTime", burnt), number("Size", burnt) / 2
    near = [q for q in every_box() if q[1] > 130 and q[0] < 240 and q[3] > 12 and q[2] < estica.Z(45) and q[6] > 17]
    assert any("Placa" in q[4] or "Sign" in q[4] for q in near), "o letreiro está na conta"
    gx, gy, gz = (float(v) for v in re.search(r"Pastelaria = \{ Roof = \{ ([\d.]+), ([\d.]+), ([\d.]+) \}, Board", CONFIG).groups())
    near.append((gx - 6.6, gx + 6.6, gz - 6.6, gz + 6.6, "o boneco inflável", gy, gy + 15))
    for i in range(9):
        for to_z in (c, 0, d):
            to_x = a + (b - a) * i / 8
            for k in range(1, 90):
                t = time * k / 90
                x, z = x0 + (to_x - x0) * t / time, z0 + (to_z - z0) * t / time
                y = y0 + ((0.2 - y0) / time + 35 * time) * t - 35 * t * t
                if z < 14:
                    break
                hit = [q[4] for q in near if q[0] - half < x < q[1] + half and q[2] - half < z < q[3] + half and q[5] - half < y < q[6] + half]
                assert not hit or t < 0.12, f"em {x:.0f}, {y:.0f}, {z:.0f} ele encosta em {hit}"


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
