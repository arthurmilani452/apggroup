"""
As peças 3D das telas: o corpo de cada painel (a casa, a vitrine, o galpão e o mural), as placas, os botões, as barras e o que vai pendurado.
Saída: avenida/art/kit/toy_<nome>.png. As brancas são tingidas no jogo (ImageColor3). As de PECAS são cortadas em nove: W e H (a imagem),
Edge (a borda que não estica) e Over (quanto ela passa do retângulo), por lado: esquerda, cima, direita, baixo; Px = pixels da imagem por
pixel da tela. O Toy.luau e o Skin.luau usam os mesmos números (tests/test_kit.py confere).

  python3 avenida/art/telas3d/pecas.py             # todas
  python3 avenida/art/telas3d/pecas.py telhado xis # só essas
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "kit"))

# nome: (largura e altura na tela, borda que não estica, contorno em volta, pixels por pixel)
CORTE = {
    "corpo": ((80, 64), (22, 22, 22, 22), 6, 2), "base": ((80, 64), (22, 22, 22, 22), 6, 2), "aro": ((80, 64), (22, 22, 22, 22), 6, 2),
    "parede": ((200, 200), (50, 40, 50, 40), 6, 1.5), "vitrine": ((300, 300), (80, 40, 80, 110), 6, 1.5), "moldura": ((300, 300), (90, 90, 90, 90), 8, 1.5),
    "placa": ((200, 96), (56, 40, 56, 40), 6, 2), "placa_aro": ((200, 96), (56, 40, 56, 40), 6, 2), "rua": ((220, 90), (48, 38, 48, 38), 6, 2),
    "tubo": ((120, 40), (24, 19, 24, 19), 5, 2), "cheio": ((60, 20), (12, 9, 12, 9), 0, 2), "etiqueta": ((132, 48), (44, 20, 20, 20), 4, 2),
    "barra": ((140, 52), (30, 25, 30, 25), 6, 2), "barra_aro": ((140, 52), (30, 25, 30, 25), 6, 2), "barra_vidro": ((140, 52), (30, 25, 30, 25), 6, 2), "geleia": ((60, 29), (15, 14, 15, 14), 0, 2),
    "cartela": ((232, 330), (60, 60, 60, 60), 5, 1.5), "sombra": ((72, 72), (36, 36, 36, 36), 0, 2),
    "nicho": ((160, 190), (62, 66, 62, 52), 3, 2), "nicho_ouro": ((160, 190), (62, 66, 62, 52), 3, 2),
}


FICHA, FICHA_FORA = (250, 82), (44, 22, 8, 8)  # a etiqueta do malote na tela; quanto a imagem passa dela: esquerda (o cordão vai para trás do saco), cima, direita e baixo
FICHA_CHAPA = (80, -14, 122, 29)  # a chapinha vermelha: x, y, largura, altura, na etiqueta
TINGE = "#D9D9DF"  # o branco das peças que o jogo tinge: um pouco mais escuro, para a luz ter para onde subir


def medidas(nome):
    (w, h), edge, over, px = CORTE[nome]
    return {"W": round((w + 2 * over) * px), "H": round((h + 2 * over) * px), "Edge": tuple(round((e + over) * px) for e in edge), "Over": over, "Px": px}


def _tinta():
    from kit3d import start
    start()
    random.seed(4)


def _sai(nome, x, y, w, h, px, **k):
    from kit3d import render
    render(os.path.join(OUT, f"toy_{nome}.png"), x, y, w, h, px, k.pop("samples", 40), **k)


def _clareia(nome):  # as que o jogo tinge: o corpo sobe para 0,96 (o Skin.Tint desconta), senão o amarelo e o laranja saem apagados
    from PIL import Image
    p = os.path.join(OUT, f"toy_{nome}.png")
    im = Image.open(p).convert("RGBA")
    r, g, b, a = im.split()
    Image.merge("RGBA", [c.point(lambda v: min(255, round(v * 1.085))) for c in (r, g, b)] + [a]).save(p)


def _corte(nome, **k):
    (w, h), _, over, px = CORTE[nome]
    _sai(nome, -over, -over, w + 2 * over, h + 2 * over, px, outline=over * 0.78 if over else 0, **k)


# ---------------------------------------------------------------- botões e cartões (brancos: o jogo tinge)
def corpo():
    from kit3d import slab, rr
    slab(rr(0, 0, 80, 64, 18), 0, 30, TINGE, 11, res=8)
    (w, h), _, over, px = CORTE["corpo"]
    _sai("corpo", -over, -over, w + 2 * over, h + 2 * over, px, outline=0)
    _clareia("corpo")


def base():
    from kit3d import slab, rr
    slab(rr(0, 0, 80, 64, 18), 0, 20, TINGE, 5, res=6)
    (w, h), _, over, px = CORTE["base"]
    _sai("base", -over, -over, w + 2 * over, h + 2 * over, px, outline=0)
    _clareia("base")


def aro():  # o contorno: um traço grosso e liso, desenhado, não renderizado
    from PIL import Image, ImageChops, ImageDraw
    (w, h), _, over, px = CORTE["aro"]
    k = 8 * px
    def cheio(folga):  # noqa: E306
        im = Image.new("L", (int((w + 2 * over) * k), int((h + 2 * over) * k)), 0)
        a = (over - folga) * k
        ImageDraw.Draw(im).rounded_rectangle((a, a, im.width - a, im.height - a), (18 + folga) * k, fill=255)
        return im
    anel = ImageChops.subtract(cheio(4.6), cheio(-0.8)).resize((round((w + 2 * over) * px), round((h + 2 * over) * px)), Image.LANCZOS)
    im = Image.new("RGBA", anel.size, (255, 255, 255, 0))
    im.putalpha(anel)
    im.save(os.path.join(OUT, "toy_aro.png"))


def brilho():  # o risco de luz no alto do botão
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("L", (1024, 192), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 40, 824, 152), 56, fill=210)
    d.ellipse((880, 40, 992, 152), fill=210)
    a = im.filter(ImageFilter.GaussianBlur(5)).resize((256, 48), Image.LANCZOS)
    im = Image.new("RGBA", a.size, (255, 255, 255, 0))
    im.putalpha(a)
    im.save(os.path.join(OUT, "toy_brilho.png"))


# ---------------------------------------------------------------- a casa
def telhado():
    from kit3d import box, rpoly, slab
    slab(rpoly([(110, 30), (1070, 30), (1170, 142), (10, 142)], [30, 30, 34, 34]), 40, 34, "#C22B33", 10)
    for row, (y, x0, x1, n) in enumerate(((120, 6, 1174, 15), (70, 60, 1120, 14))):
        w = (x1 - x0) / n
        for k in range(n):
            tom = ("#F0444B", "#E2353F", "#F75A58")[(k * 2 + row) % 3]
            slab(rpoly([(x0 + k * w + 1, y - 46), (x0 + (k + 1) * w - 1, y - 46), (x0 + (k + 1) * w - 1, y + 30), (x0 + k * w + 1, y + 30)], [6, 6, 34, 34]), 60 + row * 14, 26, tom, 10)
    box(72, 4, 1036, 44, 112, 34, "#B3222D", r=22, bevel=14)
    box(930, -60, 86, 110, 40, 60, "#D8745A", r=10, bevel=8)
    box(918, -76, 110, 34, 44, 72, "#F5F1E6", r=12, bevel=9)
    _sai("telhado", -10, -86, 1200, 248, 1020 / 1200)


def parede():
    from kit3d import box
    box(0, 0, 200, 200, 0, 40, "#FFD98A", r=24, bevel=12)
    _corte("parede")


def grama():  # o rodapé de tijolo e o gramado com as flores
    from kit3d import ball, box, rpoly, slab
    box(58, 0, 1064, 100, 6, 48, "#B8543A", r=16, bevel=10)
    for r in range(2):
        for k in range(14):
            x0, x1 = 68 + k * 81 - (40 if r % 2 else 0), 68 + k * 81 + 73 - (40 if r % 2 else 0)
            x0, x1 = max(x0, 68), min(x1, 1112)
            if x1 - x0 > 20:
                box(x0, 9 + r * 36, x1 - x0, 30, 40, 18, ("#C9634A", "#D8745A", "#BD5840")[(k + r) % 3], r=7, bevel=5)
    slab(rpoly([(4, 88), (1176, 88), (1176, 134), (4, 134)], 24), 30, 60, "#5BC94A", 16)
    for k in range(25):
        ball(14 + k * 48 + random.uniform(-7, 7), 92, 58, random.uniform(17, 27), ("#74DB5C", "#4DB83F", "#62CF4E")[k % 3], sy=0.8, sz=0.8)
    for k, x in enumerate((40, 250, 470, 700, 905, 1130)):
        for a in range(5):
            ball(x + 9 * math.cos(a * 1.257), 84 + 9 * math.sin(a * 1.257), 84, 7, ("#FFFFFF", "#FFD23D", "#FF7FB4")[k % 3], "fosco")
        ball(x, 84, 90, 6, "#FFB21E")
    _sai("grama", -10, -10, 1200, 154, 1020 / 1200)


JANELAS = (("#58C9FF", "#FF8A3D"), ("#6FE3D0", "#FFC42E"), ("#8EE36B", "#3FA34D"), ("#7FA8FF", "#7A4BFF"), ("#FF9CC2", "#E8336D"))


def janela(k):
    from kit3d import box, rr, slab
    vidro, pano = JANELAS[k]
    w, h = 184, 176
    slab(rr(0, 0, w, h, 24), 38, 34, "#FFFFFF", 10, holes=[rr(15, 15, w - 30, h - 30, 14)])
    box(8, 8, w - 16, h - 16, 34, 10, vidro, r=16, bevel=3, kind="fosco")
    for s in (0, 1):
        for j, (dx, top, bot, wd) in enumerate(((13, 14, 112, 24), (32, 14, 84, 22), (49, 14, 58, 20))):
            box(dx if s == 0 else w - dx - wd, top, wd, bot - top, 44 + j * 3, 16, pano, r=10, bevel=7)
    box(12, 8, w - 24, 20, 50, 20, pano, r=10, bevel=8)
    box(-4, h - 14, w + 8, 30, 48, 40, "#FFFFFF", r=14, bevel=11)
    _sai(f"janela_{k + 1}", -12, -8, 208, 208, 1.5, outline=5)


# ---------------------------------------------------------------- a vitrine
def toldo():
    from kit3d import box, rpoly, slab
    n = 13
    w = 1180 / n
    for k in range(n):
        slab(rpoly([(k * w + 0.5, 30), ((k + 1) * w - 0.5, 30), ((k + 1) * w - 0.5, 196), (k * w + 0.5, 196)], [8, 8, 44, 44]), 90, 34, ("#FFFFFF", "#FF3D7F")[(k + 1) % 2], 13)
    box(-2, 6, 1184, 44, 112, 36, "#FFFFFF", r=20, bevel=15)
    _sai("toldo", -10, -4, 1200, 212, 1020 / 1200)


def vitrine():
    from kit3d import box, rr, slab
    box(0, 0, 300, 300, 0, 40, "#FF5FA2", r=26, bevel=14)
    slab(rr(24, 10, 252, 208, 24), 38, 36, "#FFFFFF", 12, holes=[rr(44, 30, 212, 168, 14)])
    box(36, 22, 228, 184, 36, 8, "#FFE6F0", r=16, bevel=2, kind="fosco")
    box(10, 206, 280, 40, 50, 60, "#FFFFFF", r=16, bevel=13)
    box(0, 252, 300, 46, 40, 24, "#D9347E", r=18, bevel=10)
    _corte("vitrine")


def cartela():  # o cartão da embalagem de brinquedo, com o furo de pendurar
    from kit3d import rr, slab
    slab(rr(0, 0, 232, 330, 20), 0, 14, TINGE, 6)
    _corte("cartela")
    _clareia("cartela")


# ---------------------------------------------------------------- o armário do correio (a tela dos presentes)
def _nicho(nome, frente, beirada, tabuleiro, prego, kind):  # a frente com a boca redonda em cima e o tabuleiro onde a embalagem fica em pé
    from kit3d import ball, box, rpoly, rr, slab
    boca = rpoly([(15, 17), (145, 17), (145, 170), (15, 170)], [56, 56, 6, 6], k=16)
    fora = rpoly([(8, 10), (152, 10), (152, 176), (8, 176)], [63, 63, 10, 10], k=16)
    slab(rr(0, 0, 160, 190, 12), 0, 26, frente, 5, holes=[rpoly([(12, 14), (148, 14), (148, 173), (12, 173)], [59, 59, 8, 8], k=16)], kind=kind)
    slab(fora, 14, 20, beirada, 4.5, holes=[boca], kind=kind)
    box(3, 152, 154, 33, 22, 40, tabuleiro, r=13, bevel=11, kind=kind)
    for x in (15, 145):
        ball(x, 168, 60, 4.2, prego, "fosco", sz=0.5)
    _corte(nome, furo=False)


def nicho():
    _nicho("nicho", "#D98F45", "#F7C987", "#F0B36A", "#8A5230", "madeira")


def nicho_ouro():  # o da caixa dourada
    _nicho("nicho_ouro", "#F2A71B", "#FFEFA6", "#FFD23D", "#FFFFFF", "plastico")


def nicho_fundo():  # o fundo de dentro, que o jogo pinta: escuro no alto, claro embaixo, e a quina com o chão
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 256, 320
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / (h - 1)
        d.line((0, y, w, y), fill=round(255 * (0.56 + 0.4 * t ** 0.8)))
    d.rectangle((0, round(h * 0.83), w, h), fill=round(255 * 0.8))
    lado = Image.new("L", (w, h), 255)
    ImageDraw.Draw(lado).rounded_rectangle((-8, -40, 26, h + 40), 20, fill=176)
    ImageDraw.Draw(lado).rounded_rectangle((w - 14, -40, w + 30, h + 40), 14, fill=214)
    lado = lado.filter(ImageFilter.GaussianBlur(15))
    from PIL import ImageChops
    im = ImageChops.multiply(im, lado).filter(ImageFilter.GaussianBlur(2))
    Image.merge("RGBA", (im, im, im, Image.new("L", (w, h), 255))).save(os.path.join(OUT, "toy_nicho_fundo.png"), optimize=True)


# ---------------------------------------------------------------- o galpão e o mural
def moldura():
    from kit3d import rr, slab
    slab(rr(0, 0, 300, 300, 34), 0, 60, TINGE, 15, holes=[rr(38, 38, 224, 224, 12)], res=8)
    _corte("moldura", furo=False)
    _clareia("moldura")


def topo():  # a viga do galpão com as sirenes e a porta de enrolar recolhida
    from kit3d import ball, box
    for x in (120, 1060):
        ball(x, 34, 40, 30, "#FFC21F")
        box(x - 36, 42, 72, 24, 30, 50, "#2A2338", r=8, bevel=6)
    for k in range(3):
        box(46, 116 + k * 20, 1088, 26, 20, 22, ("#DCE4F2", "#C4CFE4")[k % 2], r=11, bevel=9, kind="metal")
    box(490, 170, 200, 20, 38, 18, "#FFC21F", r=9, bevel=7)
    box(0, 58, 1180, 70, 40, 60, "#FF8A1F", r=30, bevel=20)
    from kit3d import screw
    for x in (34, 210, 970, 1146):
        screw(x, 93, 98, 12)
    _sai("topo", -10, -6, 1200, 208, 1020 / 1200)


def furos():  # um quadrado da parede furada: repete para os lados
    from kit3d import box, ell, slab
    box(-40, -40, 124, 124, 0, 12, "#2BB3B1", r=2, bevel=1, kind="fosco")
    slab(ell(22, 22, 6.5, k=24), 11, 4, "#12706F", 1, "fosco")
    _sai("furos", 0, 0, 44, 44, 2, outline=0)


def faixa():
    from kit3d import box, rpoly, slab
    box(0, 0, 1100, 40, 8, 12, "#2A2338", r=12, bevel=4)
    for k in range(18):
        slab(rpoly([(20 + k * 60, 6), (48 + k * 60, 6), (34 + k * 60, 34), (6 + k * 60, 34)], 3), 16, 6, "#FFD21F", 2)
    _sai("faixa", -4, -4, 1108, 48, 1020 / 1108, outline=0)


def cortica():
    from kit3d import box
    box(-30, -30, 760, 560, 0, 20, "#E3A661", r=4, bevel=2, kind="cortica")
    _sai("cortica", 0, 0, 700, 500, 1.4, outline=0)


def parafuso():
    from kit3d import screw
    screw(16, 16, 0, 15, "#E4E8F2")
    _sai("parafuso", -4, -4, 40, 40, 2.4, outline=3)


# ---------------------------------------------------------------- placas, barras e o que vai pendurado
def placa():
    from kit3d import rr, slab
    slab(rr(5, 5, 190, 86, 20), 0, 20, "#FFFFFF", 5)
    (w, h), _, over, px = CORTE["placa"]
    _sai("placa", -over, -over, w + 2 * over, h + 2 * over, px, outline=0)


def placa_aro():
    from kit3d import rr, slab
    slab(rr(0, 0, 200, 96, 24), 0, 34, TINGE, 6, holes=[rr(8, 8, 184, 80, 16)], res=8)
    _corte("placa_aro", furo=False)
    _clareia("placa_aro")


def rua():
    from kit3d import box, rr, slab
    box(0, 0, 220, 90, 0, 26, "#1F5BE0", r=18, bevel=9)
    slab(rr(8, 8, 204, 74, 13), 22, 7, "#FFFFFF", 2.5, holes=[rr(12.5, 12.5, 195, 65, 9)])
    _corte("rua")


def corrente():
    from kit3d import ell, slab
    for k in range(5):
        slab(ell(14, 14 + k * 17, 8, 11), 0 if k % 2 else 4, 8, "#C9D3E6", 3, "metal", holes=[ell(14, 14 + k * 17, 3.4, 6)])
    _sai("corrente", 0, 0, 28, 96, 2, outline=4)


def tubo():
    from kit3d import box, rr, slab
    slab(rr(0, 0, 120, 40, 20), 0, 40, "#FFFFFF", 12, holes=[rr(10, 10, 100, 20, 10)], res=7)
    box(5, 5, 110, 30, 0, 6, "#3A2A55", r=15, bevel=2)
    _corte("tubo")


def cheio():
    from kit3d import box
    box(0, 0, 60, 20, 0, 22, "#FFFFFF", r=10, bevel=8.5)
    _corte("cheio")


# as barras grandes (o fôlego e a esteira): a capa branca, o anel de cor, a geleia que enche e o vidro por cima
def barra():
    from kit3d import box, rr, slab
    slab(rr(0, 0, 140, 52, 26), 0, 40, "#FFFFFF", 4.6, holes=[rr(9.4, 9.4, 121.2, 33.2, 16.6)], res=8)
    box(4, 4, 132, 44, 0, 6, "#2C1E4A", r=22, bevel=2)
    _corte("barra")


def barra_aro():
    from kit3d import rr, slab
    slab(rr(6.4, 6.4, 127.2, 39.2, 19.6), 20, 30, TINGE, 2.4, holes=[rr(11.4, 11.4, 117.2, 29.2, 14.6)], res=6)
    (w, h), _, over, px = CORTE["barra_aro"]
    _sai("barra_aro", -over, -over, w + 2 * over, h + 2 * over, px, outline=2)
    _clareia("barra_aro")


def geleia():
    from kit3d import box
    box(0, 0, 60, 29, 0, 30, TINGE, r=14.5, bevel=12.5, res=8)
    _corte("geleia")
    _clareia("geleia")


def barra_vidro():  # a sombra de dentro no alto e o risco de luz no pé do vidro
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    (w, h), _, over, px = CORTE["barra_vidro"]
    k = 4 * px
    def pilula(dy=0, folga=0):  # noqa: E306
        im = Image.new("L", (int((w + 2 * over) * k), int((h + 2 * over) * k)), 0)
        ImageDraw.Draw(im).rounded_rectangle(((over + 11 + folga) * k, (over + 11 + folga + dy) * k, (over + 129 - folga) * k, (over + 41 - folga + dy) * k), 15 * k, fill=255)
        return im
    dentro = pilula()
    alto = ImageChops.multiply(ImageChops.subtract(dentro, pilula(6).filter(ImageFilter.GaussianBlur(3 * k))), dentro).point(lambda v: v * 0.42)
    pe = ImageChops.multiply(ImageChops.subtract(pilula(0, 1.2), pilula(-2.4, 1.2)), dentro).filter(ImageFilter.GaussianBlur(0.5 * k)).point(lambda v: v * 0.42)
    im = Image.composite(Image.new("RGB", dentro.size, (255, 255, 255)), Image.new("RGB", dentro.size, (20, 10, 40)), pe.point(lambda v: 255 if v > 6 else 0))
    im.putalpha(ImageChops.lighter(alto, pe))
    im.resize((round((w + 2 * over) * px), round((h + 2 * over) * px)), Image.LANCZOS).save(os.path.join(OUT, "toy_barra_vidro.png"))


def setas():  # as setas da lona que correm dentro da barra da esteira (repete para o lado)
    from PIL import Image, ImageDraw
    k = 4
    im = Image.new("L", (64 * k, 58 * k), 0)
    d = ImageDraw.Draw(im)
    for x in (-64, 0, 64):
        d.polygon([((x + a) * k, b * k) for a, b in ((6, 0), (26, 0), (48, 29), (26, 58), (6, 58), (28, 29))], fill=255)
    a = im.resize((64, 58), Image.LANCZOS)
    im = Image.new("RGBA", a.size, (255, 255, 255, 0))
    im.putalpha(a)
    im.save(os.path.join(OUT, "toy_setas.png"))


def medalha():  # a medalha do nível
    from kit3d import ball, ell, slab
    slab(ell(40, 40, 40), 0, 30, "#FFC21F", 10)
    slab(ell(40, 40, 29.5), 22, 12, "#D98A00", 2)
    slab(ell(40, 40, 28), 26, 14, "#7A3FF2", 7)
    for k in range(10):
        t = k * math.pi / 5 + 0.31
        ball(40 + 34.2 * math.cos(t), 40 + 34.2 * math.sin(t), 30, 2.7, "#FFF1C9")
    _sai("medalha", -6, -6, 92, 92, 2, outline=5)


def bussola():  # o mostrador da rota: a capa branca, o fundo escuro e as marcas
    from kit3d import ell, slab
    slab(ell(40, 40, 40), 0, 34, "#FFFFFF", 5, holes=[ell(40, 40, 30)])
    slab(ell(40, 40, 32), 0, 8, "#2C1E4A", 2)
    for k in range(4):
        t = k * math.pi / 2
        slab(ell(40 + 25 * math.cos(t), 40 + 25 * math.sin(t), 2.6, k=16), 6, 5, "#8C7CC4", 1.6)
    _sai("bussola", -6, -6, 92, 92, 2, outline=5)


# o botão redondo dos lugares (Assaltar, Pegar...): a capa branca com o trilho escuro, a volta de geleia que enche, o miolo que afunda e a mão do toque
def botao():
    from kit3d import ell, slab
    slab(ell(40, 40, 40, k=64), 0, 34, "#FFFFFF", 4.4, holes=[ell(40, 40, 35, k=64)], res=8)
    slab(ell(40, 40, 37, k=64), 0, 8, "#2C1E4A", 2)
    _sai("botao", -6, -6, 92, 92, 2, outline=5)


def anel():
    from kit3d import ell, slab
    slab(ell(40, 40, 34.2, k=64), 0, 24, TINGE, 4.2, holes=[ell(40, 40, 25.4, k=64)], res=8)
    _sai("anel", -6, -6, 92, 92, 2, outline=0)
    _clareia("anel")


def miolo():
    from kit3d import ell, slab
    slab(ell(40, 41.6, 23.6, k=64), 0, 20, "#85858F", 6)
    slab(ell(40, 38.6, 23.6, k=64), 12, 26, TINGE, 9, res=8)
    _sai("miolo", -6, -6, 92, 92, 2, outline=2.6)
    _clareia("miolo")


def mao():
    from kit3d import box
    eixo = {"rot": -14, "pivot": (32, 34)}
    box(18, 29, 34, 25, 4, 24, "#FFFFFF", r=12, bevel=9, **eixo)
    box(21.5, 3, 14, 38, 12, 20, "#FFFFFF", r=7, bevel=7, **eixo)
    for x, y, w, h in ((34.5, 22, 11.5, 20), (44, 25.5, 10.5, 18)):
        box(x, y, w, h, 14, 19, "#FFFFFF", r=w / 2, bevel=5.4, **eixo)
    box(10, 27, 12.5, 24, 16, 19, "#FFFFFF", r=6.2, bevel=6, rot=-44, pivot=(18, 40))
    box(19.5, 50.5, 31, 10.5, 6, 27, "#FFCE22", r=5, bevel=4.6, **eixo)
    _sai("mao", 1, 1, 66, 66, 2.4, outline=3.4)


def boanoite():  # o BOA NOITE do menu: a lua minguante de máscara, dormindo com a touca listrada
    from kit3d import ball, slab, tube
    # a lua: bolas bem juntas num arco, gordas no meio e finas na ponta, com o nariz
    for i in range(111):
        k = i / 110
        a = math.radians(296 - 262 * k)
        w = 4.6 + 21.4 * math.sin(math.pi * min(1, 0.03 + 0.97 * k) ** 0.94) ** 0.95
        ball(80 + 39.5 * math.cos(a), 72 + 41 * math.sin(a), 20, w, "#FFD75E", sz=0.8)
    ball(67, 80, 22, 8, "#FFD75E", sz=0.8, sx=1.15)
    for x, y, z, a in ((31, 98, 36, 5.6), (50, 112, 36, 4), (24, 84, 32, 3.4)):
        ball(x, y, z, a, "#EFB637", sz=0.4)
    # a máscara de ladrão, que dá a volta na lua: o olho fechado, e o nó com as duas pontas atrás
    faixa = [(8, 60), (24, 55.5), (42, 54), (59, 57), (60, 66), (58, 76), (42, 80), (24, 79), (8, 78)]
    for (x, y), ponta in (((9, 68), (-12, 57)), ((9, 70), (-10, 82))):
        tube([(x, y, 28), ((x + ponta[0]) / 2, (y + ponta[1]) / 2 - 2, 30), (*ponta, 24)], 5.2, "#232A5E")
    from kit3d import rpoly
    slab(rpoly(faixa, [6, 3, 3, 5, 3, 5, 3, 3, 6]), 28, 18, "#232A5E", 6)
    ball(8.5, 69, 32, 8, "#2F3879")
    ox, oy = 41, 66
    tube([(ox - 13, oy - 1.5, 47), (ox - 7, oy + 4.4, 48), (ox, oy + 6.2, 48), (ox + 7, oy + 4.4, 48), (ox + 13, oy - 1.5, 47)], 2.7, "#FFF7E4")
    for dx, dy in ((-9, 3), (0, 6), (9, 3)):
        tube([(ox + dx, oy + dy, 47.6), (ox + dx * 1.45, oy + dy + 7, 47)], 2, "#FFF7E4")
    # a bochecha, e a boquinha aberta do ronco
    ball(43, 92, 38.6, 6.6, "#FF9A7A", sz=0.4, sy=0.8)
    ball(61, 95.5, 37, 5, "#A8462F", sz=0.6)
    # a touca: o cone listrado que cai para trás, a barra fofa e o pompom
    trilho = [(56, 34), (50, 20), (38, 9), (23, 6), (9, 11), (0, 22), (-4, 35)]
    larg = [27, 23, 18.5, 14.5, 11, 8, 6]
    passos = 44
    def ponto(u):
        k = u * (len(trilho) - 1)
        i = min(int(k), len(trilho) - 2)
        f = k - i
        return tuple(a + (b - a) * f for a, b in zip((*trilho[i], larg[i]), (*trilho[i + 1], larg[i + 1])))
    for j in range(passos):
        x, y, w = ponto(j / (passos - 1))
        ball(x, y, 20, w, "#2E49C8" if (j // 6) % 2 == 0 else "#FFF7E4", "fosco", sz=0.85)
    for j in range(13):
        k = j / 12
        ball(24 + 64 * k, 47 - 12 * k - 9 * math.sin(math.pi * k), 40, 8.6, "#FFF7E4", "fosco")
    ball(-5, 43, 26, 11, "#FFF7E4", "fosco")
    _sai("boanoite", -31, -17, 156, 156, 1.642, outline=5.4)


def seta():  # a seta que gira dentro da bússola
    from kit3d import rpoly, slab
    slab(rpoly([(32, 3), (59, 33), (43, 33), (43, 61), (21, 61), (21, 33), (5, 33)], [6, 6, 3, 6, 6, 3, 6]), 0, 24, TINGE, 7)
    _sai("seta", 0, 0, 64, 64, 2, outline=3.4)
    _clareia("seta")


def etiqueta():
    from kit3d import ell, rpoly, slab
    slab(rpoly([(24, 0), (132, 0), (132, 48), (24, 48), (0, 24)], [8, 10, 10, 8, 8]), 0, 9, "#FFF1C9", 3.5, "papel", holes=[ell(23, 24, 5.5, k=20)])
    _corte("etiqueta")


def ficha():  # a etiqueta de couro do malote, com a janela de papel: o aviso do roubo (UIKit.ficha). Medidas em FICHA
    from kit3d import ball, ell, rpoly, rr, slab, tube
    w, h = FICHA
    couro, claro, ouro, linha = "#6A2706", "#A0460E", "#FFC93F", "#FFDE94"
    fora = rpoly([(34, 0), (w, 0), (w, h), (34, h), (0, h - 30), (0, 30)], [16, 20, 20, 16, 14, 14], k=10)
    dentro = rpoly([(38, 5), (w - 5, 5), (w - 5, h - 5), (38, h - 5), (5, h - 32), (5, 32)], [14, 17, 17, 14, 12, 12], k=10)
    jan = rr(48, 14, w - 48 - 16, h - 28, 11)
    olho = ell(25, h / 2, 7.5, k=28)
    slab(fora, 0, 13, couro, 5, "madeira", holes=[rr(50, 16, w - 50 - 18, h - 32, 10), olho])
    slab(dentro, 9, 9, claro, 4, "madeira", holes=[jan, olho])
    slab(rr(46, 12, w - 46 - 14, h - 24, 11), -4, 6, "#FFF4DC", 2, "papel")
    # a costura: pontinhos de linha grossa em volta da janela
    x0, y0, x1, y1 = 43, 9.5, w - 11, h - 9.5
    lados = [((x0 + 9, y0), (x1 - 9, y0), 17), ((x1, y0 + 9), (x1, y1 - 9), 5), ((x1 - 9, y1), (x0 + 9, y1), 17), ((x0, y1 - 9), (x0, y0 + 9), 5)]
    for (ax, ay), (bx, by), n in lados:
        for i in range(n):
            a, b = (i + 0.2) / n, (i + 0.8) / n
            tube([(ax + (bx - ax) * a, ay + (by - ay) * a, 18.4), (ax + (bx - ax) * b, ay + (by - ay) * b, 18.4)], 1.25, linha, "fosco")
    # o ilhós dourado e o cordão torcido que sai dele
    tube([(25 + 9.5 * math.cos(a), h / 2 + 9.5 * math.sin(a), 19) for a in (2 * math.pi * i / 24 for i in range(24))], 3.4, ouro, "metal", cyc=True)
    for lado in (0, math.pi):
        pts = []
        for i in range(70):
            s = i / 69
            x, y = 25 - 68 * s, h / 2 - 34 * s + 16 * math.sin(math.pi * s)
            g = lado + s * 28
            pts.append((x + 1.0 * math.cos(g), y + 2.3 * math.sin(g), 21 + 2.3 * math.cos(g) - 24 * max(0, 0.1 - s) / 0.1))
        tube(pts, 2.6, "#F0CF93", "fosco")
    # a chapinha esmaltada em cima da costura, com dois rebites: nela o jogo escreve ASSALTO! ou ESCAPOU!
    px, py, pw, ph = FICHA_CHAPA
    slab(rr(px, py, pw, ph, 9), 15, 13, ouro, 4, "metal")
    slab(rr(px + 3, py + 3, pw - 6, ph - 6, 6.5), 22, 9, "#D91F33", 3, "plastico")
    for x in (px + 10.5, px + pw - 10.5):
        ball(x, py + ph / 2, 31, 3.6, ouro, "metal", sz=0.7)
    _sai("ficha", -FICHA_FORA[0], -FICHA_FORA[1], w + FICHA_FORA[0] + FICHA_FORA[2], h + FICHA_FORA[1] + FICHA_FORA[3], 2.5, outline=4, samples=64)


def _macia(pts, k=14):  # a curva fechada que passa por todos os pontos (Catmull-Rom)
    out = []
    n = len(pts)
    for i in range(n):
        a, b, c, d = (pts[(i + j) % n] for j in (-1, 0, 1, 2))
        for q in range(k):
            t = q / k
            out.append(tuple(0.5 * (2 * b[e] + (c[e] - a[e]) * t + (2 * a[e] - 5 * b[e] + 4 * c[e] - d[e]) * t * t + (3 * b[e] - a[e] - 3 * c[e] + d[e]) * t ** 3) for e in (0, 1)))
    return out


def _fofa(pts, z, alto, raio, cor, passo=0.5):  # uma chapa estufada como almofada: some na beirada e chega em `alto` a `raio` dela, sem quina nas pontas
    import bpy
    import numpy as np
    from PIL import Image, ImageDraw
    from kit3d import U, mat
    x0, y0 = min(p[0] for p in pts) - 8, min(p[1] for p in pts) - 8
    nx, ny = (int((max(p[e] for p in pts) + 8 - o) / passo) + 1 for e, o in ((0, x0), (1, y0)))
    im = Image.new("L", (nx, ny), 0)
    ImageDraw.Draw(im).polygon([((x - x0) / passo, (y - y0) / passo) for x, y in pts], fill=1)
    dentro = np.array(im) > 0
    beira = np.argwhere(dentro & ~(np.roll(dentro, 1, 0) & np.roll(dentro, -1, 0) & np.roll(dentro, 1, 1) & np.roll(dentro, -1, 1)))
    perto = np.zeros(dentro.shape)
    for lin, col in np.argwhere(dentro):
        perto[lin, col] = min(1.0, math.sqrt(((beira - (lin, col)) ** 2).sum(1).min()) * passo / raio)
    # a altura borrada só com o que é de dentro: sem as estrias do meio de cada ponta
    def borra(a):
        for eixo in (0, 1):
            for _ in range(3):
                a = sum(np.roll(a, k, eixo) for k in range(-4, 5)) / 9
        return a
    altura = borra(np.sqrt(1 - (1 - perto) ** 2) * dentro) / np.maximum(borra(dentro * 1.0), 1e-6)
    altura = altura * np.sqrt(1 - (1 - np.minimum(1, perto * raio / 7)) ** 2)
    lugar, verts = -np.ones(dentro.shape, int), []
    for lin, col in np.argwhere(dentro):
        lugar[lin, col] = len(verts)
        verts.append(((x0 + col * passo) * U, -(y0 + lin * passo) * U, (z + alto * altura[lin, col]) * U))
    faces = [(lugar[a, b], lugar[a + 1, b], lugar[a + 1, b + 1], lugar[a, b + 1]) for a, b in np.argwhere(dentro[:-1, :-1] & dentro[1:, :-1] & dentro[:-1, 1:] & dentro[1:, 1:])]
    me = bpy.data.meshes.new("f")
    me.from_pydata(verts, [], [tuple(int(v) for v in f) for f in faces])
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    ob = bpy.data.objects.new("f", me)
    me.materials.append(mat(cor))
    bpy.context.scene.collection.objects.link(ob)
    liso = ob.modifiers.new("s", "SMOOTH")
    liso.iterations = 6


def chama():  # o fogo da mão quente (LootTag e DeliveryCard): três almofadas, da vermelha à amarela
    fora = [(50, 118), (23, 109), (8, 85), (10, 60), (19, 38), (27, 60), (35, 48), (35, 26), (53, 2), (58, 25), (70, 42), (79, 28), (91, 57), (94, 84), (79, 109)]
    meio = [(50, 112), (29, 104), (19, 86), (24, 66), (34, 76), (42, 62), (45, 40), (57, 46), (66, 63), (73, 60), (81, 82), (73, 103)]
    dentro = [(50, 107), (37, 102), (32, 89), (41, 80), (49, 65), (58, 79), (68, 90), (63, 102)]
    _fofa(_macia(fora), 0, 20, 17, "#E8391D")
    _fofa(_macia(meio), 13, 14, 14, "#FF8A1F")
    _fofa(_macia(dentro), 23, 10, 11, "#FFD440")
    _sai("chama", -8, -8, 118, 134, 2, outline=5, samples=56)


def dobro():  # o selo do primeiro roubo do dia (LootTag e DeliveryCard): o 2x no lacre vermelho com a beirada dourada
    import bpy
    from kit3d import U, ell, mat, slab
    dentes = [(60 + (57 + 2.6 * math.cos(16 * a)) * math.cos(a), 60 + (57 + 2.6 * math.cos(16 * a)) * math.sin(a)) for a in (2 * math.pi * i / 320 for i in range(320))]
    slab(dentes, 0, 20, "#FFC22E", 7, "metal", res=8)
    slab(ell(60, 60, 48, k=80), 12, 16, "#D91F33", 6, res=8)
    fonte = bpy.data.fonts.load(os.path.join(HERE, "..", "blender", "fontes", "LilitaOne-Regular.ttf"))
    for cor, z, engorda in (("#6E0A19", 24, 0.036), ("#FFF6E0", 33, 0.012)):
        for letra, x, tam in (("2", 41, 0.82), ("x", 80, 0.76)):
            cu = bpy.data.curves.new("t", "FONT")
            cu.body, cu.font, cu.size, cu.align_x, cu.align_y = letra, fonte, tam, "CENTER", "CENTER"
            cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = 0.04, 0.02, 4, engorda
            ob = bpy.data.objects.new("t", cu)
            cu.materials.append(mat(cor, "plastico"))
            ob.location, ob.rotation_euler = (x * U, -(62 - (x - 60) * 0.08) * U, z * U), (0, 0, math.radians(5))
            bpy.context.scene.collection.objects.link(ob)
    _sai("dobro", -10, -10, 140, 140, 2, outline=5, samples=56)


def sombra():  # a sombra macia do que está pendurado (uma só, para tudo)
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("L", (144, 144), 0)
    ImageDraw.Draw(im).rounded_rectangle((30, 30, 114, 114), 22, fill=255)
    a = im.filter(ImageFilter.GaussianBlur(11))
    im = Image.new("RGBA", a.size, (27, 17, 40, 0))
    im.putalpha(a)
    im.save(os.path.join(OUT, "toy_sombra.png"))


def rabisco():  # o círculo de canetão em volta do golpe marcado
    from PIL import Image, ImageDraw
    k = 4
    im = Image.new("L", (300 * k, 210 * k), 0)
    d = ImageDraw.Draw(im)
    voltas = 1.1  # passa um pouco do começo, como quem fecha o círculo à mão
    for i in range(1400):
        t = i / 1399
        a = -2.2 + voltas * 2 * math.pi * t
        rx, ry = 116 + 24 * t + 3 * math.sin(3 * a), 74 + 20 * t + 3 * math.cos(2 * a)
        g = 5.2 - 1.6 * abs(2 * t - 1) ** 3
        x, y = 150 + rx * math.cos(a), 105 + ry * math.sin(a)
        d.ellipse(((x - g) * k, (y - g) * k, (x + g) * k, (y + g) * k), fill=255)
    a = im.resize((600, 420), Image.LANCZOS)
    im = Image.new("RGBA", a.size, (255, 39, 64, 0))
    im.putalpha(a)
    im.save(os.path.join(OUT, "toy_rabisco.png"))


def foto():
    from kit3d import rr, slab
    slab(rr(0, 0, 240, 262, 12), 0, 12, "#FFFFFF", 4, "papel", holes=[rr(14, 14, 212, 150, 6)])
    _sai("foto", -6, -6, 252, 274, 1.5, outline=3.4)


def pino():
    from kit3d import ball
    ball(20, 20, 20, 17, TINGE)
    ball(20, 19, 34, 10, TINGE)
    _sai("pino", 0, 0, 40, 40, 2, outline=3)


def xis():
    from kit3d import box, ell, slab
    slab(ell(40, 42, 40), 0, 34, "#B81B32", 12)
    slab(ell(40, 38, 37), 26, 26, "#FF4351", 14)
    for r in (45, -45):
        box(20, 32.5, 40, 11, 50, 12, "#FFFFFF", r=5, bevel=4, rot=r, pivot=(40, 38))
    _sai("xis", -8, -8, 96, 98, 2, outline=5)


TUDO = {f.__name__: f for f in (ficha, chama, dobro, corpo, base, aro, brilho, telhado, parede, grama, toldo, vitrine, cartela, nicho, nicho_ouro, nicho_fundo, moldura, topo, furos, faixa, cortica, parafuso, placa, placa_aro, rua, corrente, tubo, cheio, barra, barra_aro, barra_vidro, geleia, setas, medalha, bussola, botao, anel, miolo, mao, seta, etiqueta, foto, pino, xis, sombra, rabisco, boanoite)}
TUDO.update({f"janela_{k + 1}": (lambda k=k: janela(k)) for k in range(5)})

if __name__ == "__main__":
    sys.path.insert(0, HERE)
    for nome in sys.argv[1:] or TUDO:
        _tinta()
        TUDO[nome]()
        print("ok", nome, flush=True)
