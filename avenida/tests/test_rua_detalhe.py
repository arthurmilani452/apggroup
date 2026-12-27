"""Rua com mais detalhe (fase 3, Task 32; spec A.9 item 8 e A.10). Sem tufo de grama: o dono mandou tirar a grama (A.10).
  • os semáforos: em cada faixa de pedestre (a porta de cada loja), um de cada lado da avenida, na linha dos postes da
    calçada, com o braço por cima da pista e a cabeça olhando o trânsito que chega (o que anda do lado dele); âncoras do
    modelo Semaforo (art/blender/Sinalizacao.py) com o atributo Traffic (a fase: os dois da faixa na mesma, os carros dos
    dois sentidos param juntos para o pedestre atravessar) e as
    lâmpadas Vermelho, Amarelo e Verde (_Neon) como peças que se mexem (Pivot_/Axis_: o Swaps junta cada uma num Model). Quem
    troca as cores é a tela (StarterPlayerScripts/WorldLife, a conta no Shared/WorldLifeRules: trafego_spec.luau);
  • as placas de rua: nas outras duas esquinas de cada faixa e na entrada de cada zona (onde ficava a placa em blocos com o
    nome do jogo), âncoras do modelo PlacaRua; o texto é do jogo (o SurfaceGui da placa em blocos, nas duas faces): o nome do
    jogo por cima, pequeno, e o nome engraçado da rua da zona embaixo (chaves STREET_* do Strings, em PT e EN);
  • as casinhas do Bairro alinhadas de frente para a rua, em duas fileiras de passo igual (a de trás meio passo para o lado),
    cada uma com a ruazinha de pedra (Ruazinha: peça sem colisão, no nível do chão, sem cintilar) da beira da calçada até o
    degrau da porta do modelo, sem passar por base, loja, casa, cerca, tronco de árvore nem móvel da calçada.
Os lugares saem do Config.Map (common.MAP), das medidas do corte da rua (travessas.py) e, no que foi sorteado na planta de antes, da
conta que o leva para a de agora (estica.X e estica.Z).
Os números do models.json saem do build_all.py (python3 avenida/art/blender/build_all.py Sinalizacao)."""
import importlib.util
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import build  # noqa: E402
import buildings  # noqa: E402
import common  # noqa: E402
import decor  # noqa: E402
import estica  # noqa: E402
import shops  # noqa: E402
import street  # noqa: E402
import trampolines  # noqa: E402
import travessas  # noqa: E402
import world  # noqa: E402
import zipline  # noqa: E402
from rbxlx import Inst, write_place  # noqa: E402
from test_blender_models import _built_models, _walk_inst, rows  # noqa: E402

AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
CONFIG = os.path.join(SHARED, "Config.luau")
STRINGS = os.path.join(SHARED, "Strings.luau")
WORLDLIFE = os.path.join(AVENIDA, "src", "StarterPlayer", "StarterPlayerScripts", "WorldLife.luau")
LAMPS = ("Vermelho", "Amarelo", "Verde")  # de cima para baixo
OPEN = range(1, common.MAP["ActiveZones"] + 1)  # as zonas abertas: cada uma com a avenida e uma travessa
WIDER = common.MAP["AvenueWidth"] / estica.MAPA["AvenueWidth"]  # quanto a pista alargou
CHECKER_TOP = common.TERRAIN["Top"] + 0.05  # o topo da camada do xadrez (ground.layer)
EPS = 1e-6


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _walk(inst):
    yield inst
    for c in inst.children:
        yield from _walk(c)


def _pos(p):
    return p.props["CFrame"].p


def _size(p):
    s = p.props["Size"]
    return s.x, s.y, s.z


def _is_part(i):
    return i.cls in ("Part", "WedgePart", "CornerWedgePart", "TrussPart", "Seat", "SpawnLocation")


def _parts(inst):
    return [p for p in _walk(inst) if _is_part(p)]


def _aabb(p):
    """A caixa alinhada (min, max) da peça no mundo."""
    (x, y, z), r, (sx, sy, sz) = _pos(p), p.props["CFrame"].r, _size(p)
    half = [abs(r[3 * i]) * sx / 2 + abs(r[3 * i + 1]) * sy / 2 + abs(r[3 * i + 2]) * sz / 2 for i in range(3)]
    return [x - half[0], y - half[1], z - half[2]], [x + half[0], y + half[1], z + half[2]]


def _collides(p):
    return p.props.get("CanCollide", True)


def _visible(p):
    return p.props.get("Transparency", 0) < 1


def _yaw(p):
    """O giro em Y (graus) do CFrame.Angles(0, ry, 0): r02 = sen ry, r22 = cos ry."""
    r = p.props["CFrame"].r
    return math.degrees(math.atan2(r[2], r[8]))


@pytest.fixture(scope="module")
def mapa():
    """O Workspace que o gerador monta (Map, Plots, Zones e Shops numa pasta), as âncoras e as peças (common.BOXES)."""
    common.reset()
    root = Inst("Folder", "Workspace", children=world.build_world(build.read_asset_ids()))
    return root, list(common.ANCHORS), list(common.BOXES)


def _map(root):
    return next(c for c in root.children if c.name == "Map")


def _anchored(root, model):
    return [m for m in _walk(root) if m.cls == "Model" and m.attributes.get("Model3D") == model]


def _ghost(m):
    return m.find("Anchor")


def _child(root, name):
    return next(c for c in _map(root).children if c.name == name)


def _crossings():
    """(x da faixa, lado da loja) de cada faixa de pedestre."""
    return [(shops.center_x(sid), shops.SIDE[sid]) for sid in common.SHOPS]


def _near_crossing(models, cx):
    return [m for m in models if abs(_pos(_ghost(m))[0] - cx) < 30 and abs(_pos(_ghost(m))[2]) < world.WALK1 + 1]


# ---------------------------------------------------------------------------- os semáforos

