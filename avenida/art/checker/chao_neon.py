#!/usr/bin/env python3
"""
Gera as imagens do chão molhado da Cidade Neon (25/12; builder/neon_chao.py diz onde cada uma vai):
  chao_neon.png       o calçadão atrás da calçada: pedrinha azul-arroxeada em leque (os arcos redondos), molhada de chuva. Repete
                      sem emenda nos dois sentidos, 16 studs por imagem, e a cor já vem pronta
  reflexo_neon.png    o reflexo de um letreiro no chão: uma faixa fina e comprida, cortada pela água (branca, a tela tinge)
  reflexo_faixas.png  o reflexo de uma fachada: várias faixas finas, cada uma do seu tamanho (branca, a tela tinge)
  poca_neon.png       a poça grande, de contorno redondo e água escura, com um pedaço do céu rosa e a sombra dos prédios (cor pronta)
Nas duas de reflexo a FONTE da luz fica em cima da imagem (v = 0) e o borrão desce até sumir.

    python3 avenida/art/checker/chao_neon.py [pasta]
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def grid(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    return xx, yy


def shrink(a, k=2):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


def tile_noise(xx, yy, n, seed, waves):
    """Mancha macia que repete nas bordas de uma imagem n x n: soma de senos com um número inteiro de voltas."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(xx)
    for k in range(waves[0], waves[1] + 1):
        for _ in range(3):
            a, b = rng.integers(-k, k + 1), rng.integers(-k, k + 1)
            out += np.sin(2 * np.pi * (a * xx + b * yy) / n + rng.uniform(0, 6.28)) / k
    return out / np.abs(out).max()


def ripple(v, seed, waves):
    """Um tremor da água ao longo de v (0 a 1): entre -1 e 1."""
    rng = np.random.default_rng(seed)
    out, total = np.zeros_like(v), 0.0
    for f, a in waves:
        out += a * np.sin(2 * np.pi * f * v + rng.uniform(0, 6.28))
        total += a
    return out / total


FAN = 4  # o raio de cada leque, em studs: 2 por linha e 4 linhas numa imagem de 16
RINGS = 7  # as fileiras de pedrinha de cada leque
STONE = 0.74  # o comprimento de cada pedrinha ao longo do arco, em studs


def chao():
    n, studs = 2048, 16
    px = n / studs
    R = FAN * px
    xx, yy = grid(n, n)
    # de qual leque é cada ponto: dos que o cobrem, o da linha mais embaixo (cada linha cobre a de cima, como telha)
    r = np.full((n, n), 1e9, np.float32)
    turn = np.zeros((n, n), np.float32)
    fan = np.zeros((n, n), np.int32)
    rows, cols = studs // FAN, studs // (2 * FAN)
    for j in range(-1, rows + 1):  # de cima para baixo: o de baixo por cima
        cy = j * R
        for i in range(-1, cols + 1):
            cx = (2 * i + (j % 2)) * R
            dx, dy = xx - cx, yy - cy
            d = np.hypot(dx, dy)
            hit = d <= R * 1.0005
            r = np.where(hit, d, r)
            turn = np.where(hit, np.arctan2(dy, dx), turn)
            fan = np.where(hit, (j % rows) * cols + (i % cols), fan)
    w = R / RINGS
    ring = np.clip((r / w).astype(np.int32), 0, RINGS - 1)
    count = np.maximum(3, np.round(2 * np.pi * (ring + 0.5) * w / (STONE * px))).astype(np.int32)  # quantas pedras na volta
    rng = np.random.default_rng(12)
    start = rng.uniform(0, 1, (rows * cols, RINGS)).astype(np.float32)[fan, ring]
    a = (turn / (2 * np.pi) + 0.5) * count + start
    stone = np.floor(a).astype(np.int32) % count
    along = (a - np.floor(a) - 0.5) * 2 * np.pi * (ring + 0.5) * w / count  # px ao longo do arco, 0 no meio da pedra
    across = r - (ring + 0.5) * w
    half_a, half_c = np.pi * (ring + 0.5) * w / count, w / 2
    # a pedrinha de quinas redondas: a distância até a borda (negativa dentro)
    round_ = 0.17 * px
    qa, qc = np.abs(along) - (half_a - round_), np.abs(across) - (half_c - round_)
    edge = np.hypot(np.maximum(qa, 0), np.maximum(qc, 0)) + np.minimum(np.maximum(qa, qc), 0) - round_
    key = (fan * 97 + ring * 31 + stone * 7) % 4099
    tone, warm, shine = (rng.uniform(lo, hi, 4099).astype(np.float32)[key] for lo, hi in ((0.90, 1.10), (-1.0, 1.0), (0.0, 1.0)))
    base = np.array((146, 134, 196), np.float32)
    light = np.array((198, 178, 232), np.float32)  # a fileira de fora de cada leque: é ela que desenha as escamas redondas
    k = np.where(ring == RINGS - 1, 1.0, np.where(ring == RINGS - 4, 0.35, 0.0))[..., None]
    img = (base * (1 - k) + light * k) * tone[..., None]
    img += warm[..., None] * np.array((7, -2, 5), np.float32)
    # molhado: cada pedra tem um fio de luz do lado de cima e escurece do lado de baixo, e umas poucas brilham mais
    up = np.clip(-across * np.sin(turn) / half_c, -1, 1)
    inside = 1 - smooth(edge, -0.10 * px, -0.02 * px)
    rim = inside * smooth(edge, -0.30 * px, -0.12 * px)
    img += (rim * np.clip(up, 0, 1) * 46)[..., None] * np.array((0.95, 0.90, 1.0), np.float32)
    img *= (1 - 0.16 * rim * np.clip(-up, 0, 1))[..., None]
    spot = np.exp(-((along / (0.42 * half_a)) ** 2 + ((across + 0.15 * half_c * np.sign(up)) / (0.30 * half_c)) ** 2))
    img += (spot * np.where(shine > 0.88, 58, 9))[..., None] * np.array((1.0, 0.86, 1.05), np.float32)
    # a água junta em manchas grandes e macias (mais escuras e azuis) e o resto seca um pouco (mais claro e lilás)
    wet = tile_noise(xx, yy, n, 5, (1, 3))
    img *= (1 + 0.07 * wet)[..., None]
    img += (np.clip(wet, 0, 1) * 7)[..., None] * np.array((1.1, 0.3, 0.9), np.float32)
    joint = np.array((78, 68, 134), np.float32)  # a junta: escura, nunca preta
    m = smooth(edge, -0.045 * px, 0.015 * px)[..., None]
    return shrink(img * (1 - m) + joint * m)


