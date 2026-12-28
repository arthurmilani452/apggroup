"""As lojinhas por dentro (art/blender/Sala*.py: a sala, o balcão e o que se mexe de cada uma), medidas na forma desenhada: cabem na loja,
deixam livres o caminho, os pedestais e o lugar do caixa, e o que avança para dentro da sala tem colisão. O quadro é o do modelo: a origem no
piso, no meio da parede da frente, x para o lado, z para o fundo, y para cima. A loja que ainda não tem modelo fica só com os blocos."""
import importlib
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
BLENDER = os.path.normpath(os.path.join(HERE, "..", "art", "blender"))
sys.path.insert(0, BLENDER)

from test_smallshops_map import IDS, _frame, _parts, _rooms, mapa, small  # noqa: E402, F401

with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as _f:
    ROWS = {row["name"]: row for row in json.load(_f)}
PRONTAS = [sid for sid in IDS if f"Sala{sid}" in ROWS]
CORES = dict(Sala=20, Mesao=16, Vivo=8)  # cada cor é uma peça a mais para o celular desenhar
MEIA, FUNDO, TETO = 17.0, 27.0, 12.0  # as faces de dentro das paredes e o teto
CABECA, OMBRO = 6.5, 5.6  # a altura do caminho livre e a do boneco (acima dela só passa quem pula: a mão-francesa da prateleira)
CAIXA = (1.5, 13.8, 16.2, 3.2)  # o caixa registrador: meia largura, de z a z, e o tampo
CAMERA = ((-10.5, OMBRO, 3.0), (10.5, 8.8, 24.0))  # por onde a câmera passa: 6 a 8 studs atrás e acima da cabeça de quem está no balcão
CAMADA = 0.02  # a folga entre duas camadas do piso: mais juntas do que isto, uma pisca na outra de longe


def _pontos(m, passo=0.4, onde=None):
    """(rótulo, (x, y, z)) espalhados pelas faces desenhadas, a cada `passo` studs; onde: só as faces que passam por esta caixa."""
    for g in m.groups.values():
        if g["label"] == "Pivot":
            continue
        for f in g["bm"].faces:
            vs = [tuple(v.co) for v in f.verts]
            if onde and any(max(v[k] for v in vs) < onde[0][k] or min(v[k] for v in vs) > onde[1][k] for k in range(3)):
                continue
            for b, c in zip(vs[1:], vs[2:]):
                a = vs[0]
                n = min(90, max(1, math.ceil(max(math.dist(a, b), math.dist(b, c), math.dist(a, c)) / passo)))
                for i in range(n + 1):
                    for j in range(n + 1 - i):
                        u, v = i / n, j / n
                        p = tuple(a[k] + (b[k] - a[k]) * u + (c[k] - a[k]) * v for k in range(3))
                        if not onde or all(onde[0][k] <= p[k] <= onde[1][k] for k in range(3)):
                            yield g["label"], p


@pytest.fixture(scope="module")
def desenhos():
    pytest.importorskip("bpy")
    feitos = {}

    def pega(sid):
        if sid not in feitos:
            modulo = importlib.import_module(ROWS[f"Sala{sid}"]["script"][:-3])
            feitos[sid] = {m.name: m for m in modulo.build()}
        return feitos[sid]

    return pega


def test_padaria_is_drawn():
    assert "Padaria" in PRONTAS


@pytest.mark.parametrize("sid", PRONTAS)
def test_weight_and_colors(sid):
    """Os três (na Relojoaria, quatro) modelos no limite do contrato, com a Pivot no piso e poucas cores."""
    for name, limit in small.rooms(sid).items():
        row = ROWS[name]
        assert row["triangles"] <= limit, (name, row["triangles"], limit)
        kind = next(k for k in CORES if name.startswith(k))
        assert row.get("pivot") is True and len(row["parts"]) <= CORES[kind], (name, len(row["parts"]))
        assert row["min"][1] >= -0.1, (name, row["min"])


