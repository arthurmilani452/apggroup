#!/usr/bin/env python3
"""
Fotos de estudo dos mini-jogos da esteira (Config.TreadmillPlay): a base da prévia, com o corredor, o que vem pela lona, as letras e a câmera.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/esteira.py mapa.json <pasta> <jogo:semente:segundo[:nada][:en]> ...
        [--tamanho=960x540] [--hora=14.5] [--base=1] [--longe=12.5] [--lado=1] [--yaw= --pitch= --fov=]   (jogo = Hop, Catch ou Run: só correndo)

É ESTUDO DE COMPOSIÇÃO: o boneco é de peças redondas e a luz é a da prévia. As contas são as do jogo (esteira.luau lê o TreadmillPlay, o
TreadmillToys e o Config; as poses são as do BeltClips). A câmera é a do jogo (Play.View). A prova é no Roblox.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from abertura import AVENIDA, HIP, body, lune, mul, part, place, run_pose  # noqa: E402
from roubo import turn  # noqa: E402

SHAPES = {"Ball": 0, "Cylinder": 2, "Block": 5}


def hexed(rgb):
    return "%02X%02X%02X" % tuple(int(v) for v in rgb)


def around(at):
    """{ x, y, z, rx, ry, rz } do TreadmillToys.Place: CFrame.new * Angles(0, ry, 0) * Angles(rx, 0, rz)."""
    x, y, z, rx, ry, rz = at
    return place(x, y, z, rx, ry, rz)


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def pieces(cf, rows, k=1.0):
    out = []
    for p in rows:
        x, y, z, rx, ry, rz = p["At"]
        size = [v * k for v in p["Size"]]
        at = mul(cf, place(x * k, y * k, z * k, rx, ry, rz))
        shape = SHAPES[p["Shape"]]
        out.append(part(shape, at, size, hexed(p["Color"]), "SmoothPlastic", radius=0.03 if shape == 5 else 0))
    return out


def text(cf, glyphs):
    """As letras de balão: cada uma um pouco torta, em arco."""
    out, k = [], glyphs["Scale"]
    for n, g in enumerate(glyphs["Glyphs"]):
        at = mul(cf, place(g["X"] * k, 0.12 * math.sin(n * 1.3 + 1), 0, 0, 0, 5 * math.sin(n * 1.9 + 0.6)))
        out += pieces(at, g["Back"], k) + pieces(at, g["Front"], k)
    return out


def main(args):
    options = {a.split("=")[0]: a.partition("=")[2] for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, asks = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2:]
    os.makedirs(out, exist_ok=True)
    size = options.get("--tamanho") or "960x540"
    side = int(options.get("--lado") or 1)
    far = float(options.get("--longe") or 12.5)
    wide, high = (int(v) for v in size.split("x"))
    with open(source, encoding="utf-8") as f:
        data = json.load(f)
    which = "Plot%s/Built/Treadmill/" % (options.get("--base") or 4)
    mat = next(s for s in data["swaps"] if (s.get("model") or "").startswith(which))
    bx, by, bz = mat["pos"]
    frame = place(bx, by, bz, 0, mat["yaw"])
    # só a base dele: o resto do mapa quase não aparece e pesa em cada foto
    reach = float(options.get("--raio") or 62)
    data["swaps"] = [s for s in data["swaps"] if math.hypot(s["pos"][0] - bx, s["pos"][2] - bz) < reach]
    data["lights"] = [v for v in data["lights"] if math.hypot(v[0] - bx, v[2] - bz) < reach]
    for key in ("texts", "textures", "pictures"):
        data[key] = [t for t in data[key] if math.hypot(t["c"][0] - bx, t["c"][2] - bz) < reach]
    data["terrain"] = data["life"] = None
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    parsed = []
    for a in asks:
        bits = a.split(":")
        parsed.append(dict(kind="Hop" if bits[0] == "Run" else bits[0], run=bits[0] == "Run", seed=int(bits[1]), t=float(bits[2]), play="nada" if "nada" in bits else "certo", lang="en" if "en" in bits else "pt", look=side, far=far, aspect=wide / high))
    with tempfile.TemporaryDirectory() as tmp:
        answer = lune("esteira", parsed, tmp)
        V, P, belt = answer["fixos"]["V"], answer["fixos"]["P"], answer["fixos"]["Belt"]
        poses = []
        for ask, row in zip(parsed, answer["quadros"]):
            pose = {"base": run_pose(ask["t"] * 2 * math.pi * 1.7, 5)}
            press = row.get("press")
            if ask["run"]:
                pass
            elif press and ask["kind"] == "Hop" and ask["t"] - press["T"] < 0.66:
                pose.update(clip="BeltHop", t=ask["t"] - press["T"])
            elif press and ask["kind"] == "Catch" and ask["t"] - press["T"] < 0.3:
                pose.update(clip="BeltLeft" if row["lane"] > 0 else "BeltRight", t=ask["t"] - press["T"])
            hits = [h for h in (row["hits"] or []) if h] if isinstance(row["hits"], list) else list(row["hits"].values())
            missed = [h for h in hits if h["result"] == "Miss" and h["thing"] in ("Cone", "Chinelo", "Banana", "Caramelo", "Boleto") and 0 <= ask["t"] - h["at"] < 0.95]
            if missed:
                pose.update(clip="BeltTrip", t=ask["t"] - missed[-1]["at"])
            if row.get("word") and ask["t"] > row["last"]:
                pose.update(clip="Escaped", t=min(1.3, ask["t"] - row["last"] - 0.35))
            poses.append(pose)
        rows = []
        for a, ask, row, posed in zip(asks, parsed, answer["quadros"], lune("poses", poses, tmp)):
            parts, swaps = [], []
            top = belt["Top"]
            run = 0.4 if ask["run"] else row["runX"]
            z = 0 if ask["run"] else row["lane"] * P["Catch"]["Lane"]
            root = mul(frame, place(run, top + HIP, z, 0, 90))  # de frente para o painel (-X)
            rows_, _torso = body({"who": "Robber", "bare": True}, root, posed["parts"], sizes)
            parts += rows_
            if not ask["run"]:
                for thing in row["things"]:
                    x, y, tz, rx, ry, rz = thing["at"]
                    cf = mul(frame, place(x, top + y, tz, rx, ry, rz))
                    if thing.get("model"):
                        lift = thing["lift"]
                        swaps.append(dict(name=thing["model"], model="Jogo/%d" % len(swaps), pos=mul(cf, place(0, lift, 0))[:3], rot=cf[3:], yaw=0, scale=thing["scale"], colors={}, alphas={}, moves=[]))
                    else:
                        parts += pieces(cf, thing["pieces"])
                    if thing["at"][1] < 6 and x > belt["X0"]:  # a sombra
                        wide = 1.9 if ask["kind"] == "Hop" else 1.2
                        parts.append(part(2, mul(frame, place(x, top + 0.03, tz, 0, 0, 90)), (0.03, wide, wide), "101018", "SmoothPlastic", 0.6, 0))
                if ask["kind"] == "Hop":
                    a0, a1 = row["zone"]
                    C = V["Cross"]
                    for n in range(int(C["Bars"])):
                        lane = (n - (C["Bars"] - 1) / 2) * C["Step"]
                        parts.append(part(5, mul(frame, place((a0 + a1) / 2, top + C["High"] / 2, lane)), (a1 - a0, C["High"], C["Width"]), hexed(C["Now"] if row["near"] else C["Color"]), "Neon" if row["near"] else "SmoothPlastic", C["Fade"] if row["near"] else 0, 0, 0.02))
                else:
                    S = V["Strip"]
                    for lane in (-1, 0, 1):
                        on = lane == row["lane"]
                        parts.append(part(5, mul(frame, place((S["X0"] + S["X1"]) / 2, top + 0.03, lane * P["Catch"]["Lane"])), (S["X1"] - S["X0"], 0.04, S["Width"]), hexed(S["Color"]), "Neon", S["On"] if on else S["Off"], 0, 0.02))
            view = dict(Yaw=64 * side, Pitch=-15, Fov=70, Far=far, X=run, Y=HIP + 1.5) if ask["run"] else row["view"]
            yaw, pitch, fov = float(options.get("--yaw") or view["Yaw"]), float(options.get("--pitch") or view["Pitch"]), float(options.get("--fov") or view["Fov"])
            ry, rp, dist = math.radians(yaw), math.radians(-pitch), view["Far"]
            back = (math.cos(rp) * math.cos(ry), math.sin(rp), math.cos(rp) * math.sin(ry))
            focus = (view["X"], top + view["Y"], 0)
            pos, look = (mul(frame, place(*(f + b * k for f, b in zip(focus, back))))[:3] for k in (dist, 0))
            # as letras: acima do centro na tela (o "para cima" da câmera), de frente para ela
            above = (-math.sin(rp) * math.cos(ry), math.cos(rp), -math.sin(rp) * math.sin(ry))
            lights = []  # a luz do jogo: na frente das letras ou em cima da lona
            for key in ("word", "digit"):
                if row.get(key) and not ask["run"]:
                    middle = (row["center"]["X"], top + row["center"]["Y"], 0)
                    here = mul(frame, place(*(m + u * row[key]["Rise"] + b * V["Near"] for m, u, b in zip(middle, above, back))))[:3]
                    z_ = [p - h for p, h in zip(pos, here)]
                    n = math.sqrt(sum(v * v for v in z_))
                    z_ = [v / n for v in z_]
                    up = [a - b for a, b in zip(mul(frame, place(*above))[:3], mul(frame, place(0, 0, 0))[:3])]
                    x_ = cross(up, z_)
                    n = math.sqrt(sum(v * v for v in x_))
                    x_ = [v / n for v in x_]
                    y_ = cross(z_, x_)
                    face = [*here, x_[0], y_[0], z_[0], x_[1], y_[1], z_[1], x_[2], y_[2], z_[2]]
                    parts += text(face, row[key])
                    L = V["Lamp"]
                    if not lights and "--sem-luz" not in options:
                        lights.append([*mul(face, place(0, L["Up"], L["Ahead"]))[:3], int(hexed(L["Color"]), 16), L["Range"], L["Bright"]])
            L = V["Lamp"]
            if not lights and not ask["run"] and "--sem-luz" not in options:
                lights.append([*mul(frame, place(L["Over"][0], L["Over"][1], L["Over"][2] * side))[:3], int(hexed(L["Color"]), 16), L["Wide"], L["Bright"]])
            rows.append(dict(name=a.replace(":", "_"), pos=pos, look=look, fov=fov, roll=0, parts=parts, swaps=swaps, lights=lights, cones=[], spots=[]))
        cut, path = os.path.join(tmp, "mapa.json"), os.path.join(tmp, "quadros.json")
        with open(cut, "w", encoding="utf-8") as f:
            json.dump(data, f)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f)
        with turn():
            subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), cut, out, "--tamanho=" + size, "--quadros=" + path, "--clock=" + (options.get("--hora") or "14.5")], cwd=AVENIDA, check=True,
                           env={**os.environ, "AVENIDA_ESPERA": "240"})


if __name__ == "__main__":
    main(sys.argv[1:])
