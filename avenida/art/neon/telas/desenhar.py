"""
Os 6 quadros dos telões da Cidade Neon (fase 3, Task 21; spec A.6e item 2), desenhados por script com o Pillow: 512 x 288
(16:9), formas grandes e cores fortes de neon, para ler de longe na rua.
  tela_1  o gato acenando (desenho original), com estrelinhas
  tela_2  as setas correndo para a direita
  tela_3  "ZAP!" no estouro de quadrinho
  tela_4  o hambúrguer gigante da lanchonete 24H
  tela_5  o diamante brilhando
  tela_6  o saco de dinheiro "$$$" com as moedas

  python3 avenida/art/neon/telas/desenhar.py

Depois, o envio ao grupo (as chaves tela_1 a tela_6 no Shared/AssetIds.luau):
  python3 tools/roblox_assets.py upload avenida/art/neon/telas --creator group:869887016 --kind image \\
      --out avenida/src/ReplicatedStorage/Shared/AssetIds.luau
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 512, 288
K = 2  # desenha em 2x e reduz (bordas lisas)

PINK = (255, 111, 181)
CYAN = (46, 230, 214)
VIOLET = (163, 91, 255)
YELLOW = (255, 214, 60)
ORANGE = (255, 140, 50)
RED = (235, 60, 70)
WHITE = (255, 255, 255)
INK = (24, 18, 40)


def font(size):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size * K)
    except OSError:
        return ImageFont.load_default()


def canvas(top, bottom):
    """Fundo em degradê de cima para baixo."""
    im = Image.new("RGB", (W * K, H * K))
    d = ImageDraw.Draw(im)
    for y in range(H * K):
        t = y / (H * K - 1)
        d.line([(0, y), (W * K, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return im, d


def glow(im, shapes):
    """Brilho de neon em volta: desenha `shapes(draw)` numa camada, borra e clareia o fundo com ela (quem chama desenha as
    formas nítidas por cima depois)."""
    layer = Image.new("RGB", im.size)
    shapes(ImageDraw.Draw(layer))
    return ImageChops.screen(im, layer.filter(ImageFilter.GaussianBlur(14 * K)))


def P(x, y):
    return (x * K, y * K)


def star(d, cx, cy, r, color, n=5, inner=0.45):
    pts = [P(cx + (r if k % 2 == 0 else r * inner) * math.cos(-math.pi / 2 + math.pi * k / n),
             cy + (r if k % 2 == 0 else r * inner) * math.sin(-math.pi / 2 + math.pi * k / n)) for k in range(2 * n)]
    d.polygon(pts, fill=color)


def text(d, cx, cy, s, size, color, outline=INK, width=6):
    f = font(size)
    d.text(P(cx, cy), s, font=f, fill=color, anchor="mm", stroke_width=width * K, stroke_fill=outline)


def finish(im, name):
    im = im.resize((W, H), Image.LANCZOS)
    path = os.path.join(HERE, name + ".png")
    im.save(path)
    return path


def tela_1():
    """O gato acenando: cabeça redonda, orelhas, olhos de risquinho, bigode, a pata levantada e o fundo rosa com estrelas."""
    im, d = canvas((255, 120, 190), (150, 50, 200))
    for x, y, r in ((60, 60, 18), (450, 70, 14), (420, 230, 20), (90, 235, 12), (250, 40, 10)):
        star(d, x, y, r, YELLOW)
    # corpo e cabeça
    d.ellipse([P(176, 150), P(336, 300)], fill=WHITE, outline=INK, width=6 * K)
    d.polygon([P(190, 70), P(215, 20), P(240, 75)], fill=WHITE, outline=INK, width=6 * K)
    d.polygon([P(272, 75), P(297, 20), P(322, 70)], fill=WHITE, outline=INK, width=6 * K)
    d.polygon([P(205, 62), P(215, 38), P(228, 66)], fill=PINK)
    d.polygon([P(284, 66), P(297, 38), P(307, 62)], fill=PINK)
    d.ellipse([P(166, 48), P(346, 178)], fill=WHITE, outline=INK, width=6 * K)
    for x in (222, 290):
        d.arc([P(x - 18, 96), P(x + 18, 124)], 200, 340, fill=INK, width=6 * K)
    d.ellipse([P(247, 124), P(265, 138)], fill=PINK)
    d.arc([P(232, 128), P(256, 152)], 20, 160, fill=INK, width=4 * K)
    d.arc([P(256, 128), P(280, 152)], 20, 160, fill=INK, width=4 * K)
    for s in (-1, 1):
        for k in (-1, 0, 1):
            d.line([P(256 + s * 46, 136 + k * 9), P(256 + s * 92, 130 + k * 16)], fill=INK, width=3 * K)
        d.ellipse([P(256 + s * 66 - 14, 118), P(256 + s * 66 + 14, 136)], fill=(255, 170, 200))
    # a pata levantada (acenando) e a coleira com o sininho
    d.line([P(352, 140), P(326, 206)], fill=INK, width=46 * K)
    d.line([P(352, 140), P(326, 206)], fill=WHITE, width=34 * K)
    d.ellipse([P(330, 90), P(384, 156)], fill=WHITE, outline=INK, width=6 * K)
    for x in (344, 357, 370):
        d.line([P(x, 94), P(x, 108)], fill=INK, width=3 * K)
    for k, a in enumerate((20, 35, 50)):
        d.arc([P(330 + k * 10, 60 - k * 12), P(420 + k * 10, 150 - k * 12)], 300, 360, fill=YELLOW, width=5 * K)
    d.rounded_rectangle([P(198, 170), P(314, 186)], radius=8 * K, fill=RED, outline=INK, width=4 * K)
    d.ellipse([P(244, 176), P(268, 200)], fill=YELLOW, outline=INK, width=4 * K)
    return finish(im, "tela_1")


def tela_2():
    """As setas correndo: 3 setas gordas de neon ciano e rosa num fundo roxo escuro com listras."""
    im, d = canvas((40, 16, 80), (16, 10, 40))
    for k in range(-2, 14):
        x = k * 48
        d.polygon([P(x, 0), P(x + 20, 0), P(x - 80, 288), P(x - 100, 288)], fill=(60, 26, 110))

    def arrows(dd):
        for i, c in enumerate((CYAN, PINK, CYAN)):
            x = 60 + i * 140
            dd.polygon([P(x, 74), P(x + 70, 74), P(x + 140, 144), P(x + 70, 214), P(x, 214), P(x + 70, 144)], fill=c)

    im = glow(im, arrows)
    d = ImageDraw.Draw(im)
    arrows(d)
    return finish(im, "tela_2")


def tela_3():
    """"ZAP!" amarelo com contorno, no estouro de quadrinho vermelho, raios em volta."""
    im, d = canvas((40, 150, 255), (120, 40, 220))
    cx, cy = 256, 144
    for k in range(16):
        a0 = 2 * math.pi * k / 16
        a1 = a0 + math.pi / 16
        d.polygon([P(cx, cy), P(cx + 400 * math.cos(a0), cy + 400 * math.sin(a0)), P(cx + 400 * math.cos(a1), cy + 400 * math.sin(a1))],
                  fill=(90, 190, 255) if k % 2 else (70, 120, 240))
    pts = []
    for k in range(24):
        r = 130 if k % 2 == 0 else 92
        a = 2 * math.pi * k / 24
        pts.append(P(cx + r * 1.45 * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=RED, outline=INK, width=8 * K)
    text(d, cx, cy + 4, "ZAP!", 92, YELLOW, width=7)
    for x, y in ((70, 50), (450, 236)):
        d.polygon([P(x - 14, y - 30), P(x + 18, y - 30), P(x - 2, y - 4), P(x + 20, y - 4), P(x - 22, y + 36), P(x - 6, y + 6),
                   P(x - 26, y + 6)], fill=YELLOW, outline=INK, width=3 * K)
    return finish(im, "tela_3")


def tela_4():
    """O hambúrguer gigante da lanchonete 24H: o lanche no meio, o "24H" de neon e o fundo laranja."""
    im, d = canvas((255, 170, 60), (240, 80, 60))
    d.ellipse([P(130, 30), P(382, 260)], fill=(255, 210, 120))
    cx = 256
    d.pieslice([P(cx - 110, 50), P(cx + 110, 210)], 180, 360, fill=(236, 160, 70), outline=INK, width=6 * K)
    for x, y in ((-50, 90), (0, 75), (45, 92), (-20, 110), (70, 115), (-75, 118)):
        d.ellipse([P(cx + x - 6, y - 3), P(cx + x + 6, y + 3)], fill=(255, 240, 200))
    d.polygon([P(cx - 120, 130), P(cx + 120, 130), P(cx + 112, 148), P(cx - 112, 148)], fill=(110, 200, 80), outline=INK, width=4 * K)
    d.polygon([P(cx - 100, 146), P(cx + 100, 146), P(cx + 80, 168), P(cx - 80, 168)], fill=YELLOW)
    d.rounded_rectangle([P(cx - 112, 150), P(cx + 112, 186)], radius=16 * K, fill=(120, 66, 44), outline=INK, width=5 * K)
    d.rounded_rectangle([P(cx - 108, 188), P(cx + 108, 222)], radius=14 * K, fill=(236, 160, 70), outline=INK, width=5 * K)
    text(d, 88, 60, "24H", 44, CYAN, width=5)
    star(d, 440, 70, 30, YELLOW)
    star(d, 440, 230, 18, WHITE)
    return finish(im, "tela_4")


def tela_5():
    """O diamante: a pedra lapidada de neon ciano com os brilhos, no fundo azul escuro."""
    im, d = canvas((20, 30, 90), (10, 10, 40))
    cx, top, mid, bot = 256, 50, 110, 250
    facets = [
        ([P(cx - 130, mid), P(cx - 70, top), P(cx - 30, mid)], (120, 250, 240)),
        ([P(cx - 70, top), P(cx + 70, top), P(cx + 30, mid), P(cx - 30, mid)], (200, 255, 250)),
        ([P(cx + 30, mid), P(cx + 70, top), P(cx + 130, mid)], (90, 220, 230)),
        ([P(cx - 130, mid), P(cx - 30, mid), P(cx, bot)], (46, 200, 214)),
        ([P(cx - 30, mid), P(cx + 30, mid), P(cx, bot)], (120, 240, 240)),
        ([P(cx + 30, mid), P(cx + 130, mid), P(cx, bot)], (30, 160, 200)),
    ]

    def gem(dd):
        for pts, c in facets:
            dd.polygon(pts, fill=c)

    im = glow(im, gem)
    d = ImageDraw.Draw(im)
    for pts, c in facets:
        d.polygon(pts, fill=c, outline=INK, width=4 * K)
    for x, y, r in ((120, 60, 22), (400, 90, 30), (380, 230, 16), (140, 220, 14)):
        star(d, x, y, r, WHITE, n=4, inner=0.25)
    return finish(im, "tela_5")


def tela_6():
    """O saco de dinheiro "$$$" verde com as moedas douradas caindo, no fundo violeta."""
    im, d = canvas((150, 70, 255), (70, 20, 140))
    for x, y in ((80, 60), (120, 200), (420, 50), (450, 190), (380, 250), (60, 250)):
        d.ellipse([P(x - 22, y - 22), P(x + 22, y + 22)], fill=YELLOW, outline=INK, width=4 * K)
        d.ellipse([P(x - 12, y - 12), P(x + 12, y + 12)], outline=ORANGE, width=3 * K)
    cx = 256
    d.ellipse([P(cx - 105, 85), P(cx + 105, 270)], fill=(90, 190, 90), outline=INK, width=6 * K)
    d.polygon([P(cx - 40, 92), P(cx - 60, 40), P(cx - 20, 58), P(cx, 30), P(cx + 20, 58), P(cx + 60, 40), P(cx + 40, 92)],
              fill=(90, 190, 90), outline=INK, width=6 * K)
    d.rounded_rectangle([P(cx - 52, 82), P(cx + 52, 100)], radius=8 * K, fill=YELLOW, outline=INK, width=4 * K)
    text(d, cx, 182, "$$$", 64, YELLOW, width=6)
    return finish(im, "tela_6")


def main():
    for draw in (tela_1, tela_2, tela_3, tela_4, tela_5, tela_6):
        print(draw())


if __name__ == "__main__":
    main()
