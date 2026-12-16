"""Arcos das zonas e placas das lojas (fase 3), no frame da versão em blocos (chão em y = 0, peça Pivot na origem):
  ArcoZona1: o arco grande da boca da avenida (world.build_main_arch): colunas creme, viga azul-marinho, o nome do jogo
    num painel com moldura dourada acesa e bolas douradas em cima, e a placa da zona 1 pendurada em correntes
  ArcoZona2 a ArcoZona5: decor.zone_arch(half = 26) com as cores de cada zona (world.build_avenue): pilares arredondados,
    viga com mãos-francesas em arco, placa com moldura, um enfeite em cima de cada pilar (estrela-do-mar na Praia,
    cacto no Deserto, bola de neon na Cidade Neon, bola dourada no Bairro Nobre) e bandeirinhas embaixo da viga (menos
    na Cidade Neon, que tem as faixas de neon nos pilares e a moldura acesa)
  Placa<Loja>: a placa do nome em cima do telhado (shops.build_shop), na cor do PALETTE da loja, com moldura, lâmpadas
    e um desenho de cada lado (copo e coxinha, coco e estrela, gota e bomba, raios, diamantes). Origem no topo do telhado
    embaixo do centro da placa, frente (-Z) para a pista.

O texto continua sendo o SurfaceGui da peça em blocos (o Swaps deixa a peça transparente): a face do modelo embaixo do
texto fica 0,1 atrás da face da peça em blocos e nada do modelo fica na frente do texto (só em volta dele)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

VIEW_ARCH = (1.4, 0.45, -0.75)  # de frente para a placa (o arco olha -X), um pouco de lado
VIEW_SIGN = (0.35, 0.3, -1.0)  # de frente para a placa (-Z)
DARK = lp.rgb(56, 58, 70)


def rim(m, label, color, plane, u, v, offset, radius, depth, corner, material="", segments=8, at=0.0):
    """Moldura (tubo achatado) em volta da área de texto u x v (faixas no plano da placa) a `offset` para fora.
    plane "ZY" (placa dos arcos, olha ±X) ou "XY" (placa das lojas, olha -Z); at = posição no eixo da normal."""
    (u0, u1), (v0, v1) = u, v
    ring = lp.rounded_outline([(u0 - offset, v0 - offset), (u1 + offset, v0 - offset), (u1 + offset, v1 + offset),
                               (u0 - offset, v1 + offset)], corner, steps=3)
    if plane == "ZY":
        pts, normal = [(at, b, a) for a, b in ring], (1, 0, 0)
    else:
        pts, normal = [(a, b, at) for a, b in ring], (0, 0, 1)
    m.loop(label, color, pts, radius, depth_radius=depth, normal=normal, segments=segments, material=material)


def bulbs(m, color, xs, ys, z, size=0.28):
    """Lâmpadas (calota achatada, de Neon) na frente da moldura, viradas para -Z."""
    for x in xs:
        for y in ys:
            m.lathe("Bulb", color, [(size, 0.0), (0.9 * size, 0.25 * size), (0.5 * size, 0.42 * size), (0.0, 0.48 * size)],
                    pos=(x, y, z), rot=(-90, 0, 0), segments=6, material="Neon")


def pennants(m, colors, y, half, n=12):
    """Bandeirinhas de festa embaixo da viga (de y para baixo), entre os pilares."""
    for k in range(n):
        z = -half + 2 * half * (k + 0.5) / n
        w = half / n * 0.8
        m.prism("Flag", colors[k % len(colors)], [(z - w, y), (z + w, y), (z, y - 1.3)], 0.12, plane="ZY")


# ---------------------------------------------------------------------------
# arcos
# ---------------------------------------------------------------------------

ZONES = {
    # cores que o world.build_avenue passa ao decor.zone_arch
    2: dict(pillar=lp.rgb(250, 250, 250), beam=lp.rgb(46, 214, 200), board=lp.rgb(46, 214, 200), top="star",
            flags=[lp.rgb(255, 204, 60), lp.rgb(255, 111, 181), lp.rgb(250, 250, 250)]),
    3: dict(pillar=lp.rgb(205, 120, 80), beam=lp.rgb(170, 90, 65), board=lp.rgb(240, 220, 160), top="cactus",
            flags=[lp.rgb(255, 160, 40), lp.rgb(240, 220, 160), lp.rgb(90, 170, 90)]),
    4: dict(pillar=lp.rgb(34, 34, 48), beam=lp.rgb(26, 26, 38), board=lp.rgb(22, 22, 32), top="neon",
            neon=lp.rgb(163, 91, 255)),
    5: dict(pillar=lp.rgb(250, 250, 250), beam=lp.rgb(255, 200, 61), board=lp.rgb(40, 90, 50), top="gold",
            flags=[lp.rgb(40, 90, 50), lp.rgb(255, 200, 61)]),
}
HALF = 26.0  # meia distância entre os pilares
H = 17.0  # altura dos pilares
SIGN_Z, SIGN_Y = (-13.0, 13.0), (17.8, 23.0)  # área do texto da placa da zona (26 x 5,2, faces em x = ±0,4)


def topper(m, kind, z, y, st, k=1.6):
    """Enfeite em cima do pilar (em z, a partir de y), k vezes o tamanho do desenho."""
    if kind == "star":
        star = [((1.25 if i % 2 == 0 else 0.55) * math.sin(math.pi * i / 5),
                 1.3 + (1.25 if i % 2 == 0 else 0.55) * math.cos(math.pi * i / 5)) for i in range(10)]
        m.slab("Star", lp.rgb(255, 140, 60), [(z + k * a, y + k * b) for a, b in star], 0.7, bevel=0.2, segments=1)
    elif kind == "cactus":
        green = lp.rgb(64, 168, 86)
        m.lathe("Cactus", green, [(0.45, 0.0), (0.5, 0.2), (0.5, 1.9), (0.36, 2.3), (0.0, 2.42)], pos=(0, y, z),
                scale=k, segments=10)
        for s in (-1, 1):
            arm = [(0.0, 0.9 + 0.3 * s), (s * 0.85, 0.95 + 0.3 * s), (s * 0.9, 1.4 + 0.3 * s), (s * 0.88, 1.75 + 0.3 * s)]
            m.sweep("Cactus", green, [(0, y + k * b, z + k * a) for a, b in arm], 0.26 * k, segments=8)
        m.sphere("Flower", lp.rgb(255, 104, 172), 0.24 * k, pos=(0, y + 2.42 * k, z), segments=6, rings=4)
    elif kind == "neon":
        k = 1.35
        m.lathe("Base", st["beam"], [(0.0, 0.0), (0.9, 0.0), (0.7, 0.5), (0.4, 0.75), (0.0, 0.75)], pos=(0, y, z),
                scale=k, segments=10)
        m.sphere("Neon", st["neon"], 0.95 * k, pos=(0, y + 1.55 * k, z), segments=12, rings=8, material="Neon")
    else:
        k = 1.35
        m.lathe("Base", st["pillar"], [(0.0, 0.0), (1.0, 0.0), (0.85, 0.35), (0.45, 0.6), (0.4, 0.8), (0.0, 0.8)],
                pos=(0, y, z), scale=k, segments=12)
        m.sphere("Gold", st["beam"], 0.95 * k, pos=(0, y + 1.65 * k, z), segments=10, rings=6, material="Metal")


def arco_zona(n):
    st = ZONES[n]
    m = lp.Model(f"ArcoZona{n}", limit=lp.STREET_TRIS, view=VIEW_ARCH, sharp=lp.ORGANIC_ANGLE)
    for s in (-1, 1):
        z = s * HALF
        m.box("Foot", st["beam"], (4.0, 1.2, 4.0), pos=(0, 0.6, z), bevel=0.3)
        m.box("Pillar", st["pillar"], (3.2, H - 1.4, 3.2), pos=(0, 1.2 + (H - 1.4) / 2, z), bevel=0.4)
        m.box("Foot", st["beam"], (3.5, 0.6, 3.5), pos=(0, 6.0, z), bevel=0.2)  # faixa no meio do pilar
        m.box("Foot", st["beam"], (4.0, 0.8, 4.0), pos=(0, H + 0.4, z), bevel=0.3)
        topper(m, st["top"], z, H + 0.8, st)
        # mão-francesa em arco entre o pilar e a viga
        brace = [(s * (HALF - 1.6), 11.4), (s * (HALF - 1.6), 15.0), (s * (HALF - 5.0), 15.0)]
        brace += [(s * (HALF - 5.0 + 3.4 * math.cos(a)), 11.4 + 3.6 * math.sin(a))
                  for a in (math.pi / 2 * k / 6 for k in range(5, 0, -1))]  # arco côncavo, do alto até o pilar
        m.slab("Beam", st["beam"], [(zz, yy) for zz, yy in brace], 1.6, plane="ZY", bevel=0.2, segments=1)
        if n == 4:
            for x in (-1.62, 1.62):
                m.box("Neon", st["neon"], (0.12, H - 3.0, 0.5), pos=(x, H / 2 + 0.3, z), material="Neon")
    m.box("Beam", st["beam"], (2.6, 2.0, 2 * HALF - 3.2), pos=(0, H - 1.0, 0), bevel=0.4)
    if "flags" in st:
        pennants(m, st["flags"], H - 2.0, HALF - 5.2)
    # placa: tábua com as faces 0,1 atrás das da peça em blocos (x = ±0,3), moldura e pernas até a viga
    m.box("Board", st["board"], (0.6, SIGN_Y[1] - SIGN_Y[0] + 0.2, SIGN_Z[1] - SIGN_Z[0] + 0.2),
          pos=(0, (SIGN_Y[0] + SIGN_Y[1]) / 2, 0))
    frame = st["neon"] if n == 4 else st["beam"]
    rim(m, "Frame", frame, "ZY", SIGN_Z, SIGN_Y, 0.3, 0.3, 0.4, 0.7, material="Neon" if n == 4 else "", segments=6)
    for z in (-9.0, 9.0):
        m.cylinder("Beam", st["beam"], 0.6, 0.4, pos=(0, H + 0.2, z), segments=8)
    m.pivot()
    return m


def arco_zona1():
    """O arco grande da boca da avenida (world.build_main_arch: pilares 4,2 de lado, 22 de altura, metade 26)."""
    navy, gold, cream, red = lp.rgb(22, 33, 62), lp.rgb(255, 200, 61), lp.rgb(238, 234, 226), lp.rgb(200, 60, 50)
    m = lp.Model("ArcoZona1", limit=lp.STREET_TRIS, view=VIEW_ARCH, sharp=lp.ORGANIC_ANGLE)
    title_z, title_y = (-28.0, 28.0), (22.4, 30.4)  # o nome do jogo (56 x 8, faces em x = ±0,8)
    sign_z, sign_y = (-11.0, 11.0), (13.4, 17.8)  # a placa da zona 1 (22 x 4,4, faces em x = ±0,4)
    for s in (-1, 1):
        z = s * 26.0
        m.box("Foot", navy, (5.4, 2.0, 5.4), pos=(0, 0.95, z), bevel=0.4)
        m.cylinder("Pillar", cream, 19.4, 2.05, pos=(0, 1.9 + 9.7, z), segments=14)
        m.lathe("Gold", gold, [(0.0, 5.4), (2.25, 5.4), (2.35, 6.0), (2.25, 6.6), (0.0, 6.6)], pos=(0, 0, z),
                segments=12, material="Metal")
        # capitel dourado embaixo do painel do nome (o painel começa em 22,4)
        m.lathe("Gold", gold, [(0.0, 21.2), (2.05, 21.2), (2.6, 21.55), (2.8, 21.75), (0.0, 21.75)], pos=(0, 0, z),
                segments=12, material="Metal")
        # bolas douradas em cima do painel, sobre os pilares
        m.lathe("Gold", gold, [(0.0, 31.0), (0.75, 31.0), (0.5, 31.45), (0.0, 31.5)], pos=(0, 0, z), segments=8,
                material="Metal")
        m.sphere("Gold", gold, 1.15, pos=(0, 32.55, z), segments=10, rings=7, material="Metal")
    m.box("Beam", navy, (3.2, 2.3, 50.0), pos=(0, 20.6, 0), bevel=0.45)
    # painel do nome (azul-marinho) com moldura dourada acesa (o de blocos tem frisos de neon dourado em cima e embaixo)
    m.box("Board", navy, (1.4, title_y[1] - title_y[0] + 0.2, title_z[1] - title_z[0] + 0.2),
          pos=(0, (title_y[0] + title_y[1]) / 2, 0))
    rim(m, "Glow", gold, "ZY", title_z, title_y, 0.35, 0.35, 0.8, 1.0, material="Neon", segments=8)
    # placa da zona 1 pendurada embaixo da viga em duas correntes
    m.box("Sign", red, (0.6, sign_y[1] - sign_y[0] + 0.2, sign_z[1] - sign_z[0] + 0.2),
          pos=(0, (sign_y[0] + sign_y[1]) / 2, 0))
    rim(m, "Rim", lp.rgb(250, 250, 250), "ZY", sign_z, sign_y, 0.25, 0.25, 0.4, 0.6, segments=6)
    for z in (-9.0, 9.0):
        m.cylinder("Chain", DARK, 1.25, 0.09, pos=(0, 18.3 + 0.6, z), segments=6)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# placas das lojas
# ---------------------------------------------------------------------------

# a placa em blocos (shops.build_shop): 39 x 7,778 x 0,9, centro 4,744 acima do topo do telhado; pernas em x = ±13,5
SIGN_X, SIGN_V = (-19.5, 19.5), (0.856, 8.633)
FRONT = -0.35  # face da frente do modelo: 0,1 atrás da da placa em blocos (-0,45)

SHOPS = {
    # cor da placa (shops.PALETTE["sign"]), moldura, lâmpadas
    "Pastelaria": dict(board=lp.rgb(200, 60, 50), rim=lp.rgb(255, 232, 170), bulb=lp.rgb(255, 236, 170)),
    "Quiosque": dict(board=lp.rgb(46, 214, 200), rim=lp.rgb(250, 250, 250), bulb=lp.rgb(255, 250, 220)),
    "Posto": dict(board=lp.rgb(90, 150, 80), rim=lp.rgb(255, 204, 60), bulb=lp.rgb(255, 236, 170)),
    "Eletronicos": dict(board=lp.rgb(22, 22, 32), rim=lp.rgb(163, 91, 255), bulb=lp.rgb(46, 230, 214), neon=True),
    "Joalheria": dict(board=lp.rgb(40, 90, 50), rim=lp.rgb(255, 200, 61), bulb=lp.rgb(255, 255, 255), metal=True),
}


ICON_X = 21.25  # centro dos desenhos dos lados: 2,2 de largura no máximo (a placa inteira fica a até 15% da de blocos)


def icon(m, shop, x, side):
    """Desenho de um lado da placa (x = centro, side = -1 ou +1), em pé no telhado, com 2,2 de largura e 0,9 de
    espessura no máximo (a moldura vai até 20,1; a placa inteira até 22,35, 15% mais larga que a de blocos)."""
    d = 0.9
    white, red, yellow = lp.rgb(250, 250, 250), lp.rgb(230, 60, 60), lp.rgb(255, 210, 60)
    drop = [(x + 1.1 * math.sin(a), 1.25 - 1.1 * math.cos(a)) for a in (math.radians(-125 + 250 * k / 12)
                                                                       for k in range(13))]
    if shop == "Pastelaria":
        if side < 0:  # copo de refri com canudo
            m.slab("Cup", white, [(x - 0.75, 0.0), (x + 0.75, 0.0), (x + 1.05, 3.9), (x - 1.05, 3.9)], d, plane="XY",
                   bevel=0.15, segments=1)
            m.box("Cup", red, (1.98, 0.7, d + 0.04), pos=(x, 2.55, 0), bevel=0.08)
            m.box("Straw", yellow, (0.26, 1.9, 0.26), pos=(x + 0.35, 4.6, 0), rot=(0, 0, -12))
        else:  # coxinha dourada
            m.slab("Coxinha", lp.rgb(228, 152, 58), drop + [(x, 4.7)], d, plane="XY", bevel=0.25, segments=1)
    elif shop == "Quiosque":
        if side < 0:  # coco verde com canudo e guarda-chuvinha
            m.cylinder("Coco", lp.rgb(96, 176, 74), d, 1.05, pos=(x, 1.2, 0), axis="Z", segments=14, bevel=0.15)
            m.box("Straw", lp.rgb(255, 111, 181), (0.24, 1.8, 0.24), pos=(x + 0.4, 2.7, 0), rot=(0, 0, -14))
            m.box("Stick", white, (0.1, 1.5, 0.1), pos=(x - 0.4, 2.85, 0), rot=(0, 0, 10))
            m.prism("Umbrella", yellow, [(x - 1.05, 3.55), (x + 0.15, 3.55), (x - 0.5, 4.25)], 0.4, plane="XY")
        else:  # estrela-do-mar
            pts = [(x + (1.12 if k % 2 == 0 else 0.5) * math.sin(math.pi * k / 5),
                    2.2 + (1.12 if k % 2 == 0 else 0.5) * math.cos(math.pi * k / 5)) for k in range(10)]
            m.slab("Star", lp.rgb(255, 140, 60), pts, d, plane="XY", bevel=0.14, segments=1)
    elif shop == "Posto":
        if side < 0:  # gota de combustível
            m.slab("Drop", lp.rgb(240, 64, 56), drop + [(x, 4.7)], d, plane="XY", bevel=0.25, segments=1)
        else:  # bomba de gasolina com a mangueira
            m.box("Pump", lp.rgb(240, 64, 56), (1.5, 4.0, d), pos=(x - 0.3, 2.0, 0), bevel=0.2)
            m.box("Window", white, (1.0, 0.8, d + 0.04), pos=(x - 0.3, 3.1, 0), bevel=0.08)
            m.sweep("Hose", DARK, [(x + 0.45, 2.6, 0), (x + 0.9, 2.35, 0), (x + 1.0, 1.3, 0), (x + 0.8, 0.5, 0)], 0.1,
                    segments=6)
    elif shop == "Eletronicos":  # raio de neon dos dois lados
        bolt = [(-0.48, 5.6), (1.04, 5.6), (0.16, 3.3), (1.12, 3.3), (-0.8, 0.0), (-0.08, 2.5), (-1.04, 2.5)]
        m.prism("Bolt", lp.rgb(255, 226, 60), [(x + side * bx, by) for bx, by in bolt], d, plane="XY",
                material="Neon")
    elif shop == "Joalheria":  # diamante dos dois lados
        gem = [(x - 1.1, 3.7), (x - 0.65, 4.4), (x + 0.65, 4.4), (x + 1.1, 3.7), (x, 0.9)]
        m.prism("Gem", lp.rgb(120, 220, 255), gem, d, plane="XY")
        m.prism("Shine", lp.rgb(230, 250, 255), [(x - 0.65, 4.4), (x + 0.65, 4.4), (x, 3.7)], d + 0.04, plane="XY")


def placa(shop):
    st = SHOPS[shop]
    m = lp.Model(f"Placa{shop}", limit=lp.STREET_TRIS, view=VIEW_SIGN, sharp=lp.ORGANIC_ANGLE)
    cy = (SIGN_V[0] + SIGN_V[1]) / 2
    # tábua: a face da frente em z = -0,35 (o texto do jogo fica 0,1 na frente dela)
    m.box("Board", st["board"], (39.2, SIGN_V[1] - SIGN_V[0] + 0.2, 0.7), pos=(0, cy, 0))
    material = "Neon" if st.get("neon") else ("Metal" if st.get("metal") else "")
    rim(m, "Frame", st["rim"], "XY", SIGN_X, SIGN_V, 0.3, 0.3, 0.45, 0.6, material=material, segments=6)
    # lâmpadas na frente da moldura, em cima e embaixo
    xs = [-18.0 + 36.0 * k / 9 for k in range(10)]
    bulbs(m, st["bulb"], xs, [SIGN_V[1] + 0.3, SIGN_V[0] - 0.3], -0.42)
    # pernas até o telhado (as de blocos ficam em x = ±13,5)
    for x in (-13.5, 13.5):
        m.cylinder("Leg", DARK, 0.6, 0.28, pos=(x, 0.3, 0), segments=8)
        m.lathe("Leg", DARK, [(0.0, 0.0), (0.45, 0.0), (0.38, 0.12), (0.0, 0.16)], pos=(x, 0, 0), segments=8)
    for side in (-1, 1):
        icon(m, shop, side * ICON_X, side)
    m.pivot()
    return m


def build():
    return [arco_zona1()] + [arco_zona(n) for n in (2, 3, 4, 5)] + [placa(s) for s in SHOPS]


if __name__ == "__main__":
    lp.run(build)
