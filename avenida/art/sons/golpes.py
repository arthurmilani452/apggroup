#!/usr/bin/env python3
"""
Os sons das pancadas, da fuga e da entrada do jogo, feitos por conta como os das telas (ui.py: senos, batidas e ruído filtrado; nenhum áudio de fora):
art/sons/golpes/<nome>.ogg.

    python3 avenida/art/sons/golpes.py              # todos, com a duração e o volume medido
    python3 avenida/art/sons/golpes.py soco bueiro  # só esses
    python3 avenida/art/sons/golpes.py --pasta <p>  # copia para a pasta <p> com os nomes de subir: golpe_<nome>.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # as chaves ficam som_golpe_<nome>
    python3 avenida/art/sons/golpes.py --ligar      # põe os IDs do AssetIds nas chaves vazias do Config.Sounds (KEYS)

Baixos de propósito (o dono reclamou de som alto): no máximo -24 LUFS e pico de -6 dBTP, contra -18 LUFS dos efeitos do roubo. Cada
material tem o seu timbre: carne é grave e abafada, borracha estala, madeira faz "toc" seco, ferro soa torto e pesado, alumínio canta
fino, espuma faz "pop". A transformação do cachorro da casa (fera_*) é um acontecimento, então vai até -18 (LOUD). Quem monta estes
sons só mede; quem ouve e aprova é o dono.
"""
import os
import re
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make  # noqa: E402
from ui import clock, mix, noise, pluck, soft  # noqa: E402

SHARED = os.path.join(HERE, "..", "..", "src", "ReplicatedStorage", "Shared")
RATE = make.RATE
TARGET = -24.0  # LUFS
CEILING = -6.0  # dBTP: um estalo curto e alto assusta mesmo com o volume médio baixo
LOUD = {"fera_croc": -20.5, "fera_sobe": -18.0, "fera_nasce": -20.0}  # LUFS dos que podem um pouco mais


def sweep(start, end, seconds, decay, curve=1.0):
    """Uma nota que escorrega de start a end (Hz) e some."""
    t = clock(seconds)
    note = start * (end / start) ** ((t / seconds) ** curve)
    return np.sin(2 * np.pi * np.cumsum(note) / RATE) * np.exp(-decay * t)


def body(parts, seconds):
    """Uma batida num material: as notas próprias dele, (Hz, força, quão depressa some)."""
    t = clock(seconds)
    return soft(sum(g * np.sin(2 * np.pi * f * t + i) * np.exp(-d * t) for i, (f, g, d) in enumerate(parts)), 0.0015, 0.02)


def thump(seconds, low, high, seed, decay):
    """O estalo do contato: ruído entre duas frequências que some depressa."""
    return soft(noise(seconds, low, high, seed) * np.exp(-decay * clock(seconds)), 0.001, 0.01)


def breath(seconds, bands, seed, peak=0.45):
    """Ar passando: as faixas de ruído entram uma depois da outra (o "vuuu" que sobe ou desce)."""
    t = clock(seconds) / seconds
    out = np.zeros(len(t))
    for i, (low, high) in enumerate(bands):
        middle = peak * 0.4 + (i / max(1, len(bands) - 1)) * peak * 1.2
        out += noise(seconds, low, high, seed + i) * np.exp(-((t - middle) / 0.16) ** 2)
    return soft(out, 0.01, 0.04)


# as pancadas ---------------------------------------------------------------

def soco():
    return mix(0.24, (0, 1.0, soft(sweep(165, 62, 0.2, 19), 0.002, 0.04)), (0, 0.55, thump(0.07, 180, 800, 1, 45)))


def chinelo():
    flap = soft(sweep(330, 210, 0.07, 45), 0.001, 0.01)
    return mix(0.2, (0, 1.0, thump(0.09, 900, 4200, 2, 60)), (0, 0.5, flap), (0.035, 0.35, thump(0.06, 700, 3000, 3, 70)))


def taco_madeira():
    return mix(0.24, (0, 1.0, body([(430, 1, 34), (985, 0.6, 52), (1710, 0.25, 75)], 0.2)), (0, 0.3, thump(0.03, 1200, 4500, 4, 120)), (0, 0.4, soft(sweep(140, 85, 0.12, 30), 0.002, 0.03)))


def pe_de_cabra():
    iron = body([(310, 0.55, 16), (742, 1, 9), (1217, 0.7, 11), (1983, 0.45, 15), (2871, 0.3, 21)], 0.5)
    return mix(0.52, (0, 0.8, iron), (0, 0.7, soft(sweep(130, 70, 0.14, 24), 0.002, 0.03)), (0, 0.3, thump(0.03, 1500, 5000, 5, 110)))


def estilingue():
    # a borracha solta e a pedrinha bate
    twang = soft(np.sin(2 * np.pi * 235 * clock(0.12) + 2.2 * np.sin(2 * np.pi * 31 * clock(0.12))) * np.exp(-26 * clock(0.12)), 0.002, 0.03)
    return mix(0.28, (0, 0.35, twang), (0.045, 1.0, body([(1580, 1, 60), (2840, 0.55, 85), (4100, 0.2, 110)], 0.12)), (0.045, 0.3, thump(0.03, 2000, 6500, 6, 120)))


