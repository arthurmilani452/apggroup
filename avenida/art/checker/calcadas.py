#!/usr/bin/env python3
"""
Gera as imagens do chão da rua de cada zona e a poça de luz dos postes (24/12; builder/ruas.py diz onde cada uma vai):
  calcada_caquinho.png  Bairro: a calçada de caquinho (os cacos de ladrilho vermelho, amarelo e preto no rejunte claro)
  calcadao_ondas.png    Praia: as ondas de pedrinha preta e branca, uma faixa da largura da calçada
  calcada_nobre.png     Bairro Nobre: pedra clara em oitavas com o losango dourado no meio de cada quatro
  areia_beira.png       Deserto: a areia que o vento joga na beira do asfalto (recortada: transparente do lado da pista)
  poca_luz.png          a poça de luz no asfalto embaixo de cada poste (branca, a tela tinge; some do meio para a borda)
As quatro de chão repetem sem emenda no comprimento da rua (as três primeiras têm a cor pronta: a Texture vai sem tinta).

    python3 avenida/art/checker/calcadas.py [pasta]
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def cells(w, h, nx, ny, seed, jitter=0.42):
    """Cacos (Voronoi que repete nas bordas; ny par): para cada ponto, o número do caco, a distância até a junta mais perto e
    o lugar dele no caco (px). Só olha os cacos vizinhos da grade: leve na memória."""
    rng = np.random.default_rng(seed)
    gx, gy = w / nx, h / ny
    jx, jy = (rng.uniform(-jitter, jitter, (ny, nx)).astype(np.float32) for _ in range(2))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    row = (yy // gy).astype(np.int32)

    def neighbour(a, b):
        """O caco a colunas e b linhas ao lado: (número, dx, dy) do ponto até o meio dele."""
        j = row + b
        jm = j % ny
        shift = 0.5 * (jm % 2)
        i = np.floor(xx / gx - shift).astype(np.int32) + a
        im = i % nx
        return jm * nx + im, xx - (i + 0.5 + shift + jx[jm, im]) * gx, yy - (j + 0.5 + jy[jm, im]) * gy

    around = [(a, b) for b in (-2, -1, 0, 1, 2) for a in (-2, -1, 0, 1, 2)]
    best = np.full((h, w), 1e9, np.float32)
    owner = np.zeros((h, w), np.int32)
    ox, oy = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    for a, b in around:
        k, dx, dy = neighbour(a, b)
        d = dx * dx + dy * dy
        near = d < best
        best, owner, ox, oy = np.where(near, d, best), np.where(near, k, owner), np.where(near, dx, ox), np.where(near, dy, oy)
    edge = np.full((h, w), 1e9, np.float32)
    for a, b in around:
        k, dx, dy = neighbour(a, b)
        n = np.hypot(dx - ox, dy - oy)
        e = np.where(n < 1e-3, 1e9, (dx * dx + dy * dy - best) / (2 * np.maximum(n, 1e-3)))
        edge = np.minimum(edge, e)
    return owner, edge, nx * ny, ox, oy


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def shrink(a, k=2):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


def caquinho():
    """8 studs por imagem: cacos de uns 0,7 stud, sete de barro para dois amarelos e um preto."""
    w = h = 1024
    owner, edge, n, dx, dy = cells(w, h, 11, 12, 7)
    rng = np.random.default_rng(21)
    reds = [(200, 98, 74), (190, 86, 64), (212, 112, 84), (196, 94, 72)]
    yellows = [(240, 200, 118), (232, 188, 104)]
    blacks = [(86, 74, 76), (76, 66, 70)]
    kinds = rng.permutation(np.array(([0] * 7 + [1] * 2 + [2]) * (n // 10 + 1))[:n])
    tone = np.array([(reds, yellows, blacks)[k][rng.integers(len((reds, yellows, blacks)[k]))] for k in kinds], np.float32)
    tone *= rng.uniform(0.95, 1.06, (n, 1))
    img = tone[owner]
    # o caco alto: a borda de cima e da esquerda clara, a de baixo e da direita escura
    rim = 1 - smooth(edge, 5, 15)
    slope = np.clip(-(dx + dy) / 60.0, -1, 1)
    img = img * (1 + 0.16 * (rim * slope)[..., None])
    grout = np.array((226, 214, 196), np.float32)
    k = smooth(edge, 3.6, 6.6)[..., None]
    return shrink(grout * (1 - k) + img * k)


def ondas():
    """10 studs no comprimento por 5,05 na largura (a calçada inteira): duas ondas pretas entre três brancas e o filete da beira."""
    w, h = 1024, 512
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    u, v = xx / w, yy / h
    s = np.sin(2 * np.pi * u)
    arc = np.sign(s) * np.sqrt(np.clip(1 - (1 - np.abs(s)) ** 2, 0, 1))  # a onda cheia, de arcos redondos
    bands = (v - 0.5 + 0.15 * (0.55 * arc + 0.45 * s)) * 2.0
    d = np.abs((bands % 1.0) - 0.5) - 0.25  # menor que 0: a onda preta
    black = 1 - smooth(d, -0.012, 0.012)
    owner, edge, n, dx, dy = cells(w, h, 56, 28, 5, 0.3)  # as pedrinhas
    rng = np.random.default_rng(3)
    tone = rng.uniform(0.93, 1.05, n)[owner]
    white, ink = np.array((247, 242, 230), np.float32), np.array((62, 62, 74), np.float32)
    img = (white * (1 - black[..., None]) + ink * black[..., None]) * tone[..., None]
    joint = (1 - smooth(edge, 0.6, 2.0))[..., None]
    img = img * (1 - 0.13 * joint)
    rim = (np.minimum(v, 1 - v) < 0.045)[..., None]
    return shrink(np.where(rim, ink * tone[..., None], img))


def nobre():
    """5 studs por 5,05: duas por duas oitavas de pedra clara, o losango dourado nos cantos."""
    w = h = 1024
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    c = w / 2
    lx, ly = (xx % c) - c / 2, (yy % c) - c / 2
    diamond = (c / 2 - np.abs(lx)) + (c / 2 - np.abs(ly))  # a distância ao canto da oitava (em losango)
    size = 0.21 * c
    to_dot = (diamond - size) / np.sqrt(2)
    to_side = np.minimum(c / 2 - np.abs(lx), c / 2 - np.abs(ly))
    rng = np.random.default_rng(9)
    owner = ((xx // c).astype(int) + 2 * (yy // c).astype(int))
    tone = np.array([1.0, 0.972, 0.985, 0.962], np.float32)[owner]
    vein = sum(np.sin((xx * a + yy * b) * 2 * np.pi / w + p) for a, b, p in ((1, 2, 0.3), (3, -1, 1.7), (2, 3, 4.0))) / 3
    stone = np.array((248, 240, 224), np.float32) * (tone * (1 + 0.018 * vein))[..., None]
    rim = 1 - smooth(np.minimum(to_side, np.where(to_dot > 0, to_dot, 1e9)), 6, 26)
    shade = np.where((lx + ly) < 0, 0.035, -0.055)
    stone = stone * (1 + rim * shade)[..., None]
    gold = np.array((226, 188, 118), np.float32) * np.where(to_dot < -8, 1.0, 0.94)[..., None]
    img = np.where((to_dot < 0)[..., None], gold, stone)
    grout = np.array((196, 180, 152), np.float32)
    line = np.where(to_dot > 0, np.minimum(to_side, to_dot), -to_dot)
    k = smooth(line, 3.0, 6.0)[..., None]
    del rng
    return shrink(grout * (1 - k) + img * k)


def wave_noise(u, seed, waves):
    rng = np.random.default_rng(seed)
    out = np.zeros_like(u)
    total = 0.0
    for f, a in waves:
        out += a * np.sin(2 * np.pi * f * u + rng.uniform(0, 6.28))
        total += a
    return out / total


def areia():
    """16 studs no comprimento, a areia no meio e as línguas compridas do vento dos dois lados (ruas.SAND: a faixa fica centrada na face do
    meio-fio, que esconde a metade de fora; por isso não importa de que lado a imagem cai). Nunca uma faixa reta."""
    w, h = 2048, 1024
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    u, v = xx / w, yy / h
    out = np.abs(v - 0.5) * 2  # 0 no meio, 1 na beira da imagem
    side = v < 0.5
    waves = ((1, 1.0), (2, 0.9), (3, 0.75), (5, 0.4))
    reach = np.where(side, wave_noise(u, 4, waves), wave_noise(u, 21, waves)) * 0.32 + 0.50
    fine = np.where(side, wave_noise(u, 8, ((9, 1.0), (13, 0.7))), wave_noise(u, 17, ((8, 1.0), (15, 0.7)))) * 0.035
    d = out - (reach + fine)  # menor que 0: areia
    alpha = 1 - smooth(d, -0.16, 0.03)
    ripple = np.sin((v * 34 + 0.5 * wave_noise(u, 31, ((2, 1.0), (3, 0.8)))) * 2 * np.pi)
    sand = np.array((238, 202, 140), np.float32) * (1 + 0.022 * ripple + 0.05 * smooth(-d, 0.0, 0.4) - 0.02)[..., None]
    return shrink(np.dstack([sand, alpha * 255]))


def poca():
    n = 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) + 0.5
    r = np.hypot(xx - n / 2, yy - n / 2) / (n / 2)
    alpha = (0.5 + 0.5 * np.cos(np.pi * np.clip(r, 0, 1))) ** 1.15  # bem macia: some sem borda
    return Image.fromarray(np.dstack([np.full((n, n, 3), 255, np.uint8), np.clip(alpha * 255, 0, 255).astype(np.uint8)]).astype(np.uint8))


IMAGES = {"calcada_caquinho": caquinho, "calcadao_ondas": ondas, "calcada_nobre": nobre, "areia_beira": areia, "poca_luz": poca}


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
