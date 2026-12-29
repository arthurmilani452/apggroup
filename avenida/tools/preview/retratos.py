"""Os retratos dos 30 níveis da base para a janela MINHA BASE (art/kit/toy_niveis.png; BasePanel.Offset): cada quadro tem 170 px, 6 por linha, a base em pé na
beirada de baixo. É a prévia de verdade (plots.luau: a casa, o prédio, o muro e o portão do nível) sem o céu e o resto do mapa, com o muro encolhido em volta
da casa, para caber no quadro.

Rodar, da raiz da cópia: python3 avenida/tools/preview/retratos.py <pasta de trabalho>   (uns 2 minutos; com 0 a 4 no fim, só uma parte)"""
import json
import math
import os
import re
import subprocess
import sys

from PIL import Image, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, "..", ".."))
PLACE = os.path.join(AVENIDA, "place", "AvenidaDoAssalto.rbxlx")
LEVELS, CELL, COLS = 30, 170, 6
PLOTS = [(0, 160), (-80, 139), (-139, 80), (-160, 0), (-139, -80), (-80, -139), (0, -160)]
KEEP = re.compile(r"^Plot\d/Built/(Casa\d|Tower/|Portaria/|Fence/|Gate/|Porta$)")
FLOORS = (4, 7, 11, 15, 19, 23, 27)  # o nível em que nasce cada andar (Shared/LevelBook.Ores)
SMALL, FRONT, SIDE, APART = 0.58, 5.5, 0.46, 6000  # o tamanho do muro, até onde vem a frente dele, o lado da câmera e a distância entre as bases


def scene(path, levels):
    """A cena só com as bases, todas viradas para +Z e longe umas das outras."""
    subprocess.run([sys.executable, os.path.join(HERE, "export.py"), PLACE, path, "--niveis=" + ",".join(map(str, levels))], check=True, stdout=subprocess.DEVNULL)
    data = json.load(open(path, encoding="utf-8"))
    data["swaps"] = [s for s in data["swaps"] if KEEP.match(s["model"])]
    for name in ("parts", "lights", "texts", "glows", "checker", "textures", "pictures", "pools", "marks", "sirens"):
        data[name] = type(data[name])()
    for name in ("life", "pedestrians", "critters", "closed", "alarms", "posts", "robbery", "cull", "loose"):
        data[name] = {}
    data.pop("terrain", None)
    for s in data["swaps"]:
        s.pop("moves", None)  # nenhum portão arrombado: um dos terrenos da prévia está sendo invadido
        i = int(s["model"][4]) - 1
        x, z = PLOTS[i]
        r = math.hypot(x, z)
        fx, fz = -x / r, -z / r
        dx, dz = s["pos"][0] - x, s["pos"][2] - z
        lx, lz = dx * fz - dz * fx, dx * fx + dz * fz
        if "/Fence/" in s["model"] or "/Gate/" in s["model"]:
            lx, lz = lx * SMALL, FRONT - 34 * SMALL + lz * SMALL
            s["scale"] = s.get("scale", 1) * SMALL
            s["pos"][1] *= SMALL
        s["yaw"] = s.get("yaw", 0) - math.degrees(math.atan2(fx, fz))
        s["pos"][0], s["pos"][2] = i * APART + lx, lz
    json.dump(data, open(path, "w", encoding="utf-8"))


def height(level):
    """O alto da base, com o enfeite do telhado (Shared/LevelRules.Roof), em studs."""
    if level < FLOORS[0]:
        return 14 if level == 1 else 22
    last = sum(level >= f for f in FLOORS)
    more = level - FLOORS[0] - (last - 1)  # os pavimentos simples: um por nível que não trouxe minério
    return 16 + 8 * (last - 1) + 5.6 * more + (36 if level == LEVELS else 22)  # o do último nível é o mais alto de todos


def camera(i, level):
    tall = height(level)
    far = 30 + tall * 0.6
    eye, look = (i * APART + far * SIDE, tall * 0.5 + far * 0.28, far * 0.9), (i * APART, tall * 0.44, -16)
    return "cam:%.1f,%.1f,%.1f:%.1f,%.1f,%.1f:1" % (*eye, *look)


def main(work, part=None):
    """part (0 a 4): só tira as fotos dos sete níveis dessa parte, para rodar mais de uma ao mesmo tempo; sem ele, tira todas e monta a folha."""
    os.makedirs(work, exist_ok=True)
    sheet = Image.new("RGBA", (COLS * CELL, math.ceil(LEVELS / COLS) * CELL), (0, 0, 0, 0))
    for first in range(1, LEVELS + 1, len(PLOTS)) if part is None else (1 + 7 * part,):
        levels = [min(LEVELS, first + i) for i in range(len(PLOTS))]
        path = os.path.join(work, f"cena{first}.json")
        scene(path, levels)
        cams = {n: camera(i, n) for i, n in enumerate(range(first, min(LEVELS, first + len(PLOTS) - 1) + 1))}
        subprocess.run(["node", os.path.join(HERE, "render.mjs"), path, work, "--atores", "--tamanho=1000x1000", *cams.values()], check=True, stdout=subprocess.DEVNULL)
        for n, cam in cams.items():
            os.replace(os.path.join(work, cam + ".png"), os.path.join(work, f"n{n:02d}.png"))
        os.remove(path)
    if part is not None:
        return
    fold(work, sheet)


def fold(work, sheet):
    for n in range(1, LEVELS + 1):
        shot = Image.open(os.path.join(work, f"n{n:02d}.png")).convert("RGBA")
        shot = shot.crop(shot.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox())
        k = min((CELL - 6) / shot.width, (CELL - 6) / shot.height)
        shot = shot.resize((round(shot.width * k), round(shot.height * k)), Image.LANCZOS)
        rgb = ImageEnhance.Brightness(ImageEnhance.Color(shot.convert("RGB")).enhance(1.06)).enhance(1.1)
        rgb.putalpha(shot.getchannel("A"))
        sheet.alpha_composite(rgb, ((n - 1) % COLS * CELL + (CELL - shot.width) // 2, (n - 1) // COLS * CELL + CELL - 2 - shot.height))
    sheet.save(os.path.join(AVENIDA, "art", "kit", "toy_niveis.png"))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else None)
