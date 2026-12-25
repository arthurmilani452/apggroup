#!/usr/bin/env python3
"""
As três caras da tela dos robôs do Banco Cofrão (a peça Tela do CofraoRoboCorpo, art/blender/CofraoDentro.py):
  cofrao_calmo.png   de plantão: um olho maior que o outro, a pálpebra caída e a bochecha rosada
  cofrao_bravo.png   viu ladrão: os olhos em brasa, franzidos, e a veia saltada
  cofrao_negado.png  tonto, ou "cartão recusado": o X vermelho
256 x 154 px, a proporção da tela (1,9 x 1,14 studs), com os cantos redondos transparentes: serve de Decal ou num ImageLabel que ocupa a tela inteira. A boca
não está aqui: é a saída das notas, no modelo.

Rodar: python3 avenida/art/cofrao/caras.py"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, K = 256, 154, 6  # o tamanho da imagem e quantas vezes maior ela é desenhada (as bordas ficam lisas)
CANTO = 33  # o canto redondo da tela
FUNDO, FUNDO_BAIXO = (16, 24, 54), (24, 40, 88)
CIANO, CIANO_CLARO = (112, 236, 255), (226, 252, 255)
BRASA, BRASA_CLARO = (255, 116, 38), (255, 226, 120)
VERMELHO, VERMELHO_CLARO = (255, 44, 58), (255, 150, 150)
ROSA = (255, 120, 170)


def tela():
    """O fundo: o azul da tela, mais claro embaixo, com as linhas finas de monitor e um brilho de vidro no alto."""
    im = Image.new("RGB", (W * K, H * K))
    d = ImageDraw.Draw(im)
    for y in range(H * K):
        t = y / (H * K)
        d.line((0, y, W * K, y), fill=tuple(round(a + (b - a) * t) for a, b in zip(FUNDO, FUNDO_BAIXO)))
    for y in range(0, H, 6):
        d.rectangle((0, y * K, W * K, y * K + K), fill=tuple(max(0, v - 5) for v in im.getpixel((5, y * K))))
    glass = Image.new("L", im.size, 0)
    ImageDraw.Draw(glass).polygon([(p[0] * K, p[1] * K) for p in ((22, 0), (74, 0), (30, 154), (-22, 154))], fill=16)
    return Image.composite(Image.new("RGB", im.size, (255, 255, 255)), im, glass)


def acende(im, mask, cor, claro, brilho=9):
    """Põe a forma acesa: o halo em volta, a cor e o miolo mais claro."""
    halo = mask.filter(ImageFilter.GaussianBlur(brilho * K)).point(lambda v: min(255, int(v * 0.85)))
    im = Image.composite(Image.new("RGB", im.size, cor), im, halo.point(lambda v: int(v * 0.6)))
    im = Image.composite(Image.new("RGB", im.size, cor), im, mask)
    miolo = mask.filter(ImageFilter.MinFilter(6 * K // 2 * 2 + 1)).filter(ImageFilter.GaussianBlur(3 * K))
    return Image.composite(Image.new("RGB", im.size, claro), im, ImageChops.multiply(miolo, mask).point(lambda v: int(v * 0.75)))


def forma():
    return Image.new("L", (W * K, H * K), 0)


def olho(mask, x, y, w, h, r, corte=()):
    """O olho de tela: o retângulo de cantos redondos menos os polígonos de `corte` (a pálpebra)."""
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([v * K for v in (x - w / 2, y - h / 2, x + w / 2, y + h / 2)], r * K, fill=255)
    for poly in corte:
        d.polygon([(px * K, py * K) for px, py in poly], fill=0)


def disco(mask, x, y, r, v=0):
    ImageDraw.Draw(mask).ellipse([q * K for q in (x - r, y - r, x + r, y + r)], fill=v)


def calmo():
    im = tela()
    m = forma()
    olho(m, 80, 78, 62, 74, 26, [((40, 30), (120, 30), (120, 60), (40, 66))])
    olho(m, 178, 76, 54, 60, 23, [((140, 30), (220, 30), (220, 74), (140, 66))])
    disco(m, 88, 88, 14)  # cada pupila olha para um lado: bobo
    disco(m, 168, 88, 12)
    im = acende(im, m, CIANO, CIANO_CLARO)
    b = forma()
    for x in (36, 222):
        ImageDraw.Draw(b).ellipse([v * K for v in (x - 14, 112, x + 14, 126)], fill=170)
    return Image.composite(Image.new("RGB", im.size, ROSA), im, b.filter(ImageFilter.GaussianBlur(2 * K)))


def bravo():
    im = tela()
    m = forma()
    olho(m, 76, 84, 74, 66, 22, [((20, 20), (130, 20), (130, 92), (20, 46))])
    olho(m, 180, 84, 74, 66, 22, [((236, 20), (126, 20), (126, 92), (236, 46))])
    disco(m, 86, 92, 10)
    disco(m, 170, 92, 10)
    im = acende(im, m, BRASA, BRASA_CLARO, 11)
    v = forma()  # a veia de raiva: quatro cantinhos
    d = ImageDraw.Draw(v)
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        cx, cy = 128, 32
        pts = [(cx + sx * 4, cy + sy * 15), (cx + sx * 5, cy + sy * 5), (cx + sx * 15, cy + sy * 4)]
        d.line([(x * K, y * K) for x, y in pts], fill=255, width=5 * K, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([q * K for q in (x - 2.5, y - 2.5, x + 2.5, y + 2.5)], fill=255)
    return acende(im, v, VERMELHO, VERMELHO, 5)


def negado():
    im = tela()
    m = forma()
    d = ImageDraw.Draw(m)
    for s in (1, -1):
        a, b = (128 - 42 * s, 35), (128 + 42 * s, 119)
        d.line([v * K for v in (*a, *b)], fill=255, width=25 * K)
        for x, y in (a, b):
            d.ellipse([q * K for q in (x - 12.5, y - 12.5, x + 12.5, y + 12.5)], fill=255)
    return acende(im, m, VERMELHO, VERMELHO_CLARO, 13)


def salva(nome, im):
    a = Image.new("L", im.size, 0)
    ImageDraw.Draw(a).rounded_rectangle((0, 0, W * K - 1, H * K - 1), CANTO * K, fill=255)
    im.putalpha(a)
    out = im.resize((W, H), Image.LANCZOS)
    out.save(os.path.join(HERE, nome + ".png"), optimize=True)
    return out


def main():
    return {nome: salva("cofrao_" + nome, f()) for nome, f in (("calmo", calmo), ("bravo", bravo), ("negado", negado))}


if __name__ == "__main__":
    main()
