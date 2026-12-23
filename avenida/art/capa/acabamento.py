"""O acabamento das artes da capa em Pillow: contorno, brilho, fundo do ícone, logo e carimbo BETA."""
import math
import os

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTE = os.path.join(HERE, "Bangers-Regular.ttf")
TINTA = (14, 16, 39)


def engordar(alfa, r):
    """A máscara crescida r pixels em volta (dilatação por um disco, feita no dobro do tamanho para a borda sair lisa)."""
    r = int(round(r * 2))
    if r <= 0:
        return alfa
    m = np.asarray(alfa.resize((alfa.width * 2, alfa.height * 2), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.5))) > 110
    H, W = m.shape
    p = np.pad(m, r).astype(np.int32)
    soma = np.concatenate([np.zeros((p.shape[0], 1), np.int32), np.cumsum(p, axis=1, dtype=np.int32)], axis=1)
    out = np.zeros((H, W), bool)
    x = np.arange(W) + r
    for dy in range(-r, r + 1):
        w = int(math.sqrt(r * r - dy * dy) + 0.5)
        linhas = soma[r + dy:r + dy + H]
        out |= (linhas[:, x + w + 1] - linhas[:, x - w]) > 0
    return Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)).resize(alfa.size, Image.BOX)


def chapa(tam, cor, alfa):
    im = Image.new("RGBA", tam, (*cor, 0))
    im.putalpha(alfa)
    return im


def deslocada(alfa, dx, dy):
    out = Image.new("L", alfa.size, 0)
    out.paste(alfa, (int(dx), int(dy)))
    return out


def montar(fundo, frente, contorno=10, cor=TINTA, sombra=(0, 0), halo=None, tampa=None):
    """Põe a camada da frente no fundo com contorno de tinta, sombra dura e, se pedir, um halo claro (cor, raio, força).
    tampa: o polígono de algo do fundo que fica na frente da camada (um balcão): o contorno não passa por cima dele."""
    im = fundo.convert("RGBA")
    alfa = frente.getchannel("A").point(lambda v: 255 if v > 200 else int(v * 255 / 200))
    borda = engordar(alfa, contorno)
    if tampa:
        ImageDraw.Draw(borda).polygon(tampa, fill=0)
    if halo:
        c, r, f = halo
        im.alpha_composite(chapa(im.size, c, borda.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * f)))))
    if any(sombra):
        im.alpha_composite(chapa(im.size, cor, deslocada(borda, *sombra)))
    im.alpha_composite(chapa(im.size, cor, borda))
    im.alpha_composite(frente)
    return im


def _grade(T):
    y, x = np.mgrid[0:T[1], 0:T[0]].astype(np.float32)
    return x / T[0], y / T[1]


def _img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


