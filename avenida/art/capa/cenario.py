"""Os cenários da capa, montados com os modelos do mapa: a avenida, a loja por dentro e o quintal da base."""
import math
import random

import estudio as e
from estudio import M, caixa, mat, texto, tubo

from mathutils import Vector  # noqa: E402

NEVE = False  # a versão de Natal: telhado e toldo com neve


def plano(nome, x0, x1, y0, y1, z, material):
    return e.objeto(nome, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], material, liso=False)


def nuvem(pos, tam, rnd, cor=(255, 214, 220), brilho=0.25):
    m = mat(cor, 1.0, brilho=brilho)
    for i in range(7):
        t = (i - 3) / 3
        r = tam * (0.34 - 0.17 * abs(t)) * rnd.uniform(0.85, 1.2)
        b = e.Bolha(r * 1.15, r, r * 0.9, n=2)
        b.malha("Nuvem", m, M((pos[0] + t * tam, pos[1] + rnd.uniform(-0.1, 0.1) * tam, pos[2] + r * 0.6)), div=7)


def toldo(x, y, z, larg, lado, cores, fundo=5.0):
    """Toldo listrado de loja: na frente de uma parede que dá para a rua. lado: +1 a loja da esquerda (a rua no +X)."""
    n = int(larg / 2.4)
    for i in range(n):
        y0 = y + larg * (i / n - 0.5)
        y1 = y + larg * ((i + 1) / n - 0.5)
        m = mat(cores[i % 2], 0.6)
        ym, h = (y0 + y1) / 2, (y1 - y0) / 2
        pts = [(x, ym, z + 2.0), (x + lado * fundo * 0.6, ym, z + 1.0), (x + lado * fundo, ym, z - 0.3), (x + lado * fundo, ym, z - 1.2)]
        tubo("Toldo", pts, (h * 1.0, 0.14), m, frente=(0, 0, 1), exp=5, n=12, lados=16, pontas=(0.2, 1.0))


def letreiro(txt, pos, lado, alto, cor, brilho=3.0, fundo=None):
    """Letras de letreiro viradas para a rua."""
    m = M(pos, (90, 0, 90 * lado))
    texto("Letreiro", txt, alto, alto * 0.08, mat(cor, 0.4, brilho=brilho), m, chanfro=alto * 0.02)
    if fundo:
        w = alto * 0.46 * len(txt) + alto * 0.8
        caixa("Placa", (0.5, w, alto * 1.35), (pos[0] - lado * 0.5, pos[1], pos[2] - alto * 0.02), mat(fundo, 0.4), canto=0.2)


def produtos(x, y, larg, lado, prateleira, cores):
    """Duas prateleiras com coisas redondas e caixinhas, na frente do vidro aceso."""
    rnd = random.Random(int(abs(x) * 7 + y * 13))
    for z in (2.5, 5.0):
        caixa("Prateleira", (0.9, larg * 0.98, 0.22), (x, y, z), prateleira, canto=0.08)
        n = int(larg / 1.75)
        for i in range(n):
            yy, t, cor = y + larg * ((i + 0.5) / n - 0.5) * 0.92, rnd.uniform(1.0, 1.55), mat(rnd.choice(cores), 0.4, verniz=0.4)
            if rnd.random() < 0.5:
                caixa("Produto", (0.8, 1.1, t), (x - lado * 0.1, yy, z + 0.1 + t / 2), cor, canto=0.18)
            else:
                e.Bolha(0.55, 0.62, t * 0.5, n=2.3).malha("Produto", cor, M((x - lado * 0.1, yy, z + 0.1 + t / 2)), div=7)


