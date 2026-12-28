#!/usr/bin/env python3
"""
Os sons de cada lugar (Task 23): transforma os áudios gerados (art/sons/originais/<nome>.mp3, guardados como vieram) nos arquivos
que sobem ao Roblox, art/sons/<nome>.ogg: laços que voltam ao começo sem emenda e com o volume certo, e o boing do trampolim.

    python3 avenida/art/sons/make.py              # refaz todos e mostra a duração e o volume medido de cada um
    python3 avenida/art/sons/make.py praia neon   # só esses
    python3 avenida/art/sons/make.py tchaching    # os efeitos do roubo (art/sons/fx), pelo nome
    python3 tools/roblox_assets.py upload avenida/art/sons --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
    # os efeitos sobem de uma pasta temporária com os arquivos copiados como fx_<nome>.ogg, para a chave ser som_fx_<nome>
    # (o som_<nome> do ambiente não se mistura com os efeitos)

Como:
  - laço: o trecho [start, start + length) do original; os primeiros `fade` s dele são misturados (potência constante: seno e
    cosseno) com os `fade` s que vêm DEPOIS do fim do trecho, então a última amostra do laço emenda na primeira como duas vizinhas do
    original (sem estalo, sem buraco, sem o volume cair no meio da mistura). Ambiente: mistura de 2 s, trecho de 28 s;
  - neon (música, 100 BPM): o trecho tem 16 compassos exatos (38,4 s) e começa 10 ms antes do primeiro bumbo (o primeiro tempo cai
    em 25 ms no MP3 decodificado: é o atraso do codificador), com mistura de 10 ms nesse silêncio: o ritmo não tropeça na volta e o
    fim (a música para em 38,4 s e some) fica de fora;
  - os laços saem em estéreo (o ambiente mono vai igual nos dois lados): o volume medido é o que se ouve, e o do neon (estéreo)
    compara com o dos outros;
  - volume (EBU R128, ganho linear, sem compressão): ambiente a -26 LUFS, a música do neon a -28 LUFS (o dono achou os originais
    altos: o fundo fica bem abaixo dos efeitos do jogo) e nenhum pico acima de -1,5 dBTP;
  - boing: corta o silêncio do começo e do fim (abaixo de -50 dB; o fim some em 20 ms) e leva a -18 LUFS (efeito curto, mais alto);
    o pico do "b" passaria do teto, então um limitador (alimiter) o segura em -3 dB no ganho do alvo, e o ganho final sobe até o teto;
  - efeitos do roubo, do saque, do alarme e da esteira (parte D, Task 10; originais em art/sons/fx/originais, saída em
    art/sons/fx/<nome>.ogg): os de um tiro só (tchaching, gaveta, notas, assalto, pegar_*, lendario_apareceu, nivel, fechada) levam
    o mesmo tratamento do boing, a -18 LUFS; sirene e esteira têm 6 s e viram laços sem emenda (mistura de 0,5 s, trecho de 5 s,
    que com a mistura cabe nos 6 s);
  - saída em Ogg Vorbis (qualidade 4, 44,1 kHz): o Vorbis não tem o atraso de codificador do MP3, então o laço volta sem buraco;
    com bitexact, rodar de novo dá o mesmo arquivo.
Precisa do ffmpeg (com libvorbis) e do numpy.
"""
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FX_DIR = os.path.join(HERE, "fx")
RATE = 44100

AMBIENT = -26  # LUFS: o som de fundo de cada lugar
MUSIC = -28  # LUFS: a música da Cidade Neon (um pouco abaixo do ambiente)
EFFECT = -18  # LUFS: o boing do trampolim
CEILING = -1.5  # dBTP: o pico mais alto antes de codificar (o Vorbis pode subir um pouco; o teste aceita até -1)
MIN_EFFECT = 0.5  # s: o EBU R128 só mede a partir de 0,4 s; um efeito mais curto (o tchaching) ganha silêncio no fim até aqui
LIMIT = -3.0  # dBFS: onde o limitador segura o pico do boing (no ganho do alvo), para o ganho final caber embaixo do CEILING
BAR = 4 * 60 / 100  # um compasso do neon (100 BPM, 4 tempos) = 2,4 s


def _ambient(start=0.0, length=28.0, fade=2.0):
    return {"kind": "loop", "start": start, "length": length, "fade": fade, "target": AMBIENT}


# os tempos em segundos (start, length e fade dos laços)
SOUNDS = {
    "praca": _ambient(),  # chafariz (zona 0)
    "bairro": _ambient(),  # rua tranquila, buzina de longe
    "praia": _ambient(),  # mar e gaivotas
    "deserto": _ambient(),  # vento
    "nobre": _ambient(),  # passarinhos
    "neon": {"kind": "loop", "start": 0.015, "length": 16 * BAR, "fade": 0.01, "target": MUSIC},
    "boing": {"kind": "effect", "target": EFFECT},
}


