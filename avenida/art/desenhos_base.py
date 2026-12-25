"""
A oficina dos desenhos da senha do dia, do cartão do ladrão e da quadrilha: a turma (o pombo, a capivara, o tatu, o gato, o porco, o fantasma)
e as coisas (coxinha, pastel, chave, colher, máscara, nota, diamante, coroa, raio, sol, fogo, caveira) em 3D, lisas e gordinhas, para virar
figurinha. São só imagem: não viram modelo do mapa. Quem usa: desenhos_senha.py, desenhos_cartoes.py, desenhos_quadrilha.py e
desenhos_icones.py. Quem fotografa, com o contorno escuro do jogo, é o icones_base.render.

Aqui tudo é desenhado de frente para quem olha: +X é a direita, +Y é para cima e +Z vem na direção de quem olha.
"""
import contextlib
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))

import icones_base as base  # noqa: E402  (o bpy antes)
import bmesh  # noqa: E402
import bpy  # noqa: E402
import lowpoly as lp  # noqa: E402
import numpy as np  # noqa: E402
from Bichinhos import aim, on_ball  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402

C = lp.rgb
TINTA, NOITE = C(20, 22, 48), C(40, 44, 84)
BRANCO, CREME, GELO = C(250, 251, 255), C(255, 240, 206), C(214, 226, 250)
OURO, OURO_CLARO, OURO_ESCURO = C(255, 186, 26), C(255, 224, 104), C(214, 132, 10)
VERMELHO, VINHO = C(232, 36, 56), C(150, 18, 48)
ACO, ACO_CLARO, ACO_ESCURO = C(190, 204, 232), C(236, 242, 255), C(122, 138, 178)
ROSA, ROSA_CLARO, ROSA_ESCURO = C(255, 146, 172), C(255, 192, 208), C(226, 92, 128)
NEON = {"material": "Neon"}


class Figura(lp.Model):
    """Um modelo no quadro de quem olha. `em` põe o que vier dentro dele num lugar; `morde` tira bocados de uma peça e mostra o recheio."""

    def __init__(self, nome, vista=(0, 0.1, 1)):
        super().__init__(nome, limit=10 ** 9, view=(-vista[0], vista[1], -vista[2]), sharp=math.radians(50))
        self.onde = Matrix.Rotation(math.pi, 4, "Y")
        self.mordidas = []

    @contextlib.contextmanager
    def em(self, pos=(0, 0, 0), rot=(0, 0, 0), escala=1.0):
        antes = self.onde
        s = (escala,) * 3 if isinstance(escala, (int, float)) else escala
        self.onde = antes @ lp.place(pos, rot, s)
        yield self
        self.onde = antes

    def add(self, label, color, builder, matrix=None, material="", **kw):
        super().add(label, color, builder, self.onde @ (matrix or Matrix.Identity(4)), material, **kw)

    def fofo(self, label, cor, fora, r=0.3, pos=(0, 0, 0), rot=(0, 0, 0), material="", **kw):
        self.add(label, cor, shape_fofo, lp.place(pos, rot), material, fora=fora, r=r, **kw)

    def morde(self, label, bocados, recheio):
        """bocados: [(centro, raio)] das bolas que tiram um pedaço das peças de `label`; o corte fica da cor do recheio."""
        self.own.add(label)
        self.mordidas.append((label, [(self.onde @ Vector(c), r) for c, r in bocados], recheio))

    def realize(self):
        objetos = super().realize()
        for n, (label, bocados, recheio) in enumerate(self.mordidas):
            bm = bmesh.new()
            for c, r in bocados:
                bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=r, matrix=lp.ROBLOX_TO_BLENDER @ Matrix.Translation(c))
            malha = bpy.data.meshes.new(f"Mordida{n}")
            bm.to_mesh(malha)
            bm.free()
            malha.shade_smooth()
            malha.materials.append(lp.make_material(f"Recheio{n}", recheio, ""))
            corta = bpy.data.objects.new(f"Mordida{n}", malha)
            bpy.context.scene.collection.objects.link(corta)
            corta.hide_render = True
            for o in objetos:
                if o.name.split("_")[0] == label:
                    mod = o.modifiers.new("Mordida", "BOOLEAN")
                    mod.operation, mod.object, mod.solver, mod.material_mode, mod.use_self = "DIFFERENCE", corta, "EXACT", "TRANSFER", True
        return objetos


