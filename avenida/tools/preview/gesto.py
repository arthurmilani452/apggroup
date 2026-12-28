#!/usr/bin/env python3
"""
Fotos e filme de estudo do gesto de quem está com o dedo num botão (Shared/RobGestures), com o código do jogo de verdade (gesto.luau, telamaos.luau).

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx mapa.json
    python3 avenida/tools/preview/gesto.py mapa.json <pasta> <lugar> [segundo ...]     a folha: uma linha por câmera, um instante por coluna (0 = apertou)
    python3 avenida/tools/preview/gesto.py mapa.json <pasta> --filme=<nome> <lugar> ... [--antes=<commit>]   o filme desses lugares, um depois do outro, com o
        som; --antes = cada lugar dividido em dois: o jogo daquele commit de um lado e o de agora do outro
    lugares: os do PLACES, aqui embaixo
    opções: --cam=<nome>[,<nome>...] (as do CAMS) ou x,y,z:x,y,z[:lente] no quadro do lugar (mais de uma: separadas por ;); --estudio = só o chão e a coisa (rápido); --outro = visto por
        outra pessoa; --antes=<commit> na folha = o jogo daquele commit; --tamanho=640x480; --fps=30; --partes=3; --limpo = cada foto sozinha, sem o relógio

É ESTUDO: o boneco é de peças redondas (no jogo é o avatar de quem joga), a luz é a da prévia, a poeira e o brilho são discos no lugar das partículas. O
relógio, a rede e o dedo são de mentira; os gestos, as contas e o tempo são os do jogo. A prova é no Roblox.
"""
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abertura  # noqa: E402  o boneco é o mesmo da cena de abertura
import casa  # noqa: E402  o salão da casa
import roubo  # noqa: E402

HERE, ROOT, mul, place = abertura.HERE, abertura.ROOT, abertura.mul, abertura.place
SCREEN = "avenida/src/StarterPlayer/StarterPlayerScripts/"
GAME = "avenida/src/ServerScriptService/Game/"
OLD = [SCREEN + n for n in ("RobberyFX", "RobStage", "BodyAnim", "PromptFilter")] + [GAME + n for n in ("Shops", "Loot")]  # o que o conserto mudou

# de onde se olha, no quadro do lugar (o ponto da coisa no chão; +Z = para o lado da pessoa): { de onde, para onde, lente }
CAMS = dict(
    tras=((3.0, 7.4, 12.4), (0, 3.3, 0.6), 40),  # como a câmera do jogo: de cima e de trás da pessoa
    lado=((-9.2, 4.8, 3.4), (0, 3.0, 0.9), 42),
    outro=((9.2, 4.8, 3.4), (0, 3.0, 0.9), 42),
    perto=((-5.6, 4.8, 7.0), (0.2, 3.2, 0.7), 46),
)

