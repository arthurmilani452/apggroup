"""
As figurinhas das oito armas raras (rara_1 a rara_8: Pastel de Vento, Picole Gigante, Chinelo em Brasa, Cabra da Peste, Via Lactea, Taco-Cuco, Arara de Joia e
Porco-Cofre, na ordem do blender/ArmasRaras.py): a arma inteira, de tres quartos e deitada na diagonal, como as figurinhas das armas de sempre (o cabo embaixo, a
ponta no alto). Sao os proprios modelos do jogo, arredondados so na foto, com o fundo transparente e o contorno escuro dos outros icones (icones_base.render).
E a rara_sombra, para a que ainda falta: um "?" gordinho que e uma arma (um taco que entortou, com o cabo de fita, e a bola embaixo).
Saída: avenida/art/icons/rara_<n>.png e rara_sombra.png, 512 × 512.

  python3 avenida/art/icones_raras.py            # todas
  python3 avenida/art/icones_raras.py rara_2     # só essa
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import bmesh  # noqa: E402
import lowpoly as lp  # noqa: E402
import ArmasRaras as armas  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

NOITE, NOITE_CLARA, FITA = lp.rgb(84, 74, 146), lp.rgb(118, 106, 190), lp.rgb(46, 40, 88)


def deitada(desenha, view, graus):
    """A arma girada em volta do olhar da câmera: `graus` para a direita."""
    def make():
        m = desenha()
        gira = Matrix.Rotation(math.radians(-graus), 4, Vector(view).normalized())
        for g in m.groups.values():
            bmesh.ops.transform(g["bm"], matrix=gira, verts=g["bm"].verts)
        return m
    return make


def sombra():
    """O ponto de interrogação: um taco gordo que entortou, o cabo de fita, o botão e a bola embaixo. (A câmera olha de -Z: a direita da figura é o -X.)"""
    m = lp.Model("rara_sombra", limit=99999, view=(0.2, 0.14, -1.3))
    volta = [(-1.12 * math.cos(math.radians(a)), 2.75 + 1.12 * math.sin(math.radians(a)), 0) for a in range(196, -57, -7)]
    x, y, _ = volta[-1]
    desce = [(x * 0.62, y - 0.22, 0), (x * 0.26, y - 0.5, 0), (x * 0.05, y - 0.82, 0), (0, y - 1.15, 0)]
    linha = volta + desce
    raios = [0.57 - 0.27 * (k / (len(linha) - 1)) ** 1.5 for k in range(len(linha))]
    m.tube("Taco", NOITE_CLARA, linha, raios, segments=24, cap_rings=8)
    baixo = y - 1.15
    m.tube("Cabo", FITA, [(x * 0.03, baixo + 0.24, 0), (0, baixo, 0), (0, baixo - 0.42, 0)], 0.34, segments=22, cap_rings=2)
    for k in range(3):
        m.torus("Fita", NOITE, 0.32, 0.085, (0, baixo + 0.12 - 0.24 * k, 0), rot=(0, 0, 10), segments=26, tube_segments=10)
    m.sphere("Botao", NOITE_CLARA, 0.47, (0, baixo - 0.55, 0), scale=(1, 0.52, 1), segments=26, rings=14)
    # a bola, com a costura de cada lado
    bola = baixo - 1.68
    m.sphere("Bola", NOITE_CLARA, 0.56, (0, bola, 0), segments=28, rings=18)
    for s in (-1, 1):
        arco = [(s * (0.5 - 0.3 * math.cos(math.radians(t))), bola + 0.5 * math.sin(math.radians(t)), 0) for t in range(-62, 63, 12)]
        m.tube("Costura", FITA, [(p, q, -math.sqrt(max(0.02, 0.575 ** 2 - p * p - (q - bola) ** 2))) for p, q, _ in arco], 0.045, segments=8, cap_rings=2)
    return m


# nome: (o modelo, de onde a câmera olha, quantos graus deita para a direita)
ICONS = {
    "rara_1": (armas.pastel, (0.5, 1.35, -0.85), 158),
    "rara_2": (armas.picole, (0.5, 0.26, -1.4), 34),
    "rara_3": (armas.brasa, (-1.0, 1.05, 0.8), -36),
    "rara_4": (armas.cabra, (0.95, 0.24, -1.2), 34),
    "rara_5": (armas.galaxia, (0.62, 0.36, -1.4), 34),
    "rara_6": (armas.cuco, (0.85, 0.24, -1.3), 32),
    "rara_7": (armas.arara, (1.4, 0.42, -0.8), -14),
    "rara_8": (armas.porco, (0.95, 0.34, -1.3), 30),
    "rara_sombra": (sombra, (0.2, 0.14, -1.3), 0),
}


def desenha(nome, pasta=base.OUT):
    build, view, graus = ICONS[nome]
    make = deitada(build, view, graus) if graus else build
    base.render((make if nome == "rara_sombra" else base.liso(make, view))(), os.path.join(pasta, nome + ".png"))


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        desenha(nome)
        print("ok", nome, flush=True)