def loja(lado, y, larg, alto, parede, rodape, tol, nome, cor_nome, placa, x=19.0, vitrine=(255, 226, 160), cores=((232, 60, 60), (60, 140, 240), (255, 200, 50), (60, 190, 110))):
    """Uma lojinha da avenida: parede, vitrine acesa, porta, toldo e letreiro. lado -1: no lado esquerdo da rua."""
    xf = lado * x
    fundo = 30
    caixa("Parede", (fundo, larg - 0.6, alto), (xf + lado * fundo / 2, y, alto / 2), mat(parede, 0.7), canto=0.5)
    caixa("Rodape", (fundo + 0.8, larg, 1.6), (xf + lado * fundo / 2, y, 0.8), mat(rodape, 0.5), canto=0.2)
    caixa("Cornija", (fundo + 1.6, larg + 0.4, 1.3), (xf + lado * fundo / 2, y, alto), mat(rodape, 0.5), canto=0.35)
    vid, borda = mat(vitrine, 0.25, brilho=1.5, verniz=0.5), mat((250, 246, 238), 0.5)
    v = larg * 0.36
    for s in (-1, 1):
        caixa("Moldura", (0.7, v + 1.0, 6.4), (xf, y + s * larg * 0.27, 5.0), borda, canto=0.25)
        caixa("Vitrine", (0.5, v, 5.4), (xf - lado * 0.25, y + s * larg * 0.27, 5.0), vid, canto=0.1)
        produtos(xf - lado * 0.6, y + s * larg * 0.27, v, lado, borda, cores)
    caixa("Porta", (0.8, larg * 0.13, 7.6), (xf, y, 4.4), mat(rodape, 0.4, verniz=0.4), canto=0.2)
    toldo(xf - lado * 0.3, y, 9.4, larg * 0.94, -lado, tol)
    letreiro(nome, (xf - lado * 0.9, y, alto - 2.6), -lado, 4.0, cor_nome, 2.6, placa)
    if NEVE:
        branco = mat((244, 249, 255), 0.9, pele=0.1)
        for i in range(int(larg / 3.4)):
            yy = y + larg * ((i + 0.5) / int(larg / 3.4) - 0.5)
            r = 1.5 + 0.35 * math.sin(i * 2.3)
            e.Bolha(r * 0.95, 2.1, 0.95 + 0.2 * math.sin(i * 1.7), n=2.2).malha("Neve", branco, M((xf + lado * 0.3, yy, alto + 1.0)), div=8)
            e.Bolha(r * 0.9, 2.0, 0.5, n=2.2).malha("Neve", branco, M((xf - lado * 1.6, yy, 11.0)), div=8)


def avenida(rnd, neve=False, lojas=True):
    """A avenida que some no horizonte (eixo Y), com o meio da rua em x = 0."""
    asfalto = mat((74, 74, 104), 0.62, relevo=0.35, grao=3.0) if not neve else mat((112, 118, 158), 0.5, relevo=0.35, grao=3.0)
    calcada, guia = (mat((226, 200, 186), 0.7), mat((250, 236, 220), 0.6)) if not neve else (mat((238, 244, 255), 0.7), mat((206, 220, 250), 0.6))
    plano("Asfalto", -14, 14, -40, 900, 0, asfalto)
    for s in (-1, 1):
        caixa("Guia", (0.9, 940, 0.75), (s * 13.6, 430, 0.2), guia, canto=0.2)
        caixa("Calcada", (90, 940, 0.6), (s * 59, 430, 0.2), calcada, canto=0.1)
        for i in range(90):
            caixa("Junta", (6.0, 0.14, 0.04), (s * 17, -20 + i * 4, 0.5), mat((196, 164, 156) if not neve else (206, 220, 250), 0.8), canto=0.01) if i < 40 else None
    for i in range(46):
        for dx in (0,):
            plano("Faixa", dx - 0.42, dx + 0.42, -14 + i * 11, -14 + i * 11 + 5.6, 0.02, mat((255, 214, 70) if not neve else (255, 240, 200), 0.5, brilho=0.15))
    for s in (-1, 1):
        plano("Bordo", s * 12.2 - 0.18, s * 12.2 + 0.18, -40, 900, 0.02, mat((240, 240, 250), 0.5))


def ladrilho(x0, x1, y0, y1, lado, cor_a, cor_b, aspereza=0.12):
    """Chão xadrez de loja, brilhante."""
    ma, mb = mat(cor_a, aspereza, verniz=0.5), mat(cor_b, aspereza, verniz=0.5)
    for k, m in enumerate((ma, mb)):
        verts, faces = [], []
        i = 0
        x = x0
        while x < x1:
            j, y = 0, y0
            while y < y1:
                if (i + j) % 2 == k:
                    b = len(verts)
                    verts += [(x, y, 0), (x + lado, y, 0), (x + lado, y + lado, 0), (x, y + lado, 0)]
                    faces.append((b, b + 1, b + 2, b + 3))
                y += lado
                j += 1
            x += lado
            i += 1
        e.objeto("Chao", verts, faces, m, liso=False)


