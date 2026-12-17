"""Dia e noite (fase 3, Task 22; spec A.8): o gerador põe o atributo NightGlow nas janelas (as de blocos e as âncoras de
modelos com a peça Janela) e deixa as luzes dos postes apagadas; o que liga e desliga roda na tela (NightLights.luau)."""
import json
import os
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


def test_glass_tower_bands_have_night_glow(mapa):
    """As faixas de vidro dos prédios distantes (versão em blocos do PredioFinanceiro) também acendem."""
    mp, _ = mapa
    bands = [p for p in _walk(mp) if p.name == "FarTowerBand" and p.props["Material"].value == common.M["Glass"]]
    assert bands
    assert all(p.attributes.get("NightGlow") is True for p in bands)


def test_anchors_with_model_windows_get_label(mapa):
    """A âncora de um modelo com a peça Janela_<cor> leva NightGlow = "Janela" (o rótulo a acender no clone); as outras não."""
    mp, anchors = mapa
    with_window = _models_with_window()
    seen = set()
    for m in _walk(mp):
        name = m.attributes.get("Model3D") if m.cls == "Model" else None
        if not name:
            continue
        if name in with_window:
            assert m.attributes.get("NightGlow") == "Janela", name
            seen.add(name)
        else:
            assert "NightGlow" not in m.attributes, name
    for name in ("CasinhaBairro1", "CasinhaBairro2", "CasinhaBairro3", "Mansao", "CasaVila1", "PredioFinanceiro1"):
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
    assert "Config.DayCycle = { Length = 720, Day = 480, Sunrise = 6.5, Sunset = 18.5, NightLights = true }" in cfg
    # a Cidade Neon fica com a hora da zona (fim de tarde)
    assert "FixedClock = true" in cfg
