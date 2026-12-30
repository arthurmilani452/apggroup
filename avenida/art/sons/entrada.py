#!/usr/bin/env python3
"""
A música da abertura (a fuga que passa uma vez só, para quem entra pela primeira vez): art/sons/entrada/tema.ogg.

    python3 avenida/art/sons/entrada.py              # refaz, com a duração e o volume medidos
    python3 avenida/art/sons/entrada.py --pasta <p>  # copia para a pasta <p> com o nome de subir: entrada_tema.ogg
    python3 tools/roblox_assets.py upload <p> --creator group:869887016 --kind audio \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau    # a chave fica som_entrada_tema

O original (entrada/originais/tema.mp3, guardado como veio) foi gerado no Higgsfield (elevenlabs_music_v2_5, 25/12/2026), só instrumental:
big band de desenho animado, estalo de dedos, contrabaixo andando e metais. O dono ouviu três e escolheu esta (a número 2). Aqui ela só é
cortada para cair nos quadros da cena (CUTS), sem mudar nota nem velocidade:
  - a pancada da banda inteira (HIT, no original), depois só silêncio (no original dura 3,5 s; aqui, 2,4 s);
  - o contrabaixo e os dedos voltam (BACK) quando a cena corta para o caixa, e o último trompete soa até um pouco depois do fim.
A cena de hoje tem 9 s e toca o arquivo a partir do Config.Opening.Theme.From: a pancada cai no pulo por cima da câmera, a casca de banana é no
silêncio, e a música volta no caixa.
Volume: -18 LUFS no arquivo, como os efeitos do roubo; no jogo ela toca mais baixo que isso (Config.Opening.Theme.Volume).
Quem monta só mede; quem ouviu e aprovou foi o dono.
"""
import os
import re
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make  # noqa: E402

RATE = make.RATE
FOLDER = os.path.join(HERE, "entrada")
CONFIG = os.path.join(HERE, "..", "..", "src", "ReplicatedStorage", "Shared", "Config.luau")
HIT, BACK = 12.354, 15.898  # segundos do original: a pancada da banda, e o contrabaixo voltando depois do silêncio
LEAD = 0.03  # s: a nota começa a ser cortada um instante antes do ataque dela
RING = 1.55  # s: quanto o último acorde passa do fim da cena
JOIN, OUT = 0.012, 0.4  # s: a emenda (no silêncio) e o fim sumindo
TARGET, LIMIT = -18.0, -3.0  # LUFS e dBFS


CUTS = (11.35, 13.75, 16.85)  # os segundos do arquivo: a pancada, o contrabaixo voltando e o fim da cena


def cuts(config):
    """A cena curta (30/12/2026) usa o mesmo arquivo do meio para a frente (Config.Opening.Theme.From): o contrabaixo volta quando ela corta para
    o caixa e as duas acabam juntas. Devolve (o segundo da cena em que a música volta, o fim da cena), contando de Theme.From."""
    block = config.split("Config.Opening = {", 1)[1].split("\n}\n", 1)[0]
    start = float(re.search(r"Theme = \{[^}]*From = ([\d.]+)", block).group(1))
    at, home = start, None
    for name, seconds in re.findall(r'Id = "(\w+)", Time = ([\d.]+)', block):
        home = at if name == "caixa" else home
        at += float(seconds)
    return home, at


def fit(x, hole, home, end):
    """A música no tempo da cena: até a pancada, o silêncio do bueiro, e a volta no caixa."""
    n = make.seconds_to_samples
    first = x[n(HIT - hole): n(HIT + home - hole - LEAD)].copy()
    rest = x[n(BACK - LEAD):].copy()
    j = n(JOIN)
    ramp = np.linspace(0, 1, j)[:, None]
    first[:j] *= ramp
    first[-j:] *= ramp[::-1]
    rest[:j] *= ramp
    out = np.concatenate([first, rest])[: n(end + RING)]
    fade = n(OUT)
    out[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5
    return out


def render():
    x = fit(make.decode(os.path.join(FOLDER, "originais", "tema.mp3"), channels=2), *CUTS)
    # os picos da bateria passariam do teto: o limitador os segura já no ganho do alvo (como nos efeitos do make.py)
    x = make.limit(x * 10 ** ((TARGET - make.measure(x)["I"]) / 20), LIMIT)
    return x * 10 ** (make.gain_for(make.measure(x), TARGET) / 20)


def main(args):
    path = os.path.join(FOLDER, "tema.ogg")
    if args[:1] == ["--pasta"]:
        os.makedirs(args[1], exist_ok=True)
        shutil.copy(path, os.path.join(args[1], "entrada_tema.ogg"))
        print(f"1 som copiado para {args[1]}")
        return
    make.encode(render(), path)
    done = make.decode(path)
    got = make.measure(done)
    print(f"tema.ogg: {len(done) / RATE:.2f} s, {done.shape[1]} canais, {got['I']:.1f} LUFS, pico {got['TP']:.1f} dBTP, {os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
