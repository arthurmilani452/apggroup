"""
Trampolins (fase 3, Task 14): as medidas do modelo do Blender (art/blender/Trampolim.py) num lugar só, para o desenho, o
gerador (props.py / world.py) e os testes baterem.

O modelo Trampolim é desenhado na escala 1, no frame da âncora (chão em y = 0, centro em x = z = 0), com 10 de diâmetro:
molas e pés embaixo, a borda acolchoada em volta e a lona (a peça Lona, que o Swaps junta num Model filho com o pivô em
LONA_POINT e o UpVector para cima: a tela afunda a lona com Model:PivotTo(pivô * CFrame.new(0, -d, 0))).
  solid_boxes()  a Hitbox: o cilindro da base, até a altura da lona (o jogador pisa nele; o modelo é só visual)
  BOUNCE         a peça fantasma Bounce em cima da lona (CanTouch ligado, sem colisão nem consulta): o servidor lança
                 quem encosta nela
Segurança de criança: quem pula 30 studs tem de cair longe de muro, cerca e telhado de base ou loja (MIN_CLEAR).
"""
import math

MODEL = "Trampolim"
DIAMETER = 10.0  # a base e a borda
MAT_TOP = 2.4  # o topo da lona, em repouso
MAT_RADIUS = 4.1
LONA_POINT = (0.0, MAT_TOP, 0.0)
LONA_AXIS = (0.0, 1.0, 0.0)
SPIN = {MODEL: {"Lona": (LONA_POINT, LONA_AXIS)}}

# peça Bounce: cilindro de BOUNCE["diameter"] e BOUNCE["height"], do MAT_TOP - below ao MAT_TOP + above
BOUNCE = dict(diameter=8.4, below=0.1, above=0.7)

MIN_CLEAR = 40.0  # studs livres entre a borda do trampolim e muro, cerca ou telhado de base ou loja


def solid_boxes():
    """A Hitbox do trampolim, no frame da âncora, na escala 1: (cx, cy, cz, sx, sy, sz, redondo)."""
    return [(0.0, MAT_TOP / 2, 0.0, DIAMETER, MAT_TOP, DIAMETER, True)]


def bounce_box():
    """A peça Bounce: (cx, cy, cz, diâmetro, altura) no frame da âncora."""
    h = BOUNCE["below"] + BOUNCE["above"]
    return (0.0, MAT_TOP - BOUNCE["below"] + h / 2, 0.0, BOUNCE["diameter"], h)


def _rect_gap(px, pz, cx, cz, ax, az, ha, hb):
    """Distância do ponto (px, pz) a um retângulo de centro (cx, cz), meio-comprimento ha no rumo (ax, az) e meia-largura hb."""
    dx, dz = px - cx, pz - cz
    u, w = dx * ax + dz * az, -dx * az + dz * ax
    return math.hypot(max(abs(u) - ha, 0.0), max(abs(w) - hb, 0.0))


def wall_gap(x, z, plots, shops):
    """Menor distância do ponto (x, z) a uma base ou a uma loja. plots: [(ângulo em graus)] de MAP["PlotAngles"] com
    PlotRadius, PlotWidth e PlotDepth; shops: [(cx, cz, largura, profundidade)] de shops.footprint."""
    best = math.inf
    for cx, cz, ax, az, ha, hb in plots:
        best = min(best, _rect_gap(x, z, cx, cz, ax, az, ha, hb))
    for cx, cz, w, d in shops:
        best = min(best, _rect_gap(x, z, cx, cz, 1.0, 0.0, w / 2, d / 2))
    return best


def plot_rects(map_, angles=None):
    """Os retângulos das bases como (cx, cz, ax, az, meio-comprimento, meia-largura): ax,az é o rumo da tangente (a largura
    do terreno), que olha a praça."""
    out = []
    for ang in angles or map_["PlotAngles"]:
        th = math.radians(ang)
        out.append((map_["PlotRadius"] * math.cos(th), map_["PlotRadius"] * math.sin(th), -math.sin(th), math.cos(th),
                    map_["PlotWidth"] / 2, map_["PlotDepth"] / 2))
    return out
