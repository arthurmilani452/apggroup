#!/usr/bin/env python3
"""
Os sons da arma rara aparecendo (Shared/RareActs), feitos por conta como os da entrega dos presentes (senos, batidas e ruído filtrado; nenhum áudio de fora):
art/sons/raras/<nome>.ogg.

    python3 avenida/art/sons/raras.py              # todos, com a duração e o volume medido
    python3 avenida/art/sons/raras.py arma4        # só esse
    python3 avenida/art/sons/raras.py --pasta <p>  # copia para a pasta <p> com os nomes de subir: raras_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_raras_<nome>
    python3 avenida/art/sons/raras.py --ligar      # põe os IDs do AssetIds nas chaves vazias do Config.Sounds (KEYS)

tremor (RareShake) toca no Beats.Shake: três trancos, cada vez mais fortes, e acaba na hora em que o malote abre. abre (RareOpen) toca no Beats.Open.
arma1 a arma8 (RareAct1 a RareAct8) tocam no Beats.Act e contam a graça inteira: as batidas de HITS, o voo até a mão (FLY) e o acorde de quem pegou (CATCH),
que cresce com a raridade. As horas são as do RareActs: o tests/test_armas_raras.py confere. Volume: -18 LUFS, como os efeitos do roubo.
Quem monta estes sons só mede; quem ouve e aprova é o dono.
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
TARGET, CEILING = -18.0, -3.0  # LUFS, dBTP
SHAKE = 0.9  # s: do primeiro tranco até abrir
JOLTS = [0.05, 0.36, 0.62]
KIND = ["Raro", "Raro", "Epico", "Lendario", "Epico", "Epico", "Lendario", "Lendario"]
# segundos depois do Act: as batidas de cada graça, a hora em que a arma voa e a hora em que chega na mão
HITS = [[0.2, 0.5, 0.92], [0.2, 0.66, 0.92], [0.26, 0.72, 1.0], [0.14, 1.0, 1.42], [0.25, 0.9, 1.25], [0.36, 0.95, 1.13], [0.42, 0.7, 1.0], [0.45, 0.8, 1.25]]
FLY = {"Raro": 1.2, "Epico": 1.6, "Lendario": 1.95}
CATCH = {"Raro": 1.6, "Epico": 2.05, "Lendario": 2.45}
ENDS = {"Raro": 2.2, "Epico": 2.75, "Lendario": 3.3}


def shape(seconds, *points):
    """Um volume que vai ligando os pontos (s, força) em linha reta."""
    return np.interp(clock(seconds), [p[0] for p in points], [p[1] for p in points])


def crackle(seconds, per_second, low, high, seed, force=None):
    """Estalinhos soltos ao acaso (óleo, gelo, brasa), cada um com o seu tamanho; force = o volume deles ao longo do tempo."""
    n, rng = int(seconds * RATE), np.random.default_rng(seed)
    train = np.zeros(n)
    many = rng.poisson(per_second * seconds)
    train[rng.integers(0, n, many)] = rng.random(many) ** 2 * rng.choice([-1, 1], many)
    if force is not None:
        train *= force
    click = noise(0.012, low, high, seed + 1) * np.exp(-420 * clock(0.012))
    out = np.convolve(train, click)[:n]
    return out / max(1e-9, np.max(np.abs(out)))


def bells(notes, gap, decay, gain, fall=0.0, bright=0.12):
    """Uma fileira de sininhos: [(s, força, som)]."""
    return [(k * gap, gain * (1 - fall * k / max(1, len(notes))), pluck(n, 0.6, decay, bright)) for k, n in enumerate(notes)]


def later(at, layers):
    return [(at + s, g, x) for s, g, x in layers]


def coin(seed):
    """Uma moeda batendo: três notas de metal, cada moeda com o seu tom."""
    k = 1 + 0.16 * (np.random.default_rng(seed).random() - 0.5)
    return body([(2350 * k, 1, 19), (3980 * k, 0.75, 24), (6140 * k, 0.3, 34)], 0.24)


def ending(kind):
    """O fim, igual nas oito: a arma corta o ar até a mão, a mão fecha nela ("tap") e o acorde de quem ganhou: três notas na rara, cinco na épica, a fanfarra na lendária."""
    fly, catch = FLY[kind], CATCH[kind]
    layers = [(fly, 0.4, breath(catch - fly + 0.05, [(300, 900), (600, 1700), (1100, 3200)], 700, 0.7)), (catch - 0.005, 0.5, thump(0.06, 300, 1700, 703, 60)), (catch - 0.005, 0.5, soft(sweep(210, 120, 0.09, 26), 0.002, 0.02))]
    chord = {"Raro": [523.25, 783.99, 1046.5], "Epico": [440.0, 659.25, 880.0, 1108.73, 1318.51], "Lendario": [392.0, 587.33, 783.99, 987.77, 1174.66, 1567.98]}[kind]
    layers += [(catch + 0.012 * k, 0.5 - 0.03 * k, pluck(n, ENDS[kind] - catch - 0.08, 5.2 if kind == "Raro" else 4.2, 0.18)) for k, n in enumerate(chord)]
    if kind == "Lendario":  # a subidinha de fanfarra antes do acorde, e as estrelas depois
        layers += [(catch - 0.2 + 0.066 * k, 0.4, pluck(n, 0.3, 12, 0.35)) for k, n in enumerate([587.33, 783.99, 987.77])]
    if kind != "Raro":
        layers += later(catch + 0.16, bells([2637.02, 3135.96, 3951.07], 0.075, 11, 0.16, 0.4, 0.05))
    return [(s, 0.8 * g, x) for s, g, x in layers]


# o malote -------------------------------------------------------------------

def tremor():
    # pano grosso levando soco de dentro, e o que está lá tilintando: cada tranco maior; no fim o pano estica ("nhééc") até a hora de abrir
    layers = []
    for k, at in enumerate(JOLTS):
        strong = 0.5 + 0.25 * k
        layers += [(at, strong, soft(sweep(150 + 14 * k, 62, 0.17, 17), 0.002, 0.04)), (at, 0.8 * strong, thump(0.12, 260, 1500, 600 + k, 32)), (at + 0.07, 0.26 * strong, crackle(0.16, 260, 700, 2600, 610 + k, shape(0.16, (0, 1), (0.16, 0))))]
        layers += [(at + 0.02 + 0.035 * j, 0.13 * strong, coin(620 + 10 * k + j)[: int(0.12 * RATE)] * shape(0.12, (0, 1), (0.12, 0))) for j in range(2 + k)]
    t = clock(0.24)
    stretch = np.sin(2 * np.pi * np.cumsum(190 + 330 * (t / 0.24) ** 2) / RATE) * (0.6 + 0.4 * np.sin(2 * np.pi * 46 * t)) * shape(0.24, (0, 0), (0.17, 1), (0.225, 1), (0.24, 0))
    return mix(SHAKE + 0.04, *layers, (SHAKE - 0.24, 0.34, stretch))


def abre():
    # "pop!": a boca estoura, a luz sai num sopro que sobe, e um monte de sininhos espalha
    burst = mix(0.3, (0, 1.0, soft(sweep(230, 640, 0.09, 12, 0.7), 0.002, 0.02)), (0, 0.7, thump(0.14, 350, 3000, 640, 24)), (0, 0.6, soft(sweep(140, 58, 0.22, 14), 0.002, 0.05)))
    light = breath(0.75, [(500, 1400), (1100, 3000), (2400, 6500)], 641, 0.5)
    run = [659.25, 830.61, 987.77, 1318.51, 1661.22, 1975.53, 2637.02]
    return mix(1.15, (0, 1.0, burst), (0.02, 0.38, light), *later(0.06, bells(run, 0.05, 8, 0.4, 0.3)), *later(0.5, bells([3322.44, 2637.02, 3951.07], 0.09, 11, 0.13, 0.4, 0.05)))


# as oito graças ---------------------------------------------------------------

def arma1():
    # fritura: "tsssss" a cada mergulho, o chiado que continua, e o pulo do pastel ("tuiup")
    long = 1.62
    level = shape(long, (0, 0), (0.195, 0), (0.205, 1), (0.34, 0.42), (0.495, 0.36), (0.505, 1.1), (0.68, 0.42), (0.915, 0.34), (0.925, 1.35), (1.1, 0.6), (1.25, 0.4), (long, 0))
    hiss = (noise(long, 2300, 8200, 710) * 0.62 + noise(long, 900, 2600, 711) * 0.3) * level
    drops = crackle(long, 210, 1500, 6000, 712, level ** 0.7)
    layers = [(0, 1.0, soft(hiss, 0.002, 0.05)), (0, 1.0, drops)]
    for k, at in enumerate(HITS[0]):
        layers.append((at, 0.34 + 0.06 * k, soft(sweep(230, 110, 0.12, 24), 0.002, 0.03)))
    layers += [(HITS[0][0] + 0.03, 0.4, soft(sweep(330, 620, 0.15, 9), 0.01, 0.04)), (HITS[0][1] + 0.03, 0.5, soft(sweep(360, 990, 0.24, 6), 0.01, 0.06))]
    return mix(ENDS["Raro"], *layers, *ending("Raro"))


def arma2():
    # gelo: o palito finca ("toc"), o gelo corre estalando e brilhando, e dois pingos ("ploc... ploc"); no fim ele se solta ("crec")
    long = 0.85
    grow = shape(long, (0, 1), (0.3, 0.7), (0.6, 0.2), (long, 0))
    frost = crackle(long, 170, 2600, 8000, 720, grow)
    glass = sum(g * np.sin(2 * np.pi * f * clock(0.9) + i) * np.exp(-d * clock(0.9)) for i, (f, g, d) in enumerate([(1567.98, 1, 4), (2349.3, 0.7, 5), (3520.0, 0.5, 6), (4698.6, 0.3, 8)]))
    stick, one, two = HITS[1]

    def drip(low, high):  # a gota: um "ploc" que sobe
        return soft(sweep(low, high, 0.085, 17, 0.6), 0.002, 0.02)

    snap = mix(0.16, (0, 1, thump(0.05, 1500, 6000, 723, 90)), (0.03, 0.8, thump(0.04, 1900, 7000, 724, 110)), (0, 0.5, body([(1310, 1, 40), (2240, 0.6, 55)], 0.12)))
    return mix(ENDS["Raro"], (stick, 0.9, body([(410, 1, 30), (930, 0.6, 46)], 0.2)), (stick, 0.6, soft(sweep(170, 80, 0.14, 20), 0.002, 0.03)), (stick + 0.02, 0.6, frost),
               (stick + 0.03, 0.17, soft(glass, 0.06, 0.2)), (one, 1.0, drip(520, 1350)), (one + 0.05, 0.25, drip(900, 2100)), (two, 1.0, drip(430, 1150)), (two + 0.05, 0.25, drip(760, 1900)),
               (1.07, 0.7, snap), *ending("Raro"))


def arma3():
    # fogo: duas chineladas que acendem ("plaft... fffu"), e na terceira hora as pegadas pegam fogo de verdade ("FUUUSH", e fica crepitando)
    layers = []
    for k, at in enumerate(HITS[2][:2]):
        layers += [(at, 0.85, thump(0.1, 800, 3800, 730 + k, 48)), (at, 0.9, soft(sweep(240, 76, 0.2, 17), 0.002, 0.05)), (at + 0.03, 0.4 + 0.12 * k, noise(0.4, 380, 2200, 734 + k) * shape(0.4, (0, 0), (0.05, 1), (0.4, 0)))]
    roar = shape(1.1, (0, 0), (0.09, 1), (0.3, 0.8), (0.65, 0.3), (1.1, 0))
    wobble = 1 + 0.3 * np.sin(2 * np.pi * 9.5 * clock(1.1)) * np.sin(2 * np.pi * 3.1 * clock(1.1))
    flame = (noise(1.1, 260, 1100, 738) + 0.8 * noise(1.1, 900, 3600, 739)) * roar * wobble
    layers += [(HITS[2][2], 1.35, flame), (HITS[2][0] + 0.1, 0.7, crackle(1.7, 60, 900, 4200, 740, shape(1.7, (0, 0.4), (0.62, 0.6), (0.72, 1), (1.3, 0.6), (1.7, 0))))]
    return mix(ENDS["Epico"], *layers, *ending("Epico"))


def arma4():
    # a cabra: bufa duas vezes, raspa o casco, vem correndo ("vuuu"), a cabeçada ("BONC!", e as estrelinhas), e o berro: "béééééé"
    snort, bump, cry = HITS[3]

    def puff(seed):
        return noise(0.12, 420, 2400, seed) * shape(0.12, (0, 0), (0.015, 1), (0.12, 0))

    long = 0.66
    t = np.arange(0, long + 0.012, 0.012)
    pitch = [(a, (395 + 45 * np.interp(a, [0, 0.1, long], [0, 1, 0.1])) * (1 + 0.05 * np.sin(2 * np.pi * 12.5 * a))) for a in t]
    eh = [(560, 170, 1.0), (1850, 330, 0.95), (2750, 420, 0.5)]
    bleat = voice(long, pitch, [(0, [(320, 120, 1.0), (1300, 260, 0.4), (2500, 400, 0.15)]), (0.07, eh), (long * 0.75, eh), (long, [(450, 150, 0.8), (1500, 300, 0.5), (2500, 400, 0.2)])], air=0.12, seed=741, tilt=0.45)
    bleat *= 1 - 0.55 * (0.5 - 0.5 * np.cos(2 * np.pi * 12.5 * clock(long)))  # o "bé-é-é-é" da cabra
    bleat = soft(bleat * shape(long, (0, 0.5), (0.05, 1), (0.5, 0.9), (long, 0)), 0.01, 0.06)
    bonk = mix(0.5, (0, 1.0, soft(sweep(210, 60, 0.32, 11), 0.002, 0.07)), (0, 0.8, body([(338, 1, 17), (612, 0.8, 22), (1190, 0.4, 32)], 0.35)), (0, 0.55, thump(0.09, 500, 3000, 744, 42)))
    return mix(ENDS["Lendario"], (snort, 0.5, puff(742)), (snort + 0.13, 0.42, puff(743)), (0.46, 0.3, noise(0.13, 500, 2600, 745) * shape(0.13, (0, 0), (0.06, 1), (0.13, 0))),
               (0.64, 0.34, noise(0.13, 500, 2600, 746) * shape(0.13, (0, 0), (0.06, 1), (0.13, 0))), (0.8, 0.4, breath(0.24, [(250, 800), (500, 1600), (900, 2600)], 747, 0.8)), (bump, 1.25, bonk),
               *later(bump + 0.07, bells([1975.53, 2489.02, 2093.0, 2793.83], 0.065, 12, 0.2, 0.3, 0.05)), (cry, 0.95, bleat), *ending("Lendario"))


def arma5():
    # o planeta: a borracha estica rangendo, a pedra se enche de luz (o "uuuiii"), "TUÓIM!", o assobio subindo, e lá longe ele estoura em chuva de estrelas
    pulls, lets, boom = HITS[4]
    long = lets - pulls
    t = clock(long)
    creak = np.sin(2 * np.pi * np.cumsum(270 + 330 * (t / long) ** 1.4) / RATE + 1.6 * np.sin(2 * np.pi * 37 * t)) * shape(long, (0, 0), (0.05, 0.8), (long * 0.8, 1), (long - 0.02, 0.8), (long, 0))
    charge = np.sin(2 * np.pi * np.cumsum(330 * 3.4 ** ((t / long) ** 1.5) * (1 + 0.012 * np.sin(2 * np.pi * 8 * t))) / RATE) * shape(long, (0, 0), (long * 0.6, 0.5), (long - 0.02, 1), (long, 0))
    w = clock(0.4)
    twang = soft(np.sin(2 * np.pi * 236 * w + 2.8 * np.exp(-5 * w) * np.sin(2 * np.pi * 27 * w)) * np.exp(-9 * w), 0.002, 0.06)
    whistle = np.sin(2 * np.pi * np.cumsum(620 + 1500 * (clock(boom - lets) / (boom - lets)) ** 0.7) / RATE) * shape(boom - lets, (0, 0), (0.03, 1), (boom - lets - 0.05, 0.45), (boom - lets, 0))
    stars = [2637.02, 3322.44, 1975.53, 2959.96, 2217.46, 1661.22, 2489.02, 1479.98, 1975.53, 1318.51]
    return mix(ENDS["Epico"], (pulls, 0.36, creak), (pulls, 0.3, charge), (lets, 1.0, twang), (lets, 0.4, thump(0.05, 700, 3500, 750, 70)), (lets, 0.36, whistle),
               (boom, 0.95, soft(sweep(170, 48, 0.4, 9), 0.002, 0.08)), (boom, 0.5, noise(0.5, 500, 4200, 751) * shape(0.5, (0, 1), (0.12, 0.45), (0.5, 0))), *later(boom + 0.03, bells(stars, 0.055, 9, 0.34, 0.5, 0.08)),
               *later(boom + 0.1, [(0.11 * k, 0.32, soft(sweep(n, n * 1.35, 0.1, 12), 0.004, 0.03)) for k, n in enumerate([520, 660, 440])]), *ending("Epico"))


def arma6():
    # o taco-cuco: tique-taque, a portinha estala, e ele sai cantando: "cu-CO!", volta ("toc"), e canta de novo, mais comprido
    out, again, _ = HITS[5]

    def tick(note):
        return mix(0.06, (0, 1, body([(note, 1, 90), (note * 2.3, 0.5, 130)], 0.05)), (0, 0.4, thump(0.012, 2500, 7000, 760, 300)))

    def sing(note, seconds):  # madeira soprada, como o cuco de relógio
        t = clock(seconds)
        tone = np.sin(2 * np.pi * note * t) + 0.28 * np.sin(4 * np.pi * note * t) + 0.1 * np.sin(6 * np.pi * note * t)
        return soft(tone * shape(seconds, (0, 0.3), (0.018, 1), (seconds * 0.7, 0.85), (seconds, 0)) + 0.12 * noise(seconds, note, 4 * note, 761), 0.006, 0.03)

    def spring(seconds):  # a mola: "boiiim"
        t = clock(seconds)
        return soft(np.sin(2 * np.pi * 255 * t + 3.2 * np.sin(2 * np.pi * (19 - 9 * t / seconds) * t)) * np.exp(-8 * t), 0.002, 0.04)

    clack = mix(0.1, (0, 1, body([(640, 1, 50), (1480, 0.6, 70)], 0.09)), (0, 0.5, thump(0.03, 900, 4000, 762, 110)))
    layers = [(0.0, 0.5, tick(1900)), (0.147, 0.5, tick(1450)), (0.29, 0.3, tick(1900))]
    for at, last in ((out, 0.17), (again, 0.34)):
        layers += [(at, 0.55, clack), (at, 0.4, spring(0.42)), (at + 0.04, 0.95, sing(784.0, 0.125)), (at + 0.185, 1.0, sing(622.25, last))]
    layers.append((0.75, 0.6, clack))
    return mix(ENDS["Epico"], *layers, *ending("Epico"))


def arma7():
    # a arara: as joias tilintam quando ela abre as asas, duas batidas ("fup... fup"), e o grito: "RRRÁÁÁÁ... RAC!"
    one, two, cry = HITS[6]

    def flap(seed):
        t = clock(0.19)
        push = noise(0.19, 150, 850, seed) * np.exp(-((t - 0.045) / 0.032) ** 2) + 0.4 * noise(0.19, 1500, 5200, seed + 1) * np.exp(-((t - 0.055) / 0.036) ** 2)
        return soft(push + 0.6 * sweep(170, 72, 0.19, 19), 0.006, 0.04)

    def scream(seconds, pitch, seed):
        wide = [(1500, 520, 0.9), (2700, 620, 1.0), (4100, 800, 0.5)]
        tone = voice(seconds, pitch, [(0, [(900, 400, 1.0), (1900, 500, 0.6), (3300, 700, 0.2)]), (seconds * 0.18, wide), (seconds * 0.8, wide), (seconds, [(1000, 420, 0.8), (2000, 520, 0.5), (3300, 700, 0.2)])], air=0.22, seed=seed, tilt=0.3, rough=0.045)
        rasp = 1 - 0.5 * (0.5 - 0.5 * np.cos(2 * np.pi * 74 * clock(seconds)))  # a garganta de papagaio, que treme
        return soft(tone * rasp * shape(seconds, (0, 0.35), (0.05, 1), (seconds * 0.8, 0.9), (seconds, 0)), 0.008, 0.04)

    return mix(ENDS["Lendario"], *later(0.08, bells([2349.32, 3135.96, 2793.83, 3951.07], 0.06, 13, 0.2, 0.2, 0.05)), (one - 0.02, 0.75, flap(770)), (two - 0.02, 0.75, flap(772)),
               (cry, 1.4, scream(0.44, [(0, 520), (0.07, 890), (0.26, 960), (0.44, 700)], 774)), (cry + 0.48, 1.1, scream(0.15, [(0, 640), (0.05, 930), (0.15, 560)], 776)), *ending("Lendario"))


def arma8():
    # o porquinho: chocalha, tosse duas vezes ("ronc!" e sai moeda), enche... e a bolada: a sineta de caixa ("TLIM!") e a chuva de moedas caindo
    first, second, jackpot = HITS[7]

    def oink(seconds, seed, high):
        nose = [(520, 210, 1.0), (1250, 330, 0.6), (2300, 420, 0.3)]
        tone = voice(seconds, [(0, 150 * high), (seconds * 0.35, 265 * high), (seconds, 170 * high)], [(0, nose), (seconds, nose)], air=0.55, seed=seed, tilt=0.5, rough=0.05)
        return soft(tone * (1 - 0.6 * (0.5 - 0.5 * np.cos(2 * np.pi * 38 * clock(seconds)))) * shape(seconds, (0, 0.4), (0.03, 1), (seconds, 0)), 0.005, 0.03)

    rng = np.random.default_rng(780)
    layers = [(0.02 + 0.045 * k, 0.24, coin(781 + k)[: int(0.1 * RATE)] * shape(0.1, (0, 1), (0.1, 0))) for k in range(8)]  # chocalhando por dentro
    layers += [(first, 0.8, oink(0.2, 790, 1.0)), (second, 0.85, oink(0.2, 792, 1.15))]
    layers += [(first + 0.34 + 0.05 * k + 0.02 * rng.random(), 0.36, coin(800 + k)) for k in range(5)]  # as primeiras caindo no chão
    layers += [(0.96 + 0.036 * k, 0.16 + 0.02 * k, coin(810 + k)[: int(0.07 * RATE)] * shape(0.07, (0, 1), (0.07, 0))) for k in range(7)]  # enche
    bell = body([(1318.51, 1, 5), (2637.02, 0.8, 6), (3951.07, 0.45, 8), (5274.04, 0.25, 11)], 0.9)
    layers += [(jackpot, 0.8, soft(sweep(200, 68, 0.24, 14), 0.002, 0.05)), (jackpot, 0.6, thump(0.08, 600, 3200, 794, 50)), (jackpot + 0.01, 0.6, bell), (jackpot + 0.12, 0.5, bell[: int(0.6 * RATE)] * shape(0.6, (0, 1), (0.6, 0)))]
    layers += [(jackpot + 0.06 + 0.024 * k + 0.03 * rng.random(), 0.3 + 0.12 * rng.random(), coin(820 + k)) for k in range(26)]  # a bolada
    layers += [(jackpot + 0.75 + 0.07 * k + 0.05 * rng.random(), 0.26 * (1 - k / 14), coin(850 + k)) for k in range(12)]  # quicando no chão
    return mix(ENDS["Lendario"], *layers, *ending("Lendario"))


SOUNDS = {"tremor": tremor, "abre": abre, "arma1": arma1, "arma2": arma2, "arma3": arma3, "arma4": arma4, "arma5": arma5, "arma6": arma6, "arma7": arma7, "arma8": arma8}
KEYS = {"tremor": "RareShake", "abre": "RareOpen", **{f"arma{n}": f"RareAct{n}" for n in range(1, 9)}}  # arquivo -> chave do Config.Sounds


def tamed(x):
    """O estalo de um pedaço curto não pode mandar no volume do resto: dobra os picos com jeito (tanh) antes de medir."""
    top = 3.2 * np.sqrt(np.mean(x ** 2))
    return top * np.tanh(x / top)


def main(args):
    folder = os.path.join(HERE, "raras")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"raras_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    if args[:1] == ["--ligar"]:
        path = os.path.join(golpes.SHARED, "Config.luau")
        with open(path, encoding="utf-8") as f, open(os.path.join(golpes.SHARED, "AssetIds.luau"), encoding="utf-8") as g:
            text, done = golpes.link(f.read(), g.read(), KEYS, "som_raras_")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{len(done)} de {len(KEYS)} chaves com ID:", ", ".join(done))
        return
    os.makedirs(folder, exist_ok=True)
    for name in args or SOUNDS:
        x = tamed(SOUNDS[name]())[:, None].astype(np.float32)
        x = x * 10 ** (make.gain_for(make.measure(x), TARGET, CEILING) / 20)
        path = os.path.join(folder, name + ".ogg")
        make.encode(x, path)
        after = make.measure(make.decode(path))
        print(f"{name}.ogg: {len(x) / RATE:.2f} s, {after['I']:.1f} LUFS, pico {after['TP']:.1f} dBTP")


if __name__ == "__main__":
    main(sys.argv[1:])
