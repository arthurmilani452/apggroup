"""
O ícone e as capas novas do jogo: fotos da nossa cena de verdade. O mapa (mapa.py), o ladrão e a polícia em blocos (bloco.py) e o letreiro da praça
aceso, no fim de tarde. Nada é colado por cima: o nome é o letreiro.

    bash .../bl.sh novas.py icone            os dois ícones com o nome e o ícone sem o nome
    bash .../bl.sh novas.py fuga pt en       a capa da fuga nas duas línguas (salto, casa, natal: as outras)
    bash .../bl.sh novas.py entrada pt en    as fotos da tela de carregamento (normal e neve, apagado e aceso)
    ... --estudo                             pequena e com poucas amostras, em CAPA_TMP

Antes, no ambiente: CAPA_MAPA = a pasta dos JSON do tools/preview/export.py (d, n, d_en e n_en) e CAPA_TMP = onde ficam as malhas prontas e a luz crua.

Tudo nas coordenadas do Roblox (Y para cima; a avenida segue o +X). Quem olha para o letreiro olha para o +X, com o +Z na direita.
"""
import math
import os
import sys

import bpy  # antes do bmesh
import bmesh  # noqa: I001
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter

import bloco
import estudio as e
import grana
import malhas
import mapa
import revela
import tintas
from bloco import giro
from tintas import conta, faixa, mistura, no, soma

HERE = os.path.dirname(os.path.abspath(__file__))
NOVAS = os.path.join(HERE, "novas")

LARANJA, VIOLETA, VERMELHO, AZUL = (255, 150, 80), (128, 112, 255), (255, 34, 30), (30, 84, 255)

# o que sai da praça para a câmera ver a rua: o chafariz e a estátua no meio, os quadros e o relógio da corrida (têm texto), os bancos
PRACA = ("Chafariz", "EstatuaMascote", "PainelRanking", "CronometroPlaca", "OnibusSucata", "GambaSucata", "DiscoNascer", "BaraoToucinho", "BancoPraca",
         "PlacaRua", "Bandeirinhas", "ArcoPraia", "ArcoDeserto", "ArcoNeon", "ArcoNobre", "ArcoFinanceiro", "ArcoObra")


def limpa(*mais):
    """O filtro do mapa para a capa: sem os escritos (o nome das lojas também), sem o que está em PRACA e sem o que vier em `mais`."""
    def sem(x, y, z, nome):
        if not isinstance(nome, str):
            return False
        return nome == "texto" or nome in PRACA or nome in mais or nome.startswith("Nome") or (nome.startswith("Fachada") and {"Letra"})
    return sem


def poente(rumo=(0.985, 0.13, -0.10)):
    """Para que lado (Roblox) o sol acabou de baixar: o clarão do céu. Vale para a próxima cena montada."""
    tintas.SOL["rumo"] = rumo


def rua(olho, mira, campo, tamanho, lingua="pt", arco=None, sem=(), arq="d.json", sol=-0.56, **mais):
    """A praça olhando para o letreiro e a avenida, já com a luz do letreiro e o sol baixo por trás (sol: negativo = na esquerda da foto)."""
    poente()
    malhas.prepara(mapa.CHEIAS + ["Malote", "Quepe", "Viatura"])
    arco = {"sem": mapa.SO_NOME, **(arco or {})}
    m = mapa.monta(arq, olho, mira, campo, tamanho, x=(-60, 1100), z=(-230, 230), lingua=lingua, sem=limpa(*sem), arco=arco, **mais)
    if "ArcoBairro" in m:
        mapa.luz_do_letreiro(m, move=arco.get("move", (0, 0, 0)))
    molha(m.get("PisoPraca", []), laje=5.0)
    molha(m["chaos"])
    mapa.sol((0.80, 0.20, sol), 3.6, LARANJA, 4)
    return m


def tampa_fresta(m, a=(1.2, 8.57), b=(-5.4, 6.62), larg=0.6, y=0.293):
    """O piso da praça tem uma fresta entre dois gomos (no jogo quem tampa é o piso de peças, que está embaixo): uma tira da mesma pedra por baixo dela."""
    pedra = next((k.material for o in m.get("PisoPraca", []) for k in o.material_slots if k.material and "E9D6B4" in k.material.name), None)
    if pedra is None:
        return
    a, b = Vector((a[0], y, a[1])), Vector((b[0], y, b[1]))
    v = Vector((b.z - a.z, 0, a.x - b.x)).normalized() * (larg / 2)
    me = bpy.data.meshes.new("tira de piso")
    me.from_pydata([mapa.P(*k) for k in (a + v, b + v, b - v, a - v)], [], [(0, 1, 2, 3)])
    me.materials.append(pedra)
    o = bpy.data.objects.new("tira de piso", me)
    bpy.context.scene.collection.objects.link(o)
    if (me.polygons[0].normal.z) < 0:
        me.flip_normals()


# ---------------------------------------------------------------------------------------------------------------------
# colocar as coisas pelo que a câmera vê
# ---------------------------------------------------------------------------------------------------------------------

class Quadro:
    """A câmera da capa: leva um lugar da foto (0 a 1, de baixo para cima) e uma distância para o mapa."""

    def __init__(self, olho, mira, campo, tamanho):
        self.olho, self.mira, self.campo, self.tamanho = Vector(olho), Vector(mira), campo, tamanho
        f = (self.mira - self.olho).normalized()
        r = f.cross(Vector((0, 1, 0))).normalized()
        self.r, self.u, self.f = r, r.cross(f), f
        self.tv = math.tan(math.radians(campo / 2))
        self.th = self.tv * tamanho[0] / tamanho[1]

    def lugar(self, x, y, fundo):
        """O ponto do mapa que aparece em (x, y) a `fundo` studs da lente."""
        return self.olho + self.f * fundo + self.r * ((2 * x - 1) * self.th * fundo) + self.u * ((2 * y - 1) * self.tv * fundo)

    def chao(self, x, fundo, y=0.0):
        """O ponto do chão (altura y) que aparece na coluna x, a `fundo` studs (medidos no chão)."""
        g = Vector((self.f.x, 0, self.f.z)).normalized()
        p = self.olho + g * fundo + self.r * ((2 * x - 1) * self.th * fundo)
        return Vector((p.x, y, p.z))

    def encara(self, p, vira=0.0):
        """O giro (yaw) de quem está em p e olha para a lente; vira: quantos graus o corpo vira para a direita da foto."""
        d = self.olho - Vector(p)
        return math.degrees(math.atan2(-d.x, -d.z)) + vira

    def rumo(self, r, u, f):
        """Uma direção dita pela foto: direita, cima e para longe da lente."""
        return (self.r * r + self.u * u + self.f * f).normalized()

    def aponta(self, borrao=0.0, foco=None):
        mapa.camera(tuple(self.olho), tuple(self.mira), self.campo, foco=foco, borrao=borrao, altura=self.tamanho[1])


def onde(pose, pos, yaw, tomba=(0, 0), escala=1.0):
    """A matriz do boneco no mapa antes de ele existir (a mesma conta do Ator.poe): serve para mirar a mão."""
    return Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(yaw), 4, "Y") @ giro(tomba[0], 0, tomba[1]) @ Matrix.Scale(escala, 4) @ \
        Matrix.Translation((0, -bloco.pisa(pose), 0))


