"""
Ícones das malas trancadas: as quatro malas (mala_comum, mala_rara, mala_epica, mala_lendaria) e os oito achados (achado_<nome>). São os próprios
modelos do blender/Malas.py e do blender/MalasAchados.py, arredondados só na foto (menos o que está em VIVAS), com o fundo transparente e o
contorno escuro dos outros ícones (icones_base.render). Saída: avenida/art/icons/<nome>.png, 256 × 256 (desenhados em 512 e reduzidos).

  python3 avenida/art/icones_malas.py                 # todos
  python3 avenida/art/icones_malas.py mala_rara       # só esses
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import Malas  # noqa: E402
import MalasAchados  # noqa: E402
from PIL import Image  # noqa: E402

SIZE = 256
EDGE = 11  # o contorno, em pixels do desenho de 512: o ícone aparece pequeno
MALA, ACHADO = (0.5, 0.42, -1.3), (0.28, 0.24, -1.4)
ICONS = {
    "mala_comum": (Malas.mala_comum, MALA),
    "mala_rara": (Malas.mala_rara, MALA),
    "mala_epica": (Malas.mala_epica, MALA),
    "mala_lendaria": (Malas.mala_lendaria, MALA),
    "achado_meia_da_sorte": (MalasAchados.meia_da_sorte, ACHADO),
    "achado_caneca_do_chefe": (MalasAchados.caneca_do_chefe, ACHADO),
    "achado_dentadura_de_ouro": (MalasAchados.dentadura_de_ouro, ACHADO),
    "achado_pato_real": (MalasAchados.pato_real, ACHADO),
    "achado_peruca_do_prefeito": (MalasAchados.peruca_do_prefeito, ACHADO),
    "achado_chule_engarrafado": (MalasAchados.chule_engarrafado, ACHADO),
    "achado_ovo_frito_de_cristal": (MalasAchados.ovo_frito_de_cristal, ACHADO),
    "achado_coxinha_de_diamante": (MalasAchados.coxinha_de_diamante, ACHADO),
}
# As peças (um pedaço do nome) que ficam de quina viva: arredondar abre fresta entre as facetas da pedra lapidada e encolhe as pontas da coroa.
VIVAS = {"achado_ovo_frito_de_cristal": "", "achado_coxinha_de_diamante": "", "achado_pato_real": "_Metal"}


def desenha(name):
    build, view = ICONS[name]
    path = os.path.join(base.OUT, name + ".png")
    model = base.item_da_fuga(build, view)()
    redondo = model.realize

    def realize():
        objects = redondo()
        for o in objects:
            if name in VIVAS and VIVAS[name] in o.name:
                o.modifiers.remove(o.modifiers["Redondo"])
        return objects
    model.realize = realize
    base.render(model, path, EDGE)
    Image.open(path).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS).save(path, optimize=True)


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        desenha(nome)
        print("ok", nome)
