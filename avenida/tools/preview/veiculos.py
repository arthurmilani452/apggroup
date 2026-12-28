#!/usr/bin/env python3
"""
Fotos e filme de estudo dos veículos da corrida (Shared/RideMoves, art/blender/Veiculos.py): o boneco em cima do modelo do Blender, no mapa da prévia, com a
poeira e o rastro.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/veiculos.py mapa.json <pasta> --folha --id=Bicicleta [--tempos=0.2,1.4,...] [--vistas=tras,lado,frente]   a folha de conferência
    python3 avenida/tools/preview/veiculos.py mapa.json <pasta> --foto=nome:Bicicleta:4.6:frente [--foto=...] [--tamanho=1600x900]        fotos avulsas
    python3 avenida/tools/preview/veiculos.py mapa.json <pasta> --cena=Patinete [--tempos=0.2,0.8,...] [--vista=lado]                       a folha da cena da caixa
    python3 avenida/tools/preview/veiculos.py mapa.json <pasta> --filme --ids=Patinete,Bicicleta,... [--fps=30]                              veiculos.mp4: a caixa abre
    com o primeiro, a pessoa sobe e vai embora; um pedaço de cada um dos outros; e todos juntos no fim, com os sons do jogo (--so-som: só a trilha, em .wav)
    opções: --lugar=x,z (o começo; anda para +X), --longe=vezes (a câmera mais longe), --volta=studs (o pedaço do mapa que entra), --partes=n (navegadores ao mesmo tempo), --nome=arquivo

É ESTUDO: o boneco é de blocos arredondados (no jogo é o avatar de quem joga) e a luz é a da prévia. As poses são as do jogo: veiculos.luau roda o RideMoves de
verdade em cima de um percurso de mentira. A prova é no Roblox.
"""
import ast
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import wave as wavemod

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco e as contas de CFrame
import golpes  # noqa: E402  as contas de vetor
import roubo  # noqa: E402  near e a vez de cada um no navegador

HERE, ROOT, mul, place, part = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place, abertura.part
MODELS = os.path.join(ROOT, "avenida", "art", "blender", "out", "models.json")
SPOT = (100, 0)  # a avenida do Bairro
STEP, GRAVITY, JUMP = 1 / 60, 196.2, 53
CRUISE = 40  # studs/s: quem já treinou um pouco, mais o veículo
# o percurso da folha: sobe, espera, arranca, faz as duas curvas, pula, freia e fica parado
TIMES = "0.12,0.3,0.46,0.95,1.36,1.6,2.1,2.22,2.9,3.35,4.46,4.62,4.82,4.98,7.12,7.3,7.6,10.05"
WORDS = {"0.12": "SUBINDO", "0.3": "SUBINDO", "0.46": "SUBINDO", "0.95": "PARADO", "1.36": "ARRANCADA", "1.6": "ARRANCADA", "2.1": "ANDANDO", "2.22": "ANDANDO", "2.9": "CURVA",
         "3.35": "CURVA", "4.46": "PULO", "4.62": "PULO", "4.82": "PULO", "4.98": "POUSO", "7.12": "FREADA", "7.3": "FREADA", "7.6": "FREADA", "10.05": "PARADO"}


def point(cf, p):
    """O ponto p, dado no quadro cf, no mundo."""
    return mul(cf, [*p, 1, 0, 0, 0, 1, 0, 0, 0, 1])[:3]


class Ride:
    """Um percurso: a cada passo, a velocidade que a pessoa pede, a curva e os pulos; daí saem o caminho e o que o RideMoves recebe."""

    def __init__(self, id_, seconds, want, turn=lambda t: 0, jumps=(), spot=SPOT, seed=0.0, mount=False, start=0.0, side=0.0):
        self.id, self.seed, self.mount = id_, seed, mount
        self.root, self.input, self.speeds = [], [], []
        x, z, yaw, y, vy, v, ground = spot[0], spot[1] + side, -math.pi / 2, 0.0, 0.0, start, True
        todo = list(jumps)
        for i in range(int(seconds / STEP) + 1):
            t = i * STEP
            goal = want(t)
            v += (goal - v) * (1 - math.exp(-(9 if goal > v else 16) * STEP))
            if goal == 0 and v < 0.4:
                v = 0
            rate = turn(t) if v > 1 else 0
            yaw += rate * STEP
            if ground and todo and t >= todo[0]:
                vy, ground = JUMP, False
                todo.pop(0)
            if not ground:
                y += vy * STEP - GRAVITY * STEP * STEP / 2
                vy -= GRAVITY * STEP
                if y <= 0:
                    y, vy, ground = 0.0, 0.0, True
            x -= math.sin(yaw) * v * STEP
            z -= math.cos(yaw) * v * STEP
            self.root.append([x, y, z, yaw])
            self.speeds.append(v)
            self.input.append([round(v, 4), round(rate, 5), round(vy if not ground else 0, 4), 1 if ground else 0, round(y, 4)])

    def ask(self):
        return dict(id=self.id, seed=self.seed, mount=self.mount, dt=STEP, every=1, input=self.input)

    def at(self, i, floor, feet):
        x, y, z, yaw = self.root[max(0, min(len(self.root) - 1, i))]
        return place(x, floor + y + feet, z, 0, math.degrees(yaw))


