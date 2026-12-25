"""A praça nova (pedido do dono, 25/12: "a praça faz bem mais feita também"): o piso inteiro, o banco redondo e o caminho das bases. Chão do
mundo em y = 0, peça Pivot na origem. As medidas moram no builder/plaza.py (PISO, BANCO e CAMINHO), que o gerador e os testes também usam.

  PisoPraca     o piso da praça redonda (o centro é a origem, o X aponta para a avenida). De fora para dentro: o meio-fio de pedras de ponta
                redonda, aberto na boca de cada caminho; o anel de calçadão, com as ondas escuras correndo em volta; a rosa dos ventos de doze
                pontas, uma para cada saída (a da avenida é dourada: aponta para onde se rouba); e o anel de mármore do chafariz. É UMA superfície só,
                recortada (nada por cima de nada: não cintila de longe), na mesma altura dos cilindros que colidem
  BancoPraca    o banco em arco, que segue a volta da praça: a frente (+Z, como o decor.bench) olha para o chafariz
  CaminhoPraca  o caminho de pedra da praça até a base, de lajes de ponta redonda (o comprido é o Z; a ponta da praça é o +Z)"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import plaza as pz  # noqa: E402
from RuaNova import facing, inset, mesh_of, oblong, up  # noqa: E402

CREAM = lp.rgb(236, 228, 212)  # o claro do calçadão
WAVE = lp.rgb(92, 90, 104)  # o escuro dele: grafite, não preto (o preto pesava demais no meio da grama)
SAND = lp.rgb(233, 214, 180)
CLAY, CLAY_DARK = lp.rgb(228, 150, 112), lp.rgb(192, 106, 78)  # a rosa dos ventos: o lado claro e o lado escuro de cada ponta
GOLD, GOLD_DARK = lp.rgb(255, 198, 62), lp.rgb(226, 158, 40)
MARBLE, MARBLE_DARK = lp.rgb(246, 242, 234), lp.rgb(228, 222, 212)
STONE, JOINT = lp.rgb(214, 206, 194), lp.rgb(150, 142, 132)
WOOD, WOOD_LIGHT = lp.rgb(186, 116, 62), lp.rgb(208, 138, 78)
IRON = lp.rgb(48, 54, 74)
GLOW = lp.rgb(255, 226, 150)
SLABS = (lp.rgb(226, 214, 194), lp.rgb(216, 203, 182), lp.rgb(235, 225, 207))
ROUGH = "Concrete"  # o chão é áspero, como a rua; o ouro e o mármore são lisos


def at(r, a, y):
    """O ponto do raio r, no ângulo a (graus; o X é o 0 e o +Z é o 90, como no builder)."""
    t = math.radians(a)
    return r * math.cos(t), y, r * math.sin(t)


def ring(m, label, color, inner, outer, y, n, material=ROUGH, a0=0.0, a1=360.0):
    """Um anel deitado: inner e outer são raios (números) ou contas do ângulo; y é a altura, ou (a de dentro, a de fora); n é o número de
    pedaços iguais, ou a lista dos ângulos (bends)."""
    f = inner if callable(inner) else lambda a: inner
    g = outer if callable(outer) else lambda a: outer
    y0, y1 = y if isinstance(y, tuple) else (y, y)
    spots = n if isinstance(n, list) else [a0 + (a1 - a0) * k / n for k in range(n + 1)]
    faces = [up([at(f(a), a, y0), at(g(a), a, y1), at(g(b), b, y1), at(f(b), b, y0)]) for a, b in zip(spots, spots[1:])]
    mesh_of(m, label, color, faces, material)


def bends(waves, steps, slope):
    """Os ângulos de uma volta inteira com `waves` ondas de `steps` pontos, repartidos pela dobra: a onda (de inclinação máxima `slope`) vira o
    mesmo tanto em cada ponto, com mais pontos nas cristas e menos onde ela vai quase reta. Com pontos iguais a crista ficava com quina."""
    half, top = steps // 2, math.atan(slope)
    turn = [math.degrees(math.acos(max(-1.0, min(1.0, math.tan(top * (1 - 2 * k / half)) / slope)))) for k in range(half)]
    return [(360 * w + side + t) / waves for w in range(waves) for side in (0, 180) for t in turn] + [360.0]


def arc(r, a0, a1, y, n):
    return [at(r, a0 + (a1 - a0) * k / n, y) for k in range(n + 1)]


def lathe_ring(m, label, color, profile, n, material="", a0=0.0, a1=360.0):
    """Um friso em volta da praça: profile = [(raio, altura)...] de dentro para fora."""
    faces = []
    for k in range(n):
        a, b = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
            faces.append(up([at(r0, a, y0), at(r1, a, y1), at(r1, b, y1), at(r0, b, y0)]))
    mesh_of(m, label, color, faces, material)


def curb_stone(m, a0, a1):
    """Uma pedra do meio-fio da praça, do ângulo a0 ao a1: o alto redondo e as duas pontas também."""
    P = pz.PISO
    r0, r1, low, top = P["curb"][0], P["curb"][1], P["levels"][0] - 0.06, P["curb_top"]
    mid = (r0 + r1) / 2
    full = [(r0 + 0.02, low), (r0 + 0.1, top - 0.07), (r0 + 0.3, top), (mid, top + 0.012), (r1 - 0.32, top), (r1 - 0.1, top - 0.09), (r1, low - 0.14)]
    tip = [(r + (mid - r) * 0.06, y - 0.07) for r, y in full]
    gap, cut = P["joint"] / r1 * 57.3 / 2, 0.13 / r1 * 57.3
    rows = [(a0 + gap, tip), (a0 + gap + cut, full), ((a0 + a1) / 2, full), (a1 - gap - cut, full), (a1 - gap, tip)]
    faces = []
    for (a, pa), (b, pb) in zip(rows, rows[1:]):
        for k in range(len(full) - 1):
            faces.append(up([at(pa[k][0], a, pa[k][1]), at(pa[k + 1][0], a, pa[k + 1][1]), at(pb[k + 1][0], b, pb[k + 1][1]), at(pb[k][0], b, pb[k][1])]))
    mesh_of(m, "Pedra", STONE, faces, ROUGH)


def piso():
    P = pz.PISO
    m = lp.Model("PisoPraca", limit=P["tris"], view=(0.35, 1.6, 1.0), sharp=lp.ORGANIC_ANGLE)
    m.heavy = True  # a face grande manda na sombra: o chão fica chapado e só a beirada arredonda
    y_curb, y_line, y_walk, y_star, y_ring = P["levels"]

    # ---- o meio-fio: pedras de 7,5 graus, abertas (e rentes) na boca de cada caminho
    step = P["stone"]
    for k in range(round(360 / step)):
        a = k * step
        middle = a + step / 2
        door = any(abs((middle - e + 180) % 360 - 180) < half for e, half in P["exits"].items())
        if door:
            ring(m, "Soleira", CREAM, P["curb"][0], P["curb"][1] + 0.05, y_curb + 0.02, 3, a0=a, a1=a + step)
        else:
            curb_stone(m, a, a + step)
    ring(m, "Rejunte", JOINT, P["curb"][0] - 0.02, P["curb"][1] - 0.12, y_curb - 0.02, 96)
    # ---- a linha de barro entre o meio-fio e o calçadão
    lathe_ring(m, "Barro", CLAY_DARK, [(P["walk"][1], y_walk), (P["walk"][1] + 0.12, y_walk + 0.05), (P["curb"][0] - 0.12, y_walk + 0.05), (P["curb"][0], y_line)], 96, ROUGH)

    # ---- o calçadão: as faixas claras e escuras dividem as mesmas curvas
    inner, outer = P["walk"]
    waves, amp, half, count = P["waves"], P["amp"], P["band"] / 2, P["bands"]
    pitch = (outer - inner - 2 * (amp + half) - 2 * P["shore"]) / (count - 1)

    def edge(center, side):
        return lambda a: center + side * half + amp * math.sin(math.radians(a * waves))
    curves = [inner]
    for k in range(count):
        c = inner + P["shore"] + amp + half + pitch * k
        curves += [edge(c, -1), edge(c, 1)]
    curves.append(outer)
    n = bends(waves, P["smooth"], amp * waves / ((inner + outer) / 2))
    for k, (f, g) in enumerate(zip(curves, curves[1:])):
        dark = k % 2 == 1
        ring(m, "Onda" if dark else "Calcadao", WAVE if dark else CREAM, f, g, y_walk, n)

    # ---- a rosa dos ventos: cada ponta tem um lado claro e um escuro, e a da avenida é de ouro
    r0, r1 = P["star"]
    valley = P["valley"]
    for k in range(12):
        a = 30.0 * k
        tip = P["long"] if k % 3 == 0 else P["short"]
        gold = k == 0
        point, center = at(tip, a, y_star), at(r0, a, y_star)
        for side in (-1, 1):
            v, low = at(valley, a + 15 * side, y_star), arc(r0, a + 15 * side, a, y_star, 3)
            light = side > 0
            color = (GOLD if light else GOLD_DARK) if gold else (CLAY if light else CLAY_DARK)
            face = [point, v, *low]
            assert face[-1] == center
            mesh_of(m, ("Ouro" if gold else "Barro") + ("" if light else "Escuro"), color, [up(face)], ROUGH)
        # a areia entre esta ponta e a próxima
        b = a + 30.0
        nxt = P["long"] if (k + 1) % 3 == 0 else P["short"]
        out = arc(r1, a, b, y_star, 8)
        v = at(valley, a + 15, y_star)
        faces = [up([v, out[4], *([out[j] for j in range(3, -1, -1)]), point]), up([v, at(nxt, b, y_star), *([out[j] for j in range(8, 3, -1)])])]
        mesh_of(m, "Areia", SAND, faces, ROUGH)
    # (a linha para no disco da estrela, que passa por cima dela: as pontas ficam embaixo do aro de ouro)
    sx, sz, sr = P["spawn"]
    far, mid = math.hypot(sx, sz), (r1 + inner) / 2
    hide = math.degrees(math.acos((mid ** 2 + far ** 2 - (sr + 0.1) ** 2) / (2 * mid * far)))
    star = math.degrees(math.atan2(sz, sx))
    lathe_ring(m, "Barro", CLAY_DARK, [(r1, y_star), (r1 + 0.12, y_star + 0.045), (inner - 0.12, y_star + 0.045), (inner, y_walk)], 92, ROUGH, a0=star + hide, a1=star - hide + 360)
    ring(m, "Areia", SAND, r1, inner, (y_star - 0.02, y_walk - 0.02), 4, a0=star - hide, a1=star + hide)

    # ---- o mármore em volta do chafariz, com o friso de ouro
    gold0 = P["gold"]
    tiles = 24
    for k in range(tiles):
        a = 360 / tiles * k
        ring(m, "Marmore" if k % 2 else "MarmoreClaro", MARBLE_DARK if k % 2 else MARBLE, 8.0, gold0, y_ring, 4, "", a0=a, a1=a + 360 / tiles)
    mesh_of(m, "MarmoreClaro", MARBLE, [up([at(8.0, 360 * j / 24, y_ring) for j in range(24)])], "")
    lathe_ring(m, "Ouro", GOLD, [(gold0, y_ring), (gold0 + 0.1, y_ring + 0.05), (r0 - 0.14, y_ring + 0.05), (r0, y_star)], 96, "")
    # ---- a moldura do disco da estrela, onde a pessoa nasce: um aro de ouro baixinho em volta dele (o disco passa por cima da areia e do calçadão)
    x, z, r = P["spawn"]
    rim = [(r - 0.1, y_star), (r + 0.03, y_star + 0.09), (r + 0.34, y_star + 0.09), (r + 0.5, y_line)]
    faces = []
    for k in range(40):
        a, b = 2 * math.pi * k / 40, 2 * math.pi * (k + 1) / 40
        for (r0_, y0), (r1_, y1) in zip(rim, rim[1:]):
            faces.append(up([(x + r0_ * math.cos(a), y0, z + r0_ * math.sin(a)), (x + r1_ * math.cos(a), y1, z + r1_ * math.sin(a)), (x + r1_ * math.cos(b), y1, z + r1_ * math.sin(b)),
                             (x + r0_ * math.cos(b), y0, z + r0_ * math.sin(b))]))
    mesh_of(m, "Ouro", GOLD, faces, "")

    # ---- as luzinhas do chão, no meio da linha de barro: de noite acendem em volta da praça inteira
    r = (P["walk"][1] + P["curb"][0]) / 2
    for k in range(P["lights"]):
        a = 360 / P["lights"] * (k + 0.5)
        x, _, z = at(r, a, 0)
        t = math.radians(a)
        ringed = [(x + 0.2 * math.cos(t + math.pi / 4 * j), z + 0.2 * math.sin(t + math.pi / 4 * j)) for j in range(8)]
        faces = [up([(px, y_walk + 0.1, pz_) for px, pz_ in ringed])]
        for (ax, az), (bx, bz) in zip(ringed, ringed[1:] + ringed[:1]):
            grow = 1.45
            faces.append(up([(ax, y_walk + 0.1, az), (bx, y_walk + 0.1, bz), (x + (bx - x) * grow, y_walk + 0.03, z + (bz - z) * grow), (x + (ax - x) * grow, y_walk + 0.03, z + (az - z) * grow)]))
        mesh_of(m, "Lampada", GLOW, faces, "")
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o banco em arco

def bent(m, label, color, section, a0, a1, n, material="", round_=0.62):
    """Uma peça que segue a volta da praça: section = [(raio, altura)...] em volta do corte dela; as duas pontas arredondam (o corte encolhe)."""
    R = pz.BANCO["radius"]
    cr, cy = sum(r for r, _ in section) / len(section), sum(y for _, y in section) / len(section)

    def row(a, k):
        t = math.radians(a)
        return [((cr + (r - cr) * k) * math.sin(t), cy + (y - cy) * k, R - (cr + (r - cr) * k) * math.cos(t)) for r, y in section]
    cut = 0.12 / R * 57.3
    stops = [(a0, round_), (a0 + cut, 1.0), *[(a0 + cut + (a1 - a0 - 2 * cut) * k / n, 1.0) for k in range(1, n)], (a1 - cut, 1.0), (a1, round_)]
    rows = [row(a, k) for a, k in stops]
    middle = [((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, (pa[2] + pb[2]) / 2) for pa, pb in zip(rows[len(rows) // 2], rows[len(rows) // 2])]
    faces, j = [], len(section)
    for a, b in zip(rows, rows[1:]):
        axis = [sum(p[c] for p in a) / j for c in range(3)]
        for k in range(j):
            q = [a[k], a[(k + 1) % j], b[(k + 1) % j], b[k]]
            center = [sum(p[c] for p in q) / 4 for c in range(3)]
            faces.append(facing(q, [center[c] - axis[c] if c != 0 else 0.0 for c in range(3)]))
    faces.append(facing(rows[0], (-1, 0, 0)))
    faces.append(facing(rows[-1], (1, 0, 0)))
    mesh_of(m, label, color, faces, material)
    return middle


def plank(cr, cy, wide, thick, tilt=0.0):
    """O corte de uma ripa de cantos redondos, com o meio em (raio, altura) e deitada tilt graus (0 = deitada, 90 = em pé)."""
    w, h, c = wide / 2, thick / 2, min(wide, thick) * 0.32
    flat = [(-w, -h + c), (-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c)]
    t = math.radians(tilt)
    return [(cr + x * math.cos(t) - y * math.sin(t), cy + x * math.sin(t) + y * math.cos(t)) for x, y in flat]


def banco():
    B = pz.BANCO
    m = lp.Model("BancoPraca", limit=B["tris"], view=(0.7, 0.75, 1.5), sharp=lp.ORGANIC_ANGLE)
    R, half, seat, back = B["radius"], B["half"], B["seat"], B["back"]

    # as ripas: quatro no assento, em duas madeiras, e três no encosto, que deita um pouco para trás
    for k, dr in enumerate((-0.66, -0.22, 0.22, 0.66)):
        bent(m, "Ripa" if k % 2 else "RipaClara", WOOD if k % 2 else WOOD_LIGHT, plank(R + dr, seat - 0.09 - (0.05 if k == 0 else 0), 0.38, 0.18, -14 if k == 0 else 0), -half, half, 5)
    lean = 12.0
    for k, up_ in enumerate((0.62, 1.12, 1.62)):
        dr = 0.98 + (up_ + 0.1) * math.tan(math.radians(lean))
        bent(m, "RipaClara" if k % 2 else "Ripa", WOOD_LIGHT if k % 2 else WOOD, plank(R + dr, seat + up_, 0.42, 0.17, 90 - lean), -half + 0.15, half - 0.15, 5)

    # os pés de ferro, com a curva de banco de praça antiga; os das pontas têm braço, e a bolinha de ouro em cima
    def spot(a, r, y):
        t = math.radians(a)
        return r * math.sin(t), y, R - r * math.cos(t)
    for a in (-half + 0.7, 0.0, half - 0.7):
        end = a != 0
        top = seat + 1.95
        m.tube("Ferro", IRON, [spot(a, R - 0.95, 0.0), spot(a, R - 0.62, 0.42), spot(a, R - 0.6, 0.95), spot(a, R - 0.78, seat - 0.26), spot(a, R + 0.2, seat - 0.27),
                               spot(a, R + 0.92, seat - 0.2), spot(a, R + 1.16, seat + 0.35), spot(a, R + 1.52, top)], 0.115, segments=6, cap_rings=1)
        m.tube("Ferro", IRON, [spot(a, R + 1.35, 0.0), spot(a, R + 0.92, 0.45), spot(a, R + 0.86, 0.95), spot(a, R + 0.95, seat - 0.16)], 0.115, segments=6, cap_rings=1)
        if end:
            m.tube("Ferro", IRON, [spot(a, R + 1.3, seat + 0.95), spot(a, R + 0.6, seat + 1.06), spot(a, R - 0.45, seat + 1.0), spot(a, R - 0.86, seat + 0.78), spot(a, R - 0.78, seat + 0.42),
                                   spot(a, R - 0.62, seat - 0.2)], 0.105, segments=6, cap_rings=1)
            m.sphere("Ouro", GOLD, 0.24, pos=spot(a, R + 1.56, top + 0.16), segments=8, rings=5)
        for r in (R - 0.95, R + 1.35):  # a sapata de cada pé
            x, _, z = spot(a, r, 0)
            m.cylinder("Ferro", IRON, 0.1, 0.22, pos=(x, 0.05, z), segments=8)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o caminho das bases

def caminho():
    C = pz.CAMINHO
    m = lp.Model("CaminhoPraca", limit=C["tris"], view=(1.4, 1.5, 0.6), sharp=lp.ORGANIC_ANGLE)
    m.heavy = True
    rng = random.Random(1225)
    length, top, half, gap = C["length"], C["top"], C["half"], C["joint"]
    # as lajes: duas por fileira, a junta do meio andando de um lado para o outro (nunca três tons iguais seguidos)
    count, last = round(length / C["slab"]), None
    faces = {k: [] for k in range(3)}
    for row in range(count):
        z0, z1 = -length / 2 + C["slab"] * row, -length / 2 + C["slab"] * (row + 1)
        split = (-1 if row % 2 else 1) * (0.62 + 0.5 * rng.random())
        for x0, x1 in ((-half, split), (split, half)):
            tone = rng.choice([k for k in range(3) if k != last])
            last = tone
            lift = rng.choice((0.0, 0.012, 0.024))
            outline = oblong((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - gap, z1 - z0 - gap, 0.34, 1)
            inner = inset(outline, 0.1)
            faces[tone].append(up([(x, top + lift, z) for x, z in inner]))
            n = len(outline)
            for k in range(n):
                a, b, c, d = outline[k], outline[(k + 1) % n], inner[(k + 1) % n], inner[k]
                faces[tone].append(facing([(a[0], top - 0.06, a[1]), (b[0], top - 0.06, b[1]), (c[0], top + lift, c[1]), (d[0], top + lift, d[1])], (0, 1, 0)))
    for tone, group in faces.items():
        mesh_of(m, f"Laje{'ABC'[tone]}", SLABS[tone], group, ROUGH)
    mesh_of(m, "Rejunte", JOINT, [up([(-half, top - 0.05, -length / 2), (half, top - 0.05, -length / 2), (half, top - 0.05, length / 2), (-half, top - 0.05, length / 2)])], ROUGH)
    # o meio-fio baixo dos dois lados, em pedras compridas de ponta redonda
    x0, x1 = C["curb"]
    high = C["curb_top"]
    full = [(x0, top - 0.06), (x0 + 0.13, high), (x1 - 0.15, high), (x1, -0.14)]
    middle = (x0 + x1) / 2
    tip = [(x + (middle - x) * 0.2, y - 0.09 if y > 0.05 else y) for x, y in full]
    stones = round(length / C["stone"])
    for side in (-1, 1):
        curb = []
        for k in range(stones):
            z0, z1 = -length / 2 + C["stone"] * k + gap / 2, -length / 2 + C["stone"] * (k + 1) - gap / 2
            rows = [(z0, tip), (z0 + 0.16, full), (z1 - 0.16, full), (z1, tip)]
            for (za, pa), (zb, pb) in zip(rows, rows[1:]):
                for j in range(3):
                    curb.append(facing([(side * pa[j][0], pa[j][1], za), (side * pa[j + 1][0], pa[j + 1][1], za), (side * pb[j + 1][0], pb[j + 1][1], zb), (side * pb[j][0], pb[j][1], zb)],
                                       (side * (-1, 0, 1)[j], 0.4, 0)))
        mesh_of(m, "Pedra", STONE, curb, ROUGH)
    m.pivot()
    return m


def build():
    return [piso(), banco(), caminho()]


if __name__ == "__main__":
    lp.run(build)
