"""
O dinheiro e os presentes das capas: a moeda, o maço, o monte onde o ladrão sobe, o leque na mão, o diamante e a caixa de presente. Tudo nas coordenadas do
Roblox (Y para cima). As notas soltas são as do bloco.py.
"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import bloco
import estudio as e
import mapa
import tintas
from bloco import giro
from tintas import conta, faixa, mistura, no, soma

FONTE = os.path.join(mapa.ART, "blender", "fontes", "LilitaOne-Regular.ttf")


def _poe(nome, me, m):
    o = bpy.data.objects.new(nome, me)
    o.matrix_world = mapa.C @ m @ mapa.CI
    bpy.context.scene.collection.objects.link(o)
    return o


def _junta(nome, pedacos):
    """Uma malha só de vários (pontos no Roblox, faces, material, liso, uv por canto ou None)."""
    me = bpy.data.meshes.new(nome)
    vs, fs, mats, qual, liso, uvs = [], [], [], [], [], []
    for v, f, mat, macio, uv in pedacos:
        n = len(vs)
        vs += [tuple(mapa.C @ Vector(p)) for p in v]
        if mat not in mats:
            mats.append(mat)
        for k, face in enumerate(f):
            fs.append(tuple(int(i) + n for i in face))
            qual.append(mats.index(mat))
            liso.append(macio)
            uvs += list(uv[k]) if uv else [(0, 0)] * len(face)
    me.from_pydata(vs, [], fs)
    for mat in mats:
        me.materials.append(mat)
    me.polygons.foreach_set("material_index", qual)
    me.polygons.foreach_set("use_smooth", liso)
    me.uv_layers.new().data.foreach_set("uv", [c for p in uvs for c in p])
    me.update()
    return me


def _caixa(w, h, d, m=None):
    """As 8 pontas e as 6 faces de uma caixa com o meio na origem (a de cima é a primeira, a de baixo a segunda)."""
    v = [Vector((x * w / 2, y * h / 2, z * d / 2)) for y in (-1, 1) for z in (-1, 1) for x in (-1, 1)]
    f = [(6, 7, 5, 4), (0, 1, 3, 2), (2, 3, 7, 6), (1, 0, 4, 5), (0, 2, 6, 4), (3, 1, 5, 7)]
    return [m @ p for p in v] if m else v, f


# ---------------------------------------------------------------------------------------------------------------------
# moeda, maço e monte
# ---------------------------------------------------------------------------------------------------------------------

def moeda(raio=0.30):
    """A malha da moeda de ouro: a beirada alta e o cifrão gordo em relevo dos dois lados, deitada (a face para o Y)."""
    ouro, h = tintas.tinta("FFC43A", "metal"), raio * 0.15
    perfil = [(0.0, -h * 0.62), (raio * 0.76, -h * 0.62), (raio * 0.81, -h), (raio * 0.94, -h), (raio, -h * 0.66), (raio, h * 0.66), (raio * 0.94, h),
              (raio * 0.81, h), (raio * 0.76, h * 0.62), (0.0, h * 0.62)]
    v, t = bloco.revolve(perfil, 40)
    c = e.texto("cifrao", "$", raio * 1.42, h * 0.30, ouro, chanfro=h * 0.16, fonte=FONTE)
    letra = bpy.data.meshes.new_from_object(c.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(c)
    pedacos = [(v, t, ouro, True, None)]
    for lado in (1, -1):
        # o texto nasce no plano XY do Blender: deitado, ele olha para o Y do jogo
        pv = [(p.co.x * lado, lado * (h * 0.62 + p.co.z), -p.co.y) for p in letra.vertices]
        pf = [tuple(f.vertices) if lado == 1 else tuple(f.vertices)[::-1] for f in letra.polygons]
        pedacos.append((pv, pf, ouro, False, None))
    me = _junta("moeda", pedacos)
    me.shade_auto_smooth if hasattr(me, "shade_auto_smooth") else None
    return me


def _borda_do_maco():
    """O lado do maço: as folhas empilhadas, claras, com o risco verde de cada uma."""
    k = ("borda do maço",)
    if k in tintas._TINTAS:
        return tintas._TINTAS[k]
    m, t = tintas._novo("borda do maço")
    y = no(t, "SeparateXYZ", _0=no(t, "TexCoord").outputs["Object"]).outputs[2]
    folha = conta(t, "FRACT", conta(t, "MULTIPLY", soma(t, y, (tintas._ruido(t, 3.0, 2), 0.012)), 46.0))
    risco = faixa(t, conta(t, "ABSOLUTE", conta(t, "SUBTRACT", folha, 0.5)), 0.12, 0.42)
    cor = mistura(t, risco, e.lin(e.hexa("CFE8BC")), e.lin(e.hexa("5FA85A")))
    b = no(t, "BsdfPrincipled", Base_Color=cor, Roughness=0.8)
    t.links.new(tintas._relevo(t, risco, 0.4, 0.012), b.inputs["Normal"])
    tintas._fecha(t, b.outputs[0])
    tintas._TINTAS[k] = m
    return m


def maco(semente=0, altura=0.30):
    """A malha do maço de notas com a cinta de papel: três bolos um pouco fora do lugar, a nota impressa em cima."""
    rng = np.random.default_rng(semente)
    w, d = bloco.NOTA
    papel, borda, cinta = bloco._papel(), _borda_do_maco(), tintas.tinta("FFF0C0", "fosco")
    pedacos, n = [], 3
    for i in range(n):
        m = Matrix.Translation((rng.uniform(-.02, .02), altura * (i + 0.5) / n, rng.uniform(-.015, .015))) @ giro(0, rng.uniform(-1.6, 1.6), 0)
        v, f = _caixa(w, altura / n * 0.97, d, m)
        pedacos.append((v, f[:1], papel, False, [[(0, 0), (1, 0), (1, 1), (0, 1)]]))
        pedacos.append((v, f[1:2], papel, False, [[(0, 0), (1, 0), (1, 1), (0, 1)]]))
        pedacos.append((v, f[2:], borda, False, None))
    v, f = _caixa(0.30, altura + 0.024, d + 0.036, Matrix.Translation((rng.uniform(-.05, .05), altura / 2, 0)))
    pedacos.append((v, f, cinta, False, None))
    return _junta("maço", pedacos)


def monte(centro, raio=4.5, alto=2.4, semente=4, moedas=1500, macos=120, soltas=26, achata=1.0):
    """O morro de dinheiro: por baixo o ouro, por cima as moedas, os maços e umas notas soltas. Devolve a função da altura no ponto (x, z) do mapa."""
    rng = np.random.default_rng(semente)
    cx, cy, cz = centro
    lombos = [(rng.uniform(0, 6.28), rng.uniform(0.35, 0.8), rng.uniform(0.10, 0.22)) for _ in range(6)]

    def h(x, z):
        px, pz = (x - cx) / raio, (z - cz) / (raio * achata)
        r = math.hypot(px, pz)
        y = alto * max(0.0, 1 - r * r) ** 1.05
        for a, q, forca in lombos:
            y += alto * forca * math.exp(-((px - q * math.cos(a)) ** 2 + (pz - q * math.sin(a)) ** 2) / 0.045) * max(0.0, 1 - r)
        return cy + y

    n = 90
    vs = [(cx + raio * (2 * i / n - 1), 0, cz + raio * achata * (2 * j / n - 1)) for j in range(n + 1) for i in range(n + 1)]
    vs = [(x, h(x, z) - 0.10, z) for x, _y, z in vs]
    fs = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(n) for i in range(n)]
    _poe("monte", _junta("monte", [(vs, fs, tintas.tinta("C98A1E", "metal"), True, None)]), Matrix())

    def solo(x, z):
        d = 0.08
        return Vector((h(x - d, z) - h(x + d, z), 2 * d, h(x, z - d) - h(x, z + d))).normalized()

    def deita(x, z, sobe, torto):
        """Deitado no morro, com um tombo sorteado."""
        q = Vector((0, 1, 0)).rotation_difference(solo(x, z)).to_matrix().to_4x4()
        return Matrix.Translation((x, h(x, z) + sobe, z)) @ q @ giro(rng.normal(0, torto), 0, rng.normal(0, torto)) @ giro(0, rng.uniform(0, 360), 0)

    mo = moeda()
    ms = [maco(k) for k in range(4)]
    for k in range(moedas):
        r, a = math.sqrt(rng.random()) * 1.04, rng.uniform(0, 2 * math.pi)
        x, z = cx + raio * r * math.cos(a), cz + raio * achata * r * math.sin(a)
        _poe("moeda", mo, deita(x, z, rng.uniform(-0.06, 0.05), 20 if r < 1 else 4))
    lugares = []
    for k in range(macos * 6):  # os maços não se atravessam: cada um guarda o lugar dele
        if len(lugares) >= macos:
            break
        r, a = math.sqrt(rng.random()) * 1.0, rng.uniform(0, 2 * math.pi)
        x, z = cx + raio * r * math.cos(a), cz + raio * achata * r * math.sin(a)
        if all((x - p) ** 2 + (z - q) ** 2 > 0.62 for p, q in lugares):
            lugares.append((x, z))
            _poe("maço", ms[k % 4], deita(x, z, -0.05, 9))
    for k in range(soltas):
        r, a = 0.25 + 0.95 * math.sqrt(rng.random()), rng.uniform(0, 2 * math.pi)
        x, z = cx + raio * r * math.cos(a), cz + raio * achata * r * math.sin(a)
        bloco.nota((x, h(x, z) + 0.24, z), deita(x, z, 0, 10).to_3x3().to_4x4() @ giro(-90, 0, 0), 0.5, 0.2, 1.0, 40 + k)
    return h


def leque(mao, direita, cima, n=6, abre=78.0, meio=90.0, k=1.0, longe=0.60):
    """Um leque de notas saindo do punho fechado: `direita` e `cima` são o plano dele; a cara das notas olha para direita x cima."""
    fora = Vector(direita).cross(Vector(cima)).normalized()
    out = []
    for i in range(n):
        t = math.radians(meio + abre * (0.5 - i / (n - 1)))
        d = Vector(direita) * math.cos(t) + Vector(cima) * math.sin(t)
        m = Matrix((d, fora.cross(d), fora)).transposed().to_4x4()
        out.append(bloco.nota(Vector(mao) + d * longe * k + fora * (0.035 * i - 0.09), m, 0.30, 0.10, k, 20 + i))
    return out
