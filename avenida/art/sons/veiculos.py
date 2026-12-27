#!/usr/bin/env python3
"""
Os sons dos veículos da corrida (StarterPlayerScripts/RideFX e RideScene), feitos por conta como os da arma rara (senos, batidas e ruído filtrado; nenhum
áudio de fora): art/sons/veiculos/<nome>.ogg.

    python3 avenida/art/sons/veiculos.py               # todos, com a duração e o volume medido
    python3 avenida/art/sons/veiculos.py buzina        # só esse
    python3 avenida/art/sons/veiculos.py --pasta <p>   # copia para a pasta <p> com os nomes de subir: veiculos_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_veiculos_<nome>
    python3 avenida/art/sons/veiculos.py --ligar       # põe os IDs do AssetIds no bloco dos sons dos veículos, no fim do Config

Os laços (LOOPS) tocam enquanto o veículo anda, mais depressa quando ele corre (RideFX): voltam ao começo sem emenda, e o galope tem o ritmo das patas (BEAT).
Os dois da caixa seguem a cena: os trancos de quem quer sair (KNOCK) e cada parede batendo no chão na hora em que cai (WALLS + FALL), os números do
Shared/RideCut e do Config.FX.Rides.Scene: o tests/test_veiculos_sons.py confere.
Volume: -18 LUFS o que toca uma vez na cena; mais baixo o que se repete andando; -26 os laços. Quem monta estes sons só mede; quem ouve e aprova é o dono.
"""
import os
import re
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import golpes  # noqa: E402
import make  # noqa: E402
from golpes import body, breath, sweep, thump, voice  # noqa: E402
from raras import crackle, shape  # noqa: E402
from ui import clock, mix, noise, pluck, soft  # noqa: E402

RATE = make.RATE
CEILING = -3.0  # dBTP
KNOCK = [0.12, 0.22]  # s depois do pouso: os dois trancos de dentro para fora
FALL = 0.24  # s: quanto cada parede da caixa demora para deitar
WALLS = [0.0, 0.03, 0.05, 0.08]  # s: quanto cada uma espera pela da frente
ROUND, FADE = 1.6, 0.25  # s: um laço, e o pedaço em que o fim entra no começo
BEAT = 2.2  # voltas das patas por segundo no galope gravado: a 0,8 e a 1,3 dele (RideFX) dão as da capivara devagar e correndo (o Cadence do RideMovesB)


def spring(seconds, note, depth, wobble, decay):
    """Uma mola: "boiiim"."""
    t = clock(seconds)
    return soft(np.sin(2 * np.pi * note * t + depth * np.exp(-3 * t) * np.sin(2 * np.pi * (wobble - 0.4 * wobble * t / seconds) * t)) * np.exp(-decay * t), 0.002, 0.04)


def wood(note, seconds=0.16, dry=1.0):
    """Uma tábua batendo."""
    return mix(seconds, (0, 1.0, body([(note, 1, 26 * dry), (note * 1.71, 0.7, 34 * dry), (note * 2.9, 0.35, 50 * dry)], seconds)), (0, 0.5, thump(min(seconds, 0.06), 500, 2800, int(note), 70)))


def tin(note, seconds=0.12):
    """Uma pecinha de metal solta."""
    return body([(note, 1, 34), (note * 1.63, 0.7, 42), (note * 2.71, 0.3, 60)], seconds)


def round_(make_, seconds=ROUND):
    """Um laço: make_(segundos) desenha um pouco a mais, e o que sobra entra por cima do começo."""
    x = make_(seconds + FADE)[:, None]
    return make.loop(x, 0, int(seconds * RATE), int(FADE * RATE))[:, 0]


def every(gap, seconds, start=0.0):
    return np.arange(start, seconds - 1e-6, gap)


# subir, descer e o que se faz em cima dele ------------------------------------------------

