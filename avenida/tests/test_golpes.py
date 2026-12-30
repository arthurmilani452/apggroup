"""Os sons das pancadas e da fuga (art/sons/golpes.py): cada chave tem o seu arquivo, curto, baixo e com o timbre do material."""
import importlib.util
import itertools
import os
import re
import shutil
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "art", "sons")
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")


def _load():
    """O golpes.py importa o make e o ui da pasta dele; outros art/*/make.py existem, então os nomes voltam ao que eram."""
    before = {n: sys.modules.get(n) for n in ("make", "ui")}
    path = list(sys.path)
    try:
        for name in ("make", "ui"):
            spec = importlib.util.spec_from_file_location(name, os.path.join(ART, name + ".py"))
            sys.modules[name] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sys.modules[name])
        spec = importlib.util.spec_from_file_location("sons_golpes", os.path.join(ART, "golpes.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path[:] = path
        for name, old in before.items():
            if old is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old


golpes = _load()
make = golpes.make
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")
HITS = [n for n, key in golpes.KEYS.items() if key.startswith("Hit_")]
LONG = {"voo": 3.05}  # o voo da câmera na abertura: cresce com a velocidade e acaba quando ela para na porta da Joalheria


def _read(name):
    with open(os.path.join(SHARED, name), encoding="utf-8") as f:
        return f.read()


def test_every_key_has_a_file():
    assert set(golpes.SOUNDS) == set(golpes.KEYS) and len(set(golpes.KEYS.values())) == len(golpes.KEYS) == 40
    assert sorted(os.listdir(os.path.join(ART, "golpes"))) == sorted(n + ".ogg" for n in golpes.SOUNDS)
    config, ids = _read("Config.luau"), _read("AssetIds.luau")
    block = config[config.index("Config.Sounds = {"):]
    block = block[:block.index("\n}")]
    keys = dict(re.findall(r'\b(\w+) = "([^"]*)"', block))
    for name, key in golpes.KEYS.items():
        # vazia até o som subir; depois, o ID do arquivo dela
        sent = re.search(rf'^\tsom_golpe_{name} = "(rbxassetid://\d+)",$', ids, re.M)
        assert keys.get(key) == (sent.group(1) if sent else ""), key
    # nenhuma pancada do jogo ficou sem som feito: as três de zoeira tocam o de outra coisa que o jogo já tem
    borrowed = {k for k in keys if k in ("Hit_LancaRede", "Hit_EscopetaEspuma", "Hit_BazucaGrana") and keys[k] in {v for n, v in keys.items() if n != k and v}}
    assert {k for k in keys if k.startswith("Hit_")} <= set(golpes.KEYS.values()) | borrowed


def test_link_fills_only_what_was_sent():
    config = 'Config.Other = { Slip = "" }\nConfig.Sounds = {\n\tHit_Soco = "", Slip = "", -- nota\n\tSkate = "",\n}\n'
    ids = 'return {\n\tsom_golpe_soco = "rbxassetid://11",\n\tsom_golpe_escorrega = "rbxassetid://22",\n}\n'
    text, done = golpes.link(config, ids)
    assert done == ["Hit_Soco", "Slip"]
    assert text == 'Config.Other = { Slip = "" }\nConfig.Sounds = {\n\tHit_Soco = "rbxassetid://11", Slip = "rbxassetid://22", -- nota\n\tSkate = "",\n}\n'


@needs_ffmpeg
@pytest.mark.parametrize("name", sorted(golpes.SOUNDS))
def test_short_and_quiet(name):
    x = make.decode(os.path.join(ART, "golpes", name + ".ogg"))
    got, seconds = make.measure(x), len(x) / make.RATE
    assert x.shape[1] == 1, name
    if name in golpes.LOUD:
        assert golpes.LOUD[name] - 1 <= got["I"] <= golpes.LOUD[name] + 0.5 <= -17.5, (name, got)
    else:
        assert -30 <= got["I"] <= -23, (name, got)
    assert got["TP"] <= -5.5, (name, got)
    assert 0.49 <= seconds <= (0.6 if name in HITS else LONG.get(name, 1.7)), (name, seconds)
    assert np.max(np.abs(x[-200:])) < 0.02, name  # termina sem estalo
    loud = np.nonzero(np.abs(x[:, 0]) > 0.1 * np.max(np.abs(x)))[0][0] / make.RATE
    assert loud < 0.08 or name in LONG, (name, loud)  # começa junto com o golpe


def test_the_flight_follows_the_camera():
    """O vento do voo: quase nada enquanto o letreiro aparece, forte no meio da avenida, e parado quando a cena corta para a Joalheria."""
    config = _read("Config.luau")
    shot = config[config.index('Id = "letreiro", Time = '):]
    starts, speed = map(float, re.search(r'\{ ([\d.]+), "Flight", ([\d.]+) \}', shot).groups())
    x = golpes.SOUNDS["voo"]()
    strong = lambda a, b: float(np.sqrt(np.mean(x[int(a * make.RATE): int(b * make.RATE)] ** 2)))
    assert strong(0, 0.3) < 0.25 * strong(1.2, 2.3) and strong(2.85, 3.0) < 0.35 * strong(1.2, 2.3)
    assert abs(starts + 2.6 / speed - float(re.search(r'Time = ([\d.]+)', shot).group(1))) < 0.2  # acaba junto com o quadro
    # e cada "vup" do som cai quando a câmera passa pelo arco (x no mapa: o letreiro da praça e as entradas das zonas)
    keys = [tuple(map(float, k)) for k in re.findall(r"\{ ([\d.]+), \{ ([\d.]+), [\d.]+, -?[\d.]+ \}", shot[:shot.index("Actors")])]
    was = [(0, 10), (0.5, 10.6), (1.05, 34), (1.35, 72), (2.7, 860), (3.1, 1112)]  # a câmera para a qual o som foi feito (começava em 0,5 s)
    assert [x for _, x in keys] == [x for _, x in was]
    for at in (0.69, 1.36, 1.71, 2.05, 2.43):
        x = np.interp(at + 0.5, [t for t, _ in was], [x for _, x in was])
        assert abs(np.interp(x, [x for _, x in keys], [t for t, _ in keys]) - (starts + at / speed)) < 0.06, at


def test_the_golden_biscuit_follows_the_scene():
    """A mordida, o giro e o clarão da transformação do cachorro caem nas horas do Shared/DogChange."""
    scene = _read("DogChange.luau")
    beats = {k: float(v) for k, v in re.findall(r"(\w+) = ([\d.]+)", re.search(r"DogChange\.Beats = \{(.*?)\}", scene).group(1))}
    crunch, gulp = (float(re.search(rf"\b{name}\b[^=\n]*= [^\n]*", scene) and dict(zip(*[[w.strip() for w in side.split(",")] for side in line.split(" = ")]))[name])
                    for name in ("CRUNCH", "GULP") for line in [re.search(rf"^local ([^\n]*\b{name}\b[^\n]*?)(?: --[^\n]*)?$", scene, re.M).group(1)])
    level = lambda x, a, b: float(np.sqrt(np.mean(x[int(a * make.RATE): int(b * make.RATE)] ** 2)))
    croc = golpes.SOUNDS["fera_croc"]()
    chew, swallow = crunch - beats["Bite"], gulp - beats["Bite"]
    assert level(croc, 0, 0.1) > 1.5 * level(croc, chew, chew + 0.1) > 6 * level(croc, 0.35, chew - 0.02)  # morde forte, pausa, mastiga mais baixo
    assert level(croc, swallow, swallow + 0.15) > 6 * level(croc, swallow + 0.19, swallow + 0.23)  # e engole por último
    spin = golpes.SOUNDS["fera_sobe"]()
    assert abs(len(spin) / make.RATE - (beats["Born"] - beats["Rise"])) < 0.02 and level(spin, 0.8, 1.0) > 2 * level(spin, 0, 0.2)
    born = golpes.SOUNDS["fera_nasce"]()
    bark = beats["Pose"] - beats["Born"]
    assert level(born, bark, bark + 0.2) < 0.2 * level(born, 0, 0.2)  # na hora do latido o acorde já é só um restinho


def _timbre(name):
    """Quanto da força está em cada faixa (8 oitavas a partir de 60 Hz), e por quanto tempo soa."""
    x = golpes.SOUNDS[name]()
    power = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / make.RATE)
    bands = np.array([power[(f >= 60 * 2 ** k) & (f < 120 * 2 ** k)].sum() for k in range(8)])
    level = np.abs(x) / np.max(np.abs(x))
    return bands / bands.sum(), np.nonzero(level > 0.1)[0][-1] / make.RATE


def test_each_material_has_its_own_timbre():
    marks = {n: _timbre(n) for n in HITS}
    for a, b in itertools.combinations(HITS, 2):
        far = np.abs(marks[a][0] - marks[b][0]).sum() / 2 + abs(marks[a][1] - marks[b][1])
        assert far > 0.12, (a, b, far)
    # carne e cassetete são graves; alumínio é o mais agudo e o que mais canta
    centre = {n: float((marks[n][0] * np.arange(8)).sum()) for n in HITS}
    assert max(centre["soco"], centre["seguranca"]) < min(centre[n] for n in HITS if n not in ("soco", "seguranca"))
    assert centre["taco_aluminio"] == max(centre.values()) and marks["taco_aluminio"][1] > marks["taco_madeira"][1]