def fundo_sirene(T, centro=(0.5, 0.47)):
    """Fundo do ícone: a luz da polícia girando, azul de um lado e vermelha do outro, com raios e pontos de quadrinho."""
    x, y = _grade(T)
    dx, dy = x - centro[0], y - centro[1]
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    lado = np.clip(0.5 + dx * 3.2 + dy * 0.5, 0, 1)[..., None]
    azul, verm = np.array([22, 96, 255.0]), np.array([255, 34, 58.0])
    cor = azul * (1 - lado) + verm * lado
    raio = (np.sin(ang * 14 + 0.4) > 0).astype(np.float32)
    raio = np.asarray(Image.fromarray((raio * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255
    claro = np.array([90, 190, 255.0]) * (1 - lado) + np.array([255, 120, 70.0]) * lado
    cor = cor + (claro - cor) * (0.55 * raio * np.clip(r * 2.2, 0.15, 1))[..., None]
    miolo = np.exp(-(r / 0.30) ** 2)[..., None]
    cor = cor + (np.array([255, 246, 214.0]) - cor) * miolo * 0.95
    escuro = np.clip((r - 0.42) / 0.5, 0, 1)[..., None]
    cor = cor * (1 - 0.55 * escuro)
    # pontos de quadrinho nas quinas
    p = T[0] / 34
    u, v = (x * T[0] + y * T[1]) / math.sqrt(2) / p, (x * T[0] - y * T[1]) / math.sqrt(2) / p
    d = np.hypot((u % 1) - 0.5, (v % 1) - 0.5)
    raio_p = np.clip((r - 0.40) * 1.1, 0, 0.42)
    m = np.clip((raio_p - d) * p / 1.5 + 0.5, 0, 1) * (raio_p > 0.02)
    cor = cor * (1 - 0.35 * m[..., None])
    return _img(cor)


def vivo(im, cor=1.16, curva=0.22):
    """Cor mais viva e uma curva em S leve."""
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32) / 255
    cinza = (rgb @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
    rgb = np.clip(cinza + (rgb - cinza) * cor, 0, 1)
    s = rgb * rgb * (3 - 2 * rgb)
    return _img((rgb + (s - rgb) * curva) * 255)


def carimbo(letras, alto, giro=8, cor=(255, 214, 40), cor2=(255, 150, 20), letra=TINTA, brilho=(255, 236, 130)):
    """Carimbo: letras de tinta numa chapa amarela com contorno e sombra dura, um pouco girado."""
    k = 2
    f = ImageFont.truetype(FONTE, int(alto * k * 0.74))
    x0, y0, x1, y1 = f.getbbox(letras)
    W, H = int(x1 - x0 + alto * k * 0.42), int(alto * k * 0.86)
    im = Image.new("RGBA", (W + 60 * k, H + 60 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o, r = 24 * k, int(alto * k * 0.16)
    b = int(alto * k * 0.055)
    d.rounded_rectangle((o - b, o - b, o + W + b, o + H + b * 2.6), r + b, fill=TINTA)
    grad = np.linspace(0, 1, H)[:, None, None]
    placa = _img(np.broadcast_to(np.array(cor, np.float32) * (1 - grad) + np.array(cor2, np.float32) * grad, (H, W, 3)))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), r, fill=255)
    im.paste(placa, (o, o), m)
    d.rounded_rectangle((o + b, o + b, o + W - b, o + H * 0.40), r // 2, fill=(*brilho, 255))
    d.text((o + W / 2, o + H / 2 + alto * k * 0.02), letras, font=f, fill=letra, anchor="mm", stroke_width=0 if letra == TINTA else int(b * 0.8), stroke_fill=TINTA)
    im = im.rotate(giro, Image.BICUBIC, expand=True)
    im = im.crop(im.getbbox())
    return im.resize((im.width // k, im.height // k), Image.LANCZOS)


def zoom_borrado(im, centro, forca=0.05, passos=14):
    """Borrão de velocidade: a imagem somada a cópias cada vez maiores em volta do ponto de fuga."""
    W, H = im.size
    soma = np.zeros((H, W, 3), np.float32)
    for i in range(passos):
        k = 1 / (1 + forca * i / (passos - 1))
        cx, cy = centro[0] * W, centro[1] * H
        soma += np.asarray(im.convert("RGB").transform((W, H), Image.AFFINE, (k, 0, cx * (1 - k), 0, k, cy * (1 - k)), Image.BICUBIC), dtype=np.float32)
    return _img(soma / passos)


def brilho(im, limite=0.80, raio=26, forca=0.55):
    """O clarão das luzes: o que passa do limite se espalha em volta."""
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32) / 255
    claro = rgb * np.clip((rgb.max(axis=2, keepdims=True) - limite) / (1 - limite), 0, 1)
    c = _img(claro * 255).convert("RGB")
    soma = sum(np.asarray(c.filter(ImageFilter.GaussianBlur(raio * k)), dtype=np.float32) / 255 * f for k, f in ((0.35, 0.5), (1, 0.5), (2.4, 0.45)))
    return _img((1 - (1 - rgb) * (1 - np.clip(soma * forca, 0, 1))) * 255)


def cena(fundo, frentes, fuga=(0.5, 0.42), forca=0.06, cor=TINTA, vinheta=0.35, halo=None):
    """Acabamento de cena: o fundo com borrão de velocidade e os personagens nítidos com contorno. frentes: [(camada, contorno)] ou
    [(camada, contorno, tampa)], do mais longe para o mais perto."""
    T = fundo.size
    x, y = _grade(T)
    fundo = brilho(fundo)
    im = fundo
    if forca:
        longe = np.clip((np.hypot((x - fuga[0]) * 1.2, y - fuga[1]) - 0.10) / 0.35, 0, 1)
        im = Image.composite(zoom_borrado(fundo, fuga, forca), im, Image.fromarray((longe * 255).astype(np.uint8)))
    if vinheta:
        v = np.clip((np.hypot((x - 0.5) * 1.1, y - 0.5) - 0.38) / 0.5, 0, 1)
        im.alpha_composite(chapa(T, (24, 10, 60), Image.fromarray((v * 255 * vinheta).astype(np.uint8))))
    for camada, contorno, *tampa in frentes:
        im = montar(im, camada, contorno, cor, halo=halo, tampa=tampa[0] if tampa else None)
    return im


def somar_luz(im, luz, raio=14, forca=1.1):
    """Põe um raio de laser por cima da cena: o miolo e o clarão em volta."""
    base = np.asarray(im.convert("RGB"), dtype=np.float32) / 255
    alfa = np.asarray(luz.getchannel("A"), dtype=np.float32)[..., None] / 255
    cor = np.asarray(luz.convert("RGB"), dtype=np.float32) / 255
    c = _img(cor * alfa * 255).convert("RGB")
    soma = sum(np.asarray(c.filter(ImageFilter.GaussianBlur(raio * k)), dtype=np.float32) / 255 * f for k, f in ((0.3, 0.9), (1, 0.9), (2.6, 0.8)))
    base = base * (1 - alfa) + np.clip(cor + 0.05, 0, 1) * alfa
    return _img((1 - (1 - base) * (1 - np.clip(soma * forca, 0, 1))) * 255)


def feixe(im, origem, giro, abre, cor, forca):
    """Luz de sirene no ar: uma fatia que sai da origem (0 a 1 na foto) no ângulo `giro` (graus, 0 à direita, para baixo positivo)."""
    x, y = _grade(im.size)
    dx, dy = (x - origem[0]) * im.width / im.height, y - origem[1]
    r = np.hypot(dx, dy)
    dif = np.abs((np.degrees(np.arctan2(dy, dx)) - giro + 180) % 360 - 180)
    f = np.clip((abre / 2 - dif) / 2.5, 0, 1) * np.exp(-r / 0.75) * np.clip(r / 0.03, 0, 1)
    base = np.asarray(im.convert("RGB"), dtype=np.float32) / 255
    luz = np.array(cor, np.float32) / 255 * (f * forca)[..., None]
    return _img((1 - (1 - base) * (1 - luz)) * 255)


def calma(im, comeca, forca=0.45):
    """Escurece devagar a parte de baixo: o chão liso onde vão a barra e as dicas."""
    _, y = _grade(im.size)
    v = np.clip((y - comeca) / (1 - comeca), 0, 1) * forca
    im = im.convert("RGBA")
    im.alpha_composite(chapa(im.size, (20, 14, 48), Image.fromarray((v * 255).astype(np.uint8))))
    return im


def macio(camada, raio):
    """A camada um pouco fora de foco (sem puxar o preto do vazio para a borda)."""
    v = np.asarray(camada, dtype=np.float32) / 255
    pre = Image.fromarray((np.concatenate([v[..., :3] * v[..., 3:], v[..., 3:]], axis=2) * 255).astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(raio))
    p = np.asarray(pre, dtype=np.float32) / 255
    return Image.fromarray((np.concatenate([p[..., :3] / np.maximum(p[..., 3:], 1e-3), p[..., 3:]], axis=2).clip(0, 1) * 255).astype(np.uint8), "RGBA")
