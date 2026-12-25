"""
O dinheiro e o Natal das capas: a moeda, o maço, a pilha, o monte onde o ladrão sobe, o leque na mão, a caixa de presente e a neve. Tudo nas coordenadas
do Roblox (Y para cima). As notas soltas são as do bloco.py.
"""
import math
import os

import bpy  # antes do bmesh
import bmesh  # noqa: I001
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
    ouro, h = tintas.tinta("FFD048", "ouro"), raio * 0.15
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
    return _junta("moeda", pedacos)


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


def pilha(base, topo, yaw=0.0, semente=2):
    """Uma pilha de maços de dois em dois, cruzados, de base (x, y, z) até a altura topo (a de cima encosta certinho: serve de degrau)."""
    rng = np.random.default_rng(semente)
    ms, alto = [maco(k) for k in range(4)], 0.31
    n = max(1, math.ceil((topo - base[1]) / alto))
    for i in range(n):
        gira = Matrix.Translation((base[0], topo - alto * (n - i), base[2])) @ giro(0, yaw + 90 * ((n - i) % 2) + rng.uniform(-4, 4), 0)
        for lado in (-0.325, 0.325):
            _poe("maço", ms[int(rng.integers(4))], gira @ Matrix.Translation((rng.uniform(-.05, .05), 0, lado)) @ giro(0, rng.uniform(-2, 2), 0))


def monte(centro, raio=4.5, alto=2.4, semente=4, macos=70, soltas=12, achata=1.0, livre=(), so_altura=False):
    """O morro de dinheiro: por baixo o ouro, por cima as moedas, os maços e umas notas soltas. Devolve a função da altura no ponto (x, z) do mapa.
    livre: os (x, z, raio) sem maço nem nota solta (os pés de quem está em cima); so_altura: só a função, sem fazer nada."""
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

    if so_altura:
        return h

    n = 90
    vs = [(cx + raio * (2 * i / n - 1), 0, cz + raio * achata * (2 * j / n - 1)) for j in range(n + 1) for i in range(n + 1)]
    vs = [(x, h(x, z) - 0.10, z) for x, _y, z in vs]
    fs = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(n) for i in range(n)]
    _poe("monte", _junta("monte", [(vs, fs, tintas.tinta("D9961F", "ouro"), True, None)]), Matrix())

    def solo(x, z):
        d = 0.08
        return Vector((h(x - d, z) - h(x + d, z), 2 * d, h(x, z - d) - h(x, z + d))).normalized()

    def deita(x, z, sobe, torto):
        """Deitado no morro, com um tombo sorteado."""
        q = Vector((0, 1, 0)).rotation_difference(solo(x, z)).to_matrix().to_4x4()
        return Matrix.Translation((x, h(x, z) + sobe, z)) @ q @ giro(rng.normal(0, torto), 0, rng.normal(0, torto)) @ giro(0, rng.uniform(0, 360), 0)

    mo = moeda(0.36)
    for perto, sobe, torto in ((0.50, 0.0, 7), (0.84, 0.09, 13)):  # duas camadas; na mesma camada nenhuma moeda atravessa a outra
        postas = np.zeros((0, 2))
        for _ in range(int(26 * raio * raio * achata / perto ** 2)):
            r, a = math.sqrt(rng.random()) * 1.08, rng.uniform(0, 2 * math.pi)
            x, z = cx + raio * r * math.cos(a), cz + raio * achata * r * math.sin(a)
            if len(postas) and (((postas - (x, z)) ** 2).sum(axis=1) < perto * perto).any():
                continue
            postas = np.vstack([postas, (x, z)])
            _poe("moeda", mo, deita(x, z, sobe + rng.uniform(-0.02, 0.03), torto if r < 0.97 else 3))

    # os maços e as notas soltas caem um por um: cada um deita no que já está embaixo, sem atravessar
    passo, lado = 0.04, raio + 1.2
    malha_ = np.arange(-lado, lado + passo, passo)
    topo = np.array([[h(cx + x, cz + z) + 0.10 for x in malha_] for z in malha_])

    def cai(x, z, yaw, larg, fundo, grosso, folga=0.0, solto=0.24, limite=0.62):
        """A matriz de quem cai em (x, z) já girado de yaw: o plano mais baixo que passa por cima de tudo o que está na sombra dele, inclinado no máximo
        `solto` a mais que o morro. None: o lugar já tem coisa demais."""
        u, v = np.meshgrid(np.arange(-larg / 2 - 0.03, larg / 2 + 0.04, passo), np.arange(-fundo / 2 - 0.03, fundo / 2 + 0.04, passo))
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        i = np.clip(((x - cx + u * c + v * s + lado) / passo).round().astype(int), 0, len(malha_) - 1)
        j = np.clip(((z - cz - u * s + v * c + lado) / passo).round().astype(int), 0, len(malha_) - 1)
        sx, sz = (h(x + 0.3, z) - h(x - 0.3, z)) / 0.6, (h(x, z + 0.3) - h(x, z - 0.3)) / 0.6
        ia, ib = (q + np.linspace(-solto, solto, 17) for q in (sx * c - sz * s, sx * s + sz * c))
        d = (topo[j, i].ravel()[None, None] - ia[:, None, None] * u.ravel()[None, None] - ib[None, :, None] * v.ravel()[None, None]).max(axis=2)
        a, b = np.unravel_index(d.argmin(), d.shape)
        y, a, b = d[a, b] + folga, ia[a], ib[b]
        if y - h(x, z) > limite:
            return None
        np.maximum.at(topo, (j, i), y + a * u + b * v + grosso * math.sqrt(1 + a * a + b * b))
        ex = Vector((c, a, -s)).normalized()
        ey = Vector((s, b, c)).cross(Vector((c, a, -s))).normalized()
        return Matrix.Translation((x, y, z)) @ Matrix((ex, ey, ex.cross(ey))).transposed().to_4x4()

    def sorteia(ate):
        r, a = ate * math.sqrt(rng.random()), rng.uniform(0, 2 * math.pi)
        x, z = cx + raio * r * math.cos(a), cz + raio * achata * r * math.sin(a)
        return (x, z) if all(math.hypot(x - a, z - b) > r_ for a, b, r_ in livre) else None

    ms, lugares = [maco(k) for k in range(4)], []
    for k in range(macos * 6):
        p, gira = sorteia(1.0), rng.uniform(0, 360)
        if p and len(lugares) < macos and all((p[0] - x) ** 2 + (p[1] - z) ** 2 > 0.74 for x, z in lugares):
            m = cai(*p, gira, bloco.NOTA[0], bloco.NOTA[1] + 0.04, 0.325, -0.02)
            if m:
                lugares.append(p)
                _poe("maço", ms[k % 4], m)
    postas = []
    for k in range(soltas * 12):
        p, gira = sorteia(0.92), rng.uniform(0, 360)
        if p and len(postas) < soltas and all((p[0] - x) ** 2 + (p[1] - z) ** 2 > 1.6 for x, z in postas):
            m = cai(*p, gira, *bloco.NOTA, 0.05, 0.05, limite=0.75)
            if m:
                postas.append(p)
                bloco.nota(m.to_translation(), m.to_3x3().to_4x4() @ giro(-90, 0, 0), 0.35, 0.12, 1.0, 40 + k)
    print("monte:", len(lugares), "maços", len(postas), "notas soltas")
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


