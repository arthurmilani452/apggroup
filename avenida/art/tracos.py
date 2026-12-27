"""
A oficina do traço: o que o icones_menu.py usa para desenhar os ícones das telas em vetor (curvas de Bézier), do zero, só com números. Não
abre o Blender. Aqui moram a Forma (um contorno de curvas que se move, gira e estica), as cores de quatro tons e o Icone, que dá o mesmo
acabamento a todos os desenhos do pacote:

  o contorno      uma linha azul-noite grossa em volta de tudo, da mesma grossura em todos os ícones, com um pouco mais de peso embaixo
  a linha         a mesma tinta, mais fina, onde uma peça passa na frente da outra
  os tons         a cor clareia em cima; a sombra é uma lua dura embaixo e à direita, a luz um fio em cima e à esquerda
  a onda          nas peças grandes a parte clara termina numa onda, a do calçadão
  o brilho        um só, branco, no canto de cima à esquerda

O quadro é de 256 x 256, com o y para baixo. Quem vira o SVG em PNG é o Chromium do ambiente, como no kit/pecas.py.
"""
import contextlib
import json
import math
import os
import re
import subprocess
import tempfile

import numpy as np

LADO = 256
TINTA = "#0A0D1E"  # a tinta dos contornos das telas (Config.UI)
TRACO, LINHA, PESO = 12.0, 6.5, 4.0  # o contorno de fora, a linha de dentro e o peso a mais embaixo, em pixels do quadro de 256
NITIDEZ = 4  # o Chromium desenha quatro vezes maior e o PNG encolhe: a beirada sai lisa


class Cor:
    """Quatro tons da mesma tinta: claro (a luz), base, sombra e fundo (a grossura, o que está mais longe)."""

    def __init__(self, claro, base, sombra, fundo):
        self.claro, self.base, self.sombra, self.fundo = claro, base, sombra, fundo


OURO = Cor("#FFEE9C", "#FFC928", "#F2920F", "#B65C06")
CREME = Cor("#FFFFFF", "#FFF2D2", "#EBC891", "#B48650")
VERMELHO = Cor("#FF9A8F", "#F4384A", "#BE1840", "#7E0E33")
TELHA = Cor("#FFB27A", "#F9663A", "#CC3A2A", "#8C1F26")
AZUL = Cor("#86CEFF", "#2E8BFA", "#1B57CF", "#123894")
AGUA = Cor("#A2F7EA", "#25CFC6", "#0E94A6", "#0A5C78")
VERDE = Cor("#B4F98C", "#3CCB58", "#14974C", "#0A6440")
ROXO = Cor("#D9AEFF", "#9B51F4", "#6829C6", "#431889")
ROSA = Cor("#FFC0DC", "#FF62AB", "#D42F86", "#96195F")
LARANJA = Cor("#FFCF85", "#FF9330", "#DE6014", "#9A3A0C")
ACO = Cor("#FFFFFF", "#C6D4F0", "#8C9FCE", "#5A6A9E")
CHUMBO = Cor("#A5B2DC", "#6775A8", "#454F82", "#2C3460")
MADEIRA = Cor("#F2BC7C", "#D08A48", "#9C5A2C", "#683618")
ESTOPA = Cor("#F6CE92", "#DDA35C", "#AF7236", "#774620")
CARAMELO = Cor("#FFD08A", "#EC9D44", "#BD6C24", "#7E4314")
CAPIVARA = Cor("#D89A68", "#AE6C3E", "#7E4626", "#542B17")
POMBO = Cor("#CAD8F6", "#8FA3D6", "#6172AC", "#424F84")
NOITE = Cor("#6D7FD0", "#36438A", "#232D64", "#171E47")
PELE = Cor("#FFDDB4", "#F6BC86", "#D98C58", "#A8623A")
PELE_ESCURA = Cor("#C98C5E", "#9C6038", "#713F22", "#4C2814")


# ------------------------------------------------------------------------------------------------------------------------------- a Forma

