"""O ranking: o painel dos melhores e a coroa do primeiro lugar, redondos e dourados, cada um com até lp.RANKING_TRIS (1.200)
triângulos e a peça Pivot na origem:
  PainelRanking  de pé no chão (y = 0), a tela virada para -Z. A tela útil tem SCREEN (12 x 9), com o meio em (0, 6,5) e livre de
                 moldura: ali o jogo põe a peça Screen (12 x 9 x 0,2, centro em z = -0,55) com a SurfaceGui; o fundo escuro do modelo
                 fica logo atrás dela (SCREEN_BACK). Em volta, a moldura dourada redonda com as luzinhas acesas (Luz, Neon), a coroa
                 pequena no topo, os dois pés e a base; nas costas, uma estrela dourada. Cabe em 13 de altura
  Coroa          para a cabeça do boneco (1,2 de largura): o aro com cinco pontas de bolinha, as pedras redondas (a grande, vermelha,
                 na frente) e o forro vermelho. A Pivot fica embaixo, no meio: é o ponto que encosta no alto da cabeça

Rodar: python3 avenida/art/blender/build_all.py Ranking"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Vector  # noqa: E402

from Fuga import shape_loft, shape_sleeve  # noqa: E402

GOLD = lp.rgb(255, 200, 61)
CROWN = lp.rgb(255, 214, 84)  # as bolinhas da coroa e a coroinha do painel, mais claras que o resto do ouro
GOLD_DARK = lp.rgb(240, 160, 40)
NAVY = lp.rgb(30, 36, 70)
BLUE_BASE = lp.rgb(66, 78, 150)
GLOW = lp.rgb(255, 240, 190)
RUBY = lp.rgb(240, 56, 80)
SAPPHIRE = lp.rgb(60, 150, 255)
EMERALD = lp.rgb(60, 214, 120)
VELVET = lp.rgb(206, 40, 70)

SCREEN = (12.0, 9.0)
SCREEN_Y = 6.5
SCREEN_BACK = -0.42  # a face do fundo escuro: atrás da peça Screen, que vai de z = -0,65 a -0,45
FRAME = 0.4  # o raio da moldura
GAP = 0.2  # a folga entre a tela útil e a moldura
CORNER = 1.0  # o raio do canto da linha do meio da moldura


def model(name, view):
    m = lp.Model(name, limit=lp.RANKING_TRIS, view=view, sharp=lp.ORGANIC_ANGLE)
    m.pivot()
    return m


def crown_rings(radius, base, dip, peak, flare, thick, points, per_point):
    """Os contornos de um aro de coroa (a casca de fora e a de dentro, com as pontas redondas em cima), a primeira ponta para -Z:
    base = a altura do pé do aro, dip = a do vale, peak = a da ponta; flare = quanto o alto abre; thick = a grossura."""
    n = points * per_point

    def ring(y_of, r_of):
        out = []
        for k in range(n):
            a = 2 * math.pi * k / n
            up = abs(math.cos(points * a / 2)) ** 1.5  # 1 na ponta, 0 no vale
            y = y_of(up)
            out.append((r_of(y) * math.sin(a), y, -r_of(y) * math.cos(a)))
        return out

    def outer(y):
        return radius + flare * (y - base) / (peak - base)

    def top(up):
        return dip + (peak - dip) * up

    return [ring(lambda up: base, outer), ring(top, lambda y: outer(y) - thick * 0.15), ring(top, lambda y: outer(y) - thick),
            ring(lambda up: base, lambda y: outer(y) - thick)]


def shape_ring(bm, rings):
    """Aro fechado: os contornos em volta, o último ligado ao primeiro."""
    loops = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:] + loops[:1]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))


def around(radius, y, angle):
    """O ponto a `angle` graus da frente (-Z), a `radius` do eixo, e o giro que vira o +Y de uma cúpula para fora dali."""
    a = math.radians(angle)
    return (radius * math.sin(a), y, -radius * math.cos(a)), (-90, -angle, 0)


# ---------------------------------------------------------------------------
# coroa
# ---------------------------------------------------------------------------

def coroa():
    m = model("Coroa", (0.55, 0.55, -1.4))
    r = 0.62
    m.add("Ouro", GOLD, shape_ring, rings=crown_rings(r, 0.1, 0.42, 0.8, 0.12, 0.09, 5, 6))
    m.torus("Ouro", GOLD, r - 0.02, 0.085, pos=(0, 0.09, 0), segments=24, tube_segments=5)
    m.dome("Forro", VELVET, 0.56, 0.42, pos=(0, 0.14, 0), segments=12, rings=3)
    for k in range(5):
        (x, y, z), _ = around(r + 0.085, 0.84, 72 * k)
        m.sphere("Bolinha", CROWN, 0.11, pos=(x, y, z), segments=8, rings=5)
    for k in range(5):
        big = k == 0
        pos, rot = around(r + 0.01, 0.33, 72 * k)
        m.dome("Pedra", (RUBY, SAPPHIRE, EMERALD, EMERALD, SAPPHIRE)[k], 0.13 if big else 0.1, 0.1 if big else 0.08, pos=pos, rot=rot,
               segments=10, rings=2)
    return m


# ---------------------------------------------------------------------------
# painel
# ---------------------------------------------------------------------------

def painel_ranking():
    m = model("PainelRanking", (0.55, 0.3, -1.4))
    hx, hy = SCREEN[0] / 2 + GAP + FRAME, SCREEN[1] / 2 + GAP + FRAME
    line = lp.rounded_outline([(-hx, SCREEN_Y - hy), (hx, SCREEN_Y - hy), (hx, SCREEN_Y + hy), (-hx, SCREEN_Y + hy)], CORNER, steps=3)
    # o fundo escuro da tela e a moldura redonda
    depth = 0.75
    m.prism("Tela", NAVY, line, depth, pos=(0, 0, SCREEN_BACK + depth / 2), plane="XY")
    m.loop("Moldura", GOLD, [(x, y, -0.2) for x, y in line], FRAME, 0.62, normal=(0, 0, 1), segments=8)
    # as luzinhas, na frente da moldura (no meio do alto fica a coroa)
    spots = [(x, hy) for x in (-4.4, -2.2, 2.2, 4.4)] + [(x, -hy) for x in (-4.5, -1.5, 1.5, 4.5)] + [
        (s * hx, y) for s in (-1, 1) for y in (-3.0, 0.0, 3.0)]
    for x, y in spots:
        m.add("Luz", GLOW, shape_sleeve, lp.place((x, SCREEN_Y + y, -0.77), (-90, 0, 0)), "Neon", profile=[(0.27, -0.2), (0.2, 0.13), (0, 0.2)],
              segments=8)
    # os pés e a base
    for s in (-1, 1):
        m.add("Pe", GOLD_DARK, shape_sleeve, lp.place((s * 3.6, 0, -0.15)), profile=[(0.75, 0.4), (0.44, 0.8), (0.44, 1.35)], segments=8)
    base = lp.rounded_outline([(-5.4, -1.3), (5.4, -1.3), (5.4, 1.3), (-5.4, 1.3)], 1.2, steps=3)
    rings = [[(x * k, y, z * j) for x, z in base] for k, j, y in ((1.0, 1.0, 0.0), (1.0, 1.0, 0.32), (0.975, 0.9, 0.5))]
    m.add("Base", BLUE_BASE, shape_loft, rings=rings, end=(0, 0.5, 0))
    # a coroa pequena no topo, achatada, montada na moldura, com as pedras na frente
    where = lp.place((0, SCREEN_Y + hy - 0.1, -0.25), scale=(1, 1, 0.62))
    m.add("Coroa", CROWN, shape_loft, where, rings=crown_rings(1.25, 0.0, 0.62, 1.22, 0.35, 0.3, 5, 4))
    for k in range(5):
        pos, _ = around(1.5, 1.3, 72 * k)
        m.sphere("Coroa", CROWN, 0.17, pos=tuple(where @ Vector(pos)), segments=6, rings=3)
    for k, color in ((-1, SAPPHIRE), (0, RUBY), (1, SAPPHIRE)):
        pos, rot = around(1.36, 0.42 if k else 0.5, 38 * k)
        m.dome("Pedra", color, 0.17 if k else 0.24, 0.14, pos=tuple(where @ Vector(pos)), rot=rot, segments=8, rings=2)
    # nas costas, a estrela dourada
    star = [((1.7 if k % 2 == 0 else 0.8) * math.sin(math.pi * k / 5), (1.7 if k % 2 == 0 else 0.8) * math.cos(math.pi * k / 5)) for k in range(10)]
    m.prism("Estrela", CROWN, star, 0.2, pos=(0, SCREEN_Y, SCREEN_BACK + depth), plane="XY")
    return m


def build():
    return [painel_ranking(), coroa()]


if __name__ == "__main__":
    lp.run(build)
