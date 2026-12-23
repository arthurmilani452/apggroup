#!/usr/bin/env python3
"""
Os sons do Natal, feitos por conta como os das telas (ui.py) e os das pancadas (golpes.py): só contas do numpy, nenhum áudio de fora.
Saída: art/sons/natal/<nome>.ogg.

    python3 avenida/art/sons/natal.py              # os dois, com a duração, o volume e a emenda medidos
    python3 avenida/art/sons/natal.py caixinha     # só esse
    python3 avenida/art/sons/natal.py --pasta <p>  # copia para a pasta <p> com os nomes de subir: natal_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_natal_<nome>

  - presente: os guizos do trenó e um acorde alegre subindo, de uma vez só, em até 1,6 s (-24 LUFS, como as pancadas);
  - caixinha: o refrão de Jingle Bells (James Pierpont, 1857: domínio público), na forma que se canta hoje, numa caixinha de música, bem baixo (-30 LUFS). É um
    laço de 16 compassos exatos: tudo é somado numa roda (o fim de uma nota que passa da volta cai no começo, e o eco também), então a
    última amostra emenda na primeira como duas vizinhas quaisquer. O arranjo é nosso.
Quem monta estes sons só mede; quem ouve e aprova é o dono.
"""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make  # noqa: E402
from ui import clock, mix, pluck, soft  # noqa: E402

RATE = make.RATE
CEILING = -6.0  # dBTP, o mesmo teto das pancadas
SEMITONE = 2 ** (1 / 12)

# a caixinha ---------------------------------------------------------------------------------------------------
BEAT = 15750  # amostras: 168 batidas por minuto, e o laço tem um número inteiro de amostras
BARS = 16
LEAD = 0.03  # s: o laço começa um pouco antes da primeira nota, para o ataque dela não ficar na emenda
ROOT = 783.99  # Hz: o dó da partitura abaixo soa como sol5, no meio de uma caixinha de verdade
STEPS = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}
# o refrão, um compasso por grupo: nota e quantas batidas ela dura
TUNE = """e1 e1 e2 | e1 e1 e2 | e1 g1 c1.5 d.5 | e4 | f1 f1 f1.5 f.5 | f1 e1 e1 e.5 e.5 | e1 d1 d1 e1 | d2 g2 |
          e1 e1 e2 | e1 e1 e2 | e1 g1 c1.5 d.5 | e4 | f1 f1 f1.5 f.5 | f1 e1 e1 e.5 e.5 | g1 g1 f1 d1 | c4"""
# a harmonia: quatro notas por compasso, uma por batida, uma oitava (,) ou duas (,,) abaixo
CHORDS = {"C": "c,, g,, e, g,,", "F": "f,, c, a, c,", "G": "g,, d, b, d,", "D": "d,, a,, f+, a,,"}
HARMONY = "C C C C F C D G C C C C F C G C"


def frequency(name):
    step = STEPS[name[0]] + name.count("+") - 12 * name.count(",") + 12 * name.count("'")
    return ROOT * SEMITONE ** step


def tune():
    """A melodia: [(batida, nota), ...] em 16 compassos de quatro batidas."""
    notes, at = [], 0.0
    for bar in TUNE.split("|"):
        start = at
        for word in bar.split():
            notes.append((at, word[0]))
            at += float(word[1:])
        assert at - start == 4, bar
    assert at == 4 * BARS
    return notes


def harmony():
    return [(4 * i + j, name) for i, chord in enumerate(HARMONY.split()) for j, name in enumerate(CHORDS[chord].split())]


def tine(note, seconds):
    """A lâmina do pente: a nota, um fio da oitava e o tinido alto do metal, que some logo; as agudas somem antes das graves."""
    t = clock(seconds)
    decay = 2.1 * (note / ROOT) ** 0.6
    out = np.sin(2 * np.pi * note * t) * np.exp(-decay * t)
    out += 0.16 * np.sin(2 * np.pi * 2.003 * note * t) * np.exp(-2.2 * decay * t)
    if note * 6.27 < 11000:
        out += 0.10 * np.sin(2 * np.pi * 6.27 * note * t) * np.exp(-9 * decay * t)
    return soft(out, 0.0025, 0.25)


def around(out, at, x, left, right):
    """Soma x na roda a partir da amostra `at`: o que passa do fim continua no começo."""
    where = (at + np.arange(len(x))) % len(out)
    np.add.at(out, where, x[:, None] * np.array([left, right]))


