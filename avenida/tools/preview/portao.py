#!/usr/bin/env python3
"""
Fotos e filme de estudo do portão da base abrindo, fechando e sendo arrombado: o mapa da prévia e as folhas nos ângulos da tela de verdade (portao.luau).

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/portao.py mapa.json <pasta> [--tamanho=960x640]                 fechado, abrindo, aberto e arrombado, nos três cercados
        --so=2,3 --fotos=aberto,arrombado    só esses cercados e essas fotos
    python3 avenida/tools/preview/portao.py mapa.json <pasta> --filme [--fps=24] [--partes=3]     o filme (.mp4), com os sons do jogo
        --cenas=2,3    refaz só essas cenas (os quadros ficam em <pasta>/quadros/<cena>) e monta o filme de novo

É ESTUDO: as pessoas são de peças redondas (no jogo é o avatar de quem joga) e a luz e a fumaça são as da prévia. As contas e a tela são as do jogo
(GateFX e GateRules). A prova é no Roblox (tools/smoke/portao_check.py).
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco é o mesmo da cena de abertura
import cenas  # noqa: E402
import roubo  # noqa: E402

mul, at, place, HIP, STAND = abertura.mul, cenas.at, abertura.place, abertura.HIP, abertura.STAND
PLOTS = {1: "Plot2", 2: "Plot7", 3: "Plot4"}  # a base da prévia com cada cercado
GROUPS = dict(FolhaE=("FolhaE", "PertoE"), FolhaD=("FolhaD", "PertoD"), PertoCadeado=("PertoCadeado",), PertoArgola=("PertoArgola",))
FIXED = "PertoGonzo"  # o pino no poste: não gira com a folha
LABELS = [label for group in GROUPS.values() for label in group] + [FIXED]
STRIDE = 8.4  # studs de uma volta das pernas
BLOW = 0.27  # o instante da pancada no clipe Melee
ENTERS, LEAVES = [[0, 0.8, 15], [1.7, 0, -12]], [[0, 2.3, -13], [1.65, 0.4, 13], [2.4, 3.2, 26]]  # segundo, x, z no frame do portão (+z = a rua)
BREAKS = [[0, -1.5, 15], [0.75, -1.5, 3.1]]


HOURS = {1: 14, 2: 14, 3: 10}  # a hora em que o sol bate na frente de cada base


def look(level, name):
    """A câmera da rua: de onde e para onde, no frame do portão, e a lente (arrombado: mais de frente, para ver a folha torta)."""
    if level > 1 and name == "arrombado":
        return (2.2, 5.4, 19), (0, 4.5, 0), 48
    return {1: ((-5, 5.4, 14.5), (0.1, 2.3, 0), 40), 2: ((-6.5, 5.6, 19), (0, 5.4, 0), 44), 3: ((-6.5, 5.8, 19.5), (0, 5.6, 0), 44)}[level]


STILLS = [  # o nome da foto, o caminho da pessoa, a hora (s) ou quanto a folha abriu (partes de 1), e o que acontece
    ("fechado", None, 0.2, []), ("abrindo", LEAVES, "abrindo", []), ("aberto", LEAVES, "aberto", []), ("arrombado", [*BREAKS, [3.6, -1.5, 3.1], [4.5, 0.6, -10]], 4.25, [dict(t=1.5, hp=0, open=True)]),
]
FILM = [  # cercado, segundos, quem, caminho, o que acontece, câmera (de, para) no começo e no fim, e a legenda
    dict(level=1, seconds=3.2, who="dono", path=ENTERS, events=[], cams=[((-6.2, 5.6, 16.5), (0.4, 2.4, 0), 44), ((-5, 5.2, 14.6), (0.2, 2.3, 0), 42)], text="VOCÊ CHEGA: ELE ABRE E FECHA SOZINHO"),
    dict(level=2, seconds=2.9, who="dono", path=LEAVES, events=[], cams=[((-7, 5, 20), (0, 5.4, 0), 46), ((-6, 5.2, 18.4), (0, 5.3, 0), 45)], text="PARA SAIR TAMBÉM"),
    dict(level=3, seconds=5, who="invasor", path=[*BREAKS, [3.95, -1.5, 3.1], [4.75, -0.4, -9]], events=[dict(t=1.45, hp=0.66), dict(t=2.25, hp=0.33), dict(t=3.05, hp=0, open=True)],
         cams=[((1.3, 5.4, 20.6), (0, 4.8, 0), 48), ((0.7, 5.2, 18.8), (0, 4.5, 0), 48)], text="INVASOR: TRANCADO ATÉ ARROMBAR"),
    dict(level=3, seconds=5.5, skip=3, who=None, path=None, events=[dict(t=0.05, hp=0, open=True), dict(t=3.5, hp=1, open=False)],
         cams=[((0.7, 5.2, 18.8), (0, 4.5, 0), 48), ((0.5, 5.2, 18.2), (0, 4.5, 0), 47)], text="DEPOIS ELE SE CONSERTA E TRANCA"),
]
SOUNDS = dict(UiEquip="ui/equip", UiDeny="ui/deny")


def gate_of(data, level):
    """O portão da base: onde ele está no mundo (no chão, no meio do vão, +z para a rua) e a troca parada dele no mapa."""
    swap = next(s for s in data["swaps"] if s["name"] == "Portao%d" % level and s["model"].startswith(PLOTS[level] + "/"))
    return place(*swap["pos"], 0, swap["yaw"]), swap


def rows_of():
    with open(os.path.join(abertura.AVENIDA, "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        return {r["name"]: r for r in json.load(f)}


def around(data, gate, reach=80):
    """O mapa só com os modelos de perto do portão e os grandes do horizonte: o resto não aparece e pesa em cada quadro."""
    rows = rows_of()

    def size(s):
        k = s.get("scale") or 1
        return rows.get(s["name"], {}).get("longest", 0) * (max(k) if isinstance(k, list) else k)
    return dict(data, swaps=[s for s in data["swaps"] if math.dist((s["pos"][0], s["pos"][2]), (gate[0], gate[2])) < reach or size(s) > 30])


def simulate(data, scenes, fps, folder):
    rows = rows_of()
    return abertura.lune("portao.luau", dict(fps=fps, scenes=[dict(
        level=s["level"], seconds=s["seconds"], at=gate_of(data, s["level"])[0], pieces=rows["Portao%d" % s["level"]]["part_centers"],
        people=[dict(id=1 if s["who"] == "dono" else 2, path=s["path"])] if s["path"] else [], events=s["events"]) for s in scenes]), folder)


def turned(cf):
    """Quanto a folha girou (graus)."""
    return abs(math.degrees(math.atan2(cf[5], cf[3])))


def blow_of(scene, t):
    """Em que segundo da pancada (clipe Melee) a pessoa está, ou None."""
    for e in scene["events"]:
        u = t - e["t"] + BLOW
        if e.get("hp") is not None and scene["who"] == "invasor" and 0 <= u < 0.62:
            return u
    return None


def frames_of(data, scene, sim, picks, folder, sizes):
    """Os quadros da cena no mundo: as folhas (uma cópia do modelo por parte que se mexe), a pessoa e a fumaça."""
    gate, _ = gate_of(data, scene["level"])
    rows = [sim["rows"][i] for i in picks]
    asks, far, last = [], 0, None
    for row in sim["rows"]:  # a passada segue o caminho andado
        for x, z, vx, vz in row["people"]:
            far += math.hypot(x - last[0], z - last[1]) if last else 0
            last = (x, z)
        row["far"] = far
    for row in rows:
        for x, z, vx, vz in row["people"]:
            fast, u = math.hypot(vx, vz) > 2, blow_of(scene, row["t"])
            ask = dict(base=abertura.run_pose(row["far"] / STRIDE * 2 * math.pi, 10) if fast else STAND)
            if u is not None:
                ask.update(clip="Melee", t=u)
            asks.append(ask)
    posed = iter(cenas.poses(asks, folder) if asks else [])
    fx = cenas.Puffs(5)
    for p in sim["puffs"]:
        fx.add(p["t"], p["at"], dict(p["kind"], Count=math.ceil(p["kind"]["Count"] * p["share"])), p["look"])
    out, yaw = [], 0
    for row in rows:
        models = [dict(name="Portao%d" % scene["level"], at=mul(gate, row["parts"][key]), scale=1, moves={}, colors={}, alphas={v: 1 for v in LABELS if v not in own}) for key, own in GROUPS.items()]
        models.append(dict(name="Portao%d" % scene["level"], at=gate, scale=1, moves={}, colors={}, alphas={v: 1 for v in LABELS if v != FIXED}))
        parts = []
        for x, z, vx, vz in row["people"]:
            yaw = math.degrees(math.atan2(-vx, -vz)) if math.hypot(vx, vz) > 2 else yaw
            root, pose = mul(gate, place(x, HIP, z, 0, yaw)), next(posed)
            if scene["who"] == "dono":
                parts += cenas.person(root, pose, sizes, "amarelo")
            else:
                parts += abertura.body(dict(who="Robber", bare=False), root, pose, sizes)[0]
                models.append(dict(name="PeDeCabra", at=mul(mul(root, pose["RightHand"]), place(0, -0.15, 0, -90)), scale=1, moves={}, colors={}, alphas={}))
        out.append(dict(t=row["t"], parts=parts, models=models, puffs=fx.at(row["t"]), lights=[]))
    return out, gate


def emptied(data):
    """O mapa sem as folhas paradas dos três portões: a cena desenha as que se mexem."""
    gone = [gate_of(data, n)[1] for n in PLOTS]
    return dict(data, swaps=[s for s in data["swaps"] if s not in gone])


def aim(gate, cam):
    eye, target, lens = cam
    return [*mul(gate, at(*eye))[:3], *mul(gate, at(*target))[:3], lens, 0]


def mix(a, b, u):
    return tuple(tuple(p + (q - p) * u for p, q in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * u for x, y in zip(a, b))


def draw_on(path, text, small):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(path).convert("RGB")
    d, k = ImageDraw.Draw(im), im.height / 540
    if text:
        d.text((im.width / 2, 40 * k), text, font=ImageFont.truetype(abertura.FONT, round(40 * k)), fill="white", stroke_width=round(4 * k), stroke_fill="#0c0a1c", anchor="mm")
    d.text((im.width - 14 * k, im.height - 12 * k), small, font=ImageFont.truetype(abertura.FONT, round(19 * k)), fill="#cbc6f0", stroke_width=round(2 * k), stroke_fill="#0c0a1c", anchor="rs")
    im.save(path)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
    with open(args[0], encoding="utf-8") as f:
        data = json.load(f)
    out = os.path.abspath(args[1])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(abertura.HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    film = "filme" in opts
    fps = int(opts.get("fps", 24)) if film else 60
    size = opts.get("tamanho", "960x540" if film else "960x640")
    with tempfile.TemporaryDirectory() as folder:
        if film:
            movie(data, out, fps, size, opts, folder, sizes)
        else:
            stills(data, out, fps, size, opts, folder, sizes)


def shoot(data, level, frames, target, size, parts):
    cenas.shoot(around(emptied(data), gate_of(data, level)[0]), frames, frames[0]["luz"], target, dict(tamanho=size, partes=min(len(frames), int(parts)), hora=str(HOURS[level])))


def stills(data, out, fps, size, opts, folder, sizes):
    only = [int(v) for v in opts.get("so", "1,2,3").split(",")]
    scenes = [dict(level=n, seconds=4.6 if name == "arrombado" else 1.8, who="invasor" if name == "arrombado" else "dono", path=path, events=events, name=name, when=when)
              for n in only for name, path, when, events in STILLS if name in opts.get("fotos", name).split(",")]
    sims = simulate(data, scenes, fps, folder)
    for level in only:
        frames, names = [], []
        for scene, sim in zip(scenes, sims):
            if scene["level"] != level:
                continue
            rows, when = sim["rows"], scene["when"]
            if when == "abrindo":  # a meio caminho
                when = next(i for i, r in enumerate(rows) if turned(r["parts"]["FolhaE"]) > 42) / fps
            elif when == "aberto":  # a pessoa chegando no vão
                when = next(i for i, r in enumerate(rows) if r["people"][0][1] > -2.6) / fps
            made, gate = frames_of(data, scene, sim, [round(when * fps)], folder, sizes)
            cam = aim(gate, look(level, scene["name"]))
            frames.append(dict(made[0], cam=cam, luz=dict(pos=cam[:3], target=cam[3:6], zone=0)))
            names.append("%d_%s.png" % (level, scene["name"]))
        some = os.path.join(folder, "base%d" % level)
        shoot(data, level, frames, some, size, opts.get("partes", 1))
        for k, name in enumerate(names):
            os.replace(os.path.join(some, "q%04d.png" % k), os.path.join(out, name))
    print(len(scenes), "fotos em", out)


def movie(data, out, fps, size, opts, folder, sizes):
    chosen = [int(v) for v in opts.get("cenas", ",".join(str(i + 1) for i in range(len(FILM)))).split(",")]
    sims, shots = simulate(data, FILM, fps, folder), os.path.join(folder, "q")
    picks = [list(range(round(scene.get("skip", 0) * fps), len(sim["rows"]) - 1)) for scene, sim in zip(FILM, sims)]
    where = [os.path.join(out, "quadros", str(n + 1)) for n in range(len(FILM))]
    for n in chosen:
        scene, place_ = FILM[n - 1], where[n - 1]
        made, gate = frames_of(data, scene, sims[n - 1], picks[n - 1], folder, sizes)
        for k, f in enumerate(made):
            u = k / max(1, len(made) - 1)
            f["cam"] = aim(gate, mix(*scene["cams"], u * u * (3 - 2 * u)))
            f["luz"] = made[0].get("luz") or dict(pos=f["cam"][:3], target=f["cam"][3:6], zone=0)  # uma luz por cena: não pisca
        for old in os.listdir(place_) if os.path.isdir(place_) else []:
            os.remove(os.path.join(place_, old))
        shoot(data, scene["level"], made, place_, size, opts.get("partes", 3))
    missing = [n + 1 for n, p in enumerate(where) if not os.path.isdir(p) or len(os.listdir(p)) < len(picks[n])]
    if missing:
        print("faltam as cenas", missing)
        return
    os.makedirs(shots)
    start, beats = 0, []
    for scene, sim, pick, place_ in zip(FILM, sims, picks, where):
        skip = scene.get("skip", 0)
        for k in range(len(pick)):
            file = os.path.join(shots, "q%04d.png" % (start + k))
            shutil.copyfile(os.path.join(place_, "q%04d.png" % k), file)
            draw_on(file, scene["text"], "ESTUDO. AINDA NÃO ESTÁ NO JOGO.")
        beats += [dict(t=s["t"] - skip + start / fps, sounds=[[s["name"], s["volume"], s["speed"]]]) for s in sim["sounds"] if s["t"] >= skip]
        beats += [dict(t=e["t"] + start / fps, sounds=[["Hit_PeDeCabra", 0.7, 1]]) for e in scene["events"] if scene["who"] == "invasor" and e.get("hp") is not None]
        start += len(pick)
    roubo.FILES.update(SOUNDS)
    wav, target = os.path.join(folder, "som.wav"), os.path.join(out, "portao.mp4")
    roubo.soundtrack(sorted(beats, key=lambda b: b["t"]), start / fps, wav)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(shots, "q%04d.png"), "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", target], check=True)
    print(target, start, "quadros")


if __name__ == "__main__":
    main()
