"""As animações e cenas da fuga (F-7): o guia do dono só fala do que o código aceita, e as poses cabem no boneco de verdade."""
import json
import math
import os
import re
import shutil
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(HERE, "..", "src")
SCREEN = os.path.join(SRC, "StarterPlayer", "StarterPlayerScripts")
SHARED = os.path.join(SRC, "ReplicatedStorage", "Shared")
LUNE = shutil.which("lune") or os.path.expanduser("~/.local/bin/lune")
FLOOR = -3.195  # a sola do boneco padrão, contada da raiz (tools/preview/boneco_r15.json)


def _read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


GUIDE = _read(HERE, "..", "docs", "animacoes-do-dono.md")


def _section(number):
    return GUIDE.split(f"\n## {number}. ")[1].split("\n## ")[0]


def _clips():
    text = _read(SHARED, "BodyClips.luau")
    return {name: (float(length), bool(loop)) for name, length, loop in
            re.findall(r"^Clips\.(\w+) = \{\n\tLength = ([\d.]+),(\n\tLooped = true)?", text, re.M)}


def test_guide_lists_every_animation():
    clips = _clips()
    assert len(clips) == 47
    rows = dict(re.findall(r"^\| `(\w+)` \| (.*) \|$", _section(1), re.M))
    assert set(rows) == set(clips)
    config = _read(SHARED, "Config.luau")
    block = config[config.index("Config.Animations = {"):config.index("\n\tGuard = {")]
    assert set(re.findall(r'(\w+) = "', block)) == set(clips)  # cada uma tem o lugar do ID
    for name, row in rows.items():
        length, loops = clips[name]
        said = float(re.search(r"([\d,]+) s$", row).group(1).replace(",", "."))
        assert abs(said - length) <= 0.03, (name, said, length)
        assert ("Repete" in row) == (loops or name == "GrabCash"), name  # o RobberyFX repete o GrabCash


def test_guide_lists_every_scene_and_effect():
    scenes = re.findall(r"^\| `(\w+)` ", _section(2), re.M)
    assert scenes == re.findall(r'cameraPath\("(\w+)"\)', _read(SCREEN, "Cutscenes.luau")) == ["Sewer", "Escaped"]
    fx, config = _read(SCREEN, "FX.luau"), _read(SHARED, "Config.luau")
    effects = re.findall(r"^\| `(\w+)` ", _section(3), re.M)
    # as armas ligadas têm uma tabela só delas, com os três momentos: o golpe, a batida e o nocaute
    on = [n for n, v in re.findall(r"^\t(\w+) = \{ Index = \d+,.*Enabled = (true|false) \},(?: --.*)?$", config, re.M) if v == "true"]
    assert re.findall(r"^\| [^|`]+ \| `Swing_(\w+)` \| `Hit_(\w+)` \| `KO_(\w+)`: ", _section(3), re.M) == [(n, n, n) for n in on]
    assert [e for e in effects if e.startswith("Hit_")] == ["Hit_Guard"]
    assert 'FX.Template("Swing_" ..' in _read(SCREEN, "WeaponFX.luau") and 'FX.Template("KO_" ..' in _read(SCREEN, "KnockFX.luau") and '"Hit_"' in fx
    # os do roubo (caixas e vitrines) não têm função no FX: o RobStage pede o modelo pelo nome (FX.Template)
    robbery = "".join([_read(SCREEN, "RobStage.luau"), _read(SCREEN, "VaultLock.luau"), *(_read(SHARED, f"RobItems{n}.luau") for n in ("Big", "Small", "Hack"))])
    asked = set(re.findall(r'"((?:Caixa|Item|Vidro|Hack)_\w+)"', robbery))
    assert asked and {e for e in effects if re.match(r"(Caixa|Item|Vidro|Hack)_", e)} == asked
    # os das cenas curtas (a base que melhora, o cofre que abre, o povo, a comemoração) também: cada módulo pede o seu pelo nome
    scenes = "".join(_read(SCREEN, name) for name in sorted(os.listdir(SCREEN)) if name.endswith(".luau") and name != "FX.luau")
    short = set(re.findall(r'FX\.Template\("(\w+)"[,)]', scenes))
    assert short and short <= set(effects)
    # os das esteiras refeitas (Shared/TreadmillLives): o TreadmillFX pega cada um pelo nome de lá
    belts = set(re.findall(r'Effect = "(Esteira_\w+)"', _read(SHARED, "TreadmillLives.luau")))
    assert belts and {e for e in effects if e.startswith("Esteira_")} == belts
    # os das cenas de abrir a mala: o MalaScene pede "Mala" e o nome da batida (MalaActs.Beats)
    acts = _read(SHARED, "MalaActs.luau")
    malas = {"Mala" + b for b in re.findall(r'\{ [\d.]+, "(\w+)", [\d.]+ \}', acts.split("MalaActs.Beats = {")[1].split("\n}\n")[0])}
    assert 'FX.Template("Mala" ..' in _read(SCREEN, "MalaScene.luau") and {e for e in effects if e.startswith("Mala")} == malas | {"MalaPop"}
    # o efeito do pé de cada 10 níveis da esteira (Config.FX.Speed.Steps): o Stride pega cada um pelo nome do Config
    steps = set(re.findall(r'Name = "(Passo\d+)"', config))
    assert steps and {e for e in effects if e.startswith("Passo")} == steps and "vfx:FindFirstChild(def.Name)" in _read(SCREEN, "Stride.luau")
    for name in [e for e in effects if not e.startswith("Hit_") and e not in asked | short | belts | malas | steps]:
        assert re.search(rf"^handlers\.{name} = (function|handlers\.\w+$)", fx, re.M), name  # um pode usar o desenho do outro
    assert {"Smoke", "Slip", "HideShake", "SewerBurst", "SkateTrail"} <= set(effects)
    assert "EmitCount" in GUIDE and f"saem {re.search(r'VFXEmitCount = (\d+)', config).group(1)}" in GUIDE
    assert "Origem" in GUIDE and '"Origem"' in _read(SCREEN, "Cutscenes.luau")


