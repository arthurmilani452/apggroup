"""Zonas em obras caprichadas (fase 3, Task 33; spec A.9 item 9), no lugar das versões em blocos do canteiro das zonas
fechadas e dos enfeites da frente da barreira (world.py): cada modelo no frame da âncora da versão em blocos (o pé em y = 0,
a Pivot na origem, a frente -Z para a pista), com as medidas de avenida/builder/obras.py. Desenho animado como as construções:
formas redondas, cantos chanfrados, cores fortes.
  Guindaste: a base de concreto, a torre de treliça amarela, o anel de giro, a cabine branca com os vidros, a lança de
    treliça para +X com o carrinho, o cabo, o moitão com o gancho e a viga laranja pendurada nas lingas, a contralança com a
    passarela e os 3 contrapesos, a ponta com os tirantes e a luz vermelha de aviso (Luz, _Neon)
  Tapume: a moldura da arte (a arte é a chapa TapumeArte em blocos, visível, no vão do meio): os 2 postes nos pés de
    concreto, a trave laranja de cima, o rodapé preto com as listras amarelas, as escoras e as travessas de trás, as
    lâmpadas laranja em cima dos postes (Luz, _Neon) e a placa amarela de cima com a borda escura (o texto EM BREVE é do
    jogo, na placa em blocos)
  Operario: o operário parado de desenho animado: as botas, a calça jeans, a camisa azul, o colete laranja (Colete) com as
    faixas refletivas, as mãos e a cabeça de bloco redondo (Pele), os olhos e o sorriso, o capacete com a aba (Capacete) e a
    pá em pé na mão direita
  Cone: a base quadrada de borracha preta, o cone laranja e as 2 faixas brancas
  Cavalete: a tábua branca com as listras vermelhas nas duas faces, os pés em A e a lâmpada de aviso em cima (Luz, _Neon)
  Andaime2, Andaime3: os 4 tubos nas sapatas, as tábuas de cada andar na altura dos blocos (o operário pisa na de cima), os
    guarda-corpos amarelos na frente e atrás, as diagonais de trás e dos lados, a escada do lado -X, a tela verde atrás do
    andar de cima, o balde e os tijolos
  PredioObra3, 4, 5: os pilares de concreto (Pilar, que a âncora repinta), as lajes, a parede de tijolo pela metade no
    térreo e no 1o andar, a tela verde de um lado, os ferros saindo dos pilares e o palete de tijolos em cima
  MonteTerra: o monte de terra cavada, baixo e largo, fosco (Ground): o monte claro (Terra) na camada de baixo mais escura
    (Camada; a âncora repinta as duas), o montinho do lado, as pedras cinza, a pá fincada e o carrinho de mão com terra

Rodar: python3 avenida/art/blender/build_all.py Obras"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import obras as ob  # noqa: E402

SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: formas redondas com poucos triângulos

YELLOW = lp.rgb(240, 190, 40)  # o amarelo do guindaste (o dos blocos)
DARK = lp.rgb(60, 62, 72)
STEEL = lp.rgb(200, 200, 208)
CONCRETE = lp.rgb(175, 175, 180)
WHITE = lp.rgb(248, 248, 250)
INK = lp.rgb(30, 30, 40)
ORANGE = lp.rgb(255, 140, 40)
HAZARD = lp.rgb(255, 204, 40)
GLASS = lp.rgb(150, 214, 245)
WOOD = lp.rgb(170, 130, 80)
WOOD_DARK = lp.rgb(130, 92, 58)
BRICK = lp.rgb(196, 92, 62)
NET = lp.rgb(70, 170, 90)
RED = lp.rgb(230, 60, 50)


def at(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    return lp.place(pos, rot, scale)


def rbox(m, label, color, size, pos, rot=(0, 0, 0), bevel=0.0, segments=1, material=""):
    bevel = min(bevel, 0.45 * min(size))
    m.add(label, color, lp.shape_box, at(pos, rot), material, size=size, bevel=bevel, segments=segments)


def tube(m, label, color, pts, r, segments=5, material=""):
    m.sweep(label, color, [tuple(p) for p in pts], r, segments=segments, material=material)


def model(name, view=(1.0, 0.6, -1.3)):
    spec = ob.MODELS[name]
    m = lp.Model(name, limit=spec["tris"], view=view, sharp=SHARP)
    for label in spec["colors"]:  # cada rótulo repintado é uma MeshPart só dele
        m.separate(label)
    m.pivot()
    return m


def stripes(m, label, color, x0, x1, y0, y1, z, step, width, depth=0.06, lean=None):
    """Listras inclinadas (paralelogramos de largura `width`, a cada `step` em x) no retângulo x0..x1 por y0..y1, numa chapa
    fina em z (o rodapé do tapume, a tábua do cavalete); a ponta de cima se inclina `lean` para +X (o padrão: a altura)."""
    lean = (y1 - y0) if lean is None else lean
    x = x0
    while x + width + lean <= x1 + 1e-6:
        m.prism(label, color, [(x, y0), (x + width, y0), (x + width + lean, y1), (x + lean, y1)], depth, pos=(0, 0, z), plane="XY")
        x += step


# ---------------------------------------------------------------------------
# guindaste
# ---------------------------------------------------------------------------

def guindaste():
    m = model("Guindaste", view=(1.0, 0.35, -1.4))
    base_h = ob.CRANE["base"][1]
    top = base_h + ob.CRANE["h"]  # 54: o alto da torre (a âncora estica o Y para a torre sorteada)
    rbox(m, "Base", lp.rgb(150, 150, 158), (8.0, base_h, 8.0), (0, base_h / 2, 0), bevel=0.3, segments=2)
    rbox(m, "Ferro", DARK, (3.4, 0.3, 3.4), (0, base_h + 0.15, 0), bevel=0.08)
    # a torre de treliça: os 4 montantes, os anéis a cada 6 e uma diagonal por face em cada trecho
    a = 1.05
    corners = [(-a, -a), (a, -a), (a, a), (-a, a)]
    for x, z in corners:
        tube(m, "Torre", YELLOW, [(x, base_h + 0.3, z), (x, top, z)], 0.18, segments=6)
    levels = [base_h + 0.3 + 6.0 * k for k in range(9)] + [top]
    for y in levels[1:]:
        for i in range(4):
            (x0, z0), (x1, z1) = corners[i], corners[(i + 1) % 4]
            tube(m, "Torre", YELLOW, [(x0, y, z0), (x1, y, z1)], 0.11, segments=4)
    for k, (ya, yb) in enumerate(zip(levels, levels[1:])):
        for i in range(4):
            (x0, z0), (x1, z1) = corners[i], corners[(i + 1) % 4]
            if (k + i) % 2:
                (x0, z0), (x1, z1) = (x1, z1), (x0, z0)
            tube(m, "Torre", YELLOW, [(x0, ya, z0), (x1, yb, z1)], 0.09, segments=4)
    # o anel de giro e a cabine branca na frente da lança, com os vidros e a faixa vermelha
    m.cylinder("Ferro", DARK, 0.6, 1.55, pos=(0, top + 0.3, 0), segments=12, bevel=0.06)
    rbox(m, "Cabine", WHITE, (2.8, 2.8, 2.8), (2.8, top - 1.3, 0), bevel=0.35, segments=2)
    rbox(m, "Vidro", GLASS, (0.12, 1.3, 2.3), (4.21, top - 0.9, 0), bevel=0.05)
    for s in (-1, 1):
        rbox(m, "Vidro", GLASS, (1.9, 1.1, 0.12), (2.95, top - 0.85, s * 1.41), bevel=0.04)
    rbox(m, "Faixa", RED, (2.86, 0.35, 2.86), (2.8, top - 2.2, 0), bevel=0.1)
    # a lança de treliça para +X: 2 banzos de baixo, 1 de cima e as diagonais em zigue-zague
    y0, y1, half, x_end = top + 0.25, top + 1.6, 0.75, 30.0
    for s in (-1, 1):
        tube(m, "Torre", YELLOW, [(-1.0, y0, s * half), (x_end, y0, s * half)], 0.14, segments=5)
    tube(m, "Torre", YELLOW, [(-1.0, y1, 0.0), (x_end - 0.6, y1, 0.0)], 0.14, segments=5)
    bays = 12
    step = (x_end - 1.2) / bays
    for i in range(bays):
        xa = 1.2 + i * step
        for s in (-1, 1):
            tube(m, "Torre", YELLOW, [(xa, y0, s * half), (xa + step / 2, y1, 0.0), (xa + step, y0, s * half)], 0.08, segments=4)
        tube(m, "Torre", YELLOW, [(xa, y0, -half), (xa, y0, half)], 0.07, segments=4)
    rbox(m, "Torre", YELLOW, (0.4, 1.7, 1.8), (x_end, top + 0.95, 0), bevel=0.1)
    # a contralança com a passarela, o guarda-corpo e os 3 contrapesos pendurados embaixo
    rbox(m, "Torre", YELLOW, (14.6, 0.35, 1.5), (-8.9, top + 0.45, 0), bevel=0.08)
    for s in (-1, 1):
        tube(m, "Torre", YELLOW, [(-1.4, top + 1.45, s * 0.7), (-16.0, top + 1.45, s * 0.7)], 0.08, segments=4)
        for x in (-4.0, -8.0, -12.0, -15.6):
            tube(m, "Torre", YELLOW, [(x, top + 0.6, s * 0.7), (x, top + 1.45, s * 0.7)], 0.06, segments=4)
    for k, x in enumerate((-14.35, -13.0, -11.65)):
        rbox(m, "Contrapeso", lp.rgb(160, 160, 166), (1.25, 2.9, 2.9), (x, top - 1.25, 0), bevel=0.15)
    # a ponta em pirâmide com a luz de aviso, e os tirantes até a lança e a contralança
    peak = top + 6.9
    for x, z in corners:
        tube(m, "Torre", YELLOW, [(x * 0.9, top + 0.6, z * 0.9), (0.0, peak, 0.0)], 0.13, segments=5)
    m.sphere("Ferro", DARK, 0.3, pos=(0, peak, 0), segments=8, rings=5)
    m.sphere("Luz", lp.rgb(255, 60, 50), 0.3, pos=(0, peak + 0.4, 0), segments=8, rings=5, material="Neon")
    for x, y in ((20.0, y1), (x_end - 0.6, y1), (-15.6, top + 1.45)):
        tube(m, "Cabo", INK, [(0.0, peak - 0.2, 0.0), (x, y + 0.05, 0.0)], 0.05, segments=4)
    # o carrinho na lança, os cabos, o moitão com o gancho e a viga laranja nas lingas
    hx = 26.0
    rbox(m, "Ferro", DARK, (1.6, 0.5, 1.9), (hx, y0 - 0.4, 0), bevel=0.1)
    hook_top = top - 12.0
    for s in (-1, 1):
        tube(m, "Cabo", INK, [(hx + s * 0.25, y0 - 0.6, 0.0), (hx + s * 0.25, hook_top + 0.4, 0.0)], 0.05, segments=4)
    rbox(m, "Gancho", HAZARD, (1.2, 0.9, 0.8), (hx, hook_top, 0), bevel=0.15)
    m.torus("Ferro", DARK, 0.35, 0.1, pos=(hx, hook_top - 0.75, 0), rot=(90, 0, 0), segments=10, tube_segments=4)
    beam_top = top - 14.7
    for s in (-1, 1):
        tube(m, "Cabo", INK, [(hx, hook_top - 1.05, 0.0), (hx + s * 3.3, beam_top + 0.05, 0.0)], 0.05, segments=4)
    rbox(m, "Carga", lp.rgb(200, 90, 50), (8.0, 0.35, 1.8), (hx, beam_top - 0.175, 0), bevel=0.06)
    rbox(m, "Carga", lp.rgb(200, 90, 50), (8.0, 1.7, 0.35), (hx, beam_top - 1.2, 0), bevel=0.06)
    rbox(m, "Carga", lp.rgb(200, 90, 50), (8.0, 0.35, 1.8), (hx, beam_top - 2.225, 0), bevel=0.06)
    return m


# ---------------------------------------------------------------------------
# tapume
# ---------------------------------------------------------------------------

def tapume():
    m = model("Tapume", view=(0.6, 0.35, -1.4))
    T = ob.TAPUME
    px, (pw, ph), (fw, fh, fd) = T["post_x"], T["post"], T["foot"]
    aw, ah, _, ay = T["art"]
    hw, hh, hd, hy = T["header"]
    inner = aw / 2 + 0.2  # a moldura começa 0,2 fora da chapa da arte
    for s in (-1, 1):
        x = s * px
        rbox(m, "Pe", CONCRETE, (fw, fh, fd), (x, fh / 2, 0), bevel=0.15)
        rbox(m, "Poste", lp.rgb(90, 90, 100), (pw, ph - fh, pw), (x, fh + (ph - fh) / 2, 0), bevel=0.15)
        m.cylinder("Poste", DARK, 0.2, 0.32, pos=(x, ph + 0.1, 0), segments=8)
        m.sphere("Luz", ORANGE, 0.3, pos=(x, ph + 0.4, 0), segments=8, rings=5, material="Neon")
        # a escora de trás, do poste até a ponta de trás do pé
        tube(m, "Escora", DARK, [(x, 7.0, 0.42), (x, fh + 0.05, fd / 2 - 0.12)], 0.11, segments=5)
    # a trave de cima e o rodapé com as listras amarelas e pretas (a frente na pista)
    top0 = ay + ah / 2 + 0.1
    rbox(m, "Moldura", ORANGE, (2 * inner, 0.6, 0.5), (0, top0 + 0.3, 0), bevel=0.12)
    low1 = ay - ah / 2 - 0.1
    rbox(m, "Rodape", INK, (2 * inner, low1 - 0.2, 0.5), (0, 0.2 + (low1 - 0.2) / 2, 0), bevel=0.08)
    stripes(m, "Listra", HAZARD, -inner + 0.25, inner - 0.25, 0.32, low1 - 0.12, -0.28, 1.8, 0.8, lean=0.9)
    stripes(m, "Listra", HAZARD, -inner + 0.25, inner - 0.25, 0.32, low1 - 0.12, 0.28, 1.8, 0.8, lean=0.9)
    # as travessas de trás da chapa
    for y in (4.0, 9.0):
        tube(m, "Escora", DARK, [(-px, y, 0.3), (px, y, 0.3)], 0.1, segments=5)
    # a placa amarela de cima (a face 0,1 atrás da placa em blocos, onde o jogo escreve EM BREVE) com a borda escura atrás
    rbox(m, "Placa", lp.rgb(255, 200, 61), (hw, hh, hd - 0.1), (0, hy, 0.05), bevel=0.08)
    rbox(m, "Borda", INK, (hw + 0.6, hh + 0.6, 0.3), (0, hy, 0.3), bevel=0.12)
    for s in (-1, 1):
        rbox(m, "Escora", DARK, (0.35, hy - hh / 2 - top0 - 0.3 + 0.2, 0.3), (s * hw * 0.32, (top0 + 0.6 + hy - hh / 2) / 2, 0.3))
    return m


# ---------------------------------------------------------------------------
# operário
# ---------------------------------------------------------------------------

def operario():
    m = model("Operario", view=(0.8, 0.45, -1.4))
    helmet, vest, skin = ob.WORKER_LOOKS[0]
    shirt, jeans, boot = lp.rgb(66, 110, 190), lp.rgb(56, 84, 140), lp.rgb(96, 64, 40)
    for s in (-1, 1):
        rbox(m, "Bota", boot, (0.66, 0.5, 0.98), (s * 0.38, 0.25, -0.08), bevel=0.18)
        rbox(m, "Calca", jeans, (0.64, 1.65, 0.74), (s * 0.38, 0.45 + 0.825, 0), bevel=0.22)
    rbox(m, "Camisa", shirt, (1.75, 2.05, 1.0), (0, 3.05, 0), bevel=0.32)
    # o colete laranja por cima da camisa, com as faixas refletivas na frente e atrás
    rbox(m, "Colete", vest, (1.85, 1.6, 1.1), (0, 3.15, 0), bevel=0.3)
    for z in (-0.56, 0.56):
        rbox(m, "Faixa", lp.rgb(225, 228, 232), (1.87, 0.2, 0.05), (0, 2.7, z))
        for s in (-1, 1):
            rbox(m, "Faixa", lp.rgb(225, 228, 232), (0.2, 1.1, 0.05), (s * 0.45, 3.35, z))
    # os braços (a manga comprida) e as mãos (a direita segura a pá)
    for s in (-1, 1):
        rbox(m, "Camisa", shirt, (0.52, 1.7, 0.6), (s * 1.08, 3.2, 0), bevel=0.2)
        m.sphere("Pele", skin, 0.27, pos=(s * 1.08, 2.22, -0.02), segments=7, rings=4)
    # o pescoço e a cabeça de bloco redondo, os olhos, o sorriso e o capacete com a aba
    m.cylinder("Pele", skin, 0.3, 0.32, pos=(0, 4.15, 0), segments=7)
    rbox(m, "Pele", skin, (1.3, 1.25, 1.2), (0, 4.75, 0), bevel=0.42)
    for s in (-1, 1):
        m.sphere("Olho", INK, 0.1, pos=(s * 0.26, 4.85, -0.57), segments=5, rings=3)
    tube(m, "Olho", INK, [(-0.22, 4.52, -0.58), (0.0, 4.44, -0.6), (0.22, 4.52, -0.58)], 0.045, segments=4)
    m.lathe("Capacete", helmet, [(0, 5.22), (0.9, 5.22), (0.9, 5.31), (0.72, 5.36), (0.68, 5.55), (0.45, 5.71), (0, 5.75)],
            segments=12)
    rbox(m, "Capacete", helmet, (0.2, 0.12, 1.2), (0, 5.71, 0))
    # a pá em pé na mão direita, a lâmina no chão
    tube(m, "Cabo", WOOD, [(1.38, 0.7, -0.18), (1.38, 3.2, -0.12)], 0.08, segments=5)
    rbox(m, "Cabo", WOOD_DARK, (0.36, 0.14, 0.18), (1.38, 3.26, -0.12))
    rbox(m, "Lamina", lp.rgb(150, 156, 168), (0.44, 0.76, 0.08), (1.38, 0.4, -0.2), bevel=0.04)
    return m


# ---------------------------------------------------------------------------
# cone e cavalete
# ---------------------------------------------------------------------------

def cone():
    m = model("Cone", view=(1.0, 0.6, -1.3))
    rbox(m, "Base", lp.rgb(40, 40, 44), (2.0, 0.3, 2.0), (0, 0.15, 0), bevel=0.12)

    def r(y):  # o raio do cone na altura y
        return 0.72 + (0.14 - 0.72) * (y - 0.3) / (2.8 - 0.3)

    m.lathe("Cone", lp.rgb(255, 120, 30), [(0, 0.3), (r(0.3), 0.3), (r(2.8), 2.8), (0.08, 2.9), (0, 2.9)], segments=14)
    for y0, y1 in ((1.05, 1.45), (1.9, 2.2)):
        m.lathe("Faixa", WHITE, [(0, y0), (r(y0) + 0.025, y0), (r(y1) + 0.025, y1), (0, y1)], segments=14)
    return m


def cavalete():
    m = model("Cavalete", view=(0.7, 0.5, -1.3))
    half = 3.4
    rbox(m, "Tabua", WHITE, (2 * half, 1.2, 0.3), (0, 2.4, 0), bevel=0.08)
    for z in (-0.17, 0.17):
        stripes(m, "Listra", RED, -half + 0.2, half - 0.2, 1.88, 2.92, z, 1.1, 0.5, depth=0.05, lean=0.6)
    # os pés em A: duas pernas de cada lado, abertas para a frente e para trás, e a travessa
    for x in (-2.9, 2.9):
        for s in (-1, 1):
            tube(m, "Pe", lp.rgb(90, 90, 100), [(x, 2.0, 0.0), (x, 0.05, s * 0.35)], 0.09, segments=5)
        tube(m, "Pe", lp.rgb(90, 90, 100), [(x, 0.9, -0.2), (x, 0.9, 0.2)], 0.06, segments=4)
    m.cylinder("Pe", lp.rgb(90, 90, 100), 0.15, 0.2, pos=(0, 3.07, 0), segments=8)
    m.sphere("Luz", ORANGE, 0.22, pos=(0, 3.3, 0), segments=8, rings=5, material="Neon")
    return m


# ---------------------------------------------------------------------------
# andaime
# ---------------------------------------------------------------------------

def andaime(h):
    name = f"Andaime{ob.scaffold_levels(h)}"
    m = model(name, view=(1.0, 0.5, -1.3))
    w, d = ob.SCAFFOLD["w"], ob.SCAFFOLD["d"]
    hx, hz = w / 2, d / 2
    planks = ob.scaffold_planks(h)
    for sx in (-1, 1):
        for sz in (-1, 1):
            rbox(m, "Sapata", DARK, (0.7, 0.15, 0.7), (sx * hx, 0.075, sz * hz))
            m.cylinder("Tubo", STEEL, h - 0.15, 0.25, pos=(sx * hx, 0.15 + (h - 0.15) / 2, sz * hz), segments=8)
    for k, y in enumerate(planks):
        rbox(m, "Tabua", WOOD, (w - 0.5, 0.3, d - 0.5), (0, y, 0), bevel=0.06)
        for sz in (-1, 1):
            tube(m, "Grade", YELLOW, [(-hx, y + 1.1, sz * hz), (hx, y + 1.1, sz * hz)], 0.13, segments=5)
            rbox(m, "Rodape", ORANGE, (w - 0.6, 0.3, 0.08), (0, y + 0.3, sz * (hz - 0.3)))
        for sx in (-1, 1):  # nas pontas, o guarda-corpo só no andar de cima
            if k == len(planks) - 1:
                tube(m, "Grade", YELLOW, [(sx * hx, y + 1.1, -hz), (sx * hx, y + 1.1, hz)], 0.13, segments=5)
    # as diagonais de trás (+Z) e dos lados, entre o chão e as tábuas
    levels = [0.4] + planks
    for k, (ya, yb) in enumerate(zip(levels, levels[1:])):
        xa, xb = (-hx, hx) if k % 2 == 0 else (hx, -hx)
        tube(m, "Tubo", STEEL, [(xa, ya, hz + 0.12), (xb, yb, hz + 0.12)], 0.1, segments=4)
        for sx in (-1, 1):
            za, zb = (-hz, hz) if k % 2 == 0 else (hz, -hz)
            tube(m, "Tubo", STEEL, [(sx * (hx + 0.12), ya, za), (sx * (hx + 0.12), yb, zb)], 0.1, segments=4)
    # a escada do lado -X, do chão até a tábua de cima
    lx, top = -hx - 0.4, planks[-1] + 1.2
    for s in (-1, 1):
        tube(m, "Escada", lp.rgb(150, 156, 168), [(lx, 0.05, s * 0.45), (lx, top, s * 0.45)], 0.07, segments=4)
    y = 0.6
    while y < top - 0.2:
        tube(m, "Escada", lp.rgb(150, 156, 168), [(lx, y, -0.45), (lx, y, 0.45)], 0.05, segments=4)
        y += 0.9
    # a tela verde atrás do andar de cima, o balde e os tijolos
    yt = planks[-1]
    rbox(m, "Tela", NET, (w - 0.8, 1.6, 0.06), (0, yt + 0.95, hz + 0.32))
    m.lathe("Balde", lp.rgb(240, 150, 40), [(0, yt + 0.15), (0.38, yt + 0.15), (0.5, yt + 0.95), (0, yt + 0.95)], pos=(-3.2, 0, 1.6),
            segments=10)
    for i in range(3):  # a pilha de tijolos no andar de baixo
        rbox(m, "Tijolo", BRICK, (1.1, 0.45, 0.55), (-1.8, planks[0] + 0.375 + 0.47 * i, -1.6 + 0.2 * (i % 2)), bevel=0.05)
    return m


# ---------------------------------------------------------------------------
# prédio em obra
# ---------------------------------------------------------------------------

def predio(h):
    floors = int(h // ob.SKELETON["floor"])
    m = model(f"PredioObra{floors}", view=(1.0, 0.55, -1.3))
    w, step = ob.SKELETON["w"], ob.SKELETON["floor"]
    half = w / 2
    top = floors * step + 0.4
    concrete = lp.rgb(60, 70, 90)  # a cor de referência do pilar (a âncora repinta com a sorteada)
    for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1), (0, -1), (0, 1), (-1, 0), (1, 0)):
        cx, cz = x * (half - 1.0), z * (half - 1.0)
        rbox(m, "Pilar", concrete, (1.6, top, 1.6), (cx, top / 2, cz), bevel=0.12)
        if abs(x) == 1 and abs(z) == 1:  # os ferros saindo do alto dos pilares dos cantos
            for dx, dz in ((-0.45, -0.45), (0.45, -0.45), (0.45, 0.45), (-0.45, 0.45)):
                tube(m, "Ferro", lp.rgb(150, 80, 50), [(cx + dx, top - 0.2, cz + dz), (cx + dx * 1.15, top + 1.4, cz + dz * 1.15)],
                     0.06, segments=4)
    for k in range(1, floors + 1):
        rbox(m, "Laje", lp.rgb(150, 155, 165), (w, 0.8, w), (0, k * step, 0), bevel=0.1)
    # a parede de tijolo pela metade: no térreo, atrás, e no 1o andar, do lado -X (o alto em degraus, sem terminar)
    back = [(-8.2, 0.0), (8.2, 0.0), (8.2, 2.4), (5.0, 2.4), (5.0, 4.2), (0.5, 4.2), (0.5, 5.6), (-8.2, 5.6)]
    m.prism("Tijolo", BRICK, back, 0.6, pos=(0, 0, half - 1.0), plane="XY")
    side = [(-8.2, step + 0.4), (8.2, step + 0.4), (8.2, step + 2.0), (2.0, step + 2.0), (2.0, step + 3.6), (-8.2, step + 3.6)]
    m.prism("Tijolo", BRICK, [(z, y) for z, y in side], 0.6, pos=(-(half - 1.0), 0, 0), plane="ZY")
    # a tela verde no lado +X, do 1o andar para cima
    if floors > 2:
        rbox(m, "Tela", NET, (0.08, step * (floors - 2) - 0.6, w - 2.6), (half + 0.08, step * 1.5 + step * (floors - 2) / 2, 0))
    # o palete de tijolos em cima
    rbox(m, "Ferro", WOOD_DARK, (2.4, 0.25, 1.8), (-4.0, top + 0.125, 3.0), bevel=0.04)
    rbox(m, "Tijolo", BRICK, (2.2, 0.9, 1.6), (-4.0, top + 0.7, 3.0), bevel=0.08)
    return m


# ---------------------------------------------------------------------------
# monte de terra
# ---------------------------------------------------------------------------

def monte():
    """O monte de terra cavada, baixo e largo, fosco (material Ground): o monte claro (Terra) em cima da camada de baixo mais
    escura e mais larga (Camada), o montinho do lado, as pedras cinza em volta e em cima, a pá fincada no alto e o carrinho de
    mão vermelho com terra na frente, à direita."""
    m = model("MonteTerra", view=(1.0, 0.6, -1.3))
    earth, layer = lp.rgb(*ob.EARTH), lp.rgb(*ob.layer_color(ob.EARTH))  # as de referência (a âncora repinta com a sorteada)
    m.blob("Camada", layer, 1.0, pos=(0.0, 0.0, 0.0), scale=(6.8, 1.3, 4.8), subdivisions=3, lumps=0.05, seed=3, floor=0.0,
           material="Ground")
    dome = (5.4, 3.0, 3.7)  # o monte claro: meia largura em x, altura e meia largura em z, com o meio na origem
    m.blob("Terra", earth, 1.0, pos=(0.0, 0.0, 0.0), scale=dome, subdivisions=3, lumps=0.05, seed=4, floor=0.0, material="Ground")
    m.blob("Terra", earth, 1.0, pos=(-4.2, 0.0, -2.0), scale=(2.2, 1.6, 2.0), subdivisions=2, lumps=0.08, seed=9, floor=0.0,
           material="Ground")

    def top(x, z):  # a altura do monte claro em (x, z)
        return dome[1] * max(0.0, 1 - (x / dome[0]) ** 2 - (z / dome[2]) ** 2) ** 0.5

    stone = lp.rgb(150, 150, 156)
    for k, (x, z, r) in enumerate(((-6.0, 2.6, 0.55), (5.6, -2.6, 0.5), (-2.4, -4.4, 0.45), (6.2, 2.0, 0.5), (1.4, 4.5, 0.42),
                                   (-2.0, 1.2, 0.45), (2.6, -1.6, 0.4), (-0.8, -2.4, 0.38))):
        y = max(0.0, top(x, z) - 0.15)
        m.blob("Pedra", stone, r, pos=(x, y, z), scale=(1.25, 0.8, 1.0), subdivisions=1, lumps=0.15, seed=20 + k, floor=0.0,
               material="Slate")
    # a pá fincada no alto, inclinada, com a lâmina meio enterrada
    sx, sz = 1.0, -0.5
    sy = top(sx, sz)
    rbox(m, "Lamina", lp.rgb(150, 156, 168), (0.7, 0.85, 0.1), (sx, sy - 0.05, sz), rot=(0, 0, 22), bevel=0.04)
    tube(m, "Cabo", WOOD, [(sx + 0.15, sy + 0.3, sz - 0.05), (sx + 1.0, sy + 2.55, sz - 0.45)], 0.13, segments=6)
    rbox(m, "Cabo", WOOD_DARK, (0.55, 0.2, 0.24), (sx + 1.05, sy + 2.65, sz - 0.47), rot=(0, 0, 22))
    # o carrinho de mão na frente, à direita: a caçamba com terra, a roda na frente (-Z), os pés e os cabos para trás
    wx, wz = 4.9, -3.5
    rbox(m, "Carrinho", lp.rgb(220, 60, 50), (1.4, 0.7, 2.0), (wx, 1.05, wz), bevel=0.15)
    m.blob("Terra", earth, 1.0, pos=(wx, 1.35, wz), scale=(0.55, 0.35, 0.8), subdivisions=1, lumps=0.08, seed=30, material="Ground")
    m.cylinder("Roda", lp.rgb(40, 40, 44), 0.25, 0.4, pos=(wx, 0.4, wz - 1.1), axis="X", segments=10)
    for s in (-1, 1):
        tube(m, "Roda", lp.rgb(40, 40, 44), [(wx + s * 0.45, 0.7, wz + 0.8), (wx + s * 0.45, 0.02, wz + 0.9)], 0.06, segments=4)
        tube(m, "Roda", lp.rgb(40, 40, 44), [(wx + s * 0.5, 1.15, wz + 0.9), (wx + s * 0.55, 1.0, wz + 1.9)], 0.07, segments=4)
    return m


def build():
    return [guindaste(), tapume(), operario(), cone(), cavalete(), *[andaime(h) for h in ob.SCAFFOLD["heights"]],
            *[predio(h) for h in ob.SKELETON["heights"]], monte()]


if __name__ == "__main__":
    lp.run(build)
