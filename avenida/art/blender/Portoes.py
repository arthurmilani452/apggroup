"""O portão das bases: as duas folhas de cada cercado, que giram na dobradiça, e o cadeado mascarado (Portao1 a 3).

O PlotBuilder põe o Portao<n> dentro da peça Gate (que segura quem não é dono); quem gira, treme e arromba é a tela de cada um
(StarterPlayerScripts/GateFX, contas no Shared/GateRules). O frame é o do portão: a origem no chão, no meio do vão, +Z = a rua, X ao longo
do muro; desenhado fechado. Rótulos: FolhaE (a dobradiça em -Hinge), FolhaD (em +Hinge) e o miúdo que some de longe (BaseNear): PertoE e PertoD
(vão com a folha), PertoCadeado (o corpo), PertoArgola e PertoGonzo (o pino chumbado no poste, onde a dobradiça se apoia: fica parado): cada um
numa MeshPart por cor, só dele. A dobradiça é o Config.PlotLook.GateLeaf.Hinge.
  Portao1  madeira: tábuas de cabeça redonda, tortinhas e de duas cores, as ferragens pretas e um chinelo pregado de puxador
  Portao2  alambrado: a moldura de cano, a tela, o remendo de telha de zinco, a placa do vira-lata caramelo e a corrente dentro da mangueira
           de jardim
  Portao3  ferro: as barras com as lanças douradas em arco, a chapa de baixo, as volutas e o medalhão do ladrão partido no meio (metade em
           cada folha)
O cadeado é o mesmo nos três, do tamanho de cada um: gordinho, dourado, com a máscara de ladrão e o buraco da chave de boca aberta.

Rodar: python3 avenida/builder/build.py e depois python3 avenida/art/blender/build_all.py Portoes"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "builder"))

import lowpoly as lp  # noqa: E402
import bases  # noqa: E402
from Bases import GOLD, GOLD_DARK, INK, METAL, WHITE, layout, shape_bar, shape_pipe, shape_post  # noqa: E402

c = lp.rgb
HINGE = None  # Config.PlotLook.GateLeaf.Hinge (build)
VIEW = (0.35, 0.12, 1.3)
IRON, STEEL = c(44, 46, 56), c(206, 212, 224)
WOOD, WOOD_DARK = c(188, 134, 84), c(150, 102, 62)
SOLE, INSOLE, STRAP = c(46, 170, 70), c(120, 222, 80), c(255, 206, 54)  # o chinelo do jogo (Chinelo.py)
PIPE, MESH = c(150, 160, 172), c(160, 168, 178)
ZINC, HOSE = c(96, 176, 196), c(66, 172, 86)
PLATE, CARAMEL, CREAM, TONGUE = c(255, 206, 54), c(214, 142, 66), c(252, 232, 198), c(240, 96, 108)


def gate(level):
    m = lp.Model(f"Portao{level}", limit=bases.PORTAO_TRIS[f"Portao{level}"], view=VIEW)
    m.spin("FolhaE", (-HINGE, 0, 0), (0, 1, 0))
    m.spin("FolhaD", (HINGE, 0, 0), (0, 1, 0))
    for label in ("PertoE", "PertoD", "PertoCadeado", "PertoArgola"):
        m.separate(label)
    m.far = m.limit  # (o miúdo já vem escolhido pelo rótulo: isto só grava no models.json quanto ele pesa)
    return m


def leaves():
    """(rótulo, lado): x de uma peça = lado * distância do meio do portão."""
    return (("FolhaE", -1), ("FolhaD", 1))


def stick(m, label, color, a, b, w, d, material=""):
    """Uma barra chata de a até b (no plano do portão), w de largura no plano e d de fundo."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    m.box(label, color, (math.hypot(dx, dy), w, d), pos=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2),
          rot=(0, 0, math.degrees(math.atan2(dy, dx))), material=material)


def gudgeons(m, heights, half, post):
    """Os gonzos: debaixo de cada tubo da dobradiça (centro em `heights`, `half` de meia altura), a barra que sai do poste (a face dele em
    X = `post`) e segura a folha. Quem gira é a folha; eles ficam."""
    m.separate("PertoGonzo")
    near, far = HINGE - 0.1, post + 0.06
    for s in (-1, 1):
        for y in heights:
            m.box("PertoGonzo", IRON, (far - near, 0.16, 0.2), pos=(s * (near + far) / 2, y - half - 0.08, 0.02), **METAL)