def caixinha():
    size = 4 * BARS * BEAT
    out, rng = np.zeros((size, 2)), np.random.default_rng(1857)

    def play(beat, name, gain, seconds):
        # as notas de caixinha nunca caem todas certinhas: até 5 ms para lá ou para cá, e a força muda um pouco
        at = int(round(LEAD * RATE + beat * BEAT + rng.uniform(-0.005, 0.005) * RATE))
        note = frequency(name)
        side = 0.5 + 0.22 * np.log2(note / ROOT)  # as graves um pouco à esquerda e as agudas à direita, como no pente
        around(out, at, gain * rng.uniform(0.9, 1.0) * tine(note, seconds), np.cos(side * np.pi / 2), np.sin(side * np.pi / 2))
    for beat, name in tune():
        play(beat, name, 1.0, 2.6)
        if beat % 16 == 0:  # um brilho de oitava no começo de cada frase
            play(beat, name + "'", 0.22, 1.6)
    for beat, name in harmony():
        play(beat, name, 0.42 if beat % 4 == 0 else 0.26, 3.0)
    # a madeira da caixa: um eco curto, também na roda (a conta com a FFT já é circular)
    n = int(0.7 * RATE)
    t = np.arange(n) / RATE
    for side in range(2):
        tail = np.zeros(size)
        tail[:n] = rng.standard_normal(n) * np.exp(-9 * t) * np.minimum(1, t / 0.008)
        spectrum = np.fft.rfft(tail) / np.sqrt(np.sum(tail ** 2))
        spectrum *= 1 / (1 + (np.fft.rfftfreq(size, 1 / RATE) / 3500) ** 2)
        out[:, side] += 0.22 * np.fft.irfft(np.fft.rfft(out[:, side]) * spectrum, size)
    return out


# o presente -----------------------------------------------------------------------------------------------------

def bells(seed, seconds=0.5):
    """Uma sacudida dos guizos: muitas bolinhas de metal batendo quase juntas, cada uma com o seu agudo torto."""
    rng = np.random.default_rng(seed)
    layers = []
    for _ in range(26):
        t = clock(0.3)
        note, decay = rng.uniform(2600, 7600), rng.uniform(14, 34)
        ping = np.sin(2 * np.pi * note * t + rng.uniform(0, 6)) + 0.5 * np.sin(2 * np.pi * note * 1.47 * t)
        layers.append((abs(rng.normal(0, 0.022)), rng.uniform(0.35, 1.0) * (4200 / note) ** 0.5, soft(ping * np.exp(-decay * t), 0.001, 0.04)))
    x = mix(seconds, *layers)
    return x / np.max(np.abs(x))


def presente():
    # três sacudidas do trenó, o acorde de sol subindo e uma faísca no alto
    shake = [(0.0, 0.5, bells(1)), (0.17, 0.36, bells(2)), (0.34, 0.55, bells(3)), (0.68, 0.22, bells(4)), (0.85, 0.16, bells(5))]
    chord = [(0.06 + 0.07 * i, 0.62, pluck(note, 1.1, 4.5, 0.12)) for i, note in enumerate([392.0, 493.88, 587.33, 783.99])]
    spark = [(0.36, 0.5, tine(1567.98, 1.1)), (0.45, 0.34, tine(1975.53, 1.0)), (0.54, 0.3, tine(2349.32, 0.95))]
    x = mix(1.55, *shake, *chord, *spark)
    return soft(x, 0.001, 0.25)[:, None]


# nome: (como se faz, volume em LUFS, é laço)
SOUNDS = {"presente": (presente, -24.0, False), "caixinha": (caixinha, -30.0, True)}


def seam(x):
    """A emenda do laço: o salto da última amostra para a primeira, o maior salto comum do próprio som (99,9% ficam abaixo dele) e a
    diferença de volume (dB) entre os 20 ms antes e os 20 ms depois da volta (a primeira nota só bate 30 ms depois do começo)."""
    steps = np.abs(np.diff(x, axis=0))
    n = int(0.02 * RATE)
    before, after = (np.sqrt(np.mean(part ** 2)) for part in (x[-n:], x[:n]))
    return float(np.max(np.abs(x[0] - x[-1]))), float(np.min(np.percentile(steps, 99.9, axis=0))), float(20 * np.log10(after / before))


def main(args):
    folder = os.path.join(HERE, "natal")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"natal_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    os.makedirs(folder, exist_ok=True)
    for name in args or SOUNDS:
        build, target, is_loop = SOUNDS[name]
        x = build()
        x = x * 10 ** (make.gain_for(make.measure(x), target, CEILING) / 20)
        path = os.path.join(folder, name + ".ogg")
        make.encode(x, path)
        done = make.decode(path)
        got = make.measure(done)
        line = f"{name}.ogg: {len(done) / RATE:.3f} s, {done.shape[1]} canal(is), {got['I']:.1f} LUFS, pico {got['TP']:.1f} dBTP"
        if is_loop:
            line += ", emenda: salto {:.5f} (o som salta até {:.5f}), volume {:+.1f} dB na volta".format(*seam(done))
        print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
