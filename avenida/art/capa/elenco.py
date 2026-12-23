"""O elenco da capa: o ladrão, os policiais, o saco de dinheiro, as notas e os vizinhos. Só para foto (veja estudio.py)."""
import math
import os
import random

import estudio as e  # antes do mathutils: é ele que carrega o bpy
from estudio import Bolha, M, caixa, elipse, mat, torno, tubo

from mathutils import Matrix, Vector  # noqa: E402,I001

HERE = os.path.dirname(os.path.abspath(__file__))

PELE = (255, 178, 128)
PELE2 = (166, 104, 66)
PELE3 = (236, 160, 108)
PRETO = (30, 30, 40)
TINTA = (16, 15, 24)
BRANCO = (250, 249, 246)
VERMELHO = (232, 44, 56)
DOURADO = (255, 190, 36)
MARINHO = (34, 58, 132)
JUTA = (214, 156, 88)
VERDE = (34, 158, 74)


def _entre(cima, baixo, x0, x1, n=36):
    """Contorno fechado entre duas curvas z(x)."""
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    return [(x, cima(x)) for x in xs] + [(x, baixo(x)) for x in xs[::-1]]


def cabeca(m, pele=PELE, humor="rindo", olhar=(0.0, 0.0), mascara=True, touca=PRETO, cabelo=(94, 54, 30), brinco=False, bigode=None):
    """A cabeça no frame dela: centro na origem, frente para -Y, altura 2 x 0,86. humor: rindo, esperto, bravo, susto."""
    c = Bolha(0.93, 0.86, 0.98, n=3.0, funil=0.02, nz=2.9)
    couro = mat(pele, 0.42, pele=0.18, verniz=0.12)
    c.malha("Cabeca", couro, m)
    for s in (-1, 1):  # orelhas
        tubo("Orelha", [(s * 0.9, 0.02, -0.02), (s * 1.02, 0.06, 0.0)], (0.17, 0.22), couro, m, frente=(0, 0, 1), pontas=(1, 1))
    bravo, susto = humor == "bravo", humor == "susto"
    # a máscara: uma faixa em volta da cabeça toda, mais larga na frente
    if mascara:
        pano = mat(TINTA, 0.6, relevo=0.2, grao=70)
        voltas = 120

        def faixa(z0, z1, fora):
            verts, faces = [], []
            linhas = 10
            for j in range(linhas + 1):
                for i in range(voltas):
                    a = 2 * math.pi * i / voltas
                    f = max(0.0, math.cos(a)) ** 1.5
                    zc, zh = 0.13 + 0.0 * f, 0.13 + (0.22 * f if f else 0)
                    nariz = 0.13 * math.exp(-((a if a < math.pi else a - 2 * math.pi) / 0.16) ** 2)
                    baixo, cima = zc - zh + nariz * 0.9, zc + zh
                    t = j / linhas
                    z = baixo + (cima - baixo) * t
                    verts.append(c.volta(a, z, 0.022 + 0.035 * math.sin(math.pi * t) ** 0.5 * (0.6 + 0.4 * f)))
            for j in range(linhas):
                for i in range(voltas):
                    a, b = j * voltas + i, j * voltas + (i + 1) % voltas
                    faces.append((a, b, b + voltas, a + voltas))
            return e.objeto("Mascara", verts, faces, pano, m)
        faixa(0, 0, 0)
        for k, (dx, dz) in enumerate(((0.32, 0.16), (0.42, -0.14))):  # as pontas do nó, atrás
            tubo("No", [(0.25, 0.86, 0.13), (0.4, 1.02, 0.13 + dz * 0.5), (0.36 + dx, 1.12, 0.1 + dz)], [(0.09, 0.04), (0.13, 0.04), (0.1, 0.03)], pano, m)
    # olhos grandes
    branco = mat(BRANCO, 0.25, verniz=0.6, brilho=0.12)
    preto = mat((22, 18, 26), 0.15, verniz=1.0)
    luz = mat((255, 255, 255), 0.2, brilho=1.6)
    rx, rz = (0.215, 0.235) if not susto else (0.24, 0.29)
    ox, oz = 0.335, 0.13
    for s in (-1, 1):
        lado = c.decalque("Olho", elipse(s * ox, oz, rx, rz, 44), branco, m, fora=0.05, altura=0.07, passo=0.028)
        px, pz = s * ox + olhar[0] * 0.09 - s * 0.03, oz + olhar[1] * 0.08
        r = 0.125 if not susto else 0.085
        c.decalque("Pupila", elipse(px, pz, r, r * 1.18, 32), preto, m, fora=0.118, altura=0.03, passo=0.022)
        c.decalque("Luz", elipse(px - 0.045, pz + 0.06, 0.042, 0.048, 18), luz, m, fora=0.15, altura=0.012, passo=0.014)
        c.decalque("Luz", elipse(px + 0.05, pz - 0.055, 0.02, 0.022, 12), luz, m, fora=0.15, altura=0.006, passo=0.01)
        # a pálpebra de cima corta o olho: esperto ou bravo
        if humor in ("esperto", "bravo"):
            cor = pano if mascara else couro
            queda = {"rindo": 0.115, "esperto": 0.09, "bravo": 0.10}[humor]
            inclina = {"rindo": -0.10, "esperto": 0.16, "bravo": 0.42}[humor]
            corte = lambda x, s=s: oz + queda + inclina * s * (x - s * ox)  # noqa: E731
            c.decalque("Palpebra", _entre(lambda x: oz + 0.31, corte, s * ox - 0.255, s * ox + 0.255, 18), cor, m, fora=0.10, altura=0.075, passo=0.035)
    # sobrancelhas grossas (por cima da máscara, saindo para fora dela)
    pelo = mat(cabelo, 0.6)
    for s in (-1, 1):
        d, meio, f = {"rindo": (0.44, 0.53, 0.42), "esperto": (0.33, 0.45, 0.47), "bravo": (0.27, 0.40, 0.52), "susto": (0.52, 0.60, 0.50)}[humor]
        if humor == "esperto" and s > 0:
            d, meio, f = 0.46, 0.56, 0.48
        pts = [c.frente(s * 0.10, d, 0.07), c.frente(s * 0.34, meio, 0.09), c.frente(s * 0.60, f, 0.07)]
        tubo("Sobrancelha", pts, [(0.06, 0.05), (0.085, 0.06), (0.045, 0.04)], pelo, m, pontas=(1, 1))
    # nariz
    p = c.frente(0, -0.09, 0.03)
    tubo("Nariz", [p + Vector((0, 0.05, 0.02)), p + Vector((0, -0.05, 0))], (0.125, 0.105), mat(tuple(int(v * k) for v, k in zip(pele, (1, .93, .9))), 0.4, pele=0.2, verniz=0.15), m, pontas=(1, 1.1))
    # boca
    dentes = mat((255, 253, 248), 0.2, verniz=0.8, brilho=0.1)
    garganta = mat((92, 14, 30), 0.6)
    lingua = mat((240, 84, 98), 0.35, verniz=0.4)
    if humor in ("rindo", "bravo", "susto"):
        if humor == "rindo":
            L, topo, fundo = 0.47, lambda x: -0.30 + 0.16 * (x / 0.47) ** 2, lambda x: -0.30 + 0.16 * (x / 0.47) ** 2 - 0.40 * (1 - abs(x / 0.47) ** 2.4) ** 0.6
        elif humor == "bravo":
            L, topo, fundo = 0.36, lambda x: -0.28 - 0.08 * (x / 0.36) ** 2, lambda x: -0.36 - 0.08 * (x / 0.36) ** 2 - 0.22 * (1 - abs(x / 0.36) ** 4) ** 0.5 + 0.06 * (1 - (x / 0.36) ** 2)
        else:
            L, topo, fundo = 0.27, lambda x: -0.40 + 0.13 * (1 - abs(x / 0.27) ** 2.6) ** 0.5, lambda x: -0.48 - 0.30 * (1 - abs(x / 0.27) ** 2.6) ** 0.5
        c.decalque("Boca", _entre(topo, fundo, -L, L), garganta, m, fora=0.012, passo=0.03)
        alto = {"rindo": 0.13, "bravo": 0.10, "susto": 0.10}[humor]
        d = lambda x: max(fundo(x) + 0.002, topo(x) - alto * (1 - abs(x / L) ** 6))  # noqa: E731
        c.decalque("Dentes", _entre(lambda x: topo(x) - 0.006, d, -L * 0.93, L * 0.93), dentes, m, fora=0.03, altura=0.022, passo=0.026)
        if humor == "bravo":
            d2 = lambda x: fundo(x) + 0.085 * (1 - abs(x / L) ** 6)  # noqa: E731
            c.decalque("Dentes", _entre(d2, lambda x: fundo(x) + 0.008, -L * 0.88, L * 0.88), dentes, m, fora=0.028, altura=0.02, passo=0.026)
        if humor == "rindo":
            cx, r = 0.04, 0.235
            t = lambda x: min(topo(x) - 0.17, fundo(x) + 0.02 + 0.19 * max(0, 1 - ((x - cx) / r) ** 2) ** 0.5)  # noqa: E731
            c.decalque("Lingua", _entre(t, lambda x: fundo(x) + 0.012, cx - r, cx + r), lingua, m, fora=0.03, altura=0.045, passo=0.026)
    elif humor == "esperto":
        L = 0.42
        topo, fundo = (lambda x: -0.36 + 0.10 * (x / L) ** 2 + 0.07 * x / L), (lambda x: -0.36 + 0.10 * (x / L) ** 2 + 0.07 * x / L - 0.16 * (1 - abs(x / L) ** 3) ** 0.6)
        c.decalque("Boca", _entre(topo, fundo, -L, L), mat(TINTA, 0.6), m, fora=0.012, passo=0.03)
        c.decalque("Dentes", _entre(lambda x: topo(x) - 0.018, lambda x: fundo(x) + 0.018, -L * 0.9, L * 0.9), dentes, m, fora=0.03, altura=0.02, passo=0.026)
    if bigode:
        fio = mat(bigode, 0.6, relevo=0.3, grao=50)
        for s in (-1, 1):
            pts = [c.frente(s * 0.02, -0.21, 0.07), c.frente(s * 0.20, -0.22, 0.10), c.frente(s * 0.40, -0.30, 0.05)]
            tubo("Bigode", pts, [(0.095, 0.07), (0.11, 0.08), (0.04, 0.03)], fio, m, pontas=(0.8, 1))
    # bochechas coradas
    for s in (-1, 1):
        c.decalque("Bochecha", elipse(s * 0.62, -0.17, 0.10, 0.07, 24), mat(tuple(int(v * k) for v, k in zip(pele, (1, .80, .76))), 0.45, pele=0.15), m, fora=0.004, passo=0.03)
    # cabelo: mechas grossas saindo de baixo da touca
    if touca:
        for a, z, l, g in ((-66, 0.50, 0.34, 0.16), (-46, 0.58, 0.26, 0.15), (-27, 0.62, 0.16, 0.13), (24, 0.62, 0.20, 0.15), (44, 0.58, 0.28, 0.15), (66, 0.50, 0.38, 0.16), (86, 0.46, 0.52, 0.17), (-86, 0.46, 0.50, 0.17),
                           (110, 0.44, 0.64, 0.2), (-110, 0.44, 0.64, 0.2), (138, 0.42, 0.70, 0.2), (-138, 0.42, 0.70, 0.2), (168, 0.42, 0.74, 0.2), (-168, 0.42, 0.74, 0.2)):
            a = math.radians(a)
            sentido = 1 if a > 0 else -1
            pts = [c.volta(a, z + 0.06, 0.0), c.volta(a + sentido * 0.04, z - l * 0.4, 0.07), c.volta(a + sentido * 0.15, z - l, 0.03)]
            tubo("Mecha", pts, [(g, 0.06), (g * 0.85, 0.07), (0.02, 0.02)], pelo, m, frente=c.normal(pts[0]), pontas=(0.5, 1))
    if touca == "natal":
        gorro_natal(m)
    elif touca:
        # a touca de tricô, com a dobra
        fora = Bolha(0.97, 0.92, 0.72, n=2.6, nz=2.2)
        la = mat(touca, 0.85, relevo=0.35, grao=45)
        mt = m @ M((0, 0.07, 0.75), (11, 0, 0))
        fora.malha("Touca", la, mt, de=0.0, ate=0.72, deslocar=lambda a, z: 0.018 * math.cos(44 * a) * min(1, (0.72 - z) * 4), div=34)
        dobra = [(0.0, -0.17), (0.075, -0.13), (0.11, 0.0), (0.075, 0.14), (0.0, 0.18)]
        verts, faces, v = [], [], 264
        perfil = e.curva([Vector((x, y)) for x, y in dobra], 24)
        base = Bolha(0.965, 0.915, 2.0, n=2.6, nz=8)
        for q in perfil:
            for i in range(v):
                a = 2 * math.pi * i / v
                p0 = base.volta(a, 0.0)
                p0 = p0 + base.normal(p0) * (q.x + 0.022 * math.cos(44 * a) * (q.x / 0.11))
                verts.append((p0.x, p0.y, q.y))
        for j in range(len(perfil) - 1):
            for i in range(v):
                a, b = j * v + i, j * v + (i + 1) % v
                faces.append((a, b, b + v, a + v))
        e.objeto("Dobra", verts, faces, mat(tuple(min(255, int(x * 1.5 + 14)) for x in touca), 0.85, relevo=0.35, grao=45), mt)
    return c


