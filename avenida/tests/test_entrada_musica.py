"""A música da abertura (art/sons/entrada.py): cortada para cair nos quadros do Config.Opening, no volume combinado, com o original guardado."""
import importlib.util
import os
import re
import shutil

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "art", "sons")
CONFIG = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared", "Config.luau")
TEMA = os.path.join(ART, "entrada", "tema.ogg")
_spec = importlib.util.spec_from_file_location("sons_entrada", os.path.join(ART, "entrada.py"))
entrada = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(entrada)
make = entrada.make
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sem ffmpeg")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_os_cortes_vem_dos_quadros_da_cena():
    """Mudou o tempo de um quadro? A música tem de ser refeita: os três instantes saem do Config, não de número escrito aqui."""
    hole, home, end = entrada.cuts(_read(CONFIG))
    assert (hole, home, end) == pytest.approx((11.35, 13.75, 16.85))
    fake = 'Config.Opening = {\n\tShots = {\n\t\t{ Id = "saida", Time = 2 },\n\t\t{ Id = "bueiro", Time = 1.5 },\n\t\t{ Id = "caixa", Time = 3 },\n\t},\n}\n'
    assert entrada.cuts(fake) == pytest.approx((2, 3.5, 6.5))


def test_a_pancada_e_a_volta_caem_nos_cortes():
    """Um original de mentira: 1 na pancada e 1 na volta, zero no resto. No arquivo da cena, eles caem no corte do bueiro e no da base."""
    n = make.seconds_to_samples
    x = np.zeros((n(20), 2))
    x[n(entrada.HIT)], x[n(entrada.BACK)] = 1, 1
    out = entrada.fit(x, 11.35, 13.75, 16.85)
    peaks = np.flatnonzero(out[:, 0] > 0.5)
    assert len(peaks) == 2
    assert peaks[0] / make.RATE == pytest.approx(11.35, abs=0.001) and peaks[1] / make.RATE == pytest.approx(13.75, abs=0.001)
    assert len(out) / make.RATE <= 16.85 + entrada.RING + 0.001
    assert abs(out[0]).max() == 0 and abs(out[-1]).max() < 1e-6  # começa e acaba em silêncio: sem estalo


@needs_ffmpeg
def test_o_arquivo_da_musica():
    x = make.decode(TEMA)
    got = make.measure(x)
    hole, home, end = entrada.cuts(_read(CONFIG))
    assert x.shape[1] == 2
    assert end + 1 <= len(x) / make.RATE <= end + entrada.RING + 0.05  # o último acorde passa um pouco do fim, e só
    assert got["I"] == pytest.approx(entrada.TARGET, abs=0.6) and got["TP"] <= -1
    assert os.path.getsize(TEMA) < 600_000

    def loud(a, b):  # volume médio de um trecho, em dB
        piece = x[make.seconds_to_samples(a): make.seconds_to_samples(b)]
        return 20 * np.log10(np.sqrt((piece ** 2).mean()) + 1e-9)

    # a pancada é o ponto mais forte em volta do corte do bueiro; depois dela, silêncio enquanto ele pula; e a base traz a música de volta
    assert loud(hole, hole + 0.25) > loud(hole - 0.3, hole - 0.05) + 3
    assert loud(home - 0.35, home - 0.05) < loud(hole, hole + 0.25) - 18
    assert loud(home, home + 0.3) > loud(home - 0.35, home - 0.05) + 6


def test_o_original_fica_guardado():
    original = os.path.join(ART, "entrada", "originais", "tema.mp3")
    assert os.path.getsize(original) > 200_000


def test_o_nome_de_subir_e_o_que_a_cena_procura(tmp_path):
    """A pasta de envio leva entrada_tema.ogg: a chave vira som_entrada_tema, a que o Opening.luau lê. Sem ela, a cena só não tem música."""
    entrada.main(["--pasta", str(tmp_path)])
    assert os.listdir(tmp_path) == ["entrada_tema.ogg"]
    scene = _read(os.path.join(HERE, "..", "src", "StarterPlayer", "StarterPlayerScripts", "Opening.luau"))
    assert "if AssetIds.som_entrada_tema and" in scene and "SoundId = AssetIds.som_entrada_tema" in scene
    # um lugar só cria a música, e quem sai da cena por qualquer caminho passa pelo hush
    assert len(re.findall(r'Name = "OpeningTheme"', scene)) == 1 and "hush(seconds ~= nil)" in scene.split("function scene.Clear", 1)[1]
