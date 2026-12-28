"""Os modelos da OSSO DURO (fósseis) e da PÉ DE VENTO (tênis), duas das seis lojas novas (art/blender/LojaFosseis.py, LojaTenis.py, AtendentesNovosB.py e
art/icones_lojas_b.py): as medidas e os triângulos combinados com o mapa, o vão da porta, o letreiro nos dois idiomas, a luminária de vidro com a lâmpada dentro,
o pouco brilho da Cidade Neon, o caminho livre lá dentro, o item que gira sozinho, os atendentes e as figurinhas. A loja montada no mapa é conferida pelos
testes do mapa. As contas (faces, pontos) são as do test_lojas_novas_arte.py."""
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
sys.path.insert(0, HERE)
sys.path.insert(0, BLENDER)

from test_lojas_novas_arte import CAMERA, MEMBRO, PECA, PEDESTAIS, faces, pontos  # noqa: E402

LOJAS = ("Fosseis", "Tenis")
COTA = dict(Telhado=1500, Fachada=3000, Sala=4800, Mesao=1300, Vivo=700, Movel=600, Item=350)  # o teto de cada modelo (LojasNovasKit.LIMITES)
# a Pé de Vento fica na zona mais pesada do mapa: ela mesma se segura abaixo do teto
TETO = {"Fosseis": COTA, "Tenis": dict(Telhado=1400, Fachada=2200, Sala=3600, Mesao=760, Vivo=500, Movel=600, Item=350)}
PECAS = dict(Sala=20, Mesao=16, Vivo=8)  # cada cor é uma peça a mais para o celular desenhar (com a Pivot)
MOVEIS = {"Fosseis": {"MesaEscavacao": (8, 4.5, 4), "EstanteFosseis": (8, 8, 3)}, "Tenis": {"ParedeTenis": (8, 8, 2.5), "ProvadorTenis": (7, 7, 4)}}
ITENS = {"Fosseis": ("DenteDino", "OvoRachado", "CranioCristal"), "Tenis": ("CadarcoNeon", "TenisFoguete", "TenisDiamante")}
MEXE = {"Fosseis": {"TelhadoFosseis": {"Queixo"}, "VivoFosseis": {"Voador"}}, "Tenis": {"TelhadoTenis": {"AsaA", "AsaB"}, "VivoTenis": {"Par"}}}
NOMES = {"Fosseis": ("OSSO DURO", "HARD BONE"), "Tenis": ("PÉ DE VENTO", "WINDFOOT")}
# o que colide na Sala, além dos pedestais, do balcão e dos móveis: o centro e o tamanho
CORPOS = {"Fosseis": (((-15.7, 2.1, 17.8), (2.6, 4.2, 7.2)), ((15.7, 2.6, 17.8), (2.6, 5.2, 7.0))),
          "Tenis": (((-15.7, 3.4, 17.6), (2.6, 6.8, 7.2)), ((15.7, 1.6, 17.6), (2.6, 3.2, 7.6)))}
ATENDENTES = {"AtdFosseis": "Fosseis", "AtdTenis": "Tenis"}
# de onde o jogador olha cada tipo de modelo: os dois cantos da caixa em que ficam os olhos
OLHOS = {"Telhado": ((-36.0, -11.0, -45.0), (36.0, -4.0, -14.0)), "Fachada": ((-26.0, 2.0, -32.0), (26.0, 9.0, -5.0)), "Sala": ((-10.0, 5.2, 2.0), (10.0, 8.5, 24.0)),
         "Vivo": ((-10.0, 5.2, 2.0), (10.0, 8.5, 24.0)), "Mesao": ((-10.0, 4.6, 1.0), (10.0, 8.0, 11.0)), "Movel": ((-8.0, 4.4, -14.0), (8.0, 8.0, -4.0)),
         "Item": ((-7.0, 0.6, -7.0), (7.0, 4.5, 7.0))}
