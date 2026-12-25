#!/usr/bin/env python3
"""
A imagem do gramado do Bairro Nobre (builder/labirinto.py, GRAMA): avenida/art/checker/gramado_nobre.png, 512 x 512, que repete sem emenda.

O gramado de gente rica: aparado em losangos de dois verdes claros, cada um com o rastro do cortador numa direção, uns fios de capim soltos e, bem
de vez em quando, uma margaridinha.

    python3 avenida/art/checker/gramado_nobre.py [pasta]
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE, UP = 512, 2  # o lado, e quantas vezes maior desenha antes de reduzir (as bordas saem lisas)
CLARO, ESCURO = (158, 222, 112), (136, 206, 96)
L = SIZE // 2  # a volta dos losangos: x + y e x - y de L em L


def tom(cor, k):
    return tuple(max(0, min(255, round(c * k))) for c in cor)


def gramado():
    n, cela = SIZE * UP, L * UP
    im = Image.new("RGB", (n, n))
    px = im.load()
    faixa, fio = cela // 8, 5 * UP
    for y in range(n):
        for x in range(n):
            a, b = x + y, x - y
            par = (a // cela + b // cela) % 2
            rastro = (a if par else b) // faixa % 2
            borda = min(a % cela, cela - a % cela, b % cela, cela - b % cela) < fio
            px[x, y] = tom(CLARO if par else ESCURO, 0.93 if borda else (1.018 if rastro else 0.985))
    d = ImageDraw.Draw(im)
    rng = random.Random(31)

    def repete(desenha, x, y):  # o que passa da beira volta do outro lado
        for dx in (-n, 0, n):
            for dy in (-n, 0, n):
                desenha(x + dx, y + dy)

    for k in range(150):  # os fios de capim, de três em três
        x, y, claro = rng.uniform(0, n), rng.uniform(0, n), k % 3 > 0

        def capim(cx, cy, t=rng.uniform(7, 11) * UP, cor=tom(CLARO, 1.07) if claro else tom(ESCURO, 0.88)):
            for giro in (-0.45, 0.0, 0.45):
                d.line((cx, cy, cx + t * math.sin(giro), cy - t * math.cos(giro)), fill=cor, width=2 * UP)
        repete(capim, x, y)
    for x, y in ((96, 150), (118, 171), (365, 60), (402, 392), (380, 414), (205, 330)):  # as margaridinhas

        def flor(cx, cy, r=4.2 * UP):
            for g in range(5):
                a = 2 * math.pi * g / 5
                qx, qy = cx + r * math.cos(a), cy + r * math.sin(a)
                d.ellipse((qx - r * 0.75, qy - r * 0.75, qx + r * 0.75, qy + r * 0.75), fill=(255, 252, 240))
            d.ellipse((cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7), fill=(255, 210, 70))
        repete(flor, x * UP, y * UP)
    return im.resize((SIZE, SIZE), Image.LANCZOS)


if __name__ == "__main__":
    pasta = sys.argv[1] if len(sys.argv) > 1 else HERE
    gramado().save(os.path.join(pasta, "gramado_nobre.png"), optimize=True)
    print(os.path.join(pasta, "gramado_nobre.png"))
