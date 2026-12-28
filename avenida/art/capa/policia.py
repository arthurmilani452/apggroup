"""
Os policiais novos na capa: os próprios bonecos do jogo. O corpo é o do povo da rua (PedCorpo), a cabeça, a roupa e a arma são os modelos Pol* do
blender/Policiais.py, e as cores e as medidas são as da ficha (Config.PoliceLook). O tronco vem da corrida de cada um no Shared/PoliceClips (quem lê os
dois é a prévia, tools/preview/ladroes.py, pelo Lune); a perna abre mais, porque o passinho rápido do jogo parado numa foto vira um agachamento, e o braço e o
rosto vão para onde a foto pede. Só aqui cada peça ganha mais lados (a quina de verdade fica) e o acabamento do resto da capa: farda de pano, pele, ouro, couro.

    gente = policia.corpos()                       # antes de montar a rua: quem prepara as malhas do mapa muda as formas do lowpoly e apaga a cena
    c = policia.corre(q, gente["Bigode"], **policia.FUGA["Bigode"])           # depois dela, no chão da foto

Direções da foto, sempre no lugar da pessoa: (direita, cima, para longe da lente).
"""
import math
import os
import re
import sys

import bpy  # antes do bmesh
import bmesh  # noqa: I001
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import bloco
import estudio as e
import mapa
import tintas
from bloco import giro
from tintas import faixa, mistura, no, soma

sys.path += [os.path.join(mapa.ART, "blender"), os.path.join(mapa.ART, "..", "tools", "preview")]

QUINA = math.radians(75)  # aresta mais fechada que isso é quina mesmo (a estrela, a fivela); o resto é curva de poucas faces e arredonda
CURVA, PONTA = math.radians(65), math.radians(100)  # na borda de uma peça aberta: até CURVA é arco, até PONTA um canto amolecido, daí em diante é ponta
JUNTAS = ("Root", "Waist", "Neck", "Shoulder", "Elbow", "Wrist", "Hip", "Knee", "Ankle")


def _pernas(rh, rk, ra, lh, lk, la, abre=3):
    """Coxa, joelho e pé, da direita e da esquerda, e quanto as pernas abrem para os lados, em graus."""
    return {"RightHip": (rh, 0, abre), "RightKnee": (-rk, 0, 0), "RightAnkle": (ra, 0, 0),
            "LeftHip": (lh, 0, -abre), "LeftKnee": (-lk, 0, 0), "LeftAnkle": (la, 0, 0)}


# quando: o segundo da corrida; x: a coluna da foto; fundo: studs da lente; vira: quanto o corpo vira para a direita da foto, atrás do ladrão; tomba: o corpo
# inteiro (para a frente é negativo; de lado); olha: o rosto, em graus da lente (para a direita, para cima, tombo); grita: a boca, veja _boca;
# braços: mao = a direção dela a partir do ombro e quanto do braço estica, cot = o lado do cotovelo, cabo = para onde aponta a arma, dedos = para onde vão os
# dedos, torce = quanto a mão gira em volta disso, ombro = quantos studs o braço inteiro recua, para o ombro sumir na roupa.
# As cabeças param embaixo do letreiro, e ninguém encosta em ninguém
FUGA = {
    "Coxinha": dict(quando=0.24, x=0.073, fundo=14.2, vira=32, tomba=(-32, 0), olha=(14, 2, 5), grita=(1, -1.8, 0),
                    pernas=_pernas(2, 68, -10, 88, 38, 24), bracos={
        "Left": dict(mao=(0.62, 0.72, -0.3, 0.80), cot=(0.8, -1, 0.1), dedos=(0.25, 1, -0.15)),
        "Right": dict(mao=(0.5, -0.5, -1, 0.85), cot=(-1, -0.5, 0.2), cabo=(0.7, 0.5, -0.6))}),
    "Bigode": dict(quando=0.2, x=0.2146, fundo=16.4, vira=50, tomba=(-38, 0), olha=(18, 9, 5), grita=(1.6, 2.4, 0.03),
                   pernas=_pernas(0, 66, -20, 90, 62, 12), bracos={
        "Right": dict(mao=(1, 0, -0.5, 0.95), cot=(-0.2, -1, 0), cabo=(1, 0.45, -0.5)),
        "Left": dict(mao=(-1, -0.35, 0.1, 0.95), cot=(0, 1, 0.4), dedos=(-1, -0.2, 0))}),
    "Lurdinha": dict(quando=0.4, x=0.378, fundo=14.6, vira=30, tomba=(-30, 0), olha=(22, 2, -9), grita=(1, 2.2, 0),
                     pernas=_pernas(-4, 42, -25, 72, 46, 22, -6), bracos={
        "Right": dict(mao=(-0.72, 0.66, 0, 0.8), cot=(-1, -0.8, 0), cabo=(-0.24, 1, 0.1), torce=8, ombro=(0.12, 0.05, 0.4)),
        "Left": dict(mao=(0.95, 0.05, -0.4, 0.95), cot=(0.2, -1, 0.2), dedos=(1, 0.1, -0.4))}),
}


