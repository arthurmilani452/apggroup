"""Os atendentes de duas das lojas novas (Config.ClerkLook.People), a OSSO DURO e a PÉ DE VENTO: o corpo é o do povo da rua (PedCorpo) e aqui está o que é só
de cada um, desenhado no tamanho final, como no AtendentesBalcao.py (leia o cabeçalho de lá: rótulos, momentos e contrapeso).

  AtdFosseis   Dra. Poeira: a arqueóloga coberta de pó. Só está limpo o lugar onde os óculos ficavam (eles agora moram no capacete); a trança amarrada com um
               osso, o lenço, o colete de bolsos, o pincelão e o ossinho que ela espana.
               Mania: espana o ossinho, o pó sobe no nariz, ela espirra (HeadPisca, HeadPiscaRisco, HeadEspirro) e some na nuvem (RootPo, que cresce
               em volta da cabeça)
  AtdTenis     Rolimã: o patinador que vive caindo (o curativo no nariz é de ontem): o cabelão redondo com a faixa e o fonão, a camiseta de listras, o colar
               de cadarço e, na mão esquerda, o tênis de asinha que quer ir embora, preso pelo cadarço como um balão. Os patins têm 0,4 de altura (Spot.Up).
               Mania: dança no lugar, o tênis puxa o braço dele para cima, ele puxa de volta e dá um laço no ar (RootLaco, que cresce entre as mãos)

Rodar: python3 avenida/art/blender/build_all.py AtendentesNovosB"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from AtendentesBalcao import HAPPY, TIGHT, UP, Atendente, eyes, held, shut  # noqa: E402
from Ladroes import MOUTH, Medida, hem  # noqa: E402
from LojasNovasKit import Kit, osso  # noqa: E402
from LojaTenis import laco_gordo, tenis  # noqa: E402
from Pedestres import HEAD_Y, TORSO, band, bun, face, fringe, lock, oval, patch, skull, smile, wrap  # noqa: E402
from Policiais import fist, near  # noqa: E402

# altura, largura e cabeça de cada um: as da ficha (Config.ClerkLook)
SIZES = {"Fosseis": (1.2, 1.12, 1.54), "Tenis": (1.32, 1.06, 1.46)}
PATIM = 0.4  # a altura dos patins: o Spot.Up da ficha


class Balcao(Medida):
    """O tamanho de cada um (a Medida dos ladrões, com a tabela daqui)."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


class Gente(Atendente):
    """O atendente de sempre, com a sombra lisa até 80 graus: a bola de seis lados sai redonda."""

    def __init__(self, name):
        super().__init__(name)
        self.sharp = math.radians(80)


def bola(m, label, color, pos, r, segments=6, rings=4, turn=0, scale=(1.0, 0.92, 1.0)):
    m.sphere(label, color, r, tuple(pos), (0, turn, 0), scale, segments=segments, rings=rings)


# ---------------------------------------------------------------------------
# Dra. Poeira
# ---------------------------------------------------------------------------

def monte(m, label, color, where, r, h, segments=6, scale=(1.0, 1.0, 1.0)):
    """Um montinho de pó, em cima de alguma coisa."""
    m.add(label, color, lp.shape_lathe, where @ lp.place((0, 0, 0), (0, 0, 0), scale), profile=[(r, -0.03), (r * 0.74, h * 0.68), (0, h)], segments=segments)


