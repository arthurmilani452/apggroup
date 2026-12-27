#!/usr/bin/env python3
"""
Os sons dos três ladrões do jogo (os que moram nas casas vagas), feitos por conta como os outros (senos, batidas e ruído filtrado; nenhum áudio de fora e
nenhuma voz de gente: a "boca" é a conta do golpes.voice): art/sons/rivais/<nome>.ogg.

    python3 avenida/art/sons/rivais.py               # todos, com a duração e o volume medido
    python3 avenida/art/sons/rivais.py ri1           # só esse
    python3 avenida/art/sons/rivais.py --pasta <p>   # copia para a pasta <p> com os nomes de subir: rival_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_rival_<nome>
    python3 avenida/art/sons/rivais.py --ligar       # põe os IDs do AssetIds nas chaves vazias do Config.Sounds (KEYS)

Volume: -18 LUFS como os efeitos do roubo; os passos na ponta do pé, bem baixinhos, -27 (LOUD). O tombo anda junto com o movimento (RivalClips, o Fall): o PUM
cai em LANDS e ele se ajeita sentado em SITS. Quem monta estes sons só mede; quem ouve e aprova é o dono.
"""
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import golpes  # noqa: E402
import make  # noqa: E402
from golpes import body, breath, full, sweep, thump, voice  # noqa: E402
from ui import clock, mix, noise, pluck, soft  # noqa: E402

RATE = make.RATE
LOUD = {"ri1": -18.0, "ri2": -18.0, "ri3": -18.0, "ui": -18.0, "cai": -18.0, "fumaca": -18.0, "passos": -27.0, "tampa": -20.0, "rolha": -20.0}  # LUFS
CEILING = -3.0  # dBTP
LANDS, SITS = 0.42, 0.7  # s do Fall: o traseiro bate no chão, e ele se ajeita sentado
STEP = 0.24  # s entre um pé e o outro na ponta do pé

# as bocas: (Hz, largura, força) de cada som
I = [(620, 210, 1.0), (2350, 400, 0.62), (3150, 480, 0.26)]
O = [(470, 160, 1.0), (880, 240, 0.75), (2500, 420, 0.07)]
A = [(760, 230, 1.0), (1240, 300, 0.75), (2600, 460, 0.16)]
U = [(330, 130, 1.0), (720, 230, 0.55), (2300, 420, 0.05)]


def ha(seconds, start, end, mouth, seed, air=0.12, tilt=0.7, first=None):
    """Um "ha" da risada: o sopro do "h", a boca que abre e a nota que cai e some. first = a boca de antes, para o "hu-a"."""
    h = 0.03
    tone = voice(seconds, [(0, start * 1.03), (seconds * 0.3, start), (seconds, end)], [(0, first or mouth), (seconds * 0.4, mouth), (seconds, mouth)], air=air, seed=seed, tilt=tilt)
    t = clock(seconds)
    tone = tone * np.interp(t, [0, 0.018, seconds * 0.55, seconds], [0, 1.0, 0.72, 0])
    puff = noise(h + 0.03, mouth[0][0] * 1.6, mouth[1][0] * 1.7, seed + 7) * np.sin(np.pi * clock(h + 0.03) / (h + 0.03))
    return mix(seconds + h, (0, 0.3, soft(puff, 0.004, 0.02)), (h, 1.0, soft(tone, 0.004, 0.02)))


def ri1():
    # Mão Leve: "hi-hi-hi-hi-hi-hi... híííc!": o risinho apertado entre os dentes, que desce, e o ar que ele puxa de volta guinchando
    layers = [(0.092 * k, 1.0 - 0.07 * k, ha(0.06, 690 * 0.955 ** k * (1.05 if k % 2 else 1.0), 610 * 0.955 ** k, I, 300 + 9 * k, tilt=0.45)) for k in range(6)]
    t = clock(0.24)
    squeak = voice(0.24, [(0, 520), (0.1, 760), (0.2, 1040), (0.24, 1000)], [(0, I), (0.24, I)], air=0.5, seed=360, tilt=0.6) * np.interp(t, [0, 0.05, 0.18, 0.24], [0, 0.7, 1.0, 0])
    layers.append((0.62, 0.6, soft(squeak, 0.02, 0.03)))
    layers.append((0.9, 0.55, ha(0.07, 600, 500, I, 370, tilt=0.45)))
    return mix(1.05, *layers)


