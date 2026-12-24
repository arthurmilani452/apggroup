#!/usr/bin/env python3
"""
Fotos e filme de estudo do skate (Shared/SkateRules, Shared/SkateMoves): o boneco, a prancha do Blender, o rastro, a poeira e a faísca, no mapa da prévia,
vistos da câmera do jogo (por trás) e de lado. "Hoje" é a pose de antes (SkateRide parada, prancha colada na raiz, rastro de fita alta).

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/skate.py mapa.json <pasta> --poses=Idle:0,Push:0.4,Air:0.5     movimentos sozinhos, por trás, de lado e de frente
    python3 avenida/tools/preview/skate.py mapa.json <pasta> --folha                             skate.jpg: hoje e novo, por trás e de lado
    python3 avenida/tools/preview/skate.py mapa.json <pasta> --filme [--fps=30]                  skate.mp4: hoje e depois o novo
    opções: --lugar=x,z (o começo; anda para +X), --centro=x,z e --volta=studs (o pedaço do mapa que entra), --estilo=Gelo, --partes=n (navegadores),
    --quadros=pasta (guarda os quadros do filme; os que já estão lá não são desenhados de novo)

É ESTUDO: o boneco é de blocos (no jogo é o avatar de quem joga), a luz é a da prévia e o rastro é desenhado aqui com as contas do Trail. As poses são as
do jogo: skate.luau roda o SkateRules de verdade em cima de um percurso de mentira. A prova é no Roblox.
"""
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco e as contas de CFrame
import armas  # noqa: E402  as fitas, a câmera e a ida ao navegador
import roubo  # noqa: E402  near

HERE, ROOT, mul, place, part = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place, abertura.part
SPOT = (100, 0)  # a avenida do Bairro
STEP = 1 / 60
GRAVITY, JUMP = 196.2, 50
ORDER = ["Classico", "Neon", "Fogo", "Gelo", "Ouro", "ArcoIris"]
OLD_TRAIL = dict(up=0.6, back=1.9, face=True, air=True, wide=[(0, 0.3), (0.12, 0.85), (0.25, 1), (1, 0)], alpha=[(0, 0.05), (1, 1)])
NEW_TRAIL = dict(up=0.14, back=2.9, face=False, air=False, wide=[(0, 0.12), (0.12, 0.55), (0.3, 1), (1, 0.1)], alpha=None)  # a transparência vem do Clear do estilo, como no FX


def invert(a):
    r = a[3:]
    t = [r[0], r[3], r[6], r[1], r[4], r[7], r[2], r[5], r[8]]
    return [-sum(t[i * 3 + k] * a[k] for k in range(3)) for i in range(3)] + t


def curve(points, u):
    for (a, x), (b, y) in zip(points, points[1:]):
        if u <= b:
            return x + (y - x) * (u - a) / (b - a)
    return points[-1][1]


class Ride:
    """Um percurso: a cada passo, a velocidade que a pessoa pede, a curva e os pulos; daí saem o caminho e o que o SkateRules recebe."""

    def __init__(self, seconds, want, turn=lambda t: 0, jumps=(), carry=False, style="Gelo", spot=SPOT, seed=0, mount=False, start=0.0):
        self.style, self.carry, self.seed, self.mount = style, carry, seed, mount
        self.root, self.input, self.speeds = [], [], []
        x, z, yaw, y, vy, v, ground = spot[0], spot[1], -math.pi / 2, 0.0, 0.0, start, True
        todo = list(jumps)
        for i in range(int(seconds / STEP) + 1):
            t = i * STEP
            goal = want(t)
            v += (goal - v) * (1 - math.exp(-(9 if goal > v else 14) * STEP))
            if goal == 0 and v < 0.4:
                v = 0
            rate = turn(t) if v > 1 else 0
            yaw += rate * STEP
            if ground and todo and t >= todo[0][0]:
                vy, ground = todo.pop(0)[1], False
            if not ground:
                y += vy * STEP - GRAVITY * STEP * STEP / 2
                vy -= GRAVITY * STEP
                if y <= 0:
                    y, vy, ground = 0.0, 0.0, True
            x -= math.sin(yaw) * v * STEP
            z -= math.cos(yaw) * v * STEP
            self.root.append([x, y, z, yaw])
            self.speeds.append(v)
            self.input.append([round(v, 4), round(rate, 5), round(vy if not ground else 0, 4), 1 if ground else 0, round(y, 4), 1 if carry else 0])

    def ask(self, every):
        return dict(style=self.style, seed=self.seed, mount=self.mount, dt=STEP, every=every, input=self.input)

    def at(self, i, floor):
        """A raiz do boneco no passo i, no mundo (o chão do skate a 4,19 dela)."""
        x, y, z, yaw = self.root[max(0, min(len(self.root) - 1, i))]
        return place(x, floor + y + 4.1924, z, 0, math.degrees(yaw))