def taco_aluminio():
    ping = body([(1190, 0.9, 8), (1196, 0.6, 9), (2965, 0.9, 11), (5180, 0.4, 17)], 0.55)
    return mix(0.58, (0, 0.9, ping), (0, 0.45, soft(sweep(210, 130, 0.09, 36), 0.002, 0.02)), (0, 0.2, thump(0.02, 3000, 8000, 7, 160)))


def pistola():
    # o dardo de espuma acerta: um "pop" oco
    return mix(0.2, (0, 1.0, soft(sweep(300, 760, 0.075, 26, 0.7), 0.002, 0.02)), (0.01, 0.3, thump(0.07, 500, 2200, 8, 55)))


def seguranca():
    # o cassetete de borracha: pesado e curto
    return mix(0.28, (0, 1.0, soft(sweep(120, 55, 0.22, 16), 0.002, 0.05)), (0, 0.55, body([(228, 1, 38), (515, 0.4, 60)], 0.14)), (0, 0.3, thump(0.05, 300, 1500, 9, 70)))


# o resto do combate e da invasão --------------------------------------------

def arremesso():
    return mix(0.34, (0, 1.0, breath(0.3, [(350, 900), (700, 1700), (1200, 2800)], 20)))


def tiro():
    # arma de brinquedo: "piu" macio e um sopro
    return mix(0.24, (0, 1.0, soft(sweep(1150, 380, 0.13, 15, 0.8), 0.002, 0.03)), (0, 0.35, thump(0.1, 800, 3000, 23, 32)))


def tonto():
    # passarinhos em volta da cabeça: três voltinhas que tremem
    def bird(note):
        t = clock(0.3)
        shake = note * (1 + 0.06 * np.sin(2 * np.pi * 11 * t)) * (1 + 0.12 * np.sin(np.pi * t / 0.3))
        return soft(np.sin(2 * np.pi * np.cumsum(shake) / RATE) * np.sin(np.pi * t / 0.3) ** 0.7, 0.01, 0.05)
    return mix(1.05, (0, 0.9, bird(1180)), (0.34, 0.8, bird(1330)), (0.68, 0.65, bird(1050)))


def decodificador():
    # teclas digitais procurando a senha, e o "achei" subindo
    def beep(note, seconds):
        t = clock(seconds)
        return soft((np.sin(2 * np.pi * note * t) + 0.22 * np.sin(6 * np.pi * note * t)) * np.exp(-6 * t), 0.003, 0.012)
    notes = [880, 1108.7, 932.3, 1244.5, 987.8, 1318.5]
    layers = [(k * 0.085, 0.6, beep(n, 0.055)) for k, n in enumerate(notes)]
    return mix(0.86, *layers, (0.56, 0.8, beep(1318.5, 0.09)), (0.65, 0.9, beep(1760, 0.18)))


def pistoes():
    # o ar comprimido solta, o pistão corre e encosta
    hiss = soft(noise(0.42, 1800, 7000, 30) * np.exp(-5 * clock(0.42)), 0.012, 0.08)
    run = soft(sweep(95, 170, 0.45, 1.5) + 0.35 * sweep(190, 340, 0.45, 1.5), 0.05, 0.05)
    stop = mix(0.25, (0, 1.0, soft(sweep(120, 62, 0.2, 18), 0.002, 0.04)), (0, 0.4, body([(410, 1, 28), (905, 0.5, 40)], 0.18)))
    return mix(0.95, (0, 0.5, hiss), (0.12, 0.45, run), (0.58, 1.0, stop), (0.6, 0.22, soft(noise(0.28, 1800, 6000, 31) * np.exp(-11 * clock(0.28)), 0.01, 0.06)))


# a fuga ----------------------------------------------------------------------

def fumaca():
    # "puf": o ar empurrado, grave, e o chiado macio da nuvem crescendo
    puff = soft(noise(0.32, 90, 520, 40) * np.exp(-10 * clock(0.32)), 0.006, 0.06)
    cloud = soft(noise(0.95, 500, 2600, 41) * np.exp(-3.2 * clock(0.95)), 0.05, 0.25)
    return mix(1.0, (0, 0.6, puff), (0, 0.7, soft(sweep(130, 58, 0.24, 14), 0.006, 0.05)), (0.03, 0.4, cloud))


def escorrega():
    # o apito descendo e o tombo
    slide = soft(sweep(1250, 330, 0.34, 1.2, 1.2) * np.sin(np.pi * np.linspace(0.08, 1, int(0.34 * RATE))) ** 0.6, 0.012, 0.03)
    fall = mix(0.24, (0, 1.0, soft(sweep(150, 68, 0.2, 18), 0.002, 0.04)), (0, 0.4, thump(0.07, 250, 1100, 42, 50)))
    return mix(0.64, (0, 0.55, slide), (0.37, 1.0, fall))


