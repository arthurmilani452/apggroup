"""
As figurinhas dos cinco seguranças da casa (seg_1 a seg_5, na ordem do nível): o busto de cada um, com atitude. São os próprios bonecos do jogo: os modelos do
blender/SegurancasCasa.py no corpo do povo da rua, com a ficha do Config.KeeperLook, parados num instante de um clipe do Shared/KeeperClips (quem lê os dois é
a prévia, tools/preview/ladroes.py, pelo Lune). Só na foto a cabeça cresce um pouco e se vira para quem olha, o corpo é cortado na cintura e tudo fica mais
redondo. Fundo transparente e o contorno escuro dos outros ícones (icones_base.render). Saída: avenida/art/icons/seg_<n>.png, 512 × 512.

  python3 avenida/art/icones_guardas.py          # as cinco
  python3 avenida/art/icones_guardas.py seg_2    # só essa
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))
sys.path.insert(0, os.path.join(HERE, "..", "tools", "preview"))

import icones_base as base  # noqa: E402  (o bpy antes)
import bmesh  # noqa: E402
import ladroes as previa  # noqa: E402
import lowpoly as lp  # noqa: E402
import Pedestres  # noqa: E402
import SegurancasCasa  # noqa: E402
from LojinhasKit import C  # noqa: E402
from Malas import Q  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

QUINA = math.radians(75)  # aresta mais fechada que isso fica viva (a beirada da fivela, da estrela); o resto é curva de poucas faces e arredonda
CURVA, PONTA = math.radians(65), math.radians(100)  # o mesmo na borda de uma peça aberta: até CURVA vira arco (a pupila de nove lados), até PONTA fica um canto
# amolecido (a pétala, o curativo) e daí em diante é ponta mesmo (a do raio)
FOLGA = {"HandLFaixa": 0.03, "HandRFaixa": 0.03}  # a faixa do El Trovão um fio mais longe da mão, que depois de arredondada aparecia por ela
# a letra Z, de contorno, vista de frente (o +X do boneco fica à esquerda de quem olha)
Z = [(0.32, 0.36), (-0.32, 0.36), (-0.32, 0.17), (0.06, -0.18), (-0.32, -0.18), (-0.32, -0.36), (0.32, -0.36), (0.32, -0.17), (-0.06, 0.18), (0.32, 0.18)]


def matriz(v):
    """Os doze números de um CFrame (o lugar e o giro, linha por linha) como matriz."""
    return Matrix(((v[3], v[4], v[5], v[0]), (v[6], v[7], v[8], v[1]), (v[9], v[10], v[11], v[2]), (0, 0, 0, 1)))


def busto(tipo, clipe, segundo, cabeca, giro, corta, cara="", roda=None, mais=None):
    """A pessoa do tipo (Config.Guards) no `segundo` do `clipe` dela, da altura `corta` para cima. cabeca = quantas vezes a cabeça cresce; giro = para onde ela olha,
    a partir do peito (x, y, z em graus); cara = "" (a sobrancelha de sempre), "bravo" ou "dorme" (de olho fechado). roda = {rótulo: graus}: a peça da arma que
    gira em volta do cabo, para aparecer de lado. mais(q, nuca) desenha o que vai em volta."""
    def make():
        gente = [p["Kind"] for p in previa.ask_lune([], "casa")["look"]["People"]]
        n = gente.index(tipo)
        dados = previa.ask_lune([dict(person=n + 1, clip="Cas" + tipo.removeprefix("Casa") + clipe, t=segundo)], "casa")
        ficha, pose = dados["look"]["People"][n], {membro: matriz(v) for membro, v in dados["poses"][0].items()}
        (alto, largo), nuca = ficha["Scale"], next(Vector(j[3]) for j in dados["look"]["Rig"]["Joints"] if j[0] == "Neck")
        no_alto = Matrix.Translation(Vector((0, nuca.y * alto, 0)))
        corpo = Matrix.Diagonal((largo, alto, largo, 1))
        rosto = no_alto @ lp.place((0, 0, 0), giro) @ Matrix.Scale(ficha["Head"] * cabeca, 4) @ Matrix.Translation(-nuca)
        fora = {*ficha["Angry" if cara != "bravo" else "Calm"], *(ficha["Wink"] if cara != "dorme" else ())}
        cabo = Matrix.Translation(corpo @ Vector(ficha["Tool"]["At"]))
        m = lp.Model(tipo, 99999)
        m.pivot()

        def veste(nome, grupo, membro, cor=None, espelho=False):
            parte = lp.Model(nome, 99999)
            parte.groups = {("peca", ""): dict(grupo, color=cor or grupo["color"])}
            if grupo["label"] in FOLGA:
                bm = parte.groups["peca", ""]["bm"] = grupo["bm"].copy()
                bm.normal_update()
                for v, para in [(v, v.normal.copy()) for v in bm.verts]:
                    v.co += para * FOLGA[grupo["label"]]
            onde = pose["UpperTorso"] @ rosto if membro == "Head" else pose[membro] @ corpo
            if grupo["label"] in (roda or {}):
                onde = pose[membro] @ cabo @ lp.place((0, 0, 0), (0, 0, roda[grupo["label"]])) @ cabo.inverted() @ corpo
            base.junta(m, parte, onde @ (Matrix.Diagonal((-1, 1, 1, 1)) if espelho else Matrix()))

        kit = Pedestres.build(["PedCorpo"])[0].groups.values()
        for i, peca in enumerate(dados["pieces"][n]):
            if peca["piece"] in ("Olho", "Pupila", "Susto"):  # o olho e a boca são os do modelo de cada um
                continue
            for k, g in enumerate(kit):
                if g["label"] == peca["piece"]:
                    veste(f"corpo{i}.{k}", g, peca["limb"], lp.rgb(*peca["color"]) if peca.get("color") else None, peca["left"])
        dele = next(d for d in SegurancasCasa.build() if d.name == ficha["Model"])
        for i, g in enumerate(dele.groups.values()):
            if g["label"] != "Pivot" and not g.get("exact") and g["label"] not in fora:
                veste(f"dele{i}", g, previa.limb_of(g["label"]))
                if g["label"] in ficha["Wink"]:  # a pálpebra do modelo é de um olho só (a careta da pancada): quem dorme fecha os dois
                    veste(f"outro{i}", g, "Head", espelho=True)
        # o corte da cintura
        for g in m.groups.values():
            if g["label"] == "Pivot":
                continue
            cut = bmesh.ops.bisect_plane(g["bm"], geom=[*g["bm"].verts, *g["bm"].edges, *g["bm"].faces], plane_co=(0, corta, 0), plane_no=(0, 1, 0), clear_inner=True)
            borda = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            if borda:
                bmesh.ops.holes_fill(g["bm"], edges=borda, sides=0)
        for chave in [k for k, g in m.groups.items() if g["label"] != "Pivot" and not g["bm"].faces]:
            del m.groups[chave]
        if mais:
            mais(Q(m), pose["UpperTorso"] @ no_alto.translation)
        return m
    return make


def ronco(q, p):
    """Os dois Z de quem está dormindo no serviço."""
    for x, y, z, giro, k in ((-1.75, 1.75, -0.2, -14, 0.95), (-2.35, 2.75, -0.2, 10, 1.35)):
        q.slab("Ronco", C("FFFFFF"), [(a * k, b * k) for a, b in Z], 0.24, pos=(p.x + x, p.y + y, p.z + z), rot=(0, 0, giro), plane="XY", bevel=0.05, segments=2)


def canto(v):
    """Quanto o vértice da borda fica preso no lugar quando a peça arredonda: 0 = é um pedaço de curva, 1 = é uma ponta."""
    lados = [e.other_vert(v).co - v.co for e in v.link_edges if e.is_boundary]
    if len(lados) != 2 or not lados[0].length * lados[1].length:
        return 1.0
    dobra = lados[0].angle(-lados[1])
    return 0.0 if dobra < CURVA else 0.32 if dobra < PONTA else 1.0


def redondo(build, view):
    """O base.liso com o vinco só nas quinas de verdade: o modelo do jogo é de poucas faces, e na figurinha o braço, o dedo e o cabelo saem redondos."""
    make = base.liso(build, view)

    def pronto():
        m = make()
        liso = m.realize

        def realize():
            objects = liso()
            for o in objects:
                bm = bmesh.new()
                bm.from_mesh(o.data)
                viva = [not e.is_manifold or e.calc_face_angle(math.pi) > QUINA for e in bm.edges]
                presa = [canto(v) if v.is_boundary else 0.0 for v in bm.verts]
                bm.free()
                vinco, pino = o.data.attributes["crease_edge"].data, o.data.attributes["crease_vert"].data
                for e in o.data.edges:
                    vinco[e.index].value, e.use_edge_sharp = float(viva[e.index]), viva[e.index]
                for i, fica in enumerate(presa):
                    pino[i].value = fica
            return objects
        m.realize = realize
        return m
    return pronto


ICONS = {
    # Seu Zé cochilou em pé, de boca aberta, com a lanterna na mão
    "seg_1": (busto("CasaZe", "Dust", 1.6, 1.12, (10, -8, 12), 1.98, "dorme", mais=ronco), (0.3, 0.12, -1.4)),
    # Dona Neide de chinelo em punho, saindo atrás de alguém
    "seg_2": (busto("CasaNeide", "Run", 0.0, 1.06, (2, 16, 6), 1.72, "bravo"), (-0.42, 0.14, -1.4)),
    # Tonhão ocupa a porta inteira: a mão junto da mão e o olho por cima dos óculos
    "seg_3": (busto("CasaTonhao", "Arrive", 0.8, 1.36, (-10, -8, 0), 2.1, "bravo"), (0.26, 0.08, -1.4)),
    # El Trovão mostra o muque, dos dois lados
    "seg_4": (busto("CasaTrovao", "Gloat", 1.3, 1.3, (-2, 8, -4), 2.5, "bravo"), (-0.2, 0.08, -1.4)),
    # o Cavaleiro de martelão erguido, com o barril dele de lado
    "seg_5": (busto("CasaCavaleiro", "Dust", 0.72, 1.36, (-6, -8, 4), 2.9, "bravo", roda={"HandRMartelo": 60}), (0.3, 0.1, -1.4)),
}


def desenha(name):
    build, view = ICONS[name]
    base.render(redondo(build, view)(), os.path.join(base.OUT, name + ".png"))


if __name__ == "__main__":
    os.makedirs(base.OUT, exist_ok=True)
    for nome in sys.argv[1:] or ICONS:
        desenha(nome)
        print("ok", nome)
