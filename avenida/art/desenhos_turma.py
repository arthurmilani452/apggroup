"""
A turma dos desenhos (veja desenhos_base.py): os bichos do jogo, mascarados. Cada função desenha o bicho em pé, com os pés em y = 0 e olhando para +Z
(para quem olha), com uns 4 de altura; quem chama gira.
"""
import math

from desenhos_base import *  # noqa: F401,F403
from desenhos_base import BRANCO, C, NOITE, OURO, TINTA, aim, arredonda, curva, macio, no_da_mascara, olho, on_ball, shape_faixa


def cabeca_de_pombo(m, mascara=True):
    """A cabeça, com o meio dela na origem: a máscara, os olhões e o bico com a carninha branca em cima."""
    cab, h = (0, 0, 0), (0.84, 0.8, 0.84)
    m.sphere("Cabeca", C(118, 132, 184), 1.0, cab, scale=h, segments=44, rings=28)
    if mascara:
        m.add("Mascara", NOITE, shape_faixa, c=cab, h=h, y0=-0.2, y1=0.42, fora=0.05)
        no_da_mascara(m, (0, 0.08, -0.9), lado=-1)
    for s in (-1, 1):
        olho(m, cab, tuple(v + 0.05 for v in h), (s * 0.56, 0.12, 0.84), 0.38, olha=(-0.25, 0.05), branco=C(255, 236, 190) if not mascara else BRANCO)
    with m.em((0, -0.22, 0.76), (96, 0, 0)):
        m.lathe("Bico", C(255, 190, 40), macio([(0.0, -0.25), (0.27, -0.2), (0.24, 0.1), (0.13, 0.42), (0.0, 0.56)]), segments=30)
    m.sphere("Cera", BRANCO, 0.2, (0, -0.03, 0.82), scale=(1.15, 0.7, 0.9), segments=22, rings=14)


def pombo(m, mascara=True):
    corpo, asa, escura = C(150, 164, 206), C(186, 198, 232), C(84, 94, 142)
    verde, roxo, pe = C(46, 188, 156), C(148, 96, 206), C(255, 112, 138)
    # o corpo de pera, inclinado, e o rabo em leque
    m.sphere("Corpo", corpo, 1.0, (0, 1.42, -0.1), rot=(-14, 0, 0), scale=(1.02, 0.98, 1.36), segments=44, rings=28)
    for k, a in enumerate((-22, 0, 22)):
        with m.em((0, 1.35, -1.25), (16, a, 0)):
            m.sphere("Rabo", escura if k != 1 else C(104, 114, 164), 0.42, (0, 0, -0.72), scale=(0.72, 0.26, 1.7), segments=28, rings=16)
    # o pescoço de óleo: roxo embaixo, verde em cima
    m.sphere("Peito", roxo, 0.8, (0, 1.86, 0.5), scale=(1.0, 0.86, 0.92), segments=36, rings=22)
    m.sphere("Pescoco", verde, 0.72, (0, 2.3, 0.56), scale=(1.0, 0.8, 0.96), segments=36, rings=22)
    with m.em((0, 3.0, 0.62)):
        cabeca_de_pombo(m, mascara)
    # as asas, com as duas listras de pombo de praça
    for s in (-1, 1):
        with m.em((s * 0.94, 1.5, -0.12), (-14, s * 8, s * 6)):
            m.sphere("Asa", asa, 1.0, (0, 0, -0.2), scale=(0.26, 0.66, 1.22), segments=36, rings=22)
            for z in (-0.42, -0.86):
                m.tube("Listra", escura, [(s * 0.25, 0.42, z + 0.1), (s * 0.31, 0.0, z), (s * 0.22, -0.42, z - 0.16)], 0.1, segments=12)
    for s in (-1, 1):
        m.tube("Pe", pe, [(s * 0.36, 0.7, 0.05), (s * 0.38, 0.14, 0.12)], 0.12, segments=14)
        for a in (-34, 0, 34):
            x = math.radians(a)
            m.tube("Pe", pe, [(s * 0.38, 0.12, 0.1), (s * 0.38 + 0.46 * math.sin(x), 0.09, 0.1 + 0.46 * math.cos(x))], 0.1, segments=12)


