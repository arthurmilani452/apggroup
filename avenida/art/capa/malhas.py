"""
As malhas dos modelos do jogo para as fotos da capa, de dois jeitos:
  leve   o FBX que foi para o Roblox (art/blender/out), como a pessoa vê no celular: serve para o fundo;
  cheia  o mesmo modelo, feito agora pelo script que o desenhou (art/blender/*.py), sem o alívio de peso e com as curvas redondas de
         verdade (4 vezes mais lados, contornos e perfis alisados, quinas redondas): serve para o que está perto da câmera.

As duas saem iguais no formato: uma malha só por modelo, com um material por peça (o rótulo, a cor e o material do nome da peça), a pose
de fábrica (yaw 0, escala 1) já nas coordenadas do Blender: Roblox (x, y, z) -> (x, -z, y). Cada ponto leva dois atributos: "ilha" (um
sorteio de 0 a 1 por forma solta: cada tábua e cada folha com o tom dela) e "veio" (o ponto nos eixos da própria forma, o comprido
primeiro: a madeira corre no sentido da tábua). Tudo fica guardado em CAPA_TMP/malhas, então só a primeira vez demora.

    python3 malhas.py ArcoBairro Malote      # prepara (e mede) as cheias
"""
import importlib
import json
import math
import os
import sys

import bpy  # antes do bmesh
import bmesh  # noqa: I001
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.join(os.path.dirname(HERE), "blender")
TMP = os.environ.setdefault("CAPA_TMP", "/tmp")
PASTA = os.path.join(TMP, "malhas")
C = np.array(((1, 0, 0), (0, 0, -1), (0, 1, 0)), float)  # Roblox -> Blender
VERSAO = 8  # mudou a receita: as guardadas não valem mais


# ---------------------------------------------------------------------------------------------------------------------
# a receita das cheias: as formas do lowpoly com mais lados
# ---------------------------------------------------------------------------------------------------------------------

def alisa(pts, fechado=False, passo=9.0, quina=52.0, raios=None):
    """A linha de pontos com as curvas alisadas: onde ela vira menos de `quina` graus passa uma curva (Hermite), no resto fica o canto. O
    trecho comprido manda na direção do ponto (a reta continua reta). raios: um número por ponto, que acompanha."""
    ps = [np.asarray(p, float) for p in pts]
    n = len(ps)
    if n < 3:
        return (pts, raios) if raios is not None else pts
    ult = n if fechado else n - 1
    d = [ps[(i + 1) % n] - ps[i] for i in range(ult)]
    comp = [np.linalg.norm(v) for v in d]
    uni = [v / c if c > 1e-9 else v for v, c in zip(d, comp)]

    def giro(a, b):
        return math.degrees(math.acos(float(np.clip(uni[a] @ uni[b], -1, 1))))

    entra, sai = [None] * n, [None] * n  # a direção chegando e saindo de cada ponto
    for i in range(n):
        a, b = (i - 1) % ult if fechado else i - 1, i
        if not fechado and i in (0, n - 1):
            entra[i] = sai[i] = uni[0] if i == 0 else uni[-1]
            continue
        g = giro(a, b)
        if g > quina or comp[a] < 1e-9 or comp[b] < 1e-9:
            entra[i], sai[i] = uni[a], uni[b]
            continue
        pa, pb = comp[a] ** 2, comp[b] ** 2
        t = uni[a] * pa + uni[b] * pb if max(comp[a], comp[b]) > 1.6 * min(comp[a], comp[b]) else uni[a] + uni[b]
        entra[i] = sai[i] = t / np.linalg.norm(t)
    out, rs = [], []
    for i in range(ult):
        j = (i + 1) % n
        ang = math.degrees(math.acos(float(np.clip(sai[i] @ uni[i], -1, 1)))) + math.degrees(math.acos(float(np.clip(entra[j] @ uni[i], -1, 1))))
        k = max(1, min(8, math.ceil(ang / passo)))
        for q in range(k):
            t = q / k
            h = ((2 * t ** 3 - 3 * t * t + 1), (t ** 3 - 2 * t * t + t), (-2 * t ** 3 + 3 * t * t), (t ** 3 - t * t))
            out.append(tuple(h[0] * ps[i] + h[1] * sai[i] * comp[i] + h[2] * ps[j] + h[3] * entra[j] * comp[i]))
            if raios is not None:
                rs.append(raios[i] + (raios[j] - raios[i]) * t)
    if not fechado:
        out.append(tuple(ps[-1]))
        if raios is not None:
            rs.append(raios[-1])
    return (out, rs) if raios is not None else out


