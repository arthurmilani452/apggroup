#!/usr/bin/env python3
"""
Gera avenida/art/checker/gramado_financeiro.png (512 x 512): a grama aparada do Centro Financeiro, como gramado de estádio. As faixas do cortador
passam nos dois sentidos, uma sim, uma não, de 8 studs (metade da imagem, que repete a cada 16), e onde duas claras se cruzam a grama fica mais
clara. Umas folhinhas soltas quebram o liso de perto; nenhuma passa da borda, então a emenda não aparece.

    python3 avenida/art/checker/gramado.py
"""
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE, HALF = 512, 256
TONES = ((104, 184, 98), (92, 170, 90), (80, 154, 82))  # quantas faixas claras passam por ali: duas, uma, nenhuma
BLADES, MARGIN = 150, 10


def render():
    im = Image.new("RGB", (SIZE, SIZE))
    d = ImageDraw.Draw(im)
    for qx in range(2):
        for qy in range(2):
            d.rectangle((qx * HALF, qy * HALF, qx * HALF + HALF - 1, qy * HALF + HALF - 1), fill=TONES[qx + qy])
    rng = random.Random(6)
    for _ in range(BLADES):  # a folhinha: um V pequeno, um tom acima ou abaixo do chão dela
        x, y = rng.randrange(MARGIN, SIZE - MARGIN), rng.randrange(MARGIN, SIZE - MARGIN)
        base, k = TONES[x // HALF + y // HALF], rng.choice((0.93, 1.06))
        tone = tuple(min(255, round(c * k)) for c in base)
        for dx in (-3, 3):
            d.line((x, y + 4, x + dx, y - 4), fill=tone, width=2)
    return im


def main():
    path = os.path.join(HERE, "gramado_financeiro.png")
    render().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main()
