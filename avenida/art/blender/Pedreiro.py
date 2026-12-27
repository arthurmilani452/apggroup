"""Seu Pedro, o pedreiro do café (Config.WorksLook): um só, na calçada do fim da avenida, embaixo do papel "Fui tomar café. Volto já!".

  ObrPedreiro     baixinho e largo, sentado no balde de tinta virado: o capacete gasto ao contrário com o lápis na orelha, a sobrancelha que é uma só, o bigodão de
                  morsa, a regata suada curta demais para a pança, a cueca aparecendo na calça que cai, a trena, as luvas de raspa, uma bota e um chinelo. Numa mão a
                  garrafa térmica, na outra a caneca de café e o relógio

O corpo é o do povo da rua (PedCorpo, com as cores da pessoa: leia o cabeçalho do Pedestres.py) e o que está aqui é só dele; o rótulo diz o membro. Aqui tudo é desenhado num
tamanho só (DRAWN, o mesmo dos pontos do Shared/WorksClips) e no fim a conta volta para o boneco padrão; quem diz o tamanho dele na rua é a ficha (SIZE).
O que começa por Stand é o canto dele (o balde, a marmita e os tijolos): fica no chão, fora do corpo, com a origem no pé dele e a frente para -Z, e sai em studs de verdade.
Os que só aparecem num momento (Props da ficha) nascem invisíveis: o olho fechado (HeadPisca; o risco dele é o de baixo do olho, que está sempre lá), o vapor, o café que
cai da garrafa (HandRFio) e da caneca (HandLJorro), a colher de pedreiro da mão (HandRColher) e a que descansa em cima dos tijolos (RootColher), a garrafa.
Os fios de café são retos no mundo: foram desenhados com a mão na pose em que ele os derrama (POUR e SPILL, as mesmas do Shared/WorksClips).

Rodar: python3 avenida/art/blender/build_all.py Pedreiro      (as fotos com as poses: avenida/tools/preview/ladroes.py --turma=obra --estrado)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from AtendentesBalcao import anchor, eyes, held  # noqa: E402
from Ladroes import MOUTH, UP, Medida, Softer, cone, hem  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from Pedestres import HEAD_Y, HIPS, Loft, add_open, band, face, lock, oval, patch, skull  # noqa: E402
from Policiais import near  # noqa: E402

WORKS_TRIS, WORKS_PARTS = 1500, 22  # o que é só dele, com o que ele segura
STAND_TRIS, STAND_COLORS = 400, 3  # o canto dele, por fora dessa conta

DRAWN = (1.1, 1.34, 1.46)  # altura, largura e cabeça em que tudo aqui é desenhado
SIZE = (0.9, 1.1, 1.2)  # as do Config.WorksLook (o test_pedreiro.py confere): ele e o canto dele encolhem por igual, e ele fica baixinho perto de quem passa
SMALL = SIZE[0] / DRAWN[0]
SEAT = Vector((0, 1.16, 0.95))  # o meio do assento do balde
PILE = Vector((1.24, 0, 0.96))  # os tijolos, na mão direita dele, entre o balde e o meio-fio (que começa em x 1,75)
TRAY = Vector((0.26, 0, -1.92))  # a marmita, na frente dos pés: à esquerda dele, de x -1,4 para fora, passa o povo da rua (a pista Lane do Map.Walkways)

YELLOW, DARK, SKIN = lp.rgb(250, 190, 40), lp.rgb(58, 42, 40), (200, 130, 86)
ROSY, SHIRT, SWEAT = lp.rgb(224, 104, 78), (246, 242, 230), lp.rgb(218, 214, 202)
SUEDE, LEATHER = (240, 206, 148), lp.rgb(188, 122, 62)
TEAL, CREAM, COFFEE, STEAM = lp.rgb(24, 160, 158), lp.rgb(255, 244, 218), (96, 52, 28), lp.rgb(250, 252, 255)
STEEL, WHITE, BRICK = lp.rgb(168, 180, 196), lp.rgb(248, 248, 244), lp.rgb(212, 98, 58)


class Obra(Medida):
    """O tamanho do desenho (a Medida dos ladrões)."""

    def __init__(self):
        self.tall, self.wide, self.head = DRAWN


class Pedreiro(Softer):
    """A pessoa com a sombra macia dos ladrões; o que é Stand não junta com o corpo."""

    def __init__(self):
        super().__init__("ObrPedreiro")
        self.limit = WORKS_TRIS + STAND_TRIS

    def join(self, label, color, material, mesh):
        if not label.startswith("Stand"):
            return super().join(label, color, material, mesh)
        key = (lp.hexcolor(color), material, "Stand")
        group = self.groups.setdefault(key, {"label": label, "labels": set(), "color": color, "material": material, "bm": lp.bmesh.new()})
        group["labels"].add(label)
        group["bm"].from_mesh(mesh)
        lp.bpy.data.meshes.remove(mesh)

    def finish(self, who):
        for g in self.groups.values():
            stand = g["label"].startswith("Stand")
            for v in g["bm"].verts if stand or not g["label"].startswith("Head") else []:
                v.co = v.co * SMALL if stand else Vector((v.co.x / who.wide, v.co.y / who.tall, v.co.z / who.wide))
        self.pivot()
        return self


def weight(m):
    """Os triângulos e as peças dele e do canto dele: ((triângulos, peças), (triângulos, peças))."""
    out = []
    for stand in (False, True):
        rows = [g for g in m.groups.values() if not g.get("exact") and g["label"].startswith("Stand") == stand]
        out.append((sum(len(f.verts) - 2 for g in rows for f in g["bm"].faces), len(rows)))
    return tuple(out)


def weave(bm, rows, closed=False):
    """Costura as linhas de pontos, uma na outra."""
    made = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(made, made[1:]):
        for k in range(len(a) if closed else len(a) - 1):
            j = (k + 1) % len(a)
            bm.faces.new((a[k], a[j], b[j], b[k]))


def turnip(m, label, color, matrix, profile, segments):
    """Um torno aberto embaixo (o fundo que ninguém vê não é desenhado): perfil [(raio, altura)]; o último raio 0 fecha em cima."""
    def shape(bm):
        ring = [2 * math.pi * k / segments for k in range(segments)]
        rows = [[Vector((r * math.sin(a), y, r * math.cos(a))) for a in ring] for r, y in profile if r > 0]
        weave(bm, rows, True)
        if profile[-1][0] == 0:
            bm.verts.ensure_lookup_table()
            top, last = bm.verts.new((0, profile[-1][1], 0)), bm.verts[-segments - 1:]
            for k in range(segments):
                bm.faces.new((last[k], last[(k + 1) % segments], top))
        lp.bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
    y = profile[0][1]
    add_open(m, label, color, shape, middle=tuple(matrix @ Vector((0, (y + profile[-1][1]) / 2, 0))))


# ---------------------------------------------------------------------------
# a cabeça
# ---------------------------------------------------------------------------

HAT = lp.place((0.02, HEAD_Y + 0.45, 0.07), (14, 0, -6))  # o capacete, para trás e torto
HAT_R = (0.86, 0.68, 0.9)  # meia largura, altura e meia fundura


def crown(x, u, grow=0.0):
    """O ponto do casco: x de lado (-1 a 1) e u da frente (0) para trás (1). A crista do meio é mais alta."""
    w, h, d = HAT_R
    r = math.sqrt(max(0.0, 1 - x * x))
    a = math.pi * u
    ridge = 0.08 if abs(x) < 0.22 else 0.0
    top = math.sin(a) ** 0.8
    return HAT @ Vector((x * w * (1 + grow), (h * r + ridge + grow) * top, -(d * r + ridge * 0.5 + grow) * math.cos(a)))


def helmet(m):
    """O capacete virado para trás: o casco com a crista, a beirada em volta e a aba nas costas."""
    xs, us = (-0.92, -0.64, -0.27, -0.19, 0.19, 0.27, 0.64, 0.92), (0, 0.17, 0.38, 0.62, 0.83, 1)

    def shell(bm):
        weave(bm, [[crown(x, u) for u in us] for x in xs])
        bm.verts.ensure_lookup_table()
        n = len(us)
        for row, s in ((bm.verts[:n], -1), (bm.verts[-n:], 1)):
            tip = bm.verts.new(crown(s, 0.5))
            for a, b in zip(row, row[1:]):
                bm.faces.new((a, b, tip) if s > 0 else (b, a, tip))
    add_open(m, "HeadCapacete", YELLOW, shell, middle=(0, HEAD_Y, 0))

    def lip(bm):
        rows, n = [], 12
        for kind, y in (("in", 0.1), ("out", 0.02), ("out", -0.05), ("skull", -0.04)):
            row = []
            for k in range(n):
                a = 2 * math.pi * (k + 0.5) / n
                back = max(0.0, -math.cos(a))
                far = {"in": -0.03, "out": 0.09 + 0.4 * back ** 1.3, "skull": -0.2}[kind]
                row.append(HAT @ Vector(((HAT_R[0] + min(far, 0.11)) * math.sin(a), y - (0.14 * back if kind == "out" else 0), -(HAT_R[2] + far) * math.cos(a))))
            rows.append(row)
        weave(bm, rows, True)
    add_open(m, "HeadCapacete", YELLOW, lip, middle=(0, HEAD_Y + 0.4, 0))


def tape(m, label, color, x, u, turn, long=0.27, half=0.065):
    """A fita isolante que segura o capacete: uma tira na curva do casco."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    line = [(-long, -half), (long, -half), (long + 0.05, 0), (long, half), (-long, half), (-long - 0.05, 0)]
    patch(m, label, color, [(x + (a * c - b * s) / HAT_R[0], u + (a * s + b * c) / 2.4) for a, b in line], 0.045, where=lambda a, b, g=0.0: crown(a, b, g), rings=1, edge=0.03,
          middle=(0, HEAD_Y, 0))


