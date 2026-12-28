"""A ONDA BRABA (em inglês, WILD WAVE), a loja de surf da zona 2: aqui quem compra prancha é tubarão, e quem devia nadar anda de boia.

  TelhadoSurf    a onda gigante quebrando em cima da loja e o tubarão de óculos escuros surfando de boia de braço (Tubarao balança)
  FachadaSurf    tábuas pintadas de quiosque, duas pranchas de coluna, o nome num pranchão mordido e, na areia da calçada, o caramelo enterrado até o
                 pescoço com o siri beliscando o dedão
  SalaSurf       a sala dentro da onda: as pranchas que o tubarão foi comendo, o painel de tirar foto com a cara do pombo, a preguiça na rede, as roupas de
                 borracha (uma tem oito mangas e outra tem gente dentro) e, na escotilha, o polvo de cara no vidro esperando a dele
  MesaoSurf      o balcão é um pranchão em cima de duas caixas térmicas (alguém mora numa delas); o pelicano guarda a gorjeta no bico
  VivoSurf       a Ciranda: o tubarãozinho de guardanapo atrás dos três peixinhos
  RackPranchas   cinco pranchas, das quais uma é peixe-espada e outra é tábua de passar roupa
  AraraBoias     as boias penduradas e o siri que enche tudo no pulmão
  PeDePato, PranchaTubarao, ConchaPerola

Rodar: python3 avenida/art/blender/build_all.py LojaSurf"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
import LojasNovasKit as nk  # noqa: E402
from LojasNovasKit import BALCAO_D, METAL, OLHO, TINTA, H, X, Z0, Z1, Casca, bolhas, fk, malha, oval, parede, passo, rect, roda, rua, soft, volta  # noqa: E402

LOJA = "Surf"
rgb = lp.rgb
AREIA, AREIA2, PESSEGO = rgb(246, 210, 142), rgb(220, 174, 106), rgb(255, 214, 164)
MAR, MAR2, AQUA, ESPUMA = rgb(34, 138, 200), rgb(24, 82, 146), rgb(96, 204, 206), rgb(232, 246, 255)
AMARELO, CORAL, CORAL2, ROSA = rgb(255, 206, 62), rgb(255, 108, 80), rgb(168, 40, 52), rgb(255, 128, 162)
MADEIRA, MADEIRA2, CREME = rgb(202, 136, 78), rgb(136, 84, 52), rgb(250, 230, 188)
TUBA, TUBA2, ROXO, OURO = rgb(112, 140, 172), rgb(70, 92, 126), rgb(150, 104, 206), rgb(255, 190, 56)


# ------------------------------------------------------------------------------------------------- o que se repete
def prancha(comp, larg, n=5, bico=2.4, rabo=4.0, ponta=.72):
    """O contorno de uma prancha deitada em x, com o bico em +x: n pontos em cada metade de cada lado."""
    def h(x):
        t = 2 * x / comp
        return larg / 2 * max(0.0, 1 - abs(t) ** (bico if t > 0 else rabo)) ** (ponta if t > 0 else .6)
    xs = [comp / 2 * math.sin(math.pi / 2 * i / n) for i in range(-n, n + 1)]
    return [(x, -h(x)) for x in xs] + [(x, h(x)) for x in xs[-2:0:-1]]


def em_pe(o):
    """O contorno deitado em x fica de pé (a ponta para cima)."""
    return [(-y, x) for x, y in o]


def mordida(o, cx, cy, r, dentes=3):
    """Tira do contorno `o` (anti-horário) o que está dentro do círculo e põe no lugar a beirada de uma dentada."""
    n = len(o)
    dentro = [math.hypot(x - cx, y - cy) < r for x, y in o]
    if not any(dentro):  # a dentada cabe entre dois pontos: divide o lado mais perto
        i = min(range(n), key=lambda k: math.hypot((o[k][0] + o[(k + 1) % n][0]) / 2 - cx, (o[k][1] + o[(k + 1) % n][1]) / 2 - cy))
        a, b = o[i], o[(i + 1) % n]
        o = o[:i + 1] + [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)] + o[i + 1:]
        n, dentro = n + 1, [k == i + 1 for k in range(n + 1)]
    i0 = next(i for i in range(n) if not dentro[i - 1] and dentro[i])
    o, dentro = o[i0:] + o[:i0], dentro[i0:] + dentro[:i0]
    k = next(i for i in range(n) if not dentro[i])

    def corta(a, b):  # onde o lado a -> b (a fora, b dentro) entra no círculo
        for i in range(24):
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            a, b = (a, m) if math.hypot(m[0] - cx, m[1] - cy) < r else (m, b)
        return a
    p, q = corta(o[-1], o[0]), corta(o[k], o[k - 1])
    a0, a1 = math.atan2(p[1] - cy, p[0] - cx), math.atan2(q[1] - cy, q[0] - cx)
    while a1 > a0:
        a1 -= 2 * math.pi
    arco = [(cx + r * f * math.cos(a), cy + r * f * math.sin(a)) for i in range(1, 2 * dentes) for a, f in ((a0 + (a1 - a0) * i / (2 * dentes), 1.1 if i % 2 else .86),)]
    return [p, *arco, q] + o[k:]


def tabua(k, label, cor, o, grossa=.3, pos=(0, 0, 0), rot=(0, 0, 0), chanfro=.0):
    """Uma prancha encostada: a frente e a beirada, sem as costas."""
    q = k.at(pos, rot)
    o = nk.ccw(o)
    n = len(o)
    if chanfro:
        cx, cy = sum(p[0] for p in o) / n, sum(p[1] for p in o) / n
        raio = max(math.hypot(x - cx, y - cy) for x, y in o)
        d = [(x - (x - cx) / raio * chanfro * 1.6, y - (y - cy) / raio * chanfro * 1.6) for x, y in o]
    else:
        d = o
    q.faces(label, cor, [[(*o[i], 0), (*o[(i + 1) % n], 0), (*d[(i + 1) % n], grossa), (*d[i], grossa)] for i in range(n)])
    q.faces(label, cor, [[(x, y, grossa) for x, y in d]])
    return q.at((0, 0, grossa + .012))


def listra(q, label, cor, comp, larg, y0, y1, a=-1.0, b=1.0, n=6, **kw):
    """Uma listra ao longo de uma prancha de pé (y0 e y1: partes da meia largura), de a até b (partes do meio comprimento)."""
    def h(t):
        return larg / 2 * max(0.0, 1 - abs(t) ** (kw.get("bico", 2.4) if t > 0 else kw.get("rabo", 4.0))) ** (kw.get("ponta", .72) if t > 0 else .6)
    ts = passo(a, b, n)
    q.faces(label, cor, [[(h(s) * y0, s * comp / 2, 0), (h(s) * y1, s * comp / 2, 0), (h(t) * y1, t * comp / 2, 0), (h(t) * y0, t * comp / 2, 0)] for s, t in zip(ts, ts[1:])])


def boia(k, label, cores, R, r, seg=12, frente=4, pos=(0, 0, 0), rot=(0, 0, 0), falta=(), corte=None):
    """Um anel em pé que olha para +z, só com a metade da frente: cores = uma lista que se alterna em volta, ou uma função (i, j) -> (rótulo, cor).
    falta: os pedaços que não existem (a dentada), fechados com a cor `corte`."""
    q = k.at(pos, rot)
    p = lambda i, j: tuple(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)) for a, b in ((2 * math.pi * i / seg, math.pi * (1.12 * j / frente - .06)),))[0]  # noqa: E731
    grupos = {}
    for i in range(seg):
        if i in falta:
            continue
        for j in range(frente):
            quem = cores(i, j) if callable(cores) else (label, cores[i % len(cores)])
            grupos.setdefault(quem, []).append([p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)])
    for (nome, cor), loops in grupos.items():
        q.faces(nome, cor, loops)
    if falta:
        for i, vira in ((min(falta), 1), (max(falta) + 1, -1)):
            q.faces(*corte, [[p(i, j) for j in range(frente + 1)][::-vira]])


def siri(k, label="Siri", cor=CORAL, mascara=True, garras=(40, 40), pernas=True, olho=2):
    """O siri mascarado, de frente para +z, com a base em y = 0 (1,3 de altura e 2,4 de largura). olho: os anéis do olho saltado."""
    c = Casca(k, .82, .5, .6, pos=(0, .56, 0))
    c.bola(label, cor, 7 if olho < 2 else 8, 4)
    for l in (-1, 1):
        k.wire(label, cor, [(l * .3, .85, .2), (l * .36, 1.22, .3)], .09, seg=3)
        k.at((l * .36, 1.3, .28), (74, 0, 0)).dome("Olho", OLHO, .24, .22, seg=7, rings=olho)
        o = Casca(k, .24, .25, .22, pos=(l * .36, 1.3, .28))
        o.disco("Mascara", TINTA, l * -8, -2, .1, .13, 1.1, 6)
        if mascara:
            o.fita("Mascara", TINTA, [-75, 0, 75], 26, 62, 1.12)
        a = math.radians(garras[0 if l < 0 else 1])
        x, y = l * (.8 + .42 * math.cos(a)), .6 + .55 * math.sin(a)
        k.wire(label, cor, [(l * .62, .55, .22), (x, y, .42)], .14, seg=3)
        for d, t in ((.12, 24), (-.12, -26)):  # a pinça: dois dedos abertos
            k.at((x + l * (d + .04), y + .02, .44), (0, 0, l * -t)).lathe(label, cor, [(.09, 0), (.18, .24), (0, .62)], scale=(1, 1, 1.1), seg=2 + olho)
        if pernas:
            k.faces(label, cor, [[(l * .56, .5 - .1 * i, .3 - .22 * i), (l * .56, .3 - .1 * i, .34 - .22 * i), (l * (1.0 + .14 * i), .0, .5 - .34 * i)][::l] for i in range(3)])
    c.k.faces("Mascara", TINTA, [[c.p(-24, -4, 1.06), c.p(0, -20, 1.06), c.p(24, -4, 1.06), c.p(0, -11, 1.06)]])
    return c


# ------------------------------------------------------------------------------------------------- o telhado
# a onda: a linha de dentro (do cocho, à direita, até a ponta do caracol) e a de fora (da base até a ponta), ponto por ponto
DENTRO = [(11.7, .3), (8.8, .75), (5.9, 1.05), (3.2, 1.8), (1.0, 3.1), (-.5, 4.9), (-1.05, 6.8), (-.75, 8.6), (.35, 9.95), (1.8, 10.4), (3.1, 9.9), (4.0, 8.9), (4.5, 7.7)]
FORA = [(11.7, 0), (6.5, 0), (1.0, 0), (-4.5, 0), (-9.2, 0), (-11.7, .9), (-10.7, 4.7), (-8.9, 8.7), (-6.1, 12.1), (-2.6, 14.3), (.9, 14.4), (3.6, 12.9), (5.2, 10.4)]
FUNDO_ONDA, BARRIGA = 2.4, 2.1


def pele_da_onda(i, t):
    (a, b), (c, d) = DENTRO[i], FORA[i]
    return (a + (c - a) * t, b + (d - b) * t, FUNDO_ONDA + BARRIGA * math.sqrt(max(0.0, 1 - (2 * t - 1) ** 2)))


def onda(F):
    n = len(DENTRO)
    faixas = [(0.0, .1, "Espuma", ESPUMA), (.1, .3, "Onda2", AQUA), (.3, .5, "Onda", MAR), (.5, .66, "Onda2", AQUA), (.66, .85, "Onda", MAR), (.85, 1.0, "Fundo", MAR2)]
    for a, b, nome, cor in faixas:
        F.faces(nome, cor, [[pele_da_onda(i, a), pele_da_onda(i + 1, a), pele_da_onda(i + 1, b), pele_da_onda(i, b)] for i in range(n - 1)])
    w = FUNDO_ONDA
    F.faces("Onda", MAR, [[(*DENTRO[i], w), (*DENTRO[i], -w), (*DENTRO[i + 1], -w), (*DENTRO[i + 1], w)] for i in range(n - 1)])
    F.faces("Fundo", MAR2, [[(*FORA[i], -w), (*FORA[i], w), (*FORA[i + 1], w), (*FORA[i + 1], -w)] for i in range(4, n - 1)])
    F.faces("Fundo", MAR2, [[(*DENTRO[i + 1], -w), (*DENTRO[i], -w), (*FORA[i], -w), (*FORA[i + 1], -w)] for i in range(n - 1)])


def tubarao_em_pe(k, R, s=1.0):
    """O tubarão surfista, em pé na prancha, de frente para +z: a base em y = 0, uns 6,3 s de altura. R: o rótulo de tudo."""
    q = k.at((0, 0, 0), (0, 0, 0), s)
    for l in (-1, 1):  # a cauda aberta em dois pés
        q.ball(R, TUBA, 1.0, pos=(l * .74, .3, .25), rot=(0, l * 22, 0), scale=(.5, .34, .88), seg=6, rings=3)
    q.ball(R, TUBA, 1.0, pos=(0, 1.95, 0), scale=(1.3, 1.72, 1.2), seg=8, rings=5)
    Casca(q, 1.3, 1.72, 1.2, pos=(0, 1.95, 0)).disco(R, CREME, 0, -6, .95, 1.3, 1.05, 10, meio=.07)
    h = q.at((0, 4.35, .1), (15, 0, -6))  # de cara para baixo: quem passa na rua vê os óculos por cima do focinho
    c = Casca(h, 1.78, 1.5, 1.6)
    c.bola(R, TUBA, 10, 6)
    h.ball(R, TUBA, 1.0, pos=(0, .22, 1.35), rot=(-16, 0, 0), scale=(1.22, .7, 1.5), seg=8, rings=4)  # o focinho
    h.ball(R, CREME, 1.0, pos=(0, -.82, .72), scale=(1.32, .52, 1.05), seg=8, rings=3)  # o queixo
    # o sorriso cheio de dente
    arco = [(-1.22, -.18, 1.35), (-.7, -.3, 1.98), (0, -.36, 2.2), (.7, -.3, 1.98), (1.22, -.18, 1.35)]
    baixo = [(-1.12, -.3, 1.32), (-.66, -.92, 1.72), (0, -1.05, 1.86), (.66, -.92, 1.72), (1.12, -.3, 1.32)]
    h.faces(R, CORAL2, [[baixo[i], baixo[i + 1], arco[i + 1], arco[i]] for i in range(4)])
    for linha, v, m in ((arco, -.34, 7), (baixo, .26, 5)):
        for i in range(m):
            u = (i + .5) / m * 4 * .94 + .12
            j = min(3, int(u))
            a, b = Vector(linha[j]), Vector(linha[j + 1])
            p, d = a.lerp(b, u - j), (b - a).normalized() * .2
            tri = [p - d, p + Vector((0, v, 0)), p + d]
            h.faces(R, OLHO, [[tuple(t + Vector((0, 0, .06))) for t in (tri if v < 0 else tri[::-1])]])
    # os óculos escuros, com o reflexo, e as hastes
    for l in (-1, 1):
        g = h.at((l * .74, 1.0, 1.62), (-12, l * 12, l * -4))
        g.slab(R, TINTA, soft([(-.68, -.42), (.68, -.42), (.74, .4), (-.74, .4)], [.4, .4, .14, .14], 1), .2, r=.05)
        g.faces(R, OLHO, [[(x - .1, -.16, .11), (x + .06, -.16, .11), (x + .24, .2, .11), (x + .08, .2, .11)] for x in (-.2, .1)])
        h.tube(R, TINTA, [(l * 1.35, 1.16, 1.55), (l * 1.72, .95, .1)], .1, seg=3, caps=0)
        for i in range(3):  # as guelras
            z = -.1 - .34 * i
            x = 1.8 * math.sqrt(max(0, 1 - (z / 1.6) ** 2))
            h.faces(R, TUBA2, [[(l * x * 1.0, -.62, z), (l * x * 1.03, -.62, z + .12), (l * x * 1.03, .14, z + .12), (l * x * 1.0, .14, z)][::-l]])
    h.box(R, TINTA, (.4, .14, .12), pos=(0, 1.12, 1.72), rot=(-12, 0, 0))
    h.at((0, 1.05, -.35), (0, 90, 0)).prism(R, TUBA, [(-1.1, -.5), (1.25, 0), (.75, .55), (.5, 1.3), (.62, 1.95), (-.3, 1.2)][::-1], .34)  # a barbatana
    # os braços abertos, com a boia de criança
    for l, (x, y), g in ((-1, (-2.05, 3.05), 34), (1, (2.1, 2.05), -16)):
        q.ball(R, TUBA, 1.0, pos=(x * .98, y, .25), rot=(0, 0, l * g if l > 0 else -g), scale=(1.3, .3, .62), seg=6, rings=3)
        roda(q.at((x * .78, y - (.18 if l < 0 else -.14), .22), (0, 0, 90 + (l * g if l > 0 else -g))), R, CORAL, [(.36, -.4), (.72, -.26), (.72, .26), (.36, .4)], 8)


def cordao(k, pts, label="Espuma", cor=ESPUMA):
    """A espuma deitada no chão: meio cordão gordo e irregular. pts = (x, z, raio); nas pontas ele afina até o chão."""
    aros = []
    for i, (x, z, r) in enumerate(pts):
        (xa, za, _), (xb, zb, _) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        n = math.hypot(xb - xa, zb - za)
        aros.append([(x - (zb - za) / n * r * math.cos(a), r * 1.15 * math.sin(a), z + (xb - xa) / n * r * math.cos(a)) for a in (0, .8, 1.571, 2.34, math.pi)])
    k.faces(label, cor, [[a[j], b[j], b[j + 1], a[j + 1]] for a, b in zip(aros, aros[1:]) for j in range(4)])


def franja(k, us, y, z, rs, label="Espuma", cor=ESPUMA):
    """O cordão de espuma da beirada do toldo: gordo, irregular e só com o lado que a rua vê."""
    aros = [[(u, y + r * math.sin(a), z + r * math.cos(a)) for a in (-1.95, -1.2, -.45, .3, 1.05, 1.9)] for u, r in sorted(zip(us, rs))]
    k.faces(label, cor, [[a[j], b[j], b[j + 1], a[j + 1]] for a, b in zip(aros, aros[1:]) for j in range(5)])


def telhado():
    m = nk.telhado(LOJA)
    m.spin("Tubarao", (-7.7, 2.2, -4.2), (0, 0, 1))
    F = rua(m)
    onda(F)
    # a crista de espuma, os dedos dela e o que espirra no cocho
    F.tube("Espuma", ESPUMA, [(-8.1, 10.0, 1.7), (-7.0, 11.5, 1.8), (-5.9, 12.6, 1.9), (-4.5, 13.5, 2.0), (-3.0, 14.1, 2.1), (-1.2, 14.4, 2.2), (.6, 14.3, 2.3), (2.2, 13.7, 2.4), (3.5, 12.5, 2.5), (4.4, 11.1, 2.6),
                               (5.0, 9.7, 2.6), (5.0, 8.4, 2.7), (4.5, 7.3, 2.7)], [.25, .95, .66, 1.22, .8, 1.32, .85, 1.34, .8, 1.2, .66, .85, .2], seg=7, caps=1)
    bolhas(F, "Espuma", ESPUMA, [(-2.2, 14.1, 3.0, .95), (1.5, 13.5, 3.3, 1.1), (4.2, 10.4, 3.5, .9)], 7, 4)
    bolhas(F, "Espuma", ESPUMA, [(.6, 13.6, -1.6, 1.5), (3.9, 11.4, -1.5, 1.4)], 6, 3)
    cordao(F, [(1.2, 3.6, .06), (2.3, 4.2, .9), (3.3, 4.6, .62), (4.4, 4.9, 1.0), (5.5, 5.2, .5), (6.3, 5.4, .06)])
    cordao(F, [(7.9, 5.5, .06), (8.7, 5.2, .66), (9.6, 4.8, .5), (10.5, 4.3, 1.0), (11.3, 3.5, .55), (11.6, 2.7, .06)])
    # a prancha empinada, com o deque virado para a rua, e o surfista
    q = F.at((7.7, 2.35, 4.3), (20, -10, 13))
    o = prancha(7.7, 2.2, 4)
    q.at((0, 0, 0), (90, 0, 0)).slab("Tubarao", AMARELO, o, .36, r=.1)
    for z0, z1, cor in ((-.95, -.4, CORAL), (.4, .95, CORAL)):
        f = lambda t: 1.1 * max(0.0, 1 - abs(t) ** (2.4 if t > 0 else 4)) ** (.72 if t > 0 else .6)  # noqa: E731
        ts = passo(-.86, .82, 5)
        q.faces("Tubarao", cor, [[(a * 3.85, .2, f(a) * z1), (b * 3.85, .2, f(b) * z1), (b * 3.85, .2, f(b) * z0), (a * 3.85, .2, f(a) * z0)] for a, b in zip(ts, ts[1:])])
    tubarao_em_pe(F.at((7.6, 2.55, 4.3), (0, 24, -5)), "Tubarao", 1.02)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a fachada
CARAMELO, VERDE = rgb(218, 146, 76), rgb(112, 176, 70)


def flor(q, r, cor=ROSA, miolo=AMARELO, z=.01):
    """O hibisco da estampa: cinco pétalas e o miolo."""
    for i in range(5):
        a = math.radians(90 + 72 * i)
        q.at((r * .56 * math.cos(a), r * .56 * math.sin(a), z), (0, 0, 72 * i)).decal("Flor", cor, [(-.2 * r, -.42 * r), (.2 * r, -.42 * r), (.42 * r, .1 * r), (.2 * r, .46 * r), (-.2 * r, .46 * r), (-.42 * r, .1 * r)], z=.004 * i)
    q.decal("Miolo", miolo, oval(.2 * r, .2 * r, 6), z=z + .03)


def enterrado(F, u):
    """O caramelo enterrado até o pescoço, os dois pés de fora e o siri beliscando o dedão."""
    q = F.at((u, 0, .5))
    roda(q.at((.1, 0, 0)), "Areia", AREIA2, [(3.75, 0), (3.4, .5), (2.3, 1.0), (0, 1.16)], 9, a0=0, a1=180, sz=.385)
    h = q.at((-2.55, 1.32, .36), (-6, 26, -9))
    c = Casca(h, .84, .8, .72)
    c.bola("Pelo", CARAMELO, 8, 4)
    h.ball("Pelo", CREME, 1.0, pos=(0, -.24, .62), scale=(.42, .34, .5), seg=7, rings=3)
    h.ball("Mascara", TINTA, 1.0, pos=(0, -.03, 1.08), scale=(.2, .14, .13), seg=5, rings=2)
    c.olhos(g=25, a=24, r=.23, olha=(.75, .1), pupila=.48, n=8, brilho=False)
    h.at((0, -.46, 1.0), (52, 0, 0)).decal("Boca", CORAL2, oval(.17, .15, 8), z=.02)
    for l in (-1, 1):  # as orelhas caídas e as sobrancelhas de susto
        h.ball("Pelo", MADEIRA2, 1.0, pos=(l * .84, .12, -.06), rot=(0, 0, l * 26), scale=(.17, .52, .32), seg=5, rings=3)
        h.at(c.p(l * 24, 47, 1.05), (-30, l * 20, l * -22)).decal("Mascara", TINTA, rect(.34, .1), z=.03)
    h.lathe("Gota", AQUA, [(0, -.14), (.11, -.02), (0, .26)], pos=(.98, .62, .2), rot=(0, 0, -30), seg=4)
    for i, (x, y) in enumerate(((2.35, .72), (3.05, .5))):  # as solas
        p = q.at((x, y, 1.12), (-12, 0, (8, -14)[i]))
        p.ball("Pelo", CARAMELO, 1.0, scale=(.43, .53, .26), seg=6, rings=3)
        nk.pata(p.at((0, -.02, 0)), "Pelo", MADEIRA2, .36, z=.27)
    siri(q.at((3.62, 1.05, .78), (0, -14, -16), .5), pernas=False, garras=(-10, 62), olho=1)


def gaivota(F, u):
    """A gaivota mascarada no peitoril, com o picolé que era de alguém."""
    q = F.at((u, 2.72, .98), (0, 24, 0))
    q.ball("Ave", ESPUMA, 1.0, pos=(0, .86, 0), rot=(0, 0, 0), scale=(.5, .62, .56), seg=7, rings=4)
    for l in (-1, 1):
        q.ball("Asa", TUBA, 1.0, pos=(l * .5, .86, -.08), rot=(8, 0, l * 10), scale=(.15, .58, .46), seg=4, rings=3)
        q.wire("Pe", AMARELO, [(l * .2, .36, .02), (l * .2, .03, .04)], .06, seg=3)
        q.flat("Pe", AMARELO, [(l * .2 - .16, .3), (l * .2, -.06), (l * .2 + .16, .3)], y=.05)
    c = Casca(q, .42, .4, .4, pos=(0, 1.66, .06))
    c.bola("Ave", ESPUMA, 7, 4)
    c.mascara(a=14, h=24, ate=92, n=5)
    c.olhos(g=27, a=15, r=.13, olha=(.3, -.2), n=6, brilho=False, folga=1.09)
    q.at((0, 1.6, .4), (8, 0, 0)).lathe("Pe", AMARELO, [(.16, 0), (.11, .32), (0, .58)], rot=(90, 0, 0), seg=5)
    p = q.at((.28, 1.5, .86), (0, 0, -78))  # o picolé, atravessado no bico
    p.prism("Picole", ROSA, soft([(-.2, 0), (.2, 0), (.2, .62), (-.2, .62)], [.05, .05, .19, .19], 1), .2)
    p.box("Pau", MADEIRA, (.1, .3, .07), pos=(0, -.14, 0))


def fachada():
    m = nk.fachada(LOJA)
    F = rua(m)
    fk.parede(m, AREIA)
    rng = random.Random(4)
    cores = [("Coral", CORAL), ("Creme", CREME), ("Mar", MAR), ("Sol", AMARELO), ("Aqua", AQUA)]
    for s in (-1, 1):
        # as tábuas do quiosque, uma de cada cor, serradas no olho
        for i in range(7):
            a, b = sorted((s * (5.22 + 1.81 * i), s * (5.22 + 1.81 * (i + 1) - .08)))
            h = rng.uniform(1.86, 2.22)
            e = rng.uniform(-.09, .09)
            fk.placa(m, *cores[(i * 2 + (s > 0)) % 5], [(a, 0), (b, 0), (b, h + e - .14), (b - .2, h + e), (a + .2, h - e), (a, h - e - .14)], .48, .8)
            F.decal("Prego", MADEIRA2, oval(.09, .09, 4, (a + b) / 2, 1.5), z=.81)
    # as colunas são duas pranchas em pé; numa delas alguém já provou
    for s, cor, faixa_, inteira in ((1, ("Coral", CORAL), ("Creme", CREME), False), (-1, ("Mar", MAR), ("Sol", AMARELO), True)):
        o = em_pe(prancha(10.35, 1.7, 5))
        if not inteira:
            o = mordida(nk.ccw(o), -.95, 7.0 - 5.2, .8)
        fk.placa(m, *cor, o, .4, 1.2, borda=.16, pos=(s * 17.14, 5.2))
        q = F.at((s * 17.14, 5.2, 1.21))
        for a, b in ((-.78, -.7), (-.64, -.56)):
            listra(q, *faixa_, 10.35, 1.42, -1, 1, a, b, 1)
        listra(q, *faixa_, 10.35, 1.7, -.12, .12, -.5, .16 if not inteira else .84, 3)
    fk.vitrine(m, CORAL, canto=2.3, passos=3, peitoril=MADEIRA)
    # o portal de bambu
    fk.portal(m, MADEIRA)
    for s in (-1, 1):
        for v in (3.1, 6.5):
            roda(F.at((s * 5.45, v, .42)), "No", MADEIRA2, [(.5, 0), (.62, .17), (.5, .34)], 4, a0=-15, a1=195)
    fk.cornija(m, CREME)
    # o toldo é a onda chegando: água em duas cores e a espuma na beirada
    fk.toldo(m, [MAR, AQUA], 15, perfil=fk.quarto(3, v0=11.0), nomes=("Mar", "Aqua"))
    for s in (-1, 1):
        franja(F, [s * u for u in (11.7, 12.1, 12.8, 13.6, 14.5, 15.3, 16.2, 17.0, 17.7)], 10.86, 2.7, (.05, .5, .66, .46, .7, .47, .68, .56, .05))
    # o nome num pranchão: a borda de coral, o deque amarelo, o hibisco no rabo e a dentada no bico
    w1 = fk.PLACA_W
    o = mordida(nk.ccw(prancha(24, 2.6, 6, bico=3.2, rabo=6)), 10.15, 1.62, 1.12, 3)
    fk.placa(m, "Coral", CORAL, o, w1 - .4, w1 - .04, borda=.08, pos=(0, fk.PLACA_V))
    d = mordida(nk.ccw(prancha(23.3, 2.12, 6, bico=3.2, rabo=6)), 10.15, 1.62, 1.36, 3)
    P = F.at((0, fk.PLACA_V, w1))
    P.decal("Sol", AMARELO, d, z=.0)
    flor(P.at((-9.95, 0, .0)), .84)
    nk.nome(m, "ONDA BRABA", "WILD WAVE", "Shrikhand-Regular", 1.62, OLHO, MAR2, largura=16.6, pos=(-.4, .02), fundo=.3, recuo=.07, grossura=0, gordura=.2, tol=.045, tol_borda=.12)
    enterrado(F, 11.4)
    gaivota(F, -14.9)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a sala
AGUA1, AGUA2, AGUA3 = rgb(38, 104, 168), rgb(62, 152, 202), rgb(124, 206, 214)  # a parede da onda: do fundo para a crista
PISO, PISO2, CEU = rgb(230, 188, 126), rgb(196, 148, 96), rgb(255, 172, 104)
PREGUICA = PISO2  # e a espuma daqui de dentro é da cor do branco do olho (OLHO): cada cor a menos é uma peça a menos na sala
COVA_X, COVA_Y = 12.2, 8.6  # onde o canto redondo do teto começa


def crista(u, y, a, fase, f=.46):
    """A linha de uma onda na parede."""
    return y + a * math.sin(u * f + fase)


def paredes(k):
    """A sala é o tubo de uma onda: o lambri de deque embaixo, a água em três azuis com a espuma na divisa e o canto do teto redondo."""
    for lado, a, b, fase, n in (("dir", -Z1, -Z0, .4, 14), ("esq", Z0, Z1, 2.1, 14), ("fundo", -X, X, 3.3, 18)):
        w = parede(k, lado)
        w.faces("Madeira", MADEIRA, [[(a, 0, .1), (b, 0, .1), (b, 2.7, .1), (a, 2.7, .1)]])
        us = passo(a, b, round((b - a) / 2.2))
        w.faces("Madeira2", MADEIRA2, [[(u - .05, .0, .115), (u + .05, .0, .115), (u + .05, 2.7, .115), (u - .05, 2.7, .115)] for u in us[1:-1]])
        nk.faixa(w, "Coral", CORAL, a, b, [(2.66, .1), (2.72, .34), (3.02, .34), (3.1, .04)])
        us, topo = passo(a, b, n), H if lado == "fundo" else COVA_Y + .02
        f1, f2 = (lambda u: crista(u, 5.5, .6, fase)), (lambda u: min(topo, crista(u, 7.9, .5, fase + 1.3)))
        for nome, cor, lo, hi in (("Agua1", AGUA1, lambda u: 3.05, f1), ("Agua2", AGUA2, f1, f2), ("Agua3", AGUA3, f2, lambda u: topo)):
            w.faces(nome, cor, [[(p, lo(p), .04), (q, lo(q), .04), (q, hi(q), .04), (p, hi(p), .04)] for p, q in zip(us, us[1:])])
        for f in (f1, f2):
            w.faces("Espuma", OLHO, [[(p, f(p) - .1, .07), (q, f(q) - .1, .07), (q, f(q) + .1, .07), (p, f(p) + .1, .07)] for p, q in zip(us, us[1:])])
    zs = passo(Z0, Z1, 11)
    for s in (-1, 1):
        def p(z, t, d=0.0, s=s):  # d: quanto fica à frente do canto redondo
            a = math.radians(90 * t)
            return (s * (COVA_X + (X - .04 - COVA_X - d) * math.cos(a)), COVA_Y + (H - .05 - COVA_Y - d) * math.sin(a), z)
        g = lambda z, s=s: .56 + .1 * math.sin(z * .8 + s)  # noqa: E731
        for nome, cor, lo, hi, m in (("Agua3", AGUA3, lambda z: 0.0, g, 2), ("Agua2", AGUA2, g, lambda z: 1.0, 1)):
            for i in range(m):
                la, lb = (lambda z: lo(z) + (hi(z) - lo(z)) * i / m), (lambda z: lo(z) + (hi(z) - lo(z)) * (i + 1) / m)
                k.faces(nome, cor, [[p(b, la(b)), p(a, la(a)), p(a, lb(a)), p(b, lb(b))][::-s] for a, b in zip(zs, zs[1:])])
        k.faces("Espuma", OLHO, [[p(b, g(b) - .02, .1), p(a, g(a) - .02, .1), p(a, g(a) + .035, .1), p(b, g(b) + .035, .1)][::-s] for a, b in zip(zs, zs[1:])])


def teto(k):
    """O teto é o topo do tubo, com os riscos de espuma, e quatro boias de vidro acesas."""
    k.faces("Agua1", AGUA1, [[(-COVA_X, H - .05, Z0), (COVA_X, H - .05, Z0), (COVA_X, H - .05, Z1), (-COVA_X, H - .05, Z1)]])
    zs = passo(Z0 + .4, Z1 - .2, 12)
    for x0, fase, w in ((-8.2, .3, .16), (-3.4, 2.0, .22), (2.6, 4.1, .18), (8.4, 1.1, .2)):
        f = lambda z: x0 + .8 * math.sin(z * .36 + fase)  # noqa: E731
        k.faces("Agua3", AGUA3, [[(f(a) - w, H - .08, a), (f(a) + w, H - .08, a), (f(b) + w, H - .08, b), (f(b) - w, H - .08, b)] for a, b in zip(zs, zs[1:])])
    for x, z, fio in ((-7.4, 6.2, .8), (7.4, 6.2, 1.1), (-7.4, 19.6, 1.1), (7.4, 19.6, .8)):
        nk.globo(k, (x, H - .05, z), .74, fio, tampa=[(0, .1), (.3, .06), (.52, -.3), (.42, -.44)], cor_tampa=CORAL, seg=8, rotulo="Coral")


def por_do_sol(k):
    """No fundo, a boca do tubo: lá fora o sol está caindo, com o coqueiro de um lado e, do outro, uma barbatana esperando."""
    w = parede(k, "fundo").at((0, 7.3, .1))
    rx, ry, n = 7.0, 3.95, 20
    ang = [2 * math.pi * i / n for i in range(n)]
    e = lambda a, f=1.0: (rx * f * math.cos(a), ry * f * math.sin(a))  # noqa: E731
    w.decal("Ceu", CEU, [e(a) for a in ang], z=.0)
    hz = -.9
    a0 = math.asin(hz / ry)
    w.decal("Agua1", AGUA1, [e(a) for a in passo(math.pi - a0, 2 * math.pi + a0, 10)], z=.02)
    w.decal("Sol", AMARELO, [(2.2 * math.cos(a), hz + 2.2 * math.sin(a)) for a in passo(0, math.pi, 9)], z=.02)
    for i, (l, y) in enumerate(((2.0, -1.3), (1.5, -1.95), (1.05, -2.6), (.6, -3.2))):
        w.decal("Sol", AMARELO, soft(rect(2 * l, .26, (.2, -.25, .15, -.1)[i], y), .12, 1), z=.035)
    for x, y, l in ((-3.9, 2.0, 1.2), (3.2, 2.8, 1.0)):  # as nuvens compridas
        w.decal("Creme", CREME, soft(rect(2 * l, .4, x, y), .2, 2), z=.03)
        w.decal("Creme", CREME, soft(rect(1.3 * l, .36, x + .5, y + .34), .18, 2), z=.03)
    # a ilha e o coqueiro
    w.decal("Areia2", PISO2, [(3.2, hz - .02), (6.4, hz - .02), (5.9, hz + .3), (4.8, hz + .55), (3.9, hz + .35)], z=.04)
    w.faces("Madeira2", MADEIRA2, [[(4.6, hz + .4, .05), (4.9, hz + .4, .05), (4.72, hz + 1.7, .05), (4.5, hz + 1.7, .05)], [(4.5, hz + 1.7, .05), (4.72, hz + 1.7, .05), (4.3, hz + 2.9, .05), (4.14, hz + 2.85, .05)]])
    for g in (-24, 18, 62, 118, 164, 205):
        q = w.at((4.22, hz + 2.9, .06), (0, 0, g))
        q.decal("Verde", VERDE, [(0, -.1), (.8, .12), (1.5, -.22), (.75, .3), (0, .12)], z=0)
    w.decal("Tuba", TUBA, [(-4.3, hz - .75), (-3.3, hz - .75), (-3.55, hz - .3), (-3.62, hz + .1)], z=.05)  # a barbatana
    w.decal("Espuma", OLHO, soft(rect(1.7, .16, -3.8, hz - .8), .08, 1), z=.06)
    # o beiço da onda em volta, em relevo
    for fa, za, fb, zb in ((.985, -.02, 1.03, .42), (1.03, .42, 1.09, .3), (1.09, .3, 1.115, -.04)):
        loops = []
        for i in range(n):
            p, q = ang[i], ang[(i + 1) % n]
            fo = lambda a, f: 1 + (f - 1) * (1 + .5 * math.sin(3 * a + .6))  # noqa: E731
            loops.append([(*e(p, fo(p, fb)), zb), (*e(q, fo(q, fb)), zb), (*e(q, fo(q, fa)), za), (*e(p, fo(p, fa)), za)])
        w.faces("Espuma", OLHO, loops)


def espinha(q, comp, larg):
    """O que sobrou da quarta prancha: o bico, a espinha e o rabo."""
    o = em_pe(prancha(comp, larg, 6))
    for corta, fora in ((lambda y: y > comp * .26, 1), (lambda y: y < -comp * .36, -1)):
        pts = [p for p in nk.ccw(o) if corta(p[1])]
        y = comp * .24 if fora > 0 else -comp * .34
        base = [(-larg * .3, y), (-larg * .1, y + fora * .2), (larg * .08, y - fora * .05), (larg * .26, y + fora * .16)]
        tabua(q, "Coral", CORAL, nk.ccw(sorted(pts + base, key=lambda p: math.atan2(p[1] - (y + fora * comp * .1), p[0]))), .26)
    tabua(q, "Creme", CREME, rect(.2, comp * .64, 0, -comp * .04), .16)
    for i in range(5):
        y = -comp * .27 + comp * .115 * i
        tabua(q, "Creme", CREME, rect(larg * (.5 + .1 * i), .16, 0, y), .13)


def pranchas_comidas(k):
    """A parede da direita: cada prancha com mais dentadas que a outra; da última só sobrou a espinha."""
    w = parede(k, "dir")
    comp, larg = 6.0, 1.95
    base = nk.ccw(em_pe(prancha(comp, larg, 6)))
    for i, (z, cor, dentadas) in enumerate(((3.1, ("Sol", AMARELO), [(1.0, 1.7, .62)]), (5.6, ("Agua3", AGUA3), [(-1.0, .9, .72), (.95, -1.0, .7), (.3, 3.1, .62)]), (8.1, ("Creme", CREME), [(.35, 2.3, 1.5), (-1.0, -.9, .74)]), (10.6, None, []))):
        q = w.at((-z, 6.35, .16), (0, 0, (3, -4, 5, -3)[i]))
        for y in (-1.5, 1.5):  # os ganchos
            q.box("Madeira2", MADEIRA2, (1.5, .2, .3), pos=(0, y * (.8 if i == 2 else 1), -.02))
        if not cor:
            espinha(q, comp, larg)
            continue
        o = base
        for d in dentadas:
            o = mordida(o, *d)
        r = tabua(q, *cor, o, .26, pos=(0, 0, .12))
        listra(r, "Coral", CORAL, comp, larg, -.1, .12, -.9, (.86, .62, -.1)[i], 3)
        if i < 2:
            listra(r, "Coral", CORAL, comp, larg, -.98, .98, -.72, -.62, 1)


def preguica(k):
    """A preguiça na rede: de máscara (a dela é de nascença), protetor no nariz e coco na mão. O pincel: x ao longo da parede, z para a sala."""
    n = 8
    def rede(u, v):
        t = u / 3.3
        boca = .3 + .78 * (1 - t * t)
        return (u, .1 + 1.75 * t * t - boca * .82 * math.sin(math.radians(v)) * (1 - .15 * t * t), 1.02 + boca * math.cos(math.radians(v)))
    us = passo(-3.3, 3.3, n)
    for i in range(n):
        malha(k, *(("Coral", CORAL) if i % 2 else ("Creme", CREME)), rede, us[i:i + 2], [165, 120, 60, 12][::-1], vira=True)
    for l in (-1, 1):
        k.wire("Madeira2", MADEIRA2, [(l * 3.25, 1.75, 1.02), (l * 3.85, 2.3, .1)], .09, seg=3)
    k.ball("Preguica", PREGUICA, 1.0, pos=(.35, .4, 1.04), rot=(0, 0, 6), scale=(1.75, .72, .74), seg=8, rings=5)
    c = Casca(k, .74, .66, .6, pos=(-1.5, 1.0, 1.32), rot=(-12, -8, 16))
    c.bola("Preguica", PREGUICA, 8, 5)
    c.disco("Creme", CREME, 0, -4, .56, .46, 1.04, 9, meio=.06)
    for l in (-1, 1):
        c.disco("Mascara", TINTA, l * 25, 4, .26, .13, 1.11, 7, giro=l * -18)
        c.fita("Espuma", OLHO, [l * 25 + d for d in (-11, 0, 11)], 1, 5, 1.15)
    c.disco("Mascara", TINTA, 0, -14, .13, .1, 1.13, 6)
    c.disco("Espuma", OLHO, 0, -4, .2, .09, 1.14, 6)
    c.fita("Mascara", TINTA, [-22, -8, 8, 22], lambda g: -38 + abs(g) * .5, lambda g: -33 + abs(g) * .5, 1.11)
    # o braço comprido pendurado, com o coco; a perna por cima da beirada
    k.tube("Preguica", PREGUICA, [(-.75, .75, 1.5), (-.6, .3, 2.0), (-.5, -.55, 2.1)], [.27, .24, .2], seg=5, caps=1)
    k.tube("Preguica", PREGUICA, [(1.5, .6, 1.4), (1.75, .5, 1.95), (1.85, -.35, 2.0)], [.29, .26, .2], seg=5, caps=1)
    for x, y in ((-.5, -.62), (1.85, -.42)):
        for d in (-.13, 0, .13) if x > 0 else ():
            k.lathe("Creme", CREME, [(.06, 0), (0, -.34)][::-1], pos=(x + d, y - .02, 2.08), seg=3)
    k.ball("Verde", VERDE, .4, pos=(-.5, -1.0, 2.08), scale=(1, .95, 1), seg=7, rings=4)
    k.tube("Coral", CORAL, [(-.42, -.7, 2.1), (-.24, -.1, 2.2)], .05, seg=3, caps=0)


def banco(k):
    """O banco da direita: uma prancha velha em cima de dois caixotes de feira, o chinelo esquecido e o caramujo que mora ali."""
    q = k.at((-15.65, 0, 17.8))
    for z in (-2.5, 2.5):  # os caixotes: escuros por dentro, com as ripas claras na frente e dos lados
        q.box("Madeira2", MADEIRA2, (2.1, 1.87, 1.7), pos=(-.12, .935, z))
        q.faces("Areia2", PISO2, [[(.96, y, z + .85), (.96, y, z - .85), (.96, y + .42, z - .85), (.96, y + .42, z + .85)] for y in (.1, .7, 1.3)])
        for s in (-1, 1):
            q.faces("Areia2", PISO2, [[(-1.1, y, z + s * .88), (.93, y, z + s * .88), (.93, y + .42, z + s * .88), (-1.1, y + .42, z + s * .88)][::s] for y in (.1, .7, 1.3)])
            q.box("Areia2", PISO2, (.1, 1.87, .2), pos=(.98, .935, z + s * .74))
    o = [(y, -x) for x, y in prancha(7.7, 2.5, 6)]
    q.at((0, 2.12, 0), (90, 0, 0)).slab("Sol", AMARELO, [(x, y) for x, y in o], .34, r=.1)
    for x0 in (-.75, .55):
        q.flat("Coral", CORAL, [(x0, -2.6), (x0 + .26, -2.6), (x0 + .26, 2.2), (x0, 2.2)], y=2.302)
    for x, z, g in ((.35, -.4, 20), (.5, .5, -12)):  # o par de chinelos
        c = q.at((x, 2.31, z), (0, g, 0))
        c.at((0, .05, 0), (90, 0, 0)).slab("Agua3", AGUA3, soft(rect(.38, .86), .18, 2), .1)
        c.tube("Coral", CORAL, [(-.17, .1, -.02), (0, .26, .16), (0, .1, .3), (0, .26, .16), (.17, .1, -.02)], .035, seg=3, caps=0)


def painel_de_foto(k):
    """O painel de tirar foto: o corpo é do fortão da praia; a cara, do pombo."""
    w = parede(k, "esq").at((4.7, 0, .1))
    r = tabua(w, "Creme", CREME, soft(rect(4.5, 7.3, 0, 4.45), .5, 2), .26, chanfro=.06)
    r.decal("Ceu", CEU, soft(rect(4.0, 5.4, 0, 5.2), .35, 2), z=0)
    r.decal("Agua2", AGUA2, [(-2.0, 2.5), (2.0, 2.5), (2.0, 3.9), (1.0, 4.15), (0, 3.85), (-1.0, 4.15), (-2.0, 3.9)], z=.015)
    r.decal("Areia2", PISO2, [(-2.0, 1.1), (2.0, 1.1), (2.0, 2.4), (-2.0, 2.55)], z=.02)
    pele = ("Pele", rgb(214, 130, 84))
    q = r.at((0, 0, .03))
    for l in (-1, 1):  # as pernas finas e os braços de quem só treina braço
        q.decal(*pele, [(l * .14, 1.5), (l * .52, 1.5), (l * .62, 2.6), (l * .08, 2.6)], z=0)
        q.decal(*pele, soft([(l * .7, 4.75), (l * 1.3, 4.6), (l * 1.86, 5.1), (l * 1.5, 5.75), (l * .8, 5.55)], .16, 1), z=.01)
        q.decal(*pele, soft([(l * 1.3, 5.2), (l * 1.8, 5.2), (l * 1.55, 6.5), (l * 1.12, 6.5)], .14, 1), z=.02)
        q.decal(*pele, oval(.28, .27, 7, l * 1.3, 6.62), z=.03)
    q.decal(*pele, soft([(-.62, 3.2), (.62, 3.2), (1.12, 5.0), (.8, 5.75), (-.8, 5.75), (-1.12, 5.0)], .2, 1), z=.012)
    q.decal("Coral", CORAL, [(-.68, 3.4), (.68, 3.4), (.76, 2.45), (.1, 2.45), (0, 2.75), (-.1, 2.45), (-.76, 2.45)], z=.03)
    for y in (3.75, 4.1, 4.45):
        q.faces("Madeira2", MADEIRA2, [[(x - .2, y, .03), (x + .2, y, .03), (x + .2, y + .05, .03), (x - .2, y + .05, .03)] for x in (-.26, .26)])
    q.faces("Madeira2", MADEIRA2, [[(l * .5 - .4, 4.86, .03), (l * .5 + .4, 4.86, .03), (l * .5 + .4, 4.92, .03), (l * .5 - .4, 4.92, .03)] for l in (-1, 1)])
    # o buraco e o pombo
    q.decal("Mascara", TINTA, oval(.66, .72, 10, 0, 6.42), z=.04)
    h = q.at((0, 6.38, .06), (0, 0, -8))
    c = Casca(h, .5, .54, .42)
    c.bola("Tuba", TUBA, 8, 4)
    c.mascara(a=12, h=20, ate=78, n=5, no=False)
    c.olhos(g=30, a=12, r=.17, n=7, olha=(0, -.2), brilho=False)
    h.lathe("Sol", AMARELO, [(.15, 0), (0, .4)], pos=(0, -.06, .38), rot=(98, 0, 0), seg=4)


def escotilha(k):
    """A janela redonda: do outro lado do vidro o polvo espera a roupa dele, com as ventosas grudadas; um braço já passou para o lado de cá."""
    w = parede(k, "esq").at((10.7, 6.1, .06))
    R, n = 2.05, 14
    an = [2 * math.pi * i / n for i in range(n)]
    w.decal("Agua1", AGUA1, [(R * math.cos(a), R * math.sin(a)) for a in an], z=.02)
    for (ra, za), (rb, zb) in (((R - .02, .42), (R + .1, .66)), ((R + .1, .66), (R + .42, .6)), ((R + .42, .6), (R + .56, 0))):
        w.faces("Sol", AMARELO, [[(ra * math.cos(a), ra * math.sin(a), za), (rb * math.cos(a), rb * math.sin(a), zb), (rb * math.cos(b), rb * math.sin(b), zb), (ra * math.cos(b), ra * math.sin(b), za)] for a, b in zip(an, an[1:] + an[:1])])
    for i in range(6):
        a = math.radians(30 + 60 * i)
        w.dome("Coral", CORAL, .15, .12, pos=((R + .3) * math.cos(a), (R + .3) * math.sin(a), .62), rot=(90, 0, 0), seg=5, rings=1)
    for x, l in ((-1.18, 1.0), (-.86, .6)):  # o brilho do vidro (sem vidro: o polvo aparece melhor)
        w.decal("Espuma", OLHO, [(x - .1, .62), (x + .06, .62), (x + .06 + .55 * l, .62 + 1.1 * l), (x - .1 + .55 * l, .62 + 1.1 * l)], z=.5)
    # o polvo com a cara amassada no vidro
    c = Casca(w, 1.0, 1.12, .21, pos=(.1, .42, .22))
    c.bola("Roxo", ROXO, 9, 4)
    c.mascara(a=-10, h=19, ate=70, n=6, no=False, folga=1.05)
    c.olhos(g=24, a=-10, r=.28, n=8, olha=(.5, -.35), folga=1.07, brilho=False)
    w.decal("Mascara", TINTA, oval(.2, .13, 7, .16, -.42), z=.4)
    for x0, y0, x1, y1, x2, y2 in ((-.6, -.4, -1.3, -.6, -1.6, .35), (-.4, -.6, -.75, -1.3, -1.3, -1.25), (.6, -.55, .8, -1.35, 1.35, -1.2), (.75, -.2, 1.35, -.3, 1.6, .6)):
        pts = [((1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2, (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * y2) for t in passo(0, 1, 4)]
        lado = []
        for i, (x, y) in enumerate(pts):
            a, b = pts[max(0, i - 1)], pts[min(4, i + 1)]
            d = math.hypot(b[0] - a[0], b[1] - a[1])
            g = .27 - .045 * i
            lado.append(((x - (b[1] - a[1]) / d * g, y + (b[0] - a[0]) / d * g), (x + (b[1] - a[1]) / d * g, y - (b[0] - a[0]) / d * g)))
        w.faces("Roxo", ROXO, [[(*p[1], .34), (*q[1], .34), (*q[0], .34), (*p[0], .34)] for p, q in zip(lado, lado[1:])])
        for i in (1, 2, 3):
            w.decal("Creme", CREME, oval(.1, .1, 6, *pts[i]), z=.37)
    # o braço de fora, indo buscar a roupa
    w.tube("Roxo", ROXO, [(1.6, -1.1, .2), (2.3, -1.35, .62), (3.0, -.75, .6), (3.5, .2, .62), (4.15, .55, .6)], [.3, .28, .24, .2, .12], seg=5, caps=1)
    for x, y in ((2.62, -1.02), (3.24, -.3)):
        w.decal("Creme", CREME, oval(.1, .1, 6, x, y), z=.86)


def roupas(k):
    """O cabideiro das roupas de borracha: a do polvo (oito mangas), a que tem um ladrão dentro fingindo que é roupa e a da girafa."""
    w = parede(k, "esq")
    w.tube("Madeira", MADEIRA, [(14.2, 6.5, 1.15), (21.4, 6.5, 1.15)], .13, seg=5, caps=1)
    for u in (14.5, 21.1):
        w.tube("Madeira2", MADEIRA2, [(u, 6.5, .05), (u, 6.5, 1.15)], .1, seg=4, caps=0)

    def cabide(q, y, larg):
        q.tube("Madeira2", MADEIRA2, [(-larg, y - .34, 0), (0, y, 0), (larg, y - .34, 0)], .07, seg=3, caps=0)
        q.wire("Madeira2", MADEIRA2, [(0, y, 0), (0, y + .3, .02), (.0, 6.62, .1)], .045, seg=3)
    # a do polvo
    q = w.at((15.72, 0, .95))
    cabide(q, 5.75, .5)
    o = []
    for i in range(8):
        a = math.radians(90 + 22.5 + 45 * i)
        for g, r in ((-20, .62), (-6.5, 1.5), (6.5, 1.5)):
            t = a + math.radians(g)
            o.append((r * math.cos(t), 1.12 * r * math.sin(t)))
    r = tabua(q, "Roxo", ROXO, o, .34, pos=(0, 4.1, -.1), chanfro=.07)
    r.decal("Mascara", TINTA, oval(.3, .16, 8, 0, .78), z=.0)
    r.decal("Sol", AMARELO, rect(.09, 1.15, 0, .1), z=.0)
    for i in range(8):  # os punhos
        a = math.radians(112.5 + 45 * i)
        r.at((1.26 * math.cos(a), 1.4 * math.sin(a), 0), (0, 0, math.degrees(a))).decal("Sol", AMARELO, rect(.16, .3), z=.0)
    # a do ladrão: os braços duros, os pés de fora e os olhos no colarinho
    q = w.at((18.25, 0, 1.0))
    cabide(q, 6.2, .8)
    q.tube("Tuba", TUBA, [(0, 3.1, 0), (0, 4.5, .06), (0, 5.45, 0), (0, 5.85, 0)], [.62, .8, .74, .42], seg=8, caps=0)
    for l in (-1, 1):
        q.tube("Tuba", TUBA, [(l * .34, 3.3, 0), (l * .4, 1.95, .02)], [.37, .29], seg=6, caps=0)
        q.tube("Tuba", TUBA, [(l * .7, 5.35, 0), (l * 1.12, 4.7, .06), (l * 1.16, 3.7, .1)], [.27, .25, .2], seg=5, caps=0)
        q.ball("Pele", rgb(214, 130, 84), .24, pos=(l * 1.17, 3.52, .12), scale=(.9, 1.15, .8), seg=5, rings=3)
        q.ball("Pele", rgb(214, 130, 84), 1.0, pos=(l * .42, 1.74, .2), rot=(24, 0, 0), scale=(.26, .2, .46), seg=6, rings=3)
        q.faces("Coral", CORAL, [[(l * .5 - .1, 3.6, .76), (l * .5 + .1, 3.6, .76), (l * .5 + .1, 5.3, .72), (l * .5 - .1, 5.3, .72)]])
    c = Casca(q, .5, .52, .46, pos=(0, 6.02, .0))
    c.bola("Pele", rgb(214, 130, 84), 7, 4)
    c.mascara(a=10, h=24, ate=86, n=5, no=False)
    c.olhos(g=26, a=10, r=.17, n=7, olha=(-.8, 0), brilho=False)
    q.lathe("Agua3", AGUA3, [(0, -.12), (.1, -.02), (0, .22)], pos=(.62, 6.3, .2), rot=(0, 0, -24), seg=4)  # o suor
    # a da girafa: o pescoço passa do varão
    q = w.at((20.5, 0, .3))
    o = [(-1.0, 1.55), (-.62, 1.55), (-.55, 2.9), (-.12, 2.9), (-.05, 1.55), (.3, 1.55), (.34, 3.0), (.62, 3.0), (.7, 1.55), (1.0, 1.55), (.98, 4.5), (.62, 5.0), (.42, 8.2), (-.12, 8.2), (-.2, 5.0), (-.9, 4.6)]
    r = tabua(q, "Sol", AMARELO, o, .34, chanfro=.05)
    for x, y, a, b in ((-.5, 4.0, .26, .3), (.25, 4.2, .3, .26), (.62, 3.5, .2, .24), (-.1, 3.4, .2, .18), (.1, 5.5, .2, .26), (.2, 6.4, .17, .22), (.1, 7.2, .16, .2)):
        r.decal("Madeira2", MADEIRA2, oval(a, b, 6, x, y), z=0)
    r.decal("Mascara", TINTA, oval(.24, .1, 6, .15, 8.05), z=.01)


def piso(k):
    """Areia com o deque no caminho até o balcão, a areia molhada perto das paredes e as pegadas de quem saiu correndo."""
    nk.chao(k, PISO, "Areia")
    rng = random.Random(8)
    for z0, z1, n in ((.3, 13.2, 11), (17.0, 26.9, 8)):
        d = (z1 - z0) / n
        for i in range(n):
            a, b = -4.5 + rng.uniform(-.28, .28), 4.5 + rng.uniform(-.28, .28)
            za, zb = z0 + d * i + .07, z0 + d * (i + 1) - .07
            k.faces("Madeira", MADEIRA, [[(a, .12, za), (a, .12, zb), (b, .12, zb), (b, .12, za)], [(a, 0, za), (a, .12, za), (b, .12, za), (b, 0, za)]])
            for x in (-4.0, 4.0):
                k.flat("Madeira2", MADEIRA2, oval(.09, .09, 4, x, (za + zb) / 2), y=.145)
    zs = passo(Z0, Z1, 10)
    for s in (-1, 1):  # a areia molhada
        f = lambda z: s * (13.6 + .7 * math.sin(z * .7 + s))  # noqa: E731
        k.faces("Areia2", PISO2, [[(f(a), .05, a), (f(b), .05, b), (s * X, .05, b), (s * X, .05, a)][::s] for a, b in zip(zs, zs[1:])])
    # o calçadão de ondas na entrada, dos dois lados do deque
    for s in (-1, 1):
        us = passo(5.0, 16.7, 26)
        faixa_ = lambda nome, cor, y, a, b: k.faces(nome, cor, [[(s * p, y, a(p)), (s * p, y, b(p)), (s * q, y, b(q)), (s * q, y, a(q))][::s] for p, q in zip(us, us[1:])])  # noqa: E731
        k.faces("Creme", CREME, [[(s * 5.0, .075, .5), (s * 5.0, .075, 3.9), (s * 16.8, .075, 3.9), (s * 16.8, .075, .5)][::s]])
        for c in (1.05, 2.3):
            faixa_("Mascara", TINTA, .1, lambda u: c + .42 * math.sin(1.65 * u), lambda u: c + .45 + .42 * math.sin(1.65 * u + .9))
    # as marcas do vento na areia
    for a, b, z, fase in ((6.0, 10.4, 13.3, .2), (7.2, 11.8, 14.5, 1.4), (5.4, 9.2, 15.7, 2.6), (-10.8, -6.2, 13.4, .9), (-12.2, -7.8, 14.6, 2.1), (-9.4, -5.4, 15.8, .3), (-12.4, -8.8, 6.9, 1.2)):
        us = passo(a, b, 6)
        f, w = (lambda u: z + .24 * math.sin(1.3 * u + fase)), (lambda u: .11 * math.sin(math.pi * (u - a) / (b - a)))
        k.faces("Areia2", PISO2, [[(p, .05, f(p) - w(p)), (p, .05, f(p) + w(p)), (q, .05, f(q) + w(q)), (q, .05, f(q) - w(q))] for p, q in zip(us, us[1:])])
    # as pegadas de gente (de pé no chão, dedos para onde vai)
    pontos = [(4.9, 7.2), (6.1, 6.2), (7.6, 5.7), (9.1, 5.2), (10.6, 5.0), (12.0, 4.9)]
    for i, ((a, b), (c, d)) in enumerate(zip(pontos, pontos[1:])):
        g = math.degrees(math.atan2(c - a, d - b))
        q = k.at((a, .07, b), (0, g, 0)).at((.3 if i % 2 else -.3, 0, 0))
        q.flat("Areia2", PISO2, [(-.2, -.42), (0, -.52), (.2, -.42), (.16, 0), (.26, .3), (-.26, .3), (-.16, 0)], y=0)
        for j in range(4):
            q.flat("Areia2", PISO2, rect(.11, .14, -.2 + .135 * j, .43 - .02 * abs(j - 1)), y=0)
    # as estrelas do mar
    for x, z, r, cor in ((-8.4, 5.2, .62, ("Coral", CORAL)), (12.6, 12.4, .5, ("Coral", CORAL)), (-12.4, 12.6, .54, ("Roxo", ROXO))):
        q = k.at((x, .05, z), (0, 40 * x, 0))
        o = [((r if i % 2 == 0 else r * .42) * math.sin(math.pi * i / 5), (r if i % 2 == 0 else r * .42) * math.cos(math.pi * i / 5)) for i in range(10)]
        q.faces(*cor, [[(*(o[i][0], .0, o[i][1]),), (*(o[(i + 1) % 10][0], .0, o[(i + 1) % 10][1]),), (0, .2, 0)] for i in range(10)])


def sala():
    m = nk.dentro("Sala", LOJA)
    k = nk.Kit(m)
    piso(k)
    paredes(k)
    nk.frente_dentro(k, AGUA2, CORAL, nomes=("Agua2", "Coral"))
    teto(k)
    por_do_sol(k)
    pranchas_comidas(k)
    preguica(parede(k, "dir").at((-17.8, 7.05, 0)))
    banco(k)
    painel_de_foto(k)
    escotilha(k)
    roupas(k)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- o balcão
GELO = rgb(190, 232, 246)


def pelicano(k):
    """O pelicano do caixa: de máscara, com a gorjeta dentro do bico aberto. Base em y = 0, de frente para +z."""
    k.ball("Ave", ESPUMA, 1.0, pos=(0, .78, -.3), rot=(-22, 0, 0), scale=(.68, .7, .92), seg=8, rings=5)
    for l in (-1, 1):
        k.ball("Asa", TUBA, 1.0, pos=(l * .64, .84, -.42), rot=(-24, l * -8, l * 8), scale=(.17, .5, .8), seg=6, rings=3)
        k.tube("Pe", AMARELO, [(l * .26, .24, -.1), (l * .26, .04, .04)], .08, seg=3, caps=0)
        k.flat("Pe", AMARELO, [(l * .26 - .26, .36), (l * .26, -.14), (l * .26 + .26, .36)], y=.05)
    k.tube("Ave", ESPUMA, [(0, 1.1, .3), (0, 1.55, .5), (0, 2.0, .32)], [.36, .28, .3], seg=6, caps=0)
    h = k.at((0, 2.24, .34), (-6, 0, 0))
    c = Casca(h, .47, .44, .48)
    c.bola("Ave", ESPUMA, 8, 5)
    c.mascara(a=16, h=24, ate=94, n=5)
    c.olhos(g=33, a=17, r=.16, n=7, olha=(.2, -.3), brilho=False, folga=1.09)
    # o bico: a tampa em cima e a bolsa embaixo, com as moedas
    h.ball("Pe", AMARELO, 1.0, pos=(0, .02, 1.12), rot=(-16, 0, 0), scale=(.22, .09, .9), seg=6, rings=3)
    roda(h.at((0, -.36, 1.0), (-4, 0, 0)), "Bolsa", CORAL, [(0, -.62), (.6, -.46), (.92, -.08), (1.0, .06)], 9, sx=.44, sz=.86)
    h.flat("Mascara", TINTA, oval(.4, .8, 9, 0, 1.0), y=-.33)
    for x, z, g in ((-.1, .78, 24), (.14, 1.08, -30), (-.06, 1.38, 14)):
        h.cyl("Ouro", OURO, .07, .2, pos=(x, -.26 + .05 * (z > 1), z), rot=(g, 20, g * .5), seg=7, mat=METAL)
    for g, l in ((-26, .3), (0, .36), (24, .28)):  # o topete
        h.lathe("Ave", ESPUMA, [(.08, 0), (0, l)], pos=(0, .36, -.1), rot=(-20, 0, g), seg=3)


def isopor(B, x, cor, tampa=("Creme", CREME)):
    """Uma caixa térmica, com a tampa, a alça e o floco de neve."""
    q = B.at((x, 0, 0))
    o = soft(rect(3.74, 2.86), .36, 2)
    volta(q, *cor, o, [(.14, 0), (.0, .22), (.0, 2.04)])
    volta(q, *tampa, o, [(.02, 2.04), (-.07, 2.1), (-.07, 2.56), (.06, 2.8)])
    for z in (-.55, .55):
        q.box(*tampa, (.2, .24, .24), pos=(math.copysign(1.94, x), 1.42, z))
    q.box(*tampa, (.16, .2, 1.34), pos=(math.copysign(2.08, x), 1.42, 0))
    return q


def mesao():
    m = nk.dentro("Mesao", LOJA)
    B = nk.Kit(m).at((0, 0, BALCAO_D), (0, 180, 0))  # x para a direita de quem compra, z para a rua
    # as duas caixas térmicas; numa delas mora o pinguim
    a, b = isopor(B, -2.3, ("Aqua", AQUA)), isopor(B, 2.3, ("Coral", CORAL))
    for i in range(3):
        a.at((.0, 1.05, 1.445), (0, 0, 60 * i)).decal("Creme", CREME, rect(1.2, .15), z=.002 * i)
    for i in range(6):
        t = math.radians(60 * i)
        a.at((.42 * math.cos(t), 1.05 + .42 * math.sin(t), 1.445), (0, 0, 60 * i)).decal("Creme", CREME, [(0, -.0), (.2, -.16), (.2, -.04), (.08, 0), (.2, .04), (.2, .16)], z=.008)
    b.decal("Mascara", TINTA, soft([(-1.4, 1.3), (1.4, 1.3), (1.4, 2.06), (-1.4, 2.06)], [.36, .36, .04, .04], 2), z=1.45)
    c = Casca(b.at((.1, 1.62, 1.22), (0, -8, 0)), .62, .56, .42)
    c.bola("Tuba", TUBA2, 8, 4)
    c.fita("Creme", CREME, [-46, -16, 16, 46], -46, 30, 1.04)
    c.mascara(a=14, h=17, ate=84, n=6, no=False, folga=1.07)
    c.olhos(g=26, a=14, r=.17, n=7, olha=(-.3, .1), brilho=False, folga=1.1)
    c.k.ball("Pe", AMARELO, 1.0, pos=(0, -.12, .5), scale=(.17, .1, .26), seg=5, rings=2)
    for l in (-1, 1):  # as asas segurando a beirada
        b.ball("Tuba", TUBA2, 1.0, pos=(.1 + l * .86, 1.32, 1.5), rot=(0, 0, l * 22), scale=(.2, .36, .12), seg=5, rings=3)
    for x, y, z, g in ((-1.0, 1.42, 1.5, 12), (1.12, 1.44, 1.48, -24), (.62, .14, 1.66, 34), (-.7, .14, 1.62, 8)):  # o gelo
        B.at((2.3 + x, y, z), (0, g, 0)).box("Gelo", GELO, (.32, .28, .32))
    # o tampo: um pranchão com o bico para a direita
    o = prancha(10.9, 3.42, 6, bico=3.4, rabo=6)
    B.at((0, 2.99, 0), (90, 0, 0)).slab("Sol", AMARELO, o, .42, r=.12)
    for x0, x1 in ((-4.6, -4.25), (-4.05, -3.9)):
        h = 1.71 * .86
        B.flat("Coral", CORAL, [(x0, -h), (x1, -h), (x1, h), (x0, h)], y=3.212)
    B.flat("Creme", CREME, [(-3.7, -.1), (4.7, -.07), (4.7, .07), (-3.7, .1)], y=3.21)
    pelicano(B.at((3.6, 3.2, -.2), (0, -18, 0), .9))
    # a pilha de parafina mordida e a campainha de coco
    q = B.at((-4.3, 3.21, .1))
    for y, g, cor in ((0, 12, ("Rosa", ROSA)), (.3, -16, ("Gelo", GELO))):
        q.at((0, y + .15, 0), (0, g, 0)).box(*cor, (1.0, .3, .7), r=.07)
    q.at((.05, .74, 0), (0, 30, 0)).slab("Rosa", ROSA, mordida(nk.ccw(soft(rect(.9, .62), .1, 1)), .5, .3, .3, 2), .3, rot=(90, 0, 0))
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- a ciranda
CIRANDA = (0.0, 10.2, 11.0)


def peixinho(q, cor, s=1.0):
    """De lado, nadando para +x, de olho arregalado."""
    q = q.at((0, 0, 0), (0, 0, 0), s)
    q.ball("Ciranda", cor, 1.0, scale=(.46, .36, .22), seg=7, rings=4)
    for v in (1, -1):
        q.faces("Ciranda", cor, [[(-.36, 0, 0), (-.86, -.34, 0), (-.72, 0, 0), (-.86, .34, 0)][::v], [(-.1, .3, 0), (-.34, .56, 0), (.14, .5, 0), (.16, .3, 0)][::-v]])
        w = q.at((.2, .08, v * .16), (0, 90 - v * 62, 0) if v > 0 else (0, 152, 0))
        w.decal("Ciranda", OLHO, oval(.17, .18, 7), z=.06)
        w.decal("Ciranda", TINTA, oval(.08, .09, 5, -.04 * v, 0), z=.075)
    q.ball("Ciranda", TINTA, 1.0, pos=(.45, -.1, 0), scale=(.05, .08, .07), seg=4, rings=2)


def vivo():
    """O móbile: o tubarãozinho de guardanapo corre atrás de três peixinhos, e nunca alcança."""
    m = nk.dentro("Vivo", LOJA)
    m.spin("Ciranda", CIRANDA, (0, 1, 0))
    k = nk.Kit(m).at(CIRANDA)
    R = 3.1
    k.wire("Ciranda", MADEIRA, [(0, 1.76, 0), (0, .95, 0)], .07, seg=3)
    k.torus("Ciranda", CORAL, .92, .24, pos=(0, .95, 0), seg=10, tseg=5)
    for g in (0, 90):
        k.at((0, .95, 0), (0, g, 0)).tube("Ciranda", MADEIRA, [(-1.6, 0, 0), (1.6, 0, 0)], .1, seg=4, caps=0)
    for g, cor, s in ((0, None, 1), (62, AMARELO, .95), (100, ROSA, .86), (140, CORAL, 1.0)):
        # o giro é o da mão direita em volta de +y: quem está em +x anda para -z
        q = k.at((0, 0, 0), (0, g, 0)).at((R, 0, 0), (0, 90, 0))
        q.wire("Ciranda", MADEIRA, [(0, .3, 0), (0, .95, 0)], .035, seg=3)
        q.at((0, .95, 0)).tube("Ciranda", MADEIRA, [(0, 0, -R + 1.0), (0, 0, .15)], .08, seg=4, caps=0)
        if cor:
            peixinho(q.at((0, .04 + .1 * math.sin(g), 0), (0, 0, 8 * math.cos(g))), cor, s)
            continue
        q = q.at((0, 0, 0), (0, 0, 4))
        q.tube("Ciranda", TUBA, [(-1.45, .1, 0), (-.8, .04, 0), (0, 0, 0), (.6, .02, 0), (1.12, .1, 0)], [.1, .36, .56, .5, .2], seg=8, caps=1)
        q.ball("Ciranda", OLHO, 1.0, pos=(.12, -.2, 0), scale=(.8, .42, .42), seg=7, rings=3)
        # a boca aberta, colada na barriga redonda, e a fileira de dentes no beiço de cima
        def pele(x, a, f=1.05):
            r, y = (.56 - .1 * x, .033 * x) if x < .6 else (.5 - .577 * (x - .6), .02 + .154 * (x - .6))
            return (x, y - r * f * math.cos(math.radians(a)), r * f * math.sin(math.radians(a)))
        boca = [(1.1, 20), (1.0, 62), (.84, 74), (.66, 66), (.52, 24)]
        q.faces("Ciranda", TINTA, [[pele(xa, u * a), pele(xa, v * a), pele(xb, v * b), pele(xb, u * b)] for (xa, a), (xb, b) in zip(boca, boca[1:]) for u, v in ((-1, 0), (0, 1))])
        for a in (-52, -26, 0, 26, 52):
            x = 1.08 - .0022 * abs(a)
            q.faces("Ciranda", OLHO, [[pele(x, a - 12, 1.12), pele(x, a + 12, 1.12), pele(x - .2, a, 1.14)]])
        for v in (1, -1):
            q.faces("Ciranda", TUBA, [[(-1.3, .1, 0), (-1.95, .74, 0), (-1.72, .1, 0), (-1.9, -.36, 0)][::-v], [(-.42, .44, 0), (-.5, 1.06, 0), (-.05, .66, 0), (.22, .48, 0)][::-v],
                                       [(.1, -.12, v * .5), (-.42, -.42, v * 1.12), (-.3, -.1, v * .5)][::v]])
            q.faces("Ciranda", TUBA, [[(.1, -.12, v * .5), (-.3, -.1, v * .5), (-.42, -.42, v * 1.12)][::v]])  # a nadadeira por baixo (em outra chamada: na mesma não entrava)
            w = q.at((.62, .2, v * .4), (0, 0 if v > 0 else 180, 0))
            w.decal("Ciranda", OLHO, oval(.15, .16, 7), z=.09)
            w.decal("Ciranda", TINTA, oval(.07, .08, 5, .05 * v, 0), z=.1)
            for w in (v, -v):  # o guardanapo, que da sala se vê por baixo
                q.faces("Ciranda", OLHO, [[(.3, -.36, v * .44), (-.1, -.86, v * .3), (.52, -.9, v * .22), (.62, -.36, v * .42)][::w]])
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os móveis
def rack():
    """Cinco pranchas à venda; a segunda é um peixe-espada prendendo a respiração e a quarta é a tábua de passar de alguém."""
    m = nk.movel("RackPranchas", LOJA)
    F = rua(m)
    F.box("Madeira", MADEIRA, (7.95, .5, 2.7), pos=(0, .25, -.1), r=.1)
    F.tube("Madeira", MADEIRA, [(-3.82, 3.6, .1), (3.82, 3.6, .1)], .19, seg=6, caps=1)
    for x in (-3.8, 3.8):
        F.box("Madeira2", MADEIRA2, (.32, 4.1, .34), pos=(x, 2.4, -.95))
        F.box("Madeira2", MADEIRA2, (.3, .34, 1.3), pos=(x, 3.6, -.42))
    for x in (-2.37, -.79, .79, 2.37):  # os pinos entre uma e outra
        F.lathe("Madeira2", MADEIRA2, [(.14, 0), (0, .7)], pos=(x, 3.62, .16), rot=(78, 0, 0), seg=4)
    # 1: a do hibisco
    q = F.at((-3.16, .5, -.42), (-4, 0, 0))
    r = tabua(q, "Coral", CORAL, [(x, y + 3.55) for x, y in em_pe(prancha(7.1, 1.4, 4))], .3)
    listra(r.at((0, 3.55, 0)), "Creme", CREME, 7.1, 1.4, -.12, .12, -.92, .9, 3)
    flor(r.at((0, 5.0, .01)), .62, cor=CREME, miolo=AMARELO)
    # 2: o peixe-espada
    q = F.at((-1.58, .5, .0))
    roda(q, "Tuba", TUBA2, [(.2, .5), (.52, 1.7), (.69, 3.3), (.62, 4.8), (.2, 5.95), (0, 7.85)], 8, a0=0, a1=360)
    q.ball("Creme", CREME, 1.0, pos=(0, 3.1, .3), scale=(.46, 1.75, .46), seg=7, rings=3)
    for v in (1, -1):  # as nadadeiras e o rabo, dos dois lados
        q.faces("Tuba", TUBA2, [o[::v] for o in ([(-.12, .7, -.1), (-.7, .02, .1), (0, .34, .0)], [(.12, .7, -.1), (0, .34, 0), (.7, .02, .1)], [(-.6, 3.7, .1), (-1.0, 2.7, .3), (-.62, 3.0, .15)], [(.6, 3.7, .1), (.62, 3.0, .15), (1.0, 2.7, .3)])])
    c = Casca(q, .6, .9, .58, pos=(0, 4.75, .02))
    c.mascara(a=2, h=17, ate=82, n=6, no=False, folga=1.06)
    c.olhos(g=33, a=2, r=.21, n=8, olha=(.8, 0), brilho=False, folga=1.09)
    q.decal("Mascara", TINTA, rect(.34, .07, 0, 4.0), z=.72)
    q.lathe("Aqua", AQUA, [(0, -.16), (.12, -.03), (0, .28)], pos=(.74, 5.5, .2), rot=(0, 0, -20), seg=4)
    # 3: o pranchão com a mordida
    q = F.at((0, .5, -.42), (-3, 0, 0))
    r = tabua(q, "Sol", AMARELO, mordida(nk.ccw([(x, y + 3.95) for x, y in em_pe(prancha(7.9, 1.5, 5))]), .8, 5.6, .55), .3)
    for a, b in ((-.76, -.68), (-.62, -.58)):
        listra(r.at((0, 3.95, 0)), "Aqua", AQUA, 7.9, 1.5, -1, 1, a, b, 1)
    listra(r.at((0, 3.95, 0)), "Aqua", AQUA, 7.9, 1.5, -.14, .14, -.5, .84, 3)
    # 4: a tábua de passar, com o pano florido e a marca do ferro
    q = F.at((1.58, .5, -.3), (-3, 0, 0))
    o = soft([(-.62, .5), (.62, .5), (.62, 4.6), (.24, 6.5), (-.24, 6.5), (-.62, 4.6)], [.12, .12, 1.2, .22, .22, 1.2], 2)
    r = tabua(q, "Rosa", ROSA, o, .22)
    for x, y in ((-.3, 1.1), (.28, 1.9), (.36, 3.95), (.02, 5.95), (-.3, 2.7)):
        r.decal("Creme", CREME, oval(.16, .16, 7, x, y), z=0)
    r.at((-.05, 4.75, 0), (0, 0, 9)).decal("Madeira2", MADEIRA2, [(-.36, -.6), (.36, -.6), (.36, 0), (.2, .42), (0, .66), (-.2, .42), (-.36, 0)], z=.004)
    for l in (-1, 1):
        q.tube("Tuba", TUBA2, [(l * .5, .02, .5), (l * -.42, 2.9, .3)], .07, seg=3, caps=0)
    # 5
    q = F.at((3.16, .5, -.42), (-4, 0, 0))
    r = tabua(q, "Aqua", AQUA, [(x, y + 3.35) for x, y in em_pe(prancha(6.7, 1.4, 4))], .3)
    for a, b in ((.1, .2), (.28, .34)):
        listra(r.at((0, 3.35, 0)), "Creme", CREME, 6.7, 1.4, -1, 1, a, b, 1)
    listra(r.at((0, 3.35, 0)), "Creme", CREME, 6.7, 1.4, -.12, .12, -.92, .02, 2)
    return nk.pronto(m)


def arara():
    """As boias penduradas (a de salva-vidas, a rosquinha que alguém provou e o flamingo) e o siri que enche tudo no pulmão."""
    m = nk.movel("AraraBoias", LOJA)
    F = rua(m).at((0, 0, -.12))
    F.tube("Madeira", MADEIRA, [(-3.8, 6.9, -.4), (3.8, 6.9, -.4)], .18, seg=5, caps=1)
    for x in (-3.5, 3.5):
        F.tube("Madeira", MADEIRA, [(x, .2, -.5), (x, 7.3, -.42)], .17, seg=5, caps=0)
        F.lathe("Madeira2", MADEIRA2, [(.55, 0), (0, .56)], pos=(x, 0, -.5), seg=7)
    boia(F, "Coral", [CORAL, CORAL, CREME], 1.0, .42, 12, 3, pos=(-2.2, 5.3, .0), rot=(0, 0, 15))
    # a rosquinha: a calda rosa, o granulado e a dentada
    def massa(i, j):
        return ("Rosa", ROSA) if j == 1 else ("Caramelo", CARAMELO)
    boia(F, "Rosa", massa, .96, .5, 12, 3, pos=(.35, 5.35, .1), rot=(0, 0, 8), falta=(1, 2), corte=("Caramelo", CARAMELO))
    q = F.at((.35, 5.35, .1), (0, 0, 8))
    for i in range(8):
        a = math.radians(98 + 35 * i)
        R = .96 + (.13, -.12, .02)[i % 3]
        q.at((R * math.cos(a), R * math.sin(a), .46), (0, 0, 57 * i)).decal(*(("Sol", AMARELO), ("Aqua", AQUA), ("Creme", CREME))[i % 3], rect(.26, .1), z=.01)
    # o flamingo
    q = F.at((2.55, 4.55, .1))
    boia(q, "Rosa", [ROSA], .86, .42, 9, 3)
    q.wire("Rosa", ROSA, [(-.2, .7, .3), (-.42, 1.5, .5), (-.2, 2.1, .56), (.12, 2.2, .56)], .21, seg=5)
    q.ball("Rosa", ROSA, .34, pos=(.2, 2.16, .56), seg=7, rings=3)
    q.wire("Creme", CREME, [(.42, 2.14, .58), (.8, 2.02, .6)], .15, seg=4)
    q.lathe("Mascara", TINTA, [(.17, 0), (0, .42)], pos=(.76, 2.05, .6), rot=(0, 0, -152), seg=4)
    q.at((.24, 2.24, .86)).decal("Olho", OLHO, oval(.12, .13, 7), z=.03)
    q.at((.27, 2.23, .86)).decal("Mascara", TINTA, oval(.055, .065, 5), z=.045)
    for x, y in ((-2.2, 6.72), (.35, 6.8), (2.4, 6.85)):  # os cordões
        F.faces("Creme", CREME, [[(x - .07, y - .15, -.02), (x + .07, y - .15, -.02), (x + .07, 7.05, -.2), (x - .07, 7.05, -.2)]])
    # o siri de bochecha cheia soprando a boia murcha
    q = F.at((-1.3, .02, .5), (0, 16, 0), 1.22)
    c = siri(q, mascara=False, garras=(-30, 12), olho=1)
    for l in (-1, 1):
        q.at((l * .36, .52, .5), (80, 0, l * -14)).dome("Rosa", ROSA, .27, .24, seg=7, rings=1)
    p = c.p(0, -10, 1.0)
    q.wire("Creme", CREME, [(0, p[1] + .56, p[2]), (.75, .34, 1.1)], .07, seg=3)
    # a boia de pato, ainda vazia: o corpo no chão e a cabeça caída para o lado
    q = F.at((1.35, 0, 1.0), (0, -10, 0))
    q.dome("Aqua", AQUA, 1.0, .5, scale=(1.35, 1, .74), seg=7, rings=2)
    q.dome("Aqua", AQUA, .46, .52, pos=(1.36, 0, .1), seg=6, rings=2)
    q.lathe("Coral", CORAL, [(.17, 0), (0, .4)], pos=(1.72, .2, .28), rot=(96, 50, 0), seg=4)
    return nk.pronto(m)


# ------------------------------------------------------------------------------------------------- os itens
LARANJA = rgb(255, 146, 44)


def nadadeira(q, giro=0.0):
    """Um pé de pato de verdade: a sapata amarela, a boca do pé e a pata de três dedos com a pele no meio. A sola para trás."""
    q = q.at((0, 0, 0), (0, 0, giro))
    beira = [(-.36, .55, .06), (-.86, 1.6, .12), (-.76, 1.93, .16), (-.42, 1.7, -.03), (-.18, 2.1, .18)]
    beira += [(-x, y, z) for x, y, z in beira[::-1]]
    n = len(beira) - 1
    meio = [(-.22 * math.cos(math.pi * i / n), .6 + .3 * math.sin(math.pi * i / n), .14) for i in range(n + 1)]
    volta_ = lambda p: (p[0], p[1], p[2] - .14)  # noqa: E731 - o mesmo ponto, do lado da sola
    q.faces("Item", LARANJA, [f for i in range(n) for a, b, c, d in [(meio[i], meio[i + 1], beira[i + 1], beira[i])] for f in ([a, b, c, d], [volta_(p) for p in (a, d, c, b)], [d, c, volta_(c), volta_(d)])])
    q.ball("Item", AMARELO, 1.0, pos=(0, .56, .1), scale=(.43, .56, .35), seg=8, rings=3)
    q.at((0, .74, .41), (-20, 0, 0)).decal("Item", TINTA, oval(.2, .17, 7), z=.03)


def pe_de_pato():
    """Comum: o par de pés de pato que são pés de pato, com os óculos de mergulho e o respirador."""
    m = nk.item("PeDePato", LOJA)
    F = rua(m).at((0, .02, 0))
    nadadeira(F.at((-.5, 0, -.12), (0, 14, 0)), 8)
    nadadeira(F.at((.5, 0, -.12), (0, -14, 0)), -8)
    q = F.at((-.06, .36, .66), (-18, 0, 5))
    fora, dentro = soft(rect(1.3, .64), .27, 2), soft(rect(1.04, .4), .17, 2)
    n = len(fora)
    for a, b, za, zb in ((fora, dentro, .1, .16), (fora, fora, -.12, .1), (dentro, dentro, .16, .1)):
        q.faces("Item", CORAL, [[(*a[i], za), (*a[(i + 1) % n], za), (*b[(i + 1) % n], zb), (*b[i], zb)] for i in range(n)])
    q.faces("Item", CORAL, [[(x, y, -.12) for x, y in fora][::-1]])
    q.decal("Item", AQUA, dentro, z=.1)
    q.decal("Item", OLHO, [(-.4, -.1), (-.28, -.1), (-.12, .14), (-.24, .14)], z=.115)
    F.tube("Item", AMARELO, [(.62, .11, .66), (1.0, .16, .54), (.98, 1.86, .26)], .1, seg=5, caps=0)
    F.tube("Item", CORAL, [(.98, 1.78, .27), (.97, 2.14, .22)], .13, seg=5, caps=1)
    return nk.pronto(m)


def prancha_tubarao():
    """Raro: a prancha que morde. De pé no próprio rabo, de boca aberta para cima."""
    m = nk.item("PranchaTubarao", LOJA)
    F = rua(m)
    lado = [(.14, .15), (.58, 0), (.37, .4), (.5, .66), (.6, 1.0), (.645, 1.4), (.63, 1.8), (.56, 2.14), (.42, 2.52), (.3, 2.76), (.2, 2.5), (.1, 2.24)]
    corpo = [(-x, y) for x, y in lado[::-1]] + [(0, .32)] + lado + [(0, 2.02)]
    for g in (0, 180):  # as duas metades, de beirada redonda
        tabua(F, "Item", TUBA, corpo, .15, rot=(0, g, 0), chanfro=.07)
    q = F.at((0, 0, .155))
    q.decal("Item", CREME, [(-.24, .6), (.24, .6), (.38, .9), (.42, 1.26), (.3, 1.54), (0, 1.66), (-.3, 1.54), (-.42, 1.26), (-.38, .9)], z=0)
    for l in (-1, 1):
        q.faces("Item", CORAL2, [[(l * .3, 2.64, 0), (l * .42, 2.36, 0), (l * .3, 2.06, 0), (0, 1.84, 0), (0, 2.02, 0), (l * .1, 2.24, 0)][::-l]])
        for (x, y), g in (((l * .27, 2.62), 24), ((l * .2, 2.46), 24), ((l * .12, 2.28), 30)):  # os dentes na beirada da boca
            F.at((x, y, 0), (0, 0, l * (58 + g))).faces("Item", OLHO, [[(-.1, -.02, z), (.1, -.02, z), (0, .22, 0)][::1 if z > 0 else -1] for z in (.07, -.07)])
        F.at((l * .36, 1.88, .15)).dome("Item", OLHO, .21, .13, rot=(90, 0, 0), scale=(1, 1, 1.1), seg=9, rings=1)
        F.at((l * .32, 1.9, .285)).decal("Item", TINTA, oval(.09, .11, 7), z=0)
        F.at((l * .36, 2.1, .29), (-8, 0, l * 24)).decal("Item", TINTA, rect(.46, .12), z=0)
        # as nadadeiras do lado
        F.prism("Item", TUBA2, [(l * .55, 1.5), (l * 1.0, 1.24), (l * 1.28, .86), (l * .9, .94), (l * .55, 1.02)][::-l], .14)
        for i in range(3):
            q.decal("Item", TUBA2, rect(.24, .05, l * .46, 1.52 - .11 * i), z=.002)
    F.at((0, 1.3, -.1), (0, -90, 0)).prism("Item", TUBA2, [(-.1, -.46), (-.1, .46), (-.46, .2), (-.78, -.36)], .14)  # a barbatana, nas costas
    q.decal("Item", CORAL, [(-.06, .4), (.06, .4), (.06, 1.76), (-.06, 1.76)], z=.004)  # a listra de prancha
    F.wire("Item", AMARELO, [(-.3, .34, .16), (-.66, .12, .4), (-.1, .08, .66), (.52, .14, .58)], .065, seg=4)  # a cordinha e a tornozeleira
    for perfil in ([(.24, -.11), (.24, .11)], [(.24, .11), (.24, -.11)]):
        roda(F.at((.74, .22, .56), (38, 0, -10)), "Item", CORAL, perfil, 6)
    return nk.pronto(m)


def concha_perola():
    """Épico: a concha abriu e a pérola, de máscara, foi pega no pulo."""
    m = nk.item("ConchaPerola", LOJA)
    F = rua(m).at((0, 0, .12))
    fora_, dentro_, fio = rgb(206, 116, 190), rgb(255, 180, 194), OURO

    def valva(q, r, n=8):
        """Meia concha: o leque de gomos, por fora e por dentro, com o beiço de ouro. Aberta para +y; a dobradiça em z = 0 e a borda em +z."""
        an = [math.radians(-68 + 136 * i / n) for i in range(n + 1)]
        def p(i, t, d):
            a, g = an[i], (1.0 if i % 2 else .92)
            return (r * g * t * math.sin(a) * (1.06 if t == 1 else 1), -r * .42 * math.sin(math.pi * min(1, .2 + .8 * t)) ** .8 * (1.0 if i % 2 else .86) + d, r * (g * t * (.35 + .65 * math.cos(a)) * 1.25 - .02))
        ts = (.06, .5, 1.0)
        for d, cor, v, tt in ((0.0, fora_, 1, ts), (.09, dentro_, -1, ts if n > 8 else ts[::2])):  # a pérola esconde o miolo da de baixo
            q.faces("Item", cor, [[p(i, a, d), p(i + 1, a, d), p(i + 1, b, d), p(i, b, d)][::v] for i in range(n) for a, b in zip(tt, tt[1:])])
        q.faces("Item", fio, [[p(i, 1.0, -.02), p(i + 1, 1.0, -.02), p(i + 1, 1.0, .11), p(i, 1.0, .11)] for i in range(n)])
        q.faces("Item", fio, [[p(e, t0, 0), p(e, t1, 0), p(e, t1, .09), p(e, t0, .09)][::s] for e, s in ((0, 1), (n, -1)) for t0, t1 in zip(ts, ts[1:])])
    valva(F.at((0, .58, -.95)), 1.34)
    valva(F.at((0, .62, -.92), (-112, 0, 0), None).at((0, 0, 0), (0, 0, 180)), 1.3, 10)
    F.tube("Item", fio, [(-.42, .52, -.96), (.42, .52, -.96)], .16, seg=5, caps=1, mat=METAL)
    c = Casca(F, .56, .55, .55, pos=(0, .93, -.04), rot=(-6, 0, 5))
    c.bola("Item", rgb(250, 238, 244), 10, 5)
    c.mascara(a=8, h=20, ate=100, n=7, label="Item")
    for l in (-1, 1):  # os olhos arregalados, virados para a porta
        c.disco("Item", OLHO, l * 24, 8, .16, .18, 1.06, 8)
        c.disco("Item", TINTA, l * 24 + 6, 8, .075, .085, 1.09, 5)
    c.disco("Item", CORAL2, 0, -34, .1, .08, 1.04, 6)
    nk.faisca(F, "Item", AMARELO, (.98, 1.6, .35), .26)
    return nk.pronto(m)


def moveis():
    return [rack(), arara()]


def itens():
    return [pe_de_pato(), prancha_tubarao(), concha_perola()]


def build():
    return [telhado(), fachada(), sala(), mesao(), vivo(), *moveis(), *itens()]


if __name__ == "__main__":
    lp.run(build)
