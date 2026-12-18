"""Carros parados do mapa (fase 3): quatro carrinhos de brinquedo arredondados no lugar do props.car em blocos, no frame
dele com s = 1 (frente para +Z, chão em y = 0, peça Pivot embaixo do centro): carroceria de 4,4 x 8,6, rodas de 0,88 de
raio no eixo z = ±2,85, teto em 3,6. A Task 8 escala cada um pelo s do carro em blocos (hoje 1,15).
  CarroHatch: vermelho, compacto, a cabine vai até a traseira
  CarroSeda: azul, capô e porta-malas
  CarroPicape: laranja, cabine curta e caçamba com duas melancias em engradados
  CarroVelho: a carcaça enferrujada do Deserto (o rusty=True): ferrugem em manchas, sem vidro, pneu murcho, para-choque torto

A carroceria é o perfil de lado (contorno em z, y) extrudado na largura, com a borda arredondada (lowpoly.shape_slab) e
os arcos das rodas recortados; a cabine é outro perfil, mais estreito, em cima; os vidros são placas finas encostadas
nos lados planos da cabine."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402

GLASS = lp.rgb(150, 214, 245)
TIRE = lp.rgb(46, 46, 54)
HUB = lp.rgb(236, 238, 242)
CHASSIS = lp.rgb(40, 40, 48)
BUMPER = lp.rgb(214, 218, 226)
LAMP = lp.rgb(255, 244, 188)
TAIL = lp.rgb(235, 40, 50)
PLATE = lp.rgb(250, 250, 250)
GRILLE = lp.rgb(52, 54, 66)

VIEW = (1.0, 0.6, 1.25)  # de frente e de lado, um pouco de cima
SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: pneus, faróis e frutas redondos com poucos triângulos

HALF_L = 4.3  # meio comprimento da carroceria
HALF_W = 2.2  # meia largura da carroceria
BOTTOM = 0.45  # fundo da carroceria
BELT = 2.45  # linha da cintura (onde a cabine começa)
AXLE_Z = 2.85
WHEEL_R = 0.88
WHEEL_X = 1.82  # centro do pneu (largura 0,8: o lado de fora fica em 2,22)
ARCH_R = 0.98


# ---------------------------------------------------------------------------
# perfis
# ---------------------------------------------------------------------------

def _arch(zc, r=ARCH_R, n=9):
    """Arco da roda, de trás para a frente: desce reto do fundo até a altura do eixo, meia-volta por cima e desce reto
    de novo (os cantos de baixo ficam em 90 graus: a borda redonda da carroceria cabe no pedaço curto da ponta)."""
    pts = [((zc - r, BOTTOM), 0.0)]
    pts += [((zc + r * math.cos(math.pi * (1 - k / (n - 1))), WHEEL_R + r * math.sin(math.pi * (1 - k / (n - 1)))), 0.0)
            for k in range(n)]
    return pts + [((zc + r, BOTTOM), 0.0)]


def lower_body(top, rear_r=0.55, front_r=0.45, bottom_r=0.0, arch_n=9):
    """Contorno de lado da parte de baixo: fundo com os dois arcos das rodas (de arch_n pontos), frente, a linha de cima `top`
    (lista de ((z, y), raio) da frente para trás) e traseira. Devolve os pontos já arredondados."""
    pts = [((-HALF_L, BOTTOM), bottom_r)]
    pts += _arch(-AXLE_Z, n=arch_n)
    pts += _arch(AXLE_Z, n=arch_n)
    pts += [((HALF_L, BOTTOM), bottom_r)]
    pts += [((HALF_L, top[0][0][1]), front_r)] + list(top[1:-1]) + [((-HALF_L, top[-1][0][1]), rear_r)]
    return lp.rounded_outline([p for p, _ in pts], [r for _, r in pts], steps=2)


def _inset(poly, d):
    """Polígono convexo (anti-horário em z, y) encolhido d[i] para dentro em cada lado i (de poly[i] a poly[i + 1])."""
    n = len(poly)
    lines = []
    for i in range(n):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % n])
        t = (b - a).normalized()
        inward = Vector((-t.y, t.x))
        lines.append((a + inward * d[i], t))
    out = []
    for i in range(n):
        (p1, t1), (p2, t2) = lines[i - 1], lines[i]
        den = t1.x * t2.y - t1.y * t2.x
        s = ((p2 - p1).x * t2.y - (p2 - p1).y * t2.x) / den
        out.append(tuple(p1 + t1 * s))
    return out


def _clip(poly, z, keep_above):
    """Corta o polígono na reta vertical z (fica o lado z >= z se keep_above, senão z <= z)."""
    def inside(p):
        return p[0] >= z if keep_above else p[0] <= z

    out = []
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]
        if inside(b):
            if not inside(a):
                k = (z - a[0]) / (b[0] - a[0])
                out.append((z, a[1] + k * (b[1] - a[1])))
            out.append(b)
        elif inside(a):
            k = (z - a[0]) / (b[0] - a[0])
            out.append((z, a[1] + k * (b[1] - a[1])))
    return out


# ---------------------------------------------------------------------------
# peças
# ---------------------------------------------------------------------------

def wheels(m, hub=HUB, cap=None, flat=None, segments=12, light=False):
    """Quatro rodas: pneu redondo (torno no eixo X), calota e miolo. flat = índice do pneu murcho (o do CarroVelho). light (a
    Viatura, que tem menos triângulos): o pneu sem a dobra de dentro do lado (o lado chato vai até o ombro)."""
    k = 0
    for sz in (1, -1):
        for sx in (1, -1):
            squash = 0.82 if flat == k else 1.0
            r = WHEEL_R
            y = r * squash
            profile = [(0.52, -0.4), (0.82, -0.4), (0.95, -0.27), (0.95, 0.27), (0.82, 0.4), (0.52, 0.4)]
            if light:
                profile = profile[1:-1]
            # o torno nasce no eixo Y; o giro em Z deita no eixo X (o X de antes do giro vira o Y: o murcho achata nele)
            m.lathe("Tire", TIRE, [(pr * r / 0.95, py) for pr, py in profile], pos=(sx * WHEEL_X, y, sz * AXLE_Z),
                    rot=(0, 0, 90), scale=(squash, 1, 1) if flat == k else None, segments=segments)
            m.cylinder("Hub", hub, 0.84, 0.47 * squash, pos=(sx * WHEEL_X, y, sz * AXLE_Z), axis="X", segments=segments)
            if cap is not None:
                m.cylinder("Cap", cap, 0.9, 0.18, pos=(sx * WHEEL_X, y, sz * AXLE_Z), axis="X", segments=8)
            k += 1


def cabin(m, color, corners, radii, b_pillar, width=3.7, window=GLASS, roof_round=0.22, material="", light=False):
    """Cabine (perfil `corners` anti-horário em z, y: base do para-brisa, topo do para-brisa, fundo do teto, base de
    trás), os vidros dos lados (separados pela coluna do meio em b_pillar), o para-brisa e o vidro de trás. light (a Viatura,
    que tem menos triângulos): cantos e bordas com menos passos e os vidros sem borda redonda."""
    m.slab("Body", color, lp.rounded_outline(corners, radii, steps=2 if light else 3), width, bevel=roof_round,
           segments=1 if light else 2, material=material)
    # vidros dos lados: o perfil encolhido (para ficar no lado plano da cabine), cortado na coluna do meio
    inner = _inset(corners, [0.26, 0.3, 0.3, 0.3])
    for keep_above, z in ((True, b_pillar + 0.17), (False, b_pillar - 0.17)):
        pane = _clip(inner, z, keep_above)
        if len(pane) >= 3:
            m.slab("Glass", window, lp.rounded_outline(pane, 0.18, steps=1 if light else 2), width + 0.04,
                   bevel=0.0 if light else 0.02, segments=1)
    # para-brisa e vidro de trás: placas finas deitadas nas faces inclinadas (a normal de fora de um lado de um
    # contorno anti-horário é a da direita)
    for a, b in ((corners[0], corners[1]), (corners[2], corners[3])):
        a, b = Vector(a), Vector(b)
        t = b - a
        length = t.length
        t.normalize()
        mid = (a + b) / 2 + Vector((t.y, -t.x)) * 0.02
        m.box("Glass", window, (width - 0.62, 0.06, length - 0.75), pos=(0, mid.y, mid.x),
              rot=(math.degrees(math.atan2(-t.y, t.x)), 0, 0), bevel=0.0 if light else 0.025)


def front_and_back(m, lamp=LAMP, tail=TAIL, bumper=BUMPER, grille=GRILLE, plate=PLATE, bent=False, bumper_segments=2,
                   lamp_segments=8):
    for sx in (1, -1):
        m.lathe("Lamp", lamp, [(0.32, 0.0), (0.3, 0.09), (0.21, 0.16), (0.0, 0.19)], pos=(sx * 1.42, 1.38, HALF_L - 0.06),
                rot=(90, 0, 0), segments=lamp_segments)
        m.box("Tail", tail, (0.75, 0.38, 0.14), pos=(sx * 1.5, 1.62, -HALF_L - 0.02))
    m.box("Grille", grille, (1.5, 0.36, 0.12), pos=(0, 1.3, HALF_L), bevel=0.06)
    front_rot = (0, 0, 7) if bent else (0, 0, 0)
    m.box("Bumper", bumper, (4.46, 0.42, 0.5), pos=(0, 0.78, HALF_L + 0.02), rot=front_rot, bevel=0.17,
          segments=bumper_segments)
    m.box("Bumper", bumper, (4.46, 0.42, 0.5), pos=(0, 0.78, -HALF_L - 0.02), bevel=0.17, segments=bumper_segments)
    if plate is not None:
        m.box("Plate", plate, (1.05, 0.34, 0.06), pos=(0, 0.8, HALF_L + 0.28), rot=front_rot)
        m.box("Plate", plate, (1.05, 0.34, 0.06), pos=(0, 0.8, -HALF_L - 0.28))


def chassis(m):
    """O escuro de baixo: tampa o vão entre os pneus visto pelos arcos e fica embaixo da carroceria."""
    m.box("Chassis", CHASSIS, (2.8, 1.3, 7.6), pos=(0, 1.15, 0))


def mirrors(m, color, z):
    for sx in (1, -1):
        m.box("Body", color, (0.42, 0.3, 0.22), pos=(sx * 2.0, BELT + 0.28, z), bevel=0.08)


# ---------------------------------------------------------------------------
# os modelos
# ---------------------------------------------------------------------------

def carro_hatch():
    red = lp.rgb(236, 62, 58)
    m = lp.Model("CarroHatch", limit=lp.CAR_TRIS, view=VIEW, sharp=SHARP)
    top = [((HALF_L, 2.15), 0.45), ((1.7, BELT), 1.4), ((-HALF_L, BELT + 0.02), 0.5)]
    m.slab("Body", red, lower_body(top), 2 * HALF_W, bevel=0.2)
    cabin(m, red, [(1.75, BELT - 0.1), (0.1, 3.62), (-3.72, 3.62), (-4.18, BELT - 0.1)], [0, 0.75, 0.6, 0],
          b_pillar=-1.25)
    mirrors(m, red, 1.35)
    wheels(m, cap=red)
    front_and_back(m)
    chassis(m)
    m.pivot()
    return m


def carro_seda():
    blue = lp.rgb(48, 128, 236)
    m = lp.Model("CarroSeda", limit=lp.CAR_TRIS, view=VIEW, sharp=SHARP)
    top = [((HALF_L, 2.15), 0.45), ((1.9, BELT), 1.6), ((-2.9, BELT + 0.05), 0.4), ((-HALF_L, BELT + 0.1), 0.5)]
    m.slab("Body", blue, lower_body(top), 2 * HALF_W, bevel=0.2)
    cabin(m, blue, [(1.95, BELT - 0.1), (0.5, 3.6), (-1.7, 3.6), (-3.05, BELT - 0.1)], [0, 0.8, 0.7, 0],
          b_pillar=-0.55)
    mirrors(m, blue, 1.6)
    wheels(m, cap=blue)
    front_and_back(m)
    chassis(m)
    # faixa branca nas portas, entre os arcos das rodas
    m.slab("Stripe", lp.rgb(250, 250, 250), lp.rounded_outline([(1.55, 1.6), (-1.55, 1.6), (-1.55, 1.8), (1.55, 1.8)],
                                                               0.1, steps=1), 2 * HALF_W + 0.04)
    m.pivot()
    return m


def carro_picape():
    orange = lp.rgb(255, 146, 40)
    m = lp.Model("CarroPicape", limit=lp.CAR_TRIS, view=VIEW, sharp=SHARP)
    bed_y = 2.4  # piso da caçamba (acima do arco da roda de trás)
    rim = 2.95  # borda da caçamba
    top = [((HALF_L, 2.2), 0.45), ((2.2, BELT), 1.2), ((-0.95, BELT), 0.0), ((-HALF_L, bed_y), 0.3)]
    m.slab("Body", orange, lower_body(top), 2 * HALF_W, bevel=0.2)
    cabin(m, orange, [(2.25, BELT - 0.1), (1.2, 3.62), (-0.62, 3.62), (-0.95, BELT - 0.1)], [0, 0.6, 0.45, 0],
          b_pillar=-5.0)
    # paredes da caçamba (0,02 para fora do lado da carroceria) e tampa de trás
    wall = lp.rounded_outline([(-0.95, 1.65), (-HALF_L + 0.3, 1.65), (-HALF_L + 0.3, rim), (-0.95, rim)],
                              [0, 0, 0, 0.12], steps=2)
    for sx in (1, -1):
        m.slab("Body", orange, wall, 0.3, pos=(sx * (HALF_W - 0.13), 0, 0), bevel=0.1, segments=1)
    m.box("Body", orange, (2 * HALF_W + 0.04, rim - 1.65, 0.3), pos=(0, (rim + 1.65) / 2, -HALF_L + 0.11), bevel=0.1)
    # dois engradados de madeira com uma melancia em cada
    crate = lp.rgb(196, 140, 82)
    melon = lp.rgb(46, 150, 64)
    for k, (z, turn) in enumerate(((-1.95, 4), (-3.35, -6))):
        m.box("Crate", crate, (2.4, 0.7, 1.15), pos=(0, bed_y + 0.35, z), rot=(0, turn, 0), bevel=0.08)
        m.blob("Melon", melon, 0.5, pos=(0.1 - 0.2 * k, bed_y + 0.85, z), rot=(0, 20 - 35 * k, 0), scale=(1.5, 0.9, 0.95),
               subdivisions=2, seed=k)
    mirrors(m, orange, 1.7)
    wheels(m, cap=orange)
    front_and_back(m)
    chassis(m)
    m.pivot()
    return m


def carro_velho():
    rust = lp.rgb(150, 85, 55)
    rust_light = lp.rgb(196, 112, 56)
    rust_dark = lp.rgb(98, 56, 40)
    m = lp.Model("CarroVelho", limit=lp.CAR_TRIS, view=VIEW, sharp=SHARP)
    top = [((HALF_L, 2.1), 0.7), ((1.9, BELT), 1.8), ((-2.7, BELT + 0.05), 0.6), ((-HALF_L, BELT - 0.1), 0.8)]
    m.slab("Body", rust, lower_body(top, rear_r=0.8, front_r=0.7), 2 * HALF_W, bevel=0.2, material="CorrodedMetal")
    # cabine redonda de carro antigo, sem vidro: o escuro de dentro aparece
    hole = lp.rgb(46, 34, 30)
    cabin(m, rust, [(1.95, BELT - 0.1), (0.4, 3.58), (-1.75, 3.58), (-3.05, BELT - 0.1)], [0, 1.0, 0.95, 0],
          b_pillar=-0.6, window=hole, roof_round=0.3, material="CorrodedMetal")
    # manchas de ferrugem nas portas (placas finas encostadas nos dois lados planos da carroceria, longe dos arcos)
    for k, (zc, yc, w, h, color) in enumerate(((0.75, 1.5, 0.72, 0.36, rust_light), (-0.85, 1.12, 0.6, 0.3, rust_dark),
                                                (-0.2, 1.75, 0.35, 0.18, rust_dark))):
        blob = [(zc + w * math.cos(a) * (1 + 0.18 * math.sin(3 * a + k)), yc + h * math.sin(a) *
                 (1 + 0.15 * math.cos(2 * a + k))) for a in (2 * math.pi * i / 9 for i in range(9))]
        m.slab("Patch", color, blob, 2 * HALF_W + 0.04)
    m.box("Patch", rust_dark, (1.6, 0.05, 0.9), pos=(0.3, 3.61, -0.7), rot=(0, 12, 0))  # remendo no teto
    wheels(m, hub=rust_dark, flat=2)
    front_and_back(m, lamp=hole, bumper=lp.rgb(140, 128, 118), plate=None, bent=True)
    chassis(m)
    m.pivot()
    return m


def viatura():
    """A viatura do posto policial (parte C): o sedã azul-escuro de portas e teto brancos, com o brasão nas portas, o
    quebra-mato na frente e o giroflex no teto (Giroflex_FF2828 e Giroflex_285AFF, um de cada lado: peças só deles, que a tela
    de cada jogador pisca). Até lp.POLICE_CAR_TRIS (1.500) triângulos: menos gomos nas rodas, bordas de um passo e sem os
    retrovisores."""
    navy = lp.rgb(28, 46, 112)
    white = lp.rgb(248, 250, 255)
    m = lp.Model("Viatura", limit=lp.POLICE_CAR_TRIS, view=VIEW, sharp=SHARP)
    m.separate("Giroflex")
    top = [((HALF_L, 2.15), 0.45), ((1.9, BELT), 1.6), ((-2.9, BELT + 0.05), 0.4), ((-HALF_L, BELT + 0.1), 0.5)]
    m.slab("Body", navy, lower_body(top, arch_n=7), 2 * HALF_W, bevel=0.2, segments=1)
    # as portas brancas, entre os arcos das rodas (uma placa um fio mais larga que a carroceria: aparece dos dois lados)
    doors = lp.rounded_outline([(1.78, 0.72), (1.78, BELT - 0.08), (-1.78, BELT - 0.08), (-1.78, 0.72)], 0.22, steps=1)
    m.slab("Body", white, doors, 2 * HALF_W + 0.04, bevel=0.03, segments=1)
    cabin(m, white, [(1.95, BELT - 0.1), (0.5, 3.6), (-1.7, 3.6), (-3.05, BELT - 0.1)], [0, 0.8, 0.7, 0], b_pillar=-0.55,
          light=True)
    # o brasão nas portas: o disco azul-escuro com o miolo dourado
    m.cylinder("Brasao", navy, 2 * HALF_W + 0.08, 0.42, pos=(0, 1.55, 0.05), axis="X", segments=10)
    m.cylinder("Brasao", lp.rgb(255, 200, 61), 2 * HALF_W + 0.12, 0.2, pos=(0, 1.55, 0.05), axis="X", segments=8)
    wheels(m, segments=10, light=True)
    front_and_back(m, bumper_segments=1, lamp_segments=6)
    chassis(m)
    # o quebra-mato preto na frente do para-choque
    bar = lp.rgb(36, 36, 44)
    m.tube("Quebra", bar, [(-1.2, 0.5, HALF_L + 0.32), (-1.2, 1.55, HALF_L + 0.34), (-0.8, 1.85, HALF_L + 0.3),
                           (0.8, 1.85, HALF_L + 0.3), (1.2, 1.55, HALF_L + 0.34), (1.2, 0.5, HALF_L + 0.32)], 0.09, segments=6,
           cap_rings=1)
    # o giroflex: a base escura no teto e as duas luzes redondas, vermelha e azul
    roof_z = -0.6
    m.box("Barra", lp.rgb(40, 40, 50), (3.0, 0.2, 0.7), pos=(0, 3.68, roof_z), bevel=0.08, segments=1)
    for sx, color in ((-1, lp.rgb(255, 40, 40)), (1, lp.rgb(40, 90, 255))):
        m.capsule("Giroflex", color, 0.62, 0.24, pos=(sx * 0.74, 3.94, roof_z), rot=(0, 0, 90), segments=8, rings=2)
    m.pivot()
    return m


def build():
    return [carro_hatch(), carro_seda(), carro_picape(), carro_velho(), viatura()]


if __name__ == "__main__":
    lp.run(build)
