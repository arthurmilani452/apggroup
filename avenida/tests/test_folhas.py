"""Folhas de fotos bonitas (Task 36a): o sheet.py monta a folha de contato no estilo do jogo (cabeçalho com título e subtítulo,
fundo azul-marinho em degradê, fotos em cartões arredondados com sombra, legenda embaixo com acento, foto de destaque, rodapé
com a data, JPEG de qualidade alta e PDF) e o álbum em PDF; a prévia só carimba a câmera na foto com --debug."""
import datetime
import os
import re
import subprocess
import sys

import numpy as np
import pytest
from PIL import Image, ImageChops, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PREVIEW = os.path.join(HERE, "..", "tools", "preview")
sys.path.insert(0, PREVIEW)

import sheet  # noqa: E402

DIA = datetime.date(2026, 12, 17)
CORES = {"a": (200, 60, 60), "b": (60, 200, 60), "c": (60, 60, 200), "d": (220, 200, 40), "e": (40, 200, 220)}


@pytest.fixture
def pasta(tmp_path):
    d = tmp_path / "fotos"
    d.mkdir()
    for nome, cor in CORES.items():
        Image.new("RGB", (1280, 720), cor).save(d / f"{nome}.png")
    return d


def _rotulos():
    return {"a": "Vulcão: cinzas", "b": "Praia: sem clima", "c": "Ação na calçada", "d": "Montanha Nevada: neve", "e": "Bairro: folhas"}


def _claros(img, box, limite=200):
    """Quantos pixels quase brancos (texto) há na caixa."""
    rgb = np.asarray(img.crop(tuple(int(v) for v in box)).convert("RGB"))
    return int((rgb.min(axis=2) >= limite).sum())


def test_largura_padrao_1800_e_jpeg_de_qualidade_alta(pasta, tmp_path):
    out = tmp_path / "folha.jpg"
    sheet.sheet(str(pasta), str(out), labels=_rotulos(), date=DIA)
    img = Image.open(out)
    assert img.format == "JPEG" and img.size[0] == 1800
    # qualidade >= 92: o 1º valor da tabela de luminância do libjpeg é 3 ou menos (85 daria 5)
    assert img.quantization[0][0] <= 3


def test_fundo_azul_marinho_em_degrade_e_nao_preto(pasta, tmp_path):
    out = tmp_path / "folha.jpg"
    lay = sheet.sheet(str(pasta), str(out), labels=_rotulos(), date=DIA)
    img = Image.open(out).convert("RGB")
    w, h = img.size
    topo, baixo = img.getpixel((4, 4)), img.getpixel((4, h - 4))
    for cor in (topo, baixo):
        assert cor[2] > cor[0] and cor[2] >= 30  # azul-marinho, não preto
    assert topo != baixo  # degradê vertical
    assert lay["size"] == (w, h)


def test_titulo_e_subtitulo_no_cabecalho(pasta, tmp_path):
    sem = sheet.sheet(str(pasta), str(tmp_path / "sem.jpg"), labels=_rotulos(), date=DIA)
    com = sheet.sheet(str(pasta), str(tmp_path / "com.jpg"), labels=_rotulos(), title="Clima das zonas",
                      subtitle="Folhas, poeira, neve e cinzas: cada zona com o seu", date=DIA)
    img = Image.open(tmp_path / "com.jpg").convert("RGB")
    assert com["title_box"] and com["subtitle_box"]
    assert _claros(img, com["title_box"]) > 400
    assert _claros(img, com["subtitle_box"], 150) > 150
    assert com["subtitle_box"][1] >= com["title_box"][3] - 4  # subtítulo embaixo do título
    # o cabeçalho empurra as fotos para baixo
    assert com["cards"][0]["image"][1] > sem["cards"][0]["image"][1] + 60
    assert sem["title_box"] is None and sem["subtitle_box"] is None