def gorro_natal(m):
    """O gorro do Natal do jogo: vermelho, com a barra de pele e o pompom caído para o lado."""
    m = m @ M((0, 0.07, 0.70), (9, 0, 0))
    verm, pelo = mat((226, 32, 48), 0.8, relevo=0.3, grao=40), mat((250, 252, 255), 0.95, relevo=0.8, grao=12)
    tubo("Gorro", [(0, 0, -0.1), (0.02, 0.05, 0.42), (0.20, 0.12, 0.78), (0.68, 0.14, 0.92), (1.14, 0.06, 0.60)], [(0.98, 0.93), (0.92, 0.88), (0.62, 0.60), (0.36, 0.36), (0.15, 0.15)], verm, m, lados=56, exp=2.4, n=48, pontas=(0.1, 0.8))
    base = Bolha(0.99, 0.94, 2.0, n=2.6, nz=8)
    volta = [base.volta(math.pi + 2 * math.pi * k / 48, 0.0) for k in range(49)]  # a emenda fica atrás
    tubo("Pele", volta, 0.20, pelo, m, suave=False, lados=20, exp=2, pontas=(0.05, 0.05))
    Bolha(0.27, 0.27, 0.27, n=2).malha("Pompom", pelo, m @ M((1.22, 0.04, 0.42)), div=12)


