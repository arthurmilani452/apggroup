"""
EsteirasGuarda2: as esteiras tradicionais com guardião dos níveis 6 a 10 (ver o EsteirasGuarda.py): a arara, o touro bravo, o tatu-robô, o porco-cofre
e o boto de chapéu branco.

Rodar: python3 avenida/art/blender/build_all.py EsteirasGuarda2"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import lowpoly as lp  # noqa: E402
from Bases import METAL, NEON, rbox  # noqa: E402,F401
from Esteiras import soft  # noqa: E402
from EsteirasGuarda import IN, OUT, SIDES, TOP_IN, TOP_OUT, Guarda, aim, band, bolt, claw, eye, seated, stroke  # noqa: E402,F401
from EsteirasNovas import Sub, capsule_between, curve, disc  # noqa: E402,F401
from clay import Clay, egg, lay, paint, split, spot, spots  # noqa: E402,F401

c = lp.rgb


def crown(m, y, k, x=-5.2, turn=(0, 0, 0)):
    """O pedaço da cabeça: desenhada com o queixo em (-5.3, 7.4) e posta em cima do arco, do tamanho e no giro que precisar."""
    s = Sub(m)
    s.at = lp.place((x, y, 0), turn, scale=k) @ lp.place((5.3, -7.4, 0))
    return s


# ------------------------------------------------------------------------------------------------------------------------------------------- 6


PLUME = ((0.0, 0.62), (0.36, 0.94), (0.68, 1.0), (0.88, 0.74), (1.0, 0.0))  # a pena: em cada parte do comprimento, a parte da largura


def plume(root, tip, out, w, thick=0.17, lift=0.0, belly=0.0, shape=PLUME):
    """Uma pena: da raiz até a ponta, com a risca alta no meio e a ponta redonda. `out`: para onde o lado de fora olha. `lift`: a ponta levanta (parte do
    comprimento); `belly`: o meio estufa. (pontos, triângulos), dos dois lados."""
    root, tip, out = (np.array(v, float) for v in (root, tip, out))
    way = tip - root
    length = float(np.linalg.norm(way))
    way = way / length
    side = np.cross(way, out)
    side /= max(float(np.linalg.norm(side)), 1e-6)
    up = np.cross(side, way)
    points, faces = [], []
    for k, (t, part) in enumerate(shape):
        mid = root + way * length * t + up * length * (lift * t * t + belly * 4 * t * (1 - t))
        if part <= 0:
            points.append(mid)
            continue
        half = w * 0.5 * part
        points += [mid - side * half, mid + up * thick * (1 - 0.45 * t), mid + side * half]
    for k in range(len(shape) - 1):
        a, b = 3 * k, 3 * k + 3
        if shape[k + 1][1] > 0:
            faces += [(a, a + 1, b + 1), (a, b + 1, b), (a + 1, a + 2, b + 2), (a + 1, b + 2, b + 1), (a, b, b + 2), (a, b + 2, a + 2)]
        else:
            faces += [(a, a + 1, b), (a + 1, a + 2, b), (a, b, a + 2)]
    return np.array(points), np.array(faces)


def fan(m, label, color, rows, both=True, wide=None, **kw):
    """Várias penas: cada linha é (raiz, ponta, para fora, largura) e, se quiser, {o que muda}. `both`: a do outro lado também. `wide`: até onde elas vão
    para o lado abaixo de 6 studs (dali para cima, abre)."""
    for row in rows:
        points, faces = plume(*row[:4], **{**kw, **(row[4] if len(row) > 4 else {})})
        if wide is not None:
            points[:, 2] = np.minimum(points[:, 2], wide + 1.4 * np.maximum(points[:, 1] - 6.05, 0))
        for side in (False, True) if both else (False,):
            lay(m, label, color, points, faces, mirror=side)


def coat(m, clay, label, color, rows, x=-14.0, both=True, sink=0.1, out=0.16, **kw):
    """Penas assentadas nas costas: cada linha é (altura, z, comprimento, largura, quanto abre para o lado). A raiz é onde o raio que vem da praça toca a
    pele, e a pena desce por cima dela."""
    for y, z, length, w, open_ in rows:
        p = clay.hit((x, y, z), (1, 0, 0))
        n = clay.normal(p[None])[0]
        way = np.array((0.0, -1.0, open_))
        way = way - n * float(way @ n)
        way /= np.linalg.norm(way)
        q = clay.onto((p + way * length)[None])[0]
        fan(m, label, color, [(p - n * sink, q + clay.normal(q[None])[0] * out, n, w)], both=both and abs(z) > 0.02, **kw)


def eyelid(r, deep, cut, slant, wide=1.0, columns=8):
    """A pálpebra de cima meio fechada: o pedaço da meia bola do olho que fica acima de uma linha, com a beirada dobrada para dentro. `cut`: onde a linha
    passa (parte do raio), `slant`: quanto ela desce de um lado para o outro."""
    rows = []
    for k in range(columns + 1):
        a = math.pi * (k / columns - 0.5)
        z, rim = math.sin(a), math.cos(a)
        low = min(cut + slant * z, rim)
        rows.append([(deep * math.sqrt(max(0.0, 1 - y * y - z * z)) * r + push, y * r, z * r * wide) for y, push in ((low, -0.16 * r), (low, 0.03 * r), ((low + rim) / 2, 0.03 * r), (rim, -0.05 * r))])
    points = np.array([p for row in rows for p in row])
    faces = [t for k in range(columns) for j in range(3) for q in [4 * k + j] for t in ((q, q + 1, q + 5), (q, q + 5, q + 4))]
    return points, np.array(faces)


def gaze(m, clay, p, way, r, iris, liner, lid, pupil=0.55, wide=1.0, tilt=0.0, look=0.5, out=0.0, white=None, big=0.72, lids=None, slant=0.0, skin="Cabeca", glow=False, lid_mat=None, glint=c(255, 255, 255), segments=12):
    """Um olho redondo de cada lado, como o do EsteirasGuarda.eye, com a pupila redonda (`pupil`: a parte do olho que ela toma) e, com `lids`, a pálpebra de
    cima sempre um pouco fechada: a altura da beirada dela (parte do raio, 1 é aberta), com o canto de dentro mais baixo se `slant` for positivo."""
    at = clay.hit(p, way)
    n = clay.normal(at[None])[0]
    n = n * (1 - look) + np.array((look, 0.0, 0.0))
    for side in SIDES:
        s = Sub(m)
        s.at = aim((at[0], at[1], at[2] * side), (n[0], n[1], n[2] * side)) @ lp.place((out, 0, 0), (tilt * side, 0, 0))

        def bowl(label, color, size, x=0.0, y=0.0, z=0.0, deep=0.42, wide=1.0, seg=segments, rings=3, **mat):
            s.dome(label, color, size, size * deep, pos=(x, y, z), rot=(0, 0, -90), scale=(1, 1, wide), segments=seg, rings=rings, **mat)
        light = NEON if glow else {}
        bowl("Olho", liner, r * 1.17, x=-0.06, deep=0.3, wide=wide * 0.99, rings=2)
        if white is not None:
            bowl("Olho", white, r, deep=0.46, wide=wide)
            bowl("Olho", iris, r * big, x=0.17 * r, z=-0.05 * side, deep=0.5, **light)
        else:
            bowl("Olho", iris, r, deep=0.46, wide=wide, **light)
        bowl("Pupila", liner, r * pupil, x=0.27 * r if pupil < 0.7 else 0.2 * r, z=-0.06 * side, deep=0.42, seg=10, rings=2)
        bowl("Pupila", glint, r * 0.23, x=0.47 * r, y=r * 0.26, z=r * 0.24, deep=0.5, seg=7, rings=2)
        if lids is not None:
            lay(s, skin, lid, *eyelid(r * 1.12, 0.66, lids, slant * side, wide), **(lid_mat or {}))
        bowl("Palpebra", lid, r * 1.12, x=0.02, deep=0.68, wide=wide, seg=10, rings=2, **(lid_mat or {}))


def along(path, t):
    """O ponto a `t` (0 a 1) do caminho desenhado por pontos."""
    t = min(max(t, 0.0), 1.0) * (len(path) - 1)
    k = min(int(t), len(path) - 2)
    return path[k] + (path[k + 1] - path[k]) * (t - k)


def arara():
    """A arara: a cabeça vermelha de cara branca e bico de gancho em cima do arco, os pés agarrados na verga e as duas asas abertas: o braço de cada uma é o
    corrimão, e as penas descem dele em três faixas (vermelha, amarela e azul) até as pontas, que se abrem no chão. Do lado da praça, a capa de penas e
    a cauda comprida."""
    red, ruby, yellow, blue = c(238, 38, 46), c(200, 20, 42), c(255, 208, 40), c(28, 106, 238)
    navy, ivory, ink, white, grey = c(18, 34, 88), c(255, 230, 178), c(34, 32, 48), c(255, 248, 240), c(96, 98, 118)
    tail, tip = (-8.3, 3.8, 0), (3.0, 2.15, 3.62)
    e = Guarda(6, movers={"Rabo": (tail, (0, 1, 0)), "PontaE": (tip, (0, 0, 1)), "PontaD": ((tip[0], tip[1], -tip[2]), (0, 0, 1))}, keep=("Tela", "Bico", "Corpo", "Trilho"), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3440)
    m = e.m
    e.deck(navy, c(26, 28, 40), yellow, blue, hub_mat={})
    e.arch(blue, steps=3)
    e.arch(yellow, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.62, high=TOP_OUT - 0.5, r=1.2, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso")
    e.hollow(navy)
    e.screen(navy, yellow)
    e.motor(blue, yellow)
    for s in SIDES:
        soft(m, "Saia", blue, (8.6, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)

    # a cabeça
    top = crown(m, 8.1, 1.2)
    h = Clay(0.5)
    h.ball((-5.5, 10.3, 0), (2.25, 2.25, 2.45))
    h.ball((-4.7, 9.3, 1.35), (1.5, 1.4, 1.35), pair=True)
    h.ball((-3.9, 10.45, 0), (1.25, 1.2, 1.2))
    h.bone((-6.1, 9.8, 0), (-6.9, 6.8, 0), 1.75, 2.0, k=0.7, flat=(1, 1, 1.15))
    h.ball((-3.6, 10.4, 1.62), (0.8, 0.9, 0.8), k=0.3, cut=True, pair=True)
    h.slice((-5.3, 7.1, 0), (-0.1, -1, 0), k=0.1)
    face = egg((-3.6, 9.75, 1.6), (1.8, 1.65, 1.55), rot=(0, 0, -14), pair=True)
    paint(top, h, 590, ("Cabeca", red, ""), [("Cabeca", white, "", face)], cell=0.17)
    # o bico: o de cima, claro de ponta escura, faz o gancho na frente do de baixo, que está aberto
    u = Clay(0.25)
    u.line([(-4.4, 10.7, 0), (-3.1, 10.95, 0), (-1.95, 10.55, 0), (-1.2, 9.7, 0), (-1.0, 8.7, 0), (-1.2, 7.95, 0)], [1.05, 1.1, 0.98, 0.72, 0.42, 0.1], flat=(1, 1, 0.98))
    u.bone((-3.6, 9.85, 0.55), (-2.1, 9.6, 0.42), 0.55, 0.36, k=0.3, pair=True)
    pts, tris = u.skin(230, 0.13)
    pts, inner, outer = split(u, pts, tris, lambda q: q[..., 1] - 8.75 + 0.22 * (q[..., 0] + 1.0))
    lay(top, "Bico", ink, pts, inner)
    lay(top, "Bico", ivory, pts, outer)
    b = Clay(0.3)
    b.line([(-4.4, 8.75, 0), (-3.0, 8.1, 0), (-1.9, 7.95, 0)], [1.0, 0.86, 0.36])
    lay(top, "Bico", grey, *b.skin(100, 0.15))
    t = Clay(0.1)
    t.line([(-3.4, 9.0, 0), (-2.1, 8.9, 0)], [0.5, 0.36], flat=(1, 0.7, 1))
    lay(top, "Lingua", red, *t.skin(50, 0.13))
    spots(top, u, "Bico", ink, [((-3.1, 11.8, 0.66), 0.17)], out=0.02, sides=6, dome=1)
    gaze(top, h, (0.5, 10.4, 1.76), (-1, 0, 0.0), 0.8, yellow, ink, white, pupil=0.56, look=0.46, out=0.02, lids=0.3, slant=0.3, glint=white)
    # as linhas de peninhas da cara
    for k in range(3):
        for s in SIDES:
            stroke(top, h, "Risco", red, [(-2.75 - 0.12 * k, 9.32 - 0.44 * k, s * (1.7 + 0.1 * k)), (-3.3 - 0.1 * k, 9.1 - 0.44 * k, s * (2.35 + 0.05 * k)), (-4.4 - 0.1 * k, 9.1 - 0.42 * k, s * 2.8)], 0.075, n=2)
    # o topete, e as penas da nuca até a gola
    fan(top, "Cabeca", red, [((-5.2 - 0.25 * k, 12.2 - 0.06 * k, 0.34 * k), (-6.0 - 0.3 * k, 14.2 - 0.42 * k, 0.86 * k), (-1, 0.4, 0.1 * k), 1.0) for k in range(1, 3)], lift=0.1)
    fan(top, "Cabeca", ruby, [((-5.0, 12.2, 0), (-5.8, 14.4, 0), (-1, 0.3, 0), 1.05)], both=False, lift=0.1)
    coat(top, h, "Nuca", ruby, [(8.3, 0.0, 1.6, 1.3, 0), (8.3, 1.15, 1.6, 1.3, 0.12), (8.4, 2.1, 1.6, 1.2, 0.3)], out=0.34, belly=0.05)
    coat(top, h, "Nuca", red, [(9.4, 0.58, 1.6, 1.3, 0.05), (9.4, 1.65, 1.6, 1.3, 0.2), (9.5, 2.3, 1.5, 1.0, 0.3)], out=0.28, belly=0.05)
    coat(top, h, "Nuca", ruby, [(10.5, 0.0, 1.6, 1.25, 0), (10.5, 1.1, 1.5, 1.25, 0.15), (10.5, 2.0, 1.5, 1.1, 0.3)], out=0.24, belly=0.05)
    coat(top, h, "Nuca", red, [(11.5, 0.55, 1.5, 1.2, 0.1), (11.4, 1.5, 1.4, 1.1, 0.3)], out=0.2, belly=0.05)

    # as asas: o braço vermelho e as três faixas de penas, que saem do alto dele e caem para o lado
    arm = [(-6.0, 7.4, 3.1), (-4.9, 8.75, 4.05), (-3.2, 7.5, 3.85), (-1.2, 5.6, 3.6), (0.8, 3.95, 3.46), (2.4, 2.7, 3.48), (3.4, 1.95, 3.6)]
    size = [0.8, 1.02, 0.82, 0.68, 0.58, 0.5, 0.42]
    a = Clay(0.3)
    a.line(arm, size)
    pts, tris = a.skin(190, 0.16, mirror=False)
    for side in (False, True):
        lay(m, "Braco", red, pts, tris, mirror=side)
    ends = [(-7.5, 9.0, 7.9), (-5.8, 7.8, 8.6), (-4.2, 6.5, 6.9), (-2.3, 3.9, 5.5), (0.0, 1.75, 5.4), (2.1, 0.62, 5.4), (4.0, 0.5, 5.1)]
    line, thick, edge = np.array(curve(arm, n=6)), np.interp(np.linspace(0, 6, 37), range(7), size), np.array(curve(ends, n=6))

    def layer(count, t0, t1, u0, u1, w, high):
        rows = []
        for k in range(count):
            t = t0 + (t1 - t0) * k / (count - 1)
            p, q, way = along(line, t), along(edge, t), along(line, t + 0.03) - along(line, t - 0.03)
            n = np.cross(q - p, way)
            n = n / np.linalg.norm(n)
            n = n if n[1] + n[2] > 0 else -n
            p = p + n * float(along(thick, t)) * 0.75
            rows.append((p + (q - p) * u0 + n * high, p + (q - p) * u1 + n * high * 0.7, n, w))
        return rows
    fan(m, "Asa", blue, layer(11, 0.06, 0.92, 0.42, 1.0, 1.25, 0.0), belly=0.04, wide=5.44)
    fan(m, "Asa", yellow, layer(11, 0.04, 0.94, 0.2, 0.74, 1.2, 0.14), belly=0.05, wide=5.44)
    fan(m, "Asa", red, layer(11, 0.02, 0.96, -0.08, 0.46, 1.15, 0.28), belly=0.06, wide=5.44)
    # as peninhas do braço, em escama: a fileira de dentro mais escura, a de cima da cor da asa
    for deg, color, shift in ((-74, ruby, 0.5), (-22, red, 0.0)):
        scales = []
        for k in range(10):
            t = 0.17 + 0.078 * (k + shift)
            p, way, r = along(line, t), along(line, t + 0.03) - along(line, t - 0.03), float(along(thick, t))
            way = way / np.linalg.norm(way)
            up = np.array((-way[1], way[0], 0.0)) / math.hypot(way[0], way[1])
            n = up * math.cos(math.radians(deg)) + np.cross(way, up) * math.sin(math.radians(deg))
            scales.append((p + n * r * 0.9, p + way * 1.5 + n * (r + 0.05), n, r * 1.7))
        fan(m, "Escama", color, scales, thick=0.12, belly=0.03, shape=((0.0, 0.7), (0.62, 1.0), (0.86, 0.72), (1.0, 0.0)))
    # as pontas: quatro penas azuis abertas no chão, com a capinha amarela
    root = np.array(tip)
    for side, label in ((False, "PontaE"), (True, "PontaD")):
        for k, (deg, length) in enumerate(((-10, 2.7), (8, 2.9), (26, 2.75), (45, 2.4))):
            q = math.radians(deg)
            way = np.array((math.cos(q), -0.5, math.sin(q)))
            points, faces = plume(root + way * 0.2 + (0, 0.12 - 0.05 * k, 0), root + way * length, (0.3, 1, 0), 1.02, lift=0.1, belly=0.03)
            lay(m, label, blue, points, faces, mirror=side)
            points, faces = plume(root + way * 0.1 + (0, 0.3 - 0.05 * k, 0), root + way * length * 0.52 + (0, 0.2, 0), (0.3, 1, 0), 0.9, belly=0.04)
            lay(m, label, yellow, points, faces, mirror=side)

    # os pés agarrados na verga
    for s in SIDES:
        for z in (1.5, 2.1):
            m.tube("Pe", grey, [(-5.5, 8.4, s * 1.8), (-4.75, 8.52, s * z), (-4.36, 8.15, s * (z + 0.05)), (-4.4, 7.7, s * (z + 0.05))], [0.3, 0.32, 0.31, 0.26], segments=6, cap_rings=1)
            m.lathe("Garra", ink, [(0.2, 0.0), (0.12, 0.3), (0.0, 0.62)], pos=(-4.36, 7.72, s * (z + 0.05)), rot=(180, 0, 0), segments=6)

    # o corpo atrás do arco, a capa de penas e a cauda
    o = Clay(0.55)
    o.ball((-6.9, 5.8, 0), (1.95, 3.4, 2.8))
    o.ball((-6.8, 7.8, 0), (1.9, 2.0, 3.0))
    o.ball((-7.2, 3.6, 0), (1.9, 2.2, 2.1))
    o.bone((-7.6, 3.2, 0), (-9.4, 1.4, 0), 1.2, 0.8, k=0.5)
    o.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    paint(m, o, 196, ("Corpo", red, ""), cell=0.22)
    coat(m, o, "Capa", blue, [(4.3, 0.55, 1.9, 1.25, 0.05), (4.45, 1.5, 2.0, 1.25, 0.15), (4.8, 2.3, 2.1, 1.2, 0.2)], belly=0.05)
    coat(m, o, "Capa", yellow, [(5.35, 0.0, 1.8, 1.25, 0), (5.4, 1.05, 1.8, 1.25, 0.08), (5.7, 2.0, 1.9, 1.2, 0.15), (6.1, 2.6, 2.0, 1.1, 0.2)], belly=0.05)
    coat(m, o, "Capa", red, [(6.5, 0.55, 1.8, 1.3, 0.05), (6.6, 1.6, 1.8, 1.3, 0.1), (6.9, 2.5, 1.9, 1.2, 0.2)], belly=0.06)
    coat(m, o, "Capa", red, [(7.6, 0.0, 1.8, 1.35, 0), (7.6, 1.1, 1.8, 1.35, 0.1), (7.8, 2.15, 1.9, 1.25, 0.2)], belly=0.06)
    # as penas de trás das asas, que fecham os lados do arco
    for color, x, high, low, w, zs in ((blue, -6.35, 6.6, 2.6, 1.1, (3.05, 3.75, 4.4)), (yellow, -6.5, 7.0, 4.5, 1.05, (3.0, 3.7, 4.4)), (red, -6.65, 7.7, 5.9, 1.05, (2.95, 3.65, 4.3))):
        fan(m, "Asa", color, [((x, high + 0.12 * k, z), (x - 0.35, low + 0.55 * k, z + 0.14 + 0.24 * k), (-1, 0.1, 0.1), w) for k, z in enumerate(zs)], belly=0.05, wide=5.44)
    # a cauda: vermelha no meio, amarela e azul dos lados
    base = np.array((-8.5, 3.7, 0.0))
    for z, reach, y, color in ((2.9, -10.7, 0.3, blue), (2.05, -11.2, 0.32, blue), (1.2, -11.5, 0.45, yellow), (0.42, -11.6, 0.6, red)):
        for s in SIDES:
            points, faces = plume(base + (0.0, 0.14 * (3 - z), s * 0.16 * z), (reach, y, s * z), (-0.5, 1, 0), 1.08, lift=0.05, belly=-0.05)
            lay(m, "Rabo", color, points, faces)
    return e.done()


ALL = {6: arara}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
