"""As artes da página e da tela de carregamento: arquivos, tamanhos e o texto para colar."""
import re
from pathlib import Path

import pytest
from PIL import Image, ImageStat

CAPA = Path(__file__).resolve().parents[1] / "art" / "capa"
TAMANHOS = {
    "icone.png": (512, 512),
    "icone_beta.png": (512, 512),
    "icone_pt.png": (512, 512),
    "icone_en.png": (512, 512),
    "pagina_fuga.png": (1920, 1080),
    "pagina_fuga_en.png": (1920, 1080),
    "pagina_golpe.png": (1920, 1080),
    "pagina_base.png": (1920, 1080),
    "pagina_roubo.png": (1920, 1080),
    "pagina_roubo_pt.png": (1920, 1080),
    "pagina_roubo_en.png": (1920, 1080),
    "pagina_invasao.png": (1920, 1080),
    "pagina_noel.png": (1920, 1080),
    "pagina_noel_pt.png": (1920, 1080),
    "pagina_noel_en.png": (1920, 1080),
    "capa_carregando.png": (1920, 1080),
}


@pytest.mark.parametrize("nome,tamanho", TAMANHOS.items())
def test_imagem(nome, tamanho):
    arquivo = CAPA / nome
    assert arquivo.stat().st_size < 8_000_000
    with Image.open(arquivo) as im:
        assert im.size == tamanho
        assert im.mode == "RGB"  # sem transparência: a página do Roblox poria preto ou branco atrás
        assert min(ImageStat.Stat(im).stddev) > 25  # não saiu vazia nem de uma cor só


def test_pagina_descreve_o_beta_nas_duas_linguas():
    texto = (CAPA / "pagina.md").read_text(encoding="utf-8")
    assert "**[BETA] Roube a Avenida**" in texto and "`[BETA] Rob the Avenue`" in texto
    assert "Avenida do Assalto" not in texto and "Heist Avenue" not in texto  # o nome de antes não sobra em lugar nenhum da página
    blocos = re.findall(r"```\n(.*?)```", texto, re.S)
    assert len(blocos) == 4
    juntos, portugues, ingles, natal = blocos
    # o Roblox corta em 1000 (e conta cada emoji como duas letras): a de colar vai junto com a linha de Natal
    assert all(len(b.encode("utf-16-le")) // 2 <= 1000 for b in (natal + "\n" + juntos, portugues, ingles))
    assert "BETA" in juntos and "ainda está crescendo" in juntos and "still growing" in juntos
    assert "BETA" in portugues and "BETA" in ingles
    assert "6 de janeiro" in natal and "January 6" in natal


def test_pagina_cita_so_arquivos_que_existem():
    texto = (CAPA / "pagina.md").read_text(encoding="utf-8")
    citados = set(re.findall(r"`(\w+\.png)`", texto))
    assert citados == set(TAMANHOS)
    assert all((CAPA / nome).is_file() for nome in citados)


def test_a_letra_leva_a_licenca():
    assert (CAPA / "Bangers-Regular.ttf").is_file()
    assert "SIL OPEN FONT LICENSE" in (CAPA / "Bangers-OFL.txt").read_text(encoding="utf-8").upper()
