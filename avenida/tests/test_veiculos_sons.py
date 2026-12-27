"""Os sons dos veículos (art/sons/veiculos.py): cada chave tem o seu arquivo, com o volume combinado; os da caixa andam junto com a cena, o galope com as patas da
capivara, e nenhum laço tem emenda."""
import importlib.util
import os
import re
import shutil
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "art", "sons")
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
SCREENS = os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts")
TOOLS = ("make", "ui", "golpes", "raras")


def _load():
    """O veiculos.py importa o make, o ui, o golpes e o raras da pasta dele; outros art/*/make.py existem, então os nomes voltam ao que eram."""
    before, path = {n: sys.modules.get(n) for n in TOOLS}, list(sys.path)
    try:
        for name in TOOLS + ("veiculos",):
            spec = importlib.util.spec_from_file_location(name if name in TOOLS else "sons_veiculos", os.path.join(ART, name + ".py"))
            module = importlib.util.module_from_spec(spec)
            if name in TOOLS:
                sys.modules[name] = module
            spec.loader.exec_module(module)
        return module
    finally:
        sys.path[:] = path
        for name, old in before.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


sons = _load()
make = sons.make
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def _config():
    """Só o bloco dos veículos."""
    text = _read(SHARED, "Config.luau")
    return text[text.index("Config.FX.Rides = {"):]


def _power(x, a, b):
    return float(np.sqrt(np.mean(x[int(a * make.RATE): int(b * make.RATE)] ** 2)))


def test_every_key_has_a_file_and_every_sound_is_used():
    assert set(sons.SOUNDS) == set(sons.KEYS) == set(sons.LOUD) and set(sons.LOOPS) < set(sons.SOUNDS)
    assert sorted(os.listdir(os.path.join(ART, "veiculos"))) == sorted(n + ".ogg" for n in sons.SOUNDS)
    config, ids = _config(), _read(SHARED, "AssetIds.luau")
    keys = dict(re.findall(r'\b(Veic\w+) = "((?:rbxassetid://\d+)?)"', config[config.index("for name, id in {"):]))
    assert set(keys) == set(sons.KEYS.values())
    for name, key in sons.KEYS.items():
        sent = re.search(rf'^\tsom_veiculos_{name} = "(rbxassetid://\d+)",$', ids, re.M)
        assert keys[key] == (sent.group(1) if sent else ""), key  # vazia até o som subir; depois, o ID do arquivo dela
    events = dict(re.findall(r'(\w+) = "(Veic\w+)"', re.search(r"\n\tSounds = \{(.*?)\}", config).group(1)))
    loops = dict(re.findall(r'(\w+) = "(Veic\w+)"', re.search(r"\n\tLoops = \{(.*?)\}", config).group(1)))
    assert set(loops) == {"Bicicleta", "Patinete", "Rolima", "Hoverboard", "Carrinho", "Capivara"}
    assert set(loops.values()) == {sons.KEYS[n] for n in sons.LOOPS}
    said = set(re.findall(r'FX\.Sound\("(Veic\w+)"', _read(SCREENS, "RideFX.luau") + _read(SCREENS, "RideScene.luau")))
    assert said | set(events.values()) | set(loops.values()) == set(sons.KEYS.values())  # nenhum som sobrando, nenhum faltando
    moves = "".join(_read(SHARED, n + ".luau") for n in ("RideMoves", "RideMovesA", "RideMovesB"))
    for event in events:
        assert re.search(rf"[eE]vents\.{event} = |\b{event} = (?:true|k|math)", moves), event  # o jeito de andar dá esse aviso


def test_link_uses_the_names_of_here():
    config = 'for name, id in {\n\tVeicSobe = "", VeicCai = "",\n} do\n'
    ids = 'return {\n\tsom_veiculos_cai = "rbxassetid://7",\n\tsom_golpe_tampa = "rbxassetid://8",\n}\n'
    text, done = sons.link(config, ids)
    assert done == ["VeicCai"] and text == 'for name, id in {\n\tVeicSobe = "", VeicCai = "rbxassetid://7",\n} do\n'
    real, none = sons.link(_config(), "return {}")
    assert none == [] and real == _config()