def test_traffic_lights_at_every_crossing(mapa):
    """Em cada faixa, dois semáforos, um de cada lado, na linha dos postes (o pé não corta a pista dos pedestres), depois da
    faixa para quem anda do lado dele (o trânsito anda pela direita: do lado +Z para +X, do lado -Z para -X), com a cabeça
    olhando quem chega (o -Z do modelo) e o braço (o +X do modelo) por cima da pista; os dois com o mesmo Traffic (a mesma
    fase: numa faixa no meio da quadra, os carros dos dois sentidos param juntos para o pedestre atravessar)."""
    root, _, _ = mapa
    lights = _anchored(root, "Semaforo")
    assert len(lights) == 2 * len(common.SHOPS), len(lights)
    for cx, shop_side in _crossings():
        pair = _near_crossing(lights, cx)
        assert sorted(1 if _pos(_ghost(m))[2] > 0 else -1 for m in pair) == [-1, 1], (cx, len(pair))
        phases = [m.attributes["Traffic"] for m in pair]
        assert phases[0] == phases[1] and phases[0] in (0, 1), (cx, phases)
        for m in pair:
            g = _ghost(m)
            x, y, z = _pos(g)
            side = 1 if z > 0 else -1
            assert abs(abs(z) - world.LAMP_Z) < EPS and abs(y - decor.SIDEWALK) < EPS, (cx, z, y)
            assert (x - cx) * side > 0, (cx, x, side)  # depois da faixa para quem anda do lado dele
            r = g.props["CFrame"].r
            front = (-r[2], -r[8])  # o -Z do modelo no mundo
            arm = (r[0], r[6])  # o +X do modelo no mundo
            assert front[0] == pytest.approx(-side, abs=1e-6) and abs(front[1]) < 1e-6, (cx, side, front)
            assert arm[1] == pytest.approx(-side, abs=1e-6), (cx, side, arm)  # o braço vai para a pista
            want = street.CROSSING["shop_light"] if side == shop_side else street.CROSSING["near"]
            assert abs(abs(x - cx) - want) < EPS, (cx, side, x)


def test_traffic_light_lamps_and_hitbox(mapa):
    """As lâmpadas: em blocos (peças Vermelho, Amarelo e Verde de Neon, uma em cima da outra nessa ordem, na frente da cabeça,
    por cima da faixa da pista do lado dele) e, no modelo, as peças que se mexem (Pivot_/Axis_ de cada uma, como no
    street.SPIN). Só a Hitbox (o cilindro da coluna) colide; nenhuma peça toca nem entra em consulta, a não ser a Hitbox."""
    root, _, _ = mapa
    lights = _anchored(root, "Semaforo")
    assert len(lights) == 2 * len(common.SHOPS), len(lights)
    for m in lights:
        a = m.attributes
        for label in LAMPS:
            point, axis = street.SPIN["Semaforo"][label]
            assert f"Pivot_{label}" in a and f"Axis_{label}" in a, label
            assert (a[f"Pivot_{label}"].x, a[f"Pivot_{label}"].y, a[f"Pivot_{label}"].z) == pytest.approx(point), label
            assert (a[f"Axis_{label}"].x, a[f"Axis_{label}"].y, a[f"Axis_{label}"].z) == pytest.approx(axis), label
        gx, _, gz = _pos(_ghost(m))
        side = 1 if gz > 0 else -1
        lamps = {p.name: p for p in _parts(m) if p.name in LAMPS}
        assert set(lamps) == set(LAMPS), sorted(lamps)
        ys = [_pos(lamps[n])[1] for n in LAMPS]
        assert ys[0] > ys[1] > ys[2], ys
        for p in lamps.values():
            assert p.props["Material"].value == common.M["Neon"]
            x, y, z = _pos(p)
            # por cima do meio da pista do lado dele (o terço do meio, na largura de agora), longe da cabeça de quem passa
            assert 6 * WIDER <= abs(z) <= 12 * WIDER and y >= 7, (p.name, z, y)
            assert (x - gx) * side < 0, (p.name, x, gx)  # na frente da cabeça (o -Z do modelo), virada para quem chega
        hits = [p for p in _parts(m) if p.name == "Hitbox"]
        assert len(hits) == 1, len(hits)
        hit = hits[0]
        assert hit.props["Shape"].value == common.CYL and hit.props.get("CanTouch") is False and hit.props.get("CanQuery", True)
        hx, hy, hz = _pos(hit)
        assert abs(hx - gx) < EPS and abs(hz - gz) < EPS
        lo, hi = _aabb(hit)
        assert lo[1] <= decor.SIDEWALK + EPS and hi[1] >= decor.SIDEWALK + street.TRAFFIC["pole"][1] - EPS
        for p in _parts(m):
            if p.name != "Hitbox":
                assert p.props.get("CanCollide") is False and p.props.get("CanTouch") is False, p.name
                assert p.props.get("CanQuery") is False, p.name


# ---------------------------------------------------------------------------- as placas de rua

def _sign_labels(board):
    """[(face, [(TextKey, Position, Size)])] das SurfaceGuis da placa em blocos."""
    out = []
    for gui in board.children:
        if gui.cls != "SurfaceGui":
            continue
        labels = [(lab.attributes.get("TextKey"), lab.props["Position"].v, lab.props["Size"].v) for lab in gui.children
                  if lab.cls == "TextLabel"]
        out.append((gui.props["Face"].value, labels))
    return out


def _street_keys():
    text = _read(STRINGS)
    pt, en = text[text.index("pt = {"):text.index("en = {")], text[text.index("en = {"):]
    keys = re.compile(r'^\t\t(STREET_\w+) = "([^"]*)"', re.M)
    return dict(keys.findall(pt)), dict(keys.findall(en))


def _names_the_street(m, key):
    """A placa mostra o nome do jogo por cima, pequeno, e o da rua embaixo, dos dois lados; só a haste colide."""
    faces = _sign_labels(next(p for p in _parts(m) if p.name == "SignBoard"))
    assert sorted(f for f, _ in faces) == [decor.FACE_BACK, decor.FACE_FRONT], faces
    for _, labels in faces:
        assert [k for k, _, _ in labels] == ["GAME_NAME", key], labels
        (_, top_pos, top_size), (_, name_pos, name_size) = labels
        assert top_pos[2] == 0 and top_size[2] <= 0.4, top_size  # o nome do jogo por cima, pequeno
        assert name_pos[2] >= top_pos[2] + top_size[2] - EPS and name_size[2] > top_size[2], (name_pos, name_size)
    hits = [p for p in _parts(m) if p.name == "Hitbox"]
    assert len(hits) == 1 and hits[0].props["Shape"].value == common.CYL
    for p in _parts(m):
        if p.name != "Hitbox":
            assert p.props.get("CanCollide") is False and p.props.get("CanQuery") is False, p.name