class Forma:
    """Voltas de curvas de Bézier. Cada volta é (fechada, pontos): ponto, controle, controle, ponto, controle, controle, ponto..."""

    def __init__(self, voltas):
        self.voltas = [(f, np.asarray(p, float)) for f, p in voltas]

    def __add__(self, outra):
        return Forma(self.voltas + outra.voltas)

    def leva(self, m):
        m = np.asarray(m, float)
        return Forma([(f, p @ m[:, :2].T + m[:, 2]) for f, p in self.voltas])

    def move(self, x=0.0, y=0.0):
        return self.leva([[1, 0, x], [0, 1, y]])

    def gira(self, graus, x=128.0, y=128.0):
        c, s = math.cos(math.radians(graus)), math.sin(math.radians(graus))
        return self.leva([[c, -s, x - c * x + s * y], [s, c, y - s * x - c * y]])

    def estica(self, kx, ky=None, x=128.0, y=128.0):
        ky = kx if ky is None else ky
        return self.leva([[kx, 0, x - kx * x], [0, ky, y - ky * y]])

    def espelha(self, x=128.0):
        return self.estica(-1, 1, x, 0)

    def d(self):
        partes = []
        for fechada, p in self.voltas:
            partes.append("M%.2f %.2f" % tuple(p[0]))
            partes += ["C%.2f %.2f %.2f %.2f %.2f %.2f" % (*p[i], *p[i + 1], *p[i + 2]) for i in range(1, len(p) - 2, 3)]
            if fechada:
                partes.append("Z")
        return "".join(partes)

    def pontos(self, n=10):
        """A forma em pontos (n por trecho), para medir."""
        t = np.linspace(0, 1, n + 1)[:, None]
        saida = []
        for _, p in self.voltas:
            for i in range(0, len(p) - 3, 3):
                a, b, c, e = p[i:i + 4]
                saida.append((1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * e)
        return np.vstack(saida)

    def caixa(self):
        p = self.pontos()
        return (*p.min(0), *p.max(0))


def _reta(a, b):
    return [a + (b - a) / 3, a + (b - a) * 2 / 3, b]


def quinas(pontos, r=0.0):
    """Um polígono com as quinas redondas (arcos de verdade). r vale para todas; um ponto (x, y, r) tem a sua."""
    q = [(np.array(p[:2], float), p[2] if len(p) > 2 else r) for p in pontos]
    n = len(q)
    lados = [float(np.hypot(*(q[(i + 1) % n][0] - q[i][0]))) for i in range(n)]
    cantos = []
    for i, (b, raio) in enumerate(q):
        u, v = q[i - 1][0] - b, q[(i + 1) % n][0] - b
        u, v = u / max(np.hypot(*u), 1e-9), v / max(np.hypot(*v), 1e-9)
        meio = math.acos(max(-1.0, min(1.0, float(u @ v)))) / 2
        if raio <= 0 or meio > math.pi / 2 - 1e-3:
            cantos.append((b, b, b, b))
            continue
        t = min(raio / math.tan(meio), 0.5 * lados[i - 1], 0.5 * lados[i])
        h = 4 / 3 * math.tan((math.pi - 2 * meio) / 4) * t * math.tan(meio)
        cantos.append((b + u * t, b + u * (t - h), b + v * (t - h), b + v * t))
    volta = [cantos[0][0]]
    for i, (a, c1, c2, e) in enumerate(cantos):
        volta += [c1, c2, e] + _reta(e, cantos[(i + 1) % n][0])
    return Forma([(True, volta)])


def macia(pontos, fechada=True, k=0.36):
    """Uma linha que passa macia por todos os pontos. Um ponto (x, y, 0) é uma quina: a linha chega e sai reta dele."""
    p = [np.array(q[:2], float) for q in pontos]
    quina = [len(q) > 2 for q in pontos]
    n = len(p)

    def rumo(i):
        a, b = (p[i - 1], p[(i + 1) % n]) if fechada else (p[max(0, i - 1)], p[min(n - 1, i + 1)])
        v = b - a
        return v / max(np.hypot(*v), 1e-9)
    volta = [p[0]]
    for i in range(n if fechada else n - 1):
        j = (i + 1) % n
        lado = float(np.hypot(*(p[j] - p[i])))
        c1 = p[i] + (p[j] - p[i]) / 3 if quina[i] else p[i] + rumo(i) * lado * k
        c2 = p[j] + (p[i] - p[j]) / 3 if quina[j] else p[j] - rumo(j) * lado * k
        volta += [c1, c2, p[j]]
    return Forma([(fechada, volta)])


def oval(x, y, rx, ry=None, giro=0.0):
    ry = rx if ry is None else ry
    k = 0.5522847
    p = [(1, 0), (1, k), (k, 1), (0, 1), (-k, 1), (-1, k), (-1, 0), (-1, -k), (-k, -1), (0, -1), (k, -1), (1, -k), (1, 0)]
    return Forma([(True, [(x + rx * a, y + ry * b) for a, b in p])]).gira(giro, x, y)


def caixa(x, y, w, h, r=12.0):
    """Um retângulo de cantos redondos. r: um só, ou (cima esquerda, cima direita, baixo direita, baixo esquerda)."""
    r = r if isinstance(r, (tuple, list)) else (r,) * 4
    return quinas([(x, y, r[0]), (x + w, y, r[1]), (x + w, y + h, r[2]), (x, y + h, r[3])])


def caminho(texto):
    """Um caminho escrito à mão, com as letras do SVG (M L H V C S Q Z, maiúsculas ou minúsculas)."""
    fichas = re.findall(r"[A-Za-z]|-?\d*\.?\d+", texto)
    voltas, volta, agora, letra, antes, i = [], [], np.zeros(2), "", None, 0

    def toma(n):
        nonlocal i
        v = [float(x) for x in fichas[i:i + n]]
        i += n
        return v
    while i < len(fichas):
        if fichas[i].isalpha():
            letra = fichas[i]
            i += 1
            if letra in "Zz":
                if np.hypot(*(volta[0] - agora)) > 1e-6:
                    volta += _reta(agora, volta[0])
                voltas.append((True, volta))
                agora, volta = volta[0], []
                continue
        base = agora if letra.islower() else np.zeros(2)
        tipo = letra.upper()
        if tipo == "M":
            if volta:
                voltas.append((False, volta))
            agora = base + toma(2)
            volta, antes, letra = [agora], None, "l" if letra == "m" else "L"
            continue
        if not volta:
            volta = [agora]
        if tipo == "L":
            fim = base + toma(2)
            volta += _reta(agora, fim)
            antes = None
        elif tipo in "HV":
            v = toma(1)[0]
            fim = agora.copy()
            fim[0 if tipo == "H" else 1] = v + (base[0 if tipo == "H" else 1])
            volta += _reta(agora, fim)
            antes = None
        elif tipo in "CS":
            c1 = base + toma(2) if tipo == "C" else (2 * agora - antes if antes is not None else agora)
            c2, fim = base + toma(2), base + toma(2)
            volta += [c1, c2, fim]
            antes = c2
        elif tipo == "Q":
            c, fim = base + toma(2), base + toma(2)
            volta += [agora + (c - agora) * 2 / 3, fim + (c - fim) * 2 / 3, fim]
            antes = None
        else:
            raise ValueError(f"letra {letra!r} no caminho")
        agora = fim
    if volta:
        voltas.append((False, volta))
    return Forma(voltas)


def tubo(pontos, largura, reto=False, pontas=(True, True), passo=3.0):
    """Um tubo que passa pelos pontos. largura: uma só ou uma por ponto. pontas: redondas ou cortadas (no começo, no fim)."""
    meio = Forma([(False, sum((_reta(np.array(a, float), np.array(b, float)) for a, b in zip(pontos, pontos[1:])), [np.array(pontos[0], float)]))]) if reto \
        else macia(pontos, False)
    larguras = list(largura) if isinstance(largura, (list, tuple)) else [largura] * len(pontos)
    p, w = [], []
    linha = meio.voltas[0][1]
    for k in range(len(pontos) - 1):
        trecho = Forma([(False, linha[3 * k:3 * k + 4])])
        n = max(2, int(math.ceil(np.hypot(*np.diff(trecho.pontos(8), axis=0).T).sum() / passo)))
        q = trecho.pontos(n)
        p += list(q[:-1])
        w += list(np.linspace(larguras[k], larguras[k + 1], n + 1)[:-1])
    p, w = np.array(p + [q[-1]]), np.array(w + [larguras[-1]]) / 2
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]
    n = np.c_[-t[:, 1], t[:, 0]]
    volta = list(p + n * w[:, None])

    def tampa(c, a0, r):
        return [c + r * np.array([math.cos(a0 - math.pi * k / 10), math.sin(a0 - math.pi * k / 10)]) for k in range(1, 10)]
    if pontas[1]:
        volta += tampa(p[-1], math.atan2(*n[-1][::-1]), w[-1])
    volta += list((p - n * w[:, None])[::-1])
    if pontas[0]:
        volta += tampa(p[0], math.atan2(*(-n[0])[::-1]), w[0])
    saida = [volta[0]]
    for a, b in zip(volta, volta[1:]):
        saida += _reta(a, b)
    saida += _reta(volta[-1], volta[0])
    return Forma([(True, saida)])