EYE = (0.26, 0.09, 0.215, 0.265)  # o meio do olho, meia largura e meia altura


def head(m):
    # o cabelo que sobra embaixo do capacete, com a costeleta
    turns = [56 + 248 * k / 6 for k in range(7)]
    low = [90, 102, 102, 108, 102, 102, 90]

    def hair(bm):
        weave(bm, [[skull(t, 50, 0.05) for t in turns], [skull(t, d - 14, 0.07) for t, d in zip(turns, low)], [skull(t, d, -0.05) for t, d in zip(turns, low)]])
    add_open(m, "HeadCabelo", DARK, hair, middle=(0, HEAD_Y, 0))
    helmet(m)
    for turn in (38, -44):
        tape(m, "HeadCabelo", DARK, 0.55, 0.31, turn)
    # o lápis de carpinteiro atrás da orelha direita, com a borracha
    a, b = Vector((0.78, HEAD_Y - 0.1, 0.56)), Vector((0.98, HEAD_Y + 0.12, -0.66))
    m.sweep("HeadCapacete", YELLOW, [a, a.lerp(b, 0.8)], 0.08, segments=6, caps=False)
    n, side = (b - a).normalized(), UP
    ring = [a.lerp(b, 0.8) + (Matrix.Rotation(math.radians(60 * k), 3, n) @ side.cross(n).normalized()) * 0.074 for k in range(6)]
    cone(m, "HeadCabelo", DARK, ring, b)
    m.sweep("HeadNariz", ROSY, [a.lerp(b, -0.12), a.lerp(b, 0.02)], [0.07, 0.09], segments=5)
    # os olhos; o risco de baixo deles é dele (cara de sono) e, com a pálpebra fechada, vira o olho dormindo
    x, y, w, h = EYE
    on = eyes(m, x, y, w, h, 0.2, (0.03, 0.0, 0.1, 0.135))
    for s in (-1, 1):
        patch(m, "HeadPisca", near(SKIN), oval(s * x, y, w * 1.12, h * 1.12, 8), 0.075, where=on[s], rings=2, edge=0.03, middle=tuple(on[s](s * x, y, -0.3)))
        path = [(math.cos(math.radians(t)), math.sin(math.radians(t))) for t in (212, 241, 270, 299, 328)]
        add_open(m, "HeadCabelo", DARK, lambda bm, s=s, path=path: weave(bm, [[on[s](s * x + w * u * k, y + h * v * k, g) for u, v in path] for k, g in ((0.88, 0.08), (1.1, 0.05))]), middle=tuple(on[s](s * x, y, -0.3)))
    # a sobrancelha, que é uma só
    lock(m, "HeadCabelo", DARK, [face(u, v, g) for u, v, g in ((-0.53, 0.35, 0.05), (-0.29, 0.49, 0.1), (0.0, 0.42, 0.09), (0.29, 0.49, 0.1), (0.53, 0.35, 0.05))], [0.045, 0.09, 0.07, 0.09, 0.045], 4)
    # o narigão e as bochechas de quem toma sol
    nose = face(0, -0.16)

    def ball(bm):  # só a frente dela: o resto fica dentro da cara
        lp.shape_sphere(bm, 0.21, segments=8, rings=4, scale=(1.2, 0.98, 1.1))
        lp.bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > 0.11], context="FACES")
        lp.bmesh.ops.translate(bm, verts=bm.verts, vec=(0, nose.y, nose.z - 0.11))
    add_open(m, "HeadNariz", ROSY, ball, middle=(0, nose.y, nose.z))
    for s in (-1, 1):
        patch(m, "HeadNariz", ROSY, oval(s * 0.53, -0.19, 0.12, 0.09, 8), 0.035, rings=1, edge=0.0)
    # o bigodão de morsa: gordo dos lados, caído até o queixo
    root = face(0, -0.34).z
    side = ((0.0, -0.36, -0.08, 0.15), (0.22, -0.37, -0.15, 0.2), (0.45, -0.46, -0.13, 0.215), (0.62, -0.66, -0.04, 0.165), (0.7, -0.93, -0.02, 0.03))
    line = [(-u, v, z, r) for u, v, z, r in side[:0:-1]] + list(side)
    m.tube("HeadCabelo", DARK, [(u, HEAD_Y + v, root + z) for u, v, z, _ in line], [r for *_, r in line], segments=6, cap_rings=1)
    patch(m, "HeadFala", MOUTH, oval(0, -0.6, 0.15, 0.085, 8), 0.07, rings=1, edge=0.0)