def poeira():
    m, who = Gente("AtdFosseis"), Balcao("Fosseis")
    t, w = who.tall, who.wide
    clean = (150, 90, 60)
    hair, khaki, teal, terra, red = lp.rgb(70, 42, 38), lp.rgb(214, 176, 112), lp.rgb(22, 104, 108), lp.rgb(158, 84, 50), lp.rgb(208, 60, 46)
    powder, bone, wood, glove = lp.rgb(250, 224, 178), lp.rgb(244, 226, 184), lp.rgb(156, 98, 56), (176, 104, 56)
    # o cabelo que sobra embaixo do capacete e a trança de lado, amarrada com um osso
    fringe(m, "HeadCabelo", hair, (60, 74, 92, 106, 114), 40, 7, (50, 310), (0.02, 0.09, -0.02))
    path = ((0.6, -0.2, 0.12, 0.17), (0.75, -0.42, -0.03, 0.2), (0.8, -0.6, -0.18, 0.13), (0.77, -0.82, -0.35, 0.2), (0.7, -1.02, -0.46, 0.12), (0.64, -1.2, -0.52, 0.08), (0.57, -1.4, -0.56, 0.14), (0.57, -1.62, -0.52, 0.03))
    m.tube("HeadCabelo", hair, [Vector((x, HEAD_Y + y, z)) for x, y, z, _ in path], [r for *_, r in path], segments=5, cap_rings=1)
    m.add("HeadPo", powder, lp.shape_prism, lp.place((0.63, HEAD_Y - 1.2, -0.62), (0, -14, 14)), outline=osso(0.8, 0.08, 0.17, 2), depth=0.18, plane="XY")
    lock(m, "HeadCabelo", hair, [Vector((x, HEAD_Y + y, z)) for x, y, z in ((-0.64, 0.0, -0.2), (-0.79, -0.28, -0.18), (-0.76, -0.56, -0.28))], [0.12, 0.14, 0.03], 4)
    # o capacete de explorador, torto, com o pó acumulado e os óculos de escavação empurrados para cima
    hat = lp.place((0.0, HEAD_Y + 0.44, 0.06), (9, 0, -6))
    m.add("HeadChapeu", khaki, lp.shape_lathe, hat, profile=[(0.76, -0.04), (1.18, -0.27), (1.24, -0.2), (0.93, 0.08), (0.88, 0.4), (0.56, 0.76), (0, 0.9)], segments=11)
    m.add("HeadOculos", teal, lp.shape_lathe, hat, profile=[(0.98, 0.05), (0.93, 0.29)], segments=11)
    for x, y, z, r, h in ((-0.14, 0.8, -0.02, 0.42, 0.24), (0.9, -0.13, -0.5, 0.27, 0.16), (-0.94, -0.13, -0.36, 0.3, 0.17)):
        monte(m, "HeadPo", powder, hat @ lp.place((x, y, z), (0, 40 * x, -x * 24)), r, h)
    for s in (-1, 1):
        lens = hat @ lp.place((s * 0.34, 0.24, -0.97), (-76, s * 14, 0))
        m.add("HeadOculos", teal, lp.shape_lathe, lens, profile=[(0.32, -0.12), (0.35, 0.13), (0.27, 0.19)], segments=9)
        m.add("HeadLente", lp.rgb(136, 214, 214), lp.shape_lathe, lens, profile=[(0.262, 0.17), (0.2, 0.235), (0, 0.26)], segments=9)
    # a cara: pó por todo lado, menos na marca dos óculos
    for s in (-1, 1):
        patch(m, "HeadLimpo", lp.rgb(*clean), oval(s * 0.27, 0.04, 0.34, 0.385, 12), 0.05, rings=1, edge=0.022)
    on = eyes(m, 0.27, 0.05, 0.215, 0.275, 0.2, (0.03, 0.01, 0.115, 0.15))
    shut(m, clean, on, 0.27, 0.05, 0.215, 0.275, TIGHT, 0.036)
    nose = face(0, -0.17)
    bola(m, "HeadLimpo", lp.rgb(*clean), (0, nose.y, nose.z - 0.06), 0.16, 6, 4)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.42, 0.21, 0.05, 0.14, 6), 0.045, rings=1, edge=0.014)
    patch(m, "HeadDente", lp.rgb(255, 250, 238), [(-0.13, -0.465), (0.0, -0.465), (0.0, -0.375), (-0.13, -0.37)], 0.075, rings=1, edge=0.05)
    patch(m, "HeadEspirro", near(MOUTH, 3), oval(0, -0.49, 0.24, 0.21, 8), 0.1, rings=1, edge=0.03)
    # o lenço no pescoço, com o nó, e o colete de bolsos
    body = who.loft(TORSO)
    ring = [(Vector((0.4 * w * math.sin(a), 3.4 * t, 0.36 * w * math.cos(a))), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (2 * math.pi * k / 8 for k in range(8))]
    hem(m, "TorsoLenco", red, ring, [(0.1, -0.16), (0.24, -0.02), (0.02, 0.1)])
    patch(m, "TorsoLenco", red, [(-0.42 * w, 3.32 * t), (-0.02, 2.84 * t), (0.42 * w, 3.32 * t)], 0.15, where=body.face, rings=1, edge=0.05)
    wrap(m, "TorsoColete", terra, body, lambda v: (16 + 14 * v ** 2, 344 - 14 * v ** 2), [y * t for y in (2.12, 2.42, 2.78, 3.1, 3.36)], 0.07, cols=8)
    for s in (-1, 1):
        x, y, a, b = s * 0.45 * w, 2.66 * t, 0.24 * w, 0.2 * t
        patch(m, "TorsoColete", terra, [(x - a, y + b), (x - a, y - b * 0.55), (x - a * 0.6, y - b), (x + a * 0.6, y - b), (x + a, y - b * 0.55), (x + a, y + b)], 0.2, where=body.face, rings=1, edge=0.05)
    # o pincelão e o ossinho
    tool = held(who, 1)
    m.add("HandRCabo", wood, lp.shape_lathe, tool, profile=[(0, -0.56), (0.13, -0.46), (0.09, 0.0), (0.13, 0.48)], segments=6)
    flat = tool @ lp.place((0, 0, 0), (0, 90, 0), (1.25, 1, 0.62))
    m.add("HandRVirola", teal, lp.shape_lathe, flat, profile=[(0.17, 0.42), (0.24, 0.76)], segments=8)
    m.add("HandRCerdas", lp.rgb(196, 122, 62), lp.shape_lathe, flat, profile=[(0.22, 0.72), (0.37, 1.18), (0.3, 1.46), (0, 1.62)], segments=8)
    small = held(who, -1)
    m.add("HandLOsso", bone, lp.shape_slab, small @ lp.place((0, 0.1, 0), (0, 90, 90)), outline=osso(1.86, 0.13, 0.26, 3), depth=0.32, bevel=0.08, segments=1)
    fist(m, who, lp.rgb(*glove), 1, 1.66, 2)
    fist(m, who, lp.rgb(*glove), -1, 1.66, 2)
    # a nuvem do espirro, parada no ar em volta da cabeça
    c = Vector((0, 4.95, -0.4))
    for k, (x, y, z, r) in enumerate(((-1.0, 0.0, -0.3, 1.0), (0.95, -0.25, -0.35, 1.1), (0.2, 0.8, -0.15, 0.95), (-0.15, -0.65, -0.8, 0.9))):
        bola(m, "RootPo", lp.rgb(248, 230, 196), c + Vector((x, y, z)), r, 7, 4, 25 * k)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Rolimã
# ---------------------------------------------------------------------------

def asinha(k, label, color, side):
    """Uma asinha de três penas, vista dos dois lados: a raiz na origem, aberta para trás (-x), para cima e para fora."""
    pts = [(0.0, 0.0, 0.0), (0.25, 0.5, 0.1), (-0.35, 1.15, 0.45), (-1.25, 1.55, 0.7), (-0.95, 1.0, 0.55), (-1.35, 0.85, 0.55), (-0.85, 0.5, 0.35), (-1.05, 0.25, 0.3)]
    loop = [(x, y, side * z) for x, y, z in pts]
    k.faces(label, color, [loop, loop[::-1]])


def crespo(bm, r, segments, rings):
    """Uma bola de cabelo crespo: os caroços entram e saem, em xadrez."""
    rows = []
    for j in range(rings + 1):
        down = math.pi * j / rings
        turns = 1 if j in (0, rings) else segments
        rows.append([bm.verts.new(Vector((math.sin(down) * math.sin(a), math.cos(down), math.sin(down) * math.cos(a))) * r * (1 if turns == 1 else 1.045 if (k + j) % 2 else 0.965))
                     for k, a in ((k, 2 * math.pi * (k + 0.5 * (j % 2)) / segments) for k in range(turns))])
    for a, b in zip(rows, rows[1:]):
        for k in range(segments):
            i = (k + 1) % segments
            bm.faces.new((a[0], b[k], b[i]) if len(a) == 1 else (a[k], a[i], b[0]) if len(b) == 1 else (a[k], a[i], b[i], b[k]))


def rolima():
    m, who = Gente("AtdTenis"), Balcao("Tenis")
    t, w = who.tall, who.wide
    skin = (150, 98, 66)
    hair, coral, mint, yellow = lp.rgb(62, 38, 44), lp.rgb(226, 90, 68), lp.rgb(98, 190, 164), lp.rgb(246, 184, 66)
    cream, tape, violet = lp.rgb(255, 246, 222), lp.rgb(246, 200, 150), lp.rgb(128, 102, 196)
    # o cabelão redondo, uma nuvem mais larga que a cabeça
    top = lp.place((0, HEAD_Y + 0.8, 0.38), (0, 0, 0), (1.18, 1.0, 1.0))
    m.add("HeadCabelo", hair, crespo, top, r=1.15, segments=13, rings=8)
    # a faixa de suor, com a listra
    ring = [(skull(a, 61), (skull(a, 61, 1.0) - skull(a, 61)).normalized(), UP) for a in range(-100, 101, 25)]
    hem(m, "HeadFaixa", coral, ring, [(-0.02, -0.13), (0.09, -0.1), (0.1, 0.1), (-0.02, 0.14)], closed=False, middle=(0, HEAD_Y, 0))
    hem(m, "HeadDente", cream, ring, [(0.108, -0.04), (0.112, 0.045)], closed=False, middle=(0, HEAD_Y, 0))
    # o fonão, com o arco largo rente ao cabelo
    arch = [(Vector((1.38 * math.cos(a), HEAD_Y + 0.8 + 1.18 * math.sin(a), 0.12)), Vector((math.cos(a), math.sin(a), 0)), Vector((0, 0, 1))) for a in (math.radians(-42 + 26.4 * i) for i in range(11))]
    hem(m, "HeadFone", mint, arch, [(-0.05, -0.19), (0.08, -0.13), (0.08, 0.13), (-0.05, 0.19)], closed=False, middle=(0, HEAD_Y + 0.8, 0.12))
    for s in (-1, 1):
        bun(m, "HeadFone", mint, 0.42, 0.4, (s * 0.95, HEAD_Y - 0.02, 0.06), segments=9)
        m.add("HeadFaixa", coral, lp.shape_lathe, lp.place((s * 1.12, HEAD_Y - 0.02, 0.06), (0, 0, -s * 90)), profile=[(0.26, 0.0), (0.21, 0.09), (0, 0.11)], segments=9)
    # o pente espetado no cabelo
    m.add("HeadFaixa", coral, lp.shape_prism, lp.place((-0.74, HEAD_Y + 1.62, -0.42), (0, 0, 28)), outline=[(-0.12, -0.5), (0.12, -0.5), (0.24, 0.06), (0.22, 0.34), (0.08, 0.5), (-0.08, 0.5), (-0.22, 0.34), (-0.24, 0.06)], depth=0.14, plane="XY")
    # a cara: o olho arregalado, o curativo atravessado no nariz e o sorriso com a janelinha
    on = eyes(m, 0.27, 0.03, 0.215, 0.28, 0.2, (0.03, 0.0, 0.115, 0.155))
    shut(m, skin, on, 0.27, 0.03, 0.215, 0.28, HAPPY, 0.04)
    strip = [(face(x, -0.15, g), Vector((0, 0, -1)), Vector((-0.12, 1, 0))) for x, g in ((-0.3, 0.02), (-0.15, 0.075), (0.0, 0.155), (0.15, 0.075), (0.3, 0.02))]
    hem(m, "HeadCurativo", tape, strip, [(-0.02, -0.1), (0.022, -0.075), (0.022, 0.075), (-0.02, 0.1)], closed=False, middle=(0, HEAD_Y, 0))
    patch(m, "HeadBoca", MOUTH, smile(0, -0.42, 0.28, 0.06, 0.2, 7), 0.045, rings=1, edge=0.014)
    for s in (-1, 1):
        patch(m, "HeadDente", cream, [(s * 0.035, -0.4), (s * 0.19, -0.385), (s * 0.17, -0.475), (s * 0.04, -0.49)], 0.075, rings=1, edge=0.055)
    # a camiseta de listras e o colar de cadarço, com o tênis de ouro
    body = who.loft(TORSO)
    for low, high in ((2.32, 2.46), (2.6, 2.74)):
        band(m, "TorsoListra", coral, body, (low * t, high * t), 0.03, 12)
    m.sweep("TorsoColar", mint, [body.face(x * w, y * t, 0.05) for x, y in ((0.42, 3.38), (0.32, 3.18), (0.15, 3.02), (0.0, 2.97), (-0.15, 3.02), (-0.32, 3.18), (-0.42, 3.38))], 0.055, segments=3)
    m.add("TorsoOuro", yellow, lp.shape_prism, lp.place(tuple(body.face(0, 2.84 * t, 0.14)), (0, 180, 8)), outline=[(-0.32, -0.2), (0.36, -0.2), (0.42, -0.08), (0.36, 0.04), (0.12, 0.1), (0.02, 0.3), (-0.3, 0.32)], depth=0.2, plane="XY")
    # o tênis que quer voar, preso pelo cadarço como um balão, mais para fora que a mão (para não tapar a cara)
    tool = held(who, -1)
    m.tube("HandLCadarco", mint, [tool @ Vector(p) for p in ((-0.06, -0.62, 0.05), (0.0, 0.0, 0.0), (-0.12, 0.5, 0.0), (-0.46, 1.06, 0.0))], [0.06, 0.07, 0.07, 0.07], segments=4, cap_rings=1)
    k = Kit(m, tool @ lp.place((-0.52, 1.04, 0.0), (0, 180, -16), 0.128)).at((-1.2, 0, 0))
    tenis(k, dict(couro=coral, sola=cream, bico=cream, lingua=yellow, salto=yellow, dentro=coral, laco=cream), n=8, lacos=2, leve=True, nomes=dict(couro="HandLTenis", sola="HandLSola", bico="HandLSola", lingua="HandLOuro", salto="HandLOuro", dentro="HandLTenis", laco="HandLSola"))
    for s in (-1, 1):
        asinha(k.at((-1.8, 4.2, s * 1.35), (0, 0, 0), 3.4), "HandLSola", cream, s)
    fist(m, who, lp.rgb(*skin), 1, 1.66, 2)
    fist(m, who, lp.rgb(*skin), -1, 1.66, 2)
    # o laço que ele dá no ar, na frente do peito
    laco_gordo(Kit(m, lp.place((0, 3.05 * t, -1.4), (0, 180, 0), 0.8)), "RootLaco", mint)
    # os patins: a chapa e os dois rolos
    for s in (-1, 1):
        foot = "FootR" if s > 0 else "FootL"
        x, z = s * 0.39 * w, -0.12 * w
        m.box(foot + "Roda", violet, (0.36, 0.12, 0.96), (x, -0.03, z), bevel=0.04, segments=1)
        for d in (-0.34, 0.34):
            bun(m, foot + "Roda", violet, 0.62, 0.21, (x, 0.21 - PATIM, z + d), segments=8, soft=0)
    return who.settle(m)


PEOPLE = {"AtdFosseis": poeira, "AtdTenis": rolima}


def build(only=None):
    return [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
