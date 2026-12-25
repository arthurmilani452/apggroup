"""
lowpoly: ajudante dos scripts de modelos 3D do Avenida do Assalto (Blender como módulo Python, bpy 5.x, sem janela).

Cada script (Chinelo.py, Cofre.py...) monta um Model com as funções daqui, em STUDS e nas coordenadas
do Roblox (X direita, Y para cima, -Z é a frente, como o "Front" do Studio), com a pega (Handle)
das armas na origem, igual às peças do WeaponBuilder. No fim:
  - as peças da mesma cor viram uma malha só, chamada "<Rótulo>_<RRGGBB>" (ou "<Rótulo>_<RRGGBB>_<Material>"):
    no Roblox cada uma vira uma MeshPart, e o carregador do jogo pinta pela cor do nome (sem textura);
  - nos modelos do mapa, saem as faces que ninguém consegue ver e as curvas miúdas demais (lighten; "drawn" no models.json é a conta de antes);
  - exporta out/<Nome>.fbx (Y para cima, -Z para a frente) e renderiza a prévia out/<Nome>.png (Cycles, CPU).
Modelos do mapa (vulcão, árvores, rua...): desenhados no sistema da versão em blocos (chão em y = 0) e com Model.pivot(),
a peça "Pivot" (cubo de 0,1) na origem, que o Swaps do jogo usa como origem do modelo; o models.json marca "pivot": true.
Peças que se mexem (a roda-gigante, as pás do moinho, os ponteiros do relógio): Model.spin(rótulo, ponto, eixo) antes de
desenhar a peça; as formas desse rótulo nunca juntam com outro rótulo da mesma cor (cada cor dele vira uma MeshPart só dele)
e o models.json grava "spin_axes" (rótulo -> ponto e eixo), que o gerador põe na âncora para o Swaps.
O FBX de todo modelo sai girado 180 graus no eixo vertical, que o importador do Roblox desfaz (ROBLOX_IMPORT_TURN).

Rodar um modelo:  python3 avenida/art/blender/Chinelo.py
Rodar todos e montar a folha de prévia:  python3 avenida/art/blender/build_all.py
"""
import math
import os
import random

import bpy  # antes do bmesh: o bmesh só existe depois do bpy
import bmesh  # noqa: I001
from mathutils import Euler, Matrix, Vector
from mathutils.geometry import intersect_line_line_2d

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

WEAPON_TRIS = 1500  # GDD 13.6
OBJECT_TRIS = 3000
# modelos do mapa (fase 3): limite de triângulos por tipo
TREE_TRIS = 800
STREET_TRIS = 1500  # objetos de rua e placas
CAR_TRIS = 2500
INTERIOR_TRIS = 12000  # interior de uma loja (Task 18: mais cheio, o dobro)
VOLCANO_TRIS = 20000
MOUNTAIN_TRIS = 3000  # montanhas, mesas e morros do horizonte
ITEM_TRIS = 1200  # cada item das vitrines das lojas (Task 18b)
# cada bichinho (Task 35: pombo, caranguejo, cachorro e gato, só na tela de cada jogador); Task 35b: 600 -> 1.500, o limite de
# rua e placa, para as formas ficarem redondas
CRITTER_TRIS = 1500
GEAR_TRIS = 400  # cada peça da farda dos seguranças (parte C, Task 7: Fardas.py), soldada num membro do R15
POLICE_CAR_TRIS = 1500  # a viatura do posto policial (parte C, Task 7: Carros.py)
ESCAPE_TRIS = 600  # cada peça da fuga: bomba, casca, skate e esconderijos (Fuga.py)
RANKING_TRIS = 1200  # o painel do ranking e a coroa do primeiro lugar (Ranking.py)

NEAR = "Perto"  # o rótulo do miúdo, que a tela só mostra de perto
PIVOT = "Pivot"  # peça de nome exato na origem dos modelos do mapa (o chão, no centro): o Swaps do jogo põe ali a âncora

SHARP_ANGLE = math.radians(40)  # arestas mais fechadas que isso ficam vivas; o resto fica liso
ORGANIC_ANGLE = math.radians(65)  # árvores, pedras, morros: forma redonda com poucos triângulos, sombra lisa até aqui

# Roblox (x, y, z) -> Blender (x, -z, y): giro de +90 graus no eixo X
ROBLOX_TO_BLENDER = Matrix.Rotation(math.radians(90), 4, "X")
# O importador do Roblox (Open Cloud) gira todo FBX 180 graus no eixo vertical (o models_check mediu no servidor: a porta
# do Cofre, desenhada no +Z, chega no -Z, e as peças vêm sem giro). O FBX de um modelo do mapa (com Pivot) sai girado ao
# contrário e chega como foi desenhado, no frame da versão em blocos; os de antes (armas, cofre...) saem como sempre.
ROBLOX_IMPORT_TURN = Matrix.Rotation(math.radians(180), 4, "Z")  # eixo vertical do Blender


def rgb(r, g, b):
    return (r, g, b)


def hexcolor(color):
    return "".join(f"{int(c):02X}" for c in color)


def place(pos=(0, 0, 0), rot=(0, 0, 0), scale=None):
    """Matriz de posição (studs) e giro (graus, ordem X, Y, Z) no espaço do Roblox."""
    m = Matrix.Translation(Vector(pos)) @ Euler([math.radians(a) for a in rot], "XYZ").to_matrix().to_4x4()
    if scale is not None:
        s = scale if isinstance(scale, (tuple, list)) else (scale, scale, scale)
        m = m @ Matrix.Diagonal((*s, 1.0))
    return m