def pipe(m, label, color, a, b, r, segments=6, material="Metal"):
    dx, dy = b[0] - a[0], b[1] - a[1]
    at = lp.place(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), (0, 0, math.degrees(math.atan2(dy, dx))))
    m.add(label, color, shape_pipe, at, material, length=math.hypot(dx, dy), r=r, segments=segments)


def padlock(m, y, k, z):
    """O cadeado mascarado: (0, y, z) = o meio do corpo; k = a largura dele. A argola atravessa o que ele tranca."""
    def at(u, v, w=0.0):
        return (u * k, y + v * k, z + w * k)
    d = 0.42
    m.box("PertoCadeado", GOLD, (k, 0.86 * k, d * k), pos=at(0, 0), bevel=0.13 * k, **METAL)
    # a máscara: a faixa com as pontas redondas, abraçando o corpo, e o nó do lado
    band = lp.rounded_outline([(-0.53, -0.15), (0.53, -0.15), (0.53, 0.19), (-0.53, 0.19)], 0.13, steps=2)
    m.prism("PertoCadeado", INK, [(u * k, v * k) for u, v in band], (d + 0.07) * k, pos=at(0, 0.06), plane="XY")
    for tilt in (28, -18):
        m.prism("PertoCadeado", INK, [(0, -0.05 * k), (0.32 * k, -0.11 * k), (0.32 * k, 0.09 * k), (0, 0.05 * k)], 0.06 * k, pos=at(0.5, 0.08, -0.02),
                rot=(0, 0, tilt), plane="XY")
    front = d / 2 + 0.03
    for s in (-1, 1):
        m.dome("PertoCadeado", WHITE, 0.145 * k, 0.07 * k, pos=at(s * 0.2, 0.08, front), rot=(90, 0, 0), scale=(1, 1, 1.06), segments=8, rings=2)
        m.dome("PertoCadeado", INK, 0.062 * k, 0.035 * k, pos=at(s * 0.2 + 0.035, 0.06, front + 0.062), rot=(90, 0, 0), segments=6, rings=1)
    # o buraco da chave: a boca aberta de susto
    mouth = [(0.075 * math.cos(math.radians(a)), 0.075 * math.sin(math.radians(a))) for a in (-40, 20, 90, 160, 220)]
    m.prism("PertoCadeado", INK, [(u * k, v * k) for u, v in mouth + [(-0.085, -0.17), (0.085, -0.17)]], 0.05 * k, pos=at(0, -0.21, d / 2), plane="XY")
    # a argola
    r, tube = 0.29, 0.085
    arc = [(-r, 0.36)] + [(r * math.cos(math.radians(a)), 0.62 + r * math.sin(math.radians(a))) for a in (180, 135, 90, 45, 0)] + [(r, 0.36)]
    m.sweep("PertoArgola", STEEL, [at(u, v) for u, v in arc], tube * k, segments=6, caps=False, **METAL)


# ---------------------------------------------------------------------------
# madeira
# ---------------------------------------------------------------------------

def plank(w, h, tip, lean):
    """O contorno de uma tábua em pé (o pé em y = 0), de cabeça redonda e um tico torta."""
    half = w / 2
    top = [(half * math.cos(math.radians(a)) + lean, h - tip + tip * math.sin(math.radians(a))) for a in (0, 50, 90, 130, 180)]
    return [(-half, 0.0), (half, 0.0)] + top


