"""
Horizonte do mapa (Task 20, item 7): tudo fica FORA das paredes da borda (|z| > 271, x < -260, x > 2020),
para o fundo não ficar vazio: chão que continua até longe, linhas de árvores, morros, mesas do deserto,
o mar da praia com ilhas, prédios distantes, cordilheira com neve e o vulcão no fim da avenida.

Peças grandes, sem colisão, sem toque, fora das consultas e sem sombra (decor.D com shadow=False).

Fase 3 (Task 10): cada montanha, morro de grama e mesa vira uma âncora dos modelos do Blender (art/blender/Montanhas.py):
MontanhaPedra<k> ou MontanhaNeve<k> (k pela largura/altura mais perto; Neve quando tem ponta), Morro (as de grama) e Mesa,
escala w / 100 e as faixas repintadas pela cor de cada uma. Os blocos continuam embaixo (sem modelo, nada muda). Os morros
em volta do vulcão ficam em blocos dentro da âncora Vulcao (mountain_blocks: âncora não entra em âncora).

Fase 3 (Task 11): os prédios distantes viram âncoras (as torres de vidro do Centro Financeiro o PredioFinanceiro<k>, as
escuras de neon o TorreHorizonte; art/blender/Casas.py) e as árvores e pinheiros distantes, âncoras ArvoreRedonda e Pinheiro
(R-A13), tudo sem Hitbox e na altura da versão em blocos.

Fase 3 (Task 19c): o farol do mar da Praia vira âncora do modelo Farol (art/blender/Construcoes.py; medidas em
structures.py), com a luz que gira.
"""
import math

import buildings
import decor
import props
import structures
from common import MAP, RNG, TERRAIN, ZONE_COLORS
from decor import B, C, D
from common import ghost
from rbxlx import Color, ColorSeq, Inst, NumberRange, NumberSeq
from swap import anchor

EDGE, WEST = 271, 260  # as paredes dos lados (|z|) e a do oeste (-x)
ROCKS = [(98, 108, 138), (90, 100, 132), (106, 112, 142), (94, 104, 128)]  # pedra azulada das montanhas distantes (longe = mais azul)
X0 = MAP["AvenueStartX"]
ZL = MAP["ZoneLength"]
XE = X0 + MAP["AvenueLength"] + 55  # parede leste (2020)
END = XE + 1000  # até onde vai o chão de fora depois dela
TOP = -0.05  # pé das coisas de fora (no nível do terreno)
GROUND_TOP = TERRAIN["Top"] - 0.4  # chão de fora: 0,4 abaixo do terreno (onde os dois se cruzam, o terreno fica por cima)
SEA_TOP = TERRAIN["WaterTop"] - 0.05  # mar de peça depois do fim do mar de terreno (TERRAIN["Far"])
FAR = 1150  # até onde vai o chão de fora, dos lados


def _out(s, edge=EDGE):
    """Distância da borda para uma árvore de escala s ficar inteira do lado de fora da parede."""
    return edge + 2 + 6 * s + RNG.uniform(0, 26)


def _clear(w):
    """Distância da borda para uma montanha de largura w (com o ombro e o giro) ficar inteira do lado de fora."""
    return EDGE + 8 + w * 0.8 + RNG.uniform(0, 90)


def _sk(m, name, cx, cy, cz, sx, sy, sz, color, mat="SmoothPlastic", ry=0.0, exact=False):
    return D(m, name, cx, cy, cz, sx, sy, sz, color, mat, ry, shadow=False, exact=exact)


def _ground(m, x0, x1, z0, z1, color, mat, top=GROUND_TOP):
    """Chão de fora em pedaços de no máximo 2.000 studs (limite de tamanho de peça), topo em `top`."""
    nx = max(1, math.ceil((x1 - x0) / 2000))
    nz = max(1, math.ceil((z1 - z0) / 2000))
    for i in range(nx):
        for j in range(nz):
            a0, a1 = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            b0, b1 = z0 + (z1 - z0) * j / nz, z0 + (z1 - z0) * (j + 1) / nz
            _sk(m, "FarGround", (a0 + a1) / 2, top - 1, (b0 + b1) / 2, a1 - a0, 2, b1 - b0, color, mat)


_COUNT = [0]