@pytest.mark.parametrize("sid", PRONTAS)
def test_room_fits_between_the_walls(desenhos, sid):
    """Nada atravessa as paredes, o teto nem o piso (até 0,1), e a sala cobre as três paredes, o teto e o chão."""
    m = desenhos(sid)[f"Sala{sid}"]
    lo, hi = (-MEIA, 0.0, 0.0), (MEIA, TETO, FUNDO)
    pts = [p for g in m.groups.values() if g["label"] != "Pivot" for v in g["bm"].verts for p in [tuple(v.co)]]
    for p in pts:
        assert all(lo[k] - 0.1 <= p[k] <= hi[k] + 0.1 for k in range(3)), p
    for k, want in ((0, -MEIA), (0, MEIA), (1, 0.0), (1, TETO), (2, FUNDO)):
        assert min(abs(p[k] - want) for p in pts) <= 0.2, ("xyz"[k], want, "ficou o bloco liso à mostra")


@pytest.mark.parametrize("sid", PRONTAS)
def test_way_in_and_around_is_free(desenhos, sid):
    """Do piso à cabeça: o corredor de 8 da porta até o balcão e 3,5 studs em volta dos pedestais, sem nada desenhado."""
    m = desenhos(sid)[f"Sala{sid}"]
    for label, (x, y, z) in _pontos(m, onde=((-MEIA, 0.35, 1.2), (MEIA, CABECA, FUNDO))):
        assert not (abs(x) < 4.0 and z < 13.0), (label, x, y, z)
        for _, u, d in small.SPOTS:
            assert math.hypot(x - u, z - d) >= 3.5, (label, x, y, z, "colado no pedestal")


@pytest.mark.parametrize("sid", PRONTAS)
def test_nothing_hangs_in_front_of_the_camera(desenhos, sid):
    """No meio da sala nada desce do teto até a altura da câmera (panela, lustre, trilho, o que gira): ela fica atrás e acima do boneco."""
    for name in small.rooms(sid):  # só o que mora dentro da sala: o roteiro das de 27/12 desenha também o telhado, a fachada, os móveis e os itens, cada um no quadro dele
        if not name.startswith("Mesao"):
            baixo = [(label, tuple(round(v, 2) for v in p)) for label, p in _pontos(desenhos(sid)[name], onde=CAMERA)]
            assert baixo == [], (name, baixo[:5])


@pytest.mark.parametrize("sid", PRONTAS)
def test_floor_layers_do_not_flicker(desenhos, sid):
    """O que é pintado no piso (ladrilho, desenho, sujeira) fica pelo menos 0,02 acima ou abaixo do que tem outra cor no mesmo lugar."""
    casas, planos = {}, []
    for key, g in desenhos(sid)[f"Sala{sid}"].groups.items():
        for f in g["bm"].faces if g["label"] != "Pivot" else ():
            vs = [tuple(v.co) for v in f.verts]
            ys = [v[1] for v in vs]
            if max(ys) < 0.4 and max(ys) - min(ys) < 1e-3:
                planos.append((key, g["label"], ys[0], [(v[0], v[2]) for v in vs]))
                for i in range(math.floor(min(v[0] for v in vs)), math.floor(max(v[0] for v in vs)) + 1):
                    for j in range(math.floor(min(v[2] for v in vs)), math.floor(max(v[2] for v in vs)) + 1):
                        casas.setdefault((i, j), []).append(len(planos) - 1)
    assert planos, "a sala não tem piso"

    def dentro(x, z, poly):
        sim = False
        for (xa, za), (xb, zb) in zip(poly, poly[1:] + poly[:1]):
            if (za > z) != (zb > z) and x < xa + (z - za) * (xb - xa) / (zb - za):
                sim = not sim
        return sim

    piscam = set()
    for key, label, y, poly in planos:
        cx, cz = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
        for px, pz in [(cx, cz)] + [(cx + (p[0] - cx) * t, cz + (p[1] - cz) * t) for p in poly for t in (0.5, 0.97)]:
            for i in casas.get((math.floor(px), math.floor(pz)), ()):
                outra, nome, h, q = planos[i]
                if outra != key and abs(h - y) < CAMADA - 1e-4 and dentro(px, pz, q):
                    piscam.add((label, round(y, 3), nome, round(h, 3)))
    assert piscam == set()


