"""As peças dos golpes (a conta é do Shared/HitShow; quem põe na tela é o HitPieces, para o WeaponFX e o KnockFX): o desenho animado que a arma
deixa no ar e no chão, com contorno de tinta e duas cores. Nascem na pancada, crescem, giram e somem em 0,15 a 0,35 s.
  LuaSoco      o gancho: gorda, cabeça redonda feito o punho
  LuaChinelo   a chicotada: fina, ondulada, com um fio de vento por dentro
  LuaTaco      a volta quase inteira do rebatedor
  LuaPeDeCabra a fisgada: a ponta fecha feito a unha do pé de cabra
  LuaAluminio  a martelada: a mais larga, com três riscos na cauda
  EstrelaPancada, AnelChao (com lasquinhas), PoeiraRedonda, RaioChoque, e do nocaute: PassarinhoTonto e SolaCarimbo
Luas: o centro do giro é a origem e a ponta (onde está a arma) fica em -Z, com a cauda para +X: a arma vem da direita. O jogo vira, estica e afina.
Estrela, raio e sola: chatos, de frente para Z. O contorno é uma casca um tiquinho maior, do avesso (o Roblox só desenha a frente da face: sobra a beirada).
"""
import math
import os
import sys

import bpy  # antes do bmesh: é ele que traz os módulos do Blender
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lowpoly as lp  # noqa: E402

LIMIT = 300
INK = lp.rgb(40, 28, 56)
WHITE = lp.rgb(255, 252, 240)
DUST, DUST_LOW = lp.rgb(244, 232, 208), lp.rgb(214, 194, 164)


def piece(m, label, color, verts, faces, inside_out=False, keep=None):
    """Uma malha feita à mão, com o lado das faces decidido aqui. keep = só as primeiras (ou últimas, se negativo) ficam: o lado delas é o da
    peça fechada inteira (numa tira aberta o Blender não sabe qual é o lado de fora)."""
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(v)) for v in verts]
    mark = bm.faces.layers.int.new("fica")
    for i, f in enumerate(faces):
        if len({tuple(round(c, 5) for c in verts[k]) for k in f}) >= 3:
            bm.faces.new([vs[k] for k in f])[mark] = 1 if keep is None or (i < keep if keep >= 0 else i >= len(faces) + keep) else 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if keep is not None:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not f[mark]], context="FACES")
    if inside_out:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        small = min(bm.faces, key=lambda f: f.calc_area())
        bmesh.ops.delete(bm, geom=[small], context="FACES_ONLY")  # casca aberta: é de propósito que ela está do avesso
    mesh = bpy.data.meshes.new("tmp")
    bm.to_mesh(mesh)
    bm.free()
    m.join(label, color, "", mesh)


def shell(m, label, grow):
    """O contorno das peças `label`: a mesma malha, um tiquinho maior e do avesso."""
    for group in [g for g in m.groups.values() if g["label"] in label]:
        bm = group["bm"].copy()
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.normal_update()
        moved = [v.co + v.normal * grow * v.calc_shell_factor() for v in bm.verts]
        bm.verts.index_update()
        piece(m, "Contorno", INK, [tuple(c) for c in moved], [[v.index for v in f.verts] for f in bm.faces], inside_out=True)
        bm.free()