def ridge(m, cx, y0, cz, length, width, h, color, mat, ry0, name="Mountain"):
    """Cumeeira (duas cunhas costas com costas) ao longo do eixo X local do giro ry0:
    vista pela ponta é um triângulo de base `width` e altura h."""
    r = math.radians(ry0)
    nz = (math.sin(r), math.cos(r))  # Z local no mundo
    for s in (-1, 1):
        x, z = cx + nz[0] * s * width / 4, cz + nz[1] * s * width / 4
        D(m, name, x, y0 + h / 2, z, length, h, width / 2, color, mat, ry=ry0 if s < 0 else ry0 + 180, cls="WedgePart", shadow=False)


def mountain_blocks(m, cx, cz, w, h, rock, cap=None, face=90.0, mat="Rock"):
    """Montanha baixo-poli em blocos: uma cumeeira grande e um ombro menor ao lado (silhueta em triângulos, de frente para
    `face`, o rumo de onde os jogadores olham) e, com cap, uma ponta da mesma inclinação na cor dada (neve).
    Devolve (y0, ry0, lado): o fundo, o giro da cumeeira e de que lado (+1/-1 no Z local dela) fica o ombro."""
    _COUNT[0] += 1
    y0 = TOP - 1.0 - (_COUNT[0] * 0.01733) % 2.0  # cada montanha com o fundo numa altura só dela (sem faces coincidentes)
    ry0 = face + RNG.uniform(-14, 14)
    length = w * RNG.uniform(0.7, 1.1)
    ridge(m, cx, y0, cz, length, w, h, rock, mat, ry0)
    r = math.radians(ry0)
    side = RNG.choice((-1, 1)) * w * RNG.uniform(0.28, 0.4)
    sx, sz = cx + math.sin(r) * side, cz + math.cos(r) * side
    shade = tuple(min(255, int(v * 1.1)) for v in rock)
    ridge(m, sx + math.cos(r) * w * 0.15, y0 - 0.37, sz - math.sin(r) * w * 0.15, length * 0.8, w * 0.75, h * RNG.uniform(0.5, 0.7), shade, mat,
          ry0 + RNG.uniform(-10, 10))
    if cap:
        k = 0.34
        # a ponta fica 0,05 fora do plano do meio da cumeeira grande (sem faces coincidentes por dentro)
        ridge(m, cx + math.sin(r) * 0.05, y0 + h * (1 - k) + 0.45, cz + math.cos(r) * 0.05, length * 0.92, w * k, h * k, cap,
              "Snow" if cap[0] > 200 else mat, ry0, name="MountainCap")
    return y0, ry0, 1 if side > 0 else -1


# modelos do Blender das montanhas (art/blender/Montanhas.py): largura / altura de cada silhueta e o fator de cor de cada
# faixa (os mesmos números do SHADES de lá): a âncora repinta <Rótulo>_... com a cor da montanha vezes o fator
MOUNTAIN_RATIOS = {1: 1.6, 2: 2.2, 3: 3.0}
MOUNTAIN_SHADES = {"RockLow": 0.72, "Rock": 1.0, "RockHigh": 1.24, "Stone": 0.84}
HILL_SHADES = {"GrassLow": 0.78, "Grass": 1.0, "GrassHigh": 1.2, "Bush": 1.05}
MESA_LABELS = ("SandLow", "Sand", "SandHigh")  # as faixas de baixo para cima (as cores do mesa())


def _shade(color, k):
    return tuple(max(0, min(255, int(round(c * k)))) for c in color)


def mountain_model(w, h, cap=None, mat="Rock"):
    """Qual modelo troca a montanha: Morro (de grama) ou Montanha<Neve|Pedra><k>, k pela largura/altura mais perto."""
    if mat == "Grass":
        return "Morro"
    k = min(MOUNTAIN_RATIOS, key=lambda j: abs(MOUNTAIN_RATIOS[j] - w / h))
    return f"Montanha{'Neve' if cap else 'Pedra'}{k}"


