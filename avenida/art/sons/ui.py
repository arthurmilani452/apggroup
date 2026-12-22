#!/usr/bin/env python3
"""
Os sons curtos das telas, feitos por conta (senos, batidas e ruído filtrado; nenhum áudio de fora): art/sons/ui/<nome>.ogg.

    python3 avenida/art/sons/ui.py            # todos, com a duração e o volume medido
    python3 avenida/art/sons/ui.py press deny # só esses

Baixos de propósito (-24 LUFS, contra -18 dos efeitos do roubo): tocam o tempo todo. A nota sobe ao abrir e desce ao fechar; o "não"
é grave e abafado, sem buzina. Cada um vai numa chave do Config.Sounds: UiPress, UiOpen, UiClose, UiTab, UiEquip, UiDeny, ShutterUp.
Sobem ao Roblox copiados numa pasta temporária como ui_<nome>.ogg, para a chave do AssetIds ser som_ui_<nome> (como os efeitos).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make  # noqa: E402

RATE = make.RATE
TARGET = -24.0  # LUFS


def clock(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def soft(x, attack=0.003, release=0.02):
    """Começo e fim sem estalo."""
    a, r = int(attack * RATE), int(release * RATE)
    x = x.copy()
    x[:a] *= np.linspace(0, 1, a)
    x[-r:] *= np.linspace(1, 0, r)
    return x


def pluck(note, seconds, decay=16.0, bright=0.25):
    """Tecla de madeira: a nota e um pouco da quarta parcial, que some mais depressa."""
    t = clock(seconds)
    return soft(np.sin(2 * np.pi * note * t) * np.exp(-decay * t)
                + bright * np.sin(2 * np.pi * note * 3.93 * t) * np.exp(-3.5 * decay * t))


def noise(seconds, low, high, seed):
    """Ruído só entre duas frequências (Hz)."""
    n = int(seconds * RATE)
    spectrum = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / RATE)
    spectrum *= np.exp(-(np.log2(np.maximum(f, 1) / np.sqrt(low * high)) / (np.log2(high / low) / 2)) ** 4)
    x = np.fft.irfft(spectrum, n)
    return x / np.max(np.abs(x))


def mix(seconds, *layers):
    out = np.zeros(int(seconds * RATE))
    for at, gain, x in layers:
        i = int(at * RATE)
        x = x[: len(out) - i]
        out[i: i + len(x)] += gain * x
    return out


def press():
    t = clock(0.07)
    drop = np.sin(2 * np.pi * np.cumsum(330 + 260 * np.exp(-60 * t)) / RATE) * np.exp(-55 * t)
    return mix(0.09, (0, 1.0, soft(drop, 0.001)), (0, 0.25, soft(noise(0.02, 1500, 5000, 1), 0.001, 0.015)))


def air(seconds, seed, up):
    t = clock(seconds) / seconds
    shape = np.sin(np.pi * (t ** (0.7 if up else 1.4)))
    return soft(noise(seconds, 500, 2600, seed) * shape)


def opened():
    return mix(0.34, (0, 0.22, air(0.22, 2, True)), (0.02, 0.8, pluck(392.0, 0.25)), (0.09, 1.0, pluck(523.25, 0.25, 14)))


def closed():
    return mix(0.28, (0, 0.2, air(0.18, 3, False)), (0, 0.9, pluck(523.25, 0.2, 20)), (0.07, 0.8, pluck(392.0, 0.2, 20)))


def tab():
    return mix(0.16, (0, 1.0, pluck(659.25, 0.15, 30, 0.35)))


def equip():
    clack = soft(noise(0.035, 1800, 6500, 4) * np.exp(-90 * clock(0.035)), 0.001, 0.01)
    return mix(0.32, (0, 0.5, clack), (0.05, 0.4, clack), (0.05, 0.9, pluck(587.33, 0.24, 18)), (0.11, 0.9, pluck(880.0, 0.2, 18)))


def deny():
    def bump(note):
        t = clock(0.13)
        return soft((np.sin(2 * np.pi * note * t) + 0.3 * np.sin(4 * np.pi * note * t)) * np.exp(-22 * t), 0.004, 0.03)
    return mix(0.3, (0, 1.0, bump(207.65)), (0.11, 1.0, bump(164.81)))


def shutter():
    """A porta de aço: as ripas passam cada vez mais depressa e ela bate em cima, em 0,9 s (Config.UI.Panel.Shop.DoorFirst)."""
    layers, at, k = [(0, 0.12, soft(noise(0.86, 300, 1500, 5), 0.05, 0.1))], 0.0, 0
    while at < 0.78:
        t = clock(0.05)
        rattle = noise(0.05, 700, 3200, 20 + k) * np.exp(-70 * t) + 0.5 * np.sin(2 * np.pi * 410 * t) * np.exp(-60 * t)
        layers.append((at, 0.42 + 0.2 * at, soft(rattle, 0.001, 0.01)))
        at, k = at + 0.075 - 0.045 * at, k + 1
    t = clock(0.2)
    slam = np.sin(2 * np.pi * 118 * t) * np.exp(-20 * t) + 0.45 * noise(0.2, 500, 2500, 90) * np.exp(-35 * t)
    layers.append((0.82, 1.0, soft(slam, 0.002, 0.04)))
    return mix(1.02, *layers)


SOUNDS = {"press": press, "open": opened, "close": closed, "tab": tab, "equip": equip, "deny": deny, "shutter": shutter}


def main(names):
    os.makedirs(os.path.join(HERE, "ui"), exist_ok=True)
    for name in names or SOUNDS:
        x = SOUNDS[name]()[:, None].astype(np.float32)
        x = make.pad_to(x, make.MIN_EFFECT)  # o volume só se mede a partir de 0,4 s: silêncio no fim
        got = make.measure(x)
        x = x * 10 ** (make.gain_for(got, TARGET) / 20)
        make.encode(x, os.path.join(HERE, "ui", name + ".ogg"))
        after = make.measure(make.decode(os.path.join(HERE, "ui", name + ".ogg")))
        print(f"{name}.ogg: {len(x) / RATE:.2f} s, {after['I']:.1f} LUFS, pico {after['TP']:.1f} dBTP")


if __name__ == "__main__":
    main(sys.argv[1:])