# ------------------------------------------------------------------------------------------------------------------ contornos (x, y)

def arredonda(pontos, raio, passos=6):
    """O polígono com as quinas redondas. raio: um só ou um por quina."""
    n, saida = len(pontos), []
    for i, p in enumerate(pontos):
        r = raio[i] if isinstance(raio, (list, tuple)) else raio
        a, b, c = Vector(pontos[i - 1]), Vector(p), Vector(pontos[(i + 1) % n])
        u, v = a - b, c - b
        t = min(r, u.length * 0.48, v.length * 0.48)
        if t < 1e-4:
            saida.append(tuple(b))
            continue
        p0, p2 = b + u.normalized() * t, b + v.normalized() * t
        saida += [tuple(p0 * (1 - k / passos) ** 2 + b * 2 * (k / passos) * (1 - k / passos) + p2 * (k / passos) ** 2) for k in range(passos + 1)]
    return saida


def curva(pontos, n=8, fechada=True):
    """Uma linha macia que passa por todos os pontos."""
    q, saida = len(pontos), []
    for i in range(q if fechada else q - 1):
        a, b, c, d = (Vector(pontos[(i + k) % q] if fechada else pontos[max(0, min(q - 1, i + k))]) for k in (-1, 0, 1, 2))
        for k in range(n):
            t = k / n
            saida.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return saida + ([] if fechada else [tuple(pontos[-1])])


def roda(r, n=40, c=(0, 0), oval=1.0, giro=0.0):
    return [(c[0] + r * math.cos(2 * math.pi * k / n + giro), c[1] + r * oval * math.sin(2 * math.pi * k / n + giro)) for k in range(n)]


def caixa(w, h, r):
    return arredonda([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, 8)


def estrela(r, dentro=0.5, pontas=5, macia=0.18):
    p = [((r if k % 2 == 0 else r * dentro) * math.sin(math.pi * k / pontas), (r if k % 2 == 0 else r * dentro) * math.cos(math.pi * k / pontas)) for k in range(2 * pontas)]
    return arredonda(p, r * macia)


def meia_lua(r, abre=0.0):
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(int(-abre), int(181 + abre), 4)]