def _srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


# ---------------------------------------------------------------------------
# formas (cada uma enche um bmesh temporário na origem)
# ---------------------------------------------------------------------------

def _islands(bm):
    """Ilhas de faces ligadas por arestas de uma malha (cada forma de um grupo de cor)."""
    bm.faces.ensure_lookup_table()
    seen, out = set(), []
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, island = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            island.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        out.append(island)
    return out


def face_out(bm):
    """Vira para fora toda ilha FECHADA de bm com volume de sinal negativo. O Roblox desenha só a frente da face: uma
    bolinha do avesso aparece oca. O recalc_face_normals do Blender não acerta sempre (formas achatadas, espelhos)."""
    bm.faces.index_update()
    for island in _islands(bm):
        if any(len(e.link_faces) != 2 for f in island for e in f.edges):
            continue  # aberta (lâmina, tampa): sem dentro nem fora
        vol = 0.0
        for f in island:
            vs = [v.co for v in f.verts]
            for k in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
        if vol < 0:
            bmesh.ops.reverse_faces(bm, faces=island)


def _axis_matrix(axis):
    """Formas nascem no eixo Y; isto deita no eixo pedido."""
    if axis == "Y":
        return Matrix.Identity(4)
    if axis == "X":
        return Matrix.Rotation(math.radians(-90), 4, "Z")
    if axis == "Z":
        return Matrix.Rotation(math.radians(90), 4, "X")
    raise ValueError(axis)


def _bevel_all(bm, width, segments=1):
    if width > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=width, segments=segments,
                        profile=0.5, affect="EDGES", clamp_overlap=True)


def shape_box(bm, size, bevel=0.0, segments=1):
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    _bevel_all(bm, bevel, segments)


def shape_cylinder(bm, length, radius, radius2=None, segments=12, axis="Y", bevel=0.0):
    """Cilindro (ou cone, com radius2) centrado na origem, no eixo pedido."""
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments, radius1=radius,
                          radius2=radius if radius2 is None else radius2, depth=length)
    # create_cone nasce no eixo Z: deita no Y e depois no eixo pedido
    bmesh.ops.transform(bm, matrix=_axis_matrix(axis) @ Matrix.Rotation(math.radians(-90), 4, "X"), verts=bm.verts)
    if bevel > 0:
        caps = [e for e in bm.edges if not e.is_boundary and abs(e.calc_face_angle(0)) > math.radians(60)]
        bmesh.ops.bevel(bm, geom=caps + list({v for e in caps for v in e.verts}), offset=bevel, segments=1,
                        profile=0.5, affect="EDGES", clamp_overlap=True)


def shape_sphere(bm, radius, segments=12, rings=8, scale=(1, 1, 1)):
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    for v in bm.verts:
        v.co = Vector((v.co.x * scale[0], v.co.z * scale[1], v.co.y * scale[2]))  # polos no eixo Y
    face_out(bm)


def shape_lathe(bm, profile, segments=12):
    """Torno: perfil [(raio, y), ...] de baixo para cima, girado no eixo Y. Raio 0 vira um polo."""
    rings = []
    for r, y in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new((0.0, y, 0.0))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segments), y,
                                        -r * math.sin(2 * math.pi * k / segments))) for k in range(segments)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segments):
            k2 = (k + 1) % segments
            if len(a) == 1 and len(b) == 1:
                continue
            if len(a) == 1:
                bm.faces.new((a[0], b[k2], b[k]))
            elif len(b) == 1:
                bm.faces.new((a[k], a[k2], b[0]))
            else:
                bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1:
        bm.faces.new(rings[-1])


def shape_sweep(bm, points, radius, segments=8, caps=True):
    """Tubo ao longo de uma linha de pontos; radius pode ser um número ou uma lista (um por ponto)."""
    pts = [Vector(p) for p in points]
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(pts)
    tangents = []
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
        tangents.append(t.normalized())
    t0 = tangents[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    n = t0.cross(ref).normalized()
    rings = []
    for p, t, r in zip(pts, tangents, radii):
        n = (n - t * n.dot(t)).normalized()
        b = t.cross(n)
        rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * k / segments) * n +
                                            math.sin(2 * math.pi * k / segments) * b)) for k in range(segments)])
    for a, c in zip(rings, rings[1:]):
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((a[k], a[k2], c[k2], c[k]))
    if caps:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])


def capsule_profile(length, radius, radius2=None, rings=3):
    """Perfil (raio, y) de uma cápsula no eixo Y, centrada na origem, para shape_lathe: a meia-esfera de baixo (radius) com o
    centro em y = -length/2, a de cima (radius2, padrão radius) em y = +length/2 e o tubo entre elas (afinando, se os raios
    diferem). rings anéis em cada meia-esfera, de polo a polo."""
    r2 = radius if radius2 is None else radius2
    h = length / 2
    prof = [(0.0, -h - radius)]
    for k in range(1, rings + 1):
        a = math.pi / 2 * (k / rings - 1)  # de -90 a 0 graus
        prof.append((radius * math.cos(a), -h + radius * math.sin(a)))
    for k in range(rings):
        a = math.pi / 2 * k / rings  # de 0 a 90 graus (o polo vem depois)
        prof.append((r2 * math.cos(a), h + r2 * math.sin(a)))
    prof.append((0.0, h + r2))
    return prof


