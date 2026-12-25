"""O Jardim da Madame, o labirinto de cerca viva do Bairro Nobre (builder/labirinto.py, art/blender/Labirinto.py, Shared/MazeRules, Game/Maze): o que
chega ao servidor, a cerca que não deixa atravessar, o corredor em que cabe quem corre, as saídas que dão na rua, o gramado e a cota. O desenho, a vista
e o policial que se perde são do maze_spec.luau; ao vivo, tools/smoke/labirinto_check.py."""
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "builder"))

import common  # noqa: E402
import estica  # noqa: E402
import labirinto as lab  # noqa: E402
from test_builder import PART_CLASSES, _attrs, _color, _flag, _name, _pos, _prop, _size, _walk, _workspace  # noqa: E402

ART = os.path.join(HERE, "..", "art", "blender")
SHARED = os.path.join(HERE, "..", "src", "ReplicatedStorage", "Shared")
REPETIDAS = ("SebeReta", "SebeLonga", "SebeFalsa", "SebeQuina", "SebeArco", "PodaPombo", "PodaGato", "PodaCapivara")
UNICAS = ("QuepePerdido", "MadameEstatua", "PlacaMadame", "CaminhoNobre", "CanteiroNobre")
COTA = 9000  # triângulos das peças que se repetem (mapa.md, parte 4)
CORPO, FOLGA = 1.0, 1.0  # meia largura de quem corre (o tronco tem 2) e a sobra de cada lado


@pytest.fixture(scope="module")
def mapa(tmp_path_factory):
    ws = _workspace(tmp_path_factory.mktemp("labirinto"))
    mp = next(i for i in ws.findall("Item") if _name(i) == "Map")
    return ws, mp, next(i for i in mp.findall("Item") if _name(i) == "Labirinto")


def _solidas(raiz):
    """[(nome, centro, meio tamanho, giro)] do que segura gente: tudo que colide e passa da altura do pé."""
    out = []
    for p in _walk(raiz):
        if p.get("class") in PART_CLASSES and _flag(p, "CanCollide"):
            cf = _prop(p, "CFrame")
            giro = [[float(cf.find(f"R{i}{j}").text) for j in range(3)] for i in range(3)]
            meio = [s / 2 for s in _size(p)]
            alto = sum(abs(giro[1][j]) * meio[j] for j in range(3))
            if _pos(p)[1] + alto > 0.7:
                out.append((_name(p), _pos(p), meio, giro, _prop(p, "shape") is not None and _prop(p, "shape").text == "2"))
    return out


def _dentro(solida, x, y, z):
    _, c, meio, giro, redonda = solida
    d = (x - c[0], y - c[1], z - c[2])
    a = [sum(giro[i][j] * d[i] for i in range(3)) for j in range(3)]
    if redonda:  # cilindro: o eixo é o X dele
        return abs(a[0]) <= meio[0] and math.hypot(a[1], a[2]) <= meio[1]
    return all(abs(a[j]) <= meio[j] for j in range(3))


def _bate(solidas, u, y, w):
    x, z = lab.L(u, w)
    return any(_dentro(s, x, y, z) for s in solidas)


def _vizinhas():
    """[((u, w), (u, w))]: o meio de cada par de celas sem cerca no meio; pelo arco, da cela de dentro até um passo para fora."""
    out = []
    for i in range(lab.N):
        for j in range(lab.N):
            u, w = lab.cela(i, j)
            for letra, du, dw in ((lab.GRADE[2 * i + 1][2 * j + 2], 1, 0), (lab.GRADE[2 * i + 2][2 * j + 1], 0, -1),
                                  (lab.GRADE[2 * i + 1][2 * j], -1, 0), (lab.GRADE[2 * i][2 * j + 1], 0, 1)):
                if letra == lab.ARCO or (letra == " " and (du > 0 or dw < 0)):
                    out.append(((u, w), (u + du * lab.PASSO, w + dw * lab.PASSO)))
    return out


# --------------------------------------------------------------------------------------------------------- o que chega ao servidor

