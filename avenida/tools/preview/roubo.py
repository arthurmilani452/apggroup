#!/usr/bin/env python3
"""
Fotos e filme de estudo da cena do roubo do caixa (Shared/RobActs): a loja da prévia, o boneco, o caixa, o dinheiro e a câmera de cada instante.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/roubo.py mapa.json <pasta> <Loja> [--tamanho=1280x720] [--colunas=4] [segundo ...]    a folha com esses instantes
    python3 avenida/tools/preview/roubo.py mapa.json <pasta> <Loja> --filme [--fps=24] [--partes=3] [--tarja]           o filme inteiro (.mp4), com os sons do jogo
    python3 avenida/tools/preview/roubo.py mapa.json <pasta> <Loja> --confere    só a conta: mãos e pés que não chegam, o caixa ou o ladrão fora da
                                                                               tela (celular, 16:9 e tablet), a câmera dentro de alguma coisa
    python3 avenida/tools/preview/roubo.py mapa.json <pasta> <Loja> --ajusta     procura a inclinação do corpo que faz as mãos chegarem (sugestões)
    opções: --cam=x,y,z:x,y,z[:lente]  outra câmera (no quadro do caixa), parada: para conferir a pose de outro lado

É ESTUDO: o boneco é de blocos (no jogo é o avatar de quem joga) e a luz é a da prévia. As contas são as do jogo (roubo.luau lê o RobPose e o
RobActs). A prova é no Roblox.
"""
import contextlib
import fcntl
import json
import math
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco de blocos é o mesmo da cena de abertura

HERE, ROOT, LUNE, mul, at = abertura.HERE, abertura.ROOT, abertura.LUNE, abertura.mul, abertura.at
FLOOR = 0.2  # o chão das lojas
BARS = 0.11  # Config.Cutscenes.BarFrac: as faixas pretas de cinema
SONS = os.path.join(ROOT, "avenida", "art", "sons")
FILES = dict(Hit_TacoMadeira="golpes/taco_madeira", Hit_PeDeCabra="golpes/pe_de_cabra", Hit_Soco="golpes/soco", Hit_Chinelo="golpes/chinelo", Hit_TacoAluminio="golpes/taco_aluminio",
             Throw="golpes/arremesso", Decoder="golpes/decodificador", Pistons="golpes/pistoes", Slip="golpes/escorrega", Dizzy="golpes/tonto", Smoke="golpes/fumaca", Tracer="golpes/tiro",
             Gaveta="fx/gaveta", Notas="fx/notas", Tchaching="fx/tchaching", Heist="fx/assalto", LevelUp="fx/nivel", Legendary="fx/lendario_apareceu", Grab_Comum="fx/pegar_comum",
             Grab_Raro="fx/pegar_raro", Grab_Epico="fx/pegar_epico", Grab_Lendario="fx/pegar_lendario")


@contextlib.contextmanager
def turn(slots=2):
    """No máximo `slots` desenhos ao mesmo tempo na máquina: cada um abre vários navegadores."""
    files = [open(os.path.join(tempfile.gettempdir(), "roubo-%d.lock" % i), "w") for i in range(slots)]
    try:
        while True:
            for f in files:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    continue
                yield
                return
            time.sleep(1)
    finally:
        for f in files:
            f.close()


CUTS = [0, 0, 0]  # o corte do maçarico (Act.Cut) da cena de agora


def near(data, x, z, reach):
    """Só a loja: o resto do mapa não aparece lá dentro e pesa em cada quadro."""
    def ok(px, pz, size=0):
        return abs(px - x) < reach + size and abs(pz - z) < reach + size
    out = dict(data)
    out["swaps"] = [s for s in data["swaps"] if ok(s["pos"][0], s["pos"][2])]
    out["lights"] = [v for v in data["lights"] if ok(v[0], v[2])]
    out["texts"] = [t for t in data["texts"] if ok(t["c"][0], t["c"][2])]
    out["textures"] = [t for t in data["textures"] if ok(t["c"][0], t["c"][2])]
    out["pictures"] = [t for t in data["pictures"] if ok(t["c"][0], t["c"][2])]
    for k in ("terrain", "life"):
        out[k] = None
    return out