def _espalha(volta, passo):
    saida = []
    for a, b in zip(volta, volta[1:] + volta[:1]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d < 1e-6:
            continue
        k = max(1, math.ceil(d / passo))
        saida += [(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k) for i in range(k)]
    return saida


def _longe(p, voltas):
    """A distância de cada ponto até o contorno, com sinal (positiva por dentro)."""
    p = np.asarray(p, float)
    perto, dentro = np.full(len(p), 1e9), np.zeros(len(p), bool)
    for v in voltas:
        a = np.asarray(v, float)
        b = np.roll(a, -1, axis=0)
        ab = b - a
        for i in range(0, len(p), 2000):
            q = p[i:i + 2000, None, :]
            t = np.clip(((q - a) * ab).sum(-1) / np.maximum((ab ** 2).sum(-1), 1e-12), 0, 1)
            perto[i:i + 2000] = np.minimum(perto[i:i + 2000], np.sqrt((((q - a) - t[..., None] * ab) ** 2).sum(-1)).min(1))
            cruza = ((a[:, 1] > q[..., 1]) != (b[:, 1] > q[..., 1])) & (q[..., 0] < (b[:, 0] - a[:, 0]) * (q[..., 1] - a[:, 1]) / np.where(np.abs(b[:, 1] - a[:, 1]) < 1e-12, 1e-12, b[:, 1] - a[:, 1]) + a[:, 0])
            dentro[i:i + 2000] ^= cruza.sum(1) % 2 == 1
    return np.where(dentro, perto, -perto)


def shape_fofo(bm, fora, r=0.3, alto=None, furos=(), passo=0.1, forma=None):
    """Um contorno estufado, como um balão ou uma almofada: a beirada sobe redonda até `r` para dentro e o meio é liso. alto: quanto sai (r).
    forma: (x, y) -> z, a curva da peça inteira (uma nota que ondula, uma máscara que abraça o rosto)."""
    alto = r if alto is None else alto
    voltas = [_espalha(list(v), passo) for v in (fora, *furos)]
    pontos = [p for v in voltas for p in v]
    n0 = len(pontos)
    niveis = [r * (1 - math.cos(math.radians(a))) for a in (12, 25, 40, 57, 75, 90)]
    cand = []
    for v in voltas:
        a = np.asarray(v, float)
        t = np.roll(a, -1, axis=0) - np.roll(a, 1, axis=0)
        n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        sinal = np.sign(_longe(a + n * 1e-3, voltas))
        for d in niveis:
            q = a + n * sinal[:, None] * d
            ok = np.abs(_longe(q, voltas) - d) < 0.04 * r + 1e-4
            cand += [tuple(x) for x in q[ok]]
    xs, ys = [p[0] for p in pontos], [p[1] for p in pontos]
    grade = [(min(xs) + passo * (i + 0.5 * (j % 2)), min(ys) + passo * 0.87 * j) for j in range(int((max(ys) - min(ys)) / passo / 0.87) + 2) for i in range(int((max(xs) - min(xs)) / passo) + 2)]
    fundo = _longe(grade, voltas)
    cand += [g for g, d in zip(grade, fundo) if d > min(0.5 * r, passo * 0.6)]
    malha, usados = {}, []
    celula = passo * 0.3
    for k, p in enumerate(pontos + cand):  # os da beirada entram sempre; os outros, se não encostam num que já está
        chave = (round(p[0] / celula), round(p[1] / celula))
        if k >= n0 and any((chave[0] + i, chave[1] + j) in malha for i in (-1, 0, 1) for j in (-1, 0, 1)):
            continue
        malha[chave] = 1
        usados.append(p)
    arestas, i = [], 0
    for v in voltas:
        arestas += [(i + k, i + (k + 1) % len(v)) for k in range(len(v))]
        i += len(v)
    vs, _, fs, *_ = delaunay_2d_cdt([Vector(p) for p in usados], arestas, [], 0, 1e-6)
    d = _longe([tuple(v) for v in vs], voltas)
    h = alto * np.sqrt(np.clip(1 - (1 - np.clip(d, 0, r) / r) ** 2, 0, 1))
    borda = d < 1e-4
    z = [forma(v[0], v[1]) if forma else 0.0 for v in vs]
    cima = [bm.verts.new((v[0], v[1], z[k] + h[k])) for k, v in enumerate(vs)]
    baixo = [cima[k] if borda[k] else bm.verts.new((v[0], v[1], z[k] - h[k])) for k, v in enumerate(vs)]
    meio = _longe([tuple(sum((Vector(vs[k]) for k in f), Vector((0, 0))) / len(f)) for f in fs], voltas)
    for f, m in zip(fs, meio):
        if m <= 0:
            continue
        a, b, c = (Vector(vs[k]) for k in f[:3])
        f = f if (b - a).cross(c - a) > 0 else f[::-1]
        for verts in ([cima[k] for k in f], [baixo[k] for k in reversed(f)]):
            if len(set(verts)) == 3 and not (all(borda[k] for k in f) and verts[0] in baixo and bm.faces.get(verts)):
                try:
                    bm.faces.new(verts)
                except ValueError:
                    pass
    soltos = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=soltos, context="VERTS")


