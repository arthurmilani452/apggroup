#!/usr/bin/env python3
"""
As imagens das partículas do clima (Task 30): clima_folha.png (uma folha de desenho, cor chapada) e clima_floco.png (um floco redondo e
macio). Brancas com fundo transparente: o emissor (StarterPlayerScripts/Weather) pinta pela cor do Config.Weather de cada zona.

    python3 avenida/art/clima/make.py
    python3 tools/roblox_assets.py upload avenida/art/clima --creator group:869887016 --kind image \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
"""
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
S, K = 128, 4  # tamanho final e a escala do desenho (suaviza as bordas)


def leaf():
    big = S * K
    im = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(im)
    # a folha: duas curvas de (0,0) a (1,1) em volta da diagonal, inclinada 45 graus
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((t, 0.26 * math.sin(math.pi * t) ** 0.8))
    outline = pts + [(x, -y) for x, y in reversed(pts)]
    ca, sa = math.cos(math.radians(-45)), math.sin(math.radians(-45))
    out = []
    for x, y in outline:
        x, y = (x - 0.5) * 0.86, y * 0.86
        out.append((big / 2 + (x * ca - y * sa) * big, big / 2 + (x * sa + y * ca) * big))
    d.polygon(out, fill=255)
    # a nervura central e o cabinho, mais escuros (a cor do emissor ainda tinge)
    a = (big / 2 + (-0.43 * ca) * big, big / 2 + (-0.43 * sa) * big)
    b = (big / 2 + (0.38 * ca) * big, big / 2 + (0.38 * sa) * big)
    d.line([a, b], fill=170, width=int(big * 0.025))
    return im.resize((S, S), Image.LANCZOS)


def flake():
    im = Image.new("L", (S, S), 0)
    px = im.load()
    c = (S - 1) / 2
    for y in range(S):
        for x in range(S):
            r = math.hypot(x - c, y - c) / c
            px[x, y] = int(255 * max(0.0, min(1.0, (1 - r) / 0.45)))  # miolo cheio, borda macia
    return im


def save(name, mask):
    img = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    img.putalpha(mask)
    # a nervura fica cinza em vez de transparente: alfa cheio onde a folha existe, cor mais escura nela
    img.save(os.path.join(HERE, name), "PNG")


if __name__ == "__main__":
    m = leaf()
    leaf_img = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    px = leaf_img.load()
    for y in range(S):
        for x in range(S):
            v = m.getpixel((x, y))
            if v:
                shade = 255 if v > 200 else 190
                px[x, y] = (shade, shade, shade, 255 if v > 200 else min(255, v + 60))
    leaf_img.save(os.path.join(HERE, "clima_folha.png"), "PNG")
    save("clima_floco.png", flake())
    print("clima_folha.png, clima_floco.png")
