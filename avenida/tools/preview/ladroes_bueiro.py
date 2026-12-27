#!/usr/bin/env python3
"""
A chegada dos ladrões rivais no mapa de estudo, com os sons do jogo: cada um sai do bueiro da avenida do seu jeito (Shared/RivalClips: o corpo, a tampa e os
instantes dos sons), corre para a praça, e a casa dele cai do céu no terreno vago (BaseUp.Guest). Também a volta para o bueiro.

    python3 avenida/tools/preview/export.py <lugar.rbxlx> mapa.json
    python3 avenida/tools/preview/ladroes_bueiro.py mapa.json <saida.mp4> [--cenas=MaoLeve,Fumaca,Pantufa,casa,volta] [--fps=20] [--tamanho=960x540] [--partes=2]
    python3 avenida/tools/preview/ladroes_bueiro.py mapa.json <pasta> --fotos=MaoLeve:0.75,casa:0.3 [--tamanho=1600x900]     só estes instantes (cena:segundo)

É ESTUDO: a luz, a fumaça e a poeira são as da prévia. A prova é no Roblox.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import abertura  # noqa: E402
import cenas  # noqa: E402
import guardas  # noqa: E402
import ladroes  # noqa: E402
import ladroes_rua as rua  # noqa: E402
from roubo import turn  # noqa: E402

mul, place, part = abertura.mul, abertura.place, abertura.part
STEP = 2.3  # Config.Rivals.Way.Hole: ele cai em pé a tantos studs do meio do bueiro, para o lado da praça
RUN = 22.0
PLOT = "Plot2"  # a base do mapa de estudo com a casa e o muro do Mão Leve (Config.Rivals.People: House 2, Fence 1)
KEEP = ("Casa", "Cerca", "Portao", "Porta", "Trava")  # o que a casa dele tem; no palco, em vez da esteira, o canto dele
SOUNDS = dict(RivalTampa="rivais/tampa", RivalRolha="rivais/rolha", RivalUi="rivais/ui", RivalFumaca="rivais/fumaca", RivalPassos="rivais/passos", SewerIn="golpes/bueiro",
              Hit_Guard="golpes/seguranca", Boing="boing")
LAUGH = dict(MaoLeve="rivais/ri1", Fumaca="rivais/ri2", Pantufa="rivais/ri3")
# a câmera de cada cena, por segundo: do bueiro (x para a avenida, z para o lado), para onde, a lente. Abre e sobe nos pulos altos: a cabeça nunca sai do quadro
CAMS = dict(
    MaoLeve=[(0, (-9.4, 4.1, 9.0, -0.5, 2.5, 0, 33)), (1.9, (-9.6, 4.2, 9.2, -0.7, 2.9, 0, 36)), (2.35, (-10.4, 4.3, 10.2, -1.0, 4.7, 0, 46)),
             (2.65, (-10.4, 4.3, 10.2, -1.2, 4.7, 0, 46)), (3.1, (-9.9, 4.3, 9.6, -1.3, 3.4, 0, 40))],
    Fumaca=[(0, (-9.6, 4.4, 9.0, -0.5, 3.6, 0, 40)), (3.0, (-9.4, 4.2, 9.0, -1.2, 3.7, 0, 39))],
    Pantufa=[(0, (-8.4, 7.4, 8.6, -0.4, 2.0, 0, 34)), (3.0, (-9.4, 5.6, 9.4, -1.3, 3.0, 0, 39))],
    volta=[(0, (-10.0, 4.8, 9.8, -1.2, 3.3, 0, 40)), (0.42, (-10.4, 4.8, 10.2, -1.0, 4.7, 0, 47)), (0.66, (-10.4, 4.8, 10.2, -0.8, 4.7, 0, 47)),
           (1.05, (-9.6, 4.8, 9.4, -0.5, 2.6, 0, 37)), (1.4, (-9.2, 4.8, 9.0, -0.4, 2.0, 0, 33))],
)
CAST = dict(MaoLeve=("MaoLeve", "Rise", 3.75), Fumaca=("Fumaca", "Rise", 3.75), Pantufa=("Pantufa", "Rise", 3.75), volta=("Pantufa", "Dive", 1.8))
HOUSE = 2.6
FALLS = 0.45  # a casa começa a cair tantos segundos depois do corte; ele chega correndo e comemora


def lerp(a, b, u):
    u = min(1.0, max(0.0, u))
    u = u * u * (3 - 2 * u)
    return [x + (y - x) * u for x, y in zip(a, b)]


def hexa(c):
    return "%02X%02X%02X" % tuple(int(v) for v in c)


def inverse(cf):
    r = [cf[3], cf[6], cf[9], cf[4], cf[7], cf[10], cf[5], cf[8], cf[11]]
    return [*(-sum(r[i * 3 + k] * cf[k] for k in range(3)) for i in range(3)), *r]


class Thief:
    """A cena de um ladrão no bueiro: o que pedir ao Lune e os quadros dela."""

    def __init__(self, name, times, lid):
        self.name, self.times, self.lid = name, times, lid
        self.who, self.kind, self.long = CAST[name]
        self.length = dict(Rise=3.0, Dive=1.4)[self.kind]
        self.hole = lid["pos"]
        self.yaw = 90 if self.kind == "Rise" else -90  # de costas para o bueiro, virado para a praça (-X); na volta, de frente para ele

    def asks(self):
        body, lids = [], []
        for t in self.times:
            away = max(0.0, t - self.length)
            if self.kind == "Rise" and away > 0:
                body.append(dict(person=ladroes.IDS.index(self.who) + 1, clip=ladroes.clip_name(None, self.who, "Jog"), t=jog(self.who, away * RUN)))
            else:
                body.append(dict(person=ladroes.IDS.index(self.who) + 1, clip=ladroes.clip_name(None, self.who, self.kind), t=min(t, self.length)))
            lids.append([self.who, self.kind, min(1.0, t / self.length)])
        return body, lids

    def cues(self, data):
        """Os sons, no volume e na afinação da ficha do jogo: [(segundo, arquivo, volume, velocidade)]."""
        out = []
        for u, what in data["beats"][self.who][self.kind]:
            t = u * self.length
            if what == "laugh":
                out.append((t, LAUGH[self.who], 0.8, 1))
            elif what == "smoke":
                out.append((t, "rivais/fumaca", 0.7, 1))
            else:
                name, volume, pitch, *_ = data["sounds"][what]
                out.append((t, SOUNDS[name], volume, pitch))
        if self.kind == "Rise":
            out.append((self.length + 0.05, "rivais/passos", 0.7, 1))
        return out

    def frames(self, data, poses, lids, studio, folder, index):
        hx, hy, hz = self.hole
        foot = (hx - STEP, hy, hz)
        body = place(0, 0, 0, 0, self.yaw)
        rest = place(0, 0, 0, 0, self.lid["yaw"])
        dust = cenas.Puffs(7 + index)
        clouds = [u * self.length for u, what in data["beats"][self.who][self.kind] if what == "smoke"]
        for u, what in data["beats"][self.who][self.kind]:
            row = data["sounds"].get(what)
            if row and row[4] > 0:
                at = foot if row[3] == "foot" else self.hole
                kind = data["show"]["Dust"]
                dust.add(u * self.length, [at[0], at[1] + 0.2, at[2]], dict(kind, Count=math.ceil(kind["Count"] * row[4])))
        out, asked = [], []
        for i, t in enumerate(self.times):
            away = max(0.0, t - self.length) if self.kind == "Rise" else 0.0
            key = "%s%d_%d" % (self.name, index, i)
            face = "dor" if self.who == "Pantufa" and self.kind == "Rise" and 0.3 < t / self.length < 0.7 else ""
            studio.bake(os.path.join(folder, key + ".fbx"), data, ladroes.IDS.index(self.who), poses[i], carry=("Empty",), face=face)
            models = [dict(name=key, at=place(foot[0] - RUN * away, foot[1], foot[2], 0, self.yaw), scale=1, moves={})]
            x, y, z, rx, ry, rz = lids[i]
            # a tampa anda no quadro do corpo dele; o modelo fica no lugar dele, com o giro do mapa
            here = mul(mul(body, mul(place(x, y, z), mul(place(0, 0, 0, rx), mul(place(0, 0, 0, 0, ry), place(0, 0, 0, 0, 0, rz))))), inverse(body))
            move = mul(mul(inverse(rest), here), rest)
            models.append(dict(name="RuaBueiro", at=[hx, hy, hz, *rest[3:]], scale=1, moves={k: move for k in ("Tampa", "Relevo", "Moeda")}))
            parts = []
            if abs(x) + abs(y) + abs(z) > data["show"]["Sewer"]["Moved"]:
                for wide, high, color in data["show"]["Sewer"]["Pit"]:
                    parts.append(part(2, place(hx, hy + high - 0.03, hz, 0, 0, 90), (0.06, wide, wide), hexa(color), alpha=0, cast=0))
            out.append(dict(parts=parts, models=models, puffs=dust.at(t), lights=[]))
            asked.append([[t - s, data["show"]["Sewer"]["Cloud"]["Seconds"]] for s in clouds if 0 <= t - s < data["show"]["Sewer"]["Cloud"]["Seconds"]])
        return out, asked

    def smoke(self, data, frame, balls):
        """A nuvem roxa (o handlers.Smoke do FX): bolas grandes."""
        radius, colors = data["show"]["Sewer"]["Cloud"]["Radius"], data["show"]["Cloud"]["Colors"]
        x, y, z = self.hole
        for bx, by, bz, wide, layer, alpha in balls:
            if alpha < 0.99:
                d = max(0.1, wide * radius)
                frame["parts"].append(part(0, place(x + bx * radius, y + by * radius, z + bz * radius), (d, d, d), hexa(colors[int(layer) - 1]), alpha=alpha))

    def cam(self, t):
        keys = CAMS[self.name]
        k = next((i for i in range(1, len(keys)) if t < keys[i][0]), len(keys) - 1)
        x, y, z, tx, ty, tz, fov = lerp(keys[k - 1][1], keys[k][1], (t - keys[k - 1][0]) / (keys[k][0] - keys[k - 1][0]))
        hx, hy, hz = self.hole
        follow = max(0.0, t - self.length) * RUN * 0.3 if self.kind == "Rise" else 0
        return [hx + x, hy + y, hz + z, hx + tx - follow, hy + ty, hz + tz, fov, 0]


def jog(who, away):
    """O instante do clipe Jog para o pé acompanhar `away` studs de chão."""
    step, duty, tall = dict(MaoLeve=(1.9, 0.3, 1.2), Fumaca=(1.7, 0.3, 0.76), Pantufa=(1.5, 0.32, 0.97))[who]
    return away * duty / (step * tall)


class House:
    """A casa do ladrão caindo no terreno vago: todas as peças da base, juntas (as do mapa de estudo são só modelos)."""

    def __init__(self, data, times):
        self.times, self.name, self.long = times, "casa", HOUSE
        self.plot = cenas.plot_of(data, PLOT)
        built = [s for s in data["swaps"] if s["model"].startswith(PLOT + "/Built")]
        data["swaps"] = [s for s in data["swaps"] if s not in built]
        self.pieces = [dict(name=s["name"], at=place(*s["pos"], 0, s["yaw"]), scale=s.get("scale") or 1) for s in built if s["name"].startswith(KEEP)]
        self.pieces.append(dict(name="CantoMaoLeve", at=mul(self.plot, place(17, 0.7, 56, 0, 80.72)), scale=1))

    def walk(self, t):
        """Ele vindo da avenida, no frame da base: onde está e se já parou."""
        far = min(RUN * t, 15.0)
        return (-3.5, 0.0, 62.0 - far), t * RUN >= 15.0, far

    def asks(self):
        out = []
        for t in self.times:
            _, there, far = self.walk(t)
            late = t - 15.0 / RUN
            out.append(dict(person=1, clip=ladroes.clip_name(None, "MaoLeve", "Laugh" if there else "Jog"), t=late if there else jog("MaoLeve", far)))
        return out, []

    def frames(self, data, falls, poses, studio, folder):
        base = self.plot
        dust = cenas.Puffs(3)
        land = FALLS + data["fall"]
        kind = data["guest"]["Dust"]
        for k in range(data["guest"]["Puffs"] + 3):
            a = 2 * math.pi * k / (data["guest"]["Puffs"] + 3)
            side = (math.cos(a), math.sin(a))
            edge = min(33 / max(0.01, abs(side[0])), 33 / max(0.01, abs(side[1])))
            at = mul(base, place(side[0] * edge * 0.94, 0.4, side[1] * edge * 0.94))
            out = mul(base, place(side[0] * edge * 2, edge * 0.35, side[1] * edge * 2))
            dust.add(land, at[:3], kind, forward=[(b - c) / edge for b, c in zip(out[:3], at[:3])])
        rows = []
        for i, (t, f) in enumerate(zip(self.times, falls)):
            grow = [f["wide"], f["tall"], f["wide"]]
            studio.bake(os.path.join(folder, "chega%d.fbx" % i), data, 0, poses[i], carry=("Empty",), face="")

            def moved(cf):
                rel = mul(inverse(base), cf)
                return mul(base, [rel[0] * grow[0], rel[1] * grow[1] + f["lift"], rel[2] * grow[2], *rel[3:]])
            (x, y, z), there, _ = self.walk(t)
            models = [dict(name="chega%d" % i, at=mul(base, place(x, y, z, 0, 150 if there else 0)), scale=1, moves={})]
            for s in self.pieces:
                k = s["scale"] if isinstance(s["scale"], list) else [s["scale"]] * 3
                models.append(dict(name=s["name"], at=moved(s["at"]), scale=[k[0] * f["wide"], k[1] * f["tall"], k[2] * f["wide"]], moves={}))
            rows.append(dict(parts=[], models=models, puffs=dust.at(t), lights=[]))
        return rows

    def cues(self, data):
        return [(0.0, "rivais/passos", 0.7, 1), (FALLS + data["fall"], "boing", 0.5, 0.7), (FALLS + data["fall"] + 0.25, LAUGH["MaoLeve"], 0.8, 1)]

    def cam(self, t):
        late = t - FALLS - 0.42
        shake = 0.35 * math.exp(-9 * late) if late > 0 else 0
        eye = mul(self.plot, place(-15 + 0.6 * t, 6.4 + shake * math.sin(70 * t), 66 - 1.4 * t))[:3]
        look = mul(self.plot, place(1.5, 8.6, 6))[:3]
        return [*eye, *look, 50, 0]


def main(argv):
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv if a.startswith("--"))
    args = [a for a in argv if not a.startswith("--")]
    scene, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    fps = float(opts.get("fps", 20))
    with open(scene, encoding="utf-8") as f:
        data = json.load(f)
    data["pedestrians"]["zones"] = {} if isinstance(data["pedestrians"]["zones"], dict) else []
    lid = next(s for s in data["swaps"] if s["model"].endswith("AvenueDecor/RoadManhole"))
    data["swaps"].remove(lid)
    if "fotos" in opts:
        wanted = {}
        for item in opts["fotos"].split(","):
            name, t = item.split(":")
            wanted.setdefault(name, []).append(float(t))
        order = list(wanted)
    else:
        order = opts.get("cenas", "MaoLeve,Fumaca,Pantufa,casa,volta").split(",")
        wanted = {n: [k / fps for k in range(round((HOUSE if n == "casa" else CAST[n][2]) * fps))] for n in order}
    shots = [House(data, wanted[n]) if n == "casa" else Thief(n, wanted[n], lid) for n in order]
    asks, lids, falls = [], [], []
    for s in shots:
        a, b = s.asks()
        asks += a
        lids += b
        if isinstance(s, House):
            falls += [t - FALLS for t in s.times]
    known = ask(dict(asks=asks, lids=lids, falls=falls))
    with tempfile.TemporaryDirectory() as folder:
        for f in os.listdir(rua.rua.OUT):
            os.symlink(os.path.join(rua.rua.OUT, f), os.path.join(folder, f))
        studio, frames, cues, start, k, j = rua.Cena(("CantosRivais",)), [], [], 0.0, 0, 0
        for index, s in enumerate(shots):
            n = len(s.times)
            poses = known["poses"][k:k + n]
            k += n
            if isinstance(s, Thief):
                rows, clouds = s.frames(known, poses, known["lids"][j:j + n], studio, folder, index)
                j += n
                flat = [c for row in clouds for c in row]
                balls = iter(ask(dict(asks=[], clouds=flat))["clouds"] if flat else [])
                for row, want in zip(rows, clouds):
                    for _ in want:
                        s.smoke(known, row, next(balls))
            else:
                rows = s.frames(known, known["falls"], poses, studio, folder)
            for t, row in zip(s.times, rows):
                row["cam"] = s.cam(t)
                first = s.cam(0)
                row["luz"] = dict(pos=first[:3], target=first[3:6], zone=0 if s.name == "casa" else 1)
            frames += rows
            cues += [(start + t, *rest) for t, *rest in s.cues(known)]
            start += len(s.times) / fps
        plan, film, pictures = (os.path.join(folder, n) for n in ("mapa.json", "filme.json", "fotos"))
        with open(plan, "w", encoding="utf-8") as f:
            json.dump(data, f)
        with open(film, "w", encoding="utf-8") as f:
            json.dump(dict(luz=None, frames=frames), f)
        cuts = int(opts.get("partes", 1 if "fotos" in opts else 2))
        with turn():
            work = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), plan, pictures, "--tamanho=" + opts.get("tamanho", "960x540"), "--clock=14", "--filme=%s%s" % (film, ":%d/%d" % (i, cuts) if cuts > 1 else "")],
                                     env=dict(os.environ, AVENIDA_MODELS_DIR=folder)) for i in range(cuts)]
            if any([p.wait() for p in work]):
                raise SystemExit("o desenho falhou")
        if "fotos" in opts:
            os.makedirs(out, exist_ok=True)
            names = ["%s_%s" % (s.name, ("%.2f" % t).replace(".", "_")) for s in shots for t in s.times]
            for i, name in enumerate(names):
                os.replace(os.path.join(pictures, "q%04d.png" % i), os.path.join(out, name + ".png"))
            print(len(names), "fotos em", out)
        else:
            guardas.movie(pictures, len(frames), "png", cues, fps, out)


def ask(what):
    with tempfile.TemporaryDirectory() as folder:
        return abertura.lune("ladroes.luau", what, folder)


if __name__ == "__main__":
    main(sys.argv[1:])
