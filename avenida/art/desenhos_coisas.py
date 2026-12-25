"""
As coisas dos desenhos (veja desenhos_base.py): a coxinha, o pastel, o diamante, a chave, a colher, a máscara e a nota. Cada função põe a peça no
modelo `m`, no meio (0, 0, 0), com uns 4 de altura.
"""
import math

from desenhos_base import *  # noqa: F401,F403
from desenhos_base import (ACO, ACO_CLARO, ACO_ESCURO, BRANCO, C, NEON, NOITE, OURO, OURO_CLARO, OURO_ESCURO, TINTA, aim, arredonda, caixa, curva,
                           macio, olho, on_ball, risco_de_luz, roda, shape_faixa, shape_torto)
import bmesh
import bpy
import lowpoly as lp
from mathutils import Vector

MASSA, MASSA_CLARA, MASSA_ESCURA = C(238, 146, 44), C(255, 208, 118), C(196, 98, 22)
FRITO, FRITO_CLARO, FRITO_ESCURO = C(255, 200, 92), C(255, 228, 150), C(226, 146, 44)

COXA = macio([(0.0, -1.78), (0.8, -1.74), (1.32, -1.36), (1.5, -0.75), (1.4, -0.05), (1.05, 0.62), (0.62, 1.2), (0.3, 1.66), (0.12, 1.98), (0.0, 2.06)])


def _pende(y):
    """A pontinha da coxinha cai para um lado."""
    t = max(0.0, (y - 0.4) / 1.7)
    return (0.34 * t * t, 0.0)


def raio_da_coxinha(y):
    for (r0, y0), (r1, y1) in zip(COXA, COXA[1:]):
        if y0 <= y <= y1 and y1 > y0:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    return 0.0


def casca(graus, y, fora=0.0):
    """Um ponto na casca: 0 = a direita de quem olha, 90 = a frente."""
    a, r = math.radians(graus), raio_da_coxinha(y) + fora
    return (_pende(y)[0] + r * math.cos(a), y, r * math.sin(a))


def coxinha(m, mordida=True, massa=MASSA, clara=MASSA_CLARA, escura=MASSA_ESCURA, farelos=130):
    m.add("Massa", massa, shape_torto, perfil=COXA, desvio=_pende)
    bocado = [((1.3, 0.12, 1.02), 0.64), ((1.5, -0.55, 0.98), 0.56), ((0.98, 0.72, 1.0), 0.46)]

    def livre(p, folga=0.1):
        return not mordida or all((Vector(p) - Vector(c)).length > r + folga for c, r in bocado)
    if mordida:
        m.morde("Massa", bocado, C(255, 238, 196))
        # o frango desfiado e o catupiry, dentro da mordida
        for k, (x, y, z, r) in enumerate(((0.92, -0.32, 0.62, 0.3), (1.12, 0.04, 0.5, 0.27), (0.74, 0.12, 0.66, 0.24), (1.18, -0.62, 0.5, 0.24), (0.86, 0.46, 0.6, 0.21))):
            m.sphere("Frango", C(236, 120, 52) if k % 2 else C(250, 158, 78), r, (x, y, z), scale=(1.1, 0.72, 0.9), rot=(0, 0, 25 * k), segments=20, rings=12)
        m.sphere("Queijo", BRANCO, 0.22, (0.98, -0.1, 0.78), scale=(1.15, 0.8, 0.8), segments=20, rings=12)
        for x, y, z in ((1.0, 0.24, 0.72), (0.86, -0.5, 0.88), (1.24, -0.32, 0.7)):
            m.sphere("Cheiro", C(70, 176, 66), 0.075, (x, y, z), segments=12, rings=8)
    for k in range(farelos):
        graus, y = k * 137.5 % 360, -1.55 + 2.75 * ((k * 0.7548) % 1)
        p = casca(graus, y, -0.03)
        if livre(p):
            m.sphere("Farelo", clara if k % 2 else escura, 0.075 + 0.028 * (k % 3), p, scale=(1.15, 0.85, 1), rot=(0, 0, 40 * k), segments=12, rings=8)
    risco_de_luz(m, [casca(148, -0.55, 0.05), casca(146, 0.05, 0.05), casca(140, 0.52, 0.05)], [0.07, 0.13, 0.07])
    risco_de_luz(m, [casca(152, -0.98, 0.05), casca(152, -0.92, 0.05)], 0.09)