@pytest.mark.parametrize("sid", PRONTAS)
def test_what_sticks_out_of_the_wall_has_a_body(desenhos, mapa, sid):  # noqa: F811
    """O que passa de 0,9 da parede, na altura do boneco, fica dentro de uma peça que colide (a da Sala ou a de um dos dois móveis)."""
    _, _, models, _ = mapa
    solids = [_frame(sid, lo, hi) for part in models[sid].findall("Item") if part.get("class") == "Model"
              for n, solid, lo, hi in _parts(part) if solid]
    folga = 0.45  # a barriga redonda do que está dentro da caixa que colide
    fora = []
    for label, p in _pontos(desenhos(sid)[f"Sala{sid}"], onde=((-MEIA, 0.35, 0.0), (MEIA, OMBRO, FUNDO))):
        if MEIA - abs(p[0]) <= 0.95 or FUNDO - p[2] <= 0.95 or p[2] <= 0.6 + 0.95:
            continue
        if not any(all(abs(p[k] - c[k]) <= s[k] / 2 + folga for k in range(3)) for c, s in solids):
            fora.append((label, tuple(round(v, 2) for v in p)))
    assert fora == [], fora[:8]


@pytest.mark.parametrize("sid", PRONTAS)
def test_counter_wraps_the_solid_one(desenhos, sid):
    """O balcão desenhado cobre o que colide (8 x 3, invisível), passa pouco dele, e o tampo fica plano e livre onde o caixa registrador pousa."""
    m = desenhos(sid)[f"Mesao{sid}"]
    pts = list(_pontos(m, 0.3))
    corpo = [p for _, p in pts if 0.3 < p[1] < 2.9]
    assert min(p[0] for p in corpo) <= -3.9 and max(p[0] for p in corpo) >= 3.9, "o boneco bate no ar, do lado"
    assert min(p[2] for p in corpo) <= 13.6 and max(p[2] for p in corpo) >= 16.4, "o boneco bate no ar, na frente ou atrás"
    for label, (x, _, z) in pts:
        assert abs(x) <= 5.55 and 12.95 <= z <= 16.75, (label, x, z)
    meia, z0, z1, tampo = CAIXA
    em_cima = [(label, p) for label, p in pts if abs(p[0]) < meia and z0 < p[2] < z1 and p[1] > tampo - 0.3]
    assert em_cima and all(abs(p[1] - tampo) <= 0.05 for _, p in em_cima if p[1] > tampo - 0.05), em_cima[:3]
    assert max(p[1] for _, p in em_cima) >= tampo - 0.02, "o caixa ia flutuar"


@pytest.mark.parametrize("sid", PRONTAS)
def test_what_moves_cuts_nothing(desenhos, sid):
    """O que gira dá a volta inteira dentro da sala sem cortar parede, viga nem enfeite (o trilho e o eixo onde ele se apoia não contam)."""
    toca = {"Trilho", "Eixo"}
    for name in small.rooms(sid):
        if not name.startswith("Vivo"):
            continue
        m, row = desenhos(sid)[name], ROWS[name]
        assert set(row["spin_axes"]) == {g["label"] for g in m.groups.values()} - {"Pivot"}, name
        for label, spin in row["spin_axes"].items():
            (cx, cy, cz), axis = spin["point"], spin["axis"]
            if abs(axis[1]) < 0.99:
                continue  # deitado: a máquina em volta dele é que confere
            volta = {}
            for _, (x, y, z) in _pontos(m, 0.25):
                r = math.hypot(x - cx, z - cz)
                assert cx - r >= -MEIA and cx + r <= MEIA and cz - r >= 0.6 and cz + r <= FUNDO and y <= TETO + 0.05, (name, r, y)
                key = (round(r / 0.25), round(y / 0.25))
                volta[key] = True
            batidas = [(lab, (round(x, 2), round(y, 2), round(z, 2))) for lab, (x, y, z) in _pontos(desenhos(sid)[f"Sala{sid}"], 0.25)
                       if lab not in toca and (round(math.hypot(x - cx, z - cz) / 0.25), round(y / 0.25)) in volta and math.hypot(x - cx, z - cz) > 0.9]
            assert batidas == [], (name, label, batidas[:5])
