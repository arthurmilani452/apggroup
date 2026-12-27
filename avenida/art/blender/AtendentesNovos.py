"""Os atendentes de duas das lojas novas (Config.ClerkLook.People): o corpo é o do povo da rua (PedCorpo) e aqui está o que é só de cada um, desenhado no
tamanho final, como no AtendentesBalcao.py (leia o cabeçalho de lá: rótulos, momentos e contrapeso).

  AtdPetShop   Zeca Espuma: o moço da banheira, que toma mais banho que os cachorros. O capacete e a barba de espuma, o cabelo escorrido na testa, o pato de
               borracha mascarado morando na cabeça, o avental de borracha com a pata, as luvas cor-de-rosa e a escova de cabo comprido.
               Mania: se sacode igual cachorro molhado (HeadPisca, HeadPiscaRisco, HeadLingua e a RootGotas, que cresce em volta da cabeça) e espreme o pato
               (HeadBicoFom por cima do HeadBico: fom!)
  AtdSurf      Parafina: o surfista que dormiu na areia de óculos escuros. A marca branca dos óculos no rosto torrado (e os óculos na testa), o nariz de
               protetor, o cabelão queimado de sol até o ombro com uma estrela do mar que ninguém avisou, o colar de concha, a barra de parafina mordida
               na mão direita e o hang loose na esquerda.
               Mania: surfa no balcão de olho meio fechado (HeadPreguica), quase cai (RootRespingo, que cresce na frente dele) e ajeita o cabelo

Rodar: python3 avenida/art/blender/build_all.py AtendentesNovos"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from AtendentesBalcao import HAPPY, TIGHT, UP, Atendente, curls, eyes, held, shut  # noqa: E402, F401
from Ladroes import MOUTH, Medida, hem, sheet  # noqa: E402
from Pedestres import HEAD_Y, TORSO, Loft, add_open, face, fringe, lock, oval, patch, shell, skull, smile, wrap  # noqa: E402
from Policiais import fist, near  # noqa: E402

# altura, largura e cabeça de cada um: as da ficha (Config.ClerkLook)
SIZES = {"PetShop": (1.28, 1.16, 1.5), "Surf": (1.32, 1.12, 1.5)}


class Balcao(Medida):
    """O tamanho de cada um (a Medida dos ladrões, com a tabela daqui)."""

    def __init__(self, who):
        self.tall, self.wide, self.head = SIZES[who]


class Gente(Atendente):
    """O atendente de sempre, com a sombra lisa até 80 graus: a bolha de seis lados sai redonda."""

    def __init__(self, name):
        super().__init__(name)
        self.sharp = math.radians(80)


def bolha(m, label, color, pos, r, segments=6, rings=3, turn=0):
    """Uma bola de espuma lisa, um pouco achatada."""
    m.sphere(label, color, r, tuple(pos), (0, turn, 0), (1.0, 0.94, 1.0), segments=segments, rings=rings)


def punho(m, who, side, color):
    """O canhão da luva de borracha, dobrado no pulso."""
    wrist = who.at(0.97, 1.92, 0)
    path = [(Vector((side * wrist.x + 0.24 * math.sin(a), wrist.y + 0.02, 0.24 * math.cos(a))), Vector((math.sin(a), 0, math.cos(a))), UP) for a in (2 * math.pi * k / 7 for k in range(7))]
    hem(m, ("HandR" if side > 0 else "HandL") + "Luva", color, path, [(-0.05, -0.2), (0.13, 0.1), (-0.02, 0.24)])


def aim(way):
    """A matriz que deita o eixo Y na direção `way`."""
    return UP.rotation_difference(Vector(way).normalized()).to_matrix().to_4x4()


def strip(m, label, color, rows, middle):
    """Uma tira entre duas linhas de pontos, virada para longe de `middle`."""
    add_open(m, label, color, lambda bm: sheet(bm, rows), middle=tuple(middle))


def dot(m, label, color, where, center, turn, down, r, size, n=7):
    """Uma pinta redonda numa bola de raio r no quadro `where`: turn e down em graus a partir da frente (-Z)."""
    c, a, e = Vector(center), math.radians(turn), math.radians(down)
    out = Vector((math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)))
    side = out.cross(UP).normalized()
    up = side.cross(out)
    pts = [where @ (c + out * r + (side * math.cos(t) + up * math.sin(t)) * size) for t in (2 * math.pi * k / n for k in range(n))]

    def shape(bm):
        bm.faces.new([bm.verts.new(p) for p in pts])
    add_open(m, label, color, shape, middle=tuple(where @ c))


# ---------------------------------------------------------------------------
# Zeca Espuma
# ---------------------------------------------------------------------------

def zeca():
    m, who = Gente("AtdPetShop"), Balcao("PetShop")
    skin, hair, foam = (226, 158, 112), lp.rgb(58, 42, 46), lp.rgb(236, 248, 255)
    yellow, orange, pink, brown, wood = lp.rgb(255, 208, 60), lp.rgb(255, 138, 44), lp.rgb(252, 122, 156), lp.rgb(112, 72, 48), lp.rgb(198, 128, 70)
    blush, white = lp.rgb(240, 128, 104), lp.rgb(255, 254, 248)
    # o cabelo encharcado: a volta da cabeça e as mechas coladas na testa
    fringe(m, "HeadCabelo", hair, (52, 62, 92, 106, 112), 34, 8, (50, 310), (0.02, 0.07, -0.02))
    for x, y, bend, r in ((-0.52, 0.2, -0.05, 0.11), (0.55, 0.16, 0.05, 0.1)):
        lock(m, "HeadCabelo", hair, [face(x * 0.8, 0.7, 0.02), face(x, (0.7 + y) / 2, 0.05), face(x + bend, y, 0.03)], [r, r * 0.9, r * 0.3], 4)
    # a espuma: o capacete, as bolhas da beirada, a barba e o pingo no nariz
    curls(m, "HeadEspuma", foam, (0.0, HEAD_Y + 0.56, 0.1), 0.72, segments=9, rings=5, bump=0.06)
    for k, (x, y, z, r) in enumerate(((-0.6, 0.46, -0.24, 0.3), (0.62, 0.42, -0.18, 0.31), (-0.04, 0.72, -0.5, 0.27))):
        bolha(m, "HeadEspuma", foam, (x, HEAD_Y + y, z), r, turn=k * 50)
    for k, (x, y, r) in enumerate(((-0.57, -0.34, 0.19), (-0.35, -0.61, 0.24), (0.0, -0.73, 0.29), (0.35, -0.61, 0.24), (0.57, -0.34, 0.19))):
        p = face(x, y)
        bolha(m, "HeadEspuma", foam, (p.x, p.y, p.z - 0.02), r, 6 if k != 2 else 7, 3, k * 31)
    # o pato de borracha, dono do lugar: de máscara, virado um tiquinho
    duck = lp.place((0.03, HEAD_Y + 1.1, 0.06), (6, -14, 5))
    m.add("HeadPato", yellow, lp.shape_sphere, duck @ lp.place((0, 0.27, 0.06), (0, 0, 0), (0.44, 0.32, 0.54)), radius=1.0, segments=8, rings=4)
    m.add("HeadPato", yellow, lp.shape_lathe, duck @ lp.place((0, 0.4, 0.5), (48, 0, 0)), profile=[(0.18, 0.0), (0.0, 0.32)], segments=4)
    m.add("HeadPato", yellow, lp.shape_sphere, duck @ lp.place((0, 0.74, -0.2), (0, 0, 0), (0.32, 0.31, 0.31)), radius=1.0, segments=8, rings=4)
    for s in (-1, 1):  # a máscara e os olhos do pato (a cor é a do cabelo: ficam ali o tempo todo)
        turn = [math.radians(a) for a in (4, 32, 58, 84)]
        ring = [[duck @ Vector((s * 0.34 * math.sin(a), 0.78 + d * (0.08 if i else 0.05), -0.2 - 0.33 * math.cos(a))) for i, a in enumerate(turn)] for d in (-1, 1)]
        strip(m, "HeadCabelo", hair, ring, duck @ Vector((0, 0.78, -0.2)))
        dot(m, "HeadOlho", white, duck, (0, 0.78, -0.2), s * 27, 0, 0.37, 0.09, 7)
        dot(m, "HeadCabelo", hair, duck, (0, 0.78, -0.2), s * 24, -2, 0.385, 0.045, 5)
    m.add("HeadBico", orange, lp.shape_sphere, duck @ lp.place((0, 0.66, -0.53), (6, 0, 0), (0.17, 0.055, 0.17)), radius=1.0, segments=6, rings=2)
    for y, tilt in ((0.76, -26), (0.57, 30)):  # o grito: o bico escancarado, por cima do outro
        m.add("HeadBicoFom", near(orange, 3), lp.shape_sphere, duck @ lp.place((0, y, -0.56), (tilt, 0, 0), (0.23, 0.07, 0.25)), radius=1.0, segments=6, rings=2)
    # a cara: contente da vida, de bochecha corada; os olhos apertados e a língua são de quando ele se sacode
    on = eyes(m, 0.27, 0.05, 0.205, 0.25, 0.2, (0.04, -0.02, 0.105, 0.135))
    shut(m, skin, on, 0.27, 0.05, 0.205, 0.25, TIGHT)
    nose = face(0, -0.13)
    m.sphere("HeadNariz", blush, 0.17, (0, nose.y, nose.z - 0.08), scale=(1.1, 0.92, 1.0), segments=7, rings=4)
    m.sphere("HeadEspuma", foam, 0.09, (0.05, nose.y + 0.1, nose.z - 0.2), segments=5, rings=2)
    for s in (-1, 1):
        patch(m, "HeadNariz", blush, oval(s * 0.5, -0.17, 0.12, 0.08, 6), 0.03, rings=1, edge=-0.005)
        lock(m, "HeadCabelo", hair, [face(s * 0.12, 0.42, 0.07), face(s * 0.28, 0.52, 0.09), face(s * 0.44, 0.42, 0.06)], [0.035, 0.065, 0.03], 4)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.37, 0.24, 0.05, 0.14, 6), 0.05, rings=1, edge=0.014)
    for x0, x1 in ((-0.18, -0.02), (0.06, 0.18)):  # os dentes da frente, com a janela no meio
        patch(m, "HeadOlho", white, [(x0, -0.395), (x1, -0.395), (x1, -0.325), (x0, -0.32)], 0.075, rings=1, edge=0.05)
    tongue = [face(0.04, -0.42, -0.02), face(0.1, -0.46, 0.18), face(0.26, -0.5, 0.26), face(0.4, -0.62, 0.22)]
    m.tube("HeadLingua", lp.rgb(244, 84, 110), tongue, [0.1, 0.13, 0.13, 0.1], segments=4, cap_rings=1)
    # o avental de borracha: o peito, as alças, a pata marrom e a saia
    t, body = who.tall, who.loft(TORSO)
    wrap(m, "TorsoAvental", yellow, body, lambda v: (-92 + 50 * max(0.0, v - 0.45) / 0.55, 92 - 50 * max(0.0, v - 0.45) / 0.55), [y * t for y in (2.14, 2.6, 3.0, 3.24)], 0.09, cols=7, tuck=-0.13)
    for s in (-1, 1):
        m.sweep("TorsoAvental", yellow, [body.point(s * 36, 3.22 * t, 0.05), Vector((s * 0.5 * who.wide, 3.42 * t, -0.16)), Vector((s * 0.4 * who.wide, 3.47 * t, 0.24))], 0.08, segments=3)
    patch(m, "TorsoPata", brown, oval(0, 2.66 * t, 0.27, 0.22, 8, square=2.4), 0.13, where=body.face, rings=1, edge=0.075)
    for dx, dy in ((-0.31, 0.24), (-0.11, 0.38), (0.11, 0.38), (0.31, 0.24)):
        patch(m, "TorsoPata", brown, oval(dx, 2.66 * t + dy, 0.09, 0.13, 6, dx * -40), 0.13, where=body.face, rings=1, edge=0.075)
    for x, y, z, r in ((-0.84, 3.3, -0.04, 0.29), (0.9, 3.24, 0.02, 0.23)):
        bolha(m, "TorsoEspuma", foam, who.at(x, y, z), r)
    skirt = Loft([(1.34 * t, 0.9, 0.82), (1.9 * t, 0.84, 0.68), (2.22 * t, 0.78, 0.6)], 2.3)
    wrap(m, "HipAvental", yellow, skirt, (-88, 88), (1.36 * t, 2.2 * t), 0.02, cols=5, tuck=-0.1)
    # a escova de banho e as luvas
    tool = held(who, 1)
    m.tube("HandREscova", wood, [tool @ Vector((0, y, z)) for y, z in ((-0.46, 0.0), (0.1, 0.0), (0.72, -0.04))], [0.12, 0.095, 0.11], segments=5, cap_rings=1)
    m.add("HandREscova", wood, lp.shape_lathe, tool @ lp.place((0, 1.16, -0.06), (-90, 0, 0), (0.37, 1.0, 0.55)), profile=[(0.0, 0.1), (0.86, 0.08), (1.0, -0.1)], segments=9)
    m.add("HandREspuma", foam, lp.shape_sphere, tool @ lp.place((0, 1.16, -0.24), (0, 0, 0), (0.31, 0.48, 0.24)), radius=1.0, segments=8, rings=3)
    bolha(m, "HandREspuma", foam, tool @ Vector((0.06, 1.36, -0.42)), 0.25)
    for s in (-1, 1):
        punho(m, who, s, pink)
        fist(m, who, pink, s, 1.66, 2)
    # os pingos que voam quando ele se sacode: uma coroa em volta da cabeça, que cresce do meio dela
    mid = Vector((0.0, 3.4 * t + (HEAD_Y - 3.4) * who.head, 0.0))
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        out = Vector((math.sin(a), (0.55, -0.35)[k % 2], math.cos(a)))
        m.add("RootGotas", lp.rgb(150, 222, 246), lp.shape_lathe, lp.place(tuple(mid + out * (1.75 + 0.3 * (k % 3 == 0)))) @ aim(out), profile=[(0, -0.26), (0.12, 0.07), (0, 0.19)], segments=3)
    return who.settle(m)


# ---------------------------------------------------------------------------
# Parafina
# ---------------------------------------------------------------------------

def parafina():
    m, who = Gente("AtdSurf"), Balcao("Surf")
    skin, pale = (204, 114, 74), lp.rgb(252, 204, 166)
    blond, bleach, zinc, ink = lp.rgb(236, 184, 84), lp.rgb(255, 228, 156), lp.rgb(240, 248, 255), lp.rgb(40, 36, 52)
    coral, pink, white = lp.rgb(255, 108, 80), lp.rgb(255, 146, 178), lp.rgb(255, 254, 248)

    def at(x, y, z):
        return Vector((x, HEAD_Y + y, z))
    # o cabelão: a casca, as mechas que descem até o ombro (uma cor sim, outra não) e a franja jogada para o lado
    shell(m, "HeadCabelo", blond, (36, 58, 98, 120, 126), (0.07, 0.1, 0.12, 0.14, 0.14), segments=10, rows=2, top=0.1)
    mechas = [(40, 36, (0.88, 0.1, -0.46), (1.02, -0.52, -0.54), (0.8, -1.12, -0.64), (0.15, 0.25, 0.24, 0.04), 0),
              (84, 34, (1.02, 0.05, 0.04), (1.22, -0.76, 0.04), (1.02, -1.5, -0.1), (0.2, 0.33, 0.32, 0.05), 1),
              (130, 36, (0.74, -0.1, 0.72), (0.88, -0.98, 0.78), (0.66, -1.64, 0.66), (0.22, 0.36, 0.34, 0.06), 0)]
    for s in (-1, 1):
        for turn, down, a, b, c, radii, tone in mechas:
            pts = [skull(s * turn, down, 0.06)] + [at(s * x, y, z) for x, y, z in (a, b, c)]
            lock(m, *(("HeadMecha", bleach) if tone else ("HeadCabelo", blond)), pts, radii, 5)
    lock(m, "HeadMecha", bleach, [skull(180, 36, 0.06), at(0, -0.2, 0.92), at(0.05, -1.16, 0.95), at(-0.06, -1.84, 0.8)], (0.24, 0.38, 0.36, 0.06), 5)
    lock(m, "HeadMecha", bleach, [skull(34, 16, 0.06), skull(4, 30, 0.17), skull(-34, 42, 0.18), skull(-60, 60, 0.12)], (0.12, 0.2, 0.2, 0.04), 5)
    lock(m, "HeadCabelo", blond, [skull(20, 20, 0.05), skull(42, 40, 0.15), skull(62, 62, 0.12)], (0.1, 0.18, 0.04), 4)
    # a estrela do mar presa no cabelo
    star = at(0.84, 0.42, -0.36)
    out = Vector((0.8, 0.35, -0.6))
    turn = lp.place(tuple(star)) @ aim(out)
    pts = [turn @ Vector(((0.27 if k % 2 == 0 else 0.11) * math.sin(math.pi * k / 5), 0.0, (0.27 if k % 2 == 0 else 0.11) * math.cos(math.pi * k / 5))) for k in range(10)]
    tip = turn @ Vector((0, 0.13, 0))

    def star_shape(bm):
        vs, top = [bm.verts.new(p) for p in pts], bm.verts.new(tip)
        for k in range(10):
            bm.faces.new((vs[k], vs[(k + 1) % 10], top))
    add_open(m, "HeadEstrela", coral, star_shape, middle=tuple(star - out * 0.3))
    # os óculos escuros, empurrados para o alto da cabeça
    for s in (-1, 1):
        spot = skull(s * 21, 27, 0.26)
        lens = lp.place(tuple(spot)) @ aim((s * 0.24, 0.72, -0.8)) @ lp.place((0, 0, 0), (0, 0, 0), (1.12, 1, 0.9))
        m.add("HeadOculos", ink, lp.shape_lathe, lens, profile=[(0.0, -0.05), (0.25, -0.04), (0.27, 0.03), (0.2, 0.07), (0.0, 0.08)], segments=9)
        m.tube("HeadOculos", ink, [skull(s * 38, 32, 0.24), skull(s * 84, 50, 0.3)], [0.045, 0.045], segments=3, cap_rings=1)
    m.tube("HeadOculos", ink, [skull(-8, 27, 0.27), skull(8, 27, 0.27)], [0.05, 0.05], segments=4, cap_rings=1)
    # a marca dos óculos, os olhos de quem acabou de acordar e o protetor no nariz
    for s in (-1, 1):
        patch(m, "HeadMarca", pale, oval(s * 0.31, 0.04, 0.29, 0.27, 10, square=2.7), 0.022, rings=1, edge=-0.004)
        patch(m, "HeadMarca", pale, [(s * 0.54, 0.05), (s * 0.71, 0.09), (s * 0.71, 0.17), (s * 0.54, 0.15)][::s], 0.022, rings=1, edge=0.0)
    patch(m, "HeadMarca", pale, [(-0.09, 0.04), (0.09, 0.04), (0.09, 0.15), (-0.09, 0.15)], 0.022, rings=1, edge=0.0)
    on = eyes(m, 0.28, 0.03, 0.19, 0.215, 0.18, (0.03, 0.0, 0.1, 0.125))
    shut(m, pale, on, 0.28, 0.03, 0.19, 0.215, HAPPY)
    for s in (-1, 1):  # a pálpebra pesada (some no susto)
        lid = [(s * 0.28 + 0.21 * math.cos(a), 0.05 + 0.23 * math.sin(a)) for a in (math.pi * k / 6 for k in range(7))] + [(s * 0.28 + u, 0.04) for u in (-0.11, 0.0, 0.11)]
        patch(m, "HeadPreguica", near(pale, 5), lid, 0.07, where=on[s], rings=2, edge=0.045, middle=tuple(on[s](s * 0.28, 0.05, -0.3)))
        lock(m, "HeadCabelo", blond, [face(s * 0.12, 0.36, 0.05), face(s * 0.3, 0.42, 0.07), face(s * 0.5, 0.33, 0.04)], [0.03, 0.055, 0.025], 3)
        patch(m, "HeadProtetor", zinc, oval(s * 0.4, -0.2, 0.17, 0.07, 7, s * 10), 0.035, rings=1, edge=0.0)
    nose = face(0, -0.13)
    m.sphere("HeadProtetor", zinc, 0.17, (0, nose.y, nose.z - 0.07), scale=(1.12, 0.92, 1.0), segments=7, rings=4)
    patch(m, "HeadBoca", MOUTH, smile(0, -0.38, 0.27, 0.06, 0.15, 6), 0.05, rings=1, edge=0.014)
    patch(m, "HeadOlho", white, [(-0.21, -0.4), (0.21, -0.4), (0.24, -0.33), (-0.24, -0.33)], 0.075, rings=1, edge=0.05)
    lock(m, "HeadCabelo", blond, [face(0, -0.62, 0.02), face(0.01, -0.74, 0.07), at(0.04, -0.9, -0.62)], [0.1, 0.12, 0.04], 4)  # o cavanhaque
    # o colar de concha, com o dente de tubarão, e a camiseta de hibisco
    body = who.loft(TORSO)
    for turn in (-72, -48, -24, 24, 48, 72):
        p = body.point(turn, 3.36 * who.tall, 0.04)
        m.sphere("TorsoColar", zinc, 0.085, (p.x, p.y - 0.12 * math.cos(math.radians(turn)), p.z), segments=5, rings=2)
    p = body.face(0, 3.14 * who.tall, 0.06)
    m.lathe("TorsoColar", zinc, [(0.0, -0.17), (0.1, 0.1), (0.0, 0.14)], (p.x, p.y, p.z), segments=4)
    for x, y, r, spin in ((-0.4, 2.98, 0.27, 10), (0.36, 2.66, 0.3, 40), (-0.3, 2.34, 0.22, 25), (0.5, 3.2, 0.16, 0)):
        petals = [(x * who.wide + r * f * math.cos(a), y * who.tall + r * f * math.sin(a)) for a, f in ((math.radians(spin + 24 * k), (0.42, 1.0, 1.0)[k % 3]) for k in range(15))]
        patch(m, "TorsoFlor", lp.rgb(255, 214, 92), petals, 0.075, where=body.face, rings=1, edge=0.055)
        patch(m, "TorsoMiolo", coral, oval(x * who.wide, y * who.tall, r * 0.24, r * 0.24, 5), 0.1, where=body.face, rings=1, edge=0.08)
    # a barra de parafina, com a dentada e o papel, e o hang loose
    tool = held(who, 1)
    bite = [(-0.28, 0.1), (0.28, 0.1), (0.28, 0.74), (0.15, 0.74), (0.13, 0.92), (-0.02, 0.92), (-0.05, 1.1), (-0.28, 1.14)]
    m.add("HandRParafina", pink, lp.shape_slab, tool, outline=bite, depth=0.4, bevel=0.05, segments=1)
    m.add("HandRPapel", lp.rgb(96, 204, 206), lp.shape_box, tool @ lp.place((0, 0.34, 0)), size=(0.47, 0.48, 0.63))
    fist(m, who, lp.rgb(*skin), 1, 1.66, 2)
    fist(m, who, lp.rgb(*skin), -1, 1.66, 2)
    hand = who.at(-0.99, 1.66, 0)
    for z, tip in ((-1, (0.02, -0.2, -0.56)), (1, (-0.02, -0.26, 0.52))):  # o dedão e o mindinho
        m.tube("HandLDedos", lp.rgb(*skin), [hand + Vector((0, -0.04, z * 0.14)), hand + Vector(tip)], [0.1, 0.07], segments=5, cap_rings=1)
    # o respingo do quase tombo: uma coroa de pingos na frente dele, que cresce do balcão
    mid = Vector((0.0, 3.5, -1.1))
    for k in range(8):
        a = math.radians(-84 + 24 * k)
        way = Vector((math.sin(a), (0.8, 0.4)[k % 2], -0.5 * math.cos(a)))
        drop = [(0, -0.34), (0.14, 0.03), (0, 0.19)] if k % 2 else [(0, -0.26), (0.11, 0.02), (0, 0.15)]
        m.add("RootRespingo", lp.rgb(150, 222, 246), lp.shape_lathe, lp.place(tuple(mid + way * (1.2 + 0.3 * (k % 2)))) @ aim(way), profile=drop, segments=5)
    return who.settle(m)


PEOPLE = {"AtdPetShop": zeca, "AtdSurf": parafina}


def build(only=None):
    return [person() for name, person in PEOPLE.items() if not only or name in only]


if __name__ == "__main__":
    lp.run(build)
