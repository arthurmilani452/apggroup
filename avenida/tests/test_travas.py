"""
A porta da casa e as travas em 3D (art/blender/Travas.py): Porta, TravaFerro, TravaAco, TravaBlindado e TravaVazia. Quem mexe nelas é a tela
(StarterPlayerScripts/DoorFX) e quem abre é o servidor (Invasion). As medidas do desenho batem com as do Config: a haste atravessa a porta e
entra no encaixe; recolhida, sai do vão e cabe no tambor; uma trava não encosta na de cima; o volante gira no ponto que o Config diz; e cada
passo da animação cabe no tempo do decodificador.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(HERE)
OUT = os.path.join(AVENIDA, "art", "blender", "out")
CONFIG = open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8").read()
DOORFX = open(os.path.join(AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts", "DoorFX.luau"), encoding="utf-8").read()
LOCKS = ("TravaFerro", "TravaAco", "TravaBlindado")
NAMES = ("Porta",) + LOCKS + ("TravaVazia",)
sys.path.insert(0, os.path.join(AVENIDA, "art", "blender"))


def rows():
    with open(os.path.join(OUT, "models.json"), encoding="utf-8") as f:
        return {row["name"]: row for row in json.load(f)}


def _numbers(text):
    return [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", text)]


def _look():
    piston = CONFIG[CONFIG.index("\n\tPiston = {"):]
    door = re.search(r"\n\tDoor = \{\n\t\tWidth = ([\d.]+), Height = ([\d.]+), Thick = ([\d.]+), Trim = ([\d.]+)", CONFIG)
    wheels = re.search(r"Wheels = \{(.*?)\} \},", piston).group(1)
    return {
        "Size": _numbers(re.search(r"\bSize = \{([^}]*)\}", piston).group(1)), "Barrel": float(re.search(r"\bBarrel = ([\d.]+)", piston).group(1)),
        "Spacing": float(re.search(r"\bSpacing = ([\d.]+)", piston).group(1)), "Door": [float(v) for v in door.groups()],
        "Pull": float(re.search(r"\bPull = ([\d.]+)", piston).group(1)),
        "Wheels": {name: _numbers(at) for name, at in re.findall(r"(\w+) = \{([^{}]*)", wheels)},
    }


_BUILT = {}


def _boxes(name):
    """As caixas (mín, máx) no frame do modelo, como o Travas.py desenha: "Haste", "tambor" e "encaixe" (o que não se mexe, à esquerda e à
    direita do vão: as peças da mesma cor viram uma só, então separa pelo lado) e "tudo"."""
    if not _BUILT:
        import Travas

        _BUILT.update({m.name: m for m in Travas.build()})
    points = {}
    for group in _BUILT[name].groups.values():
        for v in group["bm"].verts if group["label"] != "Pivot" else ():
            points.setdefault("tudo", []).append(v.co)
            if group["label"] == "Haste":
                points.setdefault("Haste", []).append(v.co)
            elif group["label"] != "Valvula":
                points.setdefault("tambor" if v.co[0] < 0 else "encaixe", []).append(v.co)
    return {key: ([min(p[i] for p in list_) for i in range(3)], [max(p[i] for p in list_) for i in range(3)]) for key, list_ in points.items()}


def test_the_five_models_exist_and_replace_the_old_pistons():
    stats = rows()
    for name in NAMES:
        row = stats.get(name)
        assert row is not None, f"{name} não está no models.json (rode o build_all.py Travas)"
        assert row["script"] == "Travas.py" and row["pivot"] is True, name
        assert row["drawn"] <= row["limit"], name
        assert os.path.getsize(os.path.join(OUT, name + ".fbx")) > 10000, name
    assert max(stats[name]["triangles"] for name in LOCKS) <= 1710 and stats["TravaVazia"]["triangles"] <= 230 and stats["Porta"]["triangles"] <= 1520  # até 4 travas por casa
    assert not [name for name in stats if name.startswith("Pistao")] and not re.search(r"^\tPistao", CONFIG, re.M)  # as antigas saíram
    enabled = re.search(r"^Config\.Pistons = \{(.*?)\n\}", CONFIG, re.S | re.M).group(1)
    for id_, line in re.findall(r"^\t(\w+) = \{(.*)", enabled, re.M):
        assert "Enabled = true" not in line or f"Trava{id_}" in LOCKS, id_  # todo pistão que se compra tem o modelo dele


def test_every_lock_has_the_parts_the_screen_moves():
    """As peças que o DoorFX procura pelo começo do nome, e o volante no ponto e no eixo que o Config diz."""
    stats, look = rows(), _look()
    for prefix in ("Haste_", "Valvula_", "Luz_"):
        assert f'"{prefix}"' in DOORFX, prefix
    for name in LOCKS:
        labels = {part.split("_")[0] for part in stats[name]["parts"]}
        assert {"Haste", "Valvula", "Luz", "Tambor", "Pe"} <= labels, (name, labels)
        spin = stats[name]["spin_axes"]["Valvula"]
        assert spin["axis"] == [0.0, 0.0, 1.0], name
        assert spin["point"] == look["Wheels"][name[5:]], name
        assert [p for p in stats[name]["parts"] if p.startswith("Luz_") and p.endswith("_Neon")], name
    assert set(look["Wheels"]) == {name[5:] for name in LOCKS}
    assert {part.split("_")[0] for part in stats["Porta"]["parts"]} >= {"Cor", "CorEscura", "Ouro"}


def test_the_rod_crosses_the_door_and_hides_in_the_barrel():
    look = _look()
    width, height, thick, _ = look["Door"]
    half, pull = width / 2, look["Pull"]
    front = 0.4 + look["Barrel"] / 2  # do meio da haste até a fachada (PlotBuilder: zc)
    for name in LOCKS:
        boxes = _boxes(name)
        rod, barrel, socket, (lo, hi) = boxes["Haste"], boxes["tambor"], boxes["encaixe"], boxes["tudo"]
        assert rod[0][0] < barrel[1][0] - 0.2 and rod[1][0] > socket[0][0] + 0.2, (name, "trancada vai de dentro do tambor até dentro do encaixe", rod)
        assert -half - 0.1 < rod[1][0] - pull < -half + 0.12, (name, "recolhida, a ponta fica rente à boca", rod[1][0] - pull)
        assert rod[0][0] - pull > barrel[0][0], (name, "recolhida cabe no tambor", rod[0][0] - pull, barrel[0][0])
        assert barrel[1][0] <= -half + 0.12 and socket[0][0] >= half - 0.05, (name, "nada parado na frente do vão", barrel[1][0], socket[0][0])
        assert hi[1] - lo[1] < look["Spacing"], (name, "uma trava não encosta na de cima", lo[1], hi[1])
        assert -front < lo[2] < -front + 0.4 and hi[2] < 0.9, (name, "da parede até o volante", lo[2], hi[2])
    lo, hi = _boxes("Porta")["tudo"]
    assert abs(hi[0] - lo[0] - width) < 0.12 and abs(hi[1] - lo[1] - height) < 0.12, (lo, hi)
    assert hi[2] < 0.75 and lo[2] > -0.75, "a maçaneta não chega na haste"


def test_the_animation_fits_the_time_of_the_decoder():
    """Só tempo de tela: a haste termina de recolher perto da hora em que a porta abre, as travas saem uma por uma e a porta bate antes de as
    travas voltarem."""
    line = re.search(r"^Config\.FX\.Door = \{(.*?)^\}", CONFIG, re.S | re.M).group(1)

    def get(key):
        return float(re.search(rf"\b{key} = (-?[\d.]+)", line).group(1))

    per_point = float(re.search(r"\bSecondsPerPoint = ([\d.]+)", CONFIG).group(1))
    lead = float(re.search(r"\bLocksLead = ([\d.]+)", CONFIG).group(1)) * per_point
    assert 0.2 <= get("Slide") <= 0.6 and get("Slam") < get("Slide") and get("Shut") < get("Swing")
    assert lead <= get("Slide") + 0.25, "a última trava não fica parada esperando a porta"
    assert 0 < get("KickFor") < 0.5 and 0 < get("Kick") * _look()["Pull"] < 0.2, "o tranco não atravessa o encaixe"
    assert 0 < get("Gap") < get("Slide"), "uma começa antes de a outra terminar"
    assert get("LowFar") < get("Far")
    for name in re.findall(r'Name = "(\w+)"', line):
        assert re.search(rf"^\t{name} = \"rbxassetid://\d+\"", CONFIG, re.M) or re.search(rf"\b{name} = \"rbxassetid://\d+\"", CONFIG), name  # sons que já existem
