"""A tropa nova: os mesmos cinco policiais (Config.TroopLook), redesenhados. Corpo liso, farda azul-noite, azul vivo e ouro, e uma peça grande em cada um.

  Pol2Novato    Soldado Novato: o cogumelo; o quepe três números maior com a barra de luz em cima, os orelhões e o macarrão de piscina
  Pol2Magrela   Cabo Magrela: a torre; a gola-luneta, o farol em cima do quepinho, o rabo de cavalo gigante e a meia capa
  Pol2Coxinha   Sargento Coxinha: a bola; a pança que não coube na farda, o cinturão de campeão, o donut de distintivo e a coxinha gigante
  Pol2Lurdinha  Dona Lurdinha: o sino; o coque de dois andares com o giroflex, os óculos de ouro, o xale de franja e o chinelo gigante
  Pol2Bigode    Tenente Vassoura: peito de pombo, perninha fina, o bigode de vassoura, a capa curta e o quepe de gala

O corpo é o Pol2Corpo (Policia2Base.py) e o que está aqui é só de cada um; o rótulo diz o membro em que a peça vai soldada.
AS PATENTES: o fim do rótulo diz onde a peça aparece (Policia2Base.SHOWN, Config.TroopLook.Ranks.Shown): Rua, Tropa, Elite, Gala (rua e elite) ou Farda (rua e tropa);
o que não acaba assim está em todas. Assim o MESMO boneco troca o quepe pelo capacete e a capa pelo colete. Duas peças da mesma cor no mesmo membro viram uma só, mas nunca de uma patente para a outra.
O que a tela acende (GuardLife): HeadOlho e HeadIris (o olho), HeadViseiraTropa (a viseira), e as sirenes: o rótulo com Sirene (vermelha) e com Giro (azul).

Rodar: python3 avenida/art/blender/build_all.py Policia2      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=tropa [--patente=Elite])"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from Ladroes import MOUTH, UP, hem  # noqa: E402
from Pedestres import HEAD_Y, Loft, add_open, face, lock, oval, patch, shell, skull, smile  # noqa: E402
from Policia2Base import (AMBER, BLUE, GOLD, NIGHT, RED, SILVER, SIREN_BLUE, TRONCO, WHITE, Farda, Policial, Quepe, beacon, brows, corpo, curve, eyes, fist, gem, medal, helmet, near, panel,  # noqa: E402
                          pauldron, piping, plate, ring, rings, sheet, star, tunic, vest)  # noqa: E402

BOOT = lp.rgb(24, 26, 52)


def horn(m, label, color, path, sides=12, groove=0.12, deep=(0, 0, 1)):
    """Um chifre macio com sulcos (o lado do bigode, o rabo de cavalo): path = [(ponto, meia altura, meia fundura)]; o último ponto é o bico."""
    def shape(bm):
        spots, rows = [Vector(p) for p, *_ in path], []
        for i, (_, tall, wide) in enumerate(path[:-1]):
            go = (spots[i + 1] - spots[max(0, i - 1)]).normalized()
            back = (Vector(deep) - go * go.dot(Vector(deep))).normalized()
            up = back.cross(go)
            rows.append([spots[i] + (up * tall * math.sin(a) + back * wide * math.cos(a)) * (1.0 if k % 2 else 1 - groove) for k, a in ((k, 2 * math.pi * k / sides) for k in range(sides))])
        made = sheet(bm, rows, True)
        bm.faces.new(made[0])
        tip = bm.verts.new(spots[-1])
        for k in range(sides):
            bm.faces.new((made[-1][k], made[-1][(k + 1) % sides], tip))
    m.add(label, color, shape)


def strand(m, label, color, line, half):
    """Um fio claro por cima do cabelo: uma tira em telhado. line = [(ponto, quanto ele sai para a frente)]."""
    pts = [p - Vector((0, 0, out)) for p, out in line]
    path = []
    for i, p in enumerate(pts):
        go = (pts[min(len(pts) - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        out = (Vector((0, 0, -1)) - go * -go.z).normalized()
        k = 0.25 if i in (0, len(pts) - 1) else 1.0
        path.append((p, out * k, go.cross(out) * k))
    hem(m, label, color, path, [(-0.04, -half), (0.045, 0.0), (-0.04, half)], closed=False, middle=tuple(sum(pts, Vector()) / len(pts) + Vector((0, 0, 0.6))))


def whiskers(y0, z0):
    """A sombra macia do bigode: a de um rolo que faz a curva do bigode."""
    def normal(p):
        x = abs(p.x)
        y = y0 + 0.02 - 0.12 * math.sin(min(1.0, x / 0.7) * math.pi / 2) + 0.5 * max(0.0, x - 0.62) ** 1.6
        z = z0 - 0.1 + 0.34 * max(0.0, x - 0.4) ** 1.3
        slope = 0.8 * max(0.0, x - 0.62) ** 0.6
        d = Vector((-(1 if p.x > 0 else -1) * slope * (p.y - y), p.y - y, p.z - z))
        return d.normalized() if d.length > 1e-5 else Vector((0, 0, -1))
    return normal


def sweep_brush(m, label, color, path, x, tall=0.62, wide=0.13):
    """O escovão em cima do capacete: uma crista de cerdas, de lado a lado do caminho, com a ponta serrilhada."""
    n = len(path)
    top = []
    for i, p in enumerate(path):
        q = path[min(n - 1, i + 1)] - path[max(0, i - 1)]
        out = Vector((0, q.z, -q.y)).normalized()
        top.append(p + (out if out.y > 0 or i > 2 else -out) * tall * (0.72 + 0.28 * math.sin(math.pi * i / (n - 1))))
    k = 1 if x > 0 else -1

    def side(bm):
        sheet(bm, [[Vector((p.x + k * wide, p.y, p.z)) for p in path], [Vector((p.x + k * wide * 1.35, p.y, p.z)) for p in [a.lerp(b, 0.7) for a, b in zip(path, top)]], [Vector((0, p.y, p.z)) for p in top]])
    add_open(m, label, color, side, middle=tuple(sum(path, Vector()) / n - Vector((k * 0.5, 0, 0))))


def dragona(m, labels, colors, at, rx, rz, side, n=14, tilt=12, drop=0.36):
    """A dragona de gala: o prato fofo de ouro e, embaixo, a franja de ouro escuro, de cordões compridos e curtos."""
    where = lp.place(at, (0, 0, -side * tilt))

    def spot(i, r, y):
        a = 2 * math.pi * i / n
        return where @ Vector((r * rx * math.sin(a), y, r * rz * math.cos(a)))

    def top(bm):
        made = sheet(bm, [[spot(i, r, y) for i in range(n)] for r, y in ((0.64, 0.17), (0.98, 0.07), (0.98, -0.09))], True)
        bm.faces.new(made[0])

    def fringe(bm):
        sheet(bm, [[spot(i, r, y + (saw if i % 2 else 0)) for i in range(n)] for r, y, saw in ((0.9, -0.03, 0), (1.06, -drop, 0.17))], True)
    middle = tuple(where @ Vector((0, -drop * 0.35, 0)))
    add_open(m, labels[0], colors[0], top, middle=middle)
    add_open(m, labels[1], colors[1], fringe, middle=middle)
    return where


def cape(m, labels, colors, top, low, rows=5, cols=10, folds=0.05, span=(74, 80), hem_half=0.05):
    """A capa nas costas: o lado de fora, o forro e o debrum. top e low = (y, meia largura, meia fundura, z do meio); span = até onde ela abre (graus, em cima e embaixo)."""
    outer, lining, trim = labels
    night, inside, gold = colors

    def at(u, v, g=0.0):
        a = math.radians(180 + (span[0] + (span[1] - span[0]) * v) * u)
        k = v ** 0.8
        rx, rz = top[1] + (low[1] - top[1]) * k, top[2] + (low[2] - top[2]) * k
        wave = 1 + folds * v * math.cos(5 * math.pi * u)
        return Vector(((rx * wave + g) * math.sin(a), top[0] + (low[0] - top[0]) * v, top[3] + (low[3] - top[3]) * v - (rz * wave + g) * math.cos(a)))
    grid = [[at(2 * i / cols - 1, j / rows) for i in range(cols + 1)] for j in range(rows + 1)]
    inner = [[at(2 * i / cols - 1, j / rows, -0.045) for i in range(cols + 1)] for j in range(rows + 1)]
    middle = (0, (top[0] + low[0]) / 2, top[3])
    add_open(m, outer, night, lambda bm: sheet(bm, grid) and None, middle=middle)
    tmp = lp.bmesh.new()
    sheet(tmp, inner)
    tmp.normal_update()
    f = next(iter(tmp.faces))
    flip = f.normal.dot(f.calc_center_median() - Vector(middle)) > 0
    tmp.free()
    m.add(lining, inside, lambda bm: sheet(bm, [r[::-1] for r in inner] if flip else inner) and None)
    edge = [grid[j][0] for j in range(rows)] + grid[rows] + [grid[j][cols] for j in range(rows - 1, -1, -1)]
    piping(m, trim, gold, edge, middle, hem_half, 0.03, -0.05)
    return at


def robe(m, top, low, rows=3, cols=6, size=0.62, folds=0.05):
    """A capa longa da elite: noite por fora, ouro por dentro, com a estrela nas costas."""
    at = cape(m, ("TorsoCapaElite", "TorsoOmbreiraElite", "TorsoOmbreiraElite"), (NIGHT, GOLD, GOLD), top, low, rows=rows, cols=cols, hem_half=0.07, folds=folds)
    wide, tall = 1.33 * (top[1] * 0.45 + low[1] * 0.55), top[0] - low[0]
    gem(m, "TorsoOmbreiraElite", GOLD, lambda x, y, g: at(x, y, g + 0.02), [(x / wide, 0.42 - y / tall) for x, y in star(0, 0, size)], (0, 0.42), 0.15)


# ---------------------------------------------------------------------------
# Tenente Vassoura
# ---------------------------------------------------------------------------

def bigode():
    m, who = Policial("Pol2Bigode"), Farda("Bigode")
    t = who.tall
    skin, fire, light = (150, 94, 62), lp.rgb(255, 122, 30), lp.rgb(255, 186, 96)
    # o peito de pombo, com o plastrão azul-noite, o debrum e os botões
    chest = Loft([(2.1 * t, 0.47, 0.38, 0, -0.01), (2.54 * t, 0.82, 0.77, 0, -0.15), (2.82 * t, 1.04, 0.99, 0, -0.29), (3.08 * t, 1.05, 0.96, 0, -0.28), (3.3 * t, 0.85, 0.71, 0, -0.16), (3.48 * t, 0.42, 0.36, 0, -0.02)], 2.2)
    m.add("TorsoPeito", BLUE, rings, body=chest, segments=16)
    tunic(m, t, chest, [(2.24, 0.15), (2.54, 0.3), (2.82, 0.44), (3.08, 0.53), (3.32, 0.47)], [(2.5, 0.15), (2.76, 0.24), (3.02, 0.31)], (2.18, 0.15, 0.11))
    # a medalha, as dragonas de franja e o giroflex de cada ombro
    medal(m, chest, -0.74, 2.74 * t, 0.25, labels=("TorsoFitaRua", "TorsoBarraRua"))
    for s in (-1, 1):
        pad = dragona(m, ("TorsoDragonaFarda", "TorsoFranjaRua"), (GOLD, AMBER), (s * 1.1, 3.42 * t, -0.04), 0.62, 0.56, s)
        m.add("TorsoSirene" if s > 0 else "TorsoGiro", RED if s > 0 else SIREN_BLUE, lp.shape_lathe, pad @ lp.place((0, 0.12, 0)), profile=[(0.28, 0.0), (0.27, 0.14), (0.18, 0.3), (0, 0.37)], segments=9)
    # a tropa: o capacete com o escovão da cor do bigode, e o colete; a elite: as ombreiras de lâmina e a capa que arrasta
    helmet(m)
    crest = [skull(0, down, 0.16) if down >= 0 else skull(180, -down, 0.16) for down in (38, 12, -20, -54, -88)]
    for x in (-0.09, 0.09):
        sweep_brush(m, "HeadEscovaoTropa", fire, crest, x)
    vest(m, chest, 2.8 * t, 0.78, 0.44 * t, straps=3.36 * t)
    for s in (-1, 1):
        pauldron(m, (s * 1.12, 3.42 * t, -0.04), s, 0.62)
    robe(m, (3.38 * t, 0.98, 0.68, -0.02), (0.5 * t, 1.66, 1.3, 0.16), rows=4, cols=8)
    # a capa curta: noite por fora, azul vivo por dentro, debrum de ouro e a estrela nas costas
    back = cape(m, ("TorsoCapaRua", "TorsoForroRua", "TorsoBarraRua"), (NIGHT, BLUE, GOLD), (3.36 * t, 0.98, 0.68, -0.02), (1.42 * t, 1.36, 1.02, 0.1), rows=4, cols=8, hem_half=0.06)
    gem(m, "TorsoBarraRua", GOLD, lambda x, y, g: back(x, y, g + 0.02), [(x / 1.7, 0.5 - y / 1.98) for x, y in star(0, 0, 0.52)], (0, 0.5), 0.14)
    # o rosto: os olhos de quem olha de cima, o narigão e o bigode de vassoura
    eyes(m, skin, 0.27, 0.13, 0.26, 0.32, 0.21, (0.035, 0.03, 0.155, 0.2))
    brows(m, fire, 0.31, 0.52, 0.2, 0.12, (0.03, -0.01, 0.07), (-0.15, 0.1, 0.0), 0.15)
    nose = face(0, -0.16)
    m.sphere("HeadNariz", lp.rgb(206, 118, 84), 0.27, (0, nose.y, nose.z - 0.15), scale=(1.08, 0.92, 1.1), segments=8, rings=5)
    root = nose.z + 0.06
    lobe = curve([(0.02, -0.38, root - 0.14, 0.17, 0.14), (0.34, -0.43, root - 0.23, 0.29, 0.21), (0.74, -0.38, root - 0.12, 0.35, 0.24), (1.14, -0.17, root + 0.07, 0.31, 0.21), (1.45, 0.14, root + 0.2, 0.18, 0.13),
                  (1.6, 0.5, root + 0.24, 0.0, 0.0)], 6)
    for s in (-1, 1):
        horn(m, "HeadBigode", fire, [((s * x, HEAD_Y + y, z), a, b) for x, y, z, a, b in lobe], sides=8, groove=0.0)
        for low in (-0.15, 0.09):  # os fios claros, por cima
            line = [Vector((s * x, HEAD_Y + y + low * (1 if i else 0.4) * a / 0.3, z)) for i, (x, y, z, a, b) in enumerate(lobe[:-1])]
            line[-1] = line[-2].lerp(line[-1], 0.45)
            strand(m, "HeadFios", light, [(p, r[4] * 0.96) for p, r in zip(line, lobe)], 0.055)
    m.soft["HeadBigode"] = whiskers(HEAD_Y - 0.36, root - 0.05)
    patch(m, "HeadBoca", MOUTH, oval(0, -0.66, 0.17, 0.09, 8), 0.05, rings=1, edge=-0.01)
    # o quepe de gala; por baixo, a careca
    Quepe((0, 0.55, 0.0), (0.76, 0.72), (1.2, 1.1), 0.2, 0.62, 0.46, (9, 0)).draw(m, labels=("HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala"), badge=0.36, low=0.48, visor=(0.36, 60, 0.06))
    # o bastão de comando, com as duas bolas douradas
    grip = who.at(0.99, 1.66, 0)
    m.lathe("HandRBastao", NIGHT, [(0.0, -0.56), (0.1, -0.56), (0.1, 1.4), (0.0, 1.4)], tuple(grip), (-90, 0, 0), segments=7)
    m.sphere("HandRPonta", GOLD, 0.17, tuple(grip + Vector((0, 0, 0.6))), segments=6, rings=4)
    m.sphere("HandRPonta", GOLD, 0.25, tuple(grip + Vector((0, 0, -1.46))), segments=8, rings=5)
    fist(m, who, WHITE)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Dona Lurdinha
# ---------------------------------------------------------------------------

def sandal(m, label, strap, color, tint, where, k=1.0, up=1, n=5):
    """O chinelo de dedo, gordo e deitado, com a ponta para -Z. up = o lado da tira (-1 = embaixo, que é a frente quando ela o ergue)."""
    side = [(0.2, 0.62), (0.255, 0.4), (0.215, 0.0), (0.29, -0.42), (0.23, -0.68), (0.0, -0.8)][:n + 1]
    shape = side + [(-x, z) for x, z in side[-2::-1]]

    def sole(bm):
        made = sheet(bm, [[where @ Vector((x * g * k, y * k, z * (0.98 if g < 1 else 1) * k)) for x, z in shape] for g, y in ((0.86, -0.1), (1.0, -0.04), (1.0, 0.04), (0.86, 0.1))], True)
        bm.faces.new(made[0])
        bm.faces.new(made[-1])
    m.add(label, color, sole)
    m.tube(strap, tint, [where @ (Vector((x, y * up, z)) * k) for x, y, z in ((0.23, 0.04, 0.0), (0.14, 0.21, -0.2), (0.0, 0.13, -0.5), (-0.14, 0.21, -0.2), (-0.23, 0.04, 0.0))], [0.07 * k, 0.085 * k, 0.06 * k, 0.085 * k, 0.07 * k], segments=4, cap_rings=1)


def lurdinha():
    m, who = Policial("Pol2Lurdinha"), Farda("Lurdinha")
    t = who.tall
    skin, silver = (246, 194, 158), (214, 204, 236)
    red, cream, plum = lp.rgb(255, 66, 84), lp.rgb(255, 246, 230), lp.rgb(170, 38, 96)
    # o coque-farol: dois andares de cabelo que furaram o quepe, a caneta de ouro espetada e o giroflex em cima
    shell(m, "HeadCabelo", lp.rgb(*silver), (32, 50, 84, 112, 120), 0.13, segments=12, rows=2, tuck=-0.03)
    Quepe((0, 0.52, 0.02), (0.78, 0.74), (0.92, 0.88), 0.21, 0.24, 0.02, (6, 0)).draw(m, labels=("HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala"), segments=16, visor=(0.32, 60, 0.05), badge=0.25, low=0.12)
    foot = HEAD_Y + 0.9
    m.lathe("HeadCoque", near(silver, 5), [(0.42, 0.0), (0.78, 0.1), (0.86, 0.34), (0.7, 0.6), (0.52, 0.66), (0.6, 0.84), (0.52, 1.06), (0.0, 1.2)], (0, foot, 0.1), (-4, 0, 0), segments=11)
    a, b = Vector((1.14, foot + 0.86, -0.2)), Vector((-1.08, foot + 0.16, 0.0))
    m.tube("HeadBrasao", GOLD, [a, a.lerp(b, 0.14), a.lerp(b, 0.15), a.lerp(b, 0.92), b], [0.14, 0.14, 0.075, 0.075, 0.012], segments=5, cap_rings=1)
    beacon(m, "Head", (0, foot + 1.12, 0.02), 0.27, 0.42, (-4, 0, 0), foot=("HeadBrasao", GOLD))
    # os óculos fundo de garrafa: o olho do tamanho do vidro e o aro gordo de ouro
    ex, ey, er = 0.335, 0.03, 0.29
    eyes(m, skin, ex, ey, er, er, 0.17, (0.045, 0.0, 0.165, 0.18))
    for s in (-1, 1):
        rim = [face(s * ex, ey, 0.07) + Vector((er * 1.08 * math.cos(q), er * 1.08 * math.sin(q), 0.1 * (s * math.cos(q)) ** 2 if s * math.cos(q) > 0 else 0.0)) for q in (2 * math.pi * k / 14 for k in range(14))]
        path = [(p, (p - Vector((s * ex, HEAD_Y + ey, p.z))).normalized(), Vector((0, 0, -1))) for p in rim]
        hem(m, "HeadAro", GOLD, path, [(-0.05, 0.02), (0.03, 0.12), (0.09, -0.1)], middle=tuple(face(s * ex, ey, -0.2)))
    brows(m, (150, 128, 190), 0.34, 0.41, 0.2, 0.085, (-0.05, 0.03, 0.05), (-0.17, 0.12, 0.0), 0.2)
    nose = face(0, -0.16)
    m.sphere("HeadNariz", lp.rgb(250, 160, 140), 0.13, (0, nose.y, nose.z - 0.08), segments=7, rings=4)
    frown = [(-0.22, -0.6), (-0.13, -0.47), (0.0, -0.42), (0.13, -0.47), (0.22, -0.6), (0.1, -0.54), (0.0, -0.52), (-0.1, -0.54)]
    patch(m, "HeadBoca", MOUTH, frown, 0.04, rings=1, edge=-0.01)
    # o xale azul-noite com a franja de ouro e a estrela; a saia de sino, com a barra
    shawl = Loft([(2.2 * t, 1.12, 0.98, 0, -0.06), (2.66 * t, 1.1, 0.92, 0, -0.05), (3.06 * t, 1.0, 0.74, 0, -0.03), (3.32 * t, 0.74, 0.52), (3.5 * t, 0.36, 0.34)], 2.2)

    def open_to(y):
        """Até onde o xale abre na altura y (graus a partir da frente)."""
        return 2 + 34 * max(0.0, (3.1 * t - y) / (0.9 * t))
    levels = [2.2 * t, 2.66 * t, 3.06 * t, 3.32 * t, 3.48 * t]
    add_open(m, "TorsoXale", NIGHT, lambda bm: sheet(bm, [[shawl.point(open_to(y) + (360 - 2 * open_to(y)) * i / 14, y) for i in range(15)] for y in levels]) and None, middle=(0, 2.8 * t, 0))
    trim = []
    for k in range(25):  # a franja, com o avesso escondido: dobra por baixo do pano
        turn = open_to(levels[0]) + (360 - 2 * open_to(levels[0])) * k / 24
        trim.append((shawl.point(turn, levels[0], -0.22), shawl.point(turn, levels[0], 0.04) - UP * (0.22 if k % 2 else 0.05), shawl.point(turn, levels[0] + 0.07, 0.03)))
    add_open(m, "TorsoFranjaRua", GOLD, lambda bm: sheet(bm, [[p[j] for p in trim] for j in range(3)]) and None, middle=(0, 2.6 * t, 0))
    for s in (-1, 1):
        piping(m, "TorsoFranjaGala", GOLD, [shawl.point(s * open_to(y), y, 0.0) for y in levels[:4]], (0, 2.7 * t, 0), 0.05, 0.06)
    gem(m, "TorsoFranjaGala", GOLD, plate(shawl, 0, 3.0 * t), star(0, 0, 0.27), (0, 0), 0.2, low=0.08, deep=-0.1)
    # a tropa: o capacete que o coque furou e o colete; a elite: as ombreiras de lâmina e a capa
    helmet(m, line=(43, 54, 100, 114, 118), grow=0.2)
    vest(m, shawl, 2.72 * t, 0.86, 0.46 * t, straps=3.3 * t)
    for s in (-1, 1):
        pauldron(m, (s * 0.98, 3.24 * t, -0.02), s, 0.5, tall=0.92, lower=False, second=0, segments=9)
    robe(m, (3.36 * t, 0.96, 0.7, 0.0), (0.5, 1.4, 1.36, 0.1), size=0.5)
    skirt = Loft([(0.56, 1.14, 1.16), (0.78, 1.12, 1.15), (1.1, 1.06, 1.1), (1.46, 0.92, 0.94), (1.8, 0.62, 0.54)], 2.1)  # o joelho cabe embaixo dela na corrida
    n = 16

    def ripple(i, y):
        return 0.07 * math.cos(math.pi * i) * max(0.0, 1.2 - y)
    add_open(m, "HipSaia", BLUE, lambda bm: sheet(bm, [[skirt.point(360 * i / n, y, ripple(i, y)) for i in range(n)] for y in (0.78, 1.1, 1.46, 1.8)], True) and None, middle=(0, 1.2, 0))
    add_open(m, "HipBarra", NIGHT, lambda bm: sheet(bm, [[skirt.point(360 * i / n, y, ripple(i, y) + g) for i in range(n)] for y, g in ((0.62, -0.34), (0.56, 0.0), (0.8, 0.0))], True) and None, middle=(0, 1.2, 0))
    piping(m, "HipOuro", GOLD, [skirt.point(360 * i / n, 0.8, ripple(i, 0.8)) for i in range(n)], (0, 0.8, 0), 0.055, 0.06, closed=True)
    # a bolsa no braço esquerdo, com a algema de ouro: pende para trás do braço caído, que é para baixo quando ele dobra
    x, y = -0.97 * who.wide, 2.2 * t
    m.box("ForeLBolsa", plum, (0.36, 0.8, 0.62), (x, y - 0.04, 0.78), (4, 0, 0), bevel=0.12, segments=1)
    m.sweep("ForeLBolsa", plum, [(x, y + 0.26, 0.5), (x, y + 0.22, 0.1), (x, y + 0.08, -0.26), (x, y - 0.12, -0.26), (x, y - 0.26, 0.1), (x, y - 0.3, 0.5)], 0.065, segments=3)
    m.box("ForeLAlgema", GOLD, (0.4, 0.86, 0.1), (x, y - 0.04, 0.56), (4, 0, 0), bevel=0.03)
    for z, tilt in ((1.08, 20), (1.38, -30)):
        m.torus("ForeLAlgema", GOLD, 0.18, 0.055, (x - 0.24, y + 0.06 * (1 if tilt > 0 else -1), z), (tilt, 0, 90), segments=8, tube_segments=3)
    # um chinelo no pé esquerdo; o outro, gigante, na mão
    sandal(m, "FootLChinelo", "FootLTira", red, cream, lp.place(tuple(who.at(-0.39, 0.1, -0.12))), 0.98)
    grip = who.at(0.99, 1.66, 0)
    sandal(m, "HandRChinelo", "HandRTira", red, cream, lp.place(tuple(grip + Vector((0, 0, -0.98)))), 1.85, -1)
    fist(m, who, lp.rgb(*skin), r=0.27)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Sargento Coxinha
# ---------------------------------------------------------------------------

def coxinha():
    m, who = Policial("Pol2Coxinha"), Farda("Coxinha")
    t = who.tall
    skin, hair, cream = (252, 200, 160), (104, 58, 40), lp.rgb(255, 248, 232)
    crust, pink, rosy = lp.rgb(236, 142, 44), lp.rgb(255, 104, 170), lp.rgb(255, 172, 138)
    # o quepe que não cabe na cabeça, tombado, e o cabelo amassado
    shell(m, "HeadCabelo", lp.rgb(*hair), (34, 46, 74, 104, 112), 0.08, segments=12, rows=2, tuck=-0.03)
    Quepe((0.14, 0.64, -0.02), (0.6, 0.57), (0.94, 0.87), 0.18, 0.42, 0.24, (5, -14)).draw(m, labels=("HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala"), segments=16, visor=(0.3, 62, 0.07), badge=0.27)
    # as bochechas que descem até a papada, o nariz de batata e o sorriso de quem não parou de comer
    eyes(m, skin, 0.27, 0.17, 0.23, 0.28, 0.19, (0.035, 0.02, 0.14, 0.175))
    brows(m, hair, 0.29, 0.52, 0.16, 0.085, (0.04, -0.04, 0.06), (-0.14, 0.08, 0.0), 0.12)
    jowl, size = Vector((0, HEAD_Y - 0.46, -0.12)), (1.04, 0.46, 0.8)
    m.sphere("HeadBochecha", rosy, 1, tuple(jowl), scale=size, segments=13, rings=6)

    def cheek(x, y, g=0.0):
        """O ponto da bochecha em (x, y do rosto)."""
        up = y + 0.46
        return Vector((x, HEAD_Y + y, jowl.z - size[2] * math.sqrt(max(0.02, 1 - (x / size[0]) ** 2 - (up / size[1]) ** 2)) - g))
    nose = face(0, -0.1)
    m.sphere("HeadNariz", lp.rgb(250, 140, 112), 0.2, (0, nose.y, nose.z - 0.16), scale=(1.2, 0.92, 1.0), segments=8, rings=5)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.42, 0.3, 0.07, 0.19, 6), 0.03, where=cheek, rings=1, edge=-0.01)
    patch(m, "HeadDente", cream, [(-0.17, -0.385), (0.17, -0.385), (0.14, -0.45), (-0.14, -0.45)], 0.05, where=cheek, rings=1, edge=0.02)
    # a pança de fora, com o umbigo, e a farda que encolheu: a barra sobe na frente
    belly = Loft([(1.76, 0.6, 0.56, 0, -0.18), (1.94, 1.02, 1.04, 0, -0.32), (2.26, 1.24, 1.34, 0, -0.46), (2.6, 1.2, 1.24, 0, -0.4), (2.92, 1.04, 0.9, 0, -0.2), (3.18, 0.86, 0.56, 0, -0.04), (3.32, 0.5, 0.38)], 2.12)
    m.add("TorsoPele", lp.rgb(*skin), rings, body=belly, segments=16, levels=(1.76, 1.94, 2.18, 2.42, 2.66), caps=(True, False))
    n = 18

    def coat(turn, u, g=0.0):
        """A farda: u de 0 (a barra) a 1 (o colarinho)."""
        hem_y = 2.2 + 0.26 * ((1 + math.cos(math.radians(turn))) / 2) ** 1.4
        return belly.point(turn, hem_y + (3.32 - hem_y) * u, g + 0.07 * (1 - u) ** 2)

    def jacket(bm):
        made = sheet(bm, [[coat(360 * (k + 0.5) / n, u) for k in range(n)] for u in (0.0, 0.26, 0.54, 0.8, 1.0)], True)
        bm.faces.new(made[-1])
    add_open(m, "TorsoBarriga", BLUE, jacket, middle=(0, 2.7, -0.2))

    def bulge(p):
        """Uma bola só, sem quina: a sombra da pança e da farda."""
        return Vector((p.x, (p.y - 2.36) * 1.1, (p.z + 0.32 / who.wide))).normalized()
    m.soft = dict.fromkeys(("TorsoBarriga", "TorsoPele"), bulge)
    piping(m, "TorsoDebrum", GOLD, [coat(360 * (k + 0.5) / n, 0.0) for k in range(n)], (0, 2.4, -0.3), 0.07, 0.07, closed=True)
    patch(m, "TorsoUmbigo", lp.rgb(206, 128, 96), oval(0, 2.14, 0.1, 0.075, 8), 0.05, where=belly.face, rings=1, edge=0.03)
    front = [(0.0, 0.16), (0.26, 0.24), (0.54, 0.36), (0.8, 0.42)]

    def flat(x, u, g=0.0):
        """O ponto da frente da farda, x para o lado."""
        y = 2.46 + (3.32 - 2.46) * u
        return belly.face(x, y, g + 0.07 * (1 - u) ** 2)
    add_open(m, "TorsoGolaGala", NIGHT, lambda bm: sheet(bm, [[flat(x * k, u, 0.04) for k in (-1, -0.5, 0, 0.5, 1)] for u, x in front]) and None, middle=(0, 2.9, 0))
    for s in (-1, 1):
        piping(m, "TorsoDebrumGala", GOLD, [flat(s * x, u, 0.02) for u, x in front], (0, 2.8, -0.3), 0.055, 0.08)
    for x, u, r in ((0, 0.12, 0.13), (-0.13, 0.4, 0.1), (0.13, 0.4, 0.1)):
        spot = flat(x, u, 0.03)
        gem(m, "TorsoDebrumGala", GOLD, lambda px, py, g=0.0, spot=spot: spot + Vector((px, py, -g)), oval(0, 0, r, r, 7), (0, 0), 0.11, low=0.05, deep=-0.06)
    # o cinturão de campeão de rodízio
    waist = Loft([(1.6, 0.84, 0.66, 0, -0.06), (1.8, 0.92, 0.82, 0, -0.14), (2.0, 1.06, 1.06, 0, -0.28)], 2.3)
    ring(m, "TorsoGola", NIGHT, waist, 1.8, 0.17, 16, low=0.0, high=0.12)
    clasp = waist.face(0, 1.8, 0.2)
    gem(m, "TorsoDebrum", GOLD, lambda x, y, g=0.0: clasp + Vector((x, y, -g)), oval(0, 0, 0.44, 0.35, 12), (0, 0), 0.1, low=0.04, deep=-0.18)
    gem(m, "TorsoDebrum", GOLD, lambda x, y, g=0.0: clasp + Vector((x, y, -g - 0.06)), star(0, 0, 0.25), (0, 0), 0.13, low=0.04, deep=-0.05)
    # a tropa: o capacete que só entra até a metade, e o colete; a elite: as ombreiras de lâmina e a capa
    helmet(m, line=(38, 48, 78, 92, 96), grow=0.2, glass=(60, 33, 5), top=0.14)
    vest(m, belly, 2.82, 0.98, 0.36, straps=3.2, badge=0.24, pouches=False)
    for s in (-1, 1):
        pauldron(m, (s * 1.04, 3.28 * t, 0.0), s, 0.54, lower=False)
    robe(m, (3.24 * t, 0.98, 0.62, 0.02), (0.5 * t, 1.5, 1.16, 0.24))
    # o donut de distintivo, com a cobertura e o confeito
    on = plate(belly, -0.72, 2.76)
    m.loop("TorsoCoberturaRua", pink, [on(0.21 * math.cos(q), 0.21 * math.sin(q), 0.15) for q in (2 * math.pi * k / 10 for k in range(10))], 0.12, normal=tuple((on(0, 0, 1) - on(0, 0)).normalized()), segments=4)
    gem(m, "TorsoDebrumRua", GOLD, on, oval(0, 0, 0.35, 0.35, 10), (0, 0), 0.1, low=0.1, deep=-0.08)
    for q in (20, 95, 170, 240, 310):
        p, c = on(0.21 * math.cos(math.radians(q)), 0.21 * math.sin(math.radians(q)), 0.26), math.radians(q * 2.3)
        m.sweep("TorsoConfeitoRua", cream, [p, on(0.21 * math.cos(math.radians(q)) + 0.09 * math.cos(c), 0.21 * math.sin(math.radians(q)) + 0.09 * math.sin(c), 0.26)], 0.032, segments=3)
    # as dragonas curtas com o giroflex
    for s in (-1, 1):
        spot = (s * 1.02, 3.3 * t, 0.0)
        where = lp.place(spot, (0, 0, -s * 20))
        m.add("TorsoDragonaFarda", GOLD, lp.shape_lathe, where, profile=[(0.36, -0.12), (0.44, -0.02), (0.36, 0.09), (0.0, 0.12)], segments=10)
        m.add("TorsoSirene" if s > 0 else "TorsoGiro", RED if s > 0 else SIREN_BLUE, lp.shape_lathe, where @ lp.place((0, 0.08, 0)), profile=[(0.27, 0.0), (0.27, 0.12), (0.18, 0.28), (0, 0.35)], segments=9)
    # o cassetete curto e grosso; na esquerda, a coxinha gigante mordida
    grip = who.at(0.99, 1.66, 0)
    m.lathe("HandRCassetete", NIGHT, [(0, -0.44), (0.16, -0.4), (0.1, -0.24), (0.1, 0.28), (0.22, 0.36), (0.25, 1.12), (0.16, 1.3), (0, 1.34)], tuple(grip), (-90, 0, 0), segments=8)
    m.lathe("HandRAnel", GOLD, [(0.2, 0.36), (0.3, 0.44), (0.2, 0.52)], tuple(grip), (-90, 0, 0), segments=8)
    fist(m, who, lp.rgb(*skin), r=0.31)
    grip = who.at(-0.99, 1.36, -0.1)
    drop = [(0, 0.4), (0.36, 0.32), (0.55, 0.04), (0.53, -0.22), (0.38, -0.58), (0.19, -0.92), (0.1, -1.14), (0, -1.28)]

    def fried(bm):
        """A gota da coxinha, de bico para baixo no braço caído (para cima quando ele a ergue), com a dentada do lado da frente."""
        rows = [[bm.verts.new(grip + Vector((0, y, 0)))] if r == 0 else [bm.verts.new(grip + Vector((r * k * math.sin(a), y, -r * k * math.cos(a)))) for a in (2 * math.pi * j / 10 for j in range(10))
                                                                         for k in (0.36 if -0.7 < y < -0.1 and math.cos(a - 0.7) > 0.74 else 1.0,)] for r, y in drop]
        for a, b in zip(rows, rows[1:]):
            for j in range(10):
                i = (j + 1) % 10
                bm.faces.new((a[0], b[j], b[i]) if len(a) == 1 else (a[j], a[i], b[0]) if len(b) == 1 else (a[j], a[i], b[i], b[j]))
    m.add("HandLCoxinha", crust, fried)
    m.blob("HandLRecheio", cream, 0.26, tuple(grip + Vector((0.2, -0.38, -0.23))), scale=(0.9, 0.95, 0.9), subdivisions=1, lumps=0.14, seed=3)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Cabo Magrela
# ---------------------------------------------------------------------------

GIRAFFE = (0.95, Vector((0, 0.66, -0.12)))  # a cabeça dela: o tamanho e quanto ela sobe; o resto é pescoço
NECK_Y = 3.4


def raise_head(m, who):
    """O crânio desenhado no lugar de sempre vai para a ponta do pescoço (o Head da ficha é pequeno: a cabeça do corpo fica escondida dentro dele)."""
    size, up = GIRAFFE
    for g in m.groups.values():
        if g["label"].startswith("Head"):
            for v in g["bm"].verts:
                v.co = Vector((0, NECK_Y, 0)) + ((v.co - Vector((0, NECK_Y, 0))) * size + up) / who.head


def giraffe(p, who):
    """O ponto p (no tamanho final) antes de a cabeça subir."""
    size, up = GIRAFFE
    return Vector((0, NECK_Y, 0)) + (Vector(p) - Vector((0, NECK_Y * who.tall, 0)) - up) / size


def magrela():
    m, who = Policial("Pol2Magrela"), Farda("Magrela")
    t = who.tall
    skin, hair = (206, 138, 92), (134, 52, 170)
    dark, tan = lp.rgb(*hair), lp.rgb(*skin)
    # a gola-luneta: três canos azul-noite, um dentro do outro, cada um com o aro de ouro; e o crânio dela
    low, n = NECK_Y * t, 10
    steps = [(-0.14, 0.4, 0.0), (0.2, 0.36, -0.02), (0.22, 0.3, -0.02), (0.5, 0.27, -0.07), (0.52, 0.225, -0.07), (0.84, 0.2, -0.12)]

    def pipe(bm):
        sheet(bm, [[giraffe((r * math.sin(q), low + y, z - r * math.cos(q)), who) for q in (2 * math.pi * k / n for k in range(n))] for y, r, z in steps], True)
    add_open(m, "HeadGola", NIGHT, pipe, middle=tuple(giraffe((0, low + 0.35, -0.05), who)))
    for y, r, z in (steps[1], steps[3], steps[5]):
        path = [(giraffe((r * math.sin(q), low + y, z - r * math.cos(q)), who), Vector((math.sin(q), 0, -math.cos(q))), UP) for q in (2 * math.pi * k / 8 for k in range(8))]
        hem(m, "HeadBrasao", GOLD, path, [(-0.02, -0.08), (0.09, 0.0), (-0.05, 0.08)], middle=tuple(giraffe((0, low + y, z), who)))

    def bare(bm):
        rows = [[skull(360 * (k + 0.5) / 14, down) for k in range(14)] for down in (32, 64, 94, 124, 152)]
        made = sheet(bm, rows, True)
        chin = bm.verts.new(skull(0, 180))
        for k in range(14):
            bm.faces.new((made[-1][k], made[-1][(k + 1) % 14], chin))
    add_open(m, "HeadRosto", tan, bare, middle=(0, HEAD_Y, 0))
    for s in (-1, 1):
        m.sphere("HeadBrasao", GOLD, 0.14, (s * 0.78, HEAD_Y - 0.26, 0.0), segments=5, rings=4)  # os brincos
    # o cabelo puxado, a franja de lado e o rabo de cavalo gigante, preso num anel de ouro
    shell(m, "HeadCabelo", dark, (36, 54, 88, 112, 122), 0.09, segments=12, rows=2, tuck=-0.03)
    lock(m, "HeadCabelo", dark, [face(-0.3, 0.52, 0.02), face(0.2, 0.5, 0.12), face(0.56, 0.26, 0.1), face(0.66, -0.06, 0.02)], [0.1, 0.17, 0.13, 0.02], 5)
    tail = curve([(-0.05, 0.56, 0.42, 0.17, 0.17), (-0.2, 0.94, 0.86, 0.3, 0.3), (-0.42, 0.96, 1.4, 0.44, 0.42), (-0.66, 0.36, 1.8, 0.48, 0.44), (-0.78, -0.42, 1.86, 0.42, 0.38), (-0.72, -1.14, 1.6, 0.26, 0.24), (-0.5, -1.7, 1.42, 0.0, 0.0)], 7)
    horn(m, "HeadCabelo", dark, [((x, HEAD_Y + y, z), a, b) for x, y, z, a, b in tail], sides=8, groove=0.12)
    a, b = Vector((-0.1, HEAD_Y + 0.7, 0.58)), Vector((-0.14, HEAD_Y + 0.84, 0.72))
    m.tube("HeadBrasao", GOLD, [a, b], [0.27, 0.27], segments=8)
    # o quepinho no cocuruto, com o farol em cima
    hat = Quepe((0.04, 0.68, -0.06), (0.5, 0.48), (0.74, 0.69), 0.16, 0.32, 0.16, (4, -8))
    hat.draw(m, labels=("HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala"), segments=12, visor=(0.3, 64, 0.05), badge=0.22)
    beacon(m, "Head", tuple(hat.where @ Vector((0, hat.tall + 0.06, 0))), 0.25, 0.46, (4, 0, -8), n=5, foot=("HeadBrasaoGala", GOLD), rank="Gala")
    helmet(m, line=(42, 54, 100, 114, 118), grow=0.19)  # o da tropa, com o farol na ponta
    beacon(m, "Head", (0, HEAD_Y + 1.03, 0), 0.27, 0.46, n=5, foot=("HeadAcoTropa", SILVER), rank="Tropa")
    # os olhos de girafa, com os cílios compridos, e o narigão pontudo
    at = eyes(m, skin, 0.27, 0.08, 0.225, 0.3, 0.2, (0.04, 0.03, 0.135, 0.185))

    def lashes(bm):
        for s in (-1, 1):
            for u, v, dx, dy in ((0.62, 0.8, 0.15, 0.18), (0.92, 0.46, 0.22, 0.08)):
                root = at[s](s * (0.27 + 0.215 * u), 0.08 + 0.285 * v, 0.0)
                tip = bm.verts.new(root + Vector((s * dx, dy, -0.08)))
                foot = [bm.verts.new(root + Vector((0.06 * math.cos(q), 0.06 * math.sin(q), 0.02))) for q in (0.5, 2.6, 4.7)]
                for i in range(3):
                    bm.faces.new((foot[i], foot[(i + 1) % 3], tip))
                bm.faces.new(foot)
    m.add("HeadCabelo", dark, lashes)
    brows(m, hair, 0.29, 0.44, 0.15, 0.06, (0.0, -0.02, 0.06), (-0.14, 0.07, 0.0), 0.11)
    nose = face(0, -0.12)
    lock(m, "HeadNariz", lp.rgb(228, 140, 100), [Vector((0, nose.y + 0.05, nose.z + 0.06)), Vector((0, nose.y, nose.z - 0.18)), Vector((0, nose.y - 0.03, nose.z - 0.46)), Vector((0, nose.y, nose.z - 0.64))], [0.16, 0.14, 0.095, 0.05], 6)
    patch(m, "HeadBoca", lp.rgb(196, 34, 74), smile(0.03, -0.46, 0.19, 0.03, 0.12, 6), 0.06, rings=1, edge=0.0)
    raise_head(m, who)
    # a farda justa e a meia capa no ombro esquerdo
    body = who.loft(TRONCO)
    tunic(m, t, body, [(2.24, 0.13), (2.6, 0.2), (2.96, 0.29), (3.2, 0.32)], [(2.6, 0.11), (3.0, 0.18)], (2.2, 0.12, 0.08), (0.2, 0.17), segments=12, trim=0.05)
    pad = lp.place((0.66, 3.3 * t, 0.0), (0, 0, -16))
    m.add("TorsoDragonaRua", GOLD, lp.shape_lathe, pad, profile=[(0.3, -0.14), (0.36, -0.02), (0.28, 0.1), (0.0, 0.14)], segments=10)
    half_cape(m, ("TorsoCapaRua", "TorsoForroRua", "TorsoDragonaRua"), (NIGHT, BLUE, GOLD), t)
    vest(m, body, 2.76 * t, 0.56, 0.42 * t, straps=3.3 * t, badge=0.17)
    for s in (-1, 1):
        pauldron(m, (s * 0.7, 3.32 * t, 0.0), s, 0.42, tall=1.05, second=0)
    robe(m, (3.36 * t, 0.66, 0.46, 0.0), (0.46 * t, 1.12, 0.94, 0.3), size=0.46)
    # o cassetete comprido na direita; na esquerda, o binóculo de cabo (sem o cabo, a mão não chegava no olho)
    grip = who.at(0.99, 1.66, 0)
    m.lathe("HandRCassetete", NIGHT, [(0, -0.46), (0.13, -0.42), (0.085, -0.28), (0.085, 0.3), (0.12, 0.4), (0.13, 1.66), (0, 1.7)], tuple(grip), (-90, 0, 0), segments=7)
    m.lathe("HandRAnel", GOLD, [(0.11, 0.37), (0.18, 0.44), (0.11, 0.51)], tuple(grip), (-90, 0, 0), segments=7)
    m.sphere("HandRAnel", GOLD, 0.2, tuple(grip + Vector((0, 0, -1.78))), segments=6, rings=4)
    fist(m, who, WHITE, r=0.25)
    grip = who.at(-0.99, 1.66, 0)
    m.cylinder("HandLBinoculo", NIGHT, 0.95, 0.07, tuple(grip + Vector((0, 0, -0.28))), (-90, 0, 0), segments=5)
    for x in (-0.22, 0.22):
        far = grip + Vector((x, 0, -0.84))
        m.lathe("HandLBinoculo", NIGHT, [(0, 0.3), (0.15, 0.3), (0.15, -0.06), (0.22, -0.16), (0.22, -0.4), (0, -0.38)], tuple(far), segments=7)
        patch(m, "HandLLente", lp.rgb(140, 226, 255), oval(0, 0, 0.18, 0.18, 8), 0.05, where=lambda a, b, g=0.0, far=far: far + Vector((a, -0.39 - g, b)), rings=1, edge=0.0, middle=tuple(far))
    return who.settle(m)


def half_cape(m, labels, colors, t):
    """A meia capa: sai do ombro esquerdo e cobre as costas daquele lado."""
    outer, lining, trim = labels
    night, inside, gold = colors
    rows, cols = 4, 6

    def at(u, v, g=0.0):  # u de 0 (no meio das costas, um pouco para a direita) a 1 (na frente do ombro)
        a = math.radians(168 + 138 * u)
        rx, rz = 0.72 + 0.34 * v ** 0.8, 0.5 + 0.34 * v ** 0.8
        wave = 1 + 0.06 * v * math.cos(4 * math.pi * u)
        return Vector(((rx * wave + g) * math.sin(a), (3.36 - 1.5 * v - 0.12 * v * u) * t, 0.02 - (rz * wave + g) * math.cos(a)))
    grid = [[at(i / cols, j / rows) for i in range(cols + 1)] for j in range(rows + 1)]
    inner = [[at(i / cols, j / rows, -0.045) for i in range(cols + 1)] for j in range(rows + 1)]
    middle = (0, 2.6 * t, 0.02)
    add_open(m, outer, night, lambda bm: sheet(bm, grid) and None, middle=middle)
    lined(m, lining, inside, inner, middle)
    edge = [grid[j][0] for j in range(rows)] + grid[rows] + [grid[j][cols] for j in range(rows - 1, -1, -1)]
    piping(m, trim, gold, edge, middle, 0.055, 0.03, -0.05)


def lined(m, label, color, rows, middle):
    """O avesso de um pano: a mesma folha virada para dentro."""
    tmp = lp.bmesh.new()
    sheet(tmp, rows)
    tmp.normal_update()
    f = next(iter(tmp.faces))
    flip = f.normal.dot(f.calc_center_median() - Vector(middle)) > 0
    tmp.free()
    made = [r[::-1] for r in rows] if flip else rows
    bm = lp.bmesh.new()
    sheet(bm, made)
    mesh = lp.bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, "", mesh)


# ---------------------------------------------------------------------------
# Soldado Novato
# ---------------------------------------------------------------------------

def noodle(m, label, color, points, r, segments=8):
    """O macarrão de piscina: o tubo mole com o furo na ponta."""
    def shape(bm):
        go = [(points[min(len(points) - 1, i + 1)] - points[max(0, i - 1)]).normalized() for i in range(len(points))]
        rows = [(p, g, r) for p, g in zip(points, go)] + [(points[-1] + go[-1] * 0.05, go[-1], r * 0.84), (points[-1] + go[-1] * 0.04, go[-1], r * 0.46), (points[-1] - go[-1] * 0.16, go[-1], r * 0.4)]
        spots = []
        for p, g, size in rows:
            across = Vector((1, 0, 0))
            up = across.cross(g).normalized()
            spots.append([p + (across * math.cos(q) + up * math.sin(q)) * size for q in (2 * math.pi * k / segments for k in range(segments))])
        made = sheet(bm, spots, True)
        bm.faces.new(made[0])
        bm.faces.new(made[-1])
    m.add(label, color, shape)


def novato():
    m, who = Policial("Pol2Novato"), Farda("Novato")
    t = who.tall
    skin, hair, foam, cream = (255, 210, 172), (196, 96, 40), lp.rgb(255, 92, 72), lp.rgb(255, 250, 238)
    burnt = lp.rgb(250, 156, 120)
    # os orelhões: a beirada gorda e o fundo cavado, virados para a frente
    for s in (-1, 1):
        ear = lp.place((s * 0.98, HEAD_Y - 0.04, 0.02), (0, s * -26, s * -12))
        rim = [(0.0, -0.03), (0.3, -0.05), (0.42, -0.14), (0.5, -0.01), (0.34, 0.13), (0.0, 0.16)]

        def dish(bm, ear=ear, rim=rim, n=11):
            rows = [[bm.verts.new(ear @ Vector((r * 0.92 * math.cos(q), r * 1.08 * math.sin(q), z))) for q in (2 * math.pi * k / n for k in range(n))] if r else [bm.verts.new(ear @ Vector((0, 0, z)))] for r, z in rim]
            for a, b in zip(rows, rows[1:]):
                for k in range(n):
                    j = (k + 1) % n
                    bm.faces.new((a[0], b[k], b[j]) if len(a) == 1 else (a[k], a[j], b[0]) if len(b) == 1 else (a[k], a[j], b[j], b[k]))
        m.add("HeadOrelha", burnt, dish)
    # o cabelo amassado pelo quepe, com o topete que só aparece quando ele voa
    shell(m, "HeadCabelo", lp.rgb(*hair), (38, 48, 70, 104, 114), 0.08, segments=12, rows=2, tuck=-0.03)
    for (x, z), (dx, up) in (((-0.1, -0.05), (-0.22, 0.3)), ((0.06, 0.05), (0.06, 0.38)), ((0.2, 0.0), (0.3, 0.24))):
        lock(m, "HeadCabelo", lp.rgb(*hair), [(x, HEAD_Y + 0.74, z), (x + dx * 0.4, HEAD_Y + 0.8 + up * 0.55, z), (x + dx, HEAD_Y + 0.8 + up, z - 0.04)], [0.13, 0.1, 0.03], 4)
    # o cogumelo: o quepe três números maior, com a barra de luz da viatura em cima
    hat = Quepe((0.03, 0.5, 0.04), (1.0, 0.94), (1.78, 1.62), 0.22, 0.6, 0.34, (9, -6))
    hat.draw(m, labels=("HeadQuepeGala", "HeadAbaGala", "HeadBrasaoGala"), segments=20, visor=(0.4, 58, 0.08), badge=0.42, low=0.42)
    top = hat.tall + hat.peak * 0.5
    m.box("HeadAbaGala", NIGHT, (1.5, 0.16, 0.5), tuple(hat.where @ Vector((0, top + 0.06, -0.1))), (15, 0, -6), bevel=0.05)
    for s in (-1, 1):
        where = hat.where @ lp.place((s * 0.37, top + 0.12, -0.12), (8, 0, 0))
        m.add("HeadSireneGala" if s > 0 else "HeadGiroGala", RED if s > 0 else SIREN_BLUE, half_barrel, where, r=0.23, half=0.33, side=s)
    # a cara: os olhões, as sardas, o protetor solar e a janelinha no sorriso
    eyes(m, skin, 0.27, 0.05, 0.25, 0.31, 0.21, (0.03, 0.0, 0.15, 0.19))
    brows(m, hair, 0.3, 0.45, 0.16, 0.08, (0.05, -0.05, 0.05), (-0.13, 0.07, 0.0), 0.14)
    nose = face(0, -0.2)
    m.sphere("HeadProtetor", cream, 0.18, (0, nose.y, nose.z - 0.05), scale=(1.15, 0.82, 0.95), segments=8, rings=4)
    for s in (-1, 1):
        for x, y in ((0.4, -0.35), (0.54, -0.3), (0.62, -0.18)):
            patch(m, "HeadOrelha", burnt, oval(s * x, y, 0.045, 0.042, 5), 0.022, rings=1, edge=0.0)
    patch(m, "HeadBoca", MOUTH, smile(0.02, -0.45, 0.28, 0.06, 0.19, 6), 0.03, rings=1, edge=-0.01)
    for x in (-0.07, 0.11):
        patch(m, "HeadProtetor", cream, [(x - 0.07, -0.41), (x - 0.06, -0.54), (x + 0.06, -0.54), (x + 0.07, -0.41)], 0.06, rings=1, edge=0.045)
    # a farda do irmão mais velho: a boca larga da manga, a fralda para fora e o cinto que escorregou
    body = who.loft(TRONCO)
    tunic(m, t, body, [(2.24, 0.14), (2.6, 0.22), (2.96, 0.31), (3.2, 0.34)], [], (2.2, 0.13, 0.1), (0.24, 0.2), segments=12, trim=0.05)
    for s in (-1, 1):
        cx = s * 0.86 * who.wide
        bell = Loft([(2.2 * t, 0.42, 0.44, cx + s * 0.07), (2.44 * t, 0.38, 0.4, cx + s * 0.05), (2.94 * t, 0.26, 0.28, cx)], 2.1)
        limb = "ArmR" if s > 0 else "ArmL"
        add_open(m, limb + "MangaFarda", BLUE, lambda bm, bell=bell: sheet(bm, [[bell.point(36 * i, y, g) for i in range(10)] for y, g in ((2.28 * t, -0.2), (2.2 * t, 0.0), (2.44 * t, 0.0), (2.94 * t, 0.0))], True) and None, middle=(cx, 2.5 * t, 0))
        piping(m, limb + "OuroFarda", GOLD, [bell.point(36 * i, 2.24 * t, 0.0) for i in range(10)], (cx + s * 0.06, 2.24 * t, 0), 0.06, 0.05, closed=True)
    tail = Loft([(1.58 * t, 0.8, 0.64), (1.84 * t, 0.72, 0.56), (2.24 * t, 0.52, 0.4)], 2.3)
    add_open(m, "HipFraldaFarda", BLUE, lambda bm: sheet(bm, [[tail.point(30 * i, y, g) for i in range(12)] for y, g in ((1.66 * t, -0.25), (1.58 * t, 0.0), (1.84 * t, 0.0), (2.24 * t, 0.0))], True) and None, middle=(0, 1.95 * t, 0))
    piping(m, "HipOuroFarda", GOLD, [tail.point(30 * i, 1.62 * t) for i in range(12)], (0, 1.62 * t, 0), 0.055, 0.05, closed=True)
    # o distintivo de aprendiz: o escudo de ouro com o pintinho
    flat = plate(body, 0, 2.78 * t)

    def on(x, y, g=0.0):  # a placa é grossa: fica por cima do colete também
        return flat(x, y, g + 0.12)
    # a tropa: o capacete do irmão mais velho, com a barra de luz, e o colete; a elite: as ombreiras maiores do que ele e a capa que arrasta no chão
    helmet(m, line=(41, 52, 100, 118, 124), grow=0.36, top=0.14)
    for s in (-1, 1):
        m.add("HeadSireneTropa" if s > 0 else "HeadGiroTropa", RED if s > 0 else SIREN_BLUE, half_barrel, lp.place((s * 0.37, HEAD_Y + 1.26, -0.05)), r=0.24, half=0.33, side=s)
    vest(m, body, 2.78 * t, 0.66, 0.46 * t, straps=3.32 * t, badge=0)
    for s in (-1, 1):
        pauldron(m, (s * 0.84, 3.3 * t, 0.0), s, 0.56, tall=1.05)
    robe(m, (3.36 * t, 0.76, 0.54, 0.0), (0.12, 1.5, 1.4, 0.5), size=0.56)
    shield = [(0.0, 0.42), (0.2, 0.36), (0.4, 0.4), (0.42, 0.04), (0.26, -0.26), (0.0, -0.44), (-0.26, -0.26), (-0.42, 0.04), (-0.4, 0.4), (-0.2, 0.36)]
    gem(m, "TorsoDebrum", GOLD, on, shield, (0, 0), 0.16, low=0.11, deep=-0.2)
    gem(m, "TorsoGola", NIGHT, on, [(x * 0.74, y * 0.74) for x, y in shield], (0, 0), 0.19, low=0.165, deep=0.1)
    chick = lp.rgb(255, 226, 74)
    m.sphere("TorsoPintinho", chick, 0.17, tuple(on(0, -0.05, 0.22)), scale=(1.05, 0.95, 0.6), segments=8, rings=4)
    m.sphere("TorsoPintinho", chick, 0.115, tuple(on(0, 0.13, 0.24)), scale=(1, 1, 0.7), segments=7, rings=4)
    gem(m, "TorsoBico", foam, on, [(-0.055, 0.12), (0.0, 0.155), (0.055, 0.12), (0.0, 0.07)], (0, 0.115), 0.38, low=0.31, deep=0.28)
    for s in (-1, 1):
        gem(m, "TorsoGola", NIGHT, on, oval(s * 0.05, 0.165, 0.02, 0.024, 4), (s * 0.05, 0.165), 0.335, low=0.32, deep=0.26)
    # o macarrão de piscina gigante, que não para em pé
    grip = who.at(0.99, 1.66, 0)
    line = [grip + Vector(p) for p in ((0, -0.02, 0.62), (0, 0, 0), (0, 0.1, -0.7), (0.01, 0.08, -1.3), (0.02, -0.16, -1.84), (0.03, -0.58, -2.2), (0.05, -1.12, -2.3))]
    noodle(m, "HandRMacarrao", foam, line, 0.21)
    m.rounded = ("HandRMacarrao",)
    fist(m, who, lp.rgb(*skin), r=0.28)
    return who.settle(m)


def half_barrel(bm, r, half, side, n=6):
    """Meio barril deitado (uma das duas lentes da barra de luz), com a ponta de fora arredondada."""
    rows = [[Vector((x, k * math.sin(q), k * math.cos(q))) for q in (math.pi * j / n for j in range(n + 1)) for k in (s,)] for x, s in ((-side * half, r), (side * half * 0.62, r), (side * half, r * 0.6))]
    made = sheet(bm, rows)
    bm.faces.new(made[0])
    bm.faces.new(made[-1])


PEOPLE = {"Pol2Novato": novato, "Pol2Magrela": magrela, "Pol2Bigode": bigode, "Pol2Coxinha": coxinha, "Pol2Lurdinha": lurdinha}


def build(only=None):
    return [corpo() for _ in (0,) if not only or "Pol2Corpo" in only] + [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
