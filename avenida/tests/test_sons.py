"""Sons de cada lugar (Task 23): os laços de avenida/art/sons (feitos pelo make.py a partir de art/sons/originais), o volume de
cada um e a ligação com o Config.Ambience. As contas do make.py rodam sem ffmpeg; o que mede os arquivos pula se não houver ffmpeg."""
import importlib.util
import os
import re
import shutil

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "art", "sons")
CONFIG = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "Config.luau")
ASSET_IDS = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "AssetIds.luau")
# outros art/*/make.py também existem (o test_ground importa um como "make"): este vai por outro nome
_spec = importlib.util.spec_from_file_location("sons_make", os.path.join(ART, "make.py"))
make = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make)

LOOPS = ["bairro", "deserto", "neon", "nobre", "praca", "praia"]
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------------------
# as contas (sem ffmpeg)
# ---------------------------------------------------------------------------

def test_the_table_of_sounds():
    assert sorted(make.SOUNDS) == sorted(LOOPS + ["boing"])
    for name in LOOPS:
        assert make.SOUNDS[name]["kind"] == "loop", name
    assert make.SOUNDS["boing"]["kind"] == "effect"
    # o dono achou os originais altos: ambiente a -26 LUFS, a música do neon a -28, o boing (efeito curto) a -18
    assert make.AMBIENT == -26 and make.MUSIC == -28 and make.EFFECT == -18
    for name in ["bairro", "deserto", "nobre", "praca", "praia"]:
        assert make.SOUNDS[name]["target"] == make.AMBIENT, name
    assert make.SOUNDS["neon"]["target"] == make.MUSIC and make.SOUNDS["boing"]["target"] == make.EFFECT
    # o neon (100 BPM, 4 tempos por compasso) volta no compasso: 16 compassos exatos
    assert make.BAR == pytest.approx(2.4)
    assert make.SOUNDS["neon"]["length"] == pytest.approx(16 * make.BAR)
    # os laços de ambiente misturam 2 s do fim no começo; o trecho cabe nos 30 s gerados
    for name in ["bairro", "deserto", "nobre", "praca", "praia"]:
        s = make.SOUNDS[name]
        assert s["fade"] == 2 and s["start"] + s["length"] + s["fade"] <= 30.0, name


def test_loop_crossfades_the_tail_into_the_head():
    """O laço tem `length` amostras; o começo mistura (potência constante) o que vem DEPOIS do fim do trecho com o começo dele, então a
    última amostra emenda na primeira como duas vizinhas do original."""
    x = np.arange(1000, dtype=np.float64).reshape(-1, 1) * np.array([[1.0, -1.0]])  # rampa, 2 canais
    out = make.loop(x, start=100, length=600, fade=50)
    assert out.shape == (600, 2)
    assert np.allclose(out[0], x[700])  # na emenda: só o que vem depois do fim (peso 1), o começo entra com peso 0
    assert np.allclose(out[50:], x[150:700])  # depois da mistura, o trecho como era
    assert np.allclose(out[-1], x[699])
    # potência constante: os dois pesos ao quadrado somam 1 em toda a mistura
    w_in, w_out = make.crossfade_weights(50)
    assert len(w_in) == 50 and np.allclose(w_in ** 2 + w_out ** 2, 1.0)
    assert w_in[0] == 0 and w_out[0] == 1 and np.all(np.diff(w_in) > 0)
    with pytest.raises(ValueError):
        make.loop(x, start=100, length=880, fade=50)  # passa do fim do original


def test_trim_silence_and_gain():
    rate = make.RATE
    x = np.zeros((rate, 1))
    x[int(0.2 * rate):int(0.5 * rate), 0] = 0.5  # som de 0,2 a 0,5 s
    out = make.trim_silence(x)
    assert abs(len(out) / rate - 0.3) < 0.03  # o silêncio do começo e do fim sai (sobra um fio)
    assert abs(out[-1, 0]) < 1e-3  # termina em zero (sem estalo)
    # o ganho: chega ao alvo sem passar do pico
    assert make.gain_for({"I": -30.0, "TP": -12.0}, -26.0) == pytest.approx(4.0)
    assert make.gain_for({"I": -13.5, "TP": -0.7}, -28.0) == pytest.approx(-14.5)
    assert make.gain_for({"I": -20.0, "TP": -2.0}, -18.0) == pytest.approx(make.CEILING + 2.0)  # o pico manda