# os efeitos de art/sons/fx (Task 10): um tiro só a -18 LUFS, e a sirene e a esteira em laço (originais de 6 s)
FX = {
    **{n: {"kind": "effect", "target": EFFECT} for n in [
        "gaveta", "notas", "assalto", "pegar_comum", "pegar_raro", "pegar_epico", "pegar_lendario",
        "lendario_apareceu", "nivel", "fechada",
    ]},
    # o tchaching é um tinido de 0,38 s com pico alto: o limitador o segura e o volume medido cai uns 2 dB abaixo do alvo, então o
    # alvo sobe para o arquivo pronto ficar perto dos -18 LUFS dos outros
    "tchaching": {"kind": "effect", "target": EFFECT + 2},
    "sirene": {"kind": "loop", "start": 0.0, "length": 5.0, "fade": 0.5, "target": EFFECT},
    # a esteira tem picos altos para o volume: o limitador os segura, como nos efeitos
    # o motor da furadeira do Banco (CofraoWorld): na esteira ele não toca mais (pedido do dono, 27/12)
    "esteira": {"kind": "loop", "start": 0.0, "length": 5.0, "fade": 0.5, "target": EFFECT, "limit": True},
}


def folder_of(name):
    """A pasta do som: art/sons/fx para os efeitos, art/sons para os outros."""
    return FX_DIR if name in FX else HERE


def spec_of(name):
    return FX[name] if name in FX else SOUNDS[name]


# ---------------------------------------------------------------------------
# as contas (sem ffmpeg)
# ---------------------------------------------------------------------------

def crossfade_weights(n):
    """(entra, sai): n pesos de potência constante (seno e cosseno); entra vai de 0 a quase 1, sai de 1 a quase 0."""
    t = np.arange(n) / n
    return np.sin(t * np.pi / 2), np.cos(t * np.pi / 2)


def loop(x, start, length, fade):
    """O laço de `length` amostras a partir de `start` (x: amostras x canais): as primeiras `fade` misturam o começo do trecho
    (entrando) com as `fade` amostras depois do fim dele (saindo)."""
    end = start + length
    if start < 0 or fade < 1 or fade > length or end + fade > len(x):
        raise ValueError(f"trecho fora do original: start={start} length={length} fade={fade} de {len(x)} amostras")
    out = np.array(x[start:end], dtype=np.float64)
    w_in, w_out = crossfade_weights(fade)
    out[:fade] = x[start:start + fade] * w_in[:, None] + x[end:end + fade] * w_out[:, None]
    return out


def trim_silence(x, threshold_db=-50.0, lead=0.002, tail=0.02):
    """Corta o silêncio (abaixo de threshold_db) do começo e do fim; deixa `lead` s antes do som e some em `tail` s no fim."""
    loud = np.nonzero(np.max(np.abs(x), axis=1) > 10 ** (threshold_db / 20))[0]
    if len(loud) == 0:
        raise ValueError("só silêncio")
    first = max(0, loud[0] - int(lead * RATE))
    n_tail = int(tail * RATE)
    stop = min(len(x), loud[-1] + 1 + n_tail)
    out = np.array(x[first:stop], dtype=np.float64)
    n = min(n_tail, len(out))
    out[len(out) - n:] *= np.linspace(1.0, 0.0, n)[:, None]
    return out


def pad_to(x, seconds):
    """O mesmo som com silêncio no fim até durar `seconds` (se já dura mais, volta como está)."""
    extra = seconds_to_samples(seconds) - len(x)
    return np.concatenate([x, np.zeros((extra, x.shape[1]))]) if extra > 0 else x


def gain_for(measured, target, ceiling=CEILING):
    """O ganho (dB) que leva o volume medido ao alvo sem passar o pico do teto."""
    return min(target - measured["I"], ceiling - measured["TP"])


def seconds_to_samples(seconds):
    return int(round(seconds * RATE))


# ---------------------------------------------------------------------------
# ffmpeg
# ---------------------------------------------------------------------------

def _ffmpeg(args, data=None):
    run = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", *args], input=data, capture_output=True, check=False)
    if run.returncode != 0:
        raise RuntimeError("ffmpeg falhou: " + run.stderr.decode("utf-8", "replace")[-800:])
    return run.stdout, run.stderr.decode("utf-8", "replace")


