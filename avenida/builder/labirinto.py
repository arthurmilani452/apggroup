"""
O JARDIM DA MADAME: o labirinto de cerca viva do Bairro Nobre (zona 5, lado de z negativo), no fim da Rua do Troco. A rua da travessa acaba na
pracinha do chafariz e o arco florido fica logo atrás dela, no mesmo eixo: quem olha da avenida vê a entrada.

Para que serve: DESPISTAR. O servidor (Game/Maze, com as contas de Shared/MazeRules) lê a GRADE nos atributos do Model Workspace.Map.Labirinto e
o lugar na peça fantasma Centro; nenhum número daqui mora no Config. Lá dentro o policial só enxerga em linha reta, e as duas cercas falsas (as da
florzinha amarela) deixam a pessoa passar e o policial não.

O desenho (GRADE) é escrito à mão, sem sorteio: uma letra por nó, por cerca e por cela, com a frente (a rua) na primeira linha e o x crescendo para
a direita.
  + nó   - | cerca   ~ ! cerca falsa   A arco (saída)   espaço passagem
Ele tem três saídas, nenhum beco (toda cela tem pelo menos dois caminhos sem usar as falsas), nenhuma reta maior que quatro celas, e cada cerca
falsa corta um caminho de mais de quinze celas. O test_labirinto.py e o maze_spec.luau conferem.

Os modelos são do art/blender/Labirinto.py; por baixo, a versão em blocos. Cada trecho reto de cerca é uma Hitbox só, comprida, e várias peças de um
ou dois passos encostadas (o desenho das pontas se encaixa). Nada aqui sorteia: o build roda no fim do build_world, por cima do mapa pronto, tira o
enfeite do terreno dele e a bagunça do gramado da zona (tocos e arbustos soltos), e o resto do mapa não sai do lugar.
"""
import common
import decor
import estica
import nature
from common import box, ghost
from decor import B, C, D, frame
from rbxlx import Color, Content, Inst
from swap import anchor, hitbox

ORIGEM = (1041.3, -133.0, 0.0)  # o meio do labirinto (x, z) e o giro em Y: é só trocar isto para ele inteiro mudar de lugar
ZONA = 5
PASSO, GROSSA, ALTA = 10.4, 2.4, 6.2  # de meio a meio de cerca, a grossura e a altura (o corredor fica com 8)
MURO = 20.0  # até onde a cerca segura: ninguém pula por cima dela (o pulo do jogo sobe 6,4) nem anda no topo, onde a polícia não alcança
GRADE = """
+-+-+-+A+-+-+
|     |     |
+ +-+ + +-+ +
|   |       |
+-+ +-+-+-+~+
|   |     | A
+ + +   + + +
A |     |   |
+~+-+-+-+ +-+
|       |   |
+ +-+ + +-+ +
|     |     |
+-+-+-+-+-+-+
""".strip("\n").split("\n")
N = len(GRADE) // 2  # celas por lado
MEIO = N * PASSO / 2  # do meio até a linha das cercas de fora
CERCA, FALSA, ARCO = "-|", "~!", "A"

PISO = 0.1  # o topo do pedrisco (o xadrez do gramado fica em 0)
PEDRISCO, BORDA = (240, 226, 194), (250, 242, 224)
FOLHA, FOLHA_CLARA, FOLHA_ESCURA = (80, 170, 76), (122, 198, 84), (50, 134, 68)
OURO, CREME, ROSA, VINHO = (255, 200, 58), (255, 246, 226), (255, 118, 170), (134, 34, 78)
MARMORE, PANO = (242, 234, 226), (44, 42, 58)