# ---------------------------------------------------------------------------------------------------------------------
# os corpos, tirados do jogo
# ---------------------------------------------------------------------------------------------------------------------

_CORPOS = {}


def corpos():
    """{nome: o corpo dele}, os do FUGA: a ficha, a corrida no segundo `quando` e as peças em pé [(rótulo, membro, cor, pontos, faces)]. Só se faz uma vez."""
    if _CORPOS:
        return _CORPOS
    import ladroes as previa
    import Pedestres
    import Policiais

    ids = [p["Id"] for p in previa.ask_lune([], "policia")["look"]["People"]]
    d = previa.ask_lune([dict(person=ids.index(n) + 1, clip=f"Pol{n}Run", t=k["quando"]) for n, k in FUGA.items()], "policia")
    todos = Pedestres.build(["PedCorpo"])[0].groups.values()
    modelos = {m.name: [g for g in m.groups.values() if g["label"] != "Pivot" and not g.get("exact")] for m in Policiais.build()}
    for nome, pose in zip(FUGA, d["poses"]):
        n = ids.index(nome)
        ficha = d["look"]["People"][n]
        some = {*ficha["Calm"], *ficha["Wink"]}  # bravos, de olho aberto
        pecas = [(g["label"], p["limb"], tuple(p.get("color") or ()) or _cor(g), *_forma(g["bm"], p["left"])) for p in d["pieces"][n] for g in todos
                 if g["label"] == p["piece"] and p["piece"] not in ("Olho", "Pupila", "Susto")]  # o rosto é o do modelo de cada um
        pecas += [(g["label"], previa.limb_of(g["label"]), _cor(g), *_forma(g["bm"])) for g in modelos[ficha["Model"]] if g["label"] not in some]
        _CORPOS[nome] = dict(nome=nome, ficha=ficha, juntas=_juntas(d["look"]["Rig"]["Joints"], ficha["Scale"]), pecas=pecas,
                             nuca=Vector(next(j[3] for j in d["look"]["Rig"]["Joints"] if j[0] == "Neck")),
                             pose={k: Matrix(((*v[3:6], v[0]), (*v[6:9], v[1]), (*v[9:12], v[2]), (0, 0, 0, 1))) for k, v in pose.items()})
    return _CORPOS


def _cor(g):
    return tuple(int(round(255 * c)) if max(g["color"][:3]) <= 1 else int(round(c)) for c in g["color"][:3])


def _forma(bm, espelha=False):
    """Os pontos e as faces de uma malha do lowpoly; a peça da esquerda é a da direita no espelho."""
    bm.verts.index_update()
    v = np.array([tuple(p.co) for p in bm.verts]) * ((-1, 1, 1) if espelha else (1, 1, 1))
    return v, [[p.index for p in f.verts][::-1 if espelha else 1] for f in bm.faces]


