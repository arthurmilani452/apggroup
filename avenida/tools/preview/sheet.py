#!/usr/bin/env python3
"""
Folha de contato: junta as imagens da prévia numa grade (3 colunas) em JPEG.

    python3 avenida/tools/preview/sheet.py <pasta> <saida.jpg> [largura]
"""
import os
import sys

from PIL import Image, ImageDraw

ORDER = ["spawn", "praca", "bases", "base_perto", "zona1", "calcada", "zona2", "praia", "zona3", "deserto", "zona4", "neon_rua",
         "zona5", "nobre", "obras", "aereo", "vulcao", "marcos", "topo_oeste", "casa1", "casa2", "casa3", "casa4", "portao", "cercas", "farm", "cofre", "bases_cima",
         "aberta", "portao_aberto"]


def sheet(folder, out, width=1600, cols=3):
    names = [n for n in ORDER if os.path.exists(os.path.join(folder, f"{n}.png"))]
    pad = 6
    tw = (width - pad * (cols + 1)) // cols
    th = tw * 9 // 16
    rows = (len(names) + cols - 1) // cols
    img = Image.new("RGB", (width, rows * th + pad * (rows + 1)), (18, 22, 34))
    draw = ImageDraw.Draw(img)
    for k, name in enumerate(names):
        im = Image.open(os.path.join(folder, f"{name}.png")).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = pad + (k % cols) * (tw + pad), pad + (k // cols) * (th + pad)
        img.paste(im, (x, y))
        draw.text((x + 8, y + 6), name, fill=(255, 255, 255))
    img.save(out, "JPEG", quality=85, optimize=True)
    print(f"{out}: {len(names)} imagens, {img.size[0]} x {img.size[1]}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("uso: sheet.py <pasta> <saida.jpg> [largura]")
    sheet(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1600)