# ---------------------------------------------------------------------------
# o corpo
# ---------------------------------------------------------------------------

POT = Loft([(2.04, 0.7, 0.6, 0, -0.36), (2.2, 1.0, 0.94, 0, -0.46), (2.5, 1.2, 1.16, 0, -0.52), (2.78, 1.22, 1.1, 0, -0.46), (3.12, 1.16, 0.92, 0, -0.32), (3.56, 0.9, 0.57), (3.84, 0.5, 0.36)], 2.15)


def body(m, who):
    skin = lp.rgb(*SKIN)

    def low(turn):
        """A barra da regata: curta demais, mais ainda na frente."""
        return 2.62 + 0.15 * math.cos(math.radians(turn * 1.4))

    # a pança de fora, com o umbigo saltado, e o peito que a regata deixa ver
    turns = [-108 + 27 * k for k in range(9)]
    add_open(m, "TorsoPanca", skin, lambda bm: weave(bm, [[POT.point(t, y, -0.3 if abs(t) > 100 else 0.0) for t in turns] for y in (2.04, 2.2, 2.46, 2.82)]), middle=(0, 2.5, -0.1))
    patch(m, "TorsoPanca", skin, oval(0, 2.36, 0.1, 0.09, 7), 0.12, where=POT.face, rings=1, edge=0.0)
    turns = [-108 + 27 * k for k in range(9)]
    add_open(m, "TorsoRegata", near(SHIRT), lambda bm: weave(bm, [[POT.point(t, y or low(t) + up, -0.3 if abs(t) > 100 else g) for t in turns] for y, up, g in ((0, 0.0, -0.01), (0, 0.03, 0.08), (3.12, 0, 0.05), (3.56, 0, -0.02))]), middle=(0, 3.0, -0.1))
    patch(m, "TorsoPanca", skin, [(-0.42, 3.72), (-0.42, 3.46), (-0.26, 3.24), (0.0, 3.17), (0.26, 3.24), (0.42, 3.46), (0.42, 3.72)], 0.115, where=POT.face, rings=1, edge=0.095)
    # o suor: escorre do decote e embaixo dos braços
    patch(m, "TorsoSuor", SWEAT, [(-0.52, 3.42), (-0.52, 3.22), (-0.42, 3.04), (-0.25, 2.93), (-0.08, 2.9), (0.1, 2.86), (0.27, 2.93), (0.42, 3.04), (0.52, 3.22), (0.52, 3.42)], 0.1, where=POT.face, rings=1, edge=0.085)
    for s in (-1, 1):
        patch(m, "TorsoSuor", SWEAT, [(s * 82 + 17 * math.cos(a), 3.1 + 0.25 * math.sin(a)) for a in (2 * math.pi * k / 9 for k in range(9))], 0.1, where=POT.point, rings=1, edge=0.085, middle=(0, 3.1, 0))
    # a cueca, por cima da calça que cai, e a trena com a fita de fora
    hips = who.loft(HIPS)
    band(m, "HipTrena", near(YELLOW), hips, (2.06, 2.56), 0.075, cols=12, sides=(15, 375))
    out = hips.point(74, 2.0, 1.0) - hips.point(74, 2.0, 0.0)
    turn = math.degrees(math.atan2(out.x, out.z))
    puck = lp.place(tuple(hips.point(74, 2.0, 0.05)), (0, turn, 0)) @ lp.place((0, 0, 0), (90, 0, 0))
    square = [(0.27, 0.15), (0.15, 0.27), (-0.15, 0.27), (-0.27, 0.15), (-0.27, -0.15), (-0.15, -0.27), (0.15, -0.27), (0.27, -0.15)]
    add_open(m, "HipTrena", near(YELLOW), lambda bm: (weave(bm, [[puck @ Vector((a * k, y, b * k)) for a, b in square] for k, y in ((1, 0.0), (1, 0.2), (0.8, 0.26))], True),
                                                      bm.faces.new([bm.verts.new(puck @ Vector((a * 0.8, 0.26, b * 0.8))) for a, b in square])), middle=tuple(puck @ Vector((0, -1, 0))))
    m.add("HipTrena", near(YELLOW), lp.shape_box, lp.place(tuple(hips.point(84, 1.66, 0.17)), (6, turn, 0)), size=(0.18, 0.7, 0.04))
    # a botina (o outro pé vai de chinelo, que é do corpo): a sola de fora, a biqueira redonda e a calça caindo por cima
    x, z = 0.4 * who.wide, -0.12 * who.wide
    boot = Loft([(0.0, 0.43, 0.82, x, z), (0.14, 0.45, 0.85, x, z), (0.16, 0.39, 0.78, x, z), (0.38, 0.4, 0.72, x, z - 0.02), (0.58, 0.27, 0.34, x, z + 0.2)], 2.3)
    ring = [360 * (k + 0.5) / 9 for k in range(9)]
    add_open(m, "FootRBota", LEATHER, lambda bm: weave(bm, [[boot.point(t, y) for t in ring] for y, *_ in boot.rings], True), middle=(x, 0.3, z))