def bocao(m, p, w, cor=TINTA, r=0.06, torto=0.0, aberto=None):
    """Um sorriso: a linha em curva (torto: um canto mais alto). aberto: a cor da língua, para a boca aberta."""
    x, y, z = p
    linha = [(x + w * t, y - 0.5 * w * (1 - t * t) + torto * t, z - 0.12 * w * t * t) for t in (-1, -0.6, -0.2, 0.2, 0.6, 1)]
    if aberto:
        fora = [(q[0], q[1]) for q in linha] + [(x + w * 0.9, y + torto + 0.03), (x - w * 0.9, y - torto + 0.03)]
        m.fofo("Boca", C(120, 20, 40), fora, r=0.1, alto=0.06, pos=(0, 0, z), passo=0.06)
        m.sphere("Lingua", aberto, w * 0.42, (x, y - w * 0.36, z + 0.05), scale=(1, 0.5, 0.3), segments=20, rings=12)
    m.tube("Boca", cor, linha, r, segments=12)


def bigodes(m, p, lado, comp=0.9, cor=BRANCO):
    x, y, z = p
    for g in (-14, 4, 22):
        a = math.radians(g)
        m.tube("Bigode", cor, [(x, y + 0.1 * g / 22, z), (x + lado * comp * math.cos(a), y + comp * math.sin(a), z - 0.15)], [0.055, 0.025], segments=8)


def gato(m, mascara=True, pelo=C(250, 148, 52), listra=C(206, 92, 28), creme=C(255, 238, 208), pano=C(44, 34, 78), corpo=True, ponta=True):
    """O gato do beco, da cabeça até o peito, com cara de quem não fez nada."""
    c, h = (0, 2.55, 0), (1.62, 1.3, 1.25)
    if corpo:
        m.sphere("Corpo", pelo, 1.0, (0, 0.55, -0.35), scale=(1.5, 1.45, 1.05), segments=44, rings=26)
        m.sphere("Peito", creme, 1.0, (0, 0.4, 0.05), scale=(0.95, 1.12, 0.82), segments=36, rings=22)
    m.sphere("Cabeca", pelo, 1.0, c, scale=h, segments=52, rings=32)
    for s in (-1, 1):
        orelha = arredonda([(s * -0.62, 0.0), (s * 0.62, 0.0), (s * 0.34, 1.4)][::s], [0.2, 0.2, 0.26])
        with m.em((s * 0.98, 3.2, -0.1), (0, s * 14, -s * 14)):
            m.fofo("Orelha", pelo, orelha, r=0.32, alto=0.26, passo=0.1)
            m.fofo("Dentro", C(255, 146, 174), [(x * 0.58, y * 0.6 + 0.16) for x, y in orelha], r=0.1, alto=0.08, pos=(0, 0, 0.2), passo=0.08)
        # as bochechas brancas, as listras e os bigodes
        m.sphere("Focinho", creme, 0.52, (s * 0.4, 2.06, 0.98), scale=(1.05, 0.8, 0.72), segments=30, rings=18)
        for k, y in enumerate((0.02, -0.34)):
            ps = [on_ball(c, h, (s * a, y + b, 0.55), -0.01)[0] for a, b in ((1.7, 0.1), (1.25, 0.04), (0.95, 0.0))]
            m.tube("Listra", listra, ps, [0.05, 0.12, 0.05], segments=12)
        bigodes(m, (s * 0.72, 2.0, 1.32), s)
    for x, y0 in ((0, 0.52), (-0.34, 0.64), (0.34, 0.64)):
        ps = [on_ball(c, h, (x, y, z), -0.01)[0] for y, z in ((y0, 0.9), (0.85, 0.62), (1.0, 0.25))]
        m.tube("Listra", listra, ps, [0.05, 0.13, 0.08], segments=12)
    if mascara:
        def alto(a):
            return 0.09 + 0.2 * math.exp(-((abs(math.degrees((a + math.pi) % (2 * math.pi) - math.pi)) - 27) / 26) ** 2)
        m.add("Mascara", pano, shape_faixa, c=c, h=h, y0=lambda a: 0.14 - alto(a), y1=lambda a: 0.14 + alto(a), fora=0.07, seg=96)
        if ponta:
            no_da_mascara(m, (1.6, 2.7, -0.35), 1, pano, 1.1)
    for s in (-1, 1):
        olho(m, c, tuple(v + 0.07 for v in h), (s * 0.62, 0.17, 0.95), 0.42, olha=(0.55, 0.0), cor=TINTA, branco=C(232, 255, 170), pupila=0.5)
    m.sphere("Nariz", C(255, 120, 150), 0.17, (0, 2.34, 1.42), scale=(1.25, 0.8, 0.8), segments=22, rings=14)
    for s in (-1, 1):
        m.tube("Boca", TINTA, [(0, 2.22, 1.42), (s * 0.08, 2.06, 1.4), (s * 0.3, 1.97, 1.36), (s * 0.5, 2.06, 1.28)], 0.045, segments=10)
    m.fofo("Dente", BRANCO, arredonda([(0.2, 2.02), (0.38, 2.04), (0.28, 1.8)], 0.03), r=0.05, pos=(0, 0, 1.36), passo=0.05)