def test_o_servidor_le_a_mesma_grade(mapa):
    """Os atributos do Model e o Centro são tudo que o Game/Maze lê: nenhum número do lugar mora no Config."""
    modelo = mapa[2]
    a = _attrs(modelo)
    assert a["Grade"].split("/") == lab.GRADE and len(lab.GRADE) == 13 and all(len(x) == 13 for x in lab.GRADE)
    assert (a["Zone"], a["Passo"], a["Grossa"], a["Alta"], a["Estatua"]) == (lab.ZONA, lab.PASSO, lab.GROSSA, lab.ALTA, lab.ESTATUA)
    centro = next(p for p in modelo.findall("Item") if _name(p) == "Centro")
    assert (_pos(centro)[0], _pos(centro)[2]) == lab.ORIGEM[:2] and not _flag(centro, "CanCollide")
    x0 = common.MAP["AvenueStartX"] + common.MAP["ZoneLength"] * (lab.ZONA - 1)
    assert x0 <= lab.L(-lab.MEIO, 0)[0] and lab.L(lab.MEIO, 0)[0] <= x0 + common.MAP["ZoneLength"], "cabe na zona 5: é a polícia dela que entra"
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        bloco = f.read().split("Config.Maze = {")[1].split("\n}")[0]
    # Run e Reach são do policial (a parte da velocidade dele e o braço do cassetete lá dentro), não medidas do lugar
    assert set(re.findall(r"^\t(\w+) =", bloco, re.M)) == {"Patience", "Look", "Pace", "Run", "Reach", "Ask", "Body"}


def test_medidas_do_blender_e_do_mapa_sao_as_mesmas():
    with open(os.path.join(ART, "Labirinto.py"), encoding="utf-8") as f:
        a, b, c = re.search(r"^PASSO, GROSSA, ALTA = ([\d.]+), ([\d.]+), ([\d.]+)", f.read(), re.M).groups()
    assert (float(a), float(b), float(c)) == (lab.PASSO, lab.GROSSA, lab.ALTA)


# ---------------------------------------------------------------------------------------------------- a cerca, o corredor e as saídas

def test_a_cerca_nao_deixa_atravessar_nem_pular(mapa):
    """Cada cerca do desenho tem uma parede inteira, do chão até bem acima do pulo (que sobe 6,4); a falsa, nenhuma; e só as Hitbox seguram."""
    solidas = _solidas(mapa[2])
    assert {s[0] for s in solidas} == {"Hitbox"}
    pulo = 50 ** 2 / (2 * 196.2)
    assert lab.MURO > 2 * pulo + 2
    for letras, parede in ((lab.CERCA, True), (lab.FALSA, False)):
        for deitado, i, j, quantos in lab.trechos(letras):
            for k in range(int(quantos * lab.PASSO * 2) + 1):
                passo = k / 2 / lab.PASSO
                u, w = lab.no(i, j + passo) if deitado else lab.no(i + passo, j)
                if not parede and min(passo, quantos - passo) * lab.PASSO < 1.5:
                    continue  # a ponta da falsa é a cerca que cruza
                for y in (0.8, 3.0, lab.ALTA, lab.MURO - 0.5):
                    assert _bate(solidas, u, y, w) == parede, (letras, i, j, k, y)


def test_cabe_quem_corre_com_folga(mapa):
    """Uma pessoa com 1 stud de sobra de cada lado passa por todos os corredores e arcos, sem encostar em nada do mapa (nem no banco, nem na estátua)."""
    x, z = lab.ORIGEM[:2]
    solidas = [s for s in _solidas(mapa[0]) if abs(s[1][0] - x) < 60 and abs(s[1][2] - z) < 60]
    pares = _vizinhas()
    assert len(pares) > 36
    lado = CORPO + FOLGA
    for (u1, w1), (u2, w2) in pares:
        for k in range(11):
            u, w = u1 + (u2 - u1) * k / 10, w1 + (w2 - w1) * k / 10
            for du in (-lado, 0, lado):
                for dw in (-lado, 0, lado):
                    for y in (0.8, 2.0, 3.5, 5.0):
                        assert not _bate(solidas, u + du, y, w + dw), (u, w, du, dw, y)


def test_sem_degrau_para_prender_quem_corre_encostado(mapa):
    """Rente à cerca (5 centésimos), ou o caminho está livre, ou tem outra cerca de verdade cruzando: nunca uma pontinha que prende o corpo. O pilar redondo
    do arco pode passar um pouco: nele o corpo escorrega."""
    caixas = [s for s in _solidas(mapa[2]) if s[2][1] * 2 == lab.MURO and not s[4]]
    assert len(caixas) == len(lab.trechos(lab.CERCA))
    for s in caixas:
        _, (x, _, z), (a, _, b), _, _ = s
        for face in (-1, 1):
            for k in range(int((a + b) * 8)):
                t = -1 + 2 * k / ((a + b) * 8)
                for px, pz, nx, nz in ((x + t * a, z + face * (b + 0.05), 0, face), (x + face * (a + 0.05), z + t * b, face, 0)):
                    if any(_dentro(o, px, 3.0, pz) for o in caixas if o is not s):
                        longe = any(_dentro(o, px + nx * 0.9, 3.0, pz + nz * 0.9) for o in caixas if o is not s)
                        assert longe, (round(px - lab.ORIGEM[0], 2), round(pz - lab.ORIGEM[1], 2))