def onda(x0, x1, y, alto, amplitude, voltas=1.0, fase=0.0, r=10.0, n=48):
    """Uma faixa do calçadão: a beirada de cima e a de baixo fazem a mesma onda. r: as quinas das pontas."""
    def linha(sobe):
        return [(x0 + (x1 - x0) * k / n, y + sobe + amplitude * math.sin(2 * math.pi * (voltas * k / n + fase))) for k in range(n + 1)]
    cima, baixo = linha(-alto / 2), linha(alto / 2)
    r = min(r, alto / 2 - 0.5)
    corta = max(1, int(round(r / abs(x1 - x0) * n)))
    # as pontas arredondadas: tira os últimos pontos e deixa o canto virar
    pontos = cima[corta:-corta] + [(x1, cima[-1][1] + r), (x1, baixo[-1][1] - r)] + baixo[::-1][corta:-corta] + [(x0, baixo[0][1] - r), (x0, cima[0][1] + r)]
    return macia(pontos)


def estrela(x, y, r, dentro=0.5, pontas=5, macio=0.16, giro=0.0):
    p = []
    for k in range(2 * pontas):
        a = math.pi * k / pontas - math.pi / 2 + math.radians(giro)
        d = r if k % 2 == 0 else r * dentro
        p.append((x + d * math.cos(a), y + d * math.sin(a), r * macio if k % 2 == 0 else r * macio * 0.5))
    return quinas(p)