def _juntas(lista, escala):
    """{junta: (pai, filho, onde ela fica no boneco em pé, já do tamanho dele)}, dos dois lados."""
    alto, largo = escala
    out = {}
    for nome, pai, filho, (x, y, z) in lista:
        out[nome] = (pai, filho, Vector((x * largo, y * alto, z * largo)))
        if nome.startswith("Right"):
            out["Left" + nome[5:]] = (pai.replace("Right", "Left"), filho.replace("Right", "Left"), Vector((-x * largo, y * alto, z * largo)))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# a pose
# ---------------------------------------------------------------------------------------------------------------------

def _em(p):
    return Matrix.Translation(p)


def _pose(c, pernas):
    """O lugar de cada membro: os giros do clipe, com as pernas trocadas."""
    m = {"HumanoidRootPart": Matrix.Identity(4)}
    for nome in [j if i < 3 else lado + j for lado in ("Right", "Left") for i, j in enumerate(JUNTAS) if i > 2 or lado == "Right"]:
        pai, filho, p = c["juntas"][nome]
        g = giro(*pernas[nome]) if nome in pernas else _em(-p) @ c["pose"][pai].inverted() @ c["pose"][filho] @ _em(p)
        m[filho] = m[pai] @ _em(p) @ g @ _em(-p)
    return m


def _base(u, f):
    """Os eixos de um osso: u = o comprido, f = para que lado é a frente."""
    u = u.normalized()
    f = (f - u * f.dot(u)).normalized()
    return Matrix((u.cross(f), u, f)).transposed()


def _braco(m, juntas, lado, alvo, cot, cabo=None, dedos=None, torce=0.0):
    """Leva o pulso até `alvo`, com o cotovelo para o lado `cot`; a mão aponta a arma (o -Z dela) para `cabo` ou os dedos (o -Y) para `dedos`."""
    (pai, cima, ps), (_, baixo, pe), (_, mao, pw) = (juntas[lado + j] for j in ("Shoulder", "Elbow", "Wrist"))
    s, a, b, d = m[pai] @ ps, pe - ps, pw - pe, alvo - m[pai] @ ps
    r = max(min(d.length, (a.length + b.length) * 0.998), abs(a.length - b.length) * 1.02 + 1e-3)
    d.normalize()
    k = (a.length_squared + r * r - b.length_squared) / (2 * a.length * r)
    fora = (cot - d * cot.dot(d)).normalized()
    c = s + d * (a.length * k) + fora * (a.length * math.sqrt(max(0.0, 1 - k * k)))
    h = s + d * r
    u, w = (c - s).normalized(), (h - c).normalized()
    f = w - u * w.dot(u)
    f = f.normalized() if f.length > 1e-4 else -fora
    f2, frente = u.cross(f).cross(w), Vector((0, 0, -1))
    m[cima] = _em(s) @ (_base(u, f) @ _base(a, frente).transposed()).to_4x4() @ _em(-ps)
    r2 = _base(w, f2) @ _base(b, frente).transposed()
    m[baixo] = _em(c) @ r2.to_4x4() @ _em(-pe)
    if cabo:
        z = -cabo.normalized()
        y = -(w - z * w.dot(z)).normalized()  # o braço chega na mão do jeito menos dobrado que der
        r2, eixo = Matrix((y.cross(z), y, z)).transposed(), cabo
    elif dedos:
        y = -dedos.normalized()
        z = -(f2 - y * f2.dot(y)).normalized()
        r2, eixo = Matrix((y.cross(z), y, z)).transposed(), dedos
    else:
        eixo = w
    m[mao] = _em(h) @ (Matrix.Rotation(math.radians(torce), 3, eixo) @ r2).to_4x4() @ _em(-pw)


# ---------------------------------------------------------------------------------------------------------------------
# o acabamento
# ---------------------------------------------------------------------------------------------------------------------

