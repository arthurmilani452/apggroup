"""Os letreiros do telhado das cinco lojas grandes: cada um se reconhece pela forma, sem ler, e em cada um um bicho mascarado está roubando
alguma coisa (na Avenida até os bichos roubam):
  LetreiroPastelaria    o pastel de feira gigante mordido e o pombo puxando o queijo (o pombo puxa e solta: Sway);
  LetreiroQuiosque      a prancha mordida e o tubarão que nada na palha com o guarda-sol da praia (balança: Sway).

O nome é de letra 3D, uma malha por idioma (NomePt_ e NomeEn_, veja o Letras3D.py): a tela de cada pessoa mostra a do idioma dela.
Lampada_ (Neon) é o que pisca (Blink da âncora) e as peças que se mexem são rótulos com spin (Pivot_ e Axis_ da âncora, shops.SIGN_MOVES).

Coordenadas daqui: (u, v, w), o quadro de quem lê da rua: u para a direita, v para cima (0 no telhado da loja) e w para a rua (0 na linha da
âncora, 3 studs para dentro da fachada). `Frente` leva para o frame do modelo (a frente em -Z). Em studs de verdade: a âncora é na escala 1.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import Letras3D as L3  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402

LETREIRO_TRIS = 12000
VISTA = (0.25, 0.1, -1.0)
NEON = "Neon"
METAL = "Metal"

BRANCO = lp.rgb(250, 250, 247)
CREME = lp.rgb(255, 244, 214)
PRETO = lp.rgb(28, 28, 36)
VERMELHO = lp.rgb(214, 40, 38)
LUZ = lp.rgb(255, 232, 160)


# ------------------------------------------------------------------------------------------------- o quadro de quem lê
class Frente:
    """Um lp.Model desenhado em (u, v, w): direita de quem lê, para cima, para a rua."""

    def __init__(self, nome):
        self.m = lp.Model(nome, limit=LETREIRO_TRIS, view=VISTA, sharp=lp.ORGANIC_ANGLE)
        self.base = L3.OLHA_Z

    def __call__(self, rotulo, cor, forma, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, material="", **kw):
        self.m.add(rotulo, cor, forma, self.base @ lp.place(pos, rot, scale), material, **kw)

    def aberta(self, rotulo, cor, forma, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, material="", **kw):
        """Uma forma que já nasce virada para fora (aberta atrás, ou com as costas dela)."""
        L3.junta(self.m, rotulo, cor, forma, self.base @ lp.place(pos, rot, scale), material, **kw)

    def mexe(self, rotulo, ponto, eixo=(0, 0, 1)):
        """O rótulo gira ou balança em volta do ponto e do eixo dados em (u, v, w)."""
        self.m.spin(rotulo, tuple(self.base @ Vector(ponto)), tuple(self.base.to_3x3().normalized() @ Vector(eixo)))

    def no(self, pos, rot=(0, 0, 0), scale=None):
        """with k.no(pos, rot, scale): o que se desenha dentro fica nesse quadro."""
        return _Quadro(self, lp.place(pos, rot, scale))

    def nome(self, textos, desenha):
        L3.idiomas(self.m, "Nome", textos, desenha)


class _Quadro:
    def __init__(self, k, matriz):
        self.k, self.matriz = k, matriz

    def __enter__(self):
        self.antes = self.k.base
        self.k.base = self.k.base @ self.matriz
        return self.k

    def __exit__(self, *_):
        self.k.base = self.antes


# ------------------------------------------------------------------------------------------------- formas por campo (dentro é positivo)
def meia_lua(a, b, v0=0.0, dobra=1.0):
    """Meia elipse em pé, deitada em v0: a distância até a beirada, mais ou menos em studs."""
    def f(u, v):
        r = np.sqrt((u / a) ** 2 + (np.maximum(v - v0, 0) / b) ** 2)
        x, y = np.clip((1 - r) * min(a, b), -18, 18), np.clip(v - v0, -18, 18)
        return -np.log(np.exp(-x / dobra) + np.exp(-y / dobra)) * dobra
    return f


def mordida(circulos):
    """Fora das dentadas [(u, v, raio)...] é positivo."""
    def g(u, v):
        return np.min([np.sqrt((u - a) ** 2 + (v - b) ** 2) - r for a, b, r in circulos], axis=0)
    return g


def leque(penas):
    """Uma asa: penas [(giro em graus, comprimento, raio)...] saindo do ombro (0, 0), cada uma mais larga na ponta."""
    def f(u, v):
        tudo = []
        for giro, comp, r in penas:
            c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
            t = np.clip((u * c + v * s) / comp, 0, 1)
            tudo.append(r * (0.75 + 0.25 * t) - np.hypot(u - t * comp * c, v - t * comp * s))
        return np.max(tudo, axis=0)
    return f


def contornos(f, caixa, nivel=0.0, passo=0.25, tol=0.05):
    """Os laços onde f(u, v) = nivel: [[fora, furo...]...]."""
    u0, u1, v0, v1 = caixa
    us, vs = np.meshgrid(np.arange(u0, u1 + passo, passo), np.arange(v0, v1 + passo, passo))
    a = np.pad(f(us, vs) - nivel, 1, constant_values=-1.0)
    voltas = [[(u0 + (x - 1) * passo, v0 + (y - 1) * passo) for x, y in q] for q in L3._curvas_de_nivel(a, 0.0) if len(q) > 6]
    return L3.grupos([L3.enxuga(q, tol) for q in voltas])


def shape_relevo(bm, dentro, altura, caixa, curvas=(), base=0.0, cara=True, parede=True, passo=0.25, tol=0.05):
    """Um relevo visto de frente: a região dentro(u, v) > 0 subida até altura(u, v), com a parede da beirada descendo até `base`. curvas:
    [(campo, nível)...], as linhas por onde a malha tem de passar (as dobras do relevo). cara, parede: só um dos dois (cores diferentes)."""
    pts, lig = [], []
    for campo, nivel in ((dentro, 0.0), *curvas):
        for parte in contornos(campo, caixa, nivel, passo, tol):
            for q in parte:
                n = len(pts)
                pts.extend(Vector(p) for p in q)
                lig.extend((n + i, n + (i + 1) % len(q)) for i in range(len(q)))
    vs, _, faces, _, _, _ = delaunay_2d_cdt(pts, lig, [], 0, 1e-4)
    us, ws = np.array([p.x for p in vs]), np.array([p.y for p in vs])
    alto = altura(us, ws)
    ok = dentro(np.array([sum(us[i] for i in f) / 3 for f in faces]), np.array([sum(ws[i] for i in f) / 3 for f in faces])) > 0
    topo, lados = {}, {}
    for f, vale in zip(faces, ok):
        if not vale:
            continue
        a, b, c = f
        f = (a, b, c) if (us[b] - us[a]) * (ws[c] - ws[a]) - (us[c] - us[a]) * (ws[b] - ws[a]) > 0 else (a, c, b)
        if cara:
            for i in f:
                if i not in topo:
                    topo[i] = bm.verts.new((us[i], ws[i], alto[i]))
            bm.faces.new([topo[i] for i in f])
        for i, j in zip(f, f[1:] + f[:1]):
            if (j, i) in lados:
                del lados[(j, i)]
            else:
                lados[(i, j)] = True
    if parede:
        borda = {}
        for i, j in lados:
            if max(alto[i], alto[j]) - base < 0.05:
                continue
            for q in (i, j):
                if q not in borda:
                    borda[q] = (bm.verts.new((us[q], ws[q], alto[q])), bm.verts.new((us[q], ws[q], base)))
            bm.faces.new((borda[i][0], borda[i][1], borda[j][1], borda[j][0]))


def shape_placa(bm, partes, w0, w1, bisel=0.0, almofada=0, costas=True):
    """Uma chapa de contornos [[fora, furo...]...], de w0 (as costas) a w1 (a cara), com a beirada chanfrada ou redonda."""
    for parte in partes:
        L3.shape_chapa(bm, parte, w0, w1, L3._cabe(parte, bisel) if bisel else 0.0, almofada, viva=not almofada, costas=costas)


# ------------------------------------------------------------------------------------------------- peças que se repetem
def lampadas(k, pontos, raio=0.6, cor=LUZ, rotulo="Lampada", segments=6, rings=2):
    """As lâmpadas que piscam: meias bolas acesas olhando para a rua."""
    for u, v, w in pontos:
        k(rotulo, cor, lp.shape_dome, (u, v, w), (90, 0, 0), radius=raio, height=raio * 0.9, segments=segments, rings=rings, material=NEON)


def mascara(k, rotulo, centro, raio, altura, olhos, lado=(1.0, 1.0, 1.0), no=None, pupila=0.45):
    """A máscara de ladrão numa cabeça redonda: a faixa preta em volta, os olhos por cima e o nó com duas pontas. olhos: [(u, v, w, raio,
    giro em volta do v)...]; no: (u, v, w, tamanho, giro)."""
    k(rotulo, PRETO, lp.shape_lathe, centro, (0, 0, 0), lado, segments=14, profile=[(raio * 0.97, -altura / 2), (raio * 1.06, -altura / 4),
                                                                                   (raio * 1.06, altura / 4), (raio * 0.97, altura / 2)])
    for ou, ov, ow, r, giro in olhos:
        with k.no((ou, ov, ow), (0, giro, 0)):
            k(rotulo, BRANCO, lp.shape_dome, (0, 0, 0), (90, 0, 0), radius=r, height=r * 0.55, segments=10, rings=2)
            k(rotulo, PRETO, lp.shape_dome, (r * 0.12, r * -0.05, r * 0.42), (90, 0, 0), radius=r * pupila, height=r * 0.25, segments=8, rings=2)
    if no:
        nu, nv, nw, s, volta = no
        k(rotulo, PRETO, lp.shape_sphere, (nu, nv, nw), radius=0.42 * s, segments=6, rings=4)
        for giro in (-26, 20):
            with k.no((nu, nv, nw), (0, volta, giro)):
                k(rotulo, PRETO, lp.shape_prism, outline=[(0, -0.18 * s), (2.3 * s, -0.5 * s), (1.9 * s, 0.05 * s), (2.3 * s, 0.62 * s), (0, 0.18 * s)],
                  depth=0.22 * s, plane="XY")


def fumaca(k, u, v, w, alto, cor=BRANCO, giro=0.0, raio=0.62):
    """Um fio de fumaça em S, de desenho."""
    pts = [(math.sin(i / 7 * math.pi * 2) * alto * 0.13, i / 7 * alto, 0) for i in range(8)]
    with k.no((u, v, w), (0, 0, giro)):
        k("Fumaca", cor, lp.shape_tube, points=pts, radius=[raio * r for r in (0.35, 0.8, 1.0, 0.95, 0.85, 0.7, 0.5, 0.25)], segments=6, cap_rings=1)


def duas_linhas(k, rotulo, linhas, fonte, w, cor, borda, sombra, fundo=0.75, bisel=0.2, lado=None, escorre=(0.0, 0.0), fura=True):
    """O nome em linhas [(texto, altura, (u, v), largura máxima, arco)...] com uma borda só em volta de tudo. borda: (cor, quanto engorda,
    grossura); sombra: (cor, du, dv), pintada na placa. w: a face em que o nome encosta."""
    letras = []
    for texto, alt, pos, largura, arco in linhas:
        letras += L3.escreve(texto, fonte, alt, pos, largura, tol=0.02, arco=arco)
    lugar = k.base @ lp.place((0, 0, w))
    for parte in L3.mancha(L3.lacos(letras), borda[1], (sombra[1], sombra[2]), tol=0.06):
        L3.junta(k.m, rotulo, sombra[0], L3.shape_chapa, lugar, "", parte=parte if fura else parte[:1], w0=0.04, w1=0.04)
    L3.contorno(k.m, rotulo, letras, borda[1], borda[0], 0.0, 0.06 + borda[2], lugar, tol=0.06, fura=fura)
    L3.corpo(k.m, rotulo, letras, cor, 0.06 + borda[2], fundo, bisel, lado=lado, escorre=escorre, lugar=lugar)


# ------------------------------------------------------------------------------------------------- Pastel & Cia
MASSA = lp.rgb(248, 176, 88)  # a massa frita
MASSA2 = lp.rgb(212, 120, 44)  # a beirada, mais torrada
MIOLO = lp.rgb(255, 238, 196)  # a massa por dentro, na dentada
QUEIJO = lp.rgb(255, 222, 118)


def pastelaria():
    k = Frente("LetreiroPastelaria")
    a, b, v0 = 28.5, 23.5, 1.4
    caixa = (-31, 31, -1, 27)
    # as dentadas, em cima à direita
    dentes = [(26.4, 17.2, 7.6)] + [(26.4 + 7.4 * math.cos(math.radians(g)), 17.2 + 7.4 * math.sin(math.radians(g)), 2.75) for g in (142, 181, 220, 259, 298)]
    inteiro, morde = meia_lua(a, b, v0, 0.8), mordida(dentes)
    corpo = meia_lua(a - 3.4, b - 3.4, v0 + 0.1, 0.9)

    def beirada(u, v):  # a borda franzida: ondinhas só na curva
        t = np.arctan2(np.maximum(v - v0, 0), u)
        return np.minimum(inteiro(u, v) + 0.42 * np.cos(t * 34) * np.clip((v - v0) / 3, 0, 1), morde(u, v) - 0.2)

    def estufa(u, v):  # a massa estufada: sobe rápido na beirada e fica reta no meio, onde vai o nome
        return np.interp(corpo(u, v), [0, 0.7, 1.7, 3.2], [0.9, 2.5, 3.6, 4.1])

    def massa(u, v):
        return np.minimum(corpo(u, v), morde(u, v) - 1.5)

    # a borda da frente e das costas, com as marcas do garfo e as lâmpadas no meio delas
    k.aberta("Borda", MASSA2, shape_placa, partes=contornos(beirada, caixa, 0, 0.2, 0.09), w0=-1.0, w1=1.1, bisel=0.4, costas=True)
    n = 34
    for i in range(1, n):
        t = math.pi * i / n
        u, v = (a - 1.75) * math.cos(t), v0 + (b - 1.75) * math.sin(t)
        if min(math.hypot(u - x, v - y) - r for x, y, r in dentes) < 0.7 or v < v0 + 1.2:
            continue
        giro = math.degrees(math.atan2(math.sin(t) / b, math.cos(t) / a))
        if i % 2:
            k("Borda", MASSA, lp.shape_box, (u, v, 1.15), (0, 0, giro), size=(2.5, 0.5, 0.5))
        else:
            lampadas(k, [(u, v, 1.0)], 0.68)
    # a massa: a frente estufada, a parede clara da dentada e as costas mais simples
    dobras = [(corpo, 0.7), (corpo, 1.7), (corpo, 3.2)]
    k.aberta("Massa", MASSA, shape_relevo, dentro=massa, altura=estufa, caixa=caixa, curvas=dobras, parede=False, passo=0.3, tol=0.07)
    k.aberta("Miolo", MIOLO, shape_relevo, dentro=massa, altura=estufa, caixa=caixa, curvas=dobras, base=0.8, cara=False, passo=0.3, tol=0.07)
    with k.no((0, 0, 0), (0, 180, 0)):
        k.aberta("Massa", MASSA, shape_relevo, dentro=lambda u, v: massa(-u, v), altura=lambda u, v: np.interp(corpo(u, v), [0, 1.2], [0.9, 3.0]),
                 caixa=caixa, curvas=[(corpo, 1.2)], base=0.8, passo=0.4, tol=0.12)
    # as bolhas da fritura
    for u, v, r in ((-21.5, 6.4, 1.5), (-18.6, 10.6, 1.0), (-13.5, 17.6, 1.35), (17.6, 5.4, 1.15), (16.4, 9.2, 0.75), (2.4, 21.2, 0.9), (-22.6, 9.9, 0.7)):
        k("Bolha", lp.rgb(255, 204, 110), lp.shape_dome, (u, v, float(estufa(np.array(u), np.array(v))) - 0.12), (90, 0, 0), radius=r, height=r * 0.42,
          segments=10, rings=2)

    # o queijo aparecendo na dentada, com as pontas que escorrem
    def queijo(u, v):
        return np.min([inteiro(u, v) - 2.6, morde(u, v) + 1.4 + 0.5 * np.sin(u * 1.3 - v * 1.1), 4.2 - morde(u, v)], axis=0)

    k.aberta("Queijo", QUEIJO, shape_relevo, dentro=queijo, altura=lambda u, v: np.interp(queijo(u, v), [0, 0.5, 1.3], [1.2, 2.3, 2.8]), caixa=caixa,
             curvas=[(queijo, 0.5), (queijo, 1.3)], base=1.0, passo=0.25, tol=0.06)
    for u, v, alto in ((17.4, 15.4, 3.2), (20.2, 10.8, 3.6), (24.6, 8.8, 2.4)):
        k("Queijo", QUEIJO, lp.shape_tube, points=[(u, v, 2.0), (u + 0.1, v - alto * 0.6, 2.3), (u, v - alto, 2.2)], radius=[0.62, 0.42, 0.6], segments=6)
    # a fumacinha de recém-frito
    fumaca(k, -13.0, 23.6, 0.4, 8.0, giro=8, raio=0.95)
    fumaca(k, -7.0, 25.6, 0.0, 6.2, giro=-6, raio=0.8)
    # o pé vermelho, atrás da platibanda
    k("Pe", VERMELHO, lp.shape_box, (0, 0.5, 0), size=(47, 2.4, 4.4), bevel=0.6)
    k("Pe", CREME, lp.shape_box, (0, 1.75, 0), size=(43, 0.5, 4.9), bevel=0.2)

    def escreve(rotulo, texto):
        duas_linhas(k, rotulo, [(texto[0], 6.5, (-3.6, 11.9), 33, 4.3), (texto[1], 5.6, (-3.2, 7.4), 24, 0)], "TitanOne-Regular", 4.1, VERMELHO,
                    (CREME, 0.62, 0.4), (lp.rgb(150, 72, 20), 0.75, -0.7))

    k.nome({"Pt": ("PASTEL", "& CIA"), "En": ("PASTRY", "& CO.")}, escreve)

    # o pombo mascarado, puxando o queijo: gira em volta da dentada
    k.mexe("Pombo", (20.0, 14.6, 2.4))
    fim = (27.6, 25.2, 3.0)
    for ini, cai, r in (((17.6, 18.8, 2.4), 1.2, 0.62), ((18.4, 14.0, 2.8), 1.6, 0.55), ((22.2, 10.4, 2.4), 1.4, 0.5)):
        pts = [tuple(p + (q - p) * t - cai * 4 * t * (1 - t) * e for p, q, e in zip(ini, fim, (-0.1, 1, 0))) for t in (0, 0.18, 0.4, 0.65, 0.85, 1)]
        k("Pombo", QUEIJO, lp.shape_tube, points=pts, radius=[r * 1.7, r, r * 0.72, r * 0.7, r * 0.8, r], segments=6, cap_rings=1)
    with k.no(fim, (0, -14, 12), 1.3):
        pombo(k, "Pombo")
    k.m.pivot()
    return k.m


def pombo(k, r):
    """Um pombo de rua olhando para a esquerda, com a ponta do bico em (0, 0, 0), de asas abertas e máscara."""
    cinza, claro, escuro, pe = lp.rgb(162, 176, 206), lp.rgb(214, 222, 236), lp.rgb(92, 102, 138), lp.rgb(255, 118, 84)
    k(r, claro, lp.shape_sphere, (7.4, -1.6, 0), (0, 0, 12), (1.36, 1.0, 0.98), radius=2.9, segments=12, rings=8)
    k(r, lp.rgb(46, 150, 128), lp.shape_capsule, (4.3, 0.0, 0), (0, 0, 52), length=1.6, radius=1.85, radius2=1.5, segments=12, rings=3)
    k(r, cinza, lp.shape_sphere, (2.9, 1.3, 0), radius=1.8, segments=12, rings=8)
    k(r, lp.rgb(64, 60, 72), lp.shape_cylinder, (0.75, 0.42, 0), (0, 0, 112), length=1.9, radius=0.62, radius2=0.12, segments=8)
    k(r, BRANCO, lp.shape_sphere, (1.35, 1.0, 0), radius=0.5, scale=(1, 0.7, 1.1), segments=6, rings=4)
    mascara(k, r, (2.9, 1.62, 0), 1.8, 1.15, [(2.15, 1.72, 1.62, 0.8, -24), (2.15, 1.72, -1.62, 0.8, 204)], no=(4.75, 1.7, 0, 0.8, 0))
    for g in (-14, 0, 14):  # o rabo em leque
        with k.no((10.6, -1.1, 0), (0, g, 8)):
            k(r, escuro if g else cinza, lp.shape_prism, outline=[(0, -0.35), (3.6, -0.75), (4.2, 0), (3.6, 0.75), (0, 0.35)], depth=1.5, plane="XY")
    # as asas para cima: quatro penas em leque, as pontas mais escuras
    penas = [(97, 9.6, 1.3), (80, 9.0, 1.3), (62, 7.6, 1.25), (42, 5.6, 1.2)]
    asa = leque(penas)
    for lado in (1, -1):
        with k.no((6.6, 0.4, 1.9 * lado), (-22 * lado, 8 * lado, 0)):
            k.aberta(r, cinza, shape_placa, partes=contornos(asa, (-4, 9, -2, 12), 0, 0.25, 0.09), w0=-0.35, w1=0.35, bisel=0.22)
            k.aberta(r, escuro, shape_placa, partes=contornos(lambda u, v: np.minimum(asa(u, v) + 0.05, np.hypot(u, v) - 6.3), (-4, 9, -2, 12), 0, 0.25, 0.09), w0=-0.45, w1=0.45,
                     bisel=0.1)
    for w in (0.9, -0.9):  # os pés encolhidos
        k(r, pe, lp.shape_tube, points=[(6.6, -4.2, w), (6.2, -5.4, w), (5.3, -5.8, w)], radius=[0.32, 0.28, 0.26], segments=5, cap_rings=1)
        k(r, pe, lp.shape_tube, points=[(6.2, -5.4, w), (6.9, -6.1, w)], radius=[0.28, 0.2], segments=5, cap_rings=1)


# ------------------------------------------------------------------------------------------------- Quiosque Maré
AMARELO = lp.rgb(255, 204, 60)
CORAL = lp.rgb(255, 98, 78)
MAR = lp.rgb(8, 96, 116)
BAMBU = lp.rgb(206, 172, 92)


def quiosque():
    k = Frente("LetreiroQuiosque")
    meio, comp, alto = (-6.0, 15.2), 27.5, 8.6  # o meio da prancha, a meia largura e a meia altura
    dentes = [(26.6, 5.2, 4.2), (24.0, -0.4, 3.9), (26.9, -5.8, 4.3)]

    def meia(u):  # a meia altura da prancha em cada ponto: o bico à esquerda e a rabeta à direita
        t = np.clip(u / comp, -1, 1)
        return alto * np.where(t < 0.1, (1 - np.abs(np.minimum(t - 0.1, 0) / 1.1) ** 2.1) ** 0.92, (1 - (np.maximum(t - 0.1, 0) / 0.9) ** 3.2) ** 0.6)

    def prancha(u, v):
        return np.where(np.abs(u) > comp, comp - np.abs(u), np.minimum(meia(u) - np.abs(v), comp - np.abs(u))) * 0.9

    morde = mordida(dentes)
    caixa = (-30, 30, -11, 11)

    def corta(folga, dente):
        return lambda u, v: np.minimum(prancha(u, v) - folga, morde(u, v) - dente)

    with k.no((*meio, 0.4), (0, 0, 3.5)):
        # a espuma branca de dentro aparece na dentada; em volta, a borda coral; na frente, o amarelo
        k.aberta("Prancha", CORAL, shape_placa, partes=contornos(corta(0, 0.9), caixa, 0, 0.25, 0.07), w0=-1.0, w1=1.0, bisel=0.7, almofada=2)
        k.aberta("Espuma", BRANCO, shape_placa, partes=contornos(corta(0.9, 0.0), caixa, 0, 0.25, 0.06), w0=-0.5, w1=0.55, bisel=0.15, costas=True)
        k.aberta("Prancha", AMARELO, shape_placa, partes=contornos(corta(1.25, 1.6), caixa, 0, 0.25, 0.07), w0=0.9, w1=1.5, bisel=0.3, costas=False)
        for u, larg in ((-19.4, 1.3), (-16.9, 0.7)):  # os dois riscos de corrida, no bico
            h = float(meia(np.array(u))) - 1.7
            k("Prancha", CORAL, lp.shape_box, (u, 0, 1.55), size=(larg, 2 * h, 0.2))

        def escreve(rotulo, linhas):
            duas_linhas(k, rotulo, linhas, "Shrikhand-Regular", 1.5, BRANCO, (MAR, 0.62, 0.4), (lp.rgb(228, 152, 26), 0.7, -0.65))

        k.nome({"Pt": [("Quiosque", 5.6, (1.8, 3.4), 32, 0), ("MARÉ", 6.2, (1.8, -3.9), 26, 0)],
                "En": [("Tide", 5.6, (1.8, 3.4), 32, 0), ("KIOSK", 6.2, (1.8, -3.9), 28, 0)]}, escreve)
    for u in (-22, 10):  # os dois bambus que seguram a prancha
        k("Bambu", BAMBU, lp.shape_cylinder, (u, 9.5, -1.7), length=21, radius=0.95, segments=8)
        for v in (3.5, 8.5, 13.5, 18.5):
            k("Bambu", lp.rgb(168, 134, 62), lp.shape_cylinder, (u, v, -1.7), length=0.5, radius=1.12, segments=8)
        k("Bambu", lp.rgb(226, 206, 160), lp.shape_dome, (u, 20.0, -1.7), radius=0.95, height=0.5, segments=8, rings=1)
    # o varal de luzinhas embaixo da prancha
    pts = [(-30 + 47 * i / 14, 8.4 - 3.0 * abs(math.sin(i / 14 * math.pi * 3)) + i / 7, 2.2) for i in range(15)]
    k("Fio", PRETO, lp.shape_sweep, points=[(u, v + 0.45, w) for u, v, w in pts], radius=0.13, segments=4)
    cores = (LUZ, lp.rgb(255, 120, 90), lp.rgb(90, 226, 214), lp.rgb(255, 200, 61))
    for i, p in enumerate(pts):
        k("Lampada", cores[i % 4], lp.shape_sphere, p, radius=0.62, scale=(1, 1.15, 1), segments=6, rings=4, material=NEON)
    # o tubarão nadando na palha, com o guarda-sol da praia
    k.mexe("Tubarao", (31.0, 2.0, 2.0))
    with k.no((31.0, 1.0, 2.6), (0, -14, 0)):
        tubarao(k, "Tubarao")
    # a palha que espirra em volta dele
    for u, w, g, s in ((25.4, 5.6, 34, 1.0), (28.4, 7.6, 14, 1.2), (33.6, 7.8, -12, 1.15), (37.4, 5.8, -34, 1.0), (23.8, 2.4, 48, 0.8), (38.8, 2.6, -46, 0.85)):
        for j, d in enumerate((-13, 0, 13)):
            k("Palha", lp.rgb(248, 216, 146) if j % 2 else lp.rgb(204, 152, 76), lp.shape_cylinder, (u, 2.4, w), (12, 0, g + d), length=4.2 * s, radius=0.62,
              radius2=0.08, segments=5)
    k.m.pivot()
    return k.m


def tubarao(k, r):
    """O tubarão em pé, de frente, com a cabeça para fora da palha (v = 0), mordendo o cabo do guarda-sol aberto."""
    azul, barriga, boca = lp.rgb(84, 122, 158), lp.rgb(238, 244, 248), lp.rgb(150, 30, 44)
    # o corpo: um torpedo em pé que termina no focinho, um pouco inclinado para trás, e a barriga clara na frente
    perfil = [(0.0, -1.0), (4.9, -1.0), (5.2, 2.0), (5.0, 5.0), (4.4, 8.2), (3.3, 11.2), (1.9, 13.4), (0.7, 14.5), (0.0, 14.7)]
    k(r, azul, lp.shape_lathe, (0, 0, 0), (-6, 0, 0), (1, 1, 0.92), profile=perfil, segments=14)
    claro = [(0.0, -0.9), (4.0, -0.9), (4.35, 2.0), (4.1, 4.4), (3.3, 6.3), (0.0, 7.2)]
    k(r, barriga, lp.shape_lathe, (0, 0, 1.05), (-6, 0, 0), (1, 1, 0.92), profile=claro, segments=12)
    # a boca aberta com os dentes
    with k.no((0, 7.6, 3.95), (-16, 0, 0)):
        k(r, boca, lp.shape_sphere, radius=3.0, scale=(1, 0.62, 0.42), segments=12, rings=6)
        for i in range(7):
            u = -2.25 + i * 0.75
            h = math.sqrt(max(0.0, 1 - (u / 2.9) ** 2)) * 1.75
            for s in (1, -1):
                k(r, BRANCO, lp.shape_cylinder, (u, s * (h - 0.35), 1.05), (180 if s > 0 else 0, 0, 0), length=1.05, radius=0.42, radius2=0.03, segments=4)
    mascara(k, r, (0, 10.6, 0.35), 3.62, 1.9, [(-1.75, 10.7, 3.35, 1.15, -22), (1.75, 10.7, 3.35, 1.15, 22)], lado=(1, 1, 0.98), pupila=0.42)
    # a barbatana das costas e as dos lados, abertas
    with k.no((0, 6.0, -4.2)):
        k(r, azul, lp.shape_prism, outline=[(0.6, -2.6), (0.6, 2.8), (-3.0, 4.6), (-4.6, 4.7), (-3.0, 2.0), (-2.2, -2.0)], depth=0.9, plane="ZY", bevel=0.25)
    for s in (1, -1):
        with k.no((4.5 * s, 3.4, 0.6)):
            pts = [(0, -1.6), (2.4, -0.8), (4.2, 1.6), (4.6, 4.6), (2.6, 2.7), (0, 1.5)]
            k(r, azul, lp.shape_prism, outline=[(u * s, v) for u, v in pts][::s], depth=0.8, plane="XY", bevel=0.22)
    # o guarda-sol: o cabo na boca e a copa listrada em cima da cabeça
    with k.no((1.0, 7.6, 5.4), (4, 0, -17)):
        k(r, BRANCO, lp.shape_cylinder, (0, 5.0, 0), length=18.5, radius=0.38, segments=6)
        k(r, AMARELO, lp.shape_sphere, (0, 14.9, 0), radius=0.75, segments=8, rings=6)
        for i in range(10):
            k.aberta(r, (CORAL, BRANCO)[i % 2], shape_gomo, (0, 13.9, 0), i=i, gomos=10, raio=8.6, alto=4.6)


def shape_gomo(bm, i, gomos, raio, alto, barra=1.3):
    """Um gomo da copa do guarda-sol (o topo em y = 0), com a barra em bico, visto por cima e por baixo."""
    aneis = []
    for t in (0.0, 0.36, 0.7, 1.0):
        x = t * math.pi / 2
        ang = [2 * math.pi * (i + j / 2) / gomos for j in range(3)]
        aneis.append([Vector((raio * math.sin(x) * math.cos(a), alto * (math.cos(x) - 1), raio * math.sin(x) * math.sin(a))) for a in ang])
    aneis.append([p - Vector((0, barra if j == 1 else barra * 0.4, 0)) for j, p in enumerate(aneis[-1])])
    for vira in (False, True):
        vs = [[bm.verts.new(p) for p in anel] for anel in aneis]
        for p, q in zip(vs, vs[1:]):
            for j in range(2):
                f = [p[j], p[j + 1], q[j + 1], q[j]] if (p[j].co - p[j + 1].co).length > 1e-6 else [p[j], q[j + 1], q[j]]
                bm.faces.new(f[::-1] if vira else f)


def build():
    return [pastelaria(), quiosque()]


if __name__ == "__main__":
    lp.run(build)