# Os bichos em cima dos pilares: (linha e coluna do nó na grade, modelo, giro: 180 olha para a rua, escala). O quepe é a piada: o guarda que nunca
# achou a saída
BICHOS = ((0, 0, "PodaPombo", 164, 1.12), (0, N, "PodaGato", 196, 1.12), (3, 2, "PodaCapivara", 225, 1.1), (3, 4, "QuepePerdido", 135, 1.0))
BICHO_Y = {"QuepePerdido": 6.55}  # em cima da copa; os bichos entram um palmo na folhagem
# O que é do jardim em volta, no frame do labirinto (u, w), com w = 0 no meio e a frente em +MEIO: os canteiros ao longo da cerca da frente e os
# postes dourados dos lados do arco
EIXO = (GRADE[0].index("A") // 2 + 0.5 - N / 2) * PASSO  # o u do arco da frente
CANTEIROS = tuple((EIXO + du, MEIO + 4.7, 90.0 if du < 0 else -90.0) for du in (-25.6, -14.4, 14.4))
ESTATUA = 4.6  # a grossura da estátua do meio: ela colide e tapa a vista do policial
LONGE = 170.0  # até onde a estátua aparece (CullAt, como o miúdo do Config.Details): ela fica atrás das cercas, e de longe ninguém a vê
BANCO = (8.1, -5.2)  # o banco da pracinha (u, w): no canto, encostado na cerca, fora do caminho de quem corre
PLACA = (10.1, 2.35)  # a placa do arco da frente: a altura do meio dela e quanto fica na frente da linha da cerca
POSTES = ((EIXO - 8.0, MEIO + 3.0), (EIXO + 8.0, MEIO + 3.0))
ARVORES = ((EIXO - 23.0, MEIO + 16.0, 20.0), (EIXO + 23.0, MEIO + 16.0, 200.0))  # o par de ipês dos lados da pracinha do chafariz (u, w, giro)
IPE = (244, 148, 200)
GRAMA = dict(color=(150, 218, 108), image="gramado_nobre", tile=24.0, spare="xadrez_bairro")  # a grama clara da zona (spare: enquanto a dela não tem ID)
SOLTO = ("LawnStump", "Hedge", "Flowers", "LawnTuft", "TopiaryArch")  # a bagunça do gramado: tocos, moitas, tufos e arcos soltos no meio do nada


def L(u, w):
    """(x, z) no mapa do ponto (u, w) do frame do labirinto."""
    return frame(*ORIGEM)(u, w)


def no(linha, coluna):
    """(u, w) do nó da grade (linha e coluna de 0 a N)."""
    return coluna * PASSO - MEIO, MEIO - linha * PASSO


def cela(linha, coluna):
    """(u, w) do meio da cela (linha e coluna de 0 a N - 1)."""
    return no(linha + 0.5, coluna + 0.5)


def trechos(letras):
    """[(deitado, linha, coluna, quantos)]: os trechos retos feitos das `letras`, a partir do nó (linha, coluna), para a direita (deitado) ou para
    baixo."""
    out = []
    for deitado in (True, False):
        for i in range(N + 1):
            k = 0
            while k < N:
                j = k
                while j < N and (GRADE[2 * i][2 * j + 1] if deitado else GRADE[2 * j + 1][2 * i]) in letras:
                    j += 1
                if j > k:
                    out.append((True, i, k, j - k) if deitado else (False, k, i, j - k))
                k = j + 1 if j == k else j
    return out


def pilares():
    """[(linha, coluna)] dos nós que pedem o pilar: as quinas e as pontas soltas (onde nenhum trecho passa reto e nenhum arco encosta)."""
    out = []
    for i in range(N + 1):
        for j in range(N + 1):
            cima, baixo = (GRADE[2 * i - 1][2 * j] if i else " "), (GRADE[2 * i + 1][2 * j] if i < N else " ")
            esq, dir_ = (GRADE[2 * i][2 * j - 1] if j else " "), (GRADE[2 * i][2 * j + 1] if j < N else " ")
            volta = cima + baixo + esq + dir_
            if ARCO in volta or not volta.strip():
                continue
            if (cima != " " and baixo != " ") or (esq != " " and dir_ != " "):
                continue
            out.append((i, j))
    return out


def limpa(m):
    """Tira o enfeite do terreno do labirinto e da frente dele e a bagunça solta do gramado da zona 5 (a cerca viva dos portões das mansões fica);
    devolve [(nome, x, z)] do que saiu."""
    contas = estica.Contas()
    x0 = common.MAP["AvenueStartX"] + common.MAP["ZoneLength"] * (ZONA - 1)
    grupos = [g for g in m.children if g.name not in ("Hideouts", "HideoutDecor", "Sewers", "Critters", "Walkways")]
    pes = []
    for grupo in grupos:
        for prop in grupo.children:
            if prop.cls == "Model" and not prop.name.startswith("Travessa"):
                try:
                    pes.append((grupo, prop, *estica.lugar(prop)))
                except RuntimeError:  # sem peça nenhuma
                    continue
    portoes = [(x, z) for _, prop, x, z in pes if prop.name == "Gate"]

    def sai(prop, x, z):
        cx, cz, _ = ORIGEM
        if abs(x - cx) < MEIO + 4.5 and -MEIO - 4.5 < z - cz < MEIO + 10.5:
            return True  # em cima do labirinto e da saída dele
        if prop.name in ("Tree", "LawnTree") and any(abs(x - L(u, w)[0]) + abs(z - L(u, w)[1]) < 12 for u, w, _ in ARVORES):
            return True  # o par de ipês entra no lugar
        solto = prop.name in SOLTO and x0 < x < x0 + common.MAP["ZoneLength"] and abs(z) > 35
        return solto and not (prop.name == "Hedge" and any(abs(z - gz) < 1 and abs(x - gx) < 14 for gx, gz in portoes))

    fora = []
    for grupo, prop, x, z in pes:
        if sai(prop, x, z):
            fora.append((prop.name, round(x, 1), round(z, 1)))
            contas.esquecer(prop)
            grupo.children.remove(prop)
    contas.feche()
    return fora


def gramado(m, ids):
    """A grama da zona inteira, mais clara: as mesmas peças do xadrez, com a cor e a imagem novas."""
    chao = next((c for c in m.children if c.name == "Checker"), None)
    for p in chao.children if chao else ():
        if p.name.startswith("Checker_nobre"):
            p.props["Color"] = Color.rgb(*GRAMA["color"])
            textura = p.children[0].props
            if ids.get(GRAMA["image"]):
                textura.update(Texture=Content(ids[GRAMA["image"]]), StudsPerTileU=GRAMA["tile"], StudsPerTileV=GRAMA["tile"])
            elif ids.get(GRAMA["spare"]):
                textura["Texture"] = Content(ids[GRAMA["spare"]])


def _peca(pai, nome, modelo, u, w, ry=0.0, y0=0.0, **kw):
    """Um Model `nome` em (u, w), já com a âncora do modelo do Blender; a versão em blocos entra depois."""
    m = Inst("Model", nome)
    x, z = L(u, w)
    anchor(m, modelo, round(x, 3), y0, round(z, 3), ry=(ORIGEM[2] + ry) % 360, **kw)
    pai.add(m)
    return m


def _bloco(m, nome, u, w, y, su, h, sw, cor, mat="Grass", ry=0.0):
    x, z = L(u, w)
    return D(m, nome, x, y, z, su, h, sw, cor, mat, ry=ORIGEM[2] + ry, exact=True)


def _medida(deitado, i, j, quantos):
    """(u, w, comprimento) de um trecho reto, do nó (i, j) para a direita ou para baixo; na ponta que tem pilar ele fecha a quina, rente à cerca que
    cruza (um degrau ali, por menor que fosse, prenderia quem corre encostado)."""
    postes = pilares()
    a = GROSSA / 2 if (i, j) in postes else 0.0
    b = GROSSA / 2 if ((i, j + quantos) if deitado else (i + quantos, j)) in postes else 0.0
    meio = (quantos + (b - a) / PASSO) / 2
    return (*(no(i, j + meio) if deitado else no(i + meio, j)), quantos * PASSO + a + b)


def _giro(deitado, i, j):
    """O giro das peças de uma linha da grade: todas da mesma linha olham para o mesmo lado (as bolotas da emenda moram só na ponta +X de cada
    peça), e uma linha sim, outra não, de costas, para o desenho não se repetir de um corredor para o outro."""
    return (0 if deitado else 90) + 180 * ((i if deitado else j) % 2)


def _caixa(deitado, comp):
    """(tamanho no X, no Z) de um trecho de cerca de comprimento `comp`."""
    return (comp, GROSSA) if deitado else (GROSSA, comp)


def cercas(pai):
    """Os trechos de cerca: as peças de dois passos e, no trecho ímpar, uma de um. O bloco do trecho inteiro mora na primeira peça; a Hitbox dele,
    uma só, cobre também os pilares das pontas."""
    for vez, (deitado, i, j, quantos) in enumerate(trechos(CERCA)):
        k, primeira = 0, True
        pecas = ["SebeLonga"] * (quantos // 2)
        if quantos % 2:
            pecas.insert(vez % (len(pecas) + 1), "SebeReta")
        for modelo in pecas:
            passos = 2 if modelo == "SebeLonga" else 1
            u, w = no(i, j + k + passos / 2) if deitado else no(i + k + passos / 2, j)
            m = _peca(pai, "Sebe", modelo, u, w, _giro(deitado, i, j))
            if primeira:
                bu, bw, comp = _medida(deitado, i, j, quantos)
                # na quina, as que se cruzam não têm a mesma altura nem a ponta rente à face da outra (cintila); a Hitbox, sim, vai até o fim
                sx, sz = _caixa(deitado, comp - 0.1)
                _bloco(m, "Hedge", bu, bw, 2.5, sx, 5.0 if deitado else 4.96, sz, FOLHA)
                x, z = L(bu, bw)
                C(m, "HedgeTop", x, 5.0, z, comp - 0.2, GROSSA - 0.1, FOLHA_CLARA, "Grass", axis="x" if deitado else "z", exact=True)
                sx, sz = _caixa(deitado, comp)
                hitbox(pai, x, MURO / 2, z, sx, MURO, sz, ry=ORIGEM[2])
                primeira = False
            k += passos


def falsas(pai):
    """As cercas que a pessoa atravessa: nada nelas colide. A Passagem é a caixa dela, que o servidor e a tela leem: quem barra o policial é a conta
    do MazeRules (ele nem tenta passar, nem vê, nem bate através dela)."""
    for deitado, i, j, _ in trechos(FALSA):
        u, w = no(i, j + 0.5) if deitado else no(i + 0.5, j)
        m = _peca(pai, "SebeFalsa", "SebeFalsa", u, w, _giro(deitado, i, j))
        sx, sz = _caixa(deitado, PASSO)
        _bloco(m, "Hedge", u, w, 2.5, sx, 4.92 if deitado else 4.88, sz, FOLHA)
        for lado in (-1, 1):  # a flor amarela, dos dois lados
            fu, fw = (u + 1.5 * lado, w + 1.25 * lado) if deitado else (u + 1.25 * lado, w - 1.5 * lado)
            x, z = L(fu, fw)
            C(m, "YellowFlower", x, 3.35, z, 0.12, 0.9, (255, 214, 52), axis="z" if deitado else "x", exact=True)
        x, z = L(u, w)
        ghost(m, "Passagem", x, ALTA / 2, z, sx, ALTA, sz, ry=ORIGEM[2], CastShadow=False)


def quinas(pai):
    """Os pilares das quinas e das pontas (em blocos, é a ponta do próprio trecho), com o bicho em cima de alguns."""
    em_cima = {(i, j): resto for i, j, *resto in BICHOS}
    for i, j in pilares():
        u, w = no(i, j)
        _peca(pai, "Quina", "SebeQuina", u, w, (i * 73 + j * 41) % 360)
    for (i, j), (modelo, giro, escala) in em_cima.items():
        u, w = no(i, j)
        y = BICHO_Y.get(modelo, 5.95)
        m = _peca(pai, "Bicho", modelo, u, w, giro, y, scale=escala)
        x, z = L(u, w)
        if modelo == "QuepePerdido":
            C(m, "Cap", x, y + 0.5, z, 0.9, 2.0, (58, 84, 170), exact=True)
        else:
            C(m, "Body", x, y + 1.4, z, 2.8, 2.8, FOLHA, "Grass", exact=True)
            C(m, "Mask", x, y + 3.7, z, 0.9, 2.4, PANO, exact=True)


def arcos(pai):
    """Os três arcos: os pilares colidem, o vão fica livre (7,5 de largura). O da frente leva a placa."""
    for deitado, i, j, _ in trechos(ARCO):
        u, w = no(i, j + 0.5) if deitado else no(i + 0.5, j)
        giro = 0 if deitado else 90
        m = _peca(pai, "Arco", "SebeArco", u, w, giro)
        for lado in (-1, 1):
            pu, pw = (u + lado * PASSO / 2, w) if deitado else (u, w + lado * PASSO / 2)
            x, z = L(pu, pw)
            C(m, "ArchPost", x, 4.0, z, 8.0, 2.8, FOLHA, "Grass", exact=True)
            hitbox(m, x, MURO / 2, z, 2.8, MURO, 2.8, round_=True)
        _bloco(m, "ArchTop", u, w, 9.2, PASSO + 2.8, 2.6, 2.6, FOLHA_CLARA, ry=giro)
        # o caminho de pedra que passa por baixo e chega ao gramado
        lado = 1 if (deitado and i == 0) or (not deitado and j == N) else -1
        fora = 0.6 if deitado and i == 0 else 1.4
        cu, cw = (u, w + lado * fora) if deitado else (u + lado * fora, w)
        t = _peca(pai, "Caminho", "CaminhoNobre", cu, cw, 0 if deitado else 90)
        _bloco(t, "Path", cu, cw, 0.07, 8.0, 0.16, PASSO, BORDA, "Marble", ry=giro)
        if deitado and i == 0:
            p = _peca(pai, "Placa", "PlacaMadame", u, w + PLACA[1], 180, PLACA[0])  # na frente das rosas
            x, z = L(u, w + PLACA[1])
            decor.sign(p, "GardenSign", x, PLACA[0], z, 7.3, 1.75, 0.78, CREME, "JARDIM DA MADAME", VINHO, ry=ORIGEM[2], key="MAZE_SIGN", back=True, shadow=False)


def pracinha(pai):
    """O meio: o piso redondo, a estátua da Madame e o banco para quem escapou."""
    x, z = L(0, 0)
    C(pai, "PlazaRing", x, 0.09, z, 0.18, 18.0, (244, 206, 204), "Marble", exact=True, shadow=False)
    C(pai, "PlazaFloor", x, 0.12, z, 0.24, 14.6, BORDA, "Marble", exact=True, shadow=False)
    m = _peca(pai, "Madame", "MadameEstatua", 0, 0, 180, 0.24)
    m.attributes["CullAt"] = LONGE
    C(m, "Pedestal", x, 1.9, z, 3.4, 3.6, MARMORE, "Marble", exact=True)
    C(m, "Poodle", x, 6.4, z, 5.6, 2.4, MARMORE, "Marble", exact=True)
    hitbox(m, x, 5.0, z, ESTATUA, 10.0, ESTATUA, round_=True)
    bx, bz = L(*BANCO)
    decor.bench(pai, bx, bz, ORIGEM[2] - 90, y0=0.24, wood=(250, 240, 226), metal=OURO)


def jardim(pai):
    """O jardim da frente: os canteiros desenhados ao longo da cerca, os postes dourados do arco e o par de ipês da pracinha."""
    for u, w, giro in CANTEIROS:
        m = _peca(pai, "Canteiro", "CanteiroNobre", u, w, giro)
        _bloco(m, "BedStone", u, w, 0.25, 4.6, 0.5, 9.6, BORDA, "Marble", ry=giro)
        _bloco(m, "BedPlants", u, w, 0.6, 3.6, 0.6, 8.6, FOLHA, ry=giro)
        x, z = L(u, w)
        hitbox(m, x, 0.45, z, 4.4, 0.9, 9.4, ry=ORIGEM[2] + giro)
    for u, w in POSTES:
        x, z = L(u, w)
        decor.garden_lamp(pai, x, z, y0=0.0, glow=(255, 226, 160), pole=OURO)
    for u, w, giro in ARVORES:
        x, z = L(u, w)
        m = _peca(pai, "Ipe", "ArvoreFlorida", u, w, giro, scale=1.3, colors={**nature.tones(IPE, "Copa"), "Folha": FOLHA, "FolhaEscura": FOLHA_ESCURA})
        C(m, "Trunk", x, 3.1, z, 6.2, 1.7, (122, 84, 56), "Wood", exact=True)
        B(m, "Leaves", x, 9.5, z, 10.6, IPE, "LeafyGrass", exact=True)
        hitbox(m, x, 3.1, z, 1.8, 6.2, 1.8, round_=True)


def build(m, ids=None):
    """Monta o labirinto em `m` (o Map); devolve o que saiu do lugar (limpa)."""
    fora = limpa(m)
    gramado(m, ids or {})
    jogo = Inst("Model", "Labirinto", attributes={"Zone": ZONA, "Grade": "/".join(GRADE), "Passo": PASSO, "Grossa": GROSSA, "Alta": ALTA, "Estatua": ESTATUA})
    x, z = L(0, 0)
    ghost(jogo, "Centro", x, 0.0, z, 1.0, 1.0, 1.0, ry=ORIGEM[2], CastShadow=False)
    lado = 2 * MEIO + GROSSA
    jogo.add(box("GardenBorder", x, -0.1, z, lado + 1.6, 0.3, lado + 1.6, BORDA, "Marble", ry=ORIGEM[2], CastShadow=False))
    jogo.add(box("Gravel", x, PISO - 0.2, z, lado - 1.2, 0.4, lado - 1.2, PEDRISCO, "Pebble", ry=ORIGEM[2], CastShadow=False))
    cercas(jogo)
    falsas(jogo)
    arcos(jogo)
    quinas(jogo)
    pracinha(jogo)
    jardim(jogo)
    m.add(jogo)
    return fora