def skate():
    # as quatro rodinhas no chão, passando nas emendas da calçada
    t = clock(0.85)
    roll = soft(noise(0.85, 160, 1100, 43) * (0.55 + 0.45 * np.sin(2 * np.pi * 27 * t) ** 2) * np.sin(np.pi * (t / 0.85) ** 0.6), 0.03, 0.12)
    tick = body([(620, 1, 60), (1480, 0.6, 80)], 0.07)
    return mix(0.88, (0, 0.8, roll), (0.02, 0.8, tick), (0.09, 0.6, tick), (0.42, 0.35, tick), (0.49, 0.3, tick))


def esconde():
    # mexe (lixo ou folha), e a tampa encosta
    rustle = soft(noise(0.26, 1400, 5200, 44) * np.abs(np.sin(2 * np.pi * 13 * clock(0.26))) * np.exp(-4 * clock(0.26)), 0.01, 0.05)
    lid = mix(0.22, (0, 1.0, body([(265, 1, 26), (590, 0.45, 40)], 0.2)), (0, 0.35, thump(0.05, 400, 1800, 45, 70)))
    return mix(0.52, (0, 0.55, rustle), (0.24, 1.0, lid), (0.36, 0.3, lid))


def bueiro():
    # a tampa de ferro raspa e cai, e os pingos ecoam lá embaixo
    t = clock(0.34)
    scrape = soft(noise(0.34, 900, 3400, 46) * (0.6 + 0.4 * np.sin(2 * np.pi * 41 * t)) * np.sin(np.pi * t / 0.34), 0.03, 0.05)
    clank = body([(388, 1, 12), (871, 0.6, 15), (1522, 0.35, 21)], 0.35)

    def drop(note):
        return soft(sweep(note, note * 1.9, 0.09, 30, 0.6), 0.002, 0.02)
    layers = [(0, 0.4, scrape), (0.3, 0.6, clank)]
    for at, note in [(0.62, 620), (0.92, 480), (1.12, 760)]:
        layers += [(at + echo * 0.11, 0.75 * 0.42 ** echo, drop(note)) for echo in range(3)]
    return mix(1.6, *layers)


def escapou():
    # a musiquinha de vitória, curta e baixa
    notes = [(0, 523.25), (0.1, 659.25), (0.2, 783.99), (0.32, 1046.5)]
    shine = [(0.42 + k * 0.05, 0.16, pluck(n, 0.25, 14, 0.1)) for k, n in enumerate([1568.0, 2093.0, 2637.0])]
    return mix(0.95, *[(at, 0.75 if note < 1000 else 1.0, pluck(note, 0.5, 8 if note > 1000 else 13)) for at, note in notes], *shine)


# o vidro das vitrines -----------------------------------------------------------
# Vidro não tem corpo grave: é um estalo seco (ruído agudo que some logo) e muitos cacos que cantam fino, cada um na sua nota.

def shard(note, seed, seconds=0.16):
    """Um caco batendo no chão: três notas finas que não combinam entre si e o "tic" do contato."""
    ring = body([(note, 1, 26), (note * 1.47, 0.6, 34), (note * 2.09, 0.35, 46)], seconds)
    return mix(seconds, (0, 0.8, ring), (0, 0.25, thump(0.02, 3500, 9500, seed, 220)))


def rain(seconds, count, seed, start=0.0, low=2100, high=5200, fade=2.2):
    """Os cacos caindo: muitos juntos no começo e cada vez menos, mais finos e mais baixos."""
    rng = np.random.default_rng(seed)
    layers = []
    for i in range(count):
        at = start + (seconds - 0.18 - start) * rng.random() ** 1.9
        strength = (0.35 + 0.65 * rng.random()) * np.exp(-fade * (at - start) / seconds)
        layers.append((at, strength, shard(rng.uniform(low, high), seed + i, 0.1 + 0.08 * rng.random())))
    return layers


def vidro_trinca():
    # a pancada seca e a teia correndo: estalinhos cada vez mais juntos e finos
    snap = mix(0.12, (0, 1.0, thump(0.05, 1800, 9000, 60, 90)), (0, 0.5, body([(1740, 1, 60), (3110, 0.6, 80)], 0.1)))
    run = [(0.05 + 0.24 * (k / 11) ** 0.8, 0.5 * (1 - k / 14), thump(0.018, 2600 + 260 * k, 9800, 61 + k, 260)) for k in range(12)]
    return mix(0.5, (0, 0.9, snap), (0, 0.45, soft(sweep(210, 95, 0.1, 30), 0.002, 0.03)), *run, (0.3, 0.22, shard(3900, 80)))


def vidro_estouro():
    # o punho passa: o estalo largo, a folha inteira cedendo e a chuva de cacos
    burst = mix(0.4, (0, 1.0, soft(noise(0.38, 1500, 9500, 90) * np.exp(-13 * clock(0.38)), 0.001, 0.05)), (0, 0.5, soft(noise(0.22, 420, 1600, 91) * np.exp(-20 * clock(0.22)), 0.002, 0.04)))
    return mix(1.35, (0, 1.0, burst), (0, 0.6, soft(sweep(170, 60, 0.2, 18), 0.002, 0.04)), *[(at, 0.42 * g, x) for at, g, x in rain(1.3, 34, 92, 0.04)])