def shape_capsule(bm, length, radius, radius2=None, segments=10, rings=3):
    """Cápsula (capsule_profile) no eixo Y, centrada na origem: tubo de pontas redondas, sem tampa chata nem quina. Para
    pernas, orelhas e bicos de bichinhos. Triângulos: 4 * segments * rings."""
    shape_lathe(bm, capsule_profile(length, radius, radius2, rings), segments)


def dome_profile(radius, height=None, rings=3):
    """Perfil (raio, y) de uma cúpula (meio elipsoide) no eixo Y, para shape_lathe: a base chata em y = 0 (o meio dela é um
    polo), a borda de raio `radius` e o arco de `rings` passos até o polo de cima, em y = height (padrão: radius)."""
    h = radius if height is None else height
    prof = [(0.0, 0.0)]
    for k in range(rings):
        a = math.pi / 2 * k / rings
        prof.append((radius * math.cos(a), h * math.sin(a)))
    prof.append((0.0, h))
    return prof


def shape_dome(bm, radius, height=None, segments=12, rings=3):
    """Cúpula (dome_profile) no eixo Y, a base chata em y = 0 e o topo em +Y: a meia bola do que encosta numa superfície
    (olho, pupila, nariz, pezinho), sem a metade de trás que ficaria enterrada. Triângulos: 2 * segments * rings."""
    shape_lathe(bm, dome_profile(radius, height, rings), segments)


