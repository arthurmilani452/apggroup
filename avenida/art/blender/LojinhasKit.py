"""Peças que as cinco lojinhas novas dividem (Padaria, Sorveteria, Brinquedos, Arcade e Relojoaria): as medidas da fachada, as letras
de brinquedo, a parede com o vão da porta e das vitrines, a moldura, o toldo redondo e a faixa do letreiro. Não gera modelo nenhum
sozinho: quem gera são Lojinhas.py (telhados e fachadas), LojinhasItens.py e LojinhasMoveis.py.

Dois jeitos de dar as coordenadas:
  Roblox  (x, y, z), a frente para -Z, como em todo o lowpoly;
  de frente (u, v, w): como quem está na rua lê a parede: u para a DIREITA de quem olha, v para cima, w para FORA (na direção de quem
          olha). É o giro de 180 graus em Y do Roblox: x = -u, y = v, z = -w. O que tem lado certo (letra, ponteiro, cruz do controle)
          é desenhado assim, para nunca sair espelhado."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

NEON, METAL, GLASS = "Neon", "Metal", "Glass"

# ---- medidas da fachada (o contrato com a frente das lojas)
LARGURA, ALTURA = 36.0, 13.0
PORTA_U, PORTA_V = 5.0, 10.0  # vão livre: |u| <= 5, v de 0 a 10
VITRINE = (6.5, 16.5, 3.0, 10.0)  # |u| de 6,5 a 16,5, v de 3 a 10
FUNDO = 0.6  # a moldura vai de z = -0,6 a z = 0,6
TOLDO_W = 3.5  # o toldo e o letreiro avançam até z = -3,5
TOLDO_V = 10.2  # e nunca descem disto
PLACA = (24.0, 2.6)  # a faixa do letreiro
PLACA_V = 11.68  # o meio da faixa

FRENTE = Matrix.Rotation(math.pi, 4, "Y")  # (u, v, w) -> Roblox


def C(h):
    """A cor "RRGGBB"."""
    return lp.rgb(*(int(h[i:i + 2], 16) for i in (0, 2, 4)))


VIDRO = C("B0E2F8")


def em(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    """Matriz de uma peça dada de frente (u, v, w)."""
    return FRENTE @ lp.place(pos, rot, scale)


def arco(cu, cv, ru, a0, a1, n, rv=None):
    """Arco de a0 a a1 graus (n passos); volta inteira não repete o ponto. rv: o raio de pé (elipse)."""
    rv = ru if rv is None else rv
    return [(cu + ru * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cv + rv * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
            for i in range(n + (abs(a1 - a0) < 360))]


def ret(u0, u1, v0, v1, r=0.0, passos=2):
    """Retângulo de cantos redondos."""
    return lp.rounded_outline([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], r, passos) if r else [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def junta(m, nome, cor, forma, matriz=None, mat="", **kw):
    """Como o Model.add, sem o recalc_face_normals: as formas daqui já nascem viradas para fora, e nas abertas (sem a face que encosta
    na parede) o recalc do Blender não sabe qual é o lado de fora e às vezes vira a peça do avesso."""
    tmp = bmesh.new()
    forma(tmp, **kw)
    for v in [v for v in tmp.verts if not v.link_faces]:  # sobras das formas abertas
        tmp.verts.remove(v)
    if matriz is not None:
        bmesh.ops.transform(tmp, matrix=matriz, verts=tmp.verts)
    chave = (lp.hexcolor(cor), mat) + ((nome,) if nome in m.own else ())
    grupo = m.groups.setdefault(chave, None) or {"label": nome, "labels": set(), "color": cor, "material": mat, "bm": bmesh.new()}
    m.groups[chave] = grupo
    grupo["labels"].add(nome)
    malha = bpy.data.meshes.new("tmp")
    tmp.to_mesh(malha)
    tmp.free()
    grupo["bm"].from_mesh(malha)
    bpy.data.meshes.remove(malha)


# ------------------------------------------------------------------------------------------------- formas novas
def shape_placa(bm, contorno, fundo, borda=0.0, afina=None, costas=True):
    """Contorno (u, v) com espessura `fundo` (w de 0 a fundo), a borda da frente chanfrada `borda` para dentro. costas=False: sem a
    face de trás (o que encosta numa parede)."""
    pts = [Vector((u, v)) for u, v in contorno]
    if sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    n = len(pts)
    baixo = [bm.verts.new((p.x, p.y, 0.0)) for p in pts]
    aneis = [baixo]
    if borda > 0:
        aneis.append([bm.verts.new((p.x, p.y, fundo - borda)) for p in pts])
        dentro = []
        for i, p in enumerate(pts):
            d1, d2 = (p - pts[i - 1]).normalized(), (pts[(i + 1) % n] - p).normalized()
            n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x))
            m = (n1 + n2)
            m = m / max(m.dot(n1), 0.35) if m.length > 1e-6 else n1
            dentro.append(p + m * borda)
        aneis.append([bm.verts.new((p.x, p.y, fundo)) for p in dentro])
    else:
        aneis.append([bm.verts.new((p.x, p.y, fundo)) for p in pts])
    for a, b in zip(aneis, aneis[1:]):
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(aneis[-1])
    if costas:
        bm.faces.new(list(reversed(baixo)))
    # a face da frente fica com a sombra só dela (como no shape_slab): a borda não puxa a normal dos cantos


def shape_moldura(bm, fora, dentro, w0, w1, borda=0.0, costas=True):
    """Anel entre dois contornos (u, v) com o mesmo número de pontos, de w0 (trás) a w1 (frente). borda: quanto a frente
    afina de cada lado (parte da largura). costas=False: aberta atrás."""
    n = len(fora)

    def anel(pts, w):
        return [bm.verts.new((u, v, w)) for u, v in pts]

    def mistura(a, b, t):
        return [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(a, b)]

    if borda > 0:  # os lados já nascem inclinados: parece redonda sem gastar mais uma volta de triângulos
        voltas = [anel(fora, w0), anel(mistura(fora, dentro, borda), w1), anel(mistura(fora, dentro, 1 - borda), w1), anel(dentro, w0)]
    else:
        voltas = [anel(fora, w0), anel(fora, w1), anel(dentro, w1), anel(dentro, w0)]
    for a, b in zip(voltas, voltas[1:] + (voltas[:1] if costas else [])):
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((a[k], a[k2], b[k2], b[k]))


def shape_grade(bm, linhas, fechada=False, tampa0=False, tampa1=False, para=None):
    """Superfície por linhas de pontos (todas do mesmo tamanho): cada par de linhas vira uma fila de quadrados. fechada: a linha dá a
    volta. tampa0 / tampa1: fecha a primeira / a última linha. para: o lado para onde as
    faces olham, no todo (sem ele, vale a ordem das linhas)."""
    vs = [[bm.verts.new(p) for p in linha] for linha in linhas]
    n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for k in range(n if fechada else n - 1):
            k2 = (k + 1) % n
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if tampa0:
        bm.faces.new(list(reversed(vs[0])))
    if tampa1:
        bm.faces.new(vs[-1])
    if para is not None:
        bm.normal_update()
        if sum((f.normal * f.calc_area()).dot(Vector(para)) for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))


# ------------------------------------------------------------------------------------------------- letras de brinquedo
# cada letra: (largura, traços); traço = (pontos, fechado?) na linha do meio, num quadro de 0 a 1 (u para a direita, v para cima).
# As pontas são redondas, como letra de balão; o canto vivo é feito de dois traços.
def _o(cu=.5, cv=.5, ru=.5, rv=.5, n=10):
    return (arco(cu, cv, ru, 15, 375, n, rv), True)


def _til(cu):
    return ([(cu - .36, 1.27), (cu - .17, 1.4), (cu + .12, 1.27), (cu + .34, 1.4)], False)


_A = [([(0, 0), (.5, 1)], False), ([(.5, 1), (1, 0)], False), ([(.22, .32), (.78, .32)], False)]
_P = [([(0, 0), (0, 1)], False), ([(0, 1), *arco(.5, .72, .5, 90, -90, 5, .28), (0, .44)], False)]
_R = [([(0, 0), (0, 1)], False), ([(0, 1), *arco(.5, .73, .48, 90, -90, 5, .27), (0, .46)], False), ([(.5, .46), (1, 0)], False)]
LETRAS = {
    "A": (.86, _A),
    "Ã": (.86, _A + [_til(.5)]),
    "C": (.8, [(arco(.55, .5, .55, 52, 308, 9, .5), False)]),
    "D": (.82, [([(0, 0), (0, 1)], False), ([(0, 1), *arco(.4, .5, .6, 90, -90, 7, .5), (0, 0)], False)]),
    "E": (.68, [([(1, 1), (0, 1)], False), ([(0, 1), (0, 0)], False), ([(0, 0), (1, 0)], False), ([(0, .5), (.82, .5)], False)]),
    "G": (.86, [([*arco(.52, .5, .52, 52, 340, 9, .5), (1.0, .46)], False), ([(1.0, .46), (.62, .46)], False)]),
    "I": (.0, [([(0, 0), (0, 1)], False)]),
    "J": (.6, [([(1, 1), *arco(.5, .32, .5, 0, -160, 6, .32)], False)]),
    "L": (.64, [([(0, 1), (0, 0)], False), ([(0, 0), (1, 0)], False)]),
    "O": (.86, [_o()]),
    "P": (.74, _P),
    "R": (.76, _R),
    "S": (.72, [([*arco(.5, .75, .46, 38, 250, 6, .25), *arco(.5, .25, .5, 70, -142, 6, .25)], False)]),
    "U": (.78, [([(0, 1), *arco(.5, .42, .5, 180, 360, 7, .42), (1, 1)], False)]),
    "-": (.38, [([(0, .46), (1, .46)], False)]),
    # as que só o inglês usa (NomesIngles.py)
    "B": (.74, [([(0, 0), (0, 1)], False), ([(0, 1), *arco(.46, .75, .48, 90, -90, 5, .25), (0, .5)], False),
                ([(.46, .5), *arco(.5, .25, .5, 90, -90, 5, .25), (0, 0)], False)]),
    "H": (.76, [([(0, 0), (0, 1)], False), ([(1, 0), (1, 1)], False), ([(0, .5), (1, .5)], False)]),
    "T": (.72, [([(0, 1), (1, 1)], False), ([(.5, 1), (.5, 0)], False)]),
    "W": (1.12, [([(0, 1), (.26, 0)], False), ([(.26, 0), (.5, .8)], False), ([(.5, .8), (.74, 0)], False), ([(.74, 0), (1, 1)], False)]),
    "&": (.92, [([(1, 0), (0.3, 0.62), (0.2, 0.82), (0.34, 0.99)], False),
                  ([(0.34, 0.99), (0.54, 0.99), (0.66, 0.82), (0.56, 0.64), (0.16, 0.4), (0.03, 0.2), (0.16, 0.02), (0.44, -0.01), (0.72, 0.12), (0.92, 0.42)], False)]),
}


def _lados(pts, fechado, meia):
    """Os dois lados de um traço de meia largura `meia` (dobra em esquadria)."""
    n = len(pts)
    ps = [Vector(p) for p in pts]
    esq, dir_ = [], []
    for i in range(n):
        antes = ps[i] - ps[i - 1] if (i > 0 or fechado) else ps[1] - ps[0]
        depois = ps[(i + 1) % n] - ps[i] if (i < n - 1 or fechado) else ps[-1] - ps[-2]
        a, b = antes.normalized(), depois.normalized()
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x))
        m = na + nb
        m = m / max(m.dot(na), 0.6)
        esq.append(ps[i] + m * meia)
        dir_.append(ps[i] - m * meia)
    return esq, dir_


def shape_traco(bm, pts, fechado, larg, fundo, afina=0.82, ponta=4, plano=False):
    """Um traço de letra: de costas abertas (encosta na placa), a frente em w = fundo um pouco mais fina que o pé (afina): a
    beirada inclinada pega luz e a letra parece inchada. plano: só a frente, para o letreiro pequeno."""
    camadas = []
    for w, meia in ((0.0, larg / 2), (fundo, larg / 2 * afina)):
        esq, dir_ = _lados(pts, fechado, meia)
        if fechado:
            camadas.append(([bm.verts.new((p.x, p.y, w)) for p in esq], [bm.verts.new((p.x, p.y, w)) for p in dir_]))
            continue
        fim, comeco = [], []
        ps = [Vector(p) for p in pts]
        for centro, lado, saida in ((ps[-1], esq[-1], fim), (ps[0], dir_[0], comeco)):
            r = lado - centro
            for k in range(1, ponta):
                a = -math.pi * k / ponta
                saida.append(centro + Vector((r.x * math.cos(a) - r.y * math.sin(a), r.x * math.sin(a) + r.y * math.cos(a))))
        volta = esq + fim + list(reversed(dir_)) + comeco
        camadas.append(([bm.verts.new((p.x, p.y, w)) for p in volta], len(esq), len(fim)))
    if fechado:
        (e0, d0), (e1, d1) = camadas
        n = len(e0)
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((d1[k], d1[k2], e1[k2], e1[k]))
            if plano:
                continue
            bm.faces.new((e0[k2], e0[k], e1[k], e1[k2]))
            bm.faces.new((d0[k], d0[k2], d1[k2], d1[k]))
        return
    (a, n, c), (b, _, _) = camadas
    t = len(a)
    for k in range(0 if plano else t):
        k2 = (k + 1) % t
        bm.faces.new((a[k2], a[k], b[k], b[k2]))
    direita = [b[n + c + n - 1 - i] for i in range(n)]
    for i in range(n - 1):
        bm.faces.new((direita[i], direita[i + 1], b[i + 1], b[i]))
    bm.faces.new([direita[n - 1], *reversed(b[n:n + c]), b[n - 1]])
    bm.faces.new([b[0], *reversed(b[n + c + n:]), direita[0]])


def medir(texto, alt, larg, vao, pares=None):
    """A largura do texto e o começo de cada letra: [(letra, u)]. pares: {"LO": quanto a mais (ou a menos) entre as duas}."""
    u, out = 0.0, []
    for ch, depois in zip(texto, texto[1:] + " "):
        if ch == " ":
            u += alt * 0.34
            continue
        w = LETRAS[ch][0] * alt
        out.append((ch, u))
        u += w + larg + vao + (pares or {}).get(ch + depois, 0.0)
    return u - vao, out


def letras(m, texto, alt, pos=(0, 0, 0), larg=None, vao=None, fundo=.3, cor=None, cores=None, rotulo="Letra", material="", pulo=None,
           afina=.82, estica=1.0, serifa=0.0, ponta=3, plano=False, pares=None):
    """Escreve `texto` de frente, com o meio em pos (u, v, w): alt é a altura da letra maiúscula, larg a largura do traço. cores: uma
    por letra (em roda). pulo(i): (subida, giro em graus) da letra i. serifa: o meio comprimento dos pezinhos das letras
    retas. pares: o ajuste do espaço de cada par (medir). Devolve [(letra, u do meio dela)]."""
    larg = alt * .27 if larg is None else larg
    vao = alt * .13 if vao is None else vao
    total, lista = medir(texto, alt, larg, vao, pares)
    pe = fundo - .036  # o traço mais alto (o quarto) fica em fundo
    linha = alt - larg  # a altura da linha do meio do traço
    for i, (ch, u0) in enumerate(lista):
        w, tracos = LETRAS[ch]
        w *= alt
        sobe, gira = pulo(i) if pulo else (0.0, 0.0)
        c = cores[i % len(cores)] if cores else cor
        meio = u0 + larg / 2 + w / 2
        mat = em((pos[0] + (meio - total / 2) * estica, pos[1] + sobe, pos[2]), (0, 0, gira), (estica, 1, 1))
        for t, (pts, fechado) in enumerate(tracos):
            fundo = pe + .012 * t  # cada traço um tiquinho mais alto: onde dois se cruzam, as frentes não ficam no mesmo plano
            q = [(p[0] * w - w / 2, p[1] * linha - linha / 2) for p in pts]
            junta(m, rotulo, c, shape_traco, mat, material, pts=q, fechado=fechado, larg=larg, fundo=fundo, afina=afina, ponta=ponta, plano=plano)
            if serifa and not fechado:
                for p, outro in ((q[0], q[1]), (q[-1], q[-2])):  # a haste reta leva dos dois lados; a perna inclinada, só no chão
                    reto = abs(p[0] - outro[0]) < 1e-3 or p[1] < outro[1] - abs(p[0] - outro[0])
                    if reto and abs(abs(p[1]) - linha / 2) < 1e-3:
                        junta(m, rotulo, c, shape_placa, mat @ lp.place((p[0], p[1], 0)), material,
                              contorno=ret(-serifa, serifa, -larg * .3, larg * .3), fundo=fundo + .006, costas=False)
    return [(ch, pos[0] + (u0 + larg / 2 + LETRAS[ch][0] * alt / 2 - total / 2) * estica) for ch, u0 in lista]


# ------------------------------------------------------------------------------------------------- fachada
def caixa(m, nome, cor, u0, u1, v0, v1, w0, w1, r=0.0, mat="", seg=1):
    """Caixa dada de frente, de (u0, v0, w0) a (u1, v1, w1), de quinas chanfradas r."""
    m.add(nome, cor, lp.shape_box, em(((u0 + u1) / 2, (v0 + v1) / 2, (w0 + w1) / 2)), mat, size=(u1 - u0, v1 - v0, w1 - w0), bevel=r,
          segments=seg)


def placa(m, nome, cor, contorno, w0, w1, borda=0.0, pos=(0, 0), giro=0.0, mat="", costas=False):
    """Um contorno (u, v) de w0 a w1, de frente."""
    junta(m, nome, cor, shape_placa, em((pos[0], pos[1], w0), (0, 0, giro)), mat, contorno=contorno, fundo=w1 - w0, borda=borda, costas=costas)


def bloco(m, nome, cor, u0, u1, v0, v1, w0, w1, r=.1, mat=""):
    """Caixa encostada na parede: sem a face de trás, com a borda da frente chanfrada."""
    placa(m, nome, cor, ret(u0, u1, v0, v1), w0, w1, borda=r, mat=mat)


def bola(m, nome, cor, r, pos, escala=(1, 1, 1), giro=(0, 0, 0), seg=8, aneis=5, mat=""):
    m.add(nome, cor, lp.shape_sphere, em(pos, giro), mat, radius=r, segments=seg, rings=aneis, scale=escala)


def meia_bola(m, nome, cor, r, pos, alto=None, escala=None, seg=8, aneis=2, mat=""):
    """Meia bola que sai da parede (o topo em +w), aberta atrás. escala: (u, w, v)."""
    junta(m, nome, cor, shape_torno, em(pos, (90, 0, 0), escala), mat, perfil=lp.dome_profile(r, alto, aneis)[1:], seg=seg)


def parede(m, cor, nome="Parede", rodape=None, alto_rodape=2.4):
    """A parede inteira com os três vãos: verga, peitoris e os quatro pilares entre os vãos, de w = -0,6 a 0,6. rodape: a cor da
    faixa de baixo, que sai um pouco da parede."""
    a, b, v0, v1 = VITRINE
    caixa(m, nome, cor, -LARGURA / 2, LARGURA / 2, v1, ALTURA - .1, -FUNDO, FUNDO - .1)
    for s in (-1, 1):
        lado = lambda p, q: tuple(sorted((s * p, s * q)))  # noqa: E731
        caixa(m, nome, cor, *lado(PORTA_U, LARGURA / 2), 0, v0, -FUNDO, FUNDO - .1)
        caixa(m, nome, cor, *lado(PORTA_U, a), v0, v1, -FUNDO, FUNDO - .1)
        caixa(m, nome, cor, *lado(b, LARGURA / 2), v0, v1, -FUNDO, FUNDO - .1)
        if rodape:
            bloco(m, "Rodape", rodape, *lado(PORTA_U + .1, LARGURA / 2), 0, alto_rodape, FUNDO - .1, FUNDO + .15, .12)


def vitrine(m, cor, canto=.5, larg=.55, passos=2, peitoril=None, mat=""):
    """As duas vitrines: a moldura (de cantos redondos por dentro, com o raio `canto`; por fora ela tapa os cantos do vão de 10 x 7), o
    vidro no meio da parede e o peitoril."""
    a, b, v0, v1 = VITRINE
    for s in (-1, 1):
        cu = s * (a + b) / 2
        lu, lv = (b - a) / 2, (v1 - v0) / 2
        fora = lp.rounded_outline([(-lu - larg, -lv - larg), (lu + larg, -lv - larg), (lu + larg, lv + .18), (-lu - larg, lv + .18)], larg * .9, passos)
        li, lj = lu - .16, lv - .16  # um pouco para dentro do vão: tapa a quina da parede (a moldura abre para a frente)
        dentro = lp.rounded_outline([(-li, -lj), (li, -lj), (li, lj), (-li, lj)], canto, passos)
        junta(m, "Moldura", cor, shape_moldura, em((cu, (v0 + v1) / 2, 0)), mat, fora=fora, dentro=dentro, w0=-FUNDO, w1=FUNDO + .3, borda=.24)
        m.add("Vidro", VIDRO, lp.shape_box, em((cu, (v0 + v1) / 2, 0)), GLASS, size=(b - a, v1 - v0, .12))
        if peitoril:
            bloco(m, "Peitoril", peitoril, cu - lu - .8, cu + lu + .8, v0 - .75, v0 - .32, FUNDO - .1, FUNDO + .75, .14)


def portal(m, cor, larg=.85, w=.95, mat="", nome="Portal", base=None):
    """O portal da porta: dois pilares redondos por fora do vão de 10 x 10 e a verga em cima (escondida pelo toldo)."""
    for s in (-1, 1):
        contorno = lp.rounded_outline([(-larg / 2, -FUNDO), (larg / 2, -FUNDO), (larg / 2, w), (-larg / 2, w)], [0, 0, larg * .42, larg * .42], 2)
        m.add(nome, cor, lp.shape_prism, em((s * (PORTA_U + larg / 2 + .02), 5.15, 0)), mat, outline=contorno, depth=10.3, plane="XZ")
        if base:
            bloco(m, "Base", base, *sorted((s * (PORTA_U + .02), s * (PORTA_U + larg + .1))), 0, 1.0, .2, w + .16, .12)
    caixa(m, nome, cor, -PORTA_U - larg, PORTA_U + larg, PORTA_V + .02, PORTA_V + .7, -FUNDO, w - .1, 0, mat)


def quarto(n=4, w0=.55, w1=TOLDO_W - .8, v0=11.2, v1=12.75):
    """O perfil do toldo redondo: um quarto de elipse, da beirada da frente (w1, v0) até a parede (w0, v1)."""
    return [(w0 + (w1 - w0) * math.cos(math.pi / 2 * k / n), v0 + (v1 - v0) * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]


def meia_lua(meia, alto, n=5):
    """Uma onda da franja: a meia lua para baixo, em contorno (u, v) a partir de v = 0."""
    return [(meia * math.cos(math.pi + math.pi * k / n), alto * math.sin(math.pi + math.pi * k / n)) for k in range(n + 1)]


def toldo(m, cores, faixas, perfil=None, u=17.45, franja=None, escondido=11.6, nomes=("Toldo", "Toldo2", "Toldo3", "Toldo4"), beira=.34,
          fundo_cor=None):
    """O toldo redondo que atravessa a fachada, de -u a u, em `faixas` listras das `cores` em roda. perfil: a linha de cima, da frente
    para a parede. franja(k, meia): o contorno pendurado na listra k, a partir de v = 0 para baixo (só onde o letreiro não esconde:
    |u| > escondido); a beirada mais baixa fica em TOLDO_V."""
    perfil = perfil or quarto()
    wf, vf = perfil[0]
    passo = 2 * u / faixas
    for k in range(faixas):
        a, b = -u + k * passo, -u + (k + 1) * passo
        i = k % len(cores)
        linhas = [(wf, vf - beira)] + perfil
        junta(m, nomes[i], cores[i], shape_grade, FRENTE, linhas=[[(a, v, w), (b, v, w)] for w, v in linhas])
        if franja and (abs(a + b) / 2 > escondido):
            f = franja(k, passo / 2)
            junta(m, nomes[i], cores[i], shape_placa, em(((a + b) / 2, vf - beira, wf - .1)), contorno=f, fundo=.12, costas=True)
    # por baixo e dos lados: uma cor só
    cor = fundo_cor or cores[0]
    nome = nomes[cores.index(cor)] if cor in cores else "Forro"
    junta(m, nome, cor, shape_grade, FRENTE, linhas=[[(-u, vf - beira, .3), (u, vf - beira, .3)], [(-u, vf - beira, wf), (u, vf - beira, wf)]])
    for s in (-1, 1):
        lado = [(vf - beira, .3), (vf - beira, wf)] + [(v, w) for w, v in perfil] + [(perfil[-1][1], .3)]
        junta(m, nome, cor, shape_leque, FRENTE, pontos=[(s * u, v, w) for v, w in lado], para=(s, 0, 0))


def shape_leque(bm, pontos, para):
    """Uma face só, virada para `para`."""
    f = bm.faces.new([bm.verts.new(p) for p in pontos])
    f.normal_update()
    if f.normal.dot(Vector(para)) < 0:
        f.normal_flip()


def contorno_placa(canto=.6, passos=3):
    return ret(-PLACA[0] / 2, PLACA[0] / 2, -PLACA[1] / 2, PLACA[1] / 2, canto, passos)


PLACA_W = TOLDO_W - .34  # a cara da placa do nome; a borda e as letras vão daí até TOLDO_W


def letreiro(m, texto, fundo_cor, borda_cor, contorno=None, alt=1.5, mat_borda="", espessura=.42, frente=0.0, lingua="", **kw):
    """A faixa do letreiro (24 x 2,6) na frente do toldo: a placa com a borda em relevo e o nome em letras 3D por cima. Os extras de kw
    vão para letras(). frente, lingua: a placa de outro idioma (NomesIngles.py), que cobre a de sempre: a cara dela fica `frente` studs
    para fora e os rótulos terminam em `lingua`."""
    contorno = ccw(contorno or contorno_placa())
    w1 = PLACA_W + frente
    placa(m, "Placa" + lingua, fundo_cor, contorno, w1 - espessura, w1, pos=(0, PLACA_V), costas=True)
    dentro = _encolhe(contorno, .26)
    junta(m, "Borda" + lingua, borda_cor, shape_moldura, em((0, PLACA_V, 0)), mat_borda, fora=contorno, dentro=dentro, w0=w1 - .06, w1=w1 + .22, borda=.25)
    return nome(m, texto, alt, kw.pop("pos", (0, 0)), frente, lingua, **kw)


def nome(m, texto, alt, pos=(0, 0), frente=0.0, lingua="", **kw):
    """Só as letras do nome, pregadas na cara da placa, numa peça só delas: Letra<lingua>."""
    m.separate("Letra" + lingua)
    m.letreiro = letras(m, texto, alt, (pos[0], PLACA_V + pos[1], PLACA_W + frente - .02), fundo=.36, rotulo="Letra" + lingua, **kw)
    return m.letreiro


def ccw(pts):
    """O contorno no sentido em que a frente olha para fora."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return list(pts) if area > 0 else list(reversed(pts))