def _raw_in(x):
    """Os argumentos de entrada e os bytes de um array (amostras x canais) para o ffmpeg ler do stdin."""
    data = np.ascontiguousarray(x, dtype="<f4").tobytes()
    return ["-f", "f32le", "-ar", str(RATE), "-ac", str(x.shape[1]), "-i", "pipe:0"], data


def channels_of(path):
    run = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    )
    return int(run.stdout.strip())


def decode(path, channels=None):
    """O arquivo como array (amostras x canais), float, em RATE Hz; channels=None mantém os canais do arquivo."""
    channels = channels or channels_of(path)
    out, _ = _ffmpeg(["-v", "error", "-i", path, "-ac", str(channels), "-ar", str(RATE), "-f", "f32le", "pipe:1"])
    return np.frombuffer(out, dtype="<f4").reshape(-1, channels).astype(np.float64)


def _number(pattern, text):
    m = re.findall(pattern, text)
    if not m:
        raise RuntimeError(f"ebur128 sem {pattern!r}")
    value = m[-1]
    return float("-inf") if value == "-inf" else float(value)


def measure(x):
    """O volume EBU R128 do array: {"I": LUFS integrado, "LRA": LU, "TP": pico verdadeiro em dBTP}."""
    args, data = _raw_in(x)
    _, log = _ffmpeg(["-v", "info", *args, "-af", "ebur128=peak=true", "-f", "null", "-"], data)
    summary = log[log.rfind("Summary:"):]
    return {
        "I": _number(r"I:\s+(-?[\d.]+|-inf) LUFS", summary),
        "LRA": _number(r"LRA:\s+(-?[\d.]+) LU\b", summary),
        "TP": _number(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary),
    }


def limit(x, ceiling_db):
    """Segura os picos em ceiling_db (amostra) com o alimiter do ffmpeg (sem nivelar; o atraso é compensado)."""
    args, data = _raw_in(x)
    lim = 10 ** (ceiling_db / 20)
    out, _ = _ffmpeg(["-v", "error", *args, "-af", f"alimiter=limit={lim:.4f}:attack=1:release=60:level=false:latency=true",
                      "-f", "f32le", "pipe:1"], data)
    return np.frombuffer(out, dtype="<f4").reshape(-1, x.shape[1]).astype(np.float64)


def encode(x, path):
    """Ogg Vorbis, qualidade 4, sem metadados que mudam a cada vez (bitexact)."""
    args, data = _raw_in(x)
    _ffmpeg(["-v", "error", *args, "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
             "-c:a", "libvorbis", "-q:a", "4", path], data)


# ---------------------------------------------------------------------------
# cada som
# ---------------------------------------------------------------------------

def render(name):
    """O som pronto (array), ainda sem o ganho final, e o alvo."""
    s = spec_of(name)
    src = os.path.join(folder_of(name), "originais", name + ".mp3")
    if s["kind"] == "loop":
        x = decode(src, channels=2)
        x = loop(x, seconds_to_samples(s["start"]), seconds_to_samples(s["length"]), seconds_to_samples(s["fade"]))
        if not s.get("limit"):
            return x
    else:
        x = pad_to(trim_silence(decode(src, channels=1)), MIN_EFFECT)
    measured = measure(x)
    if s["target"] - measured["I"] > CEILING - measured["TP"]:
        # o pico não deixaria chegar ao alvo: o limitador segura o pico já no ganho do alvo, e o ganho final volta ao alvo
        g = 10 ** ((s["target"] - measured["I"]) / 20)
        x = limit(x * g, LIMIT) / g
    return x


def make(name):
    """Faz art/sons/<name>.ogg e devolve o volume medido no arquivo pronto (e a duração e os canais)."""
    s = spec_of(name)
    x = render(name)
    x = x * 10 ** (gain_for(measure(x), s["target"]) / 20)
    path = os.path.join(folder_of(name), name + ".ogg")
    encode(x, path)
    final = decode(path)
    got = measure(final)
    got.update(seconds=len(final) / RATE, channels=final.shape[1])
    return got


def main(argv=None):
    names = (argv if argv is not None else sys.argv[1:]) or list(SOUNDS) + list(FX)
    for name in names:
        if name not in SOUNDS and name not in FX:
            print(f"som desconhecido: {name} (os sons: {', '.join([*SOUNDS, *FX])})", file=sys.stderr)
            return 1
    for name in names:
        got = make(name)
        print(f"{name}.ogg: {got['seconds']:.3f} s, {got['channels']} canal(is), {got['I']:.1f} LUFS "
              f"(alvo {spec_of(name)['target']}), pico {got['TP']:.1f} dBTP, LRA {got['LRA']:.1f} LU")
    return 0


if __name__ == "__main__":
    sys.exit(main())
