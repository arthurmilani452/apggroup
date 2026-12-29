#!/usr/bin/env python3
"""
O filme, as fotos e a folha "hoje e novo" dos golpes: cada arma saca, bate A, B e C num policial, e o C derruba, na Praia, de dia.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --filme [Arma ...]      armas.mp4 (24 quadros por segundo, com os sons do jogo): em cima
                                                                                      de lado, embaixo a câmera de quem joga, por trás, no mesmo instante
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --folha [Arma ...]      armas.jpg: o jogo no ar de um lado, o novo do outro
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --fotos [Arma ...]      três fotos grandes de cada arma: carrega, acerta, nocaute
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --pecas             as peças do efeito, uma a uma (pecas.jpg)
    --grau=1 a 8  o minério da arma (o modelo Arma<Id><degrau>; nas três de zoeira, sem ele, a versão de código)
    --fundo=<pasta> guarda as fotos do mapa (as câmeras são sempre as mesmas) para a próxima vez
    python3 avenida/tools/preview/golpes.py mapa.json <pasta> --instantes=0.8,C+0.05,K+0.4 <Arma>    esses segundos (A, B, C = a pancada; K = o nocaute);
                                                                                      um T no fim é por trás (C+0.05T)

É ESTUDO, e cada imagem diz isso: o boneco é de blocos (no jogo é o avatar de quem joga) e a luz é a da prévia. O movimento é o do Blender
(Golpes.py > WeaponClips), as peças são as do Blender (GolpesPecas.py), e quem diz a hora, o lugar e o tamanho de cada uma é o HitShow do jogo. O
"hoje" usa os clipes do jogo no ar (Punch, Melee, Throw e Shoot do BodyClips) e as faíscas do Config.FX.Hit. No jogo não há texto nenhum no golpe: o
nome da arma no canto e o aviso são legendas do estudo.
A câmera fica parada em cada tomada: o mapa é uma foto só, por trás, e cada quadro desenha os atores e a sombra deles (render.mjs --atores).
"""
import json
import math
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402
import roubo  # noqa: E402

HERE, ROOT, mul, place, part = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place, abertura.part
ORDER = ["Soco", "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola", "LancaRede", "EscopetaEspuma", "BazucaGrana"]
NEW = ("LancaRede", "EscopetaEspuma", "BazucaGrana")  # as três de zoeira: sem o "hoje" da folha
RESERVE = ("RedeVoando", "RedePreso", "BolaEspuma", "MacoGrana")  # as peças que têm versão de código (HitPieces) enquanto o modelo não chega
MODELS = os.path.join(ROOT, "avenida", "art", "blender", "out")
SHAPES = dict(Ball=0, Block=1, Cylinder=2)
COOL = dict(Soco=0.5, Chinelo=0.7, TacoMadeira=0.8, PeDeCabra=0.8, Estilingue=0.9, TacoAluminio=1.0, Pistola=0.4, LancaRede=1.5, EscopetaEspuma=1.2, BazucaGrana=1.45)  # (as três novas: o filme não espera o intervalo todo) o Cooldown de cada uma no Config
FAR = dict(Soco=3.5, Chinelo=5.6, TacoMadeira=5.1, PeDeCabra=5.0, Estilingue=5.8, TacoAluminio=5.3, Pistola=6.6, LancaRede=8.4, EscopetaEspuma=7.2, BazucaGrana=9.6)  # de um corpo ao outro
SPOT, YAW, FLOOR = (287.0, 71.0), 90, 0.0  # a areia aberta, com o mar atrás; ele olha para a direita da tela
TINT = (255, 246, 235)  # Config.Zones[2].Light.Tint
FPS, MARGIN = 24, 14  # quadros por segundo; a sobra em volta para o tranco da câmera
CAP = (0x16204A, 0x0E1430, 0xFFC83D)
NOTICE = "Estudo. Ainda não está no jogo."
FONT = next((p for p in (os.environ.get("LUCKIEST", ""), abertura.FONT) if p and os.path.exists(p)), abertura.FONT)
TITLES = dict(Soco="SOCO", Chinelo="CHINELO", TacoMadeira="TACO DE MADEIRA", PeDeCabra="PÉ DE CABRA", Estilingue="ESTILINGUE", TacoAluminio="TACO DE ALUMÍNIO", Pistola="PISTOLA DE BRINQUEDO",
              LancaRede="LANÇA-REDE", EscopetaEspuma="ESCOPETA DE ESPUMA", BazucaGrana="BAZUCA DE GRANA")