def mountain(m, cx, cz, w, h, rock, cap=None, face=90.0, mat="Rock"):
    """Montanha do horizonte: âncora do modelo do Blender (mountain_model) com a versão em blocos (mountain_blocks) embaixo.
    O modelo tem 100 de largura no X dele: a escala é w / 100 e o giro põe o X cruzando a cumeeira, com o ombro do modelo
    (no +X) do lado do ombro em blocos. As faixas pegam a cor `rock` (e a ponta, a cor `cap`)."""
    holder = Inst("Model", "Mountain")
    m.add(holder)
    y0, ry0, side = mountain_blocks(holder, cx, cz, w, h, rock, cap, face, mat)
    name = mountain_model(w, h, cap, mat)
    shades = HILL_SHADES if name == "Morro" else MOUNTAIN_SHADES
    colors = {label: _shade(rock, k) for label, k in shades.items()}
    if cap and name != "Morro":
        colors["Snow"] = cap
    anchor(holder, name, cx, y0, cz, ry=ry0 - 90 if side > 0 else ry0 + 90, scale=w / 100, colors=colors)
    return holder


def mesa(m, cx, cz, w, h, colors):
    """Mesa do deserto: âncora do modelo Mesa (escala w / 100, faixas nas cores `colors`, de baixo para cima) com a versão
    em blocos embaixo: blocos de arenito em faixas, topo reto."""
    holder = Inst("Model", "Mesa")
    m.add(holder)
    y = y0 = TOP - RNG.uniform(0.6, 2.0)
    ry = RNG.uniform(0, 90)
    d = w * RNG.uniform(0.6, 0.9)
    for i, (k, c) in enumerate(zip((1.0, 0.9, 0.82), colors)):
        sh = h / 3 * (1.1 if i < 2 else 1.0)
        _sk(holder, "Mesa", cx, y + sh / 2, cz, w * k, sh, d * k, c, "Sandstone", ry=ry + i * 4)
        y += h / 3
    anchor(holder, "Mesa", cx, y0, cz, ry=ry, scale=w / 100, colors=dict(zip(MESA_LABELS, colors)))
    return holder


FAR_TREE_K = {"ArvoreRedonda": 11.029, "Pinheiro": 11.0}  # altura dos modelos do Blender na escala 1 (models.json)


def _far_yaw(x, z):
    """Giro fixo pela posição (sem sorteio: o resto do horizonte continua igual)."""
    return (x * 37.0 + z * 11.0) % 360.0


def far_tree(m, x, z, s, leaf):
    """Árvore do horizonte (R-A13): âncora ArvoreRedonda sem Hitbox, na altura da versão em blocos (tronco e copa)."""
    t = Inst("Model", "Tree")
    m.add(t)
    y0 = GROUND_TOP - 0.3  # o tronco entra um pouco no chão de fora (e nos morros de terreno)
    C(t, "FarTrunk", x, y0 + 3 * s, z, 6 * s, 1.6 * s, (100, 72, 48), "Wood", shadow=False)
    if RNG.random() < 0.5:
        B(t, "FarLeaves", x, y0 + 6 * s + 3 * s, z, 8.5 * s, leaf, "LeafyGrass", shadow=False)
        top = 6 * s + 3 * s + 4.25 * s
    else:
        a = 7.5 * s
        _sk(t, "FarLeaves", x, y0 + 6 * s + a * 0.35, z, a, a * 0.9, a, leaf, "LeafyGrass", ry=RNG.uniform(0, 90))
        top = 6 * s + a * 0.8
    anchor(t, "ArvoreRedonda", x, y0, z, ry=_far_yaw(x, z), scale=top / FAR_TREE_K["ArvoreRedonda"])
    return t


def far_pine(m, x, z, s, snow=False):
    """Pinheiro do horizonte (R-A13): âncora Pinheiro sem Hitbox, na altura da versão em blocos."""
    t = Inst("Model", "Tree")
    m.add(t)
    y0 = TOP - RNG.uniform(0.5, 2.0)
    _sk(t, "FarPine", x, y0 + 5 * s, z, 7 * s, 10 * s, 7 * s, (40, 95, 70), "LeafyGrass", ry=RNG.uniform(0, 90))
    _sk(t, "FarPine", x, y0 + 12 * s, z, 4.2 * s, 6 * s, 4.2 * s, (240, 245, 255) if snow else (50, 110, 80),
        "Snow" if snow else "LeafyGrass", ry=RNG.uniform(0, 90))
    anchor(t, "Pinheiro", x, y0, z, ry=_far_yaw(x, z), scale=15 * s / FAR_TREE_K["Pinheiro"])
    return t