def moon(name, main, light, radius, sweep, width, thick, belly=0.66, blunt=0.0, tail=0.0, steps=11, bend=None, ink=0.085):
    """Uma lua de R = radius (a beirada de fora), sweep graus, com a barriga de `width` studs em belly (0 cauda, 1 ponta). blunt = quanto sobra
    de largura na ponta; bend(u) = (quanto o raio muda, quanto sobe)."""
    m = lp.Model(name, limit=LIMIT, view=(0.25, 1.6, -0.6))
    power = math.log(0.5) / math.log(belly)

    def ring(u, extra):
        a = math.radians(sweep) * (1 - u)
        w = width * max(math.sin(math.pi * u ** power), 0.0) ** 0.8
        w = max(w, tail * width * (1 - u), blunt * width * max(0.0, (u - belly) / (1 - belly)))
        dr, dy = bend(u) if bend else (0.0, 0.0)
        out = radius + dr
        half = thick * w / width / 2
        e = extra * min(1.0, 0.22 + 1.1 * w / width)  # o contorno afina junto: na cauda, uma tinta grossa cobria a cor
        cut = [(out + e, 0.0), (out - 0.3 * w, half + e), (out - 0.66 * w, half + e), (out - w - e, 0.0), (out - 0.66 * w, -half - e), (out - 0.3 * w, -half - e)]
        if extra:  # a casca pode ser mais simples
            cut = [cut[0], (out - 0.48 * w, half + e), cut[3], (out - 0.48 * w, -half - e)]
        return [(r * math.sin(a), y + dy, -r * math.cos(a)) for r, y in cut]

    def skin(extra, sides, bands):
        verts, faces = [], []
        for i in range(steps + 1):
            u = i / steps
            verts += ring(u, extra)
        for i in range(steps):
            for k in bands:
                a, b = i * sides + k, i * sides + (k + 1) % sides
                faces.append([a, b, b + sides, a + sides])
        return verts, faces

    verts, outside = skin(0.0, 6, (0, 1, 4, 5))
    end = steps * 6
    head = [end + k for k in range(6)]
    outside += [[head[5], head[0], head[1]], [head[4], head[5], head[1], head[2]], [0, 1, 5], [1, 2, 4, 5]]
    inside = skin(0.0, 6, (2, 3))[1] + [[head[2], head[3], head[4]], [2, 3, 4]]
    piece(m, "Lua", main, verts, outside + inside, keep=len(outside))
    piece(m, "Brilho", light, verts, outside + inside, keep=-len(inside))
    verts, faces = skin(ink, 4, (0, 1, 2, 3))
    piece(m, "Contorno", INK, verts, faces + [[0, 1, 2, 3], [steps * 4 + k for k in range(4)]], inside_out=True)
    return m


def streak(m, label, color, radius, a0, a1, wide, y=0.0, steps=4):
    """Um risco de vento no mesmo giro da lua: chato, com as duas pontas finas."""
    verts, faces = [], []
    for i in range(steps + 1):
        u = i / steps
        a = math.radians(a0 + (a1 - a0) * u)
        w = wide * math.sin(math.pi * min(max(u, 0.02), 0.98))
        for r, h in ((radius + w / 2, 0.0), (radius, 0.045), (radius - w / 2, 0.0), (radius, -0.045)):
            verts.append((r * math.sin(a), y + h, -r * math.cos(a)))
    for i in range(steps):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            faces.append([a, b, b + 4, a + 4])
    piece(m, label, color, verts, faces + [[0, 1, 2, 3], [steps * 4 + k for k in range(4)]])


def moons():
    soco = moon("LuaSoco", lp.rgb(255, 196, 44), lp.rgb(255, 246, 196), 2.7, 128, 1.25, 0.74, belly=0.74, blunt=0.62, steps=10)
    chinelo = moon("LuaChinelo", lp.rgb(96, 214, 84), lp.rgb(232, 255, 190), 2.7, 158, 0.86, 0.5, belly=0.7, steps=10,
                   bend=lambda u: (0.2 * math.sin(u * math.pi * 2.3 + 0.5) * (1 - u) ** 0.4, 0.26 * math.sin(u * math.pi * 2.1) * (1 - u)))
    streak(chinelo, "Vento", WHITE, 1.55, 78, 18, 0.2)
    taco = moon("LuaTaco", lp.rgb(255, 150, 52), lp.rgb(255, 238, 176), 3.5, 292, 1.05, 0.62, belly=0.78, steps=14)
    pe = moon("LuaPeDeCabra", lp.rgb(240, 66, 60), lp.rgb(255, 214, 178), 3.2, 132, 1.0, 0.6, belly=0.6, steps=11,
              bend=lambda u: (-0.95 * max(0.0, (u - 0.72) / 0.28) ** 2, 0.0))
    aluminio = moon("LuaAluminio", lp.rgb(120, 176, 226), lp.rgb(246, 252, 255), 3.8, 138, 1.7, 0.86, belly=0.8, blunt=0.5, steps=8)
    for k, r in enumerate((3.55, 3.0, 2.45)):
        streak(aluminio, "Vento", WHITE, r, 176 - 8 * k, 126 - 6 * k, 0.17, steps=3)
    return [soco, chinelo, taco, pe, aluminio]