def mao(m, cor, gesto="fecha", lado=1):
    """Luva grossa no frame da mão: o pulso na origem, os dedos para -Z, a palma para -Y; lado: 1 o polegar no +X. gesto: fecha
    (punho em volta de algo), abre (dedos esticados), aponta."""
    c = mat(cor, 0.5, verniz=0.15, relevo=0.1)
    tubo("Palma", [(0, 0, 0.0), (0, 0, -0.34)], [(0.20, 0.13), (0.26, 0.15)], c, m, exp=3)
    for i in range(4):
        x = (i - 1.5) * 0.128
        if gesto == "fecha":
            pts = [(x, 0.02, -0.36), (x, -0.06, -0.54), (x, -0.25, -0.52), (x, -0.30, -0.36), (x, -0.20, -0.28)]
        elif gesto == "aponta" and i != (3 if lado > 0 else 0):  # só o indicador, do lado do polegar, fica esticado
            pts = [(x, 0.02, -0.36), (x, -0.06, -0.54), (x, -0.25, -0.52), (x, -0.30, -0.36), (x, -0.20, -0.28)]
        else:
            abre = (i - 1.5) * 0.09 if gesto == "abre" else 0
            comp = (0.30, 0.38, 0.38, 0.28)[i if lado < 0 else 3 - i] if gesto == "abre" else 0.46
            pts = [(x, 0, -0.34), (x + abre * 0.6, -0.03, -0.42 - comp * 0.4), (x + abre * 1.3, -0.08, -0.42 - comp)]
        tubo("Dedo", pts, 0.078, c, m, pontas=(1, 1))
    if gesto == "abre":
        pol = [(lado * 0.18, 0, -0.08), (lado * 0.36, -0.03, -0.18), (lado * 0.50, -0.08, -0.30)]
    else:
        pol = [(lado * 0.18, -0.02, -0.10), (lado * 0.30, -0.16, -0.22), (lado * 0.18, -0.34, -0.34), (0.02 * lado, -0.36, -0.38)]
    tubo("Polegar", pol, 0.088, c, m, pontas=(1, 1))


def olhar_para(de, para, palma=(0, -1, 0)):
    """Frame da mão: o -Z aponta de "de" para "para" e o -Y (a palma) o mais perto possível de `palma`."""
    z = (Vector(de) - Vector(para)).normalized()
    y = -Vector(palma)
    y = (y - z * y.dot(z)).normalized()
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(de)
    return m