FIGURINHAS = ("item_dente_dino", "item_ovo_rachado", "item_cranio_cristal", "loja_fosseis", "item_cadarco_neon", "item_tenis_foguete", "item_tenis_diamante", "loja_tenis")

with open(os.path.join(BLENDER, "out", "models.json"), encoding="utf-8") as _f:
    ROWS = {row["name"]: row for row in json.load(_f)}


def modelos(loja):
    """{ nome: tipo } de tudo o que é da loja."""
    return {**{tipo + loja: tipo for tipo in ("Telhado", "Fachada", "Sala", "Mesao", "Vivo")}, **{nome: "Movel" for nome in MOVEIS[loja]}, **{nome: "Item" for nome in ITENS[loja]}}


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


def cantos(m, so=None):
    return [v for _, vs, _ in faces(m, so) for v in vs]


# ------------------------------------------------------------------------------------------------- o que vai ao Roblox
@pytest.mark.parametrize("loja,nome", TODOS)
def test_peso_pivot_e_nomes(loja, nome):
    tipo = modelos(loja)[nome]
    row = ROWS[nome]
    assert row["script"] == f"Loja{loja}.py" and row["limit"] == COTA[tipo] and row["triangles"] <= TETO[loja][tipo], (row["script"], row["limit"], row["triangles"])
    assert row.get("pivot") is True and "Pivot" in row["parts"]
    assert len(row["parts"]) <= PECAS.get(tipo, 22), len(row["parts"])
    assert all(p == "Pivot" or PECA.fullmatch(p) for p in row["parts"]), row["parts"]
    assert set(row.get("spin_axes", {})) == (MEXE[loja].get(nome, set()) if tipo != "Item" else {"Item"})
    assert os.path.exists(os.path.join(BLENDER, "out", nome + ".fbx"))


def test_a_loja_da_cidade_neon_e_a_mais_leve():
    peso = {loja: sum(ROWS[nome]["triangles"] for nome in modelos(loja)) for loja in LOJAS}
    assert peso["Tenis"] < 0.8 * peso["Fosseis"], peso


def test_cada_modelo_tem_a_linha_no_config():
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        tabela = re.search(r"^Config\.Models = \{\n(.*?)^\}", f.read(), re.S | re.M).group(1)
    for nome in [nome for _, nome in TODOS] + list(ATENDENTES):
        assert len(re.findall(rf"\b{nome} = \d+,", tabela)) == 1, nome


@pytest.mark.parametrize("loja", LOJAS)
def test_moveis_e_itens_no_tamanho(loja):
    for nome, medida in MOVEIS[loja].items():
        row = ROWS[nome]
        assert abs(row["min"][1]) <= 0.051, ("o móvel fica no chão", nome, row["min"])
        assert all(row["size"][k] <= medida[k] + 0.15 for k in range(3)) and row["size"][1] >= 0.93 * medida[1], (nome, row["size"], medida)
        assert all(abs(row["center"][k]) <= 0.12 * medida[k] for k in (0, 2)), (nome, row["center"])
    for nome in ITENS[loja]:
        row = ROWS[nome]
        assert row["spin_axes"] == {"Item": {"point": [0, 0, 0], "axis": [0, 1, 0]}} and {p.split("_")[0] for p in row["parts"]} == {"Item", "Pivot"}, nome
        assert abs(row["min"][1]) <= 0.051 and 2.1 <= row["max"][1] <= 2.85, (nome, row["min"], row["max"])
        assert all(math.hypot(x, z) <= 2.0 for x in (row["min"][0], row["max"][0]) for z in (row["min"][2], row["max"][2])) and all(abs(row[p][k]) <= 1.6 for p in ("min", "max") for k in (0, 2)), nome