def _mais(n, k=4, teto=72):
    """Mais lados, menos no que tem poucos de propósito (a pirâmide, o telhado de quatro águas)."""
    return n if n <= 4 else min(teto, n * k)


def _macia(bm, niveis=2):
    """A malha fechada de triângulos subdividida e alisada (Loop), do mesmo tamanho de antes: a copa e a pedra sem as faces chatas."""
    lo = [min(v.co[k] for v in bm.verts) for k in range(3)]
    hi = [max(v.co[k] for v in bm.verts) for k in range(3)]
    for _ in range(niveis):
        bm.verts.index_update()
        novo = {}
        for v in bm.verts:
            viz = [e.other_vert(v).co for e in v.link_edges]
            n = len(viz)
            b = 3 / 16 if n == 3 else 3 / (8 * n)
            novo[v] = v.co * (1 - n * b) + sum(viz, Vector()) * b
        meio = {}
        for e in bm.edges:
            a, b = e.verts
            fora = [next(v for v in f.verts if v not in (a, b)) for f in e.link_faces]
            meio[e] = (a.co + b.co) * 3 / 8 + (fora[0].co + fora[1].co) / 8 if len(fora) == 2 else (a.co + b.co) / 2
        velhos, faces = list(bm.verts), [[(list(f.verts)), [next(e for e in f.edges if f.verts[i] in e.verts and f.verts[(i + 1) % 3] in e.verts)
                                                            for i in range(3)]] for f in bm.faces]
        pt = {v: bm.verts.new(novo[v]) for v in velhos}
        me = {e: bm.verts.new(p) for e, p in meio.items()}
        for vs, es in faces:
            m = [me[e] for e in es]
            for i in range(3):
                bm.faces.new((pt[vs[i]], m[i], m[i - 1]))
            bm.faces.new(m)
        bmesh.ops.delete(bm, geom=velhos, context="VERTS")
    a = [min(v.co[k] for v in bm.verts) for k in range(3)]
    b = [max(v.co[k] for v in bm.verts) for k in range(3)]
    for v in bm.verts:
        v.co = Vector(tuple(lo[k] + (v.co[k] - a[k]) * (hi[k] - lo[k]) / max(b[k] - a[k], 1e-9) for k in range(3)))