INKS = dict(Soco=(255, 214, 74), Chinelo=(140, 240, 120), TacoMadeira=(255, 190, 104), PeDeCabra=(255, 116, 104), Estilingue=(120, 184, 255), TacoAluminio=(214, 230, 250), Pistola=(92, 244, 228),
            LancaRede=(92, 236, 206), EscopetaEspuma=(190, 220, 255), BazucaGrana=(130, 232, 140))
MUZZLE = dict(Chinelo=(0, 0, -0.9), Estilingue=(0, 1.4, 0), Pistola=(0, 0.78, -2.3), LancaRede=(0, 0.86, -2.05), EscopetaEspuma=(0, 0.8, -2.2), BazucaGrana=(0, 1.0, -2.25))  # de onde a coisa sai, no quadro da arma
GRADE = 3  # o degrau (o minério) da arma na mão: --grau=1 a 8
GAME = (12.5, 18, 30, 70)  # a câmera de quem joga: a que distância, quanto de cima e de lado (graus) e a lente, como o Roblox deixa
# hoje, no jogo no ar (c6d94dc): o clipe de cada arma, o segundo mais forte dele, e as faíscas (cor, tamanho, quantas, velocidade) do Config.FX.Hit
TODAY = dict(Soco=("Punch", 0.2, (255, 255, 255), 0.6, 8, 14), Chinelo=("Throw", 0.25, (255, 170, 70), 0.7, 10, 14), TacoMadeira=("Melee", 0.29, (190, 140, 80), 0.9, 14, 18),
             PeDeCabra=("Melee", 0.29, (190, 200, 215), 0.9, 16, 20), Estilingue=("Shoot", 0.07, (90, 170, 255), 0.8, 12, 22), TacoAluminio=("Melee", 0.29, (235, 240, 250), 1.3, 24, 26),
             Pistola=("Shoot", 0.07, (255, 220, 90), 0.9, 18, 30))
# a tomada aberta (o golpe C e o nocaute) de cada arma, no quadro de quem bate: o meio dela (z, y), a que distância e a lente
WIDE = dict(Soco=(-2.2, 0.35, 11.6, 40), Chinelo=(-4.9, 0.0, 14.4, 41), TacoMadeira=(-5.2, 2.0, 15.4, 42), PeDeCabra=(-3.2, 1.95, 15.4, 43), Estilingue=(-4.7, 0.0, 14.2, 42),
            TacoAluminio=(-3.1, 0.7, 12.0, 43), Pistola=(-3.8, 0.4, 12.0, 41),
            LancaRede=(-5.0, 0.4, 14.5, 42), EscopetaEspuma=(-4.6, 0.3, 15.0, 44), BazucaGrana=(-5.6, 2.2, 17.5, 46))



# ------------------------------------------------------------------ contas

def at(cf, x, y, z):
    return mul(cf, place(x, y, z))[:3]


def plus(a, b, k=1):
    return [a[i] + b[i] * k for i in range(3)]


def lerp(a, b, u):
    return [a[i] + (b[i] - a[i]) * u for i in range(3)]


def blend(a, b, u):
    """O giro no meio do caminho entre dois quadros (as três colunas, acertadas de novo em ângulo reto)."""
    x, y = [[a[3 + r * 3 + c] * (1 - u) + b[3 + r * 3 + c] * u for r in range(3)] for c in (0, 1)]
    if sum(k * k for k in x) < 0.05 or sum(k * k for k in y) < 0.05:
        return b[3:12] if u > 0.5 else a[3:12]
    y = unit(y)
    x = unit([x[i] - y[i] * sum(x[k] * y[k] for k in range(3)) for i in range(3)])
    z = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]
    return [v for r in range(3) for v in (x[r], y[r], z[r])]