def white(alpha):
    a = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([np.full((*a.shape, 3), 255, np.uint8), a]))


def reflexo():
    """256 x 1024, a fonte em cima: a faixa fina do letreiro no chão molhado. O miolo é estreito e treme, a água corta ele em riscos cada
    vez mais separados e um halo bem fraco abre em volta."""
    w, h = 256, 1024
    xx, yy = grid(w, h)
    u, v = (xx / w - 0.5) * 2, yy / h
    sway = 0.07 * v * ripple(v, 3, ((5, 1.0), (9, 0.8), (17, 0.5)))
    wide = 0.15 + 0.13 * v + 0.045 * ripple(v, 8, ((11, 1.0), (23, 0.9), (41, 0.7)))
    core = np.exp(-(((u - sway) / wide) ** 2)) * 0.80
    halo = np.exp(-((u / (0.40 + 0.16 * v)) ** 2)) * 0.28
    gaps = ripple(v, 14, ((13, 1.0), (27, 1.0), (47, 0.8), (71, 0.5)))  # as ondas: perto da parede o risco é inteiro, longe ele falha
    cut = 1 - (0.25 + 0.75 * smooth(v, 0.0, 0.60)) * smooth(-gaps, -0.05, 0.45) * 0.85
    side = np.clip(1 - np.abs(u), 0, 1) ** 0.5
    return white((core * cut + halo) * side * smooth(v, 0.0, 0.02) * (1 - smooth(v, 0.0, 1.0)) ** 0.9)


# as faixas de uma fachada: (lado, meia largura, até onde vai, força), do -1 ao 1 da imagem
STRIPES = ((-0.86, 0.020, 0.52, 0.55), (-0.62, 0.014, 0.90, 0.85), (-0.41, 0.024, 0.60, 0.50), (-0.17, 0.016, 1.00, 1.00),
           (0.06, 0.012, 0.44, 0.55), (0.27, 0.022, 0.80, 0.75), (0.52, 0.013, 0.96, 0.90), (0.70, 0.018, 0.40, 0.45), (0.88, 0.015, 0.70, 0.65))


def faixas():
    """512 x 1024: as luzes da fachada inteira no chão, em faixas finas e compridas de tamanhos diferentes, cada uma tremendo no
    tempo dela e sumindo com a distância."""
    w, h = 512, 1024
    xx, yy = grid(w, h)
    u, v = (xx / w - 0.5) * 2, yy / h
    out = np.zeros_like(u)
    for k, (at, half, far, power) in enumerate(STRIPES):
        sway = (0.006 + 0.020 * v) * ripple(v, 40 + k, ((7, 1.0), (15, 0.9), (31, 0.7)))
        wide = half * (0.9 + 1.1 * v) * (1 + 0.30 * ripple(v, 60 + k, ((13, 1.0), (29, 0.8))))
        d = (u - at - sway) / wide
        gaps = ripple(v, 80 + k, ((15, 1.0), (31, 1.0), (57, 0.8)))
        cut = 1 - (0.20 + 0.80 * smooth(v / far, 0.0, 0.70)) * smooth(-gaps, -0.05, 0.45) * 0.85
        line = np.exp(-(d ** 2)) * cut + np.exp(-((d / 3.6) ** 2)) * 0.18
        out += line * power * (1 - smooth(v / far, 0.0, 1.0)) ** 0.9
    sides = smooth(1 - np.abs(u), 0.0, 0.06)
    return white(out * sides * smooth(v, 0.0, 0.02))