def test_street_signs_at_the_corners(mapa):
    """As placas de rua. Na avenida: nas duas esquinas de cada faixa sem o semáforo (o outro lado da faixa, um de cada lado da avenida) e
    na entrada de cada zona aberta (o lado +Z, onde ficava a placa em blocos com o nome do jogo), na linha dos postes, com o nome da rua da
    zona (street.STREETS: o texto em PT e a chave do Strings). Em cada travessa aberta: uma, na esquina de antes para quem vem da praça, de
    frente para quem anda pela avenida, com o nome da travessa (travessas.TRAVESSAS) nas duas faces."""
    root, _, _ = mapa
    signs = _anchored(_child(root, "StreetLife"), "PlacaRua")
    corners = {n: _anchored(_child(root, f"Travessa{n}"), "PlacaRua") for n in OPEN}
    assert len(signs) == 2 * len(common.SHOPS) + len(OPEN) and all(len(one) == 1 for one in corners.values())
    assert len(_anchored(root, "PlacaRua")) == len(signs) + len(OPEN), "nenhuma placa perdida em outro lugar"
    lights = _anchored(root, "Semaforo")
    for cx, shop_side in _crossings():
        pair = [m for m in _near_crossing(signs, cx) if abs(_pos(_ghost(m))[0] - cx) < 25]
        assert sorted(1 if _pos(_ghost(m))[2] > 0 else -1 for m in pair) == [-1, 1], (cx, len(pair))
        for m in pair:
            x, y, z = _pos(_ghost(m))
            side = 1 if z > 0 else -1
            assert (x - cx) * side < 0, (cx, x, side)  # a esquina sem semáforo
            want = street.CROSSING["shop_sign"] if side == shop_side else street.CROSSING["near"]
            assert abs(abs(x - cx) - want) < EPS, (cx, side, x)
            light = next(k for k in _near_crossing(lights, cx) if _pos(_ghost(k))[2] * z > 0)
            assert abs(_pos(_ghost(light))[0] - x) > 10
    long = estica.MAPA["ZoneLength"]
    for n in OPEN:  # até 20 studs depois da entrada na planta de antes; a tira nova da zona pode cair no meio (a do Deserto cai)
        a, b = (estica.X(world.X0 + long * (n - 1) + d) for d in (0, 20))
        gate = [m for m in signs if world.zone_x0(n) <= a < _pos(_ghost(m))[0] < b and _pos(_ghost(m))[2] > 0]
        assert len(gate) == 1, (n, len(gate))
    for m in signs:
        x, y, z = _pos(_ghost(m))
        assert street.SIGN_Z == travessas.SERVICE and abs(abs(z) - street.SIGN_Z) < EPS and abs(y - decor.SIDEWALK) < EPS, (x, z)
        _names_the_street(m, street.STREETS[int((x - world.X0) // world.ZL) + 1][1])
    for n, (m,) in corners.items():
        x, y, z = _pos(_ghost(m))
        assert travessas.SIDE0 < travessas.TRAVESSAS[n]["x"] - x < travessas.MOUTH, (n, x)  # na calçada da travessa, na esquina de antes
        assert travessas.WALK0 < abs(z) < travessas.CORNER and abs(y - decor.SIDEWALK) < EPS, (n, z, y)
        assert abs(abs(_yaw(_ghost(m))) - 90) < 1e-6, (n, _yaw(_ghost(m)))  # de frente para quem anda pela avenida
        _names_the_street(m, travessas.TRAVESSAS[n]["name"][1])
    assert not [p for p in _parts(_map(root)) if p.name in ("StreetPlate", "PlatePole")]  # a placa em blocos de antes saiu


def _open_streets():
    """[(texto em PT, chave)] das ruas das zonas abertas: a da avenida e a travessa de cada uma."""
    return [street.STREETS[n] for n in OPEN] + [travessas.TRAVESSAS[n]["name"] for n in OPEN]


def test_street_names_in_pt_and_en():
    """Um nome engraçado para a rua e um para a travessa de cada zona aberta, diferentes entre si, curtos para caber na placa, em PT e EN; os
    do brief ("Rua do Pastel" e "Av. do Malote") estão lá."""
    pt, en = _street_keys()
    keys = [key for _, key in _open_streets()]
    assert len(set(keys)) == 2 * len(OPEN), keys
    assert [k for k in keys if k not in pt or k not in en] == [], "falta o nome no Strings.luau"
    assert [pt[k] for k in keys] == [text for text, _ in _open_streets()]  # o texto em blocos é o do Strings em PT
    size = {(lang, text[k]): len(text[k]) for lang, text in (("PT", pt), ("EN", en)) for k in keys if not 4 <= len(text[k]) <= 16}
    assert size == {}, f"nome fora do tamanho da placa (4 a 16 letras): {size}"
    assert {"Rua do Pastel", "Av. do Malote"} <= set(pt[k] for k in keys)
    assert len({pt[k] for k in keys}) == len({en[k] for k in keys}) == len(keys)


def test_street_signs_wear_their_zone(mapa):
    """A placa de cada rua tem a cara da entrada da zona dela (street.LOOKS, #91): todas de cores diferentes (a avenida e a travessa da mesma
    zona também: de longe se lê que são duas ruas), pintadas no modelo (Color_Placa e Color_Moldura) e nos blocos, na letra da zona (o
    pincel ou a gordinha; a travessa usa a da avenida). A letra é sempre clara na placa escura, com contraste de sobra: de noite a placa
    apaga e a letra não."""
    from test_neon import _contrast
    root, _, _ = mapa
    assert set(street.LOOKS) == {key for _, key in _open_streets()}
    assert len({plate for plate, _, _, _ in street.LOOKS.values()}) == len(street.LOOKS) == 2 * len(OPEN)
    for n in OPEN:
        assert street.LOOKS[street.STREETS[n][1]][3] == street.LOOKS[travessas.TRAVESSAS[n]["name"][1]][3] in ("hand", "fat"), n
    for m in _anchored(root, "PlacaRua"):
        board = next(p for p in _parts(m) if p.name == "SignBoard")
        labels = [i for i in _walk(board) if i.cls == "TextLabel"]
        plate, border, ink, letter = street.LOOKS[next(i for i in labels if i.name == "Name").attributes["TextKey"]]
        c = board.props["Color"]
        assert (c.r, c.g, c.b) == plate == m.attributes["Color_Placa"] and m.attributes["Color_Moldura"] == border
        for i in labels:
            t = i.props["TextColor3"]
            assert tuple(round(v * 255) for v in (t.r, t.g, t.b)) == ink and i.props["Font"].value == {"hand": decor.FONT_HAND, "fat": decor.FONT_FAT}[letter]
    dim = {key: (round(_contrast(ink, plate), 2), round(_contrast(border, plate), 2)) for key, (plate, border, ink, _) in street.LOOKS.items()
           if min(_contrast(ink, plate), _contrast(border, plate)) < 4.5 or sum(ink) <= sum(plate)}
    assert dim == {}, f"contraste (letra, moldura) abaixo de 4,5 na placa: {dim}"


# ---------------------------------------------------------------------------- a calçada continua livre

def _crossing_objects(root):
    """Os dois semáforos de cada faixa e as placas de rua: duas por faixa, uma na entrada de cada zona aberta e uma em cada travessa."""
    out = _anchored(root, "Semaforo") + _anchored(root, "PlacaRua")
    assert len(out) == 4 * len(common.SHOPS) + 2 * len(OPEN), len(out)
    return out


def test_corners_leave_the_crossing_and_the_doors_free(mapa):
    """Quem atravessa chega na calçada livre (nada do semáforo ou da placa a menos de 2 studs da frente da faixa, como os
    móveis da calçada); a folha da porta da loja, girando inteira para fora, não chega neles; o pé deles fica na calçada; e as
    pistas dos pedestres (Map.Walkways) continuam inteiras na frente de cada faixa do lado sem loja. Na boca de cada travessa vale o mesmo: a
    placa da esquina fica a 2 studs ou mais da frente da faixa dela, dos dois lados."""
    root, _, _ = mapa
    reaches = world._door_reaches(next(c for c in root.children if c.name == "Shops"))
    crossings = [cx for cx, _ in _crossings()]
    stripe = max(_size(p)[0] for n in OPEN for p in _parts(_child(root, f"Travessa{n}")) if p.name == "Zebra")  # deitada ao longo da travessa
    corner = travessas.SIDE_CROSS - stripe / 2 - 2  # |z| até onde a esquina da travessa pode ter coisa: 2 studs antes da faixa dela
    for m in _crossing_objects(root):
        for p in _parts(m):
            if not _visible(p) and p.name != "Hitbox":
                continue
            lo, hi = _aabb(p)
            if lo[1] < 3:  # o que fica na altura de quem anda (o braço passa por cima)
                assert world.WALK0 - EPS <= min(abs(lo[2]), abs(hi[2])) and max(abs(lo[2]), abs(hi[2])) <= world.WALK1 + EPS, p.name
                for cx in crossings:
                    assert lo[0] >= cx + decor.CROSSWALK_HALF + 2 - EPS or hi[0] <= cx - decor.CROSSWALK_HALF - 2 + EPS, (p.name, cx)
                for n in OPEN:
                    xc = travessas.TRAVESSAS[n]["x"]
                    away = lo[0] >= xc + travessas.MOUTH or hi[0] <= xc - travessas.MOUTH
                    assert away or max(abs(lo[2]), abs(hi[2])) <= corner + EPS, (p.name, n)
            for (hx, hz), reach in reaches:
                dx = max(lo[0] - hx, 0, hx - hi[0])
                dz = max(lo[2] - hz, 0, hz - hi[2])
                assert math.hypot(dx, dz) >= reach + 0.3, (p.name, hx, hz, round(math.hypot(dx, dz), 2))
    lanes = [p for p in _walk(_map(root)) if p.name == "Lane"]
    for cx, shop_side in _crossings():
        side = -shop_side
        ok = False
        for lane in lanes:
            x, _, z = _pos(lane)
            if z * side > 0 and abs(abs(z) - world.LANE_Z) < 1e-3:
                half = _size(lane)[0] / 2
                ok = ok or (x - half <= cx - 20 and x + half >= cx + 20)
        assert ok, (cx, side)


def test_corners_clear_of_the_street_furniture(mapa):
    """Os semáforos e as placas não encostam em outro móvel da calçada, poste, banco, lixeira, ponto de ônibus ou banca, nem no que cada zona
    pôs na rua dela (StreetZones) ou nas esquinas das travessas."""
    root, _, _ = mapa
    mine = {id(p) for m in _crossing_objects(root) for p in _parts(m)}
    others = [p for name in ("StreetLife", "AvenueDecor", "StreetZones", *(f"Travessa{n}" for n in OPEN)) for p in _parts(_child(root, name))
              if id(p) not in mine and (_visible(p) or _collides(p))]
    for m in _crossing_objects(root):
        for p in _parts(m):
            lo, hi = _aabb(p)
            if lo[1] >= 3 or not (_visible(p) or p.name == "Hitbox"):
                continue
            for q in others:
                a, b = _aabb(q)
                if a[1] >= 3 or b[1] <= decor.SIDEWALK + 0.05:
                    continue  # o que passa por cima (os braços dos postes) e o chão (a calçada, o meio-fio)
                assert not (lo[0] < b[0] - 0.1 and a[0] < hi[0] - 0.1 and lo[2] < b[2] - 0.1 and a[2] < hi[2] - 0.1), \
                    (p.name, q.name, [round(v, 1) for v in _pos(q)])


# ---------------------------------------------------------------------------- os modelos

def _block_box(name):
    """A caixa da versão em blocos do semáforo (lado +Z) e da placa, montados na origem, no frame da âncora."""
    import props
    state, boxes, anchors = common.RNG.getstate(), len(common.BOXES), len(common.ANCHORS)
    try:
        parent = Inst("Model", "Test")
        if name == "Semaforo":
            props.traffic_light(parent, 0, 0, 1, 0, y0=0)
        else:
            props.street_sign(parent, 0, 0, ("Rua de Teste", "STREET_TEST"), y0=0)
        anchor = parent.children[0]
        parts = [p for p in _walk_inst(anchor) if _is_part(p) and p.name not in ("Hitbox", "Anchor")]
        g = anchor.find("Anchor").props["CFrame"].r
        # do mundo para o frame da âncora: local X = (r00, r20), local Z = (r02, r22)
        lo, hi = [math.inf] * 3, [-math.inf] * 3
        for p in parts:
            a, b = _aabb(p)
            for cx in (a[0], b[0]):
                for cz in (a[2], b[2]):
                    lx, lz = cx * g[0] + cz * g[6], cx * g[2] + cz * g[8]
                    for axis, v in ((0, lx), (2, lz)):
                        lo[axis], hi[axis] = min(lo[axis], v), max(hi[axis], v)
            lo[1], hi[1] = min(lo[1], a[1]), max(hi[1], b[1])
        return lo, hi
    finally:
        common.RNG.setstate(state)
        del common.BOXES[boxes:]
        del common.ANCHORS[anchors:]


def test_signal_models_stats():
    """Semaforo e PlacaRua do Blender: no models.json com a Pivot, até 1.500 triângulos (rua e placa), a caixa a até 15% da
    versão em blocos em cada eixo, peças com rótulo e cor no nome; as lâmpadas do semáforo são de Neon (Vermelho em cima,
    Verde embaixo) com o centro de giro do street.SPIN; os dois têm ID no Config.Models."""
    stats = rows()
    models = dict(re.findall(r"^\t(\w+) = (\d+),", re.search(r"Config\.Models = \{(.*?)\n\}", _read(CONFIG), re.S).group(1), re.M))
    for name in ("Semaforo", "PlacaRua"):
        row = stats.get(name)
        assert row is not None, f"{name}: rode python3 avenida/art/blender/build_all.py Sinalizacao"
        assert row.get("pivot") is True and "Pivot" in row["parts"], name
        assert row["limit"] == 1500 and row["triangles"] <= 1500, (name, row["triangles"])
        painted = [p for p in row["parts"] if p != "Pivot"]
        assert len(painted) >= 3 and all(len(p.split("_")) in (2, 3) for p in painted), painted
        lo, hi = _block_box(name)
        for axis in range(3):
            size = hi[axis] - lo[axis]
            slack = 0.15 * size
            assert abs(row["size"][axis] - size) <= slack + EPS, (name, "xyz"[axis], row["size"][axis], size)
            assert abs(row["min"][axis] - lo[axis]) <= slack + EPS and abs(row["max"][axis] - hi[axis]) <= slack + EPS, \
                (name, "xyz"[axis], row["min"][axis], row["max"][axis], lo[axis], hi[axis])
        assert int(models.get(name, 0)) > 0, f"{name}: envie o modelo (roblox_assets.py --kind model)"
    sem = stats["Semaforo"]
    lamps = {label: [c for part, c in sem["part_centers"].items() if part.startswith(label + "_")] for label in LAMPS}
    for label in LAMPS:
        assert [p for p in sem["parts"] if p.startswith(label + "_") and p.endswith("_Neon")], label
        point, axis = street.SPIN["Semaforo"][label]
        assert sem["spin_axes"][label] == {"point": list(point), "axis": list(axis)}, label
    assert lamps["Vermelho"][0][1] > lamps["Amarelo"][0][1] > lamps["Verde"][0][1], lamps


def test_semaforo_and_sign_fit_their_hitbox():
    """O que o modelo põe na altura de quem anda (até 3 studs) fica a até 0,5 stud da Hitbox (o jogador não atravessa o que
    vê): o pé do semáforo e o da haste da placa."""
    models = _built_models(["Sinalizacao"])
    for name, hit in (("Semaforo", street.TRAFFIC["hit"]), ("PlacaRua", street.SIGN["hit"])):
        reach = 0.0
        for key, group in models[name].groups.items():
            if key[0] == "Pivot":
                continue
            for v in group["bm"].verts:
                if v.co.y < 3:
                    reach = max(reach, math.hypot(v.co.x, v.co.z))
        assert reach <= hit / 2 + 0.5 + 1e-3, (name, reach)


def test_street_sign_text_faces_sit_behind_the_block_faces():
    """Onde o jogo escreve (as duas faces da placa em blocos, a área inteira do texto): o primeiro que um raio de fora acerta
    no modelo é a face dele, 0,1 atrás da face em blocos (nem buraco, nem nada do modelo na frente do texto)."""
    models = _built_models(["Sinalizacao"])
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    w, h, d = street.SIGN["board"]
    y0 = street.SIGN["board_y"] - h / 2
    trees = [BVHTree.FromBMesh(g["bm"]) for k, g in models["PlacaRua"].groups.items() if k[0] != "Pivot"]
    for face, inward in ((-d / 2, 1), (d / 2, -1)):
        for i in range(9):
            for j in range(5):
                p = Vector((-w / 2 + 0.2 + (w - 0.4) * i / 8, y0 + 0.15 + (h - 0.3) * j / 4, face - inward * 1.0))
                hits = [hit[0].z for hit in (t.ray_cast(p, Vector((0, 0, inward)), 3.0) for t in trees) if hit[0] is not None]
                assert hits, f"sem face do modelo atrás do texto em {tuple(p)}"
                first = min(hits) if inward > 0 else max(hits)
                assert abs(first - (face + inward * 0.1)) <= 0.01, (tuple(p), first)


def test_worldlife_drives_the_traffic_lights():
    """A tela: Traffic na tabela HANDLERS do WorldLife (o mesmo laço, o alcance e o pcall de cada entrada), a lâmpada acesa
    pela conta do WorldLifeRules no relógio do servidor (todo mundo vê a mesma cor) e as peças Vermelho, Amarelo e Verde (os
    Models que o Swaps junta; sem modelo, as em blocos)."""
    src = _read(WORLDLIFE)
    handlers = src[src.index("local HANDLERS"):src.index("-- as rotas do céu")]
    assert re.search(r"\n\tTraffic = ", handlers)
    block = handlers[re.search(r"\n\tTraffic = ", handlers).start():]
    assert "R.TrafficLamp(" in block and "GetServerTimeNow()" in block and "W.Traffic" in block
    for label in LAMPS:
        assert f'"{label}"' in src, label
    assert src.count("RunService.Heartbeat:Connect") == 1


# ---------------------------------------------------------------------------- as casinhas do Bairro

def _houses(root):
    zone = next(c for c in _walk(_map(root)) if c.name == "Zone1Decor")
    return [m for m in zone.children if m.cls == "Model" and m.name == "House"]


def _door(m):
    """(x da porta do modelo, |z| da frente do corpo, lado, modelo, escala) de uma casinha."""
    g = _ghost(m)
    name, s = m.attributes["Model3D"], float(m.attributes.get("Model3DScale", 1))
    gx, _, gz = _pos(g)
    r = g.props["CFrame"].r
    dx, _, _ = buildings.DOOR_STEP[name]
    body = m.find("HouseBody")
    front = abs(_pos(body)[2]) - _size(body)[2] / 2
    return gx + dx * s * r[0], front, 1 if gz > 0 else -1, name, s


def _paths(root):
    zone = next(c for c in _walk(_map(root)) if c.name == "Zone1Decor")
    return [p for p in _walk(zone) if p.name == "Ruazinha"]


def test_bairro_houses_in_rows_facing_the_street(mapa):
    """As casinhas: pelo menos 11 (eram 15; quatro deram lugar à Pata Suja em 27/12, builder/small_shops.py), todas com a frente numa das fileiras (street.HOUSES["rows"], |z| da frente do corpo) e o
    meio no passo da fileira (a do meio meio passo para o lado: a ruazinha dela passa entre as da frente; a de trás no passo da
    da frente, só atrás de um lugar vazio dela, onde a ruazinha passa); numa fileira, uma não encosta na outra (o corpo e a
    cerca, 2 studs para cada lado). As fileiras e o passo são da planta de antes: estica.X e estica.Z levam cada um para a de agora."""
    root, _, _ = mapa
    H = street.HOUSES
    lines = [estica.Z(z) for z in H["rows"]]
    many = int(estica.MAPA["ZoneLength"] // H["pitch"]) + 1
    houses = _houses(root)
    assert len(houses) >= 11, len(houses)
    rows = {}
    for m in houses:
        gx = _pos(_ghost(m))[0]
        _, front, side, name, s = _door(m)
        assert name in buildings.HOUSES
        k = min(range(len(lines)), key=lambda i: abs(front - lines[i]))
        assert abs(front - lines[k]) < 1e-3, (gx, front)
        slots = [estica.X(world.X0 + H["first"] + k * H["pitch"] / 2 + i * H["pitch"]) for i in range(-1, many)]
        assert min(abs(gx - x) for x in slots) < 1e-6, (gx, k)
        rows.setdefault((side, k), []).append((gx, _size(m.find("HouseBody"))[0]))
    for key, row in rows.items():
        row.sort()
        for (x1, w1), (x2, w2) in zip(row, row[1:]):
            assert x2 - x1 >= (w1 + w2) / 2 + 2 * H["fence_out"], (key, x1, x2)
    assert {0, 1} <= {k for _, k in rows}, sorted(rows)
    for (side, k), row in rows.items():
        if k == 2:
            front = {round(x, 3) for x, _ in rows.get((side, 0), [])}
            assert not front & {round(x, 3) for x, _ in row}, (side, front)


def test_every_house_has_its_footpath(mapa):
    """Cada casinha tem uma ruazinha de pedra só dela: reta, da beira da calçada (|z| = WALK1 + GAP) até o degrau da porta do
    modelo (passa por baixo dele: TUCK), na largura e no x da porta; peça sem colisão, toque, consulta nem sombra, no nível do
    chão (o fundo no OVERLAY, o topo bem acima do xadrez e do terreno: sem cintilar)."""
    root, _, _ = mapa
    P = street.PATH
    paths = _paths(root)
    houses = _houses(root)
    assert len(paths) == len(houses), (len(paths), len(houses))
    left = list(paths)
    for m in houses:
        dx, front, side, name, s = _door(m)
        mine = [p for p in left if abs(_pos(p)[0] - dx) < 1e-3 and _pos(p)[2] * side > 0]
        assert len(mine) == 1, (dx, side, len(mine))
        p = mine[0]
        left.remove(p)
        lo, hi = _aabb(p)
        assert abs(_size(p)[0] - P["width"]) < EPS and abs(_yaw(p)) < 1e-6, _size(p)
        near, far = min(abs(lo[2]), abs(hi[2])), max(abs(lo[2]), abs(hi[2]))
        assert abs(near - (world.WALK1 + common.GAP)) < 1e-6, near
        assert abs(far - (front - street.door_gap(name, s) + P["tuck"])) < 1e-6, (name, far, front)
        assert abs(lo[1] - decor.OVERLAY) < 1e-6 and abs(hi[1] - (decor.OVERLAY + P["thick"])) < 1e-6, (lo[1], hi[1])
        assert p.props["Material"].value == common.M[P["material"]]
        for flag in ("CanCollide", "CanTouch", "CanQuery", "CastShadow"):
            assert p.props.get(flag) is False, flag
    assert left == []


def test_footpaths_do_not_flicker(mapa):
    """Nenhuma face da ruazinha coplanar com outra peça (common.check_overlaps) e o topo dela longe do topo do xadrez e do
    terreno (as camadas finas: 0,05 stud ou mais, como as outras do chão)."""
    root, _, boxes = mapa
    mine = [b for b in boxes if b[0] == "Ruazinha"]
    assert mine and all(b[4] is None for b in mine)  # conferidas como peça visível
    bad = [q for q in common.check_overlaps(boxes) if "Ruazinha" in q]
    assert bad == [], bad[:5]
    for name, (cx, cy, cz), (sx, sy, sz), ry, _ in mine:
        for face in (cy - sy / 2, cy + sy / 2):
            assert abs(face - CHECKER_TOP) >= 0.05 - EPS and abs(face - common.TERRAIN["Top"]) >= 0.05 - EPS, face


def test_footpaths_are_clear(mapa):
    """A ruazinha não passa por base, loja, nem pelo morro da tirolesa; nada que colide fica em cima dela e nada visível acima
    do chão (cerca, caixa de correio, arbusto, árvore, carro...) a não ser o degrau da própria casinha, onde ela acaba; o
    tronco das árvores da calçada fica a street.PATH["trunk"] ou mais do meio dela; e nenhum móvel da beira da calçada (banco,
    lixeira, floreira, hidrante, placa) fica na boca dela."""
    root, anchors, _ = mapa
    mp = _map(root)
    P = street.PATH
    plots = trampolines.plot_rects(common.MAP)
    shop_rects = [shops.footprint(sid) for sid in common.SHOPS]
    trunks = [(x, z) for name, (x, _, z), _, _ in anchors if name in ("ArvoreRedonda", "Pinheiro")]
    steps = {}
    for m in _houses(root):
        dx, _, side, _, _ = _door(m)
        steps[(round(dx, 3), side)] = {id(p) for p in _parts(m) if p.name == "Step"}
    assert len(_paths(root)) >= 11  # uma por casinha
    every = [p for p in _parts(mp) if p.name != "Ruazinha" and not p.name.startswith("Checker") and p.props.get("Transparency", 0) < 1 or
             (p.name == "Hitbox")]
    for path in _paths(root):
        lo, hi = _aabb(path)
        x, _, z = _pos(path)
        side = 1 if z > 0 else -1
        own = steps[(round(x, 3), side)]
        assert world.X0 < lo[0] and hi[0] < world.X0 + world.ZL
        assert trampolines.wall_gap(x, z, plots, shop_rects) > 0
        for zz in (lo[2], hi[2]):
            assert trampolines.wall_gap(x, zz, plots, shop_rects) > 1.0, (x, zz)
        mx, mz, mr = zipline.MOUND["x"], zipline.MOUND["z"], zipline.MOUND["tiers"][0][0]
        assert math.hypot(max(lo[0] - mx, 0, mx - hi[0]), max(lo[2] - mz, 0, mz - hi[2])) > mr + 2
        for tx, tz in trunks:
            if lo[2] - 3 < tz < hi[2] + 3:
                assert abs(tx - x) >= P["trunk"] - EPS, (x, tx, tz)
        for q in every:
            if id(q) in own:
                continue
            a, b = _aabb(q)
            if b[1] <= hi[1] + 0.3 and not (_collides(q) and q.name == "Hitbox"):
                continue  # outra coisa no chão (a calçada, o campinho...) não fica em cima
            if a[1] >= 3:
                continue  # por cima (copas, telhados, braços): não está no caminho de quem anda
            overlap = lo[0] < b[0] - 0.05 and a[0] < hi[0] - 0.05 and lo[2] < b[2] - 0.05 and a[2] < hi[2] - 0.05
            assert not overlap, (q.name, [round(v, 1) for v in _pos(q)], (round(x, 1), side))
        # a boca da ruazinha na calçada: nenhum móvel na beira de fora
        life = next(c for c in mp.children if c.name == "StreetLife")
        for q in _parts(life):
            if not (_visible(q) or q.name == "Hitbox"):
                continue
            a, b = _aabb(q)
            if a[1] < 3 and max(abs(a[2]), abs(b[2])) > world.LAMP_Z + 0.9 and a[2] * side > 0:
                assert b[0] <= lo[0] - 0.3 or a[0] >= hi[0] + 0.3, (q.name, round(_pos(q)[0], 1), round(x, 1))


def test_house_door_step_matches_the_model():
    """A porta e o degrau de cada casinha (buildings.DOOR_STEP: x da porta e z do meio do degrau no frame do modelo, escala 1)
    batem com o modelo do Blender (o centro da peça Degrau_ no models.json): a ruazinha acaba no degrau que se vê."""
    stats = rows()
    for name in buildings.HOUSES:
        x, z, depth = buildings.DOOR_STEP[name]
        (step,) = [c for part, c in stats[name]["part_centers"].items() if part.startswith("Degrau_")]
        assert step[0] == pytest.approx(x, abs=0.01) and step[2] == pytest.approx(z, abs=0.01), (name, step)
        assert depth > 0


def test_bairro_keeps_its_landmarks(mapa):
    """A torre do relógio, o campinho, a árvore do balanço e o parquinho (com o trampolim perto, test_builder) continuam no
    Bairro, atrás das casinhas ou do lado delas."""
    root, _, _ = mapa
    zone = next(c for c in _walk(_map(root)) if c.name == "Zone1Decor")
    names = {c.name for c in _walk(zone)}
    assert {"ClockTower", "Pitch", "TireSwing", "Playground"} <= names, sorted(names)


# ---------------------------------------------------------------------------- a prévia

def _load_export():
    spec = importlib.util.spec_from_file_location("preview_export", os.path.join(AVENIDA, "tools", "preview", "export.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_preview_exports_two_line_signs_and_the_traffic_phase(tmp_path):
    """A prévia (export.py): cada TextLabel da SurfaceGui sai no pedaço da face que o Position e o Size dele pegam (o nome do
    jogo em cima, o da rua embaixo), e a troca do semáforo leva a fase (traffic), para a foto acender a lâmpada certa."""
    import props
    common.reset()
    m = Inst("Model", "Map")
    props.street_sign(m, 10, 0, ("Rua de Teste", "STREET_TEST"), y0=0)
    props.traffic_light(m, 30, 0, -1, 1, y0=0)
    ws = Inst("Workspace", "Workspace", children=[m])
    place = tmp_path / "p.rbxlx"
    config = Inst("ModuleScript", "Config", Source=_read(CONFIG))
    write_place(str(place), [Inst("Lighting", "Lighting"), Inst("ReplicatedStorage", "ReplicatedStorage", children=[config]), ws])
    out = tmp_path / "m.json"
    import json
    _load_export().export(str(place), str(out), bases=False)
    data = json.loads(out.read_text())
    texts = [t for t in data["texts"] if t["key"] in ("GAME_NAME", "STREET_TEST")]
    assert len(texts) == 4, texts
    w, h, _ = street.SIGN["board"]
    for t in texts:
        assert t["w"] == pytest.approx(w * (1 - 2 * street.SIGN["pad"]), abs=1e-3)
        if t["key"] == "GAME_NAME":
            assert t["h"] == pytest.approx(h * street.SIGN["top"], abs=1e-3)
            assert t["c"][1] == pytest.approx(street.SIGN["board_y"] + h / 2 - h * street.SIGN["top"] / 2, abs=1e-3)
        else:
            assert t["h"] == pytest.approx(h * (1 - street.SIGN["top"]), abs=1e-3)
            assert t["c"][1] == pytest.approx(street.SIGN["board_y"] - h * street.SIGN["top"] / 2, abs=1e-3)
    (light,) = [s for s in data["swaps"] if s["name"] == "Semaforo"]
    assert light["traffic"] == 1
    assert data["life"]["traffic"] == {"Phase": 6.0, "Yellow": 2.0, "Dim": 0.25}  # o Config.WorldLife.Traffic embutido
    (sign,) = [s for s in data["swaps"] if s["name"] == "PlacaRua"]
    assert "traffic" not in sign
    common.reset()


def test_traffic_engine_check_script_compiles(tmp_path):
    """O script do avenida/tools/smoke/trafego_check.py (o WorldLife, o Swaps e os modelos de verdade, para rodar num servidor
    do Roblox) compila como Luau e leva as lâmpadas do street.SPIN. O check em si precisa da Open Cloud: rode à mão depois de
    mexer nos semáforos."""
    import shutil
    import subprocess
    lune = shutil.which("lune") or next((p for p in [os.path.expanduser("~/.local/bin/lune")] if os.path.exists(p)), None)
    if not lune:
        pytest.skip("lune não instalado")
    sys.path.insert(0, os.path.join(AVENIDA, "tools", "smoke"))
    import trafego_check
    script = trafego_check.build_script()
    for label, (p, _) in street.SPIN["Semaforo"].items():
        assert f"{label} = {{ p = Vector3.new({p[0]}, {p[1]}, {p[2]})" in script, label
    (tmp_path / "check.luau").write_text(script)
    runner = tmp_path / "compile.luau"
    runner.write_text('local fs = require("@lune/fs")\nlocal luau = require("@lune/luau")\n'
                      'local process = require("@lune/process")\nluau.compile(fs.readFile(process.args[1]))\nprint("ok")\n')
    out = subprocess.run([lune, "run", str(runner), str(tmp_path / "check.luau")], capture_output=True, text=True)
    assert out.returncode == 0 and "ok" in out.stdout, out.stderr[-2000:]


# ---------------------------------------------------------------------------- fix round 1: os carros do Bairro e as zonas

def _car_footprint(car, stats):
    """A pegada no chão (min, max) do modelo do carro parado (a caixa do models.json na escala da âncora, girada como ela): o
    modelo passa um pouco da Hitbox (test_street_models_fit_hitbox deixa até 0,5)."""
    g = _ghost(car)
    (gx, _, gz), r = _pos(g), g.props["CFrame"].r
    row = stats[car.attributes["Model3D"]]
    s = float(car.attributes.get("Model3DScale", 1))
    xs, zs = [], []
    for lx in (row["min"][0] * s, row["max"][0] * s):
        for lz in (row["min"][2] * s, row["max"][2] * s):
            xs.append(gx + lx * r[0] + lz * r[2])
            zs.append(gz + lx * r[6] + lz * r[8])
    return (min(xs), min(zs)), (max(xs), max(zs))


def test_car_drawn_box_is_the_models():
    """props.CAR_DRAWN (a caixa dos modelos de carro parado na escala 1: largura e comprimento, a maior dos três) é a do
    models.json: o Bairro afasta o carro das ruazinhas pelo tamanho do modelo, não só pela Hitbox."""
    import props
    stats = rows()
    width = max(stats[n]["size"][0] for n in props.CAR_MODELS)
    length = max(stats[n]["size"][2] for n in props.CAR_MODELS)
    assert props.CAR_DRAWN == pytest.approx((width, length), abs=1e-6), (props.CAR_DRAWN, width, length)


def test_bairro_keeps_its_parked_cars(mapa):
    """O Bairro tem pelo menos street.HOUSES["cars"] carros parados (os 5 de antes da Task 32) e pelo menos HOUSES["front_cars"]
    deles no gramado da frente da fileira da frente (o lugar "front" do world.bairro_car: entre a calçada e o terreno das
    casinhas da frente, à vista de quem passa na avenida). Nenhum fica na calçada nem na pista, perto do tronco de uma árvore,
    ou com o MODELO (a caixa do models.json na escala dele, que passa um pouco da Hitbox e a cobre em X e em Z) a menos de 0,1
    de uma ruazinha (a Hitbox o test_footpaths_are_clear já confere)."""
    root, anchors, _ = mapa
    stats = rows()
    H = street.HOUSES
    zone = next(c for c in _walk(_map(root)) if c.name == "Zone1Decor")
    cars = [m for m in _walk(zone) if m.cls == "Model" and m.name == "ParkedCar"]
    assert len(cars) >= H["cars"] == 5, len(cars)
    trunks = [(x, z) for name, (x, _, z), _, _ in anchors if name in ("ArvoreRedonda", "Pinheiro")]
    paths = [_aabb(p) for p in _paths(root)]
    front_band = (world.WALK1, estica.Z(H["rows"][0] - H["yard"][0]))  # |z| do gramado da frente da fileira da frente, na planta de agora
    front = 0
    for car in cars:
        (hit,) = [p for p in _parts(car) if p.name == "Hitbox"]
        lo, hi = _aabb(hit)
        assert min(abs(lo[2]), abs(hi[2])) >= world.WALK1 + 1, (lo, hi)  # fora da calçada e da pista
        (mx0, mz0), (mx1, mz1) = _car_footprint(car, stats)
        assert mx0 <= lo[0] and mx1 >= hi[0] and mz0 <= lo[2] and mz1 >= hi[2], ((mx0, mz0, mx1, mz1), lo, hi)
        for a, b in paths:
            gap = max(a[0] - mx1, mx0 - b[0], a[2] - mz1, mz0 - b[2])
            assert gap >= 0.1 - EPS, (car.attributes["Model3D"], round(gap, 3), (mx0, mz0, mx1, mz1))
        for tx, tz in trunks:
            assert math.hypot(max(mx0 - tx, 0, tx - mx1), max(mz0 - tz, 0, tz - mz1)) >= 0.9, (tx, tz, mx0, mx1)
        near, far = min(abs(mz0), abs(mz1)), max(abs(mz0), abs(mz1))
        front += front_band[0] <= near and far <= front_band[1]
    assert front >= H["front_cars"] == 2, front  # no gramado da frente da fileira da frente, à vista de quem passa na avenida


def _zone_boxes(root):
    folder = next(c for c in root.children if c.name == "Zones")
    out = {}
    for p in folder.children:
        (x, y, z), (sx, sy, sz) = _pos(p), _size(p)
        out[p.attributes["Zone"]] = ((x - sx / 2, y - sy / 2, z - sz / 2), (x + sx / 2, y + sy / 2, z + sz / 2))
    return out


def _inside(box, x, y, z):
    lo, hi = box
    return lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1] and lo[2] <= z <= hi[2]


def test_zone_ghosts_reach_the_side_walls(mapa):
    """As caixas de Workspace.Zones (ZoneLight, Pedestrians, o passo 1 do Tutorial e, na trilha do jogo, o clima e os bichos)
    vão de muro a muro em Z (Config.Terrain.Edge.Side, o world.EDGE dos muros), com o X e o Y de antes: quem está em pé em
    qualquer âncora de uma zona (os marcos do Bairro, que ficam atrás das casinhas, inclusive) está na caixa dela; e nenhuma
    caixa pega a praça nem um terreno de jogador (ali é a zona 0)."""
    root, _, _ = mapa
    side = int(re.search(r"Edge = \{ West = -?\d+, East = \d+, Side = (\d+) \}", _read(CONFIG)).group(1))
    assert world.EDGE == side
    boxes = _zone_boxes(root)
    assert sorted(boxes) == list(range(1, common.MAP["ZoneCount"] + 1))
    for n, (lo, hi) in boxes.items():
        assert (lo[2], hi[2]) == (-side, side), (n, lo, hi)
        assert (lo[0], hi[0]) == (world.zone_x0(n), world.zone_x0(n) + world.ZL) and (lo[1], hi[1]) == (0, 60), (n, lo, hi)
    stand = decor.FLOOR + 3  # o meio de quem está em pé ali (o HumanoidRootPart)
    mp = _map(root)
    for n in boxes:
        deco = next(c for c in mp.children if c.name == f"Zone{n}Decor")
        found = 0
        for m in _walk(deco):
            if m.cls == "Model" and "Model3D" in m.attributes:
                x, _, z = _pos(_ghost(m))
                found += 1
                assert _inside(boxes[n], x, stand, z), (n, m.attributes["Model3D"], round(x, 1), round(z, 1))
        assert found or n > 5, n  # as zonas abertas têm âncoras (a 6, em obras, ainda é de blocos: Task 33)
    bairro = next(c for c in mp.children if c.name == "Zone1Decor")
    marks = [c for c in _walk(bairro) if c.name in ("Pitch", "SlideDeck", "TireSwing", "Trampoline", "ClockTower")]
    assert {c.name for c in marks} == {"Pitch", "SlideDeck", "TireSwing", "Trampoline", "ClockTower"}
    for c in marks:
        x, _, z = _pos(_ghost(c)) if c.cls == "Model" else _pos(c)
        assert abs(z) > 120 or c.name == "ClockTower"  # fora da caixa de antes (|z| <= 120): agora dentro
        assert _inside(boxes[1], x, stand, z), (c.name, x, z)
    # a praça (o círculo de PlazaRadius) e os terrenos (retângulos girados) ficam fora de toda caixa
    plots = trampolines.plot_rects(common.MAP)
    for n, (lo, hi) in boxes.items():
        gap = math.hypot(max(lo[0], 0, -hi[0]), max(lo[2], 0, -hi[2]))
        assert gap >= common.MAP["PlazaRadius"], (n, gap)
        for cx, cz, ax, az, ha, hb in plots:
            corners = [(cx + i * ha * ax - j * hb * az, cz + i * ha * az + j * hb * ax) for i in (-1, 1) for j in (-1, 1)]
            xs, zs = [x for x, _ in corners], [z for _, z in corners]  # a caixa do terreno girado: fora dela, fora dele
            assert max(xs) < lo[0] or min(xs) > hi[0] or max(zs) < lo[2] or min(zs) > hi[2], (n, cx, cz)