def unit(v):
    n = math.sqrt(sum(k * k for k in v)) or 1
    return [k / n for k in v]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def inverse(cf):
    r = cf[3:]
    t = [r[0], r[3], r[6], r[1], r[4], r[7], r[2], r[5], r[8]]
    p = cf[:3]
    return [-(t[i * 3] * p[0] + t[i * 3 + 1] * p[1] + t[i * 3 + 2] * p[2]) for i in range(3)] + t


def axes(cam):
    f = unit([cam[3 + i] - cam[i] for i in range(3)])
    right = unit(cross(f, [0, 1, 0]))
    return f, right, cross(right, f)


def rest(t, k=0):
    """De pé, respirando."""
    b = 1.2 * math.sin(t * 2.1 + k)
    out = {n: list(v) for n, v in abertura.STAND.items()}
    out["Waist"], out["Neck"] = [b, 0, 0], [-b, 0, 0]
    return out


def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


class Tris:
    """Triângulos de uma cor por vértice, desenhados na ordem em que entram."""
    def __init__(self):
        self.v, self.c = [], []

    def ribbon(self, a, b, wa, wb, eye, color):
        """Uma faixa de frente para a câmera (o Beam)."""
        side = unit(cross(unit(plus(b, a, -1)), unit(plus(eye, a, -1))))
        p = [plus(a, side, wa / 2), plus(a, side, -wa / 2), plus(b, side, -wb / 2), plus(b, side, wb / 2)]
        for spot in (p[0], p[1], p[2], p[0], p[2], p[3]):
            self.v += [round(k, 4) for k in spot]
            self.c += [round(lin(k), 4) for k in color] + [1]


# ------------------------------------------------------------------ o roteiro de uma arma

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
            fly = {"Chinelo": 0.1, "Estilingue": 0.04, "LancaRede": 0.12, "EscopetaEspuma": 0.09, "BazucaGrana": 0.16}.get(weapon, 0)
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
        base = rest(t)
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
            return dict(base=rest(self.ko, 2), move=self.kit["KO"], t=max(0, e - self.kit["Pause"]))
        plays = []
        for i, s in enumerate(self.strikes[:2]):  # preso na rede: pula no lugar
            if self.weapon == "LancaRede" and s["land"] <= t < min(s["land"] + 1.3, self.strikes[i + 1]["land"]):
                plays.append(dict(move="NetHop", start=s["land"]))
        for s in self.strikes[:2]:
            k = t - s["land"]
            if k >= 0:
                plays.append(dict(move=self.kit["Hurt"], start=s["land"], at=max(0, k - s["pause"]), legs=True))
        return dict(now=t, base=rest(t, 2), plays=plays)


