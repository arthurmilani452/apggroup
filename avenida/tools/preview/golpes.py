#!/usr/bin/env python3
"""
O filme e as fotos grandes dos golpes: cada arma saca, bate A, B e C, e o C derruba, na Praia, de dia.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --filme [Arma ...]      armas.mp4 (960x540, 24 quadros por segundo, com os sons do jogo)
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --fotos [Arma ...]      três fotos grandes de cada arma: carrega, acerta, nocaute
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --pecas             as peças do efeito, uma a uma (pecas.jpg)
    --fundo=<pasta> guarda as fotos do mapa (as câmeras são sempre as mesmas) para a próxima vez
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --instantes=0.8,C+0.05,K+0.4 <Arma>    esses segundos (A, B, C = a pancada; K = o nocaute)

É ESTUDO, e cada imagem diz isso: o boneco é de blocos (no jogo é o avatar de quem joga) e a luz é a da prévia. O movimento é o do Blender
(Golpes.py > WeaponClips), as peças são as do Blender (GolpesPecas.py), e quem diz a hora, o lugar e o tamanho de cada uma é o HitShow do jogo.
A câmera fica parada em cada tomada: o mapa é uma foto só, por trás, e cada quadro desenha os atores e a sombra deles (render.mjs --atores).
"""
import json
import math
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402
import armas  # noqa: E402  as contas de câmera, a fita e as letras
import roubo  # noqa: E402

HERE, ROOT, mul, place, part = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place, abertura.part
at, plus, lerp, unit, cross, axes, project = armas.at, armas.plus, armas.lerp, armas.unit, armas.cross, armas.axes, armas.project
ORDER = ["Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola"]
COOL = dict(Soco=0.5, Chinelo=0.7, TacoMadeira=0.8, PeDeCabra=0.8, Estilingue=0.9, TacoAluminio=1.0, Pistola=0.4)  # o Cooldown de cada uma no Config
FAR = dict(Soco=2.7, Chinelo=5.6, TacoMadeira=3.9, PeDeCabra=4.1, Estilingue=5.8, TacoAluminio=4.4, Pistola=6.6)
KNOCK = dict(Soco="DORMIU!", Chinelo="CHINELADA!", TacoMadeira="HOME RUN!", PeDeCabra="FISGOU!", Estilingue="PIU-PIU!", TacoAluminio="PREGADO!", Pistola="TORROU!")
SPOT, YAW, FLOOR = (287.0, 71.0), 90, 0.0  # a areia aberta, com o mar atrás; ele olha para a direita da tela
TINT = (255, 246, 235)  # Config.Zones[2].Light.Tint
FPS, MARGIN = 24, 14  # quadros por segundo; a sobra em volta para o tranco da câmera
CAP = (0x16204A, 0x0E1430, 0xFFC83D)
NOTICE = "Estudo. Ainda não está no jogo."
# a tomada aberta (o golpe C e o nocaute) de cada arma, no quadro de quem bate: o meio dela (z, y), a que distância e a lente
WIDE = dict(Soco=(-1.9, 0.35, 11.6, 40), Chinelo=(-5.1, 0.35, 12.2, 41), TacoMadeira=(-4.6, 2.1, 15.2, 42), PeDeCabra=(-2.9, 1.7, 13.4, 43), Estilingue=(-3.9, 0.4, 12.2, 42),
            TacoAluminio=(-2.8, 0.7, 12.0, 43), Pistola=(-3.8, 0.4, 12.0, 41))


