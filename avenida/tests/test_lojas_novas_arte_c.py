"""Os modelos da TREM VELHO (antiquário, bairro nobre) e da MOEDA FORTE (câmbio, centro financeiro): art/blender/LojaAntiquario.py, LojaCambio.py,
AtendentesNovosC.py e art/icones_lojas_c.py. Confere o que o mapa espera deles (medidas, triângulos, nomes das peças, o vão da porta, o caminho livre lá
dentro, onde encosta o que colide) e o que o dono pediu (letreiro nos dois idiomas, luminária de vidro com a lâmpada dentro, piso que não pisca)."""
import importlib
import json
import math
import os
import random
import re
import sys

import pytest

AVENIDA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BLENDER = os.path.join(AVENIDA, "art", "blender")
sys.path.insert(0, BLENDER)

LOJAS = ("Antiquario", "Cambio")
TETO = dict(Telhado=1500, Fachada=3000, Sala=4800, Mesao=1300, Vivo=700, Movel=600, Item=350)  # triângulos
A_VISTA = 2300  # a fachada guarda o letreiro das duas línguas, e cada jogador só vê o dele
CORES = dict(Sala=20, Mesao=16, Vivo=8)  # cada cor é uma peça a mais para o celular desenhar
MOVEIS = {"Antiquario": {"PianoVelho": (8, 6.5, 4), "CristaleiraVelha": (7.5, 8.5, 3)}, "Cambio": {"CofreMoedas": (7, 8, 4), "MaquinaMoedas": (5.5, 8.5, 4)}}
ITENS = {"Antiquario": ("VasoRachado", "QuadroCapivara", "CoroaRei"), "Cambio": ("Cofrinho", "BarraOuro", "MoedaGigante")}
MEXE = {"TelhadoAntiquario": {"Disco"}, "VivoAntiquario": {"Bailarina"}, "TelhadoCambio": {"Topo"}, "VivoCambio": {"Moeda"}}
NOMES = {"Antiquario": ("TREM VELHO", "OLD STUFF"), "Cambio": ("MOEDA FORTE", "BIG COIN")}
# o que colide na sala, encostado nas paredes: o centro e o tamanho (os mesmos do mapa)
CORPOS = {"Antiquario": (((-15.7, 2.3, 17.8), (2.6, 4.6, 7.4)), ((15.7, 2.6, 17.8), (2.6, 5.2, 7.0))),
          "Cambio": (((-15.7, 1.9, 17.8), (2.6, 3.8, 7.2)), ((15.7, 1.7, 17.8), (2.6, 3.4, 7.2)))}
PEDESTAIS = ((-10.5, 9.5), (10.5, 9.5), (0.0, 20.5))
CAMERA = ((-10.5, 5.6, 3.0), (10.5, 8.8, 24.0))
# de onde o jogador olha cada modelo: a rua, a câmera dentro da loja, a volta do item no pedestal
OLHOS = {"Telhado": ((-36.0, -11.0, -45.0), (36.0, -4.0, -14.0)), "Fachada": ((-26.0, 2.0, -32.0), (26.0, 9.0, -5.0)), "Sala": ((-10.0, 5.2, 2.0), (10.0, 8.5, 24.0)),
         "Vivo": ((-10.0, 5.2, 2.0), (10.0, 8.5, 24.0)), "Mesao": ((-10.0, 4.6, 1.0), (10.0, 8.0, 11.0)), "Movel": ((-8.0, 4.4, -14.0), (8.0, 8.0, -4.0)),
         "Item": ((-7.0, 0.6, -7.0), (7.0, 4.5, 7.0))}
ATENDENTES = ("AtdAntiquario", "AtdCambio")
FIGURINHAS = ("item_vaso_rachado", "item_quadro_capivara", "item_coroa_rei", "loja_antiquario", "item_cofrinho", "item_barra_ouro", "item_moeda_gigante", "loja_cambio")
PECA = re.compile(r"[A-Z]\w*?_[0-9A-F]{6}(_(Metal|Glass|Neon))?")
MEMBRO = re.compile(r"^(Head|Torso|Hip|Root|(?:Arm|Fore|Hand|Leg|Shin|Foot)[RL])[A-Z][A-Za-z0-9]*$")

with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as _f:
    ROWS = {row["name"]: row for row in json.load(_f)}


def modelos(loja):
    """{ nome: tipo } de tudo o que é da loja."""
    return {**{tipo + loja: tipo for tipo in ("Telhado", "Fachada", "Sala", "Mesao", "Vivo")}, **{n: "Movel" for n in MOVEIS[loja]}, **{n: "Item" for n in ITENS[loja]}}


