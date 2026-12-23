"""
Estúdio da capa: o que as artes da página do jogo (capa.py) usam para montar as cenas no Blender como módulo Python (bpy 5.x, sem
janela). Só serve para foto: nada daqui vira modelo do jogo, então as formas são lisas e com muitos triângulos.

Coordenadas do Blender: X para a direita da foto, Z para cima e a frente dos bonecos para -Y (a câmera fica no -Y). Uma unidade é um
stud. Os modelos do mapa entram pelos FBX do jogo (modelo()), com a cor e o material do nome da peça, como o Roblox pinta.
"""
import math
import os
import random
import sys

import bpy  # antes do bmesh
import bmesh  # noqa: I001
from mathutils import Euler, Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = os.path.join(os.path.dirname(HERE), "blender")
FONTE = os.path.join(HERE, "Bangers-Regular.ttf")


# ---------------------------------------------------------------------------------------------------------------------
# cena, materiais e luz
# ---------------------------------------------------------------------------------------------------------------------

def nova_cena():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    _FBX.clear()
    return bpy.context.scene


def lin(cor):
    """(r, g, b) de 0 a 255 em sRGB -> (r, g, b, 1) linear."""
    def f(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (*(f(c) for c in cor), 1.0)


def hexa(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


_MATS = {}


def mat(cor, aspereza=0.5, metal=0.0, brilho=0.0, verniz=0.0, pele=0.0, relevo=0.0, grao=40.0, alfa=1.0, chave=None, cor_brilho=None):
    """Material pintado de uma cor. brilho: emissão. verniz: camada lisa por cima. pele: luz que atravessa. relevo/grao: a trama."""
    k = chave or (tuple(cor), aspereza, metal, brilho, verniz, pele, relevo, grao, alfa, cor_brilho)
    if k in _MATS:
        return _MATS[k]
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(cor)
    b.inputs["Roughness"].default_value = aspereza
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = verniz
    b.inputs["Coat Roughness"].default_value = 0.12
    b.inputs["Alpha"].default_value = alfa
    if brilho:
        b.inputs["Emission Color"].default_value = lin(cor_brilho or cor)
        b.inputs["Emission Strength"].default_value = brilho
    if pele:
        b.inputs["Subsurface Weight"].default_value = pele
        b.inputs["Subsurface Radius"].default_value = (0.25, 0.1, 0.06)
        b.inputs["Subsurface Scale"].default_value = 0.35
    if relevo:
        n, li = m.node_tree.nodes, m.node_tree.links
        coord, ruido, bump = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
        ruido.inputs["Scale"].default_value = grao
        ruido.inputs["Detail"].default_value = 3
        bump.inputs["Strength"].default_value = relevo
        bump.inputs["Distance"].default_value = 0.02
        li.new(coord.outputs["Object"], ruido.inputs["Vector"])
        li.new(ruido.outputs["Fac"], bump.inputs["Height"])
        li.new(bump.outputs["Normal"], b.inputs["Normal"])
    _MATS[k] = m
    return m


def listrado(cor_a, cor_b, passo, vivo=0.5, fase=0.0):
    """Camisa listrada: as listras seguem o atributo "s" (o comprimento ao longo do membro, tubo() e bloco() gravam)."""
    k = ("listras", cor_a, cor_b, passo, vivo, fase)
    if k in _MATS:
        return _MATS[k]
    m = mat(cor_a, 0.75, relevo=0.25, grao=60, chave=k)
    n, li = m.node_tree.nodes, m.node_tree.links
    at = n.new("ShaderNodeAttribute")
    at.attribute_name = "s"
    soma, div, frac, menor, mix = (n.new("ShaderNodeMath") for _ in range(5))
    soma.operation, div.operation, frac.operation, menor.operation = "ADD", "DIVIDE", "FRACT", "LESS_THAN"
    soma.inputs[1].default_value = fase + 100 * passo
    div.inputs[1].default_value = passo
    menor.inputs[1].default_value = vivo
    li.new(at.outputs["Fac"], soma.inputs[0])
    li.new(soma.outputs[0], div.inputs[0])
    li.new(div.outputs[0], frac.inputs[0])
    li.new(frac.outputs[0], menor.inputs[0])
    n.remove(mix)
    mix = n.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    li.new(menor.outputs[0], mix.inputs["Factor"])
    mix.inputs[6].default_value, mix.inputs[7].default_value = lin(cor_a), lin(cor_b)
    li.new(mix.outputs[2], n["Principled BSDF"].inputs["Base Color"])
    return m


def degrade(de, para, aspereza=0.25, verniz=1.0, brilho=0.0, corte=(0.2, 0.8)):
    """Tinta que muda de cor de baixo para cima da peça (as letras do logo)."""
    k = ("degrade", de, para, aspereza, verniz, brilho, corte)
    if k in _MATS:
        return _MATS[k]
    m = mat(de, aspereza, verniz=verniz, chave=k)
    n, li = m.node_tree.nodes, m.node_tree.links
    co, sep, rampa = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    for el, p, c in zip(rampa.color_ramp.elements, corte, (de, para)):
        el.position, el.color = p, lin(c)
    li.new(co.outputs["Generated"], sep.inputs[0])
    li.new(sep.outputs["Y"], rampa.inputs["Fac"])
    b = n["Principled BSDF"]
    li.new(rampa.outputs["Color"], b.inputs["Base Color"])
    if brilho:
        li.new(rampa.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = brilho
    return m


def imagem(caminho, aspereza=0.6, brilho=0.0):
    k = ("img", caminho, aspereza, brilho)
    if k in _MATS:
        return _MATS[k]
    m = mat((255, 255, 255), aspereza, chave=k)
    n, li = m.node_tree.nodes, m.node_tree.links
    t = n.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(caminho)
    b = n["Principled BSDF"]
    li.new(t.outputs["Color"], b.inputs["Base Color"])
    if brilho:
        li.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = brilho
    return m


def sol(rumo, energia, cor=(255, 255, 255), abertura=6):
    o = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
    o.data.energy, o.data.color, o.data.angle = energia, lin(cor)[:3], math.radians(abertura)
    o.rotation_euler = (-Vector(rumo)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def so_para(luz, objs):
    """A luz só ilumina estes objetos (o contorno de um personagem sem manchar o vizinho)."""
    c = bpy.data.collections.new("So")
    for o in objs:
        c.objects.link(o)
    luz.light_linking.receiver_collection = c


def painel(pos, alvo, energia, cor=(255, 255, 255), lado=2.0, so=None):
    """Luz quadrada macia em pos, virada para alvo. so: os únicos objetos que ela ilumina."""
    o = bpy.data.objects.new("Painel", bpy.data.lights.new("Painel", "AREA"))
    o.data.energy, o.data.color, o.data.size = energia, lin(cor)[:3], lado
    o.location = pos
    o.rotation_euler = (Vector(alvo) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    bpy.context.scene.collection.objects.link(o)
    if so:
        so_para(o, so)
    return o


def lampada(pos, energia, cor=(255, 255, 255), raio=0.3):
    o = bpy.data.objects.new("Lampada", bpy.data.lights.new("Lampada", "POINT"))
    o.data.energy, o.data.color, o.data.shadow_soft_size = energia, lin(cor)[:3], raio
    o.location = pos
    o.visible_camera = False
    bpy.context.scene.collection.objects.link(o)
    return o


def ceu(degraus, ambiente=(170, 180, 220), forca=0.8):
    """Céu em degradê para a câmera (degraus: [(altura na foto de 0 a 1, cor)]) e uma luz de céu de uma cor só para a cena."""
    w = bpy.data.worlds.new("Ceu")
    bpy.context.scene.world = w
    w.use_nodes = True
    n, li = w.node_tree.nodes, w.node_tree.links
    coord, sep, rampa = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    els = rampa.color_ramp.elements
    while len(els) < len(degraus):
        els.new(0.5)
    for e, (p, c) in zip(els, sorted(degraus)):
        e.position, e.color = p, lin(c)
    li.new(coord.outputs["Window"], sep.inputs[0])
    li.new(sep.outputs["Y"], rampa.inputs["Fac"])
    fundo, amb = n["Background"], n.new("ShaderNodeBackground")
    li.new(rampa.outputs["Color"], fundo.inputs["Color"])
    amb.inputs["Color"].default_value, amb.inputs["Strength"].default_value = lin(ambiente), forca
    mix, raio = n.new("ShaderNodeMixShader"), n.new("ShaderNodeLightPath")
    li.new(raio.outputs["Is Camera Ray"], mix.inputs["Fac"])
    li.new(amb.outputs[0], mix.inputs[1])
    li.new(fundo.outputs[0], mix.inputs[2])
    li.new(mix.outputs[0], n["World Output"].inputs["Surface"])


def camera(pos, alvo, lente=50, giro=0.0, foco=None, abertura=0.0):
    c = bpy.data.cameras.new("Foto")
    c.lens, c.clip_end, c.clip_start = lente, 5000, 0.05
    o = bpy.data.objects.new("Foto", c)
    o.location = pos
    q = (Vector(alvo) - Vector(pos)).to_track_quat("-Z", "Y").to_matrix()
    o.rotation_euler = (q @ Matrix.Rotation(math.radians(giro), 3, "Z")).to_euler()
    if foco is not None:
        c.dof.use_dof = True
        c.dof.focus_distance = (Vector(foco) - Vector(pos)).length if not isinstance(foco, (int, float)) else foco
        c.dof.aperture_fstop = abertura
    s = bpy.context.scene
    s.collection.objects.link(o)
    s.camera = o
    return o


def foto(caminho, tamanho, amostras=64, vazio=False, nucleos=2):
    """Renderiza a cena no Cycles com 2 núcleos e o tirador de ruído. vazio: fundo transparente."""
    import addon_utils

    addon_utils.enable("cycles", default_set=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = amostras
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.03
    s.cycles.use_denoising = True
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces = 6, 3, 3
    s.cycles.transparent_max_bounces = 16
    s.cycles.sample_clamp_indirect = 4
    s.render.threads_mode, s.render.threads = "FIXED", nucleos
    s.render.resolution_x, s.render.resolution_y = tamanho
    s.render.resolution_percentage = 100
    s.render.film_transparent = vazio
    s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if vazio else "RGB"
    s.render.image_settings.color_depth = "8"
    s.render.filepath = caminho
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------------------------------------------------
# formas
# ---------------------------------------------------------------------------------------------------------------------

def objeto(nome, verts, faces, material, matriz=None, liso=True, s=None, uv=None):
    me = bpy.data.meshes.new(nome)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.materials.append(material)
    if liso:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if s is not None:
        at = me.attributes.new("s", "FLOAT", "POINT")
        at.data.foreach_set("value", s)
    if uv is not None:
        camada = me.uv_layers.new()
        for p in me.polygons:
            for i in p.loop_indices:
                camada.data[i].uv = uv[me.loops[i].vertex_index]
    me.update()
    o = bpy.data.objects.new(nome, me)
    if matriz is not None:
        o.matrix_world = matriz
    bpy.context.scene.collection.objects.link(o)
    return o


def _dirs(n):
    """Direções de um cubo dividido em n x n por face, com as faces."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=n - 1, use_grid_fill=True)
    bm.verts.ensure_lookup_table()
    v = [w.co.copy() for w in bm.verts]
    f = [[w.index for w in face.verts] for face in bm.faces]
    bm.free()
    return v, f


class Bolha:
    """Superelipsoide |x/a|^n + |y/b|^n + |z/c|^n = 1 (n 2: elipse; 4: caixa de cantos bem redondos), com afunilamento: a largura
    muda `funil` por unidade de z/c. É a cabeça, a boina, o tronco: os desenhos do rosto (decalque, faixa) assentam nela."""

    def __init__(self, a, b, c, n=3.0, funil=0.0, nz=None):
        self.a, self.b, self.c, self.n, self.funil, self.nz = a, b, c, n, funil, nz or n

    def k(self, z):
        return 1 + self.funil * z / self.c

    def raio(self, z):
        """A fração da largura na altura z."""
        t = min(1.0, abs(z / self.c))
        return max(0.0, 1 - t ** self.nz) ** (1 / self.n) * self.k(z)

    def volta(self, ang, z, fora=0.0):
        """O ponto na altura z e no ângulo ang (0 na frente, -Y; 90 graus no +X)."""
        s, co = math.sin(ang), math.cos(ang)
        r = (abs(s / self.a) ** self.n + abs(co / self.b) ** self.n) ** (-1 / self.n) * self.raio(z)
        p = Vector((r * s, -r * co, z))
        return p + self.normal(p) * fora if fora else p

    def frente(self, x, z, fora=0.0):
        """O ponto da frente (-Y) em (x, z)."""
        k = self.raio(z)
        t = min(0.999, abs(x / self.a) / max(k, 1e-6))
        p = Vector((x, -self.b * k * (1 - t ** self.n) ** (1 / self.n), z))
        return p + self.normal(p) * fora if fora else p

    def normal(self, p):
        k = self.k(p.z)
        g = Vector((math.copysign(abs(p.x / self.a / k) ** (self.n - 1) / self.a, p.x),
                    math.copysign(abs(p.y / self.b / k) ** (self.n - 1) / self.b, p.y),
                    math.copysign(abs(p.z / self.c) ** (self.nz - 1) / self.c, p.z)))
        return g.normalized() if g.length > 1e-9 else Vector((0, -1, 0))

    def malha(self, nome, material, matriz=None, div=28, de=None, ate=None, fora=0.0, deslocar=None):
        """A casca (de/ate: só entre essas alturas, em volta toda; deslocar(ang, z) empurra para fora: a trama da touca)."""
        z0, z1 = self.c * -1 if de is None else de, self.c if ate is None else ate
        voltas, linhas = div * 8, div * 2
        verts, faces, s = [], [], []
        for j in range(linhas + 1):
            t = j / linhas
            # mais linhas perto dos polos, onde a curva aperta
            z = z0 + (z1 - z0) * (0.5 - 0.5 * math.cos(math.pi * t))
            z = max(-self.c * 0.9999, min(self.c * 0.9999, z))
            for i in range(voltas):
                ang = 2 * math.pi * i / voltas
                p = self.volta(ang, z)
                verts.append(p + self.normal(p) * (fora + (deslocar(ang, z) if deslocar else 0)))
                s.append(z)
        for j in range(linhas):
            for i in range(voltas):
                a, b = j * voltas + i, j * voltas + (i + 1) % voltas
                faces.append((a, b, b + voltas, a + voltas))
        for j, inverte in ((0, True), (linhas, False)):
            anel = [j * voltas + i for i in range(voltas)]
            faces.append(anel[::-1] if inverte else anel)
        return objeto(nome, verts, faces, material, matriz, s=s)

    def decalque(self, nome, contorno, material, matriz=None, fora=0.01, altura=0.0, passo=0.03, volta=False):
        """Desenho plano (contorno [(x, z)]) assentado na frente da bolha: fora: quanto sai da pele; altura: estofado, mais alto no
        meio. volta: x vira ângulo (em volta da cabeça) em vez de projeção de frente."""
        pts = [Vector(p) for p in contorno]
        pts = densificar(pts, passo)
        n = len(pts)
        xs, ys = [p.x for p in pts], [p.y for p in pts]
        dentro = []
        x = min(xs) + passo / 2
        while x < max(xs):
            y = min(ys) + passo / 2
            while y < max(ys):
                q = Vector((x, y))
                if _dentro(q, pts) and _perto(q, pts) > passo * 0.5:
                    dentro.append(q)
                y += passo
            x += passo
        co, _, faces, *_ = delaunay_2d_cdt(pts + dentro, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-6)
        dist = [_perto(q, pts) for q in co]
        fundo = max(dist) or 1
        verts = []
        for q, d in zip(co, dist):
            r = 1 - d / fundo
            f = fora + altura * math.sqrt(max(0, 1 - r * r))
            verts.append(self.volta(q.x / self.a, q.y, f) if volta else self.frente(q.x, q.y, f))
        base = len(verts)
        # a borda desce até dentro da pele, para o desenho ter espessura
        borda = {}
        for i, (q, d) in enumerate(zip(co, dist)):
            if d < 1e-5:
                borda[i] = base + len(borda)
                verts.append(self.volta(q.x / self.a, q.y, -0.02) if volta else self.frente(q.x, q.y, -0.02))
        lados = []
        usadas = {}
        for f in faces:
            for a, b in zip(f, f[1:] + f[:1]):
                usadas[(a, b)] = True
        for (a, b) in usadas:
            if (b, a) not in usadas and a in borda and b in borda:
                lados.append((b, a, borda[a], borda[b]))
        # a frente da face aponta para -Y
        fs = [tuple(f) for f in faces]
        o = objeto(nome, verts, fs + lados, material, matriz)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(o.data)
        bm.free()
        return o


def densificar(pts, passo):
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        k = max(1, int((b - a).length / passo))
        out += [a.lerp(b, i / k) for i in range(k)]
    return out


def _dentro(p, pts):
    d = False
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            d = not d
    return d


def _perto(p, pts):
    m = 1e9
    for a, b in zip(pts, pts[1:] + pts[:1]):
        ab = b - a
        t = max(0, min(1, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
        m = min(m, (a + ab * t - p).length)
    return m


def elipse(cx, cy, rx, ry, n=40, giro=0.0, exp=2.0):
    g = math.radians(giro)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x = rx * math.copysign(abs(math.cos(a)) ** (2 / exp), math.cos(a))
        y = ry * math.copysign(abs(math.sin(a)) ** (2 / exp), math.sin(a))
        out.append((cx + x * math.cos(g) - y * math.sin(g), cy + x * math.sin(g) + y * math.cos(g)))
    return out


def curva(pts, n=32):
    """Curva suave (Catmull-Rom) que passa pelos pontos."""
    pts = [Vector(p) for p in pts]
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], i / n) for i in range(n + 1)]
    p = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    trechos = len(pts) - 1
    por = max(2, n // trechos)
    for i in range(trechos):
        a, b, c, d = p[i:i + 4]
        for k in range(por):
            t = k / por
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [pts[-1].copy()]


def tubo(nome, pontos, raios, material, matriz=None, lados=28, exp=2.6, n=32, frente=None, pontas=(0.5, 0.5), suave=True, s0=0.0):
    """Membro macio: um tubo de seção arredondada (exp 2 redonda, 4 quase caixa) pelos pontos. raios: [(meia largura, meia
    profundidade)] em cada ponto (ou só um). frente: o lado da "profundidade" (padrão -Y). pontas: a altura das tampas redondas, em
    frações do raio. Grava o comprimento no atributo "s" (as listras)."""
    if not isinstance(raios, (list, tuple)):
        raios = (raios, raios)
    if not isinstance(raios[0], (list, tuple)):
        raios = [raios] * len(pontos) if len(raios) == 2 else [(r, r) for r in raios]
    cam = curva(pontos, n) if suave else [Vector(p) for p in pontos]
    m = len(cam)
    ref = Vector(frente or (0, -1, 0))

    def raio(t):
        x = t * (len(raios) - 1)
        i = min(int(x), len(raios) - 2)
        f = x - i
        f = f * f * (3 - 2 * f)
        return raios[i][0] + (raios[i + 1][0] - raios[i][0]) * f, raios[i][1] + (raios[i + 1][1] - raios[i][1]) * f

    aneis = []
    tangentes = [(cam[min(i + 1, m - 1)] - cam[max(i - 1, 0)]).normalized() for i in range(m)]
    comp = [s0]
    for a, b in zip(cam, cam[1:]):
        comp.append(comp[-1] + (b - a).length)
    # o quadro (lado, frente) transportado pela curva, para não torcer
    t0 = tangentes[0]
    f0 = (ref - t0 * ref.dot(t0))
    f0 = f0.normalized() if f0.length > 1e-4 else t0.orthogonal().normalized()
    quadros = []
    for t in tangentes:
        f0 = (f0 - t * f0.dot(t)).normalized()
        quadros.append((f0.cross(t).normalized(), f0))
    tampa = 6
    r0, r1 = raio(0), raio(1)
    for j in range(tampa):  # começo
        a = math.pi / 2 * j / tampa
        h, k = pontas[0] * min(r0), math.sin(a)
        aneis.append((cam[0] - tangentes[0] * h * math.cos(a), quadros[0], (r0[0] * max(k, 0.02), r0[1] * max(k, 0.02)), s0))
    for i in range(m):
        aneis.append((cam[i], quadros[i], raio(i / (m - 1)), comp[i]))
    for j in range(tampa - 1, -1, -1):
        a = math.pi / 2 * j / tampa
        h, k = pontas[1] * min(r1), math.sin(a)
        aneis.append((cam[-1] + tangentes[-1] * h * math.cos(a), quadros[-1], (r1[0] * max(k, 0.02), r1[1] * max(k, 0.02)), comp[-1]))
    verts, s, faces = [], [], []
    for c, (lado, fr), (rx, ry), si in aneis:
        for i in range(lados):
            a = 2 * math.pi * i / lados
            x = math.copysign(abs(math.cos(a)) ** (2 / exp), math.cos(a))
            y = math.copysign(abs(math.sin(a)) ** (2 / exp), math.sin(a))
            verts.append(c + lado * x * rx + fr * y * ry)
            s.append(si)
    for j in range(len(aneis) - 1):
        for i in range(lados):
            a, b = j * lados + i, j * lados + (i + 1) % lados
            faces.append((a, a + lados, b + lados, b))
    faces.append(list(range(lados)))
    faces.append([(len(aneis) - 1) * lados + i for i in range(lados)][::-1])
    o = objeto(nome, verts, faces, material, matriz, s=s)
    return o


def caixa(nome, tam, pos, material, matriz=None, rot=(0, 0, 0), canto=0.08, passos=4):
    """Caixa de cantos redondos."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=Vector(tam), verts=bm.verts)
    c = min(canto, min(tam) * 0.499)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=c, segments=passos, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    o = bpy.data.objects.new(nome, me)
    o.matrix_world = (matriz or Matrix()) @ Matrix.Translation(Vector(pos)) @ Euler([math.radians(r) for r in rot]).to_matrix().to_4x4()
    bpy.context.scene.collection.objects.link(o)
    liso = o.modifiers.new("n", "WEIGHTED_NORMAL")
    liso.keep_sharp = False
    return o


def torno(nome, perfil, material, matriz=None, lados=64, deslocar=None):
    """Perfil [(raio, z)] girado no eixo Z. deslocar(ang, i, r, z) -> (r, z)."""
    verts, faces = [], []
    for i, (r, z) in enumerate(perfil):
        for k in range(lados):
            a = 2 * math.pi * k / lados
            rr, zz = deslocar(a, i, r, z) if deslocar else (r, z)
            verts.append((rr * math.sin(a), -rr * math.cos(a), zz))
    for i in range(len(perfil) - 1):
        for k in range(lados):
            a, b = i * lados + k, i * lados + (k + 1) % lados
            faces.append((a, b, b + lados, a + lados))
    faces.append(list(range(lados))[::-1])
    faces.append([(len(perfil) - 1) * lados + k for k in range(lados)])
    return objeto(nome, verts, faces, material, matriz)


def texto(nome, letras, tam, fundura, material, matriz=None, chanfro=0.03, alinhar="CENTER", fonte=None):
    c = bpy.data.curves.new(nome, "FONT")
    c.body, c.size, c.extrude, c.bevel_depth, c.bevel_resolution = letras, tam, fundura, chanfro, 3
    c.align_x, c.align_y = alinhar, "CENTER"
    c.font = bpy.data.fonts.load(fonte or FONTE, check_existing=True)
    c.materials.append(material)
    o = bpy.data.objects.new(nome, c)
    o.matrix_world = (matriz or Matrix())
    bpy.context.scene.collection.objects.link(o)
    return o


def mover(objs, matriz):
    for o in objs:
        o.matrix_world = matriz @ o.matrix_world


def M(pos=(0, 0, 0), rot=(0, 0, 0), esc=1.0):
    """Matriz: escala, depois giro (graus, XYZ), depois lugar."""
    e = esc if isinstance(esc, (list, tuple)) else (esc,) * 3
    return Matrix.LocRotScale(Vector(pos), Euler([math.radians(r) for r in rot]), Vector(e))


# ---------------------------------------------------------------------------------------------------------------------
# os modelos do jogo
# ---------------------------------------------------------------------------------------------------------------------

_FBX = {}


def _importar(nome):
    if nome in _FBX:
        return _FBX[nome]
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(BLENDER, "out", nome + ".fbx"))
    pecas = []
    for o in set(bpy.data.objects) - antes:
        base = o.name.split(".")[0]
        if o.type != "MESH" or base == "Pivot":
            continue
        partes = base.split("_")
        o.data.materials.clear()
        o.data.materials.append(None)  # a cor vai no objeto: a mesma malha serve a várias cópias
        i = next(k for k in range(len(partes) - 1, 0, -1) if len(partes[k]) == 6 and all(c in "0123456789ABCDEFabcdef" for c in partes[k]))
        pecas.append((o.data, "_".join(partes[:i]), partes[i], partes[i + 1] if len(partes) > i + 1 else "", o.matrix_world.copy()))
    for o in set(bpy.data.objects) - antes:
        bpy.data.objects.remove(o)
    _FBX[nome] = pecas
    return pecas


def modelo(nome, pos=(0, 0, 0), giro=0.0, esc=1.0, brilho=4.0, cores=None, chanfro=0.0, material=None, acesas=None):
    """Um modelo do mapa (o FBX que foi para o Roblox), com o pé em pos e a frente (-Z do Roblox) para a câmera (-Y) no giro 0. cores:
    {rótulo: material} no lugar da cor do nome. acesas: {rótulo: brilho} para as peças que ligam (a sirene). material: um material só para tudo (as silhuetas)."""
    base = M(pos, (0, 0, giro + 180), esc) @ Matrix.Scale(100, 4)  # o FBX guarda o stud como centímetro
    objs = []
    for me, rotulo, h, tipo, mundo in _importar(nome):
        o = bpy.data.objects.new(f"{nome}_{rotulo}", me)
        o.matrix_world = base @ mundo
        cor = hexa(h)
        if material:
            m = material
        elif cores and rotulo in cores:
            m = cores[rotulo]
        elif acesas and rotulo in acesas:
            m = mat(cor, 0.3, brilho=acesas[rotulo])
        elif tipo == "Neon":
            m = mat(cor, 0.4, brilho=brilho)
        elif tipo == "Metal":
            m = mat(cor, 0.28, metal=0.55)
        elif tipo == "Glass" or rotulo.startswith("Vidro"):
            m = mat(cor, 0.05, verniz=1.0)
        else:
            m = mat(cor, 0.55)
        bpy.context.scene.collection.objects.link(o)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = m
        if chanfro:
            b = o.modifiers.new("b", "BEVEL")
            b.width, b.segments, b.limit_method, b.angle_limit = chanfro, 2, "ANGLE", math.radians(35)
        objs.append(o)
    return objs
