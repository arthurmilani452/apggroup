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
from Bases import METAL, NEON, rbox  # noqa: E402
from Esteiras import soft  # noqa: E402
from EsteirasGuarda import FRONT, IN, OUT, SIDES, TOP_IN, TOP_OUT, Guarda, aim, band, claw, shape_band, stroke  # noqa: E402
from EsteirasNovas import Sub, capsule_between, curve, disc  # noqa: E402
from clay import Clay, egg, either, lay, paint, split, spot, spots  # noqa: E402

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


def twice(m, label, color, points, faces, material=""):
    """A malha desenhada no lado +Z e o reflexo dela."""
    for side in (False, True):
        lay(m, label, color, points, faces, material, mirror=side)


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
    red, ruby, yellow, blue = c(238, 38, 46), c(170, 12, 40), c(255, 208, 40), c(28, 106, 238)
    navy, ivory, ink, white, grey = c(18, 34, 88), c(255, 230, 178), c(34, 32, 48), c(255, 248, 240), c(96, 98, 118)
    tail, tip = (-8.3, 3.8, 0), (3.0, 2.15, 3.62)
    e = Guarda(6, movers={"Rabo": (tail, (0, 1, 0)), "PontaE": (tip, (0, 0, 1)), "PontaD": ((tip[0], tip[1], -tip[2]), (0, 0, 1))}, keep=("Tela", "Bico", "Corpo", "Trilho"), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3440)
    m = e.m
    e.deck(navy, c(26, 28, 40), yellow, blue, hub_mat={})
    e.arch(blue, segments=1, steps=3)
    e.arch(yellow, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.62, high=TOP_OUT - 0.5, r=1.2, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso")
    e.hollow(navy)
    e.screen(navy, yellow)
    e.motor(blue, yellow)
    for s in SIDES:
        soft(m, "Saia", blue, (8.6, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)

    # o braço vermelho das asas: o corrimão, que desce do alto do arco e se apoia no chão
    arm = [(-6.0, 7.4, 3.1), (-4.9, 8.75, 4.05), (-3.2, 7.5, 3.85), (-1.2, 5.6, 3.6), (0.8, 3.95, 3.46), (2.4, 2.7, 3.48), (3.4, 1.95, 3.6)]
    size = [0.8, 1.02, 0.82, 0.68, 0.58, 0.5, 0.42]
    a = Clay(0.3)
    a.line(arm, size)
    a.line([arm[-1], (3.8, 1.25, 3.68), (3.7, 0.36, 3.72)], [size[-1], 0.42, 0.4])
    twice(m, "Braco", red, *a.skin(210, 0.16, mirror=False))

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
    # a nuca e as costas são mais escuras que as penas de cima delas: na sombra, é o que mostra cada pena
    paint(top, h, 590, ("Cabeca", red, ""), [("Cabeca", white, "", face), ("Cabeca", ruby, "", lambda q: np.maximum(q[..., 0] + 6.5, q[..., 1] - 11.6))], cell=0.17)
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

    # as três faixas de penas, que saem do alto do braço e caem para o lado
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
    paint(m, o, 196, ("Corpo", ruby, ""), cell=0.22)
    coat(m, o, "Capa", blue, [(4.3, 0.55, 1.9, 1.25, 0.05), (4.45, 1.5, 2.0, 1.25, 0.15), (4.8, 2.3, 2.1, 1.2, 0.2)], belly=0.05)
    coat(m, o, "Capa", yellow, [(5.35, 0.0, 1.8, 1.25, 0), (5.4, 1.05, 1.8, 1.25, 0.08), (5.7, 2.0, 1.9, 1.2, 0.15), (6.1, 2.6, 2.0, 1.1, 0.2)], belly=0.05)
    coat(m, o, "Capa", ruby, [(6.5, 0.55, 1.8, 1.3, 0.05), (6.6, 1.6, 1.8, 1.3, 0.1), (6.9, 2.5, 1.9, 1.2, 0.2)], belly=0.06)
    coat(m, o, "Capa", red, [(7.6, 0.0, 1.8, 1.35, 0), (7.6, 1.1, 1.8, 1.35, 0.1), (7.8, 2.15, 1.9, 1.25, 0.2)], belly=0.06)
    # as penas de trás das asas, que fecham os lados do arco
    for color, x, high, low, w, zs in ((blue, -6.35, 6.6, 2.6, 1.1, (3.05, 3.75, 4.4)), (yellow, -6.5, 7.0, 4.5, 1.05, (3.0, 3.7, 4.4)), (red, -6.65, 7.7, 5.9, 1.05, (2.95, 3.65, 4.3))):
        fan(m, "Asa", color, [((x, high + 0.12 * k, z), (x - 0.35, low + 0.55 * k, z + 0.14 + 0.24 * k), (-1, 0.1, 0.1), w) for k, z in enumerate(zs)], belly=0.05, wide=5.44)
    # a cauda: vermelha no meio, amarela e azul dos lados
    base = np.array((-8.5, 3.7, 0.0))
    for z, reach, y, color in ((2.9, -10.6, 0.3, blue), (2.05, -11.05, 0.32, blue), (1.2, -11.35, 0.45, yellow), (0.42, -11.5, 0.6, red)):
        for s in SIDES:
            points, faces = plume(base + (0.0, 0.14 * (3 - z), s * 0.16 * z), (reach, y, s * z), (-0.5, 1, 0), 1.08, lift=0.05, belly=-0.05)
            lay(m, "Rabo", color, points, faces)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 7


LOCK = ((0.0, 0.8), (0.45, 1.0), (0.8, 0.62), (1.0, 0.0))  # a mecha de pelo: larga na raiz e de ponta fina


def lines(m, clay, label, color, points, r, segments=5, n=2, **mat):
    """Um traço em cima da pele no lado +Z e o reflexo dele (a argila pode ter só o lado +Z)."""
    pts = clay.onto([list(p) for p in curve(points, n=n)], 5, 0.8)
    for s in SIDES:
        m.sweep(label, color, [(x, y, z * s) for x, y, z in pts], r, segments=segments, **mat)


def spike(m, color, p, n, r, length, label="Tacha", segments=7, **mat):
    """A tacha pontuda (ou a de cabeça redonda, com `length` pequeno) assentada em `p`, virada para `n`."""
    q = Sub(m)
    q.at = aim(p, n) @ lp.place(rot=(0, 0, -90))
    q.lathe(label, color, [(r, -0.08), (r * 0.94, 0.06), (0.0, length)] if length > r else [(r, -0.06), (r * 0.8, length * 0.7), (0.0, length)], segments=segments, **mat)


def back(clay, y, z, lift=0.0, x=-14.0):
    """O ponto das costas na altura `y` e no lado `z`: onde o raio que vem da praça toca a pele (`lift` studs para fora dela). Se ele passa ao lado do
    corpo, vale o último ponto antes da beirada."""
    p = clay.hit((x, y, z), (1, 0, 0))
    while p is None:
        z *= 0.97
        p = clay.hit((x, y, z), (1, 0, 0))
    return p + clay.normal(p[None])[0] * lift


def sheet(rows):
    """A malha de uma grade de pontos (as linhas de cima para baixo, os pontos do -Z para o +Z passando pela praça): (pontos, triângulos), com o lado de
    fora para a praça."""
    w = len(rows[0])
    faces = [t for i in range(len(rows) - 1) for k in range(w - 1) for q in [i * w + k] for t in ((q, q + w + 1, q + 1), (q, q + w, q + w + 1))]
    return np.array([p for row in rows for p in row], float), np.array(faces)


def cloth(clay, low, high, wide, r, lift=0.12, rows=6, cols=9, wave=0.0, narrow=0.0):
    """O pano assentado nas costas, da altura `high` até `low`, com os dois cantos de baixo redondos (`r`) e `wide` para cada lado (`narrow`: quanto o
    alto é mais estreito). `wave`: as dobras, que crescem para baixo. (pontos, triângulos, a beirada de um canto de cima ao outro)."""
    line = [(high + (low + r - high) * k / (rows - 1), wide - narrow * (1 - k / (rows - 1))) for k in range(rows)]
    line += [(low + r - r * math.sin(a), wide - r + r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 4)[1:]]
    grid = []
    for y, w in line:
        fold = wave * (high - y) / (high - low)
        grid.append([back(clay, y, w * t, lift + fold * math.sin(2.5 * math.pi * t)) for t in np.linspace(-1, 1, cols)])
    points, faces = sheet(grid)
    return points, faces, [row[0] for row in grid] + grid[-1][1:-1] + [row[-1] for row in grid[::-1]]


def loft(rings):
    """A malha que passa por contornos de mesma conta de pontos, um por cima do outro, com o último tampado e o primeiro aberto (no chão)."""
    n = len(rings[0])
    points = np.array([p for ring in rings for p in ring], float)
    faces = [t for i in range(len(rings) - 1) for k in range(n) for q, w in [(i * n + k, i * n + (k + 1) % n)] for t in ((q, w, w + n), (q, w + n, q + n))]
    top = (len(rings) - 1) * n
    faces = np.array(faces + [(top, top + k, top + k + 1) for k in range(1, n - 1)])
    p = points - points.mean(0)
    volume = float((p[faces[:, 0]] * np.cross(p[faces[:, 1]], p[faces[:, 2]])).sum())
    return points, faces if volume > 0 else faces[:, ::-1]


HOOF = ((0.0, 0.0), (0.02, 0.64), (0.55, 0.98), (1.25, 1.06), (1.8, 0.86), (2.04, 0.46), (1.9, 0.09), (1.05, 0.0))  # metade do contorno do casco visto de cima: (para a frente, para fora)


def hooves(x=1.95, z=3.62, high=1.5, long=1.0, wide=1.0):
    """O casco partido na frente, no chão, na ponta do corrimão do lado +Z: (pontos, triângulos). Mais largo embaixo, alto na frente e baixo atrás."""
    line, rings = list(HOOF) + [(u, -v) for u, v in HOOF[-2:0:-1]], []
    for scale, up, shift in ((1.0, 0.0, 0.0), (1.03, 0.16, 0.0), (0.76, 1.0, -0.06)):
        rings.append([(x + long * (0.9 + shift + (u - 0.9) * scale), 0.02 + up * high * (0.76 + 0.13 * u), z + v * scale * wide) for u, v in line])
    return loft(rings)


def collar(m, label, color, profile, reach=130, columns=15, material=""):
    """A parte de trás de uma argola larga no pescoço (a da frente ficaria dentro do arco): o perfil [(raio, y), ...] de cima para baixo."""
    turns = np.radians(np.linspace(-reach, reach, columns))
    lay(m, label, color, *sheet([[(-r * math.cos(t), y, r * math.sin(t)) for t in turns] for r, y in profile]), material)


def touro():
    """O touro bravo: o pelo quase preto, os chifres largos de ouro por cima de tudo, a argola no focinho e a sobrancelha fechada. As patas são os
    corrimãos, com a braçadeira de couro cheia de tachas e o casco de ouro. Do lado da praça, a coleira de espinhos, a manta vermelha com a ferradura
    e a franja de ouro, e o rabo de tufo."""
    hide, light, red, gold = c(66, 49, 58), c(238, 190, 164), c(214, 32, 38), c(255, 190, 40)
    leather, ink, bone, wine, glow = c(150, 80, 42), c(32, 25, 32), c(255, 240, 212), c(92, 16, 30), c(240, 112, 10)
    ring, tail = (0.35, 9.2, 0), (-9.2, 1.9, 0)
    e = Guarda(7, movers={"Argola": (ring, (0, 0, 1)), "Orelha": ((-5.4, 12.1, 0), (0, 0, 1)), "Rabo": (tail, (0, 1, 0))}, keep=("Chifre", "Casco", "Corpo", "Manta"), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3350)
    m = e.m
    e.deck(wine, c(28, 24, 30), gold, gold, rail_mat=METAL)
    e.arch(red, segments=1, steps=3)
    e.arch(gold, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.62, high=TOP_OUT - 0.5, r=1.2, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso", **METAL)
    e.hollow(ink)
    e.screen(ink, gold, **METAL)
    e.motor(red, gold, vent_mat=METAL)
    for s in SIDES:
        soft(m, "Saia", red, (8.6, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)

    # as patas: os corrimãos
    a = Clay(0.24)
    a.line([(-5.2, 6.6, 3.7), (-3.5, 5.5, 3.62), (-1.7, 4.1, 3.5), (0.4, 2.7, 3.52), (1.9, 1.8, 3.6)], [1.1, 1.0, 0.86, 0.8, 0.74])
    a.ball((-4.6, 6.5, 3.8), (1.95, 1.75, 1.25), rot=(0, 0, -32))
    a.ball((-2.75, 5.15, 3.66), (1.35, 1.02, 1.16), rot=(0, 0, -38))
    a.ball((-2.35, 4.2, 3.6), (0.9, 0.8, 0.94), rot=(0, 0, -38))
    a.ball((2.25, 1.35, 3.62), (0.9, 0.92, 0.95))
    pts, tris = a.skin(210, 0.15, mirror=False)
    twice(m, "Braco", hide, pts, tris)

    # a cabeça
    top = crown(m, 8.05, 1.2)
    h = Clay(0.5)
    h.ball((-5.3, 10.2, 0), (2.1, 2.0, 2.3))
    h.ball((-5.2, 11.5, 0), (1.3, 0.9, 1.75))
    h.bone((-4.6, 10.2, 0), (-2.5, 8.75, 0), 1.65, 1.2, k=0.6, flat=(1, 1, 1.08))
    h.ball((-2.0, 8.35, 0), (1.3, 1.1, 1.6), rot=(0, 0, -12))
    h.ball((-1.2, 8.8, 0.88), (0.64, 0.66, 0.62), k=0.2, pair=True)
    h.ball((-2.7, 7.7, 0), (1.35, 0.6, 1.1), k=0.25)
    h.ball((-4.7, 9.2, 1.5), (1.4, 1.35, 1.15), pair=True)
    h.bone((-2.95, 10.3, 0.5), (-3.9, 11.2, 2.05), 0.5, 0.42, k=0.3, pair=True)
    h.ball((-2.95, 9.75, 1.5), (0.7, 0.6, 0.75), k=0.25, cut=True, pair=True)
    h.bone((-6.2, 9.8, 0), (-7.3, 6.8, 0), 2.0, 2.4, k=0.8, flat=(1, 1, 1.1))
    h.slice((-5.3, 7.1, 0), (-0.15, -1, 0), k=0.1)
    paint(top, h, 560, ("Cabeca", hide, ""), [("Cabeca", light, "", egg((-1.4, 8.2, 0), (1.7, 1.5, 2.1), rot=(0, 0, -14))), ("Cabeca", leather, "", egg((-7.9, 9.6, 0), (1.7, 3.1, 1.7)))], cell=0.17)
    gaze(top, h, (0.5, 9.85, 1.5), (-1, 0, 0.03), 0.66, glow, ink, hide, pupil=0.5, wide=1.15, look=0.5, out=0.03, lids=0.24, slant=0.42, glow=True, glint=bone)
    spots(top, h, "Boca", ink, [((0.5, 8.92, 0.98), 0.36, dict(way=(-1, 0, 0), angle=-35))], sides=10, wide=1.3, out=0.02, edge=0.86, dome=1.0)
    for s in SIDES:
        stroke(top, h, "Boca", ink, [(-0.8, 7.95, 0), (-1.1, 7.8, 0.75 * s), (-2.0, 7.85, 1.35 * s), (-3.0, 8.25, 1.75 * s)], 0.09, n=2)
    # o topete crespo entre os chifres
    t = Clay(0.1)
    for x, y, z, r in ((-4.55, 12.25, 0.0, 0.66), (-4.6, 12.2, 0.78, 0.56), (-4.95, 12.1, 1.45, 0.48), (-3.85, 11.72, 0.36, 0.5), (-3.45, 11.1, 0.0, 0.42), (-5.35, 12.35, 0.45, 0.6), (-6.0, 12.1, 0.0, 0.62), (-6.0, 11.95, 0.85, 0.52)):
        t.ball((x, y, z), r, pair=z > 0)
    lay(top, "Topete", leather, *t.skin(260, 0.13))
    # a crina, da nuca até a coleira: três fileiras de mechas, uma por cima da outra
    for y, zs, reach, out in ((9.1, (0.0, 0.8, 1.5), 1.7, 0.42), (10.25, (0.42, 1.2), 1.9, 0.4), (11.4, (0.0, 0.8, 1.45), 2.0, 0.36)):
        coat(top, h, "Topete", leather, [(y + 0.08 * z, z, reach - 0.12 * z, 0.98, 0.16 * z) for z in zs], out=out, sink=0.05, thick=0.26, lift=0.06, belly=0.1, shape=LOCK)
    # os chifres
    horn, size = curve([(-5.35, 11.3, 1.35), (-5.3, 11.6, 2.8), (-4.9, 11.7, 4.1), (-4.3, 12.2, 5.1), (-3.7, 13.2, 5.6), (-3.3, 14.3, 5.45)], [0.82, 0.84, 0.76, 0.58, 0.34, 0.05], n=2)
    for s in SIDES:
        path = [(x, y, z * s) for x, y, z in horn]
        top.tube("Chifre", gold, path, size, segments=9, cap_rings=1, **METAL)
        band(top, "Coleira", leather, path[1], np.array(path[2]) - np.array(path[0]), size[1], 0.66, thick=0.16, segments=10, kind="step")
        for k in (3, 4, 5):
            band(top, "Fivela", gold, path[k], np.array(path[k + 1]) - np.array(path[k - 1]), size[k], 0.34, thick=0.1, segments=10, **METAL)
    # as orelhas, debaixo dos chifres
    o, dish = Clay(0.12), egg((-5.1, 10.55, 3.3), (0.36, 0.5, 1.05), rot=(14, 0, 0))
    o.ball((-5.45, 10.55, 3.2), (0.46, 0.72, 1.4), rot=(14, 0, 0))
    o.ball((-5.1, 10.55, 3.3), (0.36, 0.5, 1.05), rot=(14, 0, 0), cut=True)
    pts, tris = o.skin(84, 0.12, mirror=False)
    pts, inner, outer = split(o, pts, tris, lambda q: dish(q) - 0.05)
    twice(top, "Orelha", light, pts, inner)
    twice(top, "Orelha", hide, pts, outer)
    # a argola
    top.torus("Argola", gold, 0.66, 0.17, pos=(-0.6, 7.9, 0), rot=(0, 0, 78), segments=16, tube_segments=5, **METAL)

    # o casco de ouro e a braçadeira de couro
    hoof, sole = hooves()
    twice(m, "Casco", gold, hoof, sole, "Metal")
    p, way = np.array((-0.2, 3.1, 3.52)), np.array((1, -0.66, 0)) / math.hypot(1, 0.66)
    up, r = np.array((-way[1], way[0], 0)), 0.93
    for s in SIDES:
        q = p * (1, 1, s)
        band(m, "Coleira", leather, q, way, r, 2.3, thick=0.12, segments=12, kind="flat")
        for t in (-1.16, 1.16):
            band(m, "Fivela", gold, q + way * t, way, r + 0.04, 0.36, thick=0.2, segments=12, **METAL)
        for deg in (-66, -22, 22, 66):
            n = up * math.cos(math.radians(deg)) + np.array((0, 0, math.sin(math.radians(deg))))
            for t in (-0.6, 0.0, 0.6):
                spike(m, gold, q + way * t + n * (r + 0.12), n, 0.18, 0.17, segments=6, **METAL)
        # a tira de couro do alto do braço, com a fivela
        band(m, "Coleira", leather, (-3.05, 5.15, s * 3.64), (1, -0.8, 0), 1.17, 0.5, thick=0.1, segments=12, kind="step")
        k = up * 1.3 + np.array((-3.05, 5.15, s * 3.64))
        spike(m, gold, k, up, 0.36, 0.2, label="Fivela", segments=4, **METAL)
        # o pelo que cai em cima do casco
        q = np.array((2.2, 0.0, s * 3.62))
        for k in range(8):
            t = math.radians(-140 + 40 * k)
            n = np.array((math.cos(t), 0.0, math.sin(t)))
            fan(m, "Franja", leather, [(q + n * 0.6 + (0, 2.0, 0), q + n * 1.34 + (0, 0.86 + 0.12 * (k % 2), 0), n + (0, 0.5, 0), 1.02)], both=False, thick=0.24, belly=0.14, shape=LOCK)
    # a ombreira vermelha, com a ponta de ouro no meio
    for r, base, color, mat in ((1.38, 0.05, gold, "Metal"), (1.12, 0.14, red, "")):
        pts, tris = spot(a, (-4.3, 9.5, 4.6), r, way=(-0.05, -1, -0.12), out=0.1, sides=12, base=base, dome=2.4)
        twice(m, "Ombreira", color, pts, tris, mat)
    at = a.hit((-4.3, 9.5, 4.6), (-0.05, -1, -0.12))
    n = a.normal(at[None])[0]
    for s in SIDES:
        spike(m, gold, (at + n * 0.3) * (1, 1, s), n * (1, 1, s), 0.36, 1.1, segments=8, **METAL)

    # o corpo: o cupim, as costas e as coxas, com os cascos de trás
    b = Clay(0.55)
    for q, r in (((-7.0, 6.7, 0), (2.1, 2.7, 3.15)), ((-7.5, 8.1, 0), (1.5, 1.6, 1.9)), ((-6.9, 4.3, 0), (2.0, 3.2, 2.7)), ((-7.1, 2.1, 0), (2.4, 2.3, 3.0))):
        b.ball(q, r)
    b.ball((-7.3, 2.0, 2.5), (2.0, 2.1, 1.6), k=0.22, pair=True)
    b.slice((0, 0.03, 0), (0, -1, 0), k=0.02)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    paint(m, b, 300, ("Corpo", hide, ""), cell=0.24)
    for s in SIDES:
        q = Sub(m)
        q.at = lp.place((-7.0, 0, s * 4.3), (0, -68 * s, 0), scale=0.8) @ lp.place((-2.7, 0, -3.62 * s))
        lay(q, "CascoTras", gold, hoof, sole, "Metal", mirror=s < 0)
    # a manta vermelha com a beirada, a franja e a ferradura de ouro
    pts, tris, edge = cloth(b, 2.95, 7.6, 2.7, 0.8, lift=0.16, wave=0.07, narrow=0.2)
    lay(m, "Manta", red, pts, tris)
    m.tube("Borda", gold, [tuple(q) for q in edge], 0.17, segments=6, cap_rings=1, **METAL)
    for k in range(8):
        q = back(b, 2.88, -1.75 + 0.5 * k, 0.16)
        m.lathe("Franja", gold, [(0.0, 0.02), (0.14, -0.05), (0.2, -0.62), (0.0, -0.68)], pos=tuple(q), segments=5, **METAL)
    shoe = [(5.4 + 1.2 * math.cos(q), 1.05 * math.sin(q)) for q in np.radians(np.linspace(32, 328, 11))]
    m.tube("Ferradura", gold, [tuple(back(b, u, v, 0.24)) for u, v in shoe], 0.27, segments=6, cap_rings=1, **METAL)
    for u, v in shoe[1:-1:2]:
        spike(m, wine, back(b, u, v, 0.48), (-1, 0, 0), 0.11, 0.07, segments=5)
    # a coleira de espinhos
    ring = Sub(m, (-7.3, 8.0, 0), (0, 0, -15), scale=(0.97, 1, 1.06))
    collar(ring, "Coleira", leather, [(3.06, 0.56), (3.06, -0.56)], reach=125)
    for t in SIDES:
        collar(ring, "Fivela", gold, [(2.95, 0.55 * t + 0.14), (3.17, 0.55 * t), (2.95, 0.55 * t - 0.14)], reach=125, material="Metal")
    for k in range(9):
        q = math.radians(180 + 26 * (k - 4))
        spike(ring, gold, (3.05 * math.cos(q), 0, 3.05 * math.sin(q)), (math.cos(q), 0, math.sin(q)), 0.3, 0.95, segments=7, **METAL)
    # o rabo
    path, size = curve([(-9.0, 1.9, 0), (-10.0, 2.2, -0.6), (-10.7, 1.9, -1.5), (-10.9, 1.3, -2.2)], [0.38, 0.32, 0.28, 0.26], n=2)
    m.tube("Rabo", hide, path, size, segments=7, cap_rings=1)
    t = Clay(0.15)
    t.line([(-10.75, 1.45, -2.0), (-10.6, 0.95, -2.7), (-10.2, 0.6, -3.4), (-9.6, 0.75, -4.0)], [0.3, 0.58, 0.48, 0.06])
    lay(m, "Rabo", leather, *t.skin(84, 0.14, mirror=False))
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 8


# o casco do tatu: altura, meia largura e quanto ele sai para a praça
SHELL = ((14.75, 0.5, 0.3), (14.2, 2.2, 1.35), (13.2, 3.75, 2.25), (11.9, 4.9, 2.85), (10.4, 5.7, 3.2), (9.0, 6.0, 3.4), (7.7, 6.05, 3.45), (6.8, 5.85, 3.45), (5.9, 5.3, 3.4), (3.8, 5.25, 3.2), (2.0, 4.95, 2.9), (0.4, 4.3, 2.4))
RING, OPEN = tuple(range(-180, 181, 20)), tuple(range(-160, 161, 20))  # a volta inteira, e a que abre na frente, atrás do arco (graus: 0 é a praça)


def hoop(y, grow=0.0, arc=RING, dip=0.6):
    """Uma volta do casco na altura `y`, `grow` studs para fora dele, que desce em V até o meio das costas (`dip`). O alto do casco se inclina para trás,
    para a cabeça e as orelhas saírem inteiras."""
    high = [row[0] for row in SHELL][::-1]
    wide, deep = (float(np.interp(y, high, [row[k] for row in SHELL][::-1])) + grow for k in (1, 2))
    x, out = -6.3 - 0.2 * max(0.0, y - 8), []
    for deg in arc:
        u, v = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        out.append((x - (deep if u > 0 else 0.7 + grow) * u, y - dip * max(0.0, 1 - abs(deg) / 80), wide * v))
    return out


def on_shell(deg, y, lift=0.0):
    """Um ponto do casco e para onde ele olha."""
    def at(d, h):
        return np.array(hoop(h, arc=(d,))[0])
    p = at(deg, y)
    n = np.cross(at(deg + 2, y) - at(deg - 2, y), at(deg, y + 0.1) - p)
    n = n / np.linalg.norm(n)
    n = n if n @ (p - (-6.8, y, 0)) > 0 else -n
    return p + n * lift, n


def across(y, gaps):
    """Em que graus do casco, na altura `y`, ficam as distâncias `gaps` (studs, medidas em cima dele a partir do meio)."""
    turns = np.linspace(0, 120, 61)
    path = np.array(hoop(y, arc=turns))
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    return [math.copysign(float(np.interp(abs(g), far, turns)), g) for g in gaps]


def plates(m, label, path, rows, sides=12, flare=0.1, lip=0.16, edge="Friso"):
    """O tubo de placas encaixadas: cada uma (cor, de onde, até onde, raio, cor da beirada) cobre o começo da seguinte. `path`: (ponto, direção) do
    começo do tubo; `edge`: o rótulo das beiradas."""
    s = Sub(m)
    s.at = aim(*path) @ lp.place(rot=(0, 0, -90))
    for color, a, b, r, trim in rows:
        s.add(label, color, shape_band, None, "Metal", profile=[(r - 0.04, a), (r + flare, b - lip)], segments=sides)
        s.add(edge, trim, shape_band, None, "Metal", profile=[(r + flare + 0.07, b - lip), (r + flare + 0.09, b), (r - 0.12, b + 0.02)], segments=sides)


def lamp(clay, line, x=3.0, lift=0.08):
    """A luz assentada na frente da pele: `line` é o contorno visto de frente, (z, y). (pontos, triângulos), com a beirada que desce para dentro."""
    line = np.array(line, float)
    mid, n = line.mean(0), len(line)

    def ring(k, up):
        q = np.array([clay.hit((x, y, z), (-1, 0, 0)) for z, y in mid + (line - mid) * k])
        return q + clay.normal(q) * up
    points = np.concatenate([ring(0.0, lift + 0.05)[:1], ring(1.0, lift), ring(1.1, -0.08)])
    faces = np.array([t for k in range(n) for u, w in [(1 + k, 1 + (k + 1) % n)] for t in ((0, w, u), (u, w, w + n), (u, w + n, u + n))])
    p = points[faces[0]]
    return points, faces if np.cross(p[1] - p[0], p[2] - p[0])[0] > 0 else faces[:, ::-1]


def cog(m, label, color, r, teeth=8, depth=0.3, **mat):
    """A engrenagem de dentes largos, virada para +X, na origem de `m`."""
    line, w = [], math.pi / teeth
    for k in range(teeth):
        a = 2 * math.pi * k / teeth
        line += [(q * math.cos(a + t * w), q * math.sin(a + t * w)) for q, t in ((r * 0.76, -0.62), (r, -0.4), (r, 0.4), (r * 0.76, 0.62))]
    m.prism(label, color, line, depth, plane="ZY", **mat)


def tatu():
    """O tatu-robô: o focinho de anéis encaixados, os dois olhos acesos na viseira preta, as orelhas de radar e, abrindo atrás da cabeça, o casco redondo e
    enorme. Os braços são os corrimãos, também de placas, com as três garras de cavar. Do lado da praça, o casco inteiro como o de um tatu de verdade: o
    escudo de cima com as placas de seis lados, as cintas em escama com a beirada de cobre, o escudo de baixo, a engrenagem e o rabo de anéis."""
    steel, slate, copper = c(182, 198, 218), c(92, 112, 146), c(246, 138, 48)
    ink, glow, pale = c(34, 40, 58), c(80, 236, 236), c(236, 243, 250)
    tail, wheel = (-9.0, 2.0, 0), (FRONT + 0.1, 7.72, 2.3)
    e = Guarda(8, movers={"Orelha": ((-5.7, 12.9, 0), (0, 0, 1)), "Rabo": (tail, (0, 1, 0)), "EngrenagemE": (wheel, (1, 0, 0)), "EngrenagemD": ((wheel[0], wheel[1], -wheel[2]), (1, 0, 0))},
               keep=("Focinho", "Casco"), hides=("Palpebra",), far=3360)
    m = e.m
    e.deck(ink, c(27, 30, 42), copper, copper, rail_mat=METAL)
    e.arch(slate, segments=1, steps=3, **METAL)
    e.arch(copper, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.62, high=TOP_OUT - 0.5, r=1.2, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso", **METAL)
    e.hollow(ink)
    e.screen(ink, copper, **METAL)
    e.motor(slate, copper, vent_mat=METAL, **METAL)
    for s in SIDES:
        soft(m, "Saia", slate, (8.6, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2, **METAL)
        # as engrenagens em cima da tela
        q = Sub(m, (wheel[0], wheel[1], s * wheel[2]), (15 if s > 0 else 0, 0, 0), label="EngrenagemE" if s > 0 else "EngrenagemD")
        cog(q, "Engrenagem", copper, 0.56, teeth=7, **METAL)
        m.dome("Parafuso", ink, 0.22, 0.14, pos=(wheel[0] + 0.14, wheel[1], s * wheel[2]), rot=(0, 0, -90), segments=8, rings=2)

    # os braços: os corrimãos de placas
    a, b = np.array((-4.7, 6.85, 3.74)), np.array((1.75, 1.9, 3.58))
    way = (b - a) / np.linalg.norm(b - a)
    for s in SIDES:
        side = (1, 1, s)
        plates(m, "Braco", (a * side, way * side), [(steel if k % 2 == 0 else slate, 0.72 + 1.16 * k, 2.2 + 1.16 * k, 1.02 - 0.055 * k, copper) for k in range(6)], sides=11)
        # o miolo escuro do braço, até dentro da pata: não some de longe, e sem ele as placas ficariam ocas
        core = Sub(m)
        core.at = aim(a * side, way * side) @ lp.place(rot=(0, 0, -90))
        core.add("Braco", ink, shape_band, None, profile=[(0.8, 0.6), (0.66, 9.6)], segments=9)
        # o ombro redondo com a rodela, e o punho
        m.sphere("Ombro", ink, 1.2, pos=(-4.4, 6.6, s * 3.8), segments=11, rings=6)
        capsule_between(m, "Ombro", ink, (1.0, 2.45, s * 3.6), (2.3, 1.45, s * 3.6), 0.72, segments=10, rings=2)
        q = Sub(m, (-4.35, 6.62, s * 4.3), (90 * s, 0, 0))
        q.lathe("Rodela", copper, [(0.8, 0.3), (0.8, 0.72), (0.66, 0.84), (0.0, 0.84)], segments=12, **METAL)
    # a ombreira de duas placas
    u = Clay(0.2)
    u.ball((-4.4, 6.6, 3.8), 1.24)
    for r, base, color in ((1.42, 0.06, copper), (1.26, 0.16, steel)):
        twice(m, "Ombreira", color, *spot(u, (-4.6, 9.5, 4.2), r, way=(-0.02, -1, -0.12), out=0.12, sides=12, base=base, dome=2.0), "Metal")
    # as mãos de garra
    f = Clay(0.12)
    f.brick((2.45, 1.05, 3.62), (1.9, 1.7, 2.1), r=0.5, rot=(0, 0, -18))
    f.slice((0, 0.05, 0), (0, -1, 0))
    hand = f.skin(110, 0.17, mirror=False)
    twice(m, "Braco", steel, *hand, "Metal")
    for s in SIDES:
        capsule_between(m, "Garra", ink, (3.12, 1.0, s * 2.8), (3.12, 1.0, s * 4.44), 0.42, segments=8, rings=2)
        for k, z in enumerate((2.86, 3.62, 4.38)):
            claw(m, pale, (3.2, 1.05, s * z), 1.95, 0.38, way=(1, -0.28, 0.09 * (k - 1) * s), hook=0.5, segments=6, **METAL)

    # a cabeça: o crânio de aço, a viseira preta com os dois olhos e o focinho de anéis
    top = crown(m, 8.1, 1.2)
    h = Clay(0.45)
    h.ball((-5.5, 10.2, 0), (2.0, 1.95, 2.25))
    h.ball((-4.6, 9.4, 0), (1.55, 1.4, 1.75))
    h.bone((-6.1, 9.6, 0), (-6.9, 6.9, 0), 1.6, 1.9, k=0.6)
    h.slice((-5.3, 7.3, 0), (-0.1, -1, 0), k=0.1)
    paint(top, h, 250, ("Cabeca", steel, "Metal"), cell=0.18)
    v = Clay(0.45)
    v.ball((-5.5, 10.2, 0), (2.16, 2.11, 2.41))
    v.ball((-4.6, 9.4, 0), (1.71, 1.56, 1.91))
    pts, tris = v.skin(400, 0.17)

    def mask(q):
        z = np.abs(q[..., 2])
        return np.maximum(np.abs(q[..., 1] - 10.5 - 0.1 * z) - 0.62 + 0.1 * np.maximum(z - 1.3, 0), -4.9 - q[..., 0])
    pts, inner, _ = split(v, pts, tris, mask)
    lay(top, "Cabeca", ink, pts, inner)
    # os olhos acesos no vidro, com o canto de dentro baixo
    twice(top, "Olho", glow, *lamp(v, ((0.46, 10.2), (1.0, 10.12), (1.5, 10.3), (1.72, 10.62), (1.6, 10.92), (1.16, 10.8), (0.62, 10.54), (0.4, 10.36))), "Neon")
    for y in (11.18, 9.86):
        stroke(top, v, "Friso", copper, [(-4.9, y + 0.2, -2.6), (-3.6, y + 0.14, -1.6), (-3.2, y, 0), (-3.6, y + 0.14, 1.6), (-4.9, y + 0.2, 2.6)], 0.12, n=2, **METAL)
    spots(top, v, "Palpebra", ink, [((2, 10.5, 1.0), 0.56, dict(way=(-1, 0, 0)))], sides=8, wide=1.5, out=0.17, dome=1.2)
    way = np.array((3.2, -1.0, 0)) / math.hypot(3.2, 1.0)
    root = np.array((-4.1, 9.4, 0))
    plates(top, "Focinho", (root, way), [(steel, 0.0, 1.2, 1.36, copper), (slate, 1.0, 2.05, 1.12, pale), (steel, 1.85, 2.8, 0.88, slate), (slate, 2.6, 3.4, 0.66, copper)], sides=14)
    q = Sub(top)
    q.at = aim(root + way * 3.3, way) @ lp.place(rot=(0, 0, -90))
    q.lathe("Focinho", ink, [(0.6, 0.0), (0.56, 0.3), (0.34, 0.52), (0.0, 0.58)], segments=10)
    # o queixo, com o vão escuro da boca
    j = Clay(0.3)
    j.bone((-4.3, 8.3, 0), (-1.7, 7.72, 0), 1.0, 0.46, flat=(1, 0.8, 1.15))
    j.slice((-3.0, 8.42, 0), (0.2, 1, 0), k=0.06)
    lay(top, "Cabeca", slate, *j.skin(90, 0.15), "Metal")
    # as rodelas dos lados e a chapa da testa
    for s in SIDES:
        q = Sub(top, (-5.2, 9.5, s * 2.0), (90 * s, 0, 0))
        q.lathe("Rodela", copper, [(0.86, -0.1), (0.86, 0.34), (0.74, 0.44), (0.56, 0.44)], segments=12, **METAL)
        q.lathe("Rodela", ink, [(0.6, 0.36), (0.3, 0.4), (0.24, 0.6), (0.0, 0.62)], segments=8)
    for r, base, color in ((0.98, 0.03, copper), (0.8, 0.12, pale)):
        lay(top, "Testa", color, *spot(h, (-3.4, 14, 0), r, way=(-0.32, -1, 0), out=0.1, sides=6, base=base, dome=1.6, angle=0), "Metal")
    # as orelhas de radar
    o, dish = Clay(0.1), egg((-5.3, 13.3, 1.75), (0.42, 1.12, 0.5), rot=(16, 0, 0))
    o.ball((-5.75, 13.2, 1.7), (0.52, 1.5, 0.76), rot=(16, 0, 0))
    o.ball((-5.3, 13.3, 1.75), (0.42, 1.12, 0.5), rot=(16, 0, 0), cut=True)
    pts, tris = o.skin(90, 0.12, mirror=False)
    pts, inner, outer = split(o, pts, tris, lambda q: dish(q) - 0.06)
    twice(top, "Orelha", copper, pts, inner, "Metal")
    twice(top, "Orelha", steel, pts, outer, "Metal")
    for s in SIDES:
        top.sphere("Orelha", glow, 0.2, pos=(-5.75, 14.72, s * 2.13), segments=6, rings=3, **NEON)
        top.cylinder("Rodela", ink, 0.5, 0.4, pos=(-5.75, 11.9, s * 1.35), rot=(16 * s, 0, 0), segments=8)

    # o casco: o escudo de cima, as sete cintas em V e o escudo de baixo, cada um com a beirada de cobre
    def rim(y, arc):
        rows = [hoop(y + 0.05, 0.07, arc), hoop(y - 0.15, 0.1, arc)]
        lay(m, "Casco", copper, *sheet(rows + ([hoop(y - 0.17, -0.18, arc)] if y > 7 else [])), "Metal")  # a de baixo ninguém vê por baixo
    lay(m, "Casco", slate, *sheet([hoop(y, dip=d) for y, d in ((14.75, 0), (14.2, 0), (13.2, 0.1), (11.9, 0.4), (10.4, 0.6))]), "Metal")
    rim(10.4, RING)
    for k, y in enumerate((9.5, 8.6, 7.7, 6.8, 5.9, 5.0, 4.1)):
        arc = RING if y > 8 else OPEN
        lay(m, "Casco", steel if k % 2 == 0 else slate, *sheet([hoop(y + 0.95, -0.34, arc), hoop(y, 0.0, arc)]), "Metal")
        rim(y, arc)
    lay(m, "Casco", slate, *sheet([hoop(4.2, -0.34, OPEN), hoop(2.9, 0, OPEN, dip=0.3), hoop(1.6, 0, OPEN, dip=0), hoop(0.62, 0, OPEN, dip=0)]), "Metal")
    lay(m, "Casco", copper, *sheet([hoop(0.68, 0.08, OPEN, dip=0), hoop(0.3, 0.1, OPEN, dip=0), hoop(0.06, -0.1, OPEN, dip=0)]), "Metal")
    # as placas de seis lados, encaixadas nos dois escudos, e a coluna
    for y, gaps, r, lift in ((11.55, (0, -1.8, 1.8, -3.6, 3.6, -5.3, 5.3), 0.98, 0.0), (12.95, (-0.9, 0.9, -2.7, 2.7, -4.3, 4.3), 0.96, 0.0), (14.0, (0, -1.6, 1.6), 0.72, 0.1), (2.95, (-1.95, 1.95, -3.6, 3.6), 0.86, 0.0), (1.6, (-2.75, 2.75), 0.86, 0.0)):
        for deg in across(y, gaps):
            p, n = on_shell(deg, y, lift)
            spike(m, steel, p, n, r, 0.2, label="Placa", segments=6, **METAL)
    spike(m, copper, (-7.8, 14.72, 0), (-0.2, 1, 0), 0.8, 0.34, label="Placa", segments=6, **METAL)
    for k, y in enumerate((9.75, 8.85, 7.95, 7.05, 6.15, 5.25, 4.35)):
        p, n = on_shell(0, y)
        spike(m, copper if k % 2 == 0 else ink, p, n, 0.42, 0.24, label="Crista", segments=6, **(METAL if k % 2 == 0 else {}))
    # as patas de trás, que saem de debaixo do casco
    for s in SIDES:
        q = Sub(m)
        q.at = lp.place((-8.5, 0, s * 3.75), (0, 180 - 40 * s, 0), scale=0.82) @ lp.place((-2.5, 0, -3.62))
        lay(q, "Pata", steel, *hand, "Metal")
        band(q, "Pata", copper, (1.75, 1.2, 3.62), (1, -0.3, 0), 0.94, 0.4, thick=0.14, segments=10, kind="step", **METAL)
        for k, z in enumerate((2.95, 3.62, 4.29)):
            claw(q, pale, (3.15, 0.95, z), 1.3, 0.36, way=(1, -0.3, 0.12 * (k - 1)), hook=0.5, segments=5, **METAL)
    # a engrenagem da saída do rabo e o rabo de anéis
    cog(Sub(m, (-9.2, 2.0, 0), (0, 180, 0)), "Escotilha", copper, 1.4, teeth=9, depth=0.44, **METAL)
    disc(m, "Escotilha", ink, 0.92, (-9.43, 2.0, 0), "-X", segments=12)
    path = np.array(curve([(-9.0, 2.0, 0), (-10.2, 1.5, 0.1), (-10.75, 1.45, 1.0), (-10.65, 2.1, 2.05), (-10.0, 3.2, 2.4)], n=6))
    for k in range(6):
        p, q = along(path, k / 6.2), along(path, (k + 1) / 6.2)
        d = q - p
        plates(m, "Rabo", (p, d), [(steel if k % 2 == 0 else slate, 0.0, float(np.linalg.norm(d)) + 0.12, 0.82 - 0.1 * k, copper)], sides=8, flare=0.05, lip=0.16, edge="Rabo")
    m.sphere("Rabo", glow, 0.27, pos=tuple(along(path, 1.0)), segments=7, rings=4, **NEON)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------- 9


def put(y, k, p, x=-5.2):
    """Onde um ponto da cabeça (como desenhada) fica na esteira, com o `crown` na altura `y` e do tamanho `k`."""
    return (x + k * (p[0] + 5.3), y + k * (p[1] - 7.4), k * p[2])


def coin(m, label, color, mark, p, n, r, thick=0.3, sides=16, **mat):
    """A moeda gorda de beirada alta, com o losango no meio dos dois lados."""
    q, k = Sub(m), thick / 2
    q.at = aim(p, n) @ lp.place(rot=(0, 0, -90))
    q.lathe(label, color, [(0.0, -k * 0.5), (r * 0.76, -k * 0.5), (r * 0.86, -k), (r, -k * 0.5), (r, k * 0.5), (r * 0.86, k), (r * 0.76, k * 0.5), (0.0, k * 0.5)], segments=sides, **mat)
    for t in SIDES:
        q.prism(label, mark, [(r * 0.46, 0), (0, r * 0.36), (-r * 0.46, 0), (0, -r * 0.36)], 0.12, pos=(0, t * k * 0.7, 0), plane="XZ")


def medal(m, label, color, mark, p, n, r, sides=12, back_=False):
    """A moeda presa em alguma coisa: só o lado de fora (com `back_`, o de trás também, liso)."""
    q = Sub(m)
    q.at = aim(p, n) @ lp.place(rot=(0, 0, -90))
    q.lathe(label, color, ([(0.0, -0.12)] if back_ else []) + [(r, -0.12), (r, 0.08), (r * 0.8, 0.14), (r * 0.72, 0.07), (0.0, 0.07)], segments=sides, **METAL)
    q.prism(label, mark, [(r * 0.46, 0), (0, r * 0.36), (-r * 0.46, 0), (0, -r * 0.36)], 0.1, pos=(0, 0.08, 0), plane="XZ")


def stack(m, color, x, z, r, count, seed=0, sides=9, thick=0.32, **mat):
    """A pilha de moedas no chão, cada uma um pouco fora do lugar."""
    for k in range(count):
        q = Sub(m, (x + 0.09 * math.sin(2.3 * k + seed), 0.02 + thick * k, z + 0.07 * math.cos(1.7 * k + seed)))
        line = [(r * 0.9, 0.0), (r, thick * 0.5), (r * 0.9, thick)]
        if k == count - 1:
            q.lathe("Moedas", color, [(r * 0.9, 0.0), (r, thick * 0.4), (r * 0.92, thick), (r * 0.76, thick), (r * 0.72, thick * 0.8), (0.0, thick * 0.8)], segments=sides, **mat)
        else:
            q.add("Moedas", color, shape_band, None, mat.get("material", ""), profile=line, segments=sides)


def porco():
    """O porco-cofre de ouro rosado: a moeda entrando na fenda da cabeça, o disco do segredo em volta do focinho e os olhos acesos. As patas gordinhas
    são os corrimãos, com pulseira de ouro e casco. Do lado da praça, a porta do cofre com o volante, o rabo de mola e as pilhas de moedas."""
    rose, deep, gold = c(255, 160, 154), c(200, 62, 88), c(255, 196, 56)
    wine, ink, pale, glow = c(128, 32, 76), c(58, 18, 44), c(255, 216, 194), c(238, 176, 30)
    high, big = 7.9, 1.2
    nose, purse, door = put(high, big, (-1.4, 8.95, 0)), put(high, big, (-5.4, 12.95, 0)), (-9.45, 4.7, 0)
    e = Guarda(9, movers={"Disco": (nose, (1, 0, 0)), "Moeda": (purse, (0, 1, 0)), "Orelha": (put(high, big, (-5.2, 11.7, 0)), (0, 0, 1)), "Volante": (door, (-1, 0, 0))},
               keep=("Casco", "Corpo", "Porta", "Focinho"), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3460)
    m = e.m
    e.arch(wine, segments=1, steps=3)
    e.deck(wine, c(44, 18, 36), gold, gold, rail_mat=METAL)
    e.arch(gold, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.62, high=TOP_OUT - 0.5, r=1.2, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso", **METAL)
    e.hollow(ink)
    e.screen(ink, gold, **METAL)
    e.motor(wine, gold, vent_mat=METAL)
    for s in SIDES:
        soft(m, "Saia", wine, (8.6, 0.9, 1.6), (-0.9, 0.45, s * 3.5), 0.5, plane="XZ", bevel=0.18, segments=1, steps=2)

    # as patas gordinhas: os corrimãos, com a dobra do cotovelo
    a = Clay(0.16)
    a.line([(-5.2, 6.5, 3.75), (-3.4, 5.4, 3.66), (-1.6, 4.05, 3.6), (0.4, 2.65, 3.6), (1.7, 1.75, 3.62)], [1.0, 1.0, 0.92, 0.8, 0.72])
    a.ball((-4.35, 6.35, 3.82), (1.95, 1.7, 1.3), rot=(0, 0, -35), k=0.3)
    a.ball((-1.3, 3.85, 3.6), (1.3, 1.0, 1.06), rot=(0, 0, -35), k=0.08)
    a.line([(1.7, 1.75, 3.62), (2.55, 1.1, 3.62), (2.72, 0.56, 3.62)], [0.72, 0.6, 0.5])
    pts, tris = a.skin(230, 0.15, mirror=False)
    twice(m, "Braco", rose, pts, tris, "Metal")

    # a cabeça
    top = crown(m, high, big)
    h = Clay(0.5)
    h.ball((-5.3, 10.0, 0), (2.4, 2.35, 2.75))
    h.ball((-4.4, 9.0, 1.65), (1.5, 1.4, 1.5), pair=True)
    h.bone((-3.9, 9.3, 0), (-2.2, 8.97, 0), 1.35, 1.12, k=0.4, flat=(1, 0.95, 1.12))
    h.ball((-3.1, 7.95, 0), (1.3, 0.7, 1.3), k=0.3)
    h.bone((-3.15, 11.35, 0.9), (-3.9, 11.55, 2.2), 0.4, 0.34, k=0.35, pair=True)
    h.ball((-2.95, 10.6, 1.62), (0.6, 0.66, 0.74), k=0.3, cut=True, pair=True)
    h.bone((-6.2, 9.6, 0), (-7.0, 6.8, 0), 1.7, 1.95, k=0.5, flat=(1, 1, 1.12))
    h.slice((-1.4, 8.95, 0), (1, 0, 0), k=0.1)
    h.slice((-5.3, 7.2, 0), (-0.12, -1, 0), k=0.1)
    paint(top, h, 460, ("Cabeca", rose, "Metal"), cell=0.18)
    gaze(top, h, (1, 10.66, 1.74), (-1, 0, 0.02), 0.76, glow, ink, rose, pupil=0.56, look=0.5, out=0.03, lids=0.42, slant=0.2, glow=True, glint=pale, lid_mat=METAL, segments=11)
    spots(top, h, "Bochecha", deep, [((1, 9.1, 2.65), 0.4, dict(way=(-1, 0, 0)))], sides=9, out=0.03, wide=1.2, dome=1.0)
    for s in SIDES:
        stroke(top, h, "Boca", ink, [(-1.9, 7.92, 0), (-2.1, 7.92, 0.7 * s), (-2.7, 8.1, 1.5 * s), (-3.2, 8.6, 2.3 * s)], 0.1, n=2)
    # o disco do segredo gira em volta do focinho; o focinho fica parado
    q = Sub(top)
    q.at = aim((-1.4, 8.95, 0), (1, 0, 0)) @ lp.place(rot=(0, 0, -90))
    q.lathe("Disco", gold, [(0.88, 0.0), (0.96, 0.42), (1.34, 0.44), (1.48, 0.24), (1.48, -0.2)], segments=17, **METAL)
    for k in range(8):
        a0 = 2 * math.pi * k / 8
        q.box("Disco", ink, (0.34 if k % 2 == 0 else 0.22, 0.06, 0.12), (1.18 * math.cos(a0), 0.46, 1.18 * math.sin(a0)), (0, -math.degrees(a0), 0))
    q.dome("Focinho", pale, 0.92, 0.36, segments=12, rings=2)
    for s in SIDES:
        q.dome("Boca", ink, 0.19, 0.06, pos=(0.02, 0.31, s * 0.33), rot=(12 * s, 0, 0), scale=(1.75, 1, 1), segments=8, rings=2)
    # as orelhas dobradas para a frente
    o = Clay(0.2)
    o.bone((-5.1, 11.3, 1.75), (-4.9, 12.75, 2.75), 1.2, 0.8, flat=(0.36, 1, 1))
    o.bone((-4.9, 12.8, 2.75), (-3.6, 12.3, 3.3), 0.78, 0.12, flat=(1, 0.42, 1))
    inner_ear = egg((-4.55, 11.9, 2.2), (0.42, 1.0, 0.72), rot=(30, 0, 0))
    pts, tris = o.skin(96, 0.14, mirror=False)
    pts, inner, outer = split(o, pts, tris, inner_ear)
    twice(top, "Orelha", deep, pts, inner)
    twice(top, "Orelha", rose, pts, outer, "Metal")
    # a fenda e a moeda
    soft(top, "Fenda", gold, (1.1, 0.4, 3.1), (-5.4, 12.3, 0), 0.5, plane="XZ", bevel=0.12, segments=1, **METAL)
    rbox(top, "Fenda", ink, (0.5, 0.42, 2.5), (-5.4, 12.33, 0))
    coin(top, "Moeda", gold, deep, (-5.4, 12.95, 0), (1, 0, 0), 1.24, sides=14, **METAL)
    # a costura de ouro, da fenda até o colar, com os rebites
    seam = [back(h, y, 0, 0.02) for y in (12.0, 11.5, 10.9, 10.2, 9.4, 8.7)]
    top.tube("Costura", gold, [tuple(q) for q in seam], 0.3, segments=6, cap_rings=1, **METAL)
    for q in seam[1:-1]:
        spike(top, pale, q + (-0.27, 0.05, 0), (-1, 0.15, 0), 0.17, 0.13, label="Rebite", segments=6, **METAL)
    seam = [h.onto(np.array([q]))[0] for q in ((-4.6, 12.3, 0), (-3.7, 11.7, 0), (-3.1, 11.0, 0), (-2.6, 10.2, 0))]
    top.tube("Costura", gold, [tuple(q) for q in seam], 0.24, segments=6, cap_rings=1, **METAL)
    for q in seam[:-1]:
        n = h.normal(q[None])[0]
        spike(top, pale, q + n * 0.22, n, 0.15, 0.12, label="Rebite", segments=6, **METAL)

    # o casco e as pulseiras de ouro
    twice(m, "Casco", deep, *hooves())
    way = np.array((1, -0.7, 0)) / math.hypot(1, 0.7)
    up = np.array((-way[1], way[0], 0))
    for s in SIDES:
        for p, r, w in (((-2.75, 4.95, s * 3.64), 1.08, 0.72), ((1.1, 2.18, s * 3.61), 0.86, 1.1)):
            band(m, "Pulseira", gold, p, way, r, w, thick=0.16, segments=12, kind="step", **METAL)
        band(m, "Pulseira", deep, (1.1, 2.18, s * 3.61), way, 0.94, 0.4, thick=0.14, segments=12, kind="flat")
        medal(m, "Pulseira", gold, deep, np.array((-2.75, 4.95, s * 3.64)) + up * 1.18, up + (0.45, 0, 0), 0.66)

    # o corpo redondo
    b = Clay(0.55)
    b.ball((-6.9, 6.9, 0), (2.0, 2.3, 3.2))
    b.ball((-7.0, 4.9, 0), (2.35, 3.6, 3.45))
    b.ball((-7.2, 2.8, 0), (2.5, 2.7, 3.7))
    b.ball((-7.3, 1.5, 2.9), (1.9, 1.6, 1.5), k=0.22, pair=True)
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 0.03, 0), (0, -1, 0), k=0.02)
    paint(m, b, 270, ("Corpo", rose, "Metal"), cell=0.24)
    # a porta do cofre com o volante
    d = Sub(m)
    d.at = aim(door, (-1, 0, 0)) @ lp.place(rot=(0, 0, -90))
    d.lathe("Porta", gold, [(2.7, -0.9), (2.7, 0.1), (2.5, 0.3), (2.12, 0.3), (2.02, 0.1)], segments=20, **METAL)
    d.lathe("Porta", wine, [(2.06, 0.12), (1.6, 0.26), (1.5, 0.14), (0.0, 0.14)], segments=18)
    for k in range(8):
        a0 = 2 * math.pi * (k + 0.5) / 8
        spike(d, pale, (2.32 * math.cos(a0), 0.3, 2.32 * math.sin(a0)), (0, 1, 0.001), 0.18, 0.14, label="Rebite", segments=6, **METAL)
    d.torus("Volante", gold, 1.0, 0.15, pos=(0, 0.72, 0), segments=12, tube_segments=4, **METAL)
    for k in range(5):
        a0 = 2 * math.pi * k / 5
        u, w = math.cos(a0), math.sin(a0)
        d.box("Volante", gold, (1.5, 0.16, 0.2), (0.75 * u, 0.7, 0.75 * w), (0, -math.degrees(a0), 0), **METAL)
        q = Sub(d)
        q.at = aim((1.4 * u, 0.7, 1.4 * w), (u, 0, w)) @ lp.place(rot=(0, 0, -90))
        q.lathe("Volante", deep, [(0.12, 0.0), (0.27, 0.18), (0.0, 0.42)], segments=5)
    d.lathe("Volante", gold, [(0.52, 0.1), (0.46, 0.8), (0.0, 0.98)], segments=9, **METAL)
    for y in (door[1] + 1, door[1] - 1):  # as dobradiças
        m.cylinder("Rebite", gold, 0.95, 0.3, pos=(-9.1, y, 2.68), segments=8, bevel=0.06, **METAL)
    # o colar de moedas
    ring = Sub(m, (-6.8, 8.85, 0), (0, 0, -14), scale=(1, 1, 1.1))
    ring.torus("Colar", gold, 2.4, 0.24, segments=18, tube_segments=5, **METAL)
    for k in range(7):
        a0 = math.radians(180 + 33 * (k - 3))
        medal(ring, "Colar", gold, deep, (2.56 * math.cos(a0), -0.24, 2.56 * math.sin(a0)), (math.cos(a0), -0.12, math.sin(a0)), 0.66, sides=10)
    # o rabo de mola
    spring = [(-9.2 - 0.13 * k, 1.35 + 0.55 * math.sin(0.9 * k) * (1 - 0.03 * k), 0.55 * math.cos(0.9 * k) * (1 - 0.03 * k)) for k in range(13)]
    m.tube("Rabo", rose, spring, [0.3 - 0.014 * k for k in range(13)], segments=6, cap_rings=1, **METAL)
    # as pilhas de moedas
    for s in SIDES:
        stack(m, gold, -1.0, s * 4.64, 0.76, 6 if s > 0 else 4, seed=s, **METAL)
        stack(m, gold, -8.7, s * 4.5, 0.8, 3 if s > 0 else 5, seed=5 + s, **METAL)
        medal(m, "Moedas", gold, deep, (-2.5, 0.74, s * 4.85), (0.1, 0.32, s), 0.74, back_=True)
    return e.done()


# ------------------------------------------------------------------------------------------------------------------------------------------ 10


def star(r, inner=0.5, points=5):
    """O contorno da estrela, com uma ponta para cima."""
    return [((r if k % 2 == 0 else r * inner) * math.sin(math.pi * k / points), (r if k % 2 == 0 else r * inner) * math.cos(math.pi * k / points)) for k in range(2 * points)][::-1]


def boto():
    """O boto da lenda: o boto cor-de-rosa de chapéu branco e gravata, com a lua cheia nascendo atrás dele e a água roxa em volta. As mangas do paletó
    branco são os corrimãos, com o punho de ouro e as nadadeiras no chão. Do lado da praça, um boto saltando na frente da lua, as nuvens, o paletó, a
    cauda saindo da água e as vitórias-régias."""
    pink, blush, white, night = c(255, 128, 180), c(255, 212, 226), c(255, 250, 246), c(56, 32, 118)
    water, moon, crater, leaf = c(124, 76, 230), c(232, 218, 255), c(190, 168, 240), c(74, 178, 92)
    gold, ink, glow = c(255, 200, 70), c(36, 20, 60), c(204, 128, 255)
    high, big = 7.9, 1.2
    disk, tail = (-9.9, 12.3, 0), (-8.9, 1.2, 0)
    e = Guarda(10, movers={"Chapeu": (put(high, big, (-6.9, 11.7, 0)), (0, 0, 1)), "Lua": (disk, (1, 0, 0)), "Cauda": (tail, (0, 1, 0))}, keep=("Corpo", "Onda"), hides=("Palpebra",), sharp=lp.ORGANIC_ANGLE, far=3480)
    m = e.m
    e.arch(night, segments=1, steps=3)
    e.deck(night, c(30, 18, 48), gold, gold, rail_mat=METAL)
    e.arch(gold, depth=1.0, x=-5.2, inner=IN - 0.16, low=TOP_IN - 0.16, out=OUT - 0.62, high=TOP_OUT - 0.5, r=1.2, r_in=0.6, bevel=0.1, segments=1, foot=0.4, steps=3, label="Friso", **METAL)
    e.hollow(ink)
    e.screen(ink, gold, **METAL)
    e.motor(water, white)

    # as mangas: os corrimãos, com as dobras do pano
    a = Clay(0.16)
    a.line([(-5.2, 6.5, 3.72), (-3.4, 5.35, 3.64), (-1.5, 3.95, 3.58), (0.6, 2.5, 3.6)], [1.1, 1.06, 0.98, 1.0])
    a.ball((-4.5, 6.4, 3.8), (1.85, 1.68, 1.3), rot=(0, 0, -32), k=0.3)
    a.ball((-2.0, 4.3, 3.6), (0.9, 1.16, 1.14), rot=(0, 0, -34))
    a.ball((-0.75, 3.4, 3.58), (0.75, 1.1, 1.1), rot=(0, 0, -34))
    a.line([(0.6, 2.5, 3.6), (1.7, 1.7, 3.64), (3.1, 0.62, 3.84)], [0.84, 0.62, 0.44])
    pts, tris = a.skin(214, 0.15, mirror=False)
    twice(m, "Braco", white, pts, tris)

    # a cabeça: a testa bem redonda e o bico comprido e fino, com a boca clara embaixo
    top = crown(m, high, big)
    h = Clay(0.4)
    h.ball((-5.5, 9.9, 0), (2.25, 2.1, 2.3))
    h.ball((-4.35, 10.5, 0), (1.55, 1.25, 1.6), k=0.35)
    h.ball((-4.5, 9.0, 1.2), (1.4, 1.15, 1.1), pair=True)
    h.line([(-3.7, 9.3, 0), (-2.4, 8.8, 0), (-1.1, 8.36, 0), (-0.2, 8.2, 0)], [0.98, 0.68, 0.52, 0.42], flat=(1, 0.84, 1.1), k=0.3)
    h.line([(-3.9, 8.45, 0), (-2.5, 8.08, 0), (-1.3, 7.76, 0), (-0.55, 7.68, 0)], [0.9, 0.56, 0.42, 0.3], flat=(1, 0.8, 1.08), k=0.12)
    h.bone((-6.2, 9.6, 0), (-7.0, 6.8, 0), 2.0, 2.3, k=0.8)
    h.slice((-5.3, 7.3, 0), (-0.12, -1, 0), k=0.1)
    low = either(egg((-1.9, 7.75, 0), (2.7, 0.55, 1.6), rot=(0, 0, -16)), egg((-4.4, 7.7, 0), (2.4, 1.3, 2.0)))
    paint(top, h, 505, ("Cabeca", pink, ""), [("Cabeca", blush, "", low)], cell=0.16)
    gaze(top, h, (1, 9.95, 1.72), (-1, 0, 0.02), 0.62, glow, ink, pink, pupil=0.54, look=0.42, out=0.03, lids=0.36, slant=-0.1, glow=True, glint=white)
    for s in SIDES:
        stroke(top, h, "Boca", night, [(0.1, 7.92, 0.05 * s), (-0.7, 7.96, 0.5 * s), (-2.0, 8.4, 0.74 * s), (-3.0, 8.66, 1.25 * s), (-3.55, 9.2, 2.0 * s)], 0.07, n=2)
        stroke(top, h, "Boca", night, [(-2.95, 11.0, 1.0 * s), (-3.15, 11.26, 1.55 * s), (-3.75, 11.1, 2.1 * s)], 0.14, n=2)
    # o chapéu branco de aba larga, um pouco de lado, com a fita roxa
    hat = Sub(top, (-5.6, 11.75, 0), (8, 0, -9), label="Chapeu")
    hat.lathe("Chapeu", white, [(1.7, -0.04), (2.4, -0.06), (3.12, 0.3), (2.96, 0.4), (2.3, 0.16), (1.78, 0.2)], segments=16)
    w = Clay(0.25)
    w.bone((0, 0.3, 0), (0, 1.75, 0), 1.86, 1.62, flat=(0.94, 0.62, 1.04))
    w.bone((-0.9, 2.95, 0), (1.9, 2.75, 0), 0.4, 0.56, k=0.4, cut=True)
    w.slice((0, 0.1, 0), (0, -1, 0), k=0.02)
    lay(hat, "Chapeu", white, *w.skin(146, 0.15))
    hat.add("Chapeu", water, shape_band, None, profile=[(2.02, 0.16), (1.98, 0.8), (1.76, 0.88)], segments=16)
    # a gravata-borboleta em cima da tela
    g = Clay(0.12)
    g.ball((-4.3, 7.72, 0.85), (0.3, 0.52, 0.72), pair=True)
    g.bone((-4.3, 7.72, 0), (-4.3, 7.72, 0.7), 0.2, 0.3, pair=True)
    lay(m, "Gravata", water, *g.skin(120, 0.12))
    m.sphere("Gravata", gold, 0.28, pos=(-4.1, 7.72, 0), segments=8, rings=5, **METAL)

    # o punho da camisa, o do paletó e as nadadeiras
    way = np.array((1, -0.69, 0)) / math.hypot(1, 0.69)
    up = np.array((-way[1], way[0], 0))
    for s in SIDES:
        p = np.array((0.9, 2.3, s * 3.6))
        band(m, "Punho", water, p, way, 1.04, 1.0, thick=0.14, segments=12, kind="step")
        for t in (-0.52, 0.52):
            band(m, "Punho", gold, p + way * t, way, 1.08, 0.24, thick=0.16, segments=12, **METAL)
        band(m, "Punho", white, p + way * 0.86, way, 0.84, 0.6, thick=0.12, segments=12, kind="step")
        for t in (-0.24, 0.24):
            spike(m, gold, p + up * 1.16 + way * t, up, 0.2, 0.17, label="Punho", segments=7, **METAL)
    f = Clay(0.16)
    f.line([(1.6, 1.8, 3.62), (2.5, 1.16, 3.7), (3.5, 0.6, 4.0)], [0.76, 0.96, 0.9], flat=(1, 0.66, 1.1))
    f.bone((3.3, 0.62, 3.9), (4.7, 0.3, 4.72), 0.8, 0.2, flat=(1, 0.5, 1.1))
    f.bone((3.1, 0.62, 3.6), (4.5, 0.3, 3.5), 0.7, 0.24, flat=(1, 0.5, 1.1))
    f.slice((0, 0.03, 0), (0, -1, 0))
    twice(m, "Nadadeira", pink, *f.skin(140, 0.13, mirror=False))

    # o corpo: o paletó branco, com a costura, o cinto e os botões de ouro
    b = Clay(0.5)
    b.ball((-6.9, 7.2, 0), (1.95, 1.9, 3.15))
    b.ball((-7.0, 5.2, 0), (2.05, 3.2, 2.95))
    b.ball((-7.1, 2.9, 0), (2.15, 2.4, 3.0))
    b.slice((-5.9, 0, 0), (1, 0, 0), k=0.1)
    b.slice((0, 0.4, 0), (0, -1, 0), k=0.02)
    paint(m, b, 290, ("Corpo", white, ""), cell=0.22)
    m.tube("Costura", gold, [tuple(back(b, y, 0)) for y in (7.4, 6.4, 5.4, 4.4, 3.4, 2.4)], 0.08, segments=4, cap_rings=1, **METAL)
    belt = [tuple(back(b, 5.0, z, 0.04)) for z in np.linspace(-2.2, 2.2, 7)]
    m.tube("Costura", gold, belt, 0.3, segments=6, cap_rings=1, **METAL)
    for s in SIDES:
        spike(m, water, back(b, 5.0, s * 1.6, 0.3), (-1, 0, 0.3 * s), 0.34, 0.2, label="Costura", segments=8)
        for path in (((7.5, 2.7), (6.7, 2.2), (5.9, 1.8), (5.3, 1.6)), ((4.7, 1.6), (3.8, 1.75), (2.9, 2.05), (1.9, 2.5))):
            m.tube("Costura", gold, [tuple(back(b, y, s * z)) for y, z in path], 0.07, segments=4, cap_rings=1, **METAL)
    # a lua cheia atrás do chapéu, com as manchas dela
    r = 5.2
    m.lathe("Lua", moon, [(0.0, -0.42), (r * 0.6, -0.33), (r * 0.92, -0.17), (r, 0.0), (r * 0.92, 0.17), (r * 0.6, 0.33), (0.0, 0.42)], pos=disk, rot=(0, 0, -90), segments=26)
    face = Clay()
    face.ball(disk, (0.42, r, r))
    for k, (y, z, q) in enumerate(((2.4, 1.5, 1.1), (-0.6, -2.7, 1.15), (2.4, -1.9, 0.62), (-1.7, 1.1, 0.8), (0.3, 3.5, 0.66), (0.5, -0.5, 0.5), (4.2, -0.4, 0.44), (-0.8, 2.6, 0.4))):
        for t in SIDES:
            if t < 0 or math.hypot(y, z) > 3.3:  # na frente, o chapéu tapa as do meio
                p = (disk[0] + 3 * t, disk[1] + y, z)
                lay(m, "Lua", crater, *spot(face, p, q, way=(-t, 0, 0), out=0.035, sides=10 if q > 0.6 else 8, wave=0.08, seed=k, edge=0.92, dome=0.5))
    # o boto saltando na frente da lua, para quem passa na praça saber quem ele é
    x = -10.46
    j = Clay(0.22)
    j.line([(x, 10.6, -2.9), (x, 11.5, -2.4), (x, 12.85, -1.35), (x, 13.5, 0.05), (x, 13.15, 1.35), (x, 12.55, 2.1)], [0.2, 0.36, 0.78, 0.98, 0.9, 0.7], flat=(0.5, 1, 1))
    j.line([(x, 12.35, 2.3), (x, 11.75, 2.85), (x, 11.05, 3.4)], [0.5, 0.3, 0.2], flat=(0.6, 1, 1))
    j.bone((x, 14.1, -0.2), (x, 15.1, -1.05), 0.56, 0.12, flat=(0.4, 1, 1))
    j.bone((x - 0.15, 12.7, 0.9), (x - 0.25, 11.3, 0.3), 0.42, 0.16, flat=(0.4, 1, 1))
    for y, z in ((10.95, -4.3), (9.45, -2.05)):
        j.bone((x, 10.6, -2.9), (x, y, z), 0.44, 0.12, flat=(0.4, 1, 1), k=0.12)
    j.slice((x + 0.3, 0, 0), (1, 0, 0))
    pts, light, dark = split(j, *j.skin(250, 0.13, mirror=False), egg((x, 11.0, 0.3), (3, 1.75, 2.6)))
    lay(m, "Salto", pink, pts, dark)
    lay(m, "Salto", blush, pts, light)
    m.sphere("Salto", ink, 0.14, pos=(x - 0.36, 12.75, 2.15), segments=6, rings=4)
    # as nuvens que abraçam a lua, com as estrelas
    n = Clay(0.2)
    for x, y, z, q in ((-9.5, 8.0, 2.5, 0.95), (-9.7, 8.6, 3.8, 1.2), (-9.4, 8.3, 4.9, 0.7), (-9.8, 7.7, 3.5, 0.85), (-9.5, 7.6, 1.5, 0.7)):
        n.ball((x, y, z), (q * 0.9, q * 0.8, q))
    twice(m, "Nuvem", water, *n.skin(130, 0.17, mirror=False))
    for x, y, z, q, tilt in ((-10.55, 8.25, 2.35, 0.62, 12), (-10.5, 9.0, 4.0, 0.42, -14)):
        for s in SIDES:
            m.prism("Estrela", gold, star(q), 0.24, pos=(x, y, s * z), rot=(tilt * s, 0, 0), plane="ZY", **METAL)

    # a água em volta: uma onda só, que abraça os lados e as costas, com a espuma na crista
    turns = np.radians(np.linspace(-90, 90, 17))
    sides = np.linspace(1.7, -6.3, 11)[:-1]

    def shore(out, high, back_=None):
        """Uma volta da água: `out` studs para fora do pé da esteira (`back_`, nas costas) e `high` da altura da crista naquele ponto."""
        far = out if back_ is None else back_
        line = [(float(x), -4.15 - out) for x in sides] + [(-6.3 - (2.9 + far) * math.cos(t), (4.15 + far) * math.sin(t)) for t in turns] + [(float(x), 4.15 + out) for x in sides[::-1]]
        mid = (len(line) - 1) / 2
        return [(x, high * (1.2 + 0.34 * math.cos(0.79 * (k - mid))) * min(1.0, 0.25 + (1.7 - x) / 2), z) for k, (x, z) in enumerate(line)]
    lay(m, "Onda", water, *sheet([shore(-1.0, 0.6, -1.9), shore(0.1, 1.0), shore(0.62, 0.62), shore(1.15, 0.0)]))
    top_line = shore(0.1, 1.0)
    m.tube("Espuma", white, top_line, [0.12 + 0.2 * max(0.0, y - 0.7) for _, y, _ in top_line], segments=5, cap_rings=1)
    # a cauda que sai da água, virada para a praça
    k = Clay(0.25)
    k.line([(-8.6, 0.4, 0), (-9.7, 1.2, 0), (-10.1, 2.5, 0), (-10.1, 3.4, 0)], [1.0, 0.72, 0.46, 0.36])
    k.line([(-10.1, 3.2, 0.1), (-10.2, 4.0, 1.0), (-10.15, 4.15, 2.0), (-9.95, 3.7, 2.9)], [0.6, 0.66, 0.46, 0.08], flat=(0.4, 1, 1), pair=True)
    lay(m, "Cauda", pink, *k.skin(180, 0.13))
    for x, z, q in ((-9.6, 0.9, 0.42), (-10.2, 0.45, 0.34), (-9.7, -0.95, 0.38), (-10.3, -0.4, 0.3)):
        m.sphere("Espuma", white, q, pos=(x, 0.95, z), segments=7, rings=4)
    # as vitórias-régias na beira da água, uma com a flor aberta
    for x, z, r, turn in ((-9.25, 4.0, 1.25, 10), (-8.95, -4.25, 1.1, -20), (-10.25, -2.75, 0.72, 40)):
        pad = Sub(m, (x, 0.5, z), (0, turn, -5))
        pad.lathe("Folha", leaf, [(0.0, 0.0), (r * 0.84, 0.02), (r * 0.96, 0.26), (r, 0.22), (r * 0.9, -0.12), (r * 0.5, -0.4)], segments=13)
    flower = Sub(m, (-9.25, 0.58, 4.0), (0, 0, -5))
    for count, reach, high, w, color, shift in ((8, 0.98, 0.42, 0.52, pink, 0.0), (6, 0.66, 0.74, 0.44, blush, 0.5)):
        for k in range(count):
            t = 2 * math.pi * (k + shift) / count
            u = np.array((math.cos(t), 0.0, math.sin(t)))
            points, faces = plume(u * 0.12, u * reach + (0, high, 0), np.array((0, 1.0, 0)) - u * 0.4, w, thick=0.1, belly=-0.12, shape=LOCK)
            lay(flower, "Flor", color, points, faces)
    flower.sphere("Flor", gold, 0.22, pos=(0, 0.24, 0), segments=7, rings=4)
    return e.done()


ALL = {6: arara, 7: touro, 8: tatu, 9: porco, 10: boto}


def build():
    return [ALL[n]() for n in sorted(ALL)]


if __name__ == "__main__":
    lp.run(build)