def shape_tube(bm, points, radius, segments=8, cap_rings=2):
    """Tubo ao longo de uma linha de pontos (como shape_sweep) de pontas redondas: cada ponta fecha numa meia-esfera do raio
    dela, em cap_rings passos até o polo (cap_rings 1: a ponta vira um bico). radius é um número ou um por ponto. Para rabos,
    patas e braços de bichinhos."""
    pts = [Vector(p) for p in points]
    radii = list(radius) if isinstance(radius, (list, tuple)) else [radius] * len(pts)
    tangents = []
    for i in range(len(pts)):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == len(pts) - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()
        tangents.append(t.normalized())
    t0 = tangents[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    n = t0.cross(ref).normalized()
    frames = []
    for t in tangents:
        n = (n - t * n.dot(t)).normalized()
        frames.append((n, t.cross(n)))

    def ring(c, r, frame):
        nn, bb = frame
        return [bm.verts.new(c + r * (math.cos(2 * math.pi * k / segments) * nn + math.sin(2 * math.pi * k / segments) * bb))
                for k in range(segments)]

    rings = []
    # a ponta do começo: do polo até o primeiro anel (o ângulo a partir do eixo do tubo)
    p, t, r = pts[0], tangents[0], radii[0]
    first = bm.verts.new(p - t * r)
    for k in range(1, cap_rings):
        a = math.pi / 2 * k / cap_rings
        rings.append(ring(p - t * r * math.cos(a), r * math.sin(a), frames[0]))
    for p, r, frame in zip(pts, radii, frames):
        rings.append(ring(p, r, frame))
    p, t, r = pts[-1], tangents[-1], radii[-1]
    for k in range(cap_rings - 1, 0, -1):
        a = math.pi / 2 * k / cap_rings
        rings.append(ring(p + t * r * math.cos(a), r * math.sin(a), frames[-1]))
    last = bm.verts.new(p + t * r)
    for a, c in zip(rings, rings[1:]):
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((a[k], a[k2], c[k2], c[k]))
    for k in range(segments):
        k2 = (k + 1) % segments
        bm.faces.new((first, rings[0][k2], rings[0][k]))
        bm.faces.new((rings[-1][k], rings[-1][k2], last))


def shape_prism(bm, outline, depth, plane="XZ", bevel=0.0):
    """Contorno 2D extrudado. plane "XZ": pontos (x, z), espessura em Y; "ZY": pontos (z, y), espessura em X;
    "XY": pontos (x, y), espessura em Z. Centrado na origem."""
    def to3(u, v, w):
        if plane == "XZ":
            return (u, w, v)
        if plane == "ZY":
            return (w, v, u)
        if plane == "XY":
            return (u, v, w)
        raise ValueError(plane)

    low = [bm.verts.new(to3(u, v, -depth / 2)) for u, v in outline]
    high = [bm.verts.new(to3(u, v, depth / 2)) for u, v in outline]
    n = len(outline)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((low[k], low[k2], high[k2], high[k]))
    bm.faces.new(list(reversed(low)))
    bm.faces.new(high)
    if bevel > 0:
        rim = [e for e in bm.edges if (all(v in low for v in e.verts) or all(v in high for v in e.verts))]
        bmesh.ops.bevel(bm, geom=rim + list({v for e in rim for v in e.verts}), offset=bevel, segments=1,
                        profile=0.5, affect="EDGES", clamp_overlap=True)


def rounded_outline(corners, radius, steps=3):
    """Contorno 2D de cantos arredondados: corners [(u, v), ...] e radius (um número ou um por canto; 0 = canto vivo).
    Cada canto vira um arco de steps + 1 pontos (o raio encolhe se o lado for curto). Para shape_prism e shape_slab."""
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * len(corners)
    pts = []
    n = len(corners)
    for i in range(n):
        p, a, b = Vector(corners[i]), Vector(corners[i - 1]), Vector(corners[(i + 1) % n])
        r = radii[i]
        da, db = a - p, b - p
        if r <= 0 or da.length < 1e-6 or db.length < 1e-6:
            pts.append(tuple(p))
            continue
        half = da.angle(db) / 2
        t = min(r / math.tan(half), 0.49 * da.length, 0.49 * db.length)
        da.normalize()
        db.normalize()
        c = p + (da + db).normalized() * (t / math.cos(half))
        p1, p2 = p + da * t, p + db * t
        a1 = math.atan2(p1.y - c.y, p1.x - c.x)
        sweep = (math.atan2(p2.y - c.y, p2.x - c.x) - a1 + math.pi) % (2 * math.pi) - math.pi
        rr = (p1 - c).length
        for k in range(steps + 1):
            ang = a1 + sweep * k / steps
            pts.append((c.x + rr * math.cos(ang), c.y + rr * math.sin(ang)))
    return pts


def shape_slab(bm, outline, depth, plane="ZY", bevel=0.0, segments=2):
    """Contorno 2D extrudado (shape_prism) com a borda das duas faces arredondada (bevel, em segments passos): a
    carroceria de um carro, um toldo, uma placa. plane "ZY": pontos (z, y), espessura em X (o perfil de lado).
    Um contorno fino demais para a borda (ela engole um pedaço e a face cruza a si mesma) dá ValueError."""
    shape_prism(bm, outline, depth, plane)
    if bevel > 0:
        axis = {"XZ": Vector((0, 1, 0)), "ZY": Vector((1, 0, 0)), "XY": Vector((0, 0, 1))}[plane]
        bm.normal_update()
        caps = [f for f in bm.faces if abs(f.normal.dot(axis)) > 0.99]
        rim = list({e for f in caps for e in f.edges})
        bmesh.ops.bevel(bm, geom=rim + list({v for e in rim for v in e.verts}), offset=bevel, segments=segments,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
        # as duas faces planas ficam com a sombra lisa só delas: sem isso a borda redonda puxa a normal dos vértices e
        # os triângulos compridos da face fazem listras escuras
        bm.normal_update()
        for f in bm.faces:
            if abs(f.normal.dot(axis)) > 0.999:
                if _crosses_itself([v.co for v in f.verts], axis):
                    raise ValueError(f"shape_slab: contorno fino demais para a borda redonda de {bevel}")
                for e in f.edges:
                    e.smooth = False


def _crosses_itself(points, axis):
    """Se o polígono plano (perpendicular a axis) cruza a si mesmo (a borda redonda engoliu uma parte fina)."""
    u = 1 if axis.x > 0.5 else 0
    w = 1 if axis.z > 0.5 else 2
    pts = [Vector((p[u], p[w])) for p in points]
    n = len(pts)
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue  # o último lado encosta no primeiro
            if intersect_line_line_2d(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]) is not None:
                return True
    return False


def shape_loop(bm, points, radius, depth_radius=None, normal=(1, 0, 0), segments=8):
    """Tubo fechado ao longo de um laço plano (a moldura de uma placa): points [(x, y, z), ...] no plano de normal
    `normal`; radius no plano e depth_radius (padrão: radius) na direção da normal (tubo achatado ou fundo)."""
    pts = [Vector(p) for p in points]
    nrm = Vector(normal).normalized()
    rd = radius if depth_radius is None else depth_radius
    rings = []
    n = len(pts)
    for i in range(n):
        t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        side = t.cross(nrm).normalized()
        rings.append([bm.verts.new(pts[i] + radius * math.cos(2 * math.pi * k / segments) * side +
                                   rd * math.sin(2 * math.pi * k / segments) * nrm) for k in range(segments)])
    for i in range(n):
        a, c = rings[i], rings[(i + 1) % n]
        for k in range(segments):
            k2 = (k + 1) % segments
            bm.faces.new((a[k], a[k2], c[k2], c[k]))


def shape_torus(bm, radius, tube, segments=16, tube_segments=6):
    """Anel deitado (no plano XZ, furo no eixo Y)."""
    rings = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        center = Vector((radius * math.cos(a), 0, radius * math.sin(a)))
        out = Vector((math.cos(a), 0, math.sin(a)))
        rings.append([bm.verts.new(center + tube * (math.cos(2 * math.pi * k / tube_segments) * out +
                                                    math.sin(2 * math.pi * k / tube_segments) * Vector((0, 1, 0))))
                      for k in range(tube_segments)])
    for i in range(segments):
        a, c = rings[i], rings[(i + 1) % segments]
        for k in range(tube_segments):
            k2 = (k + 1) % tube_segments
            bm.faces.new((a[k], a[k2], c[k2], c[k]))


def shape_blob(bm, radius, subdivisions=2, scale=(1, 1, 1), lumps=0.0, seed=0, where=None, floor=None):
    """Bolota arredondada (icosfera: subdivisions 2 = 80 triângulos, 3 = 320), achatada ou esticada por scale e torta
    por lumps (fração do raio, sorteio fixo por seed). Para copas, pedras e morros. where (matriz) já põe no lugar;
    floor corta o que ficar abaixo desse y (pedra assentada no chão)."""
    rng = random.Random(seed)
    bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=radius)
    for v in bm.verts:
        k = 1.0 + lumps * rng.uniform(-1.0, 1.0)
        v.co = Vector((v.co.x * scale[0] * k, v.co.z * scale[1] * k, v.co.y * scale[2] * k))  # polos no eixo Y
    if where is not None:
        bmesh.ops.transform(bm, matrix=where, verts=bm.verts)
    if floor is not None:
        for v in bm.verts:
            v.co.y = max(v.co.y, floor)
    face_out(bm)