def vidro_corte():
    # o cortador riscando em volta: um chiado fino que treme e sobe um pouco (dura a volta; o jogo repete)
    t = clock(1.0)
    wheel = np.sin(2 * np.pi * np.cumsum(2450 + 330 * t + 60 * np.sin(2 * np.pi * 7 * t)) / RATE) * (0.55 + 0.45 * np.sin(2 * np.pi * 23 * t) ** 2)
    grit = noise(1.0, 3000, 8200, 130) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t) ** 2)
    return mix(1.02, (0, 0.28, soft(wheel, 0.06, 0.12)), (0, 0.7, soft(grit, 0.05, 0.12)))


def vidro_solta():
    # a rodela solta: o "poc" da ventosa e o vidro cantando limpo, sem quebrar
    pop = soft(sweep(260, 820, 0.07, 24, 0.7), 0.002, 0.02)
    ring = body([(1568, 1, 7), (2637, 0.55, 10), (4186, 0.25, 16)], 0.6)
    return mix(0.72, (0, 0.9, pop), (0, 0.3, thump(0.05, 600, 2600, 140, 60)), (0.03, 0.45, ring))


def apito():
    # o apito do guarda antes do bote: duas notas quase iguais brigando e a bolinha tremendo lá dentro, um "pri-PRIII"
    def blow(seconds, seed):
        t = clock(seconds)
        pea = 0.62 + 0.38 * np.sin(2 * np.pi * 34 * t)  # a bolinha
        up = 1 + 0.05 * np.exp(-t / 0.03) * -1  # o sopro pega de baixo
        tone = np.sin(2 * np.pi * np.cumsum(2350 * up) / RATE) + 0.7 * np.sin(2 * np.pi * np.cumsum(2560 * up) / RATE)
        air = noise(seconds, 2000, 6000, seed) * 0.35
        return soft((tone * pea + air) * (1 - 0.35 * t / seconds), 0.006, 0.04)

    return mix(0.45, (0, 0.8, blow(0.09, 150)), (0.12, 1.0, blow(0.3, 151)))


def coracao():
    # o "tum-tum" de quem está sendo perseguido: grave, mas com corpo em 120-200 Hz para o alto-falante do celular
    first = mix(0.2, (0, 1.0, sweep(150, 62, 0.16, 20, 0.6)), (0, 0.5, body([(128, 1, 26), (196, 0.45, 34)], 0.16)), (0, 0.12, thump(0.03, 120, 700, 160, 90)))
    return mix(0.56, (0, 1.0, first), (0.17, 0.72, first * 0.9))


# a entrada -------------------------------------------------------------------

def letra():
    # uma letra do letreiro acende: o relé faz "tlec", a lâmpada falha uma vez e o gás fica cantando baixinho até firmar
    t = clock(0.42)
    hum = (np.sin(2 * np.pi * 120 * t) + 0.55 * np.sin(2 * np.pi * 240 * t + 1) + 0.3 * np.sin(2 * np.pi * 360 * t + 2) + 0.12 * np.sin(2 * np.pi * 960 * t))
    lit = np.where(t < 0.06, 0.8, np.where(t < 0.15, 0.2, 1.0)) * np.exp(-6.5 * np.maximum(0, t - 0.15))  # as mesmas falhas do LoadingRules.Glow
    return mix(0.45, (0, 0.9, body([(1450, 1, 95), (2630, 0.6, 130), (420, 0.7, 70)], 0.09)), (0.004, 0.42, soft(hum * lit, 0.004, 0.08)), (0.15, 0.3, thump(0.05, 1800, 5200, 61, 70)))


def voo():
    # o voo da abertura, da frente do letreiro até a porta da Joalheria: o ar cresce com a velocidade, cada arco da avenida passa num "vup" e a
    # câmera freia no fim. Começa 0,5 s depois da cena; os segundos são os do quadro "letreiro" do Config.Opening
    seconds = 3.0
    t = clock(seconds)
    fast = np.interp(t, [0, 0.45, 0.8, 1.2, 2.3, 2.6, 3.0], [0, 0.1, 0.35, 0.8, 1.0, 0.75, 0.0])
    air = sum(noise(seconds, low, high, 70 + k) * gain * fast ** power for k, (low, high, gain, power) in enumerate([
        (90, 320, 0.9, 1.0), (260, 800, 0.7, 1.4), (700, 1900, 0.4, 2.2), (1700, 4200, 0.16, 3.2)]))

    def pass_by(at, strong):
        u = t - at
        note = 150 * 2 ** (-np.tanh(u / 0.07) * 0.5)  # o tom cai quando o arco fica para trás
        return strong * np.exp(-(u / 0.075) ** 2) * (0.8 * np.sin(2 * np.pi * np.cumsum(note) / RATE) + 0.9 * noise(seconds, 180, 1100, int(80 + at * 10)))
    return soft(air + sum(pass_by(at, strong) for at, strong in [(0.69, 1.0), (1.36, 0.7), (1.71, 0.7), (2.05, 0.7), (2.43, 0.7)]), 0.05, 0.25)