def test_ambience_keys_have_files():
    """Cada som do Config.Ambience.Zones é um laço do make.py, com o arquivo em art/sons e o original em art/sons/originais."""
    m = re.search(r"^Config\.Ambience = \{ Volume = 0\.35, Fade = 2, Zones = \{ \[0\] = (.*?) \} \}$", _read(CONFIG), re.M)
    assert m, "Config.Ambience fora do formato do brief"
    keys = re.findall(r'"(som_[a-z]+)"', m.group(1))
    assert keys == ["som_praca", "som_bairro", "som_praia", "som_deserto", "som_neon", "som_nobre", "som_bairro"]  # (o do Centro Financeiro é o do Bairro)
    for key in keys:
        name = key[len("som_"):]
        assert make.SOUNDS[name]["kind"] == "loop", key
    for name in make.SOUNDS:
        assert os.path.exists(os.path.join(ART, name + ".ogg")), name
        assert os.path.exists(os.path.join(ART, "originais", name + ".mp3")), name
    # só os .ogg feitos ficam na pasta que sobe (os originais ficam na subpasta)
    assert sorted(f for f in os.listdir(ART) if f.endswith((".mp3", ".ogg"))) == sorted(n + ".ogg" for n in make.SOUNDS)


def test_sounds_were_uploaded():
    """Os 7 sons têm ID no Shared/AssetIds (tools/roblox_assets.py --kind audio) e o Boing do trampolim usa o som_boing."""
    ids = dict(re.findall(r'^\t(som_[a-z]+) = "(rbxassetid://\d+)",$', _read(ASSET_IDS), re.M))
    assert sorted(ids) == sorted("som_" + n for n in make.SOUNDS)
    m = re.search(r'^\tBoing = "(rbxassetid://\d+)",', _read(CONFIG), re.M)
    assert m and m.group(1) == ids["som_boing"]


# ---------------------------------------------------------------------------
# os arquivos de verdade (com ffmpeg)
# ---------------------------------------------------------------------------

@needs_ffmpeg
@pytest.mark.parametrize("name", sorted(make.SOUNDS))
def test_file_loudness_and_length(name):
    s = make.SOUNDS[name]
    x = make.decode(os.path.join(ART, name + ".ogg"))
    got = make.measure(x)
    assert abs(got["I"] - s["target"]) <= 1.0, (name, got)
    assert got["TP"] <= -1.0, (name, got)
    seconds = len(x) / make.RATE
    if s["kind"] == "loop":
        assert x.shape[1] == 2, name  # estéreo: o volume medido é o que se ouve nos dois lados
        assert abs(seconds - s["length"]) < 0.03, (name, seconds)
    else:
        assert 0.2 < seconds < 1.0, (name, seconds)


@needs_ffmpeg
@pytest.mark.parametrize("name", LOOPS)
def test_loop_seam_has_no_click(name):
    """Na volta do laço (última amostra -> primeira) o salto não é maior que os saltos normais do próprio som."""
    x = make.decode(os.path.join(ART, name + ".ogg"))
    steps = np.abs(np.diff(x, axis=0))
    seam = np.abs(x[0] - x[-1])
    assert np.all(seam <= np.percentile(steps, 99.9, axis=0) + 1e-4), (name, seam)


# ---------------------------------------------------------------------------
# os sons dos efeitos do roubo, do saque, do alarme e da esteira (parte D, Task 10): art/sons/fx
# ---------------------------------------------------------------------------

FX_ART = os.path.join(ART, "fx")
# arquivo -> chave do Config.Sounds
FX_KEYS = {
    "tchaching": "Tchaching", "gaveta": "Gaveta", "notas": "Notas", "sirene": "Siren", "assalto": "Heist",
    "pegar_comum": "Grab_Comum", "pegar_raro": "Grab_Raro", "pegar_epico": "Grab_Epico", "pegar_lendario": "Grab_Lendario",
    "lendario_apareceu": "Legendary", "esteira": "Treadmill", "nivel": "LevelUp", "fechada": "ShopClosed",
}
FX_LOOPS = ["esteira", "sirene"]


def _sounds_block():
    m = re.search(r"^Config\.Sounds = \{\n(.*?)^\}$", _read(CONFIG), re.M | re.S)
    assert m, "Config.Sounds fora do formato"
    return m.group(1)