class Cena:
    def __init__(self, weapon, info):
        self.weapon, self.info = weapon, info
        self.kit, self.moves = info["kits"][weapon], info["moves"]
        kit, moves = self.kit, self.moves
        self.draw = 0.12
        t = self.draw + moves[kit["Draw"]]["Length"] + 0.16
        self.strikes = []
        for i, name in enumerate(kit["Strikes"]):
            m = moves[name]
            fly = {"Chinelo": 0.1, "Estilingue": 0.04}.get(weapon, 0)
            self.strikes.append(dict(name=name, start=t, hit=m["Hit"], fly=fly, land=t + m["Hit"] + fly, pause=kit["Pause"], length=m["Length"], special=i == 2))
            t += COOL[weapon] + (0.05 if i == 0 else 0.0)
        self.ko = self.strikes[2]["land"]
        self.cut = self.strikes[2]["start"] - 0.06  # daqui em diante, a tomada aberta
        self.long = moves[kit["KO"]]["Length"]
        self.end = self.ko + kit["Pause"] + self.long - (0.1 if weapon == "TacoAluminio" else 0.2)

    def clock(self, s, t):
        e, stop = t - s["start"], s["hit"] + s["fly"]
        return e if e <= stop else max(stop, e - s["pause"])

    def me(self, t):
        kit = self.kit
        base = armas.rest(t)
        plays = [dict(move=kit["Draw"], start=self.draw)]
        if kit.get("Hold"):
            plays.insert(0, dict(move=kit["Hold"], start=self.draw))
        if kit.get("Guard"):
            plays.insert(1, dict(move=kit["Guard"], start=self.strikes[0]["start"]))
        for s in self.strikes:
            if t >= s["start"]:
                plays.append(dict(move=s["name"], start=s["start"], at=self.clock(s, t), legs=True))
        return dict(now=t, base=base, plays=plays)

    def him(self, t):
        e = t - self.ko
        if e >= 0:
            return dict(base=armas.rest(self.ko, 2), move=self.kit["KO"], t=max(0, e - self.kit["Pause"]))
        plays = []
        for s in self.strikes[:2]:
            k = t - s["land"]
            if k >= 0:
                plays.append(dict(move=self.kit["Hurt"], start=s["land"], at=max(0, k - s["pause"]), legs=True))
        return dict(now=t, base=armas.rest(t, 2), plays=plays)


def poses(cena, times, folder):
    """Tudo que os quadros precisam das contas do jogo, numa ida só."""
    asks, fx, spots = [], [], []
    for t in times:
        asks += [cena.me(t), cena.him(t)]
        row = {}
        for s in cena.strikes:
            c = cena.clock(s, t)
            if 0 <= t - s["start"] and c <= s["hit"] + 0.8:
                row["swing"], row["strike"] = len(fx), s
                fx.append(dict(swing=[s["name"], c, True, False]))
                row["stretch"] = len(fx)
                fx.append(dict(stretch=[s["name"], c]))
            e = t - s["land"]
            if 0 <= e < 0.5:
                row["hit"] = len(fx)
                fx.append(dict(hit=[cena.weapon, s["special"], e, -abertura.HIP - 0.3, False]))
                row["struck"] = (s, e)
                row["cap"] = len(fx)
                fx.append(dict(cap=[e, 0.5, 1.2]))
        e = t - cena.ko
        if e >= 0:
            k = max(0, e - cena.kit["Pause"])
            row["knock"] = len(fx)
            fx.append(dict(knock=[cena.weapon, k, False]))
            row["look"] = len(fx)
            fx.append(dict(look=[cena.weapon, e]))
            row["cap"] = len(fx)
            fx.append(dict(cap=[k, cena.long - 0.42, 3.4]))
        spots.append(row)
    fx += [dict(word=[False, FAR[cena.weapon] - 0.7]), dict(word=[True, FAR[cena.weapon] - 0.7])]
    launch = [s["start"] + s["hit"] for s in cena.strikes]
    lands = [s["land"] for s in cena.strikes]
    data = abertura.lune("armas", dict(asks=asks + [cena.me(t) for t in launch] + [cena.him(t) for t in lands], fx=fx), folder)
    n = len(times) * 2
    data["words"] = data["fx"][-2:]
    return dict(words=data["words"], me=data["frames"][0:n:2], him=data["frames"][1:n:2], launch=data["frames"][n:n + 3], lands=data["frames"][n + 3:], fx=data["fx"], rows=spots, bones=data["bones"])


def tinted(row, rgb, k):
    """A peça puxada para uma cor (o clarão, o chamuscado)."""
    c = row[16]
    mix = [int(((c >> s) & 255) * (1 - k) + v * k) for s, v in zip((16, 8, 0), rgb)]
    out = list(row)
    out[16] = (mix[0] << 16) + (mix[1] << 8) + mix[2]
    return out


