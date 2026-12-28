"""
Figurinhas do TREM VELHO (antiquário) e da MOEDA FORTE (câmbio): os seis itens e o desenho de cada loja para a lista do celular. São os próprios modelos do
blender/LojaAntiquario.py e do blender/LojaCambio.py: só na foto as curvas são arredondadas e o que é pintado ganha o triplo de lados. O fundo transparente e o
contorno escuro são os dos outros ícones (icones_base.render). Saída: avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_lojas_c.py                    # todas
  python3 avenida/art/icones_lojas_c.py item_coroa_rei     # só essa
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import LojaAntiquario as antiquario  # noqa: E402
import LojaCambio as cambio  # noqa: E402
import LojasNovasKit as nk  # noqa: E402
import lowpoly as lp  # noqa: E402
from mathutils import Matrix  # noqa: E402

ESTREITA = .66  # a fachada fica mais estreita que no mapa e o marco do telhado, maior: é ele que se lê pequeno


def item(loja, desenho, view):
    """O item do pedestal, redondo: a rodela pintada (oval; arco, a moeda do cofrinho) e a colada na bola (disco) saem com o triplo de lados."""
    def desenha():
        oval, disco, arco = loja.oval, nk.Casca.disco, getattr(loja, "arco", None)
        loja.arco = lambda r, a0, a1, n: arco(r, a0, a1, n * 3)
        loja.oval = lambda rx, ry, n=16, *a, **kw: oval(rx, ry, n * 3, *a, **kw)
        nk.Casca.disco = lambda self, label, cor, g, a, w, h, folga=1.03, n=10, **kw: disco(self, label, cor, g, a, w, h, folga, n * 3, **kw)
        try:
            return desenho()
        finally:
            loja.oval, nk.Casca.disco, loja.arco = oval, disco, arco
    return base.liso(desenha, view)


def lojinha(loja, parede, porta, escala, view=(.62, .42, -1.25)):
    """A loja em miniatura, como as cinco lojinhas (icones_base.lojinha), com a fachada e o telhado do script dela."""
    def faz():
        m = lp.Model("loja" + loja.LOJA, limit=10**9, view=view, sharp=lp.ORGANIC_ANGLE)
        m.box("Chao", base.GRASS, (29, 1.8, 23), (0, -.7, 6.5), bevel=.7, segments=2)
        m.box("Predio", parede, (35.6 * ESTREITA, 13.2, 13), (0, 6.6, 7.1), bevel=.4)
        m.box("Beira", base.CREAM, (35.6 * ESTREITA + .8, 1.0, 13.8), (0, 13.3, 7.1), bevel=.3)
        m.box("Porta", porta, (5.2, 8.6, .5), (0, 4.3, .5), bevel=.1)
        m.box("Porta", base.GLOW, (3.4, 5.4, .5), (0, 5.1, .35), bevel=.1, **base.NEON)
        frente = loja.fachada()
        for chave in [k for k, g in frente.groups.items() if g["label"] in ("NomeEn", "ContornoEn")]:  # um idioma só, senão os dois nomes se misturam
            del frente.groups[chave]
        base.junta(m, frente, Matrix.Diagonal((ESTREITA, 1, 1, 1)))
        base.junta(m, loja.telhado(), lp.place((0, 13.6, 7)) @ Matrix.Scale(escala, 4))
        return m
    return faz


ICONS = {
    "item_vaso_rachado": item(antiquario, antiquario.vaso, (-.3, .26, -1.35)),
    "item_quadro_capivara": item(antiquario, antiquario.quadro_capivara, (-.42, .16, -1.35)),
    "item_coroa_rei": item(antiquario, antiquario.coroa, (-.3, .36, -1.3)),
    "loja_antiquario": lojinha(antiquario, antiquario.NOG, antiquario.VINHO2, 1.2),
    "item_cofrinho": item(cambio, cambio.cofrinho, (-.6, .34, -1.25)),
    "item_barra_ouro": item(cambio, cambio.barra, (-.3, .42, -1.3)),
    "item_moeda_gigante": item(cambio, cambio.gigante, (-.3, .14, -1.35)),
    "loja_cambio": lojinha(cambio, cambio.NOTA2, cambio.VERDE2, 1.15),
}


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        base.render(ICONS[nome](), os.path.join(base.OUT, nome + ".png"))
        print("ok", nome, flush=True)