def test_rotulos_com_acento_na_fonte_inter(pasta, tmp_path):
    lay = sheet.sheet(str(pasta), str(tmp_path / "com.jpg"), labels=_rotulos(), date=DIA)
    assert os.path.basename(lay["fonts"]["label"]) == "Inter-SemiBold.otf"
    assert os.path.basename(lay["fonts"]["title"]).startswith("InterDisplay-")
    font = ImageFont.truetype(lay["fonts"]["label"], 40)
    for com_acento, sem_acento in (("ã", "a"), ("é", "e"), ("ç", "c"), ("Á", "A")):
        assert font.getmask(com_acento).getbbox() != font.getmask(sem_acento).getbbox(), com_acento
    # a legenda desenhada com acento é outra que sem acento (o acento aparece de verdade)
    outra = dict(_rotulos(), a="Vulcao: cinzas")
    sheet.sheet(str(pasta), str(tmp_path / "sem.jpg"), labels=outra, date=DIA)
    a = Image.open(tmp_path / "com.jpg").convert("RGB").crop(tuple(lay["cards"][0]["caption"]))
    b = Image.open(tmp_path / "sem.jpg").convert("RGB").crop(tuple(lay["cards"][0]["caption"]))
    assert ImageChops.difference(a, b).getbbox() is not None
    assert _claros(Image.open(tmp_path / "com.jpg"), lay["cards"][0]["caption"]) > 100  # texto branco


def test_legendas_na_ordem_dos_rotulos_embaixo_de_cada_foto(pasta, tmp_path):
    lay = sheet.sheet(str(pasta), str(tmp_path / "f.jpg"), labels={"c": "Terceira", "a": "Primeira"}, date=DIA)
    assert [c["name"] for c in lay["cards"]] == ["c", "a"]
    for card in lay["cards"]:
        x0, y0, x1, y1 = card["image"]
        cx0, cy0, cx1, cy1 = card["caption"]
        assert cy0 >= y1 - 1 and (cx0, cx1) == (x0, x1)