def sobe():
    # o pulo ("vup"), a pessoa cai no selim ("tum"), a mola responde e a sineta: "trrim-trrim!"
    def bell():
        ring = body([(2093.0, 1, 10), (4231.0, 0.55, 14), (6480.0, 0.25, 22)], 0.3)
        return mix(0.36, *[(0.021 * k, 1 - 0.13 * k, ring) for k in range(4)])
    return mix(1.0, (0, 0.42, breath(0.4, [(300, 900), (600, 1700), (1100, 3000)], 900, 0.6)), (0.36, 0.95, soft(sweep(185, 88, 0.16, 17), 0.002, 0.03)), (0.36, 0.4, thump(0.06, 300, 1800, 903, 55)),
               (0.37, 0.42, spring(0.34, 205, 2.6, 21, 10)), (0.5, 0.17, bell()), (0.66, 0.21, bell()))


def dobra():
    # ele se dobra: quatro encaixes cada vez mais agudos ("clec-clec-clec-clec"), encolhe ("zuip") e some ("puf")
    layers = [(at, 0.75, mix(0.09, (0, 1, tin(560 * 1.19 ** k, 0.09)), (0, 0.6, thump(0.025, 1200, 5200, 910 + k, 130)))) for k, at in enumerate((0.0, 0.085, 0.16, 0.225))]
    puff = noise(0.26, 260, 1700, 916) * shape(0.26, (0, 0), (0.012, 1), (0.08, 0.5), (0.26, 0))
    return mix(0.8, *layers, (0.25, 0.4, soft(sweep(420, 1500, 0.16, 5, 1.4), 0.01, 0.03)), (0.42, 0.9, puff), (0.42, 0.5, soft(sweep(330, 130, 0.12, 18), 0.002, 0.03)))


def buzina():
    # a buzina de borracha: "fom-FOOM"
    def honk(seconds, note, seed):
        mouth = [(480, 170, 1.0), (1080, 240, 0.75), (2050, 420, 0.35)]
        tone = voice(seconds, [(0, note * 0.84), (0.025, note), (seconds * 0.75, note), (seconds, note * 0.8)], [(0, mouth), (seconds, mouth)], air=0.1, seed=seed, tilt=0.35)
        return soft(tone * shape(seconds, (0, 0.2), (0.016, 1), (seconds * 0.72, 0.85), (seconds, 0)), 0.004, 0.03)
    return mix(0.62, (0, 0.8, honk(0.13, 247, 920)), (0.19, 1.0, honk(0.33, 262, 922)))


def gira():
    # a volta no ar: o ar passa duas vezes ("vup-vup"), o tom sobe, e um "plim" de quem acertou
    t = clock(0.44)
    air = (noise(0.44, 420, 1500, 930) + 0.8 * noise(0.44, 1300, 4200, 931)) * np.abs(np.sin(2 * np.pi * 2.3 * t)) ** 1.6
    return mix(0.85, (0, 0.6, soft(air, 0.01, 0.04)), (0, 0.35, soft(sweep(300, 820, 0.42, 1.5) * shape(0.42, (0, 0.3), (0.3, 1), (0.42, 0)), 0.01, 0.04)), (0.4, 0.42, pluck(1318.51, 0.4, 9)), (0.46, 0.36, pluck(1975.53, 0.38, 9)))


def pula():
    # as rodas largam o chão ("tac") e a mola joga para cima: "tuóim"
    return mix(0.55, (0, 0.5, thump(0.045, 600, 2800, 940, 85)), (0, 1.0, soft(sweep(170, 460, 0.24, 7, 0.6), 0.003, 0.06)), (0, 0.3, soft(sweep(340, 920, 0.24, 9, 0.6), 0.003, 0.06)), (0.02, 0.5, spring(0.4, 262, 3.0, 24, 9)), (0.02, 0.2, spring(0.36, 786, 3.0, 24, 12)))


