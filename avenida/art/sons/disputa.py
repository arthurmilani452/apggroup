#!/usr/bin/env python3
"""
Os sons da DISPUTA (a coroa da avenida, o gato da máquina de dinheiro e o tênis de ouro), feitos por conta como os outros (senos, batidas e ruído filtrado;
nenhum áudio de fora): art/sons/disputa/<nome>.ogg.

    python3 avenida/art/sons/disputa.py               # todos, com a duração e o volume medido
    python3 avenida/art/sons/disputa.py coroa_voa     # só esse
    python3 avenida/art/sons/disputa.py --pasta <p>   # copia para a pasta <p> com os nomes de subir: disputa_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_disputa_<nome>
    python3 avenida/art/sons/disputa.py --ligar       # põe os IDs do AssetIds nas chaves vazias do Config.Sounds (KEYS)

Volume: -18 LUFS como os outros efeitos (LOUD). O voo anda junto com a coroa (Config.CrownLook: ela se agacha por CROUCH segundos e pousa em LANDS). Quem monta
estes sons só mede; quem ouve e aprova é o dono.
"""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import golpes  # noqa: E402
import make  # noqa: E402
from golpes import body, breath, sweep, thump  # noqa: E402
from ui import clock, mix, soft  # noqa: E402

RATE = make.RATE
LOUD = {"coroa_voa": -18.0, "coroa_pousa": -18.0}  # LUFS
CEILING = -3.0  # dBTP
CROUCH, LANDS = 0.24, 2.58  # s do voo da coroa: pula do telhado, e encosta no outro (Config.Crown.Fly menos o Settle)


def sino(nota, segundos, some=5.0, brilho=0.35):
    """Um sininho de vidro: a nota, a quinta de cima bem de leve e as duas parciais tortas do metal, que somem antes."""
    t = clock(segundos)
    x = np.sin(2 * np.pi * nota * t) * np.exp(-some * t)
    x += brilho * np.sin(2 * np.pi * nota * 2.76 * t + 0.7) * np.exp(-2.2 * some * t)
    x += 0.4 * brilho * np.sin(2 * np.pi * nota * 5.4 * t + 1.9) * np.exp(-4 * some * t)
    return soft(x, 0.002, 0.03)


PENTA = [1046.5, 1174.7, 1318.5, 1568.0, 1760.0, 2093.0, 2349.3, 2637.0, 3136.0, 3520.0]  # dó, ré, mi, sol, lá, em duas oitavas: qualquer ordem soa bem


def coroa_voa():
    # "mmp... vuuuu-tlim-tlim-tlim": agacha, pula com o vento, os sininhos sobem até o alto do arco e descem mais devagar até o telhado
    voo = LANDS - CROUCH
    camadas = [
        (0, 0.42, soft(sweep(300, 170, CROUCH, 3), 0.01, 0.05)),
        (CROUCH - 0.02, 0.5, soft(sweep(190, 620, 0.32, 7), 0.004, 0.08)),
        (CROUCH, 0.55, soft(breath(voo * 0.55, [(500, 1300), (900, 2400), (1300, 3400)], 41), 0.03, 0.3)),
        (CROUCH + voo * 0.42, 0.42, soft(breath(voo * 0.58, [(1200, 3000), (800, 2000), (420, 1100)], 42), 0.25, 0.18)),
    ]
    sobe = [CROUCH + 0.05 + 0.115 * k for k in range(9)]
    desce = [sobe[-1] + 0.17 + 0.15 * k for k in range(7)]
    camadas += [(at, 0.3 + 0.02 * k, sino(PENTA[k], 0.5, 7)) for k, at in enumerate(sobe)]
    camadas += [(at, 0.34 - 0.02 * k, sino(PENTA[8 - k], 0.5, 7)) for k, at in enumerate(desce)]
    return mix(LANDS + 0.12, *camadas)


def coroa_pousa():
    # "pof-plimmm!": o peso fofo no telhado, o acorde de dó aberto em cima e dois tilintares de quem ainda se ajeita
    acorde = [(0.0, 0.5, 1046.5, 3.4), (0.012, 0.42, 1318.5, 3.8), (0.024, 0.4, 1568.0, 4.2), (0.04, 0.34, 2093.0, 4.8)]
    camadas = [
        (0, 0.95, body([(98, 1.0, 16), (147, 0.6, 20), (212, 0.3, 28)], 0.3)),
        (0, 0.3, thump(0.12, 260, 1100, 51, 34)),
        *[(at, forca, sino(nota, 1.1, some)) for at, forca, nota, some in acorde],
        (0.26, 0.2, sino(2637.0, 0.4, 10)), (0.37, 0.12, sino(3136.0, 0.35, 12)),
    ]
    return mix(1.15, *camadas)


SOUNDS = {"coroa_voa": coroa_voa, "coroa_pousa": coroa_pousa}
# arquivo -> chave do Config.Sounds
KEYS = {"coroa_voa": "CrownFly", "coroa_pousa": "CrownLand"}


def main(args):
    folder = os.path.join(HERE, "disputa")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"disputa_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    if args[:1] == ["--ligar"]:
        path = os.path.join(golpes.SHARED, "Config.luau")
        with open(path, encoding="utf-8") as f, open(os.path.join(golpes.SHARED, "AssetIds.luau"), encoding="utf-8") as g:
            text, done = golpes.link(f.read(), g.read(), KEYS, "som_disputa_")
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
