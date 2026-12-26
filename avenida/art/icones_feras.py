"""
As figurinhas dos cinco visuais raros do cachorro da casa (fera_1 a fera_5: Cristal, Anjo, Dragao, Carneiro e Galaxia, na ordem do Config.HomeGuards.Dog.Looks):
do peito para cima, com o que só ele tem (as pedras, as asas, a crina, os chifres, o anel), a cabeça maior, em pose. São os próprios modelos do blender/Feras.py,
arredondados só na foto, com o fundo transparente e o contorno escuro dos outros ícones (icones_base.render), sem a sobra em volta: os de asa são mais largos
que altos, e assim ficam do tamanho dos outros no cartão. E o biscoito de ouro que paga por eles (biscoito_ouro), que tem de ser lido bem pequeno.
Saída: avenida/art/icons/fera_<n>.png (o maior lado perto de 512) e biscoito_ouro.png (512 × 512).

  python3 avenida/art/icones_feras.py            # todas
  python3 avenida/art/icones_feras.py fera_2     # só essa
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import bmesh  # noqa: E402
import Caes  # noqa: E402
import Feras  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from PIL import Image  # noqa: E402

GROSSO, DEITA = 16, 0.6  # o contorno do biscoito, em pixels (ele aparece com uns 22), e o quanto ele se deita (radianos)
EIXO = {"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}


def na_cabeca(nome, rotulo):
    while rotulo:
        if rotulo == "Cabeca":
            return True
        rotulo = Caes.pai(nome, rotulo)
    return False


def fera(desenha, giros, corta, cabeca=1.35, asas=0.0, olhos=1.0):
    """O bicho em pose, cortado `corta` studs acima do chão: a cabeça `cabeca` vezes maior, as asas abertas até `asas` (0 a 1) e os olhos até `olhos`."""
    def make():
        m = desenha()
        nome, pontos = m.name, Caes.PONTOS[m.name]
        sobe, abre = pontos.get("palpebra", (Caes.OLHO_ABRE, 0))
        tudo = {"OlhoE": [("Y", -abre * olhos), ("X", sobe * olhos)], "OlhoD": [("Y", abre * olhos), ("X", sobe * olhos)]}
        if asas:
            for lado in ("AsaE", "AsaD"):
                eixo, graus = pontos["asa"]["aberta"][lado]
                tudo[lado] = (eixo, graus * asas)
        tudo.update(giros)
        certo = {}
        for rotulo, passos in tudo.items():
            passos = passos if isinstance(passos, list) else [passos]
            certo[rotulo] = [(Vector(EIXO.get(e, e) if isinstance(e, str) else e), g) for e, g in passos]
        onde = Caes.pose(nome, certo)
        nuca = onde["Cabeca"] @ Vector(Caes.JUNTAS[nome]["Cabeca"][0])
        maior = Matrix.Translation(nuca) @ Matrix.Scale(cabeca, 4) @ Matrix.Translation(-nuca)
        for g in m.groups.values():
            rotulo = g["label"]
            if rotulo in onde:
                bmesh.ops.transform(g["bm"], matrix=(maior if na_cabeca(nome, rotulo) else Matrix()) @ onde[rotulo], verts=g["bm"].verts)
            bm = g["bm"]
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, corta, 0), plane_no=(0, 1, 0), clear_inner=True)
        return m
    return make


FRENTE = (-0.6, 0.2, -1.4)
ICONS = {
    # o de cristal encara de queixo erguido; o santo aponta para cima; o de brasa late; o carneiro abaixa os chifres; e o das estrelas flutua
    "fera_1": (fera(Feras.cao_cristal, {"Cabeca": [("X", 4), ("Z", 4)], "Boca": ("X", -8), "Rabo": ("X", 10)}, 0.72), FRENTE),
    "fera_2": (fera(Feras.cao_anjo, {"Cabeca": [("X", 5), ("Z", -6)], "Boca": ("X", -8)}, 0.8, asas=1.0), FRENTE),
    "fera_3": (fera(Feras.cao_dragao, {"Cabeca": [("X", 8), ("Z", 5)], "Boca": ("X", -24)}, 0.92, asas=1.0), FRENTE),
    "fera_4": (fera(Feras.cao_carneiro, {"Cabeca": [("X", -6), ("Z", -4)], "Boca": ("X", -4)}, 0.98, 1.25), FRENTE),
    "fera_5": (fera(Feras.cao_galaxia, {"Cabeca": [("X", 5), ("Z", 6)], "Boca": ("X", -12)}, 1.08), FRENTE),
}


def biscoito():
    """O osso deitado de través, de frente para quem olha."""
    m = Feras.biscoito_ouro()
    for g in m.groups.values():
        bmesh.ops.transform(g["bm"], matrix=Matrix.Rotation(DEITA, 4, "Z"), verts=g["bm"].verts)
    return m


def desenha(nome):
    path = os.path.join(base.OUT, nome + ".png")
    if nome == "biscoito_ouro":
        base.render(base.liso(biscoito, (-0.2, 0.18, -1.4))(), path, GROSSO)
        return
    build, view = ICONS[nome]
    base.render(base.liso(build, view)(), path)
    art = Image.open(path)
    x0, y0, x1, y1 = art.getchannel("A").getbbox()
    art.crop((max(0, x0 - 4), max(0, y0 - 4), min(art.width, x1 + 4), min(art.height, y1 + 4))).save(path, optimize=True)


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or [*ICONS, "biscoito_ouro"]:
        desenha(nome)
        print("ok", nome, flush=True)