def cai():
    # as duas rodas de volta no chão: um "tump" de borracha, e tudo o que está solto nele chacoalha
    layers = [(0, 0.7, soft(sweep(190, 74, 0.2, 17), 0.002, 0.05)), (0, 0.8, body([(286, 1, 26), (433, 0.6, 34), (702, 0.35, 46)], 0.2)), (0, 0.9, thump(0.11, 260, 1900, 950, 34)), (0.055, 0.45, body([(318, 1, 32), (487, 0.5, 42)], 0.14))]
    layers += [(at, 0.3 * 0.8 ** k, tin(note)) for k, (at, note) in enumerate(((0.045, 1180), (0.085, 1560), (0.13, 1320), (0.18, 1740), (0.24, 1410)))]
    return mix(0.6, *layers, (0.02, 0.3, crackle(0.24, 230, 900, 4200, 951, shape(0.24, (0, 1), (0.24, 0)))))


def freia():
    # a borracha no asfalto: "iiiiih" que raspa, desce um pouco e para
    seconds = 0.56
    t = clock(seconds)
    note = np.interp(t, [0, 0.05, 0.4, seconds], [820, 1010, 930, 640]) * (1 + 0.012 * np.sin(2 * np.pi * 31 * t))
    phase = 2 * np.pi * np.cumsum(note) / RATE
    squeal = (np.sin(phase) + 0.55 * np.sin(2 * phase + 0.6) + 0.3 * np.sin(3 * phase + 1.1)) * (0.7 + 0.3 * np.sin(2 * np.pi * 37 * t))
    scrape = noise(seconds, 650, 3600, 960) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 21 * t)))
    level = shape(seconds, (0, 0), (0.05, 1), (0.34, 0.85), (0.5, 0.3), (seconds, 0))
    return mix(0.62, (0, 0.5, soft(squeal * level, 0.01, 0.06)), (0, 0.85, soft(scrape * level, 0.01, 0.06)))


def passo():
    # a sola empurra o chão: "tchf"
    return mix(0.42, (0, 1.0, soft(noise(0.15, 420, 2600, 970) * shape(0.15, (0, 0), (0.018, 1), (0.06, 0.5), (0.15, 0)), 0.003, 0.03)), (0.004, 0.7, soft(sweep(150, 78, 0.1, 27), 0.002, 0.03)))


def dispara():
    # o extintor do carrinho: o pino solta ("tóc!") e o jato sai: "PSSSSHHH"
    jet = (noise(1.0, 500, 2200, 980) + noise(1.0, 2000, 8600, 981)) * shape(1.0, (0, 0), (0.015, 1.1), (0.12, 0.85), (0.5, 0.5), (1.0, 0))
    return mix(1.05, (0, 0.9, soft(sweep(430, 96, 0.12, 20), 0.002, 0.03)), (0, 0.8, thump(0.06, 800, 4600, 982, 60)), (0, 0.3, body([(884, 1, 9), (1733, 0.5, 13), (2590, 0.3, 20)], 0.45)), (0.03, 0.75, soft(jet, 0.004, 0.15)))


# os laços de quem anda ----------------------------------------------------------------------

def corrente():
    # a catraca da cargueira ("tec-tec-tec-tec"), a corrente mole, o pneu no asfalto e o paralama que treme
    def draw(seconds):
        t = clock(seconds)
        layers = [(0, 0.42, noise(seconds, 85, 430, 990) * (0.75 + 0.25 * np.sin(2 * np.pi * 2.5 * t))), (0, 0.1, noise(seconds, 1900, 6200, 991) * np.abs(np.sin(2 * np.pi * 5 * t)) ** 2)]
        click = mix(0.035, (0, 1, body([(2480, 1, 200), (4150, 0.6, 260)], 0.03)), (0, 0.5, thump(0.012, 2200, 7000, 992, 260)))
        layers += [(at, 0.34 * (1 if k % 4 == 0 else 0.72 if k % 2 == 0 else 0.55), click) for k, at in enumerate(every(0.1, seconds))]
        return mix(seconds, *layers, *[(at, 0.16, tin(1340, 0.1)) for at in every(0.8, seconds, 0.33)])
    return round_(draw)