def pastel(m):
    """O pastel de feira: a meia-lua estufada, a beirada de garfo, as bolhas da fritura e a mordida escorrendo queijo."""
    r, y0, ALTO = 2.3, -1.25, 1.14
    beira = []
    for a in range(0, 181, 2):  # a beirada de cima, toda em ondinhas
        q = r + 0.07 * math.cos(math.radians(a * 12))
        beira.append((q * math.cos(math.radians(a)), y0 + q * ALTO * math.sin(math.radians(a))))
    m.fofo("Beira", FRITO_ESCURO, arredonda(beira, 0.03, 2)[:-1], r=0.17, passo=0.1)
    m.own |= {"Beira"}
    miolo = [(1.86 * math.cos(math.radians(a)), y0 + 0.1 + 1.86 * ALTO * math.sin(math.radians(a))) for a in range(0, 181, 5)]
    m.fofo("Massa", FRITO, arredonda(miolo, 0.35), r=0.95, alto=0.8, passo=0.1)
    bocado = [((1.42, 0.86, 0.5), 0.66), ((0.72, 1.42, 0.5), 0.56), ((1.86, 0.1, 0.5), 0.5)]
    for rotulo in ("Massa", "Beira"):
        m.morde(rotulo, bocado, C(255, 240, 200))

    def livre(x, y, folga=0.12):
        return all(math.hypot(x - c[0], y - c[1]) > q + folga for c, q in bocado)
    for a in range(6, 180, 12):  # as marcas do garfo
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        if livre(2.1 * x, y0 + 2.1 * ALTO * y):
            m.tube("Garfo", MASSA_ESCURA, [(1.96 * x, y0 + 1.96 * ALTO * y, 0.17), (2.17 * x, y0 + 2.17 * ALTO * y, 0.17)], 0.06, segments=10)
    for k, (x, y, s) in enumerate(((-1.05, -0.2, 0.26), (-0.35, 0.42, 0.3), (0.35, -0.42, 0.24), (-0.25, -0.62, 0.17), (0.5, 0.35, 0.18), (-1.3, -0.7, 0.16), (1.1, -0.6, 0.18), (-0.95, 0.42, 0.15))):
        z = 0.8 * math.sqrt(max(0, 1 - (max(0, 0.95 - (1.86 - math.hypot(x, y - y0 - 0.1))) / 0.95) ** 2))
        m.sphere("Bolha", FRITO_CLARO if k % 2 else C(255, 214, 118), s, (x, y, z - s * 0.35), scale=(1, 0.95, 0.75), segments=22, rings=14)
    # o recheio e o queijo que escorre da mordida
    for k, (x, y, z, s) in enumerate(((0.96, 0.62, 0.12, 0.3), (0.52, 0.94, 0.12, 0.26), (1.28, 0.3, 0.08, 0.27), (0.74, 0.86, 0.26, 0.2), (1.12, 0.42, 0.28, 0.2), (1.56, -0.1, 0.06, 0.2))):
        m.sphere("Carne", C(150, 72, 40) if k % 2 else C(190, 96, 52), s, (x, y, z), segments=18, rings=12)
    queijo = C(255, 226, 84)  # derretido: uma poça na beirada da mordida e três pingos de tamanhos diferentes
    for x, y, z, s, g in ((0.32, 0.78, 0.62, 0.24, 28), (0.62, 0.54, 0.7, 0.28, -36), (0.94, 0.22, 0.66, 0.27, -52), (1.2, -0.1, 0.52, 0.22, -58)):
        m.sphere("Queijo", queijo, s, (x, y, z), rot=(0, 0, g), scale=(1.35, 0.85, 0.5), segments=24, rings=14)
    for x, y0_, y1, z, s in ((0.46, 0.6, 0.12, 0.76, 0.13), (0.8, 0.36, -0.62, 0.76, 0.17), (1.1, 0.05, -0.38, 0.64, 0.13)):
        m.tube("Queijo", queijo, [(x, y0_, z), (x + 0.02, (y0_ + y1) / 2, z + 0.03), (x + 0.02, y1, z)], [s, s * 0.8, s * 1.25], segments=16, cap_rings=6)
    risco_de_luz(m, [(-1.52, -0.32, 0.52), (-1.34, 0.12, 0.6), (-0.98, 0.52, 0.62)], [0.05, 0.085, 0.05])


def diamante(m, tons=None, r=2.15):
    """A pedra de brilhante, de facetas, vista de frente e um pouco de cima."""
    tons = tons or [C(206, 246, 255), C(134, 226, 255), C(62, 184, 248), C(28, 132, 230), C(18, 96, 198)]
    n = 8
    mesa = [Vector((r * 0.62 * math.cos(math.pi * (2 * k + 1) / n), 1.32, r * 0.62 * math.sin(math.pi * (2 * k + 1) / n))) for k in range(n)]
    cinta = [Vector((r * math.cos(math.pi * 2 * k / n), 0.55, r * math.sin(math.pi * 2 * k / n))) for k in range(n)]
    cinta2 = [Vector((v.x, 0.38, v.z)) for v in cinta]
    ponta = Vector((0, -1.85, 0))
    luz = Vector((-0.55, 0.75, 0.62)).normalized()
    faces = [(mesa, tons[0])]
    for k in range(n):
        j = (k + 1) % n
        faces += [((mesa[k], cinta[j], cinta[k]), None), ((mesa[k], mesa[j], cinta[j]), None), ((cinta[k], cinta[j], cinta2[j], cinta2[k]), tons[0]), ((cinta2[k], cinta2[j], ponta), None)]
    for i, (pts, cor) in enumerate(faces):
        meio = sum(pts, Vector((0, 0, 0))) / len(pts)
        nrm = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
        if nrm.dot(meio - Vector((0, 0.1, 0))) < 0:
            nrm = -nrm
        if cor is None:
            q = nrm.dot(luz)
            cor = tons[1] if q > 0.72 else tons[2] if q > 0.32 else tons[3] if q > -0.1 else tons[4]
            if i % 5 == 0 and q > -0.2:
                cor = tons[max(0, tons.index(cor) - 1)]

        def face(bm, pts=pts):
            bm.faces.new([bm.verts.new(p) for p in pts])
        m.own.add(f"Faceta{i}")
        m.add(f"Faceta{i}", cor, face)