def ball(x, y, z, size, color, material="SmoothPlastic", alpha=0):
    return [0, x, y, z, 1, 0, 0, 0, 1, 0, 0, 0, 1, size, size, size, int(color, 16), material, alpha, 0]


def puffs_of(row, place):
    """Os efeitos de uma vez: no jogo são partículas; aqui, discos na mesma hora e lugar."""
    out = []

    def add(p, size, color, alpha, glow=False):
        q = mul(place, at(*p))
        if alpha > 0.02 and size > 0.02:
            out.append(dict(at=q[:3], size=size, color=color, alpha=min(1, alpha), glow=glow))
    for n, b in enumerate(row["beats"]):
        age, power, spot = b["age"], b["power"], b.get("at") or [0, 0, 0]
        if b["kind"] in ("Hit", "Burst"):
            k = 1 - math.exp(-7 * age)
            for i in range(9 if b["kind"] == "Hit" else 16):
                a = i * 2.4 + n
                r = k * (1.1 + 0.5 * (i % 3)) * (0.8 + 0.5 * power)
                add((spot[0] + 0.3 + abs(math.cos(a)) * r * 0.7, spot[1] + math.sin(a) * r * 0.8 + age * 0.8, spot[2] - 0.3 - abs(math.sin(a * 1.7)) * r * 0.8),
                    (0.5 + 1.3 * k) * (0.6 + 0.4 * power), "FFF6E4", 0.75 * (1 - age / 0.6) ** 1.4)
            if age < 0.12:
                add((spot[0], spot[1], spot[2] - 0.4), 3.6 * power * (1 - age / 0.16), "FFE9A8", 0.9, True)
            if b["kind"] == "Burst" and b.get("out"):
                add([b["mouth"][i] + 2 * b["out"][i] for i in range(3)], 5 * (1 - age / 0.7), "FFD24A", 0.26 * (1 - age / 0.6), True)
        elif b["kind"] == "Step" and age < 0.4:
            foot = row["mark"]
            for i in range(6):
                a = i * 1.05
                add((foot[0] + math.cos(a) * (0.6 + 2.2 * age), foot[1] + 0.2, foot[2] + math.sin(a) * (0.6 + 2.2 * age)), 0.5 + age, "F4EAD8", 0.6 * power * (1 - age / 0.4))
        elif b["kind"] == "Drop" and age < 0.3:
            g = row["bagAt"]
            add((g[0], g[1] + 1.9 * row["bag"], g[2]), 2.4 * (1 - age / 0.3), "BFFFB0", 0.5, True)
        elif b["kind"] == "Spark" and age < 0.12:
            add(spot, 1.6 * power * (1 - age / 0.12), "FFE2A0", 0.9, True)
        elif b["kind"] == "Click" and age < 0.4:
            add(spot, 1.8 * (1 - age / 0.4), "8CFFB4", 0.8 * (1 - age / 0.4), True)
    for p, size in row["sparks"]:
        add(p, size * 2.2, "FFB24A", 0.8, True)
        add(p, size, "FFF3C4", 1)
    for p, _, age in row["keys"]:
        add(p, 0.5, "5BFF9A", 1 - age / 0.6, True)
    if row.get("torch") and row["cut"]:
        c = row["cut"][-1]
        add(c[:3], 1.5, "7FC8FF", 0.8, True)
        add(c[:3], 0.7, "FFFFFF", 0.9, True)
    return out


