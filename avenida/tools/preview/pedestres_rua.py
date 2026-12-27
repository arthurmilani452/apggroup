#!/usr/bin/env python3
"""
O povo da rua (Config.PedestrianLook) na rua do mapa de estudo: cada pessoa, na pose de um clipe do jogo (pedestres.py), vira um FBX de passagem e entra no
mapa da prévia pelo filme do render.mjs.

    python3 avenida/tools/preview/export.py <lugar.rbxlx> mapa.json
    python3 avenida/tools/preview/pedestres_rua.py mapa.json <pasta> [cena ...] [--tamanho=1280x720] [--antes]
    cenas: praca, bairro, praia, deserto, neon, nobre, cheia (os 7 que andam no Bairro na mesma calçada), susto (tocou o alarme da Pastelaria: o pulo),
    jogo (o mesmo susto na câmera de quem joga) e fuga (a corrida). --antes = no mesmo lugar, os corpos de antes (o R15 liso do Roblox com a camisa
    pintada, commit f141f5b), para comparar

É ESTUDO: a luz é a da prévia e os corpos de antes são desenhados pelas medidas do R15. A prova é no Roblox.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import abertura  # noqa: E402
import pedestres  # noqa: E402
from roubo import at, turn  # noqa: E402

OUT = os.path.join(pedestres.AVENIDA, "art", "blender", "out")
WALK, Z = 0.3, 19.5  # o chão e o meio da calçada
# câmera (de onde, para onde, lente), hora, zona e quem está na foto: (Id, clipe, segundo, x, z, giro em graus); giro 90 = anda para -X, -90 = para +X
SCENES = dict(
    praca=dict(cam=(-10, 5.6, 27, 0.4, 3.3, 12, 40), hour=14, zone=0,
               who=[("Vo", "Anda", 0.2, -5.6, 14.6, 120), ("Craque", "Mania", 0.5, -0.4, 15.6, 165), ("Estudante", "Anda", 0.1, 4.6, 13.8, 120), ("Executivo", "Anda", 0.25, 9.6, 14.8, 105)]),
    bairro=dict(cam=(103.4, 5.4, -8.4, 113.4, 3.5, -21.4, 42), hour=14, zone=1,
                who=[("Jardineiro", "Anda", 0.2, 108.2, -20.4, 120), ("Vo", "Mania", 0.6, 112.4, -19.8, 150), ("Entregador", "Anda", 0.1, 116.6, -20.6, 110), ("Executivo", "Mania", 0.9, 121.2, -20.2, 140)]),
    praia=dict(cam=(258.4, 5.4, -8.4, 268.4, 3.5, -21.4, 42), hour=14, zone=2,
               who=[("Surfista", "Anda", 0.2, 263.4, -20.4, 120), ("Vendedor", "Mania", 0.5, 267.8, -19.8, 155), ("Turista", "Mania", 0.9, 272.2, -20.6, 120), ("Estudante", "Anda", 0.1, 276.8, -20.0, 100)]),
    deserto=dict(cam=(549.4, 5.4, -8.4, 559.4, 3.6, -21.4, 42), hour=14, zone=3,
                 who=[("Turista", "Anda", 0.2, 554.6, -20.2, 120), ("Roqueiro", "Mania", 0.4, 558.8, -19.8, 155), ("Entregador", "Mania", 0.8, 563.2, -20.4, 135), ("Estudante", "Mania", 0.6, 567.6, -20.2, 135)]),
    neon=dict(cam=(704.4, 5.4, 8.4, 714.4, 3.6, 21.4, 42), hour=18.5, zone=4,
              who=[("DJ", "Mania", 0.4, 709.6, 20.0, 30), ("Roqueiro", "Anda", 0.2, 713.8, 20.4, 60), ("Estudante", "Anda", 0.35, 718.2, 20.0, 60), ("Executivo", "Anda", 0.1, 722.6, 20.6, 70)]),
    nobre=dict(cam=(895, 5.4, -8.4, 905, 3.5, -21.4, 42), hour=14, zone=5,
               who=[("Madame", "Anda", 0.2, 900.2, -20.0, 120), ("Jardineiro", "Mania", 0.7, 904.6, -20.4, 145), ("Executivo", "Anda", 0.3, 909.0, -20.0, 110), ("Vo", "Anda", 0.1, 913.4, -20.6, 110)]),
    cheia=dict(cam=(102, 5.8, -7.2, 112.4, 3.1, -19.6, 40), hour=14, zone=1,
               who=[("Vo", "Anda", 0.2, 106.0, -18.7, 125), ("Craque", "Mania", 0.5, 110.0, -21.2, 150), ("Jardineiro", "Anda", 0.2, 111.4, -18.6, 118), ("Estudante", "Mania", 0.6, 116.4, -21.2, 140),
                    ("Vendedor", "Mania", 0.5, 116.6, -18.7, 135), ("Entregador", "Anda", 0.1, 122.6, -21.0, 115), ("Executivo", "Mania", 0.9, 122.2, -18.6, 130)]),
    # o alarme da Pastelaria (porta em X 195, Z 24, do outro lado da rua): primeiro o pulo, olhando para a porta, e depois a corrida para longe dela
    susto=dict(cam=(193.4, 5.2, -4.4, 194.2, 4.3, -20, 40), hour=14, zone=1, extra=["--alarme=Pastelaria"],
               who=[("Vo", "Susto", 0.2, 200.6, -19.4, 173), ("Executivo", "Susto", 0.26, 196.4, -20.2, 179), ("Estudante", "Susto", 0.22, 192.2, -19.2, 184), ("Craque", "Susto", 0.17, 188.0, -20.0, 189)]),
    # o mesmo susto visto como na tela do jogo: a câmera de quem joga (lente 70, uns 20 studs para trás)
    jogo=dict(cam=(208, 8.6, -1.5, 207.4, 4.8, -19.8, 70), hour=14, zone=1, extra=["--alarme=Pastelaria"],
              who=[("Vo", "Susto", 0.2, 216.4, -19.2, 163), ("Executivo", "Susto", 0.26, 211.3, -20.2, 172), ("Estudante", "Susto", 0.22, 207.1, -19.2, 180), ("Craque", "Susto", 0.17, 200.6, -20.0, 187)]),
    fuga=dict(cam=(220.4, 5.2, -7.6, 210.2, 3.8, -20.8, 42), hour=14, zone=1, extra=["--alarme=Pastelaria"],
              who=[("Vo", "Fuga", 0.45, 215.4, -20.2, -105), ("Vendedor", "Fuga", 0.3, 211.2, -19.6, -105), ("Entregador", "Fuga", 0.12, 206.8, -20.8, -102), ("Jardineiro", "Fuga", 0.3, 202.2, -19.8, -100), ("Craque", "Fuga", 0.3, 197.6, -20.6, -100)]),
)
# os corpos de antes, na ordem das roupas: camisa, calça, cabelo, pele, manga curta, boné, bermuda
OLD = [("FF8C3C", "3C5C96", "3C281C", "FFD6B4", True, None, False), ("2EBEB4", "C4B080", "181618", "8C5C3C", False, None, False), ("FF6FB5", "F0EEE6", "E6BE64", "EAB892", False, None, False),
       ("FFCD3C", "3E404C", "281E18", "C68C64", True, "C83232", False), ("965ADC", "22222C", "6E4628", "6E4830", False, None, False)]


class Baker(pedestres.Studio):
    """A pessoa inteira num FBX: uma malha por cor, com a cor no nome (o render.mjs pinta pelo nome)."""

    def mesh(self, bm, color, kind, where):
        import bpy

        key = ("%02X%02X%02X" % tuple(color), "Neon" if kind == "Neon" else "")
        b = self.bags.setdefault(key, self.lp.bmesh.new())
        mesh = bpy.data.meshes.new("t")
        bm.to_mesh(mesh)
        for v in mesh.vertices:
            v.co = where(v.co)
        part = self.lp.bmesh.new()
        part.from_mesh(mesh)
        self.lp.face_out(part)
        part.to_mesh(mesh)
        part.free()
        b.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)

    def bake(self, path, *args, **kw):
        import bpy

        lp = self.lp
        self.reset()
        self.bags = {}
        self.actor(*args, **kw)
        for n, ((hexa, kind), b) in enumerate(self.bags.items()):
            lp.bmesh.ops.transform(b, matrix=lp.ROBLOX_TO_BLENDER, verts=b.verts)
            b.normal_update()
            for f in b.faces:
                f.smooth = True
            for e in b.edges:
                e.smooth = e.is_manifold and e.calc_face_angle(3.2) <= lp.ORGANIC_ANGLE
            mesh = bpy.data.meshes.new("Cor%d_%s%s" % (n, hexa, "_" + kind if kind else ""))
            b.to_mesh(mesh)
            b.free()
            mesh.materials.append(bpy.data.materials.new(mesh.name))
            self.col.objects.link(bpy.data.objects.new(mesh.name, mesh))
        lp.export_fbx(path)


def before(base, look, step, sizes, folder):
    """O corpo de antes, andando: o R15 liso, o cabelo em cima e a carinha do Roblox."""
    shirt, pants, hair, skin, short, cap, shorts = look
    walk = {k: ([v[0] * 0.5, *v[1:]] if "Shoulder" in k or "Hip" in k else [v[0] * 0.3, *v[1:]] if "Elbow" in k or "Knee" in k else v) for k, v in abertura.run_pose(step, 2).items()}
    parts = abertura.lune("poses.luau", [dict(base=walk)], folder)[0]["parts"]
    root, out = abertura.mul(base, at(0, abertura.HIP, 0)), []
    for name, cf in parts.items():
        if name == "HumanoidRootPart":
            continue
        color = (skin if name == "Head" or "Hand" in name or (short and "LowerArm" in name) or (shorts and "LowerLeg" in name) else "2E2E36" if "Foot" in name
                 else pants if "Leg" in name or name == "LowerTorso" else shirt)
        out.append(abertura.part(5, abertura.mul(root, cf), sizes[name], color, radius=0.42 if name == "Head" else 0.06))
    head = abertura.mul(root, parts["Head"])
    r = max(sizes["Head"][0], sizes["Head"][2]) / 2 + 0.06
    out.append(abertura.part(2, abertura.mul(head, abertura.place(0, sizes["Head"][1] / 2 - 0.12, 0.04, 0, 0, 90)), (0.5, r * 2, r * 2), cap or hair))
    if cap:
        out.append(abertura.part(1, abertura.mul(head, at(0, sizes["Head"][1] / 2 - 0.3, -r - 0.2)), (sizes["Head"][0] * 0.9, 0.08, 0.6), cap))
    front = -sizes["Head"][2] / 2 - 0.005
    for x, y, w, h in ((-0.2, 0.12, 0.13, 0.24), (0.2, 0.12, 0.13, 0.24), (0, -0.24, 0.36, 0.06), (-0.2, -0.19, 0.07, 0.1), (0.2, -0.19, 0.07, 0.1)):
        out.append(abertura.part(5, abertura.mul(head, at(x, y, front)), (w, h, 0.03), "1E1E22", radius=0.02))
    return out


def main(argv):
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv if a.startswith("--"))
    args = [a for a in argv if not a.startswith("--")]
    scene, out, names = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2:] or list(SCENES)
    old = "antes" in opts
    os.makedirs(out, exist_ok=True)
    with open(scene, encoding="utf-8") as f:
        data = json.load(f)
    data["pedestrians"]["zones"] = {} if isinstance(data["pedestrians"]["zones"], dict) else []
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    with tempfile.TemporaryDirectory() as folder:
        for f in os.listdir(OUT):
            os.symlink(os.path.join(OUT, f), os.path.join(folder, f))
        cast = [(name, w) for name in names for w in SCENES[name]["who"]]
        look = pedestres.ask_lune([])["look"]
        ids = [p["Id"] for p in look["People"]]
        frames = {name: dict(cam=[*SCENES[name]["cam"], 0], parts=[], models=[], puffs=[], lights=[list(v) for v in SCENES[name].get("lights", [])]) for name in names}
        if old:
            for k, (name, (_, _, _, x, z, yaw)) in enumerate(cast):
                frames[name]["parts"] += before(abertura.place(x, WALK, z, 0, yaw), OLD[k % len(OLD)], 0.6 + k * 1.3, sizes, folder)
        else:
            posed = pedestres.ask_lune([dict(person=ids.index(w[0]) + 1, clip="Ped%s%s" % (w[0], w[1]), t=w[2]) for _, w in cast])
            studio = Baker()
            for k, (name, (who, clip, _, x, z, yaw)) in enumerate(cast):
                model = "Rua%d" % k
                studio.bake(os.path.join(folder, model + ".fbx"), posed, ids.index(who), posed["poses"][k], scared=clip in ("Susto", "Fuga"),
                            hide=look["People"][ids.index(who)].get("Wink", ()), props=pedestres.ball(posed["balls"][k]))
                frames[name]["models"].append(dict(name=model, at=abertura.place(x, WALK, z, 0, yaw), scale=1, moves={}))
        plan = os.path.join(folder, "mapa.json")
        with open(plan, "w", encoding="utf-8") as f:
            json.dump(data, f)
        runs = {}  # as fotos da mesma hora e com as mesmas opções saem de uma carga só do mapa
        for name in names:
            runs.setdefault((SCENES[name]["hour"], *SCENES[name].get("extra", [])), []).append(name)
        for (hour, *extra), group in runs.items():
            film = os.path.join(folder, "filme.json")
            with open(film, "w", encoding="utf-8") as f:
                json.dump(dict(luz=None, frames=[dict(frames[n], luz=dict(pos=frames[n]["cam"][:3], target=frames[n]["cam"][3:6], zone=SCENES[n]["zone"])) for n in group]), f)
            shots = os.path.join(folder, "fotos")
            with turn():
                subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), plan, shots, "--tamanho=" + opts.get("tamanho", "1280x720"), "--clock=%g" % hour, *extra, "--filme=" + film],
                               check=True, env=dict(os.environ, AVENIDA_MODELS_DIR=folder))
            for i, n in enumerate(group):
                os.replace(os.path.join(shots, "q%04d.png" % i), os.path.join(out, n + ("_antes" if old else "") + ".png"))
    print(len(names), "fotos em", out)


if __name__ == "__main__":
    main(sys.argv[1:])
