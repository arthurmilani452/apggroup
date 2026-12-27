"""Os atendentes de duas das lojas novas (Config.ClerkLook.People), a OSSO DURO e a PÉ DE VENTO: o corpo é o do povo da rua (PedCorpo) e aqui está o que é só
de cada um, desenhado no tamanho final, como no AtendentesBalcao.py (leia o cabeçalho de lá: rótulos, momentos e contrapeso).

  AtdFosseis   Dra. Poeira: a arqueóloga coberta de pó. Só está limpo o lugar onde os óculos ficavam (eles agora moram no capacete); a trança amarrada com um
               osso, o lenço, o colete de bolsos, o pincelão e o ossinho que ela espana.
               Mania: espana o ossinho, o pó sobe no nariz, ela espirra (HeadPisca, HeadPiscaRisco, HeadEspirro) e some na nuvem (RootPo, que cresce
               em volta da cabeça)

Rodar: python3 avenida/art/blender/build_all.py AtendentesNovosB"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from AtendentesBalcao import TIGHT, UP, Atendente, eyes, held, shut  # noqa: E402
from Ladroes import MOUTH, Medida, hem  # noqa: E402
from LojasNovasKit import osso  # noqa: E402
from Pedestres import HEAD_Y, TORSO, face, fringe, lock, oval, patch, skull, smile, wrap  # noqa: E402
from Policiais import fist, near  # noqa: E402

# altura, largura e cabeça de cada um: as da ficha (Config.ClerkLook)
SIZES = {"Fosseis": (1.2, 1.12, 1.54)}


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
    fringe(m, "HeadCabelo", hair, (62, 92, 114), 40, 7, (50, 310), (0.02, 0.09, -0.02))
    path = ((0.6, -0.2, 0.12, 0.17), (0.75, -0.42, -0.03, 0.2), (0.8, -0.6, -0.18, 0.13), (0.77, -0.82, -0.35, 0.2), (0.7, -1.02, -0.46, 0.12), (0.64, -1.2, -0.52, 0.08), (0.57, -1.4, -0.56, 0.14), (0.57, -1.62, -0.52, 0.03))
    m.tube("HeadCabelo", hair, [Vector((x, HEAD_Y + y, z)) for x, y, z, _ in path], [r for *_, r in path], segments=5, cap_rings=1)
    m.add("HeadPo", powder, lp.shape_prism, lp.place((0.63, HEAD_Y - 1.21, -0.6), (0, -14, 12)), outline=osso(0.7, 0.07, 0.12, 1), depth=0.14)
    lock(m, "HeadCabelo", hair, [Vector((x, HEAD_Y + y, z)) for x, y, z in ((-0.64, 0.0, -0.2), (-0.79, -0.28, -0.18), (-0.76, -0.56, -0.28))], [0.12, 0.14, 0.03], 4)
    # o capacete de explorador, torto, com o pó acumulado e os óculos de escavação empurrados para cima
    hat = lp.place((0.0, HEAD_Y + 0.44, 0.06), (9, 0, -6))
    m.add("HeadChapeu", khaki, lp.shape_lathe, hat, profile=[(0.76, -0.04), (1.18, -0.27), (1.24, -0.2), (0.93, 0.08), (0.88, 0.4), (0.56, 0.76), (0, 0.9)], segments=11)
    m.add("HeadOculos", teal, lp.shape_lathe, hat, profile=[(0.95, 0.04), (0.985, 0.16), (0.9, 0.31)], segments=11)
    for x, y, z, r, h in ((-0.14, 0.8, -0.02, 0.42, 0.24), (0.9, -0.13, -0.5, 0.27, 0.16), (-0.94, -0.13, -0.36, 0.3, 0.17)):
        monte(m, "HeadPo", powder, hat @ lp.place((x, y, z), (0, 40 * x, -x * 24)), r, h)
    for s in (-1, 1):
        lens = hat @ lp.place((s * 0.34, 0.24, -0.97), (-76, s * 14, 0))
        m.add("HeadOculos", teal, lp.shape_lathe, lens, profile=[(0.32, -0.12), (0.34, 0.12), (0.23, 0.19)], segments=9)
        m.add("HeadLente", lp.rgb(136, 214, 214), lp.shape_lathe, lens, profile=[(0.25, 0.14), (0, 0.18)], segments=9)
    # a cara: pó por todo lado, menos na marca dos óculos
    for s in (-1, 1):
        patch(m, "HeadLimpo", lp.rgb(*clean), oval(s * 0.27, 0.04, 0.34, 0.385, 11), 0.05, rings=1, edge=-0.01)
    on = eyes(m, 0.27, 0.05, 0.215, 0.275, 0.2, (0.03, 0.01, 0.115, 0.15))
    shut(m, clean, on, 0.27, 0.05, 0.215, 0.275, TIGHT, 0.036)
    nose = face(0, -0.17)
    bola(m, "HeadLimpo", lp.rgb(*clean), (0, nose.y, nose.z - 0.06), 0.16, 7, 4)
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
    m.tube("HandRCabo", wood, [tool @ Vector((0, y, 0)) for y in (-0.5, 0.0, 0.5)], [0.12, 0.095, 0.12], segments=5, cap_rings=1)
    m.add("HandRVirola", teal, lp.shape_lathe, tool, profile=[(0.13, 0.42), (0.18, 0.5), (0.21, 0.74)], segments=8)
    m.add("HandRCerdas", powder, lp.shape_lathe, tool, profile=[(0.19, 0.7), (0.4, 1.2), (0.34, 1.42), (0, 1.52)], segments=8)
    small = held(who, -1)
    m.add("HandLOsso", bone, lp.shape_slab, small @ lp.place((0, 0.1, 0), (0, 90, 90)), outline=osso(1.9, 0.14, 0.24, 2), depth=0.3, bevel=0.08, segments=1)
    fist(m, who, lp.rgb(*glove), 1, 1.66, 2)
    fist(m, who, lp.rgb(*glove), -1, 1.66, 2)
    # a nuvem do espirro, parada no ar em volta da cabeça
    c = Vector((0, 4.95, -0.4))
    for k, (x, y, z, r) in enumerate(((-0.95, -0.1, -0.35, 1.02), (1.0, 0.0, -0.3, 1.0), (0.05, 0.75, -0.1, 1.05), (0.05, -0.55, -0.75, 0.98))):
        bola(m, "RootPo", lp.rgb(236, 204, 150), c + Vector((x, y, z)), r, 8, 5, 25 * k)
    return who.settle(m)


PEOPLE = {"AtdFosseis": poeira}


def build(only=None):
    return [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