def _encolhe(pts, d):
    """O contorno d para dentro (o mesmo número de pontos)."""
    ps = [Vector(p) for p in pts]
    n = len(ps)
    sinal = 1 if sum(a.x * b.y - b.x * a.y for a, b in zip(ps, ps[1:] + ps[:1])) > 0 else -1
    out = []
    for i in range(n):
        a, b = (ps[i] - ps[i - 1]).normalized(), (ps[(i + 1) % n] - ps[i]).normalized()
        na, nb = Vector((-a.y, a.x)) * sinal, Vector((-b.y, b.x)) * sinal
        k = na + nb
        out.append(tuple(ps[i] + k / max(k.dot(na), .5) * d))
    return out


def shape_almofada(bm, contorno, w0, w1, borda, passos=2, costas=True):
    """Contorno (u, v) de w0 a w1 com a borda da frente e a de trás redondas (raio borda): o volume gordinho do controle, do pé
    do robô, da tábua. O contorno tem de ser largo o bastante para a borda. costas=False: de trás reto e aberto (encosta no chão)."""
    contorno = ccw(contorno)
    aneis = []
    if not costas:
        aneis.append([bm.verts.new((u, v, w0)) for u, v in contorno])
    for lado in (0, 1) if costas else (1,):
        for k in range(passos + 1):
            a = math.pi / 2 * (k / passos if lado == 0 else 1 - k / passos)
            d = borda * (1 - math.sin(a))
            w = w0 + borda * (1 - math.cos(a)) if lado == 0 else w1 - borda * (1 - math.cos(a))
            aneis.append([bm.verts.new((u, v, w)) for u, v in (_encolhe(contorno, d) if d > 1e-6 else contorno)])
    n = len(contorno)
    for a, b in zip(aneis, aneis[1:]):
        for k in range(n):
            k2 = (k + 1) % n
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bm.faces.new(aneis[-1])
    if costas:
        bm.faces.new(list(reversed(aneis[0])))