def capivara(m, mascara=True, pelo=C(182, 118, 66), escuro=C(134, 80, 44), claro=C(214, 156, 98), laranja=True, pano=NOITE, corpo=True, ponta=True):
    """A capivara de praça: a calma em pessoa, com uma laranja na cabeça."""
    c, h = (0, 2.6, -0.2), (1.3, 1.12, 1.35)
    if corpo:
        m.sphere("Corpo", pelo, 1.0, (0, 0.55, -0.5), scale=(1.65, 1.5, 1.25), segments=44, rings=26)
    m.sphere("Cabeca", pelo, 1.0, c, scale=h, segments=52, rings=32)
    for s in (-1, 1):
        with m.em((s * 1.02, 3.5, -0.5), (0, s * 22, -s * 32)):
            m.sphere("Orelha", pelo, 0.36, scale=(0.86, 1.05, 0.5), segments=26, rings=16)
            m.sphere("Dentro", escuro, 0.24, (0, 0.02, 0.12), scale=(0.8, 1.0, 0.4), segments=22, rings=14)
    # o focinho de caixa, com o nariz largo e os dois dentes
    m.box("Focinho", claro, (2.0, 1.36, 1.7), (0, 2.16, 0.92), rot=(6, 0, 0), bevel=0.58, segments=10)
    m.sphere("Nariz", escuro, 1.0, (0, 2.62, 1.6), rot=(18, 0, 0), scale=(0.72, 0.3, 0.26), segments=36, rings=22)
    for s in (-1, 1):
        m.sphere("Narina", TINTA, 0.13, (s * 0.36, 2.6, 1.84), scale=(1.3, 0.75, 0.6), rot=(0, 0, s * 24), segments=20, rings=12)
    m.tube("Boca", TINTA, [(0, 2.34, 1.83), (0, 2.08, 1.82)], 0.045, segments=10)
    m.tube("Boca", TINTA, [(-0.62, 2.1, 1.7), (-0.34, 1.97, 1.78), (0, 2.06, 1.81), (0.34, 1.97, 1.78), (0.62, 2.1, 1.7)], 0.05, segments=10)
    for s in (-1, 1):
        m.box("Dente", BRANCO, (0.24, 0.32, 0.14), (s * 0.135, 1.86, 1.72), bevel=0.05, segments=3)
    if mascara:
        m.add("Mascara", pano, shape_faixa, c=c, h=h, y0=0.12, y1=0.66, fora=0.06, seg=72)
        if ponta:
            no_da_mascara(m, (1.2, 3.02, -0.7), 1, pano, 1.0)
    for s in (-1, 1):  # os olhos quase fechados de sono
        olho(m, c, tuple(v + 0.06 for v in h), (s * 0.74, 0.44, 0.78), 0.36, olha=(0, -0.3), pupila=0.62)
        p, n = on_ball(c, tuple(v + 0.09 for v in h), (s * 0.74, 0.5, 0.78), -0.05)
        with m.em(p, aim(n)):
            m.dome("Palpebra", escuro, 0.41, 0.24, (0, 0, 0), rot=(0, 0, 0), segments=30, rings=8, scale=(1, 1, 0.62))
    if laranja:
        with m.em((0.1, 3.98, -0.15), (0, 0, -8)):
            m.sphere("Laranja", C(255, 150, 20), 0.52, scale=(1, 0.92, 1), segments=34, rings=22)
            m.sphere("Cabinho", C(110, 80, 40), 0.07, (0, 0.5, 0), segments=12, rings=8)
            m.fofo("Folha", C(72, 190, 70), curva([(0, 0), (0.3, 0.2), (0.68, 0.16), (0.36, -0.04)], 6), r=0.08, pos=(0.02, 0.46, 0.05), passo=0.06)
            m.tube("Luz", BRANCO, [(-0.32, 0.12, 0.4), (-0.22, 0.28, 0.38)], 0.055, segments=10, **{"material": "Neon"})