def brilho_de_pedra(m, x, y, z, r, cor=BRANCO):
    """A estrelinha de quatro pontas que faz plim."""
    p = []
    for k in range(8):
        q = r if k % 2 == 0 else r * 0.24
        p.append((q * math.sin(math.pi * k / 4), q * math.cos(math.pi * k / 4)))
    m.fofo("Plim", cor, arredonda(p, r * 0.09), r=r * 0.14, pos=(x, y, z), passo=0.08, **NEON)


def chave(m, ouro=OURO, claro=OURO_CLARO, escuro=OURO_ESCURO):
    """A chave gorda, deitada no X: a argola na esquerda e os dentes na direita, para baixo."""
    m.torus("Chave", ouro, 0.92, 0.36, (-1.75, 0, 0), rot=(90, 0, 0), segments=56, tube_segments=22)
    m.torus("Fio", claro, 0.92, 0.13, (-1.75, 0, 0.29), rot=(90, 0, 0), segments=56, tube_segments=14)
    m.tube("Chave", ouro, [(-0.6, 0, 0), (2.65, 0, 0)], 0.31, segments=30, cap_rings=6)
    for x, r in ((-0.5, 0.52), (-0.18, 0.44)):
        m.torus("Anel", escuro, r - 0.13, 0.17, (x, 0, 0), rot=(0, 0, 90), segments=32, tube_segments=14)
    for x, w, h in ((1.42, 0.5, 0.98), (2.24, 0.62, 1.28)):
        m.box("Chave", ouro, (w, h, 0.5), (x, -h / 2, 0), bevel=0.13, segments=5)
    risco_de_luz(m, [(0.25, 0.13, 0.27), (1.7, 0.13, 0.27)], 0.055)
    risco_de_luz(m, [(-1.75 + 0.95 * math.cos(math.radians(a)), 0.95 * math.sin(math.radians(a)), 0.4) for a in range(110, 171, 10)], 0.07)


def colher(m, aco=ACO, claro=ACO_CLARO, escuro=ACO_ESCURO):
    """A colher de sopa, em pé: a concha funda em cima, em forma de ovo, e o cabo que engorda na ponta."""
    fora = macio([(0.0, -0.62), (0.6, -0.5), (0.95, -0.14), (1.06, 0.14), (1.05, 0.26), (0.97, 0.28), (0.9, 0.2)], 5)
    dentro = macio([(0.91, 0.21), (0.8, -0.06), (0.52, -0.32), (0.0, -0.42)], 5)

    def ovo(bm, perfil):
        shape_torto(bm, perfil, lambda y: (0, 0), 72)
        for v in bm.verts:  # deitada de frente, e mais fina na ponta de cima
            x, y, z = v.co.x, -v.co.z, v.co.y
            v.co = (x * (1 - 0.13 * y), 1.45 + 1.34 * y, z)
    m.add("Concha", aco, ovo, perfil=fora)
    m.add("Dentro", C(150, 166, 204), ovo, perfil=dentro)
    m.tube("Cabo", aco, [(0, 0.12, -0.12), (0, -0.25, 0.02), (0, -1.3, 0.1), (0, -2.5, 0.06), (0, -3.05, 0.02)], [0.34, 0.2, 0.2, 0.36, 0.4], segments=28, cap_rings=6)
    m.tube("Friso", claro, [(0, -2.05, 0.36), (0, -2.9, 0.42)], [0.07, 0.15], segments=14)
    # o brilho da louça lavada
    risco_de_luz(m, [(-0.62, 0.95, 0.04), (-0.68, 1.45, 0.05), (-0.52, 2.0, 0.05)], [0.07, 0.14, 0.07])
    risco_de_luz(m, [(-0.26, 2.32, 0.06), (-0.16, 2.37, 0.06)], 0.09)
    m.tube("Sombra", claro, [(0.3, 0.72, -0.16), (0.56, 1.06, -0.12), (0.64, 1.5, -0.1)], [0.05, 0.1, 0.05], segments=12)


def contorno_da_mascara(w=2.3, h=1.0):
    meia = [(0.0, 0.5 * h), (0.42 * w, 0.86 * h), (0.86 * w, 1.0 * h), (1.0 * w, 0.52 * h), (0.93 * w, -0.3 * h), (0.62 * w, -0.86 * h), (0.3 * w, -0.74 * h), (0.12 * w, -0.3 * h)]
    return curva(meia + [(0.0, -0.16 * h)] + [(-x, y) for x, y in reversed(meia[1:])], 8)


