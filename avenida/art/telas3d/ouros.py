"""
As figurinhas da ficha limpa (o renascer): as cinco peças de ouro e o carimbo (art/blender/Ouros.py), numa imagem só, 3 por 2 quadros de 256,
na ordem do Config.Rebirth.Pieces e o carimbo no fim. O mesmo desenho das máquinas (maquinas.py).
Saída: avenida/art/kit/toy_ouros.png (quem corta: StarterPlayerScripts/RebirthPanel, Config.UI.Rebirth.Cell).

  python3 avenida/art/telas3d/ouros.py               # todas
  python3 avenida/art/telas3d/ouros.py OuroCaramelo  # só essas (as outras ficam como estão na imagem)
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "..", "kit", "toy_ouros.png")
CELL, COLS, PAD = 256, 3, 10
# a peça, de que lado se olha (270 = de frente) e de quanto acima
PIECES = {"OuroCordao": (262, 0.12), "OuroPochete": (252, 0.42), "OuroOculos": (256, 0.16), "OuroChinelo": (240, 0.42), "OuroCaramelo": (248, 0.2), "OuroCarimbo": (244, 0.42)}


def main(argv):
    if argv[:1] == ["--foto"]:  # um processo por foto (o Blender não divide a cena)
        import maquinas
        maquinas.addon_utils.enable("cycles", default_set=True)
        turn, high = PIECES[argv[1]]
        maquinas.shot(argv[1], argv[2], px=CELL * 2, turn=turn, high=high, cell=CELL, pad=PAD)
        return
    import maquinas
    from PIL import Image
    names = list(PIECES)
    sheet = Image.open(OUT).convert("RGBA") if os.path.exists(OUT) else Image.new("RGBA", (CELL * COLS, CELL * 2), (*maquinas.INK, 0))
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(1) as pool:
        def one(name):
            path = os.path.join(tmp, name + ".png")
            subprocess.run([sys.executable, os.path.abspath(__file__), "--foto", name, path], check=True, stdout=subprocess.DEVNULL)
            return names.index(name), maquinas.sticker(path, CELL)
        for n, picture in pool.map(one, argv or names):
            sheet.paste(picture, (n % COLS * CELL, n // COLS * CELL))
    sheet.save(OUT, optimize=True)


if __name__ == "__main__":
    main(sys.argv[1:])
