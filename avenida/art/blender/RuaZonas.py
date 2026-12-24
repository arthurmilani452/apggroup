"""A rua de cada zona (24/12, pedido do dono: "cada zona com a sua rua", "nada genérico", "não encher o mapa"): as peças que
trocam as de antes, cada uma no frame da âncora do gerador (builder/ruas.py; chão em y = 0, peça Pivot na origem):
  PosteBairro: o poste de concreto com o pé pintado de verde e amarelo (sobrou da Copa), a cruzeta e o rolo de fio pendurado
  PostePraia: o poste de bambu amarrado com corda, a luminária de palha
  PosteDeserto: o tronco torto com o lampião
  PosteNobre: a coluna dourada de base de mármore, com os dois globos
    (os quatro no lugar do PosteRua: o braço para -Z e a luz em z = -3,2, y = 12; a luz do jogo não muda de lugar)
  Bandeirinhas: o varal de bandeirinha de festa junina com lâmpadas (acesas de noite), de um lado ao outro da avenida (X)
  Orelhao: o telefone público, de frente para -Z
  VaralRoupa: a roupa no varal do quintal (as peças Roupa balançam), de frente para -Z
  ChineloPerdido: um pé só de chinelo na areia, com a placa de papelão (o texto é do jogo)
  CactoChapeu: o cacto de chapéu de palha e óculos escuros, com a placa pendurada no braço (o texto é do jogo)
  CarameloOuro: a estátua de ouro do vira-lata caramelo, de coroa, no pedestal com a plaquinha (o texto é do jogo)"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "builder"))
import bmesh  # noqa: E402,I001
import lowpoly as lp  # noqa: E402
import ruas  # noqa: E402
from Chinelo import outline as sole_outline  # noqa: E402
from mathutils import Vector  # noqa: E402

GLOW = lp.rgb(255, 220, 160)  # a lâmpada dos postes: de dia é só creme, de noite a tela acende (swap.NIGHT_BOARDS)
WIRE = lp.rgb(40, 40, 50)
WHITE = lp.rgb(250, 248, 242)
VIEW = (1.0, 0.55, -1.4)
LAMP_VIEW = (1.0, 0.3, -0.45)


def smooth(points, steps=3):
    """Os pontos de uma curva que passa por todos os dados (Catmull-Rom), para os braços e os fios não fazerem quina."""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(p[-2])]


def taper(a, b, n):
    """n raios, do primeiro ao último."""
    return [a + (b - a) * k / (n - 1) for k in range(n)]


def model(name, view=VIEW):
    return lp.Model(name, limit=ruas.MODELS[name]["tris"], view=view, sharp=lp.ORGANIC_ANGLE)


# ------------------------------------------------------------------ os postes

def poste_bairro():
    m = model("PosteBairro", LAMP_VIEW)
    concrete, wood, steel = lp.rgb(208, 202, 192), lp.rgb(150, 104, 64), lp.rgb(150, 158, 172)
    m.lathe("Poste", concrete, [(0.4, 2.5), (0.27, 12.9), (0.2, 13.06), (0.0, 13.1)], segments=10)
    # o pé pintado da Copa: verde embaixo, amarelo em cima
    m.lathe("Verde", lp.rgb(34, 150, 78), [(0.52, 0.0), (0.52, 0.18), (0.45, 0.3), (0.435, 1.55)], segments=10)
    m.lathe("Amarelo", lp.rgb(255, 208, 48), [(0.45, 1.55), (0.425, 2.55), (0.39, 2.6)], segments=10)
    # a cruzeta de madeira e as duas roldanas de louça
    m.box("Cruzeta", wood, (3.0, 0.28, 0.26), pos=(0, 12.05, 0.16), bevel=0.05)
    for sx in (-1, 1):
        m.lathe("Louca", WHITE, [(0.0, 12.18), (0.12, 12.18), (0.17, 12.36), (0.1, 12.5), (0.0, 12.52)], pos=(sx * 1.25, 0, 0.16), segments=6)
    # o braço de aço e a luminária de rua (a pétala), com a luz embaixo
    arm = smooth([(0, 11.0, -0.2), (0, 11.95, -0.95), (0, 12.42, -2.0), (0, 12.48, -2.9)], 2)
    m.sweep("Aco", steel, arm, taper(0.13, 0.1, len(arm)), segments=6)
    m.sphere("Aco", steel, 0.62, pos=(0, 12.38, -3.3), scale=(0.95, 0.46, 1.45), segments=10, rings=5)
    m.lathe("Bulb", GLOW, [(0.0, 11.9), (0.36, 11.98), (0.5, 12.2), (0.5, 12.3), (0.0, 12.3)], pos=(0, 0, -3.35), scale=(1.0, 1.0, 1.35),
            segments=10)
    # a gambiarra: o rolo de fio pendurado e os fios que descem da cruzeta
    m.torus("Fio", WIRE, 0.8, 0.1, pos=(0.05, 9.7, -0.46), rot=(84, 0, 0), segments=13, tube_segments=4)
    m.torus("Fio", WIRE, 0.62, 0.09, pos=(-0.12, 9.85, -0.56), rot=(97, 8, 0), segments=12, tube_segments=4)
    m.sweep("Fio", WIRE, smooth([(1.25, 12.4, 0.16), (1.2, 11.5, -0.1), (0.75, 10.5, -0.5)], 3), 0.06, segments=4)
    m.sweep("Fio", WIRE, smooth([(-1.25, 12.4, 0.16), (-1.35, 11.2, 0.0), (-0.8, 9.9, -0.45), (-0.7, 8.3, -0.5)], 3), 0.06, segments=4)
    m.pivot()
    return m


def poste_praia():
    m = model("PostePraia", LAMP_VIEW)
    bamboo, joint, rope, straw = lp.rgb(222, 194, 116), lp.rgb(170, 134, 70), lp.rgb(244, 232, 202), lp.rgb(196, 140, 74)
    m.lathe("Bambu", bamboo, [(0.38, 0.0), (0.34, 6.0), (0.27, 12.5), (0.0, 12.55)], segments=9)
    for y in (2.6, 5.4, 8.0):
        r = 0.38 - 0.0088 * y
        m.lathe("Junta", joint, [(r, y - 0.1), (r + 0.09, y), (r, y + 0.1)], segments=9)
    # a corda dá voltas onde o braço encosta
    wrap = [(0.28, 10.75)] + [(0.40 if k % 2 else 0.35, 10.8 + 0.14 * k) for k in range(1, 6)] + [(0.28, 11.6)]
    m.lathe("Corda", rope, wrap, segments=8)
    arm = smooth([(0, 10.6, -0.3), (0, 11.85, -0.75), (0, 12.75, -1.8), (0, 13.02, -3.3)], 3)
    m.sweep("Bambu", bamboo, arm, taper(0.17, 0.12, len(arm)), segments=6)
    m.sweep("Corda", rope, [(0, 13.0, -3.2), (0, 12.6, -3.2)], 0.06, segments=5)
    # a luminária: a cúpula de palha e a lâmpada redonda
    m.lathe("Palha", straw, [(0.78, 11.98), (0.95, 11.94), (0.98, 12.04), (0.72, 12.42), (0.3, 12.7), (0.0, 12.76)], pos=(0, 0, -3.2), segments=11)
    m.lathe("Bulb", GLOW, [(0.0, 11.45), (0.34, 11.54), (0.52, 11.8), (0.5, 12.04), (0.0, 12.1)], pos=(0, 0, -3.2), segments=10)
    m.pivot()
    return m


def poste_deserto():
    m = model("PosteDeserto", LAMP_VIEW)
    wood, light, rope, iron = lp.rgb(134, 88, 56), lp.rgb(172, 120, 76), lp.rgb(232, 208, 160), lp.rgb(64, 54, 56)
    m.sweep("Tronco", wood, [(0, 0, 0), (0.1, 3.2, 0.06), (-0.08, 6.6, 0.0), (0.07, 10.0, -0.05), (0, 13.0, 0)], [0.46, 0.4, 0.36, 0.33, 0.28], segments=8)
    for k, (a, r) in enumerate(((20, 0.46), (140, 0.52), (255, 0.42))):  # as pedras do pé
        m.blob("Pedra", lp.rgb(214, 158, 112), r, pos=(0.55 * math.cos(math.radians(a)), 0.12, -0.55 * math.sin(math.radians(a))),
               scale=(1.1, 0.75, 1.0), subdivisions=1, lumps=0.08, seed=k)
    # a trave, a mão-francesa e a corda da amarração
    m.sweep("Trave", light, [(0, 12.35, 0.75), (0, 12.42, -1.4), (0, 12.38, -3.7)], [0.2, 0.19, 0.16], segments=6)
    m.sweep("Trave", light, [(0, 10.5, -0.2), (0, 12.3, -1.7)], 0.12, segments=5)
    m.lathe("Corda", rope, [(0.29, 11.86)] + [(0.40 if k % 2 else 0.35, 11.9 + 0.13 * k) for k in range(1, 6)] + [(0.29, 12.68)], segments=8)
    # o lampião pendurado
    z = -3.2
    m.sweep("Ferro", iron, [(0, 12.3, z), (0, 11.95, z)], 0.05, segments=4)
    m.lathe("Ferro", iron, [(0.56, 11.68), (0.6, 11.76), (0.3, 11.98), (0.12, 12.1), (0.0, 12.12)], pos=(0, 0, z), segments=9)
    m.lathe("Bulb", GLOW, [(0.36, 10.94), (0.5, 11.2), (0.5, 11.44), (0.38, 11.7)], pos=(0, 0, z), segments=9)
    m.lathe("Ferro", iron, [(0.0, 10.74), (0.46, 10.74), (0.52, 10.84), (0.42, 10.96), (0.0, 10.96)], pos=(0, 0, z), segments=9)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        x, w = math.cos(a), math.sin(a)
        m.sweep("Ferro", iron, [(0.44 * x, 10.9, z + 0.44 * w), (0.56 * x, 11.32, z + 0.56 * w), (0.46 * x, 11.74, z + 0.46 * w)], 0.04, segments=3)
    m.pivot()
    return m


def poste_nobre():
    m = model("PosteNobre", LAMP_VIEW)
    gold, marble = lp.rgb(236, 178, 62), lp.rgb(248, 244, 236)
    globe = lp.rgb(255, 236, 196)
    m.box("Marmore", marble, (1.5, 0.5, 1.5), pos=(0, 0.25, 0), bevel=0.1)
    m.lathe("Marmore", marble, [(0.62, 0.48), (0.62, 0.66), (0.44, 0.9), (0.4, 1.3), (0.0, 1.32)], segments=10)
    m.lathe("Iron", gold, [(0.4, 1.28), (0.46, 1.42), (0.34, 1.62), (0.25, 2.6), (0.21, 10.5), (0.34, 10.7), (0.34, 10.86), (0.2, 11.05),
                           (0.2, 11.6), (0.42, 11.95), (0.38, 12.04), (0.0, 12.04)], segments=10)
    m.sphere("Bulb", globe, 0.6, pos=(0, 12.48, 0), segments=10, rings=6)
    m.lathe("Iron", gold, [(0.22, 12.98), (0.16, 13.12), (0.06, 13.2), (0.1, 13.32), (0.0, 13.46)], segments=8)
    # o braço em S, com a voluta, e o globo pendurado
    arm = smooth([(0, 10.75, -0.25), (0, 10.68, -1.1), (0, 11.5, -1.9), (0, 12.6, -2.4), (0, 12.86, -3.0), (0, 12.6, -3.2)], 2)
    m.sweep("Iron", gold, arm, taper(0.13, 0.1, len(arm)), segments=6)
    curl = [(0, 11.3 + 0.42 * (1 - 0.1 * k) * math.sin(math.radians(210 - 48 * k)), -0.95 + 0.42 * (1 - 0.1 * k) * math.cos(math.radians(210 - 48 * k)))
            for k in range(7)]
    m.sweep("Iron", gold, curl, 0.07, segments=5)
    m.lathe("Iron", gold, [(0.5, 12.18), (0.46, 12.32), (0.2, 12.52), (0.12, 12.7), (0.0, 12.72)], pos=(0, 0, -3.2), segments=10)
    m.sphere("Bulb", globe, 0.64, pos=(0, 11.84, -3.2), segments=10, rings=6)
    m.sphere("Iron", gold, 0.13, pos=(0, 11.14, -3.2), segments=6, rings=4)
    m.pivot()
    return m


# ------------------------------------------------------------------ de um lado ao outro da avenida

def hang(t, sag, length=None):
    """O ponto (x, y) do fio em t (0 a 1): a corda no X com o meio na origem, caindo `sag` no meio."""
    L = length or ruas.STRING["length"]
    return -L / 2 + L * t, -sag * 4 * t * (1 - t)


def bandeirinhas():
    m = model("Bandeirinhas", (0.15, 0.2, -1.0))
    S = ruas.STRING
    m.sweep("Fio", WIRE, [(*hang(k / 14, S["sag"]), 0) for k in range(15)], 0.05, segments=4)
    colors = [lp.rgb(236, 62, 54), lp.rgb(255, 202, 46), lp.rgb(38, 140, 226), lp.rgb(52, 178, 92), lp.rgb(255, 120, 176)]
    n = S["flags"]
    w, h, notch = 0.66, 1.75, 0.55  # a bandeirinha de São João: retângulo com o rabo em V
    for k in range(n):
        x, y = hang((k + 0.5) / n, S["sag"])
        x2, y2 = hang((k + 0.55) / n, S["sag"])
        lean = math.degrees(math.atan2(y2 - y, x2 - x))
        m.prism("Bandeira", colors[k % len(colors)], [(-w, 0), (w, 0), (w, -h), (0, -h + notch), (-w, -h)], 0.06, pos=(x, y, 0),
                rot=(0, 0, lean), plane="XY")
    for k in range(1, n, 2):
        x, y = hang(k / n, S["sag"])
        m.lathe("Lampada", lp.rgb(255, 236, 190), [(0.0, y - 0.8), (0.2, y - 0.66), (0.23, y - 0.46), (0.1, y - 0.2), (0.0, y - 0.18)], pos=(x, 0, 0), segments=6)
    m.pivot()
    return m


# ------------------------------------------------------------------ o detalhe de cada zona

def shell_cut(bm, radii, wall, normal, offset, segments=20, rings=12):
    """O casco do orelhão: um ovo oco (raios `radii`, parede `wall`) cortado por um plano (o que passa dele some)."""
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * radii[0], v.co.z * radii[1], v.co.y * radii[2]))
    nrm = Vector(normal).normalized()
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-4, plane_co=nrm * offset, plane_no=nrm, clear_outer=True)
    outer = list(bm.faces)
    inner = {}
    for v in list(bm.verts):
        p = v.co
        inner[v] = bm.verts.new(Vector((p.x * (1 - wall / radii[0]), p.y * (1 - wall / radii[1]), p.z * (1 - wall / radii[2]))))
    rim = [e for e in bm.edges if e.is_boundary]
    for f in outer:
        bm.faces.new([inner[v] for v in reversed(f.verts)])
    for e in rim:
        a, b = e.verts
        bm.faces.new((a, b, inner[b], inner[a]))


def orelhao():
    m = model("Orelhao", (0.75, 0.25, -1.4))
    orange, steel, blue = lp.rgb(255, 128, 34), lp.rgb(84, 92, 108), lp.rgb(38, 82, 160)
    m.lathe("Pe", steel, [(0.62, 0.0), (0.62, 0.12), (0.3, 0.24), (0.0, 0.24)], pos=(0, 0, 0.75), segments=10)
    m.sweep("Pe", steel, [(0, 0.1, 0.75), (0, 3.4, 0.75), (0, 4.6, 0.8)], 0.19, segments=8)
    m.add("Casco", orange, shell_cut, lp.place((0, 5.15, 0)), radii=(1.7, 1.85, 1.6), wall=0.13, normal=(0, -0.55, -0.84), offset=0.5)
    # o telefone azul, o teclado, o fone no gancho e o fio enrolado
    m.box("Fone", blue, (1.15, 1.5, 0.55), pos=(0, 4.95, 0.95), bevel=0.12)
    m.box("Teclado", lp.rgb(226, 230, 236), (0.5, 0.56, 0.12), pos=(0.2, 4.85, 0.66), bevel=0.04)
    m.box("Visor", lp.rgb(150, 230, 130), (0.62, 0.2, 0.1), pos=(0.1, 5.38, 0.67), bevel=0.03)
    ink = lp.rgb(30, 32, 40)
    m.tube("Preto", ink, [(-0.42, 5.5, 0.5), (-0.44, 5.25, 0.38), (-0.44, 4.75, 0.38), (-0.42, 4.5, 0.5)], [0.17, 0.1, 0.1, 0.17], segments=7, cap_rings=2)
    m.sweep("Preto", ink, [(-0.42, 4.42, 0.55), (-0.3, 3.85, 0.4), (0.1, 3.62, 0.5), (0.4, 3.9, 0.7), (0.42, 4.25, 0.85)], 0.05, segments=4)
    m.pivot()
    return m


def cloth(m, label, color, points, x, y, depth=0.1, lean=0.0, z=0.0):
    m.slab(label, color, points, depth, pos=(x, y, z), rot=(0, 0, lean), plane="XY", bevel=0.035, segments=1)


def varal_roupa():
    m = model("VaralRoupa", (0.25, 0.25, -1.3))
    V = ruas.LAUNDRY
    half, top = V["half"], V["top"]
    wood = lp.rgb(160, 112, 68)
    m.spin("Roupa", (0, top, 0), (1, 0, 0))
    for s in (-1, 1):
        m.lathe("Pau", wood, [(0.17, 0.0), (0.14, top + 0.35), (0.0, top + 0.42)], pos=(s * half, 0, 0), segments=7)
        m.box("Pau", wood, (0.16, 0.16, 1.1), pos=(s * half, top + 0.05, 0), bevel=0.04)

    def line(x):
        t = (x + half) / (2 * half)
        return top - 0.32 * 4 * t * (1 - t)

    m.sweep("Corda", WHITE, [(-half + 2 * half * k / 8, line(-half + 2 * half * k / 8), 0) for k in range(9)], 0.035, segments=4)
    # a camisa 10 amarela de gola verde
    x = -2.75
    shirt = [(-0.42, 0), (0.42, 0), (1.12, -0.42), (0.86, -0.96), (0.62, -0.8), (0.62, -2.05), (-0.62, -2.05), (-0.62, -0.8), (-0.86, -0.96), (-1.12, -0.42)]
    cloth(m, "Roupa", lp.rgb(255, 212, 44), shirt, x, line(x))
    cloth(m, "Roupa", lp.rgb(30, 150, 78), [(-0.44, 0.03), (0.44, 0.03), (0.26, -0.24), (-0.26, -0.24)], x, line(x), depth=0.15)
    m.text("Roupa", lp.rgb(30, 110, 70), "10", 1.25, 0.05, pos=(x, line(x) - 1.18, -0.07))
    # a samba-canção de coração
    x = -0.55
    y = line(x)
    boxers = [(-0.72, 0), (0.72, 0), (0.92, -1.3), (0.12, -1.42), (0.0, -0.86), (-0.12, -1.42), (-0.92, -1.3)]
    cloth(m, "Roupa", WHITE, boxers, x, y)
    heart = [(0.0, -0.2), (0.2, 0.02), (0.2, 0.14), (0.1, 0.2), (0.0, 0.12), (-0.1, 0.2), (-0.2, 0.14), (-0.2, 0.02)]
    for hx, hy in ((-0.42, -0.42), (0.42, -0.42), (-0.52, -1.0), (0.52, -1.0)):
        m.prism("Roupa", lp.rgb(236, 48, 70), heart, 0.05, pos=(x + hx, y + hy, -0.06), plane="XY")
    # uma meia só (cadê a outra?) e a toalha listrada
    x = 1.05
    sock = lp.rounded_outline([(-0.24, 0), (0.24, 0), (0.24, -0.92), (0.72, -1.12), (0.72, -1.5), (-0.24, -1.5)], [0, 0, 0.1, 0.16, 0.16, 0.22], steps=2)
    cloth(m, "Roupa", lp.rgb(38, 140, 226), sock, x, line(x))
    m.box("Roupa", WHITE, (0.52, 0.2, 0.14), pos=(x, line(x) - 0.24, 0), bevel=0.03)
    x = 2.75
    y = line(x)
    cloth(m, "Roupa", lp.rgb(255, 120, 100), [(-0.95, 0), (0.95, 0), (0.95, -2.3), (-0.95, -2.3)], x, y)
    for dy in (-0.55, -1.8):
        m.box("Roupa", WHITE, (1.92, 0.26, 0.14), pos=(x, y + dy, 0), bevel=0.03)
    for px in (-3.1, -2.4, -1.1, 0.0, 1.05, 1.95, 3.55):  # os pregadores
        m.box("Pregador", lp.rgb(250, 160, 50), (0.13, 0.4, 0.2), pos=(px, line(px), 0), bevel=0.03)
    m.pivot()
    return m


def chinelo_perdido():
    m = model("ChineloPerdido", (0.35, 0.7, -1.3))
    S = ruas.SIGNS["ChineloPerdido"]
    k = 1.9
    blue, light, strap = lp.rgb(28, 128, 220), lp.rgb(140, 214, 255), lp.rgb(255, 206, 54)
    m.lathe("Areia", lp.rgb(240, 214, 156), [(1.0, 0.0), (0.86, 0.13), (0.55, 0.27), (0.0, 0.34)], pos=(-0.9, 0, -0.2), scale=(1.7, 1.0, 1.9), segments=16)
    where = dict(pos=(-0.95, 0.5, -0.35), rot=(-16, 24, 6))

    def put(points):
        """Os pontos do chinelo deitado (bico para -Z) no lugar e no giro dele."""
        mat = lp.place(**where)
        return [tuple(mat @ Vector([c * k for c in p])) for p in points]

    m.prism("Sola", blue, sole_outline(k), 0.3, plane="XZ", bevel=0.07, **where)
    top = put([(0, 0.085, 0)])[0]
    m.prism("Palmilha", light, sole_outline(k * 0.88), 0.1, pos=top, rot=where["rot"], plane="XZ", bevel=0.03)
    for side in (-1, 1):
        m.sweep("Tira", strap, put([(0, 0.1, -0.45), (0, 0.27, -0.42), (side * 0.14, 0.32, -0.3), (side * 0.26, 0.31, -0.12), (side * 0.33, 0.22, 0.02), (side * 0.34, 0.06, 0.1)]),
                0.1, segments=6)
    # a plaquinha de papelão no pau de vassoura, torta
    m.cylinder("Pau", lp.rgb(176, 124, 74), S["at"][1] + 0.4, 0.1, pos=(S["at"][0], (S["at"][1] + 0.4) / 2, S["at"][2] + 0.24), segments=7)
    w, h, _ = S["size"]
    m.slab("Papelao", lp.rgb(*S["board"]), [(-w / 2, -h / 2), (w / 2, -h / 2 + 0.06), (w / 2 - 0.05, h / 2 - 0.26), (w / 2 - 0.3, h / 2), (-w / 2 + 0.05, h / 2 - 0.05)],
           0.1, pos=(S["at"][0], S["at"][1], S["at"][2] + 0.09), plane="XY", bevel=0.03, segments=1)
    m.pivot()
    return m


def cacto_chapeu():
    m = model("CactoChapeu", (0.45, 0.2, -1.4))
    S = ruas.SIGNS["CactoChapeu"]
    green, straw, band = lp.rgb(64, 168, 86), lp.rgb(246, 210, 120), lp.rgb(228, 60, 56)
    ribs = 8

    def ribbed(bm, profile, segments):
        lp.shape_lathe(bm, profile, segments)
        for v in bm.verts:
            r = math.hypot(v.co.x, v.co.z)
            if r > 0.05:
                a = math.atan2(v.co.z, v.co.x)
                f = 0.94 + 0.06 * math.cos(ribs * a)
                v.co.x, v.co.z = v.co.x * f, v.co.z * f

    m.add("Cacto", green, ribbed, None, segments=16, profile=[(0.86, 0.0), (0.98, 0.5), (0.98, 4.6), (0.9, 5.3), (0.62, 5.8), (0.0, 6.0)])
    for sx, y0, out, top in ((1, 2.9, 2.0, 5.0), (-1, 2.3, 1.95, 3.9)):
        m.tube("Cacto", green, [(sx * 0.6, y0, 0), (sx * (out - 0.45), y0 + 0.05, 0), (sx * out, y0 + 0.5, 0), (sx * out, top, 0)], [0.5, 0.5, 0.5, 0.44],
               segments=9, cap_rings=2)
    # o chapéu de palha com a fita, um pouco de lado
    tilt = (0, 0, -7)
    m.lathe("Palha", straw, [(0.0, 0.0), (1.75, 0.02), (2.05, 0.2), (1.95, 0.3), (1.0, 0.24), (0.9, 0.95), (0.62, 1.32), (0.0, 1.4)], pos=(0.05, 5.35, 0), rot=tilt, segments=16)
    m.lathe("Fita", band, [(0.98, 0.22), (1.06, 0.3), (1.0, 0.56), (0.9, 0.58)], pos=(0.05, 5.35, 0), rot=tilt, segments=16)
    # os óculos escuros e o sorriso
    ink = lp.rgb(28, 30, 40)
    lens = lp.rounded_outline([(-0.36, 0.2), (0.36, 0.2), (0.28, -0.24), (-0.28, -0.24)], [0.06, 0.06, 0.18, 0.18], steps=2)
    for sx in (-1, 1):
        m.slab("Oculos", ink, lens, 0.16, pos=(sx * 0.41, 4.62, -0.9), rot=(0, sx * -20, 0), plane="XY", bevel=0.04, segments=1)
        m.sweep("Oculos", ink, [(sx * 0.72, 4.74, -0.78), (sx * 1.02, 4.76, -0.2)], 0.06, segments=4)
    m.sweep("Oculos", ink, [(-0.12, 4.7, -0.98), (0.12, 4.7, -0.98)], 0.07, segments=4)
    m.tube("Oculos", ink, [(-0.34, 3.92, -0.92), (-0.14, 3.76, -1.0), (0.12, 3.75, -1.0), (0.36, 3.96, -0.92)], 0.055, segments=4, cap_rings=1)
    # a placa de madeira pendurada no braço
    (x, y, z), (w, h, _) = S["at"], S["size"]
    m.slab("Placa", lp.rgb(*S["board"]), lp.rounded_outline([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.12, steps=1), 0.16,
           pos=(x, y, z + 0.12), plane="XY", bevel=0.04, segments=1)
    for sx in (-0.7, 0.7):
        m.sweep("Corda", WHITE, [(x + sx, y + h / 2 - 0.1, z + 0.12), (x + sx * 0.35, y + h / 2 + 0.75, z + 0.2)], 0.05, segments=4)
    m.pivot()
    return m


def caramelo_ouro():
    m = model("CarameloOuro", (0.6, 0.3, -1.4))
    S = ruas.SIGNS["CarameloOuro"]
    gold, deep, light, marble = lp.rgb(240, 176, 52), lp.rgb(186, 118, 34), lp.rgb(255, 222, 110), lp.rgb(248, 244, 236)
    ruby = lp.rgb(214, 34, 60)
    # o pedestal de mármore com a plaquinha dourada
    m.box("Marmore", marble, (2.7, 0.4, 2.9), pos=(0, 0.2, 0), bevel=0.1)
    m.box("Marmore", marble, (2.2, 1.6, 2.4), pos=(0, 1.1, 0), bevel=0.1)
    m.box("Marmore", marble, (2.6, 0.3, 2.8), pos=(0, 1.95, 0), bevel=0.1)
    (x, y, z), (w, h, _) = S["at"], S["size"]
    m.box("Ouro", gold, (w, h, 0.1), pos=(x, y, z + 0.09), bevel=0.04, material="Metal")
    b = 2.1
    kw = dict(material="Metal")
    # sentado: o corpo inclinado, as coxas, as patas da frente esticadas
    m.tube("Ouro", gold, [(0, b + 0.62, 0.5), (0, b + 1.2, 0.22), (0, b + 1.85, -0.12)], [0.66, 0.64, 0.52], segments=10, cap_rings=2, **kw)
    for s in (-1, 1):
        m.sphere("Ouro", gold, 0.5, pos=(s * 0.52, b + 0.48, 0.42), scale=(0.62, 0.95, 1.05), segments=8, rings=5, **kw)
        m.capsule("Ouro", gold, 0.36, 0.2, pos=(s * 0.56, b + 0.19, -0.2), rot=(90, 0, 0), segments=6, rings=2, **kw)
        m.tube("Ouro", gold, [(s * 0.33, b + 1.55, -0.38), (s * 0.31, b + 0.75, -0.6), (s * 0.3, b + 0.2, -0.68)], [0.25, 0.2, 0.2], segments=7, cap_rings=1, **kw)
        m.sphere("Ouro", gold, 0.24, pos=(s * 0.3, b + 0.17, -0.82), scale=(0.95, 0.7, 1.2), segments=6, rings=4, **kw)
        # a orelha caída e o olho
        m.sphere("Escuro", deep, 0.36, pos=(s * 0.6, b + 2.6, -0.2), rot=(6, 0, s * 13), scale=(0.24, 1.05, 0.66), segments=7, rings=6, **kw)
        m.sphere("Olho", lp.rgb(40, 28, 24), 0.1, pos=(s * 0.25, b + 2.8, -0.76), scale=(0.9, 1.25, 0.6), segments=6, rings=4)
    m.sphere("Ouro", gold, 0.62, pos=(0, b + 2.66, -0.25), scale=(0.95, 0.95, 0.96), segments=11, rings=7, **kw)
    m.sphere("Ouro", gold, 0.34, pos=(0, b + 2.44, -0.84), scale=(1.1, 0.78, 1.05), segments=8, rings=5, **kw)
    m.sphere("Escuro", deep, 0.13, pos=(0, b + 2.62, -1.18), scale=(1.3, 0.95, 0.8), segments=7, rings=4, **kw)
    m.tube("Ouro", gold, [(0, b + 0.5, 1.0), (0, b + 0.75, 1.4), (0, b + 1.25, 1.5), (0, b + 1.6, 1.25)], [0.17, 0.16, 0.14, 0.1], segments=6, cap_rings=1, **kw)
    m.torus("Coleira", ruby, 0.52, 0.085, pos=(0, b + 2.08, -0.2), rot=(-14, 0, 0), segments=11, tube_segments=4)
    m.sphere("Coroa", light, 0.14, pos=(0, b + 1.86, -0.76), scale=(1.0, 1.0, 0.5), segments=7, rings=4, **kw)
    # a coroa, um pouco torta
    turn = lp.place((0.06, b + 3.18, -0.2), (-6, 0, -9))
    m.lathe("Coroa", light, [(0.4, 0.0), (0.46, 0.05), (0.44, 0.26), (0.0, 0.2)], pos=(0.06, b + 3.18, -0.2), rot=(-6, 0, -9), segments=10, **kw)
    for k in range(5):
        a = math.radians(90 + 72 * k)
        p = turn @ Vector((0.4 * math.cos(a), 0.4, -0.4 * math.sin(a)))
        m.lathe("Coroa", light, [(0.17, -0.2), (0.05, 0.2), (0.0, 0.26)], pos=tuple(p), rot=(-6, 0, -9), segments=5, **kw)
    m.pivot()
    return m


def build():
    return [poste_bairro(), poste_praia(), poste_deserto(), poste_nobre(), bandeirinhas(), orelhao(), varal_roupa(), chinelo_perdido(),
            cacto_chapeu(), caramelo_ouro()]


if __name__ == "__main__":
    lp.run(build)