def shape_text(bm, text, size, depth):
    """Letra/símbolo da fonte padrão do Blender, de frente para -Z (a frente do Roblox), centrado na origem."""
    curve = bpy.data.curves.new("glyph", "FONT")
    curve.body = text
    curve.size = size
    curve.extrude = depth / 2
    curve.resolution_u = 2
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    obj = bpy.data.objects.new("glyph", curve)
    bpy.context.scene.collection.objects.link(obj)
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = bpy.data.meshes.new_from_object(evaluated)
    bm.from_mesh(mesh)
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    # a fonte nasce no plano XY olhando +Z; gira para olhar -Z
    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.radians(180), 4, "Y"), verts=bm.verts)


# ---------------------------------------------------------------------------
# modelo
# ---------------------------------------------------------------------------

class Model:
    def __init__(self, name, limit=OBJECT_TRIS, view=(1.0, 0.75, -1.4), sharp=SHARP_ANGLE):
        self.name = name
        self.limit = limit
        self.view = view  # de onde a câmera da prévia olha (direção a partir do centro, coordenadas do Roblox)
        self.sharp = sharp  # arestas mais fechadas que isso (radianos) ficam vivas
        # (hex, material) -> {"label", "labels", "color", "material", "bm"}; (hex, material, rótulo) nos rótulos de own
        self.groups = {}
        self.own = set()  # rótulos que nunca juntam com outro da mesma cor (separate: as peças que se mexem, a seta do totem)
        self.spin_axes = {}  # rótulo -> {"point": [x, y, z], "axis": [x, y, z]}
        self.slide_axes = {}  # rótulo -> {"direction": [x, y, z], "distance": studs}
        self.crisp = None  # (rótulos, studs): as peças que se movem ou letras com o alívio mais fino que o resto do modelo (lighten)
        self.far = None  # quantos triângulos ficam de longe: as formas menores vão para o rótulo Perto, que a tela esconde (settle)
        self.keep = set()  # rótulos que nunca viram Perto (os olhos, a boca)
        self.heavy = False  # a face grande manda na sombra da beirada (weigh): quina redonda com um passo só, sem mancha na face reta
        self.loose = []  # as formas à espera do settle: (tamanho, triângulos, rótulo, cor, material, malha)
        self.attach_to = None  # peça soldada num membro do R15 (attach): {"part", "point", "size"}

    def separate(self, label):
        """As formas de `label` viram MeshParts só dele (uma por cor), sem juntar com outro rótulo da mesma cor: a âncora
        mexe, repinta ou esconde essa peça sozinha. Chame antes de desenhar a peça."""
        if any(label in g["labels"] for g in self.groups.values()):
            raise ValueError(f"{self.name}: {label!r} separado depois de desenhado")
        self.own.add(label)

    def spin(self, label, point, axis):
        """Peça que se mexe: as formas de `label` viram MeshParts só dela (separate) e o models.json grava o centro de giro
        ("spin_axes": ponto e eixo, de tamanho 1, no espaço do Roblox como desenhado). Chame antes de desenhar a peça."""
        self.separate(label)
        n = math.sqrt(sum(a * a for a in axis))
        self.spin_axes[label] = {"point": [round(float(c), 4) + 0.0 for c in point],
                                 "axis": [round(a / n, 6) + 0.0 for a in axis]}

    def slide(self, label, direction, distance):
        """Peça que desliza (a gaveta da caixa): as formas de `label` viram MeshParts só dela (separate) e o models.json grava
        a direção (vetor de tamanho 1, no espaço do Roblox como desenhado) e a distância em studs ("slide_axes"). Chame
        antes de desenhar a peça."""
        self.separate(label)
        n = math.sqrt(sum(a * a for a in direction))
        self.slide_axes[label] = {"direction": [round(a / n, 6) + 0.0 for a in direction],
                                  "distance": round(float(distance), 4) + 0.0}

    def attach(self, part, point, size):
        """Peça soldada num membro do R15 (as peças da farda): o models.json grava "attach", o membro (part, o nome da peça do
        R15), o ponto dele onde fica a Pivot (no frame do membro, em studs) e o tamanho do membro em que a peça foi desenhada (o
        R15 padrão): quem solda põe a Pivot nesse ponto e escala a peça pelo tamanho do membro de verdade."""
        self.attach_to = {"part": part, "point": [round(float(c), 4) + 0.0 for c in point],
                          "size": [round(float(c), 4) + 0.0 for c in size]}

    def add(self, label, color, builder, matrix=None, material="", **kw):
        """Monta uma forma (shape_*), põe no lugar e junta no grupo da cor dela (de uma peça que se mexe: no grupo da cor
        e do rótulo)."""
        tmp = bmesh.new()
        builder(tmp, **kw)
        bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
        if matrix is not None:
            bmesh.ops.transform(tmp, matrix=matrix, verts=tmp.verts)
        face_out(tmp)
        mesh = bpy.data.meshes.new("tmp")
        tmp.to_mesh(mesh)
        if self.far is not None:
            size = max(max(v.co[k] for v in tmp.verts) - min(v.co[k] for v in tmp.verts) for k in range(3))
            self.loose.append((size, sum(len(f.verts) - 2 for f in tmp.faces), label, color, material, mesh))
        else:
            self.join(label, color, material, mesh)
        tmp.free()

    def join(self, label, color, material, mesh):
        """Junta a malha no grupo dela (a cor e o material; o rótulo também, nos de own)."""
        key = (hexcolor(color), material) + ((label,) if label in self.own else ())
        group = self.groups.get(key)
        if group is None:
            group = {"label": label, "labels": set(), "color": color, "material": material, "bm": bmesh.new()}
            self.groups[key] = group
        group["labels"].add(label)
        group["bm"].from_mesh(mesh)
        bpy.data.meshes.remove(mesh)

    def settle(self):
        """Divide o modelo em dois (far): as formas menores viram as peças Perto, até o resto caber em `far` triângulos. As que se
        mexem e as de keep ficam."""
        self.own.add(NEAR)
        left = sum(row[1] for row in self.loose)
        small = set()
        for k in sorted(range(len(self.loose)), key=lambda k: (self.loose[k][0], k)):
            if left <= self.far:
                break
            if self.loose[k][2] not in self.own and self.loose[k][2] not in self.keep:
                small.add(k)
                left -= self.loose[k][1]
        for k, (_, _, label, color, material, mesh) in enumerate(self.loose):
            self.join(NEAR if k in small else label, color, material, mesh)
        self.loose = []

    # atalhos
    def box(self, label, color, size, pos=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, segments=1, material=""):
        self.add(label, color, shape_box, place(pos, rot), material, size=size, bevel=bevel, segments=segments)

    def cylinder(self, label, color, length, radius, pos=(0, 0, 0), rot=(0, 0, 0), axis="Y", radius2=None,
                 segments=12, bevel=0.0, material=""):
        self.add(label, color, shape_cylinder, place(pos, rot), material, length=length, radius=radius,
                 radius2=radius2, segments=segments, axis=axis, bevel=bevel)

    def sphere(self, label, color, radius, pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), segments=12, rings=8,
               material=""):
        self.add(label, color, shape_sphere, place(pos, rot), material, radius=radius, segments=segments,
                 rings=rings, scale=scale)

    def lathe(self, label, color, profile, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, segments=12, material=""):
        self.add(label, color, shape_lathe, place(pos, rot, scale), material, profile=profile, segments=segments)

    def sweep(self, label, color, points, radius, segments=8, caps=True, material=""):
        self.add(label, color, shape_sweep, None, material, points=points, radius=radius, segments=segments, caps=caps)

    def capsule(self, label, color, length, radius, pos=(0, 0, 0), rot=(0, 0, 0), radius2=None, scale=None, segments=10,
                rings=3, material=""):
        self.add(label, color, shape_capsule, place(pos, rot, scale), material, length=length, radius=radius,
                 radius2=radius2, segments=segments, rings=rings)

    def dome(self, label, color, radius, height=None, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, segments=12, rings=3,
             material=""):
        self.add(label, color, shape_dome, place(pos, rot, scale), material, radius=radius, height=height,
                 segments=segments, rings=rings)

    def tube(self, label, color, points, radius, segments=8, cap_rings=2, material=""):
        self.add(label, color, shape_tube, None, material, points=points, radius=radius, segments=segments,
                 cap_rings=cap_rings)

    def prism(self, label, color, outline, depth, pos=(0, 0, 0), rot=(0, 0, 0), plane="XZ", bevel=0.0, material=""):
        self.add(label, color, shape_prism, place(pos, rot), material, outline=outline, depth=depth, plane=plane,
                 bevel=bevel)

    def torus(self, label, color, radius, tube, pos=(0, 0, 0), rot=(0, 0, 0), scale=None, segments=16,
              tube_segments=6, material=""):
        self.add(label, color, shape_torus, place(pos, rot, scale), material, radius=radius, tube=tube,
                 segments=segments, tube_segments=tube_segments)

    def slab(self, label, color, outline, depth, pos=(0, 0, 0), rot=(0, 0, 0), plane="ZY", bevel=0.0, segments=2,
             material=""):
        self.add(label, color, shape_slab, place(pos, rot), material, outline=outline, depth=depth, plane=plane,
                 bevel=bevel, segments=segments)

    def loop(self, label, color, points, radius, depth_radius=None, normal=(1, 0, 0), segments=8, material=""):
        self.add(label, color, shape_loop, None, material, points=points, radius=radius, depth_radius=depth_radius,
                 normal=normal, segments=segments)

    def text(self, label, color, text, size, depth, pos=(0, 0, 0), rot=(0, 0, 0), material=""):
        self.add(label, color, shape_text, place(pos, rot), material, text=text, size=size, depth=depth)

    def blob(self, label, color, radius, pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), subdivisions=2, lumps=0.0,
             seed=0, floor=None, material=""):
        self.add(label, color, shape_blob, None, material, radius=radius, subdivisions=subdivisions, scale=scale,
                 lumps=lumps, seed=seed, where=place(pos, rot), floor=floor)

    def pivot(self):
        """A peça Pivot (cubo de 0,1, nome exato, sem cor no nome) na origem: o chão, no centro do modelo do mapa."""
        if self.far is not None:
            self.settle()
        tmp = bmesh.new()
        shape_box(tmp, (0.1, 0.1, 0.1))
        mesh = bpy.data.meshes.new("tmp")
        tmp.to_mesh(mesh)
        tmp.free()
        group = {"label": PIVOT, "labels": {PIVOT}, "color": rgb(255, 255, 255), "material": "", "bm": bmesh.new(),
                 "exact": True}
        group["bm"].from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
        self.groups[(PIVOT, "")] = group

    # -----------------------------------------------------------------------

    def stats(self):
        """Triângulos, caixa (studs, coordenadas do Roblox), centro e maior lado."""
        lo = Vector((math.inf,) * 3)
        hi = Vector((-math.inf,) * 3)
        tris = 0
        centers = {}
        for group in self.groups.values():
            bm = group["bm"]
            tris += sum(len(f.verts) - 2 for f in bm.faces)
            glo = Vector((math.inf,) * 3)
            ghi = Vector((-math.inf,) * 3)
            for v in bm.verts:
                if not v.link_faces:
                    continue  # ponto solto, sem face: ninguém vê, e o Roblox joga fora
                glo = Vector(min(a, b) for a, b in zip(glo, v.co))
                ghi = Vector(max(a, b) for a, b in zip(ghi, v.co))
            lo = Vector(min(a, b) for a, b in zip(lo, glo))
            hi = Vector(max(a, b) for a, b in zip(hi, ghi))
            # o centro da caixa da MeshPart (a posição que o Roblox dá a ela), no espaço do Roblox, como desenhado
            centers[self.part_name(group)] = [round(c, 3) for c in (glo + ghi) / 2]
        size = hi - lo
        stats = {
            "name": self.name,
            "triangles": tris,
            "limit": self.limit,
            "parts": sorted(self.part_name(g) for g in self.groups.values()),
            "part_centers": dict(sorted(centers.items())),
            "min": [round(c, 3) for c in lo],
            "max": [round(c, 3) for c in hi],
            "center": [round(c, 3) for c in (lo + hi) / 2],
            "size": [round(c, 3) for c in size],
            "longest": round(max(size), 3),
        }
        if (PIVOT, "") in self.groups:
            stats["pivot"] = True  # modelo do mapa: o models_check cobra a peça Pivot no asset enviado
        if self.spin_axes:
            stats["spin_axes"] = dict(sorted(self.spin_axes.items()))
        if self.slide_axes:
            stats["slide_axes"] = dict(sorted(self.slide_axes.items()))
        if self.attach_to:
            stats["attach"] = dict(self.attach_to)
        return stats

    @staticmethod
    def part_name(group):
        if group.get("exact"):
            return group["label"]
        name = f"{group['label']}_{hexcolor(group['color'])}"
        return f"{name}_{group['material']}" if group["material"] else name

    def realize(self):
        """Cria um objeto do Blender por cor (triangulado, liso com arestas vivas) e devolve os objetos."""
        reset_scene()
        objects = []
        for key in sorted(self.groups):
            group = self.groups[key]
            bm = group["bm"]
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bmesh.ops.transform(bm, matrix=ROBLOX_TO_BLENDER, verts=bm.verts)
            bm.normal_update()
            for f in bm.faces:
                f.smooth = True
            for e in bm.edges:
                if not e.is_manifold or e.calc_face_angle(math.pi) > self.sharp:
                    e.smooth = False
            name = self.part_name(group)
            mesh = bpy.data.meshes.new(name)
            bm.to_mesh(mesh)
            mesh.materials.append(make_material(name, group["color"], group["material"]))
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.scene.collection.objects.link(obj)
            if self.heavy:
                weigh(obj)
            objects.append(obj)
        return objects

    def lighten(self, objects):
        """Deixa mais leves os objetos do realize() e devolve quantos triângulos saíram: as faces que ninguém consegue ver
        (hidden.py) e as curvas miúdas que ninguém distingue (simplify.py). Só nos modelos do mapa (com Pivot, menos as peças
        soldadas no corpo): as armas e a farda são vistas de perto, de qualquer lado."""
        if (PIVOT, "") not in self.groups or self.attach_to:
            return 0
        import hidden
        import simplify

        parts = []
        for key, obj in zip(sorted(self.groups), objects):
            group = self.groups[key]
            if not group.get("exact"):
                parts.append({"object": obj, "moves": group["label"] if group["label"] in self.own else None,
                              "clear": group["material"] in hidden.NO_SHADOW or bool(group["labels"] & hidden.SEE_THROUGH)})
        scale = hidden.scale_of(self.name)
        saved = hidden.trim(parts, hidden.ground(self.name), hidden.GAP / scale)
        limit = simplify.tolerance(self.name, scale)
        if limit is not None:
            labels, near = self.crisp or ((), 0)
            fine = min(limit, near * simplify.PIXEL / scale)
            saved += sum(simplify.simplify(p["object"], fine if p["moves"] in labels else limit) for p in parts)
        return saved

    def build_files(self, out_dir=OUT, render=True):
        stats = self.stats()
        if stats["triangles"] > self.limit:
            raise SystemExit(f"{self.name}: {stats['triangles']} triângulos (limite {self.limit})")
        os.makedirs(out_dir, exist_ok=True)
        objects = self.realize()
        stats["drawn"] = stats["triangles"]  # como desenhado; "triangles" é o que vai para o Roblox
        stats["triangles"] -= self.lighten(objects)
        if self.far is not None:  # o que a tela esconde de longe
            stats["near"] = sum(len(o.data.polygons) for o in objects if o.name.startswith(NEAR))  # Perto_ e PertoGira_
        spoken = {}  # um nome em letras 3D por idioma (Letras3D.py): cada pessoa vê só a malha do dela, e a conta do celular desconta a outra
        for o in objects:
            label = o.name.split("_")[0]
            if label.endswith(("Pt", "En")):
                spoken[label[-2:]] = spoken.get(label[-2:], 0) + len(o.data.polygons)
        if spoken:
            stats["languages"] = spoken
        export_fbx(os.path.join(out_dir, self.name + ".fbx"), turn=True)
        if render:
            render_preview(os.path.join(out_dir, self.name + ".png"), self.view)
        return stats