# os guardas da casa (Config.HomeGuards): o cachorro, a caixa em que ele chega e o voo do ladrão -------------------------

def voice(seconds, pitch, mouth, air=0.2, seed=90, tilt=0.8, rough=0.0):
    """Uma voz de bicho: as notas de cima de cada tom pesadas pela boca, que abre e fecha.

    pitch = [(s, Hz)]; mouth = [(s, [(Hz, largura, força)...])], tudo ligado em linha reta; air = quanto é sopro; rough = quanto o tom treme (rosnado)."""
    t = clock(seconds)
    f0 = np.interp(t, [a for a, _ in pitch], [b for _, b in pitch])
    if rough:
        f0 = f0 * (1 + rough * np.interp(t, np.arange(0, seconds + 0.02, 0.012), np.random.default_rng(seed).standard_normal(int(seconds / 0.012) + 3)[: len(np.arange(0, seconds + 0.02, 0.012))]))
    phase = 2 * np.pi * np.cumsum(f0) / RATE
    at = [a for a, _ in mouth]
    peaks = [[np.interp(t, at, [m[k][j] for _, m in mouth]) for j in range(3)] for k in range(len(mouth[0][1]))]

    def open_at(f):
        return 0.03 + sum(g * np.exp(-((f - c) / w) ** 2) for c, w, g in peaks)
    out = sum(np.sin(k * phase + k * k * 0.7) * open_at(k * f0) / k ** tilt * (k * f0 < 9000) for k in range(1, 34))
    if air:
        blow = noise(seconds, 250, 5200, seed + 1)
        slow = np.abs(open_at(peaks[0][0])) + 0.2
        out = out / np.max(np.abs(out)) + air * blow * slow / np.max(slow)
    return out / np.max(np.abs(out))


def latido():
    # "au!": a boca abre no "a" e fecha no "u", o tom sobe e despenca
    seconds = 0.26
    t = clock(seconds)
    bark = voice(seconds, [(0, 210), (0.035, 392), (0.1, 350), (0.26, 165)],
                 [(0, [(520, 220, 0.7), (1100, 300, 0.4), (2600, 600, 0.15)]), (0.05, [(880, 260, 1.0), (1420, 340, 0.8), (2900, 700, 0.3)]), (0.26, [(420, 180, 0.8), (820, 240, 0.25), (2300, 500, 0.04)])],
                 air=0.34, seed=91, tilt=0.55)
    shape = np.interp(t, [0, 0.014, 0.075, 0.16, 0.26], [0, 1.0, 0.85, 0.3, 0])
    return mix(0.3, (0, 1.0, soft(bark * shape, 0.003, 0.03)), (0, 0.3, thump(0.05, 600, 2400, 92, 60)))


def rosnado():
    # "rrrr": bem grave, tremido e com a garganta raspando; cresce e para de repente
    seconds = 1.0
    t = clock(seconds)
    growl = voice(seconds, [(0, 84), (0.4, 96), (0.85, 112), (1.0, 92)], [(0, [(330, 170, 1.0), (760, 240, 0.45), (1900, 500, 0.1)]), (0.8, [(430, 200, 1.0), (980, 280, 0.7), (2300, 600, 0.22)]), (1.0, [(360, 180, 0.9), (800, 240, 0.4), (2000, 500, 0.1)])],
                  air=0.4, seed=93, tilt=0.3, rough=0.05)
    roll = 0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 1], [24, 31])) / RATE)
    return mix(1.02, (0, 1.0, soft(growl * roll * np.interp(t, [0, 0.05, 0.75, 1.0], [0.4, 0.62, 1.0, 0]), 0.012, 0.1)))


def mordida():
    # os dentes fecham na calça ("nhac") e o pano rasga
    tear = noise(0.26, 1300, 5200, 95) * (0.45 + 0.55 * np.abs(np.sin(2 * np.pi * 62 * clock(0.26)))) * np.exp(-9 * clock(0.26))
    return mix(0.42, (0, 1.0, body([(690, 1, 60), (1530, 0.7, 80), (2720, 0.4, 110)], 0.1)), (0, 0.5, soft(sweep(190, 95, 0.1, 28), 0.002, 0.03)), (0.012, 0.35, thump(0.04, 1400, 5200, 94, 90)), (0.055, 0.5, soft(tear, 0.006, 0.06)))


def choro():
    # "caim... hiiim": fininho, sobe, treme e desce
    seconds = 0.62
    t = clock(seconds)
    note = np.interp(t, [0, 0.07, 0.24, 0.62], [640, 1080, 900, 470]) * (1 + 0.022 * np.sin(2 * np.pi * 9 * t))
    phase = 2 * np.pi * np.cumsum(note) / RATE
    cry = (np.sin(phase) + 0.32 * np.sin(2 * phase + 1) + 0.12 * np.sin(3 * phase + 2)) * np.interp(t, [0, 0.03, 0.14, 0.3, 0.62], [0, 1.0, 0.7, 0.75, 0])
    return mix(0.66, (0, 1.0, soft(cry, 0.008, 0.08)), (0, 0.12, soft(noise(seconds, 900, 3200, 96) * np.exp(-4 * t), 0.01, 0.1)))


