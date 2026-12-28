#!/usr/bin/env python3
"""
O alarme da casa que está sendo roubada (Config.HomeAlarm), feito por conta como os outros (senos, batidas e ruído filtrado; nenhum áudio de fora):
art/sons/alarme/<nome>.ogg.

    python3 avenida/art/sons/alarme.py               # os dois, com a duração e o volume medido
    python3 avenida/art/sons/alarme.py buzina        # só esse
    python3 avenida/art/sons/alarme.py --pasta <p>   # copia para a pasta <p> com os nomes de subir: alarme_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_alarme_<nome>
    python3 avenida/art/sons/alarme.py --ligar       # põe os IDs do AssetIds nas chaves vazias do Config.Sounds (KEYS)

buzina  as cornetas do telhado e o cachorro, um responde o outro: "FÓN-FÓN! au-au! FÓN-FÓN! au-au! FÓÓÓÓuuun... au!", com o sino tremendo por baixo. São duas
        notas (LOW e HIGH), cada uma um par de cornetas; na última o ar acaba e ela murcha. Dura o Horn do Config.HomeAlarm.
baixo   o toque de depois, em laço: as mesmas duas notas, abafadas e devagar, "fuón... fuón...". Começa e termina no silêncio: emenda sem estalo.
Volume: -18 LUFS os dois, como os efeitos (LOUD); quem deixa o segundo baixo é o jogo (Config.HomeAlarm.Low). Quem monta estes sons só mede; quem ouve e
aprova é o dono.
"""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import golpes  # noqa: E402
import make  # noqa: E402
from golpes import body, full, latido, voice  # noqa: E402
from ui import clock, mix, soft  # noqa: E402

RATE = make.RATE
LOUD = {"buzina": -18.0, "baixo": -18.0}  # LUFS
CEILING = -3.0  # dBTP
HORN = 3.5  # s: o Horn do Config.HomeAlarm
LOW, HIGH = (311.13, 392.0), (415.3, 523.25)  # Hz: as duas notas, cada uma com o par de cornetas dela
BLOWS = [(0.0, LOW), (0.36, HIGH), (1.16, LOW), (1.52, HIGH)]  # (s, nota) das curtas
LONG = 2.32  # s: a última, que murcha
BARKS = [0.74, 0.94, 1.9, 2.1, 3.18]  # s
MOUTH = [(640, 260, 1.0), (1380, 420, 0.8), (2750, 800, 0.38)]  # a boca da corneta: (Hz, largura, força)


def corneta(notes, seconds, seed, bend):
    """Um sopro: o par de cornetas com o tom em `bend` [(s, vezes a nota)]; pega de baixo, como quando o ar chega."""
    pair = sum(voice(seconds, [(s, note * k * (1 + 0.004 * i)) for s, k in bend], [(0, MOUTH), (seconds, MOUTH)], air=0.05, seed=seed + i, tilt=0.35) for i, note in enumerate(notes))
    return pair / np.max(np.abs(pair))


def curta(notes, seed):
    seconds = 0.33
    blow = corneta(notes, seconds, seed, [(0, 0.93), (0.035, 1.0), (0.29, 1.0), (seconds, 0.97)])
    return soft(blow * np.interp(clock(seconds), [0, 0.02, 0.08, 0.27, seconds], [0.2, 1.0, 0.86, 0.8, 0]), 0.004, 0.03)


def murcha():
    # a comprida: aguenta, começa a tremer e cai mais de meia oitava enquanto o ar acaba
    seconds = 1.0
    t = clock(seconds)
    bend = [(0, 0.93), (0.04, 1.0), (0.45, 1.0)] + [(0.45 + 0.055 * k, (1 - 0.043 * k) * (1.02 if k % 2 else 0.985)) for k in range(1, 10)] + [(seconds, 0.58)]
    return soft(corneta(HIGH, seconds, 540, bend) * np.interp(t, [0, 0.02, 0.1, 0.45, 0.8, seconds], [0.2, 1.0, 0.88, 0.85, 0.5, 0]), 0.004, 0.08)


def sino(seconds):
    """O sino de campainha: o martelinho bate 17 vezes por segundo."""
    ding = body([(1510, 1, 15), (2390, 0.7, 19), (3680, 0.4, 26), (5230, 0.18, 36)], 0.22)
    hits = int(seconds * 17)
    return mix(seconds + 0.25, *[(k / 17, 0.8 + 0.2 * (k % 2), ding) for k in range(hits)])


def buzina():
    bark = latido()
    layers = [(at, 1.0, curta(notes, 500 + 10 * k)) for k, (at, notes) in enumerate(BLOWS)]
    layers += [(LONG, 1.0, murcha())]
    layers += [(at, 1.05 if k % 2 else 0.9, bark) for k, at in enumerate(BARKS)]
    layers += [(0, 0.16, sino(3.1))]
    return soft(full(mix(HORN, *layers), 1.9), 0.001, 0.06)


def baixo():
    # as duas notas de longe: só o corpo delas (nada acima de 1,2 kHz), sopradas devagar
    def longe(notes):
        seconds = 0.62
        t = clock(seconds)
        tone = sum(np.sin(2 * np.pi * n * t) + 0.45 * np.sin(4 * np.pi * n * t + 0.6) + 0.12 * np.sin(6 * np.pi * n * t + 1.1) for n in notes)
        return tone * np.sin(np.pi * t / seconds) ** 1.6
    return mix(2.0, (0.1, 0.9, longe(LOW)), (1.1, 1.0, longe(HIGH)))


SOUNDS = {"buzina": buzina, "baixo": baixo}
# arquivo -> chave do Config.Sounds
KEYS = {"buzina": "HomeHorn", "baixo": "HomeLow"}


def main(args):
    folder = os.path.join(HERE, "alarme")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"alarme_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    if args[:1] == ["--ligar"]:
        path = os.path.join(golpes.SHARED, "Config.luau")
        with open(path, encoding="utf-8") as f, open(os.path.join(golpes.SHARED, "AssetIds.luau"), encoding="utf-8") as g:
            text, done = golpes.link(f.read(), g.read(), KEYS, "som_alarme_")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{len(done)} de {len(KEYS)} chaves com ID:", ", ".join(done))
        return
    os.makedirs(folder, exist_ok=True)
    for name in args or SOUNDS:
        x = SOUNDS[name]()[:, None].astype(np.float32)
        x = x * 10 ** (make.gain_for(make.measure(x), LOUD[name], CEILING) / 20)
        path = os.path.join(folder, name + ".ogg")
        make.encode(x, path)
        after = make.measure(make.decode(path))
        print(f"{name}.ogg: {len(x) / RATE:.2f} s, {after['I']:.1f} LUFS, pico {after['TP']:.1f} dBTP")


if __name__ == "__main__":
    main(sys.argv[1:])
