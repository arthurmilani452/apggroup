"""
As fotinhas das 15 máquinas de dinheiro (art/blender/out/Maquina1..15.fbx) para o álbum e para a janela da base: uma imagem só de 1024 x 1024,
4 por 4, cada uma num quadrado de 256, com fundo transparente e o contorno escuro das figurinhas.
Saída: avenida/art/kit/toy_maquinas.png (quem corta: StarterPlayerScripts/MintPanel, Config.UI.Mint.Cell).

  python3 avenida/art/telas3d/maquinas.py          # todas
  python3 avenida/art/telas3d/maquinas.py 3 10     # só essas (as outras ficam como estão na imagem)
"""
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
import bpy
import addon_utils
import numpy as np
from mathutils import Vector
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FBX = os.path.join(HERE, "..", "blender", "out")
OUT = os.path.join(HERE, "..", "kit", "toy_maquinas.png")
COUNT, CELL, COLS, PAD, INK = 15, 256, 4, 9, (36, 22, 74)
TURN, HIGH = 213, 0.34  # de onde se olha: um pouco do lado do caminho, um pouco de cima


def linear(h):
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]


def shot(name, path, px=512, turn=TURN, high=HIGH, cell=CELL, pad=PAD):
    """A foto de um modelo (o FBX `name`), de lado `turn` graus e de cima `high`."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(FBX, f"{name}.fbx"))
    sc = bpy.context.scene
    points = []
    for o in sc.objects:
        if o.type != "MESH":
            continue
        if o.name.startswith("Pivot"):
            o.hide_render = True
            continue
        # <rótulo>_<cor>[_<material>] ou Perto_<cor>...
        parts = o.name.split(".")[0].split("_")
        rgb, kind = linear(parts[1]), parts[2] if len(parts) > 2 else ""
        m = bpy.data.materials.new(o.name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = 0.3 if kind == "Metal" else 0.42
        b.inputs["Metallic"].default_value = 0.35 if kind == "Metal" else 0
        if kind == "Neon":
            b.inputs["Emission Color"].default_value = (*rgb, 1)
            b.inputs["Emission Strength"].default_value = 1.4
        o.data.materials.clear()
        o.data.materials.append(m)
        points += [o.matrix_world @ v.co for v in o.data.vertices]
    a = math.radians(turn)
    d = Vector((math.cos(a), math.sin(a), high)).normalized()
    look = (-d).to_track_quat("-Z", "Y")
    right, up = look @ Vector((1, 0, 0)), look @ Vector((0, 1, 0))
    xs, ys = [p.dot(right) for p in points], [p.dot(up) for p in points]
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * cell / (cell - 2 * pad)
    cam.data.clip_end = 500
    cam.location = right * (max(xs) + min(xs)) / 2 + up * (max(ys) + min(ys)) / 2 + d * 120
    cam.rotation_euler = look.to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    for energy, side, wide in ((3.2, 50, 0.15), (0.9, -70, 1.0)):
        sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
        sun.data.energy, sun.data.angle = energy, wide
        sun.rotation_euler = (math.radians(44), 0, a + math.radians(90 + side))
        sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.86, 1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.max_bounces, sc.cycles.use_denoising = 24, 3, True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = px
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def sticker(path, cell=CELL):
    """O contorno escuro em volta, e a figurinha no tamanho da célula."""
    im = Image.open(path).convert("RGBA")
    alpha = im.getchannel("A")
    wide = alpha.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: min(255, int(v * 1.6)))
    back = Image.new("RGBA", im.size, (*INK, 0))
    back.putalpha(wide)
    out = Image.alpha_composite(back, im).resize((cell, cell), Image.LANCZOS)
    # a cor embaixo do transparente é a do contorno: a beirada não clareia quando o jogo encolhe
    px = np.array(out)
    px[px[..., 3] == 0, :3] = INK
    return Image.fromarray(px)


def main(argv):
    if argv[:1] == ["--foto"]:  # um processo por foto (o Blender não divide a cena)
        addon_utils.enable("cycles", default_set=True)
        shot("Maquina" + argv[1], argv[2])
        return
    wanted = [int(a) for a in argv] or list(range(1, COUNT + 1))
    if os.path.exists(OUT):
        sheet = Image.open(OUT).convert("RGBA")
    else:
        sheet = Image.new("RGBA", (CELL * COLS, CELL * COLS), (*INK, 0))
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as pool:
        def one(n):
            path = os.path.join(tmp, f"{n}.png")
            subprocess.run([sys.executable, os.path.abspath(__file__), "--foto", str(n), path], check=True, stdout=subprocess.DEVNULL)
            return n, sticker(path)
        for n, picture in pool.map(one, wanted):
            sheet.paste(picture, ((n - 1) % COLS * CELL, (n - 1) // COLS * CELL))
    sheet.save(OUT, optimize=True)


if __name__ == "__main__":
    main(sys.argv[1:])