def frame_of(row, place, sizes, scale, extra):
    """Um quadro do filme, no mundo. place = o quadro do caixa no mundo."""
    world = {k: mul(place, v) for k, v in row["parts"].items()}
    row["mark"] = [row["parts"]["LowerTorso"][0], min(row["parts"]["LeftFoot"][1], row["parts"]["RightFoot"][1]) - 0.15, row["parts"]["LowerTorso"][2]]
    parts, _ = abertura.body(dict(who="Robber", at=[0, -abertura.HIP, 0], yaw=0), world, sizes)
    register = mul(place, row["register"])
    models = [dict(name="Caixa", at=mul(register, at(0, 1.1 * scale, 0.045 * scale)), scale=scale, moves={"Gaveta": [0, 0, -row["drawer"] / scale]})]
    if row["bag"] > 0.05:
        k = row["bag"]
        models.append(dict(name="Malote", at=mul(mul(place, row["bagAt"]), at(0, 0.925 * k, 0)), scale=k, moves={}))
    if row["phase"] == "Leave":  # no jogo o saco nas costas é o malote de verdade, que o servidor põe
        models.append(dict(name="Malote", at=mul(world["UpperTorso"], at(0, -0.1, 1.2)), scale=1, moves={}))
    if row.get("tool") and row.get("model"):
        models.append(dict(name=row["model"], at=mul(place, row["tool"]), scale=1, moves={}))
    z = row.get("noteSize", 1)  # Money.Scale: a nota menor, nas lojinhas
    for cf in row["bills"]:
        w = mul(place, cf)
        parts.append([1, *w, 1.15 * z, 0.05, 0.58 * z, 0x46C96B, "SmoothPlastic", 0, 1])
        parts.append([1, *w, 0.46 * z, 0.07, 0.32 * z, 0xD8F7C8, "SmoothPlastic", 0, 0])
    for cf in row["wads"]:
        for k in range(4):
            w = mul(mul(place, cf), mul(at(0.12 * (k % 2) - 0.06, -0.25 - 0.13 * k, -0.35, 14 * k - 20), at(0, 0, 0)))
            parts.append([1, *w, 1.15 * z, 0.1, 0.62 * z, 0x46C96B if k % 2 == 0 else 0x5AD67D, "SmoothPlastic", 0, 1])
    for cf in row["coins"]:
        w = mul(place, cf)
        parts.append([2, *w, 0.08, 0.42 * z, 0.42 * z, 0xFFC83D, "Metal", 0, 1])
    for cf, c in row["bits"]:
        parts.append([1, *mul(place, cf), 0.3, 0.04, 0.2, int(c[0]) << 16 | int(c[1]) << 8 | int(c[2]), "SmoothPlastic", 0, 0])
    for cf in row["cut"]:
        parts.append([0, *mul(place, cf), 0.17, 0.17, 0.17, 0xFFC46B, "Neon", 0, 0])
    if row.get("disc"):
        d, r = row["disc"], row["disc"][12]
        parts.append([2, *mul(place, d[:12]), 0.16, 2 * r, 2 * r, 0xE0A81C, "SmoothPlastic", 0, 1])
        for i, s in enumerate(row["cut"][:-1]):
            if i % 28 == 0:  # o buraco: um disco escuro na parede
                parts.append([2, *mul(mul(place, row["register"]), at(s[0] * 0 + CUTS[0] + 0.01, CUTS[1], CUTS[2])), 0.06, 2 * r, 2 * r, 0x1A1418, "SmoothPlastic", 0, 0])
    c = mul(place, row["cam"])
    look = [c[0] - c[5] * 10, c[1] - c[8] * 10, c[2] - c[11] * 10]
    roll = math.degrees(math.asin(max(-1, min(1, c[6]))))  # o tombo: o quanto o lado da câmera sai da horizontal
    cam = [*c[:3], *look, row["fov"], roll]
    if extra:
        p, q = mul(place, at(*extra[0])), mul(place, at(*extra[1]))
        cam = [*p[:3], *q[:3], extra[2], 0]
    return dict(cam=cam, parts=parts, models=models, puffs=puffs_of(row, place))