# cada lugar: chave, segurar e tamanho = os do botão no jogo; em = o meio da peça dele no quadro do lugar; pessoa = x, z e giro (0 = olhando para -Z);
# mundo(mapa) = o mapa da foto e onde o quadro do lugar fica nele; camera = a do filme; peças = os modelos parados { nome, x, y, z, giro, escala }; titulo = o nome no filme
PLACES = dict(
    cofre=dict(titulo="COFRE DA CASA", chave="PROMPT_STEAL", segurar=3, tamanho=[6.72, 6.3, 5.04], em=place(0, 3.885, -2.52), pessoa=[0.5, 2.4, 4], depois=1.7, segue=["GrabCash", 1.5],
               pecas=[("Cofre", 0, 3.885, -2.52, 0, 2.1)], mundo="salao", porta=True, roda=[1.37, 0.1, 2.5], camera=((7.4, 6.6, 8.2), (0.2, 3.5, 0), 44)),
    porta=dict(titulo="PORTA COM DECODIFICADOR", chave="PROMPT_DECODER", segurar=1, tamanho=[4, 6, 0.4], em=place(0, 3.4, -0.2), pessoa=[0.4, 2.7, 4], depois=1.2, pecas=[("Porta", 0, 3.4, -0.2, 0, 1)], mundo="terreno", camera=((3.2, 6.6, 7.2), (0, 3.6, 0.6), 48)),
    malote=dict(titulo="MALOTE NO CHÃO", chave="PROMPT_PICKUP", segurar=0.5, tamanho=[1.4, 1.7, 0.9], em=place(0, 0.95, 0), pessoa=[0.3, 2.6, 6], depois=1.4, leva=True, pecas=[("Malote", 0, 0.9, 0, 20, 1)], mundo="rua", camera=((-6.5, 3.6, -4.5), (0.2, 2.6, 1.2), 44)),
    caixa=dict(titulo="CAIXA, ANDANDO", chave="PROMPT_ROB", loja="Pastelaria", tamanho=[6, 4.4, 3.2], em=place(0, 3.2, -1.6), pessoa=[-3.4, 2.4, -20], anda=[1.7, 0], depois=1.0, mundo="caixa", pecas=[], camera=((-8.5, 7.5, 12.5), (0.4, 4.1, -0.6), 50)),
    meucofre=dict(titulo="MEU COFRE", chave="PROMPT_COLLECT", segurar=0.5, tamanho=[6.72, 6.3, 5.04], em=place(0, 3.885, -2.52), pessoa=[0.5, 2.4, 4], depois=1.7, segue=["GrabCash", 1.5],
                  pecas=[("Cofre", 0, 3.885, -2.52, 0, 2.1)], mundo="salao", porta=True, roda=[1.37, 0.1, 2.5]),
    museu=dict(titulo="MÁSCARA DO MUSEU", chave="PROMPT_MUSEUM", segurar=1, tamanho=[3.6, 5.3, 3.6], em=place(0, 2.65, -1.8), pessoa=[0.3, 2.4, 4], depois=0.6, pecas=[], mundo="estudio"),
    banco=dict(titulo="PORTA DO BANCO", chave="PROMPT_COFRAO", segurar=1.2, tamanho=[1, 1, 1], em=place(0, 3.6, 2.4, 0, 180), pessoa=[0.6, 4.6, 6], depois=0.6, pecas=[], mundo="estudio", bloco=[14, 12, 1, 0, 6, -0.5]),
    presente=dict(titulo="PRESENTE", chave="NATAL_PROMPT", segurar=0.5, tamanho=[1, 1, 1], em=place(0, 3.0, -0.5), solto=True, pessoa=[0.3, 2.2, 4], depois=0.7, pecas=[], mundo="estudio"),
    praca=dict(titulo="PRESENTE DA PRAÇA", chave="PLAZA_PROMPT", segurar=0.5, tamanho=[1, 1, 1], em=place(0, 1.6, -0.5), solto=True, pessoa=[0.3, 2.2, 4], depois=0.7, pecas=[], mundo="estudio"),
    senha=dict(titulo="SENHA DO DIA", chave="PROMPT_CODE", segurar=0.3, tamanho=[1, 1, 1], em=place(0, 3.4, -0.5), solto=True, pessoa=[0.3, 2.2, 4], depois=0.5, pecas=[], mundo="estudio"),
    roda=dict(titulo="RODA-GIGANTE", chave="PROMPT_WHEEL", segurar=0.35, tamanho=[1, 1, 1], em=place(0, 2.5, -0.5), pessoa=[0.3, 2.2, 4], depois=0.6, pecas=[], mundo="estudio", bloco=[0, 0, 0, 0, 0, 0]),
    comum=dict(titulo="VITRINE COMUM", chave="PROMPT_GRAB", loja="Pastelaria", raridade="Comum", tamanho=[1, 1, 1], em=place(0, 4, -1.9), pessoa=[-1.2, 1.6, 4], anda=[0.9, 0], depois=1, pecas=[], mundo="estudio", bloco=[3.8, 5.2, 3.8, 0, 6.6, -1.9]),
    raro=dict(titulo="VITRINE RARA", chave="PROMPT_GRAB", loja="Pastelaria", raridade="Raro", tamanho=[1, 1, 1], em=place(0, 4, -1.9), pessoa=[-1.2, 1.6, 4], anda=[0.7, 0], depois=1, pecas=[], mundo="estudio", bloco=[3.8, 5.2, 3.8, 0, 6.6, -1.9]),
    epico=dict(titulo="VITRINE ÉPICA", chave="PROMPT_GRAB", loja="Pastelaria", raridade="Epico", tamanho=[1, 1, 1], em=place(0, 4, -1.9), pessoa=[-1.4, 1.6, 4], anda=[0.6, 0], depois=1, pecas=[], mundo="estudio", bloco=[3.8, 5.2, 3.8, 0, 6.6, -1.9]),
    novo=dict(titulo="LUGAR NOVO", chave="PROMPT_QUE_NAO_EXISTE", segurar=2, tamanho=[3, 3.6, 3], em=place(0, 1.8, -1.5), pessoa=[0.4, 2.4, 4], depois=0.5, pecas=[], mundo="estudio"),
)


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ onde a foto é tirada

