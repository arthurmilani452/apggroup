#!/usr/bin/env python3
"""
Gera a imagem da espuma do mar (fase 3, Task 31): avenida/art/checker/espuma.png, 256 x 64, branca com transparência (RGBA).

A faixa Espuma do gerador (world.sea_life, medidas em beach.FOAM) fica na linha da água da Praia, invisível, com esta imagem
numa Texture na face de cima: repete a cada FOAM["tile"] studs ao longo da praia (a largura da imagem) e uma vez na largura
da faixa (a altura da imagem). O desenho: no meio, a renda branca da espuma (uma faixa de bordas onduladas, com furinhos),
e bolhas em volta (algumas só o contorno), cada vez mais raras para as duas bordas, que ficam transparentes. É quase
simétrico de cima para baixo (não depende de para que lado o Roblox vira a imagem na face de cima) e repete sem emenda
dos lados (as ondas da renda têm um número inteiro de voltas na largura e as bolhas que passam da borda voltam do outro
lado). Desenhado 4 vezes maior e reduzido (bordas lisas). Sorteio fixo: sai sempre igual.

    python3 avenida/art/checker/espuma.py
"""
import math
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "espuma"  # o nome da imagem no Shared/AssetIds (beach.FOAM["image"])
WIDTH, HEIGHT = 256, 64
K = 4  # desenha K vezes maior e reduz
SEED = 31
LACE = 235  # a renda (alpha)
MARGIN = 3  # px transparentes em cima e embaixo


def _wave(x, terms):
    """Soma de senos com um número inteiro de voltas na largura (repete sem emenda)."""
    return sum(a * math.sin(2 * math.pi * n * x / WIDTH + p) for a, n, p in terms)


def render():
    rng = random.Random(SEED)
    W, H = WIDTH * K, HEIGHT * K
    mask = Image.new("L", (W, H), 0)
    draw = ImageDraw.Draw(mask)
    mid_terms = [(4.0, 2, rng.uniform(0, 6.3)), (2.0, 5, rng.uniform(0, 6.3)), (0.8, 11, rng.uniform(0, 6.3))]
    top_terms = [(1.6, 3, rng.uniform(0, 6.3)), (1.0, 7, rng.uniform(0, 6.3)), (0.6, 13, rng.uniform(0, 6.3))]
    bot_terms = [(1.6, 4, rng.uniform(0, 6.3)), (1.0, 9, rng.uniform(0, 6.3)), (0.6, 17, rng.uniform(0, 6.3))]
    # a renda: entre as duas bordas onduladas, em volta da linha do meio
    for px in range(W):
        x = px / K
        mid = HEIGHT / 2 + _wave(x, mid_terms)
        y0 = mid - 6.0 - _wave(x, top_terms)
        y1 = mid + 6.0 + _wave(x, bot_terms)
        draw.line([(px, y0 * K), (px, y1 * K)], fill=LACE)

    def blob(x, y, r, fill, ring=False):
        for dx in (-WIDTH, 0, WIDTH):  # a bolha que passa da borda volta do outro lado
            box = [(x + dx - r) * K, (y - r) * K, (x + dx + r) * K, (y + r) * K]
            if ring:
                draw.ellipse(box, outline=fill, width=max(2, int(0.45 * K)))
            else:
                draw.ellipse(box, fill=fill)

    # furinhos na renda (cara de espuma, não de faixa)
    for _ in range(70):
        x = rng.uniform(0, WIDTH)
        y = HEIGHT / 2 + _wave(x, mid_terms) + rng.uniform(-4.5, 4.5)
        blob(x, y, rng.uniform(0.7, 1.8), 0)
    # bolhas em volta, mais raras longe do meio; algumas só o contorno
    for _ in range(420):
        x = rng.uniform(0, WIDTH)
        off = rng.gauss(0, 9.0)
        y = HEIGHT / 2 + _wave(x, mid_terms) + off
        r = rng.uniform(0.6, 2.6) * (1.0 - min(abs(off), 24) / 40)
        if y - r < MARGIN + 0.5 or y + r > HEIGHT - MARGIN - 0.5:
            continue
        fill = int(max(120, LACE - 3.5 * abs(off)))
        blob(x, y, r, fill, ring=rng.random() < 0.3 and r > 1.4)
    alpha = mask.resize((WIDTH, HEIGHT), Image.LANCZOS)
    # as bordas de cima e de baixo transparentes de vez (a Texture tem uma volta só na largura da faixa)
    px = alpha.load()
    for y in list(range(MARGIN)) + list(range(HEIGHT - MARGIN, HEIGHT)):
        for x in range(WIDTH):
            px[x, y] = 0
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if px[x, y] < 8:
                px[x, y] = 0
    im = Image.new("RGBA", (WIDTH, HEIGHT), (255, 255, 255, 0))
    im.putalpha(alpha)
    return im


def main():
    path = os.path.join(HERE, f"{NAME}.png")
    render().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main()