def _remenda(lp, letras):
    """Troca as formas do lowpoly (e as letras em 3D) pelas cheias."""
    o = {k: getattr(lp, k) for k in ("shape_box", "shape_cylinder", "shape_sphere", "shape_lathe", "shape_sweep", "shape_tube", "shape_capsule", "shape_dome",
                                     "shape_prism", "shape_slab", "shape_loop", "shape_torus", "shape_blob")}

    def box(bm, size, bevel=0.0, segments=1):
        q = bevel or min(0.05, 0.12 * min(size))
        o["shape_box"](bm, size, q, max(4, segments * 3) if bevel else 2)

    def cylinder(bm, length, radius, radius2=None, segments=12, axis="Y", bevel=0.0):
        o["shape_cylinder"](bm, length, radius, radius2, _mais(segments), axis, 0.0)
        q = bevel or min(0.04, 0.1 * length, 0.2 * min(r for r in (radius, radius if radius2 is None else radius2) if r > 0))
        bordas = [e for e in bm.edges if not e.is_boundary and abs(e.calc_face_angle(0)) > math.radians(55)]
        if bordas and segments > 4:
            bmesh.ops.bevel(bm, geom=bordas + list({v for e in bordas for v in e.verts}), offset=q, segments=4 if bevel else 2, profile=0.5, affect="EDGES",
                            clamp_overlap=True)

    def sphere(bm, radius, segments=12, rings=8, scale=(1, 1, 1)):
        o["shape_sphere"](bm, radius, max(24, _mais(segments, 3, 64)), max(14, min(36, rings * 3)), scale)

    def lathe(bm, profile, segments=12):
        o["shape_lathe"](bm, [(max(0.0, a), b) for a, b in alisa(list(profile))], _mais(segments))

    def sweep(bm, points, radius, segments=8, caps=True):
        r = list(radius) if isinstance(radius, (list, tuple)) else [radius] * len(points)
        p, r = alisa(list(points), raios=r)
        o["shape_sweep"](bm, p, r, max(12, min(40, segments * 3)), caps)

    def cano(bm, points, radius, segments=8, cap_rings=2):
        r = list(radius) if isinstance(radius, (list, tuple)) else [radius] * len(points)
        p, r = alisa(list(points), raios=r)
        o["shape_tube"](bm, p, r, max(14, min(48, segments * 4)), max(6, cap_rings * 3) if cap_rings > 1 else cap_rings)

    def capsule(bm, length, radius, radius2=None, segments=10, rings=3):
        o["shape_capsule"](bm, length, radius, radius2, segments, max(8, rings * 2))

    def dome(bm, radius, height=None, segments=12, rings=3):
        o["shape_dome"](bm, radius, height, segments, max(8, rings * 2))

    def contorno(pts):
        return alisa(list(pts), fechado=True, quina=46.0)

    def prism(bm, outline, depth, plane="XZ", bevel=0.0):
        o["shape_prism"](bm, contorno(outline), depth, plane, 0.0)
        q = bevel or min(0.04, 0.12 * depth)
        eixo = {"XZ": Vector((0, 1, 0)), "ZY": Vector((1, 0, 0)), "XY": Vector((0, 0, 1))}[plane]
        bm.normal_update()
        aro = list({e for f in bm.faces if abs(f.normal.dot(eixo)) > 0.99 for e in f.edges})
        bmesh.ops.bevel(bm, geom=aro + list({v for e in aro for v in e.verts}), offset=q, segments=3 if bevel else 2, profile=0.5, affect="EDGES",
                        clamp_overlap=True)

    def slab(bm, outline, depth, plane="ZY", bevel=0.0, segments=2):
        cheio = contorno(outline)
        lp.shape_prism = o["shape_prism"]  # a chapa chama o prisma por dentro: aqui ele não ganha a quina dele
        try:
            for pts, passos in ((cheio, max(5, segments * 2)), (outline, max(5, segments * 2)), (outline, segments)):
                try:
                    return o["shape_slab"](bm, pts, depth, plane, bevel, passos)
                except ValueError:  # fino demais para a borda: como no jogo
                    bm.clear()
            raise ValueError("chapa fina demais")
        finally:
            lp.shape_prism = prism

    def loop(bm, points, radius, depth_radius=None, normal=(1, 0, 0), segments=8):
        o["shape_loop"](bm, alisa(list(points), fechado=True), radius, depth_radius, normal, _mais(segments, 3, 36))

    def torus(bm, radius, tube, segments=16, tube_segments=6):
        o["shape_torus"](bm, radius, tube, _mais(segments), max(12, tube_segments * 3))

    def blob(bm, radius, subdivisions=2, scale=(1, 1, 1), lumps=0.0, seed=0, where=None, floor=None):
        o["shape_blob"](bm, radius, subdivisions, scale, lumps, seed, where, None)
        _macia(bm, 2 if subdivisions > 1 else 3)
        if floor is not None:
            for v in bm.verts:
                v.co.y = max(v.co.y, floor)

    novos = dict(shape_box=box, shape_cylinder=cylinder, shape_sphere=sphere, shape_lathe=lathe, shape_sweep=sweep, shape_tube=cano, shape_capsule=capsule,
                 shape_dome=dome, shape_prism=prism, shape_slab=slab, shape_loop=loop, shape_torus=torus, shape_blob=blob)
    for k, f in novos.items():
        setattr(lp, k, f)

    def join(self, label, color, material, mesh, _velho=lp.Model.join):
        self.own.add(label)  # cada rótulo na malha dele, mesmo com a cor de outro
        return _velho(self, label, color, material, mesh)

    lp.Model.join = join
    enxuga, bezier, chapa, mancha = letras.enxuga, letras._bezier, letras.shape_chapa, letras.mancha
    letras.enxuga = lambda pts, tol: enxuga(pts, tol * 0.12)
    letras._bezier = lambda a, b, c, d, n: bezier(a, b, c, d, n if n == 1 else 16)
    letras.mancha = lambda lacos, gordura=0.0, escorre=None, tol=.06, px=22: mancha(lacos, gordura, escorre, tol, 40)

    def shape_chapa(bm, parte, w0, w1, bisel=0.0, almofada=0, viva=True, **kw):
        if bisel > 0 or w1 > w0:
            bisel = bisel or letras._cabe(parte, min(0.06, (w1 - w0) * 0.2))
            return chapa(bm, parte, w0, w1, bisel=bisel, almofada=5, viva=True, **kw)
        return chapa(bm, parte, w0, w1, bisel=bisel, almofada=almofada, viva=viva, **kw)

    letras.shape_chapa = shape_chapa


