"""O BANCO COFRÃO por fora e a zona 6 (Centro Financeiro). Só visual: a colisão fica nas caixas do builder.

O Banco é desenhado no frame do prédio: a origem no meio da porta da frente, na soleira (y = 0 é o piso do saguão), a frente é -Z. A praça fica
em PRACA_Y (-1,2): três degraus de 0,4 descem da porta até ela. O saguão (CofraoDentro.py) começa em z = 1,6, atrás da parede da frente.
  CofraoPredio      a casca: paredes de pedra de cantos redondos, quatro colunas de moedas empilhadas (uma moeda torta em cada), o aro de cofre
                    da porta, o frontão redondo do nome, o tambor de vidro azul e a moeda gigante onde o porco pisa. Sem o interior
  CofraoPorco       o porco-cofrinho mascarado (a Pivot no pé dele). Mexem: Moeda (desliza na fenda), Orelhas e Olhos (giram no eixo X)
  CofraoNome        BANCO COFRÃO / PIGGY BANK em letras 3D no frontão, uma malha por idioma (Letras3D.py)
  CofraoPraca       a praça de meia-lua com a moeda do focinho no piso
A rua (a Pivot no chão, no meio de cada um; a frente em -Z):
  ArcoFinanceiro    a entrada da zona, irmã das do Entradas.py (a cara para -X): pilhas de moedas, o painel da bolsa e o pombo executivo (Cabeca mexe)
  PosteFinanceiro   o poste com o rabo do porco, a lâmpada para a pista (-Z)
  VasoFinanceiro    a árvore podada em bola que dá moeda
  TorreFinanceira1  a torre de camisa e gravata
  TorreFinanceira2  a torre de fichas de vidro

Rodar: python3 avenida/art/blender/build_all.py Cofrao"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lowpoly as lp  # noqa: E402  (o bpy antes do bmesh)
import Letras3D as L  # noqa: E402
import Entradas as E  # noqa: E402  (as peças de apoio dos arcos)
from mathutils import Matrix, Vector  # noqa: E402

PRACA_Y = -1.2
PEDRA, PEDRA2, PEDRA3 = (242, 235, 220), (216, 204, 182), (198, 190, 176)
VIDRO, VIDRO2, REFLEXO = (96, 170, 235), (58, 122, 200), (190, 228, 252)
ACO, ACO2 = (176, 186, 200), (92, 102, 120)
OURO, OURO2, OURO3 = (255, 196, 64), (236, 160, 40), (255, 216, 96)
ROSA, ROSA2, ROSA3 = (255, 150, 170), (238, 106, 138), (255, 208, 218)
MARINHO, NOTA, NOTA2, NOTA3 = (26, 40, 82), (88, 176, 104), (52, 128, 76), (206, 238, 200)
PISO, PISO2 = (232, 222, 200), (212, 196, 166)
CREME, TINTA, FITA, TAPETE = (255, 246, 220), (58, 26, 52), (206, 212, 222), (198, 44, 66)
VIVA = math.radians(46)


# ------------------------------------------------------------------------------------------------- formas daqui
def face(bm, vs, fora):
    """Uma face com o lado de fora na direção `fora` (o Roblox só desenha a frente)."""
    a, b, c = vs[0].co, vs[1].co, vs[2].co
    n = (b - a).cross(c - a)
    if len(vs) > 3:
        n = Vector((0, 0, 0))
        for k in range(1, len(vs) - 1):
            n += (vs[k].co - a).cross(vs[k + 1].co - a)
    if n.length < 1e-9:
        return None
    return bm.faces.new(vs if n.dot(Vector(fora)) > 0 else vs[::-1])


def volta(x0, x1, z0, z1, frente, fundo, passos=7):
    """A volta de um retângulo de cantos redondos, [(x, z, nx, nz)...], da ponta direita da frente até a esquerda, pelo fundo."""
    out = []
    for k, (cx, cz, r) in enumerate(((x1 - frente, z0 + frente, frente), (x1 - fundo, z1 - fundo, fundo),
                                     (x0 + fundo, z1 - fundo, fundo), (x0 + frente, z0 + frente, frente))):
        for i in range(passos + 1):
            a = math.radians(90 * (k + i / passos))
            out.append((cx + r * math.sin(a), cz - r * math.cos(a), math.sin(a), -math.cos(a)))
    return out


def elipse(cx, cz, a, b, n):
    out = []
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n
        nn = Vector((math.sin(t) / a, -math.cos(t) / b)).normalized()
        out.append((cx + a * math.sin(t), cz - b * math.cos(t), nn.x, nn.y))
    return out


def shape_faixa(bm, linha, perfil, fechada=True):
    """O perfil [(para fora, y)...], de baixo para cima, corrido pela linha [(x, z, nx, nz)...]: parede, rodapé, cornija."""
    aneis = [[bm.verts.new((x + nx * d, y, z + nz * d)) for x, z, nx, nz in linha] for d, y in perfil]
    n = len(linha)
    for (d0, y0), (d1, y1), a, b in zip(perfil, perfil[1:], aneis, aneis[1:]):
        for k in range(n if fechada else n - 1):
            k2 = (k + 1) % n
            nx, nz = linha[k][2] + linha[k2][2], linha[k][3] + linha[k2][3]
            face(bm, [a[k], a[k2], b[k2], b[k]], (nx * (y1 - y0), 2 * (d0 - d1), nz * (y1 - y0)))


def shape_tampa(bm, linha, d, y, cima=True):
    face(bm, [bm.verts.new((x + nx * d, y, z + nz * d)) for x, z, nx, nz in linha], (0, 1 if cima else -1, 0))


def shape_poligono(bm, pontos, z, fora=-1):
    """Um polígono plano no XY, de frente para -Z (fora = -1) ou +Z."""
    face(bm, [bm.verts.new((x, y, z)) for x, y in pontos], (0, 0, fora))


def _anel(bm, r, y, n):
    return [bm.verts.new((r * math.cos(2 * math.pi * k / n), y, r * math.sin(2 * math.pi * k / n))) for k in range(n)]


def _liga(bm, a, b, sobe, abre):
    """As faces entre dois anéis de n pontos: o lado de fora é (abre para fora, sobe para cima)."""
    n = len(a)
    for k in range(n):
        t = 2 * math.pi * (k + .5) / n
        face(bm, [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], (abre * math.cos(t), sobe, abre * math.sin(t)))


def shape_serrilha(bm, r, y0, y1, dentes, dente=.15):
    """A cinta serrilhada da borda de uma moeda deitada: `dentes` dentes de `dente` studs."""
    n = 2 * dentes
    a, b = [[bm.verts.new(((r - dente * (k % 2)) * math.cos(math.pi * k / dentes), y, (r - dente * (k % 2)) * math.sin(math.pi * k / dentes)))
             for k in range(n)] for y in (y0, y1)]
    _liga(bm, a, b, 0, 1)


def shape_rosto(bm, r, alto, n, quina=(.24, .2), aba=0.0, fundo=0.0, baixo=True, cima=True):
    """O resto da moeda: a quina redonda em cima e embaixo e as caras. aba: a beirada alta em volta da cara, que fica `fundo` mais baixa.
    baixo, cima: com ou sem a cara (no meio da pilha ninguém vê)."""
    for y, lado, tampa in ((0.0, -1, baixo), (alto, 1, cima)):
        a, b = _anel(bm, r, y - lado * quina[1], n), _anel(bm, r - quina[0], y, n)
        _liga(bm, a, b, lado, .8)
        if not tampa:
            continue
        if aba:
            c, d = _anel(bm, r - quina[0] - aba, y, n), _anel(bm, r - quina[0] - aba - fundo * .8, y - lado * fundo, n)
            _liga(bm, b, c, lado, 0)
            _liga(bm, c, d, lado, -.8)
            b = d
        face(bm, b, (0, lado, 0))


def moeda(m, lugar, r, alto, dentes, n, rotulo=("MoedaA", "MoedaB"), cores=(OURO, OURO2), dente=.15, quina=(.24, .2), **kw):
    """Moeda deitada, de y = 0 a alto: a cinta serrilhada mais escura e as beiradas claras (é a luz na beirada que faz ler moeda)."""
    poe(m, rotulo[1], cores[1], shape_serrilha, lugar, r=r, y0=quina[1] * .9, y1=alto - quina[1] * .9, dentes=dentes, dente=dente)
    poe(m, rotulo[0], cores[0], shape_rosto, lugar, r=r - dente * .45, alto=alto, n=n, quina=quina, **kw)


def shape_focinho(bm, r, alto, n=14):
    """O focinho do porco em relevo (a marca do banco), deitado: um oval baixo de borda redonda."""
    anel = [[bm.verts.new((1.28 * q * math.cos(2 * math.pi * k / n), y, q * math.sin(2 * math.pi * k / n))) for k in range(n)]
            for q, y in ((r, 0.0), (r, alto * .55), (r * .88, alto))]
    for a, b in zip(anel, anel[1:]):
        for k in range(n):
            t = 2 * math.pi * (k + .5) / n
            face(bm, [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], (math.cos(t), .5, math.sin(t)))
    face(bm, anel[-1], (0, 1, 0))


def shape_grade(bm, grade, normais, funda=.12):
    """Uma chapa curva: grade[i][j] = os pontos da cara e normais[i][j] o lado de fora; a beirada desce `funda` e some na pele."""
    v = [[bm.verts.new(p) for p in linha] for linha in grade]
    ni, nj = len(v), len(v[0])
    for i in range(ni - 1):
        for j in range(nj - 1):
            face(bm, [v[i][j], v[i + 1][j], v[i + 1][j + 1], v[i][j + 1]], normais[i][j] + normais[i + 1][j + 1])
    beira = [(i, 0) for i in range(ni)] + [(ni - 1, j) for j in range(1, nj)] + [(i, nj - 1) for i in range(ni - 2, -1, -1)] + \
        [(0, j) for j in range(nj - 2, 0, -1)]
    meio = sum((Vector(p) for linha in grade for p in linha), Vector()) / (ni * nj)
    pe = [bm.verts.new(Vector(grade[i][j]) - normais[i][j] * funda) for i, j in beira]
    for k, (i, j) in enumerate(beira):
        k2 = (k + 1) % len(beira)
        i2, j2 = beira[k2]
        a, b = v[i][j], v[i2][j2]
        n = normais[i][j]
        fora = (b.co - a.co).cross(n)
        if fora.dot((a.co + b.co) / 2 - meio) < 0:
            fora = -fora
        face(bm, [a, b, pe[k2], pe[k]], fora)


def poe(m, rotulo, cor, forma, matriz=None, material="", **kw):
    """Uma forma que já nasce com o lado certo para fora (as daqui): sem o recálculo do Model.add, que se perde nas abertas."""
    L.junta(m, rotulo, cor, forma, matriz, material, **kw)


def arco(cu, cv, r, a0, a1, n):
    return [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cv + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


DE_PE = lp.place((0, 0, 0), (-90, 0, 0))  # o que foi desenhado deitado (eixo Y) fica de pé, com a cara de cima virada para -Z


# ------------------------------------------------------------------------------------------------- o prédio
FUNDO, LADO, RAIO_FRENTE, RAIO_FUNDO = 66.0, 42.0, 13.0, 18.0
COLUNAS = (-25.8, -14.2, 14.2, 25.8)
COLUNA_Z, MOEDAS = -4.6, 10
PORTA_C, PORTA_R, PORTA_U = 6.05, 9.35, 7.15  # o círculo da porta (altura do centro e raio) e a meia largura do vão
JANELA_X, JANELA_U, JANELA_Y0, JANELA_Y1 = 20.0, 3.4, 2.2, 15.2
PORTICO = dict(x=30.4, z=-8.0, y0=17.6, y1=20.1)
FRONTAO = dict(meia=28.5, sobe=13.4, z=-6.9, fundo=12.0)
TAMBOR = dict(z=26.0, a=30.0, b=24.5, y0=21.3, y1=37.2)
BOCA = (33.0, 8.0)  # a boca do tubo; do outro lado, na mesma altura, a moeda com o focinho


def coluna(m, x, torta):
    z = COLUNA_Z
    m.lathe("Pedra", PEDRA, [(3.2, PRACA_Y - .1), (3.2, .3), (3.0, .52), (2.9, .84), (2.7, 1.0)], (x, 0, z), segments=16)
    y0, h = .95, 15.8 / MOEDAS
    m.cylinder("MoedaC", OURO2, 15.6, 2.26, (x, y0 + 7.9, z), segments=12)  # o miolo: fecha a fresta entre as moedas
    for i in range(MOEDAS):
        torto = i == torta
        s = 1 if x > 0 else -1
        lugar = lp.place((x - s * (.42 if torto else .05 * math.sin(i * 2.4)), y0 + i * h, z - (.3 if torto else .05 * math.cos(i * 1.7))),
                         (2.2 if torto else 0, i * 360 / 47 + (9 if torto else 0), 3.0 * s if torto else 0))
        moeda(m, lugar, 2.66, h, 20, 15, cores=(OURO3, OURO), dente=.16, quina=(.34, .27), baixo=torto or i - 1 == torta, cima=torto or i + 1 == torta)
    m.lathe("Pedra", PEDRA, [(2.6, 16.7), (2.95, 16.86), (3.2, 17.1), (3.2, 17.64)], (x, 0, z), segments=16)


def vao(u, y0, y1, passos=6, cx=0.0):
    """Janela de topo redondo: [(x, y, nx, ny)...] em volta do vão (nos dois cantos de baixo a normal é a diagonal)."""
    out = [(cx + u, y0, 1, -1)]
    for i in range(passos + 1):
        a = math.radians(180 * i / passos)
        out.append((cx + u * math.cos(a), y1 - u + u * math.sin(a), math.cos(a), math.sin(a)))
    return out + [(cx - u, y0, -1, -1)]


def janela(m, lugar, u, y0, y1, vidro, material="", pedra=OURO, rotulo="Aro", fundo=.42, reflexo=True):
    """Uma janela aplicada na parede (o plano XY de `lugar`, de frente para -Z): a moldura redonda, o vidro, a cruz e o reflexo desenhado."""
    linha = vao(u, y0, y1)
    deita = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # (x, profundidade, y) -> (x, y, -profundidade)
    poe(m, rotulo, pedra, shape_faixa, lugar @ deita, linha=linha, perfil=[(.72, 0), (.72, .62), (.46, .9), (.0, .84), (0, fundo)])
    vidrado = [(x, y) for x, y, _, _ in linha]
    if vidro:
        poe(m, vidro[0], vidro[1], shape_poligono, lugar, material, pontos=vidrado, z=-fundo)
    for q, a, b in (("v", y0, y1 - .02), ("h", -u, u)):  # a cruz da janela
        c = [(-.16, a), (.16, a), (.16, b), (-.16, b)] if q == "v" else [(a, y1 - u - .16), (b, y1 - u - .16), (b, y1 - u + .16), (a, y1 - u + .16)]
        poe(m, rotulo, pedra, shape_poligono, lugar, pontos=c, z=-fundo - (.14 if q == "v" else .1))
    if reflexo:
        for du, w in ((-.62, .5), (.12, .22)):
            k = 2.2
            poe(m, "Reflexo", REFLEXO, shape_poligono, lugar, z=-fundo - .06,
                pontos=[(u * du - w, y0 + 1.2), (u * du + w, y0 + 1.2), (u * du + w + k, y1 - u - .8), (u * du - w + k, y1 - u - .8)])


def paredes(m):
    casco = volta(-LADO, LADO, 0, FUNDO, RAIO_FRENTE, RAIO_FUNDO)
    linha = [(27.5, 0, 0, -1)] + casco + [(-27.5, 0, 0, -1)]
    poe(m, "Pedra2", PEDRA2, shape_faixa, linha=linha, fechada=False, perfil=[(.62, PRACA_Y - .1), (.62, .5), (.4, .8), (.1, .8)])
    y0, h = .8, 4.7
    for i in range(4):  # quatro fiadas de pedra almofadada, com a junta funda e mais escura
        a, b = y0 + i * h, y0 + (i + 1) * h
        poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, fechada=False, perfil=[(.36, a + .26), (.36, b - .26)])
        poe(m, "Pedra2", PEDRA2, shape_faixa, linha=linha, fechada=False, perfil=[(.1, a), (.36, a + .26)])
        poe(m, "Pedra2", PEDRA2, shape_faixa, linha=linha, fechada=False, perfil=[(.36, b - .26), (.1, b)])
    # a cornija: friso de ouro entre duas molduras de pedra
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, fechada=False, perfil=[(.1, 19.6), (.1, 19.8), (.5, 20.1)])
    poe(m, "Friso", OURO, shape_faixa, linha=linha, fechada=False, perfil=[(.5, 20.1), (.5, 20.75)])
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, fechada=False,
        perfil=[(.5, 20.75), (1.05, 21.2), (1.05, 21.9), (.85, 22.1), (.0, 22.1), (.0, 21.3)])
    poe(m, "Telhado", PEDRA3, shape_tampa, linha=casco, d=.05, y=21.32)
    # a parede da frente (z de 0 a 1,5), com o vão da porta e as duas janelas: cada lado em dois pedaços, com a emenda no meio da janela
    topo = arco(0, PORTA_C, PORTA_R + .6, 90, 36.8, 6)  # maior que o vão: a emenda fica atrás da cinta de aço
    j, u, a0, a1 = JANELA_X, JANELA_U, JANELA_Y0, JANELA_Y1
    lado_a = [(PORTA_U + .8, PRACA_Y), (j, PRACA_Y), (j, a0), (j - u, a0)] + arco(j, a1 - u, u, 180, 90, 5) + [(j, 20.0), (0, 20.0)] + topo
    lado_b = [(j, PRACA_Y), (29.2, PRACA_Y), (29.2, 20.0), (j, 20.0)] + arco(j, a1 - u, u, 90, 0, 5) + [(j + u, a0), (j, a0)]
    for s in (-1, 1):
        for q in (lado_a, lado_b):
            m.prism("Pedra", PEDRA, [(s * x, y) for x, y in q], 1.5, (0, 0, .75), plane="XY")
        lugar = lp.place((s * j, 0, 0))
        janela(m, lugar, u, a0, a1, None, fundo=.05, reflexo=False)
        # o vidro translúcido, com as duas caras (de dentro também se vê a rua)
        for z, fora in ((.55, -1), (.75, 1)):
            poe(m, "Vidro", VIDRO, shape_poligono, lugar, "Glass", pontos=[(x, y) for x, y, _, _ in vao(u, a0, a1)], z=z, fora=fora)
    # as janelas dos lados e do fundo: vidro cheio, com o reflexo desenhado
    for s in (-1, 1):
        for z in (20.0, 31.0, 42.0):
            janela(m, lp.place((s * (LADO + .1), 0, z), (0, -90 * s, 0)), 2.9, 3.2, 15.4, ("Janela", VIDRO2))
    for x in (-13.0, 0.0, 13.0):
        janela(m, lp.place((x, 0, FUNDO + .1), (0, 180, 0)), 2.9, 3.2, 15.4, ("Janela", VIDRO2))


def degraus(m):
    for k, (x, z, r) in enumerate(((29.6, -4.0, 3.0), (31.6, -8.0, 5.0), (33.6, -12.0, 7.0))):
        y = -.4 * k
        canto = volta(-x, x, z, z + 2 * r + 1, r, r, 5)
        linha = [(x, 1.2, 1, 0)] + canto[5::-1] + canto[-1:-7:-1] + [(-x, 1.2, -1, 0)]
        poe(m, "Pedra2", PEDRA2, shape_faixa, linha=linha, fechada=False, perfil=[(0, y - .5), (0, y - .1), (-.12, y)])
        poe(m, "Pedra", PEDRA, shape_tampa, linha=linha, d=-.12, y=y)
    # o tapete: sai da porta, desce os degraus e chama para dentro
    corte = [(1.5, .06), (-4.06, .06), (-4.06, -.34), (-8.06, -.34), (-8.06, -.74), (-12.06, -.74), (-12.06, -1.05), (-15.3, -1.05)]
    for nome, cor, x0, x1 in (("Tapete", TAPETE, -5.2, 5.2), ("Friso", OURO, -5.9, -5.2), ("Friso", OURO, 5.2, 5.9)):
        poe(m, nome, cor, shape_tapete, corte=corte, x0=x0, x1=x1)


def shape_tapete(bm, corte, x0, x1):
    a, b = [[bm.verts.new((x, y, z)) for z, y in corte] for x in (x0, x1)]
    for k in range(len(corte) - 1):
        (z0, y0), (z1, y1) = corte[k], corte[k + 1]
        face(bm, [a[k], b[k], b[k + 1], a[k + 1]], (0, abs(z1 - z0), -abs(y1 - y0)))


def porta(m):
    """O aro de cofre da porta: o tubo dourado, a cinta de aço com os parafusos e as bochechas escuras até o vão."""
    a0, a1 = -36.0, 216.0
    pontos = [(x, y, -.45) for x, y in arco(0, PORTA_C, 10.95, a0, a1, 28)]
    m.sweep("Aro", OURO, pontos, .66, segments=9)
    fora, dentro = arco(0, PORTA_C, 10.95, a0, a1, 28), arco(0, PORTA_C, PORTA_R, a0, a1, 28)
    poe(m, "Aco", ACO, shape_cinta, a=fora, b=dentro, z=-.6, volta=.45)
    for i in range(13):
        a = math.radians(-24 + 228 * i / 12)
        m.dome("Parafuso", ACO2, .4, .3, (10.14 * math.cos(a), PORTA_C + 10.14 * math.sin(a), -.58), (-90, 0, 0), segments=6, rings=2)
    sobe = arco(0, PORTA_C, PORTA_R + .05, -40.2, 40.2, 10)
    for s in (-1, 1):
        poe(m, "Aco2", ACO2, shape_poligono, pontos=[(s * x, y) for x, y in sobe], z=-.2)
        poe(m, "Aco2", ACO2, shape_poligono, pontos=[(s * x, y) for x, y in sobe], z=1.56, fora=1)
    # a grossura do vão, de fora até dentro do saguão
    beira = [(PORTA_U, 0)] + arco(0, PORTA_C, PORTA_R, 40.1, 139.9, 10) + [(-PORTA_U, 0)]
    poe(m, "Aco2", ACO2, shape_vao, pontos=beira, z0=-.2, z1=1.56, meio=(0, PORTA_C))


def shape_cinta(bm, a, b, z, volta):
    """Uma cinta plana entre duas linhas (de frente para -Z), com a beirada de dentro (b) virada para trás."""
    va, vb, vc = [bm.verts.new((x, y, z)) for x, y in a], [bm.verts.new((x, y, z)) for x, y in b], [bm.verts.new((x, y, z + volta)) for x, y in b]
    meio = Vector((0, PORTA_C, 0))
    for k in range(len(a) - 1):
        face(bm, [va[k], va[k + 1], vb[k + 1], vb[k]], (0, 0, -1))
        d = meio - (vb[k].co + vb[k + 1].co) / 2
        face(bm, [vb[k], vb[k + 1], vc[k + 1], vc[k]], (d.x, d.y, 0))


def shape_vao(bm, pontos, z0, z1, meio):
    a, b = [[bm.verts.new((x, y, z)) for x, y in pontos] for z in (z0, z1)]
    for k in range(len(pontos) - 1):
        c = (a[k].co + a[k + 1].co) / 2
        face(bm, [a[k], a[k + 1], b[k + 1], b[k]], (meio[0] - c.x, meio[1] - c.y, 0))


def redondos(m):
    """Nos cantos da frente, um de cada lado: a boca do tubo (+X) e a moeda com o focinho, a marca do banco (-X)."""
    x, y = BOCA
    tubo = [(4.6, 3.6), (4.6, -.85), (4.35, -1.3), (3.8, -1.5), (3.4, -1.25), (3.4, -.44)]
    m.add("Aro", OURO, shape_torno_z, lp.place((x, y, 0)), perfil=tubo, segments=26)
    poe(m, "Escuro", TINTA, shape_poligono, lp.place((x, y, 0)), pontos=arco(0, 0, 3.42, 0, 345, 23), z=-.45)
    lugar = lp.place((-x, y, .2)) @ DE_PE
    m.add("Pedra2", PEDRA2, shape_torno_z, lp.place((-x, y, 0)), perfil=[(4.2, 3.6), (4.2, .0)], segments=22)
    moeda(m, lugar, 4.75, 1.3, 32, 26, dente=.18, quina=(.3, .26), aba=.6, fundo=.24, baixo=False)
    focinho(m, lugar @ lp.place((0, 1.06, 0)), 1.85)


def focinho(m, lugar, r):
    """A marca: o focinho em relevo com os dois furos."""
    poe(m, "MoedaB", OURO2, shape_focinho, lugar, r=r, alto=.34)
    for s in (-1, 1):
        poe(m, "Escuro", TINTA, shape_focinho, lugar @ lp.place((s * r * .46, .3, 0), (0, 90, 0), (.62, 1, .62)), r=r * .32, alto=.1, n=8)


def shape_torno_z(bm, perfil, segments):
    """Torno em volta do eixo Z: perfil [(raio, z)...] aberto; a face olha para fora do metal."""
    aneis = [[bm.verts.new((r * math.cos(2 * math.pi * k / segments), r * math.sin(2 * math.pi * k / segments), z)) for k in range(segments)] for r, z in perfil]
    for (r0, z0), (r1, z1), a, b in zip(perfil, perfil[1:], aneis, aneis[1:]):
        for k in range(segments):
            t = 2 * math.pi * (k + .5) / segments
            k2 = (k + 1) % segments
            face(bm, [a[k], a[k2], b[k2], b[k]], (math.cos(t) * (z0 - z1), math.sin(t) * (z0 - z1), r1 - r0))


def portico(m):
    p = PORTICO
    r = 3.0
    canto = volta(-p["x"], p["x"], p["z"], p["z"] + 2 * r + 1, r, r, 5)
    linha = [(p["x"], 1.4, 1, 0)] + canto[5::-1] + canto[-1:-7:-1] + [(-p["x"], 1.4, -1, 0)]
    y0, y1 = p["y0"], p["y1"]
    poe(m, "Pedra", PEDRA, shape_tampa, linha=linha, d=0, y=y0, cima=False)
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, fechada=False, perfil=[(0, y0), (0, y0 + .5), (.28, y0 + .72)])
    poe(m, "Friso", OURO, shape_faixa, linha=linha, fechada=False, perfil=[(.28, y0 + .72), (.28, y0 + 1.25)])
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, fechada=False,
        perfil=[(.28, y0 + 1.25), (.8, y0 + 1.6), (.8, y1 - .2), (.6, y1)])
    poe(m, "Pedra", PEDRA, shape_tampa, linha=linha, d=.6, y=y1)
    for x in (-20.0, 0.0, 20.0):  # as luzes do teto, para quem chega na porta
        m.torus("Aro", OURO, 1.35, .24, (x, y0, -4.4), segments=12, tube_segments=4)
        poe(m, "Lampada", CREME, shape_tampa, lp.place((x, 0, -4.4)), linha=[(a, b, 0, 0) for a, b in arco(0, 0, 1.35, 0, 330, 11)], d=0, y=y0 - .08, cima=False)


def curva_frontao():
    f = FRONTAO
    r = (f["meia"] ** 2 + f["sobe"] ** 2) / (2 * f["sobe"])
    cy = PORTICO["y1"] + f["sobe"] - r
    return cy, r, math.degrees(math.asin(f["meia"] / r))


def frontao(m):
    """O frontão redondo: o fundo azul-marinho do nome, a moldura dourada com as lâmpadas e a abóbada que entra no tambor."""
    cy, r, meio = curva_frontao()
    z, fundo = FRONTAO["z"], FRONTAO["fundo"]
    linha = arco(0, cy, r, 90 - meio, 90 + meio, 24)
    poe(m, "Painel", MARINHO, shape_poligono, pontos=linha, z=z)
    cortes = (z, -4.4, -.8, .4, 4.0, 5.2, fundo)
    for k, (z0, z1) in enumerate(zip(cortes, cortes[1:])):  # a abóbada: arcos de pedra e vidro entre eles
        rot, cor = ("Cupula", VIDRO) if k % 2 else ("Pedra", PEDRA)
        poe(m, rot, cor, shape_abobada, linha=linha, z0=z0, z1=z1, cy=cy)
    poe(m, "Pedra", PEDRA, shape_poligono, pontos=linha, z=fundo, fora=1)
    m.sweep("Aro", OURO, [(x, y, z) for x, y in linha], .95, segments=9)
    for i in range(17):
        a = math.radians(90 - meio + 2 * meio * (i + .5) / 17)
        m.dome("Lampada", CREME, .5, .4, (r * math.cos(a), cy + r * math.sin(a), z - .88), (-90, 0, 0), segments=6, rings=2)
    for s in (-1, 1):
        m.sphere("Aro", OURO, 1.55, (s * FRONTAO["meia"], PORTICO["y1"] + 1.2, z), segments=11, rings=7)


def shape_abobada(bm, linha, z0, z1, cy):
    a, b = [[bm.verts.new((x, y, z)) for x, y in linha] for z in (z0, z1)]
    for k in range(len(linha) - 1):
        c = (a[k].co + a[k + 1].co) / 2
        face(bm, [a[k], a[k + 1], b[k + 1], b[k]], (c.x, c.y - cy, 0))


def tambor(m):
    t = TAMBOR
    linha = elipse(0, t["z"], t["a"], t["b"], 40)
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(.7, t["y0"]), (.7, 22.9), (.4, 23.3), (0, 23.3)])
    poe(m, "Cupula2", VIDRO2, shape_faixa, linha=linha, perfil=[(0, 23.3), (0, 26.4)])
    poe(m, "Cupula", VIDRO, shape_faixa, linha=linha, perfil=[(0, 26.4), (0, 35.0)])
    poe(m, "Friso", OURO, shape_faixa, linha=linha, perfil=[(.0, 26.1), (.3, 26.4), (.0, 26.7)])
    for k in range(0, 40, 2):  # os montantes
        poe(m, "Pedra", PEDRA, shape_montante, p=linha[k], y0=23.3, y1=35.1, w=.42, d=.5)
    for k in (3, 4, 5, 9, 28, 29, 33):  # o reflexo do céu: riscos inclinados que seguem de vidro em vidro
        a, b = linha[k], linha[k + 1]
        poe(m, "Reflexo", REFLEXO, shape_risco, a=a, b=b, y0=28.0, y1=33.6, w=1.5)
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(0, 35.0), (.5, 35.3)])
    poe(m, "Friso", OURO, shape_faixa, linha=linha, perfil=[(.5, 35.3), (.5, 35.95)])
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(.5, 35.95), (1.1, 36.4), (1.1, 37.0), (.9, 37.2), (-.5, 37.2), (-.5, 36.7)])
    poe(m, "Telhado", PEDRA3, shape_tampa, linha=linha, d=-.45, y=36.72)
    # a moeda gigante em que o porco pisa
    moeda(m, lp.place((0, 36.7, t["z"])), 14.8, 3.3, 56, 36, dente=.3, quina=(.55, .5), aba=1.2, fundo=.0, baixo=False)


def shape_montante(bm, p, y0, y1, w, d):
    x, z, nx, nz = p
    tx, tz = -nz, nx
    pe = [(x + tx * a + nx * b, z + tz * a + nz * b) for a, b in ((-w, -.05), (-w * .7, d), (w * .7, d), (w, -.05))]
    baixo, alto = [[bm.verts.new((u, y, v)) for u, v in pe] for y in (y0, y1)]
    for k in range(3):
        c = (baixo[k].co + baixo[k + 1].co) / 2 - Vector((x, y0, z))
        face(bm, [baixo[k], baixo[k + 1], alto[k + 1], alto[k]], (nx, 0, nz) if k == 1 else (c.x, 0, c.z))


def shape_risco(bm, a, b, y0, y1, w):
    """Um risco inclinado num vidro plano entre os pontos a e b da volta."""
    p, q = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
    n = Vector((a[2] + b[2], 0, a[3] + b[3])).normalized()
    d = (q - p).normalized()
    t = (q - p).length - 1.0
    base = p + d * .5 + n * .06
    vs = [bm.verts.new(base + d * u + Vector((0, y, 0))) for u, y in ((0, y0), (0, y0 + w), (t, y1), (t, y1 - w))]
    face(bm, vs, n)


def predio():
    m = lp.Model("CofraoPredio", 16000, view=(.45, .32, -1.0), sharp=VIVA)
    m.separate("Janela")  # as que acendem de noite: sem isso a faixa de baixo do tambor, da mesma cor, acendia junto
    m.separate("Lampada")
    paredes(m)
    degraus(m)
    for x, torta in zip(COLUNAS, (6, 3, 7, 4)):
        coluna(m, x, torta)
    porta(m)
    redondos(m)
    portico(m)
    frontao(m)
    tambor(m)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- a praça
PRACA_R, MOEDA_Z, MOEDA_R = 44.0, -27.6, 11.4


def praca():
    """A praça de meia-lua: o piso claro, a cinta serrilhada (a praça toda é a beirada de uma moeda), a moeda com o focinho no meio e a
    beirada baixa e redonda. Tudo chato, para andar por cima."""
    m = lp.Model("CofraoPraca", 3000, view=(.3, .9, -1.0), sharp=VIVA)
    y = PRACA_Y + .06

    def meia(r, n=48, a0=180, a1=360):
        return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

    poe(m, "Piso", PISO, shape_chao, pontos=meia(PRACA_R - .8), y=y)
    for r0, r1, cor in ((41.6, 42.5, OURO), (33.4, 34.0, OURO)):
        poe(m, "Friso", cor, shape_arco_chao, a=meia(r0), b=meia(r1), y=y + .05)
    for i in range(60):  # a serrilha
        a = 180 + 180 * (i + .5) / 60
        poe(m, "Piso2", PISO2, shape_arco_chao, a=meia(34.9, 1, a - .85, a + .85), b=meia(40.8, 1, a - .85, a + .85), y=y + .05)
    # a moeda do meio
    c = lp.place((0, 0, MOEDA_Z))
    todo = lambda r, n: [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]  # noqa: E731
    poe(m, "MoedaB", OURO2, shape_chao, c, pontos=todo(MOEDA_R, 44), y=y + .05)
    poe(m, "Friso", OURO, shape_chao, c, pontos=todo(MOEDA_R - 1.5, 40), y=y + .1)
    for i in range(44):
        a = 360 * i / 44
        poe(m, "Friso", OURO, shape_arco_chao, c, a=[(q * math.cos(math.radians(a + d)), q * math.sin(math.radians(a + d))) for q, d in ((MOEDA_R - 1.2, -1.7), (MOEDA_R - 1.2, 1.7))],
            b=[(q * math.cos(math.radians(a + d)), q * math.sin(math.radians(a + d))) for q, d in ((MOEDA_R - .3, -1.7), (MOEDA_R - .3, 1.7))], y=y + .1)
    poe(m, "MoedaB", OURO2, shape_arco_chao, c, a=todo(MOEDA_R - 2.7, 40) + todo(MOEDA_R - 2.7, 40)[:1], b=todo(MOEDA_R - 2.3, 40) + todo(MOEDA_R - 2.3, 40)[:1], y=y + .15)
    poe(m, "MoedaB", OURO2, shape_chao, c, pontos=[(1.3 * u, v) for u, v in todo(4.7, 26)], y=y + .15)
    for s in (-1, 1):
        poe(m, "Escuro", TINTA, shape_chao, c, pontos=[(s * 2.35 + .72 * u, v) for u, v in todo(1.5, 14)], y=y + .2)
    # a beirada baixa e redonda
    borda = [(x, z, x / PRACA_R, z / PRACA_R) for x, z in meia(PRACA_R)]
    poe(m, "Pedra", PEDRA, shape_faixa, linha=borda[::-1], fechada=False, perfil=[(.7, PRACA_Y - .1), (.7, y + .16), (.42, y + .34), (-.42, y + .34), (-.8, y + .12), (-.8, y - .05)])
    m.pivot()
    return m


def shape_chao(bm, pontos, y):
    face(bm, [bm.verts.new((x, y, z)) for x, z in pontos], (0, 1, 0))


def shape_arco_chao(bm, a, b, y):
    va, vb = [[bm.verts.new((x, y, z)) for x, z in q] for q in (a, b)]
    for k in range(len(a) - 1):
        face(bm, [va[k], va[k + 1], vb[k + 1], vb[k]], (0, 1, 0))


# ------------------------------------------------------------------------------------------------- o nome
def nome():
    """BANCO COFRÃO / PIGGY BANK no frontão, uma malha por idioma: a linha de cima pequena, a de baixo enorme. A cara clara e a grossura
    escura: de longe a letra não some no próprio brilho."""
    m = lp.Model("CofraoNome", 3000, view=(.2, .1, -1.0), sharp=VIVA)
    w = -FRONTAO["z"]
    linhas = {"Pt": (("BANCO", 3.3, 29.7, 15.0, 1.0), ("COFRÃO", 6.9, 23.9, 40.0, .5)),
              "En": (("PIGGY", 4.4, 28.9, 20.0, 1.0), ("BANK", 6.4, 23.6, 34.0, .4))}

    def desenha(rotulo, lingua):
        for texto, alt, v, largura, sobe in linhas[lingua]:
            letras = L.escreve(texto, "TitanOne-Regular", alt, (0, v), largura, espaco=1.04, tol=.022, arco=sobe)
            L.corpo(m, rotulo, letras, OURO3, w, 1.0, bisel=.2, lugar=L.OLHA_Z, lado=OURO2)

    L.idiomas(m, "Nome", {"Pt": "Pt", "En": "En"}, desenha)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- o porco
CORPO, SEMI = Vector((0, 10.6, .6)), (10.2, 8.6, 11.2)  # o centro e os meios eixos do corpo
CALOMBOS = ((38, -14, 24, .06), (-38, -14, 24, .06), (0, -4, 20, .05))  # bochechas e o pé do focinho: (azimute, altura, largura em graus, quanto)
OLHO_FI, OLHO_TETA, OLHO_R = 26.0, 17.0, 2.45


def rumo(fi, teta):
    """A direção: fi graus para o lado de +X a partir da frente (-Z), teta graus para cima."""
    f, t = math.radians(fi), math.radians(teta)
    return Vector((math.cos(t) * math.sin(f), math.sin(t), -math.cos(t) * math.cos(f)))


def pele(d, fora=0.0):
    """O ponto da pele do porco na direção d, `fora` studs para fora."""
    k = 1.0
    for fi, teta, larg, quanto in CALOMBOS:
        a = math.degrees(math.acos(max(-1.0, min(1.0, d.dot(rumo(fi, teta))))))
        k += quanto * math.exp(-(a / larg) ** 2)
    p = CORPO + Vector((SEMI[0] * d.x, SEMI[1] * d.y, SEMI[2] * d.z)) * k
    return p + normal(d) * fora if fora else p


def normal(d):
    a = d.orthogonal().normalized()
    b = d.cross(a)
    e = .02
    n = (pele((d + a * e).normalized()) - pele((d - a * e).normalized())).cross(pele((d + b * e).normalized()) - pele((d - b * e).normalized())).normalized()
    return n if n.dot(d) > 0 else -n


def shape_corpo(bm, segments=32, rings=18):
    lp.shape_sphere(bm, 1.0, segments, rings)
    for v in bm.verts:
        v.co = pele(v.co.normalized())


def shape_casca(bm, pontos, fora=.14, funda=.3):
    """Uma chapa que veste a pele: pontos[i][j] = (fi, teta)."""
    d = [[rumo(*p) for p in linha] for linha in pontos]
    shape_grade(bm, [[pele(q, fora) for q in linha] for linha in d], [[normal(q) for q in linha] for linha in d], funda)


def macio(pontos, x):
    """O valor em x de uma linha macia pelos pontos [(x, y)...]."""
    for (x0, y0), (x1, y1) in zip(pontos, pontos[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            return y0 + (y1 - y0) * (t * t * (3 - 2 * t))
    return pontos[-1][1]


def risca(fi0, teta0, giro, comp, larg, n=5, nl=2, ponta=False):
    """A grade (fi, teta) de uma tira na pele: o meio, o giro e o tamanho, em graus. ponta: as duas pontas afinam."""
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    out = []
    for i in range(n + 1):
        a = comp * (i / n - .5)
        q = 1 - .8 * abs(2 * i / n - 1) ** 3 if ponta else 1
        out.append([(fi0 + (a * c - b * s) / math.cos(math.radians(teta0)), teta0 + a * s + b * c) for b in (larg * q * (j / nl - .5) for j in range(nl + 1))])
    return out


def porco():
    m = lp.Model("CofraoPorco", 6000, view=(.35, .05, -1.0), sharp=math.radians(48))
    oy = pele(rumo(OLHO_FI, OLHO_TETA), -.75)
    m.slide("Moeda", (0, -1, 0), 9.4)
    m.spin("Orelhas", (0, 16.4, -2.6), (1, 0, 0))
    m.spin("Olhos", (0, oy.y, oy.z), (1, 0, 0))
    m.add("Corpo", ROSA, shape_corpo)
    for s in (-1, 1):
        for z in (-5.0, 6.2):  # as pernas curtas, com o casco mais escuro: o alto some dentro da barriga
            m.lathe("Corpo", ROSA, [(2.1, .9), (2.2, 2.0), (2.55, 3.6), (2.45, 5.2), (0, 7.4)], (s * 5.0, 0, z), segments=13)
            m.lathe("Casco", ROSA2, [(2.15, 0), (2.42, .25), (2.42, 1.05), (2.1, 1.3)], (s * 5.0, 0, z), segments=13)
    # focinho, narinas, boca torta e o dente de ouro
    f = lp.place((0, 9.5, -11.0), (-90, 0, 0), (1.3, 1, 1))
    m.add("Casco", ROSA2, lp.shape_lathe, f, profile=[(2.75, 0), (2.75, 2.1), (2.55, 2.65), (2.1, 2.9), (0, 2.9)], segments=20)
    for s in (-1, 1):
        m.add("Escuro", TINTA, lp.shape_dome, f @ lp.place((s * .98, 2.86, 0), (0, 0, 0), (.62, 1, 1)), radius=.78, height=.14, segments=10, rings=2)
    boca(m)
    olhos(m)
    mascara(m)
    orelhas(m)
    gravata(m)
    remendo(m)
    fenda(m)
    # o rabo enrolado
    rabo = [(1.15 * math.sin(math.radians(a)) * min(1, k / 3), 11.6 + 1.15 * (1 - math.cos(math.radians(a))) * .9, 11.4 + k * .3)
            for k, a in enumerate(range(0, 541, 45))]
    m.tube("Casco", ROSA2, rabo, [.52 - .02 * k for k in range(len(rabo))], segments=7, cap_rings=2)
    # o brilho da louça: um risco curvo e uma pinta na testa, do lado da luz
    poe(m, "Lustro", ROSA3, shape_casca, pontos=risca(27, 47, -14, 27, 4.8, 6, 1, True), fora=.06, funda=.14)
    poe(m, "Lustro", ROSA3, shape_casca, pontos=risca(49.5, 40.5, -24, 4.4, 4.4, 1, 1), fora=.06, funda=.14)
    m.pivot()
    return m


def boca(m):
    """O sorriso de malandro: aberto e torto, com um dente de ouro."""
    alto = [(-32, -15), (-20, -22.5), (-6, -26), (8, -26), (22, -21.5), (34, -11.5)]
    baixo = [(-32, -17), (-20, -29.5), (-6, -35.5), (8, -35.5), (22, -28.5), (34, -14)]
    fis = [-32 + 66 * i / 11 for i in range(12)]
    poe(m, "Escuro", TINTA, shape_casca, pontos=[[(f, macio(baixo, f)), (f, macio(alto, f))] for f in fis], fora=.08, funda=.2)
    corte = (-21, -11.5, -2, 7.5, 17, 25)
    for k, (a, b) in enumerate(zip(corte, corte[1:])):
        ouro = k == 3
        dente = [[(f, macio(alto, f) - (5.4 if ouro else 4.3)), (f, macio(alto, f) - .5)] for f in (a + .7, b - .7)]
        poe(m, "Ouro" if ouro else "Dente", OURO if ouro else (255, 255, 255), shape_casca, pontos=dente, fora=.3 if ouro else .22, funda=.2)


def olhos(m):
    for s in (-1, 1):
        c = pele(rumo(s * OLHO_FI, OLHO_TETA), -.75)
        m.sphere("Olhos", (255, 255, 255), OLHO_R, c, segments=15, rings=9)
        olha = lp.place(c, (-98, s * 7, 0))  # o eixo Y do disco vira para a rua, um pouco para baixo e para dentro
        m.add("Olhos", MARINHO, lp.shape_dome, olha @ lp.place((0, OLHO_R - .3, 0)), radius=1.14, height=.4, segments=13, rings=2)
        m.add("Olhos", (255, 255, 255), lp.shape_dome, olha @ lp.place((.42, OLHO_R - .02, .42)), radius=.38, height=.2, segments=7, rings=2)
        # a pálpebra da cor da máscara, caída para dentro: cara de quem está aprontando
        cima = [(OLHO_R * 1.05 * math.cos(math.radians(a)), OLHO_R * 1.05 * math.sin(math.radians(a))) for a in (24, 48, 70)] + [(0, OLHO_R * 1.05)]
        m.add("Mascara", MARINHO, lp.shape_lathe, lp.place(c, (-14, 0, s * 15)), profile=cima, segments=13)


def mascara(m):
    alto = [(0, 24.5), (11, 30), (24, 34), (40, 31), (55, 24.5), (68, 21)]
    baixo = [(0, 12), (9, 7), (22, .5), (34, 1.5), (50, 8.5), (68, 13)]
    fis = [-68 + 136 * i / 26 for i in range(27)]
    pontos = [[(fi, macio(baixo, abs(fi)) + (macio(alto, abs(fi)) - macio(baixo, abs(fi))) * t) for t in (0, .33, .67, 1)] for fi in fis]
    poe(m, "Mascara", MARINHO, shape_casca, pontos=pontos, fora=.2, funda=.4)
    # a tira dá a volta até o nó, atrás
    for s in (-1, 1):
        tira = [[(s * fi, 17 + 4 * (j - .5) * 2) for j in (0, 1)] for fi in range(67, 181, 14)]
        poe(m, "Mascara", MARINHO, shape_casca, pontos=tira, fora=.17, funda=.35)
        ponta = pele(rumo(180, 16), .5)
        m.add("Mascara", MARINHO, lp.shape_slab, lp.place(ponta + Vector((s * 1.5, -1.7, .2)), (12, 0, s * 34)),
              outline=[(-.55, 2.1), (.55, 2.1), (1.0, -2.1), (0, -1.5), (-1.0, -2.1)], depth=.4, plane="XY", bevel=.1, segments=1)
    m.sphere("Mascara", MARINHO, 1.0, pele(rumo(180, 16), .4), scale=(1.15, .9, .7), segments=10, rings=6)


def orelhas(m):
    fora = [(1.9, 0), (2.6, 1.3), (2.65, 2.7), (1.95, 4.5), (.8, 6.0), (0, 6.6)]
    for s in (-1, 1):
        lugar = lp.place((s * 6.3, 15.6, -2.4), (-12, -s * 22, -s * 25))
        m.add("Orelhas", ROSA, lp.shape_lathe, lugar @ lp.place((0, 0, 0), scale=(1, 1, .46)), profile=fora, segments=12)
        m.add("Orelhas", ROSA2, lp.shape_lathe, lugar @ lp.place((0, .95, -.42), scale=(.68, .74, .36)), profile=fora, segments=10)


def gravata(m):
    """A gravata-borboleta feita de uma nota dobrada, com uma moedinha no nó."""
    lugar = lp.place(pele(rumo(0, -51), 1.1), (-12, 0, 0))
    meia = [(.75, .6), (1.6, .95), (2.35, 1.0), (2.5, .85), (2.2, .4)]  # (meia altura, meia grossura) de dentro para fora
    for s in (-1, 1):
        poe(m, "Nota", NOTA, shape_asa, lugar, s=s, perfil=list(zip((.55, 1.9, 3.7, 4.7, 5.15), meia)))
        poe(m, "Nota2", NOTA3, shape_asa, lugar @ lp.place((0, 0, -.06)), s=s, perfil=list(zip((1.9, 2.5, 3.1, 3.5), [(.7, 1.0), (1.05, 1.06), (1.05, 1.06), (.7, 1.03)])))
    m.lathe("Ouro", OURO, [(1.1, 0), (1.3, .2), (1.3, .75), (1.1, .95), (.8, .95), (.7, .82), (0, .82)], tuple(lugar.translation + Vector((0, 0, -.35))),
            (-102, 0, 0), segments=12)


def shape_asa(bm, s, perfil, n=10):
    """Uma asa da gravata: anéis ovais ao longo do X, de dentro para fora."""
    aneis = [[bm.verts.new((s * x, h * math.sin(2 * math.pi * k / n), -g * math.cos(2 * math.pi * k / n))) for k in range(n)] for x, (h, g) in perfil]
    for a, b in zip(aneis, aneis[1:]):
        for k in range(n):
            t = 2 * math.pi * (k + .5) / n
            face(bm, [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], (0, math.sin(t), -math.cos(t)))
    face(bm, aneis[0], (-s, 0, 0))
    face(bm, aneis[-1], (s, 0, 0))


def remendo(m):
    """A trinca da louça e a fita em cruz por cima."""
    fi, teta = -53, -13
    raio = [(-16, 21), (-9, 13), (-12, 6), (-2, -1), (-5, -9), (5, -15), (3, -22)]
    for (a, b), (c, d) in zip(raio, raio[1:]):
        g = math.degrees(math.atan2(d - b, (c - a)))
        poe(m, "Escuro", TINTA, shape_casca, pontos=risca(fi + (a + c) / 2, teta + (b + d) / 2, g, math.hypot(c - a, d - b) + 1.6, 2.0, 1, 1), fora=.05, funda=.1)
    for k, g in enumerate((38, -46)):
        poe(m, "Fita", FITA, shape_casca, pontos=risca(fi - 3, teta - 1, g, 27, 7.5, 5, 1), fora=.13 + .1 * k, funda=.3)


def fenda(m):
    """A fenda nas costas, atravessada (de frente se vê a moeda inteira), com o aro dourado, e a moeda entalada nela."""
    z, meia, larg = 2.6, 6.6, .95

    def topo(x, zz):
        k = 1 - (x / SEMI[0]) ** 2 - ((zz - CORPO.z) / SEMI[2]) ** 2
        return CORPO.y + SEMI[1] * math.sqrt(k)

    n = 8
    grade = [[(x, topo(x, zz) + .1, zz) for zz in (z - larg, z + larg)] for x in (-meia + 2 * meia * i / n for i in range(n + 1))]
    poe(m, "Escuro", TINTA, shape_grade, grade=grade, normais=[[Vector((0, 1, 0))] * 2] * (n + 1), funda=.2)
    ponta = [(math.sin(math.radians(a)), math.cos(math.radians(a))) for a in (45, 90, 135)]
    volta_f = [(x, z - larg) for x in (meia * i / 4 for i in range(-4, 5))] + [(meia + larg * p, z - larg * q) for p, q in ponta] + \
        [(x, z + larg) for x in (-meia * i / 4 for i in range(-4, 5))] + [(-meia - larg * p, z + larg * q) for p, q in ponta]
    m.loop("Ouro", OURO, [(x, topo(x, zz) + .12, zz) for x, zz in volta_f], .4, .34, normal=(0, 1, 0), segments=6)
    lugar = lp.place((0, 20.0, z), (0, 0, 7)) @ DE_PE @ lp.place((0, -.75, 0))
    moeda(m, lugar, 5.75, 1.5, 36, 26, ("Moeda", "Moeda"), dente=.17, quina=(.32, .28), aba=.75, fundo=.24)
    cara = lugar @ lp.place((0, 1.26, 0))
    poe(m, "Moeda", OURO2, shape_focinho, cara, r=2.15, alto=.42)
    for s in (-1, 1):
        poe(m, "Moeda", TINTA, shape_focinho, cara @ lp.place((s * 1.0, .38, 0), (0, 90, 0), (.62, 1, .62)), r=.7, alto=.12, n=8)


# ------------------------------------------------------------------------------------------------- as torres, o poste e o vaso da zona
def torre1():
    """A torre de colarinho e gravata: vidro azul de canto redondo, uma faixa de pedra por andar e, no alto, o colarinho com a gravata
    pendurada na frente. O alfinete da gravata é uma moeda."""
    m = lp.Model("TorreFinanceira1", 1500, view=(.7, .25, -1.0), sharp=VIVA)
    w, d, andar, n = 14.0, 12.5, 6.4, 7
    linha = volta(-w, w, -d, d, 6.0, 6.0, 3)
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(.5, -.05), (.5, .9), (.1, 1.3)])
    poe(m, "Terreo", MARINHO, shape_faixa, linha=linha, perfil=[(.1, 1.3), (.1, 6.2)])
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(.1, 6.2), (1.3, 6.6), (1.3, 7.4), (0, 7.9)])
    y = 7.9
    for i in range(n):
        poe(m, "Vidraca", VIDRO, shape_faixa, linha=linha, perfil=[(0, y), (0, y + andar - 1.3)])
        if i < n - 1:
            poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(0, y + andar - 1.3), (.4, y + andar - .95), (0, y + andar)])
        y += andar
    # o colarinho: a coroa de pedra que abre para fora, com as duas pontas dobradas na frente
    poe(m, "Pedra", PEDRA, shape_faixa, linha=linha, perfil=[(0, y - 1.3), (.9, y - .7), (1.3, y + 1.8), (.9, y + 2.4), (-1.2, y + 2.4), (-1.2, y + .6)])
    poe(m, "Telhado", PEDRA3, shape_tampa, linha=linha, d=-1.2, y=y + .62)
    f = -d
    for s in (-1, 1):
        m.prism("Pedra", PEDRA, [(s * .2, y + 2.2), (s * 9.0, y + 2.2), (s * 7.8, y - 2.2), (s * 5.6, y - 3.6)], .8, (0, 0, f - 1.35), plane="XY", bevel=.18)
    m.prism("Gravata", MARINHO, [(-1.7, y + .5), (1.7, y + .5), (1.15, y - 2.6), (-1.15, y - 2.6)], .95, (0, 0, f - 1.35), plane="XY", bevel=.25)
    m.prism("Gravata", MARINHO, [(-1.1, y - 2.5), (1.1, y - 2.5), (2.7, y - 21.5), (0, y - 25), (-2.7, y - 21.5)], .7, (0, 0, f - .85), plane="XY", bevel=.2)
    for k in range(4):  # as listras da gravata
        a = y - 6.2 - 4.1 * k
        u = 1.1 + 1.6 * (y - 2.5 - a) / 19 - .08
        poe(m, "Ouro", OURO, shape_poligono, z=f - 1.24, pontos=[(-u, a - .9), (u, a + .5), (u, a + 1.5), (-u, a + .1)])
    moeda(m, lp.place((0, y - 9.2, f - 1.2)) @ DE_PE, 1.5, .5, 12, 12, ("Ouro", "Ouro"), dente=.12, quina=(.2, .16), baixo=False)
    # o reflexo do céu e umas salas acesas
    for i, (x, dx) in enumerate(((-7.2, 2.6), (6.4, 2.6))):
        for k in range(1, 5, 2):
            a = 7.9 + andar * (k + i)
            poe(m, "Reflexo", REFLEXO, shape_poligono, z=f - .06, pontos=[(x - 1.1, a + .2), (x + .5, a + .2), (x + .5 + dx, a + andar - 1.6), (x - 1.1 + dx, a + andar - 1.6)])
    # a porta redonda com o aro dourado e o toldo de pedra em cima
    poe(m, "Porta", VIDRO, shape_poligono, z=f - .16, pontos=[(-2.6, 0), (2.6, 0)] + arco(0, 3.0, 2.6, 0, 180, 8))
    m.sweep("Ouro", OURO, [(x, yy, f - .15) for x, yy in [(2.7, 0)] + arco(0, 3.0, 2.7, 0, 180, 8) + [(-2.7, 0)]], .3, segments=5)
    m.pivot()
    return m


def torre2():
    """A torre de fichas de vidro: seis discos grossos empilhados, uns tortos, com a beirada de ouro (a pilha de moedas que virou prédio)."""
    m = lp.Model("TorreFinanceira2", 1500, view=(.7, .25, -1.0), sharp=VIVA)
    fora = ((0, 0, 13.4), (.6, -.3, 12.7), (-1.0, .5, 12.2), (.8, .6, 11.6), (-.3, -.8, 11.0), (.6, .2, 10.4))
    m.lathe("Pedra", PEDRA, [(14.3, -.05), (14.3, .9), (13.6, 1.4), (0, 1.4)], segments=18)
    y, h = 1.3, 11.0
    for i, (x, z, r) in enumerate(fora):
        moeda(m, lp.place((x, y, z), (0, 7 * i, 0)), r, h, 26, 18, ("Ouro", "Vidraca"), (OURO, VIDRO), dente=.62, quina=(.95, 1.0), baixo=i > 0, cima=True)
        y += h
    # a porta redonda, saltada do vidro
    f = -13.7
    poe(m, "Porta", MARINHO, shape_poligono, z=f, pontos=[(-2.6, 1.3), (2.6, 1.3)] + arco(0, 4.6, 2.6, 0, 180, 8))
    m.sweep("Ouro", OURO, [(a, b, f) for a, b in [(2.7, 1.3)] + arco(0, 4.6, 2.7, 0, 180, 8) + [(-2.7, 1.3)]], .36, segments=5)
    m.pivot()
    return m


def poste():
    """O poste da zona: o pé é uma pilhinha de moedas, no alto do mastro tem uma moeda de pé, e o braço da lâmpada é o rabo enrolado do porco.
    O braço vai para -Z (a pista), com a lâmpada em z = -3,2, como os irmãos do RuaZonas.py."""
    m = lp.Model("PosteFinanceiro", 960, view=(1.0, .1, -.35), sharp=VIVA)
    m.separate("Bulb")
    y = -.05
    for r, h, x, n in ((.8, .5, 0, 13), (.7, .44, .04, 12), (.6, .4, -.03, 11)):
        moeda(m, lp.place((x, y, 0), (0, 40 * y, 0)), r, h, n, 10, ("Ouro", "Ouro"), dente=.06, quina=(.1, .09), baixo=False)
        y += h
    m.lathe("Iron", MARINHO, [(.4, 1.2), (.4, 1.45), (.23, 1.95), (.17, 12.4), (.3, 12.55), (.3, 12.8), (0, 12.95)], segments=8)
    moeda(m, lp.place((-.14, 13.4, 0), (0, 0, -90)), .62, .28, 13, 11, ("Ouro", "Ouro"), dente=.05, quina=(.08, .07))
    # o rabo: sai do mastro, dá uma volta inteira e vai até a lâmpada
    laco = [(-.2 + .4 * k / 12, 13.0 - .66 * math.cos(math.radians(30 * k)), -1.5 - .66 * math.sin(math.radians(30 * k))) for k in range(13)]
    pontos = [(0, 11.9, -.1), (-.12, 12.12, -.6), (-.2, 12.28, -1.1)] + laco + [(.18, 12.5, -2.1), (.1, 13.0, -2.6), (.02, 13.2, -3.0), (0, 12.8, -3.2)]
    m.sweep("Rabo", ROSA2, pontos, [.24 - .1 * k / (len(pontos) - 1) for k in range(len(pontos))], segments=6)
    m.lathe("Iron", MARINHO, [(.9, 11.95), (.82, 12.22), (.42, 12.6), (.18, 12.85), (0, 12.9)], (0, 0, -3.2), segments=12)
    m.sphere("Bulb", (255, 236, 196), .66, (0, 11.9, -3.2), segments=10, rings=6)
    m.pivot()
    return m


def vaso():
    """O vaso redondo com a árvore podada em bola: dinheiro dá em árvore (as moedas são as frutas)."""
    m = lp.Model("VasoFinanceiro", 800, view=(1.0, .4, -1.3), sharp=VIVA)
    m.lathe("Vaso", PEDRA, [(.62, -.05), (.72, .08), (1.08, .58), (1.12, .95), (1.02, 1.25), (.84, 1.28), (.8, 1.14), (0, 1.14)], segments=14)
    poe(m, "Ouro", OURO, shape_serrilha, r=1.21, y0=.68, y1=.94, dentes=16, dente=.07)
    poe(m, "Ouro", OURO, shape_rosto, lp.place((0, .64, 0)), r=1.17, alto=.34, n=14, quina=(.1, .06), baixo=False, cima=False)
    m.cylinder("Cabo", (150, 104, 66), 1.7, .17, (0, 2.0, 0), segments=6)
    m.sphere("Folha", (76, 170, 92), 1.27, (0, 3.72, 0), segments=14, rings=9)
    for fi, teta in ((-30, 14), (44, 32), (96, -8), (168, 22), (-108, 8)):
        d = rumo(fi, teta)
        lugar = Matrix.Translation(Vector((0, 3.72, 0)) + d * 1.2) @ d.to_track_quat("Y", "Z").to_matrix().to_4x4()
        m.add("Ouro", OURO, lp.shape_lathe, lugar, profile=[(.37, 0), (.37, .1), (.3, .15), (0, .15)], segments=8)
    m.pivot()
    return m


# ------------------------------------------------------------------------------------------------- a entrada da zona 6
ARCO_MEIO = 37.0  # os pilares, em z: a rua de 48 mais a calçada de 10 de cada lado (os irmãos do Entradas.py: 26)
# onde se escreve à mão, no jeito do plaquinhas.json: u para a direita de quem lê, v para cima, w para fora; larg e alt da tábua, giro em graus
ARCO_FRASES = {"plaquinha": {"u": 36.9, "v": 8.0, "w": 2.6, "larg": 6.2, "alt": 4.6, "giro": -3},
               "costas": [{"u": 0, "v": 16.8, "w": -.5, "larg": 44.0, "alt": 5.0, "giro": 0}]}


def quebrada(pontos, larg):
    """O contorno de uma faixa de largura `larg` pela linha quebrada (u, v), com as emendas em meia-esquadria."""
    a, b = [], []
    for i, p in enumerate(pontos):
        p = Vector(p)
        d0 = (p - Vector(pontos[i - 1])).normalized() if i else None
        d1 = (Vector(pontos[i + 1]) - p).normalized() if i < len(pontos) - 1 else None
        d0, d1 = d0 or d1, d1 or d0
        n0, n1 = Vector((-d0.y, d0.x)), Vector((-d1.y, d1.x))
        n = (n0 + n1).normalized()
        n *= larg / 2 / max(.35, n.dot(n0))
        a.append(tuple(p + n))
        b.append(tuple(p - n))
    return a + b[::-1]


def pilar_moedas(m, lado, torta):
    """O pilar do arco: a mesma pilha de moedas das colunas do Banco, na medida da entrada (fora da calçada, que acaba em 34,95)."""
    u, h = ARCO_MEIO * lado, 2.3
    m.lathe("Pedra", PEDRA, [(2.7, -.05), (2.7, .5), (2.5, .85), (2.35, 1.1)], E.P(u, 0, 0), segments=15)
    m.cylinder("MoedaC", OURO2, 18.0, 1.85, E.P(u, 10.2, 0), segments=11)
    for i in range(8):
        torto = i == torta
        lugar = lp.place(E.P(u + lado * (.32 if torto else .05 * math.sin(i * 2.4)), 1.05 + h * i, .3 if torto else .05 * math.cos(i * 1.7)),
                         (-3.0 * lado if torto else 0, i * 7.0, 2.2 if torto else 0))
        moeda(m, lugar, 2.15, h, 18, 14, cores=(OURO3, OURO), dente=.14, quina=(.3, .27), baixo=torto or i - 1 == torta, cima=torto or i + 1 == torta)
    m.lathe("Pedra", PEDRA, [(2.1, 19.2), (2.45, 19.4), (2.8, 19.8), (2.8, 20.4), (2.55, 20.65), (0, 20.65)], E.P(u, 0, 0), segments=15)


def pombo(m, u, v, w, s):
    """O pombo executivo: máscara de ladrão por baixo dos óculos, gravata vermelha e a maleta de onde escapam as notas. Uma asa aponta para o
    gráfico (e para o Banco, lá no fundo). A cabeça (Cabeca) vira de um lado para o outro, como pombo faz."""
    def q(a, b, c=0.0):
        return u + a * s, v + b * s, w + c * s

    def b(label, color, a, bb, c, ru, rv, rw, giro=0.0, seg=10, rings=6):
        E.bola(m, label, color, *q(a, bb, c), ru * s, rv * s, rw * s, giro, seg, rings)

    cinza, cinza2, verde, roxo, laranja = (152, 166, 194), (98, 112, 148), (58, 168, 140), (146, 96, 178), (255, 134, 58)
    branco, vermelho, couro, couro2 = (255, 255, 255), (214, 48, 60), (156, 92, 50), (108, 60, 36)
    for l in (-1, 1):
        E.tubo(m, "Pe", laranja, [q(.62 * l, 1.7, 0), q(.64 * l, .12, .1)], .17 * s, 6, 0)
        for d in (-.5, 0, .5):
            E.tubo(m, "Pe", laranja, [q(.64 * l, .13, .05), q(.64 * l + d, .1, .95 - abs(d) * .3)], [.15 * s, .1 * s], 5, 1)
    b("Pombo", cinza, 0, 3.0, -.1, 1.85, 1.95, 1.7, 0, 14, 8)
    b("Pombo2", cinza2, 0, 1.9, -2.0, .95, .36, 1.6, 0, 9, 5)
    b("Camisa", branco, 0, 3.15, .42, 1.22, 1.55, 1.34, 0, 12, 7)
    b("Pescoco", roxo, 0, 4.5, 0, 1.34, .66, 1.24, 0, 12, 5)
    b("Pescoco2", verde, 0, 5.05, .05, 1.24, .62, 1.16, 0, 12, 5)
    for l in (-1, 1):  # as pontas do colarinho
        E.chapa(m, "Camisa", branco, [(x * l * s, y * s) for x, y in ((.02, .1), (1.0, .42), (.86, -.42), (.34, -.62))], w + 1.32 * s, w + 1.66 * s, .06, q(0, 4.15)[:2])
    E.chapa(m, "Gravata", vermelho, [(x * s, y * s) for x, y in ((-.34, .05), (.34, .05), (.24, -.5), (-.24, -.5))], w + 1.5 * s, w + 1.9 * s, .08, q(0, 4.15)[:2])
    E.chapa(m, "Gravata", vermelho, [(x * s, y * s) for x, y in ((-.22, -.48), (.22, -.48), (.52, -2.1), (0, -2.65), (-.52, -2.1))], w + 1.55 * s, w + 1.82 * s, .06, q(0, 4.15)[:2])
    for k in (0, 1):  # as listras
        E.chapa(m, "Camisa", branco, [(x * s, (y - .62 * k) * s) for x, y in ((-.3, -1.1), (.3, -.92), (.33, -.72), (-.27, -.9))], w + 1.8 * s, w + 1.86 * s, 0, q(0, 4.15)[:2])
    # a asa que aponta, com três penas na ponta, e a que segura a maleta
    b("Pombo2", cinza2, 2.2, 3.95, .1, 1.5, .62, .95, 26, 10, 6)
    for k, (a, bb, g) in enumerate(((3.55, 4.95, 44), (3.85, 4.5, 24), (3.7, 4.0, 4))):
        b("Pombo2", cinza2, a, bb, .15, .78 - .06 * k, .26, .42, g, 7, 4)
    b("Pombo2", cinza2, -1.95, 3.05, .25, .52, 1.6, 1.0, -10, 10, 6)
    mu, mv, mw = q(-2.45, .95, .95)
    E.caixa(m, "Maleta", couro, mu, mv, mw, 2.7 * s, 1.75 * s, .95 * s, 5, .24 * s)
    for d in (-.72, .72):
        g = math.radians(5)
        E.caixa(m, "Maleta2", couro2, mu + d * s * math.cos(g), mv + d * s * math.sin(g), mw, .34 * s, 1.82 * s, 1.04 * s, 5, .06 * s)
        E.caixa(m, "Ouro", OURO, mu + d * s * math.cos(g) - .3 * s * math.sin(g), mv + d * s * math.sin(g) + .3 * s * math.cos(g), mw + .54 * s, .3 * s, .36 * s, .1 * s, 5, .04 * s)
    E.tubo(m, "Maleta2", couro2, [(mu - .5 * s, mv + .8 * s, mw), (mu - .42 * s, mv + 1.22 * s, mw), (mu + .28 * s, mv + 1.28 * s, mw), (mu + .4 * s, mv + .86 * s, mw)], .12 * s, 5, 0)
    for a, g in ((-1.05, 24), (1.12, -16)):  # as notas que escapam
        E.chapa(m, "Nota", NOTA, E.regua(.62 * s, 1.0 * s, .06 * s, 1), mw - .06 * s, mw + .06 * s, 0, (mu + a * s, mv + (1.0 + .08 * a) * s), g, costas=True)
    # a cabeça
    g = "Cabeca"
    m.spin(g, E.P(*q(0, 5.3, 0)), (0, 1, 0))
    b(g, cinza, 0, 6.3, .1, 1.36, 1.3, 1.3, 0, 13, 8)
    E.mascara(m, g, *q(0, 6.3, .1), 1.36 * s, 1.3 * s, 1.3 * s, [(-.46, .84), (.46, .84)], olha=(.2, -.05), sobe=.16, alt=.44, gordo=1.12, no=-1)
    for l in (-1, 1):  # os óculos redondos
        m.torus(g, OURO, .56 * s, .1 * s, pos=E.P(*q(.63 * l, 6.5, 1.56)), rot=(0, 0, 90), segments=13, tube_segments=4)
    E.tubo(m, g, OURO, [q(-.12, 6.6, 1.62), q(.12, 6.6, 1.62)], .09 * s, 4, 0)
    b(g, branco, 0, 5.98, 1.36, .4, .24, .3, 0, 8, 5)
    E.tubo(m, g, laranja, [q(0, 5.86, 1.2), q(0, 5.74, 1.85), q(0, 5.5, 2.25)], [.36 * s, .26 * s, .1 * s], 7, 1)
    for a, gi in ((-.3, 26), (.02, 2), (.34, -22)):
        b(g, cinza2, a, 7.62, -.1, .16, .46, .18, gi, 6, 4)
    E.inclina(m, g, q(0, 5.3, 0), E.G(0, -10, 13))


def arco_financeiro():
    """A entrada da zona 6, irmã das do Entradas.py (a cara para -X, os pilares em z = ±37, nada sobre a rua abaixo de 12): os pilares são pilhas de
    moedas, a placa é um painel da bolsa com a fita de cotação, o gráfico sobe do lado direito até passar da placa e o pombo executivo aponta
    para ele. O meio fica aberto em cima da placa: é por ali que se vê o porco do Banco lá no fundo."""
    m = lp.Model("ArcoFinanceiro", 12000, view=E.VIEW, sharp=VIVA)
    m.separate("NomePt")
    m.separate("NomeEn")
    pilar_moedas(m, -1, 5)
    pilar_moedas(m, 1, 3)
    # a placa: o painel, a moldura redonda e os dois braços de cada lado até os pilares
    cv, larg, alt = 16.9, 62.0, 8.6
    E.chapa(m, "Painel", MARINHO, E.regua(larg, alt, 2.0, 4), -.45, .45, 0, (0, cv), costas=True)
    m.loop("Ouro", OURO, [E.P(x, cv + y, 0) for x, y in E.regua(larg, alt, 2.0, 4)], .5, .62, normal=(1, 0, 0), segments=8)
    for l in (-1, 1):
        for v in (14.6, 19.0):
            E.tubo(m, "Ouro", OURO, [(l * 30.8, v, 0), (l * 35.4, v, 0)], .42, 8, 0)
    # o nome e, embaixo dele, a fita de cotação: sobe, desce, sobe (mais sobe que desce)
    for lingua, texto in (("Pt", "CENTRO FINANCEIRO"), ("En", "FINANCIAL DISTRICT")):
        letras = L.escreve(texto, "TitanOne-Regular", 4.7, (0, 17.9), 56.0, espaco=1.04, tol=.02)
        L.corpo(m, "Nome" + lingua, letras, OURO3, .45, .85, bisel=.17, lado=OURO2, lugar=L.OLHA_X)
    E.chapa(m, "Fita", (60, 82, 146), E.regua(57.0, 1.7, .6, 2), .45, .54, 0, (0, 14.1))
    for k, sobe in enumerate((1, 1, 0, 1, 1, 1, 0, 1, 1, 0, 1, 1, 1)):
        t = 1 if sobe else -1
        E.chapa(m, "Alta" if sobe else "Baixa", NOTA if sobe else (232, 74, 66), [(-.68, -.46 * t), (.68, -.46 * t), (0, .58 * t)], .54, .66, 0, (-26.4 + 4.4 * k, 14.1))
    # o gráfico: quatro barras de vidro com janelas e a seta que sobe por cima delas
    for u, pe, topo, n in ((15.4, 21.0, 24.2, 1), (22.7, 21.0, 27.2, 2), (30.0, 21.0, 29.4, 3), (37.0, 20.4, 34.8, 5)):
        E.caixa(m, "Barra", VIDRO, u, (pe + topo) / 2, 0, 4.7, topo - pe, 3.3, 0, .6)
        E.caixa(m, "Pedra", PEDRA, u, topo + .1, 0, 5.2, .7, 3.8, 0, .25)
        for k in range(n):
            for l in (-1, 1):
                E.chapa(m, "Janela", (255, 236, 170), E.regua(1.15, 1.5, .3, 1), 1.64, 1.7, 0, (u + l * .95, topo - 1.75 - 2.5 * k))
    linha = [(9.0, 22.9), (15.6, 27.0), (20.4, 25.6), (27.2, 31.6), (31.4, 30.0), (37.8, 36.9)]
    E.chapa(m, "Seta", NOTA, [tuple(p) for p in lp.rounded_outline(quebrada(linha, 1.9), .3, steps=2)], 1.55, 2.95, .22, costas=True)
    d = (Vector(linha[-1]) - Vector(linha[-2])).normalized()
    n, c = Vector((-d.y, d.x)), Vector(linha[-1])
    ponta = [tuple(c + d * 4.0), tuple(c + n * 2.7 - d * .6), tuple(c - n * 2.7 - d * .6)]
    E.chapa(m, "Seta", NOTA, [tuple(p) for p in lp.rounded_outline(ponta, .55, steps=2)], 1.45, 3.05, .24, costas=True)
    m.sphere("Ouro", OURO, 1.45, E.P(9.0, 22.5, 1.6), segments=13, rings=8)
    # o 6 é uma moeda de pé em cima do pilar da esquerda
    cu, cv6 = -ARCO_MEIO, 24.9
    lugar = lp.place(E.P(cu, cv6, -.7), (0, 0, 90)) @ lp.place((0, 0, 0), (0, 0, 0))
    moeda(m, lugar, 4.5, 1.5, 34, 26, ("MoedaA", "MoedaB"), (OURO3, OURO2), dente=.2, quina=(.32, .28), aba=.6, fundo=.24)
    L.corpo(m, "Seis", L.escreve("6", "TitanOne-Regular", 5.4, (cu, cv6), tol=.015), MARINHO, .5, .5, bisel=.14, lugar=L.OLHA_X)
    pombo(m, -20.5, 21.3, .1, 1.22)
    # a plaquinha de papelão no pilar da direita: o texto é do jogo
    f = ARCO_FRASES["plaquinha"]
    l2, h2 = f["larg"] / 2, f["alt"] / 2
    E.chapa(m, "Plaquinha", E.CARD, [(-l2, -h2 + .12), (l2 * .2, -h2 - .08), (l2 + .08, -h2), (l2 - .05, h2 * .3), (l2, h2), (-l2 * .1, h2 + .07), (-l2 - .06, h2 - .1)],
            f["w"] - .16, f["w"], 0, (f["u"], f["v"]), f["giro"], costas=True)
    for k in (-1, 1):
        E.prego(m, ACO2, f["u"] + k * (l2 - .4), f["v"] + h2 - .45 + k * (l2 - .4) * math.sin(math.radians(f["giro"])), f["w"], .17)
    m.pivot()
    return m


def build():
    return [predio(), porco(), nome(), praca(), arco_financeiro(), poste(), vaso(), torre1(), torre2()]


if __name__ == "__main__":
    lp.run(build)