def mascara(m, cor=NOITE, faixa=C(255, 206, 60), pupila=True, olho_cor=BRANCO):
    """A máscara do ladrão, com os olhos de quem está tramando e o nó voando para o lado."""
    def rosto(x, y):
        return -0.09 * x * x
    m.fofo("Mascara", cor, contorno_da_mascara(2.3, 1.42), r=0.46, alto=0.36, forma=rosto)
    for s in (-1, 1):
        amendoa = curva([(s * 0.4, -0.02), (s * 0.86, 0.42), (s * 1.5, 0.66), (s * 1.86, 0.4), (s * 1.66, -0.28), (s * 1.12, -0.56), (s * 0.62, -0.4)], 8)
        m.fofo("Olho", olho_cor, amendoa, r=0.18, alto=0.16, pos=(0, 0, 0.3), forma=rosto)
        if pupila:
            x = s * 1.18 + 0.22
            m.sphere("Pupila", TINTA, 0.36, (x, 0.02, 0.4 + rosto(x, 0)), scale=(0.86, 1.04, 0.36), segments=28, rings=16)
            m.sphere("Brilho", BRANCO, 0.115, (x - 0.12, 0.17, 0.52 + rosto(x, 0)), segments=14, rings=8, **NEON)
    risco_de_luz(m, [(-1.98, 0.86, 0.0), (-1.62, 1.12, 0.1), (-1.2, 1.12, 0.2)], [0.05, 0.09, 0.05])
    # o nó, com as duas pontas
    for dy, giro, comp in ((0.18, 26, 1.0), (-0.16, -34, 0.95)):
        a = math.radians(giro)
        m.tube("Ponta", cor, [(2.2, 0.2, -0.5), (2.2 + 0.5 * comp, 0.2 + dy * 1.5, -0.4), (2.2 + comp * math.cos(a), 0.2 + comp * math.sin(a), -0.45)], [0.14, 0.24, 0.3], segments=16)
    m.sphere("No", faixa, 0.3, (2.24, 0.2, -0.3), segments=22, rings=14)


def nota(m, verde=C(64, 190, 88), claro=C(186, 244, 170), escuro=C(22, 128, 62), simbolo="$"):
    """A nota gorda que ondula, com a de trás aparecendo."""
    def onda(x, y):
        return 0.22 * math.sin(x * 1.35 + 0.5)

    def leva(p):
        return (p[0], p[1] + 0.16 * math.sin(p[0] * 1.35 + 0.5))

    def folha(w, h, r):
        q = caixa(w, h, r)
        fino = []
        for a, b in zip(q, q[1:] + q[:1]):
            k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.12))
            fino += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
        return [leva(p) for p in fino]
    with m.em((0.16, 0.3, -0.3), (0, 0, 9)):
        m.fofo("Nota", escuro, folha(4.5, 2.4, 0.3), r=0.1, forma=onda)
    m.fofo("Nota", verde, folha(4.6, 2.5, 0.3), r=0.12, forma=onda)
    m.own |= {"Moldura"}
    m.fofo("Moldura", claro, folha(4.1, 2.0, 0.24), r=0.05, alto=0.05, furos=[folha(3.74, 1.64, 0.18)], pos=(0, 0, 0.135), forma=onda, passo=0.06)
    m.fofo("Moldura", claro, [leva(p) for p in roda(0.74, 48)], r=0.16, alto=0.14, pos=(0, 0, 0.1), forma=onda)
    for s in (-1, 1):
        m.fofo("Moldura", claro, [leva(p) for p in roda(0.2, 24, (s * 1.42, 0))], r=0.06, alto=0.06, pos=(0, 0, 0.1), forma=onda)
    if simbolo:
        import Letras3D as L
        letra = lp.Model("letra", limit=10 ** 9)
        L.nome(letra, "Letra", simbolo, "LuckiestGuy-Regular", 1.05, pos=(0, 0, 0), cor=escuro, fundo=0.12, bisel=0.04, frente=L.OLHA_Z, tol=0.004)
        junta(m, letra, (0, leva((0, 0))[1], onda(0, 0) + 0.24))


def junta(m, parte, pos, rot=(0, 0, 0), escala=1.0):
    """Põe um modelo de fora (de frente para -Z) nesta figura."""
    from mathutils import Matrix
    vira = m.onde @ lp.place(pos, rot, (escala,) * 3) @ Matrix.Rotation(math.pi, 4, "Y")
    for g in parte.groups.values():
        if g["label"] == lp.PIVOT:
            continue
        bm = g["bm"].copy()
        bmesh.ops.transform(bm, matrix=vira, verts=bm.verts)
        malha = bpy.data.meshes.new("parte")
        bm.to_mesh(malha)
        bm.free()
        m.join(g["label"], g["color"], g["material"], malha)


# ------------------------------------------------------------------------------------------------------------------- as coisas que têm cara