def test_as_tres_saidas_dao_na_rua(mapa):
    """De cada arco dá para chegar andando ao chão da avenida: nada do mapa fecha a volta por fora (o corpo vai com meio stud de sobra)."""
    ws, x, z = mapa[0], *lab.ORIGEM[:2]
    raio, x0, z0, nx, nz = CORPO + 0.5, x - 90, z - 60, 180, 190
    cheio = set()
    for _, c, meio, giro, _ in _solidas(ws):
        if not (x0 - 20 < c[0] < x0 + nx + 20 and z0 - 20 < c[2] < z0 + nz + 20):
            if max(meio) < 40:
                continue
        alto = sum(abs(giro[1][j]) * meio[j] for j in range(3))
        if c[1] - alto > 5.2:
            continue  # passa por cima da cabeça
        ex, ez = (sum(abs(giro[i][j]) * meio[j] for j in range(3)) for i in (0, 2))
        for gx in range(max(0, math.ceil(c[0] - ex - raio - x0)), min(nx, math.floor(c[0] + ex + raio - x0)) + 1):
            for gz in range(max(0, math.ceil(c[2] - ez - raio - z0)), min(nz, math.floor(c[2] + ez + raio - z0)) + 1):
                cheio.add((gx, gz))
    saidas = [b for a, b in _vizinhas() if max(abs(b[0]), abs(b[1])) > lab.MEIO]
    assert len(saidas) == 3
    calcada = -common.MAP["AvenueWidth"] / 2
    for u, w in saidas:
        inicio = tuple(round(v) for v in (lab.L(u, w)[0] - x0, lab.L(u, w)[1] - z0))
        assert inicio not in cheio, (u, w)
        fila, visto = [inicio], {inicio}
        while fila and z0 + fila[-1][1] < calcada:
            gx, gz = fila.pop()
            for n in sorted(((gx + 1, gz), (gx - 1, gz), (gx, gz - 1), (gx, gz + 1)), key=lambda p: p[1]):
                if n not in visto and n not in cheio and 0 <= n[0] < nx and 0 <= n[1] < nz:
                    visto.add(n)
                    fila.append(n)
        assert fila, f"da saída {(u, w)} não se chega à rua"


# --------------------------------------------------------------------------------------------------------------- o jardim em volta

def test_gramado_do_bairro_nobre(mapa):
    """A grama clara na zona inteira, nenhum toco, nenhuma moita solta: só as dos portões das mansões."""
    mp = mapa[1]
    x0 = common.MAP["AvenueStartX"] + common.MAP["ZoneLength"] * (lab.ZONA - 1)
    chao = next(i for i in mp.findall("Item") if _name(i) == "Checker")
    nobre = [p for p in chao.findall("Item") if _name(p).startswith("Checker_nobre")]
    r, g, b = lab.GRAMA["color"]
    assert nobre and all(_color(p) & 0xFFFFFF == (r << 16) + (g << 8) + b for p in nobre)
    soltos, portoes = [], []
    for grupo in mp.findall("Item"):
        if _name(grupo) in ("Labirinto", "Hideouts", "HideoutDecor", "Sewers", "Critters", "Walkways"):
            continue
        for m in grupo.findall("Item"):
            nome = _name(m)
            if m.get("class") != "Model" or not (nome in lab.SOLTO or nome == "Gate"):
                continue
            partes = [p for p in _walk(m) if p.get("class") in PART_CLASSES]
            x, z = (sum(_pos(p)[k] for p in partes) / len(partes) for k in (0, 2))
            if x0 < x < x0 + common.MAP["ZoneLength"] and abs(z) > 35:
                (portoes if nome == "Gate" else soltos).append((nome, x, z))
    assert portoes
    longe = [s for s in soltos if s[0] != "Hedge" or min(math.hypot(s[1] - g[1], s[2] - g[2]) for g in portoes) > 16]
    assert not longe, longe[:5]