def bends(t):
    return next((v for a, b, v in ((2.6, 3.02, 2.6), (3.1, 3.52, -2.6)) if a <= t < b), 0)


def course(id_, spot, **more):
    return Ride(id_, 13, lambda t: CRUISE if 1.25 <= t < 7 else 0, bends, [4.4], spot=spot, mount=True, **more)


class Stage:
    """Os percursos prontos e quem monta cada quadro: o boneco, o veículo e a poeira."""

    def __init__(self, rides, floor, folder, aspect=None):
        """aspect: a tela da cena da caixa (largura por altura), quando ela entra no filme."""
        data = abertura.lune("veiculos", dict(rides=[r.ask() for r in rides], scene=aspect and dict(dt=STEP, aspect=aspect)), folder)
        self.scene = data.get("scene")
        self.rides, self.data, self.floor, self.feet, self.sound = rides, data["rides"], floor, data["feet"], data["sound"]
        with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
            self.sizes = json.load(f)["parts"]
        with open(MODELS, encoding="utf-8") as f:
            self.labels = {r["name"]: sorted({p.split("_")[0] for p in r["parts"]}) for r in json.load(f) if r["name"].startswith("Veic")}

    def frame(self, shown, cam):
        """shown = [(n do percurso, passo)]; cam = [olho, alvo, lente, tombo]."""
        parts, models, puffs, tris = [], [], [], golpes.Tris()
        for n, i in shown:
            ride = self.rides[n]
            i = max(0, min(len(ride.root) - 1, i))
            pose, root = self.data[n]["frames"][i], ride.at(i, self.floor, self.feet)
            rows, _ = abertura.body(dict(who="Robber", bare=False), root, pose["parts"], self.sizes)
            parts += rows
            name = "Veic" + ride.id
            moves = {label: pose["moves"].get(label, pose["base"]) for label in self.labels[name] if label != "Pivot"}
            models.append(dict(name=name, at=mul(root, place(0, -self.feet, 0)), scale=1, moves=moves))
            for k, what, force in self.data[n]["events"]:
                age = (i - k) * STEP
                if 0 <= age < 0.6:
                    self.burst(puffs, ride, k, what, force, age)
        return dict(cam=cam, parts=parts, models=models, puffs=puffs, lights=[], tris=dict(v=tris.v, c=tris.c))

    def opening(self, n, i):
        """O passo i da cena da caixa (Shared/RideCut), com a câmera dela. O percurso n começa quando a pessoa sobe, com a caixa ainda na rua."""
        s, ride, t = self.scene, self.rides[n], i * STEP
        first, row = round(s["mount"] / STEP), s["frames"][min(i, len(s["frames"]) - 1)]
        x, _, z, yaw = ride.root[0]
        ground = place(x, self.floor, z, 0, math.degrees(yaw))
        cam = [*point(ground, row["eye"][:3]), *point(ground, row["eye"][3:6]), row["eye"][6], 0]
        if i >= first:
            out = self.frame([(n, i - first)], cam)
        else:
            rows, _ = abertura.body(dict(who="Robber", bare=False), mul(ground, place(0, self.feet, 0)), row["parts"], self.sizes)
            out = dict(cam=cam, parts=rows, models=[], puffs=[], lights=[], tris=dict(v=[], c=[]))
            if row.get("ride"):
                name = "Veic" + ride.id
                out["models"].append(dict(name=name, at=mul(ground, row["ride"]), scale=row["size"], moves={k: place(0, 0, 0) for k in self.labels[name] if k != "Pivot"}))
        small = 1 - max(0, min(1, (t - 2.62) / 0.2)) ** 2
        if small > 0 and "VeicCaixa" in self.labels:
            c = row["crate"]
            moves = {k: c["moves"].get(k, place(0, 0, 0) if c["up"] or k not in ("Tampa", "Sol", "Mico") else place(0, -500, 0)) for k in self.labels["VeicCaixa"] if k != "Pivot"}
            out["models"].append(dict(name="VeicCaixa", at=mul(ground, c["at"]), scale=[v * small for v in c["scale"]], moves=moves))
        for color, cf in row["bits"]:
            out["parts"].append(part(5, mul(ground, cf), s["bit"], "%02X%02X%02X" % tuple(color), radius=0.03))
        for when, count, wide, up, size, z in ((s["land"], 16, 5.5, 0.9, 1.5, s["back"]), (s["burst"], 9, 3.2, 3, 1.7, s["back"]), (s["out"], 8, 2.6, 0.7, 0.9, s["slide"]), (2.72, 11, 2.6, 2.4, 1.6, s["back"])):
            age = t - when
            if 0 <= age < 0.6:
                dice = random.Random(when)
                for q in range(count):
                    a, r = q / count * math.tau + dice.uniform(-0.2, 0.2), wide * (0.35 + 0.65 * (1 - (1 - age / 0.6) ** 2)) * dice.uniform(0.75, 1)
                    at = point(ground, [math.cos(a) * r, 0.3 + up * age * dice.uniform(0.6, 1.4), z + math.sin(a) * r])
                    out["puffs"].append(dict(at=at, size=size * (0.7 + 1.5 * age), color="DAD4E4", alpha=0.6 * (1 - age / 0.6), glow=0))
        return out

    def burst(self, puffs, ride, k, name, force, age):
        """A poeirinha da arrancada, do pouso e da freada e a fumacinha de quando o veículo aparece (no jogo, FX.Puff)."""
        dice = random.Random("%d%s" % (k, name))
        root = ride.at(k, self.floor, self.feet)
        speed = ride.speeds[min(k, len(ride.speeds) - 1)]
        if name in ("Go", "Push", "Step") and age < 0.45:
            for _ in range(5):
                p = mul(root, place(dice.uniform(-0.5, 0.5), -self.feet + 0.2 + dice.uniform(0.4, 1.8) * age, 1.7 + dice.uniform(1, 6) * age))[:3]
                puffs.append(dict(at=p, size=0.6 + 2.2 * age, color="CFC9DC", alpha=0.5 * (1 - age / 0.45), glow=0))
        elif name == "Land" and age < 0.5:
            for q in range(10):
                a = q / 10 * math.tau + dice.uniform(-0.2, 0.2)
                r = 0.9 + 7 * age * (1 - age)
                p = mul(root, place(math.cos(a) * r, -self.feet + 0.2 + 0.9 * age, math.sin(a) * r * 1.2 - speed * 0.5 * age))[:3]
                puffs.append(dict(at=p, size=(0.7 + 2.2 * age) * force, color="CFC9DC", alpha=0.5 * (1 - age / 0.5), glow=0))
        elif name == "Brake" and age < 0.55:
            for _ in range(8):
                p = mul(root, place(dice.uniform(-0.5, 0.5) * (1 + 3 * age), -self.feet + 0.25 + dice.uniform(0.5, 3) * age, -1.6 - dice.uniform(0.5, 6) * age))[:3]
                puffs.append(dict(at=p, size=0.6 + 2.6 * age, color="D8D2E2", alpha=0.55 * (1 - age / 0.55), glow=0))


