"""
Figurinhas do PATA SUJA (pet shop) e do ONDA BRABA (surf): os seis itens e o desenho de cada loja para a lista do celular. São os próprios modelos do
blender/LojaPetShop.py e do blender/LojaSurf.py, arredondados só na foto; o fundo transparente e o contorno escuro são os dos outros ícones
(icones_base.render). Saída: avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_lojas.py                # todas
  python3 avenida/art/icones_lojas.py item_coleira   # só essa
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import LojaPetShop  # noqa: E402
import LojaSurf  # noqa: E402
import lowpoly as lp  # noqa: E402
from mathutils import Matrix  # noqa: E402

ESTREITA = .66  # a fachada fica mais estreita que no mapa e o marco do telhado, maior: é ele que se lê pequeno


def lojinha(loja, parede, porta, escala, view=(.62, .42, -1.25)):
    """A loja em miniatura, como as cinco lojinhas (icones_base.lojinha), com o telhado e a fachada do script dela."""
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
    "item_coleira": base.item_da_fuga(LojaPetShop.coleira, (-.35, .3, -1.3)),
    "item_aquario_bravo": base.item_da_fuga(LojaPetShop.aquario_bravo, (-.3, .22, -1.35)),
    "item_osso_ouro": base.item_da_fuga(LojaPetShop.osso_de_ouro, (-.3, .16, -1.35)),
    "loja_petshop": lojinha(LojaPetShop, LojaPetShop.AGUA, LojaPetShop.VERMELHO, 1.25),
    "item_pe_de_pato": base.item_da_fuga(LojaSurf.pe_de_pato, (-.35, .28, -1.3)),
    "item_prancha_tubarao": base.item_da_fuga(LojaSurf.prancha_tubarao, (-.3, .16, -1.35)),
    "item_concha_perola": base.item_da_fuga(LojaSurf.concha_perola, (-.25, .3, -1.35)),
    "loja_surf": lojinha(LojaSurf, LojaSurf.AREIA, LojaSurf.CORAL, 1.2),
}


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        base.render(ICONS[nome](), os.path.join(base.OUT, nome + ".png"), base.EDGE)
        print("ok", nome)