class Set:
    """A arma no lugar: monta os quadros."""

    def __init__(self, cena, sizes, folder, spot=SPOT, view=None):
        self.cena, self.sizes, self.folder = cena, sizes, folder
        self.home = place(spot[0], FLOOR + abertura.HIP + 0.09, spot[1], 0, YAW)
        self.foe = mul(self.home, place(0, 0, -FAR[cena.weapon], 0, 180))
        self.view = view

    def cam(self, shot):
        far = FAR[self.cena.weapon]
        if self.view:
            pos, look, lens = self.view
        else:
            z, y, away, lens = (-far * 0.47, 0.05, 10.2, 40) if shot == 0 else WIDE[self.cena.weapon]
            pos, look = (away, y + 1.1, z - 1.7), (0, y, z)
        return [*at(self.home, *pos), *at(self.home, *look), lens, 0]

    def pieces(self, base, items, cam, heads=None):
        """As peças do HitShow viram modelos (ou formas simples) no mundo."""
        f, right, up = axes(cam)
        models, rows = [], []
        for p in items:
            where = base
            if p.get("on"):
                where = heads[p["on"]]
            cf = mul(where, p["at"])
            if p.get("face"):  # de frente para a câmera, com o giro dela
                a = p["at"]
                roll = math.atan2(a[6], a[3])
                c, s = math.cos(roll), math.sin(roll)
                x = [right[i] * c + up[i] * s for i in range(3)]
                y = [up[i] * c - right[i] * s for i in range(3)]
                z = [-k for k in f]
                spot = plus(cf[:3], f, -0.9)
                cf = [*spot, x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]
            if p["name"] in ("Ball", "Block"):
                color = "%02X%02X%02X" % tuple(int(k) for k in p["color"])
                rows.append(part(0 if p["name"] == "Ball" else 1, cf, p["size"], color, alpha=p["alpha"], cast=0))
            else:
                moves = {}
                if p.get("flap") is not None:  # a asa sobe e desce
                    moves["Asa"] = [0, 0, 0, 1, 0, 0, 0, p["flap"], 0, 0, 0, 1]
                models.append(dict(name=p["name"], at=cf, scale=p["size"], alpha=1 - p["alpha"], flat=True, moves=moves))
        return models, rows

    def frame(self, data, i, t):
        cena, weapon, kit = self.cena, self.cena.weapon, self.cena.kit
        shot = 0 if t < cena.cut else 1
        cam = self.cam(shot)
        f, right, up = axes(cam)
        me, him, row = data["me"][i], data["him"][i], data["rows"][i]
        fx = data["fx"]
        rows, _ = abertura.body(dict(who="Robber", bare=False), self.home, me["parts"], self.sizes)
        # quem apanha: treme parado enquanto o golpe segura
        foe = self.foe
        struck = row.get("struck")
        shiver = 0
        if struck and struck[1] < kit["Pause"] + 0.02:
            shiver = 0.07 if int(struck[1] * 60) % 2 else -0.07
            foe = mul(foe, place(shiver, 0, shiver * 0.6))
        cop, _ = abertura.body(dict(who="Cop", bare=False), foe, him["parts"], self.sizes)
        head = mul(foe, him["parts"]["Head"])
        look = fx[row["look"]] if "look" in row else dict(Flash=0, Dark=0, Bones=False)
        flash = look["Flash"] if "look" in row else (max(0, 1 - struck[1] / 0.09) if struck and struck[1] < 0.07 else 0)
        # o boné sai voando e volta
        cap, body = [], []
        for r in cop:
            on_head = abertura.mul(inverse(head), r[1:13])
            (cap if r[16] in CAP and on_head[1] > 0.35 and abs(on_head[0]) < 0.6 and abs(on_head[2]) < 0.9 else body).append((r, on_head))
        k = fx[row["cap"]] if "cap" in row else [1, 0, 0]
        if k[0] < 1 and (k[1] > 0 or k[0] > 0):
            s = struck[0] if struck and "look" not in row else cena.strikes[2]
            j = cena.strikes.index(s)
            was = mul(self.foe, data["lands"][j]["parts"]["Head"])
            spot = plus(lerp(was[:3], head[:3], k[0]), [0, k[1], 0])
            fly = mul([*spot, *head[3:]] if k[0] > 0.9 else [*spot, *self.foe[3:]], place(0, 0, 0, math.degrees(k[2]), 0, math.degrees(k[2]) * 0.5))
            cop = [r for r, _ in body] + [[r[0], *mul(fly, on), *r[13:]] for r, on in cap]
        if look["Bones"]:
            cop = [tinted(r, (34, 26, 48), 0.94) for r, _ in body if True]
            for name, size, spot, form, color in data["bones"]:
                full = self.sizes[name]
                kk = 1.12 if "Arm" in name or "Leg" in name else 1
                cf = mul(mul(foe, him["parts"][name]), place(*[spot[a] * full[a] for a in range(3)]))
                cop.append(part(0 if form == "Ball" else 5, cf, [size[0] * full[0], size[1] * full[1] * kk, size[2] * full[2]], "%02X%02X%02X" % tuple(color), radius=None if form == "Ball" else 0.05))
        elif look["Dark"] > 0:
            cop = [tinted(r, (40, 32, 44), look["Dark"]) for r in cop]
        if flash > 0:
            cop = [tinted(r, (255, 252, 240), 0.85 * flash) for r in cop]
        parts, models, tris, words, lights = rows + cop, [], armas.Tris(), [], []
        tool = mul(self.home, me["tool"])
        # a arma na mão, esticando no meio do golpe
        away = False
        s = row.get("strike")
        if weapon == "Chinelo":
            for q in cena.strikes:
                e = t - q["start"] - q["hit"]
                if e < 0:
                    continue
                start = at(mul(self.home, data["launch"][cena.strikes.index(q)]["tool"]), *armas.MUZZLE[weapon])
                goal = plus(self.foe[:3], unit(plus(self.home[:3], self.foe[:3], -1)), 0.7)
                goal[1] += 1.1 if q["special"] else 0.4
                if e < q["fly"]:
                    u = e / q["fly"]
                    spot, spin = plus(lerp(start, goal, u), [0, math.sin(u * math.pi) * 0.3, 0]), e * 34
                elif e < q["fly"] + q["pause"] + 0.26:
                    u = max(0, e - q["fly"] - q["pause"]) / 0.26
                    hand = at(mul(self.home, me["parts"]["RightHand"]), 0, 0, 0)
                    spot, spin = plus(lerp(goal, hand, u), [0, math.sin(u * math.pi) * 1.9, 0]), 3.4 + u * 14
                else:
                    continue
                away = True
                models.append(dict(name="Chinelo", at=mul([*spot, *self.home[3:]], place(0, 0, 0, 0, math.degrees(-spin), 14)), scale=1.15, moves={}))
                if e < q["fly"]:
                    self.comet(tris, start, spot, cam, kit, 0.8)
        if weapon != "Soco" and not away and t >= cena.draw + (cena.moves[kit["Draw"]].get("Show") or 0):
            long = fx[row["stretch"]] if "stretch" in row else 1
            scale = [1, long, 1] if kit["Axis"] == "Y" else [1, 1, long]
            moves = {}
            if weapon == "Estilingue":
                on = me["pull"] > 0.5
                moves = {n: [0, -500, 0] if on else [0, 0, 0] for n in ("Band", "Pouch", "Stone")}
                if on:
                    palm = at(mul(self.home, me["parts"]["LeftHand"]), 0, -0.05, -0.2)
                    for tip in kit["Fork"]:
                        armas.ribbon(tris, at(tool, *tip), palm, 0.17, 0.12, cam[:3], kit["Band"])
                    parts.append(part(0, [*palm, 1, 0, 0, 0, 1, 0, 0, 0, 1], (0.36, 0.36, 0.36), "9A9CA8"))
            models.append(dict(name=weapon, at=tool, scale=scale, moves=moves))
        for q, launch in zip(cena.strikes, data["launch"]):
            e = t - q["start"] - q["hit"]
            goal = plus(self.foe[:3], unit(plus(self.home[:3], self.foe[:3], -1)), 0.7)
            goal[1] += 0.9
            start = at(mul(self.home, launch["tool"]), *armas.MUZZLE.get(weapon, (0, 0, 0)))
            if weapon == "Estilingue" and 0 <= e < q["fly"] + 0.05:
                spot = lerp(start, goal, min(1, e / q["fly"]))
                self.comet(tris, lerp(start, goal, max(0, (e - 0.05) / q["fly"])), spot, cam, kit, 0.5)
                parts.append(part(0, [*spot, 1, 0, 0, 0, 1, 0, 0, 0, 1], (0.42, 0.42, 0.42), "9A9CA8"))
            if weapon == "Pistola" and 0 <= e < 0.13:
                u = 1 - e / 0.13
                for wide, color in ((0.62, (40, 28, 56)), (0.42, kit["Ray"]), (0.16, (255, 255, 255))):
                    armas.ribbon(tris, start, goal, wide * u * 0.7, wide * u, cam[:3], color)
                if e < 0.06:
                    lights.append([*start, 0x2EE6D6, 9, 2.5])
        # as peças
        anchors = dict(Muzzle=[*at(tool, *armas.MUZZLE.get(weapon, (0, 0, 0))), 1, 0, 0, 0, 1, 0, 0, 0, 1], Head=head, Halo=[*head[:3], 1, 0, 0, 0, 1, 0, 0, 0, 1])
        for key, base in (("swing", self.home), ("knock", self.foe)):
            if key in row:
                m, r = self.pieces(base, fx[row[key]], cam, anchors)
                models += m
                parts += r
        if "hit" in row:
            s, e = struck
            spot = plus(self.foe[:3], unit(plus(self.home[:3], self.foe[:3], -1)), 0.75)
            spot[1] += 1.15 if weapon in ("Estilingue", "Chinelo") and s["special"] else 0.55
            m, r = self.pieces([*spot, *self.home[3:]], fx[row["hit"]], cam, anchors)
            models += m
            parts += r
        for q in cena.strikes:  # a palavra: uma por vez, do lado de fora, para onde o golpe foi
            e = t - q["land"]
            big = q["special"]
            life = 0.62 if big else 0.34
            if 0 <= e < life:
                u = min(1, e / 0.1) - 1
                shut = max(0, (e - life + 0.09) / 0.09)
                grow = (0.4 + 0.6 * (1 + 2.7 * u ** 3 + 1.7 * u * u)) * (1 - shut * shut)
                off = data["words"][1 if big else 0]
                spot = at(self.home, 0, 0.55 + off[1], 0.7 - FAR[weapon] + off[2])
                words.append((KNOCK[weapon] if big else armas.WORDS[weapon], spot, grow * (0.8 if big else 0.58), -6))
        while len(lights) < 1:
            lights.append([0, -100, 0, 0, 1, 0])
        kick = (0, 0)
        for q in cena.strikes:
            e = t - q["land"]
            if 0 <= e < 0.2:
                k = (11 if q["special"] else 6) * (1 - e / 0.2) ** 2
                kick = (k * (1 if e < 0.05 else math.cos(e * 60)), k * 0.35 * math.sin(e * 90))
        return dict(cam=cam, parts=parts, models=models, puffs=[], lights=lights, tris=dict(v=tris.v, c=tris.c)), dict(shot=shot, words=words, kick=kick, light=flash)

    def comet(self, tris, tail, head, cam, kit, wide):
        """O rastro do que voa: a cauda fina, a cabeça gorda, com contorno."""
        a, b = kit["Trail"]["Color"]
        for k, color in ((1.35, (40, 28, 56)), (1, a), (0.45, b)):
            armas.ribbon(tris, tail, head, 0.02, wide * k, cam[:3], color)