# ---------------------------------------------------------------------------------------------------------------------
# guardar e ler
# ---------------------------------------------------------------------------------------------------------------------

def _ilhas(verts, tris):
    """O número da forma solta de cada ponto (as ligadas por faces, com os pontos do mesmo lugar juntos)."""
    _, junto = np.unique(np.round(verts, 4), axis=0, return_inverse=True)
    junto = junto.ravel()
    t = junto[tris]
    rot = np.arange(junto.max() + 1)
    while True:
        m = rot[t].min(axis=1)
        novo = rot.copy()
        for k in range(3):
            np.minimum.at(novo, t[:, k], m)
        novo = novo[novo]
        if (novo == rot).all():
            break
        rot = novo
    _, ilha = np.unique(rot[junto], return_inverse=True)
    return ilha.ravel()


def _veio(verts, ilha):
    """Cada ponto nos eixos da forma dele: o comprido, o médio e o curto (o meio da forma no zero, mais um passo sorteado no comprido)."""
    out = np.zeros_like(verts)
    ordem = np.argsort(ilha, kind="stable")
    cortes = np.flatnonzero(np.diff(ilha[ordem])) + 1
    for i, idx in enumerate(np.split(ordem, cortes)):
        p = verts[idx]
        q = p - p.mean(axis=0)
        if len(p) > 3:
            _, eixos = np.linalg.eigh(q.T @ q)
            q = q @ eixos[:, ::-1]
        out[idx] = q + np.array((37.0 * ((i * 0.618) % 1), 0, 0))
    return out