def portao1():
    m = gate(1)
    first, width, gap = 0.08, 0.69, 0.045
    tops = (2.98, 2.86, 2.7, 2.6, 2.56)  # do meio para a dobradiça
    lean = (0.02, -0.025, 0.02, -0.02, 0.0)
    for label, s in leaves():
        for k in range(5):
            x = s * (first + width / 2 + k * (width + gap))
            color = WOOD if (k + (s > 0)) % 2 == 0 else WOOD_DARK
            m.prism(label, color, plank(width, tops[k] - 0.16 - 0.05 * (k % 2), 0.2, lean[k] * s), 0.15, pos=(x, 0.16, 0.012 * (k % 2)), plane="XY")
        # atrás: as duas travessas e a mão francesa
        far = first + 5 * width + 4 * gap - 0.08
        for y in (0.66, 2.02):
            m.add(label, WOOD_DARK, lp.shape_box, lp.place((s * (first + far) / 2 + s * 0.03, y, -0.15)), size=(far - first - 0.1, 0.3, 0.15))
        stick(m, label, WOOD_DARK, (s * (first + 0.35), 1.82, -0.15), (s * (far - 0.35), 0.86, -0.15), 0.26, 0.13)
        # na frente: a ferragem preta, em ponta de lança, com os cravos, e o tubo da dobradiça
        for y in (0.66, 2.02):
            strap = [(3.8, -0.13), (3.8, 0.13), (2.5, 0.1), (2.3, 0.2), (1.92, 0.0), (2.3, -0.2), (2.5, -0.1)]
            m.prism(label, IRON, [(s * u, v) for u, v in strap], 0.07, pos=(0, y, 0.125), plane="XY", **METAL)
            m.cylinder(label, IRON, 0.44, 0.15, pos=(s * HINGE, y, 0.02), segments=8, **METAL)
            for u in (2.75, 3.4):
                m.cylinder("Perto" + label[-1], GOLD_DARK, 0.06, 0.075, pos=(s * u, y, 0.18), axis="Z", radius2=0.03, segments=5, **METAL)
    gudgeons(m, (0.66, 2.02), 0.22, 4.2)
    # o chinelo pregado de puxador, na folha da direita
    sole = [(0.0, -0.62), (0.2, -0.56), (0.31, -0.36), (0.3, -0.12), (0.22, 0.12), (0.23, 0.38), (0.14, 0.57), (0.0, 0.62),
            (-0.14, 0.57), (-0.23, 0.38), (-0.22, 0.12), (-0.3, -0.12), (-0.31, -0.36), (-0.2, -0.56)]
    cx, cy, z, tilt = 0.86, 1.36, 0.1, -14.0
    m.prism("PertoD", SOLE, sole, 0.1, pos=(cx, cy, z + 0.03), rot=(0, 0, tilt), plane="XY")
    m.prism("PertoD", INSOLE, [(0.88 * u, 0.9 * v) for u, v in sole[::2]], 0.05, pos=(cx, cy, z + 0.1), rot=(0, 0, tilt), plane="XY")
    turn = math.radians(tilt)
    def on(u, v, w):
        return (cx + u * math.cos(turn) - v * math.sin(turn), cy + u * math.sin(turn) + v * math.cos(turn), z + w)
    for s in (-1, 1):
        m.sweep("PertoD", STRAP, [on(0.0, -0.3, 0.12), on(s * 0.13, -0.16, 0.25), on(s * 0.26, 0.06, 0.1)], 0.05, segments=5)
    m.cylinder("PertoD", GOLD_DARK, 0.07, 0.07, pos=on(0, 0.4, 0.14), axis="Z", radius2=0.04, segments=5, **METAL)
    # a trava: a chapa de ferro das duas folhas, com o cadeado
    for label, s in leaves():
        m.box(label, IRON, (0.46, 0.24, 0.08), pos=(s * 0.33, 1.94, 0.14), **METAL)
    padlock(m, 1.5, 0.62, 0.36)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# alambrado
# ---------------------------------------------------------------------------

def dog_plate(m, x, y, z):
    """A placa do vira-lata caramelo mascarado, amarrada na tela da folha da direita: quem chega sabe quem é que manda ali."""
    label = "PertoD"
    m.prism(label, PLATE, lp.rounded_outline([(-1.2, -1.05), (1.2, -1.05), (1.2, 1.05), (-1.2, 1.05)], 0.3, steps=2), 0.12, pos=(x, y, z), rot=(0, 0, -4), plane="XY")
    f = z + 0.05
    for s in (-1, 1):  # as orelhas: uma em pé, a outra caída
        ear = [(-0.2, -0.1), (0.24, -0.16), (0.16, 0.5), (-0.04, 0.56)] if s < 0 else [(-0.22, -0.02), (0.16, 0.1), (0.42, -0.3), (0.2, -0.46)]
        m.prism(label, CARAMEL, ear, 0.16, pos=(x + s * 0.52, y + 0.42, f + 0.07), plane="XY")
    m.dome(label, CARAMEL, 0.72, 0.36, pos=(x, y - 0.02, f), rot=(90, 0, 0), scale=(1, 1, 0.98), segments=12, rings=3)
    mask = lp.rounded_outline([(-0.74, -0.17), (0.74, -0.17), (0.74, 0.2), (-0.74, 0.2)], 0.14, steps=2)
    m.prism(label, INK, mask, 0.34, pos=(x, y + 0.14, f + 0.12), plane="XY")
    for s in (-1, 1):
        m.dome(label, CREAM, 0.15, 0.07, pos=(x + s * 0.27, y + 0.15, f + 0.28), rot=(90, 0, 0), segments=7, rings=2)
        m.dome(label, INK, 0.07, 0.05, pos=(x + s * 0.25, y + 0.14, f + 0.34), rot=(90, 0, 0), segments=5, rings=1)
    m.dome(label, CREAM, 0.38, 0.32, pos=(x, y - 0.32, f + 0.16), rot=(90, 0, 0), scale=(1.1, 1, 0.8), segments=9, rings=2)
    m.dome(label, INK, 0.15, 0.12, pos=(x, y - 0.18, f + 0.42), rot=(90, 0, 0), scale=(1.15, 1, 0.85), segments=6, rings=2)
    m.prism(label, TONGUE, [(-0.13, 0.12), (0.13, 0.12), (0.14, -0.16), (0.0, -0.28), (-0.14, -0.16)], 0.1, pos=(x + 0.08, y - 0.66, f + 0.24), plane="XY")