def empty(base):
    """O mapa sem nada: só o céu e a luz."""
    return {k: (v if k in ("lighting", "zones", "marks", "weather") else [] if isinstance(v, list) else None if k in ("terrain", "life") else v) for k, v in base.items()}


def studio(base, spec):
    """O chão liso e a coisa: um bloco do tamanho dela, ou o modelo."""
    out = empty(base)
    out["parts"] = [[1, *place(0, -0.5, 0), 60, 1, 60, 0xB9C3D6, "SmoothPlastic", 0, 1]]
    size, at, still = spec["tamanho"], spec["em"], []
    if spec.get("bloco"):
        w, h, d, x, y, z = spec["bloco"]
        if w:
            glass = y - h / 2 > 0.5  # o vidro, com o pedestal embaixo
            still.append([5, *place(x, y, z), w, h, d, 0x9FD4F8 if glass else 0x9FB4D8, "SmoothPlastic", 0.6 if glass else 0, 0 if glass else 1, 0.1])
            if glass:
                still.append([5, *place(x, (y - h / 2) / 2, z), w + 0.5, y - h / 2, d + 0.5, 0x5B4A8A, "SmoothPlastic", 0, 1, 0.2])
    elif not spec["pecas"]:
        still.append([5, *at, *size, 0x9FB4D8, "SmoothPlastic", 0, 1, 0.15])
    return out, place(0, 0, 0), dict(zone=1, parado=still)