def ofegante():
    # "hã, hã, hã": a língua de fora; o ar sai mais grave do que entra
    layers = []
    for k in range(6):
        out = k % 2 == 0
        puff = noise(0.13, *((380, 1500) if out else (900, 2900)), 97 + k) * np.sin(np.pi * clock(0.13) / 0.13) ** 1.4
        layers.append((k * 0.155, (0.95 if out else 0.55) * (1 - 0.06 * k), soft(puff, 0.008, 0.02)))
    return mix(1.0, *layers)


def caixa_cai():
    # a caixa de papelão bate no gramado: um "tum" oco, e as abas ainda batem uma vez
    return mix(0.5, (0, 1.0, soft(sweep(132, 58, 0.26, 13), 0.002, 0.05)), (0, 0.6, body([(196, 1, 26), (355, 0.6, 34), (640, 0.25, 48)], 0.22)), (0, 0.4, thump(0.09, 250, 1500, 105, 40)),
               (0.15, 0.3, body([(260, 1, 40), (520, 0.5, 55)], 0.12)), (0.15, 0.2, thump(0.06, 500, 2200, 106, 60)))


def caixa_bate():
    # uma patada por dentro da caixa: "toc" de papelão, abafado
    return mix(0.24, (0, 1.0, body([(238, 1, 36), (415, 0.7, 44), (790, 0.22, 60)], 0.18)), (0, 0.45, thump(0.05, 300, 1700, 107, 62)), (0, 0.35, soft(sweep(170, 96, 0.1, 30), 0.002, 0.03)))


def caixa_abre():
    # as abas pulam ("pop!") e três sininhos: o presente
    flap = noise(0.2, 500, 2600, 108) * np.exp(-12 * clock(0.2))
    return mix(0.95, (0, 0.9, soft(sweep(230, 640, 0.08, 20, 0.7), 0.002, 0.02)), (0.01, 0.45, soft(flap, 0.004, 0.05)), (0.1, 0.38, pluck(783.99, 0.4, 9)), (0.19, 0.4, pluck(987.77, 0.4, 9)), (0.28, 0.46, pluck(1318.51, 0.6, 6.5)))


def apito_voo():
    # o ladrão voando: o apito de êmbolo dos desenhos, sobe até o alto do voo e cai com ele (0,12 s depois da porta até a batida na calçada)
    seconds = 0.88
    t = clock(seconds)
    note = np.interp(t, [0, 0.12, 0.42, 0.6, 0.88], [560, 760, 1480, 1240, 330]) * (1 + 0.012 * np.sin(2 * np.pi * 7.5 * t))
    phase = 2 * np.pi * np.cumsum(note) / RATE
    tone = np.sin(phase) + 0.16 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase + 1)
    blow = noise(seconds, 1200, 4200, 109)
    return mix(0.9, (0, 1.0, soft(tone * np.interp(t, [0, 0.05, 0.45, 0.8, 0.88], [0.5, 0.9, 1.0, 0.75, 0]), 0.012, 0.04)), (0, 0.07, soft(blow, 0.02, 0.06)))


def maos():
    # o segurança limpando as mãos: esfrega, esfrega, e uma palminha no fim (as horas são as do KeeperActs.Dust)
    rubs = [(k * np.pi / 24, 0.55 - 0.03 * k, soft(noise(0.12, *((900, 3000) if k % 2 else (1200, 3800)), 110 + k) * np.sin(np.pi * clock(0.12) / 0.12) ** 1.3, 0.006, 0.02)) for k in range(4)]
    return mix(0.66, *rubs, (0.5, 0.9, mix(0.12, (0, 1.0, thump(0.08, 700, 2600, 116, 62)), (0, 0.5, soft(sweep(300, 190, 0.06, 40), 0.002, 0.01)))))


# o visual raro do cachorro (Shared/DogChange; as horas são as de lá): a mordida no biscoito de ouro, o giro e o clarão -------

def crumble(seconds, grains, seed, low, high):
    """Biscoito quebrando: muitos estalinhos secos, juntos no começo e cada vez mais raros, cada um na sua altura."""
    rng = np.random.default_rng(seed)
    layers = []
    for i in range(grains):
        at, note = 0.85 * seconds * rng.random() ** 2.2, rng.uniform(low, high)
        layers.append((at, (0.4 + 0.6 * rng.random()) * np.exp(-2.5 * at / seconds), thump(0.022, note * 0.6, note * 1.7, seed + i, 230)))
    return mix(seconds, *layers)


def full(x, drive):
    """Mais cheio sem pico mais alto: o que é forte encosta no teto (como uma fita saturada), o que é fraco aparece."""
    return np.tanh(drive * x / np.max(np.abs(x)))


