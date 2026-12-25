"""
Ícones do Delegado Robô: robo (o retrato dele: a cabeça de viatura, o bigodão e a sirene) e as cinco peças que a pessoa junta (peca_sirene,
peca_distintivo, peca_bigode, peca_bateria e peca_pezinho). São os próprios modelos do blender/Robo.py, arredondados só na foto; o fundo transparente
e o contorno escuro são os dos outros ícones (icones_base.render). Saída: avenida/art/icons/<nome>.png, 256 × 256 (desenhados em 512 e reduzidos).

  python3 avenida/art/icones_robo.py              # todos
  python3 avenida/art/icones_robo.py peca_bigode  # só esse
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import Robo  # noqa: E402
from PIL import Image  # noqa: E402

SIZE = 256
EDGE = 11  # o contorno, em pixels do desenho de 512: o ícone aparece pequeno
RETRATO = ("Cabeca", "Bigode", "Sirene")


def retrato():
    """O robô do pescoço para cima, sem os pezinhos que ele esconde ali dentro."""
    m = Robo.delegado()
    for key in [k for k, g in m.groups.items() if g["label"] not in RETRATO]:
        del m.groups[key]
    Robo.tira(m, "Cabeca", lambda p: p.y < 16.5)
    return m


ICONS = {
    "robo": base.item_da_fuga(retrato, (-0.42, 0.12, -1.4)),
    "peca_sirene": base.item_da_fuga(Robo.peca_sirene, (-0.45, 0.5, -1.4)),
    "peca_distintivo": base.item_da_fuga(Robo.peca_distintivo, (-0.3, 0.14, -1.4)),
    "peca_bigode": base.item_da_fuga(Robo.peca_bigode, (-0.3, 0.16, -1.4)),
    "peca_bateria": base.item_da_fuga(Robo.peca_bateria, (-0.38, 0.3, -1.4)),
    "peca_pezinho": base.item_da_fuga(Robo.peca_pezinho, (-0.85, 0.42, -1.3)),
}


def desenha(name):
    path = os.path.join(base.OUT, name + ".png")
    base.render(ICONS[name](), path, EDGE)
    Image.open(path).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS).save(path, optimize=True)


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        desenha(nome)
        print("ok", nome)
