"""Barcos e píer da Praia (fase 3, Task 12), no lugar dos barquinhos e do píer em blocos do props.py e do world.py. Barcos de
desenho animado, redondos e coloridos, com as medidas de avenida/builder/boats.py (o casco W x quilha..convés x popa..proa
é a Hitbox), a Pivot no NÍVEL DA ÁGUA (y = 0) e a proa para +Z (como o props.boat em blocos):
  Lancha: lancha branca com faixa vermelha, para-brisa, dois bancos, volante, motor de popa e bandeirinha
  Veleiro: veleiro com a vela grande listrada de arco-íris, a bujarrona branca, cabine com escotilhas e bandeira no mastro
  BarcoPesca: barco de pesca vermelho com casa do leme, boia salva-vidas, mastro com lampião, rede com boias e um caixote
    de peixes
  Caiaque: caiaque laranja com o assento, os elásticos na frente e o remo de duas pás deitado em cima
  BoiaPato: a boia de pato gigante (amarela, bico laranja, olhos grandes, bochechas e asinhas), a cara de jogo de criança
  Pier: píer de madeira de 4 x 24 (tábuas de dois tons em cima de duas vigas), com estacas que descem até o fundo do mar,
    duas estacas altas na ponta do mar com as cordas descendo até os barcos amarrados, lampião e boia salva-vidas; a Pivot
    no chão da areia, no meio do tabuado, e o mar no +Z

O casco é feito de seções (meia superelipse do bordo até a quilha, espelhada) da popa para a proa: a proa afina e o fundo
sobe; a frisa (Faixa) é um tubo que dá a volta no costado pela proa, e a borda (Borda) é um tubo em volta do convés.
A âncora repinta o casco (Color_Casco: a cor do casco em blocos); cada rótulo repintado tem uma cor só (uma peça)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402,I001
from mathutils import Vector  # noqa: E402

import boats  # noqa: E402

TRIS = 2500
VIEW = (1.0, 0.62, 1.15)  # de lado, um pouco da frente e de cima
SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: casco, boias e o pato redondos com poucos triângulos

WOOD = lp.rgb(204, 150, 96)  # convés
WOOD_DARK = lp.rgb(150, 100, 62)
GLASS = lp.rgb(150, 214, 245)
CHROME = lp.rgb(214, 220, 230)
DARK = lp.rgb(54, 56, 66)
WHITE = lp.rgb(250, 250, 250)
RED = lp.rgb(232, 56, 60)
YELLOW = lp.rgb(255, 204, 40)
ROPE = lp.rgb(232, 212, 160)
METAL = dict(material="Metal")
NEON = dict(material="Neon")


# ---------------------------------------------------------------------------
# casco
# ---------------------------------------------------------------------------

def sections(name, bow_len, rise, stern_len=0.0, stern_rise=0.0, sheer_rise=0.0, tip=0.14, n_end=6, n_body=2,
             deck_drop=0.06):
    """Seções (z, meia largura, fundo, borda) do casco de boats.BOATS[name] da popa para a proa: corpo reto, proa (e popa,
    com stern_len) em elipse até `tip` de meia largura, o fundo subindo `rise` (e `stern_rise`) e a borda `sheer_rise` na
    proa. A borda fica deck_drop abaixo do convés (a tampa de madeira fica por cima)."""
    W, z0, z1, keel, deck = boats.BOATS[name]["hull"]
    b0, s0 = W / 2, deck - deck_drop
    zb, zs = z1 - bow_len, z0 + stern_len

    def at(z):
        b, d, s = b0, keel, s0
        if z > zb:
            u = min(1.0, (z - zb) / bow_len)
            b = max(tip, b0 * math.sqrt(max(0.0, 1 - u ** 2.2)))
            d = keel + rise * u ** 1.8
            s = s0 + sheer_rise * u ** 2
        elif z < zs:
            u = min(1.0, (zs - z) / stern_len)
            b = max(tip, b0 * math.sqrt(max(0.0, 1 - u ** 2.2)))
            d = keel + stern_rise * u ** 1.8
        return (z, b, d, s)

    zs_list = [zs - stern_len * math.sin(math.pi / 2 * k / n_end) for k in range(n_end, 0, -1)] if stern_len > 0 else []
    zs_list += [zs + (zb - zs) * k / (n_body + 1) for k in range(0, n_body + 2)]
    zs_list += [zb + bow_len * math.sin(math.pi / 2 * k / n_end) for k in range(1, n_end + 1)]
    return [at(z) for z in zs_list]


def profile(b, d, s, n=6, power=2.4):
    """Meia seção do bordo (x = b, y = s) à quilha (x = 0, y = d) em n + 1 pontos, espelhada: 2n + 1 pontos (x, y)."""
    half = []
    for k in range(n + 1):
        t = (math.pi / 2) * k / n
        half.append((b * max(0.0, math.cos(t)) ** (2 / power), s - (s - d) * math.sin(t) ** (2 / power)))
    return half + [(-x, y) for x, y in reversed(half[:-1])]


def shape_hull(bm, secs, n=6, power=2.4):
    """Casco fechado pelas seções (z, b, d, s): costado e fundo, o topo plano entre as bordas, o espelho de popa e a roda
    de proa (as duas pontas planas)."""
    rings = [[bm.verts.new((x, y, z)) for x, y in profile(b, d, s, n, power)] for z, b, d, s in secs]
    m = 2 * n + 1
    for a, c in zip(rings, rings[1:]):
        for j in range(m - 1):
            bm.faces.new((a[j], a[j + 1], c[j + 1], c[j]))
        bm.faces.new((a[m - 1], a[0], c[0], c[m - 1]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])


def side_line(secs, drop, out=0.03, power=2.4):
    """A linha no costado `drop` abaixo da borda em cada seção (no máximo 70% do caminho até a quilha), da popa direita,
    pela proa, até a popa esquerda (para a frisa)."""
    right = []
    for z, b, d, s in secs:
        h = min(0.7, drop / (s - d))
        t = math.asin(h ** (power / 2))
        right.append((b * math.cos(t) ** (2 / power) + out, s - (s - d) * h, z))
    tip = right[-1]
    return right[:-1] + [(0.0, tip[1], tip[2] + out)] + [(-x, y, z) for x, y, z in reversed(right[:-1])]


def deck_outline(secs, inset=0.0):
    """Contorno (x, z) do convés na altura da borda: o bordo direito da popa à proa e o esquerdo de volta."""
    right = [(max(0.02, b - inset), z) for z, b, d, s in secs]
    return right + [(-x, z) for x, z in reversed(right)]


def hull(m, name, secs, casco, faixa=None, borda=WHITE, deck=WOOD, rail=0.12, rail_drop=0.42, rim=0.13):
    """Casco (Casco), convés de madeira (Conves) por cima (deck=None: o topo do casco é o convés), borda (Borda) em volta do
    convés e frisa (Faixa) no costado."""
    m.add("Casco", casco, shape_hull, None, secs=secs)
    s = max(sec[3] for sec in secs)
    top = boats.BOATS[name]["hull"][4]
    if deck is not None:
        outline = deck_outline(secs, inset=0.12)
        m.prism("Conves", deck, outline, top - s + 0.04, pos=(0, (top + s - 0.04) / 2, 0))
    m.loop("Borda", borda, [(x, s, z) for x, z in deck_outline(secs)], rim, normal=(0, 1, 0), segments=6)
    if faixa is not None:
        m.sweep("Faixa", faixa, side_line(secs, rail_drop), rail, segments=6)


# ---------------------------------------------------------------------------
# bolas e bolotas com as faces para fora
# ---------------------------------------------------------------------------

def signed_volume(bm):
    """Volume com sinal de uma malha fechada: positivo com as faces para fora."""
    vol = 0.0
    for f in bm.faces:
        vs = [v.co for v in f.verts]
        for k in range(1, len(vs) - 1):
            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
    return vol


def outward(builder):
    """A forma de `builder` com as faces para fora: o shape_sphere e o shape_blob do lowpoly trocam y e z (um espelho, que
    vira as faces) e o recalc_face_normals do Model.add nem sempre desvira (uma bola achatada, por exemplo). O Roblox não
    desenha o verso: uma bola virada aparece oca."""
    def build(bm, **kw):
        builder(bm, **kw)
        if signed_volume(bm) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return build


def sphere(m, label, color, radius, pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), segments=12, rings=8, material=""):
    m.add(label, color, outward(lp.shape_sphere), lp.place(pos, rot), material, radius=radius, segments=segments, rings=rings,
          scale=scale)


def blob(m, label, color, radius, pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), subdivisions=2, lumps=0.0, seed=0, material=""):
    m.add(label, color, outward(lp.shape_blob), None, material, radius=radius, subdivisions=subdivisions, scale=scale,
          lumps=lumps, seed=seed, where=lp.place(pos, rot))


# ---------------------------------------------------------------------------
# peças
# ---------------------------------------------------------------------------

def flag(m, label, color, base, height, size=(1.1, 0.7), pole=CHROME):
    """Mastro fino com uma bandeirinha triangular apontando para -Z (para trás)."""
    x, y, z = base
    m.cylinder("Haste", pole, height, 0.05, pos=(x, y + height / 2, z), segments=6, **METAL)
    w, h = size
    m.prism(label, color, [(0.0, 0.0), (-w, -h / 2), (0.0, -h)], 0.06, pos=(x, y + height - 0.05, z), plane="ZY")


def life_ring(m, pos, rot, radius=0.5, tube=0.15, color=RED, band=WHITE):
    """Boia salva-vidas: anel vermelho com 4 faixas brancas."""
    m.torus("Boia", color, radius, tube, pos=pos, rot=rot, segments=12, tube_segments=6)
    M = lp.place(pos, rot)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c = M @ Vector((radius * math.cos(a), 0, radius * math.sin(a)))
        d = (M.to_3x3() @ Vector((-math.sin(a), 0, math.cos(a)))).normalized()
        p0, p1 = c - d * 0.1, c + d * 0.1
        m.sweep("BoiaFaixa", band, [tuple(p0), tuple(p1)], tube + 0.025, segments=6)


def windshield(m, line, deck, height=1.0, tilt=25.0, glass=GLASS, frame=CHROME):
    """Para-brisa: um vidro por trecho da linha de baixo `line` [(x, z), ...] (vista de cima), inclinado `tilt` graus para
    trás, e a moldura (Moldura) em cima, pelas pontas de cima dos vidros."""
    top = []
    for (xa, za), (xb, zb) in zip(line, line[1:]):
        w = math.hypot(xb - xa, zb - za)
        yaw = math.degrees(math.atan2(-(zb - za), xb - xa))  # o X local do vidro ao longo do trecho
        r = math.radians(yaw)
        back = Vector((-math.sin(r), 0, -math.cos(r)))  # o -Z local do vidro (para trás)
        up = Vector((0, math.cos(math.radians(tilt)), 0)) + back * math.sin(math.radians(tilt))
        mid = Vector(((xa + xb) / 2, deck, (za + zb) / 2)) + up * (height / 2)
        m.box("Parabrisa", glass, (w + 0.04, height, 0.07), pos=tuple(mid), rot=(-tilt, yaw, 0), bevel=0.03)
        for x, z in ((xa, za), (xb, zb)):
            p = tuple(Vector((x, deck, z)) + up * height)
            if not top or (Vector(top[-1]) - Vector(p)).length > 0.2:
                top.append(p)
    m.sweep("Moldura", frame, top, 0.06, segments=6)


def seat(m, color, pos, w=1.1, d=1.0, back=0.9, frame=lp.rgb(240, 242, 246)):
    """Banco estofado com encosto (o encosto para -Z)."""
    x, y, z = pos
    m.box("Banco", frame, (w + 0.1, 0.3, d + 0.1), pos=(x, y + 0.15, z), bevel=0.08)
    m.box("Almofada", color, (w, 0.28, d), pos=(x, y + 0.43, z), bevel=0.12, segments=2)
    m.box("Almofada", color, (w, back, 0.28), pos=(x, y + 0.5 + back / 2, z - d / 2 + 0.1), rot=(-12, 0, 0), bevel=0.12,
          segments=2)


def shape_sail(bm, tack, head, clew, bulge=0.3, thick=0.06, s0=0.0, s1=1.0, cols=5, rows=1):
    """Vela (ou uma faixa dela, de s0 a s1): o triângulo tack (amura), head (topo), clew (escota) no plano x = 0, pontos
    (z, y); a faixa s vai do pé (tack-clew, s = 0) até o topo (s = 1). Barriga de `bulge` em x no meio, menor no alto.
    Placa fina fechada (frente, verso e as quatro bordas)."""
    tack, head, clew = Vector((0, tack[1], tack[0])), Vector((0, head[1], head[0])), Vector((0, clew[1], clew[0]))
    s1 = min(s1, 0.97)  # o topo não vira um ponto (faces sem área)
    grid = []
    for k in range(rows + 1):
        sk = s0 + (s1 - s0) * k / rows
        luff, leech = tack.lerp(head, sk), clew.lerp(head, sk)
        row = []
        for j in range(cols + 1):
            u = j / cols
            p = luff.lerp(leech, u)
            x = bulge * math.sin(math.pi * u) * (1 - 0.7 * sk)
            row.append((bm.verts.new((x + thick / 2, p.y, p.z)), bm.verts.new((x - thick / 2, p.y, p.z))))
        grid.append(row)
    for k in range(rows):
        for j in range(cols):
            a, b, c, d = grid[k][j], grid[k][j + 1], grid[k + 1][j + 1], grid[k + 1][j]
            bm.faces.new((a[0], b[0], c[0], d[0]))
            bm.faces.new((d[1], c[1], b[1], a[1]))
    edge = [grid[0][j] for j in range(cols + 1)] + [grid[k][cols] for k in range(1, rows + 1)]
    edge += [grid[rows][j] for j in range(cols - 1, -1, -1)] + [grid[k][0] for k in range(rows - 1, 0, -1)]
    for a, b in zip(edge, edge[1:] + edge[:1]):
        bm.faces.new((a[0], a[1], b[1], b[0]))


def rope(m, label, color, p0, p1, sag=0.0, radius=0.05, n=1, segments=4):
    """Cabo (corda, estai) de p0 a p1, caindo `sag` no meio (n trechos)."""
    a, b = Vector(p0), Vector(p1)
    pts = [tuple(a.lerp(b, k / n) - Vector((0, sag * 4 * (k / n) * (1 - k / n), 0))) for k in range(n + 1)]
    m.sweep(label, color, pts, radius, segments=segments)


def porthole(m, pos, axis, r=0.22, glass=lp.rgb(46, 70, 120), rim=CHROME):
    """Escotilha redonda no lado de normal `axis` ("X" ou "Z"): vidro escuro e aro cromado."""
    m.cylinder("Escotilha", glass, 0.1, r, pos=pos, axis=axis, segments=8)
    rot = (0, 0, 90) if axis == "X" else (90, 0, 0)
    m.torus("Aro", rim, r, 0.05, pos=pos, rot=rot, segments=8, tube_segments=4, **METAL)


# ---------------------------------------------------------------------------
# os modelos
# ---------------------------------------------------------------------------

def lancha():
    m = lp.Model("Lancha", limit=TRIS, view=VIEW, sharp=SHARP)
    W, z0, z1, keel, deck = boats.BOATS["Lancha"]["hull"]
    secs = sections("Lancha", bow_len=4.6, rise=0.95, sheer_rise=0.25)
    hull(m, "Lancha", secs, WHITE, faixa=RED, borda=lp.rgb(40, 60, 120))
    # para-brisa: três vidros inclinados para trás em volta do painel, com a moldura cromada em cima
    windshield(m, [(-1.75, 0.55), (-0.85, 1.2), (0.85, 1.2), (1.75, 0.55)], deck, height=1.0, tilt=25)
    # painel e volante (à direita), dois bancos e o banco de trás
    m.box("Painel", lp.rgb(236, 236, 240), (3.0, 0.55, 0.7), pos=(0, deck + 0.27, 0.45), bevel=0.15, segments=1)
    m.torus("Volante", lp.rgb(34, 34, 40), 0.3, 0.06, pos=(0.85, deck + 0.85, 0.12), rot=(60, 0, 0), segments=10, tube_segments=4)
    m.cylinder("Volante", lp.rgb(34, 34, 40), 0.35, 0.05, pos=(0.85, deck + 0.68, 0.22), rot=(60, 0, 0), segments=6)
    for x in (-0.85, 0.85):
        seat(m, lp.rgb(46, 120, 220), (x, deck, -0.9))
    m.box("Almofada", lp.rgb(46, 120, 220), (3.3, 0.45, 1.1), pos=(0, deck + 0.25, -3.6), bevel=0.15, segments=2)
    m.box("Almofada", lp.rgb(46, 120, 220), (3.3, 0.8, 0.3), pos=(0, deck + 0.75, -4.25), rot=(-10, 0, 0), bevel=0.12, segments=2)
    # motor de popa: suporte, corpo arredondado com tampa, perna e hélice embaixo d'água
    zm = z0 - 0.55
    m.box("Motor", DARK, (0.9, 1.1, 1.0), pos=(0, deck + 0.15, zm), bevel=0.3, segments=2)
    m.box("MotorTampa", RED, (0.95, 0.35, 1.05), pos=(0, deck + 0.75, zm), bevel=0.16, segments=2)
    m.box("Motor", DARK, (0.32, 1.5, 0.45), pos=(0, deck - 1.1, zm), bevel=0.1)
    m.cylinder("Motor", DARK, 0.5, 0.2, pos=(0, keel - 0.35, zm - 0.05), axis="Z", segments=8)
    for k in range(3):
        m.box("Helice", CHROME, (0.12, 0.55, 0.05), pos=(0, keel - 0.35, zm - 0.32), rot=(0, 0, 120 * k), **METAL)
    # grade cromada da proa e bandeirinha na popa
    for sx in (-1, 1):
        pts = [(sx * 1.2, deck + 0.45, 2.6), (sx * 1.0, deck + 0.5, 4.2), (sx * 0.4, deck + 0.5, 5.4)]
        m.sweep("Grade", CHROME, pts, 0.05, segments=6, **METAL)
        for x, y, z in pts[:2]:
            m.cylinder("Grade", CHROME, 0.45, 0.04, pos=(x, deck + 0.22, z), segments=6, **METAL)
    m.sweep("Grade", CHROME, [(-0.4, deck + 0.5, 5.4), (0.4, deck + 0.5, 5.4)], 0.05, segments=6, **METAL)
    flag(m, "Bandeira", YELLOW, (1.4, deck, z0 + 0.35), 2.2)
    m.pivot()
    return m


def veleiro():
    m = lp.Model("Veleiro", limit=TRIS, view=(1.0, 0.45, 0.9), sharp=SHARP)
    W, z0, z1, keel, deck = boats.BOATS["Veleiro"]["hull"]
    secs = sections("Veleiro", bow_len=4.8, rise=0.95, sheer_rise=0.3)
    hull(m, "Veleiro", secs, lp.rgb(40, 110, 205), faixa=lp.rgb(250, 250, 250), borda=lp.rgb(255, 196, 40))
    # cabine baixa com escotilhas; o mastro sai do teto dela
    cab = lp.rgb(246, 240, 226)
    m.slab("Cabine", cab, lp.rounded_outline([(-2.0, deck - 0.05), (1.9, deck - 0.05), (1.5, deck + 0.85), (-1.9, deck + 0.85)],
                                             [0, 0, 0.35, 0.3], steps=2), 2.4, bevel=0.12)
    for sx in (-1, 1):
        for z in (-1.1, 0.25):
            porthole(m, (sx * 1.2, deck + 0.42, z), "X")
    zm = 1.0  # o mastro
    ytop = deck + 11.2
    mast = lp.rgb(240, 240, 246)
    m.cylinder("Mastro", mast, ytop - deck - 0.7, 0.13, radius2=0.09, pos=(0, (ytop + deck + 0.7) / 2, zm), segments=8)
    yb = deck + 2.3  # a retranca (o pau da vela, na altura da cabeça)
    boom = lp.rgb(176, 122, 70)
    m.cylinder("Retranca", boom, 5.4, 0.11, pos=(0, yb, zm - 2.75), axis="Z", segments=8)
    # a vela grande em faixas de arco-íris (de baixo para cima) e a bujarrona branca até a proa
    rainbow = [lp.rgb(240, 60, 70), lp.rgb(255, 150, 40), lp.rgb(255, 222, 60), lp.rgb(90, 204, 96), lp.rgb(60, 150, 240),
               lp.rgb(164, 96, 232)]
    tack, head, clew = (zm - 0.16, yb + 0.12), (zm - 0.16, ytop - 0.4), (zm - 5.3, yb + 0.12)
    for k, color in enumerate(rainbow):
        m.add("Vela", color, shape_sail, None, tack=tack, head=head, clew=clew, s0=k / 6, s1=(k + 1) / 6, bulge=0.45)
    m.add("Bujarrona", lp.rgb(255, 255, 255), shape_sail, None, tack=(z1 - 0.5, deck + 0.75), head=(zm + 0.14, ytop - 2.2),
          clew=(zm + 0.55, deck + 1.35), bulge=-0.35, rows=2, cols=4)
    # estais (para a popa e para os lados) e a bandeira no alto
    line = lp.rgb(70, 70, 80)
    rope(m, "Estai", line, (0, ytop - 0.3, zm), (0, deck + 0.2, z0 + 0.25), radius=0.035)
    for sx in (-1, 1):
        rope(m, "Estai", line, (0, ytop - 1.8, zm), (sx * (W / 2 - 0.15), deck + 0.1, zm - 0.3), radius=0.035)
    m.prism("Bandeira", lp.rgb(232, 50, 60), [(0.0, 0.0), (-1.2, -0.35), (0.0, -0.7)], 0.06, pos=(0, ytop + 0.1, zm - 0.08),
            plane="ZY")
    m.cylinder("Mastro", mast, 0.5, 0.05, pos=(0, ytop - 0.1, zm), segments=6)
    # cana do leme e o leme na popa
    m.cylinder("Leme", boom, 1.8, 0.07, pos=(0, deck + 0.55, z0 + 1.0), rot=(80, 0, 0), segments=6)
    m.box("Leme", boom, (0.16, 1.6, 0.8), pos=(0, deck - 0.9, z0 - 0.3), bevel=0.06)
    m.pivot()
    return m


def barco_pesca():
    m = lp.Model("BarcoPesca", limit=TRIS, view=VIEW, sharp=SHARP)
    W, z0, z1, keel, deck = boats.BOATS["BarcoPesca"]["hull"]
    secs = sections("BarcoPesca", bow_len=4.4, rise=1.0, sheer_rise=0.7)
    hull(m, "BarcoPesca", secs, lp.rgb(214, 58, 48), faixa=lp.rgb(248, 248, 244), borda=lp.rgb(34, 52, 92), rail_drop=0.5,
         rail=0.14)
    # casa do leme: paredes brancas de cantos redondos, janelas, teto azul que passa da parede
    zc, depth, hgt = -1.3, 3.4, 2.4
    wall = lp.rgb(246, 246, 242)
    m.slab("Cabine", wall, lp.rounded_outline([(zc - depth / 2, deck - 0.05), (zc + depth / 2, deck - 0.05),
                                              (zc + depth / 2 - 0.25, deck + hgt), (zc - depth / 2, deck + hgt)],
                                             [0, 0, 0.25, 0.25], steps=2), 3.0, bevel=0.12)
    roof = lp.rgb(46, 120, 205)
    m.box("Teto", roof, (3.5, 0.3, depth + 0.7), pos=(0, deck + hgt + 0.12, zc + 0.05), bevel=0.13, segments=2)
    win = lp.rgb(130, 200, 240)
    for dx in (-0.8, 0.8):  # janelas da frente (a parede da frente é inclinada)
        m.box("Janela", win, (1.1, 0.85, 0.08), pos=(dx, deck + 1.55, zc + depth / 2 - 0.13), rot=(-6, 0, 0), bevel=0.05)
    for sx in (-1, 1):
        m.box("Janela", win, (0.08, 0.8, 1.7), pos=(sx * 1.52, deck + 1.55, zc + 0.2), bevel=0.05)
    m.box("Porta", lp.rgb(34, 52, 92), (1.0, 1.75, 0.08), pos=(0.5, deck + 0.9, zc - depth / 2 - 0.02), bevel=0.04)
    # chaminé preta com a faixa vermelha atrás da casa do leme
    m.cylinder("Chamine", lp.rgb(40, 40, 46), 1.3, 0.22, pos=(0.95, deck + hgt + 0.75, zc - 0.95), segments=8)
    m.cylinder("ChamineFaixa", lp.rgb(232, 64, 52), 0.3, 0.235, pos=(0.95, deck + hgt + 1.05, zc - 0.95), segments=8)
    # buzina e antena no teto, boia salva-vidas na parede do lado
    m.cylinder("Antena", lp.rgb(60, 60, 70), 1.6, 0.04, pos=(-1.1, deck + hgt + 1.05, zc - 0.9), segments=6)
    sphere(m, "Antena", lp.rgb(60, 60, 70), 0.1, pos=(-1.1, deck + hgt + 1.85, zc - 0.9), segments=6, rings=4)
    life_ring(m, (-1.66, deck + 1.0, zc - 0.5), (0, 0, 90), radius=0.42, tube=0.13)
    # mastro na proa com a verga e o lampião
    zm = 2.6
    mast = lp.rgb(255, 204, 40)
    m.cylinder("Mastro", mast, 5.6, 0.12, pos=(0, deck + 2.8, zm), segments=8)
    m.cylinder("Mastro", mast, 2.4, 0.07, pos=(0, deck + 4.4, zm), axis="X", segments=6)
    sphere(m, "Lampiao", lp.rgb(255, 226, 140), 0.22, pos=(0, deck + 5.75, zm), segments=8, rings=5, **NEON)
    rope(m, "Estai", lp.rgb(70, 70, 80), (0, deck + 5.5, zm), (0, deck + 0.75, z1 - 0.3), radius=0.035)
    # a rede amontoada na popa com as boias laranja, duas varas de pescar e o caixote de peixes
    net = lp.rgb(40, 120, 122)
    blob(m, "Rede", net, 1.0, pos=(-0.55, deck + 0.3, z0 + 1.35), scale=(1.25, 0.55, 0.9), lumps=0.22, seed=3, subdivisions=2)
    for k, (x, y, z) in enumerate(((-1.2, 0.72, -4.6), (-0.3, 0.82, -4.1), (0.15, 0.62, -4.75), (-0.8, 0.85, -3.75))):
        sphere(m, "Flutuador", lp.rgb(255, 128, 30), 0.2, pos=(x, deck + y, z), segments=8, rings=5)
    crate = lp.rgb(196, 140, 82)
    m.box("Caixote", crate, (1.2, 0.55, 0.9), pos=(1.15, deck + 0.28, z0 + 1.2), rot=(0, 8, 0), bevel=0.06)
    fish = lp.rgb(150, 190, 220)
    for k, (dx, dz, turn) in enumerate(((-0.25, 0.05, 20), (0.25, -0.1, -25), (0.0, 0.2, 80))):
        p = Vector((1.15 + dx, deck + 0.62 + 0.04 * k, z0 + 1.2 + dz))
        blob(m, "Peixe", fish, 0.18, pos=tuple(p), rot=(0, turn, 0), scale=(1.0, 0.7, 2.2), subdivisions=1, seed=k)
        r = math.radians(turn)
        tail = p + Vector((-math.sin(r), 0, -math.cos(r))) * 0.42
        m.prism("Peixe", fish, [(0.0, 0.0), (-0.22, 0.17), (-0.22, -0.17)], 0.05, pos=tuple(tail), rot=(0, turn, 0), plane="ZY")
    rod = lp.rgb(60, 60, 70)
    for sx in (-1, 1):
        base = Vector((sx * 1.85, deck + 0.2, z0 + 0.5))
        tip = base + Vector((sx * 0.9, 2.7, -0.9))
        m.sweep("Vara", rod, [tuple(base), tuple(tip)], [0.06, 0.03], segments=6)
        rope(m, "Linha", lp.rgb(236, 236, 236), tuple(tip), (tip.x + sx * 0.15, -0.05, tip.z - 0.3), radius=0.02)
    m.pivot()
    return m


def caiaque():
    m = lp.Model("Caiaque", limit=TRIS, view=(1.0, 0.8, 1.0), sharp=SHARP)
    W, z0, z1, keel, deck = boats.BOATS["Caiaque"]["hull"]
    secs = sections("Caiaque", bow_len=2.7, rise=0.35, stern_len=2.4, stern_rise=0.3, sheer_rise=0.12, tip=0.1, n_end=5,
                    n_body=1, deck_drop=0.0)
    hull(m, "Caiaque", secs, lp.rgb(255, 140, 30), faixa=lp.rgb(255, 230, 90), borda=lp.rgb(40, 40, 46), deck=None, rail=0.07,
         rail_drop=0.2, rim=0.06)
    # boca do cockpit (aro preto oval) com o assento dentro, atrás do meio
    zc = -0.5
    pts = [(0.52 * math.cos(2 * math.pi * k / 12), deck + 0.06, zc + 0.95 * math.sin(2 * math.pi * k / 12)) for k in range(12)]
    m.loop("Aro", lp.rgb(30, 30, 34), pts, 0.08, normal=(0, 1, 0), segments=6)
    m.prism("Assento", lp.rgb(70, 72, 84), lp.rounded_outline([(-0.46, zc - 0.85), (0.46, zc - 0.85), (0.46, zc + 0.85),
                                                                (-0.46, zc + 0.85)], 0.42, steps=2), 0.06,
            pos=(0, deck + 0.03, 0))
    m.box("Assento", lp.rgb(70, 72, 84), (0.75, 0.45, 0.12), pos=(0, deck + 0.28, zc - 0.62), rot=(-14, 0, 0), bevel=0.05)
    # elásticos em X na frente
    cord = lp.rgb(28, 28, 32)
    for a, b in (((-0.42, 1.0), (0.32, 2.2)), ((0.42, 1.0), (-0.32, 2.2))):
        rope(m, "Elastico", cord, (a[0], deck + 0.07, a[1]), (b[0], deck + 0.08, b[1]), radius=0.03)
    # o remo de duas pás deitado em cima, meio de lado
    turn = math.radians(18)
    axis = Vector((math.sin(turn), 0, math.cos(turn)))
    c = Vector((0.05, deck + 0.18, zc + 0.2))
    m.sweep("Remo", lp.rgb(40, 40, 48), [tuple(c - axis * 1.9), tuple(c + axis * 1.9)], 0.045, segments=6)
    for k in (-1, 1):
        p = c + axis * (k * 2.15)
        m.slab("Pa", lp.rgb(255, 214, 40), lp.rounded_outline([(-0.5, -0.17), (0.5, -0.2), (0.5, 0.2), (-0.5, 0.17)], 0.16, steps=2),
               0.06, pos=tuple(p), rot=(90, math.degrees(turn), 90 + 25 * k), plane="ZY", bevel=0.02, segments=1)
    m.pivot()
    return m


def boia_pato():
    m = lp.Model("BoiaPato", limit=TRIS, view=(1.0, 0.55, 1.1), sharp=SHARP)
    W, z0, z1, keel, deck = boats.BOATS["BoiaPato"]["hull"]
    yellow = lp.rgb(255, 210, 40)
    # o corpo: uma bolota larga embaixo (boiando: a base na água), o peito para a frente e o rabo arrebitado atrás
    cz = (z0 + z1) / 2
    blob(m, "Corpo", yellow, 1.0, pos=(0, (keel + deck) / 2 + 0.05, cz), scale=(W / 2, (deck - keel) / 2 + 0.1, (z1 - z0) / 2),
           subdivisions=3)
    blob(m, "Corpo", yellow, 1.0, pos=(0, deck - 0.05, z0 + 0.85), rot=(-50, 0, 0), scale=(0.8, 0.45, 0.95), subdivisions=2)
    # pescoço e cabeça na frente, de frente para +Z
    hy, hz = deck + 1.75, z1 - 0.95
    blob(m, "Corpo", yellow, 1.0, pos=(0, deck + 0.45, z1 - 1.2), scale=(1.4, 1.2, 1.25), subdivisions=2)
    blob(m, "Corpo", yellow, 1.55, pos=(0, hy, hz), subdivisions=3)
    # bico laranja (de cima e de baixo, entreaberto num sorriso)
    beak = lp.rgb(255, 128, 24)
    blob(m, "Bico", beak, 1.0, pos=(0, hy - 0.2, hz + 1.55), rot=(-6, 0, 0), scale=(0.75, 0.28, 0.7), subdivisions=2)
    blob(m, "Bico", beak, 1.0, pos=(0, hy - 0.52, hz + 1.38), rot=(8, 0, 0), scale=(0.6, 0.2, 0.55), subdivisions=2)
    # olhões: branco, pupila preta para a frente e o brilho
    for sx in (-1, 1):
        e = Vector((sx * 0.62, hy + 0.5, hz + 1.22))
        sphere(m, "Olho", lp.rgb(255, 255, 255), 0.42, pos=tuple(e), scale=(1.0, 1.15, 0.7), segments=10, rings=6)
        sphere(m, "Pupila", lp.rgb(24, 24, 30), 0.22, pos=tuple(e + Vector((sx * 0.02, -0.02, 0.27))), scale=(1, 1.15, 0.6),
                 segments=8, rings=5)
        sphere(m, "Brilho", lp.rgb(254, 254, 254), 0.07, pos=tuple(e + Vector((sx * 0.08, 0.1, 0.4))), segments=6, rings=4)
        # bochecha rosa e a asinha do lado do corpo
        sphere(m, "Bochecha", lp.rgb(255, 150, 175), 0.28, pos=(sx * 1.2, hy - 0.35, hz + 0.78), scale=(0.5, 0.75, 0.9),
                 rot=(0, sx * 40, 0), segments=8, rings=5)
        blob(m, "Asa", lp.rgb(246, 186, 26), 1.0, pos=(sx * (W / 2 - 0.3), 0.95, cz - 0.45), rot=(-18, 0, sx * -12),
               scale=(0.36, 0.62, 1.35), subdivisions=2)
    # topete na cabeça e um laço vermelho no pescoço
    blob(m, "Corpo", yellow, 0.35, pos=(0.05, hy + 1.6, hz - 0.15), rot=(-20, 0, 15), scale=(0.6, 1.4, 0.8), subdivisions=1)
    bow = lp.rgb(232, 40, 70)
    for sx in (-1, 1):
        blob(m, "Laco", bow, 0.5, pos=(sx * 0.42, deck + 0.55, z1 + 0.02), rot=(0, 0, sx * 20), scale=(0.9, 0.55, 0.35),
               subdivisions=1)
    sphere(m, "Laco", bow, 0.2, pos=(0, deck + 0.55, z1 + 0.12), segments=8, rings=5)
    m.pivot()
    return m


def pier():
    """Píer de 4 x 24: tábuas de dois tons em cima de duas vigas e das travessas, estacas até o fundo do mar (y -6), duas
    estacas altas na ponta do mar com as cordas descendo até os barcos amarrados, lampião e boia salva-vidas."""
    m = lp.Model("Pier", limit=TRIS, view=(1.0, 0.7, 0.8), sharp=SHARP)
    p = boats.PIER
    W, L, top = p["width"], p["length"], p["top"]
    n = 20
    step = L / n
    tones = (lp.rgb(204, 150, 96), lp.rgb(186, 132, 84))
    for k in range(n):
        z = -L / 2 + step * (k + 0.5)
        m.box("Tabua" if k % 2 == 0 else "Tabua2", tones[k % 2], (W, 0.22, step - 0.1), pos=(0, top - 0.11, z), bevel=0.04)
    beam = lp.rgb(132, 92, 60)
    ybeam = top - 0.22 - 0.2
    for sx in (-1, 1):
        m.box("Viga", beam, (0.35, 0.4, L - 0.1), pos=(sx * 1.5, ybeam, 0), bevel=0.05)
    post = lp.rgb(118, 86, 58)
    zs = [-L / 2 + 1.0, -3.5, 3.5, L / 2 - 0.4]
    for z in zs:
        m.box("Viga", beam, (W + 0.4, 0.35, 0.35), pos=(0, ybeam - 0.375, z), bevel=0.05)
        for sx in (-1, 1):
            tall = z == zs[-1]
            y1 = top + 1.3 if tall else ybeam - 0.2
            m.cylinder("Estaca", post, y1 + 6.0, 0.3, pos=(sx * (W / 2 + 0.12), (y1 - 6.0) / 2, z), segments=8)
            if tall:
                m.cylinder("Estaca", post, 0.15, 0.36, pos=(sx * (W / 2 + 0.12), y1 + 0.02, z), segments=8)
                m.torus("Corda", ROPE, 0.34, 0.07, pos=(sx * (W / 2 + 0.12), top + 0.95, z), segments=10, tube_segments=4)
                # a corda desce até o barco amarrado do lado (a borda dele fica a `gap` do tabuado)
                rope(m, "Corda", ROPE, (sx * (W / 2 + 0.3), top + 0.9, z - 0.1), (sx * (W / 2 + p["gap"] + 0.15), 0.45, z - 2.2),
                     sag=0.2, radius=0.06, n=4, segments=5)
    # lampião num poste branco na ponta do mar e a boia salva-vidas pendurada na estaca
    lamp = lp.rgb(246, 246, 240)
    m.cylinder("Poste", lamp, 3.6, 0.09, pos=(-W / 2 + 0.35, top + 1.8, L / 2 - 1.6), segments=8)
    m.box("Poste", lamp, (0.55, 0.12, 0.55), pos=(-W / 2 + 0.35, top + 3.62, L / 2 - 1.6), bevel=0.04)
    sphere(m, "Lampiao", lp.rgb(255, 222, 150), 0.32, pos=(-W / 2 + 0.35, top + 3.95, L / 2 - 1.6), segments=8, rings=6, **NEON)
    m.box("Poste", lamp, (0.6, 0.12, 0.6), pos=(-W / 2 + 0.35, top + 4.3, L / 2 - 1.6), bevel=0.04)
    life_ring(m, (W / 2 + 0.47, top + 0.35, 3.5), (0, 0, 90), radius=0.45, tube=0.13)
    m.pivot()
    return m


def build():
    return [lancha(), veleiro(), barco_pesca(), caiaque(), boia_pato(), pier()]


if __name__ == "__main__":
    lp.run(build)
