"""
Os doze cartões do ladrão (a marca que fica na porta da última loja roubada) e a moldura dourada de quem é dono da avenida. Cada um tem o bicho, o
fundo e o padrão dele; embaixo, a etiqueta lisa e clara onde a tela escreve o nome com letra escura (ETIQUETA; é o CardLook.Name, do
Shared/CardLook.luau, com uma folga em volta). Saída: avenida/art/icons/Marca<Nome>.png e MarcaMoldura.png, 512 x 352, cantos redondos.

  python3 avenida/art/desenhos_cartoes.py                 # todos
  python3 avenida/art/desenhos_cartoes.py MarcaSol        # só esses
  DESENHOS_FOTOS=<pasta> python3 ...                      # guarda a foto de cada bicho ali: na outra vez só o fundo é refeito
"""
import math
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import desenhos_base as d  # noqa: E402
import desenhos_coisas as coisas  # noqa: E402
import desenhos_turma as turma  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter  # noqa: E402

W, H, S = 512, 352, 3  # o tamanho do cartão e quantas vezes maior ele é desenhado
QUINA, BEIRA = 44, 11  # o raio dos cantos (o CardLook.Corner: a tela corta a imagem nesse mesmo raio) e a grossura da beirada
ETIQUETA = (46, 264, 466, 330)  # a etiqueta do nome: x0, y0, x1, y1, em pixels do cartão; o nome fica de 56 a 456 e de 268 a 326
TINTA, PAPEL = (22, 24, 54), (255, 249, 236)


class Tela:
    """Uma camada transparente do tamanho do cartão, em pixels do cartão (o desenho é feito S vezes maior)."""

    def __init__(self, cor=(0, 0, 0, 0)):
        self.im = Image.new("RGBA", (W * S, H * S), cor)
        self.d = ImageDraw.Draw(self.im)

    def forma(self, pontos, cor):
        self.d.polygon([(x * S, y * S) for x, y in pontos], fill=cor)

    def bola(self, x, y, r, cor, oval=1.0):
        self.d.ellipse([(x - r) * S, (y - r * oval) * S, (x + r) * S, (y + r * oval) * S], fill=cor)

    def aro(self, x, y, r, larg, cor):
        self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], outline=cor, width=round(larg * S))

    def linha(self, pontos, larg, cor):
        p = [(x * S, y * S) for x, y in pontos]
        self.d.line(p, fill=cor, width=round(larg * S), joint="curve")
        for x, y in (p[0], p[-1]):
            r = larg * S / 2
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=cor)

    def poe(self, outra):
        self.im.alpha_composite(outra.im)
        self.d = ImageDraw.Draw(self.im)


def vira(pontos, x, y, giro=0.0, tam=1.0):
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    return [(x + tam * (a * c - b * s), y + tam * (a * s + b * c)) for a, b in pontos]


def ceu(cima, baixo, meio=None):
    """O fundo em degradê, de cima para baixo."""
    im = Image.new("RGBA", (1, 64))
    for k in range(64):
        t = k / 63
        a, b, q = (cima, baixo, t) if meio is None else (cima, meio, t * 2) if t < 0.5 else (meio, baixo, t * 2 - 1)
        im.putpixel((0, k), tuple(round(a[i] + (b[i] - a[i]) * q) for i in range(3)) + (255,))
    t = Tela()
    t.im = im.resize((W * S, H * S), Image.BICUBIC)
    t.d = ImageDraw.Draw(t.im)
    return t


def clarao(t, x, y, r, cor, forca=150):
    """A luz atrás do bicho."""
    q = Image.new("L", (128, 128))
    for i in range(128):
        for j in range(128):
            v = max(0.0, 1 - math.hypot(i - 63.5, j - 63.5) / 63.5)
            q.putpixel((i, j), round(forca * v * v * (3 - 2 * v)))
    q = q.resize((round(2 * r * S), round(2 * r * S)), Image.BICUBIC)
    luz = Image.new("RGBA", q.size, tuple(cor) + (0,))
    luz.putalpha(q)
    t.im.alpha_composite(luz.crop((max(0, round((r - x) * S)), max(0, round((r - y) * S)), q.width, q.height)), (max(0, round((x - r) * S)), max(0, round((y - r) * S))))
    t.d = ImageDraw.Draw(t.im)


