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
    "cartela": ((232, 330), (60, 60, 60, 60), 5, 1.5),
}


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


def _corte(nome, **k):
    (w, h), _, over, px = CORTE[nome]
    _sai(nome, -over, -over, w + 2 * over, h + 2 * over, px, outline=over * 0.78 if over else 0, **k)


# ---------------------------------------------------------------- botões e cartões (brancos: o jogo tinge)
def corpo():
    from kit3d import slab, rr
    slab(rr(0, 0, 80, 64, 18), 0, 30, TINGE, 11, res=8)
    (w, h), _, over, px = CORTE["corpo"]
    _sai("corpo", -over, -over, w + 2 * over, h + 2 * over, px, outline=0)


def base():
    from kit3d import slab, rr
    slab(rr(0, 0, 80, 64, 18), 0, 20, TINGE, 5, res=6)
    (w, h), _, over, px = CORTE["base"]
    _sai("base", -over, -over, w + 2 * over, h + 2 * over, px, outline=0)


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


# ---------------------------------------------------------------- o galpão e o mural
def moldura():
    from kit3d import rr, slab
    slab(rr(0, 0, 300, 300, 40), 0, 66, TINGE, 18, holes=[rr(44, 44, 212, 212, 24)], res=8)
    _corte("moldura")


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
    screw(16, 16, 0, 15, "#FFD23D")
    _sai("parafuso", -4, -4, 40, 40, 2.4, outline=3)


# ---------------------------------------------------------------- placas, barras e o que vai pendurado
def placa():
    from kit3d import rr, slab
    slab(rr(9, 9, 182, 78, 18), 0, 20, "#FFFFFF", 5)
    (w, h), _, over, px = CORTE["placa"]
    _sai("placa", -over, -over, w + 2 * over, h + 2 * over, px, outline=0)


def placa_aro():
    from kit3d import rr, slab
    slab(rr(0, 0, 200, 96, 26), 0, 34, TINGE, 11, holes=[rr(12, 12, 176, 72, 16)], res=8)
    _corte("placa_aro")


def rua():
    from kit3d import box, rr, screw, slab
    box(0, 0, 220, 90, 0, 26, "#1F5BE0", r=18, bevel=9)
    slab(rr(8, 8, 204, 74, 13), 22, 7, "#FFFFFF", 2.5, holes=[rr(12.5, 12.5, 195, 65, 9)])
    for x in (27, 193):
        screw(x, 45, 24, 7)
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


def etiqueta():
    from kit3d import ell, rpoly, slab
    slab(rpoly([(24, 0), (132, 0), (132, 48), (24, 48), (0, 24)], [8, 10, 10, 8, 8]), 0, 9, "#FFF1C9", 3.5, "papel", holes=[ell(23, 24, 5.5, k=20)])
    _corte("etiqueta")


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


TUDO = {f.__name__: f for f in (corpo, base, aro, brilho, telhado, parede, grama, toldo, vitrine, cartela, moldura, topo, furos, faixa, cortica, parafuso, placa, placa_aro, rua, corrente, tubo, cheio, etiqueta, foto, pino, xis)}
TUDO.update({f"janela_{k + 1}": (lambda k=k: janela(k)) for k in range(5)})

if __name__ == "__main__":
    sys.path.insert(0, HERE)
    for nome in sys.argv[1:] or TUDO:
        _tinta()
        TUDO[nome]()
        print("ok", nome, flush=True)
