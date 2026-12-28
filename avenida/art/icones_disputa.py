"""
As figurinhas da DISPUTA (a janela DISPUTA e a rota até a base coroada): dis_coroa, a coroa da avenida, e dis_tenis, o tênis de ouro de asinha. São os
próprios modelos do jogo (blender/Disputa.py), arredondados só na foto, com o fundo transparente e o contorno de tinta dos outros ícones.
Saída: avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_disputa.py            # as duas
  python3 avenida/art/icones_disputa.py dis_tenis  # só essa
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import icones_veiculos as foto  # noqa: E402
import Disputa  # noqa: E402
from PIL import Image  # noqa: E402

# de onde a câmera olha: a coroa de frente e um pouco de cima, com a máscara no meio; o tênis de lado, com o bico para a direita
VISTAS = {"dis_coroa": (Disputa.coroa, (0.16, 0.34, -1.30)), "dis_tenis": (Disputa.tenis, (1.30, 0.42, -0.62))}


def desenha(nome):
    faz, vista = VISTAS[nome]
    path = os.path.join(base.OUT, nome + ".png")
    base.render(foto.redondo(faz, vista)(), path, foto.EDGE)
    aceso = Image.open(path).convert("RGBA")
    foto.contorno(aceso, foto.recorte(aceso)).save(path, optimize=True)


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or VISTAS:
        desenha(nome)
        print("ok", nome, flush=True)
