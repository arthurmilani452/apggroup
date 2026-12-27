"""A outra metade do povo da rua, refeita (art/blender/PovoB.py, Config.PedestrianLook): as mesmas conferências da primeira (povo.py: o peso, o rosto que o jogo
procura, nada abaixo do chão, a roupa sem buraco e sem nada solto, o olho sempre à vista), a bola do craque e a silhueta das doze, uma contra a outra.
O jeito de cada uma se mexer fica no pedestres_spec.luau."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import povo  # noqa: E402
import test_povo_a  # noqa: E402

HELD = {"Vo": ("HeadBobes", "HeadOculos", "TorsoXale", "HipAvental", "HandRCesta", "HandRTrama", "HandLColher"),
        "Entregador": ("HeadCapacete", "HeadViseira", "TorsoCaixa", "TorsoTampa", "TorsoFaixa", "TorsoPastel", "HandRPastel", "ForeLCelular", "ShinRJoelheira"),
        "Estudante": ("HeadCabelo", "HeadElastico", "HeadFone", "HeadArco", "TorsoMochila", "TorsoBolso", "TorsoCartolina", "TorsoBroche", "HipSaia", "ShinRMeia", "ShinLMeia"),
        "Craque": ("HeadLoiro", "TorsoCamisa", "TorsoListra", "TorsoNumero", "ArmRCamisa", "ArmLCamisa", "ArmLFaixa", "ShinRMeia", "ShinLMeia", "ShinRCurativo"),
        "Roqueiro": ("HandLGuitarra", "HandLBraco", "HandLClaro", "HeadMoicano", "HeadPonta", "TorsoColete", "TorsoTacha", "TorsoRaio", "ForeRPulseira", "HipCorrente", "HipUrso", "HipUrsoOlho", "LegRRasgo", "LegLRasgo"),
        "Turista": ("HandLMapa", "HandLVerde", "HandLAzul", "HandLVermelho", "HeadPalha", "HeadFita", "HeadMarca", "TorsoCamisa", "TorsoCamera", "TorsoAro", "TorsoBoia", "TorsoBico", "ShinRMeia", "ShinLMeia")}  # o que cada uma leva
WHO = tuple(HELD)
TURMA = povo.Turma("PovoB", HELD, extra=("RootBola", "RootGomos"))
each = pytest.mark.parametrize("who", WHO)


@each
def test_stats(who):
    TURMA.stats(who)


def test_script_builds_what_models_json_says():
    TURMA.script_builds_what_models_json_says()


@each
def test_the_sheet_and_the_drawing_agree(who):
    TURMA.the_sheet_and_the_drawing_agree(who)


@each
def test_nothing_below_the_ground(who):
    TURMA.nothing_below_the_ground(who)


@each
def test_dressed_without_holes(who):
    TURMA.dressed_without_holes(who)


@each
def test_nothing_inside_out(who):
    TURMA.nothing_inside_out(who)


@each
def test_nothing_is_loose(who):
    TURMA.nothing_is_loose(who)


@each
def test_the_eyes_are_always_in_sight(who):
    TURMA.the_eyes_are_always_in_sight(who)


@each
def test_the_wink_covers_the_eye(who):
    TURMA.the_wink_covers_the_eye(who)


def test_the_ball():
    """A bola do Juninho é redonda no tamanho dele, está no chão e os gomos vão com ela: a tela põe o meio da RootBola onde o PedClips.Ball diz."""
    def box(label):
        pts = [p for name, t in TURMA.vestido("Craque") if name == label for p in t]
        return [(min(p[k] for p in pts), max(p[k] for p in pts)) for k in range(3)]
    ball, spots = box("RootBola"), box("RootGomos")
    tall, wide, _ = TURMA.script().SIZES["Craque"]
    for (lo, hi), (a, b), size in zip(ball, spots, (wide, tall, wide)):
        assert hi - lo == pytest.approx(0.84 * size, abs=0.05), "o raio de 0,42 do PedClips.Ball"
        assert (lo + hi) / 2 == pytest.approx((a + b) / 2, abs=0.03) and lo - 0.03 < a and b < hi + 0.03, "os gomos fora do lugar"
    assert abs(ball[1][0]) < 0.03, "a bola fora do chão"
    assert 'Ball = "Bola"' in povo.SHEETS["Craque"]


def test_silhouettes():
    """As doze da rua, e não só estas seis."""
    povo.silhouettes(test_povo_a.TURMA.shapes() | TURMA.shapes())
