"""
As prateleiras da estante de troféus (art/blender/Estante.py) para a tela da coleção: duas imagens de 1024 x 1010, uma faixa de 202 por zona, de cima
para baixo. A pobre (enquanto falta troféu) e a rica (completa), de frente, um pouco de cima. As mesmas do jogo: mudou o modelo, rode de novo.
Saída: avenida/art/kit/toy_prateleira_pobre.png e toy_prateleira_rica.png (quem corta: StarterPlayerScripts/ShelfPanel, Config.UI.Shelf.Board).

  python3 avenida/art/telas3d/prateleiras.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path[:0] = [HERE, os.path.join(HERE, "..", "blender")]
KIT = os.path.join(HERE, "..", "kit")
W, H, TALL = 1024, 202, 1.42  # a faixa, em pixels, e a altura dela em studs
LOW = 0.34  # quanto aparece embaixo do tampo


def strip(label, zone, front, path):
    import math
    import bpy
    from mathutils import Vector
    import lowpoly as lp
    import Estante
    lp.reset_scene()
    m = Estante.build()
    for o in list(m.realize()):
        name = o.name.split("_")[0].replace("Perto", "")
        if name != f"{label}{zone}" and name != "Poste":
            bpy.data.objects.remove(o)
    sc = bpy.context.scene
    for o in list(sc.objects):
        if o.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(o)
    top = Estante.TOPS[zone - 1]
    d = (front + Vector((0, 0, 0.16))).normalized()
    look = (-d).to_track_quat("-Z", "Y")
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = TALL * W / H
    cam.data.clip_end = 200
    cam.location = Vector((0, 0, top - LOW + TALL / 2)) + d * 40
    cam.rotation_euler = look.to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    for energy, side, wide in ((3.0, 34, 0.12), (1.0, -48, 1.0)):
        sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
        sun.data.energy, sun.data.angle = energy, wide
        a = math.atan2(front.y, front.x)
        sun.rotation_euler = (math.radians(40), 0, a + math.radians(90 + side))
        sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.86, 1, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.max_bounces, sc.cycles.use_denoising = 32, 3, True
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W * 2, H * 2, 100
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def lp_front():
    """Para onde a frente do jogo (+Z) aponta no Blender desta pasta."""
    from mathutils import Vector
    import lowpoly as lp
    m = lp.Model("Seta")
    m.box("Seta", (1, 0, 0), (0.1, 0.1, 0.1), (0, 0, 5))
    pts = [o.matrix_world @ v.co for o in m.realize() for v in o.data.vertices]
    c = sum(pts, Vector()) / len(pts)
    return Vector((c.x, c.y, 0)).normalized()


def main():
    import tempfile
    import bpy
    import addon_utils
    import numpy as np
    from PIL import Image
    addon_utils.enable("cycles", default_set=True)
    front = lp_front()
    for name, label in (("pobre", "Pobre"), ("rica", "Rico")):
        sheet = Image.new("RGBA", (W, H * 5), (36, 22, 74, 0))
        with tempfile.TemporaryDirectory() as tmp:
            for zone in range(1, 6):
                path = os.path.join(tmp, f"{zone}.png")
                strip(label, zone, front, path)
                sheet.paste(Image.open(path).convert("RGBA").resize((W, H), Image.LANCZOS), (0, (zone - 1) * H))
        px = np.array(sheet)
        px[px[..., 3] == 0, :3] = (36, 22, 74)
        Image.fromarray(px).save(os.path.join(KIT, f"toy_prateleira_{name}.png"), optimize=True)


if __name__ == "__main__":
    main()