def lift(weapon, strike):
    """A que altura do meio do corpo o golpe pega."""
    return 1.15 if weapon in ("Estilingue", "Chinelo") and strike["special"] else 0.55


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
                fx.append(dict(hit=[cena.weapon, s["special"], e, -abertura.HIP - 0.09 - lift(cena.weapon, s), False]))
                row["struck"] = (s, e)
                row["cap"] = len(fx)
                fx.append(dict(cap=[e, 0.5, 1.2]))
            if cena.weapon in NEW:
                gone, far = t - s["start"] - s["hit"], FAR[cena.weapon] - 2.6
                if 0 <= gone < s["fly"]:
                    row["fly"] = (len(fx), cena.strikes.index(s), far)
                    fx.append(dict(fly=[cena.weapon, gone / s["fly"], gone, far, False]))
                if e >= 0 and cena.weapon == "BazucaGrana":
                    row.setdefault("land", []).append((len(fx), s))
                    fx.append(dict(land=[cena.weapon, e, False, -3.0]))
                if e >= 0 and not s["special"] and t < cena.strikes[cena.strikes.index(s) + 1]["land"]:
                    if cena.weapon == "LancaRede" and e < 1.3:
                        row["net"] = len(fx)
                        fx.append(dict(net=[e, 1.3 - e, False]))
                    elif cena.weapon == "EscopetaEspuma":
                        row["foam"] = len(fx)
                        fx.append(dict(foam=[e, False]))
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
    launch = [s["start"] + s["hit"] for s in cena.strikes]
    lands = [s["land"] for s in cena.strikes]
    data = abertura.lune("armas", dict(asks=asks + [cena.me(t) for t in launch] + [cena.him(t) for t in lands], fx=fx), folder)
    n = len(times) * 2
    return dict(me=data["frames"][0:n:2], him=data["frames"][1:n:2], launch=data["frames"][n:n + 3], lands=data["frames"][n + 3:], fx=data["fx"], rows=spots, bones=data["bones"])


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
        elif shot == 2:  # a do Roblox: atrás e um pouco de cima, girando em volta da cabeça de quem joga
            away, pitch, side, lens = GAME
            a, b = math.radians(pitch), math.radians(side)
            look = (0, 1.5, 0)
            pos = (away * math.cos(a) * math.sin(b), 1.5 + away * math.sin(a), away * math.cos(a) * math.cos(b))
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
            if p["name"] in RESERVE and not os.path.exists(os.path.join(MODELS, p["name"] + ".fbx")):
                k = sum(p["size"]) / 3
                for form, sub, size, color, material in self.cena.info["reserve"][p["name"]]:
                    square = max(abs(v) for v in sub[3:12]) > 0.999 and sum(abs(v) for v in sub[3:12]) < 3.01
                    full = [size[n] * p["size"][n] for n in range(3)] if square else [v * k for v in size]
                    rows.append(part(SHAPES[form], mul(cf, [sub[n] * p["size"][n] for n in range(3)] + sub[3:12]), full, color, material, alpha=p["alpha"], cast=0))
            elif p["name"] in ("Ball", "Block"):
                color = "%02X%02X%02X" % tuple(int(k) for k in p["color"])
                rows.append(part(0 if p["name"] == "Ball" else 1, cf, p["size"], color, alpha=p["alpha"], cast=0))
            else:
                moves = {}
                if p.get("flap") is not None:  # a asa sobe e desce
                    moves["Asa"] = [0, 0, 0, 1, 0, 0, 0, p["flap"], 0, 0, 0, 1]
                models.append(dict(name=p["name"], at=cf, scale=p["size"], alpha=1 - p["alpha"], flat=True, moves=moves))
        return models, rows

    def frame(self, data, i, t, shot=None):
        cena, weapon, kit = self.cena, self.cena.weapon, self.cena.kit
        if shot is None:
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
            turn = blend(was, head, k[0])
            mid = [sum(on[a] for _, on in cap) / max(1, len(cap)) for a in range(3)]
            fly = mul(mul([*spot, *turn], place(*mid, math.degrees(k[2]), 0, math.degrees(math.sin(k[2]) * 0.5))), place(*[-v for v in mid]))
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
        parts, models, tris, lights = rows + cop, [], Tris(), []
        tool = mul(self.home, me["tool"])
        # a arma na mão, esticando no meio do golpe
        away = False
        s = row.get("strike")
        if weapon == "Chinelo":
            for q in cena.strikes:
                e = t - q["start"] - q["hit"]
                if e < 0:
                    continue
                start = at(mul(self.home, data["launch"][cena.strikes.index(q)]["tool"]), *MUZZLE[weapon])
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
        glove = "ArmaSoco%d" % GRADE
        if weapon == "Soco" and os.path.exists(os.path.join(MODELS, glove + ".fbx")):  # a luva do degrau, uma em cada mão (o WeaponFX põe do mesmo jeito)
            for hand in ("RightHand", "LeftHand"):
                models.append(dict(name=glove, at=mul(mul(self.home, me["parts"][hand]), place(0, -0.15, 0, -90)), scale=self.sizes[hand][0] / 0.98, moves={}))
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
                        tris.ribbon(at(tool, *tip), palm, 0.17, 0.12, cam[:3], kit["Band"])
                    parts.append(part(0, [*palm, 1, 0, 0, 0, 1, 0, 0, 0, 1], (0.36, 0.36, 0.36), "9A9CA8"))
            made = "Arma%s%d" % (weapon, GRADE)
            if os.path.exists(os.path.join(MODELS, made + ".fbx")):
                models.append(dict(name=made, at=tool, scale=scale, moves=moves))
            elif weapon in NEW:
                for form, sub, size, color, material in cena.info["arms"][weapon]:
                    parts.append(part(SHAPES[form], mul(tool, sub), size, color, material))
            else:
                models.append(dict(name=weapon, at=tool, scale=scale, moves=moves))
        for q, launch in zip(cena.strikes, data["launch"]):
            e = t - q["start"] - q["hit"]
            goal = plus(self.foe[:3], unit(plus(self.home[:3], self.foe[:3], -1)), 0.7)
            goal[1] += 0.9
            start = at(mul(self.home, launch["tool"]), *MUZZLE.get(weapon, (0, 0, 0)))
            if weapon == "Estilingue" and 0 <= e < q["fly"] + 0.05:
                spot = lerp(start, goal, min(1, e / q["fly"]))
                self.comet(tris, lerp(start, goal, max(0, (e - 0.05) / q["fly"])), spot, cam, kit, 0.5)
                parts.append(part(0, [*spot, 1, 0, 0, 0, 1, 0, 0, 0, 1], (0.42, 0.42, 0.42), "9A9CA8"))
            if weapon == "Pistola" and 0 <= e < 0.13:
                u = 1 - e / 0.13
                for wide, color in ((0.62, (40, 28, 56)), (0.42, kit["Ray"]), (0.16, (255, 255, 255))):
                    tris.ribbon(start, goal, wide * u * 0.7, wide * u, cam[:3], color)
                if e < 0.06:
                    lights.append([*start, 0x2EE6D6, 9, 1.2])
        # as peças
        anchors = dict(Muzzle=[*at(tool, *MUZZLE.get(weapon, (0, 0, 0))), 1, 0, 0, 0, 1, 0, 0, 0, 1], Head=head, Halo=[*head[:3], 1, 0, 0, 0, 1, 0, 0, 0, 1])
        anchors["Chest"] = mul(foe, him["parts"]["UpperTorso"])
        if "fly" in row:
            n, j, far = row["fly"]
            start = at(mul(self.home, data["launch"][j]["tool"]), *MUZZLE[weapon])
            m, r = self.pieces([*start, *self.home[3:]], fx[n], cam, anchors)
            models += m
            parts += r
        for n, s in row.get("land", []):
            spot = plus(self.foe[:3], unit(plus(self.home[:3], self.foe[:3], -1)), 0.75)
            m, r = self.pieces([*spot, *self.home[3:]], fx[n], cam, anchors)
            models += m
            parts += r
        if "net" in row:
            low = [(him["parts"]["LeftLowerLeg"][n] + him["parts"]["RightLowerLeg"][n]) / 2 for n in range(3)]
            m, r = self.pieces(mul(foe, place(low[0], low[1] + 2.3, low[2])), fx[row["net"]], cam, anchors)
            models += m
            parts += r
        if "foam" in row:
            m, r = self.pieces(foe, fx[row["foam"]], cam, anchors)
            models += m
            parts += r
        for key, base in (("swing", self.home), ("knock", self.foe)):
            if key in row:
                m, r = self.pieces(base, fx[row[key]], cam, anchors)
                models += m
                parts += r
        if "hit" in row:
            s, e = struck
            spot = plus(self.foe[:3], unit(plus(self.home[:3], self.foe[:3], -1)), 0.75)
            spot[1] += lift(weapon, s)
            m, r = self.pieces([*spot, *self.home[3:]], fx[row["hit"]], cam, anchors)
            models += m
            parts += r
        while len(lights) < 1:
            lights.append([0, -100, 0, 0, 1, 0])
        kick = (0, 0)  # o tranco da câmera: de lado ele vai para onde a pancada foi; por trás, para dentro da tela (sobe)
        for q in cena.strikes:
            e = t - q["land"]
            if 0 <= e < 0.2:
                k = (11 if q["special"] else 6) * (1 - e / 0.2) ** 2
                kick = (k * (1 if e < 0.05 else math.cos(e * 60)), k * 0.35 * math.sin(e * 90))
                kick = (-0.3 * kick[0], 0.9 * kick[0]) if shot == 2 else kick
        return dict(cam=cam, parts=parts, models=models, puffs=[], lights=lights, tris=dict(v=tris.v, c=tris.c)), dict(shot=shot, kick=kick)

    def comet(self, tris, tail, head, cam, kit, wide):
        """O rastro do que voa: a cauda fina, a cabeça gorda, com contorno."""
        a, b = kit["Trail"]["Color"]
        for k, color in ((1.35, (40, 28, 56)), (1, a), (0.45, b)):
            tris.ribbon(tail, head, 0.02, wide * k, cam[:3], color)


