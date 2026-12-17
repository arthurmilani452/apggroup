#!/usr/bin/env python3
"""
Folha de contato: junta as imagens da prévia numa grade (3 colunas) em JPEG.

    python3 avenida/tools/preview/sheet.py <pasta> <saida.jpg> [largura]
    python3 avenida/tools/preview/sheet.py <pasta> <saida.jpg> [largura] --rotulos "<imagem>=<texto>,..."

Com --rotulos (Task 30) só entram as imagens listadas, na ordem dada, e cada uma leva o texto no lugar do nome do arquivo
(Task 35: numa faixa escura, com a fonte DejaVu, que tem os acentos, quando existe).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ORDER = ["spawn", "praca", "bases", "base_perto", "zona1", "calcada", "zona2", "praia", "zona3", "deserto", "zona4", "neon_rua",
         "zona5", "nobre", "obras", "aereo", "vulcao", "marcos", "topo_oeste", "casa1", "casa2", "casa3", "casa4", "portao", "cercas", "farm", "cofre", "bases_cima",
         "aberta", "portao_aberto"]


def sheet(folder, out, width=1600, cols=3, labels=None):
    order = list(labels) if labels else ORDER
    names = [n for n in order if os.path.exists(os.path.join(folder, f"{n}.png"))]
    pad = 6
    tw = (width - pad * (cols + 1)) // cols
    th = tw * 9 // 16
    rows = (len(names) + cols - 1) // cols
    img = Image.new("RGB", (width, rows * th + pad * (rows + 1)), (18, 22, 34))
    draw = ImageDraw.Draw(img)
    try:  # os rótulos em português têm acento: a fonte padrão do Pillow não tem
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", max(14, tw // 30)) if labels else None
    except OSError:
        font = None
    for k, name in enumerate(names):
        im = Image.open(os.path.join(folder, f"{name}.png")).convert("RGB").resize((tw, th), Image.LANCZOS)
        x, y = pad + (k % cols) * (tw + pad), pad + (k // cols) * (th + pad)
        if font:
            band = Image.new("RGB", (tw, font.size + 14), (12, 14, 24))
            im.paste(Image.blend(im.crop((0, 0, tw, font.size + 14)), band, 0.7), (0, 0))
        img.paste(im, (x, y))
        draw.text((x + 8, y + 6), labels[name] if labels else name, fill=(255, 255, 255), font=font)
    img.save(out, "JPEG", quality=85, optimize=True)
    print(f"{out}: {len(names)} imagens, {img.size[0]} x {img.size[1]}")


if __name__ == "__main__":
    argv = sys.argv[1:]
    labels = None
    if "--rotulos" in argv:
        i = argv.index("--rotulos")
        labels = dict(item.split("=", 1) for item in argv[i + 1].split(","))
        argv = argv[:i] + argv[i + 2:]
    if len(argv) < 2:
        sys.exit("uso: sheet.py <pasta> <saida.jpg> [largura] [--rotulos <imagem>=<texto>,...]")
    sheet(argv[0], argv[1], int(argv[2]) if len(argv) > 2 else 1600, labels=labels)
