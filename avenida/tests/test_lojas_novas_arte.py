"""Os modelos do PATA SUJA (pet shop) e da ONDA BRABA (surf), as duas primeiras lojas novas (art/blender/LojaPetShop.py, LojaSurf.py, AtendentesNovos.py e
art/icones_lojas.py): as medidas e os triângulos combinados com o mapa, o vão da porta, o letreiro nos dois idiomas, a luminária de vidro com a lâmpada dentro,
o caminho livre lá dentro, o item que gira sozinho, os rótulos dos atendentes e as figurinhas. A loja montada no mapa é conferida pelos testes do mapa."""
import importlib
import json
import math
import os
import random
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.normpath(os.path.join(HERE, ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, BLENDER)

LOJAS = ("PetShop", "Surf")
# os triângulos: a zona do PetShop é a mais cheia do mapa e fica com menos
TETO = {"PetShop": dict(Telhado=1300, Fachada=2800, Sala=4500, Mesao=1100, Vivo=600, Movel=550, Item=330),
        "Surf": dict(Telhado=1500, Fachada=3000, Sala=4800, Mesao=1300, Vivo=700, Movel=600, Item=350)}
CORES = dict(Sala=20, Mesao=16, Vivo=8)  # cada cor é uma peça a mais para o celular desenhar
MOVEIS = {"PetShop": {"BanheiraPet": (8, 7, 4), "CasinhasPet": (8, 8, 3.5)}, "Surf": {"RackPranchas": (8, 8.5, 3), "AraraBoias": (8, 7.5, 3.5)}}
ITENS = {"PetShop": ("Coleira", "AquarioBravo", "OssoOuro"), "Surf": ("PeDePato", "PranchaTubarao", "ConchaPerola")}
MEXE = {"PetShop": {"TelhadoPetShop": {"Rabo"}, "VivoPetShop": {"Roda"}}, "Surf": {"TelhadoSurf": {"Tubarao"}, "VivoSurf": {"Ciranda"}}}
NOMES = {"PetShop": ("PATA SUJA", "MUDDY PAW"), "Surf": ("ONDA BRABA", "WILD WAVE")}
# o que colide na Sala, além dos pedestais, do balcão e dos móveis: o centro e o tamanho
CORPOS = {"PetShop": (((-15.7, 1.8, 17.8), (2.6, 3.6, 7.6)), ((15.7, 3.6, 17.8), (2.6, 7.2, 7.6))),
          "Surf": (((-15.7, 1.2, 17.8), (2.6, 2.4, 7.6)), ((15.9, 3.9, 17.8), (2.2, 5.4, 7.0)))}
PEDESTAIS = ((-10.5, 9.5), (10.5, 9.5), (0.0, 20.5))
CAMERA = ((-10.5, 5.6, 3.0), (10.5, 8.8, 24.0))
ATENDENTES = ("AtdPetShop", "AtdSurf")
FIGURINHAS = ("item_coleira", "item_aquario_bravo", "item_osso_ouro", "loja_petshop", "item_pe_de_pato", "item_prancha_tubarao", "item_concha_perola", "loja_surf")
PECA = re.compile(r"[A-Z]\w*?_[0-9A-F]{6}(_(Metal|Glass|Neon))?")
MEMBRO = re.compile(r"^(Head|Torso|Hip|Root|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")

with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as _f:
    ROWS = {row["name"]: row for row in json.load(_f)}


def modelos(loja):
    """{ nome: (tipo, triângulos) } de tudo o que é da loja."""
    out = {tipo + loja: (tipo, TETO[loja][tipo]) for tipo in ("Telhado", "Fachada", "Sala", "Mesao", "Vivo")}
    out.update({nome: ("Movel", TETO[loja]["Movel"]) for nome in MOVEIS[loja]})
    out.update({nome: ("Item", TETO[loja]["Item"]) for nome in ITENS[loja]})
    return out


TODOS = [(loja, nome) for loja in LOJAS for nome in modelos(loja)]


@pytest.fixture(scope="module")
def desenhos():
    pytest.importorskip("bpy")
    feitos = {}

    def pega(loja):
        if loja not in feitos:
            feitos[loja] = {m.name: m for m in importlib.import_module("Loja" + loja).build()}
        return feitos[loja]

    return pega


def faces(m, so=None):
    """(rótulo, [pontos], normal) das faces desenhadas."""
    for g in m.groups.values():
        if g["label"] != "Pivot" and (so is None or g["label"] in so):
            g["bm"].normal_update()
            for f in g["bm"].faces:
                yield g["label"], [tuple(v.co) for v in f.verts], tuple(f.normal)


def pontos(m, caixa, passo=0.4):
    """(rótulo, ponto) espalhados pelas faces, dentro da caixa."""
    lo, hi = caixa
    for rotulo, vs, _ in faces(m):
        if any(max(v[k] for v in vs) < lo[k] or min(v[k] for v in vs) > hi[k] for k in range(3)):
            continue
        a = vs[0]
        for b, c in zip(vs[1:], vs[2:]):
            n = min(90, max(1, math.ceil(max(math.dist(a, b), math.dist(b, c), math.dist(a, c)) / passo)))
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    p = tuple(a[k] + (b[k] - a[k]) * i / n + (c[k] - a[k]) * j / n for k in range(3))
                    if all(lo[k] <= p[k] <= hi[k] for k in range(3)):
                        yield rotulo, p


# ------------------------------------------------------------------------------------------------- o que vai ao Roblox
@pytest.mark.parametrize("loja,nome", TODOS)
def test_peso_pivot_e_nomes(loja, nome):
    tipo, teto = modelos(loja)[nome]
    row = ROWS[nome]
    assert row["script"] == f"Loja{loja}.py" and row["limit"] == teto and row["triangles"] <= teto, (row["script"], row["triangles"], teto)
    assert row.get("pivot") is True and "Pivot" in row["parts"]
    assert len(row["parts"]) - 1 <= CORES.get(tipo, 22), len(row["parts"])
    assert all(p == "Pivot" or PECA.fullmatch(p) for p in row["parts"]), row["parts"]
    assert set(row.get("spin_axes", {})) == (MEXE[loja].get(nome, set()) if tipo != "Item" else {"Item"})
    assert os.path.exists(os.path.join(BLENDER, "out", nome + ".fbx"))


def test_cada_modelo_tem_a_linha_no_config():
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        tabela = re.search(r"^Config\.Models = \{\n(.*?)^\}", f.read(), re.S | re.M).group(1)
    for nome in [nome for _, nome in TODOS] + list(ATENDENTES):
        assert len(re.findall(rf"\b{nome} = \d+,", tabela)) == 1, nome


@pytest.mark.parametrize("loja", LOJAS)
def test_moveis_e_itens_no_tamanho(loja):
    for nome, medida in MOVEIS[loja].items():
        row = ROWS[nome]
        assert abs(row["min"][1]) <= 0.051, "o móvel fica no chão"
        assert all(row["size"][k] <= medida[k] + 0.15 for k in range(3)) and row["size"][1] >= 0.93 * medida[1], (nome, row["size"], medida)
        assert all(abs(row["center"][k]) <= 0.12 * medida[k] for k in (0, 2)), (nome, row["center"])
    for nome in ITENS[loja]:
        row = ROWS[nome]
        assert row["spin_axes"] == {"Item": {"point": [0, 0, 0], "axis": [0, 1, 0]}} and {p.split("_")[0] for p in row["parts"]} == {"Item", "Pivot"}, nome
        assert abs(row["min"][1]) <= 0.051 and 2.1 <= row["max"][1] <= 2.85, (nome, row["min"], row["max"])
        assert all(abs(row[ponta][k]) <= 1.6 for ponta in ("min", "max") for k in (0, 2)), (nome, row["min"], row["max"])


# ------------------------------------------------------------------------------------------------- por fora
@pytest.mark.parametrize("loja", LOJAS)
def test_o_marco_cabe_em_cima_do_telhado(loja):
    row = ROWS["Telhado" + loja]
    lo, hi = row["min"], row["max"]
    assert -12.05 <= lo[0] and hi[0] <= 12.05 and lo[1] >= -0.05 - 1e-6 and hi[1] <= 16.05 and lo[2] >= -9.55 and hi[2] <= 4.55, (lo, hi)
    assert hi[0] - lo[0] >= 18 and hi[1] >= 11, "é ele que se vê do outro lado da praça"


@pytest.mark.parametrize("loja", LOJAS)
def test_fachada(desenhos, loja):
    m = desenhos(loja)["Fachada" + loja]
    todas = [(r, vs) for r, vs, _ in faces(m)]
    xs, ys, zs = ([v[k] for _, vs in todas for v in vs] for k in range(3))
    assert abs(max(xs) - min(xs) - 36) <= 0.1 and abs(max(ys) - 13) <= 0.05 and min(ys) >= -0.05 and min(zs) >= -3.55 and max(zs) <= 0.65, (min(xs), max(xs), max(ys), min(zs), max(zs))
    for r, vs in todas:
        assert not all(abs(v[0]) < 4.98 and v[1] < 9.98 for v in vs), (r, vs, "tapa a porta")
        assert min(v[2] for v in vs) > -2.05 or min(v[1] for v in vs) >= 9.9, (r, vs, "pega em quem passa na calçada")
        if r != "Vidro":
            assert not all(8.5 < abs(v[0]) < 14.5 and 4.8 < v[1] < 8.4 for v in vs), (r, vs, "tapa a vitrine")
    vidro = [vs for r, vs in todas if r == "Vidro"]
    assert {round(abs(v[0]), 1) for vs in vidro for v in vs} == {6.5, 16.5}


@pytest.mark.parametrize("loja", LOJAS)
def test_o_nome_nos_dois_idiomas(desenhos, loja):
    """As letras das duas línguas ficam na faixa do letreiro, viradas para a rua; o jogo mostra a cada um só a dele."""
    m = desenhos(loja)["Fachada" + loja]
    for lingua, nome in zip(("Pt", "En"), NOMES[loja]):
        letras = [(vs, n) for _, vs, n in faces(m, {"Nome" + lingua})]
        assert letras, lingua
        assert all(abs(v[0]) <= 12.0 and abs(v[1] - 11.68) <= 1.32 for vs, _ in letras for v in vs), lingua
        frente = [vs for vs, n in letras if n[2] < -0.9]
        larg = max(v[0] for vs in frente for v in vs) - min(v[0] for vs in frente for v in vs)
        assert frente and larg >= 1.2 * len(nome), (lingua, larg, "pequeno demais para se ler da rua")


# ------------------------------------------------------------------------------------------------- por dentro
@pytest.mark.parametrize("loja", LOJAS)
def test_a_sala_cobre_as_paredes_e_nao_fura(desenhos, loja):
    pts = [v for _, vs, _ in faces(desenhos(loja)["Sala" + loja]) for v in vs]
    lo, hi = (-17.0, 0.0, 0.0), (17.0, 12.0, 27.0)
    assert all(lo[k] - 0.1 <= p[k] <= hi[k] + 0.1 for p in pts for k in range(3))
    for k, quer in ((0, -17.0), (0, 17.0), (1, 0.0), (1, 12.0), (2, 27.0)):
        assert min(abs(p[k] - quer) for p in pts) <= 0.2, ("xyz"[k], quer)


@pytest.mark.parametrize("loja", LOJAS)
def test_da_para_andar_e_enxergar(desenhos, loja):
    """O corredor até o balcão e a volta dos pedestais livres, nada na altura da câmera, e o que avança da parede está onde há colisão."""
    m = desenhos(loja)["Sala" + loja]
    for r, (x, y, z) in pontos(m, ((-17.0, 0.35, 1.2), (17.0, 6.5, 27.0))):
        assert not (abs(x) < 4.0 and z < 13.0), (r, x, y, z)
        assert all(math.hypot(x - u, z - d) >= 3.5 for u, d in PEDESTAIS), (r, x, y, z)
    for nome in ("Sala" + loja, "Vivo" + loja):
        assert next(pontos(desenhos(loja)[nome], CAMERA), None) is None, nome
    for r, p in pontos(m, ((-17.0, 0.35, 0.0), (17.0, 5.6, 27.0))):
        encostado = 17.0 - abs(p[0]) <= 0.95 or 27.0 - p[2] <= 0.95 or p[2] <= 1.55
        assert encostado or any(all(abs(p[k] - c[k]) <= t[k] / 2 + 0.45 for k in range(3)) for c, t in CORPOS[loja]), (r, p)


@pytest.mark.parametrize("loja", LOJAS)
def test_o_piso_nao_pisca(desenhos, loja):
    """Duas camadas pintadas no piso ficam a pelo menos 0,02 uma da outra."""
    planos = []
    for chave, g in desenhos(loja)["Sala" + loja].groups.items():
        for f in g["bm"].faces if g["label"] != "Pivot" else ():
            vs = [tuple(v.co) for v in f.verts]
            if max(v[1] for v in vs) < 0.4 and max(v[1] for v in vs) - min(v[1] for v in vs) < 1e-3:
                planos.append((chave, g["label"], vs[0][1], [(v[0], v[2]) for v in vs]))
    assert planos

    def dentro(x, z, poly):
        sim = False
        for (xa, za), (xb, zb) in zip(poly, poly[1:] + poly[:1]):
            if (za > z) != (zb > z) and x < xa + (z - za) * (xb - xa) / (zb - za):
                sim = not sim
        return sim
    for chave, rotulo, y, poly in planos:
        x, z = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
        for outra, nome, h, q in planos:
            assert outra == chave or abs(h - y) >= 0.02 - 1e-4 or not dentro(x, z, q), (rotulo, y, nome, h)


@pytest.mark.parametrize("loja", LOJAS)
def test_o_balcao_embrulha_o_que_colide(desenhos, loja):
    pts = [p for _, p in pontos(desenhos(loja)["Mesao" + loja], ((-9.0, -1.0, 9.0), (9.0, 9.0, 20.0)), 0.3)]
    corpo = [p for p in pts if 0.3 < p[1] < 2.9]
    assert min(p[0] for p in corpo) <= -3.9 and max(p[0] for p in corpo) >= 3.9 and min(p[2] for p in corpo) <= 13.6 and max(p[2] for p in corpo) >= 16.4
    assert all(abs(p[0]) <= 5.55 and 12.95 <= p[2] <= 16.75 for p in pts)
    tampo = [p[1] for p in pts if abs(p[0]) < 1.5 and 13.8 < p[2] < 16.2 and p[1] > 3.15]
    assert tampo and max(tampo) <= 3.25 and max(tampo) >= 3.18, "é onde o caixa registrador pousa"


@pytest.mark.parametrize("loja", LOJAS)
def test_luminaria_de_vidro_com_a_lampada_dentro(desenhos, loja):
    """Pedido do dono: o vidro da luminária é transparente (rótulo Globo) e a lâmpada acesa, pequena, aparece dentro. Nada mais acende na sala."""
    m = desenhos(loja)["Sala" + loja]
    rotulos = {(g["label"], g["material"]) for g in m.groups.values()}
    assert ("Globo", "Glass") in rotulos and {r for r, mat in rotulos if mat == "Neon"} == {"Lampada"}, rotulos
    vidros = [tuple(sum(v[k] for v in vs) / len(vs) for k in range(3)) for _, vs, _ in faces(m, {"Globo"})]
    for _, vs, _ in faces(m, {"Lampada"}):
        c = tuple(sum(v[k] for v in vs) / len(vs) for k in range(3))
        assert sum(math.dist(c, v) < 1.4 for v in vidros) >= 6, (c, "lâmpada fora do vidro")


# de onde o jogador olha cada modelo: a câmera dentro da loja, a rua, a volta do item
OLHOS = {"Sala": ((-10.0, 5.2, 2.0), (10.0, 8.5, 24.0)), "Vivo": ((-10.0, 5.2, 2.0), (10.0, 8.5, 24.0)), "Mesao": ((-10.0, 4.6, 1.0), (10.0, 8.0, 11.0)),
         "Fachada": ((-26.0, 2.0, -32.0), (26.0, 9.0, -5.0)), "Movel": ((-8.0, 4.4, -14.0), (8.0, 8.0, -4.0)), "Item": ((-7.0, 0.6, -7.0), (7.0, 4.5, 7.0))}


@pytest.mark.parametrize("loja", LOJAS)
def test_nada_aparece_pelo_avesso(desenhos, loja):
    """O jogo só desenha a frente das faces: uma viga ou um canto de teto montado ao contrário vira um buraco, e a prévia do Blender (que desenha os
    dois lados) não mostra. Aqui, de onde o jogador olha, quase nenhum raio (1 em 80) bate primeiro no avesso de uma folha."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    sorte = random.Random(3)
    for nome, (tipo, _) in modelos(loja).items():
        if tipo == "Telhado":
            continue  # da rua, o prédio tapa o que fica por baixo
        pts, tris, donos = [], [], []
        for g in desenhos(loja)[nome].groups.values():
            for t in g["bm"].calc_loop_triangles() if g["label"] != "Pivot" else ():
                tris.append((len(pts), len(pts) + 1, len(pts) + 2))
                donos.append(g["label"])
                pts += [Vector(q.vert.co) for q in t]
        arvore = BVHTree.FromPolygons(pts, tris)
        area = [(pts[b] - pts[a]).cross(pts[c] - pts[a]).length for a, b, c in tris]
        lo, hi = OLHOS[tipo]
        raios, avesso = 0, []
        while raios < 5000:
            olho = Vector([sorte.uniform(lo[k], hi[k]) for k in range(3)])
            if tipo == "Item" and math.hypot(olho.x, olho.z) < 3:
                continue
            for a, b, c in sorte.choices(tris, area, k=25):
                u, v = sorted((sorte.random(), sorte.random()))
                rumo = (pts[a] * u + pts[b] * (v - u) + pts[c] * (1 - v) - olho).normalized()
                onde, normal, i, _ = arvore.ray_cast(olho, rumo)
                raios += 1
                # a folha desenhada dos dois lados (uma nadadeira, uma fita) não conta
                if onde is not None and normal.dot(rumo) > 1e-4 and all(q[1].dot(rumo) >= 0 for q in arvore.find_nearest_range(onde, 0.05)):
                    avesso.append((donos[i], tuple(round(x, 1) for x in onde)))
        assert len(avesso) <= raios / 80, (nome, len(avesso), raios, avesso[:8])


# ------------------------------------------------------------------------------------------------- quem atende e as figurinhas
@pytest.mark.parametrize("nome", ATENDENTES)
def test_atendente(nome):
    row = ROWS[nome]
    rotulos = {p.split("_")[0] for p in row["parts"]} - {"Pivot"}
    assert row["script"] == "AtendentesNovos.py" and row["triangles"] <= 1500 and len(row["parts"]) - 1 <= 22, (row["triangles"], len(row["parts"]) - 1)
    assert all(MEMBRO.match(r) for r in rotulos), rotulos
    assert {"HeadOlho", "HeadPupila", "HeadPisca", "HeadPiscaRisco", "HeadBoca"} <= rotulos, rotulos


@pytest.mark.parametrize("nome", FIGURINHAS)
def test_figurinha(nome):
    Image = pytest.importorskip("PIL.Image")
    with Image.open(os.path.join(AVENIDA, "art", "icons", nome + ".png")) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alfa = im.getchannel("A")
        assert all(alfa.getpixel(p) == 0 for p in ((2, 2), (509, 2), (2, 509), (509, 509))), "o fundo é transparente"
        x0, y0, x1, y1 = alfa.getbbox()
        assert max(x1 - x0, y1 - y0) >= 400, "pequena demais na lista"
