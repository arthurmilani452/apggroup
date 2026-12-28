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

Volume: -18 LUFS como os outros efeitos (LOUD). O voo anda junto com a coroa (Config.CrownLook: ela se agacha por CROUCH segundos e pousa em LANDS), as patas do
gatinho com a corrida dele (GALOPE, CORRE), a corda com o tempo de segurar o botão (SEGURA) e as asas do tênis com o ShoeActs (DECOLA, ENCOSTA, BATIDAS). Quem monta estes sons só mede; quem ouve e aprova é o dono.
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
LOUD = {  # LUFS
    "coroa_voa": -18.0, "coroa_pousa": -18.0,
    "gato_mia": -18.0, "gato_morde": -18.0, "gato_corda": -18.0, "gato_solta": -18.0, "gato_corre": -18.0, "gato_chega": -18.0,
    "tenis_voa": -18.0, "tenis_pousa": -18.0,
}
CEILING = -3.0  # dBTP
CROUCH, LANDS = 0.24, 2.58  # s do voo da coroa: pula do telhado, e encosta no outro (Config.Crown.Fly menos o Settle)
GALOPE, CORRE = 4.6 / 17.0, 1.40  # s de cada galope do gatinho (Config.TapLook.Escape: Stride / Run) e da corrida até o bueiro (TapActs.EscapeBeats)
SEGURA = 1.0  # s segurando o botão ARRANCAR (Config.Tap.CutHold)
DECOLA, ENCOSTA, BATIDAS = 0.22, 2.5, 5.5  # o tênis (ShoeActs): sai da esteira, encosta na outra (s), e quantas vezes por segundo bate as asas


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


# o gatinho mecânico da máquina de dinheiro: lata fina, mola e corda ------------------------------------------------------------------------------

def latinha(nota, segundos=0.09, forca=1.0):
    """Uma pancadinha em lata de brinquedo: o "tec" com as duas notas tortas da folha de metal."""
    return forca * body([(nota, 1.0, 62), (nota * 1.83, 0.55, 78), (nota * 2.71, 0.3, 95), (nota * 0.31, 0.5, 48)], segundos)


def aperta(x, quanto):
    """Segura as pontas mais altas (a batida seca) sem cortar: o som inteiro pode ficar mais alto sem estourar."""
    x = x / np.max(np.abs(x))
    return np.tanh(quanto * x) / np.tanh(quanto)


def gato_mia():
    # "miii-aaa-u!": um miado de verdade (as vogais i, a, u) saindo de uma latinha, com a voz tremendo de corda
    segundos = 0.68
    t = clock(segundos)
    k = t / segundos
    nota = np.interp(k, [0, 0.16, 0.42, 1], [500, 690, 735, 415]) * (1 + 0.018 * np.sin(2 * np.pi * 23 * t))
    fase = 2 * np.pi * np.cumsum(nota) / RATE
    # onde a boca reforça a voz (Hz) em cada pedaço do miado: fechada, aberta, fechando
    boca = [(np.interp(k, [0, 0.2, 0.48, 1], [320, 480, 980, 380]), 150, 1.0), (np.interp(k, [0, 0.2, 0.48, 1], [2500, 2300, 1550, 820]), 260, 0.75),
            (np.full(len(t), 3400.0), 420, 0.3)]
    voz = np.zeros(len(t))
    for n in range(1, 15):
        reforco = sum(g / (1 + ((n * nota - f) / largo) ** 2) for f, largo, g in boca)
        voz += reforco * np.sin(n * fase + 0.4 * n) / n ** 0.35
    voz *= np.interp(k, [0, 0.07, 0.45, 0.8, 1], [0, 0.75, 1, 0.7, 0])
    lata = np.sin(2 * np.pi * 1870 * t) * voz * 0.22  # a latinha vibra junto: o som de brinquedo
    return mix(segundos + 0.03, (0, 0.6, soft(voz + lata, 0.01, 0.06)), (0, 0.12, latinha(1500)), (segundos - 0.07, 0.16, latinha(1180)))


def gato_morde():
    # "clac-tzzz!": os dois dentes de tomada fecham no metal, e a luz passa por eles
    t = clock(0.34)
    luz = np.sign(np.sin(2 * np.pi * 120 * t)) * golpes.noise(0.34, 1800, 6200, 61) * np.exp(-9 * t)
    estala = sum(np.where(np.abs(t - at) < 0.006, 1.0, 0.0) for at in (0.03, 0.085, 0.16, 0.21)) * golpes.noise(0.34, 3000, 9000, 62)
    return aperta(mix(0.46, (0, 0.9, latinha(1240, 0.1)), (0.045, 1.0, latinha(1510, 0.12)), (0.045, 0.7, body([(180, 1.0, 38), (270, 0.5, 44)], 0.12)),
               (0.075, 0.5, soft(luz, 0.004, 0.08)), (0.075, 0.45, soft(estala, 0.001, 0.03))), 2.6)


def gato_corda():
    # "trec-trec-trectrectrec": alguém puxa o fio e a mola lá dentro vai esticando, um dente por vez, cada vez mais perto de soltar (1 s, o de segurar)
    camadas, at = [], 0.0
    while at < SEGURA - 0.02:
        k = at / (SEGURA - 0.02)
        camadas.append((at, 0.5 + 0.4 * k, latinha(900 + 780 * k, 0.05)))
        at += 0.105 - 0.062 * k
    estica = soft(sweep(210, 540, SEGURA, 0.0, 1.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 19 * clock(SEGURA))), 0.12, 0.03)
    return aperta(mix(SEGURA + 0.06, *camadas, (0, 0.2, estica)), 1.7)


