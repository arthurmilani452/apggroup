"""
O mapa de verdade do jogo dentro do Blender (Cycles), para as fotos da capa.

Lê o JSON do tools/preview/export.py (o mesmo que a prévia em three.js desenha: tools/preview/main.js explica o formato) e põe na cena o
pedaço que a câmera vê: as peças em blocos, os modelos (malhas.py), o terreno, os chãos com textura, os escritos, as luzes dos postes e das
lojas, as janelas acesas e o céu do fim de tarde (o degradê do jogo, com as nuvens dele em 3D e a lua).

    m = mapa.monta("d.json", x=(-10, 700), z=(-200, 200), olho=(10, 3.4, -3.5), mira=(46, 19.5, .6), campo=70, tamanho=(2048, 876))
    m["ArcoBairro"]            # os objetos do Blender de cada modelo, pelo nome dele no jogo

    python3 mapa.py prova      # a prova: o letreiro com a câmera da tela de carregamento

Coordenadas: as do Roblox (Y para cima, a avenida no +X) em tudo o que é número daqui; P() leva para o Blender.
"""
import json
import math
import os
import re
import sys

import bpy  # antes do bmesh
import bmesh  # noqa: I001
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import estudio as e  # noqa: E402
import malhas  # noqa: E402
import tintas  # noqa: E402
from tintas import conta, faixa, mistura, no, soma, tinta  # noqa: E402

ART = os.path.dirname(HERE)
DADOS = os.environ.get("CAPA_MAPA", "/tmp")  # a pasta dos JSON do export.py (d.json, n.json, d_en.json, n_en.json)
TMP = os.environ.setdefault("CAPA_TMP", "/tmp")
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
CI = C.inverted()
LAMPADAS = re.compile("Luz|Lamp|Bulb|Lantern|Farol|Estrela|Brilho")
QUENTES = ["FFD078", "FFC460", "FFE2A0"]  # as janelas acesas (NightLights)
FONTES = {32: "LuckiestGuy-Regular", 38: "PermanentMarker-Regular"}
# o que está perto da câmera nas capas: a malha cheia no lugar da do celular
CHEIAS = ["ArcoBairro", "PainelRanking", "CronometroPlaca", "PosteJardim", "PosteBairro", "TorreRelogio", "RuaMeioFio", "CarroHatch", "CasinhaBairro2",
          "Bandeirinhas"]


def P(x, y, z):
    return Vector((x, -z, y))


def hex_int(n):
    return ((n >> 16) & 255, (n >> 8) & 255, n & 255)


def janela(x, y, z):
    """A cor da janela acesa neste lugar (as contas do NightLights), ou None na que ficou apagada."""
    h = math.floor(abs(x * 12.9898 + z * 78.233 + y * 3.7)) % 1000
    return None if h % 5 == 0 else QUENTES[h % 3]


class Vista:
    """O que a câmera vê: serve para não carregar o que não aparece."""

    def __init__(self, olho, mira, campo, tamanho, folga=8.0):
        self.o = np.array(olho, float)
        f = np.array(mira, float) - self.o
        self.f = f / np.linalg.norm(f)
        self.r = np.cross(self.f, (0, 1, 0))
        self.r /= np.linalg.norm(self.r)
        self.u = np.cross(self.r, self.f)
        self.tv = math.tan(math.radians(campo / 2))
        self.th = self.tv * tamanho[0] / tamanho[1]
        self.folga, self.px = folga, tamanho[1] / 2 / self.tv

    def ve(self, c, raio):
        """A bola (centro, raio) aparece? Devolve o tamanho dela em pixels (0: fora)."""
        d = np.array(c, float) - self.o
        z = float(d @ self.f)
        raio += self.folga
        if z < -raio:
            return 0.0
        for lado, t in ((self.r, self.th), (self.u, self.tv)):
            k = math.hypot(1, t)
            if (abs(float(d @ lado)) - max(z, 0.0) * t) / k > raio:
                return 0.0
        return 2 * (raio - self.folga) * self.px / max(z, 1.0, np.linalg.norm(d) * 0.3)


# ---------------------------------------------------------------------------------------------------------------------
# as peças em blocos
# ---------------------------------------------------------------------------------------------------------------------

