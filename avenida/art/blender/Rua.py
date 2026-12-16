"""Objetos de rua do mapa (fase 3): sete modelos arredondados no lugar da versão em blocos, cada um no frame dela (chão em
y = 0, peça Pivot embaixo da origem do objeto em blocos, mesmo giro):
  PosteRua: decor.street_lamp(side = +1): base de ferro fundido, coluna, braço curvo com voluta e lanterna acesa na
    ponta, sobre a guia (-Z); o side = -1 é o mesmo modelo girado 180
  PosteJardim: decor.garden_lamp(h = 7): poste baixo com globo aceso e chapéu
  Banco: decor.bench (o props.street_bench é ele na escala 0,88): ripas de madeira e laterais de ferro curvas, de frente
    para +Z, encosto atrás (-Z)
  Lixeira: props.bin_: lixeira redonda com faixas e tampa
  Hidrante: props.hydrant: hidrante vermelho de chapéu amarelo, bocais para ±Z
  PontoOnibus: props.bus_stop: cobertura curva, vidro de trás com moldura, banco, painel de propaganda de sorvete (+X) e
    a plaquinha PONTO (-X): a tábua dela é fina (0,02) no meio da peça em blocos, que tem o texto dos dois lados
  Banca: props.newsstand: banca verde de teto listrado, balcão e revistas; a placa BANCA tem a face 0,1 atrás da peça
    em blocos (o texto do jogo fica na frente)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

IRON = lp.rgb(48, 56, 78)  # ferro dos postes e bancos
GOLD = lp.rgb(255, 196, 64)
GLOW = lp.rgb(255, 214, 150)  # a luz quente dos postes (decor.WARM)
WOOD = lp.rgb(214, 142, 76)
GREEN_IRON = lp.rgb(38, 112, 82)

VIEW = (1.0, 0.55, -1.4)


def poste_rua():
    m = lp.Model("PosteRua", limit=lp.STREET_TRIS, view=(1.0, 0.35, -0.25), sharp=lp.ORGANIC_ANGLE)
    # base de ferro fundido (a base em blocos tem 1,6 de lado e 1 de altura)
    m.lathe("Iron", IRON, [(0.8, 0.0), (0.8, 0.22), (0.66, 0.34), (0.5, 0.7), (0.42, 1.05), (0.46, 1.15),
                           (0.36, 1.25), (0.0, 1.25)], segments=12)
    m.lathe("Gold", GOLD, [(0.0, 1.2), (0.42, 1.2), (0.46, 1.32), (0.42, 1.44), (0.0, 1.44)], segments=12)
    # coluna (0,7 de diâmetro como a de blocos), afinando até o anel de cima
    m.cylinder("Iron", IRON, 10.2, 0.32, radius2=0.25, pos=(0, 1.44 + 5.1, 0), segments=10)
    m.lathe("Gold", GOLD, [(0.0, 11.5), (0.34, 11.5), (0.38, 11.62), (0.34, 11.74), (0.0, 11.74)], segments=12)
    m.lathe("Iron", IRON, [(0.0, 11.7), (0.26, 11.7), (0.24, 12.3), (0.3, 12.45), (0.18, 12.6), (0.0, 12.66)],
            segments=10)
    m.sphere("Gold", GOLD, 0.16, pos=(0, 12.78, 0), segments=8, rings=6)
    # braço: sai do topo da coluna, faz a curva e corre por cima da guia até a lanterna (z = -3,2, como a de blocos)
    arm = [(0, 12.2, 0.0), (0, 12.55, -0.35), (0, 12.75, -0.9), (0, 12.8, -1.6), (0, 12.78, -2.4), (0, 12.74, -3.2)]
    m.sweep("Iron", IRON, arm, [0.15, 0.14, 0.13, 0.12, 0.12, 0.12], segments=8)
    # voluta embaixo do braço (o enfeite de ferro enrolado)
    curl = []
    for k in range(9):
        t = k / 8
        a = math.radians(-90 + 330 * t)
        r = 0.55 * (1 - 0.55 * t)
        curl.append((0, 11.85 + r * math.sin(a) * 0.9, -1.0 - 0.15 * t + r * math.cos(a)))
    m.sweep("Iron", IRON, [(0, 10.9, -0.05), (0, 11.3, -0.35), (0, 11.55, -0.7)] + curl[1:], 0.07, segments=6)
    # lanterna: chapéu em cúpula e o globo aceso embaixo
    zc = -3.2
    m.lathe("Iron", IRON, [(0.0, 12.95), (0.18, 12.92), (0.62, 12.62), (0.86, 12.38), (0.84, 12.28), (0.0, 12.28)],
            pos=(0, 0, zc), segments=12)
    m.lathe("Bulb", GLOW, [(0.0, 11.82), (0.32, 11.86), (0.52, 12.0), (0.6, 12.16), (0.6, 12.3), (0.0, 12.3)],
            pos=(0, 0, zc), segments=12, material="Neon")
    m.pivot()
    return m


def poste_jardim():
    m = lp.Model("PosteJardim", limit=lp.STREET_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    m.lathe("Iron", IRON, [(0.62, 0.0), (0.62, 0.18), (0.48, 0.3), (0.32, 0.62), (0.26, 0.8), (0.0, 0.8)],
            segments=12)
    m.cylinder("Iron", IRON, 6.9, 0.21, radius2=0.18, pos=(0, 0.8 + 3.45, 0), segments=10)
    m.lathe("Gold", GOLD, [(0.0, 2.0), (0.27, 2.0), (0.3, 2.12), (0.27, 2.24), (0.0, 2.24)], segments=10)
    m.lathe("Iron", IRON, [(0.0, 7.55), (0.3, 7.55), (0.42, 7.72), (0.32, 7.85), (0.0, 7.85)], segments=10)
    # globo aceso (a lanterna em blocos vai de 7,8 a 9) com quatro hastes de ferro em volta
    m.lathe("Lantern", GLOW, [(0.0, 7.8), (0.3, 7.82), (0.5, 8.0), (0.56, 8.4), (0.5, 8.78), (0.32, 8.96), (0.0, 8.98)],
            segments=12, material="Neon")
    for k in range(4):
        a = math.radians(45 + 90 * k)
        x, z = math.cos(a), -math.sin(a)
        pts = [(0.3 * x, 7.82, 0.3 * z), (0.53 * x, 8.0, 0.53 * z), (0.59 * x, 8.4, 0.59 * z), (0.53 * x, 8.8, 0.53 * z),
               (0.34 * x, 8.98, 0.34 * z)]
        m.sweep("Iron", IRON, pts, 0.045, segments=5)
    # chapéu (o de blocos tem 1,6 de lado) e a bolinha em cima
    m.lathe("Iron", IRON, [(0.0, 8.92), (0.34, 8.92), (0.8, 9.06), (0.78, 9.16), (0.46, 9.36), (0.16, 9.52),
                           (0.0, 9.55)], segments=12)
    m.sphere("Gold", GOLD, 0.13, pos=(0, 9.62, 0), segments=8, rings=6)
    m.pivot()
    return m


def banco():
    m = lp.Model("Banco", limit=lp.STREET_TRIS, view=(1.0, 0.6, 1.3), sharp=lp.ORGANIC_ANGLE)
    # ripas do assento (o assento em blocos: 5 x 0,35 x 1,6, topo em 1,575) e do encosto (atrás, em -Z, até 3)
    for z in (0.52, 0.0, -0.52):
        m.box("Wood", WOOD, (4.92, 0.17, 0.47), pos=(0, 1.47, z), bevel=0.07)
    for y, z in ((2.1, -0.76), (2.72, -0.86)):
        m.box("Wood", WOOD, (4.92, 0.5, 0.15), pos=(0, y, z), rot=(-10, 0, 0), bevel=0.06)
    # laterais de ferro: perna da frente, embaixo do assento, encosto com a ponta enrolada; perna de trás; braço
    for sx in (-1, 1):
        x = sx * 2.0
        side = [(x, 0.08, 0.66), (x, 0.7, 0.62), (x, 1.32, 0.6), (x, 1.36, 0.0), (x, 1.36, -0.55), (x, 1.9, -0.72),
                (x, 2.55, -0.82), (x, 2.95, -0.88), (x, 3.05, -0.75), (x, 2.95, -0.62)]
        m.sweep("Iron", GREEN_IRON, side, 0.1, segments=8)
        m.sweep("Iron", GREEN_IRON, [(x, 0.08, -0.74), (x, 0.7, -0.7), (x, 1.36, -0.55)], 0.1, segments=8)
        arm = [(x, 2.05, -0.76), (x, 2.1, -0.3), (x, 2.02, 0.3), (x, 1.85, 0.58), (x, 1.62, 0.6), (x, 1.55, 0.45)]
        m.sweep("Iron", GREEN_IRON, arm, 0.09, segments=8)
        for z in (0.66, -0.74):
            m.lathe("Iron", GREEN_IRON, [(0.0, 0.0), (0.17, 0.0), (0.15, 0.1), (0.0, 0.14)], pos=(x, 0, z), segments=8)
    m.pivot()
    return m


def lixeira():
    m = lp.Model("Lixeira", limit=lp.STREET_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    green = lp.rgb(52, 168, 92)
    m.lathe("Bin", green, [(0.0, 0.0), (0.48, 0.0), (0.54, 0.06), (0.56, 0.3), (0.6, 1.2), (0.62, 1.36), (0.0, 1.36)],
            segments=14)
    for y in (0.4, 0.98):
        m.lathe("Band", lp.rgb(250, 250, 250), [(0.0, y - 0.07), (0.6 + 0.04 * (y - 0.3), y - 0.07),
                                                 (0.63 + 0.04 * (y - 0.3), y), (0.6 + 0.04 * (y - 0.3), y + 0.07),
                                                 (0.0, y + 0.07)], segments=14)
    lid = lp.rgb(64, 70, 84)
    m.lathe("Lid", lid, [(0.0, 1.32), (0.65, 1.32), (0.66, 1.42), (0.56, 1.54), (0.34, 1.62), (0.0, 1.64)], segments=14)
    m.sphere("Lid", lid, 0.11, pos=(0, 1.68, 0), segments=8, rings=5)
    # boca escura na frente, embaixo da tampa
    m.box("Slot", lp.rgb(30, 34, 40), (0.62, 0.16, 0.2), pos=(0, 1.2, -0.58), bevel=0.06)
    m.pivot()
    return m


def hidrante():
    m = lp.Model("Hidrante", limit=lp.STREET_TRIS, view=VIEW, sharp=lp.ORGANIC_ANGLE)
    red = lp.rgb(228, 52, 46)
    yellow = lp.rgb(255, 206, 60)
    m.lathe("Body", red, [(0.0, 0.0), (0.4, 0.0), (0.4, 0.1), (0.33, 0.16), (0.29, 0.24), (0.29, 1.0), (0.37, 1.04),
                          (0.38, 1.14), (0.0, 1.14)], segments=14)
    m.lathe("Cap", yellow, [(0.0, 1.1), (0.34, 1.1), (0.33, 1.28), (0.25, 1.44), (0.12, 1.52), (0.0, 1.53)],
            segments=14)
    m.cylinder("Cap", yellow, 0.18, 0.09, pos=(0, 1.6, 0), segments=5)  # porca de cima
    for sz in (-1, 1):
        m.cylinder("Body", red, 0.2, 0.13, pos=(0, 0.72, sz * 0.36), axis="Z", segments=10)
        m.cylinder("Cap", yellow, 0.07, 0.16, pos=(0, 0.72, sz * 0.47), axis="Z", segments=10, bevel=0.02)
    m.pivot()
    return m


def ponto_onibus():
    m = lp.Model("PontoOnibus", limit=lp.STREET_TRIS, view=(-1.0, 0.55, -1.4), sharp=lp.ORGANIC_ANGLE)
    roof = lp.rgb(36, 168, 222)
    post = lp.rgb(58, 66, 86)
    # cobertura curva (a de blocos: 8,6 x 0,35 x 3,8, de -1,7 a 2,1 em z, topo em 7,275), arredondada nas pontas
    outer, inner = [], []
    for k in range(7):
        t = k / 6
        z = -1.72 + 3.82 * t
        bump = math.sin(math.pi * t)
        outer.append((z, 7.0 + 0.275 * bump))
        inner.append((z, 6.72 + 0.2 * bump))
    m.slab("Roof", roof, lp.rounded_outline(outer + inner[::-1], [0.12] + [0] * 5 + [0.12] * 2 + [0] * 5 + [0.12],
                                            steps=2), 8.8, bevel=0.1)
    # colunas e vidro de trás com moldura (em z = 1,45, como os de blocos)
    for sx in (-1, 1):
        m.cylinder("Post", post, 6.95, 0.19, pos=(sx * 4.0, 3.475, 1.45), segments=10)
        m.sphere("Post", post, 0.24, pos=(sx * 4.0, 0.12, 1.45), scale=(1, 0.5, 1), segments=8, rings=4)
    m.box("Glass", lp.rgb(178, 226, 246), (7.6, 4.2, 0.1), pos=(0, 3.95, 1.45))
    m.loop("Post", post, [(x, y, 1.45) for x, y in lp.rounded_outline([(-3.8, 1.85), (3.8, 1.85), (3.8, 6.05),
                                                                        (-3.8, 6.05)], 0.3, steps=2)],
           0.09, normal=(0, 0, 1), segments=6)
    # banco de madeira
    for z in (0.66, 1.06):
        m.box("Wood", WOOD, (6.0, 0.16, 0.36), pos=(0, 1.36, z), bevel=0.06)
    for sx in (-1, 1):
        m.box("Post", post, (0.3, 1.28, 0.6), pos=(sx * 2.3, 0.64, 0.86), bevel=0.08)
    # painel de propaganda no lado +X (o de blocos: 0,15 x 4 x 2,4, em x = 4,25): moldura e o pôster de sorvete
    m.box("Post", post, (0.2, 4.2, 2.6), pos=(4.25, 3.9, 0.3), bevel=0.08)
    m.box("Ad", lp.rgb(255, 204, 64), (0.24, 3.8, 2.2), pos=(4.25, 3.9, 0.3))
    m.prism("Cone", lp.rgb(232, 150, 72), [(-0.42, 0.0), (0.42, 0.0), (0.0, -1.5)], 0.28, pos=(4.25, 4.0, 0.3),
            plane="ZY")
    for dz, dy, color in ((-0.32, 4.15, lp.rgb(255, 120, 178)), (0.32, 4.15, lp.rgb(120, 210, 255)),
                          (0.0, 4.55, lp.rgb(250, 250, 250))):
        m.cylinder("Scoop", color, 0.3, 0.38, pos=(4.25, dy, 0.3 + dz), axis="X", segments=12)
    # plaquinha PONTO: poste, tábua azul fina no meio da peça em blocos (x = -5,2) e moldura branca por fora do texto
    m.cylinder("Post", post, 5.56, 0.11, pos=(-5.2, 2.78, -0.6), segments=8)  # para embaixo da placa
    m.box("Sign", lp.rgb(30, 80, 160), (0.02, 1.2, 1.7), pos=(-5.2, 6.3, -0.6))
    m.loop("Rim", lp.rgb(250, 250, 250), [(-5.2, y, z) for z, y in lp.rounded_outline(
        [(-1.53, 5.62), (0.33, 5.62), (0.33, 6.98), (-1.53, 6.98)], 0.12, steps=2)], 0.08, depth_radius=0.06,
        normal=(1, 0, 0), segments=6)
    m.pivot()
    return m


def banca():
    m = lp.Model("Banca", limit=lp.STREET_TRIS, view=(1.0, 0.5, -1.4), sharp=lp.ORGANIC_ANGLE)
    green = lp.rgb(40, 152, 104)
    white = lp.rgb(250, 250, 246)
    red = lp.rgb(232, 64, 64)
    # caixa da banca (a de blocos: 5 x 3,8 x 3,2, de -1,2 a 2 em z)
    m.box("Body", green, (5.0, 3.8, 3.2), pos=(0, 1.9, 0.4), bevel=0.22, segments=2)
    m.box("Trim", white, (5.06, 0.22, 3.26), pos=(0, 0.35, 0.4), bevel=0.06)
    # teto listrado (vermelho e branco, de -2 a 2,2 em z, de 3,8 a 4,1)
    n = 7
    for k in range(n):
        x = -2.8 + 5.6 * (k + 0.5) / n
        m.box("Stripe", red if k % 2 == 0 else white, (5.6 / n + 0.01, 0.3, 4.2), pos=(x, 3.95, 0.1), bevel=0.05)
    m.box("Stripe", white, (5.7, 0.12, 4.3), pos=(0, 3.86, 0.1), bevel=0.05)
    # balcão e revistas coloridas abaixo da placa
    m.box("Trim", white, (4.6, 0.24, 0.6), pos=(0, 1.1, -1.45), bevel=0.08)
    for k, color in enumerate((lp.rgb(255, 90, 80), lp.rgb(255, 200, 61), lp.rgb(60, 190, 230), lp.rgb(255, 111, 181))):
        m.box("Mag", color, (0.82, 1.06, 0.08), pos=(-1.65 + 1.1 * k, 2.3, -1.25), rot=(-8, 0, 0), bevel=0.03)
    for k in range(3):
        m.box("Paper", white, (0.9, 0.08, 0.6), pos=(-1.2 + 1.2 * k, 1.27 + 0.0, -1.5), rot=(0, 8 * (k - 1), 0))
    # placa BANCA: a face da frente em z = -1,26 (0,1 atrás da de blocos, -1,36), entrando na caixa
    yellow = lp.rgb(255, 200, 61)
    m.box("Sign", yellow, (4.64, 0.84, 0.3), pos=(0, 3.35, -1.26 + 0.15))
    m.loop("Rim", white, [(x, y, -1.3) for x, y in lp.rounded_outline([(-2.38, 2.87), (2.38, 2.87), (2.38, 3.83),
                                                                         (-2.38, 3.83)], 0.12, steps=2)],
           0.08, depth_radius=0.06, normal=(0, 0, 1), segments=6)
    m.pivot()
    return m


def build():
    return [poste_rua(), poste_jardim(), banco(), lixeira(), hidrante(), ponto_onibus(), banca()]


if __name__ == "__main__":
    lp.run(build)
