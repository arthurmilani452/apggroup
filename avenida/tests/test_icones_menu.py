"""Os ícones das telas novas (art/icones_menu.py): o pacote inteiro existe, tem o mesmo acabamento (tamanho, fundo, folga, contorno azul-noite), cada
um é outro com 40 pixels, a onda do calçadão repete sem emenda, e o desenho, o arquivo e o nome no AssetIds andam juntos."""
import glob
import itertools
import os
import re
import sys

import numpy as np
import pytest
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "art")
ICONS = os.path.join(ART, "icons")
ASSET_IDS = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "AssetIds.luau")

# os nomes que as telas usam: AssetIds["mi_" .. nome]
MENU = "menu base golpes loja presentes missoes album quadrilha amigos cartao garagem dancas ajustes mochila disputa".split()
COISAS = "decod_comum decod_raro decod_epico pecas dinheiro velocidade corrida ranking mala minijogos guardas ferro_velho cofre renascer relogio cadeado".split()
SINAIS = "certo x mais seta sino ajuda estrela raio".split()
TEXTURAS = ["ondas", "brilho"]
DESENHOS = MENU + COISAS + SINAIS
TINTA = (10, 13, 30)  # a tinta dos contornos das telas


def _rgba(name):
    with Image.open(os.path.join(ICONS, f"mi_{name}.png")) as im:
        assert im.size == (256, 256) and im.mode == "RGBA", (name, im.size, im.mode)
        return np.asarray(im).astype(int)


def test_drawing_file_and_name_together():
    """O que o script desenha, o que está na pasta e o que o AssetIds conhece são a mesma lista (com ou sem ID)."""
    sys.path.insert(0, ART)
    try:
        import icones_menu
    finally:
        sys.path.remove(ART)
    assert set(icones_menu.ICONES) == set(DESENHOS) and set(icones_menu.TEXTURAS) == set(TEXTURAS)
    files = {os.path.basename(f)[3:-4] for f in glob.glob(os.path.join(ICONS, "mi_*.png"))}
    with open(ASSET_IDS, encoding="utf-8") as f:
        ids = re.findall(r'^\tmi_(\w+) = "(?:rbxassetid://\d+)?",', f.read(), re.M)
    assert files == set(ids) == set(DESENHOS + TEXTURAS) and len(ids) == len(set(ids))


@pytest.mark.parametrize("name", DESENHOS)
def test_same_finish(name):
    px = _rgba(name)
    alpha = px[..., 3]
    ys, xs = np.nonzero(alpha > 40)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    assert max(x1 - x0, y1 - y0) >= 236 and min(x0, y0, 256 - x1, 256 - y1) >= 2, "enche o quadro sem encostar na beirada"
    assert 0.3 <= (alpha > 40).mean() <= 0.85 and all(alpha[p] == 0 for p in ((0, 0), (0, 255), (255, 0), (255, 255))), "o fundo é transparente"
    assert (px[alpha == 0][:, :3] == TINTA).all(), "o transparente guarda a tinta: encolhido na tela não aparece fio claro em volta"
    # a beirada (4 pixels para dentro) é toda da tinta: o contorno grosso dá a volta inteira
    outside, near = np.pad(alpha < 40, 4, constant_values=True), np.zeros((256, 256), bool)
    for dy, dx in itertools.product(range(-4, 5), repeat=2):
        if dx * dx + dy * dy <= 16:
            near |= outside[4 + dy:260 + dy, 4 + dx:260 + dx]
    edge = px[near & (alpha >= 250)][:, :3]
    assert len(edge) > 500 and (np.abs(edge - TINTA).max(1) <= 24).mean() >= 0.99, "o contorno azul-noite dá a volta inteira"
    inside = px[alpha >= 250][:, :3]
    assert (inside.max(1) >= 150).mean() >= 0.25 and (inside.min(1) >= 250).sum() >= 80, "tem cor viva e o brilho branco"


def _small(name):
    """Como aparece com 40 pixels em cima do azul-noite das janelas: as cores e a silhueta."""
    im = Image.fromarray(_rgba(name).astype(np.uint8), "RGBA").resize((40, 40), Image.LANCZOS)
    tile = Image.new("RGBA", im.size, (27, 33, 70, 255))
    tile.alpha_composite(im)
    return np.asarray(tile.convert("RGB")).astype(int), np.asarray(im)[..., 3] > 127


def test_each_one_is_another_at_40_pixels():
    small = {n: _small(n) for n in DESENHOS}
    for a, b in itertools.combinations(DESENHOS, 2):
        colour = np.abs(small[a][0] - small[b][0]).mean()
        assert colour >= 14, (a, b, round(colour, 1))
    # quem não distingue cores conta as antenas do decodificador: a silhueta também muda
    for a, b in itertools.combinations(("decod_comum", "decod_raro", "decod_epico"), 2):
        assert (small[a][1] ^ small[b][1]).sum() >= 40, (a, b)


def test_waves_repeat_without_a_seam():
    px = _rgba("ondas")
    alpha = px[..., 3]
    assert (px[..., :3] == 255).all() and alpha.min() == 0 and alpha.max() == 255 and 0.45 <= alpha.mean() / 255 <= 0.55, "branca e recortada, metade a metade"
    assert (alpha[:128] == alpha[128:]).all(), "duas voltas iguais na altura"
    for axis in (0, 1):  # o degrau da emenda não é maior que o maior degrau de dentro do desenho
        inner = np.abs(np.diff(alpha, axis=axis)).mean(1 - axis).max()
        seam = np.abs(np.take(alpha, 0, axis) - np.take(alpha, -1, axis)).mean()
        assert seam <= inner + 0.01, (axis, seam, inner)


def test_slanted_light():
    px = _rgba("brilho")
    alpha = px[..., 3]
    assert (px[..., :3] == 255).all() and alpha[:, 0].max() == alpha[:, -1].max() == 0, "branca, com folga dos lados"
    assert alpha[0].max() > alpha[-1].max() > 60, "encosta em cima e embaixo, mais forte em cima"
    left = [np.nonzero(alpha[y])[0][0] for y in (0, 128, 255)]
    assert left[0] > left[1] + 20 and left[1] > left[2] + 20, "deitada para a direita"
