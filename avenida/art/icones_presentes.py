"""
As figurinhas dos presentes do dia (GiftPanel, Gifts, Hud): as doze embalagens fechadas (pac_1 a pac_12) e abertas, com a piada dentro (pac_1_aberto a
pac_12_aberto), o pombo-correio (pombo_correio) e o botão da tela (presente_voador). São os próprios modelos do blender/Pacotes.py, em pose e
arredondados só na foto, com o fundo transparente e o contorno escuro dos outros ícones (icones_base.render). As embalagens ficam em pé no fim da
figura, porque o nicho é que tem o tabuleiro. Saída: avenida/art/icons/<nome>.png (256 × 256 nas embalagens, 512 × 512 nas outras).

  python3 avenida/art/icones_presentes.py                      # todas
  python3 avenida/art/icones_presentes.py pac_3 pac_3_aberto   # só essas
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import bmesh  # noqa: E402
import Pacotes as P  # noqa: E402
import lowpoly as lp  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Q  # noqa: E402
from PIL import Image  # noqa: E402

SMALL, FOOT, EDGE, RIM = 256, 3, 9, 0.6  # o lado das embalagens; quanto sobra embaixo do pé delas; o contorno, em pixels da foto de 512; a luz de trás
PACKS = (P.pac_pao, P.pac_sapato, P.pac_biscoito, P.pac_sorvete, P.pac_pizza, P.pac_marmita, P.pac_fragil, P.pac_isopor, P.pac_ferramenta, P.pac_bau, P.pac_cofre, P.pac_dourado)
VIEW = (-0.5, 0.5, -1.4)
# de onde cada uma é vista, quando não é do lugar de sempre: a pizza e a marmita são baixas, e o que têm de bom está em cima
CLOSED = {2: (-0.5, 0.62, -1.4), 3: (-0.42, 0.86, -1.3), 5: (-0.32, 1.3, -1.15)}
OPEN = {3: (-0.5, 0.66, -1.4), 6: (-0.3, 1.2, -1.15), 9: (-0.35, 0.6, -1.4)}
CONTINENCIA = {"AsaD": [("Y", 45), ("X", 18), ("Z", 19)], "PontaD": [("X", 26), ("Z", 49), ("Y", 101)]}  # a ponta da asa na aba do quepe
PANO = (C("E03A35"), C("FFF1DC"))  # o pano aberto da marmita, menor só na figura: a comida é que tem de aparecer


def liso(build, view):
    """O base.item_da_fuga com as beiradas soltas presas no lugar: uma tábua ou um quadrado do pano não se afasta do vizinho quando arredonda."""
    make = base.item_da_fuga(build, view)

    def pronto():
        m = make()
        smooth = m.realize

        def realize():
            objects = smooth()
            for o in objects:
                bm = bmesh.new()
                bm.from_mesh(o.data)
                solta = [v.is_boundary for v in bm.verts]
                bm.free()
                pin = o.data.attributes.new("crease_vert", "FLOAT", "POINT")
                for i, livre in enumerate(solta):
                    pin.data[i].value = 1.0 if livre else 0.0
            return objects
        m.realize = realize
        return m
    return pronto


def mexe(m, giros):
    for g in m.groups.values():
        if g["label"] in giros:
            bmesh.ops.transform(g["bm"], matrix=giros[g["label"]], verts=g["bm"].verts)


def embalagem(desenha, aberta):
    """Fechada, com o laço do pombo; ou aberta: a tampa no lugar onde ela para, sem o barbante e com o que tem dentro."""
    def make():
        m = desenha()
        some = {"Dentro"}
        if aberta:
            some = {"Corda", "Tampa", "Tampa2"} if P.DADOS[m.name].get("Swap") else {"Corda"}
        for key in [k for k, g in m.groups.items() if g["label"] in some]:
            del m.groups[key]
        if aberta:
            mexe(m, P.aberto(m))
            if m.name == "PacMarmita":
                for g in m.groups.values():
                    if g["label"] == "Dentro" and g["color"] in PANO:
                        bmesh.ops.scale(g["bm"], vec=(0.72, 1, 0.76), verts=g["bm"].verts)
        return m
    return make


def pombo():
    """O carteiro batendo continência, de olho a meio pau: só o busto."""
    m = P.pombo()
    mexe(m, P.pose(m.name, {"OlhoE": ("X", 40), "OlhoD": ("X", 40), "AsaE": P.DOBRADA["AsaE"], "PontaE": P.DOBRADA["PontaE"], **CONTINENCIA,
                            "Corpo": ("X", 10), "Cabeca": [("X", 4), ("Z", -5)], "Bico": ("X", -14)}))
    for g in m.groups.values():
        bm = g["bm"]
        bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, 0.5, 0), plane_no=(0, 1, 0), clear_inner=True)
    return m


def voador():
    """O botão: a caixa dourada de laço vermelho com duas asinhas, tombada de quem está voando."""
    m = base.presente()
    troca = {base.Natal.VERMELHO: C("FFBE28"), base.Natal.OURO: C("E8353C")}
    for g in m.groups.values():
        g["color"] = troca.get(g["color"], g["color"])
    for s in (-1, 1):
        q = Q(m, (s * 1.3, 1.75, 0.5), (0, s * 16, 0))
        # quatro penas gordas em leque, da mais alta para a mais baixa, cada uma um pouco atrás da outra
        for ang, comp, larg, z, cor in ((68, 2.0, 0.42, -0.24, "FFFFFF"), (43, 2.25, 0.45, -0.08, "E9F0FF"), (17, 2.0, 0.42, 0.08, "CBDAFA"), (-10, 1.5, 0.38, 0.24, "A9C0F0")):
            a = math.radians(ang)
            q.sphere("Asa", C(cor), 1.0, pos=(s * math.cos(a) * comp * 0.46, math.sin(a) * comp * 0.46, z), rot=(0, 0, s * ang), scale=(comp * 0.56, larg, 0.2), segments=26, rings=16)
        q.sphere("Asa", C("FFFFFF"), 0.5, pos=(s * 0.1, 0.05, -0.2), scale=(1.1, 1.0, 0.6), segments=22, rings=14)
    tomba = lp.place((0, 0, 0), (0, 0, -9))
    for g in m.groups.values():
        bmesh.ops.transform(g["bm"], matrix=tomba, verts=g["bm"].verts)
    return m


def em_pe(path):
    """A embalagem no meio e no fim do quadro: é o pé dela que encosta no tabuleiro."""
    art = Image.open(path).convert("RGBA")
    cut = art.crop(art.getchannel("A").getbbox())
    k = (SMALL - 2 * FOOT) / max(cut.size)
    cut = cut.resize((round(cut.width * k), round(cut.height * k)), Image.LANCZOS)
    out = Image.new("RGBA", (SMALL, SMALL), base.INK + (0,))
    out.paste(cut, ((SMALL - cut.width) // 2, SMALL - FOOT - cut.height))
    out.save(path, optimize=True)


OUTRAS = {"pombo_correio": (pombo, (-0.42, 0.16, -1.4)), "presente_voador": (voador, (0.4, 0.42, -1.3))}


def desenha(nome, view=None):
    path = os.path.join(base.OUT, nome + ".png")
    if nome in OUTRAS:
        build, olho = OUTRAS[nome]
        base.render(liso(build, view or olho)(), path)
        return
    n, aberta = int(nome.split("_")[1]), nome.endswith("_aberto")
    base.render(liso(embalagem(PACKS[n - 1], aberta), view or (OPEN if aberta else CLOSED).get(n, VIEW))(), path, EDGE, RIM)
    em_pe(path)


NOMES = [f"pac_{n}{s}" for n in range(1, 13) for s in ("", "_aberto")] + list(OUTRAS)

if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or NOMES:
        desenha(nome)
        print("ok", nome, flush=True)
