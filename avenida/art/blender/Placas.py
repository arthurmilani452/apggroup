"""Placas das lojas (fase 3), no frame da versão em blocos (peça Pivot na origem). As entradas das zonas são do Entradas.py.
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

VIEW_SIGN = (0.35, 0.3, -1.0)  # de frente para a placa (-Z)
DARK = lp.rgb(56, 58, 70)


def rim(m, label, color, u, v, offset, radius, depth, corner, material="", segments=8):
    """Moldura (tubo achatado) em volta da área de texto u x v da placa (que olha -Z) a `offset` para fora."""
    (u0, u1), (v0, v1) = u, v
    ring = lp.rounded_outline([(u0 - offset, v0 - offset), (u1 + offset, v0 - offset), (u1 + offset, v1 + offset),
                               (u0 - offset, v1 + offset)], corner, steps=3)
    m.loop(label, color, [(a, b, 0.0) for a, b in ring], radius, depth_radius=depth, normal=(0, 0, 1), segments=segments, material=material)


def bulbs(m, color, xs, ys, z, size=0.28):
    """Lâmpadas (calota achatada, de Neon) na frente da moldura, viradas para -Z."""
    for x in xs:
        for y in ys:
            m.lathe("Bulb", color, [(size, 0.0), (0.9 * size, 0.25 * size), (0.5 * size, 0.42 * size), (0.0, 0.48 * size)],
                    pos=(x, y, z), rot=(-90, 0, 0), segments=6, material="Neon")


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
    rim(m, "Frame", st["rim"], SIGN_X, SIGN_V, 0.3, 0.3, 0.45, 0.6, material=material, segments=6)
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
    return [placa(s) for s in SHOPS]


if __name__ == "__main__":
    lp.run(build)
