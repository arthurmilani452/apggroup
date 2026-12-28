#!/usr/bin/env python3
"""
Fotos de estudo dos três ladrões rivais (Config.RivalLook): os modelos do avenida/art/blender/Ladroes.py no corpo do povo da rua, pintados e nas poses dos
clipes do jogo (Shared/RivalClips, por ladroes.luau), num fundo liso, pelo Cycles.

    python3 avenida/tools/preview/ladroes.py <foto.png> [quem ...] [--clipe=Haul@0.2] [--tamanho=1400x800] [--amostras=24] [--giro=20] [--linhas=1] [--com=Bag] [--largo=4 --meio=4.6]
    quem = Id[:tipo@segundo[:giro]]      o tipo é o do RivalClips (Sneak, Haul...); sem ninguém, os três
    --com = o que vai junto, pela ficha dele: Bag (o saco no ombro), Empty (vazio), Floor (em pé no chão), Tool (o pé de cabra, com --de=PeDeCabra), Portao, Balcao,
            Corner (o canto dele em volta) e Hold (o que ele tem na mão ali), com --de=CantosRivais
    python3 avenida/tools/preview/ladroes.py <foto.png> --pecas=SacoMaoLeve,SacoPantufa:150 [--giro=205]      os modelos soltos, pousados no chão
    python3 avenida/tools/preview/ladroes.py <tira.png> --tira=MaoLeve:Haul --quadros=8 [--giro=90]     os quadros do clipe lado a lado
    --turma=policia     em vez dos ladrões, outra turma feita do mesmo jeito (TURMAS: o script do Blender, a ficha no Config e o módulo dos clipes)
    --turma=tropa       a tropa nova: --patente=Rua, Tropa ou Elite (uma para todos, ou uma para cada um, com vírgula) e --aceso (viu o ladrão: o olho, a viseira e a
                        sirene acesos)
    --cara=bravo        a sobrancelha de bravo da ficha (Angry) no lugar da de sempre (Calm)
    --semchapeu         sem as peças do Hat da ficha no Fall e no Up (o chapéu voou no nocaute): a cabeça que fica embaixo. O pulo do chapéu na cabeça (a função
                        Hat do módulo dos clipes, se ele tiver) entra sozinho nas fotos
    --estrado           o atendente em cima do estrado dele (as peças Stand..., paradas no chão); as peças do Props da ficha só aparecem no trecho delas

É ESTUDO: a luz é a do Blender. A prova é no Roblox.
"""
import json
import math
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pedestres  # noqa: E402
from pedestres import LUNE, ROOT, limb_of  # noqa: E402

IDS = ("MaoLeve", "Fumaca", "Pantufa")
# quem mais é feito do mesmo jeito: o script do Blender (tem um build()), a ficha no Config, o módulo dos clipes e o começo do nome deles
TURMAS = {
    "ladroes": ("Ladroes", "RivalLook", "RivalClips", "Lad"),
    "policia": ("Policiais", "PoliceLook", "PoliceClips", "Pol"),
    "lojas": ("SegurancasLoja", "StaffLook", "StaffClips", "Seg"),
    "elite": ("SegurancasElite", "EliteLook", "EliteClips", "Eli"),
    "balcao": ("AtendentesBalcao", "ClerkLook", "ClerkClips", "Atd"),
    "ruaa": ("PovoA", "PedestrianLook", "PedClips", "Ped"),
    "barraca": ("AtendentesBarraca", "VendorLook", "VendorClips", "Ven"),
    "casa": ("SegurancasCasa", "KeeperLook", "KeeperClips", "Cas"),
    "obra": ("Pedreiro", "WorksLook", "WorksClips", "Obr"),
    "ruab": ("PovoB", "PedestrianLook", "PedClips", "Ped"),
    "noel": ("LadraoNoel", "NoelLook", "NoelClips", "Noe"),
    "tropa": ("Policia2", "TroopLook", "PoliceClips", "Pol"),
}
FEAR = ("Scare", "Run", "Bitten")  # os ladrões correm apavorados; a polícia corre brava


def ask_lune(asks, turma="ladroes"):
    with tempfile.TemporaryDirectory() as folder:
        a, b = os.path.join(folder, "ida.json"), os.path.join(folder, "volta.json")
        with open(a, "w", encoding="utf-8") as f:
            json.dump(dict(asks=asks, look=TURMAS[turma][1], clips=TURMAS[turma][2]), f)
        subprocess.run([LUNE, "run", "avenida/tools/preview/ladroes.luau", a, b], cwd=ROOT, check=True)
        with open(b, encoding="utf-8") as f:
            return json.load(f)


