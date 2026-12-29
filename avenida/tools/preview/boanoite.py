#!/usr/bin/env python3
"""
Fotos de estudo da cena do BOA NOITE, LADRÃO (Shared/BedtimeActs), no salão de cada nível da casa.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/boanoite.py mapa.json <pasta> [segundo ...] [--nivel=1] [--cama=1 a 4] [--tamanho=1280x720] [--nome=cena] [--cam=x,y,z:x,y,z:lente]
        sem segundo nenhum, é o descanso, onde o cartão aparece; --cam = outra câmera, no quadro do salão

É ESTUDO DE COMPOSIÇÃO: o boneco é de peças redondas (no jogo é o avatar de quem joga) e a luz é a da prévia. A prova é no Roblox.
"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402
import casa  # noqa: E402

HERE, ROOT, mul, place = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place


def main(args):
    flags = {a[2:].split("=")[0]: a.partition("=")[2] for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, folder, times = os.path.abspath(args[0]), os.path.abspath(args[1]), [float(v) for v in args[2:]] or [12.0]
    os.makedirs(folder, exist_ok=True)
    size, level, bed, name = flags.get("tamanho", "1280x720"), int(flags.get("nivel", 1)), int(flags.get("cama", 3)), flags.get("nome", "boanoite")
    w, h = (int(v) for v in size.split("x"))
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    opts = dict(level=level, kind="Own", back=True, model=True, lang=flags.get("lingua", "pt"), w=w, h=h)
    with tempfile.TemporaryDirectory() as tmp:
        ask = dict(kind="Own", time=1.1, first=False, **{"from": [2.4, 7.5]}, back=12.5, level=level, neon=casa.neon(level), times=[9], w=w, h=h, locks=1)
        data = abertura.lune("casa", ask, tmp)
        row = abertura.lune("boanoite", dict(times=times, aspect=w / h, size=bed), tmp)
        heroes = casa.hero_items(data, "ItemCoroa,ItemRoboOuro,ItemColarPerolas".split(","))
        jobs = []
        for i, r in enumerate(row["rows"]):
            swaps, parts, lights = casa.dress(data, heroes, level, True, times[i], r["cam"][2] > -0.6, False, opts["lang"] == "en")
            k = 1 - r["dim"]
            night, day = data["dusk"], swaps[0]["colors"]  # o céu pintado e o neon escurecem com o salão (HomeInside.dress)
            swaps[0]["colors"] = {n: "".join("%02X" % round(int(day.get(n, n[-6:])[j:j + 2], 16) * k + int(night.get(n, day.get(n, n[-6:]))[j:j + 2], 16) * (1 - k)) for j in (0, 2, 4)) for n in {*day, *night}}
            body, _ = abertura.body(dict(who="Robber", bare=False), place(0, 0, 0), {n: v for n, v in r["parts"].items()}, sizes)
            parts += body
            for j, (model, cf, scale) in enumerate(r["models"]):
                swaps.append(dict(name=model, model="Noite/%d" % j, pos=cf[:3], rot=cf[3:], yaw=0, scale=scale, colors={}, alphas={}, moves=[]))
            if r.get("bill"):
                cf = [*r["bill"][:3], *place(0, 0, 0, 0, 24, r["tilt"])[3:]]
                parts.append(abertura.part(5, cf, (0.92, 0.05, 0.46), "57C976", radius=0.02))
                parts.append(abertura.part(5, cf, (0.38, 0.08, 0.22), "CEF8BE", radius=0.02))
            lights = [[*v[:5], v[5] * k] for v in lights]
            for spec, share in ((row["moon"], r["dim"] / 0.72), (row["warm"], r["dim"] / 0.72)):
                at = mul(row["bed"], place(*spec[:3]))[:3]
                lights.append([*at, spec[5][0] << 16 | spec[5][1] << 8 | spec[5][2], spec[3], spec[4] * share])
            for at, box in casa.EDGES:
                parts.append(abertura.part(1, place(*at), box, casa.rgb(data["fixed"]["inside"]["Edge"]), "SmoothPlastic", 0, 0))
            cam, look, fov = r["cam"], r["look"], r["fov"]
            if "cam" in flags:
                c = flags["cam"].split(":")
                cam, look, fov = [float(v) for v in c[0].split(",")], [float(v) for v in c[1].split(",")], float(c[2]) if len(c) > 2 else 60
            frame = dict(pos=cam, look=look, fov=fov, roll=0, parts=parts, swaps=swaps, lights=lights, puffs=[], cones=[], spots=[], name="%s_%g" % (name, times[i]))
            scene = casa.scene_of(base, data, opts)
            scene["lights"] = [[*v[:5], v[5] * k] for v in scene["lights"]]
            L = scene["lighting"]["Lighting"]
            for key in ("Ambient", "OutdoorAmbient"):
                c = int(L[key])
                L[key] = sum(int((c >> s & 255) * k) << s for s in (16, 8, 0))
            L["Brightness"] *= k
            jobs.append((scene, frame))
        for i, (scene, frame) in enumerate(jobs):
            a, b = os.path.join(tmp, "cena.json"), os.path.join(tmp, "q.json")
            with open(a, "w", encoding="utf-8") as f:
                json.dump(scene, f)
            with open(b, "w", encoding="utf-8") as f:
                json.dump([frame], f)
            r = subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), a, folder, "--tamanho=" + size, "--clock=" + str(data["world"]["Clock"]), "--quadros=" + b],
                               cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if r.returncode or "erro" in r.stdout.lower():
                print(r.stdout[-400:])
            print(os.path.join(folder, frame["name"] + ".png"))


if __name__ == "__main__":
    main(sys.argv[1:])