# ---------------------------------------------------------------------------
# as mãos e o que elas seguram (o quadro `held`: para cima na mão = para cima no mundo com o antebraço deitado para a frente; -Z = na frente do punho)
# ---------------------------------------------------------------------------

MUG = Vector((0, 0.06, -0.62))  # o meio da caneca na mão esquerda
FLASK = Vector((0, 0.08, -0.62))  # o meio da garrafa na mão direita
POUR, SPILL = (-6, 0, -98), (0, 12, -156)  # a garrafa derramando e a caneca de cabeça para baixo: { para trás, girada, para fora }, as poses do WorksClips
FALL, DROP = 0.9, 1.95  # o tamanho do fio da garrafa até a caneca e do que cai da caneca no pé (studs)


def falling(tilt, side):
    """Para onde é o chão, no quadro do que está na mão, quando ela está caída `tilt`; e de que lado da boca ele escorre."""
    turned = Matrix.Rotation(math.radians(tilt[0]), 3, "X") @ Matrix.Rotation(math.radians(side * tilt[1]), 3, "Y") @ Matrix.Rotation(math.radians(-side * tilt[2]), 3, "Z")
    down = turned.inverted() @ Vector((0, -1, 0))
    return down, (down - UP * down.dot(UP)).normalized()


def paw(m, who, side):
    """A luva de raspa: por cima da mão do corpo (que já é da cor dela), o dorso gordo e o punho largo."""
    hand = "HandR" if side > 0 else "HandL"
    w, t = who.wide, who.tall
    m.sphere(hand + "Luva", near(SUEDE), 0.31, tuple(who.at(1.0 * side, 1.64, 0.0)), scale=(0.86, 1.0, 1.06), segments=8, rings=4)
    wrist = Vector((side * 0.97 * w, 2.0 * t, 0))
    ring = [(wrist, Vector((math.sin(a), 0, math.cos(a))), UP) for a in (2 * math.pi * k / 8 for k in range(8))]
    hem(m, hand + "Luva", near(SUEDE), ring, [(0.21, -0.24), (0.41, 0.28), (0.22, 0.3)], middle=tuple(wrist))


