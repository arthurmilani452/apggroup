#!/usr/bin/env python3
"""
Os três ladrões rivais (Config.RivalLook) no mapa de estudo: cada um, na pose de um clipe do jogo (ladroes.py) e com o que é dele (o saco, o canto da casa),
vira um FBX de passagem e entra no mapa da prévia, como o povo da rua (pedestres_rua.py).

    python3 avenida/tools/preview/export.py <lugar.rbxlx> mapa.json
    python3 avenida/tools/preview/ladroes_rua.py mapa.json <pasta> [cena ...] [--tamanho=1600x900]
    cenas: os_tres (em pé, com o saco no chão e o nome de cada um), fugindo (o Haul na avenida) e canto_1 a canto_3 (cada um descansando no canto dele, no
    palco redondo da base 1); com os três cantos sai também a folha cantos.jpg

É ESTUDO: a luz é a da prévia. A prova é no Roblox.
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
import ladroes  # noqa: E402
import pedestres_rua as rua  # noqa: E402
from roubo import turn  # noqa: E402

FONT = os.path.join(ladroes.pedestres.AVENIDA, "art", "blender", "fontes", "LuckiestGuy-Regular.ttf")
ROAD = 0.0
STAGE, TOP = (-17.0, 104.0), 0.8  # o palco redondo da base 1 (PalcoEsteira), virado para a praça (-Z): na casa do rival, o canto dele fica no lugar da esteira
NAMES = dict(MaoLeve=("MÃO LEVE", "#3BE07C"), Fumaca=("DONA FUMAÇA", "#B98BFF"), Pantufa=("BETO PANTUFA", "#FF9A3C"))


def corner(who, t, x, z, yaw, cam=(-20.4, 6.4, 88.0, -17.0, 4.3, 104.0, 44)):
    """A foto do canto: x, z e yaw são os do Corner da ficha (Config.RivalLook)."""
    return dict(cam=cam, zone=0, names=True, who=[(who, "Rest", t, STAGE[0] + x, TOP, STAGE[1] + z, yaw, ("Corner", "Hold"), "")])


# câmera (de onde, para onde, lente), zona e quem está na foto: (Id, clipe, segundo, x, y, z, giro em graus, o que vai junto, a cara); giro 0 = de frente para -Z
SCENES = dict(
    os_tres=dict(cam=(149.6, 4.6, -14.8, 149.6, 3.4, 0.0, 44), zone=1, names=True,
                 who=[("MaoLeve", "Laugh", 0.25, 155.0, ROAD, 0.0, 12, ("Floor",), ""), ("Fumaca", "Laugh", 0.2, 149.6, ROAD, -0.4, 4, ("Floor",), ""), ("Pantufa", "Laugh", 0.3, 143.4, ROAD, 0.0, -10, ("Floor",), "")]),
    fugindo=dict(cam=(109.6, 3.1, -11.6, 122.0, 3.9, 1.9, 47), zone=1,
                 who=[("MaoLeve", "Haul", 0.06, 115.6, ROAD, 1.8, 90, ("Bag",), "susto"), ("Fumaca", "Haul", 0.3, 120.9, ROAD, -1.0, 90, ("Bag",), ""), ("Pantufa", "Haul", 0.12, 126.4, ROAD, -4.4, 90, ("Bag",), "susto")]),
    canto_1=corner("MaoLeve", 0.4, -0.35, -1.6, 0), canto_2=corner("Fumaca", 0.6, 0, -0.05, 0), canto_3=corner("Pantufa", 0.2, 1.75, 1.45, 8),
)


class Cena(ladroes.Palco):
    """O ladrão inteiro num FBX, com o que vai com ele: o bake do povo da rua chama o actor, e aqui o de fora veste o ladrão. A nuvem e as
    luvas levam as normais do modelo (Ladroes.Softer), viradas com a pose."""

    dressed = False

    def __init__(self, extra=()):
        super().__init__(extra)
        self.shades = {id(g["bm"]): own for m in self.models.values() if hasattr(m, "shade") for g in m.groups.values() for own in [m.shade(g)] if own}
        self.own = {}

    def mesh(self, bm, color, kind, where):
        shade = self.shades.get(id(bm))
        if shade:
            from mathutils import Vector

            for v in bm.verts:
                n = shade(v.co)
                if n:
                    p = Vector(where(v.co))
                    self.own[tuple(round(c, 3) for c in p)] = (Vector(where(v.co + n * 0.05)) - p).normalized()
        rua.Baker.mesh(self, bm, color, kind, where)

    def bake(self, path, *args, **kw):
        import Ladroes

        self.own = {}
        save, self.lp.export_fbx = self.lp.export_fbx, lambda _: None
        try:
            rua.Baker.bake(self, path, *args, **kw)
        finally:
            self.lp.export_fbx = save
        for obj in self.col.objects:
            Ladroes.shade_mesh(obj.data, lambda v: self.own.get(tuple(round(c, 3) for c in v)))
        self.lp.export_fbx(path)

    def actor(self, *args, **kw):
        if self.dressed:
            return super().actor(*args, **kw)
        self.dressed = True
        try:
            self.thief(*args, **kw)
        finally:
            self.dressed = False


def label(path, scene):
    """O nome de cada um embaixo dele, em maiúsculas, na letra do jogo."""
    from PIL import Image, ImageDraw, ImageFont

    im = Image.open(path).convert("RGB")
    d, (w, h) = ImageDraw.Draw(im), im.size
    cx, _, cz, tx, _, tz, fov = scene["cam"]
    k = h / 2 / math.tan(math.radians(fov) / 2)
    font, edge = ImageFont.truetype(FONT, round(h * (0.062 if len(scene["who"]) > 1 else 0.075))), round(h * 0.01)
    way = math.atan2(tx - cx, tz - cz)
    for who, _, _, x, _, z, *_ in scene["who"]:
        name, color = NAMES[who]
        side, deep = (x - cx) * math.cos(way) - (z - cz) * math.sin(way), (x - cx) * math.sin(way) + (z - cz) * math.cos(way)
        px = w / 2 - side / deep * k if len(scene["who"]) > 1 else w / 2
        box = d.textbbox((0, 0), name, font=font, stroke_width=edge)
        d.text((min(max(px - box[2] / 2, w * 0.01), w * 0.99 - box[2]), h * 0.885), name, font=font, fill=color, stroke_width=edge, stroke_fill="#0E1027")
    im.save(path)


def sheet(out, names):
    """As fotos uma embaixo da outra, numa folha só."""
    from PIL import Image

    pages = [Image.open(os.path.join(out, n + ".png")).convert("RGB") for n in names]
    w, h = pages[0].size
    page = Image.new("RGB", (w, len(pages) * (h + 12) - 12), "#FFFFFF")
    for k, im in enumerate(pages):
        page.paste(im, (0, k * (h + 12)))
    page.save(os.path.join(out, "cantos.jpg"), quality=90)


def main(argv):
    opts = dict((a[2:].split("=", 1) + [""])[:2] for a in argv if a.startswith("--"))
    args = [a for a in argv if not a.startswith("--")]
    scene, out, names = os.path.abspath(args[0]), os.path.abspath(args[1]), args[2:] or list(SCENES)
    os.makedirs(out, exist_ok=True)
    with open(scene, encoding="utf-8") as f:
        data = json.load(f)
    data["pedestrians"]["zones"] = {} if isinstance(data["pedestrians"]["zones"], dict) else []
    data["swaps"] = [s for s in data["swaps"] if not s["model"].startswith("Plot1/Built/Treadmill")]
    with tempfile.TemporaryDirectory() as folder:
        for f in os.listdir(rua.OUT):
            os.symlink(os.path.join(rua.OUT, f), os.path.join(folder, f))
        cast = [(name, w) for name in names for w in SCENES[name]["who"]]
        posed = ladroes.ask_lune([dict(person=ladroes.IDS.index(w[0]) + 1, clip=ladroes.clip_name(None, w[0], w[1]), t=w[2]) for _, w in cast])
        studio = Cena(("CantosRivais", "PeDeCabra") if any("Tool" in w[7] for _, w in cast) else ("CantosRivais",))
        frames = {name: dict(cam=[*SCENES[name]["cam"], 0], parts=[], models=[], puffs=[], lights=[]) for name in names}
        for k, (name, (who, _, _, x, y, z, yaw, carry, face)) in enumerate(cast):
            model = "Rival%d" % k
            studio.bake(os.path.join(folder, model + ".fbx"), posed, ladroes.IDS.index(who), posed["poses"][k], carry=carry, face=face)
            frames[name]["models"].append(dict(name=model, at=abertura.place(x, y, z, 0, yaw), scale=1, moves={}))
        plan, film, shots = (os.path.join(folder, n) for n in ("mapa.json", "filme.json", "fotos"))
        with open(plan, "w", encoding="utf-8") as f:
            json.dump(data, f)
        with open(film, "w", encoding="utf-8") as f:
            json.dump(dict(luz=None, frames=[dict(frames[n], luz=dict(pos=frames[n]["cam"][:3], target=frames[n]["cam"][3:6], zone=SCENES[n]["zone"])) for n in names]), f)
        with turn():
            subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), plan, shots, "--tamanho=" + opts.get("tamanho", "1600x900"), "--clock=14", "--filme=" + film],
                           check=True, env=dict(os.environ, AVENIDA_MODELS_DIR=folder))
        for i, n in enumerate(names):
            path = os.path.join(out, n + ".png")
            os.replace(os.path.join(shots, "q%04d.png" % i), path)
            if SCENES[n].get("names"):
                label(path, SCENES[n])
        corners = [n for n in names if n.startswith("canto_")]
        if len(corners) == 3:
            sheet(out, corners)
    print(len(names), "fotos em", out)


if __name__ == "__main__":
    main(sys.argv[1:])