def maos(pose, pos, yaw, tomba=(0, 0), direita=None, esquerda=None, cot_d=(0, -1, 0.3), cot_e=(0, -1, 0.3), escala=1.0):
    """A pose com as mãos levadas até estes pontos do mapa."""
    w = onde(pose, pos, yaw, tomba, escala).inverted()
    for lado, alvo, cot in (("Right", direita, cot_d), ("Left", esquerda, cot_e)):
        if alvo is not None:
            pose = bloco.alcanca(pose, lado, w @ Vector(alvo), cot)
    return pose


def saco(a, q, k=1.5, pescoco=(0.7, -0.6, -0.2), lado="Right", vira=0.0, palma=(0, 0.06, 0), corda=True, **pano):
    """O saco pendurado na mão, já com o boneco no lugar. pescoco: para onde o gargalo aponta na foto (direita, cima, longe); o cifrão olha para a lente."""
    y = q.rumo(*pescoco)
    mao = a.ponto(lado + "Hand", palma)
    v = (q.olho - (mao - y * 0.75 * k)).normalized()
    n = (v - y * v.dot(y)).normalized()
    n = Matrix.Rotation(math.radians(vira), 4, y) @ n
    x = y.cross(-n)
    m = Matrix.Translation(mao) @ Matrix((x, y, -n)).transposed().to_4x4() @ Matrix.Translation((0, -0.30 * k, 0))
    return bloco.saco_cheio(a, a.mundo.inverted() @ m, k, corda, **pano)


def molha(objs, seco=0.50, molhado=0.10, escala=0.16, laje=0.0):
    """O chão depois da chuva: poças lisas que espelham o céu e a sirene, no meio do piso seco. Muda os materiais desses objetos. laje: o tamanho (studs)
    das pedras do piso, com a junta afundada e cada pedra num tom."""
    for m in {s.material for o in objs for s in o.material_slots if s.material}:
        t = m.node_tree
        for b in [n for n in t.nodes if n.type == "BSDF_PRINCIPLED"]:
            g = no(t, "NewGeometry").outputs["Position"]
            poca = faixa(t, tintas._ruido(t, escala, 4, 0.55, g), 0.44, 0.60)
            t.links.new(faixa(t, poca, 0.0, 1.0, seco, molhado), b.inputs["Roughness"])
            b.inputs["IOR"].default_value = 1.42
            if b.inputs["Base Color"].links:
                cor = b.inputs["Base Color"].links[0].from_socket
            else:
                cor = tuple(b.inputs["Base Color"].default_value)
            tom = faixa(t, poca, 0.0, 1.0, 0.86, 0.50)  # molhado escurece
            if laje:
                eixo = no(t, "SeparateXYZ", _0=g)
                fila = conta(t, "FLOOR", conta(t, "DIVIDE", eixo.outputs[0], laje))
                anda = soma(t, eixo.outputs[1], (conta(t, "FLOORED_MODULO", fila, 2.0), laje / 2))  # uma fila sim, outra não: a junta desencontra
                perto = conta(t, "MINIMUM", conta(t, "PINGPONG", eixo.outputs[0], laje / 2), conta(t, "PINGPONG", anda, laje / 2))
                junta = faixa(t, perto, 0.03, 0.085, 1.0, 0.0)
                pedra = no(t, "TexWhiteNoise", _0=no(t, "CombineXYZ", X=fila, Y=conta(t, "FLOOR", conta(t, "DIVIDE", anda, laje))).outputs[0]).outputs[0]
                tom = conta(t, "MULTIPLY", tom, conta(t, "MULTIPLY", soma(t, 0.90, (pedra, 0.20)), soma(t, 1.0, (junta, -0.55))))
                antes = b.inputs["Normal"].links[0].from_socket if b.inputs["Normal"].links else None
                t.links.new(tintas._relevo(t, soma(t, (junta, -1.0), (pedra, 0.12)), 0.5, 0.05, antes), b.inputs["Normal"])
            t.links.new(no(t, "VectorMath", "SCALE", _0=cor if not isinstance(cor, tuple) else cor[:3], Scale=tom).outputs[0], b.inputs["Base Color"])


def viatura(pos, yaw, luz=1.0, farol=1.0):
    """A viatura do jogo com o giroflex e os faróis acesos, e a luz deles caindo na rua."""
    acesas = {"Giroflex": (None, 7.0, 6.0), "Lamp": ((255, 236, 190), 5.0 * farol, 3.0 * farol)}
    o = mapa.modelo("Viatura", tuple(pos), yaw, 1.45, True, acesas=acesas)
    m = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(yaw), 4, "Y") @ Matrix.Scale(1.45, 4)
    for x, cor in ((-0.74, VERMELHO), (0.74, AZUL)):
        mapa.lampada(m @ Vector((x * 1.5, 4.75, -0.6)), 2600 * luz, cor, 0.35)
    return o


def luz_do_boneco(q, a, chave=260.0, contorno=2200.0, sirene=1.0, fundo=420.0, lado=1, chave_cor=(255, 224, 196), alvo=None, junto=()):
    """As luzes do boneco, que só ele recebe (junto: o que mais pega a chave e o contorno, como as notas; a sirene é só dele): a chave macia na frente (do
    lado do sol), o contorno quente do sol, o enchimento violeta de baixo e, do outro lado, a sirene (o vermelho por trás e o azul mais de frente).
    lado: 1 = a sirene na direita da foto."""
    p = Vector(alvo) if alvo is not None else a.ponto("Head", (0, -0.6, 0))
    todos, cima = [*a.objs, *junto], Vector((0, 1, 0))

    def poe(r, u, f, energia, cor, tam, so=todos):
        if energia:
            mapa.painel(tuple(p + q.r * (r * lado) + cima * u + q.f * f), tuple(p), energia, cor, tam, so=so)

    poe(-3.6, 2.8, -5.0, chave, chave_cor, 3.0)
    poe(-4.6, 3.2, 3.8, contorno, LARANJA, 1.4)
    poe(1.0, -2.6, -4.0, fundo * 0.4, VIOLETA, 4.0)
    poe(4.6, 1.0, 3.4, 2000 * sirene, VERMELHO, 1.5, a.objs)
    poe(5.6, -0.4, -0.8, 620 * sirene, AZUL, 1.5, a.objs)


# ---------------------------------------------------------------------------------------------------------------------
# o ícone
# ---------------------------------------------------------------------------------------------------------------------

def _mira(olho, sobe, vira=0.0):
    """O ponto para onde olha a câmera que sobe `sobe` graus e vira `vira` para a direita, a partir do +X."""
    a, b = math.radians(sobe), math.radians(vira)
    return (olho[0] + 10 * math.cos(a) * math.cos(b), olho[1] + 10 * math.sin(a), olho[2] + 10 * math.cos(a) * math.sin(b))


# correndo para a câmera, inclinado para a frente; os braços vêm das mãos
CORRE = {"Root": (-14, 0, 0), "Waist": (-2, -8, -4), "Neck": (12, 8, -2), "RightHip": (84, 0, 6), "RightKnee": (-48, 0, 0), "RightAnkle": (16, 0, 0),
         "LeftHip": (-42, 0, -6), "LeftKnee": (-52, 0, 0), "LeftAnkle": (-30, 0, 0)}