def shape_torto(bm, perfil, desvio, seg=56):
    """Um torno que entorta: `perfil` = [(raio, y)] de baixo para cima; `desvio`(y) = (dx, dz), quanto o meio daquela volta anda."""
    voltas = []
    for r, y in perfil:
        dx, dz = desvio(y)
        voltas.append([bm.verts.new((dx + r * math.cos(2 * math.pi * k / seg), y, dz + r * math.sin(2 * math.pi * k / seg))) for k in range(seg)] if r > 1e-4 else [bm.verts.new((dx, y, dz))])
    for a, b in zip(voltas, voltas[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            q = [a[k % len(a)], a[j % len(a)], b[j % len(b)], b[k % len(b)]]
            q = list(dict.fromkeys(q))
            if len(q) >= 3:
                bm.faces.new(q)


def macio(perfil, n=6):
    """O perfil de um torno com a linha macia."""
    p = curva(perfil, n, fechada=False)
    return [(max(0.0, x), y) for x, y in p]


def shape_faixa(bm, c, h, y0, y1, fora=0.05, seg=56, n=5):
    """Uma cinta que abraça a bola (centro c, meios-eixos h) entre as alturas y0 e y1 (de -1 a 1): a máscara dos bichos. y0 e y1 podem ser
    contas do ângulo (0 = a frente)."""
    def linha(f, a):
        return f(a) if callable(f) else f
    voltas = []
    for i in range(-1, n + 2):
        t, sai = min(max(i, 0), n) / n, -0.03 if i in (-1, n + 1) else fora
        volta = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            y = linha(y0, a) + (linha(y1, a) - linha(y0, a)) * t
            r = math.sqrt(max(0, 1 - y * y))
            volta.append(bm.verts.new((c[0] + (h[0] * r + sai) * math.sin(a), c[1] + h[1] * y, c[2] + (h[2] * r + sai) * math.cos(a))))
        voltas.append(volta)
    for a, b in zip(voltas, voltas[1:]):
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))


# ------------------------------------------------------------------------------------------------------------------------ pedaços da turma

def olho(m, c, h, para, r, olha=(0, 0), cor=TINTA, branco=BRANCO, pupila=0.62, achata=0.45, brilho=True, giro=0):
    """Um olho grande na bola (c, h), na direção `para`: a bola branca meio enterrada, a pupila para onde `olha` (de -1 a 1) e o brilho."""
    p, n = on_ball(c, h, para, -r * 0.12)
    m.dome("Olho", branco, r, r * achata, pos=p, rot=aim(n), segments=36, rings=10)
    n = Vector(n)
    lado = Vector((0, 1, 0)).cross(n).normalized()
    cima = n.cross(lado)

    def sobre(a, b, sai):
        d = min(0.98, math.hypot(a, b))
        return Vector(p) + (lado * a + cima * b) * r + n * (r * achata * math.sqrt(1 - d * d) + sai)
    a, b = olha[0] * (1 - pupila) * 0.9, olha[1] * (1 - pupila) * 0.9
    inclina = (n + (lado * a + cima * b) * 0.9 * achata).normalized()
    m.dome("Pupila", cor, r * pupila, r * 0.14, pos=tuple(sobre(a, b, -r * 0.05)), rot=aim(inclina), segments=30, rings=6)
    if brilho:
        q = sobre(a - pupila * 0.34, b + pupila * 0.36, r * 0.08)
        m.dome("Brilho", BRANCO, r * pupila * 0.32, r * 0.07, pos=tuple(q), rot=aim(inclina), segments=18, rings=4, **NEON)
        q = sobre(a + pupila * 0.4, b - pupila * 0.38, r * 0.07)
        m.dome("Brilho", BRANCO, r * pupila * 0.15, r * 0.05, pos=tuple(q), rot=aim(inclina), segments=12, rings=3, **NEON)


def no_da_mascara(m, p, lado=1, cor=NOITE, tam=1.0):
    """O nó e as duas pontas da máscara voando para o lado."""
    x, y, z = p
    m.sphere("Mascara", cor, 0.2 * tam, p, segments=20, rings=12)
    for dy, comp, giro in ((0.16, 0.95, 24), (-0.2, 0.8, -26)):
        a = math.radians(giro)
        fim = (x + lado * comp * tam * math.cos(a), y + comp * tam * math.sin(a), z - 0.12 * tam)
        m.tube("Mascara", cor, [p, (x + lado * comp * 0.45 * tam, y + dy * 1.7 * tam, z), fim], [0.1 * tam, 0.17 * tam, 0.2 * tam], segments=14)


def risco_de_luz(m, pontos, r, material=NEON):
    """O brilho de brinquedo: um risco branco redondo por cima da peça."""
    m.tube("Luz", BRANCO, pontos, r, segments=12, **material)


def fotografa(m, caminho, tamanho=256, contorno=12):
    base.render(m, caminho, contorno)
    from PIL import Image
    im = Image.open(caminho).convert("RGBA")
    if tamanho != im.width:
        im = im.resize((tamanho, tamanho), Image.LANCZOS)
    im.save(caminho, optimize=True)