def _guarda(caminho, pecas):
    """pecas: [(rotulo, hex, tipo, nome da peça, pontos N x 3, triângulos M x 3, normais M x 3 x 3)] -> o .npz do modelo."""
    vs, ts, ns, qual, nomes, base = [], [], [], [], [], 0
    for i, (rot, h, tipo, nome, v, t, n) in enumerate(pecas):
        vs.append(v)
        ts.append(t + base)
        ns.append(n)
        qual.append(np.full(len(t), i, np.int32))
        nomes.append((rot, h, tipo, nome))
        base += len(v)
    v, t = np.concatenate(vs), np.concatenate(ts)
    ilha = _ilhas(v, t)
    sorte = np.modf(np.sin((np.arange(ilha.max() + 1) + 1) * 12.9898) * 43758.5453)[0]
    os.makedirs(PASTA, exist_ok=True)
    np.savez_compressed(caminho, v=v.astype(np.float32), t=t.astype(np.int32), n=np.concatenate(ns).astype(np.float16), q=np.concatenate(qual).astype(np.int16),
                        ilha=np.abs(sorte)[ilha].astype(np.float16), veio=_veio(v, ilha).astype(np.float32), nomes=json.dumps(nomes))


def _normais(verts, tris, quina=44.0):
    """A normal de cada canto: a média das faces vizinhas que viram menos de `quina` graus, pesada pela área (a face grande continua chata e a
    quina redonda faz a curva sozinha, sem riscos nos triângulos compridos)."""
    a, b, c = (verts[tris[:, k]] for k in range(3))
    f = np.cross(b - a, c - a)
    area = np.linalg.norm(f, axis=1)
    f = f / np.maximum(area, 1e-12)[:, None]
    # os triângulos do mesmo plano e da mesma forma pesam juntos
    plano = np.concatenate([np.round(f, 3), np.round(np.einsum("ij,ij->i", f, a), 3)[:, None], _ilhas(verts, tris)[tris[:, 0]][:, None]], axis=1)
    _, junto = np.unique(plano + 0.0, axis=0, return_inverse=True)
    area = np.bincount(junto.ravel(), weights=area)[junto.ravel()]
    _, chave = np.unique(np.round(verts, 4), axis=0, return_inverse=True)
    canto = chave.ravel()[tris].ravel()
    ordem = np.argsort(canto, kind="stable")
    _, ini, tam = np.unique(canto[ordem], return_index=True, return_counts=True)
    qt, qi = np.repeat(tam, tam), np.repeat(ini, tam)  # cada canto encontra todos os do mesmo ponto
    de = np.repeat(np.arange(len(ordem)), qt)
    para = np.repeat(qi, qt) + np.arange(len(de)) - np.repeat(np.concatenate([[0], np.cumsum(qt)[:-1]]), qt)
    fa, fb = ordem[de] // 3, ordem[para] // 3
    ok = np.einsum("ij,ij->i", f[fa], f[fb]) > math.cos(math.radians(quina))
    n = np.zeros((len(ordem), 3))
    for k in range(3):
        n[:, k] = np.bincount(ordem[de[ok]], weights=(f[fb[ok], k] * area[fb[ok]]), minlength=len(ordem))
    t = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.where(t > 1e-12, n / np.maximum(t, 1e-12), np.repeat(f, 3, axis=0))
    return n.reshape(-1, 3, 3)


def _tira(me, matriz=None):
    """(pontos, triângulos, normais por canto) de uma malha do Blender."""
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3).astype(float)
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    cantos = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("loops", cantos)
    n = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", n)
    n = n.reshape(-1, 3)[cantos].astype(float)
    if matriz is not None:
        a = np.array(matriz)
        v = v @ a[:3, :3].T + a[:3, 3]
        r = np.linalg.inv(a[:3, :3]).T
        n = n @ r.T
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return v, t.reshape(-1, 3), n.reshape(-1, 3, 3)


def _parte(nome):
    """'Rotulo_RRGGBB[_Material][.001]' -> (rótulo, hex, material)."""
    partes = nome.split(".")[0].split("_")
    i = next((k for k in range(len(partes) - 1, 0, -1) if len(partes[k]) == 6 and all(c in "0123456789ABCDEFabcdef" for c in partes[k])), None)
    if i is None:
        return nome, "B4B4B4", ""
    return "_".join(partes[:i]), partes[i].upper(), partes[i + 1] if len(partes) > i + 1 else ""