def test_fx_table():
    assert sorted(make.FX) == sorted(FX_KEYS)
    for name, s in make.FX.items():
        # efeitos a -18 LUFS (o dono pediu sons que não sejam altos); só o tchaching (tinido curto, pico alto) pede 2 dB a mais no
        # alvo, porque o limitador o deixa 2 dB abaixo dele
        assert s["target"] == make.EFFECT + (2 if name == "tchaching" else 0), name
        assert s["kind"] == ("loop" if name in FX_LOOPS else "effect"), name
    for name in FX_LOOPS:  # os originais têm 6 s: o trecho mais a mistura cabem neles
        s = make.FX[name]
        assert s["start"] + s["length"] + s["fade"] <= 6.0, name


def test_fx_keys_have_ids_and_files():
    """Cada chave nova do Config.Sounds tem o rbxassetid:// do AssetIds (som_fx_<nome>), o .ogg em art/sons/fx e o original."""
    ids = dict(re.findall(r'^\t(som_fx_[a-z_]+) = "(rbxassetid://\d+)",$', _read(ASSET_IDS), re.M))
    assert sorted(ids) == sorted("som_fx_" + n for n in FX_KEYS)
    block = _sounds_block()
    for name, key in FX_KEYS.items():
        m = re.search(rf'\b{key} = "(rbxassetid://\d+)"', block)
        assert m, f"Config.Sounds.{key} sem ID"
        assert m.group(1) == ids["som_fx_" + name], key
        assert os.path.exists(os.path.join(FX_ART, name + ".ogg")), name
        assert os.path.exists(os.path.join(FX_ART, "originais", name + ".mp3")), name
    # só os .ogg feitos na pasta que sobe (os originais ficam na subpasta)
    assert sorted(f for f in os.listdir(FX_ART) if f.endswith((".mp3", ".ogg"))) == sorted(n + ".ogg" for n in FX_KEYS)


@needs_ffmpeg
@pytest.mark.parametrize("name", sorted(FX_KEYS))
def test_fx_file_loudness(name):
    """Cada efeito entre -20 e -16 LUFS e sem pico acima de -1 dBTP; os laços são estéreo e do tamanho do trecho."""
    x = make.decode(os.path.join(FX_ART, name + ".ogg"))
    got = make.measure(x)
    assert -20.0 <= got["I"] <= -16.0, (name, got)
    assert got["TP"] <= -1.0, (name, got)
    seconds = len(x) / make.RATE
    if name in FX_LOOPS:
        assert x.shape[1] == 2 and abs(seconds - make.FX[name]["length"]) < 0.03, (name, seconds)
    else:
        assert 0.3 < seconds < 4.0, (name, seconds)


@needs_ffmpeg
@pytest.mark.parametrize("name", FX_LOOPS)
def test_fx_loop_seam_has_no_click(name):
    x = make.decode(os.path.join(FX_ART, name + ".ogg"))
    steps = np.abs(np.diff(x, axis=0))
    seam = np.abs(x[0] - x[-1])
    assert np.all(seam <= np.percentile(steps, 99.9, axis=0) + 1e-4), (name, seam)


# ---------------------------------------------------------------------------
# cada som novo é tocado onde o efeito acontece (parte D, Task 10b)

CLIENT = os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts")


def _client_code():
    out = []
    for f in sorted(os.listdir(CLIENT)):
        if f.endswith(".luau"):
            out.append(_read(os.path.join(CLIENT, f)))
    return "\n".join(out)


@pytest.mark.parametrize("key", sorted(FX_KEYS.values()))
def test_fx_key_is_played_by_the_client(key):
    code = _client_code()
    if key.startswith("Grab_"):
        # o som do item vem da raridade: "Grab_" .. raridade (SoundRules.Grab)
        assert re.search(r'"Grab_"\s*\.\.', _read(os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "SoundRules.luau")))
        assert re.search(r"SoundRules\.Grab\(", code) and re.search(r"FX\.Sound\(\s*name,", code)
        return
    played = re.search(rf'FX\.(Sound|Play|Loop)\(\s*"{key}"', code) or re.search(rf"handlers\.{key}\b", code)
    assert played, f"nenhum código da tela toca {key}"
