#!/usr/bin/env python3
"""
O som da Festa na Avenida (a loja de Robux), feito por conta como os outros (ui.py, golpes.py, natal.py): só contas do numpy, nenhum
áudio de fora. Saída: art/sons/festa/<nome>.ogg.

    python3 avenida/art/sons/festa.py              # com a duração e o volume medidos
    python3 avenida/art/sons/festa.py --pasta <p>  # copia para a pasta <p> com o nome de subir: festa_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_festa_<nome>

  - fogos: o foguete estourando no alto, longe e macio: o baque grave, o sopro e os estalinhos caindo. Baixo (-30 LUFS), porque toca
    muitas vezes seguidas durante a festa.
Quem monta estes sons só mede; quem ouve e aprova é o dono.
"""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make  # noqa: E402
from ui import clock, mix, noise, soft  # noqa: E402

RATE = make.RATE
CEILING = -8.0  # dBTP


def fogos():
    t = clock(0.5)
    thump = np.sin(2 * np.pi * np.cumsum(52 + 90 * np.exp(-26 * t)) / RATE) * np.exp(-9 * t)
    puff = noise(0.6, 180, 1300, 7) * np.exp(-10 * clock(0.6))
    layers = [(0.0, 1.0, soft(thump, 0.004, 0.1)), (0.0, 0.55, soft(puff, 0.006, 0.1))]
    rng = np.random.default_rng(11)
    for _ in range(46):  # os estalinhos: cada vez mais raros e mais fracos
        at = 0.16 + 1.15 * rng.random() ** 1.5
        tick = noise(0.03, 1800, 6500, int(rng.integers(1 << 30))) * np.exp(-160 * clock(0.03))
        layers.append((at, 0.2 * (0.5 + 0.5 * rng.random()) * np.exp(-1.5 * at), soft(tick, 0.0008, 0.008)))
    out = mix(1.6, *layers)
    # o eco da rua: duas voltas atrasadas e surdas
    for delay, gain in ((0.13, 0.22), (0.29, 0.12)):
        i = int(delay * RATE)
        out[i:] += gain * out[:-i]
    return soft(out, 0.002, 0.25)[:, None]


SOUNDS = {"fogos": (fogos, -30.0)}


def main(args):
    folder = os.path.join(HERE, "festa")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"festa_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    os.makedirs(folder, exist_ok=True)
    for name in args or SOUNDS:
        build, target = SOUNDS[name]
        x = build()
        x = x * 10 ** (make.gain_for(make.measure(x), target, CEILING) / 20)
        path = os.path.join(folder, name + ".ogg")
        make.encode(x, path)
        done = make.decode(path)
        got = make.measure(done)
        print(f"{name}.ogg: {len(done) / RATE:.3f} s, {done.shape[1]} canal(is), {got['I']:.1f} LUFS, pico {got['TP']:.1f} dBTP")


if __name__ == "__main__":
    main(sys.argv[1:])