# ------------------------------------------------------------------------------------------------- por fora
@pytest.mark.parametrize("loja", LOJAS)
def test_o_marco_cabe_em_cima_do_telhado(loja):
    row = ROWS["Telhado" + loja]
    lo, hi = row["min"], row["max"]
    assert -12.05 <= lo[0] and hi[0] <= 12.05 and lo[1] >= -0.05 - 1e-6 and hi[1] <= 16.05 and lo[2] >= -9.55 and hi[2] <= 4.55, (lo, hi)
    assert hi[0] - lo[0] >= 14 and hi[1] >= 11, "é ele que se vê do outro lado da praça"


def test_o_dinossauro_passa_por_cima_da_porta(desenhos):
    """O pedido da loja: a cabeça do esqueleto sai para a frente do prédio, por cima da porta."""
    m = desenhos("Fosseis")["TelhadoFosseis"]
    frente = [v for v in cantos(m) if v[2] < -6.0]
    assert frente and min(v[2] for v in frente) <= -8.0 and min(abs(v[0]) for v in frente) < 5.0, "a cabeça fica por cima da calçada, na frente da porta"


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
    assert {round(abs(v[0]), 1) for r, vs in todas if r == "Vidro" for v in vs} == {6.5, 16.5}


@pytest.mark.parametrize("loja", LOJAS)
def test_o_nome_nos_dois_idiomas(desenhos, loja):
    """As letras das duas línguas ficam na faixa do letreiro, viradas para a rua; o jogo mostra a cada um só a dele."""
    m = desenhos(loja)["Fachada" + loja]
    for lingua, nome in zip(("Pt", "En"), NOMES[loja]):
        letras = [(vs, n) for _, vs, n in faces(m, {"Nome" + lingua})]
        assert letras and list(faces(m, {"Contorno" + lingua})), lingua
        assert all(abs(v[0]) <= 12.0 and abs(v[1] - 11.68) <= 1.32 for vs, _ in letras for v in vs), lingua
        frente = [vs for vs, n in letras if n[2] < -0.9]
        larg = max(v[0] for vs in frente for v in vs) - min(v[0] for vs in frente for v in vs)
        assert frente and larg >= 1.2 * len(nome), (lingua, larg, "pequeno demais para se ler da rua")


# ------------------------------------------------------------------------------------------------- por dentro
@pytest.mark.parametrize("loja", LOJAS)
def test_a_sala_cobre_as_paredes_e_nao_fura(desenhos, loja):
    pts = cantos(desenhos(loja)["Sala" + loja])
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
def test_o_que_voa_nao_bate_em_nada(desenhos, loja):
    """O Vivo dá a volta inteira sem encostar na sala: em cada distância do eixo, ele passa por baixo do teto e das escoras, e longe do resto."""
    m = desenhos(loja)["Vivo" + loja]
    rotulo = next(iter(MEXE[loja]["Vivo" + loja]))
    px, _, pz = ROWS["Vivo" + loja]["spin_axes"][rotulo]["point"]
    longe = lambda p: math.hypot(p[0] - px, p[2] - pz)  # noqa: E731
    voa = [p for r, p in pontos(m, ((-9.0, 5.0, 1.0), (9.0, 12.5, 22.0)), 0.2) if r == rotulo] + cantos(m, {rotulo})
    raio = max(map(longe, voa))
    assert max(p[1] for p in voa) <= 11.95 and raio <= 7.0, (max(p[1] for p in voa), raio)
    anel = {}  # distância do eixo (de 0,25 em 0,25): por onde quem voa passa
    for p in voa:
        i = int(longe(p) / 0.25)
        lo, hi = anel.get(i, (99.0, -99.0))
        anel[i] = (min(lo, p[1]), max(hi, p[1]))
    for r, p in pontos(desenhos(loja)["Sala" + loja], ((px - 7.5, 5.0, pz - 7.5), (px + 7.5, 12.5, pz + 7.5)), 0.2):
        i = int(longe(p) / 0.25)
        for lo, hi in (anel[k] for k in (i - 1, i, i + 1) if k in anel and (k > 0 or i == 0)):
            assert not lo - 0.05 < p[1] < hi + 0.05, (r, p, "no caminho de quem voa")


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