# ------------------------------------------------------------------------------------------------------------------------------- o Icone

class Icone:
    """Um desenho do pacote. `peca` põe uma forma com o acabamento inteiro; `dentro` abre um recorte para pintar por cima dela."""
    _corte = 0

    def __init__(self, giro=-6.0, tam=240.0, traco=TRACO, peso=PESO):
        self.giro, self.tam, self.traco, self.peso = giro, tam, traco, peso
        self.fora, self.corpo, self.defs = [], [], []

    # as ferramentas de baixo
    def _id(self, letra):
        Icone._corte += 1
        return f"{letra}{Icone._corte}"

    def poe(self, texto):
        self.corpo.append(texto)

    def pinta(self, forma, cor, opaco=1.0, par=False):
        """Uma mancha de cor chapada, sem acabamento."""
        self.poe(f'<path d="{forma.d()}" fill="{cor}"' + (f' opacity="{opaco}"' if opaco < 1 else "") + (' fill-rule="evenodd"' if par else "") + "/>")

    def risca(self, forma, cor, largura, opaco=1.0):
        """Uma linha de ponta redonda por cima do caminho."""
        self.poe(f'<path d="{forma.d()}" fill="none" stroke="{cor}" stroke-width="{largura}" stroke-linecap="round" stroke-linejoin="round"'
                 + (f' opacity="{opaco}"' if opaco < 1 else "") + "/>")

    @contextlib.contextmanager
    def dentro(self, forma, par=False):
        nome = self._id("c")
        self.defs.append(f'<clipPath id="{nome}"><path d="{forma.d()}"' + (' clip-rule="evenodd"' if par else "") + "/></clipPath>")
        self.poe(f'<g clip-path="url(#{nome})">')
        yield self
        self.poe("</g>")

    def degrade(self, forma, cima, baixo, onde=(0.0, 1.0)):
        _, y0, _, y1 = forma.caixa()
        nome = self._id("g")
        self.defs.append(f'<linearGradient id="{nome}" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="{y0 + (y1 - y0) * onde[0]:.1f}" y2="{y0 + (y1 - y0) * onde[1]:.1f}">'
                         f'<stop offset="0" stop-color="{cima}"/><stop offset="1" stop-color="{baixo}"/></linearGradient>')
        return f"url(#{nome})"

    # o acabamento do pacote
    def lua(self, forma, cor, x, y, opaco=1.0):
        """A parte da forma que sobra quando ela anda (x, y): a sombra dura de um lado, o fio de luz do outro. Vale dentro do recorte dela."""
        a, b, c, d = forma.caixa()
        f = 60
        folha = f"M{a - f:.0f} {b - f:.0f}H{c + f:.0f}V{d + f:.0f}H{a - f:.0f}Z"
        self.poe(f'<path fill-rule="evenodd" d="{folha}{forma.move(x, y).d()}" fill="{cor}"' + (f' opacity="{opaco}"' if opaco < 1 else "") + "/>")

    def contorna(self, forma):
        """A forma entra na silhueta: o contorno grosso passa por fora dela."""
        self.fora.append(forma)

    def peca(self, forma, cor, sombra=10.0, luz=4.5, linha=LINHA, fora=True, grossura=0.0, clareia=0.5, par=False):
        """Uma peça com o acabamento inteiro. sombra e luz: a grossura da lua escura e do fio claro (0 = sem). linha: a tinta em volta, onde
        ela passa na frente de outra. grossura: a beirada de baixo, como a dos botões de brinquedo."""
        if grossura:
            passos = max(2, int(grossura / 1.5))
            baixo = [forma.move(0.12 * grossura * k / passos, grossura * k / passos) for k in range(1, passos + 1)]
            for f in baixo:
                if fora:
                    self.contorna(f)
                if linha:
                    self.risca(f, TINTA, 2 * linha)
            for f in baixo:
                self.pinta(f, cor.fundo)
        if fora:
            self.contorna(forma)
        if linha:
            self.risca(forma, TINTA, 2 * linha)
        with self.dentro(forma, par):
            meio = _mistura(cor.base, cor.claro, clareia)
            self.pinta(forma, self.degrade(forma, meio, cor.base, (0.0, 0.62)) if clareia else cor.base, par=par)
            if sombra:
                self.lua(forma, cor.sombra, -0.5 * sombra, -sombra)
            if luz:
                self.lua(forma, cor.claro, 0.75 * luz, luz)
        return forma

    def projeta(self, de, em, cor, x=3.0, y=9.0, opaco=1.0):
        """A sombra que uma peça joga na outra (a aba no rosto, o telhado na parede)."""
        with self.dentro(em):
            self.pinta(de.move(x, y), cor, opaco)

    def ondula(self, forma, cor, y, amplitude=7.0, voltas=1.0, fase=0.0, opaco=1.0):
        """A parte clara de uma peça grande: acima de y, com a beirada em onda (a do calçadão)."""
        a, b, c, _ = forma.caixa()
        n = 24
        linha = [(a - 4 + (c - a + 8) * k / n, y + amplitude * math.sin(2 * math.pi * (voltas * k / n + fase))) for k in range(n + 1)]
        with self.dentro(forma):
            self.pinta(macia([(a - 20, b - 20, 0), (c + 20, b - 20, 0), (*linha[-1], 0)] + linha[-2:0:-1] + [(*linha[0], 0)]), cor, opaco)

    def brilho(self, pontos, largura=9.0, pingo=None):
        """O brilho branco: uma pincelada gordinha no meio e fina nas pontas, e o pingo que vem depois dela."""
        p = [tuple(q) for q in macia(pontos, False).pontos(8)]
        p = [q for i, q in enumerate(p) if not i or q != p[i - 1]]
        n = len(p) - 1
        self.pinta(tubo(p, [largura * (0.42 + 0.58 * math.sin(math.pi * k / n) ** 0.7) for k in range(n + 1)], reto=True), "#FFFFFF")
        if pingo:
            self.pinta(oval(pingo[0], pingo[1], largura * 0.5), "#FFFFFF")

    def svg(self):
        pontos = np.vstack([f.gira(self.giro).pontos(6) for f in self.fora])
        (x0, y0), (x1, y1) = pontos.min(0), pontos.max(0)
        k = (self.tam - 2 * self.traco - self.peso) / max(x1 - x0, y1 - y0)
        dx, dy = LADO / 2 - k * (x0 + x1) / 2, (LADO - self.peso) / 2 - k * (y0 + y1) / 2
        silhueta = "".join(f'<path d="{f.d()}"/>' for f in self.fora)
        lugar = f'transform="translate({dx:.2f} {dy:.2f}) scale({k:.4f}) rotate({self.giro} 128 128)"'
        tinta = f'<g fill="{TINTA}" stroke="{TINTA}" stroke-width="{2 * self.traco / k:.2f}" stroke-linejoin="round" stroke-linecap="round" {lugar}>{silhueta}</g>'
        peso = "".join(f'<g transform="translate(0 {self.peso * q / 3:.2f})">{tinta}</g>' for q in (1, 2, 3)) if self.peso else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{LADO}" height="{LADO}" viewBox="0 0 {LADO} {LADO}"><defs>{"".join(self.defs)}</defs>'
                f'{peso}{tinta}<g {lugar}>{"".join(self.corpo)}</g></svg>')