def test_cartoes_arredondados_com_sombra(pasta, tmp_path):
    out = tmp_path / "f.jpg"
    lay = sheet.sheet(str(pasta), str(out), labels=_rotulos(), date=DIA)
    img = Image.open(out).convert("RGB")
    x0, y0, x1, y1 = lay["cards"][0]["image"]
    meio = img.getpixel((int(x0 + x1) // 2, int(y0 + y1) // 2))
    assert all(abs(m - c) < 12 for m, c in zip(meio, CORES["a"]))
    canto = img.getpixel((int(x0) + 1, int(y0) + 1))
    assert sum(abs(m - c) for m, c in zip(canto, CORES["a"])) > 120  # canto arredondado: ali já é o fundo
    assert lay["radius"] == 18  # 18 px em 1800 (1x)
    # sombra: logo embaixo do cartão, mais escuro que o fundo um pouco mais longe
    cx0, cy0, cx1, cy1 = lay["cards"][0]["caption"]
    mx = int(cx0 + cx1) // 2
    perto, longe = img.getpixel((mx, int(cy1) + 6)), img.getpixel((mx, int(cy1) + lay["gap"] // 2 + 12))
    assert sum(perto) < sum(longe)


def test_destaque_ocupa_duas_colunas_e_duas_linhas(pasta, tmp_path):
    lay = sheet.sheet(str(pasta), str(tmp_path / "f.jpg"), labels=_rotulos(), hero=True, date=DIA)
    c = lay["cards"]
    g = lay["gap"]
    larg = lambda k: c[k]["image"][2] - c[k]["image"][0]  # noqa: E731
    assert abs(larg(0) - (2 * larg(1) + g)) <= 2
    # a 2ª e a 3ª fotos ficam na 3ª coluna, uma em cima da outra, ao lado do destaque
    assert c[1]["image"][0] == c[2]["image"][0] > c[0]["image"][2]
    assert c[1]["image"][1] == c[0]["image"][1]
    assert abs(c[2]["caption"][3] - c[0]["caption"][3]) <= 1
    # as outras seguem embaixo
    assert c[3]["image"][1] > c[0]["caption"][3]
    assert c[3]["image"][1] == c[4]["image"][1]
    sem = sheet.sheet(str(pasta), str(tmp_path / "g.jpg"), labels=_rotulos(), date=DIA)
    assert sem["cards"][0]["image"][2] - sem["cards"][0]["image"][0] == larg(1)


def test_ultima_linha_incompleta_fica_no_meio(pasta, tmp_path):
    lay = sheet.sheet(str(pasta), str(tmp_path / "f.jpg"), labels=_rotulos(), date=DIA)
    w = lay["size"][0]
    x0, x1 = lay["cards"][3]["image"][0], lay["cards"][4]["image"][2]
    assert abs((w - x1) - x0) <= 2


def test_rodape_com_o_jogo_e_a_data(pasta, tmp_path):
    out = tmp_path / "f.jpg"
    lay = sheet.sheet(str(pasta), str(out), labels=_rotulos(), date=DIA)
    assert sheet.data_pt(DIA) == "17 de dezembro de 2026"
    assert lay["footer"] == ["Avenida do Assalto · Fase 3", "17 de dezembro de 2026"]
    box = lay["footer_box"]
    assert box[1] > max(c["caption"][3] for c in lay["cards"])
    assert _claros(Image.open(out), box, 120) > 80


def test_pdf_de_uma_pagina_com_a_mesma_folha(pasta, tmp_path):
    out = tmp_path / "f.jpg"
    lay = sheet.sheet(str(pasta), str(out), labels=_rotulos(), title="Mar", pdf=True, date=DIA)
    pdf = tmp_path / "f.pdf"
    assert lay["pdf"] == str(pdf)
    data = pdf.read_bytes()
    assert data.startswith(b"%PDF")
    assert len(re.findall(rb"/Type\s*/Page\b", data)) == 1
    caixa = [float(v) for v in re.search(rb"/MediaBox\s*\[\s*([\d.\s]+)\]", data).group(1).split()]
    w, h = Image.open(out).size
    assert abs((caixa[2] - caixa[0]) / (caixa[3] - caixa[1]) - w / h) < 0.01
    sem = sheet.sheet(str(pasta), str(tmp_path / "g.jpg"), labels=_rotulos(), date=DIA)
    assert sem["pdf"] is None and not (tmp_path / "g.pdf").exists()


def test_nota_em_cartao_largo_depois_das_fotos(pasta, tmp_path):
    out = tmp_path / "f.jpg"
    lay = sheet.sheet(str(pasta), str(out), labels=_rotulos(), date=DIA,
                      note="O que se mexe no mar|Espuma: vai e volta a cada 5,5 s|Peixes: de 1 a 3 saltam em arco")
    x0, y0, x1, y1 = lay["note_box"]
    assert y0 > max(c["caption"][3] for c in lay["cards"]) and y1 < lay["footer_box"][1]
    assert x1 - x0 > lay["size"][0] * 0.8
    assert _claros(Image.open(out), lay["note_box"], 150) > 200


def test_rotulos_aceitam_virgula_no_texto():
    assert sheet.parse_rotulos("a=Peixes (cardume de 3, cada um de uma cor),b=Outro, e mais,c_1=Fim") == {
        "a": "Peixes (cardume de 3, cada um de uma cor)", "b": "Outro, e mais", "c_1": "Fim"}
    assert sheet.parse_rotulos("zona1=Bairro: folhas,praia=Praia: sem clima") == {
        "zona1": "Bairro: folhas", "praia": "Praia: sem clima"}


def test_legenda_com_descricao(pasta, tmp_path):
    lay1 = sheet.sheet(str(pasta), str(tmp_path / "f.jpg"), labels={"a": "Calçada"}, date=DIA)
    lay2 = sheet.sheet(str(pasta), str(tmp_path / "g.jpg"), labels={"a": "Calçada|Cada boneco é onde um pedestre começa"}, date=DIA)
    alt = lambda lay: lay["cards"][0]["caption"][3] - lay["cards"][0]["caption"][1]  # noqa: E731
    assert alt(lay2) > alt(lay1)


def test_legenda_longa_nao_e_cortada_e_quebra_equilibrada(pasta, tmp_path):
    longa = "Peixes saltando em arco, cardume de 3 peixes, cada um de uma cor diferente, longe da areia*"
    lay = sheet.sheet(str(pasta), str(tmp_path / "f.jpg"), labels={"a": longa, "b": "Prédio em obra e guindaste (zona 6)"},
                      date=DIA)
    a, b = lay["cards"][0]["lines"], lay["cards"][1]["lines"]
    assert " ".join(a) == longa and "…" not in "".join(a) and len(a) == 3
    # duas linhas parecidas, sem "6)" sozinho na de baixo
    assert len(b) == 2 and len(b[1].split()) >= 3


def test_fonte_reserva_dejavu_e_erro_sem_nenhuma(monkeypatch):
    real = ImageFont.truetype

    def sem_inter(name, *a, **k):
        if "Inter" in os.path.basename(str(name)):
            raise OSError("sem Inter")
        return real(name, *a, **k)

    monkeypatch.setattr(sheet.ImageFont, "truetype", sem_inter)
    fonts = sheet.find_fonts()
    assert os.path.basename(fonts["title"]) == "DejaVuSans-Bold.ttf"
    assert os.path.basename(fonts["label"]) == "DejaVuSans-Bold.ttf"

    def nenhuma(name, *a, **k):
        raise OSError("nenhuma")

    monkeypatch.setattr(sheet.ImageFont, "truetype", nenhuma)
    with pytest.raises(RuntimeError, match="Inter"):
        sheet.find_fonts()


def test_cli_antiga_e_nova(pasta, tmp_path):
    script = os.path.join(PREVIEW, "sheet.py")
    old = tmp_path / "old.jpg"
    subprocess.run([sys.executable, script, str(pasta), str(old), "1600", "--rotulos", "a=Vulcão,b=Praia"], check=True,
                   capture_output=True)
    assert Image.open(old).size[0] == 1600
    new = tmp_path / "new.jpg"
    subprocess.run([sys.executable, script, str(pasta), str(new), "--rotulos", "a=Vulcão,b=Praia,c=Neve", "--titulo",
                    "Clima", "--subtitulo", "Cada zona com o seu", "--destaque", "--pdf"], check=True, capture_output=True)
    assert Image.open(new).size[0] == 1800
    assert (tmp_path / "new.pdf").read_bytes().startswith(b"%PDF")
    # sem --rotulos: as imagens da lista padrão que existirem (aqui nenhuma) e nada quebra
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    Image.new("RGB", (1280, 720), (90, 90, 90)).save(vazia / "zona1.png")
    subprocess.run([sys.executable, script, str(vazia), str(tmp_path / "v.jpg")], check=True, capture_output=True)
    assert Image.open(tmp_path / "v.jpg").size[0] == 1800


def test_album_com_capa_e_uma_pagina_por_folha(pasta, tmp_path):
    folhas = []
    for i, titulo in enumerate(["Céu de desenho", "Clima das zonas"]):
        out = tmp_path / f"{i}.jpg"
        sheet.sheet(str(pasta), str(out), labels=_rotulos(), title=titulo, subtitle="Teste", hero=i == 0, date=DIA)
        folhas.append(str(out))
    assert sheet.sheet_info(folhas[0])["titulo"] == "Céu de desenho"
    pdf = tmp_path / "album.pdf"
    capa = sheet.album(str(pdf), folhas, title="Avenida do Assalto", subtitle="Fase 3: o mapa em 3D", date=DIA)
    data = pdf.read_bytes()
    assert data.startswith(b"%PDF")
    assert len(re.findall(rb"/Type\s*/Page\b", data)) == 3
    assert capa["entries"] == ["Céu de desenho", "Clima das zonas"]
    subprocess.run([sys.executable, os.path.join(PREVIEW, "sheet.py"), "--album", str(tmp_path / "a2.pdf"), *folhas],
                   check=True, capture_output=True)
    assert len(re.findall(rb"/Type\s*/Page\b", (tmp_path / "a2.pdf").read_bytes())) == 3


# ---------------------------------------------------------------- a prévia: o carimbo da câmera só com --debug

def _src(name):
    with open(os.path.join(PREVIEW, name), encoding="utf-8") as f:
        return f.read()


def test_render_so_carimba_a_camera_com_debug():
    render = _src("render.mjs")
    # --debug é uma opção (não vira nome de câmera) e liga o carimbo pela query da página
    assert re.search(r"const debugArg = args\.includes\('--debug'\);", render)
    filtro = re.search(r"const \[sceneArg, outArg, \.\.\.only\] = args\.filter\((.*?)\);", render, re.S).group(1)
    assert "'--debug'" in filtro
    assert re.search(r"if \(debugArg\) query\.push\('debug=1'\);", render)
    assert "--debug" in re.search(r"console\.error\('uso: [^\n]*", render).group(0)


def test_main_so_escreve_o_rotulo_com_debug():
    main = _src("main.js")
    assert re.search(r"const DEBUG = new URLSearchParams\(location\.search\)\.has\('debug'\);", main)
    linhas = [ln for ln in main.splitlines() if "getElementById('label')" in ln]
    assert linhas, "o carimbo (#label) sumiu do main.js"
    for ln in linhas:
        assert re.match(r"\s*if \(DEBUG\) document\.getElementById\('label'\)\.textContent = ", ln), ln


def test_js_da_previa_compila():
    import shutil

    node = shutil.which("node")
    if not node:
        pytest.skip("sem node")
    for name in ("render.mjs", "main.js"):
        subprocess.run([node, "--check", os.path.join(PREVIEW, name)], check=True, capture_output=True)