def lune(ask, folder):
    return abertura.lune("skate", ask, folder)


def trail(tris, ride, i, floor, style, look, eye):
    """A fita atrás da prancha, passo a passo, da ponta velha para a nova. A nova não nasce no ar (FX.SkateTrail)."""
    cfg = style["Trail"]
    colors = [tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in cfg["Colors"]]
    life, wide, clear = cfg["Life"], cfg["Width"], cfg["Clear"]
    alpha = look["alpha"] or [(0, 1), (0.1, 0.6), (0.28, clear), (0.6, 0.3 + clear / 2), (1, 1)]
    rows = []
    for k in range(max(0, i - int(life / STEP)), i + 1):
        root = ride.at(k, floor)
        rows.append(((i - k) * STEP / life, mul(root, place(0, -4.1924 + look["up"], look["back"])), look["air"] or ride.input[k][3] == 1))
    for (u0, a, there), (u1, b, here) in zip(rows, rows[1:]):
        way = armas.plus(b, a, -1)
        if sum(w * w for w in way) < 1e-6 or not (there and here):
            continue
        ends = []
        for u, cf in ((u0, a), (u1, b)):
            across = armas.unit(armas.cross(armas.unit(way), armas.unit(armas.plus(eye, cf, -1)))) if look["face"] else [cf[3], cf[6], cf[9]]
            half = wide / 2 * curve(look["wide"], u)
            pos = u * (len(colors) - 1)
            n = min(len(colors) - 2, int(pos))
            rgb = armas.lerp(colors[n], colors[n + 1], pos - n)
            ends.append((armas.plus(cf, across, half), armas.plus(cf, across, -half), (rgb, 1 - curve(alpha, u))))
        (a0, a1, ca), (b0, b1, cb) = ends
        tris.quad(a0, a1, b1, b0, ca, ca, cb, cb)


class Shot:
    """Monta os quadros: o boneco, a prancha, o rastro e os efeitos."""

    def __init__(self, floor, sizes, styles, bag=None):
        self.floor, self.sizes, self.styles, self.bag = floor, sizes, styles, bag

    def frame(self, root, pose, style, cam, ride=None, step=0, look=None, events=(), carry=False, chase=None):
        parts, torso = abertura.body(dict(who="Robber", bare=False), root, pose["parts"], self.sizes)
        base = place(0, -4.1924, 0)
        at = mul(mul(root, pose["wheels"]), base)
        top = mul(mul(invert(mul(pose["wheels"], base)), pose["deck"]), base)
        # a cor de um modelo é a do primeiro quadro: vai um skate de cada estilo, sempre na mesma ordem, e os que não são deste quadro ficam longe
        away, models = place(root[0], -300, root[2]), []
        for name in ORDER:
            paint = {k: v.lstrip("#") for k, v in (self.styles[name]["Colors"] or {}).items()}
            models.append(dict(name="Skate", at=at if name == style else away, scale=1, colors=paint, moves=dict(Prancha=top, Lixa=top, Raio=top)))
        models.append(dict(name="Malote", at=mul(torso, place(0, -0.55 + 0.85 * 0.8, 0.62)) if carry else away, scale=0.8))
        tris, puffs = armas.Tris(), []
        if ride and look:
            trail(tris, ride, step, self.floor, self.styles[style], look, cam[:3])
        for k, name, force in events:
            age = (step - k) * STEP
            if ride and 0 <= age < 0.6:
                self.burst(puffs, ride, k, name, force, age)
        return dict(cam=cam, parts=parts, models=models, puffs=puffs, lights=[], tris=dict(v=tris.v, c=tris.c))

    def burst(self, puffs, ride, k, name, force, age):
        """A poeirinha da remada e do pouso e a faísca da freada (no jogo, FX.Puff)."""
        dice = random.Random("%d%s" % (k, name))
        root = ride.at(k, self.floor)
        speed = ride.speeds[min(k, len(ride.speeds) - 1)]
        if name == "Push" and age < 0.45:
            for _ in range(4):
                p = mul(root, place(1.05 + dice.uniform(-0.2, 0.3), -4.0 + dice.uniform(0.4, 1.4) * age, 0.4 + dice.uniform(0, 5) * age - speed * 0.15 * age))[:3]
                puffs.append(dict(at=p, size=0.5 + 1.7 * age, color="CFC9DC", alpha=0.5 * (1 - age / 0.45), glow=0))
        elif name == "Land" and age < 0.5:
            for q in range(10):
                a = q / 10 * math.tau + dice.uniform(-0.2, 0.2)
                r = 0.8 + 6.5 * age * (1 - age)
                p = mul(root, place(math.cos(a) * r, -4.0 + 0.9 * age, math.sin(a) * r * 1.2 - speed * 0.3 * age))[:3]
                puffs.append(dict(at=p, size=(0.6 + 2.0 * age) * force, color="CFC9DC", alpha=0.5 * (1 - age / 0.5), glow=0))
        elif name == "Brake" and age < 0.3:
            for _ in range(3):
                p = mul(root, place(dice.uniform(-0.4, 0.4) * (1 + 4 * age), -4.05 + dice.uniform(1, 7) * age - 14 * age * age, 1.3 + dice.uniform(1, 9) * age))[:3]
                puffs.append(dict(at=p, size=0.34 * (1 - age / 0.3), color="FFC85A", alpha=1, glow=1))


