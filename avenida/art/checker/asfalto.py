#!/usr/bin/env python3
"""
Gera o asfalto de cada zona (o contrato da rua nova): uma imagem de 512 px que repete sem emenda nos dois sentidos, para a Texture da face de cima
da pista. A cor já vem pronta (Color3 branco) e cada imagem vale TILE = 16 studs (StudsPerTileU e V): 3 repetições na largura da avenida.
  asfalto_bairro.png      cinza azulado com as pedrinhas claras e escuras da massa
  asfalto_praia.png       mais claro, com grão de areia espalhado e uns véus de areia fina
  asfalto_deserto.png     marrom queimado de sol, com trinca fina que some e volta
  asfalto_neon.png        molhado e escuro: manchas lisas com um resto de roxo e de azul das luzes
  asfalto_nobre.png       grafite liso, com uns pontinhos dourados
  asfalto_financeiro.png  grafite de terno: a risca de giz, fina, no sentido da rua (o U da imagem é o comprimento da avenida)
Discretas de propósito: de longe cada uma vira a cor do meio (MEAN, que a esquina e o remendo usam) e nenhuma mancha marca a repetição.

    python3 avenida/art/checker/asfalto.py [pasta]
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from calcadas import cells, smooth  # noqa: E402

SIZE, TILE = 512, 16.0


def noise(seed, coarse, fine):
    """Ruído que repete nas bordas (feito nas frequências inteiras da imagem), só com manchas de fine a coarse px; média 0, desvio 1."""
    rng = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(SIZE), np.fft.fftfreq(SIZE)))
    band = np.exp(-(f * fine) ** 2 * 2) * (1 - np.exp(-(f * coarse) ** 2 * 2))
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((SIZE, SIZE))) * band).real
    return (a - a.mean()) / a.std()


def grains(seed, count, small, large, squash=0.35):
    """`count` pedrinhas (raio de small a large px, meio tortas) espalhadas com a borda macia: 0 a 1, dando a volta nas beiradas."""
    rng = np.random.default_rng(seed)
    out = np.zeros((SIZE, SIZE))
    for x, y, r, a, q, k in zip(rng.uniform(0, SIZE, count), rng.uniform(0, SIZE, count), rng.uniform(small, large, count), rng.uniform(0, np.pi, count),
                                rng.uniform(1 - squash, 1, count), rng.uniform(0.45, 1, count)):
        n = int(r + 2)
        ix, iy = np.arange(int(x) - n, int(x) + n + 1), np.arange(int(y) - n, int(y) + n + 1)
        dx, dy = np.meshgrid(ix + 0.5 - x, iy + 0.5 - y)
        u, v = dx * np.cos(a) + dy * np.sin(a), (dy * np.cos(a) - dx * np.sin(a)) / q
        dot = np.clip(r + 0.5 - np.hypot(u, v), 0, 1) * k
        spot = np.ix_(iy % SIZE, ix % SIZE)
        out[spot] = np.maximum(out[spot], dot)
    return out


def paint(color):
    return np.full((SIZE, SIZE, 3), color, float)


def over(img, mask, color, alpha=1.0):
    """Pinta `color` por cima, com a força da máscara."""
    m = np.clip(mask, 0, 1)[..., None] * alpha
    return img * (1 - m) + np.array(color, float) * m


def light(img, field, amount):
    return img * (1 + field[..., None] * amount)


def massa(base, seed, tooth=0.035, blotch=0.018):
    """A massa do asfalto: o grão fino e as manchas largas bem fracas."""
    img = light(paint(base), noise(seed, 7, 1.6), tooth)
    return light(img, noise(seed + 1, 190, 46), blotch)


def bairro():
    img = massa((112, 114, 124), 11)
    img = over(img, grains(12, 1500, 1.2, 2.7), (82, 84, 95), 0.45)
    return over(img, grains(13, 1250, 1.0, 2.5), (156, 159, 170), 0.4)


def praia():
    img = massa((143, 140, 137), 21)
    img = over(img, grains(22, 1000, 1.2, 2.6), (112, 109, 109), 0.5)
    veil = smooth(noise(23, 150, 26) + 0.35 * noise(24, 12, 2), 1.0, 2.4)
    img = over(img, veil, (214, 194, 156), 0.42)
    return over(img, grains(25, 2100, 0.7, 1.7), (238, 214, 166), 0.72)


def deserto():
    img = massa((133, 111, 97), 31, tooth=0.04)
    img = over(img, grains(32, 1100, 1.2, 2.8), (106, 86, 76), 0.5)
    img = over(img, grains(33, 900, 1.0, 2.3), (172, 146, 122), 0.5)
    # a trinca: a junta de cacos grandes, entortada pelo ruído, que aparece e some
    _, edge, _, _, _ = cells(SIZE, SIZE, 4, 4, 8, jitter=0.46)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    bend = [(noise(s, 90, 15) * 4.2 + noise(s + 40, 9, 2.4) * 0.8).round().astype(int) for s in (34, 35)]
    edge = edge[(yy + bend[0]) % SIZE, (xx + bend[1]) % SIZE]
    alive = smooth(noise(36, 200, 50), -0.35, 0.75)
    img = over(img, (1 - smooth(edge, 0.6, 2.6)) * alive, (84, 64, 56), 0.72)
    return over(img, (1 - smooth(edge, 2.0, 6.0)) * alive, (112, 90, 78), 0.3)


def neon():
    img = massa((108, 104, 140), 41, tooth=0.03, blotch=0.0)
    img = over(img, grains(42, 1000, 1.1, 2.4), (138, 135, 170), 0.42)
    level = noise(43, 170, 40) + 0.18 * noise(44, 24, 6)
    wet = smooth(level, 0.1, 0.8)  # a poça rasa: lisa, com um resto das luzes da rua dentro dela
    img = over(img, wet, (88, 84, 128), 0.8)
    img = over(img, wet * smooth(noise(45, 260, 70), -0.2, 2.0), (226, 124, 236), 0.5)
    img = over(img, wet * smooth(noise(46, 260, 70), 0.0, 2.0), (104, 208, 244), 0.55)
    return over(img, np.exp(-((level - 0.42) / 0.1) ** 2), (190, 186, 228), 0.3)  # o brilho da beirada da água


def nobre():
    img = massa((127, 128, 139), 51, tooth=0.02, blotch=0.012)
    img = over(img, grains(52, 1300, 0.8, 1.6), (146, 148, 162), 0.4)
    img = over(img, grains(54, 210, 0.7, 1.2), (240, 200, 112), 0.6)  # o pó de ouro...
    return over(img, grains(53, 62, 1.2, 2.2, squash=0.6), (255, 206, 96), 0.9)  # ...e as lascas: poucas e miúdas (muitas pareciam sujeira)


def financeiro():
    img = massa((106, 111, 129), 61, tooth=0.024, blotch=0.012)
    img = over(img, grains(62, 900, 0.8, 1.8), (127, 132, 151), 0.4)
    y = np.arange(SIZE)[:, None] + 0.5 + noise(63, 90, 20) * 0.28
    line = np.zeros((SIZE, SIZE))
    for k in range(6):  # uma risca a cada 2,67 studs, com o tremido do giz
        line = np.maximum(line, np.clip(2.1 - np.abs(y - SIZE / 6 * (k + 0.5)), 0, 1))
    chalk = 0.7 + 0.26 * np.clip(noise(64, 9, 1.4), -1.4, 1.1)
    return over(img, line * chalk, (206, 213, 232), 0.22)  # só se nota de perto: quem manda na rua são as faixas brancas da pista


IMAGES = {"asfalto_bairro": bairro, "asfalto_praia": praia, "asfalto_deserto": deserto, "asfalto_neon": neon, "asfalto_nobre": nobre,
          "asfalto_financeiro": financeiro}


def main(argv):
    out = argv[0] if argv else HERE
    for name, make in IMAGES.items():
        path = os.path.join(out, f"{name}.png")
        im = Image.fromarray(np.clip(make().round(), 0, 255).astype(np.uint8))
        mean = tuple(int(c) for c in (((np.asarray(im).reshape(-1, 3) / 255.0) ** 2.2).mean(0) ** (1 / 2.2) * 255).round())  # a média da luz, como se vê de longe
        im = im.quantize(200, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        im.save(path, optimize=True)
        print(path, im.size, os.path.getsize(path) // 1024, "KB", "cor do meio", mean)


if __name__ == "__main__":
    main(sys.argv[1:])