def _mistura(a, b, t):
    """A cor entre a e b."""
    p, q = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(p, q))


mistura = _mistura

_JS = """const {createRequire}=require('module');const {chromium}=createRequire('/opt/')('playwright');const fs=require('fs');(async()=>{
const b=await chromium.launch();const [lado,nitidez,jobs]=JSON.parse(fs.readFileSync(process.argv[1]));
const p=await b.newPage({viewport:{width:lado,height:lado},deviceScaleFactor:nitidez});
for(const [svg,f] of jobs){await p.setContent('<style>body{margin:0}svg{display:block}</style>'+svg);await p.screenshot({path:f,omitBackground:true})}
await b.close()})()"""


def fotografa(desenhos, pasta, lado=LADO):
    """{nome: svg} vira pasta/<nome>.png, lado x lado, com o fundo transparente (e a cor da tinta escondida nele: a beirada não ganha halo)."""
    from PIL import Image
    os.makedirs(pasta, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        jobs = [[svg, os.path.join(tmp, nome + ".png")] for nome, svg in desenhos.items()]
        with open(os.path.join(tmp, "jobs.json"), "w", encoding="utf-8") as f:
            json.dump([LADO, NITIDEZ, jobs], f)
        subprocess.run(["node", "-e", _JS, os.path.join(tmp, "jobs.json")], check=True)
        for nome in desenhos:
            im = np.asarray(Image.open(os.path.join(tmp, nome + ".png")).convert("RGBA"), float) / 255
            cheio = np.dstack([im[..., :3] * im[..., 3:], im[..., 3]])  # encolhe com a cor já pesada pelo alfa
            k = cheio.shape[0] // lado
            pequeno = cheio.reshape(lado, k, lado, k, 4).mean((1, 3))
            alfa = pequeno[..., 3:]
            tinta = np.array([int(TINTA[i:i + 2], 16) for i in (1, 3, 5)]) / 255
            cor = np.where(alfa > 1 / 512, pequeno[..., :3] / np.maximum(alfa, 1e-6), tinta)
            Image.fromarray(np.clip(np.dstack([cor, alfa]) * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA").save(os.path.join(pasta, nome + ".png"), optimize=True)