def tenis(m, cor=VERMELHO, sola=BRANCO, bota=False):
    """Pé no frame do tornozelo: a sola em z = -0,34, a ponta para -Y."""
    c = mat(cor, 0.4, verniz=0.35)
    s = mat(sola, 0.5)
    sola_ = Bolha(0.33, 0.62, 0.12, n=2.7, nz=4)
    sola_.malha("Sola", s, m @ M((0, -0.24, -0.27)), div=14)
    pe = Bolha(0.30, 0.57, 0.27, n=2.5, nz=2.2)
    pe.malha("Pe", c, m @ M((0, -0.23, -0.12)), div=16, de=-0.2, ate=0.27)
    tubo("Cano", [(0, 0.05, -0.12), (0, 0.04, 0.16 if not bota else 0.34)], [(0.26, 0.27), (0.25, 0.25)], c, m, pontas=(0.3, 0.25), exp=2.4)
    if not bota:
        ponta = Bolha(0.29, 0.24, 0.19, n=2.4)
        ponta.malha("Ponta", s, m @ M((0, -0.61, -0.16)), div=10)
        for i in range(3):
            y = -0.24 - 0.105 * i
            z = 0.15 - 0.045 * i - 0.02 * i * i
            tubo("Cadarco", [(-0.15, y, z - 0.055), (0, y - 0.02, z), (0.15, y, z - 0.055)], 0.032, s, m, pontas=(1, 1))


def tronco(m, material, larg=0.72, alto=1.35, fundo=0.44):
    """Tronco no frame do quadril (z de 0 a alto), um pouco mais largo nos ombros."""
    return tubo("Tronco", [(0, 0, 0.12), (0, 0, alto * 0.5), (0, 0, alto - 0.12)],
                [(larg * 0.82, fundo * 0.92), (larg * 0.92, fundo * 1.0), (larg * 0.98, fundo * 0.95)], material, m, lados=48, exp=3.0, pontas=(0.45, 0.5))


def braco(ombro, cotovelo, pulso, manga, grosso=0.235, punho=None, s0=0.0):
    tubo("Braco", [ombro, cotovelo, pulso], [(grosso, grosso), (grosso * 0.96, grosso * 0.96), (grosso * 0.86, grosso * 0.86)], manga, exp=2.5, s0=s0, n=40)
    if punho:
        d = (Vector(pulso) - Vector(cotovelo)).normalized()
        p = Vector(pulso)
        tubo("Punho", [p - d * 0.06, p + d * 0.10], grosso * 0.98, punho, exp=2.4, pontas=(0.4, 0.4))


def perna(quadril, joelho, tornozelo, calca, grosso=0.30):
    tubo("Perna", [quadril, joelho, tornozelo], [(grosso, grosso), (grosso * 0.95, grosso * 0.95), (grosso * 0.88, grosso * 0.88)], calca, exp=2.7, n=40)
    d = (Vector(tornozelo) - Vector(joelho)).normalized()
    t = Vector(tornozelo)
    tubo("Barra", [t - d * 0.10, t + d * 0.05], grosso * 0.97, calca, exp=2.6, pontas=(0.3, 0.3))


def pe(tornozelo, rumo, cima=(0, 0, 1), **kw):
    """O tênis no tornozelo, com a ponta para `rumo` e o cano para `cima`."""
    y = -Vector(rumo).normalized()
    z = Vector(cima)
    z = (z - y * z.dot(y)).normalized()
    x = y.cross(z)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(tornozelo)
    tenis(m, **kw)


def nota(m, dobra=0.5, larg=0.9, alto=0.45, giro=0.0, brilho=0.05):
    """Uma nota verde, curva como uma folha caindo."""
    verts, faces, uv = [], [], []
    nx, ny = 16, 6
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            a = (u - 0.5) * 2
            verts.append(((u - 0.5) * larg, dobra * larg * 0.45 * (math.sin(a * 2.4 + giro) * 0.5 + 0.35 * a * a) + 0.05 * (v - 0.5) * math.sin(giro * 3), (v - 0.5) * alto))
            uv.append((u, v))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    return e.objeto("Nota", verts, faces, e.imagem(desenho_nota(), 0.55, brilho), m, uv=uv)


def desenho_nota():
    """A imagem da nota (a do jogo, inventada: verde com um cifrão no meio)."""
    p = os.path.join(os.environ.get("CAPA_TMP", "/tmp"), "nota.png")
    if not os.path.exists(p):
        from PIL import Image, ImageDraw, ImageFont
        W, H = 640, 320
        im = Image.new("RGB", (W, H), (96, 214, 112))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, W - 9, H - 9), 34, fill=(134, 236, 140), outline=(22, 112, 54), width=16)
        d.rounded_rectangle((40, 40, W - 41, H - 41), 24, outline=(48, 160, 78), width=9)
        d.ellipse((W / 2 - 112, H / 2 - 112, W / 2 + 112, H / 2 + 112), fill=(30, 138, 66))
        f = ImageFont.truetype(e.FONTE, 220)
        d.text((W / 2, H / 2 + 4), "$", font=f, fill=(226, 255, 214), anchor="mm")
        for x in (104, W - 104):
            d.ellipse((x - 26, H / 2 - 26, x + 26, H / 2 + 26), fill=(48, 160, 78))
        im.save(p)
    return p