def camera(ride, i, floor, view, more=1.0, follow=None):
    """tras = a câmera de quem joga, um pouco mais perto; lado; frente = de quem vem vindo, três quartos. more: quantas vezes mais longe. A câmera sobe quase tudo o
    que o pulo sobe."""
    x, y, z, _ = ride.root[max(0, min(len(ride.root) - 1, i))]
    if follow is not None:
        z = follow
    look = [x, floor + 2.5 + y * 0.8, z]
    far, high, around, lens = dict(tras=(12.5, 15, 180, 44), lado=(12.5, 7, 90, 42), frente=(12.5, 9, 32, 42), perto=(9.5, 7, 38, 42), ladoE=(12.5, 7, -90, 42), costas=(10, 14, 148, 42), baixo=(10, -4, 50, 46))[view]
    a, b, far = math.radians(high), math.radians(around), far * more
    eye = [look[0] + far * math.cos(a) * math.cos(b), look[1] + far * math.sin(a), look[2] + far * math.cos(a) * math.sin(b)]
    return [*eye, *look, lens, 0]


def world_near(path, spot, reach):
    with open(path, encoding="utf-8") as f:
        world = json.load(f)
    world["robbery"] = None
    world["parts"] = [p for p in world["parts"] if abs(p[1] - spot[0]) < reach + min(60, max(p[13:16]) / 2) and abs(p[3] - spot[1]) < reach + min(60, max(p[13:16]) / 2)]
    return roubo.near(world, spot[0], spot[1], reach)