def icone(lingua="pt", lado=1024):
    """O ladrão de perto, rindo, o saco no ombro e a viatura chegando; o letreiro aceso em cima. O letreiro desce 5,6 studs para caber no quadrado."""
    olho = (-11.5, 3.9, 0.3)
    q = Quadro(olho, _mira(olho, 9), 52, (lado, lado))
    arco = {"sem": (*mapa.SO_NOME, "Plaquinha", "Pipa", "Tenis"), "move": (0, -5.6, 0)}
    rua(q.olho, q.mira, q.campo, (1024, 1024), lingua, arco, sem=("LetreiroPastelaria",), com_nuvens=False)
    mapa.nuvens(olho, quais=[2], sobe=-7)
    pos, yaw, tomba = (-6.25, -0.25, 0.45), 80, (0, 4)
    a = bloco.ladrao(maos(CORRE, pos, yaw, tomba, q.lugar(0.32, 0.34, 5.0), q.lugar(0.90, 0.17, 3.6), cot_e=(-0.4, -0.9, 0)), (0.25, 0), "malandro")
    a.poe(pos, yaw, tomba=tomba)
    saco(a, q, 1.3, (0.7, -0.5, -0.15))
    voa = bloco.notas([(q.lugar(0.915, 0.565, 7), (15, 60, 28), 0.9, 0.35, 1.0, 1), (q.lugar(0.10, 0.19, 4.2), (-20, 70, 40), 0.9, 0.35, 1.0, 3)])
    luz_do_boneco(q, a, 380, 3200, 1.3, junto=voa)
    viatura(q.chao(0.835, 17.5), -74)
    q.aponta()
    return q


# o policial correndo atrás, com a mão esticada para pegar
PEGA = {**bloco.corrida(2.2, 12, 0.9), "RightShoulder": (100, 0, 20), "RightElbow": (30, 0, 0), "LeftShoulder": (60, 0, -26), "LeftElbow": (66, 0, 0),
        "Neck": (10, 4, 0)}


def icone_sem(lado=1024):
    """O ícone sem o nome: mais de perto, e atrás dele o policial gritando no lugar do letreiro."""
    olho = (-11.2, 3.6, 0.0)
    q = Quadro(olho, _mira(olho, 6), 47, (lado, lado))
    rua(q.olho, q.mira, q.campo, (1024, 1024), sem=("ArcoBairro", "LetreiroPastelaria"), com_nuvens=False)
    mapa.nuvens(olho, quais=[2], sobe=2)
    pos, yaw, tomba = (-6.25, -0.2, 0.12), 82, (0, 4)
    a = bloco.ladrao(maos(CORRE, pos, yaw, tomba, q.lugar(0.28, 0.355, 5.1), q.lugar(0.90, 0.07, 3.45), cot_e=(-0.4, -0.9, 0)), (0.3, 0), "malandro")
    a.poe(pos, yaw, tomba=tomba)
    saco(a, q, 1.2, (0.72, -0.5, -0.1))
    voa = bloco.notas([(q.lugar(0.885, 0.86, 6), (15, 60, 28), 0.9, 0.35, 1.0, 1), (q.lugar(0.14, 0.285, 4.0), (-20, 70, 36), 0.9, 0.35, 1.0, 3)])
    luz_do_boneco(q, a, 340, 3200, 1.4, junto=voa)
    c = bloco.policia(PEGA, pele="C68C64", boca="grita")
    c.poe(tuple(q.chao(0.865, 10.2)), 78)
    luz_do_boneco(q, c, 300, 1800, 0.9)
    viatura(q.chao(0.70, 22), -84)
    viatura(q.chao(1.03, 19), -66)
    q.aponta()
    return q


# ---------------------------------------------------------------------------------------------------------------------
# a plaquinha do BETA, pendurada nas tábuas do letreiro (a mesma pintura da placa do bairro)
# ---------------------------------------------------------------------------------------------------------------------

