"""Trampolim do mapa (fase 3, Task 14): o trampolim de parquinho, de desenho animado, com as medidas de
avenida/builder/trampolines.py. Desenhado no frame da âncora (chão em y = 0, centro em x = z = 0), Ø 10:
  Lona: a lona azul (miolo azul mais alto e anel amarelo em volta), a peça que se mexe: é só dela (rótulo próprio, o models.json
    grava o ponto e o eixo dela em "spin_axes") e o jogo a afunda 0,6 e a solta com mola quando alguém pula; o topo dela
    é MAT_TOP, a altura da Hitbox
  Borda: a borda acolchoada vermelha em volta (um tubo redondo que cobre as molas)
  Mola: 24 molas de aço entre a borda e a armação de baixo
  Aro: a armação de baixo; Pe: seis pés em A com sapatas no chão
Rodar: python3 avenida/art/blender/build_all.py Trampolim"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)

import trampolines as tr  # noqa: E402

TRIS = 2500
SHARP = lp.ORGANIC_ANGLE

RED = lp.rgb(232, 56, 60)
BLUE = lp.rgb(60, 150, 240)
YELLOW = lp.rgb(255, 204, 40)
STEEL = lp.rgb(226, 232, 242)  # as molas
FRAME = lp.rgb(120, 130, 152)  # a armação
DARK = lp.rgb(64, 68, 84)
METAL = dict(material="Metal")

PAD_Y = 2.05  # a altura do centro da borda acolchoada
PAD_R, PAD_TUBE = 4.55, 0.45  # raio do anel e do tubo: de 4,1 a 5,0 (o diâmetro do modelo é o da Hitbox)
FRAME_Y, FRAME_R = 0.75, 4.4
LEGS, SPRINGS = 6, 24


def trampolim(dip=0.0):
    """dip: quanto a lona está afundada (só para a foto da lona funda; o modelo do jogo é desenhado com 0)."""
    m = lp.Model(tr.MODEL, limit=TRIS, view=(1.0, 0.6, -1.4), sharp=SHARP)
    m.pivot()
    m.spin("Lona", *tr.SPIN[tr.MODEL]["Lona"])
    top = tr.MAT_TOP
    # a lona: o anel amarelo em volta (um pouco mais baixo) e o miolo azul por cima, os dois são "Lona"
    m.cylinder("Lona", YELLOW, 0.3, tr.MAT_RADIUS, pos=(0, top - 0.19 - dip, 0), segments=24, bevel=0.04)
    m.cylinder("Lona", BLUE, 0.34, 3.4, pos=(0, top - 0.17 - dip, 0), segments=24, bevel=0.05)
    # a borda acolchoada vermelha e a armação
    m.torus("Borda", RED, PAD_R, PAD_TUBE, pos=(0, PAD_Y, 0), segments=20, tube_segments=6)
    m.torus("Aro", FRAME, FRAME_R, 0.17, pos=(0, FRAME_Y, 0), segments=20, tube_segments=4, **METAL)
    # as molas: entre a armação e a borda, em volta, com a cor do aço
    for k in range(SPRINGS):
        a = 2 * math.pi * (k + 0.5) / SPRINGS
        r = PAD_R - 0.2
        m.sweep("Mola", STEEL, [(r * math.cos(a), FRAME_Y + 0.1, r * math.sin(a)),
                                (r * math.cos(a), PAD_Y - PAD_TUBE + 0.15, r * math.sin(a))], 0.09, segments=5, **METAL)
    # os pés em A, com sapata
    for k in range(LEGS):
        a = 2 * math.pi * k / LEGS
        top_r, foot_r = FRAME_R - 0.05, FRAME_R + 0.05
        m.sweep("Pe", DARK, [(top_r * math.cos(a), FRAME_Y, top_r * math.sin(a)), (foot_r * math.cos(a), 0.12, foot_r * math.sin(a))],
                0.2, segments=6)
        m.cylinder("Pe", DARK, 0.24, 0.55, pos=(foot_r * math.cos(a), 0.12, foot_r * math.sin(a)), segments=8, bevel=0.04)
    return m


def build():
    return [trampolim()]


if __name__ == "__main__":
    lp.run(build)