def test_nada_sorteia():
    """O build roda por cima do mapa pronto: um sorteio aqui mudaria o resto do mapa."""
    with open(lab.__file__, encoding="utf-8") as f:
        texto = f.read()
    assert not re.search(r"\brandom\b|\brng\b", texto)
    assert estica.lugar is not None


# --------------------------------------------------------------------------------------------------------------------- os modelos

def test_modelos_na_cota_e_registrados(mapa):
    with open(os.path.join(ART, "out", "models.json"), encoding="utf-8") as f:
        linhas = {r["name"]: r for r in json.load(f) if r["script"] == "Labirinto.py"}
    assert set(linhas) == set(REPETIDAS + UNICAS)
    assert sum(linhas[n]["triangles"] for n in REPETIDAS) <= COTA
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        ids = set(re.findall(r"^\t(\w+) = \d+,", f.read().split("Config.Models = {")[1].split("\n}")[0], re.M))
    assert set(linhas) <= ids
    usados = {_attrs(m).get("Model3D") for m in _walk(mapa[2]) if m.get("class") == "Model"} - {None}
    assert set(linhas) <= usados, "peça feita e não usada"
    for m in _walk(mapa[2]):
        if m.get("class") == "Model" and _attrs(m).get("Model3D") in linhas and _name(m) not in ("Sebe", "Quina"):
            assert any(p.get("class") in PART_CLASSES and _name(p) not in ("Anchor", "Hitbox", "Passagem") for p in _walk(m)), _name(m)  # tem a versão em blocos


def test_a_tela_conhece_toda_peca_alta(mapa):
    """O que passa da cabeça de quem corre está no Config.MazeLook.Tall (o MazeFX deixa transparente o que fica entre a câmera e a pessoa), com uma
    caixa do tamanho do modelo: nem maior que ele, nem tão pequena que ele continue tapando a tela."""
    with open(os.path.join(SHARED, "Config.luau"), encoding="utf-8") as f:
        bloco = f.read().split("Config.MazeLook = {")[1].split("\n\tTall = {")[1].split("\n\t},")[0]
    caixas = {}
    for nome, corpo in re.findall(r"(\w+) = \{((?:[^{}]|\{[^{}]*\})*)\}", bloco):
        caixas[nome] = {k: [float(x) for x in re.findall(r"-?[\d.]+", v)] for k, v in re.findall(r"(\w+) = (-?[\d.]+|\{[^{}]*\})", corpo)}
    with open(os.path.join(ART, "out", "models.json"), encoding="utf-8") as f:
        medidas = {r["name"]: (r["min"], r["max"]) for r in json.load(f) if r["script"] == "Labirinto.py"}
    altas = set()
    for m in _walk(mapa[2]):
        nome = _attrs(m).get("Model3D") if m.get("class") == "Model" else None
        if nome not in medidas or nome == "PlacaMadame":  # a placa fica por fora do arco, no alto
            continue
        escala = _attrs(m).get("Model3DScale", 1.0)
        pe = _pos(next(p for p in m.findall("Item") if _name(p) == "Anchor"))[1]
        baixo, topo = (pe + medidas[nome][k][1] * escala for k in (0, 1))
        if topo <= 5:
            continue
        altas.add(nome)
        c = caixas[nome]
        assert 0.8 * topo <= max(c.get("Bow", [0, 0])[1], c.get("Top", [lab.ALTA + 0.3])[0]) <= topo + 0.1, (nome, topo)
        assert abs(c.get("Low", [0])[0] - baixo) <= 1.2, (nome, baixo)
        ao_longo = max(c.get("Posts", [0])) * lab.PASSO + c.get("Long", [0])[0] * lab.PASSO / 2 + c.get("Extra", [0])[0]
        de_lado = c.get("Wide", [lab.GROSSA / 2 + 0.3])[0]
        for eixo, meio in ((0, ao_longo), (2, de_lado)):
            curto, longo = sorted((-medidas[nome][0][eixo] * escala, medidas[nome][1][eixo] * escala))  # (o rabo do gato sobra só de um lado)
            assert 0.6 * curto <= meio <= longo + 0.1, (nome, eixo, meio, curto, longo)
    assert altas == set(caixas), "peça alta sem caixa, ou caixa sem peça"


def test_a_grade_tem_o_que_o_dono_pediu():
    """Três entradas em arco e duas cercas falsas, cada uma com a flor amarela dos dois lados."""
    texto = "".join(lab.GRADE)
    assert texto.count("A") == 3 and sum(texto.count(c) for c in lab.FALSA) == 2
