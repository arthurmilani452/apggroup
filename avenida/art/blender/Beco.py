"""O beco da Cidade Neon, atrás do Arcade, na esquina do Beco do Apagão (25/12; builder/neon_chao.py). O dono: "bem mais feitas", com pouca
coisa, grande e clara. As cores: o roxo da parede do Arcade, o rosa do quarteirão e a luz âmbar.

  BecoArcade    o que veste as duas paredes lisas do Arcade: o rodapé, os pilares redondos, a moldura do alto e a das duas janelas de
                tijolo de vidro (o vidro aceso é uma imagem, art/checker/vidro_beco.py), o cano, o bocal com a lâmpada
                acesa na mão do mico do mural (o mural é uma imagem, art/checker/mural_beco.py), as patas cor-de-rosa do gato subindo a
                parede até o ar-condicionado e a grelha do vapor. A origem é o pé da parede dos fundos, no meio dela, olhando para o beco.
  GatoBandido   o gato mascarado esparramado em cima do ar-condicionado, com o espetinho que ele roubou da barraquinha: churrasquinho de
                gato. O Rabo balança. A origem é o meio do tampo do ar-condicionado.
  PlacaMolhado  o cavalete de piso molhado, com o desenho do policial de pernas para o ar, do lado das duas poças perto da avenida.

Frente para -Z, chão em y = 0, a peça Pivot na origem.
Rodar: python3 avenida/art/blender/build_all.py Beco"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import LojinhasKit as k  # noqa: E402
from Bichinhos import INK, WHITE, eye, front_z, on_ball  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = lp.rgb
KIT_TRIS = 2200
CAT_TRIS = 1900  # como desenhado; o que vai para o Roblox perde as faces escondidas (hidden.py)
SIGN_TRIS = 480

# ------------------------------------------------------------------ as medidas do Arcade (small_shops.py), no frame do kit
HALF = 18.0  # a parede dos fundos vai de u = -18 a 18 (u: a direita de quem olha do beco)
DEEP = 27.3  # a da travessa vai da esquina (s = 0) até a fachada (s: a direita de quem olha da travessa)
TOP = 12.2  # onde o telhado começa
BULB = (14.22, 7.03, 0.72)  # o meio da lâmpada (u, v, w): a mão do mico no mural (neon_chao.MURAL)
GRATE = (22.6, 4.4)  # (u, w) da grelha do vapor, no chão da esquina
GLASS = ((0.75, 7.7), (-14.2, 7.7), (4.4, 2.2))  # o meio (u, v) de cada janela de tijolo de vidro e o tamanho (neon_chao.GLASS)

BASE = C(56, 42, 122)
TRIM = C(134, 104, 220)
PIPE = C(206, 84, 168)
BAND = C(92, 40, 104)
PORCELAIN = C(244, 236, 226)
LAMP = C(255, 206, 112)
STEEL = C(104, 100, 134)
PIT = C(34, 22, 58)
PAW = C(255, 132, 196)

BACK = k.FRENTE  # (u, v, w): de frente para a parede dos fundos
SIDE = Matrix(((0, 0, -1, -HALF), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))  # (s, v, w): de frente para a parede da travessa


def bar(m, label, color, wall, a, b, profile):
    """Um perfil (w, v) corrido de a até b, encostado na parede."""
    m.add(label, color, lp.shape_prism, wall @ lp.place(((a + b) / 2, 0, 0)), outline=profile, depth=b - a, plane="ZY")


def rib(m, wall, at, half=0.62, out=0.36):
    """Pilar de quina redonda, do rodapé à moldura."""
    pts = [(at - half, -0.05), (at + half, -0.05), (at + half, out * 0.45), (at + half * 0.72, out), (at - half * 0.72, out), (at - half, out * 0.45)]
    lift = Matrix(((1, 0, 0, 0), (0, 0, 1, (1.9 + 11.5) / 2), (0, 1, 0, 0), (0, 0, 0, 1)))  # (u, w) no chão, a altura para cima
    m.add("Moldura", TRIM, lp.shape_prism, wall @ lift, outline=pts, depth=11.5 - 1.9, plane="XY")


def paw(m, s, v, turn, r=0.3):
    """Uma pata na parede da travessa: a almofada e os quatro dedos, chatas como tinta."""
    c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def flat(x, y, rx, ry, n):
        pts = [(s + (x + rx * math.cos(2 * math.pi * i / n)) * c - (y + ry * math.sin(2 * math.pi * i / n)) * d,
                v + (x + rx * math.cos(2 * math.pi * i / n)) * d + (y + ry * math.sin(2 * math.pi * i / n)) * c) for i in range(n)]
        k.junta(m, "Pata", PAW, k.shape_placa, SIDE, contorno=pts, fundo=0.06, costas=False)

    flat(0, 0, r, r * 0.82, 8)
    for a in (-52, -18, 18, 52):
        flat(r * 1.42 * math.sin(math.radians(a)), r * 1.42 * math.cos(math.radians(a)), r * 0.33, r * 0.42, 6)


def beco_arcade():
    m = lp.Model("BecoArcade", limit=KIT_TRIS, view=(-0.9, 0.35, -1.0), sharp=lp.ORGANIC_ANGLE)
    skirt = [(-0.05, 0.0), (0.44, 0.0), (0.44, 1.5), (0.36, 1.78), (0.14, 1.95), (-0.05, 1.95)]
    crown = [(-0.05, 11.42), (0.18, 11.42), (0.46, 11.62), (0.5, 11.86), (0.4, 12.08), (0.2, 12.16), (-0.05, 12.16)]
    for wall, a, b in ((BACK, -HALF, HALF), (SIDE, 0.0, DEEP)):
        bar(m, "Rodape", BASE, wall, a, b, skirt)
        bar(m, "Moldura", TRIM, wall, a, b, crown)
    # a esquina: uma coluna redonda que junta as duas paredes
    col = [(0.0, 0.0), (0.98, 0.0), (0.98, 1.62), (0.84, 1.95), (0.7, 2.1), (0.7, 11.2), (0.86, 11.42), (0.98, 11.8), (0.86, 12.16), (0.0, 12.16)]
    m.lathe("Rodape", BASE, col[:4] + [(0.0, 1.95)], pos=(-HALF + 0.3, 0, 0.3), segments=16)
    m.lathe("Moldura", TRIM, [(0.0, 1.95)] + col[4:], pos=(-HALF + 0.3, 0, 0.3), segments=16)
    for u in (4.9, -3.4, -11.0, -17.4):
        rib(m, BACK, u)
    for s in (13.4, 25.6):
        rib(m, SIDE, s)
    # o cano que desce do telhado no meio do corredor, com o cotovelo no pé
    x, w = -7.2, 0.56
    m.add("Cano", PIPE, lp.shape_tube, BACK, points=[(x, 11.6, 0.1), (x, 11.1, 0.42), (x, 10.6, w), (x, 1.3, w), (x, 0.75, w + 0.18), (x, 0.5, w + 0.85)], radius=0.38, segments=9,
          cap_rings=1)
    for v in (3.4, 9.0):
        m.lathe("Braco", BAND, [(0.0, -0.24), (0.42, -0.24), (0.54, -0.1), (0.54, 0.1), (0.42, 0.24), (0.0, 0.24)], pos=(-x, v, -w), segments=9)
    # a moldura redonda das duas janelas de tijolo de vidro (o vidro aceso é uma imagem, art/checker/vidro_beco.py)
    w, h = GLASS[-1][0] / 2 + 0.06, GLASS[-1][1] / 2 + 0.06
    for u, v in GLASS[:-1]:
        ring = lp.rounded_outline([(-u - w, v - h), (-u + w, v - h), (-u + w, v + h), (-u - w, v + h)], 0.34, steps=2)
        m.loop("Moldura", TRIM, [(a, b, -0.1) for a, b in ring], 0.2, depth_radius=0.24, normal=(0, 0, 1), segments=6)
    # o bocal de louça na parede e a lâmpada acesa
    u, v, w = BULB
    k.torno(m, "Bocal", PORCELAIN, [(0.46, 0.0), (0.46, 0.08), (0.36, 0.17), (0.27, 0.22), (0.27, 0.4)], (u, v, 0.0), seg=12, deitado=True)
    k.torno(m, "Lampada", LAMP, [(0.2, w - 0.36), (0.32, w - 0.22), (0.45, w - 0.02), (0.47, w + 0.16), (0.39, w + 0.34), (0.22, w + 0.46), (0.0, w + 0.5)], (u, v, 0.0), seg=12,
            deitado=True, mat="Neon")
    # as patas do gato, da calçada do beco até o ar-condicionado
    for s, v, turn in ((2.3, 2.5, -30), (3.35, 3.0, -52), (3.95, 3.95, -20), (5.0, 4.35, -48), (5.5, 5.35, -14), (6.55, 5.7, -40), (6.95, 6.6, -6)):
        paw(m, s, v, turn)
    # a grelha do vapor, rente ao chão: a moldura redonda, as barras e o fundo com um resto de luz rosa
    gx, gz, h = -GRATE[0], -GRATE[1], 1.7
    ring = lp.rounded_outline([(gx - h, gz - h), (gx + h, gz - h), (gx + h, gz + h), (gx - h, gz + h)], 0.5, steps=2)
    m.prism("Fundo", PIT, ring, 0.05, pos=(0, 0.085, 0), plane="XZ")
    m.loop("Grelha", STEEL, [(a, 0.12, b) for a, b in ring], 0.2, depth_radius=0.16, normal=(0, 1, 0), segments=6)
    for i in range(-2, 3):
        m.capsule("Grelha", STEEL, 2 * h - 0.5, 0.11, pos=(gx + 0.56 * i, 0.15, gz), rot=(90, 0, 0), segments=6, rings=1)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o gato
class Held(lp.Model):
    """Desenha com os atalhos do Model numa peça girada (a cabeça do gato), dentro de outro modelo."""

    def __init__(self, m, matrix):
        self.m, self.matrix = m, matrix

    def add(self, label, color, builder, matrix=None, material="", **kw):
        self.m.add(label, color, builder, self.matrix @ matrix if matrix is not None else self.matrix, material, **kw)


def shape_band(bm, half, a0, a1, low, high, out, n=12):
    """Uma faixa colada na frente de um elipsoide (a máscara): de a0 a a1 graus em volta, de low(a) a high(a) de altura."""
    rows = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        col = []
        for t in (0.0, 0.5, 1.0):
            y = low(a) + (high(a) - low(a)) * t
            flat = math.sqrt(max(1 - (y / half[1]) ** 2, 0.0))
            p = Vector((half[0] * flat * math.sin(a), y, -half[2] * flat * math.cos(a)))
            nrm = Vector((p.x / half[0] ** 2, p.y / half[1] ** 2, p.z / half[2] ** 2)).normalized()
            col.append(bm.verts.new(p + nrm * (out if t == 0.5 else out * 0.5)))
        rows.append(col)
    for a, b in zip(rows, rows[1:]):
        for j in range(2):
            bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))


def smooth(points, n=2):
    """A linha lisa que passa pelos pontos, n trechos entre cada dois."""
    out = []
    for i in range(len(points) - 1):
        p0, p1, p2, p3 = (Vector(points[min(max(i + j, 0), len(points) - 1)]) for j in (-1, 0, 1, 2))
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)))
    return out + [tuple(points[-1])]


def gato_bandido():
    m = lp.Model("GatoBandido", limit=CAT_TRIS, view=(-0.35, -0.12, -1.3), sharp=lp.ORGANIC_ANGLE)
    fur, stripe, cream, pink, mask = C(250, 148, 52), C(206, 92, 28), C(255, 238, 208), C(255, 146, 174), C(44, 34, 78)
    # deitado de lado a lado no tampo: o corpo gordinho, o quadril e a barriga clara virada para a rua
    body, bh = (0.5, 0.66, 0.06), (1.62, 0.68, 0.86)
    m.sphere("Pelo", fur, 1.0, pos=body, scale=bh, segments=11, rings=6)
    m.sphere("Pelo", fur, 1.0, pos=(1.6, 0.64, 0.0), scale=(0.82, 0.66, 0.92), segments=9, rings=5)
    m.sphere("Focinho", cream, 1.0, pos=(0.45, 0.5, -0.42), scale=(1.12, 0.44, 0.5), segments=8, rings=4)
    for x, w in ((0.05, 0.1), (0.62, 0.12), (1.2, 0.1)):  # as listras do lombo
        m.tube("Listra", stripe, [on_ball(body, bh, ((x - body[0]) * 0.62, y, z), -0.02)[0] for y, z in ((0.36, -0.9), (0.9, -0.5), (1.0, 0.1))], [0.05, w, 0.06],
               segments=5, cap_rings=1)

    def foot(x, y, z, r=0.28):
        m.sphere("Focinho", cream, r, pos=(x, y, z), scale=(1, 0.86, 1.1), segments=7, rings=4)

    # a pata da frente e a de trás penduradas na beirada
    m.tube("Pelo", fur, [(-0.62, 0.5, -0.5), (-0.6, 0.36, -1.08), (-0.58, -0.2, -1.34), (-0.6, -0.55, -1.34)], [0.3, 0.27, 0.23, 0.21], segments=7, cap_rings=1)
    foot(-0.6, -0.7, -1.4)
    m.tube("Pelo", fur, [(1.7, 0.5, -0.5), (1.78, 0.42, -1.08), (1.74, -0.1, -1.36), (1.76, -0.36, -1.36)], [0.38, 0.33, 0.25, 0.22], segments=7, cap_rings=1)
    foot(1.76, -0.5, -1.42)
    # a outra pata segura o espetinho
    m.tube("Pelo", fur, smooth([(-1.7, 0.42, -0.35), (-2.3, 0.44, -0.85), (-2.42, 0.95, -1.12)]), [0.3, 0.29, 0.27, 0.25, 0.23], segments=7, cap_rings=1)
    foot(-2.44, 1.08, -1.16)
    food = Held(m, lp.place((-2.44, 1.05, -1.18), (6, 0, 9)))
    food.cylinder("Palito", C(240, 208, 150), 3.1, 0.065, pos=(0, 0.62, 0), segments=5)
    for y, c, s in ((0.74, C(142, 66, 42), 0.52), (1.18, C(228, 62, 56), 0.42), (1.6, C(142, 66, 42), 0.5)):
        food.box("Comida", c, (s, 0.38, s), pos=(0, y, 0), rot=(0, 25 * y, 0), bevel=0.12)
    # a cabeça grande, virada para quem vem da avenida
    head = Held(m, lp.place((-1.28, 1.22, -0.5), (-10, 12, 6)))
    hc, hh = (0, 0, 0), (0.94, 0.78, 0.76)
    head.sphere("Pelo", fur, 1.0, scale=hh, segments=14, rings=8)
    for s in (-1, 1):
        head.capsule("Pelo", fur, 0.42, 0.3, radius2=0.06, pos=(s * 0.54, 0.76, -0.02), rot=(0, 0, s * -22), segments=8, rings=1)
        head.capsule("Orelha", pink, 0.3, 0.19, radius2=0.05, pos=(s * 0.55, 0.74, -0.22), rot=(0, 0, s * -22), scale=(1, 1, 0.5), segments=6, rings=1)

    def slim(a):  # a máscara é mais alta em cima de cada olho e afina para os lados
        return 0.04 + 0.22 * math.exp(-((abs(math.degrees(a)) - 26) / 34) ** 2) + 0.03 * math.cos(a)

    head.add("Mascara", mask, shape_band, half=hh, a0=-96, a1=96, out=0.07, low=lambda a: 0.12 - slim(a), high=lambda a: 0.12 + slim(a))
    for y, dx in ((0.34, 1.62), (-0.06, 1.56)):  # as pontas do nó
        head.add("Mascara", mask, lp.shape_tube, points=[(0.9, 0.12, 0.05), (1.22, 0.14 + y * 0.3, 0.16), (dx, 0.12 + y, 0.2)], radius=[0.07, 0.1, 0.15], segments=5, cap_rings=1)
    for s, lid in ((-1, 0.37), (1, 0.28)):
        h = tuple(v + 0.05 for v in hh)
        eye(head, "Olho", C(186, 236, 96), INK, hc, h, (s * 0.44, 0.12, -1), 0.21, (s * 0.1 - 0.25, -0.12, -1), height=0.1, pupil_r=0.52, tall=1.5, segments=10)
        base, _ = on_ball(hc, h, (s * 0.44, lid, -1), 0.0)  # a pálpebra caída: ele está muito satisfeito
        head.sphere("Mascara", mask, 1.0, pos=base, scale=(0.25, 0.13, 0.17), rot=(0, 0, s * 8), segments=6, rings=3)
    cheeks = []
    for s in (-1, 1):
        c, h = (s * 0.2, -0.3, -0.62), (0.31, 0.22, 0.2)
        head.sphere("Focinho", cream, 1.0, pos=c, scale=h, segments=8, rings=4)
        cheeks.append((c, h))
    head.dome("Orelha", pink, 0.12, 0.1, pos=(0, -0.17, -0.78), rot=(-100, 0, 0), scale=(1.25, 1, 0.8), segments=7, rings=2)
    mouth = [(x, y, front_z(cheeks, x, y, 0.01)) for x, y in ((-0.3, -0.27), (-0.15, -0.37), (0.0, -0.3), (0.15, -0.37), (0.34, -0.22))]
    head.add("Olho", INK, lp.shape_tube, points=mouth, radius=0.03, segments=4, cap_rings=1)
    for x0, x1, top in ((-0.22, -0.3, 0.86), (0.0, 0.0, 1.0), (0.22, 0.3, 0.86)):
        pts = [on_ball(hc, hh, d, -0.015)[0] for d in ((x0, 0.62, -0.8), ((x0 + x1) / 2, (0.62 + top) / 2, -0.55), (x1, top, -0.25))]
        head.add("Listra", stripe, lp.shape_tube, points=pts, radius=[0.04, 0.07, 0.05], segments=4, cap_rings=1)
    # o rabo pendurado na quina do aparelho
    m.spin("Rabo", (2.55, 0.42, -0.5), (0, 0, 1))
    tail = smooth([(2.15, 0.66, 0.1), (2.62, 0.56, -0.42), (2.94, 0.12, -1.0), (2.96, -0.6, -1.36), (2.74, -1.3, -1.42), (2.86, -1.95, -1.42), (3.3, -2.2, -1.42)])
    m.tube("Rabo", fur, tail, [0.24 - 0.06 * i / (len(tail) - 1) for i in range(len(tail))], segments=6, cap_rings=1)
    m.sphere("Rabo", cream, 0.23, pos=(3.42, -2.2, -1.42), segments=7, rings=4)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- a placa de piso molhado
def placa_molhado():
    m = lp.Model("PlacaMolhado", limit=SIGN_TRIS, view=(0.7, 0.35, -1.2), sharp=lp.ORGANIC_ANGLE)
    yellow, edge, ink, blue = C(255, 204, 52), C(214, 144, 24), C(44, 36, 74), C(70, 190, 236)
    w, h, lean = 1.12, 3.3, 15.0
    outline = lp.rounded_outline([(-w, 0), (w, 0), (w * 0.86, h), (-w * 0.86, h)], [0.16, 0.16, 0.34, 0.34], steps=2)
    foot = h * math.sin(math.radians(lean)) + 0.05
    for turn in (0, 180):  # as duas folhas, encostadas no alto
        face = Matrix.Rotation(math.radians(turn), 4, "Y") @ lp.place((0, 0, -foot), (lean, 0, 0)) @ k.FRENTE  # (u, v, w) na folha
        m.add("Placa", yellow, lp.shape_slab, face, outline=outline, depth=0.16, plane="XY", bevel=0.05, segments=1)
        front = face @ lp.place((0, 0, 0.08))

        def flat(color, pts, out=0.035, label="Desenho"):
            k.junta(m, label, color, k.shape_placa, front, contorno=k.ccw(pts), fundo=out, costas=False)

        def line(color, pts, wide, out=0.05):
            k.junta(m, "Desenho", color, k.shape_traco, front, pts=pts, fechado=False, larg=wide, fundo=out, plano=True, ponta=3)

        # o policial de pernas para o ar: a poça, o corpo caindo para trás, os braços abertos e o quepe voando
        flat(blue, k.arco(0.06, 0.56, 0.72, 0, 360, 12, 0.19), 0.05)
        line(ink, [(-0.26, 1.86), (0.0, 1.22)], 0.44)
        line(ink, [(-0.02, 1.2), (0.44, 1.4), (0.74, 1.86)], 0.25, 0.056)
        line(ink, [(-0.02, 1.16), (0.46, 1.02), (0.82, 1.2)], 0.25, 0.062)
        line(ink, [(-0.3, 1.86), (-0.72, 1.56), (-0.78, 1.16)], 0.18, 0.056)
        line(ink, [(-0.22, 1.88), (0.22, 1.98), (0.42, 2.36)], 0.18, 0.062)
        flat(ink, k.arco(-0.42, 2.26, 0.25, 0, 360, 10), 0.05)
        flat(ink, [(-0.74, 2.58), (-0.2, 2.76), (-0.14, 3.0), (-0.36, 3.08), (-0.62, 3.0), (-0.66, 2.8), (-0.86, 2.7)], 0.05)
    m.capsule("Alca", edge, 1.1, 0.13, pos=(0, h * math.cos(math.radians(lean)) - 0.02, 0), rot=(0, 0, 90), segments=8, rings=1)
    m.pivot()
    return m


def build():
    return [beco_arcade(), gato_bandido(), placa_molhado()]


if __name__ == "__main__":
    lp.run(build)