def _script(nome):
    """O script de art/blender que desenha o modelo."""
    if not hasattr(_script, "tab"):
        with open(os.path.join(BLENDER, "out", "models.json")) as f:
            _script.tab = {m["name"]: m["script"][:-3] for m in json.load(f)}
    return _script.tab[nome]


def _caminho(nome, cheia):
    fonte = os.path.join(BLENDER, _script(nome) + ".py") if cheia else os.path.join(BLENDER, "out", nome + ".fbx")
    return os.path.join(PASTA, f"{nome}_{f'cheia{VERSAO}' if cheia else 'leve'}_{int(os.path.getmtime(fonte))}.npz")


class Grupos(dict):
    """Os móveis das casas procuram a malha só por (cor, material), sem o rótulo: acham a última posta nessa cor."""

    def __missing__(self, k):
        achou = next((q for q in reversed(self) if q[:2] == k), None)
        if achou is None:
            raise KeyError(k)
        return self[achou]


def _abre_grupos(lp):
    """Todo modelo novo nasce com os grupos acima."""
    if getattr(lp, "_grupos", False):
        return
    lp._grupos, nasce = True, lp.Model.__init__

    def init(self, *a, **k):
        nasce(self, *a, **k)
        self.groups = Grupos()

    lp.Model.__init__ = init


def prepara(nomes):
    """Desenha as cheias que faltam (chame antes de montar a cena: apaga o que houver nela)."""
    faltam = [n for n in dict.fromkeys(nomes) if not os.path.exists(_caminho(n, True))]
    if not faltam:
        return
    if BLENDER not in sys.path:
        sys.path.insert(0, BLENDER)
    lp, letras = importlib.import_module("lowpoly"), importlib.import_module("Letras3D")
    if not getattr(lp, "_cheia", False):
        lp._cheia = True
        _remenda(lp, letras)
        for nome in ("shape_chapa", "enxuga", "mancha", "_bezier"):  # quem já importou pelo nome
            for m in list(sys.modules.values()):
                if getattr(m, "__file__", None) and os.path.dirname(m.__file__ or "") == BLENDER and hasattr(m, nome) and m is not letras:
                    setattr(m, nome, getattr(letras, nome))
    _abre_grupos(lp)
    for script in dict.fromkeys(_script(n) for n in faltam):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        letras._FONTES.clear()
        mod = importlib.import_module(script)
        if hasattr(mod, "une"):
            mod.une = lambda *a, **k: None  # juntar cores parecidas só servia para pesar menos
        lista = getattr(mod, "MODELS", None)
        so = [f for f in lista if callable(f) and any(_acha(f, n) for n in faltam)] if isinstance(lista, (list, tuple)) else None
        modelos = [f() for f in so] if so else mod.build()
        for m in modelos if isinstance(modelos, list) else [modelos]:
            if m.name not in faltam:
                continue
            m.heavy = True
            pecas = []
            for ob in m.realize():
                if ob.name.split(".")[0] == lp.PIVOT:
                    continue
                v, t, _ = _tira(ob.data)
                pecas.append((*_parte(ob.name), ob.name.split(".")[0], v, t, _normais(v, t)))
            _guarda(_caminho(m.name, True), pecas)
            print(f"cheia {m.name}: {sum(len(p[5]) for p in pecas)} triângulos, {len(pecas)} peças", flush=True)


def _acha(f, nome):
    """A função f desenha o modelo `nome`? (pelo nome escrito nela)"""
    import inspect

    try:
        return f'"{nome}"' in inspect.getsource(f)
    except (OSError, TypeError):
        return True


