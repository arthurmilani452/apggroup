"""
Os doze emblemas de quadrilha e as três formas de fundo deles, como remendo bordado. O emblema vem em branco e cinza (com o contorno de tinta) e o
fundo em cinza claro: o jogo pinta o fundo na cor do bando (ImageColor3) e põe o emblema por cima, os dois no mesmo tamanho. Cada emblema usa sempre
a mesma forma (FUNDO; é a conta do GangBadge) e é encaixado nela. Saída: avenida/art/icons/Emblema<Nome>.png e EmblemaFundo<1 a 3>.png, 512 x 512.

  python3 avenida/art/desenhos_quadrilha.py                  # todos
  python3 avenida/art/desenhos_quadrilha.py EmblemaTatu      # só esses
  DESENHOS_FOTOS=<pasta> python3 ...                         # guarda a foto de cada um ali: na outra vez só o encaixe é refeito
"""
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import desenhos_base as d  # noqa: E402
import desenhos_coisas as coisas  # noqa: E402
import desenhos_turma as turma  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter  # noqa: E402

LADO, S = 512, 3
TINTA = (24, 26, 50)
BORDA = 44  # a beirada costurada do remendo, em pixels


def luz(cor):
    return 0.299 * cor[0] + 0.587 * cor[1] + 0.114 * cor[2]


TONS = {"Laranja": 0.56, "Bochecha": 0.7, "Petala": 0.62, "Flor": 0.62, "Glace": 0.62}  # o que ficaria branco em cima de branco


class Bordado(d.Figura):
    """A mesma figura, só com linha branca, cinza e preta: a cor principal vira cinza bem claro, o que é mais claro fica branco e o resto escurece
    na proporção. A máscara e a tinta continuam escuras."""

    def __init__(self, nome, vista, principal):
        super().__init__(nome, vista)
        self.principal = luz(principal)

    def add(self, label, color, builder, matrix=None, material="", **kw):
        v = luz(color)
        if v < 52:
            cor = d.C(34, 37, 60)
        else:
            t = TONS.get(label) or min(0.9, max(0.27, 0.8 * (v / self.principal) ** 1.2))  # nunca branco puro: a luz estoura e o volume some
            cor = d.C(round(251 * t), round(252 * t), round(255 * t))
        super().add(label, cor, builder, matrix, material, **kw)


# nome: (quem desenha, o giro, a altura da câmera, a cor que vira a clara, o fundo, quanto enche o fundo, o quanto sobe)
EMBLEMAS = {
    "Pombo": (turma.pombo_de_brasao, 0, 0.06, (190, 200, 234), 1, 1.12, 0),
    "Capivara": (lambda m: turma.capivara(m, corpo=False), -16, 0.1, (182, 118, 66), 2, 0.9, 4),
    "Tatu": (turma.tatu_de_brasao, 0, 0.12, (222, 168, 128), 3, 1.1, 2),
    "Gato": (lambda m: turma.gato(m, corpo=False), -10, 0.08, (250, 148, 52), 1, 0.96, 6),
    "Coxinha": (coisas.coxinha_de_brasao, 0, 0.1, (238, 150, 52), 2, 0.96, 0),
    "Mascara": (coisas.mascara_de_brasao, 0, 0.05, (236, 240, 252), 3, 1.05, 0),
    "Chave": (lambda m: _girado(m, coisas.chave, -38), 0, 0.05, (255, 186, 26), 1, 0.94, 0),
    "Raio": (coisas.raio, 0, 0.06, (255, 214, 36), 2, 0.92, 0),
    "Colher": (coisas.colheres_de_brasao, 0, 0.05, (190, 204, 232), 3, 1.12, 0),
    "Porco": (lambda m: turma.porco(m, corpo=False), -10, 0.08, (255, 150, 178), 1, 0.94, 4),
    "Coroa": (coisas.coroa, 0, 0.3, (236, 172, 24), 2, 0.9, 0),
    "Caveira": (coisas.caveira, 0, 0.08, (252, 246, 236), 3, 0.97, 4),
}