def shoot(world, spot, frames, out, size, parts=1):
    """Os quadros no navegador (render.mjs --filme): out/q0000.png..."""
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cena, filme = os.path.join(tmp, "cena.json"), os.path.join(tmp, "filme.json")
        with open(cena, "w", encoding="utf-8") as f:
            json.dump(world, f)
        with open(filme, "w", encoding="utf-8") as f:
            json.dump(dict(luz=dict(pos=[spot[0] + 20, 14, spot[1] + 30], target=[spot[0], 2, spot[1]], zone=1), frames=frames), f)
        with roubo.turn(3):
            runs = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), cena, out, "--tamanho=%dx%d" % size, "--filme=%s:%d/%d" % (filme, n, parts)],
                                     cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n in range(parts)]
            for run in runs:
                text = run.communicate()[0].strip()
                if run.returncode:
                    raise SystemExit(text[-1500:])
                print(text[-200:])
    return [os.path.join(out, "q%04d.png" % i) for i in range(len(frames))]


def tag(im, text, x, y, size, fill="white", anchor="lt"):
    ImageDraw.Draw(im).text((x, y), text, font=ImageFont.truetype(golpes.FONT, size), fill=fill, anchor=anchor, stroke_width=max(2, size // 11), stroke_fill=(24, 18, 40))


def sheet(world, out, opts, spot, floor):
    """A folha de conferência: uma coluna por instante do percurso, uma linha por vista."""
    id_, views = opts.get("id", "Bicicleta"), opts.get("vistas", "tras,lado,frente").split(",")
    times = opts.get("tempos", TIMES).split(",")
    w, h = map(int, opts.get("tamanho", "300x300").split("x"))
    with tempfile.TemporaryDirectory() as tmp:
        stage = Stage([course(id_, spot, seed=0.3)], floor, tmp)
        steps = [int(float(t) / STEP) for t in times]
        frames = [stage.frame([(0, i)], camera(stage.rides[0], i, floor, view, float(opts.get("longe", 1)))) for view in views for i in steps]
        # o mapa anda com ele: a câmera de cada instante vê o pedaço da rua onde ele está
        files = shoot(world, spot, frames, os.path.join(tmp, "q"), (w, h), int(opts.get("partes", 1)))
        cols = int(opts.get("colunas", len(times)))
        blocks = [list(range(k, min(k + cols, len(times)))) for k in range(0, len(times), cols)]
        page = Image.new("RGB", (w * cols, h * len(views) * len(blocks)), (24, 20, 42))
        for b, block in enumerate(blocks):
            for v in range(len(views)):
                for c, k in enumerate(block):
                    im = Image.open(files[v * len(times) + k]).convert("RGB")
                    if v == 0:
                        tag(im, "%s %s" % (times[k], WORDS.get(times[k], "")), 8, 6, 20)
                    page.paste(im, (c * w, (b * len(views) + v) * h))
        target = os.path.join(out, opts.get("nome", "folha_" + id_) + ".jpg")
        page.save(target, quality=90)
        print(target, page.size)


def photos(world, out, opts, spot, floor):
    """--foto=nome:Id:segundo:vista"""
    asks = [a.split(":") for a in opts["foto"].split("|")]
    size = tuple(map(int, opts.get("tamanho", "1600x900").split("x")))
    with tempfile.TemporaryDirectory() as tmp:
        ids = sorted({a[1] for a in asks})
        stage = Stage([course(i, spot, seed=0.3) for i in ids], floor, tmp)
        frames = [stage.frame([(ids.index(a[1]), int(float(a[2]) / STEP))], camera(stage.rides[ids.index(a[1])], int(float(a[2]) / STEP), floor, a[3], float(opts.get("longe", 1)))) for a in asks]
        for a, file in zip(asks, shoot(world, spot, frames, os.path.join(tmp, "q"), size)):
            Image.open(file).convert("RGB").save(os.path.join(out, a[0] + ".jpg"), quality=92)
            print(os.path.join(out, a[0] + ".jpg"))


def scene_sheet(world, out, opts, spot, floor):
    """A folha da cena da caixa: o que a câmera dela vê em cada instante; --vista=lado (ou outra) mostra de fora."""
    times = [float(t) for t in opts.get("tempos", "0.1,0.34,0.6,0.78,0.9,1.02,1.16,1.24,1.36,1.6,1.9,2.2,2.5,2.98").split(",")]
    w, h = map(int, opts.get("tamanho", "480x270").split("x"))
    with tempfile.TemporaryDirectory() as tmp:
        stage = Stage([course(opts["cena"], spot, seed=0.3)], floor, tmp, w / h)
        frames = [stage.opening(0, round(t / STEP)) for t in times]
        if "vista" in opts:
            for f in frames:
                f["cam"] = camera(stage.rides[0], 0, floor, opts["vista"], float(opts.get("longe", 1.7)))
        files = shoot(world, spot, frames, os.path.join(tmp, "q"), (w, h), int(opts.get("partes", 1)))
        cols = int(opts.get("colunas", 4))
        page = Image.new("RGB", (w * cols, h * math.ceil(len(times) / cols)), (24, 20, 42))
        for k, file in enumerate(files):
            im = Image.open(file).convert("RGB")
            if len(files) > 1:
                tag(im, "%.2f" % times[k], 8, 6, 20)
            page.paste(im, (k % cols * w, k // cols * h))
        page = page.crop((0, 0, w * min(cols, len(times)), page.height))
        target = os.path.join(out, opts.get("nome", "cena_" + opts["cena"]) + ".jpg")
        page.save(target, quality=92)
        print(target, page.size)


def blend(a, b, k):
    k = max(0, min(1, k))
    k = k * k * (3 - 2 * k)
    return [p + (q - p) * k for p, q in zip(a, b)]


def soundtrack(stage, takes, total, target):
    """A trilha: os sons do jogo (art/sons/veiculos.py) na hora dos avisos do RideMoves, no volume e na pressa do RideFX. takes = [(segundo do filme, percurso, do
    passo, até o passo, força)]; o percurso None é a cena da caixa."""
    import numpy as np

    sons = os.path.join(ROOT, "avenida", "art", "sons", "veiculos")
    with open(sons + ".py", encoding="utf-8") as f:
        text = f.read()
    keys = ast.literal_eval(text[text.index("KEYS = {") + 7: text.index("}", text.index("KEYS = {")) + 1])  # só a tabela: o golpes de lá tem o nome do daqui
    files, heard, info, rate = {key: name for name, key in keys.items()}, {}, stage.sound, 44100
    mix = np.zeros(int((total + 1) * rate))

    def wave(key):
        if key not in heard:
            raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(sons, files[key] + ".ogg"), "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"], capture_output=True, check=True)
            heard[key] = np.frombuffer(raw.stdout, dtype="<f4").astype(float)
        return heard[key]

    def play(key, at, volume):
        x, i = wave(key), int(at * rate)
        x = x[: max(0, len(mix) - i)]
        mix[i: i + len(x)] += x * volume * info["volume"]
    for at, n, a, b, force in takes:
        if n is None:
            s = stage.scene
            for key, when in (("VeicCaixaCai", s["land"]), ("VeicCaixaAbre", s["burst"]), ("VeicSobe", s["mount"])):
                play(key, at + when, force)
            continue
        ride, data = stage.rides[n], stage.data[n]
        for k, name, power in data["events"]:
            if a <= k < b and name in info["events"] and info["hush"].get(ride.id) != name:
                play(info["events"][name], at + (k - a) * STEP, force * (min(1, power) if name == "Land" else 1))
        x = wave(info["loops"][ride.id])
        t = np.arange(int((b - a) * STEP * rate)) / rate
        when = np.arange(b - a + 1) * STEP
        go, fast = (np.interp(t, when, [data["frames"][min(i, len(data["frames"]) - 1)][k] for i in range(a, b + 1)]) for k in ("go", "fast"))
        turn = np.cumsum(0.8 + 0.5 * fast) % len(x)
        edge = np.clip(np.minimum(t, t[-1] - t) / 0.06, 0, 1)
        i = int(at * rate)
        mix[i: i + len(t)] += np.interp(turn, np.arange(len(x)), x) * go * edge * info["loop"] * force
    mix = mix[: int(total * rate)]
    mix *= 0.7 / max(1e-6, np.abs(mix).max())
    with wavemod.open(target, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((mix * 32767).astype("<i2").tobytes())


def film(world, out, opts, spot, floor):
    """O filminho: a caixa abre com o primeiro e a pessoa vai embora em cima dele; um pedaço de cada um dos outros (o pulo é a graça); e todos juntos."""
    ids, step = opts.get("ids", "Patinete,Bicicleta,Hoverboard").split(","), round(1 / STEP / float(opts.get("fps", 30)))
    size = tuple(map(int, opts.get("tamanho", "1280x720").split("x")))
    clips = [("frente", 3.86, 5.16), ("ladoE", 3.9, 5.16), ("perto", 3.9, 5.2), ("lado", 3.86, 5.16), ("frente", 3.86, 5.3)]
    gap = 5.2
    with tempfile.TemporaryDirectory() as tmp:
        solo = [course(i, spot, seed=0.3) for i in ids]
        crowd = [Ride(i, 4, lambda t: CRUISE, jumps=[1.1 + 0.13 * k], spot=spot, seed=0.17 * k, start=CRUISE, side=(k - (len(ids) - 1) / 2) * gap) for k, i in enumerate(ids)]
        stage = Stage(solo + crowd, floor, tmp, size[0] / size[1])
        first, total, frames = round(stage.scene["mount"] / STEP), len(stage.scene["frames"]) - 1, []
        fps, bye = round(1 / STEP / step), total + round(2.1 / STEP)
        takes = [(0, None, 0, 0, 1), (first * STEP, 0, 0, bye - first, 1)]
        for i in range(0, bye, step):
            if i <= total:
                frames.append(stage.opening(0, i))
            else: # a câmera da cena fica olhando ele ir embora, e vai atrás
                own = stage.opening(0, total)["cam"]
                frames.append(stage.frame([(0, i - first)], blend(own, camera(solo[0], i - first, floor, "frente", 1.25), (i - total) * STEP / 0.9)))
        for n in range(1, len(ids)):
            view, a, b = clips[(n - 1) % len(clips)]
            takes.append((len(frames) / fps, n, round(a / STEP), round(b / STEP), 1))
            for i in range(round(a / STEP), round(b / STEP), step):
                frames.append(stage.frame([(n, i)], camera(solo[n], i, floor, view, 1.12)))
        takes += [(len(frames) / fps, len(ids) + k, round(0.5 / STEP), round(2.7 / STEP), 0.5) for k in range(len(ids))]
        for i in range(round(0.5 / STEP), round(2.7 / STEP), step):
            cam = camera(crowd[0], i, floor, "frente", 1.5 + 0.22 * len(ids), follow=spot[1])
            frames.append(stage.frame([(len(ids) + k, i) for k in range(len(ids))], cam))
        print("%d quadros" % len(frames))
        folder, voice, target = os.path.join(tmp, "q"), os.path.join(tmp, "som.wav"), os.path.join(out, opts.get("nome", "veiculos") + ".mp4")
        soundtrack(stage, takes, len(frames) / fps, voice)
        if "so-som" in opts:
            shutil.move(voice, target[:-4] + ".wav")
            return
        shoot(world, spot, frames, folder, size, int(opts.get("partes", 1)))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(folder, "q%04d.png"), "-i", voice,
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", target], check=True)
        print(target)


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--") and not a.startswith("--foto=")}
    fotos = [a.split("=", 1)[1] for a in args if a.startswith("--foto=")]
    if fotos:
        opts["foto"] = "|".join(fotos)
    args = [a for a in args if not a.startswith("--")]
    source, out = args[0], os.path.abspath(args[1])
    os.makedirs(out, exist_ok=True)
    spot = tuple(float(v) for v in opts["lugar"].split(",")) if "lugar" in opts else SPOT
    floor = float(opts.get("chao", 0.12))
    world = world_near(source, (spot[0] + float(opts.get("adiante", 60)), spot[1]), float(opts.get("volta", 110)))
    if "folha" in opts:
        sheet(world, out, opts, spot, floor)
    if "foto" in opts:
        photos(world, out, opts, spot, floor)
    if "cena" in opts:
        scene_sheet(world, out, opts, spot, floor)
    if "filme" in opts:
        film(world, out, opts, spot, floor)


if __name__ == "__main__":
    main(sys.argv[1:])
