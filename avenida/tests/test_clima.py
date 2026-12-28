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
import shops  # noqa: E402
import small_shops as small  # noqa: E402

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
    assert "Registry.Clima" not in police  # sem a neblina, nenhum clima muda o que a polícia enxerga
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
    # uma por loja, na porta dela: o apagão apaga o letreiro de todas (as que entraram depois ficavam um buraco preto na calçada)
    doors = {**{sid: (shops.center_x(sid), shops.SIDE[sid]) for sid in common.SHOPS}, **{sid: (small.center_x(sid), row["side"]) for sid, row in small.SHOPS.items()}}
    lit = {sid: [(x, z) for x, z in spots if abs(x - cx) < 22 and (z > 0) == (side > 0)] for sid, (cx, side) in doors.items()}
    assert {sid: len(near) for sid, near in lit.items()} == dict.fromkeys(doors, 1) and len(spots) == len(doors), lit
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


def test_a_tempestade_de_areia_saiu():
    """pedido do dono: nem a neblina de pastel (a fumaça bege que cobria a rua) nem a poeira que soprava no Deserto; ninguém mais fala delas"""
    shared = ROOT / "src/ReplicatedStorage/Shared"
    for path in (SCREEN / "ClimaFX.luau", GAME / "Game/Clima.luau", shared / "ClimaRules.luau"):
        text = path.read_text()
        assert "Pastel" not in text and "neblina" not in text.lower(), path.name
    assert "Pastel" not in CLIMA and "NEBLINA" not in CLIMA
    weather = CONFIG[CONFIG.index("Config.Weather = {"):CONFIG.index("-- Clima maluco (as contas")]
    assert "Poeira" not in weather and "Deserto" not in weather
    assert "CLIMA_ON_Pastel" not in (shared / "Strings.luau").read_text()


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
