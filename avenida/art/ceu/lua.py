#!/usr/bin/env python3
"""
A lua do jogo (24/12, a noite mais viva): uma lua cheia creme com as manchas dela desenhando a cara do vira-lata caramelo (quem olha
bem, vê). 512 x 512, transparente em volta, com um halo curto: vai para o Sky.MoonTextureId (AssetIds lua; sem o ID fica a lua do
Roblox). O disco ocupa DISC da largura da imagem, então o tamanho no céu é DISC vezes o Sky.MoonAngularSize (builder/ruas.SKY).
A lua padrão do Roblox é um .jpg de fundo preto (a imagem é SOMADA ao céu), então o halo escurece junto com o alfa: some em volta tanto
se o Roblox olhar só a cor quanto se olhar o alfa.

    python3 avenida/art/ceu/lua.py            # grava lua.png aqui
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 512
DISC = 0.76
TILT = -14.0  # graus: a cara um pouco de lado, como a lua fica no céu

# As manchas, na régua do raio do disco (1 = a beira; x para a direita, y para cima): (x, y, raio x, raio y, giro em graus, força)
FACE = (
    (-0.47, 0.20, 0.155, 0.36, -24, 1.0), (0.47, 0.20, 0.155, 0.36, 24, 1.0),  # as orelhas caídas
    (-0.20, 0.12, 0.062, 0.075, 0, 1.35), (0.20, 0.12, 0.062, 0.075, 0, 1.35),  # os olhos
    (0.0, -0.13, 0.12, 0.082, 0, 1.45),  # o nariz
    (-0.105, -0.305, 0.115, 0.034, -20, 1.1), (0.105, -0.305, 0.115, 0.034, 20, 1.1),  # o sorriso
)
CRATERS = ((0.02, 0.70, 0.10, 0.5), (0.27, 0.62, 0.05, 0.45), (-0.70, -0.36, 0.085, 0.5), (0.62, -0.52, 0.12, 0.5), (-0.30, -0.74, 0.07, 0.45),
           (0.78, -0.16, 0.05, 0.4), (-0.52, -0.60, 0.045, 0.4), (0.22, -0.76, 0.045, 0.4))


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def moon(size=SIZE):
    big = size * 3
    yy, xx = np.mgrid[0:big, 0:big].astype(np.float32) + 0.5
    x, y = (xx / big - 0.5) * 2 / DISC, (0.5 - yy / big) * 2 / DISC
    r = np.hypot(x, y)
    t = np.radians(TILT)
    u, v = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t)
    spot = np.zeros_like(r)
    for cx, cy, rx, ry, turn, power in FACE:
        a = np.radians(turn)
        dx, dy = u - cx, v - cy
        ex, ey = dx * np.cos(a) + dy * np.sin(a), -dx * np.sin(a) + dy * np.cos(a)
        d = np.hypot(ex / rx, ey / ry)
        spot = np.maximum(spot, power * (1 - smooth(d, 0.80, 1.12)))
    for cx, cy, cr, power in CRATERS:
        spot = np.maximum(spot, power * (1 - smooth(np.hypot(x - cx, y - cy) / cr, 0.72, 1.12)))
    light = 1 - 0.10 * smooth(r, 0.55, 1.0)
    rgb = np.array((255, 247, 220), np.float32) * light[..., None]
    rgb = rgb + (np.array((214, 182, 126), np.float32) - rgb) * (np.clip(spot, 0, 1.5) * 0.66)[..., None]
    disc = 1 - smooth(r, 0.985, 1.005)
    halo = 0.62 * (1 - smooth(r, 0.94, 1 / DISC * 0.99)) ** 0.9
    rgb = np.where(disc[..., None] > halo[..., None], rgb * np.maximum(disc, halo)[..., None], np.array((255, 238, 196), np.float32) * halo[..., None])
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(np.maximum(disc, halo), 0, 1) * 255])
    return Image.fromarray(out.astype(np.uint8), "RGBA").resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    path = os.path.join(HERE, "lua.png")
    moon().save(path, optimize=True)
    print(path, os.path.getsize(path) // 1024, "KB")
