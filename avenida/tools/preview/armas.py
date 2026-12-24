#!/usr/bin/env python3
"""
Fotos e filme de estudo das animações das armas (Shared/WeaponMoves, Shared/WeaponKits): o boneco, a arma do Blender, o rastro, o adesivo do acerto
e quem apanha, no mapa da prévia.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/armas.py mapa.json <pasta> --fotos [Arma ...]                 cinco quadros de cada arma: saca, segura, anda, prepara, acerta
    python3 avenida/tools/preview/armas.py mapa.json <pasta> --filme [Arma ...] [--fps=30]      um .mp4 de cada arma, na velocidade do jogo, com os sons dele
    python3 avenida/tools/preview/armas.py mapa.json <pasta> --instantes=0.3,0.5 <Arma>         esses segundos do filme ("golpes": cinco de cada golpe), para olhar de perto
    opções: --tamanho=LxA, --lugar=x,z (onde ele fica; olha para +X), --cam=x,y,z:x,y,z:lente (no quadro do boneco)

É ESTUDO: o boneco é de blocos (no jogo é o avatar de quem joga), a luz é a da prévia e a palavra do acerto é desenhada por cima. As contas são as
do jogo: armas.luau lê o WeaponMoves e mistura as camadas como o BodyAnim; o rastro, o voo e o adesivo seguem o WeaponFX. A prova é no Roblox.
"""
import json
import math
import os
import random
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco é o mesmo da cena de abertura
import roubo  # noqa: E402  near, turn e a pasta dos sons

HERE, ROOT, mul, place, part = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place, abertura.part
ORDER = ["Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola"]
WORDS = dict(Soco="POU!", Chinelo="PLAFT!", TacoMadeira="TÓC!", PeDeCabra="CRÁC!", Estilingue="NA MOSCA!", TacoAluminio="TÓIM!", Pistola="BZZT!")
FAR = dict(Soco=3.3, Chinelo=7.5, TacoMadeira=4.5, PeDeCabra=4.7, Estilingue=7.5, TacoAluminio=4.8, Pistola=7.5)  # de um corpo ao outro
MUZZLE = dict(Chinelo=(0, 0, -0.9), Estilingue=(0, 1.4, 0), Pistola=(0, 0.78, -2.3))
TITLES = dict(Soco="SOCO", Chinelo="CHINELO", TacoMadeira="TACO DE MADEIRA", PeDeCabra="PÉ DE CABRA", Estilingue="ESTILINGUE", TacoAluminio="TACO DE ALUMÍNIO", Pistola="PISTOLA DE BRINQUEDO")
# o segundo de cada gesto que a foto mostra: sacando, segurando e quanto do golpe na hora de preparar
DRAWN = dict(Soco=0.12, Chinelo=0.11, TacoMadeira=0.24, PeDeCabra=0.22, Estilingue=0.26, TacoAluminio=0.14, Pistola=0.2)
HELD = dict(Chinelo=0.62, TacoMadeira=0.75, PeDeCabra=0.55, Estilingue=0.4, TacoAluminio=0.8, Pistola=0.65)
WALK, STEP = 0.75, 7.5  # no filme ele anda até o alvo: segundos e studs
SHOT = {"Chinelo": 60, "Estilingue": 190}  # studs/s (Config.FX.Throw.Speed e o PEBBLE do WeaponFX)
SPOT = (352, -13.5)  # a calçada da zona 2
FACE, CLOSE = 2, 0.09  # os do WeaponFX
FONT = next((p for p in (os.environ.get("LUCKIEST", ""), abertura.FONT) if p and os.path.exists(p)), abertura.FONT)


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


class Tris:
    """Triângulos de uma cor por vértice, desenhados na ordem em que entram."""
    def __init__(self):
        self.v, self.c = [], []

    def add(self, points, colors):
        for p, (rgb, a) in zip(points, colors):
            self.v += [round(k, 4) for k in p]
            self.c += [round(lin(k), 4) for k in rgb] + [round(max(0, min(1, a)), 3)]

    def quad(self, a, b, c, d, ca, cb, cc, cd):
        self.add([a, b, c], [ca, cb, cc])
        self.add([a, c, d], [ca, cc, cd])

    def fan(self, points, rgb, a=1):
        for i in range(1, len(points) - 1):
            self.add([points[0], points[i], points[i + 1]], [(rgb, a)] * 3)


def at(cf, x, y, z):
    return mul(cf, place(x, y, z))[:3]


def plus(a, b, k=1):
    return [a[i] + b[i] * k for i in range(3)]


def lerp(a, b, u):
    return [a[i] + (b[i] - a[i]) * u for i in range(3)]


def dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))


def unit(v):
    n = math.sqrt(sum(k * k for k in v)) or 1
    return [k / n for k in v]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


# ------------------------------------------------------------------ o roteiro de uma arma

class Take:
    """A linha do tempo: sacar, segurar, os dois golpes e o fim. Os segundos são os do WeaponKits, com a paradinha do acerto."""

    def __init__(self, weapon, info):
        kit, moves = info["kits"][weapon], info["moves"]
        self.weapon, self.kit, self.moves = weapon, kit, moves
        self.draw = 0.3
        self.go = self.draw + moves[kit["Draw"]]["Length"] + 0.6
        self.plays = [dict(move=kit["Draw"], start=self.draw)]
        if kit.get("Hold"):
            self.plays[:0] = [dict(move=kit["Hold"], start=self.draw, stop=self.go), dict(move=kit["Run"], start=self.go, stop=self.go + WALK), dict(move=kit["Hold"], start=self.go + WALK)]
        t = self.go + WALK + 0.3
        self.strikes = []
        gap = dict(Pistola=0.12, TacoAluminio=0.2).get(weapon, 0.14)
        for name in kit["Strikes"]:
            m = moves[name]
            fly = 0
            if weapon in SHOT:
                fly = max(0.12 if weapon == "Chinelo" else 0.04, (FAR[weapon] - 1.6) / SHOT[weapon])
            s = dict(name=name, start=t, hit=m["Hit"], fly=fly, land=t + m["Hit"] + fly, pause=kit["Pause"], length=m["Length"])
            self.strikes.append(s)
            t += m["Length"] + kit["Pause"] + gap + (0.1 if weapon == "Chinelo" else 0)
        self.end = t + 0.45
        if kit.get("Guard"):
            stop = self.strikes[-1]["start"] + self.strikes[-1]["length"] + kit["GuardTime"] * (0.35 if weapon == "Pistola" else 0.3)
            self.plays.insert(1, dict(move=kit["Guard"], start=self.strikes[0]["start"], stop=stop))
            if kit.get("After"):
                self.after = stop
                self.plays.append(dict(move=kit["After"], start=stop))
                self.end = stop + moves[kit["After"]]["Length"] + 0.3
            else:
                self.end = stop + 0.35

    def clock(self, s, t):
        """O segundo do golpe na hora t: para na pancada."""
        e, stop = t - s["start"], s["hit"] + s["fly"]
        if e <= stop:
            return e
        return max(stop, e - s["pause"])

    def went(self, t):
        """Quanto do caminho até o alvo ele já andou (0 a 1)."""
        return max(0, min(1, (t - self.go) / WALK))

    def body(self, t):
        """O corpo por baixo da arma: respirando, ou a corrida enquanto anda (no jogo é o Animate do Roblox)."""
        still = rest(t)
        w = max(0, min(1, (t - self.go) / 0.1, (self.go + WALK - t) / 0.1))
        if w <= 0:
            return still
        run = abertura.run_pose(self.went(t) * STEP * math.tau / 5.6)
        out = {}
        for n in set(still) | set(run):
            a, b = [(list(d.get(n, [])) + [0] * 6)[:6] for d in (still, run)]
            out[n] = [a[k] + (b[k] - a[k]) * w for k in range(6)]
        return out

    def ask(self, t, base):
        plays = [dict(p) for p in self.plays]
        for s in self.strikes:
            if t >= s["start"]:
                plays.append(dict(move=s["name"], start=s["start"], at=self.clock(s, t), legs=self.moves[s["name"]]["Legs"]))
        return dict(now=t, base=base, plays=plays)

    def hurt(self, t, base):
        plays = []
        for s in self.strikes:
            e = t - s["land"]
            if e >= 0:
                plays.append(dict(move=self.kit["Hurt"], start=s["land"], at=e if e <= 0.06 else max(0.06, e - s["pause"])))
        return dict(now=t, base=base, plays=plays)


def rest(t, k=0):
    b = 1.2 * math.sin(t * 2.1 + k)
    out = {n: list(v) for n, v in abertura.STAND.items()}
    out["Waist"], out["Neck"] = [b, 0, 0], [-b, 0, 0]
    return out


# ------------------------------------------------------------------ o desenho

