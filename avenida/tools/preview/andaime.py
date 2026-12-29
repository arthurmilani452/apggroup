#!/usr/bin/env python3
"""
As fotos do PRÓXIMO ANDAR À VISTA: a obra no alto da base de cada terreno, na etapa pedida, em cima do mapa da prévia.

    python3 avenida/tools/preview/andaime.py <pasta> 3:1,8:3,16:6,26:3 [--pecas] [--tamanho=1280x720] [--grafico=...] [--clock=...] [câmera ...]

Cada par é nível:etapa (de 0 a 6; sem a etapa, sem obra) do terreno 1, 2, 3... Sem câmera, uma foto de cada base: do gramado da praça, na altura dos olhos.
"perto<terreno>" é o alto da base de perto; "quintal<terreno>", de dentro do portão, e "porta<terreno>", na frente da casa; "coroa<terreno>" põe a coroa em cima dela. As contas de onde vai cada peça são do Shared/ScaffoldRules.
--pecas: em vez dos modelos do Blender, as peças simples que o jogo usa enquanto eles não têm ID (Shared/ScaffoldLook).
"""
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.dirname(AVENIDA)
PLACE = os.path.join(AVENIDA, "place", "AvenidaDoAssalto.rbxlx")
PLOTS = [(0, 160), (-80, 138.564), (-138.564, 80), (-160, 0), (-138.564, -80), (-80, -138.564), (0, -160)]


def frame(i):
    """O terreno i (de 0): o ponto do chão dele, o lado (+X) e a frente (+Z = a praça), no mundo."""
    x, z = PLOTS[i]
    r = math.hypot(x, z)
    fx, fz = -x / r, -z / r
    return (x, z), (fz, -fx), (fx, fz)


def world(i, at):
    (x, z), (rx, rz), (fx, fz) = frame(i)
    return [x + rx * at[0] + fx * at[2], 0.1 + at[1], z + rz * at[0] + fz * at[2]]


def works(asks):
    """As peças de cada obra pedida, pelo Luau do jogo."""
    a, b = os.path.join(TMP, "_pede.json"), os.path.join(TMP, "_obra.json")
    json.dump(asks, open(a, "w"))
    subprocess.run([os.path.expanduser("~/.local/bin/lune"), "run", os.path.join(HERE, "andaime.luau"), a, b], cwd=ROOT, check=True)
    return json.load(open(b))


def turn(x, y, z):
    """A matriz do CFrame.Angles (graus)."""
    (ca, sa), (cb, sb), (cc, sc) = [(math.cos(math.radians(v)), math.sin(math.radians(v))) for v in (x, y, z)]
    return [[cb * cc, -cb * sc, sb], [ca * sc + sa * sb * cc, ca * cc - sa * sb * sc, -sa * cb], [sa * sc - ca * sb * cc, sa * cc + ca * sb * sc, ca * cb]]


def blocks(list_, p, at, yaw):
    """O plano B (as peças simples do ScaffoldLook) no formato do export.py."""
    y = [[math.cos(yaw), 0, math.sin(yaw)], [0, 1, 0], [-math.sin(yaw), 0, math.cos(yaw)]]
    out = []
    for one in list_:
        if one["Label"] in p["hide"]:
            continue
        r = turn(*one["Turn"])
        m = [[sum(y[a][c] * r[c][b] for c in range(3)) for b in range(3)] for a in range(3)]
        pos = [at[a] + p["scale"] * sum(y[a][c] * one["At"][c] for c in range(3)) for a in range(3)]
        size = [v * p["scale"] for v in one["Size"]]
        shape = {"Block": 1, "Cylinder": 2}.get(one["Shape"], 6)
        out.append([shape, *pos, *[v for row in m for v in row], *size, int(p["colors"].get(one["Label"], "%06X" % one["Color"]), 16), "SmoothPlastic", 0, 1])
    return out