def today(stage, folder, cam):
    """O jogo no ar, na mesma câmera: a pancada (o clipe antigo, a arma reta na mão e as faíscas; quem apanha nem se mexe) e quem caiu (de pé, tonto)."""
    weapon = stage.cena.weapon
    clip, when, color, size, count, speed = TODAY[weapon]
    held = dict(rest(0), RightShoulder=[86, 0, 0], RightElbow=[6, 0, 0]) if weapon != "Soco" else rest(0)
    data = abertura.lune("armas", dict(asks=[dict(base=rest(0), move=clip, t=when), dict(base=rest(0, 2)), dict(base=held), dict(base=rest(0), move="Dizzy", t=0.45)]), folder)["frames"]
    hue = "%02X%02X%02X" % color
    goal = plus(stage.foe[:3], unit(plus(stage.home[:3], stage.foe[:3], -1)), 0.5)
    out = []
    for k, (me, him) in enumerate((data[:2], data[2:])):
        rows = abertura.body(dict(who="Robber", bare=False), stage.home, me["parts"], stage.sizes)[0] + abertura.body(dict(who="Cop", bare=False), stage.foe, him["parts"], stage.sizes)[0]
        tris, tool = Tris(), mul(stage.home, me["tool"])
        flat = [1, 0, 0, 0, 1, 0, 0, 0, 1]
        if k == 0:
            for i in range(count):  # as faíscas, 0,08 s depois
                a, b = i * 2.399, math.asin(1 - 2 * (i + 0.5) / count)
                r = speed * 0.08
                spot = plus(goal, [math.cos(a) * math.cos(b) * r, math.sin(b) * r, math.sin(a) * math.cos(b) * r])
                rows.append(part(0, [*spot, *flat], [size * 0.42] * 3, hue, "Neon", cast=0))
            if clip == "Throw":
                rows.append(part(1, mul([*lerp(at(tool, 0, 0, -1), goal, 0.6), *stage.home[3:]], place(0, 0, 0, 0, 60)), (0.9, 0.2, 1.6), "FF823C", cast=0))
            if clip == "Shoot":
                tris.ribbon(at(tool, *MUZZLE[weapon]), goal, 0.22, 0.22, cam[:3], (90, 170, 255) if weapon == "Estilingue" else (120, 255, 140))
        else:
            head = mul(stage.foe, him["parts"]["Head"])
            f, right, up = axes(cam)
            for i in range(3):
                a = 0.5 + i * math.pi * 2 / 3
                spot = plus(plus(head[:3], right, math.cos(a) * 1.05), up, 1.75 + math.sin(a) * 0.16)
                rows.append(part(1, mul([*spot, *stage.home[3:]], place(0, 0, 0, 40 * i + 20)), (0.12, 0.5, 0.5), "FFD63D", "Neon", cast=0))
        models = []
        if weapon != "Soco" and not (weapon == "Chinelo" and k == 0):
            models.append(dict(name=weapon, at=tool, scale=1, moves={n: [0, 0, 0] for n in ("Band", "Pouch", "Stone")} if weapon == "Estilingue" else {}))
        out.append(dict(cam=cam, parts=rows, models=models, puffs=[], lights=[[0, -100, 0, 0, 1, 0]], tris=dict(v=tris.v, c=tris.c)))
    return out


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


