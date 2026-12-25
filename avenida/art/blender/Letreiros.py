"""Os letreiros do telhado das cinco lojas grandes: cada um se reconhece pela forma, sem ler, e em cada um um bicho mascarado está roubando
alguma coisa (na Avenida até os bichos roubam):
  LetreiroPastelaria    o pastel de feira gigante mordido e o pombo puxando o queijo;
  LetreiroQuiosque      a prancha mordida e o tubarão que nada na palha com o guarda-sol da praia;
  LetreiroPosto         a bomba antiga e o jegue bebendo da mangueira, atrás do cartaz de "fiado só amanhã";
  LetreiroEletronicos   o gato de luz tomando choque no poste e o benjamim de três andares;
  LetreiroJoalheria     o anel gigante (a pedra gira) e o papagaio madame com o colar de pérolas.
Cada bicho é um rótulo que balança (Sway, WorldLife), e Lamp<A a C>_ e Lampada_ (Neon) são as lâmpadas que correm (Blink).

O nome é de letra 3D, uma malha por idioma (veja o Letras3D.py): NomePt_ e NomeEn_ são a cara das letras (o que acende à noite),
ContornoPt_ e ContornoEn_ a parede, a borda e a sombra (e FiadoPt_/FiadoEn_ o cartaz do jegue). Cada tela mostra a do idioma da pessoa.
Quem põe no mapa é o builder/letreiros.py, que repete os pontos do "spin_axes" do models.json.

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
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402

LETREIRO_TRIS = 9000  # com os dois idiomas; cada pessoa vê só o dela (de 5 a 7 mil)
VISTA = (0.25, 0.1, -1.0)
NEON = "Neon"
# o que a tela esconde (o outro idioma) ou pisca sozinho nunca junta com outra peça da mesma cor
SOZINHOS = ("ContornoPt", "ContornoEn", "LampA", "LampB", "LampC")
METAL = "Metal"

BRANCO = lp.rgb(250, 250, 247)
CREME = lp.rgb(255, 244, 214)
PRETO = lp.rgb(28, 28, 36)
VERMELHO = lp.rgb(214, 40, 38)
LUZ = lp.rgb(255, 232, 160)
CROMO = lp.rgb(206, 214, 226)


# ------------------------------------------------------------------------------------------------- o quadro de quem lê
class Frente:
    """Um lp.Model desenhado em (u, v, w): direita de quem lê, para cima, para a rua."""

    def __init__(self, nome, du=0.0):
        """du: o desenho inteiro anda tanto para a direita (o bicho pesa de um lado; no telhado, o conjunto fica no meio)."""
        self.m = lp.Model(nome, limit=LETREIRO_TRIS, view=VISTA, sharp=lp.ORGANIC_ANGLE)
        self.base = L3.OLHA_Z @ Matrix.Translation((du, 0, 0))
        for rotulo in SOZINHOS:
            self.m.separate(rotulo)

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

    def nome(self, textos, desenha, rotulo="Nome"):
        L3.idiomas(self.m, rotulo, textos, desenha)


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


def passeia(laco, passo, comeco=0.0):
    """Pontos de `passo` em `passo` studs (ajustado para fechar certinho) em volta de um laço."""
    q = [Vector(p) for p in laco] + [Vector(laco[0])]
    comp = [0.0]
    for a, b in zip(q, q[1:]):
        comp.append(comp[-1] + (b - a).length)
    n = max(3, round(comp[-1] / passo))
    alvo = [(comeco + i / n) % 1.0 * comp[-1] for i in range(n)]
    return [(float(np.interp(s, comp, [p.x for p in q])), float(np.interp(s, comp, [p.y for p in q]))) for s in alvo]


def filete(k, rotulo, cor, laco, w, raio, segments=5, material=NEON):
    """Um tubo de neon fechado, em volta de um laço."""
    k(rotulo, cor, lp.shape_loop, points=[(u, v, w) for u, v in laco], radius=raio, normal=(0, 0, 1), segments=segments, material=material)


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


def shape_letra(bm, parte, w0, w1, bisel, parede=False):
    """Uma letra caixa, de w0 a w1: a cara chanfrada ou só a parede (que vai noutra cor: quem corre pela rua vê o nome quase de lado, e a
    cara clara tem de se soltar da parede). Como o L3.shape_chapa, com a cara fechada por Delaunay (as serifas finas da letra de joalheria
    se cruzam quando o contorno encolhe, e o fechamento comum deixava buraco nelas)."""
    b = L3._cabe(parte, bisel) if bisel else 0.0
    niveis = ((0, w0), (0, w1 - b)) if parede else ((0, w1 - b), (b, w1)) if b else ((0, w1),)
    aneis = [[[bm.verts.new((u, v, w)) for u, v in (L3.encolhe(laco, d) if d else laco)] for laco in parte] for d, w in niveis]
    for baixo, cima in zip(aneis, aneis[1:]):
        for p, q in zip(baixo, cima):
            for i in range(len(p)):
                j = (i + 1) % len(p)
                bm.faces.new((p[i], p[j], q[j], q[i]))
    if parede:
        return
    vs, lig = [v for laco in aneis[-1] for v in laco], []
    for laco in aneis[-1]:
        n = len(lig)
        lig += [(n + i, n + (i + 1) % len(laco)) for i in range(len(laco))]
    planos = [[tuple(v.co.xy) for v in laco] for laco in aneis[-1]]
    pts, _, faces, donos, _, _ = delaunay_2d_cdt([v.co.to_2d() for v in vs], lig, [], 0, 1e-5)
    cara = [vs[o[0]] if o else bm.verts.new((p.x, p.y, w1)) for p, o in zip(pts, donos)]
    for f in faces:
        c = (sum(pts[i].x for i in f) / 3, sum(pts[i].y for i in f) / 3)
        q = [cara[i] for i in f]
        if len(set(q)) == 3 and sum(L3.dentro_de(c, laco) for laco in planos) % 2:
            bm.faces.new(q if (q[1].co - q[0].co).cross(q[2].co - q[0].co).z > 0 else q[::-1])
    borda = {frozenset((laco[i], laco[i - 1])) for laco in aneis[-1] for i in range(len(laco))}
    for e in bm.edges:
        if frozenset(e.verts) in borda:
            e.smooth = False


# ------------------------------------------------------------------------------------------------- peças que se repetem
def lampadas(k, pontos, raio=0.6, cor=LUZ, rotulo="Lampada", segments=6, rings=2):
    """As lâmpadas que piscam: meias bolas acesas olhando para a rua."""
    for u, v, w in pontos:
        k(rotulo, cor, lp.shape_dome, (u, v, w), (90, 0, 0), radius=raio, height=raio * 0.9, segments=segments, rings=rings, material=NEON)


def mascara(k, rotulo, centro, raio, altura, olhos, lado=(1.0, 1.0, 1.0), no=None, pupila=0.45, faixa=PRETO):
    """A máscara de ladrão numa cabeça redonda: a faixa (preta) em volta, os olhos por cima e o nó com duas pontas. olhos: [(u, v, w, raio,
    giro em volta do v)...]; no: (u, v, w, tamanho, giro)."""
    k(rotulo, faixa, lp.shape_lathe, centro, (0, 0, 0), lado, segments=14, profile=[(raio * 0.97, -altura / 2), (raio * 1.06, -altura / 4),
                                                                                   (raio * 1.06, altura / 4), (raio * 0.97, altura / 2)])
    for ou, ov, ow, r, giro in olhos:
        with k.no((ou, ov, ow), (0, giro, 0)):
            k(rotulo, BRANCO, lp.shape_dome, (0, 0, 0), (90, 0, 0), radius=r, height=r * 0.55, segments=10, rings=2)
            k(rotulo, PRETO, lp.shape_dome, (r * 0.12, r * -0.05, r * 0.42), (90, 0, 0), radius=r * pupila, height=r * 0.25, segments=8, rings=2)
            # o brilho do olho é de neon: de noite sobram os pontinhos do ladrão no escuro
            k(rotulo, LUZ, lp.shape_dome, (r * -0.04, r * 0.16, r * 0.6), (90, 0, 0), radius=r * 0.17, height=r * 0.1, segments=6, rings=1, material=NEON)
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


def duas_linhas(k, rotulo, linhas, fonte, w, cor, parede, borda, sombra, fundo=0.75, bisel=0.2, onda=None, pneus=False, espaco=1.0, fura=True, tol=0.038, folga=0.13):
    """O nome em linhas [(texto, altura, (u, v), largura máxima, arco)...] com uma borda só em volta de tudo. borda: (cor, quanto engorda,
    grossura); sombra: (cor, du, dv), pintada na placa. w: a face em que o nome encosta. A parede da letra, a borda e a sombra são do rótulo
    Contorno<idioma>: de noite (NightGlow) só a cara da letra acende. onda(u) -> (sobe, gira): a linha do nome ondulada. pneus: cada O é um pneu com calota."""
    letras = []
    for texto, alt, pos, largura, arco in linhas:
        linha = L3.escreve(texto, fonte, alt, (pos[0], 0) if onda else pos, largura, espaco, tol=tol, arco=arco)
        for i, q in enumerate(linha):
            if onda:
                sobe, gira = onda(sum(q["u"]) / 2)
                L3.move(linha, i, dv=sobe + pos[1], giro=gira)
        letras += linha
    lugar, fora = k.base @ lp.place((0, 0, w)), rotulo.replace("Nome", "Contorno")
    for parte in L3.mancha(L3.lacos(letras), borda[1], (sombra[1], sombra[2]), tol=folga * 1.3):
        L3.junta(k.m, fora, sombra[0], L3.shape_chapa, lugar, "", parte=parte, w0=0.04, w1=0.04)
    L3.contorno(k.m, fora, letras, borda[1], borda[0], 0.0, 0.06 + borda[2], lugar, tol=folga, fura=fura and not pneus)
    if pneus:
        for q in [q for q in letras if q["ch"] == "O"]:
            us, vs = zip(*q["partes"][0][0])
            pneu(k, fora, ((min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2, w + 0.7 + borda[2]), (max(vs) - min(vs)) / 2 + 0.35, faixa=rotulo)
        letras = [q for q in letras if q["ch"] != "O"]
    for q in letras:
        for parte in q["partes"]:
            medidas = dict(parte=parte, w0=0.06 + borda[2], w1=0.06 + borda[2] + fundo, bisel=bisel)
            L3.junta(k.m, fora, parede, shape_letra, lugar, "", parede=True, **medidas)
            L3.junta(k.m, rotulo, cor, shape_letra, lugar, "", **medidas)


def pneu(k, rotulo, centro, raio, giro=(0, 0, 0), faixa=None):
    """Um pneu de frente (o eixo para a rua), com a faixa branca (no rótulo faixa: a do nome acende junto com as letras) e a calota."""
    with k.no(centro, giro):
        k(rotulo, PRETO, lp.shape_torus, (0, 0, 0), (90, 0, 0), (1, 1.25, 1), radius=raio * 0.73, tube=raio * 0.27, segments=15, tube_segments=6)
        k(faixa or rotulo, CREME, lp.shape_torus, (0, 0, raio * 0.17), (90, 0, 0), (1, 0.6, 1), radius=raio * 0.58, tube=raio * 0.11, segments=14, tube_segments=4)
        k(rotulo, CROMO, lp.shape_dome, (0, 0, -raio * 0.08), (90, 0, 0), radius=raio * 0.52, height=raio * 0.3, segments=14, rings=2)
        k(rotulo, VERMELHO, lp.shape_dome, (0, 0, raio * 0.17), (90, 0, 0), radius=raio * 0.2, height=raio * 0.14, segments=8, rings=2)


# ------------------------------------------------------------------------------------------------- Pastel & Cia
MASSA = lp.rgb(255, 192, 122)  # a massa frita, dourada
PREGA = lp.rgb(248, 156, 74)  # as pregas da borda
TORRADO = lp.rgb(172, 86, 28)  # o fundo do garfo
MIOLO = lp.rgb(255, 242, 208)  # a massa por dentro, na dentada
CARNE = lp.rgb(140, 58, 36)
QUEIJO = lp.rgb(255, 230, 146)


def pastelaria():
    k = Frente("LetreiroPastelaria", du=-5.0)
    a, b, v0 = 28.5, 23.5, 1.4
    caixa = (-31, 31, -1, 27)
    # a dentada, em cima à direita: um círculo grande com os dentes em volta
    dentes = [(26.4, 17.2, 7.6)] + [(26.4 + 7.4 * math.cos(math.radians(g)), 17.2 + 7.4 * math.sin(math.radians(g)), 2.75) for g in (142, 181, 220, 259, 298)]
    inteiro, morde = meia_lua(a, b, v0, 0.8), mordida(dentes)
    corpo = meia_lua(a - 3.4, b - 3.4, v0 + 0.1, 0.9)
    pregas = 36

    def beirada(u, v):  # a borda franzida: uma ondinha por prega
        t = np.arctan2(np.maximum(v - v0, 0), u)
        return np.minimum(inteiro(u, v) + 0.36 * np.cos(t * 2 * pregas) * np.clip((v - v0) / 3, 0, 1), morde(u, v) - 0.2)

    def estufa(u, v):  # a massa estufada: sobe rápido na beirada e fica reta no meio, onde vai o nome
        return np.interp(corpo(u, v), [0, 0.7, 1.7, 3.2], [0.9, 2.5, 3.6, 4.1])

    def massa(folga):
        return lambda u, v: np.minimum(corpo(u, v), morde(u, v) - folga)

    # a borda torrada, as pregas do garfo por cima e as lâmpadas nas pregas
    k.aberta("Borda", TORRADO, shape_placa, partes=contornos(beirada, caixa, 0, 0.2, 0.13), w0=-1.0, w1=0.5, bisel=0.3)
    acesas = 0
    for i in range(1, pregas):
        t = math.pi * i / pregas
        u, v = (a - 1.7) * math.cos(t), v0 + (b - 1.7) * math.sin(t)
        if min(math.hypot(u - x, v - y) - r for x, y, r in dentes) < 1.0 or v < v0 + 1.0:
            continue
        with k.no((u, v, 0.4), (0, 0, math.degrees(math.atan2(math.sin(t) / b, math.cos(t) / a)))):
            k.aberta("Borda", PREGA, shape_prega, comp=3.3, larg=1.7, alto=1.25)
        if i % 3 == 0:
            lampadas(k, [(u, v, 1.5)], 0.7, rotulo="Lamp" + "ABC"[acesas % 3])
            acesas += 1
    # a massa: a frente estufada e as costas mais simples
    dobras = [(corpo, 0.7), (corpo, 1.7), (corpo, 3.2)]
    k.aberta("Massa", MASSA, shape_relevo, dentro=massa(2.4), altura=estufa, caixa=caixa, curvas=dobras, base=2.2, passo=0.3, tol=0.07)
    with k.no((0, 0, 0), (0, 180, 0)):
        k.aberta("Massa", MASSA, shape_relevo, dentro=lambda u, v: massa(1.5)(-u, v), altura=lambda u, v: np.interp(corpo(u, v), [0, 1.2], [0.9, 3.0]),
                 caixa=caixa, curvas=[(corpo, 1.2)], base=0.8, passo=0.4, tol=0.12)
    for u, v, r in ((-21.5, 6.4, 1.5), (-18.8, 10.8, 1.0), (15.0, 5.6, 1.15), (13.4, 9.6, 0.7), (2.4, 21.2, 0.9), (-22.6, 9.9, 0.7)):  # as bolhas da fritura
        k("Bolha", lp.rgb(255, 226, 150), lp.shape_dome, (u, v, float(estufa(np.array(u), np.array(v))) - 0.12), (90, 0, 0), radius=r, height=r * 0.42,
          segments=10, rings=2)
    # o brilho de óleo no ombro da massa
    for g0, g1, r in ((121, 160, 0.42), (112, 115, 0.36)):
        pts = []
        for i in range(8):
            t = math.radians(g0 + (g1 - g0) * i / 7)
            u, v = (a - 4.7) * math.cos(t), v0 + (b - 4.7) * math.sin(t)
            pts.append((u, v, float(estufa(np.array(u), np.array(v))) - 0.05))
        k("Brilho", lp.rgb(255, 246, 214), lp.shape_tube, points=pts, radius=[r * q for q in (0.45, 0.8, 1, 1, 1, 0.9, 0.7, 0.4)], segments=6, cap_rings=1, material=NEON)

    # a mordida mostra o recheio: a massa cortada, a carne e o queijo derretendo para fora
    def camada(m0, m1, onda=0.0):
        return lambda u, v: np.min([inteiro(u, v) - 2.2, morde(u, v) - m0 + onda * np.sin(u * 1.3 - v * 1.1), m1 - morde(u, v)], axis=0)

    corte, carne, queijo = camada(1.5, 3.2), camada(0.2, 2.6), camada(-1.5, 1.4, 0.5)
    k.aberta("Miolo", MIOLO, shape_relevo, dentro=corte, altura=lambda u, v: np.minimum(estufa(u, v) - 0.25, 3.7), caixa=caixa, curvas=[(corpo, 0.7), (corpo, 1.7)], base=0.6,
             passo=0.25, tol=0.06)
    k.aberta("Carne", CARNE, shape_relevo, dentro=carne, altura=lambda u, v: np.full_like(u, 2.5), caixa=caixa, base=0.6, passo=0.25, tol=0.06)
    k.aberta("Queijo", QUEIJO, shape_relevo, dentro=queijo, altura=lambda u, v: np.interp(queijo(u, v), [0, 0.45, 1.2], [1.0, 1.9, 2.3]), caixa=caixa,
             curvas=[(queijo, 0.45), (queijo, 1.2)], base=0.7, passo=0.25, tol=0.06)
    bolotas = [p for p in passeia(contornos(lambda u, v: np.minimum(inteiro(u, v) - 3.0, morde(u, v) - 1.0), caixa, 0, 0.25, 0.05)[0][0], 1.0) if 0.8 < float(morde(*p)) < 1.2]
    for i, (u, v) in enumerate(bolotas[::2]):  # os pedaços da carne moída
        k("Carne", (CARNE, lp.rgb(176, 84, 50))[i % 2], lp.shape_sphere, (u, v, 2.3), (i * 40, i * 70, 0), radius=0.95 if i % 3 else 1.2, scale=(1, 0.8, 1), segments=6, rings=4)
    for u, v, alto in ((17.6, 14.6, 3.0), (20.6, 10.0, 3.4), (25.0, 8.0, 2.4)):
        k("Queijo", QUEIJO, lp.shape_tube, points=[(u, v, 2.0), (u + 0.1, v - alto * 0.6, 2.5), (u, v - alto, 2.4)], radius=[0.62, 0.42, 0.62], segments=6)
    # a fumacinha de recém-frito
    fumaca(k, -13.0, 23.6, 0.4, 8.0, giro=8, raio=0.95)
    fumaca(k, -7.0, 25.6, 0.0, 6.2, giro=-6, raio=0.8)
    # o pé vermelho, atrás da platibanda
    k("Pe", VERMELHO, lp.shape_box, (0, 0.5, 0), size=(47, 2.4, 4.4), bevel=0.6)
    k("Pe", CREME, lp.shape_box, (0, 1.75, 0), size=(43, 0.5, 4.9), bevel=0.2)

    def escreve(rotulo, texto):
        duas_linhas(k, rotulo, [(texto[0], 6.4, (-4.2, 11.9), 32, 4.3), (texto[1], 5.6, (-3.8, 7.4), 24, 0)], "TitanOne-Regular", 4.1, VERMELHO, lp.rgb(150, 20, 26),
                    (CREME, 0.62, 0.4), (lp.rgb(168, 84, 28), 0.75, -0.7))

    k.nome({"Pt": ("PASTEL", "& CIA"), "En": ("PASTRY", "& CO.")}, escreve)

    # o pombo mascarado, puxando o queijo: gira em volta da dentada
    k.mexe("Pombo", (20.0, 14.6, 2.4))
    fim = (27.6, 25.2, 3.0)
    for ini, cai, r in (((18.0, 19.2, 2.0), 1.2, 0.62), ((18.4, 14.0, 2.2), 1.6, 0.55), ((22.2, 10.0, 2.0), 1.4, 0.5)):
        pts = [tuple(p + (q - p) * t - cai * 4 * t * (1 - t) * e for p, q, e in zip(ini, fim, (-0.1, 1, 0))) for t in (0, 0.18, 0.4, 0.65, 0.85, 1)]
        k("Pombo", QUEIJO, lp.shape_tube, points=pts, radius=[r * 1.7, r, r * 0.72, r * 0.7, r * 0.8, r], segments=6, cap_rings=1)
    with k.no(fim, (0, -14, 12), 1.3):
        pombo(k, "Pombo")
    k.m.pivot()
    return k.m


def shape_prega(bm, comp, larg, alto):
    """Uma prega da borda: um calombo comprido, mais estreito em cima (sem o fundo)."""
    x, z = comp / 2, larg / 2
    baixo = [bm.verts.new(p) for p in ((-x, -z, 0), (x, -z, 0), (x, z, 0), (-x, z, 0))]
    cima = [bm.verts.new(p) for p in ((-x + 0.5, -z + 0.45, alto), (x - 0.3, -z + 0.45, alto), (x - 0.3, z - 0.45, alto), (-x + 0.5, z - 0.45, alto))]
    bm.faces.new(cima)
    for i in range(4):
        bm.faces.new((baixo[i], baixo[(i + 1) % 4], cima[(i + 1) % 4], cima[i]))


def pombo(k, r):
    """Um pombo de rua olhando para a esquerda, com a ponta do bico em (0, 0, 0), de asas abertas e máscara."""
    cinza, claro, escuro, pe = lp.rgb(162, 176, 206), lp.rgb(214, 222, 236), lp.rgb(92, 102, 138), lp.rgb(255, 118, 84)
    k(r, claro, lp.shape_sphere, (7.4, -1.6, 0), (0, 0, 12), (1.36, 1.0, 0.98), radius=2.9, segments=12, rings=8)
    k(r, lp.rgb(46, 150, 128), lp.shape_capsule, (4.3, 0.0, 0), (0, 0, 52), length=1.6, radius=1.85, radius2=1.5, segments=12, rings=3)
    k(r, cinza, lp.shape_sphere, (2.9, 1.3, 0), radius=1.8, segments=12, rings=8)
    k(r, PRETO, lp.shape_cylinder, (0.75, 0.42, 0), (0, 0, 112), length=1.9, radius=0.62, radius2=0.12, segments=8)
    k(r, BRANCO, lp.shape_sphere, (1.35, 1.0, 0), radius=0.5, scale=(1, 0.7, 1.1), segments=6, rings=4)
    mascara(k, r, (2.9, 1.62, 0), 1.8, 1.15, [(2.15, 1.72, 1.62, 0.8, -24), (2.15, 1.72, -1.62, 0.8, 204)], no=(4.75, 1.7, 0, 0.8, 0))
    for g in (-14, 0, 14):  # o rabo em leque
        with k.no((10.6, -1.1, 0), (0, g, 8)):
            k(r, escuro if g else cinza, lp.shape_prism, outline=[(0, -0.35), (3.6, -0.75), (4.2, 0), (3.6, 0.75), (0, 0.35)], depth=1.5, plane="XY")
    # as asas abertas para fora: quatro penas em leque, as pontas mais escuras (viradas para dentro, da praça elas pareciam orelhas de coelho)
    penas = [(97, 9.6, 1.3), (80, 9.0, 1.3), (62, 7.6, 1.25), (42, 5.6, 1.2)]
    asa = leque(penas)
    for lado in (1, -1):
        with k.no((6.6, 0.4, 1.9 * lado), (52 * lado, 40 * lado, 0)):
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
    k = Frente("LetreiroQuiosque", du=-4.0)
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
        filete(k, "Neon", lp.rgb(38, 172, 166), contornos(corta(1.15, 1.6), caixa, 0, 0.25, 0.12)[0][0], 1.35, 0.22)  # o neon na beirada: de noite a prancha aparece inteira
        for u, larg in ((-19.4, 1.3), (-16.9, 0.7)):  # os dois riscos de corrida, no bico
            h = float(meia(np.array(u))) - 1.7
            k("Prancha", CORAL, lp.shape_box, (u, 0, 1.55), size=(larg, 2 * h, 0.2))

        def escreve(rotulo, linhas):
            duas_linhas(k, rotulo, linhas, "Shrikhand-Regular", 1.5, BRANCO, MAR, (MAR, 0.62, 0.4), (lp.rgb(228, 152, 26), 0.7, -0.65))

        k.nome({"Pt": [("Quiosque", 5.6, (1.8, 3.4), 32, 0), ("MARÉ", 6.2, (1.8, -3.9), 26, 0)],
                "En": [("Tide", 5.6, (1.8, 3.4), 32, 0), ("KIOSK", 6.2, (1.8, -3.9), 28, 0)]}, escreve)
    for u in (-22, 10):  # os dois bambus que seguram a prancha
        k("Bambu", BAMBU, lp.shape_cylinder, (u, 9.5, -1.7), length=21, radius=0.95, segments=8)
        for v in (3.5, 8.5, 13.5, 18.5):
            k("Bambu", lp.rgb(168, 134, 62), lp.shape_cylinder, (u, v, -1.7), length=0.5, radius=1.12, segments=8)
        k("Bambu", lp.rgb(248, 216, 146), lp.shape_dome, (u, 20.0, -1.7), radius=0.95, height=0.5, segments=8, rings=1)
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
    azul, barriga, boca = lp.rgb(84, 122, 158), BRANCO, lp.rgb(150, 30, 44)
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


# ------------------------------------------------------------------------------------------------- Posto Estrada
ASFALTO = lp.rgb(72, 76, 96)
VERDE = lp.rgb(18, 108, 62)
LARANJA = lp.rgb(255, 128, 34)
AMBAR = lp.rgb(255, 196, 74)
PAPELAO = lp.rgb(226, 178, 118)


def posto():
    k = Frente("LetreiroPosto", du=-2.0)
    topo, onda_, larga = 14.6, 1.5, 8.2

    def meio(u):  # o meio da estrada, que ondula
        return topo + onda_ * np.sin((u + 3) / larga)

    def ladeira(u):
        return math.degrees(math.atan(onda_ / larga * math.cos((u + 3) / larga)))

    def faixa(centro, metade, lado, quina=0.0):
        return lambda u, v: np.minimum(metade - np.abs(np.abs(v - meio(u)) - centro), lado - np.abs(u) + quina * np.sin(v * 1.7 + u * 0.4))

    caixa = (-24, 24, 2, 27)
    k.aberta("Pista", ASFALTO, shape_placa, partes=contornos(faixa(0, 8.6, 20.6, 0.7), caixa, 0, 0.25, 0.09), w0=-1.0, w1=0.9, bisel=0.5)
    k.aberta("Pista", BRANCO, shape_placa, partes=contornos(faixa(7.35, 0.3, 19.2), caixa, 0, 0.2, 0.05), w0=0.8, w1=1.05, costas=False)
    for u in (-15.5, -8.2, -0.9, 6.4, 13.7):  # a faixa amarela do meio
        k("Pista", AMARELO, lp.shape_box, (u, float(meio(u)) + 0.1, 0.95), (0, 0, ladeira(u)), size=(4.2, 0.6, 0.3))
    n = 0
    for s in (1, -1):  # os olhos de gato, que correm pela beirada
        for i in range(9):
            u = -17.6 + i * 4.4
            lampadas(k, [(u, float(meio(u)) + 7.35 * s, 1.0)], 0.62, AMBAR, "Lamp" + "ABC"[n % 3], segments=6, rings=1)
            n += 1

    def escreve(rotulo, linhas):
        duas_linhas(k, rotulo, linhas, "Bungee-Regular", 0.95, CREME, VERDE, (VERDE, 0.5, 0.4), (PRETO, 0.7, -0.65),
                    onda=lambda u: (float(meio(u)) - topo, ladeira(u)), pneus=True)

    k.nome({"Pt": [("POSTO", 5.4, (0, topo + 3.85), 30, 0), ("ESTRADA", 5.0, (0, topo - 3.55), 36, 0)],
            "En": [("ROADSIDE", 4.9, (0, topo + 3.7), 36, 0), ("GAS", 5.6, (0, topo - 3.6), 24, 0)]}, escreve)
    for u in (-14, 14):  # os canos que seguram a estrada
        k("Cano", CROMO, lp.shape_cylinder, (u, 5.5, -1.8), length=12, radius=0.75, segments=8, material=METAL)

    with k.no((-29.6, 0, 0.8), (0, 12, 0)):
        bomba(k)
    # a mangueira por cima do nome, com os goles de gasolina correndo até a boca do jegue
    ctrl = [(-24.2, 11.6, 0.6), (-22.7, 8.6, 1.2), (-21.9, 13.5, 1.6), (-20.4, 20.6, 1.4), (-16.0, 23.4, 1.0)]
    ctrl += [(u, float(meio(u)) + 9.5, 0.6) for u in (-10, -4, 3, 10)] + [(16.4, 25.0, 0.8), (21.6, 22.4, 1.4), (25.4, 18.6, 3.0)]
    fio = curva_lisa(ctrl, 2)
    goles = [len(fio) - 4, len(fio) - 9, len(fio) - 14]
    k("Mangueira", LARANJA, lp.shape_tube, points=fio, radius=[0.72 + 0.62 * max(math.exp(-((i - g) / 0.7) ** 2) for g in goles) for i in range(len(fio))], segments=6, cap_rings=1)
    with k.no((2.0, 0, -3.4)):  # atrás da linha do nome: quem vem do começo da avenida lê o nome antes do fiado
        jegue(k)
    k.m.pivot()
    return k.m


def curva_lisa(pontos, passos=4):
    """Uma linha lisa que passa por todos os pontos (Catmull-Rom)."""
    p = [Vector(q) for q in pontos]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    fora = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(passos):
            t = i / passos
            fora.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return fora + [tuple(p[-2])]


def arco(cu, cv, ru, rv, a0, a1, n):
    return [(cu + ru * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cv + rv * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def estrela(raio, dentro, pontas=5, giro=90):
    return [((raio if i % 2 == 0 else dentro) * math.cos(math.radians(giro + 180 * i / pontas)), (raio if i % 2 == 0 else dentro) * math.sin(math.radians(giro + 180 * i / pontas)))
            for i in range(pontas * 2)]


def bomba(k):
    """A bomba de gasolina de antigamente, de topo redondo, com o relógio no talo e o globo aceso em cima."""
    r = "Bomba"
    verm, escuro = lp.rgb(232, 58, 44), lp.rgb(98, 104, 124)
    k(r, escuro, lp.shape_box, (0, 1.4, 0), size=(11.4, 2.8, 8.0), bevel=0.55)
    k(r, verm, lp.shape_prism, (0, 0, 0), outline=[(-4.8, 2.4), (4.8, 2.4)] + arco(0, 14.8, 4.8, 4.9, 0, 180, 10), depth=6.2, plane="XY", bevel=0.7)
    k(r, CREME, lp.shape_prism, (0, 0, 3.1), outline=[(-3.8, 9.0), (3.8, 9.0)] + arco(0, 14.7, 3.8, 3.9, 0, 180, 10), depth=0.7, plane="XY", bevel=0.2)
    # o relógio: o ponteiro já passou do vermelho
    k(r, BRANCO, lp.shape_cylinder, (0, 14.4, 3.55), (90, 0, 0), length=0.35, radius=2.9, segments=16)
    k(r, CROMO, lp.shape_torus, (0, 14.4, 3.65), (90, 0, 0), radius=2.95, tube=0.3, segments=16, tube_segments=4, material=METAL)
    for g in range(210, -31, -40):
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        k(r, verm if g < 60 else PRETO, lp.shape_box, (2.2 * c, 14.4 + 2.2 * s, 3.8), (0, 0, g), size=(0.8, 0.34, 0.16))
    k(r, verm, lp.shape_prism, (0, 14.4, 3.95), (0, 0, -28), outline=[(-0.5, -0.28), (2.3, -0.08), (2.3, 0.08), (-0.5, 0.28)], depth=0.2, plane="XY")
    k(r, PRETO, lp.shape_dome, (0, 14.4, 3.9), (90, 0, 0), radius=0.5, height=0.35, segments=8, rings=2)
    # o visor de números e a estrela
    k(r, PRETO, lp.shape_box, (0, 10.35, 3.45), size=(6.4, 1.9, 0.5), bevel=0.15)
    for q in L3.escreve("9999", "Bungee-Regular", 1.25, (0, 10.35), 5.6, tol=0.05, espaco=1.25):
        for parte in q["partes"]:
            k.aberta("Globo", LUZ, L3.shape_chapa, (0, 0, 3.75), parte=parte, w0=0, w1=0, material=NEON)
    k(r, CREME, lp.shape_prism, (0, 5.9, 3.2), outline=estrela(2.4, 1.05), depth=0.5, plane="XY", bevel=0.12)
    # o globo aceso, com a gota
    k(r, CROMO, lp.shape_lathe, (0, 19.4, 0), segments=12, profile=[(0, 0), (2.4, 0), (1.5, 0.7), (1.3, 1.4), (0, 1.4)], material=METAL)
    k("Globo", LUZ, lp.shape_sphere, (0, 23.7, 0), radius=3.6, scale=(1, 1, 0.55), segments=14, rings=6, material=NEON)
    k(r, verm, lp.shape_torus, (0, 23.7, 0), (90, 0, 0), radius=3.6, tube=0.42, segments=16, tube_segments=5)
    k(r, lp.rgb(190, 30, 34), lp.shape_prism, (0, 23.3, 2.3), outline=[(0, 2.5), (-1.1, 0.4)] + arco(0, -0.3, 1.35, 1.3, 170, 370, 7) + [(1.1, 0.4)], depth=0.5, plane="XY", bevel=0.12)
    # o descanso do bico, do lado do nome
    k(r, escuro, lp.shape_box, (5.2, 12.2, 0), size=(1.2, 3.4, 2.6), bevel=0.3)
    k(r, CROMO, lp.shape_cylinder, (5.9, 11.6, 0), (0, 0, 70), length=1.6, radius=1.0, segments=10, material=METAL)


def jegue(k):
    """O jegue de chapéu de palha e máscara, sentado nos pneus atrás da placa de fiado, chupando a gasolina pela mangueira."""
    r, base = "Jegue", "JegueCorpo"
    pelo, claro, casco = lp.rgb(182, 160, 150), lp.rgb(244, 228, 208), lp.rgb(74, 62, 66)
    for v, du, raio in ((1.6, 0.0, 4.5), (4.5, 0.5, 4.2)):  # os pneus deitados
        k("Pneu", PRETO, lp.shape_torus, (30.0 + du, v, 1.0), (0, 0, 0), (1, 1.1, 1), radius=raio, tube=1.55, segments=14, tube_segments=6)
    k(base, pelo, lp.shape_capsule, (30.2, 9.6, 0.4), (0, 0, 3), (1, 1, 0.9), length=5.0, radius=4.0, radius2=2.9, segments=10, rings=2)
    # a placa de papelão, escrita à mão
    with k.no((30.4, 8.3, 6.9), (-3, 0, -4)):
        k("Placa", PAPELAO, lp.shape_prism, outline=[(-6.4, -4.1), (6.2, -4.3), (6.5, 4.0), (0.4, 4.3), (-6.3, 4.0)], depth=0.5, plane="XY", bevel=0.1)
        for u, g in ((-6.6, 42), (6.5, 38)):  # a fita crepe
            k("Placa", CREME, lp.shape_box, (u, -4.4, 0.3), (0, 0, g), size=(2.6, 0.9, 0.12))
        for u in (-4.6, 4.6):
            k(base, pelo, lp.shape_capsule, (u, 5.0, -1.4), (62, 0, 0), length=3.4, radius=1.0, radius2=0.95, segments=8, rings=2)
            k(base, casco, lp.shape_capsule, (u, 4.6, 0.7), (10, 0, 0), length=0.8, radius=1.05, radius2=0.95, segments=8, rings=2)

        def rabisca(rotulo, linhas):
            for texto, alt, v, giro in linhas:
                linha = L3.escreve(texto, "LilitaOne-Regular", alt, (0, 0), 11.2, tol=0.06, pulo=lambda i: ((-0.09, 0.1, -0.03)[i % 3], (3, -4, 2)[i % 3]))
                for q in linha:
                    for parte in q["partes"]:
                        k.aberta(rotulo, PRETO if texto not in ("SÓ", "GAS") else VERMELHO, L3.shape_chapa, (0, v, 0.3), (0, 0, giro), parte=parte, w0=0, w1=0)

        k.nome({"Pt": [("FIADO", 2.1, 1.75, 1), ("SÓ", 1.8, -0.75, -3), ("AMANHÃ", 2.0, -2.95, 1)],
                "En": [("FREE", 2.1, 1.75, 1), ("GAS", 1.9, -0.65, -3), ("TOMORROW", 1.9, -2.95, 1)]}, rabisca, "Fiado")
    # a cabeça: gira no pescoço (Sway)
    k.mexe(r, (30.6, 13.0, 0.6))
    k(r, pelo, lp.shape_capsule, (30.4, 14.6, 0.8), (6, 0, 6), length=4.0, radius=2.3, radius2=2.0, segments=10, rings=2)
    with k.no((29.6, 18.6, 2.2), (0, 38, 4)):
        k(r, pelo, lp.shape_sphere, (0, 0, 0), radius=2.85, scale=(1.12, 1.05, 0.98), segments=14, rings=9)
        k(r, claro, lp.shape_capsule, (-3.2, -0.9, 0), (0, 0, 97), (1, 1, 1), length=2.4, radius=2.0, radius2=2.25, segments=12, rings=3)
        for s in (1, -1):
            k(r, lp.rgb(255, 178, 164), lp.shape_sphere, (-3.7, -1.2, 1.75 * s), radius=1.2, scale=(1, 1, 0.85), segments=8, rings=6)  # a bochecha cheia
            k(r, casco, lp.shape_dome, (-5.7, 0.75, 0.8 * s), (0, 0, 60), radius=0.42, height=0.25, segments=6, rings=1)
            with k.no((0.5, 2.3, 1.5 * s), (16 * s, 0, -14)):  # a orelhona, por dentro do chapéu
                k(r, pelo, lp.shape_sphere, (0, 3.6, 0), radius=1.0, scale=(0.75, 4.0, 1.15), segments=7, rings=6)
                k(r, lp.rgb(255, 178, 164), lp.shape_sphere, (-0.42, 3.6, 0.12 * s), radius=1.0, scale=(0.5, 3.1, 0.75), segments=5, rings=5)
        k(r, casco, lp.shape_torus, (-6.0, -1.7, 0), (0, 0, 97), radius=0.95, tube=0.42, segments=10, tube_segments=5)
        mascara(k, r, (0, 0.95, 0), 2.86, 1.8, [(-1.95, 1.3, 1.75, 1.05, -48), (-1.95, 1.3, -1.75, 1.05, -132)], no=(2.9, 1.0, 0, 1.0, 0), pupila=0.42)
        with k.no((0.5, 2.55, 0), (0, 0, -6)):  # o chapéu de palha
            palha = lp.rgb(255, 216, 128)
            k(r, palha, lp.shape_lathe, segments=14, profile=[(0, -0.1), (4.3, -0.5), (4.5, -0.2), (2.3, 0.35), (2.0, 2.0), (1.2, 2.5), (0, 2.6)])
            k(r, VERMELHO, lp.shape_lathe, segments=14, profile=[(2.34, 0.35), (2.42, 0.4), (2.3, 1.1), (2.16, 1.1)])


# ------------------------------------------------------------------------------------------------- Eletro Zap
CIANO = lp.rgb(52, 208, 255)
ROSA = lp.rgb(225, 0, 112)
LIMAO = lp.rgb(150, 240, 40)  # o verde que se destaca no céu rosa da Cidade Neon
ACESO = {CIANO: lp.rgb(40, 175, 235), LIMAO: lp.rgb(130, 230, 30)}  # o fio de neon no meio da letra
NOITE = lp.rgb(18, 14, 40)
FAISCA = lp.rgb(250, 190, 0)
for _letra, _traco in (("L", (.58, [[(0, 1), (0, 0), (1, 0)]])), ("Z", (.78, [[(0, 1), (1, 1), (0, 0), (1, 0)]])),
                       ("P", (.72, [[(0, 0), (0, 1), (.6, 1), (.95, .86), (.95, .6), (.6, .46), (0, .46)]]))):
    L3.TRACOS.setdefault(_letra, _traco)


def riscos(texto, alt, pos, vao=.36, torta=None):
    """Os traços das letras de tubo, no lugar: [[(u, v)...]...] por letra. torta: {letra: (giro, sobe)}, a que está pendurada."""
    fora = []
    for i, (_, a, w, tr) in enumerate(L3.soletra(texto, alt, vao)):
        giro, sobe = (torta or {}).get(i, (0, 0))
        c, s, cu, cv = math.cos(math.radians(giro)), math.sin(math.radians(giro)), a, alt / 2
        fora.append([[(cu + (x - cu) * c - (y - cv) * s + pos[0], cv + (x - cu) * s + (y - cv) * c + pos[1] + sobe) for x, y in t] for t in tr])
    return fora


def longe(tracos):
    """A distância até o traço mais perto."""
    segs = np.array([(a, b) for t in tracos for a, b in zip(t, t[1:])], dtype=float)
    a, d = segs[:, 0], segs[:, 1] - segs[:, 0]

    def f(u, v):
        p = np.stack([u, v], -1)[..., None, :]
        t = np.clip(((p - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-9), 0, 1)
        return np.sqrt(((p - a - t[..., None] * d) ** 2).sum(-1)).min(-1)
    return f


def eletronicos():
    k = Frente("LetreiroEletronicos", du=-1.5)
    def escreve(rotulo, linhas):
        fora = rotulo.replace("Nome", "Contorno")
        letras = [(cor, 0.5 if alt < 5 else 0.68, traco) for texto, alt, pos, cor, torta in linhas for letra in riscos(texto, alt, pos, torta=torta) for traco in letra]
        d = longe([t for _, _, t in letras])
        chapa = [[p[0]] for p in contornos(lambda u, v: 2.1 - d(u, v), (-24, 24, 0, 26), 0, 0.3, 0.2)]
        k.aberta(fora, NOITE, shape_placa, partes=chapa, w0=-0.9, w1=0.7, bisel=0.35)
        for (laco,) in chapa:  # um filete de neon em volta de tudo
            filete(k, fora, ROSA, L3.encolhe(laco, 0.1), 0.45, 0.2, segments=3)
        zap = next(pos for texto, _, pos, _, _ in linhas if texto == "ZAP")
        for s in (1, -1):  # um raio de cada lado do ZAP
            raio = [(zap[0] + s * (16.2 + x) + 0.6, zap[1] + y) for x, y in ((1.4, 6.4), (-2.9, -0.5), (-0.3, -0.4), (-2.0, -6.4), (3.2, 1.0), (0.6, 0.9), (4.0, 6.4))][::s]
            k.aberta(fora, NOITE, shape_placa, partes=[[L3.encolhe(raio, -0.85)]], w0=-1.6, w1=0.2, bisel=0.3)
            k.aberta(fora, AMARELO, shape_placa, partes=[[raio]], w0=0.1, w1=0.9, bisel=0.25, costas=False)
        # cada letra é uma calha de cor viva com um fio fino de neon no meio: com a letra inteira acesa, o brilho da Cidade Neon apagava o nome
        for cor, grosso, t in letras:
            pts, fio = [(u, v, 1.35) for u, v in t], [(u, v, 1.35 + grosso * 0.84) for u, v in t]
            lados = 5 if grosso > 0.5 else 4
            if math.hypot(t[0][0] - t[-1][0], t[0][1] - t[-1][1]) < 0.05:
                k(rotulo, cor, lp.shape_loop, points=pts[:-1], radius=grosso, normal=(0, 0, 1), segments=lados)
                k(rotulo, ACESO[cor], lp.shape_loop, points=fio[:-1], radius=grosso * 0.3, normal=(0, 0, 1), segments=3, material=NEON)
            else:
                k(rotulo, cor, lp.shape_tube, points=pts, radius=grosso, segments=lados, cap_rings=1)
                k(rotulo, ACESO[cor], lp.shape_sweep, points=fio, radius=grosso * 0.3, segments=3, caps=False, material=NEON)

    k.nome({"Pt": [("ELETRO", 6.0, (0, 17.4), CIANO, {5: (-13, -0.5)}), ("ZAP", 8.0, (0, 7.8), LIMAO, None)],
            "En": [("ZAP", 8.0, (0, 16.6), LIMAO, None), ("ELECTRONICS", 3.9, (0, 6.6), CIANO, {10: (-13, -0.4)})]}, escreve)
    poste(k)
    benjamim(k)
    k.m.pivot()
    return k.m


def poste(k):
    """O poste da rua com o ninho de fios, e o gato fazendo gato de luz: de pelo em pé, pendurado no fio."""
    cimento, madeira, louca = lp.rgb(196, 192, 206), lp.rgb(176, 116, 78), lp.rgb(255, 250, 238)
    k("Poste", cimento, lp.shape_cylinder, (-33.0, 15.5, -1.0), length=31, radius=1.35, radius2=0.95, segments=8)
    for v, larg in ((29.0, 15.0), (24.6, 11.0)):
        k("Poste", madeira, lp.shape_box, (-31.6, v, 0.3), size=(larg, 1.1, 1.1), bevel=0.15)
        for du in (-0.44, 0.02, 0.44):
            k("Poste", louca, lp.shape_lathe, (-31.6 + larg * du, v + 0.5, 0.3), segments=6, profile=[(0, 0), (0.75, 0), (0.45, 0.45), (0.75, 0.6), (0.3, 1.35)])
    k("Poste", lp.rgb(120, 120, 154), lp.shape_lathe, (-36.4, 15.5, -0.4), segments=12, profile=[(0, 0), (2.2, 0), (2.5, 0.5), (2.5, 5.0), (2.0, 5.8), (0, 6.0)])
    for v, giro, raio in ((21.6, 14, 2.3), (20.8, -20, 2.0), (22.2, 40, 1.7)):  # o ninho de fios enrolados
        k("Fio", PRETO, lp.shape_torus, (-33.0, v, 0.7), (90 + giro * 0.4, giro, 0), (1, 1, 0.8), radius=raio, tube=0.17, segments=10, tube_segments=3)
    fios = [((-38.4, 30.3, 0.3), (-20.0, 20.0, -0.4), 3.2), ((-31.3, 30.3, 0.3), (-17.0, 21.4, -0.4), 2.6), ((-25.0, 30.3, 0.3), (-12.0, 21.8, -0.6), 1.0),
            ((-26.6, 25.9, 0.3), (-20.6, 13.0, -0.4), 1.5), ((-36.4, 25.9, 0.3), (-14.0, 8.0, -0.6), 5.0)]
    for a, b, cai in fios:
        k("Fio", PRETO, lp.shape_sweep, points=[tuple(p + (q - p) * t - cai * 4 * t * (1 - t) * e for p, q, e in zip(a, b, (0, 1, 0))) for t in (0, 0.2, 0.4, 0.6, 0.8, 1)],
          radius=0.22, segments=3)
    # o gato elétrico, agarrado no braço de baixo
    k.mexe("Gato", (-28.6, 24.6, 1.6))
    with k.no((-28.6, 12.9, 3.0), (0, 8, 0), 1.18):
        gato(k, "Gato")


def gato(k, r):
    """O gato frajola tomando choque, de frente: o pelo todo em pé, os braços para cima no fio, a máscara vermelha e o rabo de raio.
    Preto porque o céu da Cidade Neon é claro: a silhueta aparece de longe. (0, 0, 0) é a barriga."""
    pelo, claro, sombra = lp.rgb(46, 40, 76), lp.rgb(255, 250, 238), lp.rgb(96, 82, 156)
    k(r, pelo, lp.shape_sphere, (0, 0, 0), radius=2.9, scale=(1, 1.15, 0.9), segments=12, rings=8)
    k(r, claro, lp.shape_sphere, (0, -0.2, 1.35), radius=1.9, scale=(0.95, 1.15, 0.75), segments=8, rings=5)
    k(r, pelo, lp.shape_sphere, (0, 4.6, 0.6), radius=2.75, scale=(1.12, 0.98, 0.95), segments=14, rings=9)
    # os espetos do pelo, em volta da cabeça e do corpo
    for i in range(13):
        g = 360 * i / 13 + 8
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        if s < 0.93:
            k(r, pelo if i % 2 else sombra, lp.shape_cylinder, (3.6 * c, 4.6 + 3.25 * s, 0.4), (0, 0, g - 90), length=2.6, radius=0.8, radius2=0.03, segments=4)
        if abs(c) > 0.45:
            k(r, pelo if i % 2 else sombra, lp.shape_cylinder, (3.5 * c, 3.7 * s, 0), (0, 0, g - 90), length=2.4, radius=0.85, radius2=0.03, segments=4)
    for s in (1, -1):
        k(r, pelo, lp.shape_cylinder, (1.75 * s, 7.6, 0.5), (0, 0, -16 * s), length=2.4, radius=1.05, radius2=0.05, segments=4)
        k(r, lp.rgb(255, 130, 146), lp.shape_cylinder, (1.72 * s, 7.45, 0.95), (0, 0, -16 * s), length=1.5, radius=0.6, radius2=0.03, segments=4)
        # os braços agarrados no fio, com os grampos da chupeta, e as pernas esticadas
        k(r, pelo, lp.shape_tube, points=[(2.0 * s, 1.6, 0.2), (3.9 * s, 5.4, 0.2), (3.4 * s, 9.6, -0.4)], radius=[1.0, 0.85, 0.85], segments=8)
        k(r, claro, lp.shape_sphere, (3.4 * s, 9.9, -0.3), radius=1.15, segments=7, rings=5)
        k(r, pelo, lp.shape_tube, points=[(1.6 * s, -2.4, 0.2), (3.4 * s, -4.4, 0.8), (4.7 * s, -5.0, 1.4)], radius=[1.15, 0.95, 0.9], segments=8)
        k(r, claro, lp.shape_sphere, (5.0 * s, -4.9, 1.6), radius=1.15, scale=(1, 1.15, 0.9), segments=7, rings=5)
    # a cara: o focinho, os dentes batendo, a máscara e o olhão
    k(r, claro, lp.shape_sphere, (0, 3.7, 2.4), radius=1.35, scale=(1.35, 0.85, 0.7), segments=10, rings=6)
    k(r, lp.rgb(255, 130, 146), lp.shape_sphere, (0, 4.35, 3.35), radius=0.38, scale=(1.3, 0.9, 0.8), segments=6, rings=4)
    dente = [(-1.35, 0.32), (1.35, 0.32), (1.45, -0.32), (-1.45, -0.32)]
    k(r, PRETO, lp.shape_prism, (0, 3.25, 3.25), outline=[(u * 1.12, v * 1.5) for u, v in dente], depth=0.4, plane="XY")
    k(r, BRANCO, lp.shape_prism, (0, 3.25, 3.45), outline=dente, depth=0.2, plane="XY")
    for i in range(4):
        k(r, PRETO, lp.shape_box, (-0.84 + 0.56 * i, 3.25, 3.6), (0, 0, 24 if i % 2 else -24), size=(0.12, 0.72, 0.08))
    mascara(k, r, (0, 5.25, 0.6), 2.98, 1.75, [(-1.25, 5.3, 2.95, 1.1, -14), (1.25, 5.3, 2.95, 1.1, 14)], lado=(1.03, 1, 0.94), pupila=0.24, faixa=VERMELHO)
    # o gato de luz: o bigode é de neon
    for s in (1, -1):
        for v, sobe in ((4.0, 0.9), (3.4, -0.5)):
            k(r, FAISCA, lp.shape_sweep, points=[(1.3 * s, v, 3.0), (3.0 * s, v + sobe * 0.6, 3.1), (4.9 * s, v + sobe, 2.7)], radius=0.13, segments=3, material=NEON)
        for v, larg in ((1.7, 0.75), (0.1, 0.55), (-1.5, 0.8)):
            k(r, AMARELO, lp.shape_sweep, points=[(2.95 * s, v + 0.35, 0.7), ((2.95 - larg * 0.5) * s, v, 1.75), ((2.95 - larg * 1.5) * s, v + 0.1, 2.35)], radius=0.24, segments=3)
    # o rabo de raio
    rabo = [(0, 0), (2.8, -1.6), (2.2, -0.2), (5.2, -1.4), (4.4, 0.4), (7.4, 0.2), (4.2, 2.0), (4.6, 0.9), (1.8, 1.7), (2.2, 0.6), (0, 1.3)]
    with k.no((1.8, -1.6, -1.6), (0, 0, -38)):
        k(r, AMARELO, lp.shape_prism, outline=rabo, depth=0.9, plane="XY", bevel=0.15)


def benjamim(k):
    """A gambiarra: benjamim em cima de benjamim, cheio de tomada de toda cor, soltando faísca."""
    marfim, velho, furo = lp.rgb(255, 250, 238), lp.rgb(255, 232, 170), PRETO

    def tomada(u, v, w, r):  # a cara da tomada: dois furinhos que parecem olhos e um de boca
        k("Tomada", LARANJA, lp.shape_torus, (u, v, w + 0.1), (90, 0, 0), radius=r * 1.14, tube=0.26, segments=12, tube_segments=3)
        k("Tomada", lp.rgb(120, 120, 154), lp.shape_cylinder, (u, v, w), (90, 0, 0), length=0.3, radius=r, segments=8)
        for du, dv in ((-0.42, 0.12), (0.42, 0.12), (0, -0.28)):
            k("Tomada", furo, lp.shape_dome, (u + du * r, v + dv * r, w + 0.12), (90, 0, 0), radius=r * 0.21, height=0.12, segments=6, rings=1)

    def plugue(u, v, w, giro, cor, fio, s=1.0):  # a tomada macho com o fio
        with k.no((u, v, w), (0, 0, giro), s):
            k("Plugue", cor, lp.shape_lathe, segments=8, profile=[(0, 0), (1.35, 0), (1.45, 0.5), (1.3, 1.7), (0.7, 2.9), (0.45, 3.6), (0, 3.7)])
        k("Plugue", cor, lp.shape_tube, points=curva_lisa(fio, 3), radius=0.5, segments=5, cap_rings=1)

    # a extensão laranja, no telhado, e os três andares
    k("Tomada", lp.rgb(255, 128, 34), lp.shape_box, (30.0, 2.0, 0), size=(10.5, 4.0, 7.5), bevel=0.8)
    for (u, v), giro, (a, b, c), cor in (((30.0, 8.8), 0, (9.4, 8.2, 7.4), marfim), ((30.5, 17.0), -7, (7.6, 7.0, 6.4), velho), ((29.3, 24.0), 9, (6.0, 5.6, 5.4), marfim)):
        with k.no((u, v, 0), (0, 0, giro)):
            k("Tomada", cor, lp.shape_box, size=(a, b, c), bevel=0.9, segments=2)
            tomada(0, 0.2, c / 2 + 0.05, b * 0.34)
    for u, v, w, giro, cor, fio, s in (
            (34.6, 9.0, 0.4, -90, lp.rgb(36, 196, 110), [(38.0, 9.0, 0.4), (39.4, 6.5, 0.6), (38.6, 2.0, 0.8)], 1.0),
            (25.4, 8.6, 0.4, 90, ROSA, [(22.0, 8.6, 0.4), (20.4, 6.0, 0.8), (17.0, 3.0, 0.4), (12.0, 3.4, -1.0)], 1.0),
            (34.2, 16.4, 0.2, -97, lp.rgb(60, 130, 255), [(37.4, 16.0, 0.2), (39.2, 13.4, 0.2), (39.6, 8.0, -0.6), (39.0, 2.0, -0.8)], 0.95),
            (26.9, 17.5, 0.2, 83, AMARELO, [(23.6, 17.9, 0.2), (21.6, 16.0, 0.0), (19.6, 14.0, -0.8)], 0.95),
            (32.2, 24.5, 0.0, -81, VERMELHO, [(35.4, 25.0, 0.0), (38.4, 23.4, 0.0), (40.0, 17.0, -0.8), (39.6, 6.0, -1.4)], 0.9),
            (26.4, 23.5, 0.0, 99, lp.rgb(60, 220, 214), [(23.2, 23.0, 0.0), (20.6, 21.0, 0.0), (17.5, 20.5, -0.8)], 0.9)):
        plugue(u, v, w, giro, cor, fio, s)
    # o plugue gigante escapando do benjamim, com os dois pinos à mostra
    with k.no((36.6, 27.6, 1.2), (0, 0, 24)):
        roxo = lp.rgb(176, 96, 255)
        for v in (-0.95, 0.95):
            k("Tomada", CROMO, lp.shape_capsule, (-2.2, v, 0), (0, 0, 90), length=2.6, radius=0.42, segments=6, rings=2, material=METAL)
        k("Plugue", roxo, lp.shape_lathe, (-1.0, 0, 0), (0, 0, -90), segments=10, profile=[(0, 0), (2.0, 0), (2.25, 0.6), (2.1, 2.6), (1.1, 4.4), (0.7, 5.6), (0, 5.7)])
    k("Plugue", lp.rgb(176, 96, 255), lp.shape_tube, points=curva_lisa([(39.6, 29.6, 1.2), (40.5, 28.4, 0.8), (40.3, 22.0, -0.4), (39.7, 10.0, -1.0), (39.0, 1.6, -1.0)], 3), radius=0.55,
      segments=5, cap_rings=1)
    # as faíscas e a fumacinha
    for u, v, w, raio, giro, rot in ((32.9, 26.6, 2.2, 2.3, 12, "LampA"), (25.0, 28.0, 1.6, 1.6, 30, "LampB"), (-21.6, 25.8, 2.6, 1.9, 0, "LampB"), (-36.8, 21.4, 3.4, 1.7, 24, "LampC"), (-20.6, 11.4, 4.0, 1.5, 10, "LampA")):
        k(rot, FAISCA, lp.shape_prism, (u, v, w), (0, 0, giro), outline=estrela(raio, raio * 0.36, 4), depth=0.5, plane="XY", material=NEON)
    fumaca(k, 29.0, 27.0, -0.6, 7.0, lp.rgb(150, 140, 190), giro=-6, raio=0.9)


# ------------------------------------------------------------------------------------------------- Joalheria Estrela
OURO = lp.rgb(255, 186, 92)
OURO2 = lp.rgb(222, 128, 44)
VELUDO = lp.rgb(204, 28, 62)
VELUDO2 = lp.rgb(160, 14, 50)
PEROLA = lp.rgb(255, 240, 222)


def joalheria():
    k = Frente("LetreiroJoalheria")
    cu, cv, a, b = -4.0, 14.4, 23.2, 7.7
    caixa = (cu - a - 5, cu + a + 5, cv - b - 4, cv + b + 4)

    def almofada(folga):  # a almofada: os lados murchos e as quatro pontas
        def f(u, v):
            x, y = (u - cu) / a, (v - cv) / b
            q = np.minimum(b * (0.92 + 0.2 * x * x) - np.abs(v - cv), a * (0.95 + 0.09 * y * y) - np.abs(u - cu)) - folga
            return q
        return f

    cheia = almofada(0)
    alto = lambda u, v: np.interp(cheia(u, v), [0, 0.7, 1.6, 2.4, 3.8], [0.2, 1.8, 3.0, 3.9, 4.4])  # noqa: E731
    dentro = almofada(1.5)
    k.aberta("Almofada", VELUDO2, shape_relevo, dentro=cheia, altura=lambda u, v: np.minimum(alto(u, v), 3.0), caixa=caixa, curvas=[(cheia, 0.7), (cheia, 1.6)], base=0.0,
             passo=0.4, tol=0.14)
    k.aberta("Almofada", VELUDO, shape_relevo, dentro=dentro, altura=alto, caixa=caixa, curvas=[(cheia, 2.4), (cheia, 3.8)], base=2.6, passo=0.4, tol=0.14)
    for su in (1, -1):  # as pregas que saem das pontas
        for sv in (1, -1):
            for giro, comp in ((-24, 5.0), (0, 6.6), (24, 5.0)):
                g = math.atan2(-sv * 0.62, -su) + math.radians(giro)
                pts = []
                for i in range(5):
                    u, v = cu + a * 0.97 * su + (1.6 + comp * i / 4) * math.cos(g), cv + b * 1.02 * sv + (1.6 + comp * i / 4) * math.sin(g)
                    pts.append((u, v, float(alto(np.array(u), np.array(v))) + 0.02))
                k("Almofada", VELUDO2, lp.shape_tube, points=pts, radius=[0.34, 0.3, 0.24, 0.16, 0.05], segments=3, cap_rings=1)
    with k.no((0, 0, 0), (0, 180, 0)):
        k.aberta("Almofada", VELUDO2, shape_relevo, dentro=lambda u, v: cheia(-u, v), altura=lambda u, v: np.interp(cheia(-u, v), [0, 1.5], [0.2, 2.4]),
                 caixa=(-caixa[1], -caixa[0], caixa[2], caixa[3]), curvas=[(lambda u, v: cheia(-u, v), 1.5)], base=0.0, passo=0.4, tol=0.12)
    volta_ = contornos(cheia, caixa, 0, 0.4, 0.3)[0][0]
    filete(k, "Ouro", OURO, volta_, 0.0, 0.55, segments=5, material=METAL)
    for su in (1, -1):  # as borlas das pontas
        for sv in (1, -1):
            u, v = cu + a * 1.03 * su, cv + b * 1.1 * sv
            k("Ouro", OURO, lp.shape_sphere, (u, v, 0), radius=1.05, segments=8, rings=5, material=METAL)
            k("Ouro", OURO2, lp.shape_lathe, (u + 0.5 * su, v - 0.8, 0), (0, 0, 14 * su), segments=8, profile=[(0, -3.6), (1.25, -3.5), (0.75, -0.9), (0.95, -0.5), (0, 0)])
    for u in (cu - 13, cu + 13):  # os pés dourados
        k("Ouro", OURO, lp.shape_lathe, (u, 0, -1.4), segments=8, profile=[(2.4, 0), (2.4, 0.8), (1.2, 1.6), (0.9, 4.0), (1.7, 5.6), (1.2, 7.4)], material=METAL)

    def escreve(rotulo, linhas):
        duas_linhas(k, rotulo, linhas, "PlayfairDisplaySC-Black", 4.4, OURO, lp.rgb(160, 84, 26), (VELUDO2, 0.5, 0.35), (lp.rgb(112, 8, 38), 0.6, -0.55),
                    fundo=0.85, bisel=0, espaco=1.07, fura=False, tol=0.03, folga=0.16)

    k.nome({"Pt": [("JOALHERIA", 4.3, (cu, cv + 2.7), 37, 0), ("ESTRELA", 5.0, (cu, cv - 2.9), 34, 0)],
            "En": [("STAR", 4.9, (cu, cv + 2.8), 34, 0), ("JEWELERS", 4.7, (cu, cv - 2.9), 37, 0)]}, escreve)
    # o anel gigante, em pé do lado, e a pedra que gira
    with k.no((25.6, 11.4, 0.6), (0, -20, 0)):
        k("Anel", OURO, lp.shape_torus, (0, 0, 0), (90, 0, 0), (1, 1.35, 1), radius=7.7, tube=1.25, segments=24, tube_segments=7, material=METAL)
        k("Anel", OURO2, lp.shape_lathe, (0, 8.5, 0), segments=8, profile=[(0, -1.6), (1.4, -1.4), (1.7, 0.2), (2.7, 1.8), (0, 1.8)], material=METAL)
        for g in (45, 135, 225, 315):
            c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
            k("Anel", OURO, lp.shape_tube, points=[(1.8 * c, 8.8, 1.8 * s), (3.7 * c, 11.4, 3.7 * s), (4.5 * c, 14.0, 4.5 * s), (3.9 * c, 14.7, 3.9 * s)], radius=[0.55, 0.5, 0.45, 0.4], segments=5,
              cap_rings=1, material=METAL)
        k.mexe("Pedra", (0, 13.6, 0), (0, 1, 0))
        for i, cor in enumerate((lp.rgb(96, 186, 250), lp.rgb(206, 240, 255), lp.rgb(70, 150, 250))):
            k.aberta("Pedra", cor, shape_brilhante, (0, 13.6, 0), raio=5.1, lados=9, qual=i, material=NEON if i == 0 else "")
    papagaio(k)
    # o colar de pérolas: do pescoço do papagaio, por cima do nome, até a garra do anel
    colar = curva_lisa([(-17.6, 24.8, 4.2), (-12.0, 22.4, 4.2), (-4.0, 21.6, 3.8), (4.0, 21.8, 3.6), (12.0, 23.0, 3.2), (20.6, 24.6, 2.6)], 5)
    k("Fio", OURO2, lp.shape_sweep, points=colar, radius=0.16, segments=4)
    passo = [Vector(p) for p in colar]
    comp = [0.0]
    for p, q in zip(passo, passo[1:]):
        comp.append(comp[-1] + (q - p).length)
    n = round(comp[-1] / 1.75)
    for i in range(n + 1):
        s = comp[-1] * i / n
        p = tuple(float(np.interp(s, comp, [q[j] for q in passo])) for j in range(3))
        if i % 3 == 1:
            k("Lamp" + "ABC"[i // 3 % 3], lp.rgb(255, 236, 196), lp.shape_sphere, p, radius=0.74, segments=6, rings=4, material=NEON)
        else:
            k("Perola", PEROLA, lp.shape_sphere, p, radius=0.92, segments=6, rings=4)
    # os brilhos de quatro pontas
    for u, v, w, raio, rot in ((19.0, 30.0, 3.0, 1.9, "LampA"), (32.8, 27.6, 3.4, 1.5, "LampB"), (18.6, 4.6, 3.0, 1.3, "LampC")):
        k(rot, lp.rgb(255, 236, 196), lp.shape_prism, (u, v, w), outline=estrela(raio, raio * 0.26, 4), depth=0.35, plane="XY", material=NEON)
    k.m.pivot()
    return k.m


def shape_brilhante(bm, raio, lados, qual):
    """As facetas de uma cor da pedra lapidada (0, 1 ou 2): a mesa, a coroa e a ponta de baixo."""
    def anel(r, y, giro=0.0):
        return [Vector((r * math.cos(2 * math.pi * (i + giro) / lados), y, r * math.sin(2 * math.pi * (i + giro) / lados))) for i in range(lados)]

    mesa, meio, cinta = anel(raio * 0.56, raio * 0.42, 0.5), anel(raio * 0.86, raio * 0.2), anel(raio, 0.0, 0.5)
    fundo, ponta = anel(raio * 0.5, -raio * 0.52), Vector((0, -raio * 0.98, 0))
    faces = [(0, mesa[::-1])]
    for i in range(lados):
        j, h = (i + 1) % lados, (i - 1) % lados
        faces += [(i % 3, [mesa[h], mesa[i], meio[i]]), ((i + 1) % 3, [mesa[i], meio[j], cinta[i], meio[i]]), ((i + 2) % 3, [meio[i], cinta[i], cinta[h]]),
                  ((i + 1) % 3, [cinta[h], cinta[i], fundo[i]]), ((i + 2) % 3, [cinta[i], fundo[j], ponta, fundo[i]])]
    for cor, f in faces:
        if cor == qual:
            c = sum(f, Vector()) / len(f)
            nrm = (f[1] - f[0]).cross(f[2] - f[1])
            bm.faces.new([bm.verts.new(p) for p in (f if nrm.dot(c + Vector((0, raio * 0.2, 0))) > 0 else f[::-1])]).smooth = False


def papagaio(k):
    """O papagaio madame, de pé na ponta da almofada: máscara, coroa e o pescoço cheio de pérola."""
    r = "Louro"
    verde, claro, azul, amarelo, bico = lp.rgb(64, 206, 88), lp.rgb(150, 236, 96), lp.rgb(52, 150, 255), lp.rgb(255, 220, 70), lp.rgb(255, 190, 76)
    k.mexe(r, (-21.4, 22.0, 1.0))
    with k.no((-21.4, 22.0, 1.2), (0, 16, 0)):
        for s in (1, -1):  # os pés
            k(r, lp.rgb(255, 150, 90), lp.shape_capsule, (1.0 * s, 0.3, 0.9), (90, 0, 0), length=1.2, radius=0.55, segments=6, rings=2)
        k(r, verde, lp.shape_lathe, (0, 0, 0), (-4, 0, 0), (1, 1, 0.92), segments=14, profile=[(0, 0.2), (1.9, 0.6), (3.0, 2.4), (3.05, 4.2), (2.4, 6.4), (1.9, 7.4), (0, 7.8)])
        k(r, claro, lp.shape_sphere, (0, 3.2, 1.35), radius=2.3, scale=(0.95, 1.2, 0.75), segments=10, rings=7)
        # o rabo comprido, por cima da beirada
        for u, g, cor in ((-0.9, -10, azul), (0.9, 10, azul), (0, 0, VERMELHO)):
            k(r, cor, lp.shape_capsule, (u * 1.6, -1.6, -2.4), (16, 0, g), (1, 1, 0.5), length=6.4, radius=0.75, radius2=0.95, segments=6, rings=2)
        # a cabeça, com a cara amarela, a máscara e o bicão
        k(r, verde, lp.shape_sphere, (0, 9.2, 0.2), radius=2.7, scale=(1.05, 1, 1), segments=14, rings=9)
        k(r, amarelo, lp.shape_sphere, (0, 8.7, 0.95), radius=2.2, scale=(1.05, 0.9, 0.95), segments=12, rings=7)
        k(r, bico, lp.shape_tube, points=[(0, 9.2, 2.5), (0, 9.2, 3.9), (0, 8.3, 4.8), (0, 7.2, 4.7)], radius=[1.1, 1.0, 0.72, 0.18], segments=8, cap_rings=1)
        k(r, PRETO, lp.shape_sphere, (0, 7.8, 3.2), radius=0.75, scale=(0.9, 0.7, 1.2), segments=8, rings=5)
        mascara(k, r, (0, 9.85, 0.2), 2.8, 2.1, [(-1.35, 10.0, 2.35, 1.0, -20), (1.35, 10.0, 2.35, 1.0, 20)], lado=(1.05, 1, 1), no=(-2.8, 9.9, -0.4, 0.9, 180), pupila=0.42)
        for s in (1, -1):  # a pálpebra de esnobe
            k(r, claro, lp.shape_dome, (1.35 * s, 10.42, 2.42), (52, 20 * s, 0), radius=1.08, height=0.62, segments=8, rings=2)
        # a coroinha torta
        with k.no((0.7, 11.5, 0.2), (0, 0, -14)):
            k(r, OURO, lp.shape_lathe, segments=10, profile=[(0, 0), (1.5, 0), (1.6, 0.9), (0, 0.9)], material=METAL)
            for i in range(5):
                g = 2 * math.pi * i / 5 + math.pi / 2
                k(r, OURO, lp.shape_cylinder, (1.35 * math.cos(g), 1.5, 1.35 * math.sin(g)), length=1.4, radius=0.5, radius2=0.08, segments=4, material=METAL)
        # as voltas de pérola no pescoço
        for v, raio, n in ((6.6, 2.45, 8), (5.2, 2.95, 9)):
            for i in range(n):
                g = math.radians(200 + 140 * i / (n - 1))
                k(r, PEROLA, lp.shape_sphere, (raio * math.cos(g) * 1.02, v + 0.9 * math.sin(g) + 0.5, -raio * math.sin(g) * 0.98 + 0.25), radius=0.6, segments=6, rings=3)
        # as asas: uma na cintura e a outra segurando o colar
        k(r, verde, lp.shape_tube, points=[(-2.3, 6.0, 0), (-4.7, 4.4, 0.2), (-2.9, 2.4, 1.0)], radius=[0.9, 1.0, 0.55], segments=8)
        k(r, azul, lp.shape_sphere, (-4.5, 4.0, 0.1), radius=1.2, scale=(0.9, 1.3, 0.8), segments=8, rings=6)
        k(r, verde, lp.shape_tube, points=[(2.3, 6.0, 0), (4.1, 5.0, 1.4), (4.6, 3.4, 2.8)], radius=[0.9, 1.0, 0.75], segments=8)
        k(r, VERMELHO, lp.shape_sphere, (2.7, 5.9, 0.2), radius=1.05, segments=8, rings=6)


def build():
    return [pastelaria(), quiosque(), posto(), eletronicos(), joalheria()]


if __name__ == "__main__":
    lp.run(build)