def test_a_pe_de_vento_quase_nao_brilha(desenhos):
    """Pedido do dono (27/12): tirar o brilho da Cidade Neon. Fora a lâmpada dentro do vidro, de Neon só um fio fino, de cor apagada, na placa e no Cadarço Neon."""
    aceso = 0.0
    for nome, m in desenhos("Tenis").items():
        for g in m.groups.values():
            if g["material"] != "Neon" or g["label"] == "Lampada":
                continue
            assert nome in ("FachadaTenis", "CadarcoNeon"), (nome, g["label"])
            assert max(g["color"][:3]) <= 200, (nome, g["color"], "clara demais: estoura no jogo")
            aceso += sum(f.calc_area() for f in g["bm"].faces)
    assert 0 < aceso <= 3.0, aceso


@pytest.mark.parametrize("loja,nome", TODOS)
def test_nada_aparece_pelo_avesso(desenhos, loja, nome):
    """O jogo só desenha a frente das faces: uma asa ou uma folha montada ao contrário vira um buraco, e a prévia do Blender (que desenha os dois lados) não
    mostra. Foi assim que sumiram, sem ninguém notar, as asas da placa, do relógio e do pterodátilo. De onde o jogador olha, quase nenhum raio (1 em 250)
    bate primeiro no avesso de uma folha."""
    desenho = desenhos(loja)[nome]
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tipo, sorte = modelos(loja)[nome], random.Random(3)
    pts, tris, donos = [], [], []
    for g in desenho.groups.values():
        for t in g["bm"].calc_loop_triangles() if g["label"] != "Pivot" else ():
            tris.append((len(pts), len(pts) + 1, len(pts) + 2))
            donos.append(g["label"])
            pts += [Vector(q.vert.co) for q in t]
    area = [(pts[b] - pts[a]).cross(pts[c] - pts[a]).length for a, b, c in tris]
    predio = []
    if tipo == "Telhado":  # o prédio tapa o que fica por baixo do marco: a laje e a parede da frente
        for quina in (((-18, -.02, -6), (18, -.02, -6), (18, -.02, 22), (-18, -.02, 22)), ((-18, -13, -6), (18, -13, -6), (18, -.02, -6), (-18, -.02, -6))):
            predio += [(len(pts), len(pts) + 1, len(pts) + 2), (len(pts), len(pts) + 2, len(pts) + 3)]
            pts += [Vector(q) for q in quina]
    arvore = BVHTree.FromPolygons(pts, tris + predio)
    lo, hi = OLHOS[tipo]
    raios, avesso = 0, []
    while raios < 10000:
        olho = Vector([sorte.uniform(lo[k], hi[k]) for k in range(3)])
        if tipo == "Item" and math.hypot(olho.x, olho.z) < 3:
            continue
        for a, b, c in sorte.choices(tris, area, k=25):
            u, v = sorted((sorte.random(), sorte.random()))
            rumo = (pts[a] * u + pts[b] * (v - u) + pts[c] * (1 - v) - olho).normalized()
            onde, normal, i, _ = arvore.ray_cast(olho, rumo)
            raios += 1
            # a folha desenhada dos dois lados (a asa do pterodátilo, a fita do laço) não conta
            if onde is not None and i < len(tris) and normal.dot(rumo) > 1e-4 and all(q[1].dot(rumo) >= 0 for q in arvore.find_nearest_range(onde, 0.05)):
                avesso.append((donos[i], tuple(round(x, 1) for x in onde)))
    assert len(avesso) <= raios / 250, (len(avesso), raios, avesso[:: max(1, len(avesso) // 8)][:8])


# ------------------------------------------------------------------------------------------------- quem atende e as figurinhas
@pytest.mark.parametrize("nome", ATENDENTES)
def test_atendente(nome):
    row = ROWS[nome]
    rotulos = {p.split("_")[0] for p in row["parts"]} - {"Pivot"}
    assert row["script"] == "AtendentesNovosB.py" and row["triangles"] <= 1500 and len(row["parts"]) - 1 <= 22, (row["triangles"], len(row["parts"]) - 1)
    assert all(MEMBRO.match(r) for r in rotulos), rotulos
    assert {"HeadOlho", "HeadPupila", "HeadPisca", "HeadPiscaRisco", "HeadBoca"} <= rotulos, rotulos
    assert not any(p.endswith("_Neon") for p in row["parts"]), row["parts"]


def cor_da_ficha(texto, nome, tinta):
    """A cor `tinta` do atendente na ficha dele (Config.ClerkLook), em seis letras; None: a ficha ainda não está neste ramo."""
    achou = re.search(r'Model = "%s".*?\b%s = \{ (\d+), (\d+), (\d+) \}' % (nome, tinta), texto, re.S)
    return achou and "%02X%02X%02X" % tuple(map(int, achou.groups()))


@pytest.mark.parametrize("nome,tinta", [("AtdFosseis", "Glove"), ("AtdTenis", "Skin")])
def test_a_mao_do_modelo_tem_a_cor_da_ficha(nome, tinta):
    """Os dedos são do modelo e o braço é pintado pela ficha: com cores diferentes, o atendente fica com a mão de outra pessoa."""
    with open(os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared", "Config.luau"), encoding="utf-8") as f:
        ficha = cor_da_ficha(f.read(), nome, tinta)
    if ficha is None:
        pytest.skip("a ficha do atendente entra com a frente do mapa")
    dedos = {p.split("_")[1] for p in ROWS[nome]["parts"] if re.match(r"Hand[LR]Dedos_", p)}
    assert dedos == {ficha}, f"Config.ClerkLook, {nome}: {tinta} tem de ser {[tuple(bytes.fromhex(d)) for d in dedos]}, a cor da mão do modelo"


def test_atendentes_seguram_o_que_e_deles():
    """O cabo passa por dentro da mão e os dedos fecham em volta: o que está na mão não flutua quando o braço mexe."""
    pytest.importorskip("bpy")
    B = importlib.import_module("AtendentesNovosB")
    feitos = {m.name: m for m in B.build()}
    for nome, coisas in {"AtdFosseis": {"HandRCabo": 1, "HandLOsso": -1}, "AtdTenis": {"HandLCadarco": -1}}.items():
        m = feitos[nome]
        for rotulo, lado in coisas.items():
            pts = cantos(m, {rotulo})
            assert pts, (nome, rotulo)
            palma = (lado * 0.99, 1.66, 0.0)  # no boneco padrão: o settle já trouxe de volta
            assert min(math.dist(p, palma) for p in pts) <= 0.6 and min(p[2] for p in pts) < -0.15 and max(p[2] for p in pts) > -0.05, (nome, rotulo)
            dedos = cantos(m, {rotulo[:5] + "Dedos"})
            assert dedos and min(math.dist(p, palma) for p in dedos) <= 0.35, (nome, rotulo)


@pytest.mark.parametrize("nome", FIGURINHAS)
def test_figurinha(nome):
    Image = pytest.importorskip("PIL.Image")
    with Image.open(os.path.join(AVENIDA, "art", "icons", nome + ".png")) as im:
        assert im.size == (512, 512) and im.mode == "RGBA"
        alfa = im.getchannel("A")
        assert all(alfa.getpixel(p) == 0 for p in ((2, 2), (509, 2), (2, 509), (509, 509))), "o fundo é transparente"
        x0, y0, x1, y1 = alfa.getbbox()
        assert max(x1 - x0, y1 - y0) >= 400, "pequena demais na lista"
