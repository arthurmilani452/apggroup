"""O alarme da casa que está sendo roubada (Config.HomeAlarm): os dois sons do art/sons/alarme.py (a buzina e o toque baixo), a ligação com o Config.Sounds, e a
altura da cumeeira dos quatro modelos de casa, onde a sirene do HomeSiren pisa. Quem mede os arquivos pula se não houver ffmpeg."""
import importlib.util
import os
import re
import shutil
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SONS = os.path.join(HERE, "..", "art", "sons")
SRC = os.path.join(HERE, "..", "src")
SHARED = os.path.join(SRC, "ReplicatedStorage", "Shared")
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def _load():
    """O alarme.py importa o make, o ui e o golpes da pasta dele; outros art/*/make.py existem, então os nomes voltam ao que eram."""
    tools = ("make", "ui", "golpes")
    before, path = {n: sys.modules.get(n) for n in tools}, list(sys.path)
    try:
        for name in (*tools, "alarme"):
            spec = importlib.util.spec_from_file_location(name if name in tools else "sons_alarme", os.path.join(SONS, name + ".py"))
            module = importlib.util.module_from_spec(spec)
            if name in tools:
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


alarme = _load()
RATE = alarme.RATE


def _hear(name):
    return alarme.make.decode(os.path.join(SONS, "alarme", name + ".ogg"))


def _tone(x, start, stop, low, high):
    """A nota mais forte (Hz) de um pedaço (s), entre duas frequências."""
    y = x[int(start * RATE):int(stop * RATE)]
    size, f = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 17)), np.fft.rfftfreq(1 << 17, 1 / RATE)
    inside = (f >= low) & (f <= high)
    return float(f[inside][np.argmax(size[inside])])


def _loud(x, start, stop):
    return 20 * np.log10(max(1e-6, float(np.sqrt(np.mean(x[int(start * RATE):int(stop * RATE)] ** 2)))))


def test_the_sounds_the_keys_and_the_files():
    assert set(alarme.SOUNDS) == set(alarme.KEYS) == set(alarme.LOUD) == {"buzina", "baixo"}
    assert sorted(os.listdir(os.path.join(SONS, "alarme"))) == ["baixo.ogg", "buzina.ogg"]
    config, ids = _read(SHARED, "Config.luau"), _read(SHARED, "AssetIds.luau")
    block = config[config.index("Config.Sounds = {"):]
    keys = dict(re.findall(r'\b(\w+) = "([^"]*)"', block[:block.index("\n}")]))
    for name, key in alarme.KEYS.items():
        sent = re.search(rf'^\tsom_alarme_{name} = "(rbxassetid://\d+)",$', ids, re.M)
        assert keys.get(key) == (sent.group(1) if sent else ""), key  # vazia até o som subir; depois, o ID do arquivo dela
    text, done = alarme.golpes.link('Config.Sounds = {\n\tHomeHorn = "", HomeLow = "",\n}\n', 'return {\n\tsom_alarme_baixo = "rbxassetid://7",\n}\n', alarme.KEYS, "som_alarme_")
    assert done == ["HomeLow"] and 'HomeHorn = "", HomeLow = "rbxassetid://7"' in text


@needs_ffmpeg
def test_the_volume_and_the_length():
    horn = float(re.search(r"Config\.HomeAlarm = \{\n\tHorn = ([\d.]+)", _read(SHARED, "Config.luau")).group(1))
    assert alarme.HORN == horn and 3 <= horn <= 4  # "uns 3 a 4 s"
    for name in alarme.SOUNDS:
        x = _hear(name)
        got = alarme.make.measure(x)
        assert x.shape[1] == 1 and -19 <= got["I"] <= -17 and got["TP"] <= -2.5, (name, got)
        assert len(x) / RATE == pytest.approx({"buzina": horn, "baixo": 2.0}[name], abs=0.02), name


@needs_ffmpeg
def test_two_notes_answer_each_other_and_the_last_one_melts():
    """FÓN-FÓN, grave e aguda, duas vezes, e a comprida murcha: é o que faz a graça e não se confunde com a sirene."""
    x = _hear("buzina")[:, 0]
    low, high = alarme.LOW[0], alarme.HIGH[0]
    for at, notes in alarme.BLOWS:
        first = _tone(x, at + 0.06, at + 0.27, 290, 330 if notes is alarme.LOW else 450)
        assert first == pytest.approx(low if notes is alarme.LOW else high, rel=0.02), at
    assert high / low > 1.3
    start = _tone(x, alarme.LONG + 0.08, alarme.LONG + 0.4, 330, 450)
    end = _tone(x, alarme.LONG + 0.72, alarme.LONG + 0.84, 230, 340)  # antes do último latido; o par de cima da nota ainda está acima disto
    assert start == pytest.approx(high, rel=0.02) and end < 0.78 * start, (start, end)


@needs_ffmpeg
def test_the_dog_barks_in_the_gaps_and_the_bell_shakes():
    x = _hear("buzina")[:, 0]
    for at in alarme.BARKS[:4]:
        assert _loud(x, at, at + 0.09) > _loud(x, at - 0.05, at - 0.01) + 3, at  # cada latido pula por cima do sino
    # o sino, sozinho, no vão entre a buzina e o latido: agudo, acima de tudo que a corneta tem
    y = x[int(0.7 * RATE):int(0.735 * RATE)]
    power, f = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2, np.fft.rfftfreq(len(y), 1 / RATE)
    assert power[f > 1300].sum() > power[f < 700].sum()
    assert _loud(x, 3.44, 3.5) < _loud(x, 0, 3) - 12, "acaba sozinha, sem corte"


@needs_ffmpeg
def test_the_low_tone_loops_without_a_click_and_is_dull():
    x = _hear("baixo")[:, 0]
    assert max(np.max(np.abs(x[:300])), np.max(np.abs(x[-300:]))) < 0.003
    power, f = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / RATE)
    assert power[f > 1300].sum() < 0.03 * power.sum(), "abafado: não cansa"
    assert _tone(x, 0.2, 0.65, 250, 360) == pytest.approx(alarme.LOW[0], rel=0.02) and _tone(x, 1.2, 1.65, 380, 450) == pytest.approx(alarme.HIGH[0], rel=0.02)


def test_the_siren_stands_on_the_roof_of_the_four_houses():
    """O HomeSiren acha o cume pela ponta das empenas (casas em blocos) mais LIFT. O LIFT foi medido nos modelos da art/casas; aqui, que as empenas continuam onde ele procura."""
    code = _read(SRC, "StarterPlayer", "StarterPlayerScripts", "HomeSiren.luau")
    lift, sunk = (float(re.search(rf"^local {name} = ([\d.]+)", code, re.M).group(1)) for name in ("LIFT", "SUNK"))
    assert 0.8 <= lift <= 0.9 and sunk >= 4
    assert 'part.Name == "Gable"' in code
    builder = _read(SRC, "ServerScriptService", "Game", "PlotBuilder.luau")
    assert builder.count('"Gable"') >= 1
