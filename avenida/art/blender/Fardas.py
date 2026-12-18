"""Peças da farda dos seguranças (fase 3, parte C, Task 7; spec C.1): cada peça é um modelo do Blender que a Task 8 solda num
membro do R15 do segurança (GuardBody), por cima da roupa de hoje.

  Policial (Posto e a patrulha)  Quepe (com o distintivo dourado), Distintivo, Radio e Cassetete
  Tropa de choque (Eletrônicos)  Capacete (com a viseira escura) e ColetePolicia (preto)
  Agente do FBI (Joalheria)      ColeteFBI (azul), Oculos e Ponto
  Pasteleiro (Pastelaria)        ChapeuChef e Avental
  Salva-vidas (Quiosque)         Apito e Boia

Cada peça é desenhada no frame do membro em que encosta, no tamanho de um R15 padrão (R15: cabeça de 1,2 x 1,2 x 1,2, tronco
de 2 x 1,6 x 1, mão de 1 x 0,3 x 1; o centro do membro na origem, a frente para -Z e a direita do boneco para +X), e depois
movida para a Pivot ficar na origem, no ponto onde ela encosta no membro (ATTACH):
  - na cabeça: o quepe, o capacete e o chapéu no topo; os óculos na frente do rosto, na altura dos olhos; o ponto no lado
    direito, na orelha;
  - no tronco: o colete no meio (ele veste o tronco inteiro); o distintivo (peito esquerdo), o rádio (peito direito) e o
    avental na frente; o apito no pescoço (o topo do tronco); a boia nas costas;
  - na mão direita: o cassetete, a pega no meio da mão e a ponta para a frente (-Z).
O models.json grava o tamanho de cada peça e o "attach" (o membro, o ponto da Pivot no frame dele e o tamanho do membro do R15
padrão): a Task 8 põe a Pivot nesse ponto do membro de cada segurança e escala a peça pelo tamanho do membro dele.

Estilo dos bichinhos (sem quina viva): cápsulas, cúpulas, tornos de perfil redondo e caixas e placas de borda arredondada, com
sombra lisa até lp.ORGANIC_ANGLE; nenhuma aresta vira mais que isso. Até lp.GEAR_TRIS (400) triângulos por peça. As letras do
colete (POLÍCIA, FBI) não estão no modelo: são texto do jogo por cima dele (Task 8).

O boneco R15 (boneco, vestir e GUARDAS) só existe para a foto 42_fardas (avenida/tools/preview/folhas_fase3.py): não está no
build() nem vira modelo do jogo.

Rodar: python3 avenida/art/blender/build_all.py Fardas"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import lowpoly as lp  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

VIEW = (0.9, 0.55, -1.3)  # a prévia: da frente, de lado e um pouco de cima
SHARP = lp.ORGANIC_ANGLE

# o R15 padrão (escala 1): o tamanho de cada membro em que uma peça encosta
R15 = {"Head": (1.2, 1.2, 1.2), "UpperTorso": (2.0, 1.6, 1.0), "RightHand": (1.0, 0.3, 1.0)}
HEAD_R = 0.6  # a cabeça do R15 é um cilindro de cantos redondos: raio 0,6, de y -0,6 a 0,6
EYE_Y = 0.12  # a altura dos olhos no rosto do R15 (o decal padrão)

# peça -> (membro, ponto da Pivot no frame do membro)
ATTACH = {
    "Quepe": ("Head", (0.0, 0.6, 0.0)),
    "Capacete": ("Head", (0.0, 0.6, 0.0)),
    "ChapeuChef": ("Head", (0.0, 0.6, 0.0)),
    "Oculos": ("Head", (0.0, EYE_Y, -0.6)),
    "Ponto": ("Head", (0.6, 0.0, 0.0)),
    "ColetePolicia": ("UpperTorso", (0.0, 0.0, 0.0)),
    "ColeteFBI": ("UpperTorso", (0.0, 0.0, 0.0)),
    "Distintivo": ("UpperTorso", (-0.5, 0.36, -0.5)),
    "Radio": ("UpperTorso", (0.5, 0.26, -0.5)),
    "Avental": ("UpperTorso", (0.0, 0.0, -0.5)),
    "Apito": ("UpperTorso", (0.0, 0.8, 0.0)),
    "Boia": ("UpperTorso", (0.0, 0.0, 0.5)),
    "Cassetete": ("RightHand", (0.0, 0.0, 0.0)),
}

# as cores (as do Config.GuardLook de hoje onde já existem)
GOLD = lp.rgb(255, 200, 61)  # Config.GuardLook.Gold: distintivos
DARK = lp.rgb(34, 36, 44)  # Config.GuardLook.Dark: rádio, ponto
NAVY = lp.rgb(30, 44, 92)  # azul-marinho da polícia (o boné do Posto de hoje)
BLACK = lp.rgb(26, 26, 32)
INK = lp.rgb(18, 18, 24)
WHITE = lp.rgb(250, 250, 250)
SHINE = lp.rgb(235, 245, 255)  # o brilho dos óculos e da viseira


# ---------------------------------------------------------------------------
# formas
# ---------------------------------------------------------------------------

def shape_plate(bm, surface, nu, nv, thickness, widths=None, rim=2):
    """Placa curva de espessura `thickness` e borda redonda: a grade (nu x nv quadrados) na superfície surface(u, v) -> (x, y,
    z), com u e v de 0 a 1, é a face de fora; a de dentro fica `thickness` para dentro (contra a normal); a borda é meia-volta
    em rim + 1 passos (rim 2: 60 graus cada). widths(v): a fração do u usada na linha v (menor em cima e embaixo: os cantos
    redondos). A normal de fora é du x dv: a superfície deve crescer em u para a direita de quem olha de fora."""
    def at(u, v):
        w = widths(v) if widths else 1.0
        return Vector(surface(0.5 + (u - 0.5) * w, v))

    grid = [[at(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]

    def normal(i, j):
        i0, i1 = max(i - 1, 0), min(i + 1, nu)
        j0, j1 = max(j - 1, 0), min(j + 1, nv)
        du = grid[j][i1] - grid[j][i0]
        dv = grid[j1][i] - grid[j0][i]
        return du.cross(dv).normalized()

    normals = [[normal(i, j) for i in range(nu + 1)] for j in range(nv + 1)]
    outer = [[bm.verts.new(grid[j][i]) for i in range(nu + 1)] for j in range(nv + 1)]
    inner = [[bm.verts.new(grid[j][i] - normals[j][i] * thickness) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i + 1], inner[j][i + 1]))
    # a borda: o laço dos vértices da beira (de baixo, da direita, de cima, da esquerda), da face de fora até a de dentro
    loop = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + \
           [(0, j) for j in range(nv, 0, -1)]
    cu, cv = nu / 2, nv / 2
    rings = [[outer[j][i] for i, j in loop]]
    for k in range(1, rim + 1):
        a = math.pi * k / (rim + 1)
        ring = []
        for i, j in loop:
            p, n = grid[j][i], normals[j][i]
            # para fora da placa, no plano dela: do meio da grade para a beira
            ii, jj = min(max(round(i + (0 if i == cu else (1 if i < cu else -1))), 0), nu), \
                min(max(round(j + (0 if j == cv else (1 if j < cv else -1))), 0), nv)
            if i in (0, nu) and j in (0, nv):
                ii, jj = (1 if i == 0 else nu - 1), (1 if j == 0 else nv - 1)
            out = p - grid[jj][ii]
            out = (out - n * out.dot(n)).normalized()
            mid = p - n * thickness / 2
            ring.append(bm.verts.new(mid + (thickness / 2) * (math.cos(a) * n + math.sin(a) * out)))
        rings.append(ring)
    rings.append([inner[j][i] for i, j in loop])
    m = len(loop)
    for a, b in zip(rings, rings[1:]):
        for k in range(m):
            k2 = (k + 1) % m
            bm.faces.new((a[k2], a[k], b[k], b[k2]))


def shape_lobed_lathe(bm, profile, segments, lobes, depth, from_y):
    """Torno (lp.shape_lathe) com gomos: acima de from_y o raio ondula em `lobes` gomos, `depth` (fração do raio) para dentro
    e para fora, crescendo de 0 em from_y até cheio 0,25 acima (o chapéu de cozinheiro fofo)."""
    lp.shape_lathe(bm, profile, segments)
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.z)
        if r < 1e-6 or v.co.y <= from_y:
            continue
        k = min(1.0, (v.co.y - from_y) / 0.25)
        a = math.atan2(v.co.z, v.co.x)
        f = 1 + depth * k * math.cos(lobes * a)
        v.co.x *= f
        v.co.z *= f


def cylinder_patch(radius, a0, a1, y0, y1, bulge=0.0, center=(0, 0, 0)):
    """A superfície de um pedaço de cilindro em pé (eixo Y por `center`), de frente para -Z: ângulo de a0 a a1 (graus, 0 é a
    frente; positivo para +X) e altura de y0 a y1, estufando `bulge` no meio da altura (para surface de shape_plate: o u cresce
    para +X, o v para cima)."""
    cx, _, cz = center

    def surface(u, v):
        a = math.radians(a0 + (a1 - a0) * u)
        r = radius + bulge * math.sin(math.pi * v)
        return (cx + r * math.sin(a), y0 + (y1 - y0) * v, cz - r * math.cos(a))

    return surface


# de onde a prévia de cada peça olha (o padrão é VIEW): a boia de trás, o ponto do lado direito, o cassetete de lado
VIEWS = {"Boia": (-0.9, 0.5, 1.3), "Ponto": (1.4, 0.3, -0.45), "Cassetete": (1.3, 0.7, -0.7), "Oculos": (0.6, 0.35, -1.4),
         "Apito": (0.5, 0.35, -1.4), "Avental": (0.6, 0.35, -1.4)}


def model(name):
    return lp.Model(name, limit=lp.GEAR_TRIS, view=VIEWS.get(name, VIEW), sharp=SHARP)


def finish(m):
    """Move tudo (desenhado no frame do membro) para a Pivot ficar na origem, no ponto ATTACH do membro, e grava o attach."""
    part, point = ATTACH[m.name]
    shift = Matrix.Translation(-Vector(point))
    for g in m.groups.values():
        bmesh.ops.transform(g["bm"], matrix=shift, verts=g["bm"].verts)
    m.attach(part, point, R15[part])
    m.pivot()
    return m


def band_profile(r, y0, y1, lip=0.03):
    """Perfil (raio, y) da faixa de um chapéu em volta da cabeça, de baixo para cima: as bordas dobram em dois passos de 45 graus
    (sem quina) e as tampas do torno ficam dentro da cabeça e embaixo do que vai em cima."""
    return [(r - lip, y0), (r, y0 + lip), (r, y1 - lip), (r - lip, y1)]


# ---------------------------------------------------------------------------
# cabeça
# ---------------------------------------------------------------------------

def quepe():
    """Quepe da polícia: faixa preta, copa azul-marinho larga e fofa, aba preta inclinada, cordão e distintivo dourados."""
    m = model("Quepe")
    band = lp.rgb(24, 24, 32)
    m.lathe("Faixa", band, band_profile(0.675, 0.2, 0.46), segments=10)
    crown = [(0.62, 0.42), (0.72, 0.48), (0.82, 0.62), (0.76, 0.78), (0.48, 0.87), (0.0, 0.89)]
    m.lathe("Copa", NAVY, crown, segments=12)
    # a aba: meia-elipse na frente (a borda de trás escondida dentro da faixa), inclinada para baixo
    arc = [(0.62 * math.cos(math.radians(a)), -0.32 - 0.7 * math.sin(math.radians(a))) for a in range(0, 181, 36)]
    brim = lp.rounded_outline(arc, [0.07] + [0.0] * 4 + [0.07], steps=2)
    m.slab("Aba", band, brim, 0.07, pos=(0, 0.25, 0), rot=(-14, 0, 0), plane="XZ", bevel=0.028, segments=1)
    # o cordão dourado na frente da faixa
    cord = [(0.69 * math.sin(math.radians(a)), 0.3, -0.69 * math.cos(math.radians(a))) for a in (-48, 0, 48)]
    m.tube("Cordao", GOLD, cord, 0.03, segments=6, cap_rings=1)
    # o distintivo: escudo dourado na frente da copa, deitado como ela
    shield = lp.rounded_outline([(-0.12, 0.09), (0.12, 0.09), (0.11, -0.04), (0.0, -0.13), (-0.11, -0.04)],
                                [0.035, 0.035, 0.05, 0.05, 0.05], steps=1)
    m.slab("Distintivo", GOLD, shield, 0.05, pos=(0, 0.58, -0.79), rot=(-24, 0, 0), plane="XY", bevel=0.018, segments=1,
           material="Metal")
    return finish(m)


def capacete():
    """Capacete da tropa de choque: casco preto redondo até as orelhas, viseira escura curva na frente do rosto inteiro (do
    sobrolho ao queixo) com um brilho, e as duas dobradiças."""
    m = model("Capacete")
    shell = [(0.62, -0.15), (0.72, -0.14), (0.765, -0.08), (0.775, 0.1), (0.75, 0.4), (0.64, 0.68), (0.4, 0.86), (0.0, 0.91)]
    m.lathe("Casco", BLACK, shell, segments=10)

    def widths(v):
        return 0.76 if v in (0.0, 1.0) else 1.0

    m.add("Viseira", lp.rgb(46, 58, 86), shape_plate, None, surface=cylinder_patch(0.83, -72, 72, -0.64, 0.46, bulge=0.06),
          nu=6, nv=2, thickness=0.05, widths=widths, rim=2, material="Glass")
    # o brilho na viseira: um risco claro deitado nela, do lado esquerdo de quem olha
    a = math.radians(-30)
    m.capsule("Brilho", SHINE, 0.2, 0.028, pos=(0.89 * math.sin(a), 0.16, -0.89 * math.cos(a)), rot=(0, -30, 62),
              segments=6, rings=1)
    for s in (-1, 1):
        m.sphere("Dobradica", lp.rgb(70, 74, 88), 0.08, pos=(s * 0.79, 0.3, -0.12), segments=6, rings=4)
    return finish(m)


def chapeu_chef():
    """Chapéu de cozinheiro: a faixa em volta da cabeça e o alto fofo, de gomos, que abre em cima como um cogumelo."""
    m = model("ChapeuChef")
    m.lathe("Faixa", lp.rgb(236, 236, 242), band_profile(0.68, 0.16, 0.52, lip=0.035), segments=10)
    puff = [(0.6, 0.5), (0.66, 0.62), (0.78, 0.86), (0.95, 1.08), (1.0, 1.26), (0.9, 1.46), (0.62, 1.6), (0.28, 1.67),
            (0.0, 1.69)]
    m.add("Chapeu", lp.rgb(255, 255, 255), shape_lobed_lathe, None, profile=puff, segments=18, lobes=6, depth=0.07,
          from_y=0.7)
    return finish(m)


def oculos():
    """Óculos escuros do agente: duas lentes pretas redondinhas com um brilho em cada, a ponte e as hastes pelos lados da
    cabeça até a orelha."""
    m = model("Oculos")
    lens = lp.rounded_outline([(-0.22, 0.13), (0.22, 0.13), (0.2, -0.13), (-0.2, -0.13)], [0.09, 0.09, 0.12, 0.12],
                              steps=1)
    for s in (-1, 1):
        x = s * 0.29
        m.slab("Lente", INK, lens, 0.06, pos=(x, EYE_Y, -0.655), rot=(0, s * -12, 0), plane="XY", bevel=0.024, segments=1,
               material="Glass")
        m.capsule("Brilho", SHINE, 0.06, 0.026, pos=(x - 0.09, EYE_Y + 0.055, -0.69), rot=(0, 0, -55), segments=6, rings=1)
        # a haste: da ponta de fora da lente para trás, pelo lado da cabeça, e desce atrás da orelha
        m.tube("Armacao", INK, [(s * 0.5, EYE_Y + 0.06, -0.6), (s * 0.645, EYE_Y + 0.05, -0.15), (s * 0.62, EYE_Y - 0.06, 0.2)],
               0.032, segments=6, cap_rings=1)
    m.tube("Armacao", INK, [(-0.09, EYE_Y + 0.07, -0.672), (0.0, EYE_Y + 0.1, -0.68), (0.09, EYE_Y + 0.07, -0.672)], 0.03,
           segments=6, cap_rings=1)
    return finish(m)


def ponto():
    """Ponto eletrônico no ouvido direito: o fone redondo e o fio claro descendo por trás até a gola."""
    m = model("Ponto")
    m.sphere("Fone", DARK, 0.1, pos=(0.66, 0.0, 0.05), scale=(0.75, 1.0, 1.0), segments=10, rings=5)
    m.tube("Fio", lp.rgb(196, 214, 228), [(0.68, -0.07, 0.1), (0.68, -0.25, 0.2), (0.62, -0.48, 0.3), (0.52, -0.72, 0.4),
                                          (0.44, -0.86, 0.44)], 0.026, segments=6, cap_rings=2)
    return finish(m)


# ---------------------------------------------------------------------------
# tronco
# ---------------------------------------------------------------------------

VEST_FRONT = -0.59  # a frente do colete (o tronco do R15 tem a frente em -0,5): o peito fica liso para o texto do jogo


def colete(name, body, detail, riot):
    """Colete por cima da camisa: o corpo (do fundo do tronco até o peito; os ombros e a gola da camisa aparecem), as alças
    nos ombros e os bolsos embaixo, na frente. O peito fica liso, para o texto do jogo (POLÍCIA, FBI). riot: as ombreiras
    redondas da tropa de choque; sem: as tiras de velcro dos lados (o do FBI)."""
    m = model(name)
    m.box("Colete", body, (2.16, 1.36, 1.18), pos=(0, -0.13, 0), bevel=0.22, segments=1)
    for s in (-1, 1):
        m.box("Colete", body, (0.5, 0.22, 1.16), pos=(s * 0.55, 0.69, 0), bevel=0.09, segments=1)
    for x in ((-0.45, 0.45) if riot else (-0.6, 0.0, 0.6)):
        m.box("Bolso", detail, (0.44, 0.34, 0.16), pos=(x, -0.52, VEST_FRONT - 0.05), bevel=0.06, segments=1)
    if riot:
        for s in (-1, 1):
            m.sphere("Ombreira", body, 0.5, pos=(s * 1.18, 0.7, 0), rot=(0, 0, s * -18), scale=(0.95, 0.55, 1.1),
                     segments=8, rings=5)
    else:
        for s in (-1, 1):
            m.box("Velcro", detail, (0.12, 0.6, 0.9), pos=(s * 1.08, -0.36, 0), bevel=0.04, segments=1)
    return finish(m)


def colete_policia():
    return colete("ColetePolicia", lp.rgb(30, 30, 36), lp.rgb(58, 60, 70), riot=True)


def colete_fbi():
    return colete("ColeteFBI", lp.rgb(40, 76, 170), lp.rgb(26, 50, 120), riot=False)


def distintivo():
    """Distintivo do peito: escudo dourado com o miolo azul e o botão dourado no meio."""
    m = model("Distintivo")
    x0, y0 = ATTACH["Distintivo"][1][:2]
    shield = lp.rounded_outline([(-0.17, 0.17), (0.17, 0.17), (0.16, -0.05), (0.0, -0.21), (-0.16, -0.05)],
                                [0.06, 0.06, 0.08, 0.1, 0.08], steps=2)
    m.slab("Escudo", GOLD, shield, 0.06, pos=(x0, y0, -0.53), plane="XY", bevel=0.02, segments=1, material="Metal")
    m.sphere("Miolo", lp.rgb(40, 70, 160), 0.1, pos=(x0, y0 + 0.01, -0.562), scale=(1, 1, 0.42), segments=10, rings=5)
    m.sphere("Escudo", GOLD, 0.045, pos=(x0, y0 + 0.01, -0.6), segments=6, rings=4, material="Metal")
    return finish(m)


def radio():
    """Rádio no peito direito: a caixa escura redonda, a antena, o botão e a luzinha verde, e a grade do alto-falante."""
    m = model("Radio")
    x0, y0 = ATTACH["Radio"][1][:2]
    m.box("Radio", DARK, (0.34, 0.5, 0.17), pos=(x0, y0 - 0.06, -0.585), bevel=0.07, segments=1)
    m.capsule("Antena", INK, 0.22, 0.04, pos=(x0 + 0.08, y0 + 0.32, -0.585), segments=6, rings=2)
    m.sphere("Antena", INK, 0.055, pos=(x0 - 0.07, y0 + 0.21, -0.585), segments=6, rings=4)
    m.sphere("Luz", lp.rgb(70, 230, 100), 0.03, pos=(x0 - 0.07, y0 + 0.1, -0.67), segments=6, rings=4, material="Neon")
    for k in range(3):
        m.capsule("Grade", lp.rgb(78, 80, 94), 0.14, 0.022, pos=(x0 + 0.02, y0 - 0.02 - 0.08 * k, -0.668), rot=(0, 0, 90),
                  segments=6, rings=1)
    return finish(m)


def avental():
    """Avental do pasteleiro, cor de pastel: o peito e a saia até as coxas, a alça do pescoço, a tira da cintura com o laço
    atrás e um pastel desenhado no peito."""
    m = model("Avental")
    apron = lp.rgb(255, 214, 120)
    outline = lp.rounded_outline([(-0.42, 0.52), (0.42, 0.52), (0.95, -0.85), (0.98, -1.98), (-0.98, -1.98), (-0.95, -0.85)],
                                 [0.1, 0.1, 0.3, 0.18, 0.18, 0.3], steps=1)
    m.slab("Avental", apron, outline, 0.07, pos=(0, 0, -0.56), plane="XY", bevel=0.03, segments=1)
    for s in (-1, 1):
        m.tube("Avental", apron, [(s * 0.34, 0.48, -0.585), (s * 0.42, 0.84, -0.3)], 0.045, segments=6, cap_rings=1)
    side = [(0.62, -0.585), (0.95, -0.48), (1.07, -0.15), (1.0, 0.3), (0.5, 0.58)]
    tie = [(-x, -0.72, z) for x, z in side] + [(x, -0.72, z) for x, z in reversed(side)]
    m.tube("Avental", apron, tie, 0.045, segments=6, cap_rings=1)
    for s in (-1, 1):  # o laço atrás
        m.capsule("Avental", apron, 0.16, 0.08, pos=(s * 0.14, -0.7, 0.6), rot=(0, 0, s * 60), segments=6, rings=1)
    # o pastel: meia-lua dourada no peito
    half = [(0.28 * math.cos(math.radians(a)), 0.24 * math.sin(math.radians(a)) - 0.08) for a in range(0, 181, 45)]
    m.slab("Pastel", lp.rgb(232, 150, 50), lp.rounded_outline(half, [0.07] + [0.0] * 3 + [0.07], steps=2), 0.05,
           pos=(0, 0.0, -0.61), plane="XY", bevel=0.02, segments=1)
    return finish(m)


def apito():
    """Apito do salva-vidas: o cordão branco em V no peito, saindo de trás do pescoço, e o apito amarelo (a câmara redonda e o
    bocal)."""
    m = model("Apito")
    cord = [(-0.3, 0.82, 0.28), (-0.46, 0.83, -0.1), (-0.38, 0.78, -0.46), (-0.2, 0.45, -0.565), (-0.04, 0.1, -0.575),
            (0.04, 0.1, -0.575), (0.2, 0.45, -0.565), (0.38, 0.78, -0.46), (0.46, 0.83, -0.1), (0.3, 0.82, 0.28)]
    m.tube("Cordao", WHITE, cord, 0.03, segments=6, cap_rings=1)
    yellow = lp.rgb(255, 205, 40)
    m.sphere("Apito", yellow, 0.12, pos=(0.03, -0.04, -0.66), scale=(1.0, 1.0, 0.95), segments=10, rings=5)
    m.box("Apito", yellow, (0.24, 0.11, 0.13), pos=(-0.13, 0.03, -0.66), bevel=0.045, segments=1)
    m.sphere("Furo", INK, 0.035, pos=(0.03, 0.075, -0.68), scale=(1.15, 0.85, 1.0), segments=6, rings=4)
    return finish(m)


def boia():
    """Boia do salva-vidas nas costas: a lata de resgate laranja, de pontas redondas, atravessada na diagonal, com as duas
    faixas brancas, e a alça branca pelo ombro esquerdo (aparece na frente)."""
    m = model("Boia")
    orange = lp.rgb(255, 120, 40)
    center = Vector((0, 0.1, 0.8))
    rot = (0, 0, 50)  # deitada na diagonal: a ponta de cima aparece atrás do ombro esquerdo
    can = [(0.0, -1.28), (0.12, -1.24), (0.21, -1.12), (0.26, -0.92), (0.27, 0.92), (0.22, 1.12), (0.12, 1.24), (0.0, 1.28)]
    m.lathe("Boia", orange, can, pos=tuple(center), rot=rot, segments=10)
    axis = Vector((-math.sin(math.radians(rot[2])), math.cos(math.radians(rot[2])), 0))
    for k in (-0.62, 0.62):  # as faixas: anéis brancos em volta da lata, um pouco mais largos que ela
        m.lathe("Faixa", WHITE, [(0.25, -0.07), (0.29, -0.035), (0.29, 0.035), (0.25, 0.07)], pos=tuple(center + axis * k),
                rot=rot, segments=10)
    strap = [(-0.62, 0.72, 0.72), (-0.6, 0.88, 0.2), (-0.58, 0.8, -0.42), (-0.6, 0.45, -0.58), (-0.72, 0.0, -0.58),
             (-1.02, -0.3, -0.25), (-1.02, -0.36, 0.3), (-0.62, -0.4, 0.66)]
    m.tube("Alca", WHITE, strap, 0.05, segments=6, cap_rings=1)
    return finish(m)


# ---------------------------------------------------------------------------
# mão
# ---------------------------------------------------------------------------

def cassetete():
    """Cassetete preto: a pega emborrachada na mão (no meio dela), o pomo atrás da mão e a ponta redonda para a frente (-Z)."""
    m = model("Cassetete")
    m.capsule("Cassetete", BLACK, 1.75, 0.12, pos=(0, 0, -0.95), rot=(90, 0, 0), segments=10, rings=3)
    m.capsule("Pega", lp.rgb(64, 64, 74), 0.62, 0.138, pos=(0, 0, 0.08), rot=(90, 0, 0), segments=10, rings=2)
    m.sphere("Cassetete", BLACK, 0.16, pos=(0, 0, 0.56), segments=10, rings=5)
    return finish(m)


def build():
    return [quepe(), capacete(), chapeu_chef(), oculos(), ponto(), colete_policia(), colete_fbi(), distintivo(), radio(),
            avental(), apito(), boia(), cassetete()]


if __name__ == "__main__":
    lp.run(build)


# ---------------------------------------------------------------------------
# o boneco R15 da foto 42_fardas (não é modelo do jogo: fica fora do build())
# ---------------------------------------------------------------------------

# o R15 padrão em pé, o pé no chão (y = 0): o centro de cada membro em que uma peça encosta, com os braços retos para baixo
LIMBS = {"Head": (0.0, 4.6, 0.0), "UpperTorso": (0.0, 3.2, 0.0), "RightHand": (1.5, 2.15, 0.0)}
SHOULDER_Y = 3.9  # os braços giram em volta do alto deles (x = ±1,5)
SKINS = [lp.rgb(255, 214, 180), lp.rgb(198, 140, 100), lp.rgb(234, 184, 146), lp.rgb(140, 92, 60), lp.rgb(110, 72, 48)]

# cada segurança da foto: as peças dele e a roupa do boneco (as cores do Config.GuardLook de hoje onde já existem; as fardas
# novas são as da Task 8). vest: o texto do jogo no peito do colete (posado na foto); short: manga curta; shorts: bermuda e
# descalço
GUARDAS = {
    "Policial": dict(pecas=("Quepe", "Distintivo", "Radio", "Cassetete"), skin=SKINS[2], shirt=lp.rgb(44, 64, 124),
                     pants=lp.rgb(30, 38, 70), belt=True, arm=24),
    "TropaDeChoque": dict(pecas=("Capacete", "ColetePolicia"), skin=SKINS[1], shirt=lp.rgb(56, 56, 68), pants=lp.rgb(30, 30, 38),
                          gloves=BLACK, vest=("POLÍCIA", WHITE, 0.36)),
    "FBI": dict(pecas=("ColeteFBI", "Oculos", "Ponto"), skin=SKINS[3], shirt=lp.rgb(28, 28, 34), pants=lp.rgb(24, 24, 30),
                tie=True, vest=("FBI", lp.rgb(255, 214, 40), 0.62)),
    "Pasteleiro": dict(pecas=("ChapeuChef", "Avental"), skin=SKINS[0], shirt=lp.rgb(250, 250, 250), pants=lp.rgb(64, 64, 74),
                       scarf=lp.rgb(220, 50, 50)),
    "SalvaVidas": dict(pecas=("Apito", "Boia"), skin=SKINS[4], shirt=lp.rgb(225, 50, 50), pants=lp.rgb(255, 205, 40),
                       short=True, shorts=True),
}


def _about(point, rot):
    """Matriz do giro `rot` (graus, X, Y, Z) em volta de `point`."""
    p = Vector(point)
    return Matrix.Translation(p) @ lp.place(rot=rot) @ Matrix.Translation(-p)


def boneco(nome, where=None):
    """O boneco R15 de desenho (só para a foto) vestido como o segurança `nome` de GUARDAS: cabeça redonda com olhos e sorriso,
    tronco, braços, mãos e pernas de caixa redonda nas medidas do R15 padrão, e as peças dele no lugar (vestir). where: a
    matriz que põe o boneco na cena. Devolve o Model."""
    g = GUARDAS[nome]
    where = where or Matrix.Identity(4)
    m = lp.Model("Boneco" + nome, limit=10 ** 6, view=VIEW, sharp=SHARP)
    skin, shirt, pants = g["skin"], g["shirt"], g["pants"]
    shoes = skin if g.get("shorts") else lp.rgb(36, 36, 44)
    arm_rot = {1: (g.get("arm", 0), 0, 7), -1: (0, 0, -7)}
    frames = {name: where @ Matrix.Translation(c) for name, c in LIMBS.items()}
    frames["RightHand"] = where @ _about((1.5, SHOULDER_Y, 0), arm_rot[1]) @ Matrix.Translation(LIMBS["RightHand"])

    def part(label, color, builder, matrix, **kw):
        m.add(label, color, builder, where @ matrix, **kw)

    def box(label, color, size, pos, bevel, matrix=None):
        part(label, color, lp.shape_box, (matrix or Matrix.Identity(4)) @ lp.place(pos), size=size, bevel=bevel, segments=2)

    # cabeça (o cilindro de cantos redondos do R15), olhos com brilho e sorriso
    head = [(0.0, -0.6), (0.44, -0.6), (0.56, -0.55), (0.6, -0.42), (0.6, 0.42), (0.56, 0.55), (0.44, 0.6), (0.0, 0.6)]
    part("Pele", skin, lp.shape_lathe, lp.place(LIMBS["Head"]), profile=head, segments=18)
    hy = LIMBS["Head"][1]
    for s in (-1, 1):
        part("Olho", INK, lp.shape_sphere, lp.place((s * 0.21, hy + EYE_Y, -0.545), scale=(0.75, 1.15, 0.5)), radius=0.1,
             segments=10, rings=6)
        part("Olho", WHITE, lp.shape_sphere, lp.place((s * 0.21 - 0.03, hy + EYE_Y + 0.05, -0.59)), radius=0.025,
             segments=6, rings=4)
    smile = [(0.2 * math.sin(math.radians(a)), hy - 0.2 - 0.06 * math.cos(math.radians(a)), 0.0) for a in (-70, -35, 0, 35, 70)]
    smile = [(x, y, -math.sqrt(max(0.0, HEAD_R ** 2 - x * x)) - 0.005) for x, y, _ in smile]
    part("Olho", INK, lp.shape_tube, Matrix.Identity(4), points=smile, radius=0.03, segments=6, cap_rings=2)
    # tronco, cintura e pernas
    box("Camisa", shirt, (2.0, 1.6, 1.0), LIMBS["UpperTorso"], 0.2)
    box("Calca", pants, (2.0, 0.44, 1.0), (0, 2.2, 0), 0.12)
    for s in (-1, 1):
        if g.get("shorts"):
            box("Calca", pants, (0.95, 0.75, 0.95), (s * 0.5, 1.68, 0), 0.22)
            box("Pele", skin, (0.86, 1.2, 0.86), (s * 0.5, 0.88, 0), 0.26)
        else:
            box("Calca", pants, (0.95, 1.75, 0.95), (s * 0.5, 1.18, 0), 0.26)
        box("Sapato", shoes, (0.98, 0.36, 1.12), (s * 0.5, 0.18, -0.07), 0.14)
        # braço: manga (comprida ou curta), pele e a mão (luva)
        arm = _about((s * 1.5, SHOULDER_Y, 0), arm_rot[s])
        if g.get("short"):
            box("Camisa", shirt, (0.95, 0.7, 0.95), (s * 1.5, 3.6, 0), 0.26, arm)
            box("Pele", skin, (0.86, 1.1, 0.86), (s * 1.5, 2.82, 0), 0.26, arm)
        else:
            box("Camisa", shirt, (0.95, 1.7, 0.95), (s * 1.5, 3.15, 0), 0.28, arm)
        box("Mao", g.get("gloves", skin), (0.92, 0.42, 0.92), (s * 1.5, 2.15, 0), 0.18, arm)
    if g.get("belt"):
        box("Cinto", lp.rgb(24, 24, 30), (2.06, 0.24, 1.06), (0, 2.32, 0), 0.08)
        box("Fivela", GOLD, (0.3, 0.18, 0.06), (0, 2.32, -0.54), 0.03)
    if g.get("tie"):
        for s in (-1, 1):
            part("Gola", WHITE, lp.shape_box, lp.place((s * 0.16, 3.93, -0.5), (0, 0, s * 35)), size=(0.26, 0.16, 0.06),
                 bevel=0.03, segments=1)
        box("Gravata", INK, (0.16, 0.16, 0.08), (0, 3.9, -0.53), 0.04)
    if g.get("scarf"):
        part("Lenco", g["scarf"], lp.shape_torus, lp.place((0, 3.98, 0), scale=(1.0, 1.0, 0.85)), radius=0.5, tube=0.09,
             segments=16, tube_segments=6)
        part("Lenco", g["scarf"], lp.shape_sphere, lp.place((0.12, 3.82, -0.55), (0, 0, 30), scale=(1, 1.3, 0.6)),
             radius=0.12, segments=8, rings=5)
    vestir(m, [globals()[BUILDERS[p]]() for p in g["pecas"]], frames)
    if g.get("vest"):
        text, color, size = g["vest"]
        part("TextoJogo", color, lp.shape_text, lp.place((0, 3.38, VEST_FRONT - 0.012)), text=text, size=size, depth=0.02)
    return m


BUILDERS = {"Quepe": "quepe", "Capacete": "capacete", "ChapeuChef": "chapeu_chef", "Oculos": "oculos", "Ponto": "ponto",
            "ColetePolicia": "colete_policia", "ColeteFBI": "colete_fbi", "Distintivo": "distintivo", "Radio": "radio",
            "Avental": "avental", "Apito": "apito", "Boia": "boia", "Cassetete": "cassetete"}


def vestir(dst, pecas, frames):
    """Junta em dst cada peça (Model de build()) no lugar dela: a Pivot no ponto ATTACH do membro (frames: membro -> matriz do
    centro dele na cena). A Pivot das peças não entra."""
    for peca in pecas:
        part, point = ATTACH[peca.name]
        matrix = frames[part] @ Matrix.Translation(point)
        for key, g in peca.groups.items():
            if g.get("exact"):
                continue
            bm = g["bm"].copy()
            bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
            k = (lp.hexcolor(g["color"]), g["material"], peca.name + ":" + g["label"])
            dst.groups[k] = {"label": g["label"], "labels": {g["label"]}, "color": g["color"], "material": g["material"],
                             "bm": bm}
