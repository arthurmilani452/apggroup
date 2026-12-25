"""O mural do beco da Cidade Neon (builder/neon_chao.py, 25/12): o mico-leão mascarado da entrada da zona pendurado no varal de lâmpadas
pintado, com uma lâmpada na mão. A lâmpada é de verdade: ela sai da parede bem no lugar da mão (Beco.py), acesa, e os raios em volta
dela são pintados. Fundo transparente, com a beirada de spray: a tinta some na parede.

  mural_beco.png   11,6 x 9,1 studs, 1024 x 800

Rodar: python3 avenida/art/checker/mural_beco.py"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = (1024, 800)
STUDS = 11.6  # a largura, em studs; tudo aqui embaixo é em studs, com a origem no canto de cima da esquerda
K = 3  # desenha K vezes maior e reduz: a borda sai lisa
S = SIZE[0] * K / STUDS
BULB = (8.62, 4.2)  # o meio da lâmpada de verdade (neon_chao.MURAL e Beco.py usam o mesmo ponto)

INK = (46, 24, 62)
FUR, FUR_D, FUR_L = (250, 142, 40), (208, 88, 28), (255, 184, 84)
SKIN, SKIN_D = (255, 218, 172), (236, 172, 128)
MASK = (52, 38, 92)
MOON, MOON_L = (255, 158, 204), (255, 190, 220)
NIGHT, NIGHT_L = (76, 40, 132), (104, 58, 164)
AMBER, CREAM = (255, 206, 104), (255, 244, 206)
LINE = 0.12


def curve(points, closed=False, n=14):
    """Linha lisa que passa pelos pontos (Catmull-Rom)."""
    out, t = [], len(points)
    for i in range(t if closed else t - 1):
        p = [points[(i + k) % t] if closed else points[min(max(i + k, 0), t - 1)] for k in (-1, 0, 1, 2)]
        for j in range(n):
            x = j / n
            out.append(tuple(.5 * (2 * p[1][a] + (p[2][a] - p[0][a]) * x + (2 * p[0][a] - 5 * p[1][a] + 4 * p[2][a] - p[3][a]) * x * x
                                   + (3 * p[1][a] - p[0][a] - 3 * p[2][a] + p[3][a]) * x ** 3) for a in (0, 1)))
    if not closed:
        out.append(tuple(points[-1]))
    return out


def ring(cx, cy, rx, ry=None, turn=0.0, n=72):
    ry = rx if ry is None else ry
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return [(cx + rx * math.cos(a) * c - ry * math.sin(a) * s, cy + rx * math.cos(a) * s + ry * math.sin(a) * c)
            for a in (2 * math.pi * k / n for k in range(n))]


class Wall:
    def __init__(self):
        self.im = Image.new("RGBA", (SIZE[0] * K, SIZE[1] * K), (0, 0, 0, 0))

    def _mask(self, points):
        m = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in points], fill=255)
        return m

    def paint(self, color, mask, alpha=1.0):
        if alpha < 1.0:
            mask = mask.point(lambda v: int(v * alpha))
        self.im.paste(Image.new("RGBA", self.im.size, (*color, 255)), (0, 0), mask)

    def shape(self, points, color, line=LINE, shade=None, light=None):
        """Forma fechada com contorno de tinta. shade e light: (cor, dx, dy), a mesma forma deslocada, só dentro dela."""
        m = self._mask(points)
        if line:
            d = ImageDraw.Draw(self.im)
            pts = [(x * S, y * S) for x, y in points]
            d.line(pts + pts[:2], fill=(*INK, 255), width=int(2 * line * S), joint="curve")
            for x, y in pts:
                r = line * S
                d.ellipse((x - r, y - r, x + r, y + r), fill=(*INK, 255))
        self.paint(color, m)
        for tone, inside in ((shade, False), (light, True)):
            if tone:
                c, dx, dy = tone
                moved = ImageChops.offset(m, int(dx * S), int(dy * S))
                self.paint(c, ImageChops.multiply(m, moved if inside else ImageChops.invert(moved)))
        return m

    def stroke(self, points, color, width, line=LINE, smooth=True, taper=None):
        """Traço grosso de pontas redondas (braço, rabo, fio), com contorno. taper: a largura na outra ponta."""
        pts = curve(points) if smooth else points
        d = ImageDraw.Draw(self.im)
        n = len(pts)
        for extra, c in ((line, INK), (0.0, color)):
            if extra == 0.0 and line is None:
                continue
            for i, (x, y) in enumerate(pts):
                w = width + ((taper - width) * i / max(n - 1, 1) if taper is not None else 0.0)
                r = (w / 2 + (extra or 0.0)) * S
                d.ellipse((x * S - r, y * S - r, x * S + r, y * S + r), fill=(*c, 255))
                if i:
                    d.line([(pts[i - 1][0] * S, pts[i - 1][1] * S), (x * S, y * S)], fill=(*c, 255), width=max(1, int(2 * r)))


def spray(w, rng):
    """O fundo: a mancha de tinta de borda macia, o céu em degradê, a lua, a cidade e os respingos."""
    wide, high = STUDS, SIZE[1] / SIZE[0] * STUDS
    base = [(0.9, 1.3), (3.2, 0.65), (5.9, 0.75), (8.6, 0.6), (10.7, 1.1), (11.05, 3.4), (10.85, 5.9), (11.0, 7.7), (8.7, 8.35), (5.8, 8.2),
            (2.9, 8.4), (0.75, 7.8), (0.65, 5.4), (0.55, 3.2)]
    edge = curve(base, closed=True)
    m = w._mask(edge).filter(ImageFilter.GaussianBlur(0.13 * S))
    d = ImageDraw.Draw(m)
    for _ in range(420):  # os respingos do spray na beirada
        x, y = edge[rng.randrange(len(edge))]
        a, far = rng.uniform(0, 2 * math.pi), abs(rng.gauss(0, 0.24))
        r = rng.uniform(0.012, 0.04) * S
        px, py = (x + far * math.cos(a)) * S, (y + far * math.sin(a)) * S
        d.ellipse((px - r, py - r, px + r, py + r), fill=rng.randrange(150, 256))
    for x, long in ((1.7, 0.42), (3.1, 0.7), (3.45, 0.34), (6.2, 0.5), (9.1, 0.62), (9.45, 0.3), (10.3, 0.44)):  # a tinta que escorreu
        top = min((abs(ex - x), ey) for ex, ey in edge if ey > high / 2)[1] - 0.2
        r = 0.05 * S
        d.line([(x * S, top * S), (x * S, (top + long) * S)], fill=255, width=int(2 * r))
        d.ellipse((x * S - r * 1.35, (top + long) * S - r * 1.35, x * S + r * 1.35, (top + long) * S + r * 1.35), fill=255)
    t = np.linspace(0, 1, w.im.size[1])[:, None, None]
    top_c, mid_c, low_c = (np.array(c, float) for c in ((96, 52, 176), (206, 74, 170), (132, 48, 150)))
    grad = np.where(t < 0.55, top_c + (mid_c - top_c) * t / 0.55, mid_c + (low_c - mid_c) * (t - 0.55) / 0.45)
    sky = Image.fromarray(np.broadcast_to(grad, (w.im.size[1], w.im.size[0], 3)).astype("uint8"), "RGB").convert("RGBA")
    sky.putalpha(m)
    w.im.alpha_composite(sky)
    clip = m
    # a lua, com o halo em dois tons
    for r, c, a in ((3.95, (232, 98, 182), 0.55), (3.5, MOON, 1.0), (2.95, MOON_L, 0.6)):
        w.paint(c, ImageChops.multiply(w._mask(ring(4.9, 4.55, r)), clip), a)
    # a cidade: duas fileiras de prédios, a da frente mais escura, com janelas acesas
    for color, blocks in ((NIGHT_L, ((0.9, 6.3, 1.1), (2.1, 5.7, 0.9), (7.4, 6.2, 1.0), (8.6, 5.6, 1.15), (10.0, 6.4, 0.9))),
                          (NIGHT, ((0.5, 7.0, 1.2), (1.75, 6.7, 1.0), (2.9, 7.3, 1.5), (6.7, 7.2, 1.3), (8.0, 6.9, 1.0), (9.15, 7.25, 1.1), (10.2, 6.8, 1.0)))):
        for x, top, wd in blocks:
            r = 0.14
            body = [(x, high), (x, top + r), (x + r, top), (x + wd - r, top), (x + wd, top + r), (x + wd, high)]
            w.paint(color, ImageChops.multiply(w._mask(body), clip))
            if color == NIGHT:
                for k in range(2):
                    for j in range(3):
                        wx, wy = x + wd * (0.24 + 0.36 * k), top + 0.26 + 0.42 * j
                        if rng.random() < 0.5 and wy < 7.7:  # abaixo disto a tinta já está sumindo
                            w.paint((255, 186, 96) if rng.random() < 0.7 else (255, 120, 190),
                                    ImageChops.multiply(w._mask([(wx, wy), (wx + 0.17, wy), (wx + 0.17, wy + 0.2), (wx, wy + 0.2)]), clip))
    return clip


def glow(w, clip):
    """Os raios da lâmpada, que somem para fora."""
    x, y = BULB
    yy, xx = np.mgrid[0:w.im.size[1], 0:w.im.size[0]] / S
    r = np.hypot(xx - x, yy - y)
    soft = np.clip(1 - r / 2.7, 0, 1) ** 1.6 * 0.75
    a = (np.degrees(np.arctan2(yy - y, xx - x)) + 360) % 30
    beam = np.clip(1 - np.abs(a - 15) / 7.0, 0, 1) ** 0.5
    long = np.where(((np.degrees(np.arctan2(yy - y, xx - x)) + 360) % 60) < 30, 2.55, 1.95)
    rays = np.where((r > 0.86) & (r < long), beam, 0) * np.clip((long - r) / 0.9, 0, 1) * 0.9
    alpha = np.clip(np.maximum(soft, rays), 0, 1) * 255
    w.paint(AMBER, ImageChops.multiply(Image.fromarray(alpha.astype("uint8"), "L"), clip))


def cable(w):
    """O varal pintado, com um bocal vazio: é a lâmpada que está na mão dele."""
    rope = [(0.55, 1.75), (2.6, 1.55), (5.2, 1.95), (7.9, 1.7), (11.0, 1.05)]
    w.stroke(rope, INK, 0.13, line=0.0)
    line = curve(rope)
    for x, lit in ((1.5, True), (4.75, True), (6.35, False), (7.95, True), (9.6, True)):
        y = min(line, key=lambda p: abs(p[0] - x))[1]
        w.stroke([(x, y), (x, y + 0.24)], INK, 0.26, line=0.0, smooth=False)
        if lit:
            w.shape(ring(x, y + 0.58, 0.25, 0.3), (214, 176, 236), 0.07, light=((244, 224, 255), -0.08, -0.12))
        else:
            for a in (-62, -90, -118):  # os tracinhos de "sumiu"
                c, s = math.cos(math.radians(a)), -math.sin(math.radians(a))
                w.stroke([(x + 0.38 * c, y + 0.2 + 0.38 * s), (x + 0.62 * c, y + 0.2 + 0.62 * s)], INK, 0.07, line=0.0, smooth=False)


def monkey(w):
    # o rabo, enrolado na ponta
    w.stroke([(4.35, 7.0), (3.2, 7.55), (1.95, 7.05), (1.55, 5.75), (2.2, 4.85), (2.95, 5.25), (2.7, 5.95), (2.25, 5.85)], FUR, 0.46, taper=0.26)
    # a perna de trás, o corpo e a perna da frente
    w.stroke([(5.35, 7.0), (6.35, 7.15), (6.65, 7.75)], FUR_D, 0.62, taper=0.42)
    w.stroke([(6.6, 7.85), (7.05, 7.95)], SKIN, 0.36, taper=0.3)
    w.shape(ring(4.85, 6.2, 1.08, 1.32, -8), FUR, shade=(FUR_D, -0.26, -0.2))
    w.shape(ring(5.05, 6.35, 0.6, 0.86, -8), FUR_L, line=None)
    w.stroke([(4.35, 7.15), (3.95, 7.95), (4.6, 8.1)], FUR, 0.62, taper=0.42)
    w.stroke([(4.7, 8.12), (5.15, 8.1)], SKIN, 0.36, taper=0.3)
    # o braço que segura no fio
    w.stroke([(4.05, 5.45), (2.95, 4.2), (3.25, 2.55), (3.4, 1.9)], FUR, 0.56, taper=0.4)
    w.shape(ring(3.42, 1.72, 0.34, 0.3), SKIN)
    for dx in (-0.2, 0.0, 0.2):
        w.stroke([(3.42 + dx, 1.5), (3.42 + dx, 1.68)], SKIN, 0.13, line=0.05, smooth=False)
    # o braço da lâmpada
    w.stroke([(5.6, 5.5), (6.6, 5.95), (7.55, 5.35), (8.15, 4.75)], FUR, 0.56, taper=0.42)
    # a juba em pontas e o rosto
    hx, hy = 4.95, 4.0
    mane = [((1.98 if i % 2 else 1.6) * math.cos(math.radians(15 * i + 6)), (1.82 if i % 2 else 1.46) * math.sin(math.radians(15 * i + 6))) for i in range(24)]
    w.shape([(hx + a, hy + b) for a, b in curve(mane, closed=True, n=6)], FUR, shade=(FUR_D, -0.2, -0.2))
    w.shape(ring(hx, hy - 0.05, 1.3, 1.16), FUR_L, line=None)
    face = curve([(hx - 1.02, hy - 0.2), (hx - 0.62, hy - 0.72), (hx, hy - 0.5), (hx + 0.62, hy - 0.72), (hx + 1.02, hy - 0.2), (hx + 0.86, hy + 0.55),
                  (hx, hy + 1.04), (hx - 0.86, hy + 0.55)], closed=True)
    w.shape(face, SKIN, 0.09, shade=(SKIN_D, -0.1, -0.16))
    # a máscara de bandido, com o nó e as duas pontas
    for dy, tip in ((-0.05, (1.95, -0.62)), (0.12, (1.9, 0.16))):
        w.stroke([(hx + 1.1, hy - 0.2 + dy), (hx + tip[0], hy + tip[1])], MASK, 0.22, line=0.07, taper=0.34)
    band = curve([(hx - 1.2, hy - 0.42), (hx - 0.6, hy - 0.62), (hx, hy - 0.46), (hx + 0.6, hy - 0.62), (hx + 1.2, hy - 0.42), (hx + 1.18, hy + 0.12),
                  (hx + 0.6, hy + 0.3), (hx, hy + 0.06), (hx - 0.6, hy + 0.3), (hx - 1.18, hy + 0.12)], closed=True)
    w.shape(band, MASK, 0.08, light=((84, 64, 138), 0.0, -0.3))
    for s in (-1, 1):  # os olhos: uma sobrancelha mais levantada, olhando para a lâmpada
        ex, ey = hx + 0.5 * s, hy - 0.15
        w.shape(ring(ex, ey, 0.29, 0.27), (255, 252, 244), 0.05)
        w.shape(ring(ex + 0.11, ey + 0.01, 0.15, 0.17), INK, line=None)
        w.shape(ring(ex + 0.15, ey - 0.07, 0.05), (255, 255, 255), line=None)
        lid = [(ex - 0.36, ey - 0.4), (ex + 0.36, ey - 0.4), (ex + 0.36, ey - (0.12 if s < 0 else 0.02)), (ex - 0.36, ey - (0.02 if s < 0 else 0.12))]
        cut = ImageChops.multiply(w._mask(ring(ex, ey, 0.33, 0.31)), w._mask(lid))
        w.paint(MASK, cut)
    w.shape(ring(hx, hy + 0.36, 0.17, 0.11), INK, line=None)  # o nariz
    grin = curve([(hx - 0.52, hy + 0.56), (hx - 0.1, hy + 0.66), (hx + 0.36, hy + 0.58), (hx + 0.6, hy + 0.42)], n=10)
    low = curve([(hx + 0.6, hy + 0.42), (hx + 0.42, hy + 0.76), (hx + 0.02, hy + 0.88), (hx - 0.36, hy + 0.76), (hx - 0.52, hy + 0.56)], n=10)
    w.shape(grin + low, (255, 252, 244), 0.055)
    for t in (0.3, 0.5, 0.7):  # os dentes
        a, b = grin[int(t * (len(grin) - 1))], low[int((1 - t) * (len(low) - 1))]
        w.stroke([a, b], INK, 0.035, line=0.0, smooth=False)


def hand(w):
    """A mão em volta do bocal: a lâmpada de verdade sai daqui."""
    x, y = BULB
    w.shape(ring(x - 0.2, y + 0.42, 0.46, 0.38, -20), SKIN, shade=(SKIN_D, -0.08, -0.1))
    for a, r in ((200, 0.58), (168, 0.6), (136, 0.62)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        w.stroke([(x + r * c * 1.05, y + r * s * 0.95 + 0.12), (x + 0.34 * c, y + 0.34 * s + 0.1)], SKIN, 0.2, line=0.06, smooth=False)
    w.stroke([(x + 0.12, y + 0.74), (x + 0.42, y + 0.42)], SKIN, 0.22, line=0.06, smooth=False)  # o polegar


def draw():
    rng = random.Random(25)
    w = Wall()
    clip = spray(w, rng)
    glow(w, clip)
    cable(w)
    monkey(w)
    hand(w)
    im = w.im.resize(SIZE, Image.LANCZOS)
    # a tinta velha: o reboco aparece de leve por baixo (um grão macio, sem mudar a cor)
    a = np.asarray(im).astype(float)
    grain = np.random.default_rng(25).normal(0, 1, (SIZE[1] // 4, SIZE[0] // 4))
    soft = np.asarray(Image.fromarray(np.clip(128 + grain * 30, 0, 255).astype("uint8")).resize(SIZE, Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2)), float)
    a[..., :3] *= (1 + (soft - 128) / 128 * 0.10)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "RGBA")


if __name__ == "__main__":
    draw().save(os.path.join(HERE, "mural_beco.png"), optimize=True)
