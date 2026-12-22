"""Natureza em 3D (fase 3, Task 19b), no lugar dos arbustos, flores, canteiros, cercas vivas, floreiras, pedras e arcos de
cerca viva em blocos do mapa (decor.py e props.py): cada um no frame da âncora da versão em blocos de hoje (chão em y = 0,
centro em x = z = 0, a Pivot na origem), no tamanho de referência de avenida/builder/nature.py. Desenho animado como a praia:
bolotas fofas de folhas em três verdes, flores de pétalas redondas com o miolo amarelo, pedras redondas; nada de caixa.
São muitos no mapa: poucos triângulos cada (a âncora escala e estica, a malha é a mesma).
  Arbusto1: o arbusto redondo, uma nuvem de bolotas (Folha, FolhaEscura embaixo e FolhaClara em cima)
  Arbusto2: o arbusto de duas bolas, a menor para +X
  Arbusto3: como o 2, mais alto no meio e com florzinhas cor-de-rosa
  Flores: o tufo de folhas compridas nos três verdes e três flores de cinco pétalas nos cabinhos (duas Flor e uma Flor2)
  Canteiro: a borda de pedra redonda, a terra, duas fileiras de flores (Flor, Flor2 e Flor3) e um arbusto em cada ponta
  CercaViva: o trecho de cerca viva, um bloco de folhas de cantos bem redondos com bolotas em cima e nos lados (estica)
  Vaso: a floreira de concreto de borda redonda (Vaso), a terra, o arbusto e as duas flores (Flor à esquerda, Flor2 à
    direita)
  Pedra1..3: pedras cinzas redondas (uma, duas juntas, uma chata com outra em cima), com pedrinhas
  PedraDeserto1..2: pedras de arenito em lajes empilhadas, mais claras para cima (a 1 em degraus, a 2 em duas torrinhas)
  ArcoCercaViva: o arco de cerca viva: dois pilares de folhas, o arco redondo em cima e as flores na frente (-Z)
Gramado com mais vida (parte E, Task 2; as medidas em nature.LAWN):
  ArvoreAlta: árvore alta e fina, o tronco de 7 e a copa em pilha de bolotas (15 de altura), nos três verdes
  ArvoreFlorida: árvore de copa larga e florida (10 de altura), a copa em três tons de flor (Copa) com folhas aparecendo
    embaixo e as pétalas caídas no chão
  TufoFlores: tufo baixo de capim com seis florzinhas redondas nos cabinhos (Flor e Flor2), uns 2,6 de largura
  Toco: toco de árvore cortada (1,3 de altura) com o anel de madeira no topo, as raízes, um tapete de musgo e dois cogumelos

Rodar: python3 avenida/art/blender/build_all.py Natureza"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "builder"))

import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
from mathutils import Vector  # noqa: E402

import nature  # noqa: E402
from Praia import shape_ribbon, shape_skirt  # noqa: E402

SHARP = lp.ORGANIC_ANGLE  # sombra lisa até 65 graus: bolotas e pedras redondas com poucos triângulos

LEAF = nature.tones((84, 176, 66), "Folha")  # o verde de referência (a âncora repinta com a cor sorteada de hoje)
STONE = nature.tones((150, 146, 140), "Pedra")
SAND = nature.tones((214, 140, 92), "Pedra")
PINK = lp.rgb(255, 111, 181)
YELLOW = lp.rgb(255, 200, 61)
RED = lp.rgb(255, 90, 80)
WHITE = lp.rgb(255, 255, 255)
POLLEN = lp.rgb(255, 196, 40)
BLOSSOM = lp.rgb(255, 150, 200)
SOIL = lp.rgb(110, 74, 48)
CURB = lp.rgb(214, 206, 192)
STEM = lp.rgb(60, 130, 56)


def model(name, view=(1.0, 0.75, -1.3)):
    m = lp.Model(name, limit=nature.MODELS[name]["tris"], view=view, sharp=SHARP)
    for label in nature.MODELS[name]["colors"]:  # cada rótulo repintado é uma MeshPart só dele
        m.separate(label)
    m.pivot()
    return m


# ---------------------------------------------------------------------------
# peças
# ---------------------------------------------------------------------------

def petals(r, n=5, round_=True, inner=0.38):
    """Contorno de flor de n pétalas de raio r na ponta: redondas (ponta, dois ombros e o vão entre elas) ou, sem round_,
    estrela (ponta e vão)."""
    steps = (0.0, 0.22, 0.5, 0.78) if round_ else (0.0, 0.5)
    shape = {0.0: 1.0, 0.22: 0.86, 0.5: inner, 0.78: 0.86}
    out = []
    for k in range(n):
        for f in steps:
            t = 2 * math.pi * (k + f) / n
            out.append((r * shape[f] * math.cos(t), r * shape[f] * math.sin(t)))
    return out


def flower(m, label, color, pos, r, tilt=(0, 0, 0), round_=True):
    """Flor de pétalas (disco chato de 5 pétalas) com o miolo amarelo em cima, deitada no plano XZ e girada por tilt."""
    M = lp.place(pos, tilt)
    m.add(label, color, lp.shape_prism, M, outline=petals(r, round_=round_), depth=r * 0.3, plane="XZ")
    m.add("Miolo", POLLEN, lp.shape_blob, None, radius=r * 0.36, subdivisions=1, scale=(1, 0.6, 1),
          where=M @ lp.place((0, r * 0.12, 0)))


def facing_flower(m, label, color, pos, r):
    """Flor olhando para a frente (-Z): o disco de pétalas em pé no plano XY e o miolo na frente."""
    m.prism(label, color, petals(r), r * 0.22, pos=pos, plane="XY")
    m.blob("Miolo", POLLEN, r * 0.36, pos=(pos[0], pos[1], pos[2] - r * 0.12), scale=(1, 1, 0.6), subdivisions=1)


def puff(m, tone, radius, pos, scale=(1, 1, 1), detail=2, seed=0, floor=0.0):
    """Bolota de folhas num dos três tons de LEAF (0 Folha, 1 FolhaEscura, 2 FolhaClara): detail 2 é a icosfera torta de leve
    (80 triângulos, cortada no chão em `floor`); 1 e 0 são bolas lisas de 64 e 36 triângulos (as menores)."""
    label = ("Folha", "FolhaEscura", "FolhaClara")[tone]
    if detail == 2:
        m.blob(label, LEAF[label], radius, pos=pos, scale=scale, subdivisions=2, lumps=0.05, seed=seed, floor=floor)
    else:
        m.sphere(label, LEAF[label], radius, pos=pos, scale=scale, segments=8 if detail else 6, rings=5 if detail else 4)


def bush_cloud(m, center, r, seed=0):
    """Nuvem de bolotas de raio r em volta de `center` (no chão): a grande no meio, três escuras embaixo em volta e duas
    claras em cima (o sol bate de cima)."""
    cx, cy, cz = center
    puff(m, 0, r * 0.78, (cx, cy + r * 0.86, cz), scale=(1, 0.92, 1), seed=seed)
    for k in range(3):
        a = math.radians(30 + 120 * k + 17 * seed)
        puff(m, 1, r * 0.52, (cx + r * 0.52 * math.cos(a), cy + r * 0.48, cz + r * 0.52 * math.sin(a)), seed=seed + k + 1)
    for k in range(2):
        a = math.radians(80 + 180 * k + 23 * seed)
        puff(m, 2, r * 0.4, (cx + r * 0.32 * math.cos(a), cy + r * 1.3, cz + r * 0.32 * math.sin(a)), scale=(1, 0.85, 1), detail=1)


# ---------------------------------------------------------------------------
# arbustos
# ---------------------------------------------------------------------------

def arbusto1():
    m = model("Arbusto1")
    bush_cloud(m, (0, 0, 0), nature.BUSH_D / 2, seed=1)
    return m


def arbusto(name, blossoms):
    m = model(name)
    d = nature.BUSH_D
    bush_cloud(m, (0, 0, 0), d / 2 * (1.04 if blossoms else 1.0), seed=2 if blossoms else 4)
    # a bola menor (0,7 d) para +X, como o bloco: o meio a 0,4 d
    r2 = 0.35 * d
    puff(m, 1, r2 * 0.95, (0.4 * d + 0.1, r2 * 0.72, 0.05), scale=(1, 0.85, 1), seed=5)
    puff(m, 2, r2 * 0.5, (0.4 * d, r2 * 1.32, -0.1), scale=(1, 0.85, 1), detail=1)
    if blossoms:  # florzinhas cor-de-rosa espalhadas na copa
        for k, (a, y) in enumerate(((20, 1.95), (140, 1.6), (250, 1.8), (330, 1.25))):
            t = math.radians(a)
            m.blob("Florzinha", BLOSSOM, 0.18, pos=(1.08 * math.cos(t), y, 1.08 * math.sin(t)), scale=(1, 0.55, 1), subdivisions=1, seed=k)
    return m


# ---------------------------------------------------------------------------
# flores
# ---------------------------------------------------------------------------

def flores():
    m = model("Flores")
    for k in range(4):  # folhas compridas em volta, caindo para fora
        a = math.radians(k * 90 + 20)
        d = Vector((math.cos(a), 0, math.sin(a)))
        rise = 0.12 if k % 2 else 0.0
        pts = [d * 0.04 + Vector((0, 0.02, 0)), d * 0.38 + Vector((0, 0.46 + rise, 0)), d * 0.68 + Vector((0, 0.55 + rise, 0)),
               d * 0.9 + Vector((0, 0.34 + rise * 0.5, 0))]
        label = ("Folha", "FolhaEscura", "FolhaClara", "FolhaEscura")[k]
        m.add(label, LEAF[label], shape_ribbon, None, points=pts, widths=[0.22, 0.36, 0.26, 0.03], thick=0.09, segments=3)
    # três flores nos cabinhos, abrindo para fora (como os blocos: a 1ª e a 3ª na cor sorteada, a 2ª na outra)
    for a, out, y, label, color in ((40, 0.36, 1.12, "Flor", PINK), (160, 0.46, 0.92, "Flor2", YELLOW), (280, 0.42, 1.0, "Flor", PINK)):
        t = math.radians(a)
        head = (out * math.cos(t), y, out * math.sin(t))
        m.sweep("FolhaEscura", LEAF["FolhaEscura"], [(0, 0.15, 0), (head[0] * 0.45, y * 0.6, head[2] * 0.45), (head[0], y - 0.06, head[2])],
                0.05, segments=3)
        # inclinada para fora: o +Y da flor vai para o rumo dela
        flower(m, label, color, head, 0.4, tilt=(38 * math.sin(t), 0, -38 * math.cos(t)))
    return m


# ---------------------------------------------------------------------------
# canteiro
# ---------------------------------------------------------------------------

def canteiro():
    m = model("Canteiro", view=(1.0, 0.9, -1.4))
    w, d = nature.BED
    r = 0.3  # o meio-fio redondo: um tubo em volta, da altura do bloco (0,6)

    def rect(inset):
        return [(-w / 2 + inset, -d / 2 + inset), (w / 2 - inset, -d / 2 + inset), (w / 2 - inset, d / 2 - inset), (-w / 2 + inset, d / 2 - inset)]

    rim = lp.rounded_outline(rect(r), 0.55, steps=2)
    m.loop("Borda", CURB, [(x, r, z) for x, z in rim], r, normal=(0, 1, 0), segments=5)
    soil = lp.rounded_outline(rect(0.4), 0.4, steps=2)
    m.prism("Terra", SOIL, soil, 0.2, pos=(0, 0.5, 0), plane="XZ")
    # um arbustinho em cada ponta (como os blocos: bola de 1,5 com o meio a 1,17)
    for k in (-1, 1):
        puff(m, 0, 0.7, (k * (w / 2 - 1.0), 1.15, 0), scale=(1, 0.95, 1), seed=11 + k)
        puff(m, 2, 0.36, (k * (w / 2 - 1.0) - 0.12 * k, 1.66, 0.08), detail=0)
    # duas fileiras de flores em montinhos de folhas, nas três cores
    labels = (("Flor", PINK), ("Flor2", YELLOW), ("Flor3", WHITE))
    for j, z in enumerate((-0.58, 0.58)):  # o montinho comprido de folhas de cada fileira
        puff(m, 1, 0.5, (0.22 * (j * 2 - 1), 0.62, z), scale=(4.2, 0.6, 0.85), detail=1)
    for i, x in enumerate((-1.6, 0.0, 1.6)):
        for j, z in enumerate((-0.58, 0.58)):
            label, color = labels[(i + 2 * j) % 3]
            xx = x + 0.45 * (j - 0.5)
            flower(m, label, color, (xx, 1.0 + 0.08 * ((i + j) % 2), z), 0.36, tilt=(8 * (j * 2 - 1), 0, 6 * (i - 1)), round_=False)
    return m


# ---------------------------------------------------------------------------
# cerca viva
# ---------------------------------------------------------------------------

def cerca_viva():
    m = model("CercaViva", view=(0.8, 0.6, -1.4))
    L, H, D = nature.HEDGE
    # o miolo de folhas de cantos bem redondos, mais baixo e mais fino que a cerca; em cima, uma fileira de bolotas grandes
    # encostadas (o topo e os lados fofos) e embaixo, nos lados, bolotas escuras
    m.box("Folha", LEAF["Folha"], (L - 0.3, H - 1.0, D - 0.6), pos=(0, (H - 1.0) / 2, 0), bevel=0.55, segments=2)
    n = 4
    for k in range(n):
        x = -L / 2 + 1.75 + (L - 3.5) * k / (n - 1)
        puff(m, 2 if k % 2 == 0 else 0, 0.95, (x, H - 0.98, 0.04 * (k % 2)), scale=(1.75, 1.0, 1.12), seed=30 + k)
    for side in (-1, 1):
        for k in range(2):
            x = -L / 2 + 3.4 + (L - 6.8) * k + 0.9 * side
            puff(m, 1, 0.6, (x, 0.62, side * (D / 2 - 0.62)), scale=(1.7, 1.0, 0.95), detail=0)
    return m


# ---------------------------------------------------------------------------
# floreira
# ---------------------------------------------------------------------------

def vaso():
    m = model("Vaso", view=(1.0, 0.7, -1.3))
    concrete = lp.rgb(190, 184, 176)
    m.box("Vaso", concrete, (3.0, 0.88, 1.12), pos=(0, 0.44, 0), bevel=0.14, segments=2)
    m.box("Vaso", concrete, (3.2, 0.24, 1.3), pos=(0, 0.98, 0), bevel=0.1, segments=2)
    m.box("Terra", SOIL, (2.8, 0.1, 1.0), pos=(0, 1.1, 0))
    puff(m, 0, 0.7, (0, 1.4, 0), scale=(1.0, 0.92, 1.0), seed=50)
    for k in (-1, 1):
        puff(m, 1, 0.44, (k * 0.55, 1.3, 0.12 * k), detail=0)
    puff(m, 2, 0.32, (0.12, 1.88, -0.1), detail=0)
    # as duas flores nos cabinhos, Flor à esquerda (-X) e Flor2 à direita, como os blocos
    for k, (label, color) in ((-1, ("Flor", PINK)), (1, ("Flor2", YELLOW))):
        m.sweep("FolhaEscura", LEAF["FolhaEscura"], [(k * 0.85, 1.1, 0), (k * 1.02, 1.3, 0)], 0.05, segments=4)
        flower(m, label, color, (k * 1.08, 1.36, 0.0), 0.38, tilt=(0, 0, -18 * k))
    return m


# ---------------------------------------------------------------------------
# pedras
# ---------------------------------------------------------------------------

def stone(m, tone, radius, pos, scale, seed, sub=2, colors=STONE):
    label = ("Pedra", "PedraEscura", "PedraClara")[tone]
    m.blob(label, colors[label], radius, pos=pos, scale=scale, subdivisions=sub, lumps=0.07, seed=seed, floor=-0.02)


def pedra1():
    m = model("Pedra1", view=(1.0, 0.8, -1.2))
    stone(m, 0, 0.5, (0.02, 0.33, 0.02), (1.16, 0.9, 0.98), seed=61)
    stone(m, 2, 0.3, (-0.3, 0.28, -0.25), (1.0, 0.95, 0.95), seed=62)
    stone(m, 1, 0.13, (0.46, 0.08, 0.36), (1, 0.8, 1), seed=63, sub=1)
    return m


def pedra2():
    m = model("Pedra2", view=(1.0, 0.8, -1.2))
    stone(m, 0, 0.42, (-0.17, 0.32, -0.08), (1.0, 1.08, 1.0), seed=71)
    stone(m, 2, 0.3, (0.33, 0.2, 0.2), (1.0, 0.9, 1.05), seed=72)
    stone(m, 1, 0.11, (0.42, 0.06, -0.33), (1, 0.8, 1), seed=74, sub=1)
    return m


def pedra3():
    m = model("Pedra3", view=(1.0, 0.8, -1.2))
    stone(m, 0, 0.55, (0, 0.18, 0), (1.08, 0.5, 0.95), seed=81)
    stone(m, 2, 0.27, (0.1, 0.5, 0.05), (1.05, 0.95, 1.0), seed=82)
    stone(m, 1, 0.12, (-0.48, 0.06, 0.34), (1, 0.8, 1), seed=83, sub=1)
    return m


def sandstone(m, label, pos, ry, half0, half1, h, squash):
    """Laje de arenito: saia de quadrado de cantos redondos (Praia.shape_skirt), achatada no Z por squash."""
    m.add(label, SAND[label], shape_skirt, lp.place(pos, (0, ry, 0), (1.0, 1.0, squash)), half0=half0, half1=half1, h=h, bulge=0.04,
          n=20, e=2.6, under=0.0)


def pedra_deserto1():
    m = model("PedraDeserto1", view=(1.0, 0.7, -1.2))
    sx, _, sz = nature.ROCK
    # lajes de arenito empilhadas, cada uma um pouco menor e girada, mais claras para cima (o sol bate em cima)
    for k, (y, half0, half1, h, label) in enumerate(((0.0, 0.61, 0.57, 0.3, "PedraEscura"), (0.27, 0.53, 0.5, 0.27, "Pedra"),
                                                     (0.51, 0.44, 0.4, 0.27, "PedraClara"))):
        sandstone(m, label, (0.04 * k, y, -0.03 * k), 11 * k, half0, half1, h, sz / sx)
    stone(m, 1, 0.12, (0.5, 0.06, 0.32), (1, 0.8, 1), seed=91, sub=1, colors=SAND)
    return m


def pedra_deserto2():
    m = model("PedraDeserto2", view=(1.0, 0.7, -1.2))
    sx, _, sz = nature.ROCK
    # duas torrinhas de lajes, a alta atrás e a baixa na frente
    sandstone(m, "PedraEscura", (-0.18, 0.0, -0.1), 12, 0.43, 0.4, 0.4, sz / sx)
    sandstone(m, "PedraClara", (-0.15, 0.38, -0.1), 24, 0.37, 0.33, 0.38, sz / sx)
    sandstone(m, "Pedra", (0.3, 0.0, 0.2), -15, 0.31, 0.28, 0.3, sz / sx)
    stone(m, 1, 0.12, (0.46, 0.07, -0.34), (1, 0.8, 1), seed=96, sub=1, colors=SAND)
    return m


# ---------------------------------------------------------------------------
# arco de cerca viva
# ---------------------------------------------------------------------------

def arco():
    m = model("ArcoCercaViva", view=(0.9, 0.5, -1.4))
    for k in (-1, 1):  # os pilares (as Hitboxes): 1,6 de lado até 6 de altura, com bolotas nas quinas
        x = k * 3.0
        m.box("Folha", LEAF["Folha"], (1.4, 5.9, 1.4), pos=(x, 2.95, 0), bevel=0.45, segments=2)
        for j, y in enumerate((1.3, 3.3)):
            for s in (-1, 1):
                q = 1 if (j + (s > 0)) % 2 else -1
                puff(m, 1, 0.46, (x + s * 0.5, y + 0.4 * (s > 0), q * 0.5), detail=0)
        facing_flower(m, "Flor", PINK, (x, 4.6, -1.0), 0.34)
    # o arco redondo em cima dos pilares, com bolotas claras
    pts = []
    for i in range(9):
        t = i / 8
        pts.append((-3.0 + 6.0 * t, 5.85 + 0.85 * math.sin(math.pi * t), 0.0))
    m.sweep("Folha", LEAF["Folha"], pts, 0.72, segments=8)
    for i, t in enumerate((0.14, 0.38, 0.62, 0.86)):
        x, y = -3.0 + 6.0 * t, 5.85 + 0.85 * math.sin(math.pi * t)
        puff(m, 2 if i % 2 == 0 else 0, 0.55, (x, y + 0.2, 0.0), scale=(1.2, 0.85, 1.15), detail=1)
    for k in (-1, 0, 1):  # as flores da frente do arco (a do meio branca, como os blocos)
        x = k * 2.4
        y = 5.85 + 0.85 * math.sin(math.pi * (x + 3.0) / 6.0)
        facing_flower(m, "Flor" if k else "FlorBranca", PINK if k else WHITE, (x, y - 0.05, -1.0), 0.34)
    return m


# ---------------------------------------------------------------------------
# gramado com mais vida (parte E, Task 2)
# ---------------------------------------------------------------------------

BARK = lp.rgb(132, 88, 54)
BARK_RING = lp.rgb(206, 160, 104)
MOSS = lp.rgb(96, 158, 66)
CAP = lp.rgb(230, 70, 64)
STALK = lp.rgb(238, 228, 206)
BLOSSOMS = nature.tones((255, 150, 200), "Copa")  # a cor de referência da copa florida (a âncora repinta)


def lawn_model(name, view=(1.0, 0.6, -1.4)):
    spec = nature.LAWN[name]
    m = lp.Model(name, limit=spec["tris"], view=view, sharp=SHARP)
    for label in spec["colors"]:
        m.separate(label)
    return m


def trunk_profile(base, top, height, sway=0.0):
    """O perfil (raio, y) de um tronco de pé arredondado (o fundo sobe um pouco: nenhuma quina viva), afinando até o polo."""
    return [(0.0, -0.05), (base * 0.62, -0.04), (base * 0.96, 0.18), (base, 0.5), (base * 0.84, height * 0.45), (top, height * 0.9),
            (0.0, height)]


def trunk(m, base, top, height, sway, segments=10):
    from Arvores import shape_lathe_fx

    m.add("Tronco", BARK, shape_lathe_fx, None, profile=trunk_profile(base, top, height), segments=segments,
          radial=lambda a, y, r: r * (1 + 0.05 * math.sin(3 * a + y)),
          offset=lambda y: (sway * math.sin(0.4 * y) * min(1.0, y / 2.0), 0.5 * sway * math.sin(0.7 * y + 1.0) * min(1.0, y / 2.0)))


def arvore_alta():
    m = lawn_model("ArvoreAlta", view=(1.0, 0.45, -1.4))
    trunk(m, 0.66, 0.4, 7.6, 0.14, segments=8)  # (8 lados: a revisão final da parte E tirou triângulos que não se veem)
    # a copa em pilha de bolotas, mais larga embaixo e fina em cima (como um choupo), as de baixo escuras e as de cima claras
    puff(m, 1, 2.75, (0.0, 8.5, 0.0), scale=(1, 0.86, 1), seed=101)
    puff(m, 0, 2.5, (0.2, 10.6, -0.1), scale=(1, 0.92, 1), seed=102)
    puff(m, 0, 2.05, (-0.15, 12.5, 0.1), scale=(1, 0.95, 1), seed=103)
    puff(m, 2, 1.35, (0.0, 14.1, 0.0), scale=(1, 1.0, 1), seed=104)
    for k, (deg, r, y, tone) in enumerate(((20, 1.55, 9.3, 2), (140, 1.45, 10.4, 1), (260, 1.5, 9.6, 1), (80, 1.2, 12.0, 2))):
        a = math.radians(deg)
        reach = 2.1 if y < 11 else 1.6
        # (as 4 pequenas dos lados são bolas lisas, detail 0: entram pela metade nas grandes e quase não se vê a diferença)
        puff(m, tone, r, (reach * math.cos(a), y, -reach * math.sin(a)), scale=(1, 0.9, 1), detail=0, seed=110 + k)
    m.pivot()
    return m


def arvore_florida():
    m = lawn_model("ArvoreFlorida", view=(1.0, 0.55, -1.4))
    trunk(m, 0.74, 0.42, 4.8, 0.3, segments=8)
    # dois galhos grossos para os lados, por baixo da copa (cápsulas: as pontas redondas, sem quina; 6 lados, quase todo escondido)
    for sx, z in ((1, 0.2), (-1, -0.2)):
        m.capsule("Tronco", BARK, 3.0, 0.3, pos=(sx * 1.15, 4.4, z * 0.5), rot=(0, 0, -sx * 38), radius2=0.2, segments=6, rings=1)
    # a copa larga: uma bolota grande no meio e quatro em volta (escuras e médias), as claras por cima
    m.blob("Copa", BLOSSOMS["Copa"], 3.2, pos=(0.0, 7.4, 0.0), scale=(1.15, 0.78, 1.15), subdivisions=2, lumps=0.04, seed=121)
    # (as quatro em volta são bolas lisas de 8 x 4: a revisão final da parte E tirou triângulos que não se veem)
    for k, (deg, tone) in enumerate(((35, "CopaEscura"), (125, "Copa"), (215, "CopaEscura"), (305, "Copa"))):
        a = math.radians(deg)
        m.sphere(tone, BLOSSOMS[tone], 2.0, pos=(3.0 * math.cos(a), 6.3 + 0.3 * (k % 2), -3.0 * math.sin(a)), scale=(1, 0.85, 1), segments=8,
                 rings=4)
    for k, (deg, r) in enumerate(((70, 1.5), (190, 1.35), (300, 1.45))):
        a = math.radians(deg)
        m.blob("CopaClara", BLOSSOMS["CopaClara"], r, pos=(1.5 * math.cos(a), 9.0 + 0.3 * (k % 2), -1.5 * math.sin(a)), scale=(1, 0.8, 1),
               subdivisions=1, lumps=0.04, seed=130 + k)
    # folhas verdes aparecendo embaixo da copa
    for k, deg in enumerate((10, 130, 250)):
        a = math.radians(deg)
        puff(m, 1 if k != 1 else 0, 0.9, (3.4 * math.cos(a), 5.0, -3.4 * math.sin(a)), scale=(1, 0.8, 1), detail=0, seed=140 + k)
    # pétalas caídas no chão, um disco achatado e redondo em volta do pé
    m.blob("CopaClara", BLOSSOMS["CopaClara"], 3.0, pos=(0.0, 0.0, 0.0), scale=(1.0, 0.04, 1.0), subdivisions=1, lumps=0.1, seed=140, floor=0.0)
    m.pivot()
    return m


def tufo_flores():
    m = lawn_model("TufoFlores", view=(1.0, 0.8, -1.3))
    # o montinho de terra e folhas: uma meia bola achatada e redonda
    m.dome("FolhaEscura", LEAF["FolhaEscura"], 1.0, 0.4, pos=(0, -0.02, 0), scale=(1.2, 1.0, 1.15), segments=8, rings=2)
    # cinco folhas de capim em leque: cones finos e de ponta redonda, inclinados para fora (nenhuma quina viva)
    for k in range(5):
        deg = k * 72 + 15
        lean = 24 + 8 * (k % 3)
        label = ("Folha", "FolhaClara", "FolhaEscura")[k % 3]
        a = math.radians(deg)
        m.lathe(label, LEAF[label], [(0.0, 0.0), (0.16, 0.22), (0.0, 1.0 + 0.12 * (k % 2))],
                pos=(0.5 * math.cos(a), 0.12, 0.5 * math.sin(a)), rot=(0, -deg, -lean), segments=6)
    # quatro florzinhas redondas no meio do capim, a 1ª e a 3ª na cor Flor e as outras na Flor2
    for k, (deg, out, y) in enumerate(((10, 0.5, 0.95), (80, 0.9, 0.7), (150, 0.4, 1.1), (215, 0.85, 0.75))):
        t = math.radians(deg)
        label, color = ("Flor", PINK) if k % 2 == 0 else ("Flor2", YELLOW)
        m.blob(label, color, 0.3, pos=(out * math.cos(t), y, out * math.sin(t)), scale=(1, 0.8, 1), subdivisions=1, lumps=0.05, seed=160 + k)
    m.pivot()
    return m


def toco():
    from Arvores import shape_lathe_fx

    m = lawn_model("Toco", view=(1.0, 0.8, -1.3))
    profile = [(0.0, -0.05), (0.7, -0.04), (1.0, 0.16), (0.9, 0.75), (0.78, 1.12), (0.6, 1.26), (0.0, 1.29)]
    m.add("Casca", BARK, shape_lathe_fx, None, profile=profile, segments=7,
          radial=lambda a, y, r: r * (1 + 0.06 * math.sin(3 * a + 1.0)))
    # o anel de madeira no topo: um discozinho de borda redonda, um pouco acima do topo da casca
    m.lathe("Anel", BARK_RING, [(0.0, 1.27), (0.64, 1.27), (0.52, 1.33), (0.0, 1.34)], segments=7)
    for k, deg in enumerate((20, 140, 262)):  # as raízes saindo do pé
        a = math.radians(deg)
        m.blob("Casca", BARK, 0.36, pos=(0.88 * math.cos(a), 0.1, -0.88 * math.sin(a)), scale=(1.25, 0.5, 0.75), rot=(0, deg, 0),
               subdivisions=1, seed=172 + k, floor=0.0)
    m.blob("Musgo", MOSS, 0.5, pos=(-0.55, 0.72, 0.62), scale=(1.1, 0.5, 0.9), subdivisions=1, lumps=0.1, seed=175, floor=0.0)
    # um cogumelo ao pé (o cabo e a tampa vermelha)
    x, z, h = 1.1, -0.2, 0.34
    m.lathe("Cabo", STALK, [(0.0, 0.0), (0.09, 0.05), (0.07, h * 0.88), (0.0, h + 0.01)], pos=(x, 0.0, z), segments=6)
    m.blob("Cogumelo", CAP, 0.22, pos=(x, h + 0.04, z), scale=(1.0, 0.6, 1.0), subdivisions=1, seed=180)
    m.pivot()
    return m


def build():
    return [arbusto1(), arbusto("Arbusto2", False), arbusto("Arbusto3", True), flores(), canteiro(), cerca_viva(), vaso(),
            pedra1(), pedra2(), pedra3(), pedra_deserto1(), pedra_deserto2(), arco(),
            arvore_alta(), arvore_florida(), tufo_flores(), toco()]


if __name__ == "__main__":
    lp.run(build)