def rodinha():
    # rodinha dura de patinete: o chão inteiro sobe pela tábua, as emendas da calçada passam ("tac-tac") e a de trás geme
    def draw(seconds):
        t = clock(seconds)
        layers = [(0, 0.75, noise(seconds, 190, 1500, 1000) * (0.55 + 0.45 * np.sin(2 * np.pi * 12.5 * t) ** 2)), (0, 0.18, noise(seconds, 1800, 5200, 1001))]
        tick = body([(620, 1, 60), (1480, 0.6, 80)], 0.07)
        for at in every(0.8, seconds, 0.12):
            layers += [(at, 0.7, tick), (at + 0.07, 0.5, tick)]
        return mix(seconds, *layers, *[(at, 0.07, soft(sweep(1820, 2250, 0.07, 9), 0.01, 0.03)) for at in every(0.4, seconds, 0.3)])
    return round_(draw)


def rolima():
    # rolamento de aço no asfalto, o som de toda ladeira: um rugido de metal, com a madeira tremendo por baixo
    def draw(seconds):
        t = clock(seconds)
        steel = noise(seconds, 900, 5400, 1010) + 0.8 * noise(seconds, 1700, 2000, 1011) + 0.7 * noise(seconds, 2700, 3050, 1012) + 0.4 * noise(seconds, 4100, 4600, 1013)
        return mix(seconds, (0, 0.62, steel * (0.6 + 0.4 * np.sin(2 * np.pi * 17.5 * t) ** 2)), (0, 0.6, noise(seconds, 70, 330, 1014) * (0.8 + 0.2 * np.sin(2 * np.pi * 7.5 * t))), (0, 0.5, crackle(seconds, 240, 1500, 7000, 1015)),
                   *[(at, 0.3, wood(230 if k % 2 else 262, 0.1)) for k, at in enumerate(every(0.4, seconds, 0.21))])
    return round_(draw)


def zumbido():
    # o hoverboard: um acorde macio que respira, com um brilho em cima; as notas cabem inteiras no laço
    def draw(seconds):
        t = clock(seconds)
        wave = sum(g * np.sin(2 * np.pi * f * t + i + 0.35 * np.sin(2 * np.pi * 1.25 * t)) for i, (f, g) in enumerate([(110, 0.45), (220, 1.0), (220.625, 0.7), (330, 0.55), (440, 0.4), (441.25, 0.3), (660, 0.18), (880, 0.09), (1320, 0.05)]))
        return wave * (0.85 + 0.15 * np.sin(2 * np.pi * 5 * t)) * 0.3 + 0.09 * noise(seconds, 500, 2200, 1020) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.625 * t))
    return round_(draw)


def jato():
    # o carrinho de supermercado: o jato do extintor, que bate asa, e a grade chacoalhando
    def draw(seconds):
        t = clock(seconds)
        wind = (0.8 * noise(seconds, 240, 950, 1030) + 0.85 * noise(seconds, 900, 3900, 1031) + 0.3 * noise(seconds, 3900, 9000, 1032)) * (1 + 0.24 * np.sin(2 * np.pi * 12.5 * t) * np.sin(2 * np.pi * 3.125 * t))
        return mix(seconds, (0, 0.7, wind), *[(at, 0.2 if k % 2 else 0.28, tin(980 if k % 3 else 1210, 0.1)) for k, at in enumerate(every(0.2, seconds, 0.05))])
    return round_(draw)


def galope():
    # a capivara: quatro patas fofas por volta, duas de trás e duas da frente ("tu-dum, tu-dum"), e a barriga que balança
    def draw(seconds):
        t = clock(seconds)
        layers = [(0, 0.1, noise(seconds, 260, 1500, 1035) * np.abs(np.sin(2 * np.pi * BEAT / 2 * t)) ** 2)]
        for k, at in enumerate(every(0.5 / BEAT, seconds - 0.05)):
            low = 1.0 if k % 2 == 0 else 1.22
            pat = mix(0.12, (0, 0.8, soft(sweep(205 * low, 104 * low, 0.11, 27), 0.002, 0.03)), (0, 0.55, body([(262 * low, 1, 40), (421 * low, 0.5, 52)], 0.1)), (0, 0.6, thump(0.05, 240, 1500, 1036 + k % 2, 60)))
            layers += [(at, 0.95, pat), (at + 0.05, 0.7, pat)]
        return mix(seconds, *layers)
    return round_(draw, 4 / BEAT)