def laser(a, b, cor=(255, 8, 20), r=0.042, brilho=4.0):
    objs = [tubo("Laser", [a, b], r, mat(cor, 0.5, brilho=brilho, cor_brilho=cor), suave=False, lados=12, pontas=(0.2, 0.2))]
    return objs


def pedestal(x, y, item, alto=2.6, esc=1.0, cor=(255, 246, 232), veludo=(150, 24, 60), cupula=True):
    branco, ouro = mat(cor, 0.4, verniz=0.3), mat((255, 190, 36), 0.25, metal=0.6)
    e.torno("Pedestal", [(1.5, 0), (1.5, 0.35), (1.25, 0.5), (1.1, alto - 0.6), (1.3, alto - 0.35), (1.55, alto - 0.25), (1.55, alto)], branco, M((x, y, 0)))
    for z, r in ((0.42, 1.42), (alto - 0.42, 1.30)):
        e.torno("Anel", [(r, z - 0.07), (r + 0.07, z), (r, z + 0.07)], ouro, M((x, y, 0)))
    e.torno("Veludo", [(1.35, alto), (1.3, alto + 0.12), (0.9, alto + 0.22), (0.01, alto + 0.24)], mat(veludo, 0.9), M((x, y, 0)))
    if item:
        e.modelo(item, (x, y, alto + 0.05), esc=esc, brilho=3)
    if cupula:
        v = mat((210, 240, 255), 0.02, verniz=1.0, alfa=0.10)
        e.torno("Cupula", [(1.42, alto + 0.05), (1.42, alto + 1.7)] + [(1.42 * math.cos(t), alto + 1.7 + 1.42 * math.sin(t)) for t in (math.pi / 2 * k / 10 for k in range(1, 11))], v, M((x, y, 0)))


def sirene(pos, cor=(255, 30, 40), esc=1.0):
    """Alarme de teto: a cúpula vermelha acesa numa base de metal, virada para baixo."""
    m = M(pos, (180, 0, 0), esc)
    e.torno("BaseAlarme", [(0.9, 0), (0.9, 0.25), (0.75, 0.35)], mat((60, 62, 84), 0.4, metal=0.4), m)
    e.torno("Alarme", [(0.7, 0.3), (0.7, 0.9), (0.55, 1.25), (0.25, 1.42), (0.01, 1.45)], mat(cor, 0.2, brilho=1.1), m)


def joalheria():
    """A joalheria por dentro: chão xadrez brilhante, parede verde com friso dourado, vitrines e a porta da rua."""
    ladrilho(-24, 24, -14, 16, 2.6, (72, 46, 128), (40, 24, 86))
    parede, ouro, claro = mat((30, 124, 134), 0.7), mat((255, 190, 36), 0.3, metal=0.5), mat((52, 160, 164), 0.7)
    caixa("Fundo", (60, 1, 26), (0, 16.6, 12), parede, canto=0.05)
    caixa("Rodape", (60, 1.3, 1.2), (0, 16.4, 0.6), mat((18, 58, 72), 0.5), canto=0.1)
    for x in (-19, -10.2, -2.4, 5.4, 13.2, 21):
        caixa("Pilar", (1.1, 1.0, 26), (x, 16.0, 12), claro, canto=0.2)
        caixa("Capitel", (1.6, 1.4, 0.6), (x, 15.9, 1.4), ouro, canto=0.12)
    caixa("Friso", (60, 1.4, 0.5), (0, 16.0, 11.4), ouro, canto=0.12)
    for s in (-1, 1):
        caixa("Lado", (1, 40, 26), (s * 22, 2, 12), parede, canto=0.05)