RIG = json.loads(_read(HERE, "..", "tools", "preview", "boneco_r15.json"))


def _corners(name, cf):
    half = [v / 2 for v in RIG["parts"][name]]
    for signs in [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]:
        local = [s * h for s, h in zip(signs, half)]
        yield [cf[r] + sum(cf[3 + r * 3 + c] * local[c] for c in range(3)) for r in range(3)]


def _inside(point, name, cf, shrink):
    """O ponto está dentro da caixa da peça (encolhida)?"""
    d = [point[i] - cf[i] for i in range(3)]
    local = [sum(cf[3 + r * 3 + c] * d[r] for r in range(3)) for c in range(3)]
    return all(abs(v) < size / 2 * shrink for v, size in zip(local, RIG["parts"][name]))


def _ask(tmp_path, items):
    if not os.path.exists(LUNE):
        pytest.skip("sem lune")
    ask, got = tmp_path / "ask.json", tmp_path / "got.json"
    ask.write_text(json.dumps(items))
    run = subprocess.run([LUNE, "run", "avenida/tools/preview/poses", str(ask), str(got)], cwd=ROOT, capture_output=True, text=True, check=False)
    assert run.returncode == 0, run.stderr[-800:]
    return json.loads(got.read_text())


@pytest.fixture(scope="module")
def poses(tmp_path_factory):
    out = _ask(tmp_path_factory.mktemp("poses"), [{"clip": n, "all": True} for n in _clips()])
    assert len(out) > 300
    return out


def test_no_pose_is_buried_or_flying(poses):
    """As poses no boneco padrão: nada enterrado (menos quem está no bueiro), e só quem pula sai do chão."""
    jumps = ("SewerUp", "HideJump", "HideOut", "SkateOn", "SkateFall", "Escaped", "Slip", "VipPose", "Leap", "Dive", "DiveDown",
             "RollLand", "CheerPunch", "KneeSlide", "ChineloDance", "NetHop",
             "WheelSit", "ParasolFly")  # sentado na cabine da roda e pendurado no guarda-sol: ninguém pisa no chão
    for pose in poses:
        if pose["clip"] in ("SewerDown", "SewerPeek"):
            continue
        low = min(p[1] for name in RIG["parts"] if name in pose["parts"] and name != "HumanoidRootPart"
                  for p in _corners(name, pose["parts"][name])) - FLOOR
        if pose["clip"] != "SewerUp":
            assert low > -0.3, (pose["clip"], pose["t"], low)
        if pose["clip"] not in jumps:
            assert low < 0.35, (pose["clip"], pose["t"], low)


def test_no_arm_goes_through_the_body(poses):
    for pose in poses:
        parts = pose["parts"]
        for limb in ("LeftHand", "RightHand", "LeftLowerArm", "RightLowerArm"):
            for trunk in ("UpperTorso", "LowerTorso", "Head"):
                assert not _inside(parts[limb][:3], trunk, parts[trunk], 0.8), (pose["clip"], pose["t"], limb, trunk)


def test_sewer_camera_does_not_cross_the_body(tmp_path):
    """No mergulho do bueiro (a viagem de 2 s do Config.Escape) a câmera segue o boneco sem entrar nele enquanto a tela está clara. O
    boneco olha para -Z; a câmera vem de trás, da distância normal do jogo."""
    times = [i / 60 for i in range(37)]
    out = _ask(tmp_path, [{"sewer": max(t / 2, 1e-6)} for t in times] + [{"clip": "SewerDown", "t": t} for t in times])
    seen = 0
    for shot, pose in zip(out[:len(times)], out[len(times):]):
        if shot["part"] != "dive" or shot["dark"] > 0.9:
            continue
        seen += 1
        back, height, _ = shot["dive"]
        eye = (0, height + FLOOR, back)
        near = min(math.dist(eye, pose["parts"][n][:3]) for n in RIG["parts"] if n in pose["parts"] and n != "HumanoidRootPart")
        assert near > 1.5, (pose["t"], shot["u"], near)
    assert seen > 20
    assert "CutRules.Dive(u, cfg)" in _read(SCREEN, "Cutscenes.luau")
