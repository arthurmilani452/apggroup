"""
As fotinhas dos 41 troféus da estante (os itens das vitrines, art/blender/out) para a tela da coleção: uma imagem só, 7 por 6 quadros de 146,
na ordem do Shared/TrophyRules (zona por zona: a loja grande e depois a lojinha). O mesmo desenho das máquinas (maquinas.py).
Saída: avenida/art/kit/toy_trofeus.png (quem corta: StarterPlayerScripts/ShelfPanel, Config.UI.Shelf.Cell).

  python3 avenida/art/telas3d/trofeus.py            # todos
  python3 avenida/art/telas3d/trofeus.py ItemCoco   # só esses (os outros ficam como estão na imagem)
"""
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SHARED = os.path.join(HERE, "..", "..", "src", "ReplicatedStorage", "Shared")
OUT = os.path.join(HERE, "..", "kit", "toy_trofeus.png")
CELL, COLS, ROWS, PAD = 146, 7, 6, 7
SHOPS = ("Pastelaria", "Padaria", "Quiosque", "Sorveteria", "Posto", "Brinquedos", "Eletronicos", "Arcade", "Joalheria", "Relojoaria")  # zona 1 a 5
TURN, HIGH = 248, 0.3  # de frente, um pouco do lado e de cima


def names():
    """O modelo de cada troféu, na ordem da estante."""
    found = []
    for file, prefix in (("LootSpots", "Item"), ("SmallLootSpots", "")):
        with open(os.path.join(SHARED, file + ".luau"), encoding="utf-8") as f:
            found += [(SHOPS.index(shop), int(slot), prefix + item) for shop, slot, item in re.findall(r'ShopId = "(\w+)", Slot = (\d+), .*?Item = "(\w+)"', f.read())
                      if shop in SHOPS]  # as lojas de 27/12 têm uma figurinha por item (item_<nome>), fora desta imagem
    return [name for _, _, name in sorted(found)]


def main(argv):
    if argv[:1] == ["--foto"]:  # um processo por foto (o Blender não divide a cena)
        import maquinas
        maquinas.addon_utils.enable("cycles", default_set=True)
        maquinas.shot(argv[1], argv[2], px=CELL * 2, turn=TURN, high=HIGH, cell=CELL, pad=PAD)
        return
    import maquinas
    from PIL import Image
    everyone = names()
    sheet = Image.open(OUT).convert("RGBA") if os.path.exists(OUT) else Image.new("RGBA", (CELL * COLS, CELL * ROWS), (*maquinas.INK, 0))
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(2) as pool:
        def one(name):
            path = os.path.join(tmp, name + ".png")
            subprocess.run([sys.executable, os.path.abspath(__file__), "--foto", name, path], check=True, stdout=subprocess.DEVNULL)
            return everyone.index(name), maquinas.sticker(path, CELL)
        for n, picture in pool.map(one, argv or everyone):
            sheet.paste(picture, (n % COLS * CELL, n // COLS * CELL))
    sheet.save(OUT, optimize=True)


if __name__ == "__main__":
    main(sys.argv[1:])
