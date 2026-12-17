"""Bichos do mar da Praia (fase 3, Task 31; spec A.9 item 7): o peixe e o golfinho que saltam (a tela de cada jogador clona
poucos e reaproveita: StarterPlayerScripts/WorldLife, atributos Fish e Dolphin). Desenho animado: gordinhos, redondos, olhões,
cores fortes e poucos triângulos.

Os dois com a peça Pivot no MEIO DO CORPO (o ponto que anda no arco do salto), o nariz para -Z (a frente) e as costas para +Y:
a tela põe o clone com CFrame.lookAt(ponto, ponto + direção do arco).
  Peixe     uns 3 studs: o corpo (Corpo em cima, a tela pinta cada peixe de uma cor do Config.WorldLife.Fish.Colors; a Barriga
            clara embaixo), o rabo em leque, a nadadeira das costas e as dos lados (Barbatana, a tela escurece da cor do
            corpo), os olhões dos lados (Olho, Pupila) e a boquinha (Boca)
  Golfinho  uns 9 studs: o corpo do torno (o melão da cabeça e o bico), azul em cima (Corpo) e claro embaixo (Barriga), a
            nadadeira das costas em foice, as dos lados e o rabo deitado em dois lóbulos (Barbatana), os olhos, o sorriso ao
            longo do bico
            (Boca) e o respiro no alto
O corpo é cortado num plano deitado (bisect) em duas metades de cor (a emenda fica igual dos dois lados).

Rodar: python3 avenida/art/blender/build_all.py Mar"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import bmesh  # noqa: E402,I001

SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: redondo com poucos triângulos
TRIS = {"Peixe": 800, "Golfinho": 1500}

FISH = lp.rgb(255, 150, 40)  # o laranja de antes da tela pintar (Config.WorldLife.Fish.Colors[1])
FISH_FIN = lp.rgb(230, 105, 30)
CREAM = lp.rgb(255, 238, 200)
LIPS = lp.rgb(240, 90, 110)
DOLPHIN = lp.rgb(92, 152, 214)
DOLPHIN_FIN = lp.rgb(76, 132, 196)
BELLY = lp.rgb(232, 242, 250)
WHITE = lp.rgb(255, 255, 255)
PUPIL = lp.rgb(24, 26, 34)
DARK = lp.rgb(40, 52, 76)


def half(builder, keep_above, level, normal=(0.0, 1.0, 0.0)):
    """A forma de `builder` cortada no plano (pelo ponto `level` vezes a normal, no espaço da forma antes do giro): só a parte
    de cima (keep_above) ou a de baixo. As duas metades emendam sem fresta."""
    def build(bm, **kw):
        builder(bm, **kw)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        co = tuple(level * c for c in normal)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=normal, clear_inner=keep_above,
                               clear_outer=not keep_above)
    return build


def eye(m, pos, out, r=0.26, pupil=0.15):
    """O olho (branco) em `pos` e a pupila para `out` (a direção para onde ele olha)."""
    n = math.sqrt(sum(c * c for c in out))
    d = tuple(c / n for c in out)
    m.sphere("Olho", WHITE, r, pos=pos, segments=10, rings=6)
    m.sphere("Pupila", PUPIL, pupil, pos=tuple(p + (r - 0.5 * pupil) * c for p, c in zip(pos, d)), segments=8, rings=5)


# ---------------------------------------------------------------------------
# peixe
# ---------------------------------------------------------------------------

def peixe():
    m = lp.Model("Peixe", limit=TRIS["Peixe"], view=(1.0, 0.45, -0.9), sharp=SHARP)
    m.pivot()
    m.separate("Corpo")  # a tela pinta o Corpo e a Barbatana de cada peixe: peças só deles
    m.separate("Barbatana")
    body = dict(radius=1.0, segments=12, rings=8, scale=(0.55, 0.75, 1.2))
    where = lp.place((0, 0, -0.2))
    m.add("Corpo", FISH, half(lp.shape_sphere, True, -0.12), where, **body)
    m.add("Barriga", CREAM, half(lp.shape_sphere, False, -0.12), where, **body)
    # o rabo em leque atrás (+Z), a nadadeira das costas e as dos lados
    m.prism("Barbatana", FISH_FIN, [(0.72, 0.14), (1.58, 0.74), (1.36, 0.0), (1.58, -0.74), (0.72, -0.14)], 0.16, plane="ZY")
    m.prism("Barbatana", FISH_FIN, [(-0.55, 0.6), (-0.15, 1.05), (0.4, 0.98), (0.62, 0.5)], 0.12, plane="ZY")
    for sx in (-1, 1):
        m.blob("Barbatana", FISH_FIN, 1.0, pos=(sx * 0.5, -0.22, 0.0), rot=(20, sx * 30, sx * -35), scale=(0.07, 0.22, 0.4),
               subdivisions=1)
        eye(m, (sx * 0.38, 0.25, -0.85), (sx * 1.0, 0.15, -0.55))
    m.blob("Boca", LIPS, 1.0, pos=(0, -0.06, -1.36), scale=(0.24, 0.15, 0.14), subdivisions=1)
    return m


# ---------------------------------------------------------------------------
# golfinho
# ---------------------------------------------------------------------------

# o perfil do torno (raio, posição ao longo do corpo: do rabo, -, ao nariz, +); o torno gira em volta do Y e depois deita
# (-90 graus em X: o +Y vira -Z, o nariz para a frente, e o Z do torno vira o +Y)
PROFILE = [(0.0, -4.3), (0.24, -4.0), (0.46, -3.1), (0.95, -1.8), (1.24, -0.5), (1.3, 0.6), (1.15, 1.7), (0.82, 2.5),
           (0.46, 3.0), (0.32, 3.7), (0.19, 4.25), (0.0, 4.4)]
WIDE = 0.9  # o corpo um pouco mais estreito que alto
LAY = (-90, 0, 0)
BELLY_CUT = -0.3  # a emenda do azul com a barriga, em y


def radius_at(z):
    """O raio do corpo do golfinho em z (o perfil, de -Z, o nariz, a +Z, o rabo)."""
    y = -z
    for (r0, y0), (r1, y1) in zip(PROFILE, PROFILE[1:]):
        if y0 <= y <= y1:
            return r0 + (r1 - r0) * (y - y0) / (y1 - y0)
    return 0.0


def golfinho():
    m = lp.Model("Golfinho", limit=TRIS["Golfinho"], view=(1.0, 0.5, -1.0), sharp=SHARP)
    m.pivot()
    body = dict(profile=PROFILE, segments=14)
    where = lp.place((0, 0, 0), LAY, (WIDE, 1.0, 1.0))
    # o corte no espaço do torno: o Z dele vira o +Y do modelo
    m.add("Corpo", DOLPHIN, half(lp.shape_lathe, True, BELLY_CUT, (0.0, 0.0, 1.0)), where, **body)
    m.add("Barriga", BELLY, half(lp.shape_lathe, False, BELLY_CUT, (0.0, 0.0, 1.0)), where, **body)
    # a nadadeira das costas em foice, puxada para trás (+Z); a base dentro do corpo
    m.prism("Barbatana", DOLPHIN_FIN, [(-0.5, 0.95), (0.25, 1.9), (0.95, 2.5), (1.02, 2.25), (0.9, 1.75), (1.2, 0.95)], 0.24,
            plane="ZY")
    for sx in (-1, 1):
        # o rabo deitado: um lóbulo achatado de cada lado, aberto para trás
        m.blob("Barbatana", DOLPHIN_FIN, 1.0, pos=(sx * 0.62, 0.0, 4.45), rot=(0, -sx * 25, 0), scale=(0.72, 0.08, 0.32),
               subdivisions=2)
        m.blob("Barbatana", DOLPHIN_FIN, 1.0, pos=(sx * 1.05, -0.65, -1.0), rot=(30, sx * 35, sx * -40), scale=(0.1, 0.34, 0.72),
               subdivisions=2)
        eye(m, (sx * 0.78, 0.3, -2.2), (sx * 1.0, 0.2, -0.45), r=0.28, pupil=0.16)
        # o sorriso: um fio escuro ao longo de cada lado do bico, do canto da boca à ponta (rente ao corpo, que é uma elipse
        # de meia largura WIDE * raio e meia altura raio)
        pts = []
        for z, a in ((-2.55, -18), (-3.05, -28), (-3.6, -34), (-4.1, -40)):
            r = radius_at(z) + 0.015
            pts.append((sx * WIDE * r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z))
        m.sweep("Boca", DARK, pts, 0.045, segments=5)
    m.sphere("Respiro", DARK, 0.12, pos=(0, 1.24, -1.15), scale=(1.4, 0.5, 1.0), segments=8, rings=4)
    return m


def build():
    return [peixe(), golfinho()]


if __name__ == "__main__":
    lp.run(build)