# as torres de vidro do Centro Financeiro (a parede, o vidro e o telhado): as vizinhas nunca são da mesma cor
GLASS_TOWERS = (
    ((236, 226, 206), (120, 178, 226), (214, 160, 58)),  # pedra clara com vidro azul e telhado dourado
    ((104, 90, 172), (186, 176, 238), (62, 52, 110)),  # roxa
    ((52, 112, 96), (142, 208, 178), (220, 168, 62)),  # verde-dinheiro
    ((46, 62, 108), (150, 198, 236), (30, 40, 74)),  # azul-marinho
    ((204, 112, 90), (250, 212, 178), (110, 62, 66)),  # tijolo
)


def tower(m, x, z, w, d, h, body, band=None, band_mat="Neon", ry=0.0, roof=None):
    """Prédio distante: corpo e algumas faixas (neon na Cidade Neon, vidro no Centro Financeiro). Âncora sem Hitbox
    (Task 11): as de vidro o PredioFinanceiro<k> (altura/largura mais perto), as outras o TorreHorizonte; escala pela altura,
    frente para a pista, Color_Parede = o corpo, Color_Faixa = a primeira faixa de neon e, nas de vidro, Color_Janela = o vidro e
    Color_Telhado = `roof`."""
    t = Inst("Model", "SkyTower")
    m.add(t)
    y0 = TOP - RNG.uniform(0.6, 3.0)
    _sk(t, "FarTower", x, y0 + h / 2, z, w, h, d, body, "Concrete", ry=ry)
    colors = {"Parede": body}
    if band:
        glass = band_mat == "Glass"  # prédio de vidro: mais faixas e mais grossas (de longe leem como andares)
        fs = (0.2, 0.32, 0.44, 0.56, 0.68, 0.8, 0.9) if glass else (0.3, 0.5, 0.7, 0.88)
        for f in RNG.sample(fs, RNG.randint(4, 6) if glass else RNG.randint(2, 4)):
            bh = RNG.choice((2.0, 3.0, 4.0) if glass else (0.8, 1.2, 2.0))
            c = RNG.choice(band) if isinstance(band, list) else band
            _sk(t, "FarTowerBand", x, TOP + h * f, z, w + 0.4, bh, d + 0.4, c, band_mat, ry=ry, exact=True)
            colors.setdefault("Janela" if glass else "Faixa", c)
    if roof:
        colors["Telhado"] = roof
    if RNG.random() < 0.5:
        _sk(t, "FarTowerTop", x, y0 + h + 2, z, w * 0.5, 4, d * 0.5, roof or tuple(int(c * 0.8) for c in body), "Metal", ry=ry)
    name = buildings.tower_model("glass", w, h) if band_mat == "Glass" else "TorreHorizonte"
    anchor(t, name, x, y0, z, ry=0 if z > 0 else 180, scale=h / buildings.MODELS[name]["body"][1], colors=colors)
    return t


def island(m, x, z, s):
    """Ilha no mar da praia: areia, morrinho verde e coqueiros (a areia começa dentro da água)."""
    y = TERRAIN["WaterTop"] - 0.6  # fundo da areia, embaixo da água
    _sk(m, "IslandSand", x, y + 0.8, z, 46 * s, 1.6, 34 * s, (240, 220, 160), "Sand", ry=RNG.uniform(0, 90))
    _sk(m, "IslandHill", x + 4 * s, y + 3.1 * s, z, 22 * s, 5 * s, 18 * s, (90, 160, 80), "Grass", ry=RNG.uniform(0, 90))
    for k in range(3):
        a = k * 2.1 + RNG.uniform(0, 0.5)
        decor.palm(m, x + 13 * s * math.cos(a), z + 9 * s * math.sin(a), y + 1.4 * s, s * RNG.uniform(1.6, 2.0), far=True)


def lighthouse(m, x, z):
    """Farol no mar da Praia: a pedra, a torre listrada, a lanterna e o teto. Fase 3 (Task 19c): âncora do modelo Farol
    (structures.py) girada como a pedra, com a luz (Luz) que gira (Spin) e o vidro da lanterna (Alpha_Vidro); sem Hitbox
    (fora dos muros)."""
    holder = Inst("Model", "Lighthouse")
    y = TERRAIN["WaterTop"] - 0.6  # a pedra começa dentro da água
    _sk(holder, "LighthouseRock", x, y + 2.5, z, 26, 5, 22, (120, 115, 110), "Rock", ry=structures.LIGHTHOUSE["ry"])
    for i, c in enumerate(((245, 245, 245), (220, 60, 50), (245, 245, 245), (220, 60, 50))):
        C(holder, "Lighthouse", x, y + 5 + i * 7 + 3.5, z, 7, 9 - i * 0.8, c, exact=True, shadow=False)
    C(holder, "LighthouseLamp", x, y + 5 + 28 + 2, z, 4, 5, (255, 230, 150), "Neon", exact=True, shadow=False)
    C(holder, "LighthouseRoof", x, y + 5 + 28 + 5, z, 2, 6.5, (220, 60, 50), exact=True, shadow=False)
    props.structure_anchor(holder, m, "Farol", x, y, z, ry=structures.LIGHTHOUSE["ry"])


