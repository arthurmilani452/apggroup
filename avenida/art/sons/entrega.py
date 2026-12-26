#!/usr/bin/env python3
"""
Os sons da entrega do presente (StarterPlayerScripts/GiftScene, e o armário dos presentes), feitos por conta como os dos guardas (golpes.py: senos, batidas e
ruído filtrado; nenhum áudio de fora): art/sons/entrega/<nome>.ogg.

    python3 avenida/art/sons/entrega.py              # todos, com a duração e o volume medido
    python3 avenida/art/sons/entrega.py pombo        # só esse
    python3 avenida/art/sons/entrega.py --pasta <p>  # copia para a pasta <p> com os nomes de subir: entrega_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_entrega_<nome>
    python3 avenida/art/sons/entrega.py --ligar      # põe os IDs do AssetIds nas chaves vazias do Config.Sounds (KEYS)

Volume: -18 LUFS como os efeitos do roubo; a tampa, que é pancada, -22 (LOUD). Dois sons andam junto com a cena (Shared/GiftActs): as asas descem nas horas de
FLAPS, e o acorde do prêmio cai quando ele chega na mão (ARRIVES). Quem monta estes sons só mede; quem ouve e aprova é o dono.
"""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import golpes  # noqa: E402
import make  # noqa: E402
from golpes import body, breath, sweep, thump, voice  # noqa: E402
from ui import clock, mix, noise, pluck, soft  # noqa: E402

RATE = make.RATE
LOUD = {"asas": -18.0, "pombo": -18.0, "tampa": -22.0, "premio": -18.0}  # LUFS
CEILING = -3.0  # dBTP
STARTS = 0.04  # s: a hora da cena em que o som das asas começa
FLAPS = [0.12, 0.34, 0.57, 0.73, 0.83, 0.94, 1.14, 1.34]  # s da cena: a asa desce (três batidas com o peso, o susto, e mais duas)
ARRIVES = 1.1  # s: do prêmio saindo da caixa até a mão


def asas():
    # "fup... fup... fup-fup-fup": a asa gordinha empurra o ar com o pacote pesado embaixo; na subida só as penas chiam
    def flap(seed, strong):
        t = clock(0.17)
        push = noise(0.17, 150, 850, seed) * np.exp(-((t - 0.045) / 0.03) ** 2)
        feathers = noise(0.17, 1500, 5200, seed + 1) * np.exp(-((t - 0.055) / 0.034) ** 2)
        return soft(strong * (push + 0.32 * feathers) + 0.45 * strong * sweep(165, 74, 0.17, 22), 0.006, 0.04)

    layers = []
    for k, at in enumerate(FLAPS):
        heavy = 1.0 if k < 3 else 0.8
        layers.append((at - STARTS - 0.045, heavy, flap(200 + 2 * k, 1.0)))
        up = (FLAPS[k + 1] if k + 1 < len(FLAPS) else at + 0.2) - at
        if up > 0.15:  # a asa volta para cima
            layers.append((at - STARTS + 0.45 * up, 0.16, soft(noise(0.09, 1100, 4200, 230 + k) * np.sin(np.pi * clock(0.09) / 0.09), 0.01, 0.03)))
    return mix(1.5, *layers)


def pombo():
    # "pru... prrruuu": o "r" é o papo tremendo, o "u" é o bico fechado; a segunda sobe e desce, de quem fez uma boa entrega
    def coo(seconds, pitch, seed, rolled):
        t = clock(seconds)
        shut = [(400, 170, 1.0), (900, 260, 0.9), (1500, 420, 0.3)]
        tone = voice(seconds, pitch, [(0, [(330, 140, 1.0), (720, 240, 0.6), (1300, 400, 0.12)]), (seconds * 0.45, shut), (seconds, [(330, 130, 1.0), (680, 220, 0.4), (1300, 400, 0.05)])],
                     air=0.05, seed=seed, tilt=0.6)
        throat = 1 - np.interp(t, [0, 0.06, rolled, rolled + 0.08], [0.55, 0.85, 0.6, 0.1]) * (0.5 - 0.5 * np.cos(2 * np.pi * 27 * t))
        return soft(tone * throat * np.interp(t, [0, 0.03, seconds * 0.62, seconds], [0.2, 1.0, 0.85, 0]), 0.01, 0.06)

    first = coo(0.2, [(0, 300), (0.08, 395), (0.2, 340)], 240, 0.1)
    second = coo(0.52, [(0, 315), (0.17, 470), (0.33, 440), (0.52, 300)], 242, 0.24)
    return mix(0.82, (0, 0.75, first), (0.25, 1.0, second))


def tampa():
    # "PUM!": o grave da caixa, a rolha que solta ("poc") e o papelão que ainda treme. O jogo toca mais devagar quando o pacote bate no chão
    t = clock(0.34)
    flutter = noise(0.34, 800, 3200, 251) * np.abs(np.sin(2 * np.pi * 19 * t)) * np.exp(-6.5 * t)
    cork = soft(sweep(300, 860, 0.085, 13, 0.7), 0.002, 0.02)
    return mix(0.6, (0, 0.8, soft(sweep(178, 58, 0.3, 12), 0.002, 0.06)), (0, 0.45, body([(212, 1, 24), (398, 0.7, 30), (735, 0.4, 42)], 0.22)),
               (0, 1.0, cork), (0, 0.85, thump(0.13, 320, 2600, 250, 27)), (0.05, 0.42, soft(flutter, 0.012, 0.1)))


def premio():
    # a harpa corre para cima enquanto ele sobe rodando; em ARRIVES ele chega na mão: o acorde abre, e três estrelinhas
    run = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.66, 1318.51, 1567.98, 1760.0, 2093.0]
    layers = [(0.02 + 0.94 * (k / 10) ** 0.88, 0.34 + 0.026 * k, pluck(note, 0.55, 8.5, 0.16)) for k, note in enumerate(run)]
    layers.append((0, 0.13, breath(1.15, [(420, 1200), (900, 2600), (1900, 5200)], 260, 0.75)))
    chord = [(261.63, 0.45), (523.25, 0.6), (783.99, 0.6), (1046.5, 0.8), (1318.51, 0.7), (1567.98, 0.5)]
    layers += [(ARRIVES + 0.008 * k, gain, pluck(note, 1.1, 4.2, 0.14)) for k, (note, gain) in enumerate(chord)]
    layers += [(ARRIVES + 0.17 + 0.09 * k, 0.24 - 0.04 * k, pluck(note, 0.5, 9, 0.08)) for k, note in enumerate([2637.02, 3135.96, 4186.01])]
    return mix(2.15, *layers)


SOUNDS = {"asas": asas, "pombo": pombo, "tampa": tampa, "premio": premio}
KEYS = {"asas": "GiftAsas", "pombo": "GiftPru", "tampa": "GiftPum", "premio": "GiftPremio"}  # arquivo -> chave do Config.Sounds


def main(args):
    folder = os.path.join(HERE, "entrega")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"entrega_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    if args[:1] == ["--ligar"]:
        path = os.path.join(golpes.SHARED, "Config.luau")
        with open(path, encoding="utf-8") as f, open(os.path.join(golpes.SHARED, "AssetIds.luau"), encoding="utf-8") as g:
            text, done = golpes.link(f.read(), g.read(), KEYS, "som_entrega_")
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