def raios(t, x, y, n, cor, abre=0.5, giro=0.0):
    q = Tela()
    for k in range(n):
        a = 2 * math.pi * (k + giro) / n
        b = a + 2 * math.pi / n * abre
        q.forma([(x, y), (x + 700 * math.cos(a), y + 700 * math.sin(a)), (x + 700 * math.cos(b), y + 700 * math.sin(b))], cor[k % len(cor)] if isinstance(cor, list) else cor)
    t.poe(q)


def espalha(passo, desvio=0.5, giro=-14):
    """Os lugares de um padrão de papel de embrulho: filas tortas, uma sim uma não deslocada. Dá (x, y, número)."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    k = 0
    for j in range(-9, 10):
        for i in range(-9, 10):
            a, b = (i + (desvio if j % 2 else 0)) * passo, j * passo * 0.8
            x, y = W / 2 + a * c - b * s, H / 2 + a * s + b * c
            k += 1
            if -passo < x < W + passo and -passo < y < H + passo:
                yield x, y, i * 7 + j * 13 + k


# ------------------------------------------------------------------------------------------------------------------------------ os fundos

def fundo_pombo():
    t = ceu((104, 196, 255), (196, 238, 255))
    q = Tela()
    for x, y, k in espalha(62):  # as pegadas de pombo e as migalhas
        if k % 2:
            for a in (-38, 0, 38):
                q.linha(vira([(0, 4), (12 * math.sin(math.radians(a)), 4 - 15 * math.cos(math.radians(a)))], x, y, 20 * (k % 5) - 40), 3.6, (255, 255, 255, 120))
            q.linha(vira([(0, 4), (0, 11)], x, y, 20 * (k % 5) - 40), 3.6, (255, 255, 255, 120))
        else:
            for dx, dy, r in ((0, 0, 3.4), (8, 5, 2.4), (-6, 7, 2)):
                q.bola(x + dx, y + dy, r, (255, 226, 160, 210))
    t.poe(q)
    clarao(t, 256, 150, 190, (255, 255, 255), 170)
    q = Tela()
    for x, y, r in ((30, 262, 44), (82, 250, 40), (134, 268, 40), (400, 262, 46), (452, 246, 42), (500, 266, 40)):
        q.bola(x, y, r, (255, 255, 255, 235))
    q.d.rectangle([0, 262 * S, W * S, H * S], fill=(255, 255, 255, 235))
    t.poe(q)
    return t


def fundo_coxinha():
    t = ceu((236, 52, 58), (206, 26, 46))
    q = Tela()
    passo = 44
    for i in range(-8, 16):  # a toalha xadrez do boteco
        q.forma(vira([(i * passo, -400), (i * passo + passo / 2, -400), (i * passo + passo / 2, 800), (i * passo, 800)], 90, 60, 45), (255, 246, 230, 105))
    t.poe(q)
    q = Tela()
    for i in range(-10, 14):
        q.forma(vira([(-500, i * passo), (900, i * passo), (900, i * passo + passo / 2), (-500, i * passo + passo / 2)], 90, 60, 45), (255, 246, 230, 105))
    t.poe(q)
    clarao(t, 256, 150, 200, (255, 236, 170), 190)
    return t


def fundo_capivara():
    t = ceu((84, 226, 206), (12, 138, 168))
    q = Tela()
    for j in range(12):  # a água da lagoa, em escaminhas
        for i in range(-1, 12):
            x, y = i * 50 + (25 if j % 2 else 0), j * 32 + 6
            for r, a in ((22, 90), (13, 70)):
                q.d.arc([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], 190, 350, fill=(226, 255, 246, a), width=round(3.4 * S))
    t.poe(q)
    clarao(t, 256, 140, 190, (230, 255, 236), 170)
    q = Tela()
    for x, y, r, g in ((62, 236, 40, 30), (452, 226, 46, 200), (424, 70, 22, 120), (92, 62, 26, 300)):  # as folhas de vitória-régia
        pontos = [(0, 0)] + [(r * math.cos(math.radians(a)), r * 0.62 * math.sin(math.radians(a))) for a in range(18, 344, 6)]
        q.forma(vira(pontos, x, y + 4, g * 0.1), (8, 92, 96, 120))
        q.forma(vira(pontos, x, y, g * 0.1), (62, 190, 92, 255))
        q.forma(vira([(a * 0.72, b * 0.72) for a, b in pontos], x, y, g * 0.1), (104, 220, 110, 255))
    for a in range(0, 360, 45):
        q.bola(452 + 11 * math.cos(math.radians(a)), 218 + 8 * math.sin(math.radians(a)), 7, (255, 170, 206, 255))
    q.bola(452, 217, 6, (255, 220, 90, 255))
    t.poe(q)
    return t


def fundo_raio():
    t = ceu((108, 52, 236), (44, 14, 124))
    q = Tela()
    sorte = random.Random(11)
    for k in range(30):  # as trilhas de um circuito, com as bolinhas na ponta
        deitada, lado = k % 2 == 0, sorte.choice((-1, 1))
        x, y = sorte.randrange(0, 33) * 16, sorte.randrange(0, 18) * 16
        cor = ((96, 240, 255, 120), (255, 120, 230, 110), (190, 160, 255, 110))[k % 3]
        pontos, a, b = [(0, 0)], sorte.choice((32, 48, 80)), sorte.choice((16, 32))
        pontos += [(a, 0), (a + b, b * lado), (a + b + sorte.choice((32, 64)), b * lado)]
        pontos = [(x + u, y + v) if deitada else (x + v, y + u) for u, v in pontos]
        q.linha(pontos, 4, cor)
        for p in (pontos[0], pontos[-1]):
            q.bola(*p, 6.4, cor[:3] + (190,))
            q.bola(*p, 2.8, (44, 14, 124, 255))
    t.poe(q)
    clarao(t, 256, 145, 180, (255, 236, 120), 215)
    return t


def fundo_coroa():
    t = ceu((214, 34, 104), (112, 6, 62))
    q = Tela()
    p = 58
    for i in range(-3, 14):  # o estofado de cetim, com os botões dourados
        for j in range(-2, 9):
            x, y = i * p + (p / 2 if j % 2 else 0), j * p / 2
            q.forma([(x, y - p / 2), (x + p / 2, y), (x, y + p / 2)], (255, 120, 180, 36))
            q.forma([(x, y - p / 2), (x - p / 2, y), (x, y - p * 0.08)], (255, 190, 220, 44))
            q.linha([(x, y - p / 2), (x + p / 2, y)], 2.6, (84, 0, 46, 150))
            q.linha([(x, y - p / 2), (x - p / 2, y)], 2.6, (84, 0, 46, 150))
    for i in range(-3, 14):
        for j in range(-2, 9):
            x, y = i * p + (p / 2 if j % 2 else 0), j * p / 2 - p / 2
            q.bola(x, y + 1.6, 5.6, (70, 0, 36, 170))
            q.bola(x, y, 5, (255, 202, 70, 255))
            q.bola(x - 1.5, y - 1.7, 1.7, (255, 246, 190, 255))
    t.poe(q)
    clarao(t, 256, 150, 190, (255, 210, 130), 180)
    return t


def fundo_fantasma():
    t = ceu((206, 190, 255), (126, 98, 226))
    q = Tela()
    for x, y, k in espalha(84, giro=10):  # os redemoinhos de vento
        g = 40 * (k % 9)
        espiral = [((3 + 0.052 * a) * math.cos(math.radians(a)), (3 + 0.052 * a) * math.sin(math.radians(a))) for a in range(0, 560, 14)]
        q.linha(vira(espiral, x, y, g, 0.82), 4.6, (255, 255, 255, 96) if k % 2 else (96, 66, 200, 84))
    t.poe(q)
    clarao(t, 256, 150, 190, (255, 255, 255), 150)
    q = Tela()
    for x, y, r in ((20, 268, 40), (78, 276, 34), (128, 270, 36), (392, 272, 38), (446, 264, 40), (500, 270, 42), (256, 284, 60)):
        q.bola(x, y, r, (236, 228, 255, 200))
    t.poe(q)
    return t


def fundo_porco():
    t = ceu((96, 214, 108), (20, 140, 84))
    q = Tela()
    for x, y, k in espalha(66):  # chuva de moedas
        r = 17 if k % 3 else 13
        f = (1.0, 0.62, 0.84)[k % 3]
        q.d.ellipse([(x - r * f) * S, (y - r + 3) * S, (x + r * f) * S, (y + r + 3) * S], fill=(10, 96, 60, 130))
        q.d.ellipse([(x - r * f) * S, (y - r) * S, (x + r * f) * S, (y + r) * S], fill=(236, 160, 24, 235))
        q.d.ellipse([(x - (r - 3) * f) * S, (y - r + 3) * S, (x + (r - 3) * f) * S, (y + r - 3) * S], fill=(255, 214, 74, 245))
        q.d.ellipse([(x - r * 0.42 * f) * S, (y - r * 0.32) * S, (x + r * 0.42 * f) * S, (y + r * 0.32) * S], fill=(236, 160, 24, 235))
    t.poe(q)
    clarao(t, 256, 150, 200, (232, 255, 200), 200)
    return t


def fundo_sol():
    t = ceu((255, 176, 40), (255, 92, 58))
    raios(t, 256, 142, 18, (255, 238, 130, 150), 0.5)
    q = Tela()
    for r, a in ((168, 70), (132, 80)):
        q.aro(256, 142, r, 7, (255, 250, 200, a))
    t.poe(q)
    clarao(t, 256, 142, 180, (255, 250, 190), 200)
    q = Tela()  # as dunas do Museu e dois cactos
    q.forma([(0, 262)] + [(x, 252 + 16 * math.sin(x / 70 + 0.6)) for x in range(0, 513, 8)] + [(512, 352), (0, 352)], (226, 96, 40, 255))
    q.forma([(0, 290)] + [(x, 268 + 12 * math.sin(x / 52 + 2.4)) for x in range(0, 513, 8)] + [(512, 352), (0, 352)], (200, 70, 40, 255))
    for x, y, e in ((58, 250, 1.0), (462, 244, 0.82)):
        for p in ([(0, 6), (0, -58)], [(0, -22), (-19, -24), (-20, -44)], [(0, -12), (18, -14), (19, -34)]):
            q.linha(vira(p, x, y, 0, e), 14 * e, (30, 128, 84, 255))
            q.linha(vira([(a - 2.6, b) for a, b in p], x, y, 0, e), 3 * e, (120, 214, 120, 255))
    t.poe(q)
    return t


def fundo_tatu():
    t = ceu((172, 106, 62), (84, 44, 30))
    q = Tela()
    sorte = random.Random(8)
    for r, cor in ((330, (150, 90, 54)), (262, (126, 72, 44)), (204, (98, 54, 36)), (150, (66, 36, 30))):  # o túnel que ele cavou
        volta = [(256 + r * (1 + 0.035 * math.sin(5 * a + r)) * math.cos(a), 150 + r * 0.78 * (1 + 0.04 * math.sin(7 * a + 2 * r)) * math.sin(a)) for a in [2 * math.pi * k / 90 for k in range(90)]]
        q.forma(volta, cor + (255,))
    for _ in range(60):  # as pedrinhas, as minhocas e os ossos enterrados
        x, y = sorte.randrange(10, 502), sorte.randrange(8, 300)
        if math.hypot((x - 256), (y - 150) / 0.78) > 165:
            r = sorte.uniform(3, 8)
            q.bola(x, y + 1.5, r, (60, 30, 22, 120), 0.8)
            q.bola(x, y, r, sorte.choice(((206, 150, 98, 255), (228, 184, 130, 255), (142, 92, 62, 255))), 0.8)
    for x, y, g in ((50, 74, 24), (462, 210, -30), (420, 38, 70)):
        q.linha(vira([(-15, 0), (15, 0)], x, y, g), 8, (250, 236, 208, 255))
        for a, b in ((-17, -4.5), (-17, 4.5), (17, -4.5), (17, 4.5)):
            q.bola(*vira([(a, b)], x, y, g)[0], 5.6, (250, 236, 208, 255))
    for x, y, g in ((84, 210, -12), (452, 112, 40)):
        q.linha(vira([(-20 + 4 * k, 5 * math.sin(k * 1.1)) for k in range(11)], x, y, g), 7, (255, 142, 158, 255))
    t.poe(q)
    clarao(t, 256, 140, 170, (255, 214, 120), 190)
    return t


def fundo_gato():
    t = ceu((22, 28, 92), (60, 78, 190))
    q = Tela()
    for x, y, k in espalha(48, giro=22):
        if y < 220 and k % 3:
            r = (6, 4, 8)[k % 3]
            q.forma(vira([(r * (1 if j % 2 == 0 else 0.3) * math.sin(math.pi * j / 4), r * (1 if j % 2 == 0 else 0.3) * math.cos(math.pi * j / 4)) for j in range(8)], x, y), (255, 244, 190, 210))
    t.poe(q)
    clarao(t, 256, 140, 200, (255, 226, 130), 150)
    q = Tela()
    q.bola(256, 140, 118, (255, 220, 96, 255))  # a lua cheia
    q.bola(248, 132, 108, (255, 236, 148, 255))
    for x, y, r in ((180, 92, 15), (330, 84, 12), (348, 176, 18), (196, 200, 11)):
        q.bola(x, y, r, (246, 206, 92, 255))
    # os telhados e as janelas acesas
    for x, y, w, cor in ((-10, 196, 92, (28, 26, 80)), (76, 226, 70, (38, 34, 100)), (366, 220, 74, (38, 34, 100)), (430, 188, 100, (28, 26, 80))):
        q.forma([(x - 8, y + 34), (x + w / 2, y), (x + w + 8, y + 34)], tuple(min(255, v + 26) for v in cor) + (255,))
        q.d.rectangle([x * S, (y + 32) * S, (x + w) * S, H * S], fill=cor + (255,))
        for k in range(2):
            q.d.rounded_rectangle([(x + w * (0.2 + 0.4 * k)) * S, (y + 46) * S, (x + w * (0.2 + 0.4 * k) + 17) * S, (y + 66) * S], 3 * S, fill=(255, 206, 84, 255))
    t.poe(q)
    return t


def fundo_fogo():
    t = ceu((58, 6, 34), (150, 16, 28))

    def labaredas(y, alto, passo, cor, giro):
        q = Tela()
        pontos = [(-20, 360)]
        x = -20.0
        k = giro
        while x < 540:
            a = alto * (0.72 + 0.28 * math.sin(k * 2.1))
            pontos += [(x, y), (x + passo * 0.16, y - a * 0.42), (x + passo * 0.3, y - a * 0.62), (x + passo * 0.56, y - a), (x + passo * 0.56, y - a * 0.5), (x + passo * 0.84, y - a * 0.22)]
            x += passo
            k += 1
        q.forma(d.curva(pontos + [(540, 360)], 4), cor)
        t.poe(q)
    labaredas(236, 170, 74, (196, 26, 30, 255), 0)
    labaredas(262, 130, 62, (236, 66, 24, 255), 2)
    labaredas(290, 92, 54, (255, 132, 26, 255), 4)
    clarao(t, 256, 150, 170, (255, 190, 70), 170)
    q = Tela()
    sorte = random.Random(3)
    for _ in range(46):  # as fagulhas
        x, y, r = sorte.randrange(8, 504), sorte.randrange(8, 200), sorte.uniform(1.6, 4.4)
        q.forma(vira([(0, -1.5 * r), (r, 0), (0, 1.5 * r), (-r, 0)], x, y, 12), (255, sorte.randrange(170, 240), 80, 230))
    t.poe(q)
    return t


def fundo_diamante():
    t = ceu((30, 18, 74), (10, 8, 34))
    arco = [(255, 96, 140), (255, 176, 70), (255, 240, 110), (110, 240, 150), (90, 210, 255), (170, 130, 255)]
    raios(t, 256, 136, 24, [c + (120,) for c in arco], 0.52, 0.2)  # a luz que se abre em arco-íris
    q = Tela()
    for x, y, k in espalha(70, giro=0):  # as facetas soltas
        r = 15 if k % 2 else 10
        cima = [(-r, -r * 0.3), (-r * 0.55, -r * 0.85), (r * 0.55, -r * 0.85), (r, -r * 0.3)]
        q.forma(vira(cima, x, y), (236, 250, 255, 120))
        q.forma(vira([(-r, -r * 0.3), (r, -r * 0.3), (0, r)], x, y), (150, 220, 255, 84))
    t.poe(q)
    clarao(t, 256, 140, 180, (190, 240, 255), 200)
    return t


# ------------------------------------------------------------------------------------------------------------------------------ os cartões

def de(nome, faz, giro=0.0, vista=0.12):
    def figura():
        m = d.Figura(nome, (0, vista, 1))
        with m.em(rot=(0, giro, 0)):
            faz(m)
        return m
    return figura


# nome: (o fundo, a figura, a cor da beirada, a cor clara da linha, a altura da figura em pixels, onde fica o meio dela (x) e o pé (y), o giro)
CARTOES = {
    "MarcaPombo": (fundo_pombo, de("pombo", turma.pombo, -34), (44, 96, 190), (190, 230, 255), 250, 256, 276, 0),
    "MarcaCoxinha": (fundo_coxinha, de("coxinha", coisas.coxinha_com_cara, -8), (150, 14, 34), (255, 214, 120), 246, 262, 272, 3),
    "MarcaCapivara": (fundo_capivara, de("capivara", turma.capivara, -20), (8, 92, 104), (176, 255, 224), 300, 256, 322, 0),
    "MarcaRaio": (fundo_raio, de("raio", coisas.raio), (30, 8, 90), (255, 224, 80), 240, 256, 268, 4),
    "MarcaCoroa": (fundo_coroa, de("coroa", coisas.coroa, 0, 0.32), (70, 2, 40), (255, 206, 90), 232, 256, 260, -5),
    "MarcaFantasma": (fundo_fantasma, de("fantasma", turma.fantasma, -10), (74, 46, 170), (240, 230, 255), 252, 262, 276, 3),
    "MarcaPorco": (fundo_porco, de("porco", turma.porco, -12), (10, 88, 56), (255, 220, 110), 316, 262, 334, 0),
    "MarcaSol": (fundo_sol, de("sol", coisas.sol), (190, 52, 30), (255, 240, 150), 258, 256, 272, 8),
    "MarcaTatu": (fundo_tatu, de("tatu", turma.tatu, -24), (56, 28, 22), (240, 190, 120), 304, 256, 322, 0),
    "MarcaGato": (fundo_gato, de("gato", turma.gato, -12), (14, 16, 60), (255, 226, 120), 306, 262, 326, 0),
    "MarcaFogo": (fundo_fogo, de("fogo", coisas.fogo), (44, 4, 24), (255, 170, 60), 256, 256, 274, 0),
    "MarcaDiamante": (fundo_diamante, de("diamante", coisas.diamante_com_cara, 12, 0.26), (12, 8, 40), (200, 246, 255), 236, 262, 270, -4),
}


def _mascara(x0, y0, x1, y1, r):
    q = Image.new("L", (W * S, H * S), 0)
    ImageDraw.Draw(q).rounded_rectangle([x0 * S, y0 * S, x1 * S - 1, y1 * S - 1], r * S, fill=255)
    return q


def monta(nome, bicho):
    fundo, _, beira, linha, alto, cx, pe, giro = CARTOES[nome]
    t = fundo()
    # o bicho, de figurinha: a volta branca e a sombra
    bicho = bicho.crop(bicho.getbbox())
    k = alto * S / bicho.height
    bicho = bicho.resize((round(bicho.width * k), round(bicho.height * k)), Image.LANCZOS).rotate(giro, Image.BICUBIC, expand=True)
    camada = Image.new("RGBA", t.im.size)
    camada.alpha_composite(bicho, (max(0, round(cx * S - bicho.width / 2)), max(0, round(pe * S - bicho.height))))
    alfa = camada.getchannel("A").point(lambda a: 255 if a > 110 else 0)
    gordo = alfa.filter(ImageFilter.GaussianBlur(3.4 * S)).point(lambda a: max(0, min(255, (a - 34) * 6)))
    sombra = Image.new("RGBA", t.im.size, TINTA + (0,))
    sombra.putalpha(ImageChops.offset(gordo, round(3 * S), round(5 * S)).filter(ImageFilter.GaussianBlur(2.2 * S)).point(lambda a: a * 110 // 255))
    branco = Image.new("RGBA", t.im.size, (255, 255, 255, 0))
    branco.putalpha(gordo)
    for q in (sombra, branco, camada):
        t.im.alpha_composite(q)
    # a etiqueta do nome, a beirada e a linha clara
    x0, y0, x1, y1 = ETIQUETA
    for q, cor in ((_mascara(x0 - 5, y0 - 5, x1 + 5, y1 + 5, 25), beira), (_mascara(x0, y0, x1, y1, 20), PAPEL)):
        t.im.paste(Image.new("RGBA", t.im.size, cor + (255,)), (0, 0), q)
    dentro = _mascara(BEIRA, BEIRA, W - BEIRA, H - BEIRA, QUINA - BEIRA + 3)
    fio = ImageChops.subtract(dentro, _mascara(BEIRA + 3, BEIRA + 3, W - BEIRA - 3, H - BEIRA - 3, QUINA - BEIRA))
    t.im.paste(Image.new("RGBA", t.im.size, beira + (255,)), (0, 0), ImageChops.invert(dentro))
    t.im.paste(Image.new("RGBA", t.im.size, linha + (255,)), (0, 0), fio)
    t.im.putalpha(_mascara(0, 0, W, H, QUINA))
    return t.im.resize((W, H), Image.LANCZOS)


def moldura():
    """A moldura de ouro de quem é dono da avenida: cabe em cima do cartão, sem tapar o bicho nem o nome."""
    m = d.Figura("moldura", (0, 0.0, 1))
    k = 100.0
    ouro, claro, escuro = d.OURO, d.OURO_CLARO, d.OURO_ESCURO
    w, h = W / k, H / k
    m.fofo("Moldura", ouro, d.caixa(w, h, 0.44), r=0.09, alto=0.16, furos=[d.caixa(w - 0.36, h - 0.36, 0.3)], passo=0.07)
    m.fofo("Fio", claro, d.caixa(w - 0.12, h - 0.12, 0.39), r=0.03, alto=0.05, furos=[d.caixa(w - 0.2, h - 0.2, 0.35)], pos=(0, 0, 0.17), passo=0.06)
    for sx in (-1, 1):
        for sy in (-1, 1):  # as folhas e a bola de cada canto; as de baixo são curtas, para não encostar no nome
            x, y = sx * (w / 2 - 0.2), sy * (h / 2 - 0.2)
            for g, comp in ((0, 0.78 if sy > 0 else 0.27), (90, 0.62)):
                a = math.radians(g)
                ux, uy = -sx * math.cos(a), -sy * math.sin(a)
                px, py = (0.0, -sy * 0.085) if g == 0 else (-sx * 0.085, 0.0)  # para dentro do cartão
                folha = d.curva([(x - px * 0.4, y - py * 0.4), (x + ux * comp * 0.42 - px * 0.7, y + uy * comp * 0.42 - py * 0.7), (x + ux * comp, y + uy * comp), (x + ux * comp * 0.42 + px, y + uy * comp * 0.42 + py)], 7)
                m.fofo("Folha", claro, folha, r=0.07, alto=0.11, pos=(0, 0, 0.14), passo=0.03)
            if (sx, sy) != (-1, 1):
                m.sphere("Bola", ouro, 0.2, (x, y, 0.2), scale=(1, 1, 0.7), segments=30, rings=18)
                m.sphere("Rubi", d.C(232, 30, 70), 0.115, (x, y, 0.33), scale=(1, 1, 0.6), segments=24, rings=14)
    with m.em((-w / 2 + 0.5, h / 2 - 0.6, 0.4), (14, 0, 38), 0.165):  # a coroa, pendurada no canto, sem passar da moldura
        coisas.coroa(m, rosto=False)
    return m


def desenha(nome):
    saida = os.path.join(d.base.OUT, nome + ".png")
    with tempfile.TemporaryDirectory() as pasta:
        foto = os.path.join(os.environ.get("DESENHOS_FOTOS", pasta), nome + ".png")
        if nome == "MarcaMoldura":
            d.base.SIZE, antes = 1024, d.base.SIZE
            d.base.render(moldura(), foto, 4)
            d.base.SIZE = antes
            im = Image.open(foto).convert("RGBA")
            im = im.crop(im.getbbox())
            assert abs(im.width / im.height - W / H) < 0.02, f"alguma coisa passou da beirada da moldura: {im.size}"
            im.resize((W, H), Image.LANCZOS).save(saida, optimize=True)
        else:
            if not os.path.exists(foto):
                d.base.render(CARTOES[nome][1](), foto, 7)
            monta(nome, Image.open(foto).convert("RGBA")).save(saida, optimize=True)


if __name__ == "__main__":
    for nome in sys.argv[1:] or [*CARTOES, "MarcaMoldura"]:
        desenha(nome)
        print("ok", nome, os.path.getsize(os.path.join(d.base.OUT, nome + ".png")) // 1024, "KB")