def behind(root, floor, far=14.0, lens=40, up=0.2, high=17):
    """A câmera do jogo: atrás dele, um pouco para baixo; a lente menor só recorta o meio da tela (a de verdade é 70)."""
    flat = [root[0], root[1], root[2]]
    back = armas.unit([root[5], 0, root[11]])
    a = math.radians(high)
    look = [flat[0], floor + 4.1924 + up, flat[2]]
    return [*[look[i] + back[i] * far * math.cos(a) + (far * math.sin(a) if i == 1 else 0) for i in range(3)], *look, lens, 0]


def side(root, floor, far=13.0, lens=36, up=-0.9, turn=0.0):
    right = [root[3], 0, root[9]]
    fwd = [-root[5], 0, -root[11]]
    c, s = math.cos(turn), math.sin(turn)
    way = armas.unit([right[i] * c + fwd[i] * s for i in range(3)])
    look = [root[0], floor + 4.1924 + up, root[2]]
    return [*[look[i] + way[i] * far + (1.4 if i == 1 else 0) for i in range(3)], *look, lens, 0]


def world_near(path, spot, reach):
    with open(path, encoding="utf-8") as f:
        world = json.load(f)
    world["robbery"] = None
    world["parts"] = [p for p in world["parts"] if abs(p[1] - spot[0]) < reach + min(60, max(p[13:16]) / 2) and abs(p[3] - spot[1]) < reach + min(60, max(p[13:16]) / 2)]
    return roubo.near(world, spot[0], spot[1], reach)


def font(size):
    return ImageFont.truetype(armas.FONT, size)


