#!/usr/bin/env python3
"""
As artes dos tapumes das zonas em obras (fase 3, Task 33; spec A.9 item 9), desenhadas por script com o Pillow: uma por zona
fechada, 1000 x 400 (2,5 por 1, a chapa TapumeArte de 24 x 9,6 studs), com o número e o nome da zona que vem numa faixa em
cima e um desenho simples do que ela vai ser, em cores fortes de desenho animado com contorno escuro:
  tapume_financeiro  6 · CENTRO FINANCEIRO: as torres de vidro, a mais alta com a coroa dourada, e a moeda de $ no céu
  tapume_montanha    7 · MONTANHA NEVADA: os picos de neve, os pinheiros nevados, o boneco de neve e os flocos
  tapume_vulcao      8 · VULCÃO: o vulcão soltando lava e fumaça no céu de fim de tarde, as pedras e as poças de lava

    python3 avenida/art/obras/make.py

Depois, o envio ao grupo (as chaves tapume_* no Shared/AssetIds.luau, que o gerador põe no ImageLabel de cada tapume):
    python3 tools/roblox_assets.py upload avenida/art/obras --creator group:869887016 --kind image \\
        --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1000, 400
K = 2  # desenha em 2x e reduz (bordas lisas)

INK = (34, 28, 46)
WHITE = (255, 255, 255)
YELLOW = (255, 204, 40)
GOLD = (255, 190, 40)
ORANGE = (255, 120, 30)

# o título de cada arte (o número e o nome da zona no Config.Zones, em português)
TITLES = {"tapume_financeiro": "6 · CENTRO FINANCEIRO", "tapume_montanha": "7 · MONTANHA NEVADA", "tapume_vulcao": "8 · VULCÃO"}


def font(size):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size * K)
    except OSError:
        return ImageFont.load_default()


def P(x, y):
    return (x * K, y * K)


def poly(d, pts, fill, width=5):
    d.polygon([P(x, y) for x, y in pts], fill=fill, outline=INK, width=width * K)


def ellipse(d, x0, y0, x1, y1, fill, width=5):
    d.ellipse([P(x0, y0), P(x1, y1)], fill=fill, outline=INK if width else None, width=width * K)


def canvas(top, bottom):
    """Fundo em degradê de cima para baixo."""
    im = Image.new("RGB", (W * K, H * K))
    d = ImageDraw.Draw(im)
    for y in range(H * K):
        t = y / (H * K - 1)
        d.line([(0, y), (W * K, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im, d


def cloud(d, cx, cy, s, fill=WHITE):
    """Nuvem fofa: 4 bolas e a base reta, contorno escuro em volta de tudo."""
    puffs = [(-0.55, 0.1, 0.42), (-0.15, -0.2, 0.55), (0.3, -0.05, 0.45), (0.65, 0.15, 0.32)]
    for dx, dy, r in puffs:
        ellipse(d, cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s, INK, width=0)
    for dx, dy, r in puffs:
        ellipse(d, cx + (dx - r) * s + 5, cy + (dy - r) * s + 5, cx + (dx + r) * s - 5, cy + (dy + r) * s - 5, fill, width=0)


def star(d, cx, cy, r, color, n=5, inner=0.45):
    pts = [(cx + (r if k % 2 == 0 else r * inner) * math.cos(-math.pi / 2 + math.pi * k / n),
            cy + (r if k % 2 == 0 else r * inner) * math.sin(-math.pi / 2 + math.pi * k / n)) for k in range(2 * n)]
    poly(d, pts, color, width=3)


def title(d, text, color):
    """A faixa do título no alto, no meio: o número e o nome da zona em branco com contorno escuro."""
    f = font(46)
    w = d.textlength(text, font=f) / K
    x0, x1 = W / 2 - w / 2 - 34, W / 2 + w / 2 + 34
    d.rounded_rectangle([P(x0 + 6, 18 + 6), P(x1 + 6, 90 + 6)], radius=22 * K, fill=INK)
    d.rounded_rectangle([P(x0, 18), P(x1, 90)], radius=22 * K, fill=color, outline=INK, width=6 * K)
    d.text(P(W / 2, 55), text, font=f, fill=WHITE, anchor="mm", stroke_width=6 * K, stroke_fill=INK)


def finish(im, name):
    im = im.resize((W, H), Image.LANCZOS)
    path = os.path.join(HERE, name + ".png")
    im.save(path)
    return path


# ---------------------------------------------------------------------------- 6 · Centro Financeiro

def tower(d, x, w, top, glass, frame, rows=None, crown=None):
    """Torre de vidro: o corpo com o contorno, a faixa de brilho e a grade de janelas; crown: a coroa e a antena."""
    base = 360
    poly(d, [(x, base), (x, top), (x + w, top), (x + w, base)], glass)
    for k in range(1, 4):
        cx = x + w * k / 4
        d.line([P(cx, top + 8), P(cx, base - 4)], fill=frame, width=3 * K)
    n = rows or int((base - top) / 26)
    for k in range(1, n):
        y = top + (base - top) * k / n
        d.line([P(x + 4, y), P(x + w - 4, y)], fill=frame, width=3 * K)
    d.polygon([P(x + 8, top + 10), P(x + 20, top + 10), P(x + 8, top + 70)], fill=(220, 245, 255))
    if crown:
        poly(d, [(x - 6, top), (x + w / 2, top - 38), (x + w + 6, top)], crown)
        d.line([P(x + w / 2, top - 38), P(x + w / 2, top - 56)], fill=INK, width=6 * K)
        ellipse(d, x + w / 2 - 9, top - 66, x + w / 2 + 9, top - 48, (255, 70, 70), width=3)


def tapume_financeiro():
    im, d = canvas((90, 170, 245), (200, 232, 255))
    ellipse(d, 840, 70, 940, 170, (255, 226, 90), width=5)
    cloud(d, 150, 150, 70)
    cloud(d, 720, 120, 55)
    # a moeda de $ no céu
    ellipse(d, 230, 98, 330, 198, GOLD, width=6)
    ellipse(d, 246, 114, 314, 182, (255, 214, 90), width=4)
    d.text(P(280, 150), "$", font=font(52), fill=(220, 140, 20), anchor="mm", stroke_width=3 * K, stroke_fill=INK)
    # as torres, das de trás (claras) às da frente
    for x, w, top in ((60, 90, 210), (820, 110, 190), (560, 80, 230)):
        tower(d, x, w, top, (150, 200, 235), (110, 160, 210))
    tower(d, 160, 120, 180, (70, 160, 230), (40, 110, 180))
    tower(d, 640, 130, 165, (60, 140, 210), (30, 90, 160))
    tower(d, 420, 150, 172, (40, 200, 220), (20, 140, 170), crown=GOLD)
    tower(d, 300, 100, 200, (90, 120, 200), (60, 80, 160))
    tower(d, 760, 90, 230, (110, 180, 230), (70, 130, 200))
    # a calçada e as arvorezinhas na frente
    poly(d, [(-10, 352), (1010, 352), (1010, 410), (-10, 410)], (170, 175, 185))
    d.line([P(0, 372), P(1000, 372)], fill=(140, 145, 160), width=3 * K)
    for x in (110, 260, 590, 880):
        d.line([P(x, 352), P(x, 330)], fill=(110, 76, 48), width=8 * K)
        ellipse(d, x - 24, 290, x + 24, 338, (80, 190, 90), width=4)
    title(d, TITLES["tapume_financeiro"], (60, 110, 200))
    return finish(im, "tapume_financeiro")


# ---------------------------------------------------------------------------- 7 · Montanha Nevada

def mountain(d, x0, x1, peak_x, peak_y, rock, snow):
    base = 370
    poly(d, [(x0, base), (peak_x, peak_y), (x1, base)], rock)
    # a neve no pico, com a beirada em ondas
    t = 0.38
    lx, ly = peak_x + (x0 - peak_x) * t, peak_y + (base - peak_y) * t
    rx, ry = peak_x + (x1 - peak_x) * t, peak_y + (base - peak_y) * t
    edge = [(lx + (rx - lx) * k / 6, (ly + (ry - ly) * k / 6) + (16 if k % 2 else 0)) for k in range(7)]
    poly(d, [(peak_x, peak_y), (rx, ry), *reversed(edge[1:-1]), (lx, ly)], snow, width=5)


def pine(d, x, base, s):
    d.line([P(x, base), P(x, base - 16 * s)], fill=(110, 76, 48), width=int(9 * s) * K)
    for k, (w, h) in enumerate(((34, 40), (27, 34), (19, 28))):
        y = base - 10 * s - k * 22 * s
        poly(d, [(x - w * s, y), (x, y - h * s - 10 * s), (x + w * s, y)], (40, 130, 80), width=4)
        poly(d, [(x - w * s * 0.45, y - h * s * 0.55), (x, y - h * s - 10 * s), (x + w * s * 0.45, y - h * s * 0.55)], WHITE, width=3)


def snowman(d, x, base):
    ellipse(d, x - 46, base - 80, x + 46, base + 4, WHITE)
    ellipse(d, x - 34, base - 134, x + 34, base - 70, WHITE)
    ellipse(d, x - 25, base - 176, x + 25, base - 126, WHITE)
    poly(d, [(x - 30, base - 172), (x - 22, base - 214), (x + 22, base - 214), (x + 30, base - 172)], (50, 50, 70), width=4)
    d.line([P(x - 42, base - 172), P(x + 42, base - 172)], fill=INK, width=7 * K)
    for dx in (-9, 9):
        ellipse(d, x + dx - 4, base - 160, x + dx + 4, base - 152, INK, width=0)
    poly(d, [(x, base - 148), (x + 30, base - 143), (x, base - 138)], ORANGE, width=3)
    for dy in (-110, -92):
        ellipse(d, x - 5, base + dy - 5, x + 5, base + dy + 5, INK, width=0)
    d.line([P(x - 30, base - 112), P(x - 76, base - 140)], fill=(110, 76, 48), width=6 * K)
    d.line([P(x + 30, base - 112), P(x + 74, base - 138)], fill=(110, 76, 48), width=6 * K)
    d.line([P(x - 26, base - 124), P(x + 26, base - 124)], fill=(220, 60, 60), width=10 * K)
    d.line([P(x + 16, base - 124), P(x + 30, base - 96)], fill=(220, 60, 60), width=9 * K)


def tapume_montanha():
    im, d = canvas((120, 185, 245), (215, 238, 255))
    cloud(d, 860, 140, 60)
    cloud(d, 120, 120, 50)
    mountain(d, 520, 1050, 800, 120, (120, 150, 200), WHITE)
    mountain(d, -60, 460, 200, 130, (110, 140, 195), WHITE)
    mountain(d, 220, 800, 500, 95, (90, 120, 180), (245, 250, 255))
    # o chão de neve em ondas
    pts = [(-10, 410)] + [(x, 335 + 10 * math.sin(x / 70)) for x in range(-10, 1020, 20)] + [(1010, 410)]
    poly(d, pts, (245, 250, 255), width=5)
    for x, s in ((90, 1.1), (180, 0.8), (640, 1.0), (930, 1.2), (860, 0.8)):
        pine(d, x, 358, s)
    snowman(d, 760, 372)
    rnd = random.Random(7)
    for _ in range(40):
        x, y, r = rnd.uniform(10, 990), rnd.uniform(100, 330), rnd.uniform(3, 6)
        ellipse(d, x - r, y - r, x + r, y + r, WHITE, width=0)
    title(d, TITLES["tapume_montanha"], (70, 140, 220))
    return finish(im, "tapume_montanha")


# ---------------------------------------------------------------------------- 8 · Vulcão

def tapume_vulcao():
    im, d = canvas((90, 50, 130), (255, 150, 80))
    # a fumaça saindo da cratera
    for x, y, s in ((440, 175, 55), (540, 150, 70), (650, 170, 55), (600, 125, 45)):
        cloud(d, x, y, s, fill=(130, 120, 135))
    # o vulcão: o cone, a cratera e a lava descendo
    poly(d, [(170, 380), (450, 200), (610, 200), (880, 380)], (110, 60, 50), width=6)
    poly(d, [(250, 380), (460, 240), (490, 380)], (90, 48, 42), width=0)
    ellipse(d, 445, 186, 615, 218, (255, 110, 30), width=6)
    for path in (((485, 210), (470, 260), (500, 300), (470, 340), (490, 380)),
                 ((555, 212), (585, 270), (565, 320), (615, 380)),
                 ((595, 208), (650, 260), (690, 320), (715, 380))):
        d.line([P(x, y) for x, y in path], fill=INK, width=30 * K, joint="curve")
        d.line([P(x, y) for x, y in path], fill=(255, 120, 30), width=20 * K, joint="curve")
        d.line([P(x, y) for x, y in path], fill=(255, 214, 60), width=8 * K, joint="curve")
    # os pingos de lava voando
    for x, y, r in ((390, 130, 16), (720, 120, 15), (760, 175, 12), (340, 185, 11), (300, 120, 10)):
        ellipse(d, x - r, y - r, x + r, y + r, (255, 140, 30), width=3)
        ellipse(d, x - r * 0.4, y - r * 0.4, x + r * 0.3, y + r * 0.3, YELLOW, width=0)
    # o chão escuro, as pedras e as poças de lava
    poly(d, [(-10, 360), (1010, 360), (1010, 410), (-10, 410)], (60, 40, 40), width=5)
    for x0, x1 in ((60, 200), (800, 960)):
        ellipse(d, x0, 368, x1, 392, (255, 120, 30), width=4)
        ellipse(d, x0 + 30, 374, x1 - 40, 386, YELLOW, width=0)
    for x, w, h in ((110, 70, 60), (230, 50, 40), (860, 80, 70), (950, 50, 45)):
        poly(d, [(x - w / 2, 365), (x - w / 3, 365 - h), (x + w / 4, 365 - h * 1.1), (x + w / 2, 365)], (80, 60, 64), width=5)
    star(d, 120, 160, 12, (255, 230, 150))
    star(d, 880, 120, 10, (255, 230, 150))
    title(d, TITLES["tapume_vulcao"], (220, 70, 40))
    return finish(im, "tapume_vulcao")


DRAW = {"tapume_financeiro": tapume_financeiro, "tapume_montanha": tapume_montanha, "tapume_vulcao": tapume_vulcao}


def main():
    for draw in DRAW.values():
        print(draw())


if __name__ == "__main__":
    main()