def compose(plate, path, info, size):
    """A foto do mapa, os atores por cima e o tranco da câmera."""
    im = plate.copy()
    top = Image.open(path).convert("RGBA")
    r, g, b, a = top.split()
    tone = Image.merge("RGB", [c.point([int(v * k / 255) for v in range(256)]) for c, k in zip((r, g, b), TINT)])
    im.paste(tone, (0, 0), a)
    w, h = size
    full = im.size
    dx, dy = info["kick"]
    dx, dy = max(-MARGIN, min(MARGIN, dx)), max(-MARGIN, min(MARGIN, dy))
    left, topy = (full[0] - w) // 2 - int(round(dx)), (full[1] - h) // 2 + int(round(dy))
    return im.crop((left, topy, left + w, topy + h))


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
    thump = dict(Soco=[1.04], Chinelo=[0.66, 0.86], TacoMadeira=[0.66, 1.08], PeDeCabra=[0.54, 1.36], Estilingue=[1.62], TacoAluminio=[0.13, 1.76], Pistola=[1.38], LancaRede=[0.38, 0.88, 1.36], EscopetaEspuma=[0.34, 1.64], BazucaGrana=[0.84, 1.03]).get(weapon, [])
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
    text = text.rstrip("T")
    if text[0] in marks:
        return marks[text[0]] + (float(text[1:]) if len(text) > 1 else 0)
    return float(text)