def spikes(count, out, into, wobble, turn=0.0):
    pts = []
    for i in range(count * 2):
        a = math.radians(turn) + math.pi * i / count
        r = (out * (1 + wobble[(i // 2) % len(wobble)])) if i % 2 == 0 else into
        pts.append((r * math.sin(a), r * math.cos(a)))
    return pts


def flat(m, label, color, outline, depth, inside_out=False):
    n = len(outline)
    verts = [(x, y, -depth / 2) for x, y in outline] + [(x, y, depth / 2) for x, y in outline] + [(0, 0, -depth / 2), (0, 0, depth / 2)]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [[i, j, n + j, n + i], [2 * n, j, i], [2 * n + 1, n + i, n + j]]
    piece(m, label, color, verts, faces)


def star():
    """A estrela recortada: três recortes de papel, um dentro do outro, com as pontas desiguais. Cada um sai um tiquinho para os dois lados."""
    m = lp.Model("EstrelaPancada", limit=LIMIT, view=(0.2, 0.1, -1.4))
    wob = (0.06, -0.16, 0.1, -0.08, 0.0, -0.2, 0.12, -0.1, -0.04)
    flat(m, "Contorno", INK, spikes(9, 1.24, 0.78, wob), 0.1)
    flat(m, "Estrela", lp.rgb(255, 196, 44), spikes(9, 1.06, 0.66, wob), 0.18)
    flat(m, "Miolo", WHITE, spikes(8, 0.62, 0.36, (0.1, -0.12, 0.04, -0.06), 12), 0.26)
    return m


def bolt():
    """O raio do choque: duas dobras, ponta fina embaixo."""
    m = lp.Model("RaioChoque", limit=LIMIT, view=(0.2, 0.1, -1.4))
    line = [(0.2, 1.3), (-0.5, 0.18), (-0.06, 0.2), (-0.4, -0.5), (-0.02, -0.44), (-0.34, -1.36), (0.46, -0.16), (0.08, -0.2), (0.46, 0.44), (0.08, 0.4), (0.62, 1.3)]

    def layer(label, color, pts, depth):
        m.prism(label, color, [(x, y) for x, y in pts], depth, plane="XY")

    def grown(pts, by):
        n = len(pts)
        area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
        s = 1 if area > 0 else -1
        out = []
        for i in range(n):
            (ax, ay), (bx, by_), (cx, cy) = pts[i - 1], pts[i], pts[(i + 1) % n]
            e1, e2 = Vector((bx - ax, by_ - ay)).normalized(), Vector((cx - bx, cy - by_)).normalized()
            n1, n2 = Vector((e1.y, -e1.x)) * s, Vector((e2.y, -e2.x)) * s
            mid = n1 + n2
            mid = mid / max(mid.length_squared, 0.5) * 2 if mid.length > 1e-3 else n1
            mid = mid * min(1.0, 1.9 / max(mid.length, 1e-3))
            out.append((bx + mid.x * by, by_ + mid.y * by))
        return out

    layer("Contorno", INK, grown(line, 0.11), 0.1)
    layer("Raio", lp.rgb(64, 224, 255), line, 0.18)
    layer("Miolo", WHITE, grown(line, -0.075), 0.26)
    return m


def floor_ring():
    """O anel que abre no chão, com lasquinhas pulando em volta."""
    m = lp.Model("AnelChao", limit=LIMIT, view=(0.4, 1.0, -1.2))
    n = 18
    for label, color, cut in (
        ("Contorno", INK, ((1.29, 0.0), (1.26, 0.06), (0.91, 0.06), (0.88, 0.0))),
        ("Anel", DUST, ((1.23, 0.05), (1.1, 0.24), (0.94, 0.05))),
    ):
        k = len(cut)
        verts = [(r * math.sin(2 * math.pi * i / n), y, r * math.cos(2 * math.pi * i / n)) for i in range(n) for r, y in cut]
        faces = [[i * k + a, i * k + a + 1, (i + 1) % n * k + a + 1, (i + 1) % n * k + a] for i in range(n) for a in range(k - 1)]
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in verts]
        for f in faces:
            bm.faces.new([vs[a] for a in f])
        bm.normal_update()
        if sum(f.normal.y for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new("tmp")
        bm.to_mesh(mesh)
        bm.free()
        m.join(label, color, "", mesh)
    for i in range(8):  # as lasquinhas
        a = math.radians(45 * i + (11 if i % 2 else -7))
        r, h, s = 1.42 + 0.1 * (i % 3), 0.3 + 0.2 * (i % 2), 0.14 + 0.05 * (i % 3)
        m.add("Lasca", DUST_LOW, chip, lp.place((r * math.sin(a), h, r * math.cos(a)), (30 * i, 50 * i, 20 * i)), size=s)
    return m


def chip(bm, size):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=3, radius1=size, radius2=size * 0.35, depth=size * 0.8)


def puff():
    """A poeira redonda: três bolas, a de trás mais escura, com o contorno da turma toda."""
    m = lp.Model("PoeiraRedonda", limit=LIMIT, view=(0.6, 0.5, -1.3))
    m.sphere("Sombra", DUST_LOW, 0.36, pos=(0.42, 0.28, 0.12), segments=7, rings=4)
    m.sphere("Sombra", DUST_LOW, 0.31, pos=(-0.45, 0.25, 0.06), segments=7, rings=4)
    m.sphere("Poeira", DUST, 0.53, pos=(0.0, 0.48, 0.0), segments=8, rings=5)
    shell(m, ("Poeira", "Sombra"), 0.075)
    return m


def bird():
    """O passarinho que roda em volta da cabeça: bem-te-vi, de peito amarelo e máscara preta. As asas batem (Asa)."""
    m = lp.Model("PassarinhoTonto", limit=LIMIT, view=(1.0, 0.5, -1.2))
    brown, belly, mask, beak = lp.rgb(150, 98, 58), lp.rgb(255, 214, 60), lp.rgb(44, 34, 40), lp.rgb(255, 150, 48)
    m.separate("Asa")
    m.sphere("Peito", belly, 0.3, pos=(0, 0, 0.02), scale=(0.95, 0.95, 1.2), segments=9, rings=6)
    m.sphere("Cabeca", mask, 0.235, pos=(0, 0.25, -0.2), segments=9, rings=5)
    m.sphere("Olho", WHITE, 0.075, pos=(0.15, 0.3, -0.33), segments=6, rings=4)
    m.sphere("Olho", WHITE, 0.075, pos=(-0.15, 0.3, -0.33), segments=6, rings=4)
    m.add("Bico", beak, chip4, lp.place((0, 0.22, -0.5), (-90, 0, 0)), length=0.2, radius=0.085)
    m.add("Rabo", brown, chip4, lp.place((0, 0.06, 0.48), (78, 0, 0)), length=0.34, radius=0.12)
    for side in (-1, 1):
        m.prism("Asa", brown, [(0.0, -0.17), (0.34, -0.1), (0.5, 0.06), (0.3, 0.17), (0.0, 0.16)] if side > 0
                else [(0.0, -0.17), (0.0, 0.16), (-0.3, 0.17), (-0.5, 0.06), (-0.34, -0.1)], 0.05, pos=(0.24 * side, 0.08, 0.04), rot=(0, 0, 14 * side))
    return m


def chip4(bm, length, radius):
    bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=radius, radius2=radius * 0.25, depth=length)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=lp.place((0, 0, 0), (-90, 0, 0)).to_3x3(), verts=bm.verts)


def sole():
    """A sola do chinelo carimbada na cara: a marca vermelha com os risquinhos."""
    m = lp.Model("SolaCarimbo", limit=LIMIT, view=(0.2, 0.1, -1.4))
    red, dark = lp.rgb(238, 84, 78), lp.rgb(176, 34, 48)
    foot = [(0.0, 0.78), (0.2, 0.74), (0.33, 0.56), (0.33, 0.3), (0.24, 0.02), (0.22, -0.3), (0.25, -0.56), (0.13, -0.77), (-0.13, -0.77), (-0.24, -0.56),
            (-0.22, -0.26), (-0.27, 0.02), (-0.32, 0.32), (-0.27, 0.6), (-0.14, 0.76)]
    flat(m, "Beirada", dark, [(x * 1.16, y * 1.08) for x, y in foot], 0.05)
    flat(m, "Sola", red, foot, 0.08)
    for y, w in ((0.5, 0.36), (0.3, 0.4), (0.1, 0.34), (-0.34, 0.28), (-0.54, 0.28)):
        m.box("Beirada", dark, (w, 0.075, 0.11), pos=(0, y, 0), rot=(0, 0, 7))
    return m


def build():
    return moons() + [star(), floor_ring(), puff(), bolt(), bird(), sole()]


if __name__ == "__main__":
    lp.run(build)