def portao2():
    m = gate(2)
    lo, hi, inner, outer, r = 0.45, 11.7, 0.24, 3.68, 0.15
    for label, s in leaves():
        frame = lp.rounded_outline([(inner, lo), (outer, lo), (outer, hi), (inner, hi)], 0.55, steps=2)
        m.loop(label, PIPE, [(s * u, v, 0.0) for u, v in frame], r, normal=(0, 0, 1), segments=6, **METAL)
        for y in (3.5, 6.9):
            pipe(m, label, PIPE, (s * inner, y, 0), (s * outer, y, 0), 0.11, segments=5)
        m.box(label, MESH, (outer - inner - 0.1, hi - lo - 0.1, 0.05), pos=(s * (inner + outer) / 2, (lo + hi) / 2, 0), material="DiamondPlate")
        for y in (1.5, 6.0, 10.6):  # as abraçadeiras da dobradiça
            m.cylinder(label, IRON, 0.5, 0.22, pos=(s * HINGE, y, 0), segments=6, **METAL)
    gudgeons(m, (1.5, 6.0, 10.6), 0.25, 4.22)
    # o remendo de telha de zinco, amarrado torto na folha da esquerda
    waves = 7
    wide, high = 2.9, 2.5
    top = [(-wide / 2 + wide * k / (2 * waves), 0.09 * (-1) ** k) for k in range(2 * waves + 1)]
    m.prism("FolhaE", ZINC, top + [(u, v - 0.05) for u, v in reversed(top)], high, pos=(-1.98, 2.0, 0.2), rot=(0, 0, 2.5), plane="XZ", **METAL)
    for u, v in ((-3.2, 2.98), (-0.75, 3.05), (-3.1, 1.0), (-0.72, 1.08)):  # os parafusos com arruela
        m.cylinder("PertoE", GOLD_DARK, 0.08, 0.13, pos=(u, v, 0.31), axis="Z", radius2=0.05, segments=5, **METAL)
    dog_plate(m, 1.98, 8.75, 0.24)
    # a corrente dentro da mangueira de jardim, dando a volta nos dois canos do meio
    y = 6.35
    ring = [(0.62 * math.cos(math.radians(a)), y + 0.1 * math.sin(math.radians(2 * a)), 0.38 * math.sin(math.radians(a))) for a in range(0, 360, 45)]
    m.loop("PertoE", HOSE, ring, 0.14, normal=(0, 1, 0), segments=5)
    padlock(m, y - 0.98, 1.12, 0.52)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# ferro
# ---------------------------------------------------------------------------

def crown(u):
    """A altura da travessa de cima a u studs do meio: o arco do portão."""
    return 11.1 - 1.15 * (u / 3.6) ** 2


def spear(m, label, x, y, k=1.0):
    m.lathe(label, GOLD, [(0.0, 0.0), (0.18 * k, 0.24 * k), (0.0, 0.92 * k)], pos=(x, y, 0), segments=5, **METAL)


def half_disc(r, s, steps=8, cut=0.07):
    """Meia moeda do lado s do portão, com o corte reto a `cut` do meio."""
    a0 = math.degrees(math.acos(cut / r))
    pts = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in [-a0 + 2 * a0 * k / steps for k in range(steps + 1)]]
    return [(s * u, v) for u, v in pts]