def soundtrack(beats, total, target):
    """Os sons do jogo na hora de cada batida (sem a música da loja)."""
    calls, chains = [], []
    for b in beats:
        for name, volume, speed in b["sounds"]:
            if name in FILES and b["t"] < total:
                k = len(chains)
                calls += ["-i", os.path.join(SONS, FILES[name] + ".ogg")]
                ms = int(b["t"] * 1000)
                chains.append("[%d:a]aresample=44100,asetrate=%d,aresample=44100,volume=%.2f,adelay=%d|%d[s%d]" % (k, 44100 * speed, volume, ms, ms, k))
    mix = ";".join(chains) + ";" + "".join("[s%d]" % i for i in range(len(chains))) + "amix=inputs=%d:normalize=0,alimiter=limit=0.9,apad,atrim=0:%.3f[out]" % (len(chains), total)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *calls, "-filter_complex", mix, "-map", "[out]", "-ac", "2", target], check=True)


def bars(path, k):
    """As faixas pretas do cinema (k de 0 a 1: entrando)."""
    from PIL import Image, ImageDraw
    im = Image.open(path).convert("RGB")
    d, h = ImageDraw.Draw(im), round(im.height * BARS * k)
    if h > 0:
        d.rectangle([0, 0, im.width, h - 1], fill="black")
        d.rectangle([0, im.height - h, im.width, im.height], fill="black")
    im.save(path)


def solids(data, hide, here):
    """As caixas do mapa que tapam a câmera: as peças e a caixa de cada modelo (menos os ocos: a loja em volta do caixa)."""
    with open(os.path.join(ROOT, "avenida", "art", "blender", "out", "models.json"), encoding="utf-8") as f:
        shapes = {m["name"]: m for m in json.load(f)}
    out = []
    for i, p in enumerate(data["parts"]):
        if i not in hide and p[18] < 0.9:
            out.append((p[1:13], [v / 2 for v in p[13:16]], "peça %s" % p[17]))
    for s in data["swaps"]:
        m = shapes.get(s["name"])
        if m:
            k = s["scale"] if isinstance(s["scale"], (int, float)) else max(s["scale"])
            mid = [(a + b) / 2 * k for a, b in zip(m["min"], m["max"])]
            box = (mul(at(*s["pos"], s["yaw"]), at(*mid)), [(b - a) / 2 * k for a, b in zip(m["min"], m["max"])], s["name"])
            if not inside(box[0], box[1], here, 1):
                out.append(box)
    return out


def local(box, p):
    d = [p[i] - box[i] for i in range(3)]
    return [sum(box[3 + r * 3 + c] * d[r] for r in range(3)) for c in range(3)]


def inside(box, half, p, pad):
    q = local(box, p)
    return all(abs(q[i]) < half[i] + pad for i in range(3))


def crosses(box, half, a, b):
    p, q = local(box, a), local(box, b)
    lo, hi = 0.0, 1.0
    for i in range(3):
        d = q[i] - p[i]
        if abs(d) < 1e-9:
            if abs(p[i]) > half[i]:
                return False
            continue
        u, v = sorted(((-half[i] - p[i]) / d, (half[i] - p[i]) / d))
        lo, hi = max(lo, u), min(hi, v)
        if lo > hi:
            return False
    return True


