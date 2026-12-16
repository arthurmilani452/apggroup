#!/usr/bin/env python3
"""
Gera as imagens do chão em xadrez: avenida/art/checker/xadrez_<bioma>.png, 256 x 256, 2 x 2 quadrados de 128 px
(claro e escuro do ground.TONES), cada quadrado com borda de 6 px num tom 8% mais escuro (cara de ladrilho).

    python3 avenida/art/checker/make.py
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "builder"))

import ground  # noqa: E402

SIZE, SQUARE, BORDER = 256, 128, 6


def render(key):
    light, dark = ground.TONES[key]
    im = Image.new("RGB", (SIZE, SIZE))
    px = im.load()
    for qy in range(2):
        for qx in range(2):
            fill = light if (qx + qy) % 2 == 0 else dark
            edge = tuple(round(c * 0.92) for c in fill)
            for y in range(SQUARE):
                for x in range(SQUARE):
                    on_edge = min(x, y, SQUARE - 1 - x, SQUARE - 1 - y) < BORDER
                    px[qx * SQUARE + x, qy * SQUARE + y] = edge if on_edge else fill
    return im


def main():
    for key in ground.TONES:
        path = os.path.join(HERE, f"xadrez_{key}.png")
        render(key).save(path, optimize=True)
        print(path)


if __name__ == "__main__":
    main()