# a cena de quem abriu um veículo --------------------------------------------------------------

def caixa_cai():
    # o caixote de feira no asfalto: "BUUM" de madeira cheia, as tábuas estalam, e lá de dentro alguém quer sair: "tóc! TÓC!"
    layers = [(0, 1.15, soft(sweep(118, 41, 0.46, 7.5), 0.002, 0.08)), (0, 0.9, body([(182, 1, 15), (311, 0.8, 19), (523, 0.5, 27), (871, 0.3, 38)], 0.42)), (0, 0.75, thump(0.18, 180, 1900, 1040, 21)), (0.055, 0.4, wood(412, 0.13))]
    for k, at in enumerate(KNOCK):
        layers += [(at, 0.8 + 0.2 * k, wood(236 + 40 * k, 0.16)), (at, 0.45, soft(sweep(150, 84, 0.1, 26), 0.002, 0.02)), (at + 0.05, 0.25, tin(1380 + 220 * k))]
    flap = noise(0.34, 260, 1300, 1041) * np.abs(np.sin(2 * np.pi * 8.5 * clock(0.34))) * shape(0.34, (0, 0.6), (0.06, 1), (0.34, 0))
    return mix(0.62, *layers, (0.08, 0.3, soft(flap, 0.01, 0.05)))


def caixa_abre():
    # "CRAC!": os pregos soltam, as quatro paredes batem no chão uma atrás da outra, o mico vai embora gritando e a fanfarra de feira: "tchã-rã-rã-RÃ!"
    layers = [(0, 0.9, soft(sweep(210, 660, 0.09, 13, 0.7), 0.002, 0.02)), (0, 0.9, thump(0.09, 900, 5200, 1050, 45)), (0.012, 0.6, wood(610, 0.1)), (0.03, 0.5, wood(540, 0.1))]
    for k, wait in enumerate(WALLS):
        at = wait + FALL
        layers += [(at, 0.62 - 0.05 * k, wood(248 + 26 * k, 0.17)), (at, 0.4, soft(sweep(128, 62, 0.13, 20), 0.002, 0.03))]
    eh = [(760, 260, 1.0), (1650, 330, 0.8), (3000, 600, 0.35)]
    ooh = [(420, 170, 1.0), (900, 240, 0.5), (2600, 500, 0.1)]
    for at, long, low, high, gain in ((0.05, 0.1, 520, 700, 0.42), (0.18, 0.1, 560, 760, 0.42), (0.31, 0.46, 700, 1120, 0.5)):
        cry = voice(long, [(0, low), (long * 0.35, high), (long, high * 0.72)], [(0, ooh), (long * 0.3, eh), (long, ooh)], air=0.16, seed=1052 + int(100 * at), tilt=0.5)
        layers.append((at, gain, soft(cry * shape(long, (0, 0.5), (0.03, 1), (long, 0.05)), 0.006, 0.05)))
    for at, note, long in ((0.36, 523.25, 0.2), (0.46, 659.25, 0.2), (0.56, 783.99, 0.2), (0.68, 1046.5, 0.9)):
        layers += [(at, 0.46, pluck(note, long, 4.5 if long > 0.5 else 11, 0.3)), (at, 0.24, pluck(note / 2, long, 5 if long > 0.5 else 12, 0.2))]
    layers += [(0.68, 0.3, pluck(1318.51, 0.8, 5)), (0.68, 0.26, pluck(1567.98, 0.8, 5))]
    layers += [(0.8 + 0.065 * k, 0.15, pluck(note, 0.4, 11, 0.05)) for k, note in enumerate((2637.02, 3135.96, 3951.07, 3135.96))]
    return mix(1.6, *layers)


def taca():
    # as taças que entraram: "tlim", e duas notas que sobem
    cup = body([(1567.98, 1, 6), (3139.0, 0.6, 8), (4712.0, 0.3, 12)], 0.65)
    return mix(0.95, (0, 0.6, cup), (0, 0.3, thump(0.02, 2500, 7500, 1060, 200)), (0.11, 0.5, pluck(1174.66, 0.35, 9)), (0.21, 0.6, pluck(1567.98, 0.6, 6)), (0.21, 0.35, cup))