TODOS = [(loja, nome) for loja in LOJAS for nome in modelos(loja)]
por_loja = pytest.mark.parametrize("loja", LOJAS)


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
    """(rótulo, ponto) espalhados pelas faces, dentro da caixa: uma face grande também é vista no meio, e não só nos cantos."""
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
    tipo, row = modelos(loja)[nome], ROWS[nome]
    assert row["script"] == f"Loja{loja}.py" and row["limit"] == TETO[tipo] and row["triangles"] <= TETO[tipo], (row["script"], row["triangles"], TETO[tipo])
    assert row.get("pivot") is True and "Pivot" in row["parts"]
    assert len(row["parts"]) - 1 <= CORES.get(tipo, 22), len(row["parts"])
    assert all(p == "Pivot" or PECA.fullmatch(p) for p in row["parts"]), row["parts"]
    assert set(row.get("spin_axes", {})) == ({"Item"} if tipo == "Item" else MEXE.get(nome, set()))
    assert os.path.exists(os.path.join(BLENDER, "out", nome + ".fbx"))


@por_loja
def test_a_fachada_que_cada_um_ve_e_leve(loja):
    row = ROWS["Fachada" + loja]
    assert set(row["languages"]) == {"Pt", "En"} and row["triangles"] - min(row["languages"].values()) <= A_VISTA, (row["triangles"], row["languages"])


def test_cada_modelo_tem_a_linha_no_config():
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        tabela = re.search(r"^Config\.Models = \{\n(.*?)^\}", f.read(), re.S | re.M).group(1)
    for nome in [nome for _, nome in TODOS] + list(ATENDENTES):
        assert len(re.findall(rf"\b{nome} = \d+,", tabela)) == 1, nome


@por_loja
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


@por_loja
def test_nada_aparece_pelo_avesso(desenhos, loja):
    """O jogo só desenha a frente das faces: uma viga, uma cortina ou uma tecla montada ao contrário vira um buraco, e a prévia do Blender (que desenha os
    dois lados) não mostra. Aqui, de onde o jogador olha, quase nenhum raio (1 em 60) bate primeiro no avesso de uma folha."""
    pytest.importorskip("bpy")
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    sorte = random.Random(3)
    for nome, tipo in modelos(loja).items():
        pts, tris, donos = [], [], []
        for g in desenhos(loja)[nome].groups.values():
            for t in g["bm"].calc_loop_triangles() if g["label"] != "Pivot" else ():
                tris.append((len(pts), len(pts) + 1, len(pts) + 2))
                donos.append(g["label"])
                pts += [Vector(q.vert.co) for q in t]
        area = [(pts[b] - pts[a]).cross(pts[c] - pts[a]).length for a, b, c in tris]
        predio = []
        if tipo == "Telhado":  # o prédio tapa o que fica por baixo: a laje e a parede da frente
            for quina in (((-18, -.02, -6), (18, -.02, -6), (18, -.02, 22), (-18, -.02, 22)), ((-18, -13, -6), (18, -13, -6), (18, -.02, -6), (-18, -.02, -6))):
                predio += [(len(pts), len(pts) + 1, len(pts) + 2), (len(pts), len(pts) + 2, len(pts) + 3)]
                pts += [Vector(q) for q in quina]
        arvore = BVHTree.FromPolygons(pts, tris + predio)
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
                # a folha desenhada dos dois lados (a saia da bailarina, uma fita) não conta
                if onde is not None and i < len(tris) and normal.dot(rumo) > 1e-4 and all(q[1].dot(rumo) >= 0 for q in arvore.find_nearest_range(onde, 0.05)):
                    avesso.append((donos[i], tuple(round(x, 1) for x in onde)))
        assert len(avesso) <= raios / 60, (nome, len(avesso), raios, avesso[:8])


# ------------------------------------------------------------------------------------------------- por fora
@por_loja
def test_o_marco_cabe_em_cima_do_telhado(desenhos, loja):
    row = ROWS["Telhado" + loja]
    lo, hi = row["min"], row["max"]
    assert -12.05 <= lo[0] and hi[0] <= 12.05 and lo[1] >= -0.05 - 1e-6 and hi[1] <= 16.05 and lo[2] >= -9.55 and hi[2] <= 4.55, (lo, hi)
    assert hi[0] - lo[0] >= 16 and hi[1] >= 11, "é ele que se vê do outro lado da praça"
    for r, p in pontos(desenhos(loja)["Telhado" + loja], ((-13.0, -1.0, -10.0), (13.0, 0.29, -6.02))):
        raise AssertionError((r, p, "na frente da parede o marco só passa por cima do letreiro"))