def gato_solta():
    # "tzap! boióióing-clac": a faísca do fio arrancado, a mola que o joga para fora da caixinha, e a portinha batendo na parede
    t = clock(0.62)
    balanca = 330 + 170 * np.exp(-3.4 * t) * np.sin(2 * np.pi * (15 - 6 * t) * t)
    mola = np.sin(2 * np.pi * np.cumsum(balanca) / RATE) + 0.4 * np.sin(4 * np.pi * np.cumsum(balanca) / RATE + 0.6)
    return aperta(mix(0.78, (0, 0.8, thump(0.09, 2600, 9000, 71, 42)), (0.02, 0.45, thump(0.05, 5200, 11000, 72, 60)), (0.05, 0.62, soft(mola * np.exp(-4.6 * t), 0.004, 0.1)),
               (0.05, 0.3, soft(sweep(240, 900, 0.16, 8), 0.004, 0.05)), (0.33, 0.55, latinha(760, 0.12)), (0.42, 0.25, latinha(940, 0.1))), 1.4)


def gato_corre():
    # "tictac-tictac-tictac... fiu!": as patinhas de lata a galope, a chave das costas chacoalhando, e o assobio do mergulho no bueiro
    camadas = []
    for n in range(6):
        for i, quando in enumerate((0.0, 0.055, 0.135, 0.185)):
            nota = (1320, 1450, 1080, 1190)[i] * (1 + 0.012 * ((n * 7 + i * 3) % 5 - 2))
            at = n * GALOPE + quando
            if at < CORRE - 0.02:
                camadas.append((at, 0.62 if i % 2 == 0 else 0.42, latinha(nota, 0.07)))
    t = clock(1.4)
    chave = golpes.noise(1.4, 3800, 7600, 81) * np.maximum(0, np.sin(2 * np.pi * 14.8 * t)) ** 6
    camadas += [(0, 0.12, soft(chave, 0.05, 0.1)), (CORRE, 0.5, soft(sweep(620, 1650, 0.2, 6), 0.01, 0.06)), (CORRE + 0.16, 0.42, soft(sweep(1500, 420, 0.26, 7), 0.01, 0.1))]
    return aperta(mix(CORRE + 0.46, *camadas), 1.6)


def gato_chega():
    # "tlin-lin!": a primeira notinha cai no cofre do ladrão
    moeda = [(0.0, 0.7, 2349.3, 9.0), (0.07, 0.62, 2637.0, 7.5), (0.075, 0.25, 3520.0, 10.0)]
    return mix(0.62, (0, 0.35, latinha(2100, 0.05)), (0.07, 0.3, latinha(2450, 0.05)), *[(at, forca, sino(nota, 0.5, some, 0.5)) for at, forca, nota, some in moeda])


# o tênis de ouro: pano, pena e um sininho pequeno, mais leve que a coroa ------------------------------------------------------------------------------

def tenis_voa():
    # "fuf-fuf-fuf-vuuu": as asinhas batendo o caminho todo, o vento por baixo e quatro sininhos subindo na saída
    voo = ENCOSTA - DECOLA
    camadas = [
        (DECOLA - 0.04, 0.42, soft(sweep(260, 780, 0.26, 8), 0.004, 0.08)),
        (DECOLA, 0.42, soft(breath(voo, [(380, 1000), (900, 2300), (700, 1900), (320, 900)], 61), 0.12, 0.3)),
    ]
    for k in range(int(ENCOSTA * BATIDAS)):  # cada batida: um sopro curto de pena, mais forte na saída e na chegada
        at = k / BATIDAS
        perto = max(0.0, 1 - min(at, ENCOSTA - at) / 0.9)
        camadas.append((at, 0.34 + 0.4 * perto, soft(breath(0.105, [(260, 900), (700, 2100), (300, 1000)], 70 + k), 0.02, 0.05)))
    camadas += [(DECOLA + 0.09 * k, 0.24, sino(PENTA[3 + k], 0.4, 9)) for k in range(4)]
    return mix(ENCOSTA + 0.12, *camadas)


def tenis_pousa():
    # "fof-nhic-plim": a sola fofa, o chiadinho da borracha e duas notas
    camadas = [
        (0, 0.85, body([(128, 1.0, 22), (190, 0.6, 28), (280, 0.25, 36)], 0.22)),
        (0, 0.34, thump(0.1, 300, 1300, 63, 40)),
        (0.07, 0.2, soft(sweep(1250, 1900, 0.075, 5), 0.008, 0.03)),
        (0.1, 0.42, sino(1568.0, 0.7, 5.5)), (0.19, 0.38, sino(2349.3, 0.7, 6)),
    ]
    return aperta(mix(0.9, *camadas), 1.6)


SOUNDS = {
    "coroa_voa": coroa_voa, "coroa_pousa": coroa_pousa,
    "gato_mia": gato_mia, "gato_morde": gato_morde, "gato_corda": gato_corda, "gato_solta": gato_solta, "gato_corre": gato_corre, "gato_chega": gato_chega,
    "tenis_voa": tenis_voa, "tenis_pousa": tenis_pousa,
}
# arquivo -> chave do Config.Sounds
KEYS = {
    "coroa_voa": "CrownFly", "coroa_pousa": "CrownLand",
    "gato_mia": "TapMeow", "gato_morde": "TapBite", "gato_corda": "TapWind", "gato_solta": "TapCut", "gato_corre": "TapRun", "gato_chega": "TapArrive",
    "tenis_voa": "ShoeFly", "tenis_pousa": "ShoeLand",
}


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