def poses(world, out, opts, sizes, spot, floor):
    """Movimentos sozinhos: por trás, de lado e de frente."""
    asks = [dict(move=p.split(":")[0], t=float(p.split(":")[1]), lean=float((p.split(":") + ["0"])[2])) for p in opts["poses"].split(",")]
    with tempfile.TemporaryDirectory() as tmp:
        data = lune(dict(poses=asks), tmp)
        shot = Shot(floor, sizes, data["styles"])
        root = place(spot[0], floor + 4.1924, spot[1], 0, -90)
        style = opts.get("estilo", "Gelo")
        frames = []
        for pose in data["poses"]:
            for cam in (behind(root, floor, lens=32, up=-0.6), side(root, floor, lens=34), side(root, floor, lens=34, turn=2.2)):
                frames.append(shot.frame(root, pose, style, cam))
        w, h = map(int, opts.get("tamanho", "300x330").split("x"))
        names = armas.render(world, spot, frames, os.path.join(tmp, "q"), (w, h), int(opts.get("partes", 1)))
        sheet = Image.new("RGB", (w * len(asks), h * 3))
        for i, name in enumerate(names):
            im = Image.open(name).convert("RGB")
            if i % 3 == 0:
                ImageDraw.Draw(im).text((8, 6), "%s %.2f" % (asks[i // 3]["move"], asks[i // 3]["t"]) + ("  erro %.2f" % data["poses"][i // 3]["miss"] if data["poses"][i // 3]["miss"] > 0.01 else ""),
                                        font=font(22), fill="white", stroke_width=2, stroke_fill="black")
            sheet.paste(im, (w * (i // 3), h * (i % 3)))
        target = os.path.join(out, opts.get("nome", "poses") + ".jpg")
        sheet.save(target, quality=90)
        print(target)


def lean_today(ride, clock=STEP, top=0.34, gain=0.12, rush=7):
    """O tombo de antes (EscapeFX): a curva alisada."""
    out, now = [], 0.0
    for row in ride.input:
        goal = max(-top, min(top, row[1] * gain))
        now += (goal - now) * (1 - math.exp(-rush * clock))
        out.append(now)
    return out


class Take:
    """Um percurso com as duas versões prontas: hoje (a pose de antes) e o novo (o SkateRules)."""

    def __init__(self, ride, shot, data, old):
        self.ride, self.shot, self.frames, self.events, self.old = ride, shot, data["frames"], data["events"], old

    def frame(self, i, cam, new=True):
        root = self.ride.at(i, self.shot.floor)
        if new:
            return self.shot.frame(root, self.frames[i], self.ride.style, cam, self.ride, i, NEW_TRAIL, self.events, self.ride.carry)
        return self.shot.frame(root, self.old[i], self.ride.style, cam, self.ride, i, OLD_TRAIL, (), self.ride.carry)

    def when(self, state, nth=1, after=0.0):
        """O passo em que ele entra nesse movimento pela vez nth, mais `after` segundos."""
        seen = 0
        for i, f in enumerate(self.frames):
            if f["state"] == state and (i == 0 or self.frames[i - 1]["state"] != state):
                seen += 1
                if seen == nth:
                    return i + int(after / STEP)
        raise SystemExit("o percurso não tem " + state)


def takes(rides, floor, sizes, folder):
    old = [dict(clip="SkateRide", t=i * STEP, lean=v) for r in rides for i, v in enumerate(lean_today(r))]
    data = lune(dict(rides=[r.ask(1) for r in rides], old=old), folder)
    shot = Shot(floor, sizes, data["styles"])
    out, n = [], 0
    for r, d in zip(rides, data["rides"]):
        out.append(Take(r, shot, d, data["old"][n:n + len(r.input)]))
        n += len(r.input)
    return out


def tag(im, text, x, y, size, fill="white", back=None, anchor="lt"):
    d = ImageDraw.Draw(im)
    f = font(size)
    box = d.textbbox((x, y), text, font=f, anchor=anchor)
    if back:
        d.rounded_rectangle((box[0] - size * 0.35, box[1] - size * 0.25, box[2] + size * 0.35, box[3] + size * 0.25), size * 0.35, fill=back)
        d.text((x, y), text, font=f, fill=fill, anchor=anchor)
    else:
        d.text((x, y), text, font=f, fill=fill, anchor=anchor, stroke_width=max(2, size // 11), stroke_fill=(24, 18, 40))


def go(speed, start, stop):
    return lambda t: speed if start <= t < stop else 0


def flat(root, floor):
    """A pessoa sem o rumo e sem a altura: as câmeras olham sempre ao longo da rua."""
    return place(root[0], floor + 4.1924, root[2], 0, -90)


def sheet(world, out, opts, sizes, spot, floor):
    """skate.jpg: em cima a câmera do jogo, embaixo de lado; hoje e novo, o mesmo instante do mesmo percurso; e a manobra de cada skate."""
    style = opts.get("estilo", "Gelo")

    def ride(*args, **more):
        return Ride(*args, **dict(dict(style=style, spot=spot), **more))
    names = dict(Classico="CLÁSSICO", Neon="NEON", Fogo="FOGO", Gelo="GELO", Ouro="OURO", ArcoIris="ARCO-ÍRIS")
    rides = [ride(4, go(24, 1.6, 9)), ride(3, go(24, 0, 9), lambda t: 3.2 if 2 < t < 2.4 else 0, start=24), ride(2, go(24, 0, 9), jumps=[(0.8, JUMP)], start=24),
             ride(2, go(24, 0, 0.7), start=24), ride(4, go(24, 0.2, 9), carry=True)]
    rides += [ride(1.7, go(24, 0, 9), jumps=[(0.6, JUMP)], style=name, start=24) for name in ORDER]
    with tempfile.TemporaryDirectory() as tmp:
        start, bend, hop, halt, bag, *tricks = takes(rides, floor, sizes, tmp)
        kick = start.when("Kick")
        moments = [("PARADO", start, int(0.9 / STEP)), ("REMADA 1", start, kick + int(0.62 / STEP)), ("REMADA 2", start, kick + int(0.7 / STEP)), ("REMADA 3", start, kick + int(0.86 / STEP)),
                   ("CURVA", bend, int(2.38 / STEP)), ("PULO", hop, hop.when("Air", after=0.24)), ("FREADA", halt, halt.when("Brake", after=0.2)), ("COM O MALOTE", bag, int(2.9 / STEP))]
        w, h = map(int, opts.get("tamanho", "330x400").split("x"))
        frames = []
        for back in (True, False):
            for new in (False, True):
                for _, take, i in moments:
                    root, high = flat(take.ride.at(i, floor), floor), take.ride.root[i][1]
                    frames.append(take.frame(i, behind(root, floor, lens=38, up=-0.35 + high * 0.75) if back else side(root, floor, lens=39, up=-0.4 + high * 0.9), new))
        for take in tricks:
            i = take.when("Air", after=0.17 if take.ride.style != "Gelo" else 0.24)
            root, high = flat(take.ride.at(i, floor), floor), take.ride.root[i][1]
            frames.append(take.frame(i, side(root, floor, far=14, lens=36, up=-0.9 + high, turn=-0.75), True))
        files = armas.render(world, spot, frames, os.path.join(tmp, "q"), (w, h), int(opts.get("partes", 2)))
        head, gap, left = 92, 6, 128
        wide = left + len(moments) * (w + gap)
        rows = [("HOJE", (150, 150, 162)), ("NOVO", (46, 176, 98))] * 2
        page = Image.new("RGB", (wide, head + 4 * (h + gap) + 2 * 46 + 60 + h + 24), (24, 20, 42))
        tag(page, "SKATE: HOJE E NOVO", 24, 22, 46)
        tag(page, "Estudo. Ainda não está no jogo.", wide - 24, 34, 26, anchor="rt")
        y, n = head, 0
        for r, (title, color) in enumerate(rows):
            if r % 2 == 0:
                tag(page, "POR TRÁS, NA CÂMERA DO JOGO" if r == 0 else "DE LADO", left, y + 6, 28, fill=(255, 214, 90))
                y += 46
            tag(page, title, left // 2, y + h // 2, 34, back=color, anchor="mm")
            for c, (name, _, _) in enumerate(moments):
                im = Image.open(files[n]).convert("RGB")
                n += 1
                if title == "NOVO":
                    tag(im, name, 10, 8, 26)
                page.paste(im, (left + c * (w + gap), y))
            y += h + gap
        tag(page, "A MANOBRA DE CADA SKATE, NO PULO", left, y + 14, 28, fill=(255, 214, 90))
        y += 60
        k = (wide - left - gap * 5) // 6
        for c, take in enumerate(tricks):
            im = Image.open(files[n]).convert("RGB")
            n += 1
            crop = im.resize((k, int(im.height * k / im.width)), Image.LANCZOS)
            top = max(0, (crop.height - h) // 2)
            crop = crop.crop((0, top, k, top + h))
            tag(crop, names[take.ride.style], 10, 8, 28)
            page.paste(crop, (left + c * (k + gap), y))
        target = os.path.join(out, "skate.jpg")
        page.save(target, quality=90)
        print(target, page.size)


WORDS = dict(Idle="PARADO", On="SUBINDO", Kick="REMADA", Push="REMADA", Glide="DESLIZE", Air="PULO COM MANOBRA", Land="POUSO", Brake="FREADA")


def film(world, out, opts, sizes, spot, floor):
    """skate.mp4: o mesmo percurso hoje e depois no novo, por trás (a câmera do jogo) e de lado; no fim, o novo com o malote nas costas."""
    style, fps = opts.get("estilo", "Gelo"), int(opts.get("fps", 30))
    skip = int(round(1 / STEP / fps))
    bends = [(3.3, 3.65, 2.7), (3.65, 4.35, -2.7), (4.35, 4.7, 2.7)]

    def turn(t):
        return next((v for a, b, v in bends if a <= t < b), 0)
    run = Ride(7.8, go(24, 1.4, 6.2), turn, [(5.1, JUMP)], style=style, spot=spot)
    bag = Ride(2.6, go(24, 0, 9), lambda t: 2.7 if 1.7 < t < 2.05 else -2.7 if 2.05 < t < 2.4 else 0, style=style, spot=spot, carry=True, start=24)
    with tempfile.TemporaryDirectory() as tmp:
        run, bag = takes([run, bag], floor, sizes, tmp)
        plan = [(run, i, False) for i in range(int(1.0 / STEP), int(5.7 / STEP), skip)] + [(run, i, True) for i in range(int(0.5 / STEP), int(7.6 / STEP), skip)]
        plan += [(bag, i, True) for i in range(int(0.5 / STEP), int(2.5 / STEP), skip)]
        w, h = map(int, opts.get("tamanho", "480x540").split("x"))
        frames, eye = [], None
        for k, (take, i, new) in enumerate(plan):
            root, high = flat(take.ride.at(i, floor), floor), take.ride.root[i][1]
            cut = k == 0 or plan[k - 1][0] is not take or plan[k - 1][2] != new
            eye = root[2] if cut else eye + (root[2] - eye) * 0.25  # a câmera vai atrás dele de leve: dá para ver o caminho da curva
            shown = [*root[:2], eye, *root[3:]]
            frames += [take.frame(i, behind(shown, floor, far=15, lens=44, up=0.1 + high * 0.5), new), take.frame(i, side(shown, floor, far=15, lens=42, up=-0.2 + high * 0.5), new)]
        kept = opts.get("quadros") or os.path.join(tmp, "q")
        os.makedirs(kept, exist_ok=True)
        shots = [os.path.join(kept, "q%04d.png" % k) for k in range(len(frames))]
        todo = [k for k, shot in enumerate(shots) if not os.path.exists(shot)]
        if todo:
            drawn = armas.render(world, spot, [frames[k] for k in todo], os.path.join(tmp, "novos"), (w, h), int(opts.get("partes", 2)))
            for k, shot in zip(todo, drawn):
                shutil.move(shot, shots[k])
        joined = os.path.join(tmp, "f")
        os.makedirs(joined)
        for k, (take, i, new) in enumerate(plan):
            page = Image.new("RGB", (w * 2 + 6, h), (24, 20, 42))
            page.paste(Image.open(shots[k * 2]).convert("RGB"), (0, 0))
            page.paste(Image.open(shots[k * 2 + 1]).convert("RGB"), (w + 6, 0))
            tag(page, "NOVO" if new else "HOJE", 24, 24, 38, back=(46, 176, 98) if new else (120, 120, 134))
            tag(page, "ESTUDO. AINDA NÃO ESTÁ NO JOGO.", w * 2 - 10, 16, 20, anchor="rt")
            if new:
                state = take.frames[i]["state"]
                word = "CURVA" if state in ("Glide", "Push") and abs(take.ride.input[i][1]) > 1 else WORDS[state]
                tag(page, word + (" COM O MALOTE" if take is bag else ""), w + 3, h - 24, 34, anchor="mb")
            page.save(os.path.join(joined, "f%04d.png" % k))
        target = os.path.join(out, "skate.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(joined, "f%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                        "-movflags", "+faststart", target], check=True)
        print(target, "%.1f s" % (len(plan) / fps))


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out = args[0], os.path.abspath(args[1])
    os.makedirs(out, exist_ok=True)
    spot = tuple(float(v) for v in opts["lugar"].split(",")) if "lugar" in opts else SPOT
    floor = float(opts.get("chao", 0.12))
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    centre = tuple(float(v) for v in opts["centro"].split(",")) if "centro" in opts else spot
    world = world_near(source, centre, float(opts.get("volta", 60)))
    if "poses" in opts:
        poses(world, out, opts, sizes, spot, floor)
    if "folha" in opts:
        sheet(world, out, opts, sizes, spot, floor)
    if "filme" in opts:
        film(world, out, opts, sizes, spot, floor)


if __name__ == "__main__":
    main(sys.argv[1:])