@por_loja
def test_fachada(desenhos, loja):
    todas = [(r, vs) for r, vs, _ in faces(desenhos(loja)["Fachada" + loja])]
    xs, ys, zs = ([v[k] for _, vs in todas for v in vs] for k in range(3))
    assert abs(max(xs) - min(xs) - 36) <= 0.1 and abs(max(ys) - 13) <= 0.05 and min(ys) >= -0.05 and min(zs) >= -3.55 and max(zs) <= 0.65, (min(xs), max(xs), max(ys), min(zs), max(zs))
    for r, vs in todas:
        assert not all(abs(v[0]) < 4.98 and v[1] < 9.98 for v in vs), (r, vs, "tapa a porta")
        assert min(v[2] for v in vs) > -2.05 or min(v[1] for v in vs) >= 9.9, (r, vs, "pega em quem passa na calçada")
        if r != "Vidro":
            assert not all(8.5 < abs(v[0]) < 14.5 and 4.8 < v[1] < 8.4 for v in vs), (r, vs, "tapa a vitrine")
    assert {round(abs(v[0]), 1) for r, vs in todas if r == "Vidro" for v in vs} == {6.5, 16.5}


@por_loja
def test_o_nome_nos_dois_idiomas(desenhos, loja):
    """As letras das duas línguas ficam na faixa do letreiro, viradas para a rua; o jogo mostra a cada um só a dele."""
    m = desenhos(loja)["Fachada" + loja]
    for lingua, nome in zip(("Pt", "En"), NOMES[loja]):
        letras = [(vs, n) for _, vs, n in faces(m, {"Nome" + lingua})]
        assert letras, lingua
        assert all(abs(v[0]) <= 12.0 and abs(v[1] - 11.68) <= 1.32 for vs, _ in letras for v in vs), lingua
        frente = [v[0] for vs, n in letras if n[2] < -0.9 for v in vs]
        assert frente and max(frente) - min(frente) >= 1.2 * len(nome), (lingua, "pequeno demais para se ler da rua")


# ------------------------------------------------------------------------------------------------- por dentro
@por_loja
def test_a_sala_cobre_as_paredes_e_nao_fura(desenhos, loja):
    pts = [v for _, vs, _ in faces(desenhos(loja)["Sala" + loja]) for v in vs]
    lo, hi = (-17.0, 0.0, 0.0), (17.0, 12.0, 27.0)
    assert all(lo[k] - 0.1 <= p[k] <= hi[k] + 0.1 for p in pts for k in range(3))
    for k, quer in ((0, -17.0), (0, 17.0), (1, 0.0), (1, 12.0), (2, 27.0)):
        assert min(abs(p[k] - quer) for p in pts) <= 0.2, ("xyz"[k], quer)


@por_loja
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


@por_loja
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


@por_loja
def test_o_balcao_embrulha_o_que_colide(desenhos, loja):
    pts = [p for _, p in pontos(desenhos(loja)["Mesao" + loja], ((-9.0, -1.0, 9.0), (9.0, 9.0, 20.0)), 0.3)]
    corpo = [p for p in pts if 0.3 < p[1] < 2.9]
    assert min(p[0] for p in corpo) <= -3.9 and max(p[0] for p in corpo) >= 3.9 and min(p[2] for p in corpo) <= 13.6 and max(p[2] for p in corpo) >= 16.4
    assert all(abs(p[0]) <= 5.55 and 12.95 <= p[2] <= 16.75 for p in pts)
    tampo = [p[1] for p in pts if abs(p[0]) < 1.4 and 13.8 < p[2] < 16.0 and p[1] > 3.15]
    assert tampo and max(tampo) <= 3.25 and max(tampo) >= 3.18, "é onde o caixa registrador pousa"


@por_loja
@pytest.mark.parametrize("tipo", ("Sala", "Mesao"))
def test_luminaria_de_vidro_com_a_lampada_dentro(desenhos, loja, tipo):
    """Pedido do dono: o vidro da luminária é transparente (rótulo Globo) e a lâmpada acesa, pequena, aparece dentro. Nada mais acende lá dentro."""
    m = desenhos(loja)[tipo + loja]
    rotulos = {(g["label"], g["material"]) for g in m.groups.values()}
    assert ("Globo", "Glass") in rotulos and {r for r, mat in rotulos if mat == "Neon"} == {"Lampada"}, rotulos
    meio = lambda vs: tuple(sum(v[k] for v in vs) / len(vs) for k in range(3))  # noqa: E731
    vidros = [meio(vs) for _, vs, _ in faces(m, {"Globo"})]
    for _, vs, _ in faces(m, {"Lampada"}):
        assert sum(math.dist(meio(vs), v) < 1.4 for v in vidros) >= 6, (meio(vs), "lâmpada fora do vidro")


# ------------------------------------------------------------------------------------------------- quem atende e as figurinhas
@pytest.mark.parametrize("nome", ATENDENTES)
def test_atendente(nome):
    row = ROWS[nome]
    rotulos = {p.split("_")[0] for p in row["parts"]} - {"Pivot"}
    assert row["script"] == "AtendentesNovosC.py" and row["triangles"] <= 1500 and len(row["parts"]) - 1 <= 22, (row["triangles"], len(row["parts"]) - 1)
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
