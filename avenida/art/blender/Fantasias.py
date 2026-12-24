"""As fantasias da loja de Robux (Config.Store.Items, Type "Outfit"): o Shared/Costume solda cada peça num membro do R15 da pessoa, por cima
do boneco dela. As costas ficam livres, porque ali vai o malote.

  VOVÓ DO CRIME        VovoCabelo (coque com duas agulhas de tricô, bobes e óculos de corrente), VovoXale (crochê com colar de pérola),
                       VovoSaia (florida, o avental com a colher de pau no bolso) e VovoPantufa (coelho)
  NINJA DA LAJE        NinjaCamiseta (a camiseta amarrada na cabeça: a gola faz a máscara), NinjaCinto (corda de varal com pregador e a
                       vassoura na cintura) e NinjaChinelo
  VIRA-LATA CARAMELO   CarameloCapuz (uma orelha em pé, a outra caída, a língua de fora), CarameloColeira (com o osso e a barriga clara),
                       CarameloRabo e CarameloPata (mãos e pés)

Cada peça é desenhada no frame do membro, no tamanho de um R15 padrão (o centro do membro na origem, a frente para -Z e a direita do boneco para
+X), e a Pivot fica no centro do membro: o "attach" do models.json grava o membro e o tamanho dele, e o Costume escala pelo membro de verdade.

Rodar: python3 avenida/art/blender/build_all.py Fantasias"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from Fardas import cylinder_patch, shape_plate  # noqa: E402

SHARP = lp.ORGANIC_ANGLE
TRIS = 1600  # o teto de cada peça: aparecem de perto, e no máximo uma fantasia por pessoa

HEAD, TORSO, WAIST = (1.2, 1.2, 1.2), (2.0, 1.6, 1.0), (2.0, 0.4, 1.0)
HAND, FOOT = (1.0, 0.3, 1.0), (1.0, 0.3, 1.0)

# vovó
LILAC, LILAC_DARK = lp.rgb(214, 206, 232), lp.rgb(182, 170, 212)
PINK, HOT = lp.rgb(255, 140, 186), lp.rgb(240, 74, 140)
MINT, GOLD, PEARL = lp.rgb(92, 214, 178), lp.rgb(255, 200, 61), lp.rgb(255, 250, 240)
WINE, CREAM = lp.rgb(190, 56, 104), lp.rgb(255, 240, 214)
WOOD, WOOD_DARK = lp.rgb(214, 152, 88), lp.rgb(150, 94, 50)
INK = lp.rgb(28, 26, 36)
# ninja
YELLOW, GREEN = lp.rgb(255, 214, 40), lp.rgb(26, 150, 84)
ROPE, RED, BLUE, WHITE = lp.rgb(234, 216, 178), lp.rgb(232, 58, 58), lp.rgb(46, 122, 236), lp.rgb(248, 248, 250)
STRAW = lp.rgb(236, 180, 84)
# caramelo
FUR, FUR_DARK, BELLY = lp.rgb(226, 150, 70), lp.rgb(178, 102, 42), lp.rgb(255, 226, 178)
TONGUE = lp.rgb(255, 116, 134)

FRONT = (0.75, 0.5, -1.35)
BACK = (0.9, 0.55, 1.3)


def model(name, view=FRONT):
    return lp.Model(name, limit=TRIS, view=view, sharp=SHARP)


def finish(m, part, size):
    m.attach(part, (0, 0, 0), size)
    m.pivot()
    return m


def ring(radius, y, a0, a1, steps, squash=1.0, cz=0.0):
    """Pontos de um arco deitado em volta do eixo Y (0 grau é a frente, positivo para +X)."""
    out = []
    for k in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * k / steps)
        out.append((radius * math.sin(a), y, cz - radius * squash * math.cos(a)))
    return out


# ---------------------------------------------------------------------------
# VOVÓ DO CRIME
# ---------------------------------------------------------------------------

def vovo_cabelo():
    m = model("VovoCabelo")
    # o cabelo: a touca lilás atrás e em cima, e os cachos em volta do rosto
    m.sphere("Cabelo", LILAC, 0.74, pos=(0, 0.16, 0.16), scale=(1.0, 0.98, 0.92), segments=12, rings=7)
    for a, y, r in ((-84, 0.02, 0.2), (-66, 0.26, 0.21), (-44, 0.47, 0.2), (44, 0.47, 0.2), (66, 0.26, 0.21), (84, 0.02, 0.2)):
        s = math.radians(a)
        m.sphere("Cabelo", LILAC, r, pos=(0.62 * math.sin(s), y, -0.6 * math.cos(s)), segments=7, rings=5)
    # três bobes na franja
    for x, y, z, color in ((-0.27, 0.62, -0.42, HOT), (0.0, 0.68, -0.46, MINT), (0.27, 0.62, -0.42, HOT)):
        m.capsule("Bobe", color, 0.12, 0.15, pos=(x, y, z), rot=(0, 0, 90), segments=8, rings=2)
    # o coque e as agulhas de tricô
    m.sphere("Coque", LILAC, 0.38, pos=(0, 0.96, 0.34), scale=(1.05, 0.9, 1.0), segments=10, rings=6)
    m.torus("Coque", LILAC_DARK, 0.27, 0.075, pos=(0, 0.74, 0.29), rot=(14, 0, 0), segments=10, tube_segments=5)
    for s in (-1, 1):
        m.capsule("Agulha", WOOD, 1.25, 0.035, pos=(0, 1.0, 0.34), rot=(0, 18 * s, 62 * s), segments=6, rings=1)
        a = math.radians(62)
        m.sphere("Agulha", HOT, 0.09, pos=(-0.66 * math.sin(a) * s, 1.0 + 0.66 * math.cos(a), 0.34 + 0.2 * 1), segments=8, rings=6)
    # os óculos redondos, na ponta do nariz, com a correntinha
    for s in (-1, 1):
        loop = [(s * 0.27 + 0.235 * math.cos(2 * math.pi * k / 12), 0.06 + 0.235 * math.sin(2 * math.pi * k / 12), -0.68) for k in range(12)]
        m.loop("Oculos", GOLD, loop, 0.038, normal=(0, 0, 1), segments=5, material="Metal")
        m.tube("Oculos", GOLD, [(s * 0.5, 0.1, -0.66), (s * 0.66, 0.1, -0.2), (s * 0.66, 0.02, 0.16)], 0.03, segments=6, cap_rings=1, material="Metal")
        chain = [(s * 0.52, 0.02, -0.64), (s * 0.7, -0.34, -0.42), (s * 0.68, -0.5, 0.0), (s * 0.4, -0.52, 0.42)]
        m.tube("Corrente", PEARL, chain, 0.028, segments=5, cap_rings=1)
    m.tube("Oculos", GOLD, [(-0.07, 0.1, -0.69), (0, 0.13, -0.7), (0.07, 0.1, -0.69)], 0.032, segments=6, cap_rings=1, material="Metal")
    return finish(m, "Head", HEAD)


def vovo_xale():
    m = model("VovoXale")
    # o xale: a volta nos ombros e o bico na frente; nas costas fica baixinho (o malote)
    shell = [(0.5, 0.96), (0.74, 0.86), (1.04, 0.66), (1.17, 0.4), (1.2, 0.14), (1.16, 0.06), (0.98, 0.04)]
    m.lathe("Xale", WINE, list(reversed(shell)), scale=(1.0, 1.0, 0.58), segments=16)
    tip = lp.rounded_outline([(-0.96, 0.34), (0.96, 0.34), (0.12, -0.62), (-0.12, -0.62)], [0.12, 0.12, 0.1, 0.1], steps=2)
    m.slab("Xale", WINE, tip, 0.12, pos=(0, 0, -0.58), plane="XY", bevel=0.045, segments=1)
    # os bicos de crochê na barra
    for k in range(-3, 4):
        if k == 0:
            m.sphere("Bico", PINK, 0.12, pos=(0, -0.62, -0.6), scale=(1, 1, 0.7), segments=7, rings=4)
        else:
            u = abs(k) / 4
            s = 1 if k > 0 else -1
            m.sphere("Bico", PINK, 0.115, pos=(s * (0.2 + 0.86 * u), -0.5 + 0.78 * u, -0.6), scale=(1, 1, 0.7), segments=7, rings=4)
    # o colar de pérolas e o broche
    for a in range(-75, 76, 25):
        s = math.radians(a)
        m.sphere("Perola", PEARL, 0.092, pos=(0.66 * math.sin(s), 0.62 + 0.26 * (1 - math.cos(s)), -0.3 - 0.38 * math.cos(s)), segments=7, rings=5)
    m.sphere("Broche", GOLD, 0.13, pos=(0, 0.2, -0.67), scale=(1, 1, 0.5), segments=10, rings=5, material="Metal")
    return finish(m, "UpperTorso", TORSO)


def vovo_saia():
    m = model("VovoSaia")
    skirt = [(1.36, -1.22), (1.42, -1.16), (1.36, -0.96), (1.22, -0.5), (1.1, -0.05), (1.04, 0.2), (0.98, 0.24)]
    m.lathe("Saia", MINT, skirt, scale=(1.0, 1.0, 0.74), segments=18)
    m.lathe("Barra", PEARL, [(1.38, -1.3), (1.47, -1.26), (1.47, -1.16), (1.4, -1.12)], scale=(1.0, 1.0, 0.74), segments=18)
    # as flores
    for a, y in ((-150, -0.5), (-118, -0.92), (-86, -0.4), (-62, -0.86), (62, -0.86), (86, -0.4), (118, -0.92), (150, -0.5), (180, -0.86)):
        s = math.radians(a)
        r = 1.1 + (-0.05 - y) * 0.27
        x, z = r * math.sin(s), -r * 0.74 * math.cos(s)
        turn = (0, -a, 0)
        m.sphere("Flor", HOT, 0.15, pos=(x, y, z), rot=turn, scale=(1, 1, 0.45), segments=6, rings=4)
        m.sphere("Miolo", GOLD, 0.06, pos=(x * 1.045, y, z * 1.045), segments=5, rings=3)
    # o avental de babado, o bolso e a colher de pau
    apron = cylinder_patch(1.12, -40, 40, -1.06, 0.2)

    def front(u, v):
        x, y, z = apron(u, v)
        flare = 1.0 + 0.24 * (1 - v)
        return (x * flare, y, z * flare * 0.74 - 0.05)

    m.add("Avental", CREAM, shape_plate, None, surface=front, nu=6, nv=3, thickness=0.06, widths=lambda v: 0.9 if v == 0.0 else 1.0, rim=2)
    m.box("Bolso", PINK, (0.56, 0.4, 0.1), pos=(0.16, -0.5, -0.99), rot=(-13, 0, 0), bevel=0.05, segments=2)
    m.capsule("Colher", WOOD, 0.62, 0.05, pos=(0.2, -0.1, -0.99), rot=(-13, 0, -12), segments=8, rings=2)
    m.sphere("Colher", WOOD, 0.15, pos=(0.27, 0.27, -0.9), rot=(-13, 0, -12), scale=(0.85, 1.15, 0.5), segments=10, rings=6)
    m.lathe("Cinto", PINK, [(1.02, 0.06), (1.09, 0.09), (1.09, 0.2), (1.02, 0.23)], scale=(1.0, 1.0, 0.75), segments=18)
    return finish(m, "LowerTorso", WAIST)


def vovo_pantufa():
    m = model("VovoPantufa", view=(1.0, 0.8, -1.2))
    m.sphere("Pantufa", PINK, 0.64, pos=(0, 0.0, -0.12), scale=(0.98, 0.52, 1.22), segments=12, rings=6)
    m.sphere("Sola", PEARL, 0.64, pos=(0, -0.13, -0.12), scale=(1.0, 0.2, 1.24), segments=12, rings=4)
    m.torus("Pelo", PEARL, 0.46, 0.13, pos=(0, 0.22, 0.12), segments=12, tube_segments=5)
    for s in (-1, 1):
        m.capsule("Orelha", PINK, 0.34, 0.1, pos=(s * 0.2, 0.42, -0.46), rot=(28, 0, s * -16), segments=8, rings=3)
        m.capsule("Orelha", HOT, 0.26, 0.055, pos=(s * 0.21, 0.44, -0.54), rot=(28, 0, s * -16), segments=6, rings=2)
        m.sphere("Olho", INK, 0.06, pos=(s * 0.19, 0.14, -0.77), segments=8, rings=5)
    m.sphere("Focinho", HOT, 0.075, pos=(0, 0.04, -0.89), segments=8, rings=5)
    return finish(m, "RightFoot", FOOT)


# ---------------------------------------------------------------------------
# NINJA DA LAJE
# ---------------------------------------------------------------------------

def ninja_camiseta():
    m = model("NinjaCamiseta")
    # a camiseta: em cima, embaixo e atrás; a gola verde faz o buraco dos olhos
    m.lathe("Camiseta", YELLOW, [(0.6, 0.27), (0.695, 0.31), (0.71, 0.45), (0.66, 0.6), (0.52, 0.72), (0.28, 0.79), (0.0, 0.81)], segments=14)
    m.lathe("Camiseta", YELLOW, [(0.34, -0.7), (0.52, -0.67), (0.66, -0.52), (0.71, -0.3), (0.7, -0.12), (0.6, -0.09)], segments=14)
    m.add("Camiseta", YELLOW, shape_plate, None, surface=cylinder_patch(0.7, 62, 298, -0.16, 0.36), nu=9, nv=1, thickness=0.09, rim=1)
    hole = []
    for k in range(16):
        a = 2 * math.pi * k / 16
        c, s = math.cos(a), math.sin(a)
        x = 0.6 * abs(c) ** 0.7 * (1 if c > 0 else -1)
        y = 0.1 + 0.25 * abs(s) ** 0.8 * (1 if s > 0 else -1)
        hole.append((x, y, -math.sqrt(max(0.0, 0.73 ** 2 - x * x))))
    m.loop("Gola", GREEN, hole, 0.06, depth_radius=0.06, normal=(0, 0, 1), segments=6)
    # as dobras do pano e a etiqueta para fora
    for y, lean in ((0.52, 7), (-0.42, -6)):
        pts = [(x, yy + 0.03 * math.sin(x * 5 + lean), z) for x, yy, z in ring(0.715, y, -58, 58, 8)]
        m.tube("Camiseta", YELLOW, pts, 0.045, segments=5, cap_rings=1)
    # o nó e as duas mangas, para trás e para cima do malote
    m.sphere("No", YELLOW, 0.21, pos=(0, 0.24, 0.8), scale=(1.1, 0.95, 0.9), segments=9, rings=6)
    for s in (-1, 1):
        turn = (0, s * 14, s * -72)
        m.lathe("Manga", YELLOW, [(0.07, -0.36), (0.13, -0.3), (0.2, 0.0), (0.27, 0.24), (0.24, 0.27)], pos=(s * 0.42, 0.33, 0.88), rot=turn, segments=12)
        m.lathe("Punho", GREEN, [(0.26, 0.17), (0.31, 0.2), (0.32, 0.3), (0.28, 0.35), (0.2, 0.33), (0.0, 0.22)], pos=(s * 0.42, 0.33, 0.88), rot=turn, segments=12)
    m.box("Etiqueta", WHITE, (0.2, 0.15, 0.04), pos=(0.2, 0.0, 0.76), rot=(0, 16, 8), bevel=0.015, segments=1)
    return finish(m, "Head", HEAD)


def ninja_cinto():
    m = model("NinjaCinto", view=BACK)
    def coil(y, tilt):
        pts = []
        for k in range(16):
            a = 2 * math.pi * k / 16
            x, z = 1.06 * math.cos(a), 0.58 * math.sin(a)
            r = (abs(math.cos(a)) ** 4 + abs(math.sin(a)) ** 4) ** -0.25  # a cintura é quase um retângulo
            pts.append((x * min(r, 1.13), y + tilt * x, z * min(r, 1.13)))
        return pts
    m.loop("Corda", ROPE, coil(0.1, 0.05), 0.085, normal=(0, 1, 0), segments=6)
    m.loop("Corda", ROPE, coil(-0.08, -0.05), 0.085, normal=(0, 1, 0), segments=6)
    # o nó na frente com as pontas
    m.sphere("Corda", ROPE, 0.17, pos=(-0.32, 0.0, -0.68), scale=(1.1, 0.9, 0.8), segments=10, rings=6)
    m.tube("Corda", ROPE, [(-0.36, -0.04, -0.7), (-0.44, -0.36, -0.78), (-0.4, -0.66, -0.76)], 0.075, segments=6, cap_rings=1)
    m.tube("Corda", ROPE, [(-0.28, -0.04, -0.7), (-0.16, -0.3, -0.78), (-0.18, -0.52, -0.76)], 0.075, segments=6, cap_rings=1)
    # os pregadores
    for x, z, turn, color in ((0.14, -0.7, 0, RED), (0.46, -0.7, 0, BLUE), (0.78, -0.66, -14, GREEN), (-0.78, -0.66, 14, HOT)):
        for s in (-1, 1):
            m.box("Pregador", color, (0.085, 0.5, 0.13), pos=(x + s * 0.055, -0.14, z - 0.05), rot=(0, turn, s * 5), bevel=0.03, segments=1)
        m.capsule("Mola", lp.rgb(150, 156, 170), 0.1, 0.045, pos=(x, -0.1, z - 0.13), rot=(0, turn, 90), segments=6, rings=1, material="Metal")
    # a vassoura: deitada na cintura, embaixo do malote, como a espada curta dos ninjas
    lean = -10
    m.capsule("Cabo", RED, 2.7, 0.085, pos=(-0.42, -0.02, 0.76), rot=(0, 0, 90 + lean), segments=10, rings=2)
    m.capsule("Cabo", WHITE, 0.12, 0.092, pos=(-1.2, 0.12, 0.76), rot=(0, 0, 90 + lean), segments=10, rings=1)
    m.capsule("Cabo", WHITE, 0.12, 0.092, pos=(-0.62, 0.02, 0.76), rot=(0, 0, 90 + lean), segments=10, rings=1)
    a = math.radians(lean)
    base = (1.02, -0.02 + 1.44 * math.sin(a), 0.76)
    m.box("Taco", BLUE, (0.3, 0.92, 0.36), pos=base, rot=(0, 0, lean), bevel=0.09, segments=2)
    for k in range(-2, 3):
        m.capsule("Palha", STRAW, 0.46, 0.14, pos=(base[0] + 0.42 * math.cos(a), base[1] + 0.17 * k + 0.42 * math.sin(a), base[2]),
                  rot=(0, 0, 90 + lean + 5 * k), scale=(1, 1, 1.3), segments=7, rings=2)
    return finish(m, "LowerTorso", WAIST)


def ninja_chinelo():
    m = model("NinjaChinelo", view=(1.0, 0.9, -1.2))
    sole = lp.rounded_outline([(-0.5, -0.82), (0.5, -0.82), (0.46, 0.62), (-0.46, 0.62)], [0.4, 0.4, 0.38, 0.38], steps=4)
    m.slab("Sola", BLUE, sole, 0.14, pos=(0, -0.24, 0), plane="XZ", bevel=0.045, segments=1)
    m.slab("Palmilha", WHITE, [(x * 0.95, z * 0.95 - 0.004) for x, z in sole], 0.08, pos=(0, -0.155, 0), plane="XZ", bevel=0.03, segments=1)
    m.tube("Tira", BLUE, [(0, -0.08, -0.6), (0.2, 0.2, -0.5), (0.5, 0.18, -0.2), (0.53, -0.12, 0.12)], [0.06, 0.09, 0.1, 0.075], segments=8, cap_rings=2)
    m.tube("Tira", BLUE, [(0, -0.08, -0.6), (-0.2, 0.2, -0.5), (-0.5, 0.18, -0.2), (-0.53, -0.12, 0.12)], [0.06, 0.09, 0.1, 0.075], segments=8, cap_rings=2)
    # a gambiarra: o prego que segura a tira
    m.capsule("Prego", lp.rgb(168, 174, 188), 0.24, 0.035, pos=(0, 0.08, -0.62), rot=(0, 0, 12), segments=6, rings=1, material="Metal")
    m.lathe("Prego", lp.rgb(168, 174, 188), [(0.02, -0.02), (0.1, -0.01), (0.1, 0.03), (0.02, 0.045)], pos=(-0.03, 0.21, -0.62), rot=(0, 0, 12), segments=8, material="Metal")
    return finish(m, "RightFoot", FOOT)


# ---------------------------------------------------------------------------
# VIRA-LATA CARAMELO
# ---------------------------------------------------------------------------

def caramelo_capuz():
    m = model("CarameloCapuz")
    # o capuz: em cima e atrás; o rosto da pessoa fica na abertura, com a borda clara fechando o corte
    m.lathe("Capuz", FUR, [(0.6, 0.28), (0.735, 0.3), (0.755, 0.46), (0.71, 0.68), (0.57, 0.85), (0.32, 0.95), (0.0, 0.985)], segments=18)
    m.add("Capuz", FUR, shape_plate, None, surface=cylinder_patch(0.665, 44, 316, -0.7, 0.36), nu=13, nv=1, thickness=0.075, rim=1)
    brim = [(0.7 * math.sin(math.radians(a)), y, -0.7 * math.cos(math.radians(a))) for a, y in
            ((43, -0.68), (45, -0.3), (44, 0.04), (35, 0.27), (18, 0.37), (0, 0.4), (-18, 0.37), (-35, 0.27), (-44, 0.04), (-45, -0.3), (-43, -0.68))]
    m.tube("Forro", BELLY, brim, 0.135, segments=7, cap_rings=2)
    # a cara do cachorro em cima da testa: focinho, nariz, língua e olhos
    m.sphere("Focinho", BELLY, 0.36, pos=(0, 0.6, -0.86), scale=(1.12, 0.72, 1.05), segments=11, rings=6)
    m.sphere("Nariz", INK, 0.14, pos=(0, 0.75, -1.2), scale=(1.25, 0.85, 0.8), segments=10, rings=6)
    m.tube("Lingua", TONGUE, [(0.2, 0.44, -1.06), (0.3, 0.36, -1.19), (0.36, 0.2, -1.2)], [0.08, 0.1, 0.105], segments=7, cap_rings=2)
    for s in (-1, 1):
        m.sphere("Branco", WHITE, 0.17, pos=(s * 0.3, 0.86, -0.6), scale=(1, 1.1, 0.7), segments=9, rings=5)
        m.sphere("Olho", INK, 0.105, pos=(s * 0.27, 0.87, -0.7), scale=(1, 1.1, 0.6), segments=8, rings=5)
        m.capsule("Sobrancelha", FUR_DARK, 0.16, 0.05, pos=(s * 0.33, 1.06, -0.56), rot=(0, 0, 90 + s * 16), segments=6, rings=2)
    m.sphere("Mancha", FUR_DARK, 0.3, pos=(0.32, 0.84, -0.3), scale=(1.0, 0.7, 1.1), segments=10, rings=6)
    # uma orelha em pé, a outra dobrada
    m.tube("Orelha", FUR_DARK, [(-0.5, 0.74, 0.02), (-0.66, 1.12, 0.04), (-0.7, 1.42, 0.0)], [0.2, 0.19, 0.08], segments=8, cap_rings=2)
    m.tube("Orelha", FUR_DARK, [(0.5, 0.74, 0.02), (0.74, 1.02, 0.0), (0.98, 0.92, -0.06), (1.05, 0.6, -0.1)], [0.2, 0.18, 0.18, 0.12], segments=8, cap_rings=2)
    return finish(m, "Head", HEAD)


def caramelo_coleira():
    m = model("CarameloColeira")
    m.lathe("Coleira", RED, [(0.62, 0.7), (0.72, 0.73), (0.74, 0.82), (0.72, 0.91), (0.62, 0.94)], scale=(1.0, 1.0, 0.86), segments=16)
    for a in (-60, -30, 30, 60, 120, 180, 240):
        s = math.radians(a)
        m.sphere("Rebite", GOLD, 0.055, pos=(0.735 * math.sin(s), 0.82, -0.632 * math.cos(s)), segments=6, rings=4, material="Metal")
    # o osso da coleira
    m.torus("Argola", GOLD, 0.085, 0.024, pos=(0, 0.68, -0.68), rot=(90, 0, 0), segments=10, tube_segments=5, material="Metal")
    m.capsule("Osso", GOLD, 0.24, 0.075, pos=(0, 0.46, -0.72), rot=(0, 0, 90), scale=(1, 1, 0.8), segments=8, rings=2, material="Metal")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.sphere("Osso", GOLD, 0.095, pos=(sx * 0.18, 0.46 + sy * 0.075, -0.72), scale=(1, 1, 0.7), segments=8, rings=5, material="Metal")
    # a barriga clara com o contorno do pelo
    belly = lp.rounded_outline([(-0.6, 0.42), (0.6, 0.42), (0.74, -0.84), (-0.74, -0.84)], [0.34, 0.34, 0.2, 0.2], steps=4)
    m.slab("Barriga", BELLY, belly, 0.09, pos=(0, -0.02, -0.53), plane="XY", bevel=0.035, segments=1)
    for s in (-1, 1):
        m.sphere("Pelo", BELLY, 0.17, pos=(s * 0.14, 0.27, -0.55), scale=(0.9, 1.4, 0.5), rot=(0, 0, s * 18), segments=8, rings=5)
    return finish(m, "UpperTorso", TORSO)


def caramelo_rabo():
    m = model("CarameloRabo", view=BACK)
    # sai da cintura, por baixo do malote, e enrola do lado
    curl = [(0.0, 0.02, 0.44), (0.06, -0.12, 0.82), (0.24, -0.1, 1.26), (0.56, 0.16, 1.5), (0.9, 0.5, 1.42), (0.96, 0.82, 1.2), (0.74, 0.98, 1.06)]
    m.tube("Rabo", FUR, curl, [0.15, 0.17, 0.2, 0.22, 0.21, 0.17, 0.12], segments=9, cap_rings=2)
    m.tube("Ponta", BELLY, curl[-2:], [0.182, 0.135], segments=9, cap_rings=2)
    m.sphere("Rabo", FUR, 0.26, pos=(0, 0.02, 0.5), scale=(1.3, 0.9, 0.6), segments=10, rings=6)
    return finish(m, "LowerTorso", WAIST)


def caramelo_pata():
    m = model("CarameloPata", view=(1.0, 0.9, -1.2))
    m.sphere("Pata", FUR, 0.66, pos=(0, 0.02, -0.02), scale=(0.98, 0.56, 1.06), segments=11, rings=6)
    m.torus("Punho", FUR_DARK, 0.5, 0.12, pos=(0, 0.26, 0.04), segments=12, tube_segments=5)
    for x, z in ((-0.36, -0.56), (0.0, -0.68), (0.36, -0.56)):
        m.sphere("Dedo", BELLY, 0.22, pos=(x, -0.06, z), scale=(0.9, 0.85, 1.0), segments=8, rings=5)
    return finish(m, "RightFoot", FOOT)


def build():
    return [vovo_cabelo(), vovo_xale(), vovo_saia(), vovo_pantufa(), ninja_camiseta(), ninja_cinto(), ninja_chinelo(), caramelo_capuz(),
            caramelo_coleira(), caramelo_rabo(), caramelo_pata()]


if __name__ == "__main__":
    lp.run(build)