def inverse(cf):
    r = cf[3:]
    t = [r[0], r[3], r[6], r[1], r[4], r[7], r[2], r[5], r[8]]
    p = cf[:3]
    return [-(t[i * 3] * p[0] + t[i * 3 + 1] * p[1] + t[i * 3 + 2] * p[2]) for i in range(3)] + t


def shoot(world, frames, out, size, actors):
    """Os quadros no navegador. actors = só os bonecos e a sombra, com o fundo transparente."""
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        cena, filme = os.path.join(tmp, "cena.json"), os.path.join(tmp, "filme.json")
        with open(cena, "w", encoding="utf-8") as f:
            json.dump(world, f)
        with open(filme, "w", encoding="utf-8") as f:
            json.dump(dict(luz=dict(pos=[SPOT[0], 6, SPOT[1] - 24], target=[SPOT[0], 2, SPOT[1]], zone=2), chao=FLOOR + 0.02, frames=frames), f)
        with roubo.turn(3):
            run = subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), cena, out, "--tamanho=%dx%d" % size, "--filme=" + filme, *(["--atores"] if actors else [])],
                                 cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(run.stdout.strip()[-400:])
    return [os.path.join(out, "q%04d.png" % i) for i in range(len(frames))]


def backdrops(ground, plates, names, folder, size, tmp):
    """As fotos do mapa atrás de cada tomada. Com --fundo=<pasta> elas ficam guardadas: só as que faltam são tiradas."""
    os.makedirs(folder, exist_ok=True)
    files = [os.path.join(folder, "%s_%d_%dx%d.png" % (w, k, *size)) for w, k in names]
    lost = [i for i, path in enumerate(files) if not os.path.exists(path)]
    if lost:
        for i, path in zip(lost, shoot(ground, [plates[i] for i in lost], os.path.join(tmp, "fundo"), size, False)):
            Image.open(path).convert("RGB").save(files[i])
    return [Image.open(path).convert("RGB") for path in files]