def string(note, seconds, decay=3.2):
    """Uma corda de cavaquinho: os harmônicos de quem é beliscado perto da ponta; os de cima somem primeiro."""
    t = clock(seconds)
    return soft(sum(np.sin(np.pi * k * 0.17) / k ** 0.75 * np.sin(2 * np.pi * note * k * (1 + 0.00012 * k * k) * t) * np.exp(-decay * (1 + 0.42 * k) * t) for k in range(1, 11)), 0.0015, 0.05)


def strum(notes, seconds, gap=0.013, decay=3.2):
    """A palheta passa nas cordas, da mais grave para a mais aguda."""
    return mix(seconds, *[(i * gap, 1.0 - 0.06 * i, string(n, seconds - i * gap, decay)) for i, n in enumerate(notes)])


def fera_croc():
    # "CROC!": os dentes no biscoito inteiro; 0,57 s depois ele joga para dentro e mastiga depressa, de boca fechada; e engole ("glup")
    bone = body([(540, 1, 40), (1210, 0.6, 60), (2180, 0.3, 80)], 0.14)
    bite = mix(0.3, (0, 1.0, full(crumble(0.27, 44, 300, 900, 4200), 3)), (0, 0.5, bone), (0, 0.7, soft(sweep(180, 82, 0.13, 20), 0.002, 0.03)))

    def chew(k):
        return full(mix(0.115, (0, 1.0, full(crumble(0.11, 18, 340 + 20 * k, 480, 2100), 3)), (0, 0.5, soft(sweep(165, 98, 0.07, 32), 0.002, 0.02))), 2.4)
    gulp = mix(0.2, (0, 0.8, soft(sweep(330, 128, 0.085, 5, 0.7), 0.004, 0.02)), (0.07, 1.0, soft(sweep(150, 460, 0.075, 9, 1.3), 0.012, 0.02)))
    layers = [(0, 1.0, full(bite, 3.2)), *[(0.57 + 0.115 * k, 0.55 - 0.05 * k, chew(k)) for k in range(4)], (0.985, 0.42, gulp)]
    return soft(full(mix(1.22, *layers), 1.3), 0.0005, 0.02)


def fera_sobe():
    # o giro que acelera: uma cuíca, "u-í, uí, uí, uiuiuí", com um "uí" e um "vup" a cada meia volta dele (as 4,25 voltas em u ** 2,4 do DogChange)
    seconds = 1.05
    t = clock(seconds)
    u = t / seconds
    half = 8.5 * u ** 2.4  # meias voltas
    beat = 0.5 - 0.5 * np.cos(2 * np.pi * half)
    note = 196 * 2 ** (1.45 * u) * 2 ** (0.62 * beat)
    phase = 2 * np.pi * np.cumsum(note) / RATE
    skin = np.sin(phase) + 0.42 * np.sin(2 * phase + 0.6) + 0.3 * np.sin(3 * phase + 1.1) + 0.16 * np.sin(4 * phase) + 0.1 * np.sin(5 * phase + 0.4)
    squeak = skin * (0.3 + 0.7 * beat ** 0.8) * (0.5 + 0.5 * u)
    bands = [(260, 900), (500, 1700), (900, 3000), (1500, 4800)]
    air = sum(noise(seconds, low, high, 360 + k) * np.clip(1 - np.abs(u * 2.4 - k * 0.8) / 1.1, 0, 1) for k, (low, high) in enumerate(bands))
    return mix(seconds + 0.01, (0, 0.8, soft(squeak, 0.03, 0.03)), (0, 0.55, soft(air * beat ** 1.5 * (0.35 + 0.65 * u), 0.03, 0.03)))


def fera_nasce():
    # o clarão ("fuá", macio) e o acorde: um cavaquinho em sol maior, as platinelas de um pandeiro e quatro brilhinhos que sobem
    boom = soft(sweep(168, 52, 0.42, 8), 0.004, 0.1)
    light = soft(noise(0.7, 900, 6000, 380) * np.exp(-8.5 * clock(0.7)), 0.008, 0.2)
    t = clock(0.75)
    jingle = soft(noise(0.75, 5200, 11000, 381) * (0.35 + 0.65 * np.sin(2 * np.pi * 13 * t) ** 2) * np.exp(-5.2 * t), 0.004, 0.2)
    shine = [(0.2 + 0.075 * k, 0.2 - 0.02 * k, pluck(n, 0.7, 7.5, 0.06)) for k, n in enumerate([1567.98, 1975.53, 2349.32, 3135.96])]
    chord = strum([391.995, 493.883, 587.33, 783.991, 987.767], 1.6)
    return soft(full(mix(1.65, (0, 0.6, boom), (0, 0.4, light), (0.01, 0.62, chord), (0.05, 0.2, jingle), *shine), 1.9), 0.0005, 0.05)