def handle(m, label, color, where, wall, high):
    """A asa: sai da parede do que ele segura, passa por dentro da mão e volta."""
    m.sweep(label, color, [where @ Vector(p) for p in ((0, high, wall), (0, high, wall * 0.2), (0, -high, wall * 0.2), (0, -high, wall))], 0.085, segments=3, caps=False)


def mug(m, who):
    hold = held(who, -1)
    at = hold @ lp.place(tuple(MUG))
    m.add("HandLCaneca", TEAL, lp.shape_lathe, at, profile=[(0, -0.42), (0.35, -0.42), (0.38, 0.4), (0.31, 0.4), (0, 0.0)], segments=10)
    handle(m, "HandLCaneca", TEAL, hold, MUG.z + 0.34, 0.24)
    # o relógio, no punho da luva, do lado de baixo: para ver a hora ele tem de virar a mão (e a caneca) de cabeça para baixo
    wrist = hold @ lp.place((0, 0, 0.42))
    zero = wrist @ Vector((0, 0, 0))
    strap = [(zero, wrist @ Vector((math.sin(a), math.cos(a), 0)) - zero, wrist @ Vector((0, 0, 1)) - zero) for a in (2 * math.pi * k / 8 for k in range(8))]
    hem(m, "HandLCaneca", TEAL, strap, [(0.38, -0.12), (0.36, 0.13)], middle=tuple(zero))
    dial = wrist @ lp.place((0, -0.37, 0.0), (180, 0, 0))
    turnip(m, "HandLCaneca", TEAL, dial, [(0.31, -0.06), (0.32, 0.11), (0.23, 0.07)], 9)
    add_open(m, "HandLLuva", near(SUEDE), lambda bm: bm.faces.new([bm.verts.new(dial @ Vector((0.25 * math.sin(a), 0.075, 0.25 * math.cos(a)))) for a in (2 * math.pi * k / 9 for k in range(9))]), middle=tuple(dial @ Vector((0, -1, 0))))
    for turn, far in ((-50, 0.2), (64, 0.15)):
        add_open(m, "HandLCaneca", TEAL, lambda bm, turn=turn, far=far: bm.faces.new([bm.verts.new(dial @ (Matrix.Rotation(math.radians(turn), 3, "Y") @ Vector(p))) for p in ((-0.035, 0.09, -0.03), (0.035, 0.09, -0.03), (0.02, 0.09, far), (-0.02, 0.09, far))]), middle=tuple(dial @ Vector((0, -1, 0))))
    # o vaporzinho, parado
    for x, y, z, r, segments, rings in ((0.06, 0.68, 0.0, 0.25, 8, 4), (-0.1, 1.1, 0.03, 0.16, 5, 3)):
        m.sphere("HandLVapor", STEAM, r, tuple(at @ Vector((x, y, z))), (-90, 0, 0), segments=segments, rings=rings)
    # o café que cai quando ele vira a mão, com o respingo na ponta
    down, edge = falling(SPILL, -1)
    lip, brown = Vector((0, 0.36, 0)) + edge * 0.14, lp.rgb(*COFFEE)
    m.sweep("HandLJorro", brown, [at @ (lip + down * DROP * k) for k in (0, 0.14, 1)], [0.24, 0.14, 0.12], segments=5, caps=False)
    splash = Matrix.Translation(at @ (lip + down * (DROP + 0.05))) @ UP.rotation_difference(at.to_3x3() @ -down).to_matrix().to_4x4()
    turnip(m, "HandLJorro", brown, splash, [(0.36, 0.0), (0.2, 0.13), (0, 0.17)], 7)
    anchor(m, "HandLJorro", brown, at @ lip, at @ (lip + down * (DROP + 0.05)))


