"""O tijolo de vidro da parede dos fundos do Arcade (builder/neon_chao.py, 25/12): a luz das máquinas aparece borrada do outro lado, um
pouco diferente em cada bloco, como em vidro de verdade. A moldura em volta é de verdade (Beco.py). Repete-se nas duas janelas do beco.

  vidro_beco.png   5,2 x 2,6 studs, 1024 x 512

Rodar: python3 avenida/art/checker/vidro_beco.py"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1024, 512
COLS, ROWS = 6, 3
K = 2  # desenha K vezes maior e reduz
JOINT = 0.055  # meia junta, em blocos
CORNER = 0.17
# as luzes de dentro: (x, y, raio) em blocos, a cor e a força
GLOW = (((0.7, 2.3, 1.5), (255, 96, 178), 1.0), ((2.3, 0.9, 1.25), (255, 190, 104), 0.85), ((3.5, 2.5, 1.3), (150, 92, 240), 1.0),
        ((4.5, 1.0, 1.2), (72, 214, 236), 0.95), ((5.7, 2.4, 1.2), (255, 96, 178), 0.9))
NIGHT = np.array((74, 40, 128), np.float32)
MORTAR = np.array((58, 42, 112), np.float32)


def inside(x, y):
    """O que há atrás do vidro no ponto (x, y), em blocos: borrões de luz num fundo roxo."""
    out = np.repeat(NIGHT[None, None], x.shape[0], 0).repeat(x.shape[1], 1)
    for (cx, cy, r), color, force in GLOW:
        k = np.exp(-(((x - cx) ** 2 + (y - cy) ** 2) / (r * r) * 1.6))[..., None] * force
        out = out * (1 - k) + np.array(color, np.float32) * k
    return out


def main():
    ys, xs = np.mgrid[0:H * K, 0:W * K].astype(np.float32)
    x, y = (xs + 0.5) / (W * K) * COLS, (ys + 0.5) / (H * K) * ROWS
    i, j = np.floor(x), np.floor(y)
    u, v = (x - i) * 2 - 1, (y - j) * 2 - 1  # de -1 a 1 dentro do bloco
    # o bloco: um quadrado de cantos redondos; edge = a distância até a beira dele (positiva dentro)
    half = 1 - 2 * JOINT
    qx, qy = np.abs(u) - (half - 2 * CORNER), np.abs(v) - (half - 2 * CORNER)
    edge = 2 * CORNER - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
    # o vidro curvo: cada bloco mostra um pedaço maior do que está atrás, de cabeça para baixo, com uma ondinha
    wave = 0.05 * np.sin(6.0 * u + 1.7 * i + 2.1 * v) + 0.04 * np.sin(5.0 * v - 2.3 * j + 1.3 * u)
    lens = 0.95
    seen = inside(i + 0.5 - lens * u * (0.55 + 0.45 * u * u) + wave, j + 0.5 - lens * v * (0.55 + 0.45 * v * v) - wave)
    # o relevo: a beira de cima clara, a de baixo escura, e um brilho macio no canto
    rim = np.clip(1 - edge / 0.2, 0, 1) ** 1.4
    lit = np.clip((-0.45 * u - 0.9 * v), -1, 1)
    seen = seen * (1 - 0.34 * rim * np.clip(-lit, 0, 1))[..., None]
    white = (0.42 * rim * np.clip(lit, 0, 1))[..., None]
    seen = seen * (1 - white) + np.array((255, 236, 250), np.float32) * white
    ring = np.exp(-(((edge - 0.3) / 0.045) ** 2)) * 0.2  # o degrau redondo de dentro do bloco e as ondas do vidro
    ripple = 0.07 * np.sin(17.0 * (u * 0.35 + v) + 3.0 * np.sin(2.6 * u + i)) * np.clip((edge - 0.34) / 0.1, 0, 1)
    seen = seen * (1 + ripple)[..., None]
    seen = seen + (255 - seen) * ring[..., None]
    gleam = np.exp(-(((u + 0.42) / 0.2) ** 2 + ((v + 0.5) / 0.1) ** 2))[..., None] * 0.6
    seen = seen * (1 - gleam) + np.array((255, 246, 252), np.float32) * gleam
    glass = np.clip(edge / 0.03, 0, 1)[..., None]
    deep = np.clip(1 + edge / 0.09, 0, 1)[..., None]  # a junta é mais escura rente ao vidro
    img = seen * glass + MORTAR * (1.0 - 0.35 * deep) * (1 - glass)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    im.save(os.path.join(HERE, "vidro_beco.png"), optimize=True)


if __name__ == "__main__":
    main()
