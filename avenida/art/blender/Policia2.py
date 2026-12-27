"""A tropa nova: os mesmos cinco policiais (Config.TroopLook), redesenhados. Corpo liso, farda azul-noite, azul vivo e ouro, e uma peça grande em cada um.

  Pol2Bigode    Tenente Vassoura: peito de pombo, perninha fina, o bigode de vassoura, a capa curta e o quepe de gala

O corpo é o Pol2Corpo (Policia2Base.py) e o que está aqui é só de cada um; o rótulo diz o membro em que a peça vai soldada.
AS PATENTES: o rótulo que acaba em Rua, Tropa ou Elite só aparece naquela patente (Shared/PoliceDress); o que não acaba assim está em todas. Assim o MESMO boneco
troca o quepe pelo capacete e a capa pelo colete. Duas peças da mesma cor no mesmo membro viram uma só, mas nunca de uma patente para a outra.
O que a tela acende (GuardLife): HeadOlho e HeadIris (o olho), HeadViseiraTropa (a viseira), e as sirenes: o rótulo com Sirene (vermelha) e com Giro (azul).

Rodar: python3 avenida/art/blender/build_all.py Policia2      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=tropa [--patente=Elite])"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from Ladroes import MOUTH, hem  # noqa: E402
from Pedestres import HEAD_Y, Loft, add_open, face, oval, patch  # noqa: E402
from Policia2Base import AMBER, BLUE, GOLD, NIGHT, RED, SIREN_BLUE, WHITE, Farda, Policial, Quepe, brows, buckle, button, corpo, curve, eyes, fist, gem, medal, panel, piping, ring, rings, sheet, star  # noqa: E402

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
    front = [(2.24 * t, 0.15), (2.54 * t, 0.3), (2.82 * t, 0.44), (3.08 * t, 0.53), (3.32 * t, 0.47)]
    panel(m, "TorsoGola", NIGHT, chest, [(y, -x, x) for y, x in front], cols=4, grow=0.04)
    for s in (-1, 1):
        piping(m, "TorsoDebrum", GOLD, [chest.face(s * x, y, 0.02) for y, x in front], (0, 2.8 * t, -0.2), 0.055, 0.08)
        for y, x in ((2.5, 0.15), (2.76, 0.24), (3.02, 0.31)):
            button(m, "TorsoDebrum", GOLD, chest, s * x, y * t)
    ring(m, "TorsoGola", NIGHT, chest, 2.18 * t, 0.15, 14, high=0.11)
    buckle(m, "TorsoDebrum", GOLD, (0, 2.18 * t, chest.face(0, 2.18 * t, 0.1).z), 0.25, 0.19)
    # a medalha, as dragonas de franja e o giroflex de cada ombro
    medal(m, chest, -0.74, 2.74 * t, 0.25)
    for s in (-1, 1):
        pad = dragona(m, ("TorsoDebrum", "TorsoFranja"), (GOLD, AMBER), (s * 1.1, 3.42 * t, -0.04), 0.62, 0.56, s)
        m.add("TorsoSirene" if s > 0 else "TorsoGiro", RED if s > 0 else SIREN_BLUE, lp.shape_lathe, pad @ lp.place((0, 0.12, 0)), profile=[(0.28, 0.0), (0.27, 0.14), (0.18, 0.3), (0, 0.37)], segments=9)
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
            strand(m, "HeadFios", light, [(p, r[4] * 0.96) for p, r in zip(line, lobe)], 0.055)
    m.soft["HeadBigode"] = whiskers(HEAD_Y - 0.36, root - 0.05)
    patch(m, "HeadBoca", MOUTH, oval(0, -0.66, 0.17, 0.09, 8), 0.05, rings=1, edge=-0.01)
    # o quepe de gala; por baixo, a careca
    Quepe((0, 0.55, 0.0), (0.76, 0.72), (1.2, 1.1), 0.2, 0.62, 0.46, (9, 0)).draw(m, labels=("HeadQuepeRua", "HeadAbaRua", "HeadBrasaoRua"), badge=0.36, low=0.48, visor=(0.36, 60, 0.06))
    # o bastão de comando, com as duas bolas douradas
    grip = who.at(0.99, 1.66, 0)
    m.lathe("HandRBastao", NIGHT, [(0.0, -0.56), (0.1, -0.56), (0.1, 1.4), (0.0, 1.4)], tuple(grip), (-90, 0, 0), segments=7)
    m.sphere("HandRPonta", GOLD, 0.17, tuple(grip + Vector((0, 0, 0.6))), segments=6, rings=4)
    m.sphere("HandRPonta", GOLD, 0.25, tuple(grip + Vector((0, 0, -1.46))), segments=8, rings=5)
    fist(m, who, WHITE)
    return who.settle(m)


PEOPLE = {"Pol2Bigode": bigode}


def build(only=None):
    return [corpo() for _ in (0,) if not only or "Pol2Corpo" in only] + [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