def ri2():
    # Dona Fumaça: "ÓÓ-hó-hó-hó-hóóó": a risada de vilã de novela, que começa lá no alto, desce a escada e sobe de novo no fim, tremida
    layers = [(0, 1.0, ha(0.26, 560, 470, O, 400, tilt=0.75))]
    at = 0.32
    for k, note in enumerate((415, 392, 349, 330)):
        layers.append((at, 0.92 - 0.04 * k, ha(0.115, note * 1.06, note * 0.94, O, 410 + 9 * k, tilt=0.75)))
        at += 0.158
    t = clock(0.5)
    curve = np.interp(t, [0, 0.12, 0.34, 0.5], [330, 370, 560, 610]) * (1 + 0.028 * np.sin(2 * np.pi * 7.5 * t) * np.clip(t / 0.15, 0, 1))
    grid = np.linspace(0, len(t) - 1, 60).astype(int)
    last = voice(0.5, [(float(t[i]), float(curve[i])) for i in grid], [(0, O), (0.3, A), (0.5, O)], air=0.08, seed=450, tilt=0.75) * np.interp(t, [0, 0.03, 0.36, 0.5], [0, 1.0, 0.9, 0])
    layers.append((at, 1.0, soft(last, 0.008, 0.05)))
    return mix(at + 0.52, *layers)


def ri3():
    # Beto Pantufa: "huá... huá... huá... rronc": a barriga ri junto, devagar, e o ronco do nariz escapa no fim
    layers = []
    for k in range(3):
        at, note = 0.27 * k, 158 * 0.94 ** k
        layers.append((at, 1.0 - 0.08 * k, ha(0.19, note * 1.12, note * 0.86, A, 500 + 9 * k, air=0.16, tilt=0.55, first=U)))
        layers.append((at + 0.03, 0.4, soft(sweep(118, 66, 0.16, 16), 0.01, 0.05)))  # o tranco da barriga
    t = clock(0.3)
    rasp = np.abs(np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.12, 0.3], [34, 27, 40])) / RATE)) ** 0.7
    snort = (noise(0.3, 240, 1500, 540) + 0.35 * noise(0.3, 1500, 3600, 541)) * rasp * np.interp(t, [0, 0.05, 0.2, 0.3], [0, 1.0, 0.8, 0])
    layers.append((0.83, 0.62, soft(snort, 0.01, 0.05)))
    layers.append((1.16, 0.7, ha(0.11, 150, 118, A, 560, air=0.2, tilt=0.55, first=U)))
    return mix(1.32, *layers)


def ui():
    # levou uma: "pof!" no saco e o "úi!" que pula para cima
    t = clock(0.27)
    yelp = voice(0.27, [(0, 400), (0.07, 480), (0.14, 790), (0.2, 720), (0.27, 470)], [(0, U), (0.08, U), (0.15, I), (0.27, I)], air=0.1, seed=600, tilt=0.6) * np.interp(t, [0, 0.02, 0.17, 0.27], [0, 1.0, 0.85, 0])
    return mix(0.42, (0, 0.8, soft(sweep(210, 82, 0.14, 22), 0.002, 0.03)), (0, 0.6, thump(0.08, 300, 2200, 601, 46)), (0.05, 1.0, soft(yelp, 0.006, 0.04)))


def cai():
    # o tombo: o apito que desce enquanto ele voa sentado, o PUM do traseiro (LANDS), as moedas que pulam e a ajeitada (SITS)
    t = clock(LANDS + 0.02)
    slide = np.interp(t, [0, 0.07, LANDS + 0.02], [820, 1040, 300])
    whistle = np.sin(2 * np.pi * np.cumsum(slide * (1 + 0.012 * np.sin(2 * np.pi * 13 * t))) / RATE) * np.interp(t, [0, 0.05, LANDS * 0.8, LANDS + 0.02], [0, 1.0, 0.8, 0.1])
    pum = full(mix(0.32, (0, 1.25, soft(sweep(150, 48, 0.3, 11), 0.002, 0.06)), (0, 0.7, body([(182, 1, 24), (331, 0.6, 30), (610, 0.3, 44)], 0.2)), (0, 0.75, thump(0.12, 220, 1800, 620, 30))), 2.4)
    layers = [(0, 0.5, soft(whistle, 0.01, 0.02)), (LANDS, 1.0, soft(pum, 0.001, 0.05)), (SITS, 0.45, soft(sweep(128, 60, 0.14, 20), 0.002, 0.03)), (SITS, 0.24, thump(0.07, 260, 1500, 621, 44))]
    for k, (at, note) in enumerate(((0.05, 2637.0), (0.12, 3322.4), (0.2, 2960.0), (0.31, 3729.3), (0.45, 3136.0))):
        layers.append((LANDS + at, 0.26 - 0.035 * k, pluck(note, 0.26, 17, 0.4)))
    return mix(1.1, *layers)