def cloud(x, y, blobs):
    """Nuvem de bolinhas: 1 dentro, macia na borda (em unidades da poça, -1 a 1)."""
    d = np.full_like(x, 9.0)
    for bx, by, br in blobs:
        d = np.minimum(d, np.hypot(x - bx, (y - by) * 1.35) - br)
    return 1 - smooth(d, -0.03, 0.05)


def poca():
    """1024 x 704: a poça funda e escura. O céu rosa aparece só no lado de longe (o de cima da imagem, o dos prédios) e se desfaz em
    riscos deitados até sobrar a água escura; os prédios são sombras moles penduradas na beira, com umas janelas acesas. Em volta a
    pedra encharcada escurece aos poucos, sem linha branca: só um fio de brilho em dois pedaços da beira."""
    n = 2048
    w, h = n, 1408
    xx, yy = grid(w, h)
    x, y = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    a = np.arctan2(y, x)
    shape = 0.78 + 0.070 * np.sin(2 * a + 0.7) + 0.050 * np.sin(3 * a + 2.1) + 0.030 * np.sin(5 * a + 4.0) + 0.010 * np.sin(8 * a + 1.0)
    d = np.hypot(x, y) - shape  # negativo: água
    # a água mexe: riscos deitados, compridos no x e curtos no y
    calm = (np.sin(y * 34 + 2.2 * np.sin(x * 2.1 + 0.8)) + 0.8 * np.sin(y * 57 + 1.7 * np.sin(x * 3.3 + 2.0) + 1.0)
            + 0.5 * np.sin(y * 91 + 1.3 * np.sin(x * 4.7) + 2.0)) / 2.3
    q = x + 0.016 * calm
    deep = np.array((30, 24, 70), np.float32)  # a água: mais escura do que a pedra
    stops = ((-0.80, (255, 176, 196)), (-0.35, (250, 140, 202)), (0.10, (196, 104, 206)), (0.60, (120, 74, 178)))
    sky = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        sky[..., c] = np.interp(y, [t[0] for t in stops], [t[1][c] for t in stops])
    puffs = cloud(q, y, ((0.30, -0.16, 0.07), (0.41, -0.20, 0.11), (0.54, -0.16, 0.08)))
    sky = sky * (1 - 0.55 * puffs[..., None]) + np.array((255, 220, 232), np.float32) * 0.55 * puffs[..., None]
    seen = smooth(-0.06 - y + 0.10 * np.sin(2.6 * x + 0.5) + 0.27 * calm, -0.24, 0.30) * 0.80  # quanto do céu se vê em cada ponto
    seen = seen * smooth(-d, 0.0, 0.13)  # na beira a água é rasa e só escurece a pedra
    glow = np.zeros_like(x)
    for bx, half, low in ((-0.44, 0.13, -0.24), (-0.10, 0.15, -0.02), (0.22, 0.10, -0.40)):
        inside = (1 - smooth(np.abs(q - bx), half - 0.03, half + 0.02)) * (1 - smooth(y, low - 0.05, low + 0.05))
        seen = seen * (1 - 0.80 * inside)
        for wx, wy in ((-0.45, 0.16), (0.40, 0.16), (-0.45, 0.42), (0.40, 0.66)):
            glow += np.exp(-(((x + 0.004 * calm - bx - wx * half) / 0.024) ** 2 + ((y - low + wy) / 0.055) ** 2)) * inside
    img = deep * (1 - seen[..., None]) + sky * seen[..., None]
    img += np.clip(glow, 0, 1)[..., None] * np.array((200, 140, 70), np.float32) * 0.75
    # um anel de chuva na água escura, e o fio de brilho da beira, só em dois pedaços
    r = np.hypot(x + 0.16, (y - 0.42) * 1.25)
    img += (np.sin(r * 2 * np.pi / 0.075) * np.exp(-((r / 0.20) ** 2)) * smooth(r, 0.0, 0.05) * 16)[..., None]
    turn = np.degrees(a) % 360
    arcs = np.exp(-(((turn - 232) / 34) ** 2)) + 0.75 * np.exp(-(((turn - 52) / 24) ** 2))
    img += (np.exp(-(((d + 0.030) / 0.0075) ** 2)) * arcs)[..., None] * np.array((190, 150, 205), np.float32) * 0.8
    water = 1 - smooth(d, -0.060, 0.015)
    damp = (1 - smooth(d, -0.02, 0.20)) * 0.62  # a pedra encharcada em volta
    alpha = water * 0.90 + (1 - water) * damp
    img = img * water[..., None] + np.array((22, 16, 58), np.float32) * (1 - water[..., None])
    edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))
    return shrink(np.dstack([img, alpha * smooth(edge, 0, 24) * 255]))


IMAGES = {"chao_neon": chao, "reflexo_neon": reflexo, "reflexo_faixas": faixas, "poca_neon": poca}


def main(argv):
    out = argv[0] if argv else HERE
    for name, make in IMAGES.items():
        path = os.path.join(out, f"{name}.png")
        im = make()
        if im.mode == "RGB":
            im = im.quantize(200, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        im.save(path, optimize=True)
        print(path, im.size, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv[1:])