def cara(m, p, s=1.0, humor="esperto", olha=(-0.3, 0.05), pano=NOITE, abre=0.5, raio=0.34, chato=True, fundo=0.0, lingua=None, sobe=0.0):
    """A cara de ladrão numa peça de frente lisa, no ponto p: a máscara (pano; None = sem), os dois olhos, as sobrancelhas e a boca."""
    with m.em(p, escala=s):
        if pano:
            w, h = abre + raio + 0.3, raio + 0.17
            m.fofo("Mascara", pano, curva([(-w, 0.06), (-abre, h), (0, h * 0.62), (abre, h), (w, 0.06), (abre, -h * 0.92), (0, -h * 0.42), (-abre, -h * 0.92)], 8), r=0.12, alto=0.12, passo=0.07)
        for q in (-1, 1):
            m.dome("Olho", BRANCO, raio, raio * 0.42, (q * abre, 0, 0.06), rot=(90, 0, 0), segments=36, rings=10)
            x, y = q * abre + olha[0] * raio * 0.4, olha[1] * raio * 0.4
            m.dome("Pupila", TINTA, raio * 0.62, raio * 0.16, (x, y, 0.06 + raio * 0.35), rot=(90, 0, 0), segments=30, rings=6)
            m.dome("Brilho", BRANCO, raio * 0.2, raio * 0.08, (x - raio * 0.2, y + raio * 0.24, 0.06 + raio * 0.47), rot=(90, 0, 0), segments=16, rings=4, **NEON)
            if humor == "bravo":
                m.tube("Sobrancelha", pano or TINTA, [(q * (abre - raio * 0.95), raio * 0.62, 0.24), (q * (abre + raio * 0.95), raio * 1.2, 0.2)], [0.09, 0.075], segments=12)
        y = -raio - 0.36 - sobe
        if humor == "bravo":
            fora = curva([(-0.5, y + 0.1), (0.0, y + 0.14), (0.52, y + 0.14), (0.36, y - 0.2), (0.0, y - 0.28), (-0.34, y - 0.2)], 6)
            m.fofo("Boca", C(110, 16, 40), fora, r=0.08, alto=0.05, passo=0.06)
            m.fofo("Dentes", BRANCO, [(-0.4, y + 0.1), (0.42, y + 0.13), (0.36, y - 0.02), (-0.32, y - 0.04)], r=0.04, alto=0.04, pos=(0, 0, 0.05), passo=0.05)
        elif humor == "feliz":
            fora = [(0.46 * math.cos(math.radians(a)), y + 0.12 + 0.44 * math.sin(math.radians(a))) for a in range(180, 361, 8)]
            m.fofo("Boca", C(110, 16, 40), arredonda(fora, 0.06), r=0.08, alto=0.05, passo=0.06)
            m.sphere("Lingua", lingua or C(255, 110, 140), 0.24, (0.02, y - 0.18, 0.05), scale=(1.05, 0.55, 0.3), segments=20, rings=12)
        else:
            m.tube("Boca", TINTA, [(-0.4, y + 0.02, 0.05), (-0.12, y - 0.08, 0.08), (0.18, y - 0.04, 0.08), (0.46, y + 0.16, 0.05)], [0.05, 0.065, 0.065, 0.055], segments=12)


def oculos(m, p, s=1.0, cor=TINTA):
    """Os óculos escuros de quem está de férias."""
    with m.em(p, escala=s):
        for q in (-1, 1):
            lente = curva([(q * 0.08, 0.26), (q * 0.95, 0.32), (q * 1.02, 0.0), (q * 0.78, -0.4), (q * 0.36, -0.42), (q * 0.1, -0.1)], 7)
            m.fofo("Lente", cor, lente, r=0.14, alto=0.13, passo=0.07)
            m.tube("Reflexo", BRANCO, [(q * 0.52 - 0.22, 0.02, 0.16), (q * 0.52 + 0.02, 0.2, 0.16)], 0.045, segments=10, **NEON)
        m.tube("Lente", cor, [(-1.05, 0.26, 0.02), (0, 0.24, 0.08), (1.05, 0.26, 0.02)], 0.075, segments=12)


def raio(m, cor=C(255, 214, 36), lado=C(255, 150, 20), rosto=True):
    """O raio do hacker, bravo e faiscando."""
    zigue = [(0.35, 2.35), (-1.35, 0.1), (-0.32, 0.1), (-0.85, -2.35), (1.45, 0.62), (0.36, 0.62), (1.25, 2.35)]
    m.fofo("Raio", lado, arredonda([(x * 1.1, y * 1.05) for x, y in zigue], 0.2), r=0.24, alto=0.3, pos=(0.12, -0.12, -0.5), passo=0.12)
    m.fofo("Raio", cor, arredonda(zigue, 0.2), r=0.32, alto=0.34, passo=0.1)
    risco_de_luz(m, [(-0.72, 0.62, 0.28), (0.16, 1.78, 0.28)], [0.05, 0.09])
    if rosto:
        cara(m, (0.12, 0.66, 0.3), 0.92, "bravo", olha=(-0.2, -0.1), abre=0.42, raio=0.32)


