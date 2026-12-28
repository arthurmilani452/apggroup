"""
Figurinhas da OSSO DURO (fósseis) e da PÉ DE VENTO (tênis): os seis itens e o desenho de cada loja para a lista do celular. São os próprios modelos do
blender/LojaFosseis.py e do blender/LojaTenis.py, arredondados só na foto; a lojinha em miniatura é a do icones_lojas.py. Saída:
avenida/art/icons/<nome>.png, 512 × 512, fundo transparente e contorno escuro (icones_base.render).

  python3 avenida/art/icones_lojas_b.py                   # todas
  python3 avenida/art/icones_lojas_b.py item_dente_dino   # só essa
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import LojaFosseis  # noqa: E402
import LojaTenis  # noqa: E402
from icones_lojas import lojinha  # noqa: E402

ICONS = {
    "item_dente_dino": base.item_da_fuga(LojaFosseis.dente_dino, (-.35, .22, -1.35)),
    "item_ovo_rachado": base.item_da_fuga(LojaFosseis.ovo_rachado, (-.3, .24, -1.35)),
    "item_cranio_cristal": base.item_da_fuga(LojaFosseis.cranio_cristal, (-.42, .2, -1.3)),
    "loja_fosseis": lojinha(LojaFosseis, LojaFosseis.BARRO, LojaFosseis.TURQUESA2, 1.2),
    "item_cadarco_neon": base.item_da_fuga(LojaTenis.cadarco_neon, (-.35, .3, -1.3)),
    "item_tenis_foguete": base.item_da_fuga(LojaTenis.tenis_foguete, (-.35, .22, -1.35)),
    "item_tenis_diamante": base.item_da_fuga(LojaTenis.tenis_diamante, (-.35, .22, -1.35)),
    "loja_tenis": lojinha(LojaTenis, LojaTenis.INDIGO, LojaTenis.CORAL, 1.2),
}


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        base.render(ICONS[nome](), os.path.join(base.OUT, nome + ".png"), base.EDGE)
        print("ok", nome)