SOUNDS = {
    "sobe": sobe, "dobra": dobra, "buzina": buzina, "gira": gira, "pula": pula, "cai": cai, "freia": freia, "passo": passo, "dispara": dispara,
    "corrente": corrente, "rodinha": rodinha, "rolima": rolima, "zumbido": zumbido, "jato": jato, "galope": galope, "caixa_cai": caixa_cai, "caixa_abre": caixa_abre, "taca": taca,
}
LOOPS = ("corrente", "rodinha", "rolima", "zumbido", "jato", "galope")
# arquivo -> chave do Config.Sounds
KEYS = {
    "sobe": "VeicSobe", "dobra": "VeicDobra", "buzina": "VeicBuzina", "gira": "VeicGira", "pula": "VeicPula", "cai": "VeicCai", "freia": "VeicFreia", "passo": "VeicPasso", "dispara": "VeicDispara",
    "corrente": "VeicCorrente", "rodinha": "VeicRodinha", "rolima": "VeicRolima", "zumbido": "VeicZumbido", "jato": "VeicJato", "galope": "VeicGalope", "caixa_cai": "VeicCaixaCai", "caixa_abre": "VeicCaixaAbre", "taca": "VeicTaca",
}
# LUFS: a cena toca uma vez; o que se repete andando fica mais baixo
LOUD = {
    "sobe": -20.0, "dobra": -20.0, "buzina": -22.0, "gira": -22.0, "pula": -23.0, "cai": -23.0, "freia": -23.0, "passo": -27.0, "dispara": -21.0,
    "corrente": -26.0, "rodinha": -26.0, "rolima": -26.0, "zumbido": -26.0, "jato": -26.0, "galope": -26.0, "caixa_cai": -18.0, "caixa_abre": -18.0, "taca": -20.0,
}


def tamed(x):
    """O estalo de um pedaço curto não pode mandar no volume do resto: dobra os picos com jeito (tanh) antes de medir."""
    top = 3.4 * np.sqrt(np.mean(x ** 2))
    return top * np.tanh(x / top)


def link(config, ids):
    """O texto do Config com os IDs do AssetIds no bloco dos veículos. Som sem ID enviado fica como está."""
    done = []
    for name, key in KEYS.items():
        found = re.search(rf'^\tsom_veiculos_{name} = "(rbxassetid://\d+)",$', ids, re.M)
        if found:
            config, n = re.subn(rf'(\b{key} = )"(?:rbxassetid://\d+)?"', rf'\1"{found.group(1)}"', config)
            if n != 1:
                raise SystemExit(f"a chave {key} não está uma vez só no Config")
            done.append(key)
    return config, done


def main(args):
    folder = os.path.join(HERE, "veiculos")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"veiculos_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    if args[:1] == ["--ligar"]:
        path = os.path.join(golpes.SHARED, "Config.luau")
        with open(path, encoding="utf-8") as f, open(os.path.join(golpes.SHARED, "AssetIds.luau"), encoding="utf-8") as g:
            text, done = link(f.read(), g.read())
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{len(done)} de {len(KEYS)} chaves com ID:", ", ".join(done))
        return
    os.makedirs(folder, exist_ok=True)
    for name in args or SOUNDS:
        x = SOUNDS[name]()
        x = (x if name in LOOPS else tamed(x))[:, None].astype(np.float32)
        x = make.pad_to(x, make.MIN_EFFECT)  # o volume só se mede a partir de 0,4 s: silêncio no fim
        x = x * 10 ** (make.gain_for(make.measure(x), LOUD[name], CEILING) / 20)
        path = os.path.join(folder, name + ".ogg")
        make.encode(x, path)
        after = make.measure(make.decode(path))
        print(f"{name}.ogg: {len(x) / RATE:.2f} s, {after['I']:.1f} LUFS (pedido {LOUD[name]:.0f}), pico {after['TP']:.1f} dBTP")


if __name__ == "__main__":
    main(sys.argv[1:])