# ---------------------------------------------------------------------------
# cena, material, exportação e prévia
# ---------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    # 1 unidade do Blender = 1 cm no FBX = 1 stud no Roblox (o importador do Roblox lê centímetros como studs)
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 0.01


def weigh(obj):
    """Normais pesadas pela área (Model.heavy): em cada ponto liso manda a face maior. A pedra comprida fica reta e só a beirada dela arredonda."""
    mod = obj.modifiers.new("peso", "WEIGHTED_NORMAL")
    mod.mode, mod.weight, mod.keep_sharp = "FACE_AREA_WITH_ANGLE", 50, True
    old = obj.data
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.remove(mod)
    name = old.name
    obj.data = mesh
    bpy.data.meshes.remove(old)
    mesh.name = name


def make_material(name, color, material):
    mat = bpy.data.materials.new(name)
    lin = [_srgb_to_linear(c) for c in color]
    mat.diffuse_color = (*lin, 1.0)
    try:
        mat.use_nodes = True
    except AttributeError:
        pass
    nodes = mat.node_tree.nodes if mat.node_tree else None
    bsdf = nodes.get("Principled BSDF") if nodes else None
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
        metal = material == "Metal"
        bsdf.inputs["Metallic"].default_value = 0.55 if metal else 0.0
        bsdf.inputs["Roughness"].default_value = 0.35 if metal else 0.55
        if material == "Neon":
            bsdf.inputs["Emission Color"].default_value = (*lin, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 2.0
    return mat


def export_fbx(path, turn=True):
    """Exporta as malhas da cena. turn (sempre, em todo modelo): o arquivo sai girado 180 graus no eixo vertical (ROBLOX_IMPORT_TURN) e a cena
    volta como estava (a prévia renderizada depois mostra o modelo como foi desenhado)."""
    meshes = [o.data for o in bpy.context.scene.objects if o.type == "MESH"] if turn else []
    for mesh in meshes:
        mesh.transform(ROBLOX_IMPORT_TURN)
    try:
        _export_fbx(path)
    finally:
        for mesh in meshes:
            mesh.transform(ROBLOX_IMPORT_TURN)  # 180 + 180: volta


def _export_fbx(path):
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=False,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_NONE",
        axis_forward="-Z",
        axis_up="Y",
        bake_space_transform=True,
        mesh_smooth_type="OFF",
        use_mesh_modifiers=True,
        add_leaf_bones=False,
        path_mode="STRIP",
        embed_textures=False,
        use_custom_props=False,
        bake_anim=False,
    )