def turn_of(deg):
    """O giro como o CFrame.Angles do Roblox: x, depois y, depois z."""
    from mathutils import Matrix
    x, y, z = (Matrix.Rotation(math.radians(v), 3, axis) for v, axis in zip(deg, "XYZ"))
    return x @ y @ z


class Palco(pedestres.Studio):
    """O estúdio do povo da rua com os três ladrões, o saco e o que vai na mão."""

    def __init__(self, extra=(), turma="ladroes"):
        import Pedestres
        import lowpoly as lp

        self.lp, self.P = lp, Pedestres
        self.models = {m.name: m for m in [Pedestres.corpo(), *__import__(TURMAS[turma][0]).build()]}
        self.rank, self.paint = "Rua", {}  # a patente da foto (só a tropa nova tem) e as peças que mudam de cor nela
        self.lit, self.neon = False, {}  # viu o ladrão (--aceso): os olhos, a viseira e a sirene acesos
        self.normals = {id(g["bm"]): m.shade(g) for m in self.models.values() if hasattr(m, "shade") for g in m.groups.values() if not g.get("exact")}
        for script in extra:
            made = __import__(script).build()
            self.models.update({m.name: m for m in (made if isinstance(made, (list, tuple)) else [made])})
        self.mats = {}

    bare, hop = False, (0.0, 0.0)  # sem chapéu; o pulo dele na cabeça: quanto sobe (studs) e quanto inclina (graus)
    stand, now = False, ("", 0.0)  # com o estrado; o tipo do clipe e o segundo dele (para o Props da ficha)

    def hat_props(self, who):
        """O pulo do chapéu: as peças do Hat sobem juntas e inclinam em volta do meio da cabeça."""
        up, tilt = self.hop
        if not (up or tilt) or not who.get("Hat"):
            return None
        c, s, y0 = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)), 3.4 * who["Scale"][0] + 1.3 * who.get("Head", 1)
        return {label: lambda x, y, z: (x * c - (y - y0) * s, y0 + up + x * s + (y - y0) * c, z) for label in who["Hat"]}

    def moments(self, data, who):
        """O Props da ficha: os rótulos escondidos agora, os que estão à mostra e os que estão crescendo (Grow), como na tela dos atendentes."""
        rows, (kind, t), grown = who.get("Props") or [], self.now, {}
        on = {r["Label"]: r for r in rows if r["Kind"] == kind and r["From"] <= t < r["To"]}
        for g in self.models[who["Model"]].groups.values():
            row = on.get(g["label"])
            if row and row.get("Grow"):
                box = [[v.co[i] for v in g["bm"].verts] for i in range(3)]
                mid = self.place(data["look"], who, limb_of(g["label"]), [(min(b) + max(b)) / 2 for b in box])
                k = 0.15 + 0.85 * ((t - row["From"]) / max(1e-3, row["To"] - row["From"])) ** 0.6
                grown[g["label"]] = lambda x, y, z, mid=mid, k=k: tuple(c + (v - c) * k for c, v in zip(mid, (x, y, z)))
        return {r["Label"] for r in rows} - set(on), set(on), grown

    def dressed(self, data, person):
        """A patente da tropa nova: os rótulos das outras duas e as cores do corpo que mudam nela (Dress)."""
        who = data["look"]["People"][person]
        shown = (data["look"].get("Ranks") or {}).get("Shown") or {}  # o fim do rótulo -> as patentes em que ele aparece
        off = {g["label"] for g in self.models[who["Model"]].groups.values() if any(g["label"].endswith(end) and self.rank not in ranks for end, ranks in shown.items())}
        dress = (data["look"].get("Dress") or {}).get(self.rank) or {}
        own = (who.get("Dress") or {}).get(self.rank) or {}
        body, gear = dict(dress.get("Body") or {}, **(own.get("Body") or {})), dict(dress.get("Gear") or {}, **(own.get("Gear") or {}))
        if body:
            colors = {k: body.get(k, c) for k, c in who["Colors"].items()}
            row = [dict(p, color=colors[k]) if k else p for p, k in zip(data["pieces"][person], self.keys(data, person))]
            data = dict(data, pieces=[row if k == person else r for k, r in enumerate(data["pieces"])])
        self.paint = {}
        for g in self.models[who["Model"]].groups.values():
            if not g.get("exact"):
                to = gear.get(g["label"]) or gear.get(self.lp.hexcolor(g["color"]))
                if to:
                    self.paint[id(g["bm"])] = to
        self.neon = {}
        glow = data["look"].get("Glow") if self.lit else None
        for g in self.models[who["Model"]].groups.values() if glow else ():
            lamp = self.lamp(g["label"])
            to = (glow.get(self.rank) or {}).get(lamp) or glow["All"].get(lamp)
            if to and not g.get("exact"):
                self.neon[id(g["bm"])] = to
        return data, off

    @staticmethod
    def lamp(label):
        """O que a peça acende quando ele vê o ladrão (como o PoliceDress.Lamp)."""
        for part, lamp in (("HeadOlho", "Eye"), ("HeadIris", "Iris"), ("Viseira", "Glass"), ("Luz", "Glass"), ("Sirene", "Red"), ("Giro", "Blue")):
            if part in label:
                return lamp
        return None

    @staticmethod
    def keys(data, person):
        """A chave do Colors de cada peça do corpo (a mesma ordem do PedRig.Pieces)."""
        who, look, out = data["look"]["People"][person], data["look"], []
        wear = dict(look["Wear"], **(who.get("Wear") or {}))
        for p in data["pieces"][person]:
            key = "Skin" if p["piece"] == "Cabeca" else None
            for part in ("Torso", "Hip", "Arm", "Fore", "Hand", "Leg", "Shin", "Foot"):
                row = wear[part]
                for i in range(0, len(row), 2):
                    if row[i] == p["piece"]:
                        key = row[i + 1]
            out.append(key)
        return out

    def mesh(self, bm, color, kind, where):
        """Como no Studio, com as normais macias que o modelo leva para o jogo (Ladroes.Softer.shade), giradas junto com o membro."""
        lit = self.neon.get(id(bm))
        super().mesh(bm, lit or self.paint.get(id(bm), color), "Neon" if lit else kind, where)
        own = self.normals.get(id(bm))
        if own:
            from mathutils import Vector
            made, turn = {}, self.lp.ROBLOX_TO_BLENDER
            for v in bm.verts:
                n = own(v.co)
                p = turn @ Vector(where(v.co))
                made[tuple(round(c, 4) for c in p)] = (turn @ Vector(where(v.co + n * 0.01)) - p).normalized() if n else None
            mesh = self.col.objects[-1].data
            new = [made.get(tuple(round(c, 4) for c in v.co)) for v in mesh.vertices]
            was = [tuple(n.vector) for n in mesh.corner_normals]
            mesh.normals_split_custom_set([tuple(new[loop.vertex_index]) if new[loop.vertex_index] else was[k] for k, loop in enumerate(mesh.loops)])

    def thief(self, data, person, pose, at=(0, 0, 0), yaw=0.0, carry=(), face=""):
        """carry: as peças da ficha dele que vão na mão (Bag, Tool...), soldadas como no jogo. face: "dor" (o olho fechado), "susto" ou "bravo"."""
        who = data["look"]["People"][person]
        if who.get("Eyes"):
            data = dict(data, pieces=[[p for p in row if p["piece"] not in ("Olho", "Pupila")] for row in data["pieces"]])
        wink = who.get("Wink", ("HeadPisca", "HeadPiscaRisco"))
        hide = (() if face == "dor" else tuple(wink)) + tuple(who.get("Skip", ())) + tuple(who.get("Calm" if face == "bravo" else "Angry", ())) + (tuple(who.get("Hat", ())) if self.bare else ())
        data, off = self.dressed(data, person)
        gone, on, grown = self.moments(data, who)
        gone = gone | off
        floor = [g for g in self.models[who["Model"]].groups.values() if g["label"].startswith("Stand")]
        self.actor(data, person, pose, at, yaw, scared=face == "susto", hide=(set(hide) - on) | gone | {g["label"] for g in floor}, props=dict(self.hat_props(who) or {}, **grown))
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for g in floor if self.stand else ():
            self.mesh(g["bm"], g["color"], g["material"], lambda v: (at[0] + v.x * c + v.z * s, at[1] + v.y, at[2] - v.x * s + v.z * c))
        for key in carry:
            bag = who.get("Bag") or {}
            row = dict(bag.get("Empty") or {}, Model=bag.get("Model")) if key == "Empty" else (who.get("Corner") or {}).get("Hold") if key == "Hold" else who.get(key)
            if key == "Floor" and bag.get("Floor"):  # o saco em pé no chão, do lado dele
                x, y, z = bag["Floor"]
                self.prop(bag["Model"], (at[0] + x * c + z * s, at[1] + y, at[2] - x * s + z * c), yaw)
                continue
            if key == "Corner" and who.get("Corner"):  # o canto dele em volta: o ponto da ficha é onde ele fica
                row = who["Corner"]
                turn = math.radians(yaw - row.get("Yaw", 0))
                x, y, z = row["At"]
                self.prop(row["Model"], (at[0] - x * math.cos(turn) - z * math.sin(turn), at[1] - y, at[2] + x * math.sin(turn) - z * math.cos(turn)), yaw - row.get("Yaw", 0))
                continue
            if key in ("Portao", "Balcao"):
                self.scenery(key, who, at, yaw)
                continue
            if not row or row["Model"] not in self.models:
                continue
            limb = limb_of(row.get("Limb", "HandR") + "X")
            place, turn, k = self.place(data["look"], who, limb, row["At"]), turn_of(row.get("Turn") or (0, 0, 0)), row.get("Scale", 1)
            m = pose[limb]

            def world(v):
                x, y, z = (a + b for a, b in zip(turn @ (v * k), place))
                q = [m[r] + m[3 + r * 3] * x + m[4 + r * 3] * y + m[5 + r * 3] * z for r in range(3)]
                return (at[0] + q[0] * c + q[2] * s, at[1] + q[1], at[2] - q[0] * s + q[2] * c)
            for g in self.models[row["Model"]].groups.values():
                if not g.get("exact"):
                    self.mesh(g["bm"], g["color"], g["material"], world)

    def scenery(self, what, who, at, yaw):
        """O portão (a grade na distância da ficha) ou o balcão, só para a foto."""
        m, iron, wood = self.lp.Model(what, limit=9999), self.lp.rgb(122, 130, 152), self.lp.rgb(206, 150, 98)
        if what == "Portao":
            z = -who.get("Gate", 2) - 0.12
            for k in range(-3, 4):
                m.box("Grade", iron, (0.14, 6.4, 0.14), (k * 0.62, 3.2, z))
            for y in (0.4, 6.0):
                m.box("Grade", iron, (4.2, 0.2, 0.2), (0, y, z))
        else:
            m.box("Balcao", wood, (1.5, 2.8, 1.2), (-0.35, 1.4, -2.05))
        self.models[what] = m
        self.prop(what, at, yaw)

    def prop(self, name, at=(0, 0, 0), yaw=0.0, scale=1.0, hide=()):
        """Um modelo solto no chão (o canto, o monte)."""
        from mathutils import Vector
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for g in self.models[name].groups.values():
            if not g.get("exact") and g["label"] not in hide:
                self.mesh(g["bm"], g["color"], g["material"], lambda v: Vector((at[0] + scale * (v.x * c + v.z * s), at[1] + scale * v.y, at[2] + scale * (-v.x * s + v.z * c))))