def compose(plate, path, frame, info, size, weapon, word):
    """A foto do mapa, os atores por cima, o tranco da câmera, a palavra e os letreiros."""
    im = plate.copy()
    top = Image.open(path).convert("RGBA")
    r, g, b, a = top.split()
    tone = Image.merge("RGB", [c.point([int(v * k / 255) for v in range(256)]) for c, k in zip((r, g, b), TINT)])
    im.paste(tone, (0, 0), a)
    w, h = size
    full = im.size
    draw_words(im, frame["cam"], info["words"], word, full)
    dx, dy = info["kick"]
    dx, dy = max(-MARGIN, min(MARGIN, dx)), max(-MARGIN, min(MARGIN, dy))
    left, topy = (full[0] - w) // 2 - int(round(dx)), (full[1] - h) // 2 + int(round(dy))
    return im.crop((left, topy, left + w, topy + h))


def draw_words(im, cam, words, color, size):
    for text, spot, grow, tilt in words:
        x, y, k = project(cam, spot, *size)
        px = 1.35 * k * grow
        if px < 7:
            continue
        font = ImageFont.truetype(armas.FONT, int(px))
        edge = max(3, int(px * 0.11))
        box = font.getbbox(text, stroke_width=edge)
        layer = Image.new("RGBA", (box[2] - box[0] + 24, box[3] - box[1] + 24))
        d = ImageDraw.Draw(layer)
        d.text((12 - box[0] + edge * 0.5, 12 - box[1] + edge * 0.7), text, font=font, fill=(40, 28, 56, 255), stroke_width=edge, stroke_fill=(40, 28, 56, 255))
        d.text((12 - box[0], 12 - box[1]), text, font=font, fill=tuple(color) + (255,), stroke_width=edge, stroke_fill=(40, 28, 56, 255))
        layer = layer.rotate(-tilt, expand=True, resample=Image.BICUBIC)
        x = min(max(x, layer.width / 2 + MARGIN + 4), size[0] - layer.width / 2 - MARGIN - 4)
        y = max(y, layer.height / 2 + MARGIN + 4)
        im.paste(layer, (int(x - layer.width / 2), int(y - layer.height / 2)), layer)