def _olho(cor):
    """O branco do olho: molhado, com um resto de luz própria, para o olhar aparecer com a capa pequena."""
    k = ("olho", cor)
    if k not in tintas._TINTAS:
        m, t = tintas._novo("olho")
        c = e.lin(e.hexa(cor))
        b = no(t, "BsdfPrincipled", Base_Color=c, Roughness=0.16, Coat_Weight=1.0, Coat_Roughness=0.03, Emission_Color=c, Emission_Strength=0.10)
        tintas._fecha(t, b.outputs[0])
        tintas._TINTAS[k] = m
    return tintas._TINTAS[k]


def _goela(cor, beira):
    """Dentro do grito: escuro em cima e a língua embaixo, sem brilho nenhum (com brilho a boca parece estufada). beira: a altura do lábio de baixo no meio
    da boca, de 0 a 1."""
    k = ("goela", cor, beira)
    if k not in tintas._TINTAS:
        m, t = tintas._novo("goela")
        p = no(t, "VectorMath", "SUBTRACT", _0=no(t, "TexCoord").outputs["Generated"], _1=(0.5, 0.5, beira)).outputs[0]
        p = no(t, "VectorMath", "MULTIPLY", _0=p, _1=(1 / 0.34, 0, 1 / (0.5 - 0.5 * beira))).outputs[0]
        lingua = faixa(t, no(t, "VectorMath", "LENGTH", _0=p).outputs[1], 0.88, 1.0, 1.0, 0.0)
        c = mistura(t, lingua, tintas._escala(e.lin(e.hexa(cor)), 0.45), e.lin(e.hexa("E25C60")))
        b = no(t, "BsdfPrincipled", Base_Color=c, Roughness=1.0, Specular_IOR_Level=0.0, Emission_Color=c, Emission_Strength=0.4)
        tintas._fecha(t, b.outputs[0])
        tintas._TINTAS[k] = m
    return tintas._TINTAS[k]


def _casquinha(cor):
    """A coxinha: a farinha frita, em grãozinhos, mais queimada nos altos; um tom mais amarela, porque o fim de tarde avermelha tudo."""
    k = ("casquinha", cor)
    if k not in tintas._TINTAS:
        m, t = tintas._novo("casquinha")
        rep = tintas._atributo(t, "rep").outputs["Vector"]
        grao, mancha = tintas._ruido(t, 26.0, 3, 0.6, rep), tintas._ruido(t, 4.0, 3, 0.6, rep)
        b = no(t, "BsdfPrincipled", Roughness=0.58, Subsurface_Weight=0.15, Subsurface_Scale=0.08)
        tom = no(t, "VectorMath", "SCALE", _0=[a * b for a, b in zip(e.lin(e.hexa(cor)), (0.9, 1.4, 1.1))], Scale=soma(t, 0.55, (grao, 0.55), (mancha, 0.45)))
        t.links.new(tom.outputs[0], b.inputs["Base Color"])
        t.links.new(tintas._relevo(t, grao, 0.55, 0.05), b.inputs["Normal"])
        tintas._fecha(t, b.outputs[0])
        tintas._TINTAS[k] = m
    return tintas._TINTAS[k]


# (rótulo, acabamento), a primeira que bate; o que é da cor da pele da pessoa vira pele, e a boca é a _goela
JEITOS = [(re.compile(a), b) for a, b in [
    ("HeadOlho", _olho), ("HandLCoxinha", _casquinha), ("HeadPupila|HeadLente", "vidro"), ("Cabelo|Coque|Bigode|Sobra|Brava", "pelo"),
    ("Nariz|Bochecha", "pele"), ("Sola|Chinelo|Tira", "borracha"), ("Brasao|Distintivo|Ponta", "ouro"), ("Algema", "metal"), ("Recheio", "fosco"),
    ("Aba|Gola|Cassetete|Tenis", "ferro"), ("Caneta|Bolsa|Cobertura", "plastico"), ("", "pano")]]


