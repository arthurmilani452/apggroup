#!/usr/bin/env python3
"""
Fotos de estudo da Roda das Frutas com gente: sentado na cabine (embaixo e lá em cima) e voando de guarda-sol. O mapa é o da prévia.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/roda.py mapa.json <pasta> [alto|cima|dentro|deck|pulo|voo ...] [--hora=21] [--tamanho=1600x900]

(AVENIDA_PREVIEW=<pasta>: a pasta tools/preview que tem o three, quando a cópia não tem; AVENIDA_MODELS_DIR, a dos FBX.)
É ESTUDO: o boneco é de peças redondas (no jogo é o avatar de quem joga). As contas são as do builder/fruit_wheel.py e as poses, as do BodyClips
(WheelSit e ParasolFly, pelo poses.luau). A prova é no Roblox.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "builder"))
import abertura  # noqa: E402
import fruit_wheel as fw  # noqa: E402

mul, place = abertura.mul, abertura.place
W = fw.WHEEL
GRIP = (0.0, 2.85, -1.08)  # a origem do GuardaSolVoo a partir do HumanoidRootPart (o Config.Wheel.Fly.Grip): as mãos do ParasolFly, em (±0,45, 2,3, -1,13), pegam o cabo logo acima do gancho


def frames(data, wheel, names):
    """[(nome, câmera, para onde olha, lente, [(raiz do boneco, clipe, segundo, de guarda-sol)])], tudo no frame da roda."""
    def seat(k):
        u, y = fw.pin(k)
        return mul(wheel, place(u + fw.SEAT[0], y + fw.SEAT[1], fw.SEAT[2]))

    def at(u, y, w):
        return mul(wheel, place(u, y, w))[:3]

    top, low, side = seat(3), seat(9), seat(2)
    fly = mul(wheel, place(-13, 33, -26, 0, 12))
    near = lambda cf, x, y, z: mul(cf, place(x, y, z))[:3]  # noqa: E731
    away = lambda cf, x, y, z: [cf[0] + x, cf[1] + y, cf[2] + z]  # noqa: E731  (no mundo: x segue a avenida, z vai para o mar)
    shots = {
        "alto": (away(side, -11.5, 4.6, 0.4), away(side, 0, 0.3, -4.6), 58, [(side, "WheelSit", 0.4, False)]),
        "cima": (away(top, -17, 9.5, -7), away(top, 0, 0, -8.5), 62, [(top, "WheelSit", 0.4, False)]),
        "dentro": (near(top, -5.2, 0.6, -8.6), near(top, 0.6, 0.4, 0), 52, [(top, "WheelSit", 1.8, False)]),
        "deck": (at(-7.5, 7.4, -21), at(0.6, 5.4, 0), 50, [(low, "WheelSit", 0.2, False)]),
        "pulo": (near(fly, 3.4, 1.2, -13.5), near(fly, -3.2, 1.3, 3), 64, [(fly, "ParasolFly", 0.2, True)]),
        "voo": (near(fly, 3.4, 5.2, 12.5), near(fly, -1.5, -2.6, -14), 66, [(fly, "ParasolFly", 0.95, True)]),
    }
    return [(n, *shots[n]) for n in (names or shots)]


def main(args):
    options = {a.split("=")[0]: a.partition("=")[2] for a in args if a.startswith("--")}
    args = [os.path.abspath(a) if i < 2 else a for i, a in enumerate(a for a in args if not a.startswith("--"))]
    source, out, names = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    with open(source, encoding="utf-8") as f:
        data = json.load(f)
    base = next(s for s in data["swaps"] if s["name"] == "RodaBase")
    wheel = place(*base["pos"], 0, base["yaw"])
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    rows = frames(data, wheel, names)
    with tempfile.TemporaryDirectory() as tmp:
        posed = iter(abertura.lune("poses", [dict(clip=clip, t=t) for *_, people in rows for _, clip, t, _ in people], tmp))
        made = []
        for name, pos, look, fov, people in rows:
            parts, swaps = [], []
            for root, _, _, parasol in people:
                pose = next(posed)["parts"]
                parts += abertura.body(dict(who="Robber", bare=False), root, pose, sizes)[0]
                if parasol:
                    a, b = (mul(root, pose[hand])[:3] for hand in ("LeftHand", "RightHand"))
                    print(name, "mãos", [round(v, 2) for v in pose["LeftHand"][:3]], [round(v, 2) for v in pose["RightHand"][:3]])
                    cf = mul(root, place(*GRIP, -6))
                    swaps.append(dict(name="GuardaSolVoo", model="Roda/%d" % len(swaps), pos=cf[:3], rot=cf[3:], yaw=0, scale=1, colors={}, alphas={}, moves=[]))
            made.append(dict(name=name, pos=pos, look=look, fov=fov, roll=0, zone=2, parts=parts, swaps=swaps, lights=[], cones=[], spots=[]))
        film = os.path.join(tmp, "quadros.json")
        with open(film, "w", encoding="utf-8") as f:
            json.dump(made, f)
        command = ["node", os.path.join(os.environ.get("AVENIDA_PREVIEW") or HERE, "render.mjs"), source, out, "--quadros=" + film, "--tamanho=" + (options.get("--tamanho") or "1280x720")]
        if options.get("--hora"):
            command.append("--clock=" + options["--hora"])
        subprocess.run(command, check=True)


if __name__ == "__main__":
    main(sys.argv[1:])
