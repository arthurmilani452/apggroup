"""
Figurinhas dos três ladrões do jogo, os que moram nas casas vagas: o busto de cada um com a mania dele (rival_1 o Mão Leve piscando com o dinheiro, rival_2 a
Dona Fumaça de bombinha acesa, rival_3 o Beto Pantufa com a pizza), o saco que aparece em cima deles (rival_saco), a tontura de quem levou uma
(rival_tonto) e o aviso de que tem um deles na casa (rival_casa). Os bustos são os próprios modelos do blender/Ladroes.py vestidos no corpo do povo da rua, em
pose e arredondados só na foto; os outros são desenhados aqui. Fundo transparente e o contorno escuro dos outros ícones (icones_base.render). Saída:
avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_rivais.py                      # todas
  python3 avenida/art/icones_rivais.py rival_1 rival_saco   # só essas
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import bmesh  # noqa: E402
import CantosRivais as Cantos  # noqa: E402
import Ladroes  # noqa: E402
import Pedestres  # noqa: E402
import lowpoly as lp  # noqa: E402
from Malas import Q  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

EDGE = 13  # o contorno, em pixels: aparecem pequenas, em cima da cabeça e no aviso
VIEW = (-0.34, 0.1, -1.4)
JOINT = {name: Vector(at) for name, (_, _, at) in Pedestres.JOINTS.items()}
OLHO, INK, WHITE, GOLD = Ladroes.EYE, Ladroes.INK, Ladroes.WHITE, Ladroes.GOLD
DURO = ("Nota", "PizzaMassa", "PizzaQueijo", "Cifrao", "Faisca", "HeadDente", "HeadMascara", "HeadMiolo", "HeadOlho", "HeadPupila")  # o que não amolece na foto: papel, letra, orelha de gato e o olho, que já é redondo
# o que cada um veste do corpo de todos da cintura para cima: (peça, cor), as mesmas do Config.RivalLook
ROUPA = {
    "MaoLeve": {"Head": ("Cabeca", (238, 186, 146)), "Torso": ("Tronco", (250, 242, 220)), "Arm": ("Manga", (250, 242, 220)), "Fore": ("Antebraco", (238, 186, 146)), "Hand": ("Mao", (255, 255, 252))},
    "Fumaca": {"Head": ("Cabeca", (142, 90, 62)), "Torso": ("Tronco", (246, 232, 255)), "Arm": ("Manga", (246, 232, 255)), "Fore": ("Antebraco", (142, 90, 62)), "Hand": ("Mao", (142, 90, 62))},
    "Pantufa": {"Head": ("Cabeca", (246, 188, 158)), "Torso": ("Barriga", (246, 188, 158)), "Arm": ("Manga", (255, 122, 28)), "Fore": ("Antebraco", (255, 122, 28)), "Hand": ("Mao", (246, 188, 158))},
}


def folha(nome):
    m = lp.Model(nome, 99999, view=VIEW)
    m.pivot()
    return m


def so(model, nome, serve):
    """Uma cópia do modelo só com os rótulos que servem."""
    parte = lp.Model(nome, 99999, view=VIEW)
    parte.groups = {k: g for k, g in model.groups.items() if g["label"] != "Pivot" and serve(g["label"])}
    return parte


def busto(quem, cabeca, bracos, corte=2.55, mais=None):
    """O ladrão do peito para cima. cabeca = o giro dela (x, y, z). bracos: lado -> (onde fica a mão, para onde o cotovelo aponta, o giro da mão). mais(m, mao) = o que
    vai na mão, com a matriz de cada uma."""
    def make():
        corpo, dele = Pedestres.build(["PedCorpo"])[0], next(m for m in Ladroes.build() if m.name == "Lad" + quem)
        alto, largo, head = Ladroes.SIZES[quem]
        tamanho = Matrix.Diagonal((largo, alto, largo, 1))
        roupa, m = ROUPA[quem], folha("Busto")

        def veste(rotulo, matriz, lado=""):
            peca, cor = roupa[rotulo]
            parte = so(corpo, quem + rotulo + lado, lambda r: r == peca)
            parte.groups = {k: dict(g, color=lp.rgb(*cor)) for k, g in parte.groups.items()}
            base.junta(m, parte, matriz @ (Matrix.Diagonal((-1, 1, 1, 1)) if lado == "L" else Matrix()))
            base.junta(m, so(dele, "dele" + rotulo + lado, lambda r: r.startswith(rotulo + lado) and r not in fora), matriz)
        fora = {"HeadPisca", "HeadPiscaRisco"}
        neck = JOINT["Neck"]
        onde = Matrix.Translation(Vector((0, neck.y * alto, 0))) @ lp.place((0, 0, 0), cabeca) @ Matrix.Diagonal((head, head, head, 1)) @ Matrix.Translation(-neck)
        veste("Head", onde)
        veste("Torso", tamanho)
        maos, solto = {}, (-JOINT["RightWrist"].x * largo - 0.12, JOINT["RightWrist"].y * alto, 0.0)
        for lado, (alvo, polo, giro) in ({"L": (solto, (-1, 0, 0.4), (0, 0, 0))} | bracos).items():
            s = 1 if lado == "R" else -1
            ombro, cotovelo, pulso = (Vector((s * JOINT[j].x * largo, JOINT[j].y * alto, JOINT[j].z * largo)) for j in ("RightShoulder", "RightElbow", "RightWrist"))
            alvo, a, b = Vector(alvo), (cotovelo - ombro).length, (pulso - cotovelo).length
            vai = alvo - ombro
            d = min(vai.length, (a + b) * 0.995)
            vai.normalize()
            polo = Vector(polo)
            polo = (polo - vai * polo.dot(vai)).normalized()
            x = (a * a - b * b + d * d) / (2 * d)
            dobra = ombro + vai * x + polo * math.sqrt(max(0.0, a * a - x * x))
            fim = ombro + vai * d
            r1, r2 = (cotovelo - ombro).rotation_difference(dobra - ombro).to_matrix().to_4x4(), (pulso - cotovelo).rotation_difference(fim - dobra).to_matrix().to_4x4()
            rh = lp.place((0, 0, 0), giro) @ r2
            veste("Arm", Matrix.Translation(ombro) @ r1 @ Matrix.Translation(-ombro) @ tamanho, lado)
            veste("Fore", Matrix.Translation(dobra) @ r2 @ Matrix.Translation(-cotovelo) @ tamanho, lado)
            veste("Hand", Matrix.Translation(fim) @ rh @ Matrix.Translation(-pulso) @ tamanho, lado)
            maos[lado] = fim
        # o corte do busto: do peito para baixo não aparece
        for g in m.groups.values():
            if g["label"] == "Pivot":
                continue
            cut = bmesh.ops.bisect_plane(g["bm"], geom=[*g["bm"].verts, *g["bm"].edges, *g["bm"].faces], plane_co=(0, corte * alto, 0), plane_no=(0, 1, 0), clear_inner=True)
            borda = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if borda:
                bmesh.ops.holes_fill(g["bm"], edges=borda, sides=0)
                for e in borda:
                    e.smooth = False
        if mais:
            mais(m, maos)
        return m
    return make


def dinheiro(m, mao):
    """As notas abertas em leque, viradas para quem olha."""
    verde, claro, meio = lp.rgb(66, 196, 92), lp.rgb(150, 236, 150), lp.rgb(30, 138, 62)
    for k in range(5):
        q = Q(m, tuple(mao["R"] + Vector((0.12, 0.1, 0.1 * k - 0.3))), (0, 6, 24 - 17 * k), (0.86, 0.86, 1))
        f = Q(q, (0, 0.98, 0))
        for w, h, z, cor in ((1.9, 1.08, 0.0, verde), (1.62, 0.8, -0.05, claro), (1.5, 0.68, -0.08, verde)):
            f.prism("Nota", cor, lp.rounded_outline([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.12, 3), 0.08, pos=(0, 0, z), plane="XY")
        f.sphere("NotaMeio", meio, 1.0, pos=(0, 0, -0.1), scale=(0.27, 0.27, 0.06), segments=20, rings=8)


def bombinha(m, mao):
    """A bombinha de fumaça acesa, na palma da mão."""
    q = Q(m, tuple(mao["R"] + Vector((0.1, 0.72, -0.2))), (0, 0, -12))
    casca, boca, corda = lp.rgb(70, 76, 128), lp.rgb(120, 134, 164), lp.rgb(240, 220, 176)
    q.sphere("Bomba", casca, 0.62, segments=20, rings=12)
    q.lathe("BombaBoca", boca, [(0.24, 0.5), (0.24, 0.74), (0.0, 0.76)], segments=16)
    q.tube("BombaPavio", corda, [(0, 0.7, 0), (0.03, 0.92, 0), (0.18, 1.08, -0.02), (0.36, 1.12, -0.04)], 0.075, segments=8)
    for raio, cor, z in ((0.42, lp.rgb(255, 150, 40), 0.0), (0.24, lp.rgb(255, 236, 130), -0.1)):
        q.prism("Faisca", cor, base.estrela(raio, 0.5, 7), 0.14, pos=(0.44, 1.16, -0.05 + z), plane="XY", material="Neon")


def pizza(m, mao):
    """A fatia de frente, com o bico na direção da boca."""
    bico, cima = Vector((-0.86, 0.5, -0.12)).normalized(), Vector((-0.3, 0.24, -1.4))
    cima = (cima - bico * cima.dot(bico)).normalized()
    gira = Matrix((cima.cross(-bico), cima, -bico)).transposed().to_4x4()
    massa, queijo, carne = lp.rgb(226, 150, 66), lp.rgb(255, 212, 84), lp.rgb(214, 56, 44)
    f = lp.Model("Fatia", 99999, view=VIEW)
    mordida = [(-0.62, 0.04), (0.62, 0.04), (0.24, -0.98), (0.12, -0.86), (-0.02, -0.92), (-0.13, -0.84), (-0.24, -1.0)]
    f.prism("PizzaMassa", massa, lp.rounded_outline(mordida, 0.05, 3), 0.14, (0, 0, 0), bevel=0.03)
    f.prism("PizzaQueijo", queijo, lp.rounded_outline([(x * 0.93, z * 0.97 - 0.02) for x, z in mordida], 0.05, 3), 0.12, (0, 0.09, 0), bevel=0.04)
    f.tube("PizzaBorda", massa, [(-0.62, 0.06, -0.04), (-0.32, 0.08, 0.08), (0.0, 0.09, 0.11), (0.32, 0.08, 0.08), (0.62, 0.06, -0.04)], [0.17, 0.2, 0.21, 0.2, 0.17], segments=16, cap_rings=4)
    for x, z, r in ((0.2, -0.32, 0.17), (-0.24, -0.4, 0.16), (0.03, -0.7, 0.13)):
        f.lathe("PizzaCarne", carne, [(r, 0.12), (r, 0.18), (r * 0.82, 0.21), (0.0, 0.22)], (x, 0, z), segments=20)
    base.junta(m, f, Matrix.Translation(mao["R"] + Vector((0.0, 0.04, -0.32))) @ gira @ Matrix.Scale(1.5, 4))


def saco():
    """O saco gordo, de nó apertado, com a nota fugindo pela boca."""
    m = folha("Saco")
    Cantos.sack_down(Cantos.Pedaco(m, (0, 0, 0), (0, 10, 0)), "Saco", lp.rgb(240, 200, 140), (3.1, 2.9), lp.rgb(196, 84, 24), 14, 0.2)
    return m


def shape_gordo(bm, contorno, fundo, voltas=5):
    """Um contorno estufado dos dois lados, como balão."""
    aneis = []
    for r in range(-voltas, voltas + 1):
        a = math.radians(82) * r / voltas
        k = math.cos(a) ** 0.6
        aneis.append([bm.verts.new((x * k, y * k, fundo * math.sin(a))) for x, y in contorno])
    n = len(contorno)
    for a, b in zip(aneis, aneis[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(aneis[0][::-1])
    bm.faces.new(aneis[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def tonto():
    """A tontura: o caracol que gira na cabeça de quem levou uma, com três estrelas gordinhas em volta."""
    m = folha("Tonto")
    q = Q(m, (0, -0.25, 0), (0, 0, -8))
    caracol = []
    for k in range(47):
        a, r = math.radians(15 * k), 0.12 + 1.42 * (k / 46) ** 0.9
        caracol.append((r * 1.12 * math.cos(a), r * 0.8 * math.sin(a), 0.0))
    q.tube("Caracol", lp.rgb(142, 208, 255), caracol, [0.12 + 0.13 * math.sin(math.pi * min(1.0, 0.12 + 0.8 * k / 46)) for k in range(47)], segments=14, cap_rings=4)
    for x, y, r, giro, cor in ((-1.42, 0.92, 0.98, 14, (255, 206, 58)), (1.32, 1.04, 0.78, -18, (255, 146, 56)), (1.12, -1.2, 0.72, 10, (255, 228, 120))):
        contorno = lp.rounded_outline(base.estrela(r, 0.54), 0.16 * r, 3)
        q.add("Estrela", lp.rgb(*cor), shape_gordo, lp.place((x, y, -0.45), (0, 0, giro)), contorno=contorno, fundo=0.38 * r)
    return m


def casa():
    """Tem gente na sua casa: a casinha torta com a luz do alarme e um olho mascarado espiando pela janela."""
    m = folha("Casa")
    q = Q(m)
    parede, telha, telha2, madeira = lp.rgb(255, 232, 186), lp.rgb(226, 60, 52), lp.rgb(176, 38, 44), lp.rgb(140, 74, 28)
    q.prism("Parede", parede, [(-1.75, 0.0), (1.75, 0.0), (1.9, 2.6), (0.0, 4.3), (-1.9, 2.6)], 2.6, plane="XY", bevel=0.12)
    for s in (-1, 1):
        q.box("Telhado", telha, (3.1, 0.52, 3.3), (s * 1.22, 3.5, 0), rot=(0, 0, -s * 41), bevel=0.2, segments=3)
    q.box("Telhado", telha2, (0.62, 0.62, 3.4), (0, 4.5, 0), rot=(0, 0, 45), bevel=0.16, segments=2)
    # a luz do alarme girando no telhado
    q.cylinder("Sirene", lp.rgb(58, 64, 96), 0.26, 0.5, (0.0, 4.98, -0.3), segments=20, bevel=0.05)
    q.dome("Sirene", lp.rgb(255, 58, 58), 0.42, 0.72, (0.0, 5.08, -0.3), segments=20, rings=8, material="Neon")
    for s in (-1, 1):
        for a, r in ((18, 0.5), (52, 0.42)):
            c, k = math.cos(math.radians(a)), math.sin(math.radians(a))
            q.capsule("SireneRaio", lp.rgb(255, 176, 60), r, 0.1, (s * (0.98 * c), 5.36 + 0.9 * k, -0.3), rot=(0, 0, s * (a - 90) if s > 0 else 90 - a), segments=10, material="Neon")
    # a chaminé, a janela de guilhotina com as venezianas abertas, o escuro lá dentro e ele, de máscara, com o olho arregalado
    q.box("Chamine", telha2, (0.62, 1.5, 0.62), (-1.18, 4.35, 0.5), bevel=0.08, segments=2)
    q.box("Chamine", telha, (0.84, 0.3, 0.84), (-1.18, 5.08, 0.5), bevel=0.08, segments=2)
    q.prism("Caixilho", WHITE, lp.rounded_outline([(-1.22, 0.55), (1.22, 0.55), (1.22, 3.1), (-1.22, 3.1)], 0.5, 6), 0.36, pos=(0, 0, -1.36), plane="XY", bevel=0.06)
    q.prism("Escuro", lp.rgb(52, 40, 92), lp.rounded_outline([(-0.98, 0.72), (0.98, 0.72), (0.98, 2.88), (-0.98, 2.88)], 0.36, 6), 0.42, pos=(0, 0, -1.37), plane="XY")
    for s in (-1, 1):
        q.box("Veneziana", lp.rgb(60, 176, 120), (0.62, 2.3, 0.2), (s * 1.5, 1.86, -1.52), rot=(0, -s * 24, 0), bevel=0.08, segments=2)
        for k in range(4):
            q.box("VenezianaRipa", lp.rgb(38, 138, 92), (0.44, 0.14, 0.12), (s * 1.5, 1.1 + 0.5 * k, -1.63), rot=(0, -s * 24, 0), bevel=0.04)
    pele = lp.rgb(238, 186, 146)
    q.sphere("Cara", pele, 1.0, pos=(0.0, 1.62, -1.36), scale=(0.94, 0.94, 0.5), segments=28, rings=16)
    q.sphere("Mascara", INK, 1.0, pos=(0.0, 1.98, -1.5), scale=(1.0, 0.5, 0.48), segments=28, rings=14)
    for s, r in ((1, 0.4), (-1, 0.36)):
        q.sphere("Olho", OLHO, 1.0, pos=(s * 0.42 + 0.02, 1.99, -1.86), scale=(r, r * 1.14, 0.2), segments=22, rings=14)
        q.sphere("Pupila", INK, 1.0, pos=(s * 0.42 - 0.1, 1.95, -2.03), scale=(r * 0.42, r * 0.54, 0.08), segments=14, rings=10)
    # o parapeito com as pontas dos dedos da luva
    q.box("Parapeito", madeira, (2.9, 0.3, 0.66), (0, 0.5, -1.56), bevel=0.1, segments=2)
    for s in (-1, 1):
        for k in range(3):
            q.capsule("Luva", WHITE, 0.5, 0.17, (s * (0.62 + 0.3 * k), 0.76, -1.78), rot=(12, 0, s * -6), segments=12)
    return m


def macio(build, view):
    """O base.liso com as quinas do modelo de poucas faces amolecidas: o cabelo vira nuvem e o saco, pano. O que está em DURO fica como é."""
    make = base.liso(build, view)

    def pronto():
        m = make()
        liso = m.realize

        def realize():
            objects = liso()
            corte = min(v.co.z for o in objects for v in o.data.vertices) + 0.02  # a beirada do corte do busto fica reta
            for o in objects:
                if o.name.startswith(DURO):
                    continue
                vinco, vs = o.data.attributes["crease_edge"].data, o.data.vertices
                for e in o.data.edges:
                    reto = all(vs[k].co.z < corte for k in e.vertices)
                    vinco[e.index].value, e.use_edge_sharp = float(reto), reto
                for p in o.data.polygons:
                    p.use_smooth = True
            return objects
        m.realize = realize
        return m
    return pronto


ICONS = {
    "rival_1": (busto("MaoLeve", (3, 14, -7), {"R": ((1.36, 3.78, -1.1), (1, -0.6, 0.3), (0, 0, 0))}, 2.62, dinheiro), VIEW),
    "rival_2": (busto("Fumaca", (8, -12, 5), {"R": ((1.32, 2.42, -1.3), (1, -0.8, 0.2), (0, 0, 0))}, 2.5, bombinha), VIEW),
    "rival_3": (busto("Pantufa", (2, 10, 6), {"R": ((1.66, 2.86, -1.05), (1, -0.8, 0.2), (0, 0, 0))}, 2.2, pizza), VIEW),
    "rival_saco": (saco, (-0.12, 0.16, -1.4)),
    "rival_tonto": (tonto, (-0.1, 0.12, -1.4)),
    "rival_casa": (casa, (-0.42, 0.22, -1.4)),
}


def desenha(nome):
    build, view = ICONS[nome]
    pronto = base.liso if nome == "rival_casa" else macio
    base.render(pronto(build, view)(), os.path.join(base.OUT, nome + ".png"), EDGE)


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        desenha(nome)
        print("ok", nome)
