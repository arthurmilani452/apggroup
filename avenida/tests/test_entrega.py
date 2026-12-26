"""Os sons da entrega do presente (art/sons/entrega.py): cada chave tem o seu arquivo, com o volume combinado, e andam junto com a cena (Shared/GiftActs)."""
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
SCENE = os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts", "GiftScene.luau")
TOOLS = ("make", "ui", "golpes")


def _load():
    """O entrega.py importa o make, o ui e o golpes da pasta dele; outros art/*/make.py existem, então os nomes voltam ao que eram."""
    before, path = {n: sys.modules.get(n) for n in TOOLS}, list(sys.path)
    try:
        for name in TOOLS + ("entrega",):
            spec = importlib.util.spec_from_file_location(name if name in TOOLS else "sons_entrega", os.path.join(ART, name + ".py"))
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


entrega = _load()
make = entrega.make
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_every_key_has_a_file():
    assert set(entrega.SOUNDS) == set(entrega.KEYS) == set(entrega.LOUD)
    assert sorted(os.listdir(os.path.join(ART, "entrega"))) == sorted(n + ".ogg" for n in entrega.SOUNDS)
    config, ids = _read(os.path.join(SHARED, "Config.luau")), _read(os.path.join(SHARED, "AssetIds.luau"))
    block = config[config.index("Config.Sounds = {"):]
    keys = dict(re.findall(r'\b(\w+) = "([^"]*)"', block[:block.index("\n}")]))
    for name, key in entrega.KEYS.items():
        sent = re.search(rf'^\tsom_entrega_{name} = "(rbxassetid://\d+)",$', ids, re.M)
        assert keys.get(key) == (sent.group(1) if sent else ""), key  # vazia até o som subir; depois, o ID do arquivo dela
    said = set(re.findall(r'sound\("(\w+)"|FX\.Sound\("(\w+)"', _read(SCENE)))
    assert {a or b for a, b in said} == set(entrega.KEYS.values())  # a cena toca os quatro, e nenhum outro


def test_link_uses_the_names_of_here():
    config = 'Config.Sounds = {\n\tGiftPru = "", GiftPum = "",\n}\n'
    ids = 'return {\n\tsom_entrega_pombo = "rbxassetid://7",\n\tsom_golpe_tampa = "rbxassetid://8",\n}\n'
    text, done = entrega.golpes.link(config, ids, entrega.KEYS, "som_entrega_")
    assert done == ["GiftPru"] and text == 'Config.Sounds = {\n\tGiftPru = "rbxassetid://7", GiftPum = "",\n}\n'


@needs_ffmpeg
@pytest.mark.parametrize("name", sorted(entrega.SOUNDS))
def test_short_and_not_loud(name):
    x = make.decode(os.path.join(ART, "entrega", name + ".ogg"))
    got = make.measure(x)
    low, high = (-24, -20) if name == "tampa" else (-21, -17.5)
    assert x.shape[1] == 1 and low <= got["I"] <= high and got["TP"] <= -2.5, (name, got)
    assert 0.5 <= len(x) / make.RATE <= 2.2, name
    assert np.max(np.abs(x[-200:])) < 0.02, name  # termina sem estalo
    made = entrega.SOUNDS[name]()
    assert abs(len(made) - len(x)) <= make.RATE * 0.01, name  # o arquivo é o deste script
    a, b = made[: len(x)], x[: len(made), 0]
    assert float(np.dot(a, b) / np.sqrt(np.dot(a, a) * np.dot(b, b))) > 0.97, name


def _power(x, a, b):
    return float(np.sqrt(np.mean(x[int(a * make.RATE): int(b * make.RATE)] ** 2)))


def test_the_prize_lands_on_the_chord():
    acts = _read(os.path.join(SHARED, "GiftActs.luau"))
    beat = {k: float(v) for k, v in re.findall(r"\b(\w+) = ([\d.]+)", acts[acts.index("local B = {"):].split("}")[0])}
    assert abs(beat["Catch"] - beat["Prize"] - entrega.ARRIVES) < 0.03
    x = entrega.SOUNDS["premio"]()
    assert _power(x, entrega.ARRIVES, entrega.ARRIVES + 0.15) > 1.6 * _power(x, entrega.ARRIVES - 0.2, entrega.ARRIVES - 0.02)


def test_the_lid_pops_and_the_pigeon_is_soft():
    def share(x, low, high):
        power, f = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / make.RATE)
        return power[(f >= low) & (f < high)].sum() / power.sum()
    lid, bird, prize = (entrega.SOUNDS[n]() for n in ("tampa", "pombo", "premio"))
    assert share(lid, 0, 200) < 0.45 and share(lid, 300, 3000) > 0.4  # o celular não toca o que é só grave
    assert share(bird, 250, 1100) > 0.9 and share(prize, 600, 6000) > 0.6
    assert _power(lid, 0, 0.1) > 4 * _power(lid, 0.3, 0.5)
