"""
Ícones da Corrida do Camburão: corrida (o tênis com a asa de pombo), medalha_1, medalha_2 e medalha_3 (o disco grande com o número e a fita verde e
amarela) e garrafinha (a Turbina do Zé: o próprio modelo do blender/Corrida.py, arredondado só na foto). O fundo transparente e o contorno escuro são
os dos outros ícones (icones_base.render). Saída: avenida/art/icons/<nome>.png, 256 × 256 (desenhados em 512 e reduzidos).

  python3 avenida/art/icones_corrida.py             # todos
  python3 avenida/art/icones_corrida.py corrida     # só esse
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import Corrida  # noqa: E402
import Letras3D as L  # noqa: E402
import lowpoly as lp  # noqa: E402
from PIL import Image  # noqa: E402

SIZE = 256
EDGE = 11  # o contorno, em pixels do desenho de 512: o ícone aparece pequeno
BLUE, YELLOW, GREEN, WHITE, WING, WING_D = Corrida.BLUE, Corrida.YELLOW, Corrida.GREEN, base.WHITE, Corrida.WING, Corrida.WING_D


def corrida():
    """O tênis de corrida azul que ganhou asa: três penas gordas de pombo saindo do tornozelo, com o ombro azulado por cima."""
    m = lp.Model("corrida", limit=99999, view=(0.35, 0.36, -1.25))
    m.add("Sola", WHITE, lambda bm: base.shape_tenis(bm, [(-2.85, 0.1, 0.5, 0.35, 3), (-2.7, -0.35, 0.85, 0.95, 3.4), (-1.6, -0.5, 0.85, 1.1, 4), (0.2, -0.5, 0.8, 1.05, 4), (1.7, -0.42, 0.85, 1.2, 4), (2.7, -0.1, 1.05, 0.95, 3.4), (3.05, 0.4, 0.8, 0.35, 3)]))
    m.add("Tenis", BLUE, lambda bm: base.shape_tenis(bm, [(-2.7, 1.0, 1.9, 0.3, 2.4), (-2.55, 0.5, 3.0, 0.75, 2.6), (-1.9, 0.4, 3.1, 0.9, 2.8), (-1.0, 0.4, 2.9, 0.88, 2.8), (-0.2, 0.4, 2.75, 0.9, 2.6), (0.7, 0.4, 2.1, 1.0, 2.4), (1.7, 0.4, 1.62, 1.08, 2.3), (2.5, 0.4, 1.4, 0.82, 2.2), (2.85, 0.6, 1.0, 0.3, 2)]))
    m.add("Bico", WHITE, lambda bm: base.shape_tenis(bm, [(1.55, 0.5, 1.5, 1.05, 2.3), (1.85, 0.4, 1.72, 1.11, 2.3), (2.5, 0.4, 1.52, 0.92, 2.2), (2.95, 0.6, 1.0, 0.32, 2)]))
    m.torus("Gola", YELLOW, 0.82, 0.30, (-1.5, 3.02, 0), rot=(0, 0, -6), scale=(1.2, 1, 0.92), segments=36, tube_segments=14)
    m.sphere("Dentro", base.DARKER, 0.8, (-1.5, 2.98, 0), rot=(0, 0, -6), scale=(1.15, 0.2, 0.86), segments=24, rings=10)
    m.capsule("Risco", YELLOW, 4.4, 0.15, (0.1, 0.18, -1.12), rot=(0, 0, 90), segments=16)
    for k in range(3):
        x, y = 0.02 + 0.5 * k, 2.72 - 0.35 * k
        m.tube("Cadarco", WHITE, [(x - 0.12, y - 0.55, -0.84 - 0.06 * k), (x + 0.02, y - 0.06, -0.55), (x + 0.08, y + 0.1, 0), (x + 0.02, y - 0.06, 0.55)], 0.17, segments=12)
    # a asa: as penas saem do mesmo ponto, da mais comprida, no alto, à mais curta, embaixo
    raiz = (-0.85, 1.35, -1.12)
    for k, (giro, comp, larg) in enumerate(((138, 4.5, 0.66), (156, 4.0, 0.62), (174, 3.1, 0.56))):
        a = math.radians(giro)
        x, y = raiz[0] + math.cos(a) * comp / 2, raiz[1] + math.sin(a) * comp / 2
        m.sphere("Pena", WING, 1.0, (x, y, raiz[2] - 0.12 * k), rot=(0, 0, giro), scale=(comp / 2, larg, 0.34), segments=32, rings=18)
    m.sphere("Ombro", WING_D, 1.0, (raiz[0] - 0.42, raiz[1] + 0.34, raiz[2] - 0.44), rot=(0, 0, 148), scale=(1.02, 0.62, 0.34), segments=32, rings=18)
    return m


def medalha(lugar, cor, escura, clara):
    def make():
        m = lp.Model(f"medalha_{lugar}", limit=99999, view=(0.14, 0.10, -1.4))
        for s in (-1, 1):  # a fita em V, metade verde e metade amarela
            for w, tinta in ((-0.27, YELLOW), (0.27, GREEN)):
                m.box("Fita", tinta, (0.56, 2.7, 0.24), pos=(s * 0.78 + w, 2.15, 0.12 + 0.1 * s), rot=(0, 0, -s * 30), bevel=0.07)
        m.torus("Argola", escura, 0.36, 0.13, (0, 1.32, -0.05), rot=(90, 0, 0), segments=28, tube_segments=12)
        m.cylinder("Medalha", cor, 0.5, 1.62, pos=(0, -0.35, 0), axis="Z", segments=72, bevel=0.14)
        m.torus("Borda", clara, 1.38, 0.13, (0, -0.35, -0.26), rot=(90, 0, 0), segments=72, tube_segments=12)
        m.cylinder("Fundo", escura, 0.1, 1.27, pos=(0, -0.35, -0.24), axis="Z", segments=64)
        L.nome(m, "Numero", str(lugar), "LuckiestGuy-Regular", 1.72, pos=(0, -0.35, 0.28), cor=WHITE, fundo=0.26, bisel=0.05, frente=L.OLHA_Z, tol=0.004)
        return m
    return make


ICONS = {
    "corrida": corrida,
    "medalha_1": medalha(1, Corrida.GOLD, Corrida.GOLD_D, Corrida.GOLD_L),
    "medalha_2": medalha(2, Corrida.SILVER, Corrida.SILVER_D, Corrida.SILVER_L),
    "medalha_3": medalha(3, Corrida.BRONZE, Corrida.BRONZE_D, Corrida.BRONZE_L),
    "garrafinha": base.item_da_fuga(Corrida.garrafinha, (-0.30, 0.20, -1.4)),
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