def flask(m, who):
    hold = held(who, 1)
    at = hold @ lp.place(tuple(FLASK))
    turnip(m, "HandRTermica", TEAL, at @ lp.place((0, 0, 0), (180, 0, 0)), [(0.2, -0.64), (0.36, -0.42), (0.34, 0.72), (0, 0.72)], 9)
    turnip(m, "HandRTampa", CREAM, at, [(0.27, 0.54), (0.28, 0.88), (0, 0.95)], 9)
    turnip(m, "HandRTampa", CREAM, at @ lp.place((0, 0, 0), (0, 180, 0)), [(0.365, -0.36), (0.375, -0.12)], 9)
    handle(m, "HandRTampa", CREAM, hold, FLASK.z + 0.32, 0.24)
    # o fio de café: sai da tampa e cai reto no mundo com a garrafa na pose POUR
    down, edge = falling(POUR, 1)
    lip = Vector((0, 0.9, 0)) + edge * 0.2
    m.sweep("HandRFio", lp.rgb(*COFFEE), [at @ (lip + down * FALL * k) for k in (-0.06, 0.14, 1)], [0.15, 0.115, 0.095], segments=5, caps=False)
    anchor(m, "HandRFio", lp.rgb(*COFFEE), at @ lip, at @ (lip + down * FALL))