def _forma(shape, s):
    """(pontos, faces) de uma peça do tamanho s, com as quinas redondas de verdade."""
    bm = bmesh.new()
    menor = min(s)
    q = min(0.12, 0.16 * menor)
    if shape in (1, 5):
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        if max(s) < 120 and menor > 0.03:
            bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=q, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    elif shape == 2:
        r = min(s[1], s[2]) / 2
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=r, radius2=r, depth=s[0])
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.pi / 2, 4, "Y"), verts=bm.verts)
        bordas = [a for a in bm.edges if abs(a.calc_face_angle(0)) > 1.0]
        bmesh.ops.bevel(bm, geom=bordas, offset=min(0.1, 0.2 * r, 0.3 * s[0]), segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    elif shape in (0, 6):
        k = (min(s),) * 3 if shape == 0 else s
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=0.5)
        for v in bm.verts:
            v.co = Vector((v.co.x * k[0], v.co.z * k[1], -v.co.y * k[2]))
    else:  # a rampa: o fundo e as costas (+Z) inteiros, descendo para a frente
        a, b, c = (k / 2 for k in s)
        v = [bm.verts.new(p) for p in ((-a, -b, -c), (a, -b, -c), (-a, -b, c), (a, -b, c), (-a, b, c), (a, b, c))]
        for f in ((0, 1, 3, 2), (2, 3, 5, 4), (0, 4, 5, 1), (0, 2, 4), (1, 5, 3)):
            bm.faces.new([v[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=q * 0.8, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    bm.verts.index_update()
    out = np.array([tuple(v.co) for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return out


def _partes(d, escondidas, vista, corta, sem):
    grupos = {}
    acesas = set(d.get("glows") or [])
    for i, p in enumerate(d["parts"]):
        if len(p) > 20 and p[20] in escondidas or p[18] >= 0.97:
            continue
        x, y, z = p[1:4]
        s = [max(0.01, abs(v)) for v in p[13:16]]
        px = vista.ve((x, y, z), math.hypot(*s) / 2)
        if px < corta or sem and sem(x, y, z, p):
            continue
        cor, mat, tr = p[16], p[17], round(p[18], 2)
        if i in acesas:
            j = janela(x, y, z)
            if j:
                cor, mat, tr = int(j, 16), "Neon", 0.0
        grupos.setdefault((cor, mat, tr), []).append((p[0], (x, y, z), p[4:13], s, i))
    objs = []
    for (cor, mat, tr), lista in grupos.items():
        vs, fs, ilha, veio, base = [], [], [], [], 0
        for shape, pos, r, s, i in lista:
            v, f = _forma(shape, s)
            mundo = v @ np.array(r, float).reshape(3, 3).T + np.array(pos)
            vs.append(mundo)
            fs += [[k + base for k in q] for q in f]
            base += len(v)
            sorte = abs(math.modf(math.sin((i + 1) * 12.9898) * 43758.5453)[0])
            ilha.append(np.full(len(v), sorte))
            veio.append(v[:, np.argsort([-k for k in s])] + (37 * sorte, 0, 0))
        v = np.concatenate(vs)
        me = bpy.data.meshes.new("bloco")
        me.from_pydata([(a, -c, b) for a, b, c in v], [], fs)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        for nome, tipo, campo, val in (("ilha", "FLOAT", "value", np.concatenate(ilha)), ("veio", "FLOAT_VECTOR", "vector", np.concatenate(veio))):
            me.attributes.new(nome, tipo, "POINT").data.foreach_set(campo, val.astype(np.float32).ravel())
        rgb = hex_int(cor)
        if mat == "Neon":
            m = tinta(rgb, brilho=1.15, forca_luz=2.2)
        else:
            m = tinta(rgb, tintas.jeito_de("", "", mat), alfa=1 - tr if mat != "Glass" else 1.0)
        me.materials.append(m)
        o = bpy.data.objects.new(f"bloco_{cor:06X}_{mat}", me)
        bpy.context.scene.collection.objects.link(o)
        w = o.modifiers.new("peso", "WEIGHTED_NORMAL")
        w.keep_sharp = True
        objs.append(o)
    return objs


# ---------------------------------------------------------------------------------------------------------------------
# o terreno e os chãos com textura
# ---------------------------------------------------------------------------------------------------------------------

def _terreno(d, xs, zs):
    t = d["terrain"]
    cel = t["cell"]
    a0, a1, b0, b1 = math.floor(xs[0] / cel), math.ceil(xs[1] / cel), math.floor(zs[0] / cel), math.ceil(zs[1] / cel)
    nx, nz = a1 - a0 + 1, b1 - b0 + 1
    topo, mat, agua = np.full((nx, nz), np.nan), np.zeros((nx, nz), int), np.full((nx, nz), np.nan)
    for ix, iz, h, m, w in t["cells"]:
        if a0 <= ix <= a1 and b0 <= iz <= b1:
            if h is not False:
                topo[ix - a0, iz - b0] = h
            if w is not False:
                agua[ix - a0, iz - b0] = w
            mat[ix - a0, iz - b0] = m
    cores = np.array([e.lin(t["colors"].get(n, (128, 128, 128)))[:3] for n in t["materials"]])[np.maximum(mat - 1, 0)]
    cheio = ~np.isnan(topo)
    n = np.zeros((nx + 1, nz + 1))
    h, c = np.zeros((nx + 1, nz + 1)), np.zeros((nx + 1, nz + 1, 3))
    for i in (0, 1):
        for j in (0, 1):
            n[i:nx + i, j:nz + j] += cheio
            h[i:nx + i, j:nz + j] += np.where(cheio, topo, 0)
            c[i:nx + i, j:nz + j] += np.where(cheio[..., None], cores, 0)
    ok = n > 0
    h, c = np.where(ok, h / np.maximum(n, 1), np.nan), c / np.maximum(n, 1)[..., None]
    ids = np.full((nx + 1, nz + 1), -1)
    ids[ok] = np.arange(ok.sum())
    ii, jj = np.nonzero(ok)
    vs = np.stack([(ii + a0) * cel, -(jj + b0) * cel, h[ok] - 0.02], axis=1)
    fi, fj = np.nonzero(cheio)
    faces = np.stack([ids[fi, fj], ids[fi, fj + 1], ids[fi + 1, fj + 1], ids[fi + 1, fj]], axis=1)
    if not len(faces):
        return []
    me = bpy.data.meshes.new("terreno")
    me.from_pydata(vs.tolist(), [], faces.tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    at = me.color_attributes.new("cor", "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.concatenate([c[ok], np.ones((ok.sum(), 1))], axis=1).astype(np.float32).ravel())
    m, a = tintas._novo("terreno")
    b = no(a, "BsdfPrincipled", Roughness=0.92)
    tom = soma(a, 0.72, (tintas._ruido(a, 0.35, 6, 0.65), 0.56))
    a.links.new(no(a, "VectorMath", "SCALE", _0=tintas._atributo(a, "cor").outputs["Color"], Scale=tom).outputs[0], b.inputs["Base Color"])
    a.links.new(tintas._relevo(a, soma(a, tintas._ruido(a, 0.5, 5), (tintas._ruido(a, 7.0, 4), 0.35)), 0.5, 0.35), b.inputs["Normal"])
    tintas._fecha(a, b.outputs[0])
    me.materials.append(m)
    o = bpy.data.objects.new("terreno", me)
    bpy.context.scene.collection.objects.link(o)
    out = [o]
    ai, aj = np.nonzero(~np.isnan(agua))
    if len(ai):
        q = np.array([(0, 0), (0, 1), (1, 1), (1, 0)])
        v = np.stack([(ai[:, None] + q[:, 0] + a0) * cel, -(aj[:, None] + q[:, 1] + b0) * cel, np.repeat(agua[ai, aj][:, None], 4, 1)], axis=-1).reshape(-1, 3)
        me = bpy.data.meshes.new("mar")
        me.from_pydata(v.tolist(), [], np.arange(len(v)).reshape(-1, 4).tolist())
        m, a = tintas._novo("mar")
        b = no(a, "BsdfPrincipled", Base_Color=e.lin((26, 120, 150)), Roughness=0.08)
        a.links.new(tintas._relevo(a, tintas._ruido(a, 0.25, 4), 0.5, 0.6), b.inputs["Normal"])
        tintas._fecha(a, b.outputs[0])
        me.materials.append(m)
        o = bpy.data.objects.new("mar", me)
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    return out


def _imagem(caminho):
    for i in bpy.data.images:
        if i.filepath == caminho:
            return i
    return bpy.data.images.load(caminho)


_CHAOS = {}


def _chao(imagem, cor, tipo, alfa=False):
    """O chão com o desenho do jogo repetido (UV em ladrilhos), sujo de leve; o asfalto tem brilho de fim de tarde, com manchas mais lisas."""
    k = (imagem, tuple(cor), tipo, alfa)
    if k in _CHAOS:
        return _CHAOS[k]
    m, t = tintas._novo(f"chao {imagem}")
    im = t.nodes.new("ShaderNodeTexImage")
    im.image = _imagem(os.path.join(ART, "checker", imagem + ".png"))
    t.links.new(no(t, "UVMap").outputs[0], im.inputs[0])
    largo = tintas._ruido(t, 0.045, 5, 0.6)
    v = conta(t, "ADD", 0.80, conta(t, "MULTIPLY", largo, 0.40))
    base = no(t, "VectorMath", "MULTIPLY", _0=im.outputs[0], _1=e.lin(cor)[:3]).outputs[0]
    base = no(t, "VectorMath", "SCALE", _0=base, Scale=v).outputs[0]
    b = no(t, "BsdfPrincipled", Base_Color=base, Roughness=0.85)
    cinza = no(t, "RGBToBW", _0=im.outputs[0]).outputs[0]
    if tipo == "asfalto":
        graos = tintas._ruido(t, 13.0, 3, 0.7)
        t.links.new(faixa(t, conta(t, "ADD", largo, conta(t, "MULTIPLY", graos, 0.12)), 0.42, 0.66, 0.34, 0.62), b.inputs["Roughness"])
        t.links.new(tintas._relevo(t, conta(t, "ADD", conta(t, "MULTIPLY", graos, 0.7), tintas._ruido(t, 1.1, 3)), 0.16, 0.05), b.inputs["Normal"])
    else:
        t.links.new(tintas._relevo(t, soma(t, (cinza, 0.8), (tintas._ruido(t, 9.0, 4), 0.35)), 0.35, 0.06), b.inputs["Normal"])
        b.inputs["Roughness"].default_value = 0.7 if tipo == "ladrilho" else 0.92
    sh = b.outputs[0]
    if alfa:
        sh = no(t, "MixShader", _0=im.outputs[1], _1=no(t, "BsdfTransparent").outputs[0], _2=sh).outputs[0]
    tintas._fecha(t, sh)
    _CHAOS[k] = m
    return m


def placa(nome, c, u, v, w, h, material, sobe=0.008, rep=(1, 1)):
    """Um retângulo no mapa (centro, direita e cima nos eixos do Roblox), com o UV repetido rep vezes."""
    c, u, v = Vector(c), Vector(u), Vector(v)
    n = u.cross(v)
    cantos = [c + n * sobe + u * (a * w / 2) + v * (b * h / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return e.objeto(nome, [P(*p) for p in cantos], [(0, 1, 2, 3)], material, liso=False, uv=[(0, 0), (rep[0], 0), rep, (0, rep[1])])


def _chaos(d, vista, xs, zs, neve):
    objs = []
    for r in d.get("checker") or []:
        x0, x1, z0, z1 = max(r["x"][0], xs[0]), min(r["x"][1], xs[1]), max(r["z"][0], zs[0]), min(r["z"][1], zs[1])
        if x0 >= x1 or z0 >= z1:
            continue
        im = r.get("image") or f"xadrez_{r['key']}"
        a, b = r["tile"]
        piso = _chao(im, hex_int(r.get("tint", 0xFFFFFF)), "terra")
        o = placa("chao", ((x0 + x1) / 2, r["top"], (z0 + z1) / 2), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, piso, 0.01)
        uv = o.data.uv_layers[0].data
        for k, (px, pz) in enumerate(((x0, z1), (x1, z1), (x1, z0), (x0, z0))):
            uv[k].uv = ((px - r["x"][0]) / a, (r["z"][1] - pz) / b)
        objs.append(o)
    for t in d.get("textures") or []:
        if vista.ve(t["c"], math.hypot(t["w"], t["h"]) / 2) < 3 or not (xs[0] - 130 < t["c"][0] < xs[1] + 130):
            continue
        tipo = "asfalto" if "asfalto" in t["image"] else "ladrilho"
        objs.append(placa(t["image"], t["c"], t["u"], t["v"], t["w"], t["h"], _chao(t["image"], hex_int(t["color"]), tipo, "part" in t), 0.012,
                          (t["w"] / t["tile"][0], t["h"] / t["tile"][1])))
    return objs


# ---------------------------------------------------------------------------------------------------------------------
# os modelos
# ---------------------------------------------------------------------------------------------------------------------

def _pose(s):
    """A matriz (Blender) de um modelo do JSON: a posição, o giro (yaw, tilt ou a matriz inteira) e a escala."""
    k = s["scale"] if isinstance(s["scale"], (list, tuple)) else (s["scale"],) * 3
    if s.get("rot"):
        r = s["rot"]
        giro = Matrix(((r[0], r[1], r[2], 0), (r[3], r[4], r[5], 0), (r[6], r[7], r[8], 0), (0, 0, 0, 1)))
    else:
        giro = Matrix.Rotation(math.radians(s.get("yaw", 0)), 4, "Y") @ Matrix.Rotation(math.radians(s.get("tilt", 0) or 0), 4, "Z")
    return C @ Matrix.Translation(Vector(s["pos"])) @ giro @ Matrix.Diagonal((*k, 1)) @ CI


def _movida(me, nomes, moves):
    """Uma cópia da malha com as peças do rótulo fora do lugar (a porta que o jogo abre): giro ou passo no espaço do modelo."""
    me = me.copy()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    q = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", q)
    t = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", t)
    t = t.reshape(-1, 3)
    for m in moves:
        quais = [i for i, (rot, *_r) in enumerate(nomes) if not m.get("label") or rot == m["label"]]
        idx = np.unique(t[np.isin(q, quais)])
        a = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[m.get("axis") or "y"]
        pv, off = Vector(m.get("pivot") or (0, 0, 0)), Vector(m.get("offset") or (0, 0, 0))
        g = C @ Matrix.Translation(pv + off) @ Matrix.Rotation(math.radians(m.get("deg") or 0), 4, Vector(a)) @ Matrix.Translation(-pv) @ CI
        g = np.array(g)
        v[idx] = v[idx] @ g[:3, :3].T + g[:3, 3]
    me.vertices.foreach_set("co", v.ravel())
    me.update()
    return me


def _asas_abertas(me, nomes, abre=74.0, vira=35.0):
    """O pombo do letreiro da pastelaria com as asas abertas para fora: no modelo elas se cruzam em cima da cabeça e, da praça, viram orelhas de coelho."""
    me = me.copy()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    q = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", q)
    t = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", t)
    t = t.reshape(-1, 3)
    pecas = {cor: np.unique(t[np.isin(q, [i for i, (r, h, *_r) in enumerate(nomes) if r == "Pombo" and h == cor])])
             for cor in ("D6DEEC", "FAFAF7", "A2B0CE", "5C668A")}
    corpo = v[pecas["D6DEEC"]].mean(axis=0)
    eixo = (v[pecas["FAFAF7"]].mean(axis=0) - corpo) * (1, 1, 0)  # do corpo para os olhos, deitado
    eixo = Vector(eixo).normalized()
    lado = eixo.cross(Vector((0, 0, 1)))
    ilha = malhas._ilhas(v, t)
    soltas = {i: np.where(ilha == i)[0] for i in np.unique(ilha[np.concatenate([pecas["A2B0CE"], pecas["5C668A"]])])}
    asas = [p for p in soltas.values() if v[p, 2].max() - v[p, 2].min() > 10]  # a asa inteira; as pontas escuras são ilhas soltas por cima dela
    juntas = []
    for p in asas:
        z = v[p, 2]
        juntas.append(Vector(v[p][z < z.min() + 0.14 * (z.max() - z.min())].mean(axis=0)))
    # a ponta escura é da asa em que ela está encostada
    donos = {k: [p] for k, p in enumerate(asas)}
    for p in soltas.values():
        if not any(p is a for a in asas) and v[p, 2].mean() > corpo[2] + 6:
            perto = [np.linalg.norm(v[a][:, None] - v[p][None, ::3], axis=2).min(axis=0).mean() for a in asas]
            donos[int(np.argmin(perto))].append(p)
    for k, ps in donos.items():
        s = 1 if (juntas[k] - Vector(corpo)).dot(lado) > 0 else -1
        g = Matrix.Translation(juntas[k]) @ Matrix.Rotation(math.radians(s * abre), 4, eixo) @ Matrix.Rotation(math.radians(s * vira), 4, "Z") @ \
            Matrix.Translation(-juntas[k])
        g, p = np.array(g), np.concatenate(ps)
        v[p] = v[p] @ g[:3, :3].T + g[:3, 3]
    me.vertices.foreach_set("co", v.ravel())
    me.update()
    return me


def modelo(nome, pos=(0, 0, 0), yaw=0.0, escala=1.0, cheia=False, cores=None, alfas=None, acesas=None, moves=None, neve=None, rot=None, tilt=0.0, jeitos=None,
           sem=()):
    """Põe um modelo do jogo na cena (coordenadas do Roblox). acesas: {rótulo: (hex ou None = a cor da peça, brilho, luz)}; jeitos: {rótulo: material pronto
    ou o nome do acabamento}; sem: rótulos que não aparecem."""
    me, nomes = malhas.malha(nome, cheia, {*sem, *(r for r, a in (alfas or {}).items() if a >= 0.999)})
    if moves:
        me = _movida(me, nomes, moves)
    if nome == "LetreiroPastelaria":
        me = _asas_abertas(me, nomes)
    o = bpy.data.objects.new(nome, me)
    o.matrix_world = _pose({"pos": pos, "yaw": yaw, "scale": escala, "rot": rot, "tilt": tilt})
    bpy.context.scene.collection.objects.link(o)
    for i, (rot_, h, tipo, peca) in enumerate(nomes):
        cor = (cores or {}).get(rot_, h)
        alfa = 1 - (alfas or {}).get(rot_, 0.0)
        jeito = (jeitos or {}).get(rot_)
        if isinstance(jeito, bpy.types.Material):
            m = jeito
        elif acesas and rot_ in acesas and acesas[rot_]:
            a, b, c = acesas[rot_]
            m = tinta(a or cor, brilho=b, forca_luz=c)
        elif tipo == "Neon":
            m = tinta(cor, brilho=3.2 if LAMPADAS.match(rot_) else 1.15, forca_luz=2.4 if LAMPADAS.match(rot_) else 1.4)
        elif neve and peca in neve:
            m = tinta(neve[peca], "neve")
        else:
            m = tinta(cor, jeito or tintas.jeito_de(nome, rot_, tipo), alfa=alfa)
        o.material_slots[i].link = "OBJECT"
        o.material_slots[i].material = m
    return o


def _modelos(d, vista, corta, cheias, sem, lingua, letreiro, neve, arco):
    with open(os.path.join(ART, "blender", "out", "models.json")) as f:
        medidas = {m["name"]: m for m in json.load(f)}
    objs = {}
    for s in d["swaps"]:
        nome = s["name"]
        md = medidas.get(nome)
        if md is None:
            continue
        k = s["scale"] if isinstance(s["scale"], (list, tuple)) else (s["scale"],) * 3
        lo, hi = np.array(md["min"]) * k, np.array(md["max"]) * k
        raio = float(np.linalg.norm(hi - lo)) / 2
        meio = Vector(tuple((lo + hi) / 2))
        g = _pose({**s, "scale": 1})
        centro = CI @ (g @ (C @ meio))
        fora = sem(*s["pos"], nome) if sem else None  # True = o modelo inteiro; um conjunto = só estes rótulos dele
        if fora is True:
            continue
        px = vista.ve(tuple(centro), raio)
        if px < corta:
            continue
        acesas = None
        if s.get("glow") and not s.get("sign"):
            j = janela(*s["pos"])
            if j:
                acesas = {r: (j, 1.25, 1.8) for r in s["glow"].split(",")}
        elif s.get("glow") and nome != "ArcoBairro":
            acesas = {r: (None, 3.2, 2.6) if LAMPADAS.match(r) else (None, 0.95, 1.1) for r in s["glow"].split(",")}
        if nome == "ArcoBairro":
            o = _letreiro(s, lingua, letreiro, arco)
        else:
            cheia = nome in cheias and px > 60
            o = modelo(nome, s["pos"], s.get("yaw", 0), s["scale"], cheia, s.get("colors"), s.get("alphas"), acesas, s.get("moves"), s.get("snow"),
                       s.get("rot"), s.get("tilt") or 0, sem=fora or ())
        o["px"] = px
        objs.setdefault(nome, []).append(o)
    return objs


# ---------------------------------------------------------------------------------------------------------------------
# o letreiro
# ---------------------------------------------------------------------------------------------------------------------

# a cara acesa: (a cor na beirada, o quanto a câmera vê ali, a cor no meio do traço, o quanto a câmera vê ali)
LETRAS = {"FFD438": ((255, 164, 18), 0.88, (255, 220, 66), 1.40), "FFFAF0": ((255, 184, 112), 0.82, (255, 238, 206), 1.26)}


def _mapa_letras(d, slots, px=36):
    """A luz dentro da letra de acrílico: cheia no meio do traço e mais fraca na beirada. Uma imagem no plano do letreiro (z do jogo, altura)."""
    t = d["t"][np.isin(d["q"], slots)]
    v = d["v"]
    a, b = -v[:, 1], v[:, 2]  # a direita de quem lê (z do Roblox) e a altura
    x0, x1, y0, y1 = a[t].min() - 1, a[t].max() + 1, b[t].min() - 1, b[t].max() + 1
    w, h = int((x1 - x0) * px), int((y1 - y0) * px)
    im = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(im)
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n = n[:, 0] / np.maximum(np.linalg.norm(n, axis=1), 1e-9)
    for tri in t[n < -0.2]:  # só a cara (olha para o -X)
        dr.polygon([((a[i] - x0) * px, (y1 - b[i]) * px) for i in tri], fill=255)
    m = np.asarray(im, np.float32) / 255
    s = np.asarray(im.filter(ImageFilter.GaussianBlur(px * 0.42)), np.float32) / 255
    g = np.clip((s - 0.45) / 0.5, 0, 1) * m
    g = np.maximum(g, np.asarray(Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)), np.float32) / 255 * (1 - m))
    c = os.path.join(TMP, f"letras_luz_{os.getpid()}.png")  # duas oficinas ao mesmo tempo não trocam o desenho uma da outra
    Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).save(c)
    return c, (x0, x1, y0, y1)


def _acrilico(luz, vidro, mapa_, caixa, estado):
    """A cara da letra: acrílico com lâmpada dentro. aceso: a cor cheia no meio do traço, mais funda na beirada; apagado: o vidro escuro."""
    m, t = tintas._novo(f"letra {vidro} {estado}")
    if estado == "apagado":
        base = e.lin(e.hexa(vidro))
        b = no(t, "BsdfPrincipled", Base_Color=tuple(k * 0.22 for k in base[:3]) + (1,), Roughness=0.16, Coat_Weight=1.0, Coat_Roughness=0.05)
        tintas._fecha(t, b.outputs[0])
        return m
    co = no(t, "SeparateXYZ", _0=no(t, "TexCoord").outputs["Object"])
    x0, x1, y0, y1 = caixa
    u = conta(t, "DIVIDE", conta(t, "SUBTRACT", conta(t, "MULTIPLY", co.outputs[1], -1.0), x0), x1 - x0)
    v = conta(t, "DIVIDE", conta(t, "SUBTRACT", co.outputs[2], y0), y1 - y0)
    im = t.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(mapa_, check_existing=True)
    im.image.colorspace_settings.name = "Non-Color"
    im.extension = "EXTEND"
    t.links.new(no(t, "CombineXYZ", X=u, Y=v).outputs[0], im.inputs[0])
    lampada = conta(t, "ADD", 0.84, conta(t, "MULTIPLY", tintas._ruido(t, 0.55, 1), 0.32))  # as lâmpadas de dentro: uma pontinha mais forte aqui e ali
    beira, fb, meio, fm = luz
    forca = conta(t, "MULTIPLY", conta(t, "ADD", fb, conta(t, "MULTIPLY", im.outputs[0], fm - fb)), lampada)
    cor = mistura(t, im.outputs[0], e.lin(beira), e.lin(meio))
    raio = no(t, "LightPath").outputs["Is Camera Ray"]
    forca = conta(t, "ADD", conta(t, "MULTIPLY", forca, raio), conta(t, "MULTIPLY", conta(t, "SUBTRACT", 1.0, raio), 2.6))
    luz = no(t, "Emission", Color=cor, Strength=forca)
    b = no(t, "BsdfPrincipled", Base_Color=tuple(k * 0.10 for k in e.lin(e.hexa(vidro))[:3]) + (1,), Roughness=0.2, Coat_Weight=1.0, Coat_Roughness=0.06)
    tintas._fecha(t, no(t, "AddShader", _0=luz.outputs[0], _1=b.outputs[0]).outputs[0])
    return m


def _separa_nome(d):
    """No letreiro, o nome do bairro (na placa de baixo) sai do rótulo do nome do jogo: ele é pintado, não acende."""
    nomes, q = list(d["nomes"]), d["q"].copy()
    alt = d["v"][d["t"]].mean(axis=1)[:, 2]
    for i, (rot, h, tipo, peca) in enumerate(list(nomes)):
        if rot.startswith("Nome"):
            baixo = (q == i) & (alt < 17.7)
            if baixo.any():
                nomes.append((rot.replace("Nome", "Bairro"), h, tipo, peca))
                q[baixo] = len(nomes) - 1
    return {**d, "q": q, "nomes": nomes}


# na capa o letreiro só diz o nome do jogo: a placa do bairro sai
SO_NOME = ("Boteco", "Pincel", "Um", "Tampinha", "Corda", "BairroPt", "BairroEn")


def _letreiro(s, lingua, estado, arco=None):
    """O letreiro da praça (malha cheia), com o nome na língua pedida: estado 'aceso', 'apagado' ou 'pintado' (sem luz e sem vidro).
    arco: {"sem": rótulos que saem, "move": (x, y, z) a mais no lugar dele}."""
    lado, outro = ("Pt", "En") if lingua == "pt" else ("En", "Pt")
    arco = arco or {}
    fora = {"Nome" + outro, "Bairro" + outro, *arco.get("sem", ())}
    d = malhas.tira(_separa_nome(malhas.cru("ArcoBairro", True)), lambda r: r in fora)
    me = malhas.monta("ArcoBairro", d)
    for _ in d["nomes"]:
        me.materials.append(None)
    o = bpy.data.objects.new("ArcoBairro", me)
    o.matrix_world = Matrix.Translation(P(*arco.get("move", (0, 0, 0)))) @ _pose(s)
    bpy.context.scene.collection.objects.link(o)
    caras = [i for i, (r, h, *_x) in enumerate(d["nomes"]) if r == "Nome" + lado and h in LETRAS]
    _NOME.update(o=o, nomes=d["nomes"], lado=lado, caras=caras, luz=_mapa_letras(d, caras))
    acende(estado)
    return o


_NOME = {}  # o letreiro que está na cena
GROSSURA = ("E26818", "E23E3A")  # a cor do lado das letras


def acende(estado):
    """Troca o nome do letreiro que está na cena para 'aceso', 'apagado' ou 'pintado'; o resto dele não muda."""
    o, lado, caras, (mp, caixa) = _NOME["o"], _NOME["lado"], _NOME["caras"], _NOME["luz"]
    for i, (rot, h, tipo, _p) in enumerate(_NOME["nomes"]):
        if i in caras and estado != "pintado":
            m = _acrilico(LETRAS[h], h, mp, caixa, estado)
        elif rot == "Nome" + lado and h in GROSSURA:  # a luz vaza pela grossura da letra
            m = tinta(h, brilho=0.55, forca_luz=0.8) if estado == "aceso" else tinta(tuple(int(k * 0.34) for k in e.hexa(h)), "pintado")
        elif rot == "Nome" + lado and h == "181E3E":
            m = tinta(h, "pintado")
        elif rot == "Bairro" + lado:
            m = tinta(h, "fosco")
        else:
            m = tinta(h, tintas.jeito_de("ArcoBairro", rot, tipo))
        o.material_slots[i].link = "OBJECT"
        o.material_slots[i].material = m


def letras(lingua, lugar, yaw=0.0, k=1.0, estado="aceso", luz=1.0, tomba=0.0):
    """Só as letras 3D do nome (com a chapa azul atrás), as mesmas do letreiro, em pé em `lugar`: o meio de baixo delas, na face de trás. yaw 0 = lidas de quem
    olha para o +X, como na praça; -90 = de quem olha para o +Z. k: 1 = o tamanho da praça (48 studs de largura); luz: a que elas jogam na parede."""
    lado = "Pt" if lingua == "pt" else "En"
    d = malhas.tira(_separa_nome(malhas.cru("ArcoBairro", True)), lambda r: r != "Nome" + lado)
    me = malhas.monta("Letras", d)
    for _ in d["nomes"]:
        me.materials.append(None)
    v = d["v"][np.unique(d["t"])]
    lo, hi = v.min(axis=0), v.max(axis=0)
    o = bpy.data.objects.new("Letras", me)
    vira = Matrix.Translation(P(*lugar)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(tomba), 4, "Y")
    o.matrix_world = vira @ Matrix.Scale(k * 37 / 26, 4) @ Matrix.Translation((-hi[0], -(lo[1] + hi[1]) / 2, -lo[2]))
    bpy.context.scene.collection.objects.link(o)
    caras = [i for i, (r, h, *_x) in enumerate(d["nomes"]) if h in LETRAS]
    _NOME.update(o=o, nomes=d["nomes"], lado=lado, caras=caras, luz=_mapa_letras(d, caras))
    acende(estado)
    if luz:
        for (x, y, z), larg, alt, energia, cor in (((-5.6, 14.0, -6.5), 34, 6, 900, (255, 190, 70)), ((-6.0, 4.5, 1.5), 44, 7, 1100, (255, 214, 160))):
            a, b = (CI @ (vira @ (P(q * k, y * k, z * k))) for q in (x, -0.5))
            painel(tuple(a), tuple(b), energia * luz * k * k, cor, larg * k, alt * k)
    return o


def letras_na_foto(tamanho, chapa=False):
    """Os triângulos das letras do nome (a cara e a grossura; chapa: e a chapa azul de trás) na foto, em pixels: [(3, 2), ...]."""
    o, lado = _NOME["o"], _NOME["lado"]
    quais = [i for i, (r, h, *_x) in enumerate(_NOME["nomes"]) if r == "Nome" + lado and (chapa or h in LETRAS or h in GROSSURA)]
    me = o.data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    q = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", q)
    t = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", t)
    cam = bpy.context.scene.camera
    m = np.array(cam.matrix_world.inverted() @ o.matrix_world)
    p = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    foco = cam.data.lens / cam.data.sensor_height * tamanho[1]
    xy = np.column_stack([tamanho[0] / 2 + foco * p[:, 0] / -p[:, 2], tamanho[1] / 2 - foco * p[:, 1] / -p[:, 2]])
    return xy[t.reshape(-1, 3)[np.isin(q, quais)]]


# ---------------------------------------------------------------------------------------------------------------------
# os escritos
# ---------------------------------------------------------------------------------------------------------------------

def _fonte(n, px):
    nome = FONTES.get(n, "LilitaOne-Regular")
    for pasta in (os.path.join(ART, "blender", "fontes"), HERE):
        if os.path.exists(os.path.join(pasta, nome + ".ttf")):
            return ImageFont.truetype(os.path.join(pasta, nome + ".ttf"), px)
    raise FileNotFoundError(nome)


def _desenha(t):
    """O escrito numa imagem transparente (as contas do textMesh do main.js)."""
    ppu = min(150, 3000 / max(t["w"], t["h"]))
    w, h = max(32, round(t["w"] * ppu)), max(16, round(t["h"] * ppu))
    im = Image.new("RGBA", (w, h), (*hex_int(t["color"]), 0))
    d = ImageDraw.Draw(im)
    if t.get("bg") is not None:
        d.rounded_rectangle((0, 0, w - 1, h - 1), min((t.get("radius") or 0) * ppu, w / 2, h / 2), fill=(*hex_int(t["bg"]), 255),
                            outline=(*hex_int(t["stroke"]), 255) if t.get("stroke") is not None else None, width=max(1, int((t.get("strokeW") or 0) * ppu)))
    linhas = (t.get("text") or "").split("\n")
    tam = h * 0.86 / (1 + (len(linhas) - 1) * 1.05)
    f = _fonte(t.get("font"), int(tam))
    larg = max(f.getlength(q) for q in linhas)
    if larg > w * 0.94:
        tam *= w * 0.94 / larg
        f = _fonte(t.get("font"), max(4, int(tam)))
    for i, q in enumerate(linhas):
        y = h / 2 + (i - (len(linhas) - 1) / 2) * tam * 1.05
        d.text((w / 2, y), q, font=f, fill=(*hex_int(t["color"]), 255), anchor="mm")
    return im


def escrito(t, luz=None):
    """Põe um escrito do JSON na cena. luz: o brilho (as telas); None: tinta, que pega a luz da cena."""
    pasta = os.path.join(TMP, "escritos")
    os.makedirs(pasta, exist_ok=True)
    chave = re.sub(r"\W+", "_", f"{t['text']}_{t['color']}_{t['w']}_{t['h']}_{t.get('font')}")[:90]
    p = os.path.join(pasta, chave + ".png")
    _desenha(t).save(p)
    m, a = tintas._novo(f"escrito {chave}")
    im = a.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images.load(p, check_existing=True)
    im.extension = "CLIP"
    if luz:
        sh = no(a, "Emission", Color=im.outputs[0], Strength=luz).outputs[0]
    else:
        sh = no(a, "BsdfPrincipled", Base_Color=im.outputs[0], Roughness=0.7).outputs[0]
    tintas._fecha(a, no(a, "MixShader", _0=im.outputs[1], _1=no(a, "BsdfTransparent").outputs[0], _2=sh).outputs[0])
    o = placa("escrito " + (t.get("key") or t["text"][:12]), t["c"], t["u"], t["v"], t["w"], t["h"], m, 0.02 + 0.004 * (t.get("layer") or 0))
    o.visible_shadow = o.visible_glossy = False
    return o


TELAS = re.compile("RANKING|RACE")


def _escritos(d, vista, relogio, sem, arco):
    objs = []
    for t in d["texts"]:
        txt = t.get("text")
        if not txt or t.get("key") == "RANKING_LOADING":
            continue
        if arco and arco.get("selo") and t.get("key") == "ARCH1_NOTE":  # o bilhete pregado no letreiro vira o selo
            objs.append(escrito({**t, "text": arco["selo"], "c": [a + b for a, b in zip(t["c"], arco.get("move", (0, 0, 0)))], "h": t["h"] * 0.86}))
            continue
        if t.get("key") is None and txt == "0:00":
            t = {**t, "text": relogio}
        n = np.cross(t["u"], t["v"])
        if (vista.o - np.array(t["c"])) @ n <= 0 or vista.ve(t["c"], max(t["w"], t["h"]) / 2) < 14 or sem and sem(*t["c"], "texto"):
            continue
        luz = 1.0 if TELAS.search(t.get("key") or "") or txt == "0:00" or t.get("bg") is not None else None
        objs.append(escrito(t, luz))
    return objs


# ---------------------------------------------------------------------------------------------------------------------
# as luzes
# ---------------------------------------------------------------------------------------------------------------------

def _lampadas(d, vista, alcance, forca, sem):
    """As luzes dos postes e das lojas acesas: o brilho e o alcance do jogo viram uma lâmpada de verdade."""
    objs = []
    for x, y, z, cor, longe, brilho, *_so_noite in d["lights"]:
        if math.dist((x, y, z), vista.o) > alcance or vista.ve((x, y, z), longe) <= 0 or sem and sem(x, y, z, "luz"):
            continue
        energia = 4 * math.pi ** 2 * (longe * 0.33) ** 2 * 0.5 * brilho * forca
        o = e.lampada(P(x, y, z), energia, hex_int(cor), 0.45)
        o["jogo"] = 1
        objs.append(o)
    return objs


def lampada(pos, energia, cor=(255, 210, 150), raio=0.4):
    return e.lampada(P(*pos), energia, cor, raio)


def painel(pos, alvo, energia, cor=(255, 255, 255), lado=2.0, alto=None, so=None, menos=None):
    """Luz quadrada (ou retangular) macia, nas coordenadas do Roblox; ninguém vê a luz, só o que ela ilumina. menos: quem ela não ilumina."""
    o = e.painel(P(*pos), P(*alvo), energia, cor, lado, so)
    o.visible_glossy = False  # nada de quadrado branco no vidro
    if alto:
        o.data.shape, o.data.size_y = "RECTANGLE", alto
    if menos:
        c = bpy.data.collections.new("Menos")
        for q in menos:
            c.objects.link(q)
        o.light_linking.receiver_collection = c
        for q in c.collection_objects:
            q.light_linking.link_state = "EXCLUDE"
    return o


def sol(rumo, energia, cor=(255, 170, 96), abertura=3.0):
    """O sol vindo da direção `rumo` (Roblox)."""
    return e.sol(P(*rumo), energia, cor, abertura)


# ---------------------------------------------------------------------------------------------------------------------
# o céu, as nuvens e a lua
# ---------------------------------------------------------------------------------------------------------------------

def _ceu(ambiente):
    w = bpy.data.worlds.new("Tarde")
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    cor = tintas.ceu_no(t, no(t, "TexCoord").outputs["Generated"])
    raio = no(t, "LightPath").outputs["Is Camera Ray"]
    # o que ilumina é o mesmo céu, um pouco mais violeta e com a força pedida
    luz = mistura(t, 0.35, cor, (*e.lin((150, 120, 235))[:3], 1))
    a = no(t, "Background", Color=luz, Strength=ambiente)
    b = no(t, "Background", Color=cor, Strength=1.0)
    m = no(t, "MixShader", _0=raio, _1=a.outputs[0], _2=b.outputs[0])
    t.links.new(m.outputs[0], t.nodes.new("ShaderNodeOutputWorld").inputs[0])


# as nuvens do art/ceu/make.py: (azimute em graus a partir do -Z para o +X, elevação do chão da nuvem, largura em graus, semente)
NUVENS = [(8, 15, 26, 1), (46, 24, 15, 2), (78, 11, 22, 3), (118, 28, 13, 4), (150, 14, 25, 5), (190, 22, 17, 6), (226, 12, 24, 7), (262, 30, 14, 8),
          (298, 16, 27, 9), (336, 26, 16, 10), (30, 6, 9, 11), (100, 5, 8, 12), (170, 6, 9, 13), (244, 5, 8, 14), (318, 6, 9, 15)]


def _nuvem_mat():
    m, t = tintas._novo("nuvem")
    geo = no(t, "NewGeometry")
    # de cima e do lado do sol: creme; embaixo: lilás. A luz é pintada (o desenho do céu do jogo), a forma é de verdade
    s = Vector((0.35, 0.25, 1.0)).normalized()
    claro = conta(t, "ADD", conta(t, "MULTIPLY", no(t, "VectorMath", "DOT_PRODUCT", _0=geo.outputs["Normal"], _1=tuple(s)).outputs[1], 0.5), 0.5)
    claro = conta(t, "ADD", claro, conta(t, "MULTIPLY", conta(t, "SUBTRACT", tintas._ruido(t, 0.02, 4), 0.5), 0.22))
    f = faixa(t, claro, 0.24, 0.80)
    cor = mistura(t, f, (*e.lin((196, 128, 206))[:3], 1), (*e.lin((255, 226, 214))[:3], 1))
    beira = no(t, "LayerWeight", Blend=0.35).outputs[1]
    cor = mistura(t, conta(t, "MULTIPLY", beira, 0.35), cor, (*e.lin((255, 196, 176))[:3], 1))
    tintas._fecha(t, no(t, "Emission", Color=cor, Strength=0.93).outputs[0], False)
    return m


def nuvens(olho, quais=None, longe=2600.0, sobe=0.0):
    """As nuvens do céu do jogo, em 3D: as mesmas bolas, no mesmo lugar, fundidas numa massa só."""
    mat, objs = _nuvem_mat(), []
    for k, (az, el, larg, sem) in enumerate(NUVENS):
        if quais is not None and k not in quais:
            continue
        w = math.radians(larg) * longe
        rng = np.random.default_rng(sem)
        vira = rng.random() < 0.5
        corpo = 0.15 + 0.02 * rng.random()
        bolas = [((-x if vira else x) + rng.uniform(-.03, .03), y + rng.uniform(-.03, .03), 0.0, r * rng.uniform(.9, 1.12))
                 for x, y, r in ((-0.30, 0.13, 0.15), (-0.06, 0.25, 0.22), (0.19, 0.19, 0.18), (0.37, 0.08, 0.12))]
        bolas += [(x, 0.0, 0.0, corpo) for x in np.linspace(-0.34, 0.34, 7)]
        for x, y, _z, r in list(bolas[:4]):  # as de trás e as da frente, menores: a massa ganha fundura e gomos
            for lado in (-1, 1):
                bolas.append((x + rng.uniform(-.1, .1), max(0.02, y * rng.uniform(.45, .9)), lado * r * rng.uniform(.5, .8), r * rng.uniform(.55, .75)))
        bolas += [(x + rng.uniform(-.03, .03), y + r * rng.uniform(.55, .8), rng.uniform(-.05, .05), r * rng.uniform(.34, .5)) for x, y, _z, r in bolas[:4]]
        mb = bpy.data.metaballs.new("nuvem")
        mb.resolution = mb.render_resolution = 0.030
        mb.threshold = 0.25
        for x, y, z, r in bolas:
            b = mb.elements.new()
            b.co, b.radius, b.stiffness = (x, z, y), r * 1.42, 2.0
        o = bpy.data.objects.new("nuvem", mb)
        bpy.context.scene.collection.objects.link(o)
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(o)
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)
        v[:, 2] = np.where(v[:, 2] < 0, v[:, 2] * 0.45, v[:, 2])  # o chão da nuvem é chato
        me.vertices.foreach_set("co", v.ravel())
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.clear()
        me.materials.append(mat)
        a, h = math.radians(az), math.radians(el + sobe) + corpo * math.radians(larg) * 0.5
        c = Vector((math.cos(h) * math.sin(a), math.cos(h) * math.cos(a), math.sin(h))) * longe  # já no Blender: -Z do jogo é +Y
        o = bpy.data.objects.new("nuvem", me)
        o.matrix_world = Matrix.Translation(P(*olho) + c) @ Matrix.Rotation(-a, 4, "Z") @ Matrix.Scale(w, 4)
        for s in o.modifiers:
            o.modifiers.remove(s)
        o.modifiers.new("macia", "SMOOTH").iterations = 6
        o.visible_shadow = o.visible_diffuse = False
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    return objs


def lua(olho, rumo=None, graus=23.0, forca=1.0, longe=7000.0):
    """A lua do jogo (art/ceu/lua.py), do tamanho dela, somada no céu."""
    r = P(*(rumo or (0.945, 0.0993, 0.313))).normalized()  # Lighting:GetMoonDirection às 18h25
    lado = 2 * longe * math.tan(math.radians(graus / 2))
    m, t = tintas._novo("lua")
    im = t.nodes.new("ShaderNodeTexImage")
    im.image = _imagem(os.path.join(ART, "ceu", "lua.png"))
    luz = no(t, "Emission", Color=im.outputs[0], Strength=conta(t, "MULTIPLY", im.outputs[1], forca))
    tintas._fecha(t, no(t, "AddShader", _0=luz.outputs[0], _1=no(t, "BsdfTransparent").outputs[0]).outputs[0], False)
    x = r.cross(Vector((0, 0, 1))).normalized()
    y = x.cross(r)
    c = P(*olho) + r * longe
    cantos = [c + x * a * lado / 2 + y * b * lado / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    o = e.objeto("lua", cantos, [(0, 1, 2, 3)], m, liso=False, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


# ---------------------------------------------------------------------------------------------------------------------
# montar
# ---------------------------------------------------------------------------------------------------------------------

def camera(olho, mira, campo=70.0, giro=0.0, foco=None, borrao=0.0, altura=1080):
    """A câmera do Roblox (campo vertical em graus). foco: (x, y, z) nítido; borrao: o tamanho em pixels do desfoque no infinito, numa foto de `altura`."""
    o = e.camera(P(*olho), P(*mira), 50, giro)
    c = o.data
    c.sensor_fit, c.sensor_height = "VERTICAL", 24.0
    c.lens = 12.0 / math.tan(math.radians(campo / 2))
    c.clip_start, c.clip_end = 0.1, 20000
    if foco is not None and borrao > 0:
        d = (P(*foco) - P(*olho)).length
        px = altura / 2 / math.tan(math.radians(campo / 2))
        raio = borrao * d / (2 * px)
        c.dof.use_dof, c.dof.focus_distance = True, d
        c.dof.aperture_fstop = c.lens * 1e-3 / (2 * raio)
    return o


def abre():
    """Cena nova, com tudo o que estas partes guardam esquecido."""
    e.nova_cena()
    malhas.esquece()
    tintas.esquece()
    _CHAOS.clear()


def monta(arq, olho, mira, campo=70.0, tamanho=(1920, 1080), x=(-80, 900), z=(-260, 260), cheias=CHEIAS, lingua="pt", letreiro="aceso", corta=3.0, sem=None,
          relogio="2:30", ambiente=0.6, postes=2.5, alcance=330.0, com_lua=True, com_nuvens=True, arco=None):
    """Monta o pedaço do mapa que a câmera vê. corta: o que ficar menor que isso (em pixels) não entra. sem(x, y, z, nome): tira o que devolver True
    (num modelo, um conjunto de rótulos tira só essas peças dele).
    arco: o que muda no letreiro da praça ({"sem", "move", "selo"})."""
    with open(arq if os.path.isabs(arq) else os.path.join(DADOS, arq)) as f:
        d = json.load(f)
    neve = os.path.basename(arq).startswith("n")
    abre()
    v = Vista(olho, mira, campo, tamanho)

    def fora(px, py, pz, nome):
        tira = sem is not None and sem(px, py, pz, nome)
        if tira is True:
            return True
        longe = not (x[0] <= px <= x[1] and z[0] <= pz <= z[1])
        return longe and nome != "texto" and not nome.startswith(("Montanha", "Morro", "Vulcao", "Predio", "Torre")) or tira

    escondidas = {s["model"] for s in d["swaps"]}
    out = _modelos(d, v, corta, set(cheias) | {"ArcoBairro"}, fora, lingua, letreiro, neve, arco)
    out["blocos"] = _partes(d, escondidas, v, corta, (lambda a, b, c, p: sem(a, b, c, p)) if sem else None)
    out["terreno"] = _terreno(d, (x[0] - 60, x[1] + 500), (z[0] - 300, z[1] + 300))
    out["chaos"] = _chaos(d, v, x, (z[0] - 100, z[1] + 100), neve)
    out["escritos"] = _escritos(d, v, relogio, fora, arco)
    out["lampadas"] = _lampadas(d, v, alcance, postes, sem)
    _ceu(ambiente)
    if com_nuvens:
        out["nuvens"] = nuvens(olho)
    if com_lua:
        out["lua"] = [lua(olho)]
    out["dados"], out["vista"] = d, v
    return out


def quantos():
    n = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH")
    return f"{len(bpy.context.scene.objects)} objetos, {n / 1e6:.2f} mi faces, {len(bpy.data.materials)} tintas"


PROVA = dict(olho=(10, 3.4, -3.5), mira=(46, 19.5, 0.6), campo=70.0)


def luz_do_letreiro(m, forca=1.0, move=(0, 0, 0), pes=1.0):
    """A luz que a letra acesa joga nas tábuas, no cachorro e na chapa (forca; 0 = letras apagadas) e as duas lâmpadas de baixo que lavam a madeira (pes)."""
    a, b, c = move
    if forca:
        painel((38.6 + a, 40.5 + b, -7 + c), (43.5 + a, 40.5 + b, -7 + c), 900 * forca, (255, 190, 70), 34, 6)
        painel((38.2 + a, 31.0 + b, 1 + c), (43.5 + a, 31.0 + b, 1 + c), 1100 * forca, (255, 214, 160), 44, 7)
    for z_ in (-27, 27) if pes else ():
        painel((33 + a, 2.5, z_ + c), (46 + a, 30 + b, z_ * 0.72 + c), 2600 * pes, (255, 176, 98), 3)
    return m["ArcoBairro"][0]


def prova(caminho, tamanho=(2048, 876), amostras=128, lingua="pt", letreiro="aceso", arq="d.json"):
    import revela

    malhas.prepara(CHEIAS)
    m = monta(arq, tamanho=tamanho, lingua=lingua, letreiro=letreiro, x=(-10, 1100), z=(-230, 230), **PROVA)
    luz_do_letreiro(m)
    sol((0.80, 0.20, -0.56), 3.6, (255, 150, 80), 4)
    camera(**PROVA)
    print(quantos(), flush=True)
    revela.foto(caminho, tamanho, amostras)


if __name__ == "__main__":
    if "prova" in sys.argv:
        rapida = "--rapida" in sys.argv
        prova(sys.argv[-1] if sys.argv[-1].endswith(".png") else os.path.join(TMP, "prova.png"), (1024, 438) if rapida else (2048, 876), 24 if rapida else 128)