def _le_fbx(nome):
    antes, tintas = set(bpy.data.objects), set(bpy.data.materials)
    bpy.ops.import_scene.fbx(filepath=os.path.join(BLENDER, "out", nome + ".fbx"))
    novos = [o for o in bpy.data.objects if o not in antes]
    bpy.context.view_layer.update()
    base = Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Scale(100, 4)  # o importador do Roblox gira 180 graus e lê o centímetro como stud
    pecas = [(*_parte(o.name), o.name.split(".")[0], *_tira(o.data, base @ o.matrix_world)) for o in sorted(novos, key=lambda o: o.name)
             if o.type == "MESH" and o.name.split(".")[0] != "Pivot"]
    malhas = {o.data for o in novos if o.type == "MESH"}
    for o in novos:
        bpy.data.objects.remove(o)
    for m in malhas:
        bpy.data.meshes.remove(m)
    for m in set(bpy.data.materials) - tintas:
        bpy.data.materials.remove(m)
    _guarda(_caminho(nome, False), pecas)


_MALHAS = {}


def esquece():
    """A cena foi refeita: as malhas de antes não existem mais."""
    _MALHAS.clear()


def cru(nome, cheia=False):
    """Os números da malha: {v, t, n, q, ilha, veio, nomes}."""
    p = _caminho(nome, cheia)
    if not os.path.exists(p):
        if cheia:
            raise RuntimeError(f"{nome}: chame malhas.prepara() antes de montar a cena")
        _le_fbx(nome)
    with np.load(p) as z:
        d = {k: z[k] for k in z.files}
    d["nomes"] = [tuple(x) for x in json.loads(str(d["nomes"]))]
    return d


def monta(nome, d):
    """A malha do Blender com os números de cru() (ou outros no mesmo formato)."""
    me = bpy.data.meshes.new(nome)
    m = len(d["t"])
    me.vertices.add(len(d["v"]))
    me.vertices.foreach_set("co", d["v"].astype(np.float32).ravel())
    me.loops.add(3 * m)
    me.loops.foreach_set("vertex_index", d["t"].astype(np.int32).ravel())
    me.polygons.add(m)
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * m, 3, dtype=np.int32))
    me.polygons.foreach_set("material_index", d["q"].astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(m, bool))
    me.update(calc_edges=True)
    if "n" in d:
        n = d["n"].astype(np.float32).reshape(-1, 3)
        me.normals_split_custom_set(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6))
    for nome_at, tipo, campo, chave in (("ilha", "FLOAT", "value", "ilha"), ("veio", "FLOAT_VECTOR", "vector", "veio")):
        if chave in d:
            at = me.attributes.new(nome_at, tipo, "POINT")
            at.data.foreach_set(campo, d[chave].astype(np.float32).ravel())
    return me


def tira(d, some):
    """Os números de cru() sem as peças em que some(rótulo) é verdade (a escondida no mesmo lugar da que aparece furaria a foto)."""
    fora = [i for i, (rot, *_r) in enumerate(d["nomes"]) if some(rot)]
    fica = ~np.isin(d["q"], fora)
    return {**d, "t": d["t"][fica], "n": d["n"][fica], "q": d["q"][fica]} if fora else d


def malha(nome, cheia=False, sem=()):
    """(malha do Blender, [(rótulo, hex, material, nome da peça), ...] na ordem dos materiais dela). sem: os rótulos escondidos."""
    k = (nome, cheia, tuple(sorted(sem)))
    if k not in _MALHAS:
        d = tira(cru(nome, cheia), lambda r: r in k[2])
        me = monta(nome, d)
        for _ in d["nomes"]:
            me.materials.append(None)
        _MALHAS[k] = (me, d["nomes"])
    return _MALHAS[k]


if __name__ == "__main__":
    prepara(sys.argv[1:])
    for nome_ in sys.argv[1:]:
        dado = cru(nome_, True)
        print(nome_, len(dado["t"]), "triângulos", np.round(dado["v"].min(axis=0), 2), np.round(dado["v"].max(axis=0), 2), len(dado["nomes"]), "peças")