def _chapa(nome, pts, prof, material, matriz, chanfro=0.08):
    """Um contorno com grossura para o +Z e a beirada da frente chanfrada."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in pts])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    cima = [v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, prof), verts=cima)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bordas = [a for a in bm.edges if all(v in cima for v in a.verts)]
    bmesh.ops.bevel(bm, geom=bordas, offset=chanfro, segments=3, profile=0.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    o = bpy.data.objects.new(nome, me)
    o.matrix_world = matriz
    bpy.context.scene.collection.objects.link(o)
    return o


def plaquinha(centro, alto=3.9, giro_=-3.0, corda=2.6, texto="BETA"):
    """centro: o meio da placa no mapa; ela olha para o -X, como o letreiro. corda: até onde sobem os dois cordões."""
    larg = alto * 2.5
    lado = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))).to_4x4()  # direita de quem lê = +Z do jogo, cima = Y, para fora = -X
    m = Matrix.Translation(mapa.P(*centro)) @ lado @ Matrix.Rotation(math.radians(giro_), 4, "Z")

    def bilhete(w, h, r):
        return [(cx + r * math.cos(math.radians(a0 - 90 * k / 6)), cy + r * math.sin(math.radians(a0 - 90 * k / 6)))
                for cx, cy, a0 in ((w / 2, h / 2, 270), (-w / 2, h / 2, 0), (-w / 2, -h / 2, 90), (w / 2, -h / 2, 180)) for k in range(7)]

    k = alto / 5.0
    vermelho, creme, azul = tintas.tinta("E23E3A", "fosco"), tintas.tinta("FFECC4", "fosco"), tintas.tinta("2C78D6", "fosco")
    _chapa("placa", bilhete(larg, alto, 1.0 * k), 0.5 * k, vermelho, m, 0.12 * k)
    _chapa("placa", bilhete(larg - 0.9 * k, alto - 0.9 * k, 1.0 * k), 0.12 * k, creme, m @ Matrix.Translation((0, 0, 0.5 * k)), 0.05 * k)
    fonte = os.path.join(mapa.ART, "blender", "fontes", "Shrikhand-Regular.ttf")
    e.texto("beta", texto, 4.5 * k, 0.03 * k, azul, m @ Matrix.Translation((0.22 * k, -0.24 * k, 0.65 * k)), 0.01, fonte=fonte)
    e.texto("beta", texto, 4.5 * k, 0.12 * k, vermelho, m @ Matrix.Translation((-0.05 * k, 0.05 * k, 0.78 * k)), 0.035 * k, fonte=fonte)
    pano = tintas.tinta("FFECC4", "pano")
    for x in (-larg * 0.36, larg * 0.36):
        e.tubo("cordao", [tuple(m @ Vector((x, alto / 2 - 0.35 * k, 0.55 * k))), tuple(m @ Vector((x * 1.01, alto / 2 + corda, 0.1)))], 0.11, pano)
        e.tubo("no", [tuple(m @ Vector((x - 0.12, alto / 2 - 0.42 * k, 0.66 * k))), tuple(m @ Vector((x + 0.12, alto / 2 - 0.42 * k, 0.66 * k)))], 0.17, pano)


# ---------------------------------------------------------------------------------------------------------------------
# as capas
# ---------------------------------------------------------------------------------------------------------------------

def tira(q, x, fundo, fase, pele, corpo=(1, 1, 1), boca="grita", bracos=None, vira=6, lado=-1, sirene=0.8, **luz):
    """Um policial correndo na direção da lente, no chão da coluna x a `fundo` studs."""
    pernas = {k: v for k, v in bloco.corrida(fase, 12, 0.95).items() if any(j in k for j in ("Hip", "Knee", "Ankle"))}
    c = bloco.policia({**PEGA, **pernas, **(bracos or {})}, pele=pele, boca=boca, nome=f"Policial{round(x * 100)}")
    p = tuple(q.chao(x, fundo))
    c.poe(p, q.encara(p, vira), corpo=corpo)
    luz_do_boneco(q, c, **{"chave": 260, "contorno": 1400, **luz}, sirene=sirene, lado=lado)
    return c


def fuga(lingua="pt", tam=(1920, 1080)):
    """A principal: a rua molhada do fim de tarde, o ladrão fugindo para a lente com o saco, e a polícia atrás, embaixo do letreiro aceso."""
    olho = (-8.0, 2.0, 2.0)
    q = Quadro(olho, _mira(olho, 10, 11.0), 54, tam)
    m = rua(q.olho, q.mira, q.campo, tam, lingua, {"sem": (*mapa.SO_NOME, "Plaquinha", "Tenis"), "move": (-6, -13.6, 0)}, sem=("LetreiroPastelaria",),
            sol=0.50)
    tampa_fresta(m)
    pose = {"Root": (-16, 0, 0), "Waist": (-4, 14, -4), "Neck": (12, -22, 2), "RightHip": (92, 0, 4), "RightKnee": (-58, 0, 0), "RightAnkle": (18, 0, 0),
            "LeftHip": (-38, 0, -6), "LeftKnee": (-46, 0, 0), "LeftAnkle": (-34, 0, 0)}
    pos = tuple(q.chao(0.772, 6.9))
    yaw, tomba = q.encara(pos, 16), (0, -5)
    pose = maos(pose, pos, yaw, tomba, q.lugar(0.645, 0.305, 5.6), q.lugar(0.860, 0.505, 6.5), cot_d=(0.6, -1.0, 0.2))
    a = bloco.ladrao(pose, olha=(-0.35, 0), boca="malandro")
    a.poe(pos, yaw, tomba=tomba)
    saco(a, q, 1.45, (-0.46, -0.84, -0.22), lado="Left", vira=-16, corda=False)
    voa = bloco.notas([(q.lugar(0.955, 0.36, 6.4), (10, 40, -30), 0.9, 0.35, 1.0, 1), (q.lugar(0.655, 0.17, 8.0), (-60, 30, 20), 0.9, 0.35, 1.0, 2),
                       (q.lugar(0.90, 0.21, 8.6), (-50, 80, 40), 0.8, 0.3, 1.0, 3), (q.lugar(0.975, 0.91, 7.0), (20, 50, 25), 0.9, 0.35, 1.0, 4),
                       (q.chao(0.505, 10, 0.75), (-52, 20, 12), 0.9, 0.35, 1.0, 5), (q.chao(0.33, 9.6, 0.85), (-58, -30, -8), 0.9, 0.35, 1.0, 6),
                       (q.chao(0.455, 14, 1.0), (-40, 60, 20), 0.9, 0.35, 1.0, 7)])  # as três últimas ainda estão caindo, no rastro dele
    luz_do_boneco(q, a, 380, 3200, 1.4, lado=-1, junto=voa)
    solto = {"LeftShoulder": (-30, 0, -12), "LeftElbow": (80, 0, 0)}
    tira(q, 0.150, 14, 0.6, "FFD6B4", (1.2, 0.98, 1.22), chave=170, bracos=solto)
    tira(q, 0.395, 17.5, 2.6, "8C5C3C", (0.86, 1.1, 0.9), bracos=solto)
    tira(q, 0.292, 24, 4.0, "EAB892", boca="serio", bracos={**solto, "RightShoulder": (60, 0, 12), "RightElbow": (80, 0, 0)})
    viatura(q.chao(0.04, 27), -98)
    viatura(q.chao(0.51, 33), -84)
    plaquinha((35.0, 10.2, 11.3))
    q.aponta(3.0, tuple(a.ponto("Head")))
    return q


def gema(funda="1C7AE0", clara="8FE4FF", brilho=0.42):
    """Pedra lapidada: cada faceta num tom (da funda à clara), lisa como espelho, com um resto de luz por dentro."""
    m, t = tintas._novo(f"gema {funda}")
    n = no(t, "NewGeometry").outputs["True Normal"]
    f = conta(t, "FRACT", conta(t, "ABSOLUTE", soma(t, (no(t, "VectorMath", "DOT_PRODUCT", _0=n, _1=(3.1, 1.7, 2.3)).outputs[1], 1.0), 7.3)))
    cor = mistura(t, faixa(t, f, 0.10, 0.90), e.lin(e.hexa(funda)), e.lin(e.hexa(clara)))
    b = no(t, "BsdfPrincipled", Base_Color=cor, Roughness=0.04, IOR=1.9, Coat_Weight=1.0, Coat_Roughness=0.01, Emission_Color=cor, Emission_Strength=brilho)
    tintas._fecha(t, b.outputs[0])
    return m


def bola(centro, raio, material, achata=1.0):
    """Uma bola lisa; achata: quanto sobra dela no fundo (o Z do mapa)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=28, radius=raio)
    me = bpy.data.meshes.new("bola")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(material)
    o = bpy.data.objects.new("bola", me)
    o.matrix_world = Matrix.Translation(mapa.P(*centro)) @ Matrix.Diagonal((1, achata, 1, 1))
    bpy.context.scene.collection.objects.link(o)
    return o


def diamante(m, k=1.0):
    """O diamante gigante da joalheria (o item lendário do jogo), com a lapidação completa. m: o lugar da ponta de baixo no mapa."""
    aneis = [(0.95, 2.47, 0.0), (1.42, 2.17, 0.5), (1.70, 1.85, 0.0), (1.70, 1.75, 0.0), (0.98, 0.90, 0.5)]
    vs = [(r * k * math.cos(math.radians(45 * (i + s))), y * k, r * k * math.sin(math.radians(45 * (i + s)))) for r, y, s in aneis for i in range(8)]
    vs.append((0, 0, 0))
    fs = [tuple(range(7, -1, -1))]
    for n, (a, b) in enumerate(zip(aneis, aneis[1:])):
        for i in range(8):
            p, p2, r, r2 = n * 8 + i, n * 8 + (i + 1) % 8, n * 8 + 8 + i, n * 8 + 8 + (i + 1) % 8
            if a[2] == b[2]:
                fs.append((p, p2, r2, r))
            elif a[2] < b[2]:
                fs += [(p, p2, r), (p2, r2, r)]
            else:
                fs += [(p, p2, r2), (p, r2, r)]
    fs += [(4 * 8 + i, 4 * 8 + (i + 1) % 8, 40) for i in range(8)]
    o = e.objeto("diamante", [mapa.C @ Vector(v) for v in vs], fs, gema(), mapa.C @ m @ mapa.CI, liso=False)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    bm.free()
    return [o]