def copias(modelos, lugares):
    """Muitas cópias leves: cada lugar é uma matriz e usa um dos modelos (listas de objetos feitos na origem, que somem no fim)."""
    import bpy
    out = []
    bpy.context.view_layer.update()
    for m, i in lugares:
        for o in modelos[i]:
            n = o.copy()
            n.matrix_world = m @ o.matrix_world
            bpy.context.scene.collection.objects.link(n)
            out.append(n)
    for x in modelos:
        for o in x:
            bpy.data.objects.remove(o)
    return out


def monte(x, y, raio, alto, rnd, moedas=420, macos=70):
    """O monte de dinheiro: um morro dourado coberto de moedas e maços. Devolve a função da altura."""
    import elenco as g
    from mathutils import Matrix

    def h(px, py):
        r = math.hypot(px - x, py - y) / raio
        return alto * max(0.0, 1 - r * r) ** 0.85 + 0.12 * math.sin(px * 2.1) * math.cos(py * 1.7) * max(0, 1 - r)
    n = 48
    verts = [(x + raio * (2 * i / n - 1), y + raio * (2 * j / n - 1), 0) for j in range(n + 1) for i in range(n + 1)]
    verts = [(a, b, h(a, b) - 0.02) for a, b, _ in verts]
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    e.objeto("Monte", verts, faces, mat((214, 140, 24), 0.45, metal=0.5))
    with g.grupo() as a:
        g.moeda(M(), 0.27)
    with g.grupo() as b:
        g.macinho(M(), 5, 1.0)
    lugares = []
    for k in range(moedas + macos):
        r, t = raio * math.sqrt(rnd.random()) * 1.02, rnd.uniform(0, 2 * math.pi)
        px, py = x + r * math.cos(t), y + r * math.sin(t)
        d = 0.05
        normal = Vector((h(px - d, py) - h(px + d, py), h(px, py - d) - h(px, py + d), 2 * d)).normalized()
        q = normal.to_track_quat("Z", "Y").to_matrix().to_4x4()
        moeda = k < moedas
        giro = M(rot=(rnd.gauss(0, 24), rnd.gauss(0, 24), rnd.uniform(0, 360))) if moeda else M(rot=(rnd.gauss(0, 9), rnd.gauss(0, 9), rnd.uniform(0, 360)))
        lugares.append((Matrix.Translation((px, py, h(px, py) + (0.04 if moeda else 0.02))) @ q @ giro, 0 if moeda else 1))
    objs = copias([a.objs, b.objs], lugares)
    return h, objs


def muro(x0, x1, y, alto=5.0):
    """Muro de tijolo com capa clara e colunas, como o da base."""
    tijolo, capa = mat((186, 92, 70), 0.8, relevo=0.3, grao=8), mat((240, 230, 214), 0.6)
    caixa("Muro", (x1 - x0, 0.9, alto), ((x0 + x1) / 2, y, alto / 2), tijolo, canto=0.05)
    caixa("Capa", (x1 - x0 + 0.4, 1.4, 0.45), ((x0 + x1) / 2, y, alto + 0.2), capa, canto=0.12)
    junta = mat((150, 66, 52), 0.8)
    for i in range(1, int(alto / 0.8)):
        caixa("Fiada", (x1 - x0, 0.06, 0.07), ((x0 + x1) / 2, y - 0.46, i * 0.8), junta, canto=0.01)
    n = max(1, round((x1 - x0) / 7))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        caixa("Coluna", (1.5, 1.5, alto + 0.5), (x, y, alto / 2 + 0.2), mat((164, 74, 56), 0.8), canto=0.08)
        caixa("CapaColuna", (2.0, 2.0, 0.5), (x, y, alto + 0.6), capa, canto=0.14)


def flocos(rnd, caixa_, n):
    """Neve caindo: bolinhas brancas (as de perto grandes e fora de foco)."""
    import elenco as g
    with g.grupo() as a:
        e.Bolha(0.05, 0.05, 0.05, n=2).malha("Floco", mat((255, 255, 255), 0.9, brilho=0.6), M(), div=3)
    (x0, x1), (y0, y1), (z0, z1) = caixa_
    return copias([a.objs], [(M((rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(z0, z1)), esc=rnd.uniform(0.6, 1.8)), 0) for _ in range(n)])