def world(base, spec):
    """O mapa em volta do lugar e onde o quadro do lugar fica nele."""
    kind = spec["mundo"]
    if kind == "terreno":  # a porta da casa do terreno 4 (o Sobrado), que olha para a praça
        plot = next(p for p in base["marks"]["plots"] if p["name"] == "Plot4")
        door = min((s for s in base["swaps"] if s["name"] == "Porta"), key=lambda s: math.dist(s["pos"][::2], plot["pos"][::2]))
        at = mul(place(door["pos"][0], plot["pos"][1] + 0.02, door["pos"][2], 0, door["yaw"]), place(0, 0, 0.2))
        out = roubo.near(dict(base), at[0], at[2], 90)
        out["parts"] = [p for p in base["parts"] if abs(p[1] - at[0]) < 90 + max(p[13:16]) / 2 and abs(p[3] - at[2]) < 90 + max(p[13:16]) / 2]
        spec["em"] = place(0, door["pos"][1] - at[1], -0.2)
        spec["pecas"] = []
        return out, at, dict(zone=1)
    if kind == "rua":  # a calçada da primeira zona
        at = place(152, 0.22, 22, 0, 200)
        out = roubo.near(dict(base), at[0], at[2], 110)
        out["parts"] = [p for p in base["parts"] if abs(p[1] - at[0]) < 110 + max(p[13:16]) / 2 and abs(p[3] - at[2]) < 110 + max(p[13:16]) / 2]
        return out, at, dict(zone=1)
    if kind == "caixa":  # o caixa da Pastelaria, com o balcão
        info = base["robbery"]["shops"][spec["loja"]]
        pos, size = info["register"]["pos"], info["register"]["size"]
        out = roubo.near(dict(base), pos[0], pos[2], 62)
        out["parts"] = [p for p in base["parts"] if abs(p[1] - pos[0]) < 62 + min(60, max(p[13:16]) / 2) and abs(p[3] - pos[2]) < 62 + min(60, max(p[13:16]) / 2)]
        hidden = [base["parts"][i] for i in info["hide"]]
        out["parts"] = [p for p in out["parts"] if not any(p is h for h in hidden)]
        out["robbery"] = None
        side = 1 if pos[2] > 0 else -1
        at = place(pos[0], roubo.FLOOR, pos[2] - side * size[2] / 2, 0, 180 if pos[2] > 0 else 0)
        spec["tamanho"], spec["em"] = size, place(0, pos[1] - roubo.FLOOR, -size[2] / 2)
        scale = max(size[0], size[2]) / 4
        spec["caixa"] = [0, pos[1] - roubo.FLOOR - size[1] / 2 + 1.1 * scale, -size[2] / 2 - 0.045 * scale, scale]
        lamp = mul(at, place(-4, 9, 12))  # a prévia deixa o salão da loja mais escuro que o jogo: uma luz do lado de cá do balcão
        return out, at, dict(zone=1, luzes=[[*lamp[:3], 0xFFE9C4, 34, 1.6]])
    if kind == "salao":  # o salão de dentro da casa, com o cofre grande
        return None, None, None
    return studio(base, spec)


def house(base, tmp, level=2):
    """O salão da casa de outra pessoa, de madrugada (casa.py): o mapa da foto, os modelos do quadro e onde o quadro do cofre fica nele."""
    opts = dict(kind="Raid", level=level, model=True, lang="pt", back=True, w=960, h=540)
    ask = dict(kind="Raid", time=1.1, first=False, back=12.5, level=level, neon=casa.neon(level), times=[5], w=960, h=540, locks=1)
    ask["from"] = [2.4, 7.5]
    data = abertura.lune("casa", ask, tmp)
    scene = casa.scene_of(base, data, opts)
    swaps, parts, lights = casa.dress(data, [], level, True, 1, False, True)
    dim = data["fixed"]["inside"]["Raid"]["Dim"]
    lights = [[*v[:5], v[5] * dim] for v in lights] + [[-20, 15, -36, 0xFF2C28, 40, 1.0], [20, 15, -14, 0xFF2C28, 40, 0.8]]
    L = data["fixed"]["layout"]
    top = L["Stage"]["Top"]
    fixed = [s for s in swaps if s["name"] != "Cofre"]
    scene["swaps"], scene["parts"] = fixed, scene["parts"] + parts
    clock = str(data["fixed"]["inside"]["Raid"]["Clock"])
    lights.append([L["Vault"]["X"] + 3, top + 9, L["Vault"]["Z"] + 12, 0xCFE0FF, 30, 1.5])  # a prévia deixa o salão mais escuro que o jogo: uma luz do lado de cá
    return scene, place(L["Vault"]["X"], top, L["Vault"]["Z"] + 2.52), dict(zone=1, luzes=lights, hora=clock, lanterna=data["fixed"]["scene"]["Torch"])


# ------------------------------------------------------------------ um quadro

def shape_of(name):
    return casa.facts(name)