SOUNDS = {
    "soco": soco, "chinelo": chinelo, "taco_madeira": taco_madeira, "pe_de_cabra": pe_de_cabra, "estilingue": estilingue,
    "taco_aluminio": taco_aluminio, "pistola": pistola, "seguranca": seguranca, "arremesso": arremesso, "tiro": tiro, "tonto": tonto,
    "decodificador": decodificador, "pistoes": pistoes, "fumaca": fumaca, "escorrega": escorrega, "skate": skate, "esconde": esconde,
    "bueiro": bueiro, "escapou": escapou, "apito": apito, "coracao": coracao,
    "vidro_trinca": vidro_trinca, "vidro_estouro": vidro_estouro, "vidro_corte": vidro_corte, "vidro_solta": vidro_solta,
    "letra": letra, "voo": voo,
    "latido": latido, "rosnado": rosnado, "mordida": mordida, "choro": choro, "ofegante": ofegante, "caixa_cai": caixa_cai, "caixa_bate": caixa_bate,
    "caixa_abre": caixa_abre, "apito_voo": apito_voo, "maos": maos, "fera_croc": fera_croc, "fera_sobe": fera_sobe, "fera_nasce": fera_nasce,
}
# arquivo -> chave do Config.Sounds
KEYS = {
    "soco": "Hit_Soco", "chinelo": "Hit_Chinelo", "taco_madeira": "Hit_TacoMadeira", "pe_de_cabra": "Hit_PeDeCabra", "estilingue": "Hit_Estilingue",
    "taco_aluminio": "Hit_TacoAluminio", "pistola": "Hit_Pistola", "seguranca": "Hit_Guard", "arremesso": "Throw", "tiro": "Tracer", "tonto": "Dizzy",
    "decodificador": "Decoder", "pistoes": "Pistons", "fumaca": "Smoke", "escorrega": "Slip", "skate": "Skate", "esconde": "HideIn",
    "bueiro": "SewerIn", "escapou": "Escaped", "apito": "Whistle", "coracao": "Heart",
    "vidro_trinca": "Glass_Crack", "vidro_estouro": "Glass_Break", "vidro_corte": "Glass_Cut", "vidro_solta": "Glass_Pop",
    "letra": "Letter", "voo": "Flight",
    "latido": "DogBark", "rosnado": "DogGrowl", "mordida": "DogBite", "choro": "DogWhine", "ofegante": "DogPant", "caixa_cai": "DogBox",
    "caixa_bate": "DogKnock", "caixa_abre": "DogOpen", "apito_voo": "TossFly", "maos": "TossDust", "fera_croc": "FeraCroc", "fera_sobe": "FeraSobe", "fera_nasce": "FeraNasce",
}


def link(config, ids, keys=KEYS, prefix="som_golpe_"):
    """O texto do Config com os IDs do AssetIds nas chaves de `keys`. Chave sem ID enviado fica como está."""
    start = config.index("Config.Sounds = {")
    end = config.index("\n}", start)
    block, done = config[start:end], []
    for name, key in keys.items():
        found = re.search(rf'^\t{prefix}{name} = "(rbxassetid://\d+)",$', ids, re.M)
        if found:
            block, n = re.subn(rf'(\b{key} = )"[^"]*"', rf'\1"{found.group(1)}"', block)
            if n != 1:
                raise SystemExit(f"a chave {key} do Config.Sounds não está uma vez só")
            done.append(key)
    return config[:start] + block + config[end:], done


def main(args):
    folder = os.path.join(HERE, "golpes")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        for name in SOUNDS:
            shutil.copy(os.path.join(folder, name + ".ogg"), os.path.join(args[1], f"golpe_{name}.ogg"))
        print(f"{len(SOUNDS)} sons copiados para {args[1]}")
        return
    if args[:1] == ["--ligar"]:
        path = os.path.join(SHARED, "Config.luau")
        with open(path, encoding="utf-8") as f, open(os.path.join(SHARED, "AssetIds.luau"), encoding="utf-8") as g:
            text, done = link(f.read(), g.read())
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"{len(done)} de {len(KEYS)} chaves com ID:", ", ".join(done))
        return
    os.makedirs(folder, exist_ok=True)
    for name in args or SOUNDS:
        x = SOUNDS[name]()[:, None].astype(np.float32)
        x = make.pad_to(x, make.MIN_EFFECT)  # o volume só se mede a partir de 0,4 s: silêncio no fim
        target = LOUD.get(name, TARGET)
        x = x * 10 ** (make.gain_for(make.measure(x), target, CEILING) / 20)
        path = os.path.join(folder, name + ".ogg")
        make.encode(x, path)
        after = make.measure(make.decode(path))
        if after["I"] > target + 0.8:  # som muito curto: a medida muda com o silêncio do fim, então abaixa e grava de novo
            x = x * 10 ** ((target - after["I"]) / 20)
            make.encode(x, path)
            after = make.measure(make.decode(path))
        if name in LOUD and after["TP"] > CEILING:  # o Vorbis subiu o pico: abaixa o que passou
            make.encode(x * 10 ** ((CEILING - after["TP"]) / 20), path)
            after = make.measure(make.decode(path))
        print(f"{name}.ogg: {len(x) / RATE:.2f} s, {after['I']:.1f} LUFS, pico {after['TP']:.1f} dBTP")


if __name__ == "__main__":
    main(sys.argv[1:])