def clip_name(data, person, kind, turma="ladroes"):
    """O nome do clipe no BodyClips (RivalClips.Name)."""
    return TURMAS[turma][3] + person + kind if kind else ""


def pieces(out, opts, turma="ladroes"):
    """Os modelos soltos (os sacos, os cantos, o monte), um ao lado do outro, pousados no chão."""
    studio = Palco([m for m in opts.get("de", "").split(",") if m], turma)
    studio.reset()
    rows = [r.split(":") for r in opts["pecas"].split(",")]
    gap = float(opts.get("passo", 3.4))
    for k, r in enumerate(rows):
        low = min(v.co.y for g in studio.models[r[0]].groups.values() if g["label"] != "Pivot" and not g.get("exact") for v in g["bm"].verts)
        studio.prop(r[0], ((len(rows) - 1) / 2 * gap - k * gap, -min(0.0, low), 0), float(r[1]) if len(r) > 1 else float(opts.get("giro", 20)))
    studio.ground()
    w, h = (int(v) for v in opts.get("tamanho", "1200x700").split("x"))
    wide = float(opts.get("largo", len(rows) * gap))
    dist, mid = 16 + wide * 0.9, float(opts.get("meio", 1.4))
    studio.render(out, (0, mid + float(opts.get("acima", 3)), -dist), (0, mid, 0), 2 * math.degrees(math.atan(wide * 0.52 / dist)), (w, h), int(opts.get("amostras", 20)))


