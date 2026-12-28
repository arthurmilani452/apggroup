"""
EsteirasTema3: as esteiras com tema dos níveis 4, 5, 8, 11, 12 e 14 (ver o EsteirasTema.py): o fliperama, o DJ de neon, a tóxica, o samurai, o gelo eterno e
a galáxia. Nenhum bicho, nenhum rosto: o que fala é a silhueta.

Rodar: python3 avenida/art/blender/build_all.py EsteirasTema3"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402
from EsteirasTema import BACK, FRONT, IN, METAL, NEON, OUT, RAIL, SIDES, TOP_IN, Sub, Tema, aim, band, c, capsule_between, curve, disc, flame, rbox, seated, shape_band, soft  # noqa: E402

MID = (BACK + FRONT) / 2  # o meio do arco na corrida
GLASS = dict(material="Glass")


# --------------------------------------------------------------------------------------------------------------------------- as formas daqui


def shape_loft(bm, rings, caps=(True, True), faces=None):
    """A pele que passa por uma fila de contornos iguais (o telhado curvo, a lâmina, o casco): cada contorno é uma lista de pontos. `caps`: as duas pontas
    fecham; `faces`: só estes lados do contorno (para pintar uma faixa de outra cor)."""
    rows = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for k in (range(n) if faces is None else faces):
            j = (k + 1) % n
            bm.faces.new((a[k], a[j], b[j], b[k]))
    if faces is None:
        if caps[0]:
            bm.faces.new(rows[0][::-1])
        if caps[1]:
            bm.faces.new(rows[-1])


def raw(m, label, color, builder, matrix=None, material="", **kw):
    """Uma folha aberta com a frente do lado em que foi desenhada (o fundo do cone, a boca do bocal): o `add` viraria a frente para fora."""
    at, name = lp.Matrix.Identity(4) if matrix is None else matrix, label
    while isinstance(m, Sub):
        at, name, m = m.at @ at, m.label or name, m.m
    tmp = lp.bmesh.new()
    builder(tmp, **kw)
    lp.bmesh.ops.transform(tmp, matrix=at, verts=tmp.verts)
    mesh = lp.bpy.data.meshes.new("tmp")
    tmp.to_mesh(mesh)
    size = max(max(v.co[k] for v in tmp.verts) - min(v.co[k] for v in tmp.verts) for k in range(3))
    m.loose.append((size, sum(len(f.verts) - 2 for f in tmp.faces), name, color, material, mesh))
    tmp.free()


def loft(m, label, color, rings, caps=(True, True), faces=None, **mat):
    m.add(label, color, shape_loft, None, mat.get("material", ""), rings=rings, caps=caps, faces=faces)


def shape_petals(bm, r, n=5, high=0.12, deep=0.0):
    """A flor de cerejeira olhando para +Y: cinco pétalas largas, cada uma com o cortezinho na ponta, e o miolo alto. `deep`: a parede da beirada."""
    top = bm.verts.new((0, high, 0))
    rim = []
    for k in range(n):
        for a, q in ((-0.5, 0.56), (-0.33, 0.95), (-0.12, 1.0), (0.0, 0.86), (0.12, 1.0), (0.33, 0.95)):
            t = 2 * math.pi * (k + a) / n
            rim.append(bm.verts.new((r * q * math.sin(t), high * 0.3, r * q * math.cos(t))))
    for a, b in zip(rim, rim[1:] + rim[:1]):
        bm.faces.new((top, a, b))
    if deep:
        low = [bm.verts.new((v.co.x, v.co.y - deep, v.co.z)) for v in rim]
        for (a, b), (p, q) in zip(zip(rim, rim[1:] + rim[:1]), zip(low, low[1:] + low[:1])):
            bm.faces.new((a, p, q, b))


def blossom(m, color, p, way, r=0.4, heart=None, label="Flor", spin=0, deep=0.0, high=0.12, **mat):
    """Uma flor de cerejeira assentada em `p`, olhando para `way`."""
    s = seated(m, p, way, up=(0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0))
    s.add(label, color, shape_petals, lp.place(rot=(spin, 0, 0)) @ lp.place(rot=(0, 0, -90)), r=r, deep=deep, high=high)
    if heart is not None:
        s.lathe(label, heart, [(r * 0.2, high * 0.6), (r * 0.13, high + 0.06), (0.0, high + 0.07)], rot=(0, 0, -90), segments=5, **mat)


def hoop(m, label, color, p, r, w, thick=0.12, segments=12, **mat):
    """A argola de quina em volta de um poste em pé: `p` é o meio dela."""
    k = w / 2
    m.add(label, color, shape_band, lp.place(p), mat.get("material", ""), profile=[(r - 0.05, -k), (r + thick, -k * 0.7), (r + thick, k * 0.7), (r - 0.05, k)], segments=segments)


def shape_hoop_(bm, profile, segments):
    """O anel inteiro: o perfil fechado [(raio, y), ...] girado no eixo Y."""
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / segments), y, -r * math.sin(2 * math.pi * k / segments))) for k in range(segments)] for r, y in profile]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))


def shape_strip(bm, points, r, sides=3):
    """A meia-cana deitada: metade de um tubo ao longo de `points` (x, y), virada para cima."""
    rows = [[bm.verts.new((x, y + r * math.sin(math.pi * k / sides), -r * math.cos(math.pi * k / sides))) for k in range(sides + 1)] for x, y in points]
    for a, b in zip(rows, rows[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))


# ------------------------------------------------------------------------------------------------------------------------------------------- 4


def pixels(m, art, colors, p, way, px, label="Pixel", lift=0.02):
    """Um desenho de pixels numa parede: `art` são as linhas de cima para baixo, cada letra uma cor de `colors` (o ponto é vazio). Pixels vizinhos da mesma
    cor na mesma linha são um retângulo só."""
    at = aim(p, way) @ lp.place((lift, 0, 0))
    wide, high = len(art[0]), len(art)
    for key, color in colors.items():
        quads = []
        for r, line in enumerate(art):
            k = 0
            while k < wide:
                n = k
                while n < wide and line[n] == key:
                    n += 1
                if n > k:
                    y1, z1 = (high / 2 - r) * px, (wide / 2 - k) * px
                    quads.append((y1 - px, y1, z1 - (n - k) * px, z1))
                k = max(n, k + 1)

        def tiles_(bm, quads):
            for y0, y1, z0, z1 in quads:
                bm.faces.new([bm.verts.new(v) for v in ((0, y0, z0), (0, y1, z0), (0, y1, z1), (0, y0, z1))])
        raw(m, label, color, tiles_, at, quads=quads)


HEART = (".rr...rr.", "rwwr.rrrr", "rwrrrrrrd", "rrrrrrrrd", ".rrrrrrd.", "..rrrrd..", "...rrd...", "....d....")
GEM = ("..cccccc..", ".cwwccccb.", "cwwcccccbb", "cccccccbbb", ".ccccccbb.", "..ccccbb..", "...ccbb...", "....cb....")
COIN = ("..yyyyy..", ".ywwyyyy.", "ywwwwwyyy", "yywwyyyyy", "yywwwwwyy", "yyyyywwyy", "yywwwwwyy", ".yyywyyy.", "..yyyyy..")
BOLT = ("...yyyy", "..yyyy.", ".yyyy..", "yyyyyy.", "..yyy..", ".yyy...", ".yy....", "yy.....")


def button(m, color, ring, p, way, r, label="Botao", high=0.5):
    """O botão gordo de fliperama: o aro e a cúpula funda no meio."""
    q = seated(m, p, way, up=(0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0))
    q.add("Aro", ring, shape_band, lp.place(rot=(0, 0, -90)), profile=[(r * 1.34, -0.06), (r * 1.3, r * 0.26), (r * 1.02, r * 0.3)], segments=14)
    q.lathe(label, color, [(r, 0.0), (r, r * high * 0.8), (r * 0.82, r * high * 1.12), (0.0, r * high)], rot=(0, 0, -90), segments=14)


def token(m, color, rim, p, r=0.5, turn=0.0, tilt=0.0, label="Ficha"):
    """A ficha de ouro."""
    m.lathe(label, color, [(r, 0.0), (r, 0.15), (r * 0.9, 0.2)], pos=p, rot=(tilt, turn, 0), segments=11, **METAL)


def fliperama():
    """O gabinete: o letreiro de pixels com as lampadinhas em volta e, em cima dele, a alavanca gigante de bola vermelha entre dois botões que afundam. Os
    corrimãos são alavancas, com a bola na ponta e as fichas empilhadas no pé. Atrás, o coração de pixels e a portinha das fichas."""
    teal, deep, night, yellow = c(20, 176, 190), c(14, 116, 146), c(28, 26, 58), c(255, 206, 44)
    red, blue, pink, white = c(242, 48, 56), c(52, 118, 246), c(255, 92, 164), c(252, 250, 244)
    chrome, gold, lime = c(222, 230, 240), c(255, 196, 60), c(96, 220, 96)
    foot = 10.62
    e = Tema(4, far=3100, movers={"Alavanca": ((MID, foot + 0.3, 0), (1, 0, 0)), "BotaoA": ((MID, foot, 3.0), (0, 1, 0)), "BotaoB": ((MID, foot, -3.0), (0, 1, 0))},
             hides=("PiscaA", "PiscaB"), keep=("Letreiro", "Pe"), sharp=math.radians(46))
    m = e.m
    e.deck(night, night, yellow, chrome)
    e.arch(teal, [(OUT, 0.0, 0.34), (OUT, 8.5, 0.5)], depth=1.7)
    e.arch(yellow, [(OUT + 0.12, 0.3, 0.1), (OUT + 0.12, 8.6, 0.55)], depth=0.34, inner=OUT - 0.5, low=8.0, r_in=0.3, bevel=0.1, segments=1, steps=3, foot=0.3, label="Friso")  # o friso amarelo da quina
    e.hollow(night)
    e.screen(night, yellow)
    e.motor(deep, night)
    e.skirt(teal, yellow)

    # o letreiro: a caixa com a moldura amarela, os desenhos e as lampadinhas
    y = 9.55
    soft(m, "Letreiro", yellow, (2.5, 2.3, 9.6), (MID, y, 0), 0.5, plane="ZY", bevel=0.2, segments=2, steps=3)
    for x, way in ((MID + 1.25, 1), (MID - 1.25, -1)):
        soft(m, "Letreiro", night, (0.12, 1.66, 8.9), (x, y, 0), 0.28, plane="ZY", bevel=0.04, segments=1, steps=2)
        face = x + 0.06 * way
        pixels(m, GEM, dict(c=c(70, 214, 250), w=white, b=blue), (face, y, way * 2.6), (way, 0, 0), 0.17)
        pixels(m, COIN, dict(y=yellow, w=white), (face, y, 0), (way, 0, 0), 0.165)
        pixels(m, HEART, dict(r=red, w=white, d=pink), (face, y, way * -2.6), (way, 0, 0), 0.17)
        for z in (-1.32, 1.32):
            pixels(m, BOLT, dict(y=yellow), (face, y, z), (way, 0, 0), 0.12)
        for k in range(9):
            z = -4.0 + k
            for yy in (y + 0.98, y - 0.98):
                m.dome("PiscaA" if (k + (yy > y)) % 2 else "PiscaB", c(214, 150, 60) if (k + (yy > y)) % 2 else c(206, 70, 110), 0.13, 0.12, pos=(x - 0.01 * way, yy, z), rot=(0, 0, -90 * way), segments=6, rings=1, **NEON)

    # a alavanca gigante e os dois botões, em cima do letreiro
    m.lathe("Letreiro", night, [(1.75, foot - 0.02), (1.7, foot + 0.2), (1.2, foot + 0.42), (0.95, foot + 0.72), (0.6, foot + 0.86), (0.0, foot + 0.86)], pos=(MID, 0, 0), segments=18)
    j = Sub(m, (MID, foot, 0), label="Alavanca")
    j.cylinder("J", chrome, 3.0, 0.3, pos=(0, 1.9, 0), segments=12, **METAL)
    j.lathe("J", night, [(0.62, 0.62), (0.7, 0.86), (0.44, 1.1), (0.32, 1.24)], segments=12)
    j.sphere("J", red, 1.42, pos=(0, 4.1, 0), segments=20, rings=12)
    j.sphere("J", white, 0.3, pos=(0.92, 4.86, 0.5), scale=(0.5, 0.8, 1), rot=(0, 0, 0), segments=8, rings=5)
    for s, label, color in ((1, "BotaoA", blue), (-1, "BotaoB", yellow)):
        m.add("Aro", night, shape_band, lp.place((MID, foot, s * 3.0)), profile=[(1.22, -0.06), (1.2, 0.32), (0.96, 0.4)], segments=18)
        m.lathe(label, color, [(0.94, 0.2), (0.94, 0.7), (0.76, 0.92), (0.4, 0.88), (0.0, 0.84)], pos=(MID, foot, s * 3.0), segments=18)

    # o painel de mão, com a alavanca pequena e os botões, e os botões dos pilares
    soft(m, "Painel", deep, (1.0, 0.7, 4.4), (-4.5, 3.72, 0), 0.2, rot=(0, 0, 20), plane="XY", bevel=0.14, segments=1, steps=2)
    q = Sub(m, (-4.5, 3.72, 0), (0, 0, 20))
    for z, color in ((-0.3, red), (-0.85, yellow), (-1.4, lime)):
        q.lathe("Tecla", color, [(0.22, 0.3), (0.22, 0.44), (0.0, 0.46)], pos=(0.0, 0, z), segments=9)
    q.cylinder("Tecla", chrome, 0.7, 0.08, pos=(0, 0.6, 1.0), segments=6, **METAL)
    q.sphere("Tecla", red, 0.26, pos=(0, 1.0, 1.0), segments=9, rings=6)
    for s in SIDES:
        for k, color in enumerate((red, lime, pink)):
            button(m, color, night, (FRONT + 0.1, 7.55 - 0.92 * k, s * 3.42), (1, 0, 0), 0.3)
            button(m, color, night, (BACK - 0.1, 7.55 - 0.92 * k, s * 3.7), (-1, 0, 0), 0.24)

    # os corrimãos: duas alavancas deitadas, com a bola na ponta
    path = [(4.3, 2.45), (3.3, 2.72), (1.6, 3.25), (-0.6, 3.95), (-2.8, 4.7), (-5.0, 5.55)]
    high, way = e.rails(deep, line=path, r=0.42, segments=10)
    for s in SIDES:
        z = s * RAIL
        for x in (2.6, 0.9, -0.9, -2.7):
            band(m, "Argola", yellow, (x, high(x), z), way(x), 0.42, 0.44, thick=0.14, segments=10)
        m.lathe("Pe", night, [(0.9, 0.0), (0.9, 0.26), (0.6, 0.5), (0.34, 0.62), (0.34, 2.3)], pos=(4.1, 0, z), segments=9)
        q = seated(m, (4.0, 2.46, z), (1, 0.3, 0))
        q.lathe("Pe", night, [(0.46, -0.1), (0.62, 0.12), (0.62, 0.3), (0.4, 0.5)], rot=(0, 0, -90), segments=9)
        q.sphere("Bola", red if s > 0 else blue, 0.82, pos=(1.0, 0, 0), segments=14, rings=8)
        q.sphere("Vulto", deep, 0.66, pos=(1.0, 0, 0), segments=6, rings=5)  # de longe, o miolo da bola
        q.sphere("Brilho", white, 0.14, pos=(1.34, 0.5, -0.4), segments=7, rings=4)
        for k, (dx, dz) in enumerate(((0.0, 0.0), (0.05, -0.04), (-0.04, 0.05), (0.03, 0.02))):  # a pilha de fichas
            token(m, gold, yellow, (2.2 + dx, 0.88 + 0.21 * k, s * (3.78 + dz)), 0.46)
        token(m, gold, yellow, (1.3, 0.9, s * 3.86), 0.46)
        token(m, gold, yellow, (-2.6, 0.9, s * 3.7), 0.46)
        token(m, gold, yellow, (-2.5, 1.11, s * 3.74), 0.46)

    # as costas, para a praça: o coração de pixels e a portinha das fichas
    out = e.back(teal, night, high=7.0, wide=6.0)
    pixels(m, HEART, dict(r=red, w=white, d=pink), (out, 5.1, 0), (-1, 0, 0), 0.4, lift=0.05)
    soft(m, "Porta", deep, (0.22, 1.7, 3.3), (out - 0.02, 1.95, 0), 0.24, plane="ZY", bevel=0.08, segments=1, steps=2)
    for s in SIDES:
        soft(m, "Porta", yellow, (0.14, 1.1, 0.95), (out - 0.16, 1.98, s * 0.8), 0.16, plane="ZY", bevel=0.05, segments=1, steps=2)
        rbox(m, "Porta", night, (0.08, 0.7, 0.13), (out - 0.22, 1.98, s * 0.8))
    m.lathe("Ficha", gold, [(0.4, -0.06), (0.44, 0.0), (0.4, 0.06)], pos=(out - 0.42, 2.2, 0.8), rot=(90, 0, 0), segments=12, **METAL)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 5


def woofer(m, p, way, r, ring, rubber, cone, cap, segments=13, label="Falante", ring_mat=None, **mat):
    """O alto-falante: o aro, a borracha gorda, o cone fundo e a calota no meio."""
    q = seated(m, p, way)
    face = lp.place(rot=(0, 0, -90))
    q.add(label, ring, shape_band, face, (ring_mat or {}).get("material", ""), profile=[(r * 1.17, -0.02), (r * 1.0, 0.17)], segments=segments)
    q.add(label, rubber, shape_band, face, profile=[(r * 1.01, 0.12), (r * 0.9, 0.24), (r * 0.78, 0.1)], segments=segments)
    raw(q, label, cone, shape_band, face, profile=[(r * 0.79, 0.12), (r * 0.28, -0.12 * r - 0.06)], segments=segments)
    q.lathe(label, cap, [(r * 0.33, -0.12 * r - 0.02), (r * 0.24, 0.1 * r), (0.0, 0.17 * r)], rot=(0, 0, -90), segments=8, **mat)


def shape_seam(bm, r, w, turn=0.0, reach=88, steps=8):
    """Um fio pintado numa bola, passando pelo polo do +X: a faixa vai de um lado ao outro, `turn` graus em volta do eixo."""
    a = math.radians(turn)
    rows = []
    for k in range(steps + 1):
        t = math.radians(-reach + 2 * reach * k / steps)
        y, z = r * math.sin(t) * math.cos(a), r * math.sin(t) * math.sin(a)
        rows.append([bm.verts.new((r * math.cos(t), y - q * math.sin(a), z + q * math.cos(a))) for q in (-w, w)])
    for p, q in zip(rows, rows[1:]):
        bm.faces.new((p[1], p[0], q[0], q[1]))


def neon():
    """O DJ: as duas torres de caixa de som fazem o arco; em cima, o fone gigante com o equalizador dentro e a mesa com os dois toca-discos. Os
    corrimãos são o cabo dos dois microfones de pedestal. Atrás, a caixa de som gigante. O brilho é pouco: só os topos das barras e os fios de neon."""
    navy, violet, lilac, black = c(34, 28, 66), c(98, 62, 206), c(152, 112, 246), c(24, 22, 36)
    pink, cyan, yellow, chrome = c(255, 62, 158), c(40, 196, 220), c(255, 208, 60), c(222, 228, 240)
    glow_c, glow_p = c(20, 150, 176), c(168, 22, 112)
    tilt = math.degrees(math.atan2(1.8, 1.3))  # a mesa do DJ, virada para quem corre
    n = (math.sin(math.radians(tilt)), math.cos(math.radians(tilt)), 0)
    decks = {"DiscoE": (-4.72, 8.86, 1.42), "DiscoD": (-4.72, 8.86, -1.42)}
    e = Tema(5, movers={**{k: (p, n) for k, p in decks.items()}, "EqA": ((-5.75, 9.0, 0), (0, 1, 0)), "EqB": ((-5.75, 9.0, 0), (0, 1, 0))}, keep=("Fone", "Caixa"))
    m = e.m
    e.deck(navy, black, violet, chrome)
    e.hollow(black)
    e.screen(black, pink)
    e.motor(violet, black)
    e.skirt(navy, glow_p, NEON)

    # as torres: três caixas de som empilhadas de cada lado
    for s in SIDES:
        for y0, y1, z0, z1, turn, color in ((0.1, 4.7, 2.66, 5.4, 0, navy), (4.62, 9.66, 2.6, 5.3, 0, violet)):
            soft(m, "Caixa", color, (2.2, y1 - y0, z1 - z0), (MID, (y0 + y1) / 2, s * (z0 + z1) / 2), 0.42, rot=(turn * s, 0, 0), plane="ZY", bevel=0.2, steps=3, segments=2)
        z = s * 3.95
        for x, way in ((MID + 1.1, 1), (MID - 1.1, -1)):
            soft(m, "Tela", black, (0.12, 4.5, 2.2), (x, 7.14, z), 0.34, plane="ZY", bevel=0.05, steps=2, segments=1)
            for y, r, cap in ((8.36, 0.72, cyan), (6.36, 0.88, pink)):
                woofer(m, (x + 0.05 * way, y, z), (way, 0, 0), r, chrome, navy, lilac, cap, ring_mat=METAL)
        woofer(m, (MID + 1.1, 2.6, s * 4.2), (1, 0, 0), 0.98, violet, black, lilac, pink, segments=12)
        woofer(m, (MID - 1.1, 2.6, s * 4.2), (-1, 0, 0), 0.9, violet, black, lilac, pink, segments=12)
        # o fio de neon da quina de fora
        for x in (MID + 1.06, MID - 1.06):
            m.sweep("Neon", glow_c, [(x, 5.3, s * 5.32), (x, 9.0, s * 5.32)], 0.07, segments=5, **NEON)
        # as alças de carregar e os pés
        rbox(m, "Alca", black, (0.9, 0.5, 0.12), (MID, 3.6, s * 5.4), bevel=0.05)

    # a verga e a mesa do DJ, com os dois toca-discos e o misturador no meio
    soft(m, "Caixa", violet, (1.7, 1.0, 5.6), (MID, 7.72, 0), 0.2, plane="XY", bevel=0.12, steps=1, segments=1)
    q = Sub(m, (-4.85, 8.65, 0), (0, 0, tilt - 90))  # o X sobe pela mesa... o Y olha para quem corre
    q.at = lp.place((-4.86, 8.7, 0)) @ aim((0, 0, 0), n)
    soft(q, "Vulto", navy, (0.5, 2.5, 5.3), (-0.3, 0, 0), 0.3, plane="ZY", bevel=0.12, steps=2, segments=1)
    for z in (-0.18, 0.18):
        rbox(q, "Mesa", chrome, (0.06, 1.0, 0.07), (-0.02, 0.35, z), **METAL)
    for z, y in ((-0.18, 0.55), (0.18, 0.2)):
        rbox(q, "Mesa", yellow, (0.2, 0.2, 0.26), (0.05, y, z), bevel=0.04)
    for z, y, color in ((-0.18, -0.5, cyan), (0.18, -0.5, pink), (-0.18, -0.86, pink), (0.18, -0.86, cyan)):
        q.lathe("Mesa", color, [(0.13, -0.06), (0.13, 0.12), (0.0, 0.14)], pos=(0, y, z), rot=(0, 0, -90), segments=7)
    for label, p in decks.items():
        s = 1 if p[2] > 0 else -1
        d = seated(m, p, n)
        d.lathe("Mesa", chrome, [(1.08, -0.3), (1.12, -0.12), (1.0, -0.06)], rot=(0, 0, -90), segments=18, **METAL)
        d = seated(m, p, n, label)
        d.lathe("D", black, [(0.98, -0.1), (0.98, 0.06), (0.92, 0.1)], rot=(0, 0, -90), segments=18)
        d.lathe("D", pink if s > 0 else cyan, [(0.4, 0.09), (0.36, 0.14)], rot=(0, 0, -90), segments=12)
        for turn in (0, 180):  # as duas marcas do vinil: são elas que mostram o disco girando
            d.add("D", pink if s > 0 else cyan, shape_kite, lp.place(rot=(turn, 0, 0)) @ lp.place((0.108, 0.66, 0), (0, 0, -90)), a=0.24, b=0.09)
        d.lathe("D", black, [(0.09, 0.1), (0.09, 0.22)], rot=(0, 0, -90), segments=6)
        arm = seated(m, p, n)
        arm.sweep("Mesa", chrome, [(0.24, 0.95, s * -1.02 * -1), (0.26, 0.2, s * 0.98), (0.2, -0.28, s * 0.62)], 0.06, segments=4, **METAL)
        arm.cylinder("Mesa", chrome, 0.4, 0.15, pos=(0.1, 0.95, s * 1.02), axis="X", segments=8, **METAL)

    # o equalizador: sete barras de gomos, umas sobem quando as outras descem
    for k, high in enumerate((4, 7, 5, 9, 6, 8, 4)):
        z = (k - 3) * 0.98
        label = "EqA" if k % 2 else "EqB"
        rbox(m, "Vulto", navy, (0.2, high * 0.56 - 0.2, 0.42), (-5.75, 8.7 + high * 0.28 - 0.1, z))
        for i in range(high):
            last = i == high - 1
            rbox(m, label, (glow_p if last else cyan if k % 2 else violet), (0.56, 0.42, 0.78), (-5.75, 9.0 + 0.56 * i + (0.0 if k % 2 else 0.2), z), **(NEON if last else {}))

    # o fone gigante, sentado nas torres
    cy, R = 11.3, 4.78
    arc = [math.radians(a) for a in (6, 24, 42, 58, 74, 90, 106, 122, 138, 156, 174)]

    def bow(r0, r1, half, soft_=0.16):
        ring = [(r0, half - soft_), (r0 + soft_, half), (r1 - soft_, half), (r1, half - soft_), (r1, -half + soft_), (r1 - soft_, -half), (r0 + soft_, -half), (r0, -half + soft_)]
        return [[(MID + x, cy + r * math.sin(a), r * math.cos(a)) for r, x in ring] for a in arc]
    loft(m, "Fone", pink, bow(R, R + 0.62, 0.82))
    loft(m, "Forro", navy, [r for r, a in zip(bow(R - 0.42, R + 0.1, 0.62, 0.12), arc) if 0.4 < a < 2.75])
    for s in SIDES:
        q = Sub(m, (MID, 11.25, s * 4.2), (90 * s, 0, 0))  # o Y desta peça aponta para fora
        q.lathe("Fone", navy, [(1.05, -0.62), (1.62, -0.6), (1.86, -0.3), (1.86, 0.02), (1.6, 0.24)], segments=16)
        q.lathe("Fone", pink, [(1.5, 0.12), (1.72, 0.3), (1.72, 0.72), (1.42, 1.12), (0.9, 1.24)], segments=16)
        q.lathe("Anel", chrome, [(0.92, 1.2), (0.86, 1.34), (0.0, 1.34)], segments=12, **METAL)
        soft(m, "Anel", chrome, (0.7, 1.7, 0.4), (MID, 12.55, s * 4.98), 0.2, rot=(s * -2, 0, 0), plane="XY", bevel=0.1, steps=2, segments=1, **METAL)

    # os corrimãos: o cabo do microfone, com o pedestal na ponta
    path = [(4.3, 2.5), (3.3, 2.72), (1.6, 3.25), (-0.6, 3.95), (-2.8, 4.7), (-5.0, 5.55)]
    high, way = e.rails(violet, line=path, r=0.42, segments=10)
    for s in SIDES:
        z = s * RAIL
        m.sweep("Neon", glow_c, [(x, high(x) + 0.41, z) for x in (2.4, 1.0, -0.6, -2.8)], 0.065, segments=4, **NEON)
        for x in (2.9, -3.2):
            band(m, "Argola", chrome, (x, high(x), z), way(x), 0.42, 0.4, thick=0.14, segments=10, kind="step", **METAL)
        m.lathe("Pedestal", black, [(0.86, 0.0), (0.86, 0.2), (0.5, 0.42), (0.2, 0.52), (0.2, 2.3)], pos=(4.0, 0, z), segments=14)
        d = (1, 0.42, 0)
        tip = (4.1, 2.5, z)
        q = seated(m, tip, d)
        q.lathe("Microfone", black, [(0.42, -0.6), (0.44, 0.0), (0.6, 0.35), (0.62, 0.5)], rot=(0, 0, -90), segments=12)
        q.lathe("Microfone", pink, [(0.7, 0.46), (0.74, 0.6), (0.7, 0.74)], rot=(0, 0, -90), segments=12)
        q.sphere("Microfone", chrome, 0.68, pos=(0.98, 0, 0), rot=(0, 0, 90), segments=10, rings=6, **METAL)
        for turn in (0, 60, 120):  # a grade do microfone
            raw(q, "Microfone", navy, shape_seam, lp.place((0.98, 0, 0)), r=0.695, w=0.035, turn=turn)
        raw(q, "Microfone", navy, shape_band, lp.place((0.98, 0, 0), (0, 0, -90)), profile=[(0.585, 0.375), (0.545, 0.435)], segments=12)

    # as costas, para a praça: a caixa de som gigante
    out = e.back(navy, violet, high=6.7, wide=5.6)
    woofer(m, (out - 0.05, 3.2, 0), (-1, 0, 0), 1.74, chrome, black, lilac, pink, segments=20, ring_mat=METAL)
    for s in SIDES:
        woofer(m, (out - 0.05, 5.9, s * 1.42), (-1, 0, 0), 0.5, chrome, black, lilac, cyan, segments=10, ring_mat=METAL)
    rbox(m, "Mesa", yellow, (0.12, 0.34, 0.9), (out - 0.04, 5.9, 0), bevel=0.05)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 8


def shape_trefoil(bm, r):
    """O sinal de perigo, olhando para +X: as três pás e o miolo."""
    for k in range(3):
        for i in range(4):
            a, b = (math.radians(120 * k - 30 + 15 * (i + d)) for d in (0, 1))
            bm.faces.new([bm.verts.new((0, q * math.cos(t), q * math.sin(t))) for q, t in ((r * 0.32, a), (r, a), (r, b), (r * 0.32, b))])
    bm.faces.new([bm.verts.new((0, r * 0.2 * math.cos(2 * math.pi * k / 10), r * 0.2 * math.sin(2 * math.pi * k / 10))) for k in range(10)])
    lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)


def hazard(m, dark, p, way, wide, high, n, label="Perigo", slant=0.7):
    """As listras tortas pretas em cima da faixa amarela, chapadas, olhando para `way`; `wide` vai para o lado."""
    step = wide / n

    def bars(bm):
        for k in range(n):
            z = -wide / 2 + step * k
            q = [(z, -high / 2), (z + step * 0.5, -high / 2), (z + step * 0.5 + high * slant, high / 2), (z + high * slant, high / 2)]
            q = [(max(-wide / 2, min(wide / 2, u)), v) for u, v in q]
            if q[0] != q[1] and q[2] != q[3]:
                bm.faces.new([bm.verts.new((0, v, u)) for u, v in q][::-1])
    raw(m, label, dark, bars, aim(p, way))


def shape_goo(bm, skin, lip, high, falls, thick=0.13, dome=((0.0, 1.0), (0.5, 0.8), (0.9, 0.3))):
    """A gosma que cobre a boca redonda e escorre em volta, numa pele só: `skin(y)` é o raio do vidro naquela altura, `lip` a altura da boca, `high` quanto a
    gosma sobe no meio e `falls` quanto cada fatia desce (as vizinhas de uma gota comprida descem menos)."""
    n = len(falls)
    edge = skin(lip) + thick
    rings = [[(edge * u, lip + high * v)] * n for u, v in dome[1:]]
    rows = [[(edge * 1.02, lip - 0.02)] * n]
    for q, w in ((0.35, 1.0), (0.7, 0.85), (0.92, 1.35), (1.0, 0.7), (1.03, -0.4)):
        rows.append([(skin(lip - f * q) + thick * w, lip - f * q) for f in falls])
    top = bm.verts.new((0, lip + high, 0))
    vs = []
    for ring in rings + rows:
        vs.append([bm.verts.new((r * math.cos(2 * math.pi * k / n), y, -r * math.sin(2 * math.pi * k / n))) for k, (r, y) in enumerate(ring)])
    for k in range(n):
        bm.faces.new((top, vs[0][k], vs[0][(k + 1) % n]))
    for a, b in zip(vs, vs[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new((a[k], b[k], b[j], a[j]))


def runs(*lengths, dip=0.35):
    """O desenho do escorrido: cada gota tem três fatias quase iguais (a ponta fica redonda) e um vale até a próxima."""
    return [v for q in lengths for v in (0.86 * q, q, 0.86 * q, dip)]


def shape_curtain(bm, x0, x1, y, zs, falls, thick=0.12):
    """A gosma que caiu numa laje e escorre pela frente dela: de `x0` (em cima) até a beirada `x1`, e dali para baixo, `falls` em cada z."""
    way = 1 if x1 > x0 else -1
    rows = []
    for k, (z, f) in enumerate(zip(zs, falls)):
        out = k in (0, len(zs) - 1)
        h = 0.02 if out else thick
        rows.append([bm.verts.new(v) for v in ((x0, y + h, z), (x1 - 0.2 * way, y + h * 1.1, z), (x1 + h * 0.8 * way, y - 0.06, z), (x1 + h * way, y - f * 0.6, z), (x1 + h * 1.5 * way, y - f * 0.93, z), (x1 - 0.06 * way, y - f - 0.05, z))])
    for a, b in zip(rows, rows[1:]):
        for i in range(5):
            q = (a[i], b[i], b[i + 1], a[i + 1])
            bm.faces.new(q[::-1] if way < 0 else q)


def valve(m, color, hub, p, way, r):
    """O volante de registro."""
    q = seated(m, p, way)
    q.torus("Valvula", color, r, r * 0.2, pos=(0.2, 0, 0), rot=(0, 0, -90), segments=11, tube_segments=4)
    for a in (0, 90):
        q.box("Valvula", color, (0.1, 2 * r, r * 0.24), (0.2, 0, 0), (a, 0, 0))
    q.cylinder("Valvula", hub, 0.4, r * 0.26, pos=(0.08, 0, 0), axis="X", segments=6, **METAL)


def toxica():
    """O laboratório que passou do ponto: em cima, o frasco gigante transbordando; os dois pilares são tanques de vidro com a gosma borbulhando; canos,
    registros, o manômetro com o ponteiro louco e as faixas de perigo. Os corrimãos são canos amarelos que saem dos tambores. Atrás, o sinal de perigo."""
    steel, black, yellow, chrome = c(84, 94, 124), c(32, 34, 46), c(255, 204, 36), c(222, 230, 240)
    goo, goo2, glass = c(126, 236, 44), c(206, 255, 140), c(190, 255, 190)
    red, white, copper = c(236, 62, 50), c(250, 250, 246), c(232, 132, 62)
    dial = (FRONT + 0.36, 8.2, 0)
    e = Tema(8, far=3000, sharp=math.radians(52), movers={"Bolhas": ((MID, 6.0, 0), (0, 1, 0)), "Ponteiro": (dial, (1, 0, 0))}, keep=("Frasco", "Tanque", "Vidro"))
    m = e.m
    e.deck(black, black, yellow, chrome)
    e.hollow(black)
    e.screen(black, yellow)
    e.motor(steel, black)
    e.skirt(steel)
    for s in SIDES:
        rbox(m, "Faixa", yellow, (7.0, 0.44, 0.12), (-0.7, 0.48, s * 4.04), bevel=0.04)
        hazard(m, black, (-0.7, 0.48, s * 4.105), (0, 0, s), 6.8, 0.42, 10)

    # o arco: os dois tanques de vidro entre as sapatas e a verga de aço
    for s in SIDES:
        z = s * 3.86
        rbox(m, "Arco", steel, (0.5, 7.4, 0.42), (MID, 3.7, s * 2.84), bevel=0.1)
        soft(m, "Arco", steel, (2.3, 1.2, 2.7), (MID, 0.62, z), 0.5, plane="XZ", bevel=0.16, segments=1, steps=2)
        for y0, y1 in ((1.16, 1.86), (6.76, 7.4)):
            m.lathe("Tanque", black, [(1.16, y0), (1.2, y0 + 0.12), (1.2, y1 - 0.12), (1.1, y1)], pos=(MID, 0, z), segments=14)
            m.add("Aro", yellow, shape_band, lp.place((MID, (y0 + y1) / 2, z)), profile=[(1.19, -0.15), (1.28, 0.0), (1.19, 0.15)], segments=14)
        m.lathe("Vidro", glass, [(1.06, 1.8), (1.06, 6.8)], pos=(MID, 0, z), segments=14, **GLASS)
        m.lathe("Tanque", goo, [(0.9, 1.7), (0.92, 5.3), (0.76, 5.58), (0.0, 5.5)], pos=(MID, 0, z), segments=12)
        for x, y, dz, r in ((0.64, 3.4, 0.5, 0.34), (-0.72, 3.0, -0.4, 0.3), (-0.7, 4.4, 0.36, 0.36), (0.1, 5.68, 0.2, 0.36)):
            m.sphere("Bolhas", goo2 if y < 5.5 else goo, r, pos=(MID + x, y, z + dz), segments=7, rings=4)
    soft(m, "Arco", steel, (1.7, 1.75, 10.0), (MID, 8.18, 0), 0.5, plane="ZY", bevel=0.18, segments=1, steps=3)
    for x, way in ((MID + 0.86, 1), (MID - 0.86, -1)):
        rbox(m, "Faixa", yellow, (0.08, 0.62, 7.2), (x, 8.12, 0), bevel=0.03)
        for z, wide, n in ((-2.2, 2.6, 5), (2.2, 2.6, 5)) if way > 0 else ((0, 7.0, 13),):
            hazard(m, black, (x + 0.05 * way, 8.12, z), (way, 0, 0), wide, 0.6, n)
        for s in SIDES:
            valve(m, red, chrome, (x, 8.15, s * 4.25), (way, 0, 0), 0.52)

    # o manômetro
    m.cylinder("Vulto", steel, 0.42, 0.62, pos=(dial[0] - 0.29, dial[1], 0), axis="X", segments=6)  # de longe, é nele que o ponteiro encosta
    q = Sub(m, dial, (0, 0, -90))
    q.add("Mostrador", chrome, shape_band, None, "Metal", profile=[(0.9, -0.46), (0.92, 0.0), (0.82, 0.12), (0.7, -0.06)], segments=16)
    q.lathe("Mostrador", white, [(0.72, -0.06), (0.0, -0.05)], segments=16)
    for k in range(7):
        a = math.radians(-120 + 40 * k)
        q.box("Mostrador", red if k > 4 else black, (0.18, 0.03, 0.07), (0.56 * math.cos(a), -0.03, -0.56 * math.sin(a)), (0, math.degrees(a), 0))
    n = Sub(m, dial, (0, 0, -90), label="Ponteiro")
    n.prism("P", red, [(-0.16, -0.07), (0.56, 0.0), (-0.16, 0.07)], 0.06, pos=(0, 0.06, 0), rot=(0, 50, 0))
    n.lathe("P", red, [(0.12, 0.0), (0.12, 0.12), (0.0, 0.14)], segments=8)

    # o frasco gigante no anel preto, com a gosma dentro e transbordando
    foot = 9.05
    m.lathe("Frasco", black, [(2.5, foot - 0.1), (3.0, foot), (3.1, foot + 0.3), (2.8, foot + 0.5)], pos=(MID, 0, 0), segments=18)
    cone = [(2.75, foot + 0.3), (3.12, foot + 0.62), (3.06, foot + 1.05), (1.14, 13.6), (0.98, 14.0), (0.98, 15.05), (1.3, 15.32), (1.3, 15.52)]
    m.lathe("Vidro", glass, cone, pos=(MID, 0, 0), segments=18, **GLASS)
    m.lathe("Frasco", goo, [(2.6, foot + 0.4), (2.92, foot + 0.68), (2.84, foot + 1.02), (1.76, 12.1), (1.4, 12.32), (0.0, 12.26)], pos=(MID, 0, 0), segments=18)
    for x, y, z, r in ((2.3, 10.4, 0.9, 0.44), (2.02, 11.0, -0.8, 0.38), (2.5, 10.2, -0.35, 0.3), (-2.3, 10.4, -0.9, 0.44), (-2.02, 11.0, 0.8, 0.38), (-2.5, 10.2, 0.3, 0.3), (0.3, 12.3, 0.4, 0.4)):
        m.sphere("Bolhas", goo2 if y < 12.0 else goo, r, pos=(MID + x, y, z), segments=8, rings=4)
    skin = lambda y: 1.3 if y > 15.25 else 1.0 if y > 14.0 else 1.0 + (14.0 - y) * 0.68  # noqa: E731
    falls = runs(2.5, 1.2, 1.9, 1.05, 2.7, 1.35, 1.75, dip=0.45)
    raw(m, "Gosma", goo, shape_goo, lp.place((MID, 0, 0)), skin=skin, lip=15.62, high=0.62, falls=falls)
    for a, r in ((30, 0.42), (150, 0.34), (265, 0.38)):
        t = math.radians(a)
        m.sphere("Gosma", goo, r, pos=(MID + 0.62 * math.cos(t), 16.0, 0.62 * math.sin(t)), segments=9, rings=5)

    # a gosma que caiu na verga e pinga dos dois lados
    for z0, step, falls in ((-4.45, 0.17, [0.15] + runs(0.8, 1.45, 0.6, dip=0.28) + [0.15]), (2.1, 0.17, [0.15] + runs(0.55, 1.3, 0.75, dip=0.28) + [0.15])):
        for x in (FRONT + 0.11, BACK - 0.11):
            raw(m, "Gosma", goo, shape_curtain, x0=MID, x1=x, y=9.06, zs=[z0 + step * k for k in range(14)], falls=falls if x > MID else falls[::-1])

    # os canos que ligam a verga ao frasco
    for s in SIDES:
        pts = curve([(MID, 8.9, s * 4.5), (MID, 10.2, s * 4.5), (MID, 11.1, s * 4.1), (MID, 11.35, s * 3.2), (MID, 11.35, s * 2.2)], n=2)
        m.tube("Cano", copper, pts, 0.36, segments=9, cap_rings=1, **METAL)
        hoop(m, "Cano", chrome, (MID, 9.3, s * 4.5), 0.36, 0.34, thick=0.16, segments=10, **METAL)
        band(m, "Cano", chrome, (MID, 11.35, s * 2.75), (0, 0, 1), 0.36, 0.34, thick=0.16, segments=10, kind="step", **METAL)

    # os corrimãos: canos amarelos que saem do tambor e sobem até a verga
    path = [(4.4, 2.3), (3.4, 2.66), (1.6, 3.2), (-0.6, 3.9), (-2.6, 4.7), (-3.7, 5.5), (-4.25, 6.5), (-4.4, 7.6)]
    high, way = e.rails(yellow, line=path, r=0.4, segments=8, label="Corrimao")
    e.rails(yellow, line=path, r=0.34, segments=5, n=1, label="Vulto")  # o miolo: o que se vê de longe
    for s in SIDES:
        z = s * RAIL
        for x in (2.6, 0.5, -1.7, -3.1):
            band(m, "Flange", black, (x, high(x), z), way(x), 0.4, 0.42, thick=0.16, segments=8)
        x = 4.5
        m.lathe("Tambor", yellow, [(0.86, 0.0), (0.86, 0.76), (0.95, 0.86), (0.86, 0.96), (0.86, 1.62), (0.95, 1.72), (0.86, 1.82), (0.86, 2.4)], pos=(x, 0, z), segments=13)
        raw(m, "Tambor", black, shape_trefoil, lp.place((x + 0.87, 1.29, z)), r=0.31)
        falls = runs(1.0, 0.5, 0.85, 0.45, 1.15, dip=0.22)
        raw(m, "Gosma", goo, shape_goo, lp.place((x, 0, z), (0, -54, 0)), skin=lambda y: 0.86, lip=2.42, high=0.32, falls=falls, thick=0.1)
        m.cylinder("Vulto", yellow, 2.3, 0.74, pos=(x, 1.15, z), segments=7)

    # as costas, para a praça: a chapa com o sinal de perigo e a poça
    out = e.back(steel, black, high=6.5, wide=5.0)
    y = 3.7
    q = seated(m, (out, y, 0), (-1, 0, 0))
    q.lathe("Sinal", yellow, [(1.98, -0.1), (2.02, 0.1), (1.9, 0.2), (0.0, 0.2)], rot=(0, 0, -90), segments=24)
    raw(q, "Sinal", black, shape_trefoil, lp.place((0.215, 0, 0)), r=1.62)
    q.add("Sinal", black, shape_band, lp.place(rot=(0, 0, -90)), profile=[(1.86, 0.205), (1.76, 0.215)], segments=24)
    for s in SIDES:
        for yy in (1.1, 6.2):
            m.dome("Parafuso", chrome, 0.2, 0.14, pos=(out + 0.03, yy, s * 1.75), rot=(0, 0, 90), segments=7, rings=2, **METAL)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 11


def shape_kite(bm, a, b):
    """O losango pintado, olhando para +Y."""
    bm.faces.new([bm.verts.new(p) for p in ((-a, 0, 0), (0, 0, b), (a, 0, 0), (0, 0, -b))])


def katana(m, start, turn, length, side, steel, edge, gold, wrap, pale, x, guard=2.7, w=0.98, label="Lamina"):
    """Uma espada de verdade, de lado: `start` é o ponto (z, y) onde ela cruza a outra, `turn` os graus para fora, `length` da guarda até a ponta. A lâmina
    curva tem o dorso, o aço e o fio claro; a guarda redonda, o punho trançado e a ponteira de ouro. Fica no plano de `x`."""
    a = math.radians(turn)
    up, out = lp.Vector((0, math.cos(a), side * math.sin(a))), lp.Vector((0, math.sin(a), -side * math.cos(a)))  # out: para o lado do fio (para cima e para dentro)
    origin = lp.Vector((x, start[1], side * start[0])) - up * guard

    def spot(s):  # a linha do dorso, com a curva da lâmina para fora
        t = s / length
        return origin + up * s - out * (1.15 * t * t)
    front = lp.Vector((1, 0, 0))
    rings = []
    for s in (0.0, 0.3, 0.6, 0.86, 0.93, 0.972, 1.0):
        p = spot(s * length)
        d = (spot(s * length + 0.05) - spot(s * length - 0.05)).normalized()
        n = d.cross(front)
        n = n if n.dot(out) > 0 else -n
        wide = w * (1 - 0.16 * s) * (1.0 if s <= 0.86 else max(0.02, 1 - ((s - 0.86) / 0.14) ** 1.6))
        th = 0.17 * (1 - 0.25 * s)
        rings.append([tuple(p + n * q + front * f) for q, f in ((0, th * 0.75), (wide * 0.34, th), (wide * 0.7, th * 0.62), (wide, 0), (wide * 0.7, -th * 0.62), (wide * 0.34, -th), (0, -th * 0.75))])
    loft(m, label, steel, rings, faces=(0, 1, 4, 5, 6), **METAL)
    loft(m, label, edge, rings, faces=(2, 3))
    s = Sub(m)
    s.at = aim(tuple(origin), tuple(up), up=(1, 0, 0))  # o X desta peça sobe pela lâmina, o Y olha para quem corre
    mid = w * 0.5
    z = 1 if (s.at @ lp.Vector((0, 0, 1)) - s.at @ lp.Vector((0, 0, 0))).dot(out) > 0 else -1
    soft(s, label, gold, (0.62, 0.46, w * 1.08), (0.26, 0, z * mid), 0.1, plane="XZ", bevel=0.08, steps=1, segments=1, **METAL)
    s.lathe("Guarda", gold, [(1.0, -0.14), (1.1, 0.0), (1.0, 0.14)], pos=(-0.12, 0, z * mid), rot=(0, 0, -90), segments=14, **METAL)
    grip = 3.5
    ring = [(-0.26 * math.cos(t), math.sin(t) * 0.45) for t in [2 * math.pi * k / 8 for k in range(8)]]
    loft(s, "Punho", wrap, [[(-0.22 - grip * q, y * f, z * (mid + v * f - 0.32 * q * q)) for y, v in ring] for q, f in ((0.0, 1.0), (0.35, 0.92), (0.7, 0.94), (1.0, 1.04))])
    loft(s, "Punho", gold, [[(-0.22 - grip * q, y * f, z * (mid + v * f - 0.32 * q * q)) for y, v in ring] for q, f in ((0.97, 1.16), (1.03, 1.2), (1.12, 0.8))], **METAL)
    for k in range(6):  # os losangos do trançado
        q = (k + 0.6) / 6.2
        s.add("Trancado", pale, shape_kite, lp.place((-0.22 - grip * q, 0.262, z * (mid - 0.32 * q * q))), a=0.21, b=0.19)


def samurai():
    """O portal vermelho de telhado curvo, com as duas espadas cruzadas na frente, as lanternas de papel nas pontas, a corda trançada e a cerejeira.
    Os corrimãos são o guarda-corpo de uma ponte de laca, com a cebola de ouro na ponta. Atrás, as duas bainhas cruzadas em cima do brasão."""
    black, red, gold, tile = c(38, 30, 42), c(222, 42, 38), c(255, 190, 56), c(52, 62, 104)
    steel, white, rope, pink = c(196, 208, 228), c(252, 248, 240), c(236, 202, 136), c(255, 158, 194)
    paper, lamp = c(255, 232, 186), c(255, 168, 64)
    hang = 12.15
    e = Tema(11, far=3300, movers={"LanternaE": ((MID, hang, 6.75), (1, 0, 0)), "LanternaD": ((MID, hang, -6.75), (1, 0, 0))}, keep=("Telhado", "Viga", "Lamina", "Coluna"))
    m = e.m
    e.deck(black, black, gold, gold, rail_mat=METAL)
    e.hollow(black)
    e.screen(black, gold, **METAL)
    e.motor(red, gold, vent_mat=METAL)
    e.skirt(black, gold, METAL)

    # as duas colunas de laca, com o pé preto na pedra e as argolas de ouro
    for s in SIDES:
        z = s * 3.42
        m.lathe("Coluna", red, [(0.8, 0.2), (0.76, 5.5), (0.7, 11.7)], pos=(MID, 0, z), segments=14)
        m.lathe("Coluna", black, [(1.02, 0.0), (1.02, 0.4), (0.9, 0.52), (0.9, 1.8), (0.8, 1.9)], pos=(MID, 0, z), segments=14)
        for y in (1.96, 6.9):
            hoop(m, "Argola", gold, (MID, y, z), 0.78, 0.34, thick=0.12, segments=11, **METAL)
    # a trave de baixo, que atravessa as colunas, e as cunhas
    soft(m, "Viga", red, (1.0, 1.0, 9.7), (MID, 7.8, 0), 0.16, plane="ZY", bevel=0.14, steps=1, segments=1)
    for s in SIDES:
        soft(m, "Ponteira", gold, (1.14, 1.14, 0.42), (MID, 7.8, s * 4.76), 0.16, plane="ZY", bevel=0.12, steps=1, segments=1, **METAL)

    # a corda trançada no vão, com as tiras de papel
    line = lambda t: (MID, 9.75 - 0.75 * (1 - t * t), 2.75 * t)  # noqa: E731
    for q in (0, math.pi):
        pts, rad = [], []
        for k in range(21):
            t = -1 + k / 10
            r = 0.36 * (1 - 0.45 * abs(t))
            x, y, z = line(t)
            a = q + 15 * t
            pts.append((x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), z))
            rad.append(r * 0.72)
        m.sweep("Corda", rope, pts, rad, segments=5, caps=False)
    for t in (-0.62, 0.62):
        x, y, z = line(t)
        zig = [(0.2, 0.0), (0.2, -0.26), (0.4, -0.26), (0.4, -0.54), (0.6, -0.54), (0.6, -0.84), (0.26, -0.84), (0.26, -0.66), (0.06, -0.66), (0.06, -0.38), (-0.14, -0.38), (-0.14, 0.0)]
        w = 1 if t > 0 else -1
        m.prism("Papel", white, [(u * w - 0.1 * w, v) for u, v in zig][::w], 0.08, pos=(x + 0.12, y - 0.1, z), plane="ZY")

    # a viga de cima, curva, com as ponteiras de ouro
    HALF = 7.9
    lift = lambda z: 2.0 * abs(z / HALF) ** 2.3  # noqa: E731
    zs = [HALF * k / 6 for k in range(-6, 7)]

    def beam(y0, y1, x, half, color, label="Viga", **mat):
        loft(m, label, color, [[(MID + x, lift(z) + y1, z), (MID - x, lift(z) + y1, z), (MID - x, lift(z) + y0, z), (MID + x, lift(z) + y0, z)] for z in [half * k / 6 for k in range(-6, 7)]], **mat)
    beam(10.85, 11.55, 0.62, 7.0, black)
    beam(11.5, 12.35, 0.82, 7.35, red)
    for s in SIDES:
        q = [(MID + x, lift(z) + y, s * z) for z in (7.2, 7.62) for x, y in ((0.95, 12.42), (-0.95, 12.42), (-0.95, 11.42), (0.95, 11.42))]
        loft(m, "Ponteira", gold, [q[:4], q[4:]], **METAL)

    # o telhado: as duas águas curvas, as canaletas de telha com a ponta de ouro, a cumeeira e as pontas viradas
    eave, ridge, xf = 12.3, 14.0, 2.05
    slope_ = [(1.0, 0.0), (0.62, 0.36), (0.3, 0.92), (0.0, 1.72)]  # de fora para o meio: (parte da largura, altura)
    top = [(xf * u, eave + 0.24 + v) for u, v in slope_]
    outline = top + [(-x, y) for x, y in top[-2::-1]] + [(-xf, eave), (xf, eave)]
    loft(m, "Telhado", tile, [[(MID + x, y + lift(z), z) for x, y in outline] for z in zs])
    step = 1.16
    for k in range(-6, 7):
        z = step * k
        for s in SIDES:
            m.add("Telha", tile, shape_strip, lp.place((MID, lift(z), z)), points=[(s * (x + (0.1 if u == 0 else 0)), y - 0.03) for u, (x, y) in enumerate(top)], r=0.26)
            disc(m, "Telha", gold, 0.33, (MID + s * (xf + 0.13), top[0][1] + 0.06 + lift(z), z), "X" if s > 0 else "-X", segments=8, **METAL)
    ry = eave + 0.24 + 1.72
    loft(m, "Telhado", tile, [[(MID + x, ry + y + lift(z), z) for x, y in ((0.36, -0.1), (0.3, 0.42), (-0.3, 0.42), (-0.36, -0.1))] for z in zs])
    loft(m, "Cumeeira", gold, [[(MID + x, ry + y + lift(z), z) for x, y in ((0.4, 0.4), (0.24, 0.62), (-0.24, 0.62), (-0.4, 0.4))] for z in zs], **METAL)
    for s in SIDES:
        z = s * HALF
        gable = [(x * 1.06, y + 0.16 + lift(z)) for x, y in top] + [(-x * 1.06, y + 0.16 + lift(z)) for x, y in top[-2::-1]]
        gable += [(-x * 0.98, y - 0.36 + lift(z)) for x, y in top] + [(x * 0.98, y - 0.36 + lift(z)) for x, y in top[-2::-1]]
        m.prism("Cumeeira", gold, gable, 0.34, pos=(MID, 0, z), plane="XY", **METAL)
        flame(m, "Cumeeira", gold, [(MID, ry + lift(z) - 0.2, z - s * 0.9), (MID, ry + lift(z) + 0.62, z - s * 0.1), (MID, ry + lift(z) + 0.98, z + s * 0.72)], 0.5, 0.5, up=(1, 0, 0), shape=((0.0, 0.9), (0.3, 1.0), (0.7, 0.55), (1.0, 0.0)), n=2, **METAL)
    # os caibros debaixo do beiral
    for k in range(-6, 7):
        z = step * (k + 0.5) if k < 6 else None
        if z is not None:
            m.box("Caibro", red, (1.2, 0.2, 0.3), (MID + 1.42, eave - 0.1 + lift(z), z))

    # as lanternas de papel nas pontas do telhado: o vidro fosco, a lâmpada acesa dentro, os aros e o pingente
    for s, label in ((1, "LanternaE"), (-1, "LanternaD")):
        q = Sub(m, (MID, 0, s * 6.75), label=label)
        q.cylinder("L", black, 3.0, 0.07, pos=(0, 10.9, 0), segments=4)
        q.lathe("L", black, [(0.66, 10.58), (0.78, 10.76), (0.66, 11.02), (0.12, 11.3)], segments=8)
        q.lathe("L", paper, [(0.6, 7.98), (1.04, 8.5), (1.18, 9.35), (1.04, 10.2), (0.62, 10.7)], segments=10, **GLASS)
        for y, r in ((8.5, 1.04), (9.35, 1.18), (10.2, 1.04)):
            q.add("L", red, shape_band, lp.place((0, y, 0)), profile=[(r - 0.03, -0.09), (r + 0.07, 0.0), (r - 0.03, 0.09)], segments=10)
        q.lathe("L", black, [(0.0, 7.36), (0.62, 7.56), (0.78, 7.8), (0.6, 8.06)], segments=8)
        q.sphere("L", lamp, 0.66, pos=(0, 9.3, 0), scale=(1, 1.25, 1), segments=8, rings=4, **NEON)
        q.lathe("L", red, [(0.0, 6.3), (0.26, 6.3), (0.1, 7.46)], segments=5)

    # as espadas cruzadas na frente do telhado, presas pelo brasão da flor
    at = (0.0, 12.6)
    for s, x in ((1, -2.82), (-1, -3.16)):  # o cabo da da frente para antes do placar dos mini-jogos (x -2,4)
        katana(m, at, 38, 9.9, s, steel, white, gold, tile, white, x)
    crest = seated(m, (-2.62, at[1], 0), (1, 0, 0))
    crest.lathe("Brasao", gold, [(1.2, -0.6), (1.42, -0.2), (1.42, 0.1), (1.24, 0.24), (1.12, 0.08)], rot=(0, 0, -90), segments=18, **METAL)
    blossom(m, white, (-2.5, at[1], 0), (1, 0, 0), 1.02, gold, "Brasao", deep=0.1, high=0.24, **METAL)
    disc(m, "Brasao", red, 1.2, (-2.53, at[1], 0), "X", segments=18)
    m.box("Vulto", black, (0.9, 1.0, 1.0), (-3.4, at[1] - 0.1, 0))

    # os corrimãos: o guarda-corpo da ponte
    path = [(4.55, 2.32), (3.4, 2.62), (1.6, 3.2), (-0.6, 3.95), (-2.8, 4.75), (-5.0, 5.6)]
    high, way = e.rails(red, line=path, r=0.42, segments=9)
    for s in SIDES:
        z = s * RAIL
        m.tube("Travessa", red, curve([(x, y - 1.35 - 0.08 * k, z) for k, (x, y) in enumerate(path)], n=1), 0.2, segments=6, cap_rings=1)
        for x in (1.9, -0.55, -3.0):
            m.cylinder("Poste", black, high(x) - 0.6, 0.27, pos=(x, 0.6 + (high(x) - 0.6) / 2, z), segments=8)
            band(m, "Argola", gold, (x, high(x), z), way(x), 0.42, 0.5, thick=0.15, segments=9, kind="round", **METAL)
        # o poste da ponta, com a cebola de ouro
        x = 4.56
        m.lathe("Braco", black, [(0.62, 0.0), (0.62, 0.5), (0.46, 0.62), (0.46, 2.72), (0.4, 2.8)], pos=(x, 0, z), segments=12)
        for y in (0.74, 2.3):
            hoop(m, "Argola", gold, (x, y, z), 0.46, 0.26, thick=0.1, segments=10, **METAL)
        m.lathe("Cebola", gold, [(0.54, 2.72), (0.54, 2.9), (0.3, 3.02), (0.5, 3.34), (0.48, 3.62), (0.24, 3.94), (0.0, 4.3)], pos=(x, 0, z), segments=12, **METAL)

    # as costas, para a praça: a caixa de laca com a moldura de ouro, as bainhas cruzadas e o brasão
    out = e.back(black, red, high=6.6)
    for s in SIDES:
        a = math.radians(40)
        p = lambda t, x: (x, 3.75 + t * math.cos(a), s * (t * math.sin(a) + 0.02 * t * t))  # noqa: E731
        x = out - 0.24 - (0.26 if s > 0 else 0.0)
        pts = [p(t, x) for t in (-4.0, -2.0, 0.0, 2.0, 4.0)]
        m.tube("Costas", tile, pts, [0.3, 0.34, 0.36, 0.38, 0.38], segments=8, cap_rings=1)
        for t in (-3.8, 1.9, 3.9):
            q = lp.Vector(p(t + 0.1, x)) - lp.Vector(p(t - 0.1, x))
            band(m, "Argola", gold, p(t, x), tuple(q), 0.36, 0.5, thick=0.13, segments=8, kind="round", **METAL)
    back = seated(m, (out - 0.88, 3.75, 0), (-1, 0, 0))
    back.lathe("Costas", gold, [(1.4, -0.8), (1.62, -0.1), (1.62, 0.12), (1.44, 0.26), (1.3, 0.1)], rot=(0, 0, -90), segments=18, **METAL)
    disc(m, "Costas", tile, 1.4, (out - 0.99, 3.75, 0), "-X", segments=18)
    blossom(m, white, (out - 1.02, 3.75, 0), (-1, 0, 0), 1.18, gold, "Costas", deep=0.1, high=0.24, **METAL)

    # as flores de cerejeira que caíram
    rnd = lp.random.Random(11)
    for s in SIDES:
        for x, y, z, r in ((3.0, 0.93, 3.6, 0.3), (2.1, 0.93, 3.05, 0.24), (0.7, 0.93, 3.75, 0.32), (-1.9, 0.93, 3.62, 0.3), (-3.6, 0.93, 3.9, 0.34), (-3.9, 0.93, 3.1, 0.26)):
            blossom(m, pink, (x, y, s * z), (rnd.uniform(-0.2, 0.2), 1, rnd.uniform(-0.2, 0.2)), r, white, spin=rnd.uniform(0, 72))
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 12


def shard(m, tones, p, way, tall, r, sides=6, seed=0, label="Cristal", light=(0.28, 0.42, 0.86), base=0.7, tip=0.3, root=False, **mat):
    """Um cristal de gelo que nasce em `p` e cresce para `way`: o prisma torto que engorda e fecha numa ponta fora do centro. Cada face leva o tom de
    `tones` (branco, claro, médio, escuro) conforme o lado para onde olha; um tom só pinta tudo."""
    rnd = lp.random.Random(seed)
    at = aim(p, way) @ lp.place(rot=(0, 0, -90)) @ lp.place(rot=(0, rnd.uniform(0, 60), 0))
    wob = [rnd.uniform(0.86, 1.12) for _ in range(sides)]
    rows = []
    for t, q in ((0.0, base), (0.24, 1.0), (1 - tip, 0.88)):
        ring = []
        for k in range(sides):
            a = -2 * math.pi * k / sides
            y = tall * (t + (0.1 * tip * math.sin(a * 2 + seed) if t > 0.5 else 0))
            ring.append(at @ lp.Vector((r * q * wob[k] * math.cos(a), y, r * q * wob[k] * math.sin(a))))
        rows.append(ring)
    top = at @ lp.Vector((r * rnd.uniform(-0.3, 0.3), tall, r * rnd.uniform(-0.3, 0.3)))
    faces = [(a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]) for a, b in zip(rows, rows[1:]) for k in range(sides)]
    faces += [(rows[-1][k], rows[-1][(k + 1) % sides], top) for k in range(sides)]
    if root:
        faces.append(tuple(rows[0][::-1]))
    sun = lp.Vector(light).normalized()
    groups = {}
    for f in faces:
        d = (f[1] - f[0]).cross(f[2] - f[0]).normalized().dot(sun)
        tone = 0 if d > 0.4 else 1 if d > -0.35 else 2
        groups.setdefault(0 if len(tones) == 1 else tone + (len(f) > 3), []).append(f)  # a ponta é um tom mais clara: é o gelo fino

    def some(bm, faces):
        for f in faces:
            bm.faces.new([bm.verts.new(v) for v in f])
        lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for k, fs in groups.items():
        raw(m, label, tones[k], some, None, mat.get("material", ""), faces=fs)


def icicle(m, color, p, tall, r, label="Pingente", segments=5):
    m.lathe(label, color, [(0.0, -tall), (r * 0.42, -tall * 0.52), (r, 0.0), (0.0, 0.1)], pos=p, segments=segments)


def shape_flake(bm, r, w, high):
    """O floco de neve, olhando para +Y: seis braços com dois pares de galhos, tudo de crista alta no meio."""
    def bar(a, b, wa, wb):
        a, b = lp.Vector((a[0], 0, a[1])), lp.Vector((b[0], 0, b[1]))
        side = (b - a).normalized().cross(lp.Vector((0, 1, 0)))
        end = b + (b - a).normalized() * wb
        up = lp.Vector((0, high, 0))
        for f in SIDES:
            q = [bm.verts.new(v) for v in (a + side * wa, b + side * wb, end, b - side * wb, a - side * wa)]
            t0, t1 = bm.verts.new(a + up * f), bm.verts.new(b + up * f * 0.8)
            fs = [(q[0], q[1], t1, t0), (q[1], q[2], t1), (q[2], q[3], t1), (q[3], q[4], t0, t1)]
            for g in fs:
                bm.faces.new(g if f > 0 else g[::-1])
    for k in range(6):
        a = math.pi * k / 3
        d, n = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        bar((0, 0), (d[0] * r * 0.94, d[1] * r * 0.94), w, w * 0.62)
        for t, q in ((0.4, 0.3), (0.68, 0.24)):
            for s in SIDES:
                p = (d[0] * r * t, d[1] * r * t)
                bar(p, (p[0] + (d[0] * 0.62 + n[0] * s * 0.8) * r * q, p[1] + (d[1] * 0.62 + n[1] * s * 0.8) * r * q), w * 0.66, w * 0.46)


def snow(m, color, p, size, seed=0, label="Neve"):
    """Um montinho de neve fofa."""
    m.blob(label, color, 1.0, pos=p, scale=size, subdivisions=2, lumps=0.05, seed=seed)


def gelo():
    """O trono de gelo: o leque de cristais gigantes faz a coroa, com o floco de neve enorme girando no meio, a neve em cima de tudo e os pingentes. Os
    corrimãos são de gelo, com neve em cima e um buquê de cristais na ponta. Atrás, o saco de dinheiro que congelou dentro do bloco."""
    navy, deep, ice, pale = c(18, 30, 92), c(48, 72, 206), c(74, 158, 250), c(206, 240, 255)
    white, glass, glow = c(250, 253, 255), c(140, 218, 255), c(36, 140, 190)
    sack, gold = c(196, 142, 84), c(255, 200, 60)
    flake = (-3.95, 12.0, 0)
    e = Tema(12, far=3000, movers={"Floco": (flake, (1, 0, 0))}, keep=("Cristal", "Vidro"))
    m = e.m
    tri = (white, pale, ice, deep)
    e.deck(deep, navy, pale, ice, hub_mat={})
    e.arch(ice, [(4.1, 0.0, 0.3), (4.3, 4.6, 0.3), (4.0, 7.7, 0.4), (2.6, 9.1, 0.4)], depth=1.6, bevel=0.22, segments=1, steps=1)
    e.hollow(navy)
    e.screen(navy, pale)
    e.motor(deep, pale)
    e.skirt(deep, pale)
    rnd = lp.random.Random(12)
    for k in range(9):  # as rachaduras claras da lona
        x, z = 4.4 - 1.0 * k, rnd.uniform(-1.6, 1.6)
        pts = [(x, z), (x - 0.5, z + rnd.uniform(-0.5, 0.5)), (x - 0.9, z + rnd.uniform(-0.6, 0.6))]
        rows = [[(a, e.top + 0.02, b + w) for w in (0.05 - 0.02 * i, -0.05 + 0.02 * i)] for i, (a, b) in enumerate(pts)]
        raw(m, "Neve", pale, shape_ribbon, None, rows=rows)

    # a coroa: os cristais grandes são de vidro, com o miolo opaco dentro; os pequenos preenchem o pé
    big = ((1.0, 8.6, 6, 8.4, 1.15, -0.45), (2.3, 8.3, 20, 8.9, 1.25, -0.1), (3.3, 7.8, 40, 7.3, 1.1, 0.15), (3.6, 7.0, 63, 5.4, 0.92, 0.0))
    small = ((1.7, 8.7, 27, 3.7, 0.52, 0.75), (2.9, 8.2, 47, 3.4, 0.5, 0.75), (3.7, 7.1, 78, 3.2, 0.5, 0.65), (0.0, 8.7, 0, 5.4, 0.8, -0.9), (1.9, 8.6, 30, 4.4, 0.6, -0.95), (3.2, 7.6, 58, 3.6, 0.55, -0.8))
    for s in SIDES:
        for k, (z, y, deg, tall, r, x) in enumerate(big):
            a = math.radians(deg)
            way, p = (0.03 * (-1) ** k, math.cos(a), s * math.sin(a)), (MID + x, y, s * z)
            shard(m, (glass,), p, way, tall, r, seed=k + 3, label="Vidro", **GLASS)
            shard(m, tri, p, way, tall * 0.94, r * 0.8, seed=k + 3)
            if k in (1, 2):  # a luz fria por dentro: o miolo aceso aparece na fresta entre dois cristais
                q = lp.Vector(p) + lp.Vector((0.95, 0, -0.5 * s))
                shard(m, (glow,), tuple(q), way, tall * 0.55, r * 0.4, seed=k + 8, sides=5, label="Luz", **NEON)
        for k, (z, y, deg, tall, r, x) in enumerate(small):
            if z == 0 and s < 0:
                continue
            a = math.radians(deg)
            shard(m, tri, (MID + x, y, s * z), (0.05 if x > 0 else -0.05, math.cos(a), s * math.sin(a)), tall, r, seed=k + 20, sides=5)

    # os pilares: feixes de cristal encostados no arco, na frente e atrás
    for s in SIDES:
        for k, (x, z, tall, r, lean) in enumerate(((0.72, 3.05, 7.9, 0.5, 0.0), (0.66, 3.75, 6.6, 0.62, 0.03), (0.3, 4.3, 5.2, 0.6, 0.06), (-0.72, 3.2, 7.6, 0.55, 0.0), (-0.66, 3.95, 6.2, 0.66, 0.05))):
            shard(m, tri, (MID + x, 0.1, s * z), (0.02 if x > 0 else -0.02, 1, s * lean), tall, r, seed=k + 50 + (s > 0), label="Pilar", tip=0.2)
        for k, (z, tall) in enumerate(((0.55, 1.5), (1.55, 1.9), (2.5, 2.3))):  # os cristais da testa do arco, em volta do floco
            shard(m, tri, (FRONT + 0.05, 7.95, s * z), (0.16, 1, s * (0.1 + 0.12 * k)), tall, 0.36, seed=k + 60, sides=5, label="Pilar")

    # a neve em cima do arco e os pingentes da beirada
    for x, y, z, w in ((0.35, 9.15, 0.0, (0.95, 0.42, 1.7)), (0.35, 8.95, 2.0, (0.9, 0.4, 1.1)), (0.35, 8.95, -2.0, (0.9, 0.4, 1.1)), (0.3, 8.1, 3.5, (0.85, 0.4, 0.9)), (0.3, 8.1, -3.5, (0.85, 0.4, 0.9))):
        snow(m, white, (MID + x, y, z), w, seed=int(z * 3) + 9)
    for k, (z, tall) in enumerate(((0.35, 0.9), (0.95, 0.6), (1.6, 1.05), (2.2, 0.7), (2.75, 1.3), (3.3, 0.8), (3.8, 1.5))):
        for s in SIDES:
            icicle(m, pale, (FRONT + 0.12, 8.75 - 0.32 * max(0, z - 2.2), s * z), tall, 0.17)
            icicle(m, pale, (BACK - 0.12, 8.75 - 0.32 * max(0, z - 2.2), s * z), tall * 1.2, 0.18)

    # o floco gigante, no eixo de gelo
    f = Sub(m, flake, (0, 0, -90), label="Floco")
    f.add("F", white, shape_flake, r=2.6, w=0.3, high=0.3)
    f.lathe("F", ice, [(0.0, -0.42), (0.5, -0.26), (0.5, 0.26), (0.28, 0.42), (0.0, 0.42)], segments=6)
    capsule_between(m, "Vulto", deep, (MID, flake[1], 0), (flake[0], flake[1], 0), 0.3, segments=6, rings=1)

    # os corrimãos: a barra de gelo com a neve em cima, os pingentes e o buquê de cristais
    path = [(4.3, 1.9), (3.3, 2.45), (1.6, 3.2), (-0.6, 3.95), (-2.8, 4.7), (-5.0, 5.5)]
    high, way = e.rails(ice, line=path, r=0.44, segments=6)
    for s in SIDES:
        z = s * RAIL
        xs = (3.6, 2.6, 1.5, 0.3, -0.9, -2.1, -3.3, -4.5)
        m.tube("Neve", white, [(x, high(x) + 0.2, z) for x in xs], [0.24, 0.46, 0.36, 0.48, 0.38, 0.5, 0.4, 0.44], segments=9, cap_rings=1)
        for k, x in enumerate((2.3, 1.2, 0.2, -1.1, -2.2, -3.4)):
            icicle(m, pale, (x, high(x) - 0.34, z), (0.7, 1.1, 0.6, 1.2, 0.8, 1.3)[k], 0.16)
        for k, (dx, dz, wx, wz, tall, r) in enumerate(((0.0, 0.0, 0.12, 0.05, 3.0, 0.52), (-0.35, 0.5, -0.1, 0.42, 2.0, 0.36), (0.35, 0.35, 0.5, 0.3, 1.8, 0.34), (0.3, -0.4, 0.42, -0.28, 1.6, 0.32))):
            shard(m, tri, (4.35 + dx, 0.2, z + s * dz), (wx, 1, s * wz), tall, r, seed=k + 40, sides=6)
        snow(m, white, (4.35, 0.16, z), (1.15, 0.42, 1.0), seed=5)
        # a neve do chão e os cristais que nascem no pé do arco
        for x, w in ((2.1, (1.2, 0.34, 0.7)), (-0.4, (1.4, 0.42, 0.75)), (-3.0, (1.3, 0.5, 0.85))):
            snow(m, white, (x, 0.62, s * 3.75), w, seed=int(x * 7) + 60)
        shard(m, tri, (-4.2, 0.2, s * 4.3), (0.18, 1, s * 0.16), 3.4, 0.55, seed=71, sides=6)
        shard(m, tri, (-3.5, 0.2, s * 4.55), (0.4, 1, s * 0.1), 2.0, 0.38, seed=72, sides=5)

    # as costas, para a praça: o saco de dinheiro congelado no bloco
    out = e.back(deep, navy, high=6.6, wide=5.8)
    x, y = out - 0.55, 3.3
    q = Sub(m, (x, y - 1.75, 0), scale=(0.62, 1.0, 1.0))
    q.lathe("Saco", sack, [(0.7, 0.0), (1.36, 0.35), (1.6, 1.1), (1.42, 1.95), (0.8, 2.6), (0.46, 2.86), (0.74, 3.3), (0.6, 3.42)], segments=14)
    q.add("Saco", gold, shape_band, lp.place((0, 2.84, 0)), profile=[(0.44, -0.2), (0.62, 0.0), (0.44, 0.2)], segments=12)
    m.text("Saco", gold, "$", 2.3, 0.16, pos=(x - 1.02, y - 0.65, 0), rot=(0, 90, 0))
    soft(m, "Vidro", glass, (1.7, 5.3, 4.6), (out - 0.75, y + 0.1, 0), 0.9, plane="ZY", bevel=0.4, segments=1, steps=1, **GLASS)
    for z, w in ((0.0, (0.9, 0.36, 1.3)), (1.5, (0.8, 0.32, 0.9)), (-1.5, (0.8, 0.32, 0.9))):
        snow(m, white, (out - 0.6, 6.05 - abs(z) * 0.06, z), w, seed=int(z * 5) + 80)
        snow(m, white, (out - 1.2, 0.25, z * 1.3), (0.9, 0.42, 1.2), seed=int(z * 5) + 90)
    for s in SIDES:
        shard(m, tri, (out - 0.6, 0.15, s * 2.7), (-0.25, 1, s * 0.3), 3.4, 0.55, seed=95)
        shard(m, tri, (out - 1.1, 0.15, s * 2.2), (-0.5, 1, s * 0.12), 1.9, 0.4, seed=96, sides=5)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 14


def frame(p, lean, roll):
    """O quadro de um anel de planeta em `p`: o Y dele é o eixo, inclinado `lean` graus para quem corre e `roll` graus para o lado."""
    return lp.place(p) @ lp.place(rot=(roll, 0, 0)) @ lp.place(rot=(0, 0, -lean))


def axis_of(lean, roll):
    v = frame((0, 0, 0), lean, roll) @ lp.Vector((0, 1, 0))
    return (v.x, v.y, v.z)


def shape_ribbon(bm, rows):
    """Uma fita chapada: cada linha tem os dois lados dela. A frente é a de quem vê o primeiro lado à esquerda de quem anda."""
    vs = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(vs, vs[1:]):
        bm.faces.new((a[0], a[1], b[1], b[0]))


def spark(m, label, color, p, r, way=(0, 1, 0), turn=0.0, **mat):
    """A estrelinha de quatro pontas, chapada, olhando para `way`."""
    line = []
    for k in range(8):
        a, q = math.pi * k / 4, r if k % 2 == 0 else r * 0.3
        line.append((0, q * math.cos(a), q * math.sin(a)))

    def star4(bm):
        bm.faces.new([bm.verts.new(v) for v in line])
    raw(m, label, color, star4, aim(p, way, up=(0, 1, 0) if abs(way[1]) < 0.9 else (1, 0, 0)) @ lp.place(rot=(turn, 0, 0)), mat.get("material", ""))


def globe(m, color, stripes, r, at, segments=18, rings=10, label="Planeta"):
    """O planeta de faixas: `stripes` = {número da faixa (de baixo para cima): cor}; as outras são da cor de base."""
    q = Sub(m)
    q.at = at
    for k in range(rings):
        a, b = (math.pi * (k + d) / rings - math.pi / 2 for d in (0, 1))
        band_ = [(r * math.cos(a), r * math.sin(a)), (r * math.cos(b), r * math.sin(b))]
        paint_ = stripes.get(k, color)
        if k in (0, rings - 1):
            q.lathe(label, paint_, [(max(0.0, x) if abs(x) > 1e-6 else 0.0, y) for x, y in band_], segments=segments)
        else:
            raw(q, label, paint_, shape_band, profile=band_, segments=segments)


def galaxia():
    """A nave: os dois foguetes são as colunas do arco e, em cima, o planeta gigante no berço de ouro, com o anel inclinado que gira para um lado e o aro
    das luas que gira para o outro. Os corrimãos acabam em dois planetinhas. Atrás, a escotilha com a galáxia em espiral. O fogo só acende com alguém
    correndo."""
    night, white, gold, violet = c(38, 28, 92), c(246, 246, 255), c(255, 196, 70), c(120, 66, 226)
    rose, peach, cyan, lilac = c(236, 70, 178), c(255, 150, 120), c(58, 200, 232), c(196, 164, 255)
    fire, core = c(226, 96, 20), c(236, 186, 60)
    planet, lean, roll, lean2, roll2 = (MID, 14.35, 0), 30, 17, -20, -24
    e = Tema(14, far=3000, movers={"Anel": (planet, axis_of(lean, roll)), "Orbita": (planet, axis_of(lean2, roll2))}, hides=("Fogo",), keep=("Foguete", "Planeta", "Berco"))
    m = e.m
    e.deck(night, night, gold, gold, rail_mat=METAL)
    e.hollow(night)
    e.screen(night, gold, **METAL)
    e.motor(violet, night)
    e.skirt(night, gold, METAL)
    rnd = lp.random.Random(14)
    for k in range(16):  # as estrelas da lona
        spark(m, "Estrela", (white, lilac)[k % 2], (4.6 - 0.56 * k, e.top + 0.02, rnd.uniform(-1.9, 1.9)), rnd.uniform(0.14, 0.3), turn=rnd.uniform(0, 90))

    # o arco da nave, entre os foguetes, com o friso de ouro e as estrelas
    e.arch(night, [(3.55, 0.0, 0.2), (3.55, 7.3, 0.7), (2.85, 8.9, 0.9), (1.75, 10.0, 0.6)], depth=1.7, bevel=0.14, segments=1, steps=3)
    line = [(3.14, 7.2), (2.96, 7.95), (2.62, 8.7), (2.2, 9.3), (1.62, 9.72)]
    for x in (FRONT + 0.12, BACK - 0.12):
        m.sweep("Friso", gold, [(x, y, z) for z, y in line] + [(x, y, -z) for z, y in line[::-1]], 0.11, segments=5, **METAL)
        way = (1 if x > MID else -1, 0, 0)
        for z, y, r in ((0, 8.62, 0.62), (1.25, 8.35, 0.36), (-1.25, 8.35, 0.36), (2.15, 7.75, 0.26), (-2.15, 7.75, 0.26)):
            spark(m, "Estrela", white, (x + 0.05 * way[0], y, z), r, way)

    # os dois foguetes
    for s in SIDES:
        q = Sub(m, (MID + 0.1, 0, s * 3.98))
        q.lathe("Foguete", white, [(0.78, 2.2), (1.0, 3.1), (1.1, 5.0), (1.06, 7.4), (0.88, 9.3)], segments=14)
        q.lathe("Foguete", violet, [(0.88, 9.26), (0.74, 10.3), (0.46, 11.4), (0.16, 12.2)], segments=14)
        q.lathe("Bico", gold, [(0.18, 12.12), (0.2, 12.26), (0.07, 12.4), (0.0, 13.0)], segments=6, **METAL)
        q.lathe("Faixa", violet, [(0.72, 1.98), (0.86, 2.3), (1.03, 3.16)], segments=14)
        for y, r in ((3.2, 1.02), (9.22, 0.89)):
            hoop(q, "Argola", gold, (0, y, 0), r, 0.3, thick=0.1, segments=12, **METAL)
        for y, r, high_ in ((8.55, 0.955, 0.24), (4.3, 1.07, 0.5)):  # as faixas pintadas
            q.add("Faixa", violet, shape_band, lp.place((0, y, 0)), profile=[(r + 0.015, -high_ / 2), (r + 0.01, high_ / 2)], segments=14)
        q.lathe("Bocal", gold, [(0.42, 2.1), (0.44, 1.8), (0.7, 1.3), (0.3, 1.7)], segments=10, **METAL)
        for turn in (45, 135, 225, 315):  # as aletas, que também são os pés
            f = Sub(q, (0, 0, 0), (0, turn, 0))
            rows = ((4.7, 0.8, 0.98, 0.1), (3.1, 0.8, 1.64, 0.17), (1.35, 1.1, 1.98, 0.15), (0.12, 1.6, 2.02, 0.12))  # (altura, de, até, meia grossura)
            loft(f, "Foguete", violet, [[(a, y, -w), (b, y, -w * 0.45), (b, y, w * 0.45), (a, y, w)] for y, a, b, w in rows])
        for way in (1, -1):  # as escotilhas
            for y, r in ((7.6, 0.44), (6.1, 0.3)):
                w = seated(q, (way * (1.0 if y > 7 else 1.04), y, 0), (way, 0.03, 0))
                w.add("Escotilha", gold, shape_band, lp.place(rot=(0, 0, -90)), "Metal", profile=[(r * 1.36, -0.06), (r * 1.2, 0.18), (r * 0.94, 0.1)], segments=12)
                w.dome("Escotilha", cyan, r, 0.16, rot=(0, 0, -90), segments=10, rings=2)
        for r, high, color in ((0.52, 1.5, fire), (0.3, 1.1, core)):
            q.lathe("Fogo", color, [(0.0, 1.7 - high), (r * 0.6, 1.7 - high * 0.62), (r, 1.7 - high * 0.2), (r * 0.7, 1.7)], segments=6, **NEON)

    # o berço de ouro e o planeta
    m.lathe("Berco", gold, [(1.55, 9.9), (0.98, 10.4), (0.56, 11.0), (0.98, 11.65), (1.74, 12.5), (1.5, 12.52)], pos=(MID, 0, 0), segments=14, **METAL)
    globe(m, violet, {2: rose, 3: peach, 5: rose, 6: lilac, 9: rose}, 2.45, frame(planet, lean, roll), segments=26, rings=12, label="Mundo")
    globe(m, violet, {1: rose, 2: peach, 3: lilac, 4: rose}, 2.2, frame(planet, lean, roll), segments=11, rings=6)  # o miolo: o que se vê de longe
    ring = Sub(m, label="Anel")
    ring.at = frame(planet, lean, roll)
    for color, line, mat in ((gold, [(3.16, 0.0), (3.4, 0.11), (3.66, 0.0), (3.4, -0.11)], METAL), (lilac, [(3.76, 0.0), (4.2, 0.1), (4.74, 0.0), (4.2, -0.1)], {}),
                             (cyan, [(4.84, 0.0), (5.02, 0.07), (5.2, 0.0), (5.02, -0.07)], {})):
        ring.add("A", color, shape_hoop_, None, mat.get("material", ""), profile=line, segments=24)
    for k in range(5):  # as pedras de gelo do anel: mostram que ele gira
        a = 2 * math.pi * k / 5 + 0.3
        ring.blob("A", white, (0.36, 0.26, 0.32, 0.22, 0.3)[k], pos=(4.2 * math.cos(a), 0.12, 4.2 * math.sin(a)), subdivisions=1, lumps=0.2, seed=k)
    for a in (0, 120, 240):  # os fios que prendem os anéis no planeta
        t = math.radians(a)
        ring.box("A", gold, (2.6, 0.05, 0.13), (3.65 * math.cos(t), 0, -3.65 * math.sin(t)), (0, a, 0), **METAL)
    orbit = Sub(m, label="Orbita")
    orbit.at = frame(planet, lean2, roll2)
    orbit.torus("O", gold, 5.42, 0.085, segments=27, tube_segments=3, **METAL)
    for a, r, color in ((20, 0.54, cyan), (150, 0.38, peach), (262, 0.45, white)):  # penduradas por fora do aro: o anel do planeta passa por dentro
        t = math.radians(a)
        orbit.sphere("O", color, r, pos=((5.4 + r) * math.cos(t), 0, (5.4 + r) * math.sin(t)), segments=8, rings=5)

    # os corrimãos brancos, com o planetinha de anel na ponta
    path = [(4.5, 2.1), (3.5, 2.54), (2.5, 2.92), (1.5, 3.27), (0.5, 3.62), (-0.6, 3.99), (-1.7, 4.36), (-2.8, 4.75), (-3.7, 5.08), (-5.0, 5.6)]
    high, way = e.rails(white, line=path, r=0.42, segments=12, n=1, label="Corrimao")
    e.rails(white, line=path, r=0.36, segments=5, n=1, label="Vulto")  # o miolo: o que se vê de longe
    for s in SIDES:
        z = s * RAIL
        for x in (2.5, 0.1, -2.6):
            band(m, "Argola", gold, (x, high(x), z), way(x), 0.42, 0.5, thick=0.15, segments=9, **METAL)
        z = s * (RAIL + 0.18)  # a ponta fica um tico para fora: mais para dentro, o anel tapa a lona nos mini-jogos
        m.lathe("Vulto", night, [(0.3, 1.4), (0.48, 2.2), (0.5, 2.9), (0.0, 3.2)], pos=(4.5, 0, z), segments=7)  # de longe, o miolo do planetinha
        m.lathe("Vulto", night, [(0.82, 0.0), (0.82, 0.3), (0.62, 0.46), (0.4, 0.9), (0.36, 1.5)], pos=(4.5, 0, z), segments=8)
        m.lathe("Pe", gold, [(0.34, 1.46), (0.6, 1.72), (0.76, 2.1), (0.66, 2.12)], pos=(4.5, 0, z), segments=14, **METAL)
        at = frame((4.5, 2.72, z), -12, 20 * s)
        globe(m, cyan, {1: white, 3: violet}, 0.72, at, segments=12, rings=6, label="Mundo")
        g = Sub(m)
        g.at = at
        g.add("Mundo", rose, shape_hoop_, profile=[(0.8, 0.0), (0.92, 0.09), (1.03, 0.0), (0.92, -0.09)], segments=16)

    # as costas, para a praça: a escotilha com a galáxia
    out = e.back(violet, night, high=6.8, wide=5.4)
    y = 3.75
    hatch = seated(m, (out - 0.02, y, 0), (-1, 0, 0))
    hatch.add("Escotilha", gold, shape_band, lp.place(rot=(0, 0, -90)), "Metal", profile=[(2.36, -0.1), (2.34, 0.2), (2.1, 0.3), (1.94, 0.0)], segments=22)
    for k in range(6):
        a = 2 * math.pi * k / 6
        hatch.lathe("Escotilha", white, [(0.12, 0.2), (0.0, 0.36)], pos=(0, 2.18 * math.cos(a), 2.18 * math.sin(a)), rot=(0, 0, -90), segments=6)
    for arm, color in enumerate((rose, cyan, rose, cyan)):
        rows = []
        for k in range(12):
            t = k / 11
            a = math.radians(90 * arm + 235 * t)
            r, w = 0.3 + 1.42 * t ** 0.85, 0.3 * (1 - t) ** 0.6 + 0.02
            rows.append([(0.1 - 0.03 * t, (r + d) * math.cos(a), (r + d) * math.sin(a)) for d in (-w * 0.5, w * 0.5)])
        raw(hatch, "Galaxia", color, shape_ribbon, None, rows=rows)
    hatch.dome("Galaxia", white, 0.42, 0.24, pos=(0.02, 0, 0), rot=(0, 0, -90), segments=10, rings=2)
    for k in range(14):
        a, r = rnd.uniform(0, 6.28), rnd.uniform(0.7, 1.75)
        spark(m, "Estrela", white, (out - 0.11, y + r * math.cos(a), r * math.sin(a)), rnd.uniform(0.09, 0.2), (-1, 0, 0), turn=rnd.uniform(0, 90))
    return e.done()


ALL = {4: fliperama, 5: neon, 8: toxica, 11: samurai, 12: gelo, 14: galaxia}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
