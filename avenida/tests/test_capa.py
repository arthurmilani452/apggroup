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
# as de 25/12: o mapa do jogo no Cycles, com o nome novo; são as que vão para a página e para o anúncio
NOVAS = {
    **{f"novas/icone_{n}.png": (512, 512) for n in ("pt", "en", "sem")},
    **{f"novas/capa_{c}_{n}.png": (1920, 1080) for c in ("fuga", "salto", "casa", "natal") for n in ("pt", "en")},
}


@pytest.mark.parametrize("nome,tamanho", {**TAMANHOS, **NOVAS}.items())
def test_imagem(nome, tamanho):
    arquivo = CAPA / nome
    assert arquivo.stat().st_size < 8_000_000
    with Image.open(arquivo) as im:
        assert im.size == tamanho
        assert im.mode == "RGB"  # sem transparência: a página do Roblox poria preto ou branco atrás
        assert min(ImageStat.Stat(im).stddev) > 25  # não saiu vazia nem de uma cor só


def test_pagina_nas_duas_linguas_e_sem_beta():
    texto = (CAPA / "pagina.md").read_text(encoding="utf-8")
    assert "**Roube a Avenida**" in texto and "`Rob the Avenue`" in texto
    assert "Avenida do Assalto" not in texto and "Heist Avenue" not in texto  # o nome de antes não sobra em lugar nenhum da página
    blocos = [b for tipo, b in re.findall(r"^```(\w*)\n(.*?)^```", texto, re.S | re.M) if not tipo]
    assert len(blocos) == 3
    juntos, portugues, ingles = blocos
    # o Roblox corta em 1000 (e conta cada emoji como duas letras): a de colar já leva a linha de Natal
    assert all(len(b.strip().encode("utf-16-le")) // 2 <= 1000 for b in blocos)
    assert not any("beta" in b.lower() for b in blocos)  # dono, 28/12: "nao e beta mais"
    assert "Opinião" in juntos and "Feedback" in juntos and "Opinião" in portugues and "Feedback" in ingles  # e o pessoal continua dando opinião
    assert "6 de janeiro" in juntos and "January 6" in juntos


def test_pagina_cita_so_arquivos_que_existem():
    texto = (CAPA / "pagina.md").read_text(encoding="utf-8")
    citados = re.findall(r"`([\w/*]+\.png)`", texto)
    achados = {f.relative_to(CAPA).as_posix() for nome in citados for f in CAPA.glob(nome)}
    assert all(any(CAPA.glob(nome)) for nome in citados)  # nenhum nome sem arquivo
    assert achados >= {*TAMANHOS, *NOVAS}  # e nenhuma imagem fora da lista


def test_a_letra_leva_a_licenca():
    assert (CAPA / "Bangers-Regular.ttf").is_file()
    assert "SIL OPEN FONT LICENSE" in (CAPA / "Bangers-OFL.txt").read_text(encoding="utf-8").upper()