def main(args):
    global TMP
    options = [a for a in args if a.startswith("--")]
    TMP, pairs, *cams = [a for a in args if not a.startswith("--")]
    os.makedirs(TMP, exist_ok=True)
    pairs = [[int(v) for v in p.split(":")] for p in pairs.split(",")]
    scene = os.path.join(TMP, "_cena.json")
    levels = ",".join(str(p[0]) for p in pairs)
    subprocess.run([sys.executable, os.path.join(HERE, "export.py"), PLACE, scene, "--niveis=" + levels], check=True, stdout=subprocess.DEVNULL)
    data = json.load(open(scene, encoding="utf-8"))
    lots = [i for i, p in enumerate(pairs) if len(p) > 1]
    made = works([dict(level=pairs[i][0], stage=pairs[i][1]) for i in lots])
    made, plain = made["works"], made["plain"]
    simple = "--pecas" in options
    options = [o for o in options if o != "--pecas"]
    centers = {r["name"]: list(r["part_centers"]) for r in json.load(open(os.path.join(AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8"))}
    top = {}
    for i, list_ in zip(lots, made):
        _, _, (fx, fz) = frame(i)
        for p in list_:
            if simple:
                data["parts"] += blocks(plain[p["name"]], p, world(i, p["at"]), math.atan2(fx, fz) + math.radians((180 if p["turned"] else 0) + p.get("yaw", 0)))
                continue
            alphas = {part: 1 for part in centers[p["name"]] if part.split("_")[0] in p["hide"]}
            data["swaps"].append(dict(name=p["name"], model="Andaime/%d/%d" % (i, len(data["swaps"])), pos=world(i, p["at"]), yaw=math.degrees(math.atan2(fx, fz)) + (180 if p["turned"] else 0) + p.get("yaw", 0),
                                      scale=p["scale"], colors=p["colors"], alphas=alphas))
        if list_:
            top[i] = list_[0]["at"]
    shots = {}
    for cam in cams or ["praca%d" % (i + 1) for i in range(len(pairs))]:
        kind, i = cam.rstrip("0123456789"), int(cam[len(cam.rstrip("0123456789")):] or 1) - 1
        if ":" in cam:
            shots[cam] = cam
            continue
        x, y, z = top.get(i, [0, 20, -20])
        if kind == "coroa":
            kind = "praca"
            data["swaps"].append(crown(i, pairs[i][0]))
        eye, look = {
            # do gramado: longe o bastante para o alto caber, sem levantar o nariz demais
            "praca": lambda: ([-9, 6.5, max(74, min(150, 44 + y * 0.8))], [1, y * 0.62 + 3, z]),
            "direita": lambda: ([26, 6.5, max(70, min(150, 40 + y * 0.8))], [1, y * 0.62 + 3, z]),
            "esquerda": lambda: ([-30, 6.5, max(70, min(150, 40 + y * 0.8))], [1, y * 0.62 + 3, z]),
            "perto": lambda: ([30, y - 6, 44], [0, y + 3, z]),
            "lado": lambda: ([64, y + 10, 34], [0, y + 2, z]),
            "porta": lambda: ([1, 8, 16], [9, 3, -4]),
            "quintal": lambda: ([5, 9, 27], [6, 4, -4]),
        }[kind]()
        shots[cam] = "cam:%.1f,%.1f,%.1f:%.1f,%.1f,%.1f:1" % (*world(i, eye), *world(i, look))
    json.dump(data, open(scene, "w", encoding="utf-8"))
    subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), scene, TMP, *options, *dict.fromkeys(shots.values())], check=True, stdout=subprocess.DEVNULL)
    for name, cam in shots.items():
        os.replace(os.path.join(TMP, cam + ".png"), os.path.join(TMP, name + ".png"))
    for name in ("_cena.json", "_pede.json", "_obra.json"):
        os.remove(os.path.join(TMP, name))


def crown(i, level):
    """A coroa da avenida no lugar dela, do CrownFX (o pé, 1,6 acima do telhado, e o tamanho que cresce com o prédio)."""
    sys.path.insert(0, HERE)
    ask = subprocess.run([os.path.expanduser("~/.local/bin/lune"), "run", os.path.join(HERE, "andaime.luau"), "coroa", str(level)], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    x, y, z, size = json.loads(ask)
    _, _, (fx, fz) = frame(i)
    return dict(name="CoroaAvenida", model="Andaime/coroa/%d" % i, pos=world(i, [x, y, z]), yaw=math.degrees(math.atan2(-fx, -fz)), scale=size, colors={}, alphas={})


if __name__ == "__main__":
    main(sys.argv[1:])