def saco(m, tam=1.0, notas=9, semente=3, cifrao=True):
    """O saco de dinheiro no frame dele: o fundo em z = -1, a boca amarrada perto de z = 0,95 e o cifrão na frente (-Y)."""
    rnd = random.Random(semente)
    pano = mat(JUTA, 0.85, relevo=0.55, grao=26)
    perfil = [(0.02, -1.0), (0.45, -0.99), (0.78, -0.88), (0.98, -0.62), (1.06, -0.25), (1.02, 0.12), (0.86, 0.45), (0.62, 0.70), (0.42, 0.85), (0.34, 0.95),
              (0.38, 1.05), (0.50, 1.17), (0.60, 1.27), (0.58, 1.29), (0.45, 1.20), (0.30, 1.08), (0.05, 1.04)]
    pts = [(p.x, p.y) for p in e.curva([Vector(p) for p in perfil], 96)]
    m = m @ M(esc=tam)

    def mole(a, i, r, z):
        dobra = max(0, min(1, (z - 0.15) / 0.7))
        barriga = 1 + 0.035 * math.sin(3 * a + 1.3) + 0.03 * math.sin(2 * a + z * 2.2)
        prega = 1 + dobra * (0.075 * math.cos(11 * a + 0.6 * math.sin(2 * a)) + 0.03 * math.cos(17 * a))
        return max(0.001, r * barriga * prega), z + dobra * 0.035 * math.cos(11 * a)
    torno("Saco", pts, pano, m, lados=150, deslocar=mole)
    corda = mat((150, 92, 44), 0.8, relevo=0.6, grao=20)
    for z, r in ((0.90, 0.40), (0.985, 0.40)):
        volta = [Vector((r * math.sin(a), -r * math.cos(a), z + 0.02 * math.sin(3 * a))) for a in (2 * math.pi * k / 40 for k in range(41))]
        tubo("Corda", volta, 0.055, corda, m, suave=False, lados=14)
    for s in (-1, 1):
        tubo("Corda", [(s * 0.05, -0.42, 0.94), (s * 0.20, -0.56, 0.80), (s * 0.24, -0.72, 0.56)], 0.045, corda, m, pontas=(1, 1))
    if cifrao:
        # o cifrão pintado, assentado na barriga do saco
        b = Bolha(1.06, 1.06, 1.35, n=2.0, nz=2.2)
        contorno_cifrao(b, m @ M((0, -0.045, -0.22)), mat(VERDE, 0.6, relevo=0.2, grao=60), 1.02)
    # as notas saindo pela boca
    for i in range(notas):
        t = (i + 0.5) / notas * 2 - 1  # -1 a 1: o leque
        fundo = (i % 3 - 1) * 0.16
        nota(m @ Matrix.Translation((0.30 * t + rnd.uniform(-0.03, 0.03), fundo, 1.36 + 0.10 * (1 - t * t) + 0.10 * rnd.random())) @ M(rot=(rnd.uniform(-10, 10) - 40 * fundo, 90 + 34 * t + rnd.uniform(-7, 7), rnd.uniform(-16, 16))),
             dobra=0.18, larg=1.0, alto=0.48, giro=rnd.uniform(0, 6))


def contorno_cifrao(b, m, material, alto, fora=0.03):
    """O $ grosso como dois traços: um S e a barra, assentados na bolha b."""
    h = alto / 2
    s = e.curva([Vector(p) for p in ((0.30, 0.24), (0.16, 0.37), (-0.10, 0.38), (-0.27, 0.24), (-0.20, 0.06), (0.02, -0.01), (0.22, -0.09), (0.28, -0.26), (0.10, -0.39), (-0.16, -0.38), (-0.31, -0.25))], 80)
    pts = [b.frente(p.x * h * 2, p.y * h * 2, fora) for p in s]
    tubo("Cifrao", pts, (0.115 * h * 2, 0.03), material, m, frente=(0, -1, 0), suave=False, pontas=(0.4, 0.4), exp=3)
    for z0, z1 in ((0.38, 0.64), (-0.65, -0.39)):  # a barra nasce no meio do traço do S e um pouco mais funda: não fura a letra
        pts = [b.frente(0, (z0 + (z1 - z0) * k / 6) * h * 2, fora - 0.012) for k in range(7)]
        tubo("Cifrao", pts, (0.085 * h * 2, 0.03), material, m, frente=(0, -1, 0), suave=False, pontas=(0.3, 0.3), exp=3)


# ---------------------------------------------------------------------------------------------------------------------
# corpos inteiros
# ---------------------------------------------------------------------------------------------------------------------

class grupo:
    """with grupo(matriz): tudo que nascer dentro é movido junto por ela no fim."""

    def __init__(self, matriz=None):
        self.matriz = matriz

    def __enter__(self):
        import bpy
        self.antes = set(bpy.data.objects)
        return self

    def __exit__(self, *erro):
        import bpy
        bpy.context.view_layer.update()
        self.objs = [o for o in bpy.data.objects if o not in self.antes]
        if self.matriz is not None and not erro[0]:
            for o in self.objs:
                if o.parent is None:
                    o.matrix_world = self.matriz @ o.matrix_world