def trowel(m, label, where):
    """A colher de pedreiro: o cabo na mão, o pescoço dobrado e a pá de ponta, virada para -Z."""
    m.sweep(label, STEEL, [where @ Vector(p) for p in ((0, -0.48, 0), (0, 0.38, 0))], [0.1, 0.075], segments=5)
    m.sweep(label, STEEL, [where @ Vector(p) for p in ((0, 0.34, 0.02), (0, 0.66, -0.18))], 0.07, segments=3, caps=False)
    blade = [(-0.42, 0.5), (0.42, 0.5), (0.4, 0.92), (0.0, 1.78), (-0.4, 0.92)]

    def shape(bm):
        for z in (-0.25, -0.13):
            for a, b in zip(blade, blade[1:] + blade[:1]):
                bm.faces.new([bm.verts.new(p) for p in ((0, 0.8, z), (*a, -0.18), (*b, -0.18))])
        lp.bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    m.add(label, STEEL, shape, where)


def hands(m, who):
    for s in (-1, 1):
        paw(m, who, s)
    m.rounded = ("HandRLuva", "HandLLuva")
    mug(m, who)
    flask(m, who)
    trowel(m, "HandRColher", held(who, 1))


# ---------------------------------------------------------------------------
# o canto dele
# ---------------------------------------------------------------------------

