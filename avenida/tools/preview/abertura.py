#!/usr/bin/env python3
"""
Fotos de estudo da cena de abertura (Config.Opening): o mapa da prévia, com a câmera, os atores e os modelos de cada quadro.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/abertura.py mapa.json <pasta> [quadro:segundo[@x,y,z:x,y,z] ...]     # sem nada: um instante de cada quadro
                                                                                             # @posição:alvo = procurar outra câmera

É ESTUDO DE COMPOSIÇÃO: os bonecos são de blocos (no jogo é o próprio avatar de quem joga e os policiais do mapa) e a luz é a da prévia.
As contas são as do jogo (abertura.luau lê o OpeningRules e o Config; as poses são as do BodyClips). A prova é no Roblox.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LUNE = os.path.expanduser("~/.local/bin/lune")

SKIN, SHOE = "F0C088", "3A2A28"
HIP = 2.95  # do chão ao meio do tronco no boneco R15 padrão
ROBBER = dict(shirt="2B2F4A", pants="3B3F5E", stripe="F4F1E6")
COP = dict(shirt="2E63C8", pants="1E2A55", stripe=None)


def lune(script, ask, folder):
    a, b = os.path.join(folder, "ida.json"), os.path.join(folder, "volta.json")
    with open(a, "w", encoding="utf-8") as f:
        json.dump(ask, f)
    subprocess.run([LUNE, "run", "avenida/tools/preview/" + script, a, b], cwd=ROOT, check=True)
    with open(b, encoding="utf-8") as f:
        return json.load(f)


def run_pose(phase, lean=8):
    """Uma passada da corrida (no jogo é a animação de correr do Roblox)."""
    s, c = math.sin(phase), math.cos(phase)
    return {
        "Root": [-lean, 0, 0, 0, 0.12 * abs(c), 0], "Waist": [-6, 10 * s, 0], "Neck": [10, -8 * s, 0],
        "RightHip": [18 + 52 * s, 0, 0], "RightKnee": [-(24 + 66 * max(0, -s) + 20 * max(0, c)), 0, 0],
        "LeftHip": [18 - 52 * s, 0, 0], "LeftKnee": [-(24 + 66 * max(0, s) + 20 * max(0, -c)), 0, 0],
        "RightShoulder": [-58 * s, 0, 8], "RightElbow": [84, 0, 0], "LeftShoulder": [58 * s, 0, -8], "LeftElbow": [84, 0, 0],
    }


STAND = {"RightShoulder": [4, 0, 6], "LeftShoulder": [4, 0, -6], "RightElbow": [10, 0, 0], "LeftElbow": [10, 0, 0]}


def mul(a, b):
    o = [0] * 12
    for r in range(3):
        m = a[3 + r * 3:6 + r * 3]
        o[r] = a[r] + sum(m[k] * b[k] for k in range(3))
        for c in range(3):
            o[3 + r * 3 + c] = sum(m[k] * b[3 + k * 3 + c] for k in range(3))
    return o


def at(x, y, z, yaw=0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [x, y, z, c, 0, s, 0, 1, 0, -s, 0, c]


def row(shape, cf, size, color, material="SmoothPlastic", alpha=0):
    return [shape, *cf, *size, int(color, 16), material, alpha, 1]


def base_of(actor):
    x, y, z = actor["at"]
    return at(x, y + HIP, z, actor["yaw"])


def body(actor, parts, sizes):
    """As peças de um ator, no mundo."""
    look = ROBBER if actor["who"] == "Robber" else COP
    base = base_of(actor)
    out = []
    for name, cf in parts.items():
        if name == "HumanoidRootPart":
            continue
        color = SKIN if name == "Head" or "Hand" in name else SHOE if "Foot" in name else look["pants"] if "Leg" in name or name == "LowerTorso" else look["shirt"]
        size = [v * (0.98 if "Arm" in name or "Leg" in name else 1) for v in sizes[name]]
        out.append(row(1, mul(base, cf), size, color))

    def on(part, x, y, z, size, color, shape=1, material="SmoothPlastic"):
        out.append(row(shape, mul(mul(base, parts[part]), at(x, y, z)), size, color, material))

    for k in (-0.24, 0.24):
        on("Head", k, 0.1, -0.6, (0.2, 0.26, 0.05), "FFFFFF")
        on("Head", k * 0.9, 0.09, -0.64, (0.1, 0.15, 0.04), "14182C")
    if look is ROBBER:
        on("Head", 0, 0.12, 0, (1.2, 0.42, 1.21), "14182C")
        for k in (-0.24, 0.24):
            on("Head", k, 0.12, -0.62, (0.26, 0.24, 0.04), "FFFFFF")
            on("Head", k * 0.9, 0.1, -0.65, (0.12, 0.15, 0.04), "14182C")
        for k in (-0.45, 0.1, 0.62):
            on("UpperTorso", 0, k, 0, (1.98, 0.2, 1.04), look["stripe"])
        on("Head", 0, 0.62, 0, (1.24, 0.34, 1.24), "14182C")
    else:
        on("Head", 0, 0.62, 0, (1.4, 0.36, 1.4), "16204A")
        on("Head", 0, 0.46, -0.85, (1.15, 0.1, 0.5), "0E1430")
        on("Head", 0, 0.64, -0.71, (0.34, 0.26, 0.05), "FFC83D")
        on("UpperTorso", -0.5, 0.3, -0.52, (0.34, 0.38, 0.05), "FFC83D")
        on("LowerTorso", 0, 0.1, 0, (2.04, 0.3, 1.06), "14182C")
    return out, mul(base, parts["UpperTorso"])


def scene(base, frame, posed, sizes):
    """Uma cópia do mapa com o que a cena põe nele."""
    parts, swaps = list(base["parts"]), list(base["swaps"])

    def model(name, pos, yaw, scale=1):
        swaps.append(dict(name=name, model="Abertura/%d" % len(swaps), pos=pos, yaw=yaw, scale=max(0.01, scale), colors={}, alphas={}))

    if frame["id"] == "coroa":
        swaps = [s for s in swaps if not (s["name"] == "ItemCoroa" and abs(s["pos"][0] - 995) < 1.5 and abs(s["pos"][2] - 67) < 1.5)]
    for actor, pose in zip(frame["actors"], posed):
        rows, torso = body(actor, pose["parts"], sizes)
        parts += rows
        if actor["who"] == "Robber" and frame["id"] in ("loja", "rua", "casca", "coroa"):
            back = mul(torso, at(0, -0.1, 1.2))
            model("Malote", back[:3], actor["yaw"])
        if actor.get("crown"):
            top = mul(mul(base_of(actor), pose["parts"]["Head"]), at(0, 0.75, 0))
            model("Coroa", top[:3], actor["yaw"])
    for p in frame["props"]:
        model(p["model"], p["at"], p["yaw"], p.get("scale", 1))
        if p["model"] == "Viatura":
            for k, color in ((-0.9, "FF2B3F"), (0.9, "2B7BFF")):
                parts.append(row(1, mul(at(*p["at"], p["yaw"]), at(k, 4.0, -0.4)), (1.3, 0.5, 0.7), color, "Neon"))
    if frame["stage"]:
        hx, hy, hz = frame["home"]
        parts.append([2, hx, hy - 1, hz, 0, -1, 0, 1, 0, 0, 0, 0, 1, 2, 420, 420, 0x6FD15A, "SmoothPlastic", 0, 1])
        for x, z, r, sink in frame["hills"]:
            parts.append([0, hx + x, hy - sink, hz + z, 1, 0, 0, 0, 1, 0, 0, 0, 1, r * 2, r * 2, r * 2, 0x5CBF4C, "SmoothPlastic", 0, 1])
        for name, x, z, yaw, scale in frame["set"]:
            model(name, [hx + x, hy, hz + z], yaw, scale)
        model(frame["house"]["model"], frame["house"]["at"], 0, frame["house"]["scale"])
        for x, y, z, spin in frame["notes"]:
            c, s = math.cos(math.radians(spin)), math.sin(math.radians(spin))
            parts.append([1, x, y, z, c, 0, s, s * 0.8, 0.6, -c * 0.8, -s * 0.6, 0.8, c * 0.6, 2, 0.12, 1.05, 0x46C96B, "SmoothPlastic", 0, 1])
            parts.append([1, x, y, z, c, 0, s, s * 0.8, 0.6, -c * 0.8, -s * 0.6, 0.8, c * 0.6, 0.8, 0.16, 0.62, 0xD8F7C8, "SmoothPlastic", 0, 0])
    return dict(base, parts=parts, swaps=swaps)


def main(args):
    source, out, asks = args[0], os.path.abspath(args[1]), args[2:]
    os.makedirs(out, exist_ok=True)
    asks = asks or ["1:1.1", "2:0.55", "3:1.1", "4:0.95", "5:2.6"]
    size = os.environ.get("TAMANHO", "1280x720")  # largura x altura da foto
    aspect = float(size.split("x")[0]) / float(size.split("x")[1])
    pairs = [[int(a.split(":")[0]), float(a.split("@")[0].split(":")[1]), aspect] for a in asks]
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    with tempfile.TemporaryDirectory() as tmp:
        for ask, frame in zip(asks, lune("abertura", pairs, tmp)):
            if "@" in ask:
                frame["pos"], frame["look"] = ([float(n) for n in v.split(",")] for v in ask.split("@")[1].split(":"))
            poses = []
            for i, a in enumerate(frame["actors"]):
                pose = {"base": run_pose(frame["t"] * 2 * math.pi * 1.9 + i * 2.1) if a["speed"] > 2 else STAND}
                if a.get("clip"):
                    pose.update(clip=a["clip"]["name"], t=a["clip"]["t"], seconds=a["clip"].get("seconds"))
                poses.append(pose)
            data = scene(base, frame, lune("poses", poses, tmp), sizes)
            cena = os.path.join(tmp, "cena.json")
            with open(cena, "w", encoding="utf-8") as f:
                json.dump(data, f)
            zone = "" if frame["stage"] else ":5"
            nums = lambda v: ",".join("%.3f" % n for n in v)  # noqa: E731
            cam = "cam:%s:%s%s" % (nums(frame["pos"]), nums(frame["look"]), (zone or ":0") + ":%g" % frame["fov"])
            extra = ["--portas", "Joalheria=aberta"] + (["--alarme=Joalheria"] if frame["id"] == "coroa" and frame["t"] > 1 else [])
            shots = os.path.join(tmp, "fotos")
            subprocess.run(["node", os.path.join(HERE, "render.mjs"), cena, shots, "--tamanho=" + size, *extra, cam], cwd=os.path.join(ROOT, "avenida"), check=True, stdout=subprocess.DEVNULL)
            made = os.listdir(shots)
            assert len(made) == 1, made
            os.replace(os.path.join(shots, made[0]), os.path.join(out, "%s_%s.png" % (frame["id"], ask.split(":", 1)[1].replace(":", "_"))))
            print(frame["id"], frame["t"], "dinheiro", frame.get("money"))


if __name__ == "__main__":
    main(sys.argv[1:])