def label(im, weapon, color, notice=True):
    d = ImageDraw.Draw(im)
    big = ImageFont.truetype(armas.FONT, im.height // 14)
    d.text((im.height // 26, im.height - im.height // 26 - im.height // 14), armas.TITLES[weapon], font=big, fill=tuple(color), stroke_width=max(3, im.height // 130), stroke_fill=(40, 28, 56))
    if notice:
        small = ImageFont.truetype(armas.FONT, im.height // 30)
        d.text((im.height // 26, im.height // 30), NOTICE, font=small, fill=(255, 255, 255), stroke_width=max(2, im.height // 260), stroke_fill=(40, 28, 56))


def beats_of(cena, start):
    """Os sons do jogo, cada um na hora dele."""
    kit, weapon, out = cena.kit, cena.weapon, []
    air = kit.get("Air")
    for s in cena.strikes:
        out.append(("Hit_" + weapon, start + s["land"], 1.15 if s["special"] else 0.9, 0.94 if s["special"] else 1))
        if air:
            out.append(("Throw", start + s["start"] + s["hit"] - 0.07, air[0], air[1]))
        elif weapon == "Chinelo":
            out.append(("Throw", start + s["start"] + s["hit"], 1, 1))
        elif weapon in ("Estilingue", "Pistola"):
            out.append(("Tracer", start + s["start"] + s["hit"], 0.8, 1.35 if weapon == "Estilingue" else 1))
    thump = dict(Soco=[1.04], Chinelo=[0.66, 0.86], TacoMadeira=[0.66, 1.08], PeDeCabra=[0.54, 1.36], Estilingue=[1.62], TacoAluminio=[0.13, 1.76], Pistola=[1.38]).get(weapon, [])
    for i, e in enumerate(thump):
        out.append(("Slip", start + cena.ko + kit["Pause"] + e - 0.04, 0.55 - 0.15 * i, 0.8))
    out.append(("Dizzy", start + cena.ko + kit["Pause"] + (thump[0] if thump else 1) + 0.25, 0.45, 1))
    return out


def sound(kind):
    name = roubo.FILES.get(kind, "golpes/" + dict(Hit_Estilingue="estilingue", Hit_Pistola="pistola").get(kind, "soco"))
    return os.path.join(roubo.SONS, name + ".ogg")


def movie(folder, count, beats, target):
    inputs, graph = [], []
    for i, (kind, t, volume, speed) in enumerate(beats):
        inputs += ["-i", sound(kind)]
        graph.append("[%d:a]aresample=44100,asetrate=%d,aresample=44100,volume=%.2f,adelay=%d:all=1[s%d]" % (i + 1, int(44100 * speed), volume * 0.8, max(0, int(t * 1000)), i))
    graph.append("%samix=inputs=%d:normalize=0,alimiter=limit=0.9,apad[a]" % ("".join("[s%d]" % i for i in range(len(beats))), len(beats)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(folder, "f%05d.png"), *inputs, "-filter_complex", ";".join(graph), "-map", "0:v", "-map", "[a]",
                    "-t", "%.3f" % (count / FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", target], check=True)


def second(cena, text):
    """"0.8", "C+0.05", "K+0.4": um segundo do filme."""
    marks = dict(A=cena.strikes[0]["land"], B=cena.strikes[1]["land"], C=cena.ko, K=cena.ko + cena.kit["Pause"])
    if text[0] in marks:
        return marks[text[0]] + (float(text[1:]) if len(text) > 1 else 0)
    return float(text)


# as três fotos grandes: o instante e a câmera de cada uma
SHEET = dict(Soco=("C-0.08", "C+0.02", "K+0.42"), Chinelo=("C-0.2", "C+0.02", "K+0.92"), TacoMadeira=("C-0.1", "C+0.02", "K+0.36"), PeDeCabra=("C-0.1", "C+0.02", "K+0.68"),
             Estilingue=("C-0.07", "C+0.02", "K+0.95"), TacoAluminio=("C-0.1", "C+0.02", "K+0.32"), Pistola=("C-0.03", "C+0.02", "K+0.2"))


PIECES = ["LuaSoco", "LuaChinelo", "LuaTaco", "LuaPeDeCabra", "LuaAluminio", "EstrelaPancada", "AnelChao", "PoeiraRedonda", "RaioChoque", "PassarinhoTonto", "SolaCarimbo"]


def pieces(empty, out):
    """As peças do efeito uma a uma: de cima e de lado."""
    frames = []
    for i, name in enumerate(PIECES):
        flat = name in ("EstrelaPancada", "RaioChoque", "SolaCarimbo")
        size = 7 if name == "LuaTaco" else 5.5 if name.startswith("Lua") else 3.2
        for tilt in ((0, 40) if flat else (55, 8)):
            cam = [0, 0, 0, 0, 0, 0, 30, 0]
            back = place(SPOT[0], 6, SPOT[1], -tilt, 180) if not flat else place(SPOT[0], 6, SPOT[1], 0, 180 + tilt)
            cam[:3] = at(back, 0, 0, size * 2.2)
            cam[3:6] = back[:3]
            frames.append(dict(cam=cam, parts=[], models=[dict(name=name, at=place(SPOT[0], 6, SPOT[1]), scale=1, alpha=1, flat=True, moves={})], puffs=[], lights=[[0, -100, 0, 0, 1, 0]]))
    with tempfile.TemporaryDirectory() as tmp:
        names = shoot(empty, frames, tmp, (300, 260), True)
        sheet = Image.new("RGB", (300 * 6, 280 * 4), (120, 190, 226))
        draw = ImageDraw.Draw(sheet)
        for i, name in enumerate(names):
            im = Image.open(name).convert("RGBA")
            x, y = (i // 2 % 6) * 300, (i // 2 // 6) * 560 + (i % 2) * 280
            sheet.paste(im, (x, y), im)
            draw.text((x + 8, y + 4), PIECES[i // 2], font=ImageFont.truetype(armas.FONT, 18), fill=(40, 28, 56))
        sheet.save(os.path.join(out, "pecas.jpg"), quality=90)


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, weapons = args[0], os.path.abspath(args[1]), args[2:] or ORDER
    os.makedirs(out, exist_ok=True)
    size = tuple(map(int, opts.get("tamanho", "960x540").split("x")))
    full = (size[0] + 2 * MARGIN, size[1] + 2 * MARGIN)
    with open(source, encoding="utf-8") as f:
        world = json.load(f)
    world["robbery"] = None
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    empty = roubo.near(world, SPOT[0], SPOT[1], 1)
    empty["parts"] = empty["parts"][:1]
    ground = roubo.near(world, SPOT[0], SPOT[1], 150)
    ground["terrain"], ground["life"] = world["terrain"], world.get("life")
    ground["parts"] = [p for p in world["parts"] if abs(p[1] - SPOT[0]) < 170 + max(p[13:16]) / 2 and abs(p[3] - SPOT[1]) < 170 + max(p[13:16]) / 2]
    if "pecas" in opts:
        pieces(empty, out)
        return
    with tempfile.TemporaryDirectory() as tmp:
        info = abertura.lune("armas", dict(asks=[]), tmp)
        frames, notes, plates = [], [], []
        for weapon in weapons:
            cena = Cena(weapon, info)
            stage = Set(cena, sizes, tmp)
            if "filme" in opts:
                times = [i / FPS for i in range(int(cena.end * FPS))]
            elif "instantes" in opts:
                times = [second(cena, v) for v in opts["instantes"].split(",")]
            else:
                times = [second(cena, v) for v in SHEET[weapon]]
            data = poses(cena, times, tmp)
            first = len(plates)
            plates += [dict(cam=stage.cam(k), parts=[], models=[], puffs=[], lights=[[0, -100, 0, 0, 1, 0]]) for k in (0, 1)]
            for i, t in enumerate(times):
                frame, note = stage.frame(data, i, t)
                note.update(weapon=weapon, plate=first + note["shot"], t=t)
                frames.append(frame)
                notes.append(note)
            notes[-1]["cena"] = (cena, len(times))
        backs = backdrops(ground, plates, [(w, k) for w in weapons for k in (0, 1)], opts.get("fundo") or os.path.join(tmp, "fundos"), full, tmp)
        names = shoot(empty, frames, os.path.join(tmp, "q"), full, True)
        folder = os.path.join(tmp, "f")
        os.makedirs(folder)
        beats, start = [], 0
        for i, (path, frame, note) in enumerate(zip(names, frames, notes)):
            color = info["kits"][note["weapon"]]["Word"]
            im = compose(backs[note["plate"]], path, frame, note, size, note["weapon"], color)
            if "filme" in opts:
                label(im, note["weapon"], color)
                im.save(os.path.join(folder, "f%05d.png" % i))
                if "cena" in note:
                    cena, count = note["cena"]
                    beats += beats_of(cena, start / FPS)
                    start += count
            else:
                k = i - max([0] + [j + 1 for j in range(i) if "cena" in notes[j]])
                im.save(os.path.join(out, "%s_%d.png" % (note["weapon"], k)))
        if "filme" in opts:
            movie(folder, len(names), beats, os.path.join(out, opts.get("nome", "armas.mp4")))
        print(out, len(names), "quadros")


if __name__ == "__main__":
    main(sys.argv[1:])
