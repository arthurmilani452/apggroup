#!/usr/bin/env python3
"""
Fotos de estudo dos andares por dentro da base: a sala de cada minério (Shared/FloorRooms), o monte e o elevador, também no salão.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/andares.py mapa.json <pasta> --andar=5 [--monte=5] [--porta=0] [--camera=x,y,z:x,y,z[:lente]] [--tamanho=1280x720] [--nome=ouro]
        a sala desse andar (2 = Pedra ... 8 = Diamante), da câmera pedida (no quadro da sala: a porta do elevador em z = 0, a sala para -Z)
    python3 avenida/tools/preview/andares.py mapa.json <pasta> --salao=2 [--porta=1] [--topo=5] [--camera=...]      o elevador no salão da casa desse nível (2 a 4)

É ESTUDO DE COMPOSIÇÃO: a luz é a da prévia. A prova é no Roblox.
"""
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402
import casa  # noqa: E402

HERE, ROOT, mul, place = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place


STONE = {"PedraClara": "C8CDD6", "PedraEscura": "626876", "Pedra": "8E94A0"}  # a pedra do jogo no tom do minério, como o FloorPile


def rows(pieces, frame, hide=""):
    """As peças do FloorRooms no formato da prévia; as que têm Model (as pedras) viram o .fbx delas."""
    parts, swaps = [], []
    for p in pieces:
        if hide and p["Name"].startswith(hide):
            continue
        cf = mul(frame, [*p["At"], *casa.angles(*(p.get("Turn") or [0, 0, 0]))])
        color = "%06X" % int(p["Color"])
        if p.get("Model") and casa.exists(p["Model"]):
            swaps.append(dict(name=p["Model"], model="Andar/%d_%d" % (len(swaps), id(p) % 9999), pos=[cf[0], cf[1] - p["Size"][1] * 0.42, cf[2]], rot=cf[3:], yaw=0, scale=p["Scale"], colors=STONE, alphas={}, moves=[]))
            continue
        shape = casa.SHAPES[p["Kind"]]
        soft = shape == 1 and min(p["Size"]) > 0.12
        parts.append(abertura.part(5 if soft else shape, cf, p["Size"], color, p["Material"], p["Alpha"], 0 if p["Material"] == "Neon" else 1, *([min(0.09, min(p["Size"]) / 4)] if soft else [])))
    return parts, swaps


def main(args):
    flags = {a[2:].split("=")[0]: a.partition("=")[2] for a in args if a.startswith("--")}
    source, folder = (os.path.abspath(a) for a in [a for a in args if not a.startswith("--")][:2])
    os.makedirs(folder, exist_ok=True)
    size = flags.get("tamanho", "1280x720")
    hall = int(flags.get("salao", 0))
    floor = 1 if hall else int(flags.get("andar", 5))
    ask = dict(floor=floor, size=int(flags.get("monte", 5)), door=float(flags.get("porta", 0)), top=int(flags.get("topo", {2: 2, 3: 3}.get(hall, 5) if hall else max(floor, 5))), lit=floor)
    shot = flags.get("camera", "-10,7.2,-3.4:-22.4,4.9,-12.2:62" if hall else "7.5,7.4,-2.2:-1,3,-15.5:66").split(":")
    eye = [float(v) for v in (shot[0] + "," + shot[1]).split(",")] + [float(shot[2]) if len(shot) > 2 else 66]
    name = flags.get("nome", "salao%d" % hall if hall else "andar%d" % floor)
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    with tempfile.TemporaryDirectory() as tmp:
        data = abertura.lune("andares", ask, tmp)
        if hall:
            opts = dict(level=hall, kind="Own", back=True, model=True, lang="pt", w=1280, h=720)
            room = abertura.lune("casa", dict(kind="Own", time=1, first=False, **{"from": [0, 7]}, back=12, level=hall, neon=casa.neon(hall), times=[9], w=1280, h=720, locks=1), tmp)
            scene = casa.scene_of(base, room, opts)
            swaps, parts, lights = casa.dress(room, casa.hero_items(room, ["CoroaCabeca", "ItemRelogioOuro", "ItemColarPerolas"]), hall, True, 0)
            clock, at = room["world"]["Clock"], data["hall"]
            more, extra = rows(data["lift"], place(at["X"], 0, at["Z"], 0, at["Yaw"]))
        else:
            W = data["world"]
            fake = dict(parts=[], lights=data["lights"], real=True, world=W, fixed=dict(inside=dict(Door=dict(At=[0, 9, -3], Range=1, Brightness=0), Machine=dict(Out=0, Up=9, Range=1, Brightness=0, Color=[255, 255, 255]), Raid=dict(Dim=1), Lamps=9),
                                                                                          layout={}))
            scene = casa.scene_of(base, fake, dict(level=1, kind="Own", model=True))
            parts, swaps, lights, clock = [], [], [], W["Clock"]
            P = data["pedestal"]
            hide = "Frente" if eye[2] >= -0.3 else ""
            more, extra = rows(data["room"], place(0, 0, 0), hide)
            if not hide:
                a, b = rows(data["lift"], place(0, 0, 0))
                more, extra = more + a, extra + b
            a, b = rows(data["pile"], place(P["X"], P["Top"], P["Z"]))
            more, extra = more + a, extra + b
            far = data["shell"]
            for at, box in (((0, -far / 2, -14), (200, 1, 200)), ((0, 40, -14), (200, 1, 200)), ((-18 - far, 10, -14), (1, 100, 200)), ((18 + far, 10, -14), (1, 100, 200)), ((0, 10, far), (200, 100, 1)), ((0, 10, -28 - far), (200, 100, 1))):
                more.append(abertura.part(1, place(*at), box, "1C1E2A", "SmoothPlastic", 0, 0))
        parts, swaps = parts + more, swaps + extra
        path, frames = os.path.join(tmp, "cena.json"), os.path.join(tmp, "quadros.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(scene, f)
        with open(frames, "w", encoding="utf-8") as f:
            json.dump([dict(name=name, pos=eye[:3], look=eye[3:6], fov=eye[6], roll=0, parts=parts, swaps=swaps, lights=lights, puffs=[], cones=[], spots=[])], f)
        out = subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), path, tmp, "--tamanho=" + size, "--clock=%s" % clock, "--quadros=" + frames], cwd=os.path.join(ROOT, "avenida"), capture_output=True, text=True)
        photo = os.path.join(tmp, name + ".png")
        if not os.path.exists(photo):
            sys.exit((out.stdout + out.stderr)[-600:])
        target = os.path.join(folder, name + ".png")
        Image.open(photo).convert("RGB").save(target)
        print(target, len(parts), "peças")


if __name__ == "__main__":
    main(sys.argv[1:])