@needs_ffmpeg
@pytest.mark.parametrize("name", sorted(sons.SOUNDS))
def test_sound_files(name):
    x = make.decode(os.path.join(ART, "veiculos", name + ".ogg"))
    got = make.measure(x)
    assert x.shape[1] == 1 and abs(got["I"] - sons.LOUD[name]) <= 0.8 and got["TP"] <= -2.0, (name, got)
    assert 0.4 <= len(x) / make.RATE <= 1.9, name
    made = sons.SOUNDS[name]()
    assert len(x) >= len(made) - make.RATE * 0.01, name
    a = made if name in sons.LOOPS else sons.tamed(made)
    n = min(len(a), len(x))
    assert float(np.dot(a[:n], x[:n, 0]) / np.sqrt(np.dot(a[:n], a[:n]) * np.dot(x[:n, 0], x[:n, 0]))) > 0.94, name  # o arquivo é o deste script
    if name not in sons.LOOPS:
        assert np.max(np.abs(x[-200:])) < 0.02, name  # termina sem estalo


@pytest.mark.parametrize("name", sons.LOOPS)
def test_loops_have_no_seam(name):
    """Onde o fim encontra o começo não há degrau nem buraco: o salto cabe no que o som já faz, e a força ali é a do resto."""
    x = sons.SOUNDS[name]()
    step = np.abs(np.diff(x))
    assert abs(x[0] - x[-1]) <= max(np.quantile(step, 0.995), 1e-4), name
    seam = np.concatenate([x[-int(0.12 * make.RATE):], x[: int(0.12 * make.RATE)]])
    pieces = [_power(x, a, a + 0.24) for a in np.arange(0.1, len(x) / make.RATE - 0.35, 0.05)]
    assert 0.6 * min(pieces) <= _power(seam, 0, 0.24) <= 1.5 * max(pieces), name


def test_the_crate_keeps_the_time_of_the_scene():
    scene = _config()[_config().index("Config.FX.Rides.Scene = {"):]
    one = {k: float(v) for k, v in re.findall(r"\b(Land|Burst|Fall) = ([\d.]+)", scene[: scene.index("Eye")])}
    knock = [float(v) for v in re.search(r"Knock = \{ ([\d., ]+) \}", scene).group(1).split(",")]
    waits = [float(v) for v in re.findall(r"Parede\w = \{ -?\d, -?\d, ([\d.]+) \}", _read(SHARED, "RideCut.luau"))]
    assert np.allclose([k - one["Land"] for k in knock], sons.KNOCK, atol=0.005) and one["Fall"] == sons.FALL and sorted(waits) == sons.WALLS
    fall, burst = sons.SOUNDS["caixa_cai"](), sons.SOUNDS["caixa_abre"]()
    assert _power(fall, 0, 0.05) > 1.5 * _power(fall, 0.07, 0.115)  # o baque é o mais forte
    for at in sons.KNOCK:
        assert _power(fall, at, at + 0.03) > 1.25 * _power(fall, at - 0.025, at), at  # cada tranco se ouve
    assert _power(burst, sons.FALL, sons.FALL + 0.13) > 1.3 * _power(burst, sons.FALL - 0.1, sons.FALL - 0.01)  # as paredes batendo
    assert len(fall) / make.RATE > one["Burst"] - one["Land"]  # um emenda no outro
    assert _power(burst, 0.68, 0.8) > 1.1 * _power(burst, 0.62, 0.675)  # a última nota da fanfarra


def test_the_gallop_keeps_the_pace_of_the_paws():
    slow, fast = (float(v) for v in re.search(r"capy: Kit\.Act = \{ Cadence = \{ ([\d.]+), ([\d.]+) \}", _read(SHARED, "RideMovesB.luau")).groups())
    base, more = (float(v) for v in re.search(r"loop\.PlaybackSpeed = ([\d.]+) \+ ([\d.]+) \* rider\.Fast", _read(SCREENS, "RideFX.luau")).groups())
    assert abs(sons.BEAT * base / slow - 1) < 0.05 and abs(sons.BEAT * (base + more) / fast - 1) < 0.05
    x = sons.SOUNDS["galope"]()
    turns = len(x) / make.RATE * sons.BEAT
    assert abs(turns - round(turns)) < 1e-3  # voltas inteiras: o laço não tropeça
    for k in range(1, 2 * round(turns)):
        at = k * 0.5 / sons.BEAT
        assert _power(x, at, at + 0.04) > 2 * _power(x, at - 0.05, at - 0.005), k
    assert re.search(r'Hush = \{ Capivara = "Step" \}', _config())


def test_the_phone_plays_them():
    """O alto-falante do celular não toca o que é só grave: todo som tem um bom pedaço acima de 200 Hz."""
    for name, draw in sons.SOUNDS.items():
        x = draw()
        power, f = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / make.RATE)
        assert power[f >= 200].sum() / power.sum() > 0.35, name
