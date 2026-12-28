"""O que as seis lojas novas dividem (PetShop, Surf, Fosseis, Tenis, Antiquario e Cambio): o nome em dois idiomas, a luminária de vidro, a cara dos
bichos mascarados, a espuma, os pingos e o osso. Não gera modelo nenhum sozinho: cada loja tem o script dela (LojaPetShop.py, LojaSurf.py...), com o
telhado, a fachada, a sala, o balcão, o que se mexe, os dois móveis e os três itens. As medidas são as das cinco lojinhas (LojinhasKit.py e
builder/small_shops.py), e a fachada, as paredes e os tornos vêm delas.

O pincel é o Kit do CasaDentroA. Na rua, no móvel e no item ele fica no frame `rua(m)`: x para a DIREITA de quem olha, y para cima e z para FORA, na
direção de quem olha (o LojinhasKit chama de u, v, w); assim nada sai espelhado. Dentro da sala o frame é o do modelo: z para o fundo.

As regras que valem para todas:
  - luminária: o vidro é o rótulo Globo (Glass, a âncora deixa transparente) e a lâmpada acesa, pequena, é o rótulo Lampada (Neon) e aparece dentro;
  - o nome: NomePt e NomeEn (as letras, que acendem de noite) e ContornoPt e ContornoEn (a borda e a sombra, que não acendem);
  - bicho da casa usa máscara de ladrão;
  - nada de branco puro em coisa grande (piso, parede, armário): o branco fica para o olho e a letra. O piso leva dois tons médios;
  - a mesma cor com o mesmo material vira UMA peça, com o rótulo de quem chegou primeiro: vidro de coisas diferentes tem de ter cor diferente."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import Letras3D as L3  # noqa: E402
import LojinhasKit as fk  # noqa: E402  a fachada das lojinhas: parede, vitrine, portal, cornija, toldo
from CasaDentroA import GLASS, METAL, NEON, Kit, ccw, oval, rect, soft  # noqa: E402, F401  o pincel e os contornos
from mathutils import Vector  # noqa: E402
from SalaPadaria import canto_vivo, clip, faixa, parede, roda, volta  # noqa: E402, F401  as paredes, as molduras e os tornos sem tampa

rgb = lp.rgb
# os limites de triângulos combinados com o mapa (a Fachada soma as duas línguas); a zona do PetShop é a mais cheia
LIMITES = dict(Telhado=1500, Fachada=3000, Movel=600, Item=350, Sala=4800, Mesao=1300, Vivo=700)
CHEIA = dict(Telhado=1300, Fachada=2800, Movel=550, Item=330, Sala=4500, Mesao=1100, Vivo=600)
LOJAS_CHEIAS = {"PetShop"}
FOLGA = 1.1  # como desenhado, antes de o lighten tirar as faces que ninguém vê
MACIO = math.radians(80)  # a sombra corre lisa até aqui: bola de seis lados e tubo de cinco saem redondos; a quina de caixa (90 graus) continua viva
X, Z0, Z1, H = 17.0, 0.6, 27.0, 12.0  # as faces de dentro das paredes e o teto
BALCAO_D = 15.0  # o meio do balcão
TINTA, OLHO, LAMPADA, VIDRO = rgb(34, 32, 46), rgb(255, 254, 248), rgb(255, 214, 132), rgb(216, 238, 244)
VIDRO_QUENTE = rgb(255, 238, 206)  # o vidro das luminárias: outra cor, porque a mesma cor e o mesmo material viram uma peça só (e ele tem o rótulo dele)
VOLTA = dict(a0=0.0, a1=360.0)  # torno inteiro (o roda() sem isto já dá a volta; é para passar adiante)


def rua(m):
    """O pincel de quem está na frente do modelo: x para a direita, y para cima, z para fora."""
    return Kit(m, fk.FRENTE)


# ------------------------------------------------------------------------------------------------- os modelos
def limite(tipo, loja):
    return (CHEIA if loja in LOJAS_CHEIAS else LIMITES)[tipo]


class Modelo(lp.Model):
    """O modelo com a cota de verdade: ela vale para o que vai ao Roblox, depois do lighten; o desenho pode passar um pouco."""

    def __init__(self, nome, cota, **kw):
        kw.setdefault("sharp", MACIO)
        super().__init__(nome, limit=int(cota * FOLGA), **kw)
        self.cota = cota

    def build_files(self, out_dir=lp.OUT, render=True):
        st = super().build_files(out_dir, render)
        if st["triangles"] > self.cota:
            raise SystemExit(f"{self.name}: {st['triangles']} triângulos (cota {self.cota})")
        st["limit"] = self.cota
        return st


def telhado(loja):
    return Modelo("Telhado" + loja, limite("Telhado", loja), view=(.45, .3, -1))


def fachada(loja):
    return Modelo("Fachada" + loja, limite("Fachada", loja), view=(-.45, .2, -1), sharp=math.radians(46))


def dentro(tipo, loja, view=(.35, .4, -1)):
    return Modelo(tipo + loja, limite(tipo, loja), view=view)


def movel(nome, loja):
    return Modelo(nome, limite("Movel", loja), view=(-.5, .4, -1))


def item(nome, loja):
    """O que se rouba: tudo com o rótulo Item, que gira no pedestal; por isso é fechado atrás e embaixo."""
    m = Modelo(nome, limite("Item", loja), view=(-.5, .35, -1))
    m.spin("Item", (0, 0, 0), (0, 1, 0))
    return m


def pronto(m):
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o nome da loja
def shape_inflada(bm, parte, w0, w1, recuo):
    """A letra gorda e barata: do contorno (em w0) sobe inclinada até a cara, `recuo` para dentro (em w1). Um degrau só: parece estufada e custa a
    metade da letra de parede reta com a beirada chanfrada."""
    baixo = [[bm.verts.new((u, v, w0)) for u, v in laco] for laco in parte]
    cima = [[bm.verts.new((u, v, w1)) for u, v in L3.encolhe(laco, recuo)] for laco in parte]
    for a, b in zip(baixo, cima):
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
            e = bm.edges.get((b[i], b[j]))
            e.smooth = False
    L3._tampa(bm, cima, 1)


def nome(m, pt, en, fonte, alt, cor, borda, sombra=None, largura=19.5, pos=(0, 0), w=fk.PLACA_W, fundo=.2, recuo=.09, gordura=.16, tol=.024,
         tol_borda=.075, grossura=.13, **kw):
    """O nome em letras 3D, uma malha por idioma, pregado na cara da placa (w): a borda gorda atrás e as letras na frente, tudo até TOLDO_W.
    borda: a cor (grossura = 0: pintada na placa); sombra: (cor, du, dv), pintada na placa. kw: os do Letras3D.escreve (arco, pulo, inclina, espaco, estica)."""
    for lingua in ("Pt", "En"):
        m.separate("Contorno" + lingua)
        m.separate("Nome" + lingua)
    for lingua, texto in (("Pt", pt), ("En", en)):
        letras = L3.escreve(texto, fonte, alt, (0, 0), largura=largura, tol=tol, **kw)
        lugar = L3.OLHA_Z @ lp.place((pos[0], fk.PLACA_V + pos[1], w - .01))
        if sombra:
            for parte in L3.mancha(L3.lacos(letras), gordura, (sombra[1], sombra[2]), tol=.09):
                L3.junta(m, "Contorno" + lingua, sombra[0], L3.shape_chapa, lugar, parte=parte, w0=.03, w1=.03)
        if grossura:
            L3.contorno(m, "Contorno" + lingua, letras, gordura, borda, 0.0, grossura, lugar, tol=tol_borda)
        else:  # a borda pintada na placa
            for parte in L3.mancha(L3.lacos(letras), gordura, tol=tol_borda):
                L3.junta(m, "Contorno" + lingua, borda, L3.shape_chapa, lugar, parte=parte, w0=.04, w1=.04)
        for parte in L3.lacos(letras):
            L3.junta(m, "Nome" + lingua, cor, shape_inflada, lugar, parte=parte, w0=max(0.0, grossura - .01), w1=grossura + fundo, recuo=L3._cabe(parte, recuo))


# ------------------------------------------------------------------------------------------------- a luminária
def globo(k, pos, r=.55, fio=.0, tampa=None, cor_tampa=TINTA, forma="bola", seg=8, mat_tampa="", vidro=VIDRO_QUENTE, luz=LAMPADA, rotulo="Tampa", cor_fio=TINTA):
    """Uma luminária pendurada: o fio (de comprimento `fio`), a tampa, o globo de vidro transparente e a lâmpada pequena acesa lá dentro. pos: o
    ponto de onde o fio sai (o teto). forma: "bola", "sino" (aberto embaixo) ou "pera"."""
    q = k.at(pos)
    if fio:
        q.wire("Fio", cor_fio, [(0, 0.02, 0), (0, -fio, 0)], .05, seg=3)
    q = q.at((0, -fio, 0))
    t = tampa or [(0.0, 0.0), (r * .5, -.04), (r * .56, -r * .34), (r * .4, -r * .42)]
    roda(q, rotulo, cor_tampa, t[::-1], seg, mat=mat_tampa)
    perfil = {"bola": [(0.0, -2.12), (.72, -1.86), (1.0, -1.2), (.5, -.36)], "sino": [(1.18, -1.72), (.9, -.9), (.42, -.36)],
              "pera": [(0.0, -2.35), (.66, -2.0), (.84, -1.4), (.42, -.36)]}[forma]
    roda(q, "Globo", vidro, [(a * r, b * r) for a, b in perfil], seg, mat=GLASS)
    roda(q, "Lampada", luz, [(0.0, -1.55 * r), (.34 * r, -1.2 * r), (.14 * r, -.5 * r)], 6, mat=NEON)


# ------------------------------------------------------------------------------------------------- bichos
class Casca:
    """Uma bola achatada (rx, ry, rz) no frame de um pincel, com a frente em +z: serve de cabeça. Tudo o que se pinta nela acompanha a curva.
    g: graus para a direita de quem olha; a: graus para cima; folga: quanto sai da casca (1 = em cima dela)."""

    def __init__(self, k, rx, ry, rz, pos=(0, 0, 0), rot=(0, 0, 0)):
        self.k, self.r = k.at(pos, rot), (rx, ry, rz)

    def p(self, g, a, folga=1.0):
        g, a = math.radians(g), math.radians(a)
        rx, ry, rz = self.r
        return (rx * math.sin(g) * math.cos(a) * folga, ry * math.sin(a) * folga, rz * math.cos(g) * math.cos(a) * folga)

    def bola(self, label, cor, seg=12, rings=7, mat=""):
        self.k.ball(label, cor, 1.0, scale=self.r, seg=seg, rings=rings, mat=mat)
        return self

    def fita(self, label, cor, gs, baixo, cima, folga=1.03, mat=""):
        """Uma faixa colada: gs, os ângulos; baixo e cima, a altura (graus) da beirada em cada um (número ou função do ângulo)."""
        lo = baixo if callable(baixo) else lambda g: baixo
        hi = cima if callable(cima) else lambda g: cima
        self.k.faces(label, cor, [[self.p(g, lo(g), folga), self.p(h, lo(h), folga), self.p(h, hi(h), folga), self.p(g, hi(g), folga)] for g, h in zip(gs, gs[1:])], mat)

    def disco(self, label, cor, g, a, w, h, folga=1.03, n=10, mat="", giro=0.0, meio=0.0):
        """Um oval colado na casca: w e h, os meios tamanhos em studs. meio: quanto o miolo estufa (parte do raio)."""
        rx, ry, rz = self.r
        kg, ka = math.degrees(1 / max(.2, (rx + rz) / 2 * math.cos(math.radians(a)))), math.degrees(1 / ry)
        c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
        pts = []
        for i in range(n):
            t = 2 * math.pi * i / n
            x, y = w * math.cos(t), h * math.sin(t)
            pts.append(self.p(g + (x * c - y * s) * kg, a + (x * s + y * c) * ka, folga))
        if meio or max(w / (rx + rz) * 2, h / ry) > .5:  # um oval grande acompanha a curva: o miolo sobe até a casca
            alto = self.p(g, a, folga + meio)
            self.k.faces(label, cor, [[pts[i], pts[(i + 1) % n], alto] for i in range(n)], mat)
        else:
            self.k.faces(label, cor, [pts], mat)

    def mascara(self, cor=TINTA, a=8.0, h=17.0, ate=100, label="Mascara", folga=1.035, no=True, n=8):
        """A máscara de ladrão: uma faixa mais larga em volta dos olhos e fina no nariz, e as duas pontas do nó de um lado."""
        gs = [-ate + 2 * ate * i / n for i in range(n + 1)]
        meia = lambda g: h * (.62 + .38 * math.sin(math.pi * min(1.0, abs(g) / 52))) * (1 if abs(g) < 60 else .62 + .38 * (ate - abs(g)) / max(1, ate - 60))  # noqa: E731
        self.fita(label, cor, gs, lambda g: a - meia(g), lambda g: a + meia(g), folga)
        if no:
            x, y, z = self.p(ate - 4, a, folga)
            t = max(self.r) * .55
            self.k.faces(label, cor, [[(x, y + t * .16, z), (x + t * .15, y - t * .1, z - t * .1), (x + t, y + t * .35, z - t * .3), (x + t * .9, y + t * .75, z - t * .25)],
                                      [(x, y + t * .1, z), (x + t * .1, y - t * .16, z - t * .05), (x + t * .62, y - t * .75, z - t * .2), (x + t * .95, y - t * .42, z - t * .3)]])
            self.k.faces(label, cor, [[(x + t * .9, y + t * .75, z - t * .25), (x + t, y + t * .35, z - t * .3), (x + t * .15, y - t * .1, z - t * .1), (x, y + t * .16, z)],
                                      [(x + t * .95, y - t * .42, z - t * .3), (x + t * .62, y - t * .75, z - t * .2), (x + t * .1, y - t * .16, z - t * .05), (x, y + t * .1, z)]])

    def olhos(self, g=23.0, a=8.0, r=.24, olha=(0.0, 0.0), pupila=.5, humor="", palpebra=None, folga=1.05, n=10, alto=1.12, label="Olho", brilho=True, so=(-1, 1)):
        """Dois olhos: o branco, a pupila (olha = para onde, em partes do olho) e o brilho. humor: "bravo", "sono", "triste" ou "" (arregalado); a
        pálpebra é da cor `palpebra`."""
        kg, ka = math.degrees(1 / self.r[0]), math.degrees(1 / self.r[1])
        for s in so:
            cg = s * g
            self.disco(label, OLHO, cg, a, r, r * alto, folga, n)
            dx, dy = olha[0] * r * (1 - pupila * .6), olha[1] * r * alto * (1 - pupila * .6)
            self.disco("Mascara", TINTA, cg + dx * kg, a + dy * ka, r * pupila, r * pupila * 1.12, folga + .012, max(7, n - 2))
            if brilho:
                self.disco(label, OLHO, cg + (dx - r * pupila * .3) * kg, a + (dy + r * pupila * .42) * ka, r * pupila * .28, r * pupila * .28, folga + .024, 5)
            if humor:
                corte = {"bravo": (.05, .62), "sono": (.12, .12), "triste": (.62, .05)}[humor]  # a altura da pálpebra do lado do nariz e do lado de fora
                pts = []
                for i in range(7):
                    t = math.pi * i / 6
                    pts.append((1.12 * math.cos(t), 1.14 * math.sin(t)))
                den, fora = corte
                linha = [(-1.12, den if s > 0 else fora), (1.12, fora if s > 0 else den)]
                cont = [(x, max(y, linha[0][1] + (linha[1][1] - linha[0][1]) * (x + 1.12) / 2.24)) for x, y in pts] + [linha[0], linha[1]]
                cont = [q for i, q in enumerate(cont) if math.dist(q, cont[i - 1]) > 1e-3]
                vs = [self.p(cg + x * r * kg, a + y * r * alto * ka, folga + .08) for x, y in cont]
                self.k.faces("Pele", palpebra or TINTA, [vs])


def pata(k, label, cor, r=.4, dedos=4, y=None, z=None):
    """A pegada: a almofada e os dedos. y: deitada no chão, a ponta para +z; z: em pé, pintada numa parede que olha para +z, a ponta para cima."""
    pinta = (lambda o: k.flat(label, cor, o, y=y)) if y is not None else (lambda o: k.decal(label, cor, o, z=z or 0.0))
    pinta([(-.62 * r, -.42 * r), (-.3 * r, -.66 * r), (.3 * r, -.66 * r), (.62 * r, -.42 * r), (.5 * r, .1 * r), (0, .34 * r), (-.5 * r, .1 * r)])
    for i in range(dedos):
        t = (i - (dedos - 1) / 2) / max(1, (dedos - 1) / 2)
        cx, cy = t * .78 * r, (.86 - .34 * t * t) * r
        pinta([(cx - .13 * r, cy - .24 * r), (cx + .13 * r, cy - .24 * r), (cx + .19 * r, cy + .08 * r), (cx, cy + .3 * r), (cx - .19 * r, cy + .08 * r)])


# ------------------------------------------------------------------------------------------------- formas soltas
def bolhas(k, label, cor, lista, seg=7, rings=4, mat=""):
    """Espuma, nuvem ou fumaça: bolas que se encostam, [(x, y, z, raio)...]; o que fica dentro da vizinha sai sozinho no lighten."""
    for i, (x, y, z, r) in enumerate(lista):
        k.ball(label, cor, r, pos=(x, y, z), rot=(0, 37 * i, 0), seg=seg, rings=rings, mat=mat)


def monte(u0, u1, z, r, n, seed=0, y=0.0, treme=.3):
    """Uma fileira de bolas para o bolhas(), de u0 a u1."""
    rng = random.Random(seed)
    return [(u0 + (u1 - u0) * (i + .5) / n + rng.uniform(-treme, treme) * r, y + rng.uniform(-treme, treme) * r, z + rng.uniform(-treme, treme) * r * .5, r * rng.uniform(.8, 1.2))
            for i in range(n)]


def pingos(u0, u1, n, desce, seed=0, y=0.0, base=.18, passos=2):
    """O contorno (x, y) do que escorre de uma beirada em y: entre dois pingos a linha sobe; cada pingo é uma língua de ponta redonda."""
    rng = random.Random(seed)
    larg = (u1 - u0) / n
    pts = [(u1, y), (u0, y)]
    for i in range(n):
        c, w, d = u0 + larg * (i + .5), larg * rng.uniform(.26, .36), desce * rng.uniform(.45, 1.0)
        pts.append((c - larg * .5 + .02, y - base * rng.uniform(.6, 1.2)))
        pts.append((c - w, y - base - d * .35))
        for j in range(passos + 1):
            t = math.pi + math.pi * j / passos
            pts.append((c + w * math.cos(t), y - base - d + w + w * math.sin(t)))
        pts.append((c + w, y - base - d * .35))
    pts.append((u1 - .02, y - base))
    return pts


def lombadas(u0, u1, n, alto, seed=0, y=0.0, passos=3, vale=.25, fecha=0.0):
    """O contorno (x, y) de uma poça que subiu na parede: n lombadas redondas de alturas diferentes; entre duas o vale fica a `vale` da altura.
    fecha: a altura das duas pontas (0 = morre no chão)."""
    rng = random.Random(seed)
    larg = [rng.uniform(.7, 1.3) for _ in range(n)]
    k = (u1 - u0) / sum(larg)
    pts, u = [(u0, y)], u0
    for i, l in enumerate(larg):
        w = l * k
        h = alto * rng.uniform(.55, 1.0) * (1 if 0 < i < n - 1 else .7)
        base = vale * alto
        for j in range(passos + 1):
            t = math.pi * (1 - j / passos)
            v = base + (h - base) * math.sin(t) ** .8 if 0 < j < passos else base
            if (i == 0 and j == 0) or (i == n - 1 and j == passos):
                v = fecha
            if j or i == 0:
                pts.append((u + w * (1 - math.cos(math.pi * j / passos)) / 2, y + v))
        u += w
    pts.append((u1, y))
    fora = [pts[0]]
    for q in pts[1:]:
        if math.dist(q, fora[-1]) > 1e-3:
            fora.append(q)
    return fora


def osso(comp, r, no=None, passos=4):
    """O contorno de um osso deitado, de comprimento `comp` (de ponta a ponta) e meia grossura r; no: o raio de cada uma das quatro bolas."""
    no = no or r * 1.25
    c, v = comp / 2 - no, no * .82
    a0 = -180 - math.degrees(math.asin(max(-.95, min(.95, (v - r) / no))))  # onde a haste encontra a bola de baixo
    pts = []
    for s in (1, -1):  # a ponta da direita, de baixo para cima; depois a da esquerda, de cima para baixo
        for t in (-1, 1):
            i0, i1 = (a0, 50) if t < 0 else (-50, -a0)
            pts += [(s * (c + no * math.cos(math.radians(i0 + (i1 - i0) * i / passos))), s * (t * v + no * math.sin(math.radians(i0 + (i1 - i0) * i / passos)))) for i in range(passos + 1)]
    return pts


def osso3d(k, label, cor, a, b, r, no=None, seg=8, rings=5, mat="", pontas=(1, 1)):
    """Um osso de verdade entre dois pontos: a haste e duas bolas em cada ponta."""
    no = no or r * 1.5
    A, B = Vector(a), Vector(b)
    d = (B - A).normalized()
    lado = d.cross(Vector((0, 0, 1)))
    lado = (lado if lado.length > .1 else d.cross(Vector((1, 0, 0)))).normalized()
    k.tube(label, cor, [tuple(A), tuple(A.lerp(B, .5)), tuple(B)], [r * 1.1, r * .86, r * 1.1], seg=seg, caps=1, mat=mat)
    for ponta, faz in zip((A, B), pontas):
        for s in (-1, 1) if faz else ():
            k.ball(label, cor, no, pos=tuple(ponta + lado * s * no * .74), seg=seg, rings=rings, mat=mat)


def faisca(k, label, cor, pos, tam=.3):
    """A estrelinha acesa dos épicos: dois losangos finos cruzados."""
    for giro, t in ((0, tam), (90, tam * .75)):
        k.lathe(label, cor, [(0, -t), (tam * .2, 0), (0, t)], pos=pos, rot=(0, 0, giro), seg=4, mat=NEON)


def garrafa(k, label, cor, r, h, tampa, cor_tampa, rotulo=None, seg=8, bico=False, arco=None):
    """Um frasco redondo de ombro: o corpo, a tampa e a faixa do rótulo (rotulo: a cor dela)."""
    a = arco or dict(a0=-20.0, a1=200.0)
    roda(k, label, cor, [(r * .94, 0.0), (r, r * .2), (r, h * .7), (r * .42, h * .84)], seg, **a)
    roda(k, tampa, cor_tampa, [(r * .44, h * .82), (r * .46, h), (0.0, h * 1.02)], seg, **a)
    if rotulo:
        roda(k, rotulo[0], rotulo[1], [(r * 1.03, h * .2), (r * 1.03, h * .52)], seg, **a)
    if bico:
        k.tube(tampa, cor_tampa, [(0, h, 0), (0, h * 1.14, 0), (0, h * 1.14, r * .9)], r * .16, seg=4)


def espuma_de_parede(w, label, cor, lista, seg=6):
    """Montes de espuma (ou de areia, de palha) encostados numa parede, sem furar a parede nem o piso: [(u, raio, altura, quanto sai)...]."""
    for u, r, alto, sai in lista:
        roda(w.at((u, 0, 0)), label, cor, [(r, 0), (r * .94, alto * .42), (r * .62, alto * .82), (0, alto)], seg, a0=0, a1=180, sz=sai / r)


# ------------------------------------------------------------------------------------------------- a casca da sala
def quatro(k, cor, base, topo=H, label="Reboco", z=.04, lados=("dir", "esq", "fundo")):
    """O pano liso das paredes, de `base` até o teto."""
    for lado in lados:
        a, b = {"dir": (-Z1, -Z0), "esq": (Z0, Z1), "fundo": (-X, X)}[lado]
        parede(k, lado).faces(label, cor, [[(a, base, z), (b, base, z), (b, topo, z), (a, topo, z)]])


def frente_dentro(k, parede_cor, moldura, soleira=None, nomes=("Reboco", "Moldura"), z=.34, rodape=None, mat=""):
    """O lado de dentro da parede da rua: o pano em volta dos vãos, a moldura gorda das vitrines e da porta e o peitoril."""
    f = parede(k, "frente")
    pano, mold = nomes

    def tabua(x, y0, y1, w, fundo):
        p = [(x - w / 2, 0.0), (x - w / 2, fundo - .1), (x - w / 2 + .1, fundo), (x + w / 2 - .1, fundo), (x + w / 2, fundo - .1), (x + w / 2, 0.0)]
        f.faces(mold, moldura, [[(xa, y0, za), (xb, y0, zb), (xb, y1, zb), (xa, y1, za)] for (xa, za), (xb, zb) in zip(p, p[1:])], mat)

    for a, b in ((-X, -5.45), (5.45, X)):
        s = 1 if a > 0 else -1
        f.faces(pano, parede_cor, [[(a, 0.0, .04), (b, 0.0, .04), (b, 2.6, .04), (a, 2.6, .04)]])
        if rodape:
            faixa(f, *rodape, a, b, [(0.0, .24), (.4, .24), (.55, .06)])
        faixa(f, mold, soleira or moldura, a, b, [(2.42, .05), (2.48, .5), (2.6, .62), (2.86, .62), (2.98, .5), (2.98, 0.0)], mat)
        f.faces(pano, parede_cor, [[(p, 2.98, .04), (q, 2.98, .04), (q, 10.2, .04), (p, 10.2, .04)] for p, q in (sorted((s * 5.45, s * 6.6)), sorted((s * 16.4, s * X)))])
        tabua(s * 6.5, 2.95, 10.0, .5, z)
        tabua(s * 16.5, 2.95, 10.0, .5, z)
        tabua(s * 5.25, 0.0, 10.0, .5, z + .06)
    faixa(f, mold, moldura, -X, X, [(9.92, 0.0), (9.92, z - .02), (10.02, z + .08), (10.4, z + .08), (10.5, z - .02), (10.5, 0.0)], mat)
    f.faces(pano, parede_cor, [[(-X, 10.4, .04), (X, 10.4, .04), (X, H, .04), (-X, H, .04)]])


def chao(k, cor, label="Piso", y=.03):
    k.faces(label, cor, [[(-X, y, Z0 - .4), (X, y, Z0 - .4), (X, y, Z1), (-X, y, Z1)][::-1]])


def forro(k, cor, label="Forro", y=H - .04):
    k.faces(label, cor, [[(-X, y, Z0), (X, y, Z0), (X, y, Z1), (-X, y, Z1)]])


def livre(x, z, r, blocos=(), balcao=True):
    """Se um ladrilho (meio e raio) aparece: falso quando está debaixo do balcão, de um pedestal ou de um dos blocos (x0, x1, z0, z1)."""
    if balcao and abs(x) + r < 4.4 and abs(z - BALCAO_D) + r < 1.6:
        return False
    if any(a + r < x < b - r and c + r < z < d - r for a, b, c, d in blocos):
        return False
    return not any(math.hypot(x - px, z - pz) + r < 1.75 for px, pz in ((-10.5, 9.5), (10.5, 9.5), (0, 20.5)))


def xadrez(k, label, cor, passo, box, y=.06, blocos=(), canto=0.0, folga=.05, par=0, filtro=None):
    """Ladrilhos alternados de lado `passo` numa caixa (x0, x1, z0, z1)."""
    x0, x1, z0, z1 = box
    nx, nz = max(1, round((x1 - x0) / passo)), max(1, round((z1 - z0) / passo))
    a, b = (x1 - x0) / nx, (z1 - z0) / nz
    for i in range(nx):
        for j in range(nz):
            x, z = x0 + (i + .5) * a, z0 + (j + .5) * b
            if (i + j) % 2 == par and livre(x, z, max(a, b) * .7, blocos) and (filtro is None or filtro(x, z)):
                r = rect(a - 2 * folga, b - 2 * folga, x, z)
                k.flat(label, cor, soft(r, canto, 1) if canto else r, y=y)


def malha(k, label, cor, f, us, vs, mat="", vira=False):
    """Uma superfície por função: f(u, v) -> ponto, com u crescendo para a direita e v para cima de quem olha de fora."""
    loops = [[f(a, c), f(b, c), f(b, d), f(a, d)] for a, b in zip(us, us[1:]) for c, d in zip(vs, vs[1:])]
    k.faces(label, cor, [q[::-1] for q in loops] if vira else loops, mat)


def passo(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def pegada(k, label, cor, r=.42, y=0.0):
    """A pegada pintada, a mais barata (12 triângulos), deitada em y e com os dedos para +z: para as trilhas."""
    k.flat(label, cor, [(-.6 * r, -.5 * r), (0, -.72 * r), (.6 * r, -.5 * r), (.46 * r, .16 * r), (-.46 * r, .16 * r)], y=y)
    for t in (-1, 0, 1):
        cx, cy = t * .6 * r, (.78 - .26 * abs(t)) * r
        k.flat(label, cor, [(cx - .2 * r, cy - .16 * r), (cx + .2 * r, cy - .16 * r), (cx + .13 * r, cy + .26 * r), (cx - .13 * r, cy + .26 * r)], y=y)


def pata_gorda(k, label, cor, r=.5, fundo=.16, seg=6):
    """A pegada em relevo, de pé, olhando para +z: a almofada e os quatro dedos estufados."""
    k.slab(label, cor, [(-.62 * r, -.42 * r), (-.3 * r, -.66 * r), (.3 * r, -.66 * r), (.62 * r, -.42 * r), (.46 * r, .12 * r), (0, .32 * r), (-.46 * r, .12 * r)],
           fundo, pos=(0, 0, fundo / 2), r=fundo * .4)
    for i in range(4):
        t = (i - 1.5) / 1.5
        k.dome(label, cor, .24 * r, fundo * 1.1, pos=(t * .78 * r, (.86 - .34 * t * t) * r, 0), rot=(90, 0, 0), scale=(1, 1, 1.35), seg=seg, rings=1)
