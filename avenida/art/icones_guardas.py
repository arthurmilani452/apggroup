"""
As figurinhas dos cinco seguranças da casa (seg_1 a seg_5, na ordem do nível): o busto de cada um, com atitude. São os próprios bonecos do
blender/GuardasCasa.py, vestidos com as peças do jogo, de cabeça um pouco maior, cortados na cintura e arredondados só na foto, com o fundo
transparente e o contorno escuro dos outros ícones (icones_base.render). Saída: avenida/art/icons/seg_<n>.png, 512 × 512.

  python3 avenida/art/icones_guardas.py          # as cinco
  python3 avenida/art/icones_guardas.py seg_2    # só essa
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import bmesh  # noqa: E402
import GuardasCasa as G  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Q  # noqa: E402

TRONCO, DIR, ESQ = ("UpperTorso", "Head"), ("RightUpperArm", "RightLowerArm", "RightHand"), ("LeftUpperArm", "LeftLowerArm", "LeftHand")
# a letra Z, de contorno, vista de frente (o +X do boneco fica à esquerda de quem olha)
Z = [(0.32, 0.36), (-0.32, 0.36), (-0.32, 0.17), (0.06, -0.18), (-0.32, -0.18), (-0.32, -0.36), (0.32, -0.36), (0.32, -0.17), (-0.06, 0.18), (0.32, 0.18)]


def busto(nome, pose, so, cabeca, corta, mais=None):
    """O boneco de pé, só com os membros `so`, cortado `corta` studs acima do fim do tronco."""
    def make():
        m = G.boneco(nome, pose, so=so, cabeca=cabeca)
        at, size = G.esqueleto(G.GUARDAS[nome]["Scale"], pose)["UpperTorso"]
        chao = at.translation.y - size.y / 2 + corta
        for g in m.groups.values():
            bm = g["bm"]
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces], plane_co=(0, chao, 0), plane_no=(0, 1, 0), clear_inner=True)
        if mais:
            mais(Q(m), at.translation)
        return m
    return make


def ronco(q, p):
    """Os dois Z de quem está dormindo no serviço."""
    for x, y, z, giro, k in ((-1.75, 1.75, -0.2, -14, 0.95), (-2.35, 2.75, -0.2, 10, 1.35)):
        q.slab("Ronco", C("FFFFFF"), [(a * k, b * k) for a, b in Z], 0.24, pos=(p.x + x, p.y + y, p.z + z), rot=(0, 0, giro), plane="XY", bevel=0.05, segments=2)


ICONS = {
    # Seu Zé cochilou em pé, com a lanterna acesa
    "seg_1": (busto("CasaZe", {"Neck": (-6, 8, 14), "RightShoulder": (52, 0, -4), "RightElbow": (62, 0, 0), "LeftShoulder": (0, 0, -6)},
                    TRONCO + DIR + ESQ[:1], 1.22, 0.3, ronco), (0.3, 0.12, -1.4)),
    # Dona Neide de chinelo em punho
    "seg_2": (busto("CasaNeide", {"Neck": (4, -10, 6), "Waist": (0, 8, 0), "RightShoulder": (118, -24, 0), "RightElbow": (24, 0, 0), "LeftShoulder": (-10, 0, -34), "LeftElbow": (70, 0, 52)},
                    TRONCO + DIR + ESQ, 1.2, 0.16), (-0.28, 0.16, -1.4)),
    # Tonhão ocupa a porta inteira
    "seg_3": (busto("CasaTonhao", {"Neck": (-3, -10, 0), "RightShoulder": (34, 0, -10), "RightElbow": (38, 0, -34), "LeftShoulder": (34, 0, 10), "LeftElbow": (38, 0, 34)},
                    TRONCO + DIR + ESQ, 1.6, 0.0), (0.26, 0.08, -1.4)),
    # El Trovão mostra o muque
    "seg_4": (busto("CasaTrovao", {"Neck": (0, 12, -4), "RightShoulder": (0, 0, 96), "RightElbow": (0, 0, 104), "LeftShoulder": (0, 0, -96), "LeftElbow": (0, 0, -104)},
                    TRONCO + DIR + ESQ, 1.5, 0.0), (-0.2, 0.08, -1.4)),
    # o Cavaleiro de martelão erguido
    "seg_5": (busto("CasaCavaleiro", {"Neck": (0, 8, 0), "RightShoulder": (4, 0, 150), "RightElbow": (12, 0, 0), "RightWrist": (-44, 0, 0), "LeftShoulder": (0, 0, -8)},
                    TRONCO + DIR + ESQ[:1], 1.3, 0.3),
              (0.3, 0.1, -1.4)),
}


def desenha(name):
    build, view = ICONS[name]
    base.render(base.item_da_fuga(build, view)(), os.path.join(base.OUT, name + ".png"))


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        desenha(nome)
        print("ok", nome)