def puff_rows(f, at):
    """A baforada (FX.Puff) em discos: saem do ponto, abrem no leque e somem."""
    out = []
    for n, p in enumerate(f["baforadas"]):
        age, life = p["t"], p["vida"]
        u = age / life
        rnd = random.Random(n * 7 + int(p["conta"]))
        for _ in range(max(3, round(p["conta"] * min(1, p["parte"])))):
            a, b = math.radians(p["abre"]) * (rnd.random() - 0.5) * 2, math.radians(p["abre"]) * (rnd.random() - 0.5) * 2
            far = p["vai"] * (0.5 + 0.5 * rnd.random()) * (1 - math.exp(-3 * age)) / 3
            spot = mul(mul(at, p["em"]), place(far * math.sin(a), far * math.sin(b), -far * math.cos(a) * math.cos(b)))[:3]
            size = p["tamanho"][0] + (p["tamanho"][1] - p["tamanho"][0]) * u
            alpha = (1 - p["alfa"]) * (1 - u)
            if size > 0.03 and alpha > 0.02:
                out.append(dict(at=spot, size=size * (1.5 if p["brilho"] >= 1 else 1), color="%02X%02X%02X" % tuple(int(c) for c in p["cor"]), alpha=min(1, alpha), glow=p["brilho"] >= 1))
    return out


def frame_of(f, at, spec, sizes, cam, info):
    limbs = {k: mul(at, v) for k, v in f["corpo"].items()}
    parts, torso = abertura.body(dict(who="Robber", bare=False), place(0, 0, 0), limbs, sizes)
    parts += info.get("parado") or []
    for shape, cf, size, color, material, alpha in f["pecas"]:
        parts.append([shape, *mul(at, cf), *size, int(color, 16), material, alpha, 0 if material == "Neon" else 1])
    models = [dict(name=m["nome"], at=mul(at, m["em"]), scale=m["escala"], moves={}) for m in f["modelos"]]
    taken = f["costas"] or (spec.get("leva") and f["t"] > spec["segurar"] + 0.1)
    for name, x, y, z, yaw, scale in spec["pecas"]:
        if not (spec.get("leva") and name == "Malote" and taken):
            moves = {k: place(0, 0, 0) for k in ("Door", "Bolt", "Wheel")} if spec.get("porta") else {}
            if spec.get("porta") and f["t"] > spec["segurar"] + 0.12:  # a porta do cofre se abre na dobradiça da esquerda (VaultCam)
                u = min(1, (f["t"] - spec["segurar"] - 0.12) / 0.3)
                hinge = mul(mul(place(-1.35, 0, 1.0), place(0, 0, 0, 0, -105 * u * (2 - u))), place(1.35, 0, -1.0))
                moves = {k: hinge for k in moves}
            elif f.get("roda"):
                cx, cy = spec["roda"][0] / scale, spec["roda"][1] / scale
                moves["Wheel"] = mul(place(cx, cy, 0, 0, 0, f["roda"]), place(-cx, -cy, 0))
            models.append(dict(name=name, at=mul(at, place(x, y, z, 0, yaw)), scale=scale, moves=moves))
    if spec.get("caixa"):  # a gaveta do caixa, como no RobberyFX (DrawerOut e Holding.DrawerTime)
        x, y, z, scale = spec["caixa"]
        u = min(1, max(0, f["t"] - 0.1) / 0.25) if f.get("cheio") is not None else 0
        models.append(dict(name="Caixa", at=mul(at, place(x, y, z, 0, 180)), scale=scale, moves={"Gaveta": [0, 0, -0.8 * u]}))
    if f["costas"]:
        models.append(dict(name="Malote", at=mul(torso, place(0, -0.1, 1.05)), scale=1, moves={}))
    p, q, fov = cam
    lights = [list(v) for v in info.get("luzes") or []]
    if info.get("lanterna"):  # a lanterna de quem invade (HomeInside.Lantern): na mão ou, com as duas mãos ocupadas, na boca
        T = info["lanterna"]
        busy = f["mao"]
        root = mul(at, f["corpo"]["HumanoidRootPart"])
        turn = [0, 0, 0, *mul([0, 0, 0, *root[3:]], [0, 0, 0, *casa.angles(-T["Tilt"], 0, 0)])[3:]]
        hold = mul(limbs["Head"], place(0, -0.24, -0.5)) if busy else limbs["RightHand"]
        hand = [*hold[:3], *(hold[3:] if busy else turn[3:])]
        long = T["Body"][1]
        parts.append(abertura.part(2, mul(hand, place(0, 0, -long * 0.2, 0, 90)), (long, T["Body"][0], T["Body"][0]), "2B2F4A"))
        parts.append(abertura.part(2, mul(hand, place(0, 0, -long * 0.72, 0, 90)), (T["Glass"][1], T["Glass"][0], T["Glass"][0]), casa.rgb(T["Color"]), "Neon", 0, 0))
        glow = mul(hand, place(0, 0, -long - 1.6))
        lights.append([*glow[:3], int(casa.rgb(T["Color"]), 16), 13, 1.5])
    return dict(cam=[*mul(at, place(*p))[:3], *mul(at, place(*q))[:3], fov, 0], parts=parts, models=models, puffs=puff_rows(f, at), lights=lights)