def porco(m, mascara=True, pele=C(255, 150, 178), claro=C(255, 196, 212), escuro=C(220, 84, 124), pano=NOITE, gravata=C(40, 176, 92), corpo=True, ponta=True):
    """O porco do Banco: o focinhão, a máscara e a gravata."""
    c, h = (0, 2.5, 0), (1.66, 1.42, 1.3)
    if corpo:
        m.sphere("Corpo", pele, 1.0, (0, 0.45, -0.4), scale=(1.75, 1.5, 1.15), segments=44, rings=26)
    m.sphere("Cabeca", pele, 1.0, c, scale=h, segments=52, rings=32)
    for s in (-1, 1):
        orelha = curva([(s * -0.5, 0), (s * -0.42, 0.62), (s * 0.1, 1.12), (s * 0.5, 0.92), (s * 0.62, 0.3), (s * 0.4, -0.08)][::s], 6)
        with m.em((s * 1.08, 3.3, 0.0), (18, s * 16, -s * 20)):
            m.fofo("Orelha", pele, orelha, r=0.3, alto=0.22, passo=0.1)
            m.fofo("Dentro", escuro, [(x * 0.62 + s * 0.03, y * 0.62 + 0.14) for x, y in orelha], r=0.1, alto=0.07, pos=(0, 0, 0.18), passo=0.08)
        m.sphere("Bochecha", C(255, 118, 154), 0.3, tuple(on_ball(c, h, (s * 1.05, -0.38, 0.72), -0.03)[0]), scale=(1, 0.75, 0.6), segments=24, rings=14)
    if mascara:
        m.add("Mascara", pano, shape_faixa, c=c, h=h, y0=0.08, y1=0.56, fora=0.06, seg=72)
        if ponta:
            no_da_mascara(m, (1.6, 2.94, -0.4), 1, pano, 1.1)
    for s in (-1, 1):
        olho(m, c, tuple(v + 0.06 for v in h), (s * 0.58, 0.34, 0.9), 0.4, olha=(-0.3 if s > 0 else 0.3, -0.25))
    with m.em((0, 2.12, 1.24), (84, 0, 0)):
        m.lathe("Focinho", claro, macio([(0.0, -0.3), (0.8, -0.3), (0.86, 0.1), (0.8, 0.42), (0.6, 0.55), (0.0, 0.58)]), scale=(1.0, 1, 0.82), segments=48)
    for s in (-1, 1):
        m.sphere("Narina", escuro, 0.2, (s * 0.29, 2.17, 1.84), scale=(0.78, 1.25, 0.4), segments=24, rings=14)
    m.tube("Luz", BRANCO, [(-0.58, 2.42, 1.72), (-0.36, 2.6, 1.72)], 0.075, segments=12, **{"material": "Neon"})
    bocao(m, (0.05, 1.56, 1.06), 0.62, r=0.06, torto=0.08)
    if gravata and corpo:
        m.fofo("Gravata", gravata, arredonda([(-0.2, 0.0), (0.2, 0.0), (0.42, -1.1), (0, -1.5), (-0.42, -1.1)], 0.08), r=0.14, pos=(0, 0.92, 0.78), rot=(-12, 0, 0), passo=0.09)
        m.fofo("Gravata", gravata, arredonda([(-0.36, 0.2), (0.36, 0.2), (0.2, -0.2), (-0.2, -0.2)], 0.1), r=0.16, pos=(0, 1.02, 0.86), passo=0.08)