def corpo(pose, camisa, calca, luva, pescoco=PELE, tenis_kw=None, larg=0.72):
    """Um boneco inteiro, no frame dele: pés no z 0, frente para -Y. pose: quadril (x, y, z), inclina (graus x, y, z do tronco), e os
    pontos no mundo do boneco: cotE/cotD, pulE/pulD, joeE/joeD, torE/torD (E = -X, D = +X), peE/peD (rumo da ponta do pé), maoE/maoD
    = (gesto, para onde os dedos apontam, palma). Devolve o frame da cabeça."""
    q = Vector(pose["quadril"])
    t = Matrix.Translation(q) @ M(rot=pose.get("inclina", (0, 0, 0)))
    tronco(t, camisa, larg=larg)
    T = lambda *p: t @ Vector(p)  # noqa: E731
    tubo("Cinto", [t @ Vector((0, 0, 0.02)), t @ Vector((0, 0, 0.20))], [(larg * 0.86, 0.43), (larg * 0.87, 0.44)], calca, lados=40, exp=3.0, frente=t.to_3x3() @ Vector((0, -1, 0)), pontas=(0.9, 0.2))
    for lado, s in (("E", -1), ("D", 1)):
        ombro = T(s * (larg - 0.02), 0, 1.08)
        dentro = T(s * (larg - 0.30), 0, 1.10)
        cot, pul = Vector(pose["cot" + lado]), Vector(pose["pul" + lado])
        tubo("Ombro", [dentro, ombro], [(0.25, 0.25), (0.25, 0.25)], camisa, exp=2.4, pontas=(0.2, 0.9), s0=0.0)
        braco(ombro, cot, pul, camisa, punho=pose.get("punho"), s0=0.1)
        gesto, para, palma = pose["mao" + lado]
        d = (pul - cot).normalized()
        base = pul + d * 0.08
        mao(olhar_para(base, base + Vector(para), palma), luva, gesto, pose.get("polegar" + lado, -s))
        joe, tor = Vector(pose["joe" + lado]), Vector(pose["tor" + lado])
        qd = t @ Vector((s * larg * 0.44, 0, 0.02))
        perna(qd, joe, tor, calca)
        kw = dict(tenis_kw or {})
        dp = (joe - tor).normalized()
        pe(tor, pose["pe" + lado], cima=pose.get("cima" + lado, dp), **kw)
    tubo("Pescoco", [T(0, 0, 1.2), T(0, -0.04, 1.55)], 0.27, mat(pescoco, 0.42, pele=0.18), pontas=(0.2, 0.2))
    return t @ Matrix.Translation((0, -0.08, 1.36 + 0.86))


CORRIDA = dict(  # correndo para a câmera: o joelho direito alto, o braço esquerdo na frente, a mão direita segurando o saco no ombro
    quadril=(0, 0, 1.95), inclina=(17, -5, 10),
    cotE=(-1.30, -0.10, 2.62), pulE=(-1.12, -1.00, 2.95), maoE=("fecha", (0.15, -0.55, 0.85), (0.8, 0.5, 0.2)),
    cotD=(1.38, -0.42, 2.42), pulD=(1.02, -0.72, 3.02), maoD=("fecha", (-0.25, 0.35, 0.9), (-0.2, 0.9, -0.1)),
    joeD=(0.52, -1.05, 1.75), torD=(0.55, -0.72, 0.80), peD=(0.1, -0.85, 0.62), cimaD=(0, 0.6, 0.8),
    joeE=(-0.42, 0.10, 1.02), torE=(-0.50, 1.05, 0.85), peE=(0.0, -0.35, -0.95), cimaE=(0, -0.9, 0.35),
)


def ladrao(pose=CORRIDA, humor="rindo", olhar=(0, 0), giro_cabeca=(0, 0, 0), matriz=None, touca=(54, 58, 84), saco_kw=None, saco_em=None, camisa=None, calca=(44, 52, 84), pele=PELE, cabelo=(94, 54, 30), tenis=VERMELHO, luva=(52, 54, 70)):
    """O ladrão da Avenida: camisa listrada, máscara, touca, luvas e tênis vermelho. Os vizinhos usam o mesmo corpo com outra camisa
    (um material), touca, pele e cabelo."""
    with grupo(matriz) as g:
        camisa = camisa or e.listrado((38, 38, 50), (252, 250, 244), 0.46, 0.5, fase=0.05)
        topo = corpo(pose, camisa, mat(calca, 0.7, relevo=0.2, grao=60), luva, pescoco=pele, tenis_kw=dict(cor=tenis))
        cabeca(topo @ M(rot=giro_cabeca), pele=pele, humor=humor, olhar=olhar, touca=touca, cabelo=cabelo)
        if saco_em:
            saco(saco_em, **(saco_kw or {}))
    return g.objs


