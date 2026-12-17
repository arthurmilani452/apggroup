#!/usr/bin/env python3
"""
Gera a imagem do ladrilho da calçada (fase 3, Task 20): avenida/art/checker/ladrilho_calcada.png, 256 x 256, 2 x 2
ladrilhos de 128 px com rejunte em volta (GROUT px de cada lado: a imagem repete sem emenda), cada um com 4 gomos (o
ladrilho de calçada de quadradinhos) separados por um sulco (GROOVE px). O gomo é quase branco, com a borda de cima e da
esquerda clara e a de baixo e da direita escura (cara de relevo): a Texture do Roblox tinge a imagem na cor de cada placa
da calçada (Texture.Color3), então as placas continuam nos tons delas. Os 4 ladrilhos variam um pouco de tom.

    python3 avenida/art/checker/ladrilho.py
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "ladrilho_calcada"  # o nome da imagem no Shared/AssetIds (world.PAVING)
SIZE, TILE = 256, 128
GROUT, GROOVE, BEVEL = 5, 4, 5  # rejunte de cada lado do ladrilho, sulco entre os gomos, borda do gomo (px)
GROUT_TONE, GROOVE_TONE, LIGHT, DARK = 150, 178, 255, 206
FACES = (240, 234, 237, 243)  # o tom do gomo em cada um dos 4 ladrilhos


def _pillow(px, x0, y0, n, face):
    """Gomo de n x n px com o canto em (x0, y0): borda clara em cima e à esquerda, escura embaixo e à direita."""
    for y in range(n):
        for x in range(n):
            dist = {"left": x, "top": y, "right": n - 1 - x, "bottom": n - 1 - y}
            edge = min(dist, key=dist.get)  # a borda mais perto (no empate, a de cima ou a da esquerda)
            v = face if dist[edge] >= BEVEL else LIGHT if edge in ("left", "top") else DARK
            px[x0 + x, y0 + y] = (v, v, v)


def render():
    im = Image.new("RGB", (SIZE, SIZE), (GROUT_TONE,) * 3)
    px = im.load()
    inner = TILE - 2 * GROUT
    n = (inner - GROOVE) // 2
    for k in range(4):
        tx, ty = (k % 2) * TILE, (k // 2) * TILE
        for y in range(GROUT, TILE - GROUT):
            for x in range(GROUT, TILE - GROUT):
                px[tx + x, ty + y] = (GROOVE_TONE,) * 3
        for gy in range(2):
            for gx in range(2):
                _pillow(px, tx + GROUT + gx * (n + GROOVE), ty + GROUT + gy * (n + GROOVE), n, FACES[k])
    return im


def main():
    path = os.path.join(HERE, f"{NAME}.png")
    render().save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    main()
