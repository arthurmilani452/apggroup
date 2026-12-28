"""A onça-pintada da tropa fora do Roblox (art/blender/Onca.py, Config.BeastLook, Shared/BeastClips), para as fotos de estudo.

  python3 avenida/tools/preview/onca.py saida.png [clipe[@segundo][:giro] ...] [--aceso] [--tamanho=1600x900] [--passo=9] [--meio=2.6] [--acima=2] [--largo=12] [--amostras=16]
Rode da pasta do repositório. Sem clipe, em pé parada. giro em graus (0 = de frente para a câmera, 90 = de lado, 180 = de costas). --aceso = viu o ladrão: os olhos, as joias e a sirene
acesos. --linhas = em quantas filas.
"""
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(AVENIDA, "art", "blender"))
import pedestres  # noqa: E402

BONES = ("TailA", "TailB", "Torso", "Hip", "Head", "Jaw", "ArmR", "ArmL", "ForeR", "ForeL", "HandR", "HandL", "LegR", "LegL", "ShinR", "ShinL", "FootR", "FootL")
REST = [0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1]
LAMPS = {"HeadOlho": (96, 226, 255), "HeadIris": (255, 255, 255), "HeadLuz": (96, 226, 255), "TorsoLuz": (96, 226, 255), "TorsoSirene": (255, 36, 48), "TorsoGiro": (36, 110, 255)}


def bone_of(label):
    return next(b for b in BONES if label.startswith(b))


def ask(asks):
    """As poses do Lune (onca.luau): para cada pedido, onde está cada osso."""
    tmp = os.environ.get("TMPDIR") or "/tmp"
    a, b = os.path.join(tmp, "onca_%d_a.json" % os.getpid()), os.path.join(tmp, "onca_%d_b.json" % os.getpid())
    with open(a, "w", encoding="utf-8") as f:
        json.dump({"asks": asks}, f)
    try:
        subprocess.run([os.path.expanduser("~/.local/bin/lune"), "run", "avenida/tools/preview/onca", a, b], cwd=os.path.dirname(AVENIDA), check=True)
        with open(b, encoding="utf-8") as f:
            return json.load(f)
    finally:
        for p in (a, b):
            if os.path.exists(p):
                os.remove(p)


class Jaula(pedestres.Studio):
    def __init__(self):
        import lowpoly as lp

        self.lp = lp
        self.models = {m.name: m for m in __import__("Onca").build()}
        self.mats = {}

    def beast(self, frames=None, at=(0, 0, 0), yaw=0.0, lit=False, hide=("HeadPisca",), beat=None):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for g in self.models["PolOnca"].groups.values():
            if g.get("exact") or g["label"] in hide:
                continue
            m = (frames or {}).get(bone_of(g["label"]), REST)

            def world(v, m=m):
                q = [m[r] + m[3 + r * 3] * v[0] + m[4 + r * 3] * v[1] + m[5 + r * 3] * v[2] for r in range(3)]
                return (at[0] + q[0] * c + q[2] * s, at[1] + q[1], at[2] - q[0] * s + q[2] * c)
            glow = LAMPS.get(g["label"]) if lit else None
            if glow and beat is not None and g["label"] == ("TorsoSirene", "TorsoGiro")[1 - beat]:
                glow = None
            self.mesh(g["bm"], glow or g["color"], "Neon" if glow else g["material"], world)


def main(argv):
    opts = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in argv if a.startswith("--"))
    args = [a for a in argv if not a.startswith("--")]
    cast = []
    for w in args[1:] or [":30"]:
        clip, _, yaw = w.partition(":")
        kind, _, t = clip.partition("@")
        cast.append((kind, float(t or 0), float(yaw or opts.get("giro", 30))))
    poses = ask([{"kind": k, "t": t} for k, t, _ in cast])["poses"] if any(k for k, _, _ in cast) else [None] * len(cast)
    studio = Jaula()
    studio.reset()
    gap, lines = float(opts.get("passo", 9)), int(opts.get("linhas", 1))
    row = math.ceil(len(cast) / lines)
    tall = float(opts.get("alto", 7.5))
    for k, ((_, _, yaw), pose) in enumerate(zip(cast, poses)):
        shift = float(opts.get("centro", 1.6))  # o meio do bicho fica atrás da raiz
        r = math.radians(yaw)
        x, y = ((row - 1) / 2 - k % row) * gap, (lines - 1 - k // row) * tall
        studio.beast(pose, (x - shift * math.sin(r), y, -shift * math.cos(r)), yaw, "aceso" in opts, beat=int(opts["batida"]) if "batida" in opts else None)
    w, h = (int(v) for v in opts.get("tamanho", "1600x900").split("x"))
    if lines == 1:
        studio.ground()
    wide = float(opts.get("largo", row * gap + 3))
    mid = float(opts.get("meio", 2.6)) + (lines - 1) * tall / 2
    dist = 14 + wide
    studio.render(args[0], (0, mid + float(opts.get("acima", 2.4)), -dist), (0, mid, 0), 2 * math.degrees(math.atan(wide * 0.5 / dist)), (w, h), int(opts.get("amostras", 16)), flat=wide if "chapado" in opts else None)


if __name__ == "__main__":
    main(sys.argv[1:])