def suave(pts, n=3):
    """Curva fechada que passa pelos pontos (Catmull-Rom), n trechos entre cada dois."""
    out = []
    t = len(pts)
    for i in range(t):
        p0, p1, p2, p3 = (Vector(pts[(i + k) % t]) for k in (-1, 0, 1, 2))
        for k in range(n):
            x = k / n
            out.append(tuple(.5 * (2 * p1 + (p2 - p0) * x + (2 * p0 - 5 * p1 + 4 * p2 - p3) * x * x + (3 * p1 - p0 - 3 * p2 + p3) * x ** 3)))
    return out


def shape_torno(bm, perfil, seg, base=False, topo=True):
    """Como o shape_lathe, com o fundo aberto (base=False): o que nasce de dentro de outra peça ou do chão não gasta a tampa."""
    aneis = [[bm.verts.new((r * math.cos(2 * math.pi * i / seg), y, -r * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
             if r > 1e-6 else [bm.verts.new((0, y, 0))] for r, y in perfil]
    for a, b in zip(aneis, aneis[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    if base and len(aneis[0]) > 1:
        bm.faces.new(list(reversed(aneis[0])))
    if topo and len(aneis[-1]) > 1:
        bm.faces.new(aneis[-1])


def torno(m, nome, cor, perfil, pos=(0, 0, 0), giro=(0, 0, 0), seg=12, mat="", deitado=False, escala=None, base=False, topo=True, matriz=None):
    """Torno (raio, altura) de pé ou, deitado=True, com o eixo saindo da parede (a altura vira w). matriz: o frame em que pos vale (no
    lugar do FRENTE)."""
    lugar = em(pos, giro, escala) if matriz is None else matriz @ lp.place(pos, giro, escala)
    junta(m, nome, cor, shape_torno, lugar @ Matrix.Rotation(math.pi / 2, 4, "X") if deitado else lugar, mat, perfil=perfil, seg=seg,
          base=base, topo=topo)


def cano(m, nome, cor, pts, r, seg=6, mat="", pontas=1):
    """Tubo de pontas redondas por pontos (u, v, w)."""
    m.add(nome, cor, lp.shape_tube, FRENTE, mat, points=pts, radius=r, segments=seg, cap_rings=pontas)


def cornija(m, cor, v0=12.45, v1=13.0, w=.95, mat="", nome="Cornija"):
    """A beirada redonda no alto da parede."""
    perfil = [(-FUNDO, v0), (w - .3, v0), (w - .06, v0 + .12), (w, (v0 + v1) / 2), (w - .06, v1 - .12), (w - .3, v1), (-FUNDO, v1)]
    m.add(nome, cor, lp.shape_prism, em(), mat, outline=perfil, depth=LARGURA, plane="ZY")


def estrela(r1, r2, n=5, a0=90):
    return [((r1 if k % 2 == 0 else r2) * math.cos(math.radians(a0 + 180 * k / n)), (r1 if k % 2 == 0 else r2) * math.sin(math.radians(a0 + 180 * k / n)))
            for k in range(2 * n)]


def engrenagem(r, dentes, fundo=.2, topo=.42):
    """Contorno de engrenagem: `dentes` dentes de altura fundo * r."""
    out = []
    for k in range(dentes):
        for f, q in ((-.5, r * (1 - fundo)), (-topo / 2, r), (topo / 2, r), (.5 - .02, r * (1 - fundo))):
            a = 2 * math.pi * (k + f) / dentes
            out.append((q * math.cos(a), q * math.sin(a)))
    return out
