"""
Ícones das cinco linhas do painel MINHA BASE (casa, cercado, farm, esteira e folego): modelos 3D próprios, renderizados no
Blender (Cycles, CPU) com fundo transparente e o contorno escuro dos outros ícones do jogo. São só imagem: não viram modelo
do mapa. Saída: avenida/art/icons/<nome>.png, 512 × 512.

  python3 avenida/art/icones_base.py            # os cinco
  python3 avenida/art/icones_base.py casa farm  # só esses
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "blender"))

import bpy  # noqa: E402
import lowpoly as lp  # noqa: E402
from mathutils import Vector  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

OUT = os.path.join(HERE, "icons")
SIZE = 512
EDGE = 9  # contorno, em pixels da imagem final
MARGIN = 14  # folga entre o contorno e a borda da imagem
INK = (14, 16, 39)

CREAM, WHITE = lp.rgb(255, 238, 205), lp.rgb(246, 248, 255)
RED, RED_DARK = lp.rgb(226, 26, 44), lp.rgb(190, 30, 48)
BLUE, BLUE_DARK = lp.rgb(46, 108, 235), lp.rgb(28, 72, 180)
GOLD = lp.rgb(255, 184, 14)
WOOD, WOOD_LIGHT, WOOD_DARK = lp.rgb(214, 128, 50), lp.rgb(240, 164, 78), lp.rgb(140, 74, 28)
STEEL, STEEL_DARK = lp.rgb(196, 208, 230), lp.rgb(120, 134, 164)
DARK, DARKER = lp.rgb(58, 64, 96), lp.rgb(30, 34, 56)
BILL, BILL_DARK = lp.rgb(70, 205, 96), lp.rgb(30, 150, 66)
GLOW, LIGHT, SCREEN = lp.rgb(255, 226, 110), lp.rgb(120, 255, 150), lp.rgb(70, 226, 255)
GRASS = lp.rgb(92, 204, 70)
NEON, METAL = {"material": "Neon"}, {"material": "Metal"}


def casa():
    m = lp.Model("casa", limit=9999, view=(0.75, 0.42, -1.25))
    m.box("Chao", GRASS, (5.4, 0.45, 5.0), (0, 0.1, 0), bevel=0.18, segments=2)
    m.box("Parede", CREAM, (4.0, 2.6, 3.4), (0, 1.5, 0), bevel=0.1)
    # a empena (o triângulo da frente e de trás) e as duas águas grossas do telhado
    m.prism("Parede", CREAM, [(-2.0, 2.75), (2.0, 2.75), (0, 4.55)], 3.3, plane="XY")
    slope = math.degrees(math.atan2(1.95, 2.0))
    for s in (-1, 1):
        m.box("Telhado", BLUE, (3.55, 0.55, 4.4), (s * 1.28, 3.75, 0), rot=(0, 0, -s * slope), bevel=0.14, segments=2)
    m.box("Cume", BLUE_DARK, (0.6, 0.5, 4.5), (0, 5.02, 0), rot=(0, 0, 45), bevel=0.1)
    m.box("Chamine", RED, (0.85, 1.7, 0.85), (1.35, 4.75, 0.7), bevel=0.08)
    m.box("Chamine", RED_DARK, (1.1, 0.35, 1.1), (1.35, 5.6, 0.7), bevel=0.08)
    m.box("Porta", WOOD_DARK, (1.5, 2.0, 0.2), (-0.85, 1.35, -1.72), bevel=0.06)
    m.box("Porta", WOOD, (1.15, 1.8, 0.25), (-0.85, 1.25, -1.78), bevel=0.08)
    m.sphere("Macaneta", GOLD, 0.14, (-0.5, 1.2, -1.95), **METAL)
    m.box("Janela", WHITE, (1.35, 1.3, 0.2), (1.0, 1.6, -1.72), bevel=0.06)
    m.box("Janela", GLOW, (1.0, 0.95, 0.25), (1.0, 1.6, -1.76), **NEON)
    m.box("Janela", WHITE, (0.14, 1.0, 0.3), (1.0, 1.6, -1.77))
    m.box("Janela", WHITE, (1.0, 0.14, 0.3), (1.0, 1.6, -1.77))
    m.cylinder("Oculo", BLUE_DARK, 0.25, 0.5, (0, 3.45, -1.68), axis="Z", segments=12)
    m.cylinder("Oculo", GLOW, 0.3, 0.32, (0, 3.45, -1.7), axis="Z", segments=12, **NEON)
    return m


def cercado():
    m = lp.Model("cercado", limit=9999, view=(0.42, 0.28, -1.3))
    m.box("Chao", GRASS, (6.0, 0.4, 1.8), (0, 0.05, 0), bevel=0.16, segments=2)
    for y in (1.35, 3.1):
        m.box("Travessa", WOOD_DARK, (5.7, 0.55, 0.35), (0, y, 0.25), bevel=0.08)
    for k, x in enumerate((-2.1, -0.7, 0.7, 2.1)):
        m.prism("Tabua", WOOD if k % 2 else WOOD_LIGHT,
                [(x - 0.56, 0.2), (x + 0.56, 0.2), (x + 0.56, 3.75), (x, 4.6), (x - 0.56, 3.75)], 0.45, pos=(0, 0, -0.15),
                plane="XY", bevel=0.09)
    # o cadeado dourado na frente
    arc = [(0.72 * math.cos(math.radians(a)), 2.72 + 0.78 * math.sin(math.radians(a)), -0.85) for a in range(0, 181, 20)]
    m.tube("Arco", STEEL, [(0.72, 1.9, -0.85)] + arc + [(-0.72, 1.9, -0.85)], 0.2, segments=10, **METAL)
    m.box("Cadeado", GOLD, (2.2, 1.75, 0.8), (0, 1.55, -0.85), bevel=0.2, segments=2, **METAL)
    m.cylinder("Fechadura", DARKER, 0.12, 0.27, (0, 1.75, -1.27), axis="Z", segments=12)
    m.box("Fechadura", DARKER, (0.22, 0.62, 0.12), (0, 1.4, -1.27))
    return m


def farm():
    m = lp.Model("farm", limit=9999, view=(0.72, 0.4, -1.2))
    m.box("Base", DARKER, (5.2, 0.6, 3.6), (0, 0.3, 0), bevel=0.14)
    m.box("Corpo", DARK, (4.6, 2.6, 3.0), (0, 1.85, 0), bevel=0.18, segments=2)
    m.box("Friso", GOLD, (4.85, 0.4, 3.25), (0, 3.15, 0), bevel=0.1, **METAL)
    # o capô redondo com a janela de luz verde, como na máquina do jogo
    m.cylinder("Capo", DARK, 4.4, 1.45, (0, 3.3, 0), axis="X", segments=16, bevel=0.12)
    m.box("Janela", GOLD, (3.3, 1.15, 0.3), (0, 4.15, -1.05), rot=(-42, 0, 0), bevel=0.1, **METAL)
    m.box("Janela", LIGHT, (2.8, 0.7, 0.36), (0, 4.15, -1.07), rot=(-42, 0, 0), bevel=0.06, **NEON)
    # a engrenagem dourada do lado
    m.cylinder("Engrenagem", GOLD, 0.35, 0.95, (2.45, 1.95, 0), axis="X", segments=16, **METAL)
    for k in range(8):
        a = math.radians(45 * k)
        m.box("Engrenagem", GOLD, (0.35, 0.5, 0.45), (2.45, 1.95 + 1.08 * math.cos(a), 1.08 * math.sin(a)),
              rot=(math.degrees(a), 0, 0), bevel=0.05, **METAL)
    m.cylinder("Engrenagem", DARKER, 0.4, 0.4, (2.47, 1.95, 0), axis="X", segments=12)
    # a fenda e o maço de notas saindo dela para a bandeja
    m.box("Fenda", DARKER, (3.1, 0.7, 0.3), (-0.3, 2.35, -1.5), bevel=0.06)
    for k in range(3):
        m.box("Nota", BILL if k % 2 == 0 else BILL_DARK, (2.6, 0.24, 2.0), (-0.3 + 0.08 * (k - 1), 0.95 + 0.27 * k, -2.35 + 0.1 * k),
              bevel=0.05)
    m.box("Nota", BILL, (2.6, 0.2, 1.7), (-0.3, 2.0, -2.0), rot=(-22, 0, 0), bevel=0.05)
    m.box("Cinta", CREAM, (0.7, 0.26, 1.74), (-0.3, 2.0, -2.0), rot=(-22, 0, 0), bevel=0.03)
    m.box("Bandeja", GOLD, (3.3, 0.3, 2.5), (-0.3, 0.68, -2.3), bevel=0.08, **METAL)
    m.cylinder("Chamine", STEEL_DARK, 1.0, 0.36, (-1.3, 5.0, 0.4), segments=12, **METAL)
    m.cylinder("Chamine", GOLD, 0.34, 0.52, (-1.3, 5.45, 0.4), segments=12, bevel=0.06, **METAL)
    return m


def esteira():
    m = lp.Model("esteira", limit=9999, view=(-0.95, 0.55, -0.9))
    # a lona ao longo do X, o painel no +X
    m.box("Quadro", STEEL, (6.2, 0.85, 3.3), (-0.4, 0.55, 0), bevel=0.16, segments=2, **METAL)
    m.box("Lona", DARKER, (5.7, 0.25, 2.2), (-0.65, 0.98, 0), bevel=0.05)
    for k in range(4):
        m.box("Lona", DARK, (0.3, 0.06, 2.1), (-2.6 + 1.25 * k, 1.12, 0))
    for s in (-1, 1):
        m.box("Faixa", SCREEN, (5.2, 0.3, 0.12), (-0.5, 0.55, s * 1.66), **NEON)
        m.box("Coluna", STEEL, (0.55, 3.7, 0.5), (2.35, 2.5, s * 1.3), rot=(0, 0, -8), bevel=0.1, **METAL)
        m.capsule("Alca", STEEL, 1.9, 0.19, (1.4, 3.25, s * 1.42), rot=(0, 0, 90))
        m.capsule("Punho", RED, 1.0, 0.29, (0.95, 3.25, s * 1.42), rot=(0, 0, 90))
    m.box("Motor", RED, (1.5, 1.35, 2.9), (2.3, 1.35, 0), bevel=0.25, segments=2)
    m.box("Cabeca", DARK, (0.8, 1.75, 3.5), (2.35, 4.45, 0), rot=(0, 0, -16), bevel=0.2, segments=2)
    m.box("Tela", SCREEN, (0.2, 1.15, 2.7), (1.96, 4.56, 0), rot=(0, 0, -16), bevel=0.05, **NEON)
    return m


def shape_heart(bm, scale, depth, steps=44, rings=7):
    """Coração estufado: o contorno encolhe para o meio enquanto sobe, dos dois lados."""
    outline = []
    for k in range(steps):
        t = 2 * math.pi * k / steps
        outline.append((16 * math.sin(t) ** 3 * scale,
                        (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * scale))
    loops = []
    for r in range(-rings, rings + 1):
        a = math.radians(84) * r / rings
        size = math.cos(a) ** 0.5
        loops.append([bm.verts.new((x * size, y * size, depth * math.sin(a))) for x, y in outline])
    for low, high in zip(loops, loops[1:]):
        for k in range(steps):
            n = (k + 1) % steps
            bm.faces.new((low[k], low[n], high[n], high[k]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])


def folego():
    m = lp.Model("folego", limit=9999, view=(0.32, 0.2, -1.25), sharp=math.radians(70))
    m.add("Coracao", RED, shape_heart, scale=0.175, depth=1.25)
    # o raio inteiro dentro do coração, com a beirada de tinta (de ponta a ponta ele parecia um coração partido)
    bolt = [(0.5, 1.2), (-0.95, -0.15), (-0.12, -0.15), (-0.5, -1.25), (0.95, 0.25), (0.12, 0.25), (0.75, 1.2)]
    edge = [(0.36, 1.45), (-1.4, -0.38), (-0.45, -0.38), (-0.98, -1.85), (1.5, 0.48), (0.5, 0.48), (1.18, 1.45)]
    m.prism("Sombra", DARKER, edge, 0.4, pos=(-0.05, 0.15, -1.25), plane="XY")
    m.prism("Raio", GOLD, bolt, 0.5, pos=(-0.05, 0.15, -1.45), plane="XY", bevel=0.07)
    # o brilho no canto
    m.capsule("Brilho", WHITE, 0.85, 0.17, (-1.75, 1.3, -0.95), rot=(0, 0, -40))
    m.sphere("Brilho", WHITE, 0.17, (-2.15, 0.55, -0.9))
    return m


ICONS = {"casa": casa, "cercado": cercado, "farm": farm, "esteira": esteira, "folego": folego}


def render(model, path):
    objects = model.realize()
    lp._enable_cycles()
    scene = bpy.context.scene
    for mat in bpy.data.materials:
        bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
        if bsdf is None:
            continue
        neon = bsdf.inputs["Emission Strength"].default_value > 0 and mat.name.endswith("Neon")
        dark = max(bsdf.inputs["Base Color"].default_value[:3]) < 0.13  # borracha e lona: sem verniz, para não estourar de branco
        bsdf.inputs["Roughness"].default_value = 0.6 if dark else 0.38
        bsdf.inputs["Coat Weight"].default_value = 0.0 if neon or dark else 0.35
        bsdf.inputs["Coat Roughness"].default_value = 0.12
        if neon:
            bsdf.inputs["Emission Strength"].default_value = 0.85
        elif bsdf.inputs["Metallic"].default_value > 0:
            bsdf.inputs["Metallic"].default_value = 0.35

    look = (lp.ROBLOX_TO_BLENDER.to_3x3() @ Vector(model.view)).normalized()
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type, cam.data.clip_end = "ORTHO", 200
    cam.rotation_euler = look.to_track_quat("Z", "Y").to_euler()
    turn = cam.rotation_euler.to_matrix()
    right, up = turn @ Vector((1, 0, 0)), turn @ Vector((0, 1, 0))
    points = [o.matrix_world @ v.co for o in objects for v in o.data.vertices]
    xs, ys = [p.dot(right) for p in points], [p.dot(up) for p in points]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    cam.location = right * cx + up * cy + look * 60
    cam.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * SIZE / (SIZE - 2 * (EDGE + MARGIN))
    scene.collection.objects.link(cam)
    scene.camera = cam

    vertical = Vector((0, 0, 1))
    side = vertical.cross(look).normalized()
    for toward, energy in ((look * 0.7 + 1.2 * vertical - 0.8 * side, 3.4), (look + 1.0 * side, 1.15), (vertical - look, 1.5)):
        light = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN"))
        light.data.energy, light.data.angle = energy, math.radians(12)
        light.rotation_euler = toward.normalized().to_track_quat("Z", "Y").to_euler()
        scene.collection.objects.link(light)
    scene.world = bpy.data.worlds.new("Ceu")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value, sky.inputs["Strength"].default_value = (0.62, 0.72, 1.0, 1.0), 0.6

    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 96
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

    # o contorno de tinta: a silhueta alargada, lisa, atrás do desenho
    art = Image.open(path).convert("RGBA")
    big = art.getchannel("A").resize((SIZE * 2, SIZE * 2), Image.LANCZOS).point(lambda a: 255 if a > 100 else 0)
    for _ in range(EDGE):
        big = big.filter(ImageFilter.MaxFilter(5 if _ % 2 else 3))
    big = big.filter(ImageFilter.GaussianBlur(5)).point(lambda a: max(0, min(255, (a - 96) * 4)))
    out = Image.new("RGBA", art.size, INK + (0,))
    out.paste(Image.new("RGBA", art.size, INK + (255,)), (0, 0), big.resize(art.size, Image.LANCZOS))
    out.alpha_composite(art)
    out.save(path, optimize=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or ICONS:
        render(ICONS[name](), os.path.join(OUT, name + ".png"))
        print("ok", name)