def portao3():
    m = gate(3)
    far, near = 3.66, 0.24
    for label, s in leaves():
        # os montantes, as travessas retas e a de cima em arco
        m.add(label, IRON, lp.shape_box, lp.place((s * far, (0.2 + crown(far) + 0.1) / 2, 0)), "Metal", size=(0.34, crown(far) - 0.1, 0.36))
        m.add(label, IRON, lp.shape_box, lp.place((s * near, (0.2 + crown(near) + 0.1) / 2, 0)), "Metal", size=(0.3, crown(near) - 0.1, 0.36))
        for y in (0.5, 3.2, 5.3):
            m.add(label, IRON, shape_bar, lp.place((s * (far + near) / 2, y, 0)), "Metal", size=(far - near, 0.26, 0.26))
        m.sweep(label, IRON, [(s * u, crown(u), 0) for u in (far, 2.8, 1.95, 1.1, near)], 0.2, segments=4, caps=False, **METAL)
        # a chapa de baixo com o losango dourado
        m.add(label, IRON, lp.shape_box, lp.place((s * (far + near) / 2, 1.85, 0)), "Metal", size=(far - near, 2.7, 0.1))
        m.prism(label, GOLD, [(0.62, 0), (0, 0.8), (-0.62, 0), (0, -0.8)], 0.2, pos=(s * (far + near) / 2, 1.85, 0), plane="XY", **METAL)
        # as barras, com as lanças
        for u in (0.95, 1.63, 2.31, 2.99):
            m.add(label, IRON, shape_bar, lp.place((s * u, (3.2 + crown(u)) / 2, 0), (0, 0, 90)), "Metal", size=(crown(u) - 3.2, 0.17, 0.17))
            spear(m, label, s * u, crown(u) + 0.08)
        spear(m, label, s * near, crown(near) + 0.08, 1.15)
        spear(m, label, s * far, crown(far) + 0.08, 1.15)
        # as volutas, entre as duas travessas do meio
        for k, u in enumerate((1.29, 2.65)):
            turn = 1 if k == 0 else -1
            curl = [(u + turn * 0.42 * math.cos(math.radians(a)) * (1 - 0.0016 * a), 4.25 + 0.72 * math.sin(math.radians(a)) * (1 - 0.0016 * a)) for a in range(-90, 271, 60)]
            m.sweep(label, GOLD, [(s * p, q, 0) for p, q in curl], 0.075, segments=4, caps=False, **METAL)
        # o medalhão do ladrão, partido no meio: a moeda, a borda, a máscara e o olho
        y = 7.75
        m.prism(label, GOLD_DARK, half_disc(1.55, s), 0.42, pos=(0, y, 0), plane="XY", **METAL)
        m.prism(label, GOLD, half_disc(1.32, s), 0.54, pos=(0, y, 0), plane="XY", **METAL)
        m.prism(label, IRON, [(s * u, v) for u, v in ((0.07, 0.42), (0.75, 0.55), (1.44, 0.3), (1.44, -0.22), (0.62, -0.3), (0.07, 0.02))], 0.62, pos=(0, y + 0.12, 0), plane="XY",
                **METAL)
        grin = [(0.07, -0.86), (0.4, -0.8), (0.74, -0.58), (0.8, -0.68), (0.46, -0.98), (0.07, -1.05)] if s > 0 else [(0.07, -0.86), (0.42, -0.84), (0.46, -0.94), (0.07, -1.05)]
        m.prism(label, IRON, [(s * u, v) for u, v in grin], 0.6, pos=(0, y + 0.12, 0), plane="XY", **METAL)
        for side in (-1, 1):
            m.dome("Perto" + label[-1], WHITE, 0.27, 0.09, pos=(s * 0.66, y + 0.24, side * 0.3), rot=(90 * side, 0, 0), segments=8, rings=2)
        m.dome(label, IRON, 0.12, 0.05, pos=(s * 0.66 + 0.06, y + 0.21, 0.37), rot=(90, 0, 0), segments=6, rings=1, **METAL)
        # a dobradiça e a trava
        for hy in (1.2, 9.0):
            m.cylinder(label, GOLD_DARK, 0.6, 0.2, pos=(s * HINGE, hy, 0), segments=6, **METAL)
        m.box(label, GOLD_DARK, (0.52, 0.34, 0.1), pos=(s * 0.36, 5.3, 0.2), **METAL)
    padlock(m, 4.42, 1.2, 0.5)
    m.pivot()
    return m


def build():
    global HINGE
    HINGE = layout()["look"]["GateLeaf"]["Hinge"]
    return [portao1(), portao2(), portao3()]


if __name__ == "__main__":
    lp.run(build)