def travas(a, lado="Right", cor="C8362E"):
    """As travas vermelhas da sola do tênis, para o pé que aparece por baixo (antes do poe)."""
    borracha = tintas.tinta(cor, "borracha")
    for k in range(6):
        v, t = bloco.coluna(0.35, 0.056, -0.205, -0.150, 0.05, 0.02, 0.02, 0.04)
        a.malha("trava", bloco.poe(v + (0, 0, -0.13 + 0.178 * (k - 2.5)), a.m[lado + "Foot"]), t, borracha, v)


def lente_acesa(claro=(255, 50, 30), escuro=(120, 2, 4)):
    """A lente do alarme: a lâmpada clareia o meio e a beirada fica no vermelho fundo, com o brilho do vidro por cima."""
    m, t = tintas._novo("lente do alarme")
    beira = no(t, "LayerWeight", Blend=0.35).outputs["Facing"]
    luz = no(t, "Emission", Color=mistura(t, beira, e.lin(claro), e.lin(escuro)), Strength=faixa(t, beira, 0.0, 1.0, 1.25, 0.6))
    vidro = no(t, "BsdfPrincipled", Base_Color=(0.04, 0.0, 0.0, 1), Roughness=0.08)
    tintas._fecha(t, no(t, "AddShader", _0=luz.outputs[0], _1=vidro.outputs[0]).outputs[0])
    return m


def na_parede(q, x, y):
    """O que a lente vê no ponto (x, y) da foto: o lugar e para onde a face olha, no mapa."""
    bpy.context.view_layer.update()
    a = mapa.P(*q.olho)
    ok, p, n, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), a, (mapa.P(*q.lugar(x, y, 10.0)) - a).normalized())
    return mapa.CI @ p, (mapa.CI @ n).normalized()


def doura(metal=0.40, menos=()):
    """Os dourados dos modelos menos espelhados: onde o que está atrás da câmera é escuro, o ouro viraria ferrugem. menos: os modelos que ficam como estão."""
    feitos = {}
    for o in bpy.data.objects:
        if o.name.startswith(menos or "\n"):
            continue
        for casa_ in o.material_slots:
            m = casa_.material
            if not m or not m.name.startswith("metal "):
                continue
            r, g, b = e.hexa(m.name.split()[1][:6])
            if r > 150 and r > 1.5 * b and g > 1.1 * b:
                if m.name not in feitos:
                    feitos[m.name] = m.copy()
                    for n in feitos[m.name].node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED":
                            n.inputs["Metallic"].default_value = metal
                casa_.material = feitos[m.name]


def apaga_tinta(nome, *tintas_):
    """Tira do modelo as faces pintadas com estas tintas (os brilhinhos em estrela das vitrines)."""
    for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.split(".")[0] == nome]:
        fora = {i for i, k in enumerate(o.material_slots) if k.material and any(t in k.material.name for t in tintas_)}
        if not fora:
            continue
        o.data = o.data.copy()
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in fora], context="FACES")
        bm.to_mesh(o.data)
        bm.free()


def salto(lingua="pt", tam=(1920, 1080)):
    """O assalto: ele pula para fora da joalheria com o diamante gigante na mão e o saco nas costas, a porta escancarada jogando luz dourada no asfalto molhado
    e o alarme vermelho. O nome fica em pé em cima da marquise, no lugar do letreiro da loja."""
    poente((0.55, 0.13, 0.83))
    olho = (1203.0, 2.3, -8.0)
    q = Quadro(olho, _mira(olho, 13.0, 87), 56, tam)
    malhas.prepara(mapa.CHEIAS + ["Malote", "FachadaJoalheria", "PosteNobre", "Caixa"])
    limpo = limpa("LetreiroJoalheria", "PortaLojaFolha", "PlacaCartao", "Semaforo", "LixeiraEsconde", "Banco", "RuaSeta", "VaralLuz", "RuaFaixa", "RuaLombada",
                  "RuaBueiro", "PlacaRua")

    def some(x, y, z, nome):  # a faixa amarela do meio da rua cortaria o pé da foto; o caixa de blocos dá lugar ao modelo, como o jogo faz
        return limpo(x, y, z, nome) or (abs(z) < 2 and y < 0.4 and nome not in ("RuaMeioFioNobre",)) or (abs(x - 1195) < 1 and abs(z - 63) < 0.5)

    m = mapa.monta("d.json", q.olho, q.mira, q.campo, tam, x=(1090, 1300), z=(-60, 140), lingua=lingua, sem=some, com_nuvens=False)
    mapa.nuvens(olho, quais=[2, 3, 5, 6])
    molha(m["chaos"], seco=0.60, molhado=0.22)
    apaga_tinta("DentroJoalheria", "plastico FAFAFA")
    for x, yaw in ((1187.3, 98), (1202.7, 82)):  # a porta escancarada para fora
        mapa.modelo("PortaLojaFolha", (x, 0.2, 35.6), yaw)
    mapa.modelo("Caixa", (1195, 8.7, 63.1), 0, 2.0, moves=[{"label": "Gaveta", "offset": (0, 0, -0.8)}])  # a gaveta aberta
    mapa.letras(lingua, (1194.0, 17.3, 29.6), -90, 0.68)
    mapa.sol((0.72, 0.20, 0.55), 3.0, LARANJA, 4)
    # a luz de dentro sai pela porta e as lâmpadas do chão lavam as colunas; o alarme gira só do lado direito da foto
    mapa.painel((1195, 7.5, 40), (1195, 1.0, 14), 17000, (255, 200, 120), 14, 11)
    for x in (1171, 1213, 1229):
        mapa.painel((x, 1.2, 26.5), (x, 16, 35), 1500, (255, 186, 104), 3)
    parede, face = na_parede(q, 0.622, 0.546)  # o alarme em cima da porta
    ferro = tintas.tinta("2C2E3C", "ferro")
    e.tubo("base do alarme", [mapa.P(*(parede + face * k)) for k in (-0.10, 0.34)], 1.62, ferro, frente=(0, 0, 1), pontas=(0.06, 0.06), exp=2.0)
    bola(parede + face * 0.34, 1.16, lente_acesa(), 0.62)
    mapa.painel(tuple(parede + face * 5 + Vector((0, -2.5, 0))), tuple(parede), 200, VERMELHO, 2.0)
    pose = {"Root": (-12, 0, 0), "Waist": (-8, 10, -5), "Neck": (14, -12, 4), "RightHip": (88, 0, 12), "RightKnee": (-26, 0, 0), "RightAnkle": (16, 0, 0),
            "LeftHip": (-12, 0, -12), "LeftKnee": (-62, 0, 0), "LeftAnkle": (-30, 0, 0)}
    pos = q.chao(0.272, 7.9, 1.25)
    yaw, tomba = q.encara(pos, 8), (0, -9)
    pose = maos(pose, tuple(pos), yaw, tomba, q.lugar(0.096, 0.605, 7.3), q.lugar(0.392, 0.500, 8.3), cot_d=(0.4, -1.0, -0.2))
    a = bloco.ladrao(pose, olha=(0.1, 0), boca="riso")
    travas(a)
    a.poe(tuple(pos), yaw, tomba=tomba)
    saco(a, q, 1.45, (-0.66, -0.66, -0.25), lado="Left", vira=-14, corda=False)
    mao = a.ponto("RightHand", (0, 0.02, 0))
    joia = diamante(Matrix.Translation(mao + Vector((0, 0.36, 0))) @ Matrix.Rotation(math.radians(q.encara(mao, 12)), 4, "Y") @ giro(-24, 0, 7), 0.56)
    voa = bloco.notas([(q.lugar(0.582, 0.245, 10), (25, 200, 30), 0.9, 0.35, 1.0, 1), (q.lugar(0.70, 0.17, 8.0), (-30, 150, 10), 0.9, 0.35, 1.0, 2),
                       (q.lugar(0.50, 0.17, 10), (-55, 170, -20), 0.9, 0.35, 1.0, 3), (q.lugar(0.93, 0.27, 7.5), (15, 215, -28), 0.9, 0.35, 1.0, 4),
                       (q.lugar(0.80, 0.36, 14), (-20, 190, 40), 0.9, 0.35, 1.0, 6), (q.lugar(0.345, 0.86, 9.5), (-24, 196, 20), 0.8, 0.30, 1.0, 2),
                       (q.lugar(0.86, 0.055, 4.6), (-38, 200, 16), 0.8, 0.35, 1.0, 8)])
    # o sol na esquerda e, do lado da loja, o dourado da porta com um resto do vermelho do alarme
    luz_do_boneco(q, a, 420, 3000, 0, junto=voa)
    p = a.ponto("Head", (0, -0.6, 0))
    for r, u, f, energia, cor, tam_ in ((4.6, 0.6, 3.6, 2300, (255, 168, 78), 1.6), (5.4, 1.8, 0.8, 520, (255, 120, 84), 1.8)):
        mapa.painel(tuple(p + q.r * r + Vector((0, u, 0)) + q.f * f), tuple(p), energia, cor, tam_, so=a.objs)
    j = mao + Vector((0, 1.0, 0))
    mapa.painel(tuple(j - q.r * 2.6 + Vector((0, 2.4, 0)) - q.f * 3.4), tuple(j), 300, (255, 236, 220), 2.4, so=joia)
    mapa.painel(tuple(j - q.r * 2.2 + Vector((0, 1.0, 0)) + q.f * 3.0), tuple(j), 620, (255, 150, 170), 2.0, so=joia)
    doura(0.40, menos=("Fachada", "Poste"))
    q.aponta(3.0, tuple(a.ponto("Head")))
    return q