def _enable_cycles():
    import addon_utils

    addon_utils.enable("cycles", default_set=True)


def render_preview(path, view, size=420):
    _enable_cycles()
    scene = bpy.context.scene
    objs = [o for o in scene.objects if o.type == "MESH"]
    lo = Vector((math.inf,) * 3)
    hi = Vector((-math.inf,) * 3)
    for o in objs:
        for v in o.data.vertices:
            lo = Vector(min(a, b) for a, b in zip(lo, v.co))
            hi = Vector(max(a, b) for a, b in zip(hi, v.co))
    center = (lo + hi) / 2
    radius = (hi - lo).length / 2

    direction = (ROBLOX_TO_BLENDER.to_3x3() @ Vector(view)).normalized()
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = radius * 2.25
    cam_data.clip_end = max(100.0, radius * 10)  # o vulcão (620 studs) passa do corte padrão de 100
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    cam.location = center + direction * (radius * 4 + 2)
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam

    # luz principal do lado da câmera, de cima; luz de preenchimento do outro lado
    up = Vector((0, 0, 1))
    side = up.cross(direction).normalized()
    for name, toward, energy in (("Key", direction + 1.1 * up + 0.6 * side, 4.0),
                                 ("Fill", direction - 0.9 * side + 0.2 * up, 1.4),
                                 ("Rim", -direction + 0.8 * up, 1.2)):
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        light.data.energy = energy
        light.data.angle = math.radians(10)
        light.rotation_euler = (-toward.normalized()).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(light)

    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    try:
        world.use_nodes = True
    except AttributeError:
        pass
    bg = world.node_tree.nodes.get("Background") if world.node_tree else None
    if bg is not None:
        bg.inputs["Color"].default_value = (0.045, 0.05, 0.075, 1.0)
        bg.inputs["Strength"].default_value = 1.8

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def run(build, **kw):
    """Uso no fim de cada script: lowpoly.run(build). build() devolve um Model ou uma lista deles."""
    models = build()
    results = []
    for model in models if isinstance(models, list) else [models]:
        stats = model.build_files(**kw)
        print(f"{stats['name']}: {stats['triangles']} triângulos, maior lado {stats['longest']} studs, "
              f"centro {stats['center']}, peças {len(stats['parts'])}")
        results.append(stats)
    return results
