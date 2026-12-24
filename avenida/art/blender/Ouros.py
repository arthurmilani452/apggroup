"""As peças de ouro da FICHA LIMPA (o renascer, Config.Rebirth.Pieces): uma por vez que a pessoa recomeça, por cima do boneco dela.

  OuroCordao    1  o cordão grosso com o pastel de feira de ouro, já mordido (o queijo escorre)
  OuroPochete   2  a pochete de tiozão, com o pente e a nota de fora
  OuroOculos    3  os óculos de camelô, com a etiqueta do preço ainda pendurada
  OuroChinelo   4  o chinelo com meia (o mesmo nos dois pés)
  OuroCaramelo  5  o vira-lata caramelo de ouro, sentado no ombro esquerdo, com o quepe roubado e a língua de fora
  OuroCarimbo      o carimbo da delegacia: o retrato do botão, e o gigante que cai do céu na hora da ficha limpa

Como nas fardas (Fardas.py): cada peça é desenhada no frame do membro do R15 padrão em que encosta (a frente para -Z, a direita do boneco
para +X) e depois movida para a Pivot ficar na origem, no ponto do membro (ATTACH). O carimbo não veste ninguém: a Pivot fica embaixo da borracha.
Tudo redondo: elos, cápsulas, placas de borda macia, sombra lisa até lp.ORGANIC_ANGLE.

Rodar: python3 avenida/art/blender/build_all.py Ouros"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import Fardas  # noqa: E402  (a placa curva)
import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

VIEW = (-0.75, 0.5, -1.3)
R15 = {"Head": (1.2, 1.2, 1.2), "UpperTorso": (2.0, 1.6, 1.0), "LowerTorso": (2.0, 0.4, 1.0), "RightFoot": (1.0, 0.3, 1.0)}
# peça -> (membro, ponto da Pivot no frame do membro): os mesmos números do Config.Rebirth.Pieces
ATTACH = {
    "OuroCordao": ("UpperTorso", (0.0, 0.8, 0.0)),
    "OuroPochete": ("LowerTorso", (0.0, 0.0, -0.5)),
    "OuroOculos": ("Head", (0.0, 0.12, -0.6)),
    "OuroChinelo": ("RightFoot", (0.0, -0.15, 0.0)),
    "OuroCaramelo": ("UpperTorso", (-1.0, 0.8, 0.0)),
}
GOLD, GOLD2 = lp.rgb(255, 197, 61), lp.rgb(214, 138, 28)
INK, CREAM, WHITE = lp.rgb(38, 28, 46), lp.rgb(255, 244, 214), lp.rgb(250, 250, 250)
CHEESE, GREEN, PINK, RED = lp.rgb(255, 240, 150), lp.rgb(88, 204, 120), lp.rgb(255, 110, 160), lp.rgb(232, 60, 60)
PURPLE, GLASS, WOOD, RUBBER = lp.rgb(84, 62, 190), lp.rgb(255, 112, 60), lp.rgb(186, 92, 48), lp.rgb(196, 44, 66)
METAL = {"material": "Metal"}
LINKS = 16  # os elos do cordão


def model(name, limit):
    m = lp.Model(name, limit=limit, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    if name in ATTACH:
        part, point = ATTACH[name]
        m.attach(part, point, R15[part])
    return m


def finish(m):
    """Leva o ponto do membro para a origem e põe a Pivot."""
    if m.name in ATTACH:
        shift = Matrix.Translation(-Vector(ATTACH[m.name][1]))
        for g in m.groups.values():
            bmesh.ops.transform(g["bm"], matrix=shift, verts=g["bm"].verts)
    m.pivot()
    return m


def curve(points, n):
    """n pontos igualmente espaçados na curva macia (Catmull-Rom) por `points`, com a direção de cada um."""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1], *p, p[-1] * 2 - p[-2]]
    fine = []
    for i in range(1, len(p) - 2):
        for k in range(24):
            t = k / 24
            fine.append(0.5 * ((2 * p[i]) + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2 + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    fine.append(p[-2])
    run = [0.0]
    for a, b in zip(fine, fine[1:]):
        run.append(run[-1] + (b - a).length)
    out = []
    for k in range(n):
        want = run[-1] * k / (n - 1)
        i = max(1, next(j for j, r in enumerate(run) if r >= want - 1e-9))
        t = (want - run[i - 1]) / max(1e-9, run[i] - run[i - 1])
        out.append((fine[i - 1].lerp(fine[i], t), (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 2, 0)]).normalized()))
    return out, run[-1]


def cordao():
    """A corrente vai da nuca aos ombros e desce até o peito; cada elo é um anel comprido, um deitado e o outro em pé."""
    m = model("OuroCordao", 1650)
    side = [(0, 0.93, 0.4), (0.42, 0.95, 0.3), (0.62, 0.95, -0.06), (0.63, 0.82, -0.5), (0.5, 0.5, -0.64), (0.27, 0.24, -0.67), (0, 0.15, -0.68)]
    path = side[::-1][:-1] + [(-x, y, z) for x, y, z in side]  # do meio do peito, por um lado, até a nuca, e volta pelo outro
    spots, long = curve(path, LINKS + 1)
    step = long / LINKS
    for k, (at, way) in enumerate(spots[:-1]):
        out = Vector((at.x, 0.35, at.z)).normalized() if at.y > 0.85 else Vector((at.x * 0.4, 0.0, -1)).normalized()
        x = way
        z = (out - x * out.dot(x)).normalized()
        y = z.cross(x)
        if k % 2:
            y, z = z, y
        frame = Matrix((x, y, z)).transposed().to_4x4()  # o elo: comprido em x, o furo em y
        frame.translation = at
        m.add("Elo", GOLD if k % 2 else GOLD2, lp.shape_torus, frame @ Matrix.Diagonal((step * 0.86 / 0.17, 0.95, 0.92, 1)), "Metal", radius=0.12, tube=0.05, segments=8, tube_segments=4)
    # o pastel: a massa com a beirada de garfo, o recheio que estufa e a mordida com o queijo escorrendo
    cy, z = -0.2, -0.7
    m.torus("Elo", GOLD2, 0.085, 0.03, (0, 0.1, z + 0.01), rot=(90, 0, 0), segments=9, tube_segments=5, **METAL)
    w, h = 0.47, 0.27
    corners = lp.rounded_outline([(-w, h), (w, h), (w, -h), (-w, -h)], 0.09, steps=2)
    bite = [(w, h - 0.36), (w - 0.07, h - 0.22), (w - 0.18, h - 0.2), (w - 0.21, h - 0.1), (w - 0.31, h)]  # o canto que falta (do lado, para cima)
    ring = [p for p in corners if not (p[0] > w - 0.32 and p[1] > h - 0.36)]
    at = next(i for i, p in enumerate(ring) if p[0] > w - 0.32 and p[1] < 0)
    ring = ring[:at] + bite[::-1] + ring[at:]
    m.slab("Pastel", GOLD, ring, 0.1, (0, cy, z), plane="XY", bevel=0.034, segments=1, **METAL)
    m.sphere("Pastel", GOLD, 0.2, (-0.06, cy - 0.01, z - 0.03), scale=(1.55, 0.86, 0.62), segments=12, rings=7, **METAL)
    for x in (-0.34, -0.17, 0.0, 0.17, 0.34):  # as marcas do garfo
        for s in (-1, 1):
            if not (s == 1 and x > 0.1):
                m.capsule("Massa", GOLD2, 0.085, 0.022, (x, cy + s * (h - 0.075), z - 0.05), segments=5, rings=1, **METAL)
    m.sphere("Queijo", CHEESE, 0.1, (w - 0.24, cy + h - 0.24, z - 0.01), scale=(1.1, 0.9, 0.62), segments=8, rings=5)
    m.capsule("Queijo", CHEESE, 0.2, 0.036, (w - 0.13, cy + h - 0.36, z - 0.055), rot=(0, 0, 10), radius2=0.05, segments=6, rings=2)
    return finish(m)


def pochete():
    m = model("OuroPochete", 1000)
    belt = [(x, 0.05, z) for x, z in lp.rounded_outline([(-1.06, 0.56), (1.06, 0.56), (1.06, -0.56), (-1.06, -0.56)], 0.24, steps=3)]
    m.loop("Cinto", GOLD2, belt, 0.045, 0.12, normal=(0, 1, 0), segments=6, **METAL)
    m.box("Fivela", GOLD, (0.3, 0.3, 0.1), (0, 0.05, 0.6), bevel=0.045, segments=2, **METAL)
    y, z = -0.03, -0.74
    bag = lp.rounded_outline([(-0.6, 0.27), (0.6, 0.27), (0.48, -0.35), (-0.48, -0.35)], [0.14, 0.14, 0.24, 0.24], steps=3)
    m.slab("Bolsa", GOLD, bag, 0.38, (0, y, z), plane="XY", bevel=0.12, segments=2, **METAL)
    pocket = lp.rounded_outline([(-0.4, 0.06), (0.4, 0.06), (0.34, -0.24), (-0.34, -0.24)], [0.05, 0.05, 0.14, 0.14], steps=2)
    m.slab("Bolso", GOLD2, pocket, 0.12, (0, y - 0.02, z - 0.2), plane="XY", bevel=0.05, segments=2, **METAL)
    m.tube("Ziper", INK, [(-0.4, y + 0.14, z - 0.2), (-0.2, y + 0.165, z - 0.205), (0.2, y + 0.165, z - 0.205), (0.4, y + 0.14, z - 0.2)], 0.028, segments=6, cap_rings=1)
    m.capsule("Puxador", CREAM, 0.16, 0.035, (0.33, y + 0.07, z - 0.24), rot=(8, 0, 14), segments=6, rings=2)
    # a nota e o pente de fora, por cima
    m.slab("Nota", GREEN, lp.rounded_outline([(-0.17, 0.2), (0.17, 0.2), (0.17, -0.2), (-0.17, -0.2)], 0.05, steps=1), 0.05, (-0.27, y + 0.36, z), rot=(0, 0, 13), plane="XY", bevel=0.015, segments=1)
    m.sphere("Miolo", CREAM, 0.075, (-0.285, y + 0.41, z), scale=(1, 1, 0.5), segments=8, rings=4)
    m.box("Pente", PINK, (0.36, 0.1, 0.06), (0.24, y + 0.46, z), rot=(0, 0, -8), bevel=0.025, segments=1)
    for i in range(5):
        m.box("Pente", PINK, (0.034, 0.2, 0.045), (0.24 - 0.14 + i * 0.07 - 0.02, y + 0.35 - 0.0098 * (i - 2), z), rot=(0, 0, -8))
    return finish(m)


def oculos():
    m = model("OuroOculos", 1200)
    ey = 0.12
    lens = lp.rounded_outline([(-0.25, 0.17), (0.25, 0.15), (0.2, -0.19), (-0.17, -0.19)], [0.1, 0.12, 0.16, 0.16], steps=2)
    for s in (-1, 1):
        shape = [(x * s, y) for x, y in lens][::s]
        turn = s * -13
        at = Matrix.Translation((s * 0.31, ey, -0.69)) @ Matrix.Rotation(math.radians(turn), 4, "Y")
        m.add("Lente", GLASS, lp.shape_slab, at, "Glass", outline=shape, depth=0.07, plane="XY", bevel=0.028, segments=1)
        rim = [at @ Vector((x * 1.06, y * 1.06, -0.012)) for x, y in shape]
        m.loop("Aro", GOLD, rim, 0.045, 0.06, normal=(math.sin(math.radians(turn)), 0, math.cos(math.radians(turn))), segments=6, **METAL)
        m.capsule("Brilho", WHITE, 0.13, 0.026, tuple(at @ Vector((-0.1, 0.06, -0.045))), rot=(0, turn, -40), segments=6, rings=1)
        m.capsule("Brilho", WHITE, 0.05, 0.02, tuple(at @ Vector((-0.02, 0.03, -0.045))), rot=(0, turn, -40), segments=6, rings=1)
        m.tube("Aro", GOLD, [(s * 0.57, ey + 0.08, -0.62), (s * 0.69, ey + 0.07, -0.42), (s * 0.68, ey + 0.05, 0.05), (s * 0.64, ey - 0.12, 0.24)], 0.05, segments=6, cap_rings=2, **METAL)
    m.tube("Aro", GOLD, [(-0.1, ey + 0.08, -0.74), (0, ey + 0.12, -0.765), (0.1, ey + 0.08, -0.74)], 0.045, segments=6, cap_rings=1, **METAL)
    # a etiqueta do camelô, no barbante
    m.tube("Fio", INK, [(-0.7, ey + 0.03, -0.3), (-0.79, ey - 0.1, -0.32), (-0.84, ey - 0.2, -0.34)], 0.014, segments=5, cap_rings=1)
    tag = lp.rounded_outline([(-0.15, 0.0), (0.0, 0.13), (0.15, 0.0), (0.15, -0.36), (-0.15, -0.36)], [0.03, 0.05, 0.03, 0.05, 0.05], steps=1)
    where = Matrix.Translation((-0.84, ey - 0.27, -0.34)) @ Matrix.Rotation(math.radians(-28), 4, "Y") @ Matrix.Rotation(math.radians(7), 4, "Z")
    m.add("Etiqueta", CREAM, lp.shape_slab, where, outline=tag, depth=0.04, plane="XY", bevel=0.012, segments=1)
    m.add("Preco", RED, lp.shape_text, where @ Matrix.Translation((0, -0.15, -0.026)), text="R$5", size=0.16, depth=0.02)
    return finish(m)


def chinelo():
    m = model("OuroChinelo", 1100)
    # a meia: o pé e o cano, com as duas listras de ouro e a beirada enrolada
    m.box("Meia", WHITE, (1.08, 0.46, 1.36), (0, 0.05, -0.1), bevel=0.21, segments=2)
    round_leg = lp.rounded_outline([(-0.53, 0.55), (0.53, 0.55), (0.53, -0.51), (-0.53, -0.51)], 0.3, steps=2)
    m.slab("Meia", WHITE, round_leg, 0.62, (0, 0.44, 0), plane="XZ", bevel=0.05, segments=1)
    for y, thick, tall, color, kind in ((0.44, 0.022, 0.045, GOLD, METAL), (0.58, 0.022, 0.045, GOLD, METAL), (0.77, 0.07, 0.085, WHITE, {})):
        m.loop("Listra" if kind else "Meia", color, [(x, y, z) for x, z in round_leg], thick, tall, normal=(0, 1, 0), segments=5, **kind)
    # a sola e a tira
    sole = lp.rounded_outline([(-0.59, -0.88), (0.59, -0.88), (0.55, 0.68), (-0.55, 0.68)], [0.46, 0.46, 0.4, 0.4], steps=3)
    m.slab("Sola", GOLD, sole, 0.17, (0, -0.1, 0), plane="XZ", bevel=0.055, segments=2, **METAL)

    def strap(u, v):  # um arco quase quadrado por cima do peito do pé
        c, k = math.cos(math.pi * u), math.sin(math.pi * u)
        return (0.59 * math.copysign(abs(c) ** 0.5, c), -0.12 + 0.48 * k ** 0.5, -0.12 - 0.56 * v - 0.05 * k)

    m.add("Tira", GOLD, Fardas.shape_plate, None, "Metal", surface=strap, nu=8, nv=1, thickness=0.07, rim=2)
    m.sphere("Pata", GOLD2, 0.12, (0, 0.365, -0.4), scale=(1.2, 0.45, 0.95), segments=8, rings=4, **METAL)  # a patinha do Caramelo na tira
    for x, z in ((-0.15, -0.47), (0.0, -0.52), (0.15, -0.47)):
        m.sphere("Pata", GOLD2, 0.055, (x, 0.365 - abs(x) * 0.1, z - 0.09), scale=(1, 0.6, 1), segments=6, rings=3, **METAL)
    return finish(m)


def caramelo():
    m = model("OuroCaramelo", 1800)
    s = 0.62
    base = Matrix.Translation(ATTACH["OuroCaramelo"][1]) @ Matrix.Rotation(math.radians(8), 4, "Y") @ Matrix.Scale(s, 4)

    def put(label, color, shape, pos, rot=(0, 0, 0), scale=None, material="Metal", **kw):
        m.add(label, color, shape, base @ lp.place(pos, rot, scale), material, **kw)

    put("Cao", GOLD, lp.shape_lathe, (0, -0.02, 0.1), (-9, 0, 0), profile=[(0, 0), (0.45, 0.03), (0.5, 0.28), (0.4, 0.7), (0.29, 1.0), (0, 1.08)], segments=12)
    put("Peito", CREAM, lp.shape_sphere, (0, 0.55, -0.24), (-9, 0, 0), (0.85, 1.25, 0.6), "", radius=0.27, segments=10, rings=6)
    for k in (-1, 1):
        put("Cao", GOLD, lp.shape_capsule, (k * 0.2, 0.32, -0.32), (6, 0, 0), length=0.62, radius=0.12, segments=7, rings=2)
        put("Cao", GOLD, lp.shape_sphere, (k * 0.21, 0.05, -0.42), scale=(1, 0.7, 1.35), radius=0.16, segments=8, rings=5)
        put("Cao", GOLD, lp.shape_sphere, (k * 0.4, 0.2, 0.06), scale=(0.7, 0.95, 1.3), radius=0.27, segments=8, rings=5)
        # a orelha caída (uma mais aberta que a outra)
        put("Orelha", GOLD2, lp.shape_sphere, (k * 0.4, 1.36, -0.12), (0, 0, k * (24 if k > 0 else 14)), (0.42, 1.25, 0.8), radius=0.23, segments=8, rings=6)
        put("Olho", INK, lp.shape_sphere, (k * 0.16, 1.5, -0.51), scale=(0.85, 1.2, 0.6), material="", radius=0.075, segments=8, rings=5)
        put("Brilho", WHITE, lp.shape_sphere, (k * 0.16 - 0.02, 1.535, -0.555), material="", radius=0.024, segments=5, rings=3)
    put("Cao", GOLD, lp.shape_sphere, (0, 1.42, -0.18), scale=(1.02, 0.94, 1), radius=0.38, segments=12, rings=8)
    put("Cao", GOLD, lp.shape_sphere, (0, 1.29, -0.5), scale=(1, 0.78, 1.1), radius=0.22, segments=10, rings=6)
    put("Olho", INK, lp.shape_sphere, (0, 1.38, -0.72), scale=(1.2, 0.9, 0.9), material="", radius=0.078, segments=7, rings=5)
    put("Lingua", PINK, lp.shape_capsule, (0.05, 1.1, -0.63), (18, 0, -8), (1.2, 1, 0.5), "", length=0.27, radius=0.075, segments=7, rings=2)
    tail = [(0.1, 0.12, 0.5), (0.3, 0.3, 0.72), (0.42, 0.62, 0.74), (0.34, 0.88, 0.62)]
    m.add("Cao", GOLD, lp.shape_tube, base, "Metal", points=tail, radius=0.1, segments=7, cap_rings=2)
    # a coleira e o quepe roubado da polícia, torto
    put("Coleira", RED, lp.shape_torus, (0, 1.06, -0.06), (-12, 0, 0), material="", radius=0.29, tube=0.055, segments=12, tube_segments=5)
    put("Medalha", GOLD2, lp.shape_sphere, (0, 0.96, -0.37), scale=(1, 1, 0.5), radius=0.085, segments=8, rings=5)
    put("Quepe", PURPLE, lp.shape_lathe, (0.05, 1.7, -0.16), (-5, 0, -12), material="", profile=[(0.31, 0), (0.33, 0.09), (0.46, 0.22), (0.43, 0.32), (0.2, 0.37), (0, 0.38)], segments=12)
    put("Aba", INK, lp.shape_box, (0.02, 1.71, -0.5), (-14, 0, -12), material="", size=(0.5, 0.06, 0.26), bevel=0.028, segments=1)
    put("Medalha", GOLD2, lp.shape_sphere, (0.03, 1.85, -0.545), scale=(1, 1, 0.5), radius=0.085, segments=7, rings=5)
    return finish(m)


def carimbo():
    """O carimbo de madeira da delegacia, com a cinta de ouro: a borracha para baixo, na origem."""
    m = lp.Model("OuroCarimbo", limit=1000, view=(0.6, 0.45, -1.3), sharp=lp.ORGANIC_ANGLE)
    base = lp.rounded_outline([(-1.5, -0.72), (1.5, -0.72), (1.5, 0.72), (-1.5, 0.72)], 0.3, steps=3)
    m.slab("Borracha", RUBBER, [(x * 0.94, z * 0.9) for x, z in base], 0.22, (0, 0.11, 0), plane="XZ", bevel=0.05, segments=1)
    m.slab("Cinta", GOLD, base, 0.44, (0, 0.42, 0), plane="XZ", bevel=0.13, segments=2, **METAL)
    m.slab("Friso", GOLD2, [(x * 1.02, z * 1.04) for x, z in base], 0.12, (0, 0.42, 0), plane="XZ", bevel=0.04, segments=1, **METAL)
    m.lathe("Cabo", WOOD, [(0, 0), (0.62, 0.0), (0.66, 0.1), (0.42, 0.28), (0.29, 0.62), (0.3, 0.92), (0.5, 1.2), (0.62, 1.5), (0.56, 1.82), (0.32, 2.02), (0, 2.08)], (0, 0.6, 0), segments=16)
    m.torus("Aro", GOLD, 0.33, 0.085, (0, 1.36, 0), segments=16, tube_segments=6, **METAL)
    m.sphere("Brilho", CREAM, 0.13, (-0.32, 2.28, -0.42), scale=(0.7, 1.2, 0.5), segments=8, rings=5)
    m.pivot()
    return m


def build():
    return [cordao(), pochete(), oculos(), chinelo(), caramelo(), carimbo()]


if __name__ == "__main__":
    lp.run(build)
