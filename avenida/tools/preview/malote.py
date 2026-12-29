#!/usr/bin/env python3
"""
Fotos e filme de estudo do malote nas costas (Shared/BagRules): o mapa da prévia, o ladrão da abertura e o saco com o balanço do jogo.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/malote.py mapa.json <pasta>             # a folha: malote.jpg (antes e depois, três tamanhos, de lado, de trás, correndo)
    python3 avenida/tools/preview/malote.py mapa.json <pasta> --filme     # o filme: malote.mp4
        [--so=antes,lado]  só as fotos (ou os trechos do filme) que começam assim   [--tamanho=640x480]  [--partes=3]  [--fps=24]

É ESTUDO DE COMPOSIÇÃO: a corrida é desenhada aqui (no jogo é a do Roblox) e a luz é a da prévia. As contas do saco, da mão e do corpo são as do
jogo. A prova é no Roblox (tools/smoke/malote_check.py).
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
import roubo  # noqa: E402

ROOT = abertura.ROOT
mul, place, part = abertura.mul, abertura.place, abertura.part
SPOT = (268.0, 0.0, 0.0)  # no meio da avenida, na Praia, ao sol
MODELS = os.path.join(ROOT, "avenida", "art", "blender", "out", "models.json")
AMOUNTS = dict(leve=60, medio=1500, pesado=40000)
SAY = dict(leve="R$ 60", medio="R$ 1.500", pesado="R$ 40 mil")
NOTE = 0.85 / 3.3  # a nota que escapa: o tamanho dela (BagLife) sobre o do modelo


def item(name):
    """O tamanho do item nas costas (Config.Carry.ItemBackSize) e o meio dele, para o malote.luau, e a escala do modelo."""
    with open(MODELS, encoding="utf-8") as f:
        row = next(m for m in json.load(f) if m["name"] == name)
    size = [b - a for a, b in zip(row["min"], row["max"])]
    k = 1.7 / max(size)
    return [v * k for v in size] + [(a + b) / 2 * k for a, b in zip(row["min"], row["max"])], k


def rope(a, b, thick=0.2, color="AA7434"):
    """Um pedaço de corda de a até b, com as pontas redondas."""
    d = [b[i] - a[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in d)) or 1
    x = [v / n for v in d]
    up = [0, 1, 0] if abs(x[1]) < 0.9 else [0, 0, 1]
    z = [x[1] * up[2] - x[2] * up[1], x[2] * up[0] - x[0] * up[2], x[0] * up[1] - x[1] * up[0]]
    m = math.sqrt(sum(v * v for v in z))
    z = [v / m for v in z]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    mid = [(a[i] + b[i]) / 2 for i in range(3)]
    turn = [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]]
    return [part(2, [*mid, *turn], (n, thick, thick), color)] + [part(0, [*p, 1, 0, 0, 0, 1, 0, 0, 0, 1], (thick, thick, thick), color) for p in (a, b)]


def frame(row, sizes, cam, model=None, scale=None):
    """Um quadro no mundo. cam = (de que lado, em graus em volta dele: 0 = de frente, -90 = do lado do saco; a distância; a altura; a altura do olhar; a lente)."""
    base = place(*SPOT)
    parts, _ = abertura.body(dict(who="Robber", bare=False), base, row["parts"], sizes)
    for c in row.get("cords") or []:
        a = mul(base, place(*c[:3]))[:3]
        parts += rope(a, mul(base, place(*c[3:6]))[:3]) if len(c) < 7 else [part(0, [*a, 1, 0, 0, 0, 1, 0, 0, 0, 1], (0.2 * c[6],) * 3, "AA7434")]
    models = [dict(name=model or "Malote", at=mul(base, row["bag"]), scale=scale or row["scale"], moves={})]
    for f in row.get("fire") or []:  # o fogo da mão quente (Shared/HotFire)
        models.append(dict(name="FogoSaco", at=mul(base, f[:12]), scale=f[12], moves={}))
    for n in row.get("notes") or []:
        models.append(dict(name="NotaChao", at=mul(base, n[:12]), scale=NOTE * max(0.02, 1 - n[12]), moves={}))
    around, far, high, look, fov = cam
    yaw = row["yaw"]
    a = math.radians(yaw + around)
    at = [SPOT[0] + row["root"][0], SPOT[1], SPOT[2] + row["root"][2]]
    lift = (row["root"][1] - row["stand"]) * 0.8
    pos = [at[0] - far * math.sin(a), at[1] + high + lift, at[2] - far * math.cos(a)]
    return dict(cam=[*pos, at[0], at[1] + look + lift, at[2], fov, 0], parts=parts, models=models, puffs=[], lights=[])


def near(source, tmp, reach):
    """O mapa só em volta do SPOT (a foto sai mais depressa)."""
    with open(source, encoding="utf-8") as f:
        base = json.load(f)
    base["parts"] = [p for p in base["parts"] if abs(p[1] - SPOT[0]) < reach + min(60, max(p[13:16]) / 2) and abs(p[3] - SPOT[2]) < reach + min(60, max(p[13:16]) / 2)]
    base["robbery"] = None
    base = roubo.near(base, SPOT[0], SPOT[2], reach)
    path = os.path.join(tmp, "perto.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(base, f)
    return path


def render(source, frames, shots, size, parts, tmp, reach):
    """Todos os quadros num mapa só (o jeito do filme do render.mjs). Devolve os arquivos, em ordem."""
    cena, filme = near(source, tmp, reach), os.path.join(tmp, "filme.json")
    light = dict(pos=[SPOT[0] - 14, 40, SPOT[2] - 20], target=[SPOT[0], 3, SPOT[2]], zone=2)
    with open(filme, "w", encoding="utf-8") as f:
        json.dump(dict(luz=light, frames=frames), f)
    parts = max(1, min(parts, len(frames)))
    with roubo.turn():
        runs = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), cena, shots, "--tamanho=" + size, "--filme=%s:%d/%d" % (filme, i, parts)],
                                 cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(parts)]
        for r in runs:
            text = r.communicate()[0]
            if r.returncode or "erro" in text.lower():
                print(text[-900:])
    names = [os.path.join(shots, n) for n in sorted(os.listdir(shots)) if n.startswith("q")]
    assert len(names) == len(frames), (len(names), len(frames))
    return names


# do lado do saco, que é o direito: ele corre para -X (giro 90) e a câmera fica do lado iluminado da rua
SIDE, BACK, FRONT, QUARTER = (-92, 10.5, 4.2, 2.9, 36), (180, 11, 5.4, 2.9, 36), (-28, 10.5, 3.8, 2.9, 36), (-138, 11, 5.6, 2.9, 36)


def stand():
    return [[-3, 0, 0, 0, 90, 0], [9, 0, 0, 0, 90, 0]]


def line(speed, stop=99.0, begin=-4.0, at=0.0, yaw=90, end=99.0):
    """Correndo reto (o giro 90 é para -X) desde begin; para em stop. Passa pelo meio em `at`."""
    a = math.radians(yaw)
    dx, dz = -math.sin(a), -math.cos(a)

    def spot(t):
        d = speed * (min(t, stop) - at)
        return [dx * d, 0, dz * d]
    rows = [[begin, *spot(begin), yaw, 1], [min(stop, end), *spot(min(stop, end)), yaw, 1]]
    if stop < end:
        rows += [[stop + 0.14, *spot(stop), yaw, 0], [end, *spot(stop), yaw, 0]]
    return rows


def bend(speed, begin, start, seconds, turn, end, yaw0=90, ahead=0.0):
    """Correndo reto e, em start, uma curva de `turn` graus em `seconds` e outra de volta. Em t = 0 ele está a `ahead` studs do meio."""
    a = math.radians(yaw0)
    x, z, yaw, t, rows, dt = math.sin(a) * (ahead - speed * begin), math.cos(a) * (ahead - speed * begin), yaw0, begin, [], 1 / 60
    while t <= end:
        rows.append([t, x, 0, z, yaw, 1])
        if start <= t < start + seconds:
            yaw += turn / seconds * dt
        elif start + seconds <= t < start + 2 * seconds:
            yaw -= turn / seconds * dt
        a = math.radians(yaw)
        x, z, t = x - math.sin(a) * speed * dt, z - math.cos(a) * speed * dt, t + dt
    return rows


def photos():
    """A folha: (nome, legenda, câmera, pedido, item), cinco por linha: o antes e os sustos, uma linha por tamanho e o item de vitrine."""
    rows = [("antes_lado", "ANTES, correndo", SIDE, dict(amount=1500, old=True, times=[0.0], path=line(16)), None),
            ("antes_tras", "ANTES, de trás", BACK, dict(amount=1500, old=True, times=[0.0], path=line(16)), None),
            ("curva", "AGORA: abre na curva", BACK, dict(amount=1500, times=[0.42], path=bend(18, -2, 0, 0.5, 95, 1, ahead=8)), None),
            ("para", "AGORA: parou de repente", SIDE, dict(amount=40000, times=[0.3], path=line(18, stop=0)), None),
            ("pulo", "AGORA: flutua no pulo", (-92, 13, 5.2, 4.4, 40), dict(amount=1500, times=[0.45], path=line(16, at=0.45), air=[0, 0.75, 6]), None)]
    for who, amount in AMOUNTS.items():
        rows.append(("lado_" + who, SAY[who] + ", parado", SIDE, dict(amount=amount, times=[1.0], path=stand()), None))
        rows.append(("tras_" + who, SAY[who] + ", de trás", BACK, dict(amount=amount, times=[1.0], path=stand()), None))
        rows.append(("frente_" + who, SAY[who] + ", a mão na corda", FRONT, dict(amount=amount, times=[1.0], path=stand()), None))
        rows.append(("corre_" + who, SAY[who] + ", correndo", SIDE, dict(amount=amount, times=[0.0], path=line(16)), None))
        rows.append(("fuga_" + who, SAY[who] + ", fugindo", QUARTER, dict(amount=amount, times=[0.0], path=line(16)), None))
    boia = "ItemBoiaFlamingo"
    rows.append(("item_fuga", "item de vitrine, fugindo", QUARTER, dict(amount=7200, times=[0.0], path=line(16)), boia))
    rows.append(("item_tras", "item, de trás", BACK, dict(amount=7200, times=[1.0], path=stand()), boia))
    rows.append(("item_frente", "item, uma mão em cada corda", FRONT, dict(amount=7200, times=[1.0], path=stand()), boia))
    rows.append(("item_prancha", "outro item, correndo", SIDE, dict(amount=7200, times=[0.0], path=line(16)), "ItemPrancha"))
    for step in range(1, 6):  # a mão quente: os cinco degraus do fogo
        rows.append((f"fogo{step}_tras", f"mão quente, degrau {step}", BACK, dict(amount=3500, times=[1.0], path=stand(), fire=step), None))
        rows.append((f"fogo{step}_fuga", f"degrau {step}, fugindo", QUARTER, dict(amount=3500, times=[0.0], path=line(16)[:], fire=step), None))
    rows.append(("fogo5_grande", "degrau 5, saco da Joalheria", BACK, dict(amount=40000, times=[1.0], path=stand(), fire=5), None))
    rows.append(("fogo3_item", "degrau 3, item de vitrine", QUARTER, dict(amount=7200, times=[0.0], path=line(16), fire=3), boia))
    rows.append(("notas", "corrida longa: escapam notas", (-112, 14, 5, 3.4, 40), dict(amount=40000, times=[2.5], path=line(16, at=2.5, end=9), notes=True), None))
    return rows


def takes():
    """O filme: (nome, legenda, câmera, segundos, pedido, item). O primeiro põe o antes e o depois lado a lado."""
    run = dict(amount=1500, path=line(16, stop=2.1, at=1.4, end=9))
    return [
        ("compara", "ANTES|AGORA", (-122, 10.6, 4.6, 2.9, 38), 3.4, run, None),
        ("leve", "roubo pequeno: saquinho leve", (-112, 10, 4.2, 2.9, 38), 2.6, dict(amount=60, path=line(17, stop=1.7, at=1.2, end=9)), None),
        ("curva", "o saco abre na curva", (180, 11.5, 5.8, 2.9, 40), 2.8, dict(amount=1500, path=bend(17, -3, 0.5, 0.6, 80, 4, ahead=34)), None),
        ("pesado", "Joalheria: enorme, dobra a pessoa e solta notas", (-118, 12, 4.8, 3.0, 40), 5.0, dict(amount=40000, path=line(16, stop=2.4, at=1.6, end=9), notes=True, hitch=[3.8]), None),
        ("pulo", "flutua no pulo e pesa na chegada", (-104, 13, 4.8, 3.2, 40), 2.0, dict(amount=8000, path=line(16, at=1), air=[0.35, 1.1, 5.5]), None),
        ("item", "item da vitrine: uma corda em cada ombro", (-150, 11, 5.4, 2.9, 38), 2.4, dict(amount=7200, path=line(16, stop=1.6, at=1, end=9)), "ItemBoiaFlamingo"),
    ]


def caption(im, text, size, x=12):
    from PIL import ImageDraw, ImageFont
    ImageDraw.Draw(im).text((x, 8), text, fill="white", stroke_width=3, stroke_fill="black", font=ImageFont.truetype("DejaVuSans-Bold.ttf", size))
    return im


def label(path, text, size):
    from PIL import Image
    return caption(Image.open(path).convert("RGB"), text, size)


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    source, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    film = "filme" in opts
    size = opts.get("tamanho", "960x540" if film else "640x480")
    high = int(size.split("x")[1])
    fps = float(opts.get("fps", 24))
    with open(os.path.join(HERE, "boneco_r15.json"), encoding="utf-8") as f:
        sizes = json.load(f)["parts"]
    os.makedirs(out, exist_ok=True)
    plans = [(n, say, cam, dict(ask, times=[i / fps for i in range(int(seconds * fps))]), thing) for n, say, cam, seconds, ask, thing in takes()] if film else photos()
    if "so" in opts:
        plans = [p for p in plans if p[0].startswith(tuple(opts["so"].split(",")))]
    pair = 0
    if plans[0][0] == "compara":  # os mesmos quadros duas vezes: o jeito de antes e o de agora
        name, _, cam, ask, thing = plans[0]
        plans, pair = [(name, "ANTES", cam, dict(ask, old=True), thing), (name, "AGORA", cam, ask, thing)] + plans[1:], len(ask["times"])
    asks, scales = [], []
    for _, _, _, ask, thing in plans:
        k = None
        if thing:
            ask["item"], k = item(thing)
        asks.append(ask)
        scales.append(k)
    with tempfile.TemporaryDirectory() as tmp:
        data = abertura.lune("malote", asks, tmp)
        frames, says = [], []
        for (name, say, cam, _, thing), rows, k in zip(plans, data, scales):
            yaw = rows[0]["yaw"]
            for row in rows:
                yaw += (((row["yaw"] - yaw) + 180) % 360 - 180) * (0.12 if film else 1)  # a câmera chega depois na curva
                frames.append(frame(dict(row, yaw=yaw), sizes, cam, thing, k))
                says.append(say)
            if not film:
                print("%-16s mão a %.2f da corda, balanço %s" % (name, rows[0].get("grip") or 0, [round(v, 2) for v in rows[0].get("swung") or []]))
        names = render(source, frames, os.path.join(tmp, "q"), size, int(opts.get("partes", 3)), tmp, 85)
        if film:
            pictures = [label(n, say, max(16, high // 18)) for n, say in zip(names, says)]
            if pair:  # cada um na sua metade da tela
                from PIL import Image
                wide = pictures[0].width // 2
                for i in range(pair):
                    both = Image.new("RGB", pictures[i].size, "white")
                    for k, side in enumerate((i, pair + i)):
                        half = Image.open(names[side]).convert("RGB").crop((wide // 2, 0, wide // 2 + wide - 2 * (k == 0), high))
                        both.paste(half, (k * wide, 0))
                    pictures[pair + i] = caption(caption(both, "ANTES", max(16, high // 18), 12), "AGORA", max(16, high // 18), wide + 12)
                pictures = pictures[pair:]
            for old in names:
                os.remove(old)
            for i, picture in enumerate(pictures):
                picture.save(os.path.join(tmp, "q", "q%04d.png" % i))
            target = os.path.join(out, "malote.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(tmp, "q", "q%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                            "-movflags", "+faststart", target], check=True)
            print(target, len(pictures), "quadros")
            return
        from PIL import Image
        ims = [label(n, say, max(14, high // 18)) for n, say in zip(names, says)]
        cols = int(opts.get("colunas", 5))
        w, h = ims[0].size
        big = Image.new("RGB", (cols * w, h * ((len(ims) + cols - 1) // cols)), "white")
        for i, im in enumerate(ims):
            big.paste(im, ((i % cols) * w, (i // cols) * h))
        big.thumbnail((2400, 4000))
        big.save(os.path.join(out, "malote.jpg"), quality=88)
        print(os.path.join(out, "malote.jpg"), len(ims), "fotos")


if __name__ == "__main__":
    main(sys.argv[1:])