def main(argv):
    opts = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in argv if a.startswith("--"))
    args = [a for a in argv if not a.startswith("--")]
    out, who = args[0], args[1:]
    cast, turma = [], opts.get("turma", "ladroes")
    ids = IDS if turma == "ladroes" else tuple(p["Id"] for p in ask_lune([], turma)["look"]["People"])
    if "tira" in opts:
        name, kind = opts["tira"].split(":")
        length = ask_lune([], turma)["clips"][clip_name(None, name, kind, turma)]
        n = int(opts.get("quadros", 8))
        whole = float(opts.get("ate", length))
        who = [f"{name}:{kind}@{whole * k / n:.4f}" for k in range(n)]
    for w in who or ids:
        bits = w.split(":")
        kind = bits[1] if len(bits) > 1 and bits[1] else opts.get("clipe", "")
        kind, _, t = kind.partition("@")
        cast.append((ids.index(bits[0]), clip_name(None, bits[0], kind, turma), float(t or 0), float(bits[2]) if len(bits) > 2 else float(opts.get("giro", 20))))
    if "pecas" in opts:
        return pieces(out, opts, turma)
    data = ask_lune([dict(person=p + 1, clip=c, t=t) for p, c, t, _ in cast], turma)
    studio = Palco([m for m in opts.get("de", "").split(",") if m], turma)
    studio.reset()
    ranks = opts.get("patente", "Rua").split(",")  # uma para todos, ou uma para cada um
    gap = float(opts.get("passo", 3.8))
    w, h = (int(v) for v in opts.get("tamanho", "1400x800").split("x"))
    lines = int(opts.get("linhas", 1))
    row = math.ceil(len(cast) / lines)
    tall = float(opts.get("alto", 7.2))
    carry = [k for k in opts.get("com", "").split(",") if k]  # Bag, Empty, Floor, Tool, Portao, Balcao, Corner, Hold
    for k, (p, clip, t, yaw) in enumerate(cast):
        studio.stand, studio.rank, studio.lit = "estrado" in opts, ranks[k % len(ranks)], "aceso" in opts
        up = (data["look"]["People"][p].get("Spot") or {}).get("Up", 0) if studio.stand else 0
        where = ((row - 1) / 2 * gap - (k % row) * gap, (lines - 1 - k // row) * tall + up, 0)
        kind = clip.removeprefix(TURMAS[turma][3] + ids[p])
        hurt = kind == "Hit" or (kind in ("Fall", "Thrown") and t < 0.7)
        mood = opts.get("cara") or ("susto" if kind in ("Scare", "Panic", "Hide", "Peek", "Susto", "Fuga", *(FEAR if turma == "ladroes" else ())) else "bravo" if turma != "ladroes" and kind in ("Alert", "Run", "SwingA", "SwingB", "Ready", "Fly", "Brace") else "")
        studio.now = (kind, t % data["clips"].get(clip, 1e9) if kind in ("Idle", "Hide") else t)
        studio.bare, studio.hop = "semchapeu" in opts and kind in ("Fall", "Up"), tuple((data.get("hats") or {}).get(str(k + 1), (0.0, 0.0)))
        studio.thief(data, p, data["poses"][k], where, yaw, carry, "dor" if hurt else mood)
    samples = int(opts.get("amostras", 24))
    if lines > 1 or "plana" in opts or "tira" in opts:  # folha de poses: uma linha em cima da outra
        for k in range(lines):
            studio.ground(y=k * tall, deep=3.4, size=row * gap)
        mid = (lines * tall - 0.7) / 2
        studio.render(out, (0, mid + 9, -60), (0, mid, 0), size=(w, h), samples=samples, flat=max(row * gap, lines * tall * w / h))
        return
    studio.ground()
    wide = float(opts.get("largo", max(len(cast) * gap, 7.6 * w / h)))
    dist = 16 + wide * 0.9
    fov = 2 * math.degrees(math.atan(wide * 0.52 / dist))
    mid = float(opts.get("meio", 3.0))
    studio.render(out, (0, mid + 1.4, -dist), (0, mid, 0), fov, (w, h), samples)


if __name__ == "__main__":
    main(sys.argv[1:])