def coroa(m, ouro=OURO, claro=OURO_CLARO, escuro=OURO_ESCURO, forro=C(214, 30, 72), pedras=(C(255, 60, 90), C(60, 170, 255), C(70, 220, 120)), rosto=True):
    """A coroa gorda de cinco pontas, com o forro de veludo e cara de quem manda."""
    n, seg = 5, 100
    def altura(a):
        t = (a * n / (2 * math.pi)) % 1
        return 0.62 + 1.5 * (1 - abs(2 * t - 1)) ** 1.25
    def anel(bm):
        voltas = []
        for r, f in ((1.62, 0.0), (1.8, 0.0), (1.94, 1.0), (1.82, 1.0), (1.62, 0.6)):
            voltas.append([bm.verts.new((r * math.sin(2 * math.pi * k / seg), -0.9 + (0.1 if f == 0 and r > 1.7 else 0) + f * (altura(2 * math.pi * k / seg) + 0.9) * (1 if f == 1 else 0.7), r * math.cos(2 * math.pi * k / seg))) for k in range(seg)])
        voltas.append(voltas[0])
        for a, b in zip(voltas, voltas[1:]):
            for k in range(seg):
                bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    m.add("Coroa", ouro, anel)
    m.sphere("Forro", forro, 1.0, (0, -0.1, 0), scale=(1.6, 1.15, 1.6), segments=44, rings=24)
    m.torus("Fita", claro, 1.76, 0.2, (0, -0.84, 0), segments=72, tube_segments=18)
    m.torus("Fita", escuro, 1.83, 0.09, (0, 0.24, 0), segments=72, tube_segments=12)
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        x, z = 1.94 * math.sin(a), 1.94 * math.cos(a)
        m.sphere("Bola", claro, 0.27, (x, 2.24, z), segments=26, rings=16)
    for k in range(12):
        a = 2 * math.pi * k / 12
        m.sphere(f"Pedra{k % 3}", pedras[k % 3], 0.15, (1.94 * math.sin(a), -0.84, 1.94 * math.cos(a)), segments=18, rings=12)
    if rosto:
        with m.em((0, 0.06, 1.96), escala=1.12):  # os olhos de quem manda, com a pálpebra pesada, e o bigodão
            for s in (-1, 1):
                m.dome("Olho", BRANCO, 0.42, 0.2, (s * 0.5, 0, 0), rot=(90, 0, 0), segments=36, rings=10)
                m.dome("Pupila", TINTA, 0.25, 0.07, (s * 0.5 - 0.06, -0.06, 0.16), rot=(90, 0, 0), segments=30, rings=6)
                m.dome("Brilho", BRANCO, 0.085, 0.03, (s * 0.5 - 0.14, 0.05, 0.22), rot=(90, 0, 0), segments=16, rings=4, **NEON)
                m.tube("Sobrancelha", TINTA, [(s * 0.12, 0.3, 0.22), (s * 0.46, 0.44, 0.24), (s * 0.94, 0.4, 0.1)], [0.1, 0.13, 0.06], segments=14)
                ponta = [(s * 0.02, -0.56, 0.16), (s * 0.34, -0.68, 0.22), (s * 0.78, -0.6, 0.12), (s * 1.08, -0.34, -0.06), (s * 1.0, -0.12, -0.06), (s * 0.86, -0.22, 0.0)]
                m.tube("Bigode", TINTA, ponta, [0.1, 0.17, 0.14, 0.09, 0.07, 0.05], segments=16)


def sol(m, cor=C(255, 206, 40), raio_=C(255, 140, 20), claro=C(255, 230, 110), oculos_=True):
    """O sol do Museu, de óculos escuros."""
    n = 12
    for k in range(n):
        a = 2 * math.pi * k / n
        with m.em((1.72 * math.sin(a), 1.72 * math.cos(a), -0.25), (0, 0, -math.degrees(a))):
            comp = 1.0 if k % 2 == 0 else 0.72
            m.fofo("Raio", raio_ if k % 2 == 0 else cor, arredonda([(-0.42, -0.25), (0.42, -0.25), (0, comp)], 0.12), r=0.2, alto=0.2, passo=0.1)
    m.sphere("Sol", cor, 1.0, scale=(1.62, 1.62, 0.95), segments=60, rings=36)
    risco_de_luz(m, [(-1.18, 0.55, 0.62), (-0.9, 0.98, 0.6), (-0.48, 1.26, 0.62)], [0.05, 0.1, 0.05])
    if oculos_:
        oculos(m, (0, 0.28, 0.98), 1.12)
    else:
        cara(m, (0, 0.3, 0.92), 1.1, "feliz", pano=None)
    bocado = [(0.72 * math.cos(math.radians(a)), -0.42 + 0.62 * math.sin(math.radians(a))) for a in range(180, 361, 8)]
    if oculos_:
        m.fofo("Boca", C(150, 40, 20), arredonda(bocado, 0.08), r=0.1, alto=0.06, pos=(0, 0, 0.84), passo=0.07)
        m.fofo("Dentes", BRANCO, [(-0.58, -0.44), (0.58, -0.44), (0.5, -0.62), (-0.5, -0.62)], r=0.05, alto=0.05, pos=(0, 0, 0.9), passo=0.06)
        m.sphere("Lingua", C(255, 110, 120), 0.3, (0, -0.9, 0.86), scale=(1.1, 0.5, 0.3), segments=20, rings=12)
    for q in (-1, 1):
        m.sphere("Bochecha", C(255, 150, 40), 0.24, (q * 1.06, -0.36, 0.68), scale=(1, 0.7, 0.4), segments=20, rings=12)