def _tinta(rotulo, cor, ficha):
    h = "%02X%02X%02X" % tuple(cor)
    jeito = next(j for r, j in JEITOS if r.search(rotulo))
    if callable(jeito):
        return jeito(h)
    if jeito == "pele" or max(abs(a - b) for a, b in zip(cor, ficha["Colors"]["Skin"])) < 8:
        return bloco._pele(h)
    if jeito == "pano" and max(cor) > 60:
        return bloco._pano("farda " + h, h, trama=30.0, forca=0.16, brilho=0.3)
    return tintas.tinta(h, "ferro" if jeito == "pano" else jeito)  # o pano quase preto é bota de couro


# ---------------------------------------------------------------------------------------------------------------------
# na foto
# ---------------------------------------------------------------------------------------------------------------------

def _boca(v, faces, rosto, largo, alto, desce):
    """O grito: a boca dele tantas vezes mais larga e mais alta (alto negativo põe os cantos para baixo: para cima parece que ele ri), `desce` studs mais
    embaixo e sempre encostada no `rosto`, a árvore das peças de pele da cabeça."""
    meio = (v[:, 1].min() + v[:, 1].max()) / 2
    nova = np.column_stack([v[:, 0] * largo, meio - desce + (v[:, 1] - meio) * alto, v[:, 2]])

    def pele(p):
        onde = rosto.ray_cast(Vector((p[0], p[1], -9)), Vector((0, 0, 1)))[0]
        return onde.z if onde else p[2]

    nova[:, 2] += [pele(b) - pele(a) for a, b in zip(v, nova)]
    return nova, faces if alto > 0 else [f[::-1] for f in faces]


def _canto(v):
    """Quanto o ponto da borda fica preso quando a peça arredonda: 0 = é um pedaço de curva, 1 = é uma ponta."""
    lados = [a.other_vert(v).co - v.co for a in v.link_edges if a.is_boundary]
    if len(lados) != 2 or not lados[0].length * lados[1].length:
        return 1.0
    dobra = lados[0].angle(-lados[1])
    return 0.0 if dobra < CURVA else 0.32 if dobra < PONTA else 1.0