def tatu(m, mascara=True, casco=C(196, 142, 96), junta_=C(142, 92, 60), pele=C(244, 190, 158), pano=NOITE, capacete=True, corpo=True):
    """O tatu do bueiro: o casco de cintas, o focinho comprido, as orelhonas e o capacete de lanterna."""
    # o casco atrás, em cintas, e a barriga na frente
    if corpo:
        with m.em((0, 1.05, -0.85), (-8, 0, 0)):
            m.sphere("Casco", junta_, 1.0, scale=(1.9, 2.2, 1.3), segments=60, rings=36)
            for k in range(7):  # as cintas do casco, uma por cima da outra
                y = -0.93 + 0.27 * k
                m.add("Casco", casco, shape_faixa, c=(0, 0, 0), h=(1.9, 2.2, 1.3), y0=y, y1=min(0.97, y + 0.225), fora=0.07, seg=72)
        m.sphere("Barriga", pele, 1.0, (0, 0.72, 0.0), scale=(1.42, 1.75, 1.12), segments=44, rings=26)
        for y, w in ((1.2, 0.78), (0.72, 0.92), (0.24, 0.86)):  # as dobrinhas da barriga
            m.tube("Dobra", C(226, 160, 130), [on_ball((0, 0.72, 0.0), (1.42, 1.75, 1.12), (x * w, (y - 0.72) / 1.5, 0.95), -0.02)[0] for x in (-0.6, -0.3, 0, 0.3, 0.6)], [0.02, 0.05, 0.055, 0.05, 0.02], segments=10)
    c, h = (0, 2.95, 0.42), (1.02, 0.9, 1.02)
    m.sphere("Cabeca", pele, 1.0, c, scale=h, segments=48, rings=30)
    with m.em((0, 2.68, 1.1), (100, 0, 0)):
        m.lathe("Focinho", pele, macio([(0.0, -0.4), (0.66, -0.35), (0.56, 0.2), (0.36, 0.72), (0.26, 0.98), (0.0, 1.06)]), segments=40)
    m.sphere("Nariz", C(120, 60, 70), 0.25, (0, 2.54, 2.12), scale=(1.15, 0.9, 0.9), segments=26, rings=16)
    m.sphere("Luz", BRANCO, 0.06, (-0.08, 2.65, 2.33), segments=12, rings=8, **{"material": "Neon"})
    for s in (-1, 1):
        with m.em((s * 0.78, 3.52, 0.1), (0, s * 20, -s * 30)):
            m.sphere("Orelha", pele, 0.5, (0, 0.52, 0), scale=(0.6, 1.4, 0.34), segments=30, rings=20)
            m.sphere("Dentro", C(232, 124, 124), 0.34, (0, 0.52, 0.1), scale=(0.55, 1.45, 0.3), segments=26, rings=16)
        if not corpo:
            continue
        m.tube("Braco", pele, [(s * 1.1, 1.3, 0.3), (s * 1.5, 0.75, 0.75), (s * 1.0, 0.8, 1.2)], [0.3, 0.27, 0.3], segments=18, cap_rings=6)
        for k in (-1, 0, 1):
            m.tube("Garra", BRANCO, [(s * 0.96 + 0.15 * k, 0.72, 1.42), (s * 0.9 + 0.18 * k, 0.46, 1.6)], [0.1, 0.05], segments=10)
    if mascara:
        m.add("Mascara", pano, shape_faixa, c=c, h=h, y0=-0.14, y1=0.42, fora=0.05, seg=72)
        no_da_mascara(m, (0.98, 3.08, -0.05), 1, pano, 0.95)
    for s in (-1, 1):
        olho(m, c, tuple(v + 0.05 for v in h), (s * 0.66, 0.16, 0.72), 0.34, olha=(-0.35, 0.1))
    if capacete:
        m.dome("Capacete", C(255, 206, 40), 0.98, 0.72, (0, 3.42, 0.34), rot=(-8, 0, 0), segments=44, rings=12)
        m.torus("Aba", C(236, 164, 20), 0.98, 0.1, (0, 3.42, 0.34), rot=(-8, 0, 0), segments=44, tube_segments=12)
        with m.em((0, 3.84, 1.12), (78, 0, 0)):
            m.lathe("Lanterna", C(120, 130, 160), macio([(0.0, -0.2), (0.3, -0.18), (0.34, 0.08), (0.3, 0.12), (0.0, 0.12)]), segments=30)
            m.dome("Facho", C(255, 250, 190), 0.27, 0.12, (0, 0.1, 0), segments=26, rings=6, **{"material": "Neon"})