CHAMA = [(-0.1, 2.5), (0.42, 1.62), (0.72, 1.92), (1.06, 1.1), (1.5, 0.2), (1.52, -0.78), (0.98, -1.7), (0.0, -2.05), (-0.98, -1.7), (-1.52, -0.8), (-1.42, 0.12), (-1.0, 0.66), (-0.92, 1.24), (-0.56, 0.98), (-0.62, 1.72)]


def fogo(m, fora=C(255, 74, 26), meio=C(255, 150, 24), dentro=C(255, 222, 70), rosto=True):
    """A labareda que ri de quem não corre."""
    m.fofo("Fogo", fora, curva(CHAMA, 6), r=0.42, alto=0.4, passo=0.11)
    m.fofo("Meio", meio, [(x * 0.74, y * 0.74 - 0.36) for x, y in curva(CHAMA, 6)], r=0.3, alto=0.24, pos=(0, 0, 0.26), passo=0.1)
    m.fofo("Miolo", dentro, [(x * 0.5 , y * 0.46 - 0.84) for x, y in curva(CHAMA, 6)], r=0.24, alto=0.16, pos=(0, 0, 0.44), passo=0.08)
    risco_de_luz(m, [(-1.22, -0.5, 0.36), (-1.2, -0.05, 0.36)], [0.07, 0.09])
    if rosto:
        cara(m, (0.0, -0.42, 0.62), 1.02, "bravo", olha=(0.2, 0.0), abre=0.46, raio=0.34)


def caveira(m, osso=C(252, 246, 236), petalas=(C(255, 84, 140), C(60, 190, 255)), folha=C(70, 200, 110), escuro=C(60, 34, 84), ouro=OURO):
    """A caveirinha de açúcar, com flor no olho: é doce, não assusta ninguém."""
    m.sphere("Osso", osso, 1.0, (0, 0.5, 0), scale=(1.85, 1.68, 1.3), segments=60, rings=36)
    m.box("Osso", osso, (1.9, 1.35, 1.5), (0, -1.0, 0.22), bevel=0.5, segments=8)
    c, h = (0, 0.5, 0), (1.85, 1.68, 1.3)

    def na_pele(x, y, sai=0.0):
        return on_ball(c, h, (x / h[0], (y - c[1]) / h[1], math.sqrt(max(0.02, 1 - (x / h[0]) ** 2 - ((y - c[1]) / h[1]) ** 2))), sai)
    for s in (-1, 1):
        # a flor em volta do olho e o olho fundo com brilho
        cor = petalas[0 if s < 0 else 1 % len(petalas)]
        for k in range(8):
            a = 2 * math.pi * k / 8
            p, n = na_pele(s * 0.84 + 0.56 * math.cos(a), 0.36 + 0.56 * math.sin(a), 0.02)
            m.sphere("Petala", cor, 0.29, p, rot=aim(n), scale=(1, 0.5, 1), segments=22, rings=14)
        p, n = na_pele(s * 0.84, 0.36, 0.02)
        m.dome("Fundo", escuro, 0.52, 0.22, p, rot=aim(n), segments=34, rings=8)
        for dx, dy, r in ((-0.15, 0.17, 0.16), (0.17, -0.16, 0.075)):
            p, n = na_pele(s * 0.84 + dx, 0.36 + dy, 0.2)
            m.dome("Brilho", BRANCO, r, r * 0.4, p, rot=aim(n), segments=18, rings=4, **NEON)
        for k, (x, y) in enumerate(((0.72, 1.36), (1.14, 1.1), (1.5, -0.06), (1.42, 0.86))):  # os pinguinhos de glacê
            p, n = na_pele(s * x, y, 0.0)
            m.sphere("Glace", petalas[(k + (s > 0)) % len(petalas)], 0.1, p, rot=aim(n), scale=(1, 0.6, 1), segments=16, rings=10)
    # o nariz de coração, de ponta-cabeça
    q = 0.021
    nariz = [(16 * math.sin(t) ** 3 * q, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * q - 0.38) for t in [2 * math.pi * k / 36 for k in range(36)]]
    m.fofo("Fundo", escuro, nariz, r=0.08, alto=0.06, pos=(0, 0, 1.22), passo=0.06)
    # o sorriso costurado
    m.tube("Boca", escuro, [(-0.82, -0.92, 0.94), (-0.4, -1.12, 1.0), (0, -1.17, 1.02), (0.4, -1.12, 1.0), (0.82, -0.92, 0.94)], 0.055, segments=12)
    for x in (-0.6, -0.3, 0.0, 0.3, 0.6):
        y = -1.17 + 0.3 * (x / 0.82) ** 2 * 0.85
        m.tube("Boca", escuro, [(x, y + 0.17, 0.99), (x, y - 0.17, 0.99)], 0.05, segments=10)
    # a flor da testa
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        m.sphere("Flor", petalas[0], 0.22, (0.3 * math.cos(a), 1.46 + 0.3 * math.sin(a), 0.98), scale=(1, 1, 0.5), segments=20, rings=12)
    m.sphere("Miolo", ouro, 0.17, (0, 1.46, 1.08), scale=(1, 1, 0.6), segments=20, rings=12)
    for s in (-1, 1):
        m.fofo("Folha", folha, curva([(s * 0.42, 1.4), (s * 0.72, 1.62), (s * 1.12, 1.5), (s * 0.74, 1.3)], 6), r=0.08, alto=0.06, pos=(0, 0, 0.92), passo=0.07)