def volcano(parent, cx, cz, base, h):
    """Vulcão no fim da avenida: âncora `Vulcao` (ry 0: os rios de lava olham para -X, para a avenida) que embrulha o cone
    em degraus (cilindros), as pedras em volta da base (6 morros), a borda, a cratera de lava (neon) e os rios de lava.
    A fumaça e as faíscas (VolcanoSmoke) ficam fora do Model, na cratera, porque o Swaps esconde o que está dentro dele."""
    m = Inst("Model", "Volcano")
    anchor(m, "Vulcao", cx, TOP, cz)
    parent.add(m)
    rock = ZONE_COLORS[8][0]
    lava = ZONE_COLORS[8][1]
    steps = 16  # degraus baixos: de longe o cone fica liso
    for i in range(steps):
        d = base * (1 - i * 0.055)
        sh = h / steps
        c = tuple(int(v * (1.0 + 0.044 * i)) for v in (66, 44, 42))
        C(m, "Volcano", cx + RNG.uniform(-6, 6), TOP - 1 + sh * i + sh / 2 + 0.5, cz + RNG.uniform(-6, 6), sh + 1, d, c, "Slate", shadow=False)
    for k in range(6):
        a = k * 2 * math.pi / 6 + RNG.uniform(-0.3, 0.3)
        r = base * RNG.uniform(0.42, 0.5)
        mountain_blocks(m, cx + r * math.cos(a), cz + r * math.sin(a), RNG.uniform(140, 200), RNG.uniform(60, 120), (74, 52, 48), face=0, mat="Slate")
    top = TOP - 1 + h
    C(m, "VolcanoRim", cx, top + 4, cz, 8, base * (1 - steps * 0.055) * 0.95, rock, "Slate", shadow=False)
    C(m, "Lava", cx, top + 8.2, cz, 0.6, base * (1 - steps * 0.055) * 0.7, lava, "Neon", exact=True, shadow=False)
    for k in range(4):
        a = math.radians(30 + k * 85 + RNG.uniform(-10, 10))
        for j in range(3):
            r = base * (0.14 + j * 0.1)
            y = top - j * (h / steps) * 1.6
            _sk(m, "LavaFlow", cx + r * math.cos(a), y, cz + r * math.sin(a), 16 - j * 2.5, 4, 30, lava, "Neon",
                ry=-math.degrees(a) + 90, exact=True)
    smoke = ghost(parent, "VolcanoSmoke", cx, top + 10, cz, 4, 4, 4, CastShadow=False)
    smoke.add(
        Inst("ParticleEmitter", "Smoke", Rate=6.0, Lifetime=NumberRange(8, 12), Speed=NumberRange(10, 18),
             Size=NumberSeq((0, 30), (1, 80)), Transparency=NumberSeq((0, 0.35), (0.7, 0.6), (1, 1)),
             Color=ColorSeq((0, Color.rgb(95, 90, 90)), (1, Color.rgb(150, 145, 145))), LightEmission=0.0, LockedToPart=False),
        Inst("ParticleEmitter", "Sparks", Rate=20.0, Lifetime=NumberRange(1.5, 2.5), Speed=NumberRange(10, 18),
             Size=NumberSeq((0, 2), (1, 0)), Transparency=NumberSeq((0, 0), (1, 1)),
             Color=ColorSeq((0, Color.rgb(255, 150, 40)), (1, Color.rgb(255, 90, 30))), LightEmission=1.0, LockedToPart=False),
    )


# ------------------------------------------------------------------ por faixa (norte e sul)