def fantasma(m, mascara=True, pano_=C(240, 246, 255), pano=NOITE, saco=True):
    """O fantasma da fuga: some da polícia, mas não larga o saco."""
    perfil = macio([(1.5, -1.5), (1.44, -0.4), (1.36, 0.8), (1.2, 1.7), (0.78, 2.4), (0.0, 2.68)], 8)

    def lencol(bm):
        seg = 96
        voltas = []
        for r, y in perfil:
            t = max(0.0, (0.4 - y) / 1.9)
            volta = []
            for k in range(seg):
                a = 2 * math.pi * k / seg
                onda = 1 + 0.1 * t * math.cos(7 * a)
                volta.append(bm.verts.new((r * onda * math.sin(a), y - 0.34 * t * t * (0.5 + 0.5 * math.cos(7 * a)) + 0.12 * t, 0.86 * r * onda * math.cos(a))) if r > 1e-3 else None)
            voltas.append(volta if volta[0] else [bm.verts.new((0, y, 0))] * seg)
        for a, b in zip(voltas, voltas[1:]):
            for k in range(seg):
                j = (k + 1) % seg
                q = list(dict.fromkeys((a[k], a[j], b[j], b[k])))
                if len(q) > 2:
                    bm.faces.new(q)
        bm.faces.new(voltas[0][::-1])
    m.add("Lencol", pano_, lencol)
    c, h = (0, 1.12, 0), (1.36, 1.5, 1.17)
    for s, p in ((-1, [(-1.1, 0.5, 0.35), (-1.75, 0.55, 0.6), (-2.05, 1.1, 0.7)]), (1, [(1.1, 0.4, 0.4), (1.7, 0.2, 0.75), (1.95, 0.62, 0.9)])):
        m.tube("Lencol", pano_, p, [0.42, 0.34, 0.3], segments=22, cap_rings=8)
    if mascara:
        m.add("Mascara", pano, shape_faixa, c=c, h=h, y0=0.12, y1=0.52, fora=0.05, seg=72)
        no_da_mascara(m, (1.26, 1.62, -0.3), 1, pano, 1.0)
    for s in (-1, 1):
        olho(m, c, tuple(v + 0.05 for v in h), (s * 0.55, 0.31, 0.86), 0.36, olha=(-0.4, 0.15))
    bocao(m, (-0.02, 0.82, 1.13), 0.46, r=0.05, aberto=C(255, 110, 140))
    for s in (-1, 1):
        m.sphere("Bochecha", C(255, 176, 200), 0.2, tuple(on_ball(c, h, (s * 0.92, -0.05, 0.8), -0.03)[0]), scale=(1, 0.7, 0.6), segments=20, rings=12)
    m.tube("Luz", BRANCO, [(-0.92, 1.75, 0.72), (-0.72, 2.15, 0.58)], 0.09, segments=12, **{"material": "Neon"})
    if saco:
        with m.em((2.2, 0.05, 1.0), (0, 0, -8), 0.72):
            m.lathe("Saco", C(214, 160, 92), macio([(0.0, -1.0), (0.9, -0.95), (1.15, -0.3), (0.85, 0.4), (0.34, 0.75), (0.3, 0.9), (0.55, 1.2), (0.0, 1.05)]), segments=44)
            m.torus("Corda", C(140, 84, 36), 0.32, 0.11, (0, 0.8, 0), segments=28, tube_segments=12)
            m.fofo("Moeda", OURO, [(0.42 * math.cos(math.pi * k / 20), 0.42 * math.sin(math.pi * k / 20)) for k in range(40)], r=0.1, pos=(-0.12, -0.25, 1.06), passo=0.08)