def coxinha_com_cara(m):
    """A coxinha do cartão: inteira, mascarada e com a mão na cintura."""
    coxinha(m, mordida=False)
    c, h = (0, -0.42, 0), (1.5, 1.6, 1.5)
    m.add("Mascara", NOITE, shape_faixa, c=c, h=h, y0=0.12, y1=0.5, fora=0.02, seg=72)
    from desenhos_base import no_da_mascara
    no_da_mascara(m, (1.42, 0.12, -0.3), 1, NOITE, 0.95)
    for s in (-1, 1):
        olho(m, c, tuple(v + 0.03 for v in h), (s * 0.46, 0.31, 0.9), 0.36, olha=(-0.35, 0.05))
    m.tube("Boca", TINTA, [(-0.42, -0.62, 1.47), (-0.12, -0.76, 1.52), (0.2, -0.72, 1.52), (0.5, -0.5, 1.45)], [0.05, 0.07, 0.07, 0.055], segments=12)
    for s, p in ((-1, [(-1.4, -0.7, 0.3), (-1.95, -0.62, 0.5), (-2.12, 0.0, 0.62)]), (1, [(1.4, -0.75, 0.3), (1.98, -0.9, 0.35), (1.62, -1.3, 0.8)])):
        m.tube("Massa", MASSA, p, [0.24, 0.2, 0.25], segments=16, cap_rings=6)


def diamante_com_cara(m):
    diamante(m)
    cara(m, (-0.4, 0.2, 2.12), 0.92, "feliz", olha=(0.3, 0.1), abre=0.52, raio=0.36)
    brilho_de_pedra(m, 1.7, 1.5, 2.3, 0.66)
    brilho_de_pedra(m, -1.9, -0.95, 1.6, 0.36)


def garfo(m, aco=ACO, claro=ACO_CLARO):
    """O garfo em pé, com o meio dele na origem."""
    m.tube("Cabo", aco, [(0, 1.0, 0), (0, 0.4, 0), (0, -1.6, 0.04), (0, -2.5, 0.02)], [0.2, 0.17, 0.27, 0.33], segments=24, cap_rings=6)
    m.fofo("Cabo", aco, arredonda([(-0.62, 1.42), (0.62, 1.42), (0.3, 0.8), (-0.3, 0.8)], [0.1, 0.1, 0.3, 0.3]), r=0.2, alto=0.17, passo=0.09)
    for x in (-0.48, -0.16, 0.16, 0.48):
        m.tube("Dente", aco, [(x, 1.35, 0), (x * 1.06, 2.5, 0.04)], [0.13, 0.1], segments=16, cap_rings=4)
    m.tube("Friso", claro, [(0, -1.7, 0.27), (0, -2.4, 0.33)], [0.07, 0.13], segments=14)


def coxinha_de_brasao(m):
    """A coxinha mascarada na frente de dois garfos cruzados: a bandeira pirata da lanchonete."""
    for s, z in ((-1, -1.5), (1, -1.95)):
        with m.em((0, -0.15, z), (0, 0, s * 47), 1.14):
            garfo(m, C(122, 132, 162), ACO)  # mais escuros: a coxinha é que aparece primeiro
    coxinha(m, mordida=False, farelos=80)
    c, h = (0, -0.42, 0), (1.5, 1.6, 1.5)
    m.add("Mascara", NOITE, shape_faixa, c=c, h=h, y0=0.08, y1=0.54, fora=0.03, seg=72)
    for s in (-1, 1):
        olho(m, c, tuple(v + 0.04 for v in h), (s * 0.5, 0.31, 0.9), 0.42, olha=(-0.35, 0.05))
    m.tube("Boca", TINTA, [(-0.46, -0.66, 1.47), (-0.12, -0.84, 1.52), (0.24, -0.8, 1.52), (0.56, -0.54, 1.43)], [0.06, 0.09, 0.09, 0.07], segments=12)


def colheres_de_brasao(m):
    """As duas colheres cruzadas de quem sai da cadeia cavando."""
    for s, z in ((1, -0.55), (-1, 0.55)):
        with m.em((0, -0.1, z), (0, 0, s * 42)):
            with m.em((0, 0.3, 0)):
                colher(m)


def mascara_de_brasao(m):
    """A máscara com os olhos acesos no escuro."""
    mascara(m, cor=C(236, 240, 252), faixa=C(150, 162, 190), pupila=False, olho_cor=TINTA)
    for s in (-1, 1):
        x = s * 1.16 + 0.06
        m.dome("Bola", BRANCO, 0.42, 0.2, (x, 0.0, 0.42 - 0.09 * x * x), rot=(90, 0, 0), segments=34, rings=10)
        m.dome("Pupila", TINTA, 0.22, 0.08, (x + 0.1, 0.02, 0.58 - 0.09 * x * x), rot=(90, 0, 0), segments=26, rings=6)