def vidraca(claro=(255, 214, 140), fundo=(255, 142, 58), forca=1.15):
    """Janela acesa de noite: a luz de dentro com a cortina marcando, e o vidro que espelha o céu por cima."""
    m, t = tintas._novo("vidraca acesa")
    p = no(t, "TexCoord").outputs["Object"]
    pano = no(t, "TexWave", Scale=1.1, Distortion=2.0, Detail=1.0, Vector=p).outputs[1]
    f = soma(t, (tintas._ruido(t, 0.28, 2, 0.5, p), 1.0), (pano, 0.22), -0.06)
    f = faixa(t, f, 0.30, 0.78)
    luz = no(t, "Emission", Color=mistura(t, f, e.lin(fundo), e.lin(claro)), Strength=faixa(t, f, 0.0, 1.0, 0.62 * forca, 1.25 * forca))
    vidro = no(t, "BsdfPrincipled", Base_Color=(0.01, 0.01, 0.012, 1), Roughness=0.06)
    tintas._fecha(t, no(t, "AddShader", _0=luz.outputs[0], _1=vidro.outputs[0]).outputs[0])
    return m


def casa(lingua="pt", tam=(1920, 1080)):
    """Melhore a sua casa: ele em cima do monte de dinheiro, no quintal da mansão dele, com o nome aceso no telhado e o canhão da máquina de dinheiro
    cuspindo nota."""
    poente((-0.97, 0.13, 0.30))
    olho = (-134.0, 2.0, 8.0)
    q = Quadro(olho, _mira(olho, 16, 180), 60, tam)
    malhas.prepara(mapa.CHEIAS + ["Malote", "Casa4", "Porta", "Maquina7", "Esteira9"])
    some = limpa("Casa4", "Porta", "TravaBlindado", "TravaAco", "TravaFerro", "CaixaCorreio", "Estante", "Portao3", "PalcoEsteira", "FonteNobre")
    m = mapa.monta("d.json", q.olho, q.mira, q.campo, tam, x=(-330, -100), z=(-150, 150), lingua=lingua, sem=some, com_lua=False)
    molha(m["chaos"], seco=0.6, molhado=0.2)
    mapa.modelo("Casa4", (-162, 0.1, 0), 90, 1, True, jeitos={"Vidro": vidraca()})
    mapa.modelo("Porta", (-162.4, 3.5, 0), 90, 1, True)
    mapa.letras(lingua, (-163.2, 17.0, 0.0), 180, 0.55)
    # o trilho de ferro que segura as letras no telhado
    e.tubo("trilho", [mapa.P(-161.95, 17.02, z) for z in (-13.4, 13.4)], 0.27, tintas.tinta("2C2E3C", "ferro"), pontas=(0.1, 0.1))
    mapa.sol((-0.90, 0.24, 0.42), 3.2, LARANJA, 4)
    # a esteira do cofre de um lado e, do outro, o canhão da máquina de dinheiro
    est = q.chao(0.060, 14.5, 0.1)
    mapa.modelo("Esteira9", tuple(est), 14, 0.50, True)
    mapa.painel((est.x + 6, 9.5, est.z + 1.5), (est.x - 3, 4.2, est.z), 1500, (255, 206, 140), 2.5)
    maq, vira, k = q.chao(0.90, 17.5, 0.1), -58, 0.52
    mapa.painel((maq.x + 8, 10.0, maq.z + 1.0), (maq.x, 3.0, maq.z), 1500, (255, 200, 136), 3)
    mapa.modelo("Maquina7", tuple(maq), vira, k, True)
    boca = maq + Matrix.Rotation(math.radians(vira), 3, "Y") @ Vector((4.6, 8.9, 0)) * k
    # o monte e ele em cima
    pe = q.chao(0.268, 7.7)
    alto = grana.monte(tuple(pe), 4.4, 2.2, so_altura=True)
    pos = Vector((pe.x, alto(pe.x, pe.z), pe.z))
    yaw, tomba = q.encara(pos, 10), (3, 0)
    pose = {"Waist": (5, 8, 0), "Neck": (-2, -10, 5), "RightHip": (58, 0, 14), "RightKnee": (-66, 0, 0), "RightAnkle": (8, 0, 0),
            "LeftHip": (-4, 0, -9), "LeftKnee": (-3, 0, 0), "LeftAnkle": (4, 0, 9)}
    w = onde(pose, tuple(pos), yaw, tomba)
    pose = maos(pose, tuple(pos), yaw, tomba, q.lugar(0.112, 0.80, 6.6), w @ Vector((-0.98, -0.20, -0.34)), cot_d=(1, -0.6, 0.2), cot_e=(-1.0, 0.1, 0.5))
    a = bloco.ladrao(pose, olha=(0.2, 0), boca="riso")
    a.poe(tuple(pos), yaw, tomba=tomba)
    leque = grana.leque(a.ponto("RightHand", (0, 0.12, 0)), q.r, q.u, 6, 84, 98, longe=0.64)
    # o pé levantado pisa numa pilha de maços
    sola, chao_ = a.ponto("RightFoot", (0, -0.178, -0.13)), a.ponto("LeftFoot", (0, -0.178, -0.13))
    grana.pilha((sola.x, alto(sola.x, sola.z) - 0.35, sola.z), sola.y, yaw)
    grana.monte(tuple(pe), 4.4, 2.2, livre=[(sola.x, sola.z, 1.15), (chao_.x, chao_.z, 0.85)])
    # as notas do canhão, em arco até o monte
    rng, fim = np.random.default_rng(5), Vector((pe.x, alto(pe.x, pe.z) + 0.6, pe.z)) + q.r * 2.6
    voa = []
    for i in range(12):
        t = (i + 0.6) / 12.4
        p = boca.lerp(fim, t) + Vector((0, 10.0 * t * (1 - t), 0)) + Vector(rng.normal(0, 0.28, 3))
        voa.append((p, tuple(rng.uniform((-60, -60, -40), (10, 60, 40))), 0.9, 0.35, 1.0, 60 + i))
    voa = bloco.notas(voa)
    luz_do_boneco(q, a, 420, 3000, 0, lado=1)
    mao = a.ponto("RightHand", (0, 0.5, 0))
    mapa.painel(tuple(mao - q.f * 4.4 + Vector((0, 2.2, 0)) - q.r * 1.0), tuple(mao), 190, (255, 226, 190), 2.2, so=leque)
    doura()
    # a luz do monte e a das notas no ar: quente, da frente, sem pegar nele
    topo = Vector((pe.x, 1.4, pe.z))
    ali = tuple(topo - q.r * 3.2 + Vector((0, 6.0, 0)) - q.f * 4.5)
    mapa.painel(ali, tuple(topo), 900, (255, 214, 160), 3, menos=[*a.objs, *leque])
    mapa.painel(ali, tuple(topo), 700, (255, 226, 176), 3, so=[o for o in bpy.data.objects if o.name.split(".")[0] in ("monte", "moeda")])  # o ouro brilha mais
    meio = boca.lerp(fim, 0.5) + Vector((0, 2.5, 0))
    mapa.painel(tuple(meio - q.f * 7 + Vector((0, 3, 0))), tuple(meio), 900, (255, 226, 180), 3, so=voa)
    q.aponta(2.5, tuple(a.ponto("Head")))
    return q