def pombo_de_brasao(m):
    """O pombo com pose de águia de moeda: as asas abertas, o rabo em leque e o olho na sua batata frita."""
    corpo, asa, escura = C(172, 184, 220), C(206, 216, 242), C(98, 108, 156)

    def pena(rotulo, cor, comp, larg, z):
        m.fofo(rotulo, cor, arredonda([(0.0, -larg * 0.5), (comp * 0.82, -larg), (comp, 0.0), (comp * 0.82, larg), (0.0, larg * 0.5)], larg * 0.9), r=larg * 0.85, alto=0.2, pos=(0, 0, z), passo=0.09)
    for s in (-1, 1):
        for k, (g, comp) in enumerate(((58, 2.5), (35, 2.62), (12, 2.45), (-11, 2.1), (-34, 1.7))):  # as penas grandes, abertas como dedos
            with m.em((s * 0.5, 0.35, -0.5 - 0.07 * k), (0, 0, g if s > 0 else 180 - g)):
                pena("Pena", asa if k % 2 == 0 else corpo, comp, 0.34, 0)
        for k, (g, comp) in enumerate(((46, 1.42), (18, 1.5), (-10, 1.3))):  # as de cima, curtas, com a listra do pombo de praça
            with m.em((s * 0.5, 0.35, -0.2 - 0.05 * k), (0, 0, g if s > 0 else 180 - g)):
                pena("Cobre", escura if k == 1 else corpo, comp, 0.36, 0)
    for k, g in enumerate((-126, -108, -90, -72, -54)):  # o rabo
        with m.em((0, -0.95, -0.5 - 0.05 * abs(k - 2)), (0, 0, g)):
            pena("Rabo", asa if k % 2 == 0 else escura, 1.5 if k == 2 else 1.4, 0.26, 0)
    m.sphere("Corpo", corpo, 1.0, (0, -0.3, 0), scale=(0.95, 1.36, 0.78), segments=44, rings=28)
    m.sphere("Peito", BRANCO, 1.0, (0, -0.42, 0.18), scale=(0.7, 1.02, 0.7), segments=40, rings=24)
    m.sphere("Pescoco", escura, 1.0, (0, 0.66, 0.06), scale=(0.78, 0.42, 0.72), segments=36, rings=22)
    for s in (-1, 1):
        for a in (-26, 0, 26):  # os pés, abertos
            x = math.radians(a - 90)
            m.tube("Pe", asa, [(s * 0.62, -1.42, 0.35), (s * 0.7 + 0.42 * math.cos(x), -1.42 + 0.42 * math.sin(x), 0.5)], 0.11, segments=12)
    with m.em((0, 1.42, 0.12), (0, -32, 0), 1.12):
        cabeca_de_pombo(m)


def tatu_de_brasao(m):
    """O tatu de lado, com o casco de cintas inteiro e a cara de quem já está quase do outro lado do muro."""
    casco, junta_, pele = C(196, 142, 96), C(120, 78, 52), C(244, 190, 158)
    for x, z in ((-0.95, -0.4), (0.9, -0.4), (-1.05, 0.55), (0.85, 0.6)):  # as pernas curtas, com as unhas de cavar
        m.tube("Perna", pele, [(x, -0.7, z), (x + 0.04, -1.35, z + 0.06)], [0.42, 0.36], segments=20, cap_rings=6)
        for k in (-1, 0, 1):
            m.tube("Garra", BRANCO, [(x + 0.1 + 0.2 * k, -1.52, z + 0.26), (x + 0.16 + 0.24 * k, -1.72, z + 0.36)], [0.12, 0.07], segments=10)
    m.tube("Rabo", pele, curva([(-1.6, -0.35, 0), (-2.2, -0.62, 0.05), (-2.75, -0.42, 0.1), (-3.0, 0.1, 0.12)], 5, False), [0.42 - 0.018 * k for k in range(16)], segments=20)
    with m.em((-0.1, 0.0, 0), (0, 0, 90)):
        h = (1.42, 1.95, 1.2)
        m.sphere("Casco", junta_, 1.0, scale=h, segments=60, rings=36)
        for k in range(7):
            y = -0.93 + 0.27 * k
            m.add("Casco", casco, shape_faixa, c=(0, 0, 0), h=h, y0=y, y1=min(0.98, y + 0.215), fora=0.09, seg=72)
    with m.em((1.62, 0.12, 0.62), (0, 44, 0), 1.02):
        with m.em((0, -2.95, -0.42)):
            tatu(m, corpo=False, capacete=False)