# as três fotos grandes: o instante e a câmera de cada uma
SHEET = dict(Soco=("C-0.08", "C+0.02", "K+0.42"), Chinelo=("C-0.2", "C+0.02", "K+0.92"), TacoMadeira=("C-0.1", "C+0.02", "K+0.36"), PeDeCabra=("C-0.1", "C+0.02", "K+0.68"),
             Estilingue=("C-0.07", "C+0.02", "K+0.95"), TacoAluminio=("C-0.1", "C+0.02", "K+0.32"), Pistola=("C-0.03", "C+0.02", "K+0.2"),
             LancaRede=("A-0.05", "A+0.4", "K+0.7"), EscopetaEspuma=("A-0.05", "A+0.15", "K+0.7"), BazucaGrana=("A-0.05", "A+0.2", "K+0.5"))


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
            draw.text((x + 8, y + 4), PIECES[i // 2], font=ImageFont.truetype(FONT, 18), fill=(40, 28, 56))
        sheet.save(os.path.join(out, "pecas.jpg"), quality=90)


def banner(d, x, y, text, size, color, middle=False):
    font = ImageFont.truetype(FONT, size)
    if middle:
        x -= d.textlength(text, font=font) / 2
    d.text((x, y), text, font=font, fill=tuple(color), stroke_width=max(2, size // 9), stroke_fill=(40, 28, 56))


CELL, GAP = (440, 300), 10
COLUMNS = [("HOJE", "a pancada"), ("HOJE", "derrubou"), ("NOVO", "a pancada"), ("NOVO", "derrubou"), ("NOVO", "na câmera de quem joga")]


def folha(rows, target):
    """rows = [(arma, as cinco fotos)]: o jogo no ar à esquerda, o novo à direita."""
    left, top = 16, 176
    w = left * 2 + 5 * CELL[0] + 4 * GAP + 26
    sheet = Image.new("RGB", (w, top + len(rows) * (CELL[1] + GAP) + 16), (92, 62, 142))
    d = ImageDraw.Draw(sheet)
    banner(d, left, 14, "AS ARMAS: HOJE E NOVO", 52, (255, 214, 74))
    banner(d, w - left - ImageDraw.Draw(sheet).textlength(NOTICE, font=ImageFont.truetype(FONT, 34)), 26, NOTICE, 34, (255, 255, 255))
    spots = [left + k * (CELL[0] + GAP) + (26 if k > 1 else 0) for k in range(5)]
    for k, (when, what) in enumerate(COLUMNS):
        banner(d, spots[k] + CELL[0] / 2, 88, when, 40, (206, 196, 226) if when == "HOJE" else (140, 240, 120), True)
        banner(d, spots[k] + CELL[0] / 2, 134, what, 26, (255, 255, 255), True)
    for j, (weapon, pictures) in enumerate(rows):
        y = top + j * (CELL[1] + GAP)
        for k, im in enumerate(pictures):
            tall = im.height if k < 4 else round(im.height * 0.62)  # por trás, só o meio da tela
            wide = round(tall * CELL[0] / CELL[1])
            x, top_y = (im.width - wide) // 2, (im.height - tall) // 2
            sheet.paste(im.crop((x, top_y, x + wide, top_y + tall)).resize(CELL, Image.LANCZOS), (spots[k], y))
        banner(d, spots[0] + 12, y + CELL[1] - 46, TITLES[weapon], 32, INKS[weapon])
    sheet.save(target, quality=91)


# os segundos da folha: a pancada, o nocaute de lado e a foto por trás
BEST = dict(Soco=("C+0.03", "K+1.3", "C+0.03"), Chinelo=("C+0.03", "K+0.62", "C+0.03"), TacoMadeira=("C+0.03", "K+0.36", "K+0.3"), PeDeCabra=("C+0.03", "K+0.4", "K+0.36"),
            Estilingue=("C+0.03", "K+0.95", "C+0.03"), TacoAluminio=("C+0.03", "K+0.32", "K+0.2"), Pistola=("C+0.03", "K+0.2", "K+0.2"),
            LancaRede=("A+0.4", "K+0.8", "A+0.3"), EscopetaEspuma=("A+0.1", "K+0.7", "A+0.05"), BazucaGrana=("A+0.15", "K+0.5", "K+0.3"))


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, weapons = args[0], os.path.abspath(args[1]), args[2:] or ORDER
    os.makedirs(out, exist_ok=True)
    global GRADE
    GRADE = int(opts.get("grau", GRADE))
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
    film, sheet = "filme" in opts, "folha" in opts
    with tempfile.TemporaryDirectory() as tmp:
        info = abertura.lune("armas", dict(asks=[], arms=[[w, GRADE] for w in NEW], reserve=list(RESERVE)), tmp)
        info["arms"] = dict(zip(NEW, info["arms"]))
        frames, notes, plates, cenas = [], [], [], []
        for w, weapon in enumerate(weapons):
            cena = Cena(weapon, info)
            stage = Set(cena, sizes, tmp)
            if film:  # cada segundo duas vezes: de lado e por trás
                wants = [(i / FPS, view) for i in range(int(cena.end * FPS)) for view in (None, 2)]
            else:
                texts = BEST[weapon] if sheet else opts["instantes"].split(",") if "instantes" in opts else SHEET[weapon]
                wants = [(second(cena, v), 2 if v.endswith("T") or (sheet and i == 2) else 1 if sheet else None) for i, v in enumerate(texts)]
            cenas.append((cena, len(wants)))
            plates += [dict(cam=stage.cam(k), parts=[], models=[], puffs=[], lights=[[0, -100, 0, 0, 1, 0]]) for k in (0, 1, 2)]
            if sheet:
                for frame in today(stage, tmp, stage.cam(1)):
                    frames.append(frame)
                    notes.append(dict(shot=1, kick=(0, 0), plate=w * 3 + 1))
            data = poses(cena, [t for t, _ in wants], tmp)
            for i, (t, view) in enumerate(wants):
                frame, note = stage.frame(data, i, t, view)
                note["plate"] = w * 3 + note["shot"]
                frames.append(frame)
                notes.append(note)
        backs = backdrops(ground, plates, [(w, k) for w in weapons for k in (0, 1, 2)], opts.get("fundo") or os.path.join(tmp, "fundos"), full, tmp)
        names = shoot(empty, frames, os.path.join(tmp, "q"), full, True)
        pictures = (compose(backs[note["plate"]], path, note, size) for path, note in zip(names, notes))
        if film:
            folder = os.path.join(tmp, "f")
            os.makedirs(folder)
            beats, n = [], 0
            for cena, count in cenas:
                beats += beats_of(cena, n / FPS)
                for _ in range(count // 2):
                    both = Image.new("RGB", (size[0], size[1] * 2 + 6), (40, 28, 56))
                    both.paste(next(pictures), (0, 0))
                    both.paste(next(pictures), (0, size[1] + 6))
                    d = ImageDraw.Draw(both)
                    banner(d, 20, size[1] - 58, TITLES[cena.weapon], 40, INKS[cena.weapon])
                    banner(d, 20, 16, NOTICE, 20, (255, 255, 255))
                    banner(d, 20, size[1] + 22, "Na câmera de quem joga", 20, (255, 255, 255))
                    both.save(os.path.join(folder, "f%05d.png" % n))
                    n += 1
            movie(folder, n, beats, os.path.join(out, opts.get("nome", "armas.mp4")))
        elif sheet:
            folha([(w, [next(pictures) for _ in range(5)]) for w in weapons], os.path.join(out, opts.get("nome", "armas.jpg")))
        else:
            for cena, count in cenas:
                for k in range(count):
                    next(pictures).save(os.path.join(out, "%s_%d.png" % (cena.weapon, k)))
        print(out, len(names), "quadros")


if __name__ == "__main__":
    main(sys.argv[1:])
