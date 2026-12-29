"""Dia e noite (fase 3, Task 22; spec A.8): o gerador põe o atributo NightGlow nas janelas (as de blocos e as âncoras de
modelos com a peça Janela) e deixa as luzes dos postes apagadas; o que liga e desliga roda na tela (NightLights.luau)."""
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import common  # noqa: E402
import world  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
SRC = os.path.join(AVENIDA, "src")
MODELS_JSON = os.path.join(AVENIDA, "art", "blender", "out", "models.json")


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


@pytest.fixture(scope="module")
def mapa():
    common.reset()
    mp = world.build_world(build.read_asset_ids())[0]
    return mp, list(common.ANCHORS)


def _models_with_window():
    """Os modelos do Blender que têm uma peça Janela_<cor> que NÃO é neon (a de neon já é acesa)."""
    with open(MODELS_JSON, encoding="utf-8") as f:
        rows = json.load(f)
    return {r["name"] for r in rows if any(p.startswith("Janela_") and not p.endswith("_Neon") for p in r["parts"])}


def test_block_windows_have_night_glow(mapa):
    """Toda janela de casa, mansão e casinha de adobe (a peça Window) tem NightGlow, e há janelas de verdade no mapa."""
    mp, _ = mapa
    windows = [p for p in _walk(mp) if p.name == "Window" and p.cls == "Part" and "Boat" not in p.name]
    assert len(windows) >= 20, len(windows)
    bad = [p for p in windows if p.attributes.get("NightGlow") is not True]
    assert not bad, f"{len(bad)} janelas sem NightGlow"


def test_glass_towers_are_not_lit_slabs(mapa):
    """As torres de vidro (PredioFinanceiro) ficam como estão à noite: nem as faixas de vidro em blocos nem a âncora levam
    NightGlow (acesas, a pele inteira do prédio viraria uma coluna sólida de luz)."""
    mp, _ = mapa
    bands = [p for p in _walk(mp) if p.name == "FarTowerBand" and p.props["Material"].value == common.M["Glass"]]
    assert bands
    assert all("NightGlow" not in p.attributes for p in bands)
    towers = [m for m in _walk(mp) if m.cls == "Model" and m.attributes.get("Model3D", "").startswith("PredioFinanceiro")]
    assert towers and all("NightGlow" not in m.attributes for m in towers)


@pytest.fixture(scope="module")
def window_area():
    """{modelo: fração da superfície do modelo que é a peça Janela_<cor> não neon}, medida nos FBX (Blender)."""
    bpy = pytest.importorskip("bpy")
    out = {}
    for name in sorted(_models_with_window()):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(AVENIDA, "art", "blender", "out", f"{name}.fbx"))
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name != "Pivot"]
        total = sum(p.area for o in meshes for p in o.data.polygons)
        win = sum(p.area for o in meshes if o.name.startswith("Janela_") for p in o.data.polygons)
        out[name] = win / total
    return out


MAX_WINDOW_AREA = 0.10  # janelas de verdade ficam em 0,4% a 2,7% da superfície; a pele de vidro de uma torre, em ~40%


def test_night_windows_are_window_sized(window_area, mapa):
    """Acender a peça Janela_ inteira só vale quando ela são janelas (no máximo 10% da superfície do modelo: as casas, o farol e
    os outros ficam em 0,4% a 2,7%); as de pele inteira (as torres de vidro, ~40%) NÃO podem estar em NIGHT_WINDOWS. A lista é
    exatamente os modelos com Janela_ de janelas."""
    import swap

    # o prédio das bases (é o PlotBuilder que monta, sem NightGlow) e as armas na mão não são âncoras do mapa; se um dia forem, entram na lista
    base = {n for n in window_area if re.fullmatch(r"(Predio|Andar|Portaria)[1-8]|Arma[A-Z][A-Za-z]*[1-8]", n)}
    assert not base & {name for name, *_ in mapa[1]}, "o prédio das bases ou uma arma virou âncora do mapa"
    # o salão da casa não fica na rua, o Ferro-Velho por dentro só existe na cena de entrar, e a "janela" do MesaoArcade é o visor da fita cassete
    small = {n for n, a in window_area.items() if a <= MAX_WINDOW_AREA and n not in base and not n.startswith(("CasaDentro", "LojaSucata", "MesaoArcade"))}
    assert swap.NIGHT_WINDOWS == small, (swap.NIGHT_WINDOWS ^ small, window_area)
    for name in swap.NIGHT_WINDOWS:
        assert window_area[name] <= MAX_WINDOW_AREA, (name, window_area[name])
    skins = set(window_area) - small
    assert {"PredioFinanceiro1", "PredioFinanceiro2"} <= skins


BULBS = {"CofraoPredio": "Lampada,Janela", "RodaBase": "Lampada", "RodaFrutas": "Lampada"}


def test_anchors_with_model_windows_get_label(mapa):
    """A âncora de um modelo cujas Janela_ são janelas leva NightGlow = "Janela" (o rótulo a acender no clone); as da noite mais viva
    (swap.NIGHT_LABELS e NIGHT_BOARDS), o rótulo delas, e o letreiro e a entrada da zona também NightSign (o nome que acende); o Banco Cofrão e a
    Roda das Frutas acendem as lâmpadas deles do mesmo jeito (BULBS); as outras não levam nada."""
    import swap

    mp, anchors = mapa
    seen = set()
    for m in _walk(mp):
        name = m.attributes.get("Model3D") if m.cls == "Model" else None
        if not name:
            continue
        label = "Janela" if name in swap.NIGHT_WINDOWS else swap.NIGHT_LABELS.get(name) or swap.NIGHT_BOARDS.get(name)
        if label:
            assert m.attributes.get("NightGlow") == label, name
            assert m.attributes.get("NightSign", False) is (name in swap.NIGHT_BOARDS), name
            seen.add(name)
        elif m.attributes.get("NightSign"):
            assert m.attributes["NightGlow"] == BULBS.get(name, "NomePt,NomeEn") and 0.4 <= m.attributes["NightTone"] <= 1, name
        else:
            assert "NightGlow" not in m.attributes, name
    for name in ("CasinhaBairro1", "CasinhaBairro2", "CasinhaBairro3", "Mansao", "CasaVila1"):
        assert name in seen, f"nenhuma âncora {name} no mapa"


def test_lamp_lights_start_off(mapa):
    """As luzes dos postes (StreetLamp e GardenLamp) começam apagadas e levam NightLight; os postes de jardim sem luz continuam
    sem luz."""
    mp, _ = mapa
    lamps = [m for m in _walk(mp) if m.cls == "Model" and m.name in ("StreetLamp", "GardenLamp")]
    assert len(lamps) >= 40, len(lamps)
    lights = []
    for lamp in lamps:
        lights += [d for d in _walk(lamp) if d.cls in ("PointLight", "SpotLight")]
    assert len(lights) >= 30, len(lights)
    for light in lights:
        assert light.props.get("Enabled") is False, light.name
        assert light.attributes.get("NightLight") is True


def test_config_and_wiring():
    with open(os.path.join(SRC, "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        cfg = f.read()
    assert "Config.DayCycle = { Length = 720, Day = 480, Sunrise = 6.5, Sunset = 18.5, NightLights = true, SkyDusk = 1 }" in cfg
    # a Cidade Neon fica com a hora da zona (fim de tarde)
    assert "FixedClock = true" in cfg