def side_band(m, side):
    """Fundo de um lado da avenida (side = -1 norte, +1 sul), zona por zona."""
    s = side
    # chão de fora por bioma
    segs = [(-1250, X0, (95, 150, 80), "Grass")]
    for n in range(1, 9):
        pal = ZONE_COLORS[n]
        x0 = X0 + ZL * (n - 1)
        x1 = x0 + ZL if n < 8 else XE
        floor = {1: ((96, 170, 80), "Grass"), 2: ((40, 175, 190), "SmoothPlastic"), 3: (pal[0], "Sand"), 4: ((34, 34, 46), "Asphalt"),
                 5: (pal[0], "Grass"), 6: ((120, 128, 140), "Concrete"), 7: ((235, 240, 250), "Snow"), 8: ((60, 40, 38), "Slate")}[n]
        segs.append((x0, x1, *floor))
    segs.append((XE, END, (55, 38, 36), "Slate"))
    for x0, x1, c, mat in segs:
        if mat == "SmoothPlastic":  # Praia: o mar é terreno (água de verdade) até TERRAIN["Far"]; daí até o horizonte, peça
            z0, z1 = (TERRAIN["Far"], FAR) if s > 0 else (-FAR, -TERRAIN["Far"])
            _ground(m, x0, x1, z0, z1, c, mat, top=SEA_TOP)
            continue
        z0, z1 = (EDGE, FAR) if s > 0 else (-FAR, -EDGE)
        _ground(m, x0, x1, z0, z1, c, mat)

    def zx(n, a=0.1, b=0.9):
        x0 = X0 + ZL * (n - 1)
        return RNG.uniform(x0 + ZL * a, x0 + ZL * b)

    # oeste da avenida (atrás da praça, dos lados): árvores e morros verdes
    for k in range(9):
        x = -240 + k * 32 + RNG.uniform(-6, 6)
        far_tree(m, x, s * _out(sc := RNG.uniform(2.2, 3.0)), sc, RNG.choice(decor.LEAF))
    for k in range(3):
        w = RNG.uniform(110, 150)
        mountain(m, -200 + k * 110 + RNG.uniform(-20, 20), s * _clear(w), w, RNG.uniform(40, 70), (80, 140, 70), mat="Grass")
    # 1 Bairro: árvores e morros verdes
    for k in range(8):
        far_tree(m, X0 + 15 + k * ZL / 8 + RNG.uniform(-5, 5), s * _out(sc := RNG.uniform(2.2, 3.2)), sc, RNG.choice(decor.LEAF))
    for k in range(2):
        w = RNG.uniform(120, 170)
        mountain(m, zx(1, 0.2 + k * 0.5, 0.3 + k * 0.5), s * _clear(w), w, RNG.uniform(45, 80), (85, 150, 75), mat="Grass")
    # 2 Praia: mar até o horizonte, ilhas e farol
    island(m, zx(2, 0.15, 0.45), s * (EDGE + RNG.uniform(80, 160)), RNG.uniform(0.9, 1.2))
    if s > 0:
        lighthouse(m, zx(2, 0.65, 0.85), s * (EDGE + 70))
    else:
        island(m, zx(2, 0.6, 0.9), s * (EDGE + RNG.uniform(120, 210)), RNG.uniform(0.8, 1.0))
    # 3 Deserto: mesas em faixas de arenito
    pal3 = [(205, 120, 75), (225, 140, 80), (240, 165, 95)]
    for k in range(4):
        w = RNG.uniform(50, 80)
        mesa(m, zx(3, 0.05 + k * 0.23, 0.2 + k * 0.23), s * (EDGE + 4 + w * 0.75 + RNG.uniform(0, 110)), w, RNG.uniform(30, 60), pal3)
    # 4 Cidade Neon: prédios escuros com faixas de neon
    neon = ZONE_COLORS[4][1:]
    for k in range(9):
        tower(m, X0 + ZL * 3 + 14 + k * 26 + RNG.uniform(-3, 3), s * (EDGE + RNG.uniform(40, 160)), RNG.uniform(18, 30), RNG.uniform(18, 30),
              RNG.uniform(45, 100), (36, 34, 52), band=neon)
    # 5 Bairro Nobre: morros verdes e ciprestes
    for k in range(8):
        x = X0 + ZL * 4 + 15 + k * ZL / 8 + RNG.uniform(-5, 5)
        far_tree(m, x, s * _out(sc := RNG.uniform(2.2, 3.0)), sc, (40, 105, 55))
    for k in range(2):
        w = RNG.uniform(120, 160)
        mountain(m, zx(5, 0.2 + k * 0.5, 0.3 + k * 0.5), s * _clear(w), w, RNG.uniform(50, 75), (50, 110, 60), mat="Grass")
    # 6 Centro Financeiro: prédios de vidro, cada um de uma cor
    for k in range(7):
        body, glass, roof = GLASS_TOWERS[(k + (0 if s < 0 else 2)) % len(GLASS_TOWERS)]
        tower(m, X0 + ZL * 5 + 18 + k * 34 + RNG.uniform(-4, 4), s * (EDGE + RNG.uniform(30, 140)), RNG.uniform(22, 34), RNG.uniform(22, 34),
              RNG.uniform(90, 200), body, band=glass, band_mat="Glass", roof=roof)
    # 7 Montanha Nevada: pinheiros e montanhas com neve
    for k in range(7):
        far_pine(m, X0 + ZL * 6 + 18 + k * 34 + RNG.uniform(-6, 6), s * _out(sc := RNG.uniform(2.0, 2.8)), sc, snow=True)
    for k in range(2):
        w = RNG.uniform(180, 240)
        mountain(m, zx(7, 0.2 + k * 0.5, 0.3 + k * 0.5), s * _clear(w), w, RNG.uniform(110, 160), (120, 135, 165), cap=(240, 245, 255))
    # 8 Vulcão: rochas escuras
    for k in range(2):
        w = RNG.uniform(140, 190)
        mountain(m, zx(8, 0.2 + k * 0.5, 0.3 + k * 0.5), s * _clear(w), w, RNG.uniform(80, 130), (70, 48, 44), cap=(150, 60, 40), mat="Slate")
    # cordilheira bem longe, ao longo de tudo (o recorte do horizonte)
    x = -260
    while x < END - 200:
        w = RNG.uniform(290, 420)
        snowy = x > X0 + ZL * 4
        mountain(m, x + w / 2, s * RNG.uniform(620, 820), w, RNG.uniform(140, 230) * (1.25 if snowy else 1.0), RNG.choice(ROCKS),
                 cap=(240, 245, 255) if (snowy or RNG.random() < 0.6) else None)
        x += w * RNG.uniform(0.85, 1.0)