def natal(lingua="pt", tam=(1920, 1080)):
    """O Natal: a praça com neve, a árvore acesa, e o ladrão de gorro vermelho saindo de fininho com o saco de presentes, na frente do letreiro."""
    olho = (-31.0, 2.2, 30.0)
    q = Quadro(olho, _mira(olho, 15.5, -20), 56, tam)
    poente((0.93, 0.13, -0.35))
    malhas.prepara(mapa.CHEIAS + ["Malote", "ArvoreNatal", "VaralNatal"])
    fora = (-17, -10.5, 29.5)
    limpo = limpa("LadraoNoel", "BonecoNeve", "LetreiroPastelaria", "VaralNatal", "BengalaDoce", "BaraoToucinho")

    def some(x, y, z, nome):
        return limpo(x, y, z, nome) or (nome == "PosteJardim" and math.hypot(x - olho[0], z - olho[2]) < 12)

    arq = "n_en.json" if lingua == "en" else "n.json"
    m = mapa.monta(arq, q.olho, q.mira, q.campo, tam, x=(-60, 1100), z=(-230, 230), lingua=lingua, sem=some, arco={"sem": mapa.SO_NOME, "move": fora})
    mapa.luz_do_letreiro(m, move=fora)
    mapa.sol((0.80, 0.20, -0.50), 3.0, LARANJA, 4)
    pos = q.chao(0.208, 9.4, 0.42)
    anda = (q.olho - pos).normalized()
    lado = Vector((-anda.z, 0, anda.x)).normalized()
    passos = []
    for k in range(1, 12):  # as pisadas dele, vindo da árvore
        p = pos - Vector((anda.x, 0, anda.z)).normalized() * (1.5 * k) + lado * (0.52 if k % 2 else -0.52) + lado * (0.03 * k * k)
        passos.append((p.x, p.z, q.encara(p) + 180))
    grana.nevada((-6, 0.26, 12), 74, 0.17, 0.30, [(pos.x, pos.z, q.encara(pos)), *passos], [(0, 0, 12, 0.9)])
    pose = {"Root": (-8, 0, 2), "Waist": (-8, 6, 3), "Neck": (10, -8, -3), "RightHip": (52, 0, 6), "RightKnee": (-44, 0, 0), "RightAnkle": (-4, 0, 0),
            "LeftHip": (-24, 0, -5), "LeftKnee": (-34, 0, 0), "LeftAnkle": (-22, 0, 0)}
    yaw, tomba = q.encara(pos, 10), (0, -3)
    pose = {**pose, "RightShoulder": (46, 0, 44), "RightElbow": (116, 0, 0)}  # o presente equilibrado na mão, do lado da cabeça
    pose = maos(pose, tuple(pos), yaw, tomba, None, q.lugar(0.322, 0.432, 8.7), cot_e=(-0.4, -1.0, 0.1))
    a = bloco.ladrao(pose, olha=(0.3, 0), boca="malandro", gorro="natal")
    a.poe(tuple(pos), yaw, tomba=tomba)
    saco(a, q, 1.75, (-0.56, -0.78, -0.24), lado="Left", vira=-14, corda=False, pano=("B3202C", "7A1420"), cifrao="FFC83D")
    mao = a.ponto("RightHand", (0, 0.10, 0)) + Vector((0, 0.44, 0))
    caixas = grana.presente(Matrix.Translation(mao) @ Matrix.Rotation(math.radians(q.encara(mao, 28)), 4, "Y") @ giro(0, 0, 6), 1.16, 0.98, 1.16)
    for x, fundo, k, cor, fita, y in ((0.47, 12.5, 1.5, "2BA24C", "FFF4E4", 20), (0.56, 17.0, 1.7, "8A5BE0", "FFC83D", -30),
                                      (0.40, 19.0, 1.9, "E8303E", "FFF4E4", 45)):
        p = q.chao(x, fundo, 0.44)
        caixas += grana.presente(Matrix.Translation(p) @ Matrix.Rotation(math.radians(y), 4, "Y") @ giro(6, 0, -5), k, k * 0.85, k, cor, fita)
    grana.flocos(q, 420, livre=(0.44, 0.42, 0.99, 0.84))
    luz_do_boneco(q, a, 400, 2600, 0, lado=-1, junto=caixas[:12])
    for o in bpy.data.objects:  # o poste não vira uma bola branca espelhada na letra
        if o.type == "LIGHT" and o.data.type == "POINT":
            o.visible_glossy = False
    q.aponta(3.0, tuple(a.ponto("Head")))
    return q


# ---------------------------------------------------------------------------------------------------------------------
# as fotos da tela de carregamento (art/capa/entrada.py corta as letras do par apagado e aceso)
# ---------------------------------------------------------------------------------------------------------------------

def _recorte(tris, tam):
    """O desenho destes triângulos na foto (0 a 1, com a beirada macia)."""
    im = Image.new("L", (tam[0] * 2, tam[1] * 2), 0)
    d = ImageDraw.Draw(im)
    for t in tris:
        d.polygon([(float(x) * 2, float(y) * 2) for x, y in t], fill=255)
    return im.resize(tam, Image.BOX)


