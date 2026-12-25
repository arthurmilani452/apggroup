"""A rua nova: o meio-fio de pedra, o que fica nele (quina, rampa, boca de lobo, água) e o que fica no asfalto (bueiro, lombada, tachão, remendo,
trinca e tinta). Chão em y = 0, peça Pivot na origem, a frente (-Z) para a pista.

NO MEIO-FIO (a Pivot em y = 0 do mundo e em |z| = 24,45, o meio da pedra; X ao longo da rua). Todos têm o mesmo perfil nas pontas, com meia junta
de cada lado: um encosta no outro e a emenda sai igual às do meio (só o rejunte passa da ponta, por dentro da pedra do vizinho).
  RuaMeioFio        20 studs, quatro pedras de 5: a face inclinada, o alto redondo (y = 0,45), a sarjeta funda (y = 0,03), a lasca, o gasto do pneu e
                    uma pedra rachada. Para encher a avenida com poucas peças o mapa estica este (até umas 2,6 vezes) e o curto: a junta, a lasca e
                    a rachadura deles nascem mais finas no X (TIGHT) e chegam lá na medida das da quina, da rampa e da boca de lobo, que não esticam
  RuaMeioFioCurto   uma pedra só (5 studs), para fechar a conta de um trecho
  RuaMeioFioQuina   a esquina: um quarto de volta. A Pivot é o MEIO da curva, a 6 studs do meio da pedra. Uma ponta em (0, -6), a outra em (6, 0).
                    Ela cobre sozinha o quadrado de 7,45 (0 a 7,45 no X, -7,45 a 0 no Z): a ponta de asfalto, a sarjeta, a pedra e, por dentro da
                    curva, o canto da calçada com um sol de pedra portuguesa. O mapa só põe retângulos em volta
  RuaRampa          6 studs: a pedra desce até a calçada, a rampa azul da cadeira de rodas e o piso tátil amarelo
  RuaBocaLobo       5 studs: a boca de lobo, com as orelhas do lobo, a grade (uma barra torta) e um bicho mascarado preso lá dentro
  RuaAgua           a água de depois da chuva, com um barquinho de panfleto: vai POR CIMA de um RuaMeioFio (a mesma Pivot e o mesmo giro), só em alguns
                    trechos. Pintada de areia, é a beirada da Praia e a do Deserto
  Neon e Nobre      RuaMeioFio, RuaMeioFioCurto e RuaMeioFioQuina com o friso que acende (Cidade Neon) e com o filete de ouro (Bairro Nobre), de pedra
                    polida: a âncora troca a cor, não o material, por isso são peças próprias
O asfalto (e a colisão dele) para em |z| = 23,00, onde a sarjeta começa: por cima dela a sarjeta não aparece.

NO ASFALTO (a Pivot no alto da pista, y = 0,12). O que tem lado de ler olha para -Z: a seta aponta para -Z e o DEVAGAR se lê andando para -Z.
  RuaBueiro         a tampa de ferro com o porquinho mascarado engolindo a moeda (aro de 2,8)
  RuaLombada        de sarjeta a sarjeta (46 no Z), 3 de fundo no X, 0,45 de alto
  RuaTachao         0,5: o amarelo com o vidrinho que brilha dos dois lados do X
  RuaRemendo1 a 3   o recorte com a marca do rolo, o redondo com as patinhas do gato e a vala da companhia de água
  RuaTrinca1 a 3    a comprida, a teia e a que virou canteiro
  RuaFaixa          a faixa de pedestre da avenida (listras no X, atravessa os 46 de asfalto no Z); RuaFaixaRua, a da travessa (14 de asfalto).
                    RuaFaixaGasta e RuaFaixaRuaGasta: as mesmas, comidas pelo pneu (Bairro e Deserto)
  RuaSeta           2,6 de largo, 8 de comprido
  RuaDevagar        DEVAGAR ou SLOW (NomePt e NomeEn: uma malha por idioma, como nas entradas)

Os rótulos que a âncora repinta (Color_<Rótulo>), pela zona: Pedra, Sarjeta e Racha (o meio-fio), Agua e Brilho (a água), Friso, Filete; Asfalto, Calcada
e Raio (a quina); Remendo, Rolo, Piche e Trinca (o asfalto) e Gasto (a faixa gasta). A tinta é branca em toda parte e o amarelo também não muda. As cores
de cada zona estão em tools/preview/rua.py, que monta a rua de prova."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.geometry import tessellate_polygon  # noqa: E402

H = lambda text: tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))  # noqa: E731
STONE_COLOR, GUTTER_COLOR, WATER = H("FAF8F2"), H("AEB0BA"), H("71828F")
PAINT, YELLOW, BLACK, AGED, TORN = H("F6F5F0"), H("FFCB2E"), H("26262E"), H("EFECE2"), H("61636C")
BLUE, ASPHALT, WALK_COLOR, RAY = H("2C70CE"), H("70727C"), H("ECE0CA"), H("C4523A")
PATCH, ROLLED, TAR, CRACK, WORN = H("4E5262"), H("5C6172"), H("2E303A"), H("3A3C48"), H("6E707A")  # em ordem: a massa nova, a marca do rolo, o piche, a trinca e o raspado
GRASS, PINK, FUR, DARK, GLOW, SPLIT, SHINE, FLYER = H("56B84E"), H("FF9AB4"), H("8A82A0"), H("16141E"), H("FFE98A"), H("8E90A0"), H("E6F1F8"), H("FF8A70")
IRON, STEEL, RELIEF, GOLD = H("30384E"), H("4E5870"), H("A3ABBE"), H("FFC440")

# ------------------------------------------------------------------------------------------------- as medidas do meio-fio
# o corte, visto de lado: (z, y), da pista (-Z) para a calçada; a origem é o meio da pedra (|z| = 24,45 no mundo)
CURB = [(-0.44, -0.01), (-0.35, 0.30), (-0.27, 0.41), (-0.13, 0.45), (0.33, 0.45), (0.49, 0.28)]  # a última mergulha na calçada
GUTTER = [(-1.50, 0.11), (-0.74, 0.036), (-0.34, 0.026)]  # sai de dentro da beirada do asfalto, desce até o fundo e entra por baixo da pedra
JOINT, CUT, DEEP = 0.035, 0.09, 0.06  # meia junta, a beirada redonda da ponta da pedra e quanto ela afunda
TUCK = 0.14  # quanto o rejunte entra por dentro da pedra do vizinho (nos dois pedaços que esticam, 0,10)
LAP = 0.02  # quanto a sarjeta e o friso passam da ponta
DIP = (0.01, 0.024, 0.018)  # quanto cada ponto da sarjeta afunda na ponta (a junta do concreto): nunca até y = 0, onde passa o gramado da zona
TIGHT = {20.0: 0.42, 5.0: 0.65}  # quanto da junta, da lasca e do resto fica no X dos dois pedaços que o mapa estica, o de 20 e o curto
BED = DEEP + 0.004  # a que fundura fica o rejunte: rente à ponta da pedra, sem fresta entre os dois
LENGTH, STONE, RADIUS = 20.0, 5.0, 6.0  # o pedaço inteiro, cada pedra e o raio da quina (no meio da pedra)
CROSSING = 46.0  # o asfalto, de sarjeta a sarjeta
ROAD, WALK, EDGE = 0.12, 0.30, -1.45  # o alto da pista, o da calçada e onde o asfalto para (|z| = 23,00)
CURB_TRIS, CORNER_TRIS, PIECE_TRIS = 220, 160, 500
ROUGH = {"Sarjeta", "Asfalto", "Remendo", "Rolo", "Piche", "Trinca", "Gasto"}  # o que é áspero (Concrete); o resto é liso como os outros modelos


# ------------------------------------------------------------------------------------------------- formas
def mesh_of(m, label, color, faces, material=""):
    """Junta as faces (listas de pontos, já com o lado certo para fora), soldando os pontos iguais."""
    bm, seen = bmesh.new(), {}
    for face in faces:
        ring = []
        for p in face:
            key = tuple(round(c, 5) for c in p)
            if key not in seen:
                seen[key] = bm.verts.new(p)
            if seen[key] not in ring:
                ring.append(seen[key])
        if len(ring) >= 3 and bm.faces.get(ring) is None:
            bm.faces.new(ring)
    mesh = bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, material or ("Concrete" if label in ROUGH else ""), mesh)


def shell(m, label, color, rows, material=""):
    """A casca entre linhas de pontos (todas com a mesma conta). De uma linha para a outra anda-se para +X e, dentro da linha, da pista para a
    calçada: a frente das faces olha para fora."""
    mesh_of(m, label, color, [(a[j], a[j + 1], b[j + 1], b[j]) for a, b in zip(rows, rows[1:]) for j in range(len(a) - 1)], material)


def up(face):
    """A face virada para cima."""
    a, b, c = (Vector(p) for p in face[:3])
    return list(face) if (b - a).cross(c - a).y >= 0 else list(face)[::-1]


def facing(face, way):
    """A face virada para `way`."""
    a, b, c = (Vector(p) for p in face[:3])
    return list(face) if (b - a).cross(c - a).dot(Vector(way)) >= 0 else list(face)[::-1]


def area(points):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2


def inset(points, d):
    """O contorno (x, z) encolhido em d (negativo: engordado)."""
    side, n, out = 1 if area(points) > 0 else -1, len(points), []
    for i, p in enumerate(points):
        a, b = Vector(p) - Vector(points[i - 1]), Vector(points[(i + 1) % n]) - Vector(p)
        na, nb = (Vector((-v.y, v.x)).normalized() * side for v in (a, b))
        t = na + nb
        k = t.length_squared
        out.append(tuple(Vector(p) + (t * min(2 / k, 2.0) if k > 1e-6 else na) * d))
    return out


def plate(m, label, color, outline, top, rim=0.05, base=-0.02, holes=(), material=""):
    """Uma chapinha no chão: a face de cima em y = top, com buracos, e a beirada inclinada (rim) que desce até base."""
    inner = inset(outline, rim) if rim else outline
    loops = [[Vector((x, 0, z)) for x, z in loop] for loop in (inner, *holes)]
    flat = [p for loop in loops for p in loop]
    faces = [up([(flat[i].x, top, flat[i].z) for i in t]) for t in tessellate_polygon(loops)]
    if rim:
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            faces.append(up([(*_at(outline[i], base),), (*_at(outline[j], base),), (*_at(inner[j], top),), (*_at(inner[i], top),)]))
    mesh_of(m, label, color, faces, material)


def _at(p, y):
    return p[0], y, p[1]


def oblong(cx, cz, w, d, r, steps=2):
    """Retângulo de cantos redondos, no chão."""
    hw, hd = w / 2, d / 2
    return [(cx + x, cz + z) for x, z in lp.rounded_outline([(-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd)], r, steps)]


def disc(cx, cz, r, n, turn=0.0, squash=1.0):
    return [(cx + r * math.cos(turn + 2 * math.pi * k / n), cz + r * squash * math.sin(turn + 2 * math.pi * k / n)) for k in range(n)]


def ragged(corners, step, amount, rng, soft=0.0):
    """O contorno com a beirada irregular: um ponto a cada `step`, cada um um pouco fora do lugar; soft come as quinas."""
    out, n = [], len(corners)
    for i, a in enumerate(corners):
        b = corners[(i + 1) % n]
        length = math.dist(a, b)
        side = (-(b[1] - a[1]) / length, (b[0] - a[0]) / length)
        ends = min(soft / length, 0.45)
        count = max(1, round(length * (1 - 2 * ends) / step))
        for k in range(count + (1 if soft else 0)):
            t = ends + (1 - 2 * ends) * k / count + (rng.uniform(-0.18, 0.18) / count if 0 < k < count else 0)
            off = rng.uniform(-amount, amount)
            out.append((a[0] + (b[0] - a[0]) * t + side[0] * off, a[1] + (b[1] - a[1]) * t + side[1] * off))
    return out


def ribbon(m, label, color, points, widths, y):
    """Uma fita deitada no chão (a trinca, o fio de piche): pontos (x, z) e a largura em cada um; largura 0 = ponta."""
    left, right = [], []
    for i, p in enumerate(points):
        a, b = Vector(points[max(i - 1, 0)]), Vector(points[min(i + 1, len(points) - 1)])
        d = (b - a).normalized()
        off = Vector((-d.y, d.x)) * widths[i] / 2
        left.append(_at(Vector(p) + off, y))
        right.append(_at(Vector(p) - off, y))
    mesh_of(m, label, color, [up(f) for f in [(left[i], right[i], right[i + 1], left[i + 1]) if widths[i] else (left[i], right[i + 1], left[i + 1])
                                              for i in range(len(points) - 1)]])


# ------------------------------------------------------------------------------------------------- o meio-fio
def sunk(profile, d):
    """O corte da pedra encolhido em d: a ponta redonda e o rejunte lá no fundo."""
    out = []
    for i, (z, y) in enumerate(profile):
        normal = Vector((0, 0))
        for a, b in ((i - 1, i), (i, i + 1)):
            if a >= 0 and b < len(profile):
                dz, dy = profile[b][0] - profile[a][0], profile[b][1] - profile[a][1]
                normal += Vector((-dy, dz)).normalized()
        normal.normalize()
        out.append((z - normal.x * d, y - normal.y * d))
    return out


def straight(x, z, y):
    return x, y, z


def around(x, z, y):
    """A esquina: x é o caminho andado no meio da pedra (0 na ponta da avenida), e o meio da curva é a origem."""
    a, r = x / RADIUS, RADIUS - z
    return r * math.sin(a), y, -r * math.cos(a)


def stone(m, a, b, path=straight, bites=(0.0, 0.0), inner=(), color=STONE_COLOR, profile=CURB, joint=JOINT, cut=CUT, deep=DEEP):
    """Uma pedra do meio-fio, de a até b: as duas pontas redondas e, com bites, a quina da frente lascada (só empurra os pontos: não pesa)."""
    low, rows = sunk(profile, deep), []
    soft = [0.0, 0.35, 1.0, 0.75, 0.1, 0.0]  # quanto cada ponto do corte entra na lasca
    for x, pts, bite in ((a + joint, low, bites[0]), (a + joint + cut, profile, bites[0] * 1.35), *((x, profile, 0.0) for x in inner),
                         (b - joint - cut, profile, -bites[1] * 1.35), (b - joint, low, -bites[1])):
        rows.append([path(x + bite * k, z, y - (abs(bite) * 0.35 * k if pts is low else 0)) for (z, y), k in zip(pts, soft)])
    shell(m, "Pedra", color, rows)


def mortar(m, spans, path=straight, caps=False):
    """O rejunte, da cor da sarjeta: aparece no fundo das juntas e atrás acaba um fio abaixo da calçada, para não abrir buraco."""
    low = [p for i, p in enumerate(sunk(CURB, BED)) if i in (0, 1, 3)] + [(0.47, WALK - 0.004)]
    for a, b in spans:
        shell(m, "Sarjeta", GUTTER_COLOR, [[path(x, z, y) for z, y in low] for x in (a, b)])
        if caps:  # as duas pontas fechadas: onde o meio-fio acaba sem vizinho não se vê a pedra oca
            for x, way in ((a, -1), (b, 1)):
                loop = [*low, (0.47, low[0][1])]
                mesh_of(m, "Sarjeta", GUTTER_COLOR, [facing([path(x, *loop[k]) for k in (0, i, i + 1)], (way, 0, 0)) for i in range(1, len(loop) - 1)])


def gutter(m, xs, path=straight, tight=1.0):
    """A sarjeta, com uma linha em cada x. Nas pontas ela afunda (DIP) e entra um tico por baixo da do pedaço do lado: não abre fresta. Devolve a
    beirada do lado do asfalto."""
    rows = [(xs[0] - LAP * tight, 1), *((x, 0) for x in xs[1:-1]), (xs[-1] + LAP * tight, 1)]
    rows = [[path(x, z, y - dip * end) for (z, y), dip in zip(GUTTER, DIP)] for x, end in rows]
    shell(m, "Sarjeta", GUTTER_COLOR, rows)
    return [row[0] for row in rows]


def bed(z):
    """A altura da sarjeta em z."""
    for (z0, y0), (z1, y1) in zip(GUTTER, GUTTER[1:]):
        if z <= z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return GUTTER[-1][1]


def water(m, shore, threads=(), foot=-0.40):
    """A água no fundo da sarjeta, da cor da pedra molhada: shore = (x, até que z ela chega[, até onde ela entra por trás]). A beirada mergulha no
    concreto e nas pontas ela some. threads = os fios de brilho, cada um uma lista de (x, quanto do caminho entre a margem e a pedra, largura)."""
    rows = [(x, z, back[0] if back else foot) for x, z, *back in shore]
    level = 0.057
    shell(m, "Agua", WATER, [[(x, min(bed(max(z, -1.4)) - 0.012, level), z), (x, level, back)] for x, z, back in rows])

    def on(x, t):
        """O ponto da lâmina de água em x, a t do caminho da margem até a pedra."""
        i = next(k for k in range(len(rows) - 1) if x <= rows[k + 1][0] + 1e-6)
        k = (x - rows[i][0]) / (rows[i + 1][0] - rows[i][0])
        z, back = (rows[i][j] + (rows[i + 1][j] - rows[i][j]) * k for j in (1, 2))
        y = min(bed(max(z, -1.4)) - 0.012, level)
        return x, y + (level - y) * t + 0.007, z + (back - z) * t
    for thread in threads:
        sides = [[(x, y, z + side * w / 2) for side in ((-1, 1) if w else (0,))] for (x, y, z), w in ((on(x, t), w) for x, t, w in thread)]
        mesh_of(m, "Brilho", SHINE, [up([*a, *b[::-1]]) for a, b in zip(sides, sides[1:])])


def skin(lift):
    """Quem acha um ponto na pele da pedra: at(s) = (z, y), com s medido ao longo do corte (0 = o pé da face), e o s de cada quina dele."""
    marks, out = [0.0], sunk(CURB, -lift)
    for a, b in zip(CURB, CURB[1:]):
        marks.append(marks[-1] + math.dist(a, b))

    def at(s):
        i = next((k for k in range(len(CURB) - 1) if s <= marks[k + 1]), len(CURB) - 2)
        t = (s - marks[i]) / (marks[i + 1] - marks[i])
        return tuple(p + (q - p) * t for p, q in zip(out[i], out[i + 1]))
    return at, marks


def worn(m, columns):
    """O gasto na quina da pedra, onde o pneu raspa: columns = (x, de onde, até onde)."""
    at, marks = skin(0.008)
    shell(m, "Sarjeta", GUTTER_COLOR, [[straight(x, *at(min(max(s, low), high))) for s in (low, *marks[1:3], high)] for x, low, high in columns])


def cracked(m, x, tight):
    """A pedra rachada: a linha que sobe a face e atravessa o alto, a partir de x."""
    at, marks = skin(0.007)
    line = [(0.0, 0.10, 0.0), (0.14, marks[1], 0.035), (0.04, marks[2], 0.05), (0.20, marks[3], 0.06), (0.10, marks[3] + 0.2, 0.045), (0.32, marks[4] - 0.02, 0.0)]
    rows = [[straight(x + (dx + side * w / 2) * tight, *at(s)) for side in ((-1, 1) if w else (0,))] for dx, s, w in line]
    mesh_of(m, "Racha", SPLIT, [facing([*a, *b[::-1]], (0, 0.7, -0.7)) for a, b in zip(rows, rows[1:])])


def curb_model(name, limit, view=(0.5, 0.7, -1.4)):
    m = lp.Model(name, limit=limit, view=view, sharp=lp.ORGANIC_ANGLE)
    m.heavy = True
    m.separate("Sarjeta")  # o rejunte só aparece pela fresta da junta: sozinho, ninguém o dá por escondido
    return m


# as duas zonas que ganham peça própria: o friso de luz e o filete de ouro (a tinta da âncora troca a cor, não o material)
TRIM = {"Neon": ("Friso", H("2A8699"), "Neon"), "Nobre": ("Filete", GOLD, "Metal")}
TRIM_CUT = {"Neon": [(-0.372, 0.235), (-0.36, 0.392), (-0.15, 0.448)], "Nobre": [(-0.361, 0.275), (-0.346, 0.39), (-0.225, 0.431)]}  # na quina da frente:
# aparece da pista e da calçada


def trim(m, zone, xs, path=straight):
    """O friso (ou o filete), corrido de ponta a ponta: passa por cima das juntas e continua no pedaço do lado."""
    label, color, material = TRIM[zone]
    shell(m, label, color, [[path(x, z, y) for z, y in TRIM_CUT[zone]] for x in xs], material)


def meio_fio(length=LENGTH, zone=""):
    m = curb_model(f"RuaMeioFio{'Curto' if length < LENGTH else ''}{zone}", CURB_TRIS)
    half, k = length / 2, TIGHT[length]
    cuts = [-half + STONE * i for i in range(round(length / STONE) + 1)]
    chips = ((0.0, 0.05), (0.02, 0.22), (0.04, 0.0), (0.16, 0.0)) if length > STONE else ((0.0, 0.10),)
    for (a, b), bites in zip(zip(cuts, cuts[1:]), chips):
        stone(m, a, b, bites=(0.0, 0.0) if zone else tuple(bite * k for bite in bites), joint=JOINT * k, cut=CUT * k)
    mortar(m, [(-half - 0.10, half + 0.10)], caps=True)
    gutter(m, (-half, -half + 0.07 * k, half - 0.07 * k, half), tight=k)
    if zone:
        trim(m, zone, (-half - LAP * k, half + LAP * k))
    elif length > STONE:
        rub = [(-0.93, 0.40, 0.49), (-0.71, 0.25, 0.57), (-0.28, 0.15, 0.60), (0.07, 0.23, 0.55), (0.47, 0.13, 0.60), (0.77, 0.27, 0.56), (0.93, 0.40, 0.48)]
        worn(m, [(-6.6 + x * k, low, high) for x, low, high in rub])
        cracked(m, 2.7, k)
    m.pivot()
    return m


def quina(zone=""):
    m = curb_model(f"RuaMeioFioQuina{zone}", CORNER_TRIS, (0.7, 0.8, -1.0))
    whole = RADIUS * math.pi / 2
    step = whole / 6
    if zone:  # uma pedra só, polida
        stone(m, 0, whole, around, inner=[step * k for k in range(1, 6)])
        trim(m, zone, [-LAP, *(step * k for k in range(1, 6)), whole + LAP], around)
    else:
        stone(m, 0, whole / 2, around, (0.0, 0.12), inner=(step, 2 * step))
        stone(m, whole / 2, whole, around, (0.03, 0.0), inner=(4 * step, 5 * step))
        low = [p for i, p in enumerate(sunk(CURB, BED)) if i in (0, 1, 4)] + [(0.47, WALK - 0.004)]
        shell(m, "Sarjeta", GUTTER_COLOR, [[around(whole / 2 + d, z, y) for z, y in low] for d in (-0.32, 0.32)])
    edge = gutter(m, [step * k for k in range(7)], around)
    # o que falta para o quadrado de 7,45: o asfalto por fora da curva, um fio abaixo da pista e colado na beirada da sarjeta...
    tip = (RADIUS - EDGE, ROAD - 0.005, EDGE - RADIUS)
    mesh_of(m, "Asfalto", ASPHALT, [up([tip, a, b]) for a, b in zip(edge, edge[1:])])
    # ...e, por dentro, o canto da calçada: um sol de pedra portuguesa
    near, turns = RADIUS + 0.1, [math.radians(a) for a in (0, 14, 25, 39.5, 50.5, 65, 76, 90)]
    arc = [_at((near * math.sin(a), -near * math.cos(a)), WALK) for a in turns]
    for k in range(7):
        mesh_of(m, *(("Raio", RAY) if k % 2 else ("Calcada", WALK_COLOR)), [up([(0, WALK, 0), arc[k], arc[k + 1]])])
    m.pivot()
    return m


def agua():
    """A água de depois da chuva: um fio torto, uma pocinha e um barquinho de papel. Deitada por cima do meio-fio seco, com a mesma Pivot dele."""
    m = curb_model("RuaAgua", CORNER_TRIS, (0.2, 1.0, -0.9))
    m.separate("Agua")
    water(m, [(-6.7, -0.43), (-6.2, -0.53), (-5.2, -0.50), (-4.3, -0.64), (-3.3, -0.56), (-2.2, -0.76), (-1.2, -0.68), (-0.3, -0.53), (0.6, -0.60), (1.5, -0.86), (2.3, -0.80),
              (3.0, -0.55), (3.6, -0.43)],
          [[(-5.9, 0.4, 0.0), (-4.4, 0.35, 0.04), (-3.2, 0.5, 0.0)], [(-2.7, 0.3, 0.0), (-2.0, 0.22, 0.06), (-1.0, 0.35, 0.045), (-0.2, 0.55, 0.0)],
           [(0.5, 0.45, 0.0), (0.95, 0.25, 0.05), (1.3, 0.2, 0.0)], [(2.15, 0.2, 0.0), (2.6, 0.3, 0.045), (3.1, 0.5, 0.0)]])
    water(m, [(4.7, -0.43), (5.1, -0.60), (5.7, -0.67), (6.2, -0.55), (6.6, -0.43)], [[(5.05, 0.5, 0.0), (5.5, 0.25, 0.05), (6.0, 0.4, 0.0)]])
    paper_boat(m, 1.78, 0.045, -0.64, math.radians(14))
    m.pivot()
    return m


def paper_boat(m, x, y, z, turn):
    """O barquinho dobrado num panfleto de loja: o casco de duas abas e a vela no meio."""
    c, s = math.cos(turn), math.sin(turn)
    bow, stern, left, right, top = (-0.42, 0.21, 0), (0.42, 0.21, 0), (-0.21, -0.01, 0), (0.21, -0.01, 0), (0, 0.45, 0)
    faces = [facing([(d * 0.15, 0.12, -0.03), (d * 0.15, 0.12, 0.03), top], (d, 0, 0)) for d in (-1, 1)]  # a grossura da vela
    for side in (-1, 1):
        rim, low, high = (0, 0.15, side * 0.15), (-0.15, 0.12, side * 0.03), (0.15, 0.12, side * 0.03)
        faces += [facing(f, (0, -0.3, side)) for f in ((bow, left, rim), (left, right, rim), (right, stern, rim))]  # a aba, por fora
        faces += [facing(f, (0, 1, 0)) for f in ((bow, rim, low), (rim, stern, high), (low, rim, high))]  # e por dentro
        faces.append(facing((low, high, top), (0, 0, side)))
    mesh_of(m, "Papel", FLYER, [[(x + px * c + pz * s, y + py, z + pz * c - px * s) for px, py, pz in f] for f in faces])


# ------------------------------------------------------------------------------------------------- a rampa e a boca de lobo
def slope(z):
    """A altura da rampa em z: do asfalto até a calçada."""
    return ROAD + 0.015 + (WALK - 0.005 - ROAD) * min(max((z - EDGE) / (0.47 - EDGE), 0), 1)


def rampa():
    m = curb_model("RuaRampa", PIECE_TRIS, (0.35, 0.9, -1.2))
    half, flat, melt = 3.0, 2.1, ((2.62, 0.3), (2.36, 0.8), (2.1, 1.0))  # a pedra derrete até a rampa: (x, quanto)

    def drop(x, z, y, t):
        return x, y + (slope(z) - y) * t, z
    for side in (-1, 1):
        order = (lambda rows: rows) if side < 0 else (lambda rows: rows[::-1])  # as linhas sempre andam para +X
        ends = [(half - JOINT, sunk(CURB, DEEP), 0.0), (half - JOINT - CUT, CURB, 0.0), *((x, CURB, t) for x, t in melt)]
        shell(m, "Pedra", STONE_COLOR, order([[drop(side * x, z, y, t) for z, y in pts] for x, pts, t in ends]))
        ends = [(half + LAP, 0.0, 1), (half - 0.07, 0.0, 0), *((x, t, 0) for x, t in melt[:-1]), (flat - 0.3, 1.0, 0.3)]  # acaba por baixo do azul
        shell(m, "Sarjeta", GUTTER_COLOR, order([[drop(side * x, z, y - dip * end, t if i else 0.0) for i, ((z, y), dip) in enumerate(zip(GUTTER, DIP))] for x, t, end in ends]))
        mortar(m, [sorted((side * (half - 0.32), side * (half + TUCK)))])
    # a rampa azul com a cadeira de rodas
    front = EDGE - 0.03  # a beirada passa por cima da do asfalto e dobra para dentro dela
    shell(m, "Azul", BLUE, [[(x, y, z) for z, y in ((front, 0.08), (front + 0.01, slope(front)), (0.45, slope(0.45)), (0.6, 0.28))] for x in (-flat, flat)])
    wheelchair(m, 0.0, -0.55)
    # o piso tátil: a placa amarela na calçada e as bolinhas
    plate(m, "Tatil", YELLOW, oblong(0, 1.24, 4.6, 1.4, 0.14, 1), WALK + 0.05, 0.05, WALK - 0.02)
    for i in range(9):
        for k in range(3):
            knob(m, "Tatil", YELLOW, -1.96 + 0.49 * i, 0.81 + 0.43 * k, WALK + 0.05)
    m.pivot()
    return m


def knob(m, label, color, x, z, y, r=0.16, h=0.055, n=6):
    """Uma bolinha do piso tátil: um cone tão baixo que a sombra lisa faz dele uma bolinha."""
    base = disc(x, z, r, n)
    mesh_of(m, label, color, [up([_at(base[i], y - 0.005), _at(base[(i + 1) % n], y - 0.005), (x, y + h, z)]) for i in range(n)])


def wheelchair(m, cx, cz, k=0.5):
    """A cadeira de rodas pintada na rampa (quem vem da rua lê de pé: a direita dele é -X)."""
    def lay(points):
        ground = [(cx - x * k, cz + y * k) for x, y in points]
        loop = [Vector((x, 0, z)) for x, z in ground]
        mesh_of(m, "Simbolo", PAINT, [up([(ground[i][0], slope(ground[i][1]) + 0.02, ground[i][1]) for i in t]) for t in tessellate_polygon([loop])])
    lay([(-0.32 + 0.21 * math.cos(2 * math.pi * i / 7), 1.24 + 0.21 * math.sin(2 * math.pi * i / 7)) for i in range(7)])  # a cabeça
    # o corpo, o braço, a coxa e a canela num traço só
    lay([(-0.46, 0.94), (-0.18, 0.94), (-0.14, 0.56), (0.36, 0.56), (0.36, 0.38), (-0.12, 0.38), (-0.10, 0.18), (0.50, 0.18), (0.78, -0.62),
         (1.02, -0.54), (1.08, -0.72), (0.66, -0.88), (0.36, -0.04), (-0.38, -0.04)])
    # a roda: três quartos de aro, aberta na frente
    turn = [math.radians(125 + 30 * i) for i in range(9)]
    lay([(-0.02 + 0.80 * math.cos(a), -0.30 + 0.80 * math.sin(a)) for a in turn] + [(-0.02 + 0.60 * math.cos(a), -0.30 + 0.60 * math.sin(a)) for a in turn[::-1]])


def boca_lobo():
    m = curb_model("RuaBocaLobo", PIECE_TRIS, (0.4, 0.45, -1.4))
    half = 2.5
    # as pontas de meio-fio, que entram nos lados da caixa
    for side in (-1, 1):
        rows = [[(side * x, y, z) for z, y in pts] for x, pts in ((half - JOINT, sunk(CURB, DEEP)), (half - JOINT - CUT, CURB), (1.9, CURB))]
        shell(m, "Pedra", STONE_COLOR, rows if side < 0 else rows[::-1])
        mortar(m, [sorted((side * (half - 0.32), side * (half + TUCK)))])
    gutter(m, (-half, -half + 0.07, half - 0.07, half))
    # a caixa de concreto: a boca por dentro, a cara, a quina redonda e o tampo que desce até a calçada
    def lean(y):
        return -0.47 + 0.14 * y
    mouth = [(-1.46, 0.0), (-1.46, 0.33), (-1.38, 0.47), (-1.22, 0.53), (0, 0.57), (1.22, 0.53), (1.38, 0.47), (1.46, 0.33), (1.46, 0.0)]
    face = [(-1.94, 0.0), (-1.94, 0.50), (-1.86, 0.70), (-1.62, 0.80), (0, 0.87), (1.62, 0.80), (1.86, 0.70), (1.94, 0.50), (1.94, 0.0)]
    skin = []
    for (mx, my), (fx, fy) in zip(mouth, face):
        out = 0.055 * (1 if fx > 0 else -1 if fx < 0 else 0)
        lift = 0.05 if fy > 0.6 else 0
        skin.append([(mx, my, lean(my) + 0.17), (mx, my, lean(my)), (fx, fy, lean(fy)), (fx + out, fy + lift, lean(fy) + 0.10), (fx + out, fy + lift, 0.50),
                     (fx, min(fy, 0.28), 0.64)])
    shell(m, "Pedra", STONE_COLOR, skin)
    for side in (-1, 1):  # as orelhas do lobo
        ear = lambda k, y, lean_back: [(side * 1.36 + k * dx, y, -0.05 + lean_back + k * dz) for dx, dz in ((-0.24, 0), (-0.1, -0.13), (0.1, -0.13), (0.24, 0), (0.0, 0.14))]
        rings = [ear(1.0, 0.80, 0.0), ear(0.72, 1.05, 0.02)]
        tip = (side * 1.44, 1.22, -0.01)
        faces = [facing([rings[0][i], rings[0][(i + 1) % 5], rings[1][(i + 1) % 5], rings[1][i]],
                        [sum(r[k] for r in (rings[0][i], rings[0][(i + 1) % 5])) / 2 - (side * 1.36, 0.8, -0.05)[k] for k in range(3)]) for i in range(5)]
        faces += [facing([rings[1][i], rings[1][(i + 1) % 5], tip], [sum(r[k] for r in (rings[1][i], rings[1][(i + 1) % 5])) / 2 - (side * 1.38, 0.95, -0.03)[k] for k in range(3)])
                  for i in range(5)]
        mesh_of(m, "Pedra", STONE_COLOR, faces)
    # lá dentro: escuro
    deep = [(x * 1.02, y, 0.40) for x, y in mouth]
    shell(m, "Escuro", DARK, [[d, (x, y, lean(y) + 0.17)] for d, (x, y) in zip(deep, mouth)])
    mesh_of(m, "Escuro", DARK, [facing(deep, (0, 0, -1))])
    # a água que chega e entra na boca, com o fio de brilho escorrendo para dentro
    m.separate("Agua")
    water(m, [(-2.42, -0.43), (-1.95, -0.62), (-1.46, -0.70, 0.40), (-0.35, -0.93, 0.40), (0.7, -0.72, 0.40), (1.46, -0.62, 0.40), (2.2, -0.43)],
          [[(-1.75, 0.3, 0.0), (-0.95, 0.16, 0.05), (-0.3, 0.3, 0.0)]])
    # a grade: uma barra torta, por onde ele espia
    for x in (-1.08, -0.70, -0.32, 0.88, 1.2):
        m.sweep("Grade", IRON, [(x, -0.02, -0.38), (x, 0.60, -0.32)], 0.055, segments=5, caps=False)
    m.sweep("Grade", IRON, [(0.52, -0.02, -0.38), (0.65, 0.22, -0.42), (0.55, 0.60, -0.32)], 0.055, segments=5, caps=False)
    # o bicho mascarado: o pelo, a máscara, os olhos que brilham, o focinho e as duas patinhas na beirada
    cx, cy, cz = 0.13, 0.27, -0.10
    m.sphere("Bicho", FUR, 0.27, pos=(cx, cy, cz + 0.12), scale=(1.15, 0.9, 0.8), segments=8, rings=4)
    m.dome("Escuro", DARK, 0.27, 0.09, pos=(cx, cy + 0.05, cz - 0.03), rot=(-90, 0, 0), scale=(1.0, 1.0, 0.42), segments=8, rings=2)
    for side in (-1, 1):
        ex, ey = cx + side * 0.118, cy + 0.055
        m.dome("Olhos", GLOW, 0.082, 0.05, pos=(ex, ey, cz - 0.09), rot=(-90, 0, 0), scale=(1.0, 1.0, 1.1), segments=6, rings=2, material="Neon")
        mesh_of(m, "Escuro", DARK, [facing([(ex - side * 0.012 + 0.032 * u, ey - 0.004 + 0.058 * v, cz - 0.150) for u, v in ((-1, 0), (0, 1), (1, 0), (0, -1))], (0, 0, -1))])
    for x, z in ((-0.33, -0.40), (0.625, -0.45)):  # as patinhas agarradas nas barras, de preso
        m.dome("Bicho", FUR, 0.10, 0.065, pos=(x, 0.21, z), rot=(-90, 0, 0), scale=(1.1, 1.0, 0.95), segments=8, rings=2)
    m.dome("Focinho", PINK, 0.05, 0.04, pos=(cx, cy - 0.07, cz - 0.10), rot=(-90, 0, 0), segments=5, rings=1)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- no asfalto
def paint_model(name, limit=PIECE_TRIS, view=(0.25, 1.0, 0.75)):
    m = lp.Model(name, limit=limit, view=view, sharp=lp.ORGANIC_ANGLE)
    m.heavy = True
    return m


def bueiro():
    m = paint_model("RuaBueiro")
    n = 18
    m.lathe("Aro", IRON, [(1.40, -0.02), (1.36, 0.055), (1.18, 0.075), (1.12, 0.03)], segments=n)
    mesh_of(m, "Tampa", STEEL, [up([_at(p, 0.045) for p in disc(0, 0, 1.15, n)])])

    def relief(label, color, points, top, rim=0.03, base=0.04, material=""):
        plate(m, label, color, [(u, -v) for u, v in points], top, rim, base, material=material)
    for k in range(18):  # as perolinhas de moeda em volta
        a = 2 * math.pi * (k + 0.5) / 18
        knob(m, "Relevo", RELIEF, 1.02 * math.cos(a), 1.02 * math.sin(a), 0.045, 0.075, 0.05)
    # o porquinho, de lado: o lombo, a orelha, o focinho, a barriga e as patas
    pig = [(-0.60, 0.02), (-0.57, 0.17), (-0.45, 0.31), (-0.25, 0.385), (0.0, 0.40), (0.19, 0.36), (0.24, 0.42), (0.25, 0.57), (0.40, 0.45), (0.52, 0.33), (0.64, 0.19),
           (0.80, 0.17), (0.84, 0.03), (0.80, -0.11), (0.65, -0.12), (0.56, -0.22), (0.40, -0.30), (0.36, -0.52), (0.28, -0.56), (0.13, -0.56), (0.08, -0.38), (-0.17, -0.385),
           (-0.21, -0.52), (-0.28, -0.56), (-0.42, -0.55), (-0.45, -0.28), (-0.56, -0.15)]
    relief("Relevo", RELIEF, [(u - 0.10, v - 0.05) for u, v in pig], 0.12, 0.045)
    m.sweep("Relevo", RELIEF, [(-0.68, 0.075, 0.06), (-0.80, 0.09, 0.03), (-0.84, 0.10, -0.09), (-0.75, 0.105, -0.14), (-0.70, 0.10, -0.06), (-0.77, 0.09, -0.02)],
            0.032, segments=3, caps=False)  # o rabinho enrolado
    for u in (0.64, 0.69):  # as ventas
        relief("Aro", IRON, [(u - 0.012, 0.01), (u + 0.012, 0.01), (u + 0.012, -0.05), (u - 0.012, -0.05)], 0.127, 0, 0.12)
    relief("Aro", IRON, [(0.40, -0.17), (0.50, -0.145), (0.55, -0.09), (0.52, -0.175), (0.42, -0.205)], 0.127, 0, 0.12)  # o sorrisinho
    relief("Aro", IRON, [(0.10, 0.22), (0.03, 0.15), (0.12, 0.12), (0.06, 0.03), (0.20, 0.04), (0.36, 0.01), (0.55, 0.03), (0.56, 0.14), (0.40, 0.20), (0.22, 0.19)], 0.135, 0.02, 0.10)  # a máscara
    relief("Moeda", GOLD, disc(0.38, 0.105, 0.055, 6), 0.155, 0.012, 0.12, "Metal")  # o olho
    relief("Aro", IRON, [(-0.34, 0.305), (0.0, 0.33), (0.0, 0.27), (-0.34, 0.245)], 0.125, 0.012, 0.10)  # a fenda
    relief("Moeda", GOLD, disc(-0.17, 0.62, 0.20, 10), 0.125, 0.035, material="Metal")  # a moeda caindo na fenda
    relief("Aro", IRON, [(-0.19, 0.72), (-0.15, 0.72), (-0.15, 0.52), (-0.19, 0.52)], 0.135, 0.008, 0.11)
    m.pivot()
    return m


def lombada():
    m = paint_model("RuaLombada", view=(-1.0, 0.8, 0.5))
    count, half = 23, CROSSING / 2
    xs = [-1.5, -1.2, -0.68, 0.0, 0.68, 1.2, 1.5]
    tall = [-0.02, 0.17, 0.385, 0.45, 0.385, 0.17, -0.02]
    width = 2 * half / count

    def row(z, k, lean):
        return [(x, max(y * k, -0.02), z + 0.42 * x * lean) for x, y in zip(xs, tall)][::-1]
    for i in range(count):
        a, b = -half + width * i, -half + width * (i + 1)
        rows = [row(a, 1.0, 1.0), row(b, 1.0, 1.0)]
        if i == 0:
            rows = [row(a, 0.0, 0.0), row(a + 0.22, 0.62, 0.25), row(a + 0.8, 1.0, 0.7), rows[1]]
        elif i == count - 1:
            rows = [rows[0], row(b - 0.8, 1.0, 0.7), row(b - 0.22, 0.62, 0.25), row(b, 0.0, 0.0)]
        label, color = ("Preto", BLACK) if i % 2 else ("Amarelo", YELLOW)
        mesh_of(m, label, color, [up((r[j], r[j + 1], s[j + 1], s[j])) for r, s in zip(rows, rows[1:]) for j in range(len(xs) - 1)])
    rng = random.Random(12)
    for lane in (-17.2, -10.6, 7.4, 13.8):  # onde os pneus raspam: a tinta sai no alto e o piche aparece
        for z in (lane - rng.uniform(0.7, 0.95), lane + rng.uniform(0.7, 0.95)):
            low, high = -rng.uniform(0.16, 0.34), rng.uniform(0.16, 0.34)
            for side in (-1, 1):  # cada metade deitada no lado dela da corcova
                a = rng.uniform(0.34, 0.6)
                edge = [(0, low), (a * rng.uniform(0.35, 0.6), low * rng.uniform(0.6, 1.2)), (a, rng.uniform(-0.1, 0.1)), (a * rng.uniform(0.4, 0.75), high * rng.uniform(0.5, 1.1)), (0, high)]
                mesh_of(m, "Gasto", WORN, [up([(side * x, 0.457 - 0.065 / 0.68 * x, z + v) for x, v in edge])])
    m.pivot()
    return m


def tachao():
    m = paint_model("RuaTachao", 80, (-1.2, 0.8, 0.7))

    def ring(w, d, r, y):
        return [(x, y, z) for x, z in oblong(0, 0, w, d, r, 1)]
    rings = [ring(0.46, 0.50, 0.08, -0.02), ring(0.46, 0.50, 0.08, 0.035), ring(0.20, 0.36, 0.05, 0.16)]
    faces = []
    for a, b in zip(rings, rings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            quad, way = [a[i], a[j], b[j], b[i]], (a[i][0] + a[j][0], 0.01, a[i][2] + a[j][2])
            if b is rings[2] and abs(a[i][0] - a[j][0]) < 1e-6:  # os dois lados do X: a moldura e, dentro dela, o vidrinho que brilha
                mid = [sum(p[k] for p in quad) / 4 for k in range(3)]
                glass = [tuple(mid[k] + (p[k] - mid[k]) * (0.62 if k != 2 else 0.80) for k in range(3)) for p in quad]
                faces += [facing([quad[k], quad[(k + 1) % 4], glass[(k + 1) % 4], glass[k]], way) for k in range(4)]
                mesh_of(m, "Vidrinho", GLOW, [facing(glass, way)], "Neon")
            else:
                faces.append(facing(quad, way))
    mesh_of(m, "Tachao", YELLOW, faces + [up(rings[-1])])
    m.pivot()
    return m


def patch(name, outline, view=(0.25, 1.0, 0.75)):
    """O remendo: o piche que sobrou em volta e a massa nova por cima."""
    m = paint_model(name, 220, view)
    wide = inset(outline, -0.15)
    mesh_of(m, "Piche", TAR, [up([_at(outline[i - 1], 0.012), _at(wide[i - 1], 0.008), _at(wide[i], 0.008), _at(outline[i], 0.012)]) for i in range(len(outline))])
    plate(m, "Remendo", PATCH, outline, 0.03, 0.09, 0.0)
    return m


def rolled(m, bars, r=0.11, y=0.036):
    """A marca do rolo: as passadas, um tom mais claras (r é o canto delas)."""
    for cx, cz, w, d in bars:
        mesh_of(m, "Rolo", ROLLED, [up([_at(p, y) for p in oblong(cx, cz, w, d, r, 1)])])


def paw(m, x, z, turn, k=1.0):
    """Uma patinha de gato afundada no piche fresco."""
    c, s = math.cos(turn), math.sin(turn)
    for dx, dz, r, n in ((0, 0.03, 0.125, 6), (-0.15, -0.10, 0.052, 4), (-0.055, -0.185, 0.056, 4), (0.055, -0.185, 0.056, 4), (0.15, -0.10, 0.052, 4)):
        px, pz = x + k * (dx * c - dz * s), z + k * (dx * s + dz * c)
        mesh_of(m, "Piche", TAR, [up([_at(p, 0.04) for p in disc(px, pz, r * k, n, turn)])])


def remendo1():
    rng = random.Random(4)
    m = patch("RuaRemendo1", ragged([(-2.7, -1.65), (2.7, -1.65), (2.7, 1.65), (-2.7, 1.65)], 0.95, 0.10, rng, 0.35))
    # duas passadas do rolo, cada uma com os degraus de onde ele parou e voltou
    rolled(m, [(-0.02, -0.74, 4.86, 1.14)])
    x = -2.34
    for wide in (2.9, 0.42, 0.34, 0.26):
        mesh_of(m, "Rolo", ROLLED, [up([_at(p, 0.036) for p in ((x, 0.12), (x + wide, 0.12), (x + wide, 1.26), (x, 1.26))])])
        x += wide + 0.07
    m.pivot()
    return m


def remendo2():
    rng = random.Random(9)
    blob = [(math.cos(a) * 1.75 * r, math.sin(a) * 1.35 * r) for a, r in ((2 * math.pi * k / 15, rng.uniform(0.88, 1.08)) for k in range(15))]
    m = patch("RuaRemendo2", blob)
    for i, (x, z) in enumerate(((-1.02, 0.62), (-0.62, 0.02), (0.0, 0.22), (0.36, -0.42), (0.98, -0.28))):
        paw(m, x, z, math.radians(66 + (7 if i % 2 else -7)), 1.12)
    m.pivot()
    return m


def remendo3():
    rng = random.Random(15)
    m = patch("RuaRemendo3", ragged([(-0.85, -5.2), (0.85, -5.2), (0.85, 5.2), (-0.85, 5.2)], 1.25, 0.09, rng, 0.25))
    rolled(m, [(-0.36, 0.0, 0.24, 9.2), (0.30, -1.9, 0.24, 5.2)])
    # o registro da água, que ficou no meio da vala
    plate(m, "Registro", STEEL, disc(0.3, 2.6, 0.34, 9), 0.07, 0.05, 0.02)
    mesh_of(m, "Registro", IRON, [up([_at(p, 0.076) for p in oblong(0.3, 2.6, 0.36, 0.09, 0.03, 1)])])
    m.pivot()
    return m


def crack(m, points, width, rng, y=0.018, wobble=0.10, ends=(0.0, 0.0)):
    """Uma trinca: a linha tremida, mais gorda no meio e fina nas pontas (ends: a largura nelas; o ramo já nasce largo no tronco)."""
    line = []
    for a, b in zip(points, points[1:]):
        steps = max(1, round(math.dist(a, b) / 0.55))
        line += [(a[0] + (b[0] - a[0]) * k / steps + (rng.uniform(-wobble, wobble) if k else 0),
                  a[1] + (b[1] - a[1]) * k / steps + (rng.uniform(-wobble, wobble) if k else 0)) for k in range(steps)]
    line.append(points[-1])
    n = len(line) - 1
    wide = [width * rng.uniform(0.6, 1.25) * (0.55 + 0.45 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    ribbon(m, "Trinca", CRACK, line, [ends[0], *wide[1:-1], ends[1]], y)


def trinca1():
    rng, m = random.Random(3), paint_model("RuaTrinca1", 160)
    crack(m, [(-3.6, 0.5), (-2.0, -0.2), (-0.6, 0.35), (1.0, -0.3), (2.4, 0.1), (3.7, -0.6)], 0.15, rng)
    crack(m, [(-0.62, 0.33), (-0.2, 1.1), (0.5, 1.6)], 0.10, rng, ends=(0.13, 0.0))
    crack(m, [(1.0, -0.28), (1.35, -1.0), (1.2, -1.7)], 0.10, rng, ends=(0.13, 0.0))
    crack(m, [(-2.0, -0.2), (-2.35, -0.9)], 0.08, rng, ends=(0.10, 0.0))
    m.pivot()
    return m


def trinca2():
    rng, m = random.Random(8), paint_model("RuaTrinca2", 200)
    # o casco de tartaruga: três cacos inteiros no meio e as pontas que correm para fora
    hubs = [(-1.25, -0.35), (-0.35, -0.85), (0.6, -0.6), (1.1, 0.25), (0.45, 0.85), (-0.6, 0.75), (-0.05, 0.05)]
    knot = (0.09, 0.09)
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (1, 6), (3, 6), (5, 6)):
        crack(m, [hubs[a], hubs[b]], 0.11, rng, wobble=0.07, ends=knot)
    for a, tip in ((0, (-2.3, -0.75)), (1, (-0.6, -1.75)), (2, (1.35, -1.5)), (3, (2.25, 0.5)), (4, (0.9, 1.75)), (5, (-1.15, 1.6))):
        crack(m, [hubs[a], tip], 0.09, rng, wobble=0.08, ends=(0.09, 0.0))
    m.pivot()
    return m


def trinca3():
    rng, m = random.Random(21), paint_model("RuaTrinca3", 200, (0.5, 0.6, 1.0))
    crack(m, [(-2.6, -0.6), (-1.2, 0.1), (0.1, -0.1), (1.3, 0.5), (2.7, 0.2)], 0.17, rng)
    crack(m, [(0.1, -0.1), (0.5, -1.0), (1.2, -1.4)], 0.10, rng, ends=(0.14, 0.0))
    # o mato que nasceu nela e a florzinha
    for cx, cz, blades, tall in ((0.05, -0.05, 7, 0.55), (-1.15, 0.12, 4, 0.36), (1.35, 0.48, 4, 0.3)):
        for i in range(blades):
            a = 2 * math.pi * i / blades + rng.uniform(-0.3, 0.3)
            reach, h, w = tall * rng.uniform(0.35, 0.65), tall * rng.uniform(0.7, 1.1), 0.05
            foot = [(cx + 0.05 * math.cos(a) + w * math.cos(b), 0.0, cz + 0.05 * math.sin(a) + w * math.sin(b)) for b in (a, a + 2.1, a + 4.2)]
            tip = (cx + reach * math.cos(a), h, cz + reach * math.sin(a))
            mesh_of(m, "Mato", GRASS, [facing([foot[j], foot[(j + 1) % 3], tip], [foot[j][k] + foot[(j + 1) % 3][k] - 2 * (cx + 0.05 * math.cos(a), 0, cz + 0.05 * math.sin(a))[k] for k in range(3)])
                                       for j in range(3)])
    m.sweep("Mato", GRASS, [(0.02, 0, -0.02), (0.0, 0.34, -0.08), (-0.07, 0.66, -0.05)], 0.024, segments=3, caps=False)
    top = Vector((-0.07, 0.67, -0.05))
    for i in range(7):  # as pétalas: cada uma uma telhinha, vista de cima e de baixo
        a = 2 * math.pi * i / 7
        out, across = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        ring = [top + out * 0.03, top + out * 0.13 + across * 0.05 + Vector((0, 0.025, 0)), top + out * 0.21 + Vector((0, -0.01, 0)), top + out * 0.13 - across * 0.05 + Vector((0, 0.025, 0))]
        mesh_of(m, "Flor", PAINT, [up([tuple(p) for p in ring]), up([tuple(p - Vector((0, 0.012, 0))) for p in ring])[::-1]])
    m.dome("Miolo", YELLOW, 0.062, 0.05, pos=tuple(top + Vector((0, 0.005, 0))), segments=7, rings=2)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- a tinta
THICK = 0.05  # a tinta é grossa: 0,05 acima do asfalto


def bite(outline, side, t, width, depth):
    """Uma mordida na beirada: no lado `side` do contorno (o índice do primeiro ponto dele), a t do caminho."""
    n = len(outline)
    a, b = Vector(outline[side % n]), Vector(outline[(side + 1) % n])
    d = (b - a).normalized()
    into = Vector((-d.y, d.x)) * (1 if area(outline) > 0 else -1)
    p = a.lerp(b, t)
    return outline[:side % n + 1] + [tuple(p - d * width / 2), tuple(p + into * depth), tuple(p + d * width / 2)] + outline[side % n + 1:]


def flake(cx, cz, length, width, rng):
    """Uma falha na tinta, comprida no sentido de quem passa com o pneu (X), de beirada torta."""
    shape = ((-0.5, 0.1), (-0.22, -0.42), (0.12, -0.2), (0.5, -0.35), (0.3, 0.32), (-0.1, 0.5))
    return [(cx + (x + rng.uniform(-0.06, 0.06)) * length, cz + (z + rng.uniform(-0.12, 0.12)) * width) for x, z in shape]


def zebra(name, count, wide, gap, limit=PIECE_TRIS, long=9.0, seed=5):
    m, rng = paint_model(name, limit, (0.6, 0.9, 0.5)), random.Random(seed)
    for i in range(count):
        z = (i - (count - 1) / 2) * (wide + gap)
        shape = oblong(0, z, long, wide, 0.5, 2)
        n = len(shape)
        longest = sorted(range(n), key=lambda k: -math.dist(shape[k], shape[(k + 1) % n]))[:2]
        size, room, holes = rng.uniform(1.3, 2.5), long / 2 - 0.6, []
        if i % 3 == 1:
            shape = bite(shape, longest[i // 3 % 2], rng.uniform(0.2, 0.8), rng.uniform(0.4, 0.9), rng.uniform(0.14, 0.3))
        else:
            holes = [flake(rng.uniform(-1, 1) * (room - size / 2), z + rng.uniform(-0.55, 0.55) * wide / 2, size, rng.uniform(0.22, 0.42), rng)]
        plate(m, "Tinta", PAINT, shape, THICK, 0.05, 0.0, holes)
    m.pivot()
    return m


def gasta(name, count, wide, gap, limit=PIECE_TRIS, long=9.0, seed=5, chips=5):
    """A mesma faixa depois de uns anos de pneu: a ponta comida, um rombo por onde se vê o asfalto e, na trilha das rodas, as lascas miúdas (chips em
    cada listra, da cor do asfalto da zona)."""
    m, rng = paint_model(name, limit, (0.6, 0.9, 0.5)), random.Random(seed)
    m.separate("Gasto")
    for i in range(count):
        z = (i - (count - 1) / 2) * (wide + gap)
        ends = [[(side * (long / 2 - rng.uniform(0.25, 0.75)), side * wide / 2), (side * (long / 2 - rng.uniform(0.0, 0.16)), side * (wide / 2 - rng.uniform(0.35, 0.8))),
                 (side * (long / 2 - rng.uniform(0.0, 0.3)), -side * (wide / 2 - rng.uniform(0.3, 0.8))), (side * (long / 2 - rng.uniform(0.25, 0.75)), -side * wide / 2)]
                for side in (-1, 1)]
        shape = [(x, z + dz) for end in ends for x, dz in end]
        if i % 3 == 0:  # a beirada mordida, num lado ou no outro
            shape = bite(shape, 3 if i % 2 else 7, rng.uniform(0.2, 0.8), rng.uniform(0.5, 1.2), rng.uniform(0.16, 0.34))
        track = z + (-1 if i % 2 else 1) * wide * rng.uniform(0.10, 0.2)  # por onde a roda passa
        size = long * rng.uniform(0.18, 0.3)
        hole = rng.uniform(-0.5, 0.5) * (long - 2.6 - size)
        plate(m, "Tinta", AGED, shape, THICK - 0.01, 0.05, 0.0, [flake(hole, track, size, wide * rng.uniform(0.16, 0.26), rng)])
        free = long - 1.8 - size - 0.4
        for k in range(chips):  # as lascas: duas soltas nas pontas do rombo e as outras espalhadas, umas de três pontas, outras de quatro ou cinco
            n = 3 + (i + k) % 3
            a, w = rng.uniform(0.07, 0.13) * n, wide * rng.uniform(0.022, 0.036) * (n - 1.5)
            if k < 2:
                x, cz = hole + (2 * k - 1) * (size / 2 + a + 0.08), track + wide * rng.uniform(-0.10, 0.10)
            else:
                x = -long / 2 + 0.9 + free * (k - 2 + rng.uniform(0.2, 0.8)) / (chips - 2)
                x += size + 0.4 if x > hole - size / 2 - 0.2 else 0
                cz = z + wide * rng.uniform(-0.33, 0.33)
            spokes = [(rng.uniform(0.7, 1.1), i + 2 * math.pi * q / n) for q in range(n)]
            mesh_of(m, "Gasto", TORN, [up([(x + a * r * math.cos(t), THICK - 0.003, cz + w * r * math.sin(t)) for r, t in spokes])])
    m.pivot()
    return m


def seta():
    m, rng = paint_model("RuaSeta", 160), random.Random(2)
    shape = [(-0.42, 4.0), (-0.42, -1.2), (-1.3, -0.95), (0.0, -4.0), (1.3, -0.95), (0.42, -1.2), (0.42, 4.0)]
    shape = bite(shape, 0, 0.55, 0.5, 0.2)
    plate(m, "Tinta", PAINT, shape, THICK, 0.05, 0.0, [[(0.0, 2.95), (0.12, 2.5), (0.04, 1.9), (0.16, 1.35), (-0.04, 1.7), (-0.08, 2.4)], [(-0.5, -1.45), (-0.2, -1.62), (0.1, -1.5), (-0.1, -1.85), (-0.45, -1.7)]])
    m.pivot()
    return m


# as letras de estrada: compridas no sentido de quem anda, para ler de pé. (u, v) com v para cima; cada uma: a largura, o contorno e os buracos
W, TALL, S, T = 1.16, 5.0, 0.36, 0.66  # a largura, o comprimento e a grossura dos traços em pé e deitados
LETTERS = {
    "D": (W, [(0, 0), (0.78, 0), (W, 0.75), (W, 4.25), (0.78, TALL), (0, TALL)], [[(S, T), (S, TALL - T), (0.66, TALL - T), (W - S, 3.95), (W - S, 1.05), (0.66, T)]]),
    "E": (1.02, [(0, 0), (1.02, 0), (1.02, T), (S, T), (S, 2.2), (0.88, 2.2), (0.88, 2.82), (S, 2.82), (S, TALL - T), (1.02, TALL - T), (1.02, TALL), (0, TALL)], []),
    "V": (1.24, [(0.42, 0), (0.82, 0), (1.24, TALL), (0.86, TALL), (0.62, 1.5), (0.38, TALL), (0, TALL)], []),
    "A": (1.24, [(0, 0), (0.37, 0), (0.45, 1.1), (0.79, 1.1), (0.87, 0), (1.24, 0), (0.83, TALL), (0.41, TALL)], [[(0.49, 1.72), (0.62, 3.7), (0.75, 1.72)]]),
    "G": (W, [(0.4, 0), (W, 0), (W, 2.65), (0.58, 2.65), (0.58, 2.05), (W - S, 2.05), (W - S, T), (0.5, T), (S, 1.05), (S, 3.95), (0.5, TALL - T), (W, TALL - T), (W, TALL),
              (0.4, TALL), (0, 4.25), (0, 0.75)], []),
    "R": (W, [(0, 0), (S, 0), (S, 1.9), (0.5, 1.9), (0.78, 0), (W, 0), (0.86, 2.05), (W, 2.6), (W, 4.3), (0.8, TALL), (0, TALL)],
          [[(S, 2.5), (S, TALL - T), (0.66, TALL - T), (W - S, 4.05), (W - S, 2.85), (0.66, 2.5)]]),
    "S": (W, [(0, 0), (0.78, 0), (W, 0.7), (W, 2.2), (0.8, 2.85), (0.44, 2.95), (S, 3.2), (S, 4.05), (0.5, TALL - T), (W, TALL - T), (W, TALL), (0.38, TALL), (0, 4.3),
              (0, 2.85), (0.36, 2.2), (0.72, 2.08), (W - S, 1.85), (W - S, 0.95), (0.66, T), (0, T)], []),
    "L": (0.98, [(0, 0), (0.98, 0), (0.98, T), (S, T), (S, TALL), (0, TALL)], []),
    "O": (1.22, [(0.4, 0), (0.82, 0), (1.22, 0.8), (1.22, 4.2), (0.82, TALL), (0.4, TALL), (0, 4.2), (0, 0.8)],
          [[(0.52, T), (S, 1.05), (S, 3.95), (0.52, TALL - T), (0.7, TALL - T), (1.22 - S, 3.95), (1.22 - S, 1.05), (0.7, T)]]),
    "W": (1.7, [(0.28, 0), (0.64, 0), (0.85, 2.6), (1.06, 0), (1.42, 0), (1.7, TALL), (1.35, TALL), (1.22, 1.9), (1.02, TALL * 0.82), (0.68, TALL * 0.82), (0.48, 1.9), (0.35, TALL),
                (0, TALL)], []),
}


def word(m, label, text, space=0.26, scale=1.0):
    total = sum(LETTERS[c][0] for c in text) + space * (len(text) - 1)
    u = -total / 2
    for c in text:
        wide, outline, holes = LETTERS[c]
        put = lambda loop: [((u + x) * scale, TALL / 2 - v) for x, v in loop]  # noqa: B023  (usado já)
        plate(m, label, PAINT, put(outline), THICK, 0.045, 0.0, [put(h) for h in holes])
        u += wide + space


def devagar():
    m = paint_model("RuaDevagar")
    m.separate("NomePt")
    m.separate("NomeEn")
    word(m, "NomePt", "DEVAGAR")
    word(m, "NomeEn", "SLOW", 0.42, 1.25)
    m.pivot()
    return m


def build():
    return [meio_fio(), meio_fio(STONE), quina(), rampa(), boca_lobo(), agua(), bueiro(), lombada(), tachao(), remendo1(), remendo2(), remendo3(), trinca1(),
            trinca2(), trinca3(), zebra("RuaFaixa", 11, 2.8, 1.4), zebra("RuaFaixaRua", 4, 2.2, 1.2, 200, 7.0, 11), gasta("RuaFaixaGasta", 11, 2.8, 1.4),
            gasta("RuaFaixaRuaGasta", 4, 2.2, 1.2, 200, 7.0, 11, 6), seta(), devagar(),
            *(make(*size, zone) for zone in ("Neon", "Nobre") for make, size in ((meio_fio, (LENGTH,)), (meio_fio, (STONE,)), (quina, ())))]


if __name__ == "__main__":
    lp.run(build)