def digits(path, f, frame, at, cam):
    """Os números verdes do aparelho (um BillboardGui no jogo), por cima da foto."""
    if not f["numeros"]:
        return
    photo = Image.open(path).convert("RGB")
    draw = ImageDraw.Draw(photo)
    view = dict(pos=frame["cam"][:3], look=frame["cam"][3:6], fov=frame["cam"][6])
    for cf, text, alpha in f["numeros"]:
        spot = mul(at, cf)[:3]
        x, y = abertura.project(photo, view, spot)
        size = photo.size[1] * 0.9 / (2 * math.dist(view["pos"], spot) * math.tan(math.radians(view["fov"] / 2)))
        if alpha < 0.85:
            abertura.word(draw, text, x, y, max(9, size), fill="#5BFF9A")
    photo.save(path)


def render(scene, frames, at, tmp, size, info, parts, tag="q"):
    cena, filme, shots = (os.path.join(tmp, tag + n) for n in ("_cena.json", "_filme.json", ""))
    with open(cena, "w", encoding="utf-8") as f:
        json.dump(scene, f)
    front = mul(at, place(6, 6, 30))
    lit = dict(pos=front[:3], target=mul(at, place(0, 2, 0))[:3], zone=info["zone"])
    with open(filme, "w", encoding="utf-8") as f:
        json.dump(dict(luz=lit, frames=frames), f)
    n = min(parts, len(frames))
    more = ["--clock=" + info["hora"]] if info.get("hora") else []
    with roubo.turn():
        runs = [subprocess.Popen(["nice", "node", os.path.join(HERE, "render.mjs"), cena, shots, "--tamanho=" + size, *more, "--filme=%s:%d/%d" % (filme, i, n)],
                                 cwd=os.path.join(ROOT, "avenida"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i in range(n)]
        for r in runs:
            text = r.communicate()[0]
            if r.returncode or "erro" in text.lower():
                print(text[-600:])
    os.remove(cena)
    os.remove(filme)
    names = sorted(os.listdir(shots))
    assert len(names) == len(frames), (len(names), len(frames))
    return [os.path.join(shots, n) for n in names]


# ------------------------------------------------------------------ a folha e o filme

def old_code(commit, tmp):
    folder = os.path.join(tmp, "antes")
    os.makedirs(folder, exist_ok=True)
    for path in OLD:
        text = subprocess.run(["git", "show", "%s:%s.luau" % (commit, path)], cwd=ROOT, check=True, capture_output=True, text=True).stdout
        with open(os.path.join(folder, os.path.basename(path) + ".luau"), "w", encoding="utf-8") as f:
            f.write(text)
    return folder


def ask_of(spec):
    keys = ("chave", "segurar", "raridade", "loja", "tamanho", "em", "solto", "pessoa", "anda", "depois", "solta", "leva", "segue", "paredes", "roda")
    return dict({k: spec[k] for k in keys if k in spec}, espera=spec.get("espera", 0.3))


def hold_of(rows):
    """Quanto se segura, pelo que foi gravado."""
    return next(f["t"] / f["cheio"] for f in reversed(rows) if f.get("cheio"))


def views(text):
    out = []
    for name in re.split(r";|,(?=[a-z])", text):
        if name in CAMS:
            out.append((name, CAMS[name]))
        else:
            c = name.split(":")
            out.append((name, ([float(v) for v in c[0].split(",")], [float(v) for v in c[1].split(",")], float(c[2]) if len(c) > 2 else 50)))
    return out


def stage(base, name, opts, tmp):
    """O lugar montado: o mapa da foto, o quadro dele e o resto."""
    spec = json.loads(json.dumps(PLACES[name]))
    if "estudio" in opts or spec["mundo"] == "estudio":
        scene, at, info = studio(base, spec)
    elif spec["mundo"] == "salao":
        scene, at, info = house(base, tmp)
    else:
        scene, at, info = world(base, spec)
    return spec, scene, at, info


def sheet(base, folder, name, times, opts, tmp, sizes):
    spec, scene, at, info = stage(base, name, opts, tmp)
    ask = dict(fps=60, outro="outro" in opts, lugares=[ask_of(spec)])
    if opts.get("antes"):
        ask["antes"] = old_code(opts["antes"], tmp)
    rows = abertura.lune("gesto", ask, tmp)[0]
    if not times:
        last = rows[-1]["t"]
        times = [last * i / 9 for i in range(10)]
    picked = [min(rows, key=lambda r: abs(r["t"] - t)) for t in times]
    cams = views(opts.get("cam", "tras,lado"))
    size = opts.get("tamanho", "480x400")
    w, h = map(int, size.split("x"))
    frames = [frame_of(f, at, spec, sizes, cam, info) for _, cam in cams for f in picked]
    files = render(scene, frames, at, tmp, size, info, int(opts.get("partes", 2)))
    cols = int(opts.get("colunas", len(picked)))
    lines = (len(picked) + cols - 1) // cols
    big = Image.new("RGB", (cols * w, lines * len(cams) * h))
    for i, path in enumerate(files):
        f = picked[i % len(picked)]
        digits(path, f, frames[i], at, None)
        im = Image.open(path).convert("RGB")
        if "limpo" in opts:
            im.save(os.path.join(folder, "%s_%02d.png" % (name, i)))
        else:
            ImageDraw.Draw(im).text((6, 4), "%.2f%s" % (f["t"], "" if f.get("cheio") is None else "  %d%%" % (100 * f["cheio"])), fill="white", stroke_width=2, stroke_fill="black", font_size=max(12, h // 20))
        k, c = i % len(picked), i // len(picked)
        big.paste(im, ((k % cols) * w, (c * lines + k // cols) * h))
    big.thumbnail((2400, 2400))
    target = os.path.join(folder, name + (opts.get("antes") and "_antes" or "") + ".jpg")
    big.save(target, quality=86)
    print(target)


def bar(photo, f, spec, label, title, fresh):
    """O que explica o filme: ANTES ou AGORA, o nome do lugar e o botão enchendo (o do jogo é outro: aqui é só o relógio do dedo)."""
    draw = ImageDraw.Draw(photo)
    w, h = photo.size
    abertura.word(draw, label, w / 2, h * 0.075, h * 0.085, fill="#FFD23E" if fresh else "#FFFFFF")
    if title:
        abertura.word(draw, title, w / 2, h * 0.94, h * 0.052)
    x0, x1, y = w * 0.24, w * 0.76, h * 0.865
    draw.rounded_rectangle((x0 - 4, y - 11, x1 + 4, y + 11), 11, fill="#14102A")
    u = f.get("cheio")
    full = u if u is not None else (1 if f["t"] > spec["segurar"] - 0.05 else 0)
    if full > 0.02:
        draw.rounded_rectangle((x0, y - 7, x0 + (x1 - x0) * min(1, full), y + 7), 7, fill="#3DE07C" if u is not None or f["t"] > 0 else "#888")
    return photo


def film(base, folder, names, opts, tmp, sizes):
    fps = 60 // max(1, int(60 / int(opts.get("fps", 30)) + 0.5)) # o mundo de mentira anda a 60: só os divisores dele passam na velocidade do jogo (30, 20, 15)
    size = opts.get("tamanho", "640x720")
    w, h = map(int, size.split("x"))
    done = os.path.join(tmp, "pronto")
    os.makedirs(done, exist_ok=True)
    old = old_code(opts["antes"], tmp) if opts.get("antes") else None
    n, beats = 0, []
    for name in names:
        spec, scene, at, info = stage(base, name, opts, tmp)
        sides = [("ANTES", old, False), ("AGORA", None, True)] if old else [(None, None, True)]
        shots, asked = [], ask_of(dict(spec, espera=0.5)) # os dois lados com o mesmo pedido: o tempo de segurar de cada um é o do jogo dele
        for label, code, fresh in sides:
            ask = dict(fps=fps, lugares=[asked])
            if code:
                ask["antes"] = code
            rows = abertura.lune("gesto", ask, tmp)[0]
            spec["segurar"] = hold_of(rows)
            cam = views(opts["cam"])[0][1] if "cam" in opts else spec.get("camera") or CAMS["perto"]
            frames = [frame_of(f, at, spec, sizes, cam, info) for f in rows]
            files = render(scene, frames, at, tmp, size, info, int(opts.get("partes", 3)), "%s%d" % (name, fresh))
            shots.append((rows, frames, files, label, fresh))
            if fresh:
                start = n / fps
                for i, f in enumerate(rows):
                    beats += [dict(t=start + i / fps, sounds=[(s, 0.6, 1)]) for s in f["sons"]]
        for i in range(min(len(s[0]) for s in shots)):
            photo = Image.new("RGB", (w * len(shots) + 6 * (len(shots) - 1), h), "#14102A")
            for k, (rows, frames, files, label, fresh) in enumerate(shots):
                digits(files[i], rows[i], frames[i], at, None)
                one = bar(Image.open(files[i]).convert("RGB"), rows[i], spec, label or "", spec["titulo"], fresh)
                photo.paste(one, (k * (w + 6), 0))
            photo.save(os.path.join(done, "%05d.png" % n))
            n += 1
        for _, _, files, _, _ in shots:
            for path in files:
                os.remove(path)
    target, wav = os.path.join(folder, opts["filme"] + ".mp4"), os.path.join(tmp, "som.wav")
    sound = []
    if beats:
        roubo.soundtrack(beats, n / fps, wav)
        sound = ["-i", wav, "-c:a", "aac", "-b:a", "160k"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(done, "%05d.png"), *sound[:2], "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "20", *sound[2:], "-movflags", "+faststart", target], check=True)
    print(target, n, "quadros")


def main(args):
    opts = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else "1") for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    base, folder = read(args[0]), os.path.abspath(args[1])
    os.makedirs(folder, exist_ok=True)
    sizes = read(os.path.join(HERE, "boneco_r15.json"))["parts"]
    with tempfile.TemporaryDirectory(dir=opts.get("tmp")) as tmp:
        if "filme" in opts:
            film(base, folder, args[2:], opts, tmp, sizes)
        else:
            sheet(base, folder, args[2], [float(v) for v in args[3:]], opts, tmp, sizes)


if __name__ == "__main__":
    main(sys.argv[1:])