def _girado(m, faz, giro):
    with m.em(rot=(0, 0, giro)):
        faz(m)


# ------------------------------------------------------------------------------------------------------------------------------ o encaixe

def _norma(x, y, forma):
    """A distância do meio na medida de cada forma: 1 = o começo da beirada costurada."""
    r = LADO / 2 - 7 - BORDA
    x, y = np.abs(x) / r, np.abs(y) / r
    if forma == 1:
        return np.hypot(x, y)
    if forma == 2:
        return (x ** 4 + y ** 4) ** 0.25
    return ((x ** 1.3 + y ** 1.3) ** (1 / 1.3))


def encaixa(foto, forma, enche, sobe):
    """O desenho no tamanho em que ele toca a beirada do remendo, com uma sombra curta embaixo."""
    cinza = foto.convert("L")
    foto = Image.merge("RGBA", [Image.blend(c, cinza, 0.55) for c in foto.split()[:3]] + [foto.getchannel("A")])  # a luz azulada quase some: linha branca
    foto = foto.crop(foto.getchannel("A").point(lambda a: 255 if a > 60 else 0).getbbox())
    a = np.asarray(foto.getchannel("A").resize((foto.width // 4, foto.height // 4)), float)
    ys, xs = np.nonzero(a > 128)
    xs, ys = (xs + 0.5) * 4 - foto.width / 2, (ys + 0.5) * 4 - foto.height / 2
    lado = 0.6 * float(xs.mean())  # o meio é o do corpo, e não o da ponta da máscara
    xs = xs - lado
    n = np.sort(_norma(xs, ys, forma))
    k = enche / n[int(len(n) * 0.985)]  # uma ponta de orelha pode passar por cima da costura
    k = min(k, (LADO - 12) / foto.width, (LADO - 12) / foto.height)
    foto = foto.resize((round(foto.width * k), round(foto.height * k)), Image.LANCZOS)
    im = Image.new("RGBA", (LADO, LADO), TINTA + (0,))
    canto = (max(3, min(LADO - foto.width - 3, round((LADO - foto.width) / 2 - lado * k))), max(3, min(LADO - foto.height - 3, round((LADO - foto.height) / 2 - sobe))))
    im.alpha_composite(foto, canto)
    sombra = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sombra.putalpha(ImageChops.offset(im.getchannel("A"), 0, 9).filter(ImageFilter.GaussianBlur(5)).point(lambda v: v * 95 // 255))
    sombra.alpha_composite(im)
    return sombra


# ------------------------------------------------------------------------------------------------------------------------------ os fundos

def contorno(forma, recua=0.0):
    """A volta do remendo, `recua` pixels para dentro."""
    r = LADO / 2 - 7 - recua
    if forma == 1:
        return d.roda(r, 180)
    if forma == 2:
        return d._espalha(d.arredonda([(-r, -r), (r, -r), (r, r), (-r, r)], max(20, 150 - recua), 24), 9)
    q = (LADO * 0.56 - recua * 1.36)
    return d._espalha(d.arredonda([(0, -q), (q, 0), (0, q), (-q, 0)], max(20, 116 - recua * 0.5), 24), 9)


def fundo(forma):
    lado = LADO * S
    meio = lado / 2

    def poe(pontos):
        return [(meio + x * S, meio + y * S) for x, y in pontos]

    def mancha(recua):
        q = Image.new("L", (lado, lado), 0)
        ImageDraw.Draw(q).polygon(poe(contorno(forma, recua)), fill=255)
        return q
    fora, dentro, miolo = mancha(0), mancha(BORDA), mancha(BORDA + 7)
    # o pano: sarja (risquinhos na diagonal), mais claro em cima
    y, x = np.mgrid[0:lado, 0:lado] / S
    pano = 0.90 - 0.11 * (y / LADO) + 0.028 * np.sin((x + y) * 2 * math.pi / 7.5) + 0.012 * np.sin((x - y) * 2 * math.pi / 15)
    pano = Image.fromarray((np.clip(pano, 0, 1) * 255).astype("uint8"), "L")
    # a beirada: um ponto de linha grossa atrás do outro, por cima da borda do pano
    linha = Image.new("L", (lado, lado), 176)
    t = ImageDraw.Draw(linha)
    a, b = contorno(forma, -5), contorno(forma, BORDA + 5)
    voltas = [np.array(p + p[:1]) for p in (a, b)]
    medidas = [np.concatenate([[0], np.cumsum(np.hypot(*np.diff(v, axis=0).T))]) for v in voltas]
    n = round(medidas[0][-1] / 13.5)

    def ponto(v, m, u):
        u = (u % 1) * m[-1]
        return np.interp(u, m, v[:, 0]), np.interp(u, m, v[:, 1])
    for k in range(n):
        p, q = ponto(voltas[0], medidas[0], k / n), ponto(voltas[1], medidas[1], (k + 0.55) / n)
        for larg, cor in ((13.5, 192), (9.8, 240), (4.4, 255)):
            t.line(poe([p, q]), fill=cor, width=round(larg * S))
    # o volume da beirada: escura junto do pano e na volta de fora, clara no alto dela
    anel = ImageChops.subtract(fora, dentro)
    alto = ImageChops.subtract(mancha(11), mancha(BORDA - 13)).filter(ImageFilter.GaussianBlur(7 * S))
    linha = ImageChops.multiply(linha, alto.point(lambda v: 196 + v * 59 // 255))
    cinza = Image.new("L", (lado, lado), 0)
    cinza.paste(pano, (0, 0), dentro)
    sombra = ImageChops.invert(mancha(BORDA + 4)).filter(ImageFilter.GaussianBlur(6 * S)).point(lambda v: 255 - v * 80 // 255)
    cinza = ImageChops.multiply(cinza, sombra)
    cinza.paste(linha, (0, 0), anel)
    cinza.paste(Image.new("L", cinza.size, 70), (0, 0), ImageChops.subtract(dentro, miolo).filter(ImageFilter.GaussianBlur(1.2 * S)).point(lambda v: v * 150 // 255))
    # o contorno de tinta (preto: continua escuro em qualquer cor)
    tinta = Image.new("L", (lado, lado), 0)
    ImageDraw.Draw(tinta).polygon(poe(contorno(forma, -5)), fill=255)
    im = Image.merge("RGBA", (cinza, cinza, cinza, tinta))
    im = Image.composite(im, Image.merge("RGBA", (Image.new("L", cinza.size, 28),) * 3 + (tinta,)), fora)
    return im.resize((LADO, LADO), Image.LANCZOS)


def desenha(nome):
    curto, saida = nome[len("Emblema"):], os.path.join(d.base.OUT, nome + ".png")
    if curto.startswith("Fundo"):
        fundo(int(curto[-1])).save(saida, optimize=True)
        return
    faz, giro, vista, principal, forma, enche, sobe = EMBLEMAS[curto]
    with tempfile.TemporaryDirectory() as pasta:
        foto = os.path.join(os.environ.get("DESENHOS_FOTOS", pasta), nome + ".png")
        if not os.path.exists(foto):
            m = Bordado(nome, (0, vista, 1), principal)
            with m.em(rot=(0, giro, 0)):
                faz(m)
            d.base.SIZE, antes = 640, d.base.SIZE
            d.base.render(m, foto, 14)
            d.base.SIZE = antes
        encaixa(Image.open(foto).convert("RGBA"), forma, enche, sobe).save(saida, optimize=True)


TODOS = [f"EmblemaFundo{n}" for n in (1, 2, 3)] + ["Emblema" + n for n in EMBLEMAS]

if __name__ == "__main__":
    for nome in sys.argv[1:] or TODOS:
        desenha(nome)
        print("ok", nome, os.path.getsize(os.path.join(d.base.OUT, nome + ".png")) // 1024, "KB")
