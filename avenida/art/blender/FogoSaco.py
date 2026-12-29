"""O fogo da mão quente (Shared/HaulBook, StarterPlayerScripts/HotBag): UMA chama de desenho animado, redonda, de três cores: a vermelha alta, a laranja e a
amarela baixinha, na frente (+Z) e atrás. A origem é o pé, no meio. A tela põe de uma a cinco em volta da boca do saco, cada uma num tamanho.
1 stud de altura. Sem brilho (nada de Neon): a cor é a das peças."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

VERMELHO, LARANJA, AMARELO = lp.rgb(232, 62, 30), lp.rgb(255, 138, 31), lp.rgb(255, 212, 64)
# o gomo de uma labareda: (altura de 0 a 1, grossura de 0 a 1), gordinho embaixo e fino na ponta
GOMO = [(0.0, 0.0), (0.03, 0.45), (0.12, 0.82), (0.27, 1.0), (0.44, 0.88), (0.61, 0.63), (0.78, 0.37), (0.93, 0.19), (1.0, 0.0)]


def labareda(alto, raio, torce, pe=(0.0, 0.0), sobe=0.0, chato=0.72, lado=0.0, voltas=9):
    """Uma labareda: alto e raio em studs; torce = o quanto a ponta vai para o lado (e volta um pouco antes, em S); chato = a grossura na frente"""
    def forma(bm):
        antes = set(bm.verts)
        lp.shape_lathe(bm, [(r * raio, h * alto) for h, r in GOMO], segments=voltas)
        for v in bm.verts:
            if v in antes:
                continue
            t = max(0.0, min(1.0, v.co.y / alto))
            v.co.x += torce * (t * t - 0.55 * math.sin(math.pi * t) * (1 - t)) + lado * t + pe[0]
            v.co.z = v.co.z * chato + pe[1]
            v.co.y += sobe
    return forma


def build():
    # a laranja e a amarela saem da vermelha dos dois lados: quem vem de frente também vê o fogo com as três cores
    m = lp.Model("FogoSaco", limit=1200, view=(0.35, 0.35, 1.6), sharp=math.radians(60))
    m.add("Fora", VERMELHO, labareda(1.0, 0.285, 0.13, chato=0.55, voltas=13))
    m.add("Fora", VERMELHO, labareda(0.64, 0.19, -0.09, (-0.18, 0.0), lado=-0.08, chato=0.6))
    m.add("Fora", VERMELHO, labareda(0.7, 0.19, 0.1, (0.18, 0.0), lado=0.07, chato=0.6))
    m.add("Meio", LARANJA, labareda(0.68, 0.225, 0.08, (0.0, 0.09), 0.015, chato=0.62, voltas=12))
    m.add("Meio", LARANJA, labareda(0.45, 0.145, -0.06, (-0.14, 0.09), 0.015, lado=-0.05))
    m.add("Meio", LARANJA, labareda(0.66, 0.21, 0.09, (0.03, -0.09), 0.015, chato=0.6))
    m.add("Dentro", AMARELO, labareda(0.42, 0.165, 0.04, (0.02, 0.16), 0.03, chato=0.66))
    m.add("Dentro", AMARELO, labareda(0.38, 0.15, 0.05, (0.03, -0.155), 0.03, chato=0.66, voltas=8))
    return m


if __name__ == "__main__":
    lp.run(build)