def _peca(nome, v, faces, material, m, niveis):
    """A peça lisa: a malha do jogo subdividida na hora da foto, com o vinco só nas quinas de verdade. v: em pé, nos eixos do Roblox; m: o lugar no mapa."""
    me = bpy.data.meshes.new(nome)
    me.from_pydata(np.column_stack([v[:, 0], -v[:, 2], v[:, 1]]).tolist(), [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    viva = [not a.is_manifold or a.calc_face_angle(math.pi) > QUINA for a in bm.edges]
    presa = [_canto(p) if p.is_boundary else 0.0 for p in bm.verts]
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.edges.foreach_set("use_edge_sharp", viva)
    me.attributes.new("crease_edge", "FLOAT", "EDGE").data.foreach_set("value", np.array(viva, np.float32))
    me.attributes.new("crease_vert", "FLOAT", "POINT").data.foreach_set("value", np.array(presa, np.float32))
    me.attributes.new("rep", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", v.astype(np.float32).ravel())  # o repouso: a trama do pano não escorrega
    me.materials.append(material)
    o = bpy.data.objects.new(nome, me)
    bpy.context.scene.collection.objects.link(o)
    o.matrix_world = mapa.C @ m @ mapa.CI
    lisa = o.modifiers.new("Redondo", "SUBSURF")
    lisa.levels, lisa.render_levels = 1, niveis
    return o


class Policial:
    """Um policial já no mapa: os objetos dele e onde fica cada membro (para as luzes, como no bloco.Ator)."""

    def __init__(self, nome, m):
        self.nome, self.m, self.objs = nome, m, []

    def ponto(self, membro, p=(0, 0, 0)):
        """Um ponto do membro no mapa; o da cabeça se conta do meio dela."""
        return self.m[membro] @ Vector(p)


def corre(q, c, x, fundo, vira, tomba, olha, grita, bracos, pernas, piso=0.30, quando=None):
    """O corpo `c` (corpos()) correndo na foto `q` (novas.Quadro), com o pé de apoio na altura `piso` (a laje da praça). O resto está
    em cima do FUGA; o `quando` já serviu no corpos()."""
    ficha, juntas, nuca = c["ficha"], c["juntas"], c["nuca"]
    alto, largo = ficha["Scale"]
    corpo = Matrix.Diagonal((largo, alto, largo, 1))
    m = _pose(c, pernas)
    p = q.chao(x, fundo, piso)
    w = _em(p) @ Matrix.Rotation(math.radians(q.encara(p, vira)), 4, "Y") @ giro(tomba[0], 0, tomba[1])
    pes = [(k, v) for r, k, _, v, _ in c["pecas"] if "Foot" in k]
    baixo = min(float(bloco.poe(v, w @ m[k] @ corpo)[:, 1].min()) for k, v in pes)
    w = _em(Vector((0, piso - baixo, 0))) @ w
    m = {k: w @ v for k, v in m.items()}

    longe = (p - q.olho) * Vector((1, 0, 1))
    longe.normalize()
    direita, cima = longe.cross(Vector((0, 1, 0))), Vector((0, 1, 0))

    def rumo(d):
        return (direita * d[0] + cima * d[1] + longe * d[2]).normalized()

    for lado, b in bracos.items():
        braco = sum((juntas[lado + j][2] - juntas[lado + i][2]).length for i, j in (("Shoulder", "Elbow"), ("Elbow", "Wrist")))
        alvo = m["UpperTorso"] @ juntas[lado + "Shoulder"][2] + rumo(b["mao"]) * braco * b["mao"][3]
        _braco(m, juntas, lado, alvo, rumo(b["cot"]), *(rumo(b[k]) if k in b else None for k in ("cabo", "dedos")), b.get("torce", 0.0))
        r, u, f = b.get("ombro", (0, 0, 0))
        for k in ("UpperArm", "LowerArm", "Hand"):
            m[lado + k] = _em(direita * r + cima * u + longe * f) @ m[lado + k]

    lado, sobe, tombo = (math.radians(k) for k in olha)
    z = -rumo((math.sin(lado) * math.cos(sobe), math.sin(sobe), -math.cos(lado) * math.cos(sobe)))
    eixo = ((m["UpperTorso"].to_3x3() @ cima).normalized() * 0.3 + cima * 0.7).cross(z).normalized()
    vista = (Matrix((eixo, z.cross(eixo), z)).transposed() @ Matrix.Rotation(tombo, 3, "Z")).to_4x4()
    cabeca = _em(m["UpperTorso"] @ Vector((0, nuca.y * alto, 0))) @ vista @ Matrix.Scale(ficha["Head"], 4) @ _em(-nuca)

    pontos, planos = [], []
    for rotulo, _, _, v, faces in c["pecas"]:
        if rotulo in ("Cabeca", "HeadBochecha"):
            planos += [[k + len(pontos) for k in f] for f in faces]
            pontos += v.tolist()
    rosto = BVHTree.FromPolygons(pontos, planos)
    a = Policial(c["nome"], {**m, "Head": cabeca @ _em(Vector((0, 4.3, 0)))})
    for rotulo, membro, cor, v, faces in c["pecas"]:
        if rotulo == ficha["Scream"]:
            v, faces = _boca(v, faces, rosto, *grita)
            fora = abs(v[:, 0])  # quem fica no meio da boca (a da Magrela e a do Novato não têm ponto bem no zero)
            beira = (v[fora < max(0.02, fora.min() + 0.01), 1].min() - v[:, 1].min()) / np.ptp(v[:, 1])
            tinta = _goela("%02X%02X%02X" % tuple(cor), round(float(beira), 2))
        else:
            tinta = _tinta(rotulo, cor, ficha)
        onde, niveis = (cabeca, 3) if membro == "Head" else (m[membro] @ corpo, 2)
        a.objs.append(_peca(f"{c['nome']} {rotulo}", v, faces, tinta, onde, niveis))
    bpy.context.view_layer.update()
    return a