def _perto(im, cheio=14, some=14):
    """1 em cima das letras e na luz colada nelas, sumindo até zero de verdade a uns 56 px."""
    im = im.filter(ImageFilter.MaxFilter(2 * cheio + 1))
    for _ in range(3):
        im = im.filter(ImageFilter.BoxBlur(some))
    return np.clip(np.asarray(im, np.float32) / 255 * 1.25, 0, 1)[..., None]


def entrada(lingua="pt", tempo="normal", tam=(2048, 876), amostras=96, pasta=NOVAS):
    """O par de fotos do letreiro inteiro, da câmera em que a abertura do jogo começa: o nome apagado (vidro escuro) e aceso. Fora das letras e da luz colada
    nelas as duas são a mesma foto, pixel a pixel."""
    entrada_luz(lingua, tempo, tam, amostras)
    entrada_revela(lingua, tempo, pasta)


def entrada_luz(lingua, tempo, tam, amostras):
    """A parte demorada: grava a luz crua do par e o recorte das letras e da chapa delas em CAPA_TMP/cruas."""
    malhas.prepara(mapa.CHEIAS)
    arq = ("n" if tempo == "neve" else "d") + ("_en" if lingua == "en" else "") + ".json"
    m = mapa.monta(arq, tamanho=tam, lingua=lingua, letreiro="apagado", x=(-10, 1100), z=(-230, 230), **mapa.PROVA)
    mapa.luz_do_letreiro(m, forca=0)
    mapa.sol((0.80, 0.20, -0.56), 3.6, LARANJA, 4)
    mapa.camera(**mapa.PROVA)
    a = revela.render(tam, amostras)[..., :3]
    revela.guarda(a, f"entrada_{lingua}_apagado_{tempo}")
    letra = _recorte(mapa.letras_na_foto(tam), tam)
    letra.save(os.path.join(revela.CRUAS, f"entrada_{lingua}_{tempo}_letra.png"))
    _recorte(mapa.letras_na_foto(tam, True), tam).save(os.path.join(revela.CRUAS, f"entrada_{lingua}_{tempo}_chapa.png"))
    ys, xs = np.where(_perto(letra)[..., 0] > 0)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    mapa.acende("aceso")
    mapa.luz_do_letreiro(m, pes=0)
    b = revela.render(tam, amostras, recorte=(x0 / tam[0], 1 - y1 / tam[1], x1 / tam[0], 1 - y0 / tam[1]))[..., :3]
    a[y0:y0 + b.shape[0], x0:x0 + b.shape[1]] = b
    revela.guarda(a, f"entrada_{lingua}_aceso_{tempo}")


def entrada_revela(lingua, tempo, pasta=NOVAS, halo=0.8, pesos=(0, 0, 0.12, 0.36, 0.52)):
    """Da luz crua para os dois PNG. halo: o clarão quente em volta das letras acesas (a chapa azul delas quase não pega, para a letra não perder o corte)."""
    def crua(nome):
        return np.load(os.path.join(revela.CRUAS, nome + ".npy")).astype(np.float32)

    letra, chapa = (Image.open(os.path.join(revela.CRUAS, f"entrada_{lingua}_{tempo}_{x}.png")) for x in ("letra", "chapa"))
    perto, letra, chapa = _perto(letra), *(np.asarray(x, np.float32)[..., None] / 255 for x in (letra, chapa))
    apagado, b = revela.revela(crua(f"entrada_{lingua}_apagado_{tempo}")), crua(f"entrada_{lingua}_aceso_{tempo}")
    luz = revela.clarao(np.minimum(b, 1.6) * letra, 0.0, 1e-4, pesos) * np.array((1.0, 0.74, 0.46), np.float32)
    p, q = np.asarray(apagado, np.float32), np.asarray(revela.revela(b + luz * halo * (1 - 0.8 * np.maximum(letra, chapa))), np.float32)
    aceso = Image.fromarray((p + (q - p) * perto + 0.5).astype(np.uint8))
    for nome, im in (("apagado", apagado), ("aceso", aceso)):
        im.save(os.path.join(pasta, f"entrada_{lingua}_{nome}_{tempo}.png"), optimize=True)
    muda = np.argwhere((np.asarray(aceso) != np.asarray(apagado)).any(axis=2))
    print("entrada", lingua, tempo, "pronta; muda só em (y, x)", muda.min(axis=0), "a", muda.max(axis=0), flush=True)


# ---------------------------------------------------------------------------------------------------------------------
# fotografar
# ---------------------------------------------------------------------------------------------------------------------

# a cena, o tamanho da foto, o tamanho do arquivo e o pedaço que muda de uma língua para a outra (x0, y0, x1, y1; None = a foto inteira)
CENAS = {"icone": (icone, (1024, 1024), (512, 512), None), "capa_fuga": (fuga, (1920, 1080), None, (0.0, 0.42, 0.68, 1.0)),
         "capa_salto": (salto, (1920, 1080), None, (0.40, 0.58, 0.92, 1.0)), "capa_casa": (casa, (1920, 1080), None, (0.38, 0.62, 0.88, 1.0)),
         "capa_natal": (natal, (1920, 1080), None, (0.44, 0.42, 1.0, 0.95))}


def fotografa(nome, linguas=("pt", "en"), amostras=96, estudo=False):
    """A foto pronta em novas/<nome>_<língua>.png. A segunda língua só refaz o pedaço do letreiro, em cima da luz crua da primeira."""
    cena, tam, sai, pedaco = CENAS[nome]
    pasta, base = (mapa.TMP if estudo else NOVAS), None
    if estudo:
        tam, amostras = tuple(k // 2 for k in tam), 14
    for lingua in linguas:
        cena(lingua)
        if base is None or pedaco is None:
            a = revela.render(tam, amostras)[..., :3]
        else:
            a = revela.cose(base, revela.render(tam, amostras, recorte=pedaco)[..., :3], pedaco, 24 if tam[0] > 1000 else 12)
        base = a
        revela.guarda(a, f"{nome}_{lingua}")
        revela.revela(a, os.path.join(pasta, f"{nome}_{lingua}.png"), tamanho=sai)
        print(nome, lingua, "pronta", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    todas = ("icone", "fuga", "entrada", "salto", "casa", "natal")
    quais, linguas = [a_ for a_ in args if a_ in todas] or todas, [a_ for a_ in args if a_ in ("pt", "en")] or ("pt", "en")
    for q_ in quais:
        if q_ == "entrada":
            for l_, t_ in ((l_, t_) for l_ in linguas for t_ in ("normal", "neve")):
                entrada(l_, t_, amostras=14 if "--estudo" in args else 96, pasta=mapa.TMP if "--estudo" in args else NOVAS)
        else:
            fotografa("icone" if q_ == "icone" else "capa_" + q_, linguas, estudo="--estudo" in args)
    if "icone" in quais:
        icone_sem()
        a_ = revela.render(*((512, 512), 14) if "--estudo" in args else ((1024, 1024), 96))[..., :3]
        revela.guarda(a_, "icone_sem")
        revela.revela(a_, os.path.join(mapa.TMP if "--estudo" in args else NOVAS, "icone_sem.png"), tamanho=(512, 512))
