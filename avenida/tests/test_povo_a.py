"""Metade do povo da rua, refeita (art/blender/PovoA.py, Config.PedestrianLook): o peso e as peças de cada pessoa, os rótulos do rosto que o jogo procura, o tamanho
igual ao da ficha, nada abaixo do chão, a roupa sem buraco e sem nada solto, o olho sempre à vista (de frente, dos lados e de quem olha de cima) e a silhueta de
cada uma. As contas são as do povo.py, as mesmas da outra metade (test_povo_b.py). O jeito de cada uma se mexer fica no pedestres_spec.luau."""
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import povo  # noqa: E402

HELD = {"Surfista": ("HandRPrancha",), "Vendedor": ("TorsoIsopor", "TorsoTampa", "TorsoPicole1"), "Executivo": ("HandLMaleta", "HandRCopo", "HandRTampa", "ForeLRelogio", "TorsoGravata"),
        "DJ": ("HeadOculos", "HeadFone", "TorsoSom", "TorsoAlto"), "Jardineiro": ("HeadChapeu", "HandRRegador", "HandRBico", "TorsoVaso", "TorsoFolha"), "Madame": ("HeadLenco", "HeadOculos", "HandLBolsa", "HandLCaramelo", "HandLFocinho")}  # o que cada uma leva
WHO = tuple(HELD)
TURMA = povo.Turma("PovoA", HELD)
each = pytest.mark.parametrize("who", WHO)


@each
def test_stats(who):
    TURMA.stats(who)


def test_script_builds_what_models_json_says():
    TURMA.script_builds_what_models_json_says()


@each
def test_the_sheet_and_the_drawing_agree(who):
    TURMA.the_sheet_and_the_drawing_agree(who)


def test_no_name_twice():
    """Ninguém da rua tem o nome de outra pessoa do jogo que se vê de perto (já existe um Seu Zé na portaria das casas)."""
    found = re.findall(r'\bId = "\w+", Name = "([^"]+)"', povo.look())
    assert len(found) == len(set(found)) == 12, found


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


def test_silhouettes():
    povo.silhouettes(TURMA.shapes())