def conferir(data, base, hide, place):
    """O que a cena tem de cumprir; devolve a lista do que está errado (vazia = tudo certo)."""
    bad, rep = [], data["report"]
    for m in rep["miss"]:
        bad.append("%s T=%.2f: %s não chega (faltam %.2f)" % (m["phase"], m["at"], m["limb"], m["far"]))
    for name, gap in rep["seam"].items():
        if gap > 0.25:
            bad.append("Enter acaba longe do fim da Work: %s %.2f" % (name, gap))
    boxes = solids(base, hide, [place[0], place[1] + 1, place[2]])
    near_boxes = [b for b in boxes if sum((b[0][i] - place[i]) ** 2 for i in (0, 2)) < (45 + max(b[1])) ** 2]
    seen = set()
    for v in rep["view"]:
        eye = mul(place, at(*v["cam"]))[:3]
        for b in near_boxes:
            if inside(b[0], b[1], eye, 0.35) and (v["phase"], b[2]) not in seen:
                seen.add((v["phase"], b[2]))
                bad.append("câmera dentro de %s: %s aos %.2f s (%.1f, %.1f, %.1f)" % (b[2], v["phase"], v["at"], *v["cam"]))
        for view in v["view"]:
            x, y, z = view["box"]
            if v["phase"] in ("Enter", "Work", "WorkB", "Last") and (z > -0.5 or abs(x) > 0.9 or abs(y) > 0.75) and (v["phase"], view["ratio"], "caixa") not in seen:
                seen.add((v["phase"], view["ratio"], "caixa"))
                bad.append("o caixa sai da tela %.2f: %s aos %.2f s (x %.2f, y %.2f)" % (view["ratio"], v["phase"], v["at"], x, y))
            x, y, z = view["chest"]
            if (z > -0.5 or abs(x) > 0.95 or abs(y) > 0.78) and (v["phase"], view["ratio"], "peito") not in seen:
                seen.add((v["phase"], view["ratio"], "peito"))
                bad.append("o ladrão sai da tela %.2f: %s aos %.2f s (x %.2f, y %.2f)" % (view["ratio"], v["phase"], v["at"], x, y))
    hidden = {}
    for v in rep["view"]:
        eye, chest = mul(place, at(*v["cam"]))[:3], mul(place, at(*v["chest"]))[:3]
        hit = [b[2] for b in near_boxes if crosses(b[0], b[1], eye, chest)]
        n, k, names = hidden.get(v["phase"], (0, 0, set()))
        hidden[v["phase"]] = (n + 1, k + bool(hit), names | set(hit))
    for phase, (n, k, names) in hidden.items():
        if k > n * 0.3:
            bad.append("alguma coisa pode tapar o ladrão na %s (%d de %d): %s" % (phase, k, n, ", ".join(sorted(names))))
    return bad


