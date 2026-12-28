#!/usr/bin/env python3
"""
A foto de cada lugar que as telas GOLPES e ÁLBUM mostram (Toy.Photo): avenida/art/kit/toy_foto_<lugar>.png, 424 x 300, e a irmã _en, com o letreiro em inglês.

    python3 avenida/tools/preview/export.py avenida/place/AvenidaDoAssalto.rbxlx /tmp/m.json
    python3 avenida/tools/preview/lugares.py /tmp/m.json <pasta> [lugar ...] [--lingua=pt|en] [--tamanho=1280x720] [--grava]

Sai <pasta>/<lugar>.png e <pasta>/<lugar>_en.png, inteiras; com --grava, o corte de cada uma vai para o art/kit no tamanho da tela (menor, a foto fica nítida:
use --tamanho=2560x1440). Imagem que já está no jogo não muda de conteúdo com o mesmo nome: a foto refeita ganha nome novo (arcade2, eletronicos2).

Cada lugar é uma câmera (de onde, para onde, a zona da luz) e um corte da foto de 1280 x 720 (x, y, largura). O sol do mapa fica sempre do lado +Z: a loja que
fica desse lado está de costas para ele, e só na foto ele anda meia volta (sol = 180), para bater na fachada.
"""
import json
import os
import subprocess
import sys

from PIL import Image

import ingles

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "..", "art", "kit")
SIZE = (424, 300)
UMA_SO = ("arcade2",)  # o nome é igual nas duas línguas

PLACES = {
    "petshop": dict(cam=(210, 6.5, -17), look=(219, 10, -39), zone=1, crop=(74, 5, 899)),
    "surf": dict(cam=(492, 6.5, 15), look=(495, 10, 39), zone=2, sol=180, crop=(256, 28, 859)),
    "fosseis": dict(cam=(732, 6.5, -12), look=(741, 10, -39), zone=3, crop=(203, 59, 741)),
    "tenis": dict(cam=(972, 6.5, 15), look=(975, 10, 39), zone=4, sol=90, night=True, crop=(245, 29, 864)),
    "antiquario": dict(cam=(1118, 6.5, 12), look=(1126, 10, 39), zone=5, sol=180, crop=(287, 40, 792)),
    "cambio": dict(cam=(1325, 6.5, 12), look=(1333, 10, 39), zone=6, sol=180, crop=(320, 53, 760)),
    "arcade2": dict(cam=(822, 7, 13), look=(834.8, 10.5, 39), zone=4, crop=(332, 105, 733)),
    "eletronicos2": dict(cam=(933, 8, 16), look=(955, 18.5, -38), zone=4, crop=(218, 24, 780)),
}


def shoot(scene, places, suffix, folder, size):
    """Uma ida ao navegador para as de dia e outra para as de noite (a hora é da ida inteira)."""
    for night in (False, True):
        frames = [dict(name=n + suffix, pos=p["cam"], look=p["look"], zone=p["zone"], sol=p.get("sol", 0)) for n, p in ((n, PLACES[n]) for n in places) if p.get("night", False) == night]
        path = os.path.join(folder, "_quadros.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(frames, f)
        if frames:
            subprocess.run(["nice", "node", os.path.join(HERE, "render.mjs"), scene, folder, "--tamanho=" + size, "--quadros=" + path, *(["--clock=19"] if night else [])], check=True)


def cut(place, name, folder):
    x, y, w = PLACES[place]["crop"]
    with Image.open(os.path.join(folder, name + ".png")) as photo:
        k = photo.width / 1280
        return photo.convert("RGB").resize(SIZE, Image.LANCZOS, box=(x * k, y * k, (x + w) * k, (y + w * SIZE[1] / SIZE[0]) * k))


def main(args):
    options = dict(a[2:].split("=", 1) if "=" in a else (a[2:], True) for a in args if a.startswith("--"))
    mapa, folder, *places = [a for a in args if not a.startswith("--")]
    places, size = places or list(PLACES), options.get("tamanho", "1280x720")
    os.makedirs(folder, exist_ok=True)
    for lang in (options["lingua"],) if "lingua" in options else ("pt", "en"):
        suffix, here = ("_en", [p for p in places if p not in UMA_SO]) if lang == "en" else ("", places)
        scene = mapa
        if lang == "en":
            scene = os.path.join(folder, "_mapa_en.json")
            with open(mapa, encoding="utf-8") as f, open(scene, "w", encoding="utf-8") as g:
                json.dump(ingles.convert(json.load(f), ingles.english()), g, separators=(",", ":"))
        shoot(scene, here, suffix, folder, size)
        for p in here if "grava" in options else ():
            cut(p, p + suffix, folder).save(os.path.join(KIT, f"toy_foto_{p}{suffix}.png"), optimize=True)


if __name__ == "__main__":
    if len([a for a in sys.argv[1:] if not a.startswith("--")]) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