# ---------------------------------------------------------------------------------------------------------------------
# Natal: a caixa de presente, a neve no chão e a neve caindo
# ---------------------------------------------------------------------------------------------------------------------

def _macia(nome, w, h, d, material, m, canto=0.06):
    """Uma caixa de cantos redondos com o meio da base na origem de m."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(canto, h * 0.45), segments=4, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(material)
    return _poe(nome, me, m)


def presente(m, w=1.2, h=1.0, d=1.2, cor="2F8BE6", fita="FFC83D", laco=1.0):
    """A caixa de presente com a tampa, a fita em cruz e o laço de duas alças. m: a matriz (no mapa) do meio da base. Devolve os objetos."""
    m = m if isinstance(m, Matrix) else Matrix.Translation(Vector(m))
    papel, pano = tintas.tinta(cor, "pintado"), tintas.tinta(fita, "metal")
    alto = h * 0.74
    out = [_macia("caixa", w, alto, d, papel, m), _macia("tampa", w * 1.08, h - alto, d * 1.08, papel, m @ Matrix.Translation((0, alto, 0)))]
    f = min(w, d) * 0.20
    for a, b in ((w, f), (f, d)):  # a fita passa por cima do papel, na caixa e na tampa
        out.append(_macia("fita", a + 0.03, alto, b + (0.03 if b > f else 0), pano, m, 0.015))
        out.append(_macia("fita", a * (1.08 if a > f else 1) + 0.04, h - alto + 0.02, b * (1.08 if b > f else 1) + (0.04 if b > f else 0), pano,
                          m @ Matrix.Translation((0, alto, 0)), 0.02))
    k = 0.42 * min(w, d) * laco
    topo = m @ Matrix.Translation((0, h + 0.02, 0)) @ giro(0, 24, 0)
    for s in (-1, 1):
        volta = [(0, 0.02, 0), (0.30, 0.34, 0.02), (0.78, 0.52, 0.03), (1.08, 0.34, 0.02), (0.92, 0.08, 0), (0.45, 0.02, 0), (0, 0.02, 0)]
        p = bloco._liga([(x * k * s, y * k, z * k) for x, y, z in volta], 40)
        v, t = bloco.rolo(p, [0.21 * k * (0.55 + 0.45 * math.sin(math.pi * i / 39)) for i in range(40)], 14, False, 0.22)
        out.append(_poe("laco", _junta("laco", [(v, t, pano, True, None)]), topo))
        p = bloco._liga([(0, 0.04 * k, 0), (0.36 * k * s, 0.10 * k, 0.42 * k), (0.62 * k * s, 0.02, 0.82 * k)], 16)
        v, t = bloco.rolo(p, [0.17 * k] * 16, 14, False, 0.2)
        out.append(_poe("ponta do laco", _junta("ponta do laco", [(v, t, pano, True, None)]), topo))
    v, t = bloco.rolo([(-0.16 * k, 0.10 * k, 0), (0.16 * k, 0.10 * k, 0)], 0.19 * k, 16)
    out.append(_poe("no do laco", _junta("no do laco", [(v, t, pano, True, None)]), topo))
    return out


def _neve_mat():
    """Neve fofa: a sombra azulada de dentro, os montinhos e o brilho miúdo dos cristais."""
    m, t = tintas._novo("neve do chao")
    p = no(t, "NewGeometry").outputs["Position"]
    b = no(t, "BsdfPrincipled", Base_Color=(0.80, 0.83, 0.93, 1), Roughness=0.62, Subsurface_Weight=0.4, Subsurface_Scale=0.35)
    b.inputs["Subsurface Radius"].default_value = (0.35, 0.55, 1.0)
    grao = tintas._ruido(t, 26.0, 3, 0.7, p)
    t.links.new(tintas._relevo(t, grao, 0.35, 0.03, tintas._relevo(t, tintas._ruido(t, 1.6, 4, 0.6, p), 0.55, 0.14)), b.inputs["Normal"])
    cristal = faixa(t, no(t, "TexVoronoi", Scale=34.0, Vector=p).outputs["Distance"], 0.0, 0.10, 1.0, 0.0)
    t.links.new(faixa(t, cristal, 0.0, 1.0, 0.66, 0.16), b.inputs["Roughness"])
    tintas._fecha(t, b.outputs[0])
    return m


def nevada(centro, lado=60.0, passo=0.16, alto=0.30, pegadas=(), montes=(), semente=3):
    """A neve no chão: um lençol com ondas. pegadas: [(x, z, yaw)] de cada pisada; montes: [(x, z, raio, altura)] de cada montinho (o pé da árvore...)."""
    rng = np.random.default_rng(semente)
    n = int(lado / passo)
    x = np.linspace(-lado / 2, lado / 2, n + 1) + centro[0]
    z = np.linspace(-lado / 2, lado / 2, n + 1) + centro[2]
    gx, gz = np.meshgrid(x, z)
    y = np.full_like(gx, alto)
    for k in range(26):
        q, a = 2 * math.pi / rng.uniform(1.6, 14.0), rng.uniform(0, 6.28)
        y += 0.26 / q ** 0.75 * 0.075 * np.sin(q * (gx * math.cos(a) + gz * math.sin(a)) + rng.uniform(0, 6.28))
    for mx, mz, r, h in montes:
        y += h * np.exp(-((gx - mx) ** 2 + (gz - mz) ** 2) / (r * r) * 1.6)
    for px, pz, yaw in pegadas:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        u, w = (gx - px) * c - (gz - pz) * s, (gx - px) * s + (gz - pz) * c
        r = np.maximum(np.abs(u) / 0.52, np.abs(w) / 0.66)
        y -= np.clip((1.12 - r) / 0.22, 0, 1) * (alto * 0.80)
        y += 0.075 * np.exp(-((r - 1.28) / 0.17) ** 2)  # a neve empurrada na beirada
    m = n + 1
    i = (np.arange(n)[:, None] * m + np.arange(n)[None]).ravel()
    fs = np.column_stack([i, i + m, i + m + 1, i + 1])
    me = bpy.data.meshes.new("nevada")
    vs = np.column_stack([gx.ravel(), -gz.ravel(), y.ravel() + centro[1]])  # já no Blender
    me.vertices.add(len(vs))
    me.vertices.foreach_set("co", vs.astype(np.float32).ravel())
    me.loops.add(fs.size)
    me.loops.foreach_set("vertex_index", fs.astype(np.int32).ravel())
    me.polygons.add(len(fs))
    me.polygons.foreach_set("loop_start", (np.arange(len(fs)) * 4).astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(fs), bool))
    me.update(calc_edges=True)
    me.materials.append(_neve_mat())
    o = bpy.data.objects.new("nevada", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def flocos(q, n=520, perto=1.6, longe=60.0, semente=12, livre=None):
    """Neve caindo na frente da câmera do Quadro q: poucos flocos perto (grandes e fora de foco), muitos longe. livre: (x0, y0, x1, y1) da foto onde só
    caem os miúdos de longe (o nome fica limpo)."""
    rng = np.random.default_rng(semente)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    me = bpy.data.meshes.new("floco")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(tintas.tinta((236, 238, 255), brilho=0.80, forca_luz=0.0, neblina=False))
    for _ in range(n):
        d = perto * (longe / perto) ** rng.random() ** 0.72
        x, y = rng.uniform(-0.03, 1.03), rng.uniform(-0.03, 1.03)
        if livre and d < 34 and livre[0] < x < livre[2] and livre[1] < y < livre[3]:
            continue
        p = q.lugar(x, y, d)
        o = _poe("floco", me, Matrix.Translation(p) @ Matrix.Scale(rng.uniform(0.016, 0.040) * (1 + d / 26), 4))
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