BRICK_SIZE = (0.5, 0.4, 0.98)


def corner(m):
    # o balde virado, com a tinta que escorreu quando ele estava em pé
    turnip(m, "StandBalde", WHITE, lp.place((SEAT.x, 0, SEAT.z)), [(0.84, 0.0), (0.84, 0.13), (0.77, 0.15), (0.64, SEAT.y), (0, SEAT.y)], 12)
    wall = Loft([(0.1, 0.776, 0.776, SEAT.x, SEAT.z), (SEAT.y, 0.64, 0.64, SEAT.x, SEAT.z)], 2.0)
    rim = [(90 * i + 90 * at, 0.3 + (high - 0.3) * k) for i, high in enumerate((0.66, 0.9, 0.54, 0.78)) for at, k in ((0.0, 0.0), (0.22, 0.12), (0.34, 0.8), (0.5, 1.0), (0.66, 0.8), (0.78, 0.12))]
    add_open(m, "StandTijolo", BRICK, lambda bm: weave(bm, [[wall.point(t, 0.12, 0.03) for t, _ in rim], [wall.point(t, y, 0.03) for t, y in rim]], True), middle=(SEAT.x, 0.5, SEAT.z))
    # os três tijolos, cada um para um lado
    for k, (dx, dz, turn) in enumerate(((0.0, 0.0, 5), (0.03, -0.04, -15), (-0.03, 0.03, 8))):
        m.box("StandTijolo", BRICK, BRICK_SIZE, (PILE.x + dx, BRICK_SIZE[1] * (k + 0.5), PILE.z + dz), (0, turn, 0), bevel=0.055)
    # a marmita aberta: o arroz e a linguiça
    tray = lp.place(tuple(TRAY), (0, -16, 0))
    turnip(m, "StandMarmita", STEEL, tray @ lp.place((0, 0, 0), (0, 0, 0), (1.25, 1, 0.9)), [(0.44, 0.0), (0.5, 0.3), (0.58, 0.325), (0.47, 0.35)], 11)
    turnip(m, "StandBalde", WHITE, tray @ lp.place((-0.02, 0.2, 0.0), (0, 0, 0), (1.2, 1, 0.88)), [(0.5, 0.14), (0.36, 0.22), (0.0, 0.27)], 9)
    m.tube("StandTijolo", BRICK, [tray @ Vector(p) for p in ((-0.3, 0.44, -0.17), (-0.02, 0.5, -0.26), (0.32, 0.4, -0.16))], [0.1, 0.12, 0.1], segments=6, cap_rings=1)


def rest_trowel():
    """A colher deitada em cima dos tijolos: a pá na quina da frente e o cabo na de trás."""
    return lp.place((PILE.x - 0.02, 3 * BRICK_SIZE[1] + 0.2, PILE.z + 0.52), (0, -6, 0)) @ lp.place((0, 0, 0), (-84, 0, 0))


def pedreiro():
    m, who = Pedreiro(), Obra()
    head(m)
    body(m, who)
    hands(m, who)
    corner(m)
    trowel(m, "RootColher", rest_trowel())
    return m.finish(who)


def build(only=None):
    return [pedreiro()]


if __name__ == "__main__":
    lp.run(build)
