"""
Troca por modelo: a versão em blocos de cada objeto vira uma âncora que o Swaps (servidor) troca pelo modelo do Blender.
  anchor(...)  marca o Model com o atributo Model3D e põe a peça fantasma Anchor (o ponto e o giro no chão)
  hitbox(...)  a única peça que colide: caixa ou cilindro em pé, liso, invisível, que a linha de visão enxerga
Sem modelo, a versão em blocos aparece e a colisão é a mesma, porque só a Hitbox colide.
"""
import math

import common
from common import CF, CYL


def anchor(model, name, x, y0, z, ry=0.0, scale=1.0):
    """Marca `model` para trocar pelo modelo `name`; devolve a peça fantasma Anchor em (x, y0, z) girada ry graus em Y."""
    model.attributes["Model3D"] = name
    if scale != 1:
        model.attributes["Model3DScale"] = scale
    ghost = common.ghost(model, "Anchor", x, y0, z, 0.2, 0.2, 0.2, ry=ry, CastShadow=False)
    common.ANCHORS.append((name, (x, y0, z), ry, scale))
    return ghost


def hitbox(parent, cx, cy, cz, sx, sy, sz, ry=0.0, round_=False):
    """Peça Hitbox invisível que colide (CanTouch desligado, CanQuery ligado). round_: cilindro em pé, diâmetro sx e altura sy."""
    if round_:
        p = common.part("Hitbox", (sy, sx, sx), CF.angles(cx, cy, cz, 0, math.radians(ry), math.radians(90)), (255, 255, 255),
                        shape=CYL, transparency=1, CanTouch=False)
        common.BOXES[-1] = ("Hitbox", (cx, cy, cz), (sx, sy, sx), 0.0, "invisible")
    else:
        p = common.box("Hitbox", cx, cy, cz, sx, sy, sz, (255, 255, 255), ry=ry, transparency=1, CanTouch=False)
    parent.add(p)
    return p