def west_band(m):
    """Atrás das bases (x < -260): árvores, morros e montanhas (o chão dos cantos é das faixas norte e sul)."""
    _ground(m, -1250, -WEST, -EDGE, EDGE, (90, 145, 78), "Grass")
    for k in range(20):
        z = -250 + k * 26.5 + RNG.uniform(-5, 5)
        far_tree(m, -_out(sc := RNG.uniform(2.3, 3.2), WEST), z, sc, RNG.choice(decor.LEAF))
    for k in range(5):
        mountain(m, RNG.uniform(-420, -500), -280 + k * 140 + RNG.uniform(-20, 20), RNG.uniform(130, 170), RNG.uniform(40, 70), (80, 140, 72), face=0, mat="Grass")
    z = -1000
    while z < 1000:
        w = RNG.uniform(240, 340)
        mountain(m, RNG.uniform(-640, -780), z + w / 2, w, RNG.uniform(150, 240), RNG.choice(ROCKS), cap=(240, 245, 255) if RNG.random() < 0.6 else None, face=0)
        z += w * RNG.uniform(0.7, 0.9)


def east_band(m):
    """Depois do fim da avenida (x > 2020): o vulcão grande no eixo da pista, ladeado por montanhas."""
    _ground(m, XE, END, -EDGE, EDGE, (55, 38, 36), "Slate")
    volcano(m, XE + 450, 0, 620, 330)
    for k, z in enumerate((-560, -330, 330, 560)):
        mountain(m, XE + RNG.uniform(250, 400), z + RNG.uniform(-40, 40), RNG.uniform(260, 340), RNG.uniform(180, 260), (90, 70, 70), cap=(150, 60, 40) if k % 2 else (240, 245, 255), face=0, mat="Slate")
    for k in range(6):
        mountain(m, XE + RNG.uniform(100, 170), -230 + k * 92, RNG.uniform(60, 90), RNG.uniform(25, 45), (65, 45, 42), face=0, mat="Slate")


def build_skyline():
    _COUNT[0] = 0
    m = Inst("Model", "Skyline")
    for side in (-1, 1):
        side_band(m, side)
    west_band(m)
    east_band(m)
    return m
