#!/usr/bin/env python3
"""
Fotos de estudo do povo da rua (Config.PedestrianLook): os modelos do avenida/art/blender/Pedestres.py (e os refeitos, PovoA.py e PovoB.py) vestidos, pintados e
nas poses dos clipes do jogo (pedestres.luau), num fundo liso, pelo Cycles.

    python3 avenida/tools/preview/pedestres.py <foto.png> [quem ...] [--clipe=Nome@segundo] [--tamanho=1400x800] [--amostras=24] [--giro=20] [--longe=0] [--linhas=1]
    quem = Id[:clipe@segundo[:giro]]     sem ninguém, a turma toda; --longe=40 = a câmera a 40 studs, como se vê da rua;
    --linhas=4 = folha de poses, uma linha em cima da outra

É ESTUDO: a luz é a do Blender. A prova é no Roblox.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.abspath(os.path.join(HERE, "..", ".."))
ROOT = os.path.dirname(AVENIDA)
LUNE = os.path.expanduser("~/.local/bin/lune")
sys.path.insert(0, os.path.join(AVENIDA, "art", "blender"))
SUSTO, EYES = "Susto", ("Olho", "Pupila", "HeadOlho", "HeadPupila")
HALVES = ("PovoA", "PovoB")  # o povo refeito, uma metade em cada arquivo do Blender
WIDE, SCREAM = 1.22, 2.2  # Config.PedestrianLook.Scare: os olhos arregalados e a boca do Scream


def ask_lune(asks):
    with tempfile.TemporaryDirectory() as folder:
        a, b = os.path.join(folder, "ida.json"), os.path.join(folder, "volta.json")
        with open(a, "w", encoding="utf-8") as f:
            json.dump(dict(asks=asks), f)
        subprocess.run([LUNE, "run", "avenida/tools/preview/pedestres.luau", a, b], cwd=ROOT, check=True)
        with open(b, encoding="utf-8") as f:
            return json.load(f)


def limb_of(label):
    limbs = {"Root": "HumanoidRootPart", "Head": "Head", "Torso": "UpperTorso", "Hip": "LowerTorso"}
    for side, long in (("R", "Right"), ("L", "Left")):
        limbs.update({"Arm" + side: long + "UpperArm", "Fore" + side: long + "LowerArm", "Hand" + side: long + "Hand", "Leg" + side: long + "UpperLeg", "Shin" + side: long + "LowerLeg", "Foot" + side: long + "Foot"})
    for n in (5, 4, 3):
        if label[:n] in limbs:
            return limbs[label[:n]]
    raise SystemExit("rótulo sem membro: " + label)


class Studio:
    """As malhas dos modelos (no quadro do boneco em pé) e a cena do Blender."""

    def __init__(self, only=None):
        import Pedestres
        import lowpoly as lp

        self.lp, self.P = lp, Pedestres
        self.models = {}
        for m in [m for made in (Pedestres, *(__import__(h) for h in HALVES if os.path.exists(os.path.join(AVENIDA, "art", "blender", h + ".py")))) for m in made.build(only)]:
            self.models[m.name] = m
        self.mats = {}

    def place(self, look, person, limb, v):
        s = person.get("Scale") or [1, 1]
        if limb == "Head":
            neck = next(r[3] for r in look["Rig"]["Joints"] if r[0] == "Neck")
            k = person.get("Head") or 1
            return (neck[0] * s[1] + (v[0] - neck[0]) * k, neck[1] * s[0] + (v[1] - neck[1]) * k, neck[2] * s[1] + (v[2] - neck[2]) * k)
        return (v[0] * s[1], v[1] * s[0], v[2] * s[1])

    def reset(self):
        import bpy

        self.lp.reset_scene()
        self.mats = {}
        self.col = bpy.context.scene.collection

    def material(self, color, kind):
        key = (tuple(color), kind)
        if key not in self.mats:
            self.mats[key] = self.lp.make_material("m%d" % len(self.mats), color, kind)
        return self.mats[key]

    def mesh(self, bm, color, kind, where):
        import bpy

        lp = self.lp
        mesh = bpy.data.meshes.new("p")
        bm.to_mesh(mesh)
        b = lp.bmesh.new()
        b.from_mesh(mesh)
        for v in b.verts:
            v.co = where(v.co)
        lp.bmesh.ops.transform(b, matrix=lp.ROBLOX_TO_BLENDER, verts=b.verts)
        lp.face_out(b)
        b.normal_update()
        for f in b.faces:
            f.smooth = True
        for e in b.edges:
            e.smooth = e.is_manifold and e.calc_face_angle(math.pi) <= lp.ORGANIC_ANGLE
        b.to_mesh(mesh)
        b.free()
        mesh.materials.append(self.material(color, kind))
        obj = bpy.data.objects.new("p", mesh)
        self.col.objects.link(obj)

    def actor(self, data, person, pose, at=(0, 0, 0), yaw=0.0, scared=False, hide=(), props=None):
        """props: {rótulo: função (x, y, z) -> (x, y, z)} para a peça que se mexe sozinha (a bola)."""
        look, who = data["look"], data["look"]["People"][person]
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

        def world(limb, v, mirror=False, move=None, tall=None):
            v = (-v[0], v[1], v[2]) if mirror else (v[0], v[1], v[2])
            if tall:  # o susto arregala os olhos e abre a boca: a peça cresce para cima e para baixo do meio dela
                v = (v[0], tall[0] + (v[1] - tall[0]) * tall[1], v[2])
            x, y, z = self.place(look, who, limb, v)
            if move:
                x, y, z = move(x, y, z)
            m = pose[limb]
            q = [m[r] + m[3 + r * 3] * x + m[4 + r * 3] * y + m[5 + r * 3] * z for r in range(3)]
            return (at[0] + q[0] * c + q[2] * s, at[1] + q[1], at[2] - q[0] * s + q[2] * c)

        kit = self.models[look.get("Body") or "PedCorpo"].groups
        mouth = who.get("Wear", {}).get("Mouth", look["Wear"]["Mouth"])
        for piece in data["pieces"][person]:
            if who.get("Eyes") and piece["piece"] in EYES:  # os olhos dele vêm no modelo só dele
                continue
            if piece["piece"] in (mouth if scared else (SUSTO,)) or (scared and piece["piece"] == SUSTO and who.get("Scream")):
                continue
            for g in kit.values():
                if g["label"] == piece["piece"]:
                    tall = (self.middle(g["bm"]), WIDE) if scared and piece["piece"] in EYES else None
                    self.mesh(g["bm"], piece.get("color") or g["color"], g["material"], lambda v, p=piece, tall=tall: world(p["limb"], v, p["left"], tall=tall))
        for g in self.models[who["Model"]].groups.values():
            if g.get("exact") or g["label"] in hide:
                continue
            limb = limb_of(g["label"])
            tall = (self.middle(g["bm"]), SCREAM if g["label"] == who.get("Scream") else WIDE) if scared and g["label"] in (who.get("Scream"), *EYES) else None
            self.mesh(g["bm"], g["color"], g["material"], lambda v, limb=limb, tall=tall, move=(props or {}).get(g["label"]): world(limb, v, move=move, tall=tall))

    @staticmethod
    def middle(bm):
        ys = [v.co.y for v in bm.verts]
        return (min(ys) + max(ys)) / 2

    def ground(self, color=(214, 206, 192), size=400, y=0.0, deep=None):
        import bpy

        mesh = bpy.data.meshes.new("chao")
        h, d = size / 2, (deep or size) / 2
        mesh.from_pydata([(-h, -d, y), (h, -d, y), (h, d, y), (-h, d, y)], [], [(0, 1, 2, 3)])
        mesh.materials.append(self.material(color, ""))
        self.col.objects.link(bpy.data.objects.new("chao", mesh))

    def render(self, out, cam, target, fov=30, size=(1400, 800), samples=24, sky=(0.62, 0.8, 0.98), flat=None):
        """flat = a câmera sem perspectiva, com essa largura em studs (as folhas de poses)."""
        import bpy
        from mathutils import Vector

        lp = self.lp
        lp._enable_cycles()
        scene = bpy.context.scene
        turn = lp.ROBLOX_TO_BLENDER.to_3x3()
        eye, look = turn @ Vector(cam), turn @ Vector(target)
        data = bpy.data.cameras.new("cam")
        data.angle = math.radians(fov)
        data.clip_end = 1000
        if flat:
            data.type, data.ortho_scale = "ORTHO", flat * max(1, size[1] / size[0])
        obj = bpy.data.objects.new("cam", data)
        obj.location = eye
        obj.rotation_euler = (look - eye).to_track_quat("-Z", "Y").to_euler()
        self.col.objects.link(obj)
        scene.camera = obj
        for name, toward, energy, angle in (("Sol", Vector((-0.55, 1.1, -0.75)), 3.6, 6), ("Contra", Vector((0.8, 0.5, 0.9)), 1.1, 20)):
            light = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
            light.data.energy, light.data.angle = energy, math.radians(angle)
            light.rotation_euler = (-(turn @ toward).normalized()).to_track_quat("-Z", "Y").to_euler()
            self.col.objects.link(light)
        world = bpy.data.worlds.new("w")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (*sky, 1)
        bg.inputs["Strength"].default_value = 0.75
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.max_bounces = 3
        try:
            scene.cycles.use_denoising = True
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception:  # noqa: BLE001  sem o limpador de ruído nesta máquina
            scene.cycles.use_denoising = False
        scene.render.resolution_x, scene.render.resolution_y = size
        scene.view_settings.view_transform = "Standard"
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = os.path.abspath(out)
        bpy.ops.render.render(write_still=True)


def ball(b, home=(0.36, 0.42, -1.0)):
    """A bola do craque (PedClips.Ball): sai do lugar do desenho para x, y, z e gira."""
    if not b:
        return None
    c, s = math.cos(b[3]), math.sin(b[3])

    def move(x, y, z):
        dy, dz = y - home[1], z - home[2]
        return (b[0] + x - home[0], b[1] + dy * c - dz * s, b[2] + dy * s + dz * c)
    return {"RootBola": move, "RootGomos": move}


def main(argv):
    opts = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in argv if a.startswith("--"))
    args = [a for a in argv if not a.startswith("--")]
    out, who = args[0], args[1:]
    look = ask_lune([])["look"]
    ids = [p["Id"] for p in look["People"]]
    cast = []
    for w in who or ids:
        bits = w.split(":")
        clip = (bits[1] if len(bits) > 1 and bits[1] else opts.get("clipe", "")).replace("*", bits[0])
        name, _, t = clip.partition("@")
        cast.append((ids.index(bits[0]), name, float(t or 0), float(bits[2]) if len(bits) > 2 else float(opts.get("giro", 20))))
    data = ask_lune([dict(person=p + 1, clip=c, t=t) for p, c, t, _ in cast])
    studio = Studio()
    studio.reset()
    gap = float(opts.get("passo", 3.4))
    w, h = (int(v) for v in opts.get("tamanho", "1400x800").split("x"))
    lines = int(opts.get("linhas", 1))
    row = math.ceil(len(cast) / lines)
    tall = float(opts.get("alto", 6.6))
    for k, (p, clip, _, yaw) in enumerate(cast):
        where = ((row - 1) / 2 * gap - (k % row) * gap, (lines - 1 - k // row) * tall, 0)
        fear = clip.startswith("Ped") and ("Susto" in clip or "Fuga" in clip)
        studio.actor(data, p, data["poses"][k], where, yaw, scared=fear, hide=look["People"][p].get("Wink", ()), props=ball(data["balls"][k]))
    samples = int(opts.get("amostras", 24))
    if lines > 1 or "plana" in opts:  # folha de poses: uma linha em cima da outra
        for k in range(lines):
            studio.ground(y=k * tall, deep=3.4, size=row * gap)
        mid = (lines * tall - 0.7) / 2
        studio.render(out, (0, mid + 14, -60), (0, mid, 0), size=(w, h), samples=samples, flat=max(row * gap, lines * tall * w / h))
        return
    studio.ground()
    wide = max(len(cast) * gap, 7 * w / h)
    far = float(opts.get("longe", 0))
    dist = far or 16 + wide * 0.9
    fov = 2 * math.degrees(math.atan(wide * 0.52 / dist)) if not far else 70
    studio.render(out, (0, 4.2 if not far else 9, -dist), (0, 2.7, 0), fov, (w, h), samples)


if __name__ == "__main__":
    main(sys.argv[1:])