def quepe(m, cor=(30, 48, 116), faixa=(18, 22, 46)):
    """O quepe da nossa polícia no frame da cabeça: copa larga, faixa, aba de verniz e a estrela dourada."""
    m = m @ M((0, 0.10, 0.82), (12, 0, 0))
    pano = mat(cor, 0.6, relevo=0.2, grao=60)
    copa = Bolha(1.16, 1.12, 0.36, n=2.4, nz=2.6)
    copa.malha("Quepe", pano, m @ M((0, 0.02, 0.44), (-7, 0, 0)), div=22)
    base = Bolha(0.965, 0.915, 2.0, n=2.6, nz=8)
    base.malha("Faixa", mat(faixa, 0.35, verniz=0.5), m, div=22, de=-0.12, ate=0.30)
    base.malha("Vivo", mat(DOURADO, 0.3, metal=0.5), m, div=22, de=0.235, ate=0.30, fora=0.025)
    # a aba: meia-lua que desce na frente
    verts, faces = [], []
    nu, nv = 40, 8
    for lado in (0, 1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                t = math.radians(-82 + 164 * i / nu)
                p = base.volta(t, 0.0)
                v = j / nv
                sai = 0.42 * v * math.cos(t) ** 0.7
                verts.append((p.x * (1 + 0.06 * v), p.y - sai, -0.09 - 0.10 * v * math.cos(t) - lado * 0.055))
    w = nu + 1
    for lado in (0, 1):
        o = lado * w * (nv + 1)
        for j in range(nv):
            for i in range(nu):
                q = o + j * w + i
                f = (q, q + 1, q + w + 1, q + w)
                faces.append(f if lado == 0 else f[::-1])
    o = w * (nv + 1)
    for i in range(nu):
        q = nv * w + i
        faces.append((q, q + 1, q + 1 + o, q + o))
    e.objeto("Aba", verts, faces, mat((14, 14, 24), 0.18, verniz=1.0), m)
    p = base.frente(0, 0.10, 0.03)
    estrela(m @ M((0, p.y - 0.05, 0.27), (-6, 0, 0)), 0.26)


def estrela(m, r, cor=DOURADO, fundo=0.07):
    """Estrela gorda de 5 pontas, de frente para -Y."""
    pts = []
    for i in range(10):
        a = math.pi / 2 + math.pi * i / 5
        k = r if i % 2 == 0 else r * 0.52
        pts.append((k * math.cos(a), k * math.sin(a)))
    verts = [(0, -fundo, 0)] + [(x, -fundo * 0.35, z) for x, z in pts] + [(x, fundo * 0.5, z) for x, z in pts]
    faces = [(0, 1 + (i + 1) % 10, 1 + i) for i in range(10)] + [(1 + i, 1 + (i + 1) % 10, 11 + (i + 1) % 10, 11 + i) for i in range(10)]
    o = e.objeto("Estrela", verts, faces, mat(cor, 0.25, metal=0.6, brilho=0.15), m, liso=False)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments = r * 0.07, 3
    return o


PEGA = dict(  # correndo com os dois braços esticados para agarrar
    quadril=(0, 0, 1.95), inclina=(22, 3, -4),
    cotE=(-1.55, -0.95, 2.55), pulE=(-1.62, -2.05, 2.70), maoE=("abre", (0.12, -0.75, 0.65), (0.3, -0.75, -0.6)),
    cotD=(1.55, -0.80, 2.45), pulD=(1.75, -1.85, 2.55), maoD=("abre", (0.0, -0.75, 0.65), (-0.3, -0.75, -0.6)),
    joeE=(-0.45, -1.10, 1.70), torE=(-0.45, -0.95, 0.72), peE=(0, -0.9, 0.45), cimaE=(0, 0.4, 0.9),
    joeD=(0.45, 0.15, 1.05), torD=(0.52, 1.10, 0.95), peD=(0, -0.3, -0.95), cimaD=(0, -0.95, 0.3),
)


def policial(pose=PEGA, humor="bravo", olhar=(0, 0), giro_cabeca=(0, 0, 0), matriz=None, pele=PELE, cabelo=(70, 40, 24), bigode=None, camisa=(76, 124, 226)):
    """O policial da Avenida: camisa azul, calça marinho, quepe com estrela, distintivo e gravata."""
    with grupo(matriz) as gr:
        pano = mat(camisa, 0.7, relevo=0.2, grao=60)
        calca = mat((30, 42, 92), 0.7, relevo=0.2, grao=60)
        topo = corpo(dict(pose, punho=mat((56, 96, 190), 0.6)), pano, calca, pele, pescoco=pele, tenis_kw=dict(cor=(24, 24, 34), sola=(60, 62, 80), bota=True), larg=0.76)
        t = topo @ Matrix.Translation((0, 0.08, -1.36 - 0.86))
        preto = mat((22, 24, 40), 0.35, verniz=0.6)
        tubo("Gravata", [t @ Vector((0, -0.43, 1.26)), t @ Vector((0, -0.475, 0.9)), t @ Vector((0, -0.475, 0.5))], [(0.07, 0.03), (0.12, 0.04), (0.15, 0.04)], preto, frente=t.to_3x3() @ Vector((0, -1, 0)), pontas=(0.5, 0.8), exp=3.4)
        estrela(t @ M((0.36, -0.475, 0.98)), 0.19)
        caixa("Bolso", (0.32, 0.06, 0.26), (-0.36, -0.44, 0.92), mat((56, 96, 190), 0.6), t, canto=0.05)
        tubo("Cinto2", [t @ Vector((0, 0, 0.14)), t @ Vector((0, 0, 0.30))], [(0.70, 0.47), (0.71, 0.475)], preto, lados=40, exp=3.0, frente=t.to_3x3() @ Vector((0, -1, 0)), pontas=(0.1, 0.1))
        caixa("Fivela", (0.30, 0.08, 0.22), (0, -0.48, 0.22), mat(DOURADO, 0.25, metal=0.6), t, canto=0.05)
        caixa("Radio", (0.2, 0.16, 0.4), (-0.52, -0.40, 0.30), mat((40, 42, 60), 0.4), t, canto=0.05)
        cab = topo @ M(rot=giro_cabeca)
        cabeca(cab, pele=pele, humor=humor, olhar=olhar, mascara=False, touca=None, cabelo=cabelo, bigode=bigode)
        nuca(cab, cabelo)
        quepe(cab)
    return gr.objs


def nuca(m, cor):
    """Cabelo curto dos lados e atrás, embaixo do quepe."""
    c = Bolha(0.955, 0.885, 0.98, n=3.0, funil=0.02, nz=2.9)
    fio = mat(cor, 0.6, relevo=0.3, grao=50)
    verts, faces = [], []
    n, k = 80, 12
    for lado in range(k + 1):
        for i in range(n + 1):
            a = math.radians(62 + (298 - 62) * i / n)
            f = abs(i / n - 0.5) * 2
            baixo = -0.40 + 0.48 * f ** 3
            z = baixo + (0.62 - baixo) * lado / k
            verts.append(c.volta(a, z, 0.05 * math.sin(math.pi * min(1, (lado + 0.3) / k * 1.4)) ** 0.5 if lado < k else 0.02))
    for j in range(k):
        for i in range(n):
            q = j * (n + 1) + i
            faces.append((q, q + 1, q + n + 2, q + n + 1))
    e.objeto("Nuca", verts, faces, fio, m)


def macinho(m, n=4, larg=0.95):
    """Um maço de notas com a cinta."""
    verde, claro = mat((84, 190, 98), 0.6), mat((196, 240, 180), 0.7)
    for i in range(n):
        caixa("Maco", (larg, larg * 0.48, 0.07), (0, 0, 0.04 + i * 0.075), verde if i % 2 else claro, m, canto=0.02)
    nota(m @ M((0, 0, 0.04 + n * 0.075 + 0.02), (-90, 0, 0)), dobra=0.0, larg=larg, alto=larg * 0.48)
    caixa("Cinta", (larg * 0.2, larg * 0.50, n * 0.075 + 0.06), (0, 0, 0.03 + n * 0.0375), mat((255, 240, 200), 0.6), m, canto=0.02)


def moeda(m, r=0.22, cifrao=False):
    """Moeda de ouro com a borda alta (cifrao: o $ em relevo, para as que voam perto)."""
    ouro = mat((255, 184, 30), 0.25, metal=0.7, brilho=0.10)
    g = r * 0.16
    o = torno("Moeda", [(0.001, -g * 0.6), (r * 0.80, -g * 0.6), (r * 0.82, -g), (r * 0.95, -g), (r, -g * 0.6), (r, g * 0.6), (r * 0.95, g), (r * 0.82, g), (r * 0.80, g * 0.6), (0.001, g * 0.6)], ouro, m, lados=40)
    o.data.set_sharp_from_angle(angle=math.radians(32))
    if cifrao:
        e.texto("MoedaCifrao", "$", r * 1.35, g * 0.3, mat((255, 226, 110), 0.3, metal=0.5, brilho=0.25), m @ M((0, 0, g * 0.6)), chanfro=0.004)


def registradora(m):
    """A caixa registradora com a gaveta aberta (no frame dela: pé no z 0, a gaveta sai para -Y)."""
    verm, creme, preto = mat((226, 44, 54), 0.35, verniz=0.6), mat((255, 238, 204), 0.45), mat((36, 36, 54), 0.4)
    ouro = mat(DOURADO, 0.28, metal=0.55)
    caixa("Base", (2.3, 1.9, 0.75), (0, 0, 0.38), verm, m, canto=0.14)
    caixa("Friso", (2.36, 1.96, 0.12), (0, 0, 0.80), ouro, m, canto=0.05)
    # o teclado inclinado
    k = m @ M((0, -0.08, 1.18), (28, 0, 0))
    caixa("Corpo", (2.05, 1.5, 0.75), (0, 0.05, -0.05), verm, k, canto=0.16)
    caixa("Painel", (1.75, 1.15, 0.08), (0, -0.05, 0.34), creme, k, canto=0.04)
    cores = [(250, 250, 250), (90, 200, 255), (255, 204, 60), (96, 214, 110)]
    for i in range(4):
        for j in range(3):
            caixa("Tecla", (0.32, 0.27, 0.16), (-0.63 + i * 0.42, -0.42 + j * 0.36, 0.42), mat(cores[(i + 2 * j) % 4], 0.4), k, canto=0.05)
    caixa("Pescoco", (0.7, 0.35, 0.8), (0, 0.62, 1.75), verm, m, canto=0.1)
    caixa("Visor", (1.7, 0.42, 0.72), (0, 0.55, 2.25), verm, m, canto=0.14)
    caixa("Tela", (1.45, 0.08, 0.48), (0, 0.33, 2.25), mat((16, 40, 36), 0.2, verniz=1), m, canto=0.03)
    e.texto("Cifras", "$$$", 0.5, 0.01, mat((120, 255, 150), 0.4, brilho=3), m @ M((0, 0.275, 2.25), (90, 0, 0)), chanfro=0.0)
    # a gaveta: fundo, lados e frente, com notas e moedas
    g0 = -0.95
    caixa("Gaveta", (2.0, 1.5, 0.10), (0, g0 - 0.62, 0.14), preto, m, canto=0.03)
    for s in (-1, 1):
        caixa("Gaveta", (0.10, 1.5, 0.5), (s * 0.98, g0 - 0.62, 0.36), preto, m, canto=0.03)
    caixa("Gaveta", (2.2, 0.16, 0.66), (0, g0 - 1.36, 0.38), verm, m, canto=0.06)
    caixa("Puxador", (0.7, 0.12, 0.14), (0, g0 - 1.48, 0.40), ouro, m, canto=0.05)
    for i in range(3):
        macinho(m @ M((-0.62 + i * 0.44, g0 - 0.55, 0.22), (0, 0, 90), 0.92), 5, 0.88)
    rnd = random.Random(2)
    for _ in range(16):
        moeda(m @ M((0.72 + rnd.uniform(-0.12, 0.12), g0 - 0.62 + rnd.uniform(-0.5, 0.5), 0.26 + rnd.uniform(0, 0.25)), (rnd.uniform(-40, 40), rnd.uniform(-40, 40), 0)), 0.16)


def presente(m, tam=0.8, cor=(226, 32, 48), fita=(255, 206, 60)):
    """Caixa de presente com laço."""
    c, f = mat(cor, 0.45, verniz=0.4), mat(fita, 0.3, metal=0.35)
    caixa("Presente", (tam, tam, tam * 0.8), (0, 0, 0), c, m, canto=tam * 0.05)
    caixa("Tampa", (tam * 1.1, tam * 1.1, tam * 0.22), (0, 0, tam * 0.42), c, m, canto=tam * 0.05)
    caixa("Fita", (tam * 0.2, tam * 1.13, tam * 0.86), (0, 0, tam * 0.12), f, m, canto=0.02)
    caixa("Fita", (tam * 1.13, tam * 0.2, tam * 0.86), (0, 0, tam * 0.12), f, m, canto=0.02)
    for s in (-1, 1):
        tubo("Laco", [(0, 0, tam * 0.55), (s * tam * 0.28, 0, tam * 0.80), (s * tam * 0.42, 0, tam * 0.62), (s * tam * 0.05, 0, tam * 0.55)], (0.06 * tam, 0.10 * tam), f, m, frente=(0, 1, 0))