def main(args):
    """--tarja: as faixas pretas de cinema do jogo por cima da foto ou do filme."""
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out, shop, times = args[0], os.path.abspath(args[1]), args[2], [float(t) for t in args[3:]]
    size = opts.get("tamanho", "1280x720")
    w, h = map(int, size.split("x"))
    os.makedirs(out, exist_ok=True)
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    info = base["robbery"]["shops"][shop]
    pos, reg = info["register"]["pos"], info["register"]["size"]
    hide = set(info["hide"])
    full = dict(base)
    base["parts"] = [p for i, p in enumerate(base["parts"]) if i not in hide]
    base["robbery"] = None
    reach = 62 if reg[0] > 4 else 34
    base["parts"] = [p for p in base["parts"] if abs(p[1] - pos[0]) < reach + min(60, max(p[13:16]) / 2) and abs(p[3] - pos[2]) < reach + min(60, max(p[13:16]) / 2)]
    base = near(base, pos[0], pos[2], reach)
    yaw = 0 if pos[2] > 0 else 180
    place = at(pos[0], pos[1] - reg[1] / 2, pos[2], yaw)
    scale = max(reg[0], reg[2]) / 4
    home = [float(v) for v in opts["casa"].split(",")] if "casa" in opts else [4.5 * scale / 2, FLOOR - place[1], -3.2 * scale - 0.6, 150]
    film = "filme" in opts
    CUTS[:] = [0, 0, 0]
    fps = float(opts.get("fps", 24))
    with tempfile.TemporaryDirectory() as tmp:
        ask = dict(shop=shop, hold=float(opts["hold"]) if "hold" in opts else None, aspect=w / h, home=home, times=times or [0], high=reg[1], check="confere" in opts, tune="ajusta" in opts)
        data = abertura.lune("roubo", ask, tmp)
        total = data["hold"] + data["length"]
        if data.get("cut"):
            CUTS[:] = data["cut"][:3]
        if data.get("light"):  # Act.Light = { x, y, z, alcance, brilho, r, g, b }: a luz de cinema de uma loja escura, no quadro do caixa
            v = data["light"]
            base["lights"].append([*mul(place, at(*v[:3]))[:3], int(v[5]) << 16 | int(v[6]) << 8 | int(v[7]), v[3], v[4]])
        if "ajusta" in opts:
            return None
        if "confere" in opts:
            bad = conferir(data, full, hide, place)
            print("%s: segurar %.1f s, a cena toda %.2f s; batidas: %s" % (shop, data["hold"], total, " ".join("%s %.2f" % (b["kind"], b["t"]) for b in data["beats"])))
            print("\n".join("  ! " + b for b in bad) or "  tudo certo")
            return bad
        if film:
            first, last = (float(v) for v in opts.get("trecho", "0:%g" % total).split(":"))
            ask["times"] = [first + i / fps for i in range(int((last - first) * fps) + 1)]
            data = abertura.lune("roubo", ask, tmp)
        elif not times:
            ask["times"] = [total * (i + 0.5) / 12 for i in range(12)]
            data = abertura.lune("roubo", ask, tmp)
        extra = None
        if "cam" in opts:
            c = opts["cam"].split(":")
            extra = ([float(v) for v in c[0].split(",")], [float(v) for v in c[1].split(",")], float(c[2]) if len(c) > 2 else 60)
        frames = [frame_of(r, place, sizes, scale, extra) for r in data["rows"]]
        zone = min(range(1, 6), key=lambda n: abs((n - 1) * 200 + 160 - pos[0]))
        cena, filme = os.path.join(tmp, "cena.json"), os.path.join(tmp, "filme.json")
        front = -1 if pos[2] > 0 else 1
        with open(cena, "w", encoding="utf-8") as f:
            json.dump(base, f)
        with open(filme, "w", encoding="utf-8") as f:
            json.dump(dict(luz=dict(pos=[pos[0] + 8, place[1] + 4, pos[2] + front * 30], target=[pos[0], place[1] + 2, pos[2]], zone=zone), frames=frames), f)
        shots = os.path.join(tmp, "q")
        parts = min(int(opts.get("partes", 3)), len(frames))
        with turn():
            runs = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), cena, shots, "--tamanho=" + size, "--portas", shop + "=fechada", "--filme=%s:%d/%d" % (filme, i, parts)],
                                     cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(parts)]
            for r in runs:
                text = r.communicate()[0]
                if r.returncode or "erro" in text.lower():
                    print(text[-600:])
        names = sorted(os.listdir(shots))
        assert len(names) == len(frames), (len(names), len(frames))
        if "tarja" in opts:
            for n, r in zip(names, data["rows"]):
                bars(os.path.join(shots, n), max(0, min(1, r["t"] / 0.35, (total - r["t"]) / 0.35)) if film else 1)
        if film:
            target, wav = os.path.join(out, shop + ".mp4"), os.path.join(tmp, "som.wav")
            soundtrack(data["beats"], len(names) / fps, wav)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(shots, "q%04d.png"), "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", target], check=True)
            print(target, len(frames), "quadros")
            return
        from PIL import Image, ImageDraw
        cols = int(opts.get("colunas", 4))
        rows = (len(names) + cols - 1) // cols
        big = Image.new("RGB", (cols * w, rows * h))
        for i, (n, r) in enumerate(zip(names, data["rows"])):
            im = Image.open(os.path.join(shots, n)).convert("RGB")
            if "limpo" not in opts:
                ImageDraw.Draw(im).text((8, 6), "%.2f %s %.2f" % (r["t"], r["phase"], r["at"]), fill="white", stroke_width=2, stroke_fill="black", font_size=max(12, h // 24))
            else:
                im.save(os.path.join(out, "%s_%02d.png" % (shop, i)))
            big.paste(im, ((i % cols) * w, (i // cols) * h))
        big.thumbnail((2000, 2000))
        big.save(os.path.join(out, shop + ".jpg"), quality=88)
        print(os.path.join(out, shop + ".jpg"))


if __name__ == "__main__":
    main(sys.argv[1:])