def fumaca():
    # a nuvem da Dona Fumaça: o pavio chia, a bombinha faz "PUF" e a fumaça sobe em rolos fofos, com um brilhinho de mágica
    fizz = noise(0.2, 3200, 9000, 640) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 46 * clock(0.2)))) * np.linspace(0.35, 1.0, int(0.2 * RATE))
    puff = soft(noise(0.42, 90, 620, 641) * np.exp(-7.5 * clock(0.42)), 0.004, 0.08)
    puf = full(mix(0.44, (0, 1.0, soft(sweep(172, 50, 0.32, 11), 0.003, 0.06)), (0, 0.75, puff), (0, 0.4, thump(0.1, 500, 3000, 642, 32))), 2.2)
    layers = [(0, 0.26, soft(fizz, 0.02, 0.01)), (0.2, 1.0, soft(puf, 0.001, 0.05)), (0.26, 0.62, breath(1.0, [(1500, 4200), (900, 2700), (500, 1700), (300, 1100)], 643, 0.42))]
    for k in range(4):  # os rolos: a fumaça se abrindo em bolotas
        layers.append((0.34 + 0.13 * k, 0.2 - 0.03 * k, soft(noise(0.17, 180 + 60 * k, 760 + 140 * k, 650 + k) * np.sin(np.pi * clock(0.17) / 0.17), 0.02, 0.05)))
    layers += [(0.62 + 0.085 * k, 0.12 - 0.02 * k, pluck(note, 0.4, 9, 0.12)) for k, note in enumerate((1568.0, 1864.66, 2349.3))]
    return mix(1.3, *layers)


def passos():
    # na ponta do pé: "plim... plim": duas cordinhas beliscadas, uma para cada pé, e o bico do sapato que mal encosta
    def tip(note, seed):
        t = clock(0.22)
        string = (np.sin(2 * np.pi * note * t) + 0.5 * np.sin(2 * np.pi * note * 2 * t) * np.exp(-10 * t) + 0.22 * np.sin(2 * np.pi * note * 3 * t) * np.exp(-22 * t)) * np.exp(-17 * t)
        return mix(0.22, (0, 1.0, soft(string, 0.002, 0.03)), (0, 0.16, thump(0.03, 900, 3600, seed, 120)))
    return mix(2 * STEP, (0, 1.0, tip(987.77, 660)), (STEP, 0.88, tip(783.99, 661)))


def tampa():
    # a tampa do bueiro caindo no lugar: o "TÉIM" do ferro grosso e ela que roda feito moeda até deitar, cada vez mais depressa
    def iron(seconds, dull):
        return mix(seconds, (0, 1.0, body([(342, 1.0, 9 * dull), (806, 0.6, 12 * dull), (1468, 0.34, 18 * dull), (2210, 0.14, 27 * dull)], seconds)),
                   (0, 0.5, soft(sweep(130, 58, min(0.12, seconds), 24), 0.002, 0.03)), (0, 0.26, thump(0.04, 500, 2600, 670, 80)))
    layers = [(0, 1.0, soft(iron(0.62, 1.0), 0.001, 0.08))]
    at, gap, force = 0.19, 0.125, 0.5
    for _ in range(8):
        layers.append((at, force, soft(iron(0.16, 2.6), 0.001, 0.04)))
        at, gap, force = at + gap, gap * 0.78, force * 0.8
    return mix(0.95, *layers)


def rolha():
    # a rolha saindo da garrafa: aperta, estica e "PÓC!", com o arzinho atrás
    squeak = soft(sweep(240, 420, 0.09, 5, 0.6), 0.02, 0.01)
    pop = full(mix(0.2, (0, 1.0, soft(sweep(210, 940, 0.07, 17, 0.7), 0.001, 0.02)), (0, 0.55, thump(0.05, 480, 2600, 680, 60)), (0, 0.6, soft(sweep(150, 70, 0.14, 20), 0.002, 0.03))), 2.0)
    return mix(0.5, (0, 0.22, squeak), (0.09, 1.0, soft(pop, 0.001, 0.03)), (0.12, 0.26, breath(0.32, [(500, 1500), (900, 2600), (1500, 4000)], 681)))


SOUNDS = {"ri1": ri1, "ri2": ri2, "ri3": ri3, "ui": ui, "cai": cai, "fumaca": fumaca, "passos": passos, "tampa": tampa, "rolha": rolha}
# arquivo -> chave do Config.Sounds
KEYS = {"ri1": "RivalRi1", "ri2": "RivalRi2", "ri3": "RivalRi3", "ui": "RivalUi", "cai": "RivalCai", "fumaca": "RivalFumaca", "passos": "RivalPassos",
        "tampa": "RivalTampa", "rolha": "RivalRolha"}


def main(args):
    folder = os.path.join(HERE, "rivais")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"rival_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    if args[:1] == ["--ligar"]:
        path = os.path.join(golpes.SHARED, "Config.luau")
        with open(path, encoding="utf-8") as f, open(os.path.join(golpes.SHARED, "AssetIds.luau"), encoding="utf-8") as g:
            text, done = golpes.link(f.read(), g.read(), KEYS, "som_rival_")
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