def stadium(w, h):
    """O contorno de um Frame com UICorner 0,5: lados retos e pontas redondas."""
    r = min(w, h) / 2
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(9):
            a = math.radians(a0 + i * 11.25)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def sticker(tris, kit, size, spin, shut, t, center, right, up):
    """As formas do Mark no plano da tela, como o WeaponFX monta."""
    mark = kit["Mark"]
    k = mark["Size"] * size * (1 - shut * shut)
    if k <= 0.01:
        return

    def world(x, y, turn=spin):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        x, y = x * c - y * s, x * s + y * c
        return [center[i] + (right[i] * x - up[i] * y) * k for i in range(3)]
    for i, (form, x, y, w, h, turn, rgb) in enumerate(mark["Shapes"]):
        if mark["Show"] == "Slash":
            w *= max(0, min(1, (t - (i // 3) * 0.035) / 0.05))
            if w <= 0.01:
                continue
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        spots = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)] if form == "Box" else stadium(w, h)
        tris.fan([world(x + p * c - q * s, y + p * s + q * c) for p, q in spots], rgb)


def strip(tris, rows, look, now):
    """Uma fita do Trail: rows = [(segundo, ponta A, ponta B)], do mais novo para o mais velho."""
    def paint(age):
        u = min(1, age / look["Life"])
        a, b = look["Color"]
        return [a[i] + (b[i] - a[i]) * u for i in range(3)], 1 - (look["Alpha"] + (1 - look["Alpha"]) * u)
    rows = [r for r in rows if 0 <= now - r[0] <= look["Life"]]
    for (t0, a0, b0), (t1, a1, b1) in zip(rows, rows[1:]):
        if abs(t0 - t1) < 0.03:
            c0, c1 = paint(now - t0), paint(now - t1)
            k0, k1 = [(1 - (1 - look["Thin"]) * min(1, age / look["Life"])) / 2 for age in (now - t0, now - t1)]
            tris.quad(lerp(a0, b0, 0.5 - k0), lerp(a0, b0, 0.5 + k0), lerp(a1, b1, 0.5 + k1), lerp(a1, b1, 0.5 - k1), c0, c0, c1, c1)


def ribbon(tris, a, b, wa, wb, eye, color, alpha=(1, 1)):
    """Uma faixa de frente para a câmera (o Beam)."""
    way = unit(plus(b, a, -1))
    side = unit(cross(way, unit(plus(eye, a, -1))))
    tris.quad(plus(a, side, wa / 2), plus(a, side, -wa / 2), plus(b, side, -wb / 2), plus(b, side, wb / 2), *[(color, alpha[0])] * 2, *[(color, alpha[1])] * 2)


def axes(cam):
    f = unit([cam[3 + i] - cam[i] for i in range(3)])
    right = unit(cross(f, [0, 1, 0]))
    return f, right, cross(right, f)


def project(cam, p, w, h):
    f, right, up = axes(cam)
    d = plus(p, cam[:3], -1)
    z = sum(d[i] * f[i] for i in range(3))
    k = h / 2 / math.tan(math.radians(cam[6]) / 2) / z
    return w / 2 + sum(d[i] * right[i] for i in range(3)) * k, h / 2 - sum(d[i] * up[i] for i in range(3)) * k, k


class Scene:
    def __init__(self, weapon, base, sizes, folder, opts):
        self.weapon, self.home, self.sizes, self.folder, self.opts = weapon, base, sizes, folder, opts
        self.info = abertura.lune("armas.luau"[:-5], dict(asks=[]), folder)
        self.take = Take(weapon, self.info)
        self.kit = self.take.kit
        self.foe = mul(base, place(0, 0, -FAR[weapon], 0, 180))
        self.view = None  # "perto" (só ele, de frente), "alvo" (os dois), "lado"; None = a do filme
        self.step = 0  # de quantos studs atrás ele vem andando
        self.walking = False
        random.seed(weapon)
        self.dice = [[random.random() for _ in range(6)] for _ in range(24)]

    def lune(self, asks, shows=()):
        return abertura.lune("armas", dict(asks=asks, shows=list(shows)), self.folder)

    def where(self, t):
        """Onde ele está: só o filme anda."""
        return mul(self.home, place(0, 0, self.step * (1 - self.take.went(t))))

    def cam(self, t):
        o = self.opts.get("cam")
        if o:
            a, b, *f = o.split(":")
            return [*at(self.home, *map(float, a.split(","))), *at(self.home, *map(float, b.split(","))), float(f[0]) if f else 45, 0]
        far = FAR[self.weapon]
        near = [(5.4, 1.1, -8.6), (0.35, 0.15, 0), 43]
        side = [(max(10.6, far * 1.55), 1.5, -far * 0.5 - 1.4), (0, -0.05, -far * 0.5), 43]
        if self.weapon in MUZZLE and self.view != "lado":  # os de longe: por cima do ombro, a coisa voando para o fundo
            side = [(6.4, 2.3, 6.2), (-0.35, -0.1, -far * 0.42), 45]
        u = max(0, min(1, (t - self.take.go - 0.12) / (WALK - 0.02)))
        u = {"perto": 0, "alvo": 1}.get(self.view, u * u * (3 - 2 * u))
        back = self.step * (1 - self.take.went(t)) if self.view is None else 0
        near = [(near[0][0], near[0][1], near[0][2] + back), (near[1][0], near[1][1], near[1][2] + back), near[2]]
        pos, look = lerp(near[0], side[0], u), lerp(near[1], side[1], u)
        shake = [0, 0]
        for s in self.take.strikes:
            e = t - s["land"]
            if 0 <= e < 0.22:
                k = {"TacoAluminio": 0.16, "Pistola": 0.1}.get(self.weapon, 0.08) * (1 - e / 0.22)
                shake = [k * math.sin(e * 95), k * math.cos(e * 121)]
        look = [look[0], look[1] + shake[1], look[2] + shake[0]]
        return [*at(self.home, *pos), *at(self.home, *look), near[2] + (side[2] - near[2]) * u, 0]

    def target(self):
        return at(self.foe, 0, 0, 0)

    def prepare(self, times):
        """Tudo que os quadros precisam das contas do jogo, numa ida só."""
        t0, step = 0, 1 / 120
        life = (self.kit.get("Trail") or {}).get("Life", 0)
        fine = sorted({round(k * step, 5) for s in self.take.strikes for k in range(int((s["start"] - 0.05) / step), int((s["start"] + s["length"] + 0.3) / step))
                       if any(k * step <= t <= k * step + life + 0.05 for t in times)}) if life else []
        launch = [s["start"] + s["hit"] for s in self.take.strikes]
        self.times = times
        asks = [self.take.ask(t, self.take.body(t) if self.step else rest(t)) for t in times] + [self.take.hurt(t, rest(t, 2)) for t in times] + [self.take.ask(t, rest(t)) for t in fine + launch]
        shows = [(self.weapon, max(0, t - s["land"])) for t in times for s in self.take.strikes]
        data = self.lune(asks, shows)
        n = len(times)
        self.me, self.him = data["frames"][:n], data["frames"][n:2 * n]
        self.fine = dict(zip(fine, data["frames"][2 * n:]))
        self.launch = data["frames"][2 * n + len(fine):]
        self.shows = [data["shows"][i * 2:i * 2 + 2] for i in range(n)]

    def flight(self, k, t):
        """O chinelo ou a pedrinha do golpe k na hora t: (CFrame, indo?) ou None."""
        s = self.take.strikes[k]
        t0 = s["start"] + s["hit"]
        e = t - t0
        if e < 0:
            return None
        start = at(mul(self.home, self.launch[k]["tool"]), *MUZZLE[self.weapon])
        goal = plus(self.target(), unit(plus(self.home[:3], self.target(), -1)), 0.6)
        goal[1] += 0.3
        fly = s["fly"]
        yaw = mul([0, 0, 0, *self.home[3:]], place(0, 0, 0))
        if e < fly:
            u = e / fly
            p = plus(lerp(start, goal, u), [0, math.sin(u * math.pi) * 0.5, 0])
            return mul(mul([*p, *yaw[3:]], place(0, 0, 0, 0, math.degrees(-e * 26))), place(0, 0, 0, 0, 0, 14)), True
        if self.weapon != "Chinelo":
            return None
        u = (e - fly) / max(0.12, fly)
        if u >= 1:
            return None
        i = min(range(len(self.times)), key=lambda q: abs(self.times[q] - t))
        hand = at(mul(self.home, self.me[i]["parts"]["RightHand"]), 0, 0, 0)
        p = plus(lerp(goal, hand, u), [0, math.sin(u * math.pi) * 2.2, 0])
        return mul([*p, *yaw[3:]], place(0, 0, 0, math.degrees(-e * 20))), False

    def frame(self, i):
        t, take, kit, weapon = self.times[i], self.take, self.kit, self.weapon
        me, him = self.me[i], self.him[i]
        cam = self.cam(t)
        f, right, up = axes(cam)
        here = self.where(t)
        rows, _ = abertura.body(dict(who="Robber", bare=False), here, me["parts"], self.sizes)
        cop, _ = abertura.body(dict(who="Cop", bare=False), self.foe, him["parts"], self.sizes)
        parts, models, puffs, lights, tris = rows + (cop if self.view != "perto" else []), [], [], [], Tris()
        tool = mul(here, me["tool"])
        words = []
        away = False
        # o que voa
        if weapon in SHOT:
            for k, s in enumerate(take.strikes):
                now = self.flight(k, t)
                if now and weapon == "Chinelo":
                    away = True
                    models.append(dict(name="Chinelo", at=now[0], scale=1, moves={}))
                elif now:
                    parts.append(part(0, now[0], (0.36, 0.36, 0.36), "9A9CA8"))
                look = kit["Trail"]
                line = []
                for q in range(int(look["Life"] * 240) + 1):
                    age = q / 240
                    was = self.flight(k, t - age)
                    if was and (was[1] or weapon == "Chinelo"):
                        lo, hi = look["Strips"][0]
                        if weapon == "Chinelo":
                            line.append((t - age, at(was[0], lo, 0, 0), at(was[0], hi, 0, 0)))
                        else:
                            line.append((t - age, plus(was[0][:3], up, lo), plus(was[0][:3], up, hi)))
                strip(tris, line, look, t)
        # a arma na mão
        if weapon != "Soco" and not away and t >= take.draw + (take.moves[kit["Draw"]].get("Show") or 0):
            hidden = [0, -500, 0]
            moves = {}
            if weapon == "Estilingue":
                on = me["pull"] > 0.5
                moves = {n: hidden if on else [0, 0, 0] for n in ("Band", "Pouch", "Stone")}
                if on:
                    palm = at(mul(here, me["parts"]["LeftHand"]), 0, -0.05, -0.2)
                    for tip in kit["Fork"]:
                        ribbon(tris, at(tool, *tip), palm, 0.17, 0.12, cam[:3], kit["Band"])
                    parts.append(part(0, [*palm, 1, 0, 0, 0, 1, 0, 0, 0, 1], (0.36, 0.36, 0.36), "9A9CA8"))
            models.append(dict(name=weapon, at=tool, scale=1, moves=moves))
        # o rastro da arma
        look = kit.get("Trail")
        if look and weapon not in SHOT:
            for s in take.strikes:
                m = take.moves[s["name"]]
                lo, hi = m["Trail"] if m.get("Trail") else (s["hit"] - 0.07, s["hit"] + 0.07)
                for a, b in look["Strips"]:
                    line = []
                    for q in sorted(self.fine, reverse=True):
                        c = take.clock(s, q)
                        if q <= t and s["start"] + lo <= q and lo <= c <= hi and not (s["land"] < q <= s["land"] + s["pause"]):
                            pose = self.fine[q]
                            if weapon == "Soco":
                                hand = mul(self.home, pose["parts"]["LeftHand" if m.get("Lead") == "L" else "RightHand"])
                                line.append((q, at(hand, a * 1.6, -0.1, 0), at(hand, b * 1.6, -0.1, 0)))
                            else:
                                blade = mul(self.home, pose["tool"])
                                line.append((q, at(blade, 0, a, 0), at(blade, 0, b, 0)))
                    strip(tris, line, look, t)
        foot = self.home[1] - abertura.HIP
        for k, s in enumerate(take.strikes):
            shot = t - s["start"] - s["hit"]
            e = t - s["land"]
            goal = plus(self.target(), unit(plus(self.home[:3], self.target(), -1)), 0.7)
            if kit["Axis"] == "Y" and weapon != "Estilingue":
                goal[1] += 0.5
            if weapon == "Pistola" and 0 <= shot < 0.14:
                a = at(mul(self.home, self.launch[k]["tool"]), *MUZZLE[weapon])
                u = shot / 0.14
                for width, color in ((0.42, kit["Ray"]), (0.16, [255, 255, 255])):
                    ribbon(tris, a, goal, width * (1 - u) * 0.7, width * (1 - u), cam[:3], color)
                if shot < 0.06:
                    lights.append([*a, 0x2EE6D6, 9, 2.5])
            if kit.get("Wave") and 0 <= shot < 0.32:
                u = shot / 0.32
                sweep = s["name"].endswith("A")
                middle = [self.home[0], foot + 0.06, self.home[2]] if sweep else [*at(self.home, 0.2, 0, -4.4)[:1], foot + 0.06, at(self.home, 0.2, 0, -4.4)[2]]
                r = (7.5 if sweep else 5) * (0.12 + 0.82 * (1 - (1 - u) ** 2))
                fat = (22 * (1 - u) + 2) / 24
                for q in range(48):
                    a0, a1 = q * math.pi / 24, (q + 1) * math.pi / 24
                    spots = [[middle[0] + math.cos(a) * d, middle[1], middle[2] + math.sin(a) * d] for a, d in ((a0, r), (a0, r + fat), (a1, r + fat), (a1, r))]
                    tris.quad(*spots, *[(kit["Wave"], 1 - u * u)] * 4)
                if not sweep:
                    for d in self.dice[:9]:
                        a = d[0] * math.tau
                        go = 9 * (0.4 + d[1] * 0.6) * (1 - math.exp(-4 * shot)) / 4
                        puffs.append(dict(at=[middle[0] + math.cos(a) * go, middle[1] + 0.3 + d[2] * 0.8 * u, middle[2] + math.sin(a) * go], size=1 + 2.4 * u, color="E8DECE", alpha=0.5 * (1 - u), glow=0))
            life = kit["Mark"]["Life"]
            if 0 <= e < life + CLOSE:
                size, spin = self.shows[i][k]
                shut = max(0, min(1, (e - life) / CLOSE))
                turn = (6, -8)[k] + ({"Chinelo": 72, "PeDeCabra": -66}.get(weapon, 0) if k else 0)
                eye = unit(plus(cam[:3], goal, -1))
                center = plus(goal, eye, FACE)
                sticker(tris, kit, size, spin + turn, shut, e, center, right, up)
                u = min(1, e / 0.1) - 1
                grow = (0.4 + 0.6 * (1 + 2.7 * u ** 3 + 1.7 * u * u)) * (1 - shut * shut)
                tilt = math.sin(e * 70) * 7 if weapon in ("TacoAluminio", "Pistola") else -5 + (-u) * -14
                words.append((plus(plus(center, up, kit["Mark"]["Size"] * 0.5 + 0.45), eye, 0.3), grow, tilt))
            if 0 <= e < 0.6 and kit.get("Bits"):
                n, size, colors = kit["Bits"]
                for q, d in enumerate(self.dice[:n]):
                    a = d[0] * math.tau
                    p = plus(goal, [math.cos(a) * 11 * e, (12 + d[1] * 10) * e - 98 * e * e, math.sin(a) * 11 * e])
                    if p[1] > foot:
                        parts.append(part(1, mul(place(*p), place(0, 0, 0, e * 520 + d[2] * 90, e * 290, e * 690)), (size[0], size[1] * (0.7 + d[3] * 0.6), size[2]), "%02X%02X%02X" % tuple(colors[(q + 1) % len(colors)])))
            if 0 <= e < 0.35 and kit.get("Sparks"):
                for d in self.dice[:9]:
                    a = d[0] * math.tau
                    v = plus(plus([0, 13, 0], unit(plus(goal, self.home[:3], -1)), 13), [math.cos(a) * 9, d[1] * 8, math.sin(a) * 9])
                    p = plus(goal, [v[0] * e, v[1] * e - 20 * e * e, v[2] * e])
                    puffs.append(dict(at=p, size=0.45 * (1 - e / 0.35), color="FFD678", alpha=1, glow=1))
        if kit.get("Drag") and (self.walking or self.step and 0.08 < take.went(t) < 0.98):  # a faísca da ponta arrastada
            tip = at(tool, 0, kit["Tip"], 0)
            for q, d in enumerate(self.dice[:8]):
                e = (t * 3 + d[0]) % 1 * 0.3
                p = [tip[0] + (d[1] - 0.5) * 3 * e, foot + 0.12 + (5 * d[2] + 2) * e - 14 * e * e, tip[2] + (d[3] - 0.5) * 3 * e]
                puffs.append(dict(at=p, size=0.34 * (1 - e / 0.3), color="FFD678", alpha=1, glow=1))
        after = getattr(take, "after", None)
        if after and 0 <= t - after - 0.46 < 0.7:
            e = t - after - 0.46
            for d in self.dice[:5]:
                p = plus(at(tool, *MUZZLE[weapon]), [(d[0] - 0.5) * 0.5 * e * 2, (2.4 + d[1]) * e, (d[2] - 0.5) * 0.5 * e * 2])
                puffs.append(dict(at=p, size=0.2 + 0.7 * e, color="ECF4FA", alpha=0.6 * (1 - e / 0.7), glow=0))
        while len(lights) < 1:
            lights.append([0, -100, 0, 0, 1, 0])
        return dict(cam=cam, parts=parts, models=models, puffs=puffs, lights=lights, tris=dict(v=tris.v, c=tris.c)), words


def letters(path, frame, words, weapon, kit, w, h):
    """A palavra do acerto por cima da foto, no tamanho do BillboardGui dela (3,6 x 1,25 studs)."""
    if not words:
        return
    im = Image.open(path).convert("RGB")
    for spot, grow, tilt in words:
        x, y, k = project(frame["cam"], spot, w, h)
        text = WORDS[weapon]
        size = 1.25 * k * 0.92
        font = ImageFont.truetype(FONT, 100)
        wide = font.getlength(text)
        size = min(size, 3.6 * k / wide * 100) * grow
        if size < 6:
            continue
        font = ImageFont.truetype(FONT, max(6, int(size)))
        box = font.getbbox(text, stroke_width=max(2, int(size * 0.09)))
        layer = Image.new("RGBA", (box[2] - box[0] + 20, box[3] - box[1] + 20))
        ImageDraw.Draw(layer).text((10 - box[0], 10 - box[1]), text, font=font, fill=tuple(kit["Word"]) + (255,), stroke_width=max(2, int(size * 0.09)), stroke_fill=(24, 18, 40, 255))
        layer = layer.rotate(-tilt, expand=True, resample=Image.BICUBIC)
        im.paste(layer, (int(x - layer.width / 2), int(y - layer.height / 2)), layer)
    im.save(path)


def render(base, spot, frames, out, size, procs=1):
    with tempfile.TemporaryDirectory() as tmp:
        cena, filme = os.path.join(tmp, "cena.json"), os.path.join(tmp, "filme.json")
        with open(cena, "w", encoding="utf-8") as f:
            json.dump(base, f)
        zone = max(1, min(8, int(spot[0] // 200) + 1))
        with open(filme, "w", encoding="utf-8") as f:
            json.dump(dict(luz=dict(pos=[spot[0] + 10, 6, spot[1] + 30], target=[spot[0] + 3, 2, spot[1]], zone=zone), frames=frames), f)
        with roubo.turn():
            runs = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), cena, out, "--tamanho=%dx%d" % size, "--filme=%s:%d/%d" % (filme, i, procs)],
                                     cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(procs)]
            for r in runs:
                text = r.communicate()[0]
                if r.returncode or "erro" in text.lower():
                    print(text[-1500:])
    return [os.path.join(out, "q%04d.png" % i) for i in range(len(frames))]


def hold(scene, i):
    """O quadro i fica com a pose de segurar parado (a mão limpa não tem: mostra a guarda)."""
    kit = scene.kit
    scene.me[i] = scene.lune([dict(base=rest(0), move=kit.get("Hold") or kit["Guard"], t=HELD.get(scene.weapon, 0.2))])["frames"][0]


def walk(scene, phase):
    """Andando com a arma na mão: a corrida de estudo nas pernas e a pose do Run por cima."""
    run = scene.kit.get("Run") or scene.kit["Guard"]
    length = scene.take.moves[run]["Length"]
    base = abertura.run_pose(phase)
    data = scene.lune([dict(base=base, move=run, t=(phase / math.tau * length) % length), dict(base=rest(0, 2))])
    scene.me, scene.him = [data["frames"][0]], [data["frames"][1]]


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, weapons = args[0], os.path.abspath(args[1]), args[2:] or ORDER
    os.makedirs(out, exist_ok=True)
    w, h = map(int, opts.get("tamanho", "760x760" if "filme" not in opts else "900x720").split("x"))
    spot = tuple(float(v) for v in opts["lugar"].split(",")) if "lugar" in opts else SPOT
    with open(source, encoding="utf-8") as f:
        world = json.load(f)
    world["robbery"] = None
    reach = float(opts.get("volta", 75))
    world["parts"] = [p for p in world["parts"] if abs(p[1] - spot[0]) < reach + min(60, max(p[13:16]) / 2) and abs(p[3] - spot[1]) < reach + min(60, max(p[13:16]) / 2)]
    world = roubo.near(world, spot[0], spot[1], reach)
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    floor = float(opts.get("chao", 0.2))
    fps = float(opts.get("fps", 30))
    with tempfile.TemporaryDirectory() as tmp:
        batch = []
        for weapon in weapons:
            home = place(spot[0], floor + abertura.HIP, spot[1], 0, -90)
            scene = Scene(weapon, home, sizes, tmp, opts)
            take = scene.take
            scene.step = STEP if "filme" in opts or "instantes" in opts else 0
            if "filme" in opts:
                scene.prepare([i / fps for i in range(int(take.end * fps))])
                batch.append((weapon, scene, [scene.frame(i) for i in range(len(scene.times))]))
                continue
            if "instantes" in opts:
                ticks = [float(v) for v in opts["instantes"].split(",")] if opts["instantes"] != "golpes" else [
                    v for s in take.strikes for v in (s["start"] + s["hit"] * 0.5, s["land"] + 0.02, s["land"] + s["pause"] + 0.07, s["land"] + s["pause"] + 0.17, s["land"] + s["pause"] + 0.32)]
                scene.prepare(ticks)
                batch.append((weapon, scene, [scene.frame(i) for i in range(len(scene.times))]))
                continue
            a, b = take.strikes
            pick = float(opts.get("golpe", 0)) and b or a
            late = dict(TacoMadeira=0.12, PeDeCabra=0.09, Pistola=0.03).get(weapon, 0.055)
            scene.prepare([take.draw + float(opts.get("saca", DRAWN[weapon])), take.go - 0.1, pick["start"] + pick["hit"] * 0.55, pick["land"] + float(opts.get("acerta", late))])
            hold(scene, 1)
            list4 = []
            for i, view in enumerate(("perto", "perto", "perto" if weapon in ("Estilingue", "Pistola") else "alvo", "alvo")):
                scene.view = view
                list4.append(scene.frame(i))
            walk(scene, math.pi / 2)
            scene.times, scene.view, scene.walking = [take.go - 0.1], "perto", True
            scene.shows = [scene.shows[1]]
            moving = scene.frame(0)
            batch.append((weapon, scene, [list4[0], list4[1], moving, list4[2], list4[3]]))
        frames = [f for _, _, rows in batch for f, _ in rows]
        shots = os.path.join(tmp, "q")
        names = render(world, spot, frames, shots, (w, h), int(opts.get("partes", 1)))
        n = 0
        for weapon, scene, rows in batch:
            mine = names[n:n + len(rows)]
            n += len(rows)
            for path, (frame, words) in zip(mine, rows):
                letters(path, frame, words, weapon, scene.kit, w, h)
            if "filme" in opts:
                film(mine, scene, os.path.join(out, weapon + ".mp4"), fps, tmp)
            else:
                for i, path in enumerate(mine):
                    Image.open(path).convert("RGB").save(os.path.join(out, "%s_%d.png" % (weapon, i)))
        print(out, len(frames), "quadros")


def label(im, title, color):
    """O nome da arma embaixo e o aviso de estudo no canto."""
    d = ImageDraw.Draw(im)
    big, small = ImageFont.truetype(FONT, im.height // 13), ImageFont.truetype(FONT, im.height // 28)
    d.text(((im.width - d.textlength(title, font=big)) / 2, im.height * 0.885), title, font=big, fill=color, stroke_width=max(3, im.height // 130), stroke_fill=(24, 18, 40))
    d.text((im.width - d.textlength("ESTUDO", font=small) - 14, 12), "ESTUDO", font=small, fill=(255, 255, 255), stroke_width=3, stroke_fill=(24, 18, 40))


def film(names, scene, target, fps, tmp):
    """O .mp4 da arma, com os sons do jogo na hora de cada um."""
    take, weapon = scene.take, scene.weapon
    folder = os.path.join(tmp, "f_" + weapon)
    os.makedirs(folder, exist_ok=True)
    for i, path in enumerate(names):
        im = Image.open(path).convert("RGB")
        label(im, TITLES[weapon], tuple(scene.kit["Word"]))
        im.save(os.path.join(folder, "q%04d.png" % i))
        os.remove(path)
    beats = []
    air = scene.kit.get("Air")
    for s in take.strikes:
        beats.append(("Hit_" + weapon, s["land"], 1, 1))
        if air:
            beats.append(("Throw", s["start"] + s["hit"] - 0.07, air[0], air[1]))
        elif weapon == "Chinelo":
            beats.append(("Throw", s["start"] + s["hit"], 1, 1))
        else:
            beats.append(("Tracer", s["start"] + s["hit"], 0.8, 1.35 if weapon == "Estilingue" else 1))
    inputs, graph = [], []
    for i, (kind, t, volume, speed) in enumerate(beats):
        inputs += ["-i", os.path.join(roubo.SONS, roubo.FILES.get(kind, "golpes/" + dict(Hit_Estilingue="estilingue", Hit_Pistola="pistola").get(kind, "soco")) + ".ogg")]
        graph.append("[%d:a]aresample=44100,asetrate=%d,aresample=44100,volume=%.2f,adelay=%d:all=1[s%d]" % (i + 1, int(44100 * speed), volume * 0.8, int(t * 1000), i))
    mix = "".join("[s%d]" % i for i in range(len(beats)))
    graph.append("%samix=inputs=%d:normalize=0,apad[a]" % (mix, len(beats)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(folder, "q%04d.png"), *inputs, "-filter_complex", ";".join(graph), "-map", "0:v", "-map", "[a]",
                    "-t", "%.3f" % (len(names) / fps), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", target], check=True)
    print(target)


if __name__ == "__main__":
    main(sys.argv[1:])
